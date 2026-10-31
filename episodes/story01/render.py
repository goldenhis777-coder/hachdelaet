"""Деньги по фактам №1 — «Купи, займи, умри». Диалог как у референса: главный (A, слева) объясняет,
второй (B, справа) спрашивает. Позы: assets/poses (A), assets/poses_b (B). Бежевый фон, иконка сверху,
субтитр по одному слову над тем, кто говорит."""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "pipeline"))
from noir import Timing, W, H, put, ease, eio
from episode import stamp, STAMP_RED
from luxprops import *  # noqa
from flat import render_duo, icon_pop, label, INK
from PIL import Image, ImageDraw

CHANNEL_NO = int(os.environ.get("CHANNEL_NO", 1))
SERIES = os.environ.get("SERIES", "ДЕНЬГИ ПО ФАКТАМ")
OUT = sys.argv[1] if len(sys.argv) > 1 else "story01.mp4"
AH = os.environ.get("AUDIO_HOME", HERE)
RF = json.load(open(os.path.join(AH, "audio", "result_final.json")))
T = Timing(os.path.join(AH, "audio", "result_final.json")); a = T.at
L = [l["start"] for l in RF["lines"]]

GREEN, RED_ = (34, 140, 70), (210, 46, 34)
USD = dict(col=(196, 214, 176), ink=(30, 70, 44), band="$10 000", unit="ДОЛЛАРОВ", year="USA", mono="$")
CERT = dict(company=("АКЦИИ", "АМАЗОН"), shares="100", year="2007", col=(232, 228, 204), ink=(40, 70, 60))
IY = 430

K = dict(b38=a("три целых"), zero=a("ноль"), salary=a("Смотри"), stocks=a("Всё его"), tax1=a("сразу налог"),
         house=a("Дома"), yacht=a("яхты"), jet=a("самолёты"), loan=a("берёшь кредит"), notinc=a("А кредит"),
         zero2=a("Налог ноль", after=a("не доход")), newl=a("Берёшь новый"), old=a("гасишь им старый"),
         step3=a("третий шаг"), dies=a("Человек умирает"), heirs=a("Наследники"), gone=a("и весь рост"),
         buy=a("купи"), borrow=a("займи"), die=a("умри"), b24=a("двадцать четыре"), pct=a("А налогов"),
         flat=a("под квартиру"), yacht2=a("ради яхты"))


def lab(img, text, y, lt, t0=0., z=110, col=INK, x=W / 2, rot=0.):
    icon_pop(img, label(text, z, col), x, y, lt, t0, 1., rot)


def chart(img, lt, x0=250, x1=830, yt=280, yb=600, col=GREEN):
    xs = np.linspace(0, 1, 40); ys = .08 + .8 * xs ** 1.6 + .04 * np.sin(xs * 19)
    n = max(2, int(40 * eio(lt / 1.0)))
    o = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    d.line([(x0, yb), (x1, yb)], fill=(60, 50, 40, 120), width=4); d.line([(x0, yb), (x0, yt)], fill=(60, 50, 40, 120), width=4)
    d.line([(x0 + (x1 - x0) * xs[i], yb - (yb - yt) * ys[i]) for i in range(n)], fill=col + (255,), width=12, joint="curve")
    img.alpha_composite(o)


def arrow(img, x0, y0, x1, y1, q, col=INK):
    if q <= 0: return
    o = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    xe, ye = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q
    d.line([(x0, y0), (xe, ye)], fill=col + (255,), width=10)
    g = math.atan2(ye - y0, xe - x0)
    d.polygon([(xe + 30 * math.cos(g), ye + 30 * math.sin(g)), (xe + 26 * math.cos(g + 2.4), ye + 26 * math.sin(g + 2.4)),
               (xe + 26 * math.cos(g - 2.4), ye + 26 * math.sin(g - 2.4))], fill=col + (255,))
    img.alpha_composite(o)


def slam(img, txt, col, cx, cy, lt, t0, rot=-10, sc=1.):
    k = lt - t0
    if k <= 0: return
    st = stamp(txt, col).rotate(rot, Image.BICUBIC, expand=True)
    put(img, st, cx, cy, min(1, k / .1), 0, (1.8 - .8 * eio(k / .22)) * sc)


# --------------------------------------------------------------- иконки (img, lt, t)
def i_q(img, lt, t): lab(img, "?", IY, lt, 0, 360, RED_)
def i_bezos(img, lt, t):
    icon_pop(img, money_bundle(**USD), W / 2, IY - 20, lt, 0, 1.1, -4); lab(img, "налоги Безоса?", 660, lt, .25, 70)
