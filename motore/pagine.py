# motore/pagine.py
import re
from collections.abc import Iterable
from datetime import datetime
from .calendario import GIORNI, prossimi, quando, stato_temporale
from .evento import Evento
from .gtfs import Gtfs
from .elenchi import CATEGORIE, CATEGORIE_EVENTO, ZONE
from .icone import ICONA_CATEGORIA, ICONA_MODO, icona
from .layout import BASE, APP_STORE, MESI, e, data_lunga, jsonld, head, testata, piede, con_arrivato, briciole  # noqa: F401
from .luogo import Luogo
from .posto import LINEE_RIQUADRO, Posto
from .tempo import iso
from .testo import blocchi, in_linea, testo_semplice

def fermate_righe(l: Luogo | Posto, gtfs: Gtfs) -> list[tuple[str, str, str]]:
    righe = []
    for fv in l.fermate:
        f = gtfs.fermata(fv.codice)
        gruppi: dict[str, list[str]] = {}
        for linea in f.linee:
            if fv.linee is not None and linea not in fv.linee:
                continue
            gruppi.setdefault(f.direzioni.get(linea, ""), []).append(linea)
        parti = []
        for direzione, linee in gruppi.items():
            chip = " ".join(f'<span class="line">{e(x)}</span>' for x in linee)
            parti.append(f"{chip} verso {e(direzione)}" if direzione else chip)
        righe.append((fv.nome_mostrato or f.nome, f.codice, ", ".join(parti)))
    return righe

# Prima parola del passo → modo di trasporto (icona decorativa: il testo dice già il modo).
MODI_PASSO = (("a piedi", "piedi"), ("bus", "bus"), ("tram", "tram"), ("metro", "metro"), ("treno", "treno"), ("il treno", "treno"))

def modo_passo(testo: str) -> str | None:
    t = testo.strip().lower()
    for inizio, modo in MODI_PASSO:
        if t == inizio or t.startswith(inizio + " "):
            return modo
    return None

def _passo(testo: str, gtfs: Gtfs) -> str:
    modo = modo_passo(testo)
    ic = icona(ICONA_MODO[modo]) if modo else ""
    return f"            <li>{ic}{in_linea(testo, gtfs)}</li>"

def _fatto(nome_icona: str, etichetta: str, valore: str) -> str:
    return (f'        <div class="fact">{icona(nome_icona)}<div><span class="k">{e(etichetta)}</span>'
            f'<span class="v">{valore}</span></div></div>')

def html_riquadri(l: Luogo, gtfs: Gtfs) -> str:
    """I quattro riquadri «In breve» della guida (anche nella pagina dell'evento)."""
    r = l.riquadri
    fermata = gtfs.fermata(r.fermata)
    chip = " ".join(f'<span class="line">{e(x)}</span>' for x in r.linee)
    fatti = "\n".join([
        _fatto("directions_bus", "Linee", chip),
        _fatto("train", "Da Porta Susa", e(r.da_porta_susa)),
        _fatto("train", "Da Porta Nuova", e(r.da_porta_nuova)),
        _fatto("location_on", "Fermata", f'{e(fermata.nome)} <span class="code">{e(fermata.codice)}</span>'),
    ])
    return f'''      <section class="facts" aria-label="In breve">
{fatti}
      </section>'''

def html_partenze(l: Luogo, gtfs: Gtfs) -> str:
    partenze = []
    for p in l.partenze:
        passi = "\n".join(_passo(x, gtfs) for x in p.passi)
        dopo = f'\n          <p class="alt">{in_linea(p.dopo, gtfs)}</p>' if p.dopo else ""
        partenze.append(
            f'        <article class="route">\n'
            f'          <h3><span>{e(p.da)}</span> <span class="time">{e(p.tempo)}</span></h3>\n'
            f'          <ol class="timeline">\n{passi}\n          </ol>{dopo}\n'
            f'        </article>')
    return f'''      <section class="routes">
        <h2>Da dove parti</h2>
{chr(10).join(partenze)}
      </section>'''

def html_ritorno(l: Luogo, gtfs: Gtfs) -> str:
    return f'''      <section class="card back">
        <h2>Il ritorno</h2>
        {blocchi(l.ritorno, gtfs)}
      </section>'''

def html_riquadri_posto(p: Posto, gtfs: Gtfs) -> str:
    """I quattro riquadri «In breve» per un evento su un posto: niente tempi da Porta Susa o Porta Nuova."""
    prima = gtfs.fermata(p.fermate[0].codice)
    chip = " ".join(f'<span class="line">{e(x)}</span>' for x in p.linee[:LINEE_RIQUADRO])
    fatti = "\n".join([
        _fatto("directions_bus", "Linee", chip),
        _fatto("location_on", "Fermata più vicina", f'{e(prima.nome)} <span class="code">{e(prima.codice)}</span>'),
        _fatto("directions_walk", "Distanza", e(f"circa {p.distanze[prima.codice]} m in linea d'aria")),
        _fatto("location_on", "Indirizzo", e(p.indirizzo)),
    ])
    return f'''      <section class="facts" aria-label="In breve">
{fatti}
      </section>'''


