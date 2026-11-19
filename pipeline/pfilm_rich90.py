"""long03 «Сколько нужно накопить, чтобы быть богаче 90% россиян?» — монтаж «минута v2» на весь ролик.
Все времена — от слов озвучки (ep.at(реплика, "фраза")), поэтому лист работает и на черновых таймингах
(pipeline/fake_timing.py), и на настоящей озвучке.

    python3 pipeline/pfilm_rich90.py render episodes/long03_rich90 out.mp4 [от_с до_с]
    python3 pipeline/pfilm_rich90.py still  episodes/long03_rich90 12.5,40 /tmp/s.jpg
    python3 pipeline/pfilm_rich90.py sheet  episodes/long03_rich90 /tmp/sheet.jpg      # по кадру из каждого шота
"""
import math, os, sys, subprocess, wave
import numpy as np, cv2
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import flat16 as F
import pfilm as pf
import pfilm_cars as C
import pfilm_cars_full as Z
import pfilm_minute as M
import pfilm_bros as B
import bg2, bg3, sfx2
from pfilm import W, H, ease, pop, font, FONT, chip, overlay
from pfilm_minute import kin, icon, strike, stamp, shake, card, tx, shift, man, U

GREEN, RED, AMBER, INK, WHITE, YEL, BLUE = (46, 170, 96), (226, 52, 44), (240, 170, 40), (24, 26, 32), (250, 249, 246), (255, 214, 64), (120, 180, 255)
SOFT = (200, 214, 236)
ROOT = os.path.dirname(HERE)
_EP = {}


def A(ep, li, ph=None):
    k = (li, ph)
    if k not in _EP:
        try: _EP[k] = ep.at(li, ph)
        except KeyError:                       # слово-с-дефисом и т. п.: ищем по началу первого слова фразы
            from noir import norm
            p0 = norm(ph.split()[0]); ws = ep.lw[li]
            hit = next((w for w in ws if norm(w["word"]).startswith(p0)), None)
            if hit is None: print(f"!! фразы {ph!r} нет в реплике {li} — беру начало реплики", flush=True)
            _EP[k] = hit["start"] if hit else ep.lines[li]["start"]
    return _EP[k]


def fmt(v): return Z.fmt(v)


def rub(v): return fmt(v) + " ₽"


# ---------------- окружения ----------------
def landing(t, cam=(1., 960, 540), people=(), light=1.):
    z, cx, cy = cam; px = cx - 960
    dst = shift(M.arr("landing", bg3.landing_bg)[..., :3], px * .25, 0, 1.02)
    for fn in people: fn(dst)
    return pf.post(dst, 0, [(960, 120, 900, (255, 236, 190), .35 * light)], .97, cam, teal=.35)


FLAT_TINT = {"dima": (.72, .78, .95), "lilya": (1.06, 1.0, .9), "rustam": (.96, 1.0, 1.02)}


def flat(kind, t, cam=(1., 960, 540), people=(), blur=0, dark=1.):
    z, cx, cy = cam; px = cx - 960
    dst = shift(M.arr("kitchen", bg2.kitchen_bg)[..., :3], px * .4, 0, 1.03) * np.array(FLAT_TINT[kind], np.float32)
    for fn in people: fn(dst)
    img = pf.post(dst, 0, [(960, 260, 800, (255, 226, 170), .3)], .95 * dark, cam, teal=.45)
    if blur: img = (cv2.GaussianBlur(img, (0, 0), blur) * .62).astype(np.uint8)
    return img


def stat(t, lt, z=None): return M.stat(t, lt, z)


def dark(t, lt):
    return pf.post(bg3.dark_bg(), 0, (), 1., (1 + .02 * ease(lt / 4), 960, 540), teal=.2)


def study(ep, t, cam=(1., 900, 520), seq=(), expr="neutral", cx=700):
    dst = C.bgarr("bg_study", B.bg_study).copy()
    C.mad_at(dst, ep, t, cx, 1.0, seq, expr)
    return pf.post(dst, 0, [(300, 560, 700, (255, 210, 140), .3)], .85, cam)


def hero(kind, x, y, s, t, R=(), expr="neutral", look=(0, 0), seed=0):
    return man(kind, x, y, s, t, R, (), expr, look, 0., seed or {"dima": 11, "lilya": 21, "rustam": 31}[kind])


def src(d, s): tx(d, 960, 1040, "источник: " + s, 24, (170, 184, 206), w=500)


_TG = {}


def tg_card(d, x, y, u, k=1.):
    if u <= 0: return
    if "c" not in _TG: _TG["c"] = Image.open(os.path.join(ROOT, "assets", "mad_tg_card.png")).convert("RGBA")
    im = _TG["c"]; s = k * (.6 + .4 * pop(min(1, u)))
    im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    if u < 1: a = im.getchannel("A").point(lambda v: int(v * min(1, u * 2))); im.putalpha(a)
    d._image.alpha_composite(im, (int(x - im.width / 2), int(y - im.height / 2)))


def tag(d, x, y, s, u, col=YEL, fg=INK, size=56, rot=0.):
    """ценник-бирка над дверью/героем."""
    if u <= 0: return
    k = max(.2, pop(min(1, u))); f = font(FONT, max(8, int(size * k)), 900); w = f.getlength(s)
    lay = Image.new("RGBA", (int(w + 90 * k), int(size * k * 1.7)), (0, 0, 0, 0)); dd = ImageDraw.Draw(lay)
    dd.rounded_rectangle([4, 4, lay.width - 4, lay.height - 4], int(18 * k), fill=col + (255,), outline=(30, 30, 30, 255), width=4)
    dd.ellipse([18 * k, lay.height / 2 - 9 * k, 36 * k, lay.height / 2 + 9 * k], fill=(30, 30, 30, 255))
    dd.text((lay.width / 2 + 12 * k, lay.height / 2), s, font=f, fill=fg + (255,), anchor="mm")
    if rot: lay = lay.rotate(rot, Image.BICUBIC, expand=True)
    d._image.alpha_composite(lay, (int(x - lay.width / 2), int(y - lay.height / 2)))


def counter(d, x, y, v, t, t0, dur, size, col=WHITE, prefix="", suffix=" ₽", stroke=(18, 18, 22)):
    if t < t0: return
    u = ease((t - t0) / dur); s = prefix + fmt(v * u) + suffix
    kin(d, s, x, y, t, t0, size, col, stroke)


def bar(d, x, y0, w, hmax, frac, col, label, val, t, t0, a_lab=True):
    u = U(t, t0, .7); h = hmax * frac * u
    if u <= 0: return
    d.rounded_rectangle([x - w / 2, y0 - h, x + w / 2, y0], 14, fill=col + (255,))
    tx(d, x, y0 - h - 50, val, 46, WHITE, w=900, a=255 * min(1, u * 2))
    if a_lab: tx(d, x, y0 + 46, label, 30, SOFT, w=600, a=255 * min(1, u * 2))


