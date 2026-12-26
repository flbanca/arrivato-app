"""Fonti piccole del 26/12/2026: gallerie, Magazzino sul Po, Off Topic, MAU e MAO (campioni veri di quel giorno)."""
import unittest
from datetime import date
from pathlib import Path

from redazione import scena
from redazione.filtro import classifica
from redazione.luoghi_fissi import ALTRE_SEDI, GALLERIE, MAO, MAU, OFF_TOPIC
from redazione.rete import ErroreFonte

DATI = Path(__file__).resolve().parent / "redazione_dati"
PAGINE = {
    scena.URL_GALLERIE: "gallerie.html",
    "https://www.torinoartgalleries.it/gallery/galleria-umberto-benappi/": "galleria-benappi.html",
    "https://www.torinoartgalleries.it/gallery/riccardo-costantini/": "galleria-seconda.html",
    scena.URL_MAGAZZINO: "magazzino.html",
    scena.URL_OFF_TOPIC: "offtopic.html",
    scena.URL_MAU[0]: "mau-eventi.xml",
    scena.URL_MAU[1]: "mau-mostre.xml",
    scena.URL_MAO: "mao-programma.html",
    "https://www.maotorino.it/it/evento/mai-fermarsi-a-bach/": "mao-bach.html",
}
ARCI = b"<p>Ingresso gratuito con Tessera Arci.</p>"


def scarica(url):
    if url in PAGINE:
        return (DATI / PAGINE[url]).read_bytes()
    if url.startswith("https://www.magazzinosulpo.com/eventi/"):
        return ARCI
    raise ErroreFonte(f"{url}: HTTP 404")


def vuota(url):
    return b"<html><body>altro</body></html>"


class Gallerie(unittest.TestCase):
    def test_mostra_con_inaugurazione(self):
        c = {x.id: x for x in scena.leggi_gallerie(scarica, date(2026, 12, 8))}
        self.assertIn("scena-gallerie-riccardo-costantini-2026-12-11", c)
        m = c["scena-gallerie-riccardo-costantini-2026-12-11"]
        self.assertEqual((m.titolo, m.inizio, m.fine), ("Elisa Ripa – Vorrei una casa con giardino",
                                                        date(2026, 12, 10), date(2027, 1, 30)))
        # La mostra è nell'altra sede della galleria: vale l'indirizzo scritto nella scheda.
        self.assertEqual(m.luogo, "SECONDA SOLUZIONE, via Menabrea 1")
        self.assertEqual(m.coordinate, ALTRE_SEDI["via menabrea 1"])
        self.assertEqual(classifica(m, date(2026, 12, 8))[0], "dubbio")

    def test_mostra_fuori_citta(self):
        titoli = [x.titolo for x in scena.leggi_gallerie(scarica, date(2026, 12, 3))]
        self.assertFalse([t for t in titoli if t.startswith("SOGLIA")])

    def test_mostra_gia_aperta_si_propone(self):
        oggi = date(2026, 12, 26)
        c = {x.titolo: x for x in scena.leggi_gallerie(scarica, oggi)}
        self.assertEqual(classifica(c["Elisa Ripa – Vorrei una casa con giardino"], oggi),
                         ("dubbio", "mostra già aperta, si vede fino al 30/1"))

    def test_mostra_nella_sede_della_galleria(self):
        c = {x.titolo: x for x in scena.leggi_gallerie(scarica, date(2026, 12, 26))}
        m = c["Shinya Sakurai – Libertà"]
        self.assertEqual((m.luogo, m.coordinate), ("METROQUADRO, corso San Maurizio 73/F", GALLERIE["metroquadro"][1]))

    def test_mostra_quasi_finita_no(self):
        self.assertEqual(scena.leggi_gallerie(scarica, date(2027, 1, 26)), [])


class Magazzino(unittest.TestCase):
    def test_gratis_con_tessera_e_a_pagamento(self):
        oggi = date(2027, 1, 8)
        c = {x.titolo: x for x in scena.leggi_magazzino(scarica, oggi)}
        s = c["Shame on mic"]
        self.assertEqual((s.inizio, s.ora, s.prezzo), (date(2027, 1, 13), "21:00", "gratis"))
        self.assertEqual(classifica(s, oggi), ("dubbio", "ingresso gratuito, ma solo con la tessera Arci"))

    def test_anno_nuovo_e_avviso(self):
        oggi = date(2026, 12, 26)
        c = {x.titolo: x for x in scena.leggi_magazzino(scarica, oggi)}
        self.assertEqual(c["Fuori Orario, il primo dell’anno"].inizio, date(2027, 1, 1))
        self.assertEqual(classifica(c["FAST MUSIC"], oggi)[0], "avviso")


