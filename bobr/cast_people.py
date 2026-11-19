"""Бобр с Уолл-стрит: второстепенные персонажи-люди (эскизы кодом). Стиль как у бобра: плоский цвет, тёмный контур,
тень с правой стороны, крупная голова. Звери (лиса/енот/бурундук) отменены владельцем 19.11.2026 — для взрослой аудитории.
    Костя (27)            — герой-зритель: кредитка, подписки, «хочу всё сразу».
    Марина (35)           — семейный бюджет: ипотека, дети, деньги «утекают».
    Вика (25)             — продавец-консультант: «рассрочка 0%», «только сегодня», допы.
    Геннадий Петрович (48) — менеджер банка: кредиты, комиссии, страховка «в подарок», мелкий шрифт.
    дядя Слава (55)       — советчик со «схемами»: золото, «дай в долг», «я знаю человека».
Эмоции: neutral / happy / sly / angry / worried.
    python3 bobr/cast_people.py <папка>   → cast_people.jpg (все в рост + бобр), cast_people_emotions.jpg, <имя>_<эмоция>.png"""
import os, sys, math
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); FD = os.path.join(HERE, "..", "assets", "fonts")
S = 3; CW, CH = 500, 920
INK = (28, 22, 20); LW = 5; WHITE = (255, 255, 255)
EMOS = (("neutral", "спокойно"), ("happy", "радость"), ("sly", "хитрит"), ("angry", "злится"), ("worried", "переживает"))


def dk(c, k=.8): return tuple(int(v * k) for v in c[:3])


def chaikin(pts, n=2, closed=True):
    p = [tuple(map(float, q)) for q in pts]
    for _ in range(n):
        q = []; m = len(p)
        for i in range(m if closed else m - 1):
            a, b = p[i], p[(i + 1) % m]
            q += [(a[0] * .75 + b[0] * .25, a[1] * .75 + b[1] * .25), (a[0] * .25 + b[0] * .75, a[1] * .25 + b[1] * .75)]
        p = q if closed else [p[0]] + q + [p[-1]]
    return p


def font(sz, w=900, name="Nunito.ttf"):
    f = ImageFont.truetype(os.path.join(FD, name), int(sz))
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f


