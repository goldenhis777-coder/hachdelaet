"""Звуки монтажа — как у КриптоБоша (разбор 30.11.2026 по трём роликам: «10 000 часов в трейдинге» — главный образец,
«Если у вас всего $50…», «Трейдинг = математика»; звук снимался в браузере анализом спектра, сами ролики не скачивали).

Что у Боша звучит и как (подробно — docs/channels/markets.md, «АРСЕНАЛ МОНТАЖА», правило 8):
  pik     — главный звук: короткий высокий «пик» на появление предмета схемы (точка, плашка, клетка, иконка, цифра,
            пометка на графике). Тон 2,75 кГц + гармоники 5,5 и 8,25 кГц, ≈45 мс, ОДНОЙ высоты на всех элементах.
            В очереди (клетки таблицы, ряд иконок) — тот же пик каждые 0,12–0,25 с.
  bloop   — низкий «блуп» ≈0,5–0,6 кГц, ≈90 мс (тон чуть вверх, хвост вниз): крупная плашка/подпись, пометка на графике.
  tick    — тик счётчика (цифра набегает), широкий щелчок 1–6 кГц, ≈75 мс между тиками; тише пика.
  click   — щелчок мыши (клик курсора по ячейке/графику) — тихий.
  whoosh  — светлый свуш (шум до 9 кГц) — редко: смена одного графика/картинки на следующую внутри блока.
  thud    — низкий удар (штамп, крупный титр).
Склейки (ведущий ↔ схема ↔ новость), переезды камеры, сам показ графика и ведущий — БЕЗ звука.
«Дзынь» на галочку и «ошибки» на крестик у Боша нет — галочка звучит обычным пиком.

Громкость каждого звука выставляется сама относительно нашего голоса (дикторская цепочка, −14 LUFS): мощность в своей
полосе в самом громком кадре 12 мс — как у Боша относительно его голоса (LEVEL ниже).

События render(): {"t": сек от начала ролика, "k": вид, "db": поправка громкости, "p": высота (множитель), "pan": -1..1}.
Демо: python3 pipeline/mk/sfx.py demo out.wav [голос.wav]   ·   уровни: python3 pipeline/mk/sfx.py levels
"""
import sys, wave
import numpy as np
from scipy.signal import butter, sosfilt, resample_poly

SR = 48000
RNG = np.random.default_rng(7)


def _t(d): return np.arange(int(d * SR)) / SR
def _db(x): return 10 ** (x / 20)
def _hp(x, f, o=2): return sosfilt(butter(o, f, "hp", fs=SR, output="sos"), x)
def _lp(x, f, o=2): return sosfilt(butter(o, f, "lp", fs=SR, output="sos"), x)
def _bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], "bp", fs=SR, output="sos"), x)


def _fade(x, a=0.002, r=0.01):
    na, nr = max(1, int(a * SR)), max(1, int(r * SR)); x = x.copy()
    x[:na] *= np.linspace(0, 1, na); x[-nr:] *= np.linspace(1, 0, nr); return x


# ---------------- звуки ----------------
def pik(p=1.0):
    """Пик появления предмета: 2,75 кГц + 5,5 + 8,25 кГц (у Боша верхняя гармоника самая сильная, вокруг неё — «воздух»
    6–9,5 кГц), ровный колокол ≈50 мс с быстрым концом."""
    d = 0.09; t = _t(d); f0 = 2750 * p; T = 0.04
    env = np.where(t < T, np.sin(np.pi * np.clip(t / T, 0, 1)), 0.0) + np.where(t > 0.028, 0.06 * np.exp(-(t - 0.028) / 0.02), 0.0)
    f3 = 3 * f0 * (0.93 + 0.07 * (1 - np.exp(-t / 0.006)))                 # верхняя гармоника чуть «въезжает» снизу
    x = (0.50 * np.sin(2 * np.pi * f0 * t) + 0.56 * np.sin(2 * np.pi * 2 * f0 * t + 0.7)
         + 1.00 * np.sin(2 * np.pi * np.cumsum(f3) / SR + 1.9)) * env
    air = _bp(RNG.standard_normal(len(t)), 6000 * p, 9000 * min(p, 1.05), 3) * env * 0.5
    clk = _bp(RNG.standard_normal(len(t)), 2000, 4000) * np.exp(-t / 0.004) * 0.3
    return _fade(x + air + clk, 0.001, 0.004)


