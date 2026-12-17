# motore/layout.py
# Parti comuni a tutte le pagine: percorsi sempre assoluti dalla radice del sito.
import html
import json

BASE = "https://arriva-to.it/"
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
        "settembre", "ottobre", "novembre", "dicembre"]
# Statistiche anonime senza cookie (Cloudflare Web Analytics), spiegate in privacy.html.
ANALYTICS = '  <script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon=\'{"token": "47b66fd4a26644aebde4c6707370baa8"}\'></script>'
APP_STORE = "https://apps.apple.com/it/app/arrivato/id6833643923"
# Link di campagna di App Store Connect: Apple conta i download per ct= (sezione del sito), senza dati sulle
# persone. pt= è l'identificativo dello sviluppatore, uguale per tutte le campagne.
def app_store(campagna: str) -> str:
    return f"https://apps.apple.com/it/app/arrivato-orari-bus-torino/id6833643923?pt=121698922&ct={campagna}&mt=8"


PLAY = "https://play.google.com/store/apps/details?id=it.flbanca.arrivato"
# Su Google Play la campagna viaggia in referrer= (utm_source e utm_campaign): la Play Console conta così le
# installazioni per sezione del sito. L'app non legge il referrer.
def play(campagna: str) -> str:
    return f"{PLAY}&referrer=utm_source%3Darriva-to.it%26utm_campaign%3D{campagna}"


def e(s: str) -> str:
    return html.escape(s, quote=True)


# Siti nostri: i loro link non hanno nofollow. Tutti gli altri link esterni sì (spec 3b.1).
PROPRI = ("https://arriva-to.it/", "https://flbanca.github.io/", "https://www.instagram.com/arrivato.app/",
          "https://www.facebook.com/people/Arrivatoapp/", "https://apps.apple.com/it/app/arrivato",
          "https://play.google.com/store/apps/details?id=it.flbanca.arrivato")


def rel_esterno(url: str) -> str:
    return "noopener" if url.startswith(PROPRI) else "nofollow noopener"


def link_esterno(url: str, testo_html: str) -> str:
    """Un link verso un altro sito. testo_html è già sicuro (passato da e() o fatto di tag nostri)."""
    return f'<a href="{e(url)}" rel="{rel_esterno(url)}">{testo_html}</a>'

def data_lunga(d) -> str:
    return f"{d.day} {MESI[d.month - 1]} {d.year}"

def jsonld(obj: dict) -> str:
    return '  <script type="application/ld+json">\n' + json.dumps(obj, ensure_ascii=False, indent=2).replace("</", "<\\/") + "\n  </script>"

def head(titolo, descrizione, percorso, og_image_url, og_alt, extra, og_type="article"):
    url = BASE + percorso
    righe = ["<!doctype html>", '<html lang="it">', "<head>",
             '  <meta charset="utf-8">', '  <meta name="viewport" content="width=device-width, initial-scale=1">',
             f"  <title>{html.escape(titolo, quote=False)}</title>",
             f'  <meta name="description" content="{e(descrizione)}">', f'  <link rel="canonical" href="{url}">',
             f'  <meta property="og:type" content="{og_type}">', '  <meta property="og:locale" content="it_IT">',
             '  <meta property="og:site_name" content="arrivaTO">', f'  <meta property="og:url" content="{url}">',
             f'  <meta property="og:title" content="{e(titolo)}">', f'  <meta property="og:description" content="{e(descrizione)}">',
             f'  <meta property="og:image" content="{og_image_url}">', '  <meta property="og:image:width" content="1200">',
             '  <meta property="og:image:height" content="630">', f'  <meta property="og:image:alt" content="{e(og_alt)}">',
             '  <meta name="twitter:card" content="summary_large_image">',
             '  <link rel="icon" href="/favicon-192.png" sizes="192x192" type="image/png">', '  <link rel="icon" href="/icon.png" type="image/png">', '  <link rel="apple-touch-icon" href="/apple-touch-icon.png">',
             '  <meta name="apple-itunes-app" content="app-id=6833643923, affiliate-data=pt=121698922&amp;ct=sito-banner">',
             '  <link rel="stylesheet" href="/style.css">', '  <link rel="stylesheet" href="/come-arrivare/come-arrivare.css">',
             '  <script defer src="/scarica.js"></script>',
             *extra, ANALYTICS, "</head>"]
    return "\n".join(righe)

