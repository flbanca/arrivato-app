# Il piè di pagina è uguale su tutte le pagine: quelle del motore lo prendono da layout.piede(),
# quelle scritte a mano lo copiano. Se una pagina se ne discosta, questa prova lo dice.
import unittest
from pathlib import Path

from motore.layout import piede

RADICE = Path(__file__).resolve().parent.parent
A_MANO = ["index.html", "android.html", "supporto.html", "accessibilita.html", "privacy.html", "arrivo.html", "viaggio.html", "novita.html"]


def _righe(testo):
    return [r.strip() for r in testo.strip().splitlines()]


class Piede(unittest.TestCase):
    def test_pagine_scritte_a_mano_hanno_lo_stesso_piede(self):
        atteso = "\n".join(_righe(piede()))
        for nome in A_MANO:
            with self.subTest(pagina=nome):
                html = (RADICE / nome).read_text(encoding="utf-8")
                self.assertEqual(html.count("<footer"), 1)
                inizio, fine = html.index("<footer"), html.index("</footer>") + len("</footer>")
                self.assertEqual("\n".join(_righe(html[inizio:fine])), atteso)

    def test_link_locali_dopo_come_arrivare(self):
        self.assertIn('<a href="/come-arrivare/">Come arrivare</a> · <a href="/locali/">Locali del mese</a> · ', piede())

    def test_link_assoluti(self):
        # Lo stesso piede funziona dalla home, da /come-arrivare/ e da /eventi/.
        for href in ('href="/come-arrivare/"', 'href="/locali/"', 'href="/privacy.html"', 'href="/accessibilita.html"'):
            self.assertIn(href, piede())
