"""Вписывает тайминг слов голоса и длительность места в сцены стиля A.
    python3 pipeline/mk/motion/fill_words.py <places.json> [name ...]
В styles/a_<name>.html заменяет строку `const WORDS = ...;` и `dur: N,` (первое вхождение в SCENE)."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
places = json.load(open(sys.argv[1]))
only = set(sys.argv[2:])
for p in places:
    if only and p["name"] not in only:
        continue
    f = os.path.join(HERE, "styles", f"a_{p['name']}.html")
    if not os.path.exists(f):
        continue
    s = open(f, encoding="utf-8").read()
    words = json.dumps([{"w": w["w"], "t": w["t"]} for w in p["words"]], ensure_ascii=False)
    s = re.sub(r"const WORDS = .*?;\n", lambda m: f"const WORDS = {words};\n", s, count=1)
    s = re.sub(r"(const SCENE = \{\s*)dur: [0-9.]+,", lambda m: m.group(1) + f"dur: {p['dur']},", s, count=1)
    open(f, "w", encoding="utf-8").write(s)
    print("ok", f)
