import unittest
from datetime import date, datetime
from motore.tempo import ROME
from motore.errori import SchedaError
from motore.gtfs import Gtfs
from motore.indici import sitemap, aggiorna_llms
from motore.archivio import pagina_archivio
from tests.test_pagine import L, G

class Indici(unittest.TestCase):
    def test_sitemap(self):
        xml = sitemap([L], [{"percorso": "", "lastmod": date(2026, 12, 3)}], date(2026, 12, 3))
        self.assertIn("<loc>https://arrivato.flbanca.it/</loc><lastmod>2026-12-03</lastmod>", xml)
        self.assertIn("<loc>https://arrivato.flbanca.it/come-arrivare/</loc>", xml)
        self.assertIn("<loc>https://arrivato.flbanca.it/come-arrivare/allianz-stadium.html</loc><lastmod>2026-11-27</lastmod>", xml)

    def test_llms_sostituisce_solo_il_blocco(self):
        prima = "Intro\n<!-- guide:inizio -->\nvecchio\n<!-- guide:fine -->\nFine\n<!-- eventi:inizio -->\n<!-- eventi:fine -->\n"
        dopo = aggiorna_llms(prima, [L], G)
        self.assertTrue(dopo.startswith("Intro\n<!-- guide:inizio -->\n- [Allianz Stadium](https://arrivato.flbanca.it/come-arrivare/allianz-stadium.html): Bus 72 da Porta Susa Cap (1197)."))
        self.assertIn("<!-- guide:fine -->\nFine\n", dopo)
        self.assertNotIn("vecchio", dopo)

    def test_llms_su_una_riga(self):
        from dataclasses import replace
        l = replace(L, risposta="Riga uno\ne riga due.")
        dopo = aggiorna_llms("<!-- guide:inizio -->\n<!-- guide:fine -->\n<!-- eventi:inizio -->\n<!-- eventi:fine -->\n", [l], G)
        self.assertIn("): Riga uno e riga due.\n", dopo)

    def test_llms_eventi(self):
        from tests.test_evento import scheda, LUOGHI
        from motore.evento import carica_evento
        ev = carica_evento(scheda(), "concerto-di-prova-2026.md", G, LUOGHI)
        base = "<!-- guide:inizio -->\n<!-- guide:fine -->\nX\n<!-- eventi:inizio -->\nvecchio\n<!-- eventi:fine -->\n"
        adesso = datetime(2026, 12, 3, tzinfo=ROME)
        dopo = aggiorna_llms(base, [L], G, [ev], adesso)
        self.assertIn("<!-- eventi:inizio -->\n- [Concerto di prova](https://arrivato.flbanca.it/eventi/concerto-di-prova-2026.html): martedì 15 dicembre 2026, 21:00–23:30, Allianz Stadium.\n<!-- eventi:fine -->", dopo)
        vuoto = aggiorna_llms(base, [L], G, [ev], datetime(2027, 1, 1, tzinfo=ROME))
        self.assertIn("<!-- eventi:inizio -->\n<!-- eventi:fine -->", vuoto)
        with self.assertRaises(SchedaError):
            aggiorna_llms("<!-- guide:inizio -->\n<!-- guide:fine -->\n", [L], G, [ev], adesso)

    def test_sitemap_eventi(self):
        from tests.test_evento import scheda, LUOGHI
        from motore.evento import carica_evento
        ev = carica_evento(scheda(), "concerto-di-prova-2026.md", G, LUOGHI)
        xml = sitemap([L], [], date(2026, 12, 3), [ev])
        self.assertIn("<loc>https://arrivato.flbanca.it/eventi/</loc><lastmod>2026-12-03</lastmod>", xml)
        self.assertIn("<loc>https://arrivato.flbanca.it/eventi/concerto-di-prova-2026.html</loc><lastmod>2026-12-03</lastmod>", xml)
        self.assertNotIn("/eventi/", sitemap([L], [], date(2026, 12, 3)))

    def test_llms_senza_marcatori(self):
        with self.assertRaises(SchedaError):
            aggiorna_llms("niente", [L], G)

    def test_archivio(self):
        h = pagina_archivio([L], G)
        self.assertIn('<link rel="canonical" href="https://arrivato.flbanca.it/come-arrivare/">', h)
        self.assertIn('<a href="/come-arrivare/allianz-stadium.html">Come arrivare all&#x27;Allianz Stadium con i mezzi</a>', h)
        self.assertIn('aria-current="page"', h)

    def test_archivio_testi_del_sito_live(self):
        h = pagina_archivio([L], G)
        self.assertIn("<title>Come arrivare con i mezzi GTT a Torino: stadio, arena, Museo Egizio, aeroporto – arrivaTO</title>", h)
        self.assertIn('<meta name="description" content="Guide pratiche per arrivare con bus, tram e metro GTT nei luoghi più cercati di Torino: Allianz Stadium, Inalpi Arena, Museo Egizio, Villaggio di Natale, aeroporto di Caselle.">', h)
        self.assertIn('content="Come arrivare con i mezzi GTT a Torino: stadio, arena, Museo Egizio, aeroporto: guida di arrivaTO con linee e tempi."', h)
        self.assertIn("<h1>Come arrivare con i mezzi a Torino</h1>", h)
        self.assertIn('<p class="lede">Linee, fermate e tempi per i luoghi dove si va più spesso. Controllati sugli orari GTT e Muoversi a Torino.</p>', h)

if __name__ == "__main__":
    unittest.main()
