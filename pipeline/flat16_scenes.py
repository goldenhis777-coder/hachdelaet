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
    fin = kw.get("final"); E = (lambda n: -1e9) if fin else ep.t_ev
    wall(d, (238, 226, 204)); table_fg(d, 860)
    frac = 1 - .44 * ease((t - E("drain")) / 1.4)
    jar(img, 760, 900, 380, 500, frac)
    sw = 4 * math.sin(t * 1.7)
    ts = E("shake")
    if ts < t < ts + .9: sw += 12 * math.sin((t - ts) * 38) * (1 - (t - ts) / .9)
    tagx, tagy = 1330, 400
    d.line([S(760), S(400), S(tagx - 230), S(tagy)], fill=OUT, width=S(4))
    price_tag(img, tagx, tagy, "100 000 ₽", sw, struck=min(1, max(0, (t - E("strike")) / .45)),
              new="≈ 56 000 ₽", new_u=min(1, max(0, (t - E("new")) / .7)))
    if not fin:
        label(img, t, ep.t_ev("label1"), "столько они могут купить", 1330, 720, RED, (1330, 560), 72)
        tl = ep.t_ev("lock")
        k = popin(t, tl)
        if k: icon_paste(img, "Locked", 300, 330, 190 * k)
        label(img, t, tl + .3, "никто не трогал", 300, 500, INKC, None, 68)


import os
import numpy as np
ROOM = os.environ.get("ROOM", "plain")


def bookshelf(d, x0, y0, w, h):
    rect(d, x0, y0, x0 + w, y0 + h, (150, 104, 70), 6, 6)
    rng = np.random.default_rng(int(x0)); rows = 3; rh = (h - 30) / rows
    cols = [(196, 72, 64), (64, 120, 176), (232, 184, 72), (84, 150, 104), (120, 92, 160), (230, 230, 220)]
    for r in range(rows):
        yb = y0 + 15 + rh * (r + 1); x = x0 + 18
        d.rectangle([S(x0 + 10), S(yb - 6), S(x0 + w - 10), S(yb + 4)], fill=(120, 80, 52))
        while x < x0 + w - 40:
            bw, bh = rng.uniform(18, 34), rh * rng.uniform(.62, .9)
            rect(d, x, yb - 6 - bh, x + bw, yb - 6, cols[int(rng.integers(0, len(cols)))], 3, 3); x += bw + 4


def room(d, col=(206, 214, 226), floor=(150, 128, 112), st=None):
    st = st or ROOM
    if st == "loft":  # кирпич, большое окно, бетонный пол
        d.rectangle([0, 0, S(W), S(H)], fill=(190, 104, 84))
        for r, y in enumerate(range(0, 820, 44)):
            off = 0 if r % 2 else 60
            for x in range(-120 + off, W, 120): d.rectangle([S(x + 3), S(y + 3), S(x + 117), S(y + 41)], fill=(204, 118, 96))
        rect(d, 1240, 120, 1760, 640, (60, 64, 70), 4, 6); rect(d, 1260, 140, 1740, 620, (176, 214, 236), 0, 0)
        for x in (1420, 1580): d.line([S(x), S(140), S(x), S(620)], fill=(60, 64, 70), width=S(10))
        d.line([S(1260), S(380), S(1740), S(380)], fill=(60, 64, 70), width=S(10))
        d.rectangle([0, S(820), S(W), S(H)], fill=(150, 152, 156)); d.line([0, S(820), S(W), S(820)], fill=OUT, width=S(5))
        return "loft"
    if st == "study":  # кабинет: деревянные панели, книжный шкаф, лампа
        d.rectangle([0, 0, S(W), S(H)], fill=(232, 220, 196))
        d.rectangle([0, S(560), S(W), S(820)], fill=(176, 128, 88))
        for x in range(0, W, 160): d.line([S(x), S(560), S(x), S(820)], fill=(150, 106, 72), width=S(4))
        d.line([0, S(560), S(W), S(560)], fill=OUT, width=S(5))
        bookshelf(d, 1360, 140, 420, 640)
        rect(d, 140, 170, 480, 420, (255, 250, 236), 4, 6); rect(d, 165, 195, 455, 395, (120, 168, 120), 0, 3)
        d.rectangle([0, S(820), S(W), S(H)], fill=(120, 84, 60)); d.line([0, S(820), S(W), S(820)], fill=OUT, width=S(5))
        return "study"
    if st == "living":  # гостиная: обои в полоску, торшер, ковёр
        d.rectangle([0, 0, S(W), S(H)], fill=(222, 232, 222))
        for x in range(0, W, 90): d.rectangle([S(x), 0, S(x + 40), S(820)], fill=(210, 224, 212))
        d.rectangle([0, S(820), S(W), S(H)], fill=(196, 160, 120)); d.line([0, S(820), S(W), S(820)], fill=OUT, width=S(5))
        rect(d, 1560, 360, 1572, 800, (80, 80, 86), 4, 4); poly(d, [(1490, 360), (1640, 360), (1610, 250), (1520, 250)], (250, 214, 130), 5)
        rect(d, 150, 160, 470, 400, (255, 252, 244), 6, 6); rect(d, 172, 182, 448, 378, (250, 200, 150), 0, 3)
        ell(d, 330, 290, 60, 60, (240, 150, 100), 0)
        return "living"
    if st == "night":  # вечер: тёмно-синие стены, окно с огнями, тёплая лампа
        d.rectangle([0, 0, S(W), S(H)], fill=(52, 62, 96))
        rect(d, 1280, 130, 1760, 600, (40, 44, 60), 6, 6); rect(d, 1300, 150, 1740, 580, (24, 30, 58), 0, 0)
        rng = np.random.default_rng(5)
        for _ in range(60):
            x, y = rng.uniform(1310, 1720), rng.uniform(330, 570)
            d.rectangle([S(x), S(y), S(x + 10), S(y + 14)], fill=(250, 214, 120) if rng.random() < .6 else (110, 130, 180))
        d.ellipse([S(80), S(80), S(700), S(700)], fill=(70, 78, 108))
        rect(d, 360, 120, 372, 330, (30, 30, 36), 3, 3); poly(d, [(290, 330), (440, 330), (410, 410), (320, 410)], (250, 206, 120), 5)
        d.rectangle([0, S(820), S(W), S(H)], fill=(70, 58, 64)); d.line([0, S(820), S(W), S(820)], fill=OUT, width=S(5))
        return "night"
    if st == "modern":  # минимализм: двухцветная стена, полка с растениями, светлый пол
        d.rectangle([0, 0, S(W), S(H)], fill=(244, 240, 234))
        d.polygon([(0, 0), (S(820), 0), (S(520), S(820)), (0, S(820))], fill=(250, 214, 170))
        rect(d, 1300, 330, 1760, 352, (60, 60, 66), 4, 4)
        d.rectangle([0, S(820), S(W), S(H)], fill=(212, 200, 186)); d.line([0, S(820), S(W), S(820)], fill=OUT, width=S(5))
        return "modern"
    wall(d, col, floor, 820)
    return "plain"


