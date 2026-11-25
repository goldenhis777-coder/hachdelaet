"""Ударения для синтеза: словарь канала (config/stress_ru.json: {"слово": "сло́во"}) → знак ударения U+0301
после ударной гласной. Регистр первой буквы сохраняется. Ё не трогаем — она и так ударная.
    from stress import apply; text = apply(text)"""
import json, os, re

DICT = os.path.join(os.path.dirname(__file__), "..", "config", "stress_ru.json")


def apply(text, path=DICT):
    d = json.load(open(path, encoding="utf-8"))
    def rep(m):
        w = m.group(0); k = w.lower()
        if k not in d: return w
        r = d[k].replace("'", "́")
        return r[0].upper() + r[1:] if w[0].isupper() else r
    return re.sub(r"[А-Яа-яЁё\-]+", rep, text)
