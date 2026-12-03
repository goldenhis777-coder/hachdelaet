"""Шаблоны вставок «Дяди Вани» (по приёмам Линецкого). Каждый шаблон: fn(prm, p) → кадр RGBA 1080×1920,
p — прогресс анимации 0…1 (для скринов p=1). Вставки — на весь кадр БЕЗ Вани (решение владельца 02.12.2026);
элементы «на Ване» (пуш, виджет, ярлыки, поиск, хуки) рисуются поверх кадра ведущего.
Имя шаблона = метка в сценарии: [карточки: …], [счётчик: …] и т.д. (см. REGISTRY внизу)."""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from .kit import (W, H, C, F, col, ease, ease_back, seg, bg_dark, bg_light, grid, host_frame, blurred_host, chroma_cutout, zoom_img,
                  rrect, polyline, text, fit_font, marker, words_line, sub, money, ROOT, repeats)

HOST = "samples/images/vanya_host/vertical.jpg"
HOST_GREEN = "samples/royal/vanya_mont/vanya_green.jpg"

_NOT_SHOWN = {"sub", "key", "img", "fig", "num", "fmt", "ys2", "color2", "host", "host_img", "cut", "zoom", "word_p", "blur", "club_p", "club_at", "stagger", "xs", "ys", "vals", "curve", "dx", "word_y", "rot", "color", "ages", "active"}
def _shown(prm):
    """Весь крупный текст, который вставка показывает на экране."""
    out = []
    def walk(v):
        if isinstance(v, str): out.append(v)
        elif isinstance(v, dict): [walk(x) for x in v.values()]
        elif isinstance(v, (list, tuple)): [walk(x) for x in v]
    for k, v in prm.items():
        if k not in _NOT_SHOWN: walk(v)
    return out

def _host(prm, zoom=1.0, cy=0.42):
    """Кадр ведущего: живой кадр HeyGen (prm['host_img']) или фото; prm['zoom'] — наезд."""
    z = prm.get("zoom", 1.0) * zoom
    if prm.get("host_img") is not None: return zoom_img(prm["host_img"], z, cy)
    return host_frame(prm.get("host", HOST), z, cy)

def _sub(im, prm, mode):
    """Субтитр — только если он не повторяет крупный текст в кадре (правило владельца 02.12.2026)."""
    if prm.get("sub") and not repeats(prm["sub"], _shown(prm)): im = sub(im, prm["sub"], mode, prm.get("key"))
    return im

# ======================= ВСТАВКИ НА ВЕСЬ КАДР (без Вани) =======================

def ribbon(prm, p=1.0):
    """Лента: год/число крупно на жёлтой косой ленте (Линецкий №1). prm: big, sub, key"""
    im = bg_dark(); k = ease(seg(p, 0, 0.5))
    band = Image.new("RGBA", (W + 600, 250), (0, 0, 0, 0))
    ImageDraw.Draw(band).rectangle((0, 0, W + 600, 250), fill=col("yellow"))
    band = text(band, (band.width / 2, 128), prm["big"], fit_font("main", "Black", prm["big"], 200, W - 160), "ink")   # длинное слово ужимаем в кадр
    band = band.rotate(prm.get("rot", 7), expand=True, resample=Image.BICUBIC)
    x = int(-band.width + (W / 2 + band.width / 2) * k) if k < 1 else int(W / 2 - band.width / 2)
    im.alpha_composite(band, (x, int(0.17 * H - band.height / 2 + 60)))
    return _sub(im, prm, "dark")

def stat_card(prm, p=1.0):
    """Карточка-счётчик (Линецкий №2, без персонажа). prm: label, value, unit"""
    im = bg_dark(); k = ease_back(seg(p, 0, 0.45))
    cw, ch = 720 * (0.6 + 0.4 * k), 660 * (0.6 + 0.4 * k); cx, cy = W / 2, 0.40 * H
    if k > 0:
        rrect(im, (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2), 46, fill=(26, 26, 29), outline=(255, 255, 255, 34), width=2, shadow=30)
        if k > 0.9:
            im = text(im, (cx, cy - 225), prm["label"].upper(), F("main", 40, "Bold"), (225, 225, 228), spacing=5)
            v = prm["value"]; f = fit_font("main", "Black", v, 300, 620)
            if f.size < 120 and " " in v:                      # длинное название (книга, фильм) — в две строки, крупнее
                ws = v.split(); cut = min(range(1, len(ws)), key=lambda k: abs(len(" ".join(ws[:k])) - len(" ".join(ws[k:]))))
                l1, l2 = " ".join(ws[:cut]), " ".join(ws[cut:]); f = min((fit_font("main", "Black", s, 150, 620) for s in (l1, l2)), key=lambda x: x.size)
                im = text(im, (cx, cy - 10 - f.size * 0.55), l1, f, "yellow"); im = text(im, (cx, cy - 10 + f.size * 0.55), l2, f, "yellow")
            else: im = text(im, (cx, cy - 10), v, f, "yellow")
            im = text(im, (cx, cy + 215), prm["unit"].upper(), fit_font("main", "ExtraBold", prm["unit"].upper(), 66, 960), "white")
    return _sub(im, prm, "dark")

