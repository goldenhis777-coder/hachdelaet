"""Voice every episode whose voiceover.txt changed since its last successful render.
episodes/<slug>/voiceover.txt  -> episodes/<slug>/audio/{voice.mp3, subtitles.srt, result.json, ...}
Voice/template settings: config/voice.json. Idempotent: hash of text+settings in audio/meta.json
prevents paying twice for the same text."""
import glob, hashlib, json, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from lumean import call, download, ApiError

CFG = "config/voice.json"
cfg = json.load(open(CFG))

def find_owner(settings, name):
    """Для голоса из общей библиотеки ElevenLabs нужен public_owner_id — ищем его по voice_id в библиотеке."""
    if settings.get("public_owner_id"): return
    qs = [{"search": name, "required_languages": "ru"}, {"search": (name or "").split(" - ")[0], "required_languages": "ru"},
          {"search": (name or "").split(" - ")[0]}, {"search": settings["voice_id"]}]
    for q in qs:
        try:
            _, v = call("GET", "/voices/elevenlabs/library", query=dict(q, page_size=50))
        except ApiError as e:
            print("library lookup:", str(e)[:200]); continue
        for x in (v.get("data") or {}).get("voices") or []:
            if x.get("voice_id") == settings["voice_id"]:
                settings["public_owner_id"] = x.get("public_owner_id"); print("owner found for", x.get("name")); return
    print("owner not found — пробую без public_owner_id")


def ensure_template():
    if cfg.get("template_id"):
        return cfg["template_id"]
    find_owner(cfg["tts_settings"], cfg.get("voice_name"))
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

def ensure_template_b():
    b = cfg["dialogue"]["B"]
    if b.get("template_id"): return b["template_id"]
    _, r = call("POST", "/templates", {"service_key": "elevenlabs", "name": b.get("template_name", "asker"),
                                       "config": {"tts_settings": b["tts_settings"]}})
    b["template_id"] = r["data"]["id"]; json.dump(cfg, open(CFG, "w"), ensure_ascii=False, indent=2)
    print("template B created:", b["template_id"]); return b["template_id"]


def wait(oid):
    retried, t0 = False, time.time()
    while True:
        time.sleep(8)
        _, s = call("GET", f"/orders/{oid}"); d = s["data"]; st = d["status"]
        if st in TERMINAL: break
        if st == "partially_completed":
            failed = [i for i in d.get("items", []) if i.get("status") == "failed"]
            if any(i.get("status") == "policy_flagged" for i in d.get("items", [])): raise ApiError("policy_flagged")
            if failed and not retried: call("POST", f"/orders/{oid}/items/retry-failed", {}); retried = True
        if time.time() - t0 > 30 * 60: raise ApiError("timeout waiting for order")
    if st not in ("completed", "result_delivered"): raise ApiError(f"order {oid} ended with status {st}")
    return d


