"""Полный ролик «Как россияне с зарплатой 70 тысяч покупают Geely и Chery за 2,5 миллиона?».
Герои в движении (Дима, Лиля, менеджер, Рустам), инфографика по центру, Мэд — только байты/комментарии/финал.

    python3 pipeline/pfilm_cars_full.py render episodes/long02_cars out.mp4
    python3 pipeline/pfilm_cars_full.py still  episodes/long02_cars 12.5 out.jpg
"""
import math, os, sys
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import flat16 as F
import pfilm as pf
import paint2d as p
import pfilm_bros as B
import pfilm_cars as C
from pfilm import W, H, ease, pop, place, T, Sc, cached, chip, bubble, overlay, font, FONT, HAND
from paint2d import full, lin, mask_poly, mask_ell, put, shade, ink, strokes, blur_noise, begin, end

GREEN, RED, AMBER, INK_, WHITE = (46, 160, 96), (220, 52, 44), (240, 170, 40), (24, 26, 32), (250, 249, 246)


def A(ep, li, ph=None):
    try: return ep.at(li, ph)
    except KeyError: return ep.lines[li]["start"]


def U(t, a, d=.4): return ease((t - a) / d)


def fmt(v): return f"{int(round(v)):,}".replace(",", " ")


def P(kind): return C.P(kind)


def person(dst, kind, x, y, s, t, R=(), L=(), expr="neutral", look=(0, 0), talk=0., seed=0, laugh=0.):
    return pf.draw_person(dst, P(kind), x, y, s, t, talk, list(R) or [(0, "rest")], list(L) or [(0, "rest")], expr, look=look, seed=seed, laugh=laugh)


def say(ep, t, a, b):
    """открытие рта персонажа по гласным слов в окне [a, b] (цитаты героев)."""
    if not (a <= t <= b): return 0.
    m = F.mad_mouth(ep, t)
    return {"A": 1., "O": .8, "half": .55, "slight": .15}.get(m, 0.)


def walk(t, t0, x0, x1, dur):
    u = min(1, max(0, (t - t0) / dur)); x = x0 + (x1 - x0) * ease(u)
    bob = 7 * abs(math.sin(u * dur * math.pi * 1.8)) if 0 < u < 1 else 0
    return x, bob


# ---------- фон инфографики ----------
_SB = {}


def stat_bg():
    if "a" not in _SB:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        top, bot = np.array([22, 30, 46], np.float32), np.array([34, 48, 70], np.float32)
        a = top + (bot - top) * (yy / H)[..., None]
        g = np.clip(1 - np.sqrt((xx - 960) ** 2 + (yy - 480) ** 2) / 900, 0, 1)[..., None] ** 2
        a += g * np.array([40, 60, 90], np.float32)
        dots = ((xx % 48 < 2) & (yy % 48 < 2)).astype(np.float32)[..., None]
        a += dots * 22
        _SB["a"] = a
    return _SB["a"].copy()


def card(d, cx, cy, w, h, u, fill=WHITE, r=34):
    if u <= 0: return False
    k = .92 + .08 * ease(u); w2, h2 = w * k / 2, h * k / 2; al = int(255 * min(1, u * 2))
    d.rounded_rectangle([cx - w2 + 10, cy - h2 + 16, cx + w2 + 10, cy + h2 + 16], r, fill=(0, 0, 0, int(al * .35)))
    d.rounded_rectangle([cx - w2, cy - h2, cx + w2, cy + h2], r, fill=fill + (al,))
    return True


def tx(d, x, y, s, size, col=INK_, anchor="mm", w=800, a=255):
    d.text((x, y), s, font=font(FONT, int(size), w), fill=tuple(col) + (int(a),), anchor=anchor)


def head(d, s, u, sub=None):
    if u <= 0: return
    tx(d, 960, 92, s, 52, WHITE, a=255 * min(1, u * 2))
    if sub: tx(d, 960, 146, sub, 28, (180, 196, 220), w=500, a=255 * min(1, u * 2))


def src(d, s): tx(d, 960, 1040, "источник: " + s, 22, (150, 164, 188), w=500)


def stat_scene(ep, t, lt, i, draw):
    out = pf.post(stat_bg(), i, (), 1., (1 + .02 * ease(lt / 8), 960, 540), teal=.3)
    return overlay(out, draw)


# ---------- фоны: салон и кухня ----------
def bg_salon():
    begin(401)
    put(full(np.ones((p.H, p.W))), lin((226, 230, 234), (196, 202, 210), 0, 0, 0, 700))
    for x in range(0, 1920, 320):  # панорамные окна
        m = mask_poly([(x + 20, 80), (x + 300, 80), (x + 300, 620), (x + 20, 620)], round_=False); put(m, lin((170, 200, 226), (226, 236, 240), 0, 80, 0, 620)); ink(m, 1.4, a=.5)
        put(mask_poly([(x + 60, 100), (x + 120, 100), (x + 40, 600), (x - 20, 600)], round_=False), (255, 255, 255), .25)
    put(mask_poly([(0, 620), (1920, 620), (1920, 1080), (0, 1080)], round_=False), lin((210, 212, 216), (170, 172, 178), 0, 620, 0, 1080))
    for x in range(-200, 2200, 240): put(mask_poly([(x, 620), (x + 3, 620), (x - 160, 1080), (x - 163, 1080)], round_=False), (190, 192, 198), .6)
    put(mask_ell(1380, 700, 420, 40), (150, 152, 160), .5)  # подиум
    m = mask_poly([(40, 120), (340, 120), (340, 230), (40, 230)], round_=False); put(m, (24, 70, 130)); ink(m, 1.4)  # вывеска
    return end()


def fg_salon():
    begin(402)
    top = mask_poly([(260, 770), (1660, 770), (1700, 820), (220, 820)], round_=False); put(top, (242, 242, 244)); ink(top, 2)
    fr = mask_poly([(220, 820), (1700, 820), (1700, 1080), (220, 1080)], round_=False); put(fr, lin((60, 64, 72), (40, 42, 48), 0, 820, 0, 1080)); ink(fr, 2)
    lp = mask_poly([(1180, 640), (1440, 640), (1430, 770), (1190, 770)], round_=False); put(lp, (40, 42, 48)); ink(lp, 1.6)  # монитор
    put(mask_poly([(1196, 654), (1424, 654), (1416, 756), (1204, 756)], round_=False), lin((70, 110, 170), (40, 70, 120), 0, 654, 0, 756))
    cup = mask_poly([(560, 720), (610, 720), (604, 772), (566, 772)], round_=False); put(cup, (250, 250, 250)); ink(cup, 1.4)
    return end()


