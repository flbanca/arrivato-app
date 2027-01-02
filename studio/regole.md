# Regole dello studio social

Valgono per ogni post, storia e reel di arrivaTO. `render.py` controlla da solo quelle segnate con (c).

## Testi
- Al massimo 5 hashtag nella didascalia. (c)
- «Oggi», non «Stasera», quando la fonte non dà l'ora. (c: «stasera» è rifiutato se manca `ora_da_fonte`)
- Le date degli eventi vengono solo dalla fonte primaria e si ricontrollano il giorno prima (`check_before`).
- Niente emoji, né nell'immagine né nella didascalia. (c)
- Italiano parlato, frasi intere con soggetto e verbo. Niente frasi tronche da tabella.
- Mai nomi di enti o aziende come se fossero nostri. Mai «QUINDO SRL». (c)
- Deciso da Francesca il 2026-12-19: ogni post o reel che parla dell'app dice che è su App Store e Google Play, mai solo uno dei due. Nei post sull'app la chiusa è «Gratis, su App Store e Google Play. Link in bio.». Le novità dicono «su iPhone e Android» quando la funzione c'è su tutte e due; se c'è solo su una, lo dicono chiaramente.

- Deciso da Francesca il 2026-12-27: «Link in bio» solo nei post sull'app. Eventi, weekend e mostre chiudono con una sola richiesta legata al post (salvare, rispondere, guardare la fermata).
- Deciso da Francesca il 2027-01-02: la frase «App non ufficiale, gratis e senza pubblicità» non si scrive più nelle didascalie. «App non ufficiale» resta piccolo nella firma delle immagini. (c: la coda rifiuta «gratis e senza pubblicità»)
- Deciso da Francesca il 2027-01-02: meno formule ripetute. «E la fermata per arrivarci» è bella, ma non in ogni post: prima di usarla si guardano gli ultimi post in `social/posts.json` e, se c'è già, si scrive un'altra frase, legata a quell'evento o a quel posto.

## Cadenza
Deciso da Francesca il 2026-12-27, come obiettivo e non come obbligo: tre post a settimana nel feed. Venerdì il weekend, domenica una gita o una domanda, martedì un posto da salvare. Il reel sull'app quando c'è. Le storie non contano. Niente promesse di cadenza nelle didascalie.

## Rubriche: tema e formato
Deciso con Francesca il 2026-12-26. Il tema lo decide la rubrica: chiaro se il post spiega, scuro se c'è una foto o un avviso.

| Rubrica | Tema | Formato |
|---|---|---|
| L'app: Novità, Come si usa, Lo sapevi | chiaro | schermata vera e una frase; post, storia o reel |
| Cosa fare: weekend, mostre, consigli | chiaro | elenco con le date grandi; carosello, o post singolo fino a quattro voci |
| Lungo la linea: gite in tram, Nuovo in città, stelle | chiaro | carosello con i pallini delle fermate |
| Scendi qui | scuro con foto | post singolo con la foto del locale |
| Evento con foto | scuro con foto | post singolo, con la sua storia se serve |
| Evento senza foto | una volta chiaro, una volta scuro blu | di solito una storia il giorno prima |
| Avvisi: scioperi, feste, strade chiuse, servizi speciali | scuro blu senza foto | data enorme, cosa cambia, linea con i pallini |
| Parliamone: domande e annunci di arrivaTO | chiaro; blu acceso per gli annunci | una frase sola, grande |

