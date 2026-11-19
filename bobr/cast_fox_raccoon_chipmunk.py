"""Бобр: второстепенные персонажи v2 — Лиса Алиса, Енот Ростислав, Бурундук Шустрик (оригинальные).
Мягкие формы, капсулы-лапы, пушистые щёки, тень на одной стороне; эмоции: neutral / happy / sly / angry / worried."""
import os, math
from PIL import Image, ImageDraw, ImageFont

FD = "/home/claude/hachdelaet/assets/fonts"; OUT = "/home/claude/bobr/out"
S = 3; CW, CH = 520, 760
INK = (40, 28, 22); LW = 6


def nunito(sz, w=900):
    f = ImageFont.truetype(os.path.join(FD, "Nunito.ttf"), sz)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f


def dk(c, k=.8): return tuple(int(v * k) for v in c[:3])


class P:
    def __init__(s): s.im = Image.new("RGBA", (CW * S, CH * S), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im)
    def K(s, pts): return [(x * S, y * S) for x, y in pts]
    def ell(s, x, y, rx, ry, c, w=LW, ol=INK): s.d.ellipse([(x - rx) * S, (y - ry) * S, (x + rx) * S, (y + ry) * S], fill=c, outline=ol if w else None, width=w * S)
    def poly(s, pts, c, w=LW, ol=INK): s.d.polygon(s.K(pts), fill=c, outline=ol if w else None, width=w * S)
    def line(s, pts, c=INK, w=LW): s.d.line(s.K(pts), fill=c, width=int(w * S), joint="curve")
    def arc(s, x, y, rx, ry, a0, a1, c=INK, w=LW): s.d.arc([(x - rx) * S, (y - ry) * S, (x + rx) * S, (y + ry) * S], a0, a1, fill=c, width=int(w * S))
    def chord(s, x, y, rx, ry, a0, a1, c, w=LW): s.d.chord([(x - rx) * S, (y - ry) * S, (x + rx) * S, (y + ry) * S], a0, a1, fill=c, outline=INK, width=w * S)
    def cap(s, a, b, r, c):
        """капсула-лапа с контуром."""
        for rr, col in ((r + LW, INK), (r, c)):
            s.line([a, b], col, 2 * rr); s.ell(a[0], a[1], rr, rr, col, 0); s.ell(b[0], b[1], rr, rr, col, 0)
    def blob(s, cx, cy, rx, ry, c, tufts=0, w=LW):
        """эллипс с «пушистыми» зубцами по бокам (щёки/шерсть)."""
        pts = []
        for k in range(120):
            a = 2 * math.pi * k / 120; r = 1.0
            if tufts and abs(math.cos(a)) > .55 and math.sin(a) > -.2: r += .07 * (1 if (k // 3) % 2 else -.2)
            pts.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)))
        s.poly(pts, c, w)
    def text(s, x, y, t, sz, c=INK, w=900): s.d.text((x * S, y * S), t, font=nunito(int(sz * S), w), fill=c, anchor="mm")
    def done(s): return s.im.resize((CW, CH), Image.LANCZOS)


