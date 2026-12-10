"""Studio social di arrivaTO: controlla i dati di una grafica e la disegna con Chrome."""
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

MODELLI = {"cinema": {"post", "storia"}, "consigli": {"storia"}}
TEMI = {"scuro", "chiaro"}
DIMENSIONI = {"post": (1080, 1350), "storia": (1080, 1920)}
SEGNAPOSTO = "/*DATI*/null"
MAX_LINEE = 5
MAX_HASHTAG = 5
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿️]")
VIETATI = re.compile(r"quindo", re.I)
STUDIO = Path(__file__).resolve().parent


def _testi(valore):
    """Tutte le stringhe dentro dati, anche in liste e dizionari annidati."""
    if isinstance(valore, str):
        yield valore
    elif isinstance(valore, dict):
        for v in valore.values():
            yield from _testi(v)
    elif isinstance(valore, list):
        for v in valore:
            yield from _testi(v)


def controlla(dati: dict) -> list[str]:
    errori = []
    modello = dati.get("modello")
    if modello not in MODELLI:
        return [f"Modello sconosciuto: {modello!r}. Usa uno tra {sorted(MODELLI)}."]
    formato = dati.get("formato", "storia")
    if formato not in MODELLI[modello]:
        errori.append(f"Il modello {modello} non ha il formato {formato!r}.")
    if modello == "cinema" and dati.get("tema", "scuro") not in TEMI:
        errori.append(f"Tema {dati.get('tema')!r} non valido: scuro o chiaro.")
    testi = list(_testi(dati))
    if any(EMOJI.search(t) for t in testi):
        errori.append("Niente emoji nelle grafiche.")
    if any(VIETATI.search(t) for t in testi):
        errori.append("Nome vietato nel testo.")
    gruppi = [dati.get("linee", [])] + [v.get("linee", []) for v in dati.get("voci", [])]
    if any(len(g) > MAX_LINEE for g in gruppi):
        errori.append(f"Al massimo {MAX_LINEE} linee per fermata o per voce.")
    if dati.get("foto") and not dati.get("credito"):
        errori.append("Una foto ha sempre il suo credito (autore e licenza).")
    if not dati.get("ora_da_fonte") and any("stasera" in t.lower() for t in testi):
        errori.append("«Stasera» solo se la fonte dà l'ora: scrivi «Oggi».")
    if len(re.findall(r"#\w+", dati.get("didascalia", ""))) > MAX_HASHTAG:
        errori.append(f"Al massimo {MAX_HASHTAG} hashtag.")
    return errori


def componi(html_modello: str, dati: dict) -> str:
    if SEGNAPOSTO not in html_modello:
        raise ValueError("Il modello non ha il segnaposto dei dati.")
    js = json.dumps(dati, ensure_ascii=False).replace("</", "<\\/")
    return html_modello.replace(SEGNAPOSTO, js, 1)
