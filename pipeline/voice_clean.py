#!/usr/bin/env python3
"""Чистка черновой озвучки по сценарию: убирает дубли (перезапуски фраз), оговорки, мусор между дублями и лишние паузы.

    python3 pipeline/voice_clean.py --audio raw.m4a --stt samples/stt/<x>.json --script episodes/<ep>/script.md \
        --out out/voice_clean [--max-gap 0.35] [--keep-gap 0.55]

Логика:
  1. Слова из расшифровки (faster-whisper, word_timestamps, condition_on_previous_text=false) режутся на «фразы»
     по паузам; каждая фраза сопоставляется со сценарием (индексы слов сценария).
  2. Если следующая фраза начинается в сценарии раньше, чем закончилась предыдущая, — диктор перезапустил:
     оставляем ПОСЛЕДНИЙ дубль, у предыдущего вырезаем всё от точки, с которой начался перезапуск.
  3. Фразы, которых нет в сценарии («так, ещё раз», «блин»), — вырезаем (в отчёте помечены, можно вернуть).
  4. Паузы между оставленными кусками длиннее --keep-gap сокращаются до --max-gap. Границы реза ставятся в тишину
     по огибающей громкости, на стыках — короткий кроссфейд.
Выход: <out>.wav (48 кГц), <out>.mp3, <out>_report.md (что вырезано, с таймкодами исходника, и где текст разошёлся со сценарием).
"""
import argparse, difflib, json, re, subprocess
import numpy as np

SR = 48000


def norm(w):
    w = w.lower().replace("ё", "е")
    return re.sub(r"[^\wа-я0-9]", "", w)


def script_words(path):
    s = open(path, encoding="utf-8").read()
    if "## Хук" in s:
        s = s[s.index("## Хук"):]
    s = re.sub(r"<!--.*?-->", " ", s, flags=re.S)
    s = re.sub(r"^#.*$", " ", s, flags=re.M)
    out = []
    for w in s.split():
        n = norm(w)
        out += ["и", "так"] if n == "итак" else ([n] if n else [])  # whisper пишет «и так»
    return out


def tc(t):
    m, s = divmod(max(t, 0), 60)
    return f"{int(m)}:{s:05.2f}"


def load(path, sr):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def envelope_db(x, sr, win=0.02):
    f = int(sr * win)
    n = len(x) // f
    r = np.sqrt((x[:n * f].reshape(n, f) ** 2).mean(1)) + 1e-9
    return 20 * np.log10(r), win


def quiet_point(db, win, t0, t1, thr):
    """Самая тихая точка в [t0, t1] (сек) — сюда ставим рез."""
    a, b = int(max(t0, 0) / win), int(max(t1, t0 + win) / win)
    b = min(b, len(db) - 1)
    if b <= a:
        return t0
    seg = db[a:b + 1]
    # предпочитаем середину самого длинного тихого участка
    q = seg < thr
    if q.any():
        best, cur, bs, cs = 0, 0, a, a
        for i, v in enumerate(q):
            if v:
                if cur == 0:
                    cs = a + i
                cur += 1
                if cur > best:
                    best, bs = cur, cs
            else:
                cur = 0
        return (bs + best / 2) * win
    return (a + int(np.argmin(seg))) * win


def squeeze_silence(y, thr, keep_gap, max_gap, win=0.02, protect=(), thr_strict=None):
    """Второй проход по громкости: любая тишина длиннее keep_gap сжимается до max_gap (вырезаем середину, края с кроссфейдом)."""
    db, _ = envelope_db(y, SR, win)
    quiet = db < thr
    for p0, p1 in protect:  # внутри слов «тишина» — только настоящая тишина (тихо сказанное слово — не пауза)
        i0, i1 = max(0, int(p0 / win)), int(p1 / win) + 1
        quiet[i0:i1] = db[i0:i1] < (thr_strict if thr_strict is not None else thr - 8)
    keep = np.ones(len(y), bool)
    i, n, squeezed = 0, len(quiet), 0.0
    while i < n:
        if not quiet[i]:
            i += 1
            continue
        j = i
        while j < n and quiet[j]:
            j += 1
        dur = (j - i) * win
        if dur > keep_gap:
            half = max_gap / 2
            c0, c1 = int((i * win + half) * SR), int((j * win - half) * SR)
            if c1 > c0:
                keep[c0:c1] = False
                squeezed += (c1 - c0) / SR
        i = j
    # кроссфейд не нужен: режем внутри тишины
    return y[keep], squeezed


