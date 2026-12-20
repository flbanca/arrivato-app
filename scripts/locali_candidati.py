#!/usr/bin/env python3
"""Raccolta settimanale dei candidati per i locali del mese (spec 2026-12-05-nuove-aperture-design.md).

Legge i feed di dati/fonti-locali.toml (RSS o Atom, oppure la sitemap per chi non ha un feed), tiene i titoli degli ultimi 14 giorni che nominano un locale (non di cronaca),
salta i link già presenti nelle issue con etichetta «locali» e apre una issue. Non scrive schede e non
tocca il repository. Solo libreria standard.
    python3 scripts/locali_candidati.py --prova   # stampa la issue invece di aprirla
"""
import argparse
import email.utils
import html
import http.client
import json
import os
import re
import sys
import tomllib
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

RADICE = Path(__file__).resolve().parent.parent
ROMA = ZoneInfo("Europe/Rome")
USER_AGENT = "arrivaTO-sito (+https://arriva-to.it; unofficial; locali)"
GIORNI = 14
MAX_FONTI = 5
ETICHETTA = "locali"
ATOM = "{http://www.w3.org/2005/Atom}"
SITEMAP = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
# Un titolo è un candidato se nomina un tipo di locale e non è cronaca. «Apre» da solo non basta:
# nella prima raccolta (issue #66) pescava supermercati, ospedali, spettacoli e musei.
LOCALE = re.compile(r"\b(ristorante|ristoranti|trattoria|trattorie|osteria|osterie|pizzeria|pizzerie|bistrot"
                    r"|bar|cocktail|enoteca|vineria|birreria|pasticceria|gelateria|panetteria|panificio|bakery"
                    r"|caffe|caffetteria|piola|nuovo locale|nuovi locali|chef|brunch|sushi|ramen)\b")
CRONACA = re.compile(r"\b(rapina|rapinato|furto|ladri|spaccata|incendio|rissa|aggressione|aggredito|accoltellato"
                     r"|sequestro|sequestrato|chiuso|chiude|chiusura|multa|multato|morto|morta|arrestato|arresti|truffa"
                     r"|spara|sparano|sparato|spari|sparatoria|omicidio|licenza|revoca|revocata|polizia|carabinieri|riaprira)\b")
LE_STRADE = "https://le-strade.com/torino/le-nuove-aperture-a-torino/"
LINK = re.compile(r"https?://[^\s)>\]]+")
ISTRUZIONI = ("Candidati trovati nei feed della settimana. Un locale entra nei locali del mese se ne parlano "
              "almeno due voci diverse negli ultimi 60 giorni (testate o profili di dati/profili-locali.toml, "
              "post sponsorizzati esclusi): segna voci, link e date, controlla indirizzo e "
              "fermate GTT entro 400 m, scrivi la scheda in `schede/locali/` e apri una PR. Chiudi questa issue "
              "dicendo cosa è diventato scheda e cosa no.")


@dataclass
class Voce:
    titolo: str
    link: str
    data: datetime | None
    fonte: str = ""


def normalizza(testo: str) -> str:
    scomposto = unicodedata.normalize("NFKD", testo)
    return "".join(c for c in scomposto if not unicodedata.combining(c)).lower()


def _aware(d: datetime) -> datetime:
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _data_rss(testo: str) -> datetime | None:
    try:
        return _aware(email.utils.parsedate_to_datetime(testo.strip()))
    except (TypeError, ValueError):
        return None


def _data_atom(testo: str) -> datetime | None:
    try:
        return _aware(datetime.fromisoformat(testo.strip().replace("Z", "+00:00")))
    except ValueError:
        return None


def leggi_feed(dati: bytes) -> list[Voce]:
    radice = ET.fromstring(dati)
    voci = []
    for item in radice.iter("item"):
        titolo = " ".join(html.unescape(item.findtext("title") or "").split())
        link = (item.findtext("link") or "").strip()
        if titolo and link:
            voci.append(Voce(titolo, link, _data_rss(item.findtext("pubDate") or "")))
    for entry in radice.iter(f"{ATOM}entry"):
        titolo = " ".join(html.unescape(entry.findtext(f"{ATOM}title") or "").split())
        link = next((l.get("href") for l in entry.findall(f"{ATOM}link")
                     if l.get("rel", "alternate") == "alternate" and l.get("href")), "")
        data = _data_atom(entry.findtext(f"{ATOM}published") or entry.findtext(f"{ATOM}updated") or "")
        if titolo and link:
            voci.append(Voce(titolo, link, data))
    return voci


def _titolo_da_indirizzo(link: str) -> str:
    """Il titolo di un articolo della sitemap, che non ne ha: l'ultimo pezzo dell'indirizzo, senza trattini."""
    pezzo = link.rstrip("/").rsplit("/", 1)[-1]
    parole = " ".join(pezzo.replace("-", " ").split())
    return parole[:1].upper() + parole[1:]


def leggi_sitemap(dati: bytes) -> tuple[list[str], list[Voce]]:
    """Una sitemap: le sottomappe se è un indice, altrimenti gli articoli con la data di <lastmod>."""
    radice = ET.fromstring(dati)
    if radice.tag == f"{SITEMAP}sitemapindex":
        return [(s.findtext(f"{SITEMAP}loc") or "").strip() for s in radice.iter(f"{SITEMAP}sitemap")], []
    voci = []
    for u in radice.iter(f"{SITEMAP}url"):
        link = (u.findtext(f"{SITEMAP}loc") or "").strip()
        if link:
            voci.append(Voce(_titolo_da_indirizzo(link), link, _data_atom(u.findtext(f"{SITEMAP}lastmod") or "")))
    return [], voci


