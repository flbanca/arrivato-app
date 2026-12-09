# tests/test_evento.py
import unittest
from datetime import date, datetime
from zoneinfo import ZoneInfo
from motore.evento import carica_evento
from motore.errori import SchedaError
from tests.test_pagine import L, G

ROMA = ZoneInfo("Europe/Rome")
LUOGHI = {"allianz-stadium": L}

def scheda(**s):
    c = {"nome": '"Concerto di prova"', "categoria": '"concerti"', "luogo": '"allianz-stadium"',
         "inizio": "2026-12-15T21:00:00", "fine": "2026-12-15T23:30:00", "stato": '"confermato"',
         "fonte": '"https://example.org/concerto"', "ultimo_controllo": "2026-12-03"}
    c.update(s)
    righe = ['tipo = "evento"'] + [f"{k} = {v}" for k, v in c.items() if v is not None]
    return "+++\n" + "\n".join(righe) + "\n+++\nIl racconto.\n"

class CaricaEvento(unittest.TestCase):
    def test_citta_rifiutata_sugli_eventi_con_biglietto(self):
        with self.assertRaises(SchedaError) as e:
            carica_evento(scheda(consiglio="{ citta = true }"), "concerto-di-prova-2026.md", G, LUOGHI)
        self.assertIn("consiglio.citta", str(e.exception))
        self.assertIn("biglietti", str(e.exception))
        for cat in ('"sport"',):
            with self.assertRaises(SchedaError):
                carica_evento(scheda(categoria=cat, consiglio="{ citta = true }"), "partita-di-prova-2026.md", G, LUOGHI)
        # citta = false su un concerto va bene.
        carica_evento(scheda(consiglio="{ citta = false }"), "concerto-di-prova-2026.md", G, LUOGHI)

    def test_citta_e_quando_su_evento_aperto(self):
        ev = carica_evento(scheda(categoria='"cultura"', consiglio='{ citta = true, quando = "Sabato" }'),
                           "apertura-di-prova-2026.md", G, LUOGHI)
        self.assertEqual(ev.consiglio, {"citta": True, "quando": "Sabato"})

    def test_citta_e_quando_scritti_male(self):
        for consiglio in ('{ citta = "si" }', '{ quando = "" }', '{ quando = 3 }', '{ quando = "%s" }' % ("x" * 31)):
            with self.subTest(consiglio=consiglio), self.assertRaises(SchedaError):
                carica_evento(scheda(categoria='"cultura"', consiglio=consiglio), "apertura-di-prova-2026.md", G, LUOGHI)

    def test_valido_con_default(self):
        ev = carica_evento(scheda(), "concerto-di-prova-2026.md", G, LUOGHI)
        self.assertEqual(ev.luogo.slug, "allianz-stadium")
        self.assertEqual(ev.inizio, datetime(2026, 12, 15, 21, 0, tzinfo=ROMA))
        self.assertFalse(ev.tutto_il_giorno)
        self.assertEqual(ev.h1, "Come arrivare a Concerto di prova con i mezzi")
        self.assertEqual(ev.titolo, "Come arrivare a Concerto di prova con i mezzi – arrivaTO")

    def test_categoria_cultura(self):
        # Mostre, festival e inaugurazioni: una biblioteca che apre non è un mercatino.
        ev = carica_evento(scheda(categoria='"cultura"'), "apertura-di-prova-2026.md", G, LUOGHI)
        self.assertEqual(ev.categoria, "cultura")

    def test_date_intere(self):
        ev = carica_evento(scheda(inizio="2026-12-05", fine="2027-01-06"), "x-2026.md", G, LUOGHI)
        self.assertTrue(ev.tutto_il_giorno)
        self.assertEqual(ev.fine, datetime(2027, 1, 6, 23, 59, 59, tzinfo=ROMA))

    def test_luogo_inesistente(self):
        with self.assertRaises(SchedaError) as e:
            carica_evento(scheda(luogo='"marte"'), "x-2026.md", G, LUOGHI)
        self.assertEqual(e.exception.campo, "luogo")

    def test_fine_prima_di_inizio(self):
        with self.assertRaises(SchedaError) as e:
            carica_evento(scheda(fine="2026-12-14"), "x-2026.md", G, LUOGHI)
        self.assertEqual(e.exception.campo, "fine")

    def test_fonte_https(self):
        with self.assertRaises(SchedaError):
            carica_evento(scheda(fonte='"http://example.org"'), "x-2026.md", G, LUOGHI)

    def test_stato_e_categoria(self):
        with self.assertRaises(SchedaError):
            carica_evento(scheda(stato='"forse"'), "x-2026.md", G, LUOGHI)
        with self.assertRaises(SchedaError):
            carica_evento(scheda(categoria='"pizza"'), "x-2026.md", G, LUOGHI)

    def test_slug_con_anno(self):
        with self.assertRaises(SchedaError):
            carica_evento(scheda(), "concerto.md", G, LUOGHI)

    def test_campo_sconosciuto(self):
        with self.assertRaises(SchedaError):
            carica_evento(scheda(sponsor='"x"'), "x-2026.md", G, LUOGHI)

    def test_effetti_mezzi_verificati(self):
        with self.assertRaises(SchedaError) as e:
            carica_evento(scheda(effetti_mezzi='"Deviato il {999}."'), "x-2026.md", G, LUOGHI)
        self.assertEqual(e.exception.campo, "effetti_mezzi")

    def test_scostamento_sbagliato(self):
        with self.assertRaises(SchedaError):
            carica_evento(scheda(inizio="2026-07-01T21:00:00+01:00", fine="2026-07-01T23:00:00"), "x-2026.md", G, LUOGHI)

    def test_campi_della_fonte_ufficiale(self):
        ev = carica_evento(scheda(artista='"Gruppo"', organizzatore='"Promoter"', organizzatore_url='"https://p.example.org/"',
                                  biglietti='"https://b.example.org/"'), "x-2026.md", G, LUOGHI)
        self.assertEqual((ev.artista, ev.organizzatore, ev.organizzatore_url, ev.biglietti),
                         ("Gruppo", "Promoter", "https://p.example.org/", "https://b.example.org/"))
        ev = carica_evento(scheda(), "x-2026.md", G, LUOGHI)
        self.assertEqual((ev.artista, ev.organizzatore, ev.organizzatore_url, ev.biglietti), (None, None, None, None))

    def test_link_dei_campi_nuovi_in_https(self):
        with self.assertRaises(SchedaError) as e:
            carica_evento(scheda(biglietti='"http://b.example.org/"'), "x-2026.md", G, LUOGHI)
        self.assertEqual(e.exception.campo, "biglietti")
        with self.assertRaises(SchedaError) as e:
            carica_evento(scheda(organizzatore='"P"', organizzatore_url='"www.p.it"'), "x-2026.md", G, LUOGHI)
        self.assertEqual(e.exception.campo, "organizzatore_url")

    def test_sito_senza_organizzatore(self):
        with self.assertRaises(SchedaError) as e:
            carica_evento(scheda(organizzatore_url='"https://p.example.org/"'), "x-2026.md", G, LUOGHI)
        self.assertEqual(e.exception.campo, "organizzatore_url")

    def test_evento_su_un_posto(self):
        from tests.test_posto import GP, P
        ev = carica_evento(scheda(luogo='"piazza-di-prova"'), "festa-di-prova-2026.md", GP, {**LUOGHI, "piazza-di-prova": P})
        self.assertIs(ev.luogo, P)
        self.assertEqual(ev.descrizione, "Concerto di prova: date, linee e fermate per arrivare a Piazza di prova con bus, tram e metro GTT.")

    def test_luogo_inesistente_elenca_anche_i_posti(self):
        with self.assertRaises(SchedaError) as e:
            carica_evento(scheda(luogo='"marte"'), "x-2026.md", G, LUOGHI)
        self.assertIn("schede/posti/", e.exception.messaggio)

