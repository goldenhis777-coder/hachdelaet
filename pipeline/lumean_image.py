"""Картинки через Lumean (Nano Banana и др.) по job-файлам jobs/lumean_img/*.json.
job: {"models": ["nano-banana-pro", "nano-banana-2"], "out_dir": "samples/images/<name>",
      "steps": [{"id": "base", "prompt": "..."},
                {"id": "mouth_a", "refs": ["base"], "prompt": "..."}]}
refs — id предыдущих шагов (или пути к файлам): шаг идёт через /v1/images/edits.
Готовый файл <out_dir>/<id>.png не перегенерируется (удалить файл = заказать заново).
Ключ — только из секрета LUMEAN_API_KEY."""
import glob, json, os, sys, uuid, urllib.request, urllib.error

KEY = os.environ.get("LUMEAN_API_KEY", "").strip()
if not KEY: sys.exit("::error::нет секрета LUMEAN_API_KEY")
API = "https://api.lumean.app"


def http(method, url, data=None, headers=None, timeout=600):
    h = {"Authorization": f"Bearer {KEY}", "X-API-KEY": KEY, "X-Display-Currency": "USD"}
    h.update(headers or {})
    r = urllib.request.Request(url, method=method, data=data, headers=h)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as f: return f.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode(errors='replace')[:500]}")


def price(model):
    try:
        d = json.loads(http("GET", f"{API}/api/public/ai/models/{model}", timeout=30))["data"]["models"][0]
        p = d.get("price") or {}
        print(f"::notice::{model}: цена {json.dumps({k: v.get('per_call_display', v.get('per_mtok_display')) for k, v in p.items() if v})} USD (справочно)")
        return d.get("billing_available", True)
    except Exception as e:
        print(f"::warning::{model}: цену не узнал: {e}"); return True


def multipart(fields, files):
    b = uuid.uuid4().hex; out = []
    for k, v in fields.items():
        out += [f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()]
    for k, path in files:
        out += [f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"; filename=\"{os.path.basename(path)}\"\r\n"
                f"Content-Type: image/png\r\n\r\n".encode(), open(path, "rb").read(), b"\r\n"]
    out.append(f"--{b}--\r\n".encode())
    return b"".join(out), f"multipart/form-data; boundary={b}"


def save(resp, out):
    d = json.loads(resp)["data"][0]
    if d.get("b64_json"):
        import base64; blob = base64.b64decode(d["b64_json"])
    else:
        try: blob = http("GET", d["url"], timeout=120)
        except RuntimeError:
            with urllib.request.urlopen(d["url"], timeout=120) as f: blob = f.read()
    open(out, "wb").write(blob)


def run(job_path):
    job = json.load(open(job_path, encoding="utf-8"))
    out_dir = job["out_dir"]; os.makedirs(out_dir, exist_ok=True)
    models = [m for m in job["models"] if price(m)]
    for st in job["steps"]:
        out = os.path.join(out_dir, st["id"] + ".png")
        if os.path.exists(out): continue
        refs = [r if os.path.exists(r) else os.path.join(out_dir, r + ".png") for r in st.get("refs", [])]
        ok = False
        for m in models:
            try:
                if refs:
                    body, ct = multipart({"model": m, "prompt": st["prompt"]}, [("image[]", p) for p in refs])
                    resp = http("POST", f"{API}/v1/images/edits", body, {"Content-Type": ct})
                else:
                    resp = http("POST", f"{API}/v1/images/generations",
                                json.dumps({"model": m, "prompt": st["prompt"]}).encode(), {"Content-Type": "application/json"})
                save(resp, out); print(f"::notice::{st['id']}: готово ({m})"); ok = True; break
            except Exception as e:
                print(f"::warning::{st['id']} / {m}: {e}")
        if not ok:
            print(f"::error::{st['id']}: ни одна модель не отдала картинку"); return 1
    return 0


rc = 0
for p in sorted(glob.glob("jobs/lumean_img/*.json")):
    print("job:", p); rc |= run(p)
sys.exit(rc)
