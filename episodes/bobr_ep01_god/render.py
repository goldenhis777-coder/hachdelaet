"""Бобр с Уолл-стрит — ep01 «Как накопить на ГОД жизни с маленькой зарплатой (я бы сделал так)», ~13 мин.
Правила: бобр в кадре во вступлении и где нужен (названия приёмов, выводы, финал); мел и зарубки — лапой бобра;
сцены людей — без бобра; склейки внутри главы по репликам, «вжух» между главами; после хука пауза 1,4 с.
    python3 episodes/bobr_ep01_god/render.py sheet out.jpg [шаг_с] | still 3,12 out.jpg | render out.mp4 | remux old.mp4 new.mp4"""
import os, sys, math, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

EP = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(EP, "..", "..")
sys.path.insert(0, os.path.join(ROOT, "bobr"))
import film as F
from film import W, H, paste, pop, bump, plank, sticker, log_sprite, Write, PawTrack, notif

V = F.Voice(EP)
CH = json.load(open(os.path.join(EP, "chapters.json")))["chapters"]
BOUND = [(V.end(CH[k][1]) + V.w(CH[k + 1][0])) / 2 for k in range(len(CH) - 1)]
WHIP = .34; DUR = V.dur + 1.0
TB = F.mod("tg_byte")


def w(line, word=None, k=0): return V.w(line, word, k)
def L(line): return w(line) - .12                      # склейка чуть раньше реплики


_bg = {}
def BG(name):
    if name not in _bg:
        g = F.mod("bg_draw")
        mk = {"hut": g.hut, "dam": g.dam, "board_close": g.board_close, "log_close": g.log_close, "room": g.room, "bank": g.bank,
              "forest_board": TB.board_bg, "byte_close": TB.close_bg}
        if name == "room_dim": im = g.room().filter(ImageFilter.GaussianBlur(8)); im = Image.blend(im, Image.new("RGB", im.size, (20, 24, 34)), .35)
        else: im = mk[name]()
        _bg[name] = im.convert("RGBA")
    return _bg[name]


_spr = {}
def SPR(name, fn):
    if name not in _spr: _spr[name] = fn()
    return _spr[name]


BEAVER = F.Beaver(400, .74)
KOSTYA = F.Person("kostya", 560, 1.1); KOSTYA_R = F.Person("kostya", 520, 1.0, seed=8)
SLAVA = F.Person("slava", 760, 1.1, seed=9); GENA = F.Person("gennady", 600, 1.1, seed=10); VIKA = F.Person("vika", 700, 1.1, seed=11)
LOG_C = (1690, 62); CARVE_T = [None]
GEST = []


def beaver(img, t): BEAVER.draw(img, t, V.talk(t), max([bump(t, g, .35, .8, .45) for g in GEST] + [0.]))


def corner_log(img, t):
    if CARVE_T[0] and t >= CARVE_T[0]: paste(img, log_sprite("384 000 ₽", 3), *LOG_C, .8)


# ---------------- типы планов ----------------

def P(line, word, text, x, y, size=110, dur=None, anchor="lm", k=0):
    return Write(w(line, word, k) + .05, text, x, y, size, dur, anchor)


class Board:
    """крупно доска: лапа бобра пишет строки page; plank — заголовок-доска сверху"""
    def __init__(s, page, plank_text=None, strike=None):
        s.page = page; s.pt = plank_text; s.strike = strike; s.paw = PawTrack([(x.t0, x.t1, x.tip) for x in page])
    def __call__(s, t):
        img = BG("board_close").copy()
        if s.pt: paste(img, plank(s.pt, 58), 960, 150)
        for x in s.page: x.draw(img, t)
        if s.strike and t >= s.strike[0]:
            u = F.ease((t - s.strike[0]) / .35); x0, y0, x1, y1 = s.strike[1]
            ImageDraw.Draw(img).line([(x0, y0), (x0 + (x1 - x0) * u, y0 + (y1 - y0) * u)], fill=(232, 90, 80, 255), width=12)
        F.draw_paw(img, s.paw.pos(t)); corner_log(img, t); return img


