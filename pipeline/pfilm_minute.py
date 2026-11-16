"""Минута v2 (реплики 12–17, 122–189 с) со всеми правками монтажа:
темп 1.5–3 с, кинетический текст по словам, вставки крупно (Fluent 3D), камера+параллакс,
переходы по смыслу (вжух / сквозной зум / удар печати), новые фоны и машины, синтез-звуки v2.

    python3 pipeline/pfilm_minute.py render episodes/long02_cars out.mp4
    python3 pipeline/pfilm_minute.py still  episodes/long02_cars 130.0 out.jpg
"""
import math, os, sys, subprocess, wave
import numpy as np, cv2
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import flat16 as F
import pfilm as pf
import pfilm_cars as C
import pfilm_cars_full as Z
import bg2, sfx2
from pfilm import W, H, ease, pop, place, T, Sc, font, FONT, HAND, chip, bubble, overlay

T0, T1 = 122.30, 188.70
GREEN, RED, AMBER, INK, WHITE, YEL = (46, 170, 96), (226, 52, 44), (240, 170, 40), (24, 26, 32), (250, 249, 246), (255, 214, 64)
FL = "/home/claude/fluent/assets"


def U(t, a, d=.35): return ease((t - a) / d)


# ---------------- кэш фонов ----------------
_B = {}


def arr(name, fn):
    if name not in _B:
        L = pf.cached("v2_" + name, fn); a = np.zeros((H, W, 4), np.float32); h, w = L.img.shape[:2]; a[L.y0:L.y0 + h, L.x0:L.x0 + w] = L.img; _B[name] = a
    return _B[name]


def yard_layers():
    if "yard" not in _B:
        far, mid, near = arr("yfar", bg2.yard_far), arr("ymid", bg2.yard_mid), arr("ynear", bg2.yard_near)
        _B["yard"] = (bg2.stack(far, mid), near)
    return _B["yard"]


def shift(img, dx, dy=0., z=1.):
    M = np.float32([[z, 0, dx + 960 * (1 - z)], [0, z, dy + 540 * (1 - z)]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def comp(dst, rgba):
    a = rgba[..., 3:4] / 255.; dst *= 1 - a; dst += rgba[..., :3] * a


# ---------------- иконки Fluent 3D ----------------
_I = {}


def icon_img(name):
    if name not in _I:
        d = os.path.join(FL, name, "3D"); f = [x for x in os.listdir(d) if x.endswith(".png")][0]
        _I[name] = Image.open(os.path.join(d, f)).convert("RGBA")
    return _I[name]


def icon(d, name, cx, cy, size, rot=0., alpha=1., shadow=True):
    if alpha <= 0 or size < 4: return
    im = icon_img(name).resize((int(size), int(size)), Image.LANCZOS)
    if rot: im = im.rotate(rot, Image.BICUBIC, expand=True)
    if alpha < 1: a = im.getchannel("A").point(lambda v: int(v * alpha)); im.putalpha(a)
    base = d._image
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.putalpha(im.getchannel("A").point(lambda v: int(v * .35 * alpha)))
        base.alpha_composite(sh, (int(cx - im.width / 2 + size * .04), int(cy - im.height / 2 + size * .07)))
    base.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


# ---------------- кинетический текст ----------------
def kin(d, s, x, y, t, t0, size, col=WHITE, stroke=(18, 18, 22), anchor="mm", w=900, out=None):
    """слово «впрыгивает» ровно на своё время: масштаб 1.5→1 с перелётом, лёгкий подъём."""
    u = (t - t0) / .22
    if u <= 0: return
    if out is not None and t > out: u2 = 1 - (t - out) / .18;
    else: u2 = 1
    if u2 <= 0: return
    k = 1.5 - .5 * pop(min(1, u)); a = int(255 * min(1, u * 2) * u2)
    f = font(FONT, max(8, int(size * k)), w)
    d.text((x, y - 16 * (1 - ease(min(1, u)))), s, font=f, fill=tuple(col) + (a,), anchor=anchor, stroke_width=max(2, int(size * .07)), stroke_fill=tuple(stroke) + (a,))


def strike(d, x0, x1, y, t, t0, col=RED, w=12):
    u = U(t, t0, .25)
    if u > 0: d.line([(x0, y), (x0 + (x1 - x0) * u, y)], fill=col + (255,), width=w)


def stamp(d, s, col, cx, cy, t, t0, size=110, rot=-9):
    u = (t - t0) / .12
    if u <= 0: return
    k = 2.4 - 1.4 * min(1, u); f = font(FONT, int(size * k), 900)
    tw = f.getlength(s); pad = 30 * k
    lay = Image.new("RGBA", (int(tw + 2 * pad + 20), int(size * k * 1.5 + 2 * pad)), (0, 0, 0, 0)); dd = ImageDraw.Draw(lay)
    a = int(255 * min(1, u * 1.5) * .92)
    dd.rounded_rectangle([6, 6, lay.width - 6, lay.height - 6], int(18 * k), outline=col + (a,), width=max(4, int(12 * k)))
    dd.text((lay.width / 2, lay.height / 2), s, font=f, fill=col + (a,), anchor="mm")
    lay = lay.rotate(rot, Image.BICUBIC, expand=True)
    d._image.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))


