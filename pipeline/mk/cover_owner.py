"""Обложка владельца: стереть старые надписи, (по желанию) заменить цвет футболки, поставить ровные плашки.

    python3 pipeline/mk/cover_owner.py <out_dir> [--shirt shirt_black.jpg ...] [--lines "БИТКОИН РУХНУЛ|ГДЕ ДНО?"]
Плашки: верх — высокий узкий шрифт на красной, под ней вплотную с того же края «ГДЕ ДНО?» на жёлтой; блок не заходит на голову и огонь монеты.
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


def line_img(text, size, color, kind="mont", squeeze=1.0):
    """Строка на общей базовой линии (а не по рамке букв): возвращает картинку, ascent, высоту заглавной."""
    f = font(kind, size); asc, desc = f.getmetrics(); w = int(f.getlength(text)) + 8
    im = Image.new("RGBA", (w, asc + desc), (0, 0, 0, 0)); ImageDraw.Draw(im).text((4, asc), text, font=f, fill=color, anchor="ls")
    cap = -ImageDraw.Draw(Image.new("L", (4, 4))).textbbox((0, 0), "Н", font=f, anchor="ls")[1]
    l, _, r, _ = im.getbbox(); im = im.crop((l, 0, r, im.height))
    return im.resize((max(1, int(im.width * squeeze)), im.height), Image.LANCZOS), asc, cap


# владелец 26.11.2026 (по своему эскизу): верх — высокий узкий шрифт на красной плашке во всю ширину блока,
# под ней ВПЛОТНУЮ, с того же левого края — «ГДЕ ДНО?» широким жирным (Montserrat Black) на жёлтой, заглавные 0.7 от верхней строки
LINES = [dict(text="БИТКОИН РУХНУЛ", bg=RED, fg=WHITE, kind="cond", cap=1.0, squeeze=0.74, pad_y=0.22),
         dict(text="ГДЕ ДНО?", bg=YEL, fg=INK, kind="mont", cap=0.70, squeeze=1.0, pad_y=0.22)]


def plates(im, lines=LINES, max_w=0.45, max_bottom=0.46, margin=0.045, gap=0, pad_x=0.30, avoid=None):
    """Плашки слева сверху, левый край общий, отступ слева = отступ сверху, между плашками gap (0 — вплотную).
    Размер максимальный, при котором блок не шире max_w, не ниже max_bottom и не задевает avoid (маска головы с запасом).
    Текст стоит по центру плашки по заглавным буквам, а не по рамке букв."""
    W, H = im.size; m = int(H * margin); g = int(H * gap)
    k = max(1280 / W, 720 / H); cx = (round(W * k) - 1280) // 2 / k  # обрезка при экспорте 1280×720 — отступ слева = сверху
    x0 = int(m + cx); cap0 = int(H * 0.16)
    while cap0 > 20:
        boxes, rows, y = [], [], m
        for L in lines:
            target = cap0 * L["cap"]; s_ = int(target / 0.72)
            for _ in range(3):                                # подогнать кегль под нужную высоту заглавной
                r = line_img(L["text"], s_, L["fg"], L["kind"], L["squeeze"]); s_ = max(8, int(round(s_ * target / r[2])))
            r = line_img(L["text"], s_, L["fg"], L["kind"], L["squeeze"])
            h = int(r[2] * (1 + 2 * L["pad_y"])); px = int(pad_x * cap0); w = r[0].width + 2 * px
            boxes.append((x0, y, w, h)); rows.append((r, px)); y += h + g
        ok = max(b[0] + b[2] for b in boxes) <= W * max_w and y - g <= H * max_bottom
        if ok and avoid is not None:
            ok = not any(avoid[y_:y_ + h + 25, x:x + w + 25].any() for x, y_, w, h in boxes)
        if ok: break
        cap0 -= 1
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(sh)
    for x, y, w, h in boxes: d.rectangle((x + 10, y + 12, x + w + 10, y + h + 12), fill=(0, 0, 0, 150))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)))
    for ((t, asc, cap), px), (x, y, w, h), L in zip(rows, boxes, lines):
        ImageDraw.Draw(im).rectangle((x, y, x + w, y + h), fill=L["bg"])
        im.alpha_composite(t, (x + px, int(y + (h + cap) / 2 - asc)))   # заглавные ровно посередине плашки
    print(f"заглавная {cap0}px, плашки {boxes}")
    return im


def save(im, out):
    im = im.convert("RGB"); im.save(out.replace(".jpg", "_full.png")); W, H = im.size
    k = max(1280 / W, 720 / H); r = im.resize((round(W * k), round(H * k)), Image.LANCZOS)
    x0, y0 = (r.width - 1280) // 2, (r.height - 720) // 2; r.crop((x0, y0, x0 + 1280, y0 + 720)).save(out, quality=93)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("out_dir"); ap.add_argument("--shirt", action="append", default=[None])
    ap.add_argument("--lines", default="БИТКОИН РУХНУЛ|ГДЕ ДНО?", help="строки через |, последняя — жёлтая")
    a = ap.parse_args(); os.makedirs(a.out_dir, exist_ok=True)
    for sh in a.shirt:
        name = "red" if sh is None else os.path.basename(sh).split(".")[0].replace("shirt_", "")
        ls = a.lines.split("|"); lines = [dict(LINES[min(i, 1)], text=t) for i, t in enumerate(ls)]
        b = base_image(sh); c = classes(np.asarray(b.convert("RGB")))
        head = cv2.dilate(((c[1] + c[3]) > 0.4).astype(np.uint8), np.ones((41, 41), np.uint8)) > 0   # волосы+лицо с запасом ~20 px
        save(plates(b, lines, avoid=head), os.path.join(a.out_dir, f"oblozhka_{name}.jpg")); print(name)
