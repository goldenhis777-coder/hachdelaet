"""Разбор монтажа ролика-образца: склейки, планы, наезды, лист кадров, звук.

python3 shots.py <full.mp4> <out_dir>
  out_dir/frames.npy-подобные данные не храним; пишем:
  shots.json   — планы [{i,t0,t1,dur,kind,face_h,zoom}] (kind: host / insert)
  sheet_NN.jpg — лист планов (кадр середины плана + время + длительность)
  spec_NN.jpg  — спектрограмма 60 с со склейками
  audio.json   — события звука (удары/вжухи/клики) и уровень музыки в паузах
"""
import json
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SRC, OUT = sys.argv[1], sys.argv[2]
_rm = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else None
def MT(t):
    return float(np.interp(t, _rm["rec"], _rm["media"])) if _rm else t
os.makedirs(OUT, exist_ok=True)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def font(n):
    try:
        return ImageFont.truetype(FONT, n)
    except Exception:
        return ImageFont.load_default()


# ---------- видео: разница кадров и лицо ----------
cap = cv2.VideoCapture(SRC)
fps = cap.get(cv2.CAP_PROP_FPS) or 30
from skimage.feature import Cascade
from skimage import data as skdata
casc = Cascade(skdata.lbp_frontal_face_cascade_filename())
ts, diffs, hists, faces = [], [], [], []
prev = None
k = 0
thumbs = {}
while True:
    ok, fr = cap.read()
    if not ok:
        break
    t = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
    small = cv2.resize(fr, (160, 90), interpolation=cv2.INTER_AREA)
    g = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY).astype(np.float32)
    h = cv2.calcHist([small], [0, 1, 2], None, [8, 8, 8], [0, 256] * 3).flatten()
    h /= h.sum() + 1e-9
    d = 0.0 if prev is None else float(np.abs(g - prev[0]).mean())
    hd = 0.0 if prev is None else float(0.5 * np.abs(h - prev[1]).sum())
    prev = (g, h)
    ts.append(t)
    diffs.append(d)
    hists.append(hd)
    if k % 6 == 0:
        gg = cv2.cvtColor(cv2.resize(fr, (320, 180)), cv2.COLOR_BGR2GRAY)
        det = casc.detect_multi_scale(img=gg, scale_factor=1.2, step_ratio=1, min_size=(16, 16), max_size=(170, 170))
        if det:
            b = max(det, key=lambda r: r["height"])
            faces.append((t, b["height"] / 180.0, (b["c"] + b["width"] / 2) / 320.0))
        else:
            faces.append((t, 0.0, -1))
    thumbs[k] = None
    k += 1
cap.release()
ts = np.array(ts)
diffs = np.array(diffs)
hists = np.array(hists)
print("кадров", len(ts), "fps", fps)

# склейка: резкий пик разницы относительно соседей
cuts = [0.0]
for i in range(1, len(ts)):
    lo, hi = max(0, i - 6), min(len(ts), i + 7)
    nb = np.median(np.r_[diffs[lo:i], diffs[i + 1:hi]]) if hi - lo > 1 else 0
    if (diffs[i] > 14 and diffs[i] > 3.0 * nb + 4) or hists[i] > 0.45:
        if ts[i] - cuts[-1] > 0.25:
            cuts.append(float(ts[i]))
cuts.append(float(ts[-1]))

fa = np.array(faces) if faces else np.zeros((0, 3))


def face_in(t0, t1):
    if not len(fa):
        return 0.0, -1
    m = (fa[:, 0] >= t0) & (fa[:, 0] < t1)
    sel = fa[m]
    sel = sel[sel[:, 1] > 0]
    if len(sel) < max(1, 0.3 * m.sum()):
        return 0.0, -1
    return float(np.median(sel[:, 1])), float(np.median(sel[:, 2]))


shots = []
for i in range(len(cuts) - 1):
    t0, t1 = cuts[i], cuts[i + 1]
    fh, fx = face_in(t0, t1)
    # плавный наезд внутри плана: средняя разница кадров стабильно > 1.2 без пиков
    m = (ts > t0 + 0.05) & (ts < t1 - 0.05)
    motion = float(np.median(diffs[m])) if m.any() else 0.0
    shots.append({"i": i + 1, "m0": round(MT(t0), 2), "t0": round(t0, 2), "t1": round(t1, 2), "dur": round(t1 - t0, 2),
                  "face_h": round(fh, 3), "face_x": round(fx, 3), "motion": round(motion, 2)})

