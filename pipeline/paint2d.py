"""Рисованная «иллюстрация» кодом: маски в пределах рамки, мягкие тени, мазки, контуры; рисование по слоям.

    begin(); ...рисование...; rgba = end()   # слой 1920x1080 RGBA (рисуется на 2x)
"""
import numpy as np, cv2

K = 2; W, H = 1920 * K, 1080 * K
rng = np.random.default_rng(11)
C = np.zeros((H, W, 3), np.float32); A = np.zeros((H, W), np.float32)
PAD = 12


def begin(seed=None):
    global rng
    C[:] = 0; A[:] = 0
    if seed is not None: rng = np.random.default_rng(seed)


def end():
    c = cv2.resize(C, (W // K, H // K), interpolation=cv2.INTER_AREA); a = cv2.resize(A, (W // K, H // K), interpolation=cv2.INTER_AREA)
    rgb = np.where(a[..., None] > 1e-3, c / np.maximum(a[..., None], 1e-3), 0)
    rgb = c  # C уже «поверх чёрного»: делим на альфу для чистого цвета
    rgb = np.where(a[..., None] > 1e-3, c / np.maximum(a[..., None], 1e-3), 0)
    return np.dstack([np.clip(rgb, 0, 255), a * 255]).astype(np.float32)


class M:  # маска в пределах своей рамки
    def __init__(s, a, x0, y0): s.a, s.x0, s.y0 = a, x0, y0; s.h, s.w = a.shape
    def region(s, x0, y0, w, h):
        out = np.zeros((h, w), np.float32)
        ax0, ay0 = max(x0, s.x0), max(y0, s.y0); ax1, ay1 = min(x0 + w, s.x0 + s.w), min(y0 + h, s.y0 + s.h)
        if ax1 > ax0 and ay1 > ay0: out[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] = s.a[ay0 - s.y0:ay1 - s.y0, ax0 - s.x0:ax1 - s.x0]
        return out
    def __mul__(s, o):
        if isinstance(o, M): return M(s.a * o.region(s.x0, s.y0, s.w, s.h), s.x0, s.y0)
        return M(s.a * o, s.x0, s.y0)
    __rmul__ = __mul__


def full(a): return M(a.astype(np.float32), 0, 0)


class Lin:
    def __init__(s, c0, c1, x0, y0, x1, y1): s.c0, s.c1 = np.array(c0, np.float32), np.array(c1, np.float32); s.p = (x0 * K, y0 * K, (x1 - x0) * K, (y1 - y0) * K)
    def region(s, x0, y0, w, h):
        yy, xx = np.mgrid[y0:y0 + h, x0:x0 + w].astype(np.float32); px, py, dx, dy = s.p
        u = np.clip(((xx - px) * dx + (yy - py) * dy) / (dx * dx + dy * dy), 0, 1)[..., None]
        return s.c0 * (1 - u) + s.c1 * u


def lin(*a): return Lin(*a)


def _box(pts):
    x0, y0 = np.floor(pts.min(0)).astype(int) - PAD; x1, y1 = np.ceil(pts.max(0)).astype(int) + PAD
    x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(W, x1), min(H, y1); return x0, y0, max(1, x1 - x0), max(1, y1 - y0)


def chaikin(p, it=3):
    p = np.array(p, np.float32)
    for _ in range(it):
        q = np.roll(p, -1, 0); p = np.stack([.75 * p + .25 * q, .25 * p + .75 * q], 1).reshape(-1, 2)
    return p


def mask_poly(*polys, smooth=1.2, round_=None):
    polys = [chaikin(p) if (round_ if round_ is not None else len(p) > 4) else p for p in polys]
    allp = np.concatenate([np.array(p, np.float32) * K for p in polys]); x0, y0, w, h = _box(allp)
    m = np.zeros((h, w), np.uint8)
    for p in polys: cv2.fillPoly(m, [(np.array(p, np.float32) * K - [x0, y0]).astype(np.int32)], 255, cv2.LINE_AA)
    m = m.astype(np.float32) / 255
    return M(cv2.GaussianBlur(m, (0, 0), smooth) if smooth else m, x0, y0)


def mask_ell(cx, cy, rx, ry, ang=0):
    x0, y0, w, h = _box(np.array([[cx - rx, cy - ry], [cx + rx, cy + ry]], np.float32) * K)
    m = np.zeros((h, w), np.uint8); cv2.ellipse(m, (int(cx * K - x0), int(cy * K - y0)), (max(1, int(rx * K)), max(1, int(ry * K))), ang, 0, 360, 255, -1, cv2.LINE_AA)
    return M(cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 1.2), x0, y0)


def _sl(m): return slice(m.y0, m.y0 + m.h), slice(m.x0, m.x0 + m.w)


def _col(col, m):
    if isinstance(col, Lin): return col.region(m.x0, m.y0, m.w, m.h)
    if isinstance(col, np.ndarray) and col.ndim == 3: return col[m.y0:m.y0 + m.h, m.x0:m.x0 + m.w]
    return np.array(col, np.float32)


def put(m, col, a=1.):
    if not isinstance(m, M): m = full(m)
    ys, xs = _sl(m); mm = (m.a * a)[..., None]
    C[ys, xs] = C[ys, xs] * (1 - mm) + _col(col, m) * mm
    A[ys, xs] = A[ys, xs] * (1 - mm[..., 0]) + mm[..., 0]


def shade(m, field, k):
    ys, xs = _sl(m)
    f = field.region(m.x0, m.y0, m.w, m.h)[..., 0] if isinstance(field, Lin) else field[ys, xs]
    C[ys, xs] *= (1 + k * f * m.a)[..., None]


def ink(m, w=2.2, col=(22, 18, 16), a=.9):
    e = cv2.morphologyEx((m.a > .5).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((int(w * K), int(w * K)), np.uint8)).astype(np.float32)
    put(M(cv2.GaussianBlur(e, (0, 0), .8), m.x0, m.y0), col, a)


def strokes(m, n, col, ang, L, w, a, spread=1.):
    lay = np.zeros((m.h, m.w), np.float32); ys, xs = np.nonzero(m.a > .6)
    if len(xs) == 0: return
    for _ in range(n):
        i = rng.integers(len(xs)); x, y = xs[i], ys[i]; t = np.deg2rad(ang + rng.normal(0, 12 * spread)); l = L * K * rng.uniform(.5, 1.2)
        cv2.line(lay, (int(x), int(y)), (int(x + np.cos(t) * l), int(y + np.sin(t) * l)), 1., max(1, int(w * K * rng.uniform(.6, 1.3))), cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), w * K * .6) * m.a
    put(M(np.clip(lay, 0, 1), m.x0, m.y0), col, a)


def blur_noise(s, amp=1.):
    n = rng.normal(0, 1, (H // 8, W // 8)).astype(np.float32)
    return cv2.resize(cv2.GaussianBlur(n, (0, 0), s), (W, H)) * amp


