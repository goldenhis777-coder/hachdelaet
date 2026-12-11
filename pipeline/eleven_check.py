"""Проверка ключа ElevenLabs (секрет ELEVENLABS_API_KEY) и список СВОИХ голосов аккаунта (клоны и т. п.).
Ключ не печатается и никуда не пишется. Результат — строки ::notice:: в логе Actions (gh run view --log); в репо не коммитится.
Запуск: workflow eleven_check.yml (push в jobs/eleven_check/request.json или вручную)."""
import json
import os
import sys
import urllib.error
import urllib.request

API = "https://api.elevenlabs.io"
OUT = "jobs/eleven_check/result.json"


def get(path):
    req = urllib.request.Request(API + path, headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:300]
        return e.code, {"error": body}


def main():
    if not os.environ.get("ELEVENLABS_API_KEY"):
        res = {"ok": False, "error": "секрета ELEVENLABS_API_KEY нет"}
        print("::error::секрета ELEVENLABS_API_KEY нет")
    else:
        res = {"ok": False}
        c, sub = get("/v1/user/subscription")
        if c == 200:
            res["subscription"] = {k: sub.get(k) for k in ("tier", "status", "character_count", "character_limit",
                                                           "can_use_instant_voice_cloning", "can_use_professional_voice_cloning",
                                                           "next_character_count_reset_unix")}
            print(f"::notice::ElevenLabs: тариф {sub.get('tier')}, символов {sub.get('character_count')}/{sub.get('character_limit')}")
        else:
            res["subscription_error"] = f"{c}: {sub.get('error', '')[:200]}"
            print(f"::warning::подписку не прочитать ({c}) — у ключа может не быть права User/read")
        c, v = get("/v1/voices")
        if c == 200:
            res["ok"] = True
            mine = [x for x in v.get("voices", []) if x.get("category") not in ("premade",)]
            res["own_voices"] = [{"name": x.get("name"), "voice_id": x.get("voice_id"), "category": x.get("category"),
                                  "created": x.get("created_at_unix")} for x in mine]
            res["premade_count"] = len(v.get("voices", [])) - len(mine)
            for x in res["own_voices"]:
                print(f"::notice::голос: {x['name']} · {x['category']} · {x['voice_id']}")
            if not mine:
                print("::warning::своих голосов (клонов) в этом аккаунте не видно")
        else:
            res["voices_error"] = f"{c}: {v.get('error', '')[:200]}"
            print(f"::error::список голосов не прочитать ({c}) — ключ неверный или без права Voices")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    sys.exit(0)


if __name__ == "__main__":
    main()
