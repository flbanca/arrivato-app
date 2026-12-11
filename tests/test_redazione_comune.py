import json
import unittest
from datetime import date
from pathlib import Path

from redazione.comune import leggi, leggi_ical, prezzo
from redazione.rete import ErroreFonte

DATI = Path(__file__).resolve().parent / "redazione_dati"


def ical(nome):
    return (DATI / nome).read_text(encoding="utf-8")


class Ical(unittest.TestCase):
    def test_trex(self):
        e = leggi_ical(ical("trex.ics"))
        self.assertEqual(e["titolo"], "T. REX VS. T. REX Da fossili a icone del cinema")
        self.assertEqual(e["inizio"], date(2026, 12, 17))
        self.assertEqual(e["fine"], date(2028, 1, 31))
        self.assertEqual(e["ora"], "09:00")
        self.assertEqual(e["coordinate"], (45.069106, 7.69297))
        self.assertTrue(e["luogo"].startswith("Museo del Cinema, Via Montebello, 20"))
        self.assertIn("Ingresso a pagamento", e["testo"])

    def test_vtimezone_ignorato(self):
        # Il blocco VTIMEZONE ha i suoi DTSTART (cambi d'ora): non devono contare.
        self.assertEqual(leggi_ical(ical("biblioteca.ics"))["inizio"], date(2026, 12, 11))

    def test_senza_luogo(self):
        e = leggi_ical(ical("classico.ics"))
        self.assertIsNone(e["coordinate"])

    def test_prezzo(self):
        self.assertEqual(prezzo("Ingresso gratuito."), "gratis")
        self.assertEqual(prezzo("Ingresso libero fino a esaurimento posti"), "gratis")
        self.assertEqual(prezzo("Ingresso a pagamento. Senza prenotazione."), "pagamento")
        self.assertEqual(prezzo("Biglietti da 15 €"), "pagamento")
        self.assertEqual(prezzo("Una bella festa"), "?")


def riga(id_, titolo, inizio, fine, cat, link):
    return {"id": id_, "title": {"rendered": titolo}, "event_start_date": inizio, "event_end_date": fine,
            "event-categories": cat, "link": link, "excerpt": {"rendered": ""}}


class Leggi(unittest.TestCase):
    def fonte(self, pagine, ical_per_link, errori=()):
        chiamate = []

        def scarica(url):
            chiamate.append(url)
            if url in errori:
                raise ErroreFonte(url)
            if "event-categories" in url:
                return (DATI / "comune-categorie.json").read_bytes()
            if "/wp/v2/events" in url:
                n = int(url.split("&page=")[1].split("&")[0])
                if n > len(pagine):
                    raise ErroreFonte("HTTP 400")
                return json.dumps(pagine[n - 1]).encode()
            return ical_per_link[url].encode()
        return scarica, chiamate

    def test_finestra_e_ical(self):
        L = "https://eventi.comune.torino.it/calendario/"
        pagina = [
            riga(1, "T. REX", "2026-12-17", "2028-01-31", [31], L + "trex/"),
            riga(2, "Fuori finestra", "2027-03-01", "2027-03-02", [374], L + "marzo/"),
            riga(3, "Laboratorio di Natale", "2026-12-19", "2026-12-19", [368], L + "lab/"),
        ]
        scarica, chiamate = self.fonte([pagina], {L + "trex/ical/": ical("trex.ics")})
        out = leggi(scarica, date(2026, 12, 11), giorni=10, pagine=3)
        self.assertEqual([c.id for c in out], ["comune-1"])
        c = out[0]
        self.assertEqual(c.categorie, ("Mostra",))
        self.assertEqual(c.prezzo, "pagamento")
        self.assertEqual(c.fonte_url, L + "trex/")
        # Il laboratorio è scartato prima di chiedere il suo iCal; l'evento di marzo è fuori finestra.
        self.assertNotIn(L + "lab/ical/", chiamate)
        self.assertNotIn(L + "marzo/ical/", chiamate)

    def test_ical_rotto_salta_solo_quello(self):
        L = "https://eventi.comune.torino.it/calendario/"
        pagina = [riga(1, "A", "2026-12-12", "2026-12-12", [374], L + "a/"),
                  riga(4, "T. REX", "2026-12-17", "2028-01-31", [31], L + "trex/")]
        scarica, _ = self.fonte([pagina], {L + "trex/ical/": ical("trex.ics")}, errori={L + "a/ical/"})
        self.assertEqual([c.id for c in leggi(scarica, date(2026, 12, 11))], ["comune-4"])

    def test_fonte_giu(self):
        def scarica(url):
            raise ErroreFonte("giù")
        with self.assertRaises(ErroreFonte):
            leggi(scarica, date(2026, 12, 11))
