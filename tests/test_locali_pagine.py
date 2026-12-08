import unittest
from dataclasses import replace
from datetime import date, datetime
from zoneinfo import ZoneInfo
from motore.locale import carica_locale
from motore.locali_pagine import (giorno, mesi_in_elenco, nome_mese, pagina_locale, pagina_elenco_locali, riga_data)
from tests.test_locale import L0, SCHEDA_LOCALE
from tests.test_pagine import jsonld
from tests.test_posto import GP

R = ZoneInfo("Europe/Rome")
ADESSO = datetime(2026, 12, 7, 9, 0, tzinfo=R)
OGGI = date(2026, 12, 7)


def locale(slug, **campi):
    return carica_locale(SCHEDA_LOCALE(**{"apertura": "2026-12-01", **campi}), f"schede/locali/{slug}.md", GP)


class Mesi(unittest.TestCase):
    def test_giorno(self):
        self.assertEqual(giorno(date(2026, 12, 1)), "1° dicembre 2026")
        self.assertEqual(giorno(date(2026, 12, 20)), "20 dicembre 2026")

    def test_nome_mese_e_riga(self):
        self.assertEqual(nome_mese((2026, 12)), "dicembre 2026")
        self.assertIsNone(riga_data(L0, OGGI))
        self.assertEqual(riga_data(replace(L0, apertura=date(2026, 12, 1)), OGGI), "Aperto dal 1° dicembre 2026")
        self.assertEqual(riga_data(replace(L0, apertura=date(2026, 12, 20)), OGGI), "Apre il 20 dicembre 2026")

    def test_mesi_in_elenco(self):
        b = replace(L0, slug="b", nome="Bar Zeta", mese=(2026, 12))
        a = replace(L0, slug="a", nome="Alfa", mese=(2026, 12))
        nov = replace(L0, slug="n", mese=(2026, 11))
        ott = replace(L0, slug="o", mese=(2026, 10))
        set_ = replace(L0, slug="s", mese=(2026, 9))
        mesi = mesi_in_elenco([b, nov, set_, a, ott], OGGI)
        self.assertEqual([m for m, _ in mesi], [(2026, 12), (2026, 11), (2026, 10)])
        self.assertEqual([l.slug for l in mesi[0][1]], ["a", "b"])
        # a gennaio restano dicembre e novembre dell'anno prima
        self.assertEqual([m for m, _ in mesi_in_elenco([b, nov, ott], date(2027, 1, 3))], [(2026, 12), (2026, 11)])
        self.assertEqual(mesi_in_elenco([ott], date(2027, 1, 1)), [])


