import sys
sys.path.insert(0, "/tmp/mi")
from lib import *


def jtrack(c, y, label, A_img, B_img, aA, aB, cut_s, lead, total_s, x0=72, x1=1848):
    """Схема двух дорожек. aA/aB — огибающие голоса сцен A и Б (в px), lead — на сколько с голос Б раньше склейки."""
    d = ImageDraw.Draw(c)
    pxs = (x1 - x0 - 190) / total_s; L = x0 + 190
    cut = L + cut_s * pxs
    d.text((x0, y + 40), "КАРТИНКА", font=inter(22, 700), fill=INK2)
    d.text((x0, y + 178), "ЗВУК", font=inter(22, 700), fill=INK2)
    # картинка: тайлы кадров
    th = 120
    for img, a, b, col in ((A_img, L, cut, INK), (B_img, cut, L + total_s * pxs, TEAL)):
        w = int(b - a); tile = thumb_fill(img, int(th * 16 / 9), th)
        strip = Image.new("RGB", (w, th))
        for k in range(0, w, tile.size[0]): strip.paste(tile, (k, 0))
        shadow_paste(c, strip, (int(a) + 3, y), r=14)
    d = ImageDraw.Draw(c)
    # звук
    lane_y = y + 150; lh = 92
    d.rounded_rectangle((L, lane_y, L + total_s * pxs, lane_y + lh), 14, fill=(255, 255, 255))
    ym = lane_y + lh / 2
    bstart = cut - lead * pxs
    if lead > 0:
        d.rectangle((bstart, lane_y + 4, cut, lane_y + lh - 4), fill=(222, 247, 243))
    draw_wave(d, L + 8, ym, aA[: int(bstart - L - 8)], lh / 2 - 10, INK2)
    draw_wave(d, bstart, ym, aB[: int(L + total_s * pxs - bstart - 6)], lh / 2 - 10, TEAL)
    # склейка
    for yy in range(int(y - 14), int(lane_y + lh + 14), 14):
        d.line((cut, yy, cut, yy + 8), fill=RED, width=4)
    pill(d, (cut, y - 52), "СКЛЕЙКА", inter(20, 700), RED, (255, 255, 255), sp=2, anchor="c")
    if lead > 0:
        d.line((bstart, lane_y + lh + 14, cut, lane_y + lh + 14), fill=TEAL, width=3)
        for xx in (bstart, cut): d.line((xx, lane_y + lh + 6, xx, lane_y + lh + 22), fill=TEAL, width=3)
        s = f"голос Б на {str(lead).replace('.', ',')} с раньше"
        d.text(((bstart + cut) / 2 - tw(d, s, inter(24, 700)) / 2, lane_y + lh + 26), s, font=inter(24, 700), fill=(0, 150, 130))
    d.text((L + 14, y + th + 6), "сцена A — Макс", font=inter(22, 600), fill=INK2)
    d.text((cut + 14, y + th + 6), "сцена Б — карточки", font=inter(22, 600), fill=(0, 150, 130))
    pill(d, (x0, y - 56), label[0], inter(22, 700), *label[1], sp=2)
    return lane_y + lh + 70


def idea4():
    cut_t = 111.87; t0 = cut_t - 6.5; t1 = cut_t + 5.5
    a, sr = audio(t0, t1)
    total = t1 - t0
    pxs = (1848 - 72 - 190) / total
    eA = env(a[: int((cut_t - t0) * sr)], sr, pxs)
    eB = env(a[int((cut_t - t0) * sr):], sr, pxs)
    # в Б отрезаем тишину в начале, чтобы голос Б стоял от склейки (было) / раньше склейки (стало)
    nz = np.argmax(eB > 0.05); eB = eB[nz:]
    eA2 = eA.copy(); lastv = len(eA2) - np.argmax(eA2[::-1] > 0.05)
    A_img, B_img = host_at("023_m1e", 106.0), final(118.0)
    c = new_canvas(1200)
    y = header(c, 4, "Звук впереди картинки (J-cut)", "Голос следующей сцены начинается чуть раньше склейки — переход не «рвётся».")
    y = jtrack(c, y + 90, ("БЫЛО · ЗВУК И КАРТИНКА РЕЖУТСЯ ВМЕСТЕ", ((226, 230, 237), INK2)), A_img, B_img, eA, eB, cut_t - t0 + 0.0, 0.0, total)
    y = jtrack(c, y + 70, ("СТАЛО · J-CUT", (TEAL, (255, 255, 255))), A_img, B_img, eA, eB, cut_t - t0, 0.5, total)
    d = ImageDraw.Draw(c)
    y = caption(d, (72, y - 10), "Реальная склейка выпуска 2 (1:51): Макс → карточки «Счёт А / Счёт Б». Зритель уже слышит начало следующей фразы, а картинка меняется следом — переход мягкий, внимание не теряется.", 1776, f=inter(26, 500))
    return finish(c, y, 4)


