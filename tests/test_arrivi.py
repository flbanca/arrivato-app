import json
import re
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from motore.arrivi import attivo, dumps_indice, indice_fermate, pagina_arrivi, riquadro
from motore.build import build
from motore.errori import SchedaError

RADICE = Path(__file__).resolve().parent.parent


class IndiceFermate(unittest.TestCase):
    def test_leggero_ordinato_e_senza_doppioni(self):
        grezze = [
            {"c": "376", "n": "Politecnico", "h": "C. Duca degli Abruzzi", "l": ["10", "33"], "a": 45.0, "o": 7.6, "k": "x"},
            {"c": "37", "n": "Politecnico Sud", "l": ["4"]},
            {"c": "376", "n": "Doppione", "l": []},
            {"c": "", "n": "Senza codice", "l": []},
        ]
        indice = indice_fermate(grezze, True)
        self.assertTrue(indice["attivo"])
        self.assertEqual(indice["fermate"], [["37", "Politecnico Sud", "", ["4"]],
                                             ["376", "Politecnico", "C. Duca degli Abruzzi", ["10", "33"]]])

    def test_spento_e_vuoto(self):
        self.assertEqual(indice_fermate([{"c": "1", "n": "A", "l": []}], False), {"attivo": False, "fermate": []})

    def test_compatto(self):
        self.assertNotIn(" ", dumps_indice({"attivo": True, "fermate": [["1", "A", "", []]]}).strip())


class Interruttore(unittest.TestCase):
    def scrivi(self, testo):
        d = Path(tempfile.mkdtemp())
        (d / "dati").mkdir()
        (d / "dati" / "arrivi.toml").write_text(testo, encoding="utf-8")
        return d

    def test_legge_true_e_false(self):
        self.assertTrue(attivo(self.scrivi("attivo = true\n")))
        self.assertFalse(attivo(self.scrivi("attivo = false\n")))

    def test_rifiuta_valori_sbagliati(self):
        with self.assertRaises(SchedaError):
            attivo(self.scrivi('attivo = "si"\n'))
        with self.assertRaises(SchedaError):
            attivo(Path(tempfile.mkdtemp()))

    def test_nel_repository_e_acceso(self):
        self.assertTrue(attivo(RADICE))


class Riquadro(unittest.TestCase):
    def test_regole_dell_app(self):
        r = riquadro("x", "sito-arrivi", corta=True, pagina=False)
        self.assertIn("App non ufficiale · Dati GTT S.p.A. · Muoversi a Torino – 5T", r)
        self.assertIn("ct=sito-arrivi", r)
        self.assertIn('role="combobox"', r)
        self.assertIn("data-corta", r)
        self.assertNotIn("data-pagina", r)

    def test_la_home_ha_lo_stesso_riquadro(self):
        home = (RADICE / "index.html").read_text(encoding="utf-8")
        r = riquadro("home-arrivi", "sito-arrivi", corta=True, pagina=False, rientro="        ")
        # La prima riga in home ha in più l'animazione d'entrata («rise»): il resto è identico.
        self.assertIn(r.split("\n", 1)[1], home)
        self.assertIn('data-arrivi data-corta aria-labelledby="home-arrivi-titolo"', home)
        self.assertIn('<script type="module" src="arrivi/arrivi.mjs"></script>', home)
        self.assertIn('<link rel="stylesheet" href="arrivi/arrivi.css"', home)


class Pagina(unittest.TestCase):
    def test_titolo_canonico_e_riquadro_intero(self):
        p = pagina_arrivi()
        self.assertIn("<title>Arrivi in fermata a Torino in tempo reale – arrivaTO</title>", p)
        self.assertIn('<link rel="canonical" href="https://arriva-to.it/arrivi/">', p)
        self.assertIn("data-pagina", p)
        self.assertNotIn("data-corta", p)
        self.assertIn('"@type": "FAQPage"', p)
        self.assertIn('src="/arrivi/arrivi.mjs"', p)
        # Pagina di primo livello: niente percorso visibile con una voce sola, resta solo nei dati per Google.
        self.assertNotIn('class="crumbs"', p)
        self.assertIn('"@type": "BreadcrumbList"', p)


class Build(unittest.TestCase):
    def test_scrive_pagina_indice_e_sitemap(self):
        with tempfile.TemporaryDirectory() as t:
            uscita = Path(t) / "sito"
            build(RADICE, uscita, datetime(2026, 12, 13, 9, 0, tzinfo=ZoneInfo("Europe/Rome")))
            indice = json.loads((uscita / "arrivi" / "fermate.json").read_text(encoding="utf-8"))
            self.assertTrue(indice["attivo"])
            self.assertGreater(len(indice["fermate"]), 1000)
            self.assertIn(["376", "Politecnico"], [f[:2] for f in indice["fermate"]])
            self.assertTrue((uscita / "arrivi" / "index.html").is_file())
            for f in ("arrivi.mjs", "logica.mjs", "arrivi.css"):
                self.assertTrue((uscita / "arrivi" / f).is_file(), f)
            self.assertRegex((uscita / "sitemap.xml").read_text(encoding="utf-8"),
                             re.escape("<loc>https://arriva-to.it/arrivi/</loc>"))


if __name__ == "__main__":
    unittest.main()
