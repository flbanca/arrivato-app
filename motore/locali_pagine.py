# motore/locali_pagine.py
# Le pagine dei locali: una per locale (locali/<slug>.html) e l'elenco (locali/index.html).
from datetime import date, datetime
from .locale import Locale
from .elenchi import CATEGORIE_LOCALE, SCHEMA_LOCALE
from .eventi_pagine import OG_POSTO, sezione_fermate_posto
from .gtfs import Gtfs
from .icone import icona
from .layout import BASE, MESI, briciole, briciole_jsonld, con_arrivato, data_lunga, e, head, jsonld, piede, testata
from .pagine import html_riquadri_posto
from .posto import LINEE_CARD
from .tempo import ROME

MESI_IN_ELENCO = 3
ELENCO_TITOLO = "Locali di cui si parla a Torino e come arrivarci con i mezzi – arrivaTO"
ELENCO_DESCRIZIONE = "I ristoranti, i bar e i locali di cui si parla a Torino questo mese: le fermate GTT vicine e le linee per arrivarci."
ELENCO_H1 = "Locali di cui si parla a Torino"
ELENCO_LEDE = "Ogni mese i ristoranti, i bar e i locali di cui si parla, e le fermate per arrivarci con i mezzi."
ELENCO_OG_ALT = "Locali di cui si parla a Torino: le fermate GTT vicine, da arrivaTO."
CRITERIO_TITOLO = "Come li scegliamo"
CRITERIO = ("Segnaliamo un locale quando ne parlano almeno due testate o profili che raccontano il cibo a Torino. "
            "Non li abbiamo provati, nessuno paga per esserci e i post sponsorizzati non contano.")
VUOTO = "Per ora non ci sono segnalazioni."
SEGNALA = "Conosci un locale di cui si parla o vuoi correggere una scheda? Scrivici: l'indirizzo è in fondo alla pagina."
OG_ALT_LOCALE = "arrivaTO: le fermate di bus, tram e metro vicine al locale."


def url_locale(l: Locale) -> str:
    return f"/locali/{l.slug}.html"


def giorno(d: date) -> str:
    return f"{'1°' if d.day == 1 else d.day} {MESI[d.month - 1]} {d.year}"


def nome_mese(m: tuple[int, int]) -> str:
    return f"{MESI[m[1] - 1]} {m[0]}"


def riga_data(l: Locale, oggi: date) -> str | None:
    if l.apertura is None:
        return None
    return f"Apre il {giorno(l.apertura)}" if l.apertura > oggi else f"Aperto dal {giorno(l.apertura)}"


def _mesi_indietro(oggi: date) -> list[tuple[int, int]]:
    anno, mese = oggi.year, oggi.month
    mesi = []
    for _ in range(MESI_IN_ELENCO):
        mesi.append((anno, mese))
        anno, mese = (anno - 1, 12) if mese == 1 else (anno, mese - 1)
    return mesi


def mesi_in_elenco(locali, oggi: date) -> list[tuple[tuple[int, int], list[Locale]]]:
    """Il mese in corso e i due precedenti, dal più recente; dentro il mese per nome. Salta i mesi vuoti."""
    risultato = []
    for m in _mesi_indietro(oggi):
        dentro = sorted((l for l in locali if l.mese == m), key=lambda l: (l.nome.casefold(), l.slug))
        if dentro:
            risultato.append((m, dentro))
    return risultato


