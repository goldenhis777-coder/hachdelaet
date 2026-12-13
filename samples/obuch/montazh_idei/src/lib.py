import os, json, subprocess, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = "/home/claude/hachdelaet"
FINAL = f"{ROOT}/episodes/obuch_e02_razgon/render/final.mp4"
OVL = f"{ROOT}/episodes/obuch_e02_razgon/render/overlays"
HEYGEN = "/tmp/e02/heygen/heygen.mp4"
LUT = f"{ROOT}/assets/grade/obrazec_30.cube"
CACHE = "/tmp/mi/cache"; os.makedirs(CACHE, exist_ok=True)
OUT = f"{ROOT}/samples/obuch/montazh_idei"; os.makedirs(OUT, exist_ok=True)
HOSTMAP = {o["name"]: o for o in json.load(open("/tmp/mi/hostmap.json"))}
FACE = (969 / 1920, 298 / 1080)
CROPS = {"wide": (0, 0, 1), "close": (0.1202, 0, 1 / 1.3), "sh1": (0.00694, 0, 1 / 1.35), "sh2": (0.0341, 0.0064, 1 / 1.45)}

BG = (244, 246, 250); INK = (14, 17, 22); INK2 = (58, 63, 71); MUTED = (128, 134, 145)
TEAL = (0, 194, 168); TEAL_V = (47, 230, 203); GREEN = (34, 197, 94); RED = (239, 68, 68); VIOLET = (109, 94, 246); YELLOW = (255, 214, 10)
MONT = "/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf"
INTER = {600: "/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf", 500: "/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf",
         700: "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf", 400: "/usr/share/fonts/opentype/inter/InterDisplay-Regular.otf",
         900: "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"}


@functools.lru_cache(None)
def mont(size, w=900):
    f = ImageFont.truetype(MONT, size); f.set_variation_by_axes([w]); return f


@functools.lru_cache(None)
def inter(size, w=500):
    return ImageFont.truetype(INTER[w], size)


def _ff(args, name):
    p = os.path.join(CACHE, name)
    if not os.path.exists(p):
        subprocess.run(["ffmpeg", "-v", "error", "-y", *args, p], check=True)
    return p


def final(t):
    return Image.open(_ff(["-ss", f"{t:.3f}", "-i", FINAL, "-frames:v", "1"], f"final_{t:.3f}.png")).convert("RGB")


def crop_rect(crop, W, H, z=1.0):
    x0, y0, w = CROPS[crop]
    cw, ch = w * W, w * H
    fx, fy = FACE[0] * W, FACE[1] * H
    nx0, ny0 = x0 * W, y0 * H
    nw, nh = cw / z, ch / z
    return fx - (fx - nx0) / z, fy - (fy - ny0) / z, nw, nh


def host(hs, crop="wide", z=1.0):
    """Чистый ведущий (HeyGen + кроп + LUT, как в render.py) на секунде HeyGen hs."""
    rx, ry, nw, nh = crop_rect(crop, 1920, 1080, z)
    vf = f"crop={nw:.0f}:{nh:.0f}:{rx:.0f}:{ry:.0f},scale=1920:1080:flags=lanczos,lut3d=file={LUT}:interp=tetrahedral"
    return Image.open(_ff(["-ss", f"{hs:.3f}", "-i", HEYGEN, "-frames:v", "1", "-vf", vf], f"hg_{hs:.3f}_{crop}_{z:.3f}.png")).convert("RGB")


def host_at(piece, t_final, z=1.0):
    o = HOSTMAP[piece]
    return host(o["hs"] + (t_final - o["t0"]), o["crop"], z)


def overlay(piece, t_rel):
    return Image.open(_ff(["-ss", f"{t_rel:.3f}", "-i", f"{OVL}/{piece}.mov", "-frames:v", "1"], f"ov_{piece}_{t_rel:.3f}.png")).convert("RGBA")


def plaque():
    """Плашка TG (слой поверх из выпуска) — только верхняя полоса слоя."""
    a = overlay("008_h2e", 2.0)
    m = Image.new("L", a.size, 0); ImageDraw.Draw(m).rectangle((0, 0, 420, 120), fill=255)
    out = Image.new("RGBA", a.size, (0, 0, 0, 0)); out.paste(a, (0, 0), m)
    return out


def with_ov(img, ov):
    b = img.convert("RGBA"); b.alpha_composite(ov); return b.convert("RGB")


_seg = None


def person_mask(rgb_img, feather=2.5):
    global _seg
    import mediapipe as mp
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision
    import cv2
    if _seg is None:
        _seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
            base_options=mpt.BaseOptions(model_asset_path=f"{ROOT}/models/selfie_multiclass_256x256.tflite"), output_confidence_masks=True))
    rgb = np.ascontiguousarray(np.asarray(rgb_img.convert("RGB")))
    r = _seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
    H, W = rgb.shape[:2]
    bg = cv2.resize(np.squeeze(np.array(r.confidence_masks[0].numpy_view())), (W, H), interpolation=cv2.INTER_LINEAR)
    m = np.clip((0.75 - bg) / 0.5, 0, 1)
    m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), feather)
    return Image.fromarray((m * 255).astype(np.uint8), "L")