def voci_della_fonte(fonte: dict, scarica) -> list[Voce]:
    """Il feed della fonte, oppure la sua sitemap: dall'indice segue solo le sottomappe che contengono `sottomappe`."""
    if "feed" in fonte:
        return leggi_feed(scarica(fonte["feed"]))
    sottomappe, voci = leggi_sitemap(scarica(fonte["sitemap"]))
    filtro = fonte.get("sottomappe", "")
    for indirizzo in sottomappe:
        if indirizzo.startswith("https://") and filtro in indirizzo:
            voci += leggi_sitemap(scarica(indirizzo))[1]
    return voci


def candidati(voci: list[Voce], fonte: dict, adesso: datetime, visti: set[str]) -> list[Voce]:
    limite = adesso - timedelta(days=GIORNI)
    trovati = []
    for v in voci:
        titolo = normalizza(v.titolo)
        if CRONACA.search(titolo) or not (fonte.get("solo_cibo") or LOCALE.search(titolo)):
            continue
        if fonte.get("solo_torino") and "torino" not in titolo:
            continue
        if v.data is not None and v.data < limite:
            continue
        if v.link in visti:
            continue
        trovati.append(Voce(v.titolo, v.link, v.data, fonte["nome"]))
    return trovati


def titolo_issue(adesso: datetime) -> str:
    anno, settimana, _ = adesso.astimezone(ROMA).isocalendar()
    return f"Locali da valutare, settimana {settimana} del {anno}"


def inizio_mese(adesso: datetime) -> bool:
    """La raccolta gira il lunedì: il giorno 1-7 è il primo lunedì del mese, quando Le Strade ha già pubblicato."""
    return adesso.astimezone(ROMA).day <= 7


def testo_issue(trovati: list[Voce], mancate: list[str], adesso: datetime | None = None,
                profili: list[str] = ()) -> str:
    righe = [ISTRUZIONI, ""]
    if adesso is not None and inizio_mese(adesso):
        righe += [f"Primo lunedì del mese: guarda anche le aperture del mese di Le Strade, {LE_STRADE}", ""]
    if profili:
        elenco = ", ".join(f"@\u200b{p}" for p in profili)
        righe += [f"Profili da guardare su Instagram: {elenco}.", ""]
    for v in trovati:
        quando = v.data.astimezone(ROMA).strftime("%d/%m") if v.data else "data non indicata"
        titolo = re.sub(r"@(?=\w)", "@\u200b", v.titolo)
        righe.append(f"- [ ] {titolo} ({v.fonte}, {quando}): {v.link}")
    if mancate:
        righe += ["", f"Fonti che non hanno risposto: {', '.join(mancate)}."]
    return "\n".join(righe) + "\n"


def esegui(fonti: list[dict], scarica, visti: set[str], apri_issue, adesso: datetime, profili: list[str] = ()) -> int:
    """0 = fatto (anche senza candidati); 1 = nessuna fonte ha risposto."""
    fonti = fonti[:MAX_FONTI]
    gia = set(visti)
    trovati, mancate = [], []
    for f in fonti:
        try:
            voci = voci_della_fonte(f, scarica)
        except (OSError, http.client.HTTPException, ET.ParseError, ValueError) as err:
            mancate.append(f["nome"])
            print(f"{f['nome']}: {err}", file=sys.stderr)
            continue
        for v in candidati(voci, f, adesso, gia):
            gia.add(v.link)
            trovati.append(v)
    if fonti and len(mancate) == len(fonti):
        print("nessuna fonte ha risposto", file=sys.stderr)
        return 1
    if not trovati and not inizio_mese(adesso):
        print("nessun candidato questa settimana")
        return 0
    apri_issue(titolo_issue(adesso), testo_issue(trovati, mancate, adesso, profili))
    return 0


def scarica(url: str) -> bytes:
    richiesta = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(richiesta, timeout=20) as risposta:
        return risposta.read()


def _github(metodo: str, percorso: str, corpo: dict | None = None):
    richiesta = urllib.request.Request(
        f"https://api.github.com{percorso}", method=metodo,
        data=None if corpo is None else json.dumps(corpo).encode("utf-8"),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json",
                 "User-Agent": USER_AGENT})
    with urllib.request.urlopen(richiesta, timeout=20) as risposta:
        return json.load(risposta)


def visti_nelle_issue(repo: str) -> set[str]:
    issues = _github("GET", f"/repos/{repo}/issues?labels={ETICHETTA}&state=all&per_page=100")
    return {link for i in issues for link in LINK.findall(i.get("body") or "")}


def main(argv=None) -> int:
    opzioni = argparse.ArgumentParser(description="Candidati della settimana per i locali del mese.")
    opzioni.add_argument("--prova", action="store_true", help="stampa la issue invece di aprirla")
    prova = opzioni.parse_args(argv).prova
    fonti = tomllib.loads((RADICE / "dati" / "fonti-locali.toml").read_text(encoding="utf-8"))["fonte"]
    file_profili = RADICE / "dati" / "profili-locali.toml"
    profili = [p["nome"] for p in tomllib.loads(file_profili.read_text(encoding="utf-8")).get("profilo", [])] \
        if file_profili.is_file() else []
    adesso = datetime.now(timezone.utc)
    if prova:
        return esegui(fonti, scarica, set(), lambda t, c: print(f"{t}\n\n{c}"), adesso, profili)
    repo = os.environ["GITHUB_REPOSITORY"]
    apri = lambda t, c: _github("POST", f"/repos/{repo}/issues", {"title": t, "body": c, "labels": [ETICHETTA]})
    return esegui(fonti, scarica, visti_nelle_issue(repo), apri, adesso, profili)


if __name__ == "__main__":
    sys.exit(main())