def _ne_parlano_html(l: Locale) -> str:
    voci = ", ".join(f'<a href="{e(c.url)}" rel="noopener">{e(c.testata)}</a> ({giorno(c.data)})' for c in l.ne_parlano)
    return f"<p>Ne parlano: {voci}</p>"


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
    extra = [jsonld(briciole_jsonld([("Locali del mese", "/locali/"), (a.nome, url_locale(a))])), jsonld(_jsonld_locale(a))]
    sito = f' <a href="{e(a.sito)}" rel="noopener">Sito del locale</a>' if a.sito else ""
    riga = riga_data(a, oggi)
    data_html = (f'<p class="when">{icona("schedule")}<span><time datetime="{a.apertura.isoformat()}">{e(riga)}</time></span></p>\n        '
                 if riga else "")
    corpo = f'''<body>
{testata("guide")}
  <div class="wrap wide guide evento locale">
    <main class="guide-main">
      <header class="cover cat-evento">
        <p class="tag">{icona("storefront")}<span>{e(CATEGORIE_LOCALE[a.categoria])}</span></p>
        {briciole([("Locali del mese", "/locali/"), (a.nome, None)])}
        <h1>{e(h1)}</h1>
        <p class="when">{icona("event")}<span>{e(a.etichetta)} · {e(nome_mese(a.mese))}</span></p>
        {data_html}<p class="meta">Ultimo controllo: <time datetime="{a.ultimo_controllo.isoformat()}">{data_lunga(a.ultimo_controllo)}</time>.{sito}{" ·" if a.sito else ""} <a href="/locali/#come-li-scegliamo">Come li scegliamo</a></p>
      </header>
{html_riquadri_posto(a.posto, gtfs)}
      <div class="card racconto">
        <p>{e(a.descrizione)}</p>
        {_ne_parlano_html(a)}
      </div>
{sezione_fermate_posto(a.posto, gtfs)}
{con_arrivato(a.posto.linea_invito, "locali")}
    </main>
{piede()}
  </div>
</body>
</html>
'''
    return head(f"{h1} – arrivaTO", descrizione, f"locali/{a.slug}.html", f"{BASE}come-arrivare/{OG_POSTO}",
                OG_ALT_LOCALE, extra) + "\n" + corpo


def card_locale(l: Locale, rientro: str = "        ") -> str:
    i = rientro
    chip = " ".join(f'<span class="line">{e(x)}</span>' for x in l.posto.linee[:LINEE_CARD])
    return (f'{i}<li class="card-evento card-locale">\n'
            f'{i}  <div class="card-body">\n'
            f'{i}    <p class="card-tag">{e(l.etichetta)}</p>\n'
            f'{i}    <h3><a href="{url_locale(l)}">{e(l.nome)}</a></h3>\n'
            f'{i}    <p class="card-when">{e(CATEGORIE_LOCALE[l.categoria])} · {e(l.posto.indirizzo)}</p>\n'
            f'{i}    <p class="card-fonti">Ne parlano: {e(", ".join(c.testata for c in l.ne_parlano))}</p>\n'
            f'{i}    <p class="card-lines"><span class="sr">Linee: </span>{chip}</p>\n'
            f'{i}  </div>\n'
            f'{i}</li>')


def pagina_elenco_locali(locali, gtfs: Gtfs, adesso: datetime) -> str:
    oggi = _oggi(adesso)
    sezioni = []
    for m, lista in mesi_in_elenco(locali, oggi):
        ident = f"mese-{m[0]}-{m[1]:02d}"
        voci = "\n".join(card_locale(l, "          ") for l in lista)
        sezioni.append(f'      <section class="mese" aria-labelledby="{ident}">\n'
                       f'        <h2 id="{ident}">{e(nome_mese(m).capitalize())}</h2>\n'
                       f'        <ul class="cards">\n{voci}\n        </ul>\n      </section>')
    if not sezioni:
        sezioni.append(f'      <p class="vuoto">{e(VUOTO)} Le guide dei luoghi sono sempre qui: '
                       f'<a href="/come-arrivare/">Come arrivare</a>.</p>')
    testa = head(ELENCO_TITOLO, ELENCO_DESCRIZIONE, "locali/", f"{BASE}come-arrivare/og-index.jpg", ELENCO_OG_ALT,
                 [jsonld(briciole_jsonld([("Locali del mese", "/locali/")]))], og_type="website")
    corpo = f'''<body>
{testata("guide")}
  <div class="wrap wide guide archivio eventi locali">
    <main class="guide-main">
      <div class="hero-archivio">
        <h1>{e(ELENCO_H1)}</h1>
        <p class="lede">{e(ELENCO_LEDE)}</p>
      </div>
      <div class="card criterio">
        <h2 id="come-li-scegliamo">{e(CRITERIO_TITOLO)}</h2>
        <p>{e(CRITERIO)}</p>
      </div>
{chr(10).join(sezioni)}
      <p class="meta">{e(SEGNALA)}</p>
{con_arrivato(None, "locali")}
    </main>
{piede()}
  </div>
</body>
</html>
'''
    return testa + "\n" + corpo