- Alternanza degli eventi senza foto: si guarda il `tema` dell'ultimo in ordine di uscita (`studio/lavori/` e `social/posts.json`) e si usa l'altro. Più storie nello stesso giorno si alternano tra loro; un post e la sua storia hanno lo stesso tema. Gli eventi con foto non contano. Niente luce ambra.
- Eventi e avvisi scuri si distinguono dalla forma: l'evento ha il carattere da locandina e il nome grande, l'avviso ha il carattere dell'app, la data enorme e i pallini. I pallini non si usano negli eventi.
- Caratteri: da locandina (Instrument Serif + Archivo) per eventi, elenchi e Scendi qui; quello dell'app per funzioni, percorsi, avvisi e domande.
- Il blu acceso è solo per gli annunci di arrivaTO: un lancio, i tester, un traguardo.
- La griglia non alterna per forza scuro e chiaro. Se escono tre scuri di fila, si propone a Francesca di spostare un giorno.
- Le regole valgono per i post nuovi: quelli già in coda il 2026-12-26 restano come sono.

## Grafica
- Città: modello `cinema` (Instrument Serif + Archivo). Consigli dell'app: modello `consigli`.
- Caroselli «Cosa fare»: modello `tappe`, con `python3 -m studio carosello <dati.json> <prefisso>`. Copertina, una tappa per slide, una sola richiesta in chiusura. Solo tipografia, niente foto: deciso da Francesca il 2026-12-27. La grafica è quella dei weekend di novembre e dicembre, «Tre cose da fare, e la fermata per arrivarci», rimessa da Francesca il 2027-01-02 perché i testi giganti del 1° gennaio non le piacevano: in grande solo le date in copertina, il nome dell'evento a 96 px, i dettagli tra 32 e 34 px. Esempio: `studio/esempi/weekend-carosello.json`. Per la storia che rilancia il carosello si parte da `studio/archivio/storia-weekend.html`. Le linee si controllano sul GTFS per quel giorno: di festa ne girano meno.
- Domande nelle storie: modello `domanda`, con due `scelte` oppure senza. La fascia sopra la firma resta vuota per l'adesivo, che si mette a mano da Instagram.
- Avvisi: modello `avviso` (post e storia, scuro blu). Campi: `sopra`, `numero`, `mese`, `titolo`, `titolo_blu`, `pallino` da 0 a 4, poi `righe` (due nel post, tre nella storia) oppure `testo`. `decoro: "fuochi"` solo per Capodanno e San Giovanni. Esempio in `studio/esempi/avviso-vigilia.json`.
- Novità dell'app: modello `novita` (post e storia, fondo chiaro). Mostra sempre una schermata vera (iPhone o Android), scattata nel simulatore degli agenti con dati veri, salvata in `studio/schermate/`. Se la schermata contiene un esempio (per esempio una proposta d'abitudine finta), la didascalia lo dice. `schermata_fino` taglia quello che il giorno del post sarebbe già passato. `telefono: "basso"` fa spuntare il telefono dal fondo e mostra solo la cima della schermata.
- Gita in tram della domenica: `archivio/gita.html`, sei slide chiare 1080×1350 (copertina, quattro tappe, «Guarda quando passa»). Si cambiano i testi delle sezioni e si scatta ogni slide con Chrome headless aprendo `gita.html#1` … `#6`. Orari e frequenze solo dal GTFS GTT confrontato con i passaggi veri registrati, mai solo da MaTO.
- La firma delle storie sta a 190 px dal fondo, la riga del credito a 140 px.
- «App non ufficiale» su ogni grafica che mostra dati. Niente loghi o colori GTT.
- Al massimo 5 linee per fermata o per voce. (c)
- Foto solo con licenza libera e credito sull'immagine. (c: `foto` senza `credito` è rifiutato)
- Eccezione decisa da Francesca il 2026-12-10: il materiale stampa dell'organizzatore (locandine, foto ufficiali) si può usare solo nei post su quell'evento, con il credito che chiede l'organizzatore. Mai i loghi degli sponsor, mai il marchio dell'organizzatore come se fosse nostro: si ritaglia solo l'immagine.

## Formati
- Post 1080×1350, storia 1080×1920, reel 1080×1920 a 30 fps.
- Le immagini finite vanno in `social/img/` e in coda con `social/posts.json`.
