---
name: scheda-evento
description: Scrive la scheda di un evento in schede/eventi/ con il suo [consiglio], così l'evento compare nel sito e nei Consigli dell'app. Da usare dopo un «Teniamo» in Redazione o quando la owner chiede di aggiungere un evento.
---

# Scheda di un evento

1. Parti da `schede/_modelli/evento.md` e guarda una scheda vicina in `schede/eventi/` (per esempio `apertura-biblioteca-centrale-11-dicembre-2026.md`).
2. Nome del file: minuscolo con trattini, finisce con l'anno, per esempio `cabaret-di-natale-19-dicembre-2026.md`.
3. Dati solo dalla fonte primaria (`fonte_url` della proposta): titolo, date, orari, prezzo, luogo. `ultimo_controllo` è la data di oggi.
4. `luogo` deve esistere in `schede/luoghi/` o `schede/posti/`. Se manca, crea prima la scheda del luogo da `schede/_modelli/luogo.md`.
5. Fermate e linee: usa le fermate della proposta, poi trova gli id con

   `/opt/homebrew/bin/python3.12 -c "from pathlib import Path; from motore.gtfs import Gtfs; g=Gtfs.da_file(Path('dati/fermate.json')); [print(f.codice, f.nome, round(d), f.linee) for f, d in g.vicine((LAT, LON), raggio_m=400, massimo=12)]"`

   Nel testo `{67}` per una linea e `{fermata:3325|Torino Esposizioni}` per una fermata. Al massimo 5 linee nel `[consiglio]`.
6. `[consiglio]`:
   - `citta = true` solo per eventi gratis e aperti a tutti. Concerti e spettacoli a pagamento: `citta = false` (regola del 5/12);
   - `inizio`: qualche giorno prima dell'evento; `fine`: la fine dell'evento;
   - `testo`: una o due frasi intere, con le linee che fermano lì.
7. Controlla e prova:

   `/opt/homebrew/bin/python3.12 -m motore check && /opt/homebrew/bin/python3.12 -m motore build --out _site && /opt/homebrew/bin/python3.12 -m unittest discover -s tests`

   Se `check` dà un errore, correggi la scheda: non aggirare il controllo.
8. Ramo `site/evento-<slug>`, commit `feat(site): evento <titolo breve>`, PR con il link alla fonte. Unisci solo dopo il «Pubblica» della owner, con il controllo «Build e controlli» verde.
