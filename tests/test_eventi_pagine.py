import re
import unittest
from dataclasses import replace
from datetime import datetime
from zoneinfo import ZoneInfo
from motore.evento import carica_evento
from motore.eventi_pagine import card_evento, pagina_calendario, pagina_evento
from tests.test_evento import scheda, LUOGHI
from tests.test_pagine import G, jsonld
from tests.test_posto import GP, P

R = ZoneInfo("Europe/Rome")
PRIMA = datetime(2026, 12, 10, 5, 0, tzinfo=R)
DOPO = datetime(2026, 12, 16, 9, 0, tzinfo=R)


def evento(slug="concerto-di-prova-2026", **campi):
    return carica_evento(scheda(**campi), f"{slug}.md", G, LUOGHI)


CONCERTO = evento()
VILLAGGIO = evento("villaggio-di-prova-2026", nome='"Villaggio di prova"', categoria='"mercatini-e-feste"',
                   inizio="2026-12-05", fine="2027-01-06", orari='"tutti i giorni 10–20"')
CORTEO = evento("corteo-di-prova-2026", nome='"Corteo di prova"', categoria='"manifestazioni-e-cortei"',
                inizio="2026-11-29T15:00:00", fine="2026-11-29T18:00:00")
GENNAIO = evento("concerto-di-gennaio-2027", nome='"Concerto di gennaio"', inizio="2027-01-24T21:00:00",
                 fine="2027-01-24T23:00:00")
TUTTI = [CONCERTO, VILLAGGIO, CORTEO, GENNAIO]


class PaginaEventoNuova(unittest.TestCase):
    def test_ordine(self):
        h = pagina_evento(CONCERTO, G, PRIMA, {CONCERTO.slug: CONCERTO})
        posizioni = [h.index(x) for x in ('<div class="cover', 'class="risposte"', '<div class="dettagli">',
                                           '<section class="ritorno">', '<aside class="col-laterale"', 'class="invito')]
        self.assertEqual(posizioni, sorted(posizioni))

    def test_sottotitolo_luogo_e_data(self):
        h = pagina_evento(CONCERTO, G, PRIMA, {CONCERTO.slug: CONCERTO})
        self.assertIn(f'<p class="sottotitolo">{CONCERTO.luogo.nome} · <time', h)

    def test_nota_con_link_alla_guida(self):
        h = pagina_evento(CONCERTO, G, PRIMA, {CONCERTO.slug: CONCERTO})
        self.assertIn(f'Percorsi dalla guida di <a href="/come-arrivare/{CONCERTO.luogo.slug}.html">', h)

    def test_quando_aperto_con_tabella(self):
        from motore.evento import Orario
        ev = replace(VILLAGGIO, orario=[Orario("Sabato", "10–23")])
        h = pagina_evento(ev, G, PRIMA, {ev.slug: ev})
        self.assertIn("<h2>Quando è aperto</h2>", h)
        self.assertIn("<dt>Sabato</dt><dd>10–23</dd>", h)

    def test_quando_aperto_dal_testo(self):
        h = pagina_evento(VILLAGGIO, G, PRIMA, {VILLAGGIO.slug: VILLAGGIO})
        self.assertIn("<h2>Quando è aperto</h2>", h)
        self.assertIn("<p>tutti i giorni 10–20</p>", h)

    def test_quando_senza_orari(self):
        h = pagina_evento(CONCERTO, G, PRIMA, {CONCERTO.slug: CONCERTO})
        self.assertIn("<h2>Quando</h2>", h)
        self.assertIn('class="fonte"', h)

    def test_concluso_avviso_sopra_la_fascia(self):
        h = pagina_evento(CONCERTO, G, DOPO, {CONCERTO.slug: CONCERTO})
        self.assertLess(h.index("avviso-concluso"), h.index('<div class="cover'))

    def test_che_cos_e(self):
        ev = replace(CONCERTO, corpo="Un concerto di prova.")
        self.assertIn("<h2>Che cos'è</h2>", pagina_evento(ev, G, PRIMA, {ev.slug: ev}))


