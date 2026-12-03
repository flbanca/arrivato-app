import unittest
from motore.scheda import leggi_scheda
from motore.errori import SchedaError

OK = '+++\ntipo = "luogo"\nnome = "Museo Egizio"\nultimo_controllo = 2026-11-27\n+++\nTesto **libero**.\n'

class LeggiScheda(unittest.TestCase):
    def test_divide_campi_e_corpo(self):
        campi, corpo = leggi_scheda(OK, "museo-egizio.md")
        self.assertEqual(campi["nome"], "Museo Egizio")
        self.assertEqual(str(campi["ultimo_controllo"]), "2026-11-27")
        self.assertEqual(corpo, "Testo **libero**.\n")

    def test_senza_frontmatter(self):
        with self.assertRaises(SchedaError) as e:
            leggi_scheda("solo testo", "x.md")
        self.assertIn("x.md", str(e.exception))
        self.assertIn("+++", str(e.exception))

    def test_toml_sbagliato_dice_la_riga(self):
        with self.assertRaises(SchedaError) as e:
            leggi_scheda('+++\nnome = "senza fine\n+++\n', "x.md")
        self.assertIn("riga", str(e.exception))

    def test_messaggio_con_campo(self):
        self.assertEqual(str(SchedaError("manca", "a.md", "nome")), "a.md: nome: manca")
