"""Обложка YouTube 1280×720 для эпизода flat16: python3 pipeline/flat16_cover.py episodes/long01 out.jpg"""
import os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flat16 as F
import flat16_scenes as SC

ep = F.Ep(sys.argv[1].rstrip("/")); out = sys.argv[2]
img = Image.new("RGBA", (F.S(F.W), F.S(F.H)), (0, 0, 0, 255)); d = ImageDraw.Draw(img)
SC.room(d, st="study")
F.mad(img, ep, 3.0, 520, 1080 + 520 * 1.5, 1000 * 1.5, [(0, "shrug")], talk=False)
F.jar(img, 1430, 1000, 360, 470, .5)
F.price_tag(img, 1500, 380, "100 000 ₽", 6, struck=1, new="≈ 56 000 ₽", new_u=1)
SC.hero(img, "КОПИТЬ = БЕДНЕТЬ", 960, 150, 170, "red")
frame = cv2.resize(np.asarray(img.convert("RGB")), (1280, 720), interpolation=cv2.INTER_AREA)
Image.fromarray(frame).save(out, quality=93); print(out)
