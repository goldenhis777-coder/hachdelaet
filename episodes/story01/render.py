"""Деньги по фактам №1 — «Купи, займи, умри»: как миллиардеры живут без налога на доход. Lux v2 + ведущий (assets/hero.png)."""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(ROOT, "pipeline"))
from lux import *  # noqa
from luxprops import *  # noqa
from noir import _C
from luxprops import _ss, _text
from hero import Hero, poster_word, speech, YELLOW, WHITE_P

CHANNEL_NO = int(os.environ.get("CHANNEL_NO", 1))
SERIES = os.environ.get("SERIES", "ДЕНЬГИ ПО ФАКТАМ")
OUT = sys.argv[1] if len(sys.argv) > 1 else "story01.mp4"
AH = os.environ.get("AUDIO_HOME", HERE)          # для черновика до озвучки: каталог с audio/result_final.json
T = Timing(os.path.join(AH, "audio", "result_final.json")); a = T.at
HERO = Hero(os.path.join(ROOT, "assets", "hero.png"))

S = [(0.0, "hook"), (a("Думаешь"), "scheme"), (a("Смотри"), "salary"), (a("А пока акции"), "unsold"),
     (a("Но есть проблема"), "problem"), (a("Поэтому богатые"), "borrow"), (a("Акции растут"), "roll"),
     (a("А потом третий"), "die"), (a("В Америке"), "name"), (a("Уоррен"), "buffett"),
     (a("Урок простой"), "lesson"), (a("А ты бы"), "cta")]
SC = {n: s for s, n in S}
K = dict(bezos=a("Джефф Безос"), b38=a("три целых"), zero=a("ноль"), fraud=a("обман"), schema=a("Это схема"), legal=a("и она законная"),
         salary=a("восемьдесят одна"), eng=a("обычного инженера"), stocks=a("это акции", after=a("богатство")),
         nosale=a("не проданы"), noinc=a("дохода нет"), notax=a("и налога нет"),
         live=a("Жить на что-то"), house=a("дома"), yacht=a("яхты"), jet=a("самолёты"), sell=a("Продашь акции"), tax1=a("сразу налог"),
         bank=a("идут в банк"), loan=a("кредит под залог"), notinc=a("это не доход"), zero2=a("Налог ноль", after=a("не доход")),
         grow=a("растут дальше"), newl=a("новый кредит"), old=a("гасишь им старый"),
         step3=a("третий шаг"), dies=a("Человек умирает"), heirs=a("Наследники"), price=a("по цене"), gone=a("просто исчезает"),
         buy=a("купи"), borrow=a("займи"), die=a("умри"),
         buff=a("Уоррен Баффетт"), b24=a("двадцать четыре"), pct=a("одну десятую"),
         nosell=a("не продают"), borrow2=a("они занимают"), ask=a("взял кредит"))
STAMPS = [(0, "США  ·  2007"), (SC["salary"], "АМАЗОН  ·  ЗАРПЛАТА CEO"), (SC["borrow"], "СХЕМА  ·  ШАГ 2"),
          (SC["die"], "СХЕМА  ·  ШАГ 3"), (SC["buffett"], "США  ·  2014–2018"), (SC["lesson"], "ИТОГ")]


def since(t, k, d=.5): return ease((t - K[k]) / d) if t > K[k] else 0.
def popk(t, k, d=.35): return (1.25 - .25 * eio((t - K[k]) / d)) if t > K[k] else 1.
def BIG(s, z=150, g=GOLD_G, glow=(200, 140, 50)): return spr(s, fs("Bold", z), gradient=g, glow=glow)
def RBIG(s, z=150): return BIG(s, z, RED_G, (190, 50, 30))
def P(s, z=120, c=YELLOW): return poster_word(s, z, c)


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
GPILL = ((150, 230, 150), (40, 150, 70))
USD = dict(col=(196, 214, 176), ink=(30, 70, 44), band="$10 000", unit="ДОЛЛАРОВ", year="USA", mono="$")
CERT = dict(company=("АКЦИИ", "АМАЗОН"), shares="100", year="2007", col=(226, 222, 196), ink=(40, 70, 60))


