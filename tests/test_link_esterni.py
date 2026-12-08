# Ogni link verso un sito che non è nostro ha rel="nofollow noopener" (spec 3b.1, «Link esterni»).
import tempfile
import unittest
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from zoneinfo import ZoneInfo
from motore.build import build
from motore.layout import PROPRI, link_esterno, rel_esterno

RADICE = Path(__file__).resolve().parent.parent


class _Link(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.link: list[tuple[str, str]] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and (a.get("href") or "").startswith(("http://", "https://")):
            self.link.append((a["href"], a.get("rel") or ""))


class LinkEsterni(unittest.TestCase):
    def test_rel(self):
        self.assertEqual(rel_esterno("https://www.gtt.to.it"), "nofollow noopener")
        self.assertEqual(rel_esterno("https://arriva-to.it/privacy.html"), "noopener")
        self.assertEqual(rel_esterno("https://flbanca.github.io/arrivato-dati/"), "noopener")
        self.assertEqual(link_esterno("https://a.it/?x=1&y=2", "Sito"),
                         '<a href="https://a.it/?x=1&amp;y=2" rel="nofollow noopener">Sito</a>')

    def test_sito_costruito(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "_site"
            build(RADICE, out, datetime(2026, 12, 8, 12, 0, tzinfo=ZoneInfo("Europe/Rome")))
            sbagliati = []
            for pagina in sorted(out.rglob("*.html")):
                p = _Link()
                p.feed(pagina.read_text(encoding="utf-8"))
                for href, rel in p.link:
                    nostro = href.startswith(PROPRI)
                    if not nostro and "nofollow" not in rel.split():
                        sbagliati.append(f"{pagina.relative_to(out)}: {href}")
                    if nostro and "nofollow" in rel.split():
                        sbagliati.append(f"{pagina.relative_to(out)}: nofollow su un link nostro {href}")
            self.assertEqual(sbagliati, [])
