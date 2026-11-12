"""Горизонтальные ролики 16:9 в плоском «объясняю на пальцах» стиле: всё рисуется кодом.

    python3 pipeline/flat16.py render episodes/long01 out.mp4      # FRAME_RANGE=a:b[:step] -> кадры в $FRAMES
    python3 pipeline/flat16.py still  episodes/long01 12.5 out.jpg  # один кадр на секунде t

Эпизод: dialogue.txt (только A: — рассказчик), audio/ (tts + dialogue_mix), shots.py:
    SHOTS = [(line, "якорь"|None, "scene", {параметры}), ...]   — смена кадра
    EVENTS = [(line, "якорь"|None, "event", {параметры}), ...]  — события внутри кадра
"""
import importlib.util, json, math, os, re, subprocess, sys, wave
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import topviz
from noir import norm, load_wav
from lux import master_mux

W, H, FPS, SS = 1920, 1080, 30, 2
OUT = (38, 38, 46); SKIN = (246, 208, 172); WHITE = (255, 255, 255)
HAND = os.path.join(ROOT, "assets/fonts/Caveat.ttf"); MONT = os.path.join(ROOT, "assets/fonts/Montserrat-VF.ttf")
_fc = {}


def font(path, size, wght):
    k = (path, size, wght)
    if k not in _fc:
        f = ImageFont.truetype(path, size)
        try: f.set_variation_by_axes([wght])
        except Exception: pass
        _fc[k] = f
    return _fc[k]


def S(v): return int(round(v * SS))
def ease(x): x = min(1., max(0., x)); return x * x * (3 - 2 * x)
def pop(x):  # 0..1 с лёгким перелётом
    x = min(1., max(0., x)); return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2 if x < 1 else 1.


# ---------- примитивы (координаты в 1x, рисуем на холсте SS) ----------
def ell(d, cx, cy, rx, ry, fill, ow=5, oc=OUT):
    if ow: d.ellipse([S(cx - rx - ow), S(cy - ry - ow), S(cx + rx + ow), S(cy + ry + ow)], fill=oc)
    d.ellipse([S(cx - rx), S(cy - ry), S(cx + rx), S(cy + ry)], fill=fill)


def rect(d, x0, y0, x1, y1, fill, r=0, ow=5, oc=OUT):
    if ow: d.rounded_rectangle([S(x0 - ow), S(y0 - ow), S(x1 + ow), S(y1 + ow)], S(r + ow) if r else 0, fill=oc)
    d.rounded_rectangle([S(x0), S(y0), S(x1), S(y1)], S(r), fill=fill)


def cap(d, a, b, r, fill, ow=5, oc=OUT, outline=True, body=True):
    def one(rr, c):
        d.line([S(a[0]), S(a[1]), S(b[0]), S(b[1])], fill=c, width=S(2 * rr))
        for p in (a, b): d.ellipse([S(p[0] - rr), S(p[1] - rr), S(p[0] + rr), S(p[1] + rr)], fill=c)
    if outline and ow: one(r + ow, oc)
    if body: one(r, fill)


def poly(d, pts, fill, ow=5, oc=OUT):
    P = [(S(x), S(y)) for x, y in pts]
    d.polygon(P, fill=fill)
    if ow: d.line(P + [P[0]], fill=oc, width=S(ow), joint="curve")


def text(d, x, y, s, size, fill, f=MONT, w=800, anchor="mm", stroke=0, sc=OUT):
    d.text((S(x), S(y)), s, font=font(f, S(size), w), fill=fill, anchor=anchor, stroke_width=S(stroke), stroke_fill=sc)


