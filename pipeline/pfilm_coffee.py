"""long04 «Почему кофейню с прибылью 250 000 продают за 3 миллиона?» — монтаж на весь ролик.
Движок кадров/звука — из pfilm_rich90 (тайминги от слов, статичная камера, без наездов); здесь свой монтажный лист.
Фоны: кофейня «Зерно» тает вместе со счётчиком (dream→day→evening→night), цифры — на 4 разных фонах по смыслу.

    python3 pipeline/pfilm_coffee.py render episodes/long04_coffee out.mp4 [от_с до_с]
    python3 pipeline/pfilm_coffee.py sheet  episodes/long04_coffee /tmp/sheet.jpg
    python3 pipeline/pfilm_coffee.py still  episodes/long04_coffee 12.5,40 /tmp/s.jpg
"""
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import flat16 as F
import pfilm as pf
import pfilm_cars as C
import pfilm_bros as B
import pfilm_minute as M
import pfilm_rich90 as RR
import bg2
import bg_coffee as BG
from pfilm import W, H, ease, pop, font, FONT, chip, bubble, overlay
from pfilm_minute import kin, icon, strike, stamp, shake, tx, U, man

A = RR.A
GREEN, RED, AMBER, INK, WHITE, YEL = (46, 170, 96), (226, 52, 44), (240, 170, 40), (24, 26, 32), (250, 249, 246), (255, 214, 64)
SOFT = (200, 214, 236)
CHALK, CHALK_Y, CHALK_R = (238, 238, 230), (250, 226, 130), (240, 120, 110)
PEN, PEN_R = (30, 50, 120), (200, 40, 40)
HANDF = BG.HAND; MONO = BG.MONO
fmt = RR.fmt
_ARR = {}


def arr(name, fn):
    if name not in _ARR: _ARR[name] = np.asarray(fn().convert("RGB")).astype(np.float32)
    return _ARR[name]


# ---------------- окружения ----------------
CAFE_LIGHT = {"dream": [(1240, 380, 700, (255, 220, 160), .35)], "day": [(1240, 380, 600, (255, 236, 200), .15)],
              "evening": [(1680, 380, 520, (255, 200, 140), .25)], "night": [(350, 300, 700, (140, 170, 255), .2)]}


def cafe(state, t, people=(), dark=1.):
    dst = arr("cafe_" + state, lambda: BG.cafe_layer(state)).copy()
    for fn in people: fn(dst)
    return pf.post(dst, 0, CAFE_LIGHT[state], .95 * dark, (1., 960, 540), teal=.15)


def place_bg(name, fn, t, people=(), lights=(), dark=.95, teal=.2):
    dst = arr(name, fn).copy()
    for p_ in people: p_(dst)
    return pf.post(dst, 0, list(lights), dark, (1., 960, 540), teal=teal)


def kitchen(t, people=(), night=False):
    dst = M.arr("kitchen", bg2.kitchen_bg)[..., :3].copy()
    if night: dst *= np.array((.42, .46, .62), np.float32)
    for p_ in people: p_(dst)
    lights = [(960, 700, 520, (170, 210, 255), .35)] if night else [(960, 260, 800, (255, 226, 170), .3)]
    return pf.post(dst, 0, lights, .95, (1., 960, 540), teal=.35)


STAT = {"chalk": BG.stat_chalk, "receipt": BG.stat_receipt, "notebook": BG.stat_notebook, "city": BG.stat_city}


def statbg(kind):
    return pf.post(arr("stat_" + kind, STAT[kind]).copy(), 0, (), 1., (1., 960, 540), teal=.08)


def mad(ep, t, plan="close", seq=(), expr="neutral", cx=700, bg="study"):
    """Мэд в кабинете: plan = far (во весь рост) / mid (по колено) / close (по пояс)."""
    dst = C.bgarr("bg_study", B.bg_study).copy()
    h, floor = {"far": (880, 1010), "mid": (1180, 1410), "close": (1350, 1640)}[plan]
    C.draw_mad(dst, ep, t, cx, floor, h, seq, expr)
    return pf.post(dst, 0, [(300, 560, 700, (255, 210, 140), .3)], .85, (1., 960, 540))


def rust(x, y, s, t, R=(), expr="neutral", look=(0, 0), talk=0.): return man("rustam", x, y, s, t, R, (), expr, look, talk, 31)
def artem(x, y, s, t, R=(), expr="happy", look=(0, 0), talk=0.): return man("artem", x, y, s, t, R, (), expr, look, talk, 41)


# ---------------- общие элементы ----------------
def hand(d, s, x, y, t, t0, size, col=CHALK, anchor="mm", font_path=HANDF):
    """надпись «пишется»: проявляется слева направо за ~0.35 с."""
    u = (t - t0) / .35
    if u <= 0: return
    f = font(font_path, int(size), 700) if font_path != HANDF else _hf(size)
    if u >= 1: d.text((x, y), s, font=f, fill=tuple(col) + (255,), anchor=anchor); return
    lay = Image.new("RGBA", d._image.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).text((x, y), s, font=f, fill=tuple(col) + (255,), anchor=anchor)
    bb = lay.getbbox()
    if not bb: return
    cut = int(bb[0] + (bb[2] - bb[0]) * ease(u))
    a = np.asarray(lay).copy(); a[:, cut:, 3] = 0; d._image.alpha_composite(Image.fromarray(a))


_HF = {}


def _hf(size):
    from PIL import ImageFont
    if size not in _HF: _HF[size] = ImageFont.truetype(HANDF, int(size))
    return _HF[size]


def chalk_line(d, x0, y0, x1, y1, t, t0, col=CHALK_R, w=10):
    u = ease((t - t0) / .3)
    if u <= 0: return
    d.line([(x0, y0), (x0 + (x1 - x0) * u, y0 + (y1 - y0) * u)], fill=tuple(col) + (255,), width=w)


def ring(d, cx, cy, rx, ry, t, t0, col=CHALK_Y, w=6):
    u = ease((t - t0) / .4)
    if u <= 0: return
    d.arc([cx - rx, cy - ry, cx + rx, cy + ry], -100, -100 + 360 * u, fill=tuple(col) + (255,), width=w)


def badge(d, val, t, t_new=None, old=None, x=1690, y=86):
    """сквозной счётчик прибыли в углу кадров кофейни."""
    show_old = t_new is not None and t < t_new + .5
    d.rounded_rectangle([x - 210, y - 52, x + 210, y + 52], 18, fill=(18, 18, 22, 230), outline=(255, 214, 64, 255), width=4)
    tx(d, x, y - 26, "прибыль в месяц", 22, (200, 200, 200), w=600)
    if t_new is not None and t >= t_new and old is not None and t < t_new + .5:
        f = font(FONT, 46, 900); s = fmt(old) + " ₽"; w = f.getlength(s)
        tx(d, x, y + 14, s, 46, (150, 150, 150), w=900)
        strike(d, x - w / 2, x + w / 2, y + 14, t, t_new, RED, 6)
        return
    v = val if (t_new is None or t >= t_new) else old
    sx, sy = shake(t, t_new, 6, .3) if t_new is not None else (0, 0)
    tx(d, x + sx, y + 14 + sy, (fmt(v) if v >= 0 else "−" + fmt(-v)) + " ₽", 46, YEL if v > 0 else RED, w=900)


def src(d, s, dark_bg=True): tx(d, 960, 1046, "источник: " + s, 22, (190, 196, 210) if dark_bg else (90, 90, 90), w=600)


