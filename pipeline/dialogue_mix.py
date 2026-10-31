"""Сведение диалога: audio/lines/NN_<A|B>/{voice.mp3,result.json} → audio/voice_final.wav + audio/result_final.json.
У каждого слова есть spk (A/B) и line; в result_final.json есть lines=[{spk,start,end,text}].
python3 pipeline/dialogue_mix.py episodes/<ep>"""
import glob, json, os, subprocess, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from noir import load_wav

SR = 44100
ep = sys.argv[1]
post = json.load(open("config/voice.json")).get("post", {})
MAXG, KEEP = post.get("max_gap_s", .42), post.get("keep_gap_s", .28)
TEMPO = float(os.environ.get("TEMPO", post.get("dialogue_tempo", 1.1)))
GAP = float(os.environ.get("LINE_GAP", .16))          # пауза между репликами (до ускорения)

segs, words, lines, t = [], [], [], 0.0
for li, d in enumerate(sorted(glob.glob(os.path.join(ep, "audio", "lines", "*_[AB]")))):
    spk = d[-1]; meta = json.load(open(os.path.join(d, "meta.json")))
    rj = [p for p in glob.glob(os.path.join(d, "*.json")) if not p.endswith("meta.json")]
    r = json.load(open(rj[0])); ws = [w for w in r["words"] if w["word"].strip()]
    v = load_wav(glob.glob(os.path.join(d, "voice.*"))[0], SR)
    a0 = max(0, ws[0]["start"] - .03); a1 = min(len(v) / SR, ws[-1]["end"] + .08)
    # куски речи: режем длинные паузы внутри реплики
    keep, s = [], a0
    for x, y in zip(ws, ws[1:]):
        if y["start"] - x["end"] > MAXG: keep.append((s, x["end"] + KEEP / 2)); s = y["start"] - KEEP / 2
    keep.append((s, a1))
    l0 = t
    fade = int(.008 * SR)
    offs = []
    for s0, s1 in keep:
        seg = v[int(s0 * SR):int(s1 * SR)].copy()
        if len(seg) > 2 * fade: seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
        offs.append((s0, s1, t)); segs.append(seg); t += len(seg) / SR
    def remap(x):
        for s0, s1, d0 in offs:
            if x <= s1: return d0 + max(0., x - s0)
        return offs[-1][2] + offs[-1][1] - offs[-1][0]
    for w in r["words"]:
        words.append(dict(word=w["word"], start=remap(max(w["start"], a0)), end=remap(min(w["end"], a1)), spk=spk, line=li))
    lines.append(dict(spk=spk, start=l0, end=t, text=meta.get("text", "")))
    segs.append(np.zeros(int(GAP * SR), np.float32)); t += GAP

y = np.concatenate(segs)
tmp = os.path.join(ep, "audio", "_dlg.wav")
with wave.open(tmp, "w") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", f"atempo={TEMPO}", "-ar", str(SR), "-ac", "1",
                os.path.join(ep, "audio", "voice_final.wav")], check=True)
os.remove(tmp)
sc = lambda x: round(x / TEMPO, 3)
out = {"words": [dict(w, start=sc(w["start"]), end=sc(w["end"])) for w in words],
       "lines": [dict(l, start=sc(l["start"]), end=sc(l["end"])) for l in lines],
       "duration_seconds": sc(t - GAP), "post": {"tempo": TEMPO, "line_gap": GAP}}
json.dump(out, open(os.path.join(ep, "audio", "result_final.json"), "w"), ensure_ascii=False)
print(f"{ep}: {len(lines)} реплик, {out['duration_seconds']:.1f} с (tempo x{TEMPO})")
