import unittest
from dataclasses import replace
from datetime import date, datetime
from zoneinfo import ZoneInfo
from motore.apertura import carica_apertura
from motore.aperture_pagine import (giorno, in_elenco, pagina_apertura, pagina_elenco_aperture, riga_data)
from tests.test_apertura import A, SCHEDA_APERTURA
from tests.test_pagine import jsonld
from tests.test_posto import GP

R = ZoneInfo("Europe/Rome")
ADESSO = datetime(2026, 12, 7, 9, 0, tzinfo=R)
OGGI = date(2026, 12, 7)


def apertura(slug, **campi):
    return carica_apertura(SCHEDA_APERTURA(**campi), f"schede/aperture/{slug}.md", GP)


class Date(unittest.TestCase):
    def test_giorno_e_riga(self):
        self.assertEqual(giorno(date(2026, 12, 1)), "1° dicembre 2026")
        self.assertEqual(giorno(date(2026, 12, 20)), "20 dicembre 2026")
        self.assertEqual(riga_data(A, OGGI), "Aperto dal 1° dicembre 2026")
        self.assertEqual(riga_data(replace(A, apertura=date(2026, 12, 20)), OGGI), "Apre il 20 dicembre 2026")
        self.assertEqual(riga_data(replace(A, apertura=OGGI), OGGI), "Aperto dal 7 dicembre 2026")

    def test_in_elenco(self):
        futura = replace(A, slug="b", apertura=date(2026, 12, 20))
        futura_prima = replace(A, slug="c", apertura=date(2026, 12, 10))
        recente = replace(A, slug="d", apertura=date(2026, 11, 30))
        limite = replace(A, slug="e", apertura=date(2026, 9, 8))   # 90 giorni esatti: dentro
        vecchia = replace(A, slug="f", apertura=date(2026, 9, 7))  # 91 giorni: fuori
        arrivo, recenti = in_elenco([futura, A, vecchia, recente, futura_prima, limite], OGGI)
        self.assertEqual([x.slug for x in arrivo], ["c", "b"])
        self.assertEqual([x.slug for x in recenti], ["caffe-di-prova", "d", "e"])


class PaginaApertura(unittest.TestCase):
    def setUp(self):
        self.html = pagina_apertura(A, GP, ADESSO)

    def test_testa_e_copertina(self):
        self.assertIn('<link rel="canonical" href="https://arriva-to.it/aperture/caffe-di-prova.html">', self.html)
        self.assertIn("<title>Come arrivare a Caffè di prova con i mezzi – arrivaTO</title>", self.html)
        self.assertIn("<h1>Come arrivare a Caffè di prova con i mezzi</h1>", self.html)
        self.assertIn('<time datetime="2026-12-01">Aperto dal 1° dicembre 2026</time>', self.html)
        self.assertIn("<span>Bar e caffè</span>", self.html)
        self.assertIn('<a href="https://caffe-di-prova.example/" rel="noopener">Sito del locale</a>', self.html)
        self.assertIn('content="https://arriva-to.it/come-arrivare/og-index.jpg"', self.html)

    def test_riquadri_descrizione_fermate(self):
        self.assertIn('<span class="k">Fermata più vicina</span>', self.html)
        self.assertIn("Caffetteria con colazioni e pranzi veloci.", self.html)
        self.assertIn("Le fermate vicine a Caffè di prova", self.html)
        self.assertIn("Prima di partire guarda gli avvisi GTT in arrivaTO", self.html)
        self.assertIn("Quando passa il prossimo 4?", self.html)
        for assente in ("Da dove parti", "Il ritorno"):
            self.assertNotIn(assente, self.html)

    def test_senza_sito(self):
        html = pagina_apertura(replace(A, sito=None), GP, ADESSO)
        self.assertNotIn("Sito del locale", html)
        self.assertNotIn('"url": "https://caffe', html)

    def test_dati_strutturati(self):
        tipi = {"ristoranti": "Restaurant", "bar-e-caffe": "CafeOrCoffeeShop", "locali-serali": "BarOrPub",
                "pasticcerie-e-gelaterie": "FoodEstablishment"}
        for categoria, tipo in tipi.items():
            html = pagina_apertura(replace(A, categoria=categoria), GP, ADESSO)
            ld = jsonld(html, tipo)
            self.assertEqual(ld["name"], "Caffè di prova")
            self.assertEqual(ld["address"], "Piazza di prova 1, Torino")
            self.assertEqual(ld["geo"], {"@type": "GeoCoordinates", "latitude": 45.0, "longitude": 7.6})
            for vietato in ("openingHours", "priceRange", "aggregateRating", "review"):
                self.assertNotIn(vietato, ld)
        self.assertEqual(jsonld(self.html, "CafeOrCoffeeShop")["url"], "https://caffe-di-prova.example/")
        self.assertIsNotNone(jsonld(self.html, "BreadcrumbList"))


class Elenco(unittest.TestCase):
    def test_sezioni_e_card(self):
        futura = replace(A, slug="nuovo-bar", nome="Nuovo bar", apertura=date(2026, 12, 20))
        vecchia = replace(A, slug="vecchio", nome="Vecchio", apertura=date(2026, 8, 1))
        html = pagina_elenco_aperture([A, futura, vecchia], GP, ADESSO)
        self.assertIn('<link rel="canonical" href="https://arriva-to.it/aperture/">', html)
        self.assertIn("<h1>Nuove aperture a Torino</h1>", html)
        self.assertLess(html.index("In arrivo"), html.index("Aperti da poco"))
        self.assertIn('<a href="/aperture/nuovo-bar.html">Nuovo bar</a>', html)
        self.assertIn('<a href="/aperture/caffe-di-prova.html">Caffè di prova</a>', html)
        self.assertNotIn("/aperture/vecchio.html", html)
        self.assertIn("Apre il 20 dicembre 2026", html)
        self.assertIn("Hai aperto da poco o vuoi correggere una scheda?", html)
        card = html[html.index('<a href="/aperture/caffe-di-prova.html">'):]
        card = card[:card.index("</li>")]
        self.assertEqual(card.count('<span class="line">'), 3)

    def test_vuoto(self):
        html = pagina_elenco_aperture([], GP, ADESSO)
        self.assertIn("Per ora non ci sono aperture recenti.", html)
        self.assertNotIn("In arrivo", html)
        self.assertIn('<a href="/come-arrivare/">', html)
