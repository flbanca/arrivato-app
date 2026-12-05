# motore/locali_pagine.py
# Le pagine dei locali: una per locale (locali/<slug>.html) e l'elenco (locali/index.html).
from datetime import date, datetime, timedelta
from .locale import Locale
from .elenchi import CATEGORIE_LOCALE, SCHEMA_LOCALE
from .eventi_pagine import OG_POSTO, sezione_fermate_posto
from .gtfs import Gtfs
from .icone import icona
from .layout import BASE, MESI, briciole, briciole_jsonld, con_arrivato, data_lunga, e, head, jsonld, piede, testata
from .pagine import html_riquadri_posto
from .posto import LINEE_CARD
from .tempo import ROME

GIORNI_IN_ELENCO = 90
ELENCO_TITOLO = "Nuove aperture a Torino e come arrivarci con i mezzi – arrivaTO"
ELENCO_DESCRIZIONE = "Ristoranti, bar e locali aperti da poco a Torino: le fermate GTT vicine e le linee per arrivarci."
ELENCO_H1 = "Nuove aperture a Torino"
ELENCO_LEDE = "Ristoranti, bar e locali aperti da poco e le fermate per arrivarci con i mezzi."
ELENCO_OG_ALT = "Nuove aperture a Torino: le fermate GTT vicine, da arrivaTO."
VUOTO = "Per ora non ci sono aperture recenti."
TITOLARI = "Hai aperto da poco o vuoi correggere una scheda? Scrivici: l'indirizzo è in fondo alla pagina."
OG_ALT_LOCALE = "arrivaTO: le fermate di bus, tram e metro vicine al locale."


def url_locale(a: Locale) -> str:
    return f"/locali/{a.slug}.html"


def giorno(d: date) -> str:
    return f"{'1°' if d.day == 1 else d.day} {MESI[d.month - 1]} {d.year}"


def riga_data(a: Locale, oggi: date) -> str:
    if a.apertura is None:  # provvisorio: il Task 3 riscrive le pagine
        return ""
    return f"Apre il {giorno(a.apertura)}" if a.apertura > oggi else f"Aperto dal {giorno(a.apertura)}"


def in_elenco(locali, oggi: date) -> tuple[list[Locale], list[Locale]]:
    """«In arrivo» dalla più vicina; «Aperti da poco» (ultimi 90 giorni) dalla più recente."""
    limite = oggi - timedelta(days=GIORNI_IN_ELENCO)
    arrivo = sorted((a for a in locali if a.apertura and a.apertura > oggi), key=lambda a: (a.apertura, a.slug))
    recenti = sorted((a for a in locali if a.apertura and limite <= a.apertura <= oggi), key=lambda a: (-a.apertura.toordinal(), a.slug))
    return arrivo, recenti


def _oggi(adesso: datetime) -> date:
    return adesso.astimezone(ROME).date()


def _jsonld_locale(a: Locale) -> dict:
    p = a.posto
    d = {"@context": "https://schema.org", "@type": SCHEMA_LOCALE[a.categoria], "name": a.nome, "address": p.indirizzo,
         "geo": {"@type": "GeoCoordinates", "latitude": p.coordinate[0], "longitude": p.coordinate[1]}}
    if a.sito:
        d["url"] = a.sito
    return d


