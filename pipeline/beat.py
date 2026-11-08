"""Фоновая музыка для роликов — генерируется кодом, без лицензий. Несколько стилей на выбор:
  chill  — спокойный chill-hip-hop, 92 BPM (электропиано)
  trap   — бодрый трэп, 140 BPM: 808 с глайдом, быстрые хэты с рулонами, колокольчик-мелодия
  phonk  — фонк, 130 BPM: ковбелл-мелодия, жирная 808, перегруз
  house  — энергичный хаус/поп, 122 BPM: «бочка в пол», пианино, бас на офбитах
  hype   — «деньги/успех»: поп-хип-хоп 100 BPM, пиццикато + брасс-стабы
    python3 pipeline/beat.py out.wav 30 trap"""
import sys, wave
import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100


def _f(x, kind, f, order=2):
    return sosfilt(butter(order, f, kind, fs=SR, output="sos"), x)


def hz(n): return 440 * 2 ** ((n - 69) / 12)


def _t(d): return np.arange(int(d * SR)) / SR


def saw(f, t, top=7000):
    k = np.arange(1, max(2, int(top / max(f, 20))) + 1)
    return (np.sin(2 * np.pi * f * t[:, None] * k) / k).sum(1) * .55


def square(f, t, top=6000):
    k = np.arange(1, max(2, int(top / max(f, 20))) + 1, 2)
    return (np.sin(2 * np.pi * f * t[:, None] * k) / k).sum(1) * .7


class Track:
    def __init__(self, dur, bpm, seed=3):
        self.n = int(dur * SR); self.dur = dur; self.spb = 60 / bpm; self.rg = np.random.default_rng(seed)
        self.bus = {k: np.zeros(self.n) for k in ("drums", "bass", "music")}
        self.duck = np.ones(self.n)

    def add(self, bus, t0, sig, amp=1.):
        i = int(t0 * SR)
        if i >= self.n or i < 0: return
        j = min(self.n, i + len(sig)); self.bus[bus][i:j] += amp * sig[:j - i]

    def sidechain(self, t0, depth=.55, d=.25):
        i = int(t0 * SR); j = min(self.n, i + int(d * SR))
        if i < self.n: self.duck[i:j] = np.minimum(self.duck[i:j], 1 - depth + depth * np.linspace(0, 1, j - i) ** .7)

    # ---- инструменты
    def kick(self, hard=False):
        t = _t(.45); k = np.sin(2 * np.pi * (45 * t + (120 if hard else 95) / 22 * (1 - np.exp(-t * 22)))) * np.exp(-t * (6 if hard else 7.5))
        return np.tanh(k * (3 if hard else 1.6))

    def clap(self):
        t = _t(.3); nz = self.rg.standard_normal(len(t))
        e = np.exp(-t * 22) + .6 * np.exp(-np.maximum(t - .012, 0) * 30) * (t > .012) + .5 * np.exp(-np.maximum(t - .024, 0) * 24) * (t > .024)
        return _f(nz, "band", [900, 5200]) * e + .3 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 28)

    def hat(self, d=.05, open_=False):
        t = _t(.25 if open_ else d); return _f(self.rg.standard_normal(len(t)), "high", 7000) * np.exp(-t * (13 if open_ else 75))

    def b808(self, f, d, f_next=None, dist=1.4):
        t = _t(d); ff = np.full(len(t), f)
        if f_next: g = np.clip((t - d * .6) / (d * .4), 0, 1); ff = f * (f_next / f) ** g
        ph = 2 * np.pi * np.cumsum(ff) / SR
        return np.tanh(dist * np.sin(ph)) * np.minimum(1, t / .005) * np.exp(-t * .9) * np.clip((d - t) / .04, 0, 1)

    def ep(self, f, d):
        t = _t(d); idx = 1.6 * np.exp(-t * 6)
        s = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * t)) + .18 * np.sin(4 * np.pi * f * t) * np.exp(-t * 3)
        return s * np.minimum(1, t / .006) * np.exp(-t * 1.6) * np.clip((d - t) / .08, 0, 1)

    def bell(self, f, d):
        t = _t(d); s = np.sin(2 * np.pi * f * t + 2.2 * np.exp(-t * 5) * np.sin(2 * np.pi * f * 3.5 * t))
        return s * np.minimum(1, t / .003) * np.exp(-t * 3.2)

    def pluck(self, f, d, bright=3500):
        t = _t(d); s = _f(saw(f, t), "low", bright)
        return s * np.minimum(1, t / .004) * np.exp(-t * 7)

    def stab(self, f, d):
        t = _t(d); s = saw(f, t) + saw(f * 1.006, t)
        return _f(s, "low", 2600) * np.minimum(1, t / .01) * np.exp(-t * 5) * .6

    def cowbell(self, f, d):
        t = _t(d); s = square(f, t, 4000) + .7 * square(f * 1.48, t, 4000)
        return _f(s, "band", [500, 3500]) * np.minimum(1, t / .002) * np.exp(-t * 9)

    def piano(self, f, d):
        t = _t(d); s = sum(np.sin(2 * np.pi * f * k * t) * np.exp(-t * (2 + k)) / k for k in range(1, 6))
        return s * np.minimum(1, t / .004) * np.clip((d - t) / .05, 0, 1)

    def mix(self, drums=.9, bass=1., music=1., lp_music=4500):
        m = _f(self.bus["music"], "low", lp_music) * self.duck * music
        b = _f(self.bus["bass"], "low", 700) * self.duck * bass
        out = _f(self.bus["drums"] * drums + b + m, "high", 28)
        return (out / (np.max(np.abs(out)) + 1e-6)).astype(np.float32)


