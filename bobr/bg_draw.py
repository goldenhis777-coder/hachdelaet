"""Бобр с Уолл-стрит: фоны локаций кодом, 1920x1080, в стиле бобра (плоский цвет, тёмный контур, мягкие формы).
Локации: forest (лес), dam (река с плотиной), hut (хатка-бухгалтерия), bank (лесной банк в дупле), kraft (крафт-бумага).
Бобр стоит слева (x≈400), правые 2/3 кадра свободны под контент.
    python3 bobr/bg_draw.py all <папка>            — чистые фоны bg_<имя>.png
    python3 bobr/bg_draw.py all <папка> --bobr     — плюс превью с бобром preview_<имя>.jpg
    python3 bobr/bg_draw.py hut <папка> --bobr     — одна локация"""
import math, os, sys, random
from contextlib import contextmanager
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
FD = os.path.join(HERE, "..", "assets", "fonts")
W, H, S = 1920, 1080, 2
INK = (28, 22, 20); LW = 5
C = dict(sky0=(166, 212, 230), sky1=(238, 242, 224), sun=(255, 238, 176),
         hill_far=(176, 206, 160), hill_mid=(138, 182, 116), silh=(112, 156, 116),
         pine=(54, 112, 68), pine_d=(38, 84, 52), pine_l=(84, 146, 88), pine_far=(96, 148, 104), pine_far_d=(78, 128, 90),
         leaf=(92, 156, 76), leaf_d=(66, 124, 58), leaf_l=(132, 190, 100),
         grass=(130, 180, 86), grass_d=(100, 150, 66), grass_l=(160, 204, 110),
         path=(216, 184, 134), path_d=(190, 154, 106),
         bark=(122, 80, 48), bark_d=(90, 58, 34), bark_l=(152, 104, 64),
         wood=(178, 122, 74), wood_d=(138, 90, 52), wood_l=(206, 152, 100), wood_end=(224, 182, 130), wood_ring=(184, 136, 90),
         floor=(194, 142, 92), floor_d=(158, 110, 66),
         water=(98, 168, 206), water_d=(68, 132, 180), water_l=(164, 210, 232), foam=(246, 250, 252),
         mud=(112, 78, 52), stone=(150, 150, 146), stone_d=(118, 118, 116),
         board=(46, 76, 62), board_d=(36, 62, 50), chalk=(238, 238, 228),
         kraft=(204, 166, 114), kraft_d=(176, 138, 90), kraft_l=(226, 194, 146),
         red=(216, 44, 40), redd=(160, 28, 26), cream=(250, 244, 228), white=(255, 255, 255),
         gold=(236, 188, 66), gold_d=(196, 144, 42), hollow=(58, 36, 24), hollow_d=(40, 24, 16), glow=(255, 214, 120))


def chaikin(pts, n=2, closed=True):
    p = [tuple(map(float, q)) for q in pts]
    for _ in range(n):
        q = []; m = len(p)
        for i in range(m if closed else m - 1):
            a, b = p[i], p[(i + 1) % m]
            q += [(a[0] * .75 + b[0] * .25, a[1] * .75 + b[1] * .25), (a[0] * .25 + b[0] * .75, a[1] * .25 + b[1] * .75)]
        p = q if closed else [p[0]] + q + [p[-1]]
    return p


def rot(pts, ang, cx, cy):
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def mix(a, b, t): return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def font(sz, w=900):
    f = ImageFont.truetype(os.path.join(FD, "Nunito.ttf"), int(sz))
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f