def html_fermate_posto(p: Posto, gtfs: Gtfs) -> str:
    """Le fermate calcolate, con la distanza; il titolo lo mette chi chiama."""
    voci = "\n".join(
        f'          <li data-codice="{e(c)}">{icona("location_on")}<span class="name">{e(n)}</span>'
        f'<span class="code"><span class="sr">codice </span>{e(c)}</span><span class="lines">{linee}</span>'
        f'<span class="dist">circa {p.distanze[c]} m</span></li>'
        for n, c, linee in fermate_righe(p, gtfs))
    return f'''        <ul class="stops-list">
{voci}
        </ul>
        <p class="meta">Il codice è scritto sul cartello della fermata: in arrivaTO lo cerchi per vedere i passaggi in tempo reale.</p>'''


def html_fermate(l: Luogo, gtfs: Gtfs) -> str:
    fermate = "\n".join(
        f'          <li data-codice="{e(c)}">{icona("location_on")}<span class="name">{e(n)}</span>'
        f'<span class="code"><span class="sr">codice </span>{e(c)}</span><span class="lines">{linee}</span></li>'
        for n, c, linee in fermate_righe(l, gtfs))
    return f'''      <section class="stops">
        <h2>{e(l.titolo_fermate)}</h2>
        <ul class="stops-list">
{fermate}
        </ul>
        <p class="meta">Il codice è scritto sul cartello della fermata: in arrivaTO lo cerchi per vedere i passaggi in tempo reale.</p>
      </section>'''

_DATA_IN_CODA = re.compile(r",\s*(?:\w+\s+)?\d{1,2}(?:\s*[–-]\s*\d{1,2})?\s+(?:" + "|".join(MESI) + r")(?:\s+\d{4})?$")
_PREPOSIZIONI = ("all'", "al ", "allo ", "alla ", "ai ", "agli ", "alle ", "a ")

def nome_breve(ev: Evento) -> str:
    """«Cesare Cremonini all'Inalpi Arena, 9 dicembre 2026» → «Cesare Cremonini»: via la data e il luogo in coda."""
    breve = _DATA_IN_CODA.sub("", ev.nome)
    for prep in _PREPOSIZIONI:
        coda = f" {prep}{ev.luogo.nome}"
        if breve.endswith(coda):
            breve = breve.removesuffix(coda)
            break
    breve = breve.strip()
    return breve or ev.nome

def _foglio(ev: Evento, breve: str, adesso: datetime) -> str:
    """Un foglio di calendario: giorno grande, mese e giorno della settimana; il nome accessibile ha la data intera."""
    d = ev.inizio
    in_corso = stato_temporale(ev, adesso) == "in_corso"
    etichetta = f"{breve}, {quando(ev)}" + (", in corso" if in_corso else "")
    attr = d.date().isoformat() if ev.tutto_il_giorno else iso(d)
    ora = '<span class="ora">In corso</span>' if in_corso else ""
    return (f'<li><a class="foglio" href="/eventi/{e(ev.slug)}.html" aria-label="{e(etichetta)}">'
            f'<time datetime="{attr}"><span class="m">{MESI[d.month - 1][:3]}</span>'
            f'<span class="g">{d.day}</span><span class="w">{GIORNI[d.weekday()][:3]}</span></time>{ora}</a></li>')

def html_eventi_qui(l: Luogo, eventi: Iterable[Evento], adesso: datetime | None) -> str:
    """«Prossimi eventi qui»: una card per artista o serie, con un foglio di calendario per data.
    Vuoto senza eventi non conclusi o senza adesso."""
    qui = prossimi([x for x in eventi if x.luogo.slug == l.slug], adesso) if adesso is not None else []
    if not qui:
        return ""
    serie: dict[str, list[Evento]] = {}
    for x in qui:  # già in ordine di data: le card escono in ordine di prima data
        serie.setdefault(nome_breve(x), []).append(x)
    card = []
    for breve, lista in serie.items():
        primo = lista[0]
        tag = e(CATEGORIE_EVENTO[primo.categoria]) + (f" · {e(primo.orari)}" if primo.orari else "")
        fogli = "".join(_foglio(x, breve, adesso) for x in lista)
        card.append(f'          <li class="serie">\n'
                    f'            <h3>{e(breve)}</h3>\n'
                    f'            <p class="serie-tag">{tag}</p>\n'
                    f'            <ul class="fogli">{fogli}</ul>\n'
                    f'          </li>')
    # Le frecce nascono nascoste: le mostra eventi-slider.js. Senza JS la fila scorre lo stesso.
    frecce = "".join(
        f'<button type="button" class="freccia" data-verso="{verso}" aria-label="{etichetta}" '
        f'aria-controls="eventi-qui">{icona(nome)}</button>'
        for verso, etichetta, nome in (("-1", "Eventi precedenti", "chevron_left"), ("1", "Eventi successivi", "chevron_right")))
    return (f'      <section class="card prossimi-eventi" aria-labelledby="prossimi-eventi-h">\n'
            f'        <div class="slider-testa">\n'
            f'          <h2 id="prossimi-eventi-h">Prossimi eventi qui</h2>\n'
            f'          <div class="frecce" hidden>{frecce}</div>\n'
            f'        </div>\n'
            f'        <ul class="eventi-qui" id="eventi-qui">\n{chr(10).join(card)}\n        </ul>\n      </section>\n')

