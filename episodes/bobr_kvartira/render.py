"""Монтаж «Вы НИКОГДА не купите квартиру, и вот почему» — по эталону v3 (pipeline/gstyle.py).

python3 episodes/bobr_kvartira/render.py plan | sheet out.jpg [шаг] | still 12.5 out.jpg | render out.mp4 [t_end]
HEYGEN — видео ведущего в шкале записи голоса (две части HeyGen склеены в паузе 456,9 с; до прихода HeyGen —
заглушка из фото + голоса). Разметка слов — words.json (шкала записи). CLIPS — клипы из ветки media/broll-*.
"""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from pipeline import gstyle as G  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
HEY = os.environ.get("HEYGEN", "/home/claude/mk/placeholder.mp4")
CL = os.environ.get("CLIPS", "/home/claude/mk/br/samples/broll/bobr_kvartira/clips")
JOIN = 456.9          # стык двух частей HeyGen — обязательно под инсертом

ed = G.Edit(HEY, HEY, words=os.path.join(HERE, "words.json"), face=(0.5, 0.27))
END = ed.dur
# постоянная подпись внизу на весь ролик (владелец 08.12.2026: «как у конкурента прям» — чёрная полоса, жёлтым только «ЗАКРЫТЫЙ КЛУБ»)
ed.footer = G.footer_img([("В ОПИСАНИИ ССЫЛКА НА ", G.FOOTER_WHITE), ("ЗАКРЫТЫЙ КЛУБ", G.FOOTER_YELLOW)])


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
    if clip:
        B.append((t0, t1, c(clip), src, fin, fout))


def sh(ov, box):
    ov.shade = box
    ed.add(ov)
    return ov


PICK = {"k02": ["k02__mixkit_254"], "k03": ["k03__mixkit_41865"], "k06": ["k06__mixkit_4339"], "k07": ["k07__mixkit_41190"], "k08": ["k08__mixkit_4809", "k08__mixkit_18302"], "k09": ["k09__mixkit_28321"], "k10": ["k10__mixkit_4764"], "k11": ["k11__mixkit_608"], "k12": ["k12__mixkit_2034"], "k13": ["k13__mixkit_241"], "k14": ["k14__mixkit_18296"], "k16": ["k16__mixkit_39767"], "k17": ["k17__mixkit_2010"], "k18": ["k18__mixkit_4010"], "k19": ["k19__mixkit_25595"], "k20": ["k20__mixkit_28893"], "k21": ["k21__mixkit_12118"], "k22": ["k22__mixkit_18249"], "k23": ["k23__mixkit_18305"], "k24": ["k24__mixkit_40176"], "k26": ["k26__mixkit_42665"], "k27": ["k27__mixkit_18307"], "k29": ["k29__mixkit_3112"], "k30": ["k30__mixkit_4915"], "k31": ["k31__mixkit_41174"], "k32": ["k32__mixkit_4854"], "k33": ["k33__mixkit_30016"], "k34": ["k34__mixkit_42664"], "k35": ["k35__mixkit_939"], "k36": ["k36__mixkit_4029"]}   # id фразы → клипы (выбраны по листам samples/broll/bobr_kvartira)


def P(k, i=0):
    v = [x for x in PICK.get(k, []) if os.path.exists(c(x))]   # не скачанные (нет на стоке под этот запрос) — пропускаем
    if not v:
        return None
    return v[i % len(v)]


REASONS = ["Зарплата", "Копить", "Ипотека", "Льготы", "Стройка"]
MISTAKES = ["Паника", "«Аренда — зло»", "Деньги на карте"]
STEPS = ["Цель — взнос", "Копить с %", "Ловить окно", "Доход"]


def third(t0, t1, pay, inc, verdict, t_pay, t_inc, t_v, label="правило трети"):
    """Повторяющийся виджет «правило трети»: платёж против дохода и вердикт."""
    sh(G.List(t0, t1, label, [(f"Платёж — {pay}", t_pay, None, False), (f"Доход — {inc}", t_inc, None, False),
                              (verdict, t_v, None, True)], x=1160, y=300, size=38, check=False), (1090, 220, 1900, 540))


# ================= ХУК =================
t_104 = T("104 тысячи")
t_znaete = T("знаете", t_104)
sh(G.Counter(t_104 - 0.1, t_znaete + 0.3, 0, 104000, caption="платёж по ипотеке каждый месяц", label="банку", x=1150, y=250,
             roll=1.0, suffix=" ₽"), (1080, 180, 1900, 520))
t_tys = T("тысяча рублей", t_znaete)
t_vse = T("все остальное", t_tys)
t_vot = T("вот поэтому", t_vse)
sh(G.Counter(t_tys - 0.05, t_vot - 0.05, 0, 1000, caption="идёт на саму квартиру", label="из 104 000 ₽", x=1200, y=250,
             roll=0.6, suffix=" ₽", after=None), (1120, 180, 1900, 520))
sh(G.Card(t_vse, t_vot - 0.05, "остальное", [("Проценты банку", T("проценты", t_vse), True)], x=1220, y=600, w=520),
   (1140, 560, 1900, 760))
