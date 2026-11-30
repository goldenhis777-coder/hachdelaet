"""Звуки монтажа (владелец 30.11.2026: «у Боша на схемах какой-то звук бывает»).
Все звуки синтезируются кодом (без чужих библиотек звуков и лицензий): поп, клик мыши, свуш, «дзынь» галочки,
«ошибка», тик счётчика, удар штампа. render(events, dur) → стерео-дорожка, которая подмешивается под голос в ep_v2.final.

События: {"t": сек от начала ролика, "k": вид, "db": поправка громкости, "p": высота (множитель), "pan": -1..1}.
Демо всех звуков: python3 pipeline/mk/sfx.py demo out.wav
"""
import sys, wave
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
RNG = np.random.default_rng(7)


def _t(d): return np.arange(int(d * SR)) / SR
def _db(x): return 10 ** (x / 20)
def _hp(x, f, o=2): return sosfilt(butter(o, f, "hp", fs=SR, output="sos"), x)
def _lp(x, f, o=2): return sosfilt(butter(o, f, "lp", fs=SR, output="sos"), x)
def _bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], "bp", fs=SR, output="sos"), x)


def _norm(x, peak_db):
    m = np.abs(x).max() or 1.0
    return (x / m * _db(peak_db)).astype(np.float32)


def _fade(x, a=0.002, r=0.01):
    na, nr = max(1, int(a * SR)), max(1, int(r * SR)); x = x.copy()
    x[:na] *= np.linspace(0, 1, na); x[-nr:] *= np.linspace(1, 0, nr); return x


def pop(p=1.0):
    """Мягкий «поп» появления элемента: тон скользит вверх, быстро гаснет."""
    t = _t(0.11); f0 = 520 * p
    f = f0 * (0.62 + 0.6 * (1 - np.exp(-t / 0.012)))
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = (1 - np.exp(-t / 0.0015)) * np.exp(-t / 0.028)
    x = (np.sin(ph) + 0.18 * np.sin(2 * ph)) * env
    n = _hp(RNG.standard_normal(len(t)), 2500) * np.exp(-t / 0.002) * 0.25
    return _norm(_fade(x + n), -15)


def click():
    """Клик мыши: нажатие + тихое отпускание."""
    def one(a):
        t = _t(0.03)
        n = _bp(RNG.standard_normal(len(t)), 1800, 7000) * np.exp(-t / 0.0018)
        s = np.sin(2 * np.pi * 3300 * t) * np.exp(-t / 0.0025) * 0.6
        return (n + s) * a
    x = np.zeros(int(0.09 * SR), np.float64)
    a = one(1.0); x[:len(a)] += a
    b = one(0.45); o = int(0.055 * SR); x[o:o + len(b)] += b[:len(x) - o]
    return _norm(_fade(x, 0.0005, 0.005), -17)


def whoosh(d=0.42, up=True):
    """Свуш: шум, полоса частот проезжает вверх (или вниз), громкость горбом."""
    n = int(d * SR); x = RNG.standard_normal(n + 4096)
    hop = 256; win = np.hanning(1024); out = np.zeros(n + 4096)
    freqs = np.fft.rfftfreq(1024, 1 / SR)
    for i in range(0, n, hop):
        u = i / n; fc = (350 + 2600 * u ** 1.4) if up else (2900 - 2500 * u ** 0.8)
        g = np.exp(-0.5 * ((np.log(freqs + 1) - np.log(fc)) / 0.55) ** 2)
        seg = x[i:i + 1024] * win
        out[i:i + 1024] += np.fft.irfft(np.fft.rfft(seg) * g) * win
    out = out[:n]; u = np.linspace(0, 1, n)
    env = np.sin(np.pi * np.clip(u / 0.62, 0, 1) * 0.5) ** 2 * np.where(u < 0.62, 1, np.cos(np.pi / 2 * (u - 0.62) / 0.38) ** 2)
    return _norm(_fade(out * env, 0.005, 0.03), -19)


