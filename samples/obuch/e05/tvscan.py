"""MaksFX выпуск 5 — свечи из кадров записей TradingView (Bybit BTCUSDT.P) + привязка к Kraken по форме графика.
Шкала цен — по подписям оси Bybit (не Kraken): цены на экране — значения Bybit, точность ≈ ±10 $ (1 пиксель исходника ≈ 6–9 $)."""
import json, datetime as dt
import numpy as np
from PIL import Image
Y0, Y1 = 150, 1730
SPMIN = 17.0
ROOT = '/home/claude/hachdelaet'


def masks(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (g > r + 30) & (g > 70) & (b > r), (r > g + 50) & (r > 100)


def grid(png, x1=3045):
    a = np.asarray(Image.open(png).convert('RGB')).astype(int)
    G, R = masks(a)
    col = (G | R)[Y0:Y1, :x1].sum(0).astype(float)
    best = (0, 0, 0)
    for s_ in np.arange(SPMIN, 22.0, .005):
        for ph in np.arange(0, s_, .5):
            idx = np.round(ph + np.arange(int((x1 - ph) / s_)) * s_).astype(int)
            v = col[idx].sum()
            if v > best[0]: best = (v, s_, ph)
    _, sp, ph = best
    out = []
    i = int(np.ceil((80 - ph) / sp))
    while ph + i * sp < x1 - 4:
        xc = ph + i * sp; xi = int(round(xc))
        gg = G[Y0:Y1, xi - 1:xi + 2].any(1); rr = R[Y0:Y1, xi - 1:xi + 2].any(1)
        if gg.sum() + rr.sum() > 0:
            c = 'g' if gg.sum() > rr.sum() else 'r'; m = gg if c == 'g' else rr
            ys = np.nonzero(m)[0] + Y0
            M = (G if c == 'g' else R)[Y0:Y1, xi - 4:xi + 5]
            body = np.nonzero(M[:, 0] & M[:, -1])[0] + Y0
            bt, bb = (body.min(), body.max()) if len(body) else (ys.min(), ys.max())
            out.append(dict(i=i, x=round(float(xc), 1), hi=int(ys.min()), lo=int(ys.max()), bt=int(bt), bb=int(bb), c=c))
        i += 1
    return out, float(sp)


def kr(tf):
    d = json.load(open(f'{ROOT}/data/markets/kraken_{tf}.json'))['rows']
    return [(r[0], float(r[1]), float(r[2]), float(r[3]), float(r[4])) for r in d]


def align(cs, tf):
    K = kr(tf); i0 = cs[0]['i']; best = None
    for k in range(-len(cs), len(K)):
        ys, ps = [], []
        for c in cs:
            j = k + c['i'] - i0
            if 0 <= j < len(K): ys += [c['hi'], c['lo']]; ps += [K[j][2], K[j][3]]
        if len(ys) < 80: continue
        A = np.polyfit(ps, ys, 1); res = np.abs(np.polyval(A, ps) - np.array(ys)).mean()
        if best is None or res < best[0]: best = (res, k, A)
    return best, K


def labels(a):
    ax = a[100:1740, 3075:3185]
    txt = (ax.min(-1) > 110) & (np.abs(ax[..., 0] - ax[..., 1]) < 20)
    rows = txt.sum(1) > 2
    out = []; y = 0
    while y < len(rows):
        if rows[y]:
            y2 = y
            while y2 + 1 < len(rows) and rows[y2 + 1]: y2 += 1
            if 12 <= y2 - y <= 30: out.append((y + y2) / 2 + 100)
            y = y2 + 1
        else: y += 1
    return np.array(out)


def scan(png, tf):
    """→ {sp, B (y = B0·цена + B1, по оси Bybit), t0 (unix первой свечи по Kraken), cands}"""
    cs, sp = grid(png)
    (res, k, A), K = align(cs, tf)
    a = np.asarray(Image.open(png).convert('RGB')).astype(int)
    ys = labels(a); pr = (ys - A[1]) / A[0]
    st = [s for s in (100, 200, 250, 400, 500, 1000, 2000, 2500) if abs(s - abs(np.median(np.diff(sorted(pr))))) / s < .25][0]
    P = np.round(pr / st) * st; m = np.ones(len(ys), bool)
    for _ in range(3):
        B = np.polyfit(P[m], ys[m], 1); m = np.abs(np.polyval(B, P) - ys) < 3
    t0 = K[0][0] + (k) * tf * 60 - 0          # время свечи с индексом i0
    for c in cs:
        c['t'] = int(t0 + (c['i'] - cs[0]['i']) * tf * 60)
    print(png, f'Kraken-сдвиг {res:.2f} px; шкала Bybit по {m.sum()} подписям; первая свеча {dt.datetime.utcfromtimestamp(cs[0]["t"])} UTC')
    return dict(sp=sp, B=[float(B[0]), float(B[1])], cands=cs)
