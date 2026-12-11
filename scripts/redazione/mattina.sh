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
/opt/homebrew/bin/python3.12 -m redazione
