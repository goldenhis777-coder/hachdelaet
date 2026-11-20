"""long04 — обложка «ЭТО ЛОВУШКА» из картинки владельца (Nano Banana): Мэд в шоке + чашка кофе на мышеловке.
Пересобираем в 4K: Мэд крупнее, мышеловка крупнее под текстом, своя бирка с красной суммой, мягкие тени, красное
свечение-опасность за мышеловкой, линии шока у головы, текст в стиле канала (плотный капс без обводки).
    python3 pipeline/cover_coffee.py <картинка> <outdir>"""
import os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, "assets", "fonts", "Montserrat-VF.ttf")
W, H = 3840, 2160
INK, RED, YEL = (14, 14, 16), (218, 28, 28), (255, 204, 36)


def cond(text, size, col=INK, sx=.78, track=.02, thick=.012):
    """плотный узкий гротеск капсом, как на обложках канала («ВСЕГО СТОЛЬКО?»): Montserrat Black, сжатый по ширине."""
    f = font(size); widths = [f.getlength(c) for c in text]; asc, desc = f.getmetrics(); sw = max(1, int(size * thick))
    im = Image.new("RGBA", (int(sum(widths) + track * size * len(text)) + 40, asc + desc + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 20
    for c, wd in zip(text, widths):
        d.text((x, 20), c, font=f, fill=col + (255,), stroke_width=sw, stroke_fill=col + (255,)); x += wd + track * size
    im = im.crop(im.getbbox())
    return im.resize((int(im.width * sx), im.height), Image.LANCZOS)


def font(sz, w=900):
    f = ImageFont.truetype(FONT, int(sz))
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f


def layers(path):
    src = np.array(ImageEnhance.Contrast(ImageEnhance.Color(Image.open(path).convert("RGB")).enhance(1.12)).enhance(1.04))
    h, w = src.shape[:2]
    ink = (src.min(2) < 238).astype(np.uint8)
    ff = (1 - ink).copy(); m = np.zeros((h + 2, w + 2), np.uint8)
    for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)): cv2.floodFill(ff, m, p, 2)
    fg = (ff != 2).astype(np.uint8)
    n, cc = cv2.connectedComponents(fg, connectivity=8)
    mad_id = cc[400, 560]
    mad = (cc == mad_id)
    obj = fg.astype(bool) & ~mad
    # стираем сгенерированную бирку со шнурком — нарисуем свою, читаемую
    tag = np.zeros((h, w), np.uint8)
    cv2.fillPoly(tag, [np.array([(868, 1300), (985, 1208), (1030, 1188), (1050, 1184), (1060, 1196), (1062, 1246), (965, 1388), (878, 1338)], np.int32)], 1)
    obj &= tag == 0
    n2, c2, st, _ = cv2.connectedComponentsWithStats(obj.astype(np.uint8), connectivity=8)
    keep = np.zeros_like(obj)
    for i in range(1, n2):
        if st[i, cv2.CC_STAT_AREA] > 400: keep |= c2 == i
    def rgba(mask, box):
        mask = mask & ~((src.min(2) > 240) & (box[0] > 600))          # у предметов — без белых «заплаток» внутри петель
        a = cv2.GaussianBlur((mask * 255).astype(np.uint8), (3, 3), 0)
        im = Image.fromarray(np.dstack([src, a]), "RGBA"); return im.crop(box)
    ys, xs = np.nonzero(mad); mb = (xs.min(), ys.min(), xs.max() + 1, h)
    ys, xs = np.nonzero(keep); ob = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    return rgba(mad, mb), mb, rgba(keep, ob), ob


SHIRTS = {  # другая рубашка Мэду на обложке: тон (OpenCV H 0..180), насыщенность, яркость; plaid — клетка
    "blue": None, "green": (62, 1.0, .92), "burgundy": (176, 1.05, .78), "mustard": (22, 1.1, 1.08), "plaid": "plaid",
}


