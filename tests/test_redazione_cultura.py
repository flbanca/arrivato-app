"""Fonti culturali del motore: Circolo dei lettori, OGR, Musei Reali (campioni veri scaricati il 14/12/2026)."""
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from redazione import circolo, museireali, ogr
from redazione.__main__ import giro
from redazione.comune import leggi_ical_tutti
from redazione.filtro import classifica
from redazione.luoghi_fissi import CIRCOLO_LETTORI, OGR
from redazione.rete import ErroreFonte

DATI = Path(__file__).resolve().parent / "redazione_dati"
RADICE = Path(__file__).resolve().parent.parent
OGGI = date(2026, 12, 14)


def testo(nome):
    return (DATI / nome).read_text(encoding="utf-8")


class Circolo(unittest.TestCase):
    def setUp(self):
        self.ev = circolo.leggi_pagina(testo("circolo.html"), OGGI)

    def test_giorno_ora_luogo(self):
        primo = self.ev[0]
        self.assertEqual((primo.id, primo.titolo, primo.inizio, primo.ora), ("circolo-93467", "Dio della polvere", OGGI, "18:00"))
        self.assertEqual(primo.coordinate, CIRCOLO_LETTORI)
        self.assertIn("via Bogino 9", primo.luogo)
        self.assertTrue(primo.fonte_url.startswith("https://torino.circololettori.it/"))
        self.assertTrue(all(OGGI <= e.inizio <= date(2026, 12, 24) for e in self.ev))

    def test_incontro_con_un_autore_resta_ma_corsi_e_gruppi_no(self):
        per_titolo = {e.titolo: classifica(e, OGGI) for e in self.ev}
        self.assertEqual(per_titolo["Incontro con Katja Petrowskaja"], ("dubbio", "incontro al Circolo dei lettori"))
        self.assertEqual(per_titolo["Wikicampus"][0], "scarta")
        self.assertEqual(per_titolo["Amiche mie. Il gruppo di lettura di Senza Rossetto"][0], "scarta")

    def test_pagina_cambiata_e_un_errore_della_fonte(self):
        with self.assertRaises(ErroreFonte):
            circolo.leggi_pagina("<html><body>Manutenzione</body></html>", OGGI)


class Ogr(unittest.TestCase):
    def setUp(self):
        self.ev = {e.id: e for e in ogr.leggi_pagina(testo("ogr.html"), OGGI, 60)}

    def test_ora_di_torino_come_nella_descrizione(self):
        e = self.ev["ogr-17061"]                       # «Giovedì 17 dicembre 2026 | H 18.30»
        self.assertEqual((e.inizio, e.ora), (date(2026, 12, 17), "18:30"))
        self.assertEqual(e.coordinate, OGR)

    def test_mercato_gratis_entra_mostre_aperte_no(self):
        self.assertEqual(classifica(self.ev["ogr-16967"], OGGI), ("entra", "evento per tutti"))
        self.assertEqual(classifica(self.ev["ogr-16408"], OGGI), ("scarta", "mostra già aperta"))
        self.assertEqual(self.ev["ogr-16408"].prezzo, "pagamento")

    def test_voce_del_carosello_con_data_scritta(self):
        e = self.ev["ogr-17060"]                       # «Domenica 31 gennaio 2027 | H 18»
        self.assertEqual((e.inizio, e.ora), (date(2027, 1, 31), "18:00"))

    def test_senza_dati_e_un_errore_della_fonte(self):
        with self.assertRaises(ErroreFonte):
            ogr.leggi_pagina("<html></html>", OGGI)


class MuseiReali(unittest.TestCase):
    def test_tutti_gli_eventi_del_calendario(self):
        self.assertEqual(len(leggi_ical_tutti(testo("museireali.ics"))), 6)   # 6 BEGIN:VEVENT nel file

    def test_mostre_gia_aperte_e_conferenze_scartate(self):
        ev = museireali.leggi_calendario(testo("museireali.ics"), OGGI)
        self.assertTrue(ev)
        self.assertTrue(all(classifica(e, OGGI)[0] == "scarta" for e in ev))
        conf = [e for e in ev if e.id == "museireali-1540"][0]
        self.assertEqual((conf.inizio, conf.ora, conf.categorie), (date(2026, 12, 17), "17:30", ("Conferenza",)))

    def test_mostra_nuova_entra(self):
        ics = ("BEGIN:VCALENDAR\nBEGIN:VEVENT\nUID:2001@museireali.cultura.gov.it\nDTSTART:20261218T090000Z\n"
               "DTEND:20270301T190000Z\nSUMMARY:MOSTRA NUOVA\nCATEGORIES:Mostre\nURL:https://museireali.cultura.gov.it/events/x/\n"
               "END:VEVENT\nEND:VCALENDAR\n")
        e = museireali.leggi_calendario(ics, OGGI)[0]
        self.assertEqual((e.id, e.inizio, e.categorie), ("museireali-2001", date(2026, 12, 18), ("Mostra",)))
        self.assertEqual(classifica(e, OGGI), ("entra", "apre una mostra"))


class MuseiRealiVuoto(unittest.TestCase):
    def test_calendario_vuoto_e_un_errore_della_fonte(self):
        with self.assertRaises(ErroreFonte):
            museireali.leggi_calendario("BEGIN:VCALENDAR\nEND:VCALENDAR\n", OGGI)


class LimiteCircolo(unittest.TestCase):
    def test_tre_per_mattina_poi_i_successivi(self):
        def scarica(url):
            if "circololettori.it" in url:
                return (DATI / "circolo.html").read_bytes()
            raise ErroreFonte("non serve")
        with tempfile.TemporaryDirectory() as t:
            primo = giro(OGGI, RADICE, Path(t), scarica)
            uno = [p["id"] for p in primo["proposte"] if p["id"].startswith("circolo-")]
            self.assertEqual(len(uno), 3)
            secondo = giro(date(2026, 12, 15), RADICE, Path(t), scarica)
            due = [p["id"] for p in secondo["proposte"] if p["id"].startswith("circolo-")]
            self.assertEqual(len(due), 3)
            self.assertFalse(set(uno) & set(due))
            visti = json.loads((Path(t) / "visti.json").read_text())
            self.assertEqual(sum(v.startswith("circolo-") for v in visti), 6)


if __name__ == "__main__":
    unittest.main()
