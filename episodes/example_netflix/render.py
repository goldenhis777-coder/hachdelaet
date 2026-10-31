"""Истории денег — Blockbuster отказался купить Netflix за $50 млн (2000). Lux v2 engine."""
import math, os, random, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "pipeline"))
from lux import *  # noqa
from luxprops import *  # noqa
from noir import _C
from luxprops import _ss, _text

CHANNEL_NO = int(os.environ.get("CHANNEL_NO", 2))  # номер по порядку выхода на канале (папка в репо — story09)
OUT = sys.argv[1] if len(sys.argv) > 1 else "story09.mp4"
T = Timing(os.path.join(HERE, "audio", "result_final.json")); a = T.at

S = [(0.0, "hook"), (a("Двухтысячный год"), "hq"), (a("Напротив"), "nf"), (a("Глава Блокбастера"), "laugh"),
     (a("Но есть проблема"), "fees"), (a("Блокбастер спохватывается"), "online"), (a("Но в две тысячи седьмом"), "exit"),
     (a("В две тысячи десятом"), "bankrupt"), (a("Сегодня от девяти"), "lastone"), (a("А у Нетфликса больше"), "subs"),
     (a("Урок"), "lesson"), (a("А ты бы"), "cta")]
SC = {n: s for s, n in S}
K = dict(k50=a("пятьдесят миллионов долларов"), laugh0=a("чуть не рассмеялись"), today=a("Сегодня Нетфликс"), x5000=a("в пять с лишним"),
         thousands=a("Тысячи видеопрокатов"), rev=a("пять миллиардов"),
         mail=a("рассылает диски"), loss=a("потеряет пятьдесят"), ask=a("Они просят"),
         antioco=a("Джон Антиоко"), no=a("нет", after=a("Ответ")),
         fees_live=a("живёт на штрафах"), fee800=a("почти восемьсот"), nofee=a("А у Нетфликса штрафов"),
         online=a("запускает свой"), quit=a("Антиоко уходит"), fold=a("онлайн сворачивают"),
         bk=a("банкротится"), debt=a("с долгом"),
         n9000=a("девяти тысяч"), one=a("остался один"), bend=a("Бенд"),
         s325=a("больше трёхсот"), die=a("компании умирают"), protect=a("защищая"), earn=a("зарабатывают"))
STAMPS = [(0, "ДАЛЛАС, ТЕХАС  ·  2000"), (SC["online"], "BLOCKBUSTER  ·  2004"), (SC["exit"], "BLOCKBUSTER  ·  2007"),
          (SC["bankrupt"], "BLOCKBUSTER  ·  2010"), (SC["lastone"], "БЕНД, ОРЕГОН  ·  СЕГОДНЯ"), (SC["subs"], "NETFLIX  ·  СЕГОДНЯ"),
          (SC["lesson"], "ИСТОРИЯ  ·  2000–2010")]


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


# ---------------------------------------------------------------- scenes
def sc_hook(img, lt, t, a_):
    tag = price_tag("$50 000 000")
    sw = 4 * math.sin(t * 1.6) * math.exp(-t * .15)
    put(img, shadowed(tag), W / 2, 540, a_, 0, (.92 + .04 * eio(lt / .8)) * popk(t, "k50", .3) ** .4, sw)
    slam_stamp(img, "ОТКАЗ", STAMP_RED, W / 2 + 215, 690, t - K["laugh0"], a_, -12, .9)
    if t > K["today"]:
        rise(img, CAP("СЕГОДНЯ NETFLIX СТОИТ", 36, (232, 210, 170)), W / 2, 830, t - K["today"], 0, a=a_)
    if t > K["x5000"]:
        put(img, BIG("× 5 000+", 150), W / 2, 945, since(t, "x5000", .25) * a_, 0, popk(t, "x5000"))
        rise(img, SMALL("≈ $277 МЛРД  ·  ОКТЯБРЬ 2026", (220, 200, 160)), W / 2, 1065, t - K["x5000"], .3, a=a_)


GRID = [(c, r) for r in range(7) for c in range(12)]
random.Random(5).shuffle(GRID)


def store_grid(img, t0, t, a_, y0=420, col=(236, 196, 116)):
    ic = store_icon(col)
    for k, (c, r) in enumerate(GRID):
        tk = t0 + k * .012
        if t < tk: continue
        q = eio((t - tk) / .25)
        put(img, ic, 150 + c * 71, y0 + r * 62, q * a_, 0, .55 + .45 * q)


