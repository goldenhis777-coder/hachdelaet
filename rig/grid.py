import sys
from PIL import Image, ImageDraw
f, x0, y0, x1, y1, s, step = sys.argv[1], *map(int, sys.argv[2:7]), int(sys.argv[7])
im = Image.open(f).convert("RGB").crop((x0, y0, x1, y1)); im = im.resize((int(im.width * s / 10), int(im.height * s / 10)), Image.LANCZOS)
d = ImageDraw.Draw(im); k = s / 10
for x in range((x0 // step + 1) * step, x1, step):
    X = (x - x0) * k; big = x % (step * 5) == 0
    d.line([(X, 0), (X, im.height)], fill=(255, 0, 0) if big else (120, 190, 255)); 
    if big: d.text((X + 2, 2), str(x), fill=(200, 0, 0))
for y in range((y0 // step + 1) * step, y1, step):
    Y = (y - y0) * k; big = y % (step * 5) == 0
    d.line([(0, Y), (im.width, Y)], fill=(255, 0, 0) if big else (120, 190, 255))
    if big: d.text((2, Y + 2), str(y), fill=(200, 0, 0))
im.save(sys.argv[8])
