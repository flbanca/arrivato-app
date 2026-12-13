# motore/build.py
import json
import shutil
import tomllib
from datetime import datetime
from pathlib import Path
from .errori import SchedaError
from .feed import build_feed, dumps, leggi_impostazioni, raccogli_tips, validate_feed
from . import pannello
from .gtfs import Gtfs
from .locale import FILE_PROFILI, Locale, carica_locale, leggi_profili
from .locali_pagine import pagina_locale, pagina_elenco_locali
from .evento import Evento, carica_evento
from .eventi_pagine import pagina_calendario, pagina_evento
from .indici import aggiorna_llms, sitemap
from .layout import BASE, e, head, piede, testata
from .motivo import motivo_svg
from .luogo import Luogo, carica_luogo
from .posto import Posto, carica_posto
from .arrivi import attivo as arrivi_attivo, dumps_indice, indice_fermate, pagina_arrivi
from .archivio import categorie_usate, indice_ricerca, pagina_archivio, pagina_categoria, pagina_zona, zone_usate
from .pagine import pagina_luogo
from . import scioperi
from . import fermate as pagine_fermate
from . import linee as pagine_linee

ESCLUSI = {".git", ".github", ".superpowers", "_site", "motore", "tests", "schede", "dati", "scripts", "__pycache__", "studio", "redazione", "worker", ".claude", ".htmlvalidate.json", ".gitignore", scioperi.FILE_DATI}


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


def carica_posti(radice: Path, gtfs: Gtfs) -> list[Posto]:
    cartella = radice / "schede" / "posti"
    if not cartella.is_dir():
        return []
    posti, errori = [], []
    for p in sorted(cartella.glob("*.md")):
        try:
            posti.append(carica_posto(p.read_text(encoding="utf-8"), f"schede/posti/{p.name}", gtfs))
        except SchedaError as err:
            errori.append(str(err))
    if errori:
        raise SchedaError("\n".join(errori))
    return posti


def carica_locali(radice: Path, gtfs: Gtfs) -> list[Locale]:
    cartella = radice / "schede" / "locali"
    if not cartella.is_dir():
        return []
    file_profili = radice / FILE_PROFILI
    profili = leggi_profili(file_profili.read_text(encoding="utf-8")) if file_profili.is_file() else {}
    locali, errori = [], []
    for p in sorted(cartella.glob("*.md")):
        try:
            locali.append(carica_locale(p.read_text(encoding="utf-8"), f"schede/locali/{p.name}", gtfs, profili))
        except SchedaError as err:
            errori.append(str(err))
    if errori:
        raise SchedaError("\n".join(errori))
    return locali


def carica_eventi(radice: Path, gtfs: Gtfs, luoghi: list[Luogo], posti: list[Posto] = ()) -> list[Evento]:
    doppi = sorted({l.slug for l in luoghi} & {p.slug for p in posti})
    if doppi:
        raise SchedaError(f"questi nomi di file sono sia una guida luogo sia un posto: {', '.join(doppi)}; rinomina il posto", "schede/posti/")
    cartella = radice / "schede" / "eventi"
    if not cartella.is_dir():
        return []
    per_slug: dict[str, Luogo | Posto] = {l.slug: l for l in luoghi} | {p.slug: p for p in posti}
    eventi, errori = [], []
    for p in sorted(cartella.glob("*.md")):
        try:
            eventi.append(carica_evento(p.read_text(encoding="utf-8"), f"schede/eventi/{p.name}", gtfs, per_slug))
        except SchedaError as err:
            errori.append(str(err))
    slugs = {ev.slug for ev in eventi}
    for ev in eventi:
        if ev.edizione_precedente is not None and (ev.edizione_precedente == ev.slug or ev.edizione_precedente not in slugs):
            errori.append(str(SchedaError("deve essere lo slug di un altro evento esistente in schede/eventi/", f"schede/eventi/{ev.slug}.md", "edizione_precedente")))
    if errori:
        raise SchedaError("\n".join(errori))
    return eventi


def carica_rimandi(radice: Path) -> list[dict]:
    percorso = radice / "dati" / "rimandi.toml"
    if not percorso.is_file():
        return []
    righe = tomllib.loads(percorso.read_text(encoding="utf-8")).get("rimando", [])
    for r in righe:
        if not isinstance(r.get("da"), str) or not isinstance(r.get("a"), str) or set(r) != {"da", "a"}:
            raise SchedaError("ogni [[rimando]] vuole da e a, due percorsi di testo", "dati/rimandi.toml")
    return righe


def carica_impostazioni(radice: Path, avvisi: list[str]) -> dict:
    """dati/consigli.toml → settings del feed; senza file valgono i default."""
    percorso = radice / "dati" / "consigli.toml"
    return leggi_impostazioni(percorso.read_text(encoding="utf-8") if percorso.is_file() else None, avvisi)


