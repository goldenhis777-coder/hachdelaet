"""Прямая озвучка через ElevenLabs API (запасной путь, если голоса нет в Lumean).
Ключ — только из секрета ELEVENLABS_API_KEY (GitHub Actions), никогда не в файлах и не в логах.
tts(text, settings, out_dir) → out_dir/voice.mp3 + out_dir/result.json (words: word/start/end — как у Lumean)."""
import base64, json, os, time, urllib.request, urllib.error

API = "https://api.elevenlabs.io/v1"


class ElevenError(Exception): pass


def key():
    k = os.environ.get("ELEVENLABS_API_KEY")
    if not k: raise ElevenError("нет секрета ELEVENLABS_API_KEY")
    return k


def _post(path, body, retries=4):
    for a in range(retries):
        req = urllib.request.Request(API + path, data=json.dumps(body).encode(), method="POST",
                                     headers={"xi-api-key": key(), "Content-Type": "application/json", "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=180) as r: return json.loads(r.read())
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")[:800]
            if e.code in (429, 500, 502, 503) and a < retries - 1: time.sleep(5 * (a + 1)); continue
            raise ElevenError(f"{path} -> {e.code}: {msg}")


def words_from_alignment(al):
    """Посимвольные тайминги → слова."""
    chars, st, en = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    out, cur, s0, e0 = [], "", None, None
    for c, s, e in zip(chars, st, en):
        if c.isspace():
            if cur: out.append(dict(word=cur, start=round(s0, 3), end=round(e0, 3))); cur = ""
            continue
        if not cur: s0 = s
        cur += c; e0 = e
    if cur: out.append(dict(word=cur, start=round(s0, 3), end=round(e0, 3)))
    return out


def tts(text, settings, out_dir):
    vs = settings.get("voice_settings", {})
    body = {"text": text, "model_id": settings.get("model_id", "eleven_multilingual_v2"),
            "voice_settings": {k: vs[k] for k in ("stability", "similarity_boost", "style", "use_speaker_boost", "speed") if k in vs}}
    if settings.get("language_code"): body["language_code"] = settings["language_code"]   # multilingual_v2 его не принимает
    for k in ("previous_text", "next_text"):
        if settings.get(k): body[k] = settings[k]
    try:
        r = _post(f"/text-to-speech/{settings['voice_id']}/with-timestamps?output_format=mp3_44100_128", body)
    except ElevenError as e:
        if "model" in str(e).lower() and body["model_id"] != "eleven_multilingual_v2":       # модель не поддерживает тайминги
            body["model_id"] = "eleven_multilingual_v2"; r = _post(f"/text-to-speech/{settings['voice_id']}/with-timestamps?output_format=mp3_44100_128", body)
        else: raise
    os.makedirs(out_dir, exist_ok=True)
    open(os.path.join(out_dir, "voice.mp3"), "wb").write(base64.b64decode(r["audio_base64"]))
    al = r.get("alignment") or r.get("normalized_alignment")
    words = words_from_alignment(al)
    json.dump({"provider": "elevenlabs", "model_id": body["model_id"], "words": words,
               "duration_seconds": words[-1]["end"] if words else 0}, open(os.path.join(out_dir, "result.json"), "w"), ensure_ascii=False)
    return words
