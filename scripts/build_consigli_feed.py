#!/usr/bin/env python3
"""Build consigli/feed.json from the «Come arrivare» guides.

Each guide may carry one metadata block in its <head>:

    <script type="application/json" id="consiglio">
    { "consiglio_id": "...", "consiglio_enabled": true, ... }
    </script>

The block is the only source for the in-app tip: the URL comes from the
guide's <link rel="canonical">, never from the block. Spec:
flbanca/arrivato docs/superpowers/specs/2026-12-01-consigli-citta-design.md

Usage:
    python3 scripts/build_consigli_feed.py           # write consigli/feed.json
    python3 scripts/build_consigli_feed.py --check   # fail if the file is stale or invalid

Python 3.9+ standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, datetime, time
from html.parser import HTMLParser
from pathlib import Path
from zoneinfo import ZoneInfo

ROME = ZoneInfo("Europe/Rome")
ROOT = Path(__file__).resolve().parent.parent
GUIDES_DIR = ROOT / "come-arrivare"
FEED_PATH = ROOT / "consigli" / "feed.json"
URL_PREFIX = "https://arrivato.flbanca.it/come-arrivare/"

SCHEMA_VERSION = 1
PLACEMENTS = ("home", "stop", "nearby")
TITLE_MAX = 60
BODY_MAX = 120
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
STOP_RE = re.compile(r"^[0-9]+$")
LINE_RE = re.compile(r"^[0-9A-Za-z]+(?:[ /][0-9A-Za-z]*)*/?$")
DATE_ONLY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# Pictographic emoji ranges: the app's UI copy never uses emoji.
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF☀-➿️]")

KNOWN_KEYS = {
    "consiglio_id", "consiglio_enabled", "consiglio_priority", "consiglio_title",
    "consiglio_body", "consiglio_cta", "consiglio_start", "consiglio_end",
    "consiglio_placements", "consiglio_stop_codes", "consiglio_line_ids", "consiglio_icon",
}


class FeedError(Exception):
    """A guide or the feed breaks a rule of the schema."""


class _GuideParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.canonical: str | None = None
        self.blocks: list[str] = []
        self._in_block = False
        self._buf: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href")
        if tag == "script" and a.get("id") == "consiglio":
            if a.get("type") != "application/json":
                raise FeedError('il blocco id="consiglio" deve avere type="application/json"')
            self._in_block = True
            self._buf = []

    def handle_endtag(self, tag):
        if tag == "script" and self._in_block:
            self.blocks.append("".join(self._buf))
            self._in_block = False

    def handle_data(self, data):
        if self._in_block:
            self._buf.append(data)


def read_guide(html: str) -> tuple[str | None, dict | None]:
    """Return (canonical URL, metadata dict or None)."""
    p = _GuideParser()
    p.feed(html)
    p.close()
    if len(p.blocks) > 1:
        raise FeedError('più di un blocco id="consiglio"')
    if not p.blocks:
        return p.canonical, None
    try:
        meta = json.loads(p.blocks[0])
    except json.JSONDecodeError as e:
        raise FeedError(f"JSON non valido nel blocco consiglio: {e}") from e
    if not isinstance(meta, dict):
        raise FeedError("il blocco consiglio deve essere un oggetto JSON")
    return p.canonical, meta


def rome_datetime(value: str, end: bool) -> datetime:
    """Parse a Turin date or date-time; date-only means the whole day."""
    if not isinstance(value, str):
        raise FeedError(f"data non valida: {value!r}")
    try:
        if DATE_ONLY_RE.match(value):
            d = date.fromisoformat(value)
            t = time(23, 59, 59) if end else time(0, 0, 0)
            return datetime.combine(d, t, tzinfo=ROME)
        dt = datetime.fromisoformat(value)
    except ValueError as e:
        raise FeedError(f"data non valida: {value!r}") from e
    if dt.tzinfo is None:
        return dt.replace(tzinfo=ROME)
    # An explicit offset must be the real Turin offset at that moment.
    rome = dt.astimezone(ROME)
    if rome.utcoffset() != dt.utcoffset():
        raise FeedError(f"{value!r}: lo scostamento non è quello di Torino in quella data ({rome.isoformat()})")
    return rome


def iso(dt: datetime) -> str:
    return dt.astimezone(ROME).replace(microsecond=0).isoformat()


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

    if not canonical or not canonical.startswith(URL_PREFIX) or not canonical.endswith(".html"):
        raise FeedError(f"{tip_id}: la guida non ha un canonical {URL_PREFIX}<file>.html")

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


def collect_tips(guides: dict[str, str], warnings: list[str]) -> list[dict]:
    """guides: file name -> HTML. Returns tips sorted by id."""
    tips: dict[str, dict] = {}
    for name in sorted(guides):
        try:
            canonical, meta = read_guide(guides[name])
            if meta is None:
                continue
            tip = tip_from_meta(meta, canonical, warnings)
        except FeedError as e:
            raise FeedError(f"{name}: {e}") from e
        if tip is None:
            continue
        if not tip["url"].endswith("/" + name):
            raise FeedError(f"{name}: il canonical {tip['url']} non è l'URL di questa guida")
        if tip["id"] in tips:
            raise FeedError(f"{name}: id {tip['id']!r} già usato da un'altra guida")
        tips[tip["id"]] = tip
    return [tips[k] for k in sorted(tips)]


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


def load_guides(directory: Path) -> dict[str, str]:
    return {p.name: p.read_text(encoding="utf-8") for p in sorted(directory.glob("*.html"))}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true",
                    help="non scrive: fallisce se consigli/feed.json non corrisponde alle guide")
    args = ap.parse_args(argv)
    warnings: list[str] = []
    try:
        tips = collect_tips(load_guides(GUIDES_DIR), warnings)
        for w in warnings:
            print(f"attenzione: {w}", file=sys.stderr)
        if args.check:
            if not FEED_PATH.exists():
                raise FeedError(f"manca {FEED_PATH.relative_to(ROOT)}: esegui lo script senza --check")
            committed = json.loads(FEED_PATH.read_text(encoding="utf-8"))
            validate_feed(committed)
            if committed["tips"] != tips:
                raise FeedError("consigli/feed.json non corrisponde alle guide: esegui "
                                "python3 scripts/build_consigli_feed.py e fai commit del file")
            print(f"ok: consigli/feed.json valido, {len(tips)} consigli, allineato alle guide")
            return 0
        feed = build_feed(tips, datetime.now(ROME))
        validate_feed(feed)
        FEED_PATH.parent.mkdir(parents=True, exist_ok=True)
        if FEED_PATH.exists():
            old = json.loads(FEED_PATH.read_text(encoding="utf-8"))
            if old.get("tips") == tips and old.get("version") == SCHEMA_VERSION:
                print(f"invariato: {len(tips)} consigli (updatedAt non toccato)")
                return 0
        FEED_PATH.write_text(dumps(feed), encoding="utf-8")
        print(f"scritto consigli/feed.json: {len(tips)} consigli")
        return 0
    except (FeedError, json.JSONDecodeError) as e:
        print(f"errore: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
