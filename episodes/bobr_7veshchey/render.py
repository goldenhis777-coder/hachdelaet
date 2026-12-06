"""Монтаж «7 вещей, которые нужно СРАЗУ ПРОКАЧАТЬ на первые деньги» — эталон v3 (pipeline/gstyle.py).

python3 episodes/bobr_7veshchey/render.py sheet out.jpg | still 12.5 out.jpg | render out.mp4 [t_end]
HEYGEN — исправленное видео HeyGen (две фразы из исходной записи вставлены: «четыре тысячи» 383.9–386.0,
«деньги перестанут исчезать» 644.96–646.7 — кадр там стоит, эти места закрыты инсертами).
CLIPS — папка клипов из ветки media/broll-47658111777. Разметка слов — words_heygen.json (уже в шкале видео).
"""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from pipeline import gstyle as G  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
HEY = os.environ.get("HEYGEN", "/home/claude/m7/heygen_patched.mp4")
CL = os.environ.get("CLIPS", "/home/claude/m7/br/samples/broll/bobr_7veshchey/clips")
PATCHES = [(383.88, 386.0), (644.96, 646.70)]   # тут кадр ведущего стоит — обязательно под инсертом

ed = G.Edit(HEY, HEY, words=os.path.join(HERE, "words_heygen.json"), face=(0.53, 0.27))
END = ed.dur


def nz(s):
    return re.sub(r"[^\wа-я0-9]", "", s.lower().replace("ё", "е"))


WL = [(nz(x["w"]), x["s"], x["e"], x["w"]) for x in sorted(ed.words, key=lambda x: x["s"]) if nz(x["w"])]


def T(phrase, after=0.0, end=False):
    """Начало (или конец) фразы по разметке, первое вхождение не раньше after."""
    toks = [nz(t) for t in phrase.split()]
    for i in range(len(WL)):
        if WL[i][1] < after - 0.05:
            continue
        if all(i + k < len(WL) and WL[i + k][0].startswith(toks[k]) for k in range(len(toks))):
            return WL[i + len(toks) - 1][2] if end else WL[i][1]
    raise KeyError(f"нет «{phrase}» после {after:.2f}")


def seq(t, phrase):
    out = []
    for wd in phrase.split():
        t = T(wd, t)
        out.append(t)
        t += 0.01
    return out


c = lambda n: os.path.join(CL, n + ".mp4")
B = []          # инсерты: (t0, t1, клип, src_in, flash_in, flash_out)


def br(t0, t1, clip, src=1.0, fin=False, fout=False):
    B.append((t0, t1, c(clip), src, fin, fout))


def sh(ov, box):
    ov.shade = box
    ed.add(ov)
    return ov


RULE = ["Работает годами", "Экономит время или деньги", "Снижает риск"]


def rule_check(t_head, marks, t_end, label="проверка правилом", strike=None):
    """Повторяющийся виджет «правило трёх условий»: пункты загораются на «да»."""
    items = []
    for i, (txt, tm) in enumerate(zip(RULE, marks)):
        items.append((txt, tm, strike if (strike is not None and i == 1) else None, False))
    sh(G.List(t_head, t_end, label, items, x=1180, y=300, size=38), (1100, 220, 1900, 560))


NAMES = ["Запас", "Долги", "Зубы", "Страховка", "Вещи", "Навык", "ИИС"]

# ================= ХУК =================
t = 0.0
t_ne = T("не зарплата")
t_30 = T("30 тысяч", t_ne)
br(t_ne, t_30 - 0.05, "b01__mixkit_18304", 2.0, fin=True)
t_v = T("в этом ролике", t_30)
sh(G.Counter(t_30, t_v, 0, 200000, caption="остаётся в конце месяца", label="первые деньги", x=1180, y=250, roll=1.6, suffix=" ₽"),
   (1100, 180, 1900, 520))
t_1, t_2, t_3 = T("1", t_v), T("2", t_v), T("3", T("хотелки", t_v))
t_rule = T("начну с правила", t_3)
sh(G.List(T("вопроса", t_v), t_rule - 0.1, "3 вопроса",
          [("Во что вложить, чтобы вернулись", t_1, None, False), ("Как отличить от хотелки", t_2, None, False),
           ("О чём потом жалеют", t_3, None, True)], x=1150, y=290, size=36, check=False), (1080, 210, 1900, 520))