# ---------------- рисование ----------------
def tw(d, s, f):
    b = d.textbbox((0, 0), s, font=f); return b[2] - b[0]


def text_spaced(d, xy, s, f, fill, sp=0.0):
    x, y = xy
    for ch in s:
        d.text((x, y), ch, font=f, fill=fill); x += tw(d, ch, f) + sp
    return x


def spaced_w(d, s, f, sp):
    return sum(tw(d, ch, f) + sp for ch in s) - sp


def rounded(img, r):
    m = Image.new("L", img.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, img.size[0] - 1, img.size[1] - 1), r, fill=255)
    out = Image.new("RGBA", img.size, (0, 0, 0, 0)); out.paste(img.convert("RGBA"), (0, 0), m); return out


def shadow_paste(canvas, img, xy, r=18, layers=((0, 2, 4, 30), (0, 8, 22, 26), (0, 24, 50, 22))):
    x, y = xy; w, h = img.size
    for dx, dy, blur, a in layers:
        s = Image.new("RGBA", (w + blur * 4, h + blur * 4), (0, 0, 0, 0))
        ImageDraw.Draw(s).rounded_rectangle((blur * 2, blur * 2, blur * 2 + w, blur * 2 + h), r, fill=(20, 30, 50, a))
        s = s.filter(ImageFilter.GaussianBlur(blur / 2))
        canvas.alpha_composite(s, (x - blur * 2 + dx, y - blur * 2 + dy))
    canvas.alpha_composite(rounded(img, r), (x, y))


def new_canvas(h0):
    h = max(h0, 1700)
    c = Image.new("RGBA", (1920, h), BG + (255,))
    d = ImageDraw.Draw(c)
    for y in range(16, h, 32):
        for x in range(16, 1920, 32):
            d.ellipse((x - 1.3, y - 1.3, x + 1.3, y + 1.3), fill=(214, 220, 230))
    return c


def pill(d, xy, s, f, bg, fg, padx=16, pady=8, sp=1.5, anchor="l"):
    w = spaced_w(d, s, f, sp); b = d.textbbox((0, 0), "ЁЙ", font=f); hh = b[3] - b[1]
    x, y = xy
    if anchor == "c": x -= (w + 2 * padx) / 2
    d.rounded_rectangle((x, y, x + w + 2 * padx, y + hh + 2 * pady), (hh + 2 * pady) / 2, fill=bg)
    text_spaced(d, (x + padx, y + pady - b[1]), s, f, fg, sp)
    return x + w + 2 * padx, y + hh + 2 * pady


def header(c, num, title, sub):
    d = ImageDraw.Draw(c)
    pill(d, (72, 56), f"ИДЕЯ {num:02d} ИЗ 12", inter(22, 700), TEAL, (255, 255, 255), sp=2.5)
    d.text((72, 104), title, font=mont(62, 900), fill=INK)
    d.text((72, 186), sub, font=inter(32, 500), fill=INK2)
    return 262


def footer(c, note="Материал: выпуск 2 «Разгон депозита» — реальные кадры. Иллюстрация идеи, не готовый монтаж."):
    d = ImageDraw.Draw(c); h = c.size[1]
    d.text((72, h - 52), note, font=inter(22, 500), fill=MUTED)


def wrap(d, s, f, maxw):
    lines, cur = [], ""
    for w in s.split(" "):
        t = (cur + " " + w).strip()
        if tw(d, t, f) <= maxw or not cur: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines


def caption(d, xy, s, maxw, f=None, fill=INK2, lh=34, center=False):
    f = f or inter(26, 500)
    x, y = xy
    for i, ln in enumerate(wrap(d, s, f, maxw)):
        xx = x + (maxw - tw(d, ln, f)) / 2 if center else x
        d.text((xx, y + i * lh), ln, font=f, fill=fill)
    return y + len(wrap(d, s, f, maxw)) * lh


def arrow(d, x0, y, x1, col=TEAL, w=6, head=16):
    d.line((x0, y, x1 - head, y), fill=col, width=w)
    d.polygon([(x1, y), (x1 - head - 4, y - head + 2), (x1 - head - 4, y + head - 2)], fill=col)


def arrow_v(d, x, y0, y1, col=TEAL, w=6, head=16):
    d.line((x, y0, x, y1 - head), fill=col, width=w)
    d.polygon([(x, y1), (x - head + 2, y1 - head - 4), (x + head - 2, y1 - head - 4)], fill=col)


def label_pill(d, x, y, s, kind):
    st = {"было": ((226, 230, 237), INK2), "стало": (TEAL, (255, 255, 255)), "step": (INK, (255, 255, 255)), "red": (RED, (255, 255, 255)),
          "gray": ((226, 230, 237), INK2), "violet": (VIOLET, (255, 255, 255))}[kind]
    return pill(d, (x, y), s, inter(22, 700), st[0], st[1], sp=2)


