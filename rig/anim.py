"""Тестовый ролик марионетки: реплика A из story06 (2.6–10.3 c), жесты по ключевым кадрам, моргание, рот по словам."""
import math, re, sys, json, subprocess, os
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, "/home/claude/hachdelaet/pipeline"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig2 import Rig2
from flat import bg_image, floor_shadow, put, W, H, mont, INK

EP = "/home/claude/hachdelaet/episodes/story06/audio"
T0, T1, FPS = 2.55, 10.45, 30
WORDS = [w for w in json.load(open(f"{EP}/result_final.json"))["words"] if T0 <= w["start"] < T1 - .2]

REST = {"L": (95, 94, None, None), "R": (85, 86, None, None)}
WIDE = {"L": (148, 172, "palm", 185), "R": (32, 8, "palm", -5)}            # руки широко в стороны
UP = {"L": (160, 235, "palm", 245), "R": (20, -55, "palm", -65)}            # обе руки вверх-в стороны
PRESENT = {"L": (95, 95, None, None), "R": (18, -4, "palm", -12)}           # показывает рукой в сторону
CHEST = {"L": (95, 95, None, None), "R": (78, 212, "palm", 240)}            # рука у груди
HEAD = {"L": (95, 95, None, None), "R": (-72, 205, "relax", 215)}           # чешет голову
ONE = {"L": (95, 95, None, None), "R": (55, 270, "point", 275)}             # палец вверх, локоть в сторону
THUMB = {"L": (125, -10, "thumb", -10), "R": (85, 86, None, None)}          # большой палец
# смена жеста на смысловых словах, переходы ~0.25 c (как у конкурента — быстро и мягко)
KEYS = [
    (0.00, REST), (0.12, REST),
    (0.40, WIDE), (1.15, WIDE),          # «Всё началось»
    (1.40, ONE), (2.10, ONE),            # «в июле тысяча девятьсот»
    (2.35, HEAD), (2.95, HEAD),          # «сорок четвёртого»
    (3.20, PRESENT), (4.10, PRESENT),    # «В американском отеле»
    (4.35, UP), (4.85, UP),              # «собрались»
    (5.10, CHEST), (5.95, CHEST),        # «семьсот тридцать делегатов»
    (6.20, THUMB), (6.95, THUMB),        # «из сорока четырёх»
    (7.30, REST), (8.00, REST),          # «стран.»
]


def ease(x): x = min(1., max(0., x)); return x * x * (3 - 2 * x)


def pose_at(t):
    for (ta, pa), (tb, pb) in zip(KEYS, KEYS[1:]):
        if ta <= t <= tb: break
    else: return KEYS[-1][1]
    u = ease((t - ta) / max(1e-6, tb - ta))
    out = {}
    for s in "LR":
        a, b = pa[s], pb[s]
        th = a[0] + (b[0] - a[0]) * u
        pf = a[1] + (b[1] - a[1]) * u
        hand = (b[2] if u > .4 else a[2]) if a[2] != b[2] else a[2]
        ha = a[3] if a[3] is not None else (a[1] if a[2] is None else a[1])
        hb = b[3] if b[3] is not None else b[1]
        if a[2] is None: ha = hb
        if b[2] is None: hb = ha
        ph = ha + (hb - ha) * u
        # «живость»: поднятая рука чуть «отбивает» ударные слова и еле заметно плавает
        if abs(pf - 90) > 25:
            bt = beat(t)
            pf += 2.2 * math.sin(t * 2.1 + (0 if s == "R" else 1.7)) + 5 * bt * (1 if s == "R" else -1)
            th += 2.5 * math.sin(t * 1.7 + (0 if s == "R" else 2.1)) + 4 * bt * (-1 if s == "R" else 1)
            if ph is not None: ph += 4 * bt
        out[s] = (th, pf, hand, ph if hand else None)
    return out


def beat(t):
    """Импульс в начале каждого слова (быстро вверх, плавно назад)."""
    tg = t + T0; v = 0.
    for w in WORDS:
        d = tg - w["start"]
        if 0 <= d < .45: v = max(v, math.sin(math.pi * min(1, d / .12) / 2) * math.exp(-d * 7))
    return v


def eyes_at(t):
    for b in (1.25, 4.35, 6.95):
        d = t - b
        if 0 <= d < .05 or .13 <= d < .18: return "half"
        if .05 <= d < .13: return "closed"
    return "open"


VOW = re.compile(r"[аеёиоуыэюя]", re.I)


def mouth_at(t):
    tg = t + T0
    for w in WORDS:
        if w["start"] <= tg <= w["end"]:
            vs = VOW.findall(w["word"])
            if not vs: return "slight"
            u = (tg - w["start"]) / max(.04, w["end"] - w["start"])
            i = min(len(vs) - 1, int(u * len(vs)))
            ph = (u * len(vs)) % 1
            if ph < .18 or ph > .85: return "slight"
            v = vs[i].lower()
            return "O" if v in "оуёю" else ("A" if v in "ая" else "half")
    return "closed"


def sub_at(t):
    tg = t + T0; cur = None
    for w in WORDS:
        if w["start"] - .03 <= tg: cur = w
    return cur["word"].strip(" .,!?") if cur else ""


def main(out):
    rig = Rig2(ball=True)
    dur = T1 - T0; n = int(dur * FPS)
    BB = rig.body.im.getbbox(); ch = BB[3] - BB[1]
    target_h = 1180; s = target_h / ch
    wav = "/tmp/rig_a.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(T0), "-t", str(dur), "-i", f"{EP}/voice_final.wav", wav], check=True)
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                          "-shortest", out], stdin=subprocess.PIPE)
    fy = 1760
    for i in range(n):
        t = i / FPS
        fr = rig.frame(pose_at(t), eyes_at(t), mouth_at(t))
        br = 1 + .004 * math.sin(t * 1.7)
        # корпус слегка покачивается вокруг ступней и «кивает» на ударных словах
        sway = .7 * math.sin(t * 1.25) + .5 * beat(t)
        fr = fr.rotate(sway, Image.BICUBIC, center=(fr.width / 2, BB[3]))
        sp = fr.resize((int(fr.width * s), int(fr.height * s)), Image.LANCZOS)
        img = bg_image()
        floor_shadow(img, W / 2, fy + 8, 330)
        # низ ботинок (BB[3]) — на полу
        cx = W / 2; top = fy - BB[3] * s * br
        put(img, sp, cx, top + sp.height * br / 2, 1, 0, br, 0)
        wd = sub_at(t)
        if wd:
            f = mont(86, 800); d = ImageDraw.Draw(img); tw = d.textlength(wd, font=f)
            d.text((W / 2 - tw / 2, 420), wd, font=f, fill=INK)
        p.stdin.write(np.asarray(img.convert("RGB")).tobytes())
        if i % 15 == 0: img.convert("RGB").save(f"/tmp/ra_{i:03d}.jpg")
    p.stdin.close(); p.wait(); print("ok", out)


if __name__ == "__main__":
    main(sys.argv[1])
