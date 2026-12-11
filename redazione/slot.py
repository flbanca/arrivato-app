"""Trova il giorno libero nella coda di Instagram per ogni evento che entra."""
from datetime import date, datetime, timedelta

from redazione.modello import Proposta

FEED = {"feed", "carousel", "reel"}


def _occupati(coda: dict) -> tuple[set[date], set[date]]:
    feed, storie = set(), set()
    for p in coda.get("posts", []):
        if p.get("status") == "skipped":
            continue
        g = datetime.fromisoformat(p["publish_at"]).date()   # l'offset è già quello di Roma
        (storie if p.get("type") == "story" else feed if p.get("type") in FEED else set()).add(g)
    return feed, storie


def assegna(proposte: list[Proposta], coda: dict, oggi: date, giorni: int = 10) -> None:
    feed, storie = _occupati(coda)
    ultimo = oggi + timedelta(days=giorni)
    for p in proposte:
        if p.stato == "avviso":
            p.giorno, p.formato = None, "avviso"
        elif p.stato != "entra":
            p.giorno, p.formato = None, "da decidere"
    for p in sorted((p for p in proposte if p.stato == "entra"), key=lambda p: (p.candidato.inizio, p.candidato.id)):
        inizio = max(p.candidato.inizio, oggi)
        scelto = None
        for g in (inizio - timedelta(days=1), inizio):
            if oggi + timedelta(days=1) <= g <= ultimo and g not in feed:
                scelto = g
                break
        if scelto:
            feed.add(scelto)
            p.giorno, p.formato = scelto, "post"
        elif oggi <= inizio <= ultimo and inizio not in storie:
            storie.add(inizio)
            p.giorno, p.formato = inizio, "storia"
        else:
            p.giorno, p.formato = None, "consiglio"
