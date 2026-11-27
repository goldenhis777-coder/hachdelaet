"""Обложка владельца: стереть старые надписи, (по желанию) заменить цвет футболки, поставить ровные плашки.

    python3 pipeline/mk/cover_owner.py <out_dir> [--shirt shirt_black.jpg ...] [--lines "БИТКОИН РУХНУЛ|ГДЕ ДНО?"]
Плашки по эскизу владельца: красная с высоким узким шрифтом, под ней по центру жёлтая «ГДЕ ДНО?»; блок не заходит на голову.
Футболка: картинка Nano Banana с другим цветом совмещается с оригиналом (ECC) и вставляется ТОЛЬКО по маске одежды
(MediaPipe selfie multiclass: класс 4 — одежда, минус кожа и волосы), всё остальное — пиксели оригинала."""
import argparse, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
from cover_text import F, RED, YEL, INK, WHITE

D = "samples/royal/cover_owner"
OLD_TEXT = [(20, 40, 1030, 495), (750, 1090, 1820, 1400)]
THUMB = (790, 1050, 960, 1260)      # большой палец за монетой: на красной футболке он красный от огня — в других цветах красим в кожу


def align(img, ref):
    """Совместить img с ref (аффинно, ECC по уменьшенным копиям, без мест старых надписей)."""
    H, W = ref.shape[:2]; s = 0.25
    a = cv2.resize(cv2.cvtColor(ref, cv2.COLOR_RGB2GRAY), None, fx=s, fy=s).astype(np.float32) / 255
    b = cv2.resize(cv2.cvtColor(img, cv2.COLOR_RGB2GRAY), (a.shape[1], a.shape[0])).astype(np.float32) / 255
    m = np.ones_like(a, np.uint8)
    for x0, y0, x1, y1 in OLD_TEXT: m[int(y0 * s):int(y1 * s), int(x0 * s):int(x1 * s)] = 0
    w = np.eye(2, 3, dtype=np.float32)
    _, w = cv2.findTransformECC(a, b, w, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), m, 5)
    w[:, 2] /= s
    big = cv2.resize(img, (W, H), interpolation=cv2.INTER_LANCZOS4)
    return cv2.warpAffine(big, w, (W, H), flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)


_seg = None
def classes(rgb):
    global _seg
    import mediapipe as mp
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision
    if _seg is None:
        _seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
            base_options=mpt.BaseOptions(model_asset_path="models/selfie_multiclass_256x256.tflite"), output_confidence_masks=True))
    r = _seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb)))
    H, W = rgb.shape[:2]
    return [cv2.resize(np.squeeze(np.array(c.numpy_view())), (W, H), interpolation=cv2.INTER_LINEAR) for c in r.confidence_masks]


def shirt_mask(rgb):
    c = classes(rgb)                                       # 0 фон, 1 волосы, 2 кожа тела, 3 лицо, 4 одежда, 5 прочее
    m = np.clip((c[4] - 0.35) / 0.3, 0, 1) * (1 - np.clip((c[2] + c[3] + c[1] - 0.3) / 0.3, 0, 1))
    return m.astype(np.float32)


