"""Una pagina per ogni fermata GTT con almeno una linea: /fermate/<numero>/ (issue flbanca/arrivato#303).

Dati da dati/fermate.json (numero, nome, via, coordinate, linee, direzioni). Ogni pagina ha la casella degli arrivi
già aperta su quella fermata, le linee con la direzione e le fermate vicine. L'indice /fermate/ è diviso per lettera.
"""
import math
import re
import unicodedata
from collections import defaultdict
from typing import NamedTuple

from .arrivi import riquadro
from .gtfs import distanza_m, metri_mostrati
from .layout import BASE, briciole_jsonld, con_arrivato, e, head, jsonld, link_esterno, piede, testata

RAGGIO_VICINE_M = 400
MASSIMO_VICINE = 6
CELLA_GRADI = 0.005  # circa 550 m in latitudine a Torino: bastano le 9 celle intorno per 400 m


class PaginaFermata(NamedTuple):
    codice: str
    nome: str
    via: str
    lat: float | None
    lon: float | None
    linee: tuple[str, ...]
    direzioni: dict[str, str]


def pubblicabili(righe: list[dict]) -> list[PaginaFermata]:
    """Fermate con un numero valido e almeno una linea, una per numero, in ordine di numero."""
    viste: set[str] = set()
    fermate = []
    for r in righe:
        codice = str(r.get("c") or "").strip()
        linee = tuple(r.get("l") or ())
        if not re.fullmatch(r"\d{1,6}", codice) or not linee or codice in viste:
            continue
        viste.add(codice)
        fermate.append(PaginaFermata(codice, (r.get("n") or codice).strip(), (r.get("h") or "").strip(),
                                     r.get("a"), r.get("o"), linee, dict(r.get("d") or {})))
    return sorted(fermate, key=lambda f: (len(f.codice), f.codice))


def vicine_tutte(fermate: list[PaginaFermata]) -> dict[str, list[tuple[PaginaFermata, int]]]:
    """Per ogni fermata, le altre entro 400 m (al massimo 6), per distanza e poi per numero; metri arrotondati ai 50."""
    griglia: dict[tuple[int, int], list[PaginaFermata]] = defaultdict(list)
    cella = lambda f: (math.floor(f.lat / CELLA_GRADI), math.floor(f.lon / CELLA_GRADI))
    con_punto = [f for f in fermate if f.lat is not None and f.lon is not None]
    for f in con_punto:
        griglia[cella(f)].append(f)
    risultato: dict[str, list[tuple[PaginaFermata, int]]] = {f.codice: [] for f in fermate}
    for f in con_punto:
        cx, cy = cella(f)
        trovate = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for g in griglia.get((cx + dx, cy + dy), ()):
                    if g.codice == f.codice:
                        continue
                    d = distanza_m((f.lat, f.lon), (g.lat, g.lon))
                    if d <= RAGGIO_VICINE_M:
                        trovate.append((d, g))
        trovate.sort(key=lambda x: (x[0], len(x[1].codice), x[1].codice))
        risultato[f.codice] = [(g, metri_mostrati(d)) for d, g in trovate[:MASSIMO_VICINE]]
    return risultato


def verso(f: PaginaFermata) -> str:
    """«verso Rivoli» o «verso Rivoli e Collegno»: distingue le due fermate con lo stesso nome ai lati della strada."""
    mete = []
    for linea in f.linee:
        m = (f.direzioni.get(linea) or "").strip()
        if m and m not in mete:
            mete.append(m)
    if not mete:
        return ""
    return "verso " + (mete[0] if len(mete) == 1 else f"{mete[0]} e {mete[1]}" if len(mete) == 2 else f"{mete[0]}, {mete[1]} e altre")


def _linee_testo(linee: tuple[str, ...]) -> str:
    nomi = list(linee)
    if len(nomi) == 1:
        return "la linea " + nomi[0]
    return "le linee " + ", ".join(nomi[:-1]) + " e " + nomi[-1]


def titolo(f: PaginaFermata) -> str:
    return f"Fermata {f.codice} {f.nome}: arrivi in tempo reale – arrivaTO"


def descrizione(f: PaginaFermata) -> str:
    dove = f" ({f.via})" if f.via else ""
    return (f"Quando passano {_linee_testo(f.linee)} alla fermata {f.codice} {f.nome}{dove} a Torino: "
            f"arrivi di bus e tram GTT in tempo reale. App non ufficiale.")


