import unittest
from pathlib import Path
from motore.gtfs import Gtfs
from motore.luogo import carica_luogo

RADICE = Path(__file__).resolve().parent.parent

class Modello(unittest.TestCase):
    def test_il_modello_e_una_scheda_valida(self):
        g = Gtfs.da_file(RADICE / "dati" / "fermate.json")
        carica_luogo((RADICE / "schede/_modelli/luogo.md").read_text(encoding="utf-8"), "modello.md", g)
