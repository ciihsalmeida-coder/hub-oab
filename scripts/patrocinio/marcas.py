"""Kit dos patrocinadores: procura os logos em todas as fotos do fotógrafo (pastas do Drive).

Uso: python scripts/patrocinio/marcas.py <id da pasta> [<id da pasta> ...]
Para cada foto: baixa do Drive, guarda uma cópia de 1600 px no storage (fotos/patrocinio/<id>.jpg),
manda para a IA (/api/ia/marcas) com a folha de referência dos logos e grava o resultado em marcas_fotos.
Fotos já analisadas são puladas, então dá para rodar de novo sem repetir trabalho.
"""

import base64
import io
import json
import os
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from google.auth.transport.requests import Request
from google.oauth2 import service_account
from PIL import Image, ImageOps

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_SECRET_KEY"]
SITE_URL = os.environ.get("SITE_URL", "https://hub-oab.vercel.app")
AQUI = os.path.dirname(os.path.abspath(__file__))
PATROCINADORES = json.load(open(os.path.join(AQUI, "patrocinadores.json"), encoding="utf-8"))
NOMES = [p["nome"] for p in PATROCINADORES]
REFERENCIA = base64.b64encode(open(os.path.join(AQUI, "logos.jpg"), "rb").read()).decode()

_cred = service_account.Credentials.from_service_account_info(
    json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"]), scopes=["https://www.googleapis.com/auth/drive.readonly"]
)


def token_drive():
    if not _cred.valid:
        _cred.refresh(Request())
    return _cred.token


def drive(caminho, bruto=False):
    req = urllib.request.Request(f"https://www.googleapis.com/drive/v3/{caminho}")
    req.add_header("Authorization", f"Bearer {token_drive()}")
    with urllib.request.urlopen(req, timeout=600) as r:
        dados = r.read()
        return dados if bruto else json.loads(dados)


def supabase(metodo, caminho, corpo=None, cabecalhos=None, bruto=False):
    dados = corpo if bruto else (json.dumps(corpo).encode() if corpo is not None else None)
    req = urllib.request.Request(f"{SUPABASE_URL}{caminho}", data=dados, method=metodo)
    req.add_header("apikey", SUPABASE_KEY)
    req.add_header("Content-Type", "application/json")
    for k, v in (cabecalhos or {}).items():
        req.add_header(k, v)
    with urllib.request.urlopen(req, timeout=600) as r:
        texto = r.read()
        return json.loads(texto) if texto else None


def listar(pasta):
    """Todas as imagens da pasta, inclusive em subpastas."""
    fotos, pendentes = [], [pasta]
    while pendentes:
        atual = pendentes.pop()
        pagina = None
        while True:
            q = urllib.parse.quote(f"'{atual}' in parents and trashed = false")
            url = (f"files?q={q}&pageSize=1000&fields=nextPageToken,files(id,name,mimeType)"
                   "&supportsAllDrives=true&includeItemsFromAllDrives=true")
            if pagina:
                url += f"&pageToken={pagina}"
            r = drive(url)
            for f in r.get("files", []):
                if f["mimeType"] == "application/vnd.google-apps.folder":
                    pendentes.append(f["id"])
                elif f["mimeType"].startswith("image/"):
                    fotos.append((f["id"], f["name"], pasta))
            pagina = r.get("nextPageToken")
            if not pagina:
                break
    return fotos


def jpeg(im, lado, qualidade):
    copia = im.copy()
    copia.thumbnail((lado, lado), Image.LANCZOS)
    saida = io.BytesIO()
    copia.save(saida, "JPEG", quality=qualidade)
    return saida.getvalue()


_token_site = None


def token_site():
    global _token_site
    if _token_site is None:
        linhas = supabase("GET", "/rest/v1/segredos?chave=eq.sync_token&select=valor")
        _token_site = linhas[0]["valor"]
    return _token_site


def analisar(item):
    drive_id, nome, pasta = item
    try:
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(drive(f"files/{drive_id}?alt=media&supportsAllDrives=true", bruto=True))))
        im = im.convert("RGB")
        destino = f"patrocinio/{drive_id}.jpg"
        supabase("POST", f"/storage/v1/object/fotos/{destino}", jpeg(im, 1600, 88),
                 {"Content-Type": "image/jpeg", "x-upsert": "true", "cache-control": "31536000"}, bruto=True)
        corpo = json.dumps({"imagem": base64.b64encode(jpeg(im, 1568, 85)).decode(), "referencia": REFERENCIA, "nomes": NOMES}).encode()
        req = urllib.request.Request(f"{SITE_URL}/api/ia/marcas", data=corpo, method="POST")
        req.add_header("Content-Type", "application/json")
        req.add_header("x-sync-token", token_site())
        with urllib.request.urlopen(req, timeout=180) as r:
            resultado = json.loads(r.read())
        linha = {"drive_id": drive_id, "nome": nome, "pasta_id": pasta,
                 "url": f"{SUPABASE_URL}/storage/v1/object/public/fotos/{destino}",
                 "marcas": resultado["marcas"], "erro": None}
        print(f"{nome}: {', '.join(m['marca'] for m in resultado['marcas']) or '-'}  ({resultado.get('cena', '')})", flush=True)
    except Exception as erro:  # noqa: BLE001 - registra e segue
        linha = {"drive_id": drive_id, "nome": nome, "pasta_id": pasta, "erro": str(erro)[:300]}
        print(f"{nome}: ERRO {erro}", flush=True)
    supabase("POST", "/rest/v1/marcas_fotos", [linha], {"Prefer": "resolution=merge-duplicates"})


