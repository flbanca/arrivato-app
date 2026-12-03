# motore/indici.py
import re
from datetime import date
from .errori import SchedaError
from .archivio import categorie_usate, zone_usate
from .gtfs import Gtfs
from .luogo import Luogo
from .pagine import BASE
from .testo import testo_semplice

def sitemap(luoghi: list[Luogo], statiche: list[dict], oggi: date) -> str:
    voci = [(f"{BASE}{p['percorso']}", p["lastmod"]) for p in statiche]
    ultimo = max((l.ultimo_controllo for l in luoghi), default=oggi)
    voci.append((f"{BASE}come-arrivare/", ultimo))
    for c in categorie_usate(luoghi):
        voci.append((f"{BASE}come-arrivare/{c}/", max(l.ultimo_controllo for l in luoghi if l.categoria == c)))
    for z in zone_usate(luoghi):
        voci.append((f"{BASE}come-arrivare/zona/{z}/", max(l.ultimo_controllo for l in luoghi if l.zona == z)))
    voci += [(f"{BASE}come-arrivare/{l.slug}.html", l.ultimo_controllo) for l in sorted(luoghi, key=lambda x: x.slug)]
    righe = "\n".join(f"  <url><loc>{u}</loc><lastmod>{d.isoformat()}</lastmod></url>" for u, d in voci)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{righe}\n</urlset>\n'

BLOCCO = re.compile(r"(<!-- guide:inizio -->\n).*?(<!-- guide:fine -->)", re.S)

def aggiorna_llms(testo: str, luoghi: list[Luogo], gtfs: Gtfs) -> str:
    if not BLOCCO.search(testo):
        raise SchedaError("mancano i marcatori <!-- guide:inizio --> e <!-- guide:fine -->", "llms.txt")
    righe = "".join(f"- [{l.nome}]({BASE}come-arrivare/{l.slug}.html): {' '.join(testo_semplice(l.risposta, gtfs).split())}\n"
                    for l in sorted(luoghi, key=lambda x: x.slug))
    return BLOCCO.sub(lambda m: m.group(1) + righe + m.group(2), testo)
