# arrivaTO – sito

Sito statico di [arrivaTO](https://arriva-to.it/), app non ufficiale per gli arrivi di bus e tram a Torino (iOS sull’App Store; Android in test su Google Play).

- `index.html` – presentazione
- `android.html` – come entrare nel test su Google Play (niente APK da scaricare)
- `supporto.html` – assistenza e FAQ
- `accessibilita.html` – accessibilità
- `privacy.html` – informativa privacy
- `viaggio.html` – pagina del link «Avvisa chi ti aspetta», messaggio di partenza (dati solo nel frammento dopo «#»)
- `arrivo.html` – pagina del link del messaggio di arrivo (nessun dato)
- `avvisa.css`, `og-viaggio.jpg`, `og-arrivo.jpg` – stile e anteprime in chat delle due pagine
- `sitemap.xml` – mappa delle pagine pubbliche, da inviare a Search Console
- `llms.txt` – riassunto in testo semplice per gli assistenti AI

Ricerca e AI: `index.html` e `supporto.html` hanno dati strutturati (JSON-LD) in `<head>`. Le domande frequenti lì dentro sono una copia del testo della pagina: quando cambi una domanda o una funzione, aggiorna anche il JSON-LD e `llms.txt`. `viaggio.html` e `arrivo.html` hanno `noindex`.

Pubblicato con GitHub Pages dal branch `main`.

## Guide e motore

Le guide «Come arrivare», il calendario eventi e il feed dei consigli per le app (`consigli/feed.json`) si generano dalle schede in `schede/luoghi/*.md`, `schede/posti/*.md`, `schede/eventi/*.md` e `schede/locali/*.md`. Non si scrivono più a mano le pagine `come-arrivare/*.html`, `eventi/*.html`, `locali/*.html` né `consigli/feed.json`: il motore le costruisce dalle schede.

Nell'archivio `/come-arrivare/`, la sezione «Questa settimana» mostra le card degli eventi in corso o in arrivo nella settimana corrente: su schermi ≤720px è un carousel orizzontale con scroll-snap (una card quasi a tutta larghezza e peek della successiva); da desktop resta una griglia.

Per aggiungere una guida dal browser (il modello commentato è in `schede/_modelli/luogo.md`):

1. Su GitHub apri `schede/luoghi`, poi «Add file» › «Create new file».
2. Dai al file un nome minuscolo con trattini, per esempio `museo-del-cinema.md`: diventa l'indirizzo della pagina e non si cambia più.
3. Copia il modello, compila i campi e scegli «Create a new branch» › «Propose changes».
4. I controlli sulla pull request dicono in italiano cosa manca o cosa non va.

Un evento in un posto che non ha una guida (una piazza, un locale, un indirizzo qualsiasi) si aggancia a una scheda **posto** in `schede/posti/` (modello in `schede/_modelli/posto.md`): nome, indirizzo, coordinate e fonte. Il motore trova da solo le fermate GTT entro 400 m in linea d'aria, senza rete, dalla copia delle fermate in `dati/fermate.json`. La pagina dell'evento mostra quelle fermate e rimanda ad arrivaTO per il percorso: niente «Da dove parti», perché i percorsi vengono solo da GTT e MaTO. Quando un posto torna spesso e merita partenze, domande e ritorno, diventa una guida in `schede/luoghi/`. Il consiglio in app di un evento su un posto, se la scheda non scrive `linee`, vale solo per le fermate vicine: le linee vanno scritte a mano.

## Locali del mese

I **locali del mese** (ristoranti, bar e caffè, locali serali, pasticcerie e gelaterie) stanno in `schede/locali/` (modello in `schede/_modelli/locale.md`) e diventano le pagine `/locali/`.

- **Criterio:** un locale entra solo se ne parlano almeno due voci diverse negli ultimi 60 giorni: testate, oppure post Instagram dei profili in `dati/profili-locali.toml` (li sceglie la proprietaria; un profilo e la sua testata contano una volta; i post sponsorizzati non contano). La scheda cita voci, link e date (`ne_parlano`).
- **Come si scrive:** la descrizione è nostra, al massimo 160 caratteri, senza giudizi («il migliore», «imperdibile»), prezzi, orari o voti: non li abbiamo provati. Indirizzo e coordinate si controllano sul sito o sul profilo del locale oppure su OpenStreetMap, mai copiando un articolo.
- **Raccolta del lunedì:** il workflow «Locali» esegue `scripts/locali_candidati.py`, legge i feed in `dati/fonti-locali.toml` e apre una issue con etichetta `locali` e i titoli che parlano di locali: è solo un elenco di cose da controllare. Per provarla senza aprire issue: `python3.12 scripts/locali_candidati.py --prova`.
- **Elenco e chiusure:** l'elenco mostra il mese in corso e i due precedenti, poi la pagina resta. Se un locale chiude, si cancella la scheda e si aggiunge un rimando in `dati/rimandi.toml` verso `locali/index.html`.

Per provare in locale (serve Python 3.11 o più recente; su un Mac con Python 3.9 usa quello installato con Homebrew, per esempio `/opt/homebrew/opt/python@3.12/bin/python3.12`):

```sh
python3 -m motore check                    # controlla le schede senza scrivere niente
python3 -m motore build --out _site        # costruisce il sito in _site/
python3 -m http.server -d _site            # lo apre su http://localhost:8000
```

L'id di un consiglio già pubblicato non si cambia mai: le app ricordano su quello chi l'ha nascosto. Le date sono in ora di Torino.

Che consiglio scrivere per un evento (blocco `[consiglio]` della scheda):

- **Evento a pagamento o con posti limitati** (concerti, partite, spettacoli): senza biglietto non ci si va, quindi il consiglio è un avviso per chi è già lì, non un invito a tutta la linea. Solo le fermate del luogo e `linee = []`; `inizio` e `fine` nel giorno dell'evento; titolo «Oggi …», per esempio «Oggi Cesare Cremonini all'Inalpi Arena».
- **Evento aperto a tutti** (mercatini, feste, luci, villaggi): è un invito. Può valere anche per le linee e durare tutto il periodo dell'evento, come il Villaggio di Natale.

Se nel blocco manca la riga `linee`, il motore usa le linee del luogo: per non averne serve `linee = []`.

**Il nome senza giorno** (`nome` nel `[consiglio]`, campo `name` del feed). L'elenco «In città» dell'app mostra gli eventi anche settimane prima e scrive la data da solo, quindi un titolo come «Oggi Tedua all'Inalpi Arena» lì suona sbagliato. Per questo ogni consiglio può avere anche un nome senza parole di giorno («Tedua all'Inalpi Arena», «Le Luci d'Artista»), che l'app usa al posto del titolo in quell'elenco.

- Se la scheda scrive `nome`, vale quello. Ha le stesse regole del titolo: una riga, senza spazi ai bordi, niente emoji, e oltre i 60 caratteri la build avvisa.
- Se la scheda di un evento non lo scrive, il motore usa il `nome` dell'evento, togliendo la data in coda solo quando è proprio il giorno d'inizio («Tedua all'Inalpi Arena, 26 gennaio 2027» diventa «Tedua all'Inalpi Arena»). Se nel nome resta un anno o una data («Luci d'Artista 2026»), o se supera i 60 caratteri, il consiglio esce senza `name`.
- Il motore non ricava mai il nome dal titolo del consiglio togliendo «Oggi» o «Sabato»: quando il nome automatico manca o non piace, si scrive `nome` nella scheda.
- Una guida luogo ha `name` solo se la scheda scrive `nome`: il nome di un luogo non è il nome di quello che ci succede.
- Il campo è facoltativo e la `version` del feed resta 1: un consiglio senza `name` funziona come prima, e le app che non conoscono il campo lo ignorano.

**Pagine delle linee** (`/linee/<linea>/`, issue flbanca/arrivato#310): il motore le scrive da `dati/linee.json`, che contiene il percorso principale di ogni linea GTT nelle due direzioni. Il file viene dal GTFS di GTT e si rifà a mano quando GTT lo cambia, come `dati/fermate.json`: scarica e scompatta https://www.gtt.to.it/open_data/gtt_gtfs.zip, poi lancia `python3 scripts/linee_da_gtfs.py cartella_gtfs`. `dati/fermate.json` è lo stesso indice delle fermate dell'app: si rifà con `scripts/build_stops_geo.py` del repo flbanca/arrivato (che scrive `arrivaTO/Resources/torino_stops_geo.json`) e si copia qui; insieme si rifà `dati/passaggi.json`. Dopo, `python3 -m motore build` dice quali schede citano linee o fermate che non ci sono più.

**Passaggi per fermata** (`dati/passaggi.json`): quante volte al giorno ogni linea passa a ogni fermata, nel giorno più pieno di una settimana senza feste. Il riquadro «Le fermate vicine» delle schede posto e locale toglie le linee che passano meno di 10 volte al giorno (il 94 alle OGR ne fa 3) e salta le fermate che non portano una linea o una direzione nuova. Si rifà con il GTFS, insieme a `dati/linee.json`: `python3 scripts/passaggi_da_gtfs.py cartella_gtfs`.