def ding():
    """Галочка/успех: два коротких колокольчика вверх (до → соль)."""
    x = np.zeros(int(0.55 * SR))
    for f, o, a in ((1046.5, 0.0, 0.8), (1568.0, 0.075, 1.0)):
        t = _t(0.45); s = sum(w * np.sin(2 * np.pi * f * h * t) for h, w in ((1, 1), (2.0, 0.22), (3.0, 0.07)))
        s *= (1 - np.exp(-t / 0.002)) * np.exp(-t / 0.16) * a
        k = int(o * SR); x[k:k + len(s)] += s[:len(x) - k]
    return _norm(_fade(x), -19)


def error():
    """Крестик/ошибка: два низких мягких тона вниз."""
    x = np.zeros(int(0.3 * SR))
    for f, o in ((330, 0.0), (247, 0.12)):
        t = _t(0.13); s = np.tanh(2.2 * np.sin(2 * np.pi * f * t)) * np.exp(-t / 0.08) * (1 - np.exp(-t / 0.003))
        k = int(o * SR); x[k:k + len(s)] += s
    return _norm(_fade(_lp(x, 1800)), -21)


def tick():
    """Тик счётчика (цифры набегают)."""
    t = _t(0.012)
    x = np.sin(2 * np.pi * 5200 * t) * np.exp(-t / 0.0015) + _hp(RNG.standard_normal(len(t)), 4000) * np.exp(-t / 0.0008) * 0.5
    return _norm(_fade(x, 0.0002, 0.002), -27)


def thud():
    """Удар штампа: низкий «бум» + шлепок бумаги."""
    t = _t(0.3)
    f = 45 + 75 * np.exp(-t / 0.04); ph = 2 * np.pi * np.cumsum(f) / SR
    b = np.sin(ph) * np.exp(-t / 0.09)
    s = _bp(RNG.standard_normal(len(t)), 600, 4000) * np.exp(-t / 0.012) * 0.5
    return _norm(_fade(b + s, 0.0005, 0.03), -13)


BANK = {"pop": pop, "click": click, "whoosh": whoosh, "whoosh_dn": lambda: whoosh(0.38, up=False), "ding": ding,
        "error": error, "tick": tick, "thud": thud}
_cache = {}


def sound(k, p=1.0):
    key = (k, round(p, 3))
    if key not in _cache: _cache[key] = BANK[k](p) if k == "pop" else BANK[k]()
    return _cache[key]


def render(events, dur, gain_db=0.0):
    """Стерео float32 [n, 2] длиной dur сек: все события сложены, панорама по pan."""
    n = int(dur * SR) + SR; out = np.zeros((n, 2), np.float32)
    for e in events:
        x = sound(e["k"], e.get("p", 1.0)) * _db(e.get("db", 0.0) + gain_db)
        k = int(e["t"] * SR)
        if k < 0 or k >= n: continue
        x = x[:n - k]; pan = float(e.get("pan", 0.0))
        out[k:k + len(x), 0] += x * np.sqrt(0.5 * (1 - pan)) * 1.414
        out[k:k + len(x), 1] += x * np.sqrt(0.5 * (1 + pan)) * 1.414
    return out[:int(dur * SR)]


def write_wav(path, st):
    a = (np.clip(st, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(a.tobytes())


if __name__ == "__main__" and sys.argv[1:2] == ["demo"]:
    ev = []; t = 0.3
    for k in ("pop", "pop", "pop", "click", "whoosh", "whoosh_dn", "ding", "error", "thud"):
        ev.append({"t": t, "k": k, "p": 1.0 + 0.12 * len([e for e in ev if e["k"] == "pop"])}); t += 0.9
    for j in range(14): ev.append({"t": t + 0.9 * (1 - (1 - j / 14) ** 2), "k": "tick"})
    write_wav(sys.argv[2], render(ev, t + 1.5)); print(sys.argv[2])
