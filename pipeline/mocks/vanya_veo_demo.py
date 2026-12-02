"""Пробник Вео-вставок «Дяди Вани»: клип Вео → вставка по шаблону (сценка / притча) → mp4 1080×1920.
python3 pipeline/mocks/vanya_veo_demo.py <template> <clip.mp4> <out.mp4> <sec> '<json prm>'"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import numpy as np
from PIL import Image
from pipeline.vanya_mont.kit import W, H
from pipeline.vanya_mont import templates as T

tpl, clip, out, sec, prm = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), json.loads(sys.argv[5])
FPS = 30; n = int(sec * FPS)
w, h = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                 "-of", "csv=p=0", clip], capture_output=True, text=True).stdout.strip().split(","))
sw = 1200 if w > h else 1080; sh = round(h * sw / w / 2) * 2
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", clip, "-t", str(sec), "-vf", f"fps={FPS},scale={sw}:{sh}",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-i", clip, "-map", "0:v", "-map", "1:a?", "-af", "volume=-8dB,afade=t=out:st=%.2f:d=0.4" % (sec - 0.4),
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                        "-t", str(sec), out], stdin=subprocess.PIPE)
fn = T.REGISTRY[tpl]; last = None
for i in range(n):
    raw = dec.stdout.read(sw * sh * 3)
    if len(raw) == sw * sh * 3: last = Image.frombytes("RGB", (sw, sh), raw)
    fr = fn(dict(prm, img=last), i / max(1, n - 1)).convert("RGB")
    enc.stdin.write(fr.tobytes())
enc.stdin.close(); enc.wait(); dec.kill(); print(out)
