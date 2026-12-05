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

Le guide «Come arrivare», il calendario eventi e il feed dei consigli per le app (`consigli/feed.json`) si generano dalle schede in `schede/luoghi/*.md`, `schede/posti/*.md`, `schede/eventi/*.md` e `schede/aperture/*.md`. Non si scrivono più a mano le pagine `come-arrivare/*.html`, `eventi/*.html`, `aperture/*.html` né `consigli/feed.json`: il motore le costruisce dalle schede.

Nell'archivio `/come-arrivare/`, la sezione «Questa settimana» mostra le card degli eventi in corso o in arrivo nella settimana corrente: su schermi ≤720px è un carousel orizzontale con scroll-snap (una card quasi a tutta larghezza e peek della successiva); da desktop resta una griglia.

Per aggiungere una guida dal browser (il modello commentato è in `schede/_modelli/luogo.md`):

1. Su GitHub apri `schede/luoghi`, poi «Add file» › «Create new file».
2. Dai al file un nome minuscolo con trattini, per esempio `museo-del-cinema.md`: diventa l'indirizzo della pagina e non si cambia più.
3. Copia il modello, compila i campi e scegli «Create a new branch» › «Propose changes».
4. I controlli sulla pull request dicono in italiano cosa manca o cosa non va.

Un evento in un posto che non ha una guida (una piazza, un locale, un indirizzo qualsiasi) si aggancia a una scheda **posto** in `schede/posti/` (modello in `schede/_modelli/posto.md`): nome, indirizzo, coordinate e fonte. Il motore trova da solo le fermate GTT entro 400 m in linea d'aria, senza rete, dalla copia delle fermate in `dati/fermate.json`. La pagina dell'evento mostra quelle fermate e rimanda ad arrivaTO per il percorso: niente «Da dove parti», perché i percorsi vengono solo da GTT e MaTO. Quando un posto torna spesso e merita partenze, domande e ritorno, diventa una guida in `schede/luoghi/`. Il consiglio in app di un evento su un posto, se la scheda non scrive `linee`, vale solo per le fermate vicine: le linee vanno scritte a mano.

Le **nuove aperture** (ristoranti, bar e caffè, locali serali, pasticcerie e gelaterie) stanno in `schede/aperture/` (modello in `schede/_modelli/apertura.md`) e diventano le pagine `/aperture/`. Ogni lunedì il workflow «Aperture» legge i feed in `dati/fonti-aperture.toml` e apre una issue con etichetta `aperture` e i titoli che parlano di aperture: è solo un elenco di cose da controllare. Una scheda si scrive solo dopo aver trovato la fonte del locale (sito, profilo, comunicato), mai copiando un articolo; la descrizione è nostra e senza giudizi. Il locale esce dall'elenco dopo 90 giorni ma la pagina resta; se chiude, si cancella la scheda e si aggiunge un rimando in `dati/rimandi.toml` verso `aperture/index.html`. Per provare la raccolta senza aprire issue: `python3.12 scripts/aperture_candidati.py --prova`.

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