def listing(d, cx, cy, u, price="3 000 000 ₽", reduced=False):
    """объявление о продаже кофейни в телефоне."""
    if u <= 0: return
    k = ease(min(1, u)); cy = cy + (1 - k) * 700; w, h = 560, 900
    d.rounded_rectangle([cx - w / 2 - 16, cy - h / 2 - 16, cx + w / 2 + 16, cy + h / 2 + 16], 64, fill=(22, 24, 30, 255))
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], 50, fill=(246, 247, 250, 255))
    d.rounded_rectangle([cx - w / 2 + 30, cy - h / 2 + 60, cx + w / 2 - 30, cy - h / 2 + 340], 26, fill=(196, 140, 90, 255))
    icon(d, "Hot beverage", cx, cy - h / 2 + 200, 200)
    tx(d, cx - w / 2 + 40, cy - h / 2 + 390, "Продаётся кофейня", 40, INK, "lm", 900)
    tx(d, cx - w / 2 + 40, cy - h / 2 + 440, "готовый бизнес · центр", 26, (120, 120, 130), "lm", 600)
    rows = (("Прибыль", "250 000 ₽/мес"), ("Окупаемость", "12 мес"))
    for j, (a, b) in enumerate(rows):
        y = cy - h / 2 + 520 + j * 80
        d.rounded_rectangle([cx - w / 2 + 28, y - 34, cx + w / 2 - 28, y + 34], 18, fill=(255, 255, 255, 255), outline=(226, 228, 234, 255), width=2)
        tx(d, cx - w / 2 + 50, y, a, 30, INK, "lm", 700); tx(d, cx + w / 2 - 50, y, b, 30, GREEN, "rm", 900)
    y = cy + h / 2 - 110
    if reduced:
        tx(d, cx, y - 56, "Цена снижена!", 32, RED, w=900)
    tx(d, cx, y, price, 60, INK, w=900)


def table_card(d, cx, cy, u, rows, title="Таблица Артёма", hl=None):
    if u <= 0: return
    k = ease(min(1, u)); w, h = 720, 120 + 76 * len(rows)
    RR.Z.card(d, cx, cy, w, h, u)
    tx(d, cx - w / 2 + 44, cy - h / 2 + 56, title, 36, INK, "lm", 900)
    for j, (a, b, col) in enumerate(rows):
        y = cy - h / 2 + 130 + j * 76
        if hl is not None and j == hl: d.rounded_rectangle([cx - w / 2 + 20, y - 32, cx + w / 2 - 20, y + 32], 12, fill=(255, 236, 150, 255))
        tx(d, cx - w / 2 + 44, y, a, 34, INK, "lm", 700); tx(d, cx + w / 2 - 44, y, b, 34, col, "rm", 900)


# ================= ХУК (v2: Мэд в кофейне, тёплый свет, без синего фона) =================
def mad_cafe(ep, t, state="dream", plan="mid", seq=(), expr="neutral", cx=560, extra=()):
    dst = arr("cafe_" + state, lambda: BG.cafe_layer(state)).copy()
    for fn in extra: fn(dst)
    h, floor = {"far": (900, 1030), "mid": (1180, 1410), "close": (1350, 1640)}[plan]
    C.draw_mad(dst, ep, t, cx, floor, h, seq, expr)
    return pf.post(dst, 0, CAFE_LIGHT[state] + [(cx, 300, 600, (255, 220, 170), .2)], .95, (1., 960, 540), teal=.12)


def price_tag(d, x, y, s, t, t0, col=(255, 236, 150)):
    """бирка на верёвочке, качается и затухает."""
    if t < t0: return
    u = t - t0; ang = 9 * math.exp(-u * 1.6) * math.sin(u * 6)
    drop = (1 - ease(min(1, u / .35))) * -260
    f = font(FONT, 70, 900); w = f.getlength(s)
    lay = Image.new("RGBA", (int(w + 140), 420), (0, 0, 0, 0)); dd = ImageDraw.Draw(lay)
    cx = lay.width / 2
    dd.line([(cx, 0), (cx, 250)], fill=(40, 30, 24, 255), width=4)
    dd.rounded_rectangle([20, 250, lay.width - 20, 400], 22, fill=col + (255,), outline=(30, 30, 30, 255), width=5)
    dd.ellipse([cx - 10, 262, cx + 10, 282], fill=(30, 30, 30, 255))
    dd.text((cx, 340), s, font=f, fill=(24, 24, 28, 255), anchor="mm")
    lay = lay.rotate(ang, Image.BICUBIC, center=(cx, 0))
    d._image.alpha_composite(lay, (int(x - cx), int(y + drop)))


def glass(d, x0, y0, x1, y1, a=170):
    d.rounded_rectangle([x0, y0, x1, y1], 30, fill=(20, 16, 14, a), outline=(255, 214, 140, 200), width=3)


def s_hook_price(ep, t, lt, kw):
    li = 0
    img = mad_cafe(ep, t, "dream", "mid", [(0, "rest"), (A(ep, li, "приносит"), "present"), (A(ep, li, "продаётся"), "open")], "happy", 520)

    def f(d):
        a = A(ep, li, "двести")
        if t > a - .1: glass(d, 960, 200, 1820, 520, int(170 * U(t, a - .1, .3)))
        kin(d, "+250 000 ₽", 1390, 330, t, a, 130, YEL, stroke=INK)
        kin(d, "каждый месяц", 1390, 450, t, A(ep, li, "месяц"), 50, WHITE)
        price_tag(d, 1390, 470, "3 000 000 ₽", t, A(ep, li, "три"))
    return overlay(img, f)


def s_hook_payback(ep, t, lt, kw):
    li = 1
    img = mad_cafe(ep, t, "dream", "close", [(0, "present"), (A(ep, li, "чистая"), "up")], "happy", 520)

    def f(d):
        glass(d, 1000, 140, 1840, 900, int(180 * U(t, A(ep, li, "Получается") - .2, .3)))
        hand(d, "3 000 000 ÷ 250 000", 1420, 250, t, A(ep, li, "Получается"), 64, (255, 240, 210))
        hand(d, "= 12 месяцев", 1420, 380, t, A(ep, li, "год"), 96, YEL)
        k = (t - A(ep, li, "чистая")) / .3
        if k > 0: icon(d, "Money bag", 1420, 590, 200 * pop(min(1, k)))
        kin(d, "дальше — чистая прибыль", 1420, 740, t, A(ep, li, "чистая"), 46, WHITE)
        stamp(d, "НАВСЕГДА", GREEN, 1420, 830, t, A(ep, li, "Навсегда"), 76)
    return overlay(img, f)


def s_hook_why(ep, t, lt, kw):
    li = 2; a_m = A(ep, li, "машина")
    img = mad_cafe(ep, t, "dream", "mid", [(0, "open"), (a_m, "present"), (A(ep, li, "продал"), "shrug")], "doubt", 520,
                   [artem(1500, 1140, .66, t, [(0, "rest")], "happy", (-1, 0))])

    def f(d):
        badge(d, 250000, t)
        kin(d, "ТОГДА ПОЧЕМУ", 1100, 200, t, A(ep, li, "Тогда"), 80, WHITE)
        kin(d, "ЕЁ ПРОДАЮТ?", 1100, 310, t, A(ep, li, "почему"), 110, YEL, stroke=INK)
        k = (t - a_m) / .3
        if k > 0: icon(d, "Money with wings", 1000, 600, 200 * pop(min(1, k)))
        chip(d, "печатает ¼ миллиона в месяц", 1100, 760, (t - A(ep, li, "четверть")) / .25, 40, "green", "c")
        bubble(d, "ты бы продал?", 760, 520, (t - A(ep, li, "ты бы")) / .3, (-120, 140), 44)
    return overlay(img, f)


