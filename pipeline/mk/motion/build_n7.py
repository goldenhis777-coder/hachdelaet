"""Анимации «Рынков» №7 (наследство): сцены на 3D-иконках (lib/n7.js), тайминг — по словам озвучки реплики.
    python3 pipeline/mk/motion/build_n7.py [b05 b10 ...]   → styles/a_n7_<id>.html + samples/anim/markets_n07/n7_<id>.mp4
Слова и длительность — из lazy_ep.timeline (время от начала куска реплики, до ускорения 1.1×)."""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, os.path.join(ROOT, "pipeline"))
EP = os.path.join(ROOT, "episodes/markets_n07"); OUT = os.path.join(ROOT, "samples/anim/markets_n07")

# id сцены → (номер реплики в beats.json, тело init(); в render — камера и N7.all)
S = {}
S["b05"] = (5, """
  N7.icon(world, 'spiral_calendar', 480, 470, 250, { t: W('Пять') - .15 });
  N7.label(world, '5+ ЛЕТ', 480, 720, { t: W('Пять') });
  N7.icon(world, 'file_folder', 960, 470, 250, { t: W('наследственного') - .15 });
  N7.mark(world, false, 1030, 400, 120, { t: W('нет') - .05 });
  N7.label(world, 'ДЕЛА НЕТ', 960, 720, { t: W('наследственного') });
  N7.icon(world, 'classical_building', 1440, 470, 250, { t: W('уйдут') - .3 });
  N7.label(world, 'В БЮДЖЕТ', 1440, 720, { t: W('бюджет') - .1, color: OR });
  const c = N7.icon(world, 'coin_rub', 960, 470, 300, { t: .15, out: W('Пять') - .45 });
  const c2 = N7.icon(world, 'coin_rub', 960, 260, 110, { t: W('Значит') - .2, float: false });
  N7.fly(c2, 960, 260, 1440, 420, { t: W('уйдут'), dur: .9, h: 140 });
""")
S["b10"] = (10, """
  N7.icon(world, 'coin_rub', 480, 470, 250, { t: W('Рубли') - .1 });
  N7.label(world, 'РУБЛИ', 480, 720, { t: W('Рубли') });
  const v = M.el('g', {}, world);
  M.el('circle', { cx: 960, cy: 470, r: 118, fill: '#1f3d2c', stroke: '#6fd39a', 'stroke-width': 10 }, v);
  N3.mont(v, '€ ¥', { x: 960, y: 505, size: 104, color: '#e9fff2', anchor: 'middle', weight: 900, ls: 2 });
  CK.pop(v, W('валюта') - .1, 960, 470, .45, .3); CK.life(v, W('валюта') - .1, 1e9, .15);
  N7.label(world, 'ВАЛЮТА', 960, 720, { t: W('валюта') });
  N7.icon(world, 'coin', 1440, 470, 250, { t: W('драгоценные') - .1 });
  N7.label(world, 'МЕТАЛЛЫ', 1440, 720, { t: W('металлы') - .1 });
  CK.under(world, 300, 790, 1620, 786, { t: W('банке') - .1, color: OR, w: 10, dur: .5 });
""")
S["b11"] = (11, """
  const X0 = 520, ys = [300, 540, 780], sz = 170;
  const rows = [['spiral_calendar', 'УМЕР БОЛЬШЕ 5 ЛЕТ НАЗАД', 'Человек'], ['file_folder', 'ДЕЛО НЕ ОТКРЫВАЛИ', 'Никто'], ['hammer', 'ДОЛГОВ НЕ ВЗЫСКИВАЛИ', 'приставы']];
  rows.forEach(([ic, s, w], k) => { N7.icon(world, ic, X0, ys[k], sz, { t: W(w) - .15 }); N7.label(world, s, X0 + 150, ys[k] + 20, { t: W(w), anchor: 'start', size: 56 }); });
  const tb = W('все') - .05;
  CK.stroke(world, q => M.rough.poly([[380, 210], [350, 210], [350, 870], [380, 870]], { seed: q }), { t: tb, dur: .5, w: 9, color: OR });
  N3.mont(world, 'И', { x: 300, y: 565, size: 96, color: OR, anchor: 'middle', weight: 900 });
""")
S["b12"] = (12, """
  N7.icon(world, 'classical_building', 560, 450, 260, { t: W('Налоговая') - .15 });
  N7.label(world, 'НАЛОГОВАЯ', 560, 700, { t: W('Налоговая') });
  N7.arrow(world, 730, 450, 1180, { t: W('собирает'), bend: -40 });
  N7.icon(world, 'clipboard', 1360, 450, 260, { t: W('список') - .1 });
  N7.label(world, '1 ДЕКАБРЯ ✓', 1360, 700, { t: W('декабря') - .1, color: OR });
  N7.label(world, 'ДАЛЬШЕ — КАЖДЫЙ ГОД К 1 ОКТЯБРЯ', 960, 880, { t: W('каждый') - .1, size: 50 });
""")
S["b13"] = (13, """
  N7.icon(world, 'classical_building', 420, 450, 230, { t: W('Росимущество') - .15 });
  N7.label(world, 'РОСИМУЩЕСТВО', 420, 680, { t: W('Росимущество'), size: 46 });
  N7.icon(world, 'magnifying_glass_tilted_left', 560, 300, 120, { t: W('проверяют') - .1 });
  N7.arrow(world, 600, 450, 830, { t: W('требования') - .3 });
  N7.icon(world, 'credit_card', 960, 450, 230, { t: W('банкам') - .15 });
  N7.label(world, 'БАНК', 960, 680, { t: W('банкам'), size: 46 });
  N7.arrow(world, 1090, 450, 1320, { t: W('перевести') - .2 });
  N7.icon(world, 'coin_rub', 1500, 450, 230, { t: W('казну') - .2 });
  N7.label(world, 'КАЗНА', 1500, 680, { t: W('казну'), size: 46, color: OR });
  N7.label(world, '15 РАБОЧИХ ДНЕЙ', 1145, 380, { t: W('пятнадцать') - .05, size: 44, color: OR });
""")
S["b21"] = (21, """
  N7.icon(world, 'house', 480, 430, 240, { t: W('Квартиры') - .1 });
  N7.icon(world, 'automobile', 960, 430, 240, { t: W('машины') - .1 });
  N7.icon(world, 'bar_chart', 1440, 430, 240, { t: W('акции') - .1 });
  [480, 960, 1440].forEach((x, k) => N7.mark(world, true, x + 90, 330, 100, { t: W('тоже') + k * .15 }));
  N7.label(world, 'НЕ ПРО ЭТОТ УКАЗ', 960, 700, { t: W('указ') - .1, size: 64 });
  N7.label(world, 'ТОЛЬКО ДЕНЬГИ В БАНКЕ', 960, 860, { t: W('деньги') - .1, size: 58, color: OR });
""")
S["b26"] = (26, """
  const g = M.el('g', {}, world);
  M.el('rect', { x: 360, y: 260, width: 1200, height: 420, rx: 30, fill: '#1b1c20', stroke: CH, 'stroke-width': 5 }, g);
  N3.mont(g, 'БАЗА НАСЛЕДСТВЕННЫХ ДЕЛ', { x: 960, y: 340, size: 52, color: CH, anchor: 'middle', weight: 900, ls: 2 });
  M.el('rect', { x: 440, y: 390, width: 1040, height: 100, rx: 18, fill: '#101114', stroke: '#55565c', 'stroke-width': 4 }, g);
  CK.life(g, .15, 1e9, .35); CK.pop(g, .15, 960, 470, .45, .85);
  N7.icon(world, 'magnifying_glass_tilted_left', 1420, 440, 90, { t: .5, float: false });
  N3.type(world, 'ИВАНОВА А. П.', { x: 480, y: 458, size: 52, color: CH, t: W('Смотрят') - .1, dur: .6 });
  N7.label(world, 'ДЕЛ НЕ НАЙДЕНО', 960, 610, { t: W('нет') - .1, color: OR, size: 60 });
  N7.label(world, '→ СЧЁТ В СПИСОК', 960, 850, { t: W('списо') - .2, size: 66 });
""")
S["b29"] = (29, """
  CK.stroke(world, q => M.rough.line(240, 560, 1680, 561, { seed: q }), { t: .05, dur: .6, w: 7 });
  [2020, 2021, 2022, 2023].forEach((y, k) => { const x = 420 + k * 360; CK.stroke(world, q => M.rough.line(x, 540, x, 582, { seed: q }), { t: .3 + k * .08, dur: .2, w: 5 });
    N3.mont(world, String(y), { x, y: 650, size: 48, color: CH, anchor: 'middle', weight: 800 }); });
  const f = M.el('g', {}, world);
  M.el('rect', { x: 0, y: -170, width: 330, height: 90, rx: 14, fill: OR }, f);
  N3.mont(f, '1-Й СПИСОК', { x: 165, y: -110, size: 44, color: '#1a1206', anchor: 'middle', weight: 900 });
  M.el('rect', { x: -3, y: -170, width: 7, height: 170, fill: OR }, f);
  CK.pop(f, W('декабря') - .1, 0, 0, .4, .3); CK.life(f, W('декабря') - .15, 1e9, .2);
  const xa = 420 + 360 + 330, xb = xa + 360;
  N7.fx.push(tt => { const u = M.p(tt, W('сдвинется') - .05, .9, 'inOutCubic'); f.setAttribute('transform', `translate(${M.f1(M.lerp(xa, xb, u))},540)`); });
  CK.stroke(world, q => M.rough.poly([[240, 556], [xa, 556]], { seed: q }), { t: W('умер') - .05, dur: .6, w: 13, color: OR });
  N7.label(world, '+1 ГОД', xb + 165, 780, { t: W('сдвинется') + .3, color: OR, size: 60 });
""")
S["b36"] = (36, """
  N7.icon(world, 'man', 560, 430, 220, { t: W('сын') - .1 });
  N7.label(world, 'СЫН', 560, 640, { t: W('сын') });
  N7.icon(world, 'old_man', 1360, 430, 220, { t: W('отцом') - .1 });
  CK.stroke(world, q => M.rough.line(700, 430, 1220, 431, { seed: q }), { t: W('общался') - .1, dur: .5, w: 6, color: '#7c7d82' });
  N7.icon(world, 'broken_heart', 960, 420, 110, { t: W('общался') + .3, float: false });
  N7.label(world, '+8 МЕСЯЦЕВ', 960, 300, { t: W('восемь') - .1, color: OR, size: 60 });
  N7.icon(world, 'man_judge', 960, 790, 170, { t: W('Верховный') - .15 });
  N7.label(world, 'СРОК НЕ ВОССТАНОВИЛИ', 960, 960, { t: W('отменил') - .05, color: OR, size: 56 });
""")
S["b42"] = (42, """
  const xs = [300, 780, 1260], w = 380, y = 380, h = 260;
  [['УМЕР\\nДАВНО', 'Первая'], ['УМЕР\\nНЕДАВНО', null], ['РОДИТЕЛИ\\nЖИВЫ', null]].forEach(([s, hw], k) =>
    N7.card(world, xs[k], y, w, h, s, { t: .1 + k * .18, hiT: k === 0 ? W('Первая') + .1 : 1e9, size: 54 }));
""")
S["b46"] = (46, """
  const xs = [300, 780, 1260], w = 380, y = 230, h = 220;
  ['УМЕР\\nДАВНО', 'УМЕР\\nНЕДАВНО', 'РОДИТЕЛИ\\nЖИВЫ'].forEach((s, k) => N7.card(world, xs[k], y, w, h, s, { t: -1, hiT: k === 1 ? W('Вторая') : 1e9, size: 50 }));
  N7.icon(world, 'hourglass_done', 840, 700, 220, { t: W('шесть') - .15 });
  N7.label(world, '6 МЕСЯЦЕВ', 1080, 725, { t: W('шесть'), anchor: 'start', color: OR, size: 72 });
  N7.label(world, 'ЗАЯВЛЕНИЕ НОТАРИУСУ', 1080, 810, { t: W('заявление') - .1, anchor: 'start', size: 46 });
""")
S["b48"] = (48, """
  const xs = [300, 780, 1260], w = 380, y = 330, h = 260;
  ['УМЕР\\nДАВНО', 'УМЕР\\nНЕДАВНО', 'РОДИТЕЛИ\\nЖИВЫ'].forEach((s, k) => N7.card(world, xs[k], y, w, h, s, { t: -1, hiT: k === 2 ? W('Третья') : 1e9, size: 54 }));
  N7.label(world, '5 МИНУТ', 1450, 760, { t: W('пять') - .1, color: OR, size: 84 });
""")
S["b49"] = (49, """
  const ph = M.el('g', {}, world);
  M.el('rect', { x: 760, y: 120, width: 400, height: 820, rx: 56, fill: '#0f1013', stroke: CH, 'stroke-width': 7 }, ph);
  M.el('rect', { x: 790, y: 190, width: 340, height: 700, rx: 18, fill: '#1b1c20' }, ph);
  N3.mont(ph, 'ЛИЧНЫЙ КАБИНЕТ', { x: 960, y: 260, size: 32, color: CH, anchor: 'middle', weight: 900, ls: 1 });
  CK.life(ph, .1, 1e9, .35); CK.pop(ph, .1, 960, 530, .5, .85);
  const tile = M.el('g', {}, world);
  M.el('rect', { x: 820, y: 320, width: 280, height: 110, rx: 16, fill: OR }, tile);
  N3.mont(tile, 'СЧЕТА', { x: 960, y: 392, size: 50, color: '#1a1206', anchor: 'middle', weight: 900, ls: 2 });
  CK.pop(tile, W('Счета') - .1, 960, 375, .4, .5); CK.life(tile, W('Счета') - .15, 1e9, .2);
  [0, 1, 2, 3].forEach(k => { const r = M.el('g', {}, world); const y = 470 + k * 95;
    M.el('rect', { x: 820, y, width: 280, height: 74, rx: 12, fill: '#24252a' }, r);
    N3.mont(r, 'БАНК ' + (k + 1), { x: 845, y: y + 47, size: 30, color: CH, weight: 800 });
    N3.mont(r, k === 3 ? '2009' : ['2014', '2018', '2021'][k], { x: 1075, y: y + 47, size: 28, color: '#9a9ba0', anchor: 'end', weight: 700 });
    CK.life(r, W('все') + k * .2, 1e9, .25); CK.pop(r, W('все') + k * .2, 960, y + 37, .3, .8); });
  N7.label(world, 'ДАЖЕ ЗАБЫТЫЕ', 470, 560, { t: W('забыл') - .2, color: OR, size: 56 });
  N7.icon(world, 'magnifying_glass_tilted_left', 1450, 520, 200, { t: W('все') - .1 });
""")
S["b50"] = (50, """
  [330, 540, 750].forEach((y, k) => N7.icon(world, 'credit_card', 470, y, 170, { t: W('Банки') + k * .15 }));
  N7.label(world, 'БАНКИ', 470, 900, { t: W('Банки') });
  N7.arrow(world, 620, 540, 1150, { t: W('сообщать') - .1, bend: -30 });
  N3.type(world, 'ОТКРЫЛ / ЗАКРЫЛ', { x: 885, y: 470, size: 42, color: OR, anchor: 'middle', t: W('открыл') - .1, dur: .5 });
  N7.icon(world, 'classical_building', 1400, 520, 250, { t: W('налоговой') - .15 });
  N7.label(world, 'НАЛОГОВАЯ', 1400, 760, { t: W('налоговой') });
  N7.icon(world, 'file_folder', 1400, 330, 120, { t: W('все') - .1 });
  N7.label(world, 'ВСЕ ВАШИ СЧЕТА', 1400, 880, { t: W('все'), color: OR, size: 50 });
""")
S["b55"] = (55, """
  N7.icon(world, 'memo', 420, 400, 220, { t: W('Нотариус') - .1 });
  N7.label(world, 'НОТАРИУС', 420, 610, { t: W('Нотариус') });
  N7.arrow(world, 560, 400, 1080, { t: W('запрашивает') - .1, bend: -30 });
  N7.icon(world, 'classical_building', 1220, 400, 220, { t: W('налоговой') - .15 });
  N7.label(world, '5 РАБОЧИХ ДНЕЙ', 820, 330, { t: W('пять') - .1, color: OR, size: 46 });
  N7.icon(world, 'coin_rub', 820, 760, 130, { t: W('делят') - .1 });
  N7.icon(world, 'coin_rub', 1100, 760, 130, { t: W('делят') + .1 });
  N7.label(world, 'ПО ДОЛЯМ', 960, 900, { t: W('долям') - .1, size: 54 });
  N7.icon(world, 'credit_card', 1500, 760, 170, { t: W('карту') - .2 });
""")
S["b57"] = (57, """
  N7.icon(world, 'card_file_box', 560, 520, 300, { t: W('сведения') - .2 });
  ['СЧЁТ', 'ВКЛАД', 'СЧЁТ', 'ВКЛАД'].forEach((s, k) => N7.card(world, 900, 260 + k * 130, 520, 104, s, { t: W('всех') + k * .18, size: 46 }));
  N7.label(world, 'БЕСПЛАТНО', 1160, 880, { t: W('Бесплатно') - .1, color: OR, size: 64 });
""")


