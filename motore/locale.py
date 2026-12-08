# motore/locale.py
# Un locale di cui si parla (ristorante, bar, locale): i campi del locale più un Posto con le fermate vicine.
# Spec: 2026-12-05-nuove-aperture-design.md.
import re
import tomllib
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
# Una voce di ne_parlano è un articolo di una testata o un post Instagram di un profilo in dati/profili-locali.toml.
POST_INSTAGRAM = re.compile(r"^https://(www\.)?instagram\.com/(p|reel)/[A-Za-z0-9_-]+/?$")
INSTAGRAM = re.compile(r"^https://(www\.)?instagram\.com/")
PROFILO = re.compile(r"^[a-z0-9._]{1,30}$")
FILE_PROFILI = "dati/profili-locali.toml"
MESE = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")
GIORNI_BREVI = {"lun": "lunedì", "mar": "martedì", "mer": "mercoledì", "gio": "giovedì", "ven": "venerdì",
                "sab": "sabato", "dom": "domenica"}
GIORNI_ORDINE = ("lun", "mar", "mer", "gio", "ven", "sab", "dom")
_G = "(?:lun|mar|mer|gio|ven|sab|dom)"
GIORNI_RE = re.compile(rf"^{_G}(?:-{_G})?(?:,{_G}(?:-{_G})?)*$")
ORA = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")
TELEFONO = re.compile(r"^\+39\d{6,11}$")
PRENOTAZIONI = ("online", "telefono", "online e telefono", "non serve")
FONTI_INFO = {"sito": "sul sito del locale", "instagram": "sul profilo Instagram del locale",
              "prenotazione": "sulla pagina di prenotazione del locale"}
CAMPI_INFO = ("orario", "chiuso", "prenotazione", "telefono", "prenota_url", "prezzo", "menu_url", "pagamenti",
              "instagram", "servizi")
ELENCO_MAX = 8
NOTI = {"tipo", "nome", "categoria", "etichetta", "mese", "indirizzo", "coordinate", "ne_parlano", "apertura",
        "sito", "descrizione", "ultimo_controllo", *CAMPI_INFO, "fonte_info"}
CAMPI_CITAZIONE = {"testata", "url", "data"}


@dataclass(frozen=True)
class Citazione:
    testata: str
    url: str
    data: date


@dataclass(frozen=True)
class Orario:
    giorni: str   # «mar-sab», «dom», «lun,mer»
    dalle: str    # «19:00»
    alle: str     # «23:30»


@dataclass(frozen=True)
class InfoLocale:
    orario: tuple[Orario, ...] = ()
    chiuso: str | None = None
    prenotazione: str | None = None      # "online", "telefono", "online e telefono", "non serve"
    telefono: str | None = None          # "+393348244232"
    prenota_url: str | None = None
    prezzo: str | None = None
    menu_url: str | None = None
    pagamenti: tuple[str, ...] = ()
    instagram: str | None = None         # "smelt.torino", senza @
    servizi: tuple[str, ...] = ()
    fonte_info: str | None = None        # "sito", "instagram", "prenotazione"

    @property
    def vuota(self) -> bool:
        return not any(getattr(self, k) for k in CAMPI_INFO)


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
    info: InfoLocale = InfoLocale()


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


def leggi_profili(testo: str, file: str = FILE_PROFILI) -> dict[str, str | None]:
    """Profili Instagram ammessi come voci: nome (senza @) -> testata a cui appartiene, o None."""
    try:
        voci = tomllib.loads(testo).get("profilo", [])
    except tomllib.TOMLDecodeError as err:
        raise SchedaError(f"TOML non valido: {err}", file) from err
    profili = {}
    for v in voci:
        if not isinstance(v, dict) or not set(v) <= {"nome", "testata"} or "nome" not in v:
            raise SchedaError("ogni [[profilo]] vuole nome e, se serve, testata", file, "profilo")
        nome = v["nome"]
        if not isinstance(nome, str) or not PROFILO.match(nome):
            raise SchedaError(f"nome del profilo non valido: {nome!r} (minuscolo, senza @)", file, "profilo")
        if nome in profili:
            raise SchedaError(f"profilo ripetuto: {nome}", file, "profilo")
        profili[nome] = _etichetta(v["testata"], file, "profilo") if "testata" in v else None
    return profili


