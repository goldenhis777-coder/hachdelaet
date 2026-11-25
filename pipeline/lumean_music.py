"""Музыка (подложка) через Lumean music (ElevenLabs Music): jobs/music/*.json →
{"out_dir": "...", "prompt": "...", "n_variants": 2, "music_length_ms": 30000, "force_instrumental": true}
→ out_dir/v1.mp3, v2.mp3 … Трек максимум 30 с — для длинной подложки зацикливаем при монтаже."""
import glob, json, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from lumean import call, download, ApiError

for jp in sorted(glob.glob("jobs/music/*.json")):
    j = json.load(open(jp)); od = j["out_dir"]
    if os.path.exists(os.path.join(od, "v1.mp3")): continue
    os.makedirs(od, exist_ok=True)
    td = {k: j[k] for k in ("prompt", "n_variants", "music_length_ms", "force_instrumental") if k in j}
    _, o = call("POST", "/orders", {"task_type": "music", "task_data": td, "name": os.path.basename(od)})
    oid = o["data"]["id"]; print("music order", oid, flush=True); t0 = time.time()
    while True:
        time.sleep(8); _, s = call("GET", f"/orders/{oid}"); d = s["data"]
        if d["status"] in ("completed", "result_delivered", "failed", "cancelled", "compensated", "partially_completed"): break
        if time.time() - t0 > 1200: raise ApiError("timeout")
    files = (d.get("result") or {}).get("files") or []
    for i, p in enumerate(files): download(p, os.path.join(od, f"v{i + 1}{os.path.splitext(p)[1]}"))
    print(f"::notice::музыка {od}: {d['status']}, файлов {len(files)}", flush=True)
