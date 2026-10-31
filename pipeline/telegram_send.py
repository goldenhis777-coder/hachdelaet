"""Send every delivery in outbox/*/manifest.json to the Telegram chats listed in config/telegram.json.
Runs inside GitHub Actions (.github/workflows/telegram.yml) on a push to an outbox/** branch.
Bot token comes ONLY from the repository secret TELEGRAM_BOT_TOKEN (never commit or print it)."""
import glob, html, json, mimetypes, os, re, sys, time, uuid, urllib.error, urllib.request

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
if not TOKEN:
    print("::error::Secret TELEGRAM_BOT_TOKEN is missing: Settings -> Secrets and variables -> Actions -> New repository secret")
    sys.exit(1)
CHATS = json.load(open("config/telegram.json"))["chat_ids"]
TG_LIMIT = 50 * 1024 * 1024

def api(method, fields, files=None):
    boundary = uuid.uuid4().hex; body = bytearray()
    for k, v in fields.items():
        if v is None: continue
        body += f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n'.encode() + str(v).encode() + b"\r\n"
    for k, path in (files or {}).items():
        fn = os.path.basename(path); ct = mimetypes.guess_type(fn)[0] or "application/octet-stream"
        body += f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"; filename="{fn}"\r\nContent-Type: {ct}\r\n\r\n'.encode()
        body += open(path, "rb").read() + b"\r\n"
    body += f"--{boundary}--\r\n".encode()
    err = ""
    for attempt in range(5):
        req = urllib.request.Request(f"https://api.telegram.org/bot{TOKEN}/{method}", data=bytes(body),
                                     headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        try:
            with urllib.request.urlopen(req, timeout=600) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            try: d = json.load(e)
            except Exception: d = {"ok": False, "description": f"HTTP {e.code}"}
            ra = (d.get("parameters") or {}).get("retry_after")
            if ra: time.sleep(int(ra) + 1); continue
            if e.code >= 500 and attempt < 2: err = f"HTTP {e.code}"; time.sleep(15 * (attempt + 1)); continue   # 502/504 у Telegram — временно
            return d
        except Exception as e:                                   # network hiccup -> retry
            err = str(e).replace(TOKEN, "***"); time.sleep(4 * (attempt + 1))
    return {"ok": False, "description": "network error: " + err}

def md_to_html(text):
    out = []
    for line in text.splitlines():
        s = html.escape(line, quote=False)
        if s.lstrip().startswith("#"): s = "<b>" + s.lstrip().lstrip("#").strip() + "</b>"
        s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
        out.append(s)
    return "\n".join(out).strip()

def chunks(text, n=3900):
    parts, cur = [], ""
    for para in text.split("\n\n"):
        while len(para) > n: parts.append(para[:n]); para = para[n:]
        if len(cur) + len(para) + 2 > n: parts.append(cur); cur = ""
        cur = (cur + "\n\n" + para) if cur else para
    if cur: parts.append(cur)
    return parts

def send_item(chat, d, it):
    t = it["type"]; p = os.path.join(d, it["file"]) if it.get("file") else None
    if p and os.path.getsize(p) > TG_LIMIT: return {"ok": False, "description": f"{it['file']} is larger than 50 MB (Telegram bot limit)"}
    if t == "text":
        if it.get("html"): html_ = it["html"]
        else:
            text = it["text"] if it.get("text") is not None else open(p, encoding="utf-8").read()
            html_ = md_to_html(text) if it.get("format") == "md" else html.escape(text, quote=False)
        for part in chunks(html_):
            r = api("sendMessage", {"chat_id": chat, "text": part, "parse_mode": "HTML", "disable_web_page_preview": "true"})
            if not r.get("ok"): return r
        return r
    if t == "video":
        r = api("sendVideo", {"chat_id": chat, "caption": it.get("caption"), "supports_streaming": "true", "width": it.get("width"),
                              "height": it.get("height"), "duration": it.get("duration")}, {"video": p})
        if r.get("ok") or "Forbidden" in str(r.get("description")) or "chat not found" in str(r.get("description")): return r
        print(f"::warning::sendVideo: {r.get('description')} — отправляю файлом")
        return api("sendDocument", {"chat_id": chat, "caption": it.get("caption")}, {"document": p})
    if t == "photo": return api("sendPhoto", {"chat_id": chat, "caption": it.get("caption")}, {"photo": p})
    return api("sendDocument", {"chat_id": chat, "caption": it.get("caption"), "disable_content_type_detection": "true"}, {"document": p})

failures = []; sent = 0
for mf in sorted(glob.glob("outbox/*/manifest.json")):
    d = os.path.dirname(mf); m = json.load(open(mf, encoding="utf-8"))
    print(f"== {m.get('title', d)}")
    reached, unreachable = [], []
    for chat in m.get("chats") or CHATS:
        ok = True
        for it in m["items"]:
            r = send_item(chat, d, it)
            label = f"{d} -> {chat}: {it['type']} {it.get('file', '')}"
            if r.get("ok"): print("  ok  ", label); sent += 1; continue
            desc = str(r.get("description")); ok = False
            if "chat not found" in desc or "Forbidden" in desc:          # account never pressed Start / blocked the bot
                print(f"::warning::chat {chat}: {desc} — this account must open the bot and press Start"); unreachable.append(chat)
            else:
                print("  FAIL", label, "|", desc); failures.append(f"{label}: {desc}")
            break
        if ok: reached.append(chat)
    if unreachable and reached:
        note = "⚠️ Не доставлено на: " + ", ".join(map(str, unreachable)) + ". Этому аккаунту нужно открыть бота и нажать Start."
        for chat in reached: api("sendMessage", {"chat_id": chat, "text": note})
with open(os.environ.get("GITHUB_STEP_SUMMARY", os.devnull), "a") as s:
    s.write(f"Sent {sent} message(s). Failures: {len(failures)}\n\n" + "\n".join(f"- {f}" for f in failures))
if failures: print("::error::" + "; ".join(failures)); sys.exit(1)
print(f"done, {sent} message(s) sent")