def base_image(shirt=None):
    orig = np.asarray(Image.open(f"{D}/owner_full.jpg").convert("RGB")); H, W = orig.shape[:2]
    clean = np.asarray(Image.open(f"{D}/notext_aligned.png").convert("RGB").resize((W, H), Image.LANCZOS))
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
    for b in OLD_TEXT: d.rectangle(b, fill=255)
    m = np.asarray(m.filter(ImageFilter.GaussianBlur(10))).astype(np.float32)[..., None] / 255
    base = orig * (1 - m) + clean * m
    if shirt:
        new = align(np.asarray(Image.open(shirt).convert("RGB")), orig)
        b8 = base.astype(np.uint8); cb = classes(b8)
        sm = np.maximum(shirt_mask(b8), shirt_mask(new))
        # остатки красной футболки у края маски (кайма у шеи и по контуру): ярко-красное в оригинале
        # рядом с футболкой — тоже берём из новой картинки
        R, G, B = [base[..., i] for i in range(3)]
        red = np.clip((R - 2.0 * np.maximum(G, B)) / 40, 0, 1) * (R > 90)
        band = cv2.dilate((sm > 0.3).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (81, 81))).astype(np.float32)
        head = np.clip((cb[1] + cb[3] - 0.3) / 0.3, 0, 1)    # кожа шеи сама не проходит по «красному», исключаем только лицо/волосы
        sm = np.maximum(sm, (red * band * (1 - head)).astype(np.float32))
        sm = cv2.GaussianBlur(cv2.dilate(sm, np.ones((5, 5), np.uint8)), (0, 0), 2.5)[..., None]
        base = base * (1 - sm) + new * sm
        x0, y0, x1, y1 = THUMB; roi = base[y0:y1, x0:x1]
        R, G, B = roi[..., 0], roi[..., 1], roi[..., 2]
        red = np.clip((R - 2.0 * np.maximum(G, B) - 10) / 30, 0, 1) * (R > 110)
        red = cv2.GaussianBlur(red.astype(np.float32), (0, 0), 2)[..., None]
        skin = np.median(base[cb[2] > 0.8], axis=0); Y = roi @ [0.3, 0.59, 0.11]
        tone = np.clip(skin[None, None] * (Y / (skin @ [0.3, 0.59, 0.11]))[..., None], 0, 255)
        base[y0:y1, x0:x1] = roi * (1 - red) + tone * red
    return Image.fromarray(base.clip(0, 255).astype(np.uint8)).convert("RGBA")


COND = "assets/fonts/Roboto-VF.ttf"   # Roboto Condensed Black (вариативный: ширина 75, жирность 900) + сжатие → высокие узкие буквы, OFL


def font(kind, size):
    if kind == "cond":
        f = ImageFont.truetype(COND, size); f.set_variation_by_axes([900, 75]); return f
    return F(size, 900)                                    # Montserrat Black


