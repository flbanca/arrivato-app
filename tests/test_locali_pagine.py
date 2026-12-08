import unittest
from dataclasses import replace
from datetime import date, datetime
from zoneinfo import ZoneInfo
from motore.locale import InfoLocale, Orario, carica_locale
from motore.locali_pagine import (ELENCO_LEDE, giorno_con_articolo, _jsonld_locale, giorno, mesi_in_elenco, nome_mese, pagina_locale, pagina_elenco_locali,
                                  riga_data)
from tests.test_locale import L0, SCHEDA_LOCALE
from tests.test_pagine import jsonld
from tests.test_posto import GP

R = ZoneInfo("Europe/Rome")
ADESSO = datetime(2026, 12, 7, 9, 0, tzinfo=R)
OGGI = date(2026, 12, 7)


def locale(slug, **campi):
    return carica_locale(SCHEDA_LOCALE(**{"apertura": "2026-12-01", **campi}), f"schede/locali/{slug}.md", GP)


class Mesi(unittest.TestCase):
    def test_giorno_con_articolo(self):
        self.assertEqual(giorno_con_articolo(date(2026, 12, 8)), "l'8 dicembre 2026")
        self.assertEqual(giorno_con_articolo(date(2026, 12, 11)), "l'11 dicembre 2026")
        self.assertEqual(giorno_con_articolo(date(2026, 12, 1)), "il 1° dicembre 2026")
        self.assertEqual(giorno_con_articolo(date(2026, 12, 5)), "il 5 dicembre 2026")
        self.assertEqual(giorno_con_articolo(date(2026, 12, 18)), "il 18 dicembre 2026")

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
        self.assertIn("<h1>Caffè di prova</h1>", h)
        self.assertIn('<p class="sottotitolo">Bar e caffè · Piazza di prova 1, Torino</p>', h)
        self.assertIn('<p class="etichetta-mese">Il caffè del mese · dicembre 2026</p>', h)
        self.assertIn('content="https://arriva-to.it/come-arrivare/og-index.jpg"', h)

    def test_contenuti(self):
        h = self.html
        self.assertIn("Locali del mese", h)  # briciole
        self.assertIn('<li><a href="https://uno.example/a" rel="nofollow noopener">Testata uno</a> <span class="data">2 dicembre 2026</span></li>', h)
        self.assertIn('<li><a href="https://due.example/b" rel="nofollow noopener">Testata due</a> <span class="data">20 novembre 2026</span></li>', h)
        self.assertNotIn("Aperto dal", h)
        self.assertIn("<dt>Aperto dal</dt><dd>1° dicembre 2026</dd>", pagina_locale(replace(L0, apertura=date(2026, 12, 1)), GP, ADESSO))
        self.assertIn("<dt>Apre il</dt><dd>20 dicembre 2026</dd>", pagina_locale(replace(L0, apertura=date(2026, 12, 20)), GP, ADESSO))
        self.assertIn('<dt>Sito</dt><dd><a href="https://caffe-di-prova.example/" rel="nofollow noopener">caffe-di-prova.example</a></dd>', h)
        self.assertNotIn("<dt>Sito</dt>", pagina_locale(replace(L0, sito=None), GP, ADESSO))
        self.assertNotIn(">Fonte<", h)
        self.assertIn('<a href="/locali/#come-li-scegliamo">Come li scegliamo</a>', h)

    def test_riquadri_descrizione_fermate(self):
        self.assertIn("La fermata più vicina è <strong>Piazza di prova</strong>, a circa", self.html)
        self.assertIn("Caffetteria con colazioni e pranzi veloci.", self.html)
        self.assertIn('<h2 id="arrivare-h">Le fermate vicine</h2>', self.html)
        self.assertIn("Prima di partire guarda gli avvisi GTT in arrivaTO", self.html)
        self.assertIn("Quando passa il prossimo 4?", self.html)
        for assente in ("Da dove parti", "Il ritorno", 'class="facts"', "card racconto"):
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