t_tv = T("для телевизора", t_rule)
sh(G.Card(t_rule + 0.4, t_tv - 0.05, "правило", [(RULE[0], T("работает", t_rule)), (RULE[1], T("экономит", t_rule)),
                                                   (RULE[2], T("снижает", t_rule), True)], x=1200, y=260, w=620),
   (1120, 200, 1900, 560))
t_year = T("через год", t_tv)
br(t_tv, t_year, "b04__mixkit_26092", 1.0, fin=True)
t_ser = T("а сериалы", t_year)
t_otp = T("отпуск", t_ser)
br(t_ser, t_otp, "b05__mixkit_4915", 2.0)
t_mozh = T("можно", t_otp)
br(t_otp, t_mozh, "b06__mixkit_4642", 3.0, fout=True)
t_vot = T("а вот что", t_mozh)
sh(G.Quote(t_mozh, t_vot, ["Можно —", "но не первым"], seq(t_mozh, "можно но не первым"), bold=["первым"], x=1180, y=330, size=58),
   (1100, 260, 1900, 520))

# ================= НОВЫЙ ОБРАЗ =================
t_new = T("и пока не начали", t_vot)
t_if = T("если нравится", t_new)
sh(G.Card(T("бобра", t_new), t_if - 0.05, "новый формат",
          [("Бобра больше нет", T("бобра", t_new)), ("Канал — в кадре", T("в кадре", t_new), True)], x=1220, y=280, w=560),
   (1140, 220, 1900, 520))
t_p1 = T("итак пункт первый", t_if)
sh(G.List(t_if, t_p1 - 0.1, "если нравится", [("Лайк", T("лайком", t_if)), ("Подписка", T("подпиской", t_if), None, True)],
          x=1260, y=320, size=44), (1180, 240, 1900, 500))

# ================= ПУНКТ 1 — ЗАПАС =================
t_z = T("это запас", t_p1)
ed.add(G.Chapter(t_p1, t_z + 1.2, 1, 7, "Запас на 3 месяца", NAMES))
t_rf = T("летом", t_z)
t_60 = T("60", t_rf)
t_zn = T("значит", t_60)
sh(G.Counter(t_60 - 0.1, t_zn - 0.05, 0, 60, caption="без сбережений совсем", label="Russian Field · лето 2026", x=1200, y=250,
             roll=0.8, suffix=" %"), (1120, 180, 1900, 520))
t_pr = T("прикинем", t_zn)
br(T("любая поломка", t_zn), t_pr - 0.05, "b08__mixkit_4701", 2.0, fin=True, fout=True)
t_srazu = T("сразу такой суммы", t_pr)
sh(G.List(t_pr, T("где держать", t_srazu) - 0.1, "запас",
          [("Расходы — 50 000 ₽ в месяц", T("50", t_pr), None, False), ("× 3 месяца = 150 000 ₽", T("150", t_pr), None, True),
           ("Начните с одного месяца", T("поэтому", t_srazu), None, False)], x=1160, y=290, size=36, check=False),
   (1090, 210, 1900, 540))
t_gde = T("где держать", t_srazu)
t_otd = T("отдельный", t_gde)
br(T("не на карте", t_gde), t_otd, "b09__mixkit_40174", 1.5, fin=True)
t_nov = T("в ноябре", t_otd)
br(t_otd, t_nov, "b10__mixkit_4169", 3.0, fout=True)
t_13 = T("13", t_nov)
t_150 = T("150 тысяч под", t_13)
sh(G.Counter(t_13 - 0.1, t_150 - 0.05, 0, 13, caption="средняя макс. ставка по вкладам", label="топ-10 банков · ноябрь 2026",
             x=1200, y=250, roll=0.7, suffix=" %"), (1120, 180, 1900, 520))
t_inf = T("а инфляция", t_150)
ed.add(G.BankCard(t_150, t_inf - 0.05, 19500, "проценты за год на 150 000 ₽", T("около 1600", t_150), x=560, y=690, bank="НАКОПИТЕЛЬНЫЙ СЧЁТ"))
t_bank = T("банк россии", t_inf)
sh(G.Quote(t_inf, t_bank - 0.05, ["«Инфляция", "всё съест»"], seq(t_inf, "инфляция все съест"), bold=["съест»"], x=1180, y=320, size=60),
   (1100, 250, 1900, 520))
