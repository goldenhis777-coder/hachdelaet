"""Узнаваемые машины (вид сбоку, нос справа) в стиле paint2d: Coolray, Tiggo 7 Pro Max, Granta. Без логотипов.
Канон: колёса на линии y=1000, длина ~1100 px. layer(model, color) -> RGBA 1920x1080.
"""
import math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import paint2d as p
from paint2d import full, lin, mask_poly, mask_ell, put, shade, ink, strokes, blur_noise, begin, end

BLACK, GLASS0, GLASS1, TYRE, RIM = (30, 32, 36), (70, 92, 116), (26, 32, 42), (26, 26, 28), (178, 182, 190)


def wheel(cx, cy, r, spokes=5, rim=RIM):
    put(mask_ell(cx, cy, r, r), TYRE); ink(mask_ell(cx, cy, r, r), 1.6)
    put(mask_ell(cx, cy, r * .66, r * .66), rim)
    for k in range(spokes):
        a = math.radians(k * 360 / spokes - 90)
        for da in (-.13, .13):
            pass
        put(mask_poly([(cx + r * .12 * math.cos(a + 1.5), cy + r * .12 * math.sin(a + 1.5)), (cx + r * .62 * math.cos(a + .14), cy + r * .62 * math.sin(a + .14)),
                       (cx + r * .62 * math.cos(a - .14), cy + r * .62 * math.sin(a - .14)), (cx + r * .12 * math.cos(a - 1.5), cy + r * .12 * math.sin(a - 1.5))], round_=False), (110, 114, 122))
    put(mask_ell(cx, cy, r * .16, r * .16), (70, 72, 78)); ink(mask_ell(cx, cy, r * .66, r * .66), 1.2)


def arch(cx, cy, r, col=BLACK):
    pts = [(cx + (r + 22) * math.cos(math.radians(a)), cy + (r + 22) * math.sin(math.radians(a))) for a in range(180, 361, 10)]
    put(mask_poly(pts + [(cx + r + 22, cy + 10), (cx - r - 22, cy + 10)], round_=False), col)


def shadow(x0, x1): put(mask_ell((x0 + x1) / 2, 1000 + 88, (x1 - x0) / 2 + 30, 22), (0, 0, 0), .28)


def coolray(c1, c2):
    shadow(410, 1536)
    body = mask_poly([(430, 960), (410, 900), (418, 800), (462, 700), (548, 650), (960, 636), (1180, 770), (1420, 794), (1512, 820), (1536, 870), (1536, 925), (1520, 960)])
    put(body, lin(c1, c2, 0, 640, 0, 960)); shade(body, lin((.1,), (-.12,), 400, 0, 1540, 0), 1.); ink(body, 2.4)
    put(mask_poly([(466, 698), (548, 648), (962, 634), (976, 654), (552, 670), (474, 712)]), BLACK)  # чёрная «парящая» крыша
    dlo = mask_poly([(500, 712), (556, 680), (950, 668), (1150, 782), (500, 796)]); put(dlo, lin(GLASS0, GLASS1, 0, 670, 0, 796)); ink(dlo, 1.6)
    put(mask_poly([(470, 712), (520, 700), (520, 796), (470, 796)], round_=False), BLACK)  # чёрная стойка C
    put(mask_poly([(800, 672), (820, 672), (826, 796), (806, 796)], round_=False), BLACK)  # стойка B
    put(mask_poly([(620, 690), (690, 684), (600, 788), (556, 790)], round_=False), (220, 230, 240), .3)
    for x in (820, 1112): put(mask_poly([(x, 798), (x + 3, 798), (x + 3, 920), (x, 920)], round_=False), (60, 62, 66), .8)
    for x in (720, 1010): put(mask_poly([(x, 824), (x + 46, 822), (x + 46, 832), (x, 834)], round_=False), (50, 52, 56))
    put(mask_poly([(440, 918), (1520, 918), (1520, 950), (440, 950)], round_=False) * body, BLACK, .9)
    hl = mask_poly([(1420, 800), (1508, 822), (1512, 838), (1424, 818)]); put(hl, (240, 246, 255)); ink(hl, 1)
    put(mask_poly([(1500, 858), (1536, 866), (1536, 905), (1504, 900)]), BLACK)
    put(mask_poly([(412, 800), (470, 798), (470, 816), (412, 818)]), (210, 40, 40)); put(mask_poly([(456, 698), (510, 680), (516, 692), (462, 708)]), BLACK)
    m = mask_poly([(1130, 776), (1176, 772), (1182, 796), (1136, 800)]); put(m, BLACK); ink(m, 1)
    for wx in (650, 1320): arch(wx, 1000, 98)
    for wx in (650, 1320): wheel(wx, 1000, 98)


