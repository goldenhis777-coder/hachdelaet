import sys,json,cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
F=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",14)
rm=json.load(open('v/recmap.json')); inv=lambda m: float(np.interp(m,rm['media'],rm['rec']))
cap=cv2.VideoCapture('v/full.mp4')
rows=[]
for arg in sys.argv[2:]:
    nm,m0,dur,x0,y0,x1,y1=arg.split(':'); m0=float(m0);dur=float(dur); x0,y0,x1,y1=map(float,(x0,y0,x1,y1))
    n=10; tiles=[]
    for j in range(n):
        t=inv(m0)+j*dur/(n-1); cap.set(cv2.CAP_PROP_POS_MSEC,t*1000); ok,f=cap.read()
        h,w=f.shape[:2]; c=f[int(y0*h):int(y1*h),int(x0*w):int(x1*w)]
        im=Image.fromarray(cv2.cvtColor(c,cv2.COLOR_BGR2RGB)).resize((180,int(180*(y1-y0)*h/((x1-x0)*w))))
        tiles.append((im,m0+j*dur/(n-1)))
    th=tiles[0][0].height; row=Image.new('RGB',(n*184,th+34),(12,12,12)); d=ImageDraw.Draw(row)
    d.text((2,1),nm,fill=(255,220,90),font=F)
    for j,(im,t) in enumerate(tiles):
        row.paste(im,(j*184,16)); mm,ss=divmod(t,60); d.text((j*184+2,th+18),f"{int(mm)}:{ss:05.2f}",fill=(200,200,200),font=F)
    rows.append(row)
W=max(r.width for r in rows); H=sum(r.height for r in rows)
out=Image.new('RGB',(W,H),(12,12,12)); y=0
for r in rows: out.paste(r,(0,y)); y+=r.height
out.save(sys.argv[1],quality=88)