SEGS = [l.split() for l in open("/tmp/mi/segs.txt")]
SEGS = [(n[:-4], float(s), float(dd)) for n, s, dd in SEGS]


def seg(name):
    return next(s for s in SEGS if s[0] == name)


def fmt_of(name):
    if name in HOSTMAP: return "ведущий"
    k = name.split("_", 1)[1]
    if k.startswith("g_"): return "графика"
    if k.startswith("tv"): return "TradingView"
    if k.startswith("sc_"): return "скрин"
    if k.startswith(("s_", "d_")): return "рисовка"
    if k.startswith("z"): return "заставка"
    return "пауза"


FCOL = {"ведущий": INK, "графика": TEAL, "TradingView": VIOLET, "скрин": (245, 158, 11), "рисовка": (125, 211, 197), "заставка": (160, 166, 176), "пауза": (200, 205, 212)}


def idea5():
    c = new_canvas(1400)
    y = header(c, 5, "Ритм по смыслу", "Объяснение — длинные спокойные планы; кульминация — серия коротких кадров.")
    d = ImageDraw.Draw(c)
    pxs = 40.0; x0 = 72; th = 150
    # спокойное объяснение: реальные планы 1:12–1:52
    calm = ["019_m1a", "020_m1b", "021_m1c", "022_m1d", "023_m1e"]
    y += 20
    label_pill(d, x0, y, "СПОКОЙНОЕ ОБЪЯСНЕНИЕ · ДЛИННЫЕ ПЛАНЫ 6–11 С", "gray")
    yy = y + 56; x = x0
    for n in calm:
        _, s, dur = seg(n); w = dur * pxs - 8
        im = final(s + dur / 2)
        shadow_paste(c, thumb_fill(im, w, th), (int(x), yy), r=12)
        d = ImageDraw.Draw(c)
        d.text((x + 8, yy + th + 10), f"{dur:.1f} с".replace(".", ","), font=inter(24, 700), fill=INK2)
        x += dur * pxs
    d.text((x + 20, yy + 56), "≈ 40 с, 5 планов", font=inter(26, 600), fill=MUTED)
    # кульминация в том же масштабе
    y = yy + th + 70
    label_pill(d, x0, y, "КУЛЬМИНАЦИЯ · СЕРИЯ КОРОТКИХ ПО 1–1,5 С (ТОТ ЖЕ МАСШТАБ)", "стало")
    yy = y + 56
    f1, f4 = final(400.0), final(412.0)
    shots = [("цифра", f1, auto_box(f1), 1.3), ("график", final(336.0), (0, 0, 1920, 1080), 1.2),
             ("лицо", host_at("067_m3m", 419.0, 1.15), None, 1.0), ("цифра", f4, auto_box(f4), 1.5)]
    seq = shots + shots[:2]
    x = x0
    for i, (lab, im, box, dur) in enumerate(seq):
        w = dur * pxs - 6
        sim = im.crop(box) if box else im
        shadow_paste(c, thumb_fill(sim, w, th), (int(x), yy), r=8)
        x += dur * pxs
    d = ImageDraw.Draw(c)
    d.text((x + 20, yy + 56), "≈ 8 с, 6 планов", font=inter(26, 600), fill=MUTED)
    # раскрытая серия
    y = yy + th + 60
    d.text((x0, y), "Та же серия крупно:", font=inter(26, 700), fill=INK)
    imgs = [thumb_fill(im.crop(box) if box else im, 1600, 900) for lab, im, box, dur in shots]
    y2, w, h = frames_row(c, y + 50, imgs, [f"{i + 1} · {lab.upper()} · {str(dur).replace('.', ',')} С" for i, (lab, im, box, dur) in enumerate(shots)],
                          ["100 $ × 20 = 2 000 $", "цена идёт к стопу", "Макс — реакция", "СЧЁТ 0 $"], ["step"] * 3 + ["red"], gap=48)
    return finish(c, y2, 5)


