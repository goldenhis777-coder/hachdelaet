"""Upload every publish/*/manifest.json to the platforms via the Upload-Post API (docs.upload-post.com).
Runs inside GitHub Actions (.github/workflows/publish.yml) on a push to a publish/** branch.

    python3 pipeline/upload_post_send.py            # publish everything in publish/*/
    python3 pipeline/upload_post_send.py --check    # only verify the key and show profiles / connected platforms

The API key comes ONLY from the repository secret UPLOAD_POST_API_KEY (never commit or print it).
A short report (per-platform result + links) is sent to the Telegram chats in config/telegram.json
when the secret TELEGRAM_BOT_TOKEN is available."""
import glob, html, json, mimetypes, os, sys, time, uuid, urllib.error, urllib.parse, urllib.request

API = "https://api.upload-post.com/api"
KEY = os.environ.get("UPLOAD_POST_API_KEY", "").strip()
TG = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
CFG = json.load(open("config/upload_post.json", encoding="utf-8"))
NAMES = {"instagram": "Instagram", "facebook": "Facebook", "threads": "Threads", "youtube": "YouTube", "tiktok": "TikTok",
         "x": "X", "linkedin": "LinkedIn", "pinterest": "Pinterest", "bluesky": "Bluesky"}
SUMMARY = os.environ.get("GITHUB_STEP_SUMMARY")


def hide(s): return str(s).replace(KEY, "***") if KEY else str(s)


def summary(line):
    print("::notice title=Upload-Post::" + line.replace("\n", " | ").replace("%", "%25"))
    if SUMMARY:
        with open(SUMMARY, "a", encoding="utf-8") as f: f.write(line + "\n")


def tg(text):
    if not TG: return
    for chat in json.load(open("config/telegram.json"))["chat_ids"]:
        data = urllib.parse.urlencode({"chat_id": chat, "text": text, "parse_mode": "HTML", "disable_web_page_preview": "true"}).encode()
        try: urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{TG}/sendMessage", data=data), timeout=60).read()
        except Exception as e: print("telegram report failed:", str(e).replace(TG, "***"))


