"""long04 «Почему кофейню с прибылью 250 000 продают за 3 миллиона?» — фоны.

Кофейня «Зерно» в 4 состояниях — свет и детали тают вместе со счётчиком прибыли:
    dream (250 000) → day (180 000 → 120 000) → evening (40 000) → night (−5 000, «ПРОДАЁТСЯ», дождь)
Фоны для цифр (вместо одинакового синего stat_bg), по смыслу ролика:
    chalk — меловая доска кофейни; receipt — кассовый чек; notebook — тетрадь Мэда; city — ночной город-график
    python3 pipeline/bg_coffee.py preview /tmp/bg   -> png каждого фона + листы
"""
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import paint2d as p
from paint2d import full, lin, mask_poly, mask_ell, put, ink, strokes, begin, end

ROOT = os.path.dirname(HERE)
MONT = os.path.join(ROOT, "assets/fonts/Montserrat-VF.ttf"); HAND = os.path.join(ROOT, "assets/fonts/Caveat.ttf")
NUN = os.path.join(ROOT, "assets/fonts/Nunito.ttf"); MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"


def R(x0, y0, x1, y1, sm=1.): return mask_poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], round_=False, smooth=sm)


def F(path, size, wght=None):
    f = ImageFont.truetype(path, int(size))
    if wght:
        try: f.set_variation_by_axes([wght])
        except Exception: pass
    return f


def to_img(rgba):
    return Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), "RGBA").convert("RGB")


# ================= кофейня «Зерно» =================
STATES = ("dream", "day", "evening", "night")
LIGHT = {  # тон всего кадра, сила ламп, небо в окне
    "dream":   dict(tint=(1.06, 1.0, .9), lamps=1.0, sky=((255, 214, 150), (250, 236, 200)), sun=True),
    "day":     dict(tint=(.98, 1.0, 1.02), lamps=.45, sky=((176, 206, 228), (222, 234, 240)), sun=False),
    "evening": dict(tint=(.82, .78, .8), lamps=.55, sky=((70, 64, 110), (210, 120, 80)), sun=False),
    "night":   dict(tint=(.62, .68, .84), lamps=.0, sky=((14, 20, 40), (30, 40, 66)), sun=False),
}