class PaginaEvento(unittest.TestCase):
    def setUp(self):
        self.html = pagina_evento(CONCERTO, G, PRIMA, {CONCERTO.slug: CONCERTO})

    def test_link_app_store_campagna_eventi(self):
        self.assertIn("ct=eventi&amp;", self.html)

    def test_head(self):
        self.assertIn('<link rel="canonical" href="https://arriva-to.it/eventi/concerto-di-prova-2026.html">', self.html)
        self.assertIn("<title>Come arrivare a Concerto di prova con i mezzi – arrivaTO</title>", self.html)
        self.assertIn('content="https://arriva-to.it/come-arrivare/og-allianz-stadium.jpg"', self.html)

    def test_jsonld_evento(self):
        ev = jsonld(self.html, "Event")
        self.assertEqual(ev["startDate"], "2026-12-15T21:00:00+01:00")
        self.assertEqual(ev["endDate"], "2026-12-15T23:30:00+01:00")
        self.assertEqual(ev["location"]["name"], "Allianz Stadium")
        self.assertEqual(ev["location"]["address"], "Corso Scirea 50")
        self.assertEqual(ev["location"]["geo"]["latitude"], 45.1)
        self.assertEqual(ev["eventStatus"], "https://schema.org/EventScheduled")
        self.assertEqual(ev["url"], "https://arriva-to.it/eventi/concerto-di-prova-2026.html")
        # Senza i campi facoltativi nella scheda: niente organizer, offers, performer.
        for campo in ("organizer", "offers", "performer"):
            self.assertNotIn(campo, ev)
        # L'immagine è sempre quella del luogo, nostra.
        self.assertEqual(ev["image"], ["https://arriva-to.it/come-arrivare/og-allianz-stadium.jpg"])

    def test_jsonld_campi_dalla_fonte_ufficiale(self):
        ev = evento(artista='"Gruppo di prova"', organizzatore='"Promoter di prova"',
                    organizzatore_url='"https://promoter.example.org/"', biglietti='"https://biglietti.example.org/concerto"')
        html = pagina_evento(ev, G, PRIMA, {ev.slug: ev})
        j = jsonld(html, "Event")
        self.assertEqual(j["performer"], {"@type": "MusicGroup", "name": "Gruppo di prova"})
        self.assertEqual(j["organizer"], {"@type": "Organization", "name": "Promoter di prova", "url": "https://promoter.example.org/"})
        self.assertEqual(j["offers"], {"@type": "Offer", "url": "https://biglietti.example.org/concerto"})
        # Quello che è nei dati strutturati si vede anche nella pagina.
        self.assertIn('Organizza: <a href="https://promoter.example.org/" rel="nofollow noopener">Promoter di prova</a>', html)
        self.assertIn('<a href="https://biglietti.example.org/concerto" rel="nofollow noopener">Biglietti</a>', html)

    def test_artista_fuori_dai_concerti(self):
        ev = evento(categoria='"sport"', artista='"Squadra di prova"')
        self.assertEqual(jsonld(pagina_evento(ev, G, PRIMA, {}), "Event")["performer"]["@type"], "PerformingGroup")

    def test_organizzatore_senza_sito(self):
        ev = evento(organizzatore='"Promoter di prova"')
        html = pagina_evento(ev, G, PRIMA, {})
        self.assertEqual(jsonld(html, "Event")["organizer"], {"@type": "Organization", "name": "Promoter di prova"})
        self.assertIn("Organizza: Promoter di prova", html)
        voci = jsonld(self.html, "BreadcrumbList")["itemListElement"]
        self.assertEqual([v["name"] for v in voci], ["arrivaTO", "Eventi", "Concerto di prova"])

    def test_jsonld_date_intere(self):
        ev = jsonld(pagina_evento(VILLAGGIO, G, PRIMA, {}), "Event")
        self.assertEqual((ev["startDate"], ev["endDate"]), ("2026-12-05", "2027-01-06"))

    def test_quando_stato_fonte(self):
        self.assertIn("martedì 15 dicembre 2026, 21:00–23:30", self.html)
        self.assertIn("Confermato", self.html)
        self.assertNotIn("Date anticipate dalla stampa", self.html)
        self.assertIn('<a href="https://example.org/concerto" rel="nofollow noopener">Fonte</a>', self.html)
        self.assertIn('<div class="cover cat-evento">', self.html)
        self.assertIn('<section class="riquadro-chiaro quando">', self.html)
        self.assertIn('href="/come-arrivare/allianz-stadium.html"', self.html)
        self.assertIn('<a href="/eventi/">Eventi</a>', self.html)

    def test_orari(self):
        self.assertIn("tutti i giorni 10–20", pagina_evento(VILLAGGIO, G, PRIMA, {}))

    def test_anticipato_dalla_stampa(self):
        h = pagina_evento(evento(stato='"anticipato dalla stampa"'), G, PRIMA, {})
        self.assertIn("Date anticipate dalla stampa: controllale prima di andare", h)

    def test_non_concluso_senza_avviso(self):
        self.assertNotIn('class="avviso-concluso"', self.html)

    def test_concluso(self):
        h = pagina_evento(CONCERTO, G, DOPO, {CONCERTO.slug: CONCERTO})
        avviso = re.search(r'<p class="avviso-concluso" role="status">(.*?)</p>', h, re.S).group(1)
        self.assertIn("Evento concluso.", avviso)
        self.assertIn('href="/come-arrivare/allianz-stadium.html"', avviso)
        self.assertNotIn("nuova edizione", avviso)
        self.assertEqual(jsonld(h, "Event")["eventStatus"], "https://schema.org/EventScheduled")

    def test_concluso_con_nuova_edizione(self):
        nuovo = evento("concerto-di-prova-2027", nome='"Concerto di prova 2027"', inizio="2027-12-15T21:00:00",
                       fine="2027-12-15T23:00:00", edizione_precedente='"concerto-di-prova-2026"')
        h = pagina_evento(CONCERTO, G, DOPO, {CONCERTO.slug: CONCERTO, nuovo.slug: nuovo})
        avviso = re.search(r'<p class="avviso-concluso" role="status">(.*?)</p>', h, re.S).group(1)
        self.assertIn("C'è la nuova edizione:", avviso)
        self.assertIn('<a href="/eventi/concerto-di-prova-2027.html">Concerto di prova 2027</a>', avviso)

    def test_effetti_mezzi(self):
        h = pagina_evento(evento(effetti_mezzi='"Il {72} fa una deviazione."'), G, PRIMA, {})
        card = re.search(r'<section class="riquadro-chiaro effetti".*?</section>', h, re.S).group(0)
        self.assertIn("Linee e deviazioni", card)
        self.assertIn('<span class="line">72</span>', card)
        self.assertNotIn('class="riquadro-chiaro effetti"', self.html)

    def test_luogo_e_racconto(self):
        self.assertIn('class="risposte"', self.html)  # le partenze stanno nella fascia
        self.assertIn('<li data-codice="2442">', self.html)
        self.assertIn('<section class="ritorno">', self.html)
        self.assertIn("Il racconto.", self.html)
        self.assertIn("<h2>Che cos'è</h2>", self.html)
        self.assertIn("Quando passa il prossimo 72?", self.html)
        self.assertIn("Dati GTT S.p.A. · Muoversi a Torino – 5T", self.html)
        self.assertNotIn("{72}", self.html)


