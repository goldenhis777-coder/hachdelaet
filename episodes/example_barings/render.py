"""Истории денег — Ник Лисон и Barings: трейдер обрушил 233-летний банк, его продали за £1 (1995). Lux v2 engine."""
import json, math, os, random, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "pipeline"))
from lux import *  # noqa
from luxprops import *  # noqa
from noir import _C
from luxprops import _ss, _text

CHANNEL_NO = int(os.environ.get("CHANNEL_NO", 11))  # номер по порядку выхода на канале (папка в репо — story18)
OUT = sys.argv[1] if len(sys.argv) > 1 else "story18.mp4"

# captions: show the spoken account number as digits (idempotent; survives a re-run of tighten.py)
_RF = os.path.join(HERE, "audio", "result_final.json")
_r = json.load(open(_RF))
if any(w["word"].startswith("восемь-восемь") for w in _r["words"]):
    for w in _r["words"]:
        if w["word"].startswith("восемь-восемь"): w["word"] = "88888."
    json.dump(_r, open(_RF, "w"), ensure_ascii=False)

T = Timing(_RF); a = T.at

S = [(0.0, "hook"), (a("Тысяча девятьсот"), "intro"), (a("В Сингапуре"), "trader"), (a("Убытки он прячет"), "account"),
     (a("В девяносто втором"), "growth"), (a("А Лондон"), "star"), (a("Но есть проблема"), "quake"), (a("Лисон ставит"), "double"),
     (a("Двадцать третьего"), "note"), (a("Дыра"), "hole"), (a("Бэрингс рушится"), "fall"), (a("Лисона ловят"), "arrest"),
     (a("Урок"), "lesson"), (a("А ты бы"), "cta")]
SC = {n: s for s, n in S}
K = dict(y233=a("двести тридцать три"), royal=a("королевская семья"), pound=a("за один фунт"),
         barings=a("Банк Бэрингс"), louis=a("помогал Америке"),
         nick=a("Ник Лисон"), trades=a("сам торгует"), checks=a("сам проверяет"), nobody=a("Проверять его некому"),
         num=a("секретный счёт номер", end=True), lucky=a("Восьмёрка"),
         m2=a("два миллиона"), y94=a("К концу девяносто"), m208=a("двести восемь"),
         paper=a("на бумаге"), profit=a("огромную прибыль"),
         jan17=a("Семнадцатого января"), fall=a("Японский рынок"), more=a("ставит ещё больше"), win=a("чтобы отыграться"),
         note=a("оставляет записку"), sorry=a("Мне жаль"), gone=a("И исчезает"),
         m827=a("восемьсот двадцать семь"), x2=a("Вдвое больше"),
         dutch=a("Голландский банк"), pound2=a("один фунт", after=a("Голландский")), debts=a("вместе с долгами"),
         frank=a("во Франкфурте"), years=a("Шесть с половиной"), hist=a("Двести тридцать три", after=a("тюрьмы")), oneman=a("один человек"),
         costly=a("самые дорогие"), hidden=a("что прячут"), each=a("Каждая ставка"), bigger=a("больше предыдущей"))
STAMPS = [(0, "ЛОНДОН  ·  1995"), (SC["intro"], "ЛОНДОН  ·  1762–1995"), (SC["trader"], "СИНГАПУР  ·  1992–1995"),
          (SC["quake"], "КОБЕ, ЯПОНИЯ  ·  17.01.1995"), (SC["note"], "СИНГАПУР  ·  23.02.1995"), (SC["fall"], "ЛОНДОН  ·  МАРТ 1995"),
          (SC["arrest"], "ФРАНКФУРТ  ·  1995"), (SC["lesson"], "ИСТОРИЯ  ·  1995")]


def since(t, k, d=.5): return ease((t - K[k]) / d) if t > K[k] else 0.
def popk(t, k, d=.35): return (1.25 - .25 * eio((t - K[k]) / d)) if t > K[k] else 1.
def BIG(s, z=150, g=GOLD_G, glow=(200, 140, 50)): return spr(s, fs("Bold", z), gradient=g, glow=glow)
def RBIG(s, z=150): return BIG(s, z, RED_G, (190, 50, 30))


def slam_stamp(img, txt, col, cx, cy, lt, a_, rot=-10, scale=1.):
    if lt <= 0: return
    st = stamp(txt, col).rotate(rot, Image.BICUBIC, expand=True)
    put(img, st, cx, cy, min(1, lt / .1) * a_, 0, (1.8 - .8 * eio(lt / .22)) * scale)


