"""Задания записи TradingView (tv_scene) по сделкам челленджа: каждая закрытая сделка — отдельная сцена
(коридор → уровни → свеча пробоя → позиция со стопом и тейком → курсор у выхода). Будущее прячет сборка сцены (challenge_trade.py).

    python3 pipeline/challenge_scenes.py markets_04 [--upto ISO]   → episodes/<ep>/trades_live.json + jobs/tv_scene/<ep>_trades.json

Закрытые сделки дальше не меняются (правила идут по времени), поэтому сцены можно писать, пока окно ещё идёт.
Уже записанные (есть samples/tv_scene/<ep>/<id>.json) tv_scene пропустит сам."""
import json, math, os, sys, datetime as D
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import challenge as C

SYM = {"BTC": ("KRAKEN:BTCUSD", "BTCUSD"), "ETH": ("KRAKEN:ETHUSD", "ETHUSD"), "SOL": ("KRAKEN:SOLUSD", "SOLUSD"),
       "XRP": ("KRAKEN:XRPUSD", "XRPUSD"), "DOGE": ("KRAKEN:DOGEUSD", "DOGEUSD")}
tm = lambda t: D.datetime.fromtimestamp(t, D.UTC).strftime("%Y-%m-%d %H:%M")


def main():
    ep = sys.argv[1]; cfg = C.load_cfg(ep); t0 = C.ts(cfg["start_utc"]); t_end = t0 + cfg["hours"] * 3600
    upto = C.ts(sys.argv[sys.argv.index("--upto") + 1]) if "--upto" in sys.argv else min(t_end, int(D.datetime.now(D.UTC).timestamp()) // 300 * 300 - 300)
    trades, dep = C.sim(ep, cfg["start_utc"], (upto - t0) / 3600, verbose=True)
    done = [p for p in trades if p["why"] != "конец суток" or upto >= t_end]     # «конец суток» до конца окна — сделка ещё открыта
    json.dump({"upto": tm(upto), "final": upto >= t_end, "deposit": round(dep, 2), "trades": done},
              open(f"episodes/{ep}/trades_live.json", "w"), ensure_ascii=False, indent=1)
    items = []
    for p in done:
        coin = p["coin"]; bars, _ = C.candles(ep, coin); L = p["side"] == "long"
        t_in, t_sig = p["t_in"], p["t_sig"]; t_exit_bar = p["t_out"] // 300 * 300
        if p["t_out"] % 300 == 0: t_exit_bar -= 300                    # выход ровно по закрытию свечи — это предыдущая свеча
        dur = max(1, (t_exit_bar - t_in) // 300 + 1); k = (dur + 3) / 30
        right = min(0.78, (0.95 + 0.05 * k) / (1 + k)); v_from = t_in - 30 * 300
        win = [b for t, b in bars.items() if v_from <= t <= t_exit_bar]
        lo = min([b[2] for b in win] + [p["stop"], p["take"]]); hi = max([b[1] for b in win] + [p["stop"], p["take"]])
        pad = (hi - lo) * 0.08; lo_r, hi_r = p["range"]
        mid = (lo_r + hi_r) / 2; sym, pair = SYM[coin]
        items.append({"id": f"t{p['n']:02d}_{coin.lower()}_{p['side']}", "symbol": sym, "pair": pair, "interval": "5",
                      "view": {"from": tm(v_from), "to": tm(t_in), "left": 0.05, "right": round(right, 3), "lo": round(lo - pad, 8), "hi": round(hi + pad, 8)},
                      "steps": [{"do": "hold", "sec": 0.5},
                                {"do": "point", "at": [tm(t_sig - 3600), mid], "sec": 0.8},
                                {"do": "hline", "price": lo_r, "at": [tm(t_sig - 1800), lo_r]},
                                {"do": "hline", "price": hi_r, "at": [tm(t_sig - 1200), hi_r]},
                                {"do": "point", "at": [tm(t_sig), "high" if L else "low"], "sec": 0.7, "hold": 0.3},
                                {"do": "position", "side": p["side"], "at": tm(t_in), "entry": p["entry"], "take": p["take"], "stop": p["stop"]},
                                {"do": "away", "x": 0.5, "y": 0.18},
                                {"do": "hold", "sec": 1.0},
                                {"do": "point", "at": [tm(t_exit_bar), p["exit"]], "sec": 0.9, "hold": 0.6},
                                {"do": "hold", "sec": 1.0}],
                      "trade": {k2: p[k2] for k2 in ("n", "coin", "side", "entry", "stop", "take", "exit", "why", "pnl", "dep_before", "dep_after", "lev")}
                               | {"t_in": tm(t_in), "t_out": tm(p["t_out"]), "bars": dur}})
    job = {"out_dir": f"samples/tv_scene/{ep}", "items": items}
    json.dump(job, open(f"jobs/tv_scene/{ep}_trades.json", "w"), ensure_ascii=False, indent=1)
    print(f"сцен {len(items)} (закрытых сделок до {tm(upto)} UTC), депозит {dep:.2f}")


if __name__ == "__main__":
    main()