class P:
    def __init__(s): s.im = Image.new("RGBA", (CW * S, CH * S), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im)
    def K(s, pts): return [(x * S, y * S) for x, y in pts]

    def poly(s, pts, c, w=LW):
        q = s.K(pts); s.d.polygon(q, fill=c + (255,) if len(c) == 3 else c)
        if w: s.d.line(q + [q[0], q[1]], fill=INK, width=max(1, round(w * S)), joint="curve")

    def line(s, pts, c=INK, w=LW): s.d.line(s.K(pts), fill=c, width=max(1, round(w * S)), joint="curve")
    def outline(s, pts, w=LW): q = s.K(pts); s.d.line(q + [q[0], q[1]], fill=INK, width=max(1, round(w * S)), joint="curve")

    def ell(s, x, y, rx, ry, c, w=LW):
        if c is None: s.d.ellipse([(x - rx) * S, (y - ry) * S, (x + rx) * S, (y + ry) * S], outline=INK, width=round(w * S)); return
        if w: s.d.ellipse([(x - rx - w / 2) * S, (y - ry - w / 2) * S, (x + rx + w / 2) * S, (y + ry + w / 2) * S], fill=INK)
        k = w / 2; s.d.ellipse([(x - rx + k) * S, (y - ry + k) * S, (x + rx - k) * S, (y + ry - k) * S], fill=c)

    def arc(s, x, y, rx, ry, a0, a1, c=INK, w=LW): s.d.arc([(x - rx) * S, (y - ry) * S, (x + rx) * S, (y + ry) * S], a0, a1, fill=c, width=round(w * S))

    def chord(s, x, y, rx, ry, a0, a1, c, w=LW):
        s.d.chord([(x - rx) * S, (y - ry) * S, (x + rx) * S, (y + ry) * S], a0, a1, fill=c, outline=INK if w else None, width=round(w * S) if w else 0)

    def rrect(s, x0, y0, x1, y1, c, r=8, w=LW):
        if w: s.d.rounded_rectangle([(x0 - w / 2) * S, (y0 - w / 2) * S, (x1 + w / 2) * S, (y1 + w / 2) * S], (r + w / 2) * S, fill=INK)
        k = w / 2; s.d.rounded_rectangle([(x0 + k) * S, (y0 + k) * S, (x1 - k) * S, (y1 - k) * S], max(0, r - k) * S, fill=c)

    def cap(s, pts, r, c):
        """рукав/штанина: ломаная-капсула с контуром"""
        for rr, col in ((r + LW, INK), (r, c)):
            s.line(pts, col, 2 * rr)
            for x, y in pts: s.d.ellipse([(x - rr) * S, (y - rr) * S, (x + rr) * S, (y + rr) * S], fill=col)

    def shade(s, shape, pts, c):
        """тень внутри фигуры shape (как на бобре — одна сторона темнее)"""
        m = Image.new("L", s.im.size, 0); ImageDraw.Draw(m).polygon(s.K(shape), fill=255)
        lay = Image.new("RGBA", s.im.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).polygon(s.K(pts), fill=c + (255,))
        a = Image.composite(lay, Image.new("RGBA", s.im.size, (0, 0, 0, 0)), m); s.im.alpha_composite(a); s.d = ImageDraw.Draw(s.im)

    def text(s, x, y, t, sz, c=INK, w=900): s.d.text((x * S, y * S), t, font=font(sz * S, w), fill=c, anchor="mm")
    def done(s): return s.im.resize((CW, CH), Image.LANCZOS)


# ---------------- общий «скелет» ----------------
CX = 250; HY = 196; HRX, HRY = 98, 114
SH_R, SH_L = (352, 376), (148, 376)
ARMS = {  # плечо → локоть → кисть, по эмоции
    "neutral": ([SH_R, (384, 480), (390, 588)], [SH_L, (116, 480), (110, 588)]),
    "happy":   ([SH_R, (430, 330), (448, 226)], [SH_L, (70, 330), (52, 226)]),
    "sly":     ([SH_R, (400, 470), (318, 338)], [SH_L, (116, 480), (110, 588)]),
    "angry":   ([SH_R, (436, 470), (360, 566)], [SH_L, (64, 470), (140, 566)]),
    "worried": ([SH_R, (404, 452), (334, 258)], [SH_L, (96, 452), (166, 258)]),
}
TORSO = dict(m=[(150, 350), (350, 350), (374, 400), (368, 500), (360, 632), (140, 632), (132, 500), (126, 400)],
             w=[(160, 352), (340, 352), (362, 400), (346, 486), (360, 632), (140, 632), (154, 486), (138, 400)],
             belly=[(150, 350), (350, 350), (384, 420), (398, 524), (376, 632), (124, 632), (102, 524), (116, 420)])


def head_shape(jaw=.84, cx=CX, cy=HY, rx=HRX, ry=HRY):
    pts = []
    for k in range(64):
        a = 2 * math.pi * k / 64; sn = math.sin(a)
        sx = 1 - (1 - jaw) * max(0, sn) ** 1.5
        pts.append((cx + rx * sx * math.cos(a), cy + ry * sn))
    return pts


def legs(p, pants, shoes, skin=None, short=False):
    for sx in (-1, 1):
        p.cap([(CX + sx * 46, 622), (CX + sx * 50, 836)], 31, pants)
        p.ell(CX + sx * 58, 860, 52, 24, shoes); p.ell(CX + sx * 50, 852, 22, 7, dk(shoes, 1.25) if max(shoes) < 200 else (210, 210, 206), 0)


