"""Челлендж «24 часа разгоняю $100» (повтор формата Digahka по-нашему) — честный счёт сделок по настоящим ценам Kraken.

Седой — ИИ-ведущий, сам не торгует: депозит учебный (виртуальный), но правила зафиксированы в episodes/<ep>/challenge.json
ДО старта (коммит виден в истории), а каждая сделка считается по настоящим минутным свечам Kraken. Итог — какой выйдет.

  python3 pipeline/challenge.py fetch [<ep> ...]   — докачать минутки (1m за 12 ч, 5m за 60 ч) в data/challenge/<ep>/<COIN>.json
                                                    (workflow challenge.yml каждый час, пока идёт окно ±3 ч)
  python3 pipeline/challenge.py sim <ep> [--from ISO --hours N]  — прогнать правила, напечатать сделки, записать trades.json

Свеча: [время_unix_начала, open, high, low, close, volume]. Минуты собираем в 5-минутки сами (так стоп/тейк внутри 5-минутки
решаются по минутам; если в одной минуте задеты и стоп, и тейк — считаем стоп, в нашу же невыгоду).
"""
import math, glob, json, os, sys, time, urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEWS = []
FEE = [0.0005]                                                    # комиссия за сторону (из rules.fee_pct при прогоне)


def iso(t): return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M")
def ts(s): return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())


def load_cfg(ep): return json.load(open(os.path.join(ROOT, "episodes", ep, "challenge.json"), encoding="utf-8"))


def kraken(pair, iv):
    url = f"https://api.kraken.com/0/public/OHLC?pair={pair}&interval={iv}"
    req = urllib.request.Request(url, headers={"User-Agent": "hachdelaet-pipeline/1.0"})
    with urllib.request.urlopen(req, timeout=60) as f: d = json.load(f)
    if d.get("error"): raise RuntimeError(f"{pair} {iv}: {d['error']}")
    rows = next(v for k, v in d["result"].items() if k != "last")
    return [[int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[6])] for r in rows]


def fetch(ep, force=False):
    cfg = load_cfg(ep); t0 = ts(cfg["start_utc"]); t1 = t0 + cfg["hours"] * 3600; now = time.time()
    if not force and not (t0 - 3 * 86400 <= now <= t1 + 3 * 3600): print(f"{ep}: вне окна — пропуск"); return
    out = os.path.join(ROOT, "data", "challenge", ep); os.makedirs(out, exist_ok=True)
    for coin, pair in cfg["pairs"].items():
        path = os.path.join(out, coin + ".json")
        old = json.load(open(path)) if os.path.exists(path) else {"m1": {}, "m5": {}}
        for iv, key in ((1, "m1"), (5, "m5")):
            rows = kraken(pair, iv); time.sleep(1.2)
            for r in rows[:-1]:                                   # последняя свеча ещё не закрыта
                old[key][str(r[0])] = r[1:]
        old.update({"pair": pair, "source": "Kraken public OHLC", "fetched": int(now)})
        json.dump(old, open(path, "w"), separators=(",", ":"))
        m1 = sorted(map(int, old["m1"]))
        print(f"::notice::{ep} {coin}: минуток {len(m1)} ({iso(m1[0])} → {iso(m1[-1])}), 5-минуток {len(old['m5'])}")


def candles(ep, coin):
    d = json.load(open(os.path.join(ROOT, "data", "challenge", ep, coin + ".json")))
    m1 = {int(k): v for k, v in d["m1"].items()}; m5 = {int(k): v for k, v in d["m5"].items()}
    # 5-минутки: из минуток, где они есть (точнее), иначе — готовые 5m Kraken
    agg = {}
    for t, (o, h, l, c, v) in sorted(m1.items()):
        b = t - t % 300; a = agg.get(b)
        agg[b] = [o, h, l, c, v] if a is None else [a[0], max(a[1], h), min(a[2], l), c, a[4] + v]
    full = {b for b in agg if all((b + 60 * i) in m1 for i in range(5))}
    bars = {**m5, **{b: agg[b] for b in full}}
    return dict(sorted(bars.items())), m1