class Beav:
    """бобр в хатке; на доске — уже написанное (мелко) и/или заголовок-доска"""
    def __init__(s, page=None, plank_text=None, plank_t=None, k=.5, gest=None):
        s.page = page or []; s.pt = plank_text; s.ptt = plank_t; s.k = k
        if gest is not None: GEST.append(gest)
    def __call__(s, t):
        img = BG("hut").copy()
        if s.pt and (s.ptt is None or t >= s.ptt): paste(img, plank(s.pt, 36), 1315, 190, pop(t, s.ptt, .35) if s.ptt else 1)
        y = 300 if s.pt else 260
        for x in s.page:
            spr = x.spr.resize((max(1, int(x.spr.width * s.k)), max(1, int(x.spr.height * s.k))), Image.LANCZOS)
            img.alpha_composite(spr, (int(1315 - spr.width / 2) if x.anchor == "mm" else 880, int(y - spr.height / 2))); y += spr.height + 8
        corner_log(img, t); beaver(img, t); return img


class Room:
    """мир людей: персонажи [(Person, t_in, [(t, эмоция)])], карточки [(спрайт, x, y, t)], стикеры"""
    def __init__(s, people, cards=(), stickers=(), bg="room"):
        s.people = people; s.cards = cards; s.st = stickers; s.bg = bg
    def __call__(s, t):
        img = BG(s.bg).copy()
        for per, tin, emos in s.people: per.draw(img, t, tin, emos)
        for spr, x, y, t0 in s.cards:
            if t >= t0: paste(img, spr, x, y, pop(t, t0, .3))
        for spr, x, y, t0 in s.st:
            if t >= t0: paste(img, spr, x, y, pop(t, t0, .35))
        corner_log(img, t); return img


class Phone:
    def __init__(s, t0, sender="Начальник", text="Зайди ко мне в 10:00", clock="9:40"): s.t0 = t0; s.a = (sender, text, clock)
    def __call__(s, t):
        img = BG("room_dim").copy(); sp = F.phone_sprite(*s.a); paste(img, sp, 960, 560 + 30 * (1 - pop(t, s.t0, .4)), .96 * max(.6, pop(t, s.t0, .4)))
        corner_log(img, t); return img


class Log:
    """крупно бревно: лапа со стамеской делает зарубки и вырезает сумму"""
    def __init__(s, t0, t_num, text="384 000 ₽"):
        s.nt = [t0 + .25 + k * .38 for k in range(3)]; s.nx = (640, 720, 800); s.c = dict(t0=t_num, dur=1.4, x=900, y=548, text=text)
        chop = lambda k: (lambda t: (s.nx[k], 430 - 60 * abs(math.sin(math.pi * min(1, max(0, (t - s.nt[k] + .18) / .36))))))
        def tip(t):
            spr = F.carved_sprite(text); u = F.ease((t - t_num) / 1.4); return (900 + 14 + (spr.width - 28) * u, 548 + 8 * math.sin(t * 30))
        s.paw = PawTrack([(s.nt[k] - .18, s.nt[k] + .18, chop(k)) for k in range(3)] + [(t_num, t_num + 1.4, tip)])
        CARVE_T[0] = t_num + 1.4
    def __call__(s, t):
        img = BG("log_close").copy()
        for k, x in enumerate(s.nx):
            if t >= s.nt[k]: F.notch(img, x, 400)
        if t >= s.c["t0"]:
            spr = F.carved_sprite(s.c["text"]); u = F.ease((t - s.c["t0"]) / s.c["dur"]); wv = int(spr.width * u)
            if wv > 2: img.alpha_composite(spr.crop((0, 0, wv, spr.height)), (s.c["x"], int(s.c["y"] - spr.height / 2)))
        F.draw_paw(img, s.paw.pos(t), "chisel"); return img