def run_dialogue(ep_dir):
    """dialogue.txt: строки «A: текст» (главный) / «B: текст» (спрашивает). Каждая реплика — свой заказ, кэш по хэшу."""
    if os.path.basename(ep_dir.rstrip("/")).startswith("markets_") and not os.path.exists(os.path.join(ep_dir, "voice.json")):
        print(f"::notice::{ep_dir}: нет voice.json — «Рынки» построчно голосом по умолчанию не озвучиваем (пропуск)")
        return None
    lines = [l.strip() for l in open(os.path.join(ep_dir, "dialogue.txt"), encoding="utf-8") if l.strip() and l[:2] in ("A:", "B:")]
    sets = {"A": cfg["tts_settings"], "B": cfg["dialogue"]["B"]["tts_settings"]}
    prov = {"A": cfg.get("provider", "lumean"), "B": cfg["dialogue"]["B"].get("provider", "lumean")}
    tpl = {}
    ov_p = os.path.join(ep_dir, "voice.json")              # свой голос у эпизода: не трогает хэши других роликов
    if os.path.exists(ov_p):
        ov = json.load(open(ov_p, encoding="utf-8")); sets["A"] = ov["tts_settings"]; prov["A"] = ov.get("provider", "lumean")
        if prov["A"] == "lumean":
            if not ov.get("template_id"):
                _, r = call("POST", "/templates", {"service_key": ov.get("service_key", "elevenlabs"), "name": ov.get("template_name", os.path.basename(ep_dir)),
                                                   "config": {"tts_settings": ov["tts_settings"]}})
                ov["template_id"] = r["data"]["id"]; json.dump(ov, open(ov_p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
                print("episode template created:", ov["template_id"])
            tpl["A"] = ov["template_id"]
    if os.path.exists(ov_p) and ov.get("groups") and prov["A"] == "lumean":   # озвучка главами: одна интонация на главу
        return run_groups(ep_dir, lines, ov, sets["A"], tpl["A"])
    if os.path.exists(ov_p) and ov.get("groups") and prov["A"] == "elevenlabs":  # то же, напрямую ElevenLabs
        return run_groups_eleven(ep_dir, lines, ov, sets["A"])
    for r_ in "AB":
        if r_ in tpl: continue
        if prov[r_] == "lumean":
            try: tpl[r_] = ensure_template() if r_ == "A" else ensure_template_b()
            except ApiError as e: print(f"Lumean template {r_} failed → ElevenLabs:", str(e)[:200]); prov[r_] = "elevenlabs"
    root = os.path.join(ep_dir, "audio", "lines"); os.makedirs(root, exist_ok=True)
    keep, pending = set(), []
    for i, l in enumerate(lines):
        spk, text = l[0], l[2:].strip()
        d = os.path.join(root, f"{i:02d}_{spk}"); keep.add(os.path.basename(d))
        h = hashlib.sha256((spk + text + json.dumps(sets[spk], sort_keys=True)).encode()).hexdigest()
        mp = os.path.join(d, "meta.json")
        if os.path.exists(mp) and json.load(open(mp)).get("hash") == h: continue
        if prov[spk] == "lumean":
            try:
                _, o = call("POST", "/orders", {"template_id": tpl[spk], "input_text": text, "name": f"{os.path.basename(ep_dir)}-{i:02d}{spk}"})
                pending.append((d, h, o["data"]["id"], text, spk)); print("order", i, spk, o["data"]["id"], flush=True); continue
            except ApiError as e:
                if "voice_unavailable" not in str(e): raise
                print(f"голоса {spk} нет в Lumean → дальше через ElevenLabs", flush=True); prov[spk] = "elevenlabs"
        # прямой ElevenLabs
        import eleven
        eleven.tts(text, sets[spk], d)
        json.dump({"hash": h, "provider": "elevenlabs", "spk": spk, "text": text, "files": os.listdir(d)}, open(os.path.join(d, "meta.json"), "w"), ensure_ascii=False)
        print("saved (elevenlabs)", d, flush=True)
    for d, h, oid, text, spk in pending:
        r = wait(oid); os.makedirs(d, exist_ok=True)
        res = r.get("result") or {}
        for p in (res.get("files") or []): download(p, os.path.join(d, "voice" + os.path.splitext(p)[1]))
        for p in (res.get("service_files") or []):
            if p.endswith(".json"): download(p, os.path.join(d, os.path.basename(p)))
        json.dump({"hash": h, "order_id": oid, "spk": spk, "text": text, "files": os.listdir(d)}, open(os.path.join(d, "meta.json"), "w"), ensure_ascii=False)
        print("saved", d, os.listdir(d), flush=True)
    import shutil
    for x in os.listdir(root):
        if x not in keep: shutil.rmtree(os.path.join(root, x))


def run_groups(ep_dir, lines, ov, settings, tid):
    """voice.json: "groups": [[первая, последняя реплика], ...] — каждая группа (глава) озвучивается одним заказом.
    Результат: audio/groups/NN/{voice.mp3, result.json, meta.json}; на реплики делит pipeline/group_mix.py."""
    root = os.path.join(ep_dir, "audio", "groups"); os.makedirs(root, exist_ok=True)
    keep, pending, done = set(), [], []
    max_inflight = int(ov.get("max_inflight", 2))   # у Lumean лимит одновременных заказов — больше 2 сразу не ставим
    for gi, (a, b) in enumerate(ov["groups"]):
        text = " ".join(l[2:].strip() for l in lines[a:b + 1])
        d = os.path.join(root, f"{gi:02d}"); keep.add(os.path.basename(d))
        h = hashlib.sha256((text + json.dumps(settings, sort_keys=True)).encode()).hexdigest()
        mp = os.path.join(d, "meta.json")
        if os.path.exists(mp) and json.load(open(mp)).get("hash") == h: continue
        while len(pending) >= max_inflight:              # дождаться готовности старого заказа, потом ставить новый
            item = pending.pop(0); item = item + (wait(item[2]),); done.append(item)
        _, o = call("POST", "/orders", {"template_id": tid, "input_text": text, "name": f"{os.path.basename(ep_dir)}-g{gi:02d}"})
        pending.append((d, h, o["data"]["id"], text, a, b)); print("order group", gi, o["data"]["id"], flush=True)
    done += [p + (wait(p[2]),) for p in pending]
    for d, h, oid, text, a, b, r in done:
        os.makedirs(d, exist_ok=True)
        res = r.get("result") or {}
        for p in (res.get("files") or []): download(p, os.path.join(d, "voice" + os.path.splitext(p)[1]))
        for p in (res.get("service_files") or []):
            if p.endswith(".json"): download(p, os.path.join(d, os.path.basename(p)))
        json.dump({"hash": h, "order_id": oid, "lines": [a, b], "text": text, "files": os.listdir(d)}, open(os.path.join(d, "meta.json"), "w"), ensure_ascii=False)
        print("saved", d, os.listdir(d), flush=True)
    import shutil
    for x in os.listdir(root):
        if x not in keep: shutil.rmtree(os.path.join(root, x))


def run_groups_eleven(ep_dir, lines, ov, settings):
    """Главы через прямой API ElevenLabs: audio/groups/NN/{voice.mp3, result.json, meta.json} (дальше — group_mix.py).
    Соседний текст (previous_text/next_text) — чтобы интонация на стыках глав не прыгала."""
    import eleven, shutil
    root = os.path.join(ep_dir, "audio", "groups"); os.makedirs(root, exist_ok=True); keep = set()
    texts = [" ".join(l[2:].strip() for l in lines[a:b + 1]) for a, b in ov["groups"]]
    for gi, text in enumerate(texts):
        d = os.path.join(root, f"{gi:02d}"); keep.add(os.path.basename(d))
        # тот же голос, расшаренный на другой аккаунт, получает другой voice_id: "hash_voice_id" — прежний id
        # для хеша, чтобы уже озвученные главы не переозвучивались (Рынки №6, 18.12)
        hs = dict(settings)
        if "hash_voice_id" in hs: hs["voice_id"] = hs.pop("hash_voice_id")
        h = hashlib.sha256((text + json.dumps(hs, sort_keys=True)).encode()).hexdigest()
        mp = os.path.join(d, "meta.json")
        if os.path.exists(mp) and json.load(open(mp)).get("hash") == h: continue
        st = {k: v for k, v in settings.items() if k != "hash_voice_id"}
        if gi: st["previous_text"] = texts[gi - 1][-400:]
        if gi + 1 < len(texts): st["next_text"] = texts[gi + 1][:400]
        words = eleven.tts(text, st, d)
        json.dump({"hash": h, "provider": "elevenlabs", "lines": ov["groups"][gi], "text": text, "files": os.listdir(d)},
                  open(mp, "w"), ensure_ascii=False)
        print(f"saved group {gi} (elevenlabs): {words[-1]['end'] if words else 0:.1f} s", flush=True)
    for x in os.listdir(root):
        if x not in keep: shutil.rmtree(os.path.join(root, x))


ONLY = set(os.environ.get("TTS_EPISODES", "").split())          # пуст — все эпизоды (ручной запуск)
for ep in sorted(glob.glob("episodes/*/")):
    ep = ep.rstrip("/")
    if ONLY and os.path.basename(ep) not in ONLY: continue
    if os.path.exists(os.path.join(ep, "audio", "LOCKED")): continue      # готовые ролики не переозвучиваем
    if os.path.exists(os.path.join(ep, "dialogue.txt")): run_dialogue(ep)
    elif os.path.exists(os.path.join(ep, "voiceover.txt")): run(ep)