def shake(t, t0, amp=18, dur=.35):
    u = (t - t0) / dur
    if not 0 <= u < 1: return 0, 0
    return amp * (1 - u) * math.sin(t * 90), amp * (1 - u) * math.cos(t * 77)


def card(d, cx, cy, w, h, u, fill=WHITE, r=34): return Z.card(d, cx, cy, w, h, u, fill, r)


def tx(d, x, y, s, size, col=INK, anchor="mm", w=800, a=255): Z.tx(d, x, y, s, size, col, anchor, w, a)


# ---------------- сцены: окружения ----------------
def salon(t, cam=(1., 960, 560), cars=True, people=(), desk=False, light=1.):
    """зал с параллаксом: фон 0.4, машины 0.7, люди/стол 1.0 от сдвига камеры."""
    z, cx, cy = cam; px = cx - 960
    dst = shift(arr("salon", bg2.salon_bg)[..., :3], px * .6, 0, 1.04)
    if cars:
        cl = np.zeros((H, W, 3), np.float32); dst2 = dst.copy()
        bg2.cars_on(dst2, [("coolray", "white", 560 + px * .3, 880, .52), ("tiggo", "grey", 1420 + px * .3, 880, .52, True)], refl=.18)
        dst = dst2
    for fn in people: fn(dst)
    if desk: place(dst, Z.lay("fg_salon", Z.fg_salon), np.eye(3))
    return pf.post(dst, 0, [(560, 500, 600, (255, 240, 210), .22 * light), (1420, 500, 600, (255, 240, 210), .22 * light)], .98, cam, teal=.4)


def yard(t, cam=(1., 960, 540), cars=(), people=()):
    z, cx, cy = cam; px = cx - 960
    back, near = yard_layers()
    dst = shift(back, px * .55, 0, 1.03); comp(dst, shift(near, px * .2, 0, 1.03))
    bg2.cars_on(dst, cars)
    C.leaves(dst, t)
    for fn in people: fn(dst)
    return pf.post(dst, 0, [(920, 560, 900, (255, 200, 140), .4)], .95, cam, teal=.5)


def stat(t, lt, cam_z=None):
    z = cam_z if cam_z else 1 + .03 * ease(lt / 3)
    return pf.post(Z.stat_bg(), 0, (), 1., (z, 960, 540), teal=.3)


def P(kind): return Z.P(kind)


def man(kind, x, y, s, t, R=(), L=(), expr="neutral", look=(0, 0), talk=0., seed=0):
    return lambda dst: Z.person(dst, kind, x, y, s, t, R, L, expr, look, talk, seed)


def say(ep, t, a, b): return Z.say(ep, t, a, b)


def ov(img, fn): return overlay(img, fn)


# ---------------- шоты ----------------
def s_open(ep, t, lt, kw):  # Месяц назад… салон на выезде
    z = 1.0 + .08 * ease(lt / 3.2); cx = 900 + 120 * ease(lt / 3.2)
    img = salon(t, (z, cx, 560))

    def f(d):
        kin(d, "МЕСЯЦ НАЗАД", 960, 170, t, 122.5, 96, YEL)
        kin(d, "автосалон на выезде из города", 960, 270, t, 124.1, 46)
    return ov(img, f)


def s_coffee(ep, t, lt, kw):  # вставка: кофе из автомата
    img = salon(t, (1.35, 760, 600), light=.6)
    img = cv2.GaussianBlur(img, (0, 0), 9)

    def f(d):
        icon(d, "Hot beverage", 960, 620 - 10 * math.sin(t * 3), 420 + 30 * ease(lt / 1.2))
        for k in range(3):  # пар
            ph = (t * .6 + k / 3) % 1
            d.ellipse([930 + k * 30 - 20 * ph - 14, 380 - 160 * ph - 14, 930 + k * 30 - 20 * ph + 14, 380 - 160 * ph + 14], fill=(255, 255, 255, int(120 * (1 - ph))))
        kin(d, "кофе из автомата", 960, 900, t, 125.5, 56)
    return ov(img, f)


def s_mgr_cu(ep, t, lt, kw):  # улыбчивый менеджер — крупно
    img = salon(t, (1.12 + .05 * ease(lt / 1.2), 1100, 520), cars=True,
                people=[man("manager", 1150, 1620, 1.45, t, [(0, "rest"), (126.7, "open")], (), "happy", (-1, 0), seed=12)])
    return ov(img, lambda d: kin(d, "улыбчивый менеджер", 70, 120, t, 126.6, 60, anchor="lm"))


def s_coolray(ep, t, lt, kw):  # белый Coolray за стеклом — наезд, блик
    z = 1.5 + .25 * ease(lt / 1.6)
    dst = shift(arr("salon", bg2.salon_bg)[..., :3], -240, 0, 1.04)
    bg2.cars_on(dst, [("coolray", "white", 620, 880, .52)], refl=.18)
    g = (lt - .3) / 1.0
    if 0 <= g <= 1:
        lay = np.zeros((H, W), np.float32); x0 = 380 + 520 * g
        cv2.line(lay, (int(x0), 860), (int(x0 + 50), 640), 1., 30, cv2.LINE_AA); dst += cv2.GaussianBlur(lay, (0, 0), 8)[..., None] * 255 * .45
    img = pf.post(dst, 0, [(620, 560, 700, (255, 240, 210), .35)], 1., (z, 640, 760), teal=.4)

    def f(d):
        kin(d, "белый", 960, 150, t, 127.8, 54)
        kin(d, "GEELY COOLRAY", 960, 240, t, 128.1, 92, YEL)
    return ov(img, f)


