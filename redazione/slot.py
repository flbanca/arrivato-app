"""Trova il giorno libero nella coda di Instagram per ogni evento che entra.

Biblioteche civiche e Case del quartiere (dal 18/12/2026): niente post, ma consiglio nell'app più una storia,
il giorno dell'evento o quello prima, se quel giorno non c'è già un'altra storia.
"""
from datetime import date, datetime, timedelta

from redazione.filtro import CASE_DEL_QUARTIERE
from redazione.modello import Proposta

FEED = {"feed", "carousel", "reel"}
SOLO_STORIE = CASE_DEL_QUARTIERE | {"Biblioteche civiche"}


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
        elif p.candidato.fonte_nome in SOLO_STORIE:
            p.giorno, p.formato = None, "consiglio"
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
    # Dopo gli eventi che entrano, così i loro giorni di storia restano a loro.
    quartiere = (p for p in proposte if p.formato == "consiglio" and p.candidato.fonte_nome in SOLO_STORIE)
    for p in sorted(quartiere, key=lambda p: (p.candidato.inizio, p.candidato.id)):
        inizio = max(p.candidato.inizio, oggi)
        for g in (inizio, inizio - timedelta(days=1)):
            if oggi <= g <= ultimo and g not in storie:
                storie.add(g)
                p.giorno, p.formato = g, "consiglio e storia"
                break
