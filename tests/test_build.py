import json
import shutil
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import os
from motore.build import build, carica_luoghi
from motore.errori import SchedaError
from motore.gtfs import Gtfs

RADICE = Path(__file__).resolve().parent.parent

class Build(unittest.TestCase):
    def test_sito_completo(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "_site"
            build(RADICE, out, datetime(2026, 12, 3, 5, 0, tzinfo=ZoneInfo("Europe/Rome")))
            for p in ["index.html", "privacy.html", "CNAME", ".nojekyll", "style.css", "social/posts.json",
                      "come-arrivare/index.html", "come-arrivare/allianz-stadium.html", "come-arrivare/come-arrivare.css",
                      "come-arrivare/og-allianz-stadium.jpg", "sitemap.xml", "llms.txt", "consigli/feed.json"]:
                self.assertTrue((out / p).exists(), p)
            for p in ["come-arrivare/musei/index.html", "come-arrivare/stadi-e-arene/index.html",
                      "come-arrivare/zona/centro/index.html", "come-arrivare/indice.json", "come-arrivare/cerca.js",
                      "icone/tram.svg"]:
                self.assertTrue((out / p).exists(), p)
            self.assertIn("https://arrivato.flbanca.it/come-arrivare/musei/", (out / "sitemap.xml").read_text())
            for p in ["motore", "tests", "schede", "dati", ".github"]:
                self.assertFalse((out / p).exists(), p)
            feed = json.loads((out / "consigli/feed.json").read_text())
            self.assertEqual([t["id"] for t in feed["tips"]], ["villaggio-natale-2026"])
            self.assertEqual(feed["updatedAt"], "2026-12-03T05:00:00+01:00")


ADESSO = datetime(2026, 12, 3, 5, 0, tzinfo=ZoneInfo("Europe/Rome"))


class FileNonPubblicati(unittest.TestCase):
    def test_gitignore_e_htmlvalidate_assenti(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "_site"
            build(RADICE, out, ADESSO)
            self.assertFalse((out / ".gitignore").exists())
            self.assertFalse((out / ".htmlvalidate.json").exists())


class UscitaSicura(unittest.TestCase):
    def test_rifiuta_radice_antenati_e_cartelle_del_repo(self):
        for uscita in (RADICE, RADICE / "schede", RADICE.parent, RADICE / "_site" / "x"):
            with self.assertRaises(SchedaError, msg=str(uscita)):
                build(RADICE, uscita, ADESSO)
        self.assertTrue((RADICE / "schede" / "luoghi").is_dir())
        self.assertTrue((RADICE / "motore").is_dir())

    def test_cartella_temporanea_ok(self):
        with tempfile.TemporaryDirectory() as t:
            build(RADICE, Path(t) / "fuori", ADESSO)
            self.assertTrue((Path(t) / "fuori" / "index.html").exists())


class ImmagineOg(unittest.TestCase):
    def test_immagine_mancante(self):
        with tempfile.TemporaryDirectory() as t:
            radice = Path(t)
            shutil.copytree(RADICE / "schede", radice / "schede")
            (radice / "come-arrivare").mkdir()
            gtfs = Gtfs.da_file(RADICE / "dati" / "fermate.json")
            with self.assertRaises(SchedaError) as e:
                carica_luoghi(radice, gtfs)
            self.assertIn("og_image", str(e.exception))
            self.assertIn("schede/luoghi/", str(e.exception))
            self.assertIn("non esiste", str(e.exception))
            for f in (RADICE / "come-arrivare").glob("og-*"):
                shutil.copy(f, radice / "come-arrivare" / f.name)
            self.assertTrue(carica_luoghi(radice, gtfs))
