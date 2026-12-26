---
name: grafica-social
description: Fa una grafica social di arrivaTO (post, storia o reel) con lo studio del repo. Da usare quando la owner chiede un post, una storia, un reel o una grafica per Instagram o Facebook, o dopo un «Teniamo» in Redazione.
---

# Grafica social di arrivaTO

1. Leggi `studio/regole.md`. Valgono sempre.
2. Scegli il modello:
   - città, evento, posto, elenco di cose da fare: `cinema`;
   - Consigli dell'app: `consigli`;
   - scioperi, feste, strade chiuse e servizi speciali: `avviso`.

   Il `tema` lo decide la rubrica: tabella «Rubriche» in `studio/regole.md`. Per un evento senza foto guarda il `tema` dell'ultimo e usa l'altro.
3. Parti da un esempio in `studio/esempi/` e scrivi il JSON della nuova grafica in `studio/lavori/<AAAA-MM-GG>-<slug>.json`:
   - date, orari e luoghi solo dalla fonte primaria, con il link annotato nel messaggio alla owner;
   - fermate e linee da `dati/fermate.json` (`motore.gtfs.Gtfs.vicine`): preferisci tram e fermate con più linee, al massimo due fermate e cinque linee.
4. Disegna:

   `/opt/homebrew/bin/python3.12 -m studio immagine studio/lavori/<file>.json social/img/<nome>.jpg`

   Se esce un errore di regole, correggi il JSON: non aggirare il controllo.
5. Apri l'immagine con Read e controlla:
   - testo non tagliato;
   - firma leggibile;
   - niente sovrapposizioni.
6. Mostrala alla owner nella pagina privata «Redazione arrivaTO» (artifact). Se non c'è ancora, creala: una pagina con le bozze del giorno. Scrivi anche la didascalia proposta.
7. Non mettere niente in coda e non aprire PR senza il suo «Pubblica». Il «Teniamo» vale solo per preparare la bozza. Dopo il «Pubblica» segui la skill `coda-social`.

Reel: la pagina deve esporre `window.__advance(ms)`. Esempio in `studio/reel/mappa.html`.

`/opt/homebrew/bin/python3.12 -m studio reel <pagina.html> <uscita.mp4> --secondi <s>`
