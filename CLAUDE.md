# CLAUDE.md – sito arrivaTO

Indicazioni per chi lavora su questo repository (agenti e persone).

## Lingua e tono

- Testi dell’interfaccia, commenti nuovi e messaggi di commit in italiano.
- Niente emoji nel codice, nella UI o nella documentazione.
- App non ufficiale GTT: non usare i colori del brand ufficiale.

## Flusso di lavoro

- Non fare commit sul branch `main`. Apri una pull request e mergia solo con OK esplicito di Francesca.
- Eccezione approvata da Francesca il 2026-12-09: una sua issue con l'etichetta `pannello` (aperta dal pannello «Eventi in città») è il suo OK per quella modifica. Il workflow `pannello.yml` la applica e mergia da solo, ma solo per le sette azioni di `scripts/pannello.py` (`togli`, `fai-entrare`, `citta-si`, `citta-no`, `citta-accesi`, `citta-spenti`, `in-home`), che cambiano solo `attivo` o `citta` in un `[consiglio]` e `citta` o `in_home` in `dati/consigli.toml`. Tutto il resto segue la regola sopra.
- Dopo modifiche alle schede o al motore: `python3 -m motore check`, poi `python3 -m motore build --out _site`, poi i test `python3 -m unittest discover -s tests`.
- Le pagine generate (`come-arrivare/*.html`, `eventi/*.html`, `consigli/feed.json`, `consigli/pannello.json`) non si editano a mano: si cambiano le schede o il codice in `motore/`.

## UI «Come arrivare»

- Stile in `come-arrivare/come-arrivare.css` (sopra a `/style.css`).
- Card «Questa settimana» (`.cards-settimana`): carousel con scroll-snap sotto i 720px; griglia sopra. Mantenere focus/tastiera (`tabindex` sull’elenco) e lo stesso look delle card eventi.
