"""Trova il giorno libero nella coda di Instagram per ogni evento che entra.

Post: il giorno prima dell'evento o, se è pieno, il giorno stesso; un post al giorno.
Storie (dal 18/12/2026): sempre il giorno prima dell'evento, mai poche ore prima, e senza limite al giorno.
Biblioteche civiche e Case del quartiere non diventano mai post: consiglio nell'app più la storia del giorno prima.
"""
from datetime import date, datetime, timedelta

from redazione.filtro import CASE_DEL_QUARTIERE
from redazione.modello import Proposta

FEED = {"feed", "carousel", "reel"}
SOLO_STORIE = CASE_DEL_QUARTIERE | {"Biblioteche civiche"}


def _feed_occupati(coda: dict) -> set[date]:
    feed = set()
    for p in coda.get("posts", []):
        if p.get("status") != "skipped" and p.get("type") in FEED:
            feed.add(datetime.fromisoformat(p["publish_at"]).date())   # l'offset è già quello di Roma
    return feed


def _giorno_storia(p: Proposta, oggi: date, ultimo: date) -> date | None:
    """Il giorno prima dell'evento, se non è già passato; un evento di oggi non ha storia."""
    g = p.candidato.inizio - timedelta(days=1)
    return g if oggi <= g <= ultimo else None


def assegna(proposte: list[Proposta], coda: dict, oggi: date, giorni: int = 10) -> None:
    feed = _feed_occupati(coda)
    ultimo = oggi + timedelta(days=giorni)
    for p in proposte:
        if p.stato == "avviso":
            p.giorno, p.formato = None, "avviso"
        elif p.candidato.fonte_nome in SOLO_STORIE:
            g = _giorno_storia(p, oggi, ultimo)
            p.giorno, p.formato = (g, "consiglio e storia") if g else (None, "consiglio")
        elif p.stato != "entra":
            p.giorno, p.formato = None, "da decidere"
    for p in sorted((p for p in proposte if p.stato == "entra" and p.candidato.fonte_nome not in SOLO_STORIE),
                    key=lambda p: (p.candidato.inizio, p.candidato.id)):
        inizio = max(p.candidato.inizio, oggi)
        scelto = None
        for g in (inizio - timedelta(days=1), inizio):
            if oggi + timedelta(days=1) <= g <= ultimo and g not in feed:
                scelto = g
                break
        storia = _giorno_storia(p, oggi, ultimo)
        if scelto:
            feed.add(scelto)
            p.giorno, p.formato = scelto, "post"
        elif storia:
            p.giorno, p.formato = storia, "storia"
        else:
            p.giorno, p.formato = None, "consiglio"
