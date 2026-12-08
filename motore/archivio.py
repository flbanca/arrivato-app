# motore/archivio.py
# L'archivio «Come arrivare» (fascia con ricerca, agenda della settimana, elenco dei posti), le pagine di categoria e di zona, l'indice di ricerca.
import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from .calendario import GIORNI, prossimi, questa_settimana, stato_temporale
from .evento import Evento
from .elenchi import CATEGORIE, ZONE
from .gtfs import Gtfs
from .icone import ICONA_CATEGORIA, icona
from .layout import BASE, MESI, briciole, briciole_jsonld, con_arrivato, e, head, jsonld, piede, testata
from .luogo import Luogo
from .eventi_pagine import linee_evento, url_evento
from .pagine import SCRIPT_SLIDER, nome_breve
from .locali_pagine import mesi_in_elenco
from .tempo import ROME
from .testo import testo_semplice

# Testi del sito live: title, description, og e BreadcrumbList dell'archivio non cambiano.
ARCHIVIO_TITOLO = "Come arrivare con i mezzi GTT a Torino: stadio, arena, Museo Egizio, aeroporto – arrivaTO"
ARCHIVIO_DESCRIZIONE = "Guide pratiche per arrivare con bus, tram e metro GTT nei luoghi più cercati di Torino: Allianz Stadium, Inalpi Arena, Museo Egizio, Villaggio di Natale, aeroporto di Caselle."
ARCHIVIO_OG_ALT = "Come arrivare con i mezzi GTT a Torino: stadio, arena, Museo Egizio, aeroporto: guida di arrivaTO con linee e tempi."
ARCHIVIO_H1 = "Come arrivare con i mezzi a Torino"
ARCHIVIO_LEDE = "Per ogni posto: che linea prendere, da dove e quanto ci metti."
OG_INDICE = f"{BASE}come-arrivare/og-index.jpg"

# Scritti a mano: articoli e preposizioni cambiano da categoria a categoria.
TITOLI_CATEGORIA = {
    "stadi-e-arene": "Come arrivare a stadi e arene di Torino con i mezzi – arrivaTO",
    "musei": "Come arrivare ai musei di Torino con i mezzi – arrivaTO",
    "stazioni-e-aeroporto": "Come arrivare a stazioni e aeroporto di Torino con i mezzi – arrivaTO",
    "piazze-e-mercati": "Come arrivare a piazze e mercati di Torino con i mezzi – arrivaTO",
    "teatri-e-concerti": "Come arrivare a teatri e concerti di Torino con i mezzi – arrivaTO",
    "parchi": "Come arrivare ai parchi di Torino con i mezzi – arrivaTO",
    "universita-e-ospedali": "Come arrivare a università e ospedali di Torino con i mezzi – arrivaTO",
}
TITOLI_ZONA = {
    "centro": "Come arrivare con i mezzi in zona Centro e Crocetta, Torino – arrivaTO",
    "san-salvario": "Come arrivare con i mezzi in zona San Salvario, Cavoretto e Borgo Po, Torino – arrivaTO",
    "santa-rita": "Come arrivare con i mezzi in zona Santa Rita e Mirafiori Nord, Torino – arrivaTO",
    "mirafiori-sud": "Come arrivare con i mezzi in zona Mirafiori Sud, Torino – arrivaTO",
    "nord-ovest": "Come arrivare con i mezzi in zona Vallette, Madonna di Campagna e Borgo Vittoria, Torino – arrivaTO",
    "nord-est": "Come arrivare con i mezzi in zona Barriera di Milano, Regio Parco e Barca, Torino – arrivaTO",
    "ovest": "Come arrivare con i mezzi in zona San Paolo, Cenisia, Pozzo Strada e Parella, Torino – arrivaTO",
    "nizza-lingotto": "Come arrivare con i mezzi in zona Nizza Millefonti, Lingotto e Filadelfia, Torino – arrivaTO",
    "fuori-torino": "Come arrivare fuori Torino con i mezzi GTT – arrivaTO",
}
FINE_TITOLO = " – arrivaTO"


def _ordinati(luoghi: list[Luogo]) -> list[Luogo]:
    return sorted(luoghi, key=lambda x: x.slug)