t_kofe = T("на кофе", t_vot)
t_prav = T("правила игры", t_kofe)
br(T("никогда не купите", t_vot), t_kofe - 0.6, P("k02"), 1.0, fin=True)
br(t_kofe - 0.6, t_prav, P("k03"), 1.0, fout=True)
t_v = T("в этом ролике", t_prav)
sh(G.Quote(t_prav, t_v - 0.05, ["Правила игры", "поменялись"], seq(t_prav, "правила игры за последние пять лет поменялись"),
           bold=["поменялись"], x=1180, y=330, size=60), (1100, 260, 1900, 520))
t_1, t_2, t_3 = T("первый", t_v), T("второй", t_v), T("и третий", t_v)
t_pr = T("проверять все", t_3)
sh(G.List(T("три вопроса", t_v), t_pr - 0.1, "3 вопроса",
          [("Почему квартира недоступна", t_1, None, False), ("Где теряют больше всего", t_2, None, False),
           ("«Никогда» → «через 5 лет»", t_3, None, True)], x=1150, y=290, size=36, check=False), (1080, 210, 1900, 520))
t_kv = T("квартира вам по карману", t_pr)
t_ne = T("не половина", t_kv)
t_sraz = T("и сразу проверим", t_ne)
sh(G.Quote(t_kv, t_sraz - 0.05, ["Платёж ≤ ⅓", "дохода"], seq(T("платеж", t_kv), "платеж за нее не больше трети дохода"),
           bold=["⅓", "дохода"], x=1200, y=320, size=66), (1120, 250, 1900, 520))
t_8 = T("8 миллионов", t_sraz)
t_tip = T("а типичная", t_8)
t_pol = T("полторы", t_tip)
third(t_sraz, T("друзья", t_pol) - 0.1, "104 000 ₽", "66 000 ₽", "Не треть — полторы зарплаты", T("те самые", t_sraz), t_tip, t_pol)
br(T("среднюю квартиру", t_sraz), t_8 + 1.0, P("k06"), 1.0, fin=True, fout=True)

# ================= БАЙТ 1 =================
t_dr = T("друзья", t_pol)
t_my = T("а мы начинаем", t_dr)
sh(G.TGCard(T("в телеграм", t_dr) - 0.3 if True else t_dr, t_my, os.path.join(ROOT, "assets/vanya_tg_avatar.png"),
            **{k: v for k, v in G.TG_DEFAULT.items() if k != "avatar"}, link_t=T("ссылка в описании", t_dr), x=1200, y=140),
   (1120, 90, 1900, 760))

# ================= ПРИЧИНА 1 — СРЕДНЯЯ ЗАРПЛАТА =================
t_ros = T("рассад пишет", t_my)
ed.add(G.Chapter(T("и с цифры", t_my), t_ros + 0.9, 1, 5, "Средняя зарплата — не ваша", REASONS, prefix="Причина"))
t_113 = T("113 тысяч", t_ros)
t_mn = T("и многие", t_113)
sh(G.Counter(t_113 - 0.1, t_mn + 0.8, 0, 113000, caption="средняя зарплата в России", label="Росстат", x=1150, y=250, roll=0.9,
             suffix=" ₽"), (1080, 180, 1900, 520))
br(T("значит со мной", t_mn), T("с вами все так", t_mn), P("k07"), 1.0, fin=True, fout=True)
t_dir = T("директор и продавщица", t_mn)
t_skl = T("складывают", t_dir)
t_dno = T("директору нормально", t_skl)
br(t_dir, t_skl, P("k08", 0), 1.0, fin=True)
br(t_skl, t_dno, P("k08", 1), 2.0, fout=True)
t_chest = T("честнее", t_dno)
sh(G.List(t_dno, t_chest - 0.05, "средняя", [("Директору — нормально", t_dno, None, False),
                                            ("Продавщице — обидно", T("продавщице обидно", t_dno), None, True)],
          x=1180, y=300, size=40, check=False), (1100, 220, 1900, 480))
t_659 = T("65 900", t_chest)
t_pochti = T("почти на 50", t_659)
sh(G.Card(t_chest, t_659 - 0.1, "медианная зарплата", [("Половина получает больше", T("больше которой", t_chest)),
                                                      ("половина — меньше", T("а меньше", t_chest), True)], x=1180, y=280, w=620),
   (1100, 220, 1900, 520))
t_vot1 = T("и вот от этой", t_pochti)
sh(G.Counter(t_659 - 0.1, t_vot1 - 0.05, 0, 65900, caption="медианная зарплата", label="банковские данные · 2026", x=1150,
             y=250, roll=0.9, suffix=" ₽", after=None), (1080, 180, 1900, 520))
sh(G.List(t_pochti, T("аналитики", t_vot1) - 0.1, "разница", [("Средняя — 113 000 ₽", t_pochti, None, False),
                                                             ("Медианная — 65 900 ₽", t_pochti + 0.6, None, True),
                                                             ("Считаем от медианной", t_vot1, None, False)],
          x=1160, y=300, size=38, check=False), (1090, 220, 1900, 540))

# ================= ПРИЧИНА 2 — КОПИТЬ ДЕСЯТИЛЕТИЯ =================
t_an = T("аналитики", t_vot1)
t_mir = T("мира квартир", t_an)
ed.add(G.Chapter(t_an - 0.2, t_mir + 1.2, 2, 5, "Копить — десятилетия", REASONS, prefix="Причина"))
t_6 = T("больше 6 лет", t_mir)
t_zv = T("звучит терпимо", t_6)
sh(G.Counter(t_6 - 0.1, t_zv + 0.8, 0, 6, caption="лет копить на квартиру со средней зарплаты", label="«Мир квартир» · 2026",
             x=1150, y=250, roll=0.7, suffix="+ лет"), (1080, 180, 1900, 520))
