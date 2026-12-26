"""Fonti piccole e indipendenti (dal 26/12/2026): gallerie, Magazzino sul Po, Off Topic, MAU e MAO.

Chieste da Francesca per avere anche eventi meno noti. Gli id cominciano tutti con «scena-»: insieme danno al massimo
tre proposte per mattina, sempre da valutare. Gli eventi a pagamento restano avvisi, corsi e visite guidate si scartano.
Restano fuori Bunker (il suo calendario ha solo corsi) e Sodo (nessun calendario trovato): si segnalano a mano.
"""
import html
import re
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

from redazione.comune import prezzo
from redazione.luoghi_fissi import ALTRE_SEDI, GALLERIE, MAGAZZINO_SUL_PO, MAO, MAU, OFF_TOPIC
from redazione.modello import Candidato
from redazione.rete import ErroreFonte

ROMA = ZoneInfo("Europe/Rome")
MESI = {m: i for i, m in enumerate(["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
                                    "settembre", "ottobre", "novembre", "dicembre"], 1)}
MESE = "(" + "|".join(MESI) + ")"
GIORNI_RIMASTI = 7            # una mostra già aperta si propone se resta almeno una settimana per vederla

URL_GALLERIE = "https://www.torinoartgalleries.it/"
URL_MAGAZZINO = "https://www.magazzinosulpo.com/eventi/"
URL_OFF_TOPIC = "https://offtopictorino.it/"
URL_MAU = ("https://www.museoarteurbana.it/category/events/feed/", "https://www.museoarteurbana.it/category/mostre/feed/")
URL_MAO = "https://www.maotorino.it/it/mostre-eventi/in-programma/"

FUORI_CITTA = re.compile(r"sansicario|cesana|sestriere|bardonecchia|torre pellice", re.I)
SEDE_SCRITTA = re.compile(r"\b((?:via|corso|piazza|largo)\s+[A-ZÀ-Ù][\w’' ]{2,30}?,?\s*\d+)(?:/\w)?\s*[–,-]\s*(?:\d{5}\s*)?Torino",
                          re.I)
CONTENUTO = "{http://purl.org/rss/1.0/modules/content/}encoded"