def torso(p, kind, col, shade_col=None):
    t = chaikin(TORSO[kind], 2); p.poly(t, col)
    p.shade(t, [(300, 300), (420, 300), (420, 700), (330, 700)], shade_col or dk(col, .84)); p.outline(t)
    return t


def neck(p, skin):
    p.rrect(226, 286, 274, 362, skin, 10); p.shade(chaikin([(226, 286), (274, 286), (274, 362), (226, 362)], 0), [(226, 286), (274, 286), (274, 316), (226, 330)], dk(skin, .82))


def head(p, skin, jaw=.84, ears=True):
    if ears:
        for sx in (-1, 1): p.ell(CX + sx * 96, HY + 12, 17, 26, skin); p.ell(CX + sx * 96, HY + 12, 7, 13, dk(skin, .85), 0)
    h = head_shape(jaw); p.poly(h, skin)
    p.shade(h, [(CX + 40, 60), (CX + 140, 60), (CX + 140, 340), (CX + 30, 340), (CX + 70, 200)], dk(skin, .9)); p.outline(h)
    return h


def nose(p, skin, y=232, k=1.):
    p.ell(CX, y, 13 * k, 11 * k, dk(skin, .88), 4); p.ell(CX - 4 * k, y - 4 * k, 4 * k, 3 * k, dk(skin, 1.08) if max(skin) < 240 else WHITE, 0)


def face(p, emo, skin, ey=196, sp=38, r=15, my=272, lips=None):
    look = {"sly": (5, 1), "worried": (-1, -3)}.get(emo, (1, 1))
    for k, x in enumerate((CX - sp, CX + sp)):
        side = -1 if k == 0 else 1
        if emo == "happy":
            p.arc(x, ey + 6, r, r * .85, 200, 340, w=5.5)
        else:
            p.ell(x, ey, r, r * 1.15, WHITE, 4)
            p.ell(x + look[0], ey + look[1] + 2, r * .55, r * .62, (70, 46, 34), 0)
            p.ell(x + look[0], ey + look[1] + 2, r * .3, r * .34, INK, 0); p.ell(x + look[0] - 4, ey + look[1] - 3, r * .17, r * .17, WHITE, 0)
            if emo in ("sly", "angry"): p.chord(x, ey - 1, r + 3, r * 1.2, 180, 360, skin, 4)
        bx = x; by = ey - r - 14
        if emo == "angry": p.line([(bx - side * r, by + 8), (bx + side * (r - 2), by - 10)], INK, 7)      # к переносице вниз
        elif emo == "worried": p.line([(bx - side * r, by - 10), (bx + side * (r - 2), by + 6)], INK, 7)  # к переносице вверх
        elif emo == "sly": p.line([(bx - r, by - (6 if k else 0)), (bx + r, by - (2 if k else 6))], INK, 6)
        else: p.arc(bx, by + 6, r + 2, 9, 200, 340, w=6)
    mouth = lips or (150, 40, 50)
    if emo == "happy":
        p.chord(CX, my - 10, 30, 26, 0, 180, mouth, 4); p.chord(CX, my - 10, 30, 26, 0, 180, mouth, 0)
        p.rrect(CX - 18, my - 10, CX + 18, my - 2, WHITE, 3, 0); p.chord(CX + 4, my + 6, 14, 9, 180, 360, (236, 120, 128), 0)
        p.chord(CX, my - 10, 30, 26, 0, 180, None, 4)
    elif emo == "sly": p.arc(CX + 10, my - 14, 26, 16, 15, 120, w=5.5)
    elif emo == "angry": p.rrect(CX - 20, my - 4, CX + 20, my + 10, WHITE, 4, 4); p.line([(CX - 18, my + 3), (CX + 18, my + 3)], INK, 2)
    elif emo == "worried": p.line([(CX - 20, my + 2), (CX - 8, my - 4), (CX + 4, my + 2), (CX + 18, my - 4)], INK, 5)
    else:
        if lips: p.chord(CX, my - 12, 24, 14, 10, 170, lips, 4)
        else: p.arc(CX, my - 12, 24, 14, 20, 160, w=5.5)