def grid(d, t, n, n_on, a_t, cols=10, cx=960, cy=520, cell=120, col_on=RED, col_off=(120, 200, 150), s=1.):
    rows = (n + cols - 1) // cols
    for k in range(n):
        x = cx + ((k % cols) - (cols - 1) / 2) * cell; y = cy + ((k // cols) - (rows - 1) / 2) * cell * 1.15
        on = k < n_on and t > a_t + k * .06
        c = col_on if on else col_off; r = cell * .17 * s
        d.ellipse([x - r, y - r * 2.9, x + r, y - r * .9], fill=c + (255,)); d.rounded_rectangle([x - r * 1.6, y - r * .6, x + r * 1.6, y + r * 2.3], int(r * .8), fill=c + (255,))


def door_glow(d, x, u, col=YEL):
    if u <= 0: return
    d.rounded_rectangle([x - 182, 238, x + 182, 894], 18, outline=col + (int(230 * u),), width=10)


# ---------------- ХУК ----------------
def s_hook_a(ep, t, lt, kw):
    img = dark(t, lt)

    def f(d):
        kin(d, "богаче 96% вкладчиков", 960, 380, t, A(ep, 0, "богаче") - .05, 104, YEL)
        kin(d, "$1 000 000", 960, 600, t, A(ep, 0, "миллион"), 150, WHITE)
        fw = font(FONT, 150, 900).getlength("$1 000 000")
        strike(d, 960 - fw / 2 - 20, 960 + fw / 2 + 20, 604, t, A(ep, 0, "долларов") + .15, RED, 16)
        kin(d, "НЕ НУЖЕН", 960, 760, t, A(ep, 0, "долларов") + .2, 70, RED, stroke=WHITE)
    return overlay(img, f)


def s_hook_b(ep, t, lt, kw):
    img = dark(t, lt)

    def f(d):
        k = (t - A(ep, 0, "инженер")) / .3
        if k > 0: icon(d, "Man factory worker", 560, 520, 360 * pop(min(1, k)))
        kin(d, "обычный инженер", 1240, 380, t, A(ep, 0, "обычный"), 64)
        kin(d, "9 ЛЕТ", 1240, 520, t, A(ep, 0, "девять"), 170, YEL)
        for j, (w, ph) in enumerate((("без бизнеса", "бизнеса"), ("без наследства", "наследства"))):
            a = A(ep, 0, ph); kin(d, w, 1240, 700 + j * 90, t, a - .1, 56, SOFT)
            if t > a + .2:
                fw = font(FONT, 56, 900).getlength(w); strike(d, 1240 - fw / 2 - 10, 1240 + fw / 2 + 10, 702 + j * 90, t, a + .2, RED, 8)
    return overlay(img, f)


def s_landing_wide(ep, t, lt, kw):
    li = 1; z = 1.25 - .23 * ease(lt / 3.5); cy = 620 - 80 * ease(lt / 3.5)
    img = landing(t, (z, 960, cy))

    def f(d):
        kin(d, "ОДИН ПОДЪЕЗД", 960, 130, t, A(ep, li, "Один"), 80, YEL)
        kin(d, "три двери", 960, 220, t, A(ep, li, "Три"), 56)
    return overlay(img, f)


DOOR = {"dima": 470, "lilya": 960, "rustam": 1450}
SAL = {"dima": 70000, "lilya": 120000, "rustam": 95000}


def s_door(ep, t, lt, kw):
    who, li = kw["who"], kw["li"]; x = DOOR[who]
    z = 1.42 + .08 * ease(lt / 2.5)
    a_name = A(ep, li, kw["name"])
    ppl = [hero(who, x, 1140, .82, t, [(0, "rest"), (a_name, "present" if who != "dima" else "shrug")], "happy" if who == "lilya" else "neutral", (0, 0))] if t > a_name - .4 else []
    img = landing(t, (z, x, 640), ppl)

    def f(d):
        kin(d, kw["label"], 960, 140, t, a_name, 92, YEL)
        tag(d, 1500, 320, rub(SAL[who]), U(t, A(ep, li, kw["sal"]), .35), (255, 236, 150), size=60)
    return overlay(img, f)


def s_who(ep, t, lt, kw):
    li = 5; img = landing(t, (1.0 + .04 * ease(lt / 4), 960, 540),
                          [hero(k, DOOR[k], 1150, .62, t, (), "happy" if k == "lilya" else "neutral") for k in DOOR])

    def f(d):
        for k in DOOR: tag(d, DOOR[k], 170, rub(SAL[k]), 1., (255, 236, 150), size=44)
        kin(d, "КТО БОГАЧЕ ВСЕХ?", 960, 70, t, A(ep, li, "кто"), 72, WHITE)
        door_glow(d, 960, U(t, A(ep, li, "Кажется"), .3))
        kin(d, "она же больше всех зарабатывает", 960, 1010, t, A(ep, li, "Она"), 44, YEL)
    return overlay(img, f)


def s_twist(ep, t, lt, kw):
    li = 6; img = stat(t, lt)

    def f(d):
        kin(d, "на самом деле", 960, 110, t, A(ep, li, "на"), 50, SOFT)
        y0 = 760
        bar(d, 620, y0, 200, 480, 2.5 / 6, (255, 170, 190), "Лиля", "2,5 млн", t, A(ep, li, "Лили"))
        bar(d, 980, y0, 200, 480, 1., GREEN, "Рустам", "6 млн", t, A(ep, li, "Рустам"))
        kin(d, "×2,4", 1400, 420, t, A(ep, li, "половиной"), 150, YEL)
        if t > A(ep, li, "Дима") - .1:
            u = U(t, A(ep, li, "Дима"), .4)
            d.line([(400, y0), (1520, y0)], fill=WHITE + (255,), width=4)
            d.rounded_rectangle([1260, y0, 1440, y0 + 120 * u], 14, fill=RED + (255,))
            tx(d, 1350, y0 + 160, "Дима < 0", 44, RED, w=900, a=255 * u)
    return overlay(img, f)


def s_question(ep, t, lt, kw):
    li = 7; img = stat(t, lt)

    def f(d):
        kin(d, "СКОЛЬКО НАКОПИТЬ,", 960, 330, t, A(ep, li, "сколько"), 96, WHITE)
        kin(d, "чтобы быть богаче 90%", 960, 460, t, A(ep, li, "чтобы"), 76, YEL)
        a = A(ep, li, "зарплата")
        tag(d, 960, 700, "ЗАРПЛАТА", U(t, a, .3), (255, 236, 150), size=64)
        if t > a + .5:
            strike(d, 760, 1160, 700, t, A(ep, li, "почти"), RED, 14)
            kin(d, "почти ничего не решает", 960, 840, t, A(ep, li, "почти"), 54, SOFT)
    return overlay(img, f)


# ---------------- ТГ-БАЙТ ① ----------------
def s_bait(ep, t, lt, kw):
    li0 = 8; a_tg = A(ep, 9, "Telegram"); a_link = A(ep, 10)
    img = study(ep, t, (1.0 + .03 * ease(lt / 8), 900, 520), [(0, "present"), (a_tg, "rest"), (a_link, "point")], cx=620)

    def f(d):
        chip(d, "Мэд Инвестор", 60, 90, lt / .3, 50, "black")
        chip(d, "учу считать деньги так, чтобы богатеть", 60, 172, (t - A(ep, li0, "учу")) / .3, 40, "white")
        sh = 8 * math.sin((t - a_link) * 40) * max(0, 1 - (t - a_link) / .4) if t > a_link else 0
        tg_card(d, 1450 + sh, 470, (t - a_tg) / .45, 1.25)
        for j, (w, ph) in enumerate((("сколько откладываю", "откладываю"), ("во что вкладываю", "вкладываю"), ("что вышло", "вышло"))):
            chip(d, w, 1140, 760 + j * 70, (t - A(ep, 9, ph)) / .25, 36, "green" if j == 2 else "white")
        if t > a_link: chip(d, "ссылка — первой строкой в описании ↓", 1450, 990, (t - a_link) / .3, 40, "red", "c")
    return overlay(img, f)


# ---------------- ГЛАВА 1 ----------------
def s_words(ep, t, lt, kw):
    li = 11; img = stat(t, lt)

    def f(d):
        a1, a2 = A(ep, li, "Зарплата"), A(ep, li, "Богатство")
        k = (t - a1) / .3
        if k > 0: icon(d, "Money with wings", 560, 430, 280 * pop(min(1, k)))
        kin(d, "ЗАРПЛАТА", 560, 640, t, a1, 70, WHITE); kin(d, "сколько приходит", 560, 730, t, A(ep, li, "приходит") - .2, 44, SOFT)
        k = (t - a2) / .3
        if k > 0: icon(d, "Money bag", 1360, 430, 280 * pop(min(1, k)))
        kin(d, "БОГАТСТВО", 1360, 640, t, a2, 70, YEL); kin(d, "сколько остаётся", 1360, 730, t, A(ep, li, "остаётся") - .2, 44, YEL)
    return overlay(img, f)


ASSETS = (("квартиру", "House", "квартира"), ("машину", "Automobile", "машина"), ("вкладах", "Bank", "вклады"), ("акции", "Chart increasing", "акции"))
DEBTS = (("ипотеку", "ипотека"), ("кредиты", "кредиты"), ("кредитки", "кредитки"))


def s_have(ep, t, lt, kw):
    li = 12; img = stat(t, lt)

    def f(d):
        kin(d, "ЕСТЬ", 480, 120, t, A(ep, li, "Берёшь"), 70, GREEN, stroke=WHITE)
        for j, (ph, ic, lab) in enumerate(ASSETS):
            a = A(ep, li, ph); k = (t - a) / .3; y = 290 + j * 175
            if k > 0: icon(d, ic, 330, y, 130 * pop(min(1, k)))
            kin(d, lab, 560, y, t, a, 48)
        kin(d, "ДОЛЖЕН", 1440, 120, t, A(ep, li, "вычитаешь"), 70, RED, stroke=WHITE)
        for j, (ph, lab) in enumerate(DEBTS):
            kin(d, "− " + lab, 1440, 300 + j * 150, t, A(ep, li, ph), 56, (255, 150, 140))
    return overlay(img, f)


def s_formula(ep, t, lt, kw):
    li = 12; img = stat(t, lt)

    def f(d):
        a = A(ep, li, "осталось")
        kin(d, "ЕСТЬ", 330, 470, t, a - .3, 84, GREEN, stroke=WHITE); kin(d, "−", 560, 470, t, a - .2, 84)
        kin(d, "ДОЛЖЕН", 850, 470, t, a - .1, 84, RED, stroke=WHITE); kin(d, "=", 1160, 470, t, a, 84)
        kin(d, "КАПИТАЛ", 1520, 470, t, A(ep, li, "капитал"), 84, YEL)
        kin(d, "по нему считают, кто богатый", 960, 700, t, A(ep, li, "Именно"), 52, SOFT)
    return overlay(img, f)


def s_ubs(ep, t, lt, kw):
    li = 13; img = stat(t, lt)

    def f(d):
        kin(d, "неравенство богатства", 960, 140, t, A(ep, li, "неравных"), 52, SOFT)
        a = A(ep, li, "второе")
        kin(d, "2-е", 640, 450, t, a, 240, YEL); kin(d, "место в мире", 1180, 410, t, a + .2, 64, anchor="lm")
        kin(d, "Джини 0,82", 1180, 500, t, a + .4, 48, SOFT, anchor="lm")
        src(d, "UBS Global Wealth Report 2026")
    return overlay(img, f)


def s_millionaires(ep, t, lt, kw):
    li = 13; img = stat(t, lt)

    def f(d):
        a = A(ep, li, "Долларовых")
        k = (t - a) / .3
        if k > 0: icon(d, "Money bag", 960, 300, 220 * pop(min(1, k)))
        counter(d, 960, 520, 447000, t, A(ep, li, "четыреста"), 1.0, 130, YEL, suffix="")
        kin(d, "долларовых миллионеров", 960, 640, t, a + .2, 52)
        kin(d, "меньше 0,5% взрослых", 960, 820, t, A(ep, li, "меньше"), 76, RED, stroke=WHITE)
        src(d, "UBS Global Wealth Report 2026")
    return overlay(img, f)


def s_avg(ep, t, lt, kw):
    li = 14; img = stat(t, lt)

    def f(d):
        y = 560; d.line([(260, y), (1660, y)], fill=SOFT + (255,), width=6)
        u = U(t, A(ep, li, "Так"), .4)
        tx(d, 300, y + 70, "Дима", 40, SOFT, w=700, a=255 * u); tx(d, 1620, y + 70, "миллионер", 40, SOFT, w=700, a=255 * u)
        if u > 0: d.ellipse([280, y - 20, 320, y + 20], fill=RED + (255,)); d.ellipse([1600, y - 20, 1640, y + 20], fill=YEL + (255,))
        a = A(ep, li, "посередине")
        kin(d, "«средний россиянин»", 960, y - 140, t, A(ep, li, "средний"), 60)
        if t > a: kin(d, "НЕ ЗДЕСЬ", 960, y - 40, t, a, 64, RED, stroke=WHITE)
        kin(d, "начнём с первой двери", 960, 860, t, A(ep, li, "Начнём"), 56, YEL)
    return overlay(img, f)


# ---------------- ДИМА ----------------
def s_dima_intro(ep, t, lt, kw):
    li = 15; z = 1.08 + .06 * ease(lt / 4); cx = 900 + 80 * ease(lt / 4)
    img = flat("dima", t, (z, cx, 560), [hero("dima", 760, 1150, .86, t, [(0, "rest"), (A(ep, li, "Семьдесят"), "present")])])

    def f(d):
        kin(d, "ДИМА, 28", 1160, 150, t, A(ep, li, "Дима"), 84, YEL, anchor="lm")
        kin(d, "курьер", 1160, 240, t, A(ep, li, "курьер"), 50, WHITE, anchor="lm")
        k = (t - A(ep, li, "курьер")) / .3
        if k > 0: icon(d, "Package", 1700, 230, 150 * pop(min(1, k)))
        tag(d, 1340, 380, "70 000 ₽", U(t, A(ep, li, "Семьдесят"), .3), (255, 236, 150), size=56)
    return overlay(img, f)


def s_dima_rent(ep, t, lt, kw):
    li = 15; img = flat("dima", t, (1.3, 960, 560), blur=10)

    def f(d):
        a = A(ep, li, "съёмная")
        k = (t - A(ep, li, "Квартира")) / .3
        if k > 0: icon(d, "Key", 600, 470, 260 * pop(min(1, k)), rot=-20)
        kin(d, "съёмная", 600, 700, t, a, 66, WHITE)
        kin(d, "−25 000 ₽ / мес", 600, 800, t, A(ep, li, "двадцать"), 58, (255, 150, 140))
        b = A(ep, li, "велосипед"); k = (t - b) / .3
        if k > 0: icon(d, "Bicycle", 1340, 500, 300 * pop(min(1, k)))
        kin(d, "машины нет", 1340, 720, t, A(ep, li, "Машины"), 56, SOFT)
    return overlay(img, f)


def s_dima_phone(ep, t, lt, kw):
    li = 16; img = flat("dima", t, (1.3, 960, 560), blur=12)

    def f(d):
        k = ease(lt / .45); cy = 600 + (1 - k) * 600
        M.phone(d, 960, cy, 620, 860, [("Карта", "+15 000 ₽")], ("Кредитка", "−120 000 ₽"), U(t, A(ep, li, "кредитке"), .45), title="Банк")
        for j, (w, ph) in enumerate((("новый телефон", "телефон"), ("«до зарплаты»", "до"), ("проценты", "проценты"))):
            chip(d, w, 1320, 520 + j * 90, (t - A(ep, li, ph)) / .25, 42, "red" if j == 2 else "white")
        k2 = (t - A(ep, li, "телефон")) / .3
        if k2 > 0: icon(d, "Mobile phone", 1700, 300, 160 * pop(min(1, k2)))
    return overlay(img, f)


def s_dima_eq(ep, t, lt, kw):
    li = 17; img = stat(t, lt)

    def f(d):
        kin(d, "капитал Димы", 960, 150, t, A(ep, li, "Считаем"), 56, SOFT)
        kin(d, "15 000", 520, 420, t, A(ep, li, "пятнадцать"), 100, GREEN, stroke=WHITE)
        kin(d, "−", 800, 420, t, A(ep, li, "минус"), 100)
        kin(d, "120 000", 1120, 420, t, A(ep, li, "сто"), 100, (255, 150, 140))
        a = A(ep, li, "сто пять"); sx, sy = shake(t, a + .3, 14, .35)
        kin(d, "= −105 000 ₽", 960 + sx, 640 + sy, t, a, 140, RED, stroke=WHITE)
    return overlay(img, f)


def s_dima_owes(ep, t, lt, kw):
    li = 17; a = A(ep, li, "Если")
    img = flat("dima", t, (1.4 + .08 * ease(lt / 3), 760, 470), [hero("dima", 760, 1150, .86, t, [(0, "rest"), (a, "shrug")], "sad")])

    def f(d):
        kin(d, "продаст всё", 1300, 260, t, A(ep, li, "продаст"), 60, WHITE)
        kin(d, "раздаст долги", 1300, 360, t, A(ep, li, "раздаст"), 60, WHITE)
        stamp(d, "ВСЁ РАВНО ДОЛЖЕН", RED, 1300, 600, t, A(ep, li, "останется"), 64)
    return overlay(img, f)


def s_survey(ep, t, lt, kw):
    li = 18; img = stat(t, lt)

    def f(d):
        tx(d, 960, 110, "сбережений нет совсем", 50, WHITE, w=800, a=255 * U(t, A(ep, li, "сбережений") - .6, .3))
        grid(d, t, 10, 6, A(ep, li, "шестьдесят"), 5, 960, 520, 230)
        kin(d, "60%", 960, 900, t, A(ep, li, "шестьдесят"), 110, RED, stroke=WHITE)
        src(d, "Russian Field, опрос 26.05–02.06.2026")
    return overlay(img, f)


def s_saverate(ep, t, lt, kw):
    li = 19; img = stat(t, lt)

    def f(d):
        tx(d, 960, 110, "доля доходов, которую откладывают", 48, WHITE, w=800, a=255 * U(t, A(ep, li, "откладывали") - .4, .3))
        y0 = 800; a1, a2 = A(ep, li, "Годом"), A(ep, li, "четыре")
        bar(d, 700, y0, 260, 500, 1.0, (120, 200, 150), "год назад", "10%", t, a1)
        bar(d, 1220, y0, 260, 500, .44, RED, "янв–июн 2026", "4,4%", t, a2)
        kin(d, "шесть из десяти", 960, 200, t, A(ep, li, "Шесть"), 52, SOFT, out=a2)
        src(d, "Росстат, I полугодие 2026")
    return overlay(img, f)


def s_remember(ep, t, lt, kw):
    li = 20; a = A(ep, li, "Запомни")
    img = flat("dima", t, (1.5, 760, 470), [hero("dima", 760, 1150, .86, t, (), "sad")])
    img = (cv2.GaussianBlur(img, (0, 0), 4) * .7).astype(np.uint8)

    def f(d):
        kin(d, "ЗАПОМНИ ДИМУ", 960, 360, t, a, 100, YEL)
        kin(d, "−105 000 ₽", 960, 520, t, A(ep, li, "минус"), 130, RED, stroke=WHITE)
        kin(d, "до верхних 10% — не так далеко", 960, 740, t, A(ep, li, "верхних") - .3, 54, WHITE)
    return overlay(img, f)


# ---------------- ЛИЛЯ ----------------
def s_lilya_intro(ep, t, lt, kw):
    li = 21; z = 1.08 + .06 * ease(lt / 4); cx = 1020 - 80 * ease(lt / 4)
    img = flat("lilya", t, (z, cx, 560), [hero("lilya", 1160, 1150, .86, t, [(0, "rest"), (A(ep, li, "Сто"), "present")], "happy", (-1, 0))])

    def f(d):
        kin(d, "ЛИЛЯ, 35", 120, 150, t, A(ep, li, "Лиля"), 84, YEL, anchor="lm")
        kin(d, "бухгалтер", 120, 240, t, A(ep, li, "бухгалтер"), 50, WHITE, anchor="lm")
        tag(d, 420, 380, "120 000 ₽", U(t, A(ep, li, "Сто"), .3), (255, 236, 150), size=60)
        kin(d, "больше всех в подъезде", 420, 480, t, A(ep, li, "больше"), 42, YEL)
        k = (t - A(ep, li, "ипотеку")) / .3
        if k > 0: icon(d, "House", 420, 680, 200 * pop(min(1, k)))
        kin(d, "двушка в ипотеку", 420, 820, t, A(ep, li, "двушку"), 48, WHITE)
    return overlay(img, f)


def s_lilya_price(ep, t, lt, kw):
    li = 21; img = flat("lilya", t, (1.35, 960, 520), blur=10)

    def f(d):
        k = (t - A(ep, li, "Сейчас")) / .3
        if k > 0: icon(d, "House", 960, 440, 380 * pop(min(1, k)))
        tag(d, 960, 760, "7 000 000 ₽", U(t, A(ep, li, "семь"), .3), YEL, size=86, rot=-4)
    return overlay(img, f)


def s_lilya_eq(ep, t, lt, kw):
    li = 22; img = stat(t, lt)

    def f(d):
        kin(d, "звучит как богатство", 960, 130, t, A(ep, li, "звучит"), 50, SOFT)
        kin(d, "7 000 000", 960, 320, t, A(ep, li, "Семь"), 110, GREEN, stroke=WHITE)
        kin(d, "− 4 500 000 ипотека", 960, 470, t, A(ep, li, "ипотеки"), 80, (255, 150, 140))
        a = A(ep, li, "машина"); k = (t - a) / .3
        if k > 0: icon(d, "Automobile", 640, 690, 170 * pop(min(1, k)))
        kin(d, "машина = долг за неё", 1060, 690, t, a + .2, 56, WHITE)
        kin(d, "→ 0", 1060, 780, t, A(ep, li, "плюс"), 64, AMBER)
    return overlay(img, f)


def s_lilya_cap(ep, t, lt, kw):
    li = 23; img = flat("lilya", t, (1.12 + .05 * ease(lt / 3), 1100, 560), [hero("lilya", 1160, 1150, .86, t, (), "neutral", (-1, 0))])

    def f(d):
        counter(d, 520, 330, 2500000, t, A(ep, li, "два"), .9, 96, YEL)
        kin(d, "капитал Лили", 520, 210, t, A(ep, li, "Капитал"), 50, WHITE)
        kin(d, "почти всё — стены", 520, 470, t, A(ep, li, "стены"), 58, SOFT)
        k = (t - A(ep, li, "стены")) / .3
        if k > 0: icon(d, "Brick", 520, 640, 170 * pop(min(1, k)))
    return overlay(img, f)


def s_deciles(ep, t, lt, kw):
    li = 24; img = stat(t, lt)

    def f(d):
        tx(d, 960, 100, "типичный капитал семей", 50, WHITE, w=800, a=255 * U(t, A(ep, li, "Банк"), .3))
        y0 = 820; mx = 4.0
        bar(d, 520, y0, 230, 560, .84 / mx, RED, "беднейшие 10%", "0,84 млн", t, A(ep, li, "бедных"))
        bar(d, 960, y0, 230, 560, 2.7 / mx, (120, 200, 150), "9-я группа", "2,7 млн", t, A(ep, li, "обеспеченных") - .4)
        bar(d, 1400, y0, 230, 560, 1.0, GREEN, "верхние 10%", "≈4 млн", t, A(ep, li, "обеспеченных"))
        kin(d, "данные 2022 г., жильё с тех пор подорожало", 960, 960, t, A(ep, li, "Цифры"), 34, AMBER)
        src(d, "Банк России, обследование финансов домохозяйств")
    return overlay(img, f)


def s_x5(ep, t, lt, kw):
    li = 25; img = stat(t, lt)

    def f(d):
        kin(d, "разница всего", 960, 220, t, A(ep, li, "разница"), 60, SOFT)
        kin(d, "×5", 960, 400, t, A(ep, li, "пять"), 220, YEL)
        a = A(ep, li, "квартира"); k = (t - a) / .3
        if k > 0: icon(d, "House", 960, 700, 200 * pop(min(1, k)))
        kin(d, "своё жильё у 72–85% семей", 960, 880, t, A(ep, li, "Своё"), 56, WHITE)
        src(d, "Банк России, 2022 и 2024")
    return overlay(img, f)


def s_middle(ep, t, lt, kw):
    li = 26; img = stat(t, lt)

    def f(d):
        y0 = 760; mx = 4.0
        for x, v, c in ((520, .84, RED), (960, 2.7, (120, 200, 150)), (1400, 4.0, GREEN)):
            h = 460 * v / mx; d.rounded_rectangle([x - 110, y0 - h, x + 110, y0], 14, fill=c + (110,))
        u = U(t, A(ep, li, "Лиля"), .5); x = 520 + (900 - 520) * u; h = 460 * 2.5 / mx
        if u > 0:
            d.rounded_rectangle([x - 70, y0 - h, x + 70, y0], 14, fill=(255, 170, 190, 255)); tx(d, x, y0 - h - 40, "Лиля 2,5", 40, WHITE, w=900)
        kin(d, "КРЕПКАЯ СЕРЕДИНА", 960, 110, t, A(ep, li, "крепкая"), 84, YEL)
        kin(d, "не верхние 10%", 1400, y0 + 70, t, A(ep, li, "верхние"), 44, RED, stroke=WHITE)
    return overlay(img, f)


def s_lilya_job(ep, t, lt, kw):
    li = 27; a = A(ep, li, "Если")
    img = flat("lilya", t, (1.3, 960, 560), blur=12)

    def f(d):
        kin(d, "А ДАЛЬШЕ ХУЖЕ", 960, 110, t, A(ep, li, "А"), 76, RED, stroke=WHITE)
        k = ease((t - a) / .45); cy = 620 + (1 - k) * 600
        if t > a: M.phone(d, 960, cy, 600, 700, [("Счёт", "40 000 ₽")], ("Платёж ипотеки", "больше"), U(t, A(ep, li, "меньше"), .4), title="Банк")
        stamp(d, "НЕЛЬЗЯ ПОТРАТИТЬ", RED, 1460, 820, t, A(ep, li, "потратить"), 54)
    return overlay(img, f)


# ---------------- СВОБОДНЫЕ ДЕНЬГИ ----------------
def s_border(ep, t, lt, kw):
    li = 28; img = stat(t, lt)

    def f(d):
        kin(d, "НАСТОЯЩАЯ ГРАНИЦА", 960, 150, t, A(ep, li, "настоящая"), 80, YEL)
        a = A(ep, li, "квартире"); k = (t - a) / .3
        if k > 0: icon(d, "House", 560, 520, 260 * pop(min(1, k)), alpha=.55 if t > A(ep, li, "А") else 1.)
        if t > a + .4: strike(d, 400, 720, 700, t, a + .4, RED, 12)
        kin(d, "не квартира", 560, 700, t, a, 54, SOFT)
        b = A(ep, li, "деньгам"); k = (t - b) / .3
        if k > 0: icon(d, "Money bag", 1360, 520, 300 * pop(min(1, k)))
        kin(d, "деньги не в стенах", 1360, 720, t, b, 58, GREEN, stroke=WHITE)
    return overlay(img, f)


def s_cushion(ep, t, lt, kw):
    li = 29; img = stat(t, lt)

    def f(d):
        kin(d, "финансовые активы есть у ¾ семей", 960, 160, t, A(ep, li, "трёх"), 54, WHITE)
        a = A(ep, li, "тридцать")
        counter(d, 960, 470, 30000, t, a, .8, 190, YEL)
        kin(d, "у типичной семьи", 960, 620, t, A(ep, li, "типичной"), 52, SOFT)
        k = (t - A(ep, li, "подушка")) / .3
        if k > 0: icon(d, "Coin", 960, 820, 160 * pop(min(1, k)))
        kin(d, "это вся подушка", 960, 960, t, A(ep, li, "подушка"), 54, RED, stroke=WHITE)
        src(d, "Банк России, финансы домохозяйств 2024")
    return overlay(img, f)


def s_deposits(ep, t, lt, kw):
    li = 30; img = stat(t, lt)

    def f(d):
        a = A(ep, li, "Средний")
        kin(d, "средний вклад", 520, 200, t, a, 52, SOFT)
        counter(d, 520, 320, 426000, t, A(ep, li, "четыреста"), .9, 96, WHITE)
        kin(d, "его тянут вверх крупные", 520, 430, t, A(ep, li, "тянут"), 40, AMBER)
        b = A(ep, li, "девяноста")
        grid(d, t, 100, 97, b, 10, 1340, 500, 52, col_on=(120, 140, 170), col_off=YEL, s=1.)
        kin(d, "96,8% — меньше 1,4 млн", 1340, 860, t, b, 58, WHITE)
        kin(d, "больше 3 млн — 1%", 1340, 950, t, A(ep, li, "трёх"), 48, YEL)
        src(d, "АСВ, на 01.11.2025")
    return overlay(img, f)


def s_answer1(ep, t, lt, kw):
    li = 31; img = stat(t, lt)

    def f(d):
        kin(d, "понимаешь?", 960, 140, t, A(ep, li, "Понимаешь"), 56, SOFT)
        kin(d, "1 400 000 ₽", 960, 360, t, A(ep, li, "Миллион"), 150, YEL)
        kin(d, "→ богаче ~97% вкладчиков", 960, 520, t, A(ep, li, "богаче"), 70, WHITE)
        for j, (w, ph) in enumerate((("$1 000 000", "долларов"), ("бизнес", "бизнес"))):
            a = A(ep, li, ph); x = 700 + j * 520; kin(d, w, x, 720, t, a - .2, 64, SOFT)
            if t > a + .1:
                fw = font(FONT, 64, 900).getlength(w); strike(d, x - fw / 2 - 10, x + fw / 2 + 10, 722, t, a + .1, RED, 10)
        kin(d, "полтора миллиона рублей", 960, 900, t, A(ep, li, "Полтора"), 70, GREEN, stroke=WHITE)
    return overlay(img, f)


# ---------------- ТГ-БАЙТ ② ----------------
def calc_phone(d, cx, cy, t, a_fill):
    w, h = 560, 860
    d.rounded_rectangle([cx - w / 2 - 18, cy - h / 2 - 18, cx + w / 2 + 18, cy + h / 2 + 18], 70, fill=(22, 24, 30, 255))
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], 54, fill=(246, 247, 250, 255))
    tx(d, cx, cy - h / 2 + 90, "Богаче скольких", 40, INK, w=900); tx(d, cx, cy - h / 2 + 140, "россиян ты?", 40, INK, w=900)
    u = U(t, a_fill, 1.2)
    for j, (lab, v) in enumerate((("есть", 1600000), ("должен", 200000))):
        y = cy - 150 + j * 130
        d.rounded_rectangle([cx - w / 2 + 40, y - 46, cx + w / 2 - 40, y + 46], 20, fill=(255, 255, 255, 255), outline=(210, 214, 222, 255), width=3)
        tx(d, cx - w / 2 + 70, y, lab, 32, (110, 110, 120), "lm", 600); tx(d, cx + w / 2 - 70, y, rub(v * u), 34, INK, "rm", 800)
    y = cy + 170; d.rounded_rectangle([cx - w / 2 + 50, y - 16, cx + w / 2 - 50, y + 16], 16, fill=(226, 230, 238, 255))
    k = U(t, a_fill + 1.2, .8); x = cx - w / 2 + 50 + (w - 100) * .93 * k
    d.rounded_rectangle([cx - w / 2 + 50, y - 16, x, y + 16], 16, fill=GREEN + (255,)); d.ellipse([x - 24, y - 24, x + 24, y + 24], fill=GREEN + (255,))
    tx(d, cx, y + 90, f"богаче {int(93 * k)}%", 56, GREEN, w=900)