class PaginaLocaleInfo(unittest.TestCase):
    def setUp(self):
        self.locale = L0
        self.gtfs = GP
        self.adesso = datetime(2026, 12, 8, 12, 0, tzinfo=ZoneInfo("Europe/Rome"))

    def test_pagina_locale_info_complete(self):
        info = InfoLocale(prenotazione="online e telefono", telefono="+393348244232",
                          menu_url="https://example.it/menu.pdf", pagamenti=("contanti", "carte", "Apple Pay"),
                          instagram="smelt.torino", servizi=("Accessibile", "Da asporto"), fonte_info="sito")
        l = replace(self.locale, sito="https://smelttorino.eatbu.com", info=info)
        h = pagina_locale(l, self.gtfs, self.adesso)
        self.assertIn(f"<h1>{l.nome}</h1>", h)
        self.assertIn("<title>Come arrivare a", h)  # il title non cambia
        self.assertIn('<a href="tel:+393348244232">334&nbsp;824&nbsp;4232</a>', h)
        self.assertIn("Online dal sito del locale, oppure al telefono", h)
        self.assertIn('href="https://www.instagram.com/smelt.torino/" rel="nofollow noopener">@smelt.torino</a>', h)
        self.assertIn('rel="nofollow noopener">smelttorino.eatbu.com</a>', h)
        self.assertIn("<dt>Pagamenti</dt><dd>contanti, carte, Apple Pay</dd>", h)
        self.assertIn("Gli orari non sono pubblicati: chiedili quando prenoti.", h)
        self.assertIn("Abbiamo controllato queste informazioni sul sito del locale il", h)
        self.assertNotIn("<dt>Orari</dt>", h)
        self.assertNotIn("<dt>Prezzo</dt>", h)

    def test_pagina_locale_orari(self):
        info = InfoLocale(orario=(Orario("mar-sab", "19:00", "23:30"),), chiuso="domenica e lunedì", fonte_info="instagram")
        h = pagina_locale(replace(self.locale, info=info), self.gtfs, self.adesso)
        self.assertIn("<dt>Orari</dt>", h)
        self.assertIn("da martedì a sabato, 19:00–23:30", h)
        self.assertIn("<dt>Chiuso</dt><dd>domenica e lunedì</dd>", h)
        self.assertIn("sul profilo Instagram del locale", h)
        self.assertNotIn("chiedili quando prenoti", h)

    def test_pagina_locale_senza_info(self):
        l = replace(self.locale, sito=None, info=InfoLocale(), apertura=date(2026, 11, 18))
        h = pagina_locale(l, self.gtfs, self.adesso)
        self.assertIn("<dt>Aperto dal</dt><dd>18 novembre 2026</dd>", h)
        self.assertIn("Il locale non ha ancora un sito con orari e prenotazioni. Quando li pubblica, li aggiungiamo qui.", h)
        self.assertIn("Ultimo controllo il ", h)

    def test_info_mancano_solo_senza_sito(self):
        l = replace(self.locale, sito="https://x.example/", info=InfoLocale(), ultimo_controllo=date(2026, 12, 8))
        h = pagina_locale(l, self.gtfs, self.adesso)
        self.assertNotIn("non ha ancora un sito", h)
        self.assertIn("<dt>Sito</dt>", h)
        self.assertIn("Ultimo controllo l'<time datetime=\"2026-12-08\">8 dicembre 2026</time>.", h)

    def test_sito_instagram_diventa_riga_instagram(self):
        l = replace(self.locale, sito="https://www.instagram.com/smelt.torino/", info=InfoLocale())
        h = pagina_locale(l, self.gtfs, self.adesso)
        self.assertIn("<dt>Instagram</dt>", h)
        self.assertIn(">@smelt.torino</a>", h)
        self.assertNotIn("<dt>Sito</dt>", h)
        l2 = replace(l, info=InfoLocale(instagram="smelt.torino", telefono="+393348244232", fonte_info="sito"))
        self.assertEqual(pagina_locale(l2, self.gtfs, self.adesso).count("<dt>Instagram</dt>"), 1)

    def test_online_senza_sito_ne_link(self):
        l = replace(self.locale, sito=None, info=InfoLocale(prenotazione="online e telefono", telefono="+393348244232", fonte_info="instagram"))
        h = pagina_locale(l, self.gtfs, self.adesso)
        self.assertIn("<dd>Online, oppure al telefono", h)
        self.assertNotIn("dal sito del locale", h)

    def test_catene_con_spazi(self):
        h = pagina_locale(self.locale, self.gtfs, self.adesso)
        self.assertIn('<span class="line">4</span> <span class="line">15</span>', h)
        self.assertIn('</span> <span class="distanza">', h)

    def test_prenotazione_varianti(self):
        tel = '<a href="tel:+393348244232">334&nbsp;824&nbsp;4232</a>'
        casi = {
            InfoLocale(prenotazione="online", fonte_info="sito"): "<dd>Online dal sito del locale.</dd>",
            InfoLocale(prenotazione="online", prenota_url="https://prenota.example/x", fonte_info="prenotazione"):
                '<dd><a href="https://prenota.example/x" rel="nofollow noopener">Online</a>.</dd>',
            InfoLocale(prenotazione="telefono", telefono="+393348244232", fonte_info="sito"): f"<dd>Al telefono {tel}.</dd>",
            InfoLocale(prenotazione="non serve", fonte_info="sito"): "<dd>Non serve prenotare.</dd>",
            InfoLocale(telefono="+393348244232", fonte_info="sito"): f"<dt>Telefono</dt><dd>{tel}</dd>",
        }
        for info, atteso in casi.items():
            self.assertIn(atteso, pagina_locale(replace(self.locale, info=info), self.gtfs, self.adesso))
        h = pagina_locale(replace(self.locale, info=InfoLocale(prenotazione="non serve", fonte_info="sito")), self.gtfs, self.adesso)
        self.assertNotIn("chiedili quando prenoti", h)

    def test_fermate_fisarmonica(self):
        h = pagina_locale(self.locale, self.gtfs, self.adesso)
        self.assertEqual(h.count('<details class="fermata" open>'), 1)  # la più vicina è aperta
        self.assertIn('<span class="distanza">circa ', h)

    def test_jsonld_locale(self):
        info = InfoLocale(orario=(Orario("mar-sab", "19:00", "23:30"),), prenotazione="online", telefono="+393348244232",
                          menu_url="https://example.it/menu.pdf", pagamenti=("contanti",), instagram="smelt.torino",
                          prezzo="da 4 a 18 euro", fonte_info="sito")
        d = _jsonld_locale(replace(self.locale, info=info))
        self.assertEqual(d["telephone"], "+393348244232")
        self.assertTrue(d["acceptsReservations"])
        self.assertEqual(d["menu"], "https://example.it/menu.pdf")
        self.assertEqual(d["priceRange"], "da 4 a 18 euro")
        self.assertEqual(d["paymentAccepted"], "contanti")
        self.assertEqual(d["sameAs"], ["https://www.instagram.com/smelt.torino/"])
        self.assertEqual(d["openingHoursSpecification"], [{"@type": "OpeningHoursSpecification",
            "dayOfWeek": ["Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"], "opens": "19:00", "closes": "23:30"}])
        self.assertNotIn("telephone", _jsonld_locale(replace(self.locale, info=InfoLocale())))
        self.assertFalse(_jsonld_locale(replace(self.locale, info=InfoLocale(prenotazione="non serve", fonte_info="sito")))["acceptsReservations"])
        giorni = _jsonld_locale(replace(self.locale, info=InfoLocale(orario=(Orario("lun,mer-ven", "12:00", "15:00"),), fonte_info="sito")))
        self.assertEqual(giorni["openingHoursSpecification"][0]["dayOfWeek"], ["Monday", "Wednesday", "Thursday", "Friday"])