def idea6():
    a, b = "053_sc_margin", "068_g_liq"
    ia = next(i for i, s in enumerate(SEGS) if s[0] == a); ib = next(i for i, s in enumerate(SEGS) if s[0] == b)
    rng = SEGS[ia:ib + 1]
    T0 = rng[0][1]; T1 = rng[-1][1] + rng[-1][2]
    pick = ["053_sc_margin", "054_d_card", "055_m3f", "056_g_f1", "057_tv15", "058_g_f1b", "060_m3h", "064_g_lev3", "066_g_x20", "067_m3m"]
    c = new_canvas(1400)
    y = header(c, 6, "Смена формата каждые 20–40 с", "Ведущий → графика → TradingView → скрин: глаз получает новое, пока мысль та же.")
    d = ImageDraw.Draw(c)
    # полоса-таймлайн
    y += 30; x0, x1 = 72, 1848
    d.text((x0, y), f"Отрезок выпуска 2: {fmt_tc(T0)} – {fmt_tc(T1)}", font=inter(26, 700), fill=INK)
    yb = y + 46; bh = 44
    for n, s, dur in rng:
        xa = x0 + (s - T0) / (T1 - T0) * (x1 - x0); xb = x0 + (s + dur - T0) / (T1 - T0) * (x1 - x0)
        d.rounded_rectangle((xa + 1, yb, xb - 1, yb + bh), 6, fill=FCOL[fmt_of(n)])
    # легенда
    lx = x0; ly = yb + bh + 16
    for k in ["ведущий", "графика", "TradingView", "скрин", "рисовка"]:
        d.rounded_rectangle((lx, ly + 6, lx + 22, ly + 28), 5, fill=FCOL[k]); d.text((lx + 32, ly), k, font=inter(24, 600), fill=INK2)
        lx += 64 + tw(d, k, inter(24, 600))
    # миниатюры 2×5
    y = ly + 70
    cols = 5; gap = 28; w = (x1 - x0 - gap * (cols - 1)) / cols; h = w * 9 / 16
    for i, n in enumerate(pick):
        _, s, dur = seg(n)
        im = final(s + min(dur - 0.3, max(1.0, dur * 0.7)))
        x = x0 + (i % cols) * (w + gap); yy = y + (i // cols) * (h + 120)
        # засечка на полосе
        xm = x0 + (s + dur * 0.5 - T0) / (T1 - T0) * (x1 - x0)
        shadow_paste(c, im.resize((int(w), int(h)), Image.LANCZOS), (int(x), int(yy)), r=12)
        d = ImageDraw.Draw(c)
        f = fmt_of(n); col = FCOL[f]
        fg = (255, 255, 255) if f in ("ведущий", "графика", "TradingView", "скрин") else INK
        ex, _ = pill(d, (x, yy + h + 14), f.upper(), inter(20, 700), col, fg, sp=1.5)
        d.text((ex + 14, yy + h + 16), fmt_tc(s), font=inter(26, 700), fill=INK2)
    d = ImageDraw.Draw(c)
    yb2 = y + 2 * h + 120 + 80
    yb2 = caption(d, (x0, yb2), "Реальный отрезок выпуска 2: ни один формат не держится дольше 20–40 с подряд — между кусками графики всегда возвращается Макс или меняется вид (TradingView, скрин, рисовка).", 1776, f=inter(26, 500))
    return finish(c, yb2, 6)


if __name__ == "__main__":
    for n in sys.argv[1:]:
        print(globals()[f"idea{n}"]())
