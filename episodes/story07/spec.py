NO, SLUG = 7, "messi-ronaldo-tax"
TITLE = "Как Месси и Роналду откупились от тюрьмы"
HITS = ["Двадцать один месяц", "девятнадцати миллионов"]
COVER = dict(lines=[("МЕССИ И РОНАЛДУ", "white", 96), ("ПРЯТАЛИ", "yellow", 160), ("МИЛЛИОНЫ?", "yellow", 140)],
             props=[("football", {}, .8, 260, 1250, -6), ("gavel", {}, .9, 850, 1250, 6)], pose="point_b", box="И ОТКУПИЛИСЬ ОТ ТЮРЬМЫ")
LINES = [
 dict(spk="B", text="Правда, что Месси и Роналду прятали миллионы от налоговой?", a="crossed", b="think", icon=[("prop", "football", {}, 1.0)]),
 dict(spk="A", text="Правда. Обоих осудили в Испании.", a="point", b="surprised", icon=[("prop", "gavel", {}, 1.2)]),
 dict(spk="B", text="За что именно?", b="shrug", icon=[("label", "за что?", "ink", 140)]),
 dict(spk="A", text="За доходы от прав на изображение. Это деньги за рекламу с их лицом.", a="think", b="think",
      icon=[("prop", "magazine_cover", {"headline": ("ЛИЦО", "БРЕНДА"), "kicker": "РЕКЛАМА", "issue": "2009"}, .8)]),
 dict(spk="B", text="И куда они их прятали?", b="think_2", icon=[("label", "куда?", "ink", 160)]),
 dict(spk="A", text="Месси с отцом — через компании в Белизе, Уругвае и Швейцарии. Испания недополучила четыре целых одну десятую миллиона евро.", a="whisper", b="think",
      icon=[("prop", "map_pin", {"label": "БЕЛИЗ"}, .55, 220, 420), ("prop", "map_pin", {"label": "УРУГВАЙ"}, .55, 540, 420, 0, dict(at="Уругвае")), ("prop", "map_pin", {"label": "ШВЕЙЦАРИЯ"}, .55, 860, 420, 0, dict(at="Швейцарии"))],
      beats=[dict(at="Испания недополучила", icon=[("label", "€4 100 000", "red", 130, 330), ("label", "недоплатили налогов", "ink", 56, 460)])]),
 dict(spk="B", text="И что ему дали?", b="point", icon=[("prop", "gavel", {}, 1.0)]),
 dict(spk="A", text="Двадцать один месяц тюрьмы.", shot="closeA", a="angry", icon=[("label", "21 месяц", "red", 180, 400)]),
 dict(spk="B", text="Месси сидел в тюрьме?!", shot="closeB", b="surprised", icon=[("prop", "padlock", {}, .9)]),
 dict(spk="A", text="Нет. В Испании первый срок до двух лет можно не отбывать. Месси заменил его штрафом — четыреста евро за каждый день.", a="hips", b="think",
      icon=[("label", "до 2 лет — условно", "ink", 80)], beats=[dict(at="четыреста евро", icon=[("label", "€400", "green", 200, 360), ("label", "за каждый день", "ink", 70, 500)])]),
 dict(spk="B", text="А Роналду?", b="think_2", icon=[("prop", "football", {}, .9)]),
 dict(spk="A", text="Его обвиняли в сокрытии четырнадцати миллионов семисот тысяч евро. Он признал вину и согласился заплатить около девятнадцати миллионов.", a="think", b="surprised_2",
      icon=[("label", "€14 700 000", "red", 130, 330), ("label", "скрыто", "ink", 60, 450)],
      beats=[dict(at="согласился заплатить", icon=[("label", "≈ €19 000 000", "green", 120, 330), ("label", "заплатил по сделке", "ink", 60, 450)])]),
 dict(spk="B", text="То есть от тюрьмы можно откупиться деньгами?", shot="closeB", b="facepalm", icon=[("prop", "money_sack", {"label": "ШТРАФ"}, .9)]),
 dict(spk="A", text="За первый раз — можно. Но в итоге они заплатили больше, чем пытались сэкономить.", a="crossed_b", b="think",
      icon=[("prop", "balance_scale", {"tilt": .3}, .9)]),
 dict(spk="B", text="Справедливо, что звёзды откупаются штрафом? Пиши в комментариях.", a="laugh", b="point", icon=[("prop", "balance_scale", {}, .9)]),
]
