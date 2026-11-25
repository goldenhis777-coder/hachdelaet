"""Макеты нового фирменного стиля (ориентир — монтаж КриптоБоша): светлый фон с названием канала, белые карточки
с тенью, жирный чёрный шрифт, один акцент (жёлтый), инфографика вместо картинок-перебивок.
    python3 pipeline/mk/brand_mock.py <out_dir> [название]"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from mk import layers as L
from mk import chart as C

W, H = 1920, 1080
BG, MARK, INK, YEL, RED, GRN, GREY = (236, 236, 238), (229, 229, 232), (14, 14, 16), (255, 210, 31), (225, 29, 46), (22, 163, 74), (120, 120, 128)
F = L.font


def background(name):
    big = Image.new("RGB", (W * 2, H * 2), BG); d = ImageDraw.Draw(big); f = F(110, 900)
    tw = d.textlength(name + "  ", font=f)
    for row, y in enumerate(range(-200, H * 2 + 200, 150)):
        x = -((row * 260) % int(tw))
        while x < W * 2: d.text((x, y), name, font=f, fill=MARK); x += tw
    big = big.rotate(8, resample=Image.BICUBIC, fillcolor=BG)
    return big.crop((W // 2, H // 2, W // 2 + W, H // 2 + H)).convert("RGBA")


def card(base, box, radius=34, fill=(255, 255, 255), border=None, shadow=True):
    x0, y0, x1, y1 = box
    if shadow:
        sh = Image.new("RGBA", base.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + 14, x1, y1 + 14), radius, fill=(0, 0, 0, 40))
        base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(22)))
    ImageDraw.Draw(base).rounded_rectangle(box, radius, fill=fill, outline=border, width=6 if border else 0)


def num(d, cx, cy, n, r=30, fill=INK, fg=(255, 255, 255)):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill); f = F(int(r * 1.1), 900)
    d.text((cx, cy + 1), str(n), font=f, fill=fg, anchor="mm")


def title(d, text, y=95, size=72, x=None):
    f = F(size, 900)
    if x is None: d.text((W // 2, y), text, font=f, fill=INK, anchor="mm")
    else: d.text((x, y), text, font=f, fill=INK, anchor="lm")


def tg(base):
    x, y, a = L.tag(); base.alpha_composite(Image.fromarray(a), (x, y))


def host_center():
    """Кадр ведущего, ведущий по центру (лицо ≈ середина кадра)."""
    src = Image.open("samples/images/fin_host01/base.png").convert("RGB").resize((W, H), Image.LANCZOS)
    z = 1.25; big = src.resize((int(W * z), int(H * z)), Image.LANCZOS)
    x0 = int(0.17 * W * z) - 0; y0 = int(0.02 * H * z)
    im = big.crop((x0, y0, x0 + W, y0 + H)).convert("RGBA")
    g = np.zeros((H, W, 4), np.uint8); g[..., 3] = (np.clip((np.arange(H) - H * 0.72) / (H * 0.28), 0, 1) * 140).astype(np.uint8)[:, None]
    im.alpha_composite(Image.fromarray(g)); return im


GLOW = 0.3          # сила свечения текста: 0 — только тень


def ease_back(u):
    u = min(max(u, 0), 1); c = 1.9; return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2


def ease_out(u):
    u = min(max(u, 0), 1); return 1 - (1 - u) ** 3


def text_layer(text, size, color, glow=(255, 255, 255), stroke=0):
    f = F(size, 900); d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bb = d0.textbbox((0, 0), text, font=f, stroke_width=stroke); w, h = bb[2] - bb[0] + 120, bb[3] - bb[1] + 120
    t = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(t)
    d.text((60 - bb[0], 60 - bb[1]), text, font=f, fill=color + (255,), stroke_width=stroke, stroke_fill=color + (255,))
    a = t.split()[3]
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0)); sh.putalpha(a.filter(ImageFilter.GaussianBlur(9)).point(lambda v: v * 0.6))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0)); out.alpha_composite(sh, (0, 5))
    if GLOW > 0:   # лёгкое свечение (владелец: «слишком много свечения — не красиво»)
        gl = Image.new("RGBA", (w, h), glow + (0,)); gl.putalpha(a.filter(ImageFilter.GaussianBlur(7)).point(lambda v: min(255, v * GLOW)))
        out.alpha_composite(gl)
    out.alpha_composite(t)
    return out


def put(base, lay, cx, cy, scale=1.0, alpha=1.0, dy=0):
    if alpha <= 0.01 or scale <= 0.01: return
    l = lay.resize((max(1, int(lay.width * scale)), max(1, int(lay.height * scale))), Image.LANCZOS)
    if alpha < 1: l.putalpha(l.split()[3].point(lambda v: int(v * alpha)))
    base.alpha_composite(l, (int(cx - l.width / 2), int(cy - l.height / 2 + dy)))


def kinetic_pop(t, lines):
    """lines: [(текст, кегль, цвет, старт_с)] — слово «выпрыгивает» с отскоком и свечением, следующая строка выезжает снизу."""
    im = host_center(); y = 820
    for k, (txt, size, col, t0) in enumerate(lines):
        u = (t - t0) / 0.32
        if u <= 0: y += size * 0.95; continue
        lay = text_layer(txt, size, col)
        if k == 0: put(im, lay, W / 2, y, scale=0.55 + 0.45 * ease_back(u), alpha=min(1, u * 3))
        else: put(im, lay, W / 2, y, alpha=min(1, u * 2.5), dy=60 * (1 - ease_out(u)))
        y += size * 0.95
    tg(im); return im


def kinetic_count(t, start, end, fmt, sub, t_sub=0.9):
    im = host_center(); u = ease_out(t / 0.9); v = start + (end - start) * u
    lay = text_layer(fmt(v), 190, (255, 255, 255))
    put(im, lay, W / 2, 800, scale=0.85 + 0.15 * ease_back(min(1, t / 0.3)), alpha=min(1, t * 4))
    us = (t - t_sub) / 0.35
    if us > 0: put(im, text_layer(sub, 74, (255, 210, 31)), W / 2, 950, alpha=min(1, us * 2.5), dy=50 * (1 - ease_out(us)))
    tg(im); return im


def kinetic_line(t, parts, size=100, y=985, counter=None, base=None, tag=True):
    """Текст в ОДНУ строку внизу кадра, чтобы не закрывать ведущего (владелец 25.11.2026).
    parts: [(текст, цвет, старт_с)]; первая часть «выпрыгивает», остальные выезжают снизу.
    counter: (start, end, fmt, длительность) — первая часть набегает счётчиком."""
    im = host_center() if base is None else base; f = F(size, 900); d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    texts = [p[0] for p in parts]
    if counter: texts[0] = counter[2](counter[1])
    gap = size * 0.32; ws = [d0.textlength(x, font=f) for x in texts]
    # строка всегда по центру: пока следующее слово «въезжает», группа плавно сдвигается
    vis = [ease_out((t - p[2]) / 0.3) if k else (1.0 if t > p[2] else 0.0) for k, p in enumerate(parts)]
    tot = sum((w + (gap if k else 0)) * v for k, (w, v) in enumerate(zip(ws, vis)))
    x = W / 2 - tot / 2
    for k, ((txt, col, t0), w) in enumerate(zip(parts, ws)):
        u = (t - t0) / 0.3
        if k: x += gap * vis[k]
        cx = x + w / 2; x += w * (vis[k] if k else 1)
        if u <= 0: continue
        if k == 0:
            if counter:
                st, en, fmt, dur = counter; txt = fmt(st + (en - st) * ease_out((t - t0) / dur))
            put(im, text_layer(txt, size, col), cx, y, scale=0.6 + 0.4 * ease_back(u), alpha=min(1, u * 3))
        else:
            put(im, text_layer(txt, size, col), cx, y, alpha=min(1, u * 2.5), dy=45 * (1 - ease_out(u)))
    if tag: tg(im)
    return im


def frame_host(out, name):
    L1 = [("БИТКОИН", 150, (255, 255, 255), 0.0), ("В НОЛЬ?", 150, (255, 210, 31), 0.45)]
    kinetic_pop(1.4, L1).convert("RGB").save(out, quality=92)
    # раскадровка анимации (4 фазы) и короткий ролик
    od = os.path.dirname(out); strip = Image.new("RGB", (960 * 4, 540 * 2), "white")
    for i, t in enumerate((0.08, 0.2, 0.55, 1.2)):
        strip.paste(kinetic_pop(t, L1).convert("RGB").resize((960, 540)), (i * 960, 0))
    pct = lambda v: f"−{abs(v):.0f}%"
    for i, t in enumerate((0.12, 0.35, 0.9, 1.4)):
        strip.paste(kinetic_count(t, 0, -56, pct, "ОТ РЕКОРДА").convert("RGB").resize((960, 540)), (i * 960, 540))
    strip.save(os.path.join(od, "1b_animatsiya_po_shagam.jpg"), quality=88)
    import subprocess
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", os.path.join(od, "1c_animatsiya.mp4")], stdin=subprocess.PIPE)
    for k in range(75): enc.stdin.write(kinetic_pop(k / 30 - 0.3, L1).convert("RGB").tobytes())
    for k in range(75): enc.stdin.write(kinetic_count(k / 30 - 0.2, 0, -56, pct, "ОТ РЕКОРДА").convert("RGB").tobytes())
    enc.stdin.close(); enc.wait()


def frame_table(out, name):
    im = background(name); d = ImageDraw.Draw(im); title(d, "ТАКОЕ УЖЕ БЫЛО")
    x0, y0, x1, y1 = 170, 170, 1750, 1000; card(im, (x0, y0, x1, y1)); d = ImageDraw.Draw(im)
    cols = [(230, "Год"), (520, "Обвал"), (800, "Что случилось"), (1340, "Вернулся к цене")]
    for x, h in cols: d.text((x, 245), h, font=F(34, 800), fill=GREY, anchor="lm")
    rows = [("2014", "−85%", "крах биржи Mt. Gox", "2017"), ("2018", "−84%", "после пузыря 2017-го", "2020"),
            ("март 2020", "−50%", "ковид, за один день", "май 2020"), ("2022", "−77%", "Terra, Celsius, FTX", "2024"),
            ("2026", "−56%", "сейчас", "?")]
    for i, (yr, dd, why, back) in enumerate(rows):
        y = 345 + i * 125
        if i < len(rows) - 1: d.line((210, y + 62, 1710, y + 62), fill=(232, 232, 236), width=3)
        if i == len(rows) - 1: d.rounded_rectangle((200, y - 52, 1720, y + 52), 26, outline=YEL, width=8, fill=(255, 248, 214))
        d.text((230, y), yr, font=F(44, 900), fill=INK, anchor="lm")
        d.text((520, y), dd, font=F(44, 900), fill=RED, anchor="lm")
        d.text((800, y), why, font=F(40, 600), fill=INK, anchor="lm")
        d.text((1340, y), back, font=F(44, 900), fill=GRN if back != "?" else INK, anchor="lm")
    im.convert("RGB").save(out, quality=92)


def frame_reasons(out, name):
    im = background(name); d = ImageDraw.Draw(im); title(d, "ПРИЧИН ЧЕТЫРЕ")
    items = [("Доверие", "С Бинанс увели\n≈ $6 млрд"), ("Уходят фонды", "ETF теряют деньги\n4-ю неделю подряд"),
             ("Главный\nпокупатель\nв минусе", "Strategy держит\n849 тыс. BTC"), ("Продают всё", "Акции ИИ падают,\nдоходности растут")]
    w, gap = 380, 40; x = (W - (4 * w + 3 * gap)) // 2
    for i, (h, s) in enumerate(items):
        box = (x, 250, x + w, 760); act = i == 2
        card(im, box, fill=YEL if act else (255, 255, 255)); d = ImageDraw.Draw(im)
        num(d, x + 70, 330, i + 1, r=36)
        d.multiline_text((x + 40, 400), h, font=F(42, 900), fill=INK, spacing=8)
        d.multiline_text((x + 40, 590), s, font=F(30, 600), fill=INK if act else GREY, spacing=10)
        x += w + gap
    d.text((W // 2, 860), "и они наложились друг на друга", font=F(40, 700), fill=GREY, anchor="mm")
    im.convert("RGB").save(out, quality=92)


def frame_rules(out, name):
    im = background(name); d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = 300, 170, 1620, 930; card(im, (x0, y0, x1, y1)); d = ImageDraw.Draw(im)
    d.multiline_text((x0 + 80, y0 + 70), "Как действуют те,\nкто пережил не один обвал:", font=F(52, 900), fill=INK, spacing=10)
    items = [("Не берут плечо", True), ("Не заходят всей суммой в один день", True), ("Только деньги, которые не нужны годами", False),
             ("Помнят про риск площадки", False)]
    for i, (t, on) in enumerate(items):
        y = y0 + 290 + i * 120; bx = x0 + 90
        d.rounded_rectangle((bx, y - 34, bx + 68, y + 34), 14, fill=YEL if on else (255, 255, 255), outline=INK, width=5)
        if on: d.line([(bx + 15, y + 2), (bx + 30, y + 18), (bx + 55, y - 16)], fill=INK, width=9, joint="curve")
        d.text((bx + 110, y), t, font=F(46, 800 if on else 600), fill=INK if on else GREY, anchor="lm")
    im.convert("RGB").save(out, quality=92)


def frame_chart(out, name):
    im = background(name); d = ImageDraw.Draw(im); title(d, "ЛИНИЯ, КОТОРУЮ НЕЛЬЗЯ СДАВАТЬ", y=118, size=60)
    ch = C.Chart("data/markets/kraken_1440.json", "2026-01-01", "2026-11-24", tf="1D", pad_right=0.14)
    r = ch.render(); base = (Image.fromarray(np.clip(r, 0, 255).astype(np.uint8)) if isinstance(r, np.ndarray) else r).convert("RGBA")
    ann = C.hline(ch, 55000, (225, 29, 46), "55 000", width=6, dash=True, label_side="right")
    base.alpha_composite(Image.fromarray(ann.crop), (int(ann.bx), int(ann.by)))
    x0, y0, x1, y1 = 160, 185, 1760, 1030; card(im, (x0, y0, x1, y1), radius=26); d = ImageDraw.Draw(im)
    d.rounded_rectangle((x0, y0, x1, y0 + 64), 26, fill=(246, 246, 248)); d.rectangle((x0, y0 + 40, x1, y0 + 64), fill=(246, 246, 248))
    for i, c in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))): d.ellipse((x0 + 30 + i * 34, y0 + 22, x0 + 50 + i * 34, y0 + 42), fill=c)
    d.text((x0 + 160, y0 + 32), "BTC/USD · 1D · реальный график, данные Kraken", font=F(26, 600), fill=GREY, anchor="lm")
    cw, chh = x1 - x0 - 40, y1 - y0 - 64 - 30
    pic = base.resize((cw, int(cw * base.height / base.width)), Image.LANCZOS)
    if pic.height > chh: pic = base.resize((int(chh * base.width / base.height), chh), Image.LANCZOS)
    im.alpha_composite(pic, (x0 + 20 + (cw - pic.width) // 2, y0 + 64 + 15))
    im.convert("RGB").save(out, quality=92)


if __name__ == "__main__":
    od = sys.argv[1]; name = sys.argv[2] if len(sys.argv) > 2 else "РЫНКИ"; os.makedirs(od, exist_ok=True)
    frame_host(f"{od}/1_vedushchiy.jpg", name); frame_table(f"{od}/2_tablitsa.jpg", name); frame_reasons(f"{od}/3_prichiny.jpg", name)
    frame_rules(f"{od}/4_pravila.jpg", name); frame_chart(f"{od}/5_grafik.jpg", name); print("ok", od)


# ---------------- новые приёмы (по видео КриптоБоша) ----------------
def person_mask(path="samples/images/fin_host01/base.png"):
    """Маска человека (MediaPipe selfie multiclass, models/*.tflite) — для текста «за ведущим»."""
    import mediapipe as mp, cv2
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision
    rgb = np.asarray(Image.open(path).convert("RGB"))
    opts = vision.ImageSegmenterOptions(base_options=mpt.BaseOptions(model_asset_path="models/selfie_multiclass_256x256.tflite"), output_confidence_masks=True)
    with vision.ImageSegmenter.create_from_options(opts) as seg:
        r = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)); m = 1 - np.array(r.confidence_masks[0].numpy_view())[..., 0]
    m = cv2.GaussianBlur(np.clip((m - 0.35) / 0.3, 0, 1).astype(np.float32), (0, 0), 2)
    return Image.fromarray((m * 255).astype(np.uint8))


def host_center_with_mask():
    src = Image.open("samples/images/fin_host01/base.png").convert("RGB").resize((W, H), Image.LANCZOS)
    msk = person_mask().resize((W, H), Image.LANCZOS)
    z = 1.25; x0 = int(0.17 * W * z); y0 = int(0.02 * H * z)
    a = src.resize((int(W * z), int(H * z)), Image.LANCZOS).crop((x0, y0, x0 + W, y0 + H)).convert("RGBA")
    m = msk.resize((int(W * z), int(H * z)), Image.LANCZOS).crop((x0, y0, x0 + W, y0 + H))
    return a, m


def frame_text_behind(out, left="ГДЕ", right="ДНО?"):
    """Два крупных слова по бокам от головы, низ букв уходит за плечи ведущего."""
    bg, m = host_center_with_mask(); im = bg.copy()
    a = text_layer(left, 250, (255, 255, 255)); b = text_layer(right, 250, (255, 210, 31))
    im.alpha_composite(a, (int(800 - a.width + 60), int(400 - a.height / 2)))
    im.alpha_composite(b, (int(1120 - 60), int(400 - b.height / 2)))
    fg = bg.copy(); fg.putalpha(m); im.alpha_composite(fg)
    tg(im); im.convert("RGB").save(out, quality=92)


def frame_sign_behind(out):
    bg, m = host_center_with_mask(); im = bg.copy()
    s = Image.new("RGBA", (760, 700), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    tri = [(380, 30), (730, 650), (30, 650)]
    d.polygon([(p[0] + 10, p[1] + 16) for p in tri], fill=(0, 0, 0, 110))
    d.polygon(tri, fill=(225, 29, 46)); d.polygon([(380, 110), (650, 600), (110, 600)], fill=(255, 255, 255))
    d.text((380, 430), "−56%", font=F(150, 900), fill=INK, anchor="mm"); d.text((380, 545), "ОТ РЕКОРДА", font=F(46, 900), fill=(225, 29, 46), anchor="mm")
    s = s.resize((600, 553), Image.LANCZOS).rotate(-8, resample=Image.BICUBIC, expand=True); im.alpha_composite(s, (70, 300))
    fg = bg.copy(); fg.putalpha(m); im.alpha_composite(fg)
    tg(im); im.convert("RGB").save(out, quality=92)


def frame_typewriter(out):
    im = host_center(); d = ImageDraw.Draw(im); f = F(52, 900)
    lines = ["1. ПОЧЕМУ ОН УПАЛ", "2. ТАКОЕ УЖЕ БЫЛО?", "3. ГДЕ ДНО"]
    shown = [lines[0], lines[1], lines[2][:7]]
    y = 760
    for i, t in enumerate(shown):
        lay = text_layer(t + ("|" if i == 2 else ""), 52, (255, 255, 255) if i < 2 else (255, 210, 31))
        im.alpha_composite(lay, (60, int(y - 60))); y += 78
    tg(im); im.convert("RGB").save(out, quality=92)


def frame_chapter(out, n=None, text="ТАКОЕ УЖЕ БЫЛО"):      # без «ГЛАВА №N» (владелец 25.11.2026)
    im = Image.new("RGBA", (W, H), (10, 10, 12, 255)); d = ImageDraw.Draw(im)
    for i in range(70):            # «поверхность» из точек
        for j in range(40):
            u, v = i / 69, j / 39
            x = 80 + u * 1500 + v * 260; z = math.sin(u * 7 + v * 3) * 0.5 + math.sin(u * 3 - v * 5) * 0.5
            y = 200 + v * 820 - z * 90 * (0.4 + v)
            r = 1.2 + 2.6 * v; c = int(70 + 120 * v)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(c, c, c + 8, 255))
    gr = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(gr)
    for k in range(18): gd.rectangle((0, 0, W, H), outline=None)
    if n:
        tagb = (1460, 90, 1800, 180); d.rounded_rectangle(tagb, 18, fill=YEL); d.text(((tagb[0] + tagb[2]) / 2, 135), f"ГЛАВА №{n}", font=F(48, 900), fill=INK, anchor="mm")
    put(im, text_layer(text, 120, (255, 255, 255)), W / 2, H / 2 + 20)
    im.convert("RGB").save(out, quality=92)


def frame_counters(out, name):
    im = background(name); d = ImageDraw.Draw(im); title(d, "ЧТО СЛУЧИЛОСЬ ЗА НОЯБРЬ")
    for k, (lab, val, col) in enumerate((("за ноябрь", "−29%", RED), ("от рекорда", "−56%", RED), ("сейчас", "$60 200", INK))):
        x = 190 + k * 530; card(im, (x, 230, x + 480, 560)); d = ImageDraw.Draw(im)
        d.text((x + 240, 300), lab, font=F(38, 700), fill=GREY, anchor="mm"); d.text((x + 240, 440), val, font=F(110, 900), fill=col, anchor="mm")
    card(im, (190, 640, 1730, 900)); d = ImageDraw.Draw(im)
    d.text((260, 705), "Путь от рекорда $126 198 до дна", font=F(40, 800), fill=INK, anchor="lm")
    d.rounded_rectangle((260, 780, 1660, 820), 20, fill=(236, 236, 240)); d.rounded_rectangle((260, 780, 260 + int(1400 * 0.56), 820), 20, fill=RED)
    cx = 260 + int(1400 * 0.56); d.ellipse((cx - 34, 766, cx + 34, 834), fill=YEL, outline=INK, width=4); d.text((cx, 800), "₿", font=F(40, 900), fill=INK, anchor="mm")
    d.text((cx, 862), "56%", font=F(34, 900), fill=RED, anchor="mm")
    im.convert("RGB").save(out, quality=92)