def s_hook_split(ep, t, lt, kw):
    """тизер: кофейня сейчас и в конце ролика — шторка ползёт по слову «на самом деле»."""
    li = 3
    A0 = cafe("dream", t, [artem(1320, 1140, .74, t, [(0, "rest")], "happy")])
    B0 = cafe("night", t)
    a = A(ep, li, "самом"); u = ease((t - a + .3) / 1.0)
    x = int(W * (1 - .5 * u)) if t > a - .3 else W
    img = A0.copy(); img[:, x:] = B0[:, x:]
    if x < W: img[:, max(0, x - 3):x + 3] = (255, 214, 64)

    def f(d):
        chip(d, "сделка шаг за шагом", 60, 90, (t - A(ep, li, "Шаг")) / .25, 46, "white")
        kin(d, "ОБЪЯВЛЕНИЕ", 480, 950, t, A(ep, li, "Сегодня"), 56, WHITE)
        if t > a - .3:
            kin(d, "НА САМОМ ДЕЛЕ", 1440, 950, t, a, 56, YEL)
            kin(d, "?", 1440, 480, t, a + .4, 260, YEL, stroke=INK)
    return overlay(img, f)


# ================= ТГ-БАЙТ ① =================
def s_bait(ep, t, lt, kw):
    li0 = 4; a_tg = A(ep, 5, "Telegram"); a_link = A(ep, 6)
    img = mad(ep, t, "close", [(0, "present"), (a_tg, "rest"), (a_link, "point")], "happy", 620)

    def f(d):
        chip(d, "Мэд Инвестор", 60, 90, lt / .3, 50, "black")
        chip(d, "учу считать деньги так, чтобы богатеть", 60, 172, (t - A(ep, li0, "учу")) / .3, 40, "white")
        sh = 8 * math.sin((t - a_link) * 40) * max(0, 1 - (t - a_link) / .4) if t > a_link else 0
        RR.tg_card(d, 1450 + sh, 470, (t - a_tg) / .45, 1.25)
        for j, (w, ph) in enumerate((("сколько откладываю", "откладываю"), ("во что вкладываю", "вкладываю"), ("что вышло", "вышло"))):
            chip(d, w, 1140, 760 + j * 70, (t - A(ep, 5, ph)) / .25, 36, "green" if j == 2 else "white")
        if t > a_link: chip(d, "ссылка — первой строкой в описании ↓", 1450, 990, (t - a_link) / .3, 40, "red", "c")
    return overlay(img, f)


# ================= ГЛАВА 1. Покупатель =================
def s_rustam(ep, t, lt, kw):
    li = 7; img = kitchen(t, [rust(760, 1150, .86, t, [(0, "rest"), (A(ep, li, "полтора"), "present")], "neutral")])

    def f(d):
        kin(d, "РУСТАМ, 41", 1160, 150, t, A(ep, li, "Рустама"), 84, YEL, anchor="lm")
        kin(d, "инженер с завода", 1160, 240, t, A(ep, li, "Инженер"), 50, WHITE, anchor="lm")
        kin(d, "9 лет × 15% зарплаты", 1160, 330, t, A(ep, li, "девять"), 46, SOFT, anchor="lm")
        RR.tag(d, 1400, 480, "1 500 000 ₽", U(t, A(ep, li, "полтора"), .3), (255, 236, 150), size=64)
        chip(d, "помнишь? ролик про 90% россиян", 60, 1000, (t - A(ep, li, "Помнишь")) / .3, 32, "black")
    return overlay(img, f)


def s_deposit(ep, t, lt, kw):
    li = 8; img = kitchen(t); img = (cv2.GaussianBlur(img, (0, 0), 12) * .6).astype(np.uint8)

    def f(d):
        k = ease(lt / .45); cy = 600 + (1 - k) * 600
        M.phone(d, 620, cy, 600, 860, [("Вклад", "1 500 000 ₽"), ("Ставка", "16%")], None, 0., title="Банк")
        chip(d, "«просто лежат»", 1000, 300, (t - A(ep, li, "просто")) / .3, 50, "white")
        bubble(d, "нормальные люди бизнес покупают", 1360, 620, (t - A(ep, li, "нормальные")) / .3, (-160, 120), 38)
        chip(d, "друг", 1180, 470, (t - A(ep, li, "Друг")) / .25, 34, "black")
    return overlay(img, f)


def s_ad(ep, t, lt, kw):
    li = 9; img = kitchen(t); img = (cv2.GaussianBlur(img, (0, 0), 12) * .6).astype(np.uint8)

    def f(d):
        listing(d, 620, 560, lt / .45)
        for j, (w, ph) in enumerate((("клиенты есть", "Клиенты"), ("бариста есть", "бариста"), ("кофемашина есть", "кофемашина"))):
            chip(d, w, 1060, 330 + j * 110, (t - A(ep, li, ph)) / .25, 50, "green")
        kin(d, "не надо строить с нуля", 1380, 800, t, A(ep, li, "строить"), 50, YEL)
    return overlay(img, f)


def s_money(ep, t, lt, kw):
    li = 10; img = statbg("chalk")

    def f(d):
        hand(d, "Хватает ли денег?", 960, 190, t, lt * 0 + A(ep, li, "Не"), 80)
        hand(d, "1 500 000", 560, 430, t, A(ep, li, "хватает"), 120)
        hand(d, "свои", 560, 530, t, A(ep, li, "хватает") + .2, 60, CHALK_Y)
        hand(d, "+", 860, 430, t, A(ep, li, "банк"), 120)
        hand(d, "1 500 000", 1180, 430, t, A(ep, li, "банк"), 120)
        hand(d, "кредит", 1180, 530, t, A(ep, li, "кредит"), 60, CHALK_R)
        k = (t - A(ep, li, "банк")) / .3
        if k > 0: icon(d, "Bank", 1560, 430, 170 * pop(min(1, k)))
        hand(d, "= 3 000 000", 900, 720, t, A(ep, li, "Сумма"), 140, CHALK_Y)
        ring(d, 900, 720, 380, 110, t, A(ep, li, "сходится"))
        hand(d, "едет смотреть...", 1500, 900, t, A(ep, li, "едет"), 60)
    return overlay(img, f)


def s_meet(ep, t, lt, kw):
    li = 11; a = A(ep, li, "таблицу")
    img = cafe("dream", t, [rust(520, 1160, .78, t, [(0, "rest")], "neutral", (1, 0)),
                            artem(1180, 1140, .74, t, [(0, "rest"), (a, "present")], "happy", (-1, 0))])

    def f(d):
        badge(d, 250000, t)
        kin(d, "АРТЁМ, 34", 1180, 150, t, A(ep, li, "Артём"), 76, YEL)
        kin(d, "продавец", 1180, 230, t, A(ep, li, "встречает"), 46, WHITE)
        rows = []
        if t > A(ep, li, "выручка"): rows.append(("Выручка", "600 000", INK))
        if t > A(ep, li, "расходы"): rows.append(("Расходы", "−350 000", RED))
        if t > A(ep, li, "прибыль"): rows.append(("Прибыль", "250 000", GREEN))
        if t > a: table_card(d, 1360, 640, (t - a) / .35, rows or [("…", "", INK)], hl=2 if len(rows) == 3 else None)
        chip(d, "всё аккуратно, по месяцам", 1010, 960, (t - A(ep, li, "аккуратно")) / .3, 36, "white")
    return overlay(img, f)


