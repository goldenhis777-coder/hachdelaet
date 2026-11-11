"""Обложки YouTube 1280×720 в стиле канала «Мэд Инвестор»: белый фон, Мэд слева, крупный чёрный текст
в 2–3 строки справа, нарисованная от руки чёрная стрелка на главный предмет.

    python3 pipeline/flat16_cover.py episodes/long01 out_dir      # все варианты из COVERS
"""
import os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flat16 as F

BLACK = (18, 18, 20)


def big_text(img, lines, x, y, size, anchor="lm", col=BLACK):
    d = ImageDraw.Draw(img); f = F.font(F.MONT, F.S(size), 900); lh = size * 1.02
    for i, s in enumerate(lines):
        d.text((F.S(x), F.S(y + i * lh)), s, font=f, fill=col, anchor=anchor)


def prop(img, kind):
    d = ImageDraw.Draw(img)
    if kind == "jar":
        F.jar(img, 1420, 1040, 300, 360, .45)
        F.price_tag(img, 1560, 640, "100 000 ₽", 6, struck=1, new="≈ 56 000 ₽", new_u=1)
        return (1340, 650)
    if kind == "ice":
        d.ellipse([F.S(1180), F.S(930), F.S(1800), F.S(1010)], fill=(170, 210, 236))
        F.rect(d, 1330, 650, 1650, 960, (206, 236, 250), 40, 7)
        F.text(d, 1490, 805, "₽", 210, (120, 170, 210), w=900)
        return (1320, 720)
    if kind == "pig":
        F.icon_paste(img, "Pig face", 1440, 780, 440)
        for k in range(3): F.icon_paste(img, "Money with wings", 1780 - k * 40, 980 - k * 170, 150)
        return (1300, 680)
    if kind == "box":
        F.rect(d, 1300, 700, 1720, 1000, (196, 150, 100), 12, 7); F.text(d, 1510, 850, "₽", 150, (120, 84, 50), w=900)
        F.cross(img, 1510, 850, 210, 1)
        return (1290, 760)


COVERS = [
    dict(name="A_ne_kopi", lines=["НЕ", "КОПИ!"], prop="box", pose="present", tx=1020, ty=170, size=190, a0=(1060, 470)),
    dict(name="B_kopit_bednet", lines=["КОПИТЬ =", "БЕДНЕТЬ"], prop="jar", pose="shrug", tx=880, ty=150, size=150, a0=(1060, 400)),
    dict(name="C_dengi_tayut", lines=["ДЕНЬГИ", "ТАЮТ"], prop="ice", pose="present", tx=1000, ty=170, size=175, a0=(1060, 470)),
    dict(name="D_ty_teryaesh", lines=["ТЫ", "ТЕРЯЕШЬ"], prop="pig", pose="chest", tx=960, ty=150, size=165, a0=(1000, 420)),
]


def render(ep_dir, c, out):
    ep = F.Ep(ep_dir)
    img = Image.new("RGBA", (F.S(F.W), F.S(F.H)), (255, 255, 255, 255))
    F.mad(img, ep, 3.0, 420, 1080 + 520 * 1.55, 1000 * 1.55, [(0, c["pose"])], talk=False)
    tip = prop(img, c["prop"])
    big_text(img, c["lines"], c["tx"], c["ty"], c["size"])
    F.hand_arrow(img, c["a0"], tip, BLACK, 1, bend=.32, w=12)
    fr = cv2.resize(np.asarray(img.convert("RGB")), (1280, 720), interpolation=cv2.INTER_AREA)
    Image.fromarray(fr).save(out, quality=93)


def trash_cover(ep_dir, out, top="ХВАТИТ", bottom="КОПИТЬ!", mouth="O"):
    """Крупный Мэд по пояс слева тычет на мусорный бак со «способами копить», сверху огромный текст."""
    ep = F.Ep(ep_dir)
    img = Image.new("RGBA", (F.S(F.W), F.S(F.H)), (255, 255, 255, 255)); d = ImageDraw.Draw(img)
    F.mad(img, ep, 3.0, 330, 1080 + 560 * 2.0, 1000 * 2.0, [(0, "present")], talk=False, mouth=mouth, eyes="open")
    for (x0, y0, x1, y1) in ((232, 372, 312, 400), (352, 400, 432, 372)):  # злые брови
        d.line([F.S(x0), F.S(y0), F.S(x1), F.S(y1)], fill=(52, 36, 28), width=F.S(16))
    big_text(img, [top], 1270, 175, 230, anchor="mm")
    big_text(img, [bottom], 1270, 400, 150, anchor="mm")
    # бак: предметы торчат сверху, потом корпус
    bx, by = 1500, 1080
    F.icon_paste(img, "Pig face", bx - 120, 640, 230, rot=12)
    F.jar(img, bx + 90, 720, 150, 200, .7)
    F.rect(d, bx + 110, 600, bx + 280, 700, (70, 130, 90), 8, 6); F.text(d, bx + 195, 650, "СБЕРКНИЖКА", 20, (220, 236, 220), w=900)
    F.icon_paste(img, "Dollar banknote", bx - 10, 590, 170, rot=-18)
    F.rect(d, bx - 290, 700, bx + 290, 760, (120, 124, 132), 18, 7)                      # край бака
    F.poly(d, [(bx - 262, 760), (bx + 262, 760), (bx + 215, by + 40), (bx - 215, by + 40)], (150, 154, 162), 7)
    for k in range(-3, 4): d.line([F.S(bx + k * 64), F.S(790), F.S(bx + k * 52), F.S(1070)], fill=(120, 124, 132), width=F.S(12))
    F.poly(d, [(bx - 310, 690), (bx - 40, 580), (bx - 20, 620), (bx - 290, 730)], (130, 134, 142), 7)  # откинутая крышка
    F.ell(d, 1840, 880, 66, 66, WHITE, 8, (220, 50, 48)); F.cross(img, 1840, 880, 36, 1)
    F.hand_arrow(img, (1000, 560), (bx - 280, 880), BLACK, 1, bend=.35, w=14)
    fr = cv2.resize(np.asarray(img.convert("RGB")), (1280, 720), interpolation=cv2.INTER_AREA)
    Image.fromarray(fr).save(out, quality=93)


WHITE = (255, 255, 255)

if __name__ == "__main__" and len(sys.argv) > 3 and sys.argv[3] == "trash":
    trash_cover(sys.argv[1].rstrip("/"), sys.argv[2]); print(sys.argv[2]); sys.exit()
if __name__ == "__main__":
    ep, od = sys.argv[1].rstrip("/"), sys.argv[2]; os.makedirs(od, exist_ok=True)
    for c in COVERS: render(ep, c, os.path.join(od, c["name"] + ".jpg")); print(c["name"])
