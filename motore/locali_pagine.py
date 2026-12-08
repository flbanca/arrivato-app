# motore/locali_pagine.py
# Le pagine dei locali: una per locale (locali/<slug>.html) e l'elenco (locali/index.html).
import re
from datetime import date, datetime
from urllib.parse import urlsplit
from .locale import FONTI_INFO, GIORNI_BREVI, Locale, giorni_mostrati, telefono_mostrato
from .elenchi import CATEGORIE_LOCALE, SCHEMA_LOCALE
from .eventi_pagine import OG_POSTO
from .gtfs import Gtfs
from .layout import BASE, MESI, briciole, briciole_jsonld, con_arrivato, e, head, jsonld, link_esterno, piede, testata
from .pagine import gruppi_fermate
from .posto import LINEE_CARD, LINEE_RIQUADRO, RAGGIO_M, Posto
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
INFO_MANCANO = "Il locale non ha ancora un sito con orari e prenotazioni. Quando li pubblica, li aggiungiamo qui."
ORARI_NON_PUBBLICATI = "Gli orari non sono pubblicati: chiedili quando prenoti."
NE_PARLANO_NOTA = "Riportiamo dove se ne parla, senza giudizi nostri."
GIORNI_SCHEMA = {"lun": "Monday", "mar": "Tuesday", "mer": "Wednesday", "gio": "Thursday", "ven": "Friday",
                 "sab": "Saturday", "dom": "Sunday"}


def url_locale(l: Locale) -> str:
    return f"/locali/{l.slug}.html"


def giorno(d: date) -> str:
    return f"{'1°' if d.day == 1 else d.day} {MESI[d.month - 1]} {d.year}"


def _articolo(d: date) -> str:
    return "l'" if d.day in (8, 11, 18) else "il "


def giorno_con_articolo(d: date) -> str:
    """«il 5 dicembre 2026», «l'8 dicembre 2026», «l'11 …», «il 1° …»."""
    return f"{_articolo(d)}{giorno(d)}"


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
    voci = "".join(f'<li>{link_esterno(c.url, e(c.testata))} <span class="data">{giorno(c.data)}</span></li>'
                   for c in l.ne_parlano)
    return (f'      <section class="parlano" aria-labelledby="parlano-h">\n'
            f'        <h2 id="parlano-h">Ne parlano</h2>\n'
            f'        <ul>{voci}</ul>\n'
            f'        <p class="nota">{NE_PARLANO_NOTA} <a href="/locali/#come-li-scegliamo">{CRITERIO_TITOLO}</a></p>\n'
            f'      </section>')


def _oggi(adesso: datetime) -> date:
    return adesso.astimezone(ROME).date()


def _giorni_schema(giorni: str) -> list[str]:
    """«mar-sab» → Tuesday…Saturday; «lun,mer» → Monday, Wednesday. Nell'ordine da lunedì a domenica."""
    ordine = list(GIORNI_BREVI)
    scelti = set()
    for parte in giorni.split(","):
        a, _, b = parte.partition("-")
        scelti.update(ordine[ordine.index(a):ordine.index(b or a) + 1])
    return [GIORNI_SCHEMA[g] for g in ordine if g in scelti]


def _instagram_url(nome: str) -> str:
    return f"https://www.instagram.com/{nome}/"


def _jsonld_locale(a: Locale) -> dict:
    p, i = a.posto, a.info
    d = {"@context": "https://schema.org", "@type": SCHEMA_LOCALE[a.categoria], "name": a.nome, "address": p.indirizzo,
         "geo": {"@type": "GeoCoordinates", "latitude": p.coordinate[0], "longitude": p.coordinate[1]}}
    if a.sito:
        d["url"] = a.sito
    if i.telefono:
        d["telephone"] = i.telefono
    if i.prenotazione:
        d["acceptsReservations"] = i.prenotazione != "non serve"
    if i.menu_url:
        d["menu"] = i.menu_url
    if i.prezzo:
        d["priceRange"] = i.prezzo
    if i.pagamenti:
        d["paymentAccepted"] = ", ".join(i.pagamenti)
    if i.instagram:
        d["sameAs"] = [_instagram_url(i.instagram)]
    if i.orario:
        d["openingHoursSpecification"] = [{"@type": "OpeningHoursSpecification", "dayOfWeek": _giorni_schema(o.giorni),
                                           "opens": o.dalle, "closes": o.alle} for o in i.orario]
    return d


