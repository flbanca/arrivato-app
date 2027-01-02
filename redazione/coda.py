"""Mette un post o una storia nella coda social/posts.json, solo se rispetta le regole.

Uso: python3 -m redazione.coda <post.json>

Il file in ingresso ha id, type (feed, story o carousel), publish_at, image, caption, alt_text
(per un carosello images e alt_texts),
check_before e, se serve, location. Il resto (publish, status, approved) lo mette questo
modulo: si chiama solo dopo il «Pubblica» della owner.
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROMA = ZoneInfo("Europe/Rome")
CODA = Path(__file__).resolve().parent.parent / "social" / "posts.json"
OBBLIGATORI = ("id", "type", "publish_at", "image", "caption", "alt_text", "check_before")
# Un carosello ha più immagini, ognuna con il suo testo alternativo.
OBBLIGATORI_CAROSELLO = ("id", "type", "publish_at", "images", "caption", "alt_texts", "check_before")
ORDINE = ("id", "type", "publish_at", "image", "images", "caption", "alt_text", "alt_texts", "location",
          "check_before", "publish", "status", "approved")
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿️]")
HASHTAG = re.compile(r"#\w+")


class ErroreCoda(ValueError):
    pass


def controlla(post: dict, coda: dict, cartella_social: Path) -> None:
    carosello = post.get("type") == "carousel"
    mancano = [k for k in (OBBLIGATORI_CAROSELLO if carosello else OBBLIGATORI) if not post.get(k)]
    if mancano:
        raise ErroreCoda("mancano: " + ", ".join(mancano))
    errori = []
    if post["type"] not in ("feed", "story", "carousel"):
        errori.append("type deve essere feed, story o carousel")
    immagini = post["images"] if carosello else [post["image"]]
    alternativi = post["alt_texts"] if carosello else [post["alt_text"]]
    if carosello and not 2 <= len(immagini) <= 10:
        errori.append("un carosello ha da 2 a 10 immagini")
    if len(immagini) != len(alternativi):
        errori.append("ogni immagine vuole il suo testo alternativo")
    try:
        quando = datetime.fromisoformat(post["publish_at"])
    except ValueError:
        raise ErroreCoda("publish_at non è una data ISO") from None
    if quando.utcoffset() is None or quando.utcoffset() != quando.astimezone(ROMA).utcoffset():
        errori.append("publish_at deve avere l'ora di Torino (+01:00 d'inverno, +02:00 d'estate)")
    if not post["id"].startswith(quando.date().isoformat() + "-"):
        errori.append("l'id deve cominciare con la data di pubblicazione")
    posts = coda["posts"]
    if any(p["id"] == post["id"] for p in posts):
        errori.append("c'è già un post con questo id")
    if post["type"] != "story" and any(
            p["type"] != "story" and p.get("status") != "skipped"
            and p["publish_at"][:10] == post["publish_at"][:10] for p in posts):
        errori.append("quel giorno c'è già un post")
    errori += [f"immagine assente: social/{i}" for i in immagini if not (cartella_social / i).is_file()]
    if "gratis e senza pubblicità" in post["caption"]:
        # Deciso da Francesca il 2 gennaio 2027: era in quasi tutti i post. «App non ufficiale» sta nella firma dell'immagine.
        errori.append("la didascalia non ripete «gratis e senza pubblicità»")
    if len(HASHTAG.findall(post["caption"])) > 5:
        errori.append("più di 5 hashtag")
    if EMOJI.search(post["caption"]) or any(EMOJI.search(a) for a in alternativi):
        errori.append("niente emoji")
    if "ok al post" not in post["check_before"]:
        errori.append("check_before deve contenere «ok al post»")
    if errori:
        raise ErroreCoda("; ".join(errori))


def aggiungi(percorso: Path, post: dict) -> dict:
    coda = json.loads(percorso.read_text(encoding="utf-8"))
    nuovo = {**post, "location": post.get("location"), "publish": "automatica",
             "status": "scheduled", "approved": True}
    controlla(nuovo, coda, percorso.parent)
    nuovo = {k: nuovo[k] for k in ORDINE if k in nuovo} | {k: v for k, v in nuovo.items() if k not in ORDINE}
    coda["posts"].append(nuovo)
    percorso.write_text(json.dumps(coda, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return nuovo


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("uso: python3 -m redazione.coda <post.json>", file=sys.stderr)
        return 2
    try:
        nuovo = aggiungi(CODA, json.loads(Path(argv[0]).read_text(encoding="utf-8")))
    except ErroreCoda as e:
        print(f"non messo in coda: {e}", file=sys.stderr)
        return 1
    print(f"in coda: {nuovo['id']} ({nuovo['publish_at']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
