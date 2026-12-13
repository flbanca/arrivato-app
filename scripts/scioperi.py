"""Legge le fonti degli scioperi e scrive _scioperi.json per il build del sito (issue flbanca/arrivato#302).

Uso: python scripts/scioperi.py [--out _scioperi.json]

Fonti: RSS ufficiale del Ministero dei Trasporti e canale pubblico degli avvisi GTT. Se una fonte non
risponde, riusa la sua ultima lettura buona, presa dal sito pubblicato (arriva-to.it/scioperi/dati.json).
Non fallisce mai il workflow: nel caso peggiore la pagina dice che l'elenco non è leggibile.
"""
import argparse
import json
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from motore.scioperi import FILE_DATI, GTT_CANALE, MIT_RSS, ROMA, componi  # noqa: E402

UA = "arrivaTO-site/1.0 (unofficial; +https://arriva-to.it/)"
PUBBLICATO = "https://arriva-to.it/scioperi/dati.json"


def scarica(url: str) -> str | None:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.read().decode("utf-8", errors="replace")
    except Exception as err:  # una fonte giù non deve fermare il sito
        print(f"scioperi: {url} non risponde ({err})", file=sys.stderr)
        return None


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--out", default=FILE_DATI)
    x = a.parse_args()
    rss = scarica(MIT_RSS)
    canale = scarica(GTT_CANALE)
    precedente = None
    if rss is None or canale is None:
        testo = scarica(PUBBLICATO)
        try:
            precedente = json.loads(testo) if testo else None
        except ValueError:
            precedente = None
    dati = componi(rss, canale, datetime.now(ROMA), precedente)
    Path(x.out).write_text(json.dumps(dati, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    n = len(dati["scioperi"]) if dati["scioperi"] is not None else "?"
    print(f"scioperi: {n} a Torino, {len(dati['avvisi'])} avvisi GTT; fonti {dati['fonti']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
