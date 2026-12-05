"""Разбор звуковых эффектов ролика-образца по разделённому звуку (Demucs: голос / остальное).

python3 sfx_scan.py rest.flac vocals.flac shots.json overlay_events.json recmap.json out_dir

1) В «остальном» (музыка + эффекты) отделяем ударную часть от тянущейся (HPSS — медианные фильтры по спектру):
   музыка-подложка тянется, эффекты — короткие всплески.
2) Находим всплески, привязываем к событиям картинки (склейка, появление графики) и меряем:
   длительность, полосу, «вжух»/«щелчок»/«удар», громкость относительно голоса (кадр 12 мс, мощность в полосе звука).
3) Пишем events.json и листы спектров лучших примеров каждого вида.
"""
import json
import sys

import numpy as np
import subprocess
import wave
from scipy.ndimage import median_filter
from scipy.signal import stft, istft

rest_p, voc_p, shots_p, ov_p, rm_p, out = sys.argv[1:7]
SR = 44100


def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def save(p, x):
    with wave.open(p, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


rest, voc = load(rest_p), load(voc_p)
n = min(len(rest), len(voc))
rest, voc = rest[:n], voc[:n]
HOP = 256


def hpss(x):
    """Разделение кусками по 30 с (с запасом 1 с по краям) — иначе не хватает памяти."""
    perc_, harm_ = np.zeros_like(x), np.zeros_like(x)
    step, pad = 30 * SR, SR
    for s0 in range(0, len(x), step):
        a0, b0 = max(0, s0 - pad), min(len(x), s0 + step + pad)
        f_, t_, Z = stft(x[a0:b0], SR, nperseg=2048, noverlap=2048 - HOP)
        Z = Z.astype(np.complex64)
        M_ = np.abs(Z)
        Hm = median_filter(M_, size=(1, 31))
        Pm = median_filter(M_, size=(31, 1))
        mk = (Pm ** 2) / (Pm ** 2 + Hm ** 2 + 1e-12)
        _, pp = istft(Z * mk, SR, nperseg=2048, noverlap=2048 - HOP)
        _, hh = istft(Z * (1 - mk), SR, nperseg=2048, noverlap=2048 - HOP)
        e = min(len(x), s0 + step)
        perc_[s0:e] = pp[s0 - a0:s0 - a0 + (e - s0)]
        harm_[s0:e] = hh[s0 - a0:s0 - a0 + (e - s0)]
        del Z, M_, Hm, Pm, mk
    return perc_, harm_


perc, harm = hpss(rest)
save(f"{out}/perc.wav", perc)
save(f"{out}/music.wav", harm)

# громкость кадрами 12 мс
fr = int(0.012 * SR)


def frames_db(x):
    k = len(x) // fr
    return 10 * np.log10((x[:k * fr].reshape(k, fr) ** 2).mean(1) + 1e-12)


vdb, pdb, mdb = frames_db(voc), frames_db(perc), frames_db(harm)
speech = vdb > np.percentile(vdb, 60)
VOICE = float(np.median(vdb[speech]))          # «уровень голоса» — медиана громких кадров речи
print("голос (медиана кадров речи) =", round(VOICE, 1), "дБ; музыка медиана",
      round(float(np.median(mdb)) - VOICE, 1), "дБ к голосу")

# всплески в ударной части
floor = median_filter(pdb, size=201)
peaks = []
i = 1
while i < len(pdb) - 1:
    if pdb[i] > floor[i] + 9 and pdb[i] >= pdb[i - 1] and pdb[i] >= pdb[i + 1] and pdb[i] - VOICE > -40:
        # начало и конец всплеска
        a = i
        while a > 0 and pdb[a - 1] > floor[a] + 3 and i - a < 60:
            a -= 1
        b = i
        while b < len(pdb) - 1 and pdb[b + 1] > floor[b] + 3 and b - i < 120:
            b += 1
        peaks.append((a, i, b))
        i = b + 1
    else:
        i += 1

rm = json.load(open(rm_p))
MT = lambda t: float(np.interp(t, rm["rec"], rm["media"]))
shots = json.load(open(shots_p))
ov = json.load(open(ov_p))
VE = [(s["t0"], "cut:" + p["cls"][0] + ">" + s["cls"][0]) for p, s in zip(shots, shots[1:])] + [(e[0] - 0.12, "overlay") for e in ov]
VE.sort()
vt = np.array([e[0] for e in VE])

# спектр всплеска
fb = np.geomspace(60, 16000, 48)


def spec_of(a, b):
    s0, s1 = a * fr, (b + 1) * fr
    seg = perc[s0:s1]
    if len(seg) < 256:
        seg = np.r_[seg, np.zeros(256 - len(seg))]
    S = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2
    ff = np.fft.rfftfreq(len(seg), 1 / SR)
    bands = np.array([S[(ff >= fb[j]) & (ff < fb[j + 1])].sum() + 1e-12 for j in range(len(fb) - 1)])
    return 10 * np.log10(bands / bands.sum())


def centroid_track(a, b):
    out_ = []
    for k in range(a, b + 1):
        seg = perc[k * fr:(k + 1) * fr]
        S = np.abs(np.fft.rfft(seg)) ** 2
        ff = np.fft.rfftfreq(len(seg), 1 / SR)
        out_.append(float((S * ff).sum() / (S.sum() + 1e-12)))
    return out_


ev = []
for a, pk, b in peaks:
    t = pk * fr / SR
    j = int(np.argmin(np.abs(vt - t))) if len(vt) else 0
    dt = t - vt[j] if len(vt) else 99
    kind = VE[j][1] if abs(dt) < 0.25 else "—"
    dur = (b - a + 1) * fr / SR
    sp = spec_of(a, b)
    cen = centroid_track(a, b)
    lo = float(np.sum(10 ** (sp[fb[:-1] < 200] / 10)))
    hi = float(np.sum(10 ** (sp[fb[:-1] >= 4000] / 10)))
    sweep = (np.median(cen[len(cen) // 2:]) - np.median(cen[:max(1, len(cen) // 2)])) if len(cen) > 3 else 0
    if lo > 0.5:
        typ = "удар (бас)"
    elif dur < 0.06:
        typ = "щелчок"
    elif dur > 0.25 and hi > 0.25:
        typ = "вжух"
    elif hi > 0.35:
        typ = "воздушный короткий"
    else:
        typ = "прочее"
    ev.append({"t": round(t, 3), "m": round(MT(t), 2), "start": round(a * fr / SR, 3), "dur": round(dur, 3),
               "peak_db_to_voice": round(float(pdb[pk] - VOICE), 1), "over_music_db": round(float(pdb[pk] - mdb[pk]), 1),
               "event": kind, "dt_to_event": round(float(dt), 3), "type": typ, "sweep_hz": round(float(sweep)),
               "low_share": round(lo, 2), "high_share": round(hi, 2), "spec": [round(float(x), 1) for x in sp]})
json.dump({"voice_db": VOICE, "events": ev}, open(f"{out}/sfx_events.json", "w"), ensure_ascii=False)
print("всплесков:", len(ev))
from collections import Counter
print("по событиям картинки:", Counter(e["event"].split(":")[0] if e["event"] != "—" else "—" for e in ev))
print("по видам:", Counter(e["type"] for e in ev))
# покрытие: какая доля событий картинки сопровождается звуком
for kind in sorted(set(k for _, k in VE)):
    ts = [t for t, k in VE if k == kind]
    hit = sum(1 for t in ts if any(abs(e["t"] - t) < 0.25 for e in ev))
    lv = [e["peak_db_to_voice"] for e in ev if e["event"] == kind]
    print(f"  {kind:10s} событий {len(ts):3d} · со звуком {hit:3d} ({100 * hit / max(1, len(ts)):.0f}%) · громкость к голосу медиана "
          f"{np.median(lv) if lv else float('nan'):+.1f} дБ")