def desk_people(t, ep, q=None, dima_expr="neutral", lilya_x=None, mgr_pose=None):
    ppl = [man("dima", 640, 1140, .8, t, (), (), dima_expr, (1, 0), seed=11)]
    mp = mgr_pose or [(0, "rest")]
    talk = say(ep, t, *q) if q else 0.
    ppl.append(man("manager", 1360, 1150, .82, t, mp, (), "happy", (-1, 0), talk, seed=12))
    if lilya_x is not None: ppl.append(man("lilya", lilya_x[0], 1120 + lilya_x[1], .78, t, (), (), "happy", (1, 0), seed=21))
    return ppl


def s_desk(ep, t, lt, kw):  # первый вопрос был не «какую комплектацию»
    z = 1.06 + .05 * ease(lt / 3.6); cx = 1000 - 60 * ease(lt / 3.6)
    img = salon(t, (z, cx, 600), people=desk_people(t, ep), desk=True)

    def f(d):
        kin(d, "первый вопрос:", 960, 130, t, 129.6, 50)
        if t > 131.15:
            kin(d, "«Какую комплектацию хотите?»", 960, 230, t, 131.2, 60, WHITE)
            fw = font(FONT, 60, 900).getlength("«Какую комплектацию хотите?»")
            strike(d, 960 - fw / 2 - 10, 960 + fw / 2 + 10, 232, t, 132.5)
            kin(d, "НЕ ЭТО", 960, 330, t, 132.5, 60, RED, stroke=WHITE)
    return ov(img, f)


def s_question(ep, t, lt, kw):  # «А какой платёж в месяц вам комфортен?» — панч на менеджера
    z = 1.1 if t < 134.3 else 1.3 + .05 * ease((t - 134.3) / 1.5)
    img = salon(t, (z, 1200, 500), people=[man("manager", 1300, 1620, 1.45, t, [(0, "rest"), (134.2, "present")], (), "happy", (-1, 0), say(ep, t, 134.3, 136.3), seed=12)])

    def f(d):
        words = [("А какой", 134.3), ("ПЛАТЁЖ", 134.9), ("в месяц", 135.2), ("вам комфортен?", 135.7)]
        y = 150
        for s, a in words:
            big = s == "ПЛАТЁЖ"
            kin(d, s, 330, y + (20 if big else 0), t, a, 104 if big else 62, YEL if big else WHITE, anchor="mm")
            y += 130 if big else 96
    return ov(img, f)


def s_trick(ep, t, lt, kw):
    img = stat(t, lt)

    def f(d):
        kin(d, "ГЛАВНЫЙ ПРИЁМ", 960, 470, t, 137.3, 130, YEL)
        kin(d, "всей продажи", 960, 610, t, 138.0, 64)
    return ov(img, f)


def s_think(ep, t, lt, kw):  # называешь платёж — перестаёшь думать о цене (Дима крупно)
    img = salon(t, (1.0, 960, 540), cars=True, people=[man("dima", 700, 1640, 1.5, t, (), (), "neutral", (1, -1), seed=11)])
    img = img.copy()

    def f(d):
        u = U(t, 139.1, .3)
        if u > 0:
            fade = 1 - U(t, 141.5, .5)
            card(d, 1380, 360, 560, 170, u * max(.01, fade))
            if fade > .02:
                tx(d, 1380, 330, "цена", 34, (120, 120, 130), w=700, a=255 * fade); tx(d, 1380, 395, "2 520 000 ₽", 72, INK, w=900, a=255 * fade)
            strike(d, 1150, 1610, 395, t, 141.5, RED, 10) if fade > .1 else None
        k = U(t, 140.0, .3)
        if k > 0:
            card(d, 1380, 620, 560, 170, k, (255, 246, 214))
            tx(d, 1380, 590, "платёж", 34, (120, 110, 90), w=700); tx(d, 1380, 655, "44 468 ₽ / мес", 64, (40, 120, 70), w=900)
        kin(d, "перестаёшь думать о цене", 960, 960, t, 140.8, 54)
    return ov(img, f)


def s_morph(ep, t, lt, kw):  # 2,5 млн превращаются в «сорок с чем-то»
    img = stat(t, lt)

    def f(d):
        u = U(t, 143.6, 1.0)
        if t >= 142.5:
            size = int(150 * (1 - .65 * u)); a = 255 * (1 - u * .9)
            d.text((960, 430 - 120 * u), "2 520 000 ₽", font=font(FONT, max(10, size), 900), fill=WHITE + (int(a),), anchor="mm")
            if u > 0:
                for j in range(14):  # «осыпающиеся» цифры
                    ph = min(1, max(0, u * 1.3 - j * .03)); x = 560 + j * 60; y = 430 + 520 * ph ** 2
                    d.text((x, y), "0", font=font(FONT, 60, 800), fill=(200, 210, 230, int(200 * (1 - ph))), anchor="mm")
        kin(d, "«сорок с чем-то»", 960, 560, t, 144.5, 110, YEL)
        kin(d, "в месяц", 960, 690, t, 145.2, 64)
    return ov(img, f)