t_eto = T("это если откладывать", t_zv)
t_vzh = T("в жизни нормально", t_eto)
sh(G.List(t_eto, t_vzh - 0.05, "мелкий шрифт", [("Откладывать всю зарплату", t_eto, None, False),
                                              ("Не есть", T("не есть", t_eto), None, False),
                                              ("Не платить за свет", T("не платить", t_eto), None, False),
                                              ("Не ездить на работу", T("не ездить", t_eto), None, True)],
          x=1180, y=270, size=38, check=False), (1100, 190, 1900, 560))
br(T("не есть", t_eto) - 0.05, T("не платить", t_eto) - 0.05, P("k09"), 1.0, fin=True, fout=True)
t_22 = T("22 тысячи", t_vzh)
t_del = T("делим", t_22)
t_31 = T("31 год", t_del)
sh(G.List(T("процентов 20", t_vzh), t_del - 0.05, "реально откладывать", [("20 % зарплаты", T("процентов 20", t_vzh), None, False),
                                                                        ("= 22 000 ₽ в месяц", t_22, None, True)],
          x=1180, y=300, size=40, check=False), (1100, 220, 1900, 480))
t_nach = T("начали", t_31 + 1.0)
sh(G.Counter(t_31 - 0.1, t_nach + 0.6, 0, 31, caption="год копить: 8,3 млн ₽ ÷ 22 000 ₽", label="квартира целиком", x=1150, y=250,
             roll=0.9, suffix=" год", color=G.RED), (1080, 180, 1900, 520))
t_i = T("и это если", t_nach)
br(t_nach + 0.4, t_i, P("k10"), 1.0, fin=True, fout=True)
t_kst = T("кстати", t_i)
t_zar = T("зарплаты за это", t_kst)
sh(G.List(t_kst, t_zar - 0.05, "срок накопления", [("2019 — меньше 6 лет", T("7 лет назад", t_kst), None, False),
                                                 ("2026 — больше 6 лет", T("меньше 6", t_kst), None, True)],
          x=1180, y=300, size=40, check=False), (1100, 220, 1900, 480))
t_msk = T("а если в москве", t_zar)
br(T("но квартиры убежали", t_zar), t_msk, P("k11"), 1.0, fin=True, fout=True)
t_900 = T("900 тысяч", t_msk)
t_442 = T("442", t_900)
t_40 = T("40", t_442)
t_ich = T("и средний чек", t_40)
t_lad = T("ладно", t_ich)
br(t_msk, t_900 - 0.3, P("k12"), 1.0, fin=True, fout=True)
sh(G.Counter(t_900 - 0.3, t_442 - 0.05, 0, 907000, caption="средний метр в новостройках Москвы", label="октябрь 2026", x=1130,
             y=250, roll=0.9, suffix=" ₽/м²"), (1060, 180, 1900, 520))
sh(G.List(t_442, t_lad - 0.05, "Москва, комфорт-класс", [("442 000 ₽ за м²", t_442, None, False),
                                                        ("40 м² — почти 18 млн ₽", t_40, None, True),
                                                        ("Чек покупки за 5 лет — больше чем вдвое", t_ich, None, False)],
          x=1150, y=300, size=38, check=False), (1080, 220, 1900, 540))

# ================= ПРИЧИНА 3 — ИПОТЕКА =================
t_vse3 = T("все берут ипотеку", t_lad)
ed.add(G.Chapter(t_lad, t_vse3 + 1.2, 3, 5, "Ипотека — почти одни проценты", REASONS, prefix="Причина"))
t_187 = T("18 7", t_vse3)
t_ber = T("берем ту же", t_187)
sh(G.Counter(t_187 - 0.2, t_ber - 0.05, 0, 18.7, caption="средняя ставка по обычной ипотеке", label="2026", x=1180, y=250,
             roll=0.8, suffix=" %"), (1100, 180, 1900, 520))
t_vz = T("первый взнос", t_ber)
t_osn = T("основной кредит", t_vz)
t_plat = T("платеж 104", t_osn)
t_ate = T("а теперь та самая", t_plat)
sh(G.List(t_ber, t_ate - 0.05, "считаем", [("Квартира — 8,3 млн ₽", t_ber, None, False),
                                          ("Взнос 20 % — 1,66 млн ₽", t_vz, None, False),
                                          ("Кредит на 25 лет", t_osn, None, False),
                                          ("Платёж — 104 500 ₽/мес", t_plat, None, True)],
          x=1150, y=270, size=38, check=False), (1080, 190, 1900, 560))
br(t_osn - 0.2, t_plat - 0.05, P("k13"), 1.0, fin=True, fout=True)
t_iz = T("из первого платежа", t_ate)
t_103 = T("103 500", t_iz)
t_nas = T("на саму квартиру", t_103)
t_vy = T("вы год за годом", t_nas)
sh(G.List(t_iz, t_vy - 0.05, "первый платёж — 104 500 ₽", [("Проценты — 103 500 ₽", t_103, None, False),
                                                           ("Квартира — около 1 000 ₽", t_nas, None, True)],
          x=1150, y=300, size=40, check=False), (1080, 220, 1900, 480))
