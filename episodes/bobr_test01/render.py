"""Бобр с Уолл-стрит — тестовый ролик (1 мин): «Подписки: 21 600 ₽ в год за то, чем почти не пользуешься».
Главы → фон по правилу «тема → фон»:
  0 хук (21 600 ₽ мелом)            → хатка
  1 ТГ-байт (карточка на доске)      → лес с доской объявлений
  2 Костя и его подписки (мел, зарубка) → хатка
  3 подписки = дырки в плотине       → плотина
  4 три бобровых правила + вопрос    → хатка
    python3 episodes/bobr_test01/render.py still 3.0,12.5 /tmp/s.jpg   — стоп-кадры
    python3 episodes/bobr_test01/render.py sheet /tmp/sheet.jpg         — контактный лист (кадр в 2 с)
    python3 episodes/bobr_test01/render.py render out.mp4               — ролик"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw

EP = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(EP, "..", "..")
sys.path.insert(0, os.path.join(ROOT, "bobr"))
import film as F
from film import W, H, chalk, chalk_line, paste, pop, bump, plank, sticker, log_sprite

V = F.Voice(EP); w = V.w
CH = [(0, 1), (2, 4), (5, 9), (10, 11), (12, 16)]                     # главы = группы озвучки
BOUND = [(V.end(CH[k][1]) + w(CH[k + 1][0])) / 2 for k in range(len(CH) - 1)]
WHIP = .34
DUR = V.dur + .8

_bg = {}
def BG(name):
    if name not in _bg:
        bgd = F.mod("bg_draw")
        _bg[name] = {"hut": bgd.hut, "dam": bgd.dam, "board": F.mod("tg_byte").board_bg}[name]().convert("RGBA")
    return _bg[name]

_spr = {}
def SPR(name):
    if name not in _spr:
        tb = F.mod("tg_byte"); _spr[name] = {"card": tb.card_sprite, "sticker": tb.sticker_sprite}[name]()
    return _spr[name]

TB = F.mod("tg_byte")
BEAVER = F.Beaver(400, .74)
KOSTYA = F.Person("kostya", 1640, .84)

# ключевые моменты (из слов озвучки)
T = dict(num=w(0, "Двадцать"), year=w(0, "год"), where=w(1, "Куда"),
         card=w(2) - .1, link=w(4, "Ссылка"),
         kostya=w(5, "Костя"), subs=[w(6, x) for x in ("Музыка", "кино", "облако", "сериалы", "доставка", "спорта")],
         six=w(7, "Шесть"), small=w(8, "мелочь"), month=w(8, "тысяча"), notch=w(9, "Зарубим"), notch_num=w(9, "двадцать"),
         holes=w(10, "дырка"), water=w(11, "вода"), nothing=w(11, "нечего"),
         rules=w(12, "Три"), r1=w(13, "Раз"), r2=w(14, "Два"), r3=w(15, "Три"), ask=w(16, "сколько"))
GEST = [T["where"], T["kostya"] - .2, T["notch"], T["holes"], T["rules"], T["r1"], T["r2"], T["r3"], T["ask"]]
SFX = [(T["num"], "chalk"), (T["notch_num"], "knock"), (T["holes"] + .1, "splash"), (T["r1"] + .1, "chalk"), (T["r2"] + .1, "chalk"), (T["r3"] + .1, "chalk")]

LOG_XY = (1400, 58)


def gesture(t): return max([bump(t, g, .35, .8, .45) for g in GEST] + [0.])


def zarubka(img, t):
    if t < T["notch"]: return
    s = pop(t, T["notch"], .35); spr = log_sprite("21 600 ₽" if t >= T["notch_num"] else "", 3 if t >= T["notch_num"] else 0)
    paste(img, spr, *LOG_XY, s)


def sc_hook(img, t):
    chalk(img, t, T["num"], "21 600 ₽", 1315, 300, 190, .9, "mm")
    chalk(img, t, T["year"], "в год", 1315, 430, 84, .4, "mm")
    chalk_line(img, t, T["year"] + .5, 1110, 470, 1520, 466)
    chalk(img, t, T["where"], "куда утекают?", 1315, 545, 70, .7, "mm")


def sc_byte(img, t):
    s = pop(t, T["card"], .4)
    if s > 0: paste(img, SPR("card"), *TB.CARD_C, s)
    s2 = pop(t, T["link"], .35)
    if s2 > 0:
        sp = SPR("sticker"); paste(img, sp, TB.STICKER_XY[0] + sp.width / 2, TB.STICKER_XY[1] - 20 + sp.height / 2, s2)


def sc_kostya(img, t):
    names = ("музыка", "кино", "облако", "сериалы", "доставка", "спорт")
    for k, (nm, t0) in enumerate(zip(names, T["subs"])):
        chalk(img, t, t0, nm, 880 + (k % 2) * 270, 200 + (k // 2) * 72, 62, .35)
    chalk(img, t, T["six"], "6 × 300 ₽", 880, 425, 72, .6)
    chalk(img, t, T["month"], "= 1 800 ₽ в месяц", 880, 515, 72, .8)
    chalk_line(img, t, T["month"] + .9, 880, 560, 1360, 556)
    KOSTYA.draw(img, t, T["kostya"], [(0, "neutral"), (T["small"], "sly"), (T["month"] + .2, "worried")])
    zarubka(img, t)


JETS = [(800, "музыка"), (980, "кино"), (1160, "облако"), (1340, "сериалы"), (1520, "доставка"), (1700, "спорт")]


def sc_dam(img, t):
    d = ImageDraw.Draw(img)
    for k, (x, nm) in enumerate(JETS):
        t0 = T["holes"] + k * .16
        if t < t0: continue
        u = min(1, (t - t0) / .4); y0 = 770; L = 150 * u
        d.ellipse([x - 13, y0 - 10, x + 13, y0 + 10], fill=(40, 26, 18, 255), outline=F.INK + (255,), width=3)
        pts = [(x + 6 + L * .55 * s, y0 + 6 + L * 1.3 * s * s) for s in np.linspace(0, 1, 12)]
        d.line(pts, fill=(98, 168, 206, 255), width=16, joint="curve"); d.line(pts, fill=(196, 230, 246, 255), width=6, joint="curve")
        for j in range(5):                                          # капли
            ph = ((t - t0) * 1.6 + j / 5) % 1; s = .25 + .75 * ph; xx = x + 6 + L * .55 * s + 6 * math.sin(j * 7); yy = y0 + 6 + L * 1.3 * s * s
            d.ellipse([xx - 5, yy - 6, xx + 5, yy + 6], fill=(196, 230, 246, 255))
        sp = sticker(nm, 40, F.INK, -3 + 2 * (k % 3)); paste(img, sp, x, 618, pop(t, t0, .3))
    if t >= T["nothing"]: paste(img, sticker("копить нечего", 64, (196, 30, 34), -4), 1320, 330, pop(t, T["nothing"], .35))
    zarubka(img, t)


def sc_rules(img, t):
    if t >= T["rules"]: paste(img, plank("ТРИ БОБРОВЫХ ПРАВИЛА", 40), 1315, 196, pop(t, T["rules"], .35))
    chalk(img, t, T["r1"], "1. выпиши все подписки", 880, 300, 64, .8)
    chalk(img, t, T["r2"], "2. оставь те, что включал", 880, 390, 64, .8)
    chalk(img, t, T["r3"], "3. экономию — в копилку", 880, 480, 64, .8)
    chalk(img, t, T["ask"], "а у тебя сколько?", 1315, 575, 60, .7, "mm")
    zarubka(img, t)


SCENES = [("hut", sc_hook), ("board", sc_byte), ("hut", sc_kostya), ("dam", sc_dam), ("hut", sc_rules)]


def scene(c, t):
    bg, fn = SCENES[c]; img = BG(bg).copy(); fn(img, t)
    BEAVER.draw(img, t, V.talk(t), gesture(t)); return img


def frame(t):
    c = sum(t >= b for b in BOUND)
    for k, b in enumerate(BOUND):                                    # «вжух» на стыке глав
        if b - WHIP / 2 <= t < b + WHIP / 2:
            return F.whip(scene(k, t).convert("RGB"), scene(k + 1, t).convert("RGB"), (t - b + WHIP / 2) / WHIP)
    return scene(c, t).convert("RGB")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "still":
        for k, ts in enumerate(sys.argv[2].split(",")): frame(float(ts)).save(sys.argv[3].replace(".jpg", f"_{k}.jpg"), quality=90)
    elif cmd == "sheet":
        ts = np.arange(1, DUR, 2.0); th = [frame(float(x)).resize((384, 216), Image.LANCZOS) for x in ts]
        cols = 5; rows = math.ceil(len(th) / cols); sh = Image.new("RGB", (cols * 388, rows * 240), (30, 30, 30)); d = ImageDraw.Draw(sh)
        for i, (x, im) in enumerate(zip(ts, th)):
            sh.paste(im, ((i % cols) * 388 + 2, (i // cols) * 240 + 2)); d.text(((i % cols) * 388 + 8, (i // cols) * 240 + 220), f"{x:.0f} с", fill=(255, 255, 255))
        sh.save(sys.argv[2], quality=88); print(sys.argv[2])
    elif cmd == "render":
        out = sys.argv[2]; aud = os.path.join(EP, "audio", "mix.wav")
        F.mix(V.wav, DUR, SFX, aud)
        print("звук:", aud, "SFX:", len(SFX), "| длительность", round(DUR, 1), "с", flush=True)
        F.render(os.path.abspath(__file__), DUR, aud, out); print(out)
    elif cmd == "remux":                                              # пересвести звук, видео не трогать
        aud = os.path.join(EP, "audio", "mix.wav"); F.mix(V.wav, DUR, SFX, aud); print(F.remux(sys.argv[2], aud, sys.argv[3]))