def line_chart(prm, p=1.0):
    """Живой график + плашка-кнопка + слово сбоку (Линецкий №3, без персонажа).
    prm: xs, ys (настоящие ряды/расчёт), xlab=[лев, прав], vlab=[нач, кон], button, word, color;
    вторая линия (сравнение, №3): ys2, lab2 (подпись у её конца), color2; note — мелкая пометка в углу («схема», если ряд не данные)"""
    im = bg_dark(); box = (110, 420, 970, 1130); im = grid(im, (60, 340, 1020, 1210))
    xs, ys = prm["xs"], prm["ys"]; x0, y0, x1, y1 = box
    allv = list(ys) + list(prm.get("ys2") or []); mn, mx = min(allv), max(allv)
    pts = lambda vs: [(x0 + (x - xs[0]) / (xs[-1] - xs[0]) * (x1 - x0), y1 - (y - mn) / (mx - mn) * (y1 - y0)) for x, y in zip(xs, vs)]
    P = pts(ys)
    q = ease(seg(p, 0, 0.6)); n = max(2, int(len(P) * q))
    c = prm.get("color", "red")
    if prm.get("ys2"):
        P2 = pts(prm["ys2"]); c2 = prm.get("color2", (150, 150, 158))
        im = polyline(im, P2[:n], c2, width=6, glow=0, dot=9)
        if q > 0.95: im = text(im, (P2[0][0] + 10, P2[0][1] + 56), prm["lab2"], F("main", 44, "ExtraBold"), c2, "lm", shadow=8)   # под серой линией в начале
    if prm.get("note"): im = text(im, (x1 + 30, y0 - 50), prm["note"].upper(), F("main", 26, "Bold"), (120, 120, 126), "rm", spacing=4)
    im = polyline(im, P[:n], c, width=7, glow=10, dot=11)
    im = text(im, (x0 - 10, y1 + 70), prm["xlab"][0], F("main", 34, "Bold"), (190, 190, 195), "lm")
    im = text(im, (x1 + 10, y1 + 70), prm["xlab"][1], F("main", 34, "Bold"), (190, 190, 195), "rm")
    im = text(im, (P[0][0] + 10, P[0][1] - 50), prm["vlab"][0], F("main", 44, "ExtraBold"), "white", "lm", shadow=8)
    if q > 0.95:
        vx, vy = (P[len(P) // 2][0] - 40, P[len(P) // 2][1]) if prm.get("ys2") else (P[-1][0] - 34, P[-1][1] + 10)   # с 2 линиями — у обрыва
        im = text(im, (vx, vy), prm["vlab"][1], F("main", 60, "Black"), c, "rm", shadow=8)
    if p > 0.55:
        fb = F("main", 50, "ExtraBold"); kb = ease_back(seg(p, 0.55, 0.75)); bw, bh = (fb.getlength(prm["button"].upper()) + 90) * kb, 108 * kb; bx, by = W / 2, y1 + 200
        rrect(im, (bx - bw / 2, by - bh / 2, bx + bw / 2, by + bh / 2), 22, fill=c, shadow=16)
        if kb > 0.9: im = text(im, (bx, by), prm["button"].upper(), fb, "white")
    if p > 0.7 and prm.get("word"):
        kw = ease(seg(p, 0.7, 0.9)); im = text(im, (-300 + 440 * kw, y0 + 120), prm["word"].upper(), F("main", 80, "Black"), c, "lm", shadow=8)
    return _sub(im, prm, "dark")

def strike(prm, p=1.0):
    """Старая цифра зачёркнута → новая огромная жёлтая (Линецкий №4). prm: head, old, new, tail"""
    im = bg_dark()
    im = text(im, (W / 2, 0.27 * H), prm["head"].upper(), F("main", 46, "ExtraBold"), (235, 235, 238))
    fo = F("main", 64, "Black"); im = text(im, (W / 2, 0.335 * H), prm["old"], fo, (120, 120, 126))
    ks = ease(seg(p, 0.15, 0.4))
    if ks > 0:
        w = fo.getlength(prm["old"]) + 30; yy = 0.335 * H + 4
        rrect(im, (W / 2 - w / 2, yy - 5, W / 2 - w / 2 + w * ks, yy + 5), 4, fill="red")
    kn = ease_back(seg(p, 0.35, 0.65))
    if kn > 0:
        fn = fit_font("main", "Black", prm["new"], int(190 * (0.7 + 0.3 * kn)), 980)
        im = text(im, (W / 2, 0.425 * H), prm["new"], fn, "yellow", shadow=14, sa=200)
    if p > 0.6: im = text(im, (W / 2, 0.51 * H), prm["tail"].upper(), F("main", 60, "ExtraBold"), "white")
    return _sub(im, prm, "dark")

def bars(prm, p=1.0):
    """Столбики «было/стало» (Линецкий №8, без персонажа). prm: title, small, items=[(подпись, значение, цвет)]"""
    im = bg_dark()
    im = text(im, (W / 2, 0.17 * H), prm["title"].upper(), F("main", 50, "ExtraBold"), "white")
    if prm.get("small"): im = text(im, (W / 2, 0.205 * H), prm["small"].upper(), F("main", 28, "Bold"), "grey", spacing=3)
    items = prm["items"]; mx = max(v for _, v, _ in items); n = len(items)
    bw, gap = 270, 150; tot = n * bw + (n - 1) * gap; base = 0.64 * H; hmax = 0.36 * H
    for i, (lab, v, c) in enumerate(items):
        k = ease(seg(p, 0.1 + 0.2 * i, 0.6 + 0.2 * i)); x = W / 2 - tot / 2 + i * (bw + gap); h = max(30, hmax * v / mx) * k
        if k > 0:
            fill = col(c) if c != "grey" else (78, 78, 84, 255)
            glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(glow).rounded_rectangle((x, base - h, x + bw, base), 30, fill=fill[:3] + (120,))
            im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(26)))
            rrect(im, (x, base - h, x + bw, base), 30, fill=fill)
        im = text(im, (x + bw / 2, base + 60), money(v * k) if k < 1 else money(v), F("main", 50, "Black"), c if c != "grey" else "white")
        im = text(im, (x + bw / 2, base + 115), lab.upper(), F("main", 30, "Bold"), "grey", spacing=3)
    return _sub(im, prm, "dark")

