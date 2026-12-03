import json
from pathlib import Path
from typing import NamedTuple

class Fermata(NamedTuple):
    codice: str
    nome: str
    linee: tuple[str, ...]
    direzioni: dict[str, str]

class Gtfs:
    def __init__(self, fermate: dict[str, Fermata]):
        self._fermate = fermate
        self._linee = {l for f in fermate.values() for l in f.linee}

    @classmethod
    def da_righe(cls, righe: list[dict]) -> "Gtfs":
        return cls({str(r["c"]): Fermata(str(r["c"]), r["n"], tuple(r.get("l", [])), dict(r.get("d", {}))) for r in righe})

    @classmethod
    def da_file(cls, path: Path) -> "Gtfs":
        return cls.da_righe(json.loads(path.read_text(encoding="utf-8")))

    def fermata(self, codice: str) -> Fermata | None:
        return self._fermate.get(codice)

    def linea_esiste(self, linea: str) -> bool:
        return linea in self._linee