# уровень плана ведущего по размеру лица
for s in shots:
    fh = s["face_h"]
    s["kind"] = "host" if fh > 0.08 else "insert"
    s["zoom"] = "" if fh <= 0.08 else ("крупно" if fh > 0.33 else "средний" if fh > 0.22 else "общий")

json.dump({"fps": fps, "n_frames": len(ts), "shots": shots}, open(f"{OUT}/shots.json", "w"), ensure_ascii=False, indent=1)
print("планов", len(shots))

# ---------- лист планов ----------
cap = cv2.VideoCapture(SRC)


def grab(t):
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, fr = cap.read()
    return Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)) if ok else Image.new("RGB", (1280, 720))


W, H, C, R = 480, 270, 4, 5
per = C * R
for p in range(0, len(shots), per):
    sh = Image.new("RGB", (C * W + (C + 1) * 8, R * (H + 34) + 8), (24, 24, 24))
    d = ImageDraw.Draw(sh)
    for j, s in enumerate(shots[p:p + per]):
        im = grab((s["t0"] + s["t1"]) / 2).resize((W, H))
        x, y = 8 + (j % C) * (W + 8), 8 + (j // C) * (H + 34)
        sh.paste(im, (x, y))
        mm, ss = divmod(MT(s["t0"]), 60)
        lab = f"#{s['i']}  {int(mm)}:{ss:05.2f}  {s['dur']:.1f}с"
        d.text((x, y + H + 4), lab, fill=(255, 220, 90), font=font(20))
    sh.save(f"{OUT}/sheet_{p // per + 1:02d}.jpg", quality=82)
cap.release()

# ---------- звук ----------
wav = f"{OUT}/audio.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-ac", "1", "-ar", "32000", wav], check=True)
from scipy.io import wavfile
from scipy.signal import stft

sr, a = wavfile.read(wav)
a = a.astype(np.float32) / 32768
f, tt, Z = stft(a, sr, nperseg=1024, noverlap=1024 - 320)  # шаг 10 мс
P = np.abs(Z) ** 2 + 1e-12
db = 10 * np.log10(P)


def band(lo, hi):
    m = (f >= lo) & (f < hi)
    return 10 * np.log10(P[m].sum(0) + 1e-12)


low, mid, high, air = band(20, 150), band(300, 3000), band(5000, 9000), band(9000, 16000)
rms = 10 * np.log10((a[: len(a) // 320 * 320].reshape(-1, 320) ** 2).mean(1) + 1e-12)


def onsets(x, thr, gap=0.15):
    dx = np.diff(x, prepend=x[0])
    ev, last = [], -9
    for i in np.where(dx > thr)[0]:
        if tt[i] - last > gap:
            ev.append(float(tt[i]))
            last = tt[i]
    return ev


ev = {"low_hits": onsets(low, 9), "air_hits": onsets(air, 10), "high_hits": onsets(high, 10)}
json.dump({"sr": sr, "events": ev}, open(f"{OUT}/audio.json", "w"))

# спектрограммы по 60 с со склейками
cut_t = [s["t0"] for s in shots]
fm = f <= 16000
for k0 in range(0, int(tt[-1]) + 1, 60):
    m = (tt >= k0) & (tt < k0 + 60)
    S = db[fm][:, m]
    S = np.clip((S + 100) / 70, 0, 1)
    img = (np.flipud(S) * 255).astype(np.uint8)
    img = cv2.applyColorMap(img, cv2.COLORMAP_INFERNO)
    img = cv2.resize(img, (1800, 400), interpolation=cv2.INTER_AREA)
    im = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    canvas = Image.new("RGB", (1800, 470), (15, 15, 15))
    canvas.paste(im, (0, 30))
    d = ImageDraw.Draw(canvas)
    for s in range(0, 61, 5):
        x = int(s / 60 * 1800)
        d.line([(x, 430), (x, 440)], fill=(200, 200, 200))
        mm, ss = divmod(k0 + s, 60)
        d.text((x + 2, 442), f"{mm}:{ss:02d}", fill=(200, 200, 200), font=font(16))
    for c in cut_t:
        if k0 <= c < k0 + 60:
            x = int((c - k0) / 60 * 1800)
            d.line([(x, 0), (x, 28)], fill=(90, 220, 255), width=3)
    d.text((6, 4), f"{k0 // 60}:{k0 % 60:02d}–{(k0 + 60) // 60}:{(k0 + 60) % 60:02d}  голубые риски — склейки; 0–16 кГц снизу вверх", fill=(255, 255, 255), font=font(16))
    canvas.save(f"{OUT}/spec_{k0 // 60 + 1:02d}.jpg", quality=85)
print("готово")