def arms(p, emo, sleeve, skin, r=28):
    ar, al = ARMS[emo]
    p.cap(al, r, sleeve); p.cap(ar, r, sleeve)
    for pts in (ar, al):
        x, y = pts[-1]; p.ell(x, y, r * .86, r * .8, skin)
    return ar[-1], al[-1]


def sweat(p, x=346, y=118): p.poly(chaikin([(x, y - 18), (x + 10, y + 4), (x, y + 12), (x - 10, y + 4)], 1), (130, 196, 255), 3)


# ---------------- персонажи ----------------

def kostya(emo):
    """Костя, 27 — герой-зритель. Зелёное худи, наушники на шее, телефон, лохматый."""
    p = P(); SK = (240, 198, 162); HO = (58, 120, 76); JE = (66, 104, 156); HA = (96, 64, 40)
    legs(p, JE, (240, 240, 236))
    for sx in (-1, 1): p.line([(CX + sx * 36, 862), (CX + sx * 80, 862)], (214, 44, 40), 4)
    t = torso(p, "m", HO)
    p.ell(CX, 352, 92, 32, dk(HO, .8)); neck(p, SK)
    p.rrect(186, 520, 314, 594, dk(HO, .92), 18, 4)
    for sx in (-1, 1): p.line([(CX + sx * 14, 372), (CX + sx * 16, 452)], (238, 238, 232), 4); p.ell(CX + sx * 16, 456, 5, 6, (238, 238, 232), 3)
    p.arc(CX, 350, 74, 34, 200, 340, (52, 52, 58), 10)
    for sx in (-1, 1): p.ell(CX + sx * 72, 362, 20, 26, (52, 52, 58)); p.ell(CX + sx * 72, 362, 9, 13, (90, 90, 98), 0)
    head(p, SK)
    hair = chaikin([(CX - 100, 186), (CX - 104, 120), (CX - 80, 82), (CX - 60, 96), (CX - 44, 62), (CX - 16, 84), (CX + 6, 52), (CX + 28, 82),
                    (CX + 56, 60), (CX + 70, 92), (CX + 98, 86), (CX + 104, 130), (CX + 100, 186), (CX + 84, 132), (CX + 40, 118),
                    (CX + 10, 132), (CX - 30, 116), (CX - 70, 134), (CX - 86, 160)], 1)
    p.poly(hair, HA); p.shade(hair, [(CX + 30, 40), (CX + 140, 40), (CX + 140, 200), (CX + 50, 200)], dk(HA, .78)); p.outline(hair)
    nose(p, SK); face(p, emo, SK)
    for dx, dy in ((-40, 292), (-20, 300), (0, 302), (20, 300), (40, 292), (-30, 284), (30, 284)): p.ell(CX + dx, dy, 1.6, 1.6, dk(SK, .7), 0)
    hr, hl = arms(p, emo, HO, SK)
    if emo != "worried":
        p.rrect(hr[0] - 20, hr[1] - 52, hr[0] + 20, hr[1] + 8, (36, 38, 48), 7, 4); p.rrect(hr[0] - 14, hr[1] - 45, hr[0] + 14, hr[1], (130, 200, 250), 3, 0)
        p.ell(hr[0], hr[1] + 6, 24, 21, SK)
    if emo == "worried": sweat(p)
    return p.done()


