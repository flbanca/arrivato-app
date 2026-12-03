import unittest
from motore.icone import icona, ICONE, ICONA_CATEGORIA, ICONA_MODO
from motore.elenchi import CATEGORIE

class Icone(unittest.TestCase):
    def test_tutte_le_icone_esistono_e_sono_svg(self):
        for n in ICONE:
            s = icona(n)
            self.assertTrue(s.startswith("<svg"), n)
            self.assertIn('aria-hidden="true"', s)
            self.assertIn('fill="currentColor"', s)

    def test_icona_con_significato(self):
        s = icona("tram", "Tram")
        self.assertIn('role="img"', s)
        self.assertIn('aria-label="Tram"', s)
        self.assertNotIn("aria-hidden", s)

    def test_ogni_categoria_ha_un_icona(self):
        self.assertEqual(set(ICONA_CATEGORIA), set(CATEGORIE))
        self.assertTrue(set(ICONA_CATEGORIA.values()) <= set(ICONE))

    def test_modi(self):
        self.assertEqual(set(ICONA_MODO), {"piedi", "bus", "tram", "metro", "treno"})

if __name__ == "__main__":
    unittest.main()
