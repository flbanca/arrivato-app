#!/bin/zsh
# Giro del mattino di Redazione: aggiorna il clone dedicato e scrive le proposte del giorno.
set -eu
BASE="$HOME/Library/Application Support/arrivaTO/redazione"
CLONE="$HOME/Developer/arrivato-redazione"
mkdir -p "$BASE"
if [ ! -d "$CLONE/.git" ]; then
  git clone -q https://github.com/flbanca/arrivato-app.git "$CLONE"
fi
git -C "$CLONE" fetch -q origin main
git -C "$CLONE" checkout -q --detach origin/main
cd "$CLONE"
# Scioperi (#308): l'elenco del Ministero dei Trasporti risponde solo da reti italiane, non da GitHub.
# Il Mac lo legge e avvia il build del sito con i dati; se qualcosa non va, la Redazione parte lo stesso.
if /opt/homebrew/bin/python3.12 scripts/scioperi.py --out "$BASE/scioperi.json" --serve-mit; then
  /opt/homebrew/bin/gh workflow run sito.yml --repo flbanca/arrivato-app --ref main \
    -f scioperi="$(gzip -c "$BASE/scioperi.json" | base64 | tr -d '\n')" && echo "$(date +%F): scioperi mandati al sito" \
    || echo "$(date +%F): scioperi non mandati (gh)"
else
  echo "$(date +%F): scioperi non mandati (il Ministero non ha risposto)"
fi
/opt/homebrew/bin/python3.12 -m redazione
