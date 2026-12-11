import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from redazione.__main__ import giro
from redazione.rete import ErroreFonte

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
    raise AssertionError(url)


class Giro(unittest.TestCase):
    def test_mattina(self):
        with tempfile.TemporaryDirectory() as t:
            stato = Path(t)
            out = giro(date(2026, 12, 11), RADICE, stato, scarica)
            self.assertEqual(out["fonti"]["comune"], "ok")
            self.assertTrue(out["fonti"]["atts"].startswith("errore"))
            trex = [p for p in out["proposte"] if p["id"] == "comune-9"][0]
            self.assertEqual(trex["stato"], "entra")
            self.assertTrue(trex["fermate"])
            self.assertTrue((stato / "proposte" / "2026-12-11.json").exists())
            # Il giorno dopo lo stesso evento non torna.
            dopo = giro(date(2026, 12, 12), RADICE, stato, scarica)
            self.assertNotIn("comune-9", [p["id"] for p in dopo["proposte"]])
