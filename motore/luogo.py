# motore/luogo.py
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from .elenchi import CATEGORIE, ZONE
from .errori import SchedaError
from .gtfs import PASSAGGI_MINIMI, Gtfs
from .scheda import leggi_scheda
from .testo import blocchi, in_linea

OG_IMAGE = re.compile(r"^[a-z0-9-]+\.(jpg|png)$")
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
# Campi di testo libero: passano anche da in_linea (segnaposto, link, grassetto).
TESTI_LIBERI = ("indirizzo", "risposta")
# Etichette di testo semplice: finiscono nell'HTML con e() e nei metadati, quindi niente segnaposto.
ETICHETTE_SEMPLICI = ("nome", "titolo", "h1", "descrizione", "titolo_fermate", "og_alt")
VIETATI_IN_ETICHETTA = re.compile(r"[{}\[\]]|\*\*")
# Campi-etichetta: testo non vuoto, ma niente segnaposto.
ETICHETTE = ("categoria", "zona", "og_image")
TESTI = TESTI_LIBERI + ETICHETTE_SEMPLICI + ETICHETTE
FACOLTATIVI = ("in_questi_giorni", "cta_linea", "consiglio", "partenza", "fermata", "domanda", "riquadri", "corpo", "ritorno_per", "ritorno")
NOTI = set(TESTI) | set(FACOLTATIVI) | {"tipo", "coordinate", "ultimo_controllo"}
CHIAVI_PARTENZA = {"da", "tempo", "passi", "dopo", "minuti", "titolo", "tratta"}
CHIAVI_TRATTA = {"modo", "linee", "sali", "scendi", "fermate", "minuti", "fino"}
CHIAVI_RITORNO_PER = {"per", "come"}
MODI = ("piedi", "bus", "tram", "metro", "treno")
NOMI_MODO = {"bus": "Bus", "tram": "Tram", "metro": "Metro", "treno": "Treno"}
# Tempo totale della partenza: «40» oppure «45–50» con il trattino lungo.
MINUTI = re.compile(r"^\d{1,3}(?:–\d{1,3})?$")
CHIAVI_FERMATA = {"codice", "nome", "linee", "poche_corse"}
CHIAVI_RIQUADRI = {"linee", "fermata", "da_porta_susa", "da_porta_nuova"}
CHIAVI_DOMANDA = {"d", "r"}

@dataclass
class Tratta:
    modo: str
    linee: tuple[str, ...] = ()
    sali: str | None = None
    scendi: str | None = None
    fermate: int | None = None
    minuti: int | None = None
    fino: str | None = None

def titolo_partenza(tratte: list["Tratta"]) -> str:
    """«Bus 72, senza cambi», «Bus 52, poi 72», «Bus 11, poi tram 9». I tratti a piedi non sono cambi."""
    mezzi = [t for t in tratte if t.modo != "piedi"]
    if not mezzi:
        return "A piedi"
    testo = f"{NOMI_MODO[mezzi[0].modo]} {mezzi[0].linee[0]}"
    if len(mezzi) == 1:
        return testo + ", senza cambi"
    for prima, t in zip(mezzi, mezzi[1:]):
        testo += f", poi {t.linee[0]}" if t.modo == prima.modo else f", poi {NOMI_MODO[t.modo].lower()} {t.linee[0]}"
    return testo

@dataclass
class Partenza:
    da: str
    tempo: str | None
    passi: list[str]
    dopo: str | None
    minuti: str | None = None
    titolo: str | None = None
    tratte: list[Tratta] = field(default_factory=list)

    @property
    def titolo_mostrato(self) -> str | None:
        """Il titolo del riquadro: quello scritto nella scheda, se no quello composto dalle tratte."""
        if self.titolo:
            return self.titolo
        return titolo_partenza(self.tratte) if self.tratte else None

@dataclass
class RitornoPer:
    per: str
    come: str

@dataclass
class FermataVicina:
    codice: str
    nome_mostrato: str | None
    linee: tuple[str, ...] | None = None  # None = tutte le linee del GTFS

