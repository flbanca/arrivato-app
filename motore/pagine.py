# motore/pagine.py
from .gtfs import Gtfs
from .layout import BASE, APP_STORE, e, data_lunga, jsonld, head, testata, piede, con_arrivato  # noqa: F401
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

def pagina_luogo(l: Luogo, gtfs: Gtfs) -> str:
    url = f"{BASE}come-arrivare/{l.slug}.html"
    briciole = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "arrivaTO", "item": BASE},
        {"@type": "ListItem", "position": 2, "name": "Come arrivare", "item": f"{BASE}come-arrivare/"},
        {"@type": "ListItem", "position": 3, "name": l.nome, "item": url}]}
    extra = [jsonld(briciole)]
    if l.domande:
        extra.append(jsonld({"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": "it", "mainEntity": [
            {"@type": "Question", "name": testo_semplice(d.d, gtfs),
             "acceptedAnswer": {"@type": "Answer", "text": testo_semplice(d.r, gtfs)}} for d in l.domande]}))

    partenze = []
    for p in l.partenze:
        passi = "\n".join(f"          <li>{in_linea(x, gtfs)}</li>" for x in p.passi)
        partenze.append(f"        <h3>{e(p.da)} · {e(p.tempo)}</h3>\n        <ol class=\"steps\">\n{passi}\n        </ol>")
        if p.dopo:
            partenze.append(f"        <p>{in_linea(p.dopo, gtfs)}</p>")
    righe = "\n".join(f"            <tr><td>{e(n)}</td><td>{c}</td><td>{linee}</td></tr>" for n, c, linee in fermate_righe(l, gtfs))
    domande = "\n".join(
        f"        <details>\n          <summary>{in_linea(d.d, gtfs)}</summary>\n          <p>{in_linea(d.r, gtfs)}</p>\n        </details>"
        for d in l.domande)
    giorni = ""
    if l.in_questi_giorni:
        giorni = f'      <section class="card">\n        <h2 style="margin-top:0">In questi giorni</h2>\n        {blocchi(l.in_questi_giorni, gtfs)}\n      </section>\n'
    faq = ""
    if l.domande:
        faq = f'      <section class="card">\n        <h2 style="margin-top:0">Domande frequenti</h2>\n{domande}\n      </section>\n'

    corpo = f'''<body>
{testata(None)}
  <div class="wrap wide guide">
    <main class="guide-main">
      <section class="card">
        <p class="crumbs"><a href="/come-arrivare/">Come arrivare</a> › {e(l.nome)}</p>
        <h1>{e(l.h1)}</h1>
        <p class="answer">{in_linea(l.risposta, gtfs)}</p>
        <p class="meta">Ultimo controllo: <time datetime="{l.ultimo_controllo.isoformat()}">{data_lunga(l.ultimo_controllo)}</time>, su orari GTT e Muoversi a Torino. Prima di partire guarda gli avvisi GTT: deviazioni e scioperi cambiano i percorsi.</p>
      </section>
      <section class="card">
        <h2 style="margin-top:0">Da dove parti</h2>
{chr(10).join(partenze)}
      </section>
      <section class="card">
        <h2 style="margin-top:0">Il ritorno</h2>
        {blocchi(l.ritorno, gtfs)}
      </section>
      <section class="card">
        <h2 style="margin-top:0">{e(l.titolo_fermate)}</h2>
        <div class="table-scroll">
        <table class="stops">
          <thead><tr><th scope="col">Fermata</th><th scope="col">Codice</th><th scope="col">Linee e direzione</th></tr></thead>
          <tbody>
{righe}
          </tbody>
        </table>
        </div>
        <p class="meta">Il codice è scritto sul cartello della fermata: in arrivaTO lo cerchi per vedere i passaggi in tempo reale.</p>
      </section>
{giorni}{faq}{con_arrivato()}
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
