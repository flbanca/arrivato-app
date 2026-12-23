import json
import unittest
from datetime import date, datetime
from pathlib import Path

from motore.scioperi import (
    ROMA, FINE_AVVISO, INIZIO_AVVISO, TITOLO, annunci_gtt, avviso_home, avvisi_sciopero, componi, con_avviso,
    giorno_mezzi, gtt_non_coinvolta, leggi_canale, leggi_elenco, pagina_scioperi, riguarda_torino, risposta,
)

DATI = Path(__file__).parent / "scioperi_dati"
ELENCO = (DATI / "mit.html").read_text(encoding="utf-8")
CANALE = (DATI / "tg.html").read_text(encoding="utf-8")
ADESSO = datetime(2026, 12, 13, 6, 0, tzinfo=ROMA)


def per_id(voci):
    return {s["id"]: s for s in voci}


class TestMinistero(unittest.TestCase):
    def test_legge_le_voci(self):
        s = per_id(leggi_elenco(ELENCO))["20270121-091220261134"]
        self.assertEqual(s["inizio"], date(2027, 1, 21))
        self.assertEqual(s["settore"], "Plurisettoriale")
        self.assertEqual(s["regione"], "Italia")
        self.assertIn("TPL: INTERA PRESTAZIONE DEL 22/1", s["modalita"])
        self.assertEqual(s["sindacati"], "CUB TRASPORTI/SGB FERROVIE")

    def test_gli_scioperi_revocati_non_contano(self):
        self.assertIn("Revocato", ELENCO)
        self.assertEqual(len(leggi_elenco(ELENCO)), 5)
        self.assertNotIn("2027-01-15", [s["giorno"] for s in componi(ELENCO, CANALE, ADESSO)["scioperi"]])

    def test_una_pagina_senza_scioperi_non_e_una_lettura(self):
        # se il Ministero cambia di nuovo la pagina, meglio l'ultima lettura buona di un falso «nessuno sciopero»
        prima = componi(ELENCO, CANALE, ADESSO)
        dopo = componi("<html><body>Manutenzione</body></html>", CANALE, ADESSO, prima)
        self.assertFalse(dopo["fonti"]["mit"]["ok"])
        self.assertEqual(dopo["scioperi"], prima["scioperi"])

    def test_solo_quello_che_ferma_i_mezzi_a_torino(self):
        voci = per_id(leggi_elenco(ELENCO))
        self.assertTrue(riguarda_torino(voci["20270121-091220261134"]))   # più settori, nomina il TPL
        self.assertTrue(riguarda_torino(voci["20270201-221120260017"]))
        self.assertFalse(riguarda_torino(voci["20261216-301120261012"]))  # Piemonte, ma AMC di Casale (Alessandria)
        self.assertFalse(riguarda_torino(voci["20261216-241120261623"]))  # AMT di Genova
        self.assertFalse(riguarda_torino(voci["20261214-081020261525"]))  # aereo

    def test_tpl_in_provincia_di_torino_e_nazionale(self):
        base = {"settore": "Trasporto pubblico locale", "modalita": "4 ORE", "categoria": "PERSONALE AUTOFERROTRANVIERI"}
        self.assertTrue(riguarda_torino({**base, "regione": "Piemonte", "provincia": "Torino"}))
        self.assertTrue(riguarda_torino({**base, "regione": "Italia", "provincia": "Tutte"}))
        self.assertTrue(riguarda_torino({**base, "regione": "Piemonte", "provincia": "Torino", "categoria": "PERSONALE SOC. GTT"}))
        self.assertFalse(riguarda_torino({**base, "regione": "Piemonte", "provincia": "Torino", "categoria": "PERSONALE SOC. EXTRA.TO"}))

    def test_la_nota_dice_quali_aziende_del_tpl_scioperano(self):
        # note vere del Ministero: lo sciopero del 21-22 gennaio 2027 nominava GTT, quello del 19-20 che lo sostituisce no
        base = {"settore": "Plurisettoriale", "regione": "Italia", "provincia": "Tutte",
                "modalita": "SETTORE FERROVIARIO 24 ORE; *TPL: INTERA PRESTAZIONE DEL 20/1",
                "categoria": "PERSONALE IMPRESE CHE SVOLGONO ATTIVITA' FERROVIARIA"}
        senza = "*PER TPL SOCC. FER. SUD EST, SAD, TRENTINO TRASP., FER. UDINE C., SIST. TERRITORIALI, TFT, EAV, FER. CALABRIA"
        con = "*PER TPL SOCC. FER. SUD EST, GTT, SAD, TRENTINO TRASP., FER. UDINE C., SIST. TERRITORIALI, TFT, EAV, FER. CALABRIA"
        self.assertFalse(riguarda_torino({**base, "nota": senza}))
        self.assertTrue(riguarda_torino({**base, "nota": con}))
        # nel dubbio lo sciopero resta: nota vuota, di altro genere o con aziende escluse
        for nota in ("", "ASTENSIONE DAL LAVORO STRAORDINARIO", "PER TPL SOCC. SAD ESCLUSA", "ESCLUSO PER TPL SOC. SAD"):
            self.assertTrue(riguarda_torino({**base, "nota": nota}), nota)

    def test_legge_la_nota(self):
        pagina = ELENCO.replace('data-note=""', 'data-note="*PER TPL SOCC. SAD, EAV"')
        self.assertEqual({s["nota"] for s in leggi_elenco(pagina)}, {"*PER TPL SOCC. SAD, EAV"})
        self.assertEqual(componi(pagina, CANALE, ADESSO)["scioperi"], [])

    def test_il_giorno_dei_mezzi_negli_scioperi_di_piu_settori(self):
        voci = per_id(leggi_elenco(ELENCO))
        self.assertEqual(giorno_mezzi(voci["20270121-091220261134"]), date(2027, 1, 22))  # «*TPL: INTERA PRESTAZIONE DEL 22/1»
        self.assertEqual(giorno_mezzi(voci["20270201-221120260017"]), date(2027, 2, 2))   # «2/2 TPL E MARITTIMO», non il 3/2 aereo

    def test_il_giorno_passa_all_anno_dopo(self):
        s = {"settore": "Generale", "inizio": date(2026, 12, 31), "modalita": "TPL: INTERA PRESTAZIONE DEL 1/1"}
        self.assertEqual(giorno_mezzi(s), date(2027, 1, 1))