def bubble(img, text, cx, cy, t, t0, a_, z=44):
    if t < t0: return
    q = eio((t - t0) / .25)
    put(img, speech(text, z), cx, cy, q * a_, 0, .6 + .4 * back((t - t0) / .3))


def arrow(img, x0, y0, x1, y1, q, col=(255, 208, 36)):
    if q <= 0: return
    o = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    xe, ye = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q
    d.line([(x0, y0), (xe, ye)], fill=(8, 6, 4, 255), width=22); d.line([(x0, y0), (xe, ye)], fill=col + (255,), width=12)
    ang = math.atan2(ye - y0, xe - x0)
    pts = [(xe + 34 * math.cos(ang), ye + 34 * math.sin(ang)), (xe + 30 * math.cos(ang + 2.4), ye + 30 * math.sin(ang + 2.4)),
           (xe + 30 * math.cos(ang - 2.4), ye + 30 * math.sin(ang - 2.4))]
    d.polygon(pts, fill=col + (255,), outline=(8, 6, 4, 255))
    img.alpha_composite(o)


# ---------------------------------------------------------------- scenes
def sc_hook(img, lt, t, a_):
    put(img, CAP("ДЖЕФФ БЕЗОС  ·  2007", 34, (232, 210, 170)), W / 2, 370, since(t, "bezos", .4) * a_)
    if t > K["b38"]:
        put(img, BIG("+$3,8 МЛРД", 140), W / 2, 500, since(t, "b38", .3) * a_, 0, popk(t, "b38"))
        rise(img, ITAL("рост состояния за год", 50, (236, 214, 180)), W / 2, 600, t - K["b38"], .2, a=a_)
    HERO.draw(img, t, W / 2 + 250, 1190, 520, a_, pops=[K["b38"]], shake=[K["zero"]], enter=0.)
    if t > K["zero"]:
        q = since(t, "zero", .25)
        put(img, P("НАЛОГ: $0", 120, YELLOW), W / 2 - 170, 800, q * a_, 0, popk(t, "zero"), -4)
        put(img, SMALL("ФЕДЕРАЛЬНЫЙ НАЛОГ НА ДОХОД", (236, 200, 170)), W / 2 - 170, 900, q * a_)


def sc_scheme(img, lt, t, a_):
    HERO.draw(img, t, 230, 1180, 600, a_, pops=[K["schema"]], flip=True)
    bubble(img, "ОБМАН?", 330, 520, t, K["fraud"] - .1, a_, 56)
    if t > K["schema"]:
        put(img, P("ЭТО СХЕМА", 130, WHITE_P), W / 2 + 140, 700, since(t, "schema", .25) * a_, 0, popk(t, "schema"), 3)
    slam_stamp(img, "ЗАКОННАЯ", (40, 140, 70), W / 2 + 170, 880, t - K["legal"], a_, -8, 1.2)


def sc_salary(img, lt, t, a_):
    rise(img, CAP("ЗАРПЛАТА БЕЗОСА В АМАЗОНЕ", 32, (232, 210, 170)), W / 2, 370, lt, 0, a=a_)
    HERO.draw(img, t, 880, 1180, 520, a_, pops=[K["eng"]])
    if t > K["salary"] - .2:
        q = since(t, "salary", .3)
        put(img, shadowed(cheque("ДЖ. БЕЗОС", "$81 840.00", "EIGHTY ONE THOUSAND EIGHT HUNDRED FORTY"), 18, 12, .7),
            W / 2 - 110, 560, q * a_, 30 * (1 - q), .78, -4)
        put(img, P("$81 840 / ГОД", 84, WHITE_P), W / 2 - 110, 750, q * a_, 0, popk(t, "salary"))
    if t > K["eng"]:
        pill(img, "КАК У ИНЖЕНЕРА", W / 2 - 110, 860, since(t, "eng", .3) * a_, popk(t, "eng", .3), z=38)
    if t > K["stocks"]:
        q = since(t, "stocks", .35)
        put(img, shadowed(stock_cert(**CERT), 18, 12, .7), W / 2 - 120, 1030, q * a_, 40 * (1 - q), .55, 5)
        put(img, P("ВСЁ — АКЦИИ", 80, YELLOW), W / 2 - 110, 1130, q * a_, 0, popk(t, "stocks"))


