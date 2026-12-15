import unittest
from pathlib import Path
from motore.gtfs import Gtfs, distanza_m, metri_mostrati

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

VICINE = [
    {"c": "10", "n": "Vicina", "a": 45.001, "o": 7.6, "l": ["4"], "d": {"4": "Falchera"}},       # ~111 m
    {"c": "11", "n": "Pari A", "a": 45.002, "o": 7.6, "l": ["4"], "d": {}},                       # ~222 m
    {"c": "9", "n": "Pari B", "a": 45.002, "o": 7.6, "l": ["15"], "d": {}},                       # ~222 m
    {"c": "12", "n": "Lontana", "a": 45.004, "o": 7.6, "l": ["11"], "d": {}},                     # ~445 m
    {"c": "13", "n": "Senza linee", "a": 45.0005, "o": 7.6, "l": [], "d": {}},                    # ~56 m
    {"c": "14", "n": "Senza coordinate", "l": ["4"], "d": {}},
]

class Distanze(unittest.TestCase):
    def test_distanza_nota(self):
        self.assertAlmostEqual(distanza_m((45.0, 7.6), (45.01, 7.6)), 1111.95, delta=1)
        self.assertAlmostEqual(distanza_m((45.0, 7.6), (45.0, 7.61)), 786.27, delta=1)

    def test_metri_mostrati(self):
        self.assertEqual([metri_mostrati(m) for m in (0, 10, 24.9, 25, 79, 111.2, 133.4, 389.2)],
                         [50, 50, 50, 50, 100, 100, 150, 400])

    def test_coordinate_lette(self):
        f = Gtfs.da_righe(VICINE).fermata("10")
        self.assertEqual((f.lat, f.lon), (45.001, 7.6))
        self.assertIsNone(Gtfs.da_righe(VICINE).fermata("14").lat)

    def test_vicine_ordine_raggio_e_salti(self):
        g = Gtfs.da_righe(VICINE)
        trovate = g.vicine((45.0, 7.6))
        self.assertEqual([f.codice for f, _ in trovate], ["10", "11", "9"])
        self.assertAlmostEqual(trovate[0][1], 111.19, delta=1)

    def test_vicine_massimo(self):
        righe = [{"c": str(100 + i), "n": "X", "a": 45.0 + i * 0.0001, "o": 7.6, "l": ["4"], "d": {}} for i in range(8)]
        self.assertEqual(len(Gtfs.da_righe(righe).vicine((45.0, 7.6))), 6)

    def test_vicine_nessuna(self):
        self.assertEqual(Gtfs.da_righe(VICINE).vicine((44.0, 8.0)), [])

    def test_vicine_file_vero_piazza_castello(self):
        g = Gtfs.da_file(Path(__file__).resolve().parent.parent / "dati" / "fermate.json")
        codici = [f.codice for f, _ in g.vicine((45.0711, 7.6857))]
        self.assertEqual(codici[:3], ["472", "471", "245"])
        self.assertLessEqual(len(codici), 6)


class PassaggiRari(unittest.TestCase):
    """Le linee che passano poche volte al giorno (il 94 alle OGR: 3 corse) non vanno nel riquadro delle fermate."""
    RIGHE = [
        {"c": "1", "n": "Solo rara", "a": 45.001, "o": 7.6, "l": ["94"], "d": {"94": "Centro"}},
        {"c": "2", "n": "Mista", "a": 45.002, "o": 7.6, "l": ["12", "94"], "d": {"12": "Porta Nuova", "94": "Centro"}},
        {"c": "3", "n": "Senza conteggi", "a": 45.003, "o": 7.6, "l": ["56"], "d": {"56": "Tabacchi"}},
    ]
    PASSAGGI = {"1": {"94": 3}, "2": {"12": 57, "94": 3}}

    def test_senza_minimo_non_cambia_niente(self):
        g = Gtfs.da_righe(self.RIGHE, self.PASSAGGI)
        self.assertEqual([(f.codice, f.linee) for f, _ in g.vicine((45.0, 7.6))],
                         [("1", ("94",)), ("2", ("12", "94")), ("3", ("56",))])

    def test_minimo_toglie_le_linee_rare_e_le_fermate_vuote(self):
        g = Gtfs.da_righe(self.RIGHE, self.PASSAGGI)
        self.assertEqual([(f.codice, f.linee) for f, _ in g.vicine((45.0, 7.6), minimo_passaggi=10)],
                         [("2", ("12",)), ("3", ("56",))])

    def test_file_vero_carica_i_passaggi(self):
        g = Gtfs.da_file(Path(__file__).resolve().parent.parent / "dati" / "fermate.json")
        codici = {f.codice: f.linee for f, _ in g.vicine((45.064943, 7.65835), minimo_passaggi=10, massimo=20)}
        self.assertNotIn("554", codici)          # Ferrucci, solo il 94
        self.assertEqual(codici["3284"], ("12",))
