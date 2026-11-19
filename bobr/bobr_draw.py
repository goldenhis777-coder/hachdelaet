"""Бобр кодом по точкам позы владельца (кадр 742x1240): все формы — сглаженные кривые (Чайкин),
каждая часть отдельно с шарниром. Рисует: хвост, ботинки, джинсы, рубашку (клетка), футболку, лапы, голову,
уши, шапку (вязка + помпон), морду, нос, глаза, брови, резцы, усы, улыбку.
    python3 bobr_draw.py still out.png | demo out.mp4"""
import math, os, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw

S = 2; W0, H0 = 742, 1240
C = dict(fur=(150, 90, 52), furd=(112, 64, 34), furl=(176, 112, 70), tan=(214, 160, 118), tand=(190, 136, 98), nose=(66, 34, 28),
         red=(216, 44, 40), redd=(160, 28, 26), blk=(30, 20, 20), tee=(252, 252, 250), jean=(54, 102, 158), jeand=(38, 76, 122),
         shoe=(102, 60, 36), tail=(124, 78, 46), ink=(28, 22, 20), wh=(255, 255, 255), iris=(128, 72, 36))
INK = 6


def chaikin(pts, n=3, closed=True):
    p = [tuple(map(float, q)) for q in pts]
    for _ in range(n):
        q = []; m = len(p)
        for i in range(m if closed else m - 1):
            a, b = p[i], p[(i + 1) % m]
            q += [(a[0] * .75 + b[0] * .25, a[1] * .75 + b[1] * .25), (a[0] * .25 + b[0] * .75, a[1] * .25 + b[1] * .75)]
        p = q if closed else [p[0]] + q + [p[-1]]
    return p


def rot(pts, ang, piv, dx=0., dy=0.):
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang)); px, py = piv
    return [(px + (x - px) * c - (y - py) * s + dx, py + (x - px) * s + (y - py) * c + dy) for x, y in pts]


def ell(cx, cy, rx, ry, n=48, a0=0, a1=360):
    return [(cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n, endpoint=False)]


# ---- формы (точки сняты с картинки владельца) ----
TAIL = rot(ell(628, 900, 76, 168, 64), 20, (628, 900))   # целиком в кадре
SHOE_L = rot(ell(126, 1198, 128, 44), -4, (126, 1198)); SHOE_R = rot(ell(468, 1204, 134, 42), 3, (468, 1204))
JEANS = chaikin([(96, 1000), (562, 1004), (566, 1100), (560, 1190), (372, 1196), (350, 1092), (290, 1080), (262, 1176), (90, 1160), (80, 1080)], 2)
SHIRT = chaikin([(150, 628), (250, 690), (330, 712), (430, 660), (548, 620), (604, 700), (618, 860), (612, 1000), (570, 1040), (360, 1052),
                 (196, 1040), (70, 1020), (36, 940), (40, 800), (80, 690)], 2)
TEE = [(188, 690), (258, 708), (330, 712), (360, 690), (356, 860), (354, 1012), (186, 1006), (190, 860)]
COLL_L = chaikin([(132, 628), (236, 690), (214, 748), (176, 700), (148, 690)], 1)
COLL_R = chaikin([(362, 694), (460, 640), (476, 700), (420, 712), (386, 740)], 1)
SLEEVE_L = chaikin([(84, 690), (150, 650), (196, 700), (184, 900), (150, 950), (64, 940), (40, 860), (52, 760)], 2)
CUFF_L = chaikin([(52, 900), (156, 906), (154, 952), (54, 944)], 1)
HAND_L = chaikin([(46, 930), (122, 930), (130, 990), (100, 1016), (70, 1012), (44, 984)], 2)
SLEEVE_R = chaikin([(540, 640), (600, 690), (630, 800), (630, 890), (604, 944), (512, 952), (500, 880), (512, 780), (500, 700)], 2)
CUFF_R = chaikin([(498, 906), (614, 912), (612, 956), (500, 952)], 1)
HAND_R = chaikin([(478, 944), (560, 930), (604, 954), (600, 1000), (548, 1016), (490, 1004)], 2)
EAR_L = ell(130, 268, 34, 38); EAR_R = ell(532, 252, 36, 40)
HEAD = chaikin([(160, 250), (330, 236), (510, 244), (580, 320), (612, 430), (606, 540), (590, 572), (560, 610), (480, 690), (330, 728),
                (210, 706), (130, 650), (80, 590), (52, 548), (50, 460), (70, 360), (112, 290)], 3)
