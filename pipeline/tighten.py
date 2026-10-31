"""Post-process a TTS take: shorten long gaps between words, speed up without pitch change,
and remap every word timing so captions stay in sync.

python3 pipeline/tighten.py episodes/<ep>
  in : audio/voice.mp3, audio/result.json, config/voice.json["post"]
  out: audio/voice_final.wav, audio/result_final.json
"""
import json, os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from noir import load_wav

SR = 44100
ep = sys.argv[1]
post = json.load(open("config/voice.json")).get("post", {})
MAXG, KEEP, TEMPO = post.get("max_gap_s", .42), post.get("keep_gap_s", .28), float(os.environ.get("TEMPO", post.get("tempo", 1.15)))

r = json.load(open(os.path.join(ep, "audio", "result.json")))
v = load_wav(os.path.join(ep, "audio", "voice.mp3"), SR)
words = [w for w in r["words"] if w["word"].strip()]

# segments to keep: cut each gap longer than MAXG down to KEEP (keep KEEP/2 after and before speech)
cuts = []
for a, b in zip(words, words[1:]):
    g0, g1 = a["end"], b["start"]
    if g1 - g0 > MAXG:
        cuts.append((g0 + KEEP / 2, g1 - KEEP / 2))
keep, t = [], 0.0
for c0, c1 in cuts:
    keep.append((t, c0)); t = c1
keep.append((t, len(v) / SR))

out, offs = [], []  # offs: (src_start, src_end, dst_start)
dst = 0.0; fade = int(.008 * SR)
for s0, s1 in keep:
    seg = v[int(s0 * SR):int(s1 * SR)].copy()
    if len(seg) > 2 * fade:  # tiny fades so cuts never click
        seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
    out.append(seg); offs.append((s0, s1, dst)); dst += len(seg) / SR
y = np.concatenate(out)

def remap(tsrc):
    for s0, s1, d0 in offs:
        if tsrc <= s1: return (d0 + max(0., tsrc - s0)) / TEMPO
    return dst / TEMPO

tmp = os.path.join(ep, "audio", "_tight.wav")
import wave
with wave.open(tmp, "w") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())
final = os.path.join(ep, "audio", "voice_final.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", f"atempo={TEMPO}", "-ar", str(SR), "-ac", "1", final], check=True)
os.remove(tmp)

r2 = dict(r)
r2["words"] = [dict(w, start=round(remap(w["start"]), 3), end=round(remap(w["end"]), 3)) for w in r["words"]]
r2["duration_seconds"] = round(dst / TEMPO, 3)
r2["post"] = {"max_gap_s": MAXG, "keep_gap_s": KEEP, "tempo": TEMPO, "removed_s": round(len(v) / SR - dst, 2)}
json.dump(r2, open(os.path.join(ep, "audio", "result_final.json"), "w"), ensure_ascii=False)
print(f"{ep}: {len(v)/SR:.1f}s -> {dst/TEMPO:.1f}s (gaps cut {len(cuts)}, removed {len(v)/SR-dst:.1f}s, tempo x{TEMPO})")
