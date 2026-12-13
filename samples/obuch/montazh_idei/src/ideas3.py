import sys
sys.path.insert(0, "/tmp/mi")
from lib import *


def down_arrow(img, x, y0, y1, col=TEAL_V, w=14, head=34):
    im = img.convert("RGBA"); L = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.line((x, y0, x, y1 - head), fill=col + (255,), width=w)
    d.polygon([(x, y1), (x - head, y1 - head - 8), (x + head, y1 - head - 8)], fill=col + (255,))
    sh = L.filter(ImageFilter.GaussianBlur(8)); sh2 = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh2.paste((0, 0, 0, 120), (0, 0), sh.getchannel("A"))
    im.alpha_composite(sh2); im.alpha_composite(L); return im.convert("RGB")


def idea7():
    tv = Image.open("/tmp/mi/f/tv1h.jpg").convert("RGB")
    box = (190, 850, 1390, 1525)
    f1 = tv.resize((1920, 1080), Image.LANCZOS)
    d1 = ImageDraw.Draw(f1); s = 1920 / 3200
    d1.rounded_rectangle((box[0] * s, box[1] * s, box[2] * s, box[3] * s), 10, outline=TEAL_V, width=6)
    f2 = tv.crop(box).resize((1920, 1080), Image.LANCZOS)
    f2 = down_arrow(f2, 1180, 260, 900)
    cardB_up = final(120.0).crop((980, 40, 1800, 501)).resize((1920, 1080), Image.LANCZOS)
    cardB_dn = final(124.5).crop((980, 40, 1800, 501)).resize((1920, 1080), Image.LANCZOS)
    f3 = down_arrow(cardB_up, 1300, 330, 960)
    c = new_canvas(1100)
    y = header(c, 7, "Склейка по движению (match cut)", "Свеча на графике падает — и в том же направлении «падает» счётчик денег на следующем кадре.")
    y, w, h = frames_row(c, y + 20, [f1, f2, f3, cardB_dn], ["1 · ГРАФИК", "2 · СВЕЧА ВНИЗ", "3 · СКЛЕЙКА → СЧЁТ ВНИЗ", "4 · ИТОГ"],
                         ["TradingView, BTC 1ч: резкое падение.", "Наезд на свечу: движение вниз — стрелка показывает направление.",
                          "Склейка в момент движения: следующий кадр продолжает движение вниз — счёт «Б» падает.", "Счёт «Б»: 0 $."],
                         ["step", "step", "стало", "red"], gap=44)
    # линия склейки между 2 и 3
    d = ImageDraw.Draw(c)
    xc = 72 + 2 * w + 44 + 22; yt = 262 + 20 + 52
    for yy in range(yt - 10, yt + h + 10, 14): d.line((xc, yy, xc, yy + 8), fill=RED, width=4)
    return finish(c, y, 7)


def wave_panel(c, y, e_list, x0, ymid_h, total_px, label):
    pass