def face(p, cx, ey, sp, mx, my, emo, fur, r=21):
    """глаза, брови, рот по эмоции."""
    look = {"sly": (6, 2), "worried": (-2, -3)}.get(emo, (2, 2))
    for k, x in enumerate((cx - sp, cx + sp)):
        if emo == "happy":
            p.arc(x, ey + 6, r, r * .9, 200, 340, w=7)
        else:
            p.ell(x, ey, r, r * 1.18, (255, 255, 255), 5)
            p.ell(x + look[0], ey + look[1] + 2, r * .52, r * .6, INK, 0); p.ell(x + look[0] - 5, ey + look[1] - 4, r * .17, r * .17, (255, 255, 255), 0)
            if emo in ("sly", "angry"): p.chord(x, ey - 2, r + 3, r * 1.25, 180, 360, fur, 5)
        side = -1 if k == 0 else 1
        if emo == "angry": p.line([(x - side * r, ey - r - 22), (x + side * (r - 4), ey - r - 6)], INK, 8)
        elif emo == "worried": p.line([(x - side * r, ey - r - 8), (x + side * (r - 4), ey - r - 24)], INK, 8)
        elif emo == "sly": p.line([(x - r, ey - r - 14 - (8 if k else 0)), (x + r, ey - r - 18 + (4 if k else 0))], INK, 7)
        else: p.arc(x, ey - r - 4, r, 12, 200, 340, w=7)
    if emo == "happy": p.chord(mx, my - 6, 40, 34, 0, 180, (150, 40, 50)); p.chord(mx, my - 6, 40, 34, 0, 60, (240, 120, 130), 0)
    elif emo == "sly": p.arc(mx + 14, my - 14, 34, 22, 10, 120, w=7)
    elif emo == "angry": p.arc(mx, my + 16, 30, 20, 200, 340, w=7)
    elif emo == "worried": p.line([(mx - 26, my + 4), (mx - 10, my - 4), (mx + 6, my + 4), (mx + 22, my - 4)], INK, 6)
    else: p.arc(mx, my - 12, 30, 20, 20, 160, w=7)


def body_base(p, jacket, shirt, pants, shoes, fur, emo, hand_r=None, hand_l=None, lapels=True):
    for dx in (-44, 44):                                                                                        # ноги
        p.cap((260 + dx, 600), (260 + dx * 1.05, 670), 28, pants); p.ell(260 + dx * 1.15 + 8, 690, 46, 24, shoes)
    p.blob(260, 490, 136, 130, jacket)                                                                           # туловище-груша
    if lapels:
        p.poly([(232, 372), (288, 372), (300, 540), (260, 580), (220, 540)], shirt)
        p.poly([(212, 384), (250, 394), (232, 520)], dk(jacket, .85)); p.poly([(308, 384), (270, 394), (288, 520)], dk(jacket, .85))  # лацканы
    else:
        p.d.rounded_rectangle([200 * S, 500 * S, 320 * S, 560 * S], 18 * S, outline=dk(jacket, .7), width=4 * S)   # карман худи
        for x in (246, 274): p.line([(x, 386), (x, 440)], (236, 236, 240), 4)
    ar = {"happy": ((372, 420), (420, 330)), "angry": ((372, 420), (430, 480)), "worried": ((372, 420), (330, 360))}.get(emo, ((372, 420), (400, 540)))
    al = {"happy": ((148, 420), (100, 330)), "worried": ((148, 420), (190, 360))}.get(emo, ((148, 420), (120, 540)))
    p.cap(*ar, 26, jacket); p.ell(ar[1][0], ar[1][1], 26, 24, fur)
    p.cap(*al, 26, jacket); p.ell(al[1][0], al[1][1], 26, 24, fur)
    return ar[1], al[1]


def fox(emo):
    p = P(); O, CR, PK = (236, 120, 44), (255, 240, 222), (238, 80, 140)
    p.poly([(330, 600), (470, 420), (520, 520), (470, 640)], O); p.poly([(470, 420), (520, 520), (500, 470)], CR, 0)   # хвост
    hr, hl = body_base(p, PK, (255, 255, 255), (60, 52, 74), (40, 30, 34), O, emo)
    p.d.rounded_rectangle([(hr[0] - 24) * S, (hr[1] - 60) * S, (hr[0] + 24) * S, (hr[1] + 10) * S], 8 * S, fill=(40, 44, 60), outline=INK, width=4 * S)
    p.d.rounded_rectangle([(hr[0] - 18) * S, (hr[1] - 52) * S, (hr[0] + 18) * S, (hr[1]) * S], 4 * S, fill=(120, 200, 255))
    p.ell(hr[0], hr[1] + 6, 24, 22, O)
    p.d.rounded_rectangle([280 * S, 440 * S, 340 * S, 474 * S], 8 * S, fill=(255, 226, 60), outline=INK, width=4 * S); p.text(310, 457, "SALE", 17)
    for sgn in (-1, 1):                                                                                          # уши
        p.poly([(260 + sgn * 70, 150), (260 + sgn * 110, 30), (260 + sgn * 130, 170)], O); p.poly([(260 + sgn * 88, 140), (260 + sgn * 110, 70), (260 + sgn * 118, 150)], (70, 40, 40), 0)
    p.blob(260, 262, 140, 118, O, tufts=1)
    p.poly([(150, 260), (215, 300), (260, 360), (305, 300), (370, 260), (330, 340), (260, 380), (190, 340)], CR)     # мордочка
    p.ell(260, 330, 16, 12, INK, 0)
    face(p, 260, 232, 52, 260, 362, emo, O)
    return p.done()


