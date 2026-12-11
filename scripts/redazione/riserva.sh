#!/bin/zsh
# Riserva delle 8:30 di Redazione: se nessuna sessione ha letto le proposte di oggi, manda un iMessage.
set -eu
CLONE="$HOME/Developer/arrivato-redazione"
cd "$CLONE"
/opt/homebrew/bin/python3.12 -m redazione.riserva