def two_cards(prm, p=1.0):
    """Две карточки рядом на размытом кадре + бейдж «×N» (Линецкий №10). prm: left/right={h1,h2,val,num,unit,note}, badge"""
    im = blurred_host(); top, bot = 300, 1300; cw = 440
    vals = [prm["left"]["num"], prm["right"]["num"]]; mx = max(vals)
    for i, (side, dark) in enumerate(((prm["left"], False), (prm["right"], True))):
        k = ease_back(seg(p, 0.05 + 0.15 * i, 0.4 + 0.15 * i))
        if k <= 0: continue
        x0 = W / 2 - 20 - cw if i == 0 else W / 2 + 20; yo = (1 - k) * 120
        bgc, ink, soft = ((14, 14, 16), "white", (170, 170, 175)) if dark else ((252, 252, 252), "ink", (120, 120, 125))
        rrect(im, (x0, top + yo, x0 + cw, bot + yo), 40, fill=bgc, shadow=24)
        cx = x0 + cw / 2
        im = text(im, (cx, top + 70 + yo), side["h1"], F("main", 40, "ExtraBold"), "orange" if not dark else "white")
        im = text(im, (cx, top + 120 + yo), side["h2"], F("main", 40, "ExtraBold"), ink)
        bh = max(26, 420 * side["num"] / mx * ease(seg(p, 0.35, 0.7)))
        rrect(im, (cx - 62, top + 660 - bh + yo, cx + 62, top + 660 + yo), 26, fill=(20, 20, 22) if not dark else (248, 248, 248))
        im = text(im, (cx, top + 745 + yo), side["val"], F("main", 70, "Black"), ink)
        im = text(im, (cx, top + 805 + yo), side["unit"], F("main", 32, "SemiBold"), soft)
        for j, ln in enumerate(side["note"].split("\n")):
            im = text(im, (cx, top + 870 + j * 48 + yo), ln, F("hand", 50), ink)
    kb = ease_back(seg(p, 0.6, 0.8)) if prm.get("badge") else 0      # бейдж необязателен (№3 «юбки»)
    if kb > 0:
        f = F("main", int(70 * kb), "Black"); w = f.getlength(prm["badge"]) + 60
        rrect(im, (W / 2 - w / 2, 660 - 62 * kb, W / 2 + w / 2, 660 + 62 * kb), 22, fill=(252, 252, 252), outline=(14, 14, 16), width=6, rot=8, shadow=14)
        im = text(im, (W / 2, 656), prm["badge"], f, "ink", rot=8)
    return _sub(im, prm, "dark")

def counter(prm, p=1.0):
    """Сцена-счётчик на чёрном + вырезанная фигурка (Линецкий №11).
    prm: label, target, monthly, own, ages=(от,до), note, fig"""
    im = bg_dark(); L = 90
    im = text(im, (L, 330), prm["label"], F("main", 40, "Bold"), "white", "lm")
    im = text(im, (L, 420), money(prm["target"]), F("main", 112, "Black"), "white", "lm")
    k = ease(seg(p, 0.1, 0.85)); share = prm["own"] / prm["target"]
    bx0, by0, bx1, by1 = L, 510, W - L, 600
    rrect(im, (bx0, by0, bx1, by1), 22, outline=(248, 248, 248), width=6)
    fw = (bx1 - bx0 - 24) * share * k
    if fw > 10: rrect(im, (bx0 + 12, by0 + 12, bx0 + 12 + fw, by1 - 12), 12, fill=(248, 248, 248))
    if k >= 0.999:
        rrect(im, (bx0 + 12 + fw + 6, by0 + 12, bx1 - 12, by1 - 12), 12, fill="yellow")
        im = text(im, (bx1 - 30, by1 + 40), "рынок " + money(prm["target"] - prm["own"]), F("main", 32, "ExtraBold"), "yellow", "rm")
    else:
        chip = "+" + money(prm["monthly"]); f = F("main", 30, "ExtraBold"); cwid = f.getlength(chip) + 30; cx = bx0 + 12 + fw
        rrect(im, (cx - cwid, by0 + 20, cx - 4, by1 - 20), 10, fill=(14, 14, 16)); im = text(im, (cx - cwid / 2 - 2, (by0 + by1) / 2), chip, f, "white")
    im = text(im, (L, 650), "внесено своих: " + money(prm["own"] * k), F("main", 36, "ExtraBold"), "white", "lm")
    im = text(im, (L, 712), prm["note"], F("hand", 50), (235, 235, 238), "lm")
    im = text(im, (L, 830), prm.get("age_label", "тебе"), F("main", 40, "Bold"), "white", "lm")
    a0, a1 = prm["ages"]; age = round(a0 + (a1 - a0) * k)
    im = text(im, (L + 30, 940), f"{age} лет", F("main", 150, "Black"), "white", "lm")
    fig = prm.get("fig")
    if fig and os.path.exists(os.path.join(ROOT, fig)):
        fr = Image.open(os.path.join(ROOT, fig)).convert("RGBA")   # вырезанная фигурка (PNG с прозрачностью)
        fr = fr.crop(fr.getbbox()); s = 760 / fr.height; fr = fr.resize((int(fr.width * s), 760), Image.LANCZOS)
        im.alpha_composite(fr, (int(W - 110 - fr.width), 720))
    return _sub(im, prm, "dark")