def i_b38(img, lt, t):
    chart(img, lt); lab(img, "+$3,8 млрд", 700, lt, .3, 96, GREEN)
def i_zero(img, lt, t): lab(img, "$0", IY, lt, 0, 300, RED_); lab(img, "налог на доход", 640, lt, .15, 60)
def i_legal(img, lt, t): icon_pop(img, gavel(), W / 2, IY, lt, 0, 1.3); slam(img, "ЗАКОННО", GREEN, W / 2 + 60, IY + 150, lt, .5, -8, 1.3)
def i_salary(img, lt, t):
    if t < K["stocks"]:
        icon_pop(img, cheque("ДЖ. БЕЗОС", "$81 840.00", "EIGHTY ONE THOUSAND EIGHT HUNDRED FORTY"), W / 2, IY - 20, lt, 0, .85, -3)
        lab(img, "$81 840 в год", 680, lt, .4, 80)
    else:
        icon_pop(img, stock_cert(**CERT), W / 2, IY, t - K["stocks"], 0, .95, 3)
def i_cert(img, lt, t): icon_pop(img, stock_cert(**CERT), W / 2, IY, lt, 0, .9, -3)
def i_sell(img, lt, t):
    icon_pop(img, stock_cert(**CERT), W / 2, IY, lt, 0, .9, -3)
    if t > K["tax1"]: slam(img, "НАЛОГ", STAMP_RED, W / 2 + 40, IY + 20, t - K["tax1"], 0, -12, 1.5)
def i_life(img, lt, t):
    if t > K["house"]: icon_pop(img, icon_house(300, (230, 170, 80)), 230, IY - 40, t - K["house"], 0, 1.)
    if t > K["yacht"]: icon_pop(img, anchor(), W / 2 + 10, IY + 60, t - K["yacht"], 0, .95, -8)
    if t > K["jet"]: icon_pop(img, private_jet(), 790, IY - 90, t - K["jet"], 0, .62, -6)
def i_bank(img, lt, t):
    if t < K["loan"]: icon_pop(img, bank_facade("БАНК", "КРЕДИТЫ"), W / 2, IY, lt, 0, 1.0); return
    k = t - K["loan"]
    icon_pop(img, stock_cert(**CERT), 230, IY, k, 0, .55, -6)
    arrow(img, 430, IY, 590, IY, ease((k - .4) / .4))
    icon_pop(img, money_bundle(**USD), 800, IY, k, .7, .95, 6)
    lab(img, "кредит под залог", 680, k, 1.0, 64)
def i_notinc(img, lt, t):
    icon_pop(img, money_bundle(**USD), W / 2, IY - 30, lt, 0, 1.2, 4)
    slam(img, "НЕ ДОХОД", STAMP_RED, W / 2, IY + 20, lt, .4, -10, 1.3)
    if t > K["zero2"]: lab(img, "налог $0", 700, t - K["zero2"], 0, 90, GREEN)
def i_repay(img, lt, t): icon_pop(img, cheque("БАНК", "$100 000 000", "ONE HUNDRED MILLION"), W / 2, IY, lt, 0, .8, -3); lab(img, "вернуть?", 680, lt, .3, 80)
def i_roll(img, lt, t):
    if t < K["newl"]: chart(img, lt); lab(img, "акции растут", 700, lt, .3, 70); return
    k = t - K["newl"]
    icon_pop(img, cheque("НОВЫЙ КРЕДИТ", "$100 000 000", "ONE HUNDRED MILLION"), W / 2, IY - 70, k, 0, .6, -3)
    if t > K["old"]:
        k2 = t - K["old"]; arrow(img, W / 2, IY + 60, W / 2, IY + 170, ease(k2 / .3))
        icon_pop(img, cheque("СТАРЫЙ КРЕДИТ", "$100 000 000", "ONE HUNDRED MILLION"), W / 2, IY + 280, k2, .2, .5, 2)
        slam(img, "ПОГАШЕН", GREEN, W / 2 + 120, IY + 290, k2, .5, -8, .9)
