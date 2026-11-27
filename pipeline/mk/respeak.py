"""Переозвучка отдельных фраз в готовом ролике — без новой HeyGen и без переозвучки целых глав.

Файл правок (episodes/<ep>/respeak_*.json): {"items": [{"line": i, "new": "новый текст реплики", "pieces": [...]}, ...]}
  • реплика НЕ ведущего — переозвучивается целиком (шов совпадает со склейкой кадров);
  • реплика ведущего — переозвучиваются только изменённые предложения; на них ставится вставка (карточка и т. п.),
    остальные предложения остаются со старым звуком и старым видео HeyGen (губы совпадают). "pieces" — кадр для каждого
    куска по порядку: для ведущего — спека ведущего ({} или front/behind), для вставки — {"kind": "card", ...спека}.
    Порядок и число кусков печатает `plan`.

    python3 pipeline/mk/respeak.py plan  episodes/<ep> <fix.json>             # куски и длительности
    python3 pipeline/mk/respeak.py prep  episodes/<ep> <fix.json>             # → episodes/<ep>_fix/ (озвучит tts.yml)
    python3 pipeline/mk/respeak.py apply episodes/<ep> <fix.json> <old_seg_dir> <new_seg_dir>

apply: снимок исходника — episodes/<ep>/v1/ (берётся всегда он, повторный apply безопасен); новый звук вклеивается в
voice_final.wav в паузы, каждый сдвиг кратен кадру (1/30 с) → неизменённые сегменты копируются из old_seg_dir, на рендер
печатается список. Переписывает audio/result_final.json, voice_final.wav, voice_chain.wav, montage.json, plan.json,
heygen_cuts.json (heygen.mp4 тот же). Эпизоду ставится audio/LOCKED, чтобы tts.yml не переозвучил главы.
"""
import glob, json, math, os, re, shutil, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
from noir import load_wav, norm

SR, FPS = 44100, 30
FR = SR // FPS                                         # 1470 сэмплов в кадре
MIN_HOST = 0.9                                         # кусок ведущего короче — тоже переозвучиваем (не мелькаем)
LEAD, TAIL = 0.03, 0.12
V1 = ["audio/result_final.json", "audio/voice_final.wav", "montage.json", "plan.json", "heygen_cuts.json", "dialogue.txt"]


def sentences(text):
    """Предложения реплики: [(токены)], граница — токен на .?!… (можно с » или ) после)."""
    out, cur = [], []
    for tok in text.split():
        cur.append(tok)
        if re.search(r"[.?!…][»\")]*$", tok): out.append(cur); cur = []
    if cur: out.append(cur)
    return out


def align(words, toks):
    """Каждому слову озвучки — индекс токена текста (по порядку, с допуском мелких расхождений)."""
    exp = [k for k, t in enumerate(toks) if norm(t)]; j = 0; res = []
    for w in words:
        n = norm(w["word"]); k = j
        if not n: res.append(res[-1] if res else exp[0]); continue        # «—» и т. п. — к предыдущему слову, счёт не сдвигаем
        while k < len(exp) and norm(toks[exp[k]]) != n and k < j + 3: k += 1
        if k < len(exp) and norm(toks[exp[k]]) == n: j = k
        res.append(exp[min(j, len(exp) - 1)]); j += 1
    return res


def snapshot(ep):
    v1 = os.path.join(ep, "v1")
    if not os.path.isdir(v1):
        for p in V1:
            os.makedirs(os.path.dirname(os.path.join(v1, p)), exist_ok=True); shutil.copy2(os.path.join(ep, p), os.path.join(v1, p))
        print("снимок исходника:", v1)
    return v1


