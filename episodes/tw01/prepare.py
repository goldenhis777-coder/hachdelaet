"""Трейд Воркер №1 — проба монтажа (первые ~4 мин записи владельца 2026-12-09_14-21-13.mp4).
Шаг 1: интервалы (паузы > 0,45 с режем до 0,3 с, вставка 3,2 с под заставку канала), запись экрана в выходном времени, голос.
    python3 episodes/tw01/prepare.py <запись.mp4> <рабочая папка>
"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "pipeline"))
import numpy as np
import tw_edit as E

SRC, WD = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
END = 238.30            # «…В идеале я бы хотел увидеть значение 58 тысяч.»
STING_AT, STING = 66.70, 3.2   # пауза после «…чтобы вы уловили мои мысли»

d = json.load(open(os.path.join(HERE, "..", "..", "samples", "stt", "tw01_voice_0_300.json")))
words = [w for s in d["segments"] for w in s["words"]]
keep = E.cut_pauses(words, 300, end=END)
keep = E.insert_gap(keep, STING_AT, STING)
json.dump({"keep": keep, "words": words}, open(os.path.join(WD, "timeline.json"), "w"), ensure_ascii=False)
tm = E.TimeMap(keep)
print("выход:", round(tm.dur, 2), "с; кусков:", len(keep))
E.cut_screen(os.path.join(WD, "src", "screen_0_300.mp4"), keep, os.path.join(WD, "screen_cut.mp4"))
v = E.read_audio(SRC, 0, 300)
E.write_wav(os.path.join(WD, "voice_cut.wav"), E.cut_audio(v, keep))
print("готово")