def pagina_ponte(a: str) -> str:
    url = BASE + a
    # Niente noindex: insieme al canonical verso la nuova pagina, Google rischia di applicarlo anche a quella.
    testa = head("Questa pagina si è spostata – arrivaTO", "Questa pagina si è spostata.", a, f"{BASE}come-arrivare/og-index.jpg",
                 "arrivaTO: guide per arrivare con i mezzi a Torino.",
                 ['  <meta http-equiv="refresh" content="0; url=/' + e(a) + '">'],
                 og_type="website")
    return f"""{testa}
<body>
{testata("guide")}
  <div class="wrap wide guide">
    <main class="guide-main">
      <h1>Questa pagina si è spostata</h1>
      <p>Ora la trovi qui: <a href="/{e(a)}">{e(url)}</a></p>
    </main>
{piede()}
  </div>
</body>
</html>
"""


def controlla(radice: Path) -> list[str]:
    gtfs = Gtfs.da_file(radice / "dati" / "fermate.json")
    luoghi = carica_luoghi(radice, gtfs)
    posti = carica_posti(radice, gtfs)
    eventi = carica_eventi(radice, gtfs, luoghi, posti)
    locali = carica_locali(radice, gtfs)
    carica_rimandi(radice)
    arrivi_attivo(radice)
    if scioperi.INIZIO_AVVISO not in (radice / "index.html").read_text(encoding="utf-8"):
        raise SchedaError("index.html: mancano i marcatori dell'avviso sciopero", "index.html")
    avvisi: list[str] = []
    raccogli_tips(luoghi, avvisi, eventi, None, gtfs)
    carica_impostazioni(radice, avvisi)
    pannello.voci_pannello(luoghi, eventi, gtfs)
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
    posti = carica_posti(radice, gtfs)
    eventi = carica_eventi(radice, gtfs, luoghi, posti)
    locali = carica_locali(radice, gtfs)
    rimandi = carica_rimandi(radice)
    generate = {f"come-arrivare/{l.slug}.html" for l in luoghi} | {f"eventi/{ev.slug}.html" for ev in eventi}
    generate |= {f"locali/{a.slug}.html" for a in locali} | {"locali/index.html"}
    for r in rimandi:
        for campo in ("da", "a"):
            percorso = r[campo]
            if percorso.startswith("/") or ".." in Path(percorso).parts or not percorso.endswith(".html"):
                raise SchedaError(f"il rimando {campo} = {percorso!r} non è ammesso: serve un percorso relativo al sito, senza «..», che finisce con .html", "dati/rimandi.toml")
        if r["a"] not in generate:
            raise SchedaError(f"il rimando verso {r['a']} non porta a una pagina generata", "dati/rimandi.toml")
        if r["da"] in generate:
            raise SchedaError(f"il rimando da {r['da']} coprirebbe una pagina generata", "dati/rimandi.toml")
    avvisi: list[str] = []
    tips = raccogli_tips(luoghi, avvisi, eventi, adesso, gtfs)
    impostazioni = carica_impostazioni(radice, avvisi)
    feed = build_feed(tips, adesso, impostazioni)
    validate_feed(feed)
    elenco_pannello = pannello.build_pannello(pannello.voci_pannello(luoghi, eventi, gtfs), impostazioni, adesso)

    if uscita.exists():
        shutil.rmtree(uscita)
    shutil.copytree(radice, uscita, ignore=_ignora_per(radice))
    (uscita / "icone" / "motivo.svg").write_text(motivo_svg(radice / "icone"), encoding="utf-8")
    for l in luoghi:
        destinazione = uscita / "come-arrivare" / f"{l.slug}.html"
        if destinazione.exists():
            raise SchedaError(f"come-arrivare/{l.slug}.html esiste ancora come file a mano: cancellalo, ora lo genera la scheda")
        destinazione.write_text(pagina_luogo(l, gtfs, eventi, adesso), encoding="utf-8")
    (uscita / "come-arrivare" / "index.html").write_text(pagina_archivio(luoghi, gtfs, eventi, adesso, locali), encoding="utf-8")
    for c in categorie_usate(luoghi):
        d = uscita / "come-arrivare" / c
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(pagina_categoria(c, luoghi, gtfs), encoding="utf-8")
    for z in zone_usate(luoghi):
        d = uscita / "come-arrivare" / "zona" / z
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(pagina_zona(z, luoghi, gtfs), encoding="utf-8")
    if eventi:
        (uscita / "eventi").mkdir(exist_ok=True)
        per_slug = {ev.slug: ev for ev in eventi}
        for ev in eventi:
            (uscita / "eventi" / f"{ev.slug}.html").write_text(pagina_evento(ev, gtfs, adesso, per_slug), encoding="utf-8")
        (uscita / "eventi" / "index.html").write_text(pagina_calendario(eventi, gtfs, adesso), encoding="utf-8")
    (uscita / "locali").mkdir(exist_ok=True)
    for a in locali:
        (uscita / "locali" / f"{a.slug}.html").write_text(pagina_locale(a, gtfs, adesso), encoding="utf-8")
    (uscita / "locali" / "index.html").write_text(pagina_elenco_locali(locali, gtfs, adesso), encoding="utf-8")
    for r in rimandi:
        ponte = (uscita / r["da"]).resolve()
        if not ponte.is_relative_to(uscita):
            raise SchedaError(f"il rimando da {r['da']} esce dal sito", "dati/rimandi.toml")
        if ponte.exists():
            raise SchedaError(f"il rimando da {r['da']} coprirebbe una pagina che esiste già", "dati/rimandi.toml")
        ponte.parent.mkdir(parents=True, exist_ok=True)
        ponte.write_text(pagina_ponte(r["a"]), encoding="utf-8")
    grezze = json.loads((radice / "dati" / "fermate.json").read_text(encoding="utf-8"))
    (uscita / "arrivi").mkdir(exist_ok=True)
    (uscita / "arrivi" / "fermate.json").write_text(dumps_indice(indice_fermate(grezze, arrivi_attivo(radice))), encoding="utf-8")
    (uscita / "arrivi" / "index.html").write_text(pagina_arrivi(), encoding="utf-8")
    dati_scioperi = scioperi.carica(radice)
    (uscita / "scioperi").mkdir(exist_ok=True)
    (uscita / "scioperi" / "index.html").write_text(scioperi.pagina_scioperi(dati_scioperi, adesso), encoding="utf-8")
    if dati_scioperi is not None:
        (uscita / "scioperi" / "dati.json").write_text(json.dumps(dati_scioperi, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    home = uscita / "index.html"
    home.write_text(scioperi.con_avviso(home.read_text(encoding="utf-8"), dati_scioperi, adesso.astimezone(scioperi.ROMA).date()), encoding="utf-8")
    (uscita / "come-arrivare" / "indice.json").write_text(json.dumps(indice_ricerca(luoghi, gtfs), ensure_ascii=False, indent=2), encoding="utf-8")
    statiche = tomllib.loads((radice / "dati" / "pagine-statiche.toml").read_text(encoding="utf-8"))["pagina"]
    lastmod_fermate = next(p["lastmod"] for p in statiche if p["percorso"] == "fermate/")
    pf = pagine_fermate.pubblicabili(grezze)
    vicine = pagine_fermate.vicine_tutte(pf)
    dati_linee = json.loads((radice / "dati" / "linee.json").read_text(encoding="utf-8"))
    linee = pagine_linee.carica(dati_linee)
    linee_pagine = pagine_linee.pagine_per_nome(linee)
    for f in pf:
        d = uscita / "fermate" / f.codice
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(pagine_fermate.pagina_fermata(f, vicine[f.codice], linee_pagine), encoding="utf-8")
    nomi_fermate = {**dati_linee.get("nomi", {}), **{f.codice: f.nome for f in pf}}
    linee_fermata = {f.codice: f.linee for f in pf}
    con_pagina = {f.codice for f in pf}
    for l in linee:
        d = uscita / "linee" / l.slug
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(pagine_linee.pagina_linea(l, nomi_fermate, linee_fermata, con_pagina), encoding="utf-8")
    (uscita / "linee" / "index.html").write_text(pagine_linee.pagina_indice(linee, nomi_fermate), encoding="utf-8")
    lastmod_linee = next(p["lastmod"] for p in statiche if p["percorso"] == "linee/")
    (uscita / "fermate" / "index.html").write_text(pagine_fermate.pagina_indice(pf), encoding="utf-8")
    per_lettera = pagine_fermate.gruppi(pf)
    for k, elenco in per_lettera.items():
        d = uscita / "fermate" / "lettera" / k
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(pagine_fermate.pagina_lettera(k, elenco, list(per_lettera)), encoding="utf-8")
    url_fermate = [(f"fermate/lettera/{k}/", lastmod_fermate) for k in per_lettera] + [(f"fermate/{f.codice}/", lastmod_fermate) for f in pf] + [(f"linee/{l.slug}/", lastmod_linee) for l in linee]
    (uscita / "sitemap.xml").write_text(sitemap(luoghi, statiche, adesso.date(), eventi, locali, url_fermate), encoding="utf-8")
    (uscita / "llms.txt").write_text(aggiorna_llms((radice / "llms.txt").read_text(encoding="utf-8"), luoghi, gtfs, eventi, adesso, locali), encoding="utf-8")
    (uscita / "consigli").mkdir(exist_ok=True)
    (uscita / "consigli" / "feed.json").write_text(dumps(feed), encoding="utf-8")
    (uscita / "consigli" / "pannello.json").write_text(pannello.dumps(elenco_pannello), encoding="utf-8")
    return avvisi
