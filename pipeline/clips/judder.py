"""Проверка клипа на «подлагивания»: замершие кадры (дыры в движении) в собранном mp4 (30 к/с).
Считает подряд идущие одинаковые кадры там, где вокруг есть движение. Замирание > 70 мс = клип перезаписать.
    python3 pipeline/clips/judder.py clip.mp4 [clip2.mp4 ...]"""
import subprocess, sys
import numpy as np

for path in sys.argv[1:]:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "scale=160:90,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, 90, 160).astype(np.int16)
    d = np.abs(np.diff(a, axis=0)).mean(axis=(1, 2))
    moving = np.convolve(d > 0.8, np.ones(9), "same") >= 5             # вокруг идёт движение
    frozen = (d < 0.15) & moving
    runs, s = [], None
    for i, f in enumerate(np.r_[frozen, False]):
        if f and s is None: s = i
        if not f and s is not None:
            if i - s >= 2: runs.append((s / 30, (i - s + 1) / 30 * 1000))
            s = None
    bad = [r for r in runs if r[1] > 70]
    print(f"{path}: замираний >70 мс: {len(bad)}" + ("  " + ", ".join(f"{t:.1f}с/{ms:.0f}мс" for t, ms in bad[:8]) if bad else "  — ок"))