def sc_unsold(img, lt, t, a_):
    rise(img, CAP("ПОКА АКЦИИ НЕ ПРОДАНЫ", 32, (232, 210, 170)), W / 2, 370, lt, 0, a=a_)
    put(img, shadowed(stock_cert(**CERT), 18, 12, .7), W / 2 - 120, 560, ease(lt / .4) * a_, 0, .72, -3)
    put(img, shadowed(padlock(), 16, 12, .7), W / 2 + 120, 640, since(t, "nosale", .35) * a_, 0, .5 * popk(t, "nosale"), 8)
    HERO.draw(img, t, 880, 1180, 520, a_, pops=[K["notax"]])
    if t > K["noinc"]:
        put(img, P("ДОХОД: $0", 100, WHITE_P), W / 2 - 110, 860, since(t, "noinc", .25) * a_, 0, popk(t, "noinc"))
    if t > K["notax"]:
        put(img, P("НАЛОГ: $0", 100, YELLOW), W / 2 - 110, 1000, since(t, "notax", .25) * a_, 0, popk(t, "notax"))


def sc_problem(img, lt, t, a_):
    rise(img, CAP("НО ЕСТЬ ПРОБЛЕМА", 36, (240, 170, 150)), W / 2, 370, lt, 0, a=a_)
    HERO.draw(img, t, 200, 1180, 540, a_, shake=[K["tax1"]], flip=True)
    if t > K["house"]: put(img, shadowed(icon_house(180), 14, 10, .7), W / 2 + 230, 520, since(t, "house", .3) * a_, 0, popk(t, "house"))
    if t > K["yacht"]: put(img, shadowed(anchor(), 14, 10, .7), W / 2 - 20, 560, since(t, "yacht", .3) * a_, 0, .55 * popk(t, "yacht"), -8)
    if t > K["jet"]: put(img, shadowed(private_jet(), 16, 12, .7), W / 2 + 150, 740, since(t, "jet", .35) * a_, 40 * (1 - since(t, "jet", .35)), .62, -6)
    if t > K["sell"]:
        pill(img, "ПРОДАЛ АКЦИИ", W / 2 + 140, 920, since(t, "sell", .3) * a_, popk(t, "sell", .3), cols=RPILL, ink=(255, 240, 230), z=40)
    if t > K["tax1"]:
        put(img, P("= НАЛОГ", 110, (255, 96, 70)), W / 2 + 140, 1050, since(t, "tax1", .25) * a_, 0, popk(t, "tax1"))


def sc_borrow(img, lt, t, a_):
    put(img, shadowed(bank_facade("БАНК", "КРЕДИТ ПОД ЗАЛОГ АКЦИЙ"), 18, 12, .7), W / 2, 560, ease(lt / .4) * a_, 0, .62)
    HERO.draw(img, t, 900, 1180, 480, a_, pops=[K["zero2"]])
    if t > K["loan"]:
        q = since(t, "loan", .5)
        put(img, shadowed(stock_cert(**CERT), 16, 10, .7), 220, 860, q * a_, 0, .38, -6)
        arrow(img, 360, 860, 520, 860, ease((t - K["loan"] - .3) / .5))
        put(img, shadowed(money_bundle(**USD), 16, 10, .7), 650, 860, since(t, "loan", .9) * a_, 0, .62, 6)
    slam_stamp(img, "НЕ ДОХОД", STAMP_RED, 640, 780, t - K["notinc"], a_, -10, 1.0)
    if t > K["zero2"]:
        put(img, P("НАЛОГ: $0", 100, YELLOW), 420, 1060, since(t, "zero2", .25) * a_, 0, popk(t, "zero2"))