def s_midbait(ep, t, lt, kw):
    li = 32; a = A(ep, li, "калькулятор"); a_tg = A(ep, li, "Telegram")
    img = study(ep, t, (1.0, 900, 520), [(0, "rest"), (a, "present"), (a_tg, "point")], cx=600)

    def f(d):
        chip(d, "где на шкале ты?", 60, 90, lt / .3, 50, "black")
        k = ease((t - a) / .45)
        if k > 0: calc_phone(d, 1380, 560 + (1 - k) * 700, t, a + .6)
        if t > a_tg: chip(d, "калькулятор в Telegram · ссылка в описании ↓", 1380, 1020, (t - a_tg) / .3, 36, "red", "c")
    return overlay(img, f)


# ---------------- РУСТАМ ----------------
def s_door3(ep, t, lt, kw):
    li = 33; z = 1.0 + .8 * ease(lt / 1.6)
    img = landing(t, (z, 1450, 600), [hero("rustam", 1450, 1140, .62 if lt < 1 else .62, t, (), "neutral")])
    return overlay(img, lambda d: kin(d, "ДВЕРЬ №3", 960, 140, t, A(ep, li, "третья"), 92, YEL))


def s_rustam_intro(ep, t, lt, kw):
    li = 33; z = 1.08 + .06 * ease(lt / 4)
    img = flat("rustam", t, (z, 900, 560), [hero("rustam", 760, 1150, .86, t, [(0, "rest"), (A(ep, li, "Девяносто"), "present")])])

    def f(d):
        kin(d, "РУСТАМ, 41", 1160, 150, t, A(ep, li, "Рустам"), 84, YEL, anchor="lm")
        kin(d, "инженер-наладчик", 1160, 240, t, A(ep, li, "инженер"), 50, WHITE, anchor="lm")
        k = (t - A(ep, li, "заводе")) / .3
        if k > 0: icon(d, "Factory", 1760, 230, 150 * pop(min(1, k)))
        tag(d, 1340, 380, "95 000 ₽", U(t, A(ep, li, "Девяносто"), .3), (255, 236, 150), size=56)
        kin(d, "меньше, чем у Лили", 1340, 480, t, A(ep, li, "меньше"), 42, SOFT)
    return overlay(img, f)


