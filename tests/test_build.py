import json
import shutil
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from motore.build import build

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
            for p in ["motore", "tests", "schede", "dati", ".github"]:
                self.assertFalse((out / p).exists(), p)
            feed = json.loads((out / "consigli/feed.json").read_text())
            self.assertEqual([t["id"] for t in feed["tips"]], ["villaggio-natale-2026"])
            self.assertEqual(feed["updatedAt"], "2026-12-03T05:00:00+01:00")