def sc_roll(img, lt, t, a_):
    rise(img, CAP("АКЦИИ РАСТУТ ДАЛЬШЕ", 32, (232, 210, 170)), W / 2, 370, lt, 0, a=a_)
    x0, x1, yt, yb = 150, 760, 470, 760
    xs = np.linspace(0, 1, 40); ys = .08 + .8 * xs ** 1.6 + .04 * np.sin(xs * 19)
    n = max(2, int(40 * eio(lt / 1.4)))
    chart_line(img, [(x0 + (x1 - x0) * xs[i], yb - (yb - yt) * ys[i]) for i in range(n)], (110, 220, 120), a_)
    HERO.draw(img, t, 900, 1180, 480, a_, pops=[K["newl"]])
    if t > K["newl"]:
        q = since(t, "newl", .35)
        put(img, shadowed(cheque("НОВЫЙ КРЕДИТ", "$100 000 000", "ONE HUNDRED MILLION"), 14, 10, .7), 420, 900, q * a_, 30 * (1 - q), .5, -4)
    if t > K["old"]:
        q = since(t, "old", .35)
        arrow(img, 420, 990, 420, 1040, q)
        pill(img, "ГАСИТ СТАРЫЙ", 420, 1100, q * a_, popk(t, "old", .3), cols=GPILL, ink=(10, 30, 14), z=38)


def sc_die(img, lt, t, a_):
    put(img, P("ШАГ 3", 120, WHITE_P), W / 2, 420, ease(lt / .3) * a_, 0, 1 + .2 * (1 - eio(lt / .3)))
    HERO.draw(img, t, 900, 1180, 480, a_, shake=[K["gone"]])
    if t > K["dies"]:
        q = since(t, "dies", .4)
        put(img, shadowed(candle_body(), 14, 10, .6), 300, 700, q * a_, 0, .55)
        fl = flame(); put(img, fl, 300, 700 - 300 * .55 / 2 - 30 + 4 * math.sin(t * 9), q * a_ * (1 - since(t, "gone", .5)), 0, .55)
    if t > K["heirs"]:
        q = since(t, "heirs", .4)
        put(img, shadowed(envelope("НАСЛЕДСТВО", (40, 120, 70)), 14, 10, .7), 600, 700, q * a_, 30 * (1 - q), .62, 6)
    if t > K["price"]:
        g = 1 - since(t, "gone", .8)
        put(img, BIG("РОСТ ЗА ДЕСЯТИЛЕТИЯ", 64), W / 2 - 80, 900, since(t, "price", .3) * a_ * g)
        x = 200; full = 560
        o = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
        d.rounded_rectangle([x, 970, x + full * since(t, "price", .7), 1030], 30, fill=(255, 208, 36, int(255 * a_ * g)), outline=(8, 6, 4, int(255 * a_ * g)), width=5)
        img.alpha_composite(o)
    if t > K["gone"]:
        put(img, P("ИСЧЕЗ", 120, (255, 96, 70)), W / 2 - 80, 1000, since(t, "gone", .3) * a_, 0, popk(t, "gone"), -5)


def sc_name(img, lt, t, a_):
    rise(img, CAP("В АМЕРИКЕ ЭТО НАЗЫВАЮТ", 34, (232, 210, 170)), W / 2, 380, lt, 0, a=a_)
    HERO.draw(img, t, 880, 1180, 500, a_, pops=[K["buy"], K["borrow"], K["die"]])
    for i, (k, w, c) in enumerate([("buy", "КУПИ", WHITE_P), ("borrow", "ЗАЙМИ", YELLOW), ("die", "УМРИ", (255, 96, 70))]):
        if t > K[k]:
            put(img, P(w, 150, c), 380 + (i - 1) * 40, 560 + i * 190, since(t, k, .2) * a_, 0, popk(t, k), (-1) ** i * 3)


def sc_buffett(img, lt, t, a_):
    rise(img, CAP("УОРРЕН БАФФЕТТ  ·  2014–2018", 32, (232, 210, 170)), W / 2, 370, lt, 0, a=a_)
    HERO.draw(img, t, 200, 1180, 500, a_, shake=[K["pct"]], flip=True)
    if t > K["b24"]:
        put(img, BIG("+$24,3 МЛРД", 130), W / 2 + 90, 540, since(t, "b24", .3) * a_, 0, popk(t, "b24"))
        rise(img, ITAL("рост состояния за 5 лет", 48, (236, 214, 180)), W / 2 + 90, 640, t - K["b24"], .2, a=a_)
    if t > K["pct"]:
        q = since(t, "pct", .3)
        put(img, SMALL("НАЛОГИ ОТ ЭТОГО РОСТА", (236, 200, 170)), W / 2 + 120, 780, q * a_)
        put(img, P("0,1%", 200, YELLOW), W / 2 + 120, 920, q * a_, 0, popk(t, "pct"))


