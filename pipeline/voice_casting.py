"""Кастинг голоса без трат: кандидаты из каталогов (ElevenLabs Voice Library через Lumean, HeyGen) + их превью-записи.

    python3 pipeline/voice_casting.py            обрабатывает jobs/casting/*.json
job: {"out_dir": "samples/voices/<name>", "gender": "male", "per_query": 30, "previews": 60}
→ out_dir/candidates.json (метаданные), out_dir/previews/<src>_<voice_id>.mp3 (первые N по популярности)."""
import glob, json, os, sys, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from lumean import call, ApiError


def eleven(gender, n):
    out = {}
    for age in ("middle_aged", "young", "old"):
        for sort in ("usage_character_count_1y", "trending", "cloned_by_count"):
            try:
                _, v = call("GET", "/voices/elevenlabs/library", query={"required_languages": "ru", "gender": gender, "age": age, "sort": sort, "page_size": n})
            except ApiError as e:
                print(f"eleven {age}/{sort}: {str(e)[:200]}"); continue
            for x in (v.get("data") or {}).get("voices") or []:
                ru = [l for l in (x.get("verified_languages") or []) if l.get("language") == "ru"]
                out[x["voice_id"]] = dict(src="eleven", voice_id=x["voice_id"], public_owner_id=x.get("public_owner_id"), name=x.get("name"),
                                          age=x.get("age"), accent=(ru[0].get("accent") if ru else x.get("accent")), descriptive=x.get("descriptive"),
                                          use_case=x.get("use_case"), category=x.get("category"), description=(x.get("description") or "")[:300],
                                          usage_1y=x.get("usage_character_count_1y") or 0, cloned=x.get("cloned_by_count") or 0,
                                          preview_url=(ru[0].get("preview_url") if ru and ru[0].get("preview_url") else x.get("preview_url")))
    return list(out.values())


def heygen(gender):
    try:
        _, f = call("GET", "/voices/heygen/filters")
        langs = [l.get("value") if isinstance(l, dict) else l for l in (f.get("data") or {}).get("languages") or []]
        lang = next((l for l in langs if str(l).lower() in ("russian", "ru", "ru-ru")), None)
        print("heygen language:", lang)
        if not lang: return []
        _, v = call("GET", "/voices/heygen", query={"language": lang, "gender": gender, "page_size": 200})
    except ApiError as e:
        print("heygen:", str(e)[:200]); return []
    return [dict(src="heygen", voice_id=x["voice_id"], name=x.get("display_name") or x.get("voice_name"), accent=x.get("accent"),
                 labels=x.get("labels"), engines=x.get("voice_engines"), emotion=x.get("emotion_support"), preview_url=x.get("preview_url"),
                 usage_1y=0, cloned=0) for x in (v.get("data") or {}).get("voices") or []]


def fetch(url, path):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r: data = r.read()
    open(path, "wb").write(data); return len(data)


for jp in sorted(glob.glob("jobs/casting/*.json")):
    j = json.load(open(jp))
    if j.get("type") in ("search", "try", "find", "cartesia_try"): continue   # это задания для pipeline/voice_search.py
    od = j["out_dir"]
    if os.path.exists(os.path.join(od, "candidates.json")): continue
    os.makedirs(os.path.join(od, "previews"), exist_ok=True)
    c = eleven(j.get("gender", "male"), j.get("per_query", 30))
    c.sort(key=lambda x: (-x["usage_1y"], -x["cloned"]))
    h = heygen(j.get("gender", "male"))
    allc = c + h; ok = 0
    for x in c[:j.get("previews", 60)] + h:
        if not x.get("preview_url"): continue
        p = os.path.join(od, "previews", f"{x['src']}_{x['voice_id']}.mp3")
        try: fetch(x["preview_url"], p); x["preview"] = p; ok += 1
        except Exception as e: print("preview", x["name"], str(e)[:120])
    json.dump(allc, open(os.path.join(od, "candidates.json"), "w"), ensure_ascii=False, indent=1)
    print(f"::notice::кастинг {jp}: ElevenLabs {len(c)}, HeyGen {len(h)}, превью скачано {ok}")