t_chk = T("проверим", t_bank)
sh(G.List(t_bank, t_chk - 0.05, "13 − 7,5",
          [("Вклад — 13 %", T("13 минус", t_bank), None, False), ("Инфляция — 7,5 %", T("минус", t_bank, end=True), None, False),
           ("Деньги обгоняют цены", T("обгоняют", t_bank), None, True)], x=1180, y=300, size=38, check=False),
   (1100, 220, 1900, 540))
t_gr = T("и одна граница", t_chk)
rule_check(t_chk, [T("работает", t_chk), T("каждый месяц", t_chk), T("снижает", t_chk)], t_gr - 0.05)
t_otp2 = T("отпуск", t_gr)
br(t_otp2, T("подушку трогаем", t_otp2), "b06__mixkit_3298", 2.0, fin=True)
t_p2 = T("второй пункт", t_otp2)
br(T("сломалось", t_otp2) - 0.3, t_p2 - 0.05, "b12__mixkit_41929", 1.0, fout=True)

# ================= ПУНКТ 2 — ДОЛГИ =================
t_tozhe = T("тоже не покупка", t_p2)
ed.add(G.Chapter(t_p2, t_tozhe + 1.0, 2, 7, "Ноль дорогих долгов", NAMES))
t_kr = T("и в первую очередь", t_tozhe)
t_cifra = T("сейчас будет цифра", t_kr)
br(t_kr, t_cifra, "b13__mixkit_18264", 1.0, fin=True, fout=True)
t_50 = T("50", t_cifra)
t_vozm = T("возьмем долг", t_50)
sh(G.Counter(t_50 - 0.1, t_vozm - 0.05, 0, 50, caption="полная стоимость кредитки", label="ОКБ · июнь 2026", x=1200, y=250,
             roll=0.8, suffix=" %", color=G.RED), (1120, 180, 1900, 520))
t_ux = T("уходит банку", t_vozm)
sh(G.List(t_vozm, t_ux - 0.05, "долг по кредитке",
          [("Долг — 60 000 ₽", T("60", t_vozm), None, False), ("Проценты за год — 30 000 ₽", T("половина", t_vozm), None, False),
           ("Каждый месяц — 2 500 ₽", T("2", t_vozm), None, True)], x=1160, y=290, size=38, check=False), (1090, 210, 1900, 540))
t_per = T("а теперь переверните", t_ux)
br(t_ux - 0.4, t_per, "b14__mixkit_5024", 2.0, fin=True, fout=True)
t_ots = T("отсюда порядок", t_per)
sh(G.Quote(t_per, t_ots - 0.05, ["Закрыть долг =", "вклад под 50 %"], seq(T("закрыть", t_per), "закрыть такой долг вложить деньги под 50"),
           bold=["50", "%"], x=1150, y=320, size=58), (1080, 250, 1900, 520))
t_ogov = T("и оговорка", t_ots)
sh(G.List(t_ots, t_ogov - 0.05, "порядок",
          [("1 месяц запаса", T("месяц запаса", t_ots), None, False), ("Гасим кредитку", T("потом гасим", t_ots), None, False),
           ("Добираем до 3 месяцев", T("потом добираем", t_ots), None, True)], x=1200, y=300, size=40), (1120, 220, 1900, 540))
t_min = T("минимальный", t_ogov)
sh(G.Card(T("если вы гасите", t_ogov), t_min - 0.6, "оговорка", [("В льготный период — 0 %", T("льготного", t_ogov), True)],
          x=1200, y=300, w=600), (1120, 240, 1900, 480))
t_tri = T("три условия", t_min)
br(t_min - 0.6, t_tri, "b15__mixkit_18299", 1.0, fin=True, fout=True)
t_p3 = T("третий пункт", t_tri)
rule_check(t_tri, [T("работает годами", t_tri), T("экономит", t_tri), T("снижает", t_tri)], t_p3 - 0.05)