def bloop(p=1.0):
    """Низкий блуп крупной плашки: тон быстро едет ≈360→720 Гц (25 мс), потом хвост вниз к ≈330 Гц; тело ≈40 мс + тихий хвост."""
    t = _t(0.16); f0 = 560 * p
    f = f0 * np.where(t < 0.025, 0.64 + 0.64 * t / 0.025, 1.28 - 0.69 * np.clip((t - 0.025) / 0.065, 0, 1))
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = (1 - np.exp(-t / 0.0015)) * (np.exp(-t / 0.012) + 0.13 * np.exp(-t / 0.075))
    x = (np.sin(ph) + 0.18 * np.sin(2 * ph)) * env
    n = _bp(RNG.standard_normal(len(t)), 700, 2500) * np.exp(-t / 0.002) * 0.12     # мягкая атака
    return _fade(x + n, 0.0008, 0.02)


def tick():
    """Тик счётчика: короткий широкий щелчок 1–6 кГц."""
    t = _t(0.016)
    n = _bp(RNG.standard_normal(len(t)), 1000, 6000) * np.exp(-t / 0.0016)
    s = np.sin(2 * np.pi * 2200 * t) * np.exp(-t / 0.003) * 0.35
    return _fade(n + s, 0.0002, 0.003)


def click():
    """Щелчок мыши: нажатие + тихое отпускание (у Боша энергия на 3,2 и 5,5 кГц)."""
    def one(a):
        t = _t(0.03)
        n = _bp(RNG.standard_normal(len(t)), 1800, 7000) * np.exp(-t / 0.0018)
        s = np.sin(2 * np.pi * 3300 * t) * np.exp(-t / 0.0025) * 0.6
        return (n + s) * a
    x = np.zeros(int(0.09 * SR), np.float64)
    a = one(1.0); x[:len(a)] += a
    b = one(0.45); o = int(0.055 * SR); x[o:o + len(b)] += b[:len(x) - o]
    return _fade(x, 0.0005, 0.005)


def whoosh(d=0.5, up=True):
    """Светлый свуш: шум с подъёмом к 7–9 кГц, полоса едет вверх (или вниз), ровная середина и спад."""
    n = int(d * SR); x = RNG.standard_normal(n + 4096)
    hop = 256; L = 1024; win = np.hanning(L); out = np.zeros(n + 4096)
    freqs = np.fft.rfftfreq(L, 1 / SR)
    tilt = np.clip(freqs / 1000, 0.25, 9) ** 0.5 * np.clip((9800 - freqs) / 800, 0, 1)   # +3 дБ/окт до ≈9 кГц
    for i in range(0, n, hop):
        u = i / n; fc = (1100 * 6 ** u) if up else (6600 / 6 ** u)
        g = tilt * (0.45 + np.exp(-0.5 * ((np.log(freqs + 1) - np.log(fc)) / 0.8) ** 2))
        seg = x[i:i + L] * win
        out[i:i + L] += np.fft.irfft(np.fft.rfft(seg) * g) * win
    out = out[:n]; u = np.linspace(0, 1, n)
    env = np.clip(u / 0.22, 0, 1) ** 1.5 * np.where(u < 0.55, 1.0, np.cos(np.pi / 2 * (u - 0.55) / 0.45) ** 2)
    return _fade(out * env, 0.005, 0.03)


def thud():
    """Удар (штамп, крупный титр): низкий «бум» ≈160→70 Гц + шлепок."""
    t = _t(0.4)
    f = 58 + 115 * np.exp(-t / 0.07); ph = 2 * np.pi * np.cumsum(f) / SR
    b = np.sin(ph) * np.exp(-t / 0.12)
    s = _bp(RNG.standard_normal(len(t)), 600, 4000) * np.exp(-t / 0.012) * 0.35
    return _fade(b + s, 0.0005, 0.04)


BANK = {"pik": pik, "bloop": bloop, "tick": tick, "click": click, "whoosh": whoosh,
        "whoosh_dn": lambda: whoosh(0.45, up=False), "thud": thud}
ALIAS = {"pop": "pik", "ding": "pik", "error": "bloop"}          # старые имена событий → звуки «как у Боша»

# ---------------- громкость: как у Боша относительно голоса ----------------
# Наш голос (дикторская цепочка, −14 LUFS; №3, главы 1–3): мощность по полосам в кадрах речи, дБ — тем же измерением,
# что делалось в браузере у Боша (2×: 22 050 Гц, окно 1024, шаг 256, 48 мел-полос до 10,8 кГц).
VOICE = {"hi": -25.0, "low": -13.5, "wide": -23.0, "sub": -10.2, "click": -24.3}
BANDS = {"hi": (2500, 8000), "low": (300, 1300), "wide": (1500, 9500), "sub": (40, 300), "click": (2000, 8000)}
# звук: (полоса, на сколько дБ громче/тише голоса в этой полосе). Пик и тик — медианы Боша в полосе 2,5–8 кГц («10 000 часов»);
# в низах голос мешает мерить в полосе, там — по RMS самого громкого кадра 12 мс относительно речи: пик ≈ −12 дБ, блуп ≈ −20,
# щелчок мыши ≈ −34, свуш ≈ −22, удар ≈ −7 (штамп — редкий акцент).
LEVEL = {"pik": ("hi", -0.5), "tick": ("hi", -6.0), "bloop": ("low", -17.0), "click": ("click", -20.0),
         "whoosh": ("wide", -8.0), "whoosh_dn": ("wide", -8.0), "thud": ("sub", -6.0)}

