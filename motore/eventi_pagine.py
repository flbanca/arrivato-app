# Le pagine degli eventi: la pagina di ogni evento (eventi/<slug>.html), il calendario (eventi/index.html)
# e le card degli eventi usate anche dall'archivio «Come arrivare».
from datetime import datetime
from .calendario import conclusi, per_mese, prossimi, quando, stato_temporale
from .elenchi import CATEGORIE_EVENTO
from .evento import Evento
from .gtfs import Gtfs
from .icone import icona
from .layout import BASE, MESI, briciole, briciole_jsonld, con_arrivato, data_lunga, e, head, jsonld, piede, testata
from .luogo import Luogo
from .pagine import _html_fermate_vecchia, html_fermate_posto, html_partenze, html_riquadri, html_riquadri_posto, _html_ritorno_vecchia
from .posto import LINEE_CARD, RAGGIO_M, Posto
from .tempo import iso
from .testo import blocchi, testo_semplice

STATI = {
    "confermato": "Confermato",
    "anticipato dalla stampa": "Date anticipate dalla stampa: controllale prima di andare",
}
OG_POSTO = "og-index.jpg"
OG_ALT_POSTO = "arrivaTO: le fermate di bus, tram e metro vicine all'evento."


def url_evento(ev: Evento) -> str:
    return f"/eventi/{ev.slug}.html"


def come_arrivare(l: Luogo) -> str:
    """«Come arrivare all'Allianz Stadium»: dal h1 della guida, che ha già la preposizione giusta."""
    return l.h1.removesuffix(" con i mezzi")


def _datetime_attr(ev: Evento) -> str:
    return ev.inizio.date().isoformat() if ev.tutto_il_giorno else iso(ev.inizio)


def _og(l: Luogo | Posto) -> tuple[str, str]:
    """Immagine di condivisione e testo alternativo: quella del luogo, o quella generica delle guide per un posto."""
    if isinstance(l, Posto):
        return f"{BASE}come-arrivare/{OG_POSTO}", OG_ALT_POSTO
    return f"{BASE}come-arrivare/{l.og_image}", l.og_alt


def sezione_fermate_posto(p: Posto, gtfs: Gtfs) -> str:
    return f'''      <section class="arrivare" aria-labelledby="arrivare-h">
        <h2 id="arrivare-h">Le fermate vicine a {e(p.nome)}</h2>
        <p class="meta">Fermate GTT entro {RAGGIO_M} m da {e(p.indirizzo)}. Distanze in linea d'aria: a piedi il percorso può essere un po' più lungo.</p>
{html_fermate_posto(p, gtfs)}
        <p>Per il percorso da dove sei, apri arrivaTO: calcola bus, tram e metro con gli orari di oggi.</p>
        <p>Prima di partire guarda gli avvisi GTT in arrivaTO: deviazioni e scioperi cambiano le linee.</p>
      </section>'''


def _arrivare_luogo(l: Luogo, gtfs: Gtfs) -> str:
    return f'''      <section class="arrivare" aria-labelledby="arrivare-h">
        <h2 id="arrivare-h">{e(come_arrivare(l))}</h2>
        <p class="meta">Linee, fermate e tempi dalla guida del luogo: <a href="/come-arrivare/{e(l.slug)}.html">{e(l.nome)}</a>.</p>
      <div class="story">
      <div class="col">
{html_partenze(l, gtfs)}
{_html_ritorno_vecchia(l, gtfs)}
      </div>
      <div class="col">
{_html_fermate_vecchia(l, gtfs)}
      </div>
      </div>
      </section>'''


def _jsonld_evento(ev: Evento, gtfs: Gtfs, url: str) -> dict:
    l = ev.luogo
    data = (lambda d: d.date().isoformat()) if ev.tutto_il_giorno else iso
    return {"@context": "https://schema.org", "@type": "Event", "name": ev.nome,
            "startDate": data(ev.inizio), "endDate": data(ev.fine),
            "eventStatus": "https://schema.org/EventScheduled",
            "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
            "location": {"@type": "Place", "name": l.nome, "address": testo_semplice(l.indirizzo, gtfs),
                         "geo": {"@type": "GeoCoordinates", "latitude": l.coordinate[0], "longitude": l.coordinate[1]}},
            "image": [_og(l)[0]],
            "url": url, "description": ev.descrizione, **_dalla_fonte(ev)}


