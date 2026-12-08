import unittest
from pathlib import Path
from datetime import date
from motore.locale import Orario, carica_locale, giorni_mostrati, leggi_profili, telefono_mostrato
from motore.errori import SchedaError
from tests.test_posto import GP


def SCHEDA_LOCALE(corpo="", **s):
    c = {"nome": '"Caffè di prova"', "categoria": '"bar-e-caffe"', "etichetta": '"Il caffè del mese"',
         "mese": '"2026-12"', "indirizzo": '"Piazza di prova 1, Torino"', "coordinate": "[45.0, 7.6]",
         "ne_parlano": ('[{ testata = "Testata uno", url = "https://uno.example/a", data = 2026-12-02 }, '
                        '{ testata = "Testata due", url = "https://due.example/b", data = 2026-11-20 }]'),
         "sito": '"https://caffe-di-prova.example/"', "descrizione": '"Caffetteria con colazioni e pranzi veloci."',
         "ultimo_controllo": "2026-12-05"}
    c.update(s)
    righe = ['tipo = "locale"'] + [f"{k} = {v}" for k, v in c.items() if v is not None]
    return "+++\n" + "\n".join(righe) + "\n+++\n" + corpo


L0 = carica_locale(SCHEDA_LOCALE(), "schede/locali/caffe-di-prova.md", GP)


