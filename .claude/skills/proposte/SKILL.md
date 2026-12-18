---
name: proposte
description: Il mattino di Redazione. Legge le proposte di oggi del motore eventi, manda alla owner la notifica e le chiede una per una «lo teniamo?». Da usare nell'attività delle 7:45, quando la owner scrive «proposte», «cosa c'è oggi», «cosa c'è nel weekend», o apre la conversazione Redazione.
---

# Proposte del mattino

Il motore gira alle 7:00 (launchd `it.arrivato.redazione`) e scrive le proposte in `~/Library/Application Support/arrivaTO/redazione/proposte/<oggi>.json`. Il registro è `~/Library/Logs/arrivato-redazione.log`.

Usa sempre `/opt/homebrew/bin/python3.12`: il `python3` di sistema è il 3.9 di Xcode e il motore lì non parte.

1. Controlla che il motore abbia girato: deve esistere `~/Library/Application Support/arrivaTO/redazione/proposte/<oggi>.json`. Se manca, leggi le ultime righe del registro e, solo se oggi non è ancora partito, fallo girare una volta: `/opt/homebrew/bin/python3.12 -m redazione`. Mai più di un giro al giorno.
2. Manda l'avviso sul telefono con l'iMessage, subito:

   `/opt/homebrew/bin/python3.12 -m redazione.riserva`

   Scrive anche il segno che ferma il secondo invio delle 8:30. Le notifiche push di Claude da un'attività pianificata non arrivano (prova dell'11/12, Remote Control non attivo), quindi l'iMessage è l'avviso vero. Se lo strumento `PushNotification` c'è, manda anche la riga di `/opt/homebrew/bin/python3.12 -m redazione.mattino riga`, poi segna `/opt/homebrew/bin/python3.12 -m redazione.mattino letto`.
3. Leggi la lista:

   `/opt/homebrew/bin/python3.12 -m redazione.mattino lista`

   - `da_chiedere`: al massimo 8 proposte, già in ordine: prima post e storie, poi consigli, poi quelle in dubbio. `da_ieri: true` vuol dire che è la seconda e ultima volta;
   - `avvisi`: concerti e spettacoli a pagamento. Non si chiedono: elencali in una frase alla fine;
   - `ricontrolli`: post e storie in coda con un ricontrollo da fare oggi (o saltato nei giorni scorsi). Per ognuno apri la fonte scritta in `cosa` e controlla data, ora, luogo e prenotazioni. Se torna tutto, registra `/opt/homebrew/bin/python3.12 -m redazione.mattino registra ricontrollo:<id> ricontrollato --nota "<cosa hai visto>"` e dillo alla owner in una riga. Se qualcosa è cambiato, chiedile cosa fare prima delle proposte; la correzione del post segue la skill `coda-social` (worktree, PR, «Pubblica»).

   Se il motore non ha girato, leggi le ultime righe del registro e dillo alla owner in parole semplici.

4. Fai le domande con `AskUserQuestion`, al massimo 4 per volta. Per ogni proposta:
   - domanda: titolo, quando, dove, le fermate con le linee, cosa diventerebbe (consiglio nell'app, post del <giorno>, storia del <giorno>), il motivo del motore se è «dubbio»;
   - Biblioteche civiche e Case del quartiere non diventano mai post: formato `consiglio e storia` vuol dire consiglio nell'app più storia del <giorno>. Le storie escono sempre il giorno prima dell'evento, mai poche ore prima, e possono essere più d'una al giorno; un evento di oggi resta solo `consiglio`.
   - opzioni: «Teniamo», «Scarta», «Più tardi». La owner può anche scrivere una risposta libera («solo storia», «spostalo a venerdì»).

   Italiano parlato, frasi intere. Niente sigle del motore (`entra`, `dubbio`) nel testo.

5. Registra ogni risposta subito, una riga per proposta:

   `/opt/homebrew/bin/python3.12 -m redazione.mattino registra <id> teniamo|scarta|piu-tardi --nota "<risposta libera, se c'è>"`

6. Per ogni «Teniamo», fai il lavoro nell'ordine:
   1. ricontrolla data, ora e luogo sulla `fonte_url`. Se non tornano, dillo e chiedi di nuovo;
   2. consiglio nell'app: skill `scheda-evento`;
   3. post o storia: skill `grafica-social`, poi prepara il post con la skill `coda-social` (passi 1-3, senza PR). Prima guarda in `social/posts.json` che il giorno sia ancora libero: il motore non sa cosa hai preparato ieri;
   4. mostra tutto nella pagina privata «Redazione arrivaTO» e chiedi «Pubblica?».
7. Su «Pubblica» segui `coda-social` fino al merge, poi registra `pubblicato`. Il «Pubblica» vale per quella sola PR.

Lavora sempre in un worktree nuovo da `origin/main`, mai nella cartella della sessione: se la sessione è aperta sul clone dedicato del motore, alle 7 `mattina.sh` lo riporta su `main` e con modifiche aperte si ferma.

`git fetch -q origin && git worktree add -b site/<ramo> "../lavoro-<slug>" origin/main`

Mai pubblicare, mettere in coda o unire senza il «Pubblica» della owner. «Teniamo» vuol dire solo preparare e mostrare.

Prova a secco: tutti i comandi accettano `--oggi AAAA-MM-GG` e `--stato <cartella>`. In una prova non aprire PR e non toccare `social/posts.json`.