class Elenco(unittest.TestCase):
    def setUp(self):
        self.locale = L0
        self.gtfs = GP
        self.adesso = datetime(2026, 12, 8, 12, 0, tzinfo=ZoneInfo("Europe/Rome"))

    def test_elenco_nuovo(self):
        h = pagina_elenco_locali([self.locale], self.gtfs, self.adesso)
        self.assertIn('<div class="cover cover-indice">', h)
        self.assertIn('<p class="quanti">1 locale</p>', h)
        self.assertIn('<ul class="locali-griglia">', h)
        self.assertIn('<h2 id="come-li-scegliamo">Come li scegliamo</h2>', h)
        self.assertLess(h.index('class="locali-griglia"'), h.index('id="come-li-scegliamo"'))
        self.assertIn(ELENCO_LEDE, h)

    def test_card_nuova(self):
        h = pagina_elenco_locali([self.locale, replace(L0, slug="b", nome="Bar Beta")], self.gtfs, self.adesso)
        self.assertIn('<p class="quanti">2 locali</p>', h)
        self.assertIn('<div class="mese-testa"><h2 id="mese-2026-12">Dicembre 2026</h2>', h)
        self.assertIn('<p class="etichetta">Il caffè del mese</p>', h)
        self.assertIn('<p class="dove">Bar e caffè · Piazza di prova 1, Torino</p>', h)
        self.assertIn('<p class="fonti">Ne parlano: Testata uno, Testata due</p>', h)
        self.assertIn('<p class="segnala">Conosci un locale', h)
        self.assertNotIn("card-evento", h)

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
