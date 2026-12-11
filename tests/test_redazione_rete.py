import io
import unittest
import urllib.error

from redazione.rete import UA, ErroreFonte, scarica


class Finto:
    def __init__(self, risposte):
        self.risposte = list(risposte)
        self.richieste = []

    def __call__(self, richiesta, timeout):
        self.richieste.append(richiesta)
        r = self.risposte.pop(0)
        if isinstance(r, Exception):
            raise r
        return io.BytesIO(r)


def http(codice):
    return urllib.error.HTTPError("https://x", codice, "errore", {}, None)


class Rete(unittest.TestCase):
    def test_user_agent_onesto(self):
        f = Finto([b"ok"])
        self.assertEqual(scarica("https://x", apri=f, dormi=lambda s: None), b"ok")
        self.assertEqual(f.richieste[0].get_header("User-agent"), UA)
        self.assertEqual(UA, "arrivaTO-redazione/1.0 (unofficial; +https://arriva-to.it/)")

    def test_riprova_dopo_503(self):
        pause = []
        f = Finto([http(503), b"ok"])
        self.assertEqual(scarica("https://x", apri=f, dormi=pause.append), b"ok")
        self.assertEqual(len(f.richieste), 2)
        self.assertEqual(pause, [2.0])

    def test_404_non_riprova(self):
        f = Finto([http(404)])
        with self.assertRaises(ErroreFonte):
            scarica("https://x", apri=f, dormi=lambda s: None)
        self.assertEqual(len(f.richieste), 1)

    def test_si_arrende_dopo_tre(self):
        f = Finto([urllib.error.URLError("giù")] * 3)
        with self.assertRaises(ErroreFonte):
            scarica("https://x", apri=f, dormi=lambda s: None)
        self.assertEqual(len(f.richieste), 3)