def line_img(text, size, color, kind="mont", squeeze=1.0, track=0.0):
    """Строка на общей базовой линии (а не по рамке букв): картинка, ascent, высота заглавной.
    track — разрядка между буквами в долях высоты заглавной."""
    f = font(kind, size); asc, desc = f.getmetrics()
    cap = -ImageDraw.Draw(Image.new("L", (4, 4))).textbbox((0, 0), "Н", font=f, anchor="ls")[1]
    w = int(f.getlength(text) + track * cap * len(text)) + 8
    im = Image.new("RGBA", (w, asc + desc), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if track:
        x = 4
        for ch in text: d.text((x, asc), ch, font=f, fill=color, anchor="ls"); x += f.getlength(ch) + track * cap
    else:
        d.text((4, asc), text, font=f, fill=color, anchor="ls")
    l, _, r, _ = im.getbbox(); im = im.crop((l, 0, r, im.height))
    return im.resize((max(1, int(im.width * squeeze)), im.height), Image.LANCZOS), asc, cap


def fit_cap(text, target, color, kind, squeeze=1.0, track=0.0):
    """Кегль, при котором высота заглавной = target px."""
    s_ = int(target / 0.72)
    for _ in range(3):
        r = line_img(text, s_, color, kind, squeeze, track); s_ = max(8, int(round(s_ * target / r[2])))
    return line_img(text, s_, color, kind, squeeze, track)


# Пропорции по эскизу владельца 26.11.2026 (всё в долях высоты заглавной C верхней строки):
# красная: высокий узкий шрифт, поля по бокам 0.29C, высота плашки 1.64C; зазор 0.16C;
# жёлтая: под красной ПО ЦЕНТРУ, ширина 0.92 красной, высота 1.29C, заглавные 0.78C, Montserrat Black чуть шире (×1.08)
# с лёгкой разрядкой — текст ≈ 0.78 ширины жёлтой, стоит по центру плашки.
L1 = dict(text="БИТКОИН РУХНУЛ", bg=RED, fg=WHITE, kind="cond", squeeze=0.78, pad_x=0.29, h=1.64)
L2 = dict(text="ГДЕ ДНО?", bg=YEL, fg=INK, kind="mont", cap=0.78, stretch=1.08, h=1.29, w=0.92, fill=0.78)
GAP = 0.16


def plates(im, l1=L1, l2=L2, max_w=0.45, max_bottom=0.46, margin=0.045, avoid=None):
    """Красная плашка слева сверху (отступ слева = отступ сверху), жёлтая — под ней по центру.
    Размер максимальный, при котором блок не шире max_w, не ниже max_bottom и не задевает avoid (маска головы с запасом).
    Текст стоит по центру плашки по заглавным буквам, а не по рамке букв."""
    W, H = im.size; m = int(H * margin)
    k = max(1280 / W, 720 / H); cx = (round(W * k) - 1280) // 2 / k  # обрезка при экспорте 1280×720
    x0 = int(m + cx); C = int(H * 0.16)
    while C > 20:
        t1 = fit_cap(l1["text"], C, l1["fg"], l1["kind"], l1["squeeze"])
        w1 = t1[0].width + 2 * int(l1["pad_x"] * C); h1 = int(l1["h"] * C)
        w2 = int(l2["w"] * w1); h2 = int(l2["h"] * C)
        c2 = l2["cap"] * C; t2 = fit_cap(l2["text"], c2, l2["fg"], l2["kind"], l2["stretch"])
        while t2[0].width + 0.4 * C > w2 and c2 > 0.5 * C:      # короткая верхняя строка: жёлтая не шире 0.92 красной — уменьшаем её текст
            c2 *= 0.95; t2 = fit_cap(l2["text"], c2, l2["fg"], l2["kind"], l2["stretch"])
        nat = t2[0].width; n = len(l2["text"]) - 1
        if nat < l2["fill"] * w2 and n:                    # лёгкая разрядка, чтобы текст занял ~0.78 жёлтой
            t2 = fit_cap(l2["text"], c2, l2["fg"], l2["kind"], l2["stretch"], (l2["fill"] * w2 - nat) / n / t2[2] / l2["stretch"])
        w2 = max(w2, t2[0].width + int(0.4 * C))
        y2 = m + h1 + int(GAP * C); x2 = int(x0 + (w1 - w2) / 2)
        boxes = [(x0, m, w1, h1), (x2, y2, w2, h2)]
        ok = x0 + w1 <= W * max_w and y2 + h2 <= H * max_bottom
        if ok and avoid is not None:
            ok = not any(avoid[y:y + h + 25, x:x + w + 25].any() for x, y, w, h in boxes)
        if ok: break
        C -= 1
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(sh)
    for x, y, w, h in boxes: d.rectangle((x + 10, y + 12, x + w + 10, y + h + 12), fill=(0, 0, 0, 150))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)))
    for (t, asc, cap), (x, y, w, h), L in zip((t1, t2), boxes, (l1, l2)):
        ImageDraw.Draw(im).rectangle((x, y, x + w, y + h), fill=L["bg"])
        im.alpha_composite(t, (int(x + (w - t.width) / 2), int(y + (h + cap) / 2 - asc)))   # по центру, по заглавным
    print(f"заглавная {C}px, плашки {boxes}")
    return im


def object_mask(rgb, min_area=6000):
    """Светлые не-красные крупные пятна (предмет в руке, кисть) — на тёмно-красном фоне с графиком."""
    f = rgb.astype(np.float32); R, G, B = f[..., 0], f[..., 1], f[..., 2]
    m = ((0.3 * R + 0.59 * G + 0.11 * B) > 115) & ~((R > 1.5 * G) & (R > 1.5 * B))
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    keep = np.isin(lab, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= min_area])
    return cv2.dilate(keep.astype(np.uint8), np.ones((31, 31), np.uint8)) > 0