def lettera(nome: str) -> str:
    """La lettera dell'indice: la prima lettera senza accenti, «0-9» per i nomi che iniziano con un numero."""
    pulito = unicodedata.normalize("NFD", nome).encode("ascii", "ignore").decode().strip().lower()
    for ch in pulito:
        if ch.isalpha():
            return ch
        if ch.isdigit():
            return "0-9"
    return "0-9"


def _mappa(f: PaginaFermata) -> str:
    if f.lat is None or f.lon is None:
        return ""
    url = f"https://www.openstreetmap.org/?mlat={f.lat:.5f}&mlon={f.lon:.5f}#map=18/{f.lat:.5f}/{f.lon:.5f}"
    return f'        <p class="fermata-mappa">{link_esterno(url, "Apri sulla mappa")}</p>\n'


def _chip(linea: str, linee_pagine: dict[str, str]) -> str:
    href = linee_pagine.get(linea)
    if href:
        return f'<a class="line" href="{e(href)}" aria-label="Linea {e(linea)}, percorso e fermate">{e(linea)}</a>'
    return f'<span class="line">{e(linea)}</span>'


def pagina_fermata(f: PaginaFermata, vicine: list[tuple[PaginaFermata, int]], linee_pagine: dict[str, str] | None = None) -> str:
    """linee_pagine: nome della linea → indirizzo della sua pagina /linee/; le linee senza pagina restano testo."""
    linee_pagine = linee_pagine or {}
    percorso = f"fermate/{f.codice}/"
    voci = [("Fermate", "/fermate/"), (f"Fermata {f.codice}", f"/{percorso}")]
    fermata_ld = {"@context": "https://schema.org", "@type": "BusStop", "name": f"{f.nome} (fermata {f.codice})",
                  "identifier": f.codice, "url": BASE + percorso}
    if f.via:
        fermata_ld["address"] = f"{f.via}, Torino"
    if f.lat is not None and f.lon is not None:
        fermata_ld["geo"] = {"@type": "GeoCoordinates", "latitude": f.lat, "longitude": f.lon}
    extra = ['  <link rel="stylesheet" href="/arrivi/arrivi.css">', '  <link rel="stylesheet" href="/fermate/fermate.css">',
             '  <script type="module" src="/arrivi/arrivi.mjs"></script>', jsonld(briciole_jsonld(voci)), jsonld(fermata_ld)]
    testa = head(titolo(f), descrizione(f), percorso, f"{BASE}og.jpg", f"arrivaTO: fermata {f.codice} {f.nome}.", extra, og_type="website")
    sotto = " · ".join(x for x in (f"Numero {f.codice}", f.via, verso(f)) if x)
    linee = "\n".join(
        f'          <li>{_chip(l, linee_pagine)} <span class="meta-linea">{("verso " + e(f.direzioni[l])) if f.direzioni.get(l) else ""}</span></li>'
        for l in f.linee)
    sezione_vicine = ""
    if vicine:
        voci_vicine = "\n".join(
            f'          <li><a href="/fermate/{g.codice}/"><b>{e(g.nome)}</b> <span class="num">fermata {e(g.codice)}</span></a>'
            f'<span class="meta-linea">{metri} m · {e(", ".join(g.linee))}</span></li>'
            for g, metri in vicine)
        sezione_vicine = (f'      <section class="fermata-blocco" aria-labelledby="vicine">\n'
                          f'        <h2 id="vicine">Fermate vicine</h2>\n        <ul class="fermata-vicine">\n{voci_vicine}\n        </ul>\n'
                          f'        <p class="fermata-nota">Distanze in linea d’aria.</p>\n      </section>\n')
    box = riquadro(f"f{f.codice}", "sito-fermate", corta=False, pagina=False, fermata=f.codice)
    corpo = f'''<body>
{testata(None)}
  <div class="wrap wide guide fermata-pagina">
    <main class="guide-main">
      <div class="cover cover-indice">
        <h1>Fermata {e(f.nome)}</h1>
        <p class="sottotitolo">{e(sotto)}</p>
      </div>
{box}
      <section class="fermata-blocco" aria-labelledby="linee">
        <h2 id="linee">Linee che passano</h2>
        <ul class="fermata-linee">
{linee}
        </ul>
{_mappa(f)}      </section>
{sezione_vicine}      <p class="fermata-tutte"><a href="/fermate/">Tutte le fermate GTT</a></p>
{con_arrivato(None, "sito-fermate")}
    </main>
{piede()}
  </div>
</body>
</html>
'''
    return testa + "\n" + corpo


