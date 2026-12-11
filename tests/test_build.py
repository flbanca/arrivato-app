import json
import sys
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
                      "come-arrivare/og-allianz-stadium.jpg", "sitemap.xml", "llms.txt", "consigli/feed.json",
                      "consigli/pannello.json"]:
                self.assertTrue((out / p).exists(), p)
            for p in ["come-arrivare/musei/index.html", "come-arrivare/stadi-e-arene/index.html",
                      "come-arrivare/zona/centro/index.html", "come-arrivare/indice.json", "come-arrivare/cerca.js",
                      "icone/tram.svg", "icone/motivo.svg"]:
                self.assertTrue((out / p).exists(), p)
            self.assertIn("https://arriva-to.it/come-arrivare/musei/", (out / "sitemap.xml").read_text())
            for p in ["motore", "tests", "schede", "dati", ".github"]:
                self.assertFalse((out / p).exists(), p)
            feed = json.loads((out / "consigli/feed.json").read_text())
            ids = [t["id"] for t in feed["tips"]]
            # Un consiglio per scheda evento con [consiglio] attivo; l'elenco cresce con gli eventi, quindi
            # qui si controllano le regole, non la lista esatta.
            self.assertEqual(ids, sorted(ids))
            self.assertEqual(len(ids), len(set(ids)))
            self.assertIn("villaggio-natale-2026", ids)
            self.assertIn("cesare-cremonini-inalpi-arena-09-dicembre-2026", ids)
            schede = {p.stem for p in (RADICE / "schede" / "eventi").glob("*.md")}
            for t in feed["tips"]:
                if t["id"] != "villaggio-natale-2026":  # l'unico id diverso dal nome del file (pubblicato prima del motore)
                    self.assertIn(t["id"], schede)
            self.assertEqual(feed["updatedAt"], "2026-12-03T05:00:00+01:00")
            for pagina in out.rglob("*.html"):
                testo = pagina.read_text(encoding="utf-8")
                self.assertNotRegex(testo, r'href="[^"]*index\.html', f"{pagina.relative_to(out)} linka un index.html: la canonica è la cartella")


ADESSO = datetime(2026, 12, 3, 5, 0, tzinfo=ZoneInfo("Europe/Rome"))


