import json
import unittest
from pathlib import Path

from studio.render import DIMENSIONI, componi, controlla, slide_del_carosello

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


class ModelloNovita(unittest.TestCase):
    """Novità dell'app: fondo chiaro e una schermata vera dell'iPhone."""
    DATI = {"modello": "novita", "formato": "post", "sopra": "Novità della 1.7", "titolo": "La linea,", "titolo_blu": "in 3D.",
            "schermata": "schermate/mappa.png", "testo": "Dalla fermata tocchi «Mappa della linea».",
            "chip": [{"badge": "15", "titolo": "Verso Sassi", "sotto": "*12* mezzi sulla mappa"}]}

    def setUp(self):
        self.html = (RADICE / "studio/modelli/novita.html").read_text(encoding="utf-8")

    def test_post_e_storia(self):
        self.assertEqual(controlla(self.DATI), [])
        self.assertEqual(controlla({**self.DATI, "formato": "storia"}), [])

    def test_serve_la_schermata(self):
        senza = {k: v for k, v in self.DATI.items() if k != "schermata"}
        self.assertTrue(controlla(senza))

    def test_segnaposto_e_non_ufficiale(self):
        self.assertIn("/*DATI*/null", self.html)
        self.assertIn("app non ufficiale", self.html)
        # Storia: la firma (64 px) finisce a 190 px dal fondo, come nelle altre storie.
        self.assertIn("firma: 1666", self.html)

    def test_niente_html_dai_dati(self):
        pagina = componi(self.html, {**self.DATI, "titolo": "<b>x</b>"})
        self.assertIn("const esc", pagina)


class Avviso(unittest.TestCase):
    DATI = {"modello": "avviso", "formato": "storia", "sopra": "Capodanno in città", "numero": "31", "mese": "dic",
            "titolo": "La metro va\nfino alle 2:30.", "righe": [["Metro", "Ultime corse *alle 2:30*."]]}

    def setUp(self):
        self.html = (RADICE / "studio/modelli/avviso.html").read_text(encoding="utf-8")

    def test_post_e_storia(self):
        self.assertEqual(controlla(self.DATI), [])
        self.assertEqual(controlla({**self.DATI, "formato": "post"}), [])

    def test_servono_data_e_titolo(self):
        for campo in ("numero", "mese", "titolo"):
            with self.subTest(campo):
                self.assertTrue(controlla({**self.DATI, campo: ""}))

    def test_righe_al_massimo(self):
        riga = self.DATI["righe"][0]
        self.assertEqual(controlla({**self.DATI, "righe": [riga] * 3}), [])
        self.assertTrue(controlla({**self.DATI, "righe": [riga] * 4}))
        self.assertTrue(controlla({**self.DATI, "formato": "post", "righe": [riga] * 3}))

    def test_senza_foto(self):
        self.assertTrue(controlla({**self.DATI, "foto": "foto/mole-notte-zairon.jpg", "credito": "Foto: Zairon"}))

    def test_segnaposto_firma_e_non_ufficiale(self):
        self.assertIn("/*DATI*/null", self.html)
        self.assertIn("App non ufficiale", self.html)
        self.assertIn("bottom:190px", self.html)

    def test_esempi_validi(self):
        for nome in ("avviso-vigilia", "avviso-capodanno-post"):
            with self.subTest(nome):
                self.assertEqual(controlla(json.loads((RADICE / f"studio/esempi/{nome}.json").read_text(encoding="utf-8"))), [])


class Tappe(unittest.TestCase):
    TAPPA = {"modello": "tappe", "formato": "post", "tipo": "tappa", "titolo": "Il Balon",
             "fermata": "Borgo Dora", "cammino": "3 minuti a piedi", "linee": ["4"]}

    def test_tappa_completa(self):
        self.assertEqual(controlla(self.TAPPA), [])
        for campo in ("titolo", "fermata", "cammino", "linee"):
            with self.subTest(campo):
                self.assertTrue(controlla({**self.TAPPA, campo: ""}))
        self.assertTrue(controlla({**self.TAPPA, "tipo": "altro"}))
        self.assertTrue(controlla({**self.TAPPA, "foto": "foto/x.jpg", "credito": "Foto: Nome"}))

    def test_slide_del_carosello(self):
        dati = json.loads((RADICE / "studio/lavori/2027-01-01-weekend.json").read_text(encoding="utf-8"))
        slide = slide_del_carosello(dati)
        self.assertEqual([s["tipo"] for s in slide], ["copertina", "tappa", "tappa", "tappa", "fine"])
        self.assertEqual([e for s in slide for e in controlla(s)], [])

    def test_grafica_dei_weekend(self):
        """Rimessa da Francesca il 2 gennaio 2027: il nome dell'evento resta contenuto, l'esempio è valido."""
        html = (RADICE / "studio/modelli/tappe.html").read_text(encoding="utf-8")
        self.assertRegex(html, r"\.caps\{[^}]*font-size:96px")
        dati = json.loads((RADICE / "studio/esempi/weekend-carosello.json").read_text(encoding="utf-8"))
        slide = slide_del_carosello(dati)
        self.assertEqual([e for s in slide for e in controlla(s)], [])
        self.assertFalse([s for s in slide if s.get("titolo_px")])


class Domanda(unittest.TestCase):
    DATI = {"modello": "domanda", "formato": "storia", "titolo": "Qual è la linea",
            "scelte": [{"linea": "15", "testo": "lungo il Po"}, {"linea": "13", "testo": "alla Gran Madre"}]}

    def test_due_scelte_o_nessuna(self):
        self.assertEqual(controlla(self.DATI), [])
        self.assertEqual(controlla({**self.DATI, "scelte": []}), [])
        self.assertTrue(controlla({**self.DATI, "scelte": self.DATI["scelte"][:1]}))
        self.assertTrue(controlla({**self.DATI, "scelte": [{"linea": "15"}, {"linea": "13", "testo": "x"}]}))
        self.assertTrue(controlla({**self.DATI, "titolo": ""}))
