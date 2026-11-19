"""Фоны long03 (рисованные, paint2d): лестничная площадка с тремя дверями и тёмный фон для хука.
Квартиры героев — кухня из bg2 с разной цветокоррекцией и реквизитом (см. pfilm_rich90)."""
import numpy as np
import paint2d as p
from paint2d import full, lin, mask_poly, mask_ell, put, ink, begin, end

DOORS = ((470, "41"), (960, "42"), (1450, "43"))       # центры дверей и номера квартир


def rect(x0, y0, x1, y1): return mask_poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], round_=False)


def landing_bg():
    begin(403)
    # стена подъезда: низ крашеный зелёный, верх побелка, граница-полоса
    put(full(np.ones((p.H, p.W))), lin((226, 222, 204), (196, 192, 176), 0, 0, 0, 520))
    put(rect(0, 520, 1920, 880), lin((96, 140, 118), (70, 108, 90), 0, 520, 0, 880))
    put(rect(0, 512, 1920, 528), (64, 92, 78))
    rng = np.random.default_rng(3)
    for k in range(40):                                                     # потёртости
        x, y = rng.uniform(0, 1920), rng.uniform(540, 860)
        put(mask_ell(x, y, rng.uniform(8, 30), rng.uniform(3, 9), rng.uniform(-30, 30)), (120, 160, 136), .35)
    # пол-плитка
    put(rect(0, 880, 1920, 1080), lin((150, 120, 96), (110, 86, 70), 0, 880, 0, 1080))
    for x in range(-900, 2900, 120):
        put(mask_poly([(x, 880), (x + 3, 880), (x + (x - 960) * .7, 1080), (x + (x - 960) * .7 - 3, 1080)], round_=False), (96, 74, 60), .5)
    for y in (930, 995, 1060): put(rect(0, y, 1920, y + 2), (96, 74, 60), .45)
    # двери: металл, глазок, ручка, номер; коврики
    cols = ((92, 60, 44), (60, 62, 72), (120, 84, 56))
    for (cx, num), c in zip(DOORS, cols):
        fr = rect(cx - 170, 250, cx + 170, 882); put(fr, (70, 70, 74)); ink(fr, 2)
        d = rect(cx - 150, 270, cx + 150, 882); put(d, lin(tuple(min(255, v + 26) for v in c), c, cx - 150, 0, cx + 150, 0)); ink(d, 2)
        for y0 in (330, 600):
            pn = rect(cx - 110, y0, cx + 110, y0 + 210); put(pn, tuple(max(0, v - 14) for v in c)); ink(pn, 1.2)
        put(mask_ell(cx, 300, 9, 9), (30, 30, 30)); put(mask_ell(cx, 300, 4, 4), (200, 210, 220))
        hd = rect(cx + 100, 560, cx + 132, 574); put(hd, (210, 200, 160)); ink(hd, 1)
        put(rect(cx + 108, 600, cx + 118, 636), (40, 40, 40))
        pl = rect(cx - 34, 206, cx + 34, 240); put(pl, (240, 236, 226)); ink(pl, 1.2)
        mt = mask_poly([(cx - 150, 896), (cx + 150, 896), (cx + 175, 950), (cx - 175, 950)], round_=False); put(mt, (150, 60, 50)); ink(mt, 1.2)
    # потолочная лампа + конус света
    put(rect(956, 0, 964, 70), (40, 40, 40)); put(mask_ell(960, 84, 60, 20), (255, 244, 200))
    put(mask_poly([(900, 90), (1020, 90), (1700, 1080), (220, 1080)], round_=False), (255, 236, 180), .07)
    # почтовые ящики/щиток справа-слева по краям
    sh = rect(1720, 300, 1900, 520); put(sh, (150, 150, 156)); ink(sh, 1.6)
    for k in range(3): put(rect(1740, 320 + k * 64, 1880, 370 + k * 64), (120, 122, 130)); ink(rect(1740, 320 + k * 64, 1880, 370 + k * 64), 1)
    rl = rect(0, 640, 120, 660); put(rl, (60, 50, 44)); ink(rl, 1)                     # перила лестницы вниз
    for x in range(10, 120, 26): put(rect(x, 660, x + 6, 880), (60, 50, 44))
    return end()


def dark_bg():
    """почти чёрный фон хука с еле заметным виньетированием."""
    yy, xx = np.mgrid[0:1080, 0:1920].astype(np.float32)
    g = np.clip(1 - np.sqrt((xx - 960) ** 2 + (yy - 520) ** 2) / 1100, 0, 1)[..., None] ** 2
    return np.array([8, 10, 16], np.float32) + g * np.array([22, 26, 40], np.float32)