def s_rustam_flat(ep, t, lt, kw):
    li = 33; img = flat("rustam", t, (1.35, 960, 520), blur=10)

    def f(d):
        k = (t - A(ep, li, "Двушка")) / .3
        if k > 0: icon(d, "House", 960, 420, 340 * pop(min(1, k)))
        kin(d, "от родителей, без ремонта", 960, 640, t, A(ep, li, "родителей"), 52, WHITE)
        tag(d, 960, 770, "4 500 000 ₽", U(t, A(ep, li, "четыре"), .3), YEL, size=80, rot=3)
        stamp(d, "БЕЗ ИПОТЕКИ", GREEN, 1500, 880, t, A(ep, li, "Ипотеки"), 60)
    return overlay(img, f)


def s_rule(ep, t, lt, kw):
    li = 34; img = flat("rustam", t, (1.3, 960, 560), blur=12)

    def f(d):
        kin(d, "ОДНО ПРАВИЛО", 960, 110, t, A(ep, li, "одно"), 80, YEL)
        k = (t - A(ep, li, "день")) / .3
        if k > 0: icon(d, "Calendar", 400, 520, 240 * pop(min(1, k)))
        kin(d, "день зарплаты", 400, 720, t, A(ep, li, "день"), 48, WHITE)
        k = ease((t - A(ep, li, "переводит")) / .45); cy = 620 + (1 - k) * 600
        if k > 0: M.phone(d, 1180, cy, 600, 760, [("Зарплата", "+95 000 ₽")], ("→ Вклад · 15%", "−14 000 ₽"), U(t, A(ep, li, "пятнадцать"), .4), title="Банк")
        if t > A(ep, li, "сразу", ) and t > A(ep, li, "останется"):
            chip(d, "сразу, а не «что останется»", 1180, 1020, (t - A(ep, li, "останется")) / .3, 40, "green", "c")
    return overlay(img, f)