def categorie_usate(luoghi: list[Luogo]) -> list[str]:
    usate = {l.categoria for l in luoghi}
    return [c for c in CATEGORIE if c in usate]


def zone_usate(luoghi: list[Luogo]) -> list[str]:
    usate = {l.zona for l in luoghi}
    return [z for z in ZONE if z in usate]


def linee_luogo(l: Luogo, gtfs: Gtfs) -> list[str]:
    """Le linee dei riquadri, poi quelle delle fermate mostrate (con il filtro della scheda), senza doppioni."""
    linee = list(l.riquadri.linee)
    for fv in l.fermate:
        for linea in gtfs.fermata(fv.codice).linee:
            if (fv.linee is None or linea in fv.linee) and linea not in linee:
                linee.append(linea)
    return linee


def _una_riga(testo: str, gtfs: Gtfs) -> str:
    return " ".join(testo_semplice(testo, gtfs).split())


def _senza_accenti(testo: str) -> str:
    # Come cerca.js: minuscole, NFD, via i segni diacritici.
    return "".join(c for c in unicodedata.normalize("NFD", testo.lower()) if not unicodedata.combining(c))


def _testo_cerca(l: Luogo, gtfs: Gtfs) -> str:
    parti = [l.nome, CATEGORIE[l.categoria], ZONE[l.zona], " ".join(linee_luogo(l, gtfs)), _una_riga(l.risposta, gtfs)]
    if l.in_questi_giorni:  # eventi del momento (concerti, mercatini): senza le righe d'immagine
        righe = [r for r in l.in_questi_giorni.splitlines() if not r.lstrip().startswith("![")]
        parti.append(_una_riga("\n".join(righe), gtfs))
    return _senza_accenti(" ".join(parti))


def indice_ricerca(luoghi: list[Luogo], gtfs: Gtfs) -> list[dict]:
    return [{"slug": l.slug, "nome": l.nome, "url": f"/come-arrivare/{l.slug}.html",
             "categoria": l.categoria, "categoria_nome": CATEGORIE[l.categoria],
             "zona": l.zona, "zona_nome": ZONE[l.zona],
             "linee": linee_luogo(l, gtfs), "risposta": _una_riga(l.risposta, gtfs)}
            for l in _ordinati(luoghi)]


@dataclass(frozen=True)
class RigaAgenda:
    """Una riga di «Questa settimana»: più serate dello stesso evento nello stesso posto diventano una riga sola."""
    quando: str            # «9, 10, 12 dic», «12 dic», «Fino al 6 gen», «5 dic – 6 gen»
    sotto: str             # «3 date», «Sabato», «In corso», «Da sabato»
    titolo: str            # il nome breve: «Cesare Cremonini»
    luogo: str
    url: str               # la prima data non ancora passata
    linee: tuple[str, ...]
    data_iso: str          # per <time datetime>: il giorno della prima data, o della fine con «Fino al …»


def _giorno_mese(d) -> str:
    return f"{d.day} {MESI[d.month - 1][:3]}"


def _quando_riga(lista: list[Evento], adesso: datetime) -> tuple[str, str]:
    primo = lista[0]
    i, f = primo.inizio.astimezone(ROME), primo.fine.astimezone(ROME)
    if len(lista) > 1:
        giorni = [x.inizio.astimezone(ROME) for x in lista]
        if len({(g.year, g.month) for g in giorni}) == 1:
            quando = ", ".join(str(g.day) for g in giorni) + " " + MESI[giorni[0].month - 1][:3]
        else:
            quando = ", ".join(_giorno_mese(g) for g in giorni)
        return quando, f"{len(lista)} date"
    in_corso = stato_temporale(primo, adesso) == "in_corso"
    if i.date() != f.date():
        if in_corso:
            return f"Fino al {_giorno_mese(f)}", "In corso"
        quando = f"{i.day}–{_giorno_mese(f)}" if (i.year, i.month) == (f.year, f.month) else f"{_giorno_mese(i)} – {_giorno_mese(f)}"
        return quando, f"Da {GIORNI[i.weekday()]}"
    return _giorno_mese(i), "In corso" if in_corso else GIORNI[i.weekday()].capitalize()


