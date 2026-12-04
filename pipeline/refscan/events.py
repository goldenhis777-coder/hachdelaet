import json,cv2,numpy as np
from scipy.io import wavfile
from scipy.signal import stft
sh=json.load(open('out/shots_cls.json')); rm=json.load(open('v/recmap.json'))
MT=lambda t: float(np.interp(t,rm['rec'],rm['media']))
cap=cv2.VideoCapture('v/full.mp4'); fps=25
# правая половина и левая треть: появление графики поверх ведущего
ev=[]; prevR=prevL=None; k=0; host=[(s['t0'],s['t1']) for s in sh if s['cls']!='insert']
def inhost(t): return any(a+0.15<t<b-0.15 for a,b in host)
R=[];L=[];T=[]
while True:
    ok,f=cap.read()
    if not ok: break
    t=k/fps; k+=1
    g=cv2.cvtColor(cv2.resize(f,(192,108)),cv2.COLOR_BGR2GRAY).astype(float)
    r=g[5:60,118:188]; l=g[5:60,4:70]
    # «яркие пиксели текста» = доля пикселей ярче 150 в зоне
    R.append((r>140).mean()); L.append((l>140).mean()); T.append(t)
R=np.array(R);L=np.array(L);T=np.array(T)
np.save('out/zones.npy',np.c_[T,R,L])
for name,Z in [('right',R),('left',L)]:
    dz=np.r_[0,np.diff(Z)]
    last=-9
    for i in np.where(dz>0.004)[0]:
        t=T[i]
        if t-last>0.35 and inhost(t): ev.append((round(t,2),name,round(float(Z[i]),3))); last=t
ev.sort()
json.dump(ev,open('out/overlay_events.json','w'))
print('overlay events',len(ev))
# звук вокруг событий
sr,a=wavfile.read('out/audio.wav'); a=a.astype(np.float32)/32768
f,tt,Z=stft(a,sr,nperseg=1024,noverlap=1024-320); P=np.abs(Z)**2+1e-12
def band(lo,hi):
    m=(f>=lo)&(f<hi); return 10*np.log10(P[m].sum(0))
B={'sub':band(25,110),'low':band(110,300),'mid':band(300,3000),'hi':band(5000,10000),'air':band(10000,16000)}
def rise(t,b,w=0.12):
    i=np.searchsorted(tt,t); pre=B[b][max(0,i-40):max(1,i-5)]; post=B[b][max(0,i-3):i+int(w/0.01)]
    return float(post.max()-np.median(pre)) if len(pre) and len(post) else 0
def describe(t):
    return {b:round(rise(t,b),1) for b in B}
cuts=[s['t0'] for s in sh[1:]]
out={'cuts':[{'t':c,'m':round(MT(c),2),'to':s['cls'],**describe(c)} for c,s in zip(cuts,sh[1:])],
     'overlays':[{'t':e[0],'m':round(MT(e[0]),2),'zone':e[1],**describe(e[0])} for e in ev]}
json.dump(out,open('out/sound_at_events.json','w'),ensure_ascii=False)
# базовая линия: случайные моменты внутри планов ведущего
rng=np.random.default_rng(1); base=[describe(t) for t in rng.uniform(5,870,300) if inhost(t)]
for b in B:
    bv=np.array([d[b] for d in base]); cv=np.array([d[b] for d in out['cuts']]); ov=np.array([d[b] for d in out['overlays']])
    print(b,'base p50/p90 %.1f/%.1f'%(np.median(bv),np.percentile(bv,90)),'cuts p50 %.1f'%np.median(cv),'overlays p50 %.1f'%np.median(ov))
