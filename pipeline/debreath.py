"""Убрать «задыхания» (шумные вдохи) из озвучки, не меняя тайминг (губы HeyGen не съезжают).
Вдох = безголосый шумный участок ≥ 0,15 с, средняя громкость, спектр 0,6–4,5 кГц, рядом с паузой (начало/конец фразы).
Такие места приглушаются на DB дБ с плавными краями 25 мс. Длина файла и всё остальное не меняется.
    python3 pipeline/debreath.py in.wav out.wav [--db 18] [--report rep.json]"""
import sys, json, subprocess, argparse
import numpy as np

ap = argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("out")
ap.add_argument("--db", type=float, default=18); ap.add_argument("--lp", type=float, default=0); ap.add_argument("--report"); ap.add_argument("--minlen", type=float, default=0.15)
A = ap.parse_args(); SR = 44100
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", A.inp, "-f", "f32le", "-acodec", "pcm_f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True).stdout
x = np.frombuffer(raw, np.float32).copy()
hop, win = int(0.01 * SR), int(0.03 * SR)
n = (len(x) - win) // hop
idx = np.arange(win)[None] + hop * np.arange(n)[:, None]
fr = x[idx] * np.hanning(win)[None]
rms = 20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-9)
ref = np.percentile(rms[rms > np.percentile(rms, 40)], 80)            # уровень речи
spec = np.abs(np.fft.rfft(fr, axis=1)); f = np.fft.rfftfreq(win, 1 / SR)
cen = (spec * f).sum(1) / (spec.sum(1) + 1e-9)
# голосовость: пик нормированной автокорреляции в диапазоне 70–400 Гц
ac = np.fft.irfft(np.abs(np.fft.rfft(fr, n=2 * win, axis=1)) ** 2, axis=1)[:, :win]
ac /= (ac[:, :1] + 1e-9)
lo, hi = int(SR / 400), int(SR / 70)
voiced = ac[:, lo:hi].max(1)
rel = rms - ref
cand = (voiced < 0.38) & (rel > -42) & (rel < -9) & (cen > 600) & (cen < 4500)
quiet = rel < -45
runs = []; s = None
for i, c in enumerate(np.r_[cand, False]):
    if c and s is None: s = i
    if not c and s is not None:
        if (i - s) * 0.01 >= A.minlen:
            near_pause = quiet[max(0, s - 12):s].any() or quiet[i:i + 12].any()
            next_voiced = (voiced[i:i + 15] > 0.5).any()
            if near_pause or next_voiced: runs.append((s * 0.01, i * 0.01 + 0.02, float(rel[s:i].mean())))
        s = None
g = np.ones(len(x), np.float32); k = 10 ** (-A.db / 20); fd = int(0.025 * SR)
for a, b, _ in runs:
    i0, i1 = int(a * SR), int(b * SR)
    g[i0:i1] = np.minimum(g[i0:i1], k)
    g[max(0, i0 - fd):i0] = np.minimum(g[max(0, i0 - fd):i0], np.linspace(1, k, i0 - max(0, i0 - fd)))
    g[i1:i1 + fd] = np.minimum(g[i1:i1 + fd], np.linspace(k, 1, len(g[i1:i1 + fd])))
if A.lp:   # вдох не глушим, а смягчаем: верх срезается (шипящая «задышка» → мягкий естественный вдох)
    lp = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", f"lowpass=f={A.lp}:poles=2,lowpass=f={A.lp}",
                                        "-f", "f32le", "-"], input=x.tobytes(), capture_output=True).stdout, np.float32)[:len(x)]
    m = (1 - g) / (1 - k)                                  # 0 вне вдоха, 1 внутри (с плавными краями)
    x = x * (1 - m) + lp * m
y = x * g
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "pcm_s16le", A.out], input=y.tobytes(), check=True)
print(f"вдохов приглушено: {len(runs)}, всего {sum(b - a for a, b, _ in runs):.1f} с")
if A.report: json.dump([{"t0": round(a, 2), "t1": round(b, 2), "db": round(d, 1)} for a, b, d in runs], open(A.report, "w"), indent=0)
