"""Трейд Воркер №1 — монтажный лист пробы (первые ~4 мин). Время — секунды ИСХОДНОЙ записи владельца.
    python3 episodes/tw01/render.py <рабочая папка> still <t_out> <out.jpg>
    python3 episodes/tw01/render.py <рабочая папка> sheet <out.jpg> t1 t2 ...
    python3 episodes/tw01/render.py <рабочая папка> render <out.mp4> [--preview] [--from T --to T]
Ведущий — фото (до HeyGen) assets: <рабочая папка>/host.jpg. Новости — samples/news/tw01, перебивки — <рабочая папка>/broll/<id>.mp4.
"""
import glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(ROOT, "pipeline"))
import numpy as np
from PIL import Image
import tw_edit as E

WD = sys.argv[1]
TL = json.load(open(os.path.join(WD, "timeline.json")))
tm = E.TimeMap([tuple(k) for k in TL["keep"]])
host = E.Host(os.path.join(WD, "host.jpg"), face=(0.50, 0.27))
ed = E.Edit(os.path.join(WD, "screen_cut.mp4"), host, tm, crop_label="ГРАФИК: BTC/USD • 1Д")
o = tm.o


class Clip:
    """Видео на весь экран (перебивка со стока): играет с начала, медленный наезд."""
    def __init__(self, path, t0, t1, src_in=0.0):
        import subprocess
        self.t0, self.t1 = t0, t1
        n = int((t1 - t0) * E.FPS) + 2
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(src_in), "-i", path, "-frames:v", str(n), "-vf",
                              f"scale={E.W}:{E.H}:force_original_aspect_ratio=increase,crop={E.W}:{E.H},fps={E.FPS}",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        k = len(raw) // (E.W * E.H * 3)
        self.frames = [raw[i * E.W * E.H * 3:(i + 1) * E.W * E.H * 3] for i in range(k)]

    def frame(self, t):
        i = min(len(self.frames) - 1, max(0, int((t - self.t0) * E.FPS)))
        im = Image.frombuffer("RGB", (E.W, E.H), self.frames[i])
        u = (t - self.t0) / (self.t1 - self.t0)
        return E.zoom_frame(im, 1 + 0.05 * u)


def news(id_, s0, s1):
    d = os.path.join(ROOT, "samples", "news", "tw01")
    meta = os.path.join(d, id_ + ".json")
    if not os.path.exists(meta):
        return False
    m = json.load(open(meta))
    page = os.path.join(d, id_ + ".png")
    col = E.news_column(page, m, os.path.join(WD, f"news_{id_}"))
    ed.seg(s0, s1, "news", news=E.News(o(s0), o(s1), col["plain"], col["marked"], col["marks"]))
    return True


def broll(id_, s0, s1, src_in=0.0):
    f = sorted(glob.glob(os.path.join(WD, "broll", id_ + "*.mp4")))
    if not f:
        return False
    ed.seg(s0, s1, "clip", clip=Clip(f[0], o(s0), o(s1), src_in))
    return True


# ---------------------------------------------------------------- монтажный лист
# хук 0:00–1:06 — смена картинки каждые 2–4 с (COIN 22)
ed.seg(0.00, 2.40, "host", plan="close")                   # «Всем пламенный привет!»
ed.seg(2.40, 5.20, "host", plan="wide")                    # «…успеть записать видео до выхода новостей»
ed.seg(5.20, 10.20, "chart", label="МОЯ СДЕЛКА • BTC")      # «разберём мою текущую открытую сделку по BTC»
if not broll("b01", 10.20, 17.15):                          # «Сегодня ФРС … 22:30 по МСК»
    ed.seg(10.20, 17.15, "host", plan="close")
ed.add(E.Big(o(10.75), [("ФРС СЕГОДНЯ", 0.0), ("22:30 МСК", 3.6)], dur=6.2))
if not news("nvidia", 17.83, 24.80):                        # «выходят отчёты Nvidia … под NY-сессию»
    ed.seg(17.83, 24.80, "host", plan="wide")
if not broll("b03", 24.80, 27.40):                          # «…ещё и Трамп сверху кричит»
    ed.seg(24.80, 27.40, "host", plan="close")
if not news("trump", 27.40, 33.50):                         # «…что нужно ставку понижать, но это же Трамп»
    ed.seg(27.40, 33.50, "host", plan="wide")
if not broll("b04", 33.50, 37.90):                          # «ставку могут и поднять — на рынке будут вертолёты»
    ed.seg(33.50, 37.90, "host", plan="close")
ed.seg(37.90, 42.40, "host", plan="wide")                   # «у кого открыты ненадёжные позиции…»
if not broll("b05", 42.40, 45.60):                          # «…обезопасьте стопами»
    ed.seg(42.40, 45.60, "host", plan="close")
ed.seg(45.60, 48.40, "host", plan="close")
ed.seg(48.40, 52.44, "chart")                               # «лучше торговать по ходу движения»
ed.seg(52.44, 59.40, "host", plan="wide")
ed.seg(59.40, 66.70, "host", plan="close")                  # «…хочу начать именно с глобальной картины»
g = tm.gap_out()
if g:                                                       # заставка канала (вставка 3,2 с, звук — музыка)
    ed.add(E.Sting(g[0], g[1]))
