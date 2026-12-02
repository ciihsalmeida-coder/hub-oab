"""Tira uma folha de quadros (12 por vídeo) de vídeos do Drive e sobe no storage, para escolher trechos a olho.

Uso: python scripts/patrocinio/quadros.py <drive id> [<drive id> ...]
Saída: fotos/patrocinio/quadros/<drive id>.jpg (folha) e .txt (duração e tempos de cada quadro).
"""

import json
import os
import subprocess
import sys
import tempfile
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from marcas import drive, supabase  # noqa: E402


def main(ids):
    for vid in ids:
        with tempfile.TemporaryDirectory() as pasta:
            caminho = os.path.join(pasta, "v.mp4")
            req = urllib.request.Request(f"https://www.googleapis.com/drive/v3/files/{vid}?alt=media&supportsAllDrives=true")
            from marcas import token_drive
            req.add_header("Authorization", f"Bearer {token_drive()}")
            with urllib.request.urlopen(req, timeout=3600) as r, open(caminho, "wb") as f:
                while bloco := r.read(8 * 1024 * 1024):
                    f.write(bloco)
            dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", caminho],
                                       capture_output=True, text=True).stdout.strip() or 0)
            tempos = [dur * (i + 0.5) / 12 for i in range(12)]
            quadros = []
            for i, t in enumerate(tempos):
                q = os.path.join(pasta, f"q{i:02d}.jpg")
                subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", caminho, "-frames:v", "1",
                                "-vf", "scale=640:-2,drawtext=text='%d s':x=8:y=8:fontsize=28:fontcolor=yellow:box=1:boxcolor=black@0.6" % t,
                                q], check=True)
                quadros.append(q)
            folha = os.path.join(pasta, "folha.jpg")
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", os.path.join(pasta, "q%02d.jpg"),
                            "-vf", "tile=4x3", "-frames:v", "1", "-q:v", "4", folha], check=True)
            with open(folha, "rb") as f:
                supabase("POST", f"/storage/v1/object/fotos/patrocinio/quadros/{vid}.jpg", f.read(),
                         {"Content-Type": "image/jpeg", "x-upsert": "true"}, bruto=True)
            supabase("POST", f"/storage/v1/object/fotos/patrocinio/quadros/{vid}.txt",
                     json.dumps({"duracao": dur, "tempos": tempos}).encode(),
                     {"Content-Type": "text/plain", "x-upsert": "true"}, bruto=True)
            print(f"{vid}: {dur:.0f} s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
