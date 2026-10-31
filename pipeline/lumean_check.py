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
