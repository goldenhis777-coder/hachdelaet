"""Ролик-диалог из описания эпизода (episodes/storyNN/spec.py).

spec.py задаёт:
  NO, SLUG, TITLE (для Telegram), COVER = dict(lines=[("ТЕКСТ", "white"|"yellow", размер), ...], pose="...", props=[...], box="...")
  LINES = [dict(spk="A"|"B", text="...", a="поза A", b="поза B", shot="two"|"closeA"|"closeB",
                icon=[items], beats=[dict(at="фраза", shot=..., a=..., b=..., icon=[...]), ...]), ...]
Элементы icon:
  ("label", text, color, size, y)                  — надпись (цвет: ink/red/green/gold)
  ("prop", name, kwargs, scale, x, y, rot)         — иконка из luxprops/flatprops
  ("chart", "up"|"down", color, label)             — график
  ("stamp", text, color, x, y, rot, scale)         — штамп
  к любому элементу можно добавить последним элементом dict(at="фраза") или dict(delay=секунды)

Команды:
  python3 pipeline/duo_auto.py dialogue episodes/storyNN   → пишет dialogue.txt
  python3 pipeline/duo_auto.py render   episodes/storyNN out.mp4  (FRAME_RANGE для превью)
  python3 pipeline/duo_auto.py cover    episodes/storyNN out.png
"""
import importlib.util, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from noir import Timing, W, H, put, ease, eio, norm
from episode import stamp
import luxprops, flatprops
from flat import render_duo, icon_pop, label, INK, Cast, mont, BG, floor_shadow
from PIL import Image, ImageDraw, ImageFilter

COL = dict(ink=INK, red=(210, 46, 34), green=(34, 140, 70), gold=(196, 140, 30), white=(255, 255, 255), yellow=(255, 208, 36))
IY = 400


def load_spec(ep):
    sp = importlib.util.spec_from_file_location("spec", os.path.join(ep, "spec.py"))
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


def write_dialogue(ep):
    m = load_spec(ep)
    with open(os.path.join(ep, "dialogue.txt"), "w", encoding="utf-8") as f:
        for l in m.LINES: f.write(f"{l['spk']}: {l['text']}\n")
    n = sum(len([w for w in l["text"].split() if any(ch.isalnum() for ch in w)]) for l in m.LINES)
    print(f"{ep}: {len(m.LINES)} реплик, {n} слов")


def prop_sprite(name, kw):
    fn = flatprops.PROPS.get(name) or getattr(luxprops, name)
    return fn(**(kw or {}))


def make_icon(items, T, after):
    """items → функция (img, lt, t). Время элементов — от начала сцены (delay) или от фразы (at)."""
    prepared = []
    for it in items or []:
        it = list(it); opt = it[-1] if isinstance(it[-1], dict) else {}
        if opt: it = it[:-1]
        t0 = None
        if "at" in opt: t0 = T.at(opt["at"], after=max(0., after - .5))
        prepared.append((it, t0, opt.get("delay", 0.)))

    def draw(img, lt, t):
        for it, t0, dl in prepared:
            k = (t - t0) if t0 is not None else (lt - dl)
            if k < 0: continue
            kind = it[0]
            if kind == "label":
                _, text, col, z, y = (it + [None] * 5)[:5]
                icon_pop(img, label(text, z or 110, COL.get(col or "ink", INK)), W / 2, y or IY, k, 0, 1.)
            elif kind == "prop":
                _, name, kw, sc, x, y, rot = (it + [None] * 7)[:7]
                icon_pop(img, prop_sprite(name, kw), x or W / 2, y or IY, k, 0, sc or 1., rot or 0.)
            elif kind == "chart":
                _, d, col, lab = (it + [None] * 4)[:4]
                chart(img, k, d or "up", COL.get(col or "green"))
                if lab: icon_pop(img, label(lab, 96, COL.get(col or "green")), W / 2, 700, k, .3, 1.)
            elif kind == "stamp":
                _, text, col, x, y, rot, sc = (it + [None] * 7)[:7]
                st = stamp(text, COL.get(col or "red")).rotate(rot if rot is not None else -10, Image.BICUBIC, expand=True)
                put(img, st, x or W / 2, y or IY + 20, min(1, k / .1), 0, (1.8 - .8 * eio(k / .22)) * (sc or 1.3))
    return draw


def chart(img, lt, d="up", col=(34, 140, 70), x0=250, x1=830, yt=280, yb=600):
    xs = np.linspace(0, 1, 40)
    ys = (.08 + .8 * xs ** 1.6 + .04 * np.sin(xs * 19)) if d == "up" else (.9 - .8 * xs ** 1.3 + .04 * np.sin(xs * 17))
    n = max(2, int(40 * eio(lt / 1.0)))
    o = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(o)
    dr.line([(x0, yb), (x1, yb)], fill=(60, 50, 40, 120), width=4); dr.line([(x0, yb), (x0, yt)], fill=(60, 50, 40, 120), width=4)
    dr.line([(x0 + (x1 - x0) * xs[i], yb - (yb - yt) * ys[i]) for i in range(n)], fill=col + (255,), width=12, joint="curve")
    img.alpha_composite(o)


