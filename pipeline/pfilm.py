"""Рисованное кино (стиль paint2d): слои-«куклы» + анимация + свет/цвет. Тайминги, звук, рендер — из flat16.

Персонаж рисуется один раз в каноне (центр x=960, пояс y=1080, голова ~y330) слоями:
body, head, R_up, R_lo, L_up, L_lo (R — рука слева на экране). Лицо (глаза, брови, рот) рисуется каждый кадр.
"""
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import paint2d as p
from paint2d import full, lin, mask_poly, mask_ell, put, shade, ink, strokes, blur_noise, begin, end

W, H, FPS = 1920, 1080, 30
CACHE = os.environ.get("PCACHE", "/home/claude/amo/pcache")


# ---------- слои ----------
class Lay:
    def __init__(s, rgba):
        a = rgba[..., 3]; ys, xs = np.nonzero(a > 1)
        if len(xs) == 0: s.img, s.x0, s.y0 = np.zeros((1, 1, 4), np.float32), 0, 0; return
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        s.img, s.x0, s.y0 = np.ascontiguousarray(rgba[y0:y1, x0:x1]).astype(np.float32), int(x0), int(y0)


def cached(name, fn):
    os.makedirs(CACHE, exist_ok=True); f = os.path.join(CACHE, name + ".npz")
    if not os.path.exists(f):
        L = Lay(fn()); np.savez(f, img=L.img.astype(np.float16), x0=L.x0, y0=L.y0); print("layer", name, flush=True)
    z = np.load(f); L = Lay.__new__(Lay); L.img, L.x0, L.y0 = z["img"].astype(np.float32), int(z["x0"]), int(z["y0"]); return L


def M3(a): return np.vstack([a, [0, 0, 1]]) if a.shape == (2, 3) else a
def T(dx, dy): return np.array([[1, 0, dx], [0, 1, dy], [0, 0, 1]], np.float64)
def Sc(sx, sy, cx=0, cy=0): return np.array([[sx, 0, cx * (1 - sx)], [0, sy, cy * (1 - sy)], [0, 0, 1]], np.float64)
def R(deg, cx, cy):  # положительный угол — по часовой (на экране)
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, -s, cx - c * cx + s * cy], [s, c, cy - s * cx - c * cy], [0, 0, 1]], np.float64)