def sc_hq(img, lt, t, a_):
    rise(img, CAP("ШТАБ-КВАРТИРА BLOCKBUSTER", 32, (232, 210, 170)), W / 2, 360, lt, 0, a=a_)
    store_grid(img, K["thousands"] - .2, t, a_)
    if t > K["rev"]:
        put(img, BIG("$5 МЛРД", 150), W / 2, 960, since(t, "rev", .25) * a_, 0, popk(t, "rev"))
        rise(img, CAP("ВЫРУЧКИ В ГОД", 34, (232, 210, 170)), W / 2, 1075, t - K["rev"], .25, a=a_)


def sc_nf(img, lt, t, a_):
    rise(img, CAP("РИД ХАСТИНГС  ·  МАРК РЭНДОЛЬФ", 30, (232, 210, 170)), W / 2, 335, lt, 0, a=a_)
    rise(img, SMALL("NETFLIX  ·  ДИСКИ ПО ПОЧТЕ", (200, 184, 150)), W / 2, 380, lt, .3, a=a_)
    env = envelope()
    move = since(t, "loss", .5)
    ey = 725 - 75 * move; es = .82 - .22 * move
    # disc slides out of the envelope
    if t > K["mail"]:
        p = eio((t - K["mail"]) / .7)
        put(img, dvd(), W / 2 + 40, ey - 40 - 70 * p * es / .82, a_ * min(1, (t - K["mail"]) / .2), 0, .9 * es / .82, t * 40)
    put(img, shadowed(env, 20, 14, .7), W / 2, ey, ease(lt / .5) * a_, 30 * (1 - eio(lt / .6)), es)
    if t > K["loss"]:
        x = W / 2 - 255 * since(t, "ask", .45)
        put(img, RBIG("−$50 млн", 92), x, 860, since(t, "loss", .25) * a_, 0, popk(t, "loss"))
        put(img, SMALL("УБЫТОК ЗА ГОД", (236, 160, 140)), x, 950, since(t, "loss", .4) * a_)
    if t > K["ask"]:
        q = since(t, "ask", .4) * a_
        put(img, spr("=", fs("Bold", 96), (236, 220, 190)), W / 2, 855, q)
        put(img, BIG("$50 млн", 92), W / 2 + 260, 860, q, 0, popk(t, "ask"))
        put(img, SMALL("ЦЕНА КОМПАНИИ", (232, 210, 160)), W / 2 + 260, 950, q)


def sc_laugh(img, lt, t, a_):
    rise(img, spr("«Джон Антиоко изо всех сил", fs("Italic", 62), (240, 226, 200)), W / 2, 520, lt, .1, a=a_)
    rise(img, spr("старался не рассмеяться»", fs("Italic", 62), (240, 226, 200)), W / 2, 600, lt, .3, a=a_)
    rise(img, SMALL("— МАРК РЭНДОЛЬФ, СООСНОВАТЕЛЬ NETFLIX", (200, 184, 150)), W / 2, 680, lt, .6, a=a_)
    if t > K["no"] - .05:
        lk = t - K["no"] + .05
        put(img, RBIG("НЕТ.", 230), W / 2, 900, min(1, lk / .08) * a_, 0, 1.5 - .5 * eio(lk / .25))


def sc_fees(img, lt, t, a_):
    rise(img, spr("НО ЕСТЬ ПРОБЛЕМА", inter("Black", 54), (246, 120, 96), tr=6), W / 2, 370, lt, 0, .5, a=a_)
    q = ease(lt / .5) * a_
    put(img, shadowed(vhs("BLOCKBUSTER VIDEO"), 20, 14, .7), 330, 560 + 4 * math.sin(t * 1.3), q, 30 * (1 - eio(lt / .6)), .78, -8)
    rc = receipt([("Аренда", "3 дня"), ("Возврат", "+2 дня")], "ШТРАФ")
    if t > K["fees_live"]:
        k = t - K["fees_live"]
        put(img, shadowed(rc, 18, 12, .7), 760, 640 + 4 * math.sin(t * 1.1 + 1), min(1, k / .3) * a_, 40 * (1 - eio(k / .5)), .78, 6)
    if t > K["fee800"]:
        put(img, BIG("$800 МЛН", 140), W / 2, 960, since(t, "fee800", .25) * a_, 0, popk(t, "fee800"))
        put(img, CAP("ШТРАФОВ В ГОД  ·  16% ВЫРУЧКИ", 30, (232, 210, 170)), W / 2, 1060, since(t, "fee800", .4) * a_ * (1 - since(t, "nofee", .25)))
    if t > K["nofee"]:
        pill(img, "У NETFLIX — БЕЗ ШТРАФОВ", W / 2, 1065, since(t, "nofee", .3) * a_, popk(t, "nofee", .3), z=36)


