# motore/scioperi.py
# Scioperi dei mezzi a Torino (issue flbanca/arrivato#302): lettura delle due fonti, filtro su Torino,
# pagina /scioperi/ e avviso in home. Niente rete qui: le fonti le scarica scripts/scioperi.py e le passa
# come testo; il build legge il risultato da _scioperi.json.
# Fonti: elenco ufficiale del Ministero dei Trasporti (tabella di scioperi.mit.gov.it) e canale pubblico
# degli avvisi GTT (t.me/s/gttavvisi). Le fasce di garanzia non si scrivono mai a memoria.
import html
import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from .layout import BASE, MESI, briciole_jsonld, con_arrivato, e, head, jsonld, link_esterno, piede, testata

ROMA = ZoneInfo("Europe/Rome")
MIT_PAGINA = "https://scioperi.mit.gov.it/scioperi"
# Dal rifacimento del sito (dicembre 2026) il feed RSS dà solo 20 voci e ne salta altre: si legge la tabella.
MIT_ELENCO = MIT_PAGINA + "?per_page=100"
GTT_CANALE = "https://t.me/s/gttavvisi?q=sciopero"
GTT_AVVISI = "https://www.gtt.to.it/cms/avvisi-e-informazioni-di-servizio"
GIORNI = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]
AVVISO_GIORNI = 3  # l'avviso in home compare da 3 giorni prima
AVVISI_GTT_GIORNI = 10  # avvisi GTT sullo sciopero degli ultimi 10 giorni
FILE_DATI = "_scioperi.json"


# ---------- Ministero ----------

def _data(s: str) -> date | None:
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", s or "")
    return date(int(m.group(3)), int(m.group(2)), int(m.group(1))) if m else None


def leggi_elenco(pagina: str) -> list[dict]:
    """Ogni riga della tabella del Ministero (attributi data-*) diventa un dizionario con i campi che ci servono.
    Gli scioperi revocati o già effettuati restano fuori."""
    voci = []
    for riga in re.findall(r"<tr\b([^>]*\bdata-inizio=[^>]*)>", pagina):
        campi = {k: " ".join(html.unescape(v).split()) for k, v in re.findall(r'\bdata-([a-z]+)="([^"]*)"', riga)}
        inizio = _data(campi["inizio"]) if "inizio" in campi else None
        if not inizio or campi.get("stato", "").lower().startswith(("revocat", "effettuat")):
            continue
        voci.append({
            # la tabella non dà un numero allo sciopero: giorno d'inizio più data e ora di ricezione
            "id": f"{inizio:%Y%m%d}-{re.sub(r'[^0-9]', '', campi.get('ricezione', ''))}",
            "inizio": inizio,
            "fine": _data(campi.get("fine", "")) or inizio,
            "settore": campi.get("settore", ""),
            "rilevanza": campi.get("rilevanza", ""),
            "regione": campi.get("regione", ""),
            "provincia": campi.get("provincia", ""),
            "modalita": campi.get("modalita", ""),
            "sindacati": campi.get("sindacato", ""),
            "categoria": campi.get("categoria", ""),
            "note": campi.get("note", ""),
        })
    return voci


_TPL = re.compile(r"\bTPL\b|TRASPORTO PUBBLICO LOCALE|AUTOFERROTRANVIER|AUTOFILOFERROTRANVI", re.I)


def _tpl_di_altre_aziende(s: dict) -> bool:
    """Negli scioperi di più settori «*TPL» può rimandare a una nota con le sole aziende coinvolte
    («*PER TPL SOCC. FER. SUD EST, SAD, …»): se GTT non c'è, a Torino i mezzi non si fermano."""
    nota = s.get("note", "").upper()
    if "*TPL" not in s["modalita"].upper() or not re.match(r"\*\s*PER TPL SOC", nota):
        return False
    return not re.search(r"\bG\.?T\.?T\b|TORINESE TRASPORTI", nota)


