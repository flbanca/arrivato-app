#!/usr/bin/env python3
"""Scrive dati/passaggi.json dal GTFS di GTT: quante volte al giorno ogni linea passa a ogni fermata.

Uso: python3 scripts/passaggi_da_gtfs.py cartella_gtfs [lunedì AAAA-MM-GG] [dati/passaggi.json]
La cartella deve contenere routes.txt, trips.txt, stop_times.txt, stops.txt, calendar.txt e calendar_dates.txt
(da https://www.gtt.to.it/open_data/gtt_gtfs.zip). Si rilancia a mano quando GTT cambia il GTFS,
come dati/fermate.json e dati/linee.json.

Conta i passaggi di ogni giorno di una settimana normale (lunedì-domenica, senza feste) e tiene il giorno con più
passaggi: così una linea che gira solo la domenica non sembra rara. Il motore la usa per togliere dal riquadro
«Le fermate vicine» le linee che passano poche volte al giorno (motore/posto.py, PASSAGGI_MINIMI).

Uscita: {"settimana": "AAAA-MM-GG", "passaggi": {codice fermata: {linea: passaggi nel giorno più pieno}}}
"""
import csv
import json
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

GIORNI = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
SETTIMANA = "2027-01-18"     # una settimana senza feste dentro il GTFS di dicembre 2026


def servizi_attivi(calendario: list[dict], eccezioni: list[dict], giorno: date) -> set[str]:
    """I service_id che girano quel giorno: calendar.txt più le eccezioni di calendar_dates.txt."""
    k = giorno.strftime("%Y%m%d")
    attivi = {c["service_id"] for c in calendario
              if c["start_date"] <= k <= c["end_date"] and c[GIORNI[giorno.weekday()]] == "1"}
    for e in eccezioni:
        if e["date"] == k:
            (attivi.add if e["exception_type"] == "1" else attivi.discard)(e["service_id"])
    return attivi


def conta(passaggi_righe, corse: dict[str, tuple[str, str]], codici: dict[str, str],
          servizi_per_giorno: list[set[str]]) -> dict[str, dict[str, int]]:
    """passaggi_righe: (trip_id, stop_id) da stop_times.txt; corse: trip_id → (linea, service_id);
    codici: stop_id → codice della fermata. Torna, per fermata e linea, i passaggi del giorno più pieno."""
    per_giorno = [defaultdict(lambda: defaultdict(int)) for _ in servizi_per_giorno]
    for trip_id, stop_id in passaggi_righe:
        linea, servizio = corse.get(trip_id, (None, None))
        codice = codici.get(stop_id)
        if linea is None or codice is None:
            continue
        for i, attivi in enumerate(servizi_per_giorno):
            if servizio in attivi:
                per_giorno[i][codice][linea] += 1
    risultato: dict[str, dict[str, int]] = {}
    for giorno in per_giorno:
        for codice, linee in giorno.items():
            for linea, n in linee.items():
                r = risultato.setdefault(codice, {})
                r[linea] = max(r.get(linea, 0), n)
    return {c: dict(sorted(l.items())) for c, l in sorted(risultato.items(), key=lambda x: (len(x[0]), x[0]))}


def _leggi(cartella: Path, nome: str) -> list[dict]:
    with open(cartella / nome, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__, file=sys.stderr)
        return 2
    cartella = Path(argv[0])
    lunedi = date.fromisoformat(argv[1] if len(argv) > 1 else SETTIMANA)
    if lunedi.weekday() != 0:
        print("la settimana deve partire da un lunedì", file=sys.stderr)
        return 2
    uscita = Path(argv[2]) if len(argv) > 2 else Path(__file__).resolve().parent.parent / "dati" / "passaggi.json"
    linee = {r["route_id"]: r["route_short_name"] for r in _leggi(cartella, "routes.txt")}
    corse = {r["trip_id"]: (linee[r["route_id"]], r["service_id"]) for r in _leggi(cartella, "trips.txt")}
    codici = {r["stop_id"]: r.get("stop_code") or r["stop_id"] for r in _leggi(cartella, "stops.txt")}
    calendario, eccezioni = _leggi(cartella, "calendar.txt"), _leggi(cartella, "calendar_dates.txt")
    servizi = [servizi_attivi(calendario, eccezioni, lunedi + timedelta(days=i)) for i in range(7)]
    with open(cartella / "stop_times.txt", encoding="utf-8-sig", newline="") as f:
        dati = conta(((r["trip_id"], r["stop_id"]) for r in csv.DictReader(f)), corse, codici, servizi)
    uscita.write_text(json.dumps({"settimana": lunedi.isoformat(), "passaggi": dati},
                                 ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{uscita}: {len(dati)} fermate, settimana dal {lunedi.isoformat()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
