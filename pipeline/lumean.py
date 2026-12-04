"""Minimal Lumean Public API client (endpoints strictly from docs/lumean/llm.md).
The API key is read from the LUMEAN_API_KEY env var and is never printed."""
import json, os, time, urllib.request, urllib.error

BASE = "https://api.lumean.app/api/public"

class ApiError(Exception):
    pass

def _key():
    k = os.environ.get("LUMEAN_API_KEY", "").strip()
    if not k:
        raise SystemExit("LUMEAN_API_KEY secret is missing")
    return k

def call(method, path, body=None, query=None, retries=6):
    url = BASE + path
    if query:
        url += "?" + urllib.parse.urlencode({k: v for k, v in query.items() if v is not None})
    data = json.dumps(body).encode() if body is not None else None
    busy_until = time.time() + 25 * 60   # «concurrency_limit_exceeded» — ждём, пока освободятся прошлые заказы, до 25 мин
    attempt = -1
    while True:
        attempt += 1
        if attempt >= retries:
            break
        req = urllib.request.Request(url, data=data, method=method, headers={
            "X-API-KEY": _key(), "Accept": "application/json",
            "Content-Type": "application/json", "X-Locale": "ru", "X-Timezone": "Europe/London"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, json.loads(r.read().decode() or "null")
        except urllib.error.HTTPError as e:
            txt = e.read().decode(errors="replace")
            try:
                payload = json.loads(txt)
            except Exception:
                payload = {"raw": txt[:500]}
            if e.code == 429:
                reason = (payload.get("data") or {}).get("reason") if isinstance(payload.get("data"), dict) else payload.get("reason")
                if reason in ("ip_banned", "token_quota_exceeded"):
                    raise ApiError(f"429 {reason}: {payload}")
                wait = int(e.headers.get("Retry-After") or 10)
                if reason == "concurrency_limit_exceeded" and time.time() < busy_until:
                    attempt -= 1   # не тратим попытки, пока заказы впереди доделываются
                print(f"429 ({reason}), waiting {wait}s"); time.sleep(min(wait, 120)); continue
            if e.code in (502, 503, 504) and attempt < retries - 1:
                time.sleep(10 * (attempt + 1)); continue
            raise ApiError(f"{method} {path} -> {e.code}: {json.dumps(payload, ensure_ascii=False)[:1500]}")
        except urllib.error.URLError as e:
            if attempt < retries - 1:
                time.sleep(10); continue
            raise
    raise ApiError(f"{method} {path}: retries exhausted")

import urllib.parse  # noqa: E402

def download(path, dest):
    _, r = call("POST", "/storage/url", {"path": path})
    url = r["data"]["url"]
    with urllib.request.urlopen(url, timeout=300) as resp, open(dest, "wb") as f:
        f.write(resp.read())
