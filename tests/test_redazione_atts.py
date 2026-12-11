import unittest
from datetime import date
from pathlib import Path

from redazione.atts import leggi_rss

XML = (Path(__file__).resolve().parent / "redazione_dati" / "atts.xml").read_bytes()


class Atts(unittest.TestCase):
    def test_choco_tram(self):
        out = leggi_rss(XML, date(2026, 12, 11), giorni=10)
        choco = [c for c in out if c.titolo == "Choco Tram"][0]
        self.assertEqual(choco.id, "atts-20261212-chocotram")
        self.assertEqual(choco.inizio, date(2026, 12, 12))
        self.assertEqual(choco.ora, "14:30")
        self.assertEqual(choco.fonte_nome, "ATTS")
        self.assertEqual(choco.categorie, ("Tram storico",))
        self.assertIsNone(choco.coordinate)

    def test_finestra(self):
        out = leggi_rss(XML, date(2026, 12, 11), giorni=1)
        self.assertTrue(all(c.inizio <= date(2026, 12, 12) for c in out))
        self.assertTrue(all(c.inizio >= date(2026, 12, 11) for c in out))
