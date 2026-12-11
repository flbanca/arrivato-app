import unittest
from pathlib import Path

from motore.gtfs import Gtfs
from redazione.fermate import linee_utili, migliori

GTFS = Gtfs.da_file(Path(__file__).resolve().parent.parent / "dati" / "fermate.json")


class Fermate(unittest.TestCase):
    def test_linee_utili(self):
        self.assertEqual(linee_utili(("24", "93/", "E68", "N08")), ["24"])
        self.assertEqual(linee_utili(("6", "18", "68", "68+", "STAR 1")), ["6", "18", "68", "STAR 1"])
        self.assertEqual(linee_utili(("10N", "91", "3006", "S18", "44S", "16 CD", "M1S", "M1")), ["91", "16 CD", "M1"])

    def test_museo_del_cinema(self):
        m = migliori(GTFS, (45.069106, 7.69297))
        self.assertIn(m[0]["nome"], {"Po", "Verdi"})
        self.assertEqual(m[0]["linee"][:3], ["6", "18", "68"])
        self.assertLessEqual(sum(len(f["linee"]) for f in m), 5)
        self.assertLessEqual(len(m), 2)

    def test_biblioteca(self):
        m = migliori(GTFS, (45.049456, 7.681565))
        self.assertIn("67", m[0]["linee"])

    def test_niente_vicino(self):
        self.assertEqual(migliori(GTFS, (44.0, 6.0)), [])