# глобальная картина — график с окошком ведущего, наезды на зоны, где рисует
ed.add(E.Chapter(o(66.82), "ГЛОБАЛЬНАЯ", "КАРТИНА"))
ed.seg(67.24, 80.40, "chart", zoom=(1.18, 0.62, 0.42))      # бычья ловушка, слом структуры
ed.seg(80.40, 93.70, "chart", zoom=(1.12, 0.55, 0.55))      # где ждали поддержку, ставки на фьючи
ed.seg(93.70, 107.90, "chart", zoom=(1.15, 0.62, 0.55))     # «покатали и потом как дали вниз»
# ИИ и шифрование — глитч на входе в новость
ed.glitches.append((o(107.55), o(108.35)))
if not news("ai_crash", 107.90, 118.11):                    # «нейронки нашли огромные дыры … со всем интернетом»
    ed.seg(107.90, 118.11, "host", plan="wide")
if not broll("b06", 118.57, 123.45):                        # «пошла паника, экстремальный страх»
    ed.seg(118.57, 123.45, "host", plan="close")
ed.seg(123.75, 129.30, "host", plan="wide")                 # «индекс страха и жадности был два»
ed.add(E.Big(o(124.20), [("ИНДЕКС СТРАХА", 0.0), ("2 ИЗ 100", 1.9)], dur=4.8))
ed.seg(129.30, 134.54, "host", plan="close")                # «сколько торгую — такого не видел»
if not broll("b07", 134.54, 137.40):                        # «огромные ликвидации»
    ed.seg(134.54, 137.40, "host", plan="wide")
if not broll("b08", 137.40, 141.80):                        # «собрались дядьки-перцы, обсуждать, заявления»
    ed.seg(137.40, 141.80, "host", plan="close")
if not news("anthropic_mentoday", 141.80, 152.00) and not news("anthropic_forbes", 141.80, 152.00):
    ed.seg(141.80, 152.00, "host", plan="wide")             # «Anthropic выступила … что ничего не ломалось»
ed.seg(152.00, 168.36, "chart", zoom=(1.10, 0.60, 0.62))    # «рынок оживает, но страх…»
ed.seg(168.36, 182.38, "chart", zoom=(1.22, 0.62, 0.70))    # «донные значения, огромный кластер поддержки»
ed.seg(182.38, 190.68, "host", plan="close")                # «нет смысла угадывать дно — набираю лонг»
ed.add(E.Chapter(o(190.68), "МОЯ", "СДЕЛКА"))
ed.seg(190.68, 205.41, "chart", label="МОЯ СДЕЛКА • BTCUSDT")   # 10 ордеров, шаг 1,25 (экран Bybit)
ed.add(E.Big(o(192.60), [("10 ОРДЕРОВ", 0.0)], dur=3.2))
ed.add(E.Big(o(199.80), [("ШАГ ×1,25", 0.0)], dur=3.4))
ed.seg(205.67, 211.30, "host", plan="wide")                 # «где бы цена ни остановилась — заберу отскок»
if not broll("b10", 211.30, 214.80):
    ed.seg(211.30, 214.80, "host", plan="close")
ed.seg(214.80, 222.90, "host", plan="close")
ed.seg(222.90, 229.77, "host", plan="wide")                 # «…И я это движение заберу»
ed.seg(230.55, 238.30, "chart")                             # «какие планы на позицию? … 58 тысяч»
ed.add(E.Big(o(235.20), [("$58 000", 0.0)], dur=3.0))
ed.dips.append((o(24.80) - 0.08, o(24.80) + 0.06))          # провал в чёрное перед Трампом

HOOK_END = o(66.41)

if __name__ == "__main__":
    cmd = sys.argv[2]
    if cmd == "still":
        ed.still(float(sys.argv[3]), sys.argv[4])
    elif cmd == "sheet":
        outp, ts = sys.argv[3], [float(x) for x in sys.argv[4:]]
        ims = []
        for t in ts:
            p = f"/tmp/_s_{t}.jpg"; ed.still(t, p); ims.append(Image.open(p).resize((640, 360)))
        cols = 3; rows = (len(ims) + cols - 1) // cols
        sh = Image.new("RGB", (cols * 640, rows * 360))
        for i, im in enumerate(ims):
            sh.paste(im, ((i % cols) * 640, (i // cols) * 360))
        sh.save(outp)
    elif cmd == "render":
        outp = sys.argv[3]
        pv = "--preview" in sys.argv
        tf = float(sys.argv[sys.argv.index("--from") + 1]) if "--from" in sys.argv else 0.0
        tt = float(sys.argv[sys.argv.index("--to") + 1]) if "--to" in sys.argv else None
        mixp = os.path.join(WD, "mix.wav")
        if not os.path.exists(mixp) or "--remix" in sys.argv:
            v = E.read_audio(os.path.join(WD, "voice_cut.wav"))
            from gstyle import ambient_bed
            bed = ambient_bed(tm.dur + 2)
            g = tm.gap_out()
            out = E.mix(v, bed, HOOK_END, sting=(g[0], g[0] + g[1]) if g else None, dips=ed.dips, glitches=ed.glitches)
            E.write_wav(mixp, out)
        ed.render(outp, mixp, tf, tt, preview=pv)
