"""Мэд в векторе: один раз снимаем контуры с рисунка владельца (assets/mad_full.jpg, 1792x2400)
и раскладываем по частям рига. Глаза, брови и рот стираем — их рисует код (mad_draw.py).
    python3 mad/mad_trace.py   ->  mad/mad_vec.json.gz"""
import gzip, json, os
import numpy as np, cv2
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "assets", "mad_full.jpg")
OUT = os.path.join(ROOT, "mad", "mad_vec.json.gz")

# палитра (снята k-means с рисунка, близкие цвета слиты)
PAL = {0: (22, 22, 20), 1: (64, 107, 158), 2: (244, 171, 129), 3: (34, 35, 34), 4: (62, 50, 44), 5: (55, 84, 124),
       6: (189, 133, 104), 7: (6, 6, 14), 8: (251, 253, 253), 11: (95, 96, 98), 13: (197, 143, 117)}
SKIN, INK, BLUE, BLUE_D, HAIR = 2, 7, 1, 5, 4

# части (координаты рисунка). Шарниры: плечо, локоть, шея.
HEAD = [(560, 0), (1200, 0), (1200, 538), (1004, 540), (962, 556), (957, 606), (881, 722), (803, 606), (798, 556), (760, 540), (560, 538)]
UA_L = [(548, 684), (652, 808), (668, 1000), (656, 1075), (650, 1206), (430, 1206), (430, 690)]
FA_L = [(470, 1199), (640, 1199), (640, 1386), (470, 1386)]
HA_L = [(470, 1386), (618, 1386), (650, 1420), (650, 1580), (470, 1580)]
MIR = lambda P: [(1760 - x, y) for x, y in P]
UA_R = MIR(UA_L)
FA_R = [(1290, 1199), (1120, 1199), (1120, 1393), (1290, 1393)]
HA_R = [(1290, 1393), (1146, 1393), (1118, 1420), (1118, 1580), (1290, 1580)]
HEM = [(0, 1345), (650, 1345), (700, 1370), (800, 1400), (865, 1420), (900, 1420), (1000, 1405), (1105, 1374), (1120, 1352), (1792, 1352), (1792, 2400), (0, 2400)]

ERASE = {  # что рисует код: (тип, параметры)
    "eye_l": ("poly", [(770, 322), (860, 322), (860, 367), (843, 370), (826, 377), (790, 379), (768, 372)]),
    "eye_r": ("poly", [(896, 322), (988, 322), (988, 376), (950, 380), (920, 373), (906, 371), (896, 367)]),
    "brow_l": ("rect", (760, 281, 858, 324)), "brow_r": ("rect", (894, 281, 994, 324)),
    "mouth": ("rect", (816, 478, 940, 499)), "lip": ("rect", (848, 503, 912, 527)),
}


def labels(ref):
    H, W = ref.shape[:2]
    white = (ref.min(2) > 232).astype(np.uint8)
    n, cc = cv2.connectedComponents(white, connectivity=4)
    border = [b for b in np.unique(np.r_[cc[0], cc[-1], cc[:, 0], cc[:, -1]]) if white[cc == b].any()]
    sil = ~(np.isin(cc, border) & (white > 0))
    keys = list(PAL)
    PL = cv2.cvtColor(np.array([PAL[k] for k in keys], np.uint8).reshape(1, -1, 3), cv2.COLOR_RGB2LAB)[0].astype(np.float32)
    lab = cv2.cvtColor(ref, cv2.COLOR_RGB2LAB).astype(np.float32)
    L = np.array(keys, np.uint8)[((lab[..., None, :] - PL[None, None]) ** 2).sum(-1).argmin(-1)]
    lum = ref.mean(2).astype(np.float32)
    med = cv2.medianBlur(lum.astype(np.uint8), 21).astype(np.float32)
    L[(lum < 28) | ((lum < .62 * med) & (lum < 120))] = INK
    cnt = np.stack([cv2.boxFilter((L == k).astype(np.float32), -1, (5, 5)) for k in range(16)], -1)
    mode = cnt.argmax(-1).astype(np.uint8)
    for k in keys:  # мелкие крошки -> цвет соседей
        n, c2, st, _ = cv2.connectedComponentsWithStats((L == k).astype(np.uint8), connectivity=8)
        small = st[:, cv2.CC_STAT_AREA] < 12; small[0] = False
        m = small[c2]; L[m] = mode[m]
    L[~sil] = 255
    dist = cv2.distanceTransform(sil.astype(np.uint8), cv2.DIST_L2, 3)
    L[sil & (dist <= 2.5) & (L != 3)] = INK          # внешний контур везде чёрный (без серой бахромы)
    # цвета палитры = средний цвет рисунка в каждой метке
    pal = {k: tuple(int(v) for v in np.median(ref[L == k], 0)) if (L == k).any() else PAL[k] for k in keys}
    return L, sil, pal