def tiggo(c1, c2):
    shadow(396, 1548)
    body = mask_poly([(412, 962), (396, 880), (402, 740), (418, 640), (452, 608), (1010, 598), (1196, 750), (1430, 772), (1526, 806), (1546, 870), (1546, 930), (1528, 962)])
    put(body, lin(c1, c2, 0, 600, 0, 962)); shade(body, lin((.1,), (-.12,), 400, 0, 1540, 0), 1.); ink(body, 2.4)
    for x in (520, 960): put(mask_poly([(x, 594), (x + 14, 594), (x + 14, 606), (x, 606)], round_=False), (60, 62, 66))
    rl = mask_poly([(490, 582), (1000, 576), (1002, 588), (490, 594)], round_=False); put(rl, (176, 180, 188)); ink(rl, 1)
    dlo = mask_poly([(440, 656), (462, 626), (1000, 616), (1170, 760), (440, 772)]); put(dlo, lin(GLASS0, GLASS1, 0, 620, 0, 772)); ink(dlo, 1.6)
    for x in (700, 930): put(mask_poly([(x, 620), (x + 18, 620), (x + 18, 772), (x, 772)], round_=False), BLACK)
    put(mask_poly([(438, 774), (1176, 762), (1180, 772), (438, 784)], round_=False), (214, 218, 224))
    put(mask_poly([(560, 646), (630, 638), (556, 764), (516, 764)], round_=False), (220, 230, 240), .3)
    for x in (712, 944, 1190): put(mask_poly([(x, 786), (x + 3, 786), (x + 3, 930), (x, 930)], round_=False), (60, 62, 66), .8)
    for x in (620, 850, 1090): put(mask_poly([(x, 810), (x + 46, 808), (x + 46, 818), (x, 820)], round_=False), (196, 200, 208))
    put(mask_poly([(430, 924), (1530, 924), (1530, 956), (430, 956)], round_=False) * body, BLACK, .85)
    g = mask_poly([(1490, 820), (1546, 830), (1550, 905), (1494, 905)]); put(g, (60, 62, 68)); ink(g, 1.2)
    for y in range(830, 900, 11): put(mask_poly([(1494, y), (1548, y + 2), (1548, y + 5), (1494, y + 3)], round_=False), (212, 216, 224))
    hl = mask_poly([(1432, 778), (1516, 792), (1520, 812), (1436, 802)]); put(hl, (240, 246, 255)); ink(hl, 1)
    put(mask_poly([(398, 740), (440, 740), (440, 790), (398, 790)]), (210, 40, 40))
    m = mask_poly([(1146, 762), (1192, 758), (1198, 782), (1152, 786)]); put(m, (60, 62, 68)); ink(m, 1)
    for wx in (660, 1330): arch(wx, 1000, 104)
    for wx in (660, 1330): wheel(wx, 1000, 104, 6)


def granta(c1, c2):
    shadow(420, 1470)
    body = mask_poly([(432, 955), (420, 880), (440, 830), (560, 818), (700, 702), (960, 696), (1110, 800), (1380, 820), (1460, 848), (1472, 920), (1452, 955)])
    put(body, lin(c1, c2, 0, 700, 0, 955)); shade(body, lin((.08,), (-.1,), 420, 0, 1470, 0), 1.); ink(body, 2.2)
    dlo = mask_poly([(590, 812), (712, 712), (950, 706), (1080, 804)]); put(dlo, lin(GLASS0, GLASS1, 0, 710, 0, 810)); ink(dlo, 1.6)
    put(mask_poly([(820, 708), (838, 708), (842, 806), (824, 806)], round_=False), (60, 62, 66))
    for x in (840, 1090): put(mask_poly([(x, 810), (x + 3, 810), (x + 3, 930), (x, 930)], round_=False), (60, 62, 66), .8)
    put(mask_poly([(1384, 826), (1454, 846), (1456, 864), (1388, 846)]), (236, 236, 226)); put(mask_poly([(424, 840), (470, 838), (470, 864), (424, 866)]), (200, 50, 40))
    put(mask_poly([(436, 920), (1466, 920), (1466, 940), (436, 940)], round_=False) * body, (70, 72, 76), .8)
    for wx in (615, 1275): arch(wx, 1000, 78, (40, 40, 44))
    for wx in (615, 1275): wheel(wx, 1000, 78, 4, (150, 154, 160))


MODELS = {"coolray": coolray, "tiggo": tiggo, "granta": granta}
COLORS = {"white": ((240, 240, 238), (196, 198, 202)), "grey": ((140, 144, 150), (98, 102, 108)), "blue": ((64, 100, 156), (44, 72, 116)),
          "beige": ((206, 194, 164), (164, 152, 126)), "red": ((196, 46, 40), (142, 30, 28))}


def layer(model, color):
    c1, c2 = COLORS[color]; begin(500 + len(model) * 7 + len(color)); MODELS[model](c1, c2); return end()
