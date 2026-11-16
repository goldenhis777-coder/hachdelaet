# Первая минута «Geely и Chery за 2,5 млн» — рисованный стиль (pipeline/pfilm_cars.py)
MUSIC_GAIN, SFX_GAIN, TAIL = .07, .5, 1.5
MUSIC_SECTIONS = [(-1, None, "chill"), (2, "Математика", "tense"), (4, None, "chill")]
# PROGRESS = [("Хук", 0), ("Кто покупает", .05), ("Салон", .15), ("Месяц", .4), ("5 способов", .53), ("3 года", .69), ("Сосед", .82)]
PROG_T0, PROG_TOTAL = 0.0, 660.0

SHOTS = [
    (0, None, "yard", {}),
    (1, None, "park", {}),
    (2, None, "calc", {}),
    (3, None, "three", {}),
    (4, None, "bait", {}),
    (5, None, "ch1", {}),
]


def sfx(li, ph, s, **kw): kw["s"] = s; return (li, ph, "sfx", kw)


EVENTS = [
    sfx(0, "Зарплаты", "pop", g=.5),
    sfx(1, "Белый", "click"), sfx(1, "Серый", "click"), sfx(1, "Ещё", "click"), sfx(1, "Каждая", "ding", g=.5),
    sfx(2, "Машина", "tick"), sfx(2, "Зарплата", "tick"), sfx(2, "Чтобы", "tick"), sfx(2, "Математика", "thud", g=.8),
    sfx(3, "Сколько", "pop"), sfx(3, "На", "pop"), sfx(3, "И", "pop"),
    sfx(4, "В", "flip", g=.6), sfx(4, "заходи", "click", g=.8),
    sfx(5, "средняя", "tick", n=8, every=.08, g=.4), sfx(5, "медиана", "tick", n=8, every=.08, g=.4), sfx(6, "Так", "ding", g=.5),
]