def riguarda_torino(s: dict) -> bool:
    """Sciopero che può fermare bus, tram e metro a Torino.
    - trasporto pubblico locale nazionale, se non riguarda una sola azienda di un'altra città;
    - trasporto pubblico locale in Piemonte, provincia di Torino o tutte le province, se non è di un'altra azienda;
    - sciopero generale o plurisettoriale nazionale che nomina il trasporto pubblico locale, se la nota
      del Ministero non lo limita ad aziende di altre città."""
    settore = s["settore"].lower()
    regione = s["regione"].strip().lower()
    provincia = s["provincia"].strip().lower()
    categoria = s["categoria"].upper()
    altra_azienda = re.search(r"\bSOC(?:\.|IET)", categoria) and "GTT" not in categoria
    if settore == "trasporto pubblico locale":
        if regione == "italia":
            return not altra_azienda
        if regione == "piemonte" and provincia in ("torino", "tutte"):
            return not altra_azienda
        return False
    if settore in ("generale", "plurisettoriale") and regione == "italia":
        if _tpl_di_altre_aziende(s):
            return False
        return bool(_TPL.search(s["modalita"] + " " + s["categoria"])) or settore == "generale"
    return False


def giorno_mezzi(s: dict) -> date:
    """Il giorno in cui si fermano i mezzi. Negli scioperi di più settori il Ministero lo scrive nel testo
    («*TPL: INTERA PRESTAZIONE DEL 22/1», «2/2 TPL E MARITTIMO 4 ORE»): se c'è, vale quello."""
    if s["settore"].lower() != "trasporto pubblico locale":
        testo = s["modalita"]
        # prima «2/2 TPL …», poi «TPL … 22/1» senza superare il «-» o il «;» che separano i settori
        m = re.search(r"\b(\d{1,2})/(\d{1,2})\s+TPL\b", testo, re.I) or re.search(r"TPL[^;\-]*?\b(\d{1,2})/(\d{1,2})\b", testo, re.I)
        if m:
            g, mese = int(m.group(1)), int(m.group(2))
            anno = s["inizio"].year + (1 if mese < s["inizio"].month else 0)
            try:
                return date(anno, mese, g)
            except ValueError:
                pass
    return s["inizio"]


# ---------- Canale GTT ----------

