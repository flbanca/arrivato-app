---
name: coda-social
description: Mette un post o una storia nella coda social/posts.json e, dopo il «Pubblica» della owner, apre la PR e la unisce. Da usare dopo una grafica pronta in Redazione o quando la owner chiede di programmare un post.
---

# Coda social

La coda è `social/posts.json`. Il workflow `social-publish` pubblica da solo i post con `status = "scheduled"` all'ora di `publish_at`. Non toccare mai il workflow.

1. Scrivi il post in `studio/lavori/<id>.post.json` con:
   - `id`: `<AAAA-MM-GG>-<slug>`, con la data di pubblicazione. Una storia che segue un suo post si chiama `<id del post>-storia` e parte solo dopo quel post; una storia da sola usa `<data>-storia-<slug>`;
   - `type`: `feed` o `story`;
   - `publish_at`: ora di Torino con il fuso, di solito `12:30:00+01:00` d'inverno e `+02:00` d'estate;
   - `image`: `img/<file>.jpg`, già in `social/img/`;
   - `caption`: italiano parlato, data e luogo dalla fonte, le linee, la fonte citata, poi una sola richiesta legata al post, al massimo 5 hashtag. Niente «App non ufficiale, gratis e senza pubblicità»: sta nella firma dell'immagine. I post sull'app chiudono con «Gratis, su App Store e Google Play. Link in bio.»;
   - `alt_text`: descrive l'immagine e ripete i testi scritti sopra;
   - `check_before`: `["ok al post", "<giorno prima>: ricontrollare <cosa> su <fonte>"]`;
   - `location`: di solito `null`.
2. Mostra immagine e didascalia alla owner nella pagina «Redazione arrivaTO». Aspetta il «Pubblica».
3. Su «Pubblica», da un worktree nuovo su `origin/main`:

   `git switch -c site/social-<id>`

   `/opt/homebrew/bin/python3.12 -m redazione.coda studio/lavori/<id>.post.json`

   Il comando rifiuta il post se manca qualcosa (giorno già occupato, immagine assente, «gratis e senza pubblicità» nella didascalia, hashtag, emoji, ora non di Torino). Correggi il post, non il controllo.
4. Commit di `social/posts.json` e dell'immagine: `feat(site): in coda <id>`. Push, PR con immagine e didascalia nel testo.
5. Aspetta che «Build e controlli» sia verde, poi `gh pr merge <n> --squash`. Con un controllo rosso non si unisce: dillo alla owner.
6. Registra `/opt/homebrew/bin/python3.12 -m redazione.mattino registra <id della proposta> pubblicato`.

Il giorno prima della pubblicazione resta il ricontrollo di `check_before`: se la fonte è cambiata, chiedi di nuovo.
