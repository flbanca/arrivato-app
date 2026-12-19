# motore/feed.py
"""Feed dei consigli in app (consigli/feed.json), generato dalle schede dei luoghi.

Porta di scripts/build_consigli_feed.py: stesso schema, stesse regole, stessi messaggi.
La fonte è la tabella [consiglio] della scheda; l'URL viene dallo slug.
"""
from __future__ import annotations

import json
import math
import re
import tomllib
from datetime import date, datetime, time, timedelta

from .pagine import BASE
from .posto import Posto
from .tempo import ROME, ErroreTempo, iso, rome_datetime as _rome_datetime  # noqa: F401
URL_PREFIX = BASE + "come-arrivare/"
URL_PREFIXES = (URL_PREFIX, BASE + "eventi/")

SCHEMA_VERSION = 1
PLACEMENTS = ("home", "stop", "nearby")
TITLE_MAX = 60
WHEN_MAX = 30
BODY_MAX = 120
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
STOP_RE = re.compile(r"^[0-9]+$")
LINE_RE = re.compile(r"^[0-9A-Za-z]+(?:[ /][0-9A-Za-z]+)*[/+]?$")
# Pictographic emoji ranges: the app's UI copy never uses emoji.
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF☀-➿️]")

KNOWN_KEYS = {
    "consiglio_id", "consiglio_enabled", "consiglio_priority", "consiglio_title",
    "consiglio_body", "consiglio_cta", "consiglio_start", "consiglio_end",
    "consiglio_placements", "consiglio_stop_codes", "consiglio_line_ids", "consiglio_icon",
    "consiglio_city", "consiglio_when", "consiglio_place", "consiglio_event_start", "consiglio_name",
}
# Impostazioni della proprietaria (dati/consigli.toml) e valori di default (specifica 1.7).
SETTINGS_DEFAULT = {"cityTips": True, "homeCount": 3}
HOME_MIN, HOME_MAX = 1, 5


class FeedError(Exception):
    """A guide or the feed breaks a rule of the schema."""



def rome_datetime(value, end: bool) -> datetime:
    """Parse a Turin date or date-time (see tempo.rome_datetime); errors are FeedError."""
    try:
        return _rome_datetime(value, end)
    except ErroreTempo as e:
        raise FeedError(str(e)) from None


def _str_list(meta: dict, key: str, pattern: re.Pattern, label: str) -> list[str]:
    value = meta.get(key, [])
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise FeedError(f"{key} deve essere una lista di stringhe")
    for v in value:
        if not pattern.match(v):
            raise FeedError(f"{label} non valido: {v!r}")
    if len(set(value)) != len(value):
        raise FeedError(f"{key} contiene doppioni")
    return list(value)