# доезд к центру в финале — по отчёту layout_check (допуск 20/30 px)
FIX = {"b05": (-26, 0), "b10": (0, -34), "b11": (26, 0), "b12": (0, -74), "b13": (66, 70), "b21": (-26, -34), "b29": (-65, -36),
       "b36": (0, -72), "b42": (0, 32), "b46": (-62, 25), "b50": (-50, -54), "b55": (49, -62), "b57": (32, -28)}


def words(i):
    import lazy_ep as L
    out, beats, res = L.timeline(EP)
    p = next(q for q in out if q["i"] == i and q["v0"] is not None)
    ws = [{"w": w["word"], "t": round(w["start"] - p["v0"], 2)} for w in res["words"] if p["v0"] - 0.01 <= w["start"] < p["v1"]]
    return ws, round(p["dur"], 2)


HTML = """<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8"><title>A · n7_{sid}</title>
<link rel="stylesheet" href="../lib/base.css">
<style>#stage {{ background: radial-gradient(ellipse 80% 75% at 50% 45%, #1c1e22 0%, #131417 60%, #0d0e10 100%); }}</style>
<script src="../lib/motion.js"></script><script src="../lib/chalk.js"></script><script src="../lib/n3.js"></script><script src="../lib/n4.js"></script><script src="../lib/n5.js"></script><script src="../lib/n6.js"></script><script src="../lib/n7.js"></script>
</head><body>
<div id="stage"><svg id="svg" viewBox="0 0 1920 1080" xmlns="http://www.w3.org/2000/svg"><g id="world"></g><g id="hud"></g></svg>
<div id="grain"></div><div id="vignette"></div></div>
<script>
const WORDS = {words};
const {{ CH, DIM, OR, RED, GRN, BG }} = CK, W = CK.wt, GR = N3.GR;
let world, hud;
const SCENE = {{
  dur: {dur},
  init() {{ ({{ world, hud }} = N6.setup());
{body}
  }},
  render(t) {{ const e = M.p(t, this.dur - 2.6, 1.6, 'inOutSine'); N7.cam(world, t, this.dur, 1.0, 1.05, {fdx} * e, {fdy} * e); N7.all(t); }}
}};
</script>
</body></html>
"""


def build(sid, render=True):
    i, body = S[sid]; ws, dur = words(i)
    path = os.path.join(HERE, "styles", f"a_n7_{sid}.html")
    fdx, fdy = FIX.get(sid, (0, 0))
    open(path, "w", encoding="utf-8").write(HTML.format(sid=sid, words=json.dumps(ws, ensure_ascii=False), dur=dur, body=body, fdx=fdx, fdy=fdy))
    if render:
        os.makedirs(OUT, exist_ok=True)
        subprocess.run([sys.executable, os.path.join(HERE, "render.py"), path, "--crf", "16", "--out", os.path.join(OUT, f"n7_{sid}.mp4")], check=True)
    return path


if __name__ == "__main__":
    ids = sys.argv[1:] or list(S)
    still = "--stills" in ids; ids = [x for x in ids if not x.startswith("--")] or list(S)
    for sid in ids:
        p = build(sid, render=not still)
        if still:
            _, dur = words(S[sid][0])
            subprocess.run([sys.executable, os.path.join(HERE, "render.py"), p, "--stills", f"{dur * 0.35:.2f},{dur - 0.3:.2f}",
                            "--outdir", "/tmp/n7st", "--prefix", sid], check=True)