def chill(dur):
    T = Track(dur, 92); s = T.spb; bar = 4 * s
    chords = [(57, [57, 60, 64, 67]), (53, [53, 57, 60, 64]), (48, [55, 60, 62, 64]), (55, [55, 59, 62, 64])]
    k, t = 0, 0.
    while t < dur:
        root, ch = chords[k % 4]
        for b in (0, 1.5, 2) + ((2.75,) if k % 2 else ()):
            T.add("drums", t + b * s, T.kick(), 1 if b in (0, 2) else .75); T.sidechain(t + b * s)
        for b in (1, 3): T.add("drums", t + b * s, T.clap(), .55)
        for e in range(8): T.add("drums", t + e * s / 2 + (.012 if e % 2 else 0), T.hat(), .16 if e % 2 else .1)
        for b, d in ((0, 1.3), (1.5, .45), (2, 1.2), (3.5, .45)): T.add("bass", t + b * s, T.b808(hz(root - 24), d * s, dist=1.2), .5)
        for b, a in ((0, .16), (1.5, .09), (3.5, .08)):
            for i, nn in enumerate(ch): T.add("music", t + b * s + i * .008, T.ep(hz(nn), (2.2 if b == 0 else .7) * s), a)
        t += bar; k += 1
    return T.mix(lp_music=3800)


def trap(dur):
    T = Track(dur, 140); s = T.spb; bar = 4 * s
    roots = [45, 41, 43, 40]                           # Am F G Em
    mel = [(0, 76), (.5, 72), (1, 69), (1.75, 72), (2.5, 74), (3, 72), (3.5, 69)]
    k, t = 0, 0.
    while t < dur:
        r = roots[k % 4]
        for b in (0, 1.75, 2.5): T.add("drums", t + b * s, T.kick(True), .9); T.sidechain(t + b * s, .6)
        T.add("drums", t + 2 * s, T.clap(), .75)
        for e in range(16):
            if k % 2 == 1 and e in (14, 15):
                for r3 in range(3): T.add("drums", t + (e / 4 + r3 / 12) * s, T.hat(.03), .12)
            else: T.add("drums", t + e * s / 4, T.hat(.04), .13 if e % 2 == 0 else .08)
        nxt = roots[(k + 1) % 4]
        T.add("bass", t, T.b808(hz(r - 12), 1.5 * s), .9)
        T.add("bass", t + 1.75 * s, T.b808(hz(r - 12), 2.2 * s, hz(nxt - 12) if k % 2 else None), .8)
        for b, nn in mel: T.add("music", t + b * s, T.bell(hz(nn - (0 if k % 4 < 2 else 2)), .6 * s), .18)
        for nn in (r + 12, r + 15, r + 19): T.add("music", t, _f(saw(hz(nn), _t(bar)), "low", 1200) * np.exp(-_t(bar) * .6) * .15, 1)
        t += bar; k += 1
    return T.mix(drums=.95, lp_music=6000)