def s_jar(ep, t, lt, kw):
    li = 35; img = stat(t, lt)

    def f(d):
        a1, a2 = A(ep, li, "Четырнадцать"), A(ep, li, "За")
        kin(d, "14 000 × 12", 600, 260, t, a1, 80, WHITE)
        kin(d, "= 168 000 ₽ в год", 600, 380, t, A(ep, li, "сто"), 66, GREEN, stroke=WHITE)
        kin(d, "× 9 лет", 600, 540, t, a2, 80, WHITE)
        counter(d, 600, 700, 1512000, t, A(ep, li, "полтора") - .3, 1.0, 110, YEL)
        kin(d, "даже без процентов", 600, 850, t, A(ep, li, "Даже"), 50, SOFT)
        u = min(1, max(0, (t - a1) / max(.5, A(ep, li, "полтора") - a1)))
        il = Image.new("RGBA", (W, H), (0, 0, 0, 0)); jar = np.asarray(il).copy()
        k = (t - a1) / .3
        if k > 0: icon(d, "Money bag", 1420, 560 - 40 * u, (200 + 220 * u) * pop(min(1, k)))
    return overlay(img, f)


def s_rustam_cap(ep, t, lt, kw):
    li = 36; img = stat(t, lt)

    def f(d):
        kin(d, "капитал Рустама", 960, 110, t, A(ep, li, "Считаем"), 52, SOFT)
        kin(d, "4 500 000", 560, 280, t, A(ep, li, "квартира"), 84, WHITE)
        kin(d, "+ 1 500 000", 1360, 280, t, A(ep, li, "плюс"), 84, GREEN, stroke=WHITE)
        a = A(ep, li, "Шесть"); kin(d, "= 6 000 000 ₽", 960, 440, t, a, 120, YEL)
        y0 = 920
        bar(d, 760, y0, 220, 340, 4 / 6, (120, 200, 150), "верхние 10% (≈4 млн)", "4 млн", t, A(ep, li, "больше"))
        bar(d, 1160, y0, 220, 340, 1., YEL, "Рустам", "6 млн", t, A(ep, li, "больше") + .3)
    return overlay(img, f)