t_za25 = T("за 25 лет", t_vy)
br(t_vy, t_za25 - 0.05, P("k14"), 1.0, fin=True, fout=True)
t_prov = T("проверка", t_za25)
sh(G.Counter(T("31 миллион", t_za25) - 0.1, t_prov - 0.05, 0, 31.3, caption="отдадите банку за 25 лет", label="квартира стоит 8,3",
             x=1150, y=250, roll=0.9, suffix=" млн ₽", color=G.RED), (1080, 180, 1900, 520))
t_350 = T("350", t_prov)
t_poch = T("почему так дорого", t_350)
third(t_prov, t_poch - 0.05, "104 500 ₽", "нужен 350 000 ₽", "Это доход очень немногих", t_prov + 0.3, t_350,
      T("это доход", t_350))
t_14 = T("14", t_poch)
t_bank = T("банк сам", t_14)
sh(G.Counter(t_14 - 0.1, t_bank + 1.2, 0, 14, caption="ключевая ставка ЦБ", label="Банк России · декабрь 2026", x=1180, y=250,
             roll=0.7, suffix=" %"), (1100, 180, 1900, 520))
br(T("ставка по ипотеке привязана", t_poch), t_14 - 0.1, P("k15"), 1.0, fin=True, fout=True)

# ================= ПРИЧИНА 4 — ЛЬГОТЫ =================
t_sem = T("семейная ипотека", t_bank)
t_byla = T("была", t_sem)
ed.add(G.Chapter(t_byla + 0.4, t_byla + 2.2, 4, 5, "Льготы сузились", REASONS, prefix="Причина"))
sh(G.Quote(t_sem - 0.6, t_byla + 0.35, ["Семейная —", "под 6 %?"], seq(T("семейная", t_sem - 1), "семейная ипотека под 6"),
           bold=["6", "%?"], x=1200, y=320, size=60), (1120, 250, 1900, 520))
t_s1 = T("с одним ребенком", t_byla)
t_2p = T("2", t_s1)
t_plus = T("плюс с февраля", t_2p)
t_12 = T("12 на тот же", t_plus)
sh(G.List(t_s1, t_12 - 0.05, "семейная ипотека с октября", [("1 ребёнок — 12 %", t_s1, None, False),
                                                            ("5+ детей — 2 %", t_2p, None, False),
                                                            ("Одна льготная на семью", t_plus, None, True)],
          x=1150, y=300, size=38, check=False), (1080, 220, 1900, 540))
br(T("зависит от числа детей", t_byla), t_s1 - 0.05, P("k16"), 1.0, fin=True, fout=True)
t_luch = T("лучше чем", t_12)
t_5p = T("и пятая причина", t_luch)
third(t_12, t_5p - 0.05, "≈ 70 000 ₽", "66 000 ₽", "Всё ещё мимо", t_12 + 0.3, T("66", t_luch), T("мимо", t_luch))

# ================= ПРИЧИНА 5 — СТРОЯТ МЕНЬШЕ =================
t_str = T("строить стали меньше", t_5p)
ed.add(G.Chapter(t_5p, t_str + 0.3, 5, 5, "Квартир будет меньше", REASONS, prefix="Причина"))
t_20 = T("20", t_str)
t_akog = T("а когда новых", t_20)
br(t_str + 0.3, t_20 - 0.3, P("k17"), 1.0, fin=True, fout=True)
sh(G.Counter(t_20 - 0.3, t_akog - 0.05, 0, 20, caption="может упасть ввод жилья в 2026", label="оценки", x=1180, y=250,
             roll=0.8, suffix=" %", color=G.RED), (1100, 180, 1900, 520))
t_dazhe = T("даже сейчас", t_akog)
sh(G.Quote(t_akog, t_dazhe - 0.05, ["Цены вниз", "не идут"], seq(T("цены вниз", t_akog), "цены вниз не идут"),
           bold=["не", "идут"], x=1200, y=330, size=62), (1120, 260, 1900, 520))
t_61 = T("61", t_dazhe)
t_zastr = T("застройщики так", t_61)
sh(G.Counter(t_61 - 0.1, t_zastr - 0.05, 0, 61, caption="город из 70 — метр подорожал в III квартале", label="новостройки · 2026",
             x=1180, y=250, roll=0.8, suffix=""), (1100, 180, 1900, 520))
t_vv = T("вот вам 5 причин", t_zastr)
br(t_zastr, t_vv - 0.05, P("k18"), 1.0, fin=True, fout=True)
t_dr2 = T("друзья", t_vv)
sh(G.List(t_vv, t_dr2 - 0.1, "5 причин", [("Зарплата ниже, чем в новостях", T("зарплата ниже", t_vv)), ("Копить — десятилетия", T("копить", t_vv)),
                                         ("Ипотека — почти одни проценты", T("ипотека", t_vv)), ("Льготы сузились", T("льготы", t_vv)),
                                         ("Квартир будет меньше", T("квартир", t_vv)), ("Ни одна — не про лень", T("ни одна", t_vv), None, True)],
          x=1140, y=200, size=36, gap=60), (1070, 130, 1900, 620))