def miniatura(item):
    """Sem IA: só guarda uma miniatura (480 px) e uma cópia de 1600 px para escolher as fotos a olho."""
    drive_id, nome, pasta = item
    try:
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(drive(f"files/{drive_id}?alt=media&supportsAllDrives=true", bruto=True))))
        im = im.convert("RGB")
        for destino, lado, q in ((f"patrocinio/mini/{drive_id}.jpg", 480, 80), (f"patrocinio/{drive_id}.jpg", 1600, 88)):
            supabase("POST", f"/storage/v1/object/fotos/{destino}", jpeg(im, lado, q),
                     {"Content-Type": "image/jpeg", "x-upsert": "true", "cache-control": "31536000"}, bruto=True)
        return {"id": drive_id, "nome": nome, "pasta": pasta}
    except Exception as erro:  # noqa: BLE001 - registra e segue
        print(f"{nome}: ERRO {erro}", flush=True)
        return None


def main(pastas):
    if os.environ.get("VIDEOS"):
        import videos
        videos.main([x for x in pastas if x != "todos"])
        return
    if os.environ.get("TRECHOS"):
        # "pastas" = itens id:inicio:duracao; corta o trecho em 1080p alta qualidade e sobe no storage.
        import subprocess, tempfile
        for item in pastas:
            vid, ini, dur = item.split(":")
            with tempfile.TemporaryDirectory() as tmp:
                origem, saida = os.path.join(tmp, "v.mp4"), os.path.join(tmp, "t.mp4")
                with open(origem, "wb") as f:
                    f.write(drive(f"files/{vid}?alt=media&supportsAllDrives=true", bruto=True))
                subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", ini, "-t", dur, "-i", origem,
                                "-vf", "scale=-2:1080", "-c:v", "libx264", "-crf", "16", "-preset", "slow",
                                "-pix_fmt", "yuv420p", "-an", saida], check=True)
                with open(saida, "rb") as f:
                    supabase("POST", f"/storage/v1/object/fotos/patrocinio/trechos/{vid}-{ini}.mp4", f.read(),
                             {"Content-Type": "video/mp4", "x-upsert": "true"}, bruto=True)
                print(f"trecho {vid} {ini}+{dur}", flush=True)
        return
    if os.environ.get("QUADROS"):
        import quadros
        quadros.main(pastas)
        return
    if os.environ.get("ORIGINAIS"):
        # Aqui "pastas" são ids de fotos: copia o arquivo original (resolução cheia) para o storage.
        for drive_id in pastas:
            supabase("POST", f"/storage/v1/object/fotos/patrocinio/orig/{drive_id}.jpg",
                     drive(f"files/{drive_id}?alt=media&supportsAllDrives=true", bruto=True),
                     {"Content-Type": "image/jpeg", "x-upsert": "true"}, bruto=True)
            print(f"original copiado: {drive_id}", flush=True)
        return
    if os.environ.get("SO_MINIATURA"):
        fotos = [f for p in pastas for f in listar(p) if not f[1].startswith("._")]
        print(f"{len(fotos)} fotos", flush=True)
        with ThreadPoolExecutor(12) as ex:
            feitas = [r for r in ex.map(miniatura, fotos) if r]
        supabase("POST", "/storage/v1/object/fotos/patrocinio/lista.json", json.dumps(feitas).encode(),
                 {"Content-Type": "application/json", "x-upsert": "true"}, bruto=True)
        print(f"{len(feitas)} miniaturas prontas", flush=True)
        return
    feitos ={l["drive_id"] for l in supabase("GET", "/rest/v1/marcas_fotos?erro=is.null&select=drive_id&limit=100000")}
    fotos = [f for p in pastas for f in listar(p)]
    faltam = [f for f in fotos if f[0] not in feitos]
    if os.environ.get("LIMITE"):
        faltam = faltam[:: max(1, len(faltam) // int(os.environ["LIMITE"]))][: int(os.environ["LIMITE"])]
    print(f"{len(fotos)} fotos nas pastas, {len(faltam)} para analisar", flush=True)
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(analisar, faltam))


if __name__ == "__main__":
    main(sys.argv[1:])
