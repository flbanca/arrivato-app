# motore/locale.py
# Un locale di cui si parla (ristorante, bar, locale): i campi del locale più un Posto con le fermate vicine.
# Spec: 2026-12-05-nuove-aperture-design.md.
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from .elenchi import CATEGORIE_LOCALE
from .errori import SchedaError
from .gtfs import Gtfs
from .luogo import SLUG, _etichetta, _stringa
from .posto import Posto, crea_posto
from .scheda import leggi_scheda

ETICHETTA_MAX = 40
DESCRIZIONE_MAX = 160
GIORNI_IN_ANTICIPO = 60
GIORNI_FONTI = 60
TESTATE_MIN = 2
MESE = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")
NOTI = {"tipo", "nome", "categoria", "etichetta", "mese", "indirizzo", "coordinate", "ne_parlano", "apertura",
        "sito", "descrizione", "ultimo_controllo"}
CAMPI_CITAZIONE = {"testata", "url", "data"}


@dataclass(frozen=True)
class Citazione:
    testata: str
    url: str
    data: date


@dataclass
class Locale:
    slug: str
    nome: str
    categoria: str
    etichetta: str
    mese: tuple[int, int]
    ne_parlano: list[Citazione]
    apertura: date | None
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


def _mese(valore, ultimo: date, file: str) -> tuple[int, int]:
    m = MESE.match(valore) if isinstance(valore, str) else None
    if not m:
        raise SchedaError('serve il mese come testo AAAA-MM, per esempio "2026-12"', file, "mese")
    mese = (int(m.group(1)), int(m.group(2)))
    if mese > (ultimo.year, ultimo.month):
        raise SchedaError("il mese è dopo l'ultimo controllo", file, "mese")
    return mese


def _ne_parlano(valore, ultimo: date, file: str) -> list[Citazione]:
    campo = "ne_parlano"
    if not isinstance(valore, list) or not all(isinstance(v, dict) for v in valore):
        raise SchedaError('serve un elenco di { testata = "…", url = "https://…", data = AAAA-MM-GG }', file, campo)
    citazioni = []
    for v in valore:
        if set(v) != CAMPI_CITAZIONE:
            raise SchedaError("ogni voce vuole solo testata, url e data", file, campo)
        testata = _etichetta(v["testata"], file, campo)
        url = _https(v["url"], file, campo)
        data = _data(v["data"], file, campo, "2026-12-02")
        if not (ultimo - timedelta(days=GIORNI_FONTI) <= data <= ultimo):
            raise SchedaError(f"l'articolo di {testata} deve essere degli ultimi {GIORNI_FONTI} giorni prima dell'ultimo controllo",
                              file, campo)
        citazioni.append(Citazione(testata, url, data))
    if len({c.testata.casefold() for c in citazioni}) < TESTATE_MIN:
        raise SchedaError(f"servono almeno {TESTATE_MIN} testate diverse che ne parlano", file, campo)
    return citazioni


def carica_locale(testo: str, file: str, gtfs: Gtfs) -> Locale:
    slug = file.rsplit("/", 1)[-1].removesuffix(".md")
    if not SLUG.match(slug):
        raise SchedaError("il nome del file deve essere minuscolo con trattini, per esempio caffe-esempio.md", file)
    if slug == "index":
        raise SchedaError("index.md non è ammesso: locali/index.html è l'elenco; usa il nome del locale", file)
    c, corpo = leggi_scheda(testo, file)
    if c.get("tipo") != "locale":
        raise SchedaError('in schede/locali/ serve tipo = "locale"', file, "tipo")
    sconosciuti = set(c) - NOTI
    if sconosciuti:
        raise SchedaError(f"campi non previsti: {', '.join(sorted(sconosciuti))}", file)
    if corpo.strip():
        raise SchedaError("un locale non ha testo dopo la seconda riga +++: la descrizione va nel campo descrizione", file, "corpo")

    nome = _etichetta(c.get("nome"), file, "nome")
    categoria = _stringa(c.get("categoria"), file, "categoria")
    if categoria not in CATEGORIE_LOCALE:
        raise SchedaError(f"categoria non ammessa; scegli tra: {', '.join(CATEGORIE_LOCALE)}", file, "categoria")
    indirizzo = _etichetta(c.get("indirizzo"), file, "indirizzo")
    etichetta = _etichetta(c.get("etichetta"), file, "etichetta")
    if len(etichetta) > ETICHETTA_MAX:
        raise SchedaError(f"al massimo {ETICHETTA_MAX} caratteri (ora {len(etichetta)})", file, "etichetta")
    sito = _https(c["sito"], file, "sito") if "sito" in c else None
    descrizione = _etichetta(c.get("descrizione"), file, "descrizione")
    if len(descrizione) > DESCRIZIONE_MAX:
        raise SchedaError(f"al massimo {DESCRIZIONE_MAX} caratteri (ora {len(descrizione)})", file, "descrizione")
    ultimo = _data(c.get("ultimo_controllo"), file, "ultimo_controllo", "2026-12-05")
    mese = _mese(c.get("mese"), ultimo, file)
    ne_parlano = _ne_parlano(c.get("ne_parlano"), ultimo, file)
    apertura = None
    if "apertura" in c:
        apertura = _data(c["apertura"], file, "apertura", "2026-12-01")
        if apertura > ultimo + timedelta(days=GIORNI_IN_ANTICIPO):
            raise SchedaError(f"l'apertura è più di {GIORNI_IN_ANTICIPO} giorni dopo l'ultimo controllo", file, "apertura")
    posto = crea_posto(slug, nome, indirizzo, c.get("coordinate"), sito or ne_parlano[0].url, ultimo, gtfs, file)
    return Locale(slug=slug, nome=nome, categoria=categoria, etichetta=etichetta, mese=mese, ne_parlano=ne_parlano,
                  apertura=apertura, sito=sito, descrizione=descrizione, ultimo_controllo=ultimo, posto=posto)