def bg_kitchen():
    begin(411)
    put(full(np.ones((p.H, p.W))), lin((214, 196, 160), (180, 160, 128), 0, 0, 0, 760))
    for y in range(420, 760, 40):
        for x in range((y // 40 % 2) * 20, 1920, 40): put(mask_poly([(x, y), (x + 38, y), (x + 38, y + 38), (x, y + 38)], round_=False, smooth=.6), (226, 222, 210), .6)
    for x0 in (60, 520):
        m = mask_poly([(x0, 80), (x0 + 400, 80), (x0 + 400, 360), (x0, 360)], round_=False); put(m, (170, 186, 160)); ink(m, 1.8)
        put(mask_poly([(x0 + 198, 86), (x0 + 202, 86), (x0 + 202, 354), (x0 + 198, 354)], round_=False), (60, 60, 60))
    m = mask_poly([(1260, 120), (1800, 120), (1800, 600), (1260, 600)], round_=False); put(m, lin((30, 40, 80), (70, 70, 110), 0, 120, 0, 600)); ink(m, 2)
    for k in range(6):
        x0 = 1270 + k * 90; h = 120 + (k * 53) % 160
        put(mask_poly([(x0, 600 - h), (x0 + 80, 600 - h), (x0 + 80, 600), (x0, 600)], round_=False), (24, 26, 44))
        for wy in range(610 - h, 590, 26):
            for wx in range(x0 + 10, x0 + 70, 18):
                if (wx + wy * 3) % 7 < 2: put(mask_poly([(wx, wy), (wx + 8, wy), (wx + 8, wy + 10), (wx, wy + 10)], round_=False, smooth=.5), (250, 200, 120))
    for q in ([(1244, 104), (1816, 104), (1816, 134), (1244, 134)], [(1244, 586), (1816, 586), (1816, 616), (1244, 616)], [(1244, 104), (1274, 104), (1274, 616), (1244, 616)], [(1786, 104), (1816, 104), (1816, 616), (1786, 616)], [(1515, 104), (1545, 104), (1545, 616), (1515, 616)]):
        m = mask_poly(q, round_=False); put(m, (232, 228, 218)); ink(m, 1.2)
    put(mask_poly([(0, 760), (1920, 760), (1920, 1080), (0, 1080)], round_=False), (150, 120, 92))
    m = mask_poly([(1600, 200), (1700, 200), (1700, 330), (1600, 330)], round_=False); put(m, (246, 244, 236)); ink(m, 1.2)  # календарь
    return end()


def fg_kitchen():
    begin(412)
    top = mask_poly([(300, 780), (1620, 780), (1660, 830), (260, 830)], round_=False); put(top, (196, 160, 116)); strokes(top, 60, (160, 124, 86), 0, 200, 2, .4, .1); ink(top, 2)
    fr = mask_poly([(260, 830), (1660, 830), (1660, 1080), (260, 1080)], round_=False); put(fr, (164, 128, 92)); ink(fr, 2)
    return end()


def bgarr(n, fn): return C.bgarr(n, fn)
def lay(n, fn): return C.lay(n, fn)


# ---------- сцены ----------
def s_yard(ep, t, lt, i):  # 0: двор, синий Coolray заезжает (без Мэда)
    dst = C.yard_frame(ep, t, cars=False)
    C.put_car(dst, "white", 420, 1000, .62); C.put_car(dst, "grey", 980, 1000, .62)
    u = ease(lt / 6); x = 2300 + (1540 - 2300) * u; rot = -(2300 - x) / (38 * .62)
    C.put_car(dst, "blue", x, 1000 - 3 * math.sin(lt * 9) * (1 - u), .62, sticker=True)
    C.car_fx(dst, x, 1000, .62, t, wheel_rot=rot, head_on=u < .98)
    cam = (1.3 - .25 * ease(lt / 11), 760 + 260 * ease(lt / 11), 420 + 110 * ease(lt / 11))
    out = pf.post(dst, i, [(1500, 170, 900, (255, 220, 170), .35)], .92, cam, teal=.6)

    def ov(d):
        chip(d, "Набережные Челны · суббота, 9:00", 60, 90, lt / .4, 40, "white")
        chip(d, "зарплаты ~70 000 ₽", 60, 172, (t - A(ep, 0, "Зарплаты")) / .3, 44, "black")
    return overlay(out, ov)


def s_calc(ep, t, lt, i):  # 2: калькулятор по центру
    def ov(d):
        u = U(t, ep.lines[2]["start"], .4)
        if not card(d, 960, 470, 700, 620, u, (40, 42, 50)): return
        d.rounded_rectangle([650, 200, 1270, 390], 22, fill=(196, 214, 186, 255))
        rows = [("2 520 000 ₽", A(ep, 2, "Машина")), ("÷ 70 000 ₽", A(ep, 2, "Зарплата")), ("= 36 месяцев", A(ep, 2, "Чтобы"))]
        shown = [s for s, a in rows if t >= a]
        if len(shown) == 3: tx(d, 1240, 300, shown[2], 78, (24, 40, 24), "rm", 900)
        else:
            for j, s in enumerate(shown): tx(d, 1240, 250 + j * 80, s, 58, (24, 40, 24), "rm", 800)
        for r in range(3):
            for c in range(4):
                bx, by = 670 + c * 150, 420 + r * 100
                d.rounded_rectangle([bx, by, bx + 132, by + 82], 16, fill=(72, 76, 86, 255) if c < 3 else (226, 130, 40, 255))
                tx(d, bx + 66, by + 41, "789÷456×123−"[r * 4 + c], 38, (240, 240, 240), w=700)
        if t > A(ep, 2, "Чтобы"): chip(d, "3 года без еды и квартиры", 960, 830, (t - A(ep, 2, "Чтобы") - .4) / .3, 46, "white", "c")
        k = (t - A(ep, 2, "Математика")) / .3
        if k > 0: d.text((960, 950), "МАТЕМАТИКА НЕ СХОДИТСЯ", font=font(FONT, int(96 * pop(k)), 900), fill=RED + (255,), anchor="mm", stroke_width=6, stroke_fill=WHITE + (255,))
    return stat_scene(ep, t, lt, i, ov)


def s_three(ep, t, lt, i):  # 3: дверь открывается, три вопроса (без Мэда)
    dst = C.yard_frame(ep, t, cars=False); C.leaves(dst, t)
    C.put_car(dst, "white", 960, 1000, 1.15)
    C.door_open(dst, 960, 1000, 1.15, (t - A(ep, 3, "откроем")) / .9, "white")
    C.car_fx(dst, 960, 1000, 1.15, t, glint=(lt % 4) / 1.4)
    out = pf.post(dst, i, [(1500, 170, 900, (255, 220, 170), .3)], .82, (1.0 + .04 * ease(lt / 8), 960, 560), teal=.6)

    def ov(d):
        for j, (s, ph) in enumerate((("сколько она стоит на самом деле", "Сколько"), ("на какие деньги её купили", "На"), ("сколько было бы, если не покупать", "И"))):
            u = (t - A(ep, 3, ph)) / .3
            if u <= 0: continue
            y = 120 + j * 100
            d.rounded_rectangle([60, y - 38, 120, y + 38], 12, fill=RED + (255,)); tx(d, 90, y, str(j + 1), 46, WHITE, w=900)
            chip(d, s, 136, y, u, 44, "white")
    return overlay(out, ov)


def s_bait(ep, t, lt, i): return C.s_bait(ep, t, lt, i)  # 4: Мэд + карточка TG (дословный байт)


def s_salary(ep, t, lt, i):  # 5–6: средняя vs медиана
    a_avg, a_med, a_70 = A(ep, 5, "средняя"), A(ep, 5, "медиана"), A(ep, 6, "Так")

    def ov(d):
        head(d, "Сколько получают в России", U(t, ep.lines[5]["start"]), "₽ в месяц")
        if not card(d, 960, 580, 1100, 700, U(t, ep.lines[5]["start"] + .2)): return
        base = 860
        for j, (lab, val, a_, col) in enumerate((("средняя", 113000, a_avg, (150, 154, 164)), ("медиана", 65900, a_med, GREEN))):
            u = U(t, a_, .9)
            if u <= 0: continue
            hp = int(val / 120000 * 520 * u); bx = 600 + j * 440
            d.rounded_rectangle([bx, base - hp, bx + 280, base], 14, fill=col + (255,))
            tx(d, bx + 140, base - hp - 42, fmt(val * u), 60, INK_, w=900); tx(d, bx + 140, base + 34, lab, 34, (70, 70, 80), w=700)
        d.line([(500, base), (1420, base)], fill=INK_ + (255,), width=4)
        u = U(t, a_70, .6)
        if u > 0:
            y = base - int(70000 / 120000 * 520)
            d.line([(500, y), (500 + 920 * u, y)], fill=RED + (255,), width=6)
            if u > .9: chip(d, "наш герой: 70 000", 700, y - 52, (t - a_70 - .5) / .3, 36, "red", "c")
        src(d, "Росстат; банковская статистика")
    return stat_scene(ep, t, lt, i, ov)


def mini_car(dst, col, x, y, s): C.put_car(dst, col, x, y, s)


def s_prices(ep, t, lt, i):  # 7: две машины с ценниками
    dst = stat_bg()
    a1, a2 = A(ep, 7, "Geely"), A(ep, 7, "Chery")
    if t > a1: C.put_car(dst, "white", 560, 760 - 30 * (1 - U(t, a1, .5)), .62)
    if t > a2: C.put_car(dst, "grey", 1360, 760 - 30 * (1 - U(t, a2, .5)), .62)
    out = pf.post(dst, i, (), 1., (1 + .02 * ease(lt / 8), 960, 540), teal=.3)

    def ov(d):
        head(d, "Сколько стоят машины", U(t, ep.lines[7]["start"]), "цены дилеров, ноябрь 2026")
        for (nm, val, a, x) in (("Geely Coolray", 2519990, a1, 560), ("Chery Tiggo 7 Pro Max", 2680000, a2, 1360)):
            u = U(t, a + .3, 1.0)
            if u <= 0: continue
            card(d, x, 900, 560, 170, u)
            tx(d, x, 860, nm, 34, (70, 70, 80), w=700); tx(d, x, 925, "от " + fmt(val * u) + " ₽", 56, INK_, w=900)
    return overlay(out, ov)


def s_credit63(ep, t, lt, i):  # 8: 63% в кредит
    a = A(ep, 8, "шестьдесят")

    def ov(d):
        head(d, "Новые машины в России", U(t, ep.lines[8]["start"]), "1-е полугодие 2026")
        card(d, 960, 560, 1200, 640, U(t, ep.lines[8]["start"] + .2))
        for k in range(10):
            x, y = 540 + (k % 5) * 210, 430 + (k // 5) * 170
            on = t > a + k * .08 and k < 6 or (k == 6 and t > a + .8)
            col = RED if on else (190, 194, 204)
            d.rounded_rectangle([x - 80, y - 34, x + 80, y + 20], 20, fill=col + (255,))
            d.ellipse([x - 62, y + 4, x - 26, y + 40], fill=INK_ + (255,)); d.ellipse([x + 26, y + 4, x + 62, y + 40], fill=INK_ + (255,))
            d.rounded_rectangle([x - 46, y - 64, x + 40, y - 30], 12, fill=col + (255,))
        u = U(t, a, .8)
        if u > 0: tx(d, 960, 790, f"{int(63 * u)}% — в кредит", 76, RED, w=900)
        src(d, "журнал «За рулём»")
    return stat_scene(ep, t, lt, i, ov)


def s_bank_no(ep, t, lt, i):  # 9
    a = A(ep, 9, "банк")

    def ov(d):
        if not card(d, 960, 520, 1200, 560, U(t, ep.lines[9]["start"])): return
        tx(d, 960, 330, "на какие деньги?", 46, (90, 90, 100), w=700)
        tx(d, 960, 450, "в основном — не на свои", 60, INK_, w=900)
        u = U(t, a, .4)
        if u > 0:
            d.rounded_rectangle([640, 560, 1280, 700], 24, fill=(240, 240, 244, 255))
            tx(d, 960, 630, "банк: 70 000 ₽ — мало", 52, RED, w=900)
    return stat_scene(ep, t, lt, i, ov)


def s_remember(ep, t, lt, i):  # 10: «запомни цену»
    a = A(ep, 10, "почти")

    def ov(d):
        card(d, 960, 500, 980, 380, U(t, ep.lines[10]["start"]))
        tx(d, 960, 430, "запомни цену", 40, (100, 100, 110), w=700)
        tx(d, 960, 530, "2 520 000 ₽", 120, INK_, w=900)
        k = (t - a) / .35
        if k > 0: d.text((1360, 330), "× ~2", font=font(FONT, int(110 * pop(k)), 900), fill=RED + (255,), anchor="mm", stroke_width=6, stroke_fill=WHITE + (255,))
    return stat_scene(ep, t, lt, i, ov)


def s_dima_intro(ep, t, lt, i):  # 11: Дима идёт к своей «Гранте»
    dst = C.yard_frame(ep, t, cars=False); C.leaves(dst, t)
    C.put_car(dst, "white", 1300, 1000, .62); C.put_car(dst, "blue", 1820, 1000, .62, sticker=True)
    gr = L_granta(); place(dst, gr, T(560 - 960 * .62, 1000 - 1010 * .62) @ Sc(.62, .62))
    x, bob = walk(t, ep.lines[11]["start"], -200, 860, 3.2)
    dream = A(ep, 11, "мечта")
    person(dst, "dima", x, 1150 + bob, .75, t, [(0, "rest"), (dream, "present")], [(0, "rest")], "happy" if t > dream else "neutral", look=(1, 0) if t > dream else (0, 0), seed=11)
    out = pf.post(dst, i, [(1500, 170, 900, (255, 220, 170), .3)], .9, (1.08, 960, 560), teal=.6)

    def ov(d):
        chip(d, "Дима, 31", 60, 90, (t - A(ep, 11, "Это")) / .3, 50, "black")
        chip(d, "кладовщик · 70 000 ₽ на руки", 60, 172, (t - A(ep, 11, "кладовщик")) / .3, 40, "white")
        chip(d, "старая «Гранта»", 560, 760, (t - A(ep, 11, "старая")) / .3, 36, "white", "c")
        if t > dream: bubble(d, "Coolray…", 1060, 300, (t - dream), tail=(-120, 120), size=40)
    return overlay(out, ov)


def L_granta():
    if "granta" not in C.CARS: C.CARS["granta"] = ((196, 186, 160), (160, 150, 128))
    return C.L.setdefault("car_granta", C.car_layer("granta"))


def salon_base(ep, t, lilya=None):
    dst = bgarr("bg_salon", bg_salon).copy()
    C.put_car(dst, "white", 1380, 690, .7)
    if lilya is not None:
        x, bob = lilya; person(dst, "lilya", x, 1120 + bob, .78, t, seed=21, look=(1, 0))
    return dst


def s_salon_q(ep, t, lt, i):  # 12: менеджер спрашивает про платёж
    dst = salon_base(ep, t)
    q0 = A(ep, 12, "А какой"); q1 = ep.lines[12]["end"]
    person(dst, "dima", 620, 1140, .8, t, seed=11, look=(1, 0), expr="neutral")
    person(dst, "manager", 1360, 1150, .82, t, [(0, "rest"), (q0, "present")], [(0, "rest")], "happy", look=(-1, 0), talk=say(ep, t, q0, q1), seed=12)
    place(dst, lay("fg_salon", fg_salon), np.eye(3))
    out = pf.post(dst, i, [(960, 200, 1100, (255, 250, 240), .2)], .95, (1.0 + .05 * ease(lt / 12), 960, 560), teal=.4)

    def ov(d):
        chip(d, "месяц назад · автосалон", 60, 90, lt / .3, 40, "white")
        bubble(d, "Какой платёж вам комфортен?", 1240, 300, t - q0, tail=(80, 160), size=44)
    return overlay(out, ov)


def s_subscr(ep, t, lt, i):  # 13: цена превращается в «подписку»
    a = A(ep, 13, "Два"); b = A(ep, 13, "Как подписка")

    def ov(d):
        head(d, "Главный приём продажи", U(t, ep.lines[13]["start"]))
        card(d, 960, 560, 760, 620, U(t, ep.lines[13]["start"] + .2))
        tx(d, 960, 330, "банковское приложение", 30, (110, 110, 120), w=600)
        rows = [("Музыка", "299 ₽"), ("Кино", "399 ₽"), ("Мобильная связь", "650 ₽")]
        for j, (n, v) in enumerate(rows):
            y = 410 + j * 90; d.rounded_rectangle([630, y - 36, 1290, y + 36], 18, fill=(242, 242, 246, 255))
            tx(d, 660, y, n, 34, INK_, "lm", 700); tx(d, 1260, y, v, 34, INK_, "rm", 800)
        u = U(t, b, .5)
        if u > 0:
            y = 410 + 3 * 90; d.rounded_rectangle([630, y - 36, 1290, y + 36], 18, fill=(255, 236, 230, int(255 * u)))
            tx(d, 660, y, "Coolray", 34, RED, "lm", 900); tx(d, 1260, y, "44 468 ₽", 34, RED, "rm", 900)
        k = U(t, a, .6)
        if k > 0 and t < b: tx(d, 960, 960, "2 520 000 ₽  →  «сорок с чем-то в месяц»", 40, WHITE, w=800)
    return stat_scene(ep, t, lt, i, ov)


def s_tradein(ep, t, lt, i):  # 14: «Гранта» уезжает, взнос 504 000
    dst = C.yard_frame(ep, t, cars=False); C.leaves(dst, t)
    a = A(ep, 14, "Вышло")
    u = ease(lt / 3.5); x = 760 + 1600 * u
    gr = L_granta(); place(dst, gr, T(x - 960 * .62, 1000 - 1010 * .62) @ Sc(.62, .62))
    C.car_fx(dst, x, 1000, .62, t, wheel_rot=x / 24)
    person(dst, "dima", 420, 1150, .75, t, [(0, "rest"), (.5, "present")], [(0, "rest")], "neutral", look=(1, 0), seed=11)
    out = pf.post(dst, i, [(1500, 170, 900, (255, 220, 170), .3)], .9, (1.05, 960, 560), teal=.6)

    def ov(d):
        chip(d, "трейд-ин + накопления", 60, 90, lt / .3, 40, "white")
        k = U(t, a, .8)
        if k > 0:
            card(d, 1300, 360, 620, 260, k)
            tx(d, 1300, 320, "первый взнос", 34, (100, 100, 110), w=700); tx(d, 1300, 395, fmt(504000 * k) + " ₽", 70, GREEN, w=900)
    return overlay(out, ov)


def gauge(d, cx, cy, r, frac, col, label):
    d.arc([cx - r, cy - r, cx + r, cy + r], 180, 360, fill=(220, 222, 228, 255), width=46)
    d.arc([cx - r, cy - r, cx + r, cy + r], 180, 180 + 180 * frac, fill=col + (255,), width=46)
    tx(d, cx, cy - 60, label, 86, col, w=900)


def s_pdn(ep, t, lt, i):  # 15: 64% зарплаты — не одобрено
    a = A(ep, 15, "шестьдесят"); no = A(ep, 15, "С")

    def ov(d):
        head(d, "Сколько зарплаты уйдёт банку", U(t, ep.lines[15]["start"]))
        card(d, 960, 580, 900, 640, U(t, ep.lines[15]["start"] + .2))
        u = U(t, a, 1.)
        gauge(d, 960, 680, 260, .64 * u, RED if u > .7 else AMBER, f"{int(64 * u)}%")
        tx(d, 960, 760, "платёж 44 468 ₽ из 70 000 ₽", 36, (80, 80, 90), w=700)
        k = (t - no) / .3
        if k > 0: d.text((960, 420), "НЕ ОДОБРЕНО", font=font(FONT, int(80 * pop(k)), 900), fill=RED + (255,), anchor="mm", stroke_width=5, stroke_fill=WHITE + (255,))
    return stat_scene(ep, t, lt, i, ov)


def s_nbki(ep, t, lt, i):  # 16: 69% заявок отклонены
    a = A(ep, 16, "отклонили")

    def ov(d):
        head(d, "Заявки на автокредит", U(t, ep.lines[16]["start"]), "сентябрь 2026")
        card(d, 960, 560, 1200, 600, U(t, ep.lines[16]["start"] + .2))
        for k in range(10):
            x, y = 520 + (k % 5) * 220, 420 + (k // 5) * 200; red = k < 7 and t > a + k * .1
            col = RED if red else GREEN
            d.ellipse([x - 32, y - 92, x + 32, y - 28], fill=col + (255,)); d.rounded_rectangle([x - 52, y - 20, x + 52, y + 70], 26, fill=col + (255,))
        u = U(t, a, .8)
        if u > 0: tx(d, 960, 820, f"{int(69 * u)}% — отказ", 76, RED, w=900)
        src(d, "НБКИ")
    return stat_scene(ep, t, lt, i, ov)


def s_salon_wife(ep, t, lt, i):  # 17: Лиля приходит — одобрено
    a = A(ep, 17, "Лиля"); ok = A(ep, 17, "И кредит")
    q0, q1 = A(ep, 17, "А давайте"), A(ep, 17, "Лиля")
    lx, bob = walk(t, a - .3, -200, 330, 2.0)
    dst = salon_base(ep, t, lilya=(lx, bob))
    person(dst, "dima", 640, 1140, .8, t, [(0, "rest"), (ok, "up")], [(0, "rest")], "happy" if t > ok else "neutral", look=(-1, 0) if t > a else (1, 0), seed=11)
    person(dst, "manager", 1360, 1150, .82, t, [(0, "rest"), (q0, "present")], [(0, "rest")], "happy", look=(-1, 0), talk=say(ep, t, q0, q1), seed=12)
    place(dst, lay("fg_salon", fg_salon), np.eye(3))
    out = pf.post(dst, i, [(960, 200, 1100, (255, 250, 240), .2)], .95, (1.03, 960, 560), teal=.4)

    def ov(d):
        bubble(d, "Давайте добавим супругу!", 1240, 300, t - q0, tail=(80, 160), size=44) if t < a + 1 else None
        chip(d, "Лиля · администратор · 55 000 ₽", 60, 90, (t - a) / .3, 40, "white")
        chip(d, "вместе: 125 000 ₽", 60, 172, (t - A(ep, 17, "Вместе")) / .3, 44, "green")
        k = (t - ok) / .3
        if k > 0: d.text((1360, 420), "ОДОБРЕНО", font=font(FONT, int(84 * pop(k)), 900), fill=GREEN + (255,), anchor="mm", stroke_width=5, stroke_fill=WHITE + (255,))
    return overlay(out, ov)


def s_family(ep, t, lt, i):  # 18
    a = A(ep, 18, "семья")

    def ov(d):
        head(d, "Кто на самом деле покупает машину", U(t, ep.lines[18]["start"]))
        card(d, 960, 540, 1300, 420, U(t, ep.lines[18]["start"] + .2))
        for j, (s, col, x) in enumerate((("70 000", INK_, 520), ("+", INK_, 720), ("55 000", INK_, 920), ("=", INK_, 1120), ("125 000", GREEN, 1370))):
            u = U(t, ep.lines[18]["start"] + .4 + j * .35, .3)
            if u > 0: tx(d, x, 520, s, 78, col, w=900, a=255 * u)
        u = U(t, a, .4)
        if u > 0: tx(d, 960, 650, "покупает не человек — покупает семья", 44, RED, w=800, a=255 * u)
    return stat_scene(ep, t, lt, i, ov)


def s_papers(ep, t, lt, i):  # 19: бумаги прилетают на стол
    dst = salon_base(ep, t)
    person(dst, "dima", 640, 1140, .8, t, seed=11, look=(1, .5), expr="worried")
    person(dst, "lilya", 330, 1120, .78, t, seed=21, look=(1, .5))
    person(dst, "manager", 1360, 1150, .82, t, [(0, "present")], [(0, "rest")], "happy", look=(-1, 0), seed=12)
    place(dst, lay("fg_salon", fg_salon), np.eye(3))
    docs = [("Страхование жизни", A(ep, 19, "Страхование")), ("Помощь на дорогах", A(ep, 19, "Карта")), ("Продлённая гарантия", A(ep, 19, "Продлённая"))]
    for j, (_, a) in enumerate(docs):
        u = U(t, a, .5)
        if u > 0:
            x, y = 1300 + (800 - 1300) * u + j * 70, 300 + (760 - 300) * u - j * 8
            pts = np.array([[x - 90, y - 20], [x + 90, y - 26], [x + 92, y + 6], [x - 88, y + 12]], np.int32)
            cv2.fillPoly(dst, [pts], (248, 248, 244), cv2.LINE_AA); cv2.polylines(dst, [pts], True, (60, 60, 60), 2, cv2.LINE_AA)
    out = pf.post(dst, i, [(960, 200, 1100, (255, 250, 240), .2)], .95, (1.04, 960, 560), teal=.4)

    def ov(d):
        for j, (s, a) in enumerate(docs): chip(d, s, 60, 90 + j * 76, (t - a) / .3, 36, "white")
        a = A(ep, 19, "В сумме"); u = U(t, a, .8)
        if u > 0: chip(d, "+" + fmt(160000 * u) + " ₽ в кредит", 960, 960, 1, 52, "red", "c")
        if t > A(ep, 19, "легли"): chip(d, "проценты — 7 лет", 960, 1030, (t - A(ep, 19, "легли")) / .3, 34, "black", "c")
    return overlay(out, ov)


def s_30days(ep, t, lt, i):  # 20
    a = A(ep, 20, "тридцати")

    def ov(d):
        head(d, "О чём молчат в салоне", U(t, ep.lines[20]["start"]))
        card(d, 960, 560, 900, 620, U(t, ep.lines[20]["start"] + .2))
        d.rounded_rectangle([760, 300, 1160, 600], 26, fill=(240, 240, 244, 255)); d.rectangle([760, 300, 1160, 370], fill=RED + (255,))
        u = U(t, a, .8); tx(d, 960, 485, str(max(1, int(30 * u))) if u > 0 else "", 130, INK_, w=900)
        tx(d, 960, 335, "дней", 34, WHITE, w=800)
        if u > .9: tx(d, 960, 700, "можно отказаться от допов и вернуть деньги", 36, GREEN, w=800)
        src(d, "Банк России, ст. 7 закона 353-ФЗ")
    return stat_scene(ep, t, lt, i, ov)


def s_receipt(ep, t, lt, i):  # 21: чек
    rows = [("Машина", "2 519 990 ₽", "Машина"), ("Взнос", "− 504 000 ₽", "Взнос"), ("Допы", "+ 160 000 ₽", "Допы"),
            ("Кредит", "2 175 990 ₽", "Кредит"), ("Ставка (ПСК)", "≈ 17%", "Ставка"), ("Срок", "7 лет", "Срок")]

    def ov(d):
        card(d, 960, 540, 820, 860, U(t, ep.lines[21]["start"]))
        tx(d, 960, 170, "ИТОГ", 46, INK_, w=900)
        for j, (n, v, ph) in enumerate(rows):
            u = U(t, A(ep, 21, ph), .3)
            if u <= 0: continue
            y = 260 + j * 105; bold = n == "Кредит"
            tx(d, 610, y, n, 38, INK_, "lm", 900 if bold else 600, 255 * u); tx(d, 1310, y, v, 40, RED if bold else INK_, "rm", 900, 255 * u)
            d.line([(610, y + 46), (1310, y + 46)], fill=(210, 210, 216, int(255 * u)), width=2)
        src(d, "Банк России (средняя ПСК, июль 2026)")
    return stat_scene(ep, t, lt, i, ov)


def s_payment(ep, t, lt, i):  # 22
    def ov(d):
        u = U(t, ep.lines[22]["start"], .4); card(d, 960, 520, 1000, 420, u)
        s = 1 + .03 * math.sin(t * 6) if t > A(ep, 22, "Запомни") else 1
        tx(d, 960, 470, "44 468 ₽", 150 * s, RED, w=900); tx(d, 960, 600, "в месяц · 84 платежа", 40, (90, 90, 100), w=700)
    return stat_scene(ep, t, lt, i, ov)


def kitchen_base(ep, t):
    dst = bgarr("bg_kitchen", bg_kitchen).copy()
    return dst


ENV = [("Платёж банку", 44468, "Платёж"), ("КАСКО", 5833, "КАСКО"), ("ОСАГО", 764, "ОСАГО"), ("Бензин", 8420, "Бензин"), ("ТО", 2500, "Плановое")]


def s_month(ep, t, lt, i):  # 23: кухня, конверты
    dst = kitchen_base(ep, t)
    person(dst, "dima", 760, 1150, .82, t, [(0, "rest"), (A(ep, 23, "Платёж"), "money")], [(0, "rest")], "worried", look=(1, .6), seed=11)
    person(dst, "lilya", 1450, 1140, .74, t, seed=21, look=(-1, .4))
    place(dst, lay("fg_kitchen", fg_kitchen), np.eye(3))
    for j, (_, _, ph) in enumerate(ENV):  # конверты на столе
        if t > A(ep, 23, ph):
            x = 900 + j * 120; cv2.rectangle(dst, (x, 740), (x + 100, 800), (236, 230, 214), -1); cv2.line(dst, (x, 740), (x + 50, 772), (150, 140, 120), 2, cv2.LINE_AA); cv2.line(dst, (x + 100, 740), (x + 50, 772), (150, 140, 120), 2, cv2.LINE_AA)
    out = pf.post(dst, i, [(900, 120, 900, (255, 220, 160), .35)], .85, (1.03, 960, 560), teal=.5)

    def ov(d):
        if card(d, 380, 420, 600, 560, U(t, ep.lines[23]["start"])):
            tx(d, 380, 190, "машина в месяц", 34, (90, 90, 100), w=700)
            for j, (n, v, ph) in enumerate(ENV):
                u = U(t, A(ep, 23, ph), .3)
                if u <= 0: continue
                y = 260 + j * 80; tx(d, 120, y, n, 34, INK_, "lm", 700, 255 * u); tx(d, 640, y, fmt(v) + " ₽", 36, INK_, "rm", 900, 255 * u)
    return overlay(out, ov)


def s_half(ep, t, lt, i):  # 24: пончик 125 000
    a = A(ep, 24, "половина")

    def ov(d):
        head(d, "Бюджет семьи: 125 000 ₽", U(t, ep.lines[24]["start"]))
        card(d, 960, 580, 1200, 680, U(t, ep.lines[24]["start"] + .2))
        u = U(t, ep.lines[24]["start"] + .4, 1.2)
        d.ellipse([560, 330, 1000, 770], fill=(225, 228, 234, 255))
        d.pieslice([560, 330, 1000, 770], -90, -90 + 360 * .498 * u, fill=RED + (255,))
        d.ellipse([660, 430, 900, 670], fill=WHITE + (255,))
        tx(d, 780, 550, "50%", 64, RED, w=900)
        tx(d, 1080, 470, "машина", 34, (90, 90, 100), "lm", 700); tx(d, 1080, 520, fmt(62235 * u) + " ₽", 52, RED, "lm", 900)
        if t > A(ep, 24, "остаётся"):
            tx(d, 1080, 610, "на всё остальное", 34, (90, 90, 100), "lm", 700); tx(d, 1080, 660, "62 765 ₽", 52, INK_, "lm", 900)
    return stat_scene(ep, t, lt, i, ov)


def s_vacation(ep, t, lt, i):  # 25
    dst = kitchen_base(ep, t)
    person(dst, "lilya", 760, 1140, .82, t, [(0, "rest")], [(0, "money")], "worried", look=(0, .6), seed=21)
    person(dst, "dima", 1380, 1150, .78, t, seed=11, look=(-1, 0), expr="worried")
    place(dst, lay("fg_kitchen", fg_kitchen), np.eye(3))
    out = pf.post(dst, i, [(900, 120, 900, (255, 220, 160), .3)], .82, (1.03, 960, 560), teal=.5)

    def ov(d):
        if card(d, 1500, 330, 520, 260, U(t, ep.lines[25]["start"])):
            tx(d, 1500, 290, "Турция · 7 ночей", 40, INK_, w=800); tx(d, 1500, 360, "перенести?", 36, (100, 100, 110), w=600)
            k = U(t, A(ep, 25, "следующий"), .3)
            if k > 0: d.line([(1270, 250), (1270 + 460 * k, 410)], fill=RED + (255,), width=10)
        chip(d, "подушка безопасности: 0 ₽", 60, 90, (t - A(ep, 25, "Подушка")) / .3, 40, "red")
        chip(d, "поломка · больничный · декрет", 60, 172, (t - A(ep, 25, "Любая")) / .3, 40, "white")
    return overlay(out, ov)


def s_mystery(ep, t, lt, i):  # 26
    def ov(d):
        card(d, 960, 520, 900, 440, U(t, ep.lines[26]["start"]))
        tx(d, 960, 470, "?", 200 * (1 + .04 * math.sin(t * 5)), RED, w=900)
        tx(d, 960, 640, "цифра, которой нет в договоре", 40, (90, 90, 100), w=700)
    return stat_scene(ep, t, lt, i, ov)


def s_five_yard(ep, t, lt, i):  # 27: двор, над машинами номера историй
    dst = C.yard_frame(ep, t, fx={"blue": dict(exhaust=True)})
    out = pf.post(dst, i, [(1500, 170, 900, (255, 220, 170), .3)], .9, (1.05, 960, 640), teal=.6)

    def ov(d):
        for j, x in enumerate((420, 980, 1540)):
            u = (t - ep.lines[27]["start"] - .5 - j * .3) / .3
            if u > 0: d.ellipse([x - 40, 560, x + 40, 640], fill=RED + (255,)); tx(d, x, 600, "?", 50, WHITE, w=900)
        chip(d, "5 историй", 960, 120, lt / .3, 56, "white", "c")
    return overlay(out, ov)


FIVE = [(28, "1", "Семья вместо зарплаты"), (29, "2", "Длинный срок"), (30, "3", "Трейд-ин"), (31, "4", "Помогли родители"), (32, "5", "Ставка от 0%")]


def s_way(ep, t, lt, i):
    li = max(l for l in range(28, 33) if ep.lines[l]["start"] - .05 <= t) if t >= ep.lines[28]["start"] - .05 else 28
    _, n, title = FIVE[li - 28]; t0 = ep.lines[li]["start"]

    def ov(d):
        d.rounded_rectangle([110, 90, 210, 190], 22, fill=RED + (255,)); tx(d, 160, 140, n, 64, WHITE, w=900)
        tx(d, 240, 140, title, 60, WHITE, "lm", 900)
        card(d, 960, 600, 1300, 640, U(t, t0 + .2))
        u = U(t, t0 + .6, 1.)
        if li == 28:
            for j, (s, x) in enumerate((("он 70 000", 640), ("она 55 000", 1280))):
                d.ellipse([x - 60, 360, x + 60, 480], fill=(92, 104, 120, 255) if j == 0 else (176, 92, 116, 255)); d.rounded_rectangle([x - 90, 490, x + 90, 640], 40, fill=(92, 104, 120, 255) if j == 0 else (176, 92, 116, 255))
                tx(d, x, 690, s, 40, INK_, w=800)
            if u > 0: tx(d, 960, 820, "банк видит 125 000 · отвечают оба", 44, RED, w=900, a=255 * u)
        elif li == 29:
            for j, (yrs, tot, col) in enumerate(((3, "≈ 3,0 млн", GREEN), (7, "≈ 4,2 млн", RED))):
                y = 460 + j * 200; w = int(115 * yrs * u)
                d.rounded_rectangle([420, y - 40, 420 + w, y + 40], 20, fill=col + (255,)); tx(d, 400, y, f"{yrs} г.", 40, INK_, "rm", 800)
                if u > .9: tx(d, 440 + w, y, tot, 44, col, "lm", 900)
            tx(d, 960, 830, "машина одна и та же — 2,5 млн", 38, (90, 90, 100), w=700)
        elif li == 30:
            for j, (lab, v, col) in enumerate((("продать самому", 1.0, GREEN), ("оценка в салоне", .85, RED))):
                y = 460 + j * 200; w = int(760 * v * u)
                d.rounded_rectangle([420, y - 40, 420 + w, y + 40], 20, fill=col + (255,)); tx(d, 440, y - 70, lab, 36, INK_, "lm", 700)
            tx(d, 960, 830, "в салоне машину почти всегда оценят дешевле", 36, (90, 90, 100), w=700)
        elif li == 31:
            d.rounded_rectangle([760, 340, 1160, 600], 20, fill=(236, 228, 210, 255)); d.polygon([(760, 340), (960, 480), (1160, 340)], fill=(214, 204, 180, 255))
            tx(d, 960, 650, "деньги на взнос", 40, INK_, w=800)
            if u > 0: tx(d, 960, 820, "часто это накопления родителей на старость", 40, RED, w=800, a=255 * u)
        else:
            d.rounded_rectangle([560, 330, 1360, 560], 26, fill=RED + (255,)); tx(d, 960, 445, "СТАВКА 0%", 96, WHITE, w=900)
            if u > 0:
                for j, s in enumerate(("* при взносе от 40–50%", "* срок 1–2 года", "* со страховками партнёров")):
                    tx(d, 960, 640 + j * 56, s, 34 + 8 * u, INK_, w=700, a=255 * u)
    return stat_scene(ep, t, lt, i, ov)


def s_none(ep, t, lt, i):  # 33
    def ov(d):
        card(d, 960, 520, 1100, 400, U(t, ep.lines[33]["start"]))
        tx(d, 960, 460, "платёж влез в зарплату", 56, INK_, w=900)
        k = U(t, A(ep, 33, "Они"), .4)
        tx(d, 960, 560, "≠ машина стала дешевле", 56, RED, w=900, a=255 * k)
    return stat_scene(ep, t, lt, i, ov)


def s_midbait(ep, t, lt, i):  # 34: Мэд + калькулятор TG
    dst = bgarr("bg_study", B.bg_study).copy()
    go = A(ep, 34, "Ссылка")
    C.mad_at(dst, ep, t, 700, 1.0, [(0, "rest"), (A(ep, 34, "калькулятор"), "present"), (go, "one")])
    out = pf.post(dst, i, [(1285, 420, 700, (255, 200, 130), .35)], .8, (1.0, 900, 520))

    def ov(d):
        u = ease((t - A(ep, 34, "в")) / .45)
        if u > 0:
            x0, y0 = 1920 - 720 * u, 250
            d.rounded_rectangle([x0, y0, x0 + 620, y0 + 430], 28, fill=(250, 250, 248, 255), outline=(30, 30, 30, 255), width=3)
            d.ellipse([x0 + 30, y0 + 30, x0 + 110, y0 + 110], fill=(42, 158, 214, 255))
            tx(d, x0 + 130, y0 + 70, "Калькулятор машины", 34, INK_, "lm", 800)
            for j, (a_, b_) in enumerate((("зарплата", "70 000 ₽"), ("машина", "2 520 000 ₽"), ("реально", "4 239 321 ₽"))):
                y = y0 + 160 + j * 70; tx(d, x0 + 40, y, a_, 30, (100, 100, 110), "lm", 600); tx(d, x0 + 580, y, b_, 34, RED if j == 2 else INK_, "rm", 900)
            d.rounded_rectangle([x0 + 40, y0 + 350, x0 + 580, y0 + 410], 20, fill=(42, 158, 214, 255)); tx(d, x0 + 310, y0 + 380, "ссылка в описании ↓", 32, WHITE, w=800)
        chip(d, "стоп ✋", 60, 90, lt / .25, 56, "red")
    return overlay(out, ov)


def s_3years(ep, t, lt, i):  # 35: три года спустя
    dst = C.yard_frame(ep, t, cars=False); C.leaves(dst, t)
    C.put_car(dst, "white", 1160, 1000, .9)
    person(dst, "dima", 520, 1150, .78, t, [(0, "rest")], [(0, "rest")], "worried", look=(1, 0), seed=11)
    out = pf.post(dst, i, [(1500, 170, 900, (255, 220, 170), .25)], .78, (1.05, 960, 560), teal=.8)

    def ov(d):
        k = lt / .4
        if lt < 2.4:
            a = int(255 * min(1, k) * min(1, (2.4 - lt) / .3)); d.rectangle([0, 440, 1920, 600], fill=(18, 18, 20, int(a * .9))); tx(d, 960, 520, "ТРИ ГОДА СПУСТЯ", 82, WHITE, w=900, a=a)
            return
        if card(d, 1460, 330, 700, 360, 1):
            tx(d, 1460, 220, "Дима уже отдал", 36, (90, 90, 100), w=700)
            u = U(t, A(ep, 35, "Взнос"), 3.5)
            tx(d, 1460, 320, fmt(504000 + 1600848 * U(t, A(ep, 35, "Тридцать"), 2.) + 210000 * U(t, A(ep, 35, "КАСКО"), 1.)) + " ₽", 72, RED, w=900)
            tx(d, 1460, 410, "взнос + 36 платежей + КАСКО", 30, (110, 110, 120), w=600)
    return overlay(out, ov)


def s_used(ep, t, lt, i):  # 36: сколько стоит машина сейчас
    a = A(ep, 36, "Трёхлетние"); b = A(ep, 36, "Значит")

    def ov(d):
        head(d, "Сколько стоит машина через 3 года", U(t, ep.lines[36]["start"]))
        for j, (yr, pr) in enumerate((("2023 · 78 тыс. км", "1 874 000 ₽"), ("2023 · 82 тыс. км", "1 600 000 ₽"), ("2023 · 73 тыс. км", "1 580 000 ₽"))):
            u = U(t, a + j * .3, .4)
            if card(d, 520 + j * 440, 420, 400, 260, u):
                d.rounded_rectangle([340 + j * 440, 310, 700 + j * 440, 400], 14, fill=(220, 224, 232, 255)); tx(d, 520 + j * 440, 355, "кроссовер", 28, (110, 110, 120), w=600)
                tx(d, 520 + j * 440, 445, yr, 26, (90, 90, 100), w=600); tx(d, 520 + j * 440, 500, pr, 40, INK_, w=900)
        u = U(t, a + 1.2, .5)
        if u > 0: chip(d, "−30…40% от новой", 960, 660, u, 50, "red", "c")
        k = U(t, b, .8)
        if card(d, 960, 860, 820, 200, k): tx(d, 960, 860, "Coolray Димы ≈ " + fmt(1600000 * k) + " ₽", 54, INK_, w=900)
        src(d, "объявления дилера «Фаворит Моторс»")
    return stat_scene(ep, t, lt, i, ov)


def s_equal(ep, t, lt, i):  # 37: машина = долг
    a = A(ep, 37, "Миллион"); b = A(ep, 37, "Машина")

    def ov(d):
        head(d, "Машина vs долг банку", U(t, ep.lines[37]["start"]))
        card(d, 960, 580, 1100, 680, U(t, ep.lines[37]["start"] + .2))
        base = 840
        for j, (lab, val, a_, col) in enumerate((("стоит машина", 1600000, ep.lines[37]["start"] + .3, (90, 130, 200)), ("долг банку", 1541086, a, RED))):
            u = U(t, a_, .9)
            if u <= 0: continue
            hp = int(val / 1800000 * 420 * u); bx = 600 + j * 440
            d.rounded_rectangle([bx, base - hp, bx + 280, base], 14, fill=col + (255,))
            tx(d, bx + 140, base - hp - 40, fmt(val * u), 52, INK_, w=900); tx(d, bx + 140, base + 32, lab, 32, (70, 70, 80), w=700)
        k = (t - b) / .35
        if k > 0: d.text((960, 340), "≈ 0 ₽ в собственности", font=font(FONT, int(70 * pop(k)), 900), fill=RED + (255,), anchor="mm")
    return stat_scene(ep, t, lt, i, ov)


def s_cross(ep, t, lt, i):  # 38: график — машина дешевеет быстрее
    def val(y): return 2519990 * (1 - .37 * min(y, 3) / 3) * (1 - .1 * max(0, y - 3)) if y > 0 else 2519990
    def ov(d):
        head(d, "Машина дешевеет быстрее, чем гасится долг", U(t, ep.lines[38]["start"]))
        card(d, 960, 590, 1400, 760, U(t, ep.lines[38]["start"] + .2))
        x0, x1, y0, y1 = 360, 1560, 880, 330
        d.line([(x0, y0), (x1, y0)], fill=INK_ + (255,), width=3); d.line([(x0, y0), (x0, y1)], fill=INK_ + (255,), width=3)
        for yr in range(8): tx(d, x0 + (x1 - x0) * yr / 7, y0 + 30, f"{yr} г.", 26, (90, 90, 100), w=600)
        u = U(t, ep.lines[38]["start"] + .5, 4.)
        for fn, col, lab in ((val, (90, 130, 200), "стоимость машины"), (_bal, RED, "долг банку")):
            pts = []
            for k in range(0, int(84 * u) + 1):
                yv = fn(k / 12); pts.append((x0 + (x1 - x0) * k / 84, y0 - (y0 - y1) * yv / 2600000))
            if len(pts) > 1: d.line(pts, fill=col + (255,), width=8, joint="curve")
            if pts: tx(d, pts[-1][0] + 10, pts[-1][1] - 30, lab, 28, col, "lm", 800)
    return stat_scene(ep, t, lt, i, ov)


def _bal(y):
    P_, r, n = 2175990, .17 / 12, 84; Am = P_ * r / (1 - (1 + r) ** -n); k = y * 12
    return max(0., P_ * (1 + r) ** k - Am * ((1 + r) ** k - 1) / r)


def s_5years(ep, t, lt, i):  # 39
    rows = [("отдал за 5 лет", 3522086, "отдал", RED), ("ещё должен", 899395, "должен", RED), ("стоит машина", 1200000, "машина", (90, 130, 200))]

    def ov(d):
        head(d, "Пять лет спустя", U(t, ep.lines[39]["start"]))
        card(d, 960, 470, 1000, 480, U(t, ep.lines[39]["start"] + .2))
        for j, (n, v, ph, col) in enumerate(rows):
            u = U(t, A(ep, 39, ph), .8)
            if u <= 0: continue
            y = 330 + j * 110; tx(d, 520, y, n, 40, INK_, "lm", 700); tx(d, 1400, y, fmt(v * u) + " ₽", 52, col, "rm", 900)
        k = U(t, A(ep, 39, "А к концу"), .6)
        if card(d, 960, 860, 1100, 210, k):
            tx(d, 960, 825, "машина за 2 520 000 ₽ обойдётся в", 34, (90, 90, 100), w=700); tx(d, 960, 895, fmt(4239321 * k) + " ₽", 64, RED, w=900)
    return stat_scene(ep, t, lt, i, ov)


def s_rustam(ep, t, lt, i):  # 40: Рустам идёт к своей «Гранте», машет
    dst = C.yard_frame(ep, t, cars=False); C.leaves(dst, t)
    C.put_car(dst, "white", 1500, 1000, .62)
    gr = L_granta(); place(dst, gr, T(760 - 960 * .62, 1000 - 1010 * .62) @ Sc(.62, .62))
    x, bob = walk(t, ep.lines[40]["start"], 2200, 1180, 3.0)
    person(dst, "rustam", x, 1150 + bob, .76, t, [(0, "rest"), (ep.lines[40]["start"] + 3.1, "up"), (ep.lines[40]["start"] + 4.4, "rest")], [(0, "rest")], "happy", look=(0, 0), seed=31)
    out = pf.post(dst, i, [(1500, 170, 900, (255, 220, 170), .35)], .92, (1.05, 960, 560), teal=.6)

    def ov(d):
        chip(d, "Рустам, сосед", 60, 90, (t - A(ep, 40, "Это")) / .3, 50, "black")
        chip(d, "тоже 70 000 ₽ · тоже «Гранта» · тоже 504 000 ₽", 60, 172, (t - A(ep, 40, "тоже")) / .3, 38, "white")
    return overlay(out, ov)


def s_jar(ep, t, lt, i):  # 41: каждый месяц — в копилку
    t0 = ep.lines[41]["start"]

    def ov(d):
        head(d, "Каждый месяц: 50 301 ₽ — не банку, а себе", U(t, t0))
        card(d, 960, 600, 1200, 660, U(t, t0 + .2))
        m = int(min(60, max(0, (t - t0 - .5) * 4)))
        d.rounded_rectangle([760, 340, 1160, 860], 50, fill=(220, 236, 244, 255), outline=(120, 150, 170, 255), width=6)
        h = int(480 * m / 60); d.rounded_rectangle([780, 840 - h, 1140, 840], 40, fill=GREEN + (255,))
        tx(d, 1320, 520, f"месяц {m}", 44, INK_, "lm", 800); tx(d, 1320, 590, fmt(504000 + 50301 * m) + " ₽", 48, GREEN, "lm", 900)
        tx(d, 1320, 650, "вложено", 30, (100, 100, 110), "lm", 600)
        if (t - t0) % .25 < .12 and m < 60: d.ellipse([930, 290, 990, 350], fill=AMBER + (255,))
    return stat_scene(ep, t, lt, i, ov)


def s_rates(ep, t, lt, i):  # 42
    a = A(ep, 42, "Но")

    def ov(d):
        head(d, "Куда: вклады и облигации", U(t, ep.lines[42]["start"]))
        for j, (lab, v, col, a_) in enumerate((("ставки сейчас (топ-10 банков)", "≈ 13%", GREEN, ep.lines[42]["start"] + .8), ("считаем осторожно", "10%", AMBER, a))):
            u = U(t, a_, .4)
            if card(d, 620 + j * 680, 540, 600, 360, u): tx(d, 620 + j * 680, 470, lab, 32, (90, 90, 100), w=700); tx(d, 620 + j * 680, 580, v, 120, col, w=900)
        src(d, "Банк России, октябрь 2026")
    return stat_scene(ep, t, lt, i, ov)


def s_compare(ep, t, lt, i):  # 43
    a, b = A(ep, 43, "Через"), A(ep, 43, "У Димы")

    def ov(d):
        head(d, "Через пять лет", U(t, ep.lines[43]["start"]))
        for j, (nm, lines_, col, a_) in enumerate((("Рустам", [("на счёте", 4724000)], GREEN, a), ("Дима", [("машина стоит", 1200000), ("долг банку", -899395)], RED, b))):
            u = U(t, a_, .5); cx = 620 + j * 680
            if not card(d, cx, 560, 600, 560, u): continue
            tx(d, cx, 340, nm, 56, col, w=900)
            for k, (lab, v) in enumerate(lines_):
                tx(d, cx, 450 + k * 150, lab, 32, (90, 90, 100), w=700); tx(d, cx, 510 + k * 150, ("−" if v < 0 else "") + fmt(abs(v) * u) + " ₽", 60, INK_ if v > 0 else RED, w=900)
    return stat_scene(ep, t, lt, i, ov)


def s_cash(ep, t, lt, i):  # 44: Рустам у нового Coolray, наличные
    dst = C.yard_frame(ep, t, cars=False); C.leaves(dst, t)
    C.put_car(dst, "white", 1150, 1000, .95); C.car_fx(dst, 1150, 1000, .95, t, glint=(lt % 3) / 1.2, blink=lt - .6)
    person(dst, "rustam", 460, 1150, .78, t, [(0, "rest"), (.8, "present")], [(0, "thumb")], "happy", look=(1, 0), seed=31)
    out = pf.post(dst, i, [(1500, 170, 900, (255, 220, 170), .35)], .92, (1.04, 960, 560), teal=.6)

    def ov(d):
        chip(d, "за наличные · без процентов · без допов", 60, 90, lt / .3, 40, "white")
        k = U(t, A(ep, 44, "И"), .8)
        if k > 0: chip(d, "+ ещё ~" + fmt(2200000 * k) + " ₽ останется", 960, 960, 1, 52, "green", "c")
    return overlay(out, ov)


def s_neighbors(ep, t, lt, i):  # 45
    dst = C.yard_frame(ep, t, cars=False); C.leaves(dst, t)
    C.put_car(dst, "white", 960, 1000, .62)
    person(dst, "dima", 620, 1150, .78, t, seed=11, look=(1, 0), expr="worried")
    person(dst, "rustam", 1300, 1150, .78, t, [(0, "rest")], [(0, "rest")], "happy", look=(-1, 0), seed=31)
    out = pf.post(dst, i, [(1500, 170, 900, (255, 220, 170), .35)], .9, (1.0 + .04 * ease(lt / 5), 960, 560), teal=.6)

    def ov(d):
        chip(d, "одинаковая зарплата · один двор", 960, 120, lt / .3, 46, "white", "c")
        k = (t - A(ep, 45, "Разница")) / .3
        if k > 0: d.text((960, 960), "разница — кто посчитал", font=font(FONT, int(80 * pop(k)), 900), fill=WHITE + (255,), anchor="mm", stroke_width=6, stroke_fill=INK_ + (255,))
    return overlay(out, ov)


def s_rules(ep, t, lt, i):  # 46: Мэд + 3 правила
    dst = bgarr("bg_study", B.bg_study).copy()
    C.mad_at(dst, ep, t, 1500, .95, [(0, "rest"), (A(ep, 46, "Взнос"), "one"), (A(ep, 46, "Срок"), "present"), (A(ep, 46, "И все"), "up")])
    out = pf.post(dst, i, [(1285, 420, 700, (255, 200, 130), .35)], .75, (1.0, 960, 540))

    def ov(d):
        for j, (s, ph) in enumerate((("взнос — как можно больше", "Взнос"), ("срок — как можно короче", "Срок"), ("машина ≤ 20% дохода семьи", "И все"))):
            u = U(t, A(ep, 46, ph), .35)
            if card(d, 560, 330 + j * 190, 860, 150, u):
                d.rounded_rectangle([160, 290 + j * 190, 240, 370 + j * 190], 18, fill=GREEN + (255,)); tx(d, 200, 330 + j * 190, str(j + 1), 48, WHITE, w=900)
                tx(d, 270, 330 + j * 190, s, 42, INK_, "lm", 800)
        if t < A(ep, 46, "Взнос"): chip(d, "машина — не зло", 60, 90, lt / .3, 48, "white")
    return overlay(out, ov)


def s_disclaimer(ep, t, lt, i):  # 47
    def ov(d):
        card(d, 960, 520, 1200, 300, U(t, ep.lines[47]["start"]))
        tx(d, 960, 490, "не инвестиционная рекомендация", 52, INK_, w=900); tx(d, 960, 570, "просто арифметика", 40, (100, 100, 110), w=700)
    return stat_scene(ep, t, lt, i, ov)


def s_end(ep, t, lt, i):  # 48: тот же двор, вопрос, подписка
    dst = C.yard_frame(ep, t, fx={"blue": dict(exhaust=True)})
    q = A(ep, 48, "А ты")
    if t > q: C.mad_at(dst, ep, t, 1500, .8, [(0, "rest"), (q, "present"), (A(ep, 48, "И подписывайся"), "thumb")])
    out = pf.post(dst, i, [(1500, 170, 900, (255, 220, 170), .35)], .9, (1.25 - .25 * ease(lt / 6), 960, 600), teal=.6)

    def ov(d):
        if t > q: chip(d, "А ты бы взял? Или ты — Рустам?", 60, 90, (t - q) / .3, 46, "black")
        k = U(t, A(ep, 48, "Пиши"), .3)
        if k > 0: chip(d, "пиши в комментариях ↓", 60, 172, k, 40, "white")
        k = U(t, A(ep, 48, "И подписывайся"), .3)
        if k > 0: chip(d, "подписаться · следующее видео: ипотека на 30 лет", 960, 980, k, 40, "red", "c")
    return overlay(out, ov)


SCENES = {"yard": s_yard, "park": C.s_park, "calc": s_calc, "three": s_three, "bait": s_bait, "salary": s_salary, "prices": s_prices,
          "credit63": s_credit63, "bankno": s_bank_no, "remember": s_remember, "dima": s_dima_intro, "salonq": s_salon_q, "subscr": s_subscr,
          "tradein": s_tradein, "pdn": s_pdn, "nbki": s_nbki, "wife": s_salon_wife, "family": s_family, "papers": s_papers, "days30": s_30days,
          "receipt": s_receipt, "payment": s_payment, "month": s_month, "half": s_half, "vacation": s_vacation, "mystery": s_mystery,
          "fiveyard": s_five_yard, "way": s_way, "none": s_none, "midbait": s_midbait, "y3": s_3years, "used": s_used, "equal": s_equal,
          "cross": s_cross, "y5": s_5years, "rustam": s_rustam, "jar": s_jar, "rates": s_rates, "compare": s_compare, "cash": s_cash,
          "neighbors": s_neighbors, "rules": s_rules, "disclaimer": s_disclaimer, "end": s_end}


def frame(ep, i):
    t = i / F.FPS
    t0, name, kw = ep.shot(t)
    out = SCENES[name](ep, t, t - t0, i)
    if t - t0 < .18 and t0 > 0:
        k = int(80 * (1 - (t - t0) / .18)) | 1; out = cv2.blur(np.asarray(out), (k, 1))
    out = np.array(out)
    if getattr(ep.m, "PROGRESS", None): out = F.progress(out, ep, t)
    return out


F.frame = frame
C.F.frame = frame

if __name__ == "__main__":
    cmd, ep = sys.argv[1], sys.argv[2].rstrip("/")
    if cmd == "render": F.render(ep, sys.argv[3])
    elif cmd == "still":
        e = F.Ep(ep); cv2.imwrite(sys.argv[4], cv2.cvtColor(frame(e, int(float(sys.argv[3]) * F.FPS)), cv2.COLOR_RGB2BGR)); print(sys.argv[4])