# ================= ПУНКТ 3 — ЗУБЫ =================
t_ne3 = T("не здоровье", t_p3)
ed.add(G.Chapter(t_p3, t_ne3, 3, 7, "Зубы", NAMES))
t_math = T("потому что здесь", t_ne3)
br(t_ne3, t_math + 0.6, "b16__mixkit_4774", 2.0, fin=True, fout=True)
t_po = T("по данным", t_math)
t_msk = T("в москве", t_po)
sh(G.Counter(T("6800", t_po) - 0.1, T("это пока", t_msk) - 0.05, 0, 6800, caption="пломба · в среднем по миллионникам",
             label="2ГИС · октябрь 2026", x=1180, y=250, roll=0.9, suffix=" ₽"), (1100, 180, 1900, 520))
t_kan = T("каналы", t_msk)
t_chto = T("что обычно мешает", t_kan)
br(T("если подождать", t_msk), T("и счет", t_kan), "b17__mixkit_12150", 1.0, fin=True)
br(T("и счет", t_kan), t_chto, "b17__mixkit_12140", 2.0, fout=True)
t_kst = T("кстати", t_chto)
sh(G.Quote(T("вот заболит", t_chto), t_kst - 0.05, ["«Вот заболит —", "тогда и пойду»"], seq(T("вот заболит", t_chto), "вот заболит тогда и пойду"),
           bold=["пойду»"], x=1150, y=320, size=58), (1080, 250, 1900, 520))
t_oms = T("омс", t_kst)
t_glav = T("главное не ждать", t_oms)
br(T("если готовы", t_oms), t_glav, "b18__mixkit_4745", 1.0, fin=True, fout=True)
t_plus = T("плюс цены", t_glav)
t_otl = T("отложенный", t_plus)
sh(G.Counter(T("15", t_plus) - 0.1, t_otl - 0.05, 0, 30, caption="подорожала стоматология за год", label="часть клиник · 2026",
             x=1200, y=250, roll=0.8, suffix=" %", color=G.RED), (1120, 180, 1900, 520))
t_chs = T("что сделать", t_otl)
t_os = T("осмотр и чистка", t_chs)
t_pravo3 = T("правило", t_os)
br(t_os, T("и пролечить", t_os), "b20__mixkit_12143", 1.0, fin=True, fout=True)
sh(G.Counter(T("600", t_os) - 0.1, t_pravo3 - 0.05, 0, 600, caption="осмотр в среднем", label="раз в полгода", x=1200, y=250,
             roll=0.6, suffix=" ₽"), (1120, 180, 1900, 520))
t_p4 = T("четвертый", t_pravo3)
rule_check(t_pravo3, [T("годами", t_pravo3), T("деньги", t_pravo3), T("риск", t_pravo3)], t_p4 - 0.05)

# ================= ПУНКТ 4 — СТРАХОВКА =================
t_st = T("пункт стоит", t_p4)
t_strah = T("страховка квартиры", t_st)
ed.add(G.Chapter(t_p4, t_strah, 4, 7, "Страховка квартиры", NAMES))
t_sr = T("сравнирулс", t_strah)
t_pr4 = T("представьте", t_sr)
sh(G.Card(T("причем главное", t_strah), t_sr - 0.05, "главное в полисе", [("Ответственность перед соседями", T("ответственность", t_strah), True)],
          x=1150, y=300, w=700), (1080, 240, 1900, 480))
sh(G.Counter(T("70", t_sr) - 0.1, t_pr4 - 0.05, 0, 71, caption="страховых случаев — заливы", label="Сравни.ру · 2022–2026",
             x=1200, y=250, roll=0.8, suffix=" %"), (1120, 180, 1900, 520))
t_vniz = T("внизу", t_pr4)
t_schet = T("счет легко", t_vniz)
sh(G.List(t_pr4, t_schet - 0.05, "представьте", [("Лопнул шланг стиральной машины", T("лопнул", t_pr4), None, False),
                                                  ("Вы на работе", T("пока вы", t_pr4), None, False)], x=1160, y=300, size=38, check=False),
   (1090, 220, 1900, 480))
br(t_vniz, t_schet, "b21__mixkit_43033", 1.0, fin=True, fout=True)
t_polis = T("а полис", t_schet)
sh(G.Quote(t_schet, T("причем неважно", t_schet) - 0.05, ["Счёт —", "сотни тысяч ₽"], seq(T("счет", t_schet), "счет сотни тысяч"),
           bold=["сотни", "тысяч", "₽"], x=1180, y=320, size=58), (1100, 250, 1900, 520))
