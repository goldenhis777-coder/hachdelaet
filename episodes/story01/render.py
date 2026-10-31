"""Деньги по фактам №1 — «Купи, займи, умри». Flat-формат (как у референса): бежевый фон, ведущий в позах,
иконка сверху, субтитр по одному слову. Позы — assets/poses/*.png."""
import math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "pipeline"))
from noir import Timing, W, H, put, ease, eio, spr, inter, grad
from episode import stamp, chart_line, STAMP_RED
from luxprops import *  # noqa
from flat import render_flat, icon_pop, label, soft_shadow, INK
from PIL import Image, ImageDraw

CHANNEL_NO = int(os.environ.get("CHANNEL_NO", 1))
SERIES = os.environ.get("SERIES", "ДЕНЬГИ ПО ФАКТАМ")
OUT = sys.argv[1] if len(sys.argv) > 1 else "story01.mp4"
AH = os.environ.get("AUDIO_HOME", HERE)
T = Timing(os.path.join(AH, "audio", "result_final.json")); a = T.at

GREEN, RED_ = (34, 140, 70), (210, 46, 34)
USD = dict(col=(196, 214, 176), ink=(30, 70, 44), band="$10 000", unit="ДОЛЛАРОВ", year="USA", mono="$")
CERT = dict(company=("АКЦИИ", "АМАЗОН"), shares="100", year="2007", col=(232, 228, 204), ink=(40, 70, 60))
IY = 430      # центр зоны иконки


def lab(img, text, y, lt, t0=0., z=110, col=INK, x=W / 2, rot=0.):
    icon_pop(img, label(text, z, col), x, y, lt, t0, 1., rot)


def chart(img, lt, x0=250, x1=830, yt=280, yb=600, col=GREEN, up=True):
    xs = np.linspace(0, 1, 40); ys = (.08 + .8 * xs ** 1.6 + .04 * np.sin(xs * 19)) if up else (.9 - .8 * xs ** 1.4)
    n = max(2, int(40 * eio(lt / 1.0)))
    o = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    d.line([(x0, yb), (x1, yb)], fill=(60, 50, 40, 120), width=4); d.line([(x0, yb), (x0, yt)], fill=(60, 50, 40, 120), width=4)
    pts = [(x0 + (x1 - x0) * xs[i], yb - (yb - yt) * ys[i]) for i in range(n)]
    d.line(pts, fill=col + (255,), width=12, joint="curve")
    img.alpha_composite(o)


def arrow(img, x0, y0, x1, y1, q, col=INK):
    if q <= 0: return
    o = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    xe, ye = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q
    d.line([(x0, y0), (xe, ye)], fill=col + (255,), width=10)
    ang = math.atan2(ye - y0, xe - x0)
    d.polygon([(xe + 30 * math.cos(ang), ye + 30 * math.sin(ang)), (xe + 26 * math.cos(ang + 2.4), ye + 26 * math.sin(ang + 2.4)),
               (xe + 26 * math.cos(ang - 2.4), ye + 26 * math.sin(ang - 2.4))], fill=col + (255,))
    img.alpha_composite(o)


def slam(img, txt, col, cx, cy, lt, t0, rot=-10, sc=1.):
    k = lt - t0
    if k <= 0: return
    st = stamp(txt, col).rotate(rot, Image.BICUBIC, expand=True)
    put(img, st, cx, cy, min(1, k / .1), 0, (1.8 - .8 * eio(k / .22)) * sc)


# --------------------------------------------------------------- иконки сцен (img, lt, t)
def i_b38(img, lt, t): chart(img, lt); lab(img, "+$3,8 млрд", 700, lt, .3, 96, GREEN)
def i_zero(img, lt, t): lab(img, "$0", IY, lt, 0, 300, RED_); lab(img, "налог на доход", 640, lt, .15, 60)
def i_fraud(img, lt, t): icon_pop(img, gavel(), W / 2, IY, lt, 0, 1.3)
def i_legal(img, lt, t): icon_pop(img, gavel(), W / 2, IY, lt, 0, 1.3); slam(img, "ЗАКОННО", GREEN, W / 2 + 60, IY + 150, lt, .5, -8, 1.3)
def i_salary(img, lt, t):
    icon_pop(img, cheque("ДЖ. БЕЗОС", "$81 840.00", "EIGHTY ONE THOUSAND EIGHT HUNDRED FORTY"), W / 2, IY - 20, lt, 0, .85, -3)
    lab(img, "$81 840 в год", 680, lt, .4, 80)
