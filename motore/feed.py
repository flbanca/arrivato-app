# motore/feed.py
"""Feed dei consigli in app (consigli/feed.json), generato dalle schede dei luoghi.

Porta di scripts/build_consigli_feed.py: stesso schema, stesse regole, stessi messaggi.
La fonte è la tabella [consiglio] della scheda; l'URL viene dallo slug.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime, time, timedelta

from .pagine import BASE
from .posto import Posto
from .tempo import ROME, ErroreTempo, iso, rome_datetime as _rome_datetime  # noqa: F401
URL_PREFIX = BASE + "come-arrivare/"
URL_PREFIXES = (URL_PREFIX, BASE + "eventi/")

SCHEMA_VERSION = 1
PLACEMENTS = ("home", "stop", "nearby")
TITLE_MAX = 60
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
}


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
    for key in ("consiglio_title", "consiglio_body", "consiglio_cta"):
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

    stops = _str_list(meta, "consiglio_stop_codes", STOP_RE, "codice fermata")
    lines = _str_list(meta, "consiglio_line_ids", LINE_RE, "linea")
    if not stops and not lines:
        raise FeedError(f"{tip_id}: servono codici fermata o linee")
    if "nearby" in placements and not stops:
        raise FeedError(f"{tip_id}: in «nearby» servono codici fermata (le linee da sole non bastano)")

    icon = meta.get("consiglio_icon")
    if icon is not None and (not isinstance(icon, str) or not icon):
        raise FeedError(f"{tip_id}: consiglio_icon deve essere un testo o null")

    if not canonical or not canonical.startswith(URL_PREFIXES) or not canonical.endswith(".html"):
        raise FeedError(f"{tip_id}: la pagina non ha un canonical {URL_PREFIX}<file>.html o {BASE}eventi/<file>.html")

    return {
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
        "match": {"stopCodes": stops, "lineIds": lines},
        "icon": icon,
    }


def validate_feed(feed: object) -> None:
    """Check a feed object (e.g. the committed file) against schema version 1."""
    if not isinstance(feed, dict) or set(feed) != {"version", "updatedAt", "tips"}:
        raise FeedError("la radice deve avere esattamente version, updatedAt, tips")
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
        if not isinstance(tip, dict) or set(tip) != keys:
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
        }
        if not isinstance(tip["match"], dict) or set(tip["match"]) != {"stopCodes", "lineIds"}:
            raise FeedError(f"{tip['id']}: match deve avere stopCodes e lineIds")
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


def build_feed(tips: list[dict], now: datetime) -> dict:
    return {"version": SCHEMA_VERSION, "updatedAt": iso(now), "tips": tips}


def dumps(feed: dict) -> str:
    return json.dumps(feed, ensure_ascii=False, indent=2) + "\n"


KNOWN = {"id", "attivo", "priorita", "titolo", "testo", "cta", "inizio", "fine", "posizioni", "fermate", "linee", "icona"}


NOMI_ITALIANI = {"consiglio_priority": "priorita", "consiglio_title": "titolo", "consiglio_body": "testo",
                 "consiglio_start": "inizio", "consiglio_end": "fine", "consiglio_placements": "posizioni",
                 "consiglio_line_ids": "linee", "consiglio_stop_codes": "fermate", "consiglio_cta": "cta"}


def tip_da_luogo(l, avvisi: list[str]) -> dict | None:
    c = l.consiglio
    if c is None:
        return None
    sconosciuti = set(c) - KNOWN
    if sconosciuti:
        raise FeedError(f"{l.slug}: campi del consiglio non previsti: {', '.join(sorted(sconosciuti))}")
    attivo = c.get("attivo", True)
    if not isinstance(attivo, bool):
        raise FeedError(f"{l.slug}: attivo deve essere true o false")
    if not attivo:
        return None
    meta = {
        "consiglio_id": c.get("id", l.slug), "consiglio_enabled": True,
        "consiglio_priority": c.get("priorita"), "consiglio_title": c.get("titolo"),
        "consiglio_body": c.get("testo"), "consiglio_cta": c.get("cta", "Apri la guida"),
        "consiglio_start": c.get("inizio"), "consiglio_end": c.get("fine"),
        "consiglio_placements": c.get("posizioni"),
        "consiglio_stop_codes": c.get("fermate", [f.codice for f in l.fermate]),
        "consiglio_line_ids": c.get("linee"), "consiglio_icon": c.get("icona"),
    }
    for k, v in meta.items():
        if v is None and k != "consiglio_icon":
            raise FeedError(f"{l.slug}: nel [consiglio] manca {NOMI_ITALIANI.get(k, k)}")
    try:
        return tip_from_meta(meta, f"{BASE}come-arrivare/{l.slug}.html", avvisi)
    except FeedError as e:
        raise FeedError(f"{l.slug}: {e}") from e


def _quando_breve(ev) -> str:
    from .layout import MESI
    i, f = ev.inizio.astimezone(ROME), ev.fine.astimezone(ROME)
    if i.date() == f.date():
        from .calendario import GIORNI
        return f"{GIORNI[i.weekday()].capitalize()} {i.day} {MESI[i.month - 1]}"
    return f"Dal {i.day} {MESI[i.month - 1]} al {f.day} {MESI[f.month - 1]}"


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


def tip_da_evento(ev, avvisi: list[str], adesso: datetime | None = None, *, gtfs) -> dict | None:
    """Il consiglio dell'app per un evento; None se spento, anticipato dalla stampa o concluso."""
    if adesso is not None and adesso > ev.fine:
        return None
    c = ev.consiglio or {}
    sconosciuti = set(c) - KNOWN
    if sconosciuti:
        raise FeedError(f"{ev.slug}: campi del consiglio non previsti: {', '.join(sorted(sconosciuti))}")
    attivo = c.get("attivo", ev.stato == "confermato")
    if not isinstance(attivo, bool):
        raise FeedError(f"{ev.slug}: attivo deve essere true o false")
    if not attivo:
        return None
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
    }
    try:
        return tip_from_meta(meta, f"{BASE}eventi/{ev.slug}.html", avvisi)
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
