"""×4 апскейл поз персонажа (Real-ESRGAN anime 6B) — запускается в GitHub Actions (workflow upscale).
assets/poses_raw/*.png → assets/poses/*.png (только новые)."""
import glob, os, sys
import numpy as np
from PIL import Image
from basicsr.archs.rrdbnet_arch import RRDBNet
from realesrgan import RealESRGANer
model = RRDBNet(num_in_ch=3, num_out_ch=3, num_feat=64, num_block=6, num_grow_ch=32, scale=4)
up = RealESRGANer(scale=4, model_path=sys.argv[1], model=model, tile=0, half=False)
os.makedirs("assets/poses", exist_ok=True)
for p in sorted(glob.glob("assets/poses_raw/*.png")):
    out = os.path.join("assets/poses", os.path.basename(p))
    if os.path.exists(out): continue
    img = np.asarray(Image.open(p).convert("RGB"))[:, :, ::-1]
    res, _ = up.enhance(img, outscale=4)
    Image.fromarray(res[:, :, ::-1]).save(out)
    print("ok", out, res.shape, flush=True)
