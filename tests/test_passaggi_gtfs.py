"""Test di scripts/passaggi_da_gtfs.py: quante volte al giorno ogni linea passa a ogni fermata."""
import importlib.util
import unittest
from datetime import date
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("passaggi_da_gtfs", RADICE / "scripts" / "passaggi_da_gtfs.py")
pg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pg)

FERIALE = {"service_id": "F", "start_date": "20261211", "end_date": "20271231", "monday": "1", "tuesday": "1",
           "wednesday": "1", "thursday": "1", "friday": "1", "saturday": "0", "sunday": "0"}
FESTIVO = dict(FERIALE, service_id="D", monday="0", tuesday="0", wednesday="0", thursday="0", friday="0", sunday="1")


class Servizi(unittest.TestCase):
    def test_calendario_ed_eccezioni(self):
        self.assertEqual(pg.servizi_attivi([FERIALE, FESTIVO], [], date(2027, 1, 18)), {"F"})
        self.assertEqual(pg.servizi_attivi([FERIALE, FESTIVO], [], date(2027, 1, 24)), {"D"})
        ecc = [{"service_id": "F", "date": "20270118", "exception_type": "2"},
               {"service_id": "D", "date": "20270118", "exception_type": "1"}]
        self.assertEqual(pg.servizi_attivi([FERIALE, FESTIVO], ecc, date(2027, 1, 18)), {"D"})


class Conta(unittest.TestCase):
    def test_tiene_il_giorno_piu_pieno(self):
        corse = {"a": ("12", "F"), "b": ("12", "F"), "c": ("94", "F"), "d": ("8", "D"), "e": ("8", "D")}
        righe = [("a", "s1"), ("b", "s1"), ("c", "s1"), ("d", "s2"), ("e", "s2"), ("x", "s1"), ("a", "ignota")]
        dati = pg.conta(righe, corse, {"s1": "3284", "s2": "554"}, [{"F"}, {"D"}])
        self.assertEqual(dati, {"554": {"8": 2}, "3284": {"12": 2, "94": 1}})


class FileVero(unittest.TestCase):
    def test_dati_passaggi_ogr(self):
        import json
        dati = json.loads((RADICE / "dati" / "passaggi.json").read_text(encoding="utf-8"))
        self.assertEqual(date.fromisoformat(dati["settimana"]).weekday(), 0)
        self.assertLess(dati["passaggi"]["554"]["94"], 10)      # Ferrucci, il 94: poche corse
        self.assertGreater(dati["passaggi"]["3284"]["12"], 40)  # Politecnico - Ogr, il 12


if __name__ == "__main__":
    unittest.main()