def frames_row(c, y, imgs, labels, caps, kinds, gap=64, x0=72, x1=1848, arrows=True, capf=None):
    """Ряд кадров 16:9 одинаковой ширины; над кадром пилюля, под кадром подпись. Возвращает низ."""
    d = ImageDraw.Draw(c)
    n = len(imgs); w = int((x1 - x0 - gap * (n - 1)) / n); h = int(w * 9 / 16)
    bottom = y
    for i, im in enumerate(imgs):
        x = x0 + i * (w + gap)
        if labels[i]: label_pill(d, x, y, labels[i], kinds[i])
        shadow_paste(c, im.convert("RGB").resize((w, h), Image.LANCZOS), (x, y + 52))
        d = ImageDraw.Draw(c)
        if caps and caps[i]:
            bottom = max(bottom, caption(d, (x, y + 52 + h + 18), caps[i], w, f=capf))
        if arrows and i < n - 1:
            arrow(d, x + w + 12, y + 52 + h // 2, x + w + gap - 12)
    return max(bottom, y + 52 + h) + 10, w, h


def save(c, n):
    p = f"{OUT}/idea_{n:02d}.jpg"
    c.convert("RGB").save(p, quality=92, subsampling=0)
    return p


def finish(c, bottom, n):
    h = int(bottom + 96)
    if h > c.size[1]:
        big = new_canvas(h); big.alpha_composite(c.crop((0, 0, 1920, c.size[1] - 40)), (0, 0)); c = big
    c = c.crop((0, 0, 1920, h))
    footer(c)
    return save(c, n)


def audio(t0, t1, sr=4000):
    p = os.path.join(CACHE, f"aud_{t0:.2f}_{t1:.2f}.raw")
    if not os.path.exists(p):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t0}", "-t", f"{t1 - t0}", "-i", FINAL, "-ac", "1", "-ar", str(sr), "-f", "s16le", p], check=True)
    return np.fromfile(p, dtype=np.int16).astype(np.float32) / 32768, sr


def env(a, sr, px_per_s):
    """Огибающая по пикселям (пик)."""
    n = int(len(a) / sr * px_per_s); hop = len(a) / max(1, n)
    return np.array([np.abs(a[int(i * hop):int((i + 1) * hop)]).max() if int((i + 1) * hop) > int(i * hop) else 0 for i in range(n)])


def draw_wave(d, x0, ymid, e, hmax, col, gain=1.6):
    for i, v in enumerate(e):
        hh = max(1.5, min(1.0, v * gain) * hmax)
        d.line((x0 + i, ymid - hh, x0 + i, ymid + hh), fill=col, width=1)


def thumb_fill(img, w, h):
    """Кадр, обрезанный по центру под w×h."""
    W, H = img.size; r = w / h
    if W / H > r: nw = H * r; box = ((W - nw) / 2, 0, (W + nw) / 2, H)
    else: nh = W / r; box = (0, (H - nh) / 2, W, (H + nh) / 2)
    return img.crop(tuple(int(v) for v in box)).resize((max(1, int(w)), max(1, int(h))), Image.LANCZOS)


def fmt_tc(t):
    return f"{int(t // 60)}:{int(t % 60):02d}"


def auto_box(im, y0=210, y1=1000, margin=70, thr=140):
    """16:9-рамка вокруг тёмного/цветного текста на светлой карточке."""
    a = np.asarray(im.convert("L")).astype(np.int16)
    m = a < thr
    m[:y0] = False; m[y1:] = False
    ys, xs = np.nonzero(m)
    x0, x1, yy0, yy1 = xs.min() - margin, xs.max() + margin, ys.min() - margin, ys.max() + margin
    w, h = x1 - x0, yy1 - yy0
    if w / h > 16 / 9: nh = w * 9 / 16; yy0 -= (nh - h) / 2; h = nh
    else: nw = h * 16 / 9; x0 -= (nw - w) / 2; w = nw
    x0 = max(0, min(1920 - w, x0)); yy0 = max(0, min(1080 - h, yy0))
    return (int(x0), int(yy0), int(x0 + w), int(yy0 + h))


PJ = json.load(open("/tmp/mi/pieces.json"))
PIECES = PJ["pieces"]
_s = open(f"{ROOT}/samples/obuch/e02/words.js").read()
WORDS, _ = json.JSONDecoder().raw_decode(_s[_s.index("["):])


def final_to_voice(t):
    p = t * 1.1
    for q in PIECES:
        if q["p0"] <= p < q["p1"]:
            return None if q["gap"] else q["v0"] + (p - q["p0"]), q
    return None, None


def voice_to_final(v):
    gaps = sorted(PJ["gaps"], key=lambda g: g[0])
    return (v + sum(dur for a, dur, gid in gaps if a <= v + 1e-6)) / 1.1


def hs_at_voice(v):
    s = next(s for s in PJ["segs"] if s["voice_final"][0] - .3 <= v <= s["voice_final"][1] + .3)
    return max(0.0, s["heygen"][0] + (v - s["voice_final"][0]) / 1.1 + 0.80)


def words_between(t0, t1):
    out = []
    for w in WORDS:
        f = voice_to_final(w[2])
        if t0 <= f <= t1: out.append((round(f, 2), w[1]))
    return out
