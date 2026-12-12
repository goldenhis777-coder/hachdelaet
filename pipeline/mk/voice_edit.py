"""Правка готовой озвучки эпизода без новой HeyGen: вырезать кусок голоса или заменить кусок новым дублем.
Сдвигает слова/реплики в audio/result_final.json, правит voice_chain.wav (и voice_final.wav), режет/сдвигает heygen_cuts.json
(губы ведущего остаются со своим звуком: в месте выреза ведущий получает склейку, план меняется). Снимок до правок — audio/_pre_edit/.

    python3 pipeline/mk/voice_edit.py episodes/<ep> delete <t0> <t1>
    python3 pipeline/mk/voice_edit.py episodes/<ep> replace <line_from> <line_to> <new.wav> <words.json>
        words.json — [{"word", "start", "end", "line"}] во времени нового файла (line — номер реплики эпизода)
"""
import json, os, shutil, subprocess, sys
import numpy as np

SR = 44100


def rd(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def wr(x, path):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "pcm_s16le", path],
                   input=x.astype(np.float32).tobytes(), check=True)


def splice(x, a, b, new):
    """x[a:b] → new с перекрёстными склейками 10 мс."""
    ia, ib = int(round(a * SR)), int(round(b * SR)); f = int(0.01 * SR)
    head, tail = x[:ia].copy(), x[ib:].copy()
    new = new.copy()
    if len(new) > 2 * f:
        new[:f] *= np.linspace(0, 1, f); new[-f:] *= np.linspace(1, 0, f)
    head[-f:] *= np.linspace(1, 0, f); tail[:f] *= np.linspace(0, 1, f)
    return np.concatenate([head, new, tail])


def main():
    ep, op = sys.argv[1].rstrip("/"), sys.argv[2]
    au = os.path.join(ep, "audio"); bk = os.path.join(au, "_pre_edit"); os.makedirs(bk, exist_ok=True)
    files = [os.path.join(au, "result_final.json"), os.path.join(au, "voice_chain.wav"), os.path.join(au, "voice_final.wav"),
             os.path.join(ep, "heygen_cuts.json")]
    for f in files:
        if os.path.exists(f) and not os.path.exists(os.path.join(bk, os.path.basename(f))): shutil.copy(f, bk)
    res = json.load(open(files[0], encoding="utf-8")); cuts = json.load(open(files[3]))
    W, Ls = res["words"], res["lines"]
    if op == "delete":
        a, b = float(sys.argv[3]), float(sys.argv[4]); d = -(b - a); new = np.zeros(0, np.float32)
        W = [w for w in W if not (a <= w["start"] < b)]
    elif op == "replace":
        l0, l1 = int(sys.argv[3]), int(sys.argv[4]); new = rd(sys.argv[5]); nw = json.load(open(sys.argv[6], encoding="utf-8"))
        a, b = Ls[l0]["start"] - 0.03, Ls[l1]["end"] + 0.03
        d = len(new) / SR - (b - a)
        W = [w for w in W if not (a <= w["start"] < b)] + [dict(w, start=round(w["start"] + a, 3), end=round(w["end"] + a, 3), spk="A") for w in nw]
        for li in range(l0, l1 + 1):
            ws = [w for w in nw if w["line"] == li]
            Ls[li]["start"] = round(ws[0]["start"] + a, 3); Ls[li]["end"] = round(ws[-1]["end"] + a, 3)
    else:
        raise SystemExit(op)
    sh = lambda t: t + d if t >= b - 1e-6 else t
    for w in W:
        if w["start"] >= b - 1e-6: w["start"] = round(w["start"] + d, 3); w["end"] = round(w["end"] + d, 3)
    W.sort(key=lambda w: w["start"])
    for L in Ls:
        if L["start"] >= b - 1e-6: L["start"] = round(L["start"] + d, 3); L["end"] = round(L["end"] + d, 3)
        elif L["end"] >= b - 1e-6 and op == "delete": L["end"] = round(L["end"] + d, 3)
    res["words"], res["lines"] = W, Ls; res["duration_seconds"] = round(res["duration_seconds"] + d, 3)
    out = []
    for c in cuts:
        if c["ep_t1"] <= a + 1e-6: out.append(c); continue
        if c["ep_t0"] >= b - 1e-6:
            out.append(dict(c, ep_t0=round(c["ep_t0"] + d, 3), ep_t1=round(c["ep_t1"] + d, 3))); continue
        if op == "delete" and c["ep_t0"] < a and c["ep_t1"] > b:      # вырез внутри выхода ведущего → два куска HeyGen
            out.append(dict(c, ep_t1=round(a, 3), file_t1=round(c["file_t0"] + a - c["ep_t0"], 3), cut_after=True))
            out.append(dict(c, ep_t0=round(a, 3), ep_t1=round(c["ep_t1"] + d, 3), file_t0=round(c["file_t0"] + b - c["ep_t0"], 3)))
            continue
        out.append(dict(c, ep_t1=round(sh(c["ep_t1"]), 3)))           # replace внутри выхода: губы не совпадут — реплику закрыть вставкой
    json.dump(res, open(files[0], "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    json.dump(out, open(files[3], "w"), ensure_ascii=False, indent=1)
    for f in files[1:3]:
        if os.path.exists(f): wr(splice(rd(f), a, b, new), f)
    print(f"{op}: {a:.2f}–{b:.2f} c, сдвиг {d:+.2f} c; длина {res['duration_seconds']:.2f} c")


if __name__ == "__main__":
    main()
