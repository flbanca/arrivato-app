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
              '[[fermata]]', 'codice = "2441"', '[[domanda]]', 'd = "Quanto ci vuole?"', 'r = "Circa 40 minuti."']
    return "+++\n" + "\n".join(righe) + "\n+++\n"

class CaricaLuogo(unittest.TestCase):
    def test_valido(self):
        l = carica_luogo(scheda(), "allianz-stadium.md", G)
        self.assertEqual(l.slug, "allianz-stadium")
        self.assertEqual(l.ultimo_controllo, date(2026, 11, 27))
        self.assertEqual(l.partenze[0].passi, ["Bus {72} fino a {fermata:2441}."])
        self.assertEqual(l.fermate[0].codice, "2441")
        self.assertIsNone(l.consiglio)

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