class Dam:
    """плотина без бобра: winter — снег; holes — дырки-течи с подписями; plank — название приёма; stickers"""
    def __init__(s, winter=False, holes=None, plank_text=None, plank_t=None, stickers=()):
        s.winter = winter; s.holes = holes; s.pt = plank_text; s.ptt = plank_t; s.st = stickers
    def __call__(s, t):
        img = BG("dam").copy(); d = ImageDraw.Draw(img)
        if s.holes:
            t0h, names = s.holes
            for k, nm in enumerate(names):
                x = 800 + k * 180; t0 = t0h + k * .2
                if t < t0: continue
                L_ = 150 * min(1, (t - t0) / .4); y0 = 770
                d.ellipse([x - 13, y0 - 10, x + 13, y0 + 10], fill=(40, 26, 18, 255), outline=F.INK + (255,), width=3)
                pts = [(x + 6 + L_ * .55 * q, y0 + 6 + L_ * 1.3 * q * q) for q in np.linspace(0, 1, 12)]
                d.line(pts, fill=(98, 168, 206, 255), width=16, joint="curve"); d.line(pts, fill=(196, 230, 246, 255), width=6, joint="curve")
                for j in range(5):
                    ph = ((t - t0) * 1.6 + j / 5) % 1; q = .25 + .75 * ph; xx = x + 6 + L_ * .55 * q; yy = y0 + 6 + L_ * 1.3 * q * q
                    d.ellipse([xx - 5, yy - 6, xx + 5, yy + 6], fill=(196, 230, 246, 255))
                paste(img, sticker(nm, 38, F.INK, -3 + 2 * (k % 3)), x, 618, pop(t, t0, .3))
        if s.pt and (s.ptt is None or t >= s.ptt): paste(img, plank(s.pt, 46), 1180, 300, pop(t, s.ptt, .35) if s.ptt else 1)
        for spr, x, y, t0 in s.st:
            if t >= t0: paste(img, spr, x, y, pop(t, t0, .35))
        if s.winter: F.snow(img, t)
        corner_log(img, t); return img


def byte_beaver(t0):
    def f(t):
        img = BG("forest_board").copy(); sc = pop(t, t0, .4)
        if sc > 0: paste(img, SPR("card", TB.card_sprite), *TB.CARD_C, sc)
        beaver(img, t); return img
    return f


def byte_card(t_link):
    def f(t):
        img = BG("byte_close").copy(); paste(img, SPR("card_big", lambda: TB.card_sprite(980)), 960, 500)
        sc = pop(t, t_link, .35) if t_link else 1
        if t_link is None or t >= t_link: sp = SPR("st_big", lambda: TB.sticker_sprite(1.35)); paste(img, sp, 1180 + sp.width / 2, 800 + sp.height / 2, sc)
        corner_log(img, t); return img
    return f


def card(title, letter, color, amount, sub, col=(196, 30, 34)): return notif(title, letter, color, amount, sub, col)
GREEN = (40, 150, 70)

# ---------------- монтажный лист ----------------
S = []                                                     # [(глава, начало, план)]
def shot(c, t0, fn): S.append((c, t0, fn))

# гл.0 — хук: бобр в кадре с первой секунды
shot(0, 0, Beav(gest=w(0) + .1))
HOOK = [P(1, "Триста", "384 000 ₽", 960, 400, 270, 1.2, "mm"), P(1, "зарплате", "при зарплате 45 000", 960, 640, 110, 1.0, "mm")]
shot(0, L(1), Board(HOOK))
shot(0, L(2), Beav(page=HOOK, gest=w(2, "Сегодня")))
shot(0, L(3), Room([(KOSTYA, w(3) - .2, [(0, "neutral")])]))
shot(0, w(3, "Телефон") - .1, Phone(w(3, "Телефон")))
shot(0, L(4), Room([(KOSTYA, -9, [(0, "worried")])]))
P60 = [P(6, "шестидесяти", "60%", 960, 400, 300, .9, "mm"), P(6, "Ноль", "без сбережений", 960, 640, 120, .9, "mm")]
shot(0, L(6), Board(P60))
shot(0, L(7), Beav(page=P60, gest=w(7)))
GEST.append(w(9))

