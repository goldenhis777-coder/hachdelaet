import sys
sys.path.insert(0, "/tmp/mi")
from lib import *


def big_text_layer(size, parts, cx, cy, fsize, shadow=True):
    """parts: [(text, color)] в одну строку, центр по (cx, cy)."""
    L = Image.new("RGBA", size, (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    f = mont(fsize, 900)
    tot = sum(tw(d, t, f) for t, _ in parts)
    b = d.textbbox((0, 0), "РИСК", font=f); hh = b[3] - b[1]
    x = cx - tot / 2; y = cy - hh / 2 - b[1]
    if shadow:
        S = Image.new("RGBA", size, (0, 0, 0, 0)); ds = ImageDraw.Draw(S); xx = x
        for t, _ in parts:
            ds.text((xx, y + 10), t, font=f, fill=(0, 0, 0, 150)); xx += tw(d, t, f)
        L.alpha_composite(S.filter(ImageFilter.GaussianBlur(18)))
        d = ImageDraw.Draw(L)
    for t, col in parts:
        d.text((x, y), t, font=f, fill=col); x += tw(d, t, f)
    return L


def idea1():
    base = host_at("008_h2e", 44.0)
    pl = plaque()
    txt = big_text_layer(base.size, [("РИСК ", (255, 255, 255)), ("1 %", YELLOW)], 960, 250, 250)
    over = base.convert("RGBA"); over.alpha_composite(txt); over.alpha_composite(pl)
    m = person_mask(base)
    behind = base.convert("RGBA"); behind.alpha_composite(txt)
    behind.paste(base, (0, 0), m); behind.alpha_composite(pl)
    c = new_canvas(1000)
    y = header(c, 1, "Текст за головой Макса", "Ведущего вырезаем из кадра HeyGen — крупный заголовок встаёт между стеной и Максом.")
    y, w, h = frames_row(c, y + 20, [over, behind], ["БЫЛО · ТЕКСТ ПОВЕРХ", "СТАЛО · ТЕКСТ ЗА ГОЛОВОЙ"],
                         ["Надпись закрывает лицо — плоско, как титр.", "Голова перекрывает буквы — появляется глубина, лицо открыто."],
                         ["было", "стало"], gap=72)
    return finish(c, y, 1)


def idea2():
    P = "049_m3a"; t0 = HOSTMAP[P]["t0"]
    shots = []
    for tr, z, ovt in ((4.0, 1.0, None), (6.3, 1.12, 6.3), (9.2, 1.32, 9.2)):
        im = host_at(P, t0 + tr, z).convert("RGBA")
        im.alpha_composite(overlay(P, ovt) if ovt else plaque())
        shots.append(im.convert("RGB"))
    c = new_canvas(1010)
    y = header(c, 2, "Наезд на ключевом слове", "Общий план → плавный наезд → крупный ровно на главном слове фразы.")
    y, w, h = frames_row(c, y + 20, shots, ["1 · ОБЩИЙ", "2 · НАЕЗД", "3 · КРУПНЫЙ"],
                         ["«Плечо…» — общий план, Макс объясняет.", "Камера плавно едет к лицу (ease-in-out), надпись набирается по словам.",
                          "На слове «разгон» — крупный план, слово жёлтым."], ["step", "step", "stало" if False else "стало"], gap=64)
    d = ImageDraw.Draw(c)
    # шкала наезда
    yy = y + 70; x0, x1 = 72, 1848
    d.rounded_rectangle((x0, yy, x1, yy + 74), 37, fill=(255, 255, 255))
    d.text((x0 + 32, yy + 20), "Масштаб кадра", font=inter(26, 700), fill=INK)
    sx0, sx1 = x0 + 300, x1 - 260
    d.line((sx0, yy + 37, sx1, yy + 37), fill=(220, 225, 232), width=8)
    pts = [(sx0, "100 %"), ((sx0 + sx1) / 2, "112 %"), (sx1, "132 %")]
    for i in range(60):
        a = sx0 + (sx1 - sx0) * i / 60; b = sx0 + (sx1 - sx0) * (i + 1) / 60
        d.line((a, yy + 37, b, yy + 37), fill=TEAL, width=8)
    for x, s in pts:
        d.ellipse((x - 11, yy + 26, x + 11, yy + 48), fill=TEAL)
        d.text((x - tw(d, s, inter(24, 700)) / 2, yy - 36), s, font=inter(24, 700), fill=INK2)
    d.text((sx1 + 30, yy + 20), "слово «РАЗГОН»", font=inter(26, 700), fill=(200, 150, 0))
    return finish(c, yy + 74, 2)


def idea3():
    # жест: HeyGen 245.0 → 246.0 → 246.5 (кусок 062_m3j, общий план)
    a, b, cc = host(245.0), host(246.0), host(246.5)
    pl = plaque()
    card_ov = overlay("050_m3b", 7.5)
    card = card_ov.crop((40, 220, 620, 660))       # термин «ПЛЕЧО» с тенью
    s1 = a.convert("RGBA"); s1.alpha_composite(pl)
    # шаг 2: карточка вылетает от ладони по дуге к своему месту (64, 236)
    s2 = b.convert("RGBA"); s2.alpha_composite(pl)
    palm = (470, 770); target = (64 + card.size[0] * 0.0, 236)
    def P(t):   # квадратичная дуга от ладони к месту карточки
        p0 = (palm[0] - 60, palm[1] - 60); p2 = (330, 430); p1 = (520, 420)
        return ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
    d2 = ImageDraw.Draw(s2)
    for i in range(0, 20, 2):
        d2.line((*P(i / 20), *P((i + 1) / 20)), fill=TEAL_V, width=6)
    for t, sc, al in ((0.25, 0.22, 70), (0.55, 0.34, 120), (1.0, 0.5, 255)):
        g = card.resize((int(card.size[0] * sc), int(card.size[1] * sc)), Image.LANCZOS).rotate(-7 * (1 - t) - 3, resample=Image.BICUBIC, expand=True)
        g.putalpha(g.getchannel("A").point(lambda v, al=al: v * al // 255))
        cx, cy = P(t); s2.alpha_composite(g, (int(cx - g.size[0] / 2), int(cy - g.size[1] / 2)))
    # шаг 3: карточка на месте
    s3 = cc.convert("RGBA"); s3.alpha_composite(card_ov)
    c = new_canvas(1000)
    y = header(c, 3, "Графика из жеста", "Макс показывает рукой — карточка-термин вылетает от ладони и встаёт на своё место.")
    y, w, h = frames_row(c, y + 20, [s1.convert("RGB"), s2.convert("RGB"), s3.convert("RGB")], ["1 · ЖЕСТ НАЧИНАЕТСЯ", "2 · ВЫЛЕТ ОТ ЛАДОНИ", "3 · КАРТОЧКА НА МЕСТЕ"],
               ["Кадр HeyGen: рука идёт в сторону.", "На раскрытой ладони карточка появляется маленькой и летит вверх по дуге.",
                "Карточка встала на своё место слева — как термины в выпуске 2."], ["step", "step", "стало"])
    return finish(c, y, 3)


if __name__ == "__main__":
    for n in sys.argv[1:]:
        print(globals()[f"idea{n}"]())
