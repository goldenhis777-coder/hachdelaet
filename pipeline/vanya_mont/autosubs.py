"""Автосубтитры по словам озвучки: куски по 1–3 слова, разрыв на знаках препинания. «—» приклеивается к соседям.
subs(words, keys=set()) → [[i0, i1, "текст", key?], …] для montage.json (assemble.py сам скроет повторы крупного текста)."""
import re
def subs(words, keys=(), maxw=3):
    out = []; cur = []
    def flush():
        if not cur: return
        toks = [words[i]["word"] for i in cur]
        text = " ".join(t for t in toks if t != "—").strip()
        if text:
            key = next((re.sub(r"[«»,.!?:;]", "", t) for t in toks if re.sub(r"[«»,.!?:;]", "", t).lower() in keys), None)
            out.append([cur[0], cur[-1] + 1, text] + ([key] if key else []))
        cur.clear()
    for i, w in enumerate(words):
        t = w["word"]
        if t == "—": cur.append(i); continue
        cur.append(i)
        n = sum(1 for k in cur if words[k]["word"] != "—")
        chars = len(" ".join(words[k]["word"] for k in cur if words[k]["word"] != "—"))
        nxt = len(words[i + 1]["word"]) + 1 if i + 1 < len(words) else 0
        if re.search(r"[.,!?:;»]$", t) or n >= maxw or chars + nxt > 20: flush()
    flush()
    return out