def i_eng(img, lt, t): icon_pop(img, name_plate("ИНЖЕНЕР", "ОБЫЧНАЯ ЗАРПЛАТА"), W / 2, IY, lt, 0, 1.1)
def i_stocks(img, lt, t): icon_pop(img, stock_cert(**CERT), W / 2, IY, lt, 0, .95, 3)
def i_unsold(img, lt, t):
    icon_pop(img, stock_cert(**CERT), W / 2 - 60, IY, lt, 0, .8, -3); icon_pop(img, padlock(), W / 2 + 250, IY + 110, lt, .3, .7, 8)
    if t > K["noinc"]: lab(img, "доход $0", 700, t - K["noinc"], 0, 84)
def i_notax(img, lt, t): lab(img, "$0", IY, lt, 0, 300, GREEN); lab(img, "налога", 640, lt, .15, 60)
def i_problem(img, lt, t): lab(img, "?", IY, lt, 0, 360, RED_)
def i_life(img, lt, t):
    if t > K["house"]: icon_pop(img, icon_house(300, (230, 170, 80)), 230, IY - 40, t - K["house"], 0, 1.)
    if t > K["yacht"]: icon_pop(img, anchor(), W / 2 + 10, IY + 60, t - K["yacht"], 0, .95, -8)
    if t > K["jet"]: icon_pop(img, private_jet(), 790, IY - 90, t - K["jet"], 0, .62, -6)
def i_sell(img, lt, t):
    icon_pop(img, stock_cert(**CERT), W / 2, IY, lt, 0, .8, -3)
    if t > K["tax1"]: slam(img, "НАЛОГ", STAMP_RED, W / 2 + 40, IY + 20, t - K["tax1"], 0, -12, 1.5)
def i_bank(img, lt, t): icon_pop(img, bank_facade("БАНК", "КРЕДИТЫ"), W / 2, IY, lt, 0, 1.0)
def i_loan(img, lt, t):
    icon_pop(img, stock_cert(**CERT), 230, IY, lt, 0, .55, -6)
    arrow(img, 430, IY, 590, IY, ease((lt - .4) / .4))
    icon_pop(img, money_bundle(**USD), 800, IY, lt, .7, .95, 6)
    lab(img, "кредит под залог", 680, lt, 1.0, 64)
def i_notinc(img, lt, t):
    icon_pop(img, money_bundle(**USD), W / 2, IY - 30, lt, 0, 1.2, 4)
    slam(img, "НЕ ДОХОД", STAMP_RED, W / 2, IY + 20, lt, .4, -10, 1.3)
    if t > K["zero2"]: lab(img, "налог $0", 700, t - K["zero2"], 0, 90, GREEN)
def i_grow(img, lt, t): chart(img, lt); lab(img, "акции растут", 700, lt, .3, 70)
def i_roll(img, lt, t):
    icon_pop(img, cheque("НОВЫЙ КРЕДИТ", "$100 000 000", "ONE HUNDRED MILLION"), W / 2, IY - 70, lt, 0, .6, -3)
    if t > K["old"]:
        k = t - K["old"]; arrow(img, W / 2, IY + 60, W / 2, IY + 170, ease(k / .3))
        icon_pop(img, cheque("СТАРЫЙ КРЕДИТ", "$100 000 000", "ONE HUNDRED MILLION"), W / 2, IY + 280, k, .2, .5, 2)
        slam(img, "ПОГАШЕН", GREEN, W / 2 + 120, IY + 290, k, .5, -8, .9)
def i_step3(img, lt, t): lab(img, "шаг 3", IY, lt, 0, 150)
def i_die(img, lt, t):
    icon_pop(img, candle_body(), W / 2, IY + 60, lt, 0, 1.05)
    put(img, flame(), W / 2, IY + 60 - 158 - 40 + 4 * math.sin(t * 9), min(1, lt / .3), 0, 1.05)
def i_heirs(img, lt, t):
    icon_pop(img, envelope("НАСЛЕДСТВО", (40, 120, 70)), W / 2 - 160, IY, lt, 0, .9, -4)
    icon_pop(img, stock_cert(**CERT), W / 2 + 210, IY + 60, lt, .4, .6, 6)
def i_gone(img, lt, t):
    g = 1 - ease((lt - .6) / .6)
    if g > .01:
        x0 = 220; o = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(o)
        d.rounded_rectangle([x0, IY - 40, x0 + 640 * min(1, lt / .4), IY + 40], 40, fill=GREEN + (int(255 * g),))
        img.alpha_composite(o); put(img, label("рост за десятилетия", 54), W / 2, IY - 110, g)
    lab(img, "налог на рост: $0", IY + 150, lt, .9, 80, RED_)
def i_name(img, lt, t):
    for i, (k, w, c) in enumerate([("buy", "купи", INK), ("borrow", "займи", GREEN), ("die", "умри", RED_)]):
        if t > K[k]: lab(img, w, 280 + i * 170, t - K[k], 0, 140, c, W / 2 + (i - 1) * 60, (-1) ** i * 3)
