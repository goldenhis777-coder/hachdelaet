"""MaksFX выпуск 2 — подготовка (один раз): кадры TradingView без перекрестия + слова голоса для монтажа.
    python3 samples/obuch/e02/prep.py
  tv_<tf>.png   — кадр записи /tmp/e02/tv/btc_<tf>.mp4 (0 с): линии перекрестия восстановлены по соседним строкам, его ярлык на шкале
                  закрашен, обрезаны панели инструментов и шкала времени (логотип TradingView остаётся). Шкала цен — TVSCALE ниже.
  words.js      — window.WD = [[реплика, слово(норм.), начало, конец], ...] из audio/result_final.json."""
import json, os, re, subprocess
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../.."))
EP = os.path.join(ROOT, "episodes", "obuch_e02_razgon")
CROP = (110, 82, 3200, 1738)
# шкала цен исходника 3200×1800: (y верхней подписи, её цена, y нижней, её цена) — по подписям шкалы; последняя цена — ярлык на шкале
TVSCALE = {"15m": (138.0, 49000, 1700.5, 45400, 47767.6), "4h": (154.5, 84000, 1698.5, 38000, 47761.3), "1h": (128.5, 56000, 1682.0, 40000, 47754.2)}


def gray(p):
    return (np.abs(p[..., 0] - p[..., 1]) < 14) & (np.abs(p[..., 1] - p[..., 2]) < 14) & (p.max(-1) > 12)


def tv(tf):
    png = f"/tmp/e02_tv_{tf}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "0", "-i", f"/tmp/e02/tv/btc_{tf}.mp4", "-frames:v", "1", png], check=True)
    a = np.asarray(Image.open(png).convert("RGB")).astype(np.int32).copy()
    for y in range(898, 904):
        row = a[y, 110:3080]; m = gray(row); row[m] = ((a[896, 110:3080] + a[906, 110:3080]) // 2)[m]
    for x in range(2557, 2565):
        col = a[82:1745, x]; m = gray(col); col[m] = ((a[82:1745, 2555] + a[82:1745, 2567]) // 2)[m]
    a[878:923, 3074:3200] = 0                                   # ярлык перекрестия на шкале — фон шкалы
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).crop(CROP)
    im.save(os.path.join(HERE, f"tv_{tf}.png"))          # без потерь (правило: исходники без пересжатия)
    y0, p0, y1, p1, last = TVSCALE[tf]
    k = (y1 - y0) / (p0 - p1)
    return {"k": k, "y0": y0 - CROP[1], "p0": p0, "last": last, "w": im.size[0], "h": im.size[1], "xr": 3076 - CROP[0], "xLast": 2944 - CROP[0]}


def norm(w):
    w = w.lower().replace("ё", "е").replace("́", "")
    return re.sub(r"[^0-9a-zа-я]", "", w)


def words():
    d = json.load(open(os.path.join(EP, "audio", "result_final.json")))
    wd = [[w["line"], norm(w["word"]), round(w["start"], 3), round(w["end"], 3)] for w in d["words"]]
    ln = [[round(l["start"], 3), round(l["end"], 3)] for l in d["lines"]]
    return wd, ln


if __name__ == "__main__":
    sc = {tf: tv(tf) for tf in TVSCALE}
    wd, ln = words()
    with open(os.path.join(HERE, "words.js"), "w") as f:
        f.write("window.WD=" + json.dumps(wd, ensure_ascii=False) + ";\nwindow.LN=" + json.dumps(ln) + ";\nwindow.TVS=" + json.dumps(sc) + ";\n")
    print("words.js:", len(wd), "слов,", len(ln), "реплик;", {k: round(v["k"], 5) for k, v in sc.items()})
