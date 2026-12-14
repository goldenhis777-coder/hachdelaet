"""MaksFX выпуск 3 — подготовка (один раз): кадры TradingView без перекрестия + слова голоса для монтажа.
    python3 samples/obuch/e03/prep.py
  tv_<name>.png — кадр записи /tmp/e03/tv/btc_<tf>.mp4 (время — FR ниже), целиком 3200×1800, без сжатия (PNG): линии перекрестия
                  восстановлены по соседним столбцам/строкам, его ярлыки на шкалах цены и времени закрашены фоном шкалы.
                  Логотип TradingView, панели и шкалы остаются. Камера и все пометки — в e03.html (слой поверх).
  tv_15m.png    — 15-минутный кадр из выпуска 2 (та же запись Bybit BTCUSDT.P, уже без перекрестия, обрезан).
  words.js      — window.WD = [[реплика, слово(норм.), начало, конец], ...], window.LN, window.TVS (шкалы цен)."""
import json, os, re, subprocess
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../.."))
EP = os.path.join(ROOT, "episodes", "obuch_e03_s_nulya")
# имя: (файл записи, секунда кадра, (y цены 1, цена 1, y цены 2, цена 2) — по подписям шкалы исходника 3200×1800)
FR = {"1dA": ("btc_1d", 0.0, (318, 85000, 1482, 45000)), "1dB": ("btc_1d", 2.5, (220, 88000, 1594, 58000)),
      "4h": ("btc_4h", 8.3, (282, 64000, 1534, 42000)), "4hL": ("btc_4h_line", 4.0, None), "4hI": ("btc_4h_ind", 4.0, None),
      "1h": ("btc_1h", 8.3, (274, 51000, 1634, 45500))}


def gray(p):
    return (np.abs(p[..., 0] - p[..., 1]) < 14) & (np.abs(p[..., 1] - p[..., 2]) < 16) & (p.max(-1) > 40)


def clean(src, t, yfix=None):
    png = f"/tmp/e03_tv_{os.path.basename(src)}_{t}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", src, "-frames:v", "1", png], check=True)
    a = np.asarray(Image.open(png).convert("RGB")).astype(np.int32).copy()
    g = gray(a) & (a.max(-1) > 60)
    ch = g[90:1730, 120:3060]
    cs, rs = ch.sum(0), ch.sum(1)
    xs = [x + 120 for x in np.argsort(cs)[-2:]]; x0 = min(xs)
    rows = [y + 90 for y in np.argsort(rs)[-2:]]; y0 = min(rows) if rs[min(rows) - 90] > 900 else None
    if yfix: y0 = yfix
    def g2(p): return (np.abs(p[..., 0] - p[..., 1]) < 14) & (np.abs(p[..., 1] - p[..., 2]) < 16)
    ref = (a[82:1745, x0 - 3] + a[82:1745, x0 + 4]) // 2
    for x in range(x0 - 1, x0 + 3):                          # вертикаль: столбцы x0-1..x0+2 (с краевым сглаживанием)
        col = a[82:1745, x]; m = g2(col) & (np.abs(col - ref).max(-1) > 4); col[m] = ref[m]
    if y0:
        for y in range(y0 - 1, y0 + 3):
            rf = (a[y0 - 3, 110:3065] + a[y0 + 4, 110:3065]) // 2
            row = a[y, 110:3065]; m = g2(row) & (np.abs(row - rf).max(-1) > 4); row[m] = rf[m]
        a[y0 - 24:y0 + 26, 3066:3200] = a[1770, 40]          # ярлык перекрестия на шкале цены — фон шкалы
    bx = [x for x in range(x0 - 200, x0 + 200) if abs(a[1752, x, 0] - 48) <= 4]      # ярлык перекрестия на шкале времени (серая плашка)
    if bx: a[1742:1798, min(bx) - 3:max(bx) + 4] = a[1770, 40]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), x0, y0


def norm(w):
    w = w.lower().replace("ё", "е").replace("́", "")
    return re.sub(r"[^0-9a-zа-я]", "", w)


if __name__ == "__main__":
    sc = {}
    for name, (f, t, s) in FR.items():
        im, x0, y0 = clean(f"/tmp/e03/tv/{f}.mp4", t, 538 if name == "4hI" else None)
        im.save(os.path.join(HERE, f"tv_{name}.png"))
        print(name, "перекрестие", x0, y0)
        if s:
            ya, pa, yb, pb = s
            sc[name] = {"k": (yb - ya) / (pa - pb), "y0": ya, "p0": pa}
    sc["15m"] = {"k": (1700.5 - 138.0) / (49000 - 45400), "y0": 138.0, "p0": 49000, "crop": True}
    d = json.load(open(os.path.join(EP, "audio", "result_final.json")))
    wd = [[w["line"], norm(w["word"]), round(w["start"], 3), round(w["end"], 3)] for w in d["words"]]
    ln = [[round(l["start"], 3), round(l["end"], 3)] for l in d["lines"]]
    with open(os.path.join(HERE, "words.js"), "w") as f:
        f.write("window.WD=" + json.dumps(wd, ensure_ascii=False) + ";\nwindow.LN=" + json.dumps(ln) + ";\nwindow.TVS=" + json.dumps(sc) + ";\n")
    print("words.js:", len(wd), "слов,", len(ln), "реплик")