def sc_online(img, lt, t, a_):
    rise(img, CAP("2004  ·  СВОЙ ОНЛАЙН-ПРОКАТ", 32, (232, 210, 170)), W / 2, 380, lt, 0, a=a_)
    b = browser("blockbuster.com", 2, 3, 2)
    q = ease(lt / .4) * a_
    put(img, shadowed(b, 22, 16, .7), W / 2, 760, q, 40 * (1 - eio(lt / .6)), .9 * (1.04 - .04 * eio(lt / .5)))


def sc_exit(img, lt, t, a_):
    news(img, lt, a_, "Глава уходит", "конфликт с советом директоров", "2007  ·  BLOCKBUSTER", kicker="СРОЧНО", stamp_txt="ДАЛЛАС")
    slam_stamp(img, "ОНЛАЙН СВЁРНУТ", STAMP_RED, W / 2, 1020, t - K["fold"], a_, -6, .95)


def sc_bankrupt(img, lt, t, a_):
    rise(img, CAP("BLOCKBUSTER  ·  ЧИСЛО МАГАЗИНОВ", 30, (232, 210, 170)), W / 2, 370, lt, 0, a=a_)
    # schematic curve: rise to the 2004 peak (9 100), then collapse
    x0, x1, yb, yt = 170, 910, 860, 470
    xs = np.linspace(0, 1, 60)
    ys = np.where(xs < .4, .78 + .22 * np.sin(xs / .4 * math.pi / 2), 1 - 1.05 * np.clip((xs - .4) / .6, 0, 1) ** 1.6)
    p = eio(lt / 1.4)
    n = max(2, int(len(xs) * p))
    pts = [(x0 + (x1 - x0) * xs[i], yb - (yb - yt) * max(0, ys[i])) for i in range(n)]
    o = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    d.line([(x0, yb), (x1, yb)], fill=LINE + (int(160 * a_),), width=2)
    img.alpha_composite(o)
    chart_line(img, pts[:25] if n > 25 else pts, (240, 200, 120), a_)
    if n > 24: chart_line(img, pts[24:], (236, 80, 60), a_)
    if p > .45:
        q = ease((p - .45) / .2) * a_
        put(img, SMALL("ПИК · 9 100 · 2004", (232, 210, 160)), x0 + (x1 - x0) * .4, yt - 40, q)
    put(img, SMALL("2000", (180, 164, 140)), x0, yb + 30, a_); put(img, SMALL("2010", (180, 164, 140)), x1, yb + 30, a_)
    slam_stamp(img, "БАНКРОТ", STAMP_RED, W / 2 + 120, 700, t - K["bk"], a_, -12, 1.3)
    if t > K["debt"]:
        put(img, RBIG("долг ≈ $1 млрд", 96), W / 2, 1010, since(t, "debt", .25) * a_, 0, popk(t, "debt"))


DOTS = None


def dot_field():
    global DOTS
    if DOTS: return DOTS
    rng = np.random.default_rng(9)
    w, h = 860, 600; n = 9000
    xs = rng.uniform(8, w - 8, n); ys = rng.uniform(8, h - 8, n)
    rank = rng.permutation(n) / n
    lit = Image.new("L", (w, h)); rk = np.zeros((h, w), np.float32); dl = ImageDraw.Draw(lit)
    for x, y, r_ in zip(xs, ys, rank):
        dl.ellipse([x - 2.2, y - 2.2, x + 2.2, y + 2.2], fill=255)
        rk[int(y) - 3:int(y) + 3, int(x) - 3:int(x) + 3] = np.maximum(rk[int(y) - 3:int(y) + 3, int(x) - 3:int(x) + 3], r_)
    DOTS = (np.asarray(lit).astype(np.float32), rk, (w, h))
    return DOTS


