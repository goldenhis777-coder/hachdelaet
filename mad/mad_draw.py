"""Мэд кодом. Тело — векторные фигуры, снятые с рисунка владельца (mad_vec.json.gz, см. mad_trace.py);
глаза, брови и рот рисуются здесь кривыми. Шарниры: шея, плечи, локти. Движение спокойное, без суеты.
    python3 mad/mad_draw.py still out.png      — кадр в покое
    python3 mad/mad_draw.py poses out.png      — лист поз и эмоций
    python3 mad/mad_draw.py demo out.mp4       — 10 с: говорит, моргает, жесты
API для монтажа: Mad().frame(t, seq, mouth, eyes, expr, h) -> RGBA (рост h px), Mad().draw(dst, t, cx, floor, h, ...)"""
import gzip, json, math, os, re, sys, subprocess
import numpy as np, cv2
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SS = 2                    # суперсэмплинг
INK_W = 9                 # толщина контура в координатах рисунка
ORDER = ["legs", "head", "torso", "ha_l", "ha_r", "fa_l", "fa_r", "ua_l", "ua_r"]
PIV = {"neck": (880, 590), "sh_l": (575, 712), "sh_r": (1185, 712), "el_l": (565, 1140), "el_r": (1195, 1140), "wr_l": (556, 1386), "wr_r": (1199, 1393), "hem": (880, 1400)}
HAIRC, SKINC, SHADE = (62, 50, 44, 255), (244, 171, 129, 255), (196, 140, 112, 255)
MOUTH_IN, TEETH, TONGUE = (92, 30, 38, 255), (250, 250, 248, 255), (206, 96, 100, 255)
PUPIL, GLINT = (8, 8, 14, 255), (250, 250, 250, 255)

# позы: (плечо, локоть, запястье) — градусы «наружу/вверх» для каждой руки (L — слева в кадре).
# Рука двигается ЦЕЛИКОМ от плеча; локоть гнётся чуть-чуть (до 16°, под манжетой), иначе предплечье «отрывается».
Z = (0, 0, 0)
FA_MAX, UA_MAX = 16, 34
POSES = {
    "rest":    {"L": Z, "R": Z},
    "present": {"L": Z, "R": (24, 10, 16)},           # рука в сторону — «смотри»
    "open":    {"L": (20, 10, 16), "R": (20, 10, 16)},  # развёл руками
    "shrug":   {"L": (16, 14, 26), "R": (16, 14, 26)},
    "up":      {"L": Z, "R": (32, 14, 24)},           # рука выше — «внимание»
    "one":     {"L": Z, "R": (30, 8, 6)},             # рука в сторону, ладонь прямо
    "point":   {"L": Z, "R": (30, 8, 6)},
    "wave":    {"L": Z, "R": (32, 14, 20)},
    "hold":    {"L": Z, "R": (12, 8, 12)},
    "chest":   {"L": Z, "R": (6, 6, 8)},
    "thumb":   {"L": Z, "R": (22, 10, 14)},
}
BROW = {  # сдвиги (внешний конец, внутренний конец) по y; минус — вверх
    "neutral": (0, 0), "happy": (-3, -3), "surprised": (-12, -14), "worried": (4, -10), "angry": (-2, 9), "doubt": (0, -8),
}


def ease(u): u = min(1., max(0., u)); return u * u * (3 - 2 * u)


def _M(ang=0., piv=(0, 0), dx=0., dy=0., sy=1., sy_piv=None):
    """аффинная 3x3: поворот вокруг piv (+ по часовой на экране), затем сдвиг."""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang)); px, py = piv
    R = np.array([[c, -s, px - c * px + s * py + dx], [s, c, py - s * px - c * py + dy], [0, 0, 1]], np.float64)
    if sy != 1.:
        qy = sy_piv[1]; Sm = np.array([[1, 0, 0], [0, sy, qy - sy * qy], [0, 0, 1]], np.float64); R = Sm @ R
    return R


def _ap(M, p): return (M[0, 0] * p[0] + M[0, 1] * p[1] + M[0, 2], M[1, 0] * p[0] + M[1, 1] * p[1] + M[1, 2])


