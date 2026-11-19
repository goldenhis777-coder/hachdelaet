"""Фон «кабинет Мэда» (bg_study) — его ждут pfilm_cars / pfilm_cars_full (байты, правила, финал).
Исходный модуль не был закоммичен; это восстановленная версия в том же рисованном стиле (paint2d)."""
import numpy as np
import paint2d as p
from paint2d import full, lin, mask_poly, mask_ell, put, ink, begin, end


def rect(x0, y0, x1, y1): return mask_poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], round_=False)


def bg_study():
    begin(77)
    put(full(np.ones((p.H, p.W))), lin((58, 74, 96), (36, 46, 64), 0, 0, 0, 820))        # стена, вечер
    for x in range(0, 1920, 120): put(rect(x, 0, x + 2, 820), (70, 88, 112), .35)        # обои-полоски
    # окно с городом справа
    m = rect(1180, 120, 1760, 640); put(m, lin((24, 34, 74), (92, 70, 120), 0, 120, 0, 640)); ink(m, 2)
    rng = np.random.default_rng(5)
    for k in range(8):
        x0 = 1190 + k * 70; h = 120 + (k * 61) % 200
        put(rect(x0, 640 - h, x0 + 62, 640), (18, 20, 40))
        for wy in range(650 - h, 630, 22):
            for wx in range(x0 + 8, x0 + 54, 14):
                if rng.random() < .3: put(rect(wx, wy, wx + 7, wy + 9), (250, 204, 120))
    for q in ((1164, 104, 1776, 134), (1164, 626, 1776, 656), (1164, 104, 1194, 656), (1746, 104, 1776, 656), (1455, 104, 1485, 656)):
        mm = rect(*q); put(mm, (226, 222, 212)); ink(mm, 1.2)
    # полка с книгами и копилкой слева
    sh = rect(120, 300, 620, 322); put(sh, (120, 86, 60)); ink(sh, 1.4)
    x = 140
    for k in range(11):
        w = 26 + (k * 7) % 18; h = 110 + (k * 23) % 60; c = ((180, 70, 60), (60, 120, 170), (210, 170, 70), (80, 140, 90))[k % 4]
        b = rect(x, 300 - h, x + w, 300); put(b, c); ink(b, 1); x += w + 4
    pig = mask_ell(560, 262, 46, 36); put(pig, (236, 150, 170)); ink(pig, 1.4)
    # пол и стол
    put(rect(0, 820, 1920, 1080), lin((92, 70, 56), (60, 46, 38), 0, 820, 0, 1080))
    tb = rect(-20, 860, 1940, 900); put(tb, (150, 108, 74)); ink(tb, 1.6)
    put(rect(-20, 900, 1940, 1080), (110, 80, 56))
    # тёплая лампа слева
    put(rect(300, 560, 306, 860), (40, 40, 44)); lp = mask_poly([(240, 560), (366, 560), (340, 500), (266, 500)], round_=False); put(lp, (230, 180, 90)); ink(lp, 1.2)
    put(mask_poly([(250, 560), (356, 560), (700, 900), (-100, 900)], round_=False), (255, 220, 150), .08)
    return end()