t_tys = T("тысяча в год", t_polis)
br(t_polis, t_tys, "b22__mixkit_241", 2.0, fin=True, fout=True)
t_chest = T("тут честно", t_tys)
sh(G.List(t_tys, t_chest - 0.05, "сравните", [("Полис — от 1 266 ₽ в год", t_tys, None, False),
                                               ("Залив — сотни тысяч за день", T("против", t_tys), None, True)],
          x=1160, y=300, size=38, check=False), (1090, 220, 1900, 480))
t_dr = T("друзья", t_chest)
sh(G.List(t_chest, t_dr - 0.05, "проверка правилом",
          [(RULE[0], t_chest + 0.3, None, False), (RULE[1], T("каждый месяц", t_chest), T("ничего не экономит", t_chest), False),
           (RULE[2], T("по риску", t_chest), None, True)], x=1180, y=300, size=38), (1100, 220, 1900, 560))

# ================= БАЙТ =================
t_my = T("а мы продолжаем", t_dr)
sh(G.TGCard(T("в телеграме", t_dr) - 0.3, t_my, os.path.join(ROOT, "assets/vanya_tg_avatar.png"), **{k: v for k, v in G.TG_DEFAULT.items() if k != "avatar"},
            link_t=T("ссылка в описании", t_dr), x=1200, y=140), (1120, 90, 1900, 760))

# ================= ПУНКТ 5 — ВЕЩИ =================
t_p5 = T("пятый пункт", t_my)
t_ve = T("вещи которыми", t_p5)
ed.add(G.Chapter(t_p5, t_ve + 1.6, 5, 7, "Вещи на каждый день", NAMES))
t_teor = T("теория сапог", t_ve)
sh(G.Card(T("здесь есть идея", t_ve), t_teor + 1.2, "Терри Пратчетт", [("«Теория сапог»", t_teor, True)], x=1220, y=300, w=560),
   (1140, 240, 1900, 480))
t_chel = T("человек с деньгами", t_teor)
t_chel2 = T("человек без денег", t_chel)
br(t_chel, t_chel2, "b23__mixkit_2753", 1.0, fin=True)
t_cherez = T("через 10 лет", t_chel2)
br(t_chel2, t_cherez, "b24__mixkit_18312", 2.0)
t_perev = T("переведем", t_cherez)
br(T("и все это время", t_cherez), t_perev, "b24__mixkit_4331", 2.0, fout=True)
t_lub = T("любопытно", t_perev)
sh(G.List(T("нормальные", t_perev), t_lub - 0.05, "условно, за 5 зим",
          [("Хорошие: 15 000 ₽ на 5 зим", T("нормальные", t_perev), None, False),
           ("Дешёвые: 4 000 ₽ × 5 = 20 000 ₽", T("дешёвые", t_perev), None, False),
           ("Переплата — и мокрые ноги", T("и это еще", t_perev), None, True)], x=1140, y=300, size=36, check=False),
   (1070, 220, 1900, 540))
br(PATCHES[0][0] - 0.25, PATCHES[0][1] + 0.15, "b23__mixkit_3340", 2.0, fin=True, fout=True)   # под вставкой «четыре тысячи»
t_zhal = T("жалеют не потому", t_lub)
sh(G.Counter(T("выберу", t_lub) - 0.1, t_zhal - 0.05, 0, 24, caption="жалеют об одежде и обуви", label="покупки по кредитке · Выберу.ру",
             x=1200, y=250, roll=0.8, suffix=" %"), (1120, 180, 1900, 520))
t_prs = T("правило простое", t_zhal)
t_ob = T("обувь", t_prs)
t_aton = T("а на том", t_ob)
br(T("сковородка", t_ob) - 0.2, t_aton, "b25__mixkit_3806", 2.0, fin=True, fout=True)
sh(G.Quote(t_prs, t_ob - 0.05, ["Чаще пользуетесь —", "меньше экономьте"], seq(T("чем чаще", t_prs), "чем чаще пользуетесь тем меньше экономите"),
           bold=["меньше", "экономьте"], x=1130, y=320, size=54), (1060, 250, 1900, 520))