def marina(emo):
    """Марина, 35 — семейный бюджет. Горчичный кардиган, пучок, длинный чек в руке, крафтовый пакет."""
    p = P(); SK = (236, 190, 152); TOP = (250, 246, 238); CA = (214, 160, 58); TR = (72, 72, 88); HA = (74, 46, 34)
    p.ell(CX + 6, 78, 46, 40, HA); p.arc(CX + 6, 78, 30, 24, 200, 330, dk(HA, .7), 4)
    legs(p, TR, (128, 58, 44))
    t = torso(p, "w", TOP, (226, 220, 210))
    for sx in (-1, 1):
        panel = chaikin([(CX + sx * 16, 356), (CX + sx * 92, 352), (CX + sx * 114, 400), (CX + sx * 100, 486), (CX + sx * 112, 632), (CX + sx * 30, 632), (CX + sx * 26, 470)], 1)
        p.poly(panel, CA if sx < 0 else dk(CA, .86))
    neck(p, SK); p.arc(CX, 352, 34, 26, 30, 150, (226, 182, 70), 3)
    head(p, SK, .82)
    for sx in (-1, 1): p.ell(CX + sx * 98, HY + 44, 6, 6, (232, 186, 66), 3)
    hair = chaikin([(CX - 104, 220), (CX - 106, 140), (CX - 80, 96), (CX - 30, 80), (CX + 30, 80), (CX + 82, 96), (CX + 106, 140), (CX + 104, 220),
                    (CX + 90, 160), (CX + 60, 122), (CX + 10, 112), (CX - 40, 140), (CX - 80, 150), (CX - 92, 180)], 1)
    p.poly(hair, HA); p.shade(hair, [(CX + 30, 40), (CX + 140, 40), (CX + 140, 240), (CX + 40, 240)], dk(HA, .75)); p.outline(hair)
    p.line([(CX - 10, 92), (CX - 44, 130)], dk(HA, .7), 3)
    nose(p, SK, 234, .9); face(p, emo, SK, lips=(186, 84, 84) if emo == "neutral" else None)
    for sx in (-1, 1): p.ell(CX + sx * 62, 250, 14, 8, (240, 160, 150), 0)
    hr, hl = arms(p, emo, CA, SK)
    if emo in ("neutral", "angry", "sly"):
        x, y = hl
        p.line([(x - 22, y - 6), (x - 14, y + 22)], INK, 4); p.line([(x + 22, y - 6), (x + 14, y + 22)], INK, 4)
        p.rrect(x - 40, y + 20, x + 40, y + 120, (204, 166, 114), 4, 4); p.line([(x - 26, y + 40), (x + 26, y + 40)], (176, 138, 90), 3)
        p.ell(x, y, 24, 22, SK)
    x, y = hr
    if emo != "sly":
        rc = [(x - 16, y + 4), (x + 16, y + 4), (x + 18, y + 150), (x + 10, y + 158), (x + 2, y + 150), (x - 6, y + 158), (x - 14, y + 150)]
        p.poly(rc, WHITE, 3.5)
        for k in range(7): p.line([(x - 10, y + 22 + k * 17), (x + (8 if k % 2 else 12), y + 22 + k * 17)], (170, 170, 176), 2.5)
        p.ell(x, y, 24, 22, SK)
    if emo == "worried": sweat(p)
    return p.done()