def sc_lastone(img, lt, t, a_):
    lit, rk, (w, h) = dot_field()
    p = since(t, "one", .9) if t > K["one"] else 0
    p = .25 * since(t, "n9000", 1.2) + .75 * p
    alpha = lit * (rk >= p * .9999) * a_ * ease(lt / .4)
    lay = Image.new("RGBA", (w, h), (240, 196, 110, 0)); lay.putalpha(Image.fromarray(np.clip(alpha, 0, 255).astype(np.uint8)))
    put(img, lay, W / 2, 700)
    # the last store
    bx, by = W / 2 - 300, 560
    if t > K["one"] - .2:
        q = ease((t - K["one"] + .2) / .4) * a_
        g = ("lastglow",)
        if g not in _C:
            gg = Image.new("RGBA", (260, 260), (0, 0, 0, 0)); ImageDraw.Draw(gg).ellipse([80, 80, 180, 180], fill=(255, 200, 110, 200))
            _C[g] = gg.filter(ImageFilter.GaussianBlur(30))
        put(img, _C[g], bx, by, q * (.8 + .2 * math.sin(t * 5)), 0, 1.5)
        put(img, store_icon((255, 220, 140)), bx, by, q, 0, 2.2)
    rise(img, CAP("9 000 МАГАЗИНОВ", 34, (232, 210, 170)), W / 2, 360, lt, 0, a=a_ * (1 - since(t, "one", .4)))
    if t > K["one"]:
        put(img, BIG("ОСТАЛСЯ 1", 120), W / 2, 1060, since(t, "one", .25) * a_, 0, popk(t, "one"))
    if t > K["bend"]:
        rise(img, SMALL("БЕНД, ОРЕГОН", (240, 220, 180)), bx, by + 80, t - K["bend"], 0, a=a_)


def sc_subs(img, lt, t, a_):
    rise(img, CAP("ПОДПИСЧИКОВ NETFLIX", 34, (232, 210, 170)), W / 2, 380, lt, 0, a=a_)
    x0, x1, yb, yt = 190, 890, 1000, 640
    xs = np.linspace(0, 1, 50); ys = (np.exp(xs * 3.1) - 1) / (math.e ** 3.1 - 1) * .95 + .05
    p = eio(lt / 1.6); n = max(2, int(len(xs) * p))
    chart_line(img, [(x0 + (x1 - x0) * xs[i], yb - (yb - yt) * ys[i]) for i in range(n)], (250, 210, 120), a_)
    put(img, SMALL("15 МЛН · 2010", (200, 184, 150)), x0 + 40, yb - 70, ease(lt / .5) * a_)
    if t > K["s325"]:
        k = eio((t - K["s325"]) / 1.2)
        put(img, BIG(f"{int(325 * k)} млн+", 140), W / 2, 520, since(t, "s325", .2) * a_, 0, popk(t, "s325"))
        put(img, SMALL("КОНЕЦ 2025", (200, 184, 150)), x1 - 30, yt - 40, since(t, "s325", .6) * a_)


def shield(cracked=0.):
    key = ("shield", round(cracked, 2))
    if key in _C: return _C[key]
    w, h = 300, 360

    def fn(im, d, s):
        pts = [(150, 6), (290, 56), (276, 210), (150, 352), (24, 210), (10, 56)]
        g = grad((w * s, h * s), (255, 228, 150), (190, 128, 40)); m = Image.new("L", g.size)
        ImageDraw.Draw(m).polygon([(x * s, y * s) for x, y in pts], fill=255); g.putalpha(m); im.alpha_composite(g)
        d.polygon([(x * s, y * s) for x, y in pts], outline=(120, 80, 26, 255))
        _text(d, (150 * s, 180 * s), "$", fs("Bold", 190 * s), (110, 70, 20), "mm")
        if cracked > 0:
            crack = [(150, 6), (132, 90), (168, 150), (128, 230), (156, 290), (150, 352)]
            n = max(2, int(len(crack) * cracked))
            d.line([(x * s, y * s) for x, y in crack[:n]], fill=(20, 12, 6, 255), width=7 * s, joint="curve")
            if cracked > .6: d.line([(168 * s, 150 * s), (240 * s, 120 * s)], fill=(20, 12, 6, 255), width=5 * s)
            if cracked > .8: d.line([(128 * s, 230 * s), (60 * s, 250 * s)], fill=(20, 12, 6, 255), width=5 * s)
    out = _ss(key, w, h, fn)
    return out


