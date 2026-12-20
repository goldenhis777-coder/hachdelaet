"""Анимации «Рынков» №8 (законы о недвижимости): 3D-иконки Fluent (lib/n7.js) + столбики/планки (lib/n8.js).
    python3 pipeline/mk/motion/build_n8.py [b07 b10 ...] [--stills]  → styles/a_n8_<id>.html + samples/anim/markets_n08/n8_<id>.mp4
Время сцены — от начала куска реплики (до ускорения 1.1×). Камера статична (владелец 19.12: без зума и наезда).
Сцена со start>0 — вставка внутрь реплики ведущего (seq в shots.json, тот же start)."""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, os.path.join(ROOT, "pipeline"))
EP = os.path.join(ROOT, "episodes/markets_n08"); OUT = os.path.join(ROOT, "samples/anim/markets_n08")

S = {}
# 8. «Делают это примерно раз в четыре года… пересчитали землю… в налог с первого января»
S["b07"] = (7, """
  N7.icon(world, 'spiral_calendar', 400, 440, 240, { t: W('раз') - .2 });
  N7.label(world, 'РАЗ В 4 ГОДА', 400, 680, { t: W('четыре'), size: 46 });
  N7.icon(world, 'house_with_garden', 960, 440, 260, { t: W('землю') - .2 });
  N7.label(world, 'ЗЕМЛЯ — 2026', 960, 680, { t: W('землю'), size: 46 });
  N7.arrow(world, 1110, 440, 1360, { t: W('Новая') - .1 });
  N7.icon(world, 'receipt', 1520, 440, 230, { t: W('налог') - .2 });
  N7.label(world, 'В НАЛОГ С 1.01.2027', 1520, 680, { t: W('первого') - .1, color: OR, size: 42 });
""")
# 11. «Есть и ограничитель… налог за год больше чем на десять процентов не вырастет»
S["b10"] = (10, """
  const yb = 820;
  N8.line(world, 420, yb, 1500, yb, { t: .1, color: CH, w: 6, dur: .4 });
  N7.label(world, 'КАДАСТР', 700, yb + 80, { t: W('кадастровая') - .3, size: 50 });
  N8.bar(world, 620, yb, 160, 520, { t: W('Сколько') - .1, dur: .9, color: CH, op: .9 });
  N7.label(world, 'НАЛОГ', 1220, yb + 80, { t: W('налог'), size: 50 });
  N8.bar(world, 1140, yb, 160, 210, { t: W('налог') + .1, dur: .6 });
  N8.line(world, 1060, yb - 230, 1380, yb - 230, { t: W('десять') - .1, color: OR, w: 10 });
  N7.label(world, '+10 % В ГОД', 1220, yb - 270, { t: W('десять'), color: OR, size: 56 });
""")
# 12. вставка на «бюджетное учреждение»: две дорожки оспаривания, на «суд» — весы
S["b11"] = (11, """
  const t0 = W('бюджетное') - .1;
  N7.icon(world, 'classical_building', 960, 250, 190, { t: t0 });
  N7.label(world, 'УЧРЕЖДЕНИЕ КАДАСТРОВОЙ ОЦЕНКИ', 960, 410, { t: t0 + .2, size: 44 });
  N7.card(world, 300, 500, 600, 110, 'ОШИБКА → ЗАЯВЛЕНИЕ', { t: W('ошибку') - .1, size: 42 });
  N7.card(world, 1020, 500, 600, 110, 'ДОРОГО → ОЦЕНЩИК', { t: W('дорого') - .1, size: 42 });
  N7.label(world, 'МЕСЯЦ · БЕСПЛАТНО', 600, 700, { t: W('месяц') - .1, color: OR, size: 44 });
  N7.label(world, 'ДЕСЯТКИ ТЫСЯЧ ₽', 1320, 700, { t: W('десятки') - .1, color: OR, size: 44 });
  N7.icon(world, 'balance_scale', 960, 860, 150, { t: W('Откажут') - .1 });
  N7.label(world, 'СУД', 1100, 880, { t: W('суд') - .15, size: 56, anchor: 'start' });
""")
# 14. «Налог берут с того, что записано… поправят… со ста тридцати. А ограничитель тут не работает»
S["b13"] = (13, """
  N7.icon(world, 'house', 700, 470, 300, { t: .1 });
  N7.label(world, '100 М²', 700, 760, { t: W('реестре') - .2, out: W('поправят') });
  N7.label(world, '130 М²', 700, 760, { t: W('поправят') + .05, color: OR, size: 64 });
  N7.icon(world, 'building_construction', 820, 330, 130, { t: W('поправят'), float: false });
  N7.label(world, '+10 % В ГОД', 1300, 470, { t: W('ограничитель') - .2, size: 60 });
  N8.cross(world, 1300, 450, 230, { t: W('работает') - .2 });
  N7.label(world, 'НЕ ДЕЙСТВУЕТ', 1300, 640, { t: W('работает'), color: OR, size: 52 });
""")
# 16. «Платят ей из того, что она найдёт. До половины дополнительного налога…»
S["b15"] = (15, """
  N7.icon(world, 'coin_rub', 520, 460, 260, { t: .1 });
  N7.label(world, 'ДОП. НАЛОГ', 520, 700, { t: .3 });
  N7.arrow(world, 690, 460, 1180, { t: W('До') - .1, bend: -40 });
  N7.label(world, 'ДО 50 %', 935, 360, { t: W('половины') - .1, color: OR, size: 64 });
  N7.icon(world, 'classical_building', 1380, 460, 240, { t: W('найдёт') - .3 });
  N7.label(world, 'РОСКАДАСТР', 1380, 700, { t: W('найдёт') - .1 });
  N7.label(world, 'ЗАКОН С ЛЕТА 2025', 960, 880, { t: W('закон') - .1, size: 50 });
""")
# 20. выписка на Госуслугах → амнистии
S["b19"] = (19, """
  const tA = W('Для') - .3;
  N7.icon(world, 'mobile_phone', 560, 430, 280, { t: .1, out: tA });
  N7.label(world, 'ВЫПИСКА ИЗ РЕЕСТРА', 560, 680, { t: W('выписку') - .1, out: tA, size: 48 });
  N7.icon(world, 'house_with_garden', 1360, 430, 260, { t: W('метры') - .2, out: tA });
  N7.label(world, 'МЕТРЫ И ПОСТРОЙКИ', 1360, 680, { t: W('метры'), out: tA, size: 48 });
  N7.icon(world, 'check_mark_button', 1460, 330, 110, { t: W('постройки'), out: tA, float: false, shadow: false });
  N7.card(world, 290, 380, 640, 130, 'ДАЧНАЯ АМНИСТИЯ', { t: W('дачная') - .1, size: 42, hiT: W('марта') });
  N7.label(world, 'ДО 1.03.2031', 610, 620, { t: W('марта') - .1, color: OR, size: 60 });
  N7.card(world, 990, 380, 640, 130, 'ГАРАЖНАЯ АМНИСТИЯ', { t: W('гаражная') - .1, size: 42, hiT: W('сентября') });
  N7.label(world, 'ДО 1.09.2031', 1310, 620, { t: W('сентября') - .1, color: OR, size: 60 });
""")
# 23. закон о платформенной экономике: площадка → налоговая только с согласия; объявление — мимо
S["b22"] = (22, """
  N7.icon(world, 'laptop', 480, 400, 240, { t: .1 });
  N7.label(world, 'ПЛОЩАДКА', 480, 620, { t: .3 });
  N7.label(world, 'ПРОДАВЦЫ ПО ДОГОВОРУ', 480, 700, { t: W('договору') - .1, size: 40 });
  N7.arrow(world, 640, 400, 1270, { t: W('передают') - .2 });
  N7.icon(world, 'classical_building', 1440, 400, 240, { t: W('передают') });
  N7.label(world, 'НАЛОГОВАЯ', 1440, 620, { t: W('передают') + .1 });
  N7.icon(world, 'locked', 955, 400, 120, { t: W('согласия') - .2, float: false });
  N7.label(world, 'ТОЛЬКО С СОГЛАСИЯ', 955, 300, { t: W('согласия'), color: OR, size: 44 });
  N7.icon(world, 'page_facing_up', 960, 840, 140, { t: W('объявление') - .1 });
  N7.label(world, 'ОБЪЯВЛЕНИЕ', 1060, 860, { t: W('объявление'), size: 44, anchor: 'start' });
  N7.mark(world, false, 900, 790, 80, { t: W('никуда') });
""")
# 28. вставка на «четыре процента»: налог с аренды за год
S["b27"] = (27, """
  const yb = 800, t0 = W('Там') - .1;
  N8.line(world, 460, yb, 1460, yb, { t: t0, color: CH, w: 6 });
  N7.label(world, 'АРЕНДА 40 000 ₽ / МЕС', 960, 190, { t: W('сорока') - .1, size: 50 });
  N8.bar(world, 560, yb, 220, 430, { t: W('тринадцати') - .1, dur: .7, color: CH, op: .85 });
  N7.label(world, '13 %', 670, yb + 80, { t: W('тринадцати') - .1, size: 52 });
  N7.label(world, '62 400 ₽', 670, yb - 460, { t: W('шестьдесят') - .1, size: 52 });
  N8.bar(world, 1140, yb, 220, 135, { t: W('четыре') - .1, dur: .6 });
  N7.label(world, 'САМОЗАНЯТОСТЬ 4 %', 1250, yb + 80, { t: W('четыре'), size: 44, color: OR });
  N7.label(world, '19 200 ₽', 1250, yb - 165, { t: W('девятнадцати') - .1, size: 52, color: OR });
""")
# 30. письмо Росфинмониторинга риелторам
S["b29"] = (29, """
  N7.icon(world, 'classical_building', 480, 430, 240, { t: W('Росфинмонито') - .6 });
  N7.label(world, 'РОСФИНМОНИТОРИНГ', 480, 670, { t: W('Росфинмонито') - .2, size: 48 });
  N7.icon(world, 'envelope', 960, 430, 200, { t: W('письмо') - .1 });
  N7.arrow(world, 640, 430, 830, { t: W('письмо') });
  N7.arrow(world, 1090, 430, 1280, { t: W('письмо') + .3 });
  N7.icon(world, 'busts_in_silhouette', 1440, 430, 230, { t: W('риелторам') - .1 });
  N7.label(world, 'РИЕЛТОРАМ', 1440, 670, { t: W('риелторам') });
  N7.label(world, 'СПИСОК ПРИЗНАКОВ', 960, 880, { t: W('список') - .1, color: OR, size: 58 });
""")
# 31. пять признаков подозрительной сделки (на весь кусок)
S["b30"] = (30, """
  const it = [['coin_rub', 'НАЛИЧНЫЕ', 'наличные', 420, 330], ['balance_scale', 'НЕ ПО РЫНКУ', 'Цена', 960, 330], ['bust_in_silhouette', 'ПЛАТИТ ЧУЖОЙ', 'покупателя', 1500, 330],
              ['houses', 'ПЕРЕПРОДАЖИ', 'Одну', 690, 700], ['magnifying_glass_tilted_left', 'НЕ ПО ДОХОДАМ', 'доходам', 1230, 700]];
  it.forEach(([ic, s, w, x, y]) => { N7.icon(world, ic, x, y, 190, { t: W(w) - .15 }); N7.label(world, s, x, y + 175, { t: W(w), size: 44 }); });
""")
# 37. вставка на «А если продавец думал…»: спасал квартиру от мошенников — само по себе не причина
S["b36"] = (36, """
  const t0 = W('продавец') - .2;
  N7.icon(world, 'man', 620, 430, 260, { t: t0 });
  N7.label(world, 'ПРОДАВЕЦ', 620, 680, { t: t0 + .2 });
  N7.icon(world, 'shield', 1300, 430, 240, { t: W('спасает') - .2 });
  N7.label(world, '«СПАСАЛ ОТ МОШЕННИКОВ»', 1300, 680, { t: W('мошенников') - .2, size: 44 });
  N7.label(world, 'НЕ ПРИЧИНА ОТМЕНЯТЬ', 960, 860, { t: W('причина') - .3, color: OR, size: 60 });
""")
# 38. «суд должен вернуть всё как было. Квартира — продавцу, деньги — покупателю»
S["b37"] = (37, """
  N7.icon(world, 'man', 380, 460, 220, { t: .1 });
  N7.label(world, 'ПРОДАВЕЦ', 380, 690, { t: .3 });
  N7.icon(world, 'woman', 1540, 460, 220, { t: .2 });
  N7.label(world, 'ПОКУПАТЕЛЬ', 1540, 690, { t: .4 });
  N7.icon(world, 'man_judge', 960, 300, 170, { t: W('суд') - .1 });
  const h = N7.icon(world, 'house', 1240, 560, 170, { t: W('Квартира') - .6, float: false });
  N7.fly(h, 1240, 560, 650, 560, { t: W('Квартира'), dur: .9, h: 80 });
  const c = N7.icon(world, 'coin_rub', 680, 760, 150, { t: W('деньги') - .6, float: false });
  N7.fly(c, 680, 760, 1250, 760, { t: W('деньги'), dur: .9, h: 80 });
""")
# 39. период охлаждения — отклонён
S["b38"] = (38, """
  N7.icon(world, 'spiral_calendar', 960, 400, 280, { t: W('Идею') - .2 });
  N7.label(world, 'ПЕРИОД ОХЛАЖДЕНИЯ', 960, 660, { t: W('охлаждения') - .2, size: 58 });
  N7.label(world, 'РЕГИСТРАЦИЯ ЧЕРЕЗ 7 ДНЕЙ', 960, 750, { t: W('неделю') - .2, size: 44 });
  N7.icon(world, 'stop_sign', 1240, 330, 150, { t: W('Госдума') - .1, float: false });
  N7.label(world, 'ОТКЛОНЁН', 960, 880, { t: W('отклонила') - .1, color: OR, size: 66 });
""")
# 40. вставка на «аккредитив»: деньги через аккредитив; на «отметку» — запрет без личного участия
S["b39"] = (39, """
  const t0 = W('аккредити') - .2, t1 = W('Вы') - .1;
  N7.icon(world, 'woman', 400, 430, 200, { t: t0, out: t1 });
  N7.label(world, 'ПОКУПАТЕЛЬ', 400, 640, { t: t0 + .1, out: t1, size: 44 });
  N7.icon(world, 'classical_building', 960, 430, 220, { t: t0 + .2, out: t1 });
  N7.label(world, 'АККРЕДИТИВ / НОТАРИУС', 960, 640, { t: t0 + .3, out: t1, size: 44, color: OR });
  N7.icon(world, 'man', 1520, 430, 200, { t: t0 + .4, out: t1 });
  N7.label(world, 'ПРОДАВЕЦ', 1520, 640, { t: t0 + .5, out: t1, size: 44 });
  N7.icon(world, 'mobile_phone', 760, 470, 300, { t: W('отметку') - .2 });
  N7.icon(world, 'locked', 1180, 400, 190, { t: W('лично') - .2 });
  N7.label(world, 'БЕЗ ЛИЧНОГО УЧАСТИЯ — НЕЛЬЗЯ', 960, 780, { t: W('регистрировали') - .3, size: 48 });
  N7.label(world, 'БЕСПЛАТНО', 960, 880, { t: W('Пошлины') - .1, color: OR, size: 56 });
""")
# 42. «Раньше семейная была под шесть процентов для всех. Теперь ставка зависит…»
S["b41"] = (41, """
  N7.card(world, 360, 330, 520, 150, 'БЫЛО: 6 % ВСЕМ', { t: .1, size: 50 });
  N8.cross(world, 620, 405, 230, { t: W('Теперь') - .1 });
  N7.card(world, 1040, 330, 520, 150, 'СТАЛО: ПО ДЕТЯМ', { t: W('Теперь'), size: 50, hiT: W('детей') });
  N7.icon(world, 'baby', 1180, 670, 150, { t: W('детей') - .1 });
  N7.icon(world, 'office_building', 1420, 670, 150, { t: W('живёте') - .2 });
  N7.label(world, 'И ПО РЕГИОНУ', 1300, 860, { t: W('живёте'), size: 46, color: OR });
""")
# 43. лесенка ставок по числу детей (на весь кусок)
S["b42"] = (42, """
  const xs = [380, 760, 1160, 1540], yb = 760;
  const rows = [['1 РЕБЁНОК', '10 %', '12 %', 'Один', 'двенадцать'], ['2 РЕБЁНКА', '8 %', '10 %', 'Двое', 'восемь'], ['3 РЕБЁНКА', '6 %', '8 %', 'Дальше', 'Дальше'], ['5 ДЕТЕЙ', '2 %', '4 %', 'пятеро', 'четыре']];
  const hs = [400, 320, 240, 80];
  N8.line(world, 220, yb, 1700, yb, { t: .05, color: CH, w: 6 });
  rows.forEach(([n, a, b, w1, w2], k) => {
    N8.bar(world, xs[k] - 70, yb, 140, hs[k], { t: W(w1) + .1, dur: .5 });
    N7.label(world, a, xs[k], yb - hs[k] - 30, { t: W(w1) + .3, size: 54, color: OR });
    N7.label(world, n, xs[k], yb + 70, { t: W(w1), size: 40 });
    N7.label(world, 'СТОЛИЦЫ ' + b, xs[k], yb + 140, { t: W(w2) - .1, size: 34 });
  });
""")
# 48. ипотечные каникулы при рождении ребёнка
S["b47"] = (47, """
  N7.icon(world, 'baby', 960, 290, 210, { t: W('родился') - .2 });
  N7.label(world, 'ВТОРОЙ РЕБЁНОК И ДАЛЬШЕ', 960, 470, { t: W('второй') - .1, size: 48 });
  const x0 = 360, y = 620, cw = 66;
  for (let k = 0; k < 18; k++) {
    const r = M.el('rect', { x: x0 + k * cw + 4, y, width: cw - 8, height: 70, rx: 10, fill: k < 6 ? OR : '#3a3b40' }, world);
    CK.life(r, W('Платежи') + k * .04, 1e9, .2);
  }
  N7.label(world, 'ДО 18 МЕСЯЦЕВ ПАУЗЫ', 960, 780, { t: W('полтора') - .1, size: 52, color: OR });
  N7.label(world, 'СПРАВКИ НЕ НУЖНЫ', 960, 880, { t: W('Справки') - .1, size: 48 });
""")
# 50. вставка на «Положить»: жилищный вклад
S["b49"] = (49, """
  const t0 = W('Положить') - .2;
  N7.icon(world, 'coin_rub', 960, 420, 260, { t: .1, out: t0 - .3 });
  N7.label(world, 'ПЕРВЫЙ ВЗНОС', 960, 660, { t: W('взнос') - .2, out: t0 - .3, size: 60 });
  N7.label(world, 'С ЯНВАРЯ — ЖИЛИЩНЫЕ ВКЛАДЫ', 960, 780, { t: W('жилищные') - .2, out: t0 - .3, size: 50, color: OR });
  N7.icon(world, 'locked', 960, 300, 210, { t: t0 });
  N7.label(world, 'ЖИЛИЩНЫЙ ВКЛАД', 960, 480, { t: t0 + .2, size: 54 });
  N7.card(world, 180, 560, 480, 120, 'ОТ 3 ЛЕТ', { t: W('три') - .1, size: 46 });
  N7.card(world, 720, 560, 480, 120, 'ДО 10 МЛН', { t: W('десяти') - .1, size: 46, hiT: W('десяти') + .2 });
  N7.card(world, 1260, 560, 480, 120, 'ТОЛЬКО НА ЖИЛЬЁ', { t: W('Тратить') - .1, size: 38 });
  N7.label(world, 'БАНК ОБЯЗАН ДАТЬ ИПОТЕКУ', 960, 840, { t: W('обязан') - .1, size: 52, color: OR });
""")
# 54. вставка на «в разных корзинах»: зарплата и продажа → общая шкала
S["b53"] = (53, """
  const t0 = W('продажа') - .2, ts = W('сложат') - .1;
  N7.card(world, 380, 300, 480, 130, 'ЗАРПЛАТА', { t: t0 + .3, size: 52 });
  N7.card(world, 1060, 300, 480, 130, 'ПРОДАЖА', { t: t0, size: 52 });
  N7.label(world, '13 / 15 %', 1300, 520, { t: W('тринадцать') - .1, size: 50, out: ts });
  N8.line(world, 860, 365, 1060, 365, { t: ts, color: OR, w: 10 });
  N7.label(world, 'ОБЩАЯ ШКАЛА', 960, 560, { t: ts + .3, size: 56 });
  const st = ['13', '15', '18', '20', '22 %'], yb = 900;
  st.forEach((s, k) => { N8.bar(world, 560 + k * 170, yb, 120, 60 + k * 45, { t: W('лесенке') - .2 + k * .12, dur: .4 });
    N7.label(world, s, 620 + k * 170, yb - 80 - k * 45, { t: W('лесенке') + k * .12, size: 40, color: k === 4 ? OR : CH }); });
""")
# 55. пример расчёта: короткие экраны по одной цифре
S["b54"] = (54, """
  const a = W('Квартиру') - .2, b = W('Налог') - .2, c = W('По') - .2;
  N7.icon(world, 'coin_rub', 960, 400, 220, { t: W('Зарплата') - .2, out: a });
  N7.label(world, 'ЗАРПЛАТА 100 000 ₽ / МЕС', 960, 640, { t: W('сто') - .1, out: a, size: 56 });
  N7.icon(world, 'house', 960, 380, 220, { t: a + .1, out: b });
  N7.label(world, 'КУПИЛИ — 10 МЛН', 960, 600, { t: W('десять') - .1, out: b, size: 56 });
  N7.label(world, 'ПРОДАЛИ — 15 МЛН', 960, 700, { t: W('продали') - .1, out: b, size: 56, color: OR });
  N7.label(world, 'НАЛОГ С РАЗНИЦЫ', 960, 420, { t: b + .1, out: c, size: 56 });
  N7.label(world, '5 МЛН', 960, 600, { t: W('пяти') - .1, out: c, size: 120, color: OR });
  N8.bar(world, 640, 780, 220, 230, { t: c + .2, color: '#55565c' });
  N7.label(world, 'СЕЙЧАС', 750, 860, { t: c + .2, size: 44 });
  N8.bar(world, 1060, 780, 220, 330, { t: W('выйдет') - .1 });
  N7.label(world, 'С 2027', 1170, 860, { t: W('выйдет'), size: 44, color: OR });
  N7.label(world, '+60 000 ₽', 1170, 400, { t: W('шестьдесят') - .1, size: 64, color: OR });
""")
# 57. год дохода — по дате денег
S["b56"] = (56, """
  N7.label(world, 'ГОД ДОХОДА — ПО ДЕНЬГАМ', 960, 220, { t: W('Год') - .1, size: 56 });
  N7.card(world, 380, 330, 500, 220, 'ДОГОВОР\\n28 ДЕКАБРЯ', { t: W('Подписали') - .1, size: 52 });
  N7.card(world, 1040, 330, 500, 220, 'ДЕНЬГИ\\n12 ЯНВАРЯ', { t: W('деньги', 1) - .2, size: 52, hiT: W('январе') - .1 });
  N7.label(world, 'НАЛОГ ПО НОВЫМ ПРАВИЛАМ', 960, 720, { t: W('налог') - .1, size: 50, color: OR });
""")
# 61. вставка на «двадцать восемь»: продажи новостроек
S["b60"] = (60, """
  const yb = 820, t0 = W('двадцать') - .3;
  N8.line(world, 460, yb, 1460, yb, { t: t0, color: CH, w: 6 });
  N7.label(world, 'ПРОДАЖИ НОВОСТРОЕК · ОКТЯБРЬ', 960, 190, { t: t0, size: 48 });
  N8.bar(world, 560, yb, 220, 480, { t: t0 + .1, color: '#55565c' });
  N7.label(world, '2025', 670, yb + 70, { t: t0 + .1, size: 44 });
  N8.bar(world, 820, yb, 220, 345, { t: W('восемь') - .1 });
  N7.label(world, '−28 %', 930, yb - 380, { t: W('восемь'), size: 60, color: OR });
  N7.label(world, 'РОССИЯ', 930, yb + 70, { t: W('восемь'), size: 44 });
  N8.bar(world, 1140, yb, 220, 260, { t: W('Москве') - .1 });
  N7.label(world, '−46 %', 1250, yb - 295, { t: W('вдвое') - .1, size: 60, color: OR });
  N7.label(world, 'МОСКВА', 1250, yb + 70, { t: W('Москве'), size: 44 });
""")

