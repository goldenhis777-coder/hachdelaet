"""Расшифровка речи открытой моделью faster-whisper (без ключей) — для разбора роликов-образцов.

jobs/stt/<name>.json:
  {"lang": null, "model": "large-v3", "files": [{"in": "samples/stt/x.mp3", "out": "samples/stt/x"}]}
  lang: "ru" / "en" / null (определить само); force: true — пересчитать, даже если результат уже есть.

Пишет <out>.txt (фразы с таймкодами + сплошной текст) и <out>.json (фразы и слова со временем).
Запуск: workflow stt.yml (push в jobs/stt/**) или локально `python3 pipeline/stt.py jobs/stt/x.json`.
"""
import json
import os
import subprocess
import sys

import numpy as np
from faster_whisper import WhisperModel


def tc(t):
    m, s = divmod(float(t), 60)
    return f"{int(m)}:{s:05.2f}"


def load_audio(src):
    """16 кГц моно float32 через ffmpeg (PyAV у faster-whisper ломается на новых версиях av)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def run_file(model, src, out, lang, opts=None):
    kw = dict(language=lang, beam_size=5, word_timestamps=True,
              vad_filter=True, vad_parameters={"min_silence_duration_ms": 400})
    kw.update(opts or {})  # job "opts": напр. condition_on_previous_text=false — дословно, с дублями и оговорками
    segs, info = model.transcribe(load_audio(src), **kw)
    rows = []
    for s in segs:
        rows.append({
            "start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip(),
            "no_speech": round(s.no_speech_prob, 3),
            "words": [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2), "p": round(w.probability, 3)}
                      for w in (s.words or [])],
        })
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    meta = {"src": src, "language": info.language, "lang_prob": round(info.language_probability, 3),
            "duration": round(info.duration, 2), "segments": rows}
    json.dump(meta, open(out + ".json", "w"), ensure_ascii=False, indent=1)
    with open(out + ".txt", "w") as f:
        f.write(f"# {src} · язык {info.language} ({info.language_probability:.2f}) · {tc(info.duration)}\n\n")
        for r in rows:
            f.write(f"[{tc(r['start'])}–{tc(r['end'])}] {r['text']}\n")
        f.write("\n# Сплошным текстом\n\n" + " ".join(r["text"] for r in rows) + "\n")
    print(f"{out}: {info.language} {len(rows)} фраз")


def main(paths):
    models = {}
    for jf in paths:
        job = json.load(open(jf))
        name = job.get("model", "large-v3")
        for f in job["files"]:
            if os.path.exists(f["out"] + ".json") and not job.get("force"):
                print("skip (уже есть)", f["out"])
                continue
            if name not in models:
                models[name] = WhisperModel(name, device="cpu", compute_type="int8")
            run_file(models[name], f["in"], f["out"], job.get("lang"), job.get("opts"))


if __name__ == "__main__":
    main(sys.argv[1:])
