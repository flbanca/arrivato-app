# motore/pagine.py
import html
import json
from .gtfs import Gtfs
from .luogo import Luogo
from .testo import blocchi, in_linea, testo_semplice

BASE = "https://arrivato.flbanca.it/"
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
        "settembre", "ottobre", "novembre", "dicembre"]
APP_STORE = "https://apps.apple.com/it/app/arrivato/id6833643923"

def e(s: str) -> str:
    return html.escape(s, quote=True)

def data_lunga(d) -> str:
    return f"{d.day} {MESI[d.month - 1]} {d.year}"

def jsonld(obj: dict) -> str:
    return '  <script type="application/ld+json">\n' + json.dumps(obj, ensure_ascii=False, indent=2).replace("</", "<\\/") + "\n  </script>"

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

def testata(prefisso: str, attivo_guide: bool) -> str:
    corrente = ' aria-current="page"' if attivo_guide else ""
    return f'''  <header class="sitebar">
    <div class="sitebar-in">
      <a class="logo" href="{prefisso}"><img src="{prefisso}icon.png" width="34" height="34" alt=""><span>arrivaTO</span></a>
      <nav aria-label="Sezioni">
        <a class="keep" href="./"{corrente}>Come arrivare</a>
        <a href="{prefisso}supporto.html">Assistenza</a>
        <a class="cta-sm" href="{prefisso}index.html#scarica">Provala gratis</a>
      </nav>
    </div>
  </header>'''

PIEDE = '''    <footer>
      <p class="unofficial">arrivaTO è un'app non ufficiale, non affiliata né approvata da GTT S.p.A. o 5T S.r.l.</p>
      <p>Dati GTT S.p.A. · Muoversi a Torino – 5T</p>
      <p>© 2026 Francesca La Banca · <a href="../">Home</a> · <a href="./">Come arrivare</a> · <a href="../privacy.html">Privacy</a> · <a href="../accessibilita.html">Accessibilità</a></p>
    </footer>'''

CON_ARRIVATO = f'''      <section class="card">
        <h2 style="margin-top:0">Con arrivaTO</h2>
        <p>arrivaTO è un'app gratuita, senza pubblicità e senza account: mostra quando passano bus, tram e metro GTT alla fermata, calcola il percorso e ti avvisa quando scendere.</p>
        <div class="cta">
          <a class="button" href="{APP_STORE}">Scarica per iPhone</a>
          <a class="button secondary" href="../android.html">Android</a>
        </div>
      </section>'''

def head(titolo: str, descrizione: str, url: str, og_image: str, og_alt: str, extra: list[str]) -> str:
    return "\n".join([
        "<!doctype html>", '<html lang="it">', "<head>",
        '  <meta charset="utf-8">',
        '  <meta name="viewport" content="width=device-width, initial-scale=1">',
        f"  <title>{html.escape(titolo, quote=False)}</title>",
        f'  <meta name="description" content="{e(descrizione)}">',
        f'  <link rel="canonical" href="{url}">',
        '  <meta property="og:type" content="article">',
        '  <meta property="og:locale" content="it_IT">',
        '  <meta property="og:site_name" content="arrivaTO">',
        f'  <meta property="og:url" content="{url}">',
        f'  <meta property="og:title" content="{e(titolo)}">',
        f'  <meta property="og:description" content="{e(descrizione)}">',
        f'  <meta property="og:image" content="{og_image}">',
        '  <meta property="og:image:width" content="1200">',
        '  <meta property="og:image:height" content="630">',
        f'  <meta property="og:image:alt" content="{e(og_alt)}">',
        '  <meta name="twitter:card" content="summary_large_image">',
        '  <link rel="icon" href="../icon.png" type="image/png">',
        '  <link rel="apple-touch-icon" href="../apple-touch-icon.png">',
        '  <meta name="apple-itunes-app" content="app-id=6833643923">',
        '  <link rel="stylesheet" href="../style.css">',
        '  <link rel="stylesheet" href="come-arrivare.css">',
        *extra, "</head>",
    ])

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
{testata("../", False)}
  <div class="wrap wide guide">
    <main class="guide-main">
      <section class="card">
        <p class="crumbs"><a href="./">Come arrivare</a> › {e(l.nome)}</p>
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
{giorni}{faq}{CON_ARRIVATO}
    </main>
{PIEDE}
  </div>
</body>
</html>
'''
    og = f"{BASE}come-arrivare/{l.og_image}"
    return head(l.titolo, l.descrizione, url, og, l.og_alt, extra) + "\n" + corpo

ARCHIVIO_TITOLO = "Come arrivare con i mezzi GTT a Torino: stadio, arena, Museo Egizio, aeroporto – arrivaTO"
ARCHIVIO_DESCRIZIONE = "Guide pratiche per arrivare con bus, tram e metro GTT nei luoghi più cercati di Torino: Allianz Stadium, Inalpi Arena, Museo Egizio, Villaggio di Natale, aeroporto di Caselle."
ARCHIVIO_OG_ALT = "Come arrivare con i mezzi GTT a Torino: stadio, arena, Museo Egizio, aeroporto: guida di arrivaTO con linee e tempi."

def pagina_archivio(luoghi: list[Luogo], gtfs: Gtfs) -> str:
    url = f"{BASE}come-arrivare/"
    briciole = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "arrivaTO", "item": BASE},
        {"@type": "ListItem", "position": 2, "name": "Come arrivare", "item": url}]}
    voci = "\n".join(
        f'          <li><a href="{l.slug}.html">{e(l.h1)}</a><br><span class="meta">{in_linea(l.risposta, gtfs)}</span></li>'
        for l in sorted(luoghi, key=lambda x: x.slug))
    corpo = f'''<body>
{testata("../", True)}
  <div class="wrap wide guide">
    <main class="guide-main">
      <section class="card">
        <h1>Come arrivare con i mezzi a Torino</h1>
        <p class="lede">Linee, fermate e tempi per i luoghi dove si va più spesso. Controllati sugli orari GTT e Muoversi a Torino.</p>
        <ul class="places">
{voci}
        </ul>
      </section>
{CON_ARRIVATO}
    </main>
{PIEDE}
  </div>
</body>
</html>
'''
    return head(ARCHIVIO_TITOLO, ARCHIVIO_DESCRIZIONE, url, f"{BASE}come-arrivare/og-index.jpg",
                ARCHIVIO_OG_ALT, [jsonld(briciole)]) + "\n" + corpo