def phone(d, cx, cy, w, h, rows, extra=None, u_extra=0., title="Банк"):
    d.rounded_rectangle([cx - w / 2 - 18, cy - h / 2 - 18, cx + w / 2 + 18, cy + h / 2 + 18], 70, fill=(22, 24, 30, 255))
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], 54, fill=(246, 247, 250, 255))
    d.rounded_rectangle([cx - 70, cy - h / 2 + 14, cx + 70, cy - h / 2 + 40], 13, fill=(22, 24, 30, 255))
    tx(d, cx - w / 2 + 40, cy - h / 2 + 100, title, 44, INK, "lm", 900); tx(d, cx - w / 2 + 40, cy - h / 2 + 150, "регулярные платежи", 26, (130, 130, 140), "lm", 600)
    y = cy - h / 2 + 230
    for n, v in rows:
        d.rounded_rectangle([cx - w / 2 + 28, y - 44, cx + w / 2 - 28, y + 44], 22, fill=(255, 255, 255, 255), outline=(226, 228, 234, 255), width=2)
        tx(d, cx - w / 2 + 56, y, n, 32, INK, "lm", 700); tx(d, cx + w / 2 - 56, y, v, 32, INK, "rm", 800); y += 108
    if extra and u_extra > 0:
        dx = (1 - ease(u_extra)) * 500
        d.rounded_rectangle([cx - w / 2 + 28 + dx, y - 44, cx + w / 2 - 28 + dx, y + 44], 22, fill=(255, 232, 226, 255), outline=RED + (255,), width=3)
        tx(d, cx - w / 2 + 56 + dx, y, extra[0], 32, RED, "lm", 900); tx(d, cx + w / 2 - 56 + dx, y, extra[1], 32, RED, "rm", 900)


def s_phone(ep, t, lt, kw):  # как подписка, строчка в банковском приложении
    img = salon(t, (1.3, 960, 560), light=.5); img = cv2.GaussianBlur(img, (0, 0), 12)
    img = (img * .6).astype(np.uint8)

    def f(d):
        k = ease(lt / .5); cy = 620 + (1 - k) * 600
        phone(d, 960, cy, 600, 900, [("Музыка", "299 ₽"), ("Кино", "399 ₽"), ("Связь", "650 ₽")], ("Coolray", "44 468 ₽"), U(t, 147.6, .45))
        kin(d, "КАК ПОДПИСКА", 960, 110, t, 146.0, 84, YEL)
    return ov(img, f)


def granta_yard(t, dx_car=0., dima=True, cam=(1.06, 960, 560), dima_pose=None):
    ppl = [man("dima", 420, 1140, .78, t, dima_pose or [(0, "rest")], (), "neutral", (1, 0), seed=11)] if dima else []
    return yard(t, cam, [("granta", "beige", 1000 + dx_car, 1010, .55)], ppl)


def s_granta(ep, t, lt, kw):  # первый взнос: сдал старую «Гранту»
    z = 1.06 + .06 * ease(lt / 2.2); cx = 860 + 160 * ease(lt / 2.2)
    img = granta_yard(t, cam=(z, cx, 580), dima_pose=[(0, "rest"), (150.6, "present")])

    def f(d):
        kin(d, "ПЕРВЫЙ ВЗНОС", 960, 130, t, 149.7, 84, YEL)
        kin(d, "старая «Гранта»", 1010, 440, t, 151.0, 50)
    return ov(img, f)


def s_keys(ep, t, lt, kw):  # вставка: ключи переходят из рук в руки — трейд-ин + накопления
    img = granta_yard(t, dx_car=1600 * ease((t - 152.6) / 1.4) if t > 152.6 else 0, dima=False, cam=(1.0, 960, 560))
    img = cv2.GaussianBlur(img, (0, 0), 6)

    def f(d):
        u = ease(lt / 1.0); x = 420 + 1080 * u; y = 520 - 160 * math.sin(math.pi * u)
        icon(d, "Key", x, y, 260, rot=-30 + 60 * u)
        kin(d, "ТРЕЙД-ИН", 960, 150, t, 151.7, 92, YEL)
        k = U(t, 152.4, .3)
        if k > 0: icon(d, "Money bag", 960, 800, 220 * pop(min(1, (t - 152.4) / .3)))
        kin(d, "+ накопления", 960, 980, t, 152.6, 52)
    return ov(img, f)


def s_504(ep, t, lt, kw):  # вышло 504 000 — 20 %
    img = stat(t, lt)

    def f(d):
        u = U(t, 153.8, 1.1)
        card(d, 960, 520, 1000, 520, U(t, 153.6, .3))
        tx(d, 960, 380, "первый взнос", 40, (110, 110, 120), w=700)
        tx(d, 960, 490, Z.fmt(504000 * u) + " ₽", 120, GREEN, w=900)
        k = U(t, 155.5, .6); x0, x1 = 560, 1360
        d.rounded_rectangle([x0, 620, x1, 680], 30, fill=(230, 232, 238, 255))
        if k > 0: d.rounded_rectangle([x0, 620, x0 + (x1 - x0) * .2 * k + 1, 680], 30, fill=GREEN + (255,))
        kin(d, "20%", x0 + 160, 730, t, 155.5, 64, GREEN, stroke=WHITE)
        tx(d, 1340, 730, "от 2 520 000 ₽", 32, (130, 130, 140), "rm", 700)
    return ov(img, f)


