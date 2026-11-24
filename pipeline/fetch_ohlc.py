"""Свечи BTC/USD с Kraken (публичный API, без ключа) → data/markets/kraken_<interval>.json
interval в минутах: 10080 (неделя, ~13 лет), 1440 (день, ~2 года), 240 (4 часа, ~120 дней), 60 (час, ~30 дней).
Формат строки: [time_unix, open, high, low, close, vwap, volume, count]."""
import json, os, sys, time, urllib.request
os.makedirs("data/markets", exist_ok=True)
for iv in (10080, 1440, 240, 60):
    url = f"https://api.kraken.com/0/public/OHLC?pair=XBTUSD&interval={iv}"
    req = urllib.request.Request(url, headers={"User-Agent": "hachdelaet-pipeline/1.0"})
    with urllib.request.urlopen(req, timeout=60) as f: d = json.load(f)
    if d.get("error"): sys.exit(f"::error::{iv}: {d['error']}")
    rows = next(v for k, v in d["result"].items() if k != "last")
    json.dump({"pair": "XBTUSD", "source": "Kraken", "interval_min": iv, "fetched": int(time.time()), "rows": rows},
              open(f"data/markets/kraken_{iv}.json", "w"))
    print(f"::notice::{iv}m: {len(rows)} свечей, {time.strftime('%Y-%m-%d', time.gmtime(rows[0][0]))} → {time.strftime('%Y-%m-%d %H:%M', time.gmtime(rows[-1][0]))}")
