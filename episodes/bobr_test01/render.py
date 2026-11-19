"""Бобр с Уолл-стрит — тестовый ролик (1 мин), v2: «Подписки: 21 600 ₽ в год за то, чем почти не пользуешься».
Правила владельца (19.11.2026): бобр в кадре только где нужен; мел и зарубки — лапой бобра; в сценах людей бобра нет.
Планы (склейки внутри главы, «вжух» между главами):
  гл.0 хук     — крупно доска: лапа пишет «21 600 ₽ / в год» → бобр в хатке задаёт вопрос
  гл.1 байт    — бобр в лесу у доски объявлений → крупно карточка канала + стикер «ссылка…»
  гл.2 Костя   — комната Кости, списания подписок (без бобра) → крупно доска: лапа считает 6 × 300 = 1 800
                 → крупно бревно: лапа делает зарубки и вырезает 21 600 ₽
  гл.3 плотина — Костя хватается за голову («Каждая подписка —») → дырки-подписки в плотине (без бобра)
  гл.4 правила — бобр объявляет «Три бобровых правила» → крупно доска: лапа пишет правила → бобр спрашивает зрителя
    python3 episodes/bobr_test01/render.py sheet /tmp/sheet.jpg | still 3.0,12.5 /tmp/s.jpg | render out.mp4 | remux old.mp4 new.mp4"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw

EP = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(EP, "..", "..")
sys.path.insert(0, os.path.join(ROOT, "bobr"))
import film as F
from film import W, H, chalk, paste, pop, bump, plank, sticker, log_sprite, Write, PawTrack

V = F.Voice(EP); w = V.w
CH = [(0, 1), (2, 4), (5, 9), (10, 11), (12, 16)]                     # главы = группы озвучки
BOUND = [(V.end(CH[k][1]) + w(CH[k + 1][0])) / 2 for k in range(len(CH) - 1)]
WHIP = .34; DUR = V.dur + .8
TB = F.mod("tg_byte")

_bg = {}
def BG(name):
    if name not in _bg:
        bgd = F.mod("bg_draw")
        _bg[name] = {"hut": bgd.hut, "dam": bgd.dam, "board_close": bgd.board_close, "log_close": bgd.log_close, "room": bgd.room,
                     "forest_board": TB.board_bg, "byte_close": TB.close_bg}[name]().convert("RGBA")
    return _bg[name]

_spr = {}
def SPR(name):
    if name not in _spr:
        _spr[name] = {"card": TB.card_sprite, "card_big": lambda: TB.card_sprite(980), "sticker_big": lambda: TB.sticker_sprite(1.35)}[name]()
    return _spr[name]

BEAVER = F.Beaver(400, .74)
KOSTYA = F.Person("kostya", 520, 1.1)

# ---- ключевые моменты (из слов озвучки) ----
T = dict(num=w(0, "Двадцать"), year=w(0, "год"), where=w(1, "Куда"),
         card=w(2) - .1, tg=w(3), link=w(4, "Ссылка"),
         kostya=w(5) + .1, every=w(10, "маленькая"), subs=[w(6, x) for x in ("Музыка", "кино", "облако", "сериалы", "доставка", "спорта")],
         small=w(8, "мелочь"), but=w(8, "но"), month=w(8, "тысяча"), notch=w(9), notch_num=w(9, "двадцать"),
         holes=w(10, "дырка"), nothing=w(11, "нечего"),
         rules=w(12, "Три"), r1=w(13, "Раз"), r2=w(14, "Два"), r3=w(15, "Три"), ask=w(16, "сколько"))
T["za"] = [x for x in V.words if x["line"] == 9 and F.norm(x["word"]) == "за"][-1]["start"]      # «…за год»

# ---- мел рукой бобра (крупный план доски) ----
HOOK = [Write(T["num"] + .05, "21 600 ₽", 960, 400, 270, 1.15, "mm"), Write(T["year"], "в год", 960, 640, 140, .6, "mm")]
CALC = [Write(T["but"] - .05, "6 × 300 ₽", 300, 330, 150, .8), Write(T["month"], "= 1 800 ₽ в месяц", 300, 560, 150, 1.3)]
RULES = [Write(T["r1"] + .05, "1. выпиши все подписки", 230, 330, 110, 1.2), Write(T["r2"] + .05, "2. оставь те, что включал", 230, 520, 110, 1.3),
         Write(T["r3"] + .05, "3. экономию — в копилку", 230, 710, 110, 1.2)]
PAW_CHALK = PawTrack([(x.t0, x.t1, x.tip) for x in HOOK + CALC + RULES])

# ---- зарубки стамеской (крупный план бревна) ----
NOTCH_X = (640, 720, 800); NOTCH_T = [T["notch"] + .25 + k * .38 for k in range(3)]
CARVE = dict(t0=T["notch_num"], dur=1.3, x=900, y=548, text="21 600 ₽")
def _chop(k):
    return lambda t: (NOTCH_X[k], 430 - 60 * abs(math.sin(math.pi * min(1, max(0, (t - NOTCH_T[k] + .18) / .36)))))
def _carve_tip(t):
    spr = F.carved_sprite(CARVE["text"]); u = F.ease((t - CARVE["t0"]) / CARVE["dur"])
    return (CARVE["x"] + 14 + (spr.width - 28) * u, CARVE["y"] + 8 * math.sin(t * 30))
PAW_CHISEL = PawTrack([(NOTCH_T[k] - .18, NOTCH_T[k] + .18, _chop(k)) for k in range(3)] + [(CARVE["t0"], CARVE["t0"] + CARVE["dur"], _carve_tip)])

GEST = [T["where"], T["card"] + .3, T["rules"], T["ask"]]
SFX = ([(T["num"] + .05, "chalk")] + [(t, "knock") for t in NOTCH_T] + [(T["holes"] + .1, "splash")] + [(x.t0, "chalk") for x in RULES])
LOG_C = (1690, 62)


def gesture(t): return max([bump(t, g, .35, .8, .45) for g in GEST] + [0.])


def corner_log(img, t):
    if t >= CARVE["t0"] + CARVE["dur"]: paste(img, log_sprite("21 600 ₽", 3), *LOG_C, .8)


def beaver(img, t): BEAVER.draw(img, t, V.talk(t), gesture(t))


# ---------------- планы ----------------

def sh_hook_board(t):
    img = BG("board_close").copy()
    for x in HOOK: x.draw(img, t)
    F.draw_paw(img, PAW_CHALK.pos(t)); return img


def sh_hook_beaver(t):
    img = BG("hut").copy()
    for x, (cx, cy) in zip(HOOK, ((1315, 300), (1315, 450))):
        spr = x.spr.resize((int(x.spr.width * .5), int(x.spr.height * .5)), Image.LANCZOS); img.alpha_composite(spr, (int(cx - spr.width / 2), int(cy - spr.height / 2)))
    beaver(img, t); return img


def sh_byte_beaver(t):
    img = BG("forest_board").copy(); s = pop(t, T["card"], .4)
    if s > 0: paste(img, SPR("card"), *TB.CARD_C, s)
    beaver(img, t); return img


def sh_byte_card(t):
    img = BG("byte_close").copy(); paste(img, SPR("card_big"), 960, 500)
    s = pop(t, T["link"], .35)
    if s > 0: sp = SPR("sticker_big"); paste(img, sp, 1180 + sp.width / 2, 800 + sp.height / 2, s)
    return img


SUBS = [("Музыка", "М", (226, 76, 120)), ("Кино", "К", (62, 92, 200)), ("Облако", "О", (70, 166, 228)),
        ("Сериалы", "С", (140, 70, 190)), ("Доставка", "Д", (236, 140, 40)), ("Спорт", "С", (52, 160, 90))]


def sh_kostya(t, worried=False):
    img = BG("room").copy()
    emos = [(0, "neutral"), (T["small"], "sly")] + ([(0, "worried")] if worried else [])
    KOSTYA.draw(img, t, T["kostya"] if not worried else -9, emos)
    for k, ((nm, l, col), t0) in enumerate(zip(SUBS, T["subs"])):
        s = pop(t, t0, .3)
        if s > 0: paste(img, F.notif(nm, l, col), 1390, 170 + k * 124, s)
    corner_log(img, t); return img


def sh_calc(t):
    img = BG("board_close").copy()
    for x in CALC: x.draw(img, t)
    F.draw_paw(img, PAW_CHALK.pos(t)); return img


def sh_log(t):
    img = BG("log_close").copy()
    for k, x in enumerate(NOTCH_X):
        if t >= NOTCH_T[k]: F.notch(img, x, 400, 1.)
    if t >= CARVE["t0"]:
        spr = F.carved_sprite(CARVE["text"]); u = F.ease((t - CARVE["t0"]) / CARVE["dur"]); wv = int(spr.width * u)
        if wv > 2: img.alpha_composite(spr.crop((0, 0, wv, spr.height)), (CARVE["x"], int(CARVE["y"] - spr.height / 2)))
    F.draw_paw(img, PAW_CHISEL.pos(t), "chisel"); return img


JETS = [(800, "музыка"), (980, "кино"), (1160, "облако"), (1340, "сериалы"), (1520, "доставка"), (1700, "спорт")]


def sh_dam(t):
    img = BG("dam").copy(); d = ImageDraw.Draw(img)
    for k, (x, nm) in enumerate(JETS):
        t0 = T["holes"] + k * .16
        if t < t0: continue
        u = min(1, (t - t0) / .4); y0 = 770; L = 150 * u
        d.ellipse([x - 13, y0 - 10, x + 13, y0 + 10], fill=(40, 26, 18, 255), outline=F.INK + (255,), width=3)
        pts = [(x + 6 + L * .55 * s, y0 + 6 + L * 1.3 * s * s) for s in np.linspace(0, 1, 12)]
        d.line(pts, fill=(98, 168, 206, 255), width=16, joint="curve"); d.line(pts, fill=(196, 230, 246, 255), width=6, joint="curve")
        for j in range(5):
            ph = ((t - t0) * 1.6 + j / 5) % 1; s = .25 + .75 * ph; xx = x + 6 + L * .55 * s + 6 * math.sin(j * 7); yy = y0 + 6 + L * 1.3 * s * s
            d.ellipse([xx - 5, yy - 6, xx + 5, yy + 6], fill=(196, 230, 246, 255))
        paste(img, sticker(nm, 40, F.INK, -3 + 2 * (k % 3)), x, 618, pop(t, t0, .3))
    if t >= T["nothing"] - .3: paste(img, sticker("копить нечего", 72, (196, 30, 34), -4), 560, 330, pop(t, T["nothing"] - .3, .35))
    corner_log(img, t); return img


def _rules_plank(img, t, cx, cy, k=1.):
    if t >= T["rules"]: paste(img, plank("ТРИ БОБРОВЫХ ПРАВИЛА", 40), cx, cy, pop(t, T["rules"], .35) * k)


def sh_rules_beaver(t, done=False):
    img = BG("hut").copy(); _rules_plank(img, t, 1315, 196)
    if done:
        for x, cy in zip(RULES, (300, 390, 480)):
            spr = x.spr.resize((int(x.spr.width * .55), int(x.spr.height * .55)), Image.LANCZOS); img.alpha_composite(spr, (880, int(cy - spr.height / 2)))
        if t >= T["ask"]: paste(img, sticker("а у тебя сколько?", 52, F.INK, -3), 1315, 590, pop(t, T["ask"], .35))
    corner_log(img, t); beaver(img, t); return img


def sh_rules_board(t):
    img = BG("board_close").copy(); paste(img, plank("ТРИ БОБРОВЫХ ПРАВИЛА", 60), 960, 160)
    for x in RULES: x.draw(img, t)
    F.draw_paw(img, PAW_CHALK.pos(t)); corner_log(img, t); return img


# монтажный лист: (начало, план) — склейки; главы разделены «вжухом»
SHOTS = [[(0, sh_hook_board), (w(1) - .12, sh_hook_beaver)],
         [(0, sh_byte_beaver), (T["tg"] - .1, sh_byte_card)],
         [(0, sh_kostya), (T["but"] - .25, sh_calc), (T["notch"] - .12, sh_log)],
         [(0, lambda t: sh_kostya(t, True)), (T["every"] - .1, sh_dam)],
         [(0, lambda t: sh_rules_beaver(t)), (T["r1"] - .3, sh_rules_board), (T["ask"] - .5, lambda t: sh_rules_beaver(t, True))]]


def scene(c, t):
    fn = [f for t0, f in SHOTS[c] if t >= t0][-1] if t >= SHOTS[c][0][0] else SHOTS[c][0][1]
    return fn(t)


def frame(t):
    for k, b in enumerate(BOUND):
        if b - WHIP / 2 <= t < b + WHIP / 2:
            return F.whip(scene(k, t).convert("RGB"), scene(k + 1, t).convert("RGB"), (t - b + WHIP / 2) / WHIP)
    return scene(sum(t >= b for b in BOUND), t).convert("RGB")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "still":
        for k, ts in enumerate(sys.argv[2].split(",")): frame(float(ts)).save(sys.argv[3].replace(".jpg", f"_{k}.jpg"), quality=90)
    elif cmd == "sheet":
        ts = np.arange(.5, DUR, 1.5); th = [frame(float(x)).resize((384, 216), Image.LANCZOS) for x in ts]
        cols = 6; rows = math.ceil(len(th) / cols); sh = Image.new("RGB", (cols * 388, rows * 240), (30, 30, 30)); d = ImageDraw.Draw(sh)
        for i, (x, im) in enumerate(zip(ts, th)):
            sh.paste(im, ((i % cols) * 388 + 2, (i // cols) * 240 + 2)); d.text(((i % cols) * 388 + 8, (i // cols) * 240 + 220), f"{x:.1f} с", fill=(255, 255, 255))
        sh.save(sys.argv[2], quality=88); print(sys.argv[2])
    elif cmd == "render":
        out = sys.argv[2]; aud = os.path.join(EP, "audio", "mix.wav")
        F.mix(V.wav, DUR, SFX, aud); print("звук:", aud, "SFX:", len(SFX), "| длительность", round(DUR, 1), "с", flush=True)
        F.render(os.path.abspath(__file__), DUR, aud, out); print(out)
    elif cmd == "remux":
        aud = os.path.join(EP, "audio", "mix.wav"); F.mix(V.wav, DUR, SFX, aud); print(F.remux(sys.argv[2], aud, sys.argv[3]))