def s_credit(ep, t, lt, kw):  # остальное, больше двух миллионов — в кредит
    img = stat(t, lt)

    def f(d):
        k = (t - 156.7) / .35
        if k > 0: icon(d, "Bank", 960, 380, 340 * pop(min(1, k)))
        kin(d, "2 016 000 ₽", 960, 680, t, 157.9, 120, WHITE)
        kin(d, "В КРЕДИТ", 960, 820, t, 158.8, 90, RED, stroke=WHITE)
    return ov(img, f)


def s_surprise(ep, t, lt, kw):  # и тут первая неожиданность — крэш-зум на Диму
    z = 1.0 + .7 * ease(lt / .25); sx, sy = shake(t, 159.6, 10, .4)
    img = salon(t, (z, 700 + sx, 520 + sy), people=[man("dima", 700, 1640, 1.5, t, [(0, "rest"), (159.6, "shrug")], (), "sad", (0, 0), seed=11)])
    return ov(img, lambda d: kin(d, "НЕОЖИДАННОСТЬ", 1320, 260, t, 160.4, 76, RED, stroke=WHITE))


def s_calc(ep, t, lt, kw):  # платёж выходит под 45 тысяч — экран калькулятора
    img = salon(t, (1.3, 960, 560), light=.5); img = (cv2.GaussianBlur(img, (0, 0), 12) * .6).astype(np.uint8)

    def f(d):
        k = ease(lt / .4); cy = 600 + (1 - k) * 500
        d.rounded_rectangle([660, cy - 420, 1260, cy + 420], 60, fill=(22, 24, 30, 255)); d.rounded_rectangle([680, cy - 400, 1240, cy + 400], 46, fill=(246, 247, 250, 255))
        tx(d, 720, cy - 320, "автокредит · 7 лет", 32, (120, 120, 130), "lm", 700)
        for j, (a, b) in enumerate((("Сумма", "2 016 000 ₽"), ("Ставка", "≈ 19 %"), ("Срок", "84 мес"))):
            tx(d, 720, cy - 230 + j * 70, a, 32, INK, "lm", 600); tx(d, 1200, cy - 230 + j * 70, b, 32, INK, "rm", 800)
        u = U(t, 161.8, 1.2)
        d.rounded_rectangle([720, cy + 40, 1200, cy + 200], 30, fill=(255, 238, 232, 255))
        tx(d, 960, cy + 80, "платёж в месяц", 30, (150, 90, 80), w=700); tx(d, 960, cy + 150, Z.fmt(44468 * u) + " ₽", 74, RED, w=900)
    return ov(img, f)


def s_gauge(ep, t, lt, kw):  # 64 % зарплаты
    img = stat(t, lt)

    def f(d):
        tx(d, 960, 110, "сколько зарплаты уйдёт банку", 46, WHITE, w=800, a=255 * U(t, 163.6, .3))
        card(d, 960, 580, 900, 640, U(t, 163.65, .3))
        u = U(t, 163.9, 1.0)
        Z.gauge(d, 960, 700, 270, .64 * u, RED if u > .7 else AMBER, f"{int(64 * u)}%")
        tx(d, 960, 790, "44 468 ₽ из 70 000 ₽", 40, (80, 80, 90), w=800)
    return ov(img, f)


def s_stamp(ep, t, lt, kw):  # банк кредит не одобрит / одобряют — печать на анкете
    ok = kw.get("ok", False); ts = 187.4 if ok else 167.85
    sx, sy = shake(t, ts, 24, .35)
    img = stat(t, lt, cam_z=1.02)
    img = shift(img.astype(np.float32), sx, sy).astype(np.uint8)

    def f(d):
        k = ease(lt / .35)
        d.rounded_rectangle([600 + sx, 160 + (1 - k) * 400 + sy, 1320 + sx, 1060 + (1 - k) * 400 + sy], 20, fill=(250, 250, 246, 255))
        tx(d, 960 + sx, 240 + (1 - k) * 400 + sy, "АНКЕТА · АВТОКРЕДИТ", 40, INK, w=900)
        rows = (("Заёмщик", "Дима, 31"), ("Доход", "70 000 ₽" if not ok else "125 000 ₽"), ("Платёж", "44 468 ₽"), ("Нагрузка", "64 %" if not ok else "36 %"))
        for j, (a, b) in enumerate(rows):
            y = 340 + j * 80 + (1 - k) * 400 + sy
            tx(d, 680 + sx, y, a, 34, (110, 110, 120), "lm", 600); tx(d, 1240 + sx, y, b, 34, INK, "rm", 800)
        if ok and t > 182: tx(d, 680 + sx, 340 + 4 * 80 + sy, "Созаёмщик", 34, (110, 110, 120), "lm", 600); tx(d, 1240 + sx, 340 + 4 * 80 + sy, "Лиля, 55 000 ₽", 34, INK, "rm", 800)
        if not ok:
            kin(d, "банк", 960, 120, t, 167.1, 50)
        stamp(d, "ОДОБРЕНО" if ok else "НЕ ОДОБРЕНО", GREEN if ok else RED, 960 + sx, 780 + sy, t, ts, 104 if ok else 92)
        if ok and t > ts:  # конфетти
            rng = np.random.default_rng(3)
            for j in range(60):
                ph = t - ts; x = 960 + rng.uniform(-1, 1) * 900 * min(1, ph * 2); y = 780 - rng.uniform(300, 800) * ph + 900 * ph * ph
                c = ((255, 214, 64), (46, 170, 96), (226, 52, 44), (60, 140, 220))[j % 4]
                d.rectangle([x, y, x + 14, y + 8], fill=c + (230,))
    return ov(img, f)


