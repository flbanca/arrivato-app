"""Riserva delle 8:30: se nessuna sessione ha letto le proposte di oggi, manda la riga via iMessage.

Uso: python3 -m redazione.riserva [--oggi AAAA-MM-GG] [--stato DIR]

Il numero della owner sta nel file locale `numero` della cartella di stato, mai nel repo.
Senza quel file non manda niente.
"""
import argparse
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

from redazione.mattino import ROMA, STATO, letto, riga

SCRIPT = [
    "on run argv",
    'tell application "Messages" to send (item 1 of argv) to participant (item 2 of argv) '
    "of (1st account whose service type = iMessage)",
    "end run",
]


def manda_imessage(numero: str, testo: str) -> None:
    comando = ["/usr/bin/osascript"]
    for r in SCRIPT:
        comando += ["-e", r]
    subprocess.run(comando + [testo, numero], check=True, timeout=60)


def controlla(stato: Path, oggi: date, manda) -> str:
    if letto(stato, oggi):
        return "letto"
    segno = stato / "letti" / f"{oggi.isoformat()}-riserva"
    if segno.exists():
        return "già mandato"
    f = stato / "numero"
    numero = f.read_text(encoding="utf-8").strip() if f.exists() else ""
    if not numero:
        return "senza numero"
    manda(numero, riga(stato, oggi))
    segno.parent.mkdir(parents=True, exist_ok=True)
    segno.touch()
    return "mandato"


def main(argv=None) -> int:
    a = argparse.ArgumentParser(prog="python3 -m redazione.riserva")
    a.add_argument("--oggi", type=date.fromisoformat, default=None)
    a.add_argument("--stato", type=Path, default=STATO)
    x = a.parse_args(argv)
    oggi = x.oggi or datetime.now(ROMA).date()
    print(f"{oggi}: riserva {controlla(x.stato, oggi, manda_imessage)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
