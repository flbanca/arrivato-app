# CLAUDE.md – sito arrivaTO

Indicazioni per chi lavora su questo repository (agenti e persone).

## Lingua e tono

- Testi dell’interfaccia, commenti nuovi e messaggi di commit in italiano.
- Niente emoji nel codice, nella UI o nella documentazione.
- App non ufficiale GTT: non usare i colori del brand ufficiale.

## Flusso di lavoro

- Non fare commit sul branch `main`. Apri una pull request e mergia solo con OK esplicito di Francesca.
- Dopo modifiche alle schede o al motore: `python3 -m motore check`, poi `python3 -m motore build --out _site`, poi i test `python3 -m unittest discover -s tests`.
- Le pagine generate (`come-arrivare/*.html`, `eventi/*.html`, `consigli/feed.json`) non si editano a mano: si cambiano le schede o il codice in `motore/`.

## UI «Come arrivare»

- Stile in `come-arrivare/come-arrivare.css` (sopra a `/style.css`).
- Card «Questa settimana» (`.cards-settimana`): carousel con scroll-snap sotto i 720px; griglia sopra. Mantenere focus/tastiera (`tabindex` sull’elenco) e lo stesso look delle card eventi.