def tip_from_meta(meta: dict, canonical: str | None, warnings: list[str]) -> dict | None:
    """Map a guide's metadata to a feed tip; None if the guide is left out."""
    unknown = set(meta) - KNOWN_KEYS
    if unknown:
        raise FeedError(f"campi sconosciuti: {', '.join(sorted(unknown))}")
    if "consiglio_id" not in meta:
        return None
    enabled = meta.get("consiglio_enabled", True)
    if not isinstance(enabled, bool):
        raise FeedError("consiglio_enabled deve essere true o false")
    if not enabled:
        return None

    tip_id = meta["consiglio_id"]
    if not isinstance(tip_id, str) or not ID_RE.match(tip_id):
        raise FeedError(f"consiglio_id deve essere kebab-case: {tip_id!r}")

    for key in ("consiglio_title", "consiglio_body", "consiglio_cta", "consiglio_start",
                "consiglio_end", "consiglio_placements", "consiglio_priority"):
        if key not in meta:
            raise FeedError(f"{tip_id}: manca {key}")

    priority = meta["consiglio_priority"]
    if not isinstance(priority, int) or isinstance(priority, bool) or priority < 0:
        raise FeedError(f"{tip_id}: consiglio_priority deve essere un intero >= 0")

    texts = {}
    # Il nome senza giorno è facoltativo; quando c'è segue le regole del titolo.
    for key in ("consiglio_title", "consiglio_body", "consiglio_cta", "consiglio_name"):
        if key == "consiglio_name" and meta.get(key) is None:
            continue
        v = meta[key]
        if not isinstance(v, str) or not v.strip():
            raise FeedError(f"{tip_id}: {key} deve essere un testo non vuoto")
        if v != v.strip() or "\n" in v:
            raise FeedError(f"{tip_id}: {key} non deve avere a capo o spazi ai bordi")
        if EMOJI_RE.search(v):
            raise FeedError(f"{tip_id}: {key} contiene emoji")
        texts[key] = v
    if len(texts["consiglio_title"]) > TITLE_MAX:
        warnings.append(f"{tip_id}: titolo di {len(texts['consiglio_title'])} caratteri (consigliati {TITLE_MAX})")
    name = texts.get("consiglio_name")
    if name is not None and len(name) > TITLE_MAX:
        warnings.append(f"{tip_id}: nome di {len(name)} caratteri (consigliati {TITLE_MAX})")
    if len(texts["consiglio_body"]) > BODY_MAX:
        warnings.append(f"{tip_id}: testo di {len(texts['consiglio_body'])} caratteri (consigliati {BODY_MAX})")

    start = rome_datetime(meta["consiglio_start"], end=False)
    end = rome_datetime(meta["consiglio_end"], end=True)
    if end < start:
        raise FeedError(f"{tip_id}: consiglio_end è prima di consiglio_start")

    placements = meta["consiglio_placements"]
    if not isinstance(placements, list) or not placements:
        raise FeedError(f"{tip_id}: consiglio_placements deve essere una lista non vuota")
    for p in placements:
        if p not in PLACEMENTS:
            raise FeedError(f"{tip_id}: posizione sconosciuta {p!r} (ammesse: {', '.join(PLACEMENTS)})")
    if len(set(placements)) != len(placements):
        raise FeedError(f"{tip_id}: consiglio_placements contiene doppioni")
    placements = [p for p in PLACEMENTS if p in placements]

    city = meta.get("consiglio_city", False)
    if not isinstance(city, bool):
        raise FeedError(f"{tip_id}: citta deve essere true o false")
    when = meta.get("consiglio_when")
    if when is not None:
        if not isinstance(when, str) or not when.strip():
            raise FeedError(f"{tip_id}: quando deve essere un testo non vuoto")
        if when != when.strip() or "\n" in when:
            raise FeedError(f"{tip_id}: quando non deve avere a capo o spazi ai bordi")
        if EMOJI_RE.search(when):
            raise FeedError(f"{tip_id}: quando contiene emoji")
        if len(when) > WHEN_MAX:
            raise FeedError(f"{tip_id}: quando ha {len(when)} caratteri (al massimo {WHEN_MAX})")

    stops = _str_list(meta, "consiglio_stop_codes", STOP_RE, "codice fermata")
    lines = _str_list(meta, "consiglio_line_ids", LINE_RE, "linea")
    # Un consiglio per tutta la città può non avere fermate né linee: allora si vede solo in Home (1.7).
    if not stops and not lines and not city:
        raise FeedError(f"{tip_id}: servono codici fermata o linee")
    if "nearby" in placements and not stops:
        raise FeedError(f"{tip_id}: in «nearby» servono codici fermata (le linee da sole non bastano)")

    icon = meta.get("consiglio_icon")
    if icon is not None and (not isinstance(icon, str) or not icon):
        raise FeedError(f"{tip_id}: consiglio_icon deve essere un testo o null")

    if not canonical or not canonical.startswith(URL_PREFIXES) or not canonical.endswith(".html"):
        raise FeedError(f"{tip_id}: la pagina non ha un canonical {URL_PREFIX}<file>.html o {BASE}eventi/<file>.html")

    place = _place(meta.get("consiglio_place"), tip_id)
    event_start = meta.get("consiglio_event_start")
    if event_start is not None:
        event_start = rome_datetime(event_start, end=False)

    match = {"stopCodes": stops, "lineIds": lines}
    # city e when solo quando servono: un feed senza novità 1.7 resta identico a prima.
    if city:
        match["city"] = True
    tip = {
        "id": tip_id,
        "enabled": True,
        "priority": priority,
        "title": texts["consiglio_title"],
        "body": texts["consiglio_body"],
        "ctaLabel": texts["consiglio_cta"],
        "url": canonical,
        "startAt": iso(start),
        "endAt": iso(end),
        "placements": placements,
        "match": match,
        "icon": icon,
    }
    # name solo quando c'è: l'evento senza parole di giorno («Tedua all'Inalpi Arena»), per l'elenco
    # «In città» che scrive la data da solo. Le app che non lo conoscono lo ignorano e usano title.
    if name is not None:
        tip["name"] = name
    if when is not None:
        tip["when"] = when
    # 1.7: dove andare («Come arrivare» apre Percorso) e quando comincia l'evento («In città»).
    if place is not None:
        tip["place"] = place
    if event_start is not None:
        tip["eventStart"] = iso(event_start)
    return tip


