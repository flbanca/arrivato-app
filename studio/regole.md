# Regole dello studio social

Valgono per ogni post, storia e reel di arrivaTO. `render.py` controlla da solo quelle segnate con (c).

## Testi
- Al massimo 5 hashtag nella didascalia. (c)
- «Oggi», non «Stasera», quando la fonte non dà l'ora. (c: «stasera» è rifiutato se manca `ora_da_fonte`)
- Le date degli eventi vengono solo dalla fonte primaria e si ricontrollano il giorno prima (`check_before`).
- Niente emoji, né nell'immagine né nella didascalia. (c)
- Italiano parlato, frasi intere con soggetto e verbo. Niente frasi tronche da tabella.
- Mai nomi di enti o aziende come se fossero nostri. Mai «QUINDO SRL». (c)

## Grafica
- La griglia alterna scuro e chiaro: scuro per la città, chiaro per l'app.
- Città: modello `cinema` (Instrument Serif + Archivo). Consigli dell'app: modello `consigli`.
- La firma delle storie sta a 190 px dal fondo, la riga del credito a 140 px.
- «App non ufficiale» su ogni grafica che mostra dati. Niente loghi o colori GTT.
- Al massimo 5 linee per fermata o per voce. (c)
- Foto solo con licenza libera e credito sull'immagine. (c: `foto` senza `credito` è rifiutato)

## Formati
- Post 1080×1350, storia 1080×1920, reel 1080×1920 a 30 fps.
- Le immagini finite vanno in `social/img/` e in coda con `social/posts.json`.
