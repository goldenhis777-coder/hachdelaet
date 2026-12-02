import sys, os
sys.path.insert(0, '/home/claude/hachdelaet')
from PIL import Image, ImageDraw, ImageFilter
from pipeline.vanya_mont.kit import W, H, F, text, rrect, marker, fit_font, zoom_img, col
from pipeline.vanya_mont import templates as T
host = Image.open('/tmp/host_end.png').convert('RGBA')
TG = (42, 171, 238)
def base():
    im = zoom_img(host, 1.0)
    sh = Image.new('L', (1, H)); [sh.putpixel((0, y), int(170 * max(0, (y / H - 0.35) / 0.65) ** 1.2)) for y in range(H)]
    im.alpha_composite(Image.merge('RGBA', [Image.new('L', (W, H), 0)] * 3 + [sh.resize((W, H))])); return im
face = Image.open('/home/claude/hachdelaet/samples/images/vanya_host/vertical.jpg').convert('RGB')
fw = face.width; face = face.crop((int(fw * .30), int(face.height * .17), int(fw * .70), int(face.height * .17) + int(fw * .40)))
def avatar(im, cx, cy, r):
    a = face.resize((2 * r, 2 * r)); m = Image.new('L', (2 * r * 3, 2 * r * 3), 0); ImageDraw.Draw(m).ellipse((0, 0, 6 * r, 6 * r), fill=255)
    a.putalpha(m.resize((2 * r, 2 * r), Image.LANCZOS)); im.alpha_composite(a.convert('RGBA'), (cx - r, cy - r))
def two(im, l1, l2, y, size=92):
    f1 = fit_font('cond', 'Bold', l1, size, 980); f2 = fit_font('cond', 'Bold', l2, size, 980)
    im = text(im, (W / 2, y), l1, f1, 'white', shadow=14, sa=220); return text(im, (W / 2, y + f1.size * 1.05), l2, f2, 'yellow', shadow=14, sa=220)
def arrow_up(im, x, y):
    d = ImageDraw.Draw(im); d.polygon([(x, y), (x - 34, y + 46), (x - 12, y + 46), (x - 12, y + 100), (x + 12, y + 100), (x + 12, y + 46), (x + 34, y + 46)], fill=col('yellow'))
    return im

# 1 — кодовое слово (как у Боша): коммент → бот присылает ссылку в ТГ
im = base(); im = two(im, 'НАПИШИ В КОММЕНТАХ', '«МИЛЛИОН»', 0.56 * H)
x0, y0 = 70, int(0.70 * H); rrect(im, (x0, y0, W - 70, y0 + 170), 40, fill=(250, 250, 250, 245), shadow=18)
ImageDraw.Draw(im).ellipse((x0 + 34, y0 + 45, x0 + 114, y0 + 125), fill=(200, 200, 205))
im = text(im, (x0 + 145, y0 + 62), 'ты · сейчас', F('main', 30, 'SemiBold'), (120, 120, 125), 'lm')
im = text(im, (x0 + 145, y0 + 115), 'МИЛЛИОН', F('main', 54, 'Black'), 'ink', 'lm')
im = text(im, (W / 2, y0 + 250), 'пришлю калькулятор и ссылку на мой ТГ', F('main', 38, 'Bold'), 'white', shadow=8)
im.convert('RGB').save('/tmp/tg_1.jpg', quality=92)