# гл.1 — байт
shot(1, 0, byte_beaver(w(10) - .1)); GEST.append(w(10) + .3)
shot(1, L(11), byte_card(w(12, "Ссылка")))

# гл.2 — почему год
shot(2, 0, Dam(stickers=[(sticker("подушка на 3 месяца", 54, F.INK, -3), 560, 330, w(13) + .3)]))
P3 = [P(14, "Три", "3 месяца — фундамент", 230, 300, 110), P(14, "отсрочка", "это отсрочка, а не защита", 230, 460, 110)]
shot(2, L(14), Board(P3))
P3m = [P(15, "Месяц", "1 мес. — прийти в себя", 230, 300, 105, k=0), P(15, "Месяц", "2 мес. — резюме, собеседования", 230, 460, 105, k=1),
       P(15, "Месяц", "3 мес. — испытательный срок", 230, 620, 105, k=2)]
shot(2, w(15, "Месяц") - .3, Board(P3m))
shot(2, L(16), Room([(KOSTYA, -9, [(0, "worried")])]))
shot(2, L(17), Beav(plank_text="ЭФФЕКТ ДЛИННОЙ ЗИМЫ", plank_t=w(17, "эффектом"), gest=w(17, "эффектом")))
shot(2, L(18), Dam(winter=True))
shot(2, L(19), Beav(plank_text="ЭФФЕКТ ДЛИННОЙ ЗИМЫ", gest=w(19, "голос")))
shot(2, L(20), Room([(KOSTYA, -9, [(0, "worried")])], stickers=[(sticker("да", 70, F.INK, -4 + 4 * k), 1250 + k * 200, 300 + 60 * (k % 2), w(20, "Да", k)) for k in range(3)]))
shot(2, L(21), Room([(KOSTYA, -9, [(0, "sly")])], stickers=[(sticker("НЕТ", 120, (196, 30, 34), -5), 1400, 400, w(21, "нет"))]))
shot(2, L(22), Beav(gest=w(22, "посчитаем")))

# гл.3 — считаем год правильно
SAL = card("Зарплата", "З", GREEN, "+45 000 ₽", "на руки · каждый месяц", GREEN)
shot(3, 0, Room([(KOSTYA, w(23) + .2, [(0, "neutral")])], cards=[(SAL, 1390, 300, w(23, "зарплата"))]))
P540 = [P(24, "умножает", "45 000 × 12", 300, 330, 150, .9), P(24, "получает", "= 540 000 ₽", 300, 560, 150, .9)]
shot(3, L(24), Board(P540, strike=(w(24, "закрывает"), (280, 600, 1260, 520))))
shot(3, L(25), Beav(gest=w(25, "расходов")))
EXP = [("Жильё", "Ж", (120, 90, 60), "18 000 ₽", "жильё", "жильё"), ("Еда", "Е", (236, 140, 40), "9 000 ₽", "еду", "еда"),
       ("Проезд", "П", (62, 92, 200), "2 500 ₽", "проезд", "проезд"), ("Связь", "С", (70, 166, 228), "1 000 ₽", "связь", "связь"),
       ("Лекарства", "Л", (52, 160, 90), "1 500 ₽", "лекарства", "лекарства")]
cards = [(card(a, b, c, d_, "обязательный расход · в месяц", (60, 60, 70)), 1390, 170 + i * 124, w(26, wd)) for i, (a, b, c, d_, wd, _) in enumerate(EXP)]
shot(3, L(26), Room([(KOSTYA, -9, [(0, "neutral")])], cards=cards))
P384 = [P(27, "тридцать", "32 000 ₽ в месяц", 300, 330, 140, 1.0), P(27, "триста", "× 12 = 384 000 ₽", 300, 560, 150, 1.2)]
shot(3, L(27), Board(P384))
shot(3, L(28), Log(w(28) + .05, w(28, "триста")))
shot(3, L(29), Beav(page=P384, gest=w(29, "твоё")))

