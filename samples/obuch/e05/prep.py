"""MaksFX выпуск 5 — подготовка (один раз): кадры TradingView без перекрестия, свечи с координатами, слова голоса.
    python3 samples/obuch/e05/prep.py
  tv_<name>.png — последний (устоявшийся) кадр записи /tmp/e05/tv/btc_*.mp4, 3200×1800 PNG без сжатия; перекрестие и его ярлыки убраны
                  (как в выпуске 4). Логотип TradingView, панели и шкалы остаются.
  tvdata.js     — window.TVD[name] = {sp, B:[k,b] (y = k·цена_Bybit + b), c:{'MM-DD HH' (UTC): [x, hi, lo, верх тела, низ тела, цвет]}, a:[...] по порядку}.
  words.js      — window.WD / window.LN (слова и реплики голоса)."""
import json, os, re, sys, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "../../.."))
sys.path.insert(0, HERE)
import importlib.util
_sp = importlib.util.spec_from_file_location("prep04", os.path.join(ROOT, "samples", "obuch", "e04", "prep.py")); _p4 = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(_p4)
clean, norm = _p4.clean, _p4.norm          # выпуск 4: чистка перекрестия
import tvscan
EP = os.path.join(ROOT, "episodes", "obuch_e05_signal")
TV = {"sep": ("btc_4h_sep", 240), "nov": ("btc_1h_nov", 60), "nov2": ("btc_1h_nov2", 60), "nova": ("btc_1h_nov_a", None), "novb": ("btc_1h_nov_b", None), "now": ("btc_4h_now", None)}

if __name__ == "__main__":
    out = {}
    for name, (f, tf) in TV.items():
        im, x0, y0 = clean(f"/tmp/e05/tv/{f}.mp4", 4.0)
        p = os.path.join(HERE, f"tv_{name}.png"); im.save(p)
        print(name, "перекрестие", x0, y0)
        if tf:
            d = tvscan.scan(p, tf)
            c = {dt.datetime.utcfromtimestamp(q["t"]).strftime("%m-%d %H"): [q["x"], q["hi"], q["lo"], q["bt"], q["bb"], q["c"]] for q in d["cands"]}
            out[name] = {"sp": d["sp"], "B": d["B"], "c": c}
        else:
            cs, sp = tvscan.grid(p)
            out[name] = {"sp": sp, "a": [[q["x"], q["hi"], q["lo"], q["bt"], q["bb"], q["c"]] for q in cs]}
    k4 = [r for r in tvscan.kr(240) if dt.datetime(2026, 11, 1) <= dt.datetime.utcfromtimestamp(r[0]) <= dt.datetime(2026, 11, 29, 20)]
    nov4 = [[round(v, 1) for v in r[1:]] for r in k4]          # Kraken BTC/USD 4 ч, ноябрь (для рисовки «рынок падал»)
    with open(os.path.join(HERE, "tvdata.js"), "w") as fo: fo.write("window.TVD=" + json.dumps(out) + ";\nwindow.NOV4=" + json.dumps(nov4) + ";\n")
    d = json.load(open(os.path.join(EP, "audio", "result_final.json")))
    wd = [[w["line"], norm(w["word"]), round(w["start"], 3), round(w["end"], 3)] for w in d["words"]]
    ln = [[round(l["start"], 3), round(l["end"], 3)] for l in d["lines"]]
    with open(os.path.join(HERE, "words.js"), "w") as fo:
        fo.write("window.WD=" + json.dumps(wd, ensure_ascii=False) + ";\nwindow.LN=" + json.dumps(ln) + ";\n")
    print("words.js:", len(wd), "слов,", len(ln), "реплик")
