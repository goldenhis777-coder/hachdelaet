"""Тестовый ролик марионетки: реплика A из story06 (2.6–10.3 c), жесты по ключевым кадрам, моргание, рот по словам."""
import math, re, sys, json, subprocess, os
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, "/home/claude/hachdelaet/pipeline"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import make_rig
from flat import bg_image, floor_shadow, put, W, H, mont, INK

EP = "/home/claude/hachdelaet/episodes/story06/audio"
T0, T1, FPS = 2.55, 10.45, 30
WORDS = [w for w in json.load(open(f"{EP}/result_final.json"))["words"] if T0 <= w["start"] < T1 - .2]

REST = {"L": (0, 90, None, None), "R": (0, 90, None, None)}
# ключевые позы: (время от начала клипа, поза). Руки: (плечо CCW, направление предплечья, кисть, направление кисти)
KEYS = [
    (0.0, REST),
    (0.35, REST),
    (0.9, {"L": (0, 90, None, None), "R": (14, 10, "palm", -55)}),          # «Всё началось…» — раскрытая ладонь
    (2.1, {"L": (0, 90, None, None), "R": (12, 18, "palm", -48)}),
    (2.6, {"L": (0, 90, None, None), "R": (32, -6, "point", None)}),        # «…сорок четвёртого» — указывает
    (3.3, {"L": (0, 90, None, None), "R": (30, -2, "point", None)}),
    (3.8, {"L": (-12, 168, "palm", -125), "R": (12, 12, "palm", -55)}),     # «в американском отеле собрались» — обе ладони
    (5.1, {"L": (-10, 160, "palm", -130), "R": (10, 20, "palm", -50)}),
    (5.6, {"L": (0, 90, None, None), "R": (10, -40, "thumb", -14)}),        # «семьсот тридцать делегатов» — большой палец
    (6.6, {"L": (0, 90, None, None), "R": (8, -36, "thumb", -10)}),
    (7.2, REST),
    (8.0, REST),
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
        # «живость»: пока рука поднята, она чуть покачивается
        lift = 1 - abs(pf - 90) / 90 < 1 and abs(pf - 90) > 20
        if lift:
            pf += 4 * math.sin(t * 3.3 + (0 if s == "R" else 1.7)); ph += 5 * math.sin(t * 4.1 + 0.6)
        out[s] = (th, pf, hand, ph if hand else None)
    return out


def eyes_at(t):
    for b in (1.25, 4.35, 6.95):
        d = t - b
        if 0 <= d < .05 or .13 <= d < .18: return "half"
        if .05 <= d < .13: return "closed"
    if 2.6 <= t < 3.4: return "side"          # смотрит туда, куда указывает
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
    return "smile"


def sub_at(t):
    tg = t + T0; cur = None
    for w in WORDS:
        if w["start"] - .03 <= tg: cur = w
    return cur["word"].strip(" .,!?") if cur else ""


def main(out):
    rig = make_rig()
    dur = T1 - T0; n = int(dur * FPS)
    BB = rig.body.im.getbbox(); ch = BB[3] - BB[1]
    target_h = 1000; s = target_h / ch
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
        sp = fr.resize((int(fr.width * s), int(fr.height * s)), Image.LANCZOS)
        img = bg_image()
        floor_shadow(img, W / 2, fy + 8, 330)
        # низ ботинок (BB[3]) — на полу
        cx = W / 2; top = fy - BB[3] * s * br
        put(img, sp, cx, top + sp.height * br / 2, 1, 0, br, 0)
        wd = sub_at(t)
        if wd:
            f = mont(86, 800); d = ImageDraw.Draw(img); tw = d.textlength(wd, font=f)
            d.text((W / 2 - tw / 2, 600), wd, font=f, fill=INK)
        p.stdin.write(np.asarray(img.convert("RGB")).tobytes())
        if i % 30 == 0: img.convert("RGB").save(f"/tmp/ra_{i:03d}.jpg")
    p.stdin.close(); p.wait(); print("ok", out)


if __name__ == "__main__":
    main(sys.argv[1])
