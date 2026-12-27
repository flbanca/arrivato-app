"""Studio social di arrivaTO: controlla i dati di una grafica e la disegna con Chrome."""
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

MODELLI = {"cinema": {"post", "storia"}, "consigli": {"storia"}, "novita": {"post", "storia"},
           "avviso": {"post", "storia"},
           "tappe": {"post"}, "domanda": {"storia"}}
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
    if modello == "novita" and not dati.get("schermata"):
        errori.append("Il modello novita mostra una schermata vera dell'app: serve «schermata».")
    if modello == "tappe":
        tipo = dati.get("tipo")
        if tipo not in ("copertina", "tappa", "fine"):
            errori.append("Una slide è «copertina», «tappa» o «fine».")
        if not dati.get("titolo"):
            errori.append("Ogni slide ha un «titolo».")
        if tipo == "tappa" and not (dati.get("fermata") and dati.get("cammino") and dati.get("linee")):
            errori.append("Una tappa ha sempre «fermata», «cammino» e «linee».")
        if dati.get("foto"):
            errori.append("Il carosello «Cosa fare» è tipografico: niente foto.")
    if modello == "domanda":
        scelte = dati.get("scelte", [])
        if not dati.get("titolo"):
            errori.append("Una domanda ha sempre un «titolo».")
        if scelte and (len(scelte) != 2 or not all(s.get("linea") and s.get("testo") for s in scelte)):
            errori.append("Le scelte sono due, ognuna con «linea» e «testo».")
    if modello == "avviso":
        if not (dati.get("numero") and dati.get("mese") and dati.get("titolo")):
            errori.append("Un avviso ha sempre «numero», «mese» e «titolo».")
        massimo = 2 if formato == "post" else 3
        if len(dati.get("righe", [])) > massimo:
            errori.append(f"Al massimo {massimo} righe in un avviso in formato {formato}.")
        if dati.get("foto"):
            errori.append("Gli avvisi sono senza foto: è quello che li fa riconoscere.")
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


def _node() -> str:
    """Node con WebSocket globale (≥ 22): variabile ARRIVATO_NODE, poi quello di nvm, poi il PATH."""
    if os.environ.get("ARRIVATO_NODE"):
        return os.environ["ARRIVATO_NODE"]
    nvm = Path.home() / ".nvm/versions/node/v24.11.0/bin/node"
    return str(nvm) if nvm.exists() else "node"


def rendi_immagine(dati: dict, uscita: Path, base: Path = STUDIO) -> Path:
    errori = controlla(dati)
    if errori:
        raise ValueError("\n".join(errori))
    w, h = DIMENSIONI[dati.get("formato", "storia")]
    html = (base / "modelli" / f"{dati['modello']}.html").read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as t:
        cartella = Path(t)
        shutil.copy(base / "modelli" / "icon.png", cartella / "icon.png")
        for chiave in ("foto", "schermata"):
            if dati.get(chiave):
                file = base / dati[chiave]
                shutil.copy(file, cartella / file.name)
                dati = {**dati, chiave: file.name}
        pagina = cartella / "index.html"
        pagina.write_text(componi(html, dati), encoding="utf-8")
        png = cartella / "scatto.png"
        subprocess.run([_node(), str(base / "scatta.mjs"), pagina.as_uri(), str(png), str(w), str(h)], check=True, timeout=90)
        uscita.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "90", str(png), "--out", str(uscita)], check=True, capture_output=True)
    return uscita


def slide_del_carosello(dati: dict) -> list[dict]:
    """I dati di ogni slide: quelli comuni del carosello più i suoi."""
    comuni = {k: v for k, v in dati.items() if k != "slide"}
    return [{**comuni, **s} for s in dati.get("slide", [])]


def rendi_carosello(dati: dict, prefisso: Path) -> list[Path]:
    """Disegna tutte le slide: <prefisso>-01.jpg, <prefisso>-02.jpg… Controlla tutto prima di cominciare."""
    slide = slide_del_carosello(dati)
    if not 2 <= len(slide) <= 10:
        raise ValueError("Un carosello ha da 2 a 10 slide.")
    errori = [f"Slide {n}: {e}" for n, s in enumerate(slide, 1) for e in controlla(s)]
    if errori:
        raise ValueError("\n".join(errori))
    return [rendi_immagine(s, prefisso.with_name(f"{prefisso.name}-{n:02d}.jpg")) for n, s in enumerate(slide, 1)]


def rendi_reel(pagina: Path, uscita: Path, secondi: float, fps: int = 30) -> Path:
    """La pagina espone window.__advance(ms); i fotogrammi diventano un MP4 H.264."""
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([_node(), str(STUDIO / "reel/cdp.mjs"), pagina.resolve().as_uri(), t, str(secondi), str(fps)], check=True)
        uscita.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["swift", str(STUDIO / "reel/encode.swift"), t, str(uscita), str(fps)], check=True)
    return uscita