def build(ep, fix_path, src=None):
    """Структура правок: куски каждой реплики и непрерывные «заказы» на озвучку."""
    src = src or (os.path.join(ep, "v1") if os.path.isdir(os.path.join(ep, "v1")) else ep)
    res = json.load(open(os.path.join(src, "audio/result_final.json"))); mont = json.load(open(os.path.join(src, "montage.json")))
    fix = {it["line"]: it for it in json.load(open(fix_path, encoding="utf-8"))["items"]}
    W = res["words"]; L = res["lines"]
    for k, w in enumerate(W): w["gi"] = k
    pieces = []                                       # по порядку ролика: dict(line, host, changed, old, new, words)
    for i, ln in enumerate(L):
        lw = [w for w in W if w["line"] == i]
        if i not in fix:
            pieces.append(dict(line=i, k=0, host=mont[i]["kind"] == "host", changed=False, old=ln["text"], new=ln["text"], words=lw)); continue
        so, sn = sentences(ln["text"]), sentences(fix[i]["new"])
        host = mont[i]["kind"] == "host"
        if not host or len(so) != len(sn):
            if host: print(f"!! реплика {i}: другое число предложений — вся реплика уходит на вставку")
            pieces.append(dict(line=i, k=0, host=host, changed=True, old=ln["text"], new=fix[i]["new"], words=lw)); continue
        toks = [t for s in so for t in s]; sid = [k for k, s in enumerate(so) for _ in s]
        ti = align(lw, toks); wsent = [sid[t] for t in ti]
        ch = [" ".join(map(norm, a)) != " ".join(map(norm, b)) for a, b in zip(so, sn)]
        runs = []                                     # подряд идущие предложения с одинаковым флагом
        for k, c in enumerate(ch):
            if runs and runs[-1][0] == c: runs[-1][1].append(k)
            else: runs.append([c, [k]])
        def dur(ks):
            ww = [w for w, s in zip(lw, wsent) if s in ks]; return ww[-1]["end"] - ww[0]["start"] if ww else 0
        for r in runs:                                # короткий кусок ведущего между вставками — тоже на вставку
            if not r[0] and dur(r[1]) < MIN_HOST: r[0] = True
        merged = []
        for c, ks in runs:
            if merged and merged[-1][0] == c: merged[-1][1] += ks
            else: merged.append([c, ks])
        for k, (c, ks) in enumerate(merged):
            pieces.append(dict(line=i, k=k, host=host and not c, changed=c, old=" ".join(t for s in ks for t in so[s]),
                               new=" ".join(t for s in ks for t in sn[s]), words=[w for w, s in zip(lw, wsent) if s in ks]))
    jobs = []                                         # непрерывные изменённые куски → один заказ озвучки
    for pi, p in enumerate(pieces):
        if not p["changed"]: continue
        if jobs and jobs[-1]["pieces"][-1] == pi - 1: jobs[-1]["pieces"].append(pi)
        else: jobs.append(dict(pieces=[pi]))
    for j in jobs:
        a, b = j["pieces"][0], j["pieces"][-1]
        before = pieces[a - 1]["old"] if a > 0 else ""; after = pieces[b + 1]["old"] if b + 1 < len(pieces) else ""
        j["ctx_b"] = " ".join(sentences(before)[-1]).lstrip("—– ") if before else ""     # контекст — для интонации, в ролик не идёт
        j["ctx_a"] = " ".join(sentences(after)[0]).lstrip("—– ") if after else ""
        j["text"] = " ".join(x for x in [j["ctx_b"]] + [pieces[q]["new"] for q in j["pieces"]] + [j["ctx_a"]] if x)
        j["w0"] = pieces[a]["words"][0]["gi"]; j["w1"] = pieces[b]["words"][-1]["gi"]
    return res, mont, pieces, jobs, fix


def cmd_plan(ep, fix_path):
    res, mont, pieces, jobs, fix = build(ep, fix_path)
    for i in sorted(fix):
        ps = [p for p in pieces if p["line"] == i]
        print(f"\nреплика {i} ({mont[i]['kind']}): {len(ps)} кусок(а)")
        for p in ps:
            d = p["words"][-1]["end"] - p["words"][0]["start"]
            tag = "ВСТАВКА, новый звук" if p["changed"] and mont[i]["kind"] == "host" else ("новый звук" if p["changed"] else "ведущий, старый звук")
            print(f"   [{p['k']}] {d:4.1f} с  {tag}: {p['new']}")
    print(f"\nзаказов озвучки: {len(jobs)}; символов: {sum(len(j['text']) for j in jobs)}")
    for k, j in enumerate(jobs): print(f"  {k:02d}: {j['text']}")