def righe_settimana(eventi: list[Evento], adesso: datetime) -> list[RigaAgenda]:
    gruppi: dict[tuple[str, str], list[Evento]] = {}
    for ev in questa_settimana(eventi, adesso):  # già in ordine di inizio, solo eventi non finiti
        gruppi.setdefault((nome_breve(ev), ev.luogo.slug), []).append(ev)
    righe = []
    for (breve, _), lista in gruppi.items():
        primo = lista[0]
        quando, sotto = _quando_riga(lista, adesso)
        giorno = primo.fine if quando.startswith("Fino al") else primo.inizio  # la data che il testo mostra
        righe.append(RigaAgenda(quando, sotto, breve, primo.luogo.nome, url_evento(primo),
                                tuple(linee_evento(primo)), giorno.astimezone(ROME).date().isoformat()))
    return righe


@dataclass(frozen=True)
class PrimaPartenza:
    da: str | None          # «Da Porta Nuova»; None se la guida non ha partenze a tratte
    da_breve: str | None    # «P. Nuova», per la lista compatta su telefono
    linee: tuple[str, ...]
    minuti: str | None      # «45–50»


def da_breve(da: str) -> str:
    s = re.sub(r"\s*\(.*?\)", "", da)                      # «Dal centro (piazza Castello)» → «Dal centro»
    s = re.sub(r"^(?:Dall'|Dallo|Dalla|Dal|Da)\b\s*", "", s)
    s = s.replace("Porta ", "P. ")
    return s[:1].upper() + s[1:]


def prima_partenza(l: Luogo) -> PrimaPartenza:
    """La prima partenza a tratte della guida: da dove, le linee dei mezzi in ordine e senza doppioni, i minuti."""
    for p in l.partenze:
        if p.tratte:
            linee: list[str] = []
            for t in p.tratte:
                linee += [x for x in t.linee if x not in linee]
            return PrimaPartenza(p.da, da_breve(p.da), tuple(linee), p.minuti)
    return PrimaPartenza(None, None, tuple(l.riquadri.linee), None)


def _chip(linee: Iterable[str]) -> str:
    return '<span class="linee"><span class="sr">Linee: </span>' + " ".join(f'<span class="line">{e(x)}</span>' for x in linee) + "</span>"


# Partenza fatta solo a piedi (Museo Egizio da Porta Nuova): al posto dei chip.
_A_PIEDI = '<span class="linee a-piedi">a piedi</span>'

def _posto(l: Luogo, gtfs: Gtfs) -> str:
    pp = prima_partenza(l)
    if pp.da:
        minuti = f'<span class="min">{e(pp.minuti)} <span>min</span></span>' if pp.minuti else ""
        partenza = (f'<span class="da">{e(pp.da)}</span><span class="da-breve" aria-hidden="true">{e(pp.da_breve)}</span>'
                    f'{_chip(pp.linee) if pp.linee else _A_PIEDI}{minuti}')
    else:
        partenza = _chip(pp.linee)
    return (f'        <li class="posto" data-categoria="{e(l.categoria)}" data-zona="{e(l.zona)}" data-linee="{e(" ".join(_senza_accenti(x) for x in linee_luogo(l, gtfs)))}" data-cerca="{e(_testo_cerca(l, gtfs))}">\n'
            f'          <h3><a href="/come-arrivare/{e(l.slug)}.html">{e(l.nome)}</a></h3>\n'
            f'          <p class="zona">{e(ZONE[l.zona])}</p>\n'
            f'          <p class="partenza">{partenza}</p>\n'
            f'        </li>')


def _posti(luoghi: list[Luogo], gtfs: Gtfs) -> str:
    return '      <ul class="posti-lista">\n' + "\n".join(_posto(l, gtfs) for l in _ordinati(luoghi)) + "\n      </ul>"


def _pillola(href: str, testo: str, corrente: bool, categoria: str | None = None, ic: str = "") -> str:
    dato = f' data-categoria="{e(categoria)}"' if categoria is not None else ""
    attuale = ' aria-current="page"' if corrente else ""
    return f'<a class="pill" href="{e(href)}"{dato}{attuale}>{ic}{e(testo)}</a>'