def pill(img, text, cx, cy, q, sc=1., cols=((255, 226, 150), (214, 150, 52)), ink=(30, 20, 8), z=40):
    sp = spr(text, inter("Black", z), ink, tr=6)
    g = grad((sp.width + 10, sp.height - 20), *cols); m = Image.new("L", g.size)
    ImageDraw.Draw(m).rounded_rectangle([20, 18, g.width - 20, g.height - 18], 30, fill=255); g.putalpha(m)
    put(img, g, cx, cy, q, 0, sc); put(img, sp, cx, cy, q, 0, sc)


RPILL = ((255, 130, 100), (186, 44, 32))
GOLD_COIN = dict(col=((255, 230, 156), (196, 136, 44)), ink=(90, 56, 14))


def bar(img, x0, y, length, hgt, cols, a_):
    if length < 4 or a_ <= 0: return
    g = grad((int(length), hgt), *cols); m = Image.new("L", g.size)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, g.width - 1, hgt - 1], hgt // 2, fill=255); g.putalpha(m.point(lambda v: int(v * a_)))
    img.alpha_composite(g, (int(x0), int(y - hgt / 2)))


# ---------------------------------------------------------------- scenes
def sc_hook(img, lt, t, a_):
    put(img, shadowed(bank_facade("BARINGS", "ЛОНДОН  ·  1762")), W / 2, 700, a_, 0, .86 + .03 * eio(lt / 1.2))
    put(img, BIG("233 ГОДА", 120), W / 2, 365, since(t, "y233", .3) * a_, 0, popk(t, "y233"))
    if t > K["royal"]:
        q = since(t, "royal", .35)
        put(img, crown(), W / 2, 480, q * a_, 20 * (1 - q), .5 * popk(t, "royal"))
    if t > K["pound"]:
        q = since(t, "pound", .25)
        put(img, shadowed(silver_coin("£1", 140, **GOLD_COIN), 18, 12, .7), W / 2 + 270, 930, q * a_, 0, popk(t, "pound", .3), 8)
        rise(img, spr("продают за один фунт", fs("Italic", 56), (246, 160, 140)), W / 2 - 60, 1060, t - K["pound"], 0, a=a_)


def sc_intro(img, lt, t, a_):
    rise(img, CAP("1995  ·  БАНК BARINGS", 34, (232, 210, 170)), W / 2, 380, lt, 0, a=a_)
    put(img, shadowed(bank_facade("BARINGS", "ОСНОВАН В 1762")), W / 2, 680, ease(lt / .4) * a_, 0, .78)
    if t > K["louis"]:
        q = since(t, "louis", .3)
        put(img, BIG("1803", 120), W / 2, 960, q * a_, 0, popk(t, "louis"))
        rise(img, ITAL("финансировал покупку Луизианы", 50, (236, 214, 180)), W / 2, 1065, t - K["louis"], .2, a=a_)


def sc_trader(img, lt, t, a_):
    rise(img, CAP("СИНГАПУРСКИЙ ФИЛИАЛ", 32, (232, 210, 170)), W / 2, 370, lt, 0, a=a_)
    if t > K["nick"] - .1:
        put(img, BIG("Ник Лисон", 110), W / 2, 490, since(t, "nick", .3) * a_, 0, popk(t, "nick"))
    q1 = since(t, "trades", .35); q2 = since(t, "checks", .35)
    if q1: put(img, shadowed(name_plate("Н. ЛИСОН", "ТОРГОВЛЯ"), 16, 10, .6), W / 2, 680, q1 * a_, 30 * (1 - q1), .82, -2)
    if q2: put(img, shadowed(name_plate("Н. ЛИСОН", "ПРОВЕРКА СДЕЛОК"), 16, 10, .6), W / 2, 880, q2 * a_, 30 * (1 - q2), .82, 2)
    slam_stamp(img, "БЕЗ КОНТРОЛЯ", STAMP_RED, W / 2 + 150, 1030, t - K["nobody"], a_, -8, .95)


def sc_account(img, lt, t, a_):
    rise(img, CAP("СЕКРЕТНЫЙ СЧЁТ ДЛЯ УБЫТКОВ", 32, (232, 210, 170)), W / 2, 370, lt, 0, a=a_)
    put(img, shadowed(folder("СЧЁТ 88888", 3), 16, 12, .7), W / 2 - 180, 600, ease(lt / .4) * a_, 0, 1.15, -6)
    put(img, shadowed(padlock(), 16, 12, .7), W / 2 + 220, 610, ease((lt - .3) / .4) * a_, 0, .6, 6)
    for k in range(5):
        tk = K["num"] + k * .42
        if t > tk:
            q = eio((t - tk) / .25)
            put(img, BIG("8", 190), W / 2 + (k - 2) * 150, 880, q * a_, 0, 1.4 - .4 * q)
    if t > K["lucky"]:
        pill(img, "8 — СЧАСТЛИВОЕ ЧИСЛО", W / 2, 1060, since(t, "lucky", .3) * a_, popk(t, "lucky", .3), z=38)