def s_why_sell(ep, t, lt, kw):
    li = 12; a_ans = A(ep, li, "Переезжаю")
    img = cafe("dream", t, [rust(520, 1160, .78, t, [(0, "rest"), (A(ep, li, "Почему"), "present")], "doubt", (1, 0)),
                            artem(1180, 1140, .74, t, [(0, "rest"), (a_ans, "shrug")], "happy", (-1, 0))])

    def f(d):
        badge(d, 250000, t)
        bubble(d, "Почему продаёшь?", 520, 300, (t - A(ep, li, "Почему")) / .3, (0, 180), 44)
        bubble(d, "Переезжаю в другой город", 1240, 240, (t - a_ans) / .3, (-40, 180), 44)
        chip(d, "«жалко, детище»", 1060, 420, (t - A(ep, li, "Жалко")) / .3, 36, "white")
    return overlay(img, f)


def s_remember(ep, t, lt, kw):
    li = 13; img = mad(ep, t, "mid", [(0, "up")], "neutral", 600)

    def f(d):
        k = (t - A(ep, li, "Запомни")) / .3
        if k > 0: icon(d, "Pushpin", 1100, 330, 160 * pop(min(1, k)), rot=-15)
        RR.Z.card(d, 1430, 480, 760, 220, (t - A(ep, li, "Запомни")) / .35)
        if t > A(ep, li, "Запомни"): tx(d, 1430, 480, "«Переезжаю в другой город»", 46, INK, w=900)
        kin(d, "мы к нему вернёмся", 1430, 700, t, A(ep, li, "вернёмся"), 52, YEL)
    return overlay(img, f)


# ================= ГЛАВА 2. Прибыль без хозяина =================
def s_table_missing(ep, t, lt, kw):
    li = 14; img = statbg("chalk")

    def f(d):
        hand(d, "Расходы в таблице", 960, 170, t, lt * 0 + max(0., A(ep, li, "Смотри") - .1), 76)
        for j, w in enumerate(("аренда", "зерно, молоко", "бариста", "коммуналка")):
            hand(d, "+ " + w, 560, 320 + j * 100, t, A(ep, li, "Смотри") + .25 + j * .25, 66)
        hand(d, "?", 1350, 480, t, A(ep, li, "нет"), 300, CHALK_Y)
        hand(d, "Чего нет?", 1350, 700, t, A(ep, li, "Чего"), 76, CHALK_Y)
    return overlay(img, f)


def s_backroom(ep, t, lt, kw):
    li = 15; img = place_bg("backroom", BG.backroom, t, [artem(1180, 1150, .82, t, [(0, "rest"), (A(ep, li, "стоит"), "present")], "neutral")],
                            [(940, 200, 600, (255, 236, 200), .2)])

    def f(d):
        kin(d, "зарплата Артёма", 960, 80, t, A(ep, li, "зарплаты"), 56, WHITE)
        kin(d, "0 ₽", 960, 170, t, A(ep, li, "Артёма"), 110, RED, stroke=WHITE)
        RR.tag(d, 1500, 330, "6 дней в неделю", U(t, A(ep, li, "шесть"), .3), (255, 236, 150), size=46)
        for j, (w, ph) in enumerate((("открывает", "открывает"), ("закупает", "закупает"), ("ругается с поставщиками", "ругается"))):
            chip(d, w, 1430, 520 + j * 80, (t - A(ep, li, ph)) / .25, 38, "white" if j < 2 else "red")
    return overlay(img, f)


def s_choice(ep, t, lt, kw):
    li = 16; img = statbg("chalk")

    def f(d):
        hand(d, "Кофейня твоя. Дальше два пути:", 960, 160, t, A(ep, li, "Когда"), 70)
        hand(d, "1) встать за стойку сам", 520, 360, t, A(ep, li, "встанешь"), 66)
        hand(d, "= это работа, не бизнес", 520, 460, t, A(ep, li, "работа"), 60, CHALK_R)
        hand(d, "2) нанять управляющего", 1400, 360, t, A(ep, li, "наймёшь"), 66)
        hand(d, "− 70 000 ₽ / мес", 1400, 500, t, A(ep, li, "семьдесят"), 100, CHALK_Y)
        ring(d, 1400, 500, 330, 90, t, A(ep, li, "месяц"))
        k = (t - A(ep, li, "управляющего")) / .3
        if k > 0: icon(d, "Man office worker", 1400, 760, 200 * pop(min(1, k)))
    return overlay(img, f)


def counter_scene(ep, t, lt, kw):
    """кофейня меняет свет + счётчик в центре: старое значение зачёркнуто, новое впрыгивает."""
    li = kw["li"]; a = A(ep, li, kw["ph"])
    img = cafe(kw["state"], t, [artem(1320, 1140, .74, t, [(0, "rest")], kw.get("expr", "neutral"))] if kw.get("artem") else [])

    def f(d):
        badge(d, kw["new"], t, a, kw["old"])
        f_ = font(FONT, 150, 900); s_old = fmt(kw["old"]) + " ₽"; w = f_.getlength(s_old)
        d.rounded_rectangle([960 - 560, 300, 960 + 560, 760], 40, fill=(18, 18, 22, 200))
        tx(d, 960, 380, s_old, 150, (200, 200, 200), w=900)
        strike(d, 960 - w / 2 - 10, 960 + w / 2 + 10, 384, t, a - .2, RED, 14)
        sx, sy = shake(t, a + .2, 12, .3)
        newv = kw["new"]; s_new = (fmt(newv) if newv >= 0 else "−" + fmt(-newv)) + " ₽"
        kin(d, s_new, 960 + sx, 600 + sy, t, a, 170, YEL if newv > 0 else RED, stroke=WHITE)
        if kw.get("note"): chip(d, kw["note"], 960, 860, (t - A(ep, li, kw["note_ph"])) / .3, 50, "white", "c")
    return overlay(img, f)


# ================= ГЛАВА 3. Аренда =================
def s_lease_ask(ep, t, lt, kw):
    li = 18; a = A(ep, li, "медлит")
    img = cafe("day", t, [rust(520, 1160, .78, t, [(0, "rest"), (A(ep, li, "просит"), "present")], "neutral", (1, 0)),
                          artem(1180, 1140, .74, t, [(0, "rest")], "doubt" if t > a else "happy", (-1, 0))])

    def f(d):
        badge(d, 180000, t)
        bubble(d, "Покажи договор аренды", 560, 300, (t - A(ep, li, "просит")) / .3, (0, 180), 42)
        k = (t - A(ep, li, "договор")) / .3
        if k > 0: icon(d, "Page facing up", 880, 560, 180 * pop(min(1, k)), rot=-8)
        if t > a: bubble(d, "э-э…", 1240, 300, (t - a) / .3, (-40, 180), 44)
    return overlay(img, f)