def leggi_canale(pagina: str) -> list[dict]:
    """Messaggi del canale pubblico GTT: id, quando (ISO, con fuso) e testo semplice."""
    messaggi = []
    for blocco in re.split(r'(?=<div class="tgme_widget_message_wrap)', pagina):
        post = re.search(r'data-post="gttavvisi/(\d+)"', blocco)
        testo = re.search(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', blocco, re.S)
        quando = re.search(r'<time[^>]*datetime="([^"]+)"', blocco)
        if not (post and testo and quando):
            continue
        t = re.sub(r"<br\s*/?>", "\n", testo.group(1))
        t = html.unescape(re.sub(r"<[^>]+>", "", t))
        t = "\n".join(" ".join(r.split()) for r in t.split("\n")).strip()
        t = re.sub(r"\n{2,}", "\n", t)
        messaggi.append({"id": post.group(1), "quando": quando.group(1), "testo": t})
    return messaggi


def avvisi_sciopero(messaggi: list[dict], adesso: datetime) -> list[dict]:
    """Gli avvisi GTT che parlano di sciopero, degli ultimi giorni, dal più recente."""
    limite = adesso - timedelta(days=AVVISI_GTT_GIORNI)
    scelti = [m for m in messaggi if "sciopero" in m["testo"].lower() and datetime.fromisoformat(m["quando"]) >= limite]
    return sorted(scelti, key=lambda m: m["quando"], reverse=True)[:5]


_MESI_RE = "|".join(MESI)


def date_nominate(testo: str, anno: int) -> set[date]:
    """«venerdi' 4 Dicembre 2026» → {2026-12-04}."""
    trovate = set()
    for g, mese, a in re.findall(rf"\b(\d{{1,2}})\s+({_MESI_RE})(?:\s+(\d{{4}}))?", testo, re.I):
        try:
            trovate.add(date(int(a) if a else anno, MESI.index(mese.lower()) + 1, int(g)))
        except ValueError:
            pass
    return trovate


def gtt_non_coinvolta(messaggi: list[dict], giorno: date) -> bool:
    for m in messaggi:
        t = m["testo"].lower()
        if "non è coinvolta" in t or "non e' coinvolta" in t or "non coinvolta" in t:
            if giorno in date_nominate(m["testo"], giorno.year):
                return True
    return False


def annunci_gtt(messaggi: list[dict], oggi: date) -> list[dict]:
    """Gli scioperi che GTT annuncia sul canale («Venerdì 20 Novembre 2026 è previsto uno sciopero…»), da oggi in poi.
    GTT li annuncia 3-4 giorni prima: è la fonte che arriva anche quando l'elenco del Ministero non risponde."""
    per_giorno: dict[date, dict] = {}
    for m in sorted(messaggi, key=lambda m: m["quando"]):
        if not re.search(r"previst[oa] uno sciopero", m["testo"], re.I):
            continue
        scritto = datetime.fromisoformat(m["quando"]).astimezone(ROMA).date()
        giorni = date_nominate(m["testo"], scritto.year) or ({scritto} if re.search(r"odiern|nella giornata", m["testo"], re.I) else set())
        righe = m["testo"].split("\n")
        for g in giorni:
            if g >= oggi:
                per_giorno[g] = {"id": f"gtt-{m['id']}", "post": m["id"], "giorno": g.isoformat(), "inizio": g.isoformat(),
                                 "fine": g.isoformat(), "titolo": righe[0].strip().rstrip(".:"), "testo": "\n".join(righe[1:]).strip()}
    return [per_giorno[g] for g in sorted(per_giorno)]


# ---------- Dati per la pagina ----------

def componi(elenco: str | None, canale: str | None, adesso: datetime, precedente: dict | None = None) -> dict:
    """Mette insieme le due fonti. Una fonte che non ha risposto (None) riusa la lettura buona precedente.
    Un elenco del Ministero senza nemmeno uno sciopero in tutta Italia vale come una mancata risposta."""
    letto = adesso.isoformat(timespec="minutes")
    precedente = precedente or {}
    fonti = dict(precedente.get("fonti") or {})
    lette = leggi_elenco(elenco) if elenco is not None else []
    if lette:
        oggi = adesso.date()
        voci = []
        for s in lette:
            if not riguarda_torino(s):
                continue
            giorno = giorno_mezzi(s)
            if max(giorno, s["fine"]) < oggi:
                continue
            voci.append({**s, "inizio": s["inizio"].isoformat(), "fine": s["fine"].isoformat(), "giorno": giorno.isoformat()})
        voci.sort(key=lambda v: (v["giorno"], v["id"]))
        scioperi = voci
        fonti["mit"] = {"ok": True, "letto": letto}
    else:
        scioperi = precedente.get("scioperi")
        fonti["mit"] = {"ok": False, "letto": (fonti.get("mit") or {}).get("letto")}
    if canale is not None:
        messaggi = leggi_canale(canale)
        avvisi = avvisi_sciopero(messaggi, adesso)
        annunci = annunci_gtt(messaggi, adesso.astimezone(ROMA).date())
        fonti["gtt"] = {"ok": True, "letto": letto}
    else:
        messaggi = []
        avvisi = precedente.get("avvisi") or []
        annunci = precedente.get("annunci") or []
        fonti["gtt"] = {"ok": False, "letto": (fonti.get("gtt") or {}).get("letto")}
    for s in scioperi or []:
        if canale is not None:
            s["gtt_non_coinvolta"] = gtt_non_coinvolta(messaggi, date.fromisoformat(s["giorno"]))
        else:
            s.setdefault("gtt_non_coinvolta", False)
    return {"fonti": fonti, "scioperi": scioperi, "annunci": annunci, "avvisi": avvisi}


LETTURA_VECCHIA_ORE = 36  # il Mac legge il Ministero ogni mattina alle 7 (#308): oltre, lo diciamo


def _data_iso(v) -> bool:
    try:
        date.fromisoformat(v)
        return True
    except (TypeError, ValueError):
        return False


def valida(dati) -> bool:
    """True se il file degli scioperi ha la forma che scrive componi(). Serve per i dati che arrivano dal Mac (#308)."""
    if not isinstance(dati, dict) or not isinstance(dati.get("fonti"), dict):
        return False
    for nome in ("mit", "gtt"):
        f = dati["fonti"].get(nome)
        if not isinstance(f, dict) or not isinstance(f.get("ok"), bool):
            return False
        if f.get("letto") is not None:
            try:
                datetime.fromisoformat(f["letto"])
            except (TypeError, ValueError):
                return False
    scioperi = dati.get("scioperi")
    if scioperi is not None:
        campi = ("id", "settore", "rilevanza", "regione", "provincia", "modalita", "sindacati", "categoria")
        if not isinstance(scioperi, list) or not all(
                isinstance(s, dict) and all(isinstance(s.get(c), str) for c in campi)
                and all(_data_iso(s.get(c)) for c in ("inizio", "fine", "giorno")) for s in scioperi):
            return False
    for chiave, campi in (("annunci", ("id", "post", "titolo", "testo")), ("avvisi", ("id", "quando", "testo"))):
        voci = dati.get(chiave, [])
        if not isinstance(voci, list) or not all(isinstance(v, dict) and all(isinstance(v.get(c), str) for c in campi) for v in voci):
            return False
    return all(_data_iso(a.get("giorno")) for a in dati.get("annunci", []))


def carica(radice: Path) -> dict | None:
    p = radice / FILE_DATI
    if not p.is_file():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


# ---------- Testi ----------

def giorno_lungo(d: date) -> str:
    return f"{GIORNI[d.weekday()]} {d.day} {MESI[d.month - 1]}"


def _quando_letto(iso: str | None) -> str:
    if not iso:
        return "mai"
    t = datetime.fromisoformat(iso).astimezone(ROMA)
    return f"{giorno_lungo(t.date())} alle {t.hour}:{t.minute:02d}"


def _modalita(s: dict) -> str:
    m = s["modalita"].strip().lstrip("*").replace("*", "")
    if m.isupper():
        m = m[:1] + m[1:].lower()
        m = re.sub(r"\btpl\b", "TPL", m)
    return m


def prossimi(dati: dict | None, oggi: date) -> list[dict]:
    """Scioperi del Ministero più quelli annunciati da GTT in giorni che il Ministero non copre, in ordine di giorno."""
    if not dati:
        return []
    mit = dati.get("scioperi") or []
    giorni_mit = {s["giorno"] for s in mit}
    tutti = mit + [a for a in dati.get("annunci") or [] if a["giorno"] not in giorni_mit]
    tutti = [s for s in tutti if max(date.fromisoformat(s["giorno"]), date.fromisoformat(s["fine"])) >= oggi]
    return sorted(tutti, key=lambda s: (s["giorno"], s["id"]))


def titolo_sciopero(s: dict, oggi: date) -> str:
    g = date.fromisoformat(s["giorno"])
    quando = "Oggi" if g == oggi else "Domani" if g == oggi + timedelta(days=1) else giorno_lungo(g).capitalize()
    tipo = {"trasporto pubblico locale": "sciopero del trasporto pubblico locale",
            "generale": "sciopero generale", "plurisettoriale": "sciopero di più settori, mezzi compresi"}[s["settore"].lower()]
    ambito = " nazionale" if s["regione"].strip().lower() == "italia" and s["settore"].lower() == "trasporto pubblico locale" else ""
    return f"{quando}: {tipo}{ambito}"


def risposta(dati: dict | None, oggi: date) -> str:
    lista = [s for s in prossimi(dati, oggi) if not s.get("gtt_non_coinvolta")]
    if not lista:
        if dati and dati.get("scioperi") is not None:
            return "Nessuno sciopero dei mezzi in programma a Torino."
        if dati and (dati.get("fonti") or {}).get("gtt", {}).get("letto"):
            return "GTT non ha annunciato scioperi per i prossimi giorni."
        return "In questo momento non riusciamo a leggere le notizie sugli scioperi."
    s = lista[0]
    g = date.fromisoformat(s["giorno"])
    if g == oggi:
        return "Oggi c’è uno sciopero che può fermare bus, tram e metro a Torino."
    if g == oggi + timedelta(days=1):
        return "Domani c’è uno sciopero che può fermare bus, tram e metro a Torino."
    return f"Il prossimo sciopero che può fermare i mezzi a Torino è {giorno_lungo(g)}."


# ---------- Avviso in home ----------

INIZIO_AVVISO = "<!-- sciopero:inizio -->"
FINE_AVVISO = "<!-- sciopero:fine -->"


def avviso_home(dati: dict | None, oggi: date) -> str:
    """Una riga sopra la casella degli arrivi, solo con uno sciopero a Torino nei prossimi 3 giorni."""
    for s in prossimi(dati, oggi):
        g = date.fromisoformat(s["giorno"])
        if s.get("gtt_non_coinvolta") or not (oggi <= g <= oggi + timedelta(days=AVVISO_GIORNI)):
            continue
        quando = "Oggi" if g == oggi else "Domani" if g == oggi + timedelta(days=1) else giorno_lungo(g).capitalize()
        return (f'<p class="avviso-sciopero rise" style="--d: 0.1s"><a href="scioperi/">'
                f'<b>{e(quando)} sciopero dei mezzi.</b> Cosa sapere</a></p>')
    return ""


def con_avviso(home: str, dati: dict | None, oggi: date) -> str:
    if INIZIO_AVVISO not in home or FINE_AVVISO not in home:
        raise ValueError("index.html: mancano i marcatori dell'avviso sciopero")
    a, resto = home.split(INIZIO_AVVISO, 1)
    _, b = resto.split(FINE_AVVISO, 1)
    return a + INIZIO_AVVISO + avviso_home(dati, oggi) + FINE_AVVISO + b


# ---------- Pagina /scioperi/ ----------

TITOLO = "Sciopero GTT e mezzi a Torino: prossimi scioperi – arrivaTO"
DESCRIZIONE = ("C’è sciopero dei mezzi a Torino? I prossimi scioperi di bus, tram e metro dall’elenco ufficiale "
               "del Ministero dei Trasporti, con gli avvisi GTT. Aggiornato ogni mattina. App non ufficiale.")
H1 = "Scioperi dei mezzi a Torino"
LEDE = "I prossimi scioperi che possono fermare bus, tram e metro GTT, dall’elenco ufficiale. Aggiornato ogni mattina."

DOMANDE = [
    ("Cosa sono le fasce di garanzia?",
     "Durante uno sciopero del trasporto pubblico locale la legge garantisce il servizio in alcune fasce orarie, "
     "decise azienda per azienda. Per GTT le trovi nell’avviso dello sciopero, nella pagina «Avvisi e informazioni "
     "di servizio» del sito gtt.to.it."),
    ("La metro funziona durante lo sciopero?",
     "Dipende da quante persone aderiscono. GTT lo comunica il giorno stesso sul suo canale degli avvisi: "
     "qui sopra riportiamo gli avvisi degli ultimi giorni che parlano di sciopero."),
    ("Come faccio a sapere cosa passa davvero?",
     "Guarda gli arrivi in tempo reale della tua fermata: con «live» il tempo arriva dal mezzo in viaggio, "
     "quindi vedi solo le corse che stanno girando davvero."),
    ("Da dove vengono queste informazioni?",
     "Dall’elenco ufficiale degli scioperi del Ministero delle Infrastrutture e dei Trasporti e dal canale pubblico "
     "degli avvisi GTT. arrivaTO è un’app non ufficiale, non affiliata né approvata da GTT."),
]


def _quando(g: date, oggi: date) -> str:
    return "Oggi" if g == oggi else "Domani" if g == oggi + timedelta(days=1) else giorno_lungo(g).capitalize()


def _scheda_gtt(a: dict, oggi: date) -> str:
    titolo = f"{_quando(date.fromisoformat(a['giorno']), oggi)}: {a['titolo'][:1].lower() + a['titolo'][1:]}"
    paragrafi = "".join(f"        <p>{e(r)}</p>\n" for r in a["testo"].split("\n") if r)
    return (f'      <article class="sciopero">\n        <h3>{e(titolo)}</h3>\n{paragrafi}'
            f'        <p class="fonte">Fonte: {link_esterno("https://t.me/gttavvisi/" + a["post"], "avviso GTT")}</p>\n'
            f'      </article>')


def _scheda(s: dict, oggi: date) -> str:
    if "post" in s:
        return _scheda_gtt(s, oggi)
    righe = []
    if s.get("gtt_non_coinvolta"):
        righe.append('<p class="nota-gtt">Secondo gli avvisi GTT, GTT non è coinvolta in questo sciopero.</p>')
    dettagli = [("Orari", _modalita(s)), ("Chi sciopera", s["categoria"].capitalize() if s["categoria"].isupper() else s["categoria"]),
                ("Sindacati", s["sindacati"]),
                ("Dove", "Tutta Italia" if s["regione"].strip().lower() == "italia" else f"{s['regione']}, provincia: {s['provincia']}")]
    inizio, fine = date.fromisoformat(s["inizio"]), date.fromisoformat(s["fine"])
    if inizio != fine:
        dettagli.insert(1, ("Periodo", f"dal {giorno_lungo(inizio)} al {giorno_lungo(fine)}"))
    elif s["giorno"] != s["inizio"]:
        dettagli.insert(1, ("Data nell’elenco", f"{giorno_lungo(inizio)}, primo giorno dello sciopero di più settori"))
    dl = "\n".join(f"          <dt>{e(k)}</dt><dd>{e(v)}</dd>" for k, v in dettagli if v)
    return (f'      <article class="sciopero{" non-coinvolta" if s.get("gtt_non_coinvolta") else ""}">\n'
            f'        <h3>{e(titolo_sciopero(s, oggi))}</h3>\n' + "".join("        " + r + "\n" for r in righe) +
            f'        <dl>\n{dl}\n        </dl>\n'
            f'        <p class="fonte">Fonte: {link_esterno(MIT_PAGINA, "elenco degli scioperi del Ministero dei Trasporti")}</p>\n'
            f'      </article>')


def _avviso_gtt(a: dict) -> str:
    t = datetime.fromisoformat(a["quando"]).astimezone(ROMA)
    quando = f"{giorno_lungo(t.date())}, {t.hour}:{t.minute:02d}"
    paragrafi = "".join(f"<p>{e(r)}</p>" for r in a["testo"].split("\n") if r)
    return (f'        <li><p class="quando">{e(quando)} · '
            f'{link_esterno("https://t.me/gttavvisi/" + a["id"], "avviso GTT")}</p>{paragrafi}</li>')


def pagina_scioperi(dati: dict | None, adesso: datetime) -> str:
    oggi = adesso.astimezone(ROMA).date()
    voci = [("Scioperi dei mezzi", "/scioperi/")]
    extra = ['  <link rel="stylesheet" href="/scioperi/scioperi.css">', jsonld(briciole_jsonld(voci)),
             jsonld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                 {"@type": "Question", "name": d, "acceptedAnswer": {"@type": "Answer", "text": r}} for d, r in DOMANDE]})]
    testa = head(TITOLO, DESCRIZIONE, "scioperi/", f"{BASE}og.jpg", "arrivaTO: scioperi dei mezzi a Torino.", extra, og_type="website")
    lista = prossimi(dati, oggi)
    schede = "\n".join(_scheda(s, oggi) for s in lista)
    fonti = (dati or {}).get("fonti") or {}
    mit_letto = _quando_letto((fonti.get("mit") or {}).get("letto"))
    if dati and dati.get("scioperi") is not None:
        stato = e(f"Elenco del Ministero letto {mit_letto}.")
        letto = (fonti.get("mit") or {}).get("letto")
        if letto and adesso - datetime.fromisoformat(letto) > timedelta(hours=LETTURA_VECCHIA_ORE):
            stato += e(" Da allora il Ministero non ha più risposto: è l’ultima lettura riuscita.")
    else:
        stato = (e(f"Avvisi GTT letti {_quando_letto((fonti.get('gtt') or {}).get('letto'))}. GTT annuncia gli scioperi "
                   "pochi giorni prima; quelli più lontani sono nell’") + link_esterno(MIT_PAGINA, "elenco del Ministero dei Trasporti") + ".")
    avvisi = (dati or {}).get("avvisi") or []
    sezione_avvisi = ""
    if avvisi:
        sezione_avvisi = ('      <section class="avvisi-gtt" aria-labelledby="avvisi-gtt">\n'
                          '        <h2 id="avvisi-gtt">Gli ultimi avvisi GTT sullo sciopero</h2>\n'
                          '        <ul>\n' + "\n".join(_avviso_gtt(a) for a in avvisi) + "\n        </ul>\n"
                          f'        <p class="fonte">Dal canale pubblico degli avvisi GTT. Gli aggiornamenti del giorno, '
                          f'per esempio sulla metro, li trovi lì: {link_esterno("https://t.me/gttavvisi", "t.me/gttavvisi")}.</p>\n'
                          '      </section>\n')
    domande = "\n".join(f"        <details>\n          <summary>{e(d)}</summary>\n          <p>{e(r)}</p>\n        </details>"
                        for d, r in DOMANDE)
    corpo = f'''<body>
{testata(None)}
  <div class="wrap wide guide scioperi-pagina">
    <main class="guide-main">
      <div class="cover cover-indice">
        <h1>{e(H1)}</h1>
        <p class="sottotitolo">{e(LEDE)}</p>
      </div>
      <section class="risposta-sciopero" aria-labelledby="risposta">
        <h2 id="risposta">{e(risposta(dati, oggi))}</h2>
        <p class="stato">{stato} Fasce di garanzia e dettagli di GTT: {link_esterno(GTT_AVVISI, "avvisi e informazioni di servizio GTT")}.</p>
      </section>
{schede}
{sezione_avvisi}      <section class="cosa-fare" aria-labelledby="cosa-fare">
        <h2 id="cosa-fare">Cosa fare il giorno dello sciopero</h2>
        <p>Prima di uscire guarda gli arrivi della tua fermata: con «live» vedi solo i mezzi che stanno girando davvero.</p>
        <p><a class="button" href="/arrivi/">Guarda gli arrivi in fermata</a></p>
      </section>
      <section class="scioperi-domande" aria-labelledby="domande">
        <h2 id="domande">Domande</h2>
{domande}
      </section>
{con_arrivato(None, "sito-scioperi")}
    </main>
{piede()}
  </div>
</body>
</html>
'''
    return testa + "\n" + corpo