class OffTopic(unittest.TestCase):
    def test_prossimi_eventi(self):
        oggi = date(2026, 12, 30)
        c = {x.titolo: x for x in scena.leggi_off_topic(scarica, oggi)}
        jam = c["JAM POPOLARE + MERENDA SINOIRA | JAM SESSION"]
        self.assertEqual((jam.inizio, jam.ora, jam.prezzo, jam.coordinate), (date(2027, 1, 6), "17:00", "?", OFF_TOPIC))
        self.assertEqual(classifica(jam, oggi), ("dubbio", "la fonte non dice il prezzo"))
        self.assertEqual(classifica(c["MILLENNIAL BUG | LIVE + PARTY"], oggi)[0], "avviso")

    def test_archivio_escluso(self):
        self.assertEqual(scena.leggi_off_topic(scarica, date(2026, 5, 15)), [])


class Mau(unittest.TestCase):
    def test_giorno_singolo_e_intervallo(self):
        c = {x.titolo: x for x in scena.leggi_mau(scarica, date(2026, 12, 5))}
        v = c["Partire – Divenire Vittorio Varrè"]
        self.assertEqual((v.inizio, v.ora, v.coordinate), (date(2026, 12, 12), "18:00", MAU))
        self.assertIn("via Corio 21", v.luogo)
        n = c["NIJUNI NO SEKAI. 25 porte, un solo viaggio. Mostra personale di Mirai Ayaka"]
        self.assertEqual((n.inizio, n.fine), (date(2026, 11, 28), date(2026, 12, 8)))
        self.assertEqual(classifica(v, date(2026, 12, 5))[0], "dubbio")

    def test_date_nel_testo(self):
        s = date(2026, 12, 1)
        for testo, atteso in (
                ("Dall’8 al 21 novembre il museo", (date(2026, 11, 8), date(2026, 11, 21))),
                ("Il 23 e 24 novembre 2026, la Galleria", (date(2026, 11, 23), date(2026, 11, 24))),
                ("Dal 20 dicembre al 10 gennaio 2027", (date(2026, 12, 20), date(2027, 1, 10))),
                ("Dal 20 dicembre al 10 gennaio", (date(2026, 12, 20), date(2027, 1, 10))),
                ("Sabato 9 gennaio, alle ore 18", (date(2027, 1, 9), date(2027, 1, 9))),
                ("Dona il 5×1000 al museo", None)):
            with self.subTest(testo):
                self.assertEqual(scena._date_mau(testo, s), atteso)


class Mao(unittest.TestCase):
    def test_visita_guidata_si_scarta(self):
        oggi = date(2027, 1, 20)
        c = {x.titolo: x for x in scena.leggi_mao(scarica, oggi)}
        bach = c["Mai fermarsi a Bach"]
        self.assertEqual((bach.inizio, bach.ora, bach.prezzo, bach.coordinate), (date(2027, 1, 23), "16:00", "pagamento", MAO))
        self.assertEqual(classifica(bach, oggi)[0], "scarta")

    def test_pagina_evento_che_manca(self):
        oggi = date(2027, 1, 25)
        c = [x for x in scena.leggi_mao(scarica, oggi) if x.titolo.startswith("MEUKO")]
        self.assertEqual([(x.inizio, x.prezzo) for x in c], [(date(2027, 1, 31), "?")])

    def test_concerto_a_pagamento(self):
        elenco = (b'<div class="the-labels-cat"><span class="mr-2">Evento</span></div><h3><a href="https://x/evento/alex/" '
                  b'target="_self">ALEX ZHANG HUNGTAI</a></h3><div class="the-labels-date"><span>4 Marzo 2027</span></div>')
        dettaglio = (DATI / "mao-hungtai.html").read_bytes()
        c, = scena.leggi_mao(lambda u: elenco if u == scena.URL_MAO else dettaglio, date(2027, 3, 1))
        self.assertEqual((c.ora, c.prezzo), ("19:30", "pagamento"))
        self.assertEqual(classifica(c, date(2027, 3, 1))[0], "avviso")


class MaoAtelier(unittest.TestCase):
    def test_atelier_a_pagamento_non_e_gratis(self):
        elenco = (b'<div class="the-labels-cat"><span>Evento</span><span>Attivit\xc3\xa0</span></div><h3><a href="https://x/evento/'
                  b'a-mano/">A mano</a></h3><div class="the-labels-date"><span>31 Gennaio 2027</span></div>')
        scheda = ("<h1>A mano</h1><p>Prenotazione obbligatoria maodidattica@fondazionetorinomusei.it Costo: euro 20 a persona "
                  "(ingresso mostra gratuito per possessori di abbonamento Musei)</p>").encode()
        c, = scena.leggi_mao(lambda u: elenco if u == scena.URL_MAO else scheda, date(2027, 1, 25))
        self.assertEqual(c.prezzo, "pagamento")
        self.assertEqual(classifica(c, date(2027, 1, 25))[0], "scarta")


class PagineCambiate(unittest.TestCase):
    def test_errore_chiaro(self):
        for leggi in (scena.leggi_gallerie, scena.leggi_magazzino, scena.leggi_off_topic, scena.leggi_mau, scena.leggi_mao):
            with self.subTest(leggi.__name__), self.assertRaises(ErroreFonte):
                leggi(vuota, date(2026, 12, 26))
