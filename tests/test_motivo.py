# Il motivo della fascia blu: icone del repo, solo bianche, leggere, tutte dentro la piastrella.
import re
import unittest
from pathlib import Path

from motore.motivo import ALTEZZA, LARGHEZZA, POSIZIONI, icone_del_motivo, motivo_svg

RADICE = Path(__file__).resolve().parent.parent


class Motivo(unittest.TestCase):
    def setUp(self):
        self.svg = motivo_svg(RADICE / "icone")

    def test_ogni_icona_e_nel_repo(self):
        for nome in icone_del_motivo():
            with self.subTest(icona=nome):
                self.assertTrue((RADICE / "icone" / f"{nome}.svg").exists())

    def test_misure_della_piastrella(self):
        self.assertTrue(self.svg.startswith('<svg xmlns="http://www.w3.org/2000/svg"'))
        self.assertIn(f'viewBox="0 0 {LARGHEZZA} {ALTEZZA}"', self.svg)

    def test_ogni_uso_punta_a_un_simbolo(self):
        usi = re.findall(r'<use href="#([a-z_]+)"', self.svg)
        simboli = set(re.findall(r'<symbol id="([a-z_]+)"', self.svg))
        self.assertEqual(len(usi), 19)
        self.assertEqual(len(usi), len(POSIZIONI))
        self.assertLessEqual(set(usi), simboli)

    def test_solo_bianco(self):
        self.assertEqual(set(re.findall(r'fill="([^"]+)"', self.svg)), {"#ffffff"})
        self.assertNotIn("stroke=", self.svg)

    def test_trasparenza_leggera(self):
        for o in re.findall(r'opacity="([0-9.]+)"', self.svg):
            self.assertGreaterEqual(float(o), 0.09)
            self.assertLessEqual(float(o), 0.13)

    def test_icone_dentro_la_piastrella(self):
        for nome, x, y, scala, _, _ in POSIZIONI:
            with self.subTest(icona=nome, x=x, y=y):
                self.assertGreaterEqual(x, 0)
                self.assertGreaterEqual(y, 0)
                self.assertLessEqual(x + 24 * scala, LARGHEZZA)
                self.assertLessEqual(y + 24 * scala, ALTEZZA)


if __name__ == "__main__":
    unittest.main()