t_ish = T("ищите отзывы", t_aton)
t_tri5 = T("три условия", t_ish)
sh(G.List(T("и оговорка", t_aton), t_ish - 0.05, "оговорка", [("Дорого ≠ надолго", T("дорого", t_aton), None, True),
                                                              ("Платим за качество, не за логотип", T("платим", t_aton), None, False)],
          x=1150, y=300, size=38, check=False), (1080, 220, 1900, 480))
br(t_ish, t_tri5, "b26__mixkit_41165", 2.0, fin=True, fout=True)
t_p6 = T("шестой пункт", t_tri5)
rule_check(t_tri5, [T("годами", t_tri5), T("деньги", t_tri5), T("риск", t_tri5)], t_p6 - 0.05)

# ================= ПУНКТ 6 — НАВЫК =================
t_nav = T("навык за который", t_p6)
ed.add(G.Chapter(t_p6, t_nav + 1.4, 6, 7, "Навык, за который платят", NAMES))
t_30 = T("30", t_nav)
t_poch = T("почему так", t_30)
sh(G.Counter(t_30 - 0.1, t_poch - 0.05, 0, 30, caption="жалеют о кредитах на курсы", label="SuperJob", x=1200, y=250, roll=0.8,
             suffix=" %", color=G.RED), (1120, 180, 1900, 520))
t_prof = T("профессия с нуля", t_poch)
br(T("потому что курс", t_poch), t_prof, "b27__mixkit_4761", 1.0, fin=True, fout=True)
t_apot = T("а потом выясняется", t_prof)
sh(G.Quote(t_prof, t_apot - 0.05, ["«С нуля за 3 месяца —", "от 200 000 ₽»"], seq(t_prof, "профессия с нуля за 3 месяца зарплата от 200"),
           bold=["200 000 ₽»"], x=1120, y=320, size=52), (1060, 250, 1900, 520))
t_poet = T("поэтому учиться", t_apot)
br(t_apot, t_poet, "b28__mixkit_52197", 2.0, fin=True, fout=True)
t_sh1 = T("шаг первый", t_poet)
t_sh2 = T("шаг второй", t_sh1)
t_sh3 = T("шаг третий", t_sh2)
t_okup = T("прикинем окупаемость", t_sh3)
br(T("откройте вакансии", t_sh1), t_sh2, "b29__mixkit_39854", 1.0, fin=True, fout=True)
sh(G.List(t_sh1, t_okup - 0.05, "по шагам", [("Вакансии на ступень выше", t_sh1, None, False), ("Найти 1–2 недостающих умения", t_sh2, None, False),
                                              ("Платить своими, не в кредит", t_sh3, None, True)], x=1150, y=300, size=38),
   (1080, 220, 1900, 540))
t_kurs = T("курс за 30", t_okup)
sh(G.Counter(T("прибавка", t_okup), t_kurs - 0.05, 0, 120000, caption="прибавка 10 000 ₽ × 12 месяцев", label="каждый год", x=1160, y=250,
             roll=1.0, suffix=" ₽"), (1090, 180, 1900, 520))
t_pr6 = T("по правилу", t_kurs)
br(t_kurs, t_pr6, "b30__mixkit_30005", 2.0, fin=True, fout=True)
t_p7 = T("и седьмой пункт", t_pr6)
rule_check(t_pr6, [T("годами", t_pr6), T("каждый месяц", t_pr6), T("риск", t_pr6)], t_p7 - 0.05)

# ================= ПУНКТ 7 — ИИС =================
t_iis = T("индивидуальный", t_p7)
ed.add(G.Chapter(t_p7, t_iis + 1.0, 7, 7, "ИИС-3", NAMES))
sh(G.List(T("для тех", t_p7), t_iis - 0.05, "для тех, у кого уже", [("Есть подушка", T("подушка", t_p7)), ("Нет кредитки", T("нет кредитки", t_p7)),
                                                                     ("Официальная зарплата", T("официальная", t_p7))], x=1200, y=300, size=38),
   (1120, 220, 1900, 540))
t_zv = T("звучит сложно", t_iis)
t_vy = T("вы кладете", t_zv)
t_nalog = T("это налоговый", t_vy)
br(t_vy, t_nalog, "b32__mixkit_50130", 2.0, fin=True, fout=True)
t_sp = T("с первыми деньгами", t_nalog)
sh(G.Counter(T("400", t_nalog) - 0.1, t_sp - 0.05, 0, 52000, caption="вычет в год, максимум", label="13 % с 400 000 ₽", x=1160, y=250,
             roll=0.9, suffix=" ₽"), (1090, 180, 1900, 520))
