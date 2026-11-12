# Демо «фильма»: глава 2 (реплики 12–17 полного ролика), Мэд — ведущий в истории.
MUSIC_GAIN, SFX_GAIN, TAIL = .07, .6, 2.0
MUSIC_SECTIONS = [(-1, None, "chill"), (1, None, "sad"), (5, None, "tense")]
PROGRESS = [("Хук", 0), ("Глава 1", .11), ("Глава 2", .27), ("Глава 3", .49), ("Глава 4", .68), ("Финал", .88)]
PROG_T0, PROG_TOTAL = 126.4, 466.0

SHOTS = [
    (0, None, "soviet_mad", {"zoom": .02}),
    (1, None, "cal_flip", {"years": (1989, 1992), "dur": 1.8, "note": "цены отпускают", "film": .8, "zoom": 0}),
    (1, "Цены отпускают", "boom", {"film": .8, "zoom": 0}),
    (1, "тысячи", "mad_react", {"expr": "surprised", "s": "2 500%?!", "room": "night", "zoom": .05, "focus": (960, 400)}),
    (2, None, "bread2", {"film": .6}),
    (3, None, "kolya_sad", {"film": .5}),
    (4, None, "cal_flip", {"years": (1992, 1998), "dur": 1.4, "note": "прошло 6 лет", "film": .35, "zoom": 0}),
    (4, "Доллар стоит", "exchange2", {"queue": 1, "film": .3}),
    (4, "Четырнадцатого", "tv2", {"film": .3}),
    (5, None, "exchange2", {"queue": 3, "film": .3}),
]


def ev(li, ph, name, **kw): return (li, ph, name, kw)
def sfx(li, ph, s, **kw): kw["s"] = s; return (li, ph, "sfx", kw)
def pose(li, ph, p): return (li, ph, "pose", {"p": p})
def me(li, ph, e): return (li, ph, "mexpr", {"e": e})
def punch(li, ph, x, y, z=.15, hold=1.2): return (li, ph, "punch", {"x": x, "y": y, "z": z, "hold": hold})


EVENTS = [
    ev(0, None, "lower"),
    pose(0, None, "rest"), pose(0, "дядя Коля", "present"), pose(0, "Инженер", "one"), pose(0, "К концу", "present"),
    ev(0, "Инженер", "eng"), ev(0, "не пьёт", "nodrink"), ev(0, "всю жизнь", "saves"), ev(0, "десять тысяч", "count10k"), ev(0, "По тем", "car"),
    sfx(0, "Инженер", "pop"), sfx(0, "не пьёт", "pop"), sfx(0, "всю жизнь", "clink", n=3, every=.35),
    sfx(0, "десять тысяч", "tick", n=14, every=.075), sfx(0, "По тем", "ding"),
    punch(0, "целая машина", 1150, 600, .12, 1.4),
    # 1992
    sfx(1, None, "flip", n=10, every=.17), sfx(1, None, "thud", off=1.8, g=.6),
    ev(1, "двадцать пять", "x25"), ev(1, "Инфляция", "pct"),
    sfx(1, "двадцать пять", "pop"), sfx(1, "Инфляция", "thud", off=.3), punch(1, "двадцать пять", 960, 340, .15, 1.0),
    me(1, "тысячи", "surprised"), pose(1, "тысячи", "shrug"),
    # хлеб
    me(2, None, "neutral"), ev(2, "Хлеб", "b1"), ev(2, "в ноябре", "b2"), ev(2, "А к началу", "b3"),
    sfx(2, "Хлеб", "ding"), sfx(2, "в ноябре", "ding"), sfx(2, "А к началу", "tick", n=13, every=.075), sfx(2, "А к началу", "scratch", off=1.0),
    punch(2, "триста", 1300, 380, .18, 1.3),
    ev(2, "И десять тысяч", "notcar"), ev(2, "Это три", "loaves"),
    sfx(2, "И десять тысяч", "pop"), sfx(2, "Это три", "pop", n=10, every=.12, g=.45),
    # «всё в одном месте»
    me(3, None, "worried"), pose(3, None, "rest"), pose(3, "держал", "present"), ev(3, "в одном месте", "onebasket"),
    sfx(3, "в одном месте", "pop"), sfx(3, "в одном месте", "scribble", off=.2),
    # 1998
    me(4, None, "neutral"), sfx(4, None, "flip", n=6, every=.2), pose(4, "Доллар стоит", "thumb"),
    sfx(4, "Четырнадцатого", "click"), pose(4, "Четырнадцатого", "rest"), ev(4, "Девальвации", "doubt"), me(4, "Девальвации", "worried"),
    sfx(4, "Девальвации", "scribble", off=.2),
    # дефолт
    ev(5, "дефолт", "stamp"), sfx(5, "дефолт", "thud"), me(5, "дефолт", "surprised"),
    ev(5, "превращается", "rates"), sfx(5, "превращается", "tick", n=26, every=.075), punch(5, "превращается", 1420, 330, .2, 2.0),
    pose(5, "превращается", "one"), me(5, "подешевело", "angry"), ev(5, "подешевело", "x3"), sfx(5, "подешевело", "thud", g=.7),
]
