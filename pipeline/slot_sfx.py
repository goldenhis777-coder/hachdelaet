"""Синтетический звук слота для записей без звука (канал «Слоты»).

python3 pipeline/slot_sfx.py --video rec.mp4 --out sfx.wav [--bet 100] [--events events.json]

1. Находит спины по движению в колонках барабанов (раскладка 5x3, как The Dog House, 1920x1080;
   для другой сетки — поправить REELS), остановку каждого барабана и «затяжку» последнего барабана.
2. Находит выигрыши по строке WIN внизу экрана (tesseract), сумму — по последнему читаемому значению.
3. Синтезирует звук с нуля (никаких чужих сэмплов): щелчок кнопки и «вжух» на старте спина, тиканье
   крутящихся барабанов, глухой стук остановки каждого барабана, нарастающий гул при затяжке,
   «бвом-бвом» при промахе, звон монет на выигрыше (длиннее и богаче — чем больше выигрыш).
"""
import argparse, json, re, subprocess, tempfile, glob, os
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
FPS = 15
W, H = 480, 270
REELS = (60, 422, 48, 230)          # x0, x1, y0, y1 барабанов в кадре 480x270
WIN_CROP = "crop=1000:70:330:945"   # строка CREDIT / WIN в 1920x1080
rng = np.random.default_rng(7)


# ---------- разметка ----------
def motion(video):
    """Кадры читаются потоком по одному — длинные записи не забивают память."""
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps={FPS},scale={W}:{H},format=gray",
                             "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    x0, x1, y0, y1 = REELS
    e = np.linspace(x0, x1, 6).astype(int)
    out, prev = [], None
    while True:
        buf = proc.stdout.read(W * H)
        if len(buf) < W * H: break
        cur = np.frombuffer(buf, np.uint8).reshape(H, W)[y0:y1].astype(np.int16)
        if prev is not None:
            d = np.abs(cur - prev)
            out.append([d[:, e[i] + 6:e[i + 1] - 6].mean() for i in range(5)])
        prev = cur
    proc.wait()
    return np.array(out)


def segments(on, min_len, gap=2):
    segs, s, off = [], None, 0
    for i, v in enumerate(on):
        if v:
            if s is None: s = i
            off = 0
        elif s is not None:
            off += 1
            if off > gap:
                if i - off - s + 1 >= min_len: segs.append((s, i - off + 1))
                s, off = None, 0
    if s is not None and len(on) - s >= min_len: segs.append((s, len(on)))
    return segs


def find_spins(mot):
    mov = mot > 8
    r1 = segments(mov[:, 0], int(0.8 * FPS))
    spins = []
    for s, e in r1:
        t0 = (s + 1) / FPS
        stops = []
        for r in range(5):
            segs = [g for g in segments(mov[:, r], int(0.4 * FPS)) if g[1] > s and g[0] < s + 10 * FPS]
            stops.append((segs[0][1] + 1) / FPS if segs else None)
        if any(x is None for x in stops): continue
        spins.append({"start": round(t0, 2), "stops": [round(x, 2) for x in stops]})
    return spins


def parse_amount(tok):
    t = tok
    for x, y in (("]", "1"), ("[", "1"), ("|", "1"), ("l", "1"), ("I", "1"), ("T", "7"), ("O", "0"), (" ", ""), (",", "")):
        t = t.replace(x, y)
    t = re.sub(r"^[P2DBe‘“'\"]", "", t)
    m = re.match(r"(\d+\.\d\d)", t)
    return float(m.group(1)) if m else None


def ocr_rows(video, cache=None):
    if cache and os.path.exists(cache):
        return [tuple(r) for r in json.load(open(cache))]
    tmp = tempfile.mkdtemp(prefix="sfx_ocr_")
    subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps=2,{WIN_CROP},scale=2000:-1,format=gray",
                    os.path.join(tmp, "s_%05d.png")], check=True)
    rows = []
    for f in sorted(glob.glob(os.path.join(tmp, "s_*.png"))):
        n = int(re.search(r"(\d+)", os.path.basename(f)).group(1))
        txt = subprocess.run(["tesseract", f, "-", "--psm", "7"], capture_output=True, text=True).stdout
        m = re.search(r"WIN[!]?\s*(.{0,14})", txt)
        win = bool(m) and "SPIN TO WIN" not in txt
        rows.append(((n - 1) / 2, parse_amount(m.group(1)) if win else None, win))
    if cache: json.dump(rows, open(cache, "w"))
    return rows


def find_wins(rows, bet):
    """Блок подряд идущих кадров с WIN = один выигрыш; разрыв до 1 с склеивается. Сумма — последняя читаемая (итог)."""
    blocks = []
    for t, amt, w in rows:
        if not w: continue
        if blocks and t - blocks[-1]["end"] <= 1.0:
            blocks[-1]["end"] = t
        else:
            blocks.append({"t": t, "end": t, "amounts": []})
        if amt and amt <= 100 * bet: blocks[-1]["amounts"].append(amt)
    return [{"t": b["t"], "amount": b["amounts"][-1] if b["amounts"] else None} for b in blocks]


# ---------- синтез ----------
def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], btype="band", fs=SR, output="sos"), x)