class Cv:
    def __init__(s, bg=(255, 255, 255)):
        s.im = Image.new("RGB", (W * S, H * S), bg); s.d = ImageDraw.Draw(s.im)

    def P(s, pts): return [(x * S, y * S) for x, y in pts]

    def poly(s, pts, col, ink=True, w=LW):
        q = s.P(pts); s.d.polygon(q, fill=col)
        if ink and w: s.d.line(q + [q[0], q[1]], fill=INK, width=max(1, round(w * S)), joint="curve")

    def outline(s, pts, w=LW, col=INK):
        q = s.P(pts); s.d.line(q + [q[0], q[1]], fill=col, width=max(1, round(w * S)), joint="curve")

    def line(s, pts, col=INK, w=LW): s.d.line(s.P(pts), fill=col, width=max(1, round(w * S)), joint="curve")

    def ell(s, cx, cy, rx, ry, col, ink=True, w=LW):
        if col is None:   # только контур (кольца на спиле, обводка)
            s.d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], outline=INK, width=max(1, round(w * S))); return
        if ink and w: s.d.ellipse([(cx - rx - w / 2) * S, (cy - ry - w / 2) * S, (cx + rx + w / 2) * S, (cy + ry + w / 2) * S], fill=INK)
        if col is not None: s.d.ellipse([(cx - rx + (w / 2 if ink else 0)) * S, (cy - ry + (w / 2 if ink else 0)) * S,
                                         (cx + rx - (w / 2 if ink else 0)) * S, (cy + ry - (w / 2 if ink else 0)) * S], fill=col)

    def rect(s, x0, y0, x1, y1, col, ink=True, w=LW, r=0):
        if ink and w: s.d.rounded_rectangle([(x0 - w / 2) * S, (y0 - w / 2) * S, (x1 + w / 2) * S, (y1 + w / 2) * S], (r + w / 2) * S, fill=INK)
        k = w / 2 if ink else 0
        s.d.rounded_rectangle([(x0 + k) * S, (y0 + k) * S, (x1 - k) * S, (y1 - k) * S], max(0, r - k) * S, fill=col)

    def vgrad(s, y0, y1, c0, c1, x0=0, x1=W):
        a, b = int(y0 * S), int(y1 * S)
        for y in range(a, b): s.d.line([(x0 * S, y), (x1 * S, y)], fill=mix(c0, c1, (y - a) / max(1, b - a - 1)))

    def blobs(s, circles, col, ink=True, w=LW):
        """несколько кругов — одна фигура с общим контуром (кусты, кроны, облака, пена)"""
        if ink:
            for cx, cy, r in circles: s.d.ellipse([(cx - r - w) * S, (cy - r - w) * S, (cx + r + w) * S, (cy + r + w) * S], fill=INK)
        for cx, cy, r in circles: s.d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], fill=col)

    @contextmanager
    def clip(s, pts):
        """всё, что нарисовано внутри блока, остаётся только внутри фигуры pts"""
        m = Image.new("L", s.im.size, 0); ImageDraw.Draw(m).polygon(s.P(pts), fill=255)
        base = s.im; s.im = base.copy(); s.d = ImageDraw.Draw(s.im)
        yield
        s.im = Image.composite(s.im, base, m); s.d = ImageDraw.Draw(s.im)

    @contextmanager
    def layer(s, blur=0, tint=(0, 0, 0)):
        """полупрозрачный слой RGBA (пятна мела, блики, тени); tint — цвет прозрачного фона, чтобы размытие не давало тёмной каймы"""
        base = s.im; lay = Image.new("RGBA", base.size, tuple(tint) + (0,)); s.d = ImageDraw.Draw(lay)
        yield
        if blur: lay = lay.filter(ImageFilter.GaussianBlur(blur * S))
        s.im = Image.alpha_composite(base.convert("RGBA"), lay).convert("RGB"); s.d = ImageDraw.Draw(s.im)

    def text(s, x, y, t, sz, col=INK, w=900):
        s.d.text((x * S, y * S), t, font=font(sz * S, w), fill=col, anchor="mm")

    def done(s): return s.im.resize((W, H), Image.LANCZOS)


# ---------------- общие элементы ----------------

def wave(x0, x1, y, amp, step, rng, phase=0.):
    pts = []; x = x0
    while x <= x1 + step:
        pts.append((x, y + amp * math.sin(x / 260 + phase) + rng.uniform(-amp * .35, amp * .35))); x += step
    return pts


def cloud(v, x, y, k=1.):
    v.blobs([(x, y, 46 * k), (x + 52 * k, y - 22 * k, 56 * k), (x + 114 * k, y - 4 * k, 44 * k), (x + 160 * k, y + 8 * k, 32 * k),
             (x - 46 * k, y + 10 * k, 30 * k)], C["white"], True, 4)


def sky(v, rng, horizon, sun=(1560, 150)):
    v.vgrad(0, horizon + 60, C["sky0"], C["sky1"])
    if sun:
        with v.layer(blur=30, tint=(255, 246, 210)): v.d.ellipse([(sun[0] - 130) * S, (sun[1] - 130) * S, (sun[0] + 130) * S, (sun[1] + 130) * S], fill=(255, 246, 210, 150))
        v.ell(sun[0], sun[1], 62, 62, C["sun"], True, 4)
    cloud(v, 980, 140, 1.0); cloud(v, 300, 90, .8); cloud(v, 1320, 300, .62)


def hills(v, rng, y_far, y_mid):
    far = wave(-60, W + 60, y_far, 26, 70, rng, 1.3); v.poly(far + [(W + 60, H), (-60, H)], C["hill_far"], False)
    mid = wave(-60, W + 60, y_mid, 20, 60, rng, 4.1); v.poly(mid + [(W + 60, H), (-60, H)], C["hill_mid"], True, 3)


def pine(v, x, yb, h, col=None, dark=None, ink=True, w=LW, trunk=True):
    col = col or C["pine"]; dark = dark or C["pine_d"]
    if trunk: v.rect(x - h * .05, yb - h * .2, x + h * .05, yb, C["bark"], ink, w * .8)
    for i in range(3):
        t0 = yb - h * .14 - i * h * .25; top = t0 - h * .44 + i * h * .05; hw = h * (.33 - i * .075)
        n = 6; bot = [(x + hw - 2 * hw * k / n, t0 + (h * .03 if k % 2 else 0)) for k in range(1, n)]
        pts = chaikin([(x, top), (x + hw, t0)] + bot + [(x - hw, t0)], 1)
        v.poly(pts, col, False)
        v.poly(chaikin([(x, top), (x + hw, t0), (x + hw * .12, t0 + h * .02)], 1), dark, False)
        if ink: v.outline(pts, w)


def pine_row(v, rng, y, n, h0, h1, col, dark, ink, w, x0=-40, x1=W + 40):
    xs = sorted(rng.uniform(x0, x1) for _ in range(n))
    for x in xs: pine(v, x, y + rng.uniform(-8, 8), rng.uniform(h0, h1), col, dark, ink, w)


