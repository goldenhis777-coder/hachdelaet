"""MaksFX выпуск 6 — подготовка: слова голоса и кадры графика Bybit (запись tv_live) для практики.
    python3 samples/obuch/e06/prep.py            # words.js + (если есть записи /tmp/e06/tv/*.mp4) tv_*.png и tvdata.js
  words.js  — window.WD = [[реплика, слово(норм.), начало, конец], ...], window.LN = [[начало, конец], ...] (секунды voice_final).
  tv_<n>.png — последний кадр записи samples/tv_live/obuch_e06 (ветка media/tvlive-*), 3200×1800 без сжатия, перекрестие убрано.
  tvdata.js — window.TVD[n] = {sp, a: [[x, hi, lo, верх тела, низ тела, цвет], ...] по порядку слева направо, t_last (unix UTC последней свечи), tf}."""
import json, os, sys, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../.."))
EP = os.path.join(ROOT, "episodes", "obuch_e06_strategii")
_sp = importlib.util.spec_from_file_location("prep04", os.path.join(ROOT, "samples", "obuch", "e04", "prep.py")); _p4 = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(_p4)
clean, norm = _p4.clean, _p4.norm
sys.path.insert(0, os.path.join(ROOT, "samples", "obuch", "e05"))
TVDIR = "/tmp/e06/tv"
TV = {"d1": ("btc_d1", 1440), "m15": ("btc_m15", 15), "m5": ("btc_m5", 5)}


def words():
    d = json.load(open(os.path.join(EP, "audio", "result_final.json")))
    wd = [[w["line"], norm(w["word"]), round(w["start"], 3), round(w["end"], 3)] for w in d["words"]]
    ln = [[round(l["start"], 3), round(l["end"], 3)] for l in d["lines"]]
    with open(os.path.join(HERE, "words.js"), "w") as fo:
        fo.write("window.WD=" + json.dumps(wd, ensure_ascii=False) + ";\nwindow.LN=" + json.dumps(ln) + ";\n")
    print("words.js:", len(wd), "слов,", len(ln), "реплик")


def nolines(p):
    """Копия кадра для поиска свечей без пунктира последней цены (цветная линия через весь график портит хвосты)."""
    import numpy as np
    from PIL import Image
    a = np.asarray(Image.open(p).convert("RGB")).copy(); ai = a.astype(int)
    G, R = (ai[..., 1] > ai[..., 0] + 30) & (ai[..., 1] > 70), (ai[..., 0] > ai[..., 1] + 50) & (ai[..., 0] > 100)
    rows = np.nonzero(((G | R)[:, 120:3040].sum(1)) > 700)[0]
    for y in rows: a[max(0, y - 1):y + 2, :3060] = 0
    q = "/tmp/e06_nolines.png"; Image.fromarray(a).save(q); print("  убраны строки", list(rows))
    return q


def tv():
    import tvscan
    out = {}
    for name, (f, tf) in TV.items():
        src = os.path.join(TVDIR, f + ".mp4")
        if not os.path.exists(src): print("нет записи", src); continue
        meta = json.load(open(os.path.join(ROOT, "samples", "tv_live", "obuch_e06", f + ".json")))
        dur = meta["frames"] / meta["fps"]
        im, x0, y0 = clean(src, max(0.0, dur - 0.5))
        p = os.path.join(HERE, f"tv_{name}.png"); im.save(p)
        cs, sp = tvscan.grid(nolines(p))
        tl = int(meta["t_unix"] // (tf * 60) * tf * 60)
        out[name] = {"sp": sp, "tf": tf, "t_last": tl, "a": [[q["x"], q["hi"], q["lo"], q["bt"], q["bb"], q["c"]] for q in cs]}
        print(name, "свечей", len(cs), "шаг", round(sp, 2), "перекрестие", x0, y0)
    if out:
        with open(os.path.join(HERE, "tvdata.js"), "w") as fo: fo.write("window.TVD=" + json.dumps(out) + ";\n")


if __name__ == "__main__":
    words(); tv()