@dataclass
class Riquadri:
    linee: list[str]
    fermata: str
    da_porta_susa: str
    da_porta_nuova: str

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
    riquadri: Riquadri
    corpo: str
    cta_linea: str | None = None  # None = prima linea dei riquadri; "" = invito senza linea
    ritorno_per: list[RitornoPer] = field(default_factory=list)

    @property
    def linea_invito(self) -> str | None:
        """La linea nel titolo dell'invito: cta_linea; se no l'ultima tratta con un mezzo della prima partenza
        con le tratte (quella che arriva al posto); se no la prima di riquadri.linee. "" = titolo senza linea."""
        if self.cta_linea is not None:
            return self.cta_linea or None
        for p in self.partenze:
            if p.tratte:
                mezzi = [t for t in p.tratte if t.modo != "piedi"]
                if mezzi:
                    return mezzi[-1].linee[0]
                break
        return self.riquadri.linee[0]

def _stringa(valore, file: str, campo: str) -> str:
    if valore is None or (isinstance(valore, str) and not valore.strip()):
        raise SchedaError("manca o è vuoto", file, campo)
    if not isinstance(valore, str):
        raise SchedaError("deve essere un testo", file, campo)
    return valore

def _etichetta(valore, file: str, campo: str) -> str:
    testo = _stringa(valore, file, campo)
    if VIETATI_IN_ETICHETTA.search(testo):
        raise SchedaError("qui va testo semplice: niente {linee}, {fermata:…}, **grassetto** o [link]", file, campo)
    return testo

def _verifica_testo(valore: str, gtfs: Gtfs, file: str, campo: str) -> None:
    try:
        in_linea(valore, gtfs)
    except SchedaError as e:
        raise SchedaError(e.messaggio, file, campo) from None

def _testo(valore, gtfs: Gtfs, file: str, campo: str) -> str:
    _stringa(valore, file, campo)
    _verifica_testo(valore, gtfs, file, campo)
    return valore

def _chiavi(tabella: dict, ammesse: set[str], file: str, campo: str) -> None:
    sconosciute = set(tabella) - ammesse
    if sconosciute:
        raise SchedaError(f"chiavi non previste: {', '.join(sorted(sconosciute))}", file, campo)

def _tabelle(c: dict, chiave: str, file: str) -> list[dict]:
    valore = c.get(chiave, [])
    if not isinstance(valore, list) or not all(isinstance(x, dict) for x in valore):
        raise SchedaError(f"usa [[{chiave}]] per ogni voce", file, chiave)
    return valore

def _controlla_consiglio(consiglio: dict, gtfs: Gtfs, file: str) -> None:
    for chiave, esiste, cosa in (("fermate", lambda x: gtfs.fermata(x) is not None, "la fermata"),
                                 ("linee", gtfs.linea_esiste, "la linea")):
        valori = consiglio.get(chiave, [])
        if not isinstance(valori, list):
            raise SchedaError("deve essere una lista", file, f"consiglio.{chiave}")
        for v in valori:
            if not isinstance(v, str) or not esiste(v):
                raise SchedaError(f"{cosa} {v!r} non esiste nel GTFS", file, f"consiglio.{chiave}")
    if "citta" in consiglio and not isinstance(consiglio["citta"], bool):
        raise SchedaError("deve essere true o false", file, "consiglio.citta")
    if "quando" in consiglio:
        from .feed import EMOJI_RE, WHEN_MAX  # qui: feed importa già i moduli delle schede
        quando = consiglio["quando"]
        if not isinstance(quando, str) or not quando.strip() or quando != quando.strip() or "\n" in quando:
            raise SchedaError("serve un testo breve su una riga, per esempio \"Sabato\"", file, "consiglio.quando")
        if len(quando) > WHEN_MAX:
            raise SchedaError(f"al massimo {WHEN_MAX} caratteri (ora sono {len(quando)})", file, "consiglio.quando")
        if EMOJI_RE.search(quando):
            raise SchedaError("niente emoji", file, "consiglio.quando")