def poly_mask(shape, P):
    m = np.zeros(shape, np.uint8); cv2.fillPoly(m, [np.array(P, np.int32)], 1); return m > 0


def erase_features(L):
    for name, (kind, p) in ERASE.items():
        m = np.zeros(L.shape, np.uint8)
        if kind == "ell": cv2.ellipse(m, (p[0], p[1]), (p[2], p[3]), 0, 0, 360, 1, -1)
        elif kind == "poly": cv2.fillPoly(m, [np.array(p, np.int32)], 1)
        else: cv2.rectangle(m, (p[0], p[1]), (p[2], p[3]), 1, -1)
        L[m > 0] = SKIN


def _smooth(c, sig=1.6):
    """контур с пиксельной «лесенкой» -> плавная кривая (гаусс по кругу)."""
    c = c.reshape(-1, 2).astype(np.float64)
    if len(c) < 8: return c
    r = int(3 * sig); k = np.exp(-.5 * (np.arange(-r, r + 1) / sig) ** 2); k /= k.sum()
    pad = np.vstack([c[-r:], c, c[:r]])
    return np.c_[np.convolve(pad[:, 0], k, "valid"), np.convolve(pad[:, 1], k, "valid")]


def trace(L, mask, eps=.35):
    """контуры каждой метки внутри маски: [(метка, [контур, дыры...])] — заливка по чёт-нечет.
    Трассируем на сетке x2 и чуть расширяем: контур по центрам пикселей иначе съедает полпикселя."""
    out = []
    order = sorted(set(np.unique(L[mask])) - {255}, key=lambda k: -(L[mask] == k).sum())
    k3 = np.ones((3, 3), np.uint8)
    for k in order:
        m = ((L == k) & mask).astype(np.uint8)
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = max(0, ys.min() - 3), ys.max() + 4, max(0, xs.min() - 3), xs.max() + 4
        m2 = cv2.resize(m[y0:y1, x0:x1], None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
        m2 = cv2.dilate(m2, k3)
        cs, hier = cv2.findContours(m2, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        if hier is None: continue
        hier = hier[0]
        conv = lambda c: (cv2.approxPolyDP((_smooth(c) * 8).astype(np.int32), eps * 16, True).reshape(-1, 2) / 16. + [x0 - .25, y0 - .25]).round(2).tolist()
        for i, h in enumerate(hier):
            if h[3] != -1 or len(cs[i]) < 5: continue  # дыра — пойдёт с родителем
            group = [conv(cs[i])]
            j = h[2]
            while j != -1:
                if len(cs[j]) >= 5: group.append(conv(cs[j]))
                j = hier[j][0]
            out.append([int(k), group])
    return out


CUT_FROM = {"torso": 0}   # край тела под рукой: виден, только когда рука отошла


def cuts(m, dist, name):
    """линии разреза (внутри силуэта): там код дорисует контур, чтобы при движении край не был «голым»."""
    if name not in CUT_FROM: return []
    out = []
    for c in cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
        c = c.reshape(-1, 2); ok = (dist[c[:, 1], c[:, 0]] > 7) & (c[:, 1] >= CUT_FROM[name])
        ok &= ~((c[:, 1] < 760) & (c[:, 0] > 740) & (c[:, 0] < 1020))   # у шеи голова всегда под воротником — контур не нужен
        run = []
        for p, k in zip(c.tolist() + c[:1].tolist(), ok.tolist() + ok[:1].tolist()):
            if k: run.append(p)
            elif run:
                if len(run) > 12: out.append(cv2.approxPolyDP(np.array(run, np.int32), 1.0, False).reshape(-1, 2).tolist())
                run = []
        if len(run) > 12: out.append(cv2.approxPolyDP(np.array(run, np.int32), 1.0, False).reshape(-1, 2).tolist())
    return out


def main():
    ref = np.array(Image.open(REF).convert("RGB"))
    L, sil, pal = labels(ref)
    erase_features(L)
    hd = poly_mask(L.shape, HEAD); L[hd & (L == 11)] = 12          # светлые пряди в волосах — свой цвет
    if (L == 12).any(): pal[12] = tuple(int(v) for v in np.median(ref[L == 12], 0))
    sh = L.shape; yy = np.arange(sh[0])[:, None]
    head = poly_mask(sh, HEAD) & sil
    vz = poly_mask(sh, [(786, 540), (974, 540), (974, 606), (882, 744), (786, 606)])
    head |= vz & np.isin(L, [SKIN, 6, 13])                       # кожа в вырезе воротника — вся к шее
    ual, fal, hal, uar, far, har = (poly_mask(sh, P) & sil for P in (UA_L, FA_L, HA_L, UA_R, FA_R, HA_R))
    blue = np.isin(L, [BLUE, BLUE_D])
    for m in (fal, far, hal, har): m &= ~blue & ~head
    ual &= ~fal & ~hal & ~head; uar &= ~far & ~har & ~head
    arms = ual | fal | uar | far | hal | har
    below = poly_mask(sh, HEM)
    legs = sil & below & ~arms & ~head
    torso = sil & ~legs & ~arms & ~head
    parts = {"legs": legs, "head": head, "torso": torso, "ha_l": hal, "ha_r": har, "fa_l": fal, "fa_r": far, "ua_l": ual, "ua_r": uar}
    # нижние слои чуть заходят под верхние (без щелей на стыках)
    k5 = np.ones((7, 7), np.uint8)
    grow = {"legs": torso, "head": torso}
    dist = cv2.distanceTransform(sil.astype(np.uint8), cv2.DIST_L2, 5)
    data = {"size": [sh[1], sh[0]], "pal": {str(k): v for k, v in pal.items()}, "parts": {}}
    for name, m in parts.items():
        mm = m.copy()
        if name in grow: mm |= cv2.dilate(m.astype(np.uint8), k5).astype(bool) & grow[name]
        data["parts"][name] = {"polys": trace(L, mm), "cuts": cuts(m, dist, name)}
    with gzip.open(OUT, "wt") as f: json.dump(data, f, separators=(",", ":"))
    n = sum(len(p["polys"]) for p in data["parts"].values())
    print("ok", OUT, os.path.getsize(OUT) // 1024, "KB,", n, "фигур")
    # контроль разбиения
    vis = np.full(sh + (3,), 255, np.uint8)
    cols = {"legs": (120, 120, 120), "head": (240, 180, 60), "torso": (70, 110, 200), "fa_l": (230, 80, 80), "fa_r": (230, 80, 160), "ha_l": (250, 200, 80), "ha_r": (250, 160, 220), "ua_l": (80, 200, 120), "ua_r": (40, 160, 200)}
    for nm, m in parts.items(): vis[m] = cols[nm]
    Image.fromarray(vis).resize((sh[1] // 3, sh[0] // 3)).save("/tmp/mad_parts.png")


if __name__ == "__main__":
    main()