def speech_end(db, win, t1, limit, thr, hold=0.15):
    """Где реально кончилась речь после t1: первая тишина длиной ≥hold; рез — через 60 мс после её начала."""
    a, b = int(t1 / win), min(int(limit / win), len(db) - 1)
    need = max(1, int(hold / win))
    run = 0
    for i in range(a, b + 1):
        run = run + 1 if db[i] < thr else 0
        if run >= need:
            return (i - run + 1) * win + 0.06
    return limit


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audio", required=True)
    ap.add_argument("--stt", required=True)
    ap.add_argument("--script", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-gap", type=float, default=0.35, help="до скольких сек сокращать длинные паузы")
    ap.add_argument("--keep-gap", type=float, default=0.55, help="паузы короче этого не трогаем")
    ap.add_argument("--phrase-gap", type=float, default=0.45, help="пауза, по которой режем на фразы")
    ap.add_argument("--min-match", type=float, default=0.6, help="доля слов фразы, совпавших со сценарием")
    ap.add_argument("--breath-db", type=float, default=20, help="порог «тишины» для сжатия пауз: дБ над шумом (вдохи тоже сжимаются)")
    ap.add_argument("--max-back", type=int, default=120, help="на сколько слов сценария назад может уйти перезапуск")
    a = ap.parse_args()

    meta = json.load(open(a.stt, encoding="utf-8"))
    words = [dict(w) for s in meta["segments"] for w in s["words"] if norm(w["w"])]
    for w in words:
        w["n"] = norm(w["w"])
    sw = script_words(a.script)

    # 1. фразы по паузам
    phrases, cur = [], [words[0]]
    for w in words[1:]:
        if w["s"] - cur[-1]["e"] >= a.phrase_gap:
            phrases.append(cur)
            cur = []
        cur.append(w)
    phrases.append(cur)

    # 2. сопоставление каждой фразы со сценарием (окно вокруг ожидаемого места, иначе — весь сценарий)
    pos = 0
    info = []
    for ph in phrases:
        toks = [w["n"] for w in ph]
        best = None
        content = [t for t in toks if not t.isdigit()] or toks
        for lo, hi, need in ((max(0, pos - 150), min(len(sw), pos + 250), 3), (0, len(sw), 6)):
            sm = difflib.SequenceMatcher(None, toks, sw[lo:hi], autojunk=False)
            blocks = [b for b in sm.get_matching_blocks() if b.size]
            matched = sum(b.size for b in blocks)
            longest = max((b.size for b in blocks), default=0)
            short_ok = len(content) <= 3 and matched >= len(content)
            if blocks and matched / len(content) >= a.min_match and (longest >= need or short_ok):
                idx = {}
                for b in blocks:
                    for k in range(b.size):
                        idx[b.a + k] = lo + b.b + k
                best = idx
                break
        if best:
            for i, w in enumerate(ph):
                w["si"] = best.get(i)
            sis = [v for v in best.values()]
            info.append({"ph": ph, "s": min(sis), "e": max(sis), "ok": True})
            pos = max(pos, max(sis))
        else:
            for w in ph:
                w["si"] = None
            info.append({"ph": ph, "s": None, "e": None, "ok": False})

    # 3. дубли: оставляем последний
    cuts = []  # (t0, t1, причина, текст)
    kept = []  # индексы info
    for k, it in enumerate(info):
        ph = it["ph"]
        text = " ".join(w["w"] for w in ph)
        if not it["ok"]:
            # мусор/реплика вне сценария — режем (короткие связки «и», «а» внутри фраз сюда не попадают)
            it["drop"] = True
            cuts.append((ph[0]["s"], ph[-1]["e"], "нет в сценарии (мусор / «ещё раз»)", text))
            continue
        # перезапуск: эта фраза начинается в сценарии не дальше, чем зашли предыдущие
        for j in reversed(kept):
            pj = info[j]
            if pj.get("drop") or pj["e"] is None or pj["e"] < it["s"]:
                break
            if pj["e"] - it["s"] > a.max_back:
                break  # слишком далеко назад — это не перезапуск фразы
            cut_from = None
            for w in pj["ph"]:
                if w.get("si") is not None and w["si"] >= it["s"]:
                    cut_from = w
                    break
            if cut_from is None:
                continue
            i0 = pj["ph"].index(cut_from)
            while i0 > 0 and pj["ph"][i0 - 1].get("si") is None:  # «так 7» перед совпавшим словом — часть того же дубля
                i0 -= 1
            removed = pj["ph"][i0:]
            if i0 == 0:
                pj["drop"] = True
            else:
                pj["ph"] = pj["ph"][:i0]
                sis = [w["si"] for w in pj["ph"] if w.get("si") is not None]
                pj["e"] = max(sis) if sis else pj["s"]
            cuts.append((removed[0]["s"], removed[-1]["e"], "дубль — оставлен следующий заход",
                         " ".join(w["w"] for w in removed)))
        kept.append(k)

    keep_words = [w for it in info if not it.get("drop") for w in it["ph"]]
    keep_words.sort(key=lambda w: w["s"])

    # 4. аудио: куски по оставленным словам, паузы сокращаем, резы — в тишину
    x = load(a.audio, SR)
    db, win = envelope_db(x, SR)
    floor = np.percentile(db, 10)
    thr = floor + 12
    pieces = []  # (t0, t1)
    i = 0
    while i < len(keep_words):
        j = i
        while j + 1 < len(keep_words) and keep_words[j + 1]["s"] - keep_words[j]["e"] < a.keep_gap \
                and not any(c[0] >= keep_words[j]["e"] - 0.01 and c[1] <= keep_words[j + 1]["s"] + 0.01 for c in cuts):
            j += 1
        pieces.append([keep_words[i]["s"], keep_words[j]["e"]])
        i = j + 1
    # границы — в ближайшую тишину, с запасом на атаку/хвост слова
    total = len(x) / SR
    bounds = []
    for n, (t0, t1) in enumerate(pieces):
        prev_end = pieces[n - 1][1] if n else 0.0
        next_start = pieces[n + 1][0] if n + 1 < len(pieces) else total
        s = quiet_point(db, win, max(prev_end, t0 - 0.35), t0 - 0.02, thr)
        e = speech_end(db, win, t1, min(next_start, t1 + 0.9), thr)
        bounds.append((max(0.0, s), min(total, e)))
    # длинные паузы: внутри границ куска тишина не длиннее max_gap с каждой стороны стыка
    out, fade = [], int(0.012 * SR)
    used = []
    protect = []  # интервалы слов в выходной шкале — их сжатие пауз не трогает
    pos_out = 0.0
    removed_pause = 0.0
    for n, (s, e) in enumerate(bounds):
        seg = x[int(s * SR):int(e * SR)].copy()
        # обрезаем лишнюю тишину по краям куска до max_gap/2
        lead = max(0.0, pieces[n][0] - s - a.max_gap / 2)
        tail = max(0.0, e - pieces[n][1] - a.max_gap / 2)
        seg = seg[int(lead * SR): len(seg) - int(tail * SR)]
        used.append((s + lead, e - tail))
        a0 = s + lead
        for w in keep_words:
            if a0 - 0.05 <= w["s"] <= e - tail:
                protect.append((pos_out + w["s"] - a0 - 0.06, pos_out + min(w["e"], e - tail) - a0 + 0.12))
        pos_out += (e - tail) - a0
        removed_pause += lead + tail
        if len(seg) > 2 * fade:
            ramp = np.linspace(0, 1, fade, dtype=np.float32)
            seg[:fade] *= ramp
            seg[-fade:] *= ramp[::-1]
        out.append(seg)
    y = np.concatenate(out)
    y, squeezed = squeeze_silence(y, floor + a.breath_db, a.keep_gap, a.max_gap, protect=protect, thr_strict=floor + 10)  # тишина и вдохи, но не слова
    wav = a.out + ".wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-c:a", "pcm_s24le", wav], input=y.astype(np.float32).tobytes(), check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-c:a", "libmp3lame", "-b:a", "192k", a.out + ".mp3"], check=True)

    # проверка: не выкинута ли речь, которую расшифровка пропустила (громкие участки вне оставленного и вне вырезов)
    loud = db > floor + 22
    suspects = []
    edges = [0.0] + [t for u in used for t in u] + [total]
    for k in range(0, len(edges), 2):
        g0, g1 = edges[k], edges[k + 1]
        if g1 - g0 < 0.3:
            continue
        if any(c[0] < g1 and c[1] > g0 for c in cuts):
            continue
        sec = loud[int(g0 / win):int(g1 / win)].sum() * win
        if sec > 0.35:
            suspects.append((g0, g1, sec))

    # 5. отчёт
    cuts.sort()
    said = [w["n"] for w in keep_words]
    sm = difflib.SequenceMatcher(None, said, sw, autojunk=False)
    diffs = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            continue
        t = keep_words[min(i1, len(keep_words) - 1)]["s"]
        got = " ".join(w["w"] for w in keep_words[i1:i2])
        exp = " ".join(sw[j1:j2])
        diffs.append((t, op, got, exp))
    dur_in, dur_out = total, len(y) / SR
    with open(a.out + "_report.md", "w", encoding="utf-8") as f:
        f.write(f"# Чистка озвучки\n\nИсходник {tc(dur_in)} → чистая {tc(dur_out)} (−{dur_in - dur_out:.1f} с).\n\n")
        f.write(f"## Вырезано (таймкоды исходника): {len(cuts)}\n\n")
        for t0, t1, why, text in cuts:
            f.write(f"- {tc(t0)}–{tc(t1)} · {why} · «{text}»\n")
        cut_sec = sum(c[1] - c[0] for c in cuts)
        f.write(f"\nВторой проход по громкости дополнительно сжал паузы на {squeezed:.0f} с.\n")
        f.write(f"\n## Паузы: все длиннее {a.keep_gap} с сокращены до ≤{a.max_gap} с — убрано ≈{dur_in - dur_out - cut_sec:.0f} с тишины\n")
        f.write(f"\n## Проверить на слух — громкие участки, выкинутые вместе с паузами: {len(suspects)}\n\n")
        for g0, g1, sec in suspects:
            f.write(f"- {tc(g0)}–{tc(g1)} · громко ≈{sec:.1f} с\n")
        f.write(f"\n## Расхождения с текстом сценария в оставленном (таймкоды исходника): {len(diffs)}\n\n")
        for t, op, got, exp in diffs:
            kind = {"replace": "сказал иначе", "delete": "лишнее", "insert": "пропущено"}[op]
            f.write(f"- {tc(t)} · {kind} · сказал «{got}» · в сценарии «{exp}»\n")
    print(f"{tc(dur_in)} → {tc(dur_out)}; вырезов {len(cuts)}; расхождений {len(diffs)}")


if __name__ == "__main__":
    main()