# 2 — подарок в ТГ, ссылка в шапке профиля
im = base(); im = two(im, 'КАЛЬКУЛЯТОР «МИЛЛИОН»', 'ЗАБИРАЙ В ТЕЛЕГРАМЕ', 0.53 * H, 86)
x0, y0 = 90, int(0.68 * H); rrect(im, (x0, y0, W - 90, y0 + 210), 44, fill=(250, 250, 250, 248), shadow=18)
avatar(im, x0 + 100, y0 + 105, 66)
im = text(im, (x0 + 195, y0 + 72), 'Дядя Ваня', F('main', 46, 'ExtraBold'), 'ink', 'lm')
im = text(im, (x0 + 195, y0 + 125), 'деньги и крипта · канал', F('main', 30, 'SemiBold'), (120, 120, 125), 'lm')
rrect(im, (x0 + 195, y0 + 150, x0 + 470, y0 + 190), 20, fill=TG); im = text(im, (x0 + 332, y0 + 170), 'ПОДПИСАТЬСЯ', F('main', 24, 'ExtraBold'), 'white')
im = arrow_up(im, W / 2 - 370, int(0.835 * H)); im = text(im, (W / 2 + 40, int(0.84 * H) + 55), 'ССЫЛКА В ШАПКЕ ПРОФИЛЯ', F('main', 46, 'Black'), 'yellow', shadow=10)
im.convert('RGB').save('/tmp/tg_2.jpg', quality=92)

# 3 — продолжение в ТГ: пост с замком, кнопка + курсор
im = base(); im = two(im, 'КУДА ВЛОЖИТЬ ЭТИ $95?', 'РАЗОБРАЛ В ТЕЛЕГРАМЕ', 0.47 * H, 80)
x0, y0 = 80, int(0.59 * H); rrect(im, (x0, y0, W - 80, y0 + 470), 40, fill=(250, 250, 250, 248), shadow=18)
avatar(im, x0 + 70, y0 + 70, 40); im = text(im, (x0 + 130, y0 + 70), 'Дядя Ваня', F('main', 38, 'ExtraBold'), 'ink', 'lm')
im = text(im, (x0 + 40, y0 + 160), 'Куда вкладывать $95 в месяц:', F('main', 40, 'ExtraBold'), 'ink', 'lm')
lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
for k, w in enumerate((820, 760, 840, 600)): d.rounded_rectangle((x0 + 40, y0 + 215 + k * 48, x0 + 40 + w, y0 + 245 + k * 48), 12, fill=(150, 150, 155))
im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(6)))
rrect(im, (W / 2 - 46, y0 + 230, W / 2 + 46, y0 + 322), 22, fill=(30, 30, 34)); im = text(im, (W / 2, y0 + 276), '🔒' if False else 'ТГ', F('main', 34, 'Black'), 'yellow')
rrect(im, (x0 + 40, y0 + 380, W - x0 - 40, y0 + 446), 22, fill=TG); im = text(im, (W / 2, y0 + 413), 'ЧИТАТЬ ПОЛНОСТЬЮ', F('main', 34, 'ExtraBold'), 'white')
cx, cy = W / 2 + 200, y0 + 425; ImageDraw.Draw(im).polygon([(cx, cy), (cx, cy + 62), (cx + 16, cy + 47), (cx + 28, cy + 74), (cx + 40, cy + 68), (cx + 28, cy + 42), (cx + 48, cy + 42)], fill=(20, 20, 20), outline=(255, 255, 255), width=3)
im = text(im, (W / 2, int(0.875 * H)), 'ССЫЛКА В ШАПКЕ ПРОФИЛЯ', F('main', 46, 'Black'), 'yellow', shadow=10)
im.convert('RGB').save('/tmp/tg_3.jpg', quality=92)

S = Image.new('RGB', (3 * 540 + 40, 960 + 90), (16, 16, 18)); dd = ImageDraw.Draw(S)
labs = ['1 · кодовое слово в комментах', '2 · подарок в ТГ, ссылка в шапке', '3 · продолжение в ТГ']
for i in range(3):
    S.paste(Image.open(f'/tmp/tg_{i+1}.jpg').resize((540, 960)), (10 + i * 550, 80))
    S = text(S.convert('RGBA'), (10 + i * 550 + 270, 42), labs[i], F('main', 30, 'ExtraBold'), 'white').convert('RGB')
S.save('/home/claude/out/vanya_tg_final_varianty.jpg', quality=90); print('ok')
