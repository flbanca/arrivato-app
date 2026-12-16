import json
import math
from pathlib import Path
from typing import NamedTuple

RAGGIO_TERRA_M = 6_371_000
# Passaggi al giorno: sotto, una linea non si mostra tra le fermate vicine (il 94 alle OGR ne fa 3).
PASSAGGI_MINIMI = 10


class Fermata(NamedTuple):
    codice: str
    nome: str
    linee: tuple[str, ...]
    direzioni: dict[str, str]
    lat: float | None = None
    lon: float | None = None


def distanza_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distanza in linea d'aria in metri (formula dell'haversine)."""
    f1, f2 = math.radians(a[0]), math.radians(b[0])
    df = f2 - f1
    dl = math.radians(b[1] - a[1])
    h = math.sin(df / 2) ** 2 + math.cos(f1) * math.cos(f2) * math.sin(dl / 2) ** 2
    return 2 * RAGGIO_TERRA_M * math.asin(math.sqrt(h))


def metri_mostrati(m: float) -> int:
    """Arrotonda ai 50 m (mezzo arrotonda in su), minimo 50: è il numero che legge chi va a piedi."""
    return max(50, int(m / 50 + 0.5) * 50)


class Gtfs:
    def __init__(self, fermate: dict[str, Fermata], passaggi: dict[str, dict[str, int]] | None = None):
        self._fermate = fermate
        self._linee = {l for f in fermate.values() for l in f.linee}
        # Passaggi al giorno per fermata e linea (dati/passaggi.json); una fermata assente non si filtra.
        self._passaggi = passaggi or {}

    @classmethod
    def da_righe(cls, righe: list[dict], passaggi: dict[str, dict[str, int]] | None = None) -> "Gtfs":
        return cls({str(r["c"]): Fermata(str(r["c"]), r["n"], tuple(r.get("l", [])), dict(r.get("d", {})),
                                         r.get("a"), r.get("o")) for r in righe}, passaggi)

    @classmethod
    def da_file(cls, path: Path) -> "Gtfs":
        """Legge le fermate e, se c'è accanto, dati/passaggi.json (scripts/passaggi_da_gtfs.py)."""
        file_passaggi = path.with_name("passaggi.json")
        passaggi = json.loads(file_passaggi.read_text(encoding="utf-8"))["passaggi"] if file_passaggi.exists() else None
        return cls.da_righe(json.loads(path.read_text(encoding="utf-8")), passaggi)

    def _linee_frequenti(self, f: Fermata, minimo: int) -> tuple[str, ...]:
        conti = self._passaggi.get(f.codice)
        if not minimo or conti is None:
            return f.linee
        return tuple(l for l in f.linee if conti.get(l, 0) >= minimo)

    def passaggi(self, codice: str, linea: str) -> int | None:
        """Passaggi al giorno della linea alla fermata; None se per la fermata non ci sono dati."""
        conti = self._passaggi.get(codice)
        return None if conti is None else conti.get(linea, 0)

    def fermata(self, codice: str) -> Fermata | None:
        return self._fermate.get(codice)

    def linea_esiste(self, linea: str) -> bool:
        return linea in self._linee

    def vicine(self, punto: tuple[float, float], raggio_m: float = 400, massimo: int = 6,
               minimo_passaggi: int = 0) -> list[tuple[Fermata, float]]:
        """Fermate con linee entro raggio_m, per distanza e poi per codice; al massimo `massimo`.

        Con minimo_passaggi, ogni fermata tiene solo le linee che ci passano almeno tante volte al giorno
        e sparisce se non gliene resta nessuna."""
        trovate = []
        for f in self._fermate.values():
            if f.lat is None or f.lon is None:
                continue
            linee = self._linee_frequenti(f, minimo_passaggi)
            if not linee:
                continue
            d = distanza_m(punto, (f.lat, f.lon))
            if d <= raggio_m:
                trovate.append((f._replace(linee=linee), d))
        trovate.sort(key=lambda x: (x[1], x[0].codice))
        return trovate[:massimo]
