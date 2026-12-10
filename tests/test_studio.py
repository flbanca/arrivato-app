import json
import unittest
from pathlib import Path

from studio.render import DIMENSIONI, componi, controlla

RADICE = Path(__file__).resolve().parent.parent

BASE = {"modello": "cinema", "formato": "storia", "tema": "scuro",
        "titolo": "Biblioteca\nCentrale", "fermata": "Torino Esposizioni", "linee": ["67"]}


class Controlla(unittest.TestCase):
    def test_valido(self):
        self.assertEqual(controlla(BASE), [])

    def test_modello_sconosciuto(self):
        self.assertTrue(controlla({**BASE, "modello": "poster"}))

    def test_formato_non_permesso(self):
        self.assertTrue(controlla({**BASE, "modello": "consigli", "formato": "post"}))

    def test_tema(self):
        self.assertTrue(controlla({**BASE, "tema": "rosso"}))

    def test_emoji_anche_annidate(self):
        self.assertTrue(controlla({**BASE, "righe": [["Andata", "Tram 10 \U0001F68B"]]}))

    def test_primo_e_ammesso(self):
        self.assertEqual(controlla({**BASE, "fermata": "Filadelfia · 5′"}), [])

    def test_troppe_linee(self):
        self.assertTrue(controlla({**BASE, "linee": ["1", "2", "3", "4", "5", "6"]}))

    def test_troppe_linee_in_una_voce(self):
        d = {"modello": "consigli", "formato": "storia", "titolo": "Weekend",
             "voci": [{"giorni": "12", "titolo": "X", "linee": ["1", "2", "3", "4", "5", "6"]}]}
        self.assertTrue(controlla(d))

    def test_foto_senza_credito(self):
        self.assertTrue(controlla({**BASE, "foto": "foto/mole.jpg"}))
        self.assertEqual(controlla({**BASE, "foto": "foto/mole.jpg", "credito": "Foto: X, CC BY-SA 4.0"}), [])

    def test_stasera_senza_ora(self):
        self.assertTrue(controlla({**BASE, "sopra": "Stasera in concerto"}))
        self.assertEqual(controlla({**BASE, "sopra": "Stasera in concerto", "ora_da_fonte": "21:00"}), [])

    def test_hashtag(self):
        dida = "Testo #a #b #c #d #e #f"
        self.assertTrue(controlla({**BASE, "didascalia": dida}))
        self.assertEqual(controlla({**BASE, "didascalia": "Testo #a #b"}), [])

    def test_nome_vietato(self):
        self.assertTrue(controlla({**BASE, "piede": "Quindo Srl"}))


class Componi(unittest.TestCase):
    MODELLO = "<script>const DATI = /*DATI*/null;</script>"

    def test_inserisce_json(self):
        out = componi(self.MODELLO, {"titolo": "Caffè"})
        self.assertIn('const DATI = {"titolo": "Caffè"};', out)

    def test_chiude_script_in_sicurezza(self):
        out = componi(self.MODELLO, {"titolo": "</script><b>"})
        self.assertNotIn("</script><b>", out)

    def test_segnaposto_mancante(self):
        with self.assertRaises(ValueError):
            componi("<p>niente</p>", {})

    def test_dimensioni(self):
        self.assertEqual(DIMENSIONI, {"post": (1080, 1350), "storia": (1080, 1920)})


class ModelloCinema(unittest.TestCase):
    def setUp(self):
        self.html = (RADICE / "studio/modelli/cinema.html").read_text(encoding="utf-8")

    def test_ha_segnaposto_e_firma_storia(self):
        self.assertIn("/*DATI*/null", self.html)
        self.assertIn(".storia .sig{bottom:190px", self.html)
        self.assertIn(".storia .credit{bottom:140px", self.html)

    def test_esempi_validi(self):
        for nome in ("biblioteca-storia.json", "museo-cinema-post.json"):
            dati = json.loads((RADICE / "studio/esempi" / nome).read_text(encoding="utf-8"))
            self.assertEqual(controlla(dati), [], nome)
            self.assertIn('"modello": "cinema"', componi(self.html, dati))

    def test_niente_html_dai_dati(self):
        self.assertIn("const esc", self.html)
        self.assertNotIn("innerHTML = DATI", self.html)


class ModelloConsigli(unittest.TestCase):
    def setUp(self):
        self.html = (RADICE / "studio/modelli/consigli.html").read_text(encoding="utf-8")

    def test_segnaposto_firma_e_non_ufficiale(self):
        self.assertIn("/*DATI*/null", self.html)
        self.assertIn("bottom:190px", self.html)
        self.assertIn("App non ufficiale", self.html)

    def test_badge_non_si_allargano(self):
        self.assertIn(".row span.badge{display:inline-flex", self.html)

    def test_esempio_valido(self):
        dati = json.loads((RADICE / "studio/esempi/consigli-weekend.json").read_text(encoding="utf-8"))
        self.assertEqual(controlla(dati), [])
        componi(self.html, dati)