def raccoon(emo):
    p = P(); G, D, WH, SU = (150, 150, 160), (64, 62, 72), (236, 236, 240), (70, 80, 108)
    p.poly([(340, 600), (480, 470), (510, 560), (460, 650)], G)
    for k in range(3): p.line([(400 + k * 28, 600 - k * 40), (440 + k * 24, 620 - k * 42)], D, 14)
    hr, hl = body_base(p, SU, (255, 255, 255), (60, 60, 70), (24, 24, 28), G, emo)
    p.poly([(250, 384), (270, 384), (276, 490), (260, 510), (244, 490)], (196, 44, 44))                          # галстук
    p.d.rectangle([(hl[0] - 50) * S, (hl[1] - 80) * S, (hl[0] + 10) * S, (hl[1] + 10) * S], fill=(255, 255, 255), outline=INK, width=4 * S)
    for k in range(5): p.line([(hl[0] - 42, hl[1] - 66 + k * 14), (hl[0] + 2, hl[1] - 66 + k * 14)], (180, 180, 190), 2)
    p.ell(hl[0], hl[1], 26, 24, G)
    for sgn in (-1, 1): p.ell(260 + sgn * 98, 150, 44, 46, G); p.ell(260 + sgn * 98, 154, 24, 26, D, 0)
    p.blob(260, 250, 142, 116, G, tufts=1)
    p.poly([(140, 228), (200, 205), (260, 226), (320, 205), (380, 228), (360, 285), (300, 270), (260, 290), (220, 270), (160, 285)], D)  # маска
    p.ell(260, 320, 72, 46, WH); p.ell(260, 300, 16, 12, INK, 0)
    face(p, 260, 244, 54, 260, 338, emo, D, 19)
    for x in (206, 314): p.d.ellipse([(x - 34) * S, (244 - 32) * S, (x + 34) * S, (244 + 32) * S], outline=(30, 30, 30), width=5 * S)
    p.line([(240, 244), (280, 244)], INK, 5)
    return p.done()


def chipmunk(emo):
    p = P(); B, CR, HO, ST = (204, 124, 62), (252, 230, 196), (128, 136, 152), (96, 56, 32)
    p.poly([(320, 610), (420, 480), (470, 540), (420, 640)], B); p.line([(360, 590), (430, 510)], ST, 10)
    hr, hl = body_base(p, HO, (150, 158, 174), (70, 82, 120), (236, 236, 240), B, emo, lapels=False)
    for x in (200, 320): p.line([(x, 390), (x + (8 if x > 260 else -8), 540)], (40, 42, 52), 16)               # лямки
    p.blob(260, 150, 120, 50, dk(HO, .9))                                                                       # капюшон сзади
    for sgn in (-1, 1): p.ell(260 + sgn * 92, 150, 34, 38, B); p.ell(260 + sgn * 92, 154, 18, 20, CR, 0)
    p.blob(260, 260, 136, 122, B, tufts=1)
    for dx in (-28, 0, 28): p.line([(260 + dx, 150), (260 + dx * 1.15, 220)], ST, 12)
    p.ell(205, 320, 52, 42, CR, 0); p.ell(315, 320, 52, 42, CR, 0); p.ell(260, 330, 62, 46, CR, 0)              # пухлые щёки
    p.ell(260, 300, 15, 11, INK, 0)
    face(p, 260, 252, 50, 260, 342, emo, B)
    if emo in ("worried", "neutral"): p.poly([(370, 200), (378, 222), (386, 200), (378, 186)], (120, 190, 255), 3)  # капля пота
    return p.done()


