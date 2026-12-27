"""Uso:
  python3 -m studio immagine <dati.json> <uscita.jpg>
  python3 -m studio carosello <dati.json> <prefisso senza numero>
  python3 -m studio reel <pagina.html> <uscita.mp4> --secondi 14.5 [--fps 30]
"""
import argparse
import json
import sys
from pathlib import Path

from studio.render import rendi_carosello, rendi_immagine, rendi_reel


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python3 -m studio")
    sub = p.add_subparsers(dest="cosa", required=True)
    i = sub.add_parser("immagine")
    i.add_argument("dati", type=Path)
    i.add_argument("uscita", type=Path)
    c = sub.add_parser("carosello")
    c.add_argument("dati", type=Path)
    c.add_argument("prefisso", type=Path)
    r = sub.add_parser("reel")
    r.add_argument("pagina", type=Path)
    r.add_argument("uscita", type=Path)
    r.add_argument("--secondi", type=float, required=True)
    r.add_argument("--fps", type=int, default=30)
    a = p.parse_args(argv)
    try:
        if a.cosa == "immagine":
            print(rendi_immagine(json.loads(a.dati.read_text(encoding="utf-8")), a.uscita))
        elif a.cosa == "carosello":
            for f in rendi_carosello(json.loads(a.dati.read_text(encoding="utf-8")), a.prefisso):
                print(f)
        else:
            print(rendi_reel(a.pagina, a.uscita, a.secondi, a.fps))
    except ValueError as e:
        print(e, file=sys.stderr)
        return 1
    return 0


sys.exit(main())