def sc_lesson(img, lt, t, a_):
    rise(img, CAP("УРОК", 40, (232, 210, 170)), W / 2, 380, lt, 0, a=a_)
    if t > K["die"]:
        rise(img, ITAL("Компании умирают", 68), W / 2, 500, t - K["die"], 0, a=a_)
        rise(img, ITAL("не от конкурентов", 68), W / 2, 580, t - K["die"], .3, a=a_)
    if t > K["protect"] - .2:
        lk = t - K["protect"] + .2
        cr = round(min(1, max(0, (t - K["earn"]) / .6)) * 10) / 10
        put(img, shadowed(shield(cr), 20, 14, .6), W / 2, 850, ease(lk / .3) * a_, 0, (1.15 - .15 * eio(lk / .35)) * .85,
            (2 * math.sin(t * 40) if 0 < t - K["earn"] < .3 else 0))


def sc_cta(img, lt, t, a_):
    rise(img, ITAL("А ты бы купил", 80), W / 2, 470, lt, 0, a=a_)
    rise(img, ITAL("Netflix за $50 млн?", 80), W / 2, 570, lt, .2, a=a_)
    q = ease((lt - .8) / .6) * a_
    o = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    d.rounded_rectangle([150, 700, 520, 820], 60, outline=LINE + (int(255 * q),), width=3)
    d.rounded_rectangle([560, 700, 930, 820], 60, outline=(226, 100, 80, int(255 * q)), width=3)
    img.alpha_composite(o)
    put(img, spr("КУПИЛ", inter("Bold", 40), (236, 210, 160), tr=6), 335, 760, q)
    put(img, spr("ОТКАЗАЛ", inter("Bold", 40), (236, 150, 130), tr=6), 745, 760, q)
    rise(img, CAP("ПИШИ В КОММЕНТАРИЯХ"), W / 2, 900, lt, 1.2, a=a_)
    rule(img, W / 2, 970, 120, ease((lt - 1.6) / .8) * a_)
    rise(img, spr("Завтра — новая история", fs("BoldItalic", 64), gradient=GOLD_G), W / 2, 1050, lt, 2.6, a=a_)


SCN = {n: globals()["sc_" + n] for _, n in S}


def red_fn(t):
    r = 0.
    for a0, a1, v in [(K["no"], SC["fees"], .5), (SC["exit"], SC["lastone"], .55)]:
        if a0 - .4 < t < a1 + .1: r = max(r, v * ease((t - a0 + .4) / .4) * (1 - ease((t - a1 + .2) / .3)))
    return r


EMPH = [("пятьдесят миллионов долларов", "gold"), ("чуть не рассмеялись", "red"), ("пять с лишним тысяч раз дороже", "gold"),
        ("пять миллиардов", "gold"), ("потеряет пятьдесят миллионов", "red"), ("еле сдерживает смех", "red"), ("Ответ нет", "red"),
        ("почти восемьсот миллионов", "gold"), ("штрафов нет", "gold"), ("банкротится", "red"), ("почти в миллиард", "red"),
        ("остался один", "red"), ("трёхсот двадцати пяти миллионов", "gold"), ("не от конкурентов", "gold"),
        ("купил Нетфликс", "gold")]

if __name__ == "__main__":
    starts = [s for s, _ in S][1:]
    render2(HERE, S, SCN, STAMPS, f"ИСТОРИИ ДЕНЕГ  ·  №{CHANNEL_NO}", OUT, emph=EMPH, red_fn=red_fn,
            footer=("НЕ ИНВЕСТИЦИОННЫЙ СОВЕТ", "РЕАЛЬНАЯ ИСТОРИЯ  ·  2000–2010"),
            audio=dict(booms=[K["k50"], K["laugh0"], K["no"], K["bk"], K["one"]],
                       risers=[(K["x5000"] - 1.0, K["x5000"]), (SC["fees"] - 1.0, SC["fees"])],
                       pings=[K["x5000"], K["rev"], K["fee800"], K["s325"]],
                       ticks=[K["thousands"] - .2 + k * .06 for k in range(14)],
                       whooshes=starts, hits=[K["ask"], K["fold"], K["earn"]]))
