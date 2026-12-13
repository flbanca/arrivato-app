#!/usr/bin/env python3
"""Scrive dati/linee.json dal GTFS di GTT (licenza non commerciale), per le pagine /linee/ (issue flbanca/arrivato#310).

Uso: python3 scripts/linee_da_gtfs.py cartella_gtfs [dati/linee.json]
La cartella deve contenere routes.txt, trips.txt, stop_times.txt e stops.txt
(scaricati da https://www.gtt.to.it/open_data/gtt_gtfs.zip). Si rilancia a mano quando GTT cambia il GTFS,
come dati/fermate.json.

Per ogni linea urbana, suburbana (U) o extraurbana (E) e per ogni direzione prende il percorso principale:
la sequenza di fermate fatta dal maggior numero di corse. Il capolinea è la meta più frequente di quelle corse,
scritta come nei dati delle fermate («San Salvario», non «SAN SALVARIO, CORSO D'AZEGLIO»).

Uscita: {"linee": [{"n", "id", "t", "nome", "dir": [{"verso", "f": [numeri]}]}], "nomi": {numero: nome}}
"""
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

LOWER = {"di", "del", "della", "delle", "dei", "degli", "dello", "da", "dal", "dalla", "e", "al",
         "alla", "alle", "ai", "agli", "a", "in", "per", "sul", "sulla", "con", "lo", "la", "le"}
ROMAN = re.compile(r"^[IVXLC]+$")
NOT_A_PLACE = re.compile(r"^$|^LINEA\b|^\d|\bNAVETTA\b|\bPROLUNGATO\b|^SCOLASTICO\b", re.IGNORECASE)


def pretty(raw: str) -> str:
    """Come scripts/build_stops_geo.py dell'app: «PIAZZA CASTELLO» → «Piazza Castello», «Universita'» → «Università»."""
    words = []
    for i, w in enumerate(raw.strip().split()):
        low = w.lower()
        if ROMAN.match(w) or re.match(r"^[A-Z]?\d", w):
            words.append(w)
        elif i > 0 and low in LOWER:
            words.append(low)
        elif "'" in w:
            words.append("'".join(p[:1].upper() + p[1:].lower() for p in w.split("'")))
        else:
            words.append(low[:1].upper() + low[1:])
    text = " ".join(words)
    for plain, accented in zip("aeiouAEIOU", "àèìòùÀÈÌÒÙ"):
        text = re.sub(plain + r"'(?=\s|$|[,.)-])", accented, text)
    return text


def meta(headsign: str, nome_ultima: str) -> str:
    """La meta di una corsa: il cartello senza la via; il nome dell'ultima fermata se il cartello non è un posto."""
    testa = headsign.split(",")[0].strip()
    if NOT_A_PLACE.search(testa):
        return re.sub(r"\s+Cap$", "", nome_ultima)
    return pretty(testa)


def tipo(route_type: str, agency: str) -> str:
    if route_type == "1":
        return "metro"
    if route_type == "0":
        return "tram"
    return "extra" if agency == "E" else "bus"


def nome_lungo(testo: str) -> str:
    """Il nome GTT della linea, senza i segnaposto vuoti («None - Alpignano» → «Alpignano»)."""
    parti = [p.strip() for p in testo.split(" - ") if p.strip() and p.strip() != "None"]
    return " – ".join(parti)


def principale(corse: list[tuple[tuple[str, ...], str]]) -> tuple[tuple[str, ...], str] | None:
    """corse: [(sequenza di numeri di fermata, meta)]. La sequenza più frequente (a parità, la più lunga, poi la prima
    in ordine) e la meta più frequente tra le sue corse."""
    conta = Counter(s for s, _ in corse if len(s) >= 2)
    if not conta:
        return None
    seq = min(conta, key=lambda s: (-conta[s], -len(s), s))
    mete = Counter(m for s, m in corse if s == seq and m)
    return seq, (min(mete, key=lambda m: (-mete[m], m)) if mete else "")


def natural(line: str):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", line)]


def riassumi(routes: list[dict], trips: list[dict], fermate_per_corsa: dict[str, list[str]],
             nomi: dict[str, str]) -> dict:
    """routes/trips: righe dei file GTFS; fermate_per_corsa: trip_id → numeri di fermata in ordine; nomi: numero → nome."""
    linee = {r["route_id"]: r for r in routes if r["agency_id"] in ("U", "E")}
    per_direzione: dict[tuple[str, str], list] = defaultdict(list)
    for t in trips:
        seq = tuple(fermate_per_corsa.get(t["trip_id"], ()))
        if t["route_id"] not in linee or not seq:
            continue
        per_direzione[(t["route_id"], t["direction_id"] or "0")].append((seq, meta(t["trip_headsign"], nomi.get(seq[-1], ""))))
    uscita, usate = [], set()
    for rid, r in linee.items():
        direzioni = []
        for d in ("0", "1"):
            scelta = principale(per_direzione.get((rid, d), []))
            if scelta:
                seq, verso = scelta
                direzioni.append({"verso": verso or nomi.get(seq[-1], ""), "f": list(seq)})
                usate.update(seq)
        if direzioni:
            uscita.append({"n": r["route_short_name"].strip(), "id": rid, "t": tipo(r["route_type"], r["agency_id"]),
                           "nome": nome_lungo(r["route_long_name"]), "dir": direzioni})
    uscita.sort(key=lambda x: (natural(x["n"]), x["id"]))
    return {"linee": uscita, "nomi": {c: nomi.get(c, c) for c in sorted(usate, key=natural)}}


def _righe(percorso: Path) -> list[dict]:
    with open(percorso, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main(src: Path, out: Path) -> None:
    routes = _righe(src / "routes.txt")
    trips = _righe(src / "trips.txt")
    codice, nomi = {}, {}
    for s in _righe(src / "stops.txt"):
        c = s["stop_code"].strip()
        if c:
            codice[s["stop_id"]] = c
            nomi[c] = pretty(s["stop_name"].split(" - ", 1)[-1])
    utili = {t["trip_id"] for t in trips}
    tappe: dict[str, list[tuple[int, str]]] = defaultdict(list)
    with open(src / "stop_times.txt", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            c = codice.get(r["stop_id"])
            if c and r["trip_id"] in utili:
                tappe[r["trip_id"]].append((int(r["stop_sequence"]), c))
    fermate_per_corsa = {}
    for trip, lista in tappe.items():
        seq = [c for _, c in sorted(lista)]
        fermate_per_corsa[trip] = [c for i, c in enumerate(seq) if i == 0 or c != seq[i - 1]]
    dati = riassumi(routes, trips, fermate_per_corsa, nomi)
    out.write_text(json.dumps(dati, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{len(dati['linee'])} linee, {len(dati['nomi'])} fermate → {out}")


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) == 3 else Path(__file__).resolve().parent.parent / "dati" / "linee.json")
