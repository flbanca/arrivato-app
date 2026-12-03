import re
import tomllib
import unittest
from datetime import date
from pathlib import Path
from motore.errori import SchedaError
from motore.gtfs import Gtfs
from motore.indici import sitemap, aggiorna_llms
from motore.pagine import pagina_archivio
from tests.test_pagine import L, G

RADICE = Path(__file__).resolve().parent.parent

class Indici(unittest.TestCase):
    def test_sitemap(self):
        xml = sitemap([L], [{"percorso": "", "lastmod": date(2026, 12, 3)}], date(2026, 12, 3))
        self.assertIn("<loc>https://arrivato.flbanca.it/</loc><lastmod>2026-12-03</lastmod>", xml)
        self.assertIn("<loc>https://arrivato.flbanca.it/come-arrivare/</loc>", xml)
        self.assertIn("<loc>https://arrivato.flbanca.it/come-arrivare/allianz-stadium.html</loc><lastmod>2026-11-27</lastmod>", xml)

    def test_statiche_coprono_la_sitemap_del_branch(self):
        statiche = tomllib.loads((RADICE / "dati" / "pagine-statiche.toml").read_text(encoding="utf-8"))["pagina"]
        attese = set(re.findall(r"<loc>https://arrivato\.flbanca\.it/(.*?)</loc>", (RADICE / "sitemap.xml").read_text(encoding="utf-8")))
        attese = {u for u in attese if not u.startswith("come-arrivare/")}
        self.assertEqual({p["percorso"] for p in statiche}, attese)
        self.assertTrue(all(isinstance(p["lastmod"], date) for p in statiche))

    def test_llms_sostituisce_solo_il_blocco(self):
        prima = "Intro\n<!-- guide:inizio -->\nvecchio\n<!-- guide:fine -->\nFine\n"
        dopo = aggiorna_llms(prima, [L], G)
        self.assertTrue(dopo.startswith("Intro\n<!-- guide:inizio -->\n- [Allianz Stadium](https://arrivato.flbanca.it/come-arrivare/allianz-stadium.html): Bus 72 da Porta Susa Cap (1197)."))
        self.assertTrue(dopo.endswith("<!-- guide:fine -->\nFine\n"))
        self.assertNotIn("vecchio", dopo)

    def test_llms_senza_marcatori(self):
        with self.assertRaises(SchedaError):
            aggiorna_llms("niente", [L], G)

    def test_archivio(self):
        h = pagina_archivio([L], G)
        self.assertIn('<link rel="canonical" href="https://arrivato.flbanca.it/come-arrivare/">', h)
        self.assertIn('<a href="allianz-stadium.html">Come arrivare all&#x27;Allianz Stadium con i mezzi</a>', h)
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
