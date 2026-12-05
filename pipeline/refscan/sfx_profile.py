"""Свои звуки «по образцу»: из нескольких примеров звука образца (ударная часть «остального» после Demucs)
берём усреднённую грубую форму — энергию в 24 полосах (по 1/3 октавы) кадрами 6 мс — и устойчивые тона,
и синтезируем НОВЫЙ звук с этой формой (шум со случайной фазой + синусы). Семплы образца не копируются:
у результата другая «начинка», совпадает только характер (полоса, атака, затухание, тон).

python3 sfx_profile.py perc.wav templates.json out_dir
templates.json: {"tick": [{"start": сек, "dur": сек, "lvl": дБ к голосу}, ...], ...}
Пишет <out_dir>/<вид>.wav и levels.json (медиана громкости вида относительно голоса — как у образца).
"""
import json
import subprocess
import sys
import wave

import numpy as np

SR = 48000
perc_p, tmpl_p, out = sys.argv[1:4]
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", perc_p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
perc = np.frombuffer(raw, np.float32)
T = json.load(open(tmpl_p))
N, HOP = 1024, int(0.006 * SR)
win = np.hanning(N)
ff = np.fft.rfftfreq(N, 1 / SR)
edges = np.geomspace(50, 18000, 25)
LEN = {"tick": 0.05, "click": 0.09, "glint": 0.16, "impact": 0.6, "thud": 0.38, "knock": 0.14}


def frames(x):
    return np.array([np.abs(np.fft.rfft(x[i:i + N] * win)) ** 2 for i in range(0, len(x) - N, HOP)])


def onset(x):
    e = np.abs(x)
    k = int(np.argmax(e > e.max() * 0.2))
    return max(0, k - int(0.004 * SR))


BIDX = []
for j in range(24):
    m = np.where((ff >= edges[j]) & (ff < edges[j + 1]))[0]
    BIDX.append(m if len(m) else np.array([int(np.argmin(np.abs(ff - np.sqrt(edges[j] * edges[j + 1]))))]))


def bands(P):
    return np.stack([P[:, BIDX[j]].mean(1) + 1e-14 for j in range(24)], 1)


def write(p, x):
    x = x / (np.abs(x).max() + 1e-9) * 0.9
    with wave.open(p, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        st = np.stack([x, x], -1)
        w.writeframes((st * 32767).astype(np.int16).tobytes())


rng = np.random.default_rng(11)
levels = {}
for kind, exs in T.items():
    L = LEN[kind]
    envs, specs = [], []
    nf = int(L / (HOP / SR)) + 1
    for e in exs:
        a = int(max(0, e["start"] - 0.10) * SR)
        seg = perc[a:a + int((L + 0.25) * SR) + N]
        P = frames(seg)
        Bp = bands(P)                                        # мощность по полосам, кадры
        floor = np.median(Bp[:8], 0)                         # фон до звука (музыка/остатки голоса)
        ex = np.maximum(Bp - floor * 2.0, 0)                 # только то, что поверх фона
        tot = ex.sum(1)
        if tot.max() <= 0:
            continue
        o = int(np.argmax(tot > tot.max() * 0.25))
        o = max(0, o - 1)
        X = ex[o:o + nf]
        if len(X) < nf:
            X = np.pad(X, ((0, nf - len(X)), (0, 0)))
        envs.append(X / X.max())
        specs.append(10 * np.log10(P.mean(0) + 1e-14))
    E = 10 * np.log10(np.mean(np.stack(envs), 0) + 1e-6)   # средняя форма (мощность), дБ к максимуму
    E[E < -45] = -120
    # огрубление по времени (среднее по 2 кадрам) — берём форму, а не точный рисунок
    E = (E + np.r_[E[:1], E[:-1]]) / 2
    # устойчивые тона: пики общего спектра, на 9+ дБ выше сглаженного, во всех примерах
    S = np.median(np.stack(specs), 0)
    sm = np.convolve(S, np.ones(25) / 25, "same")
    tones = [ff[i] for i in range(5, len(ff) - 5) if S[i] - sm[i] > 9 and S[i] == S[i - 4:i + 5].max() and 40 < ff[i] < 16000][:4]
    # синтез: шум со случайной фазой, мощность по полосам из E, + тона
    n = int(L * SR)
    y = np.zeros(n + N)
    for k in range(E.shape[0]):
        mag = np.zeros(len(ff))
        for j in range(24):
            mag[BIDX[j]] = 10 ** (E[k, j] / 20)
        spec = mag * np.exp(1j * rng.uniform(0, 2 * np.pi, len(ff)))
        fr = np.fft.irfft(spec, N) * win
        i = k * HOP
        if i + N > len(y):
            break
        y[i:i + N] += fr
    y = y[:n]
    env_t = 10 ** (E.max(1) / 20)
    t = np.arange(n) / SR
    for f0 in tones:
        amp = np.interp(t, np.arange(len(env_t)) * HOP / SR, env_t)
        y += np.sin(2 * np.pi * f0 * t) * amp * 0.5 * np.abs(y).max() / (amp.max() + 1e-9)
    if kind in ("tick", "click", "glint"):
        # короткие звуки у образца — вспышки по 8–15 мс в своей полосе (иногда двойные): строим из полосы первых кадров и
        # реального затухания/числа вспышек, а не из всего окна (иначе тянется фон)
        M = np.mean(np.stack(envs), 0)
        w = M[:3].mean(0)
        w = w / (w.max() + 1e-12)
        w[w < 0.08] = 0
        tot = M.sum(1)
        pk = [i for i in range(1, len(tot) - 1) if tot[i] >= tot[i - 1] and tot[i] >= tot[i + 1] and tot[i] > 0.35 * tot.max()][:3] or [0]
        x = rng.standard_normal(n + N)
        X = np.fft.rfft(x)
        fx = np.fft.rfftfreq(len(x), 1 / SR)
        g = np.zeros(len(fx))
        for j in range(24):
            g[(fx >= edges[j]) & (fx < edges[j + 1])] = np.sqrt(w[j])
        x = np.fft.irfft(X * g, len(x))[:n]
        t = np.arange(n) / SR
        tau = {"tick": 0.009, "click": 0.007, "glint": 0.014}[kind]
        if kind == "click" and len(pk) == 1:
            pk = [pk[0], pk[0] + max(1, round(0.014 / (HOP / SR)))]   # у образца щелчок двойной: вторая вспышка через ~14 мс
            tot = np.r_[tot, np.zeros(4)]; tot[pk[1]] = tot[pk[0]] * 0.45
        env = np.zeros(n)
        for i, p_ in enumerate(pk):
            t0 = p_ * HOP / SR
            env += np.where(t >= t0, np.exp(-(t - t0) / tau), 0) * (tot[p_] / tot.max())
        y = x * env
        print("   ", kind, "вспышек", len(pk), "через", [round(p_ * HOP / SR * 1000) for p_ in pk], "мс, полоса",
              [round(edges[j]) for j in range(24) if w[j] > 0.3])
    fade = np.ones(n)
    fade[-int(0.01 * SR):] = np.linspace(1, 0, int(0.01 * SR))
    write(f"{out}/{kind}.wav", y * fade)
    levels[kind] = float(np.median([e["lvl"] for e in exs]))
    print(kind, "примеров", len(envs), "тона", [round(x) for x in tones], "громкость к голосу", round(levels[kind], 1), "дБ")
json.dump(levels, open(f"{out}/levels.json", "w"), indent=1)