class Calendario(unittest.TestCase):
    def setUp(self):
        self.html = pagina_calendario(TUTTI, G, PRIMA)

    def test_head(self):
        self.assertIn('<link rel="canonical" href="https://arriva-to.it/eventi/">', self.html)
        self.assertIn("<title>Eventi a Torino e come arrivarci con i mezzi – arrivaTO</title>", self.html)
        self.assertIn('content="Concerti, mercatini, sport e manifestazioni a Torino: date e linee GTT per arrivarci."', self.html)
        self.assertIn("<h1>Eventi a Torino</h1>", self.html)
        self.assertIn("Le date dei prossimi eventi e come arrivarci con bus, tram e metro.", self.html)
        voci = jsonld(self.html, "BreadcrumbList")["itemListElement"]
        self.assertEqual([v["name"] for v in voci], ["arrivaTO", "Eventi"])

    def test_raggruppato_per_mese(self):
        prossimi, _, passati = self.html.partition("<details")
        mesi = re.findall(r"<h2 id=\"[^\"]+\">([^<]+)</h2>", prossimi)
        self.assertEqual(mesi, ["Dicembre 2026", "Gennaio 2027"])
        dicembre, gennaio = prossimi.split("Gennaio 2027</h2>")
        self.assertLess(dicembre.index("/eventi/villaggio-di-prova-2026.html"), dicembre.index("/eventi/concerto-di-prova-2026.html"))
        self.assertIn("/eventi/concerto-di-gennaio-2027.html", gennaio)
        self.assertNotIn("corteo-di-prova-2026", prossimi)
        self.assertIn('<time datetime="2026-12-15">15 dic</time> <span class="sotto">Martedì</span>', dicembre)
        self.assertIn('<span class="line">72</span>', dicembre)
        self.assertNotIn('class="data-badge"', dicembre)

    def test_conclusi_nel_details(self):
        dettagli = re.search(r"<details class=\"conclusi\">(.*?)</details>", self.html, re.S).group(1)
        self.assertIn("<summary><h2>Eventi conclusi</h2></summary>", dettagli)
        self.assertNotIn('<h2 class="sr">', dettagli)
        self.assertLess(dettagli.index("<h2>Eventi conclusi</h2>"), dettagli.index("<h3>"))
        self.assertNotIn("card-luogo", self.html)
        self.assertIn("/eventi/corteo-di-prova-2026.html", dettagli)
        self.assertNotIn("concerto-di-prova-2026", dettagli)

    def test_in_corso(self):
        self.assertIn("In corso", self.html)

    def test_senza_conclusi_niente_details(self):
        self.assertNotIn("<details", pagina_calendario([CONCERTO], G, PRIMA))

    def test_senza_eventi(self):
        h = pagina_calendario([], G, PRIMA)
        self.assertIn("<h1>Eventi a Torino</h1>", h)
        self.assertNotIn("data-badge", h)
        self.assertNotIn("mesi-salto", h)
        self.assertIn("Per ora non ci sono eventi in calendario.", h)

    def test_quanti_e_salto(self):
        prossimi = self.html.partition("<details")[0]
        self.assertIn('<nav class="mesi-salto" aria-label="Mesi"><a href="#mese-2026-12">Dicembre 2026</a>'
                      ' <a href="#mese-2027-01">Gennaio 2027</a></nav>', prossimi)
        self.assertIn('<div class="mese-testa"><h2 id="mese-2027-01">Gennaio 2027</h2><p class="quanti">1 evento</p></div>', prossimi)
        self.assertNotIn("mesi-salto", pagina_calendario([CONCERTO], G, PRIMA))