def manage(pos, t, data, R):
    """Провести открытую позицию через 5-минутку t (по минуткам): стоп/тейк/время/безубыток/новости/фиксация на откате."""
    m1 = data[pos["coin"]][1]; bar5 = data[pos["coin"]][0].get(t)
    mins = [(t + 60 * i, m1.get(t + 60 * i)) for i in range(5)]
    mins = [(tt, x) for tt, x in mins if x] or ([(t, bar5)] if bar5 else [])
    L = pos["side"] == "long"; r1 = abs(pos["entry"] - pos["stop0"])
    for tt, (o, h, l, c, v) in mins:
        hit_s = (l <= pos["stop"]) if L else (h >= pos["stop"])
        hit_t = (h >= pos["take"]) if L else (l <= pos["take"])
        if hit_s: close(pos, tt, pos["stop"], "безубыток" if pos["stop"] == pos["entry"] else "стоп"); return
        if hit_t: close(pos, tt, pos["take"], "тейк"); return
        if tt + 60 - pos["t_in"] >= R["max_hold_min"] * 60: close(pos, tt + 60, c, "время"); return
        pos["mfe"] = max(pos.get("mfe", 0.0), ((h - pos["entry"]) if L else (pos["entry"] - l)) / r1)
        if R.get("be_after_r") and pos["mfe"] >= R["be_after_r"]: pos["stop"] = pos["entry"]           # стоп в безубыток
        for T in NEWS:                                         # перед важными новостями: в плюсе — закрыть руками
            tf = T - R.get("news_fix_min", 10) * 60
            if tt <= tf < tt + 60 and ((c - pos["entry"]) if L else (pos["entry"] - c)) > 0: close(pos, tt + 60, c, "перед новостями"); return
    lv = ([(pos["obst"], "фиксация у уровня")] if pos.get("obst") and R.get("fix_at_level") else []) + \
         ([(x, "фиксация у круглого числа") for x in pos.get("rounds", [])] if R.get("fix_at_round") else [])
    if bar5 and t >= pos["t_in"]:                              # упёрлись в уровень / круглое число и не пробили — фиксируем плюс
        inprof = (bar5[3] - pos["entry"]) if L else (pos["entry"] - bar5[3])
        for ob, why in lv:
            touch = bar5[1] >= ob * (1 - 0.0005) if L else bar5[2] <= ob * (1 + 0.0005)
            held = bar5[3] < ob if L else bar5[3] > ob
            if touch and held and inprof / pos["entry"] > 3 * FEE[0]: close(pos, t + 300, bar5[3], why); return
        nm = R.get("no_move_min")                              # сделка не пошла: за N минут не дала и полстопа, а сейчас в минусе — выходим
        if nm and t + 300 - pos["t_in"] >= nm * 60 and pos.get("mfe", 0) < 0.5 and inprof < 0: close(pos, t + 300, bar5[3], "не пошла"); return   # плюс больше комиссий
    if bar5 and R.get("fix_after_r") and pos.get("mfe", 0) >= R["fix_after_r"] and t >= pos["t_in"]:
        if (bar5[3] < bar5[0]) if L else (bar5[3] > bar5[0]): close(pos, t + 300, bar5[3], "фиксация на откате")


