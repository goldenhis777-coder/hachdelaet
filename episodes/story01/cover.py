"""Обложка №1 «Купи, займи, умри» в постерном стиле: вопрос крупно жёлто-белым, ведущий внизу, деньги вокруг.
1080x1920; ключевое — в обрезке 3:4 (y 240..1680)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "pipeline"))
from lux import *  # noqa
from luxprops import *  # noqa
from hero import Hero, poster_word, YELLOW, WHITE_P

CHANNEL_NO = int(os.environ.get("CHANNEL_NO", 1))
SERIES = os.environ.get("SERIES", "ДЕНЬГИ ПО ФАКТАМ")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "cover.png")
bg = Backdrop(); look = Look()
img = bg.get(0, 2.0, .15)
look.rays_on(img, 2.0, 1.3)

# тёплое золотое свечение за персонажем
g = Image.new("RGBA", (1100, 1100), (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([150, 150, 950, 950], fill=(255, 170, 60, 150))
put(img, g.filter(ImageFilter.GaussianBlur(120)), W / 2, 1180)

tag = spr(f"{SERIES}  ·  №{CHANNEL_NO}", inter("Medium", 32), (232, 210, 160), tr=10)
o = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o)
d.rounded_rectangle([W / 2 - tag.width / 2 + 16, 300 - 36, W / 2 + tag.width / 2 - 16, 300 + 36], 36, outline=LINE + (200,), width=2)
img.alpha_composite(o); put(img, tag, W / 2, 300)

put(img, poster_word("ПОЧЕМУ БЕЗОС", 104, WHITE_P), W / 2, 440)
put(img, poster_word("НЕ ПЛАТИЛ", 150, YELLOW), W / 2, 580)
put(img, poster_word("НАЛОГ?", 150, YELLOW), W / 2, 730)

# реквизит: пачки денег и залоговый сертификат акций
CERT = dict(company=("АКЦИИ", "АМАЗОН"), shares="100", year="2007", col=(226, 222, 196), ink=(40, 70, 60))
USD = dict(col=(196, 214, 176), ink=(30, 70, 44), band="$10 000", unit="ДОЛЛАРОВ", year="USA", mono="$")
put(img, shadowed(stock_cert(**CERT), 18, 12, .7), 245, 1150, 1, 0, .62, -10)
put(img, stamp("В ЗАЛОГЕ", STAMP_RED).rotate(14, Image.BICUBIC, expand=True), 250, 1150, 1, 0, .8)
put(img, shadowed(money_bundle(**USD), 16, 10, .7), 830, 1290, 1, 0, .9, 8)
put(img, shadowed(money_bundle(**USD), 16, 10, .7), 880, 1210, 1, 0, .8, -6)
HERO = Hero(os.path.join(HERE, "..", "..", "assets", "hero.png"))
HERO.draw(img, 0, W / 2 + 20, 1690, h=800)

put(img, word_sprite("$0 НАЛОГА НА ДОХОД", 66, "box_red"), W / 2, 1560)
img.alpha_composite(bg.frame)
out = Image.fromarray(look.finish(img, 0))
out.save(OUT)
out.convert("RGB").save(os.path.splitext(OUT)[0] + ".jpg", quality=95)
out.crop((0, 240, W, 1680)).resize((540, 720), Image.LANCZOS).save(os.path.splitext(OUT)[0] + "_grid_preview.jpg", quality=92)
print("ok", OUT)