def sc_growth(img, lt, t, a_):
    rise(img, CAP("УБЫТКИ НА СЧЁТЕ 88888", 32, (232, 210, 170)), W / 2, 370, lt, 0, a=a_)
    x0 = 170; full = 740
    q1 = since(t, "m2", .4)
    if q1:
        put(img, SMALL("КОНЕЦ 1992", (220, 200, 170)), x0 + 70, 520, q1 * a_)
        bar(img, x0, 580, max(10, full * 2 / 208 * 3) * q1, 54, ((255, 130, 100), (186, 44, 32)), a_)
        put(img, spr("−£2 млн", fs("Bold", 64), gradient=RED_G), x0 + 260, 580, q1 * a_)
    q2 = since(t, "m208", 1.0)
    if t > K["y94"]:
        put(img, SMALL("КОНЕЦ 1994", (220, 200, 170)), x0 + 70, 740, since(t, "y94", .3) * a_)
        bar(img, x0, 800, max(10, full * q2), 54, ((255, 130, 100), (186, 44, 32)), a_)
    if q2:
        n = max(2, int(208 * q2))
        put(img, RBIG(f"−£{n} МЛН", 130), W / 2, 980, since(t, "m208", .2) * a_, 0, popk(t, "m208"))


def sc_star(img, lt, t, a_):
    q = ease(lt / .4) * a_
    card(img, (90, 430, 525, 1010), q, border=LINE)
    card(img, (555, 430, 990, 1010), q * since(t, "paper", .4), border=(200, 80, 60))
    put(img, CAP("ЛОНДОН ВИДИТ", 30, (232, 210, 170)), 307, 490, q)
    put(img, crown(), 307, 640, q, 0, .45)
    put(img, BIG("ЗВЕЗДА", 74), 307, 790, q)
    if t > K["profit"]:
        put(img, BIG("+ ПРИБЫЛЬ", 62), 307, 920, since(t, "profit", .3) * a_, 0, popk(t, "profit"))
    if t > K["paper"]:
        qq = since(t, "paper", .4) * a_
        put(img, CAP("НА САМОМ ДЕЛЕ", 30, (240, 170, 150)), 772, 490, qq)
        put(img, spr("СЧЁТ 88888", inter("Black", 46), (240, 200, 180), tr=4), 772, 640, qq)
        put(img, spr("−£208 млн", fs("Bold", 76), gradient=RED_G, glow=(190, 50, 30)), 772, 790, qq)
        put(img, ITAL("спрятано", 50, (236, 170, 150)), 772, 920, qq)


def sc_quake(img, lt, t, a_):
    news(img, lt, a_, "Землетрясение", "Кобе, Япония", "17 ЯНВАРЯ 1995  ·  РЫНОК ПАДАЕТ", kicker="СРОЧНО", stamp_txt="NIKKEI")


def sc_double(img, lt, t, a_):
    rise(img, CAP("ЛИСОН УДВАИВАЕТ СТАВКИ", 32, (240, 170, 150)), W / 2, 370, lt, 0, a=a_)
    x0, x1, yt, yb = 170, 910, 480, 820
    xs = np.linspace(0, 1, 40); ys = .9 - .75 * xs ** 1.3 + .05 * np.sin(xs * 23)
    n = max(2, int(40 * eio(lt / 1.2)))
    chart_line(img, [(x0 + (x1 - x0) * xs[i], yb - (yb - yt) * ys[i]) for i in range(n)], (236, 80, 60), a_)
    put(img, SMALL("ЯПОНСКИЙ РЫНОК", (220, 190, 170)), x0 + 120, yt - 20, ease(lt / .4) * a_)
    for k in range(5):
        tk = K["more"] + .15 + k * .2
        if t > tk:
            q = eio((t - tk) / .25); h = 50 + k * 45
            put(img, bar_sprite(h), W / 2 - 200 + k * 100, 1100 - h / 2, q * a_)
    if t > K["win"]:
        pill(img, "ЧТОБЫ ОТЫГРАТЬСЯ", W / 2, 900, since(t, "win", .3) * a_, popk(t, "win", .3), cols=RPILL, ink=(255, 240, 230), z=38)


