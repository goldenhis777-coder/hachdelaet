"""Марионетка v2: руки рисуются кодом одной цельной «трубкой» (рукав → закатанная манжета → предплечье),
общий контур на всю руку — сустав никогда не «отрывается». Кисти — картинки из листа, крепятся к запястью."""
import math, os, sys
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import build, Part, place, scale, FACE_BOX

K, SS = .475, 2                         # масштаб тела и суперсэмплинг для гладких краёв
MID = 1765
LINE = (14, 16, 32, 255)
SHIRT = (70, 106, 154, 255)
SLEEVE, SLEEVE_D, CUFF = (70, 107, 157, 255), (58, 92, 140, 255), (78, 117, 168, 255)
SKIN, SKIN_D = (243, 170, 130, 255), (222, 150, 116, 255)
OUT = 6                                  # толщина контура (в координатах тела)

# геометрия руки (координаты тела 1792x2400)
SHOULDER = {"L": (606, 748), "R": (MID - 606, 748)}
LU, LF = 392, 212                        # плечо→локоть, локоть→запястье
RU0, RU1, RF0, RF1 = 66, 56, 42, 36      # радиусы: у плеча, у локтя, предплечье у локтя, у запястья


def _capsule(img, a, b, ra, rb, col):
    """Трапеция с круглыми концами от a к b."""
    ax, ay = a; bx, by = b
    dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    pts = np.array([(ax + nx * ra, ay + ny * ra), (bx + nx * rb, by + ny * rb),
                    (bx - nx * rb, by - ny * rb), (ax - nx * ra, ay - ny * ra)], np.float32)
    cv2.fillPoly(img, [np.round(pts * 4).astype(np.int32)], col, cv2.LINE_AA, shift=2)
    cv2.circle(img, (round(ax * 4), round(ay * 4)), round(ra * 4), col, -1, cv2.LINE_AA, shift=2)
    cv2.circle(img, (round(bx * 4), round(by * 4)), round(rb * 4), col, -1, cv2.LINE_AA, shift=2)


def _quad(img, pts, col):
    cv2.fillPoly(img, [np.round(np.array(pts, np.float32) * 4).astype(np.int32)], col, cv2.LINE_AA, shift=2)


def _pt(p, d, ang):
    a = math.radians(ang); return (p[0] + d * math.cos(a), p[1] + d * math.sin(a))


def hand_shapes(W, phi, kind, side, s):
    """Кисть из простых фигур в системе запястья: x — вдоль кисти, y — поперёк (большой палец к телу).
    Возвращает (palm, fingers): palm — капсулы ладони, fingers — капсулы пальцев (рисуются по одному)."""
    a = math.radians(phi); ux, uy = math.cos(a), math.sin(a)
    sg = -1 if side == "R" else 1                       # сторона большого пальца
    vx, vy = -uy * sg, ux * sg
    g = 1.3
    P = lambda x, y: (W[0] + (ux * x + vx * y) * s * g, W[1] + (uy * x + vy * y) * s * g)
    palm, fingers = [], []
    if kind in ("palm", "relax"):
        palm.append((P(12, 0), P(44, 0), 30, 29))
        spread = 9 if kind == "palm" else 1.5
        L = 50 if kind == "palm" else 44
        for i, y in enumerate((-21, -7, 7, 20)):
            ln = L * (.82, 1., .96, .8)[i]
            ang = math.radians((i - 1.5) * spread)
            x0, y0 = 60, y
            fingers.append((P(x0, y0), P(x0 + ln * math.cos(ang), y0 + ln * math.sin(ang)), 9, 8))
        th = 55 if kind == "palm" else 25
        tha = math.radians(th)
        fingers.insert(0, (P(26, 26), P(26 + 40 * math.cos(tha), 26 + 40 * math.sin(tha)), 10.5, 9))
    elif kind in ("fist", "point", "thumb"):
        palm.append((P(18, 0), P(44, 0), 33, 33))
        if kind == "point":
            fingers.append((P(52, -18), P(112, -24), 10, 9))
        if kind == "thumb":       # большой палец всегда вверх по экрану
            c = P(30, 0)
            fingers.append(((c[0], c[1] - 20 * s * g), (c[0], c[1] - 72 * s * g), 11, 10))
        else:
            fingers.append((P(28, 24), P(56, 18), 10.5, 9.5))
        for y in ((-6, 6, 18) if kind == "point" else (-18, -6, 6, 18)):
            fingers.append((P(56, y), P(64, y), 8.5, 8.5))
    palm = [(a, b, ra * g, rb * g) for a, b, ra, rb in palm]
    fingers = [(a, b, ra * g, rb * g) for a, b, ra, rb in fingers]
    return palm, fingers