# ================= БАЙТ 2 =================
t_dal = T("и дальше три ошибки", t_dr2)
sh(G.TGCard(T("в телеграм", t_dr2) - 0.3, t_dal - 0.3, os.path.join(ROOT, "assets/vanya_tg_avatar.png"),
            **{k: v for k, v in G.TG_DEFAULT.items() if k != "avatar"}, link_t=T("ссылка в описании", t_dr2), x=1200, y=140),
   (1120, 90, 1900, 760))

# ================= ОШИБКА 1 — ПАНИКА =================
t_e1 = T("первая ошибка", t_dal)
t_cr = T("цены растут", t_e1)
ed.add(G.Chapter(t_dal, t_cr - 0.05, 1, 3, "«Беру, пока не подорожало»", MISTAKES, prefix="Ошибка"))
t_ich1 = T("и человек берет", t_cr)
br(t_cr, t_ich1 + 0.2, P("k19"), 1.0, fin=True, fout=True)
t_pom = T("помните", t_ich1)
t_vot2 = T("вот это и есть", t_pom)
sh(G.List(t_ich1 + 0.2, t_pom - 0.05, "ипотека в панике", [("Ставка почти 19 %", T("19", t_ich1), None, False),
                                                           ("Максимальный срок", T("на максимальный", t_ich1), None, True)],
          x=1180, y=300, size=40, check=False), (1100, 220, 1900, 480))
t_tri = T("три лишние", t_vot2)
t_chs = T("честно скажу", t_tri)
sh(G.Quote(t_pom, t_chs - 0.05, ["31 млн ₽ за квартиру", "за 8,3 — цена паники"], seq(t_pom, "помните 31 миллион за квартиру стоимостью 8 вот это и есть цена паники"),
           bold=["паники"], x=1100, y=320, size=52), (1040, 250, 1900, 520))
t_nap = T("например", t_chs)
t_tut = T("тут арифметика", t_nap)
sh(G.Card(t_nap, t_tut - 0.05, "когда оправдано", [("Платёж ≤ ⅓ дохода", T("платеж реально", t_nap)),
                                                    ("Гасить досрочно", T("и вы точно", t_nap), True)], x=1200, y=280, w=600),
   (1120, 220, 1900, 520))
t_100 = T("100 тысяч", t_tut)
t_5l = T("5 лет платежей", t_100)
t_potomu = T("потому что", t_5l)
sh(G.Counter(t_100 - 0.1, t_5l - 0.05, 0, 100000, caption="досрочно в первый месяц", label="сокращают ипотеку на 5 лет", x=1150, y=250,
             roll=0.8, suffix=" ₽"), (1080, 180, 1900, 520))
sh(G.Quote(t_5l, t_potomu - 0.05, ["5 лет платежей —", "за одну сотню"], seq(t_5l, "5 лет платежей по 104 тысяч за одну сотню"),
           bold=["сотню"], x=1150, y=320, size=58), (1080, 250, 1900, 520))
t_no = T("но лишь бы успеть", t_potomu)
br(t_potomu, t_no - 0.05, P("k14", 1), 2.0, fin=True, fout=True)
t_eto2 = T("это кредит который", t_no)
t_gde = T("где работать", t_eto2)
t_e2 = T("вторая ошибка", t_gde)
br(t_eto2, t_gde - 0.05, P("k20"), 1.0, fin=True, fout=True)
sh(G.List(t_gde, t_e2 - 0.1, "25 лет кредит решает", [("Где работать", t_gde), ("Можно ли уволиться", T("можно ли уволиться", t_gde)),
                                                      ("Можно ли заболеть", T("можно ли заболеть", t_gde))],
          x=1200, y=300, size=40, check=False), (1120, 220, 1900, 520))

# ================= ОШИБКА 2 — АРЕНДА =================
t_sn = T("снимать это", t_e2)
ed.add(G.Chapter(t_e2, t_sn - 0.05, 2, 3, "«Аренда — выброшенные деньги»", MISTAKES, prefix="Ошибка"))
t_dav = T("давайте сравним", t_sn)
sh(G.Quote(t_sn, t_dav - 0.05, ["«Снимать — платить", "чужому дяде»"], seq(t_sn, "снимать это платить чужому дяде"),
           bold=["дяде»"], x=1150, y=320, size=58), (1080, 250, 1900, 520))
br(t_dav, T("средняя аренда", t_dav) + 0.4, P("k21"), 1.0, fin=True, fout=True)
t_267 = T("26 700", t_dav)
t_ap = T("а процент", t_267)
t_toe = T("то есть сейчас", t_ap)
sh(G.List(t_267 - 0.3, t_toe - 0.05, "первый месяц", [("Аренда однушки — 26 700 ₽", t_267, None, False),
                                                       ("Проценты банку — 103 500 ₽", T("103", t_ap), None, True)],
          x=1130, y=300, size=40, check=False), (1060, 220, 1900, 480))
t_prich = T("причем аренда", t_toe)
sh(G.Quote(t_toe, t_prich - 0.05, ["Банку — вчетверо", "больше, чем хозяину"], seq(T("чужому", t_toe), "чужому дяде в виде банка вы отдадите в четверо больше"),
           bold=["вчетверо"], x=1120, y=320, size=54), (1060, 250, 1900, 520))