class CaricaLocale(unittest.TestCase):
    def test_valida(self):
        self.assertEqual((L0.slug, L0.nome, L0.categoria), ("caffe-di-prova", "Caffè di prova", "bar-e-caffe"))
        self.assertEqual(L0.sito, "https://caffe-di-prova.example/")
        self.assertEqual(L0.posto.slug, "caffe-di-prova")
        self.assertEqual([f.codice for f in L0.posto.fermate], ["501", "502", "503"])
        self.assertEqual(L0.posto.linee, ["4", "15", "56"])

    def test_index_non_ammesso(self):
        with self.assertRaises(SchedaError):
            carica_locale(SCHEDA_LOCALE(), "schede/locali/index.md", GP)

    def test_sito_facoltativo(self):
        self.assertIsNone(carica_locale(SCHEDA_LOCALE(sito=None), "schede/locali/x.md", GP).sito)

    def errore(self, testo, file="schede/locali/caffe-di-prova.md"):
        with self.assertRaises(SchedaError) as e:
            carica_locale(testo, file, GP)
        return e.exception

    def test_obbligatori(self):
        for campo in ("nome", "categoria", "indirizzo", "coordinate", "etichetta", "mese", "ne_parlano", "descrizione", "ultimo_controllo"):
            self.assertEqual(self.errore(SCHEDA_LOCALE(**{campo: None})).campo, campo, campo)

    def test_categoria(self):
        e = self.errore(SCHEDA_LOCALE(categoria='"negozi"'))
        self.assertEqual(e.campo, "categoria")
        self.assertIn("ristoranti, bar-e-caffe, locali-serali, pasticcerie-e-gelaterie", e.messaggio)

    def test_descrizione_lunga(self):
        e = self.errore(SCHEDA_LOCALE(descrizione='"' + "x" * 161 + '"'))
        self.assertEqual(e.campo, "descrizione")
        self.assertIn("160", e.messaggio)
        carica_locale(SCHEDA_LOCALE(descrizione='"' + "x" * 160 + '"'), "schede/locali/x.md", GP)

    def test_valida_campi_nuovi(self):
        self.assertEqual(L0.etichetta, "Il caffè del mese")
        self.assertEqual(L0.mese, (2026, 12))
        self.assertEqual([c.testata for c in L0.ne_parlano], ["Testata uno", "Testata due"])
        self.assertEqual(L0.ne_parlano[1].data, date(2026, 11, 20))
        self.assertIsNone(L0.apertura)

    def test_apertura_facoltativa(self):
        l = carica_locale(SCHEDA_LOCALE(apertura="2026-12-01"), "schede/locali/x.md", GP)
        self.assertEqual(l.apertura, date(2026, 12, 1))
        self.assertEqual(self.errore(SCHEDA_LOCALE(apertura="2027-02-04")).campo, "apertura")
        carica_locale(SCHEDA_LOCALE(apertura="2027-02-03"), "schede/locali/x.md", GP)  # 60 giorni esatti

    def test_etichetta(self):
        self.assertEqual(self.errore(SCHEDA_LOCALE(etichetta='"' + "x" * 41 + '"')).campo, "etichetta")

    def test_mese(self):
        for v in ('"2026-13"', '"2026-1"', '"dicembre"', "2026-12-01", '"2027-01"'):
            self.assertEqual(self.errore(SCHEDA_LOCALE(mese=v)).campo, "mese", v)
        self.assertEqual(carica_locale(SCHEDA_LOCALE(mese='"2026-10"'), "schede/locali/x.md", GP).mese, (2026, 10))

    def test_ne_parlano(self):
        una = '[{ testata = "Testata uno", url = "https://uno.example/a", data = 2026-12-02 }]'
        stessa = ('[{ testata = "Testata uno", url = "https://uno.example/a", data = 2026-12-02 }, '
                  '{ testata = "testata UNO", url = "https://uno.example/c", data = 2026-12-01 }]')
        vecchia = ('[{ testata = "Testata uno", url = "https://uno.example/a", data = 2026-12-02 }, '
                   '{ testata = "Testata due", url = "https://due.example/b", data = 2026-10-05 }]')
        futura = ('[{ testata = "Testata uno", url = "https://uno.example/a", data = 2026-12-06 }, '
                  '{ testata = "Testata due", url = "https://due.example/b", data = 2026-11-20 }]')
        http = ('[{ testata = "Testata uno", url = "http://uno.example/a", data = 2026-12-02 }, '
                '{ testata = "Testata due", url = "https://due.example/b", data = 2026-11-20 }]')
        extra = ('[{ testata = "Testata uno", url = "https://uno.example/a", data = 2026-12-02, voto = 5 }, '
                 '{ testata = "Testata due", url = "https://due.example/b", data = 2026-11-20 }]')
        for v in (una, stessa, vecchia, futura, http, extra, '"Testata uno"', "[]"):
            self.assertEqual(self.errore(SCHEDA_LOCALE(ne_parlano=v)).campo, "ne_parlano", v)
        limite = ('[{ testata = "Testata uno", url = "https://uno.example/a", data = 2026-10-06 }, '
                  '{ testata = "Testata due", url = "https://due.example/b", data = 2026-12-05 }]')
        self.assertEqual(len(carica_locale(SCHEDA_LOCALE(ne_parlano=limite), "schede/locali/x.md", GP).ne_parlano), 2)

    def test_profili_instagram(self):
        profili = {"lestradeditorino": "Le Strade", "assaggi.torino": None}
        def ne(*voci):
            return "[" + ", ".join(f'{{ testata = "{t}", url = "{u}", data = 2026-12-01 }}' for t, u in voci) + "]"
        post = "https://www.instagram.com/p/AbC_123-x/"
        reel = "https://www.instagram.com/reel/XyZ987/"
        due_profili = ne(("@lestradeditorino", post), ("@assaggi.torino", reel))
        l = carica_locale(SCHEDA_LOCALE(ne_parlano=due_profili), "schede/locali/x.md", GP, profili)
        self.assertEqual([c.testata for c in l.ne_parlano], ["@lestradeditorino", "@assaggi.torino"])
        misto = ne(("Testata uno", "https://uno.example/a"), ("@assaggi.torino", post))
        self.assertEqual(len(carica_locale(SCHEDA_LOCALE(ne_parlano=misto), "schede/locali/x.md", GP, profili).ne_parlano), 2)
        sbagliati = [
            ne(("Le Strade", "https://le-strade.com/a"), ("@lestradeditorino", post)),   # stessa voce
            ne(("Testata uno", "https://uno.example/a"), ("@sconosciuto", post)),        # fuori elenco
            ne(("Testata uno", "https://uno.example/a"), ("Assaggi", post)),             # serve @nome
            ne(("Testata uno", "https://uno.example/a"), ("@assaggi.torino", "https://www.instagram.com/assaggi.torino/")),  # profilo, non post
            ne(("Testata uno", "https://uno.example/a"), ("@assaggi.torino", "https://uno.example/b")),  # @ senza post
        ]
        for v in sbagliati:
            with self.assertRaises(SchedaError) as e:
                carica_locale(SCHEDA_LOCALE(ne_parlano=v), "schede/locali/x.md", GP, profili)
            self.assertEqual(e.exception.campo, "ne_parlano", v)
        with self.assertRaises(SchedaError):  # senza elenco nessun profilo vale
            carica_locale(SCHEDA_LOCALE(ne_parlano=due_profili), "schede/locali/x.md", GP)

    def test_leggi_profili(self):
        testo = '[[profilo]]\nnome = "lestradeditorino"\ntestata = "Le Strade"\n[[profilo]]\nnome = "assaggi.torino"\n'
        self.assertEqual(leggi_profili(testo), {"lestradeditorino": "Le Strade", "assaggi.torino": None})
        for male in ('[[profilo]]\nnome = "@lestrade"\n', '[[profilo]]\nnome = "Maiuscolo"\n',
                     '[[profilo]]\nnome = "x"\nvoto = 5\n', '[[profilo]]\nnome = "x"\n[[profilo]]\nnome = "x"\n'):
            with self.assertRaises(SchedaError):
                leggi_profili(male)

    def test_file_dei_profili(self):
        from pathlib import Path
        testo = (Path(__file__).resolve().parent.parent / "dati" / "profili-locali.toml").read_text(encoding="utf-8")
        profili = leggi_profili(testo)
        self.assertEqual(profili["lestradeditorino"], "Le Strade")
        self.assertEqual(profili["guidatorino"], "Guida Torino")

    def test_build_legge_i_profili(self):
        import tempfile
        from motore.build import carica_locali
        voci = ('[{ testata = "@assaggi.torino", url = "https://www.instagram.com/p/Abc1/", data = 2026-12-01 }, '
                '{ testata = "Testata uno", url = "https://uno.example/a", data = 2026-12-02 }]')
        with tempfile.TemporaryDirectory() as d:
            radice = Path(d)
            (radice / "schede" / "locali").mkdir(parents=True)
            (radice / "schede" / "locali" / "x.md").write_text(SCHEDA_LOCALE(ne_parlano=voci), encoding="utf-8")
            with self.assertRaises(SchedaError):
                carica_locali(radice, GP)
            (radice / "dati").mkdir()
            (radice / "dati" / "profili-locali.toml").write_text('[[profilo]]\nnome = "assaggi.torino"\n', encoding="utf-8")
            self.assertEqual(len(carica_locali(radice, GP)), 1)

    def test_fonte_non_piu_ammessa(self):
        self.assertIn("fonte", str(self.errore(SCHEDA_LOCALE(fonte='"https://x.example/"'))))

    def test_https(self):
        self.assertEqual(self.errore(SCHEDA_LOCALE(sito='"http://x.example"')).campo, "sito")

    def test_date_non_datetime(self):
        self.assertEqual(self.errore(SCHEDA_LOCALE(apertura="2026-12-01T10:00:00")).campo, "apertura")

    def test_nessuna_fermata(self):
        self.assertEqual(self.errore(SCHEDA_LOCALE(coordinate="[44.0, 8.0]")).campo, "coordinate")

    def test_etichette_corpo_sconosciuti_tipo_file(self):
        self.assertEqual(self.errore(SCHEDA_LOCALE(descrizione='"Il **migliore**"')).campo, "descrizione")
        self.assertEqual(self.errore(SCHEDA_LOCALE(corpo="Testo.\n")).campo, "corpo")
        self.assertIn("campi non previsti: orari", self.errore(SCHEDA_LOCALE(orari='"9-18"')).messaggio)
        self.assertEqual(self.errore(SCHEDA_LOCALE().replace('tipo = "locale"', 'tipo = "posto"')).campo, "tipo")
        self.assertIn("minuscolo", self.errore(SCHEDA_LOCALE(), "schede/locali/Caffe_Prova.md").messaggio)


