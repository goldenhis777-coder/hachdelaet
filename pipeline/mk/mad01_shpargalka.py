import sys; sys.path.insert(0,"pipeline/mk"); sys.path.insert(0,"pipeline")
import brand_mock as B
from brand_mock import W,H,F,INK,GREY
from PIL import ImageDraw
import importlib
ep=importlib.import_module("ep_v2")
RED=(225,29,46); YEL=(255,221,0)
im=B.background("МЭД").convert("RGBA"); d=ImageDraw.Draw(im)
d.text((W/2,68),"КРИПТА В РОССИИ: 4 ДАТЫ",font=F(74,900),fill=INK,anchor="mm")
d.text((W/2,128),"шпаргалка Мэда · данные на 28.11.2026",font=F(32,700),fill=GREY,anchor="mm")
rows=[("01.09.2026","уже в силе","Закон 282-ФЗ: крипта — имущество. Покупать — только через посредников из реестра ЦБ","shield"),
      ("01.12.2026","план","Сбер открывает покупку всем: тест для неквалов, лимит 300 000 ₽ в год, на свой кошелёк — нельзя","wallet"),
      ("01.03.2027","","ФСБ получает данные клиентов российских площадок: паспорт, ИНН, кошельки, история, IP","zoom"),
      ("01.07.2027","","Конец P2P между физлицами — ответ Центробанка","lock")]
y=165
for date,tag,txt,ic in rows:
    B.card(im,(90,y,1830,y+162),radius=28); d=ImageDraw.Draw(im)
    B.put(im,ep.icon_img(ic,110),175,y+81)
    d.text((260,y+42),date,font=F(50,900),fill=RED if date=="01.07.2027" else INK,anchor="lm")
    if tag:
        dw=d.textlength(date,font=F(50,900)); x=260+dw+24; tw=d.textlength(tag,font=F(28,800))
        d.rounded_rectangle((x,y+22,x+tw+28,y+62),12,fill=YEL if tag=="план" else (214,242,222)); d.text((x+14,y+42),tag,font=F(28,800),fill=INK,anchor="lm")
    words=txt.split(); lines=[""]
    for w_ in words:
        t=(lines[-1]+" "+w_).strip()
        if d.textlength(t,font=F(32,700))>1530: lines.append(w_)
        else: lines[-1]=t
    for k,l in enumerate(lines[:2]): d.text((260,y+94+k*40),l,font=F(32,700),fill=INK,anchor="lm")
    y+=174
B.card(im,(90,y+4,1830,y+160),radius=28,fill=(255,248,204)); d=ImageDraw.Draw(im)
d.text((130,y+48),"Что сделать уже сейчас:",font=F(40,900),fill=INK,anchor="lm")
d.text((130,y+108),"1) выгрузи историю сделок   2) не держи всё на одной бирже   3) читай письма бирж",font=F(36,700),fill=INK,anchor="lm")
d.text((W/2,1052),"Не инвестиционная рекомендация и не юридическая консультация · Мэд Инвестор",font=F(26,600),fill=GREY,anchor="mm")
im.convert("RGB").save("/home/claude/w_mk/mad01/tg_shpargalka.png"); print(y+160)
