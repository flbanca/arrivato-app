# motore/build.py
import json
import shutil
import tomllib
from datetime import datetime
from pathlib import Path
from .errori import SchedaError
from .feed import build_feed, dumps, raccogli_tips, validate_feed
from .gtfs import Gtfs
from .indici import aggiorna_llms, sitemap
from .luogo import Luogo, carica_luogo
from .archivio import categorie_usate, indice_ricerca, pagina_archivio, pagina_categoria, pagina_zona, zone_usate
from .pagine import pagina_luogo

ESCLUSI = {".git", ".github", ".superpowers", "_site", "motore", "tests", "schede", "dati", "scripts", "__pycache__", ".htmlvalidate.json", ".gitignore"}


def _ignora_per(radice: Path):
    """Filtro per shutil.copytree: esclude ESCLUSI ovunque, e i *.md solo alla radice."""
    def ignora(cartella: str, nomi: list[str]) -> set[str]:
        alla_radice = Path(cartella).resolve() == radice
        return {n for n in nomi if n in ESCLUSI or (alla_radice and n.endswith(".md"))}
    return ignora


def carica_luoghi(radice: Path, gtfs: Gtfs) -> list[Luogo]:
    cartella = radice / "schede" / "luoghi"
    if not cartella.is_dir():
        return []
    luoghi, errori = [], []
    for p in sorted(cartella.glob("*.md")):
        try:
            file = f"schede/luoghi/{p.name}"
            luogo = carica_luogo(p.read_text(encoding="utf-8"), file, gtfs)
            if not (radice / "come-arrivare" / luogo.og_image).is_file():
                raise SchedaError(f"l'immagine come-arrivare/{luogo.og_image} non esiste", file, "og_image")
            luoghi.append(luogo)
        except SchedaError as e:
            errori.append(str(e))
    if errori:
        raise SchedaError("\n".join(errori))
    return luoghi


def controlla(radice: Path) -> list[str]:
    gtfs = Gtfs.da_file(radice / "dati" / "fermate.json")
    luoghi = carica_luoghi(radice, gtfs)
    avvisi: list[str] = []
    raccogli_tips(luoghi, avvisi)
    return avvisi


def _controlla_uscita(radice: Path, uscita: Path) -> None:
    if uscita == radice or uscita in radice.parents or (uscita.is_relative_to(radice) and uscita != radice / "_site"):
        raise SchedaError(f"la cartella di uscita {uscita} non è ammessa: cancellerebbe il repository; usa _site o una cartella fuori dal repository")


def build(radice: Path, uscita: Path, adesso: datetime) -> list[str]:
    radice = radice.resolve()
    uscita = uscita.resolve()
    _controlla_uscita(radice, uscita)
    gtfs = Gtfs.da_file(radice / "dati" / "fermate.json")
    luoghi = carica_luoghi(radice, gtfs)
    avvisi: list[str] = []
    tips = raccogli_tips(luoghi, avvisi)
    feed = build_feed(tips, adesso)
    validate_feed(feed)

    if uscita.exists():
        shutil.rmtree(uscita)
    shutil.copytree(radice, uscita, ignore=_ignora_per(radice))
    for l in luoghi:
        destinazione = uscita / "come-arrivare" / f"{l.slug}.html"
        if destinazione.exists():
            raise SchedaError(f"come-arrivare/{l.slug}.html esiste ancora come file a mano: cancellalo, ora lo genera la scheda")
        destinazione.write_text(pagina_luogo(l, gtfs), encoding="utf-8")
    (uscita / "come-arrivare" / "index.html").write_text(pagina_archivio(luoghi, gtfs), encoding="utf-8")
    for c in categorie_usate(luoghi):
        d = uscita / "come-arrivare" / c
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(pagina_categoria(c, luoghi, gtfs), encoding="utf-8")
    for z in zone_usate(luoghi):
        d = uscita / "come-arrivare" / "zona" / z
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(pagina_zona(z, luoghi, gtfs), encoding="utf-8")
    (uscita / "come-arrivare" / "indice.json").write_text(json.dumps(indice_ricerca(luoghi, gtfs), ensure_ascii=False, indent=2), encoding="utf-8")
    statiche = tomllib.loads((radice / "dati" / "pagine-statiche.toml").read_text(encoding="utf-8"))["pagina"]
    (uscita / "sitemap.xml").write_text(sitemap(luoghi, statiche, adesso.date()), encoding="utf-8")
    (uscita / "llms.txt").write_text(aggiorna_llms((radice / "llms.txt").read_text(encoding="utf-8"), luoghi, gtfs), encoding="utf-8")
    (uscita / "consigli").mkdir(exist_ok=True)
    (uscita / "consigli" / "feed.json").write_text(dumps(feed), encoding="utf-8")
    return avvisi