def s_no_secret(ep, t, lt, kw):
    li = 37; img = flat("rustam", t, (1.15 + .05 * ease(lt / 3), 820, 560), [hero("rustam", 760, 1150, .86, t, [(0, "rest"), (A(ep, li, "платил"), "thumb")], "happy")])

    def f(d):
        for j, (w, ph) in enumerate((("бизнес", "бизнеса"), ("новая машина", "машины"), ("секрет", "секрета"))):
            a = A(ep, li, ph); y = 260 + j * 110; kin(d, w, 1420, y, t, a - .1, 60, WHITE)
            if t > a + .15:
                fw = font(FONT, 60, 900).getlength(w); strike(d, 1420 - fw / 2 - 10, 1420 + fw / 2 + 10, y + 2, t, a + .15, RED, 10)
        kin(d, "ПЛАТИЛ СЕБЕ ПЕРВЫМ", 1420, 720, t, A(ep, li, "платил"), 66, YEL)
    return overlay(img, f)


# ---------------- РАЗВЯЗКА ----------------
CAP = {"dima": ("−105 000 ₽", RED, 39, "минус"), "lilya": ("2 500 000 ₽", (255, 170, 190), 40, "два"), "rustam": ("6 000 000 ₽", GREEN, 41, "шесть")}


def s_final_doors(ep, t, lt, kw):
    img = landing(t, (1.0 + .04 * ease(lt / 6), 960, 540), [hero(k, DOOR[k], 1150, .62, t, (), {"dima": "sad", "lilya": "neutral", "rustam": "happy"}[k]) for k in DOOR])

    def f(d):
        kin(d, "ИТАК, ТРИ ДВЕРИ", 960, 70, t, A(ep, 38), 64, WHITE)
        for k in DOOR:
            s, c, li, ph = CAP[k]; tag(d, DOOR[k], 180, s, U(t, A(ep, li, ph), .35), c, WHITE if k != "lilya" else INK, 44)
        if t > A(ep, 41, "полтора"): chip(d, "1,5 млн можно потрогать", 1450, 1000, (t - A(ep, 41, "полтора")) / .3, 36, "green", "c")
        if t > A(ep, 40, "стенах"): chip(d, "почти всё в стенах", 960, 1000, (t - A(ep, 40, "стенах")) / .3, 36, "white", "c")
    return overlay(img, f)


def s_swap(ep, t, lt, kw):
    li = 42; img = stat(t, lt)

    def f(d):
        u = U(t, A(ep, li, "А"), .8)
        tx(d, 960, 180, "зарплата", 40, SOFT, w=600); tx(d, 960, 640, "капитал", 40, SOFT, w=600)
        tag(d, 620 + 0 * u, 300, "Лиля 120 000", 1., (255, 236, 150), size=48); tag(d, 1300, 300, "Рустам 95 000", 1., (255, 236, 150), size=48)
        if u > 0:
            tag(d, 620, 760, "Лиля 2,5 млн", u, (255, 170, 190), size=56); tag(d, 1300, 760, "Рустам 6 млн", u, GREEN, WHITE, 64)
        kin(d, "×2,4", 1300, 920, t, A(ep, li, "Почти"), 90, YEL)
    return overlay(img, f)


def s_answer(ep, t, lt, kw):
    li = 43; img = stat(t, lt)

    def f(d):
        kin(d, "СКОЛЬКО НУЖНО НАКОПИТЬ?", 960, 120, t, A(ep, li, "Так"), 70, WHITE)
        a = A(ep, li, "своё"); card(d, 960, 470, 1300, 430, U(t, a - .1, .35))
        if t > a:
            k = (t - a) / .3; icon(d, "House", 560, 390, 180 * pop(min(1, k)))
            tx(d, 1040, 390, "своё жильё без долга", 60, INK, w=900)
        b = A(ep, li, "около")
        if t > b:
            k = (t - b) / .3; icon(d, "Money bag", 560, 560, 180 * pop(min(1, k)))
            tx(d, 1040, 560, "+ ~1,5 млн свободных", 60, (30, 130, 70), w=900)
        c = A(ep, li, "Не"); kin(d, "$1 000 000", 620, 830, t, c - .1, 60, SOFT)
        if t > c + .2: strike(d, 460, 780, 832, t, c + .2, RED, 10)
        kin(d, "обычная зарплата + 9 лет", 1320, 830, t, A(ep, li, "Обычная"), 56, YEL)
    return overlay(img, f)


