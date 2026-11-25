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


def frame_host(out, name):
    src = Image.open("samples/images/fin_host01/base.png").convert("RGB").resize((W, int(W * 768 / 1376)), Image.LANCZOS)
    z = 1.25; im = src.resize((int(W * z), int(src.height * z * H / src.height * 1.0 / 1.0 * src.height / src.height)), Image.LANCZOS) if False else src.resize((int(W * z), int(H * z)), Image.LANCZOS)
    im = im.crop((0, int(0.02 * H * z), W, int(0.02 * H * z) + H)).convert("RGBA")
    g = np.zeros((H, W, 4), np.uint8); g[..., 3] = (np.clip((np.arange(H) - H * 0.55) / (H * 0.45), 0, 1) * 170).astype(np.uint8)[:, None]
    im.alpha_composite(Image.fromarray(g))
    t = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(t); f = F(150, 900)
    d.text((W // 2, 880), "БИТКОИН", font=f, fill=(255, 255, 255, 255), anchor="mm")
    d.text((W // 2, 1010), "В НОЛЬ?", font=f, fill=YEL + (255,), anchor="mm")
    glow = t.filter(ImageFilter.GaussianBlur(18)); im.alpha_composite(glow); im.alpha_composite(glow); im.alpha_composite(t)
    tg(im); im.convert("RGB").save(out, quality=92)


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
    tg(im); im.convert("RGB").save(out, quality=92)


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
    tg(im); im.convert("RGB").save(out, quality=92)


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
    tg(im); im.convert("RGB").save(out, quality=92)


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
    tg(im); im.convert("RGB").save(out, quality=92)


if __name__ == "__main__":
    od = sys.argv[1]; name = sys.argv[2] if len(sys.argv) > 2 else "РЫНКИ"; os.makedirs(od, exist_ok=True)
    frame_host(f"{od}/1_vedushchiy.jpg", name); frame_table(f"{od}/2_tablitsa.jpg", name); frame_reasons(f"{od}/3_prichiny.jpg", name)
    frame_rules(f"{od}/4_pravila.jpg", name); frame_chart(f"{od}/5_grafik.jpg", name); print("ok", od)
