"""Сценарий «Рынков» (script.md: [план кадров] + абзац голоса) → beats.json (+ заготовка shots.json) для lazy_ep.
Абзацы голоса по порядку сопоставляются строкам dialogue.txt (там текст для озвучки с ударениями).
    python3 pipeline/mk/script2beats.py episodes/<ep>
Вид кадра по первому слову плана: ВЕДУЩИЙ → host (Ч/Б → bw), ВСТАВКА → news, АНИМАЦИЯ → card+anim, ВИДЕО/СТОКИ → video,
ГРАФИК → tv, TELEGRAM вариант D → tg (tg_d), другой TELEGRAM → tg_c (карточка рядом с ведущим).
ЗАСТАВКА КАНАЛА → pre sting перед следующей репликой; ЗАСТАВКА ГЛАВЫ «ВЕРХ / НИЗ» → pre chapter. МУЗЫКА — пропуск.
"""
import json, os, re, sys

ep = sys.argv[1].rstrip("/")
src = open(os.path.join(ep, "script.md"), encoding="utf-8").read()
body = src[src.index("\n---") + 4:]
if "\n## Для монтажа" in body: body = body[:body.index("\n## Для монтажа")]
# только строки голоса «A:» — комментарии «#» и отключённые варианты «#Б A:» пропускаем (№3, 14.12)
dlg = [l.strip()[2:].strip() for l in open(os.path.join(ep, "dialogue.txt"), encoding="utf-8") if l.strip()[:2] in ("A:", "А:")]

beats, shots_tags, pre, chap = [], [], [], 0
i, L = 0, body.split("\n")
while i < len(L):
    line = L[i].strip()
    if line.startswith("## "):
        m = re.match(r"##\s*(\d+)\.", line); chap = int(m.group(1)) if m else chap; i += 1; continue
    if line.startswith("[ВАРИАНТ Б"):                                 # отключённый вариант блока — до [КОНЕЦ ВАРИАНТОВ
        while i < len(L) and not L[i].strip().startswith("[КОНЕЦ ВАРИАНТОВ"): i += 1
        continue
    if line.startswith("["):
        blk = line
        while not blk.rstrip().endswith("]") and i + 1 < len(L):
            i += 1; blk += " " + L[i].strip()
        shots_tags.append(blk[1:-1]); i += 1; continue
    if line and not line.startswith("#") and line != "---":
        txt = line
        while i + 1 < len(L) and L[i + 1].strip() and not L[i + 1].strip().startswith(("[", "#", "---")):
            i += 1; txt += " " + L[i].strip()
        tags = [t for t in shots_tags if not t.upper().startswith(("МУЗЫКА", "13.12", "СВЕРИТЬ"))]
        main = next((t for t in reversed(tags) if not t.upper().startswith("ЗАСТАВКА")), "ВЕДУЩИЙ, общий")
        for t in tags:
            T = t.upper()
            if T.startswith("ЗАСТАВКА КАНАЛА"): pre.append({"kind": "sting", "dur": 3.0})
            elif T.startswith("ЗАСТАВКА ГЛАВЫ"):
                m = re.search(r"«([^»]+)»", t); parts = [x.strip() for x in (m.group(1) if m else "").split("/")]
                pre.append({"kind": "chapter", "top": parts[0], "bottom": parts[1] if len(parts) > 1 else "", "dur": 1.9})
        M = main.upper()
        if M.startswith("ВЕДУЩИЙ"): kind = "host"
        elif M.startswith("ВСТАВКА"): kind = "news"
        elif M.startswith("АНИМАЦИЯ"): kind = "card"
        elif M.startswith(("ВИДЕО", "СТОКИ")): kind = "video"
        elif M.startswith("ГРАФИК"): kind = "tv"
        elif M.startswith("TELEGRAM"): kind = "tg" if "ВАРИАНТ D" in M else "tg_c"
        else: kind = "host"
        b = {"chap": chap, "kind": kind, "shot": main, "before": [], "text": txt, "voice": None, "pre": sum(p["dur"] for p in pre),
             "pre_list": pre}
        if kind == "host" and "Ч/Б" in M: b["bw"] = True
        beats.append(b); shots_tags, pre = [], []
    i += 1

if len(beats) != len(dlg):
    for k in range(min(len(beats), len(dlg))):
        print(k, "|", beats[k]["text"][:60], "||", dlg[k][:60])
    raise SystemExit(f"абзацев {len(beats)}, строк dialogue {len(dlg)} — не совпадает")
for b, d in zip(beats, dlg): b["voice"] = d
json.dump(beats, open(os.path.join(ep, "beats.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
sp = os.path.join(ep, "shots.json")
shots = json.load(open(sp, encoding="utf-8")) if os.path.exists(sp) else {}
for k, b in enumerate(beats):
    if b["kind"] == "tg": shots.setdefault(str(k), {"type": "tg_d"})
    if b["kind"] == "host" and b.get("bw"): shots.setdefault(str(k), {"bw": True})
json.dump(shots, open(sp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
from collections import Counter
print(len(beats), "реплик:", dict(Counter(b["kind"] for b in beats)), "| заставок:", sum(len(b["pre_list"]) for b in beats))