def s_lease_doc(ep, t, lt, kw):
    li = 19; img = place_bg("landlord", BG.landlord, t, [], [(1470, 340, 700, (255, 250, 230), .2)])

    def f(d):
        u = (t - A(ep, li, "Договор")) / .35
        if u > 0:
            RR.Z.card(d, 1260, 420, 900, 560, u)
            tx(d, 870, 210, "ДОГОВОР АРЕНДЫ", 44, INK, "lm", 900)
            tx(d, 870, 300, "Арендатор:", 34, (110, 110, 120), "lm", 600)
            hl = t > A(ep, li, "Артёма")
            if hl: d.rounded_rectangle([1090, 272, 1560, 328], 10, fill=(255, 236, 150, 255))
            tx(d, 1100, 300, "ИП Артём С.", 36, INK, "lm", 900)
            tx(d, 870, 390, "Срок до:", 34, (110, 110, 120), "lm", 600)
            hl2 = t > A(ep, li, "четыре")
            if hl2: d.rounded_rectangle([1090, 362, 1400, 418], 10, fill=(255, 200, 190, 255))
            tx(d, 1100, 390, "31 марта", 36, RED if hl2 else INK, "lm", 900)
            tx(d, 870, 480, "Ставка:", 34, (110, 110, 120), "lm", 600); tx(d, 1100, 480, "120 000 ₽/мес", 36, INK, "lm", 900)
            tx(d, 870, 570, "Продление: по соглашению сторон", 28, (110, 110, 120), "lm", 600)
        chip(d, "бизнес можно купить", 120, 740, (t - A(ep, li, "Бизнес")) / .25, 46, "green")
        chip(d, "помещение — нельзя", 120, 830, (t - A(ep, li, "помещение")) / .25, 46, "red")
        kin(d, "НОВЫЕ УСЛОВИЯ", 1260, 860, t, A(ep, li, "новых"), 80, RED, stroke=WHITE)
    return overlay(img, f)


def s_rent_up(ep, t, lt, kw):
    li = 20; img = statbg("chalk")

    def f(d):
        hand(d, "Аренда", 960, 170, t, A(ep, li, "ставка") - .2, 80)
        hand(d, "120 000", 560, 400, t, A(ep, li, "ставка"), 130)
        hand(d, ">", 960, 400, t, A(ep, li, "наполовину"), 130, CHALK_Y)
        hand(d, "180 000", 1360, 400, t, A(ep, li, "наполовину"), 130, CHALK_R)
        hand(d, "+50%", 960, 290, t, A(ep, li, "наполовину") + .2, 70, CHALK_Y)
        hand(d, "по старой цене никто не обязан", 960, 600, t, A(ep, li, "продлевать"), 62)
        hand(d, "− 60 000 ₽ / мес", 960, 800, t, A(ep, li, "шестьдесят"), 120, CHALK_Y)
        ring(d, 960, 800, 420, 100, t, A(ep, li, "шестьдесят") + .3)
    return overlay(img, f)


# ================= ГЛАВА 4. Рынок =================
def s_street(ep, t, lt, kw):
    li = 22; img = place_bg("street", BG.street, t, [], [], .95, .15)

    def f(d):
        RR.Z.card(d, 960, 140, 1000, 140, lt / .35)
        if lt > .1: tx(d, 960, 140, "«Переезжаю в другой город»", 52, INK, w=900)
        k = (t - A(ep, li, "проверим")) / .3
        if k > 0: icon(d, "Magnifying glass tilted left", 1500, 760, 260 * pop(min(1, k)))
        kin(d, "что с кофейнями вообще?", 960, 980, t, A(ep, li, "происходит"), 64, YEL)
    return overlay(img, f)


def city_bar(d, x, base, h, u, val, label, col=(250, 190, 80)):
    if u <= 0: return
    hh = h * ease(min(1, u))
    glow = Image.new("RGBA", d._image.size, (0, 0, 0, 0)); ImageDraw.Draw(glow).rounded_rectangle([x - 120, base - hh - 10, x + 120, base], 12, fill=col + (70,))
    d._image.alpha_composite(glow)
    d.rounded_rectangle([x - 100, base - hh, x + 100, base], 10, fill=col + (255,), outline=(255, 236, 190, 255), width=3)
    tx(d, x, base - hh - 110, val, 76, WHITE, w=900, a=255 * min(1, u * 2))
    tx(d, x, base - hh - 50, label, 28, (255, 214, 150), w=700, a=255 * min(1, u * 2))


def s_moscow(ep, t, lt, kw):
    li = 23; img = statbg("city")

    def f(d):
        kin(d, "Москва · январь–февраль", 960, 90, t, A(ep, li, "Москве"), 56, WHITE)
        city_bar(d, 700, 1080, 260, U(t, A(ep, li, "годом"), .5), "≈65", "год назад", (150, 160, 190))
        city_bar(d, 1220, 1080, 500, U(t, A(ep, li, "сто"), .6), "125", "кафе и ресторанов закрылось", (250, 190, 80))
        kin(d, "×2", 960, 330, t, A(ep, li, "вдвое"), 120, RED, stroke=WHITE)
        chip(d, "худший старт года за 10 лет", 960, 200, (t - A(ep, li, "Худший")) / .3, 42, "red", "c")
        src(d, "CMWP")
    return overlay(img, f)


def s_halfyear(ep, t, lt, kw):
    li = 24; img = statbg("city")

    def f(d):
        kin(d, "Москва · I полугодие", 960, 90, t, A(ep, li, "полгода") - .1, 56, WHITE)
        city_bar(d, 620, 1080, 520, U(t, A(ep, li, "четырёхсот"), .6), "440+", "закрытий за полгода")
        a = A(ep, li, "половина")
        city_bar(d, 1300, 1080, 520 * .45, U(t, a, .6), "45%", "кофейни, кондитерские, кафе", (240, 120, 100))
        k = (t - A(ep, li, "кофейни")) / .3
        if k > 0: icon(d, "Hot beverage", 1300, 330, 170 * pop(min(1, k)))
        src(d, "CMWP")
    return overlay(img, f)


def s_prices(ep, t, lt, kw):
    li = 25; img = statbg("receipt")

    def f(d):
        tx(d, 945, 230, "КОФЕ · 2026", 40, INK, w=900, a=255 * U(t, A(ep, li, "Люди") - .2, .3))
        rows = ((("покупки кофе", "−4%"), "реже", GREEN), (("средний чек", "+11%"), "чек", RED), (("зерно за год", "+40%"), "зерно", RED))
        for j, ((a_, b_), ph, col) in enumerate(rows):
            u = U(t, A(ep, li, ph), .3)
            if u <= 0: continue
            y = 360 + j * 130
            d.text((650, y), a_, font=font(MONO, 44, 400), fill=(40, 40, 40, int(255 * u)), anchor="lm")
            d.text((1240, y), b_, font=font(MONO, 56, 700), fill=(col if j else (200, 40, 40)) + (int(255 * u),), anchor="rm")
        u = U(t, A(ep, li, "дорожает"), .4)
        if u > 0:
            d.line([(640, 760), (1250, 760)], fill=(60, 60, 60, 255), width=3)
            d.text((945, 850), "кофе дорожает быстрее,", font=font(MONO, 36, 400), fill=(20, 20, 20, int(255 * u)), anchor="mm")
            d.text((945, 900), "чем люди готовы платить", font=font(MONO, 36, 400), fill=(200, 30, 30, int(255 * u)), anchor="mm")
        src(d, "«Платформа ОФД»")
    return overlay(img, f)


def s_country(ep, t, lt, kw):
    li = 26; img = statbg("city")

    def f(d):
        kin(d, "Россия · январь–сентябрь", 960, 90, t, A(ep, li, "стране"), 56, WHITE)
        city_bar(d, 700, 1080, 430, U(t, A(ep, li, "годом"), .5), "≈24 400", "год назад", (150, 160, 190))
        city_bar(d, 1220, 1080, 500, U(t, A(ep, li, "двадцать"), .6), "28 000", "закрылось в общепите")
        kin(d, "+15%", 960, 330, t, A(ep, li, "пятнадцать"), 120, RED, stroke=WHITE)
        src(d, "«Коммерсантъ»")
    return overlay(img, f)