@scene
def mad_talk(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); rs = room(d, kw.get("wall", (206, 214, 226)), st=kw.get("room"))
    if rs == "plain":
        rect(d, 230, 200, 560, 470, WHITE, 10, 6)  # постер с графиком
        pts = [(270, 420), (340, 380), (400, 400), (470, 300), (530, 250)]
        d.line([(S(x), S(y)) for x, y in pts], fill=(60, 150, 90), width=S(10), joint="curve")
    if rs in ("plain", "modern", "loft"):
        icon_paste(img, "Potted plant", 1620 if rs != "modern" else 1440, 690 if rs != "modern" else 250, 260 if rs != "modern" else 150)
    if rs == "modern": icon_paste(img, "Cactus", 1640, 260, 130)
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
    if k <= 0 or r * k < 3: return
    r *= k; d = ImageDraw.Draw(img)
    ell(d, cx, cy, r, r, (42, 171, 238), 6)
    P = lambda x, y: (cx + (x - .5) * 2 * r, cy + (y - .5) * 2 * r)
    poly(d, [P(.22, .49), P(.76, .27), P(.67, .74), P(.50, .62), P(.41, .70), P(.40, .58)], WHITE, 0)
    poly(d, [P(.40, .58), P(.66, .36), P(.45, .60)], (200, 226, 240), 0)


@scene
def tg_cta(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); room(d, (214, 226, 240), (150, 128, 112), st=kw.get("room"))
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


# ================= полный ролик: оверлеи и сцены глав =================
import flat16 as _F
from flat16 import font, MONT, HAND, hand_write as _hw
import topviz

COLS = {"red": RED, "ink": INKC, "white": WHITE, "yellow": (255, 214, 90), "green": GREEN, "blue": (42, 120, 220)}


