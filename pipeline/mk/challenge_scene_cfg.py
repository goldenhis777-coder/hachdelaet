"""Конфиги сцен сделок №4 для challenge_trade.py: запись tv_scene + группа озвучки → якоря кадров к словам, раскрытие свечей.

    python3 pipeline/mk/challenge_scene_cfg.py markets_04     → episodes/<ep>/scenes/tNN.json

Слова-ориентиры в репликах (как в черновике): «коридор» — коридор и уровни; «вниз/вверх/пробой» — свеча пробоя;
«шорт/лонг» + цена — позиция; «стоп/стопик», «тейк» — перетаскивание; дальше — свечи открываются до слова выхода
(последнее «тейк/стоп/выхожу/выход/забираю»); «плюс/минус» после выхода — счёт депозита; «безубыток» — Б/У в панели."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
norm = lambda w: w.strip(".,!?…—:;«»\"").lower()


def main():
    ep = sys.argv[1]; os.makedirs(f"episodes/{ep}/scenes", exist_ok=True)
    trades = {p["n"]: p for p in json.load(open(f"episodes/{ep}/trades_live.json"))["trades"]}
    job = {it["trade"]["n"]: it for it in json.load(open(f"jobs/tv_scene/{ep}_trades.json"))["items"]}
    for n, it in sorted(job.items()):
        gdir = f"episodes/{ep}/audio/groups/{n - 1:02d}"
        if not os.path.exists(gdir + "/result.json"): print("нет озвучки", gdir); continue
        W = [(norm(x["word"]), x["start"]) for x in json.load(open(gdir + "/result.json"))["words"]]
        def first(ws, after=-1.0, k=0):
            hits = [(w, t) for w, t in W if w in ws and t > after]
            return hits[k] if len(hits) > k else None
        def last(ws):
            hits = [(w, t) for w, t in W if w in ws]; return hits[-1] if hits else None
        def occ(w, t):  # номер вхождения слова w с временем t
            return [tt for ww, tt in W if ww == w].index(t)
        tr = it["trade"]; A = []
        c = first({"коридор", "коридоре", "коридором", "коридора"})
        t_c = c[1] if c else 0.5
        if c: A.append([c[0], occ(*c), -0.4, "step:1"])
        side = first({"шорт", "лонг"})
        br = first({"вниз", "вверх", "пробой"}, after=t_c)
        if c: A += [[c[0], occ(*c), 0.4, "step:2"], [c[0], occ(*c), 1.4, "step:3"]]
        if br and (not side or br[1] < side[1]): A.append([br[0], occ(*br), -0.1, "step:4"])
        if side:
            A.append([side[0], occ(*side), -0.3, "pos.f0"])
            nxt = next(((w, t) for w, t in W if t > side[1]), None)
            if nxt: A.append([nxt[0], occ(*nxt), -0.05, "pos.fe"])
            st = first({"стоп", "стопик"}, after=side[1]); tk = first({"тейк"}, after=side[1])
            if st: A.append([st[0], occ(*st), -0.1, "pos.fs"])
            if tk and (not st or tk[1] > st[1]): A.append([tk[0], occ(*tk), -0.1, "pos.ft"])
        ex = last({"тейк", "стоп", "выхожу", "выход", "забираю"})
        t_set = side[1] + 2.5 if side else 3.0
        st = first({"стоп", "стопик"}, after=side[1]) if side else None
        tk = first({"тейк"}, after=side[1]) if side else None
        if st and (not ex or st[1] < ex[1]): t_set = max(t_set, st[1] + 1.5)
        if tk and (not ex or tk[1] < ex[1]): t_set = max(t_set, tk[1] + 1.5)
        r0 = next(((w, t) for w, t in W if t >= t_set), None)
        if ex and r0 and ex[1] > r0[1]:
            A.append([r0[0], occ(*r0), -0.2, "step:6"])
            A += [[ex[0], occ(*ex), -1.0, "tgt"], [ex[0], occ(*ex), 0.0, "tgt+27"]]
        bars = tr["bars"]; R = []
        if ex and r0 and ex[1] > r0[1]:
            span = [(w, t) for w, t in W if r0[1] <= t <= ex[1]]
            for i, (w, t) in enumerate(span):          # свечи открываются по словам равномерно, последняя — на слове выхода
                k = max(1, round(bars * (i + 1) / len(span)))
                R.append([w, occ(w, t), 0.0, min(bars, k)])
            R.append([ex[0], occ(*ex), 0.0, bars])
        dep = first({"плюс", "минус"}, after=ex[1] if ex else 0)
        be = first({"безубыток"})
        cfg = {"rec": f"samples/tv_scene/{ep}/{it['id']}.mp4", "voice_dir": gdir, "lead": 0.4,
               "pill": f"СДЕЛКА №{n} · {tr['coin']} · {'ЛОНГ' if tr['side'] == 'long' else 'ШОРТ'} ×{int(tr.get('lev', 10))}",
               "trade": tr, "anchors": A, "reveal": R,
               "close_at": [ex[0], occ(*ex), 0.0] if ex else [W[-1][0], occ(*W[-1]), 0.0],
               "dep_at": [dep[0], occ(*dep), -0.1] if dep else ([ex[0], occ(*ex), 0.8] if ex else [W[-1][0], occ(*W[-1]), 0.0])}
        if be: cfg["be_at"] = [be[0], occ(*be), 0.0]
        json.dump(cfg, open(f"episodes/{ep}/scenes/t{n:02d}.json", "w"), ensure_ascii=False, indent=1)
        print(f"t{n:02d}: якорей {len(A)}, раскрытие {len(R)} точек, выход «{ex[0] if ex else '-'}»")


if __name__ == "__main__":
    main()
