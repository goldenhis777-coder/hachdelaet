# MaksFX, выпуск 5 «Не открывай сделку, пока не увидишь ЭТОТ сигнал (полный курс)» — все расчёты и примеры (УЧЕБНЫЕ).
# Запуск из корня репо: python3 episodes/obuch_e05_signal/raschety.py
# Данные: свечи BTC/USD с Kraken, уже лежат в репо (pipeline/fetch_ohlc.py, скачаны 29.11.2026):
#   data/markets/kraken_60.json  — часовые, 30.10.2026 20:00 → 29.11.2026 20:00 UTC (721 свеча)
#   data/markets/kraken_240.json — 4 часа, 01.08.2026 20:00 → 29.11.2026 20:00 UTC (721 свеча)
# Время везде UTC. На Bybit BTCUSDT цены отличаются от Kraken XBTUSD на десятки долларов — при записи TradingView
# сверить, что на BTCUSDT (Bybit) свечи складываются так же (см. facts.md, раздел 3).
#
# ПРАВИЛА СИГНАЛА (как в голосе):
#   дырка на росте: свечи A, B, C подряд, B зелёная, max(A) < min(C); зона = [max(A); min(C)].
#   дырка на падении: B красная, min(A) > max(C); зона = [max(C); min(A)].
#   дырки меньше 0,15 % цены не считаем (мелочь).
#   ждём возврата до 48 свечей; если до входа свеча ЗАКРЫЛАСЬ за дальним краем дырки — сигнал отменён.
#   вход: свеча, которая зашла в дырку, закрылась в сторону сделки (зелёная/красная) И за ближним краем дырки — вход по её закрытию.
#   стоп: на 0,1 % за дальним краем дырки. цель: 2 R (в два раза дальше стопа).
#   стоп за дырками: после входа каждая новая дырка в сторону сделки → стоп на 0,1 % за её дальний край (только ближе к цене).
import json
import os
import time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
FEE = 0.1      # % за вход и столько же за выход — тейкер Bybit, бессрочные, VIP 0 (facts.md выпуска 4)
MIN_GAP = 0.15  # %
BUF = 0.001     # 0,1 % за краем дырки


def load(iv):
    rows = json.load(open(os.path.join(ROOT, "data", "markets", f"kraken_{iv}.json")))["rows"]
    return [dict(t=r[0], o=float(r[1]), h=float(r[2]), l=float(r[3]), c=float(r[4])) for r in rows]


def T(t):
    return time.strftime("%d.%m %H:%M", time.gmtime(t))


def gaps(C, i):
    """Дырка, которая сложилась на свече i (C — третья свеча). → (side, низ, верх) или None."""
    A, B, Cc = C[i - 2], C[i - 1], C[i]
    if A["h"] < Cc["l"] and B["c"] > B["o"] and (Cc["l"] - A["h"]) / B["c"] * 100 >= MIN_GAP:
        return "up", A["h"], Cc["l"]
    if A["l"] > Cc["h"] and B["c"] < B["o"] and (A["l"] - Cc["h"]) / B["c"] * 100 >= MIN_GAP:
        return "down", Cc["h"], A["l"]
    return None


def find_entry(C, i, side, bot, top):
    for j in range(i + 1, min(i + 48, len(C))):
        k = C[j]
        if side == "up":
            if k["c"] < bot:
                return None
            if k["l"] <= top and k["c"] > k["o"] and k["c"] > top:
                return j
        else:
            if k["c"] > top:
                return None
            if k["h"] >= bot and k["c"] < k["o"] and k["c"] < bot:
                return j
    return None


def run_fixed(C, j, side, stop, R_mult=2):
    e = C[j]["c"]
    R = abs(e - stop)
    tgt = e + R_mult * R if side == "up" else e - R_mult * R
    worst = None
    for m in range(j + 1, min(j + 200, len(C))):
        c = C[m]
        if side == "up":
            if c["l"] <= stop:
                return "STOP", m, tgt, worst
            worst = c["l"] if worst is None else min(worst, c["l"])
            if c["h"] >= tgt:
                return "TP", m, tgt, worst
        else:
            if c["h"] >= stop:
                return "STOP", m, tgt, worst
            worst = c["h"] if worst is None else max(worst, c["h"])
            if c["l"] <= tgt:
                return "TP", m, tgt, worst
    return "OPEN", None, tgt, worst


