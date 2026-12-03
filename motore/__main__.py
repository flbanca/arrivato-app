# motore/__main__.py
import argparse
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from .build import build, controlla
from .errori import SchedaError
from .feed import FeedError


def main() -> int:
    ap = argparse.ArgumentParser(prog="python3 -m motore")
    sub = ap.add_subparsers(dest="comando", required=True)
    b = sub.add_parser("build", help="costruisce il sito")
    b.add_argument("--out", default="_site")
    b.add_argument("--adesso", help="data e ora di Torino per provare il sito (per esempio 2026-12-10T05:00)")
    sub.add_parser("check", help="controlla le schede senza scrivere niente")
    args = ap.parse_args()
    adesso = None
    if args.comando == "build":
        try:
            if args.adesso:
                adesso = datetime.fromisoformat(args.adesso)
                if adesso.tzinfo is None:
                    adesso = adesso.replace(tzinfo=ZoneInfo("Europe/Rome"))
                else:
                    adesso = adesso.astimezone(ZoneInfo("Europe/Rome"))
            else:
                adesso = datetime.now(ZoneInfo("Europe/Rome"))
        except ValueError:
            print(f"--adesso non è una data valida: {args.adesso!r} (esempio: 2026-12-10T05:00)", file=sys.stderr)
            return 1
    radice = Path(__file__).resolve().parent.parent
    try:
        if args.comando == "check":
            avvisi = controlla(radice)
        else:
            avvisi = build(radice, radice / args.out, adesso)
    except (SchedaError, FeedError) as e:
        print(f"Errore nelle schede:\n{e}", file=sys.stderr)
        return 1
    for a in avvisi:
        print(f"Attenzione: {a}", file=sys.stderr)
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
