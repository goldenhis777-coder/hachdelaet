"""Расшифровка речи: открытая модель faster-whisper (без ключей) или ElevenLabs Scribe ("engine": "eleven").
faster-whisper — для разбора роликов-образцов; Scribe — для голосовых владельца с правками (быстрее, лучше русский).

jobs/stt/<name>.json:
  {"lang": null, "model": "large-v3", "files": [{"in": "samples/stt/x.mp3", "out": "samples/stt/x"}]}
  lang: "ru" / "en" / null (определить само); force: true — пересчитать, даже если результат уже есть.
  engine: "eleven" — ElevenLabs Scribe (секрет ELEVENLABS_API_KEY), модели по очереди: "models" или scribe_v2 → scribe_v1.

Пишет <out>.txt (фразы с таймкодами + сплошной текст) и <out>.json (фразы и слова со временем).
Запуск: workflow stt.yml (push в jobs/stt/**) или локально `python3 pipeline/stt.py jobs/stt/x.json`.
"""
import json
import os
import subprocess
import sys

import urllib.error
import urllib.request
import uuid


def tc(t):
    m, s = divmod(float(t), 60)
    return f"{int(m)}:{s:05.2f}"


def load_audio(src):
    """16 кГц моно float32 через ffmpeg (PyAV у faster-whisper ломается на новых версиях av)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    import numpy as np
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


def scribe(src, lang, models):
    """ElevenLabs Speech-to-Text. Ключ только из секрета; в лог не попадает."""
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        raise SystemExit("нет секрета ELEVENLABS_API_KEY")
    data = open(src, "rb").read()
    last = None
    for m in models:
        b = uuid.uuid4().hex
        fields = {"model_id": m, "timestamps_granularity": "word", "tag_audio_events": "false"}
        if lang:
            fields["language_code"] = lang
        body = b"".join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items())
        body += (f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="{os.path.basename(src)}"\r\n'
                 f'Content-Type: application/octet-stream\r\n\r\n').encode() + data + f"\r\n--{b}--\r\n".encode()
        r = urllib.request.Request("https://api.elevenlabs.io/v1/speech-to-text", data=body, method="POST",
                                   headers={"xi-api-key": key, "Content-Type": f"multipart/form-data; boundary={b}"})
        try:
            with urllib.request.urlopen(r, timeout=600) as x:
                res = json.loads(x.read()); res["_model"] = m
                return res
        except urllib.error.HTTPError as e:
            last = f"{m}: {e.code} {e.read().decode('utf-8', 'replace')[:300]}"
            print("::warning::" + last)
    raise SystemExit("Scribe не сработал: " + str(last))


def run_eleven(src, out, lang, models):
    res = scribe(src, lang, models)
    words = [w for w in res.get("words") or [] if w.get("type") == "word"]
    rows, cur = [], []
    for w in words:  # фразы: по знаку конца предложения или паузе > 0.8 с
        if cur and (w["start"] - cur[-1]["end"] > 0.8):
            rows.append(cur); cur = []
        cur.append(w)
        if w["text"].rstrip().endswith((".", "!", "?")):
            rows.append(cur); cur = []
    if cur:
        rows.append(cur)
    segs = [{"start": round(r[0]["start"], 2), "end": round(r[-1]["end"], 2), "text": " ".join(w["text"].strip() for w in r)} for r in rows]
    dur = segs[-1]["end"] if segs else 0
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    json.dump({"src": src, "engine": "eleven/" + res["_model"], "language": res.get("language_code"), "duration": dur,
               "text": res.get("text", ""), "segments": segs,
               "words": [{"w": w["text"].strip(), "s": round(w["start"], 3), "e": round(w["end"], 3)} for w in words]},
              open(out + ".json", "w"), ensure_ascii=False, indent=1)
    with open(out + ".txt", "w") as f:
        f.write(f"# {src} · {res['_model']} · язык {res.get('language_code')} · {tc(dur)}\n\n")
        for r in segs:
            f.write(f"[{tc(r['start'])}–{tc(r['end'])}] {r['text']}\n")
        f.write("\n# Сплошным текстом\n\n" + res.get("text", "").strip() + "\n")
    print(f"{out}: {res['_model']} {len(segs)} фраз")


def main(paths):
    models = {}
    for jf in paths:
        job = json.load(open(jf))
        name = job.get("model", "large-v3")
        for f in job["files"]:
            if os.path.exists(f["out"] + ".json") and not job.get("force"):
                print("skip (уже есть)", f["out"])
                continue
            if job.get("engine") == "eleven":
                run_eleven(f["in"], f["out"], job.get("lang"), job.get("models") or ["scribe_v2", "scribe_v1"])
                continue
            if name not in models:
                from faster_whisper import WhisperModel
                models[name] = WhisperModel(name, device="cpu", compute_type="int8")
            run_file(models[name], f["in"], f["out"], job.get("lang"), job.get("opts"))


if __name__ == "__main__":
    main(sys.argv[1:])