def idea8():
    t_zero = 123.103; t0, t1 = t_zero - 4.2, t_zero + 3.0
    a, sr = audio(t0, t1)
    gap = 0.5
    X0, X1 = 72 + 190, 1848; total = (t1 - t0) + gap
    pxs = (X1 - X0) / total
    e = env(a, sr, pxs)
    k = int((t_zero - 0.06 - t0) * pxs)
    c = new_canvas(1300)
    y = header(c, 8, "Тишина перед ответом", "Перед главной цифрой — провал звука на полсекунды; ответ звучит в тишину и запоминается.")
    d = ImageDraw.Draw(c)
    rows = [("БЫЛО · ЦИФРА СРАЗУ", "gray", e, None), ("СТАЛО · 0,5 С ТИШИНЫ ПЕРЕД «НОЛЬ»", "стало", np.concatenate([e[:k], np.zeros(int(gap * pxs)), e[k:]]), k)]
    y += 50
    for lab, kind, ee, kk in rows:
        label_pill(d, 72, y, lab, kind)
        lane = y + 56; lh = 130
        d.text((72, lane + 50), "ГОЛОС", font=inter(22, 700), fill=INK2)
        d.rounded_rectangle((X0, lane, X1, lane + lh), 14, fill=(255, 255, 255))
        if kk is not None:
            xa = X0 + kk; xb = xa + gap * pxs
            d.rectangle((xa, lane + 4, xb, lane + lh - 4), fill=(222, 247, 243))
            d.line((xa, lane + lh + 12, xb, lane + lh + 12), fill=TEAL, width=3)
            for xx in (xa, xb): d.line((xx, lane + lh + 4, xx, lane + lh + 20), fill=TEAL, width=3)
            s = "0,5 с тишины"; d.text(((xa + xb) / 2 - tw(d, s, inter(26, 700)) / 2, lane + lh + 24), s, font=inter(26, 700), fill=(0, 150, 130))
            zx = xb
        else:
            zx = X0 + k
        draw_wave(d, X0 + 4, lane + lh / 2, ee[: int(X1 - X0 - 8)], lh / 2 - 12, INK2)
        # слово «ноль»
        zw = 0.5 * pxs
        draw_wave(d, zx, lane + lh / 2, ee[int(zx - X0 - 4): int(zx - X0 - 4 + zw)], lh / 2 - 12, RED)
        pill(d, (zx + zw / 2, lane - 46), "«НОЛЬ»", inter(20, 700), RED, (255, 255, 255), sp=2, anchor="c")
        d.text((X0 + 14, lane + lh + 8), "«…у первого остаётся девяносто долларов, у второго —»", font=inter(22, 500), fill=MUTED)
        y = lane + lh + 90
    # кадры
    d = ImageDraw.Draw(c)
    y2, w, h = frames_row(c, y + 10, [final(121.5), final(123.4)], ["ДО · СЧЁТ «Б» ЕЩЁ ТАЕТ", "ПОСЛЕ ТИШИНЫ · 0 $"],
                         ["Минусы идут один за другим, голос объясняет.", "Пауза — и на «ноль» цифра становится красной."], ["gray", "red"], gap=72, x0=72 + 220, x1=1848 - 220)
    return finish(c, y2, 8)


def idea9():
    t_rev = 235.136; t0, t1 = t_rev - 5.0, t_rev + 2.5
    a, sr = audio(t0, t1)
    X0, X1 = 72 + 190, 1848; total = t1 - t0; pxs = (X1 - X0) / total
    e = env(a, sr, pxs)
    c = new_canvas(1300)
    y = header(c, 9, "Звуковой подъём перед раскрытием", "Тихий нарастающий звук (подъём) ведёт к моменту, когда карточка раскрывает итог.")
    d = ImageDraw.Draw(c)
    y += 90
    xr = X0 + (t_rev - t0) * pxs
    # голос
    lane = y; lh = 110
    d.text((72, lane + 42), "ГОЛОС", font=inter(22, 700), fill=INK2)
    d.rounded_rectangle((X0, lane, X1, lane + lh), 14, fill=(255, 255, 255))
    draw_wave(d, X0 + 4, lane + lh / 2, e[: int(X1 - X0 - 8)], lh / 2 - 10, INK2)
    d.text((X0 + 14, lane + lh + 6), "«…шесть минусов, и от ста долларов осталось тридцать семь»", font=inter(22, 500), fill=MUTED)
    # SFX: подъём
    lane2 = lane + lh + 60; lh2 = 130
    d.text((72, lane2 + 52), "ЗВУК", font=inter(22, 700), fill=INK2)
    d.rounded_rectangle((X0, lane2, X1, lane2 + lh2), 14, fill=(255, 255, 255))
    rs = xr - 1.6 * pxs
    rng = np.random.default_rng(3)
    for x in range(int(rs), int(xr)):
        t = max(0.0, (x - rs) / (xr - rs)); amp = (t ** 1.8) * (lh2 / 2 - 12) * (0.75 + 0.25 * rng.random())
        d.line((x, lane2 + lh2 / 2 - amp, x, lane2 + lh2 / 2 + amp), fill=TEAL, width=1)
    for x in range(int(xr), int(xr + 0.45 * pxs)):
        t = (x - xr) / (0.45 * pxs); amp = (1 - t) ** 2.5 * (lh2 / 2 - 12) * (0.8 + 0.2 * rng.random())
        d.line((x, lane2 + lh2 / 2 - amp, x, lane2 + lh2 / 2 + amp), fill=VIOLET, width=1)
    d.text((rs, lane2 + lh2 + 8), "подъём ≈ 1,5 с", font=inter(24, 700), fill=(0, 150, 130))
    d.text((xr + 10, lane2 + lh2 + 8), "мягкий удар", font=inter(24, 700), fill=VIOLET)
    for yy in range(lane - 30, lane2 + lh2 + 6, 14): d.line((xr, yy, xr, yy + 8), fill=RED, width=4)
    pill(d, (xr, lane - 70), "РАСКРЫТИЕ КАРТОЧКИ", inter(20, 700), RED, (255, 255, 255), sp=2, anchor="c")
    y = lane2 + lh2 + 70
    y2, w, h = frames_row(c, y, [final(234.0), final(235.6)], ["ДО · ПОДЪЁМ ИДЁТ", "ПОСЛЕ · ИТОГ РАСКРЫТ"],
                          ["Столбики мартингейла уже стоят, звук нарастает.", "На «тридцать семь» — строка «100\u00a0$\u00a0−\u00a063\u00a0$\u00a0=\u00a037\u00a0$», подъём обрывается мягким ударом."],
                          ["gray", "стало"], gap=72, x0=72 + 220, x1=1848 - 220)
    return finish(c, y2, 9)