def _dalla_fonte(ev: Evento) -> dict:
    """Artista, organizzatore e biglietti: solo se la scheda li riporta dalla fonte ufficiale. Niente prezzi."""
    out = {}
    if ev.artista:
        out["performer"] = {"@type": "MusicGroup" if ev.categoria == "concerti" else "PerformingGroup", "name": ev.artista}
    if ev.organizzatore:
        out["organizer"] = {"@type": "Organization", "name": ev.organizzatore}
        if ev.organizzatore_url:
            out["organizer"]["url"] = ev.organizzatore_url
    if ev.biglietti:
        out["offers"] = {"@type": "Offer", "url": ev.biglietti}
    return out


def _riga_fonte(ev: Evento) -> str:
    parti = []
    if ev.organizzatore:
        nome = e(ev.organizzatore)
        parti.append("Organizza: " + (f'<a href="{e(ev.organizzatore_url)}" rel="noopener">{nome}</a>' if ev.organizzatore_url else nome))
    if ev.biglietti:
        parti.append(f'<a href="{e(ev.biglietti)}" rel="noopener">Biglietti</a>')
    return "".join(f" · {p}" for p in parti)


def _avviso_concluso(ev: Evento, eventi_per_slug: dict[str, Evento]) -> str:
    l = ev.luogo
    testo = "Evento concluso." if isinstance(l, Posto) else (
        f'Evento concluso. Per tornarci: <a href="/come-arrivare/{e(l.slug)}.html">{e(come_arrivare(l))}</a>.')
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

    if isinstance(l, Posto):
        tag_luogo = f'<span class="sep"><span>{e(l.nome)}</span></span>'
        riquadri, arrivare = html_riquadri_posto(l, gtfs), sezione_fermate_posto(l, gtfs)
    else:
        tag_luogo = f'<a class="sep" href="/come-arrivare/{e(l.slug)}.html"><span>{e(l.nome)}</span></a>'
        riquadri, arrivare = html_riquadri(l, gtfs), _arrivare_luogo(l, gtfs)

    corpo = f'''<body>
{testata("guide")}
  <div class="wrap wide guide evento">
    <main class="guide-main">
{avviso}      <header class="cover cat-evento">
        <p class="tag">{icona("event")}<span>{e(CATEGORIE_EVENTO[ev.categoria])}</span>{tag_luogo}</p>
        {crumbs}
        <h1>{e(ev.h1)}</h1>
        <p class="when">{icona("schedule")}<span><time datetime="{_datetime_attr(ev)}">{e(quando(ev))}</time>{orari}</span></p>
        <p class="stato stato-{classe_stato}">{ic_stato}{e(STATI[ev.stato])}</p>
        <p class="meta">Ultimo controllo: <time datetime="{ev.ultimo_controllo.isoformat()}">{data_lunga(ev.ultimo_controllo)}</time>. <a href="{e(ev.fonte)}" rel="noopener">Fonte</a>{_riga_fonte(ev)}</p>
      </header>
{riquadri}
{effetti}{racconto}{arrivare}
{con_arrivato(l.linea_invito, "eventi")}
    </main>
{piede()}
  </div>
</body>
</html>
'''
    og, og_alt = _og(l)
    return head(ev.titolo, ev.descrizione, f"eventi/{ev.slug}.html", og, og_alt, extra) + "\n" + corpo


# Il calendario: testi della pagina eventi/.
CALENDARIO_TITOLO = "Eventi a Torino e come arrivarci con i mezzi – arrivaTO"
CALENDARIO_DESCRIZIONE = "Concerti, mercatini, sport e manifestazioni a Torino: date e linee GTT per arrivarci."
CALENDARIO_H1 = "Eventi a Torino"
CALENDARIO_LEDE = "Le date dei prossimi eventi e come arrivarci con bus, tram e metro."
CALENDARIO_OG_ALT = "Eventi a Torino: date e linee GTT per arrivarci, da arrivaTO."
STATI_CARD = {"in_corso": "In corso"}