def plates_red(im, lines, max_w=0.56, max_bottom=0.5, margin=0.06, avoid=None, cap=None):
    """Стиль «КОНЕЦ ИИ?» (конкурент, владелец 27.11.2026): каждая строка — своя красная плашка, белый Montserrat Black,
    плашки по левому краю друг под другом, без теней. Кегль максимальный: блок не шире max_w, не ниже max_bottom, мимо головы."""
    W, H = im.size; m = int(H * margin)
    k = max(1280 / W, 720 / H); cx = (round(W * k) - 1280) // 2 / k
    x0 = int(m + cx); C = cap or int(H * 0.13)
    while C > 20:
        ts = [fit_cap(t, C, WHITE, "mont") for t in lines]; px, ph, gap = int(0.34 * C), int(1.62 * C), int(0.16 * C)
        boxes = [(x0, m + j * (ph + gap), t[0].width + 2 * px, ph) for j, t in enumerate(ts)]
        ok = all(x + w <= W * max_w and y + h <= H * max_bottom for x, y, w, h in boxes)
        if ok and avoid is not None: ok = not any(avoid[y:y + h + 25, x:x + w + 25].any() for x, y, w, h in boxes)
        if ok or cap: break                                  # cap — кегль зафиксирован (утверждённый текст не трогаем)
        C -= 1
    for (t, asc, cap), (x, y, w, h) in zip(ts, boxes):
        ImageDraw.Draw(im).rectangle((x, y, x + w, y + h), fill=RED)
        im.alpha_composite(t, (int(x + (w - t.width) / 2), int(y + (h + cap) / 2 - asc)))
    print(f"заглавная {C}px, плашки {boxes}")
    return im


def save(im, out):
    im = im.convert("RGB"); im.save(out.replace(".jpg", "_full.png")); W, H = im.size
    k = max(1280 / W, 720 / H); r = im.resize((round(W * k), round(H * k)), Image.LANCZOS)
    x0, y0 = (r.width - 1280) // 2, (r.height - 720) // 2; r.crop((x0, y0, x0 + 1280, y0 + 720)).save(out, quality=93)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("out_dir"); ap.add_argument("--shirt", action="append", default=[None])
    ap.add_argument("--lines", default="БИТКОИН РУХНУЛ|ГДЕ ДНО?", help="красная|жёлтая")
    ap.add_argument("--base", action="append", help="готовая картинка без текста (напр. правка Nano Banana) — только плашки")
    ap.add_argument("--max-bottom", type=float, default=0.5, help="низ блока плашек, доля высоты (не залезать на предмет в руке)")
    ap.add_argument("--cap", type=int, help="зафиксировать высоту заглавной, px (как в утверждённой обложке)")
    ap.add_argument("--avoid-object", action="store_true", help="не наезжать на светлый предмет в руке (эвристика; надёжнее --max-bottom)")
    ap.add_argument("--style", default="duo", help="duo — красная+жёлтая (эскиз владельца); red — строки на красных плашках (стиль «КОНЕЦ ИИ?»)")
    a = ap.parse_args(); os.makedirs(a.out_dir, exist_ok=True)
    if a.base:                                     # обложка выпуска на готовой базе: плашки по тому же правилу, мимо головы
        t1, t2 = (a.lines.split("|") + [""])[:2]
        for bp in a.base:
            b = Image.open(bp).convert("RGBA"); c = classes(np.asarray(b.convert("RGB")))
            head = cv2.dilate(((c[1] + c[3]) > 0.4).astype(np.uint8), np.ones((41, 41), np.uint8)) > 0
            if a.avoid_object: head |= object_mask(np.asarray(b.convert("RGB")))       # грубо: светлый предмет на тёмном фоне
            out = os.path.join(a.out_dir, "oblozhka_" + os.path.splitext(os.path.basename(bp))[0] + ".jpg")
            if a.style == "red": im = plates_red(b, a.lines.split("|"), max_bottom=a.max_bottom, avoid=head, cap=a.cap)
            else: im = plates(b, dict(L1, text=t1), dict(L2, text=t2), avoid=head)
            save(im, out); print(out)
        sys.exit()
    for sh in a.shirt:
        name = "red" if sh is None else os.path.basename(sh).split(".")[0].replace("shirt_", "")
        t1, t2 = a.lines.split("|")
        b = base_image(sh); c = classes(np.asarray(b.convert("RGB")))
        head = cv2.dilate(((c[1] + c[3]) > 0.4).astype(np.uint8), np.ones((41, 41), np.uint8)) > 0   # волосы+лицо с запасом ~20 px
        save(plates(b, dict(L1, text=t1), dict(L2, text=t2), avoid=head), os.path.join(a.out_dir, f"oblozhka_{name}.jpg")); print(name)
