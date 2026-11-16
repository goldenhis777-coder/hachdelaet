# «Как россияне с зарплатой 70 тысяч покупают Geely и Chery за 2,5 миллиона?» — pipeline/pfilm_cars_full.py
MUSIC_GAIN, SFX_GAIN, TAIL = .07, .45, 2.0
MUSIC_SECTIONS = [(-1, None, "chill"), (2, "Математика", "tense"), (4, None, "chill"), (15, None, "tense"), (18, None, "chill"),
                  (24, None, "sad"), (27, None, "chill"), (35, None, "tense"), (40, None, "chill"), (46, None, "chill")]
# PROGRESS = [("Хук", 0), ("Кто покупает", .08), ("Салон", .17), ("Месяц", .44), ("5 способов", .54), ("3 года", .69), ("Сосед", .82)]

SC = {0: "yard", 1: "park", 2: "calc", 3: "three", 4: "bait", 5: "salary", 7: "prices", 8: "credit63", 9: "bankno", 10: "remember",
      11: "dima", 12: "salonq", 13: "subscr", 14: "tradein", 15: "pdn", 16: "nbki", 17: "wife", 18: "family", 19: "papers", 20: "days30",
      21: "receipt", 22: "payment", 23: "month", 24: "half", 25: "vacation", 26: "mystery", 27: "fiveyard", 28: "way", 33: "none",
      34: "midbait", 35: "y3", 36: "used", 37: "equal", 38: "cross", 39: "y5", 40: "rustam", 41: "jar", 42: "rates", 43: "compare",
      44: "cash", 45: "neighbors", 46: "rules", 47: "disclaimer", 48: "end"}
SHOTS = [(li, None, nm, {}) for li, nm in sorted(SC.items())]


def sfx(li, ph, s, **kw): kw["s"] = s; return (li, ph, "sfx", kw)


EVENTS = [
    sfx(1, "Белый", "click"), sfx(1, "Серый", "click"), sfx(1, "Ещё", "click"), sfx(1, "Каждая", "ding", g=.5),
    sfx(2, "Машина", "tick"), sfx(2, "Зарплата", "tick"), sfx(2, "Чтобы", "tick"), sfx(2, "Математика", "thud", g=.8),
    sfx(3, "Сколько", "pop"), sfx(3, "На", "pop"), sfx(3, "И", "pop"),
    sfx(4, "В", "flip", g=.6), sfx(4, "заходи", "click", g=.8),
    sfx(5, "средняя", "tick", n=8, every=.08, g=.4), sfx(5, "медиана", "tick", n=8, every=.08, g=.4), sfx(6, "Так", "ding", g=.5),
    sfx(7, "Geely", "pop"), sfx(7, "Chery", "pop"), sfx(8, "шестьдесят", "tick", n=8, every=.1, g=.4),
    sfx(10, "почти", "thud", g=.6), sfx(11, "Это", "pop"), sfx(12, "А какой", "ding", g=.4),
    sfx(14, "Вышло", "clink", n=4, every=.2, g=.5), sfx(15, "С", "thud", g=.7), sfx(16, "отклонили", "tick", n=7, every=.1, g=.4),
    sfx(17, "И кредит", "ding", g=.6), sfx(19, "Страхование", "flip"), sfx(19, "Карта", "flip"), sfx(19, "Продлённая", "flip"),
    sfx(19, "В сумме", "thud", g=.5), sfx(22, "Запомни", "thud", g=.5),
    sfx(23, "Платёж", "flip"), sfx(23, "КАСКО", "flip"), sfx(23, "ОСАГО", "flip"), sfx(23, "Бензин", "flip"), sfx(23, "Плановое", "flip"),
    sfx(24, "половина", "thud", g=.6), sfx(25, "следующий", "scratch", g=.5), sfx(26, "Но", "ding", g=.4),
    sfx(28, None, "pop"), sfx(29, None, "pop"), sfx(30, None, "pop"), sfx(31, None, "pop"), sfx(32, None, "pop"),
    sfx(34, "Стоп", "click", g=.8), sfx(35, "Взнос", "clink", n=6, every=.25, g=.4), sfx(37, "Машина", "thud", g=.7),
    sfx(39, "А к концу", "thud", g=.6), sfx(41, None, "clink", n=14, every=.25, g=.3), sfx(43, "Через", "ding", g=.6),
    sfx(44, "И", "ding", g=.5), sfx(45, "Разница", "thud", g=.6), sfx(46, "Взнос", "pop"), sfx(46, "Срок", "pop"), sfx(46, "И все", "pop"),
]
