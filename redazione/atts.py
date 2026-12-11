"""Fonte: eventi dell'Associazione Torinese Tram Storici (feed RSS)."""
import html
import re
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

from redazione.comune import prezzo
from redazione.modello import Candidato

URL = "https://www.atts.to.it/eventi?format=feed&type=rss"
ROMA = ZoneInfo("Europe/Rome")


def leggi_rss(xml_bytes: bytes, oggi: date, giorni: int = 10) -> list[Candidato]:
    ultimo = oggi + timedelta(days=giorni)
    out = []
    for item in ET.fromstring(xml_bytes).iter("item"):
        link = (item.findtext("link") or "").strip()
        quando = parsedate_to_datetime(item.findtext("pubDate")).astimezone(ROMA)
        giorno = quando.date()
        if not (oggi <= giorno <= ultimo):
            continue
        testo = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", item.findtext("description") or ""))).strip()
        out.append(Candidato(
            id="atts-" + link.rstrip("/").rsplit("/", 1)[-1], titolo=(item.findtext("title") or "").strip(),
            inizio=giorno, fine=giorno, ora=quando.strftime("%H:%M"), luogo=None, coordinate=None,
            prezzo=prezzo(testo), categorie=("Tram storico",), fonte_nome="ATTS", fonte_url=link, testo=testo))
    return out


def leggi(scarica, oggi: date, giorni: int = 10) -> list[Candidato]:
    return leggi_rss(scarica(URL), oggi, giorni)