def pagina_locale(a: Locale, gtfs: Gtfs, adesso: datetime) -> str:
    oggi = _oggi(adesso)
    h1 = f"Come arrivare a {a.nome} con i mezzi"
    descrizione = (f"{a.nome} ({CATEGORIE_LOCALE[a.categoria].lower()}), {a.posto.indirizzo}: "
                   "le fermate GTT vicine e le linee per arrivarci con i mezzi.")
    extra = [jsonld(briciole_jsonld([("Nuove aperture", "/locali/"), (a.nome, url_locale(a))])), jsonld(_jsonld_locale(a))]
    sito = f' · <a href="{e(a.sito)}" rel="noopener">Sito del locale</a>' if a.sito else ""
    corpo = f'''<body>
{testata("guide")}
  <div class="wrap wide guide evento locale">
    <main class="guide-main">
      <header class="cover cat-evento">
        <p class="tag">{icona("storefront")}<span>{e(CATEGORIE_LOCALE[a.categoria])}</span></p>
        {briciole([("Nuove aperture", "/locali/"), (a.nome, None)])}
        <h1>{e(h1)}</h1>
        <p class="when">{icona("schedule")}<span><time datetime="{(a.apertura or a.ultimo_controllo).isoformat()}">{e(riga_data(a, oggi))}</time></span></p>
        <p class="meta">Ultimo controllo: <time datetime="{a.ultimo_controllo.isoformat()}">{data_lunga(a.ultimo_controllo)}</time>. <a href="{e(a.sito or a.ne_parlano[0].url)}" rel="noopener">Fonte</a>{sito}</p>
      </header>
{html_riquadri_posto(a.posto, gtfs)}
      <div class="card racconto">
        <p>{e(a.descrizione)}</p>
      </div>
{sezione_fermate_posto(a.posto, gtfs)}
{con_arrivato(a.posto.linea_invito)}
    </main>
{piede()}
  </div>
</body>
</html>
'''
    return head(f"{h1} – arrivaTO", descrizione, f"locali/{a.slug}.html", f"{BASE}come-arrivare/{OG_POSTO}",
                OG_ALT_LOCALE, extra) + "\n" + corpo


def card_locale(a: Locale, oggi: date, rientro: str = "        ") -> str:
    i = rientro
    chip = " ".join(f'<span class="line">{e(x)}</span>' for x in a.posto.linee[:LINEE_CARD])
    return (f'{i}<li class="card-evento card-locale">\n'
            f'{i}  <div class="card-body">\n'
            f'{i}    <h3><a href="{url_locale(a)}">{e(a.nome)}</a></h3>\n'
            f'{i}    <p class="card-tag">{e(CATEGORIE_LOCALE[a.categoria])} · {e(a.posto.indirizzo)}</p>\n'
            f'{i}    <p class="card-when"><time datetime="{(a.apertura or a.ultimo_controllo).isoformat()}">{e(riga_data(a, oggi))}</time></p>\n'
            f'{i}    <p class="card-lines"><span class="sr">Linee: </span>{chip}</p>\n'
            f'{i}  </div>\n'
            f'{i}</li>')


def pagina_elenco_locali(locali, gtfs: Gtfs, adesso: datetime) -> str:
    oggi = _oggi(adesso)
    arrivo, recenti = in_elenco(locali, oggi)
    sezioni = []
    for ident, titolo, lista in (("in-arrivo", "In arrivo", arrivo), ("aperti-da-poco", "Aperti da poco", recenti)):
        if lista:
            voci = "\n".join(card_locale(a, oggi, "          ") for a in lista)
            sezioni.append(f'      <section class="mese" aria-labelledby="{ident}">\n'
                           f'        <h2 id="{ident}">{titolo}</h2>\n'
                           f'        <ul class="cards">\n{voci}\n        </ul>\n      </section>')
    if not sezioni:
        sezioni.append(f'      <p class="vuoto">{e(VUOTO)} Le guide dei luoghi sono sempre qui: '
                       f'<a href="/come-arrivare/">Come arrivare</a>.</p>')
    testa = head(ELENCO_TITOLO, ELENCO_DESCRIZIONE, "locali/", f"{BASE}come-arrivare/og-index.jpg", ELENCO_OG_ALT,
                 [jsonld(briciole_jsonld([("Nuove aperture", "/locali/")]))], og_type="website")
    corpo = f'''<body>
{testata("guide")}
  <div class="wrap wide guide archivio eventi locali">
    <main class="guide-main">
      <div class="hero-archivio">
        <h1>{e(ELENCO_H1)}</h1>
        <p class="lede">{e(ELENCO_LEDE)}</p>
      </div>
{chr(10).join(sezioni)}
      <p class="meta">{e(TITOLARI)}</p>
{con_arrivato(None)}
    </main>
{piede()}
  </div>
</body>
</html>
'''
    return testa + "\n" + corpo
