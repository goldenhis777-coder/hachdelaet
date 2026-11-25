"""ElevenLabs Voice Changer (speech-to-speech): речь из клипа Veo → голос Андрея. Тайминг не меняется — губы Veo
остаются точными, видео идёт с родной скоростью. Плюс проверка: распознаём, что именно сказал Veo (Scribe).

Ключ — только секрет ELEVENLABS_API_KEY (GitHub Actions), никогда не в файлах и не в логах.

    python3 pipeline/eleven_sts.py --check     тариф, остаток кредитов, доступен ли голос
    python3 pipeline/eleven_sts.py             обработать jobs/sts/*.json

jobs/sts/<name>.json:
    {"voice_id": "...", "public_owner_id": "...", "voice_name": "...", "model_id": "eleven_multilingual_sts_v2",
     "remove_background_noise": true, "transcribe": true, "files": [{"in": "path.mp3", "out": "path.mp3"}]}
Готовый out пропускается (повтор не стоит денег)."""
import glob, json, os, sys, time, urllib.request, urllib.error, uuid

API = "https://api.elevenlabs.io/v1"


def key():
    k = os.environ.get("ELEVENLABS_API_KEY")
    if not k: sys.exit("::error::нет секрета ELEVENLABS_API_KEY (GitHub → Settings → Secrets → Actions)")
    return k


def req(method, path, body=None, ctype=None, raw=False, timeout=300, retries=3):
    h = {"xi-api-key": key(), "Accept": "*/*"}
    if ctype: h["Content-Type"] = ctype
    for a in range(retries):
        try:
            with urllib.request.urlopen(urllib.request.Request(API + path, data=body, method=method, headers=h), timeout=timeout) as r:
                d = r.read(); return d if raw else json.loads(d)
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")[:600]
            if e.code in (429, 500, 502, 503) and a < retries - 1: time.sleep(6 * (a + 1)); continue
            raise RuntimeError(f"{method} {path.split('?')[0]} → {e.code}: {msg}")


def multipart(fields, files):
    b = uuid.uuid4().hex; out = bytearray()
    for k, v in fields.items():
        out += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    for k, (fn, data, ct) in files.items():
        out += f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{fn}"\r\nContent-Type: {ct}\r\n\r\n'.encode() + data + b"\r\n"
    out += f"--{b}--\r\n".encode()
    return bytes(out), f"multipart/form-data; boundary={b}"


def subscription():
    try: s = req("GET", "/user/subscription")
    except RuntimeError as e:
        print("::notice::тариф не прочитать (у ключа нет права user_read) — не мешает работе", flush=True); return {}
    used, lim = s.get("character_count"), s.get("character_limit")
    print(f"::notice::ElevenLabs: тариф {s.get('tier')}, статус {s.get('status')}, кредиты {used}/{lim} "
          f"(осталось {None if lim is None else lim - used})", flush=True)
    return s


def ensure_voice(vid, owner=None, name=None):
    try:
        v = req("GET", f"/voices/{vid}"); print(f"::notice::голос доступен: {v.get('name')}", flush=True); return True
    except RuntimeError as e:
        if "missing_permissions" in str(e):
            print("::notice::список голосов не прочитать (нет права voices_read) — пробую конвертировать сразу", flush=True); return True
        print("голоса нет в «Моих голосах»:", str(e)[:200], flush=True)
    if not owner: print("::error::нет public_owner_id — добавьте голос в ElevenLabs → Voice Library → Add to my voices"); return False
    body = json.dumps({"new_name": name or vid}).encode()
    try:
        req("POST", f"/voices/add/{owner}/{vid}", body, "application/json"); print(f"::notice::голос добавлен в аккаунт: {name}", flush=True); return True
    except RuntimeError as e:
        print("::error::не удалось добавить голос:", str(e)[:300]); return False


def convert(job, f):
    data = open(f["in"], "rb").read()
    fields = {"model_id": job.get("model_id", "eleven_multilingual_sts_v2"),
              "remove_background_noise": "true" if job.get("remove_background_noise", True) else "false"}
    if job.get("voice_settings"): fields["voice_settings"] = json.dumps(job["voice_settings"])
    body, ct = multipart(fields, {"audio": (os.path.basename(f["in"]), data, "audio/mpeg")})
    audio = req("POST", f"/speech-to-speech/{job['voice_id']}?output_format=mp3_44100_128", body, ct, raw=True)
    os.makedirs(os.path.dirname(f["out"]) or ".", exist_ok=True); open(f["out"], "wb").write(audio)


def transcribe(path):
    body, ct = multipart({"model_id": "scribe_v1", "language_code": "ru", "timestamps_granularity": "word"},
                         {"file": (os.path.basename(path), open(path, "rb").read(), "audio/mpeg")})
    r = req("POST", "/speech-to-text", body, ct)
    words = [dict(word=w["text"], start=w["start"], end=w["end"]) for w in r.get("words", []) if w.get("type") == "word"]
    base = os.path.splitext(path)[0]
    json.dump({"text": r.get("text", ""), "words": words}, open(base + ".stt.json", "w"), ensure_ascii=False, indent=1)
    return r.get("text", "")


def main():
    jobs = sorted(glob.glob("jobs/sts/*.json"))
    subscription()
    if "--check" in sys.argv:
        for p in jobs:
            j = json.load(open(p)); ensure_voice(j["voice_id"], j.get("public_owner_id"), j.get("voice_name"))
        return
    bad = 0
    for p in jobs:
        j = json.load(open(p))
        if all(os.path.exists(f["out"]) for f in j["files"]): continue
        if not ensure_voice(j["voice_id"], j.get("public_owner_id"), j.get("voice_name")): sys.exit(1)
        for f in j["files"]:
            if os.path.exists(f["out"]): continue
            try:
                convert(j, f)
                t = transcribe(f["out"]) if j.get("transcribe") else ""
                print(f"::notice::{os.path.basename(f['out'])}: {t[:150]}", flush=True)
            except RuntimeError as e:
                bad += 1; print(f"::warning::{f['in']}: {e}", flush=True)
    subscription()
    if bad: sys.exit(1)


if __name__ == "__main__":
    main()
