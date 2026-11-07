import sys, numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

def alpha_of(im):
    a = np.asarray(im.convert("RGB")).astype(np.int16)
    wh = (a.min(-1) > 232) & ((a.max(-1) - a.min(-1)) < 22)
    lab, _ = ndimage.label(wh)
    edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    al = np.where(np.isin(lab, list(edge)), 0, 255).astype(np.uint8)
    return al

def rgba(im, al):
    al2 = Image.fromarray(ndimage.grey_erosion(al, size=(2, 2))).filter(ImageFilter.GaussianBlur(.8))
    o = im.convert("RGBA"); o.putalpha(al2); return o

def comps(al, merge=0, min_area=400):
    m = al > 0
    if merge: m2 = ndimage.binary_dilation(m, iterations=merge)
    else: m2 = m
    lab, n = ndimage.label(m2)
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab)):
        area = (lab[sl] == i + 1).sum()
        if area >= min_area: out.append((sl[1].start, sl[0].start, sl[1].stop, sl[0].stop, i + 1))
    return out, lab

if __name__ == "__main__":
    f, merge = sys.argv[1], int(sys.argv[2])
    im = Image.open(f); al = alpha_of(im); cs, _ = comps(al, merge)
    for c in sorted(cs, key=lambda c: (c[1] // 150, c[0])): print(c[:4])
