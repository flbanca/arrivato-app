# Regole dello studio social

Valgono per ogni post, storia e reel di arrivaTO. `render.py` controlla da solo quelle segnate con (c).

## Testi
- Al massimo 5 hashtag nella didascalia. (c)
- «Oggi», non «Stasera», quando la fonte non dà l'ora. (c: «stasera» è rifiutato se manca `ora_da_fonte`)
- Le date degli eventi vengono solo dalla fonte primaria e si ricontrollano il giorno prima (`check_before`).
- Niente emoji, né nell'immagine né nella didascalia. (c)
- Italiano parlato, frasi intere con soggetto e verbo. Niente frasi tronche da tabella.
- Mai nomi di enti o aziende come se fossero nostri. Mai «QUINDO SRL». (c)
- Deciso da Francesca il 2026-12-19: ogni post o reel che parla dell'app dice che è su App Store e Google Play, mai solo uno dei due. La chiusa standard è «App non ufficiale, gratis e senza pubblicità, su App Store e Google Play. Link in bio.». Le novità dicono «su iPhone e Android» quando la funzione c'è su tutte e due; se c'è solo su una, lo dicono chiaramente.

## Grafica
- La griglia alterna scuro e chiaro: scuro per la città, chiaro per l'app.
- Gli elenchi di cose da fare (weekend, mostre, gite in tram) sono chiari; un singolo evento è scuro.
- Città: modello `cinema` (Instrument Serif + Archivo). Consigli dell'app: modello `consigli`.
- Novità dell'app: modello `novita` (post e storia, fondo chiaro). Mostra sempre una schermata vera (iPhone o Android), scattata nel simulatore degli agenti con dati veri, salvata in `studio/schermate/`. Se la schermata contiene un esempio (per esempio una proposta d'abitudine finta), la didascalia lo dice. `schermata_fino` taglia quello che il giorno del post sarebbe già passato.
- Gita in tram della domenica: `archivio/gita.html`, sei slide chiare 1080×1350 (copertina, quattro tappe, «Guarda quando passa»). Si cambiano i testi delle sezioni e si scatta ogni slide con Chrome headless aprendo `gita.html#1` … `#6`. Orari e frequenze solo dal GTFS GTT confrontato con i passaggi veri registrati, mai solo da MaTO.
- La firma delle storie sta a 190 px dal fondo, la riga del credito a 140 px.
- «App non ufficiale» su ogni grafica che mostra dati. Niente loghi o colori GTT.
- Al massimo 5 linee per fermata o per voce. (c)
- Foto solo con licenza libera e credito sull'immagine. (c: `foto` senza `credito` è rifiutato)
- Eccezione decisa da Francesca il 2026-12-10: il materiale stampa dell'organizzatore (locandine, foto ufficiali) si può usare solo nei post su quell'evento, con il credito che chiede l'organizzatore. Mai i loghi degli sponsor, mai il marchio dell'organizzatore come se fosse nostro: si ritaglia solo l'immagine.

## Formati
- Post 1080×1350, storia 1080×1920, reel 1080×1920 a 30 fps.
- Le immagini finite vanno in `social/img/` e in coda con `social/posts.json`.
