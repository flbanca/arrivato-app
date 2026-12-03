# tests/test_calendario.py
import unittest
from dataclasses import replace
from datetime import datetime
from zoneinfo import ZoneInfo
from motore.calendario import stato_temporale, questa_settimana, prossimi, conclusi, per_mese, quando
from motore.evento import carica_evento
from tests.test_evento import scheda, LUOGHI
from tests.test_pagine import G

R = ZoneInfo("Europe/Rome")
def ev(slug, inizio, fine):
    return carica_evento(scheda(inizio=inizio, fine=fine), f"{slug}.md", G, LUOGHI)

A = ev("a-2026", "2026-12-15T21:00:00", "2026-12-15T23:30:00")
B = ev("b-2026", "2026-12-05", "2027-01-06")
C = ev("c-2026", "2026-11-29", "2026-11-29")
D = ev("d-2026", "2026-12-23", "2026-12-23")

class Tempo(unittest.TestCase):
    def test_stati(self):
        t = datetime(2026, 12, 10, 12, 0, tzinfo=R)
        self.assertEqual([stato_temporale(x, t) for x in (A, B, C)], ["prossimo", "in_corso", "concluso"])

    def test_fine_inclusa_fino_a_mezzanotte(self):
        self.assertEqual(stato_temporale(C, datetime(2026, 11, 29, 23, 59, 59, tzinfo=R)), "in_corso")
        self.assertEqual(stato_temporale(C, datetime(2026, 11, 30, 0, 0, 0, tzinfo=R)), "concluso")

    def test_questa_settimana(self):
        t = datetime(2026, 12, 10, 5, 0, tzinfo=R)
        self.assertEqual([x.slug for x in questa_settimana([A, B, C, D], t)], ["b-2026", "a-2026"])
        t2 = datetime(2026, 12, 16, 5, 0, tzinfo=R)
        self.assertEqual([x.slug for x in questa_settimana([A, B, C, D], t2)], ["b-2026", "d-2026"])

    def test_prossimi_e_conclusi(self):
        t = datetime(2026, 12, 10, 5, 0, tzinfo=R)
        self.assertEqual([x.slug for x in prossimi([A, B, C, D], t)], ["b-2026", "a-2026", "d-2026"])
        self.assertEqual([x.slug for x in conclusi([A, B, C, D], t)], ["c-2026"])

    def test_per_mese(self):
        self.assertEqual([m for m, _ in per_mese([A, B, C, D])], ["novembre 2026", "dicembre 2026"])

    def test_quando(self):
        self.assertEqual(quando(A), "martedì 15 dicembre 2026, 21:00–23:30")
        self.assertEqual(quando(B), "sabato 5 dicembre 2026 – mercoledì 6 gennaio 2027")
        self.assertEqual(quando(C), "domenica 29 novembre 2026")

    def test_ora_legale(self):
        e = ev("e-2027", "2027-03-28T01:30:00", "2027-03-28T04:00:00")   # cambio d'ora
        self.assertEqual(e.fine.utcoffset().total_seconds(), 7200)