def con_orari(*righe: str) -> str:
    testo = scheda()
    fine = testo.rindex("+++")
    return testo[:fine] + "\n".join(righe) + "\n" + testo[fine:]

class OrarioTest(unittest.TestCase):
    def test_orario(self):
        ev = carica_evento(con_orari('[[orario]]', 'giorni = "Lun, mer, gio, ven"', 'ore = "12–21"',
                                     '[[orario]]', 'giorni = "Sabato"', 'ore = "10–23"'),
                           "concerto-di-prova-2026.md", G, LUOGHI)
        self.assertEqual([(o.giorni, o.ore) for o in ev.orario], [("Lun, mer, gio, ven", "12–21"), ("Sabato", "10–23")])

    def test_senza_orario(self):
        self.assertEqual(carica_evento(scheda(), "concerto-di-prova-2026.md", G, LUOGHI).orario, [])

    def test_orario_chiave_sconosciuta(self):
        with self.assertRaises(SchedaError) as e:
            carica_evento(con_orari('[[orario]]', 'giorni = "Sabato"', 'ore = "10–23"', 'note = "x"'),
                          "concerto-di-prova-2026.md", G, LUOGHI)
        self.assertEqual(e.exception.campo, "orario[1]")

    def test_orario_senza_ore(self):
        with self.assertRaises(SchedaError) as e:
            carica_evento(con_orari('[[orario]]', 'giorni = "Sabato"'), "concerto-di-prova-2026.md", G, LUOGHI)
        self.assertEqual(e.exception.campo, "orario[1].ore")
