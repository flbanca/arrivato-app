import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from redazione import mattino

ROMA = ZoneInfo("Europe/Rome")
OGGI = date(2026, 12, 12)
ORA = datetime(2026, 12, 12, 7, 50, tzinfo=ROMA)


def proposta(id_, stato="entra", formato="consiglio", giorno=None, inizio="2026-12-17", fine="2026-12-17", titolo=None):
    return {"id": id_, "titolo": titolo or id_.upper(), "inizio": inizio, "fine": fine, "ora": None,
            "luogo": "Mole", "coordinate": [45.069, 7.693], "prezzo": "gratis", "categorie": [],
            "fonte_nome": "Città di Torino", "fonte_url": "https://example.org/" + id_, "stato": stato,
            "motivo": "prova", "fermate": [], "giorno": giorno, "formato": formato}


def scrivi(stato, giorno, proposte, fonti=None):
    d = stato / "proposte"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{giorno}.json").write_text(json.dumps({
        "data": giorno, "generato": giorno + "T07:00:00+01:00",
        "fonti": fonti or {"comune": "ok", "atts": "ok"}, "proposte": proposte}), encoding="utf-8")


class Base(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.stato = Path(self._t.name)

    def tearDown(self):
        self._t.cleanup()


class DaChiedere(Base):
    def test_solo_entra_e_dubbio_in_ordine(self):
        scrivi(self.stato, "2026-12-12", [
            proposta("avv", stato="avviso", formato="avviso"),
            proposta("dub", stato="dubbio", formato="da decidere"),
            proposta("cons", inizio="2026-12-13", fine="2026-12-13"),
            proposta("post", formato="post", giorno="2026-12-16"),
            proposta("sto", formato="storia", giorno="2026-12-14", inizio="2026-12-14", fine="2026-12-14"),
        ])
        self.assertEqual([p["id"] for p in mattino.da_chiedere(self.stato, OGGI)], ["sto", "post", "cons", "dub"])

    def test_ieri_torna_una_volta_sola(self):
        scrivi(self.stato, "2026-12-10", [proposta("vecchia")])
        scrivi(self.stato, "2026-12-11", [proposta("ieri"), proposta("scartata")])
        scrivi(self.stato, "2026-12-12", [proposta("oggi")])
        mattino.registra(self.stato, "scartata", "scarta", ORA)
        lista = mattino.da_chiedere(self.stato, OGGI)
        self.assertEqual(sorted(p["id"] for p in lista), ["ieri", "oggi"])
        self.assertTrue(next(p for p in lista if p["id"] == "ieri")["da_ieri"])
        self.assertFalse(next(p for p in lista if p["id"] == "oggi")["da_ieri"])

    def test_piu_tardi_torna_il_giorno_dopo(self):
        scrivi(self.stato, "2026-12-11", [proposta("x")])
        mattino.registra(self.stato, "x", "piu-tardi", ORA)
        self.assertEqual([p["id"] for p in mattino.da_chiedere(self.stato, OGGI)], ["x"])
        mattino.registra(self.stato, "x", "teniamo", ORA)
        self.assertEqual(mattino.da_chiedere(self.stato, OGGI), [])

    def test_evento_finito_e_giorno_passato(self):
        scrivi(self.stato, "2026-12-11", [
            proposta("finito", inizio="2026-12-11", fine="2026-12-11"),
            proposta("slot", formato="storia", giorno="2026-12-11", inizio="2026-12-11", fine="2026-12-20"),
        ])
        lista = mattino.da_chiedere(self.stato, OGGI)
        self.assertEqual([p["id"] for p in lista], ["slot"])
        self.assertEqual((lista[0]["formato"], lista[0]["giorno"]), ("consiglio", None))

    def test_massimo(self):
        scrivi(self.stato, "2026-12-12", [proposta(f"p{i}") for i in range(10)])
        self.assertEqual(len(mattino.da_chiedere(self.stato, OGGI, massimo=8)), 8)

    def test_avvisi(self):
        scrivi(self.stato, "2026-12-12", [proposta("a", stato="avviso", titolo="Cristina Donà"), proposta("b")])
        self.assertEqual(mattino.avvisi(self.stato, OGGI), ["Cristina Donà"])


class Registra(Base):
    def test_risposta_sconosciuta(self):
        with self.assertRaises(ValueError):
            mattino.registra(self.stato, "x", "forse", ORA)

    def test_vince_l_ultima(self):
        mattino.registra(self.stato, "x", "piu-tardi", ORA)
        mattino.registra(self.stato, "x", "teniamo", ORA, nota="solo storia")
        self.assertEqual(mattino.decisioni(self.stato), {"x": "teniamo"})
        ultima = json.loads((self.stato / "decisioni.jsonl").read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual(ultima, {"id": "x", "risposta": "teniamo", "ora": "2026-12-12T07:50:00+01:00", "nota": "solo storia"})


class Riga(Base):
    def test_una_proposta(self):
        scrivi(self.stato, "2026-12-12", [proposta("trex", titolo="T. REX VS. T. REX", fine="2028-01-31")])
        self.assertEqual(mattino.riga(self.stato, OGGI),
                         "Fra, 1 proposta: T. REX VS. T. REX, dal 17 dicembre. Rispondi in Redazione.")

    def test_piu_proposte_e_una_fonte_giu(self):
        scrivi(self.stato, "2026-12-12", [proposta("a", titolo="Choco Tram", inizio="2026-12-12", fine="2026-12-12"),
                                          proposta("b")], fonti={"comune": "ok", "atts": "errore: HTTP 503"})
        self.assertEqual(mattino.riga(self.stato, OGGI),
                         "Fra, 2 proposte: Choco Tram, oggi. Rispondi in Redazione. ATTS non ha risposto.")

    def test_due_fonti_giu(self):
        scrivi(self.stato, "2026-12-12", [], fonti={"comune": "errore: x", "atts": "errore: y"})
        self.assertEqual(mattino.riga(self.stato, OGGI),
                         "Fra, oggi niente di nuovo da decidere. La Città e ATTS non hanno risposto.")

    def test_in_corso_e_un_giorno(self):
        scrivi(self.stato, "2026-12-12", [proposta("m", titolo="Mostra", inizio="2026-12-10", fine="2027-02-01")])
        self.assertIn("Mostra, fino al 1 febbraio 2027.", mattino.riga(self.stato, OGGI))
        scrivi(self.stato, "2026-12-12", [proposta("c", titolo="Cabaret", inizio="2026-12-19", fine="2026-12-19")])
        self.assertIn("Cabaret, il 19 dicembre.", mattino.riga(self.stato, OGGI))

    def test_titolo_lungo(self):
        t = "Viaggio sui binari del tempo: dalle stragi naziste alla Liberazione in tram"
        scrivi(self.stato, "2026-12-12", [proposta("v", titolo=t, inizio="2026-12-13", fine="2026-12-13")])
        self.assertEqual(mattino.riga(self.stato, OGGI),
                         "Fra, 1 proposta: Viaggio sui binari del tempo: dalle stragi naziste alla…, "
                         "il 13 dicembre. Rispondi in Redazione.")

    def test_motore_fermo(self):
        self.assertEqual(mattino.riga(self.stato, OGGI),
                         "Fra, stamattina il motore non ha girato. Scrivimi in Redazione e guardo cosa è successo.")


class Ricontrolli(unittest.TestCase):
    CODA = {"posts": [
        {"id": "2026-12-15-storia-concerto", "publish_at": "2026-12-15T12:30:00+01:00", "status": "scheduled",
         "check_before": ["ok al post", "14/12: ricontrollare che le prenotazioni aprano il 15"]},
        {"id": "2026-12-19-storia-cabaret", "publish_at": "2026-12-19T12:30:00+01:00", "status": "scheduled",
         "check_before": ["ok al post", "18/12: ricontrollare data e orario"]},
        {"id": "2026-12-12-uscito", "publish_at": "2026-12-12T09:00:00+01:00", "status": "published",
         "check_before": ["ok al post", "11/12: ricontrollare"]},
        {"id": "2027-01-02-capodanno", "publish_at": "2027-01-02T12:30:00+01:00", "status": "scheduled",
         "check_before": ["30/12: ricontrollare il programma"]},
    ]}

    def test_il_giorno_giusto(self):
        self.assertEqual(mattino.ricontrolli(self.CODA, date(2026, 12, 14)), [
            {"id": "2026-12-15-storia-concerto", "uscita": "2026-12-15T12:30:00+01:00", "giorno": "2026-12-14",
             "cosa": "ricontrollare che le prenotazioni aprano il 15"}])

    def test_uno_saltato_resta_fino_all_uscita(self):
        ids = [r["id"] for r in mattino.ricontrolli(self.CODA, date(2026, 12, 15))]
        self.assertEqual(ids, ["2026-12-15-storia-concerto"])
        self.assertEqual(mattino.ricontrolli(self.CODA, date(2026, 12, 16)), [])

    def test_gia_fatto(self):
        self.assertEqual(mattino.ricontrolli(self.CODA, date(2026, 12, 14), {"ricontrollo:2026-12-15-storia-concerto"}), [])

    def test_a_cavallo_dell_anno_e_niente_prima(self):
        self.assertEqual(mattino.ricontrolli(self.CODA, date(2026, 12, 13)), [])
        self.assertEqual([r["giorno"] for r in mattino.ricontrolli(self.CODA, date(2026, 12, 30))], ["2026-12-30"])


class RigaDiComando(Base):
    def test_letto_solo_dopo_la_notifica(self):
        scrivi(self.stato, "2026-12-12", [])
        argomenti = ["--oggi", "2026-12-12", "--stato", str(self.stato)]
        with redirect_stdout(io.StringIO()):
            mattino.main(["riga"] + argomenti)
        self.assertFalse(mattino.letto(self.stato, OGGI))
        mattino.main(["letto"] + argomenti)
        self.assertTrue(mattino.letto(self.stato, OGGI))

    def test_lista_e_registra(self):
        scrivi(self.stato, "2026-12-12", [proposta("a"), proposta("z", stato="avviso", titolo="Concerto")])
        buf = io.StringIO()
        with redirect_stdout(buf):
            mattino.main(["registra", "a", "scarta", "--stato", str(self.stato)])
            mattino.main(["lista", "--oggi", "2026-12-12", "--stato", str(self.stato)])
        out = json.loads(buf.getvalue().split("\n", 1)[1])
        self.assertEqual((out["da_chiedere"], out["avvisi"]), ([], ["Concerto"]))
        self.assertIsInstance(out["ricontrolli"], list)


if __name__ == "__main__":
    unittest.main()
