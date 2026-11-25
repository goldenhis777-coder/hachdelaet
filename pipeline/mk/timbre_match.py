"""Подгонка тембра (match EQ): звук одной модели окрашиваем как у другой — тот же голос Daniel, но v3 звучит «как v2».
Это обычная обработка звука (как Match EQ у звукорежиссёров), без клонирования: меняется только частотный баланс.

    python3 pipeline/mk/timbre_match.py learn <src.wav> <ref.wav> <profile.json>   # src — как есть (v3), ref — как надо (v2)
    python3 pipeline/mk/timbre_match.py apply <in.wav> <profile.json> <out.wav>
Профиль — кривая поправки по частотам (сглажена по 1/6 октавы, не больше ±max_db)."""
import json, subprocess, sys
import numpy as np
from scipy.signal import firwin2, fftconvolve

SR = 44100; N = 8192


def load(p):
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout, np.float32).copy()


def ltas(x):
    hop = N // 4; idx = np.arange(N)[None, :] + hop * np.arange((len(x) - N) // hop)[:, None]
    F = x[idx] * np.hanning(N); e = (F ** 2).mean(1); F = F[e > np.percentile(e, 40)]
    return 10 * np.log10((np.abs(np.fft.rfft(F, axis=1)) ** 2).mean(0) + 1e-12)


def smooth_oct(f, y, frac=6):
    out = np.empty_like(y)
    for i, fc in enumerate(f):
        if fc <= 0: out[i] = y[i]; continue
        lo, hi = fc * 2 ** (-0.5 / frac), fc * 2 ** (0.5 / frac); m = (f >= lo) & (f <= hi)
        out[i] = y[m].mean()
    return out


def learn(src, ref, max_db=8.0):
    f = np.fft.rfftfreq(N, 1 / SR); d = ltas(load(ref)) - ltas(load(src))
    band = (f >= 150) & (f <= 4000); d -= d[band].mean()                 # общую громкость не трогаем
    d = smooth_oct(f, d); d[f < 70] = d[np.argmin(np.abs(f - 70))]; d[f > 16000] = 0
    d = np.clip(d, -max_db, max_db)
    pts = np.unique(np.r_[0, np.geomspace(40, 20000, 120), SR / 2])
    return {"freq": pts.tolist(), "gain_db": np.interp(pts, f, d).tolist()}


def apply(x, prof, taps=4097):
    g = 10 ** (np.array(prof["gain_db"]) / 20); fr = np.array(prof["freq"]) / (SR / 2)
    h = firwin2(taps, fr, g)
    y = fftconvolve(x, h, mode="same").astype(np.float32)
    return y


if __name__ == "__main__":
    if sys.argv[1] == "learn":
        p = learn(sys.argv[2], sys.argv[3]); json.dump(p, open(sys.argv[4], "w"), indent=1)
        for fq, gd in zip(p["freq"], p["gain_db"]):
            if fq in (0,) or abs(np.log2(fq / 1000) * 3 % 1) < 0.06: pass
        print("профиль:", sys.argv[4])
    else:
        x = load(sys.argv[2]); y = apply(x, json.load(open(sys.argv[3])))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", sys.argv[4]], input=y.tobytes(), check=True)
        print("готово:", sys.argv[4])