def sim(ep, t_from=None, hours=None, verbose=True):
    cfg = load_cfg(ep); R = cfg["rules"]; FEE[0] = R["fee_pct"] / 100
    NEWS[:] = [ts(x) for x in R.get("news_utc", [])]
    t0 = ts(t_from) if t_from else ts(cfg["start_utc"]); t1 = t0 + (hours or cfg["hours"]) * 3600
    data = {c: candles(ep, c) for c in cfg["pairs"]}
    dep = float(cfg["deposit"]); trades = []; opened = []; N = R["range_bars"]; MAXO = R.get("max_open", 1); done = False
    grid = sorted({t for c in data for t in data[c][0] if t0 <= t < t1})   # все 5-минутки окна по времени
    for t in grid:
        for pos in [p for p in opened if not p.get("t_out")]: manage(pos, t, data, R)
        if R.get("sync_fix") and any(p.get("t_out") and "dep_after" not in p and p["pnl"] > 0 for p in opened):
            for pos in [p for p in opened if not p.get("t_out")]:   # рынок ходит вместе: одну закрыли в плюс — вторую в плюсе тоже фиксируем
                b5 = data[pos["coin"]][0].get(t)
                if b5 and ((b5[3] - pos["entry"]) if pos["side"] == "long" else (pos["entry"] - b5[3])) > 0: close(pos, t + 300, b5[3], "фиксация вместе")
        for pos in sorted([p for p in opened if p.get("t_out") and "dep_after" not in p], key=lambda p: p["t_out"]):
            pos["stop_final"] = pos["stop"]; pos["stop"] = pos["stop0"]        # в отчёте — исходный стоп; куда переехал — stop_final
            dep += pos["pnl"]; pos["dep_after"] = round(dep, 2); trades.append(pos)
        live = [p for p in opened if not p.get("t_out")]
        if dep < R["stop_if_below"]: done = True                   # слив — новых нет
        if R.get("stop_after_first_stop_in_profit") and any(p["why"] == "стоп" and p["dep_before"] > cfg["deposit"] for p in trades):
            done = True                                            # день в плюсе и поймали стоп — заканчиваем (как Дигашка: «торгуем до первого стопа»)
        if done or len(opened) >= R["max_trades"] or t + 300 > t1 - R["no_new_last_min"] * 60: continue
        if any(T - R.get("news_pause_min", [30, 15])[0] * 60 <= t + 300 < T + R.get("news_pause_min", [30, 15])[1] * 60 for T in NEWS): continue
        sig = []
        for coin, (bars, _) in data.items():
            if any(p["coin"] == coin for p in live): continue     # по монете — одна позиция
            b = bars.get(t); prev = [bars.get(t - 300 * (k + 1)) for k in range(N)]
            if not b or any(p is None for p in prev): continue
            hi = max(p[1] for p in prev); lo = min(p[2] for p in prev); width = (hi - lo) / b[3]
            o, h, l, c, v = b; vavg = sum(p[4] for p in prev) / N; body = abs(c - o) / max(h - l, 1e-12)
            if width > R["max_range_pct"] / 100 or vavg <= 0 or v < R["vol_mult"] * vavg or body < R["min_body"]: continue
            side = "long" if c > hi else "short" if c < lo else None
            if not side: continue
            lvl = hi if side == "long" else lo
            stop = lvl - R["stop_in_range"] * (hi - lo) if side == "long" else lvl + R["stop_in_range"] * (hi - lo)
            if R.get("stop_mode") == "atr":                     # за уровень на «шум» монеты: ATR(14) 5-минуток
                tr = [max(q[1], pq[3]) - min(q[2], pq[3]) for q, pq in zip(prev[:14], prev[1:15])]
                atr = sum(tr) / len(tr); stop = lvl - R.get("atr_mult", 1.0) * atr if side == "long" else lvl + R.get("atr_mult", 1.0) * atr
            elif R.get("stop_mode") == "candle":                # за начало пробойной свечи (её лой/хай)
                stop = l * (1 - 0.0005) if side == "long" else h * (1 + 0.0005)
            if R.get("stop_mode") == "strong":                  # за сильный уровень: где цена разворачивалась ≥2 раз за сутки (фракталы 5m)
                hist = sorted((tt, q) for tt, q in bars.items() if t - 86400 <= tt <= t)
                ext = [q[2] if side == "long" else q[1] for _, q in hist]
                piv = [ext[i] for i in range(2, len(ext) - 2)
                       if (ext[i] <= min(ext[i - 2:i + 3]) if side == "long" else ext[i] >= max(ext[i - 2:i + 3]))]
                tol = R.get("level_tol_pct", 0.15) / 100; near, far = R["min_stop_pct"] / 100, R.get("max_stop_pct", 1.0) / 100
                cands = sorted({x for x in piv if (c * (1 - far) <= x <= c * (1 - near)) if side == "long"} |
                               {x for x in piv if (c * (1 + near) <= x <= c * (1 + far)) if side == "short"}, reverse=(side == "long"))
                strong = next((x for x in cands if sum(abs(y - x) <= x * tol for y in piv) >= 2), None)   # ближайший сильный
                if strong is None: continue                         # сильного уровня в пределах 1 % нет — сделку не берём
                buf = R.get("stop_buffer_pct", 0.1) / 100
                stop = strong * (1 - buf) if side == "long" else strong * (1 + buf)
            if R.get("stop_fixed_pct"):                         # стоп всегда на одном расстоянии от входа (одна и та же потеря на стопе)
                stop = c * (1 - R["stop_fixed_pct"] / 100) if side == "long" else c * (1 + R["stop_fixed_pct"] / 100)
            dist = abs(c - stop) / c
            if R.get("max_stop_pct") and dist > R["max_stop_pct"] / 100: continue   # уровень слишком далеко — сделку не берём
            if dist < R["min_stop_pct"] / 100:
                stop = c * (1 - R["min_stop_pct"] / 100) if side == "long" else c * (1 + R["min_stop_pct"] / 100); dist = R["min_stop_pct"] / 100
            sig.append((v / vavg, coin, side, c, stop, dist, lvl, hi, lo))
        for score, coin, side, c, stop, dist, lvl, hi, lo in sorted(sig, reverse=True):   # сильнее всплеск объёма — раньше
            if len(live) >= MAXO or len(opened) >= R["max_trades"]: break
            used = sum(p["notional"] for p in live); room = dep * R["max_leverage"] - used   # маржа: всё вместе не больше депозит × плечо
            risk = dep * R["risk_pct"] / 100; notional = min(risk / dist, dep * R["max_leverage"], room)
            if R.get("fixed_lev"): notional = min(dep * R["fixed_lev"], room)   # как Дигашка: всегда одно плечо на весь депозит
            if notional < dep * 0.5: continue                       # маржи почти не осталось — пропуск
            take = c + R["rr"] * (c - stop) if side == "long" else c - R["rr"] * (stop - c)
            day = [b for tt, b in data[coin][0].items() if t - 86400 < tt <= t]
            obst = (max(b[1] for b in day) if side == "long" else min(b[2] for b in day)) if day else None
            if obst is not None and not ((c < obst < take) if side == "long" else (take < obst < c)): obst = None   # уровень между входом и тейком
            step = 10 ** round(math.log10(c * 0.01))             # «круглые» цены: шаг ≈ 1 % цены (BTC 1000, ETH 10, SOL 1, XRP 0,01, DOGE 0,001)
            k0, k1 = sorted((c / step, take / step))
            rounds = [round(k * step, 10) for k in range(math.floor(k0) + 1, math.ceil(k1))]
            pos = {"n": len(opened) + 1, "obst": obst, "rounds": rounds if side == "long" else rounds[::-1], "coin": coin, "side": side, "t_sig": t, "t_in": t + 300, "entry": c, "stop": stop, "stop0": stop,
                   "take": take, "level": lvl, "range": [lo, hi], "notional": round(notional, 2), "lev": round(notional / dep, 1),
                   "dep_before": round(dep, 2), "vol_x": round(score, 1), "open_with": [p["n"] for p in live]}
            opened.append(pos); live.append(pos)
    for pos in [p for p in opened if not p.get("t_out")]:          # конец суток — закрыть по рынку
        bars = data[pos["coin"]][0]; last = max(tt for tt in bars if tt < t1); close(pos, t1, bars[last][3], "конец суток")
    for pos in sorted([p for p in opened if "dep_after" not in p], key=lambda p: p["t_out"]):
        pos["stop_final"] = pos["stop"]; pos["stop"] = pos["stop0"]; dep += pos["pnl"]; pos["dep_after"] = round(dep, 2); trades.append(pos)
    trades.sort(key=lambda p: p["n"])
    if verbose:
        print(f"окно {iso(t0)} → {iso(t1)} UTC, депозит {cfg['deposit']} → {dep:.2f}, сделок {len(trades)}, одновременно до {MAXO}")
        for p in trades:
            print(f"  №{p['n']} {p['coin']:4s} {p['side']:5s} вход {iso(p['t_in'])} по {p['entry']:.6g}, стоп {p['stop']:.6g}, тейк {p['take']:.6g}, "
                  f"x{p['lev']}{' (вместе с №' + ','.join(map(str, p['open_with'])) + ')' if p['open_with'] else ''} → {p['why']} {iso(p['t_out'])} "
                  f"по {p['exit']:.6g}: {p['pnl']:+.2f}$ ⇒ {p['dep_after']:.2f}$")
    return trades, dep


def close(p, t, px, why):
    R_fee = FEE[0]
    move = (px - p["entry"]) / p["entry"] * (1 if p["side"] == "long" else -1)
    fee = p["notional"] * R_fee * 2
    p.update({"t_out": t, "exit": px, "why": why, "move_pct": round(move * 100, 3), "fee": round(fee, 2), "pnl": round(p["notional"] * move - fee, 2)})


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "fetch"
    if cmd == "fetch":
        eps = sys.argv[2:] or [os.path.basename(os.path.dirname(f)) for f in glob.glob(os.path.join(ROOT, "episodes", "*", "challenge.json"))]
        for ep in eps: fetch(ep, force="--force" in sys.argv)
    elif cmd == "sim":
        ep = sys.argv[2]; a = sys.argv
        fr = a[a.index("--from") + 1] if "--from" in a else None; hr = float(a[a.index("--hours") + 1]) if "--hours" in a else None
        trades, dep = sim(ep, fr, hr)
        if not fr:
            json.dump({"deposit_end": round(dep, 2), "trades": trades}, open(os.path.join(ROOT, "episodes", ep, "trades.json"), "w"),
                      ensure_ascii=False, indent=1)
