# La testata è una sola: le pagine scritte a mano la copiano identica da layout.testata().
import unittest
from pathlib import Path

from motore.layout import testata

RADICE = Path(__file__).resolve().parent.parent
PAGINE = {"supporto.html": "assistenza", "novita.html": None, "privacy.html": None, "accessibilita.html": None,
          "android.html": None, "arrivo.html": None, "viaggio.html": None}


def _righe(testo):
    return [r.strip() for r in testo.strip().splitlines()]


class Testata(unittest.TestCase):
    def test_pagine_scritte_a_mano_hanno_la_stessa_testata(self):
        for nome, attiva in PAGINE.items():
            with self.subTest(pagina=nome):
                html = (RADICE / nome).read_text(encoding="utf-8")
                self.assertEqual(html.count('<header class="sitebar">'), 1)
                inizio, fine = html.index('<header class="sitebar">'), html.index("</header>") + len("</header>")
                self.assertEqual("\n".join(_righe(html[inizio:fine])), "\n".join(_righe(testata(attiva))))

    def test_voce_attiva(self):
        self.assertIn('href="/come-arrivare/" aria-current="page"', testata("guide"))
        self.assertIn('href="/supporto.html" aria-current="page"', testata("assistenza"))
        self.assertNotIn("aria-current", testata(None))