def bez(p0, c, p1, n=24):
    u = np.linspace(0, 1, n)[:, None]
    return (1 - u) ** 2 * np.array(p0) + 2 * u * (1 - u) * np.array(c) + u ** 2 * np.array(p1)


def chaikin(pts, n=2, closed=False):
    p = [tuple(map(float, q)) for q in pts]
    for _ in range(n):
        q = []; m = len(p)
        for i in range(m if closed else m - 1):
            a, b = p[i], p[(i + 1) % m]
            q += [(a[0] * .75 + b[0] * .25, a[1] * .75 + b[1] * .25), (a[0] * .25 + b[0] * .75, a[1] * .25 + b[1] * .75)]
        p = q if closed else [p[0]] + q + [p[-1]]
    return np.array(p)


class Mad:
    def __init__(self):
        with gzip.open(os.path.join(HERE, "mad_vec.json.gz"), "rt") as f: D = json.load(f)
        self.W, self.H = D["size"]
        self.pal = {int(k): tuple(v) + (255,) for k, v in D["pal"].items()}
        self.ink = self.pal[7]
        self.parts = {}
        for nm, p in D["parts"].items():
            self.parts[nm] = {"polys": [(k, [np.array(c, np.float64) for c in g]) for k, g in p["polys"]],
                              "cuts": [np.array(c, np.float64) for c in p["cuts"]]}
        ys = [c[:, 1] for p in self.parts.values() for _, g in p["polys"] for c in g]
        self.top, self.bot = float(min(y.min() for y in ys)), float(max(y.max() for y in ys))

    # ---------- растр ----------
    def _pts(self, M, P):
        q = P @ M[:2, :2].T + M[:2, 2] - self.off
        return np.round(q * self.k * 16).astype(np.int32)

    def _masked(self, M, shape, fn):
        """fn рисует только внутри фигуры shape (зрачок в глазу, зубы во рту) — в маленьком окне, не на всём холсте."""
        Sx = self._pts(M, shape) >> 4
        x0, y0 = np.maximum(Sx.min(0) - 3, 0); x1, y1 = Sx.max(0) + 4
        roi = self.cv[y0:y1, x0:x1]
        if roi.size == 0: return
        full, off = self.cv, self.off.copy()
        tmp = roi.copy(); self.cv = tmp; self.off = off + np.array([x0, y0]) / self.k
        mask = np.zeros(tmp.shape[:2], np.uint8); cv2.fillPoly(mask, [self._pts(M, shape)], 255, cv2.LINE_8, shift=4)
        fn()
        self.cv, self.off = full, off
        m = mask > 0; roi[m] = tmp[m]

    def _fill(self, M, polys, col):
        cv2.fillPoly(self.cv, [self._pts(M, P) for P in polys], col, cv2.LINE_8, shift=4)

    def _line(self, M, P, col, w):
        cv2.polylines(self.cv, [self._pts(M, P)], False, col, max(1, int(round(w * self.k))), cv2.LINE_AA, shift=4)

    def _part(self, nm, M, extra=None):
        if extra: extra(M)
        for c in self.parts[nm]["cuts"]: self._line(M, c, self.ink, 2 * INK_W)   # контур разреза: внутреннюю половину закроет заливка
        for k, g in self.parts[nm]["polys"]:
            cv2.fillPoly(self.cv, [self._pts(M, P) for P in g], self.pal[k], cv2.LINE_8, shift=4)

    # ---------- подложки: что открывается при движении ----------
    def _armpit(self, side):
        def f(M):
            P = np.array([(592, 714), (652, 806), (658, 880), (628, 858), (596, 800), (578, 772)], np.float64)
            if side == "R": P[:, 0] = 1760 - P[:, 0]
            self._fill(M, [P], self.pal[5])
        return f

    def _fore_root(self, side):
        def f(M):
            ex, ey = PIV["el_" + side.lower()]; cx = 558 if side == "L" else 1202
            for r, col in ((46, self.ink), (41, self.pal[2])):
                P = np.array([(cx - r, ey - 40), (cx + r, ey - 40), (cx + r, 1214), (cx - r, 1214)], np.float64)
                self._fill(M, [P], col)
                cv2.circle(self.cv, tuple(map(int, self._pts(M, np.array([[cx, ey - 40]], np.float64))[0])), int(r * self.k * 16), col, -1, cv2.LINE_8, shift=4)
        return f

    def _wrist_root(self, side):
        def f(M):
            c = np.array([PIV["wr_" + side.lower()]], np.float64); c[0, 1] -= 6
            q = tuple(map(int, self._pts(M, c)[0]))
            cv2.circle(self.cv, q, int(40 * self.k * 16), self.ink, -1, cv2.LINE_8, shift=4)
            cv2.circle(self.cv, q, int(35.5 * self.k * 16), self.pal[2], -1, cv2.LINE_8, shift=4)
        return f

    def _neck_root(self, M):
        self._fill(M, [np.array([(806, 540), (954, 540), (958, 720), (802, 720)], np.float64)], self.pal[2])

    # ---------- лицо ----------
    def _face(self, M, eyes, mouth, expr, look):
        bo, bi = BROW.get(expr, (0, 0))
        open_ = {"open": 1., "half": .45, "closed": 0.}.get(eyes, 1.) if isinstance(eyes, str) else float(eyes)
        if expr == "surprised": open_ = min(1.12, open_ * 1.12)
        for side in "LR":
            cx, cy, rx, ry = (814.5, 355.5, 36.5, 17) if side == "L" else (940.5, 355.5, 37, 17)
            ic = (815, 354) if side == "L" else (936, 354)
            n = 2.4; th = np.linspace(0, math.pi, 40)
            ex = lambda th_: np.sign(np.cos(th_)) * np.abs(np.cos(th_)) ** (2 / n)
            ey = lambda th_: np.abs(np.sin(th_)) ** (2 / n)
            low = np.c_[cx + rx * ex(th), cy + ry * ey(th)]                      # слева направо? cos(0)=1 -> справа налево
            up = np.c_[cx + rx * ex(th), cy - ry * ey(th) * (2 * open_ - 1)]     # open_=0 -> верхнее веко на нижней линии
            if open_ > .08:
                shape = np.vstack([low, up[::-1]])
                self._fill(M, [shape], self.pal[8])
                c0 = (ic[0] + look[0] * 7, ic[1] + look[1] * 3)
                def iris(c0=c0):
                    P = self._pts(M, np.array([c0, (c0[0] + 6, c0[1] - 5)], np.float64))
                    cv2.circle(self.cv, tuple(map(int, P[0])), int(14.5 * self.k * 16), PUPIL, -1, cv2.LINE_AA, shift=4)
                    cv2.circle(self.cv, tuple(map(int, P[1])), int(4.6 * self.k * 16), GLINT, -1, cv2.LINE_AA, shift=4)
                self._masked(M, shape, iris)
                cv2.polylines(self.cv, [self._pts(M, shape)], True, self.ink, max(1, int(round(3.4 * self.k))), cv2.LINE_AA, shift=4)
                self._line(M, up, self.ink, 6)
            else:
                cl = np.c_[cx + rx * ex(th), cy + 4 + 3 * ey(th)]
                self._line(M, cl, self.ink, 6)
        # складка века над глазом (поднимается с бровью)
        for side in "LR":
            bo_, bi_ = BROW.get(expr, (0, 0)); dy = (bo_ + bi_) * .25
            if side == "L": cr = bez((779, 341 + dy), (814, 306 + dy), (850, 339 + dy))
            else: cr = bez((908, 337 + dy), (940, 306 + dy), (972, 342 + dy))
            self._line(M, cr, self.ink, 3.4)
        # брови
        for side in "LR":
            if side == "L":
                top = [(765, 320), (773, 305), (793, 293), (820, 289), (847, 290), (853, 298)]
                bot = [(853, 307), (840, 306), (810, 304), (787, 309), (770, 320)]
                outer, inner = 765, 853
            else:
                top = [(988, 319), (973, 298), (947, 290), (920, 289), (900, 292), (897, 299)]
                bot = [(899, 306), (920, 302), (947, 302), (973, 308), (985, 321)]
                outer, inner = 988, 897
            P = np.array(top + bot, np.float64)
            u = (P[:, 0] - outer) / (inner - outer)          # 0 — внешний конец, 1 — внутренний
            P[:, 1] += bo * (1 - u) + bi * u
            P = chaikin(P, 2, closed=True)
            self._fill(M, [P], HAIRC); cv2.polylines(self.cv, [self._pts(M, P)], True, self.ink, max(1, int(round(3.2 * self.k))), cv2.LINE_AA, shift=4)
        # рот
        hmap = {"closed": 0, "slight": 7, "half": 15, "A": 26, "O": 24, "E": 12}
        wmap = {"O": .55, "slight": .9, "E": 1.0}
        wf = None
        if isinstance(mouth, tuple):                           # плавный рот: (форма, раскрытие)
            mouth, h = mouth
            wf = .92 + (wmap.get(mouth, .92) - .92) * min(1., h / 16)   # ширина меняется вместе с раскрытием, без скачков
        else: h = hmap.get(mouth, 0)
        if h < 2.5: h = 0
        base = np.array([(823, 489), (840, 491), (860, 492), (880, 491), (905, 488), (931, 485)], np.float64)
        if h == 0:
            self._line(M, chaikin(base, 2), self.ink, 6)
            lip_dy = 0
        else:
            ctr = np.array([877, 489.])
            line = ctr + (base - ctr) * np.array([wf if wf is not None else wmap.get(mouth, .92), 1])
            line[:, 1] -= 2.5 * np.sin(np.linspace(0, math.pi, len(line)))      # верхняя губа чуть вверх
            L0, R0 = line[0], line[-1]
            lowc = (ctr[0], ctr[1] + h * 2.0)
            lower = bez(L0, lowc, R0)
            shape = np.vstack([chaikin(line, 2), lower[::-1]])
            self._fill(M, [shape], MOUTH_IN)
            def inside():
                if h >= 7:    # зубы сверху (растут плавно)
                    tb = chaikin(line, 2).copy(); tb2 = tb.copy(); tb2[:, 1] += min(7, (h - 6) * .45)
                    cv2.fillPoly(self.cv, [self._pts(M, np.vstack([tb, tb2[::-1]]))], TEETH, cv2.LINE_AA, shift=4)
                if h >= 12:   # язык снизу (растёт плавно)
                    g = min(1., (h - 11) / 10)
                    cv2.ellipse(self.cv, tuple(map(int, self._pts(M, np.array([[ctr[0], ctr[1] + h * .95]], np.float64))[0])),
                                (int(22 * g * self.k * 16 * (wf or wmap.get(mouth, 1))), int(h * .4 * g * self.k * 16)), 0, 180, 360, TONGUE, -1, cv2.LINE_AA, shift=4)
            self._masked(M, shape, inside)
            cv2.polylines(self.cv, [self._pts(M, shape)], True, self.ink, max(1, int(5 * self.k)), cv2.LINE_AA, shift=4)
            lip_dy = h * .8
        lip = np.array([(856, 512), (870, 514), (885, 514), (902, 511)], np.float64); lip[:, 1] += lip_dy
        sh = np.array([(858, 514), (880, 516), (900, 513), (893, 521), (880, 524), (866, 521)], np.float64); sh[:, 1] += lip_dy
        self._fill(M, [chaikin(sh, 2, True)], SHADE)
        self._line(M, chaikin(lip, 2), self.ink, 5)

    # ---------- кадр ----------
    def pose_at(self, seq, t):
        """seq: [(время, имя позы)] — плавный переход 0.45 с; + лёгкое «живое» покачивание."""
        cur, prev, t0 = "rest", "rest", -9.
        for tt, nm in seq:
            if tt <= t: prev, cur, t0 = cur, nm, tt
        u = ease((t - t0) / .45)
        A, B = POSES.get(prev, POSES["rest"]), POSES.get(cur, POSES["rest"])
        out = {}
        for sd in "LR":
            ua, fa, wr = (A[sd][i] + (B[sd][i] - A[sd][i]) * u for i in range(3))
            ph = 0 if sd == "R" else 1.9
            ua += (.9 if ua > 8 else .4) * math.sin(t * 1.3 + ph); fa += .5 * math.sin(t * 1.1 + ph + .7)
            wr += (1.6 if ua > 8 else .6) * math.sin(t * 1.4 + ph + 2.1)
            if cur == "wave" and u >= 1: ua += 2 * math.sin((t - t0) * 6.5); wr += 10 * math.sin((t - t0) * 6.5 + .8)
            out[sd] = (min(ua, UA_MAX), max(-FA_MAX, min(fa, FA_MAX)), wr)
        return out

    def render(self, t=0., seq=(), mouth="closed", eyes=None, expr="neutral", look=(0, 0), h=None, pose=None, win=None):
        """win=(x0, y0, x1, y1) — окно в координатах рисунка (рисуем только видимое)."""
        h = h or (self.bot - self.top)
        self.k = h / (self.bot - self.top) * SS
        x0, y0, x1, y1 = win or (0, 0, self.W, self.H)
        self.off = np.array([x0, y0], np.float64)
        Wc, Hc = max(SS, int((x1 - x0) * self.k) // SS * SS), max(SS, int((y1 - y0) * self.k) // SS * SS)
        self.cv = np.zeros((Hc, Wc, 4), np.uint8)
        P = pose or self.pose_at(list(seq), t)
        eyes = eyes if eyes is not None else blink(t)
        br = .0035 * math.sin(t * 2 * math.pi / 4.2)                  # дыхание
        B = _M(sy=1 - br, sy_piv=PIV["hem"])
        head = B @ _M(.7 * math.sin(t * .9) + .4 * math.sin(t * 2.3 + 1), PIV["neck"], 0, .8 * math.sin(t * 1.7))
        Ms = {"legs": np.eye(3), "torso": B, "head": head}
        for sd in "LR":
            sg = 1 if sd == "L" else -1
            ua, fa, wr = P[sd]; s_ = sd.lower()
            Mu = B @ _M(sg * ua, PIV["sh_" + s_])
            Ms["ua_" + s_] = Mu
            Ms["fa_" + s_] = Mf = Mu @ _M(sg * fa, PIV["el_" + s_])
            Ms["ha_" + s_] = Mf @ _M(sg * wr, PIV["wr_" + s_])
        for nm in ORDER:
            extra = {"head": self._neck_root, "fa_l": self._fore_root("L"), "fa_r": self._fore_root("R"),
                     "ha_l": self._wrist_root("L"), "ha_r": self._wrist_root("R")}.get(nm)
            if nm == "torso":
                def extra(M): self._armpit("L")(M); self._armpit("R")(M)
            self._part(nm, Ms[nm], extra)
            if nm == "head": self._face(Ms[nm], eyes, mouth, expr, look)
        out = cv2.resize(self.cv, (Wc // SS, Hc // SS), interpolation=cv2.INTER_AREA)
        return Image.fromarray(out, "RGBA")

    def frame(self, t=0., seq=(), mouth="closed", eyes=None, expr="neutral", h=1000, look=(0, 0)):
        """RGBA; верх кадра = верх рисунка (0), низ = низ рисунка. Ноги: y = foot(h)."""
        return self.render(t, seq, mouth, eyes, expr, look, h)

    def foot(self, h): return self.bot * h / (self.bot - self.top)
    def head_top(self, h): return self.top * h / (self.bot - self.top)

    def draw(self, dst, t, cx, floor, h, seq=(), mouth="closed", eyes=None, expr="neutral", look=(0, 0)):
        """на numpy-кадр dst (float32 RGB) или PIL RGBA: ноги в floor, рост h (от макушки до подошв), центр по x — cx."""
        kk = h / (self.bot - self.top)
        X0, Y0 = cx - 880 * kk, floor - self.bot * kk          # где на кадре точка (0,0) рисунка
        Wd, Hd = (dst.width, dst.height) if isinstance(dst, Image.Image) else (dst.shape[1], dst.shape[0])
        wx0, wy0 = max(0, math.floor(-X0 / kk) - 2), max(0, math.floor(-Y0 / kk) - 2)
        wx1, wy1 = min(self.W, math.ceil((Wd - X0) / kk) + 2), min(self.H, math.ceil((Hd - Y0) / kk) + 2)
        if wx1 <= wx0 or wy1 <= wy0: return
        fr = self.render(t, seq, mouth, eyes, expr, look, h, win=(wx0, wy0, wx1, wy1))
        x0, y0 = round(X0 + wx0 * kk), round(Y0 + wy0 * kk)
        if isinstance(dst, Image.Image): dst.alpha_composite(fr, (x0, y0)); return
        a = np.asarray(fr).astype(np.float32)
        xa, ya, xb, yb = max(0, x0), max(0, y0), min(Wd, x0 + fr.width), min(Hd, y0 + fr.height)
        if xb <= xa or yb <= ya: return
        sub = a[ya - y0:yb - y0, xa - x0:xb - x0]; al = sub[..., 3:4] / 255.
        roi = dst[ya:yb, xa:xb]; roi *= 1 - al; roi += sub[..., :3] * al


def blink(t):
    ph = (t + .4) % 3.9
    if ph < .06 or .14 <= ph < .2: return "half"
    return "closed" if .06 <= ph < .14 else "open"


PEAK = {"A": 30., "O": 26., "E": 16., "half": 18.}


def _vk(v): return "O" if v in "оуёю" else ("A" if v in "ая" else ("E" if v in "еэиы" else "half"))


def mouth_at(words, t, lead=.035):
    """плавный рот под слова озвучки: пик раскрытия на каждой гласной, между ними — прикрыт,
    вход/выход из слова мягкий. Рот чуть опережает звук (lead), как в живой речи. -> (форма, раскрытие)"""
    t += lead
    for w in words:
        a, b = w["start"], w["end"]
        if a - .07 <= t <= b + .07:
            vs = re.findall(r"[аеёиоуыэюя]", w["word"].lower()) or ["ы"]
            n = len(vs); u = min(max((t - a) / max(.05, b - a), 0.), .9999)
            x = u * n - .5; i = int(min(n - 1, max(0, round(x)))); d = min(.5, abs(x - i))
            env = min(1., (t - a + .07) / .12, (b + .07 - t) / .12)
            o = PEAK[_vk(vs[i])] * (.3 + .7 * math.cos(math.pi * d) ** 2) * max(0., env)
            return (_vk(vs[i]), o)
    return ("closed", 0.)


class Lips:
    """Рот точно под звук. Тайминги слов от ElevenLabs идут чуть раньше звука (на long03 ~0.12 с) —
    поэтому (1) сдвиг считаем сами по настоящей озвучке, (2) рот открыт, только пока реально звучит голос.
    Форма (А/О/Е) и пики — по гласным слов; раскрытие гасится громкостью звука; рот опережает звук на 0.03 с."""
    FPS = 100

    def __init__(self, wav, words):
        import wave
        w = wave.open(wav); sr = w.getframerate(); n = w.getnframes(); ch = w.getnchannels(); sw = w.getsampwidth()
        dt = {2: np.int16, 4: np.int32}.get(sw, np.int16)
        a = np.frombuffer(w.readframes(n), dt).astype(np.float32).reshape(-1, ch).mean(1)
        hop = sr // self.FPS; N = n // hop
        e = np.sqrt((a[:N * hop].reshape(N, hop) ** 2).mean(1))
        e = e / (np.percentile(e, 95) + 1e-6)
        self.words = words
        spk = np.zeros(N)
        for x in words: spk[int(x["start"] * self.FPS):int(x["end"] * self.FPS)] = 1
        el = np.log1p(e * 20)
        best = (-9, 0)
        for l in range(-15, 31):                                   # звук позже таймингов на l*10 мс
            i0, i1 = max(0, -l), min(N, N - l)
            c = np.corrcoef(el[i0 + l:i1 + l], spk[i0:i1])[0, 1]
            if c > best[0]: best = (c, l)
        self.shift = best[1] / self.FPS
        # огибающая с быстрой атакой и мягким спадом (как у живого рта)
        g = np.clip((e - .04) / .22, 0, 1); sm = np.zeros_like(g); v = 0.
        for i, x in enumerate(g): v = x if x > v else v + (x - v) * .35; sm[i] = v
        self.gate = sm

    def __call__(self, t, lead=.03):
        i = int((t + lead) * self.FPS)
        gt = float(self.gate[i]) if 0 <= i < len(self.gate) else 0.
        if gt < .02: return ("closed", 0.)
        shp, o = mouth_at(self.words, t - self.shift, lead)
        if o < 3: shp, o = ("half", 6.)                      # звук есть, а слово по таймингу кончилось — приоткрыт
        return (shp, o * (.35 + .65 * gt))


def mouth_from_words(words, t):
    """рот по гласным слов озвучки (words: [{'word','start','end'}])."""
    for w in words:
        if w["start"] <= t <= w["end"]:
            vs = re.findall(r"[аеёиоуыэюя]", w["word"].lower())
            if not vs: return "slight"
            u = (t - w["start"]) / max(.04, w["end"] - w["start"])
            i = min(len(vs) - 1, int(u * len(vs))); ph = (u * len(vs)) % 1
            if ph < .18 or ph > .85: return "slight"
            v = vs[i]
            return "O" if v in "оуёю" else ("A" if v in "ая" else ("E" if v in "еэи" else "half"))
    return "closed"


# ---------- проверка ----------
def _demo_words():
    txt = "Кофейня приносит двести пятьдесят тысяч в месяц и продаётся за три миллиона почему её продают".split()
    out, t = [], .6
    for w in txt:
        d = .16 + .055 * len(w); out.append({"word": w, "start": t, "end": t + d}); t += d + .06
        if w in ("месяц", "миллиона"): t += .45
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "still"
    out = sys.argv[2] if len(sys.argv) > 2 else "/tmp/mad_" + cmd + (".mp4" if cmd == "demo" else ".png")
    m = Mad()
    if cmd == "still":
        fr = m.frame(0.0, h=1200, eyes="open"); bg = Image.new("RGBA", fr.size, (255, 255, 255, 255)); bg.alpha_composite(fr); bg.convert("RGB").save(out)
    elif cmd == "poses":
        items = [("rest", "neutral", "closed"), ("present", "happy", "half"), ("open", "doubt", "A"), ("up", "surprised", "O"),
                 ("one", "neutral", "E"), ("shrug", "worried", "slight"), ("rest", "angry", "closed"), ("rest", "surprised", "O")]
        tiles = []
        for nm, ex, mo in items:
            fr = m.frame(5.0, [(0, nm)], mo, "open", ex, h=900)
            bg = Image.new("RGBA", fr.size, (246, 246, 244, 255)); bg.alpha_composite(fr)
            tiles.append(bg.crop((0, 0, fr.width, int(m.foot(900) * .62))).convert("RGB"))
        tw, th = tiles[0].size; sheet = Image.new("RGB", (tw * 4, th * 2), "white")
        for i, tl in enumerate(tiles): sheet.paste(tl, ((i % 4) * tw, (i // 4) * th))
        sheet.save(out)
    elif cmd == "demo":
        fps, dur, Wv, Hv = 30, 10., 1920, 1080
        words = _demo_words()
        seq = [(0, "rest"), (2.0, "present"), (4.2, "rest"), (5.6, "open"), (7.4, "up"), (8.8, "rest")]
        ex = lambda t: "surprised" if 7.3 < t < 8.9 else ("doubt" if 5.5 < t < 7.3 else "neutral")
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{Wv}x{Hv}", "-r", str(fps), "-i", "-",
                              "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        bgc = np.zeros((Hv, Wv, 3), np.float32); bgc[:] = (236, 240, 246)
        for i in range(int(fps * dur)):
            t = i / fps; f = bgc.copy()
            m.draw(f, t, 960, 1080 + 980, 2050, seq, mouth_at(words, t), None, ex(t))
            p.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
        p.stdin.close(); p.wait()
    print(out)