def phonk(dur):
    T = Track(dur, 130); s = T.spb; bar = 4 * s
    cow = [(0, 69), (.5, 69), (1, 72), (1.5, 69), (2, 74), (2.5, 72), (3, 69), (3.25, 67), (3.5, 69)]
    roots = [45, 45, 41, 43]
    k, t = 0, 0.
    while t < dur:
        for b in (0, 1, 2, 2.5, 3): T.add("drums", t + b * s, T.kick(True), .85 if b in (0, 2) else .6); T.sidechain(t + b * s, .5, .18)
        for b in (1, 3): T.add("drums", t + b * s, T.clap(), .7)
        for e in range(8): T.add("drums", t + e * s / 2, T.hat(), .12)
        T.add("bass", t, T.b808(hz(roots[k % 4] - 12), 3.8 * s, dist=2.6), .85)
        for b, nn in cow: T.add("music", t + b * s, T.cowbell(hz(nn), .35 * s), .22)
        t += bar; k += 1
    return T.mix(drums=1., lp_music=7000)


def house(dur):
    T = Track(dur, 122); s = T.spb; bar = 4 * s
    chords = [(57, [64, 69, 72, 76]), (53, [65, 69, 72, 77]), (48, [64, 67, 72, 76]), (55, [62, 67, 71, 74])]
    k, t = 0, 0.
    while t < dur:
        root, ch = chords[k % 4]
        for b in range(4): T.add("drums", t + b * s, T.kick(), 1); T.sidechain(t + b * s, .6, .22)
        for b in (1, 3): T.add("drums", t + b * s, T.clap(), .5)
        for b in range(4): T.add("drums", t + (b + .5) * s, T.hat(open_=True), .14)
        for e in range(16): T.add("drums", t + e * s / 4, T.hat(.03), .05)
        for b in range(4): T.add("bass", t + (b + .5) * s, T.pluck(hz(root - 24), .45 * s, 900), .7)
        for b in (0, .75, 1.5, 2.5, 3.25):
            for i, nn in enumerate(ch): T.add("music", t + b * s + i * .004, T.piano(hz(nn), .6 * s), .11)
        t += bar; k += 1
    return T.mix(drums=.85, lp_music=6500)


def hype(dur):
    T = Track(dur, 100); s = T.spb; bar = 4 * s
    chords = [(48, [60, 64, 67]), (45, [57, 60, 64]), (53, [57, 60, 65]), (55, [55, 59, 62, 67])]   # C Am F G
    pizz = [(0, 72), (.5, 76), (1, 79), (1.5, 76), (2, 77), (2.5, 76), (3, 74), (3.5, 72)]
    k, t = 0, 0.
    while t < dur:
        root, ch = chords[k % 4]
        for b in (0, .75, 2, 2.5): T.add("drums", t + b * s, T.kick(), .95); T.sidechain(t + b * s, .5)
        for b in (1, 3): T.add("drums", t + b * s, T.clap(), .65)
        for e in range(8): T.add("drums", t + e * s / 2 + (.01 if e % 2 else 0), T.hat(), .14 if e % 2 else .09)
        T.add("bass", t, T.b808(hz(root - 12), 1.4 * s, dist=1.3), .7); T.add("bass", t + 2 * s, T.b808(hz(root - 12), 1.4 * s, dist=1.3), .6)
        for b, nn in pizz: T.add("music", t + b * s, T.pluck(hz(nn - (0 if k % 2 == 0 else 2)), .35 * s, 4500), .13)
        if k % 2 == 0:
            for b in (0, 2.5):
                for nn in ch: T.add("music", t + b * s, T.stab(hz(nn), .5 * s), .12)
        t += bar; k += 1
    return T.mix(drums=.9, lp_music=6000)


STYLES = {"chill": chill, "trap": trap, "phonk": phonk, "house": house, "hype": hype}


def beat(dur, sr=SR, style="chill"):
    return STYLES[style](dur)


def write(path, x, sr=SR):
    with wave.open(path, "w") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


if __name__ == "__main__":
    write(sys.argv[1], beat(float(sys.argv[2]) if len(sys.argv) > 2 else 30, style=sys.argv[3] if len(sys.argv) > 3 else "chill"))
