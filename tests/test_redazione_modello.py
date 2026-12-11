import unittest
from datetime import date

from redazione.modello import Candidato, Proposta, proposta_in_json


def candidato(**k):
    base = dict(id="comune-1", titolo="Festa", inizio=date(2026, 12, 19), fine=date(2026, 12, 19),
                ora=None, luogo="Via Roma 1, Torino", coordinate=(45.07, 7.68), prezzo="gratis",
                categorie=("Festival",), fonte_nome="Città di Torino", fonte_url="https://example.org/e", testo="")
    base.update(k)
    return Candidato(**base)


class Modello(unittest.TestCase):
    def test_json(self):
        p = Proposta(candidato=candidato(), stato="entra", motivo="festival",
                     fermate=[{"nome": "Po", "distanza_m": 192, "linee": ["6", "18"]}],
                     giorno=date(2026, 12, 18), formato="post")
        j = proposta_in_json(p)
        self.assertEqual(j["id"], "comune-1")
        self.assertEqual(j["inizio"], "2026-12-19")
        self.assertEqual(j["giorno"], "2026-12-18")
        self.assertEqual(j["coordinate"], [45.07, 7.68])
        self.assertEqual(j["formato"], "post")

    def test_giorno_vuoto(self):
        p = Proposta(candidato=candidato(coordinate=None), stato="dubbio", motivo="manca il luogo",
                     fermate=[], giorno=None, formato="da decidere")
        j = proposta_in_json(p)
        self.assertIsNone(j["giorno"])
        self.assertIsNone(j["coordinate"])
