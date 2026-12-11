import unittest
from datetime import date

from redazione.modello import Proposta
from redazione.slot import assegna
from tests.test_redazione_modello import candidato

OGGI = date(2026, 12, 11)


def post(giorno, tipo="feed", stato="scheduled"):
    return {"type": tipo, "publish_at": f"{giorno}T12:30:00+01:00", "status": stato}


def prop(id_, inizio, stato="entra"):
    return Proposta(candidato=candidato(id=id_, inizio=inizio, fine=inizio), stato=stato, motivo="")


class Slot(unittest.TestCase):
    def test_post_il_giorno_prima(self):
        p = prop("a", date(2026, 12, 19))
        assegna([p], {"posts": []}, OGGI)
        self.assertEqual((p.giorno, p.formato), (date(2026, 12, 18), "post"))

    def test_giorno_prima_pieno_allora_stesso_giorno(self):
        p = prop("a", date(2026, 12, 19))
        assegna([p], {"posts": [post("2026-12-18", "carousel")]}, OGGI)
        self.assertEqual((p.giorno, p.formato), (date(2026, 12, 19), "post"))

    def test_saltati_non_contano(self):
        p = prop("a", date(2026, 12, 19))
        assegna([p], {"posts": [post("2026-12-18", stato="skipped")]}, OGGI)
        self.assertEqual(p.giorno, date(2026, 12, 18))

    def test_pieni_allora_storia(self):
        p = prop("a", date(2026, 12, 19))
        assegna([p], {"posts": [post("2026-12-18"), post("2026-12-19", "reel")]}, OGGI)
        self.assertEqual((p.giorno, p.formato), (date(2026, 12, 19), "storia"))

    def test_tutto_pieno_allora_consiglio(self):
        p = prop("a", date(2026, 12, 19))
        assegna([p], {"posts": [post("2026-12-18"), post("2026-12-19"), post("2026-12-19", "story")]}, OGGI)
        self.assertEqual((p.giorno, p.formato), (None, "consiglio"))

    def test_due_eventi_non_si_pestano(self):
        a, b = prop("a", date(2026, 12, 19)), prop("b", date(2026, 12, 19))
        assegna([b, a], {"posts": []}, OGGI)
        self.assertEqual((a.giorno, a.formato), (date(2026, 12, 18), "post"))
        self.assertEqual((b.giorno, b.formato), (date(2026, 12, 19), "post"))

    def test_oggi_solo_storia(self):
        p = prop("a", OGGI)
        assegna([p], {"posts": []}, OGGI)
        self.assertEqual((p.giorno, p.formato), (OGGI, "storia"))

    def test_avviso_e_dubbio(self):
        a, d = prop("a", date(2026, 12, 13), "avviso"), prop("d", date(2026, 12, 13), "dubbio")
        assegna([a, d], {"posts": []}, OGGI)
        self.assertEqual((a.giorno, a.formato), (None, "avviso"))
        self.assertEqual((d.giorno, d.formato), (None, "da decidere"))
