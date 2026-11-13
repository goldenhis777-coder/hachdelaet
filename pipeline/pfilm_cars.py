"""«Как россияне с зарплатой 70 тысяч покупают Geely и Chery за 2,5 миллиона?» — рисованный стиль (pfilm), первая минута.

    python3 pipeline/pfilm_cars.py render episodes/long02_demo out.mp4
    python3 pipeline/pfilm_cars.py still  episodes/long02_demo 12.5 out.jpg
"""
import math, os, sys
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import flat16 as F
import pfilm as pf
import paint2d as p
import pfilm_bros as B
from pfilm import W, H, ease, pop, place, T, Sc, R, cached, chip, bubble, overlay, font, FONT, HAND
from paint2d import full, lin, mask_poly, mask_ell, put, shade, ink, strokes, blur_noise, begin, end

WW = 2600  # ширина «мира» двора для панорамы


# ---------- фон: двор утром, поздняя осень ----------
def bg_yard():
    begin(201)
    put(full(np.ones((p.H, p.W))), lin((186, 196, 210), (236, 214, 190), 0, 0, 0, 640))
    put(mask_ell(1500, 170, 120, 120), (255, 238, 210), .35); put(mask_ell(1500, 170, 60, 60), (255, 246, 226), .8)
    for bx, bw, top in ((-40, 860, 150), (900, 1080, 120)):  # пятиэтажки
        m = mask_poly([(bx, top), (bx + bw, top), (bx + bw, 700), (bx, 700)], round_=False); put(m, lin((206, 196, 180), (176, 168, 156), bx, 0, bx + bw, 0)); ink(m, 1.8)
        for k in range(1, bw // 60): put(mask_poly([(bx + k * 60 - 1, top), (bx + k * 60 + 1, top), (bx + k * 60 + 1, 700), (bx + k * 60 - 1, 700)], round_=False), (160, 152, 140), .5)
        for fl in range(5):
            y = top + 30 + fl * 104
            for wx in range(bx + 40, bx + bw - 60, 120):
                lit = (wx // 120 + fl) % 7 == 0
                w_ = mask_poly([(wx, y), (wx + 62, y), (wx + 62, y + 66), (wx, y + 66)], round_=False); put(w_, (250, 214, 140) if lit else lin((120, 140, 160), (70, 84, 100), 0, y, 0, y + 66)); ink(w_, 1.2)
                put(mask_poly([(wx + 29, y), (wx + 33, y), (wx + 33, y + 66), (wx + 29, y + 66)], round_=False), (230, 226, 216))
                if (wx // 120 + fl) % 3 == 1 and fl > 0:  # балконы
                    b_ = mask_poly([(wx - 14, y + 66), (wx + 76, y + 66), (wx + 76, y + 100), (wx - 14, y + 100)], round_=False); put(b_, (190, 184, 172)); ink(b_, 1.2)
        put(mask_poly([(bx, top - 10), (bx + bw, top - 10), (bx + bw, top + 4), (bx, top + 4)], round_=False), (120, 112, 104))
    for x, h in ((80, 360), (760, 300), (1840, 380)):  # голые деревья
        put(mask_poly([(x - 10, 760), (x + 10, 760), (x + 6, 760 - h), (x - 6, 760 - h)]), (70, 56, 46))
        rng = np.random.default_rng(x)
        for k in range(14):
            a = rng.uniform(-70, 70); yb = 760 - h * rng.uniform(.4, .95); L = rng.uniform(60, 150)
            put(mask_poly([(x - 3, yb), (x + 3, yb), (x + L * math.sin(math.radians(a)) + 1, yb - L * math.cos(math.radians(a))), (x + L * math.sin(math.radians(a)) - 1, yb - L * math.cos(math.radians(a)))], round_=False, smooth=.8), (80, 64, 52))
        for k in range(20): put(mask_ell(x + rng.uniform(-120, 120), 760 - h * rng.uniform(.5, 1), rng.uniform(4, 9), rng.uniform(3, 6)), (220, 160, 60), .9)
    # земля, площадка, лавочка, турник
    put(mask_poly([(0, 700), (1920, 700), (1920, 1080), (0, 1080)], round_=False), lin((150, 140, 120), (110, 104, 96), 0, 700, 0, 1080))
    put(mask_poly([(0, 820), (1920, 820), (1920, 1080), (0, 1080)], round_=False), lin((92, 94, 100), (70, 72, 78), 0, 820, 0, 1080))  # асфальт парковки
    for x in range(60, 1920, 260): put(mask_poly([(x, 980), (x + 8, 980), (x + 30, 1080), (x + 22, 1080)], round_=False), (220, 220, 214), .7)  # разметка
    rng = np.random.default_rng(5)
    for k in range(60): put(mask_ell(rng.uniform(0, 1920), rng.uniform(705, 815), rng.uniform(4, 8), rng.uniform(2, 4)), (214, 150, 60), .8)  # листья
    for q in ([(1300, 600), (1310, 600), (1310, 760), (1300, 760)], [(1450, 600), (1460, 600), (1460, 760), (1450, 760)], [(1296, 600), (1464, 600), (1464, 612), (1296, 612)]):
        m = mask_poly(q, round_=False); put(m, (60, 70, 90)); ink(m, 1)
    seat = mask_poly([(380, 720), (620, 720), (620, 736), (380, 736)], round_=False); put(seat, (150, 100, 60)); ink(seat, 1.2)
    back = mask_poly([(380, 680), (620, 680), (620, 700), (380, 700)], round_=False); put(back, (150, 100, 60)); ink(back, 1.2)
    for x in (396, 600): put(mask_poly([(x, 736), (x + 8, 736), (x + 8, 770), (x, 770)], round_=False), (50, 50, 54))
    for cx, col in ((450, (120, 70, 90)), (550, (80, 90, 120))):  # бабушки
        body = mask_poly([(cx - 34, 728), (cx + 34, 728), (cx + 30, 650), (cx - 30, 650)]); put(body, col); ink(body, 1.2)
        put(mask_ell(cx, 632, 18, 20), (226, 176, 140)); sc = mask_poly([(cx - 22, 626), (cx + 22, 626), (cx + 20, 606), (cx, 598), (cx - 20, 606)]); put(sc, (200, 190, 170)); ink(sc, 1)
    return end()


# ---------- кроссовер сбоку ----------
CARS = {"white": ((236, 236, 232), (200, 200, 198)), "grey": ((128, 132, 138), (96, 100, 106)), "blue": ((70, 104, 150), (52, 78, 116))}


def car_layer(col):
    def fn():
        c1, c2 = CARS[col]; begin(300 + len(col))
        put(mask_ell(960, 1052, 380, 18), (20, 20, 24), .35)
        body = mask_poly([(590, 1010), (588, 940), (620, 905), (720, 880), (800, 800), (1110, 790), (1210, 870), (1310, 892), (1336, 940), (1334, 1010)])
        put(body, lin(c1, c2, 0, 800, 0, 1010)); shade(body, lin((.15,), (-.1,), 600, 0, 1330, 0), 1.); ink(body, 2.2)
        put(mask_poly([(596, 960), (1330, 960), (1330, 1012), (594, 1012)], round_=False) * body, (40, 42, 46), .55)  # обвес
        gl = mask_poly([(820, 810), (950, 806), (952, 878), (742, 882)]); put(gl, lin((60, 74, 92), (24, 30, 40), 0, 806, 0, 882)); ink(gl, 1.6)
        gl2 = mask_poly([(968, 805), (1100, 802), (1180, 872), (968, 876)]); put(gl2, lin((60, 74, 92), (24, 30, 40), 0, 806, 0, 876)); ink(gl2, 1.6)
        put(mask_poly([(840, 816), (880, 814), (800, 874), (770, 876)], round_=False), (220, 230, 240), .35)  # блик
        for x in (960, 1150): put(mask_poly([(x, 880), (x + 3, 880), (x + 3, 990), (x, 990)], round_=False), (60, 60, 64), .7)
        for x in (900, 1090): put(mask_poly([(x, 905), (x + 34, 905), (x + 34, 913), (x, 913)], round_=False), (40, 40, 44))
        put(mask_poly([(1296, 900), (1334, 906), (1334, 926), (1300, 922)]), (255, 236, 190)); put(mask_poly([(592, 905), (616, 902), (616, 928), (592, 930)]), (200, 40, 40))
        put(mask_poly([(758, 870), (790, 866), (796, 884), (762, 888)]), c2); ink(mask_poly([(758, 870), (790, 866), (796, 884), (762, 888)]), 1)
        for wx in (720, 1200):
            put(mask_ell(wx, 1000, 70, 70), (24, 24, 26)); put(mask_ell(wx, 1000, 40, 40), (170, 174, 180)); put(mask_ell(wx, 1000, 14, 14), (90, 92, 96))
            for a in range(0, 360, 72):
                put(mask_poly([(wx, 1000), (wx + 38 * math.cos(math.radians(a - 8)), 1000 + 38 * math.sin(math.radians(a - 8))), (wx + 38 * math.cos(math.radians(a + 8)), 1000 + 38 * math.sin(math.radians(a + 8)))], round_=False), (120, 122, 128))
            ink(mask_ell(wx, 1000, 70, 70), 1.6)
        return end()
    return cached("car_" + col, fn)


# ---------- настоящий Мэд (риг канала): рот по гласным слов, моргание, брови ----------
from PIL import Image as _Im
_PMAP = {"rest": "rest", "present": "present", "open": "shrug", "up": "up", "shrug": "shrug", "point": "one", "one": "one", "thumb": "thumb"}
_EMAP = {"happy": "neutral", "doubt": "worried", "neutral": "neutral", "surprised": "surprised", "worried": "worried", "angry": "angry"}


def draw_mad(dst, ep, t, cx, floor, h, seq=(), expr="neutral", talk=True):
    Rg = F._rig(); r, bb = Rg["r"], Rg["bb"]
    sq = [(tt, _PMAP.get(ps, "rest")) for tt, ps in seq]
    fr = r.frame(F.mad_pose(sq, t), F.mad_eyes(t), F.mad_mouth(ep, t, talk))
    fr = F.mad_brows(fr, _EMAP.get(expr, "neutral"))
    fr = fr.rotate(.6 * math.sin(t * 1.25), _Im.BICUBIC, center=(fr.width / 2, bb[3]))
    sc = h / (bb[3] - bb[1]) * (1 + .004 * math.sin(t * 1.7))
    w2, h2 = max(1, round(fr.width * sc)), max(1, round(fr.height * sc))
    a = np.asarray(fr.resize((w2, h2), _Im.LANCZOS)).astype(np.float32)
    x0, y0 = round(cx - w2 / 2), round(floor - bb[3] * sc)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w2), min(H, y0 + h2)
    if xb <= xa or yb <= ya: return
    sub = a[ya - y0:yb - y0, xa - x0:xb - x0]; al = sub[..., 3:4] / 255.
    roi = dst[ya:yb, xa:xb]; roi *= 1 - al; roi += sub[..., :3] * al


def mad_at(dst, ep, t, cx, scale, seq=(), expr="neutral"):
    """Мэд по пояс: cx — центр, scale≈1 — голова у верхней трети кадра."""
    draw_mad(dst, ep, t, cx, 1080 + 560 * scale, 1350 * scale, seq, expr)


# ---------- жизнь машин ----------
CAR_PTS = {"wheels": ((720, 1000), (1200, 1000)), "head": (1316, 914), "tail": (604, 916), "exh": (600, 1010)}


def car_xy(x, y, s, px, py): return x + (px - 960) * s, y + (py - 1010) * s


def car_fx(dst, x, y, s, t, wheel_rot=None, blink=None, glint=None, exhaust=False, head_on=False):
    if wheel_rot is not None:
        for px, py in CAR_PTS["wheels"]:
            cx_, cy_ = car_xy(x, y, s, px, py); rr = 38 * s
            cv2.circle(dst, (int(cx_), int(cy_)), int(rr), (170, 174, 180), -1, cv2.LINE_AA)
            for k in range(5):
                a = wheel_rot + k * 2 * math.pi / 5
                cv2.line(dst, (int(cx_), int(cy_)), (int(cx_ + rr * math.cos(a)), int(cy_ + rr * math.sin(a))), (100, 102, 108), max(2, int(9 * s)), cv2.LINE_AA)
            cv2.circle(dst, (int(cx_), int(cy_)), int(13 * s), (80, 82, 86), -1, cv2.LINE_AA)
    on = head_on or (blink is not None and 0 <= blink < 1.2 and (blink % .4) < .2)
    if on:
        for key, col in (("head", (255, 236, 170)), ("tail", (255, 70, 50))):
            cx_, cy_ = car_xy(x, y, s, *CAR_PTS[key])
            g = pf.glow_map(int(cx_), int(cy_), int(90 * s))
            dst += g * np.array(col, np.float32) * .9
    if glint is not None and 0 <= glint <= 1:  # блик бежит по кузову
        x0 = car_xy(x, y, s, 600 + 740 * glint, 0)[0]
        ys0, ys1 = int(car_xy(x, y, s, 0, 800)[1]), int(car_xy(x, y, s, 0, 960)[1])
        lay = np.zeros((H, W), np.float32)
        cv2.line(lay, (int(x0), ys1), (int(x0 + 60 * s), ys0), 1., max(3, int(26 * s)), cv2.LINE_AA)
        lay = cv2.GaussianBlur(lay, (0, 0), 6 * s + 1)
        dst += lay[..., None] * np.array([255, 255, 255], np.float32) * .35
    if exhaust:
        ex, ey = car_xy(x, y, s, *CAR_PTS["exh"])
        for k in range(7):
            ph = (t * .7 + k / 7) % 1
            px_, py_ = ex - 30 * s - ph * 160 * s, ey - ph * 80 * s; r_ = (12 + 50 * ph) * s
            sub = np.zeros((H, W), np.float32); cv2.circle(sub, (int(px_), int(py_)), int(r_), 1., -1, cv2.LINE_AA)
            dst += cv2.GaussianBlur(sub, (0, 0), r_ * .5 + 1)[..., None] * np.array([235, 235, 240], np.float32) * (1 - ph) * .25


def door_open(dst, x, y, s, u, col):
    """передняя дверь распахивается к зрителю (петли у переднего края)."""
    if u <= 0: return
    P_ = lambda px, py: car_xy(x, y, s, px, py)
    hx, top, bot = 1150, 806, 990
    inner = np.array([P_(968, 812), P_(1150, 808), P_(1150, 985), P_(968, 985)], np.int32)
    cv2.fillPoly(dst, [inner], (34, 30, 30), cv2.LINE_AA)
    cv2.fillPoly(dst, [np.array([P_(990, 900), P_(1130, 900), P_(1130, 960), P_(990, 960)], np.int32)], (70, 52, 44), cv2.LINE_AA)  # сиденье
    th = math.radians(70 * ease(u)); L = 182
    fx = hx - L * math.cos(th); grow = 1 + .35 * math.sin(th)
    q = np.array([P_(hx, top), P_(fx, top - 30 * math.sin(th)), P_(fx, bot + 30 * math.sin(th) * grow), P_(hx, bot)], np.int32)
    c = np.array(CARS[col][0], np.float32) * (.8 - .2 * math.sin(th))
    cv2.fillPoly(dst, [q], tuple(float(v) for v in c), cv2.LINE_AA); cv2.polylines(dst, [q], True, (24, 22, 20), 3, cv2.LINE_AA)
    wq = np.array([P_(hx - 8, top + 6), P_(fx + 6, top - 24 * math.sin(th)), P_(fx + 6, 870), P_(hx - 8, 870)], np.int32)
    cv2.fillPoly(dst, [wq], (60, 78, 98), cv2.LINE_AA)


LEAVES = np.random.default_rng(9).uniform(0, 1, (40, 4))


def leaves(dst, t):
    for x0, y0, sp, ph in LEAVES:
        y = (y0 * 1200 + t * (40 + 50 * sp)) % 1200 - 60; x = x0 * W + 40 * math.sin(t * (1 + sp) + ph * 6)
        cv2.ellipse(dst, (int(x), int(y)), (8, 4), (t * 90 + ph * 360) % 360, 0, 360, (214, 150, 60), -1, cv2.LINE_AA)


L = {}


def lay(n, fn):
    if n not in L: L[n] = cached(n, fn)
    return L[n]


def bgarr(n, fn):
    k = n + "_arr"
    if k not in L:
        l = lay(n, fn); a = np.zeros((H, W, 3), np.float32); h, w = l.img.shape[:2]; a[l.y0:l.y0 + h, l.x0:l.x0 + w] = l.img[..., :3]; L[k] = a
    return L[k]


def put_car(dst, col, x, y, s, sticker=False, door=0.):
    lc = L.setdefault("car_" + col, car_layer(col))
    A = T(x - 960 * s, y - 1010 * s) @ Sc(s, s); place(dst, lc, A)
    if sticker:  # треугольник «Ш» на заднем стекле
        cx, cy = x + (1120 - 960) * s, y + (835 - 1010) * s; r = 22 * s
        pts = np.array([[cx, cy - r], [cx + r, cy + r * .8], [cx - r, cy + r * .8]], np.int32)
        cv2.fillPoly(dst, [pts], (250, 250, 250), cv2.LINE_AA); cv2.polylines(dst, [pts], True, (200, 30, 30), max(2, int(4 * s)), cv2.LINE_AA)


def tw(ep, li, ph=None): return ep.at(li, ph)


def mad(ep, t): return ep.talk(t)


def yard_frame(ep, t, cars=True, fx=None):
    dst = bgarr("bg_yard", bg_yard).copy()
    leaves(dst, t)
    if cars:
        fx = fx or {}
        for col, x, st in (("white", 420, False), ("grey", 980, False), ("blue", 1540, True)):
            put_car(dst, col, x, 1000, .62, sticker=st)
            car_fx(dst, x, 1000, .62, t, **fx.get(col, {}))
    return dst


def s_yard(ep, t, lt, i):  # реплика 0
    dst = yard_frame(ep, t, cars=False)
    put_car(dst, "white", 420, 1000, .62); put_car(dst, "grey", 980, 1000, .62)
    # синий Coolray заезжает и паркуется
    u = ease(lt / 5.5); x = 2300 + (1540 - 2300) * u; rot = -(2300 - x) / (38 * .62)
    put_car(dst, "blue", x, 1000 - 3 * math.sin(lt * 9) * (1 - u), .62, sticker=True)
    car_fx(dst, x, 1000, .62, t, wheel_rot=rot, head_on=u < .98, exhaust=True)
    R_ = [(0, "rest"), (tw(ep, 0, "Пятиэтажки"), "present"), (tw(ep, 0, "Здесь"), "rest"), (tw(ep, 0, "Зарплаты"), "open")]
    mad_at(dst, ep, t, 1250, .62, R_)
    cam = (1.3 - .25 * ease(lt / 9), 760 + 260 * ease(lt / 9), 420 + 110 * ease(lt / 9))
    out = pf.post(dst, i, [(1500, 170, 900, (255, 220, 170), .35)], .92, cam, teal=.6)

    def ov(d):
        chip(d, "Набережные Челны · суббота, 9:00", 60, 90, lt / .4, 40, "white")
        chip(d, "зарплаты ~70 000 ₽", 60, 172, (t - tw(ep, 0, "Зарплаты")) / .3, 44, "black")
    return overlay(out, ov)


def s_park(ep, t, lt, i):  # реплика 1: панорама по парковке
    tw_ = [tw(ep, 1, "Белый"), tw(ep, 1, "Серый"), tw(ep, 1, "Ещё")]
    cols = ("white", "grey", "blue")
    fx = {c: dict(blink=t - a, glint=(t - a - .2) / 1.2) for c, a in zip(cols, tw_)}
    fx["blue"]["exhaust"] = True
    dst = yard_frame(ep, t, fx=fx)
    xs = (420, 980, 1540)
    k = sum(1 for x in tw_ if t >= x) - 1
    targ = xs[max(0, k)] if k >= 0 else 300
    prev = xs[k - 1] if k >= 1 else 300
    u = ease((t - (tw_[k] if k >= 0 else 0)) / .6) if k >= 0 else 0
    cx = prev + (targ - prev) * u
    if t > tw(ep, 1, "Каждая"): cx = cx + (960 - cx) * ease((t - tw(ep, 1, "Каждая")) / .8)
    z = 1.9 if t < tw(ep, 1, "Каждая") else 1.9 - .9 * ease((t - tw(ep, 1, "Каждая")) / .8)
    cy = min(860, 1080 - 540 / z)
    out = pf.post(dst, i, [(1500, 170, 900, (255, 220, 170), .35)], .92, (z, cx, cy), teal=.6)

    def ov(d):
        names = ("Geely Coolray", "Chery Tiggo", "Geely Coolray")
        if k >= 0 and t < tw(ep, 1, "Каждая"): chip(d, names[k], 960, 160, (t - tw_[k]) / .3, 54, "white", "c")
        if t >= tw(ep, 1, "Каждая"):
            for j, x in enumerate(xs):
                sx = 960 + (x - 960) * 1.0
                chip(d, "≈ 2 500 000 ₽", int(sx), 700, (t - tw(ep, 1, "Каждая") - .8 - j * .15) / .3, 40, "red", "c")
    return overlay(out, ov)


def s_calc(ep, t, lt, i):  # реплика 2: калькулятор
    dst = yard_frame(ep, t, fx={"blue": dict(exhaust=True)})
    t_m = tw(ep, 2, "Математика")
    Rm = [(0, "rest"), (tw(ep, 2, "Машина"), "one"), (tw(ep, 2, "Чтобы"), "present"), (t_m, "shrug")]
    mad_at(dst, ep, t, 1460, .85, Rm, "surprised" if t > t_m else "neutral")
    out = pf.post(dst, i, [(1500, 170, 900, (255, 220, 170), .3)], .78, (1.05, 960, 540), teal=.6)

    def ov(d):
        u = ease(lt / .35); x0, y0, w, h = 160, 160 - (1 - u) * 60, 760, 640
        d.rounded_rectangle([x0, y0, x0 + w, y0 + h], 36, fill=(34, 36, 42, int(240 * u)), outline=(14, 14, 16, 255), width=5)
        d.rounded_rectangle([x0 + 40, y0 + 40, x0 + w - 40, y0 + 250], 18, fill=(196, 214, 186, int(255 * u)))
        f = font(FONT, 58, 800)
        lines = [("2 520 000", tw(ep, 2, "Машина")), ("÷ 70 000", tw(ep, 2, "Зарплата")), ("= 36 месяцев", tw(ep, 2, "Чтобы"))]
        shown = [s for s, a in lines if t >= a]
        for j, s in enumerate(shown[-2:] if len(shown) < 3 else shown[-1:]):
            d.text((x0 + w - 70, y0 + 120 + j * 80 if len(shown) < 3 else y0 + 150), s, font=f if len(shown) < 3 else font(FONT, 76, 900), fill=(30, 40, 30, 255), anchor="rm")
        for r in range(3):
            for c in range(4):
                bx, by = x0 + 50 + c * 170, y0 + 290 + r * 105
                d.rounded_rectangle([bx, by, bx + 150, by + 85], 16, fill=(72, 76, 86, int(255 * u)) if c < 3 else (206, 120, 40, int(255 * u)))
                d.text((bx + 75, by + 42), "789÷456×123−"[r * 4 + c], font=font(FONT, 40, 700), fill=(240, 240, 240, int(255 * u)), anchor="mm")
        if t > tw(ep, 2, "Чтобы"):
            chip(d, "3 года без еды и квартиры", 540, 860, (t - tw(ep, 2, "Чтобы") - .4) / .3, 46, "black", "c")
        k_ = (t - t_m) / .3
        if k_ > 0:
            s = pop(k_); fs = font(FONT, int(96 * s), 900)
            d.text((960, 960), "МАТЕМАТИКА НЕ СХОДИТСЯ", font=fs, fill=(214, 40, 32, 255), anchor="mm", stroke_width=6, stroke_fill=(250, 248, 244, 255))
    return overlay(out, ov)


def s_three(ep, t, lt, i):  # реплика 3: три вопроса, дверь машины
    dst = yard_frame(ep, t, cars=False)
    leaves(dst, t)
    put_car(dst, "white", 760, 1000, 1.05)
    door_open(dst, 760, 1000, 1.05, (t - tw(ep, 3, "откроем")) / .9, "white")
    car_fx(dst, 760, 1000, 1.05, t, glint=(lt % 4) / 1.4)
    Rm = [(0, "present"), (tw(ep, 3, "Сколько"), "one"), (tw(ep, 3, "На"), "present"), (tw(ep, 3, "И"), "up")]
    mad_at(dst, ep, t, 1600, .8, Rm)
    out = pf.post(dst, i, [(1500, 170, 900, (255, 220, 170), .3)], .82, (1.0 + .04 * ease(lt / 8), 960, 560), teal=.6)

    def ov(d):
        items = [("1", "сколько она стоит на самом деле", tw(ep, 3, "Сколько")), ("2", "на какие деньги её купили", tw(ep, 3, "На")), ("3", "сколько было бы, если не покупать", tw(ep, 3, "И"))]
        for j, (n, s, a) in enumerate(items):
            u = (t - a) / .3
            if u <= 0: continue
            y = 120 + j * 100
            d.rounded_rectangle([60, y - 38, 120, y + 38], 12, fill=(214, 40, 32, 255))
            d.text((90, y), n, font=font(FONT, 46, 900), fill=(255, 255, 255, 255), anchor="mm")
            chip(d, s, 136, y, u, 44, "white")
    return overlay(out, ov)


def s_bait(ep, t, lt, i):  # реплика 4: ТГ-байт
    dst = bgarr("bg_study", B.bg_study).copy()
    tg = tw(ep, 4, "В"); go = tw(ep, 4, "заходи")
    Rm = [(0, "present"), (tg, "rest"), (go, "point")]
    mad_at(dst, ep, t, 700, 1.0, Rm)
    out = pf.post(dst, i, [(1285, 420, 700, (255, 200, 130), .35)], .8, (1.0 + .03 * ease(lt / 9), 900, 520))

    def ov(d):
        u = ease((t - tg) / .45)
        if u > 0:
            sh = 10 * math.sin((t - go) * 40) * max(0, 1 - (t - go) / .4) if t > go else 0
            x0 = 1920 - 720 * u + sh; y0 = 260
            d.rounded_rectangle([x0, y0, x0 + 620, y0 + 400], 28, fill=(250, 250, 248, 255), outline=(30, 30, 30, 255), width=3)
            d.ellipse([x0 + 30, y0 + 30, x0 + 110, y0 + 110], fill=(42, 158, 214, 255))
            d.polygon([(x0 + 52, y0 + 72), (x0 + 92, y0 + 52), (x0 + 82, y0 + 92), (x0 + 72, y0 + 78)], fill=(255, 255, 255, 255))
            d.text((x0 + 130, y0 + 52), "Мэд Инвестор", font=font(FONT, 38, 800), fill=(20, 20, 20, 255), anchor="lm")
            d.text((x0 + 130, y0 + 92), "Telegram-канал", font=font(FONT, 28, 500), fill=(110, 110, 110, 255), anchor="lm")
            d.text((x0 + 40, y0 + 175), "идеи на $1 000", font=font(FONT, 58, 900), fill=(30, 140, 70, 255), anchor="lm")
            d.text((x0 + 40, y0 + 245), "только для подписчиков", font=font(FONT, 32, 600), fill=(60, 60, 60, 255), anchor="lm")
            d.rounded_rectangle([x0 + 40, y0 + 295, x0 + 580, y0 + 370], 20, fill=(42, 158, 214, 255))
            d.text((x0 + 310, y0 + 333), "ссылка в описании ↓", font=font(FONT, 36, 800), fill=(255, 255, 255, 255), anchor="mm")
        chip(d, "Мэд Инвестор", 60, 90, lt / .3, 50, "black")
        chip(d, "учу считать деньги так, чтобы богатеть", 60, 172, (lt - .4) / .3, 40, "white")
        if t > go: chip(d, "ссылку скоро уберу", 1530, 720, (t - go) / .25, 40, "red", "c")
    return overlay(out, ov)


def s_ch1(ep, t, lt, i):  # реплики 5–6: средняя vs медиана
    dst = bgarr("bg_study", B.bg_study).copy()
    a_avg, a_med, a_70 = tw(ep, 5, "средняя"), tw(ep, 5, "медиана"), tw(ep, 6, "Так")
    Rm = [(0, "rest"), (a_avg, "present"), (a_med, "present"), (a_70, "up"), (tw(ep, 6, "Обычный"), "open")]
    mad_at(dst, ep, t, 1500, .9, Rm, "surprised" if a_med <= t < a_med + 1.5 else "neutral")
    out = pf.post(dst, i, [(1285, 420, 700, (255, 200, 130), .3)], .7, (1.0, 960, 540))

    def ov(d):
        # плашка главы
        k = lt / .35
        if lt < 2.2:
            a = int(255 * min(1, k) * min(1, (2.2 - lt) / .3))
            d.rectangle([0, 420, 1920, 620], fill=(18, 18, 20, int(a * .9)))
            d.text((960, 520), "ГЛАВА 1. КТО ПОКУПАЕТ", font=font(FONT, 80, 900), fill=(250, 248, 244, a), anchor="mm")
            return
        base, x0 = 900, 180
        d.rounded_rectangle([100, 120, 1060, 960], 30, fill=(246, 243, 236, 235), outline=(30, 30, 30, 255), width=3)
        d.text((140, 170), "зарплата в России, ₽/мес", font=font(FONT, 36, 700), fill=(40, 40, 40, 255), anchor="lm")
        for j, (lab, val, a_, col) in enumerate((("средняя", 113000, a_avg, (150, 150, 156)), ("медиана", 65900, a_med, (42, 140, 84)))):
            u = ease((t - a_) / .8)
            if u <= 0: continue
            hpx = int(val / 120000 * 620 * u); bx = x0 + 60 + j * 420
            d.rectangle([bx, base - hpx, bx + 280, base], fill=col + (255,))
            d.text((bx + 140, base - hpx - 40), f"{int(val * u):,}".replace(",", " "), font=font(FONT, 54, 900), fill=(30, 30, 30, 255), anchor="mm")
            d.text((bx + 140, base + 32), lab, font=font(FONT, 36, 700), fill=(40, 40, 40, 255), anchor="mm")
        u = ease((t - a_70) / .6)
        if u > 0:
            y = base - int(70000 / 120000 * 620)
            d.line([(x0, y), (x0 + (920 - 80) * u, y)], fill=(214, 40, 32, 255), width=6)
            if u > .9: chip(d, "наш герой: 70 000", 380, y - 60, (t - a_70 - .5) / .3, 38, "red", "c")
        d.line([(x0, base), (1020, base)], fill=(30, 30, 30, 255), width=4)
        if t > a_med: d.text((580, 1000), "источники: Росстат; банковская статистика", font=font(FONT, 24, 500), fill=(240, 240, 240, 200), anchor="mm")
    return overlay(out, ov)


def P(kind):
    k = "P_" + kind
    if k not in L: L[k] = pf.Person(kind)
    return L[k]


SCENES = {"yard": s_yard, "park": s_park, "calc": s_calc, "three": s_three, "bait": s_bait, "ch1": s_ch1}


def frame(ep, i):
    t = i / F.FPS
    t0, name, kw = ep.shot(t)
    out = SCENES[name](ep, t, t - t0, i)
    if t - t0 < .2 and t0 > 0:
        k = int(90 * (1 - (t - t0) / .2)) | 1; out = cv2.blur(out, (k, 1))
    out = np.array(out)
    if getattr(ep.m, "PROGRESS", None): out = F.progress(out, ep, t)
    return out


F.frame = frame

if __name__ == "__main__":
    cmd, ep = sys.argv[1], sys.argv[2].rstrip("/")
    if cmd == "render": F.render(ep, sys.argv[3])
    elif cmd == "still":
        e = F.Ep(ep); cv2.imwrite(sys.argv[4], cv2.cvtColor(frame(e, int(float(sys.argv[3]) * F.FPS)), cv2.COLOR_RGB2BGR)); print(sys.argv[4])