def cafe_layer(state):
    S = LIGHT[state]; begin(404)
    # стена: тёплая штукатурка + кирпич справа
    put(full(np.ones((p.H, p.W))), lin((226, 196, 160), (196, 162, 126), 0, 0, 0, 760))
    for y in range(40, 520, 44):                                     # кирпичная кладка за стойкой
        off = 0 if (y // 44) % 2 else 46
        for x in range(1000 + off - 92, 1940, 92):
            b = R(x + 3, y + 3, x + 89, y + 41, .8); put(b, ((178, 98, 72), (166, 90, 66), (186, 106, 78))[(x // 92 + y) % 3]); ink(b, .8, a=.25)
    put(R(996, 30, 1004, 760), (120, 80, 56))
    # деревянная панель снизу стены
    put(R(0, 520, 1000, 760), lin((132, 90, 60), (104, 70, 46), 0, 520, 0, 760)); ink(R(0, 520, 1000, 760), 1.2, a=.5)
    for x in range(40, 1000, 80): put(R(x, 530, x + 3, 760), (90, 60, 40), .5)
    # витрина слева: улица за стеклом
    win = R(60, 70, 640, 500, .6)
    put(win, lin(S["sky"][0], S["sky"][1], 0, 70, 0, 500))
    for k, (x, w, h) in enumerate(((70, 120, 220), (200, 90, 300), (300, 140, 180), (450, 100, 260), (560, 90, 200))):  # дома напротив
        c = (150, 140, 136) if state in ("dream", "day") else ((60, 56, 76) if state == "evening" else (20, 24, 40))
        put(R(x, 500 - h, x + w, 500), c)
        for wy in range(500 - h + 20, 480, 40):
            for wx in range(x + 14, x + w - 20, 32):
                lit = state in ("evening", "night") and (wx * 7 + wy) % 5 < 2
                put(R(wx, wy, wx + 16, wy + 22, .5), (250, 210, 130) if lit else ((200, 214, 226) if state != "night" else (36, 44, 66)))
    if S["sun"]:                                                      # утреннее солнце: лучи в зал
        put(mask_poly([(80, 70), (360, 70), (1100, 1080), (300, 1080)], round_=False, smooth=30), (255, 236, 190), .22)
    if state == "night":                                              # дождь по стеклу
        rng = np.random.default_rng(3)
        for _ in range(140):
            x, y = rng.uniform(64, 636), rng.uniform(74, 480); L_ = rng.uniform(14, 40)
            put(mask_poly([(x, y), (x + 1.6, y), (x - 4 + 1.6, y + L_), (x - 4, y + L_)], round_=False, smooth=.6), (150, 170, 210), .45)
    for q in ((44, 54, 656, 76), (44, 494, 656, 516), (44, 54, 66, 516), (634, 54, 656, 516), (340, 54, 360, 516)):   # рама
        m = R(*q, .6); put(m, (54, 40, 32)); ink(m, 1.1)
    # пол
    put(R(0, 760, 1920, 1080), lin((150, 108, 74), (110, 78, 54), 0, 760, 0, 1080))
    for k in range(-6, 30):
        x = k * 90; put(mask_poly([(x, 760), (x + 2, 760), (x - 220 + 2, 1080), (x - 220, 1080)], round_=False), (96, 66, 46), .5)
    # меловое меню над стойкой
    mb = R(1180, 70, 1720, 330, .8); put(mb, (36, 42, 40)); ink(mb, 1.6)
    put(R(1168, 58, 1732, 72, .6), (120, 84, 56)); put(R(1168, 328, 1732, 342, .6), (120, 84, 56))
    # стойка
    top = mask_poly([(980, 560), (1940, 560), (1940, 600), (960, 600)], round_=False); put(top, (196, 150, 104)); ink(top, 1.6)
    front = R(970, 600, 1940, 900, .8); put(front, lin((112, 74, 48), (82, 54, 36), 0, 600, 0, 900)); ink(front, 1.6)
    for x in range(1000, 1940, 64): put(R(x, 610, x + 3, 890), (70, 46, 30), .6)
    # кофемашина
    cm = R(1280, 400, 1560, 560, 1.); put(cm, lin((210, 214, 220), (150, 156, 164), 0, 400, 0, 560)); ink(cm, 1.6)
    put(R(1300, 420, 1540, 446), (60, 64, 72)); ink(R(1300, 420, 1540, 446), 1)
    for gx in (1340, 1490):
        g = R(gx - 18, 470, gx + 18, 500, .6); put(g, (40, 40, 44)); ink(g, 1)
        c = mask_poly([(gx - 16, 520), (gx + 16, 520), (gx + 12, 556), (gx - 12, 556)], round_=False); put(c, (250, 250, 248)); ink(c, 1)
    # кофемолка, чашки, витрина с выпечкой, касса
    gr = mask_poly([(1180, 450), (1240, 450), (1232, 560), (1188, 560)], round_=False); put(gr, (60, 60, 66)); ink(gr, 1.2)
    put(mask_poly([(1176, 380), (1244, 380), (1224, 450), (1196, 450)], round_=False), (120, 80, 50)); ink(mask_poly([(1176, 380), (1244, 380), (1224, 450), (1196, 450)], round_=False), 1.2)
    for k in range(4):
        cu = mask_poly([(1600 + k * 0, 540 - k * 20), (1640, 540 - k * 20), (1636, 558 - k * 20), (1604, 558 - k * 20)], round_=False); put(cu, (248, 248, 244)); ink(cu, .9)
    case = R(1690, 450, 1920, 560, .8); put(case, (200, 226, 236), .7); ink(case, 1.4)
    if state != "night":
        for k in range(4):
            put(mask_ell(1720 + k * 52, 532, 22, 14), (214, 150, 80) if state in ("dream", "day") else (170, 120, 70)); ink(mask_ell(1720 + k * 52, 532, 22, 14), .8)
    reg = mask_poly([(1040, 470), (1150, 470), (1160, 560), (1030, 560)], round_=False); put(reg, (70, 74, 80)); ink(reg, 1.2)
    put(R(1052, 482, 1138, 512), (120, 200, 140) if state != "night" else (40, 50, 50))
    # подвесные лампы
    for lx in (1240, 1460, 1680):
        put(R(lx - 1, 0, lx + 1, 330 - 290 + 330), (40, 34, 30))
        sh = mask_poly([(lx - 40, 370), (lx + 40, 370), (lx + 22, 340), (lx - 22, 340)], round_=False); put(sh, (40, 36, 34)); ink(sh, 1)
        on = S["lamps"] * (0 if (state == "evening" and lx == 1460) else 1)
        bulb = mask_ell(lx, 374, 14, 9); put(bulb, (255, 226, 160) if on > .05 else (90, 86, 80));
        if on > .05: put(mask_poly([(lx - 30, 372), (lx + 30, 372), (lx + 170, 600), (lx - 170, 600)], round_=False, smooth=14), (255, 228, 170), .16 * on)
    # полка с растениями слева
    put(R(700, 250, 960, 266, .6), (110, 76, 50)); ink(R(700, 250, 960, 266, .6), 1)
    for k, x in enumerate((730, 820, 910)):
        pot = mask_poly([(x - 22, 210), (x + 22, 210), (x + 16, 250), (x - 16, 250)], round_=False); put(pot, (210, 120, 80)); ink(pot, 1)
        leafc = (80, 150, 90) if state != "night" else (40, 70, 60)
        if state == "night" and k == 1: leafc = (120, 110, 60)                 # одно засохло
        for a in (-50, -20, 10, 40):
            lf = mask_ell(x + 18 * math.sin(math.radians(a)), 190 - 10 * math.cos(math.radians(a)), 10, 26, a); put(lf, leafc); ink(lf, .7, a=.6)
    # столики + стулья (ночью стулья на столах)
    for tx_ in (190, 520):
        tt = mask_ell(tx_, 840, 110, 22); put(tt, (196, 150, 104)); ink(tt, 1.4)
        put(R(tx_ - 6, 860, tx_ + 6, 1000), (60, 44, 32)); put(mask_ell(tx_, 1002, 50, 10), (60, 44, 32))
        for sx in (-150, 150):
            if state == "night":   # перевёрнутый стул на столе
                cx = tx_ + sx * .45
                seat = R(cx - 44, 790, cx + 44, 806, .6); put(seat, (196, 146, 100)); ink(seat, 1.4, (10, 8, 6))
                for lx2 in (cx - 38, cx + 32): lg = R(lx2, 700, lx2 + 7, 792); put(lg, (170, 124, 86)); ink(lg, .9, (10, 8, 6))
            else:
                cx = tx_ + sx
                bk = R(cx - 34, 760, cx + 34, 840, .8); put(bk, (150, 104, 70)); ink(bk, 1.1)
                seat = R(cx - 40, 880, cx + 40, 896, .6); put(seat, (150, 104, 70)); ink(seat, 1)
                for lx2 in (cx - 36, cx + 31): put(R(lx2, 896, lx2 + 5, 1000), (90, 62, 44))
        if state in ("dream", "day"):                                    # чашки на столах
            cu = mask_poly([(tx_ - 16, 812), (tx_ + 16, 812), (tx_ + 12, 838), (tx_ - 12, 838)], round_=False); put(cu, (250, 250, 248)); ink(cu, .9)
            if state == "dream":
                for k in range(3): put(mask_ell(tx_ - 8 + 8 * k, 790 - 14 * k, 6, 16), (255, 255, 255), .35)   # пар
    rgba = end()
    # общий свет состояния
    rgba[..., :3] *= np.array(S["tint"], np.float32)
    if state == "evening":   # тёмные углы
        yy, xx = np.mgrid[0:1080, 0:1920].astype(np.float32)
        v = np.clip(1 - ((xx - 1200) ** 2 / 1500 ** 2 + (yy - 500) ** 2 / 900 ** 2), .35, 1)
        rgba[..., :3] *= v[..., None]
    if state == "night":
        yy, xx = np.mgrid[0:1080, 0:1920].astype(np.float32)
        v = np.clip(1 - ((xx - 350) ** 2 / 1500 ** 2 + (yy - 300) ** 2 / 1100 ** 2), .45, 1)   # свет только с улицы
        rgba[..., :3] *= v[..., None]
    img = to_img(rgba); d = ImageDraw.Draw(img)
    # тексты: вывеска, меню, табличка
    neon = state != "night"

    d.rounded_rectangle([1030, 360 - 0, 1150, 400], 8, fill=(40, 30, 24))
    d.text((1090, 381), "КАССА", font=F(MONT, 20, 800), fill=(230, 214, 190), anchor="mm")
    col_sign = (255, 210, 120) if neon else (90, 80, 70)
    if neon and state != "day":
        glow = Image.new("RGBA", img.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
        gd.text((826, 396), "ЗЕРНО", font=F(MONT, 80, 900), fill=(255, 180, 80, 200), anchor="mm")
        glow = glow.filter(__import__("PIL.ImageFilter", fromlist=["x"]).GaussianBlur(14)); img.paste(glow, (0, 0), glow); d = ImageDraw.Draw(img)
    d.text((826, 396), "ЗЕРНО", font=F(MONT, 80, 900), fill=col_sign, anchor="mm")
    d.text((826, 452), "кофе · выпечка", font=F(HAND, 40), fill=(80, 56, 40) if state != "night" else (50, 44, 40), anchor="mm")
    chalk = (236, 236, 228) if state != "night" else (120, 124, 122)
    menu = (("Эспрессо", "150"), ("Капучино", "250"), ("Латте", "280"), ("Раф", "320"), ("Круассан", "190"))
    d.text((1450, 100), "МЕНЮ", font=F(HAND, 46), fill=chalk, anchor="mm")
    for k, (nm, pr) in enumerate(menu):
        y = 146 + k * 36
        d.text((1220, y), nm, font=F(HAND, 34), fill=chalk, anchor="lm"); d.text((1690, y), pr, font=F(HAND, 34), fill=chalk, anchor="rm")
    if state == "night":   # табличка «ПРОДАЁТСЯ» на стекле
        pl = Image.new("RGBA", (300, 200), (0, 0, 0, 0)); pd = ImageDraw.Draw(pl)
        pd.rectangle([0, 0, 299, 199], fill=(246, 244, 236, 255), outline=(30, 30, 30, 255), width=4)
        pd.text((150, 70), "ПРОДАЁТСЯ", font=F(MONT, 42, 900), fill=(200, 30, 30), anchor="mm")
        pd.text((150, 130), "готовый бизнес", font=F(MONT, 26, 700), fill=(30, 30, 30), anchor="mm")
        pd.text((150, 168), "8 900 ••• •• ••", font=F(MONT, 22, 600), fill=(60, 60, 60), anchor="mm")
        pl = pl.rotate(-3, Image.BICUBIC, expand=True); img.paste(pl, (110, 230), pl)
    return img


# ================= фоны для цифр =================
def stat_chalk():
    """меловая доска кофейни: цифры — мелом, зачёркивания — мелом."""
    begin(511)
    put(full(np.ones((p.H, p.W))), (44, 34, 26))                                     # кирпич/дерево вокруг
    for x in range(0, 1920, 60): put(R(x, 0, x + 2, 1080), (36, 28, 22), .6)
    fr = R(70, 50, 1850, 1030, .8); put(fr, lin((150, 106, 70), (118, 82, 54), 0, 50, 0, 1030)); ink(fr, 1.8)
    bd = R(110, 90, 1810, 990, .8); put(bd, lin((44, 58, 52), (34, 44, 40), 0, 90, 0, 990)); ink(bd, 1.4)
    strokes(R(120, 100, 1800, 980), 260, (90, 104, 98), 10, 160, 9, .18, 2.)            # следы стёртого мела
    put(R(110, 990, 1810, 1010), (120, 86, 58))                                         # полочка с мелом
    put(R(400, 984, 470, 996, .5), (240, 240, 232)); put(R(1500, 986, 1550, 996, .5), (240, 200, 200))
    return to_img(end())


def stat_receipt():
    """кассовый чек на стойке: суммы — как строки чека."""
    begin(512)
    put(full(np.ones((p.H, p.W))), lin((92, 62, 42), (64, 42, 28), 0, 0, 1920, 1080))     # столешница
    for y in range(0, 1080, 26): put(R(0, y, 1920, y + 2, 2), (52, 34, 22), .35)
    sh = mask_poly([(626, 40), (1306, 40), (1306, 1080), (626, 1080)], round_=False, smooth=24); put(sh, (0, 0, 0), .35)
    zig = [(600, 30)] + [(600 + 20 * k + (10 if k % 2 else 0), 30 + (14 if k % 2 else 0)) for k in range(1, 35)] + [(1290, 30), (1290, 1080), (600, 1080)]
    pap = mask_poly(zig, round_=False, smooth=.8); put(pap, (250, 248, 240)); ink(pap, 1, a=.3)
    put(mask_ell(1500, 260, 110, 110), (230, 230, 226)); ink(mask_ell(1500, 260, 110, 110), 1.2)     # чашка сверху
    put(mask_ell(1500, 260, 80, 80), (120, 70, 40)); put(mask_ell(1500, 260, 40, 26, 20), (200, 160, 120), .4)
    put(mask_ell(330, 820, 80, 80), (0, 0, 0), .0)
    img = to_img(end()); d = ImageDraw.Draw(img)
    d.text((945, 90), "КОФЕЙНЯ «ЗЕРНО»", font=F(MONO, 34), fill=(40, 40, 40), anchor="mm")
    d.text((945, 132), "ИП Артём · касса №1", font=F(MONO, 24), fill=(90, 90, 90), anchor="mm")
    d.line([(640, 168), (1250, 168)], fill=(120, 120, 120), width=2)
    d.text((945, 1040), "* * * СПАСИБО ЗА ПОКУПКУ * * *", font=F(MONO, 24), fill=(110, 110, 110), anchor="mm")
    return img


def stat_notebook():
    """тетрадь Мэда в клетку на столе: цифры — от руки, ручкой."""
    begin(513)
    put(full(np.ones((p.H, p.W))), lin((70, 84, 104), (48, 58, 74), 0, 0, 1920, 1080))
    sh = R(170, 70, 1770, 1040, 20); put(sh, (0, 0, 0), .35)
    for x0, x1 in ((150, 950), (970, 1750)):
        pg = R(x0, 50, x1, 1020, .8); put(pg, (250, 249, 244)); ink(pg, 1, a=.4)
    put(mask_poly([(940, 50), (980, 50), (980, 1020), (940, 1020)], round_=False, smooth=10), (0, 0, 0), .12)
    for x in range(170, 1750, 36):
        if 945 < x < 975: continue
        put(R(x, 60, x + 1.4, 1010, 0), (176, 200, 226), .8)
    for y in range(66, 1012, 36): put(R(160, y, 1740, y + 1.4, 0), (176, 200, 226), .8)
    put(R(1700, 60, 1703, 1010, 0), (236, 140, 140))
    put(mask_ell(1560, 900, 70, 70), (150, 100, 60), .12); put(mask_ell(1560, 900, 60, 60), (250, 249, 244), .12)    # след от кружки
    pen = mask_poly([(1790, 160), (1812, 150), (1880, 880), (1858, 890)], round_=False); put(pen, (30, 60, 140)); ink(pen, 1.2)
    return to_img(end())


def stat_city():
    """ночной город-график: дома — столбики, цифры светятся над ними."""
    begin(514)
    put(full(np.ones((p.H, p.W))), lin((10, 14, 34), (40, 34, 74), 0, 0, 0, 900))
    rng = np.random.default_rng(9)
    for _ in range(90): x, y = rng.uniform(0, 1920), rng.uniform(0, 520); put(mask_ell(x, y, 1.6, 1.6), (220, 220, 255), rng.uniform(.3, .9))
    put(mask_ell(1640, 170, 60, 60), (250, 240, 210)); put(mask_ell(1666, 156, 56, 56), lin((10, 14, 34), (40, 34, 74), 0, 0, 0, 900))
    for k in range(26):                                                  # дальний ряд домов
        x = k * 76 - 10; h = 160 + (k * 97) % 220
        put(R(x, 900 - h, x + 70, 900, .5), (26, 30, 58))
    for k in range(14):                                                  # ближний ряд
        x = k * 142 - 20; h = 220 + (k * 131) % 260
        b = R(x, 1080 - h, x + 128, 1080, .5); put(b, (16, 18, 38)); ink(b, .8, (60, 70, 120), .5)
        for wy in range(1080 - h + 24, 1060, 34):
            for wx in range(x + 14, x + 112, 26):
                if (wx * 13 + wy * 7 + k) % 9 < 3: put(R(wx, wy, wx + 12, wy + 16, .4), (255, 206, 120), .85)
    return to_img(end())


def demo_numbers(img, kind):
    """как цифры встают на фон (пример счётчика из long04)."""
    d = ImageDraw.Draw(img)
    if kind == "chalk":
        c = (238, 238, 230)
        d.text((960, 210), "Прибыль в месяц", font=F(HAND, 74), fill=c, anchor="mm")
        d.text((700, 470), "250 000", font=F(HAND, 170), fill=c, anchor="mm")
        d.line([(470, 480), (930, 450)], fill=(240, 120, 110), width=12)
        d.text((1250, 470), "180 000", font=F(HAND, 170), fill=(250, 226, 130), anchor="mm")
        d.text((960, 700), "− 70 000 = зарплата хозяина", font=F(HAND, 76), fill=c, anchor="mm")
        d.ellipse([1040, 380, 1470, 570], outline=(250, 226, 130), width=6)
    elif kind == "receipt":
        f = F(MONO, 40); y = 230
        rows = (("Выручка (таблица)", "600 000"), ("Выручка (выписка)", "400 000"), ("Аренда (новая)", "−180 000"), ("Зерно, молоко", "−60 000"),
                ("Бариста", "−50 000"), ("Управляющий", "−70 000"), ("Кредит", "−45 000"))
        for k, (a, b) in enumerate(rows):
            col = (40, 40, 40) if k != 0 else (150, 150, 150)
            d.text((650, y + k * 70), a, font=f, fill=col, anchor="lm"); d.text((1240, y + k * 70), b, font=f, fill=col, anchor="rm")
        d.line([(650, 232), (1240, 232)], fill=(200, 40, 40), width=5)
        d.line([(640, 740), (1250, 740)], fill=(60, 60, 60), width=3)
        d.text((650, 800), "ИТОГО", font=F(MONO, 56), fill=(20, 20, 20), anchor="lm"); d.text((1240, 800), "−5 000", font=F(MONO, 56), fill=(200, 30, 30), anchor="rm")
    elif kind == "notebook":
        c = (30, 50, 120)
        d.text((560, 150), "Кофейня «Зерно»", font=F(HAND, 80), fill=c, anchor="mm")
        for k, (a, b) in enumerate((("обещают", "250 000"), ("без хозяина", "180 000"), ("новая аренда", "120 000"), ("по выписке", "40 000"))):
            d.text((230, 300 + k * 140), a, font=F(HAND, 64), fill=c, anchor="lm"); d.text((900, 300 + k * 140), b, font=F(HAND, 72), fill=c if k < 3 else (200, 40, 40), anchor="rm")
            if k < 3: d.line([(640, 310 + k * 140), (905, 290 + k * 140)], fill=(200, 40, 40), width=5)
        d.text((1360, 330), "кредит", font=F(HAND, 64), fill=c, anchor="mm"); d.text((1360, 420), "− 45 000", font=F(HAND, 92), fill=c, anchor="mm")
        d.text((1360, 640), "= −5 000", font=F(HAND, 120), fill=(200, 40, 40), anchor="mm")
        d.ellipse([1130, 560, 1600, 730], outline=(200, 40, 40), width=6)
    elif kind == "city":
        for k, (x, v, h) in enumerate(((330, "125", 300), (760, "440+", 470), (1190, "28 000", 380), (1620, "859", 260))):
            glow = Image.new("RGBA", img.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
            gd.rounded_rectangle([x - 110, 1080 - h, x + 110, 1080], 10, fill=(255, 190, 90, 90))
            img.paste(glow, (0, 0), glow); d = ImageDraw.Draw(img)
            d.rounded_rectangle([x - 100, 1080 - h, x + 100, 1080], 8, fill=(250, 190, 80), outline=(255, 230, 170), width=3)
            d.text((x, 1080 - h - 110), v, font=F(MONT, 72, 900), fill=(255, 255, 255), anchor="mm")
            d.text((x, 1080 - h - 52), ("закрылись, янв–фев", "закрылись за полгода", "ликвидаций, 9 мес", "на продажу, сентябрь")[k],
                   font=F(MONT, 26, 700), fill=(255, 214, 150), anchor="mm")
    return img


# ================= другие места long04 =================
def backroom():
    """подсобка за стойкой: мешки зерна, коробки молока, график смен — везде «Артём», часы 7:00."""
    begin(521)
    put(full(np.ones((p.H, p.W))), lin((168, 160, 148), (130, 122, 112), 0, 0, 0, 800))
    for y in range(0, 800, 60): put(R(0, y, 1920, y + 2, 0), (150, 142, 130), .5)       # кафель
    for x in range(0, 1920, 60): put(R(x, 0, x + 2, 800, 0), (150, 142, 130), .5)
    put(R(0, 800, 1920, 1080), lin((96, 88, 80), (70, 64, 58), 0, 800, 0, 1080))
    for sx in (1180, 1560):                                                              # стеллажи
        for y in (360, 560, 760):
            sh = R(sx - 170, y, sx + 170, y + 16, .6); put(sh, (120, 120, 126)); ink(sh, 1)
        for x in (sx - 166, sx + 160): put(R(x, 200, x + 8, 800), (110, 110, 116))
        for k in range(3):
            sk = mask_poly([(sx - 150 + k * 100, 360), (sx - 70 + k * 100, 360), (sx - 64 + k * 100, 280), (sx - 110 + k * 100, 262), (sx - 156 + k * 100, 280)], round_=True)
            put(sk, (196, 160, 110)); ink(sk, 1.2); put(R(sx - 132 + k * 100, 300, sx - 84 + k * 100, 330, .5), (120, 80, 50))
        for k in range(5):
            bx = R(sx - 160 + k * 64, 480, sx - 104 + k * 64, 560, .6); put(bx, (236, 236, 240)); ink(bx, 1); put(R(sx - 160 + k * 64, 500, sx - 104 + k * 64, 512, 0), (80, 140, 220))
        for k in range(4):
            bx = R(sx - 156 + k * 78, 680, sx - 90 + k * 78, 760, .6); put(bx, (176, 136, 90)); ink(bx, 1)
    gs = R(160, 160, 760, 620, .8); put(gs, (250, 250, 246)); ink(gs, 1.4)              # график смен
    cl = mask_ell(940, 200, 70, 70); put(cl, (250, 250, 246)); ink(cl, 2)                 # часы
    hook = R(880, 420, 900, 440); put(hook, (80, 80, 84))
    apron = mask_poly([(850, 440), (930, 440), (950, 700), (830, 700)], round_=True); put(apron, (60, 50, 44)); ink(apron, 1.2)
    img = to_img(end()); d = ImageDraw.Draw(img)
    d.text((460, 200), "ГРАФИК СМЕН", font=F(MONT, 36, 900), fill=(30, 30, 30), anchor="mm")
    days = ("ПН", "ВТ", "СР", "ЧТ", "ПТ", "СБ", "ВС")
    for k, dd in enumerate(days):
        y = 250 + k * 50
        d.text((200, y), dd, font=F(MONT, 26, 800), fill=(60, 60, 60), anchor="lm")
        who = "Артём" if k < 6 else "—"
        d.text((300, y), who, font=F(HAND, 40), fill=(30, 50, 140) if k < 6 else (150, 150, 150), anchor="lm")
        d.text((520, y), "07:00–22:00" if k < 6 else "выходной", font=F(MONT, 22, 600), fill=(90, 90, 90), anchor="lm")
        d.line([(190, y + 24), (730, y + 24)], fill=(220, 220, 214), width=2)
    d.line([(940, 200), (940, 152)], fill=(20, 20, 20), width=6); d.line([(940, 200), (940, 238)], fill=(20, 20, 20), width=4)
    for k in range(12):
        a = k * math.pi / 6; d.line([(940 + 58 * math.sin(a), 200 - 58 * math.cos(a)), (940 + 66 * math.sin(a), 200 - 66 * math.cos(a))], fill=(30, 30, 30), width=3)
    return img


def landlord():
    """кабинет собственника помещения: стол, папка-договор, календарь с обведённым 31 марта, жалюзи."""
    begin(522)
    put(full(np.ones((p.H, p.W))), lin((206, 212, 214), (170, 178, 182), 0, 0, 0, 760))
    win = R(1160, 90, 1780, 600, .6); put(win, lin((150, 186, 214), (210, 226, 236), 0, 90, 0, 600)); ink(win, 1.6)
    for y in range(100, 600, 26): put(R(1166, y, 1774, y + 12, .5), (232, 234, 236), .9)    # жалюзи
    put(R(0, 760, 1920, 1080), lin((120, 104, 90), (88, 76, 66), 0, 760, 0, 1080))
    cal = R(260, 120, 700, 560, .8); put(cal, (252, 252, 250)); ink(cal, 1.4); put(R(260, 120, 700, 190, 0), (200, 50, 50))
    dk = mask_poly([(0, 760), (1920, 760), (1920, 800), (0, 800)], round_=False); put(dk, (120, 84, 56)); ink(dk, 1.4)
    put(R(0, 800, 1920, 1080), (96, 66, 44))
    fold = mask_poly([(1180, 700), (1520, 700), (1540, 770), (1160, 770)], round_=False); put(fold, (70, 110, 170)); ink(fold, 1.2)
    plant = mask_poly([(880, 640), (940, 640), (930, 760), (890, 760)], round_=False); put(plant, (200, 120, 80)); ink(plant, 1)
    for a in (-40, -10, 20, 50):
        lf = mask_ell(910 + 30 * math.sin(math.radians(a)), 600 - 20 * math.cos(math.radians(a)), 14, 40, a); put(lf, (80, 150, 90)); ink(lf, .7, a=.6)
    img = to_img(end()); d = ImageDraw.Draw(img)
    d.text((480, 155), "МАРТ", font=F(MONT, 44, 900), fill=(255, 255, 255), anchor="mm")
    for k in range(31):
        r, c = divmod(k, 7); x, y = 300 + c * 58, 230 + r * 62
        d.text((x, y), str(k + 1), font=F(MONT, 28, 700), fill=(60, 60, 60), anchor="mm")
        if k == 30: d.ellipse([x - 30, y - 28, x + 30, y + 28], outline=(220, 30, 30), width=6)
    d.text((1350, 736), "ДОГОВОР АРЕНДЫ", font=F(MONT, 26, 900), fill=(240, 240, 240), anchor="mm")
    return img


def street():
    """ночная улица: витрины, у половины — «АРЕНДА» / «ПРОДАЁТСЯ»."""
    begin(523)
    put(full(np.ones((p.H, p.W))), lin((18, 22, 44), (44, 40, 80), 0, 0, 0, 700))
    put(R(0, 120, 1920, 860), (60, 56, 70)); ink(R(0, 120, 1920, 860), 1)
    for k in range(5):
        x = 40 + k * 380
        f = R(x, 300, x + 340, 820, .6); lit = k in (1, 4)
        put(f, lin((250, 214, 150), (220, 170, 110), 0, 300, 0, 820) if lit else lin((30, 32, 44), (22, 24, 34), 0, 300, 0, 820)); ink(f, 1.6)
        put(R(x - 10, 240, x + 350, 300, .6), (40, 36, 44)); ink(R(x - 10, 240, x + 350, 300, .6), 1.2)
        put(R(x + 168, 300, x + 172, 820, 0), (20, 20, 26))
    put(R(0, 860, 1920, 1080), lin((50, 50, 60), (30, 30, 38), 0, 860, 0, 1080))
    for x in (230, 1010, 1790):
        put(R(x - 6, 420, x + 6, 900), (24, 24, 30)); put(mask_ell(x, 410, 24, 14), (255, 230, 170))
        put(mask_poly([(x - 20, 412), (x + 20, 412), (x + 140, 900), (x - 140, 900)], round_=False, smooth=20), (255, 220, 150), .12)
    img = to_img(end()); d = ImageDraw.Draw(img)
    names = ("КОФЕ", "ПЕКАРНЯ", "КОФЕЙНЯ", "КАФЕ", "ДОНЕР")
    for k in range(5):
        x = 40 + k * 380 + 170
        d.text((x, 272), names[k], font=F(MONT, 36, 900), fill=(240, 220, 180) if k in (1, 4) else (130, 124, 120), anchor="mm")
        if k not in (1, 4):
            pl = Image.new("RGBA", (240, 150), (0, 0, 0, 0)); pd = ImageDraw.Draw(pl)
            pd.rectangle([0, 0, 239, 149], fill=(246, 244, 236, 255), outline=(30, 30, 30, 255), width=4)
            pd.text((120, 60), ("АРЕНДА", "ПРОДАЁТСЯ", "СДАЁТСЯ")[k % 3], font=F(MONT, 34, 900), fill=(200, 30, 30), anchor="mm")
            pd.text((120, 110), "8 9•• ••• •• ••", font=F(MONT, 20, 600), fill=(60, 60, 60), anchor="mm")
            pl = pl.rotate((-4, 3, -2)[k % 3], Image.BICUBIC, expand=True); img.paste(pl, (x - 120, 470), pl)
    return img


def preview(out):
    os.makedirs(out, exist_ok=True)
    tiles = []
    labels = {"dream": "250 000 — «мечта»: утро, солнце, пар над чашками",
              "day": "180 000 → 120 000 — день, свет холоднее",
              "evening": "40 000 — вечер, лампа погасла, пусто",
              "night": "−5 000 — ночь, стулья на столах, «ПРОДАЁТСЯ», дождь"}
    for st in STATES:
        im = cafe_layer(st); im.save(os.path.join(out, f"cafe_{st}.png"))
        t = im.resize((960, 540), Image.LANCZOS); d = ImageDraw.Draw(t)
        d.rectangle([0, 0, 960, 46], fill=(0, 0, 0)); d.text((14, 23), labels[st], font=F(MONT, 24, 800), fill=(255, 214, 64), anchor="lm")
        tiles.append(t)
    sh = Image.new("RGB", (1930, 1090), "white")
    for i, t in enumerate(tiles): sh.paste(t, ((i % 2) * 970, (i // 2) * 550))
    sh.save(os.path.join(out, "sheet_cafe.png"))
    tiles = []
    labels = {"chalk": "А. Меловая доска кофейни", "receipt": "Б. Кассовый чек на стойке", "notebook": "В. Тетрадь Мэда в клетку", "city": "Г. Ночной город-график"}
    for nm, fn in (("chalk", stat_chalk), ("receipt", stat_receipt), ("notebook", stat_notebook), ("city", stat_city)):
        im = demo_numbers(fn(), nm); im.save(os.path.join(out, f"stat_{nm}.png"))
        t = im.resize((960, 540), Image.LANCZOS); d = ImageDraw.Draw(t)
        d.rectangle([0, 0, 960, 46], fill=(0, 0, 0)); d.text((14, 23), labels[nm], font=F(MONT, 24, 800), fill=(255, 214, 64), anchor="lm")
        tiles.append(t)
    sh = Image.new("RGB", (1930, 1090), "white")
    for i, t in enumerate(tiles): sh.paste(t, ((i % 2) * 970, (i // 2) * 550))
    sh.save(os.path.join(out, "sheet_stat.png"))
    for nm, fn in (("backroom", backroom), ("landlord", landlord), ("street", street)): fn().save(os.path.join(out, f"{nm}.png"))
    print(out)


if __name__ == "__main__":
    if sys.argv[1] == "preview": preview(sys.argv[2] if len(sys.argv) > 2 else "/tmp/bg")