# гл.4 — ловушка ровного ручья
shot(4, 0, Beav(gest=w(30, "десять")))
P7 = [P(31, "четыре", "4 500 ₽ в месяц", 300, 300, 140, .9), P(31, "восемьдесят", "— 86 месяцев", 300, 500, 140, .9), P(31, "Семь", "= 7 ЛЕТ", 300, 700, 170, .6)]
shot(4, L(31), Board(P7))
shot(4, L(32), Room([(KOSTYA, -9, [(0, "worried")])]))
shot(4, L(34), Dam(plank_text="ЛОВУШКА РОВНОГО РУЧЬЯ", plank_t=w(34, "ловушкой")))
shot(4, L(35), Room([(KOSTYA, -9, [(0, "sly")])], stickers=[(sticker("купи себе что-нибудь", 60, F.INK, -3), 1380, 330, w(35, "Купи"))]))
shot(4, L(36), Beav(gest=w(36, "растущим")))

# гл.5 — лестница плотины и +1%
shot(5, 0, Beav(gest=w(37, "этажами")))
PL = [P(38, "Первый", "1 этаж — 1 месяц (32 000)", 230, 760, 100, .9), P(38, "Второй", "2 этаж — 3 месяца", 230, 600, 100, .7),
      P(38, "Третий", "3 этаж — полгода", 230, 440, 100, .7), P(38, "Четвёртый", "4 этаж — ГОД", 230, 280, 110, .6)]
shot(5, L(38), Board(PL, "ЛЕСТНИЦА ПЛОТИНЫ"))
shot(5, L(39), Beav(plank_text="ЛЕСТНИЦА ПЛОТИНЫ", gest=w(39, "победа")))
shot(5, L(41), Beav(plank_text="ПРАВИЛО +1%", plank_t=w(41, "правило"), gest=w(41, "правило")))
P1 = [P(42, "первый", "10% — 11% — 12% — … — 22%", 230, 330, 105, 1.4), P(43, "Один", "1% = 450 ₽", 230, 520, 130, .7),
      P(44, "почти", "≈ 10 000 ₽ в месяц", 230, 710, 130, .9)]
shot(5, L(42), Board(P1, "ПРАВИЛО +1%"))
AUTO = card("Автоперевод", "А", GREEN, "4 500 ₽", "в день зарплаты — в «Плотину»", GREEN)
shot(5, L(45), Room([(KOSTYA, -9, [(0, "neutral")])], cards=[(SAL, 1390, 300, -9), (AUTO, 1390, 430, w(45, "автоперевод"))]))

# гл.6 — течи и неожиданные деньги
LEAK = [card("Подписки ×6", "П", (140, 70, 190), "−1 800 ₽", "каждый месяц"), card("Доставка", "Д", (236, 140, 40), "−3 600 ₽", "3 раза в неделю"),
        card("Такси", "Т", (240, 190, 40), "−1 500 ₽", "«опаздывал»")]
shot(6, 0, Room([(KOSTYA, -9, [(0, "sly")])], cards=[(c, 1390, 230 + i * 124, w(46, wd)) for i, (c, wd) in enumerate(zip(LEAK, ("шесть", "доставка", "такси")))]))
CLOSED = card("Закрыто течей", "+", GREEN, "+3 000 ₽", "в месяц — в плотину", GREEN)
shot(6, L(47), Room([(KOSTYA, -9, [(0, "happy")])], cards=[(c, 1390, 230 + i * 124, -9) for i, c in enumerate(LEAK)] + [(CLOSED, 1390, 640, w(47, "Минус"))]))
shot(6, L(48), Beav(gest=w(48, "Закрыл")))
PN = [P(49, "Премия", "премия · 13-я зарплата", 230, 300, 100, .8), P(49, "налоговый", "вычет · подарки · кэшбэк", 230, 460, 100, .9),
      P(50, "Сто", "— 100% в плотину", 230, 680, 140, .7)]