def _pillole_categorie(luoghi: list[Luogo], attiva: str | None, filtro: bool) -> str:
    """filtro=True solo nell'archivio: data-categoria fa filtrare cerca.js senza ricaricare."""
    voci = [_pillola("/come-arrivare/", "Tutto", attiva is None, "" if filtro else None)]
    voci += [_pillola(f"/come-arrivare/{c}/", CATEGORIE[c], c == attiva, c if filtro else None, icona(ICONA_CATEGORIA[c]))
             for c in categorie_usate(luoghi)]
    return '      <nav class="filters" aria-label="Categorie">\n        ' + "\n        ".join(voci) + "\n      </nav>"


def _pillole_zone(luoghi: list[Luogo], attiva: str | None) -> str:
    voci = [_pillola("/come-arrivare/", "Tutto", False)]
    voci += [_pillola(f"/come-arrivare/zona/{z}/", ZONE[z], z == attiva, ic=icona("location_on")) for z in zone_usate(luoghi)]
    return '      <nav class="filters" aria-label="Zone">\n        ' + "\n        ".join(voci) + "\n      </nav>"


def _per_zona(luoghi: list[Luogo]) -> str:
    voci = "\n".join(f'          <li><a href="/come-arrivare/zona/{z}/">{icona("location_on")}{e(ZONE[z])}</a></li>'
                     for z in zone_usate(luoghi))
    return f'      <details class="per-zona"><summary>Cerca per zona</summary><ul class="zone-links">\n{voci}\n      </ul></details>\n'


def _pagina(testa: str, cover: str, sotto_cover: str, posti_html: str, fondo: str = "", script: str = "") -> str:
    corpo = f'''<body>
{testata("guide")}
  <div class="wrap wide guide archivio">
    <main class="guide-main">
{cover}
{sotto_cover}{posti_html}
{fondo}{con_arrivato(None)}
    </main>
{piede()}
  </div>
{script}</body>
</html>
'''
    return testa + "\n" + corpo


def _altre_sezioni(eventi: list[Evento], locali, adesso: datetime | None) -> str:
    """La riga sotto l'elenco con le porte verso eventi e locali del mese: solo per le sezioni che hanno qualcosa da mostrare."""
    if adesso is None:
        return ""
    frasi = []
    if prossimi(eventi, adesso):
        frasi.append('Concerti, partite e feste: <a href="/eventi/">Eventi a Torino</a>.')
    if mesi_in_elenco(list(locali), adesso.astimezone(ROME).date()):
        frasi.append('Cerchi un locale? <a href="/locali/">Locali del mese</a>, con le fermate vicine.')
    return f'      <p class="altre-sezioni">{" ".join(frasi)}</p>\n' if frasi else ""


def _riga_agenda(r: RigaAgenda) -> str:
    return (f'          <li><a class="riga" href="{e(r.url)}">'
            f'<span class="quando"><time datetime="{e(r.data_iso)}">{e(r.quando)}</time><span class="sotto">{e(r.sotto)}</span></span>'
            f'<span class="cosa"><strong>{e(r.titolo)}</strong><span class="dove">{e(r.luogo)}</span></span>'
            f'{_chip(r.linee)}</a></li>')


def _settimana(eventi: list[Evento], adesso: datetime | None) -> str:
    """«Questa settimana» sotto la fascia, solo se ci sono eventi nei prossimi 7 giorni."""
    if adesso is None or not eventi:
        return ""
    righe = righe_settimana(eventi, adesso)
    if not righe:
        return ""
    # Le frecce nascono nascoste: le mostra eventi-slider.js, come nelle guide.
    frecce = "".join(
        f'<button type="button" class="freccia" data-verso="{verso}" aria-label="{etichetta}" '
        f'aria-controls="agenda">{icona(nome)}</button>'
        for verso, etichetta, nome in (("-1", "Evento precedente", "chevron_left"), ("1", "Evento successivo", "chevron_right")))
    voci = "\n".join(_riga_agenda(r) for r in righe)
    return (f'      <section class="settimana" aria-labelledby="settimana-h">\n'
            f'        <div class="slider-testa">\n'
            f'          <h2 id="settimana-h">Questa settimana</h2>\n'
            f'          <a class="tutti" href="/eventi/">Tutti gli eventi</a>\n'
            f'          <div class="frecce" hidden>{frecce}</div>\n'
            f'        </div>\n'
            f'        <ul class="agenda" id="agenda" tabindex="0" aria-label="Eventi di questa settimana">\n{voci}\n        </ul>\n'
            f'      </section>\n')


