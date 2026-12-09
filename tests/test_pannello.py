"""Test di consigli/pannello.json e delle impostazioni dei consigli nel sito costruito."""
import json
import shutil
import tempfile
import tomllib
import unittest
from datetime import datetime
from pathlib import Path

from motore.build import build, controlla
from motore.errori import SchedaError
from motore.pannello import CHIAVI_VOCE
from tests.test_build import ADESSO, RADICE, SCHEDA_EVENTO

RADICE_CHIAVI = {"generato", "impostazioni", "eventi"}


def _con_consiglio(radice: Path) -> set[str]:
    """Gli id dei consigli che le schede possono dare: ogni evento (anche senza [consiglio]), le guide con [consiglio]."""
    ids = set()
    for cartella in ("schede/eventi", "schede/luoghi"):
        for p in (radice / cartella).glob("*.md"):
            righe = p.read_text(encoding="utf-8").split("\n")
            fine = next(i for i in range(1, len(righe)) if righe[i].strip() == "+++")
            c = tomllib.loads("\n".join(righe[1:fine])).get("consiglio")
            if c is None and cartella == "schede/eventi":
                c = {}
            if isinstance(c, dict):
                ids.add(c.get("id", p.stem))
    return ids


def _evento(nome, inizio, fine, consiglio, categoria="mercatini-e-feste", stato="confermato"):
    extra = "" if consiglio is None else "[consiglio]\n" + consiglio
    testo = SCHEDA_EVENTO.format(nome=nome, inizio=inizio, fine=fine, stato=stato, extra=extra)
    return testo.replace('categoria = "mercatini-e-feste"', f'categoria = "{categoria}"')


