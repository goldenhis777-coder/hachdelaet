"""Voice every episode whose voiceover.txt changed since its last successful render.
episodes/<slug>/voiceover.txt  -> episodes/<slug>/audio/{voice.mp3, subtitles.srt, result.json, ...}
Voice/template settings: config/voice.json. Idempotent: hash of text+settings in audio/meta.json
prevents paying twice for the same text."""
import glob, hashlib, json, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from lumean import call, download, ApiError

CFG = "config/voice.json"
cfg = json.load(open(CFG))

def ensure_template():
    if cfg.get("template_id"):
        return cfg["template_id"]
    body = {"service_key": "elevenlabs", "name": cfg.get("template_name", "invest-series narrator"),
            "config": {"tts_settings": cfg["tts_settings"]}}
    _, r = call("POST", "/templates", body)
    cfg["template_id"] = r["data"]["id"]
    json.dump(cfg, open(CFG, "w"), ensure_ascii=False, indent=2)
    print("template created:", cfg["template_id"])
    return cfg["template_id"]

TERMINAL = {"completed", "result_delivered", "failed", "compensated", "cancelled"}

def run(ep_dir):
    text = open(os.path.join(ep_dir, "voiceover.txt"), encoding="utf-8").read().strip()
    h = hashlib.sha256((text + json.dumps(cfg["tts_settings"], sort_keys=True)).encode()).hexdigest()
    out = os.path.join(ep_dir, "audio"); meta_p = os.path.join(out, "meta.json")
    if os.path.exists(meta_p) and json.load(open(meta_p)).get("hash") == h:
        print(ep_dir, "up to date"); return
    tid = ensure_template()
    _, pv = call("POST", "/orders/chunks/preview", {"template_id": tid, "input_text": text})
    print("preview summary:", json.dumps((pv.get("data") or {}).get("summary"), ensure_ascii=False))
    _, o = call("POST", "/orders", {"template_id": tid, "input_text": text, "name": os.path.basename(ep_dir)})
    oid = o["data"]["id"]; print("order", oid, o["data"]["status"])
    retried, t0 = False, time.time()
    while True:
        time.sleep(10)
        _, s = call("GET", f"/orders/{oid}"); d = s["data"]; st = d["status"]
        print(f"  {st} {d.get('completed_chunks')}/{d.get('total_chunks')} eta={d.get('eta_seconds')}")
        if st in TERMINAL: break
        if st == "partially_completed":
            failed = [i for i in d.get("items", []) if i.get("status") == "failed"]
            flagged = [i for i in d.get("items", []) if i.get("status") == "policy_flagged"]
            if flagged: raise ApiError(f"policy_flagged chunks, text must be edited: {[i.get('id') for i in flagged]}")
            if failed and not retried:
                call("POST", f"/orders/{oid}/items/retry-failed", {}); retried = True; print("  retry-failed sent")
        if time.time() - t0 > 40 * 60: raise ApiError("timeout waiting for order")
    if st not in ("completed", "result_delivered"):
        raise ApiError(f"order ended with status {st}: {json.dumps(d.get('result'), ensure_ascii=False)}")
    os.makedirs(out, exist_ok=True)
    res = d.get("result") or {}
    for p in (res.get("files") or []):
        download(p, os.path.join(out, "voice" + os.path.splitext(p)[1]))
    for p in (res.get("service_files") or []):
        download(p, os.path.join(out, os.path.basename(p)))
    json.dump({"hash": h, "order_id": oid, "duration_ms": d.get("total_duration_ms"),
               "price_lmc": d.get("price_formatted"), "files": os.listdir(out)},
              open(meta_p, "w"), ensure_ascii=False, indent=1)
    print("saved:", os.listdir(out))

for ep in sorted(glob.glob("episodes/*/voiceover.txt")):
    run(os.path.dirname(ep))