def run_trail(C, j, side, stop0):
    e = C[j]["c"]
    R = abs(e - stop0)
    stop = stop0
    moves = []
    for m in range(j + 1, len(C)):
        c = C[m]
        if side == "up" and c["l"] <= stop:
            return (stop - e) / R, m, moves
        if side == "down" and c["h"] >= stop:
            return (e - stop) / R, m, moves
        if m - 2 > j:
            g = gaps(C, m)
            if g and g[0] == side:
                ns = g[1] * (1 - BUF) if side == "up" else g[2] * (1 + BUF)
                if (side == "up" and ns > stop) or (side == "down" and ns < stop):
                    stop = ns
                    moves.append((T(c["t"]), round(ns)))
    return None, None, moves


def setups(C):
    out = []
    for i in range(2, len(C)):
        g = gaps(C, i)
        if not g:
            continue
        side, bot, top = g
        j = find_entry(C, i, side, bot, top)
        if j is None:
            continue
        stop = bot * (1 - BUF) if side == "up" else top * (1 + BUF)
        res, m, tgt, worst = run_fixed(C, j, side, stop)
        out.append(dict(i=i, side=side, bot=bot, top=top, j=j, entry=C[j]["c"], stop=stop, tgt=tgt, res=res, m=m, worst=worst))
    return out


H1 = load(60)
H4 = load(240)
idx1 = {T(c["t"]): n for n, c in enumerate(H1)}
idx4 = {T(c["t"]): n for n, c in enumerate(H4)}

print("=== ПРИМЕР НА РОСТЕ (урок 5): биткоин, сентябрь 2026, 4 часа ===")
S4 = [s for s in setups(H4) if T(H4[s["i"] - 2]["t"]) == "18.09 08:00"][0]
A, B, Cc = H4[S4["i"] - 2], H4[S4["i"] - 1], H4[S4["i"]]
print(f"свечи A {T(A['t'])} (макс {A['h']:.0f}), B {T(B['t'])} (откр {B['o']:.0f} → закр {B['c']:.0f}), C {T(Cc['t'])} (мин {Cc['l']:.0f})")
print(f"дырка {S4['bot']:.0f} – {S4['top']:.0f} ({(S4['top'] - S4['bot']) / B['c'] * 100:.2f} % цены)")
for n in range(S4["i"] + 1, S4["j"] + 1):
    c = H4[n]
    inside = c["l"] <= S4["top"]
    print(f"   {T(c['t'])}  мин {c['l']:.0f}  закр {c['c']:.0f}  {'зел' if c['c'] > c['o'] else 'красн'}"
          f"{'  ← в дырке' if inside else ''}{'  ← ВХОД (закрылась выше дырки)' if n == S4['j'] else ''}")
first_touch = next(n for n in range(S4["i"] + 1, S4["j"] + 1) if H4[n]["l"] <= S4["top"])
print(f"дырка сложилась к {T(Cc['t'] + 4 * 3600)} (закрытие C), первый возврат — свеча {T(H4[first_touch]['t'])}"
      f" → через {(H4[first_touch]['t'] - (Cc['t'] + 4 * 3600)) / 3600:.0f} ч")
R4 = S4["entry"] - S4["stop"]
print(f"вход {S4['entry']:.0f} (закрытие свечи {T(H4[S4['j']]['t'])} = {T(H4[S4['j']]['t'] + 4 * 3600)}), стоп {S4['stop']:.0f}, "
      f"1 R = {R4:.0f} $ ({R4 / S4['entry'] * 100:.2f} %), цель 2 R = {S4['tgt']:.0f}")
