"""Собрать кусок из записи браузера (pipeline/clips/browser_record.js): <id>_v.webm (видео на 0.25×) + <id>_a.webm (звук 1×)
→ <out>/<id>.mp4 (1920×1080, 30 к/с, H.264 CRF 18, AAC 192k).

    python3 pipeline/clips/assemble.py /mnt/user-data/uploads/Downloads/<id> <out_dir> [--dur 6] [--rate 0.25]
"""
import argparse
import os
import subprocess

ap = argparse.ArgumentParser()
ap.add_argument("base", help="путь без суффикса: …/<id> (рядом лежат <id>_v.webm и <id>_a.webm)")
ap.add_argument("out")
ap.add_argument("--dur", type=float, help="длина куска, с (по умолчанию — по звуку)")
ap.add_argument("--rate", type=float, default=0.1)   # 12.12: запись на 0.1× (без подлагиваний)
a = ap.parse_args()
v, au = a.base + "_v.webm", a.base + "_a.webm"
os.makedirs(a.out, exist_ok=True)
out = os.path.join(a.out, os.path.basename(a.base) + ".mp4")
cmd = ["ffmpeg", "-v", "error", "-y", "-i", v]
has_a = os.path.exists(au)
if has_a:
    cmd += ["-i", au]
cmd += ["-filter_complex", f"[0:v]setpts=(PTS-STARTPTS)*{a.rate},fps=30,scale=1920:1080:flags=lanczos,format=yuv420p[v]", "-map", "[v]"]
if has_a:
    cmd += ["-map", "1:a", "-c:a", "aac", "-b:a", "192k"]
if a.dur:
    cmd += ["-t", str(a.dur)]
elif has_a:
    cmd += ["-shortest"]
cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-movflags", "+faststart", out]
subprocess.run(cmd, check=True)
print(out)