shot(6, L(49), Board(PN, "НЕОЖИДАННЫЕ ДЕНЬГИ"))
BON = card("Премия", "П", GREEN, "+15 000 ₽", "сразу в «Плотину»", GREEN)
shot(6, L(51), Room([(KOSTYA, -9, [(0, "happy")])], cards=[(BON, 1390, 330, w(51, "премия"))]))
shot(6, L(52), Beav(gest=w(52, "скучно")))
shot(6, L(53), Phone(w(53, "начальник")))
shot(6, w(53, "внутри") - .1, Room([(KOSTYA, -9, [(0, "happy")])]))

# гл.7 — где хранить
shot(7, 0, Room([(SLAVA, w(54, "дядя") - .1, [(0, "neutral")])]))
shot(7, L(55), Room([(SLAVA, -9, [(0, "sly")])], stickers=[(sticker("банкам не верю!", 64, F.INK, -4), 1380, 300, w(55, "Банкам"))]))
PC = [P(56, "наличные", "38% хранят наличными", 960, 450, 140, 1.0, "mm")]
shot(7, L(56), Board(PC))
shot(7, L(57), Room([(SLAVA, -9, [(0, "worried")])]))
PI = [P(58, "Инфляция", "инфляция ≈ 7% в год", 230, 300, 120, .9), P(58, "одиннадцать", "12 мес. — 11 мес.", 230, 500, 120, .8), P(58, "Через", "— 10 мес.", 230, 700, 120, .5, k=1)]
shot(7, L(58), Board(PI))
shot(7, L(59), Room([(GENA, w(59) - .1, [(0, "happy"), (w(59, "Возьмите"), "sly")])],
                    stickers=[(sticker("кредитка = подушка?", 60, F.INK, -3), 1400, 300, w(59, "кредитную"))], bg="bank"))
shot(7, L(60), Beav(plank_text="ЛИМИТ — НЕ ПОДУШКА", plank_t=w(60, "лимит"), gest=w(60, "Запомни")))
shot(7, L(61), Beav(gest=w(61, "накопительный")))
PR = [P(62, "приветственные", "промо % — только первые месяцы", 230, 300, 100, 1.2), P(62, "восьми", "база ≈ 8%", 230, 480, 130, .6),
      P(63, "миллиона", "страховка: до 1,4 млн ₽ на банк", 230, 660, 100, 1.2), P(64, "тридцати", "+ ≈ 38 000 ₽ процентами", 230, 830, 110, 1.0)]
shot(7, L(62), Board(PR))

# гл.8 — подушка-решето (закрытие петли)
shot(8, 0, Beav(gest=w(65, "ошибка")))
shot(8, L(67), Room([(VIKA, w(67) - .1, [(0, "happy"), (w(67, "телефон"), "sly")])], stickers=[(sticker("я потом верну", 60, F.INK, -3), 1400, 300, w(67, "верну"))]))
shot(8, L(68), Dam(holes=(w(68, "бревно"), ["распродажа", "отпуск", "телефон", "«временно»", "«чуть-чуть»", "хотелка"]), plank_text="ПОДУШКА-РЕШЕТО", plank_t=w(68, "подушкой")))
shot(8, L(69), Beav(plank_text="ЗАМОК НА ПЛОТИНЕ", plank_t=w(69, "замок"), gest=w(69, "замок")))
PQ = [P(70, "Первый", "1. случилось внезапно?", 230, 330, 110, .8), P(70, "Второй", "2. без этого не проживу / не смогу работать?", 230, 520, 90, 1.3),
      P(70, "Третий", "3. нельзя отложить на месяц?", 230, 710, 110, .9)]
shot(8, L(70), Board(PQ, "ТРИ ВОПРОСА"))
shot(8, L(71), Beav(plank_text="ТРИ ВОПРОСА", page=PQ, k=.42, gest=w(71, "да")))