def item_stat(prm, p=1.0):
    """Предмет на чёрном + огромная цифра (Линецкий №11 без фигурки-человека; №3: помада «+11 %»).
    prm: label (сверху), fig (вырезанный PNG), value (крупно жёлтым; число в нём досчитывается: num, fmt), unit (под цифрой)"""
    im = bg_dark()
    im = text(im, (W / 2, 0.15 * H), prm["label"].upper(), F("main", 46, "ExtraBold"), (225, 225, 228), spacing=4)
    kf = ease_back(seg(p, 0.0, 0.35)); fig = prm.get("fig")
    if kf > 0 and fig and os.path.exists(os.path.join(ROOT, fig)):
        fr = Image.open(os.path.join(ROOT, fig)).convert("RGBA"); fr = fr.crop(fr.getbbox())
        hh = 640 * (0.75 + 0.25 * kf) * (1.0 + 0.04 * p); s = hh / fr.height
        fr = fr.resize((max(1, int(fr.width * s)), max(1, int(hh))), Image.LANCZOS)
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(glow).ellipse((W / 2 - 330, 0.36 * H - 330, W / 2 + 330, 0.36 * H + 330), fill=(255, 190, 0, 46))
        im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(90)))
        im.alpha_composite(fr, (int(W / 2 - fr.width / 2), int(0.36 * H - fr.height / 2)))
    kv = ease_back(seg(p, 0.25, 0.5))
    if kv > 0:
        v = prm["value"]
        if prm.get("num") is not None and p < 0.75: v = prm.get("fmt", "{}").format(round(prm["num"] * ease(seg(p, 0.25, 0.75))))
        f = fit_font("main", "Black", prm["value"], int(250 * (0.7 + 0.3 * kv)), 960)
        im = text(im, (W / 2, 0.66 * H), v, f, "yellow", shadow=14, sa=200)
    if p > 0.5: im = text(im, (W / 2, 0.66 * H + 170), prm["unit"].upper(), F("main", 60, "ExtraBold"), "white")
    return _sub(im, prm, "dark")

def options_light(prm, p=1.0):
    """Светлый экран: варианты карточками, лишние бледнеют с красным крестиком, текущий — в жёлтой рамке (Линецкий №14).
    prm: title, mark, cards=[(номер, крупно, подпись)], active (индекс)"""
    im = bg_light(); f = F("main", 66, "Black")
    tw = f.getlength(prm["title"] + " ") + f.getlength(prm["mark"]) + 36; x = W / 2 - tw / 2
    im = text(im, (x, 0.17 * H), prm["title"], f, "ink", "lm")
    marker(im, (x + f.getlength(prm["title"] + " ") + 18, 0.17 * H), prm["mark"], f, "lm")
    cards = prm["cards"]; act = prm["active"]; cw, ch, gx, gy = 420, 330, 40, 44; X0 = W / 2 - cw - gx / 2; Y0 = 470
    nf = prm.get("new_from", 0)                     # карточки до nf уже были на экране — появляются сразу
    for i, (num, big, lab) in enumerate(cards):
        k = 1.0 if i < nf else ease_back(seg(p, 0.05 * (i - nf), 0.3 + 0.05 * (i - nf)))
        if k <= 0: continue
        r_, c_ = divmod(i, 2); x0 = X0 + c_ * (cw + gx); y0 = Y0 + r_ * (ch + gy)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        rrect(lay, (x0, y0, x0 + cw, y0 + ch), 30, fill=(255, 255, 255), outline="yellow" if i == act else (235, 230, 215), width=7 if i == act else 2, shadow=18)
        if i == act: rrect(lay, (x0 + 22, y0 + 22, x0 + 74, y0 + 74), 12, fill="yellow")
        lay = text(lay, (x0 + 48, y0 + 48), str(num), F("main", 30, "ExtraBold"), "ink")
        lay = text(lay, (x0 + cw / 2, y0 + 160), big, fit_font("main", "Black", big, 76, cw - 50), "ink")
        lay = text(lay, (x0 + cw / 2, y0 + 262), lab.upper(), F("main", 30, "ExtraBold"), (110, 110, 110))
        if i < act:
            fade = 0.42 if (i < act - 1 or p > 0.25) else 1.0
            a = lay.getchannel("A").point(lambda v, f=fade: int(v * f)); lay.putalpha(a)
        im.alpha_composite(lay)
        if i < act and (i < act - 1 or p > 0.25):
            cx, cy = x0 + cw - 20, y0 + 20; rrect(im, (cx - 32, cy - 32, cx + 32, cy + 32), 32, fill="red", shadow=8)
            d = ImageDraw.Draw(im); d.line((cx - 12, cy - 12, cx + 12, cy + 12), fill="white", width=7); d.line((cx - 12, cy + 12, cx + 12, cy - 12), fill="white", width=7)
    return _sub(im, prm, "light")

def _age_axes(im, prm, box):
    x0, y0, x1, y1 = box
    ImageDraw.Draw(im).line((x0, y1, x1, y1), fill=col("ink"), width=5)
    im = text(im, (x0, y1 + 44), prm["ages"][0], F("main", 34, "ExtraBold"), "ink", "lm")
    im = text(im, (x1, y1 + 44), prm["ages"][1], F("main", 34, "ExtraBold"), "ink", "rm")
    return im

def _title2(im, l1, l2, y=0.15 * H, size=62):
    """Заголовок в 2 строки: главное — на жёлтой плашке (правило владельца для светлого экрана)."""
    f = F("main", size, "Black"); im = text(im, (W / 2, y), l1, f, "ink")
    marker(im, (W / 2, y + size * 1.25), l2, f); return im

def age_bars(prm, p=1.0):
    """Светлый график по возрасту: столбики растут (Линецкий №15). prm: l1, l2, label, ages, vals"""
    im = bg_light(); im = _title2(im, prm["l1"], prm["l2"]); box = (90, 560, 990, 1230)
    im = text(im, (box[0], 500), prm["label"].upper(), F("main", 30, "ExtraBold"), (150, 145, 130), "lm")
    vals = prm["vals"]; mx = prm.get("scale", max(vals)); n = len(vals); gap = 18; bw = (box[2] - box[0] - gap * (n - 1)) / n
    for i, v in enumerate(vals):
        k = ease(seg(p, i / n * 0.6, i / n * 0.6 + 0.35)); h = max(12, (box[3] - box[1]) * v / mx) * k
        if k > 0: rrect(im, (box[0] + i * (bw + gap), box[3] - h, box[0] + i * (bw + gap) + bw, box[3]), 10, fill=prm.get("bar", "light_bar"))
    im = _age_axes(im, prm, box)
    if prm.get("end"): im = text(im, (box[2], box[3] - max(12, (box[3] - box[1]) * vals[-1] / mx) - 40), prm["end"], F("main", 40, "Black"), "ink", "rm")
    return _sub(im, prm, "light")