def s_dima_way(ep, t, lt, kw):
    li = 44; img = flat("dima", t, (1.12 + .05 * ease(lt / 4), 900, 560), [hero("dima", 760, 1150, .86, t, [(0, "rest"), (A(ep, li, "закроет"), "up")], "happy" if t > A(ep, li, "восемьсот") else "neutral")])

    def f(d):
        kin(d, "закрыть кредитку", 1360, 170, t, A(ep, li, "закроет"), 56, WHITE)
        kin(d, "7 000 ₽ / мес × 10 лет", 1360, 280, t, A(ep, li, "семь"), 56, WHITE)
        counter(d, 1360, 430, 840000, t, A(ep, li, "восемьсот"), .9, 100, YEL)
        kin(d, "×2 среднего вклада", 1360, 560, t, A(ep, li, "два"), 56, GREEN, stroke=WHITE)
        kin(d, "сложнее всего — первые полгода", 1360, 700, t, A(ep, li, "Самое"), 46, AMBER)
    return overlay(img, f)


RULES = (("Считай капитал, а не зарплату", "что есть − что должен"), ("Квартира — не подушка", "нужны деньги, которые можно потратить"),
         ("Плати себе первым", "в день зарплаты — сразу на счёт"))


def s_rules(ep, t, lt, kw):
    img = study(ep, t, (1.0, 900, 520), [(0, "present")], cx=520)

    def f(d):
        kin(d, "3 ПРАВИЛА", 1300, 110, t, A(ep, 45), 80, YEL)
        for j, (h_, s_) in enumerate(RULES):
            a = A(ep, 46 + j); u = U(t, a, .35)
            if u <= 0: continue
            y = 290 + j * 250; card(d, 1300, y, 980, 200, u)
            tx(d, 860, y - 30, f"{j + 1}", 90, YEL, "mm", 900)
            tx(d, 930, y - 30, h_, 44, INK, "lm", 900); tx(d, 930, y + 40, s_, 32, (100, 100, 110), "lm", 600)
    return overlay(img, f)


def s_end(ep, t, lt, kw):
    li = 49; a = A(ep, 50)
    img = study(ep, t, (1.0, 900, 520), [(0, "rest"), (A(ep, li, "Напиши"), "point")], cx=620)

    def f(d):
        kin(d, "за какой дверью ты?", 1360, 140, t, A(ep, li, "за"), 64, WHITE)
        for j, s in enumerate(("1", "2", "3")):
            u = U(t, A(ep, li, "один") + j * .15, .3)
            if u > 0:
                x = 1100 + j * 260; d.rounded_rectangle([x - 90, 260, x + 90, 520], 16, fill=((92, 60, 44), (60, 62, 72), (120, 84, 56))[j] + (255,), outline=(20, 20, 20, 255), width=4)
                tx(d, x, 390, s, 110, WHITE, w=900)
        chip(d, "сколько % откладываешь?", 1360, 640, (t - A(ep, li, "сколько")) / .3, 42, "white", "c")
        if t > a:
            u = pop(min(1, (t - a) / .3)); d.rounded_rectangle([1360 - 220 * u, 820 - 50 * u, 1360 + 220 * u, 820 + 50 * u], int(24 * u), fill=RED + (255,))
            tx(d, 1360, 820, "ПОДПИСАТЬСЯ", int(44 * u) + 1, WHITE, w=900)
            kin(d, "дальше: как Диме выбраться из минуса", 1360, 950, t, A(ep, 50, "следующем"), 40, SOFT)
    return overlay(img, f)


# ---------------- монтажный лист: (реплика, фраза, сцена, переход, kw) ----------------
SHOTS = [
    (0, None, s_hook_a, "cut", {}), (0, "Хватит", s_hook_b, "zoom", {}),
    (1, None, s_landing_wide, "zoomout", {}),
    (2, None, s_door, "whip", {"who": "dima", "li": 2, "name": "Дима", "sal": "Зарплата", "label": "ДИМА"}),
    (3, None, s_door, "whip", {"who": "lilya", "li": 3, "name": "Лиля", "sal": "Сто", "label": "ЛИЛЯ"}),
    (4, None, s_door, "whip", {"who": "rustam", "li": 4, "name": "Рустам", "sal": "Девяносто", "label": "РУСТАМ"}),
    (5, None, s_who, "zoomout", {}), (6, None, s_twist, "zoom", {}), (7, None, s_question, "whipv", {}),
    (8, None, s_bait, "whip", {}),
    (11, None, s_words, "whip", {}), (12, None, s_have, "whipv", {}), (12, "Что осталось", s_formula, "zoom", {}),
    (13, None, s_ubs, "whip", {}), (13, "Долларовых", s_millionaires, "zoom", {}), (14, None, s_avg, "whip", {}),
    (15, None, s_dima_intro, "whip", {}), (15, "Квартира", s_dima_rent, "whip", {}), (16, None, s_dima_phone, "whipv", {}),
    (17, None, s_dima_eq, "zoom", {}), (17, "Дима", s_dima_owes, "whip", {}),
    (18, None, s_survey, "zoomout", {}), (19, "А", s_saverate, "whip", {}), (20, None, s_remember, "whip", {}),
    (21, None, s_lilya_intro, "whip", {}), (21, "Сейчас", s_lilya_price, "zoom", {}), (22, None, s_lilya_eq, "whipv", {}),
    (23, None, s_lilya_cap, "whip", {}), (24, None, s_deciles, "zoom", {}), (25, None, s_x5, "whip", {}),
    (26, None, s_middle, "whip", {}), (27, None, s_lilya_job, "whipv", {}),
    (28, None, s_border, "zoom", {}), (29, None, s_cushion, "whip", {}), (30, None, s_deposits, "whip", {}), (31, None, s_answer1, "zoom", {}),
    (32, None, s_midbait, "whip", {}),
    (33, None, s_door3, "cut", {}), (33, "Рустам", s_rustam_intro, "whip", {}), (33, "Двушка", s_rustam_flat, "zoom", {}),
    (34, None, s_rule, "whipv", {}), (35, None, s_jar, "zoom", {}), (36, None, s_rustam_cap, "whip", {}), (37, None, s_no_secret, "whip", {}),
    (38, None, s_final_doors, "zoomout", {}), (42, None, s_swap, "whip", {}), (43, None, s_answer, "zoom", {}), (44, None, s_dima_way, "whip", {}),
    (45, None, s_rules, "whip", {}), (49, None, s_end, "whip", {}),
]
TR = .28
_RES = {}


ANGLES = ((1.08, 920, 520), (1.0, 960, 540), (1.08, 1000, 560))      # смена ракурса внутри длинного шота
STEP = float(os.environ.get("CUT_STEP", 2.6))


def resolved(ep):
    if "s" not in _RES:
        base = sorted([(A(ep, li, ph) - (.05 if ph is None and li else 0), fn, tr, kw) for li, ph, fn, tr, kw in SHOTS], key=lambda x: x[0])
        out = []
        for j, (st, fn, tr, kw) in enumerate(base):
            end_ = base[j + 1][0] if j + 1 < len(base) else ep.total
            out.append((st, fn, tr, dict(kw, _st=st)))
            n = int((end_ - st) / STEP)
            for k in range(1, n):
                if end_ - (st + k * STEP) < 1.4: break
                out.append((st + k * STEP, fn, "cut", dict(kw, _st=st, _ang=ANGLES[k % 3])))
        _RES["s"] = out
    return _RES["s"]


def shot_at(ep, t):
    S = resolved(ep); k = 0
    for j, s in enumerate(S):
        if s[0] <= t: k = j
    return k


