"""Gera o vídeo de cada patrocinador (totem da cota + backdrop + tela final com o logo) e sobe no storage.

Uso: python scripts/patrocinio/videos.py [slug ...]   (sem slug: todos de kits.json)
Os trechos brutos (totem e backdrop) já estão em fotos/patrocinio/trechos/. Saída: fotos/patrocinio/videos/<slug>.mp4 e .jpg
"""

import json
import os
import subprocess
import sys
import tempfile
import urllib.request

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from marcas import supabase  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
PUB = "https://fznihnlsnshbkfkkisvg.supabase.co/storage/v1/object/public/fotos/patrocinio/trechos/"
TOTEM = "1xSinZZUaJ8TS-akhXepFO1znsdosJ-Tp-0.mp4"
BACKDROP = "1QfXxUuUUgggoTsl26Fz2HNTB5aAZbteR-0.mp4"
# Início (s) do trecho em que o totem mostra cada cota (8 s cada).
JANELA = {"Platinum": 63.6, "Diamante": 73.2, "Ouro": 83.2, "Prata": 25.8, "Advocacia Nacional": 35.0,
          "Bronze": 111.6, "Apoio": 54.0}
ROTULO = {"Platinum": "PATROCINADOR PLATINUM", "Diamante": "PATROCINADOR DIAMANTE", "Ouro": "PATROCINADOR OURO",
          "Prata": "PATROCINADOR PRATA", "Advocacia Nacional": "ADVOCACIA NACIONAL", "Bronze": "PATROCINADOR BRONZE",
          "Apoio": "APOIO"}


def ff(*a):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *a], check=True)


def tela_final(p, destino):
    W, H = 1920, 1080
    o = Image.new("RGB", (W, H), (11, 24, 102))
    d = ImageDraw.Draw(o)
    F = lambda w, s: ImageFont.truetype(os.path.join(AQUI, "fontes", f"mont-{w}.ttf"), s)  # noqa: E731
    logo = Image.open(os.path.join(RAIZ, "public", p["logo"].lstrip("/"))).convert("RGBA")
    logo.thumbnail((540, 250))
    bx, by, bw, bh = W // 2 - 340, 230, 680, 330
    d.rounded_rectangle((bx, by, bx + bw, by + bh), 36, fill="white")
    o.paste(logo, (W // 2 - logo.width // 2, by + (bh - logo.height) // 2), logo)

    def centro(t, y, f, cor):
        while d.textlength(t, font=f) > W - 160 and f.size > 30:
            f = ImageFont.truetype(f.path, f.size - 2)
        d.text(((W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=cor)

    centro(ROTULO[p["cota_chave"]], 610, F(800, 34), (142, 203, 232))
    centro(f"Obrigado, {p['nome']}!", 670, F(800, 58), "white")
    centro("XIV Congresso Nacional de Direito Marítimo, Portuário e Aduaneiro", 790, F(500, 32), (220, 228, 245))
    centro("OAB/SC · 11 a 13 de novembro de 2026 · Florianópolis", 840, F(400, 28), (180, 195, 230))
    og = Image.open(os.path.join(RAIZ, "public", "marca", "oab-branco.png")).convert("RGBA")
    og.thumbnail((260, 90))
    o.paste(og, (W // 2 - og.width // 2, 940), og)
    o.save(destino)


def main(slugs):
    kits = json.load(open(os.path.join(AQUI, "kits.json"), encoding="utf-8"))
    if slugs:
        kits = [k for k in kits if k["slug"] in slugs]
    with tempfile.TemporaryDirectory() as t:
        for nome in (TOTEM, BACKDROP):
            urllib.request.urlretrieve(PUB + nome, os.path.join(t, nome))
        bd = os.path.join(t, "bd.mp4")
        ff("-ss", "12", "-t", "7", "-i", os.path.join(t, BACKDROP), "-vf",
           "scale=w='trunc(1920*(1+0.45*t/7)/2)*2':h=-2:eval=frame:flags=lanczos,"
           "crop=1920:1080:x='max(0,min(iw-1920,iw*0.52-960))':y='max(0,min(ih-1080,ih*0.30-540))',setsar=1,fps=30",
           "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", bd)
        totens = {}
        for k in kits:
            cota = k["cota_chave"]
            if cota not in totens:
                totens[cota] = os.path.join(t, f"totem-{cota}.mp4")
                ff("-ss", str(JANELA[cota]), "-t", "8", "-i", os.path.join(t, TOTEM), "-vf",
                   "scale=w='trunc(1920*(1+0.30*t/8)/2)*2':h=-2:eval=frame:flags=lanczos,"
                   "crop=1920:1080:x='max(0,min(iw-1920,iw*0.485-960))':y='(ih-1080)/2',"
                   "eq=brightness=0.02:contrast=1.05,setsar=1,fps=30,fade=t=in:st=0:d=0.6",
                   "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", totens[cota])
            png, fim, saida, capa = (os.path.join(t, f"{k['slug']}.{e}") for e in ("png", "fim.mp4", "mp4", "jpg"))
            tela_final(k, png)
            ff("-loop", "1", "-t", "4", "-i", png, "-vf", "scale=1920:1080,setsar=1,fps=30,fade=t=out:st=3.4:d=0.6",
               "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", fim)
            ff("-i", totens[cota], "-i", bd, "-i", fim, "-filter_complex",
               "[0][1]xfade=transition=fade:duration=0.7:offset=7.3[a];[a][2]xfade=transition=fade:duration=0.7:offset=13.6,format=yuv420p",
               "-c:v", "libx264", "-crf", "20", "-preset", "slow", "-movflags", "+faststart", saida)
            ff("-ss", "3", "-i", saida, "-frames:v", "1", "-q:v", "3", capa)
            for arq, tipo in ((saida, "video/mp4"), (capa, "image/jpeg"), (png, "image/png")):
                with open(arq, "rb") as f:
                    supabase("POST", f"/storage/v1/object/fotos/patrocinio/videos/{os.path.basename(arq)}", f.read(),
                             {"Content-Type": tipo, "x-upsert": "true", "cache-control": "3600"}, bruto=True)
            print(f"vídeo pronto: {k['slug']}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