class TestCanaleGtt(unittest.TestCase):
    def test_legge_i_messaggi(self):
        m = leggi_canale(CANALE)
        self.assertEqual([x["id"] for x in m], ["20099", "22093", "22356", "22425"])
        self.assertTrue(m[2]["testo"].startswith("Servizi regolari GTT\nGTT non è coinvolta"))

    def test_avvisi_recenti_dal_piu_nuovo(self):
        adesso = datetime(2026, 12, 5, 9, 0, tzinfo=ROMA)
        self.assertEqual([a["id"] for a in avvisi_sciopero(leggi_canale(CANALE), adesso)], ["22425", "22356"])

    def test_gtt_non_coinvolta(self):
        m = leggi_canale(CANALE)
        self.assertTrue(gtt_non_coinvolta(m, date(2026, 12, 4)))
        self.assertFalse(gtt_non_coinvolta(m, date(2026, 11, 20)))


class TestComponi(unittest.TestCase):
    def test_tiene_solo_torino_con_il_giorno(self):
        d = componi(ELENCO, CANALE, ADESSO)
        self.assertEqual([(s["id"], s["giorno"]) for s in d["scioperi"]], [("20270121-091220261134", "2027-01-22"), ("20270201-221120260017", "2027-02-02")])
        self.assertTrue(d["fonti"]["mit"]["ok"] and d["fonti"]["gtt"]["ok"])
        json.dumps(d)  # il file deve essere JSON

    def test_una_fonte_giu_riusa_la_lettura_precedente(self):
        prima = componi(ELENCO, CANALE, ADESSO)
        dopo = componi(None, CANALE, datetime(2026, 12, 14, 6, 0, tzinfo=ROMA), prima)
        self.assertFalse(dopo["fonti"]["mit"]["ok"])
        self.assertEqual(dopo["fonti"]["mit"]["letto"], prima["fonti"]["mit"]["letto"])
        self.assertEqual(dopo["scioperi"], prima["scioperi"])

    def test_nessuna_lettura_mai(self):
        d = componi(None, None, ADESSO, None)
        self.assertIsNone(d["scioperi"])
        self.assertEqual(risposta(d, ADESSO.date()), "In questo momento non riusciamo a leggere le notizie sugli scioperi.")

    def test_solo_gtt_senza_annunci(self):
        d = componi(None, CANALE, ADESSO, None)
        self.assertEqual(risposta(d, ADESSO.date()), "GTT non ha annunciato scioperi per i prossimi giorni.")
        self.assertIn("elenco del Ministero dei Trasporti</a>", pagina_scioperi(d, ADESSO))


class TestAnnunciGtt(unittest.TestCase):
    ADESSO = datetime(2026, 11, 17, 6, 0, tzinfo=ROMA)

    def test_lo_sciopero_annunciato_da_gtt(self):
        a = annunci_gtt(leggi_canale(CANALE), self.ADESSO.date())
        self.assertEqual([(x["giorno"], x["titolo"], x["post"]) for x in a], [("2026-11-20", "Sciopero nazionale di 24 ore", "22093")])
        self.assertEqual(annunci_gtt(leggi_canale(CANALE), date(2026, 11, 21)), [])

    def test_quando_il_ministero_non_risponde(self):
        d = componi(None, CANALE, self.ADESSO, None)
        self.assertEqual(risposta(d, self.ADESSO.date()), "Il prossimo sciopero che può fermare i mezzi a Torino è venerdì 20 novembre.")
        self.assertIn("Domani sciopero dei mezzi", avviso_home(d, date(2026, 11, 19)))
        p = pagina_scioperi(d, self.ADESSO)
        self.assertIn("Venerdì 20 novembre: sciopero nazionale di 24 ore", p)
        self.assertIn('href="https://t.me/gttavvisi/22093"', p)

    def test_niente_doppioni_con_il_ministero(self):
        d = componi(None, CANALE, self.ADESSO, None)
        d["scioperi"] = [{"id": "1", "giorno": "2026-11-20", "inizio": "2026-11-20", "fine": "2026-11-20", "settore": "Trasporto pubblico locale",
                          "regione": "Italia", "provincia": "Tutte", "modalita": "24 ORE", "sindacati": "X", "categoria": "Y"}]
        self.assertEqual(pagina_scioperi(d, self.ADESSO).count('<article class="sciopero'), 1)


