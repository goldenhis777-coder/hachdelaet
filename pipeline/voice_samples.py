"""Пробы голосов: берёт популярные русские голоса из библиотеки ElevenLabs (через Lumean) и озвучивает одну и ту же
фразу каждым. Результат: samples/voices/<роль>_<NN>_<имя>.mp3 + samples/voices/index.json (имя, voice_id, owner).
Запуск — только через GitHub Actions (секрет LUMEAN_API_KEY): workflow voice_samples."""
import json, os, re, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from lumean import call, download, ApiError

OUT = "samples/voices"; os.makedirs(OUT, exist_ok=True)
TEXT = {
    "A": "Вот тут все и ошибаются. Эта схема больше не работает. Но есть другая — и о ней почти никто не говорит.",
    "B": "Подожди. То есть если у меня онлайн-бизнес, а клиенты в Европе… я плачу ноль?!",
}
N = {"A": int(os.environ.get("N_A", 7)), "B": int(os.environ.get("N_B", 6))}
SET = lambda vid, owner: {"mode": "mode_v1", "model_id": "eleven_v4", "language_code": "ru", "advanced_voice_settings": True,
                          "apply_text_normalization": "auto", "voice_id": vid, "public_owner_id": owner,
                          "voice_settings": {"stability": float(os.environ.get("STAB", .62)), "similarity_boost": .8,
                                             "style": float(os.environ.get("STYLE", .12)), "use_speaker_boost": True, "speed": float(os.environ.get("SPEED", 1.04))}}


def library(gender, age, n):
    out, seen = [], set()
    for sort in ("trending", "usage_character_count_7d"):
        for uc in ("social_media", "narrative_story", "conversational", None):
            try:
                _, v = call("GET", "/voices/elevenlabs/library", query={"required_languages": "ru", "gender": gender, "age": age,
                                                                         "use_cases": uc, "page_size": 30, "sort": sort})
            except ApiError as e:
                print("library:", str(e)[:200]); continue
            for x in (v.get("data") or {}).get("voices") or []:
                if x.get("voice_id") in seen: continue
                seen.add(x["voice_id"]); out.append(x)
            if len(out) >= n * 3: break
    return out


def tts(role, i, x):
    name = re.sub(r"[^\w]+", "_", x.get("name") or "voice")[:30]
    _, t = call("POST", "/templates", {"service_key": "elevenlabs", "name": f"sample {role} {name}", "config": {"tts_settings": SET(x["voice_id"], x.get("public_owner_id"))}})
    _, o = call("POST", "/orders", {"template_id": t["data"]["id"], "input_text": TEXT[role], "name": f"sample-{role}-{i}"})
    oid = o["data"]["id"]; t0 = time.time()
    while True:
        time.sleep(6); _, s = call("GET", f"/orders/{oid}"); d = s["data"]
        if d["status"] in ("completed", "result_delivered", "failed", "cancelled", "compensated"): break
        if time.time() - t0 > 600: raise ApiError("timeout")
    if d["status"] not in ("completed", "result_delivered"): raise ApiError(d["status"])
    f = (d.get("result") or {}).get("files") or []
    dest = os.path.join(OUT, f"{role}_{i:02d}_{name}.mp3"); download(f[0], dest); return dest


index = []
VIDS = [v.strip() for v in os.environ.get("VOICE_ID", "").split(",") if v.strip()]   # пробы голосов по voice_id (через запятую)
OWNERS = [o.strip() for o in os.environ.get("OWNER", "").split(",")]                  # public_owner_id в том же порядке (можно пусто)
base0 = SET
for j, VID in enumerate(VIDS):
    SET = base0
    owner = (OWNERS[j] if j < len(OWNERS) else "") or None
    if not owner:                                 # у голосов из библиотеки нужен public_owner_id — ищем его там
        for gender in ("male", "female", None):
            for sort in ("trending", "usage_character_count_7d", "created_date"):
                try: _, v = call("GET", "/voices/elevenlabs/library", query={"required_languages": "ru", "gender": gender, "page_size": 50, "sort": sort})
                except ApiError as e: print("library:", str(e)[:150]); continue
                x = next((x for x in (v.get("data") or {}).get("voices") or [] if x.get("voice_id") == VID), None)
                if x: owner = x.get("public_owner_id"); print("::notice::found", x.get("name"), owner); break
            if owner: break
    TEXT["T"] = os.environ.get("SAMPLE_TEXT") or ("Чтобы быть богаче девяноста шести процентов вкладчиков в России, не нужен миллион долларов. "
                                                  "Хватит суммы, которую обычный инженер накопил за девять лет. Без бизнеса и без наследства.")
    vs = json.loads(os.environ.get("VS") or "{}")             # свои voice_settings, напр. {"stability":1,"use_speaker_boost":false}
    base = SET
    for k, model in enumerate((os.environ.get("MODELS") or "eleven_v4").split(",")):
        model = model.strip()
        SET = lambda vid, owner, m=model: dict(base(vid, owner), model_id=m, voice_settings=dict(base(vid, owner)["voice_settings"], **vs))
        try:
            p = tts("T", k + 1, {"voice_id": VID, "public_owner_id": owner, "name": f"{model}_{VID}"}); print("::notice::sample", p)
        except ApiError as e: print(f"::warning::{model}: {str(e)[:300]}")
    SET = base
if VIDS: sys.exit(0)
PICK = os.environ.get("PICK")          # повтор проб для выбранных голосов: "A:Ivan,Nikolay;B:Dmitry,Evgeniy"
if PICK:
    old = json.load(open(os.path.join(OUT, "index.json")))
    for part in PICK.split(";"):
        role, names = part.split(":"); done = 0
        for nm in names.split(","):
            x = next((v for v in old if v["role"] == role and v["name"].lower().startswith(nm.lower())), None)
            if not x: print("not found", nm); continue
            x = dict(x, name="v2 " + x["name"]); done += 1
            p = tts(role, 50 + done, x); index.append(dict(x, file=os.path.basename(p)))
            print(f"::notice::{role} v2: {x['name']}")
    json.dump(index, open(os.path.join(OUT, "index_v2.json"), "w"), ensure_ascii=False, indent=1)
    sys.exit(0)
for role, gender, ages in (("A", "male", ("middle_aged", "young")), ("B", "male", ("young",))):
    cands = []
    for age in ages: cands += library(gender, age, N[role])
    done = 0
    for x in cands:
        if done >= N[role]: break
        try:
            p = tts(role, done + 1, x); done += 1
            index.append(dict(role=role, file=os.path.basename(p), name=x.get("name"), voice_id=x["voice_id"], owner=x.get("public_owner_id"),
                              accent=x.get("accent"), age=x.get("age"), use_case=x.get("use_case"), descr=(x.get("description") or "")[:120]))
            print(f"::notice::{role} {done}: {x.get('name')} ({x.get('age')}, {x.get('use_case')})")
        except ApiError as e:
            print(f"skip {x.get('name')}: {str(e)[:150]}")
json.dump(index, open(os.path.join(OUT, "index.json"), "w"), ensure_ascii=False, indent=1)
print("samples:", len(index))
