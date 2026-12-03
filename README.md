# arrivaTO – sito

Sito statico di [arrivaTO](https://arrivato.flbanca.it/), app non ufficiale per gli arrivi di bus e tram a Torino (iOS sull’App Store; Android in test su Google Play).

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

## Stile e copy

- Look chiaro e arioso (gerarchia, whitespace, tipografia forte), ispirato alla chiarezza di siti come skills.google: non copiare brand, colori o logo Google.
- Glass «Apple» non ufficiale: superfici leggere con blur; niente colori del brand ufficiale GTT.
- Evitare il look da landing AI: niente gradienti viola, cream+terracotta, glow, cluster di pill/chip decorativi.
- Copy in italiano diretto e umano. Evitare i pattern di [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing): filler, elenchi speciosamente simmetrici, lessico da brochure («delve», «landscape», «robust», ecc.), em dash.

## Guide e motore

Le guide «Come arrivare», il calendario eventi e il feed dei consigli per le app (`consigli/feed.json`) si generano dalle schede in `schede/luoghi/*.md` e `schede/eventi/*.md`. Non si scrivono più a mano le pagine `come-arrivare/*.html`, `eventi/*.html` né `consigli/feed.json`: il motore le costruisce dalle schede.

Nell'archivio `/come-arrivare/`, la sezione «Questa settimana» mostra le card degli eventi in corso o in arrivo nella settimana corrente: su schermi ≤720px è un carousel orizzontale con scroll-snap (una card quasi a tutta larghezza e peek della successiva); da desktop resta una griglia.

Per aggiungere una guida dal browser (il modello commentato è in `schede/_modelli/luogo.md`):

1. Su GitHub apri `schede/luoghi`, poi «Add file» › «Create new file».
2. Dai al file un nome minuscolo con trattini, per esempio `museo-del-cinema.md`: diventa l'indirizzo della pagina e non si cambia più.
3. Copia il modello, compila i campi e scegli «Create a new branch» › «Propose changes».
4. I controlli sulla pull request dicono in italiano cosa manca o cosa non va.

Per provare in locale (serve Python 3.11 o più recente; su un Mac con Python 3.9 usa quello installato con Homebrew, per esempio `/opt/homebrew/opt/python@3.12/bin/python3.12`):

```sh
python3 -m motore check                    # controlla le schede senza scrivere niente
python3 -m motore build --out _site        # costruisce il sito in _site/
python3 -m http.server -d _site            # lo apre su http://localhost:8000
```

L'id di un consiglio già pubblicato non si cambia mai: le app ricordano su quello chi l'ha nascosto. Le date sono in ora di Torino.
