"""Персонаж B (зелёное худи, очки, рюкзак). Левая рука (держит лямку) — как на картинке, неподвижна.
Правая рука вырезана из картинки и рисуется кодом цельной линией: рукав худи → манжета-резинка → кулачок."""
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seg import alpha_of, rgba
from rig2 import _capsule, _quad, _pt, ball_hands, place, Part
import rig2

HERE = os.path.dirname(os.path.abspath(__file__))
K, SS, PAD = .475, 2, 300
LINE = (14, 14, 16, 255)
GREEN, GREEN_D, GREEN_L = (91, 137, 91, 255), (71, 105, 80, 255), (108, 156, 104, 255)
SKIN, SKIN_FACE, SKIN_LENS = (224, 148, 98, 255), (218, 147, 95), (229, 176, 139)
OUT = 6
S0 = (1165, 860)                     # плечо правой руки
LU, LF = 312, 292                    # плечо→локоть, локоть→запястье (рукав до манжеты)
RU0, RU1, RF0, RF1 = 50, 46, 46, 50  # худи: рукав к манжете чуть шире
CUT = [(1152, 760), (1150, 800), (1137, 890), (1143, 1000), (1148, 1100), (1155, 1180), (1166, 1240),
       (1178, 1320), (1172, 1380), (1166, 1420), (1158, 1450), (1154, 1470), (1154, 1760)]
FACE_BOX = (790, 420, 1090, 650)
EYES = [(812, 902), (984, 1070)]       # x-диапазоны глаз за стёклами
EYE_Y = (434, 494)
MOUTH_C, MOUTH_W = (944, 592), 1.18


def build_body():
    im = Image.open(os.path.join(HERE, "srcB", "ref.jpg")).convert("RGB")
    al = alpha_of(im)
    # стираем правую руку: всё правее линии CUT (сама линия остаётся контуром туловища)
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).polygon([(x + 9, y) for x, y in CUT] + [(1792, 1760), (1792, 700), (1160, 700)], fill=255)
    al = al.copy(); al[np.asarray(m) > 0] = 0
    body = rgba(im, al)
    return im, al, body


def face_variants(im, al):
    x0, y0, x1, y1 = FACE_BOX
    base = im.crop(FACE_BOX); out = {}
    o = lambda x, y: (x - x0, y - y0)
    for eyes in ("open", "half", "closed"):
        for mouth in ("closed", "slight", "half", "A", "O"):
            fi = base.copy(); d = ImageDraw.Draw(fi)
            for ex0, ex1 in EYES:
                if eyes == "closed":
                    d.ellipse([*o(ex0, EYE_Y[0]), *o(ex1, EYE_Y[1])], fill=SKIN_LENS)
                    d.arc([*o(ex0 + 4, 452), *o(ex1 - 4, 488)], 15, 165, fill=LINE, width=5)
                elif eyes == "half":
                    d.chord([*o(ex0, EYE_Y[0] - 4), *o(ex1, 510)], 180, 360, fill=SKIN_LENS)
                    d.line([*o(ex0 + 4, 466), *o(ex1 - 4, 466)], fill=LINE, width=5)
            if mouth != "closed":
                d.rectangle([*o(872, 578), *o(1016, 630)], fill=SKIN_FACE)
                w, h = {"slight": (92, 9), "half": (96, 18), "A": (100, 30), "O": (54, 34)}[mouth]
                w, h = w * MOUTH_W, h * MOUTH_W
                cx, ty = MOUTH_C
                box = [*o(cx - w / 2, ty - (4 if mouth != "O" else 10)), *o(cx + w / 2, ty + h)]
                if mouth == "O":
                    d.ellipse(box, fill=(70, 28, 30), outline=LINE, width=5)
                else:
                    bx0, by0, bx1, by1 = box
                    d.chord([bx0, by0 - h, bx1, by1], 0, 180, fill=(70, 28, 30), outline=LINE, width=5)
                    d.line([bx0, by0, bx1, by0], fill=LINE, width=5)
                    if h >= 18:
                        d.rectangle([bx0 + 14, by0 + 2, bx1 - 14, by0 + 8], fill=(250, 250, 250))
                        d.chord([bx0 + 22, by1 - h * .55, bx1 - 22, by1 + h * .25], 180, 360, fill=(196, 88, 92))
                        d.chord([bx0, by0 - h, bx1, by1], 0, 180, outline=LINE, width=5)
            p = fi.convert("RGBA"); p.putalpha(Image.fromarray(al[y0:y1, x0:x1]))
            out[(eyes, mouth)] = p
    return out