def icon_paste(img, name, cx, cy, size, alpha=1., rot=0):
    if S(size) < 4: return
    ic = topviz.icon(name, S(size))
    if rot: ic = ic.rotate(rot, Image.BICUBIC, expand=True)
    if alpha < 1: a = ic.split()[3].point(lambda v: int(v * alpha)); ic.putalpha(a)
    img.alpha_composite(ic, (S(cx) - ic.width // 2, S(cy) - ic.height // 2))


# ---------- персонажи ----------
TOONS = {
    "mad":  dict(hair=(52, 40, 34), top=(62, 70, 86), top2=(48, 55, 69), style="mad"),
    "man1": dict(hair=(120, 78, 44), top=(70, 120, 170), top2=(56, 98, 142), style="short"),
    "man2": dict(hair=(30, 30, 34), top=(186, 92, 72), top2=(158, 74, 58), style="buzz", glasses=True),
    "woman": dict(hair=(150, 72, 52), top=(176, 128, 186), top2=(150, 104, 160), style="long"),
    "kolya": dict(hair=(170, 170, 176), top=(150, 104, 72), top2=(124, 84, 58), style="short", mustache=True, glasses=True),
    "lesha": dict(hair=(110, 72, 40), top=(150, 156, 166), top2=(126, 132, 142), style="short"),
    "sasha": dict(hair=(110, 72, 40), top=(60, 140, 110), top2=(46, 116, 90), style="short"),
}
POSES = {  # (локоть, кисть) правой и левой руки относительно основания торса
    "rest":    {"R": ((165, -150), (160, -40)), "L": ((-165, -150), (-160, -40))},
    "up":      {"R": ((225, -200), (215, -365)), "L": ((-165, -150), (-160, -40))},
    "present": {"R": ((235, -170), (330, -235)), "L": ((-165, -150), (-160, -40))},
    "shrug":   {"R": ((225, -150), (255, -270)), "L": ((-225, -150), (-255, -270))},
    "hold":    {"R": ((185, -140), (110, -160)), "L": ((-165, -150), (-160, -40))},
    "chest":   {"R": ((150, -120), (35, -190)), "L": ((-165, -150), (-160, -40))},
}


def lerp(a, b, u): return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)


def pose_at(seq, t):
    """seq = [(время, имя позы)] по возрастанию; переход 0.3 с."""
    cur, prev, t0 = "rest", "rest", -9
    for tt, nm in seq:
        if tt <= t: prev, cur, t0 = cur, nm, tt
    u = ease((t - t0) / .3)
    out = {}
    for side in "RL":
        a, b = POSES[prev][side], POSES[cur][side]
        out[side] = (lerp(a[0], b[0], u), lerp(a[1], b[1], u))
    return out


def toon(img, kind, x, y, sc, t, talk=0., pose=None, expr="neutral", blink=False, look=(0, 0), seed=0):
    """Персонаж «по пояс»: (x, y) — основание торса. talk 0..1 — открытие рта."""
    sp = TOONS[kind]; d = ImageDraw.Draw(img)
    sway = math.sin(t * 1.3 + seed) * 4 + talk * 3 * math.sin(t * 9)
    P = lambda px, py: (x + (px + sway * (-py / 400)) * sc, y + py * sc)
    pose = pose or POSES["rest"]
    arm_r, hand_r = 34 * sc, 25 * sc
    # руки за туловищем (опущенные)
    def arm(side, front):
        el, ha = pose[side]
        sh = P(140 if side == "R" else -140, -255)
        raised = ha[1] < -120
        if raised != front: return
        e, h = P(*el), P(*ha)
        cap(d, sh, e, arm_r, sp["top"]); cap(d, e, h, arm_r, sp["top"])
        cap(d, sh, e, arm_r, sp["top"], outline=False); cap(d, e, h, arm_r * .96, sp["top"], outline=False)
        ell(d, h[0], h[1], hand_r, hand_r, SKIN, 5 * sc)
    arm("L", False); arm("R", False)
    # торс
    tx0, ty0 = P(-150, -300); tx1, _ = P(150, -300)
    rect(d, tx0, ty0, tx1, y + 60 * sc, sp["top"], 95 * sc, 6 * sc)
    hx, hy = P(0, -435)
    ell(d, hx, hy + 120 * sc, 112 * sc, 46 * sc, sp["top2"], 5 * sc)            # капюшон/воротник
    rect(d, hx - 30 * sc, hy + 60 * sc, hx + 30 * sc, hy + 120 * sc, SKIN, 8 * sc, 5 * sc)  # шея
    if kind == "mad":
        for sx in (-34, 34):
            d.line([S(hx + sx * sc), S(hy + 150 * sc), S(hx + sx * 1.1 * sc), S(hy + 235 * sc)], fill=(220, 224, 230), width=S(6 * sc))
    arm("L", True); arm("R", True)
    # голова
    r = 118 * sc
    if sp["style"] == "long":
        ell(d, hx, hy + 40 * sc, r * 1.12, r * 1.15, sp["hair"], 5 * sc)
    ell(d, hx, hy, r, r * 1.02, SKIN, 6 * sc)
    hair(d, sp, hx, hy, r, sc)
    # лицо
    ex, ey = 42 * sc, 6 * sc; lx, ly = look[0] * 6 * sc, look[1] * 4 * sc
    for s in (-1, 1):
        cx, cy = hx + s * ex + lx, hy + ey + ly
        if blink: d.line([S(cx - 12 * sc), S(cy), S(cx + 12 * sc), S(cy)], fill=OUT, width=S(6 * sc))
        else:
            d.ellipse([S(cx - 11 * sc), S(cy - 14 * sc), S(cx + 11 * sc), S(cy + 14 * sc)], fill=OUT)
            d.ellipse([S(cx - 2 * sc), S(cy - 9 * sc), S(cx + 5 * sc), S(cy - 2 * sc)], fill=WHITE)
        tilt = {"neutral": 0, "up": -10, "worried": 14 * s, "angry": -14 * s}.get(expr, 0)
        by = hy - 34 * sc - (10 * sc if expr in ("up", "surprised") else 0)
        bx = hx + s * ex
        d.line([S(bx - 18 * sc), S(by + tilt * s * .5 * sc), S(bx + 18 * sc), S(by - tilt * s * .5 * sc)], fill=OUT, width=S(8 * sc))
    if sp.get("glasses"):
        for s in (-1, 1):
            cx = hx + s * ex
            d.ellipse([S(cx - 30 * sc), S(hy - 22 * sc), S(cx + 30 * sc), S(hy + 34 * sc)], outline=OUT, width=S(6 * sc))
        d.line([S(hx - 12 * sc), S(hy), S(hx + 12 * sc), S(hy)], fill=OUT, width=S(6 * sc))
    my = hy + 58 * sc
    if sp.get("mustache"):
        poly(d, [(hx - 46 * sc, my - 10 * sc), (hx, my - 26 * sc), (hx + 46 * sc, my - 10 * sc), (hx + 30 * sc, my - 2 * sc), (hx, my - 12 * sc), (hx - 30 * sc, my - 2 * sc)], sp["hair"], 4 * sc)
    if expr == "surprised" and talk < .2:
        ell(d, hx, my, 13 * sc, 17 * sc, (120, 40, 46), 5 * sc)
    elif talk > .08:
        hh = (8 + 26 * talk) * sc
        ell(d, hx, my + 2 * sc, 24 * sc, hh, (120, 40, 46), 5 * sc)
    else:
        d.arc([S(hx - 26 * sc), S(my - 16 * sc), S(hx + 26 * sc), S(my + 10 * sc)], 20, 160, fill=OUT, width=S(7 * sc))


def hair(d, sp, hx, hy, r, sc):
    c, st = sp["hair"], sp["style"]
    box = [S(hx - r * 1.06), S(hy - r * 1.12), S(hx + r * 1.06), S(hy + r * .62)]
    ob = [box[0] - S(6 * sc), box[1] - S(6 * sc), box[2] + S(6 * sc), box[3] + S(6 * sc)]
    if st == "buzz":
        d.chord(ob, 190, 350, fill=OUT); d.chord(box, 190, 350, fill=c); return
    d.chord(ob, 180, 360, fill=OUT); d.chord(box, 180, 360, fill=c)
    y0 = hy - r * .25
    if st == "mad":  # чёлка набок острыми прядями
        pts = [(hx - r * 1.04, y0), (hx - r * .7, hy - r * .02), (hx - r * .45, y0 - r * .05), (hx - r * .15, hy + r * .02),
               (hx + r * .15, y0 - r * .08), (hx + r * .5, hy - r * .1), (hx + r * 1.04, y0), (hx + r * 1.04, hy - r * .6), (hx - r * 1.04, hy - r * .6)]
    elif st == "long":
        pts = [(hx - r * 1.04, y0), (hx - r * .3, hy - r * .18), (hx + r * .5, hy - r * .3), (hx + r * 1.04, y0), (hx + r * 1.04, hy - r * .6), (hx - r * 1.04, hy - r * .6)]
    else:
        pts = [(hx - r * 1.04, y0), (hx - r * .4, hy - r * .22), (hx + r * .2, hy - r * .3), (hx + r * 1.04, y0 - r * .1), (hx + r * 1.04, hy - r * .6), (hx - r * 1.04, hy - r * .6)]
    P = [(S(px), S(py)) for px, py in pts]
    d.polygon(P, fill=c); d.line(P[:-2], fill=OUT, width=S(6 * sc), joint="curve")


# ---------- Мэд: готовый риг из шортсов (rig/rig2.py) ----------
MAD_POSE = {"rest": "REST", "up": "UP", "present": "PRESENT", "shrug": "WIDE", "hold": "PRESENT", "chest": "CHEST", "one": "ONE", "thumb": "THUMB", "wave": "WAVE"}
_RIG = {}


def _rig():
    if not _RIG:
        sys.path.insert(0, os.path.join(ROOT, "rig"))
        from rig2 import Rig2
        import puppet_duo as pd
        r = Rig2(ball=True); _RIG.update(r=r, bb=r.body.im.getbbox(), GA=pd.GA, lerp=pd.lerp_pose, sd=pd.sd)
    return _RIG


def mad_pose(seq, t):
    R = _rig(); GA = R["GA"]
    cur, prev, t0 = "rest", "rest", -9
    for tt, nm in seq:
        if tt <= t: prev, cur, t0 = cur, nm, tt
    p = R["lerp"](GA[MAD_POSE[prev]], GA[MAD_POSE[cur]], ease((t - t0) / .35))
    out = {}
    for sd_, (th, pf, hand, ph) in p.items():  # лёгкое «живое» покачивание рук
        g = 1 if sd_ == "R" else -1
        if abs(R["sd"](pf, 90)) > 25:
            pf += 2.2 * math.sin(t * 2.1 + (0 if g > 0 else 1.7)); th += 2.5 * math.sin(t * 1.7 + (0 if g > 0 else 2.1))
        out[sd_] = (th, pf, hand, ph)
    return out


def mad_mouth(ep, t, on=True):
    if not on: return "closed"
    for w in ep.words:
        if w["start"] <= t <= w["end"]:
            vs = re.findall(r"[аеёиоуыэюя]", w["word"].lower())
            if not vs: return "slight"
            u = (t - w["start"]) / max(.04, w["end"] - w["start"])
            i = min(len(vs) - 1, int(u * len(vs))); ph = (u * len(vs)) % 1
            if ph < .18 or ph > .85: return "slight"
            return "O" if vs[i] in "оуёю" else ("A" if vs[i] in "ая" else "half")
    return "closed"


def mad_eyes(t):
    ph = (t + .4) % 3.7
    if ph < .05 or .13 <= ph < .18: return "half"
    return "closed" if .05 <= ph < .13 else "open"


BROWS = {  # (левая внешняя, левая внутренняя, правая внутренняя, правая внешняя) в координатах кадра рига
    "angry":    ((503, 139), (549, 155), (570, 155), (614, 139)),
    "worried":  ((503, 153), (549, 137), (570, 137), (614, 153)),
    "surprised": ((503, 134), (549, 128), (570, 128), (614, 134)),
}


def mad_brows(fr, expr):
    if expr not in BROWS: return fr
    d = ImageDraw.Draw(fr); skin = (248, 173, 134, 255); brow = (58, 40, 34, 255)
    for (a, b) in (((505, 150), (547, 142)), ((572, 142), (612, 150))):
        d.line([a, b], fill=skin, width=17); [d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=skin) for x, y in (a, b)]
    p = BROWS[expr]
    for (a, b) in ((p[0], p[1]), (p[2], p[3])):
        d.line([a, b], fill=(20, 14, 16, 255), width=14)
        d.line([a, b], fill=brow, width=9)
    return fr


