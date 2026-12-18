"""Fonte: eventi delle Biblioteche civiche torinesi (pagina /eventi-attivita, aggiunta il 18/12/2026).

L'elenco, filtrato per date con ?dal=&al=, è HTML: ogni evento è un <article> con titolo, sede e date. Molte voci
sono corsi che durano mesi (conversazione, aiuto compiti): si tengono solo gli eventi di al massimo tre giorni.
Per quelli si apre la pagina dell'evento, che dà l'orario, l'indirizzo e le coordinate della sede.
"""
import html
import json
import re
import time
from datetime import date, timedelta

from redazione.comune import prezzo
from redazione.filtro import SCARTO_BIBLIOTECHE
from redazione.modello import Candidato
from redazione.rete import ErroreFonte, scarica as scarica_vero

SITO = "https://bct.comune.torino.it"
ELENCO = SITO + "/eventi-attivita?dal={dal}&al={al}&page={pagina}"
NOME_FONTE = "Biblioteche civiche"
MAX_PAGINE = 10                 # 12 eventi a pagina; quasi tutti corsi lunghi
MAX_DETTAGLI = 12               # pagine evento aperte per mattina
DURATA_MAX = 3                  # giorni: oltre è un corso o una mostra lunga
ARTICOLO = re.compile(r'<article data-history-node-id="(\d+)"(.*?)</article>', re.S)
DATA = re.compile(r'<time\s+datetime="(\d{4}-\d{2}-\d{2})T')


def _testo(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def _campo(blocco: str, nome: str) -> str:
    """Il testo di un campo Drupal; più valori separati da virgola."""
    m = re.search(r'field--name-field-' + nome + r'\b(.*?)(?=<div class="field field--name-|</article>|\Z)', blocco, re.S)
    if not m:
        return ""
    valori = [_testo(x) for x in re.findall(r'class="field__item">(.*?)</(?:dd|div)>', m.group(1), re.S)]
    return ", ".join(v for v in valori if v)


def leggi_elenco(pagina: str) -> list[dict]:
    """Le voci di una pagina dell'elenco."""
    if "view-id-eventi_attivita" not in pagina and "views-exposed-form" not in pagina:
        raise ErroreFonte("Biblioteche civiche: pagina degli eventi senza elenco (ha cambiato forma?)")
    voci = []
    for m in ARTICOLO.finditer(pagina):
        blocco = m.group(2)
        a = re.search(r'<h3>\s*<a href="([^"]+)"[^>]*>(.*?)</a>', blocco, re.S)
        date_ = [date.fromisoformat(d) for d in DATA.findall(blocco)]
        if not a or not date_:
            continue
        voci.append({"nodo": m.group(1), "url": SITO + a.group(1), "titolo": _testo(a.group(2)),
                     "sede": _campo(blocco, "luogo"), "inizio": date_[0], "fine": date_[-1]})
    return voci


def leggi_evento(pagina: str) -> dict:
    """Orario, luogo e coordinate dalla pagina di un evento."""
    slot = re.search(r'office-hours__item-slots">\s*(\d{1,2})[:.](\d{2})', pagina)
    luogo, coordinate = None, None
    mappa = re.search(r'"lat":(-?[\d.]+),"lon":(-?[\d.]+)[^{}]*?"popup":\{"value":("(?:[^"\\]|\\.)*")', pagina)
    if mappa and float(mappa.group(1)) and float(mappa.group(2)):
        coordinate = (float(mappa.group(1)), float(mappa.group(2)))
        righe = [_testo(x) for x in re.split(r"<br\s*/?>", json.loads(mappa.group(3)))]
        luogo = ", ".join(r for r in righe if r and r != "Italia") or None
    titolo = re.search(r'field--name-node-title\b[^>]*>\s*<h1>(.*?)</h1>', pagina, re.S)
    corpo = re.search(r'field--name-field-descrizione\b[^>]*>(.*?)</div>', pagina, re.S)
    tipologia = _campo(pagina, "tipologia-evento")
    target = _campo(pagina, "target")
    return {"titolo": _testo(titolo.group(1)) if titolo else None, "ora": f"{int(slot.group(1)):02d}:{slot.group(2)}" if slot else None, "luogo": luogo,
            "coordinate": coordinate, "testo": _testo(corpo.group(1)) if corpo else "",
            "categorie": tuple(x for x in (tipologia, target) if x)}


def leggi(scarica, oggi: date, giorni: int = 10, pausa: float | None = None, dormi=time.sleep) -> list[Candidato]:
    """Fino a 10 pagine di elenco e 12 pagine evento, un secondo fra una richiesta e l'altra sul sito vero."""
    if pausa is None:
        pausa = 1.0 if scarica is scarica_vero else 0.0
    ultimo = oggi + timedelta(days=giorni)
    voci, pagina = {}, 0
    while pagina < MAX_PAGINE:
        url = ELENCO.format(dal=oggi.isoformat(), al=ultimo.isoformat(), pagina=pagina)
        testo = scarica(url).decode("utf-8")
        voci.update((v["nodo"], v) for v in leggi_elenco(testo))
        if not re.search(rf"page={pagina + 1}(?!\d)", testo):     # nessun link alla pagina dopo
            break
        pagina += 1
        if pausa:
            dormi(pausa)
    scelte = [v for v in voci.values() if (v["fine"] - v["inizio"]).days < DURATA_MAX and v["fine"] >= oggi
              and v["inizio"] <= ultimo and not SCARTO_BIBLIOTECHE.search(v["titolo"])]
    out = []
    for v in sorted(scelte, key=lambda v: (v["inizio"], v["nodo"]))[:MAX_DETTAGLI]:
        if pausa:
            dormi(pausa)
        try:
            e = leggi_evento(scarica(v["url"]).decode("utf-8"))
        except ErroreFonte:
            continue                        # una pagina evento rotta non ferma le altre
        out.append(Candidato(
            id=f"bct-{v['nodo']}", titolo=e["titolo"] or v["titolo"], inizio=max(v["inizio"], oggi), fine=v["fine"], ora=e["ora"],
            luogo=e["luogo"] or (f"Biblioteca {v['sede']}" if v["sede"] else None), coordinate=e["coordinate"],
            prezzo=prezzo(e["testo"]), categorie=e["categorie"], fonte_nome=NOME_FONTE, fonte_url=v["url"],
            testo=e["testo"]))
    return out
