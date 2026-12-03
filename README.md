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

## Consigli dalla città (feed per le app)

Le app (dalla 1.6) scaricano `consigli/feed.json`. Il file si genera dalle guide `come-arrivare/*.html`: una guida entra nel feed se ha nel `<head>` un blocco `<script type="application/json" id="consiglio">` con `consiglio_id` e `consiglio_enabled: true`. L'URL è sempre il `canonical` della guida.

Dopo aver cambiato una guida o il suo blocco:

```sh
python3 scripts/build_consigli_feed.py        # rigenera consigli/feed.json
python3 scripts/build_consigli_feed.py --check
python3 -m unittest discover -s scripts -p 'test_*.py'
```

Fai commit anche di `consigli/feed.json`: il controllo «Consigli» fallisce se non corrisponde alle guide. Date in ora di Torino (`2026-12-05` vale tutto il giorno). Non rinominare mai il `consiglio_id` di un consiglio già pubblicato: le app ricordano su quello chi l'ha nascosto.
