"""Ищет на каждой позе зрачки и рот (для моргания и «говорящего» рта). Пишет assets/face.json."""
import sys, os, json
import numpy as np
from scipy import ndimage as nd
sys.path.insert(0, os.path.dirname(__file__))
from flat import Cast, ROOT_DIR

def detect(img):
    a = np.asarray(img).astype(float)
    lum = a[..., :3].mean(2); al = a[..., 3]
    hh = int(img.height * .33)
    dark = (lum < 80) & (al > 200); dark[hh:] = False
    white = (lum > 215) & (al > 200)
    # зрачки: сплошные тёмные пятна (переживают эрозию), окружённые белым
    er = nd.binary_erosion(dark, iterations=2)
    lab, n = nd.label(er); eyes = []
    for k, sl in enumerate(nd.find_objects(lab), 1):
        ys, xs = sl; h_, w_ = ys.stop - ys.start, xs.stop - xs.start
        area = (lab[sl] == k).sum()
        if not (4 <= area <= 160 and h_ <= 16 and w_ <= 16 and .4 < h_ / max(w_, 1) < 2.6): continue
        cy, cx = (ys.start + ys.stop) / 2, (xs.start + xs.stop) / 2
        y0, y1, x0, x1 = int(cy - 14), int(cy + 14), int(cx - 14), int(cx + 14)
        if white[max(0, y0):y1, max(0, x0):x1].mean() < .25: continue
        eyes.append((cx, cy, area))
    eyes.sort(key=lambda e: -e[2]); best = None
    for i in range(len(eyes)):
        for j in range(i + 1, len(eyes)):
            e1, e2 = eyes[i], eyes[j]; dx = abs(e1[0] - e2[0]); dy = abs(e1[1] - e2[1])
            if 18 < dx < 90 and dy < 14:
                s = e1[2] + e2[2]
                if best is None or s > best[0]: best = (s, e1, e2)
    if not best: return None
    e1, e2 = sorted(best[1:], key=lambda e: e[0])
    ex, ey = (e1[0] + e2[0]) / 2, (e1[1] + e2[1]) / 2; gap = e2[0] - e1[0]
    # рот: тёмный штрих ниже глаз
    dk = (lum < 110) & (al > 200)
    y0, y1 = int(ey + gap * .45), int(ey + gap * 1.35); x0, x1 = int(ex - gap * 1.0), int(ex + gap * 1.0)
    sub = dk[y0:y1, max(0, x0):x1]; lab2, n2 = nd.label(sub, structure=np.ones((3, 3)))
    mouth = None
    if n2:
        sizes = nd.sum(sub, lab2, range(1, n2 + 1)); k = int(np.argmax(sizes)) + 1
        ys, xs = nd.find_objects(lab2)[k - 1]
        if sizes[k - 1] > 15 and xs.stop - xs.start > 8:
            mouth = [max(0, x0) + (xs.start + xs.stop) / 2, y0 + (ys.start + ys.stop) / 2,
                     xs.stop - xs.start, ys.stop - ys.start]
    pr = max(4., min(9., (max(e1[2], e2[2]) ** .5) * .9))
    return {"eyes": [[e1[0], e1[1]], [e2[0], e2[1]]], "r": pr, "mouth": mouth}

if __name__ == "__main__":
    out = {}
    for who, sub in (("A", "poses"), ("B", "poses_b")):
        c = Cast(sub=sub); out[who] = {}
        for f in sorted(os.listdir(os.path.join(ROOT_DIR, "assets", sub))):
            if f.endswith(".png"): out[who][f[:-4]] = detect(c.pose(f[:-4]))
    json.dump(out, open(os.path.join(ROOT_DIR, "assets", "face.json"), "w"), indent=1)
    for w in out:
        for p, v in out[w].items(): print(w, p, "OK" if v and v["mouth"] else v)