def s_nsk(ep, t, lt, kw):
    li = 27; img = place_bg("street", BG.street, t, [], [], .8, .15)

    def f(d):
        kin(d, "Новосибирская область", 960, 120, t, A(ep, li, "Новосибирской"), 60, WHITE)
        sx, sy = shake(t, A(ep, li, "восемьсот") + .3, 10, .3)
        kin(d, "859", 960 + sx, 470 + sy, t, A(ep, li, "восемьсот"), 300, YEL, stroke=INK)
        chip(d, "заведений на продажу — за один сентябрь", 960, 760, (t - A(ep, li, "продажу")) / .3, 48, "red", "c")
        src(d, "«Эксперт»")
    return overlay(img, f)


def s_who_rules(ep, t, lt, kw):
    li = 28; a = A(ep, li, "Продавец")
    img = mad(ep, t, "far", [(0, "rest"), (A(ep, li, "Видишь"), "present"), (a, "one")], "doubt", 520)

    def f(d):
        kin(d, "кто на рынке главный?", 1260, 160, t, A(ep, li, "Видишь"), 64, WHITE)
        chip(d, "НЕ покупатель с деньгами", 980, 360, (t - A(ep, li, "покупатель")) / .25, 46, "white")
        chip(d, "а продавец, который хочет выйти", 980, 470, (t - a) / .25, 46, "red")
        kin(d, "пока кофейня ещё выглядит живой", 1260, 700, t, A(ep, li, "живой"), 50, YEL)
    return overlay(img, f)


# ================= ГЛАВА 5. Выписка =================
def laptop(d, cx, cy, u, draw_screen):
    if u <= 0: return
    k = ease(min(1, u)); cy += (1 - k) * 500
    d.rounded_rectangle([cx - 560, cy - 360, cx + 560, cy + 320], 26, fill=(30, 32, 38, 255))
    d.rounded_rectangle([cx - 530, cy - 330, cx + 530, cy + 290], 12, fill=(246, 247, 250, 255))
    d.polygon([(cx - 660, cy + 330), (cx + 660, cy + 330), (cx + 720, cy + 380), (cx - 720, cy + 380)], fill=(170, 172, 180, 255))
    draw_screen(d, cx, cy - 20)


def s_statement(ep, t, lt, kw):
    li = 29; img = kitchen(t, [rust(1460, 1180, .8, t, [(0, "rest"), (A(ep, li, "Просит"), "present")], "neutral", (-1, 0))], night=True)

    def f(d):
        kin(d, "то, что делают единицы", 700, 120, t, A(ep, li, "единицы") - .3, 56, YEL)
        chip(d, "НЕ таблица", 200, 300, (t - A(ep, li, "таблицу")) / .25, 50, "white")
        chip(d, "а выписка из банка", 200, 400, (t - A(ep, li, "выписку")) / .25, 50, "green")
        chip(d, "оплаты картами · 12 месяцев", 200, 500, (t - A(ep, li, "картами")) / .25, 44, "black")
        k = (t - A(ep, li, "банка")) / .3
        if k > 0: icon(d, "Credit card", 760, 760, 220 * pop(min(1, k)))
    return overlay(img, f)


MONTHS = ("Д", "Я", "Ф", "М", "А", "М", "И", "И", "А", "С", "О", "Н")
BANK = (410, 380, 430, 400, 390, 420, 400, 380, 410, 590, 610, 600)


def s_columns(ep, t, lt, kw):
    li = 30; img = kitchen(t, night=True); img = (img * .7).astype(np.uint8)

    def f(d):
        def screen(d, cx, cy):
            tx(d, cx - 480, cy - 260, "Выписка по эквайрингу, тыс ₽", 34, INK, "lm", 900)
            base = cy + 200
            for j, v in enumerate(BANK):
                x = cx - 450 + j * 82; a = A(ep, li, "Последние") if j >= 9 else A(ep, li, "весь")
                u = U(t, a, .4)
                if u <= 0: continue
                h = v * .55 * u; col = (240, 170, 40) if j >= 9 else (90, 140, 210)
                d.rounded_rectangle([x - 30, base - h, x + 30, base], 8, fill=col + (255,))
                tx(d, x, base + 30, MONTHS[j], 24, (110, 110, 120), w=700)
                if u > .9: tx(d, x, base - h - 22, str(v), 22, INK, w=800)
            if t > A(ep, li, "весь"):
                d.line([(cx - 490, base - 400 * .55), (cx + 480, base - 400 * .55)], fill=(200, 40, 40, 255), width=3)
                tx(d, cx + 470, base - 400 * .55 - 22, "обычно ≈ 400", 26, RED, "rm", 900)
        laptop(d, 960, 560, lt / .4, screen)
        kin(d, "СТРАННО", 1640, 120, t, A(ep, li, "странное"), 70, RED, stroke=WHITE)
    return overlay(img, f)


def s_promo(ep, t, lt, kw):
    li = 31; img = cafe("dream", t, [artem(1320, 1140, .74, t, [(0, "rest"), (A(ep, li, "акции"), "present")], "happy"),
                                    man("dima", 420, 1160, .62, t, (), (), "happy", (1, 0), 0., 11),
                                    man("lilya", 640, 1160, .62, t, (), (), "happy", (1, 0), 0., 21),
                                    man("manager", 860, 1160, .62, t, (), (), "neutral", (1, 0), 0., 51)])

    def f(d):
        badge(d, 120000, t)
        RR.tag(d, 560, 200, "АКЦИЯ −30%", U(t, A(ep, li, "акции"), .3), (255, 236, 150), size=56, rot=-6)
        k = (t - A(ep, li, "купоны")) / .3
        if k > 0: icon(d, "Ticket", 980, 300, 170 * pop(min(1, k)), rot=10)
        chip(d, "позвал знакомых", 300, 420, (t - A(ep, li, "знакомых")) / .25, 44, "white")
        stamp(d, "ОЧЕРЕДЬ ДЛЯ ПОКУПАТЕЛЯ", RED, 760, 640, t, A(ep, li, "случайной"), 60)
    return overlay(img, f)


# ================= ТГ-БАЙТ ② =================
def checklist_phone(d, cx, cy, u, n_on):
    if u <= 0: return
    k = ease(min(1, u)); cy = cy + (1 - k) * 700; w, h = 560, 900
    d.rounded_rectangle([cx - w / 2 - 16, cy - h / 2 - 16, cx + w / 2 + 16, cy + h / 2 + 16], 64, fill=(22, 24, 30, 255))
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], 50, fill=(246, 247, 250, 255))
    tx(d, cx - w / 2 + 40, cy - h / 2 + 90, "15 вопросов", 44, INK, "lm", 900)
    tx(d, cx - w / 2 + 40, cy - h / 2 + 140, "продавцу бизнеса", 30, (120, 120, 130), "lm", 700)
    items = ("Покажите выписку за 12 мес", "Кто работает за стойкой?", "На кого договор аренды?", "Когда он кончается?",
             "Почему продаёте — честно?", "Сколько стоит замена вам?", "Чей бренд и соцсети?")
    for j, s_ in enumerate(items):
        y = cy - h / 2 + 230 + j * 86; on = j < n_on
        d.rounded_rectangle([cx - w / 2 + 30, y - 18, cx - w / 2 + 66, y + 18], 8, fill=(GREEN if on else (220, 222, 228)) + (255,))
        if on: d.line([(cx - w / 2 + 38, y), (cx - w / 2 + 46, y + 9), (cx - w / 2 + 60, y - 10)], fill=(255, 255, 255, 255), width=5)
        tx(d, cx - w / 2 + 84, y, s_, 26, INK, "lm", 700)


