import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from redazione import mattino, riserva

OGGI = date(2026, 12, 12)


class Riserva(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.stato = Path(self._t.name)
        (self.stato / "proposte").mkdir()
        (self.stato / "proposte" / "2026-12-12.json").write_text(json.dumps(
            {"data": "2026-12-12", "fonti": {"comune": "ok"}, "proposte": []}), encoding="utf-8")
        self.mandati = []

    def tearDown(self):
        self._t.cleanup()

    def manda(self, numero, testo):
        self.mandati.append((numero, testo))

    def test_senza_numero_non_manda(self):
        self.assertEqual(riserva.controlla(self.stato, OGGI, self.manda), "senza numero")
        self.assertEqual(self.mandati, [])

    def test_manda_una_volta_sola(self):
        (self.stato / "numero").write_text("+390000000000\n", encoding="utf-8")
        self.assertEqual(riserva.controlla(self.stato, OGGI, self.manda), "mandato")
        self.assertEqual(self.mandati, [("+390000000000", "Fra, oggi niente di nuovo da decidere.")])
        self.assertEqual(riserva.controlla(self.stato, OGGI, self.manda), "già mandato")
        self.assertEqual(len(self.mandati), 1)

    def test_letto_non_manda(self):
        (self.stato / "numero").write_text("+390000000000", encoding="utf-8")
        mattino.segna_letto(self.stato, OGGI)
        self.assertEqual(riserva.controlla(self.stato, OGGI, self.manda), "letto")
        self.assertEqual(self.mandati, [])

    def test_script_passa_testo_e_numero_come_argomenti(self):
        self.assertEqual(riserva.SCRIPT[0], "on run argv")
        self.assertNotIn("+39", " ".join(riserva.SCRIPT))


if __name__ == "__main__":
    unittest.main()