def _voce(testata: str, url: str, profili: dict[str, str | None], file: str) -> str:
    """La chiave che dice se due citazioni sono la stessa voce: un profilo e la sua testata contano una volta."""
    campo = "ne_parlano"
    if INSTAGRAM.match(url):
        if not POST_INSTAGRAM.match(url):
            raise SchedaError(f"per {testata} serve il link a un post o a un reel Instagram, non al profilo", file, campo)
        nome = testata.removeprefix("@")
        if not testata.startswith("@") or nome not in profili:
            raise SchedaError(f"{testata}: un post Instagram conta solo se è di un profilo in {FILE_PROFILI}, "
                              "scritto come @nome", file, campo)
        return (profili[nome] or testata).casefold()
    if testata.startswith("@"):
        raise SchedaError(f"{testata}: un nome con @ vuole il link a un post Instagram", file, campo)
    return testata.casefold()


def _ne_parlano(valore, ultimo: date, file: str, profili: dict[str, str | None]) -> list[Citazione]:
    campo = "ne_parlano"
    if not isinstance(valore, list) or not all(isinstance(v, dict) for v in valore):
        raise SchedaError('serve un elenco di { testata = "…", url = "https://…", data = AAAA-MM-GG }', file, campo)
    citazioni, voci = [], set()
    for v in valore:
        if set(v) != CAMPI_CITAZIONE:
            raise SchedaError("ogni voce vuole solo testata, url e data", file, campo)
        testata = _etichetta(v["testata"], file, campo)
        url = _https(v["url"], file, campo)
        data = _data(v["data"], file, campo, "2026-12-02")
        if not (ultimo - timedelta(days=GIORNI_FONTI) <= data <= ultimo):
            raise SchedaError(f"l'articolo di {testata} deve essere degli ultimi {GIORNI_FONTI} giorni prima dell'ultimo controllo",
                              file, campo)
        voci.add(_voce(testata, url, profili, file))
        citazioni.append(Citazione(testata, url, data))
    if len(voci) < TESTATE_MIN:
        raise SchedaError(f"servono almeno {TESTATE_MIN} voci diverse che ne parlano: testate o profili di {FILE_PROFILI}",
                          file, campo)
    return citazioni


def _elenco(valore, file: str, campo: str) -> tuple[str, ...]:
    if not isinstance(valore, list) or not valore or len(valore) > ELENCO_MAX:
        raise SchedaError(f"serve un elenco da 1 a {ELENCO_MAX} voci", file, campo)
    return tuple(_etichetta(v, file, campo) for v in valore)


def _orario(valore, file: str) -> tuple[Orario, ...]:
    if not isinstance(valore, list) or not valore:
        raise SchedaError('serve un elenco di { giorni = "mar-sab", dalle = "19:00", alle = "23:30" }', file, "orario")
    fasce = []
    for v in valore:
        if not isinstance(v, dict) or set(v) != {"giorni", "dalle", "alle"}:
            raise SchedaError("ogni fascia vuole solo giorni, dalle e alle", file, "orario")
        if not isinstance(v["giorni"], str) or not GIORNI_RE.match(v["giorni"]):
            raise SchedaError("giorni come lun, mar, mer, gio, ven, sab, dom; intervalli con il trattino: mar-sab", file, "orario")
        for k in ("dalle", "alle"):
            if not isinstance(v[k], str) or not ORA.match(v[k]):
                raise SchedaError(f"{k}: serve l'ora come HH:MM, per esempio 19:00", file, "orario")
        for parte in v["giorni"].split(","):
            if "-" in parte:
                a, b = parte.split("-")
                if GIORNI_ORDINE.index(a) > GIORNI_ORDINE.index(b):
                    raise SchedaError(f"{parte} va dalla fine alla settimana all'inizio: dividi in due intervalli, "
                                      "per esempio sab-dom,lun-mar", file, "orario")
        fasce.append(Orario(v["giorni"], v["dalle"], v["alle"]))
    return tuple(fasce)


