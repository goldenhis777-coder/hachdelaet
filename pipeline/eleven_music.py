"""Музыка через ElevenLabs Music (аккаунт владельца, секрет ELEVENLABS_API_KEY) — подложки для роликов.
jobs/eleven_music/<name>.json: {"out_dir": "samples/music/<name>", "tracks": [{"id": "hook_a", "prompt": "...", "ms": 60000}]}
→ out_dir/<id>.mp3 (готовые пропускаются). Только инструментал (force_instrumental).
Звуки: трек с "sfx": true, "sec": 0.5–3 → /v1/sound-generation (звуки появления, переходы)."""
import glob, json, os, urllib.error, urllib.request

for jf in sorted(glob.glob("jobs/eleven_music/*.json")):
    job = json.load(open(jf, encoding="utf-8")); od = job["out_dir"]; os.makedirs(od, exist_ok=True)
    for tr in job["tracks"]:
        p = os.path.join(od, tr["id"] + ".mp3")
        if os.path.exists(p): continue
        if tr.get("sfx"):   # звуковой эффект: /v1/sound-generation
            body = {"text": tr["prompt"], "duration_seconds": tr.get("sec", 1.0), "prompt_influence": tr.get("influence", 0.6)}
            url = "https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_192"
        else:
            body = {"prompt": tr["prompt"], "music_length_ms": tr.get("ms", 60000), "model_id": tr.get("model_id", "music_v1"),
                    "force_instrumental": True}
            url = "https://api.elevenlabs.io/v1/music?output_format=mp3_44100_192"
        r = urllib.request.Request(url, data=json.dumps(body).encode(),
                                   method="POST", headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r, timeout=600) as x: open(p, "wb").write(x.read())
            print(f"::notice::{tr['id']}: готово ({os.path.getsize(p) // 1024} КБ)")
        except urllib.error.HTTPError as e:
            print(f"::warning::{tr['id']}: {e.code} {e.read().decode('utf-8', 'replace')[:400]}")
