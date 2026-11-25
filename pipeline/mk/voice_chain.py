"""«Дикторская цепочка» обработки озвучки (вариант №2, одобрен владельцем 25.11.2026: «2 норм»).
Как у дикторов в Audition: срез гула, тепло, минус «бубнение», разборчивость, «воздух», де-эссер,
компрессор, лёгкие «ламповые» гармоники, лимитер, громкость под YouTube (−14 LUFS).
Используется в финальном сведении (markets_render --final) и для аудио ведущего в HeyGen."""

CHAIN = ("highpass=f=75,equalizer=f=120:t=q:w=1:g=1.5,equalizer=f=300:t=q:w=1:g=-2,equalizer=f=4000:t=q:w=1.2:g=2.5,"
         "highshelf=f=10000:g=3,deesser=i=0.4:m=0.5:f=0.5:s=o,"
         "acompressor=threshold=-22dB:ratio=3:attack=12:release=180:makeup=3:knee=4,"
         "aexciter=amount=1:drive=4:blend=0:freq=4000,alimiter=limit=0.89,loudnorm=I=-14:TP=-1:LRA=7")
