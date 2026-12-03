# motore/pagine.py
from .gtfs import Gtfs
from .elenchi import CATEGORIE, ZONE
from .icone import ICONA_CATEGORIA, ICONA_MODO, icona
from .layout import BASE, APP_STORE, e, data_lunga, jsonld, head, testata, piede, con_arrivato, briciole  # noqa: F401
from .luogo import Luogo
from .testo import blocchi, in_linea, testo_semplice

def fermate_righe(l: Luogo, gtfs: Gtfs) -> list[tuple[str, str, str]]:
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

def pagina_luogo(l: Luogo, gtfs: Gtfs) -> str:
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
    fermata = gtfs.fermata(r.fermata)
    chip = " ".join(f'<span class="line">{e(x)}</span>' for x in r.linee)
    fatti = "\n".join([
        _fatto("directions_bus", "Linee", chip),
        _fatto("train", "Da Porta Susa", e(r.da_porta_susa)),
        _fatto("train", "Da Porta Nuova", e(r.da_porta_nuova)),
        _fatto("location_on", "Fermata", f'{e(fermata.nome)} <span class="code">{e(fermata.codice)}</span>'),
    ])

    partenze = []
    for p in l.partenze:
        passi = "\n".join(_passo(x, gtfs) for x in p.passi)
        dopo = f'\n          <p class="alt">{in_linea(p.dopo, gtfs)}</p>' if p.dopo else ""
        partenze.append(
            f'        <article class="route">\n'
            f'          <h3><span>{e(p.da)}</span> <span class="time">{e(p.tempo)}</span></h3>\n'
            f'          <ol class="timeline">\n{passi}\n          </ol>{dopo}\n'
            f'        </article>')
    fermate = "\n".join(
        f'          <li data-codice="{e(c)}">{icona("location_on")}<span class="name">{e(n)}</span>'
        f'<span class="code"><span class="sr">codice </span>{e(c)}</span><span class="lines">{linee}</span></li>'
        for n, c, linee in fermate_righe(l, gtfs))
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
    crumbs = briciole([("Come arrivare", "/come-arrivare/"), (l.nome, None)])

    corpo = f'''<body>
{testata("guide")}
  <div class="wrap wide guide">
    <main class="guide-main">
      <header class="cover cat-{e(l.categoria)}">
        <p class="tag">{icona(ICONA_CATEGORIA[l.categoria])}<a href="/come-arrivare/{e(l.categoria)}/">{e(categoria)}</a><span aria-hidden="true">·</span><a href="/come-arrivare/zona/{e(l.zona)}/">{e(zona)}</a></p>
        {crumbs}
        <h1>{e(l.h1)}</h1>
        <p class="answer">{in_linea(l.risposta, gtfs)}</p>
        <p class="meta">Ultimo controllo: <time datetime="{l.ultimo_controllo.isoformat()}">{data_lunga(l.ultimo_controllo)}</time>, su orari GTT e Muoversi a Torino. Prima di partire guarda gli avvisi GTT: deviazioni e scioperi cambiano i percorsi.</p>
      </header>
      <section class="facts" aria-label="In breve">
{fatti}
      </section>
      <div class="story">
      <div class="col">
      <section class="routes">
        <h2>Da dove parti</h2>
{chr(10).join(partenze)}
      </section>
      <section class="card back">
        <h2>Il ritorno</h2>
        {blocchi(l.ritorno, gtfs)}
      </section>
      </div>
      <div class="col">
      <section class="stops">
        <h2>{e(l.titolo_fermate)}</h2>
        <ul class="stops-list">
{fermate}
        </ul>
        <p class="meta">Il codice è scritto sul cartello della fermata: in arrivaTO lo cerchi per vedere i passaggi in tempo reale.</p>
      </section>
{giorni}      </div>
      </div>
{faq}{con_arrivato(r.linee[0])}
    </main>
{piede()}
  </div>
</body>
</html>
'''
    og = f"{BASE}come-arrivare/{l.og_image}"
    return head(l.titolo, l.descrizione, f"come-arrivare/{l.slug}.html", og, l.og_alt, extra) + "\n" + corpo

ARCHIVIO_TITOLO = "Come arrivare con i mezzi GTT a Torino: stadio, arena, Museo Egizio, aeroporto – arrivaTO"
ARCHIVIO_DESCRIZIONE = "Guide pratiche per arrivare con bus, tram e metro GTT nei luoghi più cercati di Torino: Allianz Stadium, Inalpi Arena, Museo Egizio, Villaggio di Natale, aeroporto di Caselle."
ARCHIVIO_OG_ALT = "Come arrivare con i mezzi GTT a Torino: stadio, arena, Museo Egizio, aeroporto: guida di arrivaTO con linee e tempi."

def pagina_archivio(luoghi: list[Luogo], gtfs: Gtfs) -> str:
    url = f"{BASE}come-arrivare/"
    briciole = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "arrivaTO", "item": BASE},
        {"@type": "ListItem", "position": 2, "name": "Come arrivare", "item": url}]}
    voci = "\n".join(
        f'          <li><a href="/come-arrivare/{l.slug}.html">{e(l.h1)}</a><br><span class="meta">{in_linea(l.risposta, gtfs)}</span></li>'
        for l in sorted(luoghi, key=lambda x: x.slug))
    corpo = f'''<body>
{testata("guide")}
  <div class="wrap wide guide">
    <main class="guide-main">
      <section class="card">
        <h1>Come arrivare con i mezzi a Torino</h1>
        <p class="lede">Linee, fermate e tempi per i luoghi dove si va più spesso. Controllati sugli orari GTT e Muoversi a Torino.</p>
        <ul class="places">
{voci}
        </ul>
      </section>
{con_arrivato()}
    </main>
{piede()}
  </div>
</body>
</html>
'''
    return head(ARCHIVIO_TITOLO, ARCHIVIO_DESCRIZIONE, "come-arrivare/", f"{BASE}come-arrivare/og-index.jpg",
                ARCHIVIO_OG_ALT, [jsonld(briciole)]) + "\n" + corpo
