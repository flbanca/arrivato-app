# motore/luogo.py
import re
from dataclasses import dataclass
from datetime import date
from .elenchi import CATEGORIE, ZONE
from .errori import SchedaError
from .gtfs import Gtfs
from .scheda import leggi_scheda
from .testo import in_linea

SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TESTI = ("nome", "titolo", "h1", "descrizione", "categoria", "zona", "indirizzo", "risposta",
         "titolo_fermate", "og_image", "og_alt", "ritorno")
FACOLTATIVI = ("in_questi_giorni", "consiglio", "partenza", "fermata", "domanda")
NOTI = set(TESTI) | set(FACOLTATIVI) | {"tipo", "coordinate", "ultimo_controllo"}

@dataclass
class Partenza:
    da: str
    tempo: str
    passi: list[str]
    dopo: str | None

@dataclass
class FermataVicina:
    codice: str
    nome_mostrato: str | None

@dataclass
class Domanda:
    d: str
    r: str

@dataclass
class Luogo:
    slug: str
    nome: str
    titolo: str
    h1: str
    descrizione: str
    categoria: str
    zona: str
    indirizzo: str
    coordinate: tuple[float, float]
    risposta: str
    ultimo_controllo: date
    partenze: list[Partenza]
    ritorno: str
    fermate: list[FermataVicina]
    titolo_fermate: str
    in_questi_giorni: str | None
    domande: list[Domanda]
    consiglio: dict | None
    og_image: str
    og_alt: str
    corpo: str

def _verifica_testo(valore: str, gtfs: Gtfs, file: str, campo: str) -> None:
    try:
        in_linea(valore, gtfs)
    except SchedaError as e:
        raise SchedaError(e.messaggio, file, campo) from None

def carica_luogo(testo: str, file: str, gtfs: Gtfs) -> Luogo:
    slug = file.rsplit("/", 1)[-1].removesuffix(".md")
    if not SLUG.match(slug):
        raise SchedaError("il nome del file deve essere minuscolo con trattini, per esempio allianz-stadium.md", file)
    c, corpo = leggi_scheda(testo, file)
    if c.get("tipo") != "luogo":
        raise SchedaError('in schede/luoghi/ serve tipo = "luogo"', file, "tipo")
    sconosciuti = set(c) - NOTI
    if sconosciuti:
        raise SchedaError(f"campi non previsti: {', '.join(sorted(sconosciuti))}", file)
    for k in TESTI:
        if not isinstance(c.get(k), str) or not c[k].strip():
            raise SchedaError("manca o è vuoto", file, k)
    if c["categoria"] not in CATEGORIE:
        raise SchedaError(f"categoria non ammessa; scegli tra: {', '.join(CATEGORIE)}", file, "categoria")
    if c["zona"] not in ZONE:
        raise SchedaError(f"zona non ammessa; scegli tra: {', '.join(ZONE)}", file, "zona")
    coord = c.get("coordinate")
    if not (isinstance(coord, list) and len(coord) == 2 and all(isinstance(x, (int, float)) for x in coord)):
        raise SchedaError("servono [latitudine, longitudine]", file, "coordinate")
    if not isinstance(c.get("ultimo_controllo"), date):
        raise SchedaError("serve una data, per esempio 2026-11-27", file, "ultimo_controllo")
    for k in ("risposta", "ritorno", "in_questi_giorni"):
        if c.get(k):
            _verifica_testo(c[k], gtfs, file, k)

    partenze = []
    for i, p in enumerate(c.get("partenza", []), start=1):
        campo = f"partenza[{i}]"
        if not p.get("da") or not p.get("tempo") or not p.get("passi"):
            raise SchedaError("servono da, tempo e almeno un passo", file, campo)
        for passo in p["passi"]:
            _verifica_testo(passo, gtfs, file, f"{campo}.passi")
        if p.get("dopo"):
            _verifica_testo(p["dopo"], gtfs, file, f"{campo}.dopo")
        partenze.append(Partenza(p["da"], p["tempo"], list(p["passi"]), p.get("dopo")))
    if not partenze:
        raise SchedaError("serve almeno una [[partenza]]", file, "partenza")

    fermate = []
    for i, f in enumerate(c.get("fermata", []), start=1):
        codice = str(f.get("codice", ""))
        if gtfs.fermata(codice) is None:
            raise SchedaError(f"la fermata {codice!r} non esiste nel GTFS", file, f"fermata[{i}]")
        fermate.append(FermataVicina(codice, f.get("nome")))
    if not fermate:
        raise SchedaError("serve almeno una [[fermata]]", file, "fermata")

    domande = []
    for i, d in enumerate(c.get("domanda", []), start=1):
        if not d.get("d") or not d.get("r"):
            raise SchedaError("servono d (domanda) e r (risposta)", file, f"domanda[{i}]")
        domande.append(Domanda(d["d"], d["r"]))

    return Luogo(
        slug=slug, nome=c["nome"], titolo=c["titolo"], h1=c["h1"], descrizione=c["descrizione"],
        categoria=c["categoria"], zona=c["zona"], indirizzo=c["indirizzo"], coordinate=(coord[0], coord[1]),
        risposta=c["risposta"], ultimo_controllo=c["ultimo_controllo"], partenze=partenze, ritorno=c["ritorno"],
        fermate=fermate, titolo_fermate=c["titolo_fermate"], in_questi_giorni=c.get("in_questi_giorni"),
        domande=domande, consiglio=c.get("consiglio"), og_image=c["og_image"], og_alt=c["og_alt"], corpo=corpo,
    )
