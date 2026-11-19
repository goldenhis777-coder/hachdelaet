"""Генерация картинки через Gemini API (Nano Banana и родственные модели) по job-файлу.
job.json: {"model": "...", "prompt": "...", "refs": ["assets/mad_full.jpg", ...], "out": "samples/images/x.png",
           "fallback_models": ["...", ...]}
Ключ — только из секрета GEMINI_API_KEY. Сначала печатает список доступных моделей с картинками.
    python3 pipeline/gen_image.py jobs/<имя>.json"""
import base64, json, mimetypes, os, sys, urllib.request, urllib.error

KEY = os.environ.get("GEMINI_API_KEY", "").strip()
BASE = "https://generativelanguage.googleapis.com/v1beta"
if not KEY: sys.exit("::error::нет секрета GEMINI_API_KEY")


def req(method, path, body=None):
    r = urllib.request.Request(BASE + path, method=method, headers={"x-goog-api-key": KEY, "Content-Type": "application/json"},
                               data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(r, timeout=300) as f: return json.loads(f.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode()[:600]}")


job = json.load(open(sys.argv[1], encoding="utf-8"))
try:
    ms = req("GET", "/models?pageSize=1000").get("models", [])
    img = [m["name"].split("/")[-1] for m in ms if "image" in m["name"]]
    print("::notice::модели с картинками для этого ключа:", ", ".join(img) or "нет")
except Exception as e:
    print("::warning::список моделей:", e); img = []

parts = [{"text": job["prompt"]}]
for p in job.get("refs", []):
    parts.append({"inline_data": {"mime_type": mimetypes.guess_type(p)[0] or "image/jpeg", "data": base64.b64encode(open(p, "rb").read()).decode()}})
body = {"contents": [{"role": "user", "parts": parts}], "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]}}
if job.get("aspect"): body["generationConfig"]["imageConfig"] = {"aspectRatio": job["aspect"]}

for model in [job["model"]] + job.get("fallback_models", []):
    try:
        r = req("POST", f"/models/{model}:generateContent", body)
    except RuntimeError as e:
        print(f"::warning::{model}: {e}"); continue
    for c in r.get("candidates", []):
        for part in (c.get("content") or {}).get("parts", []):
            d = part.get("inline_data") or part.get("inlineData")
            if d:
                out = job["out"]; os.makedirs(os.path.dirname(out), exist_ok=True)
                open(out, "wb").write(base64.b64decode(d["data"]))
                print(f"::notice::{model}: картинка сохранена {out}"); sys.exit(0)
    print(f"::warning::{model}: ответ без картинки: {json.dumps(r)[:400]}")
sys.exit("::error::ни одна модель не вернула картинку")
