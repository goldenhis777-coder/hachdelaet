"""Своя лоу-фай подложка (без чужой музыки и без сервисов): электропиано, бас, мягкие барабаны, «винил».
    python3 pipeline/mk/lofi_bed.py out.wav [секунд=60] [bpm=84] [seed=1]"""
import sys, subprocess
import numpy as np

SR = 44100


def midi(n): return 440.0 * 2 ** ((n - 69) / 12)


def ep(freq, dur, vel=0.5):
    t = np.arange(int(dur * SR)) / SR
    env = (1 - np.exp(-t / 0.006)) * np.exp(-t / 1.1)
    tone = np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * 2 * freq * t) * np.exp(-t / 0.25) + 0.08 * np.sin(2 * np.pi * 3 * freq * t) * np.exp(-t / 0.12)
    return vel * env * tone * (1 + 0.06 * np.sin(2 * np.pi * 4.5 * t))


def kick(vel=0.9):
    t = np.arange(int(0.35 * SR)) / SR; f = 45 + 75 * np.exp(-t / 0.03)
    return vel * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.12)


def noise_hit(dur, decay, hp, vel, rng):
    n = rng.standard_normal(int(dur * SR)); t = np.arange(len(n)) / SR
    k = int(SR / hp); n = n - np.convolve(n, np.ones(k) / k, "same")          # грубый ВЧ-фильтр
    return vel * n * np.exp(-t / decay)


def lowpass(x, fc):
    a = np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); s = 0.0
    for i in range(len(x)): s = (1 - a) * x[i] + a * s; y[i] = s
    return y


def bed(seconds=60, bpm=84, seed=1):
    rng = np.random.default_rng(seed); beat = 60 / bpm; bar = 4 * beat
    prog = [[57, 60, 64, 67, 71], [53, 57, 60, 64, 67], [48, 55, 59, 64, 67], [55, 59, 62, 64, 69]]   # Am9 · Fmaj9 · Cmaj7 · G6/9
    roots = [45, 41, 48, 43]
    n = int(seconds * SR) + SR; L = np.zeros(n); R = np.zeros(n); B = np.zeros(n); D = np.zeros(n)
    t0 = 0.0; b = 0
    while t0 < seconds:
        ch = prog[b % 4]
        for hit, vel in ((0.0, 0.32), (1.5 * beat, 0.22), (2.5 * beat, 0.18)):
            for j, note in enumerate(ch):
                s = int((t0 + hit + 0.012 * j) * SR); w = ep(midi(note), bar - hit, vel * (0.9 if j else 1.0))
                e = min(n, s + len(w)); pan = 0.5 + 0.18 * (j - 2) / 2
                if e <= s: continue
                L[s:e] += w[:e - s] * (1 - pan); R[s:e] += w[:e - s] * pan
        tt = np.arange(int(bar * SR)) / SR; s = int(t0 * SR); e = min(n, s + len(tt))
        if e > s: B[s:e] += (0.45 * np.sin(2 * np.pi * midi(roots[b % 4]) * tt) * np.minimum(1, tt / 0.02) * np.exp(-tt / 2.5))[:e - s]
        for k in range(8):                                                          # барабаны, лёгкий свинг
            tk = t0 + k * beat / 2 + (0.06 * beat if k % 2 else 0); s = int(tk * SR)
            parts = []
            if k in (0, 5): parts.append(kick(0.8 if k == 0 else 0.55))
            if k in (2, 6): parts.append(noise_hit(0.18, 0.05, 1800, 0.22, rng))
            parts.append(noise_hit(0.05, 0.012, 7000, 0.05 + 0.03 * (k % 2 == 0), rng))
            for p in parts:
                e = min(n, s + len(p))
                if e > s: D[s:e] += p[:e - s]
        t0 += bar; b += 1
    vinyl = np.zeros(n); idx = rng.integers(0, n, int(seconds * 6)); vinyl[idx] = rng.uniform(-0.25, 0.25, len(idx))
    vinyl += 0.004 * rng.standard_normal(n)
    keys_l, keys_r = lowpass(L, 3200), lowpass(R, 3200)
    mixL = keys_l + 0.8 * B + 0.7 * lowpass(D, 6000) + vinyl
    mixR = keys_r + 0.8 * B + 0.7 * lowpass(D, 6000) + vinyl
    out = np.stack([mixL, mixR], 1)[:int(seconds * SR)]
    out = np.tanh(1.3 * out / (np.abs(out).max() + 1e-9)) * 0.8
    f = int(2 * SR); out[:f] *= np.linspace(0, 1, f)[:, None]; out[-f:] *= np.linspace(1, 0, f)[:, None]
    return out.astype(np.float32)


if __name__ == "__main__":
    out = sys.argv[1]; sec = float(sys.argv[2]) if len(sys.argv) > 2 else 60; bpm = float(sys.argv[3]) if len(sys.argv) > 3 else 84
    seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    x = bed(sec, bpm, seed)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", out], input=x.tobytes(), check=True)
    print("ok", out)