BALL_G = 1.0


def ball_hands(W, phi, kind, side, s):
    """Маленькая кисть-«шарик», как у человечка конкурента: круг + большой палец (+ указательный)."""
    a = math.radians(phi); ux, uy = math.cos(a), math.sin(a)
    sg = -1 if side == "R" else 1; vx, vy = -uy * sg, ux * sg
    g = BALL_G; s = s * g
    P = lambda x, y: (W[0] + (ux * x + vx * y) * s, W[1] + (uy * x + vy * y) * s)
    palm = [(P(26, 0), P(30, 0), 33, 33)]
    fingers = []
    if kind == "point":
        fingers.append((P(44, -10), P(92, -12), 10, 9))
    elif kind == "thumb":
        c = P(28, 0); fingers.append(((c[0], c[1] - 22 * s), (c[0], c[1] - 66 * s), 11, 10))
    elif kind == "palm":
        fingers.append((P(30, 26), P(52, 44), 10, 9))
    else:
        fingers.append((P(24, 24), P(40, 30), 10, 9))
    palm = [(a, b, ra * g, rb * g) for a, b, ra, rb in palm]
    fingers = [(a, b, ra * g, rb * g) for a, b, ra, rb in fingers]
    return palm, fingers


class Rig2:
    def __init__(self, thin=False, ball=False):
        self.thin = thin; self.ball = ball or thin
        P = build()
        k = K
        self.body = P["body"].scaled(k)
        self.F = {kk: scale(v, k) for kk, v in P["F"].items()}
        HS = {"palm": .92, "fist": .86, "relax": .84, "point": .95, "thumb": .95, "phone": .9}
        H = {n: p.scaled(k * HS.get(n, 1.)) for n, p in P["H"].items()}
        self.H = {"R": H, "L": {n: p.mirrored() for n, p in H.items()}}
        self.size = self.body.im.size
        self.radii = (36, 31, 24, 21) if thin else (RU0, RU1, RF0, RF1)
        global BALL_G; BALL_G = 1.0 if thin else 1.45
        self.shoulder = {"L": (614, 720), "R": (MID - 614, 720)} if thin else SHOULDER
        # поля по бокам, чтобы разведённые руки не обрезались
        self.pad = PAD = 300
        b = Image.new("RGBA", (self.size[0] + 2 * round(PAD * K), self.size[1]), (0, 0, 0, 0))
        b.alpha_composite(self.body.im, (round(PAD * K), 0))
        # срезаем «уголки жилетки» над плечом — плечо формирует круглый верх рукава
        a = np.asarray(b).copy(); hh, ww = a.shape[:2]
        yy, xx = np.mgrid[:hh, :ww]
        for side in "LR":
            sx, sy = self.shoulder[side]; cx, cy = (sx + PAD) * K, sy * K; r = self.radii[0] * K
            out = side == "L"
            m = (yy < cy) & (np.hypot(xx - cx, yy - cy) > r - 1) & ((xx < cx + 4) if out else (xx > cx - 4)) & (yy > cy - 3 * r)
            a[m, 3] = 0
        self.body = Part(Image.fromarray(a), (0, 0))
        self.size = self.body.im.size

    def arm_layer(self, layer, side, phi_u, phi_f, watch, hand="relax", phi_h=None):
        s = K * SS
        RU0, RU1, RF0, RF1 = self.radii
        S = self.shoulder[side]; S = (S[0] + self.pad, S[1]); E = _pt(S, LU, phi_u); Wr = _pt(E, LF, phi_f)
        sc = lambda p: (p[0] * s, p[1] * s)
        S2, E2, W2 = sc(S), sc(E), sc(Wr)
        o = OUT * s
        palm, fingers = (ball_hands if self.ball else hand_shapes)(W2, phi_f if phi_h is None else phi_h, hand, side, s)
        # 1) контур всей руки вместе с кистью — одним силуэтом
        _capsule(layer, S2, E2, RU0 * s + o, RU1 * s + o, LINE)
        _capsule(layer, E2, W2, RF0 * s + o, RF1 * s + o, LINE)
        for a_, b_, ra, rb in palm + fingers: _capsule(layer, a_, b_, ra * s + o, rb * s + o, LINE)
        def hand_fill():
            for a_, b_, ra, rb in palm: _capsule(layer, a_, b_, ra * s, rb * s, SKIN)
            for a_, b_, ra, rb in fingers:
                _capsule(layer, a_, b_, ra * s + o * .55, rb * s + o * .55, LINE)
                _capsule(layer, a_, b_, ra * s, rb * s, SKIN)
            for a_, b_, ra, rb in palm[:1]:
                _capsule(layer, a_, b_, ra * s * .92, rb * s * .92, SKIN)
        # 2) заливки. Поднятое предплечье идёт к камере — рисуем его поверх рукава
        sh = 1 if side == "L" else -1
        def fore_fill():
            _capsule(layer, E2, W2, RF0 * s, RF1 * s, SKIN)
            nx, ny = -math.sin(math.radians(phi_f)) * sh, math.cos(math.radians(phi_f)) * sh
            _capsule(layer, (E2[0] + nx * RF0 * s * .55, E2[1] + ny * RF0 * s * .55),
                     (W2[0] + nx * RF1 * s * .55, W2[1] + ny * RF1 * s * .55), RF0 * s * .38, RF1 * s * .3, SKIN_D)
        def sleeve_fill():
            _capsule(layer, S2, E2, RU0 * s, RU1 * s, SLEEVE)
            nx, ny = -math.sin(math.radians(phi_u)) * sh, math.cos(math.radians(phi_u)) * sh
            _capsule(layer, (S2[0] + nx * RU0 * s * .55, S2[1] + ny * RU0 * s * .55 + RU0 * s * .4),
                     (E2[0] + nx * RU1 * s * .55, E2[1] + ny * RU1 * s * .55), RU0 * s * .34, RU1 * s * .32, SLEEVE_D)
        up = math.sin(math.radians(phi_f)) < .2
        if up:
            sleeve_fill()
            _capsule(layer, E2, W2, RF0 * s + o, RF1 * s + o, LINE)   # контур предплечья поверх рукава
            for a_, b_, ra, rb in palm + fingers: _capsule(layer, a_, b_, ra * s + o, rb * s + o, LINE)
            fore_fill(); hand_fill()
        else:
            fore_fill(); hand_fill(); sleeve_fill()
        # 3) закатанная манжета на локте (поверх всего, кроме кисти)
        a = math.radians(phi_u); ux, uy = math.cos(a), math.sin(a); vx, vy = -uy, ux
        cw, c0, c1 = (RU1 + 3) * s, (-22 if self.thin else -30) * s, (16 if self.thin else 24) * s     # полуширина, начало/конец вдоль плеча (от локтя)
        def box(w, t0, t1):
            return [(E2[0] + ux * t0 + vx * w, E2[1] + uy * t0 + vy * w), (E2[0] + ux * t1 + vx * w, E2[1] + uy * t1 + vy * w),
                    (E2[0] + ux * t1 - vx * w, E2[1] + uy * t1 - vy * w), (E2[0] + ux * t0 - vx * w, E2[1] + uy * t0 - vy * w)]
        _quad(layer, box(cw + o, c0 - o, c1 + o), LINE)
        _capsule(layer, _pt(E2, c1, phi_u), _pt(E2, c1, phi_u), cw + o * .3, cw + o * .3, LINE)
        _quad(layer, box(cw, c0, c1), CUFF)
        _capsule(layer, _pt(E2, c1 - 2 * s, phi_u), _pt(E2, c1 - 2 * s, phi_u), cw - o * .6, cw - o * .6, CUFF)
        mid = box(cw, (c0 + c1) / 2 - o / 2, (c0 + c1) / 2 + o / 2)
        _quad(layer, mid, LINE)                                       # складка посередине манжеты
        # 4) часы на правом запястье (если у кисти своих нет)
        if watch:
            Wc = _pt(E2, LF * s * .8, phi_f); b = math.radians(phi_f); ux2, uy2 = math.cos(b), math.sin(b); vx2, vy2 = -uy2, ux2
            w2 = self.radii[3] * s * 1.08
            band = [(Wc[0] + ux2 * -9 * s + vx2 * w2, Wc[1] + uy2 * -9 * s + vy2 * w2), (Wc[0] + ux2 * 9 * s + vx2 * w2, Wc[1] + uy2 * 9 * s + vy2 * w2),
                    (Wc[0] + ux2 * 9 * s - vx2 * w2, Wc[1] + uy2 * 9 * s - vy2 * w2), (Wc[0] + ux2 * -9 * s - vx2 * w2, Wc[1] + uy2 * -9 * s - vy2 * w2)]
            _quad(layer, band, (36, 36, 40, 255))
            fc = (Wc[0] - vx2 * w2 * .55, Wc[1] - vy2 * w2 * .55)
            rr = 12 if self.thin else 17
            _capsule(layer, fc, fc, rr * s, rr * s, (20, 20, 24, 255)); _capsule(layer, fc, fc, (rr - 5) * s, (rr - 5) * s, (64, 66, 74, 255))
        return Wr

    def frame(self, pose, eyes="open", mouth="closed"):
        if self.ball: return self.frame_thin(pose, eyes, mouth)
        return self.frame_img(pose, eyes, mouth)

    def frame_thin(self, pose, eyes="open", mouth="closed"):
        W_, H_ = self.size
        cv = Image.new("RGBA", self.size, (0, 0, 0, 0))
        cv.alpha_composite(self.body.im)
        cv.alpha_composite(self.F[(eyes, mouth)], (round((FACE_BOX[0] + self.pad) * K), round(FACE_BOX[1] * K)))
        for side in "LR":
            phi_u, phi_f, hand, phi_h = pose[side]
            layer = np.zeros((H_ * SS, W_ * SS, 4), np.uint8)
            self.arm_layer(layer, side, phi_u, phi_f, side == "R", hand or "relax", phi_h)
            # плечо без шва: круг цвета рубашки поверх внутренней дуги контура — рукав «вырастает» из рубашки
            sx, sy = self.shoulder[side]; c = ((sx + self.pad) * K * SS, sy * K * SS); r = self.radii[0] * K * SS
            inward = 1 if side == "L" else -1
            _capsule(layer, (c[0] + inward * r * .35, c[1] + r * .25), (c[0] + inward * r * .35, c[1] + r * .25), r * .92, r * .92, SHIRT)
            cv.alpha_composite(Image.fromarray(cv2.resize(layer, (W_, H_), interpolation=cv2.INTER_AREA), "RGBA"))
        return cv

    def frame_img(self, pose, eyes="open", mouth="closed"):
        W_, H_ = self.size
        cv = Image.new("RGBA", self.size, (0, 0, 0, 0))
        cv.alpha_composite(self.body.im)
        f = self.F[(eyes, mouth)]
        cv.alpha_composite(f, (round(FACE_BOX[0] * K), round(FACE_BOX[1] * K)))
        down = lambda a: Image.fromarray(cv2.resize(a, (W_, H_), interpolation=cv2.INTER_AREA), "RGBA")
        for side in "LR":
            phi_u, phi_f, hand, phi_h = pose[side]
            hand = hand or "relax"
            if side == "L" and hand in ("point", "thumb"): hand = "fist"      # у этих кистей нарисованы часы
            ph = phi_f if phi_h is None else phi_h
            d = (ph - phi_f + 180) % 360 - 180
            ph = phi_f + max(-22, min(22, d))                                  # кисть идёт по линии руки
            l1 = np.zeros((H_ * SS, W_ * SS, 4), np.uint8); l2 = np.zeros_like(l1)
            Wr = self.arm_layers(l1, l2, side, phi_u, phi_f, side == "R" and hand not in ("point", "thumb"))
            cv.alpha_composite(down(l1))
            hp = self.H[side][hand]
            place(cv, hp, (Wr[0] * K, Wr[1] * K), hp.axis - ph)
            cv.alpha_composite(down(l2))
        return cv

    def arm_layers(self, l1, l2, side, phi_u, phi_f, watch):
        """l1 — под кистью (контуры, рукав если предплечье поднято), l2 — над кистью (заливка предплечья, манжета, часы)."""
        s = K * SS
        S = SHOULDER[side]; E = _pt(S, LU, phi_u); Wr = _pt(E, LF, phi_f)
        sc = lambda p: (p[0] * s, p[1] * s)
        S2, E2, W2 = sc(S), sc(E), sc(Wr)
        Wf = _pt(W2, -6 * s, phi_f)                 # заливка предплечья кончается чуть до запястья — дальше кисть
        o = OUT * s; sh = 1 if side == "L" else -1
        def fore_outline(img): _capsule(img, E2, W2, RF0 * s + o, RF1 * s + o, LINE)
        def fore_fill(img):
            # без круглого конца у запястья: трапеция + круг у локтя
            ax, ay = E2; bx, by = Wf; L = math.hypot(bx - ax, by - ay) or 1; nx, ny = -(by - ay) / L, (bx - ax) / L
            ra, rb = RF0 * s, RF1 * s
            _quad(img, [(ax + nx * ra, ay + ny * ra), (bx + nx * rb, by + ny * rb), (bx - nx * rb, by - ny * rb), (ax - nx * ra, ay - ny * ra)], SKIN)
            _capsule(img, E2, E2, ra, ra, SKIN)
            mx, my = -math.sin(math.radians(phi_f)) * sh, math.cos(math.radians(phi_f)) * sh
            _quad(img, [(ax + mx * ra * .3, ay + my * ra * .3), (bx + mx * rb * .3, by + my * rb * .3),
                        (bx + mx * rb * .85, by + my * rb * .85), (ax + mx * ra * .85, ay + my * ra * .85)], SKIN_D)
        def sleeve_outline(img): _capsule(img, S2, E2, RU0 * s + o, RU1 * s + o, LINE)
        def sleeve_fill(img):
            _capsule(img, S2, E2, RU0 * s, RU1 * s, SLEEVE)
            nx, ny = -math.sin(math.radians(phi_u)) * sh, math.cos(math.radians(phi_u)) * sh
            _capsule(img, (S2[0] + nx * RU0 * s * .55, S2[1] + ny * RU0 * s * .55 + RU0 * s * .4),
                     (E2[0] + nx * RU1 * s * .55, E2[1] + ny * RU1 * s * .55), RU0 * s * .34, RU1 * s * .32, SLEEVE_D)
        up = math.sin(math.radians(phi_f)) < .2
        sleeve_outline(l1); fore_outline(l1)
        if up:
            sleeve_fill(l1); fore_outline(l1)
            fore_fill(l2)
        else:
            fore_fill(l2); sleeve_fill(l2)
        # манжета
        a = math.radians(phi_u); ux, uy = math.cos(a), math.sin(a); vx, vy = -uy, ux
        cw, c0, c1 = (RU1 + 9) * s, -40 * s, 34 * s
        def box(w, t0, t1):
            return [(E2[0] + ux * t0 + vx * w, E2[1] + uy * t0 + vy * w), (E2[0] + ux * t1 + vx * w, E2[1] + uy * t1 + vy * w),
                    (E2[0] + ux * t1 - vx * w, E2[1] + uy * t1 - vy * w), (E2[0] + ux * t0 - vx * w, E2[1] + uy * t0 - vy * w)]
        _quad(l2, box(cw + o, c0 - o, c1 + o), LINE)
        _capsule(l2, _pt(E2, c1, phi_u), _pt(E2, c1, phi_u), cw + o * .3, cw + o * .3, LINE)
        _quad(l2, box(cw, c0, c1), CUFF)
        _capsule(l2, _pt(E2, c1 - 2 * s, phi_u), _pt(E2, c1 - 2 * s, phi_u), cw - o * .6, cw - o * .6, CUFF)
        _quad(l2, box(cw, (c0 + c1) / 2 - o / 2, (c0 + c1) / 2 + o / 2), LINE)
        if watch:
            Wc = _pt(E2, LF * s * .8, phi_f); b = math.radians(phi_f); ux2, uy2 = math.cos(b), math.sin(b); vx2, vy2 = -uy2, ux2
            w2 = self.radii[3] * s * 1.08
            band = [(Wc[0] + ux2 * -9 * s + vx2 * w2, Wc[1] + uy2 * -9 * s + vy2 * w2), (Wc[0] + ux2 * 9 * s + vx2 * w2, Wc[1] + uy2 * 9 * s + vy2 * w2),
                    (Wc[0] + ux2 * 9 * s - vx2 * w2, Wc[1] + uy2 * 9 * s - vy2 * w2), (Wc[0] + ux2 * -9 * s - vx2 * w2, Wc[1] + uy2 * -9 * s - vy2 * w2)]
            _quad(l2, band, (36, 36, 40, 255))
            fc = (Wc[0] - vx2 * w2 * .55, Wc[1] - vy2 * w2 * .55)
            _capsule(l2, fc, fc, 17 * s, 17 * s, (20, 20, 24, 255)); _capsule(l2, fc, fc, 12 * s, 12 * s, (64, 66, 74, 255))
        return Wr
