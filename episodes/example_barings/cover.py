"""Cover for «Истории денег» (story18, Ник Лисон и Barings: банк за £1): 1080x1920; key content inside the 3:4 crop y=240..1680."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "pipeline"))
from lux import *  # noqa
from luxprops import *  # noqa

CHANNEL_NO = int(os.environ.get("CHANNEL_NO", 11))  # номер по порядку выхода на канале (папка в репо — story18)
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "cover.png")
bg = Backdrop(); look = Look()
img = bg.get(0, 2.0, .2)
look.rays_on(img, 2.0, 1.2)

tag = spr(f"ИСТОРИИ ДЕНЕГ  ·  №{CHANNEL_NO}", inter("Medium", 34), (232, 210, 160), tr=10)
o = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
d.rounded_rectangle([W / 2 - tag.width / 2 + 16, 300 - 38, W / 2 + tag.width / 2 - 16, 300 + 38], 38, outline=LINE + (200,), width=2)
img.alpha_composite(o); put(img, tag, W / 2, 300)

put(img, word_sprite("БАНК 233 ГОДА ЗА", 96, "plain"), W / 2, 450)
put(img, spr("£1", fs("Bold", 280), gradient=GOLD_G, glow=(210, 150, 50)), W / 2, 660)

g = Image.new("RGBA", (900, 700), (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([120, 120, 780, 580], fill=(255, 150, 60, 100))
put(img, g.filter(ImageFilter.GaussianBlur(90)), W / 2, 1040)
put(img, shadowed(bank_facade("BARINGS", "ЛОНДОН  ·  1762", closed=1.0), 22, 16, .8), W / 2 - 60, 1040, 1, 0, .78)
put(img, shadowed(silver_coin("£1", 120, col=((255, 230, 156), (196, 136, 44)), ink=(90, 56, 14)), 18, 12, .8), W / 2 + 270, 1180, 1, 0, 1.0, 10)
st = stamp("БАНКРОТ", STAMP_RED).rotate(-12, Image.BICUBIC, expand=True)
put(img, st, W / 2 - 40, 1060, 1, 0, 1.15)

put(img, word_sprite("ИЗ-ЗА ОДНОГО ТРЕЙДЕРА", 74, "box_red"), W / 2, 1390)
put(img, spr("реальная история  ·  1995", fs("Italic", 46), (226, 206, 176)), W / 2, 1510)
img.alpha_composite(bg.frame)

out = Image.fromarray(look.finish(img, 0))
out.save(OUT)
out.convert("RGB").save(os.path.splitext(OUT)[0] + ".jpg", quality=95)
out.crop((0, 240, W, 1680)).resize((540, 720), Image.LANCZOS).save(os.path.splitext(OUT)[0] + "_grid_preview.jpg", quality=92)
print("ok", OUT)
