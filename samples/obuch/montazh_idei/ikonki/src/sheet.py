import sys
from PIL import Image
d=sys.argv[1]; names="coin,down,shield,calc,lever,time,piggy,check".split(","); fr=sys.argv[2] if len(sys.argv)>2 else "11"
ims=[Image.open(f"{d}/{n}_{int(fr):02d}.png") for n in names]
s=ims[0].size[0]; W=Image.new("RGB",(s*4,s*2),(120,95,70))
for i,im in enumerate(ims): W.paste(im,((i%4)*s,(i//4)*s),im)
W.save(f"{d}/_sheet.jpg")