def _place(value, tip_id: str) -> dict | None:
    """Il luogo del consiglio: {"name", "lat", "lon"}, coordinate arrotondate a 6 decimali (circa 10 cm)."""
    if value is None:
        return None
    if not isinstance(value, dict) or set(value) != {"name", "lat", "lon"}:
        raise FeedError(f"{tip_id}: place deve avere name, lat e lon")
    name = value["name"]
    if not isinstance(name, str) or not name.strip() or name != name.strip() or "\n" in name or EMOJI_RE.search(name):
        raise FeedError(f"{tip_id}: place.name deve essere un testo su una riga, senza emoji")
    coords = []
    for key, limit in (("lat", 90), ("lon", 180)):
        v = value[key]
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) or abs(v) > limit:
            raise FeedError(f"{tip_id}: place.{key} non è una coordinata valida: {v!r}")
        coords.append(round(float(v), 6))
    return {"name": name, "lat": coords[0], "lon": coords[1]}


def validate_feed(feed: object) -> None:
    """Check a feed object (e.g. the committed file) against schema version 1."""
    if not isinstance(feed, dict) or set(feed) != {"version", "updatedAt", "tips", "settings"}:
        raise FeedError("la radice deve avere esattamente version, updatedAt, tips, settings")
    st = feed["settings"]
    if (not isinstance(st, dict) or set(st) != set(SETTINGS_DEFAULT)
            or not isinstance(st["cityTips"], bool)
            or not isinstance(st["homeCount"], int) or isinstance(st["homeCount"], bool)
            or not HOME_MIN <= st["homeCount"] <= HOME_MAX):
        raise FeedError(f"settings deve avere cityTips (true o false) e homeCount ({HOME_MIN}…{HOME_MAX})")
    if feed["version"] != SCHEMA_VERSION:
        raise FeedError(f"version deve essere {SCHEMA_VERSION}")
    try:
        ts = datetime.fromisoformat(feed["updatedAt"])
    except (TypeError, ValueError) as e:
        raise FeedError("updatedAt non è una data ISO-8601") from e
    if ts.tzinfo is None:
        raise FeedError("updatedAt deve avere lo scostamento")
    if not isinstance(feed["tips"], list):
        raise FeedError("tips deve essere una lista")
    keys = {"id", "enabled", "priority", "title", "body", "ctaLabel", "url",
            "startAt", "endAt", "placements", "match", "icon"}
    seen = set()
    for tip in feed["tips"]:
        if not isinstance(tip, dict) or not keys <= set(tip) <= keys | {"name", "when", "place", "eventStart"}:
            raise FeedError(f"tip con campi non previsti: {tip!r:.80}")
        meta = {
            "consiglio_id": tip["id"], "consiglio_enabled": tip["enabled"],
            "consiglio_priority": tip["priority"], "consiglio_title": tip["title"],
            "consiglio_body": tip["body"], "consiglio_cta": tip["ctaLabel"],
            "consiglio_start": tip["startAt"], "consiglio_end": tip["endAt"],
            "consiglio_placements": tip["placements"],
            "consiglio_stop_codes": (tip["match"] or {}).get("stopCodes", []),
            "consiglio_line_ids": (tip["match"] or {}).get("lineIds", []),
            "consiglio_icon": tip["icon"],
            "consiglio_city": (tip["match"] or {}).get("city", False),
        }
        if "name" in tip:
            if tip["name"] is None:
                raise FeedError(f"{tip['id']}: name c'è solo quando ha un testo")
            meta["consiglio_name"] = tip["name"]
        if "when" in tip:
            meta["consiglio_when"] = tip["when"]
        if "place" in tip:
            meta["consiglio_place"] = tip["place"]
        if "eventStart" in tip:
            if not isinstance(tip["eventStart"], str):
                raise FeedError(f"{tip['id']}: eventStart deve essere una data ISO-8601")
            meta["consiglio_event_start"] = tip["eventStart"]
        if not isinstance(tip["match"], dict) or not {"stopCodes", "lineIds"} <= set(tip["match"]) <= {"stopCodes", "lineIds", "city"}:
            raise FeedError(f"{tip['id']}: match deve avere stopCodes e lineIds (e city solo se true)")
        if "city" in tip["match"] and tip["match"]["city"] is not True:
            raise FeedError(f"{tip['id']}: match.city c'è solo quando è true")
        if not isinstance(tip["url"], str) or not tip["url"].startswith("https://"):
            raise FeedError(f"{tip['id']}: url deve essere https")
        if tip["enabled"] is not True:
            raise FeedError(f"{tip['id']}: nel feed generato enabled è sempre true")
        rebuilt = tip_from_meta(meta, tip["url"], [])
        if rebuilt != tip:
            raise FeedError(f"{tip['id']}: valori non normalizzati")
        if tip["id"] in seen:
            raise FeedError(f"id doppio: {tip['id']}")
        seen.add(tip["id"])
    if [t["id"] for t in feed["tips"]] != sorted(seen):
        raise FeedError("tips deve essere ordinato per id")


