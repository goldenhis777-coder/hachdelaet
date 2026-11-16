"""Фоны v2: больше глубины и контраста (ключевой свет, тени, дымка), слои для параллакса.
yard_far / yard_mid / yard_near, salon_bg, kitchen_bg; cars_on(dst, [(model, color, x, y, s)]).
"""
import math, os, sys
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import paint2d as p
import pfilm as pf
import cars2
from paint2d import full, lin, mask_poly, mask_ell, put, shade, ink, strokes, blur_noise, begin, end


def rect(x0, y0, x1, y1): return mask_poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], round_=False)


# ================= ДВОР: золотой час, низкое солнце слева =================
def yard_far():
    begin(301)
    put(full(np.ones((p.H, p.W))), lin((120, 150, 190), (250, 196, 140), 0, 0, 0, 640))
    put(mask_ell(920, 560, 260, 200), (255, 214, 150), .3); put(mask_ell(920, 560, 90, 90), (255, 236, 196), .6); put(mask_ell(920, 560, 44, 44), (255, 250, 230))
    rng = np.random.default_rng(3)
    x = -40
    while x < 1960:  # дальние высотки в дымке
        w = rng.integers(90, 170); h = rng.integers(220, 380)
        put(rect(x, 640 - h, x + w, 660), (150, 160, 184), .9)
        for wy in range(640 - h + 16, 640, 26):
            for wx in range(x + 10, x + w - 10, 22):
                if rng.random() < .12: put(rect(wx, wy, wx + 10, wy + 12), (250, 220, 160), .6)
        x += w + rng.integers(10, 50)
    put(rect(0, 400, 1920, 700), lin((250, 210, 170), (250, 210, 170), 0, 0, 0, 1), .0)
    return end()