def _testo(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def _righe(s: str) -> list[str]:
    return [r for r in (_testo(p) for p in re.split(r"<br\s*/?>", s or "")) if r]


def _via(indirizzo: str | None) -> str:
    """«Via Menabrea, 1» e «via Menabrea 1» sono lo stesso posto."""
    return re.sub(r"[^\w]+", " ", (indirizzo or "").split("/")[0]).strip().lower()


def _punti(s: str) -> date:
    g, m, a = s.split(".")
    return date(int(a), int(m), int(g))


def _ora(h: str | None, m: str | None) -> str | None:
    return f"{int(h):02d}:{m or '00'}" if h else None


def _anno_vicino(giorno: int, mese: int, riferimento: date) -> date:
    """La data senza anno: quella dell'anno di riferimento, o del successivo se cadrebbe più di due mesi prima."""
    g = date(riferimento.year, mese, giorno)
    return g.replace(year=g.year + 1) if g < riferimento - timedelta(days=60) else g


def _pagina(scarica, url: str) -> str:
    return scarica(url).decode("utf-8", "replace")


def _pagina_o_niente(scarica, url: str) -> str:
    """La pagina di un singolo evento: se manca si va avanti senza, non cade tutta la fonte."""
    try:
        return _pagina(scarica, url)
    except ErroreFonte:
        return ""


# --- Torino Art Galleries: una mostra per galleria, con l'inaugurazione ---

def leggi_gallerie(scarica, oggi: date, giorni: int = 10) -> list[Candidato]:
    voci = re.findall(r'(?s)<li class="section__list__item">.*?</li>', _pagina(scarica, URL_GALLERIE))
    if not voci:
        raise ErroreFonte("Torino Art Galleries: nessuna galleria nella pagina (ha cambiato forma?)")
    out = []
    for v in voci:
        nome = re.search(r'(?s)class="gallery_name">\s*<a href="([^"]+)">(.*?)</a>', v)
        titolo = re.search(r'(?s)class="exhibit_title">(.*?)</h3>', v)
        date_ = re.search(r"(\d{1,2}\.\d{1,2}\.\d{4})\s*-\s*(\d{1,2}\.\d{1,2}\.\d{4})", v)
        if not (nome and titolo and date_):
            continue                              # galleria senza una mostra in corso
        apre, fine = _punti(date_[1]), _punti(date_[2])
        vernice = re.search(r"OPENING:\s*(\d{1,2}\.\d{1,2}\.\d{4})", v)
        inizio = apre
        if vernice and timedelta(0) <= apre - _punti(vernice[1]) <= timedelta(days=7):
            inizio = _punti(vernice[1])
        if inizio > oggi + timedelta(days=giorni) or fine < max(inizio, oggi + timedelta(days=GIORNI_RIMASTI)):
            continue
        righe = _righe(titolo[1])
        if not righe:
            continue
        # La pagina della galleria dice se la mostra è in un'altra sede, anche fuori Torino.
        scheda = _pagina_o_niente(scarica, nome[1])
        i = scheda.find('id="exhibits-list"')
        blocco = re.split(r'<li id="exhibit-id-', scheda[i:]) if i >= 0 else []
        testo = next((_testo("<" + b) for b in blocco if righe[0].lower() in _testo(b).lower()), "")
        if FUORI_CITTA.search(testo[:1500]):
            continue
        slug = nome[1].rstrip("/").rsplit("/", 1)[-1]
        indirizzo, coordinate = GALLERIE.get(slug, (None, None))
        altrove = SEDE_SCRITTA.search(testo[:400])
        if altrove and _via(altrove[1]) != _via(indirizzo):
            indirizzo = altrove[1][0].lower() + altrove[1][1:].replace(",", "")
            coordinate = ALTRE_SEDI.get(indirizzo.lower())     # sede mai vista: niente fermate, non quelle sbagliate
        galleria = _testo(nome[2])
        intero = " – ".join(righe[:2])
        out.append(Candidato(
            id=f"scena-gallerie-{slug}-{apre.isoformat()}", titolo=intero if len(intero) <= 90 else righe[0],
            inizio=inizio, fine=fine, ora=None, luogo=f"{galleria}, {indirizzo}" if indirizzo else galleria,
            coordinate=coordinate, prezzo="?", categorie=("Mostra",), fonte_nome="Torino Art Galleries",
            fonte_url=nome[1], testo=testo))
    return out


# --- Magazzino sul Po: concerti e serate, «10 Gennaio ore 18:00», prezzo in chiaro ---

def leggi_magazzino(scarica, oggi: date, giorni: int = 10) -> list[Candidato]:
    voci = re.split(r'<div class="wpcp-single-item">', _pagina(scarica, URL_MAGAZZINO))[1:]
    if not voci:
        raise ErroreFonte("Magazzino sul Po: nessun evento nella pagina (ha cambiato forma?)")
    out, visti = [], set()
    for v in voci:
        titolo = re.search(r'(?s)class="wpcp-product-title"><a href="([^"]+)">(.*?)</a>', v)
        costo = re.search(r'(?s)class="wpcp-product-price">(.*?)</div>', v)
        quando = re.search(r'class="wpcp-product-content">\s*(\d{1,2}) ' + MESE + r"(?: ore (\d{1,2})[.:](\d{2}))?", v, re.I)
        if not titolo or not quando or titolo[1] in visti:
            continue
        visti.add(titolo[1])
        giorno = _anno_vicino(int(quando[1]), MESI[quando[2].lower()], oggi)
        if not (oggi <= giorno <= oggi + timedelta(days=giorni)):
            continue
        cartellino = _testo(costo[1]) if costo else ""
        gratis = bool(re.search(r"entrata libera|ingresso (?:libero|gratuito)|^0,00", cartellino, re.I))
        testo = _testo(_pagina_o_niente(scarica, titolo[1])) if gratis else ""
        out.append(Candidato(
            id="scena-magazzino-" + titolo[1].rstrip("/").rsplit("/", 1)[-1] + f"-{giorno.isoformat()}",
            titolo=_testo(titolo[2]), inizio=giorno, fine=giorno, ora=_ora(quando[3], quando[4]),
            luogo="Magazzino sul Po, Murazzi del Po, lato sinistro", coordinate=MAGAZZINO_SUL_PO,
            prezzo="gratis" if gratis else prezzo(cartellino), categorie=("Musica",),
            fonte_nome="Magazzino sul Po", fonte_url=titolo[1], testo=testo))
    return out


# --- Off Topic: i prossimi eventi in home; quelli con una biglietteria sono a pagamento ---

BIGLIETTERIE = re.compile(r"xceed\.me|ticket|dice\.fm|eventbrite|vivaticket|mailticket|diyticket", re.I)


def leggi_off_topic(scarica, oggi: date, giorni: int = 10) -> list[Candidato]:
    voci = re.split(r'(?=<div class="jet-listing-grid__item )', _pagina(scarica, URL_OFF_TOPIC))[1:]
    if not voci:
        raise ErroreFonte("Off Topic: nessun evento nella pagina (ha cambiato forma?)")
    out = []
    for v in voci:
        numero = re.search(r'data-post-id="(\d+)"', v)
        campi = [_testo(c) for c in re.findall(r'dynamic-field__content">([^<]*)', v)]
        titolo = re.search(r"(?s)elementor-heading-title[^>]*>(.*?)</h", v)
        quando = re.fullmatch(r"(\d{1,2}) " + MESE + r" (\d{4})", campi[0], re.I) if campi else None
        ora = re.search(r"(\d{1,2}):(\d{2})", campi[1]) if len(campi) > 1 else None
        if not (numero and titolo and quando and ora):
            continue                              # l'archivio dei video ha la data ma non l'ora
        giorno = date(int(quando[3]), MESI[quando[2].lower()], int(quando[1]))
        if not (oggi <= giorno <= oggi + timedelta(days=giorni)):
            continue
        nome = re.sub(r"\s*(?:\||–)\s*OFF TOPIC\s*$", "", _testo(titolo[1]), flags=re.I)
        link = re.search(r'data-url="([^"]*)"', v)
        link = html.unescape(link[1]) if link else ""
        out.append(Candidato(
            id=f"scena-offtopic-{numero[1]}", titolo=nome, inizio=giorno, fine=giorno, ora=_ora(ora[1], ora[2]),
            luogo="Off Topic, via Pallavicino 35", coordinate=OFF_TOPIC,
            prezzo="pagamento" if BIGLIETTERIE.search(link) else "?",
            categorie=("Teatro",) if "teatro" in nome.lower() else ("Musica",),
            fonte_nome="Off Topic", fonte_url=link or URL_OFF_TOPIC))
    return out


# --- MAU, Museo d'Arte Urbana: articoli con la data nel testo ---

INTERVALLO = re.compile(r"\b(?:dal|dall['’])\s*(\d{1,2})(?:\s+" + MESE + r")?\s+al(?:l['’])?\s*(\d{1,2})\s+" + MESE
                        + r"(?:\s+(\d{4}))?", re.I)
GIORNO = re.compile(r"(?:luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica|\bil)\s+(\d{1,2})"
                    r"(?:\s+e\s+(\d{1,2}))?\s+" + MESE + r"(?:\s+(\d{4}))?", re.I)
ORA_TESTO = re.compile(r"\bore\s+(\d{1,2})(?:[.:](\d{2}))?", re.I)


def _date_mau(testo: str, scritto: date) -> tuple[date, date] | None:
    trovate = [m for m in (INTERVALLO.search(testo), GIORNO.search(testo)) if m]
    if not trovate:
        return None
    m = min(trovate, key=lambda m: m.start())
    if m.re is INTERVALLO:
        mese_fine = MESI[m[4].lower()]
        mese_inizio = MESI[m[2].lower()] if m[2] else mese_fine
        a = date(int(m[5]), mese_inizio, int(m[1])) if m[5] else _anno_vicino(int(m[1]), mese_inizio, scritto)
        if m[5] and mese_inizio > mese_fine:
            a = a.replace(year=a.year - 1)        # «dal 20 dicembre al 10 gennaio 2027»
        b = date(a.year + (mese_fine < mese_inizio), mese_fine, int(m[3]))
        return a, b
    mese = MESI[m[3].lower()]
    a = date(int(m[4]), mese, int(m[1])) if m[4] else _anno_vicino(int(m[1]), mese, scritto)
    return a, a.replace(day=int(m[2])) if m[2] else a


def leggi_mau(scarica, oggi: date, giorni: int = 10) -> list[Candidato]:
    out, visti = [], set()
    for url in URL_MAU:
        try:
            radice = ET.fromstring(scarica(url))
        except ET.ParseError as e:
            raise ErroreFonte(f"MAU: il feed non si legge ({e})") from e
        if radice.find("channel") is None:
            raise ErroreFonte("MAU: non è un feed RSS (ha cambiato forma?)")
        for item in radice.iter("item"):
            link = (item.findtext("link") or "").strip()
            titolo = _testo(item.findtext("title"))
            testo = _testo(item.findtext("description")) + " " + _testo(item.findtext(CONTENUTO))
            if not link or not titolo or link in visti:
                continue
            visti.add(link)
            scritto = parsedate_to_datetime(item.findtext("pubDate")).astimezone(ROMA).date()
            try:
                date_ = _date_mau(testo, scritto)
            except ValueError:                    # «31 novembre»: un refuso nell'articolo
                continue
            if not date_ or date_[1] < oggi or date_[0] > oggi + timedelta(days=giorni):
                continue
            ora = ORA_TESTO.search(testo[:1000]) if date_[0] == date_[1] else None
            mostra = date_[0] != date_[1] or bool(re.search(r"inaugura|vernissage", testo[:600], re.I))
            via = re.search(r"\bvia\s+[A-Z][\wàèéìòù]+(?:\s+[A-Z][\wàèéìòù]+)*\s*\d+(?:/\w)?", testo[:1200], re.I)
            out.append(Candidato(
                id="scena-mau-" + link.rstrip("/").rsplit("/", 1)[-1], titolo=titolo, inizio=date_[0], fine=date_[1],
                ora=_ora(ora[1], ora[2]) if ora else None,
                luogo="MAU, Borgo Campidoglio" + (f", {via[0]}" if via else ""), coordinate=MAU, prezzo=prezzo(testo),
                categorie=("Mostra",) if mostra else ("Evento",), fonte_nome="MAU", fonte_url=link, testo=testo))
    return out


# --- MAO, Museo d'Arte Orientale: la pagina «In programma» ---

DATE_MAO = re.compile(r"(\d{1,2}) " + MESE + r" (\d{4})(?:\s*-\s*(\d{1,2}) " + MESE + r" (\d{4}))?", re.I)


def leggi_mao(scarica, oggi: date, giorni: int = 10) -> list[Candidato]:
    voci = re.split(r'<div class="the-labels-cat">', _pagina(scarica, URL_MAO))[1:]
    if not voci:
        raise ErroreFonte("MAO: nessun evento nella pagina (ha cambiato forma?)")
    out = []
    for v in voci:
        tipi = tuple(_testo(t) for t in re.findall(r"<span[^>]*>([^<]*)</span>", v.split("</div>", 1)[0]))
        titolo = re.search(r'(?s)<h3><a href="([^"]+)"[^>]*>(.*?)</a>', v)
        blocco = re.search(r'(?s)class="the-labels-date">(.*?)</div>', v)
        quando = DATE_MAO.search(_testo(blocco[1])) if blocco else None
        if not titolo or not quando:
            continue
        inizio = date(int(quando[3]), MESI[quando[2].lower()], int(quando[1]))
        fine = date(int(quando[6]), MESI[quando[5].lower()], int(quando[4])) if quando[4] else inizio
        if fine < oggi or inizio > oggi + timedelta(days=giorni):
            continue
        # Il menu del sito nomina biglietti e visite guidate: la scheda dell'evento comincia dal titolo.
        scheda = _pagina_o_niente(scarica, titolo[1])
        scheda = scheda[max(scheda.find("<h1"), 0):]
        testo = _testo(re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", scheda))
        i = testo.find("Potrebbe interessarti")
        testo = testo[:i] if i > 0 else testo.split("Welcome #Tempopresente")[0]
        # «Visita a pagamento (ingresso gratuito con Abbonamento Musei)» è a pagamento: qui il prezzo vince.
        costo = "pagamento" if re.search(r"€|\beuro\b|a pagamento", testo, re.I) else prezzo(testo)
        etichette = " ".join(re.findall(r"event_tag[^>]*>([^<]*)</a>", scheda))
        guidata = "Visita guidata" if re.search(r"visit[ae] guidat", f"{etichette} {_testo(titolo[2])}", re.I) else None
        # I laboratori si prenotano da maodidattica; monologhi e concerti restano spettacoli.
        atelier = "maodidattica" in testo and not re.search(r"monologo|concerto", testo, re.I)
        atelier = "Laboratorio" if atelier else None
        ora = ORA_TESTO.search(testo) if inizio == fine else None
        out.append(Candidato(
            id="scena-mao-" + titolo[1].rstrip("/").rsplit("/", 1)[-1], titolo=_testo(titolo[2]), inizio=inizio,
            fine=fine, ora=_ora(ora[1], ora[2]) if ora else None, luogo="MAO, via San Domenico 11", coordinate=MAO,
            prezzo=costo, categorie=tuple(t for t in (*tipi, guidata, atelier) if t), fonte_nome="MAO", fonte_url=titolo[1],
            testo=testo))
    return out
