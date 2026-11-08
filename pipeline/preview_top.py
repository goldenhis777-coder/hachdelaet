"""Лист всех верхних элементов эпизода: python3 pipeline/preview_top.py episodes/storyNN out.jpg"""
import sys, os, importlib.util
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import topviz as tv
from PIL import Image

ep, out = sys.argv[1], sys.argv[2]
s = importlib.util.spec_from_file_location("spec", os.path.join(ep, "spec.py"))
m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
els = [tv.build(t[0]) for L in m.LINES for t in L.get("top", [])]
W, H, cols = 1100, 640, 4
rows = (len(els) + cols - 1) // cols
sheet = Image.new("RGBA", (W * cols, H * rows), (232, 238, 246, 255))
for i, e in enumerate(els):
    e = e.copy(); e.thumbnail((W - 20, H - 20))
    sheet.alpha_composite(e, ((i % cols) * W + 10, (i // cols) * H + 10))
sheet.convert("RGB").resize((W * cols // 3, H * rows // 3)).save(out)
print(len(els), "elements")