def hero(img, s, x, y, size, col="gold", k=1.):
    if k <= 0 or size * k < 6: return
    im = topviz.hero_text(s, int(S(size) * k), col)
    img.alpha_composite(im, (S(x) - im.width // 2, S(y) - im.height // 2))


def banner(img, n, title, u):
    """Плашка главы слева сверху: выезжает, держится, уезжает (u 0..1 за всё время показа)."""
    a = ease(min(1, u * 6)) * ease(min(1, (1 - u) * 6)); x = -620 + 680 * a
    d = ImageDraw.Draw(img)
    rect(d, x, 50, x + 600, 170, (36, 46, 72), 24, 0)
    text(d, x + 36, 86, n, 30, (255, 214, 90), w=800, anchor="lm")
    text(d, x + 36, 134, title, 40, WHITE, w=800, anchor="lm")


def ice(img, x, y, u):
    d = ImageDraw.Draw(img); k = 1 - .85 * ease(u)
    pw = 120 + 220 * ease(u)
    d.ellipse([S(x - pw), S(y - 20), S(x + pw), S(y + 26)], fill=(170, 210, 236))
    if k > .05:
        sz = 150 * k
        rect(d, x - sz, y - 2 * sz, x + sz, y, (206, 236, 250), 30 * k, 6)
        text(d, x, y - sz, "₽", 120 * k, (120, 170, 210), w=900)


def draw_overlays(img, ep, t, shot_t0):
    for t0, kw in ep.ev.get("ov", []):
        if t0 < shot_t0 - .01 or t < t0: continue
        dur = kw.get("dur", 1e9)
        if t > t0 + dur: continue
        dt = t - t0; k = kw["k"]; c = COLS.get(kw.get("col", "ink"), INKC)
        if k == "icon":
            kk = popin(t, t0)
            if kk: icon_paste(img, kw["name"], kw["x"], kw["y"], kw.get("size", 220) * kk, rot=kw.get("rot", 0))
        elif k == "label": label(img, t, t0, kw["s"], kw["x"], kw["y"], c, kw.get("arrow"), kw.get("size", 70))
        elif k == "hero": hero(img, kw["s"], kw["x"], kw["y"], kw.get("size", 150), kw.get("hc", "gold"), pop(dt / .4))
        elif k == "cross": cross(img, kw["x"], kw["y"], kw.get("r", 120), dt / .5)
        elif k == "card": card(img, kw["x"], kw["y"], kw.get("w", 420), kw.get("h", 400), dt / .4, kw["icon"], kw["cap"], kw.get("sub"))
        elif k == "banner": banner(img, kw["n"], kw["title"], dt / dur)
        elif k == "ice": ice(img, kw["x"], kw["y"], dt / kw.get("melt", 6))
        elif k == "tg": tg_badge(img, kw["x"], kw["y"], kw.get("r", 80), pop(dt / .45))
        elif k == "frame":
            dd = ImageDraw.Draw(img); a = .6 + .4 * math.sin(dt * 6)
            dd.rectangle([S(14), S(14), S(W - 14), S(H - 14)], outline=tuple(int(v * a + 255 * (1 - a)) for v in RED), width=S(22))
        elif k == "disc":
            dd = ImageDraw.Draw(img); rect(dd, 360, 1000, 1560, 1056, (36, 46, 72), 20, 0)
            text(dd, 960, 1028, kw.get("s", "Расчёт условный. Доходность не гарантирована. Не инвестиционная рекомендация."), 26, WHITE, w=600)
        elif k == "dim":
            img.alpha_composite(Image.new("RGBA", img.size, (250, 248, 240, int(210 * min(1, dt / .25)))))


_F.OVERLAY.append(draw_overlays)


def shelves(d, x0, x1, ys, seed=1):
    rng = np.random.default_rng(seed); cols = [(220, 90, 80), (90, 150, 210), (240, 190, 70), (110, 180, 120), (230, 230, 220), (180, 120, 200)]
    for y in ys:
        rect(d, x0, y, x1, y + 16, (170, 170, 178), 3, 4); x = x0 + 14
        while x < x1 - 60:
            w_, h_ = rng.uniform(40, 80), rng.uniform(60, 120)
            rect(d, x, y - h_, x + w_, y, cols[int(rng.integers(0, 6))], 6, 4); x += w_ + 10


@scene
def coupon(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); room(d, st=kw.get("room", "modern"))
    tc = ep.t_ev("coupon"); u = ease((t - tc) / .5)
    ts = ep.t_ev("shrink"); sk = 1 - .25 * ease((t - ts) / 3)
    cx, cy = 960, 520; w, h = 760 * sk, 380 * sk
    if u < 1:  # купюра
        a = 1 - u
        rect(d, cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, (138, 196, 128), 30, 6)
        text(d, cx, cy, "1 000 ₽", 110 * sk, (60, 110, 56), w=900)
    if u > 0:
        rect(d, cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, (255, 236, 170), 18, 6)
        for k in range(14): d.line([S(cx - w / 2 + 120), S(cy - h / 2 + 14 + k * h / 14), S(cx - w / 2 + 120), S(cy - h / 2 + 14 + k * h / 14 + h / 28)], fill=(200, 170, 90), width=S(5))
        text(d, cx - w / 2 + 62, cy, "ТАЛОН", 28 * sk, (170, 130, 60), w=900)
        items = ("Bread", "Fuel pump", "House", "Airplane")
        for i, nm in enumerate(items):
            ti = ep.t_ev(f"ci{i}"); k = popin(t, ti)
            gone = ts + .7 + i * .7
            if t > gone: k *= max(0, 1 - (t - gone) / .4) if i >= 2 else 1
            if k: icon_paste(img, nm, cx - w / 2 + 230 + i * 150 * sk, cy, 130 * sk * k)


@scene
def shop(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); wall(d, (232, 236, 240), (200, 200, 206), 820)
    shelves(d, 80, 1840, (300, 520, 740))
    toon(img, "man1", 560, 1150, 1.15, t, 0., POSES["hold"], "worried", blink_at(t, 3))
    icon_paste(img, "Basket", 640, 930, 200)
    label(img, t, t - dt + .4, "обычный человек", 560, 160, INKC, None, 66)


def basket(img, cx, by, n, tag, t0, t):
    d = ImageDraw.Draw(img)
    items = ("Bread", "Cheese wedge", "Glass of milk", "Red apple", "Carrot", "Egg")
    for i in range(n):
        icon_paste(img, items[i], cx - 150 + (i % 3) * 150, by - 230 - (i // 3) * 90, 130)
    poly(d, [(cx - 260, by - 210), (cx + 260, by - 210), (cx + 210, by), (cx - 210, by)], (196, 140, 80), 6)
    for k in range(1, 4): d.line([S(cx - 250 + k * 8), S(by - 210 + k * 52), S(cx + 250 - k * 8), S(by - 210 + k * 52)], fill=(160, 108, 58), width=S(5))
    price_tag(img, cx, by + 90, tag, 0)


@scene
def baskets(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); wall(d, (246, 240, 228), (226, 214, 196), 820)
    t0 = t - dt
    basket(img, 520, 760, 6, "1 000 ₽", t0, t); text(d, 520, 140, "2016", 70, INKC, w=900)
    if t > t0 + 1.5:
        basket(img, 1400, 760, 3, "1 000 ₽", t0, t); text(d, 1400, 140, "2025", 70, RED, w=900)
    label(img, t, ep.t_ev("same1000"), "та же тысяча", 1400, 980, RED, None, 66)


@scene
def soviet(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, S(W), S(H)], fill=(232, 210, 170))
    for y in range(0, 820, 70):
        for x in range(0 if (y // 70) % 2 else 35, W, 70):
            poly(d, [(x, y + 20), (x + 14, y + 6), (x + 28, y + 20), (x + 14, y + 34)], (220, 192, 148), 0)
    d.rectangle([0, S(820), S(W), S(H)], fill=(150, 104, 70)); d.line([0, S(820), S(W), S(820)], fill=OUT, width=S(5))
    rect(d, 1500, 220, 1780, 820, (246, 244, 236), 30, 6); d.line([S(1520), S(470), S(1760), S(470)], fill=OUT, width=S(4))
    rect(d, 1740, 300, 1752, 420, (170, 170, 176), 4, 3)
    toon(img, "kolya", 640, 1150, 1.2, t, 0., POSES["chest"] if kw.get("hold") else POSES["rest"], kw.get("expr", "neutral"), blink_at(t, 5))
    rect(d, 1010, 520, 1250, 760, (70, 130, 90), 10, 6); text(d, 1130, 600, "СБЕР-", 30, (220, 236, 220), w=900); text(d, 1130, 640, "КНИЖКА", 30, (220, 236, 220), w=900)
    if not kw.get("plain"):
        label(img, t, t - dt + .5, "собирательный образ", 640, 140, INKC, (640, 270), 64)
        tm = ep.t_ev("money10k")
        k = popin(t, tm)
        if k: price_tag(img, 1170, 400, "10 000 р.", -4)
        k2 = popin(t, ep.t_ev("car"))
        if k2: text(d, 1370, 640, "=", 90, INKC, w=900); icon_paste(img, "Automobile", 1360, 760, 200 * k2)


@scene
def boom(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); d.rectangle([0, 0, S(W), S(H)], fill=(40, 40, 52))
    text(d, 960, 150, "1992", 120, (255, 214, 90), w=900)
    tb = ep.t_ev("x25")
    if t > tb: hero(img, "×25", 960, 340, 170, "red", pop((t - tb) / .4)); label(img, t, tb + .2, "цены за год", 960, 470, WHITE, None, 66)
    tp = ep.t_ev("pct")
    sq = 1.
    if t > tp:
        u = min(1, (t - tp) / .35); y = -200 + (620 + 200) * ease(u)
        hero(img, "2 500%", 960, y, 200, "red"); sq = 1 - .55 * ease((t - tp - .3) / .2) if t > tp + .3 else 1
    hh = 220 * sq
    rect(d, 830, 1000 - hh, 1090, 1000, (70, 130, 90), 10, 6)
    if sq > .6: text(d, 960, 1000 - hh / 2, "СБЕРКНИЖКА", 30, (220, 236, 220), w=900)


@scene
def bread(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); wall(d, (240, 228, 206)); table_fg(d, 840)
    icon_paste(img, "Bread", 480, 640, 420)
    for i, (key, s) in enumerate((("b1", "июнь 1992: 11 р."), ("b2", "ноябрь 1992: 20 р."), ("b3", "январь 1994: 300 р."))):
        k = popin(t, ep.t_ev(key))
        if k: price_tag(img, 1330, 210 + i * 210, s, -3 + 3 * i, col=(250, 214, 90) if i < 2 else (250, 160, 140), fs=44)
    tc = ep.t_ev("notcar")
    if t > tc:
        img.alpha_composite(Image.new("RGBA", img.size, (250, 248, 240, int(225 * min(1, (t - tc) / .3)))))
        icon_paste(img, "Automobile", 600, 480, 300); cross(img, 600, 480, 170, (t - tc - .2) / .5)
        k = popin(t, ep.t_ev("loaves"))
        if k:
            for i in range(5): icon_paste(img, "Bread", 1150 + (i % 3) * 170, 400 + (i // 3) * 150, 150 * k)
            label(img, t, ep.t_ev("loaves") + .2, "≈ 33 буханки", 1320, 760, RED, None, 80)


@scene
def exchange(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); wall(d, (196, 200, 206), (150, 150, 156), 860)
    rect(d, 560, 180, 1360, 860, (232, 222, 196), 10, 6); rect(d, 640, 520, 1280, 760, (170, 200, 220), 0, 5)
    rect(d, 620, 230, 1300, 470, (24, 24, 28), 12, 6); text(d, 960, 280, "ОБМЕН ВАЛЮТ", 34, (200, 200, 200), w=800)
    rates = kw.get("rates", [6]); tr = ep.t_ev("rates")
    i = 0 if t < tr else min(len(rates) - 1, int((t - tr) / .55))
    text(d, 960, 380, f"$ = {rates[i]} р.", 96, (255, 196, 60) if i == 0 else (255, 90, 70), w=900)
    if kw.get("queue") and t > tr + .8:
        for k, kind in enumerate(("man1", "woman", "man2", "kolya")):
            toon(img, kind, 200 + k * 140 if k < 2 else 1560 + (k - 2) * 220, 1180, .8, t, 0., POSES["rest"], "worried", blink_at(t, k), seed=k)
    if not kw.get("queue"): label(img, t, t - dt + .4, "август 1998", 960, 960, INKC, None, 76)


@scene
def tv(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); room(d, st="living")
    rect(d, 600, 220, 1320, 760, (90, 70, 60), 40, 6); rect(d, 660, 270, 1150, 700, (120, 140, 150), 30, 5)
    for k in range(3): ell(d, 1235, 340 + k * 90, 28, 28, (60, 50, 44), 4)
    rect(d, 760, 760, 800, 840, (60, 50, 44), 4, 4); rect(d, 1120, 760, 1160, 840, (60, 50, 44), 4, 4)
    if (t * 12) % 1 < .5: d.line([S(670), S(300 + (t * 400) % 380), S(1140), S(300 + (t * 400) % 380)], fill=(140, 160, 170), width=S(6))
    k = popin(t, t - dt + .2)
    if k:
        text(d, 905, 440, "«Девальвации", 52, WHITE, w=900); text(d, 905, 510, "не будет»", 52, WHITE, w=900)
        text(d, 905, 620, "14.08.1998", 36, (255, 214, 90), w=800)


@scene
def brothers(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, S(W / 2), S(H)], fill=(214, 216, 222)); d.rectangle([S(W / 2), 0, S(W), S(H)], fill=(214, 236, 216))
    d.rectangle([0, S(820), S(W), S(H)], fill=(170, 150, 130)); d.line([0, S(820), S(W), S(820)], fill=OUT, width=S(5))
    d.rectangle([S(W / 2 - 12), 0, S(W / 2 + 12), S(H)], fill=OUT)
    text(d, 480, 110, "Лёша", 64, INKC, w=900); text(d, 1440, 110, "Саша", 64, (40, 120, 80), w=900)
    toon(img, "lesha", 420, 1150, 1.05, t, 0., POSES["rest"], kw.get("le", "neutral"), blink_at(t, 1), seed=1)
    toon(img, "sasha", 1360, 1150, 1.05, t, 0., POSES["rest"], "neutral", blink_at(t, 2), seed=2)
    tb = ep.t_ev("box")
    if t > tb:  # коробка Лёши
        k = pop((t - tb) / .4); rect(d, 640, 900 - 150 * k, 900, 900, (196, 150, 100), 8, 6)
        text(d, 770, 900 - 75 * k, "₽", 70 * k, (120, 84, 50), w=900)
        label(img, t, ep.t_ev("safer"), "«так надёжнее»", 480, 230, INKC, None, 62)
    tp = ep.t_ev("plant")
    if t > tp:  # дерево Саши растёт
        g = ease((t - tp) / 8)
        rect(d, 1600, 800, 1760, 900, (200, 110, 80), 10, 6)
        d.line([S(1680), S(800), S(1680), S(800 - 380 * g)], fill=(110, 80, 50), width=S(16))
        for k in range(int(1 + 7 * g)):
            yy = 800 - 60 - k * 42 * g * 1.2; xx = 1680 + (-1) ** k * (40 + 10 * k)
            icon_paste(img, "Coin", xx, yy, 70)
        tm = ep.t_ev("many")
        if t > tm:
            label(img, t, tm, "в несколько мест", 1440, 230, (40, 120, 80), None, 62)


@scene
def columns(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); wall(d, (246, 244, 236), (226, 222, 210), 900)
    u = ease(dt / 1.2); base = 880
    for x, v, lab, col in ((620, 600, "Лёша: 600 тыс.", (170, 172, 180)), (1300, 820, "Саша: 820 тыс.", (42, 120, 220))):
        hh = v / 820 * 520 * u
        rect(d, x - 140, base - hh, x + 140, base, col, 14, 6)
        if u > .9: text(d, x, base - hh - 50, lab, 46, INKC, w=900)
    label(img, t, ep.t_ev("joke"), "«И ради этого ты всё это читал?»", 960, 110, RED, None, 68)


@scene
def snowball(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); d.rectangle([0, 0, S(W), S(H)], fill=(200, 228, 246))
    poly(d, [(0, 220), (W, 900), (W, H + 20), (0, H + 20)], (250, 252, 255), 6)
    u = min(1, dt / 9); x = 120 + 1500 * ease(u); y = 220 + (900 - 220) * (x / W)
    r = 30 + 190 * u ** 1.7
    ell(d, x, y - r - 4, r, r, WHITE, 6); d.arc([S(x - r * .6), S(y - r * 1.6), S(x + r * .3), S(y - r * .7)], 200, 320, fill=(200, 220, 236), width=S(6))
    label(img, t, ep.t_ev("compound"), "проценты на проценты", 1300, 220, INKC, None, 74)


@scene
def bigchart(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); wall(d, (248, 248, 244))
    x0, x1, y0, yb = 220, 1500, 160, 860
    d.line([S(x0), S(yb), S(x1), S(yb)], fill=(150, 150, 160), width=S(4))
    for yr in (0, 5, 10, 15, 20): text(d, x0 + (x1 - x0) * yr / 20, yb + 40, f"{yr} лет", 30, (110, 110, 120), w=600)
    series = (("Лёша: ~0,75 млн", (170, 172, 180), (0, .45, .67, .75, .75)), ("вклад: ~1,84 млн", (110, 160, 120), (0, .55, 1.02, 1.44, 1.84)), ("Саша: ~3,08 млн", (42, 120, 220), (0, .61, 1.28, 2.08, 3.08)))
    for i, (lab, col, vals) in enumerate(series):
        ti = ep.t_ev(f"line{i}", default=t - dt + i * 1.5)
        g = min(1, max(0, (t - ti) / 2.5))
        if g <= 0: continue
        n = 40; pts = []
        for j in range(int(n * g) + 1):
            s_ = j / n * 4; a = int(min(3, s_)); f = s_ - a
            v = vals[a] + (vals[a + 1] - vals[a]) * f
            pts.append((x0 + (x1 - x0) * s_ / 4, yb - v / 3.1 * (yb - y0)))
        if len(pts) > 1: d.line([(S(a), S(b)) for a, b in pts], fill=col, width=S(12 if i == 2 else 8), joint="curve")
        if g >= 1: text(d, x1 + 20, pts[-1][1], lab, 36, col if i else (120, 122, 130), w=900, anchor="lm")
    text(d, x0, 100, "Сколько это в сегодняшних деньгах, млн ₽", 34, INKC, w=700, anchor="lm")
    tx = ep.t_ev("x4")
    if t > tx: hero(img, "×4", 860, 360, 200, "green", pop((t - tx) / .4))


@scene
def credit(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); wall(d, (232, 232, 240), (196, 196, 210), 820)
    toon(img, "man1", 520, 1150, 1.05, t, 0., POSES["rest"], "neutral", blink_at(t, 2))
    toon(img, "man2", 1400, 1150, 1.05, t, 0., POSES["rest"], "worried", blink_at(t, 4))
    tr = ep.t_ev("rich")
    if t > tr: icon_paste(img, "House", 520, 280, 260 * pop((t - tr) / .4)); label(img, t, tr + .3, "богатеет", 520, 470, GREEN, None, 72)
    ts = ep.t_ev("sink")
    if t > ts:
        n = min(7, int((t - ts) / .25) + 1)
        for k in range(n): icon_paste(img, "Page facing up", 1300 + (k % 3) * 90, 330 - k * 26, 150, rot=(-10 + 7 * k) % 20 - 10)
        label(img, t, ts + .4, "тонет в кредитах", 1400, 520, RED, None, 72)
    tp = ep.t_ev("part2")
    if t > tp: hero(img, "ЧАСТЬ 2", 960, 120, 110, "blue", pop((t - tp) / .4))


# ================= «фильм»: Мэд-ведущий в истории =================
from flat16 import mad_pose  # noqa


def mad_seq(ep):
    return [(tt, k["p"]) for tt, k in ep.ev.get("pose", [])]


def walk_x(t, t0, x_from, x_to, dur=.9):
    u = ease((t - t0) / dur); return x_from + (x_to - x_from) * u, (math.sin((t - t0) * 14) * 10 if u < 1 else 0)


def soviet_bg(d):
    d.rectangle([0, 0, S(W), S(H)], fill=(232, 210, 170))
    for y in range(0, 820, 70):
        for x in range(0 if (y // 70) % 2 else 35, W, 70):
            poly(d, [(x, y + 20), (x + 14, y + 6), (x + 28, y + 20), (x + 14, y + 34)], (220, 192, 148), 0)
    d.rectangle([0, S(820), S(W), S(H)], fill=(150, 104, 70)); d.line([0, S(820), S(W), S(820)], fill=OUT, width=S(5))


def sberbook(d, cx, cy, sq=1.):
    hh = 240 * sq
    rect(d, cx - 120, cy + 120 - hh, cx + 120, cy + 120, (70, 130, 90), 10, 6)
    if sq > .6:
        text(d, cx, cy + 120 - hh * .62, "СБЕР-", 30, (220, 236, 220), w=900); text(d, cx, cy + 120 - hh * .45, "КНИЖКА", 30, (220, 236, 220), w=900)


def counter_tag(img, cx, cy, v0, v1, t, t0, dur, fmt, rot=-4, col=(250, 214, 90), fs=64):
    u = ease((t - t0) / dur) if t >= t0 else 0
    v = v0 + (v1 - v0) * u
    price_tag(img, cx, cy, fmt(v), rot, col=col, fs=fs)


@scene
def soviet_mad(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); soviet_bg(d); t0 = t - dt
    toon(img, "kolya", 1060, 1150, 1.15, t, 0., POSES["chest"] if t > ep.t_ev("saves") else POSES["rest"], "neutral", blink_at(t, 5))
    x, bob = walk_x(t, t0, -300, 400)
    mad(img, ep, t, x, 1080 + 520 * 1.25 + bob, 1000 * 1.25, mad_seq(ep))
    k = popin(t, ep.t_ev("eng"))
    if k: icon_paste(img, "Triangular ruler", 1260, 330, 150 * k)
    k = popin(t, ep.t_ev("nodrink"))
    if k: icon_paste(img, "Wine glass", 860, 330, 140 * k); cross(img, 860, 330, 80, (t - ep.t_ev("nodrink") - .15) / .4)
    ts = ep.t_ev("saves"); sberbook(d, 1600, 640)
    for j in range(3):  # монеты падают в книжку
        tj = ts + j * .35
        if tj < t < tj + .6: icon_paste(img, "Coin", 1600, 300 + 380 * ease((t - tj) / .6), 90)
    if t > ep.t_ev("count10k"):
        counter_tag(img, 1610, 340, 0, 10000, t, ep.t_ev("count10k"), 1.1, lambda v: f"{int(v):,} р.".replace(",", " "))
    tc = ep.t_ev("car")
    if t > tc:
        img.alpha_composite(Image.new("RGBA", img.size, (250, 244, 230, int(235 * min(1, (t - tc) / .25)))))
        sberbook(d := ImageDraw.Draw(img), 600, 470); text(d, 960, 560, "=", 150, INKC, w=900)
        icon_paste(img, "Automobile", 1330, 560, 460 * pop((t - tc) / .4))
        label(img, t, tc + .4, "по тем временам", 1060, 880, INKC, None, 70)


@scene
def cal_flip(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); wall(d, kw.get("wall", (226, 214, 190)))
    y0, y1 = kw["years"]; dur = kw.get("dur", 1.6); u = min(1, dt / dur)
    yr = int(y0 + (y1 - y0) * ease(u))
    rect(d, 660, 170, 1260, 900, WHITE, 24, 8); rect(d, 660, 170, 1260, 330, (200, 64, 58), 24, 8)
    for x in (760, 960, 1160): ell(d, x, 170, 18, 30, (90, 90, 96), 5)
    text(d, 960, 620, str(yr), 230 * (1 + .12 * max(0, 1 - (dt - dur) * 4) if dt > dur else 1), RED if u >= 1 else OUT, w=900)
    if u < 1:  # улетающие листы
        ph = (dt * (y1 - y0) / dur) % 1
        rect(d, 680 + ph * 300, 340 - ph * 500, 1240 + ph * 300, 880 - ph * 560, (246, 246, 240), 10, 4)
    label(img, t, t - dt + dur + .1, kw.get("note", ""), 960, 990, INKC, None, 72)


@scene
def mad_react(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); room(d, st=kw.get("room", "night"))
    mad(img, ep, t, 960, 1080 + 520 * 1.9, 1000 * 1.9, mad_seq(ep), expr=kw.get("expr"))
    if kw.get("s"): label(img, t, t - dt + .1, kw["s"], 1500, 300, RED, None, 90)


@scene
def bread2(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); wall(d, (240, 228, 206)); table_fg(d, 840)
    icon_paste(img, "Bread", 470, 640, 420)
    t1, t2, t3 = ep.t_ev("b1"), ep.t_ev("b2"), ep.t_ev("b3")
    if t > t1:
        if t < t2: v = 11
        elif t < t3: v = 11 + 9 * ease((t - t2) / .6)
        else: v = 20 + 280 * ease((t - t3) / 1.0)
        big = t > t3 and v > 150
        wob = 6 * math.sin((t - t3) * 30) * max(0, 1 - (t - t3 - 1) / .6) if t > t3 + .9 else 0
        price_tag(img, 1300, 380, f"{int(v)} р.", -3 + wob, col=(250, 160, 140) if big else (250, 214, 90), fs=110 if not big else 130)
        ys = "июнь 1992" if t < t2 else ("ноябрь 1992" if t < t3 else "январь 1994")
        label(img, t, t1 if t < t2 else (t2 if t < t3 else t3), ys, 1300, 640, INKC, None, 78)
    tc = ep.t_ev("notcar")
    if t > tc:
        img.alpha_composite(Image.new("RGBA", img.size, (250, 248, 240, int(235 * min(1, (t - tc) / .3)))))
        tl = ep.t_ev("loaves")
        u = ease((t - tc) / .8)
        if t < tl: icon_paste(img, "Automobile", 960, 470, 420 * (1 - .5 * u)); cross(img, 960, 470, 200 * (1 - .5 * u), (t - tc - .2) / .4)
        if t > tl:
            n = min(30, int((t - tl) / .05))
            for j in range(n):
                xx = 260 + (j % 10) * 155; yy = 300 + (j // 10) * 150
                fall = min(1, (t - tl - j * .05) / .25); icon_paste(img, "Bread", xx, yy - 300 * (1 - fall), 120)
            label(img, t, tl + .6, "≈ 30 буханок", 960, 820, RED, None, 96)


@scene
def kolya_sad(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); soviet_bg(d)
    toon(img, "kolya", 1250, 1150, 1.15, t, 0., POSES["rest"], "worried", blink_at(t, 5))
    mad(img, ep, t, 480, 1080 + 520 * 1.25, 1000 * 1.25, mad_seq(ep))
    k = popin(t, ep.t_ev("onebasket"))
    if k:
        icon_paste(img, "Basket", 1600, 520, 230 * k)
        for j in range(3): icon_paste(img, "Egg", 1550 + j * 50, 440, 80 * k)
        label(img, t, ep.t_ev("onebasket") + .2, "всё в одном месте", 1560, 230, RED, None, 70)


def board(d, rate, red=False):
    rect(d, 1020, 160, 1820, 430, (24, 24, 28), 12, 7); text(d, 1420, 210, "ОБМЕН ВАЛЮТ", 34, (200, 200, 200), w=800)
    text(d, 1420, 330, f"$ = {rate:.2f} р.", 96, (255, 80, 64) if red else (255, 196, 60), w=900)


@scene
def exchange2(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); wall(d, (196, 200, 206), (150, 150, 156), 860)
    rect(d, 960, 120, 1880, 860, (232, 222, 196), 10, 6); rect(d, 1060, 500, 1780, 760, (170, 200, 220), 0, 5)
    tr = ep.t_ev("rates")
    rate = 6. if t < tr else 6 + 15.2 * ease((t - tr) / 2.0)
    board(d, rate, t > tr)
    q = kw.get("queue", 1)
    qx = (560, 330, 100) if q > 1 else (720,)
    for k, kind in enumerate(("woman", "man2", "kolya")[:q]):
        toon(img, kind, qx[k], 1180, .8, t, 0., POSES["rest"], "worried" if t > tr else "neutral", blink_at(t, k), seed=k)
    mad(img, ep, t, 830 if q > 1 else 380, 1080 + 520 * 1.15, 1000 * 1.15, mad_seq(ep))
    ts = ep.t_ev("stamp")
    if t > ts:
        k = pop((t - ts) / .25); lay = Image.new("RGBA", (S(820), S(260)), (0, 0, 0, 0)); dd = ImageDraw.Draw(lay)
        dd.rounded_rectangle([S(10), S(10), S(810), S(250)], S(20), outline=(214, 40, 40), width=S(16))
        dd.text((S(410), S(130)), "ДЕФОЛТ", font=font(MONT, S(150), 900), fill=(214, 40, 40), anchor="mm")
        lay = lay.rotate(-12, Image.BICUBIC, expand=True)
        if k != 1: lay = lay.resize((max(1, int(lay.width * k)), max(1, int(lay.height * k))))
        img.alpha_composite(lay, (S(1420) - lay.width // 2, S(640) - lay.height // 2))
    tx = ep.t_ev("x3")
    if t > tx: hero(img, "×3 дешевле", 1420, 960, 110, "red", pop((t - tx) / .4))


@scene
def tv2(img, ep, t, dt, kw):
    d = ImageDraw.Draw(img); room(d, st="living")
    rect(d, 900, 230, 1620, 770, (90, 70, 60), 40, 6); rect(d, 960, 280, 1450, 710, (120, 140, 150), 30, 5)
    for k in range(3): ell(d, 1535, 350 + k * 90, 28, 28, (60, 50, 44), 4)
    d.line([S(1150), S(230), S(1050), S(90)], fill=OUT, width=S(6)); d.line([S(1250), S(230), S(1350), S(80)], fill=OUT, width=S(6))
    k = popin(t, t - dt + .25)
    if k:
        text(d, 1205, 440, "«Девальвации", 52, WHITE, w=900); text(d, 1205, 510, "не будет»", 52, WHITE, w=900)
        text(d, 1205, 620, "14.08.1998", 36, (255, 214, 90), w=800)
    mad(img, ep, t, 430, 1080 + 520 * 1.25, 1000 * 1.25, mad_seq(ep))
    label(img, t, ep.t_ev("doubt"), "ну-ну…", 520, 180, RED, None, 80)


@scene
def stage_lower(img, ep, t, dt, kw):  # noqa (плашка — через оверлей)
    pass


def lower_third(img, t, t0, dur=3.2):
    if not (t0 <= t < t0 + dur): return
    u = (t - t0) / dur; a = ease(min(1, u * 6)) * ease(min(1, (1 - u) * 6)); x = -560 + 620 * a
    d = ImageDraw.Draw(img)
    rect(d, x, 900, x + 520, 1010, (36, 46, 72), 22, 0); rect(d, x, 900, x + 14, 1010, (255, 196, 60), 0, 0)
    text(d, x + 44, 935, "Мэд Инвестор", 40, WHITE, w=900, anchor="lm"); text(d, x + 44, 980, "ведущий канала", 28, (190, 200, 220), w=600, anchor="lm")


_old_ov = draw_overlays


def draw_overlays2(img, ep, t, shot_t0):
    _old_ov(img, ep, t, shot_t0)
    for t0, kw in ep.ev.get("lower", []): lower_third(img, t, t0, kw.get("dur", 3.2))


_F.OVERLAY[:] = [draw_overlays2]
