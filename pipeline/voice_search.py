"""Похожие голоса по записи (Lumean voice_search, одна ставка за заказ) + проба кандидатов на нашем тексте.

jobs/casting/<name>.json с "type": "search":
  {"type": "search", "audio": "path.mp3", "top": 30, "out": "samples/voices/<name>.json",
   "try": {"template_id": "...", "text_file": "episodes/.../dialogue.txt", "n": 8, "out_dir": "samples/voices/<name>_tts"}}
Шаг 1 — заказ voice_search → out (список похожих голосов). Шаг 2 (если есть "try") — первые n голосов озвучивают
один и тот же текст через тот же шаблон (config_override.voice_id) → out_dir/<voice_id>.mp3 + .json (тайминги слов)."""
import json, os, sys, time, uuid, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from lumean import call, download, ApiError, BASE, _key


def multipart_order(fields, path):
    b = uuid.uuid4().hex; out = bytearray()
    for k, v in fields.items(): out += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    out += (f'--{b}\r\nContent-Disposition: form-data; name="input_files[]"; filename="{os.path.basename(path)}"\r\n'
            f'Content-Type: audio/mpeg\r\n\r\n').encode() + open(path, "rb").read() + b"\r\n" + f"--{b}--\r\n".encode()
    req = urllib.request.Request(BASE + "/orders", data=bytes(out), method="POST", headers={
        "X-API-KEY": _key(), "Accept": "application/json", "Content-Type": f"multipart/form-data; boundary={b}", "X-Locale": "ru"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise ApiError(f"{e.code}: {e.read().decode(errors='replace')[:600]}")


def wait(oid, limit=1800):
    t0 = time.time()
    while time.time() - t0 < limit:
        _, s = call("GET", f"/orders/{oid}"); d = s["data"]
        if d["status"] in ("completed", "result_delivered", "failed", "cancelled", "compensated", "partially_completed"): return d
        time.sleep(8)
    raise ApiError("timeout")


def search(j):
    if os.path.exists(j["out"]):
        r = json.load(open(j["out"]))
        files = (r.get("result") or {}).get("files") or []
        if not voices_of(r) and files:                       # результат лежит файлом — скачиваем
            tmp = j["out"] + ".raw.json"; download(files[0], tmp)
            r = {"status": r.get("status"), "result": json.load(open(tmp))}; os.remove(tmp)
            json.dump(r, open(j["out"], "w"), ensure_ascii=False, indent=1)
            print("::notice::похожие голоса:", ", ".join(f"{v.get('name')}" for v in voices_of(r)[:30])[:1500], flush=True)
        return r
    r = multipart_order({"task_type": "voice_search", "task_data[top]": str(j.get("top", 30))}, j["audio"])
    oid = r["data"]["id"]; print("voice_search order", oid, flush=True)
    d = wait(oid); res = d.get("result") or {}
    os.makedirs(os.path.dirname(j["out"]), exist_ok=True)
    json.dump({"status": d["status"], "result": res}, open(j["out"], "w"), ensure_ascii=False, indent=1)
    print("::notice::voice_search:", d["status"], json.dumps(res, ensure_ascii=False)[:1500], flush=True)
    return json.load(open(j["out"]))


def voices_of(res):
    """Достаём список голосов из результата, как бы он ни был вложен."""
    r = res.get("result", res)
    for k in ("voices", "items", "matches", "results", "data"):
        if isinstance(r.get(k), list): return r[k]
    for v in r.values():
        if isinstance(v, list) and v and isinstance(v[0], dict) and "voice_id" in v[0]: return v
        if isinstance(v, dict):
            for k in ("voices", "items", "matches"):
                if isinstance(v.get(k), list): return v[k]
    return []


def try_voices(j, res):
    t = j["try"]; od = t["out_dir"]; os.makedirs(od, exist_ok=True)
    lines = [l[2:].strip() for l in open(t["text_file"], encoding="utf-8") if l[:2] in ("A:", "B:")]
    text = " ".join(lines)
    vs = [v for v in voices_of(res) if v.get("voice_id")][:t.get("n", 8)]
    vs = [v for v in vs if not os.path.exists(os.path.join(od, v["voice_id"] + ".mp3")) and v["voice_id"] not in t.get("skip", [])]
    pend = []
    for v in vs:
        vid = v["voice_id"]
        if os.path.exists(os.path.join(od, vid + ".mp3")): continue
        ov = {"tts_settings": dict(t.get("tts", {}), voice_id=vid)}
        if v.get("public_owner_id"): ov["tts_settings"]["public_owner_id"] = v["public_owner_id"]
        try:
            _, o = call("POST", "/orders", {"template_id": t["template_id"], "input_text": text, "config_override": ov, "name": f"try-{vid}"})
            pend.append((vid, o["data"]["id"])); print("tts", vid, v.get("name"), flush=True)
        except ApiError as e: print("::warning::", vid, str(e)[:300])
    for vid, oid in pend:
        try: d = wait(oid)
        except ApiError as e: print("::warning::", vid, e); continue
        res_ = d.get("result") or {}
        for p in res_.get("files") or []: download(p, os.path.join(od, vid + os.path.splitext(p)[1]))
        for p in res_.get("service_files") or []:
            if p.endswith(".json"): download(p, os.path.join(od, vid + ".json"))
        print("::notice::готово", vid, d["status"], flush=True)


def lookup(vid):
    """Голос библиотеки ElevenLabs по voice_id → {voice_id, name, public_owner_id, ...}."""
    for q in ({"search": vid}, {"search": vid, "required_languages": "ru"}):
        try: _, v = call("GET", "/voices/elevenlabs/library", query=dict(q, page_size=30))
        except ApiError as e: print("lookup", vid, str(e)[:200]); continue
        for x in (v.get("data") or {}).get("voices") or []:
            if x.get("voice_id") == vid: return x
    return {"voice_id": vid, "name": vid}


if __name__ == "__main__":
    import glob
    for jp in sorted(glob.glob("jobs/casting/*.json")):
        j = json.load(open(jp))
        if j.get("type") == "find":                     # поиск голосов библиотеки по названию/автору
            if os.path.exists(j["out"]): continue
            found = {}
            for q in j["queries"]:
                for extra in ({}, {"required_languages": "ru"}):
                    try: _, v = call("GET", "/voices/elevenlabs/library", query=dict(extra, search=q, page_size=30))
                    except ApiError as e: print("find", q, str(e)[:200]); continue
                    for x in (v.get("data") or {}).get("voices") or []:
                        found[x["voice_id"]] = {k: x.get(k) for k in ("voice_id", "name", "public_owner_id", "language", "accent", "age", "descriptive",
                                                                      "use_case", "description", "usage_character_count_1y", "cloned_by_count", "preview_url")}
                        found[x["voice_id"]]["query"] = q
            json.dump(list(found.values()), open(j["out"], "w"), ensure_ascii=False, indent=1)
            print("::notice::найдено:", "; ".join(f"{x['name']} [{x['query']}]" for x in found.values())[:2000]); continue
        if j.get("type") == "cartesia_try":             # каталог Cartesia (язык, пол) → отбор по словам в описании → проба
            if not os.path.exists(j["out"]):
                items, page = [], 1
                while True:
                    _, v = call("GET", "/voices/cartesia", query={"language": j.get("language", "ru"), "gender": j.get("gender", "masculine"),
                                                                  "page": page, "per_page": 200})
                    d = v.get("data") if isinstance(v.get("data"), dict) else v
                    items += (d or {}).get("items") or []
                    if page >= int((d or {}).get("last_page") or 1): break
                    page += 1
                json.dump(items, open(j["out"], "w"), ensure_ascii=False, indent=1)
            items = json.load(open(j["out"]))
            kw = [k.lower() for k in j.get("keywords", [])]
            txt = lambda x: f"{x.get('name') or ''} {x.get('description') or ''}".lower()
            score = lambda x: sum(k in txt(x) for k in kw)
            pick = [x for x in items if x.get("voice_id") in j.get("include", [])]
            pick += sorted([x for x in items if score(x) > 0 and x not in pick and not any(b_ in txt(x) for b_ in j.get("exclude", []))],
                           key=lambda x: -score(x))[: j["try"].get("n", 6) - len(pick)]
            print("::notice::Cartesia ru: всего", len(items), "| проба:", "; ".join(f"{x.get('name')} — {(x.get('description') or '')[:60]}" for x in pick)[:3000])
            json.dump(pick, open(j["try"]["out_dir"].rstrip("/") + "_meta.json", "w"), ensure_ascii=False, indent=1) if os.makedirs(j["try"]["out_dir"], exist_ok=True) is None else None
            try_voices(j, {"result": {"voices": [{"voice_id": x["voice_id"], "name": x.get("name")} for x in pick]}}); continue
        if j.get("type") == "try":                      # проба голосов, присланных владельцем
            vs = [lookup(v) for v in j["voices"]]
            json.dump(vs, open(j["try"]["out_dir"].rstrip("/") + "_meta.json", "w"), ensure_ascii=False, indent=1) if os.makedirs(j["try"]["out_dir"], exist_ok=True) is None else None
            print("::notice::голоса:", ", ".join(f"{v.get('name')} (owner {'есть' if v.get('public_owner_id') else 'нет'})" for v in vs))
            try_voices(j, {"result": {"voices": vs}}); continue
        if j.get("type") != "search": continue
        res = search(j); res = search(j)
        if j.get("try"): try_voices(j, res)
