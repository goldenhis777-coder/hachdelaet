"""Какие реплики dialogue.txt идут при ведущем в кадре (по меткам script.md). Печатает и пишет host_lines.json."""
import re, json, sys, unicodedata
ep = sys.argv[1]
def nz(s):
    s = unicodedata.normalize('NFD', s); s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^а-яёa-z0-9]', '', s.lower().replace('ё', 'е'))
T = open(f'{ep}/script.md').read(); T = T[T.index('## ХУК'):]
HOST = ('ВЕДУЩИЙ', 'ЛИЦО + КАРТОЧКА', 'TELEGRAM С ПЕРСОНАЖЕМ')
NOHOST = ('ГРАФИКА', 'СКРИН', 'ЗАСТАВКА', 'КАРТОЧКА СЛЕДУЮЩЕГО')
stream, flags, state, i = [], [], False, 0
while i < len(T):
    if T[i] == '[':
        d, j = 0, i
        while j < len(T):
            d += T[j] == '['; d -= T[j] == ']'
            if d == 0: break
            j += 1
        tag = T[i + 1:j].strip()
        if tag.startswith(HOST): state = True
        elif tag.startswith(NOHOST): state = False
        i = j + 1; continue
    if T.startswith('\n## ', i): state = False
    c = nz(T[i])
    if c: stream.append(c); flags.append(state)
    i += 1
S = ''.join(stream)
D = [l.strip()[2:].strip() for l in open(f'{ep}/dialogue.txt') if l.startswith('A:')]
pos, out = 0, []
for k, l in enumerate(D):
    n = nz(l); p = S.find(n[:40], pos)
    if p < 0: p = S.find(n[:15], pos)
    if p < 0: out.append((k, None)); continue
    seg = flags[p:p + len(n)]; out.append((k, sum(seg) / max(1, len(seg)))); pos = p + len(n)
host = [k for k, f in out if f is None or f > 0]
json.dump({"host_lines": host, "share": {k: f for k, f in out}}, open(f'{ep}/host_lines.json', 'w'), ensure_ascii=False)
for k, f in out: print(k, 'H' if (f is None or f > 0) else '.', '?' if f is None else round(f, 2), D[k][:70])
print(len(host), 'из', len(D))