def place(dst, L, A, alpha=1.):
    """кладёт слой L (канон) на кадр dst (float RGB) по матрице A (3x3)."""
    if alpha <= 0: return
    h, w = L.img.shape[:2]
    Ap = A @ T(L.x0, L.y0)
    pts = Ap @ np.array([[0, w, 0, w], [0, 0, h, h], [1, 1, 1, 1]], np.float64)
    x0, y0 = max(0, int(pts[0].min()) - 2), max(0, int(pts[1].min()) - 2)
    x1, y1 = min(W, int(pts[0].max()) + 3), min(H, int(pts[1].max()) + 3)
    if x1 <= x0 or y1 <= y0: return
    Mr = (T(-x0, -y0) @ Ap)[:2]
    patch = cv2.warpAffine(L.img, Mr, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    a = patch[..., 3:4] / 255. * alpha
    roi = dst[y0:y1, x0:x1]; roi *= (1 - a); roi += patch[..., :3] * a


def ease(x): x = min(1., max(0., x)); return x * x * (3 - 2 * x)
def pop(x):
    x = min(1., max(0., x)); return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2 if x < 1 else 1.


# ---------- персонаж ----------
SKIN, SKIN_D = (226, 170, 132), (176, 120, 90)
PAL = {
    "mad":   dict(hair=(46, 34, 26), hair2=(88, 64, 46), top=(56, 96, 168), top2=(84, 128, 200), shirt=True, watch=True, messy=True),
    "lesha": dict(hair=(118, 84, 54), hair2=(160, 120, 80), top=(150, 66, 58), top2=(180, 92, 80), shirt=False, watch=False, messy=False),
    "sasha": dict(hair=(118, 84, 54), hair2=(160, 120, 80), top=(62, 116, 88), top2=(88, 146, 112), shirt=False, watch=False, messy=False),
    "dima":  dict(hair=(70, 54, 40), hair2=(110, 84, 60), top=(92, 104, 120), top2=(120, 132, 148), shirt=False, watch=True, messy=False),
    "lilya": dict(hair=(110, 60, 40), hair2=(160, 96, 64), top=(176, 92, 116), top2=(204, 124, 146), shirt=False, watch=False, messy=False, long=True),
    "manager": dict(hair=(30, 26, 24), hair2=(60, 52, 46), top=(188, 206, 230), top2=(214, 228, 244), shirt=True, watch=True, messy=False),
    "rustam": dict(hair=(28, 24, 22), hair2=(58, 50, 44), top=(70, 92, 70), top2=(96, 120, 96), shirt=False, watch=False, messy=True),
    "artem": dict(hair=(150, 96, 52), hair2=(196, 140, 84), top=(62, 52, 46), top2=(92, 76, 64), shirt=True, watch=True, messy=False),   # продавец кофейни, фартук
}
SH_R, EL_R, SH_L, EL_L = (806, 540), (792, 772), (1114, 540), (1128, 772)
NECK = (960, 452)


def mir(pts): return [(1920 - x, y) for x, y in pts]


def _body(c):
    begin(41)
    neck = mask_poly([(922, 400), (998, 400), (1004, 510), (916, 510)], round_=False); put(neck, SKIN_D); shade(neck, lin((-.4,), (.15,), 0, 400, 0, 470), 1.); ink(neck, 1.6)
    torso = mask_poly([(758, 1240), (764, 820), (772, 640), (790, 560), (832, 516), (900, 494), (940, 502), (980, 502), (1020, 494), (1088, 516), (1130, 560), (1148, 640), (1156, 820), (1162, 1240)])
    put(torso, lin(c["top"], c["top2"], 760, 0, 1160, 0)); shade(torso, blur_noise(2.5, .9), .16)
    strokes(torso, 30, tuple(int(v * .62) for v in c["top"]), 95, 150, 3, .5, .9); strokes(torso, 10, tuple(min(255, int(v * 1.3)) for v in c["top2"]), 95, 100, 2, .3, .6)
    if c["shirt"]:
        v = mask_poly([(926, 498), (994, 498), (960, 590)], round_=False); put(v, SKIN_D); ink(v, 1.4)
        for q in ([(898, 490), (934, 494), (962, 592), (926, 566), (884, 522)], mir([(898, 490), (934, 494), (962, 592), (926, 566), (884, 522)])):
            m = mask_poly(q, round_=False); put(m, c["top2"]); shade(m, blur_noise(1, .5), .2); ink(m, 1.6)
        put(mask_poly([(957, 590), (963, 590), (963, 1240), (957, 1240)], round_=False), tuple(int(v * .7) for v in c["top"]), .8)
        for y in (640, 720, 800, 880, 960): put(mask_ell(970, y, 5, 5), (230, 230, 236)); ink(mask_ell(970, y, 5, 5), 1)
        pk = mask_poly([(828, 646), (902, 646), (902, 716), (828, 716)], round_=False); put(pk, c["top"], .5); ink(pk, 1.4)
    else:  # свитер: круглый ворот-резинка, рубчик внизу
        band = mask_poly([(900, 492), (1020, 492), (1040, 520), (1000, 548), (920, 548), (880, 520)]); put(band, tuple(int(v * .8) for v in c["top"]))
        strokes(band, 30, tuple(int(v * .6) for v in c["top"]), 90, 14, 1.4, .6, .2); ink(band, 1.6)
        strokes(torso, 50, tuple(int(v * .78) for v in c["top"]), 90, 40, 1.4, .35, .2)
    ink(torso)
    return end()


def _head(c):
    begin(42)
    if c.get("long"):  # длинные волосы сзади до плеч
        bk = mask_poly([(858, 300), (870, 220), (920, 190), (1000, 190), (1050, 220), (1064, 300), (1076, 420), (1090, 530), (1020, 540), (960, 470), (900, 540), (830, 530), (846, 420)])
        put(bk, lin(c["hair"], c["hair2"], 860, 200, 1060, 540)); strokes(bk, 120, tuple(int(v * .6) for v in c["hair"]), 85, 80, 2, .6, 1.5); ink(bk)
    for cx in (868, 1052):
        e = mask_ell(cx, 336, 15, 27); put(e, SKIN); put(mask_ell(cx + (4 if cx < 960 else -4), 338, 7, 15), SKIN_D, .7); ink(e, 1.4)
    face = mask_poly([(870, 300), (874, 360), (892, 410), (926, 444), (960, 454), (994, 444), (1028, 410), (1046, 360), (1050, 300), (1030, 236), (960, 210), (890, 236)])
    put(face, SKIN); shade(face, lin((.18,), (-.28,), 880, 0, 1050, 0), 1.); shade(face, lin((0,), (-.25,), 0, 380, 0, 455), 1.)
    put(mask_poly([(956, 342), (968, 388), (950, 394)]), SKIN_D, .55)  # нос
    put(mask_poly([(946, 392), (958, 398), (972, 392), (960, 402)]), SKIN_D, .7)
    for cx in (915, 1005): put(mask_ell(cx, 378, 24, 12), (232, 140, 120), .25)  # румянец
    ink(face)
    if c["messy"]:
        hair = [(864, 334), (858, 276), (874, 228), (912, 196), (962, 186), (1016, 196), (1052, 230), (1062, 290), (1054, 336), (1044, 296), (1028, 262), (1004, 276), (982, 258), (956, 276), (930, 262), (906, 280), (884, 300)]
    else:
        hair = [(866, 320), (864, 268), (884, 224), (930, 200), (980, 198), (1024, 214), (1052, 250), (1056, 320), (1044, 280), (1010, 256), (960, 252), (910, 258), (880, 280)]
    hm = mask_poly(hair); put(hm, lin(c["hair"], c["hair2"], 880, 190, 1040, 320)); strokes(hm, 120, tuple(int(v * .6) for v in c["hair"]), 70, 50, 2, .6, 2.2)
    strokes(hm, 40, tuple(min(255, int(v * 1.5)) for v in c["hair2"]), 60, 30, 1.2, .45, 2); ink(hm)
    return end()


def _arm(c, side, part):
    begin(43 + (side == "L") * 2 + (part == "lo"))
    f = (lambda q: q) if side == "R" else mir
    if part == "up":
        put(mask_ell(*f([(806, 556)])[0], 38, 34), c["top"])
        m = mask_poly(f([(770, 536), (844, 536), (834, 700), (828, 782), (756, 782), (758, 690)]), round_=True); put(m, lin(c["top"], c["top2"], 760, 0, 840, 0) if side == "R" else c["top"])
        strokes(m, 8, tuple(int(v * .62) for v in c["top"]), 92, 80, 2, .5); ink(m)
    else:
        put(mask_ell(*f([(792, 772)])[0], 37, 30), c["top2"] if c["shirt"] else c["top"])
        if c["shirt"]:
            roll = mask_poly(f([(754, 762), (830, 762), (828, 812), (756, 812)]), round_=False); put(roll, c["top2"]); strokes(roll, 6, tuple(int(v * .7) for v in c["top"]), 0, 40, 1.5, .5); ink(roll, 1.6)
            arm = mask_poly(f([(762, 810), (824, 810), (818, 962), (774, 962)])); put(arm, SKIN); shade(arm, lin((.1,), (-.2,), 760, 0, 824, 0), 1.); ink(arm, 1.6)
        else:
            arm = mask_poly(f([(756, 762), (830, 762), (822, 950), (770, 950)])); put(arm, c["top"]); strokes(arm, 8, tuple(int(v * .62) for v in c["top"]), 92, 70, 2, .5); ink(arm)
            cuff = mask_poly(f([(768, 930), (824, 930), (822, 962), (770, 962)]), round_=False); put(cuff, tuple(int(v * .8) for v in c["top"])); ink(cuff, 1.4)
        hand = mask_poly(f([(768, 956), (826, 956), (834, 1000), (816, 1040), (784, 1042), (766, 1004)])); put(hand, SKIN); shade(hand, lin((.1,), (-.25,), 0, 956, 0, 1040), 1.); ink(hand, 1.6)
        for k in range(3): put(mask_poly(f([(780 + k * 13, 1008), (783 + k * 13, 1008), (783 + k * 13, 1036), (780 + k * 13, 1036)]), round_=False), SKIN_D, .7)
        if c["watch"] and side == "L":
            wt = mask_poly(f([(770, 930), (822, 930), (822, 952), (770, 952)]), round_=False); put(wt, (30, 30, 34)); put(mask_ell(*f([(796, 941)])[0], 10, 10), (140, 140, 150)); ink(wt, 1.2)
    return end()


class Person:
    def __init__(s, kind):
        c = PAL[kind]; s.kind = kind
        s.body = cached(kind + "_body", lambda: _body(c)); s.head = cached(kind + "_head", lambda: _head(c))
        s.arm = {(sd, pt): cached(f"{kind}_{sd}_{pt}", (lambda sd=sd, pt=pt: _arm(c, sd, pt))) for sd in "RL" for pt in ("up", "lo")}


# позы рук: (плечо, локоть) в градусах; положительное — наружу/вверх
POSE = {"rest": (4, 0), "present": (26, 52), "open": (30, 40), "up": (150, 20), "point": (70, 20), "shrug": (24, 100), "money": (20, 75), "hip": (10, -40), "thumb": (40, 115)}


def face(img, ox, oy, t, talk, expr="neutral", blink=False, look=(0, 0), laugh=0.):
    """рисует глаза/брови/рот на патче головы (координаты канона минус ox, oy)."""
    def P(x, y): return (int(round((x - ox) * 4)), int(round((y - oy) * 4)))
    sh = 2
    lx, ly = look[0] * 5, look[1] * 3
    for i, cx in enumerate((924, 996)):
        cy = 332
        if blink or laugh > .5:
            cv2.ellipse(img, P(cx, cy + 2), (int(19 * 4), int(5 * 4)), 0, 0, 180, (40, 26, 20, 255), 3 * 4 // 2, cv2.LINE_AA, sh)
        else:
            cv2.ellipse(img, P(cx, cy), (19 * 4, 13 * 4), 0, 0, 360, (248, 246, 240, 255), -1, cv2.LINE_AA, sh)
            cv2.circle(img, P(cx + lx, cy + 1 + ly), 9 * 4, (74, 50, 34, 255), -1, cv2.LINE_AA, sh)
            cv2.circle(img, P(cx + lx, cy + 1 + ly), 5 * 4, (16, 12, 10, 255), -1, cv2.LINE_AA, sh)
            cv2.circle(img, P(cx + lx + 3, cy - 3 + ly), 2 * 4, (255, 255, 255, 255), -1, cv2.LINE_AA, sh)
            cv2.ellipse(img, P(cx, cy), (20 * 4, 14 * 4), 0, 190, 350, (30, 20, 16, 255), 3 * 4, cv2.LINE_AA, sh)
        side = -1 if i == 0 else 1
        lift = {"neutral": (0, 0), "surprised": (-10, -10), "worried": (-8, 2), "angry": (6, -2), "doubt": ((-12 if i else 2), 0), "happy": (-4, -4)}.get(expr, (0, 0))
        inner, outer = lift[0] if expr != "worried" else 2, lift[1] if expr != "worried" else -8
        if expr == "worried": inner, outer = -8, 2
        if expr == "angry": inner, outer = 6, -4
        a = (cx - side * 24, 300 + outer); b = (cx + side * 4, 298 + inner)
        pts = np.array([P(*a), P(*b), P(b[0], b[1] + 8), P(a[0], a[1] + 6)], np.int32)
        cv2.fillPoly(img, [pts], (40, 28, 20, 255), cv2.LINE_AA, sh)
    o = max(talk, laugh)
    mx, my = 960, 414
    if o < .08:
        curve = 6 if expr in ("happy",) else (-3 if expr in ("worried", "angry") else 2)
        pts = np.array([P(mx - 22, my), P(mx, my + curve), P(mx + 22, my)], np.int32)
        cv2.polylines(img, [pts], False, (90, 40, 34, 255), 3 * 4, cv2.LINE_AA, sh)
    else:
        w, h = 18 + 8 * o + 8 * laugh, 3 + 20 * o
        cv2.ellipse(img, P(mx, my + h / 3), (int(w * 4), int(h * 4)), 0, 0, 360, (60, 20, 22, 255), -1, cv2.LINE_AA, sh)
        cv2.ellipse(img, P(mx, my + h / 3 - h * .55), (int(w * .8 * 4), int(h * .3 * 4)), 0, 0, 360, (244, 240, 232, 255), -1, cv2.LINE_AA, sh)
        cv2.ellipse(img, P(mx, my + h / 3 + h * .45), (int(w * .5 * 4), int(h * .35 * 4)), 0, 0, 360, (180, 80, 80, 255), -1, cv2.LINE_AA, sh)


def pose_lerp(seq, t, default="rest", dur=.4):
    cur, prev, t0 = default, default, -9
    for tt, ps in seq:
        if tt <= t: prev, cur, t0 = cur, ps, tt
    a, b = POSE[prev] if isinstance(prev, str) else prev, POSE[cur] if isinstance(cur, str) else cur
    u = ease((t - t0) / dur); return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)


def blink_at(t, seed=0): return ((t + seed * 1.37) % 3.7) < .11


def draw_person(dst, P, x, y, s, t, talk=0., R_seq=(), L_seq=(), expr="neutral", look=(0, 0), seed=0, head_ang=0., laugh=0., alpha=1., flip_order=False, extra=None):
    """x, y — куда встаёт пояс (канон 960,1080); s — масштаб."""
    base = T(x - 960 * s, y - 1080 * s) @ Sc(s, s)
    br = 1 + .006 * math.sin(t * 2 * math.pi / 3.8 + seed)
    Bm = base @ Sc(1, br, 960, 1080)
    sway = .8 * math.sin(t * .9 + seed) + talk * 1.6 * math.sin(t * 6.5) + head_ang + laugh * 4 * math.sin(t * 18)
    nod = talk * 2.5 * math.sin(t * 8.3 + seed)
    place(dst, P.body, Bm, alpha)

    def arm(side, seq):
        a1, a2 = pose_lerp(seq, t)
        a1 += 1.2 * math.sin(t * 1.1 + seed + (side == "L"));
        sg = 1 if side == "R" else -1
        sh, el = (SH_R, EL_R) if side == "R" else (SH_L, EL_L)
        Au = Bm @ R(sg * a1, *sh); Al = Au @ R(sg * a2, *el)
        place(dst, P.arm[(side, "up")], Au, alpha); place(dst, P.arm[(side, "lo")], Al, alpha)
        return Al
    hands = {}
    hands["R"] = arm("R", R_seq); hands["L"] = arm("L", L_seq)
    Hm = Bm @ T(0, nod) @ R(sway, *NECK)
    hd = P.head; img = hd.img.copy()
    face(img, hd.x0, hd.y0, t, talk, expr, blink_at(t, seed), look, laugh)
    L = Lay.__new__(Lay); L.img, L.x0, L.y0 = img, hd.x0, hd.y0
    place(dst, L, Hm, alpha)
    return {k: (v @ np.array([800 if k == "R" else 1120, 1010, 1]))[:2] for k, v in hands.items()}  # где кисти на экране


# ---------- свет и цвет ----------
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = np.clip(1.12 - .42 * np.sqrt(((_xx - 960) / 960) ** 2 + ((_yy - 540) / 540) ** 2), .45, 1)[..., None]
_glow = {}


def glow_map(cx, cy, r):
    k = (int(cx), int(cy), int(r))
    if k not in _glow: _glow[k] = (np.clip(1 - np.sqrt((_xx - cx) ** 2 + (_yy - cy) ** 2) / r, 0, 1) ** 2)[..., None]
    return _glow[k]


def post(img, i, lights=(), dark=.75, cam=(1., 960, 540), teal=1.):
    out = img * dark
    for cx, cy, r, col, k in lights: out += glow_map(cx, cy, r) * np.array(col, np.float32) * k
    z, cx, cy = cam
    if abs(z - 1) > 1e-4 or cx != 960 or cy != 540:
        Mz = np.float32([[z, 0, 960 - cx * z], [0, z, 540 - cy * z]])
        out = cv2.warpAffine(out, Mz, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    lum = out.mean(2, keepdims=True) / 255.
    out += ((1 - lum) * np.array([-8, 2, 12], np.float32) + lum * np.array([10, 4, -8], np.float32)) * teal
    out *= VIG
    small = cv2.resize(np.clip(out - 205, 0, 255), (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    out += cv2.resize(cv2.GaussianBlur(small, (0, 0), 5), (W, H)) * .6
    gr = float(os.environ.get("PGRAIN", "0"))  # зерно выключено: оно раздувает файл и мылится при сжатии
    if gr > 0:
        g = np.random.default_rng(i).normal(0, gr, (H // 2, W // 2)).astype(np.float32)
        out += cv2.resize(g, (W, H))[..., None]
    return np.clip(out, 0, 255).astype(np.uint8)


# ---------- надписи поверх ----------
FONT = os.path.join(HERE, "..", "assets/fonts/Montserrat-VF.ttf"); HAND = os.path.join(HERE, "..", "assets/fonts/Caveat.ttf")
_fc = {}


def font(path, size, wght=800):
    k = (path, size, wght)
    if k not in _fc:
        from PIL import ImageFont
        f = ImageFont.truetype(path, size)
        try: f.set_variation_by_axes([wght])
        except Exception: pass
        _fc[k] = f
    return _fc[k]


def chip(d, s, x, y, u, size=46, style="black", anchor="l", strike=0.):
    if u <= 0: return
    bg, fg = {"black": ((18, 18, 20), (245, 243, 238)), "white": ((245, 243, 238), (18, 18, 20)), "red": ((206, 40, 32), (250, 248, 244)), "green": ((44, 140, 84), (250, 248, 244))}[style]
    f = font(FONT, size); w = f.getlength(s); ph, pv = 22, 13; dy = (1 - ease(u / 1)) * 24
    x0 = x if anchor == "l" else x - w - 2 * ph if anchor == "r" else x - w / 2 - ph
    a = int(255 * min(1, u * 3))
    d.rectangle([x0, y - pv - size * .55 + dy, x0 + w + 2 * ph, y + pv + size * .55 + dy], fill=bg + (a,))
    d.text((x0 + ph, y + dy), s, font=f, fill=fg + (a,), anchor="lm")
    if strike > 0:
        d.line([(x0 + 8, y + dy), (x0 + 8 + (w + 2 * ph - 16) * ease(strike), y + dy)], fill=(230, 50, 40, a), width=8)


def bubble(d, s, x, y, u, tail=(0, 0), size=44):
    if u <= 0: return
    f = font(HAND, size + 8, 700); w = f.getlength(s); k = pop(u / .3)
    hw, hh = (w / 2 + 34) * k, (size * .9 + 18) * k
    d.polygon([(x - 30 * k, y + hh * .6), (x + tail[0], y + tail[1]), (x + 20 * k, y + hh * .6)], fill=(250, 248, 242), outline=(30, 26, 24))
    d.rounded_rectangle([x - hw, y - hh, x + hw, y + hh], radius=int(hh * .9), fill=(250, 248, 242), outline=(30, 26, 24), width=4)
    d.polygon([(x - 28 * k, y + hh - 3), (x + tail[0], y + tail[1]), (x + 18 * k, y + hh - 3)], fill=(250, 248, 242))
    if k > .8: d.text((x, y), s, font=f, fill=(30, 26, 24), anchor="mm")


def overlay(frame_u8, fn):
    im = Image.fromarray(frame_u8).convert("RGBA"); lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    fn(d); im.alpha_composite(lay); return np.asarray(im.convert("RGB"))


# ---------- частицы ----------
def banknote(dst, x, y, ang, s=1., alpha=1.):
    w, h = 70 * s, 34 * s; c, sn = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    pts = np.array([[x + c * dx - sn * dy, y + sn * dx + c * dy] for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))], np.float32)
    m = np.zeros((H, W), np.uint8); x0, y0 = int(max(0, pts[:, 0].min() - 2)), int(max(0, pts[:, 1].min() - 2)); x1, y1 = int(min(W, pts[:, 0].max() + 3)), int(min(H, pts[:, 1].max() + 3))
    if x1 <= x0 or y1 <= y0: return
    sub = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.fillPoly(sub, [(pts - [x0, y0]).astype(np.int32)], 255, cv2.LINE_AA)
    a = sub[..., None] / 255. * alpha
    col = np.array([120, 176, 120], np.float32)
    roi = dst[y0:y1, x0:x1]; roi *= 1 - a; roi += col * a
    cv2.polylines(roi, [(pts - [x0, y0]).astype(np.int32)], True, (40, 70, 40), 2, cv2.LINE_AA)
