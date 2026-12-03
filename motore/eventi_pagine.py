# Le pagine degli eventi: la pagina di ogni evento (eventi/<slug>.html).
from datetime import datetime
from .calendario import quando, stato_temporale
from .elenchi import CATEGORIE_EVENTO
from .evento import Evento
from .gtfs import Gtfs
from .icone import icona
from .layout import BASE, briciole, briciole_jsonld, con_arrivato, data_lunga, e, head, jsonld, piede, testata
from .luogo import Luogo
from .pagine import html_fermate, html_partenze, html_riquadri, html_ritorno
from .tempo import iso
from .testo import blocchi, testo_semplice

STATI = {
    "confermato": "Confermato",
    "anticipato dalla stampa": "Date anticipate dalla stampa: controllale prima di andare",
}


def url_evento(ev: Evento) -> str:
    return f"/eventi/{ev.slug}.html"


def come_arrivare(l: Luogo) -> str:
    """«Come arrivare all'Allianz Stadium»: dal h1 della guida, che ha già la preposizione giusta."""
    return l.h1.removesuffix(" con i mezzi")


def _datetime_attr(ev: Evento) -> str:
    return ev.inizio.date().isoformat() if ev.tutto_il_giorno else iso(ev.inizio)


def _jsonld_evento(ev: Evento, gtfs: Gtfs, url: str) -> dict:
    l = ev.luogo
    data = (lambda d: d.date().isoformat()) if ev.tutto_il_giorno else iso
    return {"@context": "https://schema.org", "@type": "Event", "name": ev.nome,
            "startDate": data(ev.inizio), "endDate": data(ev.fine),
            "eventStatus": "https://schema.org/EventScheduled",
            "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
            "location": {"@type": "Place", "name": l.nome, "address": testo_semplice(l.indirizzo, gtfs),
                         "geo": {"@type": "GeoCoordinates", "latitude": l.coordinate[0], "longitude": l.coordinate[1]}},
            "url": url, "description": ev.descrizione}


def _avviso_concluso(ev: Evento, eventi_per_slug: dict[str, Evento]) -> str:
    l = ev.luogo
    testo = (f'Evento concluso. Per tornarci: <a href="/come-arrivare/{e(l.slug)}.html">{e(come_arrivare(l))}</a>.')
    nuove = sorted((x for x in eventi_per_slug.values() if x.edizione_precedente == ev.slug), key=lambda x: x.inizio)
    if nuove:
        testo += f' C\'è la nuova edizione: <a href="{url_evento(nuove[0])}">{e(nuove[0].nome)}</a>.'
    return f'      <p class="avviso-concluso" role="status">{icona("info")}<span>{testo}</span></p>\n'


def pagina_evento(ev: Evento, gtfs: Gtfs, adesso: datetime, eventi_per_slug: dict[str, Evento]) -> str:
    l = ev.luogo
    url = f"{BASE}eventi/{ev.slug}.html"
    extra = [jsonld(briciole_jsonld([("Eventi", "/eventi/"), (ev.nome, url_evento(ev))])),
             jsonld(_jsonld_evento(ev, gtfs, url))]

    avviso = _avviso_concluso(ev, eventi_per_slug) if stato_temporale(ev, adesso) == "concluso" else ""
    orari = f" · {e(ev.orari)}" if ev.orari else ""
    classe_stato = "confermato" if ev.stato == "confermato" else "anticipato"
    ic_stato = icona("info") if classe_stato == "anticipato" else ""
    effetti = ""
    if ev.effetti_mezzi:
        effetti = (f'      <section class="card effetti">\n        <h2>{icona("info")}Linee e deviazioni</h2>\n'
                   f'        {blocchi(ev.effetti_mezzi, gtfs)}\n      </section>\n')
    racconto = f'      <div class="card racconto">\n        {blocchi(ev.corpo, gtfs)}\n      </div>\n' if ev.corpo.strip() else ""
    crumbs = briciole([("Eventi", "/eventi/"), (ev.nome, None)])

    corpo = f'''<body>
{testata("guide")}
  <div class="wrap wide guide evento">
    <main class="guide-main">
{avviso}      <header class="cover cat-evento">
        <p class="tag">{icona("event")}<span>{e(CATEGORIE_EVENTO[ev.categoria])}</span><a class="sep" href="/come-arrivare/{e(l.slug)}.html"><span>{e(l.nome)}</span></a></p>
        {crumbs}
        <h1>{e(ev.h1)}</h1>
        <p class="when">{icona("schedule")}<span><time datetime="{_datetime_attr(ev)}">{e(quando(ev))}</time>{orari}</span></p>
        <p class="stato stato-{classe_stato}">{ic_stato}{e(STATI[ev.stato])}</p>
        <p class="meta">Ultimo controllo: <time datetime="{ev.ultimo_controllo.isoformat()}">{data_lunga(ev.ultimo_controllo)}</time>. <a href="{e(ev.fonte)}" rel="noopener">Fonte</a></p>
      </header>
{html_riquadri(l, gtfs)}
{effetti}{racconto}      <section class="arrivare" aria-labelledby="arrivare-h">
        <h2 id="arrivare-h">{e(come_arrivare(l))}</h2>
        <p class="meta">Linee, fermate e tempi dalla guida del luogo: <a href="/come-arrivare/{e(l.slug)}.html">{e(l.nome)}</a>.</p>
      <div class="story">
      <div class="col">
{html_partenze(l, gtfs)}
{html_ritorno(l, gtfs)}
      </div>
      <div class="col">
{html_fermate(l, gtfs)}
      </div>
      </div>
      </section>
{con_arrivato(l.riquadri.linee[0])}
    </main>
{piede()}
  </div>
</body>
</html>
'''
    og = f"{BASE}come-arrivare/{l.og_image}"
    return head(ev.titolo, ev.descrizione, f"eventi/{ev.slug}.html", og, l.og_alt, extra) + "\n" + corpo
