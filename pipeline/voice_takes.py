"""Озвучка «по схеме Радионова»: каждое предложение отдельно, по несколько дублей, модель Multilingual v2
(скорость чуть выше, стабильность ниже, похожесть 70%, стилизация выше). Лучший дубль выбирается при сборке
(pipeline/mk/takes_pick.py). Здесь — только генерация.

jobs/takes/<name>.json:
  {"template_id": "...", "out_dir": "samples/voices/takes_<name>", "takes": 3,
   "tts": {"model_id": "eleven_multilingual_v2", "voice_settings": {...}},
   "voices": [{"key": "andrey", "voice_id": "...", "public_owner_id": "..."}],
   "sentences": ["...", "..."]}
→ out_dir/<key>/<NN>_<t>.mp3 + .json (тайминги слов). Готовые файлы пропускаются."""
import glob, json, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from lumean import call, download, ApiError

DONE = ("completed", "result_delivered", "failed", "cancelled", "compensated", "partially_completed")
MAXQ = 8


def main():
    for jp in sorted(glob.glob("jobs/takes/*.json")):
        j = json.load(open(jp)); od = j["out_dir"]; todo = []
        for v in j["voices"]:
            os.makedirs(os.path.join(od, v["key"]), exist_ok=True)
            for i, s in enumerate(j["sentences"]):
                for t in range(j.get("takes", 3)):
                    base = os.path.join(od, v["key"], f"{i:02d}_{t}")
                    if not os.path.exists(base + ".mp3"): todo.append((v, s, base))
        print(f"{jp}: к генерации {len(todo)}", flush=True)
        live, bad = [], 0
        while todo or live:
            while todo and len(live) < MAXQ:
                v, s, base = todo.pop(0)
                ts = dict(j["tts"]); ts["voice_id"] = v["voice_id"]
                if v.get("public_owner_id"): ts["public_owner_id"] = v["public_owner_id"]
                try:
                    _, o = call("POST", "/orders", {"template_id": j["template_id"], "input_text": s, "config_override": {"tts_settings": ts},
                                                    "name": os.path.basename(os.path.dirname(base)) + "-" + os.path.basename(base)})
                    live.append((o["data"]["id"], base))
                except ApiError as e:
                    bad += 1; print("::warning::", base, str(e)[:300], flush=True)
                    if "429" in str(e): todo.insert(0, (v, s, base)); time.sleep(10)
            time.sleep(5); still = []
            for oid, base in live:
                try: _, r = call("GET", f"/orders/{oid}")
                except ApiError as e: print("poll", e); still.append((oid, base)); continue
                d = r["data"]
                if d["status"] not in DONE: still.append((oid, base)); continue
                res = d.get("result") or {}
                for p in res.get("files") or []: download(p, base + os.path.splitext(p)[1])
                for p in res.get("service_files") or []:
                    if p.endswith(".json"): download(p, base + ".json")
                if d["status"] != "completed" and d["status"] != "result_delivered": bad += 1; print("::warning::", base, d["status"])
            live = still
        print(f"::notice::дубли {jp}: готово, ошибок {bad}", flush=True)


if __name__ == "__main__":
    main()
