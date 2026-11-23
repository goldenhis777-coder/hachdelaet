"""Звук слотов для 1123 по разметке analyze.py: спины/остановки/затяжки + выигрыши по росту баланса.
python3 episodes/slots_1123/make_sfx.py events.json sfx.wav wins.json"""
import json, sys, os, wave
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "pipeline"))
from slot_sfx import SR, click, whoosh, tick, thunk, riser, fail, chime, put, rng

ev = json.load(open(sys.argv[1]))
spins, bal = ev["spins"], ev.get("balance_clean") or ev["balance"]
for sp in spins:   # затяжка = последний (самый правый) барабан крутится заметно дольше остальных
    st = sp["stops"]; srt = sorted(st); gap = srt[-1] - srt[-2]
    sp["tease"] = bool(1.5 <= gap <= 5 and st.index(max(st)) == len(st) - 1)
HITS = json.load(open(os.path.join(os.path.dirname(__file__), "bonus_hits.json"))) if os.path.exists(os.path.join(os.path.dirname(__file__), "bonus_hits.json")) else []
total = 1538.8


def bet_at(t):
    """Ставка = типичное списание баланса за последние ~90 с."""
    ds = [round(bal[i - 1][1] - bal[i][1], 2) for i in range(1, len(bal))
          if bal[i][2] == bal[i - 1][2] and t - 90 <= bal[i][0] <= t and 0 < bal[i - 1][1] - bal[i][1] < 2000]
    if not ds: return 16.0
    vals, cnt = np.unique(ds, return_counts=True)
    return float(vals[np.argmax(cnt)])


wins = []
for i in range(1, len(bal)):
    t, v, slot = bal[i]; pv = bal[i - 1][1]
    if bal[i - 1][2] != slot or v <= pv: continue
    amt = round(v - pv, 2); b = bet_at(t)
    if amt > 3000 * b: continue                      # OCR-мусор
    prev_spin = [s for s in spins if s["slot"] == slot and max(s["stops"]) <= t + 0.3]
    tt = t
    if prev_spin and t - max(prev_spin[-1]["stops"]) < 3: tt = max(prev_spin[-1]["stops"]) + 0.25
    x = amt / b
    wins.append({"t": round(tt, 2), "credit_t": t, "slot": slot, "amount": amt, "bet": b, "x": round(x, 1),
                 "level": 0 if x < 1 else (1 if x < 10 else 2)})

tr = np.zeros(int((total + 3) * SR))
for sp in spins:
    t0, stops = sp["start"], sp["stops"]
    put(tr, t0 - 0.05, click(), 0.8); put(tr, t0, whoosh(), 0.8)
    order = sorted(range(len(stops)), key=lambda r: stops[r])
    for r, ts in enumerate(stops):
        t = t0 + 0.05 + r * 0.013
        while t < ts - 0.02:
            put(tr, t + rng.uniform(-0.004, 0.004), tick(), 0.18); t += 1 / 17
        put(tr, ts, thunk(min(r, 5)), 0.85)
    if sp["tease"]:
        s = sorted(stops)
        put(tr, s[-2] + 0.05, riser(s[-1] - s[-2] - 0.05))
for h in HITS:                                         # заметные выигрыши внутри бонусок (по счётчику бонуса)
    put(tr, h[0], chime(h[1]))
win_t = [w["t"] for w in wins]
for w in wins:
    put(tr, w["t"], chime(w["level"]))
    if w["level"] == 2:                                   # крупный выигрыш — второй, более длинный звон монет
        put(tr, w["t"] + 1.2, chime(2), 0.8)
for sp in spins:
    if sp["tease"] and not any(0 <= t - max(sp["stops"]) < 1.5 for t in win_t):
        put(tr, max(sp["stops"]) + 0.15, fail())
tr = tr[:int(total * SR)]
tr = tr / max(1e-6, np.abs(tr).max()) * 0.7
with wave.open(sys.argv[2], "wb") as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR)
    f.writeframes((tr * 32767).astype(np.int16).tobytes())
json.dump(wins, open(sys.argv[3], "w"), ensure_ascii=False, indent=0)
print(f"спинов {len(spins)}, выигрышей {len(wins)} (крупных ≥10x: {sum(w['level'] == 2 for w in wins)}) → {sys.argv[2]}")
