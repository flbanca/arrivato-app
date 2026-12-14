"""Fonte: calendario eventi della Città di Torino (REST di WordPress + iCal di ogni evento)."""
import html
import json
import re
from datetime import date, timedelta

from redazione.modello import Candidato
from redazione.rete import ErroreFonte

BASE = "https://eventi.comune.torino.it/wp-json/wp/v2"
NOME_FONTE = "Città di Torino"
# Categorie che non diventano mai proposte: inutile chiedere il loro iCal.
SCARTATE = {"Laboratorio", "Conferenza", "Formazione", "Lettura", "Private events"}


def _testo_semplice(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def prezzo(testo: str) -> str:
    t = testo.lower()
    if re.search(r"gratuit|ingresso libero|free entry", t):
        return "gratis"
    if re.search(r"a pagamento|bigliett|€|euro", t):
        return "pagamento"
    return "?"


def _linee_ical(testo: str) -> list[str]:
    righe = []
    for r in testo.replace("\r\n", "\n").split("\n"):
        if r.startswith((" ", "\t")) and righe:
            righe[-1] += r[1:]
        else:
            righe.append(r)
    return righe


def _valore(v: str) -> str:
    return v.replace("\\n", "\n").replace("\\,", ",").replace("\\;", ";").replace("\\\\", "\\")


def leggi_ical(testo: str) -> dict:
    """Legge il primo VEVENT; ignora VTIMEZONE e il resto."""
    tutti = leggi_ical_tutti(testo)
    return tutti[0] if tutti else _evento({})


def leggi_ical_tutti(testo: str) -> list[dict]:
    """Tutti i VEVENT del calendario, nell'ordine del file."""
    eventi, campi = [], None
    for r in _linee_ical(testo):
        if r == "BEGIN:VEVENT":
            campi = {}
            continue
        if r == "END:VEVENT":
            if campi is not None:
                eventi.append(_evento(campi))
            campi = None
            continue
        if campi is None or ":" not in r:
            continue
        chiave, valore = r.split(":", 1)
        campi.setdefault(chiave.split(";")[0], valore)
    return eventi


def _evento(campi: dict) -> dict:
    """Un VEVENT già diviso in campi. Le ore si leggono come scritte (anche con la Z): sono ore di Torino."""

    def giorno_e_ora(v):
        if not v:
            return None, None
        g = date(int(v[0:4]), int(v[4:6]), int(v[6:8]))
        return g, (f"{v[9:11]}:{v[11:13]}" if "T" in v else None)

    inizio, ora = giorno_e_ora(campi.get("DTSTART"))
    fine, _ = giorno_e_ora(campi.get("DTEND"))
    coordinate = None
    if campi.get("GEO"):
        lat, lon = campi["GEO"].split(";")
        coordinate = (float(lat), float(lon))
    luogo = _valore(campi["LOCATION"]).strip() if campi.get("LOCATION") else None
    return {"titolo": _valore(campi.get("SUMMARY", "")).strip(), "inizio": inizio, "fine": fine or inizio,
            "ora": None if ora == "00:00" else ora, "luogo": luogo or None, "coordinate": coordinate,
            "testo": _valore(campi.get("DESCRIPTION", "")), "uid": campi.get("UID", ""), "url": campi.get("URL", ""),
            "categorie": tuple(c.strip() for c in _valore(campi.get("CATEGORIES", "")).split(",") if c.strip())}


def _categorie(scarica) -> dict[int, str]:
    dati = json.loads(scarica(f"{BASE}/event-categories?per_page=100"))
    return {c["id"]: html.unescape(c["name"]) for c in dati}


def leggi(scarica, oggi: date, giorni: int = 10, pagine: int = 10) -> list[Candidato]:
    nomi = _categorie(scarica)          # se la fonte è giù, l'errore sale: la fonte risulta in errore
    ultimo = oggi + timedelta(days=giorni)
    trovati = []
    for n in range(1, pagine + 1):
        try:
            righe = json.loads(scarica(f"{BASE}/events?per_page=100&page={n}"))
        except ErroreFonte:
            break                        # oltre l'ultima pagina WordPress risponde 400
        for e in righe:
            inizio = date.fromisoformat(e["event_start_date"])
            fine = date.fromisoformat(e.get("event_end_date") or e["event_start_date"])
            if fine < oggi or inizio > ultimo:
                continue
            categorie = tuple(nomi.get(i, str(i)) for i in e.get("event-categories", []))
            if categorie and all(c in SCARTATE for c in categorie):
                continue
            try:
                ev = leggi_ical(scarica(e["link"] + "ical/").decode("utf-8"))
            except ErroreFonte:
                continue
            testo = ev["testo"] or _testo_semplice(e.get("excerpt", {}).get("rendered", ""))
            trovati.append(Candidato(
                id=f"comune-{e['id']}", titolo=html.unescape(e["title"]["rendered"]),
                inizio=ev["inizio"] or inizio, fine=ev["fine"] or fine, ora=ev["ora"], luogo=ev["luogo"],
                coordinate=ev["coordinate"], prezzo=prezzo(testo), categorie=categorie,
                fonte_nome=NOME_FONTE, fonte_url=e["link"], testo=testo))
        if len(righe) < 100:
            break
    return trovati
