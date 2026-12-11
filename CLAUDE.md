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

## Studio social e Redazione

- Le grafiche social si fanno con lo studio in `studio/` (modelli `cinema` e `consigli`, regole in `studio/regole.md`), con il comando `python3 -m studio immagine <dati.json> <uscita.jpg>`. La skill `grafica-social` spiega i passi.
- `studio/` e `.claude/` non vengono pubblicati dalla build del sito.
- La coda `social/posts.json` cambia solo con l'OK di Francesca, post per post («Pubblica» in Redazione). Spec: `docs/superpowers/specs/2026-12-10-redazione-design.md` nel repo `flbanca/arrivato`.
- I lavori in corso stanno in `studio/lavori/`. Mai in `/private/tmp`, che macOS svuota.
- Il mattino di Redazione: il motore in `redazione/` scrive le proposte alle 7 in `~/Library/Application Support/arrivaTO/redazione/` (fuori da git); le skill `proposte`, `scheda-evento`, `grafica-social` e `coda-social` le portano fino alla PR. «Teniamo» vuol dire preparare, «Pubblica» è l'OK per quella sola PR. Dettagli in `redazione/LEGGIMI.md`.

## UI «Come arrivare»

- Stile in `come-arrivare/come-arrivare.css` (sopra a `/style.css`).
- Card «Questa settimana» (`.cards-settimana`): carousel con scroll-snap sotto i 720px; griglia sopra. Mantenere focus/tastiera (`tabindex` sull’elenco) e lo stesso look delle card eventi.