t_ivy = T("и вы что из этого", t_prich)
sh(G.Counter(T("63", t_prich) - 0.1, t_ivy - 0.05, 0, 63, caption="города из 70 — аренда подешевела в октябре", label="2026",
             x=1180, y=250, roll=0.8, suffix=""), (1100, 180, 1900, 520))
t_77 = T("77 тысяч", t_ivy)
t_otk = T("откладывая", t_77)
t_ar = T("аренда это не позор", t_otk)
sh(G.List(T("если вы готовы", t_ivy), t_otk - 0.05, "вместо ипотеки", [("Банку — 104 000 ₽", T("104", t_ivy), None, False),
                                                                     ("Аренда — 27 000 ₽", T("27", t_ivy), None, False),
                                                                     ("Откладываем — 77 000 ₽", t_77, None, True)],
          x=1150, y=290, size=38, check=False), (1080, 210, 1900, 540))
sh(G.Counter(t_otk, t_ar - 0.05, 0, 20, caption="месяцев до взноса 1,66 млн ₽", label="77 000 ₽/мес под 13 %", x=1180, y=250,
             roll=0.9, suffix=" мес"), (1100, 180, 1900, 520))
t_seych = T("сейчас это способ", t_ar)
t_e3 = T("третья ошибка", t_seych)
br(t_ar, t_seych + 0.2, P("k22"), 1.0, fin=True, fout=True)
sh(G.Quote(t_seych + 0.2, t_e3 - 0.05, ["Аренда — способ", "подождать дешевле"], seq(t_seych, "сейчас это способ подождать дешевле"),
           bold=["дешевле"], x=1150, y=320, size=58), (1080, 250, 1900, 520))

# ================= ОШИБКА 3 — ДЕНЬГИ НА КАРТЕ =================
t_chel = T("человек решает", t_e3)
ed.add(G.Chapter(min(t_e3, JOIN - 0.5), t_chel, 3, 3, "«Подожду» — с деньгами на карте", MISTAKES, prefix="Ошибка"))
t_zh = T("ждать можно", t_chel)
br(t_chel, t_zh - 0.05, P("k23"), 1.0, fin=True, fout=True)
t_6p = T("6", t_zh)
t_den = T("деньги которые просто", t_6p)
t_zhn = T("ждать нужно так", t_den)
sh(G.Counter(t_6p - 0.1, t_zhn - 0.05, 0, 6.3, caption="инфляция с начала года", label="2026", x=1180, y=250, roll=0.8, suffix=" %",
             color=G.RED), (1100, 180, 1900, 520))
br(t_den, t_zhn - 0.05, P("k24"), 1.0, fin=True, fout=True)
t_sr = T("средняя максимальная", t_zhn)
t_13 = T("13", t_sr)
t_vk = T("комментариях", t_13)
sh(G.Counter(t_13 - 0.1, T("против", t_13) - 0.05, 0, 13, caption="средняя макс. ставка по вкладам", label="топ-10 банков · ноябрь 2026",
             x=1180, y=250, roll=0.8, suffix=" %"), (1100, 180, 1900, 520))
sh(G.List(T("против", t_13), t_vk - 0.1, "13 против 6", [("Вклад — 13 %", T("против", t_13), None, False),
                                                       ("Инфляция — 6 %", T("6", T("против", t_13)), None, False),
                                                       ("Деньги обгоняют цены", T("обгоняют", t_13), None, True)],
          x=1180, y=300, size=38, check=False), (1100, 220, 1900, 540))

# ================= А ЦЕНЫ УПАДУТ? =================
t_ch = T("честный ответ", t_vk)
sh(G.Quote(t_vk, t_ch - 0.05, ["А цены", "рухнут?"], seq(T("цены рухнут", t_vk), "цены рухнут"), bold=["рухнут?"], x=1250, y=320, size=72),
   (1170, 250, 1900, 520))
br(t_vk, T("цены рухнут", t_vk) - 0.05, P("k26"), 1.0, fin=True, fout=True)
t_arg = T("есть аргументы вниз", t_ch)
sh(G.Quote(t_ch, t_arg - 0.05, ["Этого не знает", "никто"], seq(T("этого", t_ch), "этого никто не знает"), bold=["никто"], x=1200, y=320, size=62),
   (1120, 250, 1900, 520))
t_vv2 = T("есть аргументы вверх", t_arg)
t_pos = T("поэтому стратегия", t_vv2)
sh(G.List(t_arg, t_pos - 0.05, "аргументы", [("↓ Спрос просел", T("спрос", t_arg), None, False),
                                            ("↓ Непроданные квартиры", T("копятся", t_arg), None, False),
                                            ("↑ Строят меньше", T("строят меньше", t_vv2), None, False),
                                            ("↑ Стройка дорожает", T("стройка дорожает", t_vv2), None, False)],
          x=1180, y=270, size=38, check=False), (1100, 190, 1900, 560))
t_lot = T("лотерея", t_pos)
t_upali = T("упали цены", t_lot)
br(T("угадаю дно", t_pos), t_lot + 0.5, P("k27"), 1.0, fin=True, fout=True)
t_glav = T("теперь главное", t_upali)
sh(G.List(t_upali, t_glav - 0.1, "готов при любом сценарии", [("Упали цены — есть взнос", t_upali), ("Снизили ставки — есть взнос", T("снизили", t_upali)),
                                                             ("Ничего не поменялось — взнос + %", T("ничего не поменялось", t_upali))],
          x=1130, y=300, size=38), (1060, 220, 1900, 540))