def _tel(numero: str) -> str:
    """Il numero con spazi che non vanno a capo (html-validate, regola tel-non-breaking)."""
    return f'<a href="tel:{e(numero)}">{telefono_mostrato(numero).replace(" ", "&nbsp;")}</a>'


def _prenotazione(l: Locale) -> str:
    i = l.info
    online = (link_esterno(i.prenota_url, "Online") if i.prenota_url
              else "Online dal sito del locale" if l.sito else "Online")
    al_telefono = f"al telefono {_tel(i.telefono)}" if i.telefono else "al telefono"
    return {"online": f"{online}.",
            "telefono": f"{al_telefono[:1].upper()}{al_telefono[1:]}.",
            "online e telefono": f"{online}, oppure {al_telefono}.",
            "non serve": "Non serve prenotare."}[i.prenotazione]


_PROFILO_INSTAGRAM = re.compile(r"^https://(?:www\.)?instagram\.com/([A-Za-z0-9._]+)/?$")


def _dominio(url: str) -> str:
    return (urlsplit(url).hostname or url).removeprefix("www.")


def html_info_utili(l: Locale, oggi: date) -> str:
    """Il riquadro «Info utili»: solo le righe con un dato, poi chi l'ha controllato e quando."""
    i = l.info
    righe: list[tuple[str, str]] = []
    if l.apertura:
        righe.append(("Apre il" if l.apertura > oggi else "Aperto dal", giorno(l.apertura)))
    if i.orario:
        righe.append(("Orari", "<br>".join(f"{e(giorni_mostrati(o.giorni))}, {o.dalle}–{o.alle}" for o in i.orario)))
    if i.chiuso:
        righe.append(("Chiuso", e(i.chiuso)))
    if i.prenotazione:
        righe.append(("Prenotazione", _prenotazione(l)))
    elif i.telefono:
        righe.append(("Telefono", _tel(i.telefono)))
    if i.prezzo:
        righe.append(("Prezzo", e(i.prezzo)))
    if i.menu_url:
        righe.append(("Menu", link_esterno(i.menu_url, "Il menu sul sito del locale")))
    if i.pagamenti:
        righe.append(("Pagamenti", e(", ".join(i.pagamenti))))
    profilo_sito = _PROFILO_INSTAGRAM.match(l.sito).group(1) if l.sito and _PROFILO_INSTAGRAM.match(l.sito) else None
    if l.sito and not (profilo_sito and (not i.instagram or profilo_sito.lower() == i.instagram.lower())):
        righe.append(("Sito", link_esterno(l.sito, e(_dominio(l.sito)))))
    nome_ig = i.instagram or profilo_sito
    if nome_ig:
        righe.append(("Instagram", link_esterno(_instagram_url(nome_ig), f"@{e(nome_ig)}")))
    if i.servizi:
        righe.append(("Servizi", '<ul class="chips">' + "".join(f"<li>{e(x)}</li>" for x in i.servizi) + "</ul>"))
    dl = "".join(f'<div class="riga"><dt>{dt}</dt><dd>{dd}</dd></div>' for dt, dd in righe)
    quando = (f'{_articolo(l.ultimo_controllo)}<time datetime="{l.ultimo_controllo.isoformat()}">'
              f'{giorno(l.ultimo_controllo)}</time>')
    if i.fonte_info:
        controllo = f"Abbiamo controllato queste informazioni {FONTI_INFO[i.fonte_info]} {quando}."
        if not i.orario and i.prenotazione in ("online", "telefono", "online e telefono"):
            controllo += f" {ORARI_NON_PUBBLICATI}"
    else:
        controllo = f"Ultimo controllo {quando}."
    manca = f'        <p class="manca">{INFO_MANCANO}</p>\n' if i.vuota and not l.sito else ""
    lista = f"        <dl>{dl}</dl>\n" if dl else ""
    return (f'      <aside class="info-utili" aria-labelledby="info-h">\n'
            f'        <h2 id="info-h">Info utili</h2>\n'
            f'{lista}{manca}'
            f'        <p class="controllo">{controllo}</p>\n'
            f'      </aside>')


