"""Fonte: eventi in evidenza delle OGR Torino (dati della pagina /eventi/, nel blocco __NEXT_DATA__ del sito).

Il sito mette nella pagina solo gli eventi in evidenza e nel carosello: sono pochi ma sono quelli grandi.
"""
import html
import json
import re
from datetime import date, datetime, timedelta, timezone

from redazione.comune import prezzo
from redazione.luoghi_fissi import OGR
from redazione.modello import Candidato
from redazione.rete import ErroreFonte

URL = "https://ogrtorino.it/eventi/"
NOME_FONTE = "OGR Torino"
MESI = {m: i for i, m in enumerate(["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
                                    "settembre", "ottobre", "novembre", "dicembre"], 1)}
DATA_TESTO = re.compile(r"(\d{1,2}) (" + "|".join(MESI) + r") (\d{4})(?:\s*\|\s*H\s*(\d{1,2})(?:[.:](\d{2}))?)?", re.I)


def dati_pagina(pagina: str) -> dict:
    i = pagina.find("__NEXT_DATA__")
    if i < 0:
        raise ErroreFonte("OGR: manca __NEXT_DATA__ nella pagina (ha cambiato forma?)")
    dati, _ = json.JSONDecoder().raw_decode(pagina[pagina.find("{", i):])
    return dati


def _testo(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def _quando(e: dict) -> tuple[date, date, str | None] | None:
    if e.get("first_date"):
        # Il sito scrive l'ora di Torino come se fosse UTC («H 18.30» → 18:30Z): si legge in UTC.
        a = datetime.fromtimestamp(int(e["first_date"]), timezone.utc)
        b = datetime.fromtimestamp(int(e.get("last_date") or e["first_date"]), timezone.utc)
        ora = a.strftime("%H:%M") if a.date() == b.date() and a.strftime("%H:%M") != "00:00" else None
        return a.date(), b.date(), ora
    m = DATA_TESTO.search(e.get("date") or "")
    if not m:
        return None
    g = date(int(m.group(3)), MESI[m.group(2).lower()], int(m.group(1)))
    return g, g, (f"{int(m.group(4)):02d}:{m.group(5) or '00'}" if m.group(4) else None)


def _categorie(e: dict) -> tuple[str, ...]:
    sotto = (e.get("summary") or "").lower()
    nomi = [c.get("name", "") if isinstance(c, dict) else str(c) for c in e.get("categories") or []]
    if "mostra" in sotto or any(n in ("Arte", "Arti visive") for n in nomi) and (e.get("event_dates_range") == "1"):
        return ("Mostra",)
    if "concerto" in sotto or "musica" in sotto:
        return ("Musica",)
    if "spettacolo" in sotto or "teatro" in sotto:
        return ("Teatro",)
    return tuple(n for n in nomi if n)


def leggi_pagina(pagina: str, oggi: date, giorni: int = 10) -> list[Candidato]:
    props = dati_pagina(pagina).get("props", {})
    eventi = {}
    for chiave in ("featuredEvents", "carouselEvents"):
        for e in props.get(chiave) or []:
            eventi.setdefault(e["id"], e)
    ultimo = oggi + timedelta(days=giorni)
    out = []
    for e in eventi.values():
        q = _quando(e)
        if not q or q[1] < oggi or q[0] > ultimo:
            continue
        testo = _testo(e["description"] if isinstance(e.get("description"), str) else "")
        prezzi = [int(p) for p in e.get("prices") or [] if str(p).isdigit()]
        costo = "pagamento" if prezzi and max(prezzi) > 0 else prezzo(testo)
        link = e.get("link") or f"https://ogrtorino.it/events/{e.get('slug', '')}"
        out.append(Candidato(
            id=f"ogr-{e['id']}", titolo=html.unescape(e.get("title") or "").strip(), inizio=q[0], fine=q[1], ora=q[2],
            luogo="OGR Torino, corso Castelfidardo 22", coordinate=OGR, prezzo=costo, categorie=_categorie(e),
            fonte_nome=NOME_FONTE, fonte_url=link, testo=testo))
    return out


def leggi(scarica, oggi: date, giorni: int = 10) -> list[Candidato]:
    return leggi_pagina(scarica(URL).decode("utf-8"), oggi, giorni)