def gruppi(fermate: list[PaginaFermata]) -> dict[str, list[PaginaFermata]]:
    """Fermate per lettera, in ordine di nome e poi di numero; le lettere in ordine con «0-9» in fondo."""
    per: dict[str, list[PaginaFermata]] = defaultdict(list)
    for f in fermate:
        per[lettera(f.nome)].append(f)
    chiave = lambda f: (unicodedata.normalize("NFD", f.nome).encode("ascii", "ignore").decode().lower(), len(f.codice), f.codice)
    return {k: sorted(per[k], key=chiave) for k in sorted(per, key=lambda k: (k == "0-9", k))}


def _alfabeto(lettere: list[str], attiva: str | None) -> str:
    voci = []
    for k in lettere:
        testo = k.upper() if k != "0-9" else "0–9"
        if k == attiva:
            voci.append(f'<li><a href="/fermate/lettera/{k}/" aria-current="page">{testo}</a></li>')
        else:
            voci.append(f'<li><a href="/fermate/lettera/{k}/">{testo}</a></li>')
    return '      <nav class="fermate-alfabeto" aria-label="Fermate per lettera">\n        <ul>' + "".join(voci) + "</ul>\n      </nav>\n"


def _pagina_indice(titolo_pagina: str, descr: str, percorso: str, h1: str, sotto: str, contenuto: str, voci: list) -> str:
    extra = ['  <link rel="stylesheet" href="/arrivi/arrivi.css">', '  <link rel="stylesheet" href="/fermate/fermate.css">',
             '  <script type="module" src="/arrivi/arrivi.mjs"></script>', jsonld(briciole_jsonld(voci))]
    testa = head(titolo_pagina, descr, percorso, f"{BASE}og.jpg", "arrivaTO: fermate GTT a Torino.", extra, og_type="website")
    corpo = f'''<body>
{testata(None)}
  <div class="wrap wide guide fermate-indice">
    <main class="guide-main">
      <div class="cover cover-indice">
        <h1>{e(h1)}</h1>
        <p class="sottotitolo">{e(sotto)}</p>
      </div>
{contenuto}{con_arrivato(None, "sito-fermate")}
    </main>
{piede()}
  </div>
</body>
</html>
'''
    return testa + "\n" + corpo


def pagina_indice(fermate: list[PaginaFermata]) -> str:
    g = gruppi(fermate)
    box = riquadro("fermate", "sito-fermate", corta=False, pagina=False)
    contenuto = box + "\n" + _alfabeto(list(g), None) + '      <p class="fermata-tutte"><a href="/linee/">Tutte le linee GTT, con percorso e fermate</a></p>\n'
    return _pagina_indice("Fermate GTT a Torino: arrivi in tempo reale per ogni fermata – arrivaTO",
                          f"Le {len(fermate)} fermate di bus, tram e metro GTT a Torino, ognuna con gli arrivi in tempo reale, "
                          "le linee che passano e le fermate vicine. App non ufficiale.",
                          "fermate/", "Fermate GTT a Torino",
                          "Cerca la tua fermata per nome o numero, oppure scegli la lettera. Ogni fermata ha gli arrivi in tempo reale.",
                          contenuto, [("Fermate", "/fermate/")])


def pagina_lettera(k: str, elenco: list[PaginaFermata], lettere: list[str]) -> str:
    testo = k.upper() if k != "0-9" else "0–9"
    righe = "\n".join(
        f'          <li><a href="/fermate/{f.codice}/"><b>{e(f.nome)}</b> <span class="num">fermata {e(f.codice)}</span></a>'
        f'<span class="meta-linea">{e(f.via) + " · " if f.via else ""}{e(", ".join(f.linee))}</span></li>'
        for f in elenco)
    contenuto = (_alfabeto(lettere, k) + f'      <section class="fermata-blocco" aria-labelledby="elenco">\n'
                 f'        <h2 id="elenco">{len(elenco)} fermate</h2>\n        <ul class="fermata-vicine">\n{righe}\n        </ul>\n      </section>\n')
    return _pagina_indice(f"Fermate GTT con la {testo}: arrivi in tempo reale – arrivaTO" if k != "0-9" else "Fermate GTT con un numero nel nome – arrivaTO",
                          f"Le fermate GTT di Torino il cui nome inizia con {testo}: apri una fermata per vedere gli arrivi in tempo reale.",
                          f"fermate/lettera/{k}/", f"Fermate con la {testo}" if k != "0-9" else "Fermate con un numero nel nome",
                          "Apri una fermata per vedere gli arrivi in tempo reale, le linee e le fermate vicine.",
                          contenuto, [("Fermate", "/fermate/"), (f"Lettera {testo}", f"/fermate/lettera/{k}/")])
