"""Синтез-звуки v2 (кодом, без сэмплов): переходы, касса, монеты, дверь, мотор, телефон, печать, отказ/одобрено,
бумага, ручка, клавиатура, фон салона/двора. sfx(kind) -> mono float32 @44100.
"""
import math
import numpy as np
from scipy.signal import butter, lfilter

SR = 44100


def _t(d): return np.arange(int(d * SR)) / SR
def _env(n, a, d): t = np.arange(n) / SR; return np.minimum(1, t / max(1e-4, a)) * np.exp(-t / d)
def _bp(x, lo, hi): b, a = butter(2, [lo / (SR / 2), min(.99, hi / (SR / 2))], "band"); return lfilter(b, a, x)
def _lp(x, f): b, a = butter(2, f / (SR / 2), "low"); return lfilter(b, a, x)
def _hp(x, f): b, a = butter(2, f / (SR / 2), "high"); return lfilter(b, a, x)
def _n(n, seed): return np.random.default_rng(seed).normal(0, 1, n)
def _norm(x, peak): return x / (np.max(np.abs(x)) + 1e-9) * peak


def _bell(f, d, parts=((1, 1, 1), (.5, 2.76, .5), (.3, 5.4, .3))):
    t = _t(d); return sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t / (d * dd * .4)) for a, m, dd in parts)


def whoosh(seed=1, d=.42, up=True):
    n = int(d * SR); t = np.arange(n) / SR; x = _n(n, seed)
    env = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
    out = np.zeros(n); step = 1024
    for k in range(0, n, step):  # полоса едет вверх/вниз — «вжух»
        u = k / n if up else 1 - k / n; c = 300 + 3500 * u ** 1.5
        out[k:k + step] = _bp(x[k:k + step + 2048], c * .6, c * 1.6)[:len(out[k:k + step])]
    return _norm(out * env, .55)