def build_scenes(ep, ah):
    m = load_spec(ep)
    RF = json.load(open(os.path.join(ah, "audio", "result_final.json")))
    T = Timing(os.path.join(ah, "audio", "result_final.json"))
    starts = [l["start"] for l in RF["lines"]]
    assert len(starts) == len(m.LINES), f"реплик в озвучке {len(starts)}, в spec {len(m.LINES)}"
    scenes, prev = [], dict(a="crossed", b="think")
    for i, l in enumerate(m.LINES):
        st = dict(prev); st.update({k: l[k] for k in ("a", "b") if k in l})
        # как у референса: 1-я реплика — один спрашивающий в кадре, 2-я — один отвечающий, дальше оба
        shot = l.get("shot", l["spk"] if i < getattr(m, "SOLO_INTRO", 2) else "two")
        scenes.append(dict(t=max(0., starts[i] - .05), shot=shot, a=st["a"], b=st["b"], icon=make_icon(l.get("icon"), T, starts[i])))
        for bt in l.get("beats", []):
            t = T.at(bt["at"], after=max(0., starts[i] - .3))
            b2 = dict(st); b2.update({k: bt[k] for k in ("a", "b") if k in bt})
            scenes.append(dict(t=max(0., t - .05), shot=bt.get("shot", shot), a=b2["a"], b=b2["b"],
                               icon=make_icon(bt.get("icon", l.get("icon")) if "icon" in bt else None, T, t) if "icon" in bt else scenes[-1]["icon"]))
            st = b2
        prev = st
    scenes.sort(key=lambda s: s["t"]); scenes[0]["t"] = 0.
    return m, scenes, T, starts


def render(ep, out):
    ah = os.environ.get("AUDIO_HOME", ep)
    m, scenes, T, starts = build_scenes(ep, ah)
    hits = [T.at(h) for h in getattr(m, "HITS", []) if True]
    render_duo(ah, scenes, "", out, audio=dict(music_gain=.07, whooshes=starts[1::2], hits=hits))


# ---------------------------------------------------------------- обложка (как в сетке референса: тёмный фон, вопрос жёлто-белым)
def cover(ep, out):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from lux import Look
    from noir import Backdrop
    from hero import poster_word, YELLOW, WHITE_P
    from lux import word_sprite
    m = load_spec(ep); c = m.COVER
    bg = Backdrop(); look = Look()
    img = bg.get(0, 2.0, .1); look.rays_on(img, 2.0, 1.2)
    g = Image.new("RGBA", (1100, 1100), (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([150, 150, 950, 950], fill=(255, 170, 60, 150))
    put(img, g.filter(ImageFilter.GaussianBlur(120)), W / 2, 1180)
    y = 360
    for text, col, z in c["lines"]:
        sp = poster_word(text, z, YELLOW if col == "yellow" else WHITE_P)
        if sp.width > W - 60: sp = sp.resize((W - 60, int(sp.height * (W - 60) / sp.width)), Image.LANCZOS)
        put(img, sp, W / 2, y + sp.height / 2 - 40); y += sp.height - 50
    for name, kw, sc, x, yy, rot in c.get("props", []):
        icon_pop(img, prop_sprite(name, kw), x, yy, 5., 0, sc, rot)
    for who, pose, x, h in c.get("chars", [("A", c.get("pose", "point"), W / 2, 820)]):
        cast = Cast() if who == "A" else Cast(sub="poses_b")
        sp = cast.sprite(pose, h, who == "B")
        put(img, sp, x, 1700 - sp.height / 2)
    if c.get("box"): put(img, word_sprite(c["box"], 64, "box_red"), W / 2, 1560)
    img.alpha_composite(bg.frame)
    o = Image.fromarray(look.finish(img, 0)); o.save(out)
    o.convert("RGB").save(os.path.splitext(out)[0] + ".jpg", quality=95)
    o.crop((0, 240, W, 1680)).resize((540, 720), Image.LANCZOS).save(os.path.splitext(out)[0] + "_grid_preview.jpg", quality=92)
    print("cover", out)


if __name__ == "__main__":
    cmd, ep = sys.argv[1], sys.argv[2].rstrip("/")
    if cmd == "dialogue": write_dialogue(ep)
    elif cmd == "render": render(ep, sys.argv[3])
    elif cmd == "cover": cover(ep, sys.argv[3])
