#!/usr/bin/env bash
# Il lavoro del workflow Pannello per una issue: richiesta → ramo pannello/<n> → PR → controlli → squash merge.
#
# Più richieste possono girare insieme: ogni tentativo riparte da origin/main appena letto e riapplica
# scripts/pannello.py da capo. Se il merge non riesce (main è cambiato o la PR è in conflitto) riprova,
# fino a PANNELLO_TENTATIVI volte; poi commenta il motivo e lascia la issue aperta.
# Nessuna richiesta si perde in silenzio: ogni uscita lascia un commento sulla issue.
#
# Variabili: NUMERO e PANNELLO_CORPO (obbligatorie), RUN_URL; per le prove (tests/test_pannello_workflow.py):
# GH, PYTHON, PANNELLO_PROVE (comando dei controlli), PANNELLO_ATTESA (secondi tra due merge), PANNELLO_TENTATIVI.
# Il workflow copia questo file fuori dal repository prima di eseguirlo: il checkout di main lo potrebbe cambiare.
set -euo pipefail

: "${NUMERO:?manca NUMERO}"
GH=${GH:-gh}
PYTHON=${PYTHON:-python}
ATTESA=${PANNELLO_ATTESA:-10}
TENTATIVI=${PANNELLO_TENTATIVI:-3}
TMP=${RUNNER_TEMP:-$(mktemp -d)}
RAMO="pannello/$NUMERO"
URL_PR=""
COMMENTATO=0

commenta() {
  "$GH" issue comment "$NUMERO" --body-file "$TMP/commento.md"
  COMMENTATO=1
}

# Un'uscita con errore senza commento (un comando fallito a metà) lascia comunque una traccia sulla issue.
alla_fine() {
  local codice=$?
  if [ "$codice" -ne 0 ] && [ "$COMMENTATO" -eq 0 ]; then
    {
      echo "Qualcosa non ha funzionato nel workflow del pannello: controlla il log prima di riprovare."
      echo
      echo "${RUN_URL:-}"
      if [ -s "$TMP/errore.txt" ]; then
        echo
        echo '```'
        tail -n 30 "$TMP/errore.txt"
        echo '```'
      fi
    } > "$TMP/commento.md"
    "$GH" issue comment "$NUMERO" --body-file "$TMP/commento.md" || true
  fi
  exit "$codice"
}
trap alla_fine EXIT

prove() {
  if [ -n "${PANNELLO_PROVE:-}" ]; then
    bash -c "$PANNELLO_PROVE"
  else
    "$PYTHON" -m motore check &&
      "$PYTHON" -m motore build --out _site &&
      TZ=America/New_York "$PYTHON" -m unittest discover -s tests
  fi
}

git config user.name "github-actions[bot]"
git config user.email "41898183+github-actions[bot]@users.noreply.github.com"

motivo=""
for tentativo in $(seq 1 "$TENTATIVI"); do
  echo "Tentativo $tentativo di $TENTATIVI"
  # Sempre da main appena letto: la richiesta si riapplica da capo sopra le modifiche degli altri.
  git fetch -q origin "+refs/heads/main:refs/remotes/origin/main"
  git checkout -q -B "$RAMO" refs/remotes/origin/main
  git reset -q --hard refs/remotes/origin/main

  set +e
  "$PYTHON" scripts/pannello.py > "$TMP/riassunto.txt" 2> "$TMP/errore.txt"
  codice=$?
  set -e
  cat "$TMP/riassunto.txt" "$TMP/errore.txt"
  if [ "$codice" -eq 2 ] || [ "$codice" -eq 3 ]; then
    {
      if [ "$codice" -eq 3 ]; then
        echo "Niente è cambiato: il valore è già quello chiesto."
      else
        echo "Non ho capito la richiesta: niente è cambiato."
      fi
      echo
      cat "$TMP/errore.txt"
      if [ -n "$URL_PR" ]; then
        echo
        echo "Main è cambiato nel frattempo: la pull request $URL_PR non serve più e la chiudo."
      fi
    } > "$TMP/commento.md"
    commenta
    if [ -n "$URL_PR" ]; then "$GH" pr close "$URL_PR"; fi
    "$GH" issue close "$NUMERO"
    exit 0
  elif [ "$codice" -ne 0 ]; then
    exit "$codice"
  fi

  riassunto=$(head -n 1 "$TMP/riassunto.txt")
  messaggio="chore(site): pannello, $riassunto (#$NUMERO)"
  # Lo script cambia un solo file: qualunque altra cosa è un errore.
  cambiati=$(git status --porcelain | wc -l | tr -d ' ')
  if [ "$cambiati" -ne 1 ]; then
    git status --porcelain
    echo "Mi aspettavo un solo file cambiato, sono $cambiati." > "$TMP/errore.txt"
    exit 1
  fi
  git add -A schede dati
  git commit -q -m "$messaggio"
  git push -q --force origin "$RAMO"
  if [ -z "$URL_PR" ]; then
    printf 'Richiesta dal pannello «Eventi in città»: %s.\n\nChiude #%s\n' "$riassunto" "$NUMERO" > "$TMP/pr.md"
    URL_PR=$("$GH" pr create --base main --head "$RAMO" --title "$messaggio" --body-file "$TMP/pr.md")
  fi

  set +e
  prove > "$TMP/prove.txt" 2>&1
  esito=$?
  set -e
  cat "$TMP/prove.txt"
  if [ "$esito" -ne 0 ]; then
    {
      echo "Il controllo o i test non passano: la pull request $URL_PR resta aperta e non è stata unita. Serve una sessione per sistemarla."
      echo
      echo '```'
      tail -n 60 "$TMP/prove.txt"
      echo '```'
    } > "$TMP/commento.md"
    commenta
    exit 1
  fi

  # Subito dopo un push GitHub può non sapere ancora se la PR è unibile: qualche prova a breve distanza.
  for prova in 1 2 3; do
    if "$GH" pr merge "$URL_PR" --squash --subject "$messaggio" --body "" 2> "$TMP/merge.txt"; then
      # Un merge fatto con GITHUB_TOKEN non avvia il workflow Sito: lo avvia qui.
      "$GH" workflow run sito.yml --ref main
      printf 'Fatto: %s.\n\nL'\''app vede la modifica entro circa 6 ore.\n\nPull request: %s\n' "$riassunto" "$URL_PR" > "$TMP/commento.md"
      commenta
      "$GH" issue close "$NUMERO"
      exit 0
    fi
    motivo=$(cat "$TMP/merge.txt")
    echo "Merge non riuscito: $motivo"
    sleep "$ATTESA"
  done
done

{
  echo "Non sono riuscita a unire la pull request $URL_PR dopo $TENTATIVI tentativi: main è cambiato o la pull request è in conflitto. La issue resta aperta; si può riprovare con una nuova issue dal pannello."
  echo
  echo '```'
  echo "$motivo"
  echo '```'
} > "$TMP/commento.md"
commenta
exit 1