FIX = {}


def words(i):
    import lazy_ep as L
    out, beats, res = L.timeline(EP)
    p = next(q for q in out if q["i"] == i and q["v0"] is not None)
    ws = [{"w": w["word"], "t": round(w["start"] - p["v0"], 2)} for w in res["words"] if p["v0"] - 0.01 <= w["start"] < p["v1"]]
    return ws, round(p["dur"], 2)


HTML = """<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8"><title>A · n8_{sid}</title>
<link rel="stylesheet" href="../lib/base.css">
<style>#stage {{ background: radial-gradient(ellipse 80% 75% at 50% 45%, #1c1e22 0%, #131417 60%, #0d0e10 100%); }}</style>
<script src="../lib/motion.js"></script><script src="../lib/chalk.js"></script><script src="../lib/n3.js"></script><script src="../lib/n4.js"></script><script src="../lib/n5.js"></script><script src="../lib/n6.js"></script><script src="../lib/n7.js"></script><script src="../lib/n8.js"></script>
</head><body>
<div id="stage"><svg id="svg" viewBox="0 0 1920 1080" xmlns="http://www.w3.org/2000/svg"><g id="world"></g><g id="hud"></g></svg>
<div id="grain"></div><div id="vignette"></div></div>
<script>
const WORDS = {words};
const {{ CH, DIM, OR, RED, GRN, BG }} = CK, W = CK.wt, GR = N3.GR;
let world, hud;
const SCENE = {{
  dur: {dur},
  init() {{ ({{ world, hud }} = N6.setup());
{body}
  }},
  render(t) {{ N7.cam(world, t, this.dur, 1.0, 1.0, {fdx}, {fdy}); N7.all(t); }}   // владелец 19.12: без зума и наезда камеры
}};
</script>
</body></html>
"""


