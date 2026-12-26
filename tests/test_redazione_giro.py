import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from redazione.__main__ import giro
from redazione.rete import ErroreFonte
from tests.test_redazione_scena import scarica as scarica_scena

RADICE = Path(__file__).resolve().parent.parent
DATI = Path(__file__).resolve().parent / "redazione_dati"
L = "https://eventi.comune.torino.it/calendario/"


def scarica(url):
    if "event-categories" in url:
        return (DATI / "comune-categorie.json").read_bytes()
    if "/wp/v2/events" in url:
        if "&page=1" not in url:
            raise ErroreFonte("HTTP 400")
        return json.dumps([{"id": 9, "title": {"rendered": "T. REX VS. T. REX"}, "event_start_date": "2026-12-17",
                            "event_end_date": "2028-01-31", "event-categories": [31], "link": L + "trex/",
                            "excerpt": {"rendered": ""}}]).encode()
    if url == L + "trex/ical/":
        return (DATI / "trex.ics").read_bytes()
    if "atts.to.it" in url:
        raise ErroreFonte("ATTS giù")
    if "circololettori.it" in url:
        return (DATI / "circolo.html").read_bytes()
    if "ogrtorino.it" in url:
        return (DATI / "ogr.html").read_bytes()
    if "museireali" in url:
        return (DATI / "museireali.ics").read_bytes()
    if "bct.comune.torino.it/eventi-attivita?" in url:
        return (DATI / "bct-elenco-1.html").read_bytes()
    if "bct.comune.torino.it/eventi-attivita/" in url:
        return (DATI / "bct-evento.html").read_bytes()
    if "cascinaroccafranca.it" in url:
        return (DATI / "case-roccafranca.xml").read_bytes()
    if "cecchipoint.it" in url:
        return (DATI / "case-cecchipoint.xml").read_bytes()
    if any(s in url for s in ("torinoartgalleries.it", "magazzinosulpo.com", "offtopictorino.it", "museoarteurbana.it",
                              "maotorino.it")):
        return scarica_scena(url)
    raise AssertionError(url)


class Giro(unittest.TestCase):
    def test_mattina(self):
        with tempfile.TemporaryDirectory() as t:
            stato = Path(t)
            out = giro(date(2026, 12, 11), RADICE, stato, scarica)
            self.assertEqual(out["fonti"]["comune"], "ok")
            self.assertTrue(out["fonti"]["atts"].startswith("errore"))
            self.assertEqual([out["fonti"][k] for k in ("circolo", "ogr", "museireali", "biblioteche", "roccafranca",
                                                        "cecchipoint", "gallerie", "magazzino", "offtopic", "mau",
                                                        "mao")], ["ok"] * 11)
            trex = [p for p in out["proposte"] if p["id"] == "comune-9"][0]
            self.assertEqual(trex["stato"], "entra")
            self.assertTrue(trex["fermate"])
            self.assertTrue((stato / "proposte" / "2026-12-11.json").exists())
            # Il giorno dopo lo stesso evento non torna.
            dopo = giro(date(2026, 12, 12), RADICE, stato, scarica)
            self.assertNotIn("comune-9", [p["id"] for p in dopo["proposte"]])


class Repliche(unittest.TestCase):
    def test_stesso_spettacolo_una_volta(self):
        def scarica2(url):
            if "/wp/v2/events" in url and "&page=1" in url:
                righe = [{"id": i, "title": {"rendered": "La città che ha tante voci"}, "event_start_date": g,
                          "event_end_date": g, "event-categories": [31], "link": L + "trex/",
                          "excerpt": {"rendered": ""}} for i, g in ((7, "2026-12-14"), (8, "2026-12-15"))]
                return json.dumps(righe).encode()
            return scarica(url)
        with tempfile.TemporaryDirectory() as t:
            out = giro(date(2026, 12, 11), RADICE, Path(t), scarica2)
            ids = [p["id"] for p in out["proposte"] if p["titolo"] == "La città che ha tante voci"]
            self.assertEqual(ids, ["comune-7"])


class FonteRotta(unittest.TestCase):
    def test_un_errore_imprevisto_ferma_solo_quella_fonte(self):
        def scarica3(url):
            if "ogrtorino.it" in url:
                raise RuntimeError("imprevisto")
            return scarica(url)
        with tempfile.TemporaryDirectory() as t:
            out = giro(date(2026, 12, 11), RADICE, Path(t), scarica3)
            self.assertTrue(out["fonti"]["ogr"].startswith("errore"))
            self.assertEqual(out["fonti"]["comune"], "ok")
            self.assertTrue((Path(t) / "proposte" / "2026-12-11.json").exists())


class LimiteScena(unittest.TestCase):
    def test_al_massimo_tre_e_gli_avvisi_a_parte(self):
        with tempfile.TemporaryDirectory() as t:
            out = giro(date(2027, 1, 6), RADICE, Path(t), scarica)
            scena = [p for p in out["proposte"] if p["id"].startswith("scena-")]
            chiedere = [p for p in scena if p["stato"] != "avviso"]
            avvisi = [p for p in scena if p["stato"] == "avviso"]
            self.assertEqual(len(chiedere), 3)
            self.assertTrue(1 <= len(avvisi) <= 3)
            self.assertTrue(all(p["stato"] == "dubbio" and p["fermate"] for p in chiedere))

    def test_una_sola_mostra_gia_aperta_per_mattina(self):
        with tempfile.TemporaryDirectory() as t:
            aperte = []
            for g in (26, 27):
                out = giro(date(2026, 12, g), RADICE, Path(t), scarica)
                aperte.append([p["id"] for p in out["proposte"] if p["id"].startswith("scena-gallerie")])
            self.assertEqual([len(a) for a in aperte], [1, 1])
            self.assertNotEqual(aperte[0], aperte[1])