# гл.9 — итог
PS = [P(73, "Год", "год = 384 000 ₽", 230, 260, 110, .8), P(74, "Ровным", "ровно по 10% — 7 лет", 230, 420, 110, .9),
      P(75, "пятом", "1 этаж — 5-й месяц", 230, 580, 95, .6), P(75, "одиннадцатом", "3 мес. — 11-й · 6 мес. — 16-й", 230, 720, 95, 1.2),
      P(75, "двадцать", "ГОД — 28-й месяц", 230, 870, 120, .8)]
shot(9, 0, Board(PS))
shot(9, L(76), Beav(gest=w(76, "долго")))
shot(9, L(77), Room([(KOSTYA, -9, [(0, "happy")])], stickers=[(sticker("2 года 4 месяца вместо 7 лет", 60, F.INK, -3), 1340, 320, w(77, "Два"))]))
shot(9, L(78), Beav(gest=w(78, "свободы")))

# гл.10 — три бобровых правила и финал
shot(10, 0, Beav(plank_text="ТРИ БОБРОВЫХ ПРАВИЛА", plank_t=w(79), gest=w(79)))
PRu = [P(80, "Раз", "1. год — от обязательных расходов", 230, 330, 100, 1.2), P(81, "Два", "2. этажами и +1% каждый месяц", 230, 520, 100, 1.2),
       P(82, "Три", "3. замок: три вопроса", 230, 710, 100, 1.0)]
shot(10, L(80), Board(PRu, "ТРИ БОБРОВЫХ ПРАВИЛА"))
shot(10, L(83), Beav(plank_text="ТРИ БОБРОВЫХ ПРАВИЛА", page=PRu, k=.45, gest=w(83, "сегодня")))
shot(10, L(84), byte_card(None))
shot(10, L(85), Beav(plank_text="ТРИ БОБРОВЫХ ПРАВИЛА", page=PRu, k=.45, gest=w(85, "Напиши")))

SFX = []
for c, t0, fn in S:
    if isinstance(fn, Board): SFX += [(x.t0, "chalk") for x in fn.page[:1]]
    if isinstance(fn, Log): SFX += [(t, "knock") for t in fn.nt]
    if isinstance(fn, Dam) and fn.holes: SFX.append((fn.holes[0] + .1, "splash"))

SHOTS = [[(t0 if t0 > 0 else 0, fn) for cc, t0, fn in S if cc == c] for c in range(len(CH))]


def scene(c, t):
    lst = SHOTS[c]; fn = lst[0][1]
    for t0, f in lst:
        if t >= t0: fn = f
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
        step = float(sys.argv[3]) if len(sys.argv) > 3 else 4.0
        ts = np.arange(.6, DUR, step); cols = 8; tw, th_ = 240, 135
        rows = math.ceil(len(ts) / cols); sh = Image.new("RGB", (cols * (tw + 4), rows * (th_ + 18)), (30, 30, 30)); d = ImageDraw.Draw(sh)
        for i, x in enumerate(ts):
            im = frame(float(x)).resize((tw, th_), Image.LANCZOS); cx, cy = (i % cols) * (tw + 4), (i // cols) * (th_ + 18)
            sh.paste(im, (cx, cy)); d.text((cx + 4, cy + th_ + 2), f"{int(x // 60)}:{x % 60:04.1f}", fill=(255, 255, 255))
        sh.save(sys.argv[2], quality=88); print(sys.argv[2], len(ts), "кадров")
    elif cmd == "render":
        out = sys.argv[2]; aud = os.path.join(EP, "audio", "mix.wav")
        F.mix(V.wav, DUR, SFX, aud); print("звук:", aud, "SFX:", len(SFX), "| длительность", round(DUR, 1), "с", flush=True)
        F.render(os.path.abspath(__file__), DUR, aud, out); print(out)
    elif cmd == "remux":
        aud = os.path.join(EP, "audio", "mix.wav"); F.mix(V.wav, DUR, SFX, aud); print(F.remux(sys.argv[2], aud, sys.argv[3]))
