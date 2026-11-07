"""Фоновая музыка для роликов: бодрый chill-hip-hop бит (как в финансовых Reels), генерируется кодом — без лицензий.
92 BPM, Am7 – Fmaj7 – C – G: бочка, клэп, хэты, бас, электропиано (FM). Сразу с первой секунды, без долгого вступления.
    python3 pipeline/beat.py out.wav 30     # прослушать 30 секунд"""
import math, sys, wave
import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100


def _bp(x, lo, hi, sr=SR, order=2):
    return sosfilt(butter(order, [lo, hi], "band", fs=sr, output="sos"), x)


def _hp(x, f, sr=SR, order=2):
    return sosfilt(butter(order, f, "high", fs=sr, output="sos"), x)


def _lp(x, f, sr=SR, order=2):
    return sosfilt(butter(order, f, "low", fs=sr, output="sos"), x)


def hz(n): return 440 * 2 ** ((n - 69) / 12)


def beat(dur, sr=SR, bpm=92, seed=3, energy=1.):
    n = int(dur * sr); rg = np.random.default_rng(seed)
    drums, bass, keys = np.zeros(n), np.zeros(n), np.zeros(n)
    duck = np.ones(n)
    spb = 60 / bpm; bar = spb * 4
    def add(buf, t0, sig):
        i = int(t0 * sr)
        if i >= n: return
        j = min(n, i + len(sig)); buf[i:j] += sig[:j - i]
    # заготовки ударных
    tk = np.arange(int(.45 * sr)) / sr
    kick = np.sin(2 * np.pi * (48 * tk + 95 / 22 * (1 - np.exp(-tk * 22)))) * np.exp(-tk * 7.5)
    kick += .25 * np.sin(2 * np.pi * 52 * tk) * np.exp(-tk * 4); kick = np.tanh(kick * 1.6)
    ts = np.arange(int(.3 * sr)) / sr
    nz = rg.standard_normal(len(ts))
    clap = _bp(nz, 900, 5000) * (np.exp(-ts * 22) + .6 * np.exp(-np.maximum(ts - .012, 0) * 30) * (ts > .012) + .5 * np.exp(-np.maximum(ts - .024, 0) * 26) * (ts > .024))
    clap += .35 * np.sin(2 * np.pi * 190 * ts) * np.exp(-ts * 28)
    th = np.arange(int(.06 * sr)) / sr
    hat = _hp(rg.standard_normal(len(th)), 7000) * np.exp(-th * 70)
    toh = np.arange(int(.25 * sr)) / sr
    ohat = _hp(rg.standard_normal(len(toh)), 6000) * np.exp(-toh * 14)
    # аккорды: Am7 – Fmaj7 – C(add9) – G6
    chords = [(57, [57, 60, 64, 67]), (53, [53, 57, 60, 64]), (48, [55, 60, 62, 64]), (55, [55, 59, 62, 64])]

    def ep(f, d, amp):
        t = np.arange(int(d * sr)) / sr
        idx = 1.6 * np.exp(-t * 6)
        s = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * t)) + .18 * np.sin(4 * np.pi * f * t) * np.exp(-t * 3)
        env = np.minimum(1, t / .006) * np.exp(-t * 1.6) * np.clip((d - t) / .08, 0, 1)
        return amp * s * env * (1 + .15 * np.sin(2 * np.pi * 5 * t))

    def bassn(f, d, amp):
        t = np.arange(int(d * sr)) / sr
        s = np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t)
        return amp * np.tanh(1.3 * s) * np.minimum(1, t / .01) * np.clip((d - t) / .05, 0, 1) * np.exp(-t * 1.2)

    t = 0.; k = 0
    while t < dur:
        root, ch = chords[k % 4]
        # ударные: бочка 1, «и» 2, 3 (+ подбивка), клэп 2 и 4, хэты восьмыми, открытый хэт на «и» 4
        for b in (0, 1.5, 2, 2.75 if k % 2 else None):
            if b is None: continue
            add(drums, t + b * spb, kick * (1 if b in (0, 2) else .75))
            i = int((t + b * spb) * sr); j = min(n, i + int(.28 * sr))
            if i < n: duck[i:j] = np.minimum(duck[i:j], .45 + .55 * np.linspace(0, 1, j - i) ** .7)
        for b in (1, 3): add(drums, t + b * spb, .55 * clap)
        for e in range(8):
            if e == 7 and k % 2 == 1: add(drums, t + 3.5 * spb, .22 * ohat); continue
            add(drums, t + e * spb / 2 + (.012 if e % 2 else 0), (.16 if e % 2 else .1) * hat)
        if k % 4 == 3:                                   # рулон хэтов перед новым кругом
            for r in range(4): add(drums, t + 3.5 * spb + r * spb / 8, .1 * hat)
        # бас
        for b, d in ((0, 1.3), (1.5, .45), (2, 1.2), (3.5, .45)):
            add(bass, t + b * spb, bassn(hz(root - 24 + (7 if b == 3.5 else 0)), d * spb, .55))
        # электропиано: аккорд на 1, отбивки на «и» 2 и 4
        for b, a in ((0, .16), (1.5, .09), (3.5, .08)):
            for m_, note in enumerate(ch):
                add(keys, t + b * spb + m_ * .008, ep(hz(note), (2.2 if b == 0 else .7) * spb, a))
        t += bar; k += 1
    keys = _lp(keys, 3800) * duck
    mix = drums * .9 * energy + _lp(bass, 600) * duck + keys
    mix = _hp(mix, 30)
    return (mix / (np.max(np.abs(mix)) + 1e-6)).astype(np.float32)


def write(path, x, sr=SR):
    with wave.open(path, "w") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


if __name__ == "__main__":
    write(sys.argv[1], beat(float(sys.argv[2]) if len(sys.argv) > 2 else 30))
