"""Проверка ключа Lumean без трат: какие права у ключа, активен ли он, баланс. Ключ не выводится."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from lumean import call, ApiError
need = {"orders.write", "orders.read", "orders.download", "templates.write", "voices.read"}
_, k = call("GET", "/key"); d = k.get("data") or {}
perms = set(d.get("permissions") or [])
ok = "*" in perms or need <= perms
print(f"::notice::LUMEAN KEY: name={d.get('name')!r} active={d.get('is_active')} expires={d.get('expires_at')} permissions={sorted(perms)}")
print(f"::notice::LUMEAN KEY: не хватает прав: {sorted(need - perms) if not ok else 'ничего — всё есть'}")
try:
    _, u = call("GET", "/subscriptions"); print("::notice::LUMEAN BILLING: " + json.dumps(u.get("data"), ensure_ascii=False)[:500])
except ApiError as e:
    print("::notice::LUMEAN BILLING: " + str(e)[:300])

if os.environ.get("LIST_VOICES"):
    for g in ("male", "female"):
        try:
            _, v = call("GET", "/voices/elevenlabs/library", query={"required_languages": "ru", "gender": g, "age": "young", "page_size": 12, "sort": "trending"})
            vs = (v.get("data") or {}).get("voices") or []
            line = " | ".join(f"{x.get('name')}#{x.get('voice_id')}#{x.get('public_owner_id')}#{x.get('use_case') or ''}#{(x.get('description') or '')[:40]}" for x in vs)
            print(f"::notice::VOICES {g}: " + line[:3500])
        except ApiError as e:
            print(f"::notice::VOICES {g}: " + str(e)[:300])

    for svc, q in (("fishaudio", {"language": "ru", "gender": "male", "per_page": 15}),
                   ("cartesia", {"language": "ru", "gender": "masculine", "per_page": 15})):
        try:
            _, v = call("GET", f"/voices/{svc}", query=q)
            d = v.get("data") if isinstance(v.get("data"), dict) else v
            items = (d or {}).get("items") or []
            line = " | ".join(f"{x.get('name') or x.get('title') or x.get('display_name')}#{x.get('voice_id')}#{(x.get('description') or '')[:50]}"
                              for x in items)
            print(f"::notice::VOICES {svc} ru male ({(d or {}).get('total')}): " + line[:3800])
        except ApiError as e:
            print(f"::notice::VOICES {svc}: " + str(e)[:300])
