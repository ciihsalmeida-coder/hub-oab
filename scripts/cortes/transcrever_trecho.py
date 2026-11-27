"""Transcreve o começo de um vídeo do Drive (som da câmera) com faster-whisper e salva o texto no storage.

Uso: python scripts/cortes/transcrever_trecho.py <drive id> <minutos> <nome de saída>
Serve para achar falas que a mesa de som não gravou (ex.: começo da solenidade).
"""

import json
import os
import shutil
import subprocess
import sys
import urllib.request

from faster_whisper import WhisperModel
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


def main(file_id, minutos, nome):
    baixar_drive(file_id, "video.mp4")
    subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:format_tags=creation_time", "-of", "compact", "video.mp4"])
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-t", str(float(minutos) * 60), "-i", "video.mp4",
                    "-vn", "-ac", "1", "-ar", "16000", "audio.wav"], check=True)
    os.remove("video.mp4")
    modelo = WhisperModel("medium", device="cpu", compute_type="int8")
    segmentos, _ = modelo.transcribe("audio.wav", language="pt", vad_filter=True)
    falas = []
    for s in segmentos:
        falas.append({"inicio": round(s.start, 1), "fim": round(s.end, 1), "texto": s.text.strip()})
        print(f"[{s.start:7.1f}] {s.text.strip()}", flush=True)
    req = urllib.request.Request(
        f"{os.environ['SUPABASE_URL']}/storage/v1/object/cortes/testes-som/{nome}.json",
        data=json.dumps(falas, ensure_ascii=False).encode(), method="POST")
    req.add_header("apikey", os.environ["SUPABASE_SECRET_KEY"])
    req.add_header("Content-Type", "application/json")
    req.add_header("x-upsert", "true")
    urllib.request.urlopen(req, timeout=600).read()


if __name__ == "__main__":
    main(*sys.argv[1:])
