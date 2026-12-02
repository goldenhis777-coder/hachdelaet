import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H=1080,1920; YEL=(247,200,40); WHITE=(248,248,248); RED=(226,58,46)
R=''
def F(p,s,v=None):
    f=ImageFont.truetype(R+p,s)
    if v: f.set_variation_by_name(v)
    return f
MV='assets/fonts/Montserrat-VF.ttf'; OS='assets/fonts/Oswald-VF.ttf'
def host(zoom=1.0, cy=0.40, src='samples/images/vanya_host/vertical.jpg'):
    im=Image.open(R+src).convert('RGB'); s=W/im.width; im=im.resize((W,int(im.height*s)),Image.LANCZOS)
    im=im.crop((0,(im.height-H)//2,W,(im.height-H)//2+H))
    if zoom>1:
        w,h=W/zoom,H/zoom; x0=(W-w)/2; y0=cy*H-h*cy
        im=im.crop((int(x0),int(y0),int(x0+w),int(y0+h))).resize((W,H),Image.LANCZOS)
    return im.convert('RGBA')
def txt(img,xy,s,f,fill,anchor='mm',sh=8,sa=180,stroke=0):
    lay=Image.new('RGBA',img.size,(0,0,0,0)); ImageDraw.Draw(lay).text((xy[0],xy[1]+4),s,font=f,fill=(0,0,0,sa),anchor=anchor)
    img=Image.alpha_composite(img,lay.filter(ImageFilter.GaussianBlur(sh)))
    ImageDraw.Draw(img).text(xy,s,font=f,fill=fill,anchor=anchor,stroke_width=stroke,stroke_fill=(0,0,0)); return img
def cap(img,s,y=1420): return txt(img,(W/2,y),s.upper(),F(MV,60,'ExtraBold'),WHITE)
def rr(img,box,r,fill,outline=None,width=2,blur_bg=False):
    lay=Image.new('RGBA',img.size,(0,0,0,0)); ImageDraw.Draw(lay).rounded_rectangle(box,r,fill=fill,outline=outline,width=width)
    return Image.alpha_composite(img,lay)
def bill(w,h):
    b=Image.new('RGBA',(w,h),(0,0,0,0)); d=ImageDraw.Draw(b)
    d.rounded_rectangle((0,0,w-1,h-1),6,fill=(196,214,178,255),outline=(110,140,100,255),width=2)
    d.rounded_rectangle((6,6,w-7,h-7),4,outline=(140,165,125,255),width=2)
    d.ellipse((w*0.38,h*0.18,w*0.62,h*0.82),fill=(170,192,150,255),outline=(120,150,110,255),width=2)
    d.rectangle((w*0.12,0,w*0.2,h),fill=(236,232,214,255))
    d.text((w*0.86,h*0.5),"100",font=F(MV,int(h*0.32),'ExtraBold'),fill=(90,120,85,255),anchor='mm')
    return b
def stack(n,w=230,h=46,gap=10):
    S=Image.new('RGBA',(w,n*(h+gap)),(0,0,0,0)); b=bill(w,h)
    for i in range(n):
        sh=Image.new('RGBA',(w,h),(0,0,0,90)); S.alpha_composite(sh.filter(ImageFilter.GaussianBlur(3)),(0,i*(h+gap)+4)); S.alpha_composite(b,(0,i*(h+gap)))
    return S
def blurred_bg():
    b=host(1.0).filter(ImageFilter.GaussianBlur(28)); return Image.alpha_composite(b,Image.new('RGBA',(W,H),(0,0,0,150)))
def avatar(img,cx,cy,r=118):
    src=Image.open(R+'samples/images/vanya_host/vertical.jpg').convert('RGB'); w=src.width
    face=src.crop((int(w*0.29),int(src.height*0.255),int(w*0.71),int(src.height*0.255+w*0.42))).resize((2*r,2*r),Image.LANCZOS)
    m=Image.new('L',(2*r,2*r),0); ImageDraw.Draw(m).ellipse((0,0,2*r-1,2*r-1),fill=255)
    ring=Image.new('RGBA',img.size,(0,0,0,0)); ImageDraw.Draw(ring).ellipse((cx-r-6,cy-r-6,cx+r+6,cy+r+6),fill=(255,255,255,235))
    img=Image.alpha_composite(img,ring); img.paste(face,(cx-r,cy-r),m); return img
def segbar(img,x,y,n_on,n=10,seg=44,gap=8,h=40):
    d=ImageDraw.Draw(img)
    for i in range(n): d.rounded_rectangle((x+i*(seg+gap),y,x+i*(seg+gap)+seg,y+h),8,fill=YEL if i<n_on else (235,235,235,255))
    return img
out=[]
# 1. ХУК (вариант Линецкого)
im=host(1.32,cy=0.33); im=Image.alpha_composite(im,Image.new('RGBA',(W,H),(30,15,0,40)))
for (x,y,a) in ((120,520,-18),(880,760,14),(170,1020,9)):
    b=bill(200,90).rotate(a,expand=True,resample=Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.5)); im.alpha_composite(b,(x-100,y-45))
def fit(s,size,maxw=980):
    f=F(OS,size,'Bold'); w=ImageDraw.Draw(im).textlength(s,font=f)
    return F(OS,int(size*min(1,maxw/w)),'Bold')
im=txt(im,(W/2,1230),"СКОЛЬКО ВКЛАДЫВАТЬ",fit("СКОЛЬКО ВКЛАДЫВАТЬ",130),WHITE,sh=10,sa=210); im=txt(im,(W/2,1360),"ЧТОБЫ СТАТЬ МИЛЛИОНЕРОМ",fit("ЧТОБЫ СТАТЬ МИЛЛИОНЕРОМ",130),WHITE,sh=10,sa=210)
out.append(("хук",im))
# 2. пуш-уведомление
im=host(1.0); im=rr(im,(40,70,1040,250),40,(245,245,247,232))
d=ImageDraw.Draw(im); d.rounded_rectangle((70,108,170,208),24,fill=(30,30,34)); d.ellipse((92,130,148,186),fill=YEL); d.text((120,158),"$",font=F(MV,40,'ExtraBold'),fill=(30,30,34),anchor='mm')
d.text((200,122),"Брокерский счёт · каждый месяц",font=F(MV,34,'SemiBold'),fill=(110,110,115),anchor='lm')
d.text((200,180),"Пополнение +$12 914",font=F(MV,46,'ExtraBold'),fill=(20,20,22),anchor='lm')
d.text((1000,122),"сейчас",font=F(MV,28,'Medium'),fill=(140,140,145),anchor='rm')
im=cap(im,"почти 13 тысяч"); out.append(("пуш",im))
# 3. виджет у головы
im=host(1.0); im=rr(im,(40,330,330,640),40,(22,22,26,235))
d=ImageDraw.Draw(im); d.text((76,380),"СВОИ ДЕНЬГИ",font=F(MV,28,'ExtraBold'),fill=WHITE,anchor='lm')
d.text((76,455),"77%",font=F(MV,80,'Black'),fill=YEL,anchor='lm')
for i,(hh,c) in enumerate(((90,YEL),(26,RED))): d.rounded_rectangle((76+i*52,610-hh,112+i*52,610),8,fill=c)
d.text((200,560),"$1 млн",font=F(MV,28,'SemiBold'),fill=(170,170,175),anchor='lm')
im=cap(im,"это твои же взносы"); out.append(("виджет",im))
# 4–5. инфографика
def info(age,own,mkt,title):
    im=blurred_bg(); im=avatar(im,W//2,250)
    d=ImageDraw.Draw(im); d.text((W/2,440),title,font=F(MV,56,'Black'),fill=WHITE,anchor='mm')
    d.text((110,545),"ДОХОДНОСТЬ",font=F(MV,40,'ExtraBold'),fill=WHITE,anchor='lm')
    im=segbar(im,420,525,1); d=ImageDraw.Draw(im); d.rounded_rectangle((945,527,1015,565),10,fill=YEL); d.text((980,546),"10%",font=F(MV,26,'ExtraBold'),fill=(20,20,20),anchor='mm')
    for k,(lab,val,sel) in enumerate((("СВОИ",own,False),("РЫНОК",mkt,True))):
        x0=130+k*440; im=rr(im,(x0,700,x0+380,1300),36,(28,28,32,215),outline=YEL if sel else (255,255,255,60),width=4 if sel else 2)
        n=max(1,round(val/1e6*11)); st=stack(n); im.alpha_composite(st,(x0+75,1260-st.height))
        d=ImageDraw.Draw(im); d.text((x0+190,650),f"${val:,.0f}".replace(","," "),font=F(MV,50,'Black'),fill=YEL if sel else WHITE,anchor='mm')
        d.text((x0+190,1345),lab,font=F(MV,40,'ExtraBold'),fill=YEL if sel else (200,200,200),anchor='mm')
    d.rounded_rectangle((600,1385,980,1440),14,fill=YEL); d.text((790,1412),"СЛОЖНЫЙ ПРОЦЕНТ",font=F(MV,30,'ExtraBold'),fill=(20,20,20),anchor='mm')
    d.text((W/2,1530),"ИТОГО ",font=F(MV,60,'Black'),fill=WHITE,anchor='rm'); d.text((W/2,1530),"$1 000 000",font=F(MV,60,'Black'),fill=YEL,anchor='lm')
    return im
im=info(60,774823,225177,"СТАРТ В 60 ЛЕТ"); im=txt(im,(W/2,1660),"рынок добавит всего 225",F(MV,52,'Bold'),WHITE); out.append(("инфографика 60",im))
im=info(20,51514,948486,"СТАРТ В 20 ЛЕТ"); im=txt(im,(W/2,1660),"остальное сделает сложный процент",F(MV,46,'Bold'),WHITE); out.append(("инфографика 20",im))
# 6. притча
il=Image.open(R+'samples/royal/vanya_linetsky/il1_parable_coins.jpg').convert('RGB').resize((W,int(W*2752/1536)),Image.LANCZOS)
im=il.crop((0,(il.height-H)//2,W,(il.height-H)//2+H)).convert('RGBA'); d=ImageDraw.Draw(im)
d.text((W/2,250),"С Т А Р Т   В   6 0   И   В   2 0",font=F(MV,34,'SemiBold'),fill=(70,70,70),anchor='mm')
d.text((W/2,360),"$12 914  vs  $95",font=F(OS,110,'Bold'),fill=RED,anchor='mm')
d.text((W/2,470),"в месяц до одного миллиона",font=F(MV,34,'SemiBold'),fill=(90,90,90),anchor='mm')
im=cap(im,"разница в 136 раз",y=1815); out.append(("притча",im))
# 7. сплит: ведущий сверху, иллюстрация снизу
top=host(1.15,cy=0.30).crop((0,180,W,180+H//2)); bot=il.crop((0,il.height//2-60,W,il.height//2-60+H//2)).convert('RGBA')
im=Image.new('RGBA',(W,H)); im.paste(top,(0,0)); im.paste(bot,(0,H//2)); im=cap(im,"время работает на тебя",y=1850); out.append(("сплит",im))
tw,th=300,533; sheet=Image.new('RGB',(len(out)*(tw+12)+12,th+80),(22,22,22)); d=ImageDraw.Draw(sheet)
for k,(n,im) in enumerate(out):
    im.convert('RGB').save(f'/tmp/lin_{k}.jpg',quality=90)
    sheet.paste(im.convert('RGB').resize((tw,th),Image.LANCZOS),(12+k*(tw+12),68)); d.text((12+k*(tw+12)+tw/2,36),n,font=F(MV,28,'Bold'),fill=WHITE,anchor='mm')
sheet.save('/tmp/vanya_linetsky_style.jpg',quality=90); print('ok')
