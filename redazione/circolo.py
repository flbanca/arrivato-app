"""Fonte: incontri del Circolo dei lettori di Torino (pagina /eventi/ del mese, letta dall'HTML).

Ogni evento è un <article> con titolo, sottotitolo e la riga «martedì 1 dicembre 2026 | ore 18:30» seguita dal luogo.
Il motore ne propone al massimo tre per mattina (LIMITE in __main__): sono tanti e quasi tutti incontri con autori.
"""
import html
import re
from datetime import date, timedelta

from redazione.comune import prezzo
from redazione.luoghi_fissi import CIRCOLO_LETTORI
from redazione.modello import Candidato
from redazione.rete import ErroreFonte

URL = "https://torino.circololettori.it/eventi/"
NOME_FONTE = "Circolo dei lettori"
MESI = {m: i for i, m in enumerate(["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
                                    "settembre", "ottobre", "novembre", "dicembre"], 1)}
ARTICOLO = re.compile(r'<article id="post-(\d+)".*?</article>', re.S)
QUANDO = re.compile(r"(\d{1,2}) (" + "|".join(MESI) + r") (\d{4})(?: \| ore (\d{1,2})[:.](\d{2}))?")


def _testo(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def leggi_pagina(pagina: str, oggi: date, giorni: int = 10) -> list[Candidato]:
    ultimo = oggi + timedelta(days=giorni)
    articoli = list(ARTICOLO.finditer(pagina))
    if not articoli:
        raise ErroreFonte("Circolo dei lettori: nessun evento nella pagina (ha cambiato forma?)")
    out = []
    for m in articoli:
        blocco = m.group(0)
        titolo = re.search(r"<h5[^>]*>\s*<a [^>]*href=\"([^\"]+)\"[^>]*>(.*?)</a>", blocco, re.S)
        righe = [_testo(x) for x in re.findall(r'<span class="d-block">(.*?)</span>', blocco, re.S)]
        quando = next((QUANDO.search(r) for r in righe if QUANDO.search(r)), None)
        if not titolo or not quando:
            continue
        giorno = date(int(quando.group(3)), MESI[quando.group(2)], int(quando.group(1)))
        if not (oggi <= giorno <= ultimo):
            continue
        ora = f"{int(quando.group(4)):02d}:{quando.group(5)}" if quando.group(4) else None
        luogo = next((r for r in righe if not QUANDO.search(r)), None)
        sotto = _testo((re.search(r'<div class="excerpt[^"]*">(.*?)</div>', blocco, re.S) or [None, ""])[1])
        in_sede = luogo is None or "bogino" in luogo.lower()
        out.append(Candidato(
            id=f"circolo-{m.group(1)}", titolo=_testo(titolo.group(2)), inizio=giorno, fine=giorno, ora=ora,
            luogo=luogo, coordinate=CIRCOLO_LETTORI if in_sede else None, prezzo=prezzo(sotto),
            categorie=("Incontro",), fonte_nome=NOME_FONTE, fonte_url=titolo.group(1), testo=sotto))
    return out


def leggi(scarica, oggi: date, giorni: int = 10) -> list[Candidato]:
    return leggi_pagina(scarica(URL).decode("utf-8"), oggi, giorni)