def badge_data(ev: Evento) -> str:
    """Il giorno d'inizio come un foglio di calendario. Decorativo: la data intera è scritta nella card."""
    return (f'<span class="data-badge" aria-hidden="true"><span class="g">{ev.inizio.day}</span>'
            f'<span class="m">{MESI[ev.inizio.month - 1][:3]}</span></span>')


def card_evento(ev: Evento, adesso: datetime, rientro: str = "        ") -> str:
    """Una card evento (li). L'h3 vive dentro una sezione con il suo h2."""
    i = rientro
    linee = ev.luogo.linee[:LINEE_CARD] if isinstance(ev.luogo, Posto) else ev.luogo.riquadri.linee
    chip = " ".join(f'<span class="line">{e(x)}</span>' for x in linee)
    orari = f" · {e(ev.orari)}" if ev.orari else ""
    note = []
    if (stato := STATI_CARD.get(stato_temporale(ev, adesso))):
        note.append(stato)
    if ev.stato != "confermato" and stato_temporale(ev, adesso) != "concluso":
        note.append("Date da confermare")
    stato_html = f'{i}    <p class="card-stato">{e(" · ".join(note))}</p>\n' if note else ""
    # Niente card-luogo: cerca.js filtra solo i luoghi, gli eventi restano sempre visibili.
    return (f'{i}<li class="card-evento">\n'
            f'{i}  {badge_data(ev)}\n'
            f'{i}  <div class="card-body">\n'
            f'{i}    <h3><a href="{url_evento(ev)}">{e(ev.nome)}</a></h3>\n'
            f'{i}    <p class="card-tag">{e(CATEGORIE_EVENTO[ev.categoria])} · {e(ev.luogo.nome)}</p>\n'
            f'{i}    <p class="card-when"><time datetime="{_datetime_attr(ev)}">{e(quando(ev))}</time>{orari}</p>\n'
            f'{stato_html}'
            f'{i}    <p class="card-lines"><span class="sr">Linee: </span>{chip}</p>\n'
            f'{i}  </div>\n'
            f'{i}</li>')


def _lista(eventi: list[Evento], adesso: datetime, classe: str = "cards", rientro: str = "        ") -> str:
    voci = "\n".join(card_evento(x, adesso, rientro + "  ") for x in eventi)
    return f'{rientro}<ul class="{classe}">\n{voci}\n{rientro}</ul>'


def pagina_calendario(eventi: list[Evento], gtfs: Gtfs, adesso: datetime) -> str:
    ld = briciole_jsonld([("Eventi", "/eventi/")])
    testa = head(CALENDARIO_TITOLO, CALENDARIO_DESCRIZIONE, "eventi/", f"{BASE}come-arrivare/og-index.jpg",
                 CALENDARIO_OG_ALT, [jsonld(ld)], og_type="website")
    mesi = []
    for nome, lista in per_mese(prossimi(eventi, adesso)):
        primo = lista[0].inizio
        ident = f"mese-{primo.year}-{primo.month:02d}"
        mesi.append(f'      <section class="mese" aria-labelledby="{ident}">\n'
                    f'        <h2 id="{ident}">{e(nome[:1].upper() + nome[1:])}</h2>\n'
                    f'{_lista(lista, adesso)}\n      </section>')
    if not mesi:
        mesi.append('      <p class="vuoto">Per ora non ci sono eventi in calendario. '
                    'Le guide dei luoghi sono sempre qui: <a href="/come-arrivare/">Come arrivare</a>.</p>')
    passati = conclusi(eventi, adesso)
    fondo = ""
    if passati:
        fondo = (f'      <details class="conclusi">\n        <summary><h2>Eventi conclusi</h2></summary>\n'
                 f'{_lista(passati, adesso)}\n      </details>\n')
    corpo = f'''<body>
{testata("guide")}
  <div class="wrap wide guide archivio eventi">
    <main class="guide-main">
      <div class="hero-archivio">
        <h1>{e(CALENDARIO_H1)}</h1>
        <p class="lede">{e(CALENDARIO_LEDE)}</p>
      </div>
{chr(10).join(mesi)}
{fondo}{con_arrivato(None, "eventi")}
    </main>
{piede()}
  </div>
</body>
</html>
'''
    return testa + "\n" + corpo