def counter_plaque(val, col, delta=None, scale=1.0):
    s = scale; M = int(70 * s)
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    fl, fv, fd = inter(int(19 * s), 700), mont(int(44 * s), 900), inter(int(19 * s), 700)
    lw = spaced_w(tmp, "СЧЁТ", fl, 2 * s) + (tw(tmp, delta, fd) + 14 * s if delta else 0)
    W = int(max(lw, tw(tmp, val, fv)) + 44 * s); H = int(92 * s)
    im = Image.new("RGBA", (W + 2 * M, H + 2 * M), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (10, 20, 40, 0)); ImageDraw.Draw(sh).rounded_rectangle((M, M + 8 * s, M + W, M + H + 8 * s), int(22 * s), fill=(10, 20, 40, 90))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12 * s)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((M, M, M + W, M + H), int(22 * s), fill=(255, 255, 255, 255))
    ex = text_spaced(d, (M + 22 * s, M + 14 * s), "СЧЁТ", fl, INK2, 2 * s)
    if delta: d.text((ex + 12 * s, M + 14 * s), delta, font=fd, fill=RED)
    d.text((M + 22 * s, M + 34 * s), val, font=fv, fill=col)
    return im, M


def idea10():
    states = [("100 $", INK, None), ("98 $", RED, "−2 $"), ("0 $", RED, "−98 $")]
    frames = [final(36.5), final(330.5), final(373.9)]
    outs = []
    for im, (v, col, dl) in zip(frames, states):
        b = im.convert("RGBA"); p, M = counter_plaque(v, col, dl)
        b.alpha_composite(p, (40 - M, 1080 - 40 - 92 - M)); outs.append(b.convert("RGB"))
    c = new_canvas(1300)
    y = header(c, 10, "Живой счётчик счёта", "Маленькая плашка внизу слева живёт через весь ролик: зритель всё время видит, что стало с деньгами.")
    y, w, h = frames_row(c, y + 20, outs, ["0:36 · СТАРТ", "5:30 · ПОСЛЕ МИНУСА", "6:14 · ИТОГ ПРИМЕРА"],
                         ["Начало примера: 100 $.", "На графике — минус 2 $: число набегает вниз, красным.", "Плашка узкая: не заходит под надпись внизу по центру и не спорит с плашкой TG сверху."],
                         ["step", "step", "red"], gap=56)
    d = ImageDraw.Draw(c)
    y += 30
    d.text((72, y), "Плашка крупно (стиль A: белая карточка, Montserrat 900, красный — только для потери):", font=inter(28, 700), fill=INK)
    y += 60; x = 72
    for i, (v, col, dl) in enumerate(states):
        p, M = counter_plaque(v, col, dl, scale=1.6)
        c.alpha_composite(p, (int(x - M), int(y - M)))
        x2 = x + p.size[0] - 2 * M
        if i < 2: arrow(ImageDraw.Draw(c), x2 + 50, y + 74, x2 + 170)
        x = x2 + 220
    return finish(c, y + 150, 10)