def _panel_house(bx, bw, top, base, side, seed):
    rng = np.random.default_rng(seed)
    if side:  # боковая стена в тени — объём
        sd = mask_poly([(bx + bw, top), (bx + bw + side, top + 24), (bx + bw + side, base), (bx + bw, base)], round_=False); put(sd, lin((128, 118, 112), (98, 92, 90), 0, top, 0, base)); ink(sd, 1.6)
    m = rect(bx, top, bx + bw, base); put(m, lin((232, 206, 176), (196, 172, 150), bx, 0, bx + bw, 0)); ink(m, 1.8)
    put(m, lin((0, 0, 0), (0, 0, 0), 0, 0, 0, 1), 0)
    for k in range(1, bw // 64): put(rect(bx + k * 64 - 1, top, bx + k * 64 + 1, base), (170, 150, 132), .45)
    for fl in range(5):
        y = top + 34 + fl * 102
        for wx in range(bx + 34, bx + bw - 60, 116):
            r = rng.random(); lit = r < .16
            w_ = rect(wx, y, wx + 60, y + 64)
            put(w_, (255, 214, 140) if lit else lin((150, 176, 204), (60, 74, 96), 0, y, 0, y + 64)); ink(w_, 1.2)
            if not lit and r > .7: put(rect(wx + 4, y + 4, wx + 22, y + 60), ((200, 120, 110), (120, 150, 120), (210, 190, 140))[int(r * 10) % 3], .8)  # шторы
            put(rect(wx + 28, y, wx + 32, y + 64), (236, 230, 220))
            if lit: put(mask_ell(wx + 30, y + 32, 70, 60), (255, 200, 120), .12)
            if (wx // 116 + fl) % 3 == 1 and fl > 0:
                b_ = rect(wx - 14, y + 64, wx + 74, y + 98); put(b_, (206, 190, 172)); ink(b_, 1.2)
                put(rect(wx - 14, y + 98, wx + 74, y + 104), (60, 50, 50), .35)
    put(rect(bx - 6, top - 12, bx + bw + 6, top + 4), (110, 96, 90)); ink(rect(bx - 6, top - 12, bx + bw + 6, top + 4), 1.2)
    for dx in range(bx + 150, bx + bw - 100, 340):  # подъезды с козырьком
        d_ = rect(dx, base - 92, dx + 54, base); put(d_, (92, 70, 58)); ink(d_, 1.4)
        put(rect(dx - 14, base - 104, dx + 68, base - 92), (90, 90, 96)); put(mask_ell(dx + 27, base - 112, 8, 6), (255, 220, 150))
    put(rect(bx, base - 70, bx + bw, base), lin((0, 0, 0), (0, 0, 0), 0, base - 70, 0, base), 0)
    # тёплый свет солнца слева, тень справа
    put(rect(bx, top, bx + bw, base), lin((255, 200, 140), (60, 50, 70), bx, 0, bx + bw, 0), .18)


def _tree(x, base, h, seed, leaves=True):
    rng = np.random.default_rng(seed)
    put(mask_poly([(x - 12, base), (x + 12, base), (x + 6, base - h), (x - 6, base - h)]), (58, 44, 36))
    for k in range(16):
        a = rng.uniform(-70, 70); yb = base - h * rng.uniform(.4, .95); L = rng.uniform(60, 160)
        ex, ey = x + L * math.sin(math.radians(a)), yb - L * math.cos(math.radians(a))
        put(mask_poly([(x - 3, yb), (x + 3, yb), (ex + 1, ey), (ex - 1, ey)], round_=False, smooth=.8), (66, 52, 42))
        if leaves:
            for j in range(4): put(mask_ell(ex + rng.uniform(-30, 30), ey + rng.uniform(-24, 24), rng.uniform(16, 30), rng.uniform(12, 22)), ((226, 150, 50), (206, 110, 40), (236, 186, 70))[j % 3], .9)


def yard_mid():
    begin(302)
    _panel_house(-60, 900, 150, 720, 0, 7)
    _panel_house(1000, 980, 110, 720, 60, 8)
    for x, h, s in ((60, 400, 11), (880, 330, 12), (1860, 420, 13)): _tree(x, 760, h, s)
    return end()


def yard_near():
    begin(303)
    put(rect(0, 700, 1920, 1080), lin((168, 150, 120), (126, 112, 96), 0, 700, 0, 840))
    for x, w in ((60, 380), (880, 300), (1860, 420)): put(mask_ell(x + w * .9, 790, w, 26), (40, 30, 30), .3)  # длинные тени деревьев
    rng = np.random.default_rng(5)
    for k in range(90): put(mask_ell(rng.uniform(0, 1920), rng.uniform(705, 830), rng.uniform(4, 9), rng.uniform(2, 4)), ((220, 150, 50), (196, 100, 40), (236, 190, 80))[k % 3], .9)
    # площадка: качели и горка
    for q in ([(1250, 590), (1260, 590), (1260, 770), (1250, 770)], [(1420, 590), (1430, 590), (1430, 770), (1420, 770)], [(1244, 584), (1436, 584), (1436, 596), (1244, 596)]):
        m = mask_poly(q, round_=False); put(m, (190, 60, 50)); ink(m, 1)
    put(rect(1306, 596, 1308, 720), (40, 40, 44)); put(rect(1370, 596, 1372, 720), (40, 40, 44)); s_ = rect(1296, 718, 1382, 728); put(s_, (240, 190, 60)); ink(s_, 1)
    sl = mask_poly([(1520, 640), (1560, 640), (1700, 770), (1660, 776)], round_=False); put(sl, (60, 140, 200)); ink(sl, 1.4)
    lad = rect(1508, 640, 1524, 770); put(lad, (240, 190, 60)); ink(lad, 1)
    # лавочка с бабушками
    for q, col in (((380, 720, 620, 736), (150, 100, 60)), ((380, 680, 620, 700), (150, 100, 60))):
        m = rect(*q); put(m, col); ink(m, 1.2)
    for x in (396, 600): put(rect(x, 736, x + 8, 772), (50, 50, 54))
    for cx, col in ((450, (130, 66, 90)), (550, (70, 90, 130))):
        body = mask_poly([(cx - 34, 728), (cx + 34, 728), (cx + 30, 650), (cx - 30, 650)]); put(body, col); shade(body, lin((.15,), (-.2,), cx - 34, 0, cx + 34, 0), 1); ink(body, 1.2)
        put(mask_ell(cx, 632, 18, 20), (226, 176, 140)); sc = mask_poly([(cx - 22, 626), (cx + 22, 626), (cx + 20, 606), (cx, 598), (cx - 20, 606)]); put(sc, (200, 190, 170)); ink(sc, 1)
    put(mask_ell(500, 776, 160, 12), (30, 20, 20), .3)
    # фонари
    for x in (760, 1760):
        put(rect(x, 520, x + 8, 820), (46, 48, 54)); h_ = mask_poly([(x - 24, 512), (x + 32, 512), (x + 22, 530), (x - 14, 530)], round_=False); put(h_, (46, 48, 54)); put(mask_ell(x + 4, 534, 16, 6), (255, 226, 160))
    # бордюр и асфальт парковки
    put(rect(0, 818, 1920, 834), (196, 192, 184)); put(rect(0, 832, 1920, 838), (90, 86, 84))
    put(rect(0, 838, 1920, 1080), lin((96, 98, 108), (58, 60, 68), 0, 838, 0, 1080))
    for k in range(14): put(mask_ell(rng.uniform(0, 1920), rng.uniform(870, 1070), rng.uniform(40, 120), rng.uniform(8, 18)), (40, 42, 48), .25)  # пятна
    for x in range(40, 1960, 300): put(mask_poly([(x, 960), (x + 8, 960), (x + 34, 1080), (x + 26, 1080)], round_=False), (232, 232, 224), .75)
    return end()


# ================= АВТОСАЛОН: тёмный зал, споты, глянцевый пол =================
def salon_bg():
    begin(311)
    put(full(np.ones((p.H, p.W))), lin((44, 50, 62), (26, 30, 38), 0, 0, 0, 640))
    for x in range(-40, 1960, 300):  # панорамное окно: вечер
        m = rect(x + 20, 120, x + 280, 600); put(m, lin((70, 100, 150), (230, 160, 120), 0, 120, 0, 600)); ink(m, 1.4)
        put(mask_poly([(x + 60, 130), (x + 110, 130), (x + 40, 590), (x - 10, 590)], round_=False), (255, 255, 255), .12)
        put(rect(x + 20, 520, x + 280, 600), (40, 46, 60), .7)
    for x in range(120, 1920, 240): put(rect(x, 40, x + 120, 52), (255, 250, 236))  # линейные светильники
    put(rect(0, 0, 1920, 40), (20, 22, 28))
    # вывеска без брендов
    put(rect(0, 600, 1920, 1080), lin((120, 124, 134), (60, 62, 70), 0, 600, 0, 1080))  # глянцевый пол
    for x in range(-400, 2400, 220): put(mask_poly([(x, 600), (x + 3, 600), (x - 300, 1080), (x - 303, 1080)], round_=False), (150, 154, 164), .35)
    for cx in (560, 1420):  # подиумы + конусы света
        put(mask_poly([(cx - 70, 52), (cx + 70, 52), (cx + 420, 880), (cx - 420, 880)], round_=False), (255, 246, 220), .07)
        pod = mask_ell(cx, 880, 470, 56); put(pod, lin((210, 212, 220), (150, 152, 160), 0, 824, 0, 936)); ink(pod, 1.6)
        put(mask_ell(cx, 870, 440, 44), (255, 250, 236), .25)
    # растение и стойка
    pot = mask_poly([(60, 900), (150, 900), (140, 1000), (70, 1000)], round_=False); put(pot, (40, 40, 44)); ink(pot, 1.2)
    rng = np.random.default_rng(4)
    for k in range(12):
        a = rng.uniform(-60, 60); L = rng.uniform(120, 220); ex, ey = 105 + L * math.sin(math.radians(a)), 900 - L * math.cos(math.radians(a))
        put(mask_poly([(100, 900), (110, 900), (ex + 12, ey), (ex - 12, ey)]), (60, 130, 80));
    return end()


# ================= КУХНЯ: вечер, лампа над столом =================
def kitchen_bg():
    begin(321)
    put(full(np.ones((p.H, p.W))), lin((206, 186, 152), (150, 128, 100), 0, 0, 0, 760))
    for y in range(440, 760, 40):  # фартук-плитка
        for x in range((y // 40 % 2) * 20, 1180, 40): put(rect(x + 1, y + 1, x + 39, y + 39), (232, 228, 214), .55)
    for x0 in (40, 440):  # шкафы с ручками
        m = rect(x0, 70, x0 + 380, 380); put(m, lin((150, 172, 150), (120, 140, 122), 0, 70, 0, 380)); ink(m, 1.8)
        put(rect(x0 + 188, 76, x0 + 192, 374), (70, 70, 66))
        for hx in (x0 + 172, x0 + 204): put(rect(hx, 310, hx + 6, 352), (220, 220, 224))
    put(rect(0, 760, 1920, 1080), lin((140, 108, 80), (96, 72, 54), 0, 760, 0, 1080))
    for x in range(-600, 2600, 160): put(mask_poly([(x, 760), (x + 3, 760), (x + (x - 960) * .5, 1080), (x + (x - 960) * .5 - 3, 1080)], round_=False), (110, 84, 62), .5)
    # плита с чайником, холодильник
    st = rect(40, 760, 420, 1080); put(st, lin((236, 236, 234), (196, 196, 196), 0, 760, 0, 1080)); ink(st, 1.8); put(rect(40, 740, 420, 762), (60, 60, 64)); ink(rect(40, 740, 420, 762), 1.2)
    ov = rect(80, 820, 380, 1000); put(ov, (40, 40, 44)); ink(ov, 1.4); put(rect(110, 850, 350, 970), (70, 50, 40), .8); put(rect(80, 790, 380, 800), (180, 180, 184))
    for k in (120, 300): put(mask_ell(k, 742, 60, 8), (30, 30, 34))
    kt = mask_poly([(250, 738), (346, 738), (336, 676), (260, 676)]); put(kt, (200, 60, 50)); ink(kt, 1.4); put(mask_ell(298, 670, 26, 8), (60, 60, 64))
    put(rect(420, 740, 1040, 762), (196, 160, 116)); ink(rect(420, 740, 1040, 762), 1.2); put(rect(420, 762, 1040, 1080), lin((170, 186, 160), (120, 136, 114), 0, 762, 0, 1080)); ink(rect(420, 762, 1040, 1080), 1.6)
    for x0 in (420, 730): ink(rect(x0 + 10, 790, x0 + 300, 1060), 1.2); put(rect(x0 + 140, 810, x0 + 170, 818), (220, 220, 224))
    # чашка и хлебница на столешнице
    cu = mask_poly([(600, 738), (640, 738), (636, 704), (604, 704)], round_=False); put(cu, (240, 240, 236)); ink(cu, 1.2)
    fr = rect(1040, 160, 1250, 1080); put(fr, lin((236, 236, 232), (196, 196, 194), 1040, 0, 1250, 0)); ink(fr, 2)
    put(rect(1040, 480, 1250, 486), (150, 150, 150)); put(rect(1060, 300, 1066, 420), (160, 160, 164)); put(rect(1060, 520, 1066, 640), (160, 160, 164))
    for (mx, my, c) in ((1120, 220, (220, 60, 50)), (1180, 260, (60, 140, 200)), (1150, 560, (240, 190, 60))): put(mask_ell(mx, my, 14, 14), c)
    n_ = rect(1100, 330, 1180, 420); put(n_, (250, 248, 236)); ink(n_, 1)
    # окно с ночным городом
    m = rect(1340, 110, 1860, 600); put(m, lin((20, 28, 64), (70, 64, 110), 0, 110, 0, 600)); ink(m, 2)
    rng = np.random.default_rng(9)
    for k in range(7):
        x0 = 1350 + k * 74; h = 110 + (k * 53) % 170
        put(rect(x0, 600 - h, x0 + 66, 600), (16, 18, 36))
        for wy in range(610 - h, 590, 22):
            for wx in range(x0 + 8, x0 + 58, 15):
                if rng.random() < .3: put(rect(wx, wy, wx + 7, wy + 9), (250, 200, 120))
    for q in ((1324, 94, 1876, 124), (1324, 586, 1876, 616), (1324, 94, 1354, 616), (1846, 94, 1876, 616), (1585, 94, 1615, 616)):
        mm = rect(*q); put(mm, (236, 232, 222)); ink(mm, 1.2)
    pl = mask_poly([(1420, 586), (1480, 586), (1474, 540), (1426, 540)], round_=False); put(pl, (190, 100, 60)); ink(pl, 1)
    for k in range(6): put(mask_ell(1450 + (k - 2.5) * 12, 520 - (k % 2) * 16, 10, 24, (k - 2.5) * 18), (70, 140, 80))
    # лампа над столом + пятно света
    put(rect(958, 0, 962, 250), (40, 40, 40)); lp = mask_poly([(880, 250), (1040, 250), (1010, 214), (910, 214)], round_=False); put(lp, (40, 64, 56)); ink(lp, 1.4)
    put(mask_ell(960, 256, 50, 10), (255, 236, 180))
    put(mask_poly([(910, 256), (1010, 256), (1400, 900), (520, 900)], round_=False), (255, 230, 170), .1)
    # затемнение углов (вечер)
    put(full(np.ones((p.H, p.W))), lin((0, 0, 0), (0, 0, 0), 0, 0, 1, 0), 0)
    return end()


def kitchen_light(img):
    """тёплый круг от лампы и тёмные края — даёт контраст."""
    return img


# ================= машины на фон =================
_CL = {}


def car_L(model, color):
    k = model + "_" + color
    if k not in _CL: _CL[k] = pf.cached("car2_" + k, lambda: cars2.layer(model, color))
    return _CL[k]


def cars_on(dst, cars, refl=0.):
    """cars: (model, color, x, y_колёс, scale, flip); refl — отражение в глянцевом полу"""
    for model, color, x, y, s, *fl in cars:
        sx = -s if (fl and fl[0]) else s
        if refl: pf.place(dst, car_L(model, color), pf.T(x, y + 100 * s) @ pf.Sc(sx, -s * .8) @ pf.T(-975, -1000), refl)
        pf.place(dst, car_L(model, color), pf.T(x, y) @ pf.Sc(sx, s) @ pf.T(-975, -1000))
    return dst


def stack(*layers):
    out = np.zeros((pf.H, pf.W, 3), np.float32)
    for L in layers:
        a = L[..., 3:4] / 255.; out = out * (1 - a) + L[..., :3] * a
    return out