def s_bait2(ep, t, lt, kw):
    li = 33; img = mad(ep, t, "close", [(0, "present"), (A(ep, li, "Telegram"), "point")], "happy", 560)

    def f(d):
        n = int(max(0, (t - A(ep, li, "вопросов")) / .25))
        checklist_phone(d, 1360, 560, (t - A(ep, li, "собрал")) / .4, n)
        chip(d, "чек-лист — в Telegram, ссылка в описании ↓", 60, 1000, (t - A(ep, li, "Telegram")) / .3, 40, "red")
    return overlay(img, f)


# ================= РАЗВЯЗКА =================
RECEIPT = (("Выручка (выписка)", "400 000", 35, "четырёхсот"), ("Аренда (новая)", "−180 000", 35, None), ("Зерно, молоко", "−60 000", 35, None),
           ("Бариста", "−50 000", 35, None), ("Управляющий", "−70 000", 35, None))


def s_receipt(ep, t, lt, kw):
    img = statbg("receipt")
    a_ad, a_real, a_cred, a_tot = A(ep, 34, "объявлении"), A(ep, 35, "самом"), A(ep, 35, "кредит"), A(ep, 36, "минус")

    def f(d):
        u = U(t, a_ad, .3)
        if u > 0:
            d.text((650, 230), "В объявлении", font=font(MONO, 40, 400), fill=(40, 40, 40, int(255 * u)), anchor="lm")
            d.text((1240, 230), "250 000", font=font(MONO, 40, 400), fill=(40, 40, 40, int(255 * u)), anchor="rm")
            if t > a_real: strike(d, 640, 1250, 232, t, a_real, RED, 6)
        rows = [("Выручка (выписка)", "400 000"), ("Аренда (новая)", "−180 000"), ("Зерно, молоко", "−60 000"), ("Бариста", "−50 000"), ("Управляющий", "−70 000")]
        for j, (a_, b_) in enumerate(rows):
            u = U(t, a_real + j * .18, .25)
            if u <= 0: continue
            y = 310 + j * 64
            d.text((650, y), a_, font=font(MONO, 38, 400), fill=(40, 40, 40, int(255 * u)), anchor="lm")
            d.text((1240, y), b_, font=font(MONO, 38, 400), fill=(40, 40, 40, int(255 * u)), anchor="rm")
        u = U(t, A(ep, 35, "сорока"), .3)
        if u > 0:
            d.text((650, 650), "Остаток", font=font(MONO, 42, 700), fill=(20, 20, 20, int(255 * u)), anchor="lm")
            d.text((1240, 650), "40 000", font=font(MONO, 42, 700), fill=(20, 20, 20, int(255 * u)), anchor="rm")
        u = U(t, a_cred, .3)
        if u > 0:
            d.text((650, 720), "Кредит 1,5 млн", font=font(MONO, 38, 400), fill=(200, 30, 30, int(255 * u)), anchor="lm")
            d.text((1240, 720), "−45 000", font=font(MONO, 38, 400), fill=(200, 30, 30, int(255 * u)), anchor="rm")
        u = U(t, a_tot, .3)
        if u > 0:
            d.line([(640, 780), (1250, 780)], fill=(60, 60, 60, 255), width=3)
            sx, sy = shake(t, a_tot + .2, 10, .3)
            d.text((650 + sx, 850 + sy), "ИТОГО", font=font(MONO, 60, 700), fill=(20, 20, 20, int(255 * u)), anchor="lm")
            d.text((1240 + sx, 850 + sy), "−5 000", font=font(MONO, 60, 700), fill=(200, 30, 30, int(255 * u)), anchor="rm")
        k = (t - A(ep, 36, "кофемашина")) / .3
        if k > 0: icon(d, "Wrench", 1560, 760, 200 * pop(min(1, k)), rot=-20)
        chip(d, "и это если кофемашина не сломается", 1300, 960, (t - A(ep, 36, "сломается")) / .3, 32, "black")
    return overlay(img, f)


def s_minus_night(ep, t, lt, kw):
    li = 36; img = cafe("night", t)

    def f(d):
        badge(d, -5000, t)
        sx, sy = shake(t, lt * 0 + kw["_st"] + .3, 10, .3)
        kin(d, "−5 000 ₽ / мес", 1260 + sx, 760 + sy, t, kw["_st"], 110, RED, stroke=WHITE)
        kin(d, "кофейня мечты — в минус с первого месяца", 1260, 900, t, kw["_st"] + .4, 40, WHITE)
    return overlay(img, f)


def s_why_price(ep, t, lt, kw):
    li = 37; img = mad(ep, t, "mid", [(0, "rest"), (A(ep, li, "почему"), "present"), (A(ep, li, "сам"), "one")], "neutral", 560)

    def f(d):
        kin(d, "ВОТ ПОЧЕМУ", 1300, 200, t, A(ep, li, "Вот"), 84, YEL)
        kin(d, "3 000 000 ₽", 1300, 330, t, A(ep, li, "три"), 76, WHITE)
        chip(d, "НЕ потому, что Артём щедрый", 1000, 520, (t - A(ep, li, "щедрый")) / .25, 46, "white")
        chip(d, "он уже всё посчитал", 1000, 630, (t - A(ep, li, "посчитал")) / .25, 46, "red")
        k = (t - A(ep, li, "посчитал")) / .3
        if k > 0: icon(d, "Detective", 1660, 820, 200 * pop(min(1, k)))
    return overlay(img, f)


def s_walk_away(ep, t, lt, kw):
    li = 38; img = kitchen(t, [rust(700, 1150, .86, t, [(0, "rest"), (A(ep, li, "остаются"), "thumb")], "happy")])

    def f(d):
        stamp(d, "СДЕЛКА — МИМО", GREEN, 1300, 220, t, A(ep, li, "уходит"), 70)
        RR.tag(d, 1350, 480, "1 500 000 ₽ — на вкладе", U(t, A(ep, li, "полтора"), .3), (190, 240, 200), size=50)
        chip(d, "и продолжают работать", 1080, 640, (t - A(ep, li, "работать")) / .3, 44, "green")
    return overlay(img, f)


def s_relist(ep, t, lt, kw):
    li = 39; img = cafe("night", t)

    def f(d):
        badge(d, -5000, t)
        listing(d, 1440, 560, (t - A(ep, li, "снова")) / .45, "2 500 000 ₽", reduced=True)
        kin(d, "через месяц", 760, 880, t, A(ep, li, "месяц"), 60, WHITE)
        kin(d, "снова на продаже", 760, 970, t, A(ep, li, "продаже"), 60, YEL)
    return overlay(img, f)


# ================= 3 ПРАВИЛА и ФИНАЛ =================
def s_rules_title(ep, t, lt, kw):
    li = 40; img = statbg("notebook")

    def f(d):
        hand(d, "3 правила", 550, 300, t, A(ep, li, "Три"), 150, PEN)
        hand(d, "покупки готового бизнеса", 550, 460, t, A(ep, li, "купить"), 64, PEN)
        k = (t - A(ep, li, "бизнес")) / .3
        if k > 0: icon(d, "Handshake", 1360, 500, 300 * pop(min(1, k)))
    return overlay(img, f)


RULES = {41: ("1. Верь выписке,", "а не таблице", "Receipt", ("выписке", "таблице", "правду")),
         42: ("2. Считай прибыль", "будто тебя там нет", "Man office worker", ("прибыль", "нет", "замену")),
         43: ("3. Проверь, кому", "всё принадлежит", "Key", ("принадлежит", "Аренда", "уход"))}


