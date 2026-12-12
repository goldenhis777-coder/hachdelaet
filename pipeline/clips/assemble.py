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
ap.add_argument("--rate", type=float, default=0.25)  # 12.12: снова 0.25× (быстро) + журнал кадров _v.json
a = ap.parse_args()
v, au = a.base + "_v.webm", a.base + "_a.webm"
LOG = a.base + "_v.json"            # 12.12: журнал кадров браузера (wall мс → mediaTime) → точная расстановка кадров, без лагов
os.makedirs(a.out, exist_ok=True)
out = os.path.join(a.out, os.path.basename(a.base) + ".mp4")
if os.path.exists(LOG):
    import json
    import numpy as np
    J = json.load(open(LOG)); Lg = np.array(J["log"], float); rate = J.get("rate", a.rate)
    pts = np.array([float(x) for x in subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "frame=best_effort_timestamp_time",
                    "-of", "csv=p=0", v], capture_output=True, text=True).stdout.split() if x not in ("", "N/A")])
    pts -= pts[0]
    wall = Lg[:, 0] / 1000.0; med = Lg[:, 1]
    # время в источнике для каждого записанного кадра: по журналу (кусочно-линейно), края — со скоростью rate
    mt = np.interp(pts + wall[0], wall, med, left=np.nan, right=np.nan)
    lo, hi = np.isnan(mt) & (pts + wall[0] < wall[0]), np.isnan(mt)
    mt[lo] = med[0] - (wall[0] - (pts[lo] + wall[0])) * rate
    hi &= ~lo; mt[hi] = med[-1] + ((pts[hi] + wall[0]) - wall[-1]) * rate
    mt = np.maximum.accumulate(mt)
    t_start, t_end = max(J["t0"], mt[0]), min(J["t1"], mt[-1])
    grid = np.arange(t_start, t_end, 1 / 30)
    pick = np.clip(np.searchsorted(mt, grid, side="right") - 1, 0, len(mt) - 1)     # последний кадр, показанный к моменту T
    W_, H_ = 1920, 1080
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", v, "-vf", f"scale={W_}:{H_}:flags=lanczos", "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           stdout=subprocess.PIPE)
    enc_cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W_}x{H_}", "-r", "30", "-i", "-"]
    if os.path.exists(au): enc_cmd += ["-i", au, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k", "-shortest"]
    enc = subprocess.Popen(enc_cmd + ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out],
                           stdin=subprocess.PIPE)
    cur, buf = -1, None; fs = W_ * H_ * 3
    for k in pick:
        while cur < k:
            raw = dec.stdout.read(fs)
            if len(raw) < fs: break
            buf = raw; cur += 1
        enc.stdin.write(buf)
    enc.stdin.close(); enc.wait(); dec.kill()
    print(out, f"(по журналу кадров: {len(pts)} кадров записи → {len(grid)} кадров 30 к/с, источник {t_start:.2f}–{t_end:.2f} с)")
    raise SystemExit(0)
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
