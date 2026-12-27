import json
import tempfile
import unittest
from pathlib import Path

from redazione.coda import ErroreCoda, aggiungi

CODA = {"account": "arrivato.app", "timezone": "Europe/Rome", "posts": [
    {"id": "2026-12-17-trex-museo-cinema", "type": "feed", "publish_at": "2026-12-17T12:30:00+01:00",
     "status": "scheduled"},
    {"id": "2026-12-18-saltato", "type": "feed", "publish_at": "2026-12-18T12:30:00+01:00", "status": "skipped"},
], "_readme": "prova"}


def post(**kw):
    base = {"id": "2026-12-19-cabaret", "type": "feed", "publish_at": "2026-12-19T12:30:00+01:00",
            "image": "img/19-cabaret.jpg",
            "caption": "Sabato c'è il Cabaret di Natale.\n\nApp non ufficiale, gratis e senza pubblicità. Link in bio.\n\n#torino #natale",
            "alt_text": "Grafica scura con il titolo dello spettacolo.", "check_before": ["ok al post"]}
    return base | kw


class Coda(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        cartella = Path(self._t.name)
        (cartella / "img").mkdir()
        (cartella / "img" / "19-cabaret.jpg").write_bytes(b"jpg")
        self.percorso = cartella / "posts.json"
        self.percorso.write_text(json.dumps(CODA, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def tearDown(self):
        self._t.cleanup()

    def coda(self):
        return json.loads(self.percorso.read_text(encoding="utf-8"))

    def test_aggiunge_in_fondo_con_i_campi_della_coda(self):
        aggiungi(self.percorso, post())
        ultimo = self.coda()["posts"][-1]
        self.assertEqual(list(ultimo), ["id", "type", "publish_at", "image", "caption", "alt_text", "location",
                                        "check_before", "publish", "status", "approved"])
        self.assertEqual((ultimo["publish"], ultimo["status"], ultimo["approved"], ultimo["location"]),
                         ("automatica", "scheduled", True, None))
        testo = self.percorso.read_text(encoding="utf-8")
        self.assertTrue(testo.endswith("}\n"))
        self.assertIn('\n  "posts": [\n', testo)
        self.assertEqual(self.coda()["_readme"], "prova")

    def test_giorno_occupato_ma_non_dai_saltati_ne_dalle_storie(self):
        with self.assertRaisesRegex(ErroreCoda, "quel giorno c'è già un post"):
            aggiungi(self.percorso, post(id="2026-12-17-altro", publish_at="2026-12-17T18:00:00+01:00"))
        aggiungi(self.percorso, post(id="2026-12-18-cabaret", publish_at="2026-12-18T12:30:00+01:00"))
        aggiungi(self.percorso, post(id="2026-12-17-storia-cabaret", type="story",
                                     publish_at="2026-12-17T09:00:00+01:00"))

    def test_regole(self):
        casi = {
            "type deve essere feed, story o carousel": post(type="reel"),
            "ora di Torino": post(publish_at="2026-12-19T12:30:00+02:00"),
            "cominciare con la data": post(id="cabaret-19"),
            "già un post con questo id": post(id="2026-12-17-trex-museo-cinema", publish_at="2026-12-17T12:30:00+01:00"),
            "immagine assente": post(image="img/manca.jpg"),
            "App non ufficiale": post(caption="Sabato c'è il Cabaret."),
            "più di 5 hashtag": post(caption="App non ufficiale #a #b #c #d #e #f"),
            "niente emoji": post(caption="App non ufficiale \U0001F68C"),
            "ok al post": post(check_before=["18/12: ricontrollare la data"]),
            "mancano: alt_text": post(alt_text=""),
            "non è una data ISO": post(publish_at="sabato"),
        }
        for attesa, p in casi.items():
            with self.subTest(attesa), self.assertRaisesRegex(ErroreCoda, attesa):
                aggiungi(self.percorso, p)
        self.assertEqual(self.coda(), CODA)

    def test_ora_legale(self):
        (Path(self._t.name) / "img" / "x.jpg").write_bytes(b"jpg")
        aggiungi(self.percorso, post(id="2027-06-02-festa", publish_at="2027-06-02T12:30:00+02:00", image="img/x.jpg"))


if __name__ == "__main__":
    unittest.main()


class Carosello(Coda):
    def carosello(self, **kw):
        base = post(id="2026-12-19-weekend", type="carousel", images=["img/19-cabaret.jpg"] * 3, alt_texts=["Una slide."] * 3)
        del base["image"], base["alt_text"]
        return base | kw

    def test_entra_con_immagini_e_testi(self):
        aggiungi(self.percorso, self.carosello())
        ultimo = self.coda()["posts"][-1]
        self.assertEqual((len(ultimo["images"]), len(ultimo["alt_texts"]), ultimo["approved"]), (3, 3, True))
        self.assertNotIn("image", ultimo)

    def test_regole_del_carosello(self):
        casi = {"ogni immagine vuole": self.carosello(alt_texts=["Una sola."]),
                "da 2 a 10": self.carosello(images=["img/19-cabaret.jpg"], alt_texts=["Una."]),
                "immagine assente": self.carosello(images=["img/19-cabaret.jpg", "img/manca.jpg"], alt_texts=["a", "b"]),
                "mancano: images": self.carosello(images=[]),
                "quel giorno": self.carosello(id="2026-12-17-weekend", publish_at="2026-12-17T18:15:00+01:00")}
        for messaggio, dati in casi.items():
            with self.subTest(messaggio), self.assertRaisesRegex(ErroreCoda, messaggio):
                aggiungi(self.percorso, dati)