def _riquadri(c: dict, gtfs: Gtfs, file: str) -> Riquadri:
    r = c.get("riquadri")
    if not isinstance(r, dict):
        raise SchedaError("serve la tabella [riquadri] con linee, fermata, da_porta_susa, da_porta_nuova", file, "riquadri")
    _chiavi(r, CHIAVI_RIQUADRI, file, "riquadri")
    linee = r.get("linee")
    if not isinstance(linee, list) or not linee or not all(isinstance(x, str) for x in linee):
        raise SchedaError("serve una lista di linee, per esempio [\"72\", \"72/\"]", file, "riquadri.linee")
    for x in linee:
        if not gtfs.linea_esiste(x):
            raise SchedaError(f"la linea {x} non esiste nel GTFS", file, "riquadri.linee")
    fermata = str(r.get("fermata", ""))
    if gtfs.fermata(fermata) is None:
        raise SchedaError(f"la fermata {fermata!r} non esiste nel GTFS", file, "riquadri.fermata")
    return Riquadri(list(linee), fermata,
                    _etichetta(r.get("da_porta_susa"), file, "riquadri.da_porta_susa"),
                    _etichetta(r.get("da_porta_nuova"), file, "riquadri.da_porta_nuova"))

def _codice_fermata(t: dict, chiave: str, gtfs: Gtfs, file: str, campo: str) -> str | None:
    if chiave not in t:
        return None
    v = t[chiave]
    if isinstance(v, bool) or not isinstance(v, (str, int)):
        raise SchedaError("serve il codice della fermata, per esempio \"2441\"", file, f"{campo}.{chiave}")
    v = str(v)
    if gtfs.fermata(v) is None:
        raise SchedaError(f"la fermata {v!r} non esiste nel GTFS", file, f"{campo}.{chiave}")
    return v

def _intero(t: dict, chiave: str, minimo: int, massimo: int, file: str, campo: str) -> int | None:
    if chiave not in t:
        return None
    v = t[chiave]
    if isinstance(v, bool) or not isinstance(v, int) or not minimo <= v <= massimo:
        raise SchedaError(f"serve un numero intero da {minimo} a {massimo}, senza virgolette", file, f"{campo}.{chiave}")
    return v