# ================= КАК ПРЕВРАТИТЬ «НИКОГДА» В «ЧЕРЕЗ 5 ЛЕТ» =================
t_s1 = T("шаг первый", t_glav)
sh(G.Quote(t_glav, t_s1 - 0.05, ["«Никогда» →", "«через 5 лет»"], seq(T("что делать", t_glav), "что делать если не хочется верить никогда"),
           bold=["лет»"], x=1180, y=320, size=62), (1100, 250, 1900, 520))
t_cel = T("цель первый взнос", t_s1)
ed.add(G.Chapter(t_s1, T("смените цель", t_s1, end=True) + 0.8, 1, 4, "Смените цель", STEPS, prefix="Шаг"))
t_166 = T("это 1", t_cel)
t_pos2 = T("и посчитайте", t_166)
sh(G.Counter(t_cel, t_pos2 - 0.05, 0, 1660000, caption="первый взнос, 20 % от 8,3 млн ₽", label="новая цель", x=1120, y=250,
             roll=1.0, suffix=" ₽"), (1050, 180, 1900, 520))
t_vtor = T("на вторичке", t_pos2) if any(w[0].startswith("вторичк") for w in WL) else T("кстати", t_pos2)
t_s2 = T("шаг 2", t_pos2)
sh(G.Card(t_pos2, t_vtor - 0.05, "ваша цель", [("Цена квартиры в вашем городе × 0,2", T("цена квартиры", t_pos2), True)],
          x=1060, y=300, w=840), (1000, 240, 1900, 480))
sh(G.Counter(t_vtor, t_s2 - 0.1, 0, 18, caption="дешевле метр на вторичке", label="в среднем по стране", x=1180, y=250, roll=0.8,
             suffix=" %"), (1100, 180, 1900, 520))
br(t_vtor - 0.1, t_vtor + 2.0, P("k29"), 1.0, fin=True, fout=True)
ed.add(G.Chapter(t_s2, t_s2 + 2.4, 2, 4, "Копите там, где деньги растут", STEPS, prefix="Шаг"))
t_47 = T("4 и 7", t_s2)
t_isd = T("и сделайте", t_47)
sh(G.List(T("если откладывать", t_s2), t_47 - 0.05, "под 13 %", [("22 000 ₽ в месяц", T("22", t_s2), None, False),
                                                              ("Цель — 1,66 млн ₽", T("миллион", t_s2), None, False)],
          x=1180, y=300, size=40, check=False), (1100, 220, 1900, 480))
sh(G.Counter(t_47 - 0.2, t_isd - 0.05, 31, 4.7, caption="года до взноса, а не 31", label="с процентами", x=1180, y=250, roll=1.2,
             suffix=" года"), (1100, 180, 1900, 520))
t_ipr = T("и правило", t_isd)
sh(G.List(T("отдельный счет", t_isd), t_ipr - 0.05, "чтобы копилось само", [("Отдельный счёт под взнос", T("отдельный", t_isd)),
                                                                          ("Автоперевод в день зарплаты", T("автоперевод", t_isd)),
                                                                          ("Не «что останется»", T("в конце месяца не", t_isd))],
          x=1150, y=300, size=38), (1080, 220, 1900, 540))
br(T("автоперевод", t_isd) - 0.1, T("а не то", t_isd), P("k30"), 1.0, fin=True, fout=True)
t_tel = T("новый телефон", t_ipr)
t_tp = T("телефон подождет", t_tel)
t_s3 = T("шаг третий", t_tp)
br(t_tel - 0.3, t_tp + 0.8, P("k31"), 1.0, fin=True, fout=True)
sh(G.Quote(T("ну ладно", t_tp), t_s3 - 0.05, ["«Ну ладно, со следующего", "месяца начну заново»"],
           seq(T("ну ладно", t_tp), "ну ладно со следующего месяца начну заново"), bold=["заново»"], x=1060, y=320, size=50),
   (1000, 250, 1900, 520))
ed.add(G.Chapter(t_s3, T("следите за окном", t_s3, end=True) + 0.6, 3, 4, "Следите за окном", STEPS, prefix="Шаг"))
t_57 = T("57", t_s3)
t_zd = T("застройщики дают", t_57)
sh(G.Counter(t_57 - 0.1, t_zd - 0.05, 0, 57, caption="упал спрос на новостройки в Москве и области", label="ноябрь 2026, за год",
             x=1130, y=250, roll=0.8, suffix=" %", color=G.RED), (1060, 180, 1900, 520))
t_ast = T("а ставки", t_zd)
sh(G.List(t_zd, t_ast - 0.05, "скидки застройщиков", [("Встречаются до 42 %", T("42", t_zd), None, False),
                                                     ("До 80 % квартир — со скидками", T("80", t_zd), None, True)],
          x=1150, y=300, size=38, check=False), (1080, 220, 1900, 480))
br(t_zd, T("42", t_zd) - 0.05, P("k32"), 1.0, fin=True, fout=True)
t_chg = T("человек с готовым", t_ast)
sh(G.Counter(T("21", t_ast) - 0.1, t_chg - 0.05, 21, 18.7, caption="обычная ипотека, январь → июль", label="ставки снижаются",
             x=1180, y=250, roll=1.0, suffix=" %"), (1100, 180, 1900, 520))