def reshirt(im, kind):
    if not SHIRTS.get(kind): return im
    a = np.array(im); rgb = a[..., :3]
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(np.float32)
    m = (hsv[..., 0] > 95) & (hsv[..., 0] < 130) & (hsv[..., 1] > 70) & (hsv[..., 2] > 40) & (a[..., 3] > 0)
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0
    if SHIRTS[kind] == "plaid":
        v = hsv[..., 2] / max(1., np.median(hsv[..., 2][m]))
        yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
        per = 120; bx = ((xx // (per // 2)) % 2); by = ((yy // (per // 2)) % 2)
        thin = ((xx % per) < 8) | ((yy % per) < 8)
        base = np.array((40, 70, 120), np.float32); light = np.array((120, 150, 196), np.float32); line = np.array((236, 236, 240), np.float32)
        col = np.where(((bx + by) == 0)[..., None], base, np.where(((bx + by) == 2)[..., None], light * .9, (base + light) / 2))
        col = np.where(thin[..., None], line, col) * np.clip(v, .45, 1.25)[..., None]
        rgb2 = rgb.astype(np.float32); rgb2[m] = col[m]
    else:
        h, sk, vk = SHIRTS[kind]
        hsv2 = hsv.copy(); hsv2[..., 0][m] = h; hsv2[..., 1][m] = np.clip(hsv[..., 1][m] * sk, 0, 255); hsv2[..., 2][m] = np.clip(hsv[..., 2][m] * vk, 0, 255)
        rgb2 = cv2.cvtColor(hsv2.astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32)
    a[..., :3] = np.clip(rgb2, 0, 255).astype(np.uint8)
    return Image.fromarray(a, "RGBA")


def shadow(im, blur=40, alpha=.28, dx=26, dy=34):
    a = np.asarray(im.getchannel("A")).astype(np.float32) * alpha
    sh = Image.new("RGBA", (im.width + 4 * blur, im.height + 4 * blur), (0, 0, 0, 0))
    s = Image.fromarray(np.dstack([np.zeros(a.shape + (3,), np.uint8), a.astype(np.uint8)]), "RGBA")
    sh.alpha_composite(s, (2 * blur, 2 * blur)); return sh.filter(ImageFilter.GaussianBlur(blur)), -2 * blur + dx, -2 * blur + dy


def radial(cx, cy, r, col, a):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = np.clip(1 - np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r, 0, 1) ** 1.6 * a
    return Image.fromarray(np.dstack([np.full((H, W, 3), col, np.uint8), (v * 255).astype(np.uint8)]), "RGBA")


def hang_tag(c, ax, ay, text, cx, cy, rot=-10, size=104):
    """бирка: шнурок от точки (ax, ay) на ручке чашки к дырочке бирки; бирка с центром (cx, cy), наклон rot."""
    import math
    f = font(size); tw = f.getlength(text); bw, bh = int(tw + 200), int(size * 1.9)
    lay = Image.new("RGBA", (bw + 40, bh + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    x0, y0, x1, y1 = 20, 20, 20 + bw, 20 + bh
    body = [(x0, y0), (x1 - 70, y0), (x1, (y0 + y1) / 2), (x1 - 70, y1), (x0, y1)]
    d.polygon(body, fill=YEL + (255,), outline=INK + (255,), width=10)
    hx, hy = x1 - 62, (y0 + y1) / 2
    d.ellipse([hx - 20, hy - 20, hx + 20, hy + 20], fill=(255, 255, 255, 255), outline=INK + (255,), width=8)
    d.text(((x0 + x1 - 90) / 2, (y0 + y1) / 2 + 4), text, font=f, fill=RED + (255,), anchor="mm")
    lay2 = lay.rotate(rot, Image.BICUBIC, expand=True)
    # где оказалась дырочка после поворота
    r = math.radians(-rot); ccx, ccy = lay.width / 2, lay.height / 2
    hx2 = ccx + (hx - ccx) * math.cos(r) - (hy - ccy) * math.sin(r) + (lay2.width - lay.width) / 2
    hy2 = ccy + (hx - ccx) * math.sin(r) + (hy - ccy) * math.cos(r) + (lay2.height - lay.height) / 2
    px, py = int(cx - lay2.width / 2), int(cy - lay2.height / 2)
    sh, sx, sy = shadow(lay2, 18, .3, 14, 20)
    c.alpha_composite(sh, (px + sx, py + sy)); c.alpha_composite(lay2, (px, py))
    ImageDraw.Draw(c).line([(ax, ay), (px + hx2, py + hy2)], fill=(40, 32, 28, 255), width=9)


def shock_lines(d, cx, cy, r):
    import math
    for a in (-165, -140, -40, -15):
        ar = math.radians(a)
        d.line([(cx + r * math.cos(ar), cy + r * math.sin(ar)), (cx + (r + 120) * math.cos(ar), cy + (r + 120) * math.sin(ar))], fill=INK, width=22)


def build(path, out, accent=True, shirt="blue"):
    mad, mb, obj, ob = layers(path)
    mad = reshirt(mad, shirt)
    c = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    c.alpha_composite(radial(W / 2, H / 2, 2600, (230, 226, 220), .0))
    edge = Image.new("RGBA", (W, H), (0, 0, 0, 0)); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = np.clip(np.sqrt(((xx - W * .5) / (W * .62)) ** 2 + ((yy - H * .5) / (H * .62)) ** 2) - .55, 0, 1) * .5
    edge = Image.fromarray(np.dstack([np.full((H, W, 3), (214, 210, 204), np.uint8), (v * 255).astype(np.uint8)]), "RGBA"); c.alpha_composite(edge)
    # мышеловка с чашкой — крупно, справа снизу, с красным свечением опасности
    k2 = 1.8; obj = obj.resize((int(obj.width * k2), int(obj.height * k2)), Image.LANCZOS)
    ox, oy = 3700 - obj.width, 2120 - obj.height
    c.alpha_composite(radial(ox + obj.width * .55, oy + obj.height * .72, 1200, (255, 50, 30), .42))
    ell = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(ell).ellipse([ox + 80, oy + obj.height - 120, ox + obj.width + 40, oy + obj.height + 30], fill=(0, 0, 0, 70))
    c.alpha_composite(ell.filter(ImageFilter.GaussianBlur(30)))
    c.alpha_composite(obj, (ox, oy))
    hx, hy = ox + int((1042 - ob[0]) * k2), oy + int((1192 - ob[1]) * k2)       # низ ручки чашки
    # Мэд — крупно слева, обрезан по поясу
    k1 = 2160 * 1.05 / (mb[3] - mb[1]) * 1.18
    mad = mad.resize((int(mad.width * k1), int(mad.height * k1)), Image.LANCZOS)
    mx, my = -120, 70
    sh, sx, sy = shadow(mad, 45, .26)
    c.alpha_composite(sh, (mx + sx, my + sy)); c.alpha_composite(mad, (mx, my))
    hang_tag(c, hx, hy, "3 000 000 ₽", hx - 400, hy + 190, -12, 108)
    d = ImageDraw.Draw(c)
    head_cx, head_cy = mx + int((540 - mb[0]) * k1), my + int((330 - mb[1]) * k1)
    shock_lines(d, head_cx, head_cy - 40, int(225 * k1))
    # текст справа сверху — крупно, шрифт канала
    l1, l2 = cond("ЭТО", 460), cond("ЛОВУШКА", 460, RED if accent else INK)
    maxw = 3790 - 1840
    if l2.width > maxw:
        k = maxw / l2.width; l1 = l1.resize((int(l1.width * k), int(l1.height * k)), Image.LANCZOS); l2 = l2.resize((int(l2.width * k), int(l2.height * k)), Image.LANCZOS)
    cxT = 1840 + maxw / 2
    c.alpha_composite(l1, (int(cxT - l1.width / 2), 90)); c.alpha_composite(l2, (int(cxT - l2.width / 2), 90 + l1.height + 50))
    c = c.convert("RGB"); os.makedirs(out, exist_ok=True)
    name = "cover_long04_" + ("red" if accent else "black") + ("" if shirt == "blue" else "_" + shirt)
    c.save(os.path.join(out, name + ".png"))
    c.resize((1280, 720), Image.LANCZOS).save(os.path.join(out, name + "_1280.jpg"), quality=92)
    return os.path.join(out, name + ".png")


if __name__ == "__main__":
    shirts = sys.argv[3].split(",") if len(sys.argv) > 3 else ["blue"]
    for sh in shirts:
        for acc in (True, False): print(build(sys.argv[1], sys.argv[2], acc, sh))