def sfx(kind):
    if kind.startswith("whoosh"):
        v = int(kind[-1]) if kind[-1].isdigit() else 1
        return whoosh(v, (.36, .42, .5)[v % 3], v % 2 == 1)
    if kind == "swoosh_in":  # короткий для выскакивающего текста
        return whoosh(7, .18, True) * .6
    if kind == "pop2":
        t = _t(.09); f = 1400 * np.exp(-t * 40) + 300
        return .45 * np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(len(t), .001, .025)
    if kind == "cash":  # касса: щелчок ящика + звонок
        t = _t(1.1); x = np.zeros(len(t))
        cl = _bp(_n(int(.05 * SR), 3), 1500, 6000) * _env(int(.05 * SR), .0005, .01); x[:len(cl)] += cl * .8
        dr = _bp(_n(int(.25 * SR), 4), 200, 1500) * _env(int(.25 * SR), .01, .06); i = int(.06 * SR); x[i:i + len(dr)] += dr * .6
        b = _bell(2093, .9); i = int(.12 * SR); x[i:i + len(b)] += b * .35
        return _norm(x, .6)
    if kind == "coins":
        x = np.zeros(int(1.0 * SR)); rng = np.random.default_rng(5)
        for k in range(9):
            f = rng.uniform(3000, 6200); b = _bell(f, .25, ((1, 1, 1), (.6, 1.47, .6), (.4, 2.09, .4)))
            i = int((k * .07 + rng.uniform(0, .04)) * SR); L = min(len(b), len(x) - i); x[i:i + L] += b[:L] * rng.uniform(.4, 1)
        return _norm(x, .45)
    if kind == "door":  # хлопок двери машины
        t = _t(.5); th = np.sin(2 * np.pi * np.cumsum(90 * np.exp(-t * 8) + 45) / SR) * _env(len(t), .002, .09)
        cl = _bp(_n(len(t), 6), 800, 4000) * _env(len(t), .0005, .015)
        rat = _bp(_n(len(t), 7), 2000, 5000) * _env(len(t), .03, .05) * .3
        return _norm(th + .5 * cl + rat, .9)
    if kind == "engine":  # старт + холостые
        t = _t(1.8); f = np.where(t < .5, 12 + 30 * t, 27 - 4 * np.clip(t - .5, 0, 1))
        ph = 2 * np.pi * np.cumsum(f) / SR
        x = np.sign(np.sin(ph)) * .4 + np.sin(2 * ph) * .3 + _lp(_n(len(t), 8), 400) * .3
        x = _lp(x, 900) * np.minimum(1, t / .15) * np.clip((1.8 - t) / .4, 0, 1)
        return _norm(x, .5)
    if kind == "drive":  # проезд
        t = _t(2.2); f = 30 + 10 * np.tanh((t - 1.1) * 2)
        x = _lp(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * .3 + _n(len(t), 9) * .5, 700)
        return _norm(x * np.exp(-((t - 1.1) / .55) ** 2), .5)
    if kind == "tap":
        t = _t(.04); return .4 * _bp(_n(len(t), 10), 1500, 5000) * _env(len(t), .0003, .006) + .2 * np.sin(2 * np.pi * 180 * t) * _env(len(t), .0005, .01)
    if kind == "notif":
        x = np.zeros(int(.7 * SR)); a = _bell(1568, .35, ((1, 1, 1), (.2, 2, .5))); b = _bell(2093, .5, ((1, 1, 1), (.2, 2, .5)))
        x[:len(a)] += a; i = int(.12 * SR); x[i:i + len(b)] += b; return _norm(x, .4)
    if kind == "stamp":  # удар печати
        t = _t(.5); th = np.sin(2 * np.pi * np.cumsum(120 * np.exp(-t * 20) + 55) / SR) * _env(len(t), .001, .07)
        sl = _bp(_n(len(t), 11), 300, 3000) * _env(len(t), .0005, .03)
        return _norm(th + .6 * sl, .95)
    if kind == "buzzer":
        t = _t(.55); x = (np.sign(np.sin(2 * np.pi * 110 * t)) + .5 * np.sign(np.sin(2 * np.pi * 116 * t)))
        return _norm(_lp(x, 1800) * np.minimum(1, t / .01) * np.clip((.55 - t) / .08, 0, 1), .32)
    if kind == "success":
        x = np.zeros(int(1.0 * SR))
        for k, f in enumerate((1047, 1319, 1568, 2093)):
            b = _bell(f, .7, ((1, 1, 1), (.3, 2, .4))); i = int(k * .08 * SR); x[i:i + len(b)] += b * (.8 if k < 3 else 1)
        return _norm(x, .4)
    if kind == "paper":
        t = _t(.35); x = _bp(_n(len(t), 12), 1500, 9000); am = 1 + np.sin(2 * np.pi * 23 * t) * .6
        return _norm(x * am * np.sin(np.pi * t / .35) ** 1.5, .3)
    if kind == "pen":
        t = _t(.9); x = _bp(_n(len(t), 13), 2500, 8000)
        am = np.clip(np.sin(2 * np.pi * 7 * t) + .3, 0, 1) * (.6 + .4 * np.sin(2 * np.pi * 2.3 * t))
        return _norm(x * am * np.minimum(1, t / .05) * np.clip((.9 - t) / .1, 0, 1), .18)
    if kind == "typing":
        x = np.zeros(int(1.2 * SR)); rng = np.random.default_rng(14); s = 0.
        while s < 1.1:
            c = _bp(_n(int(.03 * SR), int(s * 1000)), 1500, 6000) * _env(int(.03 * SR), .0003, .006); i = int(s * SR); x[i:i + len(c)] += c * rng.uniform(.5, 1)
            s += rng.uniform(.06, .14)
        return _norm(x, .25)
    if kind == "riser":  # нарастание к раскрытию
        t = _t(1.2); f = 200 + 1600 * (t / 1.2) ** 2
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * .3 + _hp(_n(len(t), 15), 2000) * (t / 1.2) * .4
        return _norm(x * (t / 1.2) ** 2, .35)
    if kind == "hit":  # низкий удар-акцент
        t = _t(.8); x = np.sin(2 * np.pi * np.cumsum(60 * np.exp(-t * 6) + 35) / SR) * _env(len(t), .002, .25)
        return _norm(x + .3 * _lp(_n(len(t), 16), 300) * _env(len(t), .001, .05), .9)
    if kind == "tick2":
        t = _t(.02); return .25 * _bp(_n(len(t), 17), 3000, 7000) * _env(len(t), .0003, .004)
    return np.zeros(1)


def ambience(kind, dur):
    """фоновая подложка: «salon» — гул зала, «yard» — улица (далёкий город + птицы)."""
    n = int(dur * SR); x = _n(n, 21 if kind == "salon" else 22)
    if kind == "salon":
        y = _lp(x, 500) * .5 + _bp(_n(n, 23), 300, 2500) * .08 * (1 + .5 * np.sin(2 * np.pi * .13 * np.arange(n) / SR))
    else:
        y = _lp(x, 300) * .6; rng = np.random.default_rng(24); t = 0.
        while t < dur - .5:
            L = int(.12 * SR); tt = np.arange(L) / SR; f = rng.uniform(3000, 4500)
            ch = np.sin(2 * np.pi * (f + 900 * np.sin(2 * np.pi * 18 * tt)) * tt) * np.sin(np.pi * tt / .12)
            i = int(t * SR); y[i:i + L] += ch * .08; t += rng.uniform(.8, 3.)
    return _norm(y, .12).astype(np.float32)