def leggi_impostazioni(testo: str | None, avvisi: list[str]) -> dict:
    """Le impostazioni di dati/consigli.toml per il feed; valori mancanti o sbagliati danno i default.

    citta → settings.cityTips (default true); in_home → settings.homeCount (default 3, ristretto a 1…5)."""
    st = dict(SETTINGS_DEFAULT)
    if testo is None:
        return st
    try:
        dati = tomllib.loads(testo)
    except tomllib.TOMLDecodeError as e:
        raise FeedError(f"dati/consigli.toml è scritto male ({e})") from None
    sconosciuti = set(dati) - {"citta", "in_home"}
    if sconosciuti:
        avvisi.append(f"dati/consigli.toml: chiavi ignorate: {', '.join(sorted(sconosciuti))}")
    citta = dati.get("citta", True)
    if isinstance(citta, bool):
        st["cityTips"] = citta
    else:
        avvisi.append("dati/consigli.toml: citta deve essere true o false; uso true")
    n = dati.get("in_home", SETTINGS_DEFAULT["homeCount"])
    if isinstance(n, int) and not isinstance(n, bool):
        ristretto = min(max(n, HOME_MIN), HOME_MAX)
        if ristretto != n:
            avvisi.append(f"dati/consigli.toml: in_home va da {HOME_MIN} a {HOME_MAX}; uso {ristretto}")
        st["homeCount"] = ristretto
    else:
        avvisi.append(f"dati/consigli.toml: in_home deve essere un numero; uso {SETTINGS_DEFAULT['homeCount']}")
    return st


def build_feed(tips: list[dict], now: datetime, settings: dict | None = None) -> dict:
    return {"version": SCHEMA_VERSION, "updatedAt": iso(now), "tips": tips,
            "settings": dict(settings if settings is not None else SETTINGS_DEFAULT)}


def dumps(feed: dict) -> str:
    return json.dumps(feed, ensure_ascii=False, indent=2) + "\n"


KNOWN = {"id", "attivo", "priorita", "titolo", "testo", "cta", "inizio", "fine", "posizioni", "fermate", "linee", "icona",
         "citta", "quando", "nome"}


NOMI_ITALIANI = {"consiglio_priority": "priorita", "consiglio_title": "titolo", "consiglio_body": "testo",
                 "consiglio_start": "inizio", "consiglio_end": "fine", "consiglio_placements": "posizioni",
                 "consiglio_line_ids": "linee", "consiglio_stop_codes": "fermate", "consiglio_cta": "cta",
                 "consiglio_name": "nome"}