def leafy_tree(v, rng, x, yb, h, trunk_w=34):
    tr = chaikin([(x - trunk_w, yb), (x - trunk_w * .6, yb - h * .5), (x - trunk_w * .5, yb - h * .62), (x + trunk_w * .5, yb - h * .62),
                  (x + trunk_w * .6, yb - h * .5), (x + trunk_w, yb)], 1)
    v.poly(tr, C["bark"]); cy = yb - h * .7; r = h * .2
    circ = [(x + dx * r, cy + dy * r, r * rr) for dx, dy, rr in ((0, -.6, 1.05), (-.95, 0, .9), (.95, .05, .9), (-.45, .55, .85), (.5, .55, .85), (0, .2, 1))]
    v.blobs(circ, C["leaf"], True, LW)
    for dx, dy, rr in ((-.3, -.75, .42), (-1.0, -.2, .3), (.55, -.35, .32)): v.ell(x + dx * r, cy + dy * r, rr * r, rr * r * .8, C["leaf_l"], False)


def bush(v, x, y, k=1., col=None, hi=None):
    col = col or C["leaf"]; hi = hi or C["leaf_l"]
    v.blobs([(x, y, 54 * k), (x - 58 * k, y + 16 * k, 42 * k), (x + 60 * k, y + 14 * k, 44 * k), (x - 20 * k, y + 30 * k, 40 * k), (x + 26 * k, y + 30 * k, 40 * k)], col)
    v.ell(x - 14 * k, y - 22 * k, 20 * k, 14 * k, hi, False); v.ell(x - 70 * k, y + 2 * k, 12 * k, 9 * k, hi, False)


def mushroom(v, x, y, k=1.):
    v.rect(x - 9 * k, y - 34 * k, x + 9 * k, y, C["cream"], True, 4, 6 * k)
    cap = chaikin([(x - 34 * k, y - 28 * k), (x - 26 * k, y - 52 * k), (x, y - 62 * k), (x + 26 * k, y - 52 * k), (x + 34 * k, y - 28 * k)], 2, True)
    v.poly(cap, C["red"], True, 4)
    for dx, dy, r in ((-14, -44, 5), (8, -50, 6), (20, -36, 4), (-4, -34, 3.5)): v.ell(x + dx * k, y + dy * k, r * k, r * k, C["white"], False)


def tufts(v, rng, n, x0, x1, y0, y1, col=None, avoid=None):
    col = col or C["grass_d"]
    for _ in range(n):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if avoid and avoid[0] < x < avoid[1]: continue
        k = .6 + (y - y0) / max(1, y1 - y0) * .8
        for tx, ty in ((-16, -20), (-2, -30), (13, -24)):
            bx = x + tx * .3 * k; v.poly([(bx - 3.5 * k, y), (x + tx * k, y + ty * k), (bx + 3.5 * k, y)], col, False)


def stump(v, x, y, k=1.):
    body = chaikin([(x - 70 * k, y), (x - 62 * k, y - 70 * k), (x + 62 * k, y - 70 * k), (x + 70 * k, y), (x + 92 * k, y + 14 * k), (x - 96 * k, y + 14 * k)], 1)
    v.poly(body, C["bark"])
    for dx in (-36, -6, 26): v.line([(x + dx * k, y - 60 * k), (x + dx * k - 4, y + 4)], C["bark_d"], 3)
    v.ell(x, y - 70 * k, 64 * k, 22 * k, C["wood_end"], True, 4)
    for r in (.7, .42, .16): v.ell(x, y - 70 * k, 64 * k * r, 22 * k * r, None, True, 2.5)


def ground(v, rng, y, col=None):
    top = wave(-60, W + 60, y, 10, 60, rng, .6); v.poly(top + [(W + 60, H + 10), (-60, H + 10)], col or C["grass"], True, 4)
    return top