def sc_note(img, lt, t, a_):
    rise(img, CAP("23 ФЕВРАЛЯ 1995", 34, (232, 210, 170)), W / 2, 370, lt, 0, a=a_)
    g = since(t, "gone", .8)
    if t > K["note"] - .2:
        q = ease((t - K["note"] + .2) / .4)
        nt = note_paper(["«Мне жаль.»"], sign="— Ник")
        put(img, shadowed(nt, 18, 12, .7), W / 2 + 160 * g, 700 - 120 * g, q * a_ * (1 - g), 0, .95 - .25 * g, -3 + 25 * g)
    if t > K["gone"]:
        put(img, ITAL("и исчезает", 72, (240, 200, 180)), W / 2, 960, since(t, "gone", .4) * a_)


def sc_hole(img, lt, t, a_):
    q = since(t, "m827", .25)
    put(img, CAP("ДЫРА В БАЛАНСЕ", 34, (240, 170, 150)), W / 2, 380, ease(lt / .4) * a_)
    if q: put(img, RBIG("£827 МЛН", 160), W / 2, 540, q * a_, 0, popk(t, "m827"))
    if t > K["x2"]:
        k = since(t, "x2", .8); x0 = 170; full = 740
        put(img, SMALL("ТОРГОВЫЙ КАПИТАЛ БАНКА", (232, 210, 160)), x0 + 200, 720, k * a_)
        bar(img, x0, 780, full / 2 * k, 56, ((255, 226, 150), (214, 150, 52)), a_)
        put(img, SMALL("УБЫТОК", (240, 170, 150)), x0 + 70, 880, k * a_)
        bar(img, x0, 940, full * k, 56, ((255, 130, 100), (186, 44, 32)), a_)
        put(img, BIG("× 2", 110), W / 2 + 230, 1070, since(t, "x2", .3) * a_, 0, popk(t, "x2"))


def sc_fall(img, lt, t, a_):
    cl = min(1., lt / .6)
    put(img, shadowed(bank_facade("BARINGS", "ЛОНДОН", closed=cl)), W / 2, 600, ease(lt / .3) * a_, 0, .78)
    slam_stamp(img, "БАНКРОТ", STAMP_RED, W / 2 + 120, 640, lt - .25, a_, -12, 1.25)
    if t > K["pound2"]:
        q = since(t, "pound2", .25)
        put(img, shadowed(silver_coin("£1", 120, **GOLD_COIN), 16, 10, .7), W / 2 - 230, 930, q * a_, 0, popk(t, "pound2"), -8)
        put(img, spr("ING  ·  5 МАРТА 1995", inter("Bold", 40), (240, 220, 180), tr=4), W / 2 + 140, 900, q * a_)
    if t > K["debts"]:
        pill(img, "+ ВСЕ ДОЛГИ", W / 2 + 140, 990, since(t, "debts", .3) * a_, popk(t, "debts", .3), cols=RPILL, ink=(255, 240, 230), z=38)


def sc_arrest(img, lt, t, a_):
    rise(img, CAP("АРЕСТОВАН ВО ФРАНКФУРТЕ", 32, (240, 170, 150)), W / 2, 370, lt, 0, a=a_)
    p = 1 - since(t, "hist", .4)
    if p > .01:
        put(img, shadowed(padlock(), 16, 12, .7), W / 2, 590, ease(lt / .4) * a_ * p, 0, .7)
        if t > K["years"]: put(img, RBIG("6,5 ЛЕТ", 150), W / 2, 870, since(t, "years", .25) * a_ * p, 0, popk(t, "years"))
        if t > K["years"] + .5: put(img, SMALL("ТЮРЬМА В СИНГАПУРЕ", (230, 200, 170)), W / 2, 980, since(t, "years", .8) * a_ * p)
    if t > K["hist"]:
        q = since(t, "hist", .3)
        put(img, BIG("233 ГОДА", 120), W / 2, 560, q * a_, 0, popk(t, "hist"))
        put(img, ITAL("истории банка", 54, (236, 214, 180)), W / 2, 660, q * a_)
    if t > K["oneman"]:
        q = since(t, "oneman", .3)
        put(img, spr("против", fs("Italic", 50), (220, 200, 170)), W / 2, 760, q * a_)
        put(img, RBIG("1 СЧЁТ", 130), W / 2, 880, q * a_, 0, popk(t, "oneman"))