def vika(emo):
    """Вика, 25 — продавец-консультант. Красное фирменное поло, бейдж «ВИКА», планшет «0%», хвост, яркая помада."""
    p = P(); SK = (246, 208, 178); PO = (214, 44, 40); TR = (40, 38, 46); HA = (218, 170, 96)
    tail = chaikin([(CX + 60, 112), (CX + 120, 120), (CX + 150, 200), (CX + 140, 300), (CX + 112, 340), (CX + 118, 270), (CX + 104, 190), (CX + 70, 150)], 2)
    p.poly(tail, HA); p.shade(tail, [(CX + 110, 100), (CX + 200, 100), (CX + 200, 360), (CX + 120, 360)], dk(HA, .8)); p.outline(tail)
    legs(p, TR, (30, 26, 30))
    t = torso(p, "w", PO)
    neck(p, SK)
    for sx in (-1, 1): p.poly([(CX + sx * 4, 350), (CX + sx * 54, 344), (CX + sx * 40, 380)], dk(PO, .78), 4)
    p.line([(CX, 356), (CX, 410)], dk(PO, .7), 4); p.ell(CX, 384, 3.5, 3.5, WHITE, 2); p.ell(CX, 402, 3.5, 3.5, WHITE, 2)
    p.rrect(272, 420, 346, 452, WHITE, 5, 4); p.text(309, 437, "ВИКА", 15, (214, 44, 40))
    head(p, SK, .8)
    hair = chaikin([(CX - 102, 200), (CX - 104, 130), (CX - 70, 86), (CX, 72), (CX + 70, 86), (CX + 104, 130), (CX + 102, 200), (CX + 92, 150),
                    (CX + 50, 112), (CX - 20, 104), (CX - 70, 132), (CX - 84, 170)], 1)
    p.poly(hair, HA); p.shade(hair, [(CX + 30, 40), (CX + 140, 40), (CX + 140, 220), (CX + 50, 220)], dk(HA, .8)); p.outline(hair)
    p.ell(CX + 74, 104, 14, 12, (214, 44, 40), 3)
    nose(p, SK, 234, .85); face(p, emo, SK, lips=(204, 30, 46))
    for sx in (-1, 1): p.ell(CX + sx * 62, 250, 14, 8, (246, 156, 150), 0)
    hr, hl = arms(p, emo, PO, SK, 26)
    if emo != "worried":
        x, y = hl if emo in ("happy", "sly") else hr
        p.rrect(x - 44, y - 108, x + 44, y + 6, (36, 38, 48), 8, 4); p.rrect(x - 36, y - 100, x + 36, y - 4, (236, 250, 240), 3, 0)
        p.text(x, y - 56, "0%", 34, (40, 150, 70)); p.ell(x, y + 4, 22, 20, SK)
    if emo == "worried": sweat(p)
    return p.done()


def gennady(emo):
    """Геннадий Петрович, 48 — менеджер банка. Синий костюм, галстук, очки, залысина, ручка и договор с мелким шрифтом."""
    p = P(); SK = (232, 182, 148); SU = (40, 58, 98); HA = (150, 146, 140)
    legs(p, dk(SU, .9), (24, 24, 28))
    t = torso(p, "m", SU)
    p.poly([(CX - 46, 352), (CX + 46, 352), (CX, 470)], WHITE, 4)
    neck(p, SK)
    p.poly([(CX - 12, 360), (CX + 12, 360), (CX + 8, 378), (CX - 8, 378)], (150, 30, 34), 3.5)
    p.poly([(CX - 8, 378), (CX + 8, 378), (CX + 16, 470), (CX, 492), (CX - 16, 470)], (150, 30, 34), 3.5)
    for sx in (-1, 1): p.poly([(CX + sx * 46, 352), (CX + sx * 90, 356), (CX + sx * 60, 420), (CX + sx * 6, 500)], dk(SU, .8), 4)
    p.poly([(316, 420), (346, 420), (340, 432), (322, 432)], WHITE, 3)
    for y in (520, 570): p.ell(CX, y, 5, 5, (20, 26, 40), 2)
    head(p, SK, .86)
    for sx in (-1, 1):
        side = chaikin([(CX + sx * 100, 210), (CX + sx * 104, 150), (CX + sx * 88, 120), (CX + sx * 70, 132), (CX + sx * 84, 170)], 1)
        p.poly(side, HA, 4)
    for k in range(3): p.arc(CX + 4, 96 + k * 10, 50 - k * 6, 14, 200, 330, dk(HA, .9), 3)
    nose(p, SK, 234, 1.05); face(p, emo, SK)
    for x in (CX - 38, CX + 38): p.d.rounded_rectangle([(x - 28) * S, (196 - 22) * S, (x + 28) * S, (196 + 22) * S], 9 * S, outline=INK + (255,), width=4 * S)
    p.line([(CX - 10, 192), (CX + 10, 192)], INK, 4)
    hr, hl = arms(p, emo, SU, SK)
    if emo != "worried":
        x, y = hl if emo != "happy" else hr
        p.rrect(x - 56, y - 96, x + 14, y + 6, WHITE, 3, 3.5)
        for k in range(6): p.line([(x - 48, y - 82 + k * 12), (x + 4, y - 82 + k * 12)], (150, 150, 160), 2)
        for k in range(3): p.line([(x - 48, y - 14 + k * 5), (x + 4, y - 14 + k * 5)], (190, 190, 200), 1.2)
        p.text(x - 52, y - 18, "*", 16); p.ell(x, y + 4, 24, 22, SK)
    if emo in ("neutral", "sly", "angry"):
        x, y = hr if emo != "happy" else hl
        p.line([(x - 4, y + 10), (x + 26, y - 44)], INK, 10); p.line([(x - 4, y + 10), (x + 26, y - 44)], (230, 190, 70), 6); p.ell(x, y, 24, 22, SK)
    if emo == "worried": sweat(p)
    return p.done()