TUFT_L = [(52, 470), (36, 520), (58, 512), (46, 566), (72, 548), (70, 600)]
TUFT_R = [(606, 440), (620, 500), (604, 500), (614, 560), (594, 548)]
MUZZLE = chaikin([(150, 430), (230, 404), (330, 420), (440, 410), (510, 450), (500, 520), (420, 560), (330, 560), (250, 580), (170, 550), (140, 490)], 3)
NOSE = chaikin([(190, 360), (260, 334), (340, 350), (366, 400), (340, 440), (280, 456), (220, 446), (186, 410)], 3)
HAT = chaikin([(150, 268), (150, 190), (190, 140), (260, 90), (340, 62), (420, 70), (480, 120), (504, 190), (504, 268)], 3)
BAND = chaikin([(146, 198), (300, 172), (506, 192), (510, 268), (300, 252), (148, 276)], 2)
POM = ell(456, 58, 56, 52)
TEETH = [chaikin([(210, 516), (258, 516), (258, 600), (214, 604), (210, 560)], 2), chaikin([(258, 516), (308, 516), (306, 560), (304, 602), (258, 600)], 2)]
EYES = [(190, 340, 44, 44), (396, 345, 46, 48)]
HAIR = [(206, 262), (222, 232), (238, 262), (256, 226), (272, 262), (292, 230), (306, 262), (326, 236), (338, 264)]
PIV = dict(head=(330, 690), la=(150, 680), ra=(548, 680), tail=(600, 920))
import json as _json
HT = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "headtail.json")))   # голова/лицо/хвост с позы владельца


