"""Сцены плоского 16:9 стиля. Каждая: fn(img, ep, t, dt, kw) рисует кадр на холсте SS."""
import math
from PIL import Image, ImageDraw
from flat16 import (scene, toon, mad, pose_at, POSES, blink_at, ell, rect, poly, text, icon_paste, wall, window, table_fg,
                    jar, calendar, price_tag, hand_write, hand_arrow, label, card, cross, ease, pop, S, W, H, OUT, WHITE)

RED, GREEN, INKC = (214, 50, 48), (40, 150, 80), (60, 60, 70)


def poses(ep, t):
    return pose_at([(tt, kw["p"]) for tt, kw in ep.ev.get("pose", [])], t)


def popin(t, t0, d=.35): return 0 if t < t0 else pop((t - t0) / d)


@scene
def kitchen(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img)
    wall(d, (214, 228, 214))
    d.rectangle([0, S(560), S(W), S(H)], fill=(196, 214, 198)); d.line([0, S(560), S(W), S(560)], fill=OUT, width=S(4))
    window(d, 150, 140, 560, 520)
    rect(d, 1100, 300, 1420, 318, (176, 128, 90), 4, 5)  # полка
    for k, (col, h) in enumerate((((230, 140, 60), 90), ((120, 170, 210), 120), ((200, 90, 90), 80))):
        rect(d, 1130 + k * 95, 300 - h, 1190 + k * 95, 300, col, 10, 5)
    # календарь листается: годы 2016 -> 2026 за первую реплику
    t1 = ep.t_ev("years_done", default=6.)
    u = min(1, max(0, (t - .6) / max(.5, t1 - .6))); x10 = 10 * ease(u); year = 2016 + int(x10 + .0001)
    calendar(img, 1640, 300, year, x10 % 1 if 0 < u < 1 else 1)
    label(img, t, t1, "10 лет", 1640, 500, RED, None, 80)
    tm = ep.t_ev("note", default=1e9)
    mad(img, ep, t, 760, 1700, 1480, [(0, "rest"), (tm - .4, "present"), (tm + .9, "rest")], talk=False)
    table_fg(d, 800)
    jar(img, 1260, 830, 230, 300, 1.)
    if tm - .1 < t < tm + .7:  # купюра летит в банку
        u = (t - tm + .1) / .8; x = 950 + (1260 - 950) * u; y = 640 - 180 * math.sin(math.pi * u) + 20 * u
        rect(ImageDraw.Draw(img), x - 55, y - 28, x + 55, y + 28, (128, 186, 120), 6, 5)
        text(ImageDraw.Draw(img), x, y, "₽", 34, (70, 120, 64), w=900)


@scene
def jar_close(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img)
    wall(d, (238, 226, 204)); table_fg(d, 860)
    td = ep.t_ev("drain")
    frac = 1 - .44 * ease((t - td) / 1.4)
    jar(img, 760, 900, 380, 500, frac)
    sw = 4 * math.sin(t * 1.7)
    ts = ep.t_ev("shake")
    if ts < t < ts + .9: sw += 12 * math.sin((t - ts) * 38) * (1 - (t - ts) / .9)
    tagx, tagy = 1330, 400
    d.line([S(760), S(400), S(tagx - 230), S(tagy)], fill=OUT, width=S(4))
    tn = ep.t_ev("new")
    price_tag(img, tagx, tagy, "100 000 ₽", sw, struck=min(1, max(0, (t - ep.t_ev("strike")) / .45)),
              new="≈ 56 000 ₽", new_u=min(1, max(0, (t - tn) / .7)))
    label(img, t, ep.t_ev("label1"), "столько они могут купить", 1330, 720, RED, (1330, 560), 72)
    tl = ep.t_ev("lock")
    k = popin(t, tl)
    if k: icon_paste(img, "Locked", 300, 330, 190 * k)
    label(img, t, tl + .3, "никто не трогал", 300, 500, INKC, None, 68)


def room(d, col=(206, 214, 226), floor=(150, 128, 112)):
    wall(d, col, floor, 820)


@scene
def mad_talk(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); room(d, kw.get("wall", (206, 214, 226)))
    rect(d, 230, 200, 560, 470, WHITE, 10, 6)  # постер с графиком
    pts = [(270, 420), (340, 380), (400, 400), (470, 300), (530, 250)]
    d.line([(S(x), S(y)) for x, y in pts], fill=(60, 150, 90), width=S(10), joint="curve")
    icon_paste(img, "Potted plant", 1620, 690, 260)
    sc = kw.get("sc", 1.3)
    mad(img, ep, t, kw.get("x", 960), 1080 + 520 * sc, 1000 * sc, [(tt, k["p"]) for tt, k in ep.ev.get("pose", [])])
    if "q" in kw:
        label(img, t, ep.t_ev("qmark"), "?", 1300, 300, RED, None, 260)
        k = popin(t, ep.t_ev("bulb"))
        if k: icon_paste(img, "Light bulb", 1500, 330, 240 * k)