print(f"итог: {S4['res']} на свече {T(H4[S4['m']]['t'])} (макс {H4[S4['m']]['h']:.0f});"
      f" от входа до цели ≈ {(H4[S4['m']]['t'] + 4 * 3600 - (H4[S4['j']]['t'] + 4 * 3600)) / 3600:.0f} ч")

print("\n=== ПРИМЕР НА ПАДЕНИИ (уроки 5, 6, 7): биткоин, ноябрь 2026, 1 час ===")
S1 = [s for s in setups(H1) if T(H1[s["i"] - 2]["t"]) == "08.11 20:00"][0]
A, B, Cc = H1[S1["i"] - 2], H1[S1["i"] - 1], H1[S1["i"]]
print(f"свечи A {T(A['t'])} (мин {A['l']:.0f}), B {T(B['t'])} (откр {B['o']:.0f} → закр {B['c']:.0f}, мин {B['l']:.0f}), C {T(Cc['t'])} (макс {Cc['h']:.0f})")
print(f"большая красная свеча B: {B['o'] - B['c']:.0f} $ от открытия до закрытия ({(B['o'] - B['c']) / B['o'] * 100:.2f} %)")
print(f"дырка {S1['bot']:.0f} – {S1['top']:.0f} ({(S1['top'] - S1['bot']) / B['c'] * 100:.2f} %), середина {(S1['bot'] + S1['top']) / 2:.0f}")
chase = B["c"]
nxt = H1[S1["i"] + 1]
print(f"ошибка 1: продал вдогонку на закрытии B по {chase:.0f}; свеча {T(nxt['t'])} макс {nxt['h']:.0f} → "
      f"+{nxt['h'] - chase:.0f} $ против ({(nxt['h'] - chase) / chase * 100:.2f} %), через {(nxt['t'] + 3600 - (B['t'] + 3600)) / 3600:.0f} ч после закрытия B")
for n in range(S1["i"] + 1, S1["j"] + 1):
    c = H1[n]
    print(f"   {T(c['t'])}  макс {c['h']:.0f}  закр {c['c']:.0f}  {'зел' if c['c'] > c['o'] else 'красн'}"
          f"{'  ← ВХОД (красная, закрылась под дыркой)' if n == S1['j'] else '  (закрылась внутри/выше низа дырки)'}")
print(f"внутри дырки до входа: {S1['j'] - S1['i'] - 1} свечей (часов), ни одна не закрылась ниже {S1['bot']:.0f}")
R1 = S1["stop"] - S1["entry"]
print(f"вход {S1['entry']:.0f} (закрытие {T(H1[S1['j']]['t'] + 3600)}), стоп {S1['stop']:.0f}, 1 R = {R1:.0f} $ ({R1 / S1['entry'] * 100:.2f} %), цель {S1['tgt']:.0f}")
peak_n = max(range(S1["j"] + 1, S1["m"]), key=lambda n: H1[n]["h"])
mid = (S1["bot"] + S1["top"]) / 2
print(f"после входа цена вернулась в дырку: макс {H1[peak_n]['h']:.0f} на свече {T(H1[peak_n]['t'])} — "
      f"{'ВЫШЕ' if H1[peak_n]['h'] > mid else 'ниже'} середины {mid:.0f}; до стопа не хватило {S1['stop'] - H1[peak_n]['h']:.0f} $")
print(f"ошибка 2: стоп посередине дырки ({mid:.0f}) выбило бы на свече {T(H1[peak_n]['t'])}, а сделка со стопом за дыркой дошла до цели")
print(f"итог: {S1['res']} на свече {T(H1[S1['m']]['t'])}; от входа ≈ {(H1[S1['m']]['t'] - H1[S1['j']]['t']) / 3600 / 24:.1f} сут")

print("\n=== УРОК 6: стоп за каждой новой дыркой (тот же пример) ===")
r_tr, m_tr, moves = run_trail(H1, S1["j"], "down", S1["stop"])
print(f"переносов стопа: {len(moves)} → {moves}")
print(f"выход по стопу на свече {T(H1[m_tr]['t'])}: {r_tr:+.2f} R (против +2 R с фиксированной целью);"
      f" от входа ≈ {(H1[m_tr]['t'] - H1[S1['j']]['t']) / 3600 / 24:.1f} сут")