class Cv:
    def __init__(s): s.im = Image.new("RGBA", (W0 * S, H0 * S), (0, 0, 0, 0)); s.d = ImageDraw.Draw(s.im)
    def P(s, pts): return [(x * S, y * S) for x, y in pts]
    def shape(s, pts, col, ink=True, w=INK):
        s.d.polygon(s.P(pts), fill=col + (255,))
        if ink: s.d.line(s.P(pts) + [s.P(pts)[0]], fill=C["ink"] + (255,), width=w * S, joint="curve")
    def line(s, pts, col=None, w=INK): s.d.line(s.P(pts), fill=(col or C["ink"]) + (255,), width=int(w * S), joint="curve")
    def pattern(s, shapes, kind):
        m = Image.new("L", s.im.size, 0); md = ImageDraw.Draw(m)
        for pts in shapes: md.polygon(s.P(pts), fill=255)
        lay = Image.new("RGBA", s.im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        if kind == "plaid":
            st = 58 * S; v1 = Image.new("L", s.im.size, 0); h1 = Image.new("L", s.im.size, 0); dv, dh = ImageDraw.Draw(v1), ImageDraw.Draw(h1)
            for k in range(-1, s.im.width // st + 2): dv.rectangle([k * st + 6 * S, 0, k * st + st // 2 + 6 * S, s.im.height], fill=255)
            for k in range(-1, s.im.height // st + 2): dh.rectangle([0, k * st + 10 * S, s.im.width, k * st + st // 2 + 10 * S], fill=255)
            vv, hh = np.array(v1) > 0, np.array(h1) > 0
            al = np.where(vv & hh, 225, np.where(vv | hh, 120, 0)).astype(np.uint8)
            lay = Image.new("RGBA", s.im.size, C["blk"] + (0,)); lay.putalpha(Image.fromarray(al)); d = ImageDraw.Draw(lay)
        elif kind == "knit":
            for x in range(0, s.im.width, 30 * S):
                for y in range(0, s.im.height, 20 * S): d.line([(x, y), (x + 10 * S, y + 12 * S), (x + 20 * S, y)], fill=C["redd"] + (210,), width=3 * S)
        elif kind == "rib":
            for x in range(0, s.im.width, 14 * S): d.line([(x, 0), (x, s.im.height)], fill=C["redd"] + (200,), width=3 * S)
        lay.putalpha(Image.fromarray(np.minimum(np.array(lay.getchannel("A")), np.array(m)))); s.im.alpha_composite(lay)
    def outline(s, shapes, w=INK):
        for pts in shapes: s.d.line(s.P(pts) + [s.P(pts)[0]], fill=C["ink"] + (255,), width=w * S, joint="curve")
    def done(s, scale=1.): return s.im.resize((int(W0 * scale), int(H0 * scale)), Image.LANCZOS)


_HEAD = {}


def head_layer():
    """голова 1:1 с референса: та же шапка, уши, глаза, нос, резцы; челюсть (резцы) отдельно для рта."""
    if _HEAD: return _HEAD
    import cv2
    v4 = np.array(Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "bobr_v4.png")).convert("RGBA"))
    a = v4[..., 3]; H_, W_ = a.shape; yy = np.arange(H_)[:, None] * np.ones((1, W_))
    def pm(pts):
        m = np.zeros((H_, W_), np.uint8); cv2.fillPoly(m, [np.array(pts, np.int32)], 255); return m > 0
    top = (a > 0) & pm([(20, 600), (20, 160), (200, 0), (440, 0), (580, 30), (640, 220), (640, 560), (20, 560)]) & (yy < 585)
    chin = pm([(60, 560), (110, 610), (170, 664), (240, 710), (330, 740), (420, 718), (500, 678), (560, 618), (596, 560), (596, 540), (60, 540)])
    m = ((top | chin) & (a > 0)).astype(np.uint8) * 255
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    teeth = pm([(205, 512), (318, 512), (318, 612), (205, 612)]) & (v4[..., :3].min(axis=2) > 200) & (m > 0)
    teeth = cv2.dilate(teeth.astype(np.uint8) * 255, np.ones((5, 5), np.uint8)) > 0
    base = v4.copy(); base[..., 3] = m
    rgb = cv2.inpaint(np.ascontiguousarray(base[..., :3]), teeth.astype(np.uint8) * 255, 5, cv2.INPAINT_TELEA); base[..., :3] = rgb
    th = v4.copy(); th[..., 3] = np.where(teeth & (m > 0), v4[..., 3], 0)
    core = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    edge = cv2.morphologyEx(core, cv2.MORPH_GRADIENT, np.ones((7, 7), np.uint8)) > 0  # контур по голове, усы остаются тонкими
    base[edge] = (28, 22, 20, 255)
    _HEAD.update(head=Image.fromarray(base, "RGBA"), teeth=Image.fromarray(th, "RGBA"))
    return _HEAD


def draw(t=0., talk=0., blink=0., head=0., la=0., ra=0., breath=0., scale=1.):
    v = Cv(); dy = -breath
    ta = 2.0 * math.sin(t * 1.1)
    for pts in [TAIL]:
        tail = rot(pts, ta, PIV["tail"]); v.shape(tail, C["tail"])
        m = Image.new("L", v.im.size, 0); ImageDraw.Draw(m).polygon(v.P(tail), fill=255)
        lay = Image.new("RGBA", v.im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for k in range(1, 6): d.line(v.P(rot([(600 + k * 26, 680), (590 + k * 26, 1060)], ta, PIV["tail"])), fill=C["furd"] + (255,), width=3 * S)
        for k in range(1, 8): d.line(v.P(rot([(560, 660 + k * 52), (742, 680 + k * 48)], ta, PIV["tail"])), fill=C["furd"] + (255,), width=3 * S)
        lay.putalpha(Image.fromarray(np.minimum(np.array(lay.getchannel("A")), np.array(m)))); v.im.alpha_composite(lay); v.outline([tail])
    v.shape(SHOE_L, C["shoe"]); v.shape(SHOE_R, C["shoe"])
    v.shape(JEANS, C["jean"]); v.line([(300, 1004), (300, 1070)], C["jeand"], 4); v.line([(236, 1004), (232, 1040)], C["jeand"], 3)
    sh = rot(SHIRT, 0, (0, 0), 0, dy)
    v.shape(sh, C["red"]); v.pattern([sh], "plaid"); v.outline([sh])
    v.shape(rot(TEE, 0, (0, 0), 0, dy), C["tee"])
    v.line(rot([(194, 700), (190, 1040)], 0, (0, 0), 0, dy), w=6); v.line(rot([(358, 700), (354, 1050)], 0, (0, 0), 0, dy), w=6)
    for pts in (COLL_L, COLL_R): q = rot(pts, 0, (0, 0), 0, dy); v.shape(q, C["red"]); v.pattern([q], "plaid"); v.outline([q])
    for sl, cuff, hand, ang, piv in ((SLEEVE_L, CUFF_L, HAND_L, la, PIV["la"]), (SLEEVE_R, CUFF_R, HAND_R, ra, PIV["ra"])):
        h = rot(hand, ang, piv, 0, dy); v.shape(h, C["fur"])
        q = rot(sl, ang, piv, 0, dy); v.shape(q, C["red"]); v.pattern([q], "plaid"); v.outline([q])
        cf = rot(cuff, ang, piv, 0, dy); v.shape(cf, C["redd"])
    # голова 1:1 с референса, отдельным слоем; рот/моргание поверх, потом поворот целиком
    HL = head_layer(); hl = Image.new("RGBA", (W0, H0), (0, 0, 0, 0)); hl.alpha_composite(HL["head"]); hd = ImageDraw.Draw(hl)
    j = 22 * talk
    if j > .5:
        hd.ellipse([210, 500, 316, 530 + j * 1.8], fill=(100, 30, 34, 255), outline=C["ink"] + (255,), width=4)
        hd.ellipse([238, 516 + j * .9, 290, 528 + j * 1.5], fill=(214, 92, 98, 255))
    hl.alpha_composite(HL["teeth"].transform(HL["teeth"].size, Image.AFFINE, (1, 0, 0, 0, 1, -j * .7)))
    if blink > 0:
        for (x, y, rx, ry) in ((192, 338, 46, 44), (396, 342, 44, 46)):
            top = y - ry - 4; bot = top + (2 * ry + 8) * blink
            hd.rounded_rectangle([x - rx - 6, top, x + rx + 6, bot], 20, fill=C["fur"] + (255,)); hd.line([(x - rx - 2, bot), (x + rx + 2, bot)], fill=C["ink"] + (255,), width=5)
    hl = hl.resize((W0 * S, H0 * S), Image.LANCZOS)
    px, py = PIV["head"]
    hl = hl.rotate(-head, Image.BICUBIC, center=(px * S, py * S), translate=(0, dy * 1.4 * S))
    v.im.alpha_composite(hl)
    return v.done(scale)


def demo(out, secs=6, fps=30):
    W, H = 1280, 720
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    rng = np.random.default_rng(3); env = np.convolve(rng.random(secs * fps + 20), np.ones(4) / 4, "same")
    ease = lambda u: .5 - .5 * math.cos(math.pi * max(0, min(1, u)))
    k = 680 / H0
    for i in range(secs * fps):
        t = i / fps; talk = env[i] * (1 if (t % 3) < 2.4 else 0)
        bl = max(0., 1 - abs(t - 1.8) / .09) + max(0., 1 - abs(t - 4.6) / .09)
        ra = 26 * ease((t - 2.6) / .5) * (1 - ease((t - 4.0) / .5))
        im = draw(t, talk, min(1, bl), 1.2 * math.sin(t * .9), 1.2 * math.sin(t * .8), ra, 3 * math.sin(t * 1.8), scale=k)
        bg = Image.new("RGB", (W, H), (236, 226, 200)); bg.paste(im, (W // 2 - im.width // 2, 30), im)
        p.stdin.write(np.asarray(bg).tobytes())
    p.stdin.close(); p.wait(); print(out)


if __name__ == "__main__":
    if sys.argv[1] == "still": draw().save(sys.argv[2]); print(sys.argv[2])
    else: demo(sys.argv[2])
