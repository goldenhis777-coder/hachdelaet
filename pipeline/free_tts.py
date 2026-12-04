"""Бесплатная озвучка на пробу, когда Lumean недоступен: Gemini TTS (ключ GEMINI_API_KEY) и Microsoft Edge (без ключа).
jobs/freetts/<name>.json: {"text_file": "episodes/x/dialogue.txt", "out": "episodes/x/audio/free",
  "gemini_voices": ["Charon", "Orus"], "edge_voices": ["ru-RU-DmitryNeural"], "style": "..."}
Пишет <out>/<движок>_<голос>.mp3."""
import base64, json, os, subprocess, sys, urllib.request, asyncio

def text_of(path):
    return "\n".join(l[2:].strip() if l[:2] in ("A:", "B:") else l.strip() for l in open(path, encoding="utf-8") if l.strip())

def gemini(text, voice, out, style):
    key = os.environ.get("GEMINI_API_KEY")
    if not key: print("::warning::нет GEMINI_API_KEY"); return
    prompt = (style + "\n\n" + text) if style else text
    for model in ["gemini-2.5-pro-preview-tts", "gemini-2.5-flash-preview-tts", "gemini-3-flash-preview-tts", "gemini-2.5-flash-tts", "gemini-2.5-pro-tts"]:
        body = {"contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseModalities": ["AUDIO"],
                                     "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
        req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}",
                                     data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        try:
            r = json.loads(urllib.request.urlopen(req, timeout=300).read())
        except urllib.error.HTTPError as e:
            print(f"::warning::gemini {model} {e.code} {e.read()[:300]!r}"); continue
        part = r["candidates"][0]["content"]["parts"][0]["inlineData"]
        pcm = base64.b64decode(part["data"]); rate = 24000
        mt = part.get("mimeType", "")
        if "rate=" in mt: rate = int(mt.split("rate=")[1].split(";")[0])
        raw = out + ".pcm"; open(raw, "wb").write(pcm)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(rate), "-ac", "1", "-i", raw, "-b:a", "192k", out], check=True)
        os.remove(raw); print(f"::notice::{out} ← {model}"); return

def edge(text, voice, out, rate):
    import edge_tts
    asyncio.run(edge_tts.Communicate(text, voice, rate=rate).save(out)); print(f"::notice::{out}")

for jf in sys.argv[1:]:
    job = json.load(open(jf)); os.makedirs(job["out"], exist_ok=True)
    text = text_of(job["text_file"])
    for v in job.get("gemini_voices", []):
        p = f'{job["out"]}/gemini_{v}.mp3'
        if not os.path.exists(p): gemini(text, v, p, job.get("style", ""))
    for v in job.get("edge_voices", []):
        p = f'{job["out"]}/edge_{v}.mp3'
        if not os.path.exists(p): edge(text, v, p, job.get("edge_rate", "-4%"))