def _info(c: dict, file: str) -> InfoLocale:
    if not any(k in c for k in CAMPI_INFO):
        if "fonte_info" in c:
            raise SchedaError("fonte_info serve solo se la scheda ha delle info utili", file, "fonte_info")
        return InfoLocale()
    fonte = c.get("fonte_info")
    if not isinstance(fonte, str) or fonte not in FONTI_INFO:
        raise SchedaError(f"serve fonte_info, uno tra: {', '.join(FONTI_INFO)}. Le info utili vengono solo dai canali del locale",
                          file, "fonte_info")
    telefono = None
    if "telefono" in c:
        telefono = _stringa(c["telefono"], file, "telefono")
        if not TELEFONO.match(telefono):
            raise SchedaError('serve il numero con il prefisso, senza spazi: "+393348244232"', file, "telefono")
    prenotazione = None
    if "prenotazione" in c:
        prenotazione = _stringa(c["prenotazione"], file, "prenotazione")
        if prenotazione not in PRENOTAZIONI:
            raise SchedaError(f"scegli tra: {', '.join(PRENOTAZIONI)}", file, "prenotazione")
    instagram = None
    if "instagram" in c:
        instagram = _stringa(c["instagram"], file, "instagram")
        if not PROFILO.match(instagram):
            raise SchedaError("il nome del profilo, minuscolo e senza @", file, "instagram")
    return InfoLocale(
        orario=_orario(c["orario"], file) if "orario" in c else (),
        chiuso=_etichetta(c["chiuso"], file, "chiuso") if "chiuso" in c else None,
        prenotazione=prenotazione, telefono=telefono,
        prenota_url=_https(c["prenota_url"], file, "prenota_url") if "prenota_url" in c else None,
        prezzo=_etichetta(c["prezzo"], file, "prezzo") if "prezzo" in c else None,
        menu_url=_https(c["menu_url"], file, "menu_url") if "menu_url" in c else None,
        pagamenti=_elenco(c["pagamenti"], file, "pagamenti") if "pagamenti" in c else (),
        instagram=instagram,
        servizi=_elenco(c["servizi"], file, "servizi") if "servizi" in c else (),
        fonte_info=fonte)


def telefono_mostrato(numero: str) -> str:
    n = numero.removeprefix("+39")
    return f"{n[:3]} {n[3:6]} {n[6:]}" if n.startswith("3") else f"{n[:3]} {n[3:7]} {n[7:]}"


def _un_giorno(parte: str) -> str:
    if "-" in parte:
        a, b = parte.split("-")
        return f"da {GIORNI_BREVI[a]} a {GIORNI_BREVI[b]}"
    return GIORNI_BREVI[parte]


def giorni_mostrati(giorni: str) -> str:
    parti = [_un_giorno(p) for p in giorni.split(",")]
    return parti[0] if len(parti) == 1 else ", ".join(parti[:-1]) + " e " + parti[-1]


def carica_locale(testo: str, file: str, gtfs: Gtfs, profili: dict[str, str | None] | None = None) -> Locale:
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
    ne_parlano = _ne_parlano(c.get("ne_parlano"), ultimo, file, profili or {})
    apertura = None
    if "apertura" in c:
        apertura = _data(c["apertura"], file, "apertura", "2026-12-01")
        if apertura > ultimo + timedelta(days=GIORNI_IN_ANTICIPO):
            raise SchedaError(f"l'apertura è più di {GIORNI_IN_ANTICIPO} giorni dopo l'ultimo controllo", file, "apertura")
    info = _info(c, file)
    posto = crea_posto(slug, nome, indirizzo, c.get("coordinate"), sito or ne_parlano[0].url, ultimo, gtfs, file)
    return Locale(slug=slug, nome=nome, categoria=categoria, etichetta=etichetta, mese=mese, ne_parlano=ne_parlano,
                  apertura=apertura, sito=sito, descrizione=descrizione, ultimo_controllo=ultimo, posto=posto, info=info)