def _controlla_chiavi(c: dict, slug: str) -> None:
    """Solo chiavi note nel [consiglio]."""
    sconosciuti = set(c) - KNOWN
    if sconosciuti:
        raise FeedError(f"{slug}: campi del consiglio non previsti: {', '.join(sorted(sconosciuti))}")


def meta_luogo(l) -> tuple[dict, bool, str]:
    """Metadati del consiglio di una guida luogo, se è attivo e il suo URL. Non controlla i valori."""
    c = l.consiglio
    _controlla_chiavi(c, l.slug)
    attivo = c.get("attivo", True)
    if not isinstance(attivo, bool):
        raise FeedError(f"{l.slug}: attivo deve essere true o false")
    meta = {
        "consiglio_id": c.get("id", l.slug), "consiglio_enabled": True,
        "consiglio_priority": c.get("priorita"), "consiglio_title": c.get("titolo"),
        "consiglio_body": c.get("testo"), "consiglio_cta": c.get("cta", "Apri la guida"),
        "consiglio_start": c.get("inizio"), "consiglio_end": c.get("fine"),
        "consiglio_placements": c.get("posizioni"),
        "consiglio_stop_codes": c.get("fermate", [f.codice for f in l.fermate]),
        "consiglio_line_ids": c.get("linee"), "consiglio_icon": c.get("icona"),
        "consiglio_city": c.get("citta", False), "consiglio_when": c.get("quando"),
        "consiglio_place": _luogo_di(l),
        # Solo se scritto: il nome di un luogo non è il nome di quello che ci succede.
        "consiglio_name": c.get("nome"),
    }
    return meta, attivo, f"{BASE}come-arrivare/{l.slug}.html"


def _luogo_di(l) -> dict:
    """Guida luogo o posto → place del feed: il nome e le coordinate della scheda."""
    return {"name": l.nome, "lat": l.coordinate[0], "lon": l.coordinate[1]}


def tip_da_luogo(l, avvisi: list[str]) -> dict | None:
    if l.consiglio is None:
        return None
    meta, attivo, url = meta_luogo(l)
    if not attivo:
        return None
    for k, v in meta.items():
        if v is None and k not in ("consiglio_icon", "consiglio_when", "consiglio_place", "consiglio_name"):
            raise FeedError(f"{l.slug}: nel [consiglio] manca {NOMI_ITALIANI.get(k, k)}")
    try:
        return tip_from_meta(meta, url, avvisi)
    except FeedError as e:
        raise FeedError(f"{l.slug}: {e}") from e


def _quando_breve(ev) -> str:
    from .layout import MESI
    i, f = ev.inizio.astimezone(ROME), ev.fine.astimezone(ROME)
    if i.date() == f.date():
        from .calendario import GIORNI
        return f"{GIORNI[i.weekday()].capitalize()} {i.day} {MESI[i.month - 1]}"
    return f"Dal {i.day} {MESI[i.month - 1]} al {f.day} {MESI[f.month - 1]}"


ANNO_RE = re.compile(r"(?<![0-9])(?:19|20)[0-9]{2}(?![0-9])")


def _nome_senza_data(ev) -> str | None:
    """Il nome dell'evento se è già pulito: senza date, e non più lungo di un titolo.

    Le schede scrivono spesso «Tedua all'Inalpi Arena, 26 gennaio 2027»: quella coda si toglie solo se è
    proprio il giorno d'inizio dell'evento (a Torino). Se nel nome resta un anno o un giorno
    («15 dicembre»), o se è troppo lungo, non c'è un nome sicuro: il tip esce senza name e l'app usa
    il titolo, come prima. Niente tentativi sul titolo del consiglio («Oggi …», «Sabato …»): quello
    lo riscrive solo una persona, con `nome`."""
    from .layout import MESI
    nome = ev.nome
    if not isinstance(nome, str):
        return None
    i = ev.inizio.astimezone(ROME)
    coda = f", {i.day} {MESI[i.month - 1]} {i.year}"
    if nome.endswith(coda):
        nome = nome[:-len(coda)]
    giorno_e_mese = re.search(r"[0-9]\s+(?:" + "|".join(MESI) + r")\b", nome, re.IGNORECASE)
    if not nome.strip() or nome != nome.strip() or ANNO_RE.search(nome) or giorno_e_mese or len(nome) > TITLE_MAX:
        return None
    return nome