class FileNonPubblicati(unittest.TestCase):
    def test_gitignore_e_htmlvalidate_assenti(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "_site"
            build(RADICE, out, ADESSO)
            self.assertFalse((out / ".gitignore").exists())
            self.assertFalse((out / ".htmlvalidate.json").exists())

    def test_studio_e_claude_non_pubblicati(self):
        from motore.build import ESCLUSI
        self.assertIn("studio", ESCLUSI)
        self.assertIn(".claude", ESCLUSI)
        self.assertIn("redazione", ESCLUSI)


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


SCHEDA_EVENTO = """+++
tipo = "evento"
nome = "{nome}"
categoria = "mercatini-e-feste"
luogo = "piazza-solferino"
inizio = {inizio}
fine = {fine}
stato = "{stato}"
fonte = "https://example.org/evento"
ultimo_controllo = 2026-12-03
{extra}+++
Il racconto.
"""


class ConEventi(unittest.TestCase):
    def repo(self, t, eventi: dict, rimandi: str | None = None, posti: dict | None = None, locali: dict | None = None):
        radice = Path(t) / "repo"
        shutil.copytree(RADICE, radice, ignore=shutil.ignore_patterns(".git", "_site", "__pycache__", ".superpowers"))
        (radice / "schede" / "eventi").mkdir(exist_ok=True)
        for nome, testo in eventi.items():
            (radice / "schede" / "eventi" / nome).write_text(testo, encoding="utf-8")
        if rimandi is not None:
            (radice / "dati" / "rimandi.toml").write_text(rimandi, encoding="utf-8")
        if posti:
            (radice / "schede" / "posti").mkdir(exist_ok=True)
            for nome, testo in posti.items():
                (radice / "schede" / "posti" / nome).write_text(testo, encoding="utf-8")
        if locali:
            (radice / "schede" / "locali").mkdir(exist_ok=True)
            for nome, testo in locali.items():
                (radice / "schede" / "locali" / nome).write_text(testo, encoding="utf-8")
        return radice

    LOCALE = ('+++\ntipo = "locale"\nnome = "Caffè di prova"\ncategoria = "bar-e-caffe"\n'
                'indirizzo = "Piazza Castello, Torino"\ncoordinate = [45.0711, 7.6857]\napertura = 2026-12-01\n'
                'etichetta = "Il caffè del mese"\nmese = "2026-12"\n'
                'ne_parlano = [{ testata = "Testata uno", url = "https://uno.example/a", data = 2026-12-01 }, '
                '{ testata = "Testata due", url = "https://due.example/b", data = 2026-11-20 }]\n'
                'descrizione = "Caffetteria di prova."\n'
                'ultimo_controllo = 2026-12-02\n+++\n')

    def test_locali_nel_sito(self):
        with tempfile.TemporaryDirectory() as t:
            radice = self.repo(t, {}, locali={"caffe-di-prova.md": self.LOCALE})
            out = Path(t) / "out"
            build(radice, out, ADESSO)
            pagina = (out / "locali/caffe-di-prova.html").read_text()
            self.assertIn('<li data-codice="472">', pagina)
            self.assertIn("Caffè di prova", (out / "locali/index.html").read_text())
            self.assertIn("https://arriva-to.it/locali/caffe-di-prova.html", (out / "sitemap.xml").read_text())
            self.assertIn("https://arriva-to.it/locali/caffe-di-prova.html", (out / "llms.txt").read_text())
            feed = json.loads((out / "consigli/feed.json").read_text())
            self.assertNotIn("caffe-di-prova", [x["id"] for x in feed["tips"]])
            self.assertIn('<a href="/locali/">Locali del mese</a>, con le fermate vicine.', (out / "come-arrivare/index.html").read_text().split("<footer")[0])

    def test_elenco_locali_sempre_presente(self):
        with tempfile.TemporaryDirectory() as t:
            radice = self.repo(t, {})
            shutil.rmtree(radice / "schede" / "locali", ignore_errors=True)  # le schede vere non contano qui
            out = Path(t) / "out"
            build(radice, out, ADESSO)
            self.assertIn("Per ora non ci sono segnalazioni.", (out / "locali/index.html").read_text())

    def test_rimando_da_locale_chiuso(self):
        with tempfile.TemporaryDirectory() as t:
            radice = self.repo(t, {}, '[[rimando]]\nda = "locali/chiuso.html"\na = "locali/index.html"\n')
            out = Path(t) / "out"
            build(radice, out, ADESSO)
            self.assertIn('url=/locali/index.html', (out / "locali/chiuso.html").read_text())

    def test_errore_nella_scheda_locale(self):
        rotta = self.LOCALE.replace('"bar-e-caffe"', '"negozi"')
        with tempfile.TemporaryDirectory() as t:
            radice = self.repo(t, {}, locali={"caffe-di-prova.md": rotta})
            with self.assertRaises(SchedaError) as e:
                build(radice, Path(t) / "out", ADESSO)
            self.assertIn("schede/locali/caffe-di-prova.md: categoria", str(e.exception))

    def due(self):
        return {
            "villaggio-di-natale-2026.md": SCHEDA_EVENTO.format(nome="Villaggio di Natale 2026", inizio="2026-12-05", fine="2027-01-06", stato="confermato", extra=""),
            "mercatino-vecchio-2025.md": SCHEDA_EVENTO.format(nome="Mercatino vecchio", inizio="2025-12-05", fine="2025-12-20", stato="anticipato dalla stampa", extra=""),
        }

    def test_eventi_nel_sito(self):
        with tempfile.TemporaryDirectory() as t:
            radice = self.repo(t, self.due(), '[[rimando]]\nda = "come-arrivare/vecchia.html"\na = "eventi/villaggio-di-natale-2026.html"\n')
            out = Path(t) / "out"
            build(radice, out, ADESSO)
            for p in ["eventi/index.html", "eventi/villaggio-di-natale-2026.html", "eventi/mercatino-vecchio-2025.html"]:
                self.assertTrue((out / p).exists(), p)
            sm = (out / "sitemap.xml").read_text()
            self.assertIn("https://arriva-to.it/eventi/villaggio-di-natale-2026.html", sm)
            self.assertIn("https://arriva-to.it/eventi/</loc>", sm)
            self.assertNotIn("vecchia.html", sm)
            ponte = (out / "come-arrivare/vecchia.html").read_text()
            self.assertIn('<link rel="canonical" href="https://arriva-to.it/eventi/villaggio-di-natale-2026.html">', ponte)
            self.assertIn('<meta http-equiv="refresh" content="0; url=/eventi/villaggio-di-natale-2026.html">', ponte)
            self.assertNotIn("noindex", ponte)
            self.assertIn("Questa pagina si è spostata", ponte)
            self.assertIn('<a href="/eventi/villaggio-di-natale-2026.html">', ponte)
            self.assertIn("sitebar", ponte)
            self.assertIn("unofficial", ponte)
            llms = (out / "llms.txt").read_text()
            self.assertIn("https://arriva-to.it/eventi/villaggio-di-natale-2026.html", llms)
            self.assertNotIn("mercatino-vecchio-2025", llms)
            feed = json.loads((out / "consigli/feed.json").read_text())
            self.assertIn("villaggio-di-natale-2026", [x["id"] for x in feed["tips"]])
            self.assertNotIn("mercatino-vecchio-2025", [x["id"] for x in feed["tips"]])
            self.assertIn("/eventi/", (out / "come-arrivare/index.html").read_text())

    def test_senza_eventi_niente_cartella(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "out"
            radice = self.repo(t, {})
            shutil.rmtree(radice / "schede" / "eventi")
            (radice / "dati" / "rimandi.toml").unlink()
            build(radice, out, ADESSO)
            self.assertFalse((out / "eventi").exists())

    def test_edizione_precedente(self):
        d = self.due()
        d["villaggio-di-natale-2026.md"] = SCHEDA_EVENTO.format(nome="V", inizio="2026-12-05", fine="2027-01-06", stato="confermato", extra='edizione_precedente = "inesistente-2025"\n')
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(SchedaError) as e:
                build(self.repo(t, d), Path(t) / "out", ADESSO)
            self.assertIn("edizione_precedente", str(e.exception))
        d["villaggio-di-natale-2026.md"] = SCHEDA_EVENTO.format(nome="V", inizio="2026-12-05", fine="2027-01-06", stato="confermato", extra='edizione_precedente = "villaggio-di-natale-2026"\n')
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(SchedaError):
                build(self.repo(t, d), Path(t) / "out", ADESSO)

    def test_rimandi_errori(self):
        casi = ['[[rimando]]\nda = "come-arrivare/x.html"\na = "eventi/non-c-e.html"\n',
                '[[rimando]]\nda = "eventi/villaggio-di-natale-2026.html"\na = "eventi/mercatino-vecchio-2025.html"\n']
        for rimandi in casi:
            with tempfile.TemporaryDirectory() as t:
                with self.assertRaises(SchedaError):
                    build(self.repo(t, self.due(), rimandi), Path(t) / "out", ADESSO)

    def test_rimandi_file_senza_voci(self):
        with tempfile.TemporaryDirectory() as t:
            build(self.repo(t, {}, "# vuoto\n"), Path(t) / "out", ADESSO)

    def test_rimandi_non_sicuri(self):
        casi = ['[[rimando]]\nda = "/x.html"\na = "eventi/villaggio-di-natale-2026.html"\n',
                '[[rimando]]\nda = "../x.html"\na = "eventi/villaggio-di-natale-2026.html"\n',
                '[[rimando]]\nda = "privacy.html"\na = "eventi/villaggio-di-natale-2026.html"\n',
                '[[rimando]]\nda = "come-arrivare/a/../../x.html"\na = "eventi/villaggio-di-natale-2026.html"\n']
        for rimandi in casi:
            with tempfile.TemporaryDirectory() as t:
                with self.assertRaises(SchedaError, msg=rimandi):
                    build(self.repo(t, self.due(), rimandi), Path(t) / "out", ADESSO)

    def test_rimando_valido_scrive_la_pagina_ponte(self):
        with tempfile.TemporaryDirectory() as t:
            radice = self.repo(t, self.due(), '[[rimando]]\nda = "vecchie/guida.html"\na = "eventi/villaggio-di-natale-2026.html"\n')
            out = Path(t) / "out"
            build(radice, out, ADESSO)
            ponte = (out / "vecchie" / "guida.html").read_text()
            self.assertIn('<link rel="canonical" href="https://arriva-to.it/eventi/villaggio-di-natale-2026.html">', ponte)
            self.assertIn('content="0; url=/eventi/villaggio-di-natale-2026.html"', ponte)
            self.assertNotIn("noindex", ponte)
            self.assertNotIn("vecchie/guida.html", (out / "sitemap.xml").read_text())

    def test_rimando_non_html(self):
        for da, a in (("come-arrivare/x", "eventi/villaggio-di-natale-2026.html"), ("come-arrivare/x.html", "eventi/")):
            with tempfile.TemporaryDirectory() as t:
                with self.assertRaises(SchedaError) as e:
                    build(self.repo(t, self.due(), f'[[rimando]]\nda = "{da}"\na = "{a}"\n'), Path(t) / "out", ADESSO)
                self.assertIn(".html", str(e.exception))


    POSTO_CASTELLO = ('+++\ntipo = "posto"\nnome = "Piazza Castello"\nindirizzo = "Piazza Castello, Torino"\n'
                      'coordinate = [45.0711, 7.6857]\nfonte = "https://www.openstreetmap.org/?mlat=45.0711&mlon=7.6857"\n'
                      'ultimo_controllo = 2026-12-05\n+++\n')

    def test_evento_su_un_posto(self):
        evento = SCHEDA_EVENTO.format(nome="Festa in piazza", inizio="2026-12-20", fine="2026-12-20", stato="confermato", extra="").replace(
            'luogo = "piazza-solferino"', 'luogo = "piazza-castello"')
        with tempfile.TemporaryDirectory() as t:
            radice = self.repo(t, {"festa-in-piazza-2026.md": evento}, posti={"piazza-castello.md": self.POSTO_CASTELLO})
            out = Path(t) / "out"
            build(radice, out, ADESSO)
            html = (out / "eventi/festa-in-piazza-2026.html").read_text()
            self.assertIn("Le fermate vicine a Piazza Castello", html)
            self.assertIn('<li data-codice="472">', html)
            self.assertFalse((out / "come-arrivare/piazza-castello.html").exists())
            self.assertFalse((out / "schede").exists())
            self.assertIn("Festa in piazza", (out / "eventi/index.html").read_text())
            feed = json.loads((out / "consigli/feed.json").read_text())
            tip = next(x for x in feed["tips"] if x["id"] == "festa-in-piazza-2026")
            self.assertEqual(tip["match"]["stopCodes"][:3], ["472", "471", "245"])
            self.assertEqual(tip["match"]["lineIds"], [])

    def test_slug_doppio_tra_luogo_e_posto(self):
        doppio = self.POSTO_CASTELLO.replace("Piazza Castello", "Piazza Solferino")
        with tempfile.TemporaryDirectory() as t:
            radice = self.repo(t, {}, posti={"piazza-solferino.md": doppio})
            with self.assertRaises(SchedaError) as e:
                build(radice, Path(t) / "out", ADESSO)
            self.assertIn("piazza-solferino", str(e.exception))
            self.assertIn("sia una guida luogo sia un posto", str(e.exception))

    def test_errore_nella_scheda_posto(self):
        rotto = self.POSTO_CASTELLO.replace("[45.0711, 7.6857]", "[44.0, 8.0]")
        with tempfile.TemporaryDirectory() as t:
            radice = self.repo(t, {}, posti={"piazza-castello.md": rotto})
            with self.assertRaises(SchedaError) as e:
                build(radice, Path(t) / "out", ADESSO)
            self.assertIn("schede/posti/piazza-castello.md: coordinate: nessuna fermata GTT entro 400 m", str(e.exception))


class LineaDiComando(unittest.TestCase):
    def test_adesso_arriva_al_feed(self):
        import subprocess
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "out"
            r = subprocess.run([sys.executable, "-m", "motore", "build", "--out", str(out), "--adesso", "2026-12-10T05:00:00"],
                               cwd=RADICE, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads((out / "consigli/feed.json").read_text())["updatedAt"], "2026-12-10T05:00:00+01:00")

    def test_adesso_con_offset_non_romano_e_convertito(self):
        import subprocess
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "out"
            r = subprocess.run([sys.executable, "-m", "motore", "build", "--out", str(out), "--adesso", "2026-12-10T04:00:00+00:00"],
                               cwd=RADICE, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads((out / "consigli/feed.json").read_text())["updatedAt"], "2026-12-10T05:00:00+01:00")
