"""Dati del motore eventi di Redazione: un evento trovato e la proposta che ne nasce."""
from dataclasses import dataclass, field
from datetime import date


@dataclass(frozen=True)
class Candidato:
    id: str                                  # "comune-21978", "atts-20261212-chocotram"
    titolo: str
    inizio: date                             # giorni a Torino
    fine: date
    ora: str | None                          # "21:00" se la fonte la dà
    luogo: str | None
    coordinate: tuple[float, float] | None
    prezzo: str                              # "gratis", "pagamento" o "?"
    categorie: tuple[str, ...]
    fonte_nome: str
    fonte_url: str
    testo: str = ""                          # descrizione in testo semplice, per i filtri


@dataclass
class Proposta:
    candidato: Candidato
    stato: str                               # "entra", "dubbio", "avviso"
    motivo: str
    fermate: list[dict] = field(default_factory=list)
    giorno: date | None = None
    formato: str = "da decidere"             # "post", "storia", "consiglio", "consiglio e storia", "avviso", "da decidere"


def proposta_in_json(p: Proposta) -> dict:
    c = p.candidato
    return {
        "id": c.id, "titolo": c.titolo, "inizio": c.inizio.isoformat(), "fine": c.fine.isoformat(),
        "ora": c.ora, "luogo": c.luogo, "coordinate": list(c.coordinate) if c.coordinate else None,
        "prezzo": c.prezzo, "categorie": list(c.categorie), "fonte_nome": c.fonte_nome,
        "fonte_url": c.fonte_url, "stato": p.stato, "motivo": p.motivo, "fermate": p.fermate,
        "giorno": p.giorno.isoformat() if p.giorno else None, "formato": p.formato,
    }
