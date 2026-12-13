# motore/indici.py
import re
from datetime import date, datetime
from .errori import SchedaError
from .locali_pagine import mesi_in_elenco, nome_mese
from .elenchi import CATEGORIE_LOCALE
from .tempo import ROME
from .archivio import categorie_usate, zone_usate
from .calendario import prossimi, quando
from .evento import Evento
from .gtfs import Gtfs
from .luogo import Luogo
from .pagine import BASE
from .testo import testo_semplice

def sitemap(luoghi: list[Luogo], statiche: list[dict], oggi: date, eventi: list[Evento] = (), locali=None, altre=()) -> str:
    """altre: [(percorso, lastmod)] già pronte, per esempio le pagine delle fermate."""
    voci = [(f"{BASE}{p['percorso']}", p["lastmod"]) for p in statiche]
    ultimo = max((l.ultimo_controllo for l in luoghi), default=oggi)
    voci.append((f"{BASE}come-arrivare/", ultimo))
    for c in categorie_usate(luoghi):
        voci.append((f"{BASE}come-arrivare/{c}/", max(l.ultimo_controllo for l in luoghi if l.categoria == c)))
    for z in zone_usate(luoghi):
        voci.append((f"{BASE}come-arrivare/zona/{z}/", max(l.ultimo_controllo for l in luoghi if l.zona == z)))
    voci += [(f"{BASE}come-arrivare/{l.slug}.html", l.ultimo_controllo) for l in sorted(luoghi, key=lambda x: x.slug)]
    if eventi:
        voci.append((f"{BASE}eventi/", max(x.ultimo_controllo for x in eventi)))
        voci += [(f"{BASE}eventi/{x.slug}.html", x.ultimo_controllo) for x in sorted(eventi, key=lambda x: x.slug)]
    if locali is not None:
        voci.append((f"{BASE}locali/", max((a.ultimo_controllo for a in locali), default=oggi)))
        voci += [(f"{BASE}locali/{a.slug}.html", a.ultimo_controllo) for a in sorted(locali, key=lambda a: a.slug)]
    voci += [(f"{BASE}{p}", d) for p, d in altre]
    righe = "\n".join(f"  <url><loc>{u}</loc><lastmod>{d.isoformat()}</lastmod></url>" for u, d in voci)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{righe}\n</urlset>\n'

BLOCCO = re.compile(r"(<!-- guide:inizio -->\n).*?(<!-- guide:fine -->)", re.S)

BLOCCO_EVENTI = re.compile(r"(<!-- eventi:inizio -->\n).*?(<!-- eventi:fine -->)", re.S)
BLOCCO_LOCALI = re.compile(r"(<!-- locali:inizio -->\n).*?(<!-- locali:fine -->)", re.S)

def aggiorna_llms(testo: str, luoghi: list[Luogo], gtfs: Gtfs, eventi: list[Evento] = (), adesso: datetime | None = None, locali=None) -> str:
    if not BLOCCO.search(testo):
        raise SchedaError("mancano i marcatori <!-- guide:inizio --> e <!-- guide:fine -->", "llms.txt")
    righe = "".join(f"- [{l.nome}]({BASE}come-arrivare/{l.slug}.html): {' '.join(testo_semplice(l.risposta, gtfs).split())}\n"
                    for l in sorted(luoghi, key=lambda x: x.slug))
    testo = BLOCCO.sub(lambda m: m.group(1) + righe + m.group(2), testo)
    if not BLOCCO_EVENTI.search(testo):
        raise SchedaError("mancano i marcatori <!-- eventi:inizio --> e <!-- eventi:fine -->", "llms.txt")
    non_conclusi = prossimi(list(eventi), adesso) if adesso is not None else sorted(eventi, key=lambda x: (x.inizio, x.slug))
    righe_ev = "".join(f"- [{x.nome}]({BASE}eventi/{x.slug}.html): {quando(x)}, {x.luogo.nome}.\n" for x in non_conclusi)
    testo = BLOCCO_EVENTI.sub(lambda m: m.group(1) + righe_ev + m.group(2), testo)
    if locali is None:
        return testo
    if not BLOCCO_LOCALI.search(testo):
        raise SchedaError("mancano i marcatori <!-- locali:inizio --> e <!-- locali:fine -->", "llms.txt")
    oggi = (adesso or datetime.now(ROME)).astimezone(ROME).date()
    righe_lo = "".join(
        f"- [{l.nome}]({BASE}locali/{l.slug}.html): {l.etichetta}, {nome_mese(l.mese)}; "
        f"{CATEGORIE_LOCALE[l.categoria]}, {l.posto.indirizzo}.\n"
        for _, lista in mesi_in_elenco(locali, oggi) for l in lista)
    return BLOCCO_LOCALI.sub(lambda m: m.group(1) + righe_lo + m.group(2), testo)