def end_card(val="0 $"):
    c = new_canvas(1080).crop((0, 0, 1920, 1080))
    card = Image.new("RGB", (1000, 640), (255, 255, 255)); d = ImageDraw.Draw(card)
    d.text((70, 60), "СЧЁТ Б", font=mont(60, 900), fill=INK)
    d.text((62, 130), val, font=mont(260, 900), fill=RED)
    d.text((70, 440), "риск на сделку: ", font=inter(38, 500), fill=INK2)
    d.text((70 + tw(d, "риск на сделку: ", inter(38, 500)), 440), "20 $", font=inter(38, 700), fill=RED)
    for i in range(5):
        d.rounded_rectangle((70 + i * 150, 520, 70 + i * 150 + 130, 580), 16, fill=RED)
        s = "−20 $"; d.text((70 + i * 150 + 65 - tw(d, s, inter(28, 700)) / 2, 532), s, font=inter(28, 700), fill=(255, 255, 255))
    shadow_paste(c, card, (460, 220), r=28)
    return c.convert("RGB")


def idea11():
    f1 = end_card()
    f2 = host_at("000_h0", 0.6).convert("RGBA"); f2.alpha_composite(plaque()); f2 = f2.convert("RGB")
    f3 = final(5.5)
    c = new_canvas(1200)
    y = header(c, 11, "Холодное открытие", "Первые 3 секунды — итог («Счёт Б: 0 $»), потом Макс: «Давай разберём, как так вышло».")
    y, w, h = frames_row(c, y + 20, [f1, f2, f3], ["0:00–0:03 · ИТОГ", "0:03 · МАКС В КАДРЕ", "ДАЛЬШЕ · ВЫПУСК КАК СЕЙЧАС"],
                         ["Сразу результат: счёт обнулён — зритель хочет узнать, почему.", "Макс: «Давай разберём, как так вышло» — и переходит к хуку.",
                          "Обычное начало выпуска 2: «сто долларов на счёте…» и кривая роста."], ["red", "step", "gray"], gap=56)
    d = ImageDraw.Draw(c)
    y += 24
    d.rounded_rectangle((72, y, 1848, y + 84), 18, fill=(255, 244, 214))
    d.text((100, y + 24), "Важно: в паспорте правило «хук всегда начинается с ведущего в кадре» — эта идея с ним спорит, решает владелец.", font=inter(26, 600), fill=(120, 80, 0))
    return finish(c, y + 84, 11)


def hatch(w, h, col=(232, 236, 242), line=(214, 220, 230)):
    im = Image.new("RGB", (w, h), col); d = ImageDraw.Draw(im)
    for k in range(-h, w, 26): d.line((k, h, k + h, 0), fill=line, width=3)
    return im


