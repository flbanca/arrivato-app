"""Fonte: mostre ed eventi dei Musei Reali di Torino (calendario iCal del sito, plugin Events Manager)."""
import re
from datetime import date, timedelta

from redazione.comune import leggi_ical_tutti, prezzo
from redazione.luoghi_fissi import MUSEI_REALI
from redazione.modello import Candidato
from redazione.rete import ErroreFonte

URL = "https://museireali.cultura.gov.it/?ical=1"
NOME_FONTE = "Musei Reali"


def _categorie(grezze: tuple[str, ...]) -> tuple[str, ...]:
    """«Mostre», «Mostra Sale» → «Mostra»; «Attività educative» → «Laboratorio»; il resto non serve ai filtri."""
    out = []
    for c in grezze:
        if c.lower().startswith("mostr"):
            out.append("Mostra")
        elif "educativ" in c.lower():
            out.append("Laboratorio")
        elif c.lower() in ("convegno", "conferenza"):
            out.append("Conferenza")
    return tuple(dict.fromkeys(out)) or ("Museo",)


def leggi_calendario(testo: str, oggi: date, giorni: int = 10) -> list[Candidato]:
    ultimo = oggi + timedelta(days=giorni)
    eventi = leggi_ical_tutti(testo)
    if not eventi:
        raise ErroreFonte("Musei Reali: calendario senza eventi (ha cambiato forma?)")
    out = []
    for ev in eventi:
        if not ev["inizio"] or ev["fine"] < oggi or ev["inizio"] > ultimo:
            continue
        numero = re.sub(r"\D", "", ev["uid"].split("@")[0]) or ev["uid"]
        titolo = ev["titolo"]                 # il sito scrive molti titoli in maiuscolo: li lasciamo come sono
        out.append(Candidato(
            id=f"museireali-{numero}", titolo=titolo, inizio=ev["inizio"], fine=ev["fine"], ora=ev["ora"],
            luogo=ev["luogo"] or "Musei Reali, piazzetta Reale 1", coordinate=MUSEI_REALI, prezzo=prezzo(ev["testo"]),
            categorie=_categorie(ev["categorie"]), fonte_nome=NOME_FONTE, fonte_url=ev["url"] or URL, testo=ev["testo"]))
    return out


def leggi(scarica, oggi: date, giorni: int = 10) -> list[Candidato]:
    return leggi_calendario(scarica(URL).decode("utf-8"), oggi, giorni)
