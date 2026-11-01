NO, SLUG = 6, "dollar-gold"
TITLE = "Почему весь мир считает в долларах"
HITS = ["тридцать пять долларов", "Пятнадцатого августа"]
COVER = dict(lines=[("КАК ДОЛЛАР", "white", 110), ("ОТВЯЗАЛИ", "yellow", 150), ("ОТ ЗОЛОТА?", "yellow", 140)],
             props=[("gold_bars", {}, .9, 260, 1300, -4), ("money_bundle", {"col": (196, 214, 176), "ink": (30, 70, 44), "band": "$10 000", "unit": "ДОЛЛАРОВ", "year": "USA", "mono": "$"}, .8, 850, 1200, 6)],
             pose="point_b", box="15 АВГУСТА 1971")
USD = {"col": (196, 214, 176), "ink": (30, 70, 44), "band": "$10 000", "unit": "ДОЛЛАРОВ", "year": "USA", "mono": "$"}
LINES = [
 dict(spk="B", text="Почему весь мир до сих пор считает в долларах?", a="crossed", b="think", icon=[("prop", "money_bundle", USD, 1.1)]),
 dict(spk="A", text="Всё началось в июле тысяча девятьсот сорок четвёртого. В американском отеле собрались семьсот тридцать делегатов из сорока четырёх стран.", a="point", b="think",
      icon=[("prop", "calendar_page", {"day": "1", "month": "ИЮЛЯ", "year": "1944", "top": "СУББОТА"}, .8)],
      beats=[dict(at="семьсот тридцать", icon=[("label", "730 делегатов", "ink", 100, 330), ("label", "44 страны", "ink", 100, 470, dict(at="сорока четырёх"))])]),
 dict(spk="B", text="Война же ещё шла!", shot="closeB", b="surprised", icon=[("label", "1944", "red", 220)]),
 dict(spk="A", text="Да. И договорились: все валюты привязаны к доллару. А доллар — к золоту. Тридцать пять долларов за унцию.", a="think", b="think_2",
      icon=[("prop", "money_bundle", USD, .9)], beats=[dict(at="А доллар к золоту", icon=[("prop", "gold_bars", {}, .9), ("label", "$35 = 1 унция", "gold", 100, 640, dict(at="Тридцать пять"))])]),
 dict(spk="B", text="То есть доллар — это как расписка на золото?", b="point", icon=[("prop", "cheque", {"payee": "ПРЕДЪЯВИТЕЛЮ", "amount": "1 OZ GOLD", "words": "ONE OUNCE OF GOLD"}, .9)]),
 dict(spk="A", text="Именно. Но доллары можно напечатать, а золото — нет. Долларов становилось всё больше.", a="thumbs", b="think",
      icon=[("prop", "printing_press", {}, .9)], beats=[dict(at="Долларов становилось", icon=[("chart", "up", "green", "долларов всё больше")])]),
 dict(spk="B", text="И кто-то это заметил?", b="think_2", icon=[("label", "кто заметил?", "ink", 110)]),
 dict(spk="A", text="Франция. Де Голль заявил, что будет менять доллары на золото. За ним потянулись другие.", a="whisper", b="surprised_2",
      icon=[("prop", "money_bundle", USD, .7, 300, 420), ("prop", "gold_bars", {}, .7, 790, 420, 0, dict(delay=.8))]),
 dict(spk="B", text="И золото кончилось?", shot="closeB", b="surprised", icon=[("prop", "vault", {}, .9)]),
 dict(spk="A", text="Почти. Пятнадцатого августа тысяча девятьсот семьдесят первого Никсон объявил: золота за доллары больше не будет.", a="angry", b="sad",
      icon=[("prop", "calendar_page", {"day": "15", "month": "АВГУСТА", "year": "1971", "top": "ВОСКРЕСЕНЬЕ"}, .8), ("stamp", "ЗОЛОТА НЕТ", "red", 560, 440, -10, 1.3, dict(at="больше не будет"))]),
 dict(spk="B", text="И доллар рухнул?", b="shrug", icon=[("chart", "down", "red")]),
 dict(spk="A", text="Нет. Им просто продолжили пользоваться. Доллар держится не на золоте, а на доверии.", a="crossed_b", b="think",
      icon=[("prop", "money_bundle", USD, 1.0), ("label", "держится на доверии", "ink", 70, 660, dict(at="на доверии"))]),
 dict(spk="B", text="А ты бы хранил сбережения в долларах или в золоте? Пиши в комментариях.", a="laugh", b="point",
      icon=[("prop", "money_bundle", USD, .7, 300, 420), ("label", "или", "ink", 70, 420), ("prop", "gold_bars", {}, .7, 790, 420)]),
]