class PannelloDelSito(unittest.TestCase):
    def test_schede_vere(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "_site"
            build(RADICE, out, ADESSO)
            p = json.loads((out / "consigli/pannello.json").read_text(encoding="utf-8"))
            self.assertEqual(set(p), RADICE_CHIAVI)
            self.assertEqual(p["generato"], "2026-12-03T05:00:00+01:00")
            atteso = tomllib.loads((RADICE / "dati/consigli.toml").read_text(encoding="utf-8"))
            self.assertEqual(p["impostazioni"], {"citta": atteso["citta"], "in_home": atteso["in_home"]})
            feed = json.loads((out / "consigli/feed.json").read_text(encoding="utf-8"))
            self.assertEqual(feed["settings"], {"cityTips": atteso["citta"], "homeCount": atteso["in_home"]})
            self.assertEqual(feed["version"], 1)
            for v in p["eventi"]:
                self.assertEqual(list(v), list(CHIAVI_VOCE), v["id"])
            # Una voce per ogni scheda che può dare un consiglio, attiva o no, conclusa o no.
            self.assertEqual({v["id"] for v in p["eventi"]}, _con_consiglio(RADICE))
            ordine = [(datetime.fromisoformat(v["fine"]), v["id"]) for v in p["eventi"]]
            self.assertEqual(ordine, sorted(ordine))
            for v in p["eventi"]:
                self.assertTrue(v["url"].startswith("https://arriva-to.it/"), v["id"])
                if v["categoria"] in ("concerti", "sport", "spettacoli"):
                    self.assertFalse(v["citta_permessa"], v["id"])
            # Ogni consiglio del feed è nel pannello, con lo stesso URL e le stesse date.
            per_id = {v["id"]: v for v in p["eventi"]}
            for tip in feed["tips"]:
                v = per_id[tip["id"]]
                self.assertEqual((v["url"], v["inizio"], v["fine"], v["linee"], v["attivo"]),
                                 (tip["url"], tip["startAt"], tip["endAt"], tip["match"]["lineIds"], True))
            bib = per_id.get("apertura-biblioteca-centrale-11-dicembre-2026")
            if bib is not None:  # la scheda dell'esempio della specifica, finché c'è
                self.assertEqual(bib["categoria"], "cultura")
                self.assertEqual(bib["inizio"], "2026-12-07T00:00:00+01:00")
                self.assertEqual(bib["fine"], "2026-12-13T17:00:00+01:00")
                self.assertEqual(bib["linee"], ["9", "67"])
                self.assertTrue(bib["citta_permessa"])
                self.assertEqual(bib["ultimo_controllo"], "2026-12-07")
                self.assertEqual(bib["url"], "https://arriva-to.it/eventi/apertura-biblioteca-centrale-11-dicembre-2026.html")


class PannelloConEventiDiProva(unittest.TestCase):
    def repo(self, t, eventi: dict, impostazioni: str | None):
        radice = Path(t) / "repo"
        shutil.copytree(RADICE, radice, ignore=shutil.ignore_patterns(".git", "_site", "__pycache__", ".superpowers"))
        for p in (radice / "schede/eventi").glob("*.md"):
            p.unlink()
        for nome, testo in eventi.items():
            (radice / "schede/eventi" / nome).write_text(testo, encoding="utf-8")
        (radice / "dati/rimandi.toml").write_text("", encoding="utf-8")  # i rimandi veri portano a eventi tolti qui
        if impostazioni is None:
            (radice / "dati/consigli.toml").unlink()
        else:
            (radice / "dati/consigli.toml").write_text(impostazioni, encoding="utf-8")
        return radice

    BASE_CONSIGLIO = 'priorita = 50\ntitolo = "Titolo"\ntesto = "Testo."\nposizioni = ["home"]\nfermate = ["1294"]\n'

    def eventi(self):
        return {
            "festa-aperta-2026.md": _evento("Festa aperta", "2026-12-05", "2026-12-20",
                                            'id = "festa-aperta"\ncitta = true\nquando = "Fino al 20 dicembre"\n' + self.BASE_CONSIGLIO),
            "festa-spenta-2026.md": _evento("Festa spenta", "2026-12-05", "2026-12-10",
                                            "attivo = false\n" + self.BASE_CONSIGLIO + 'linee = ["11"]\n'),
            "festa-finita-2025.md": _evento("Festa finita", "2025-12-05", "2025-12-06", self.BASE_CONSIGLIO),
            "partita-di-prova-2026.md": _evento("Partita di prova", "2026-12-20", "2026-12-20", self.BASE_CONSIGLIO,
                                                categoria="sport"),
            "mercato-senza-tabella-2026.md": _evento("Mercato senza tabella", "2026-12-12", "2026-12-12", None),
        }

    def test_voci_impostazioni_e_feed(self):
        with tempfile.TemporaryDirectory() as t:
            radice = self.repo(t, self.eventi(), "citta = false\nin_home = 9\n")
            out = Path(t) / "out"
            avvisi = build(radice, out, ADESSO)
            self.assertTrue(any("in_home" in a for a in avvisi))
            p = json.loads((out / "consigli/pannello.json").read_text(encoding="utf-8"))
            feed = json.loads((out / "consigli/feed.json").read_text(encoding="utf-8"))
        self.assertEqual(p["impostazioni"], {"citta": False, "in_home": 5})
        self.assertEqual(feed["settings"], {"cityTips": False, "homeCount": 5})
        voci = {v["id"]: v for v in p["eventi"]}
        # Ordine per fine, poi per id: festa e partita finiscono entrambe il 20/12 alle 23:59:59.
        self.assertEqual([v["id"] for v in p["eventi"]],
                         ["festa-finita-2025", "festa-spenta-2026", "mercato-senza-tabella-2026", "festa-aperta",
                          "partita-di-prova-2026"])
        self.assertEqual(voci["festa-aperta"], {
            "id": "festa-aperta", "nome": "Festa aperta", "categoria": "mercatini-e-feste",
            "fonte": "https://example.org/evento", "ultimo_controllo": "2026-12-03",
            "inizio": "2026-12-02T00:00:00+01:00", "fine": "2026-12-20T23:59:59+01:00",
            "linee": voci["festa-aperta"]["linee"], "attivo": True, "citta": True, "citta_permessa": True,
            "url": "https://arriva-to.it/eventi/festa-aperta-2026.html"})
        self.assertFalse(voci["festa-spenta-2026"]["attivo"])
        self.assertEqual(voci["festa-spenta-2026"]["linee"], ["11"])
        self.assertFalse(voci["partita-di-prova-2026"]["citta_permessa"])
        self.assertFalse(voci["partita-di-prova-2026"]["citta"])
        tips = {x["id"]: x for x in feed["tips"]}
        self.assertEqual(set(tips), {"festa-aperta", "partita-di-prova-2026", "mercato-senza-tabella-2026"})
        # Ogni consiglio del feed è nel pannello: si può togliere anche quello che viene solo dai default.
        self.assertLessEqual(set(tips), set(voci))
        self.assertTrue(voci["mercato-senza-tabella-2026"]["attivo"])
        self.assertTrue(tips["festa-aperta"]["match"]["city"])
        self.assertEqual(tips["festa-aperta"]["when"], "Fino al 20 dicembre")
        self.assertNotIn("city", tips["partita-di-prova-2026"]["match"])

    def test_senza_file_impostazioni_valgono_i_default(self):
        with tempfile.TemporaryDirectory() as t:
            radice = self.repo(t, self.eventi(), None)
            out = Path(t) / "out"
            build(radice, out, ADESSO)
            p = json.loads((out / "consigli/pannello.json").read_text(encoding="utf-8"))
            feed = json.loads((out / "consigli/feed.json").read_text(encoding="utf-8"))
        self.assertEqual(p["impostazioni"], {"citta": True, "in_home": 3})
        self.assertEqual(feed["settings"], {"cityTips": True, "homeCount": 3})

    def test_check_rifiuta_citta_su_evento_con_biglietto(self):
        eventi = self.eventi()
        eventi["partita-di-prova-2026.md"] = _evento("Partita di prova", "2026-12-20", "2026-12-20",
                                                     "citta = true\n" + self.BASE_CONSIGLIO, categoria="sport")
        with tempfile.TemporaryDirectory() as t:
            radice = self.repo(t, eventi, "citta = true\nin_home = 3\n")
            with self.assertRaises(SchedaError) as e:
                controlla(radice)
        self.assertIn("partita-di-prova-2026.md: consiglio.citta", str(e.exception))


class SchedaSenzaTabella(unittest.TestCase):
    """Lo script aggiunge un [consiglio] minimo; il feed dà lo stesso consiglio a parte quella chiave."""

    def costruisci(self, radice, out):
        build(radice, out, ADESSO)
        feed = json.loads((out / "consigli/feed.json").read_text(encoding="utf-8"))
        p = json.loads((out / "consigli/pannello.json").read_text(encoding="utf-8"))
        return {t["id"]: t for t in feed["tips"]}, {v["id"]: v for v in p["eventi"]}

    def applica(self, radice, *righe):
        from tests.test_pannello_script import ps
        return ps.applica(ps.leggi_richiesta("\n".join(righe)), radice)

    def test_citta_togli_e_fai_entrare(self):
        eventi = {
            "mercato-senza-tabella-2026.md": _evento("Mercato senza tabella", "2026-12-12", "2026-12-12", None),
            "fiera-anticipata-2026.md": _evento("Fiera anticipata", "2026-12-19", "2026-12-20", None,
                                                stato="anticipato dalla stampa"),
        }
        with tempfile.TemporaryDirectory() as t:
            radice = PannelloConEventiDiProva().repo(t, eventi, "citta = true\nin_home = 3\n")
            scheda = radice / "schede/eventi/mercato-senza-tabella-2026.md"
            testo_prima = scheda.read_text(encoding="utf-8")
            prima, _ = self.costruisci(radice, Path(t) / "o1")
            self.assertNotIn("fiera-anticipata-2026", prima)

            self.applica(radice, "pannello: citta-si", "id: mercato-senza-tabella-2026")
            self.assertEqual(scheda.read_text(encoding="utf-8"),
                             testo_prima.replace("+++\nIl racconto.", "\n[consiglio]\ncitta = true\n+++\nIl racconto."))
            self.assertEqual(controlla(radice), [])
            dopo, voci = self.costruisci(radice, Path(t) / "o2")
            atteso = json.loads(json.dumps(prima["mercato-senza-tabella-2026"]))
            atteso["match"]["city"] = True
            self.assertEqual(dopo["mercato-senza-tabella-2026"], atteso)  # cambia solo match.city
            self.assertTrue(voci["mercato-senza-tabella-2026"]["citta"])

            self.applica(radice, "pannello: togli", "id: mercato-senza-tabella-2026")
            tolto, voci = self.costruisci(radice, Path(t) / "o3")
            self.assertNotIn("mercato-senza-tabella-2026", tolto)  # enabled false: fuori dal feed
            self.assertFalse(voci["mercato-senza-tabella-2026"]["attivo"])
            self.applica(radice, "pannello: fai-entrare", "id: mercato-senza-tabella-2026")
            self.applica(radice, "pannello: citta-no", "id: mercato-senza-tabella-2026")
            di_nuovo, _ = self.costruisci(radice, Path(t) / "o4")
            self.assertEqual(di_nuovo["mercato-senza-tabella-2026"], prima["mercato-senza-tabella-2026"])

            # Un evento anticipato dalla stampa è spento di default: fai-entrare lo accende con i default.
            self.applica(radice, "pannello: fai-entrare", "id: fiera-anticipata-2026")
            acceso, voci = self.costruisci(radice, Path(t) / "o5")
            self.assertEqual(acceso["fiera-anticipata-2026"]["url"], "https://arriva-to.it/eventi/fiera-anticipata-2026.html")
            self.assertEqual(acceso["fiera-anticipata-2026"]["startAt"], "2026-12-16T00:00:00+01:00")
            self.assertEqual(acceso["fiera-anticipata-2026"]["endAt"], voci["fiera-anticipata-2026"]["fine"])
            self.assertNotIn("city", acceso["fiera-anticipata-2026"]["match"])


if __name__ == "__main__":
    unittest.main()