def _chip(linee) -> str:
    return " ".join(f'<span class="line">{e(x)}</span>' for x in linee)


def _gruppi(p: Posto, gtfs: Gtfs) -> list[tuple[str, int, list[str], list[tuple[str, str]]]]:
    """Le fermate per nome: (nome, distanza minima, linee senza doppioni, [(codice, linee_html)])."""
    gruppi = []
    for nome, codici in gruppi_fermate(p, gtfs):
        linee: list[str] = []
        for c, _ in codici:
            linee += [x for x in gtfs.fermata(c).linee if x not in linee]
        gruppi.append((nome, min(p.distanze[c] for c, _ in codici), linee, codici))
    return gruppi


def html_fermate_fisarmonica(p: Posto, gtfs: Gtfs) -> str:
    voci = []
    for n, (nome, metri, linee, codici) in enumerate(_gruppi(p, gtfs)):
        pali = "\n".join(f'            <li data-codice="{e(c)}"><span class="codice">Codice <strong>{e(c)}</strong></span> '
                         f'<span class="lines">{linee_html}</span></li>' for c, linee_html in codici)
        voci.append(f'        <details class="fermata"{" open" if n == 0 else ""}>\n'
                    f'          <summary><span class="nome">{e(nome)}</span> <span class="distanza">circa {metri} m</span> '
                    f'<span class="linee"><span class="sr">Linee: </span>{_chip(linee)}</span></summary>\n'
                    f'          <ul class="pali">\n{pali}\n          </ul>\n'
                    f'        </details>')
    return (f'      <section class="fermate-locale" aria-labelledby="arrivare-h">\n'
            f'        <h2 id="arrivare-h">Le fermate vicine</h2>\n'
            f'        <p class="nota">Fermate GTT entro {RAGGIO_M} m. Distanze in linea d\'aria: a piedi il percorso può essere '
            f'un po\' più lungo. Il codice è scritto sul cartello: in arrivaTO lo cerchi per vedere i passaggi in tempo reale.</p>\n'
            f'{chr(10).join(voci)}\n'
            f'        <p>Per il percorso da dove sei, apri arrivaTO: calcola bus, tram e metro con gli orari di oggi.</p>\n'
            f'        <p>Prima di partire guarda gli avvisi GTT in arrivaTO: deviazioni e scioperi cambiano le linee.</p>\n'
            f'      </section>')


def _risposta_locale(p: Posto, gtfs: Gtfs) -> str:
    nome, metri, linee, _ = _gruppi(p, gtfs)[0]
    return (f'        <div class="risposta-locale">\n'
            f'          <p>La fermata più vicina è <strong>{e(nome)}</strong>, a circa {metri} m in linea d\'aria.</p>\n'
            f'          <p class="linee"><span class="sr">Linee che passano lì: </span>{_chip(linee[:LINEE_RIQUADRO])}</p>\n'
            f'        </div>')


def pagina_locale(a: Locale, gtfs: Gtfs, adesso: datetime) -> str:
    oggi = _oggi(adesso)
    titolo = f"Come arrivare a {a.nome} con i mezzi"
    descrizione = (f"{a.nome} ({CATEGORIE_LOCALE[a.categoria].lower()}), {a.posto.indirizzo}: "
                   "le fermate GTT vicine e le linee per arrivarci con i mezzi.")
    extra = [jsonld(briciole_jsonld([("Locali del mese", "/locali/"), (a.nome, url_locale(a))])), jsonld(_jsonld_locale(a))]
    corpo = f'''<body>
{testata("guide")}
  <div class="wrap wide guide locale">
    <main class="guide-main">
      <div class="cover cover-locale">
        <header class="cover-testa">
          {briciole([("Locali del mese", "/locali/"), (a.nome, None)])}
          <p class="etichetta-mese">{e(a.etichetta)} · {e(nome_mese(a.mese))}</p>
          <h1>{e(a.nome)}</h1>
          <p class="sottotitolo">{e(CATEGORIE_LOCALE[a.categoria])} · {e(a.posto.indirizzo)}</p>
        </header>
{_risposta_locale(a.posto, gtfs)}
      </div>
      <div class="corpo-locale">
      <section class="cosa" aria-labelledby="cosa-h">
        <h2 id="cosa-h">Che cos'è</h2>
        <p>{e(a.descrizione)}</p>
      </section>
{html_info_utili(a, oggi)}
{_ne_parlano_html(a)}
{html_fermate_fisarmonica(a.posto, gtfs)}
      </div>
{con_arrivato(a.posto.linea_invito, "locali")}
    </main>
{piede()}
  </div>
</body>
</html>
'''
    return head(f"{titolo} – arrivaTO", descrizione, f"locali/{a.slug}.html", f"{BASE}come-arrivare/{OG_POSTO}",
                OG_ALT_LOCALE, extra) + "\n" + corpo