def build(sid, render=True):
    i, body = S[sid]; ws, dur = words(i)
    path = os.path.join(HERE, "styles", f"a_n8_{sid}.html")
    fdx, fdy = FIX.get(sid, (0, 0))
    open(path, "w", encoding="utf-8").write(HTML.format(sid=sid, words=json.dumps(ws, ensure_ascii=False), dur=dur, body=body, fdx=fdx, fdy=fdy))
    if render:
        os.makedirs(OUT, exist_ok=True)
        subprocess.run([sys.executable, os.path.join(HERE, "render.py"), path, "--crf", "16", "--out", os.path.join(OUT, f"n8_{sid}.mp4")], check=True)
    return path


def podpiska(render=True):
    """Плашка подписки (a_podpiska.html) со словами реплики 21 → n8_podpiska.mov (RGBA)."""
    ws, dur = words(20)
    src = open(os.path.join(HERE, "styles", "a_podpiska.html"), encoding="utf-8").read()
    import re
    src = re.sub(r"const WORDS = \[.*?\];", "const WORDS = " + json.dumps(ws, ensure_ascii=False) + ";", src, count=1, flags=re.S)
    src = re.sub(r"const SCENE = \{ dur: [0-9.]+,", f"const SCENE = {{ dur: {dur},", src, count=1)
    path = os.path.join(HERE, "styles", "a_n8_podpiska.html"); open(path, "w", encoding="utf-8").write(src)
    if render:
        os.makedirs(OUT, exist_ok=True)
        subprocess.run([sys.executable, os.path.join(HERE, "render.py"), path, "--alpha", "--out", os.path.join(OUT, "n8_podpiska.mov")], check=True)
    return path


if __name__ == "__main__":
    args = sys.argv[1:]; still = "--stills" in args; ids = [x for x in args if not x.startswith("--")] or list(S) + ["podpiska"]
    for sid in ids:
        if sid == "podpiska": podpiska(render=not still); continue
        p = build(sid, render=not still)
        if still:
            ws, dur = words(S[sid][0])
            subprocess.run([sys.executable, os.path.join(HERE, "render.py"), p, "--stills", f"{dur * 0.5:.2f},{dur - 0.3:.2f}",
                            "--outdir", "/tmp/n8st", "--prefix", sid], check=True)
