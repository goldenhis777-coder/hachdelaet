"""Cover for «Истории денег» (story09, Netflix за $50 млн): 1080x1920; key content inside the 3:4 crop y=240..1680."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "pipeline"))
from lux import *  # noqa
from luxprops import *  # noqa

CHANNEL_NO = int(os.environ.get("CHANNEL_NO", 2))  # номер по порядку выхода на канале (папка в репо — story09)
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "cover.png")
bg = Backdrop(); look = Look()
img = bg.get(0, 2.0, .15)
look.rays_on(img, 2.0, 1.2)

tag = spr(f"ИСТОРИИ ДЕНЕГ  ·  №{CHANNEL_NO}", inter("Medium", 34), (232, 210, 160), tr=10)
o = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
d.rounded_rectangle([W / 2 - tag.width / 2 + 16, 300 - 38, W / 2 + tag.width / 2 - 16, 300 + 38], 38, outline=LINE + (200,), width=2)
img.alpha_composite(o); put(img, tag, W / 2, 300)

put(img, word_sprite("NETFLIX ЗА", 140, "plain"), W / 2, 465)
put(img, spr("$50 МЛН", fs("Bold", 230), gradient=GOLD_G, glow=(210, 150, 50)), W / 2, 660)

g = Image.new("RGBA", (900, 700), (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([120, 120, 780, 580], fill=(255, 150, 60, 110))
put(img, g.filter(ImageFilter.GaussianBlur(90)), W / 2, 1000)
put(img, shadowed(vhs("BLOCKBUSTER VIDEO"), 24, 18, .8), W / 2 - 190, 1060, 1, 0, .9, 8)
put(img, shadowed(price_tag("$50 000 000"), 24, 18, .8), W / 2 + 90, 960, 1, 0, .82, -7)
st = stamp("ОТКАЗ", STAMP_RED).rotate(-14, Image.BICUBIC, expand=True)
put(img, st, W / 2 + 255, 1135, 1, 0, 1.0)

put(img, word_sprite("ОНИ ОТКАЗАЛИСЬ", 96, "box_red"), W / 2, 1360)
put(img, spr("реальная история  ·  2000", fs("Italic", 46), (226, 206, 176)), W / 2, 1500)
img.alpha_composite(bg.frame)

out = Image.fromarray(look.finish(img, 0))
out.save(OUT)
out.convert("RGB").save(os.path.splitext(OUT)[0] + ".jpg", quality=95)
out.crop((0, 240, W, 1680)).resize((540, 720), Image.LANCZOS).save(os.path.splitext(OUT)[0] + "_grid_preview.jpg", quality=92)
print("ok", OUT)