if __name__ == "__main__":
    cast = (("Лиса Алиса", "маркетолог", fox), ("Енот Ростислав", "банкир", raccoon), ("Бурундук Шустрик", "новичок", chipmunk))
    emos = (("neutral", "спокойно"), ("happy", "радость"), ("sly", "хитрит"), ("angry", "злится"), ("worried", "переживает"))
    sheet = Image.new("RGB", (1920, 1080), (250, 244, 228)); d = ImageDraw.Draw(sheet)
    for r, (nm, role, fn) in enumerate(cast):
        y = 20 + r * 352
        d.text((20, y + 170), nm, font=nunito(30), fill=INK, anchor="lm"); d.text((20, y + 208), role, font=nunito(24, 700), fill=(120, 96, 72), anchor="lm")
        for c, (e, lab) in enumerate(emos):
            im = fn(e); im.save(f"{OUT}/{fn.__name__}_{e}.png")
            t = im.resize((214, 313), Image.LANCZOS); x = 300 + c * 324
            sheet.paste(t, (x, y), t)
            if r == 0: d.text((x + 107, 1068), "", font=nunito(10))
            d.text((x + 107, y + 326), lab, font=nunito(22, 700), fill=(120, 96, 72), anchor="mm")
    sheet.save(f"{OUT}/bobr_cast_v2.jpg", quality=92); print("ok")


