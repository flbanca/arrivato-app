import re
import unittest
from datetime import datetime
from zoneinfo import ZoneInfo
from motore.evento import carica_evento
from motore.eventi_pagine import pagina_evento
from tests.test_evento import scheda, LUOGHI
from tests.test_pagine import G, jsonld

R = ZoneInfo("Europe/Rome")
PRIMA = datetime(2026, 12, 10, 5, 0, tzinfo=R)
DOPO = datetime(2026, 12, 16, 9, 0, tzinfo=R)


def evento(slug="concerto-di-prova-2026", **campi):
    return carica_evento(scheda(**campi), f"{slug}.md", G, LUOGHI)


CONCERTO = evento()
VILLAGGIO = evento("villaggio-di-prova-2026", nome='"Villaggio di prova"', categoria='"mercatini-e-feste"',
                   inizio="2026-12-05", fine="2027-01-06", orari='"tutti i giorni 10–20"')


class PaginaEvento(unittest.TestCase):
    def setUp(self):
        self.html = pagina_evento(CONCERTO, G, PRIMA, {CONCERTO.slug: CONCERTO})

    def test_head(self):
        self.assertIn('<link rel="canonical" href="https://arrivato.flbanca.it/eventi/concerto-di-prova-2026.html">', self.html)
        self.assertIn("<title>Come arrivare a Concerto di prova con i mezzi – arrivaTO</title>", self.html)
        self.assertIn('content="https://arrivato.flbanca.it/come-arrivare/og-allianz-stadium.jpg"', self.html)

    def test_jsonld_evento(self):
        ev = jsonld(self.html, "Event")
        self.assertEqual(ev["startDate"], "2026-12-15T21:00:00+01:00")
        self.assertEqual(ev["endDate"], "2026-12-15T23:30:00+01:00")
        self.assertEqual(ev["location"]["name"], "Allianz Stadium")
        self.assertEqual(ev["location"]["address"], "Corso Scirea 50")
        self.assertEqual(ev["location"]["geo"]["latitude"], 45.1)
        self.assertEqual(ev["eventStatus"], "https://schema.org/EventScheduled")
        self.assertEqual(ev["url"], "https://arrivato.flbanca.it/eventi/concerto-di-prova-2026.html")
        for campo in ("organizer", "offers", "performer"):
            self.assertNotIn(campo, ev)
        voci = jsonld(self.html, "BreadcrumbList")["itemListElement"]
        self.assertEqual([v["name"] for v in voci], ["arrivaTO", "Eventi", "Concerto di prova"])

    def test_jsonld_date_intere(self):
        ev = jsonld(pagina_evento(VILLAGGIO, G, PRIMA, {}), "Event")
        self.assertEqual((ev["startDate"], ev["endDate"]), ("2026-12-05", "2027-01-06"))

    def test_quando_stato_fonte(self):
        self.assertIn("martedì 15 dicembre 2026, 21:00–23:30", self.html)
        self.assertIn("Confermato", self.html)
        self.assertNotIn("Date anticipate dalla stampa", self.html)
        self.assertIn('<a href="https://example.org/concerto" rel="noopener">Fonte</a>', self.html)
        self.assertIn('<header class="cover cat-evento">', self.html)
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
        card = re.search(r'<section class="card effetti".*?</section>', h, re.S).group(0)
        self.assertIn("Linee e deviazioni", card)
        self.assertIn('<span class="line">72</span>', card)
        self.assertNotIn('class="card effetti"', self.html)

    def test_luogo_e_racconto(self):
        self.assertIn('<section class="facts" aria-label="In breve">', self.html)
        self.assertIn("Come arrivare all&#x27;Allianz Stadium</h2>", self.html)  # dal h1 della guida: preposizione giusta
        self.assertIn('<ol class="timeline">', self.html)
        self.assertIn('<li data-codice="2442">', self.html)
        self.assertIn("<h2>Il ritorno</h2>", self.html)
        self.assertIn("Il racconto.", self.html)
        self.assertIn("Quando passa il prossimo 72?", self.html)
        self.assertIn("Dati GTT S.p.A. · Muoversi a Torino – 5T", self.html)
        self.assertNotIn("{72}", self.html)


if __name__ == "__main__":
    unittest.main()