def i_die(img, lt, t):
    if t < K["dies"]: lab(img, "шаг 3", IY, lt, 0, 150); return
    if t < K["heirs"]:
        k = t - K["dies"]
        icon_pop(img, candle_body(), W / 2, IY + 60, k, 0, 1.05)
        put(img, flame(), W / 2, IY + 60 - 158 - 40 + 4 * math.sin(t * 9), min(1, k / .3), 0, 1.05); return
    k = t - K["heirs"]
    icon_pop(img, envelope("НАСЛЕДСТВО", (40, 120, 70)), W / 2 - 160, IY, k, 0, .9, -4)
    icon_pop(img, stock_cert(**CERT), W / 2 + 210, IY + 60, k, .4, .6, 6)
def i_gone(img, lt, t):
    g = 1 - ease((lt - .6) / .6)
    if g > .01:
        o = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(o)
        d.rounded_rectangle([220, IY - 40, 220 + 640 * min(1, lt / .4), IY + 40], 40, fill=GREEN + (int(255 * g),))
        img.alpha_composite(o); put(img, label("рост за десятилетия", 54), W / 2, IY - 110, g)
    lab(img, "налог на рост: $0", IY + 150, lt, .9, 80, RED_)
def i_name(img, lt, t):
    for i, (k, w, c) in enumerate([("buy", "купи", INK), ("borrow", "займи", GREEN), ("die", "умри", RED_)]):
        if t > K[k]: lab(img, w, 250 + i * 195, t - K[k], 0, 135, c, W / 2 + (i - 1) * 60, (-1) ** i * 3)
def i_others(img, lt, t): lab(img, "а другие?", IY, lt, 0, 110)
def i_buff(img, lt, t): chart(img, lt); lab(img, "+$24,3 млрд", 700, lt, .3, 96, GREEN)
def i_pct(img, lt, t): lab(img, "0,1%", IY, lt, 0, 260, RED_); lab(img, "налогов от роста", 640, lt, .15, 60)
def i_me(img, lt, t): icon_pop(img, icon_house(320, (230, 170, 80)), W / 2, IY, lt, 0, 1.); lab(img, "а мне можно?", 680, lt, .3, 70)
def i_cta(img, lt, t):
    icon_pop(img, icon_house(320, (230, 170, 80)), W / 2 - 190, IY, lt, 0, 1.)
    if t > K["yacht2"]:
        icon_pop(img, anchor(), W / 2 + 210, IY + 30, t - K["yacht2"], 0, .95, 8)
        lab(img, "?", IY, t - K["yacht2"], .3, 200, RED_, W / 2 + 10)


S = lambda t, shot, icon, a_="crossed", b="stand", **kw: dict(t=max(0., t - .05), shot=shot, icon=icon, a=a_, b=b, **kw)
SCENES = [
    S(0.0, "two", i_bezos, "crossed", "think"),
    S(L[1], "two", i_b38, "point", "stand"),
    S(K["zero"] - .3, "closeA", i_zero, "crossed_b"),
    S(L[2], "closeB", i_zero, b="surprised"),
    S(L[3], "two", i_legal, "point_b", "think"),
    S(L[4], "closeB", i_q, b="shrug"),
    S(L[5], "two", i_salary, "wave", "think"),
    S(L[6], "two", i_cert, "think", "point"),
    S(L[7], "two", i_sell, "point", "surprised"),
    S(L[8], "two", i_life, "crossed", "shrug"),
    S(L[9], "two", i_bank, "point_b", "think"),
    S(K["notinc"] - .05, "closeA", i_notinc, "laugh"),
    S(L[10], "two", i_repay, "crossed", "think"),
    S(L[11], "two", i_roll, "point", "stand"),
    S(L[12], "closeB", i_q, b="surprised"),
    S(L[13], "two", i_die, "think_b", "think"),
    S(K["gone"] - .05, "closeA", i_gone, "surprised"),
    S(L[14], "two", i_q, "crossed_b", "think"),
    S(L[15], "two", i_name, "point", "surprised"),
    S(L[16], "closeB", i_others, b="surprised"),
    S(L[17], "two", i_buff, "point_b", "think"),
    S(K["pct"] - .05, "closeB", i_pct, b="surprised"),
    S(L[18], "two", i_me, "crossed", "point"),
    S(L[19], "two", i_cta, "laugh", "laugh"),
    S(L[19] + 3.0, "two", i_cta, "wave", "laugh"),
]
SCENES = sorted(SCENES, key=lambda s: s["t"]); SCENES[0]["t"] = 0.

if __name__ == "__main__":
    render_duo(AH, SCENES, f"{SERIES}  ·  №{CHANNEL_NO}", OUT,
               audio=dict(music_gain=.07, whooshes=L[1::2], hits=[K["zero"], K["pct"]], pings=[K["b38"], K["zero2"], K["b24"]]))
