"""Проба монтажа «5 вещей» (первые ~1:39) в стиле образца №1 — pipeline/gstyle.py.

python3 episodes/bobr_test_5veshchey/render.py sheet out.jpg | still 12.5 out.jpg | render out.mp4
Пути к видео HeyGen и клипам (mp4 в репозиторий не кладём): переменные HEYGEN и CLIPS
(по умолчанию /home/claude/test5/heygen.mp4 и /home/claude/test5/samples/broll/bobr_test_5veshchey/clips).
Озвучка HeyGen = gemini_Orus.mp3 со сдвигом +0,8 с (разметка слов — samples/stt/bobr_test_orus.json).
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from pipeline import gstyle as G  # noqa: E402

HEY = os.environ.get("HEYGEN", "/home/claude/test5/heygen.mp4")
CL = os.environ.get("CLIPS", "/home/claude/test5/samples/broll/bobr_test_5veshchey/clips")
ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
c = lambda name: os.path.join(CL, name + ".mp4")

ed = G.Edit(HEY, HEY, words=os.path.join(ROOT, "samples/stt/bobr_test_orus.json"), face=(0.53, 0.27), words_offset=0.8)
w, after, seq = ed.w, ed.after, ed.seq
END = ed.dur

# ---------- хук ----------
t_buy, t_watch, t_fly = w("купить"), w("часы"), w("слетать")
t_back = after("на", t_fly + 1.0)            # «На самом деле…» — возврат к ведущему
ed.host(0, t_buy, "wide")
ed.add(G.BankCard(w("появились"), t_buy, 250000, "куда потратить деньги?", w("вопрос") - 0.1, x=560, y=690))
ed.overlays_shade = None
cars = ["b01__mixkit_74", "b01__mixkit_53", "b01__mixkit_65"]
step = (t_watch - t_buy) / 3
for i, n in enumerate(cars):
    ed.broll(t_buy + i * step, t_buy + (i + 1) * step, c(n), src_in=2.0, flash_in=(i == 0))
ed.broll(t_watch, (t_watch + t_fly) / 2, c("b02__mixkit_3672"), src_in=1.5)
ed.broll((t_watch + t_fly) / 2, t_fly, c("b02__mixkit_39779"), src_in=3.0)
ed.broll(t_fly, (t_fly + t_back) / 2, c("b03__mixkit_4416"), src_in=4.0)
ed.broll((t_fly + t_back) / 2, t_back, c("b03__mixkit_40478"), src_in=2.0, flash_out=True)

t_q = w("есть")                               # «И есть вопрос…»
ed.host(t_back, t_q, "close")
t_circ = w("цирк")
L = G.List(t_circ - 0.2, t_q, "первое, что приходит в голову",
           [("Новая машина", t_circ - 0.15, w("классика")), ("Часы напоказ", t_circ + 0.1, w("классика") + 0.15),
            ("Отдых «как у всех»", t_circ + 0.35, w("классика") + 0.3)], x=1180, y=330)
L.shade = (1080, 230, 1900, 560)
ed.add(L)

# ---------- «знакомые говорят» ----------
t_fr = w("знакомые")
ed.host(t_q, t_fr, "wide")
t_fr_end = after("ты", t_fr) - 0.05
ed.broll(t_fr, t_fr_end, c("b05__mixkit_41813"), src_in=1.0)
t_him = w("ему")                              # «А ему, в общем-то, нормально»
ed.host(t_fr_end, t_him, "wide")
cd = G.Card(t_fr_end, t_him, "знакомые говорят",
            [("Ты живёшь как-то не так", t_fr_end + 0.05), ("Не тратишь", w("тратишь")),
             ("Экономишь, где не надо", w("экономишь"), True)], x=1220, y=250, w=600)
cd.shade = (1150, 200, 1900, 560)
ed.add(cd)

# ---------- «со мной всё в порядке?» ----------
t_today = w("сегодня")
ed.host(t_him, t_today, "close")
t_sp = after("спрашивает", t_him)
q_t = seq(t_sp, ["со", "мной", "все", "в", "порядке", "или", "правда", "пора", "уже", "начать", "жить"])
qu = G.Quote(t_sp, t_today, ["Со мной всё в порядке?", "Или пора уже", "начать жить?"],
             q_t[:5] + q_t[5:6] + q_t[7:11], bold=["порядке?", "жить?"], x=1150, y=300, size=56)
qu.shade = (1080, 230, 1900, 560)
ed.add(qu)

# ---------- «пять вещей» ----------
t_rol = w("ролик")  # распознано как «роликс»
ed.host(t_today, t_rol - 0.15, "wide")
cn = G.Counter(w("пять"), t_rol - 0.15, 0, 5, caption="вещей, которые стоит прокачать", label="сегодня", x=1240, y=250, size=150, roll=0.6)
cn.shade = (1150, 180, 1900, 520)
ed.add(cn)
t_pay = w("окупаются")
t_hi = w("приветствую")
ed.host(t_rol - 0.15, t_hi, "close")
ls = G.List(t_rol - 0.1, t_pay - 0.2, "не это", [("Ролекс", t_rol, t_rol + 0.45), ("Мальдивы", w("мальдивы"), w("мальдивы") + 0.45)],
            x=1220, y=330, size=40, check=False, gap=66)
ls.shade = (1100, 250, 1900, 520)
ed.add(ls)
qp = G.Quote(t_pay - 0.2, w("последний"), ["Окупаются", "годами"], [t_pay, after("годами", t_pay)], bold=["годами"], x=1200, y=330, size=64)
qp.shade = (1100, 250, 1900, 560)
ed.add(qp)
cd5 = G.Card(w("последний"), t_hi, "пункт 05", [("Недооценивают почти все", w("последний") + 0.05, True)], x=1200, y=300, w=600)
cd5.shade = (1120, 240, 1900, 520)
ed.add(cd5)

# ---------- ТГ-байт ----------
t_tg = w("телеграм")
t_first = w("первое")
ed.host(t_hi, t_tg, "close")
nm = G.Card(w("бобер"), t_tg, "автор канала", [("Бобр с Уолл-стрит", w("бобер"), True), ("строим плотину из денег", w("плотину"))], x=1180, y=300, w=620)
nm.shade = (1100, 240, 1900, 560)
ed.add(nm)
ed.host(t_tg, t_first, "wide")
tg = G.TGCard(t_tg, t_first, os.path.join(ROOT, "assets/bobr_tg_avatar.png"), "Бобр с Уолл-стрит", "6 622 подписчика",
              ["Помогаю разобраться в крипте", "и экономике без скама.", "Бесплатный ВИП — @bobrwall"], w("ссылка"), x=1200, y=140)
tg.shade = (1120, 90, 1900, 760)
ed.add(tg)

# ---------- пункт 1 ----------
t_look = w("смотрите", 2)
ed.add(G.Chapter(t_first, t_look, 1, 5, "Окружение", ["Окружение", "Знания", "Время", "Здоровье", "Сон и работа"]))
ed.host(t_first, t_look, "wide")
t_one = w("одни")
ed.host(t_look, t_one, "wide")
lt = G.List(after("два", t_look), t_one, "два типа людей", [("Одни строят", after("два", t_look) + 0.1)], x=1260, y=300)
lt.shade = (1180, 220, 1900, 480)
ed.add(lt)
t_int = w("им")
bs = ["b07__mixkit_41198", "b07__mixkit_42641", "b07__mixkit_42666"]
st = (t_int - t_one) / 3
for i, n in enumerate(bs):
    ed.broll(t_one + i * st, t_one + (i + 1) * st, c(n), src_in=1.5, flash_in=(i == 0), flash_out=(i == 2))
t_oth = w("другие")
ed.host(t_int, t_oth, "close")
l1 = G.List(t_int, t_oth, "одни", [("Строят, считают, пробуют", t_int + 0.05), ("Ошибаются — и снова", t_int + 0.3),
                                    ("Глаза горят", w("горят"), None, True)], x=1180, y=320)
l1.shade = (1100, 240, 1900, 560)
ed.add(l1)
t_work = w("работа")
ed.broll(t_oth, t_work - 0.05, c("b08__mixkit_4607"), src_in=3.0)
t_zn = after("знакомо", t_work)
ed.host(t_work - 0.05, t_zn, "wide")
l2 = G.List(t_work - 0.05, t_zn, "другие", [("Работа — ненавистная", t_work), ("Начальник — дурак", w("начальник")),
                                             ("Всё вокруг — развод", w("развод") - 0.25), ("Получилось? Повезло", w("повезло"), None, True)],
            x=1220, y=260, check=False)
l2.shade = (1150, 200, 1900, 560)
ed.add(l2)
ed.host(t_zn, END, "close")
ed.add(G.Quote(t_zn, END, ["Знакомо, да?"], seq(t_zn, ["знакомо", "да"]), bold=["да?"], x=1200, y=360, size=64))

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "sheet":
        ts = [round(x * 3.3 + 1.2, 2) for x in range(30) if x * 3.3 + 1.2 < END]
        ed.sheet(ts, sys.argv[2], cols=5, tw=384)
    elif cmd == "still":
        ed.still(float(sys.argv[2]), sys.argv[3])
    elif cmd == "render":
        ed.render(sys.argv[2])
    elif cmd == "remix":            # remix старый.mp4 новый.mp4 — только звук
        ed.remix(sys.argv[2], sys.argv[3])