def call(method, path, fields=None, files=None, query=None, headers=None, timeout=120):
    url = API + path + ("?" + urllib.parse.urlencode(query) if query else "")
    hdr = {"Authorization": f"Apikey {KEY}", "Accept": "application/json", **(headers or {})}
    data = None
    if fields is not None or files:
        b = uuid.uuid4().hex; body = bytearray()
        for k, v in (fields or []):
            if v is None: continue
            if isinstance(v, bool): v = "true" if v else "false"
            body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n'.encode() + str(v).encode() + b"\r\n"
        for k, p in (files or {}).items():
            fn = os.path.basename(p); ct = mimetypes.guess_type(fn)[0] or "application/octet-stream"
            body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{fn}"\r\nContent-Type: {ct}\r\n\r\n'.encode()
            body += open(p, "rb").read() + b"\r\n"
        body += f"--{b}--\r\n".encode(); data = bytes(body); hdr["Content-Type"] = f"multipart/form-data; boundary={b}"
    last = None
    for attempt in range(5):
        req = urllib.request.Request(url, data=data, headers=hdr, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, json.loads(r.read().decode() or "{}")
        except urllib.error.HTTPError as e:
            txt = e.read().decode(errors="replace")
            try: j = json.loads(txt)
            except Exception: j = {"raw": txt[:800]}
            if e.code in (429, 502, 503, 504) and attempt < 4 and not (path == "/upload" and e.code == 503):
                time.sleep(int(e.headers.get("Retry-After") or 10 * (attempt + 1))); last = (e.code, j); continue
            return e.code, j
        except Exception as e:
            last = (0, {"error": hide(e)}); time.sleep(10 * (attempt + 1))
    return last


def connected(profile):
    out = {}
    for k, v in (profile.get("social_accounts") or {}).items():
        if v and not (isinstance(v, dict) and v.get("reauth_required")):
            out[k] = (v.get("handle") or v.get("display_name") or v.get("username") or "") if isinstance(v, dict) else str(v)
        elif isinstance(v, dict) and v.get("reauth_required"):
            out[k] = "⚠️ нужно переподключить"
    return out


def pick_profile(want, name=None):
    st, j = call("GET", "/uploadposts/users")
    if st != 200: sys.exit(f"::error::Upload-Post: не удалось получить профили (HTTP {st}): {hide(json.dumps(j, ensure_ascii=False))[:500]}")
    profiles = j.get("profiles") or []
    name = name or CFG.get("profile")
    if name:
        p = next((p for p in profiles if p.get("username") == name), None)
        if not p: sys.exit(f"::error::Профиль «{name}» не найден в Upload-Post")
        return p, profiles
    if not profiles: sys.exit("::error::В Upload-Post нет ни одного профиля — создайте профиль и подключите соцсети")
    best = max(profiles, key=lambda p: sum(1 for k in want if k in connected(p)))
    return best, profiles


def check():
    st, me = call("GET", "/uploadposts/me")
    if st != 200: sys.exit(f"::error::Ключ UPLOAD_POST_API_KEY не принят (HTTP {st}): {hide(json.dumps(me, ensure_ascii=False))[:300]}")
    best, profiles = pick_profile(CFG["platforms"])
    lines = [f"✅ <b>Upload-Post подключён</b> · тариф: {html.escape(str(me.get('plan')))}"]
    for p in profiles:
        acc = connected(p)
        mark = " ← будет использоваться" if p is best else ""
        lines.append(f"Профиль <b>{html.escape(str(p.get('username')))}</b>{mark}: " +
                     (", ".join(f"{NAMES.get(k, k)} {html.escape(v)}".strip() for k, v in acc.items()) or "нет подключённых площадок"))
    missing = [NAMES.get(k, k) for k in CFG["platforms"] if k not in connected(best)]
    if missing: lines.append("⚠️ Не подключены в этом профиле: " + ", ".join(missing))
    st, pages = call("GET", "/uploadposts/facebook/pages", query={"profile": best.get("username")})
    if st == 200 and pages.get("pages"):
        lines.append("Facebook-страницы: " + ", ".join(html.escape(f"{pg.get('name', '')} ({pg.get('id', pg.get('page_id', ''))})") for pg in pages["pages"]))
    for l in lines: summary(l.replace("<b>", "**").replace("</b>", ""))
    tg("\n".join(lines))


def final(r):
    st = str(r.get("status") or "").lower(); msg = str(r.get("message") or "").lower()
    if st in ("completed", "failed", "skipped"): return True
    if st in ("queued", "processing", "retryable", "pending", "in_progress"): return False
    return r.get("success") is False or (r.get("success") is True and msg not in ("queued", "processing", "pending"))


def results_of(j):
    r = j.get("results") or j.get("result") or {}
    if isinstance(r, dict): r = [dict(v, platform=k) if isinstance(v, dict) else {"platform": k, "message": str(v)} for k, v in r.items()]
    return r


def publish(mf):
    d = os.path.dirname(mf); m = json.load(open(mf, encoding="utf-8"))
    want = m.get("platforms") or CFG["platforms"]
    prof, _ = pick_profile(want, m.get("profile"))
    acc = connected(prof)
    platforms = [p for p in want if p in acc] or want
    skipped = [p for p in want if p not in platforms]
    summary(f"== {m['title']} → профиль {prof.get('username')}: {', '.join(NAMES.get(p, p) for p in platforms)}")
    f = m["fields"]; ig, fb, yt = CFG.get("instagram", {}), CFG.get("facebook", {}), CFG.get("youtube", {})
    fields = [("user", prof["username"])] + [("platform[]", p) for p in platforms]
    fields += [("title", f.get("title")), ("description", f.get("description")), ("async_upload", True)]
    if m.get("scheduled_date"): fields += [("scheduled_date", m["scheduled_date"]), ("timezone", "Europe/Moscow")]
    if f.get("first_comment"): fields.append(("first_comment", f["first_comment"]))
    files = {"video": os.path.join(d, m["video"])}
    if "youtube" in platforms:
        fields += [("youtube_title", f.get("youtube_title")), ("youtube_description", f.get("youtube_description"))]
        fields += [(k, v) for k, v in yt.items()]
    if "instagram" in platforms:
        fields += [("instagram_title", f.get("instagram_title"))] + [(k, v) for k, v in ig.items()]
        if m.get("cover"): files["cover_image"] = os.path.join(d, m["cover"])
    if "facebook" in platforms:
        fields += [("facebook_title", f.get("facebook_title")), ("facebook_description", f.get("facebook_description"))]
        fields += [(k, v) for k, v in fb.items()]
        if CFG.get("facebook_page_id"): fields.append(("facebook_page_id", CFG["facebook_page_id"]))
    if "threads" in platforms:
        fields.append(("threads_title", f.get("threads_title")))
    st, j = call("POST", "/upload", fields, files, headers={"Idempotency-Key": m["id"], "X-Request-Id": m["id"]}, timeout=900)
    summary(f"upload response HTTP {st}: " + hide(json.dumps(j, ensure_ascii=False))[:700])
    if st not in (200, 201, 202) or j.get("success") is False:
        msg = j.get("message") or j.get("error") or j
        summary(f"❌ загрузка отклонена (HTTP {st}): {hide(msg)}")
        if j.get("available_pages"):
            summary("Несколько Facebook-страниц — впишите нужный facebook_page_id в config/upload_post.json: " + hide(json.dumps(j["available_pages"], ensure_ascii=False)))
        tg(f"❌ <b>{html.escape(m['title'])}</b>\nUpload-Post отклонил загрузку (HTTP {st}): {html.escape(str(hide(msg)))[:600]}")
        return False
    rid = j.get("request_id") or m["id"]; job = j.get("job_id")
    res = results_of(j); status = j.get("status")
    if job and m.get("scheduled_date"):  # our own scheduled post
        tg(f"🗓 <b>{html.escape(m['title'])}</b>\nЗапланировано на {html.escape(m['scheduled_date'])} (МСК): "
           + ", ".join(NAMES.get(p, p) for p in platforms))
        summary(f"scheduled, job_id={job}"); return True
    return report(m["title"], platforms, skipped, prof, {"job_id": job} if job and not j.get("request_id") else {"request_id": rid}, res, status)


def report(title, platforms, skipped, prof, q, res=None, status=None):
    res = res or []
    t0 = time.time()
    while time.time() - t0 < 35 * 60:
        st, s = call("GET", "/uploadposts/status", query=q)
        if st == 200:
            status = s.get("status"); res = results_of(s) or res
            print(f"  status={status} {s.get('completed')}/{s.get('total')}")
            if not platforms: platforms[:] = [r.get("platform") for r in res if r.get("platform")]
            if status in ("completed", "failed"): break
            if len(res) >= len(platforms) and all(final(r) for r in res):
                break
        time.sleep(10)
    summary(f"final status={status}: " + hide(json.dumps(res, ensure_ascii=False))[:900])
    lines, ok_any = [], False
    for p in platforms:
        r = next((r for r in res if r.get("platform") == p), None)
        if not r: lines.append(f"⏳ {NAMES.get(p, p)}: нет ответа (статус: {status})"); continue
        ok = r.get("success") is True or r.get("status") == "completed"
        url = r.get("post_url") or r.get("url") or r.get("permalink") or ""
        ok_any |= ok
        lines.append(f"{'✅' if ok else '❌'} {NAMES.get(p, p)}" + (f": {url}" if url and url.startswith("http") else "") +
                     ("" if ok else f" — {html.escape(str(r.get('error_message') or r.get('error') or r.get('message') or r.get('status'))[:300])}"))
    for p in skipped: lines.append(f"➖ {NAMES.get(p, p)}: не подключён в профиле {(prof or {}).get('username')}")
    head = f"📣 <b>Опубликовано: {html.escape(title)}</b>" if ok_any else f"❌ <b>Не опубликовано: {html.escape(title)}</b>"
    for l in [head] + lines: summary(l.replace("<b>", "**").replace("</b>", ""))
    tg("\n".join([head] + lines))
    return ok_any


if __name__ == "__main__":
    if not KEY:
        print("::error::Secret UPLOAD_POST_API_KEY is missing: Settings -> Secrets and variables -> Actions -> New repository secret")
        tg("❌ Публикация: в репозитории нет секрета UPLOAD_POST_API_KEY"); sys.exit(1)
    if "--check" in sys.argv: check(); sys.exit(0)
    if "--status" in sys.argv:
        i = sys.argv.index("--status"); sid = sys.argv[i + 1]; title = os.environ.get("STATUS_TITLE") or f"загрузка {sid}"
        for key in ("job_id", "request_id"):
            st, s0 = call("GET", "/uploadposts/status", query={key: sid})
            summary(f"status by {key}: HTTP {st}: " + hide(json.dumps(s0, ensure_ascii=False))[:700])
            if st == 200 and s0.get("status") != "not_found":
                sys.exit(0 if report(title, [], [], None, {key: sid}) else 1)
        sys.exit(1)
    oks = [publish(mf) for mf in sorted(glob.glob("publish/*/manifest.json"))]
    if not oks: print("nothing to publish")
    sys.exit(0 if oks and all(oks) else 1)