def env(n, attack, decay):
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    return a * np.exp(-t / decay)


def tick():
    n = int(0.006 * SR)
    return bp(rng.standard_normal(n), 1500, 4500) * env(n, 0.0005, 0.0015)


def click():
    n = int(0.03 * SR)
    return bp(rng.standard_normal(n), 2000, 7000) * env(n, 0.0003, 0.004) * 0.9


def whoosh():
    n = int(0.4 * SR)
    x = rng.standard_normal(n)
    lo = bp(x, 300, 1500) * np.sin(np.linspace(0, np.pi, n)) ** 2
    return lo * 0.35


def thunk(i):
    n = int(0.16 * SR)
    t = np.arange(n) / SR
    f = (95 + 12 * i) * (1 - 0.35 * t / t[-1])
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.045)
    knock = bp(rng.standard_normal(n), 500, 1400) * env(n, 0.0005, 0.012)
    return body * 0.75 + knock * 0.5


def bell(freq, dur=0.9, amp=0.3):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = sum(a * np.sin(2 * np.pi * freq * r * t) * np.exp(-t / d) for r, a, d in
            [(1, 1, dur / 3), (2.0, 0.45, dur / 5), (2.76, 0.3, dur / 7), (5.4, 0.15, dur / 12)])
    return s * np.clip(t / 0.003, 0, 1) * amp


NOTES = [1046.5, 1174.7, 1318.5, 1568.0, 1760.0, 2093.0, 2349.3, 2637.0]


def chime(level):
    k = {0: 2, 1: 4, 2: 8}[level]
    step = {0: 0.09, 1: 0.08, 2: 0.07}[level]
    dur = k * step + 1.2 + (1.3 if level == 2 else 0)
    out = np.zeros(int(dur * SR))
    for j in range(k):
        b = bell(NOTES[j] / (2 if level == 0 else 1), 0.8, 0.22)
        p = int(j * step * SR); out[p:p + len(b)] += b[:len(out) - p]
    if level >= 1:                      # монеты
        for _ in range(12 if level == 1 else 45):
            p = int(rng.uniform(0.1, dur - 0.4) * SR)
            b = bell(rng.uniform(2600, 4800), 0.25, 0.05); out[p:p + len(b)] += b[:len(out) - p]
    return out


def riser(dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 260 * (3.2 ** (t / dur))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    trem = 0.6 + 0.4 * np.sin(2 * np.pi * 11 * t)
    return s * trem * np.linspace(0.02, 0.16, n)


def fail():
    out = []
    for f0, d in [(392, 0.22), (330, 0.22), (262, 0.45)]:
        n = int(d * SR); t = np.arange(n) / SR
        tri = 2 / np.pi * np.arcsin(np.sin(2 * np.pi * f0 * (1 - 0.05 * t / d) * t))
        out.append(tri * env(n, 0.01, d / 1.5) * 0.16)
    return np.concatenate(out)


def put(track, t, x, gain=1.0):
    p = int(t * SR)
    if p >= len(track): return
    track[p:p + len(x)] += x[:len(track) - p] * gain


def render(spins, wins, total, bet):
    tr = np.zeros(int((total + 3) * SR))
    for sp in spins:
        t0, stops = sp["start"], sp["stops"]
        put(tr, t0 - 0.05, click()); put(tr, t0, whoosh())
        for r, ts in enumerate(stops):            # тиканье каждого барабана до его остановки
            t = t0 + 0.05 + r * 0.013
            while t < ts - 0.02:
                put(tr, t + rng.uniform(-0.004, 0.004), tick(), 0.22); t += 1 / 17
            put(tr, ts, thunk(r), 0.9)
        gap = stops[4] - stops[3]
        sp["tease"] = gap > 1.2
        if sp["tease"]: put(tr, stops[3] + 0.05, riser(gap - 0.05))
    for w in wins:
        amt = w["amount"] or bet * 0.25
        level = 0 if amt < bet else (1 if amt < 3 * bet else 2)
        put(tr, w["t"], chime(level))
        w["level"] = level
    win_t = [w["t"] for w in wins]
    for sp in spins:                               # промах после затяжки — «бвом-бвом»
        if sp["tease"] and not any(0 <= t - sp["stops"][4] < 1.5 for t in win_t):
            put(tr, sp["stops"][4] + 0.15, fail())
    tr = tr[:int(total * SR)]
    return tr / max(1e-6, np.abs(tr).max()) * 0.7


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--bet", type=float, default=100); ap.add_argument("--events"); ap.add_argument("--ocr-cache")
    a = ap.parse_args()
    total = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.video]))
    spins = find_spins(motion(a.video))
    wins = find_wins(ocr_rows(a.video, a.ocr_cache), a.bet)
    tr = render(spins, wins, total, a.bet)
    import wave
    with wave.open(a.out, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((tr * 32767).astype(np.int16).tobytes())
    ev = {"spins": spins, "wins": wins}
    if a.events: json.dump(ev, open(a.events, "w"), ensure_ascii=False, indent=1)
    print(f"спинов {len(spins)}, затяжек {sum(s['tease'] for s in spins)}, выигрышей {len(wins)} → {a.out}")


if __name__ == "__main__":
    main()
