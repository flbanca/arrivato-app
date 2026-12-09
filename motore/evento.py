# motore/evento.py
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from .elenchi import CATEGORIE_CON_BIGLIETTO, CATEGORIE_EVENTO, STATI_EVENTO
from .errori import SchedaError
from .gtfs import Gtfs
from .posto import Posto
from .luogo import Luogo, SLUG, _chiavi, _controlla_consiglio, _etichetta, _stringa, _tabelle, _testo
from .scheda import leggi_scheda
from .tempo import ErroreTempo, rome_datetime
from .testo import blocchi

SLUG_ANNO = re.compile(r"-\d{4}$")
OBBLIGATORI = ("nome", "categoria", "luogo", "inizio", "fine", "stato", "fonte", "ultimo_controllo")
FACOLTATIVI = ("orari", "orario", "edizione_precedente", "effetti_mezzi", "titolo", "h1", "descrizione", "consiglio",
               "artista", "organizzatore", "organizzatore_url", "biglietti")
NOTI = {"tipo"} | set(OBBLIGATORI) | set(FACOLTATIVI)
CHIAVI_ORARIO = {"giorni", "ore"}

@dataclass
class Orario:
    giorni: str
    ore: str

@dataclass
class Evento:
    slug: str
    nome: str
    categoria: str
    luogo: Luogo | Posto
    inizio: datetime
    fine: datetime
    tutto_il_giorno: bool
    orari: str | None
    stato: str
    fonte: str
    edizione_precedente: str | None
    effetti_mezzi: str | None
    titolo: str
    h1: str
    descrizione: str
    ultimo_controllo: date
    consiglio: dict | None
    corpo: str
    # Dalla fonte ufficiale, solo se c'è: vanno nei dati strutturati per Google e si vedono nella pagina.
    artista: str | None = None
    organizzatore: str | None = None
    organizzatore_url: str | None = None
    biglietti: str | None = None
    # Tabella «Quando è aperto»: vuota se l'evento non ha orari a giorni.
    orario: list[Orario] = field(default_factory=list)

def _data(valore, fine: bool, file: str, campo: str) -> datetime:
    if valore is None:
        raise SchedaError("manca o è vuoto", file, campo)
    if not isinstance(valore, date):
        raise SchedaError("serve una data (2026-12-15) o una data con ora (2026-12-15T21:00)", file, campo)
    try:
        return rome_datetime(valore, end=fine)
    except ErroreTempo as e:
        raise SchedaError(str(e), file, campo) from None

def _https(c: dict, file: str, campo: str) -> str | None:
    if campo not in c:
        return None
    valore = _stringa(c[campo], file, campo)
    if not valore.startswith("https://"):
        raise SchedaError("serve un indirizzo che inizia con https://", file, campo)
    return valore