t_eto = T("это еще до того", t_sp)
ed.add(G.BankCard(T("положили", t_sp), t_eto + 1.2, 13000, "вычет со 100 000 ₽", T("вернули", t_sp), x=560, y=690, bank="ИИС-3 · ВЫЧЕТ"))
t_ina = T("и на счете", t_eto)
t_podv = T("теперь подвох", t_ina)
br(T("можно держать", t_ina), t_podv, "b33__mixkit_4811", 1.0, fin=True, fout=True)
t_pet = T("поэтому иис", t_podv)
sh(G.Card(T("деньги на этом", t_podv), t_pet + 1.5, "подвох", [("Держать минимум 5 лет", T("минимум", t_podv)), ("Иначе вычет вернуть", T("иначе", t_podv), True)],
          x=1200, y=280, w=600), (1120, 220, 1900, 520))
t_bro = T("а если", t_pet)
t_det = T("и деталь", t_bro)
br(t_bro, T("с этого года", t_bro), "b34__mixkit_308", 2.0, fin=True, fout=True)
sh(G.Card(T("с этого года", t_bro), t_det - 0.05, "ИИС-3 застрахован", [("До 1,4 млн ₽ — при банкротстве брокера", T("застрахованы", t_bro), True)],
          x=1100, y=300, w=800), (1040, 240, 1900, 480))
t_pr7 = T("по правилу", t_det)
sh(G.List(T("5 лет", t_det), t_pr7 - 0.05, "минимальный срок", [("Счёт открыт в 2024–2026 — 5 лет", T("5 лет", t_det), None, False),
                                                                 ("С 2027 — 6 лет", T("с 27", t_det), None, False),
                                                                 ("Дальше — до 10 лет", T("до 10", t_det), None, True)],
          x=1130, y=300, size=36, check=False), (1060, 220, 1900, 540))
t_tq = T("теперь третий вопрос", t_pr7)
rule_check(t_pr7, [T("годами", t_pr7), T("деньги", t_pr7), T("зависит", t_pr7)], t_tq - 0.05)

# ================= О ЧЁМ ЖАЛЕЮТ =================
t_vyb = T("выберу", t_tq)
sh(G.Quote(t_tq, t_vyb - 0.05, ["О чём потом", "жалеют"], seq(T("что почти", t_tq), "что почти все покупают первым делом и о чем потом жалеет"),
           bold=["жалеют"], x=1200, y=320, size=62), (1120, 250, 1900, 520))
t_38 = T("38", t_vyb)
t_27 = T("27", t_38)
t_gl = T("а главной", t_27)
sh(G.Counter(t_38 - 0.1, t_27 - 0.05, 0, 38, caption="пожалели о крупной покупке", label="Выберу.ру · 2025", x=1200, y=250, roll=0.8,
             suffix=" %"), (1120, 180, 1900, 520))
br(t_27, t_gl, "b36__mixkit_4368", 2.0, fin=True)
t_pokr = T("по кредиткам", t_gl)
br(t_gl, t_pokr, "b35__mixkit_992", 1.0)
t_pom = T("помните телевизор", t_pokr)
br(t_pokr, t_pom, "b35__mixkit_4437", 3.0)
t_iot = T("и отпуск", t_pom)
br(t_pom, t_iot, "b04__mixkit_26092", 4.0)
t_zam = T("заметьте", t_iot)
br(t_iot, t_zam, "b06__mixkit_4642", 6.0, fout=True)
t_o = T("о скучных", t_zam)
sh(G.List(t_zam, t_o + 2.0, "в списке сожалений нет", [("Подушки", T("подушки", t_zam)), ("Зубов", T("зубов", t_zam)), ("Страховки", T("страховки", t_zam))],
          x=1240, y=300, size=40), (1160, 220, 1900, 540))
