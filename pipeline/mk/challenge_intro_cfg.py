"""Конфиги вводных сцен №4 (сценарий v2) для challenge_trade.py:
  t00.json — хук: запись сделки №12 до входа, исход не показываем (группа озвучки 00);
  rules.json — «как я торгую»: пример на демо-сделке SOL 30.11 (до захода), без панели (группа 01).

    python3 pipeline/mk/challenge_intro_cfg.py markets_04"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
ep = sys.argv[1]; G = f"episodes/{ep}/audio/groups"
job = {it["trade"]["n"]: it for it in json.load(open(f"jobs/tv_scene/{ep}_trades.json"))["items"]}
t12 = job[12]["trade"]
hook = {"rec": f"samples/tv_scene/{ep}/{job[12]['id']}.mp4", "voice_dir": f"{G}/00", "lead": 0.4,
        "pill": "ДО ПЛЮСА ЗА СУТКИ — 11 $", "time": "11:05 МСК", "trade": t12, "result": False, "end_target": "pos.f1",
        "anchors": [["биткоин", 0, -0.2, "step:1"], ["сигнал", 0, -0.3, "step:4"], ["объём", 0, 0.0, "pos.f0"],
                    ["раз", 0, 0.0, "pos.fe"], ["сработает", 0, -0.1, "pos.fs"], ["день", 0, 0.0, "pos.ft"], ["плюсе", 1, 0.3, "pos.f1"]],
        "reveal": [], "close_at": ["начала", 0, 99.0], "dep_at": ["начала", 0, 99.0], "tail": 0.8}
demo = json.load(open("episodes/markets_04_demo2/scene.json"))["trade"]
W = [x["word"].strip(".,!?…—:;«»\"").lower() for x in json.load(open(f"{G}/01/result.json"))["words"]]
i0, i1 = W.index("плечо"), W.index("трогаю"); span = W[i0:i1 + 1]
occ = lambda i: W[:i].count(W[i])
rev = [[W[i0 + j], occ(i0 + j), 0.0, max(1, round(demo["bars"] * (j + 1) / len(span)))] for j in range(len(span))]
rules = {"rec": "samples/tv_scene/markets_04/demo2_sol_long_3011.mp4", "voice_dir": f"{G}/01", "lead": 0.4,
         "pill": "ПРИМЕР · SOL · ЛОНГ ×10", "time": "30.11 · ДО ЗАХОДА", "trade": demo, "example": True, "result": False,
         "anchors": [["монету", 0, -0.2, "step:1"], ["коридор", 0, -0.2, "step:2"], ["процентов", 0, 0.0, "step:3"],
                     ["закрывается", 0, -0.2, "step:4"], ["лонг", 0, -0.3, "pos.f0"], ["вниз", 0, 0.0, "pos.fe"],
                     ["стоп", 1, -0.1, "pos.fs"], ["тейк", 0, -0.1, "pos.ft"], ["сделка", 0, 0.0, "pos.f1"],
                     ["плечо", 0, 0.0, "step:6"], ["трогаю", 0, -1.0, "tgt"], ["трогаю", 0, 0.0, "tgt+27"]],
         "reveal": rev, "close_at": ["трогаю", 0, 0.0], "dep_at": ["трогаю", 0, 0.5]}
os.makedirs(f"episodes/{ep}/scenes", exist_ok=True)
json.dump(hook, open(f"episodes/{ep}/scenes/t00.json", "w"), ensure_ascii=False, indent=1)
json.dump(rules, open(f"episodes/{ep}/scenes/rules.json", "w"), ensure_ascii=False, indent=1)
print("t00.json, rules.json; раскрытие примера:", len(rev), "точек")