def render_shot(ep, k, t):
    st, fn, tr, kw = resolved(ep)[k]
    img = np.asarray(fn(ep, t, t - kw.get("_st", st), kw))
    if "_ang" in kw:
        z, cx, cy = kw["_ang"]; z += .015 * ease((t - st) / 2.5)
        img = shift(img.astype(np.float32), (960 - cx) * z, (540 - cy) * z, z).astype(np.uint8)
    return img


def frame(ep, i):
    t = i / F.FPS; S = resolved(ep)
    k = shot_at(ep, t); st, fn, tr, kw = S[k]; u = (t - st) / TR
    cur = render_shot(ep, k, t)
    if k == 0 or u >= 1 or tr == "cut": return cur
    prev = render_shot(ep, k - 1, t); e = ease(u)
    if tr in ("whip", "whipv"):
        v = tr == "whipv"; D = (H if v else W)
        a = shift(prev.astype(np.float32), 0 if v else -D * e, -D * e if v else 0)
        b = shift(cur.astype(np.float32), 0 if v else D * (1 - e), D * (1 - e) if v else 0)
        out = np.where((np.arange(W)[None, :, None] < W * (1 - e)) if not v else (np.arange(H)[:, None, None] < H * (1 - e)), a, b)
        sp = 260 * math.sin(math.pi * u); out = M.mblur(out, 0 if v else sp, sp if v else 0)
        return np.clip(out, 0, 255).astype(np.uint8)
    if tr == "zoom":
        a = shift(prev.astype(np.float32), 0, 0, 1 + 2.2 * e); b = shift(cur.astype(np.float32), 0, 0, .8 + .2 * e)
        out = a * (1 - e) + b * e
        out = cv2.addWeighted(out, .6, cv2.GaussianBlur(out, (0, 0), 14 * math.sin(math.pi * u) + .1), .4, 0)
        return np.clip(out, 0, 255).astype(np.uint8)
    if tr == "zoomout":
        b = shift(cur.astype(np.float32), 0, 0, 2.5 - 1.5 * e); a = prev.astype(np.float32)
        return np.clip(a * (1 - e) + b * e, 0, 255).astype(np.uint8)
    return cur


# ---------------- звук: только смысловые акценты (~10/мин), без звуков на склейках и без эмбиенса ----------------
SFX = [(0, "долларов", "hit", .5), (0, "девять", "pop2", .3), (5, "Кажется", "pop2", .3), (6, "половиной", "hit", .45),
       (9, "Telegram", "notif", .5), (12, "капитал", "pop2", .3), (13, "второе", "hit", .4), (16, "кредитке", "buzzer", .3),
       (17, "сто пять", "hit", .5), (17, "останется", "stamp", .6), (18, "шестьдесят", "pop2", .3), (21, "семь", "cash", .35),
       (23, "два", "coins", .3), (25, "пять", "pop2", .3), (27, "потратить", "stamp", .6), (29, "тридцать", "coins", .25),
       (31, "Миллион", "cash", .4), (32, "калькулятор", "notif", .5), (33, "Ипотеки", "stamp", .6), (34, "пятнадцать", "notif", .4),
       (35, "полтора", "coins", .35), (36, "Шесть", "cash", .45), (37, "платил", "success", .4), (41, "шесть", "cash", .4),
       (43, "своё", "pop2", .3), (44, "восемьсот", "coins", .3), (46, None, "pop2", .3), (47, None, "pop2", .3), (48, None, "pop2", .3),
       (50, None, "success", .35)]


def audio(ep, out, T0=0., T1=None):
    sr = 44100; T1 = T1 or ep.total; n = int((T1 - T0) * sr)
    v = F.load_wav(ep.voice, sr)[int(T0 * sr):int(T0 * sr) + n]; voice = np.zeros(n, np.float32); voice[:len(v)] = v
    m = F.music_track(ep, sr, int(ep.total * sr))[int(T0 * sr):int(T0 * sr) + n]; mm = np.zeros(n, np.float32); mm[:len(m)] = m
    env = np.convolve(np.abs(voice), np.ones(sr // 12) / (sr // 12), "same")
    duck = 1 - .55 * np.clip(env / (np.percentile(env, 95) * .35 + 1e-6), 0, 1) if env.max() > 0 else np.ones(n, np.float32)
    tt = np.arange(n) / sr; fade = np.clip(tt / .4, 0, 1) * np.clip((T1 - T0 - tt) / 1.2, 0, 1)
    fx = np.zeros(n, np.float32); cache = {}
    for li, ph, kd, g in SFX:
        t0 = A(ep, li, ph)
        if not T0 <= t0 < T1: continue
        if kd not in cache: cache[kd] = sfx2.sfx(kd).astype(np.float32)
        x = cache[kd] * g; i0 = int((t0 - T0) * sr); L = min(len(x), n - i0)
        if L > 0: fx[i0:i0 + L] += x[:L]
    mix = voice * .95 + mm * getattr(ep.m, "MUSIC_GAIN", .07) * duck * fade + fx * .5
    mix = mix / max(1, np.max(np.abs(mix)) / .97)
    with wave.open(out, "w") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes((mix * 32767).astype(np.int16).tobytes())


def _worker(args):
    ep_dir, lo, hi, seg = args
    ep = F.Ep(ep_dir)
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(F.FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", seg], stdin=subprocess.PIPE)
    for i in range(lo, hi):
        p.stdin.write(np.ascontiguousarray(frame(ep, i)).tobytes())
        if (i - lo) % 300 == 0: print(f"  [{os.path.basename(seg)}] {i - lo}/{hi - lo}", flush=True)
    p.stdin.close(); p.wait()


def render(ep_dir, out, T0=0., T1=None):
    ep = F.Ep(ep_dir); T1 = T1 or ep.total; a, b = int(T0 * F.FPS), int(T1 * F.FPS)
    for st, fn, tr, kw in resolved(ep): frame(ep, int((st + .5) * F.FPS))           # прогрев кэшей фонов
    tmp = os.path.splitext(out)[0] + "_parts"; os.makedirs(tmp, exist_ok=True)
    procs = int(os.environ.get("PROCS", 2)); bnd = [a + (b - a) * k // procs for k in range(procs + 1)]
    jobs = [(ep_dir, bnd[k], bnd[k + 1], os.path.join(tmp, f"seg{k}.mp4")) for k in range(procs)]
    import multiprocessing as mp
    ps = [mp.get_context("fork").Process(target=_worker, args=(j,)) for j in jobs]
    for p in ps: p.start()
    for p in ps:
        p.join()
        if p.exitcode: raise SystemExit("worker failed")
    lst = os.path.join(tmp, "list.txt"); open(lst, "w").write("".join(f"file '{os.path.abspath(j[3])}'\n" for j in jobs))
    wav = os.path.join(tmp, "mix.wav"); audio(ep, wav, T0, T1)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-map_metadata", "-1", "-movflags", "+faststart", "-shortest", out], check=True)
    print("done", out)


def sheet(ep_dir, out):
    ep = F.Ep(ep_dir); S = [s for s in resolved(ep) if "_ang" not in s[3]]; ims = []
    for j, (st, fn, tr, kw) in enumerate(S):
        nxt = S[j + 1][0] if j + 1 < len(S) else ep.total
        t = st + .75 * (nxt - st); im = Image.fromarray(frame(ep, int(t * F.FPS))).resize((480, 270))
        ImageDraw.Draw(im).text((8, 6), f"{j} {fn.__name__} {t:.0f}s", fill=(255, 255, 0)); ims.append(im)
    cols = 6; rows = (len(ims) + cols - 1) // cols; sh = Image.new("RGB", (480 * cols, 270 * rows))
    for j, im in enumerate(ims): sh.paste(im, ((j % cols) * 480, (j // cols) * 270))
    sh.save(out, quality=85); print(out, len(ims), "shots")


if __name__ == "__main__":
    cmd, ep = sys.argv[1], sys.argv[2].rstrip("/")
    if cmd == "render": render(ep, sys.argv[3], *(float(x) for x in sys.argv[4:6]))
    elif cmd == "sheet": sheet(ep, sys.argv[3])
    elif cmd == "still":
        e = F.Ep(ep)
        for k, tt in enumerate(sys.argv[3].split(",")):
            Image.fromarray(frame(e, int(float(tt) * F.FPS))).save(sys.argv[4].replace(".jpg", f"_{k}.jpg"), quality=88)
        print("ok")