class InfoUtili(unittest.TestCase):
    gtfs = GP

    def scheda(self, extra):
        return SCHEDA_LOCALE().replace("\n+++\n", "\n" + extra.strip() + "\n+++\n", 1)

    def test_info_complete(self):
        extra = '''orario = [{ giorni = "mar-sab", dalle = "19:00", alle = "23:30" }, { giorni = "dom", dalle = "12:00", alle = "15:00" }]
chiuso = "lunedì"
prenotazione = "online e telefono"
telefono = "+393348244232"
prenota_url = "https://prenota.example.it/smelt"
prezzo = "da 4 a 18 euro a piatto"
menu_url = "https://example.it/menu.pdf"
pagamenti = ["contanti", "carte", "Apple Pay"]
instagram = "smelt.torino"
servizi = ["Accessibile", "Da asporto"]
fonte_info = "sito"
'''
        l = carica_locale(self.scheda(extra), "schede/locali/prova.md", self.gtfs)
        i = l.info
        self.assertEqual(i.orario, (Orario("mar-sab", "19:00", "23:30"), Orario("dom", "12:00", "15:00")))
        self.assertEqual(i.prenotazione, "online e telefono")
        self.assertEqual(i.pagamenti, ("contanti", "carte", "Apple Pay"))
        self.assertFalse(i.vuota)

    def test_info_assenti(self):
        l = carica_locale(self.scheda(""), "schede/locali/prova.md", self.gtfs)
        self.assertTrue(l.info.vuota)

    def test_info_errori(self):
        casi = {
            'orario = [{ giorni = "mar-sab", dalle = "19", alle = "23:30" }]\nfonte_info = "sito"': "orario",
            'orario = [{ giorni = "martedì", dalle = "19:00", alle = "23:30" }]\nfonte_info = "sito"': "orario",
            'telefono = "3348244232"\nfonte_info = "sito"': "telefono",
            'prenotazione = "sì"\nfonte_info = "sito"': "prenotazione",
            'instagram = "@smelt"\nfonte_info = "sito"': "instagram",
            'menu_url = "http://x.it"\nfonte_info = "sito"': "menu_url",
            'servizi = []\nfonte_info = "sito"': "servizi",
            'telefono = "+393348244232"': "fonte_info",
            'fonte_info = "giornale"\nchiuso = "lunedì"': "fonte_info",
            'fonte_info = 3\nchiuso = "lunedì"': "fonte_info",
            'orario = [{ giorni = "sab-mar", dalle = "19:00", alle = "23:30" }]\nfonte_info = "sito"': "orario",
            'orario = [{ giorni = "lun,sab-mar", dalle = "19:00", alle = "23:30" }]\nfonte_info = "sito"': "orario",
        }
        for extra, campo in casi.items():
            with self.subTest(extra=extra):
                with self.assertRaises(SchedaError) as err:
                    carica_locale(self.scheda(extra), "schede/locali/prova.md", self.gtfs)
                self.assertEqual(err.exception.campo, campo)

    def test_giorni_invertiti_suggeriscono_di_dividere(self):
        extra = 'orario = [{ giorni = "sab-mar", dalle = "19:00", alle = "23:30" }]\nfonte_info = "sito"'
        with self.assertRaises(SchedaError) as err:
            carica_locale(self.scheda(extra), "schede/locali/prova.md", self.gtfs)
        self.assertIn("sab-dom,lun-mar", err.exception.messaggio)

    def test_telefono_mostrato(self):
        self.assertEqual(telefono_mostrato("+393348244232"), "334 824 4232")
        self.assertEqual(telefono_mostrato("+390118923994"), "011 8923 994")

    def test_giorni_mostrati(self):
        self.assertEqual(giorni_mostrati("mar-sab"), "da martedì a sabato")
        self.assertEqual(giorni_mostrati("dom"), "domenica")
        self.assertEqual(giorni_mostrati("lun,mer"), "lunedì e mercoledì")
        self.assertEqual(giorni_mostrati("lun,mer,ven"), "lunedì, mercoledì e venerdì")