class PaginaLocale(unittest.TestCase):
    def setUp(self):
        self.html = pagina_locale(L0, GP, ADESSO)

    def test_link_app_store_campagna_locali(self):
        self.assertIn("ct=locali&amp;", self.html)

    def test_testa_e_copertina(self):
        h = self.html
        self.assertIn('<link rel="canonical" href="https://arriva-to.it/locali/caffe-di-prova.html">', h)
        self.assertIn("<title>Come arrivare a Caffè di prova con i mezzi – arrivaTO</title>", h)
        self.assertIn("<h1>Come arrivare a Caffè di prova con i mezzi</h1>", h)
        self.assertIn("<span>Bar e caffè</span>", h)
        self.assertIn('content="https://arriva-to.it/come-arrivare/og-index.jpg"', h)

    def test_contenuti(self):
        h = self.html
        self.assertIn("Il caffè del mese · dicembre 2026", h)
        self.assertIn("Locali del mese", h)  # briciole
        self.assertIn('Ne parlano: <a href="https://uno.example/a" rel="nofollow noopener">Testata uno</a> (2 dicembre 2026), '
                      '<a href="https://due.example/b" rel="nofollow noopener">Testata due</a> (20 novembre 2026)', h)
        self.assertNotIn("Aperto dal", h)
        self.assertIn("Aperto dal 1° dicembre 2026", pagina_locale(replace(L0, apertura=date(2026, 12, 1)), GP, ADESSO))
        self.assertIn('href="https://caffe-di-prova.example/" rel="nofollow noopener">Sito del locale', h)
        self.assertNotIn("Sito del locale", pagina_locale(replace(L0, sito=None), GP, ADESSO))
        self.assertNotIn(">Fonte<", h)
        self.assertIn('<a href="/locali/#come-li-scegliamo">Come li scegliamo</a>', h)

    def test_riquadri_descrizione_fermate(self):
        self.assertIn('<span class="k">Fermata più vicina</span>', self.html)
        self.assertIn("Caffetteria con colazioni e pranzi veloci.", self.html)
        self.assertIn("Le fermate vicine a Caffè di prova", self.html)
        self.assertIn("Prima di partire guarda gli avvisi GTT in arrivaTO", self.html)
        self.assertIn("Quando passa il prossimo 4?", self.html)
        for assente in ("Da dove parti", "Il ritorno"):
            self.assertNotIn(assente, self.html)

    def test_jsonld(self):
        tipi = {"ristoranti": "Restaurant", "bar-e-caffe": "CafeOrCoffeeShop", "locali-serali": "BarOrPub",
                "pasticcerie-e-gelaterie": "FoodEstablishment"}
        for categoria, tipo in tipi.items():
            html = pagina_locale(replace(L0, categoria=categoria), GP, ADESSO)
            ld = jsonld(html, tipo)
            self.assertEqual(ld["name"], "Caffè di prova")
            self.assertEqual(ld["address"], "Piazza di prova 1, Torino")
            self.assertEqual(ld["geo"], {"@type": "GeoCoordinates", "latitude": 45.0, "longitude": 7.6})
            for vietato in ("openingHours", "priceRange", "aggregateRating", "review"):
                self.assertNotIn(vietato, ld)
        self.assertEqual(jsonld(self.html, "CafeOrCoffeeShop")["url"], "https://caffe-di-prova.example/")
        senza = pagina_locale(replace(L0, sito=None), GP, ADESSO)
        self.assertNotIn("url", jsonld(senza, "CafeOrCoffeeShop"))
        bc = jsonld(self.html, "BreadcrumbList")
        self.assertEqual(bc["itemListElement"][1]["name"], "Locali del mese")
        self.assertEqual(bc["itemListElement"][1]["item"], "https://arriva-to.it/locali/")


class Elenco(unittest.TestCase):
    def test_elenco(self):
        h = pagina_elenco_locali([L0, replace(L0, slug="n", nome="Novembrino", mese=(2026, 11))], GP, ADESSO)
        self.assertIn('<link rel="canonical" href="https://arriva-to.it/locali/">', h)
        self.assertIn("<h1>Locali di cui si parla a Torino</h1>", h)
        self.assertIn("Come li scegliamo", h)
        self.assertIn("Segnaliamo un locale quando ne parlano almeno due testate o profili che raccontano il cibo a Torino. Non li abbiamo provati, nessuno paga per esserci e i post sponsorizzati non contano.", h)
        self.assertLess(h.index(">Dicembre 2026<"), h.index(">Novembre 2026<"))
        self.assertIn("Ne parlano: Testata uno, Testata due", h)
        self.assertIn("Il caffè del mese", h)
        self.assertIn('<a href="/locali/caffe-di-prova.html">Caffè di prova</a>', h)
        self.assertIn("Conosci un locale di cui si parla o vuoi correggere una scheda?", h)
        card = h[h.index('<a href="/locali/caffe-di-prova.html">'):]
        self.assertEqual(card[:card.index("</li>")].count('<span class="line">'), 3)

    def test_vuoto(self):
        h = pagina_elenco_locali([replace(L0, mese=(2026, 8))], GP, ADESSO)
        self.assertIn("Per ora non ci sono segnalazioni.", h)
        self.assertNotIn("Caffè di prova", h.split("<footer")[0])
        self.assertIn('<a href="/come-arrivare/">', h)