def _linee_mostrate(luogo, gtfs) -> list[str]:
    """Le linee mostrate nelle fermate del luogo (filtri `linee` rispettati), in ordine GTFS, senza doppioni."""
    viste: list[str] = []
    for fv in luogo.fermate:
        for linea in gtfs.fermata(fv.codice).linee:
            if fv.linee is not None and linea not in fv.linee:
                continue
            if linea not in viste:
                viste.append(linea)
    return viste


def meta_evento(ev, gtfs) -> tuple[dict, bool, str]:
    """Metadati del consiglio di un evento (con i default), se è attivo e il suo URL. Non controlla i valori."""
    c = ev.consiglio or {}
    _controlla_chiavi(c, ev.slug)
    attivo = c.get("attivo", ev.stato == "confermato")
    if not isinstance(attivo, bool):
        raise FeedError(f"{ev.slug}: attivo deve essere true o false")
    su_posto = isinstance(ev.luogo, Posto)
    inizio_default = datetime.combine(ev.inizio.astimezone(ROME).date() - timedelta(days=3), time(0, 0), tzinfo=ROME)
    meta = {
        "consiglio_id": c.get("id", ev.slug), "consiglio_enabled": True,
        "consiglio_priority": c.get("priorita", 60),
        "consiglio_title": c.get("titolo", f"Come arrivare a {ev.nome}"),
        "consiglio_body": c.get("testo", f"{_quando_breve(ev)} a {ev.luogo.nome}: "
                                         + ("fermate vicine nella pagina." if su_posto else "linee e fermate nella guida.")),
        "consiglio_cta": c.get("cta", "Apri la guida"),
        "consiglio_start": c.get("inizio", inizio_default),
        "consiglio_end": c.get("fine", ev.fine),
        "consiglio_placements": c.get("posizioni", list(PLACEMENTS)),
        "consiglio_stop_codes": c.get("fermate", [f.codice for f in ev.luogo.fermate]),
        "consiglio_line_ids": c.get("linee", [] if su_posto else _linee_mostrate(ev.luogo, gtfs)),
        "consiglio_icon": c.get("icona"),
        "consiglio_city": c.get("citta", False), "consiglio_when": c.get("quando"),
        "consiglio_place": _luogo_di(ev.luogo), "consiglio_event_start": ev.inizio,
        "consiglio_name": c["nome"] if "nome" in c else _nome_senza_data(ev),
    }
    return meta, attivo, f"{BASE}eventi/{ev.slug}.html"


def tip_da_evento(ev, avvisi: list[str], adesso: datetime | None = None, *, gtfs) -> dict | None:
    """Il consiglio dell'app per un evento; None se spento, anticipato dalla stampa o concluso."""
    if adesso is not None and adesso > ev.fine:
        return None
    meta, attivo, url = meta_evento(ev, gtfs)
    if not attivo:
        return None
    try:
        return tip_from_meta(meta, url, avvisi)
    except FeedError as e:
        raise FeedError(f"{ev.slug}: {e}") from e


def raccogli_tips(luoghi, avvisi: list[str], eventi=(), adesso: datetime | None = None, gtfs=None) -> list[dict]:
    if eventi and gtfs is None:
        raise FeedError("per i consigli degli eventi serve l'elenco delle fermate (gtfs)")
    tips: dict[str, dict] = {}
    candidati = [(l.slug, tip_da_luogo(l, avvisi)) for l in luoghi]
    candidati += [(ev.slug, tip_da_evento(ev, avvisi, adesso, gtfs=gtfs)) for ev in eventi]
    for slug, tip in sorted(candidati, key=lambda x: x[0]):
        if tip is None:
            continue
        if tip["id"] in tips:
            raise FeedError(f"{slug}: id {tip['id']!r} già usato da un altro consiglio")
        tips[tip["id"]] = tip
    return [tips[k] for k in sorted(tips)]
