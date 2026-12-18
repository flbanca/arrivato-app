"""Fonte: eventi delle Case del quartiere (feed RSS degli articoli, aggiunta il 18/12/2026).

La Rete delle Case non ha un calendario comune: ogni Casa pubblica gli eventi come articoli. Si leggono solo le Case
con un feed che porta giorno e ora nel testo («DOMENICA 20 DICEMBRE ORE 14.00», «Domenica 20 dicembre, ore 16:00»).
Restano fuori San Salvario (feed pieno di articoli estranei, il 18/12/2026), Più SpazioQuattro (feed senza date)
e le Case senza feed. L'anno non è scritto: è quello dell'articolo, o il successivo se la data cade molto prima.
"""
import html
import re
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

from redazione.comune import prezzo
from redazione.luoghi_fissi import CASCINA_ROCCAFRANCA, CECCHI_POINT
from redazione.modello import Candidato
from redazione.rete import ErroreFonte

ROMA = ZoneInfo("Europe/Rome")
CONTENUTO = "{http://purl.org/rss/1.0/modules/content/}encoded"
CASE = {
    "roccafranca": ("Cascina Roccafranca", "https://www.cascinaroccafranca.it/feed/",
                    "Cascina Roccafranca, via Rubino 45, Torino", CASCINA_ROCCAFRANCA),
    "cecchipoint": ("Cecchi Point", "https://www.cecchipoint.it/feed/",
                    "Cecchi Point, via Antonio Cecchi 17, Torino", CECCHI_POINT),
}
MESI = {m: i for i, m in enumerate(["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
                                    "settembre", "ottobre", "novembre", "dicembre"], 1)}
GIORNI = r"(?:luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica)"
QUANDO = re.compile(GIORNI + r"\s+(\d{1,2})\s+(" + "|".join(MESI) + r")(?:\s+\d{4})?\s*,?\s*(?:ore|alle|h)?\s*"
                    r"(?:(\d{1,2})[.:](\d{2}))?", re.I)
DATA_NEL_TITOLO = re.compile(r"^\s*\d{1,2}/\d{1,2}\s+")


def _testo(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def leggi_feed(xml_bytes: bytes, chiave: str, oggi: date, giorni: int = 10) -> list[Candidato]:
    nome, _, luogo, coordinate = CASE[chiave]
    try:
        radice = ET.fromstring(xml_bytes)
    except ET.ParseError as e:
        raise ErroreFonte(f"{nome}: il feed non si legge ({e})") from e
    if radice.find("channel") is None:
        raise ErroreFonte(f"{nome}: non è un feed RSS (ha cambiato forma?)")
    ultimo = oggi + timedelta(days=giorni)
    out = []
    for item in radice.iter("item"):
        link = (item.findtext("link") or "").strip()
        titolo = DATA_NEL_TITOLO.sub("", _testo(item.findtext("title")))
        testo = _testo(item.findtext("description")) + " " + _testo(item.findtext(CONTENUTO))
        quando = QUANDO.search(testo)
        if not link or not titolo or not quando:
            continue                              # avvisi, raccolte fondi, corsi senza un giorno
        scritto = parsedate_to_datetime(item.findtext("pubDate")).astimezone(ROMA).date()
        giorno = date(scritto.year, MESI[quando.group(2).lower()], int(quando.group(1)))
        if giorno < scritto - timedelta(days=60):
            giorno = giorno.replace(year=giorno.year + 1)     # articolo di dicembre su un evento di gennaio
        if not (oggi <= giorno <= ultimo):
            continue
        ora = f"{int(quando.group(3)):02d}:{quando.group(4)}" if quando.group(3) else None
        categorie = tuple(c.text.strip() for c in item.findall("category") if c.text)
        out.append(Candidato(
            id=f"case-{chiave}-" + link.rstrip("/").rsplit("/", 1)[-1], titolo=titolo, inizio=giorno, fine=giorno,
            ora=ora, luogo=luogo, coordinate=coordinate, prezzo=prezzo(testo), categorie=categorie,
            fonte_nome=nome, fonte_url=link, testo=testo.strip()))
    return out


def lettore(chiave: str):
    def leggi(scarica, oggi: date, giorni: int = 10) -> list[Candidato]:
        return leggi_feed(scarica(CASE[chiave][1]), chiave, oggi, giorni)
    return leggi
