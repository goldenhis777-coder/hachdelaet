"""Сведение озвучки «главами»: audio/groups/NN/{voice.*, result.json} → audio/voice_final.wav + audio/result_final.json.
Внутри главы звук не режется и не ускоряется; между главами — естественная пауза. Слова раскладываются обратно по
репликам dialogue.txt (по порядку слов), поэтому монтаж по ep.at(реплика, фраза) работает как раньше.
    python3 pipeline/group_mix.py episodes/<ep>"""
import glob, json, os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from noir import load_wav, norm

SR = 44100
ep = sys.argv[1].rstrip("/")
GAP = float(os.environ.get("GROUP_GAP", .55))          # пауза между главами (по умолчанию)
HEAD = .25
lines = [l.strip()[2:].strip() for l in open(os.path.join(ep, "dialogue.txt"), encoding="utf-8") if l[:2] in ("A:", "B:")]
ov = json.load(open(os.path.join(ep, "voice.json"), encoding="utf-8"))
GAPS = ov.get("gaps") or []                             # своя пауза после главы N, напр. [1.4] — пауза между хуком и байтом

parts, words, out_lines, t = [np.zeros(int(HEAD * SR), np.float32)], [], [], HEAD
for gi, (a, b) in enumerate(ov["groups"]):
    d = os.path.join(ep, "audio", "groups", f"{gi:02d}")
    rj = [p for p in glob.glob(os.path.join(d, "*.json")) if not p.endswith("meta.json")][0]
    ws = [w for w in json.load(open(rj))["words"] if w["word"].strip()]
    v = load_wav(glob.glob(os.path.join(d, "voice.*"))[0], SR)
    a0 = max(0, ws[0]["start"] - .03); a1 = min(len(v) / SR, ws[-1]["end"] + .12)
    seg = v[int(a0 * SR):int(a1 * SR)].astype(np.float32)
    f = int(.01 * SR); seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
    # раскладка слов по репликам: ожидаемые токены каждой реплики по порядку
    exp = [(li, norm(x)) for li in range(a, b + 1) for x in lines[li].split() if norm(x)]
    j = 0; got = []
    for w in ws:
        n = norm(w["word"])
        if not n: continue
        k = j
        while k < len(exp) and exp[k][1] != n and k < j + 3: k += 1      # мелкие расхождения (дефисы, цифры)
        if k < len(exp) and exp[k][1] == n: j = k
        li = exp[min(j, len(exp) - 1)][0]; j += 1
        got.append(dict(word=w["word"], start=round(t + w["start"] - a0, 3), end=round(t + w["end"] - a0, 3), line=li, spk="A"))
    words += got
    for li in range(a, b + 1):
        lw = [w for w in got if w["line"] == li]
        if not lw: raise SystemExit(f"реплика {li} без слов — проверь текст главы {gi}")
        out_lines.append(dict(spk="A", start=lw[0]["start"], end=lw[-1]["end"], text=lines[li]))
    gap = float(GAPS[gi]) if gi < len(GAPS) and GAPS[gi] else GAP
    parts += [seg, np.zeros(int(gap * SR), np.float32)]; t += len(seg) / SR + gap
    print(f"глава {gi}: реплики {a}–{b}, {len(seg) / SR:.1f} с, слов {len(got)}/{len(exp)}")

voice = np.concatenate(parts); voice /= max(1., np.max(np.abs(voice)) / .97)
tmp = os.path.join(ep, "audio", "_vf.raw"); voice.astype(np.float32).tofile(tmp)
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", tmp, "-c:a", "pcm_s16le",
                os.path.join(ep, "audio", "voice_final.wav")], check=True); os.remove(tmp)
json.dump({"words": words, "lines": out_lines, "duration_seconds": round(len(voice) / SR, 3)},
          open(os.path.join(ep, "audio", "result_final.json"), "w"), ensure_ascii=False)
print(f"{ep}: {len(out_lines)} реплик, {len(voice) / SR:.1f} с (без ускорения)")