def s_rule(ep, t, lt, kw):
    li = kw["li"]; a1, a2, ic, (p1, p2, p3) = RULES[li]; img = statbg("notebook")

    def f(d):
        hand(d, a1, 550, 280, t, A(ep, li, p1) - .3, 92, PEN)
        hand(d, a2, 550, 400, t, A(ep, li, p2) - .1, 92, PEN_R)
        k = (t - A(ep, li, p1)) / .3
        if k > 0: icon(d, ic, 1360, 420, 260 * pop(min(1, k)))
        if li == 41:
            hand(d, "карты за год = правда", 550, 620, t, A(ep, li, "правду"), 60, PEN)
            hand(d, "таблица = что хочет продавец", 550, 720, t, A(ep, li, "хочет"), 60, PEN)
        elif li == 42:
            hand(d, "найми замену на бумаге", 550, 620, t, A(ep, li, "замену"), 60, PEN)
            hand(d, "и посмотри, что останется", 550, 720, t, A(ep, li, "останется"), 60, PEN)
        else:
            for j, (w, ph) in enumerate((("аренда", "Аренда"), ("бренд", "бренд"), ("поставщики", "поставщики"), ("сотрудники", "сотрудники"))):
                hand(d, "– " + w, 1270 + (j % 2) * 260, 640 + (j // 2) * 90, t, A(ep, li, ph), 54, PEN)
            hand(d, "всё на продавце = покупаешь его уход", 960, 900, t, A(ep, li, "уход") - .3, 58, PEN_R)
    return overlay(img, f)


def s_question_end(ep, t, lt, kw):
    li = 44; img = mad(ep, t, "close", [(0, "rest"), (A(ep, li, "купил"), "open")], "doubt", 560)

    def f(d):
        kin(d, "А ТЫ БЫ КУПИЛ «ЗЕРНО»?", 1300, 170, t, A(ep, li, "купил"), 64, WHITE)
        chip(d, "покупаю", 1080, 420, (t - A(ep, li, "покупаю")) / .25, 64, "green")
        chip(d, "мимо", 1440, 420, (t - A(ep, li, "мимо")) / .25, 64, "red")
        kin(d, "что проверишь первым?", 1300, 640, t, A(ep, li, "проверил"), 52, YEL)
        k = (t - A(ep, li, "комментариях")) / .3
        if k > 0: icon(d, "Backhand index pointing down", 1300, 860, 160 * pop(min(1, k)))
    return overlay(img, f)


def s_end(ep, t, lt, kw):
    li = 45; img = mad(ep, t, "far", [(0, "rest"), (A(ep, li, "Подпишись"), "thumb"), (A(ep, li, "следующем"), "present")], "happy", 560)

    def f(d):
        chip(d, "ПОДПИСАТЬСЯ", 1060, 300, (t - A(ep, li, "Подпишись")) / .25, 70, "red")
        kin(d, "в следующем ролике:", 1400, 520, t, A(ep, li, "следующем"), 50, WHITE)
        kin(d, "какой бизнес покупать", 1400, 620, t, A(ep, li, "бизнес"), 60, YEL)
        kin(d, "на маленькие деньги", 1400, 710, t, A(ep, li, "маленькие"), 60, YEL)
    return overlay(img, f)


# ================= монтажный лист =================
SHOTS = [
    (0, None, s_hook_price, "cut", {}), (1, None, s_hook_payback, "cut", {}), (2, None, s_hook_why, "cut", {}), (3, None, s_hook_split, "cut", {}),
    (4, None, s_bait, "whip", {}),
    (7, None, s_rustam, "whip", {}), (8, None, s_deposit, "cut", {}), (9, None, s_ad, "cut", {}), (10, None, s_money, "whip", {}),
    (11, None, s_meet, "whip", {}), (12, None, s_why_sell, "cut", {}), (13, None, s_remember, "whip", {}),
    (14, None, s_table_missing, "whip", {}), (15, None, s_backroom, "whip", {}), (16, None, s_choice, "whip", {}),
    (17, None, counter_scene, "whip", {"li": 17, "ph": "Сто", "state": "day", "old": 250000, "new": 180000, "note": "и это только первый слой", "note_ph": "первый"}),
    (18, None, s_lease_ask, "whip", {}), (19, None, s_lease_doc, "whip", {}), (20, None, s_rent_up, "whip", {}),
    (21, None, counter_scene, "whip", {"li": 21, "ph": "Сто", "state": "day", "old": 180000, "new": 120000, "note": "а дальше хуже", "note_ph": "хуже", "artem": True, "expr": "doubt"}),
    (22, None, s_street, "whip", {}), (23, None, s_moscow, "whipv", {}), (24, None, s_halfyear, "cut", {}), (25, None, s_prices, "whip", {}),
    (26, None, s_country, "whip", {}), (27, None, s_nsk, "whip", {}), (28, None, s_who_rules, "whip", {}),
    (29, None, s_statement, "whip", {}), (30, None, s_columns, "cut", {}), (31, None, s_promo, "whip", {}),
    (32, None, counter_scene, "whip", {"li": 32, "ph": "сорока", "state": "evening", "old": 120000, "new": 40000, "note": "и это ещё до кредита", "note_ph": "кредита"}),
    (33, None, s_bait2, "whip", {}),
    (34, None, s_receipt, "whip", {}), (36, "Кофейня", s_minus_night, "cut", {}), (36, "И это", s_receipt, "cut", {}),
    (37, None, s_why_price, "whip", {}), (38, None, s_walk_away, "whip", {}), (39, None, s_relist, "whip", {}),
    (40, None, s_rules_title, "whip", {}), (41, None, s_rule, "whipv", {"li": 41}), (42, None, s_rule, "whipv", {"li": 42}), (43, None, s_rule, "whipv", {"li": 43}),
    (44, None, s_question_end, "whip", {}), (45, None, s_end, "cut", {}),
]

SFX = [(0, "двести", "cash", .4), (0, "три", "hit", .45), (1, "Навсегда", "pop2", .3), (2, "почему", "hit", .4),
       (5, "Telegram", "notif", .5), (7, "полтора", "coins", .3), (9, "объявление", "notif", .45), (10, "сходится", "pop2", .3),
       (11, "прибыль", "cash", .35), (12, "Переезжаю", "pop2", .3), (15, "Артёма", "buzzer", .3), (16, "семьдесят", "hit", .4),
       (17, "Сто", "stamp", .5), (19, "четыре", "hit", .35), (20, "шестьдесят", "hit", .4), (21, "Сто", "stamp", .5),
       (23, "вдвое", "hit", .4), (26, "двадцать", "pop2", .3), (27, "восемьсот", "hit", .45), (30, "странное", "buzzer", .3),
       (31, "случайной", "stamp", .55), (32, "сорока", "stamp", .5), (33, "Telegram", "notif", .5), (36, "минус", "hit", .5),
       (38, "уходит", "success", .4), (39, "снова", "notif", .4), (41, None, "pop2", .3), (42, None, "pop2", .3), (43, None, "pop2", .3),
       (45, None, "success", .35)]


def install():
    RR.SHOTS[:] = SHOTS; RR.SFX[:] = SFX; RR._RES.clear(); RR._EP.clear()


install()

if __name__ == "__main__":
    cmd, ep = sys.argv[1], sys.argv[2].rstrip("/")
    if cmd == "render": RR.render(ep, sys.argv[3], *(float(x) for x in sys.argv[4:6]))
    elif cmd == "sheet": RR.sheet(ep, sys.argv[3])
    elif cmd == "still":
        e = F.Ep(ep)
        for k, tt in enumerate(sys.argv[3].split(",")):
            Image.fromarray(RR.frame(e, int(float(tt) * F.FPS))).save(sys.argv[4].replace(".jpg", f"_{k}.jpg"), quality=88)