SCRIPT_SLIDER = '  <script src="/come-arrivare/eventi-slider.js" defer></script>\n'

def pagina_luogo(l: Luogo, gtfs: Gtfs, eventi: Iterable[Evento] = (), adesso: datetime | None = None) -> str:
    url = f"{BASE}come-arrivare/{l.slug}.html"
    briciole_ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "arrivaTO", "item": BASE},
        {"@type": "ListItem", "position": 2, "name": "Come arrivare", "item": f"{BASE}come-arrivare/"},
        {"@type": "ListItem", "position": 3, "name": l.nome, "item": url}]}
    extra = [jsonld(briciole_ld)]
    if l.domande:
        extra.append(jsonld({"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": "it", "mainEntity": [
            {"@type": "Question", "name": testo_semplice(d.d, gtfs),
             "acceptedAnswer": {"@type": "Answer", "text": testo_semplice(d.r, gtfs)}} for d in l.domande]}))
    extra.append(jsonld({"@context": "https://schema.org", "@type": "TouristAttraction", "name": l.nome,
                         "address": testo_semplice(l.indirizzo, gtfs),
                         "geo": {"@type": "GeoCoordinates", "latitude": l.coordinate[0], "longitude": l.coordinate[1]},
                         "url": url}))

    r = l.riquadri
    domande = "\n".join(
        f"        <details>\n          <summary>{in_linea(d.d, gtfs)}</summary>\n          <p>{in_linea(d.r, gtfs)}</p>\n        </details>"
        for d in l.domande)
    giorni = ""
    if l.in_questi_giorni:
        giorni = f'      <section class="card days">\n        <h2>In questi giorni</h2>\n        {blocchi(l.in_questi_giorni, gtfs)}\n      </section>\n'
    faq = ""
    if l.domande:
        faq = f'      <section class="card faq">\n        <h2>Domande frequenti</h2>\n{domande}\n      </section>\n'
    categoria, zona = CATEGORIE[l.categoria], ZONE[l.zona]
    eventi_qui = html_eventi_qui(l, eventi, adesso)
    script = SCRIPT_SLIDER if eventi_qui else ""
    crumbs = briciole([("Come arrivare", "/come-arrivare/"), (l.nome, None)])

    corpo = f'''<body>
{testata("guide")}
  <div class="wrap wide guide">
    <main class="guide-main">
      <header class="cover cat-{e(l.categoria)}">
        <p class="tag">{icona(ICONA_CATEGORIA[l.categoria])}<a href="/come-arrivare/{e(l.categoria)}/">{e(categoria)}</a><a class="sep" href="/come-arrivare/zona/{e(l.zona)}/"><span>{e(zona)}</span></a></p>
        {crumbs}
        <h1>{e(l.h1)}</h1>
        <p class="answer">{in_linea(l.risposta, gtfs)}</p>
        <p class="meta">Ultimo controllo: <time datetime="{l.ultimo_controllo.isoformat()}">{data_lunga(l.ultimo_controllo)}</time>, su orari GTT e Muoversi a Torino. Prima di partire guarda gli avvisi GTT: deviazioni e scioperi cambiano i percorsi.</p>
      </header>
{html_riquadri(l, gtfs)}
{eventi_qui}      <div class="story">
      <div class="col">
{html_partenze(l, gtfs)}
{html_ritorno(l, gtfs)}
      </div>
      <div class="col">
{html_fermate(l, gtfs)}
{giorni}      </div>
      </div>
{faq}{con_arrivato(l.linea_invito)}
    </main>
{piede()}
  </div>
{script}</body>
</html>
'''
    og = f"{BASE}come-arrivare/{l.og_image}"
    return head(l.titolo, l.descrizione, f"come-arrivare/{l.slug}.html", og, l.og_alt, extra) + "\n" + corpo