def expr_at(ep, t):
    cur = "neutral"
    for tt, kw in ep.ev.get("mexpr", []):
        if tt <= t: cur = kw["e"]
    return cur


def mad(img, ep, t, cx, floor, h, seq=(), talk=True, mouth=None, eyes=None, expr=None):
    """Мэд целиком; floor — где стоят ноги (можно ниже кадра, тогда видно по пояс), h — рост в 1x пикселях."""
    R = _rig(); r, bb = R["r"], R["bb"]
    fr = r.frame(mad_pose(list(seq), t), eyes or mad_eyes(t), mouth or mad_mouth(ep, t, talk))
    fr = mad_brows(fr, expr if expr is not None else expr_at(ep, t))
    fr = fr.rotate(.6 * math.sin(t * 1.25), Image.BICUBIC, center=(fr.width / 2, bb[3]))
    s = S(h) / (bb[3] - bb[1]) * (1 + .004 * math.sin(t * 1.7))
    sp = fr.resize((round(fr.width * s), round(fr.height * s)), Image.LANCZOS)
    img.alpha_composite(sp, (round(S(cx) - sp.width / 2), round(S(floor) - bb[3] * s)))


# ---------- сцены ----------
BG_STYLE = os.environ.get("BG_STYLE", "room")


def wall(d, col, floor=None, fy=780):
    """Фон сцены. BG_STYLE: room — комната; notebook — тетрадь в клетку; studio — студийный градиент с бликом."""
    st = BG_STYLE
    if st == "notebook":
        d.rectangle([0, 0, S(W), S(H)], fill=(250, 248, 240))
        for x in range(0, W + 1, 44): d.line([S(x), 0, S(x), S(H)], fill=(206, 222, 238), width=S(2))
        for y in range(0, H + 1, 44): d.line([0, S(y), S(W), S(y)], fill=(206, 222, 238), width=S(2))
        d.line([S(150), 0, S(150), S(H)], fill=(236, 150, 150), width=S(4))
        if floor: d.rectangle([0, S(fy + 40), S(W), S(H)], fill=(236, 232, 220)); d.line([0, S(fy + 40), S(W), S(fy + 40)], fill=(190, 186, 176), width=S(4))
        return
    if st == "studio":
        top, bot = (46, 64, 104), (98, 132, 190)
        for y in range(0, S(H), 8):
            u = y / S(H); c = tuple(int(top[i] + (bot[i] - top[i]) * u) for i in range(3))
            d.rectangle([0, y, S(W), y + 8], fill=c)
        d.ellipse([S(W / 2 - 700), S(120), S(W / 2 + 700), S(1100)], fill=(120, 154, 210))
        d.ellipse([S(W / 2 - 520), S(220), S(W / 2 + 520), S(1000)], fill=(140, 172, 222))
        if floor: d.rectangle([0, S(fy + 40), S(W), S(H)], fill=(58, 78, 122))
        return
    if st == "chalk":
        d.rectangle([0, 0, S(W), S(H)], fill=(46, 72, 62))
        rng = np.random.default_rng(3)
        for _ in range(26):  # следы мела
            x, y, L = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(80, 260)
            d.line([S(x), S(y), S(x + L), S(y + rng.uniform(-20, 20))], fill=(62, 90, 78), width=S(rng.uniform(8, 22)))
        d.rectangle([0, 0, S(W), S(18)], fill=(150, 108, 70)); d.rectangle([0, S(H - 18), S(W), S(H)], fill=(150, 108, 70))
        if floor: d.rectangle([0, S(fy + 40), S(W), S(H)], fill=(40, 62, 54))
        return
    if st == "doodle":
        d.rectangle([0, 0, S(W), S(H)], fill=(252, 238, 214))
        c = (240, 220, 190); k = 0
        for y in range(40, H, 150):
            for x in range(40 + (75 if (y // 150) % 2 else 0), W, 150):
                k += 1; m = k % 4
                if m == 0: d.ellipse([S(x - 22), S(y - 22), S(x + 22), S(y + 22)], outline=c, width=S(5)); d.text((S(x), S(y)), "₽", font=font(MONT, S(26), 800), fill=c, anchor="mm")
                elif m == 1: d.line([S(x - 26), S(y + 16), S(x - 6), S(y - 2), S(x + 6), S(y + 8), S(x + 26), S(y - 18)], fill=c, width=S(5))
                elif m == 2: d.rounded_rectangle([S(x - 28), S(y - 16), S(x + 28), S(y + 16)], S(5), outline=c, width=S(5))
                else: d.text((S(x), S(y)), "%", font=font(MONT, S(40), 800), fill=c, anchor="mm")
        if floor: d.rectangle([0, S(fy + 40), S(W), S(H)], fill=(240, 214, 176)); d.line([0, S(fy + 40), S(W), S(fy + 40)], fill=OUT, width=S(5))
        return
    if st == "shapes":
        d.rectangle([0, 0, S(W), S(H)], fill=(236, 240, 248))
        for (x, y, r, c) in ((1650, 180, 260, (255, 214, 120)), (260, 900, 320, (186, 222, 200)), (1500, 950, 200, (246, 190, 190)), (380, 160, 140, (190, 210, 246))):
            d.ellipse([S(x - r), S(y - r), S(x + r), S(y + r)], fill=c)
        if floor: d.rectangle([0, S(fy + 40), S(W), S(H)], fill=(218, 224, 238))
        return
    if st == "city":
        top, bot = (196, 226, 246), (240, 246, 252)
        for y in range(0, S(H), 8):
            u = y / S(H); d.rectangle([0, y, S(W), y + 8], fill=tuple(int(top[i] + (bot[i] - top[i]) * u) for i in range(3)))
        rng = np.random.default_rng(7); x = 0
        while x < W:
            w_, h_ = rng.uniform(90, 180), rng.uniform(180, 460)
            d.rectangle([S(x), S(780 - h_), S(x + w_), S(800)], fill=(174, 196, 218))
            for wy in range(int(780 - h_ + 30), 760, 50):
                for wx in range(int(x + 20), int(x + w_ - 20), 36): d.rectangle([S(wx), S(wy), S(wx + 16), S(wy + 22)], fill=(204, 222, 238))
            x += w_ + rng.uniform(6, 30)
        d.rectangle([0, S(780), S(W), S(H)], fill=(150, 170, 150)) if floor else None
        return
    d.rectangle([0, 0, S(W), S(H)], fill=col)
    if floor: d.rectangle([0, S(fy), S(W), S(H)], fill=floor); d.line([0, S(fy), S(W), S(fy)], fill=OUT, width=S(5))


def window(d, x0, y0, x1, y1, sky=(150, 200, 236)):
    rect(d, x0, y0, x1, y1, (236, 232, 222), 6, 6)
    rect(d, x0 + 18, y0 + 18, x1 - 18, y1 - 18, sky, 0, 4)
    mx = (x0 + x1) / 2; d.line([S(mx), S(y0 + 18), S(mx), S(y1 - 18)], fill=(236, 232, 222), width=S(14))
    for cx, cy, rr in ((x0 + 90, y0 + 90, 26), (x0 + 125, y0 + 85, 34)):
        d.ellipse([S(cx - rr * 1.6), S(cy - rr), S(cx + rr * 1.6), S(cy + rr)], fill=(246, 250, 252))


def table_fg(d, y=770):
    rect(d, -20, y, W + 20, H + 40, (190, 142, 98), 0, 6)
    d.rectangle([0, S(y + 6), S(W), S(y + 34)], fill=(210, 162, 116))


def jar(img, cx, by, w, h, fill_frac=1., t=0):
    d = ImageDraw.Draw(img)
    x0, x1, y0 = cx - w / 2, cx + w / 2, by - h
    rect(d, x0, y0 + h * .1, x1, by, (214, 236, 244), w * .16, 6)
    # купюры внутри
    top = by - 14 - (h * .78) * fill_frac
    if fill_frac > .02:
        rect(d, x0 + 16, top, x1 - 16, by - 14, (128, 186, 120), w * .1, 4)
        k = 0; yy = by - 30
        while yy > top + 14:
            d.line([S(x0 + 26), S(yy), S(x1 - 26), S(yy)], fill=(98, 152, 92), width=S(4)); yy -= 22; k += 1
    d.rounded_rectangle([S(x0 + 14), S(y0 + h * .16), S(x0 + 30), S(by - h * .2)], S(8), fill=(250, 254, 255))  # блик
    rect(d, x0 - 10, y0 - 6, x1 + 10, y0 + h * .1, (196, 72, 64), 10, 6)  # крышка


def calendar(img, cx, cy, year, flip=0.):
    d = ImageDraw.Draw(img)
    rect(d, cx - 110, cy - 130, cx + 110, cy + 130, WHITE, 10, 6)
    rect(d, cx - 110, cy - 130, cx + 110, cy - 70, (214, 70, 64), 10, 6)
    text(d, cx, cy + 25, str(year), 78 * (1 + .18 * max(0., 1 - flip * 4)), OUT, w=900)


def price_tag(img, cx, cy, s, rot=0., col=(250, 214, 90), tc=OUT, struck=0., new=None, new_u=0., fs=64):
    tag = Image.new("RGBA", (S(560), S(300)), (0, 0, 0, 0)); d = ImageDraw.Draw(tag)
    poly(d, [(60, 40), (520, 40), (520, 260), (60, 260), (10, 150)], col, 6)
    ell(d, 52, 150, 14, 14, (255, 250, 230), 5)
    text(d, 290, 150 - (40 if new else 0) * (1 if new_u > 0 else 0), s, fs, tc, w=900)
    if struck > 0:
        L = 330 * struck
        d.line([S(125), S(150 - (40 if new_u > 0 else 0)), S(125 + L), S(150 - (40 if new_u > 0 else 0))], fill=(214, 50, 48), width=S(10))
    if new and new_u > 0:
        hand_write(tag, 290, 205, new, 70, (214, 50, 48), new_u)
    tag = tag.rotate(rot, Image.BICUBIC, expand=True)
    img.alpha_composite(tag, (S(cx) - tag.width // 2, S(cy) - tag.height // 2))


def hand_write(img, cx, cy, s, size, col, u, anchor="mm"):
    """Рукописный текст «пишется» слева направо (u 0..1)."""
    if u <= 0: return
    f = font(HAND, S(size), 700)
    bb = f.getbbox(s); tw, th = bb[2] - bb[0], bb[3] - bb[1]
    lay = Image.new("RGBA", (tw + S(20), th + S(30)), (0, 0, 0, 0))
    ImageDraw.Draw(lay).text((S(10) - bb[0], S(10) - bb[1]), s, font=f, fill=col)
    if u < 1:
        cut = int(lay.width * ease(u)); m = Image.new("L", lay.size, 0); ImageDraw.Draw(m).rectangle([0, 0, cut, lay.height], fill=255)
        a = Image.composite(lay.split()[3], Image.new("L", lay.size, 0), m); lay.putalpha(a)
    ox = {"mm": lay.width // 2, "lm": 0, "rm": lay.width}[anchor]
    img.alpha_composite(lay, (S(cx) - ox, S(cy) - lay.height // 2))


def hand_arrow(img, p0, p1, col, u, bend=.25, w=6):
    if u <= 0: return
    d = ImageDraw.Draw(img)
    mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    nx, ny = -(p1[1] - p0[1]) * bend, (p1[0] - p0[0]) * bend
    c = (mx + nx, my + ny); n = 40; k = max(2, int(n * ease(u)))
    pts = [((1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * c[0] + s * s * p1[0], (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * c[1] + s * s * p1[1]) for s in [i / n for i in range(k + 1)]]
    d.line([(S(a), S(b)) for a, b in pts], fill=col, width=S(w), joint="curve")
    if u >= .98:
        (ax, ay), (bx, by) = pts[-3], pts[-1]; ang = math.atan2(by - ay, bx - ax)
        for da in (2.6, -2.6):
            d.line([S(bx), S(by), S(bx + 26 * math.cos(ang + da)), S(by + 26 * math.sin(ang + da))], fill=col, width=S(w))


def label(img, t, t0, s, x, y, col, arrow_to=None, size=66):
    """Рукописная подпись со стрелкой (стрелка выходит с той стороны подписи, где цель), появляется с t0."""
    u = (t - t0) / .55
    if u <= 0: return
    if BG_STYLE == "chalk": col = (255, 236, 150) if col[0] > 150 and col[1] < 120 else (245, 245, 240)
    hand_write(img, x, y, s, size, col, min(1, u))
    if arrow_to:
        start = (x, y - size * .6) if arrow_to[1] < y else (x, y + size * .6)
        hand_arrow(img, start, arrow_to, col, min(1, max(0, (t - t0 - .35) / .4)))


def card(img, cx, cy, w, h, u, icon_name, cap_text, sub=None):
    if u <= 0: return
    k = pop(u); lay = Image.new("RGBA", (S(w + 40), S(h + 40)), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    rect(d, 20, 20, w + 20, h + 20, WHITE, 28, 6)
    ic = topviz.icon(icon_name, S(h * .48)); lay.alpha_composite(ic, (S(20 + w / 2) - ic.width // 2, S(40)))
    text(d, 20 + w / 2, 20 + h * .74, cap_text, 42, OUT, w=800)
    if sub: text(d, 20 + w / 2, 20 + h * .87, sub, 32, (110, 110, 120), w=600)
    if k != 1: lay = lay.resize((max(1, int(lay.width * k)), max(1, int(lay.height * k))), Image.BICUBIC)
    img.alpha_composite(lay, (S(cx) - lay.width // 2, S(cy) - lay.height // 2))


def cross(img, cx, cy, r, u, col=(220, 50, 48)):
    if u <= 0: return
    d = ImageDraw.Draw(img)
    for i, (a, b) in enumerate((((-1, -1), (1, 1)), ((1, -1), (-1, 1)))):
        uu = min(1, max(0, u * 2 - i))
        if uu <= 0: continue
        p0 = (cx + a[0] * r, cy + a[1] * r); p1 = (p0[0] + (b[0] - a[0]) * r * uu, p0[1] + (b[1] - a[1]) * r * uu)
        d.line([S(p0[0]), S(p0[1]), S(p1[0]), S(p1[1])], fill=col, width=S(16))


# ---------- эпизод ----------
class Ep:
    def __init__(self, ep):
        self.dir = ep
        r = json.load(open(os.path.join(ep, "audio/result_final.json")))
        self.words, self.lines, self.dur = r["words"], r["lines"], r["duration_seconds"]
        self.lw = [[w for w in self.words if w["line"] == i] for i in range(len(self.lines))]
        self.voice = os.path.join(ep, "audio/voice_final.wav")
        sp = importlib.util.spec_from_file_location("shots", os.path.join(ep, "shots.py")); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
        self.m = m; self.tail = getattr(m, "TAIL", 2.5); self.total = self.dur + self.tail
        self.shots = sorted([(self.at(li, ph), sc, kw) for li, ph, sc, kw in m.SHOTS], key=lambda x: x[0])
        self.ev = {}
        for li, ph, name, kw in getattr(m, "EVENTS", []):
            self.ev.setdefault(name, []).append((self.at(li, ph), kw))
        v = load_wav(self.voice, 16000); hop = 16000 // FPS
        rms = np.array([np.sqrt(np.mean(v[i * hop:(i + 1) * hop] ** 2) + 1e-9) for i in range(len(v) // hop + 1)])
        self.env = np.clip(rms / (np.percentile(rms, 95) + 1e-6), 0, 1)

    def at(self, li, phrase):
        if li == -1: return self.dur + .3
        if phrase is None: return self.lines[li]["start"]
        p = [norm(x) for x in phrase.split() if norm(x)]
        n = [norm(w["word"]) for w in self.lw[li]]
        for i in range(len(n) - len(p) + 1):
            if n[i:i + len(p)] == p: return self.lw[li][i]["start"]
        raise KeyError(f"{phrase!r} нет в реплике {li}")

    def t_ev(self, name, i=0, default=1e9):
        e = self.ev.get(name, []); return e[i][0] if len(e) > i else default

    def talk(self, t):
        i = int(t * FPS)
        return float(self.env[i]) if 0 <= i < len(self.env) else 0.

    def shot(self, t):
        cur = self.shots[0]
        for s in self.shots:
            if s[0] <= t: cur = s
        return cur


def blink_at(t, seed=0):
    ph = (t + seed * 1.7) % 3.4; return ph < .12


SCENES = {}
OVERLAY = []
def scene(fn): SCENES[fn.__name__] = fn; return fn


def frame(ep, i):
    t = i / FPS
    t0, name, kw = ep.shot(t)
    img = Image.new("RGBA", (S(W), S(H)), (0, 0, 0, 255))
    SCENES[name](img, ep, t, t - t0, kw)
    if OVERLAY: OVERLAY[0](img, ep, t, t0)
    out = cv2.resize(np.asarray(img.convert("RGB")), (W, H), interpolation=cv2.INTER_AREA)
    z = kw.get("zoom", .03)  # медленный наезд камеры внутри кадра
    k, (cx, cy) = 1., kw.get("focus", (W / 2, H / 2))
    if z:
        nxt = [s[0] for s in ep.shots if s[0] > t0] + [ep.total]
        u = (t - t0) / max(.5, nxt[0] - t0); k = 1 + z * u
    for tp, pk in ep.ev.get("punch", []):  # резкий наезд на ключевом слове
        if tp >= t0 and tp <= t < tp + pk.get("hold", 1.2):
            u = ease((t - tp) / .14) * (1 - ease((t - tp - pk.get("hold", 1.2) + .25) / .25))
            k *= 1 + pk.get("z", .14) * u; cx, cy = pk.get("x", cx), pk.get("y", cy)
    if k != 1:
        M = np.float32([[k, 0, cx * (1 - k)], [0, k, cy * (1 - k)]])
        out = cv2.warpAffine(out, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if kw.get("film"): out = film(out, i, kw["film"])
    if getattr(ep.m, "PROGRESS", None): out = progress(out, ep, t)
    return out


_VIG = {}


def film(out, i, amt=1.):
    """Старая плёнка: сепия, зерно, виньетка, редкие царапины."""
    f = out.astype(np.float32)
    g = f @ np.array([[.393, .349, .272], [.769, .686, .534], [.189, .168, .131]], np.float32)
    f = f * (1 - .6 * amt) + np.clip(g, 0, 255) * .6 * amt
    rng = np.random.default_rng(i)
    f += rng.normal(0, 9 * amt, (H // 4, W // 4, 1)).repeat(4, 0).repeat(4, 1)
    if "v" not in _VIG:
        yy, xx = np.mgrid[0:H, 0:W]; r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        _VIG["v"] = np.clip(1 - .35 * (r - .55), .55, 1)[..., None].astype(np.float32)
    f *= 1 - (1 - _VIG["v"]) * amt
    if rng.random() < .25 * amt:
        x = int(rng.uniform(0, W)); f[:, x:x + 2] = f[:, x:x + 2] * .6 + 90
    return np.clip(f, 0, 255).astype(np.uint8)


def progress(out, ep, t):
    """Тонкая полоска глав сверху: (метка, доля начала) из PROGRESS, заполняется по времени."""
    bar = ep.m.PROGRESS; y0, h = 0, 12
    out[y0:y0 + h] = (out[y0:y0 + h] * .35 + np.array([36, 46, 72]) * .65).astype(np.uint8)
    tot = getattr(ep.m, "PROG_TOTAL", ep.total); x = int(W * min(1, (getattr(ep.m, "PROG_T0", 0.) + t) / tot)); out[y0:y0 + h, :x] = (255, 196, 60)
    for _, fr in bar[1:]: xx = int(W * fr); out[y0:y0 + h, xx - 2:xx + 2] = (20, 24, 36)
    return out


# ---------- рендер ----------
ENC = ["-c:v", "libx264", "-preset", os.environ.get("PRESET", "veryfast"), "-crf", os.environ.get("CRF", "18"), "-pix_fmt", "yuv420p", "-g", "60"]


def _worker(args):
    ep_dir, lo, hi, seg = args
    ep = Ep(ep_dir)
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"] + ENC + [seg], stdin=subprocess.PIPE)
    for i in range(lo, hi):
        p.stdin.write(frame(ep, i).tobytes())
        if (i - lo) % 300 == 0: print(f"  [{os.path.basename(seg)}] {i - lo}/{hi - lo}", flush=True)
    p.stdin.close(); p.wait()


def _env(n, a, d, sr=44100):
    t = np.arange(n) / sr; return np.minimum(1, t / max(1e-4, a)) * np.exp(-t / d)


def sfx(kind, sr=44100):
    from scipy.signal import butter, lfilter
    rng = np.random.default_rng(len(kind))
    def bp(x, lo, hi): b, a = butter(2, [lo / (sr / 2), hi / (sr / 2)], "band"); return lfilter(b, a, x)
    if kind == "pop":
        n = int(.11 * sr); t = np.arange(n) / sr; f = 900 * np.exp(-t * 18) + 260
        return .5 * np.sin(2 * np.pi * np.cumsum(f) / sr) * _env(n, .002, .03)
    if kind in ("ding", "clink"):
        n = int((.9 if kind == "ding" else .3) * sr); t = np.arange(n) / sr; base = 1318 if kind == "ding" else 2400
        x = sum(a * np.sin(2 * np.pi * base * m * t) * np.exp(-t / dd) for a, m, dd in ((1, 1, .35), (.5, 1.5, .25), (.3, 2.01, .15)))
        return (.3 if kind == "ding" else .18) * x
    if kind == "thud":
        n = int(.45 * sr); t = np.arange(n) / sr
        x = np.sin(2 * np.pi * np.cumsum(75 * np.exp(-t * 4) + 40) / sr) * _env(n, .003, .16)
        return .95 * x + .25 * bp(rng.normal(0, 1, n), 80, 900) * _env(n, .001, .05)
    if kind == "tick":
        n = int(.02 * sr); return .22 * bp(rng.normal(0, 1, n), 2500, 6000) * _env(n, .0005, .004)
    if kind == "scribble":
        n = int(.45 * sr); t = np.arange(n) / sr
        am = .5 + .5 * np.sign(np.sin(2 * np.pi * 11 * t)); return .12 * bp(rng.normal(0, 1, n), 1800, 5000) * am * _env(n, .01, .3)
    if kind == "flip":
        n = int(.12 * sr); return .2 * bp(rng.normal(0, 1, n), 1200, 7000) * _env(n, .004, .03)
    if kind == "scratch":
        n = int(.45 * sr); t = np.arange(n) / sr; x = rng.normal(0, 1, n)
        y = np.concatenate([bp(x[k:k + 2205], 300 + 3000 * abs(math.sin(k / 3000)), 600 + 4000 * abs(math.sin(k / 3000))) for k in range(0, n, 2205)])[:n]
        return .35 * y * _env(n, .01, .25)
    if kind == "click":
        n = int(.03 * sr); return .3 * bp(rng.normal(0, 1, n), 600, 3000) * _env(n, .0005, .008)
    return np.zeros(1)


def music_sad(dur, sr=44100, tense=False):
    """Тревожная тема: ля-минор Am-F-C-G, пэд + мягкое «пианино» восьмыми, для tense — пульс-сердцебиение."""
    n = int(dur * sr); out = np.zeros(n, np.float32); t = np.arange(n) / sr
    chords = ((57, 60, 64), (53, 57, 60), (48, 55, 64), (55, 59, 62)); spb = 60 / 76; bar = spb * 4
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    for ci in range(int(dur / bar) + 1):
        ch = chords[ci % 4]; s0 = int(ci * bar * sr); s1 = min(n, int((ci + 1) * bar * sr + .6 * sr))
        if s0 >= n: break
        tt = np.arange(s1 - s0) / sr; env = np.minimum(1, tt / .9) * np.minimum(1, np.maximum(0, (bar + .6 - tt) / .6))
        out[s0:s1] += .05 * env * sum(np.sin(2 * np.pi * hz(m - 12) * tt) for m in ch)
        for k in range(8):  # арпеджио
            m = ch[(0, 1, 2, 1, 0, 2, 1, 2)[k]] + (12 if k % 4 == 2 else 0)
            a0 = s0 + int(k * spb / 2 * sr); L = min(n - a0, int(1.6 * sr))
            if L <= 0: continue
            tk = np.arange(L) / sr; out[a0:a0 + L] += .06 * (np.sin(2 * np.pi * hz(m) * tk) + .3 * np.sin(4 * np.pi * hz(m) * tk)) * np.exp(-tk / .5)
        if tense:
            for b in range(4):
                a0 = s0 + int(b * spb * sr); L = min(n - a0, int(.25 * sr))
                if L > 0: tk = np.arange(L) / sr; out[a0:a0 + L] += .12 * np.sin(2 * np.pi * 55 * tk) * np.exp(-tk / .07)
    return out


def music_track(ep, sr, n):
    import beat as bt
    secs = getattr(ep.m, "MUSIC_SECTIONS", None)
    if not secs: return bt.beat(ep.total, sr, style=getattr(ep.m, "MUSIC", "chill"))[:n]
    times = [(ep.at(li, ph) if li >= 0 else 0., st) for li, ph, st in secs] + [(ep.total, None)]
    out = np.zeros(n, np.float32); xf = int(1.2 * sr)
    for (a, st), (b, _) in zip(times, times[1:]):
        dur = b - a + 1.2
        tr = music_sad(dur, sr, st == "tense") if st in ("sad", "tense") else bt.beat(dur, sr, style=st)
        tr = tr[:int(dur * sr)]; i0 = int(a * sr); L = min(len(tr), n - i0)
        w = np.ones(L, np.float32); w[:min(xf, L)] = np.linspace(0, 1, min(xf, L)); w[-min(xf, L):] *= np.linspace(1, 0, min(xf, L))
        out[i0:i0 + L] += tr[:L] * w * (2.2 if st in ("sad", "tense") else 1)
    return out


def sfx_track(ep, sr, n):
    out = np.zeros(n, np.float32); cache = {}
    for t0, kw in ep.ev.get("sfx", []):
        kinds = [kw["s"]] * kw.get("n", 1)
        for j, kd in enumerate(kinds):
            if kd not in cache: cache[kd] = sfx(kd, sr).astype(np.float32)
            x = cache[kd] * kw.get("g", 1.); i0 = int((t0 + kw.get("off", 0.) + j * kw.get("every", .07)) * sr); L = min(len(x), n - i0)
            if L > 0 and i0 >= 0: out[i0:i0 + L] += x[:L]
    return out


def music_bed(ep, out):
    sr = 44100; v = load_wav(ep.voice, sr); n = int(ep.total * sr)
    voice = np.zeros(n, np.float32); voice[:min(n, len(v))] = v[:n]
    m = music_track(ep, sr, n)
    env = np.convolve(np.abs(voice), np.ones(sr // 12) / (sr // 12), "same")
    duck = 1 - .5 * np.clip(env / (np.percentile(env, 95) * .35 + 1e-6), 0, 1)
    tt = np.arange(n) / sr
    mix = voice * .95 + m * getattr(ep.m, "MUSIC_GAIN", .08) * duck * np.clip((ep.total - tt) / 1.5, 0, 1) * np.clip(tt / .8, 0, 1)
    mix = mix + sfx_track(ep, sr, n) * getattr(ep.m, "SFX_GAIN", .55)
    mix = mix / max(1, np.max(np.abs(mix)) / .97)
    with wave.open(out, "w") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes((mix * 32767).astype(np.int16).tobytes())


def srt(ep, out):
    """Субтитры для YouTube (не вшиваются): куски по ~7 слов или до знака препинания."""
    chunks, cur = [], []
    for w in ep.words:
        cur.append(w)
        if len(cur) >= 7 or w["word"].rstrip().endswith((".", "!", "?", ",", ":", "—")) and len(cur) >= 3:
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    ts = lambda s: f"{int(s // 3600):02d}:{int(s % 3600 // 60):02d}:{int(s % 60):02d},{int(s * 1000 % 1000):03d}"
    with open(out, "w") as f:
        for k, c in enumerate(chunks, 1):
            f.write(f"{k}\n{ts(c[0]['start'])} --> {ts(c[-1]['end'] + .15)}\n{' '.join(w['word'].strip() for w in c)}\n\n")


def render(ep_dir, out):
    ep = Ep(ep_dir); N = int(ep.total * FPS)
    rng = os.environ.get("FRAME_RANGE")
    if rng:
        FR = os.environ.get("FRAMES", "/tmp/f16"); os.makedirs(FR, exist_ok=True)
        a, b, *s = map(int, rng.split(":"))
        for i in range(a, min(b, N), s[0] if s else 1): Image.fromarray(frame(ep, i)).save(f"{FR}/{i:05d}.jpg", quality=88)
        print("stills ->", FR); return
    procs = max(1, os.cpu_count() or 2)
    tmp = os.path.splitext(out)[0] + "_parts"; os.makedirs(tmp, exist_ok=True)
    bnd = [N * k // procs for k in range(procs + 1)]
    jobs = [(ep_dir, bnd[k], bnd[k + 1], os.path.join(tmp, f"seg{k}.mp4")) for k in range(procs)]
    import multiprocessing as mp
    ps = [mp.get_context("fork").Process(target=_worker, args=(j,)) for j in jobs]
    for p in ps: p.start()
    for p in ps:
        p.join()
        if p.exitcode: raise SystemExit("render worker failed")
    lst = os.path.join(tmp, "list.txt"); open(lst, "w").write("".join(f"file '{os.path.abspath(j[3])}'\n" for j in jobs))
    wav = os.path.join(tmp, "mix.wav"); music_bed(ep, wav)
    master_mux(lst, wav, out); srt(ep, os.path.splitext(out)[0] + ".srt"); print("done", out)


if __name__ == "__main__":
    import flat16 as F  # сцены регистрируются в модуле flat16, не в __main__
    cmd, ep = sys.argv[1], sys.argv[2].rstrip("/")
    if cmd == "render": F.render(ep, sys.argv[3])
    elif cmd == "still":
        e = F.Ep(ep); Image.fromarray(F.frame(e, int(float(sys.argv[3]) * FPS))).save(sys.argv[4], quality=92); print(sys.argv[4])
else:
    import flat16_scenes  # noqa: F401  (регистрирует сцены)