def capital_curve(prm, p=1.0):
    """Тот же график: столбики бледнеют, жёлтая кривая капитала растёт по экспоненте (Линецкий №16).
    prm: l1, l2, label, label2, ages, vals (взносы), curve (капитал по месяцам), end"""
    im = bg_light(); im = _title2(im, prm["l1"], prm["l2"]); box = (90, 600, 990, 1230)
    im = text(im, (box[0], 500), prm["label"].upper(), F("main", 30, "ExtraBold"), (150, 145, 130), "lm")
    im = text(im, (box[0], 545), prm["label2"].upper() + " +", F("main", 30, "ExtraBold"), (226, 176, 0), "lm")
    cur = prm["curve"]; mx = max(cur); vals = prm["vals"]; n = len(vals); gap = 18; bw = (box[2] - box[0] - gap * (n - 1)) / n
    kf = ease(seg(p, 0, 0.3)); hh = box[3] - box[1]
    for i, v in enumerate(vals):  # столбики сжимаются до настоящего масштаба (свои против капитала)
        h0 = hh * v / max(vals); h1 = max(8, hh * v / mx); h = h0 + (h1 - h0) * kf
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); rrect(lay, (box[0] + i * (bw + gap), box[3] - h, box[0] + i * (bw + gap) + bw, box[3]), 10, fill="light_bar")
        lay.putalpha(lay.getchannel("A").point(lambda a: int(a * (1 - 0.35 * kf)))); im.alpha_composite(lay)
    q = ease(seg(p, 0.25, 0.9)); m = max(2, int(len(cur) * q))
    P = [(box[0] + i / (len(cur) - 1) * (box[2] - box[0]), box[3] - hh * v / mx) for i, v in enumerate(cur)][:m]
    im = polyline(im, P, "yellow", width=10)
    im = _age_axes(im, prm, box)
    if q > 0.97: im = text(im, (box[2] - 10, box[1] - 30), prm["end"], F("main", 44, "Black"), "ink", "rm")
    return _sub(im, prm, "light")

def parable(prm, p=1.0):
    """Притча «кино-полоса»: чёрный кадр, заголовок в 2 строки сверху, ожившая рисованная сцена 16:9, мелкие субтитры (Линецкий №17–18).
    prm: l1, l2, img"""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 255)); f = F("main", 56, "ExtraBold")
    im = text(im, (W / 2, 0.255 * H), prm["l1"], f, "white"); im = text(im, (W / 2, 0.255 * H + 68), prm["l2"], f, "yellow")
    il = prm["img"] if isinstance(prm["img"], Image.Image) else Image.open(os.path.join(ROOT, prm["img"]))
    il = il.convert("RGB"); bh = int(W * 9 / 16)
    s = max(W / il.width, bh / il.height); z = 1.0 + 0.06 * p
    il = il.resize((int(il.width * s * z), int(il.height * s * z)), Image.LANCZOS)
    il = il.crop(((il.width - W) // 2, (il.height - bh) // 2, (il.width - W) // 2 + W, (il.height - bh) // 2 + bh))
    im.paste(il, (0, int(0.335 * H)))
    return _sub(im, prm, "strip")

def scene(prm, p=1.0):
    """Вео-сценка на весь кадр (живое кино без Вани) + крупное жёлтое слово + субтитр (первый лист стилей, вариант C).
    prm: img (кадр клипа: путь или PIL), word, sub, key, word_y"""
    src = prm["img"] if isinstance(prm["img"], Image.Image) else Image.open(os.path.join(ROOT, prm["img"]))
    src = src.convert("RGB"); s_ = max(W / src.width, H / src.height) * (1.0 + 0.05 * p)
    src = src.resize((int(src.width * s_), int(src.height * s_)), Image.LANCZOS)
    x0 = (src.width - W) // 2; y0 = (src.height - H) // 2; im = src.crop((x0, y0, x0 + W, y0 + H)).convert("RGBA")
    shade = Image.new("L", (1, H)); [shade.putpixel((0, y), int(115 * max(0, (y / H - 0.5) / 0.5) ** 1.3)) for y in range(H)]
    im.alpha_composite(Image.merge("RGBA", [Image.new("L", (W, H), 0)] * 3 + [shade.resize((W, H))]))
    if prm.get("word"):
        wp = prm.get("word_p", 0.1); k = ease_back(seg(p, wp, wp + 0.2))
        if k > 0:
            f = fit_font("main", "Black", prm["word"], int(190 * (0.7 + 0.3 * k)), 980); y = prm.get("word_y", 0.62) * H
            glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(glow).text((W / 2, y), prm["word"], font=f, fill=(255, 190, 0, 150), anchor="mm")
            im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(22)))
            im = text(im, (W / 2, y), prm["word"], f, "yellow", shadow=12, sa=200)
    return _sub(im, prm, "host")