t_itor = T("и торговаться", t_chg)
sh(G.List(t_chg, t_itor - 0.05, "в такой момент", [("Есть взнос — с вами торгуются", t_chg, None, True),
                                                   ("Нет взноса — смотрите со стороны", T("человек без", t_chg), None, False)],
          x=1100, y=300, size=38, check=False), (1040, 220, 1900, 480))
t_hu = T("хуже чем", t_itor)
sh(G.List(T("спрашивайте скидку", t_itor), t_hu - 0.05, "как торговаться", [("Скидку — у застройщика", T("спрашивайте скидку", t_itor)),
                                                                          ("Что будет, если взнос больше", T("что будет", t_itor)),
                                                                          ("Сравнить со вторичкой", T("сравнивайте", t_itor))],
          x=1130, y=300, size=38), (1060, 220, 1900, 540))
t_s4 = T("и шаг четвертый", t_hu)
br(t_hu, t_s4 - 0.05, P("k33"), 1.0, fin=True, fout=True)
ed.add(G.Chapter(t_s4, T("доход", t_s4, end=True) + 0.6, 4, 4, "Доход", STEPS, prefix="Шаг"))
t_kazh = T("каждая", t_s4)
t_esli = T("если в семье", t_kazh)
t_a = T("а если подходите", t_esli)
t_itak = T("и так квартира", t_a)
br(t_kazh, t_esli - 0.05, P("k34"), 1.0, fin=True, fout=True)
br(t_esli, t_a - 0.05, P("k35"), 1.0, fin=True, fout=True)
sh(G.List(t_a, t_itak - 0.05, "семейная ипотека", [("12 % — платёж ≈ 70 000 ₽", T("12", t_a), None, False),
                                                  ("На треть ниже обычного", T("на треть", t_a), None, True)],
          x=1150, y=300, size=38, check=False), (1080, 220, 1900, 480))

# ================= ФИНАЛ =================
t_bol = T("больше всего теряют", t_itak)
t_ani = T("а никогда", t_bol)
t_kv2 = T("квартира это не лотерея", t_ani)
sh(G.List(t_itak, t_bol - 0.05, "почему недоступна", [("Зарплата ниже, чем в новостях", T("зарплата ниже", t_itak)),
                                                     ("Копить — десятилетия", T("копить", t_itak)),
                                                     ("Ипотека — почти одни проценты", T("ипотека", t_itak)),
                                                     ("Льготы сузились", T("льготы", t_itak)), ("Квартир будет меньше", T("квартир будет", t_itak))],
          x=1140, y=220, size=36, gap=60), (1070, 150, 1900, 600))
sh(G.List(t_bol, t_ani - 0.05, "больше всего теряют", [("Кто берёт в панике", T("в панике", t_bol), None, False),
                                                      ("Кто стыдится аренды", T("стыдится", t_bol), None, False),
                                                      ("Кто ждёт с деньгами на карте", T("ждет", t_bol), None, False)],
          x=1140, y=300, size=38, check=False), (1070, 220, 1900, 540))
sh(G.List(t_ani, t_kv2 - 0.05, "«никогда» → «через 5 лет»", [("Цель — взнос", T("цель", t_ani)), ("Деньги работают", T("деньги на него", t_ani)),
                                                             ("Готовы к скидке", T("и вы готовы", t_ani))],
          x=1160, y=300, size=40), (1090, 220, 1900, 540))
t_pok = T("пока у вас нет", t_kv2)
sh(G.Quote(t_kv2, t_pok - 0.05, ["Цифра, срок и счёт,", "на котором растёт взнос"], seq(T("это цифра", t_kv2), "это цифра срок и счет на котором растет взнос"),
           bold=["взнос"], x=1080, y=320, size=52), (1020, 250, 1900, 520))
t_nap2 = T("напишите", t_pok)
t_int = T("интересно", t_nap2)
br(t_pok, t_nap2 - 0.05, P("k36"), 1.0, fin=True, fout=True)
sh(G.Card(t_nap2, t_int + 1.8, "напишите в комментариях", [("Ваш город", T("какой у вас город", t_nap2)),
                                                          ("Сколько копить на взнос", T("сколько", t_nap2), True)], x=1200, y=280, w=620),
   (1120, 220, 1900, 520))
t_es = T("если ролик", t_int)
t_dal2 = T("дальше разберем", t_es)
sh(G.List(t_es, t_dal2 - 0.05, "если было полезно", [("Лайк", T("лайк", t_es)), ("Подписка", T("подпишитесь", t_es), None, True)],
          x=1260, y=320, size=44), (1180, 240, 1900, 500))

# ================= СБОРКА ПЛАНА: ведущий в промежутках, ракурсы чередуются по фразам =================
B.sort()
for i in range(1, len(B)):
    assert B[i][0] >= B[i - 1][1] - 0.01, f"инсерты перекрываются: {B[i-1][2]} / {B[i][2]}"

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
        print("стык HeyGen закрыт:", any(x[0] <= JOIN - 0.3 and x[1] >= JOIN + 0.3 for x in B) or
              any(getattr(o, "full", False) and o.t0 <= JOIN - 0.3 and o.t1 >= JOIN + 0.3 for o in ed.ovs))
