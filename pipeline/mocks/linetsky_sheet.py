from PIL import Image, ImageDraw, ImageFont
import sys
D="/tmp/claude-tool-results/16ba151c-e427-5a9c-a5f9-d8cad26c71cc/mcp-remote-devices-blob-"
items=[
("1796230154227-1rpvzy-6a923937","Год на жёлтой ленте"),
("1796230159848-7xweow-211eced4","Карточка-счётчик + вырезанное фото"),
("1796230317799-ax4qwx-c9ab31f8","Живой график + кнопка + слово"),
("1796230323233-3yaa3i-2d5affbe","Зачёркнутая цифра → большая"),
("1796230362575-8bw4z5-7cd4305b","Хук: буквы влетают"),
("1796230355502-6truxb-5b4d1ca5","Мини-виджет у плеча"),
("1796230373254-e1hh5s-7ff56757","Ведущий сбоку + карточка"),
("1796230381175-4a2r7j-5c83f5e6","Столбики «было/стало»"),
("1796230387975-bjyb6b-7b44d4df","Ярлыки-стикеры списком"),
("1796230431162-jivs49-3f22433d","Две карточки ×17 на размытом фоне"),
("1796230443899-p0v450-c88d19c8","Сцена-счётчик + фигурка"),
("1796230454614-zcfjhh-35a6d6a5","Поле ввода + курсор"),
("1796230474918-uv5d87-bfcfbe6e","Цифра за головой, 2 строки"),
("1796230484331-x7e27t-47727bbb","Светлый экран: варианты, лишние зачёркнуты"),
("1796230498888-twatbb-7a25027e","Светлый график по возрасту"),
("1796230509813-1h5n6k-f36f97c6","Жёлтая кривая капитала"),
("1796230541749-jot1mj-dcedd6ee","Притча: кино-полоса"),
("1796230550936-4twbr4-21e7340a","Притча: другая сцена"),
]
W,H=246,437  # crop target per cell
cols=6; rows=(len(items)+cols-1)//cols
pad=14; lab=58
sheet=Image.new("RGB",(cols*(W+pad)+pad, rows*(H+lab+pad)+pad+70),(18,18,20))
d=ImageDraw.Draw(sheet)
fb="/home/claude/hachdelaet/assets/fonts/Montserrat-VF.ttf"
f=ImageFont.truetype(fb,22); f.set_variation_by_name("Bold")
ft=ImageFont.truetype(fb,34); ft.set_variation_by_name("ExtraBold")
d.text((pad,18),"Алексей Линецкий — приёмы монтажа (кадры из 5 рилс)",font=ft,fill=(245,245,245))
for i,(k,t) in enumerate(items):
    im=Image.open(D+k+".png").convert("RGB")
    # drop dark page strip on the right: video is 9:16 inside
    w,h=im.size; vw=int(h*9/16); im=im.crop((0,0,min(w,vw),h))
    im=im.resize((W,H),Image.LANCZOS)
    r,c=divmod(i,cols)
    x=pad+c*(W+pad); y=70+pad+r*(H+lab+pad)
    sheet.paste(im,(x,y))
    n=str(i+1)
    d.rounded_rectangle((x+6,y+6,x+48,y+44),8,fill=(255,214,0))
    d.text((x+27,y+25),n,font=f,fill=(0,0,0),anchor="mm")
    # wrap label
    words=t.split(); lines=[""]
    for wd in words:
        s=(lines[-1]+" "+wd).strip()
        if d.textlength(s,font=f)>W: lines.append(wd)
        else: lines[-1]=s
    for j,l in enumerate(lines[:2]):
        d.text((x,y+H+6+j*26),l,font=f,fill=(230,230,230))
sheet.save("/home/claude/out/linetsky_priemy.jpg",quality=88)
print(sheet.size)