def card_locale(l: Locale, rientro: str = "        ") -> str:
    """Un locale nell'elenco: un riquadro su computer, una riga sotto i 640 px. Il link del nome copre tutto il riquadro."""
    i = rientro
    chip = " ".join(f'<span class="line">{e(x)}</span>' for x in l.posto.linee[:LINEE_CARD])
    return (f'{i}<li class="locale">\n'
            f'{i}  <p class="etichetta">{e(l.etichetta)}</p>\n'
            f'{i}  <h3><a href="{url_locale(l)}">{e(l.nome)}</a></h3>\n'
            f'{i}  <p class="dove">{e(CATEGORIE_LOCALE[l.categoria])} · {e(l.posto.indirizzo)}</p>\n'
            f'{i}  <div class="piede"><p class="fonti">Ne parlano: {e(", ".join(c.testata for c in l.ne_parlano))}</p>'
            f'<p class="linee"><span class="sr">Linee: </span>{chip}</p></div>\n'
            f'{i}</li>')


def _quanti_locali(n: int) -> str:
    return "1 locale" if n == 1 else f"{n} locali"


def pagina_elenco_locali(locali, gtfs: Gtfs, adesso: datetime) -> str:
    oggi = _oggi(adesso)
    sezioni = []
    for m, lista in mesi_in_elenco(locali, oggi):
        ident = f"mese-{m[0]}-{m[1]:02d}"
        voci = "\n".join(card_locale(l, "          ") for l in lista)
        sezioni.append(f'      <section class="mese-locali" aria-labelledby="{ident}">\n'
                       f'        <div class="mese-testa"><h2 id="{ident}">{e(nome_mese(m).capitalize())}</h2>'
                       f'<p class="quanti">{_quanti_locali(len(lista))}</p></div>\n'
                       f'        <ul class="locali-griglia">\n{voci}\n        </ul>\n      </section>')
    if not sezioni:
        sezioni.append(f'      <p class="vuoto">{e(VUOTO)} Le guide dei luoghi sono sempre qui: '
                       f'<a href="/come-arrivare/">Come arrivare</a>.</p>')
    testa = head(ELENCO_TITOLO, ELENCO_DESCRIZIONE, "locali/", f"{BASE}come-arrivare/og-index.jpg", ELENCO_OG_ALT,
                 [jsonld(briciole_jsonld([("Locali del mese", "/locali/")]))], og_type="website")
    corpo = f'''<body>
{testata("guide")}
  <div class="wrap wide guide archivio eventi locali">
    <main class="guide-main">
      <div class="cover cover-indice">
        <h1>{e(ELENCO_H1)}</h1>
        <p class="sottotitolo">{e(ELENCO_LEDE)}</p>
      </div>
{chr(10).join(sezioni)}
      <section class="criterio" aria-labelledby="come-li-scegliamo">
        <h2 id="come-li-scegliamo">{e(CRITERIO_TITOLO)}</h2>
        <p>{e(CRITERIO)}</p>
      </section>
      <p class="segnala">{e(SEGNALA)}</p>
{con_arrivato(None, "locali")}
    </main>
{piede()}
  </div>
</body>
</html>
'''
    return testa + "\n" + corpo