def beaver_code(emo):
    """бобр владельца, нарисованный кодом «как можно ближе» к его картинке."""
    import numpy as np
    p = P(); BR, TN, RD, BK = (150, 92, 54), (208, 156, 112), (214, 42, 34), (34, 26, 24)
    p.poly([(330, 560), (430, 470), (500, 540), (470, 660), (380, 660)], dk(BR, .8))                               # хвост-лопата
    for k in range(4): p.line([(400 + k * 22, 500 + k * 6), (380 + k * 26, 650)], dk(BR, .6), 3)
    for k in range(4): p.line([(390, 530 + k * 30), (490, 520 + k * 30)], dk(BR, .6), 3)
    hr, hl = body_base(p, RD, (255, 255, 255), (60, 100, 170), (110, 66, 40), BR, emo, lapels=False)
    p.poly([(214, 372), (306, 372), (318, 600), (202, 600)], (255, 255, 255))                                    # белая футболка под расстёгнутой рубашкой
    p.poly([(200, 376), (232, 372), (214, 440)], dk(RD, .9)); p.poly([(320, 376), (288, 372), (306, 440)], dk(RD, .9))   # воротник рубашки
    # клетка на рубашке: чёрные полосы только по красным пикселям
    a = np.array(p.im); red = (a[..., 0] > 180) & (a[..., 1] < 70) & (a[..., 2] < 60)
    pl = Image.new("RGBA", p.im.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(pl); step = 52 * S
    for k in range(-20, 40):
        dd.rectangle([k * step, 0, k * step + step // 2, p.im.height], fill=(20, 14, 14, 170))
        dd.rectangle([0, k * step, p.im.width, k * step + step // 2], fill=(20, 14, 14, 170))
    m = Image.fromarray((red * 255).astype("uint8")); pl.putalpha(Image.fromarray(np.minimum(np.array(pl.getchannel("A")), np.array(m))))
    p.im.alpha_composite(pl); p.d = ImageDraw.Draw(p.im)
    for sgn in (-1, 1): p.ell(260 + sgn * 112, 210, 26, 28, BR); p.ell(260 + sgn * 112, 212, 13, 15, dk(BR, .7), 0)  # уши
    p.blob(260, 262, 130, 124, BR, tufts=1)
    p.ell(260, 320, 92, 62, TN, 0)                                                                                # морда
    # шапка с отворотом и помпоном
    p.poly([(140, 175), (160, 90), (230, 50), (300, 50), (360, 90), (380, 175)], RD)
    for x in range(170, 360, 26): p.line([(x, 70 + abs(x - 265) * .2), (x + 4, 160)], dk(RD, .75), 3)
    p.d.rounded_rectangle([132 * S, 150 * S, 388 * S, 205 * S], 20 * S, fill=RD, outline=INK, width=LW * S)
    for x in range(146, 380, 16): p.line([(x, 158), (x, 198)], dk(RD, .75), 3)
    p.ell(300, 38, 34, 32, (230, 60, 50)); p.ell(300, 38, 34, 32, (230, 60, 50), 3, dk(RD, .7))
    face(p, 260, 250, 48, 260, 336, emo, BR, 22)
    p.ell(250, 296, 34, 24, (70, 40, 34))                                                                        # большой нос
    p.ell(240, 289, 10, 6, (170, 130, 130), 0)
    for x in (243, 277): p.d.rounded_rectangle([(x - 14) * S, 330 * S, (x + 14) * S, 372 * S], 6 * S, fill=(255, 255, 255), outline=INK, width=4 * S)  # резцы
    for sgn in (-1, 1):
        for k in range(3): p.line([(260 + sgn * 70, 316 + k * 10), (260 + sgn * 160, 300 + k * 18)], INK, 2)        # усы
    return p.done()


def beaver2(emo="neutral"):
    """бобр v2 — ближе к картинке владельца: вытянутая морда, крупный блестящий нос, карие глаза,
    вязаная шапка с «косами», мягкая клетка, лапы вдоль тела, груша-туловище, большие ступни."""
    import numpy as np
    p = P(); BR, BRD, TN, RD, RDD = (152, 92, 52), (118, 70, 40), (214, 162, 118), (222, 46, 36), (170, 30, 26)
    RS = (212, 40, 44)
    # хвост
    p.poly([(300, 520), (420, 470), (470, 560), (440, 660), (330, 640)], (130, 82, 50))
    for k in range(5): p.line([(350 + k * 22, 500 + k * 4), (340 + k * 24, 650)], (96, 58, 34), 3)
    for k in range(5): p.line([(320, 520 + k * 28), (460, 520 + k * 28)], (96, 58, 34), 3)
    # ноги-джинсы и ступни
    for dx in (-46, 46):
        p.poly([(260 + dx - 40, 560), (260 + dx + 40, 560), (260 + dx + 44, 680), (260 + dx - 44, 680)], (60, 104, 168))
        p.ell(260 + dx * 1.2, 700, 60, 26, BR)
    # туловище-груша: футболка + рубашка нараспашку
    p.poly([(176, 380), (344, 380), (380, 580), (140, 580)], RS)
    p.poly([(214, 384), (306, 384), (316, 584), (204, 584)], (255, 255, 255))
    p.line([(214, 384), (204, 584)], INK, 5); p.line([(306, 384), (316, 584)], INK, 5)
    p.poly([(178, 382), (226, 376), (212, 436)], RS); p.poly([(342, 382), (294, 376), (308, 436)], RS)            # воротник
    # лапы вдоль тела, рукава закатаны, по эмоции — поднятая
    up = emo == "happy"
    for sgn in (-1, 1):
        sx = 260 + sgn * 92
        hand = (260 + sgn * 128, 548) if not (up and sgn > 0) else (260 + sgn * 168, 300)
        elb = (260 + sgn * 132, 480) if not (up and sgn > 0) else (260 + sgn * 160, 380)
        p.cap((sx, 404), elb, 25, RS)
        p.cap(elb, hand, 19, BR); p.ell(elb[0], elb[1], 27, 14, RS)
        p.ell(hand[0], hand[1], 24, 26, BR)
    # голова: груша, уши, морда
    for sgn in (-1, 1): p.ell(260 + sgn * 118, 190, 28, 30, BR); p.ell(260 + sgn * 118, 192, 14, 16, BRD, 0)
    p.blob(260, 250, 130, 150, BR, tufts=1)
    p.ell(260, 330, 98, 78, TN, 0)                                                                                 # вытянутая светлая морда
    for k, x in enumerate(range(220, 300, 16)): p.line([(x, 112 + k % 2 * 6), (x + 6, 140)], BRD, 6)               # чёлка из-под шапки
    # вязаная шапка с «косами» и помпоном
    p.poly([(138, 160), (150, 90), (210, 52), (310, 52), (370, 90), (382, 160)], RD)
    for x in range(178, 360, 38):
        for y in range(70, 150, 22): p.line([(x - 10, y), (x, y + 12), (x + 10, y)], RDD, 3)
    p.d.rounded_rectangle([130 * S, 140 * S, 390 * S, 196 * S], 22 * S, fill=RD, outline=INK, width=LW * S)
    for x in range(146, 380, 14): p.line([(x, 148), (x, 188)], RDD, 3)
    for k in range(10):
        a2 = k * 36; p.ell(292 + 24 * math.cos(math.radians(a2)), 50 + 20 * math.sin(math.radians(a2)), 15, 15, (234, 62, 50), 0)
    p.ell(292, 50, 26, 24, (234, 62, 50), 0)
    # глаза: белок, карая радужка, зрачок, блик (+ веки/брови по эмоции)
    for k, x in enumerate((212, 308)):
        if emo == "happy": p.arc(x, 250, 24, 20, 200, 340, w=7); continue
        p.ell(x, 248, 26, 30, (255, 255, 255), 5)
        p.ell(x + 3, 252, 16, 18, (140, 80, 40), 0); p.ell(x + 3, 252, 8, 9, INK, 0); p.ell(x - 3, 244, 5, 5, (255, 255, 255), 0)
        if emo == "sly": p.chord(x, 244, 28, 34, 180, 360, BR, 5)
        side = -1 if k == 0 else 1
        p.line([(x - 22, 206 - (8 if emo == "sly" and k else 0)), (x + 22, 204)], INK, 7) if emo != "angry" else p.line([(x - side * 24, 196), (x + side * 18, 212)], INK, 8)
    # нос: крупный, блестящий
    p.ell(250, 306, 44, 32, (72, 40, 34)); p.ell(236, 296, 14, 8, (176, 132, 128), 0)
    # рот, резцы, усы, веснушки
    p.arc(260, 352, 50, 26, 20, 160, w=6)
    for x in (246, 274): p.d.rounded_rectangle([(x - 13) * S, 356 * S, (x + 13) * S, 404 * S], 5 * S, fill=(255, 255, 255), outline=INK, width=4 * S)
    for sgn in (-1, 1):
        for k in range(3): p.line([(260 + sgn * 64, 336 + k * 10), (260 + sgn * 168, 320 + k * 20)], INK, 2)
        for k in range(3): p.ell(260 + sgn * (70 + k * 12), 344 + (k % 2) * 8, 2.5, 2.5, BRD, 0)
    a = np.array(p.im).astype(int); shirt = (abs(a[..., 0] - RS[0]) < 8) & (abs(a[..., 1] - RS[1]) < 8) & (abs(a[..., 2] - RS[2]) < 8)
    pl = Image.new("RGBA", p.im.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(pl); st = 40 * S
    for k in range(-5, 40):
        dd.rectangle([k * st, 0, k * st + st // 2, p.im.height], fill=(24, 14, 14, 120))
        dd.rectangle([0, k * st, p.im.width, k * st + st // 2], fill=(24, 14, 14, 120))
    pl.putalpha(Image.fromarray(np.minimum(np.array(pl.getchannel("A")), (shirt * 255).astype("uint8"))))
    p.im.alpha_composite(pl)
    return p.done()


def beaver3(emo="neutral"):
    """бобр v3: толстый (груша), шерсть штрихами, объём — тени и блики по маскам."""
    import numpy as np
    rng = np.random.default_rng(11)
    p = P(); BR, BRD, BRL, TN, TND = (150, 90, 50), (104, 60, 32), (186, 124, 78), (222, 172, 128), (186, 134, 94)
    RS, RD, RDD = (212, 40, 44), (222, 46, 36), (168, 30, 26)

    def mask_of(draw):
        m = Image.new("L", p.im.size, 0); draw(ImageDraw.Draw(m)); return m

    def shade(mask, cx, cy, rx, ry, col, a):
        lay = Image.new("RGBA", p.im.size, (0, 0, 0, 0)); ImageDraw.Draw(lay).ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], fill=col + (a,))
        lay = lay.filter(__import__("PIL.ImageFilter", fromlist=["x"]).GaussianBlur(28 * S))
        lay.putalpha(Image.fromarray(np.minimum(np.array(lay.getchannel("A")), np.array(mask)))); p.im.alpha_composite(lay)

    def fur(cx, cy, rx, ry, col, n=150, ln=14, a0=0, a1=360, w=2.4):
        for _ in range(n):
            a = math.radians(rng.uniform(a0, a1)); r = rng.uniform(.82, .99)
            x, y = cx + rx * r * math.cos(a), cy + ry * r * math.sin(a); dx, dy = math.cos(a), math.sin(a)
            p.line([(x, y), (x + dx * ln * rng.uniform(.6, 1.2) + rng.uniform(-3, 3), y + dy * ln * rng.uniform(.6, 1.2))], col, w)

    def tufty(cx, cy, rx, ry, c, w=LW, amp=.05):
        pts = []
        for k in range(180):
            a = 2 * math.pi * k / 180; r = 1 + amp * (1 if (k // 4) % 2 else -.3) * (abs(math.cos(a)) > .3)
            pts.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)))
        p.poly(pts, c, w); return pts

    # хвост
    p.poly([(320, 500), (440, 450), (492, 560), (456, 670), (340, 640)], (128, 80, 48))
    for k in range(6): p.line([(360 + k * 20, 480 + k * 4), (350 + k * 22, 652)], (92, 56, 32), 3)
    for k in range(6): p.line([(330, 500 + k * 26), (480, 494 + k * 26)], (92, 56, 32), 3)
    # ноги
    for dx in (-52, 52):
        p.poly([(260 + dx - 46, 600), (260 + dx + 46, 600), (260 + dx + 50, 688), (260 + dx - 50, 688)], (60, 104, 168))
        p.ell(260 + dx * 1.25, 706, 66, 28, BR)
    # толстое туловище-груша
    body = tufty(260, 500, 168, 150, RS, amp=0)
    bm = mask_of(lambda d: d.polygon([(x * S, y * S) for x, y in body], fill=255))
    shade(bm, 380, 580, 110, 140, (0, 0, 0), 70)                                                                 # тень справа-снизу
    p.poly([(212, 372), (308, 372), (330, 470), (322, 640), (198, 640), (190, 470)], (255, 255, 255))
    p.line([(212, 372), (190, 470), (198, 640)], INK, 5); p.line([(308, 372), (330, 470), (322, 640)], INK, 5)
    p.poly([(168, 380), (224, 370), (206, 440)], RS); p.poly([(352, 380), (296, 370), (314, 440)], RS)
    # лапы на бёдрах
    up = emo == "happy"
    for sgn in (-1, 1):
        sh = (260 + sgn * 142, 420); elb = (260 + sgn * 176, 510) if not (up and sgn > 0) else (260 + sgn * 190, 380)
        hand = (260 + sgn * 150, 590) if not (up and sgn > 0) else (260 + sgn * 176, 290)
        p.cap(sh, elb, 34, RS); p.cap(elb, hand, 24, BR); p.ell(elb[0], elb[1], 36, 18, RS); p.ell(hand[0], hand[1], 28, 30, BR)
    # уши
    for sgn in (-1, 1): p.ell(260 + sgn * 130, 196, 30, 32, BR); p.ell(260 + sgn * 130, 198, 15, 17, BRD, 0)
    # голова: широкая, щёки вниз — без шеи, садится на плечи
    head = tufty(260, 262, 150, 150, BR, amp=.06)
    hm = mask_of(lambda d: d.polygon([(x * S, y * S) for x, y in head], fill=255))
    shade(hm, 380, 330, 90, 140, (60, 30, 10), 90); shade(hm, 190, 210, 80, 70, (255, 220, 170), 50)          # объём
    fur(260, 262, 150, 150, BRD, 220, 16); fur(260, 262, 150, 150, BRL, 90, 10)                                   # волоски по краю
    # светлая морда-подушки
    mz = tufty(260, 338, 104, 80, TN, w=0, amp=.03)
    mm = mask_of(lambda d: d.polygon([(x * S, y * S) for x, y in mz], fill=255))
    shade(mm, 300, 380, 90, 60, (120, 70, 40), 90)
    fur(260, 338, 104, 80, TND, 80, 8, 200, 340, 2)
    for k, x in enumerate(range(214, 306, 14)): p.line([(x, 126 + k % 2 * 6), (x + 7, 158)], BRD, 6)             # чёлка
    # шапка
    p.poly([(132, 176), (146, 96), (206, 56), (314, 56), (374, 96), (388, 176)], RD)
    hatm = mask_of(lambda d: d.polygon([(x * S, y * S) for x, y in [(132, 176), (146, 96), (206, 56), (314, 56), (374, 96), (388, 176)]], fill=255))
    for x in range(170, 370, 36):
        for y in range(76, 160, 20): p.line([(x - 10, y), (x, y + 12), (x + 10, y)], RDD, 3)
    p.d.rounded_rectangle([124 * S, 156 * S, 396 * S, 214 * S], 24 * S, fill=RD, outline=INK, width=LW * S)
    for x in range(140, 384, 13): p.line([(x, 164), (x, 206)], RDD, 3)
    for k in range(12):
        a2 = k * 30; p.ell(294 + 26 * math.cos(math.radians(a2)), 50 + 22 * math.sin(math.radians(a2)), 15, 15, (236, 64, 52), 0)
    p.ell(294, 50, 27, 25, (236, 64, 52), 0); p.ell(284, 42, 10, 8, (255, 140, 120), 0)
    # глаза
    for k, x in enumerate((206, 314)):
        if emo == "happy": p.arc(x, 258, 26, 22, 200, 340, w=7); continue
        p.ell(x, 254, 28, 32, (255, 255, 255), 5)
        p.ell(x + 3, 258, 17, 19, (140, 80, 40), 0); p.ell(x + 3, 258, 9, 10, INK, 0); p.ell(x - 4, 249, 6, 6, (255, 255, 255), 0)
        if emo == "sly": p.chord(x, 250, 30, 36, 180, 360, BR, 5)
        p.line([(x - 24, 212 - (8 if emo == "sly" and k else 0)), (x + 24, 208)], INK, 8)
    # нос с бликом
    p.ell(250, 312, 48, 34, (70, 36, 30))
    nm = mask_of(lambda d: d.ellipse([202 * S, 278 * S, 298 * S, 346 * S], fill=255)); shade(nm, 236, 296, 30, 18, (220, 170, 170), 200)
    # рот, резцы, усы, веснушки
    p.arc(260, 362, 54, 26, 20, 160, w=6)
    for x in (246, 274): p.d.rounded_rectangle([(x - 13) * S, 366 * S, (x + 13) * S, 416 * S], 6 * S, fill=(255, 255, 255), outline=INK, width=4 * S)
    for sgn in (-1, 1):
        for k in range(3): p.line([(260 + sgn * 66, 344 + k * 10), (260 + sgn * 176, 326 + k * 22)], INK, 2)
        for k in range(4): p.ell(260 + sgn * (70 + k * 11), 352 + (k % 2) * 8, 2.5, 2.5, BRD, 0)
    # клетка — только рубашка
    a = np.array(p.im).astype(int); shirt = (abs(a[..., 0] - RS[0]) < 10) & (abs(a[..., 1] - RS[1]) < 10) & (abs(a[..., 2] - RS[2]) < 10)
    pl = Image.new("RGBA", p.im.size, (0, 0, 0, 0)); dd = ImageDraw.Draw(pl); st = 44 * S
    for k in range(-5, 40):
        dd.rectangle([k * st, 0, k * st + st // 2, p.im.height], fill=(24, 14, 14, 130))
        dd.rectangle([0, k * st, p.im.width, k * st + st // 2], fill=(24, 14, 14, 130))
    pl.putalpha(Image.fromarray(np.minimum(np.array(pl.getchannel("A")), (shirt * 255).astype("uint8")))); p.im.alpha_composite(pl)
    return p.done()