def slava(emo):
    """дядя Слава, 55 — советчик со «схемами». Кепка, усы, жилетка с карманами, живот, газета и «слиток золота»."""
    p = P(); SK = (226, 170, 134); SH = (112, 142, 182); VE = (142, 130, 86); TR = (84, 78, 64); CAP = (96, 72, 50)
    legs(p, TR, (100, 66, 42))
    t = torso(p, "belly", SH)
    for sx in (-1, 1):
        panel = chaikin([(CX + sx * 30, 356), (CX + sx * 92, 350), (CX + sx * 128, 420), (CX + sx * 144, 524), (CX + sx * 124, 632), (CX + sx * 40, 632), (CX + sx * 52, 480)], 1)
        p.poly(panel, VE if sx < 0 else dk(VE, .86))
        for py in (440, 540): p.rrect(CX + sx * 92 - 26, py, CX + sx * 92 + 26, py + 46, dk(VE, .82 if sx < 0 else .72), 4, 3.5); p.line([(CX + sx * 92 - 26, py + 14), (CX + sx * 92 + 26, py + 14)], INK, 3)
    neck(p, SK)
    head(p, SK, .9)
    cap = chaikin([(CX - 108, 150), (CX - 96, 92), (CX - 40, 64), (CX + 40, 62), (CX + 100, 88), (CX + 112, 140), (CX + 60, 128), (CX - 40, 128)], 1)
    p.poly(cap, CAP); p.shade(cap, [(CX + 30, 30), (CX + 160, 30), (CX + 160, 160), (CX + 40, 160)], dk(CAP, .8)); p.outline(cap)
    p.poly(chaikin([(CX - 100, 136), (CX + 40, 126), (CX + 120, 140), (CX + 130, 156), (CX + 30, 150), (CX - 96, 154)], 1), dk(CAP, .85), 4)
    p.ell(CX, 74, 8, 5, dk(CAP, .7), 3)
    for sx in (-1, 1): p.poly([(CX + sx * 96, 170), (CX + sx * 104, 214), (CX + sx * 92, 220)], (176, 170, 160), 3)
    nose(p, SK, 236, 1.2); face(p, emo, SK, my=284)
    must = chaikin([(CX - 52, 262), (CX - 30, 248), (CX, 254), (CX + 30, 248), (CX + 52, 262), (CX + 30, 268), (CX, 262), (CX - 30, 268)], 1)
    p.poly(must, (150, 132, 116), 4)
    for sx in (-1, 1): p.ell(CX + sx * 64, 246, 16, 10, (236, 140, 120), 0)
    hr, hl = arms(p, emo, SH, SK)
    if emo in ("neutral", "angry", "sly"):
        x, y = hl
        p.rrect(x - 16, y - 70, x + 16, y + 40, (226, 224, 214), 6, 3.5)
        for k in range(5): p.line([(x - 10, y - 56 + k * 18), (x + 10, y - 56 + k * 18)], (150, 150, 150), 2)
        p.ell(x, y, 24, 22, SK)
    if emo in ("neutral", "happy", "sly"):
        x, y = hr
        p.poly([(x - 30, y - 12), (x + 30, y - 12), (x + 22, y - 44), (x - 22, y - 44)], (236, 188, 66), 4)
        p.line([(x - 14, y - 36), (x + 10, y - 36)], (255, 230, 150), 4); p.ell(x, y, 24, 22, SK)
    if emo == "worried": sweat(p)
    return p.done()