def sc_lesson(img, lt, t, a_):
    rise(img, CAP("УРОК", 40, (232, 210, 170)), W / 2, 380, lt, 0, a=a_)
    if t > K["costly"]:
        rise(img, ITAL("Самые дорогие убытки —", 62), W / 2, 500, t - K["costly"], 0, a=a_)
        rise(img, spr("те, что прячут", fs("BoldItalic", 70), gradient=RED_G), W / 2, 585, t - K["costly"], .4, a=a_)
    if t > K["each"]:
        for k in range(6):
            tk = K["each"] + k * .25
            if t > tk:
                q = eio((t - tk) / .25); h = 40 + k * 55
                put(img, bar_sprite(h), W / 2 - 250 + k * 100, 1080 - h / 2, q * a_)
        if t > K["bigger"]:
            pill(img, "КАЖДАЯ СТАВКА БОЛЬШЕ", W / 2, 720, since(t, "bigger", .3) * a_, popk(t, "bigger", .3), cols=RPILL, ink=(255, 240, 230), z=36)


def sc_cta(img, lt, t, a_):
    rise(img, ITAL("А ты бы признался", 78), W / 2, 470, lt, 0, a=a_)
    rise(img, ITAL("в первом убытке?", 78), W / 2, 570, lt, .2, a=a_)
    q = ease((lt - .8) / .6) * a_
    o = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    d.rounded_rectangle([150, 700, 520, 820], 60, outline=LINE + (int(255 * q),), width=3)
    d.rounded_rectangle([560, 700, 930, 820], 60, outline=(226, 100, 80, int(255 * q)), width=3)
    img.alpha_composite(o)
    put(img, spr("ПРИЗНАЛСЯ", inter("Bold", 38), (236, 210, 160), tr=6), 335, 760, q)
    put(img, spr("ОТЫГРАЛСЯ", inter("Bold", 38), (236, 150, 130), tr=6), 745, 760, q)
    rise(img, CAP("ПИШИ В КОММЕНТАРИЯХ"), W / 2, 900, lt, 1.2, a=a_)
    rule(img, W / 2, 970, 120, ease((lt - 1.6) / .8) * a_)
    rise(img, spr("Подписывайся", fs("BoldItalic", 72), gradient=GOLD_G), W / 2, 1055, lt, 2.6, a=a_)


SCN = {n: globals()["sc_" + n] for _, n in S}


def red_fn(t):
    r = 0.
    for a0, a1, v in [(SC["quake"], SC["note"], .45), (SC["hole"], SC["arrest"], .55)]:
        if a0 - .4 < t < a1 + .1: r = max(r, v * ease((t - a0 + .4) / .4) * (1 - ease((t - a1 + .2) / .3)))
    return r


EMPH = [("двести тридцать три года", "gold"), ("королевская семья", "gold"), ("за один фунт", "red"), ("Ник Лисон", "gold"),
        ("Проверять его некому", "red"), ("88888", "gold"), ("счастливое число", "gold"), ("два миллиона фунтов минуса", "red"),
        ("двести восемь миллионов", "red"), ("огромную прибыль", "gold"), ("землетрясение в Кобе", "red"), ("ставит ещё больше", "red"),
        ("Мне жаль", "red"), ("восемьсот двадцать семь миллионов фунтов", "red"), ("Вдвое больше", "red"), ("Бэрингс рушится", "red"),
        ("Шесть с половиной лет тюрьмы", "red"), ("один человек с одним счётом", "gold"), ("те что прячут", "red"),
        ("больше предыдущей", "red"), ("признался в первом убытке", "gold")]

if __name__ == "__main__":
    starts = [s for s, _ in S][1:]
    render2(HERE, S, SCN, STAMPS, f"ИСТОРИИ ДЕНЕГ  ·  №{CHANNEL_NO}", OUT, emph=EMPH, red_fn=red_fn,
            footer=("НЕ ИНВЕСТИЦИОННЫЙ СОВЕТ", "РЕАЛЬНАЯ ИСТОРИЯ  ·  1995"),
            audio=dict(booms=[K["pound"], K["nobody"], K["jan17"], K["m827"], SC["fall"]],
                       risers=[(K["pound"] - 1.0, K["pound"]), (SC["quake"] - 1.0, SC["quake"])],
                       pings=[K["y233"], K["louis"], K["profit"], K["pound2"]],
                       ticks=[K["num"] + k * .42 for k in range(5)] + [K["more"] + .15 + k * .2 for k in range(5)],
                       whooshes=starts, hits=[K["sorry"], K["years"], K["oneman"]]))