def testata(attiva):
    guide = ' aria-current="page"' if attiva == "guide" else ""
    assistenza = ' aria-current="page"' if attiva == "assistenza" else ""
    return f'''  <header class="sitebar">
    <div class="sitebar-in">
      <a class="logo" href="/"><img src="/icon.png" width="34" height="34" alt=""><span>arrivaTO</span></a>
      <nav aria-label="Sezioni">
        <a class="keep" href="/come-arrivare/"{guide}>Come arrivare</a>
        <a href="/supporto.html"{assistenza}>Assistenza</a>
        <a class="cta-sm" href="/#scarica">Scarica l'app</a>
      </nav>
    </div>
  </header>'''

def piede() -> str:
    """Il piè di pagina, uguale su tutte le pagine: le pagine scritte a mano lo copiano identico (lo controlla una prova)."""
    return '''    <footer class="sitefoot">
      <p class="name">arrivaTO</p>
      <p class="unofficial">arrivaTO è un'app non ufficiale, non affiliata né approvata da GTT S.p.A. o 5T S.r.l.</p>
      <p>Dati GTT S.p.A. · Muoversi a Torino – 5T</p>
      <p class="footlinks"><a href="/come-arrivare/">Come arrivare</a> · <a href="/locali/">Locali del mese</a> · <a href="/android.html">Android</a> · <a href="/novita.html">Novità</a> · <a href="/supporto.html">Assistenza</a> · <a href="/accessibilita.html">Accessibilità</a> · <a href="/privacy.html">Privacy</a> · <a href="https://flbanca.github.io/arrivato-dati/" rel="noopener">I numeri</a></p>
      <p class="social-links">Seguici su <a href="https://www.instagram.com/arrivato.app/" rel="noopener me">Instagram</a> · <a href="https://www.facebook.com/people/Arrivatoapp/61596681000996/" rel="noopener me">Facebook</a></p>
      <p>© 2026 Francesca La Banca · <a href="mailto:hello@flbanca.it">hello@flbanca.it</a></p>
    </footer>'''

def con_arrivato(linea: str | None = None, campagna: str = "come-arrivare") -> str:
    titolo = f"Quando passa il prossimo {e(linea)}?" if linea else "Una volta alla fermata, ci pensa l'app."
    return f'''      <section class="invito con-arrivato">
        <div class="invito-testo">
          <h2>{titolo}</h2>
          <p>arrivaTO è un'app gratuita, senza pubblicità e senza account: mostra quando passano bus, tram e metro GTT alla fermata, calcola il percorso e ti avvisa quando scendere.</p>
        </div>
        <div class="cta">
          <a class="button" data-store="apple" href="{e(app_store(campagna))}">Scarica per iPhone</a>
          <a class="button" data-store="play" href="{e(play(campagna))}">Scarica per Android</a>
        </div>
      </section>'''

def briciole(voci: list[tuple[str, str | None]]) -> str:
    parti = []
    for i, (nome, href) in enumerate(voci):
        if href and i < len(voci) - 1:
            parti.append(f'<a href="{e(href)}">{e(nome)}</a>')
        else:
            parti.append(f'<span aria-current="page">{e(nome)}</span>')
    return '<nav class="crumbs" aria-label="Percorso">' + " › ".join(parti) + "</nav>"

def briciole_jsonld(voci: list[tuple[str, str | None]]) -> dict:
    tutte = [("arrivaTO", BASE)]
    for nome, href in voci:
        tutte.append((nome, BASE + href.lstrip("/") if href else None))
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": nome, **({"item": item} if item else {})}
        for i, (nome, item) in enumerate(tutte, 1)]}
