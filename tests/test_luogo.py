import unittest
from datetime import date
from motore.gtfs import Gtfs
from motore.luogo import carica_luogo
from motore.errori import SchedaError

G = Gtfs.da_righe([
    {"c": "1197", "n": "Porta Susa Cap", "l": ["72"], "d": {"72": "Venaria Reale"}},
    {"c": "2441", "n": "Stadio", "l": ["72"], "d": {"72": "Venaria Reale"}},
])

def scheda(**sostituzioni):
    campi = {
        "nome": '"Allianz Stadium"', "titolo": '"T – arrivaTO"', "h1": '"Come arrivare allo Stadium"',
        "descrizione": '"Descrizione."', "categoria": '"stadi-e-arene"', "zona": '"nord-ovest"',
        "indirizzo": '"Corso Scirea 50"', "coordinate": "[45.1, 7.6]",
        "risposta": '"Bus {72} da {fermata:1197}."', "ultimo_controllo": "2026-11-27",
        "titolo_fermate": '"Le fermate"', "og_image": '"og-x.jpg"', "og_alt": '"Alt."', "ritorno": '"Bus {72}."',
    }
    campi.update(sostituzioni)
    righe = ['tipo = "luogo"'] + [f"{k} = {v}" for k, v in campi.items() if v is not None]
    righe += ['[[partenza]]', 'da = "Da Porta Susa"', 'tempo = "circa 40 minuti"', 'passi = ["Bus {72} fino a {fermata:2441}."]',
              '[[fermata]]', 'codice = "2441"', '[[domanda]]', 'd = "Quanto ci vuole?"', 'r = "Circa 40 minuti."',
              '[riquadri]', 'linee = ["72"]', 'fermata = "2441"', 'da_porta_susa = "circa 40 minuti"', 'da_porta_nuova = "45 minuti"']
    return "+++\n" + "\n".join(righe) + "\n+++\n"

class CaricaLuogo(unittest.TestCase):
    def test_valido(self):
        l = carica_luogo(scheda(), "allianz-stadium.md", G)
        self.assertEqual(l.slug, "allianz-stadium")
        self.assertEqual(l.ultimo_controllo, date(2026, 11, 27))
        self.assertEqual(l.partenze[0].passi, ["Bus {72} fino a {fermata:2441}."])
        self.assertEqual(l.fermate[0].codice, "2441")
        self.assertIsNone(l.consiglio)

    def test_etichetta_con_segnaposto_rifiutata(self):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(scheda(h1='"Allo stadio col {72}"'), "a.md", G)
        self.assertEqual(e.exception.campo, "h1")
        self.assertIn("testo semplice", str(e.exception))

    def test_tempo_con_segnaposto_rifiutato(self):
        testo = scheda().replace('tempo = "circa 40 minuti"', 'tempo = "circa 40 minuti col {72}"')
        with self.assertRaises(SchedaError) as e:
            carica_luogo(testo, "a.md", G)
        self.assertEqual(e.exception.campo, "partenza[1].tempo")

    def test_riquadri(self):
        l = carica_luogo(scheda(), "a.md", G)
        self.assertEqual(l.riquadri.linee, ["72"])
        self.assertEqual(l.riquadri.fermata, "2441")

    def test_cta_linea_assente_usa_la_prima(self):
        l = carica_luogo(scheda(), "a.md", G)
        self.assertIsNone(l.cta_linea)
        self.assertEqual(l.linea_invito, "72")

    def test_cta_linea_valida(self):
        l = carica_luogo(scheda(cta_linea='"72"'), "a.md", G)
        self.assertEqual(l.linea_invito, "72")

    def test_cta_linea_vuota_niente_linea(self):
        l = carica_luogo(scheda(cta_linea='""'), "a.md", G)
        self.assertEqual(l.cta_linea, "")
        self.assertIsNone(l.linea_invito)

    def test_cta_linea_non_tra_le_linee(self):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(scheda(cta_linea='"99"'), "a.md", G)
        self.assertEqual(e.exception.campo, "cta_linea")

    def test_cta_linea_non_testo(self):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(scheda(cta_linea="72"), "a.md", G)
        self.assertEqual(e.exception.campo, "cta_linea")

    def test_riquadri_mancanti(self):
        testo = scheda().split("[riquadri]")[0] + "+++\n"
        with self.assertRaises(SchedaError) as e:
            carica_luogo(testo, "a.md", G)
        self.assertEqual(e.exception.campo, "riquadri")

    def test_riquadri_linea_inesistente(self):
        testo = scheda().replace('linee = ["72"]', 'linee = ["73"]')
        with self.assertRaises(SchedaError) as e:
            carica_luogo(testo, "a.md", G)
        self.assertEqual(e.exception.campo, "riquadri.linee")

    def test_filtro_linee_fermata(self):
        testo = scheda().replace('[[fermata]]\ncodice = "2441"', '[[fermata]]\ncodice = "2441"\nlinee = ["72"]')
        self.assertEqual(carica_luogo(testo, "a.md", G).fermate[0].linee, ("72",))

    def test_filtro_linea_che_non_passa_li(self):
        testo = scheda().replace('[[fermata]]\ncodice = "2441"', '[[fermata]]\ncodice = "2441"\nlinee = ["VE1"]')
        with self.assertRaises(SchedaError) as e:
            carica_luogo(testo, "a.md", G)
        self.assertEqual(e.exception.campo, "fermata[1].linee")

    def test_campo_mancante(self):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(scheda(risposta=None), "a.md", G)
        self.assertEqual(e.exception.campo, "risposta")

    def test_categoria_sconosciuta(self):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(scheda(categoria='"pizzerie"'), "a.md", G)
        self.assertIn("stadi-e-arene", str(e.exception))

    def test_zona_sconosciuta(self):
        with self.assertRaises(SchedaError):
            carica_luogo(scheda(zona='"marte"'), "a.md", G)

    def test_fermata_inesistente_nei_passi(self):
        testo = scheda().replace("{fermata:2441}", "{fermata:9999}")
        with self.assertRaises(SchedaError) as e:
            carica_luogo(testo, "a.md", G)
        self.assertEqual(e.exception.campo, "partenza[1].passi")

    def test_slug_non_valido(self):
        with self.assertRaises(SchedaError):
            carica_luogo(scheda(), "Allianz Stadium.md", G)

    def test_tipo_sbagliato(self):
        with self.assertRaises(SchedaError):
            carica_luogo(scheda().replace('tipo = "luogo"', 'tipo = "evento"'), "a.md", G)

    def test_campo_sconosciuto(self):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(scheda(sponsor='"x"'), "a.md", G)
        self.assertIn("sponsor", str(e.exception))

