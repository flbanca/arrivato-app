import unittest
from pathlib import Path
from motore.gtfs import Gtfs

RIGHE = [
    {"c": "2441", "n": "Stadio", "l": ["72", "72/", "VE1"], "d": {"72": "Venaria Reale", "72/": "Venaria Reale", "VE1": "Venaria Reale"}},
    {"c": "2442", "n": "Stadio", "l": ["72"], "d": {"72": "Porta Susa"}},
]

class Indice(unittest.TestCase):
    def test_fermata(self):
        g = Gtfs.da_righe(RIGHE)
        f = g.fermata("2441")
        self.assertEqual((f.nome, f.linee), ("Stadio", ("72", "72/", "VE1")))
        self.assertEqual(f.direzioni["VE1"], "Venaria Reale")
        self.assertIsNone(g.fermata("9999"))

    def test_linea_esiste(self):
        g = Gtfs.da_righe(RIGHE)
        self.assertTrue(g.linea_esiste("72/"))
        self.assertFalse(g.linea_esiste("73"))

    def test_file_vero(self):
        g = Gtfs.da_file(Path(__file__).resolve().parent.parent / "dati" / "fermate.json")
        self.assertEqual(g.fermata("1294").nome, "Solferino")
        self.assertIn("59/", g.fermata("2531").linee)
