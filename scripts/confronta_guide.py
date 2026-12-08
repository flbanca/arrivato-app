#!/usr/bin/env python3
"""Confronta le guide scritte a mano con quelle generate dal motore.

Uso: python3.12 scripts/confronta_guide.py /tmp/guide-vecchie _site/come-arrivare

I codici fermata si leggono dalla seconda colonna di table.stops (guide vecchie)
o da li[data-codice] (guida a racconto). JSON-LD di tipi nuovi sono ammessi in più.
Le domande si leggono solo dentro section.faq: le fermate e la fascia usano anche loro
<details>. La frase p.answer è facoltativa: se manca in una delle due pagine non conta.
"""
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

class Estrai(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.dati = {"meta": {}, "jsonld": [], "h1": "", "answer": "", "codici": set(), "faq": [], "places": set(), "title": ""}
        self._dove = None
        self._buf = []
        self._colonna = -1
        self._in_stops = False
        self._in_places = False
        self._domanda = None
        self._in_faq = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class", "")
        if tag == "meta" and (a.get("name") or a.get("property")):
            self.dati["meta"][a.get("name") or a.get("property")] = a.get("content")
        if tag == "link" and a.get("rel") == "canonical":
            self.dati["meta"]["canonical"] = a.get("href")
        if tag == "script" and a.get("type") == "application/ld+json":
            self._inizia("jsonld")
        if tag == "section" and "faq" in cls.split():
            self._in_faq = True
        if tag in ("title", "h1") or (tag == "summary" and self._in_faq):
            self._inizia(tag)
        if tag == "p" and cls == "answer":
            self._inizia("answer")
        if tag == "p" and self._domanda is not None:
            self._inizia("risposta")
        if tag == "table" and "stops" in cls:
            self._in_stops = True
        if tag == "tr":
            self._colonna = -1
        if tag == "td" and self._in_stops:
            self._colonna += 1
            if self._colonna == 1:
                self._inizia("codice")
        if tag == "li" and "data-codice" in a:
            self.dati["codici"].add(a["data-codice"])
        if tag == "a" and self._dove is None and a.get("href", "").endswith(".html") and self._in_places:
            self.dati["places"].add(a["href"].rsplit("/", 1)[-1])  # relativi (vecchie) o dalla radice (motore)
        if tag == "ul" and cls in ("places", "cards", "posti-lista"):  # archivio vecchio e archivio a card
            self._in_places = True

    def _inizia(self, dove):
        self._dove, self._buf = dove, []

    def handle_data(self, data):
        if self._dove:
            self._buf.append(data)

    def handle_endtag(self, tag):
        testo = re.sub(r"\s+", " ", "".join(self._buf)).strip()
        if tag == "script" and self._dove == "jsonld":
            self.dati["jsonld"].append(json.loads("".join(self._buf)))
        elif tag in ("title", "h1") and self._dove == tag:
            self.dati[tag] = testo
        elif tag == "p" and self._dove == "answer":
            self.dati["answer"] = testo
        elif tag == "summary" and self._dove == "summary":
            self._domanda = testo
        elif tag == "p" and self._dove == "risposta":
            self.dati["faq"].append((self._domanda, testo))
            self._domanda = None
        elif tag == "td" and self._dove == "codice":
            # le guide vecchie mettevano più codici in una cella: «471, 472»
            self.dati["codici"].update(x.strip() for x in testo.split(",") if x.strip())
        elif tag == "table":
            self._in_stops = False
        elif tag == "ul":
            self._in_places = False
        elif tag == "section":
            self._in_faq = False  # section.faq non contiene altre section
        else:
            return
        self._dove = None

def estrai(path: Path) -> dict:
    p = Estrai()
    p.feed(path.read_text(encoding="utf-8"))
    d = p.dati
    d["jsonld"] = sorted(d["jsonld"], key=lambda x: x["@type"])
    return d

# Pagine vecchie che ora sono pagine ponte verso un evento: non si confrontano.
PAGINE_PONTE = {"villaggio-di-natale.html"}
# Guide sostituite da un'altra (nell'archivio il link cambia).
SOSTITUITE = {"villaggio-di-natale.html": "piazza-solferino.html"}

def main(vecchie: str, nuove: str) -> int:
    differenze = 0
    for vecchia in sorted(Path(vecchie).glob("*.html")):
        if vecchia.name in PAGINE_PONTE:
            continue
        nuova = Path(nuove) / vecchia.name
        if not nuova.exists():
            print(f"MANCA {vecchia.name}")
            differenze += 1
            continue
        a, b = estrai(vecchia), estrai(nuova)
        # Oggetti JSON-LD nuovi (per esempio TouristAttraction) sono ammessi in più:
        # si confrontano solo i tipi che c'erano già.
        tipi = {x["@type"] for x in a["jsonld"]}
        b["jsonld"] = [x for x in b["jsonld"] if x["@type"] in tipi]
        a["places"] = {SOSTITUITE.get(x, x) for x in a["places"]}
        if not (a["answer"] and b["answer"]):
            a["answer"] = b["answer"] = ""
        for chiave in a:
            if a[chiave] != b[chiave]:
                differenze += 1
                print(f"DIVERSO {vecchia.name} [{chiave}]\n  prima: {a[chiave]}\n  dopo:  {b[chiave]}")
    print("uguali" if not differenze else f"{differenze} differenze")
    return 1 if differenze else 0

if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
