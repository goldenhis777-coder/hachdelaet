"""Тест персонажа B: три его реплики из story06 подряд, одна рука жестикулирует, другая держит лямку рюкзака."""
import math, re, sys, json, subprocess, os
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, "/home/claude/hachdelaet/pipeline"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rigB import RigB, REST
from flat import bg_image, floor_shadow, put, W, H, mont, INK

EP = "/home/claude/hachdelaet/episodes/story06/audio"
ALL = json.load(open(f"{EP}/result_final.json"))
SEGS = [(0.0, 2.62), (19.40, 22.62), (52.30, ALL["duration_seconds"] + .05)]
FPS = 30
WORDS, off = [], 0.
for a, b in SEGS:
    for w in ALL["words"]:
        if a <= w["start"] < b - .05 and w.get("spk") == "B":
            WORDS.append(dict(w, start=w["start"] - a + off, end=w["end"] - a + off))
    off += b - a
DUR = off

SHRUG = {"R": (28, -42, "palm", -60)}        # «почему?» — ладонь вверх-в сторону
ONE = {"R": (42, 258, "point", 266)}          # палец вверх
HEAD = {"R": (-75, 238, "relax", 248)}        # чешет голову
PRESENT = {"R": (16, -6, "palm", -14)}        # показывает в сторону
CHEST = {"R": (78, 215, "palm", 240)}         # рука к груди
THUMB = {"R": (60, 230, "thumb", 230)}        # большой палец
KEYS = [
    (0.00, REST), (0.10, REST),
    (0.35, SHRUG), (1.35, SHRUG),             # «Почему весь мир…»
    (1.60, ONE), (2.50, ONE),                 # «…считает в долларах?»
    (2.85, HEAD), (3.90, HEAD),               # «То есть доллар —
    (4.15, PRESENT), (5.70, PRESENT),         #  это как расписка на золото?»
    (5.95, CHEST), (7.40, CHEST),             # «А ты бы хранил сбережения…
    (7.65, SHRUG), (8.70, SHRUG),             #  в долларах или в золоте?»
    (8.95, THUMB), (10.2, THUMB),             # «Пиши в комментариях»
    (10.6, REST), (99, REST),
]


def ease(x): x = min(1., max(0., x)); return x * x * (3 - 2 * x)


def beat(t):
    v = 0.
    for w in WORDS:
        d = t - w["start"]
        if 0 <= d < .45: v = max(v, math.sin(math.pi * min(1, d / .12) / 2) * math.exp(-d * 7))
    return v


def pose_at(t):
    for (ta, pa), (tb, pb) in zip(KEYS, KEYS[1:]):
        if ta <= t <= tb: break
    u = ease((t - ta) / max(1e-6, tb - ta))
    a, b = pa["R"], pb["R"]
    sd = lambda x, y: (y - x + 180) % 360 - 180          # кратчайший поворот
    th = a[0] + (b[0] - a[0]) * u; pf = a[1] + sd(a[1], b[1]) * u
    hand = (b[2] if u > .4 else a[2]) if a[2] != b[2] else a[2]
    ha = a[3] if a[3] is not None else a[1]; hb = b[3] if b[3] is not None else b[1]
    if a[2] is None: ha = hb
    if b[2] is None: hb = ha
    ph = ha + sd(ha, hb) * u
    if abs((pf - 86 + 180) % 360 - 180) > 25:
        bt = beat(t)
        pf += 2.2 * math.sin(t * 2.1) + 5 * bt; th += 2.5 * math.sin(t * 1.7) - 4 * bt; ph += 4 * bt
    return {"R": (th, pf, hand, ph if hand else None)}


def eyes_at(t):
    for b in (1.9, 5.1, 8.3):
        d = t - b
        if 0 <= d < .05 or .13 <= d < .18: return "half"
        if .05 <= d < .13: return "closed"
    return "open"


VOW = re.compile(r"[аеёиоуыэюя]", re.I)


def mouth_at(t):
    for w in WORDS:
        if w["start"] <= t <= w["end"]:
            vs = VOW.findall(w["word"])
            if not vs: return "slight"
            u = (t - w["start"]) / max(.04, w["end"] - w["start"])
            i = min(len(vs) - 1, int(u * len(vs))); ph = (u * len(vs)) % 1
            if ph < .18 or ph > .85: return "slight"
            v = vs[i].lower()
            return "O" if v in "оуёю" else ("A" if v in "ая" else "half")
    return "closed"


def sub_at(t):
    cur = None
    for w in WORDS:
        if w["start"] - .03 <= t: cur = w
    return cur["word"].strip(" .,!?") if cur and t < cur["end"] + .6 else ""


def main(out):
    rig = RigB()
    BB = rig.body.im.getbbox(); ch = BB[3] - BB[1]; s = 1180 / ch
    wav = "/tmp/rigB.wav"
    parts = []
    for i, (a, b) in enumerate(SEGS):
        p = f"/tmp/rigB_{i}.wav"; subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(a), "-t", str(b - a), "-i", f"{EP}/voice_final.wav", p], check=True); parts.append(p)
    subprocess.run(["ffmpeg", "-y", "-v", "error"] + sum([["-i", p] for p in parts], []) +
                   ["-filter_complex", "".join(f"[{i}:a]" for i in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1", wav], check=True)
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                          "-shortest", out], stdin=subprocess.PIPE)
    fy = 1760
    for i in range(int(DUR * FPS)):
        t = i / FPS
        fr = rig.frame(pose_at(t), eyes_at(t), mouth_at(t))
        br = 1 + .004 * math.sin(t * 1.7)
        fr = fr.rotate(.7 * math.sin(t * 1.25) + .5 * beat(t), Image.BICUBIC, center=(fr.width / 2, BB[3]))
        sp = fr.resize((int(fr.width * s), int(fr.height * s)), Image.LANCZOS)
        img = bg_image(); floor_shadow(img, W / 2, fy + 8, 330)
        top = fy - BB[3] * s * br
        put(img, sp, W / 2, top + sp.height * br / 2, 1, 0, br, 0)
        wd = sub_at(t)
        if wd:
            f = mont(86, 800); d = ImageDraw.Draw(img); tw = d.textlength(wd, font=f)
            d.text((W / 2 - tw / 2, 420), wd, font=f, fill=INK)
        p.stdin.write(np.asarray(img.convert("RGB")).tobytes())
    p.stdin.close(); p.wait(); print("ok", out)


if __name__ == "__main__":
    main(sys.argv[1])