t_otk = T("отсюда проверка", t_o)
t_xot = T("хотелки можно", t_otk)
sh(G.List(T("прослушать", t_otk), t_xot - 0.05, "перед покупкой — 3 вопроса",
          [("Прослужит годами?", T("прослушать", t_otk)), ("Сэкономит время или деньги?", T("сэкономить", t_otk)), ("Снизит риск?", T("снизить", t_otk))],
          x=1140, y=300, size=38), (1060, 220, 1900, 540))
t_itak = T("итак 7 вещей", t_xot)
sh(G.Quote(t_xot, t_itak - 0.05, ["Хотелки можно —", "не первыми и не в кредит"], seq(t_xot, "хотелки можно просто не первыми и не в кредит"),
           bold=["кредит"], x=1100, y=320, size=52), (1040, 250, 1900, 520))

# ================= ФИНАЛ =================
t_ni = T("ни одна из них", t_itak)
sh(G.List(t_itak + 0.5, t_ni - 0.05, "7 вещей на первые деньги",
          [("Запас на 3 месяца", T("запас на 3", t_itak)), ("Ноль дорогих долгов", T("0 дорогих", t_itak)), ("Зубы", T("зубы", t_itak)),
           ("Страховка квартиры", T("страховка", t_itak)), ("Вещи на каждый день", T("вещи которыми", t_itak)),
           ("Навык, за который платят", T("навык", t_itak)), ("ИИС — в последнюю очередь", T("и иис", t_itak))],
          x=1160, y=170, size=34, gap=58), (1090, 100, 1900, 600))
br(PATCHES[1][0] - 0.6, PATCHES[1][1] + 0.1, "b39__mixkit_18263", 1.0, fin=True, fout=True)   # под вставкой «исчезать»
t_nap = T("напишите", t_ni)
t_na = T("на этом все", t_nap)
br(t_nap, T("подушка", t_nap), "b40__mixkit_1781", 1.0, fin=True, fout=True)
sh(G.Card(T("подушка", t_nap), t_na - 0.05, "что из 7 у вас уже есть?",
          [("Подушка", T("подушка", t_nap)), ("Ноль долгов", T("0 долгов", t_nap)), ("Вылеченные зубы", T("вылеченные", t_nap)),
           ("Страховка", T("страховка", t_nap)), ("Пока ничего", T("пока ничего", t_nap), True)], x=1220, y=170, w=560),
   (1140, 110, 1900, 700))

# ================= СБОРКА ПЛАНА: ведущий в промежутках, ракурсы чередуются по фразам =================
B.sort()
for i in range(1, len(B)):
    assert B[i][0] >= B[i - 1][1] - 0.01, f"инсерты перекрываются: {B[i-1][2]} / {B[i][2]}"
for a, b in PATCHES:
    assert any(x[0] <= a + 0.05 and x[1] >= b - 0.05 for x in B), f"вставка {a}–{b} не закрыта инсертом"

SENT = sorted(x[1] for i, x in enumerate(WL) if i and re.search(r"[.?!…]$", WL[i - 1][3]))
ang = ["wide", "close"]
k = 0


def host_span(t0, t1):
    global k
    if t1 - t0 < 0.05:
        return
    cuts = [s for s in SENT if t0 + 2.2 < s < t1 - 1.6]
    pts, last = [t0], t0
    for s in cuts:
        if s - last >= 3.0:
            pts.append(s)
            last = s
    pts.append(t1)
    for a, b in zip(pts, pts[1:]):
        ed.host(a, b, ang[k % 2])
        k += 1


cur = 0.0
for (a, b, clip, src, fi, fo) in B:
    host_span(cur, a)
    ed.broll(a, b, clip, src_in=src, flash_in=fi, flash_out=fo)
    cur = b
host_span(cur, END)

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "sheet":
        step = float(sys.argv[3]) if len(sys.argv) > 3 else 6.0
        ts = [round(1.0 + i * step, 2) for i in range(int((END - 1) / step))]
        ed.sheet(ts, sys.argv[2], cols=6, tw=320)
    elif cmd == "still":
        ed.still(float(sys.argv[2]), sys.argv[3])
    elif cmd == "render":
        ed.render(sys.argv[2], t_end=float(sys.argv[3]) if len(sys.argv) > 3 else None)
    elif cmd == "plan":
        print(f"инсертов {len(B)}, оверлеев {len(ed.ovs)}, ведущий {sum(1 for s in ed.segs if s[0] == 'host')} кусков, длина {END:.1f}")