CAST = (("Костя", "герой-зритель, 27", kostya), ("Марина", "семейный бюджет, 35", marina), ("Вика", "продавец «0%», 25", vika),
        ("Геннадий Петрович", "банк, 48", gennady), ("дядя Слава", "советчик, 55", slava))


def sheets(outd):
    os.makedirs(outd, exist_ok=True)
    import importlib.util
    spec = importlib.util.spec_from_file_location("bobr_draw", os.path.join(HERE, "bobr_draw.py")); bd = importlib.util.module_from_spec(spec); spec.loader.exec_module(bd)
    bg = (250, 244, 228); lab = (120, 96, 72)
    # 1) все в полный рост + бобр для масштаба
    sh = Image.new("RGB", (1920, 1080), bg); d = ImageDraw.Draw(sh)
    k = 0.8; fig = bd.draw(scale=660 / 1240); sh.paste(fig, (215 - fig.width // 2, 900 - fig.height), fig)
    d.text((215, 930), "Бобр", font=font(34), fill=INK, anchor="mm"); d.text((215, 972), "ведущий", font=font(24, 700), fill=lab, anchor="mm")
    for i, (nm, role, fn) in enumerate(CAST):
        im = fn("neutral"); im.save(os.path.join(outd, f"{fn.__name__}_neutral.png"))
        t = im.resize((int(CW * k), int(CH * k)), Image.LANCZOS); x = 540 + i * 300
        sh.paste(t, (x - t.width // 2, 900 - t.height), t)
        d.text((x, 930), nm, font=font(34 if len(nm) < 12 else 27), fill=INK, anchor="mm"); d.text((x, 972), role, font=font(24, 700), fill=lab, anchor="mm")
    sh.save(os.path.join(outd, "cast_people.jpg"), quality=92)
    # 2) эмоции — по пояс
    rowh = 330; em = Image.new("RGB", (1920, 70 + rowh * len(CAST)), bg); d = ImageDraw.Draw(em)
    for c, (e, l) in enumerate(EMOS): d.text((430 + c * 300, 36), l, font=font(28, 800), fill=lab, anchor="mm")
    for r, (nm, role, fn) in enumerate(CAST):
        y = 70 + r * rowh
        d.text((30, y + rowh // 2 - 18), nm, font=font(32), fill=INK, anchor="lm"); d.text((30, y + rowh // 2 + 20), role.split(",")[0], font=font(22, 700), fill=lab, anchor="lm")
        for c, (e, l) in enumerate(EMOS):
            im = fn(e); im.save(os.path.join(outd, f"{fn.__name__}_{e}.png"))
            cr = im.crop((0, 20, CW, 660)); t = cr.resize((int(cr.width * .5), int(cr.height * .5)), Image.LANCZOS)
            em.paste(t, (430 + c * 300 - t.width // 2, y + 6), t)
    em.save(os.path.join(outd, "cast_people_emotions.jpg"), quality=92)


if __name__ == "__main__":
    sheets(sys.argv[1] if len(sys.argv) > 1 else "/home/claude/bobr/out")
    print("ok")
