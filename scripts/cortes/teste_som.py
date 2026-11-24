"""Teste manual: gera versões do som de um trecho para comparar (mesa x câmera, com e sem limpeza).

Uso: python scripts/cortes/teste_som.py <drive id do áudio da mesa> <drive id do vídeo> <início no áudio (s)> <duração (s)> <atraso (s)> <url do corte>
Saída: pasta "versoes" com um mp4 por versão (imagem do corte publicado + som de teste) e o relatório de níveis.
"""

import json
import os
import shutil
import subprocess
import sys
import urllib.request

from google.auth.transport.requests import Request
from google.oauth2 import service_account


def baixar_drive(file_id, destino):
    cred = service_account.Credentials.from_service_account_info(
        json.loads(os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"]),
        scopes=["https://www.googleapis.com/auth/drive.readonly"],
    )
    cred.refresh(Request())
    req = urllib.request.Request(f"https://www.googleapis.com/drive/v3/files/{file_id}?alt=media&supportsAllDrives=true")
    req.add_header("Authorization", f"Bearer {cred.token}")
    with urllib.request.urlopen(req, timeout=3600) as r, open(destino, "wb") as f:
        shutil.copyfileobj(r, f, 8 * 1024 * 1024)


def ff(*args):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *args], check=True)


def dfn(entrada, nome):
    os.makedirs("dfn", exist_ok=True)
    subprocess.run(["deepFilter", entrada, "-o", "dfn"], check=True, timeout=900)
    saida = os.path.join("dfn", [f for f in os.listdir("dfn") if f.startswith(os.path.splitext(os.path.basename(entrada))[0])][0])
    final = f"{nome}.wav"
    shutil.move(saida, final)
    return final


def main(audio_id, video_id, inicio, dur, atraso, corte_url):
    inicio, dur, atraso = float(inicio), float(dur), float(atraso)
    os.makedirs("versoes", exist_ok=True)
    baixar_drive(audio_id, "mesa.wav")
    baixar_drive(video_id, "camera.mp4")
    urllib.request.urlretrieve(corte_url, "corte.mp4")
    subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=index,codec_type,channels", "-of", "compact", "camera.mp4"])

    pre = "highpass=f=80,loudnorm=I=-20:TP=-3:LRA=11"
    ff("-ss", str(inicio), "-t", str(dur), "-i", "mesa.wav", "-ac", "1", "-ar", "48000", "-af", pre, "mesa_bruto.wav")
    # Câmera: só os 2 primeiros canais (microfone), na mesma janela de tempo.
    ff("-ss", str(inicio + atraso), "-t", str(dur), "-i", "camera.mp4", "-vn", "-af", "pan=mono|c0=0.5*c0+0.5*c1," + pre, "-ar", "48000", "cam_bruto.wav")
    mesa_dfn = dfn("mesa_bruto.wav", "mesa_dfn")
    cam_dfn = dfn("cam_bruto.wav", "cam_dfn")

    fim = "loudnorm=I=-16:TP=-1.5:LRA=11"
    agudo = "equalizer=f=3000:t=q:w=1:g=5,highshelf=f=6000:g=4,"
    versoes = {
        "1-mesa-sem-limpeza": ("mesa_bruto.wav", fim),
        "2-mesa-limpa": (mesa_dfn, "highpass=f=80," + fim),
        "3-mesa-limpa-mais-clara": (mesa_dfn, "highpass=f=80," + agudo + fim),
        "4-camera-limpa": (cam_dfn, "highpass=f=80," + fim),
        "5-camera-limpa-mais-clara": (cam_dfn, "highpass=f=80," + agudo + fim),
    }
    for nome, (fonte, filtro) in versoes.items():
        ff("-i", "corte.mp4", "-i", fonte, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-af", filtro,
           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", f"versoes/{nome}.mp4")
        r = subprocess.run(["ffmpeg", "-nostdin", "-i", f"versoes/{nome}.mp4", "-af", "astats=reset=0", "-vn", "-f", "null", "-"],
                           capture_output=True, text=True).stderr
        linhas = [l.split("]")[-1].strip() for l in r.splitlines() if "RMS level dB" in l or "Noise floor dB" in l]
        print(nome, linhas[-2:])
        with open(f"versoes/{nome}.mp4", "rb") as arq:
            req = urllib.request.Request(
                f"{os.environ['SUPABASE_URL']}/storage/v1/object/cortes/testes-som/{nome}.mp4", data=arq.read(), method="POST")
            req.add_header("apikey", os.environ["SUPABASE_SECRET_KEY"])
            req.add_header("Content-Type", "video/mp4")
            req.add_header("x-upsert", "true")
            urllib.request.urlopen(req, timeout=600).read()


if __name__ == "__main__":
    main(*sys.argv[1:])