class TestAvvisoHome(unittest.TestCase):
    HOME = f"<p>prima</p>\n{INIZIO_AVVISO}{FINE_AVVISO}\n<p>dopo</p>"

    def test_compare_nei_tre_giorni_prima(self):
        d = componi(ELENCO, CANALE, ADESSO)
        self.assertEqual(avviso_home(d, date(2027, 1, 18)), "")
        self.assertIn("venerdì 22 gennaio", avviso_home(d, date(2027, 1, 19)).lower())
        self.assertIn("Domani sciopero dei mezzi", avviso_home(d, date(2027, 1, 21)))
        self.assertIn("Oggi sciopero dei mezzi", avviso_home(d, date(2027, 1, 22)))
        self.assertIn('href="scioperi/"', avviso_home(d, date(2027, 1, 22)))

    def test_non_compare_se_gtt_non_e_coinvolta(self):
        d = componi(ELENCO, CANALE, ADESSO)
        d["scioperi"][0]["gtt_non_coinvolta"] = True
        self.assertEqual(avviso_home(d, date(2027, 1, 22)), "")

    def test_sostituisce_tra_i_marcatori(self):
        d = componi(ELENCO, CANALE, ADESSO)
        uno = con_avviso(self.HOME, d, date(2027, 1, 22))
        self.assertIn("avviso-sciopero", uno)
        self.assertEqual(con_avviso(uno, d, date(2027, 3, 1)), self.HOME)  # il giorno dopo sparisce

    def test_senza_marcatori_si_ferma(self):
        with self.assertRaises(ValueError):
            con_avviso("<p>home</p>", None, ADESSO.date())


class TestPagina(unittest.TestCase):
    def test_pagina_con_gli_scioperi(self):
        p = pagina_scioperi(componi(ELENCO, CANALE, ADESSO), ADESSO)
        self.assertIn(f"<title>{TITOLO}</title>", p)
        self.assertIn('<link rel="canonical" href="https://arriva-to.it/scioperi/">', p)
        self.assertIn("Il prossimo sciopero che può fermare i mezzi a Torino è venerdì 22 gennaio.", p)
        self.assertIn("Martedì 2 febbraio: sciopero di più settori, mezzi compresi", p)
        self.assertIn('"@type": "FAQPage"', p)
        self.assertIn('href="/arrivi/"', p)
        self.assertIn("TPL: intera prestazione del 22/1", p)
        self.assertNotIn("al lunedì 1 febbraio", p)

    def test_pagina_senza_dati(self):
        p = pagina_scioperi(None, ADESSO)
        self.assertIn("non riusciamo a leggere", p)
        self.assertNotIn('class="sciopero', p)

    def test_scioperi_passati_spariscono(self):
        p = pagina_scioperi(componi(ELENCO, CANALE, ADESSO), datetime(2027, 3, 1, 6, 0, tzinfo=ROMA))
        self.assertIn("Nessuno sciopero dei mezzi in programma a Torino.", p)


if __name__ == "__main__":
    unittest.main()


class TestDatiDalMac(unittest.TestCase):
    def setUp(self):
        from motore.scioperi import valida
        self.valida = valida
        self.dati = json.loads(json.dumps(componi(ELENCO, CANALE, ADESSO)))

    def test_i_dati_veri_sono_validi(self):
        self.assertTrue(self.valida(self.dati))
        self.assertTrue(self.valida(json.loads(json.dumps(componi(None, CANALE, ADESSO)))))

    def test_forme_sbagliate(self):
        self.assertFalse(self.valida(None))
        self.assertFalse(self.valida([]))
        self.assertFalse(self.valida({**self.dati, "fonti": {"mit": {"ok": "si"}, "gtt": {"ok": True}}}))
        rotto = json.loads(json.dumps(self.dati))
        rotto["scioperi"][0]["giorno"] = "domani"
        self.assertFalse(self.valida(rotto))
        rotto = json.loads(json.dumps(self.dati))
        rotto["avvisi"][0]["testo"] = 3
        self.assertFalse(self.valida(rotto))

    def test_lettura_vecchia_solo_dopo_36_ore(self):
        d = componi(None, CANALE, datetime(2026, 12, 14, 6, 0, tzinfo=ROMA), self.dati)
        self.assertNotIn("non ha più risposto", pagina_scioperi(d, datetime(2026, 12, 14, 6, 0, tzinfo=ROMA)))
        d = componi(None, CANALE, datetime(2026, 12, 15, 6, 0, tzinfo=ROMA), self.dati)
        self.assertIn("Da allora il Ministero non ha più risposto", pagina_scioperi(d, datetime(2026, 12, 15, 6, 0, tzinfo=ROMA)))