class ControlliCompleti(unittest.TestCase):
    def test_segnaposto_sbagliato_in_una_risposta_frequente(self):
        testo = scheda().replace('r = "Circa 40 minuti."', 'r = "Vai al {fermata:9999}."')
        with self.assertRaises(SchedaError) as e:
            carica_luogo(testo, "a.md", G)
        self.assertEqual(e.exception.campo, "domanda[1].r")

    def test_segnaposto_sbagliato_nel_corpo(self):
        testo = scheda() + "\nTesto con la linea {99}.\n"
        with self.assertRaises(SchedaError) as e:
            carica_luogo(testo, "a.md", G)
        self.assertEqual(e.exception.campo, "corpo")

    def test_chiave_sconosciuta_in_fermata(self):
        testo = scheda().replace('codice = "2441"', 'codice = "2441"\nsconosciuto = "x"')
        with self.assertRaises(SchedaError) as e:
            carica_luogo(testo, "a.md", G)
        self.assertEqual(e.exception.campo, "fermata[1]")
        self.assertIn("sconosciuto", str(e.exception))

    def test_passi_stringa_invece_di_lista(self):
        testo = scheda().replace('passi = ["Bus {72} fino a {fermata:2441}."]', 'passi = "Bus {72}"')
        with self.assertRaises(SchedaError) as e:
            carica_luogo(testo, "a.md", G)
        self.assertEqual(e.exception.campo, "partenza[1].passi")

    def test_partenza_non_tabella(self):
        blocco = '[[partenza]]\nda = "Da Porta Susa"\ntempo = "circa 40 minuti"\npassi = ["Bus {72} fino a {fermata:2441}."]'
        testo = scheda().replace(blocco, 'partenza = ["x"]')
        self.assertNotIn("[[partenza]]", testo)
        with self.assertRaises(SchedaError) as e:
            carica_luogo(testo, "a.md", G)
        self.assertEqual(e.exception.campo, "partenza")

    def test_og_image_formato(self):
        for brutto in ('"../x.jpg"', '"X.jpg"', '"og.gif"', '"og"'):
            with self.assertRaises(SchedaError, msg=brutto) as e:
                carica_luogo(scheda(og_image=brutto), "a.md", G)
            self.assertEqual(e.exception.campo, "og_image")

    def test_consiglio_fermata_inesistente(self):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(scheda(consiglio='{fermate = ["9999"]}'), "a.md", G)
        self.assertEqual(e.exception.campo, "consiglio.fermate")
        self.assertIn("9999", str(e.exception))

    def test_consiglio_linea_inesistente(self):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(scheda(consiglio='{linee = ["72", "999"]}'), "a.md", G)
        self.assertEqual(e.exception.campo, "consiglio.linee")
        self.assertIn("999", str(e.exception))

    def test_consiglio_valori_esistenti(self):
        l = carica_luogo(scheda(consiglio='{fermate = ["2441"], linee = ["72"]}'), "a.md", G)
        self.assertEqual(l.consiglio["linee"], ["72"])

    def test_consiglio_non_tabella(self):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(scheda(consiglio='"x"'), "a.md", G)
        self.assertEqual(e.exception.campo, "consiglio")

    def test_titolo_con_segnaposto_sbagliato(self):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(scheda(titolo='"Vai da {99}"'), "a.md", G)
        self.assertEqual(e.exception.campo, "titolo")