def bark_lines(v, rng, x0, x1, y0, y1, n=14):
    for _ in range(n):
        x = rng.uniform(x0, x1); ya = rng.uniform(y0, y1 - 120); yb = ya + rng.uniform(90, 260)
        pts = [(x + 6 * math.sin(t * 2.4 + x), ya + (yb - ya) * t) for t in np.linspace(0, 1, 8)]
        v.line(pts, C["bark_d"], 3.5)
    for _ in range(n // 2):
        x = rng.uniform(x0, x1); ya = rng.uniform(y0, y1 - 80)
        v.line([(x, ya), (x + 3, ya + rng.uniform(40, 110))], C["bark_l"], 4)


def wood_board(v, x0, y0, x1, y1, text=None, size=50, col=None):
    """доска с гвоздиками, как у заголовков канала"""
    v.rect(x0, y0, x1, y1, col or C["wood_end"], True, LW, 10)
    for yy in np.linspace(y0 + 16, y1 - 16, 3): v.line([(x0 + 18, yy), (x0 + (x1 - x0) * .4, yy + 3), (x1 - 22, yy - 2)], C["wood_ring"], 2.5)
    for nx, ny in ((x0 + 20, y0 + 18), (x1 - 20, y0 + 18), (x0 + 20, y1 - 18), (x1 - 20, y1 - 18)):
        v.ell(nx, ny, 7, 7, (120, 120, 118), True, 3); v.ell(nx - 2, ny - 2, 2.5, 2.5, (210, 210, 206), False)
    if text: v.text((x0 + x1) / 2, (y0 + y1) / 2 + 2, text, size)


# ---------------- локации ----------------

def forest():
    v = Cv(); rng = random.Random(11)
    sky(v, rng, 600); hills(v, rng, 470, 560)
    pine_row(v, rng, 640, 26, 150, 230, C["pine_far"], C["pine_far_d"], True, 3)
    pine_row(v, rng, 720, 14, 230, 330, C["pine"], C["pine_d"], True, LW, 500, W + 40)
    leafy_tree(v, rng, 760, 730, 380); leafy_tree(v, rng, 120, 720, 420)
    gt = ground(v, rng, 716)
    left = chaikin([(1100, H + 40), (1130, 960), (1190, 860), (1232, 790), (1250, 736)], 2, False)
    right = chaikin([(1292, 736), (1320, 790), (1420, 870), (1560, 960), (1700, H + 40)], 2, False)
    v.poly(left + right, C["path"], True, 4)
    for (a, b) in (((1262, 800), (1290, 803)), ((1250, 900), (1300, 906)), ((1360, 1000), (1430, 1008)), ((1200, 1040), (1250, 1046))): v.line([a, b], C["path_d"], 4)
    tufts(v, rng, 60, 0, W, 760, H - 10, avoid=(1120, 1560))
    bush(v, 1270, 742, .62); bush(v, 1820, 760, 1.1); bush(v, 640, 760, .9); bush(v, 960, 790, .7)
    stump(v, 1000, 900, 1.0)
    mushroom(v, 1760, 930, 1.2); mushroom(v, 1820, 950, .8); mushroom(v, 880, 960, .9)
    # большой ствол у правого края — рамка кадра
    tr = chaikin([(1830, -20), (1960, -20), (1960, H + 20), (1800, H + 20), (1820, 980), (1836, 600)], 1)
    v.poly(tr, C["bark"]);
    with v.clip(tr): bark_lines(v, rng, 1830, 1960, 0, H, 10)
    v.outline(tr)
    return v.done()


def dam():
    v = Cv(); rng = random.Random(23)
    sky(v, rng, 560, sun=(1640, 130)); hills(v, rng, 430, 500)
    pine_row(v, rng, 590, 34, 120, 190, C["pine_far"], C["pine_far_d"], True, 3)
    v.poly(wave(-60, W + 60, 588, 4, 80, rng) + [(W + 60, 640), (-60, 640)], C["grass"], True, 4)
    # пруд за плотиной
    v.vgrad(616, 760, C["water_l"], C["water"]); v.line([(-10, 616), (W + 10, 616)], INK, 4)
    for x, y, l in ((900, 650, 120), (1300, 670, 160), (1650, 640, 110), (1100, 700, 90), (1500, 710, 140)): v.line([(x, y), (x + l, y)], C["white"], 3)
    for x, y in ((1220, 660), (1560, 690), (1780, 668)):
        v.ell(x, y, 36, 11, C["leaf"], True, 3); v.line([(x, y), (x + 30, y - 6)], INK, 3)
    # вода перед плотиной (течёт к зрителю)
    low = [(-20, 780), (W + 20, 780), (W + 20, H + 20), (-20, H + 20)]
    v.poly(low, C["water"], False)
    with v.clip(low):
        v.vgrad(780, H, C["water"], C["water_d"])
        for i in range(14):
            x = rng.uniform(820, W); y = rng.uniform(830, H - 20); l = rng.uniform(80, 200)
            v.line([(x, y), (x - l * .5, y + l * .12), (x - l, y + l * .3)], C["water_l"], 4)
        v.blobs([(x, 792 + rng.uniform(-6, 8), rng.uniform(16, 30)) for x in range(640, W + 40, 34)], C["foam"], False)
    # плотина: брёвна, палки, ил
    v.poly(chaikin([(590, 800), (600, 700), (760, 668), (1100, 660), (1500, 652), (W + 30, 650), (W + 30, 800)], 1), C["mud"], True, 4)
    sticks = [(rng.uniform(640, W), rng.uniform(640, 700), rng.uniform(-35, 35), rng.uniform(90, 170)) for _ in range(16)]
    for x, y, a, l in sticks[:8]:
        v.poly(rot([(x - l / 2, y - 7), (x + l / 2, y - 7), (x + l / 2, y + 7), (x - l / 2, y + 7)], a, x, y), C["bark"], True, 3.5)
    rows = ((688, 600, 26), (722, 590, 30), (758, 575, 32))
    for ry, xs, hh in rows:
        x = xs + rng.uniform(-10, 10)
        while x < W + 40:
            l = rng.uniform(170, 300); col = mix(C["wood"], C["wood_d"], rng.uniform(0, .5))
            v.rect(x, ry - hh, x + l, ry + hh, col, True, 4, hh)
            v.line([(x + 30, ry + hh * .45), (x + l - 30, ry + hh * .45)], C["wood_d"], 3)
            v.ell(x + hh * .8, ry, hh * .8, hh * .95, C["wood_end"], True, 4); v.ell(x + hh * .8, ry, hh * .35, hh * .42, None, True, 2.5)
            x += l + rng.uniform(-30, 10)
    for x, y, a, l in sticks[8:]:
        v.poly(rot([(x - l / 2, y - 6), (x + l / 2, y - 6), (x + l / 2, y + 6), (x - l / 2, y + 6)], a, x, y), C["bark_l"], True, 3.5)
    # левый берег, где стоит бобр
    edge = [(-40, 690), (300, 680), (540, 690), (610, 750), (680, 850), (770, 950), (840, H + 30)]
    v.poly(chaikin([(x + 50 * (y > 700), y + 14) for x, y in edge], 2, False) + [(-40, H + 30)], C["mud"])
    v.poly(chaikin(edge, 2, False) + [(-40, H + 30)], C["grass"], True, 4)
    for x, y, r in ((700, 905, 26), (780, 990, 30), (650, 830, 18), (860, 1060, 24)):
        v.ell(x, y, r * 1.3, r, C["stone"], True, 4); v.ell(x - r * .4, y - r * .4, r * .4, r * .25, (186, 186, 182), False)
    for x, y, h in ((600, 830, 170), (632, 866, 214), (664, 900, 180)):   # камыш у воды
        for tx, ty in ((-30, -h * .7), (26, -h * .6)): v.poly([(x - 5, y), (x + tx, y + ty), (x + 5, y)], C["leaf"], True, 3)
        v.line([(x, y), (x + 6, y - h)], C["leaf_d"], 5); v.rect(x - 4, y - h - 6, x + 16, y - h + 54, (122, 70, 40), True, 3, 10)
    tufts(v, rng, 40, 0, 600, 730, H - 10)
    for dx, dy in ((560, 740), (520, 752), (470, 744)): v.ell(dx, dy, 9, 5, C["wood_end"], True, 2.5)   # щепки
    return v.done()


def log_wall(v, rng, y_end, lh=92):
    """стена хатки из брёвен до y_end"""
    y = -30
    while y < y_end:
        col = mix(C["wood"], C["wood_l"], rng.uniform(0, .35))
        v.rect(-40, y, W + 40, y + lh, col, True, 4, lh / 2)
        v.rect(-30, y + lh - 26, W + 30, y + lh - 6, mix(col, C["wood_d"], .55), False, 0, 10)
        v.rect(-30, y + 12, W + 30, y + 22, mix(col, C["wood_l"], .6), False, 0, 5)
        for _ in range(5):
            gx = rng.uniform(0, W - 300); gy = y + rng.uniform(30, lh - 34)
            v.line([(gx, gy), (gx + 120, gy + 3), (gx + 260, gy - 2)], mix(col, C["wood_d"], .7), 2.5)
        if rng.random() < .6:
            kx = rng.uniform(40, W - 40); v.ell(kx, y + lh * rng.uniform(.35, .6), 10, 6, mix(col, C["wood_d"], .7), True, 2.5)
        y += lh - 8


def board_close():
    """крупный план меловой доски в хатке — под письмо лапой бобра; поле для мела x 130..1790, y 100..900"""
    v = Cv(C["wood"]); rng = random.Random(9)
    log_wall(v, rng, H + 40)
    v.rect(84, 54, 1864, 974, (60, 36, 20), False, 0, 18)
    v.rect(64, 34, 1856, 960, C["wood_d"], True, LW + 1, 18)
    v.rect(110, 80, 1810, 914, C["board"], True, 4, 4)
    with v.layer(blur=10, tint=C["chalk"]):
        for _ in range(16):
            x = rng.uniform(180, 1500); y = rng.uniform(140, 860); l = rng.uniform(200, 520)
            v.d.line([(x * S, y * S), ((x + l) * S, (y + rng.uniform(-24, 24)) * S)], fill=C["chalk"] + (16,), width=int(40 * S))
    v.rect(150, 954, 1770, 996, C["wood"], True, LW, 8)
    v.rect(1420, 934, 1490, 960, C["chalk"], True, 3, 8); v.rect(1520, 938, 1566, 960, (232, 120, 110), True, 3, 8)
    v.rect(1610, 906, 1770, 960, (130, 130, 128), True, 4, 8); v.rect(1610, 906, 1770, 932, C["wood_l"], True, 4, 8)
    return v.done()


def log_close():
    """крупный план бревна для зарубок; торец слева, поле для зарубок и суммы x 560..1700, y 420..660"""
    v = Cv(C["wood"]); rng = random.Random(13)
    log_wall(v, rng, H + 40)
    with v.layer(): v.d.rectangle([0, 0, W * S, H * S], fill=(30, 18, 10, 120))
    v.rect(250, 380 + 22, W + 120, 720 + 22, (40, 24, 14), False, 0, 170)
    v.rect(250, 360, W + 120, 720, C["wood"], True, LW + 1, 170)
    v.rect(260, 640, W + 110, 704, mix(C["wood"], C["wood_d"], .6), False, 0, 30)
    v.rect(300, 386, W + 100, 404, C["wood_l"], False, 0, 9)
    for _ in range(14):
        gx = rng.uniform(420, W - 200); gy = rng.uniform(420, 690)
        v.line([(gx, gy), (gx + 160, gy + 3), (gx + 360, gy - 2)], C["wood_d"], 3)
    v.ell(250, 540, 120, 182, C["wood_end"], True, LW + 1)
    for k in (.78, .56, .36, .16): v.ell(250, 540, 120 * k, 182 * k, None, True, 3)
    v.line([(250, 540), (310, 420)], C["wood_ring"], 3)
    return v.done()


def room():
    """комната Кости (мир людей): стена, окно, полка, растение, пол; герой стоит слева-по центру (x≈560)"""
    v = Cv((176, 196, 206)); rng = random.Random(21)
    v.vgrad(0, 820, (184, 204, 214), (164, 186, 198))
    for x in range(-40, W, 160): v.line([(x, 0), (x, 820)], (172, 192, 204), 3)
    v.rect(70, 110, 470, 560, C["white"], True, LW, 8); v.vgrad(130, 500, (150, 200, 232), (214, 234, 244), 130, 410)
    for bx, bw, bh in ((150, 60, 170), (220, 46, 230), (276, 70, 140), (350, 50, 200)):
        v.rect(bx, 500 - bh, bx + bw, 500, (126, 146, 170), True, 3, 2)
        for wy in range(int(500 - bh + 16), 490, 28):
            for wx in range(bx + 10, bx + bw - 10, 18): v.rect(wx, wy, wx + 8, wy + 10, (240, 226, 160), False, 0, 2)
    v.line([(270, 120), (270, 550)], C["white"], 12); v.line([(270, 120), (270, 550)], INK, 4)
    v.line([(80, 335), (460, 335)], C["white"], 12); v.line([(80, 335), (460, 335)], INK, 4)
    v.rect(50, 552, 490, 578, C["white"], True, 4, 4)
    v.rect(-20, 812, W + 20, 836, (236, 236, 230), True, 4)
    v.poly([(-20, 830), (W + 20, 830), (W + 20, H + 20), (-20, H + 20)], (198, 160, 116), True, 4)
    vx, vy = 960, 420
    for xb in range(-1400, W + 1500, 190):
        xt = vx + (xb - vx) * (830 - vy) / (H - vy); v.line([(xt, 830), (xb, H)], (172, 134, 92), 3)
    v.ell(560, 1010, 420, 60, (156, 76, 64), True, 4); v.ell(560, 1010, 360, 44, None, True, 2.5)
    v.rect(1760, 520, 1900, 680, (214, 104, 70), True, LW, 10)
    v.blobs([(1830, 470, 70), (1780, 500, 50), (1880, 500, 50), (1830, 420, 46)], C["leaf"])
    v.rect(1500, 300, 1880, 318, C["wood_d"], True, 4, 4)
    for bx, bw, bh, col in ((1530, 30, 80, C["red"]), (1562, 26, 70, C["pine"]), (1590, 34, 90, C["kraft"])):
        v.rect(bx, 300 - bh, bx + bw, 300, col, True, 3.5, 3)
    v.rect(1700, 230, 1840, 300, (52, 52, 58), True, 4, 10); v.rect(1712, 242, 1828, 288, (90, 90, 98), False, 0, 6)
    return v.done()


def hut():
    v = Cv(C["wood"]); rng = random.Random(5)
    log_wall(v, rng, 800)
    with v.layer(blur=18, tint=(40, 24, 14)): v.d.rectangle([0, 760 * S, W * S, 830 * S], fill=(40, 24, 14, 120))
    # пол в перспективе
    v.poly([(-10, 800), (W + 10, 800), (W + 10, H + 10), (-10, H + 10)], C["floor"], True, 6)
    vx, vy = 960, 360
    for xb in range(-1400, W + 1500, 170):
        xt = vx + (xb - vx) * (800 - vy) / (H - vy); v.line([(xt, 800), (xb, H)], C["floor_d"], 3.5)
    for x, y in ((300, 900), (1240, 860), (1600, 990), (700, 1030)): v.line([(x, y), (x + 70, y)], C["floor_d"], 3)
    v.rect(-10, 790, W + 10, 812, C["wood_d"], True, 4)
    # доска мелом
    bx0, by0, bx1, by1 = 820, 110, 1810, 650
    v.rect(bx0 + 14, by0 + 18, bx1 + 14, by1 + 18, (60, 36, 20), False, 0, 14)
    v.rect(bx0, by0, bx1, by1, C["wood_d"], True, LW, 14)
    v.rect(bx0 + 30, by0 + 30, bx1 - 30, by1 - 30, C["board"], True, 4, 4)
    with v.layer(blur=6, tint=C["chalk"]):
        for _ in range(9):
            x = rng.uniform(bx0 + 80, bx1 - 240); y = rng.uniform(by0 + 70, by1 - 90); l = rng.uniform(120, 300)
            v.d.line([(x * S, y * S), ((x + l) * S, (y + rng.uniform(-14, 14)) * S)], fill=C["chalk"] + (22,), width=int(26 * S))
    v.rect(bx0 + 60, by1 - 4, bx1 - 60, by1 + 24, C["wood"], True, 4, 6)
    v.rect(1460, by1 - 12, 1500, by1 + 2, C["chalk"], True, 3, 5); v.rect(1520, by1 - 10, 1548, by1 + 2, (232, 120, 110), True, 3, 5)
    v.rect(1600, by1 - 30, 1700, by1 + 2, (130, 130, 128), True, 4, 6); v.rect(1600, by1 - 30, 1700, by1 - 14, C["wood_l"], True, 4, 6)
    # полка с книгами, банкой монет и счётами
    v.rect(60, 132, 640, 150, C["wood_d"], True, 4, 4)
    for bx in (110, 560): v.poly([(bx, 150), (bx + 26, 150), (bx + 4, 190)], C["wood_d"], True, 4)
    x = 80
    for wdt, hh, col in ((34, 92, C["red"]), (28, 80, C["pine"]), (38, 98, C["kraft"]), (30, 86, C["redd"]), (26, 74, (70, 96, 150))):
        v.rect(x, 132 - hh, x + wdt, 132, col, True, 4, 3); v.line([(x + 6, 132 - hh + 16), (x + wdt - 6, 132 - hh + 16)], C["cream"], 3); x += wdt + 2
    v.poly([(268, 132), (260, 52), (304, 46), (300, 132)], (150, 40, 34), True, 4)
    v.rect(330, 50, 410, 132, (206, 230, 236), True, 4, 14); v.rect(326, 38, 414, 56, C["wood"], True, 4, 5)
    for cx, cy in ((352, 120), (380, 118), (366, 104), (392, 102), (350, 92), (374, 86)): v.ell(cx, cy, 15, 7, C["gold"], True, 2.5)
    v.rect(440, 48, 610, 132, C["wood"], True, 4, 6); v.rect(454, 60, 596, 120, (232, 214, 180), True, 3, 2)
    for i, ry in enumerate((74, 90, 106)):
        v.line([(454, ry), (596, ry)], INK, 2.5)
        for j in range(5): v.ell(470 + j * 15 + (i % 2) * 40, ry, 7, 6, C["red"] if j < 3 else C["kraft_d"], True, 2.5)
    # календарь на гвоздике
    v.ell(742, 160, 6, 6, (120, 120, 118), True, 3); v.line([(742, 160), (700, 196)], INK, 2.5); v.line([(742, 160), (784, 196)], INK, 2.5)
    v.rect(690, 190, 794, 330, C["cream"], True, 4, 4); v.rect(690, 190, 794, 222, C["red"], True, 4, 4)
    for i in range(1, 5): v.line([(700, 222 + i * 21), (784, 222 + i * 21)], (200, 190, 170), 2)
    for j in range(1, 4): v.line([(690 + j * 26, 230), (690 + j * 26, 320)], (200, 190, 170), 2)
    v.ell(756, 274, 14, 11, None, True, 3); v.d.ellipse([742 * S, 263 * S, 770 * S, 285 * S], outline=C["red"], width=3 * S)
    return v.done()


def bank():
    v = Cv(); rng = random.Random(41)
    sky(v, rng, 600, sun=None); hills(v, rng, 480, 570)
    pine_row(v, rng, 650, 24, 150, 230, C["pine_far"], C["pine_far_d"], True, 3)
    ground(v, rng, 730)
    # дерево-банк
    tx0, tx1 = 1000, 1700
    trunk = chaikin([(tx0 + 40, -40), (tx1 - 40, -40), (tx1 - 20, 400), (tx1 + 10, 760), (tx1 + 120, 880), (tx1 + 40, 900), (tx1 - 60, 870),
                     (1480, 900), (1350, 880), (1220, 905), (1080, 880), (tx0 - 80, 900), (tx0 - 140, 880), (tx0 - 20, 780), (tx0 + 10, 400)], 2)
    v.poly(trunk, C["bark"], False)
    with v.clip(trunk):
        v.poly([(tx1 - 170, -40), (tx1 + 200, -40), (tx1 + 200, 1000), (tx1 - 140, 1000)], C["bark_d"], False)
        bark_lines(v, rng, tx0, tx1, -20, 880, 26)
    v.outline(trunk)
    # крона сверху
    v.blobs([(x, rng.uniform(-30, 60), rng.uniform(90, 140)) for x in range(900, W + 120, 110)], C["leaf"])
    for x in range(940, W, 180): v.ell(x, rng.uniform(10, 50), 40, 26, C["leaf_l"], False)
    # ветка с фонарём
    v.line([(tx0 + 20, 250), (930, 200), (860, 210)], INK, 30); v.line([(tx0 + 20, 250), (930, 200), (860, 210)], C["bark"], 20)
    v.blobs([(860, 190, 50), (820, 216, 38), (900, 170, 36)], C["leaf"])
    v.line([(920, 206), (920, 290)], INK, 3)
    with v.layer(blur=22, tint=C["glow"]): v.d.ellipse([(920 - 90) * S, (330 - 90) * S, (920 + 90) * S, (330 + 90) * S], fill=C["glow"] + (120,))
    v.rect(896, 290, 944, 302, C["bark_d"], True, 3, 4); v.rect(900, 302, 940, 360, C["glow"], True, 4, 8)
    v.line([(920, 302), (920, 360)], INK, 3); v.rect(892, 358, 948, 370, C["bark_d"], True, 3, 4)
    # дупло-окошко
    hx0, hx1, hy0, hy1 = 1160, 1560, 340, 628
    def archpts(x0, x1, y0, y1):
        r = (x1 - x0) / 2; cx = (x0 + x1) / 2; ry = r * .62
        return [(cx - r * math.cos(math.radians(a)), y0 + ry - ry * math.sin(math.radians(a))) for a in np.linspace(0, 180, 28)] + [(x1, y1), (x0, y1)]
    v.poly(chaikin(archpts(hx0 - 26, hx1 + 26, hy0 - 26, hy1 + 10), 1), C["bark_l"])
    inner = archpts(hx0, hx1, hy0, hy1)
    v.poly(inner, C["hollow"])
    with v.clip(inner):
        with v.layer(blur=28, tint=C["glow"]): v.d.ellipse([(1360 - 200) * S, (420 - 120) * S, (1360 + 200) * S, (420 + 120) * S], fill=C["glow"] + (70,))
        v.rect(hx0 - 10, 470, hx1 + 10, 486, C["wood_d"], True, 3, 3)
        for i, (cx, n) in enumerate(((1230, 4), (1290, 6), (1350, 3))):
            for k in range(n): v.ell(cx, 462 - k * 9, 22, 7, C["gold"], True, 2.5)
        v.poly([(1420, 470), (1408, 420), (1440, 400), (1478, 410), (1490, 470)], (150, 110, 70), True, 3)
        v.line([(1430, 412), (1470, 412)], INK, 3)
        v.rect(hx0 - 10, 486, hx1 + 10, 600, C["hollow_d"], False)
    v.outline(inner, LW)
    v.rect(hx0 - 50, 600, hx1 + 50, 640, C["wood"], True, LW, 6)
    v.line([(hx0 - 30, 620), (hx1 + 30, 620)], C["wood_d"], 2.5)
    for nx in (hx0 - 30, hx1 + 30): v.ell(nx, 620, 6, 6, (120, 120, 118), True, 3)
    v.ell(1250, 590, 8, 4, INK, False); v.poly(chaikin([(1222, 594), (1226, 566), (1250, 554), (1274, 566), (1278, 594)], 1), C["gold"], True, 3.5)
    v.ell(1250, 550, 6, 6, C["gold_d"], True, 3)
    wood_board(v, 1140, 196, 1580, 288, "ЛЕСНОЙ БАНК", 46)
    tufts(v, rng, 30, 0, 930, 780, H - 10); tufts(v, rng, 10, 1790, W, 780, H - 10); tufts(v, rng, 22, 930, 1790, 915, H - 10)
    bush(v, 820, 800, .9); mushroom(v, 900, 900, 1.1); mushroom(v, 950, 925, .75); mushroom(v, 1820, 960, 1.0)
    return v.done()


def kraft():
    rng = np.random.default_rng(7); prng = random.Random(7)
    base = np.ones((H * S, W * S, 3), np.float32) * np.array(C["kraft"], np.float32)
    low = Image.fromarray((rng.random((H // 90, W // 90)) * 255).astype(np.uint8)).resize((W * S, H * S), Image.BICUBIC).filter(ImageFilter.GaussianBlur(40))
    base *= (0.975 + np.asarray(low, np.float32)[..., None] / 255 * .05)
    yy, xx = np.mgrid[0:H * S, 0:W * S]; r = np.sqrt(((xx / (W * S)) - .5) ** 2 + ((yy / (H * S)) - .5) ** 2)
    base *= (1 - np.clip(r - .35, 0, 1) * .55)[..., None]
    v = Cv(); v.im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)); v.d = ImageDraw.Draw(v.im)
    with v.layer():
        for _ in range(5000):
            x, y = prng.uniform(0, W), prng.uniform(0, H); a = prng.uniform(0, math.pi); l = prng.uniform(4, 16)
            col = (C["kraft_d"] if prng.random() < .6 else C["kraft_l"]) + (prng.randint(50, 110),)
            v.d.line([(x * S, y * S), ((x + l * math.cos(a)) * S, (y + l * math.sin(a)) * S)], fill=col, width=S)
    # лист крафта поверх, на скотче
    sx0, sy0, sx1, sy1 = 760, 110, 1800, 980; cx, cy = (sx0 + sx1) / 2, (sy0 + sy1) / 2
    edge = []
    for x in np.linspace(sx0, sx1, 60): edge.append((x, sy0 + prng.uniform(-3, 3)))
    for y in np.linspace(sy0, sy1, 50): edge.append((sx1 + prng.uniform(-4, 4), y))
    for x in np.linspace(sx1, sx0, 60): edge.append((x, sy1 + prng.uniform(-6, 6)))
    for y in np.linspace(sy1, sy0, 50): edge.append((sx0 + prng.uniform(-4, 4), y))
    sheet = rot(edge, -1.4, cx, cy)
    with v.layer(blur=10, tint=(60, 40, 20)): v.d.polygon([(x * S + 10 * S, y * S + 14 * S) for x, y in sheet], fill=(60, 40, 20, 90))
    v.poly(sheet, C["kraft_l"], False)
    with v.clip(sheet):
        with v.layer():
            for _ in range(2500):
                x, y = prng.uniform(sx0 - 20, sx1 + 20), prng.uniform(sy0 - 20, sy1 + 20); a = prng.uniform(0, math.pi); l = prng.uniform(4, 14)
                v.d.line([(x * S, y * S), ((x + l * math.cos(a)) * S, (y + l * math.sin(a)) * S)], fill=C["kraft"] + (prng.randint(40, 90),), width=S)
    v.outline(sheet, 2.5, C["kraft_d"])
    for tx, ty, ang in ((sx0 + 40, sy0 - 2, -38), (sx1 - 40, sy0 - 26, 34), (sx0 + 30, sy1 + 22, 32), (sx1 - 30, sy1 - 2, -36)):
        tape = rot([(tx - 90, ty - 26), (tx + 90, ty - 26), (tx + 94, ty - 8), (tx + 88, ty + 8), (tx + 92, ty + 26), (tx - 90, ty + 26), (tx - 86, ty + 10), (tx - 92, ty - 8)], ang, tx, ty)
        with v.layer(): v.d.polygon(v.P(tape), fill=(246, 238, 212, 170))
        v.outline(tape, 1.5, (190, 176, 140))
    return v.done()


SCENES = dict(forest=forest, dam=dam, hut=hut, bank=bank, kraft=kraft, board_close=board_close, log_close=log_close, room=room)


def with_bobr(bg, x=400, k=.74):
    """бобр из рига (голова с картинки владельца) слева, ногами к низу кадра"""
    import importlib.util
    spec = importlib.util.spec_from_file_location("bobr_draw", os.path.join(HERE, "bobr_draw.py")); bd = importlib.util.module_from_spec(spec); spec.loader.exec_module(bd)
    fig = bd.draw(scale=k); out = bg.convert("RGBA")
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).ellipse([x - 250, H - 34, x + 250, H + 30], fill=(30, 20, 10, 80))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    out.alpha_composite(fig, (int(x - fig.width / 2), int(H + 6 - fig.height)))
    return out.convert("RGB")


if __name__ == "__main__":
    which = sys.argv[1]; outd = sys.argv[2]; os.makedirs(outd, exist_ok=True)
    for name in (SCENES if which == "all" else [which]):
        bg = SCENES[name](); bg.save(os.path.join(outd, f"bg_{name}.png"))
        if "--bobr" in sys.argv: with_bobr(bg).save(os.path.join(outd, f"preview_{name}.jpg"), quality=92)
        print(name)