def i_buff(img, lt, t):
    if t > K["b24"]: chart(img, t - K["b24"]); lab(img, "+$24,3 млрд", 700, t - K["b24"], .3, 96, GREEN)
def i_pct(img, lt, t): lab(img, "0,1%", IY, lt, 0, 260, RED_); lab(img, "налогов от роста", 640, lt, .15, 60)
def i_lesson(img, lt, t):
    icon_pop(img, money_bundle(**USD), W / 2, IY - 40, lt, 0, 1.2, -4)
    if t > K["borrow2"]: lab(img, "занимают", 680, t - K["borrow2"], 0, 100, GREEN)
def i_cta(img, lt, t):
    icon_pop(img, icon_house(320, (230, 170, 80)), W / 2 - 190, IY, lt, 0, 1.)
    icon_pop(img, anchor(), W / 2 + 210, IY + 30, lt, .25, .95, 8)
    lab(img, "?", IY, lt, .5, 200, RED_, W / 2 + 10)


K = dict(b38=a("три целых"), zero=a("ноль"), fraud=a("Думаешь"), legal=a("Нет"), salary=a("Смотри"), eng=a("Как у обычного"),
         stocks=a("Всё его"), unsold=a("А пока акции"), noinc=a("дохода нет"), notax=a("Значит"),
         problem=a("Но есть проблема"), live=a("Жить на что-то"), house=a("дома"), yacht=a("яхты"), jet=a("самолёты"),
         sell=a("Продашь"), tax1=a("сразу налог"), bank=a("Поэтому богатые"), loan=a("и берут кредит"), notinc=a("А кредит"),
         zero2=a("Налог ноль", after=a("не доход")), grow=a("Акции растут"), newl=a("Берёшь"), old=a("гасишь им старый"),
         step3=a("А потом третий"), dies=a("Человек умирает"), heirs=a("Наследники"), gone=a("и весь рост"),
         name=a("В Америке"), buy=a("купи"), borrow=a("займи"), die=a("умри"),
         buff=a("Уоррен"), b24=a("двадцать четыре"), pct=a("А налогов"), lesson=a("Урок простой"), borrow2=a("они занимают"), cta=a("А ты бы"))

SCENES = [
    dict(t=0.0, pose="point_up", shot="full", icon=i_b38),
    dict(t=K["zero"] - .9, pose="shock", shot="close", icon=i_zero),
    dict(t=K["fraud"], pose="think", shot="full", icon=i_fraud),
    dict(t=K["legal"], pose="point_up2", shot="full", icon=i_legal),
    dict(t=K["salary"], pose="explain", shot="full", icon=i_salary),
    dict(t=K["eng"], pose="shrug", shot="full", icon=i_eng),
    dict(t=K["stocks"], pose="point_side", shot="full", icon=i_stocks, flip=True),
    dict(t=K["unsold"], pose="crossed", shot="full", icon=i_unsold),
    dict(t=K["notax"], pose="thumbs", shot="close", icon=i_notax),
    dict(t=K["problem"], pose="head_scratch", shot="close", icon=i_problem),
    dict(t=K["live"], pose="shrug_smile", shot="full", icon=i_life),
    dict(t=K["sell"], pose="angry", shot="full", icon=i_sell),
    dict(t=K["bank"], pose="briefcase", shot="full", icon=i_bank),
    dict(t=K["loan"], pose="point_up", shot="full", icon=i_loan, flip=True),
    dict(t=K["notinc"], pose="laugh", shot="close", icon=i_notinc),
    dict(t=K["grow"], pose="cheer", shot="full", icon=i_grow),
    dict(t=K["newl"], pose="explain", shot="full", icon=i_roll),
    dict(t=K["step3"], pose="point_up2", shot="full", icon=i_step3),
    dict(t=K["dies"], pose="sad", shot="full", icon=i_die),
    dict(t=K["heirs"], pose="think2", shot="full", icon=i_heirs),
    dict(t=K["gone"], pose="surprised", shot="close", icon=i_gone),
    dict(t=K["name"], pose="point_up", shot="full", icon=i_name),
    dict(t=K["buff"], pose="phone", shot="full", icon=i_buff),
    dict(t=K["pct"], pose="hands_up", shot="close", icon=i_pct),
    dict(t=K["lesson"], pose="crossed", shot="full", icon=i_lesson),
    dict(t=K["cta"], pose="wave", shot="full", icon=i_cta),
]
for s in SCENES: s["t"] = max(0., s["t"] - .05)
SCENES[0]["t"] = 0.

if __name__ == "__main__":
    render_flat(AH, SCENES, f"{SERIES}  ·  №{CHANNEL_NO}", OUT,
                audio=dict(music_gain=.07, whooshes=[s["t"] for s in SCENES[1:]][::2], hits=[K["zero"], K["pct"]],
                           pings=[K["b38"], K["zero2"], K["b24"]]))
