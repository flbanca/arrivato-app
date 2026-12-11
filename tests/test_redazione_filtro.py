import unittest
from datetime import date

from redazione.filtro import classifica
from tests.test_redazione_modello import candidato

OGGI = date(2026, 12, 11)


class Filtro(unittest.TestCase):
    def stato(self, **k):
        return classifica(candidato(**k), OGGI)[0]

    def test_trex_apre(self):
        self.assertEqual(self.stato(titolo="T. REX VS. T. REX", categorie=("Mostra",), prezzo="pagamento",
                                    inizio=date(2026, 12, 17), fine=date(2028, 1, 31)), "entra")

    def test_mostra_gia_aperta(self):
        self.assertEqual(self.stato(categorie=("Mostra",), inizio=date(2026, 10, 1), fine=date(2027, 2, 1)), "scarta")

    def test_biblioteca(self):
        self.assertEqual(self.stato(titolo="Apertura Biblioteca Centrale", categorie=("Varie",)), "entra")

    def test_classico_senza_luogo(self):
        self.assertEqual(self.stato(titolo="Festival del Classico", categorie=("Festival",), coordinate=None), "dubbio")

    def test_concerto_a_pagamento(self):
        self.assertEqual(self.stato(titolo="Cristina Donà", categorie=("Musica",), prezzo="pagamento"), "avviso")

    def test_concerto_gratis(self):
        self.assertEqual(self.stato(titolo="Decorare il tempo con la musica", categorie=("Musica",), prezzo="gratis"), "entra")

    def test_stagione_teatrale(self):
        self.assertEqual(self.stato(categorie=("Teatro",), inizio=date(2026, 12, 1), fine=date(2027, 3, 1)), "scarta")

    def test_assemblea(self):
        self.assertEqual(self.stato(titolo="Assemblea Teatro: storia di un figlio", categorie=("Teatro",)), "scarta")

    def test_atts_senza_luogo_entra(self):
        self.assertEqual(self.stato(titolo="Choco Tram", fonte_nome="ATTS", categorie=("Tram storico",),
                                    coordinate=None, prezzo="pagamento"), "entra")

    def test_in_corso_da_mesi(self):
        self.assertEqual(self.stato(titolo="Disegnare la città", categorie=("Varie",),
                                    inizio=date(2026, 10, 18), fine=date(2026, 12, 13)), "scarta")

    def test_riservato_ai_soci(self):
        self.assertEqual(self.stato(titolo="Cena di Natale 2026 riservata ai soci", fonte_nome="ATTS",
                                    categorie=("Tram storico",), coordinate=None), "scarta")

    def test_motivo_in_italiano(self):
        self.assertEqual(classifica(candidato(categorie=("Laboratorio",)), OGGI), ("scarta", "incontro o laboratorio"))
