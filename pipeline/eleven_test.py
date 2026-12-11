"""Проба голоса ElevenLabs: один текст — несколько моделей/настроек, чтобы владелец выбрал на слух.
jobs/eleven_test/<name>.json: {"voice_id": "...", "text": "...", "variants": [{"id": "a", "model_id": "...", "voice_settings": {...},
"language_code": "ru"}]} → samples/eleven_test/<name>/<id>.mp3 (готовые пропускаются) + voice_info.json (дообучение PVC по моделям).
Ключ — только секрет ELEVENLABS_API_KEY."""
import glob, json, os, urllib.error, urllib.request

API = "https://api.elevenlabs.io/v1"


def req(path, body=None, raw=False):
    r = urllib.request.Request(API + path, data=json.dumps(body).encode() if body else None, method="POST" if body else "GET",
                               headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=180) as x:
        return x.read() if raw else json.loads(x.read())


for jf in sorted(glob.glob("jobs/eleven_test/*.json")):
    job = json.load(open(jf, encoding="utf-8")); name = os.path.splitext(os.path.basename(jf))[0]
    out = os.path.join("samples/eleven_test", name); os.makedirs(out, exist_ok=True)
    try:
        v = req(f"/voices/{job['voice_id']}")
        info = {k: v.get(k) for k in ("name", "category", "fine_tuning", "settings", "labels", "high_quality_base_model_ids")}
        info["samples"] = len(v.get("samples") or [])
        json.dump(info, open(os.path.join(out, "voice_info.json"), "w"), ensure_ascii=False, indent=1, default=str)
        ft = (v.get("fine_tuning") or {})
        print(f"::notice::голос {v.get('name')} · {v.get('category')} · состояние дообучения: {json.dumps(ft.get('state'), ensure_ascii=False)[:300]}")
    except Exception as e:
        print("::warning::информация о голосе:", e)
    for it in job["variants"]:
        p = os.path.join(out, it["id"] + ".mp3")
        if os.path.exists(p): continue
        body = {"text": it.get("text", job["text"]), "model_id": it["model_id"], "voice_settings": it.get("voice_settings", {})}
        if it.get("language_code"): body["language_code"] = it["language_code"]
        try:
            data = req(f"/text-to-speech/{job['voice_id']}?output_format=mp3_44100_192", body, raw=True); open(p, "wb").write(data)
            print(f"::notice::{it['id']}: готово ({it['model_id']})")
        except urllib.error.HTTPError as e:
            print(f"::warning::{it['id']} ({it['model_id']}): {e.code} {e.read().decode('utf-8', 'replace')[:300]}")
