"""Voice every episode whose voiceover.txt changed since its last successful take — directly via the ElevenLabs API.
episodes/<slug>/voiceover.txt  -> episodes/<slug>/audio/{voice.mp3, result.json, meta.json}
result.json: {"words": [{"word", "start", "end"}], "duration_seconds", "alignment"} — the format tighten.py / noir.Timing read.
Voice, model and settings: config/voice.json. Key: env ELEVENLABS_API_KEY (GitHub secret), never in files.
Idempotent: hash of text+settings in audio/meta.json, so the same text is never paid for twice."""
import base64, glob, hashlib, json, os, sys, time, urllib.error, urllib.request

API = "https://api.elevenlabs.io/v1"
CFG = "config/voice.json"
cfg = json.load(open(CFG, encoding="utf-8"))
KEY = os.environ.get("ELEVENLABS_API_KEY", "").strip()
MAX_CHARS = 9000


class ApiError(Exception):
    pass


def call(method, path, body=None, timeout=300):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method,
                                 headers={"xi-api-key": KEY, "Content-Type": "application/json", "Accept": "application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            txt = e.read().decode("utf-8", "replace")[:800]
            if e.code in (429, 500, 502, 503, 504) and attempt < 3:
                time.sleep(10 * (attempt + 1)); continue
            raise ApiError(f"HTTP {e.code} {method} {path}: {txt}")
        except urllib.error.URLError as e:
            if attempt < 3:
                time.sleep(10 * (attempt + 1)); continue
            raise ApiError(f"network error {method} {path}: {e}")


def ensure_voice():
    """Library (shared) voices must be in 'My Voices' before the API can use them: add once if missing."""
    vid = cfg["voice_id"]
    try:
        call("GET", f"/voices/{vid}", timeout=60)
        return vid
    except ApiError as e:
        if "HTTP 404" not in str(e) and "HTTP 400" not in str(e):
            raise
        owner = cfg.get("public_owner_id")
        if not owner:
            raise ApiError(f"voice {vid} not found in this ElevenLabs account and no public_owner_id to add it: {e}")
    _, r = call("POST", f"/voices/add/{owner}/{vid}", {"new_name": cfg.get("voice_name", "Narrator")[:60]}, timeout=60)
    new = r.get("voice_id") or vid
    print(f"voice added to the account: {new}")
    if new != vid:
        cfg["voice_id"] = new
        json.dump(cfg, open(CFG, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return new


def synth(voice_id, text, model):
    body = {"text": text, "model_id": model, "voice_settings": cfg.get("voice_settings") or {},
            "apply_text_normalization": cfg.get("apply_text_normalization", "auto")}
    if cfg.get("language_code") and model != "eleven_multilingual_v2":
        body["language_code"] = cfg["language_code"]
    fmt = cfg.get("output_format", "mp3_44100_128")
    _, r = call("POST", f"/text-to-speech/{voice_id}/with-timestamps?output_format={fmt}", body)
    if not r.get("audio_base64"):
        raise ApiError("empty audio in response")
    return r


def words_from(al):
    """Group character timings into words split on whitespace (punctuation stays attached, '—' is its own word)."""
    out, cur, s, e = [], "", None, None
    for ch, a, b in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
        if ch.isspace():
            if cur:
                out.append({"word": cur, "start": round(s, 3), "end": round(e, 3)})
            cur, s = "", None
            continue
        if s is None:
            s = a
        cur += ch; e = b
    if cur:
        out.append({"word": cur, "start": round(s, 3), "end": round(e, 3)})
    return out


def run(ep_dir):
    text = open(os.path.join(ep_dir, "voiceover.txt"), encoding="utf-8").read().strip()
    if len(text) > MAX_CHARS:
        raise ApiError(f"{ep_dir}: text is {len(text)} chars, limit {MAX_CHARS}")
    settings = {k: cfg.get(k) for k in ("voice_id", "model_id", "language_code", "voice_settings", "apply_text_normalization", "output_format")}
    h = hashlib.sha256((text + json.dumps(settings, sort_keys=True)).encode()).hexdigest()
    out = os.path.join(ep_dir, "audio"); meta_p = os.path.join(out, "meta.json")
    if os.path.exists(meta_p) and json.load(open(meta_p)).get("hash") == h:
        print(ep_dir, "up to date"); return
    vid = ensure_voice()
    model = cfg.get("model_id", "eleven_multilingual_v2")
    try:
        r = synth(vid, text, model)
    except ApiError as e:
        fb = cfg.get("fallback_model_id")
        if not fb or fb == model or "HTTP 4" not in str(e) or "model" not in str(e).lower():
            raise
        print(f"::warning::model {model} rejected ({str(e)[:200]}); falling back to {fb}")
        model = fb
        r = synth(vid, text, model)
    al = r.get("alignment") or r.get("normalized_alignment")
    if not al:
        raise ApiError("response has no alignment (word timings)")
    words = words_from(al)
    dur = round(max(al["character_end_times_seconds"]) + 0.3, 3)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "voice.mp3"), "wb") as f:
        f.write(base64.b64decode(r["audio_base64"]))
    json.dump({"schema": "el-timestamps/v1", "source": "elevenlabs-direct", "model_id": model, "voice_id": vid,
               "duration_seconds": dur, "alignment": al, "normalized_alignment": r.get("normalized_alignment"), "words": words},
              open(os.path.join(out, "result.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump({"hash": h, "model_id": model, "voice_id": vid, "chars": len(text), "duration_s": dur, "words": len(words),
               "files": sorted(os.listdir(out))}, open(meta_p, "w"), ensure_ascii=False, indent=1)
    print(f"::notice::{ep_dir}: {len(words)} words, {dur:.1f}s, model {model}, {len(text)} chars")


if __name__ == "__main__":
    eps = sorted(glob.glob("episodes/*/voiceover.txt"))
    if not KEY:
        print("::error::Secret ELEVENLABS_API_KEY is missing: Settings -> Secrets and variables -> Actions -> New repository secret")
        sys.exit(1)
    if not eps or "--check" in sys.argv:  # free key check: plan, characters left, voice availability
        try:
            _, s = call("GET", "/user/subscription", timeout=60)
            print(f"::notice::ElevenLabs key OK: tier {s.get('tier')}, characters {s.get('character_count')}/{s.get('character_limit')} used")
        except ApiError as e:
            print(f"::error::ElevenLabs key check failed (key permissions need User read / Text to Speech / Voices): {e}"); sys.exit(1)
        try:
            print(f"::notice::voice ready: {ensure_voice()}")
        except ApiError as e:
            print(f"::warning::voice check failed: {e}")
        sys.exit(0)
    failed = []
    for ep in eps:
        try:
            run(os.path.dirname(ep))
        except ApiError as e:
            print(f"::error::{os.path.dirname(ep)}: {e}"); failed.append(ep)
    sys.exit(1 if failed else 0)