def placeholder_phone():
    c = new_canvas(1080).crop((0, 0, 1920, 1080)); d = ImageDraw.Draw(c)
    pw, ph = 430, 880; px, py = 1180, 100
    sh = Image.new("RGBA", c.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((px, py + 20, px + pw, py + ph + 20), 64, fill=(10, 20, 40, 90))
    c.alpha_composite(sh.filter(ImageFilter.GaussianBlur(24)))
    d = ImageDraw.Draw(c)
    d.rounded_rectangle((px, py, px + pw, py + ph), 64, fill=(22, 26, 32))
    scr = hatch(pw - 36, ph - 36)
    c.alpha_composite(rounded(scr, 48), (px + 18, py + 18))
    d = ImageDraw.Draw(c)
    d.rounded_rectangle((px + pw / 2 - 60, py + 30, px + pw / 2 + 60, py + 58), 14, fill=(22, 26, 32))
    # текст заглушки на экране
    lines = ["здесь запись", "приложения", "владельца"]
    for i, s in enumerate(lines):
        d.text((px + pw / 2 - tw(d, s, mont(40, 900)) / 2, py + 330 + i * 52), s, font=mont(40, 900), fill=INK2)
    s = "личные данные скрыты"
    pill(d, (px + pw / 2, py + 510), s, inter(24, 700), INK2, (255, 255, 255), sp=0.5, anchor="c")
    d.ellipse((px + pw / 2 - 34, py + 230, px + pw / 2 + 34, py + 298), fill=RED)
    d.ellipse((px + pw / 2 - 14, py + 250, px + pw / 2 + 14, py + 278), fill=(255, 255, 255))
    # левая часть: подпись в стиле A
    pill(d, (110, 380), "ЗАПИСЬ ЭКРАНА", inter(24, 700), TEAL, (255, 255, 255), sp=2.5)
    d.text((110, 440), "Как это выглядит", font=mont(64, 900), fill=INK)
    d.text((110, 520), "в приложении", font=mont(64, 900), fill=INK)
    d.text((110, 620), "рамка телефона + настоящая запись", font=inter(34, 500), fill=INK2)
    d.text((110, 666), "владельца; маркер — на нужной кнопке", font=inter(34, 500), fill=INK2)
    return c.convert("RGB")


def placeholder_window():
    c = new_canvas(1080).crop((0, 0, 1920, 1080)); d = ImageDraw.Draw(c)
    wx, wy, ww, wh = 160, 110, 1600, 860
    win = Image.new("RGB", (ww, wh), (255, 255, 255)); dw = ImageDraw.Draw(win)
    dw.rectangle((0, 0, ww, 56), fill=(236, 239, 244))
    for i, col in enumerate(((255, 95, 87), (254, 188, 46), (40, 200, 64))): dw.ellipse((24 + i * 30, 19, 42 + i * 30, 37), fill=col)
    dw.rounded_rectangle((150, 12, ww - 150, 44), 16, fill=(255, 255, 255))
    win.paste(hatch(ww - 48, wh - 56 - 48), (24, 56 + 24))
    shadow_paste(c, win, (wx, wy), r=24)
    d = ImageDraw.Draw(c)
    s1 = "здесь запись экрана владельца"
    d.text((960 - tw(d, s1, mont(52, 900)) / 2, 470), s1, font=mont(52, 900), fill=INK2)
    pill(d, (960, 560), "личные данные скрыты", inter(26, 700), INK2, (255, 255, 255), sp=0.5, anchor="c")
    d.ellipse((960 - 34, 360, 960 + 34, 428), fill=RED); d.ellipse((960 - 14, 380, 960 + 14, 408), fill=(255, 255, 255))
    return c.convert("RGB")


def idea12():
    f1 = final(48.5)
    c = new_canvas(1200)
    y = header(c, 12, "Запись экрана биржи (Bybit)", "Вместо рисованного интерфейса — настоящая запись приложения владельца в рамке стиля A.")
    y, w, h = frames_row(c, y + 20, [f1, placeholder_phone(), placeholder_window()], ["1 · МАКС ГОВОРИТ", "2 · ТЕЛЕФОН", "3 · ИЛИ ОКНО КОМПЬЮТЕРА"],
                         ["Макс подводит к показу в приложении (кадр выпуска 2).", "Рамка телефона, внутри — запись владельца (здесь заглушка).",
                          "Тот же приём для записи с компьютера."], ["step", "стало", "стало"], gap=56)
    d = ImageDraw.Draw(c)
    y += 24
    d.rounded_rectangle((72, y, 1848, y + 84), 18, fill=(255, 255, 255))
    d.text((100, y + 24), "Заглушка честно: интерфейс биржи не рисуем и не подделываем — нужна реальная запись владельца, личные данные размываются.", font=inter(26, 600), fill=INK2)
    return finish(c, y + 84, 12)


if __name__ == "__main__":
    for n in sys.argv[1:]:
        print(globals()[f"idea{n}"]())