def band_transition(frame, p=0.5):
    """Переход: жёлтая косая лента проходит через кадр (Линецкий №4, низ кадра)."""
    im = frame.copy(); band = Image.new("RGBA", (W * 2, 420), col("yellow")).rotate(10, expand=True, resample=Image.BICUBIC)
    y = int(H + 200 - (H + 900) * p); im.alpha_composite(band, (-W // 2, y)); return im

# ======================= ЭЛЕМЕНТЫ НА ВАНЕ =======================

_AV = {}
def _avatar(im, cx, cy, r):
    """Круглая аватарка Вани (лицо с фото)."""
    if r not in _AV:
        f = Image.open(os.path.join(ROOT, HOST)).convert("RGB"); fw = f.width
        f = f.crop((int(fw * .32), int(f.height * .22), int(fw * .68), int(f.height * .22) + int(fw * .36))).resize((2 * r, 2 * r), Image.LANCZOS)
        m = Image.new("L", (6 * r, 6 * r), 0); ImageDraw.Draw(m).ellipse((0, 0, 6 * r, 6 * r), fill=255)
        f.putalpha(m.resize((2 * r, 2 * r), Image.LANCZOS)); _AV[r] = f.convert("RGBA")
    im.alpha_composite(_AV[r], (int(cx - r), int(cy - r)))

def community(prm, p=1.0):
    """Концовка, часть 1: «бесплатное сообщество» — заголовок в 2 строки (2-я жёлтая) + синяя плашка TELEGRAM на размытом кадре
    (владелец 02.12.2026: «Дядя Ваня не пиши, просто значок ТГ»; сам логотип Telegram не рисуем — только надпись на плашке).
    prm: l1, l2, badge"""
    im = blurred_host(); k1 = ease_back(seg(p, 0.0, 0.25)); k2 = ease_back(seg(p, 0.15, 0.45))
    f1 = fit_font("cond", "Bold", prm["l1"], 120, 990); f2 = fit_font("cond", "Bold", prm["l2"], 120, 990); y = 0.30 * H
    if k1 > 0:
        im = text(im, (W / 2, y), prm["l1"], f1, "white", shadow=14, sa=220)
        im = text(im, (W / 2, y + f1.size * 1.05), prm["l2"], f2, "yellow", shadow=14, sa=220)
    if k2 > 0:
        fb = F("main", int(72 * (0.6 + 0.4 * k2)), "Black"); lab = prm.get("badge", "TELEGRAM"); bw = fb.getlength(lab) + 120 * k2
        cy = 0.52 * H; bh = 140 * k2
        rrect(im, (W / 2 - bw / 2, cy - bh / 2, W / 2 + bw / 2, cy + bh / 2), bh / 2, fill=(42, 171, 238), shadow=26)
        if k2 > 0.9: im = text(im, (W / 2, cy), lab, fb, "white")
    return _sub(im, prm, "dark")

def club_end(prm, p=1.0):
    """Концовка (правка партнёра 03.12.2026): на экране именно «ПИШИ +» крупно, «в комментарии» курсивом; на словах про клуб сверху
    «ЗАКРЫТЫЙ КЛУБ / В ТЕЛЕГРАМЕ» (2-я строка жёлтая) + синяя плашка TELEGRAM. Фон — размытый кадр. prm: l1, l2, badge, club_p"""
    prm = dict({"w1": "ПИШИ", "w2": "в комментарии", "code": "+", "l1": "ЗАКРЫТЫЙ КЛУБ", "l2": "В ТЕЛЕГРАМЕ", "badge": "TELEGRAM"}, **prm)
    im = blurred_host(); cp = prm.get("club_p", 0.35)
    k1, k2, k3 = (ease_back(seg(p, a, a + 0.12)) for a in (0.0, 0.06, 0.12))
    if not prm.get("stagger"):          # владелец 03.12.2026: «в конце сразу давай весь текст красиво» — всё появляется разом
        k1 = k2 = k3 = ease_back(seg(p, 0.0, 0.12)); cp = -0.1
    fa, fc = F("main", 170, "Black"), F("main", 330, "Black"); gap = 40
    wa = fa.getlength(prm["w1"]); bb = fc.getbbox(prm["code"]); wc = bb[2] - bb[0]; x0 = W / 2 - (wa + gap + wc) / 2
    if k1 > 0: im = text(im, (x0 + wa / 2, 0.55 * H), prm["w1"], F("main", int(170 * (0.6 + 0.4 * k1)), "Black"), "white", shadow=18, sa=230)
    if k2 > 0: im = text(im, (x0 + wa + gap + wc / 2, 0.545 * H), prm["code"], F("main", int(330 * (0.5 + 0.5 * k2)), "Black"), "yellow", shadow=18, sa=230)
    if k3 > 0: im = text(im, (W / 2, 0.655 * H), prm["w2"], F("serif_it", int(86 * (0.6 + 0.4 * k3)), "Italic"), "white", shadow=16, sa=230)
    kc = ease_back(seg(p, cp, cp + 0.15)); kb = ease_back(seg(p, cp + 0.1, cp + 0.25))
    if kc > 0:
        f1 = fit_font("cond", "Bold", prm["l1"], int(118 * (0.7 + 0.3 * kc)), 990); f2 = fit_font("cond", "Bold", prm["l2"], int(118 * (0.7 + 0.3 * kc)), 990)
        im = text(im, (W / 2, 0.19 * H), prm["l1"], f1, "white", shadow=14, sa=220)
        im = text(im, (W / 2, 0.19 * H + f1.size * 1.05), prm["l2"], f2, "yellow", shadow=14, sa=220)
    if kb > 0:
        fb = F("main", int(62 * (0.6 + 0.4 * kb)), "Black"); bw = fb.getlength(prm["badge"]) + 110 * kb; cy = 0.365 * H; bh = 124 * kb
        rrect(im, (W / 2 - bw / 2, cy - bh / 2, W / 2 + bw / 2, cy + bh / 2), bh / 2, fill=(42, 171, 238), shadow=24)
        if kb > 0.9: im = text(im, (W / 2, cy), prm["badge"], fb, "white")
    return _sub(im, prm, "dark")

def cta_comment(prm, p=1.0):
    """Финал как у КриптоБоша: поверх Вани стопкой «напиши / в комментариях / КОД» (жёлтый жирный, белый курсив, крупное
    число), субтитры идут дальше («и всё пришлю»). prm: l1, l2, code"""
    prm = dict({"l1": "напиши", "l2": "в комментариях"}, **prm)     # чтобы субтитр не повторял крупный текст
    im = blurred_host() if prm.get("blur") else _host(prm); cy = prm.get("y", 0.50) * H
    k1, k2, k3 = (ease_back(seg(p, a, a + 0.18)) for a in (0.0, 0.12, 0.24))
    if k1 > 0: im = text(im, (W / 2, cy), prm["l1"], F("main", int(96 * (0.6 + 0.4 * k1)), "Black"), "yellow", shadow=16, sa=230)
    if k2 > 0: im = text(im, (W / 2, cy + 92), prm["l2"], F("serif_it", int(88 * (0.6 + 0.4 * k2)), "Italic"), "white", shadow=16, sa=230)
    big = 300 if len(prm["code"]) == 1 else 190                       # «+» крупнее: знак в шрифте мелкий
    if k3 > 0: im = text(im, (W / 2, cy + 238 + (40 if big > 190 else 0)), prm["code"], F("main", int(big * (0.5 + 0.5 * k3)), "Black"), "white", shadow=18, sa=230)
    return _sub(im, prm, "host")

def host_plain(prm, p=1.0):
    im = _host(prm); return _sub(im, prm, "host")

def hook_digit(prm, p=1.0):
    """Хук: огромная цифра ЗА головой (Ваня вырезан поверх), заголовок в 2 строки узким шрифтом, 2-я жёлтая (Линецкий №13)."""
    im = _host(prm); k = ease_back(seg(p, 0, 0.4))
    dig = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dig = text(dig, (W * prm.get("dx", 0.5), H * 0.235), prm["digit"], F("huge", int(720 * (0.8 + 0.2 * k))), "white", shadow=22, sa=150)
    im.alpha_composite(dig)
    if prm.get("cut") is not None: im.alpha_composite(prm["cut"])          # Ваня, вырезанный из кадра HeyGen (маска)
    elif os.path.exists(os.path.join(ROOT, HOST_GREEN)): im.alpha_composite(chroma_cutout(HOST_GREEN, ymax=0.6))
    f1 = fit_font("cond", "Bold", prm["l1"], 150, 990); f2 = fit_font("cond", "Bold", prm["l2"], 150, 990)
    im = text(im, (W / 2, 0.705 * H), prm["l1"], f1, "white", shadow=14, sa=220)
    im = text(im, (W / 2, 0.705 * H + f1.size * 1.05), prm["l2"], f2, "yellow", shadow=14, sa=220)
    return im

def hook_letters(prm, p=1.0):
    """Хук: буквы слова влетают по одной (Линецкий №5). Для скрина берём середину (p≈0.55)."""
    im = _host(prm, 1.08, 0.38); word = prm["word"]; f = F("main", 150, "Black")
    tw = f.getlength(word); x = W / 2 - tw / 2; y = 0.16 * H
    for i, ch in enumerate(word):
        k = ease(seg(p, i / len(word) * 0.7, i / len(word) * 0.7 + 0.3)); w = f.getlength(ch)
        if k > 0:
            off = (1 - k); fx = x + w / 2 + off * (70 + 25 * i); fy = y - off * (170 + 40 * (i % 3))
            fs = F("main", int(150 * (0.8 + 0.2 * k)), "Black")
            im = text(im, (fx, fy), ch, fs, (248, 248, 248, int(255 * min(1, 0.3 + k))), shadow=10, rot=off * (25 if i % 2 else -30))
        x += w
    if p > 0.85 and prm.get("small"): im = text(im, (W / 2, y + 120), prm["small"], F("main", 52, "ExtraBold"), "yellow", shadow=10)
    return _sub(im, prm, "host")

def push(prm, p=1.0):
    """Пуш-уведомление сверху (iOS), выезжает вниз. prm: app, title, time"""
    im = _host(prm); k = ease_back(seg(p, 0, 0.4)); dy = -260 * (1 - k)
    rrect(im, (40, 70 + dy, 1040, 250 + dy), 44, fill=(246, 246, 248, 238), shadow=20)
    rrect(im, (70, 110 + dy, 170, 210 + dy), 24, fill=(26, 26, 30)); rrect(im, (93, 133 + dy, 147, 187 + dy), 27, fill="yellow")
    im = text(im, (120, 160 + dy), "$", F("main", 38, "Black"), (26, 26, 30))
    im = text(im, (200, 124 + dy), prm["app"], F("main", 32, "SemiBold"), (110, 110, 115), "lm")
    im = text(im, (200, 182 + dy), prm["title"], F("main", 46, "ExtraBold"), (20, 20, 22), "lm")
    im = text(im, (1004, 124 + dy), prm.get("time", "сейчас"), F("main", 28, "Medium"), (140, 140, 145), "rm")
    return _sub(im, prm, "host")

def widget(prm, p=1.0):
    """Мини-виджет с графиком у плеча (Линецкий №6). prm: label, ys, value"""
    im = _host(prm); k = ease_back(seg(p, 0, 0.35))
    x0, y0, w, h = 50, 600, 330, 300
    rrect(im, (x0, y0, x0 + w * k, y0 + h * k), 34, fill=(20, 20, 24, 232), shadow=16)
    if k > 0.95:
        im = text(im, (x0 + 30, y0 + 46), prm["label"], F("main", 30, "ExtraBold"), "white", "lm")
        ys = prm["ys"]; mn, mx = min(ys), max(ys); q = ease(seg(p, 0.3, 0.9)); n = max(2, int(len(ys) * q))
        P = [(x0 + 34 + i / (len(ys) - 1) * (w - 68), y0 + h - 40 - (v - mn) / (mx - mn) * (h - 170)) for i, v in enumerate(ys)][:n]
        im = polyline(im, P, "green", width=5, glow=6)
        if q > 0.95 and prm.get("value"): im = text(im, (x0 + 30, y0 + 96), prm["value"], F("main", 40, "Black"), "green", "lm")
    return _sub(im, prm, "host")

def tags(prm, p=1.0):
    """Ярлыки-стикеры столбиком у головы (Линецкий №9). prm: items"""
    im = _host(prm); f = F("main", 44, "Black"); y = prm.get("y", 0.25 * H)
    for i, t in enumerate(prm["items"]):
        k = ease_back(seg(p, i * 0.25, i * 0.25 + 0.25))
        if k <= 0: continue
        w = f.getlength(t) + 50; rot = (-4, 3, -2, 4)[i % 4]; cy = y + i * 104; s = k
        x = W - 34 - w                                   # у правого края, рядом с головой (не на голове)
        rrect(im, (x + w * (1 - s), cy - 42 * s, x + w, cy + 42 * s), 12, fill="yellow" if i == 0 else (250, 250, 250), rot=rot, shadow=10)
        if k > 0.9: im = text(im, (x + w / 2, cy), t, f, "ink", rot=rot)
    return _sub(im, prm, "host")

def search(prm, p=1.0):
    """Поле ввода + курсор мыши (Линецкий №12). prm: query"""
    im = _host(prm); x0, y0, x1, y1 = 50, 180, 1030, 310
    rrect(im, (x0, y0, x1, y1), 55, fill=(252, 252, 252, 245), shadow=18)
    d = ImageDraw.Draw(im); d.ellipse((x0 + 40, (y0 + y1) / 2 - 15, x0 + 70, (y0 + y1) / 2 + 15), outline=(30, 30, 30), width=5)
    q = prm["query"]; n = int(len(q) * ease(seg(p, 0, 0.7)))
    im = text(im, (x0 + 100, (y0 + y1) / 2), q[:n], fit_font("main", "Bold", q, 46, x1 - x0 - 200), (25, 25, 25), "lm")
    cx, cy = x1 - 90, y1 - 20
    arrow = [(cx, cy), (cx, cy + 62), (cx + 16, cy + 47), (cx + 28, cy + 74), (cx + 40, cy + 68), (cx + 28, cy + 42), (cx + 48, cy + 42)]
    d = ImageDraw.Draw(im); d.polygon(arrow, fill=(20, 20, 20), outline=(255, 255, 255), width=3)
    return _sub(im, prm, "host")

# Звуки по приёмам Линецкого (разбор звука 02.12.2026, docs/channels/vanya.md): (p, звук) внутри вставки.
# whoosh — вжух с басом (вход вставки на весь кадр, лента, фото влетает); pop — мягкий «поп» (появилась карточка/надпись);
# boom — низкий бум (хук); thud — короткий низкий удар (столбики, слово-штамп); swish — лёгкий свист (рисуется линия/кривая/кольцо);
# click — щелчок (курсор, кнопка). Звуков немного: по делу, не на каждое слово.
FULL = {"финал-клуб", "сообщество", "лента", "предмет", "карточка", "график", "зачёркнуто", "столбики", "карточки", "счётчик", "варианты", "возраст", "капитал", "притча", "сценка"}
EVENTS = {
    "лента": [(0.0, "whoosh")],
    "карточка": [(0.05, "pop")],
    "график": [(0.02, "swish"), (0.56, "pop"), (0.72, "pop")],
    "зачёркнуто": [(0.15, "swish"), (0.36, "thud")],
    "столбики": [(0.1, "thud"), (0.3, "thud")],
    "карточки": [(0.06, "pop"), (0.21, "pop"), (0.36, "swish"), (0.61, "pop")],
    "счётчик": [(0.1, "swish"), (0.85, "pop")],
    "предмет": [(0.02, "pop"), (0.3, "thud")],
    "варианты": [(0.02, "pop"), (0.26, "click")],
    "возраст": [(0.0, "swish")],
    "капитал": [(0.25, "swish"), (0.9, "pop")],
    "притча": [],
    "сценка": [(0.12, "thud")],
    "хук-цифра": [(0.0, "boom")],
    "хук-буквы": [(i * 0.1, "pop") for i in range(7)],
    "пуш": [(0.0, "pop")],
    "виджет": [(0.0, "pop"), (0.3, "swish")],
    "ярлыки": [(0.0, "pop"), (0.25, "pop"), (0.5, "pop")],
    "поиск": [(0.72, "click")],
    "финал-коммент": [(0.0, "pop"), (0.12, "pop"), (0.24, "thud")],
    "сообщество": [(0.0, "pop"), (0.17, "pop")],
    "финал-клуб": [(0.0, "pop"), (0.06, "thud"), (0.12, "pop")],
}
def sfx_events(name, t0, dur, after_host=True, prm=None):
    """События звука для вставки name, стоящей с t0 длительностью dur: [(сек, звук)]. Вход вставки на весь кадр — whoosh
    (у Линецкого каждый заход графики/сценки — «вжух»); слово в сценке — удар в момент появления слова."""
    ev = list(EVENTS.get(name, []))
    if name == "сценка" and prm and "word_p" in prm: ev = [(prm["word_p"], "thud")]
    if name == "финал-клуб" and prm and prm.get("stagger") and "club_p" in prm: ev += [(prm["club_p"], "pop"), (prm["club_p"] + 0.1, "pop")]
    if name == "финал-клуб" and not (prm and prm.get("stagger")): ev = [(0.0, "pop"), (0.02, "thud")]
    ev = [(t0 + p * dur * 0.8, s) for p, s in ev]
    if name in FULL and not any(s == "whoosh" and abs(t - t0) < 0.05 for t, s in ev): ev.insert(0, (max(0, t0 - 0.12), "whoosh"))
    return ev

REGISTRY = {
    # вставки на весь кадр (без Вани)
    "лента": ribbon, "карточка": stat_card, "график": line_chart, "зачёркнуто": strike, "столбики": bars,
    "карточки": two_cards, "счётчик": counter, "предмет": item_stat, "варианты": options_light, "возраст": age_bars, "капитал": capital_curve,
    "притча": parable, "сценка": scene,
    # на Ване
    "ваня": host_plain, "хук-цифра": hook_digit, "хук-буквы": hook_letters, "пуш": push, "виджет": widget,
    "ярлыки": tags, "поиск": search, "финал-коммент": cta_comment, "сообщество": community, "финал-клуб": club_end,
}