@scene
def others(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); room(d, (226, 216, 200), (160, 136, 116))
    t0 = t - dt
    for k, (kind, x) in enumerate((("man1", 420), ("woman", 960), ("man2", 1500))):
        toon(img, kind, x, 1150, 1.2, t, 0., POSES["rest"], "neutral", blink_at(t, k + 1), seed=k * 2)
        kk = popin(t, t0 + .5 + k * .35)
        if kk: icon_paste(img, "Money bag", x + 170, 330, 170 * kk)
    label(img, t, t0 + .3, "та же зарплата", 960, 110, INKC, None, 76)
    tc = ep.t_ev("crypto")
    if t > tc:
        a = min(1, (t - tc) / .25)
        ov = Image.new("RGBA", img.size, (250, 246, 238, int(200 * a))); img.alpha_composite(ov)
        k = pop((t - tc) / .35); icon_paste(img, "Coin", 960, 520, 360 * k)
        cross(img, 960, 520, 190, (t - tc - .35) / .5)
        label(img, t, tc + .5, "не крипта", 960, 830, RED, None, 80)


@scene
def preview(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); d.rectangle([0, 0, S(W), S(H)], fill=(36, 46, 72))
    for gx in range(0, W, 80):
        for gy in range(0, H, 80): d.ellipse([S(gx - 2), S(gy - 2), S(gx + 2), S(gy + 2)], fill=(52, 64, 96))
    tf = ep.t_ev("final")
    if t < tf + .4:
        a = 1 - min(1, max(0, (t - tf) / .4))
        items = (("c1", 400, "Money with wings", "Куда уходят", "накопления"), ("c2", 960, "Hourglass not done", "Как их теряли", "целые поколения"),
                 ("c3", 1520, "Seedling", "У кого не тают", "и почему"))
        for key, x, ic, a1, a2 in items:
            u = (t - ep.t_ev(key)) / .4
            if u > 0: card(img, x, 540 + 400 * (1 - a), 500, 470, u, ic, a1, a2)
    if t > tf:
        k = pop((t - tf) / .45)
        icon_paste(img, "Credit card", 960, 430, 380 * k)
        label(img, t, tf + .4, "цифра в конце", 960, 720, (255, 214, 90), None, 96)


@scene
def endcard(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); d.rectangle([0, 0, S(W), S(H)], fill=(36, 46, 72))
    k = pop(dt / .5)
    text(d, 960, 470, "МЭД ИНВЕСТОР", 130 * k if k > 0 else 1, WHITE, w=900)
    label(img, t, t - dt + .4, "Часть 1. Почему умные перестают копить", 960, 620, (255, 214, 90), None, 64)


def tg_badge(img, cx, cy, r, k=1.):
    """Круглый знак Telegram (голубой круг с самолётиком), нарисован кодом."""
    if k <= 0: return
    r *= k; d = ImageDraw.Draw(img)
    ell(d, cx, cy, r, r, (42, 171, 238), 6)
    P = lambda x, y: (cx + (x - .5) * 2 * r, cy + (y - .5) * 2 * r)
    poly(d, [P(.22, .49), P(.76, .27), P(.67, .74), P(.50, .62), P(.41, .70), P(.40, .58)], WHITE, 0)
    poly(d, [P(.40, .58), P(.66, .36), P(.45, .60)], (200, 226, 240), 0)


@scene
def tg_cta(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); room(d, (214, 226, 240), (150, 128, 112))
    mad(img, ep, t, 560, 1080 + 520 * 1.35, 1000 * 1.35, [(tt, k["p"]) for tt, k in ep.ev.get("pose", [])])
    tc = ep.t_ev("card")
    if t > tc:  # карточка: знак Telegram + «таблица братьев»
        u = ease((t - tc) / .45); x0 = 1060 + 700 * (1 - u)
        rect(d, x0, 150, x0 + 760, 760, WHITE, 36, 6)
        tg_badge(img, x0 + 120, 260, 70, pop((t - tc) / .5))
        text(d, x0 + 215, 235, "Telegram", 50, OUT, w=900, anchor="lm")
        text(d, x0 + 215, 290, "t.me/Mad_Invest", 34, (42, 140, 210), w=700, anchor="lm")
        # мини-график братьев: серая и синяя линии
        gx0, gx1, gy0, gy1 = x0 + 70, x0 + 600, 400, 690
        d.line([S(gx0), S(gy1), S(gx1), S(gy1)], fill=(200, 200, 206), width=S(4))
        g = min(1, max(0, (t - tc - .4) / 1.2)); n = 24; k = max(2, int(n * g))
        les = [(gx0 + (gx1 - gx0) * i / n, gy1 - 70 * (1 - math.exp(-i / 6))) for i in range(k + 1)]
        sas = [(gx0 + (gx1 - gx0) * i / n, gy1 - 260 * (i / n) ** 1.6) for i in range(k + 1)]
        d.line([(S(a), S(b)) for a, b in les], fill=(170, 172, 180), width=S(9), joint="curve")
        d.line([(S(a), S(b)) for a, b in sas], fill=(42, 120, 220), width=S(11), joint="curve")
        if g >= 1:
            text(d, gx1 + 20, les[-1][1], "Лёша", 34, (120, 122, 130), w=800, anchor="lm")
            text(d, gx1 + 20, sas[-1][1], "Саша", 34, (42, 120, 220), w=900, anchor="lm")
        ty = ep.t_ev("you")
        label(img, t, ty, "а ты кто?", x0 + 330, 470, RED, None, 76)
    tl = ep.t_ev("link")
    if t > tl:
        label(img, t, tl, "первая строка в описании", 1440, 880, RED, (1440, 1040), 70)


@scene
def chapter(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); d.rectangle([0, 0, S(W), S(H)], fill=(36, 46, 72))
    k = pop(dt / .45)
    if k > 0: text(d, 960, 470, kw.get("n", "Глава"), 60 * k, (255, 214, 90), w=800)
    label(img, t, t - dt + .25, kw.get("title", ""), 960, 590, WHITE, None, 110)
