import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from motore.agenda import righe_agenda
from motore.build import carica_eventi, carica_luoghi, carica_posti
from motore.calendario import prossimi
from motore.gtfs import Gtfs
from motore.tempo import ROME

RADICE = Path(__file__).resolve().parent.parent


def eventi_veri():
    """Gli eventi delle schede vere: Cremonini all'Inalpi Arena ha tre serate a dicembre 2026."""
    gtfs = Gtfs.da_file(RADICE / "dati" / "fermate.json")
    return carica_eventi(RADICE, gtfs, carica_luoghi(RADICE, gtfs), carica_posti(RADICE, gtfs)), gtfs


class Agenda(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.eventi, cls.gtfs = eventi_veri()

    def test_serate_raggruppate_con_le_date(self):
        adesso = datetime(2026, 12, 1, 12, 0, tzinfo=ZoneInfo("Europe/Rome"))
        dicembre = [ev for ev in prossimi(self.eventi, adesso) if ev.inizio.astimezone(ROME).month == 12]
        righe = righe_agenda(dicembre, adesso)
        cremonini = [r for r in righe if r.titolo == "Cesare Cremonini"]
        self.assertEqual(len(cremonini), 1)
        r = cremonini[0]
        self.assertEqual(r.sotto, f"{len(r.date)} date")
        self.assertGreater(len(r.date), 1)
        self.assertTrue(all(href.startswith("/eventi/") for _, href in r.date))
        self.assertRegex(r.date[0][0], r"^(lun|mar|mer|gio|ven|sab|dom) \d{1,2}$")

    def test_tre_serate_di_cremonini(self):
        adesso = datetime(2026, 12, 1, 12, 0, tzinfo=ZoneInfo("Europe/Rome"))
        r = [r for r in righe_agenda(prossimi(self.eventi, adesso), adesso) if r.titolo == "Cesare Cremonini"][0]
        self.assertEqual([g for g, _ in r.date], ["mer 9", "gio 10", "sab 12"])
        self.assertEqual(r.date[0][1], "/eventi/cesare-cremonini-inalpi-arena-09-dicembre-2026.html")
        self.assertEqual(r.categoria, "concerti")
        self.assertFalse(r.da_confermare)

    def test_una_serata_senza_date(self):
        adesso = datetime(2026, 12, 1, 12, 0, tzinfo=ZoneInfo("Europe/Rome"))
        righe = righe_agenda(prossimi(self.eventi, adesso), adesso)
        self.assertTrue(any(r.date == () for r in righe))


if __name__ == "__main__":
    unittest.main()
