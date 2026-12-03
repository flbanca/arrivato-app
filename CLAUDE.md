# CLAUDE.md – sito arrivaTO

Indicazioni per chi lavora su questo repository (agenti e persone).

## Lingua e tono

- Testi dell’interfaccia, commenti nuovi e messaggi di commit in italiano.
- Niente emoji nel codice, nella UI o nella documentazione.
- App non ufficiale GTT: non usare i colori del brand ufficiale.
- Copy umano e diretto: niente filler da brochure, elenchi speciosamente simmetrici, lessico stock AI («delve», «landscape», «robust», ecc.), em dash. Riferimento: [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing).

## Flusso di lavoro

- Non fare commit sul branch `main`. Apri una pull request e mergia solo con OK esplicito di Francesca.
- Dopo modifiche alle schede o al motore: `python3 -m motore check`, poi `python3 -m motore build --out _site`, poi i test `python3 -m unittest discover -s tests`.
- Le pagine generate (`come-arrivare/*.html`, `eventi/*.html`, `consigli/feed.json`) non si editano a mano: si cambiano le schede o il codice in `motore/`.

## Stile del sito

- Home e guide: chiarezza e aria (tipografia forte, whitespace), ispirazione skills.google senza copiare brand/colori/logo Google.
- Glass Apple non ufficiale; niente look AI (glow, purple gradient, cream+terracotta, pill cluster).
- Token e componenti condivisi in `/style.css`; override di «Come arrivare» in `come-arrivare/come-arrivare.css`.

## UI «Come arrivare»

- Stile in `come-arrivare/come-arrivare.css` (sopra a `/style.css`).
- Card «Questa settimana» (`.cards-settimana`): carousel con scroll-snap sotto i 720px; griglia sopra. Mantenere focus/tastiera (`tabindex` sull’elenco) e lo stesso look delle card eventi.
- Filtri categoria/zona: tab testo (classe `.pill` per il JS), non cluster di pillole piene.
