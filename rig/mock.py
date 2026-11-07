"""Макеты нового оформления верхней зоны: цифра-герой, табличка, плашки, 3D-значок с подписью."""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, "/home/claude/hachdelaet/pipeline"); sys.path.insert(0, "/home/claude/rig")
from flat import bg_image, mont, W, H, INK, floor_shadow
from rig2 import Rig2
from rigB import RigB, REST as RB
import anim

FL = "/home/claude/fluent/assets"; FLAGS = "/home/claude/noto/third_party/region-flags/png"
GOLD_T, GOLD_B, GOLD_LINE = (255, 205, 70), (230, 140, 20), (120, 62, 8)
GREEN_T, GREEN_B, GREEN_LINE = (120, 230, 110), (30, 165, 70), (10, 80, 30)
RED = (225, 60, 60)


def icon(name, size):
    import glob
    p = glob.glob(f"{FL}/{name}/3D/*.png") or glob.glob(f"{FL}/{name}/Default/3D/*.png")
    im = Image.open(p[0]).convert("RGBA")
    return im.resize((size, size), Image.LANCZOS)


def flag(code, h):
    im = Image.open(f"{FLAGS}/{code}.png").convert("RGBA")
    w = round(im.width * h / im.height); im = im.resize((w, h), Image.LANCZOS)
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 7, fill=255)
    im.putalpha(m)
    o = Image.new("RGBA", (w + 8, h + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    d.rounded_rectangle([0, 0, w + 7, h + 7], radius=h // 7 + 4, fill=(255, 255, 255, 255))
    o.alpha_composite(im, (4, 4)); return o


def shadow(sp, blur=18, off=(0, 14), a=.28):
    pad = blur * 3
    o = Image.new("RGBA", (sp.width + 2 * pad, sp.height + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", sp.size, (20, 30, 50, 0)); sh.putalpha(sp.getchannel("A").point(lambda v: int(v * a)))
    o.alpha_composite(sh, (pad + off[0], pad + off[1])); o = o.filter(ImageFilter.GaussianBlur(blur))
    o.alpha_composite(sp, (pad, pad)); return o


def hero_text(text, size, top, bot, line):
    """Крупная цифра: градиент сверху вниз + тёмная обводка + светлый блик."""
    f = mont(size, 900)
    d0 = ImageDraw.Draw(Image.new("L", (1, 1))); bb = d0.textbbox((0, 0), text, font=f, stroke_width=size // 11)
    w, h = bb[2] - bb[0] + 20, bb[3] - bb[1] + 20
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).text((10 - bb[0], 10 - bb[1]), text, font=f, fill=255)
    st = Image.new("L", (w, h), 0); ImageDraw.Draw(st).text((10 - bb[0], 10 - bb[1]), text, font=f, fill=255, stroke_width=size // 11, stroke_fill=255)
    g = np.linspace(0, 1, h)[:, None]
    col = (np.array(top) * (1 - g) + np.array(bot) * g)[:, None, :].repeat(w, 1)
    fill = np.dstack([np.broadcast_to(col, (h, w, 3)), np.asarray(m)]).astype(np.uint8)
    o = Image.new("RGBA", (w, h), line + (0,)); o.putalpha(st)
    o.alpha_composite(Image.fromarray(fill, "RGBA"))
    # блик в верхней трети
    hl = Image.new("RGBA", (w, h), (255, 255, 255, 0)); hm = np.asarray(m).astype(np.float32) / 255 * np.clip(1 - g * 3.2, 0, 1) * 90
    hl.putalpha(Image.fromarray(hm.astype(np.uint8))); o.alpha_composite(hl)
    return o


def caption(text, size=40, col=(70, 78, 92)):
    f = mont(size, 700); d0 = ImageDraw.Draw(Image.new("L", (1, 1))); bb = d0.textbbox((0, 0), text, font=f)
    o = Image.new("RGBA", (bb[2] - bb[0] + 8, bb[3] - bb[1] + 8), (0, 0, 0, 0))
    ImageDraw.Draw(o).text((4 - bb[0], 4 - bb[1]), text, font=f, fill=col + (255,)); return o


def card(w, h, r=34, fill=(255, 255, 255, 255)):
    o = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ImageDraw.Draw(o).rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=fill); return o


def chip(text, fill, fg=(255, 255, 255), size=36, ic=None):
    f = mont(size, 800); d0 = ImageDraw.Draw(Image.new("L", (1, 1))); bb = d0.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]; ix = (size + 22) if ic else 0
    o = card(tw + 64 + ix, th + 44, r=(th + 44) // 2, fill=fill + (255,)); d = ImageDraw.Draw(o)
    if ic: o.alpha_composite(icon(ic, size + 14), (26, (o.height - size - 14) // 2))
    d.text((32 + ix - bb[0], 22 - bb[1]), text, font=f, fill=fg + (255,)); return o


def hcat(parts, gap=18, align="c"):
    w = sum(p.width for p in parts) + gap * (len(parts) - 1); h = max(p.height for p in parts)
    o = Image.new("RGBA", (w, h), (0, 0, 0, 0)); x = 0
    for p in parts: o.alpha_composite(p, (x, (h - p.height) // 2)); x += p.width + gap
    return o


def vcat(parts, gap=10):
    w = max(p.width for p in parts); h = sum(p.height for p in parts) + gap * (len(parts) - 1)
    o = Image.new("RGBA", (w, h), (0, 0, 0, 0)); y = 0
    for p in parts: o.alpha_composite(p, ((w - p.width) // 2, y)); y += p.height + gap
    return o


# ---------------------------------------------------------------- 4 макета
def m_hero():
    return vcat([hcat([flag("PY", 92), hero_text("$5 000", 170, GOLD_T, GOLD_B, GOLD_LINE)], 26),
                 caption("депозит в банке — так было до 2025")], 4)


def m_hero2():
    return vcat([hero_text("0%", 230, GREEN_T, GREEN_B, GREEN_LINE), caption("налог на доход из-за границы")], 0)


def m_table():
    w = 900; rows = [("Доход внутри страны", "10%", RED), ("Доход из-за границы", "0%", (30, 165, 70))]
    c = card(w, 96 + 112 * len(rows)); d = ImageDraw.Draw(c)
    c.alpha_composite(flag("PY", 50), (36, 26)); d.text((140, 30), "Налоги в Парагвае", font=mont(46, 800), fill=INK)
    for i, (a, b, col) in enumerate(rows):
        y = 104 + i * 112
        d.rounded_rectangle([24, y, w - 24, y + 96], radius=24, fill=(243, 245, 250))
        d.text((54, y + 26), a, font=mont(42, 700), fill=(60, 66, 80))
        f = mont(56, 900); tw = d.textlength(b, font=f)
        d.rounded_rectangle([w - 60 - tw - 36, y + 14, w - 44, y + 82], radius=20, fill=col)
        d.text((w - 60 - tw - 18, y + 16), b, font=f, fill=(255, 255, 255))
    return c


def m_chips():
    return vcat([icon("Passport control", 230),
                 hcat([chip("САМАЯ БЫСТРАЯ", (255, 140, 30), ic="High voltage"), chip("САМАЯ ДЕШЁВАЯ", (40, 170, 90), ic="Money bag")], 20)], 18)


def m_icon():
    return vcat([icon("Key", 260), caption("самое главное", 48, (40, 46, 60))], 6)


def m_check():
    rows = [("Безвиз в 140+ стран", "Check mark button"), ("Паспорт через 3 года", "Check mark button"), ("Без экзаменов по языку", "Cross mark")]
    parts = []
    for t, ic in rows:
        c = card(860, 104, r=28); d = ImageDraw.Draw(c); c.alpha_composite(icon(ic, 70), (24, 17))
        d.text((118, 30), t, font=mont(44, 700), fill=INK); parts.append(c)
    return vcat(parts, 14)


def scene(top_el, label):
    img = bg_image().convert("RGBA")
    # персонажи
    ra, rb = Rig2(ball=True), RigB()
    for rig, pose, cx in ((ra, anim.REST, W * .27), (rb, RB, W * .745)):
        fr = rig.frame(pose); bb = fr.getbbox(); s = 715 / (bb[3] - bb[1]) * 1.0
        body = rig.body.im.getbbox(); s = 715 / (body[3] - body[1])
        sp = fr.resize((round(fr.width * s), round(fr.height * s)), Image.LANCZOS)
        floor_shadow(img, cx, 1668 + 8, 240)
        img.alpha_composite(sp, (round(cx - sp.width / 2), round(1668 - body[3] * s)))
    el = shadow(top_el)
    img.alpha_composite(el, (round(W / 2 - el.width / 2), round(560 - el.height / 2)))
    d = ImageDraw.Draw(img); f = mont(70, 800); t = "золото"; d.text((W * .27 - d.textlength(t, font=f) / 2, 840), t, font=f, fill=INK)
    d.rounded_rectangle([30, 30, 30 + d.textlength(label, font=mont(44, 800)) + 40, 110], radius=20, fill=(20, 24, 32))
    d.text((50, 46), label, font=mont(44, 800), fill=(255, 255, 255))
    return img.convert("RGB")


if __name__ == "__main__":
    items = [("1 · ЦИФРА-ГЕРОЙ", m_hero()), ("1б · ЦИФРА-ГЕРОЙ", m_hero2()), ("2 · ТАБЛИЧКА", m_table()),
             ("3 · ПЛАШКИ", m_chips()), ("4 · 3D-ЗНАЧОК", m_icon()), ("5 · СПИСОК", m_check())]
    os.makedirs("/home/claude/out/mock", exist_ok=True)
    for i, (lab, el) in enumerate(items):
        scene(el, lab).save(f"/home/claude/out/mock/{i + 1}.jpg", quality=90)
    print("ok")
