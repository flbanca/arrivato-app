# motore/apertura.py
# Una nuova apertura (ristorante, bar, locale): i campi del locale più un Posto con le fermate vicine.
# Spec: 2026-12-05-nuove-aperture-design.md.
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from .elenchi import CATEGORIE_APERTURA
from .errori import SchedaError
from .gtfs import Gtfs
from .luogo import SLUG, _etichetta, _stringa
from .posto import Posto, crea_posto
from .scheda import leggi_scheda

DESCRIZIONE_MAX = 160
GIORNI_IN_ANTICIPO = 60
NOTI = {"tipo", "nome", "categoria", "indirizzo", "coordinate", "apertura", "fonte", "sito", "descrizione", "ultimo_controllo"}


@dataclass
class Apertura:
    slug: str
    nome: str
    categoria: str
    apertura: date
    fonte: str
    sito: str | None
    descrizione: str
    ultimo_controllo: date
    posto: Posto


def _data(valore, file: str, campo: str, esempio: str) -> date:
    if not isinstance(valore, date) or isinstance(valore, datetime):
        raise SchedaError(f"serve una data, per esempio {esempio}", file, campo)
    return valore


def _https(valore, file: str, campo: str) -> str:
    testo = _stringa(valore, file, campo)
    if not testo.startswith("https://"):
        raise SchedaError("serve un indirizzo che inizia con https://", file, campo)
    return testo


def carica_apertura(testo: str, file: str, gtfs: Gtfs) -> Apertura:
    slug = file.rsplit("/", 1)[-1].removesuffix(".md")
    if not SLUG.match(slug):
        raise SchedaError("il nome del file deve essere minuscolo con trattini, per esempio caffe-esempio.md", file)
    if slug == "index":
        raise SchedaError("index.md non è ammesso: aperture/index.html è l'elenco; usa il nome del locale", file)
    c, corpo = leggi_scheda(testo, file)
    if c.get("tipo") != "apertura":
        raise SchedaError('in schede/aperture/ serve tipo = "apertura"', file, "tipo")
    sconosciuti = set(c) - NOTI
    if sconosciuti:
        raise SchedaError(f"campi non previsti: {', '.join(sorted(sconosciuti))}", file)
    if corpo.strip():
        raise SchedaError("un'apertura non ha testo dopo la seconda riga +++: la descrizione va nel campo descrizione", file, "corpo")

    nome = _etichetta(c.get("nome"), file, "nome")
    categoria = _stringa(c.get("categoria"), file, "categoria")
    if categoria not in CATEGORIE_APERTURA:
        raise SchedaError(f"categoria non ammessa; scegli tra: {', '.join(CATEGORIE_APERTURA)}", file, "categoria")
    indirizzo = _etichetta(c.get("indirizzo"), file, "indirizzo")
    fonte = _https(c.get("fonte"), file, "fonte")
    sito = _https(c["sito"], file, "sito") if "sito" in c else None
    descrizione = _etichetta(c.get("descrizione"), file, "descrizione")
    if len(descrizione) > DESCRIZIONE_MAX:
        raise SchedaError(f"al massimo {DESCRIZIONE_MAX} caratteri (ora {len(descrizione)})", file, "descrizione")
    ultimo = _data(c.get("ultimo_controllo"), file, "ultimo_controllo", "2026-12-05")
    apertura = _data(c.get("apertura"), file, "apertura", "2026-12-01")
    if apertura > ultimo + timedelta(days=GIORNI_IN_ANTICIPO):
        raise SchedaError(f"l'apertura è più di {GIORNI_IN_ANTICIPO} giorni dopo l'ultimo controllo: aggiungi la scheda più avanti",
                          file, "apertura")
    posto = crea_posto(slug, nome, indirizzo, c.get("coordinate"), fonte, ultimo, gtfs, file)
    return Apertura(slug=slug, nome=nome, categoria=categoria, apertura=apertura, fonte=fonte, sito=sito,
                    descrizione=descrizione, ultimo_controllo=ultimo, posto=posto)