def cmd_prep(ep, fix_path):
    res, mont, pieces, jobs, fix = build(ep, fix_path)
    out = ep.rstrip("/") + "_fix"; os.makedirs(out, exist_ok=True)
    ov = json.load(open(os.path.join(ep, "voice.json"), encoding="utf-8"))
    open(os.path.join(out, "dialogue.txt"), "w", encoding="utf-8").write("".join(f"A: {j['text']}\n" for j in jobs))
    json.dump(dict(template_name=ov.get("template_name"), provider=ov.get("provider", "lumean"), template_id=ov["template_id"],
                   tts_settings=ov["tts_settings"], groups=[[k, k] for k in range(len(jobs))]),
              open(os.path.join(out, "voice.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    lk = os.path.join(ep, "audio", "LOCKED")
    if not os.path.exists(lk): open(lk, "w").write("озвучка утверждена; правки фраз — pipeline/mk/respeak.py\n")
    print(out, len(jobs), "заказов")


def rms(x):
    x = x[np.abs(x) > 0.01]; return float(np.sqrt((x ** 2).mean())) if len(x) else 0.0


def bounds_frames(lines, total):
    b = [0.0] + [round(lines[i]["start"] - 0.06, 3) for i in range(1, len(lines))] + [round(total + 0.4, 3)]
    return [int(round(x * FPS)) for x in b]


def cmd_apply(ep, fix_path, old_seg, new_seg):
    v1 = snapshot(ep)
    res, mont, pieces, jobs, fix = build(ep, fix_path, v1)
    plan = json.load(open(os.path.join(v1, "plan.json"), encoding="utf-8"))
    cuts = json.load(open(os.path.join(v1, "heygen_cuts.json")))
    W = res["words"]; L = res["lines"]
    x = load_wav(os.path.join(v1, "audio/voice_final.wav"), SR).astype(np.float32)
    fixdir = ep.rstrip("/") + "_fix"
    texts = [l[3:].strip() for l in open(os.path.join(fixdir, "dialogue.txt"), encoding="utf-8") if l.startswith("A:")]
    assert texts == [j["text"] for j in jobs], "тексты заказов не совпадают с " + fixdir + " — запусти prep и озвучку заново"

    out, cur, S, shifts = [], 0, 0, []                # shifts: (orig_cutR_sample, накопленный сдвиг в сэмплах)
    new_words = {}                                    # gi кусков → новые слова (по кускам)
    for k, j in enumerate(jobs):
        d = os.path.join(fixdir, "audio", "groups", f"{k:02d}")
        tw = [w for w in json.load(open([p for p in glob.glob(d + "/*.json") if not p.endswith("meta.json")][0]))["words"] if w["word"].strip()]
        tv = load_wav(glob.glob(d + "/voice.*")[0], SR).astype(np.float32)
        # токены заказа: контекст до | куски | контекст после
        toks, owner = [], []
        for t in j["ctx_b"].split(): toks.append(t); owner.append(-1)
        for q in j["pieces"]:
            for t in pieces[q]["new"].split(): toks.append(t); owner.append(q)
        for t in j["ctx_a"].split(): toks.append(t); owner.append(-2)
        ti = align(tw, toks); own = [owner[t] for t in ti]
        mine = [n for n, o in enumerate(own) if o >= 0]
        if not mine: raise SystemExit(f"заказ {k}: не нашёл слов кусков")
        n0, n1 = tw[mine[0]], tw[mine[-1]]
        pe = max([tw[n]["end"] for n in range(mine[0]) ] + [0.0]); ns = min([tw[n]["start"] for n in range(mine[-1] + 1, len(tw))] + [len(tv) / SR])
        a, b = j["w0"], j["w1"]
        cutL = W[a]["start"] - LEAD
        if a > 0: cutL = max(cutL, (W[a - 1]["end"] + W[a]["start"]) / 2)
        post = TAIL if b + 1 >= len(W) else min(TAIL, max(0.02, (W[b + 1]["start"] - W[b]["end"]) * 0.5))
        cutR = W[b]["end"] + post
        lead_av = min(W[a]["start"] - cutL, max(0.0, n0["start"] - pe) * 0.5)
        tail_av = min(post, max(0.0, ns - n1["end"]) * 0.5)
        s0, s1 = int(round((n0["start"] - lead_av) * SR)), int(round((n1["end"] + tail_av) * SR))
        z0 = int(round((W[a]["start"] - cutL - lead_av) * SR)); z1 = int(round((post - tail_av) * SR))
        seg = tv[s0:s1].copy(); f = int(.008 * SR); seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
        g = rms(x[int(W[a]["start"] * SR):int(W[b]["end"] * SR)]) / max(1e-6, rms(seg)); g = min(2.0, max(0.5, g)); seg *= g
        cL, cR = int(round(cutL * SR)), int(round(cutR * SR))
        piece = np.concatenate([np.zeros(z0, np.float32), seg, np.zeros(z1, np.float32)])
        delta = len(piece) - (cR - cL); pad = (-delta) % FR              # сдвиг кратен кадру
        piece = np.concatenate([piece, np.zeros(pad, np.float32)]); delta += pad
        o = x[cur:cL].copy()
        if len(o) > f: o[-f:] *= np.linspace(1, 0, f)
        out += [o, piece]
        base = (cL + S) / SR + z0 / SR - (n0["start"] - lead_av)        # время слова озвучки → время в ролике
        for n, q in zip(range(len(tw)), own):
            if q >= 0: new_words.setdefault(q, []).append(dict(word=tw[n]["word"], start=round(base + tw[n]["start"], 3), end=round(base + tw[n]["end"], 3)))
        S += delta; shifts.append((cR, S)); cur = cR
        print(f"заказ {k:02d}: реплики {sorted({pieces[q]['line'] for q in j['pieces']})}, было {(cR - cL) / SR:.2f} с → {len(piece) / SR:.2f} с "
              f"(сдвиг {delta / SR:+.2f}, громкость ×{g:.2f})")
    tail = x[cur:].copy(); tail[:int(.008 * SR)] *= np.linspace(0, 1, int(.008 * SR)); out.append(tail)
    y = np.concatenate(out)

    def shift_at(t):                                   # сдвиг для неизменённого места исходника (сек)
        s = 0
        for cR, ss in shifts:
            if t * SR >= cR - 1: s = ss
        return s / SR

    # новые реплики
    nl, nm, nplan, nwords, ncuts, origin = [], [], {}, [], [], []
    app, c = {}, 0
    for i, m in enumerate(mont):
        if m["kind"] == "host" and (i == 0 or mont[i - 1]["kind"] != "host"): c += 1
        app[i] = c
    cut_of = {i: cu for cu in cuts for i in cu["lines"]}
    by_line = {}
    for q, p in enumerate(pieces): by_line.setdefault(p["line"], []).append(q)
    for i in range(len(L)):
        qs = by_line[i]; host_split = mont[i]["kind"] == "host" and i in fix
        groups = [[q] for q in qs] if host_split else [qs]
        specs = fix.get(i, {}).get("pieces")
        if host_split and specs is not None and len(specs) != len(groups):
            raise SystemExit(f"реплика {i}: кусков {len(groups)}, а в pieces {len(specs)}")
        for gk, grp in enumerate(groups):
            ws = []
            for q in grp:
                p = pieces[q]
                if p["changed"]: ws += new_words[q]
                else:
                    sh = shift_at(p["words"][0]["start"])
                    ws += [dict(word=w["word"], start=round(w["start"] + sh, 3), end=round(w["end"] + sh, 3)) for w in p["words"]]
            j = len(nl); text = " ".join(pieces[q]["new"] for q in grp)
            for w in ws: nwords.append(dict(w, line=j, spk="A"))
            nl.append(dict(spk="A", start=ws[0]["start"], end=ws[-1]["end"], text=text))
            p0 = pieces[grp[0]]
            if host_split:
                sp = dict(specs[gk]) if specs else ({} if p0["host"] else None)
                if sp is None: raise SystemExit(f"реплика {i}: нужна спека вставки (pieces) — см. plan")
                kind = "host" if p0["host"] else sp.pop("kind", "card")
                nm.append(dict(i=j, kind=kind, note=mont[i].get("note", "") if p0["host"] else "вставка: переозвучено (ведущий без губ)"))
            else:
                kind = mont[i]["kind"]; sp = dict(plan.get(str(i), {})); nm.append(dict(mont[i], i=j))
            if kind == "host":
                sp["app"] = app[i]
                cu = cut_of[i]; sh = shift_at(p0["words"][0]["start"]) if not p0["changed"] else 0
                ncuts.append(dict(cu, lines=[j], ep_t0=round(cu["ep_t0"] + sh, 3), ep_t1=round(cu["ep_t1"] + sh, 3)))
            nplan[str(j)] = sp
            origin.append((i, None if any(pieces[q]["changed"] for q in grp) or host_split else i))
    total = round(len(y) / SR, 3)

    # запись
    au = os.path.join(ep, "audio")
    def wav_out(a, path):
        tmp = path + ".raw"; a.astype(np.float32).tofile(tmp)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", tmp, "-c:a", "pcm_s16le", path], check=True); os.remove(tmp)
    wav_out(y, os.path.join(au, "voice_final.wav"))
    json.dump({"words": nwords, "lines": nl, "duration_seconds": total}, open(os.path.join(au, "result_final.json"), "w"), ensure_ascii=False)
    json.dump(nm, open(os.path.join(ep, "montage.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(nplan, open(os.path.join(ep, "plan.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(ncuts, open(os.path.join(ep, "heygen_cuts.json"), "w"), ensure_ascii=False, indent=1)
    from debreath import debreath
    from voice_chain import CHAIN
    yy, nb = debreath(y, SR, nwords); wav_out(yy, os.path.join(au, "_clean.wav"))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", os.path.join(au, "_clean.wav"), "-af", CHAIN, "-ar", str(SR), "-ac", "1",
                    os.path.join(au, "voice_chain.wav")], check=True); os.remove(os.path.join(au, "_clean.wav"))
    lk = os.path.join(au, "LOCKED")
    if not os.path.exists(lk): open(lk, "w").write("озвучка утверждена; правки фраз — pipeline/mk/respeak.py\n")

    # сегменты: неизменённые копируем, если число кадров то же
    fo, fn = bounds_frames(L, res["duration_seconds"]), bounds_frames(nl, total)
    os.makedirs(new_seg, exist_ok=True); todo = []
    for j, (i, keep) in enumerate(origin):
        src = os.path.join(old_seg, f"seg_{keep:03d}.mp4") if keep is not None else None
        dst = os.path.join(new_seg, f"seg_{j:03d}.mp4")
        if os.path.exists(dst): os.remove(dst)
        if src and os.path.exists(src) and fo[keep + 1] - fo[keep] == fn[j + 1] - fn[j]: os.link(src, dst)
        else: todo.append(j)
    json.dump({"map": origin, "shift_end": S / SR}, open(os.path.join(ep, "respeak_map.json"), "w"), ensure_ascii=False)
    print(f"реплик было {len(L)} → стало {len(nl)}; длительность {res['duration_seconds']:.2f} → {total:.2f} с; вдохов приглушено {nb}")
    print("РЕНДЕР:", ",".join(map(str, todo)))


if __name__ == "__main__":
    cmd, ep = sys.argv[1], sys.argv[2].rstrip("/")
    {"plan": lambda: cmd_plan(ep, sys.argv[3]), "prep": lambda: cmd_prep(ep, sys.argv[3]),
     "apply": lambda: cmd_apply(ep, sys.argv[3], sys.argv[4], sys.argv[5])}[cmd]()
