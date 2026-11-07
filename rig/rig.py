"""Марионетка нового персонажа (синяя рубашка) из частей, сгенерированных в Nano Banana.
Части: тело без рук (body), рукава до локтя (body_up − body), предплечья (arms), кисти (hands), глаза, рты.
Всё приводится к координатам тела (1792x2400), потом уменьшается в K раз."""
import math, os, sys, json, subprocess
import numpy as np, cv2
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from seg import alpha_of, rgba, comps

SRC = os.path.join(HERE, "src")
K = .475
MID = 1765            # ось симметрии тела (сумма x левого и правого рукава)


def load(name): return Image.open(os.path.join(SRC, name)).convert("RGB")


def to_rgba(im, al):
    return rgba(im, al)


def scale(im, s):
    return im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)


class Part:
    """Спрайт + точка крепления (pivot) + направление «вперёд» (screen deg, y вниз)."""
    def __init__(self, im, pivot, axis=90.):
        self.im, self.pivot, self.axis = im, pivot, axis

    def scaled(self, s):
        return Part(scale(self.im, s), (self.pivot[0] * s, self.pivot[1] * s), self.axis)

    def mirrored(self):
        return Part(self.im.transpose(Image.FLIP_LEFT_RIGHT), (self.im.width - self.pivot[0], self.pivot[1]), 180 - self.axis)


def place(canvas, part, dest, ang):
    """Повернуть часть на ang (CCW, градусы) вокруг её pivot и поставить pivot в точку dest."""
    im = part.im
    r = im.rotate(ang, Image.BICUBIC, expand=True)
    cx, cy = im.width / 2, im.height / 2
    dx, dy = part.pivot[0] - cx, part.pivot[1] - cy
    a = math.radians(ang)
    px = r.width / 2 + dx * math.cos(a) + dy * math.sin(a)
    py = r.height / 2 - dx * math.sin(a) + dy * math.cos(a)
    canvas.alpha_composite(r, (int(round(dest[0] - px)), int(round(dest[1] - py))))


def rotp(p, piv, ang):
    a = math.radians(ang); dx, dy = p[0] - piv[0], p[1] - piv[1]
    return (piv[0] + dx * math.cos(a) + dy * math.sin(a), piv[1] - dx * math.sin(a) + dy * math.cos(a))


def crop_part(im, al, box, pivot, axis, keep=None):
    x0, y0, x1, y1 = box
    a = al.copy()
    if keep is not None: a[~keep] = 0
    p = to_rgba(im, a).crop(box)
    return Part(p, (pivot[0] - x0, pivot[1] - y0), axis)


