import json
import math
from pathlib import Path
from typing import NamedTuple

RAGGIO_TERRA_M = 6_371_000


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
    def __init__(self, fermate: dict[str, Fermata]):
        self._fermate = fermate
        self._linee = {l for f in fermate.values() for l in f.linee}

    @classmethod
    def da_righe(cls, righe: list[dict]) -> "Gtfs":
        return cls({str(r["c"]): Fermata(str(r["c"]), r["n"], tuple(r.get("l", [])), dict(r.get("d", {})),
                                         r.get("a"), r.get("o")) for r in righe})

    @classmethod
    def da_file(cls, path: Path) -> "Gtfs":
        return cls.da_righe(json.loads(path.read_text(encoding="utf-8")))

    def fermata(self, codice: str) -> Fermata | None:
        return self._fermate.get(codice)

    def linea_esiste(self, linea: str) -> bool:
        return linea in self._linee

    def vicine(self, punto: tuple[float, float], raggio_m: float = 400, massimo: int = 6) -> list[tuple[Fermata, float]]:
        """Fermate con linee entro raggio_m, per distanza e poi per codice; al massimo `massimo`."""
        trovate = []
        for f in self._fermate.values():
            if f.lat is None or f.lon is None or not f.linee:
                continue
            d = distanza_m(punto, (f.lat, f.lon))
            if d <= raggio_m:
                trovate.append((f, d))
        trovate.sort(key=lambda x: (x[1], x[0].codice))
        return trovate[:massimo]