_A_SR, _A_N, _A_HOP, _A_NB = 22050, 1024, 256, 48


def _edges():
    mel = lambda f: 2595 * np.log10(1 + f / 700); imel = lambda m: 700 * (10 ** (m / 2595) - 1)
    m1 = mel(min(11000, 44100 / 4 * 0.98))
    e = [max(1, int(round(imel(m1 * b / _A_NB) * 2 / (44100 / _A_N)))) for b in range(_A_NB + 1)]
    for b in range(1, _A_NB + 1):
        if e[b] <= e[b - 1]: e[b] = e[b - 1] + 1
    return e, [round((e[b] + e[b + 1]) / 2 * (44100 / _A_N) / 2) for b in range(_A_NB)]


_E, _CEN = _edges()


def band_frames(x, lo, hi, sr=SR):
    """Мощность в полосе lo–hi по кадрам (дБ), как в браузерном разборе Боша."""
    y = resample_poly(np.asarray(x, np.float64), _A_SR, sr) if sr != _A_SR else np.asarray(x, np.float64)
    y = np.concatenate([np.zeros(_A_N), y, np.zeros(_A_N)]); w = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(_A_N) / _A_N)
    B = [b for b in range(_A_NB) if lo <= _CEN[b] <= hi]; lo_i, hi_i = _E[B[0]], _E[B[-1] + 1]
    F = (len(y) - _A_N) // _A_HOP
    fr = np.lib.stride_tricks.sliding_window_view(y, _A_N)[::_A_HOP][:F] * w
    P = np.abs(np.fft.rfft(fr, axis=1)[:, lo_i:hi_i]) ** 2
    return 10 * np.log10(P.sum(1) / (_A_N * _A_N / 16) + 1e-12)


def band_peak(x, band):
    lo, hi = BANDS[band]; return float(band_frames(x, lo, hi).max())


_cache = {}


def sound(k, p=1.0):
    k = ALIAS.get(k, k); key = (k, round(p, 3))
    if key not in _cache:
        x = BANK[k](p) if k in ("pik", "bloop") else BANK[k]()
        band, rel = LEVEL[k]
        g = _db(VOICE[band] + rel - band_peak(x, band))
        _cache[key] = (x * g).astype(np.float32)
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


def _read_mono(path):
    with wave.open(path) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        if w.getnchannels() == 2: a = a.reshape(-1, 2).mean(1)
        sr = w.getframerate()
    return resample_poly(a, SR, sr).astype(np.float32) if sr != SR else a


if __name__ == "__main__" and sys.argv[1:2] == ["levels"]:
    for k in BANK:
        x = sound(k); band, rel = LEVEL[k]
        rms = 20 * np.log10(np.sqrt(np.mean(x[:int(0.012 * SR) * 20] ** 2)) + 1e-9)
        print(f"{k:10s} полоса {band:5s} {band_peak(x, band):6.1f} дБ (голос {VOICE[band]:+.1f}, цель {rel:+.0f}) "
              f"пик {20 * np.log10(np.abs(x).max()):6.1f} dBFS  длина {len(x) / SR * 1000:4.0f} мс")

if __name__ == "__main__" and sys.argv[1:2] == ["demo"]:
    # как в ролике: очередь пиков (точки на схеме), клетки таблицы, блуп плашки, счётчик, клик курсора, свуш смены графика, штамп
    ev = []; t = 0.4
    for j in range(3): ev.append({"t": t + 0.21 * j, "k": "pik", "pan": (-0.2, 0.0, 0.2)[j]})
    t += 1.3
    for j in range(6): ev.append({"t": t + 0.12 * j, "k": "pik"})
    t += 1.4; ev.append({"t": t, "k": "bloop"}); t += 1.0
    for j in range(13): ev.append({"t": t + 0.9 * (1 - (1 - j / 13) ** 1.6), "k": "tick"})
    t += 1.6; ev.append({"t": t, "k": "click"}); t += 0.5; ev.append({"t": t, "k": "bloop"})
    t += 1.0; ev.append({"t": t, "k": "whoosh"}); t += 1.3; ev.append({"t": t, "k": "thud"}); t += 1.2
    st = render(ev, t)
    if len(sys.argv) > 3:                                   # подложить голос (wav), чтобы слышать баланс
        v = _read_mono(sys.argv[3])[:len(st)]; st[:len(v)] += v[:, None]
    write_wav(sys.argv[2], st); print(sys.argv[2], f"{len(ev)} звуков")
