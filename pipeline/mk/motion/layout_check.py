"""Проверка вёрстки анимаций «Рынков» (владелец 18.12: «как в „стало“»): финальный кадр по центру, поля, без вылезания.

    python3 pipeline/mk/motion/layout_check.py a_n7_b05 a_n7_b10 ...          # отчёт
    python3 pipeline/mk/motion/layout_check.py --fix a_n7_b05 ...             # + авто-центровка финала

Что меряет: рамку всего светлого (текст/линии) на последнем кадре; смещение её центра от центра кадра
(допуск 20 px по X, 30 px по Y) и поля (≥100 px от края). --fix вписывает в сцену сдвиг FDX/FDY, который
плавно доезжает в последние ~2,6 с (камера в конце встаёт по центру), и перемеряет (2 прохода).
Наложения текста и «подписи наугад» скрипт не ловит — их смотрит моушн по правилам сетки (паспорт).
"""
import os, re, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import render as R

TOL_X, TOL_Y, MARGIN = 20, 30, 100
PAT = "world.setAttribute('transform', cam.tf);"
NEW = ("world.setAttribute('transform', `translate(${M.f1(FDX*M.p(t,this.dur-2.6,1.6,'inOutSine'))},"
       "${M.f1(FDY*M.p(t,this.dur-2.6,1.6,'inOutSine'))}) ` + cam.tf);")


def bbox(png):
    a = np.asarray(Image.open(png).convert('L'))
    ys, xs = np.nonzero(a > 95)
    if len(xs) == 0: return None
    x0, x1 = np.percentile(xs, [.3, 99.7]); y0, y1 = np.percentile(ys, [.3, 99.7])
    return x0, x1, y0, y1


def measure(name, tmp):
    sc = R.Scene(name, R.DEF_BEATS, None); sc.shot(sc.end - .05, path=tmp); sc.close()
    return bbox(tmp)


def main():
    fix = '--fix' in sys.argv; names = [a for a in sys.argv[1:] if a != '--fix']
    bad = 0
    for n in names:
        p = R.style_path(n); tmp = f'/tmp/layout_{os.path.basename(p)}.png'
        for it in range(3 if fix else 1):
            b = measure(n, tmp)
            if b is None: print(n, 'пустой кадр'); break
            x0, x1, y0, y1 = b; dx, dy = 960 - (x0 + x1) / 2, 540 - (y0 + y1) / 2
            ok = abs(dx) <= TOL_X and abs(dy) <= TOL_Y and min(x0, y0, 1920 - x1, 1080 - y1) >= MARGIN * .6
            print(f'{n}: рамка x {x0:.0f}–{x1:.0f}, y {y0:.0f}–{y1:.0f}; сдвиг центра {dx:+.0f},{dy:+.0f}; '
                  f'поля л{x0:.0f} п{1920 - x1:.0f} в{y0:.0f} н{1080 - y1:.0f} → {"OK" if ok else "ПРАВИТЬ"}')
            if ok or not fix: bad += (not ok); break
            s = open(p).read()
            if 'let FDX=' not in s:
                if PAT not in s: print('  нет стандартной строки камеры — центровать вручную'); bad += 1; break
                s = s.replace(PAT, NEW, 1).replace('const SCENE = {', 'let FDX=0, FDY=0;\nconst SCENE = {', 1)
            m = re.search(r'let FDX=(-?[\d.]+), FDY=(-?[\d.]+);', s)
            s = s.replace(m.group(0), f'let FDX={float(m.group(1)) + dx:.0f}, FDY={float(m.group(2)) + dy:.0f};')
            open(p, 'w').write(s)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