def pagina_archivio(luoghi: list[Luogo], gtfs: Gtfs, eventi: Iterable[Evento] = (), adesso: datetime | None = None, locali=()) -> str:
    url = f"{BASE}come-arrivare/"
    # BreadcrumbList come sul sito live (anche l'ultima voce ha «item»).
    ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "arrivaTO", "item": BASE},
        {"@type": "ListItem", "position": 2, "name": "Come arrivare", "item": url}]}
    cover = f'''      <div class="cover cover-indice">
        <h1>{e(ARCHIVIO_H1)}</h1>
        <p class="sottotitolo">{e(ARCHIVIO_LEDE)}</p>
        <form class="search" role="search" action="/come-arrivare/" onsubmit="return false" hidden>
          <label class="sr" for="q">Cerca un posto, un evento o una linea</label>
          <div class="search-field">{icona("search")}<input id="q" name="q" type="search" autocomplete="off" spellcheck="false" placeholder="Mole, Allianz, linea 67…"><button type="submit">Cerca</button></div>
        </form>
      </div>'''
    eventi = list(eventi)
    settimana = _settimana(eventi, adesso)
    posti = f'''      <section class="posti" aria-labelledby="posti-h">
        <h2 id="posti-h">I posti</h2>
{_pillole_categorie(luoghi, None, filtro=True)}
        <p class="count" aria-live="polite"></p>
{_posti(luoghi, gtfs)}
        <p class="vuoto" hidden>Nessun posto con questo nome. Prova con una linea, come 67, o con una zona, come Lingotto.</p>
{_per_zona(luoghi)}      </section>'''
    script = '  <script src="/come-arrivare/cerca.js" defer></script>\n'
    if settimana:
        script += SCRIPT_SLIDER
    testa = head(ARCHIVIO_TITOLO, ARCHIVIO_DESCRIZIONE, "come-arrivare/", OG_INDICE, ARCHIVIO_OG_ALT, [jsonld(ld)])
    return _pagina(testa, cover, settimana, posti, _altre_sezioni(eventi, locali, adesso), script)


def _pagina_gruppo(titolo: str, nome: str, percorso: str, scelti: list[Luogo], navigazione: str, gtfs: Gtfs) -> str:
    h1 = titolo.removesuffix(FINE_TITOLO)
    descrizione = "Linee, fermate e tempi per arrivare con bus, tram e metro GTT a: " + ", ".join(l.nome for l in _ordinati(scelti)) + "."
    voci = [("Come arrivare", "/come-arrivare/"), (nome, "/" + percorso)]
    testa = head(titolo, descrizione, percorso, OG_INDICE, f"{h1}: guida di arrivaTO con linee e tempi.",
                 [jsonld(briciole_jsonld(voci))], og_type="website")
    cover = f'''      <div class="cover cover-indice">
        {briciole([("Come arrivare", "/come-arrivare/"), (nome, None)])}
        <h1>{e(h1)}</h1>
      </div>'''
    quanti = "1 posto" if len(scelti) == 1 else f"{len(scelti)} posti"
    posti = f'''      <section class="posti" aria-labelledby="posti-h">
        <h2 id="posti-h" class="sr">I posti</h2>
{navigazione}
        <p class="count">{quanti}</p>
{_posti(scelti, gtfs)}
      </section>'''
    return _pagina(testa, cover, "", posti)


def pagina_categoria(categoria: str, luoghi: list[Luogo], gtfs: Gtfs) -> str:
    scelti = [l for l in luoghi if l.categoria == categoria]
    return _pagina_gruppo(TITOLI_CATEGORIA[categoria], CATEGORIE[categoria], f"come-arrivare/{categoria}/", scelti,
                          _pillole_categorie(luoghi, categoria, filtro=False), gtfs)


def pagina_zona(zona: str, luoghi: list[Luogo], gtfs: Gtfs) -> str:
    scelti = [l for l in luoghi if l.zona == zona]
    return _pagina_gruppo(TITOLI_ZONA[zona], ZONE[zona], f"come-arrivare/zona/{zona}/", scelti,
                          _pillole_zone(luoghi, zona), gtfs)