class CalendarioAgenda(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests.test_agenda import eventi_veri
        cls.eventi, cls.gtfs = eventi_veri()

    def test_calendario_agenda(self):
        adesso = datetime(2026, 12, 1, 12, 0, tzinfo=ZoneInfo("Europe/Rome"))
        h = pagina_calendario(self.eventi, self.gtfs, adesso)
        self.assertIn('<div class="cover cover-indice">', h)
        self.assertIn('<nav class="mesi-salto" aria-label="Mesi">', h)
        self.assertIn('<ul class="agenda-mese">', h)
        self.assertIn("Ogni data ha la sua pagina:", h)
        self.assertNotIn('class="data-badge"', h.split('<details class="conclusi">')[0])

    def test_riga_cremonini(self):
        adesso = datetime(2026, 12, 1, 12, 0, tzinfo=ZoneInfo("Europe/Rome"))
        h = pagina_calendario(self.eventi, self.gtfs, adesso)
        self.assertIn('<p class="quando"><time datetime="2026-12-09">9, 10, 12 dic</time> <span class="sotto">3 date</span></p>', h)
        self.assertIn('<h3><a href="/eventi/cesare-cremonini-inalpi-arena-09-dicembre-2026.html">Cesare Cremonini</a></h3>', h)
        self.assertIn('<p class="dove">Concerti · Inalpi Arena</p>', h)
        self.assertIn('<p class="date">Ogni data ha la sua pagina: '
                      '<a href="/eventi/cesare-cremonini-inalpi-arena-09-dicembre-2026.html">mer 9</a> '
                      '<a href="/eventi/cesare-cremonini-inalpi-arena-10-dicembre-2026.html">gio 10</a> '
                      '<a href="/eventi/cesare-cremonini-inalpi-arena-12-dicembre-2026.html">sab 12</a></p>', h)



def evento_posto(**campi):
    return carica_evento(scheda(luogo='"piazza-di-prova"', **campi), "festa-in-piazza-2026.md", GP, {"piazza-di-prova": P})


class PaginaEventoSuPosto(unittest.TestCase):
    def setUp(self):
        self.ev = evento_posto()
        self.html = pagina_evento(self.ev, GP, PRIMA, {self.ev.slug: self.ev})

    def test_riquadri(self):
        self.assertIn('<span class="k">Linee</span><span class="v"><span class="line">4</span> <span class="line">15</span> <span class="line">56</span></span>', self.html)
        self.assertIn('<span class="k">Fermata più vicina</span><span class="v">Piazza di prova <span class="code">501</span></span>', self.html)
        self.assertIn("<span class=\"k\">Distanza</span><span class=\"v\">circa 100 m in linea d&#x27;aria</span>", self.html)
        self.assertIn('<span class="k">Indirizzo</span><span class="v">Piazza di prova 1, Torino</span>', self.html)
        self.assertNotIn("Da Porta Susa", self.html)

    def test_fermate_vicine_senza_percorsi(self):
        self.assertIn('<h2 id="arrivare-h">Le fermate vicine a Piazza di prova</h2>', self.html)
        self.assertEqual(self.html.count('<li data-codice="'), 3)
        self.assertIn('<span class="dist">circa 400 m</span>', self.html)
        self.assertIn("verso Falchera", self.html)
        self.assertIn("Per il percorso da dove sei, apri arrivaTO", self.html)
        self.assertIn("<p>Prima di partire guarda gli avvisi GTT in arrivaTO: deviazioni e scioperi cambiano le linee.</p>", self.html)
        self.assertIn("<p class=\"meta\">Fermate GTT entro 400 m da Piazza di prova 1, Torino. Distanze in linea d'aria: a piedi il percorso può essere un po' più lungo.</p>", self.html)
        self.assertNotIn("dalle fermate GTT", self.html)
        for assente in ("Da dove parti", "Il ritorno", "/come-arrivare/piazza-di-prova.html"):
            self.assertNotIn(assente, self.html)

    def test_jsonld_e_immagine(self):
        ld = jsonld(self.html, "Event")
        self.assertEqual(ld["location"], {"@type": "Place", "name": "Piazza di prova", "address": "Piazza di prova 1, Torino",
                                          "geo": {"@type": "GeoCoordinates", "latitude": 45.0, "longitude": 7.6}})
        self.assertEqual(ld["image"], ["https://arriva-to.it/come-arrivare/og-index.jpg"])
        self.assertIn('content="https://arriva-to.it/come-arrivare/og-index.jpg"', self.html)

    def test_invito_con_la_prima_linea(self):
        self.assertIn("Quando passa il prossimo 4?", self.html)

    def test_concluso_senza_link_alla_guida(self):
        html = pagina_evento(self.ev, GP, DOPO, {self.ev.slug: self.ev})
        self.assertIn("Evento concluso.", html)
        self.assertNotIn("Per tornarci", html)

    def test_al_massimo_quattro_linee_nel_riquadro(self):
        ev = replace(self.ev, luogo=replace(P, linee=["4", "15", "56", "11", "13"]))
        html = pagina_evento(ev, GP, PRIMA, {ev.slug: ev})
        k = html.index('<span class="k">Linee</span>')
        riquadro = html[k:html.index("</span></span>", k)]
        self.assertEqual(riquadro.count('<span class="line">'), 4)
        self.assertNotIn(">13<", riquadro)

    def test_og_alt_del_posto(self):
        self.assertIn('<meta property="og:image:alt" content="arrivaTO: le fermate di bus, tram e metro vicine all&#x27;evento.">', self.html)

    def test_card_tre_linee(self):
        card = card_evento(self.ev, PRIMA)
        self.assertIn("Concerti · Piazza di prova", card)
        self.assertEqual(card.count('<span class="line">'), 3)


class PaginaEventoSuLuogoInvariata(unittest.TestCase):
    def test_tag_con_link_e_partenze(self):
        html = pagina_evento(CONCERTO, G, PRIMA, {CONCERTO.slug: CONCERTO})
        self.assertIn('<a class="sep" href="/come-arrivare/allianz-stadium.html">', html)
        self.assertIn('class="risposte"', html)
        self.assertIn('<article class="risposta">', html)


if __name__ == "__main__":
    unittest.main()