def people_grid(d, t, n_red, a_t, cx=960, cy=560, s=1., only_first=False, e=1.):
    ax, ay = cx - 400, cy - 115  # человек №0 (Дима)
    sx_, sy_ = 960 + (ax - 960) * e, 600 + (ay - 600) * e  # где №0 на экране: от центра к своему месту
    for k in range(10):
        if only_first and k: continue
        x = sx_ + (cx + ((k % 5) - 2) * 200 - ax) * s; y = sy_ + (cy + ((k // 5) - .5) * 230 - ay) * s
        red = k < n_red and t > a_t + k * .12
        col = RED if red else (120, 200, 150)
        d.ellipse([x - 34 * s, y - 100 * s, x + 34 * s, y - 32 * s], fill=col + (255,)); d.rounded_rectangle([x - 56 * s, y - 22 * s, x + 56 * s, y + 80 * s], int(28 * s), fill=col + (255,))


def s_grid(ep, t, lt, kw):  # Дима не один: отъезд камеры до сетки из 10 человек → 69 % отказ
    img = stat(t, lt, cam_z=1.0)
    v = kw.get("v", 0)

    def f(d):
        if v == 0:
            e = ease((t - 169.4) / .9); s = 3.2 - 2.2 * e
            people_grid(d, t, 1, 168.6, 960, 560, s, only_first=t < 169.4, e=e)
            tx(d, 960, 110, "заявки на автокредит", 46, WHITE, w=800, a=255 * U(t, 169.6, .3))
            kin(d, "по данным НБКИ · сентябрь 2026", 960, 980, t, 170.4, 40, (200, 214, 236))
        else:
            tx(d, 960, 110, "заявки на автокредит", 46, WHITE, w=800)
            people_grid(d, t, 7, 172.5, 960, 520, 1.15)
            u = U(t, 172.9, .8); kin(d, f"{int(69 * u)}% — ОТКАЗ", 960, 900, t, 172.9, 92, RED, stroke=WHITE)
    return ov(img, f)


def s_seven(ep, t, lt, kw):
    img = stat(t, lt)

    def f(d):
        kin(d, "7", 760, 520, t, 176.3, 360, RED, stroke=WHITE)
        kin(d, "из 10", 1140, 560, t, 176.7, 150, WHITE)
        kin(d, "почти", 960, 200, t, 175.8, 64, (200, 214, 236))
    return ov(img, f)


def s_mgr_idea(ep, t, lt, kw):  # но у менеджера готовое решение
    img = salon(t, (1.15, 1150, 520), people=[man("manager", 1150, 1620, 1.45, t, [(0, "rest"), (178.5, "up")], (), "happy", (-1, 0), seed=12)])

    def f(d):
        k = (t - 178.6) / .3
        if k > 0: icon(d, "Light bulb", 1560, 300, 220 * pop(min(1, k)), rot=8 * math.sin(t * 4))
        kin(d, "ГОТОВОЕ РЕШЕНИЕ", 70, 130, t, 178.6, 72, YEL, anchor="lm")
    return ov(img, f)


def s_desk2(ep, t, lt, kw):  # «давайте добавим супругу созаёмщиком»
    img = salon(t, (1.2, 1180, 520), people=desk_people(t, ep, (179.8, 181.9), mgr_pose=[(0, "rest"), (179.8, "present")]), desk=True)

    def f(d):
        bubble(d, "Давайте добавим супругу", 820, 260, t - 179.85, tail=(300, 160), size=48)
        kin(d, "СОЗАЁМЩИКОМ", 820, 420, t, 181.0, 72, YEL)
    return ov(img, f)


def s_lilya(ep, t, lt, kw):  # Лиля входит
    lx, bob = Z.walk(t, 181.9, -260, 330, 1.8)
    cx = 760 + 200 * ease(lt / 3)
    img = salon(t, (1.08, cx, 580), people=desk_people(t, ep, lilya_x=(lx, bob), dima_expr="happy" if t > 182.6 else "neutral"), desk=True)

    def f(d):
        kin(d, "ЛИЛЯ", 70, 120, t, 182.1, 84, YEL, anchor="lm")
        kin(d, "администратор в клинике", 70, 210, t, 182.6, 46, anchor="lm")
        if t > 183.75: icon(d, "Hospital", 1730, 200, 180 * pop(min(1, (t - 182.6) / .3)))
        kin(d, "55 000 ₽", 70, 300, t, 183.8, 70, GREEN, stroke=WHITE, anchor="lm")
    return ov(img, f)


def s_sum(ep, t, lt, kw):  # вместе — 125 000
    img = stat(t, lt)

    def f(d):
        kin(d, "Дима", 560, 340, t, 185.0, 46, (200, 214, 236)); kin(d, "70 000", 560, 430, t, 185.0, 90)
        kin(d, "+", 960, 430, t, 185.1, 90, YEL)
        kin(d, "Лиля", 1360, 340, t, 185.0, 46, (200, 214, 236)); kin(d, "55 000", 1360, 430, t, 185.2, 90)
        kin(d, "= 125 000 ₽", 960, 640, t, 185.8, 140, GREEN, stroke=WHITE)
    return ov(img, f)


# ---------------- монтажный лист: (старт, сцена, переход, kw) ----------------
SHOTS = [
    (122.30, s_open, "cut", {}), (125.40, s_coffee, "whip", {}), (126.50, s_mgr_cu, "whip", {}), (127.70, s_coolray, "whip", {}),
    (129.30, s_desk, "whip", {}), (133.00, s_question, "whipv", {}), (136.70, s_trick, "zoom", {}), (139.00, s_think, "whip", {}),
    (142.40, s_morph, "zoom", {}), (145.80, s_phone, "whipv", {}), (149.40, s_granta, "whip", {}), (151.60, s_keys, "whip", {}),
    (153.60, s_504, "zoom", {}), (156.65, s_credit, "whip", {}), (159.50, s_surprise, "cut", {}), (161.30, s_calc, "whipv", {}),
    (163.55, s_gauge, "zoom", {}), (165.95, s_stamp, "whip", {}), (168.60, s_grid, "zoomout", {"v": 0}), (172.35, s_grid, "cut", {"v": 1}),
    (175.65, s_seven, "whip", {}), (177.60, s_mgr_idea, "whip", {}), (179.70, s_desk2, "whip", {}), (181.95, s_lilya, "whip", {}),
    (184.95, s_sum, "zoom", {}), (186.55, s_stamp, "whip", {"ok": True}),
]
TR = .28


def shot_at(t):
    k = 0
    for j, s in enumerate(SHOTS):
        if s[0] <= t: k = j
    return k


def render_shot(ep, k, t):
    st, fn, tr, kw = SHOTS[k]
    return np.asarray(fn(ep, t, t - st, kw))


def mblur(img, dx, dy):
    k = int(max(abs(dx), abs(dy))) | 1
    if k < 3: return img
    ker = np.zeros((k, k), np.float32)
    if abs(dx) >= abs(dy): ker[k // 2, :] = 1
    else: ker[:, k // 2] = 1
    return cv2.filter2D(img, -1, ker / k)


def frame(ep, i):
    t = i / F.FPS
    k = shot_at(t); st, fn, tr, kw = SHOTS[k]; u = (t - st) / TR
    cur = render_shot(ep, k, t)
    if k == 0 or u >= 1 or tr == "cut": return cur
    prev = render_shot(ep, k - 1, t)
    e = ease(u)
    if tr in ("whip", "whipv"):  # вжух: старый кадр уезжает, новый въезжает, смаз по движению
        v = tr == "whipv"; D = (H if v else W)
        a = shift(prev.astype(np.float32), 0 if v else -D * e, -D * e if v else 0)
        b = shift(cur.astype(np.float32), 0 if v else D * (1 - e), D * (1 - e) if v else 0)
        out = np.where((np.arange(W)[None, :, None] < W * (1 - e)) if not v else (np.arange(H)[:, None, None] < H * (1 - e)), a, b)
        sp = 260 * math.sin(math.pi * u)
        out = mblur(out, 0 if v else sp, sp if v else 0)
        return np.clip(out, 0, 255).astype(np.uint8)
    if tr == "zoom":  # сквозной зум: влетаем в центр старого кадра, новый проявляется
        a = shift(prev.astype(np.float32), 0, 0, 1 + 2.2 * e); b = shift(cur.astype(np.float32), 0, 0, .8 + .2 * e)
        out = a * (1 - e) + b * e
        out = cv2.addWeighted(out, .6, cv2.GaussianBlur(out, (0, 0), 14 * math.sin(math.pi * u) + .1), .4, 0)
        return np.clip(out, 0, 255).astype(np.uint8)
    if tr == "zoomout":  # отъезд: новый кадр «вырастает» из точки
        b = shift(cur.astype(np.float32), 0, 0, 2.5 - 1.5 * e); a = prev.astype(np.float32)
        return np.clip(a * (1 - e) + b * e, 0, 255).astype(np.uint8)
    return cur


# ---------------- звук ----------------
def events():
    E = []
    for st, fn, tr, kw in SHOTS[1:]:
        if tr in ("whip", "whipv"): E.append((st - .1, f"whoosh{len(E) % 3}", .55))
        elif tr == "zoom": E += [(st - .9, "riser", .45), (st, "hit", .7)]
        elif tr == "zoomout": E.append((st, "whoosh2", .6))
    pops = [122.5, 124.1, 125.5, 126.6, 128.1, 129.6, 131.2, 134.9, 137.3, 138.0, 140.0, 140.8, 144.5, 146.0, 149.7, 151.7, 152.6,
            155.5, 157.9, 158.8, 160.4, 170.4, 176.3, 176.7, 178.6, 181.0, 182.1, 183.8, 185.0, 185.1, 185.2, 185.8]
    E += [(p - .03, "pop2", .5) for p in pops]
    E += [(132.5, "paper", .5), (130.0, "typing", .5), (134.3, "tap", .5), (147.6, "notif", .8), (144.4, "cash", .5),
          (150.7, "door", .7), (152.7, "engine", .5), (153.2, "drive", .6), (151.7, "coins", .25), (154.0, "coins", .45), (155.5, "cash", .5),
          (156.7, "hit", .4), (159.6, "hit", .8), (161.8, "typing", .5), (163.9, "riser", .3), (165.0, "buzzer", .25),
          (167.85, "stamp", 1.), (167.95, "buzzer", .5), (172.5, "tick2", .5), (172.62, "tick2", .5), (172.74, "tick2", .5), (172.86, "tick2", .5),
          (172.98, "tick2", .5), (173.1, "tick2", .5), (173.22, "tick2", .5), (176.3, "hit", .6), (178.6, "notif", .4),
          (182.0, "door", .3), (185.8, "cash", .6), (186.9, "pen", .6), (187.4, "stamp", 1.), (187.45, "success", .8)]
    return E


def amb_track(n, sr):
    out = np.zeros(n, np.float32)
    zones = [(122.3, 136.7, "salon"), (139.0, 142.4, "salon"), (149.4, 153.6, "yard"), (159.5, 161.3, "salon"), (177.6, 185.0, "salon")]
    for a, b, kd in zones:
        x = sfx2.ambience(kd, b - a + .6); i0 = int((a - T0) * sr); L = min(len(x), n - i0)
        if L > 0:
            w = np.ones(L, np.float32); f = int(.3 * sr); w[:f] = np.linspace(0, 1, f); w[-f:] = np.linspace(1, 0, f); out[i0:i0 + L] += x[:L] * w
    return out


def audio(ep, out):
    sr = 44100; n = int((T1 - T0) * sr)
    v = F.load_wav(ep.voice, sr)[int(T0 * sr):int(T0 * sr) + n]; voice = np.zeros(n, np.float32); voice[:len(v)] = v
    m = F.music_track(ep, sr, int(ep.total * sr))[int(T0 * sr):int(T0 * sr) + n]
    env = np.convolve(np.abs(voice), np.ones(sr // 12) / (sr // 12), "same")
    duck = 1 - .55 * np.clip(env / (np.percentile(env, 95) * .35 + 1e-6), 0, 1)
    tt = np.arange(n) / sr; fade = np.clip(tt / .4, 0, 1) * np.clip((T1 - T0 - tt) / .6, 0, 1)
    fx = np.zeros(n, np.float32); cache = {}
    for t0, kd, g in events():
        if kd not in cache: cache[kd] = sfx2.sfx(kd).astype(np.float32)
        x = cache[kd] * g; i0 = int((t0 - T0) * sr)
        if i0 < 0: x = x[-i0:]; i0 = 0
        L = min(len(x), n - i0)
        if L > 0: fx[i0:i0 + L] += x[:L]
    mix = voice * .95 + m * .08 * duck * fade + fx * .5 + amb_track(n, sr) * .5 * fade
    mix = mix / max(1, np.max(np.abs(mix)) / .97)
    with wave.open(out, "w") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes((mix * 32767).astype(np.int16).tobytes())


def _worker(args):
    ep_dir, lo, hi, seg = args
    ep = F.Ep(ep_dir)
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(F.FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", seg], stdin=subprocess.PIPE)
    for i in range(lo, hi):
        p.stdin.write(np.ascontiguousarray(frame(ep, i)).tobytes())
        if (i - lo) % 150 == 0: print(f"  [{os.path.basename(seg)}] {i - lo}/{hi - lo}", flush=True)
    p.stdin.close(); p.wait()


def render(ep_dir, out):
    ep = F.Ep(ep_dir); a, b = int(T0 * F.FPS), int(T1 * F.FPS)
    for k in range(len(SHOTS)): pass
    # прогрев кэшей слоёв в главном процессе, чтобы воркеры не рисовали одно и то же
    frame(ep, int(126 * F.FPS)); frame(ep, int(150 * F.FPS))
    tmp = os.path.splitext(out)[0] + "_parts"; os.makedirs(tmp, exist_ok=True)
    procs = 2; bnd = [a + (b - a) * k // procs for k in range(procs + 1)]
    jobs = [(ep_dir, bnd[k], bnd[k + 1], os.path.join(tmp, f"seg{k}.mp4")) for k in range(procs)]
    import multiprocessing as mp
    ps = [mp.get_context("fork").Process(target=_worker, args=(j,)) for j in jobs]
    for p in ps: p.start()
    for p in ps:
        p.join()
        if p.exitcode: raise SystemExit("worker failed")
    lst = os.path.join(tmp, "list.txt"); open(lst, "w").write("".join(f"file '{os.path.abspath(j[3])}'\n" for j in jobs))
    wav = os.path.join(tmp, "mix.wav"); audio(ep, wav)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-map_metadata", "-1", "-shortest", out], check=True)
    print("done", out)


if __name__ == "__main__":
    cmd, ep = sys.argv[1], sys.argv[2].rstrip("/")
    if cmd == "render": render(ep, sys.argv[3])
    elif cmd == "still":
        e = F.Ep(ep)
        for k, tt in enumerate(sys.argv[3].split(",")):
            Image.fromarray(frame(e, int(float(tt) * F.FPS))).save(sys.argv[4].replace(".jpg", f"_{k}.jpg"), quality=85)
        print("ok")
