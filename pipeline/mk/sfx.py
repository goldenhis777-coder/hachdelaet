"""Звуки монтажа «Рынки» — настоящие семплы с Freesound (CC0), ближайшие к звукам КриптоБоша.

Разбор Боша 30.11–01.12.2026 («10 000 часов в трейдинге» — главный образец, «Если у вас всего $50…», «Трейдинг = математика»):
звук снимался в браузере анализом спектра, ролики не скачивались, его звуки не вырезались. Главный звук Боша — один и тот же
семпл «пик» на всех элементах (щелчок + звонкий пинг 5,6 и 8,3 кГц, 44 мс). Точно такого файла в бесплатных библиотеках
(Freesound, Mixkit) и в первых паках Envato не нашлось; владелец 01.12.2026: «бери ближайшие бесплатные» — сверка по отпечатку
спектра ~1500 звуков, выбраны лучшие с лицензией CC0 (assets/fx/sfx/LICENSES.md, правило 8 в docs/channels/markets.md).

  pik     — «Computer Beep SFX for Videogames» (CmdRobot): появление предмета схемы, плашки, клетки, иконки, пометки; очередь — тот же звук.
  bloop   — «Item or Material Pickup Pop» (el_boss): крупная плашка/подпись, разметка на графике.
  tick    — «click_01-fast» (Qat): тики счётчика.
  click   — «Normal click» (Breviceps): щелчок курсора.
  whoosh  — «Woosh 1» (XxChr0nosxX): смена одного графика на другой.
  thud    — «Thump» (mpuffenbarger): штамп.
Склейки, переезды камеры, сам показ графика и ведущий — БЕЗ звука (правила — ep_v2.piece_sfx).

Громкость каждого звука выставляется сама относительно нашего голоса (дикторская цепочка, −14 LUFS): мощность в своей
полосе в самом громком кадре 12 мс — как у Боша относительно его голоса (LEVEL ниже).

События render(): {"t": сек от начала ролика, "k": вид, "db": поправка громкости, "p": высота (множитель), "pan": -1..1}.
Демо: python3 pipeline/mk/sfx.py demo out.wav [голос.wav]   ·   уровни: python3 pipeline/mk/sfx.py levels
"""
import os, subprocess, sys, wave
import numpy as np
from scipy.signal import resample_poly

SR = 48000


def _db(x): return 10 ** (x / 20)


# ---------------- звуки: семплы Freesound (CC0) ----------------
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "fx", "sfx")
# сколько брать от начала звука (сек) и длина затухания в конце — по длине звуков Боша (пик ≈45 мс, блуп ≈80 мс, свуш ≈0,6 с)
CUT = {"pik": (0.06, 0.02), "bloop": (0.12, 0.04), "tick": (0.03, 0.01), "click": (0.12, 0.03),
       "whoosh": (0.72, 0.15), "thud": (0.6, 0.2)}


def _decode(path):
    a = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                       capture_output=True, check=True).stdout
    return np.frombuffer(a, np.float32).astype(np.float64)


def sample(k, p=1.0):
    path = os.path.join(DIR, k + ".mp3")
    if not os.path.exists(path): raise SystemExit(f"нет семпла {path} — jobs/fetch/sfx_freesound.json (workflow fetch)")
    x = _decode(path); pk = np.abs(x).max()
    i0 = max(0, int(np.argmax(np.abs(x) > pk * 0.03)) - int(0.002 * SR))           # без тишины в начале
    d, fo = CUT[k]; x = x[i0:i0 + int(d * SR)].copy()
    nf = min(len(x) // 3, int(fo * SR))
    if nf > 1: x[-nf:] *= np.cos(np.linspace(0, np.pi / 2, nf)) ** 2
    if p != 1.0: x = resample_poly(x, 1000, int(round(1000 * p)))                   # выше/ниже (сейчас не используется)
    return x


BANK = {k: (lambda k=k: lambda p=1.0: sample(k, p))() for k in CUT}
ALIAS = {"pop": "pik", "ding": "pik", "error": "bloop", "whoosh_dn": "whoosh"}     # старые имена событий

# ---------------- громкость: как у Боша относительно голоса ----------------
# Наш голос (дикторская цепочка, −14 LUFS; №3, главы 1–3): мощность по полосам в кадрах речи, дБ — тем же измерением,
# что делалось в браузере у Боша (2×: 22 050 Гц, окно 1024, шаг 256, 48 мел-полос до 10,8 кГц).
VOICE = {"hi": -25.0, "low": -13.5, "wide": -23.0, "sub": -10.2, "click": -24.3}
BANDS = {"hi": (2500, 8000), "low": (300, 1300), "wide": (1500, 9500), "sub": (40, 300), "click": (2000, 8000)}
# звук: (полоса, на сколько дБ громче/тише голоса в этой полосе). Пик и тик — медианы Боша в полосе 2,5–8 кГц («10 000 часов»);
# в низах голос мешает мерить в полосе, там — по RMS самого громкого кадра 12 мс относительно речи: пик ≈ −12 дБ, блуп ≈ −20,
# щелчок мыши ≈ −34, свуш ≈ −22, удар ≈ −7 (штамп — редкий акцент).
LEVEL = {"pik": ("hi", -0.5), "tick": ("hi", -6.0), "bloop": ("low", -17.0), "click": ("click", -20.0),
         "whoosh": ("wide", -8.0), "thud": ("sub", -6.0)}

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
        x = BANK[k](p)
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