def carica_evento(testo: str, file: str, gtfs: Gtfs, luoghi: dict[str, Luogo | Posto]) -> Evento:
    slug = file.rsplit("/", 1)[-1].removesuffix(".md")
    if not SLUG.match(slug):
        raise SchedaError("il nome del file deve essere minuscolo con trattini, per esempio villaggio-di-natale-2026.md", file)
    if not SLUG_ANNO.search(slug):
        raise SchedaError("il nome del file deve finire con l'anno, per esempio villaggio-di-natale-2026.md", file)
    c, corpo = leggi_scheda(testo, file)
    if c.get("tipo") != "evento":
        raise SchedaError('in schede/eventi/ serve tipo = "evento"', file, "tipo")
    sconosciuti = set(c) - NOTI
    if sconosciuti:
        raise SchedaError(f"campi non previsti: {', '.join(sorted(sconosciuti))}", file)

    nome = _etichetta(c.get("nome"), file, "nome")
    categoria = _stringa(c.get("categoria"), file, "categoria")
    if categoria not in CATEGORIE_EVENTO:
        raise SchedaError(f"categoria non ammessa; scegli tra: {', '.join(CATEGORIE_EVENTO)}", file, "categoria")
    stato = _stringa(c.get("stato"), file, "stato")
    if stato not in STATI_EVENTO:
        raise SchedaError(f"stato non ammesso; scegli tra: {', '.join(STATI_EVENTO)}", file, "stato")
    fonte = _stringa(c.get("fonte"), file, "fonte")
    if not fonte.startswith("https://"):
        raise SchedaError("la fonte deve essere un indirizzo che inizia con https://", file, "fonte")
    slug_luogo = _stringa(c.get("luogo"), file, "luogo")
    luogo = luoghi.get(slug_luogo)
    if luogo is None:
        raise SchedaError(f"il luogo {slug_luogo!r} non esiste in schede/luoghi/ né in schede/posti/; disponibili: {', '.join(sorted(luoghi))}", file, "luogo")

    inizio = _data(c.get("inizio"), False, file, "inizio")
    fine = _data(c.get("fine"), True, file, "fine")
    if fine < inizio:
        raise SchedaError("la fine è prima dell'inizio", file, "fine")
    tutto = not isinstance(c["inizio"], datetime) and not isinstance(c["fine"], datetime)

    ultimo = c.get("ultimo_controllo")
    if not isinstance(ultimo, date) or isinstance(ultimo, datetime):
        raise SchedaError("serve una data, per esempio 2026-12-03", file, "ultimo_controllo")

    orari = _etichetta(c["orari"], file, "orari") if "orari" in c else None
    precedente = None
    if "edizione_precedente" in c:
        precedente = _stringa(c["edizione_precedente"], file, "edizione_precedente")
        if not SLUG.match(precedente):
            raise SchedaError("serve lo slug di un altro evento, per esempio villaggio-di-natale-2025", file, "edizione_precedente")
    effetti = _testo(c["effetti_mezzi"], gtfs, file, "effetti_mezzi") if "effetti_mezzi" in c else None
    titolo = _etichetta(c["titolo"], file, "titolo") if "titolo" in c else f"Come arrivare a {nome} con i mezzi – arrivaTO"
    h1 = _etichetta(c["h1"], file, "h1") if "h1" in c else f"Come arrivare a {nome} con i mezzi"
    descrizione = (_etichetta(c["descrizione"], file, "descrizione") if "descrizione" in c else
                   f"{nome}: date, linee e fermate per arrivare a {luogo.nome} con bus, tram e metro GTT.")
    consiglio = c.get("consiglio")
    if consiglio is not None and not isinstance(consiglio, dict):
        raise SchedaError("deve essere una tabella [consiglio]", file, "consiglio")
    if consiglio:
        _controlla_consiglio(consiglio, gtfs, file)
        if consiglio.get("citta") is True and categoria in CATEGORIE_CON_BIGLIETTO:
            raise SchedaError(f"un evento «{categoria}» ha biglietti o posti limitati: non può essere per tutta la città; "
                              "togli citta = true (resta un avviso sulle fermate del luogo)", file, "consiglio.citta")
    if corpo.strip():
        try:
            blocchi(corpo, gtfs)
        except SchedaError as e:
            raise SchedaError(e.messaggio, file, "corpo") from None

    artista = _etichetta(c["artista"], file, "artista") if "artista" in c else None
    organizzatore = _etichetta(c["organizzatore"], file, "organizzatore") if "organizzatore" in c else None
    organizzatore_url = _https(c, file, "organizzatore_url")
    if organizzatore_url and not organizzatore:
        raise SchedaError("serve anche il campo organizzatore, con il nome", file, "organizzatore_url")
    biglietti = _https(c, file, "biglietti")

    orario = []
    for i, o in enumerate(_tabelle(c, "orario", file), start=1):
        campo = f"orario[{i}]"
        _chiavi(o, CHIAVI_ORARIO, file, campo)
        orario.append(Orario(_etichetta(o.get("giorni"), file, f"{campo}.giorni"),
                             _etichetta(o.get("ore"), file, f"{campo}.ore")))

    return Evento(slug=slug, nome=nome, categoria=categoria, luogo=luogo, inizio=inizio, fine=fine,
                  tutto_il_giorno=tutto, orari=orari, stato=stato, fonte=fonte, edizione_precedente=precedente,
                  effetti_mezzi=effetti, titolo=titolo, h1=h1, descrizione=descrizione,
                  ultimo_controllo=ultimo, consiglio=consiglio, corpo=corpo, artista=artista,
                  organizzatore=organizzatore, organizzatore_url=organizzatore_url, biglietti=biglietti,
                  orario=orario)