# ------------------------------------------------------------------ сборка частей
def build():
    body_im, up_im = load("body.jpg"), load("body_up.jpg")
    # тело: стираем глаза, брови, рот (нос оставляем) — inpaint по коже
    arr = np.asarray(body_im).copy()
    m = np.zeros(arr.shape[:2], np.uint8)
    for (x0, y0, x1, y1) in [(748, 266, 868, 402), (898, 278, 1002, 400), (806, 468, 948, 526)]:
        cv2.ellipse(m, ((x0 + x1) // 2, (y0 + y1) // 2), ((x1 - x0) // 2, (y1 - y0) // 2), 0, 0, 360, 255, -1)
    # левый край лица — тень: туда тянем inpaint, остальное — ровная кожа
    shade = m.copy(); shade[:, 790:] = 0
    flat = m.copy(); flat[:, :790] = 0
    arr[flat > 0] = (246, 171, 131)
    bgr = cv2.inpaint(cv2.cvtColor(arr, cv2.COLOR_RGB2BGR), shade, 7, cv2.INPAINT_TELEA)
    arr = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    soft = cv2.GaussianBlur((m > 0).astype(np.float32), (0, 0), 1.2)[..., None]
    orig = np.asarray(body_im).astype(np.float32)
    body_im = Image.fromarray((orig * (1 - soft) + arr.astype(np.float32) * soft).astype(np.uint8))
    al_body = alpha_of(body_im)
    body = to_rgba(body_im, al_body)

    # рукава до локтя = разница двух картинок тела
    a = np.asarray(load("body.jpg")).astype(int); b = np.asarray(up_im).astype(int)
    diff = ndimage.binary_opening(np.abs(a - b).sum(-1) > 60, iterations=2)
    diff = ndimage.binary_dilation(ndimage.binary_fill_holes(diff), iterations=3)
    al_up = alpha_of(up_im)
    lab, _ = ndimage.label(diff)
    sleeves = {}
    for i, sl in enumerate(ndimage.find_objects(lab)):
        if (lab[sl] == i + 1).sum() < 20000: continue
        keep = lab == i + 1
        x0, y0, x1, y1 = sl[1].start - 4, sl[0].start - 4, sl[1].stop + 4, sl[0].stop + 4
        side = "L" if x0 < MID / 2 else "R"
        sh = (600, 745) if side == "L" else (MID - 600, 745)
        sleeves[side] = crop_part(up_im, al_up, (x0, y0, x1, y1), sh, 90, keep)
        yy, xx = np.ogrid[:keep.shape[0], :keep.shape[1]]
        capk = keep & (((xx - sh[0]) / 95.) ** 2 + ((yy - sh[1]) / 150.) ** 2 < 1)
        sleeves[side + "cap"] = crop_part(up_im, al_up, (x0, y0, x1, y1), sh, 90, capk)
    elbow = {"L": (570, 1152), "R": (MID - 570, 1152)}

    # предплечья: лист arms. Зеркалим: правая рука листа → левая на экране, левая (с часами) → правая
    arms = load("arms.jpg"); al_a = alpha_of(arms)
    S_ARM = .51
    def forearm(box, cut_top, cut_bot, mirror):
        x0, y0, x1, y1 = box
        keep = np.zeros_like(al_a, bool); keep[cut_top:cut_bot, x0:x1] = True
        rows = al_a[cut_top + 25, x0:x1] > 0; xs = np.nonzero(rows)[0]; cx = x0 + (xs.min() + xs.max()) / 2
        p = crop_part(arms, al_a, (x0, cut_top, x1, cut_bot), (cx, cut_top), 90, keep)
        if mirror: p = p.mirrored()
        return p.scaled(S_ARM)
    LBOX, RBOX = (273, 507, 568, 1860), (1231, 507, 1527, 1830)
    fore = {
        "L": {"full": forearm(RBOX, 1100, 1830, True), "cut": forearm(RBOX, 1100, 1462, True), "wrist": 1455},
        "R": {"full": forearm(LBOX, 1100, 1860, True), "cut": forearm(LBOX, 1100, 1508, True),
              "cutw": forearm(LBOX, 1100, 1392, True), "wrist": 1505, "wristw": 1386},
    }
    for side in fore:
        f = fore[side]
        f["len"] = (f["wrist"] - 1100) * S_ARM
        if "wristw" in f: f["lenw"] = (f["wristw"] - 1100) * S_ARM

    # кисти: лист hands (все — правые, с часами у pointing/thumbs)
    hands = load("hands.jpg"); al_h = alpha_of(hands); S_H = .45
    def hand(box, pivot, axis):
        keep = np.zeros_like(al_h, bool); keep[box[1]:box[3], box[0]:box[2]] = True
        return crop_part(hands, al_h, box, pivot, axis, keep).scaled(S_H)
    H = {
        "palm": hand((110, 225, 610, 800), (330, 735), -90),
        "fist": hand((1335, 420, 1650, 780), (1475, 712), -90),
        "relax": hand((775, 370, 1070, 1045), (890, 405), 90),
        "point": hand((110, 1510, 600, 1910), (118, 1805), -18),
        "thumb": hand((685, 1455, 1110, 1915), (708, 1800), -8),
        "phone": hand((1250, 1370, 1675, 2030), (1318, 1955), -62),
    }

    # лицо
    eyes = load("eyes.jpg"); al_e = alpha_of(eyes)
    def eyepair(box):
        keep = np.zeros_like(al_e, bool); keep[box[1]:box[3], box[0]:box[2]] = True
        p = crop_part(eyes, al_e, box, ((box[0] + box[2]) / 2, box[1]), 90, keep)
        return p.scaled(.64)
    E = {"open": eyepair((60, 205, 470, 420)), "side": eyepair((690, 205, 1100, 420)),
         "half": eyepair((1285, 205, 1700, 420)), "closed": eyepair((55, 600, 480, 815)),
         "wide": eyepair((1345, 548, 1740, 834))}
    mouths = load("mouths.jpg"); al_m = alpha_of(mouths)
    MB = {"neutral": (105, 125, 296, 215), "smile": (576, 112, 801, 215), "slight": (139, 400, 269, 493),
          "half": (596, 393, 779, 518), "A": (113, 622, 308, 789), "O": (627, 629, 741, 791),
          "grin": (78, 897, 372, 1073), "sad": (549, 931, 801, 1048)}
    M = {}
    for k, box in MB.items():
        keep = np.zeros_like(al_m, bool); keep[box[1]:box[3], box[0]:box[2]] = True
        M[k] = crop_part(mouths, al_m, box, ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), 90, keep).scaled(.62)
    return dict(body=Part(body, (0, 0)), sleeves=sleeves, elbow=elbow, fore=fore, H=H, E=E, M=M)


# ------------------------------------------------------------------ кадр
EYE_AT, MOUTH_AT = (881, 280), (878, 498)


class Rig:
    def __init__(self, k=K):
        P = build()
        self.k = k
        sc = lambda p: p.scaled(k)
        self.body = sc(P["body"])
        self.sleeves = {s: sc(p) for s, p in P["sleeves"].items()}
        self.elbow = {s: (x * k, y * k) for s, (x, y) in P["elbow"].items()}
        self.fore = {}
        for s, f in P["fore"].items():
            g = {n: sc(v) for n, v in f.items() if isinstance(v, Part)}
            g["len"] = f["len"] * k; g["lenw"] = f.get("lenw", 0) * k
            self.fore[s] = g
        self.H = {n: sc(p) for n, p in P["H"].items()}
        self.Hm = {n: p.mirrored() for n, p in self.H.items()}
        self.E = {n: sc(p) for n, p in P["E"].items()}
        self.M = {n: sc(p) for n, p in P["M"].items()}

    def arm(self, cv, side, th_u, phi_f, hand=None, phi_h=None):
        """th_u — поворот плеча (CCW), phi_f — направление предплечья на экране (90 = вниз),
        hand — None (своя расслабленная кисть) или имя кисти, phi_h — направление кисти."""
        sl = self.sleeves[side]; sh = sl.pivot
        sh_abs = (sh[0], sh[1])  # спрайт рукава вырезан из тела — pivot в его локальных координатах
        # абсолютные координаты: рукав лежал в теле со смещением (box x0, y0) — храним через elbow
        el0 = self.elbow[side]
        sh_body = self.sh_body[side]
        el = rotp(el0, sh_body, th_u)
        f = self.fore[side]
        ang_f = 90 - phi_f                     # предплечье в покое смотрит вниз (axis 90)
        if hand is None:
            place(cv, f["full"], el, ang_f)
        else:
            watch = side == "R" and hand in ("point", "thumb")
            part, ln = (f["cutw"], f["lenw"]) if watch else (f["cut"], f["len"])
            a = math.radians(phi_f); wr = (el[0] + ln * math.cos(a), el[1] + ln * math.sin(a))
            hp = (self.H if side == "R" else self.Hm)[hand]
            ph = phi_f if phi_h is None else phi_h
            place(cv, hp, wr, hp.axis - ph)
            place(cv, part, el, ang_f)
        if abs(th_u) > .5: place(cv, self.sleeves[side + "cap"], sh_body, 0)
        place(cv, sl, sh_body, th_u)

    def frame(self, pose, eyes="open", mouth="smile"):
        cv = Image.new("RGBA", self.body.im.size, (0, 0, 0, 0))
        cv.alpha_composite(self.body.im)
        k = self.k
        self.arm(cv, "L", *pose["L"]); self.arm(cv, "R", *pose["R"])
        e = self.E[eyes]; place(cv, e, (EYE_AT[0] * k, EYE_AT[1] * k), 0)
        m = self.M[mouth]; place(cv, m, (MOUTH_AT[0] * k, MOUTH_AT[1] * k), 0)
        return cv


def make_rig():
    r = Rig()
    r.sh_body = {"L": (600 * K, 745 * K), "R": ((MID - 600) * K, 745 * K)}
    # pivot рукава (локальный) должен совпасть с плечом в теле: сдвиг уже учтён при вырезании (box)
    return r


if __name__ == "__main__":
    r = make_rig()
    rest = {"L": (0, 90), "R": (0, 90)}
    r.frame(rest).save("/tmp/rig_rest.png")
    g = {"L": (-14, 160, "palm", -130), "R": (30, -5, "point", None)}
    r.frame(g, "side", "A").save("/tmp/rig_g.png")
    print("ok")