half = (2 + r_tr) / 2
print(f"половина на 2 R + половина стопом за дырками: {half:+.2f} R")

S2 = [s for s in setups(H1) if T(H1[s["i"] - 2]["t"]) == "14.11 13:00"][0]
r2, m2, mv2 = run_trail(H1, S2["j"], "down", S2["stop"])
print(f"\nобратный случай: дырка {T(H1[S2['i'] - 2]['t'])}, вход {T(H1[S2['j']]['t'])} по {S2['entry']:.0f}, стоп {S2['stop']:.0f}")
print(f"  цель 2 R: {S2['res']} на свече {T(H1[S2['m']]['t'])} — через {(H1[S2['m']]['t'] - H1[S2['j']]['t']) / 3600:.0f} ч после входа")
print(f"  стоп за дырками: переносы {mv2}, выход {T(H1[m2]['t'])}: {r2:+.2f} R («почти в ноль»)")
print(f"  половина на 2 R + половина стопом за дырками: {(2 + r2) / 2:+.2f} R")

print("\n=== УРОК 7, ошибка 3: весь ноябрь (часовой биткоин; дырки, сложившиеся с 01.11 00:00 по 29.11 20:00 UTC) ===")
NOV1 = H1[idx1["01.11 00:00"]]["t"]
allS = [s for s in setups(H1) if H1[s["i"] - 2]["t"] >= NOV1]
for side, name in (("down", "дырки ВНИЗ (по движению рынка)"), ("up", "дырки ВВЕРХ (против движения)")):
    ss = [s for s in allS if s["side"] == side]
    tp = [s for s in ss if s["res"] == "TP"]
    st = [s for s in ss if s["res"] == "STOP"]
    op = [s for s in ss if s["res"] == "OPEN"]
    gross = 2 * len(tp) - len(st)
    # комиссия в R: 0,2 % (вход + выход) / расстояние до стопа в %
    fee_r = [2 * FEE / (abs(s["entry"] - s["stop"]) / s["entry"] * 100) for s in tp + st]
    net = gross - sum(fee_r)
    print(f"{name}: сигналов {len(ss)}, дошли до цели {len(tp)}, стоп {len(st)}, не закрыта к концу данных {len(op)}")
    print(f"   итог без комиссии {gross:+d} R; комиссия 0,2 % за круг ≈ {sum(fee_r) / len(fee_r):.2f} R на сделку → с комиссией ≈ {net:+.1f} R")
print("Сделки считаются независимо (могут пересекаться по времени). Месяц — малая выборка; это иллюстрация, не проверка стратегии.")
o = H1[idx1["01.11 00:00"]]["o"]
print(f"Рынок за ноябрь (часовые): открытие 01.11 00:00 = {o:.0f}, закрытие 29.11 20:00 = {H1[-1]['c']:.0f}"
      f" → {(H1[-1]['c'] / o - 1) * 100:.1f} % («минус двадцать с лишним процентов»)")

print("\n=== УРОК 7, ошибка 3: минутный график и комиссия ===")
for stop_pct in (0.1, 0.6, 1.8):
    print(f"стоп {stop_pct} % → комиссия {2 * FEE:.1f} % за вход и выход = {2 * FEE / stop_pct:.2f} R")
print("на минутке: стоп 0,1 % (учебный пример) → комиссия 0,2 % = 2 R, то есть в 2 раза больше всего риска в сделке")

print("\n=== УРОК 4: размер сделки от стопа (одной фразой, учебный пример) ===")
acc, risk = 1000.0, 0.01
for stop_pct in (round(R1 / S1["entry"] * 100, 2),):
    size = acc * risk / stop_pct * 100
    print(f"счёт {acc:.0f} $, 1 R = {acc * risk:.0f} $, стоп {stop_pct} % → сделка {size:.0f} $ (без комиссии); "
          f"с комиссией: {acc * risk / (stop_pct + 2 * FEE) * 100:.0f} $")
