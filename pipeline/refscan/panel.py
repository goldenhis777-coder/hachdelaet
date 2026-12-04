import sys,json,cv2,numpy as np
from scipy.io import wavfile
from scipy.signal import stft
from PIL import Image,ImageDraw,ImageFont
F=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",15)
rm=json.load(open('v/recmap.json')); inv=lambda m: float(np.interp(m,rm['media'],rm['rec'])); MT=lambda t: float(np.interp(t,rm['rec'],rm['media']))
sr,a=wavfile.read('out/audio.wav'); a=a.astype(np.float32)/32768
cap=cv2.VideoCapture('v/full.mp4')
def panel(m0,dur,name,step=0.5):
    t0=inv(m0); W=1800
    n=int(dur/step); tw=W//n; th=int(tw*9/16)
    strip=Image.new('RGB',(W,th+18),(10,10,10)); d=ImageDraw.Draw(strip)
    for j in range(n):
        cap.set(cv2.CAP_PROP_POS_MSEC,(t0+j*step+step/2)*1000); ok,f=cap.read()
        if ok: strip.paste(Image.fromarray(cv2.cvtColor(cv2.resize(f,(tw-2,th)),cv2.COLOR_BGR2RGB)),(j*tw,0))
        mm,ss=divmod(MT(t0+j*step),60); d.text((j*tw+2,th+1),f"{int(mm)}:{ss:04.1f}",fill=(200,200,200),font=F)
    s0,s1=int(t0*sr),int((t0+dur)*sr); x=a[s0:s1]
    f,tt,Z=stft(x,sr,nperseg=2048,noverlap=2048-256); P=10*np.log10(np.abs(Z)**2+1e-12)
    # лог-частота 30..16000
    fl=np.geomspace(30,16000,260); S=np.array([P[np.argmin(abs(f-q))] for q in fl])
    S=np.clip((S+95)/65,0,1); img=(np.flipud(S)*255).astype(np.uint8)
    img=cv2.applyColorMap(cv2.resize(img,(W,360)),cv2.COLORMAP_INFERNO)
    sp=Image.fromarray(cv2.cvtColor(img,cv2.COLOR_BGR2RGB)); d2=ImageDraw.Draw(sp)
    for q in [100,300,1000,3000,10000]:
        y=int(360*(1-np.log(q/30)/np.log(16000/30))); d2.line([(0,y),(12,y)],fill=(255,255,255)); d2.text((14,y-8),f"{q if q<1000 else str(q//1000)+'k'}",fill=(255,255,255),font=F)
    # RMS
    hop=int(sr*0.02); r=20*np.log10(np.sqrt(np.convolve(x**2,np.ones(hop)/hop,'same')[::hop])+1e-6)
    out=Image.new('RGB',(W,th+18+360+90),(10,10,10)); out.paste(strip,(0,0)); out.paste(sp,(0,th+18))
    d3=ImageDraw.Draw(out); y0=th+18+360+85
    pts=[(int(i/len(r)*W), y0-int(max(0,r[i]+60)*1.3)) for i in range(len(r))]
    d3.line(pts,fill=(90,220,255)); d3.text((4,th+18+362),"громкость (дБ)",fill=(90,220,255),font=F)
    out.save(f'out/panel_{name}.jpg',quality=85)
for arg in sys.argv[1:]:
    nm,m0,dur=arg.split(':'); panel(float(m0),float(dur),nm)
