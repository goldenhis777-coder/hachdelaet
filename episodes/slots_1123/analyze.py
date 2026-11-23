"""Разметка записи 1123 (без рамки, 3 слота): спины/остановки барабанов, баланс, ставки, выигрыши.
python3 episodes/slots_1123/analyze.py <исходник с рамкой .mov> <out events.json>
Кадр сначала вырезается из рамки так же, как в финале: crop=960:540:460:116 → 1920x1080."""
import json, os, re, subprocess, sys, glob, tempfile
from multiprocessing import Pool
import numpy as np

SRC, OUT = sys.argv[1], sys.argv[2]
CROP = "crop=960:540:460:116"
SEGS = [  # (имя, начало, конец, колонки барабанов в 480x270: x0,x1,y0,y1,n), область баланса в 1920x1080: x,y,w,h, формат)
    ("The Dog House", 0, 398, (52, 430, 45, 235, 5), (440, 985, 180, 50), "pp"),
    ("Dog or Alive", 398, 871, (102, 385, 30, 220, 5), (430, 985, 190, 50), "pp"),
    ("Le Bandit", 871, 1e9, (125, 357, 40, 232, 6), (480, 998, 170, 60), "hs"),
]
FPS = 15


def motion():
    """Поток кадров читается по одному — в память не грузится (25 минут × 15 к/с не влезают)."""
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-vf", f"{CROP},fps={FPS},scale=480:270,format=gray",
                             "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    fs = 480 * 270
    per = {name: [] for name, *_ in SEGS}
    starts = {}
    prev, i = None, 0
    while True:
        buf = proc.stdout.read(fs)
        if len(buf) < fs: break
        cur = np.frombuffer(buf, np.uint8).reshape(270, 480).astype(np.int16)
        t = i / FPS
        for name, t0, t1, (x0, x1, y0, y1, n), _, _ in SEGS:
            if t0 <= t < t1:
                if prev is not None:
                    d = np.abs(cur[y0:y1] - prev[y0:y1])
                    e = np.linspace(x0, x1, n + 1).astype(int)
                    per[name].append([d[:, e[k] + 4:e[k + 1] - 4].mean() for k in range(n)])
                    starts.setdefault(name, i)
                break
        prev = cur; i += 1
    proc.wait()
    return [(name, starts[name], np.array(per[name])) for name, *_ in SEGS if per[name]]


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


def spins_of(name, a, m):
    mov = m > 8; n = m.shape[1]
    res = []
    for s, e in segments(mov[:, 0], int(0.6 * FPS)):
        stops = []
        for r in range(n):
            g = [x for x in segments(mov[:, r], int(0.3 * FPS)) if x[1] > s and x[0] < s + 12 * FPS]
            stops.append((a + g[0][1] + 1) / FPS if g else None)
        if any(x is None for x in stops): continue
        st = sorted(stops)
        res.append({"slot": name, "start": round((a + s + 1) / FPS, 2), "stops": [round(x, 2) for x in stops],
                    "tease": bool(st[-1] - st[-2] > 1.2)})
    return res


def ocr_one(args):
    f, fmt = args
    extra = ["-c", "tessedit_char_whitelist=0123456789.,"] if fmt == "hs" else []
    txt = subprocess.run(["tesseract", f, "-", "--psm", "7"] + extra, capture_output=True, text=True).stdout.strip()
    return txt


def parse(txt, fmt):
    t = txt.replace(" ", " ")
    if fmt == "pp":   # Pragmatic: «₽1 183,10» (₽ часто читается как 2)
        m = re.search(r"([\dPBр₽]?[\d ]*\d,\d\d)", t)
        if not m: return []
        s = m.group(1).replace(" ", "")
        cands = []
        if s[0] in "PBр₽": s = s[1:]
        cands.append(float(s.replace(",", ".")))
        if s.startswith("2") and len(s) > 4: cands.append(float(s[1:].replace(",", ".")))
        return cands
    m = re.search(r"(\d[\d.]*,\d\d)", t)      # Hacksaw: «4.428,30 ₽»
    return [float(m.group(1).replace(".", "").replace(",", "."))] if m else []


def credit_series():
    tmp = tempfile.mkdtemp(prefix="cr1123_")
    jobs = []
    for k, (name, t0, t1, _, (x, y, w, h), fmt) in enumerate(SEGS):
        dur = None if t1 > 1e8 else t1 - t0
        cmd = ["ffmpeg", "-v", "error", "-ss", str(t0)] + (["-t", str(dur)] if dur else []) + ["-i", SRC, "-vf",
               f"{CROP},scale=1920:1080,crop={w}:{h}:{x}:{y},scale={w * 3}:-1,format=gray" + (",negate,eq=contrast=2" if fmt == "hs" else "") + ",fps=2", os.path.join(tmp, f"s{k}_%05d.png")]
        subprocess.run(cmd, check=True)
        for f in sorted(glob.glob(os.path.join(tmp, f"s{k}_*.png"))):
            n = int(re.search(r"_(\d+)\.png", f).group(1))
            jobs.append((t0 + (n - 1) / 2, f, fmt, name))
    with Pool(2) as p:
        txts = p.map(ocr_one, [(f, fmt) for _, f, fmt, _ in jobs], chunksize=20)
    series, last = [], None
    for (t, f, fmt, name), txt in zip(jobs, txts):
        c = parse(txt, fmt)
        if not c: continue
        v = c[0] if last is None or len(c) == 1 else min(c, key=lambda z: abs(z - last))
        series.append((round(t, 1), v, name)); last = v
    return series


def clean(series):
    """Значение принимаем, если оно повторилось ≥2 раза подряд (OCR-шум отсекается)."""
    out, prev, run = [], None, 0
    for t, v, name in series:
        if prev is not None and v == prev[1] and name == prev[2]:
            run += 1
            if run == 1 and (not out or out[-1][1] != v): out.append((prev[0], v, name))
        else:
            run = 0
        prev = (t, v, name)
    return out


if __name__ == "__main__":
    spins = []
    for name, a, m in motion(): spins += spins_of(name, a, m)
    raw = credit_series(); bal = clean(raw)
    ev = {"segments": [(s[0], s[1], s[2] if s[2] < 1e8 else None) for s in SEGS], "spins": spins, "balance": bal}
    json.dump(ev, open(OUT, "w"), ensure_ascii=False, indent=0)
    print("спинов", len(spins), "затяжек", sum(s["tease"] for s in spins), "точек баланса", len(bal), "сырых", len(raw))
