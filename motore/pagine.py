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
from .luogo import Luogo, Partenza, Tratta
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

def _html_ritorno_vecchia(l: Luogo, gtfs: Gtfs) -> str:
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


def _html_fermate_vecchia(l: Luogo, gtfs: Gtfs) -> str:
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

NOTA_RISPOSTE = "I tempi comprendono i tratti a piedi. I numeri tra parentesi sono i codici scritti sul cartello della fermata."

def _nome_codice(codice: str, gtfs: Gtfs) -> str:
    return f"<strong>{e(gtfs.fermata(codice).nome)}</strong> ({e(codice)})"

def testo_tratta(t: Tratta, gtfs: Gtfs) -> str:
    """Il testo accanto al punto della linea del tempo: «52 da Porta Nuova (40) a Treviso (1765), 9 fermate»."""
    if t.modo == "piedi":
        meta = f"a {_nome_codice(t.scendi, gtfs)}" if t.scendi else e(t.fino)
        return f"{icona(ICONA_MODO['piedi'])}{t.minuti} min fino {meta}"
    chip = "".join(f'<span class="line">{e(x)}</span>' for x in t.linee)
    tratto = (f"da {_nome_codice(t.sali, gtfs)} a {_nome_codice(t.scendi, gtfs)}" if t.sali
              else f"fino a {_nome_codice(t.scendi, gtfs)}")
    fermate = "" if t.fermate is None else (", una fermata" if t.fermate == 1 else f", {t.fermate} fermate")
    return f"{chip} {tratto}{fermate}"

def html_risposta(p: Partenza, gtfs: Gtfs) -> str:
    """Un riquadro bianco nella fascia: da dove, quanto, come. Senza tratte: il tempo e i passi di oggi."""
    alt = f'\n            <p class="alt">{in_linea(p.dopo, gtfs)}</p>' if p.dopo else ""
    if not p.tratte:
        passi = "\n".join(_passo(x, gtfs) for x in p.passi)
        return (f'          <article class="risposta">\n'
                f'            <div class="risposta-testa"><h3>{e(p.da)}</h3><p class="tempo">{e(p.tempo)}</p></div>\n'
                f'            <ol class="timeline">\n{passi}\n            </ol>{alt}\n'
                f'          </article>')
    tratte = "\n".join(
        f'              <li class="tratta {"piedi" if t.modo == "piedi" else "mezzo"}">'
        f'<span class="punto" aria-hidden="true"></span><span class="testo">{testo_tratta(t, gtfs)}</span></li>'
        for t in p.tratte)
    return (f'          <article class="risposta">\n'
            f'            <div class="risposta-testa"><h3>{e(p.da)}</h3><p class="minuti">{e(p.minuti)} <span>min</span></p></div>\n'
            f'            <p class="titolo-percorso">{e(p.titolo_mostrato)}</p>\n'
            f'            <ol class="tratte">\n{tratte}\n            </ol>{alt}\n'
            f'          </article>')

def html_risposte(l: Luogo, gtfs: Gtfs, nota: str) -> str:
    """Le risposte nella fascia blu: al massimo tre riquadri affiancati, la nota sotto."""
    riquadri = "\n".join(html_risposta(p, gtfs) for p in l.partenze)
    return (f'        <section class="risposte" aria-labelledby="risposte-h">\n'
            f'          <h2 id="risposte-h" class="sr">Da dove parti</h2>\n'
            f'          <div class="risposte-griglia">\n{riquadri}\n          </div>\n'
            f'          <p class="nota">{nota}</p>\n'
            f'        </section>')

def html_ritorno(l: Luogo, gtfs: Gtfs) -> str:
    """Il ritorno: la lista «Per Porta Susa | come», se la scheda ce l'ha, e sotto il testo con le note."""
    lista = ""
    if l.ritorno_per:
        righe = "\n".join(f'          <div><dt>Per {e(r.per)}</dt><dd>{in_linea(r.come, gtfs)}</dd></div>' for r in l.ritorno_per)
        lista = f'        <dl class="ritorno-lista">\n{righe}\n        </dl>\n'
    nota = f'        <div class="ritorno-nota">{blocchi(l.ritorno, gtfs)}</div>\n'
    return f'      <section class="ritorno">\n        <h2>Il ritorno</h2>\n{lista}{nota}      </section>'

def gruppi_fermate(l: Luogo | Posto, gtfs: Gtfs) -> list[tuple[str, list[tuple[str, str]]]]:
    """Le fermate con lo stesso nome insieme, nell'ordine della scheda: [(nome, [(codice, linee_html), ...]), ...]."""
    gruppi: dict[str, list[tuple[str, str]]] = {}
    for nome, codice, linee in fermate_righe(l, gtfs):
        gruppi.setdefault(nome, []).append((codice, linee))
    return list(gruppi.items())

def html_fermate(l: Luogo, gtfs: Gtfs) -> str:
    """Le fermate: le linee della piazza, poi una fisarmonica per nome di fermata."""
    chip = " ".join(f'<span class="line">{e(x)}</span>' for x in l.riquadri.linee)
    voci = []
    for nome, codici in gruppi_fermate(l, gtfs):
        nota = f"· fermata {e(codici[0][0])}" if len(codici) == 1 else f"· {len(codici)} fermate"
        righe = "\n".join(
            f'            <li data-codice="{e(c)}"><span class="code"><span class="sr">codice </span>{e(c)}</span> '
            f'<span class="lines">{linee}</span></li>' for c, linee in codici)
        voci.append(f'        <details>\n'
                    f'          <summary><strong>{e(nome)}</strong> <span class="nota">{nota}</span></summary>\n'
                    f'          <ul class="fermate-codici">\n{righe}\n          </ul>\n'
                    f'        </details>')
    return (f'      <section class="fermate">\n'
            f'        <h2>{e(l.titolo_fermate)}</h2>\n'
            f'        <p class="fermate-linee">Linee {chip}. Apri una fermata per vedere direzioni e codici.</p>\n'
            f'        <div class="fermate-gruppi">\n{chr(10).join(voci)}\n        </div>\n'
            f'        <p class="meta">Il codice è scritto sul cartello della fermata: in arrivaTO lo cerchi per vedere i passaggi in tempo reale.</p>\n'
            f'      </section>')

def html_laterale_luogo(l: Luogo, gtfs: Gtfs) -> str:
    """Colonna di destra della guida: avvisi di questi giorni, data di controllo, racconto se c'è."""
    parti = []
    if l.in_questi_giorni:
        parti.append(f'        <section class="riquadro-chiaro">\n          <h2>In questi giorni</h2>\n'
                     f'          {blocchi(l.in_questi_giorni, gtfs)}\n        </section>')
    parti.append(f'        <section class="riquadro-bordo">\n'
                 f'          <h2>Controllato il {data_lunga(l.ultimo_controllo)}</h2>\n'
                 f'          <p>Su orari GTT e Muoversi a Torino. Prima di partire guarda gli avvisi GTT: deviazioni e scioperi cambiano i percorsi.</p>\n'
                 f'        </section>')
    if l.corpo.strip():
        parti.append(f'        <section class="racconto">\n          <h2>Che cos\'è</h2>\n          {blocchi(l.corpo, gtfs)}\n        </section>')
    return "\n".join(parti)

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
{_html_ritorno_vecchia(l, gtfs)}
      </div>
      <div class="col">
{_html_fermate_vecchia(l, gtfs)}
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
