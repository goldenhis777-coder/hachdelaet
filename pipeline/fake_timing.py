"""Черновые тайминги для превью монтажа, пока нет озвучки: оценка длительности слов по длине,
тишина вместо голоса. Настоящий dialogue_mix.py потом перезапишет оба файла.
    python3 pipeline/fake_timing.py episodes/<ep>"""
import json, os, sys, wave
import numpy as np

ep = sys.argv[1]; WPS = float(os.environ.get("WPS", 2.75))      # ~2.75 слова/с ≈ темп Max с ускорением
lines = [l.strip()[2:].strip() for l in open(os.path.join(ep, "dialogue.txt"), encoding="utf-8") if l[:2] in ("A:", "B:")]
words, out_lines, t = [], [], 0.3
for li, text in enumerate(lines):
    l0 = t
    for w in text.split():
        letters = sum(ch.isalnum() for ch in w)
        d = (.11 + .052 * letters) * 2.75 / WPS
        words.append({"word": w, "start": round(t, 3), "end": round(t + d, 3), "line": li, "spk": "A"}); t += d
        if w[-1] in ",:;—": t += .14
        elif w[-1] in ".?!»": t += .3
    out_lines.append({"spk": "A", "start": round(l0, 3), "end": round(t, 3), "text": text}); t += .25
dur = round(t + .3, 3)
os.makedirs(os.path.join(ep, "audio"), exist_ok=True)
json.dump({"words": words, "lines": out_lines, "duration_seconds": dur, "fake": True},
          open(os.path.join(ep, "audio", "result_final.json"), "w"), ensure_ascii=False)
with wave.open(os.path.join(ep, "audio", "voice_final.wav"), "w") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(44100); wf.writeframes(np.zeros(int(dur * 44100), np.int16).tobytes())
print(f"fake timing: {len(lines)} lines, {len(words)} words, {dur:.1f} s")
