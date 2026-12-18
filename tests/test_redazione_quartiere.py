"""Fonti del 18/12/2026: Biblioteche civiche e Case del quartiere (campioni veri scaricati quel giorno)."""
import unittest
from datetime import date
from pathlib import Path

from redazione import biblioteche, case
from redazione.filtro import classifica
from redazione.luoghi_fissi import CASCINA_ROCCAFRANCA, CECCHI_POINT
from redazione.rete import ErroreFonte

DATI = Path(__file__).resolve().parent / "redazione_dati"
OGGI = date(2026, 12, 18)


def testo(nome):
    return (DATI / nome).read_text(encoding="utf-8")


class Biblioteche(unittest.TestCase):
    def scarica(self, url):
        self.chiesti.append(url)
        if "/eventi-attivita?" in url:
            pagina = int(url.rsplit("page=", 1)[1])
            return (DATI / f"bct-elenco-{min(pagina, 1)}.html").read_bytes()
        return (DATI / "bct-evento.html").read_bytes()

    def setUp(self):
        self.chiesti = []

    def test_elenco_con_sede_e_date(self):
        voci = biblioteche.leggi_elenco(testo("bct-elenco-1.html"))
        cinema = next(v for v in voci if v["nodo"] == "8789")
        self.assertEqual((cinema["titolo"], cinema["sede"], cinema["inizio"], cinema["fine"]),
                         ("Al cinema in famiglia", "Italo Calvino", date(2026, 12, 19), date(2026, 12, 19)))
        self.assertTrue(cinema["url"].startswith("https://bct.comune.torino.it/eventi-attivita/"))

    def test_pagina_evento_ora_luogo_coordinate(self):
        e = biblioteche.leggi_evento(testo("bct-evento.html"))
        self.assertEqual(e["ora"], "10:30")
        self.assertEqual(e["coordinate"], (45.0865, 7.67792))
        self.assertIn("lungo Dora Agrigento", e["luogo"])
        self.assertIn("Famiglie", e["categorie"][1])
        self.assertIn("Spielberg", e["testo"])

    def test_corsi_lunghi_e_conversazioni_restano_fuori(self):
        ev = biblioteche.leggi(self.scarica, OGGI)
        titoli = {e.titolo for e in ev}
        self.assertIn("Al cinema in famiglia", titoli)
        self.assertNotIn("Laboratorio di uncinetto", titoli)       # dura mesi
        self.assertNotIn("Conversiamo di libri", titoli)           # gruppo di conversazione
        self.assertTrue(all(e.id.startswith("bct-") and e.fonte_nome == "Biblioteche civiche" for e in ev))
        self.assertEqual(len({e.id for e in ev}), len(ev))           # la stessa voce su due pagine conta una volta
        self.assertEqual(classifica(ev[0], OGGI), ("dubbio", "evento in biblioteca"))

    def test_si_ferma_quando_non_ce_la_pagina_dopo(self):
        biblioteche.leggi(self.scarica, OGGI)
        elenchi = [u for u in self.chiesti if "/eventi-attivita?" in u]
        self.assertLessEqual(len(elenchi), biblioteche.MAX_PAGINE)
        self.assertIn("dal=2026-12-18&al=2026-12-28", elenchi[0])

    def test_pagina_cambiata_e_un_errore_della_fonte(self):
        with self.assertRaises(ErroreFonte):
            biblioteche.leggi_elenco("<html><body>Manutenzione</body></html>")


class Case(unittest.TestCase):
    def test_roccafranca_data_nel_testo_e_titolo_pulito(self):
        ev = {e.id: e for e in case.leggi_feed((DATI / "case-roccafranca.xml").read_bytes(), "roccafranca", OGGI)}
        e = ev["case-roccafranca-20-12-ludoday"]
        self.assertEqual((e.titolo, e.inizio, e.ora, e.coordinate), ("Ludoday", date(2026, 12, 20), "14:00",
                                                                      CASCINA_ROCCAFRANCA))
        self.assertNotIn("case-roccafranca-17-12-echo-beats", ev)  # già passato
        self.assertFalse(any("buone-feste" in i for i in ev))      # avviso senza un giorno

    def test_cecchi_point_e_filtro(self):
        ev = {e.titolo: e for e in case.leggi_feed((DATI / "case-cecchipoint.xml").read_bytes(), "cecchipoint", OGGI, 20)}
        scrooge = ev["Scrooge – Spettacolo teatrale per famiglie"]
        self.assertEqual((scrooge.inizio, scrooge.ora, scrooge.coordinate), (date(2026, 12, 19), "20:30", CECCHI_POINT))
        self.assertEqual(ev["Capodanno – Cenone, tombola e festa al Ristoro"].inizio, date(2026, 12, 31))
        self.assertEqual(classifica(scrooge, OGGI), ("dubbio", "evento in una Casa del quartiere"))

    def test_corsi_e_conferenze_si_scartano(self):
        ev = case.leggi_feed((DATI / "case-roccafranca.xml").read_bytes(), "roccafranca", date(2026, 12, 16))
        per_titolo = {e.titolo: classifica(e, date(2026, 12, 16))[0] for e in ev}
        self.assertEqual(per_titolo["Formazione per volontari"], "scarta")
        self.assertEqual(per_titolo["I centri di forza"], "scarta")
        self.assertEqual(per_titolo["Folk in cascina"], "dubbio")

    def test_anno_dopo_per_gennaio(self):
        xml = ("<rss><channel><item><title>Befana</title><link>https://x.it/befana/</link>"
               "<pubDate>Thu, 17 Dec 2026 10:00:00 +0000</pubDate>"
               "<description>Mercoledì 6 gennaio, ore 15:00</description></item></channel></rss>").encode()
        e = case.leggi_feed(xml, "cecchipoint", date(2027, 1, 1))[0]
        self.assertEqual(e.inizio, date(2027, 1, 6))

    def test_feed_rotto_e_un_errore_della_fonte(self):
        with self.assertRaises(ErroreFonte):
            case.leggi_feed(b"<html>Manutenzione</html>", "roccafranca", OGGI)


if __name__ == "__main__":
    unittest.main()