def _tratta(t: dict, gtfs: Gtfs, file: str, campo: str) -> Tratta:
    _chiavi(t, CHIAVI_TRATTA, file, campo)
    modo = t.get("modo")
    if modo not in MODI:
        raise SchedaError(f"modo non ammesso; scegli tra: {', '.join(MODI)}", file, f"{campo}.modo")
    sali = _codice_fermata(t, "sali", gtfs, file, campo)
    scendi = _codice_fermata(t, "scendi", gtfs, file, campo)
    fermate = _intero(t, "fermate", 1, 60, file, campo)
    minuti = _intero(t, "minuti", 1, 120, file, campo)
    if modo == "piedi":
        if "linee" in t:
            raise SchedaError("una tratta a piedi non ha linee", file, f"{campo}.linee")
        if fermate is not None:
            raise SchedaError("una tratta a piedi non conta fermate: usa minuti", file, f"{campo}.fermate")
        if minuti is None:
            raise SchedaError("per una tratta a piedi servono i minuti", file, f"{campo}.minuti")
        fino = _etichetta(t["fino"], file, f"{campo}.fino") if "fino" in t else None
        if scendi is None and fino is None:
            raise SchedaError('serve scendi (il codice della fermata) oppure fino (per esempio "allo stadio")', file, campo)
        return Tratta(modo, (), sali, scendi, None, minuti, fino)
    if "fino" in t:
        raise SchedaError("fino serve solo per le tratte a piedi: qui usa scendi", file, f"{campo}.fino")
    linee = t.get("linee")
    if not isinstance(linee, list) or not linee or not all(isinstance(x, str) for x in linee):
        raise SchedaError('serve una lista di linee, per esempio ["72", "72/"]', file, f"{campo}.linee")
    for x in linee:
        if not gtfs.linea_esiste(x):
            raise SchedaError(f"la linea {x} non esiste nel GTFS", file, f"{campo}.linee")
    if scendi is None:
        raise SchedaError("serve il codice della fermata dove scendi", file, f"{campo}.scendi")
    for chiave, codice in (("sali", sali), ("scendi", scendi)):
        if codice is not None and not set(linee) & set(gtfs.fermata(codice).linee):
            raise SchedaError(f"nessuna delle linee {', '.join(linee)} ferma a {codice}", file, f"{campo}.{chiave}")
    return Tratta(modo, tuple(linee), sali, scendi, fermate, minuti, None)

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

    for k in ETICHETTE:
        _stringa(c.get(k), file, k)
    for k in ETICHETTE_SEMPLICI:
        _etichetta(c.get(k), file, k)
    for k in TESTI_LIBERI:
        _testo(c.get(k), gtfs, file, k)
    if not OG_IMAGE.match(c["og_image"]):
        raise SchedaError("deve essere un nome di file minuscolo che finisce in .jpg o .png, per esempio og-x.jpg", file, "og_image")
    if c["categoria"] not in CATEGORIE:
        raise SchedaError(f"categoria non ammessa; scegli tra: {', '.join(CATEGORIE)}", file, "categoria")
    if c["zona"] not in ZONE:
        raise SchedaError(f"zona non ammessa; scegli tra: {', '.join(ZONE)}", file, "zona")
    coord = c.get("coordinate")
    if not (isinstance(coord, list) and len(coord) == 2 and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in coord)):
        raise SchedaError("servono [latitudine, longitudine]", file, "coordinate")
    ultimo = c.get("ultimo_controllo")
    if not isinstance(ultimo, date) or isinstance(ultimo, datetime):
        raise SchedaError("serve una data, per esempio 2026-11-27", file, "ultimo_controllo")
    if "in_questi_giorni" in c:
        _testo(c["in_questi_giorni"], gtfs, file, "in_questi_giorni")
    consiglio = c.get("consiglio")
    if consiglio is not None and not isinstance(consiglio, dict):
        raise SchedaError("deve essere una tabella [consiglio]", file, "consiglio")
    if consiglio:
        _controlla_consiglio(consiglio, gtfs, file)
    if corpo.strip():
        try:
            blocchi(corpo, gtfs)
        except SchedaError as e:
            raise SchedaError(e.messaggio, file, "corpo") from None

    partenze = []
    for i, p in enumerate(_tabelle(c, "partenza", file), start=1):
        campo = f"partenza[{i}]"
        _chiavi(p, CHIAVI_PARTENZA, file, campo)
        da = _etichetta(p.get("da"), file, f"{campo}.da")
        tratte = [_tratta(t, gtfs, file, f"{campo}.tratta[{j}]")
                  for j, t in enumerate(_tabelle(p, "tratta", file), start=1)]
        minuti = None
        if "minuti" in p or tratte:
            minuti = p.get("minuti")
            if not isinstance(minuti, str) or not MINUTI.match(minuti):
                raise SchedaError('servono i minuti in tutto, a piedi compresi: "40" oppure "45–50" (trattino lungo)', file, f"{campo}.minuti")
        titolo = _etichetta(p["titolo"], file, f"{campo}.titolo") if "titolo" in p else None
        tempo = _etichetta(p["tempo"], file, f"{campo}.tempo") if ("tempo" in p or not tratte) else None
        passi = p.get("passi", [] if tratte else None)
        if not isinstance(passi, list) or (not passi and not tratte):
            raise SchedaError("serve una lista con almeno un passo", file, f"{campo}.passi")
        for passo in passi:
            _testo(passo, gtfs, file, f"{campo}.passi")
        dopo = _testo(p["dopo"], gtfs, file, f"{campo}.dopo") if "dopo" in p else None
        partenze.append(Partenza(da, tempo, list(passi), dopo, minuti, titolo, tratte))
    if not partenze:
        raise SchedaError("serve almeno una [[partenza]]", file, "partenza")

    fermate = []
    for i, f in enumerate(_tabelle(c, "fermata", file), start=1):
        campo = f"fermata[{i}]"
        _chiavi(f, CHIAVI_FERMATA, file, campo)
        codice = f.get("codice")
        if isinstance(codice, bool) or not isinstance(codice, (str, int)):
            raise SchedaError("serve il codice della fermata", file, f"{campo}.codice")
        codice = str(codice)
        if gtfs.fermata(codice) is None:
            raise SchedaError(f"la fermata {codice!r} non esiste nel GTFS", file, campo)
        nome = _testo(f["nome"], gtfs, file, f"{campo}.nome") if "nome" in f else None
        linee = None
        # poche_corse = true: la scheda sa che da qui passano poche corse e la fermata serve lo stesso
        # (all'aeroporto la fermata GTT ha solo linee extraurbane rare): niente controllo sui passaggi.
        poche_corse = f.get("poche_corse", False)
        if "poche_corse" in f and poche_corse is not True:
            raise SchedaError("si scrive solo poche_corse = true; se non serve, togli la riga", file, f"{campo}.poche_corse")
        if "linee" in f:
            valore = f["linee"]
            if not isinstance(valore, list) or not valore or not all(isinstance(x, str) for x in valore):
                raise SchedaError("serve una lista di linee", file, f"{campo}.linee")
            estranee = [x for x in valore if x not in gtfs.fermata(codice).linee]
            if estranee:
                raise SchedaError(f"queste linee non passano dalla fermata {codice}: {', '.join(estranee)}", file, f"{campo}.linee")
            linee = tuple(valore)
            for x in linee if not poche_corse else ():
                n = gtfs.passaggi(codice, x)
                if n is not None and n < PASSAGGI_MINIMI:
                    volte = "volta" if n == 1 else "volte"
                    raise SchedaError(f"la linea {x} passa da qui solo {n} {volte} al giorno: toglila dalla lista "
                                      f"(sotto {PASSAGGI_MINIMI} non aiuta chi aspetta)", file, f"{campo}.linee")
        elif not poche_corse:
            tutte = gtfs.fermata(codice).linee
            frequenti = tuple(x for x in tutte if (n := gtfs.passaggi(codice, x)) is None or n >= PASSAGGI_MINIMI)
            if not frequenti:
                raise SchedaError(f"da questa fermata le linee passano meno di {PASSAGGI_MINIMI} volte al giorno: "
                                  "togli la fermata (o scrivi poche_corse = true se serve lo stesso)", file, campo)
            if frequenti != tutte:
                linee = frequenti
        fermate.append(FermataVicina(codice, nome, linee))
    if not fermate:
        raise SchedaError("serve almeno una [[fermata]]", file, "fermata")

    domande = []
    for i, d in enumerate(_tabelle(c, "domanda", file), start=1):
        campo = f"domanda[{i}]"
        _chiavi(d, CHIAVI_DOMANDA, file, campo)
        domande.append(Domanda(_testo(d.get("d"), gtfs, file, f"{campo}.d"),
                               _testo(d.get("r"), gtfs, file, f"{campo}.r")))

    riquadri = _riquadri(c, gtfs, file)
    cta_linea = c.get("cta_linea")
    if cta_linea is not None:
        if not isinstance(cta_linea, str):
            raise SchedaError('deve essere un testo: una linea di riquadri.linee oppure "" per nessuna linea', file, "cta_linea")
        if cta_linea and cta_linea not in riquadri.linee:
            raise SchedaError(f"la linea {cta_linea!r} non è tra riquadri.linee ({', '.join(riquadri.linee)})", file, "cta_linea")

    ritorno_per = []
    for i, r in enumerate(_tabelle(c, "ritorno_per", file), start=1):
        campo = f"ritorno_per[{i}]"
        _chiavi(r, CHIAVI_RITORNO_PER, file, campo)
        ritorno_per.append(RitornoPer(_etichetta(r.get("per"), file, f"{campo}.per"),
                                      _testo(r.get("come"), gtfs, file, f"{campo}.come")))

    ritorno = c.get("ritorno", "")
    if not isinstance(ritorno, str):
        raise SchedaError("deve essere un testo", file, "ritorno")
    if ritorno.strip():
        _verifica_testo(ritorno, gtfs, file, "ritorno")
    elif not ritorno_per:
        raise SchedaError("manca o è vuoto: scrivi il ritorno, oppure usa [[ritorno_per]]", file, "ritorno")

    return Luogo(
        slug=slug, nome=c["nome"], titolo=c["titolo"], h1=c["h1"], descrizione=c["descrizione"],
        categoria=c["categoria"], zona=c["zona"], indirizzo=c["indirizzo"], coordinate=(coord[0], coord[1]),
        risposta=c["risposta"], ultimo_controllo=ultimo, partenze=partenze, ritorno=ritorno,
        fermate=fermate, titolo_fermate=c["titolo_fermate"], in_questi_giorni=c.get("in_questi_giorni"),
        domande=domande, consiglio=consiglio, og_image=c["og_image"], og_alt=c["og_alt"], riquadri=riquadri, corpo=corpo,
        cta_linea=cta_linea, ritorno_per=ritorno_per,
    )