def sc_lesson(img, lt, t, a_):
    rise(img, CAP("УРОК", 40, (232, 210, 170)), W / 2, 380, lt, 0, a=a_)
    HERO.draw(img, t, 880, 1180, 520, a_, pops=[K["borrow2"]])
    if t > K["nosell"]:
        put(img, P("БОГАТЫЕ", 96, WHITE_P), W / 2 - 150, 560, since(t, "nosell", .25) * a_)
        put(img, P("НЕ ПРОДАЮТ", 96, WHITE_P), W / 2 - 150, 680, since(t, "nosell", .3) * a_, 0, popk(t, "nosell"))
    if t > K["borrow2"]:
        put(img, P("ОНИ ЗАНИМАЮТ", 92, YELLOW), W / 2 - 130, 860, since(t, "borrow2", .25) * a_, 0, popk(t, "borrow2"), -3)


def sc_cta(img, lt, t, a_):
    HERO.draw(img, t, 230, 1180, 560, a_, flip=True)
    bubble(img, "А ТЫ БЫ ВЗЯЛ КРЕДИТ ПОД КВАРТИРУ РАДИ ЯХТЫ?", 620, 520, t, SC["cta"] + .1, a_, 44)
    q = ease((lt - 1.4) / .5) * a_
    pill(img, "ВЗЯЛ БЫ", 520, 820, q, cols=GPILL, ink=(10, 30, 14), z=40)
    pill(img, "НИ ЗА ЧТО", 830, 820, q, cols=RPILL, ink=(255, 240, 230), z=40)
    rise(img, CAP("ПИШИ В КОММЕНТАРИЯХ"), 680, 940, lt, 1.8, a=a_)
    rise(img, spr("Подписывайся", fs("BoldItalic", 72), gradient=GOLD_G), 680, 1040, lt, 2.6, a=a_)


SCN = {n: globals()["sc_" + n] for _, n in S}


def red_fn(t):
    r = 0.
    for a0, a1, v in [(SC["problem"], SC["borrow"], .45), (SC["die"], SC["name"], .4)]:
        if a0 - .4 < t < a1 + .1: r = max(r, v * ease((t - a0 + .4) / .4) * (1 - ease((t - a1 + .2) / .3)))
    return r


EMPH = [("три целых восемь десятых миллиарда", "gold"), ("ноль", "red"), ("схема", "gold"), ("законная", "gold"),
        ("восемьдесят одна тысяча долларов", "gold"), ("акции", "gold"), ("дохода нет", "red"), ("налога нет", "red"),
        ("Но есть проблема", "red"), ("сразу налог", "red"), ("под залог своих акций", "gold"), ("это не доход", "red"),
        ("Человек умирает", "red"), ("просто исчезает", "red"), ("купи займи умри", "gold"),
        ("двадцать четыре миллиарда", "gold"), ("одну десятую процента", "red"), ("они занимают", "gold")]

if __name__ == "__main__":
    starts = [s for s, _ in S][1:]
    render2(AH, S, SCN, STAMPS, f"{SERIES}  ·  №{CHANNEL_NO}", OUT, emph=EMPH, red_fn=red_fn,
            footer=("НЕ ИНВЕСТИЦИОННЫЙ СОВЕТ", "ДАННЫЕ НАЛОГОВОЙ США  ·  PROPUBLICA"),
            audio=dict(booms=[K["zero"], K["tax1"], K["dies"], K["pct"]],
                       risers=[(K["zero"] - 1.0, K["zero"]), (SC["problem"] - 1.0, SC["problem"])],
                       pings=[K["b38"], K["salary"], K["noinc"], K["notax"], K["zero2"], K["b24"]],
                       ticks=[K["house"], K["yacht"], K["jet"], K["buy"], K["borrow"], K["die"]],
                       whooshes=starts, hits=[K["schema"], K["notinc"], K["gone"], K["borrow2"]]))
