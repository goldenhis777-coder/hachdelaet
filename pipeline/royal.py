"""RoyalTechno API (Veo 3.1, Nano Banana, Seedance, ElevenLabs) — проверка аккаунта и генерации по job-файлам.
    python3 pipeline/royal.py check            # баланс, лимиты, модели и цены → лог + samples/royal/models.json
    python3 pipeline/royal.py run              # все jobs/royal/*.json: шаги без готового файла
job: {"out_dir": "samples/royal/<name>", "concurrency": 2, ["done": true — больше не генерировать],
      "steps": [{"id": "clip01", "model": "veo-3.1", "input": {...}}]}
В input можно писать "start_image_file": "путь/к/кадру.png" — уйдёт как data URI в start_image_url.
Ключ — только из секрета ROYAL_API_KEY; в лог и файлы не пишется."""
import base64, glob, json, mimetypes, os, sys, time, uuid, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

KEY = os.environ.get("ROYAL_API_KEY", "").strip()
if not KEY: sys.exit("::error::нет секрета ROYAL_API_KEY")
API = "https://api.royaltechno.cc/v1"
UA = "hachdelaet-pipeline/1.0"


def call(method, path, body=None, idem=None, timeout=120):
    h = {"Authorization": f"Bearer {KEY}", "User-Agent": UA, "Accept": "application/json"}
    data = None
    if body is not None:
        h["Content-Type"] = "application/json"; data = json.dumps(body).encode()
    if idem: h["Idempotency-Key"] = idem
    for attempt in range(6):
        r = urllib.request.Request(API + path, method=method, data=data, headers=h)
        try:
            with urllib.request.urlopen(r, timeout=timeout) as f: return json.loads(f.read() or b"{}")
        except urllib.error.HTTPError as e:
            txt = e.read().decode(errors="replace")[:600]
            if e.code in (429, 502, 503, 504, 520, 522, 524):      # перегрузка/сбой прокси — подождать и повторить
                time.sleep(int(e.headers.get("Retry-After") or 10)); continue
            raise RuntimeError(f"{method} {path}: HTTP {e.code}: {txt}")
    raise RuntimeError(f"{method} {path}: слишком много повторов")


def scrub(x):
    if isinstance(x, dict): return {k: scrub(v) for k, v in x.items() if not any(s in k.lower() for s in ("key", "token", "secret"))}
    if isinstance(x, list): return [scrub(v) for v in x]
    return x


def check():
    acc = scrub(call("GET", "/account"))
    print("::notice::account:", json.dumps(acc, ensure_ascii=False)[:3000])
    os.makedirs("samples/royal", exist_ok=True)
    out = {}
    for p in ("/models", "/pricing"):
        try: out[p] = call("GET", p)
        except Exception as e: out[p] = {"error": str(e)}
    json.dump(out, open("samples/royal/models.json", "w"), ensure_ascii=False, indent=1)
    print("::notice::models:", json.dumps(out["/models"], ensure_ascii=False)[:3000])


def data_uri(path):
    mt = mimetypes.guess_type(path)[0] or "image/png"
    return f"data:{mt};base64," + base64.b64encode(open(path, "rb").read()).decode()


def out_url(o):
    if isinstance(o, str):
        return o if o.startswith("http") else None
    if isinstance(o, dict):
        for k in ("url", "image_url", "video_url"):
            if isinstance(o.get(k), str) and o[k].startswith("http"): return o[k]
        for v in o.values():
            u = out_url(v)
            if u: return u
    if isinstance(o, list):
        for v in o:
            u = out_url(v)
            if u: return u
    return None


def one(step, out_dir):
    inp = dict(step["input"])
    for k_file, k_url in (("start_image_file", "start_image_url"), ("end_image_file", "end_image_url")):
        if k_file in inp: inp[k_url] = data_uri(inp.pop(k_file))
    if "reference_image_files" in inp: inp["reference_image_urls"] = [data_uri(p) for p in inp.pop("reference_image_files")]
    j = call("POST", "/jobs", {"model": step["model"], "input": inp}, idem=str(uuid.uuid5(uuid.NAMESPACE_URL, out_dir + step["id"] + json.dumps(step, sort_keys=True))))
    jid = j["id"]; print(f"{step['id']}: {jid} queued, стоимость {j.get('cost_usd_cents')}¢", flush=True)
    poll = 10 if step["model"].startswith(("veo", "seedance", "omni", "grok")) else 5
    t0 = time.time()
    while time.time() - t0 < 1800:
        time.sleep(poll)
        s = call("GET", f"/jobs/{jid}")
        if s["status"] == "succeeded":
            url = out_url(s.get("output"))   # у моделей разный формат: url / urls / images[{url}]
            if not url: raise RuntimeError(f"нет ссылки в ответе: {json.dumps(s.get('output'), ensure_ascii=False)[:300]}")
            ext = os.path.splitext(url.split("?")[0])[1] or ".bin"
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=300) as f: blob = f.read()
            dst = os.path.join(out_dir, step["id"] + ext); open(dst, "wb").write(blob)
            print(f"::notice::{step['id']}: готово {dst} ({len(blob)//1024} КБ), {s.get('cost_usd_cents')}¢, notice={s.get('notice')}")
            return True
        if s["status"] in ("failed", "canceled"):
            print(f"::warning::{step['id']}: {s['status']}: {json.dumps(s.get('error') or s, ensure_ascii=False)[:500]}"); return False
    print(f"::warning::{step['id']}: не дождался"); return False


def run():
    rc = 0
    for p in sorted(glob.glob("jobs/royal/*.json")):
        job = json.load(open(p, encoding="utf-8")); out_dir = job["out_dir"]; os.makedirs(out_dir, exist_ok=True)
        if job.get("done"): print("job:", p, "— done, пропуск"); continue      # mp4 нет в git: без флага всё сгенерилось бы заново
        todo = [s for s in job["steps"] if not glob.glob(os.path.join(out_dir, s["id"] + ".*"))]
        print("job:", p, "шагов к генерации:", len(todo))
        try:   # сбой одного задания (таймаут API) не должен останавливать остальные
            with ThreadPoolExecutor(max_workers=job.get("concurrency", 2)) as ex:
                res = list(ex.map(lambda s: one(s, out_dir), todo))
        except Exception as e:
            print(f"::warning::{p}: {type(e).__name__}: {e}"); res = [False]
        if not all(res): rc = 1
    return rc


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "check": check()
    else: sys.exit(run())