class RigB:
    def __init__(self):
        im, al, body = build_body()
        F = face_variants(im, al)
        k = K
        b = body.resize((round(body.width * k), round(body.height * k)), Image.LANCZOS)
        cv = Image.new("RGBA", (b.width + 2 * round(PAD * k), b.height), (0, 0, 0, 0)); cv.alpha_composite(b, (round(PAD * k), 0))
        self.body = Part(cv, (0, 0)); self.size = cv.size
        self.F = {kk: v.resize((round(v.width * k), round(v.height * k)), Image.LANCZOS) for kk, v in F.items()}

    def arm(self, layer, phi_u, phi_f, hand, phi_h):
        s = K * SS; o = OUT * s
        S = (S0[0] + PAD, S0[1]); E = _pt(S, LU, phi_u); Wr = _pt(E, LF, phi_f)
        sc = lambda p: (p[0] * s, p[1] * s)
        S2, E2, W2 = sc(S), sc(E), sc(Wr)
        Hc = _pt(W2, 10 * s, phi_f)
        rig2.BALL_G = 1.45
        palm, fingers = ball_hands(Hc, phi_f if phi_h is None else phi_h, hand or "relax", "R", s)
        # контуры одним силуэтом
        _capsule(layer, S2, E2, RU0 * s + o, RU1 * s + o, LINE)
        _capsule(layer, E2, W2, RF0 * s + o, RF1 * s + o, LINE)
        for a_, b_, ra, rb in palm + fingers: _capsule(layer, a_, b_, ra * s + o, rb * s + o, LINE)
        # заливки: рукав (плечо + предплечье одного цвета), тень, кисть, манжета-резинка поверх запястья
        _capsule(layer, S2, E2, RU0 * s, RU1 * s, GREEN)
        _capsule(layer, E2, W2, RF0 * s, RF1 * s, GREEN)
        for A, B, ra, rb, ph in ((S2, E2, RU0, RU1, phi_u), (E2, W2, RF0, RF1, phi_f)):
            nx, ny = math.sin(math.radians(ph)), -math.cos(math.radians(ph))     # тень с внутренней стороны
            _capsule(layer, (A[0] + nx * ra * s * .55, A[1] + ny * ra * s * .55), (B[0] + nx * rb * s * .55, B[1] + ny * rb * s * .55),
                     ra * s * .3, rb * s * .3, GREEN_D)
        _capsule(layer, E2, E2, RF0 * s * .98, RF0 * s * .98, GREEN)               # мягкий локоть без шва
        for a_, b_, ra, rb in palm: _capsule(layer, a_, b_, ra * s, rb * s, SKIN)
        for a_, b_, ra, rb in fingers:
            _capsule(layer, a_, b_, ra * s + o * .55, rb * s + o * .55, LINE); _capsule(layer, a_, b_, ra * s, rb * s, SKIN)
        for a_, b_, ra, rb in palm[:1]: _capsule(layer, a_, b_, ra * s * .92, rb * s * .92, SKIN)
        # манжета у запястья
        a = math.radians(phi_f); ux, uy = math.cos(a), math.sin(a); vx, vy = -uy, ux
        cw = (RF1 + 2) * s; t0, t1 = -46 * s, 4 * s
        def box(w, a0, a1):
            return [(W2[0] + ux * a0 + vx * w, W2[1] + uy * a0 + vy * w), (W2[0] + ux * a1 + vx * w, W2[1] + uy * a1 + vy * w),
                    (W2[0] + ux * a1 - vx * w, W2[1] + uy * a1 - vy * w), (W2[0] + ux * a0 - vx * w, W2[1] + uy * a0 - vy * w)]
        _quad(layer, box(cw + o, t0, t1 + o), LINE)
        _quad(layer, box(cw, t0 + o, t1), GREEN)
        # плечо без шва: заливка цвета худи поверх внутренней дуги
        c = S2; r = RU0 * s
        _capsule(layer, (c[0] - r * .35, c[1] + r * .2), (c[0] - r * .35, c[1] + r * .2), r * .92, r * .92, GREEN)

    def frame(self, pose, eyes="open", mouth="closed"):
        W_, H_ = self.size
        cv = Image.new("RGBA", self.size, (0, 0, 0, 0)); cv.alpha_composite(self.body.im)
        cv.alpha_composite(self.F[(eyes, mouth)], (round((FACE_BOX[0] + PAD) * K), round(FACE_BOX[1] * K)))
        layer = np.zeros((H_ * SS, W_ * SS, 4), np.uint8)
        self.arm(layer, *pose["R"])
        cv.alpha_composite(Image.fromarray(cv2.resize(layer, (W_, H_), interpolation=cv2.INTER_AREA), "RGBA"))
        return cv


REST = {"R": (84.5, 86, None, None)}

if __name__ == "__main__":
    r = RigB()
    P = [REST, {"R": (40, 255, "point", 265)}, {"R": (-60, 200, "relax", 210)}, {"R": (25, -40, "palm", -55)},
         {"R": (78, 215, "palm", 240)}, {"R": (15, -5, "palm", -10)}]
    ims = []
    for p in P:
        fr = r.frame(p, "closed" if p is P[2] else "open", "A" if p is P[1] else "closed")
        bg = Image.new("RGBA", fr.size, (205, 225, 240, 255)); bg.alpha_composite(fr); ims.append(bg.convert("RGB").crop((150, 0, fr.width - 50, 820)))
    o = Image.new("RGB", (ims[0].width * 3, 820 * 2))
    for i, im in enumerate(ims): o.paste(im, (ims[0].width * (i % 3), 820 * (i // 3)))
    o.resize((o.width * 2 // 3, o.height * 2 // 3)).save("/tmp/rigB.jpg"); print("ok")
