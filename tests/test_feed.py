"""Test del feed dei consigli (porta di scripts/test_build_consigli_feed.py)."""
import json
import unittest
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone

from motore import feed as b
from motore.luogo import FermataVicina
from tests.test_pagine import L

BASE = "https://arriva-to.it/come-arrivare/"


def consiglio(**over):
    c = {
        "id": "villaggio-natale-2026",
        "priorita": 50,
        "titolo": "Come arrivare al Villaggio di Natale",
        "testo": "In piazza Solferino fermano i bus 11, 14, 29, 59, 63 e 67.",
        "cta": "Apri la guida",
        "inizio": "2026-12-05",
        "fine": "2027-01-06",
        "posizioni": ["home", "stop", "nearby"],
        "fermate": ["1294", "2069", "3418", "2529", "2531"],
        "linee": ["11", "14", "29", "59", "59/", "63", "67"],
    }
    c.update(over)
    return {k: v for k, v in c.items() if v is not None}


def luogo(slug="villaggio-di-natale", c=None, **over):
    return replace(L, slug=slug, fermate=[], consiglio=c, **over)


def collect(luoghi):
    return b.raccogli_tips(luoghi, [])


def uno(**over):
    return collect([luogo(c=consiglio(**over))])


class Valid(unittest.TestCase):
    def test_villaggio_matches_spec_example(self):
        self.assertEqual(uno(), [{
            "id": "villaggio-natale-2026",
            "enabled": True,
            "priority": 50,
            "title": "Come arrivare al Villaggio di Natale",
            "body": "In piazza Solferino fermano i bus 11, 14, 29, 59, 63 e 67.",
            "ctaLabel": "Apri la guida",
            "url": BASE + "villaggio-di-natale.html",
            "startAt": "2026-12-05T00:00:00+01:00",
            "endAt": "2027-01-06T23:59:59+01:00",
            "placements": ["home", "stop", "nearby"],
            "match": {"stopCodes": ["1294", "2069", "3418", "2529", "2531"],
                      "lineIds": ["11", "14", "29", "59", "59/", "63", "67"]},
            "icon": None,
            "place": {"name": "Allianz Stadium", "lat": 45.1, "lon": 7.6},
        }])

    def test_luogo_without_consiglio_is_left_out(self):
        self.assertEqual(collect([luogo("a"), luogo("b")]), [])

    def test_disabled_is_left_out(self):
        self.assertEqual(uno(attivo=False), [])

    def test_sorted_by_id_and_placements_in_fixed_order(self):
        tips = collect([
            luogo("a", consiglio(id="zeta", posizioni=["stop", "home"])),
            luogo("b", consiglio(id="alfa")),
        ])
        self.assertEqual([t["id"] for t in tips], ["alfa", "zeta"])
        self.assertEqual(tips[1]["placements"], ["home", "stop"])

    def test_feed_roundtrip_validates(self):
        feed = b.build_feed(uno(), datetime(2026, 12, 3, 9, 0, tzinfo=b.ROME))
        self.assertEqual(feed["updatedAt"], "2026-12-03T09:00:00+01:00")
        b.validate_feed(json.loads(b.dumps(feed)))

    def test_id_fissato_e_fermate_di_default(self):
        l = replace(L, slug="villaggio-di-natale", fermate=[FermataVicina("1294", None, None)],
                    consiglio={"id": "villaggio-natale-2026", "priorita": 50, "titolo": "Come arrivare al Villaggio di Natale",
                               "testo": "In piazza Solferino fermano i bus 11, 14, 29, 59, 63 e 67.",
                               "inizio": date(2026, 12, 5), "fine": date(2027, 1, 6),
                               "posizioni": ["home", "stop", "nearby"], "linee": ["11"]})
        tip = b.raccogli_tips([l], [])[0]
        self.assertEqual(tip["id"], "villaggio-natale-2026")
        self.assertEqual(tip["match"]["stopCodes"], ["1294"])
        self.assertEqual(tip["url"], "https://arriva-to.it/come-arrivare/villaggio-di-natale.html")
        self.assertEqual(tip["ctaLabel"], "Apri la guida")
        self.assertEqual(tip["endAt"], "2027-01-06T23:59:59+01:00")


class Offsets(unittest.TestCase):
    def test_winter_and_summer_offsets_are_computed(self):
        tips = uno(inizio="2027-03-27", fine="2027-06-15")
        self.assertEqual(tips[0]["startAt"], "2027-03-27T00:00:00+01:00")
        self.assertEqual(tips[0]["endAt"], "2027-06-15T23:59:59+02:00")

    def test_local_datetime_without_offset_is_turin_time(self):
        tips = uno(inizio="2027-07-01T18:30", fine="2027-07-01T23:00")
        self.assertEqual(tips[0]["startAt"], "2027-07-01T18:30:00+02:00")

    def test_wrong_explicit_offset_is_an_error(self):
        with self.assertRaises(b.FeedError):
            uno(inizio="2027-07-01T00:00:00+01:00")

    def test_test_does_not_depend_on_machine_zone(self):
        self.assertEqual(b.rome_datetime("2026-12-05", end=False).tzinfo, b.ROME)

    def test_toml_date_and_datetime_values(self):
        tips = uno(inizio=date(2027, 7, 1), fine=datetime(2027, 7, 2, 18, 30))
        self.assertEqual(tips[0]["startAt"], "2027-07-01T00:00:00+02:00")
        self.assertEqual(tips[0]["endAt"], "2027-07-02T18:30:00+02:00")
        self.assertEqual(b.rome_datetime(date(2027, 7, 2), end=True).isoformat(), "2027-07-02T23:59:59+02:00")

    def test_toml_aware_datetime_checks_offset(self):
        ok = datetime(2027, 7, 1, 10, 0, tzinfo=timezone(timedelta(hours=2)))
        self.assertEqual(b.rome_datetime(ok, end=False).isoformat(), "2027-07-01T10:00:00+02:00")
        with self.assertRaises(b.FeedError):
            b.rome_datetime(datetime(2027, 7, 1, 10, 0, tzinfo=timezone(timedelta(hours=1))), end=False)


class Errors(unittest.TestCase):
    def assertFeedError(self, luoghi):
        with self.assertRaises(b.FeedError):
            collect(luoghi)

    def err(self, **over):
        self.assertFeedError([luogo(c=consiglio(**over))])

    def test_missing_fields(self):
        for key in ("titolo", "testo", "inizio", "fine", "posizioni", "priorita", "linee"):
            with self.subTest(key=key):
                self.err(**{key: None})

    def test_bad_dates(self):
        self.err(inizio="5 dicembre")
        self.err(inizio="2026-02-30")
        self.err(inizio=12)

    def test_end_before_start(self):
        self.err(inizio="2027-01-07", fine="2027-01-06")

    def test_duplicate_ids(self):
        self.assertFeedError([luogo("a", consiglio()), luogo("b", consiglio())])

    def test_nearby_without_stop_codes(self):
        self.err(fermate=[])

    def test_lines_only_is_fine_without_nearby(self):
        tips = uno(fermate=[], posizioni=["home", "stop"])
        self.assertEqual(tips[0]["match"]["stopCodes"], [])

    def test_no_stops_and_no_lines(self):
        self.err(fermate=[], linee=[], posizioni=["home"])

    def test_unknown_or_route_placement(self):
        self.err(posizioni=["route"])
        self.err(posizioni=[])

    def test_url_is_built_from_slug(self):
        self.assertEqual(collect([luogo("altro-posto", consiglio())])[0]["url"], BASE + "altro-posto.html")

    def test_attivo_must_be_bool(self):
        self.err(attivo="no")

    def test_bad_id_priority_codes(self):
        self.err(id="Villaggio Natale")
        self.err(priorita=-1)
        self.err(fermate=["12a"])

    def test_linea_con_piu_finale_come_nel_gtfs(self):
        self.assertEqual(uno(linee=["13", "13+", "59/"])[0]["match"]["lineIds"], ["13", "13+", "59/"])
        self.err(linee=["13++"])
        self.err(linee=["+13"])
        self.err(linee=["13 "])
        self.err(linee=["13/+"])

    def test_unknown_key_and_emoji(self):
        self.err(sponsor="x")
        self.err(titolo="Natale ✨")

    def test_default_stop_codes_are_validated(self):
        l = replace(luogo(c=consiglio(fermate=None)), fermate=[FermataVicina("12a", None, None)])
        self.assertFeedError([l])

    def test_long_text_is_only_a_warning(self):
        avvisi = []
        b.raccogli_tips([luogo(c=consiglio(testo="x" * 130))], avvisi)
        self.assertEqual(len(avvisi), 1)


class MessaggiItaliani(unittest.TestCase):
    def test_manca_priorita_in_italiano(self):
        luogo = replace(L, consiglio={"titolo": "t", "testo": "x", "inizio": date(2026, 12, 5),
                                      "fine": date(2026, 12, 6), "posizioni": ["home"], "linee": ["72"]})
        with self.assertRaises(b.FeedError) as e:
            b.raccogli_tips([luogo], [])
        self.assertIn("manca priorita", str(e.exception))


class FeedValidation(unittest.TestCase):
    def test_rejects_extra_fields(self):
        feed = b.build_feed(uno(), datetime(2026, 12, 3, tzinfo=b.ROME))
        feed["tips"][0]["sponsorLabel"] = "x"
        with self.assertRaises(b.FeedError):
            b.validate_feed(feed)

    def test_rejects_wrong_version(self):
        with self.assertRaises(b.FeedError):
            b.validate_feed({"version": 2, "updatedAt": "2026-12-03T09:00:00+01:00", "tips": []})

    def test_empty_feed_is_valid(self):
        b.validate_feed({"version": 1, "updatedAt": "2026-12-03T09:00:00+01:00", "tips": [],
                         "settings": {"cityTips": True, "homeCount": 3}})

    def test_settings_obbligatori_e_nei_limiti(self):
        base = {"version": 1, "updatedAt": "2026-12-03T09:00:00+01:00", "tips": []}
        for settings in (None, {}, {"cityTips": True}, {"cityTips": "si", "homeCount": 3},
                         {"cityTips": True, "homeCount": 0}, {"cityTips": True, "homeCount": 6},
                         {"cityTips": True, "homeCount": True}, {"cityTips": True, "homeCount": 3, "altro": 1}):
            feed = dict(base) if settings is None else base | {"settings": settings}
            with self.subTest(settings=settings), self.assertRaises(b.FeedError):
                b.validate_feed(feed)

    def test_version_resta_1(self):
        self.assertEqual(b.build_feed([], datetime(2026, 12, 3, tzinfo=b.ROME))["version"], 1)


class ConsigliCitta(unittest.TestCase):
    """1.7: citta → match.city, quando → when, dati/consigli.toml → settings."""

    def test_citta_e_quando_nel_feed(self):
        [t] = uno(citta=True, quando="Fino al 6 gennaio")
        self.assertEqual(t["match"], {"stopCodes": ["1294", "2069", "3418", "2529", "2531"],
                                      "lineIds": ["11", "14", "29", "59", "59/", "63", "67"], "city": True})
        self.assertEqual(t["when"], "Fino al 6 gennaio")
        b.validate_feed(json.loads(b.dumps(b.build_feed([t], datetime(2026, 12, 3, tzinfo=b.ROME)))))

    def test_senza_citta_il_tip_resta_come_prima(self):
        for over in ({}, {"citta": False}):
            [t] = uno(**over)
            self.assertNotIn("city", t["match"])
            self.assertNotIn("when", t)

    def test_citta_senza_fermate_ne_linee(self):
        [t] = uno(citta=True, fermate=[], linee=[], posizioni=["home"])
        self.assertEqual(t["match"], {"stopCodes": [], "lineIds": [], "city": True})
        with self.assertRaises(b.FeedError):
            uno(fermate=[], linee=[], posizioni=["home"])

    def test_valori_sbagliati(self):
        for over in ({"citta": "si"}, {"quando": ""}, {"quando": " Sabato"}, {"quando": "x" * 31},
                     {"quando": "Sabato \U0001F389"}, {"quando": 3}):
            with self.subTest(over=over), self.assertRaises(b.FeedError):
                uno(**over)
        self.assertEqual(uno(quando="x" * 30)[0]["when"], "x" * 30)

    def test_validate_rifiuta_city_false_esplicito(self):
        feed = b.build_feed(uno(), datetime(2026, 12, 3, tzinfo=b.ROME))
        feed["tips"][0]["match"]["city"] = False
        with self.assertRaises(b.FeedError):
            b.validate_feed(feed)

    def test_impostazioni(self):
        casi = [
            (None, True, 3, 0),
            ("", True, 3, 0),
            ("citta = false\nin_home = 5\n", False, 5, 0),
            ("citta = true\nin_home = 1\n", True, 1, 0),
            ("in_home = 0\n", True, 1, 1),
            ("in_home = 9\n", True, 5, 1),
            ('in_home = "tre"\n', True, 3, 1),
            ('citta = "no"\n', True, 3, 1),
            ("in_home = true\n", True, 3, 1),
            ("altro = 1\n", True, 3, 1),
        ]
        for testo, citta, n, quanti_avvisi in casi:
            with self.subTest(testo=testo):
                avvisi = []
                self.assertEqual(b.leggi_impostazioni(testo, avvisi), {"cityTips": citta, "homeCount": n})
                self.assertEqual(len(avvisi), quanti_avvisi)

    def test_impostazioni_scritte_male(self):
        with self.assertRaises(b.FeedError):
            b.leggi_impostazioni("citta = ", [])

    def test_settings_nel_feed(self):
        feed = b.build_feed([], datetime(2026, 12, 3, tzinfo=b.ROME), {"cityTips": False, "homeCount": 5})
        self.assertEqual(feed["settings"], {"cityTips": False, "homeCount": 5})
        b.validate_feed(feed)


class ConsigliDaEventi(unittest.TestCase):
    def evento(self, **s):
        from motore.evento import carica_evento
        from tests.test_evento import scheda, LUOGHI
        from tests.test_pagine import G
        self.G = G
        ev = carica_evento(scheda(**s), "concerto-di-prova-2026.md", G, LUOGHI)
        return ev

    def tip(self, ev, avvisi=None, **kw):
        return b.tip_da_evento(ev, [] if avvisi is None else avvisi, gtfs=self.G, **kw)

    def test_default_evento_confermato(self):
        ev = self.evento()
        t = self.tip(ev)
        self.assertEqual(t["id"], "concerto-di-prova-2026")
        self.assertEqual(t["priority"], 60)
        self.assertEqual(t["title"], "Come arrivare a Concerto di prova")
        self.assertEqual(t["body"], "Martedì 15 dicembre a Allianz Stadium: linee e fermate nella guida.")
        self.assertEqual(t["ctaLabel"], "Apri la guida")
        self.assertEqual(t["url"], "https://arriva-to.it/eventi/concerto-di-prova-2026.html")
        self.assertEqual(t["startAt"], "2026-12-12T00:00:00+01:00")
        self.assertEqual(t["endAt"], "2026-12-15T23:30:00+01:00")
        self.assertEqual(t["placements"], ["home", "stop", "nearby"])
        self.assertEqual(t["match"], {"stopCodes": ["2442"], "lineIds": ["72", "72/", "VE1"]})
        b.validate_feed(b.build_feed([t], datetime(2026, 12, 3, tzinfo=b.ROME)))

    def test_date_multi_giorno(self):
        ev = self.evento(inizio="2026-12-05", fine="2027-01-06")
        self.assertTrue(self.tip(ev)["body"].startswith("Dal 5 dicembre al 6 gennaio a Allianz"))

    def test_anticipato_senza_consiglio_nessun_tip(self):
        self.assertIsNone(self.tip(self.evento(stato='"anticipato dalla stampa"')))

    def test_anticipato_con_attivo_true(self):
        ev = self.evento(stato='"anticipato dalla stampa"', consiglio="{ attivo = true }")
        self.assertIsNotNone(self.tip(ev))

    def test_attivo_false_su_confermato(self):
        self.assertIsNone(self.tip(self.evento(consiglio="{ attivo = false }")))

    def test_id_fissato(self):
        self.assertEqual(self.tip(self.evento(consiglio='{ id = "concerto-x" }'))["id"], "concerto-x")

    def test_inizio_tre_giorni_prima_scostamento_estate(self):
        ev = self.evento(inizio="2026-07-01T21:00:00", fine="2026-07-01T23:00:00")
        self.assertEqual(self.tip(ev)["startAt"], "2026-06-28T00:00:00+02:00")

    def test_inizio_attraversa_cambio_ora(self):
        ev = self.evento(inizio="2027-03-30T21:00:00", fine="2027-03-30T23:00:00")
        self.assertEqual(self.tip(ev)["startAt"], "2027-03-27T00:00:00+01:00")

    def test_linee_filtrate_dal_luogo(self):
        from dataclasses import replace
        from motore.luogo import FermataVicina
        ev = self.evento()
        ev = replace(ev, luogo=replace(ev.luogo, fermate=[FermataVicina("2442", None, ("VE1",))]))
        self.assertEqual(self.tip(ev)["match"]["lineIds"], ["VE1"])

    def test_linee_senza_doppioni_in_ordine_gtfs(self):
        from dataclasses import replace
        from motore.luogo import FermataVicina
        ev = self.evento()
        ev = replace(ev, luogo=replace(ev.luogo, fermate=[FermataVicina("1197", None, None), FermataVicina("2442", None, None)]))
        self.assertEqual(self.tip(ev)["match"]["lineIds"], ["72", "72/", "VE1"])

    def test_concluso_senza_tip(self):
        ev = self.evento()
        self.assertIsNone(self.tip(ev, adesso=datetime(2026, 12, 16, tzinfo=b.ROME)))
        self.assertIsNotNone(self.tip(ev, adesso=datetime(2026, 12, 15, 22, tzinfo=b.ROME)))

    def test_campo_sconosciuto_nomina_lo_slug(self):
        with self.assertRaises(b.FeedError) as e:
            self.tip(self.evento(consiglio='{ pippo = 1 }'))
        self.assertIn("concerto-di-prova-2026", str(e.exception))

    def test_testo_lungo_avvisa(self):
        avvisi = []
        ev = self.evento(nome='"Concerto con un nome molto molto molto lungo da superare il limite del titolo"')
        self.tip(ev, avvisi)
        self.assertTrue(any("titolo" in a for a in avvisi))

    def test_override_di_campi(self):
        t = self.tip(self.evento(consiglio='{ priorita = 70, titolo = "Ciao", testo = "Testo.", cta = "Vai", posizioni = ["home"] }'))
        self.assertEqual((t["priority"], t["title"], t["body"], t["ctaLabel"], t["placements"]), (70, "Ciao", "Testo.", "Vai", ["home"]))

    def test_id_doppio_luogo_evento(self):
        ev = self.evento(consiglio='{ id = "villaggio-natale-2026" }')
        with self.assertRaises(b.FeedError):
            b.raccogli_tips([luogo(c=consiglio())], [], eventi=[ev], gtfs=self.G)

    def test_eventi_senza_gtfs_errore_esplicito(self):
        with self.assertRaises(b.FeedError):
            b.raccogli_tips([], [], eventi=[self.evento()])

    def test_raccogli_ordina_e_salta_conclusi(self):
        ev = self.evento()
        tips = b.raccogli_tips([luogo(c=consiglio())], [], eventi=[ev], gtfs=self.G)
        self.assertEqual([t["id"] for t in tips], ["concerto-di-prova-2026", "villaggio-natale-2026"])
        tips = b.raccogli_tips([], [], eventi=[ev], adesso=datetime(2027, 1, 1, tzinfo=b.ROME), gtfs=self.G)
        self.assertEqual(tips, [])

    def test_evento_su_posto_fermate_e_linee_calcolate(self):
        from motore.evento import carica_evento
        from tests.test_evento import scheda
        from tests.test_posto import GP, P
        ev = carica_evento(scheda(luogo='"piazza-di-prova"'), "festa-in-piazza-2026.md", GP, {"piazza-di-prova": P})
        t = b.tip_da_evento(ev, [], gtfs=GP)
        self.assertEqual(t["match"], {"stopCodes": ["501", "502", "503"], "lineIds": []})
        self.assertEqual(t["body"], "Martedì 15 dicembre a Piazza di prova: fermate vicine nella pagina.")

    def test_evento_su_posto_linee_scritte_a_mano_restano(self):
        from motore.evento import carica_evento
        from tests.test_evento import scheda
        from tests.test_posto import GP, P
        ev = carica_evento(scheda(luogo='"piazza-di-prova"', consiglio='{ linee = ["4"], testo = "Prendi il 4." }'),
                           "festa-in-piazza-2026.md", GP, {"piazza-di-prova": P})
        t = b.tip_da_evento(ev, [], gtfs=GP)
        self.assertEqual(t["match"], {"stopCodes": ["501", "502", "503"], "lineIds": ["4"]})
        self.assertEqual(t["body"], "Prendi il 4.")



class LuogoEInizio(unittest.TestCase):
    """1.7: «place» (dove andare) e «eventStart» (quando comincia l'evento) nel feed."""

    def evento(self, **s):
        from motore.evento import carica_evento
        from tests.test_evento import scheda, LUOGHI
        from tests.test_pagine import G
        self.G = G
        return carica_evento(scheda(**s), "concerto-di-prova-2026.md", G, LUOGHI)

    def test_evento_ha_luogo_e_inizio(self):
        t = b.tip_da_evento(self.evento(), [], gtfs=self.G)
        self.assertEqual(t["place"], {"name": "Allianz Stadium", "lat": 45.1, "lon": 7.6})
        self.assertEqual(t["eventStart"], "2026-12-15T21:00:00+01:00")
        # Il consiglio si vede da tre giorni prima: startAt resta quello.
        self.assertEqual(t["startAt"], "2026-12-12T00:00:00+01:00")
        b.validate_feed(json.loads(b.dumps(b.build_feed([t], datetime(2026, 12, 3, tzinfo=b.ROME)))))

    def test_evento_di_tutto_il_giorno_comincia_a_mezzanotte(self):
        t = b.tip_da_evento(self.evento(inizio="2026-12-05", fine="2027-01-06"), [], gtfs=self.G)
        self.assertEqual(t["eventStart"], "2026-12-05T00:00:00+01:00")

    def test_evento_su_posto(self):
        from motore.evento import carica_evento
        from tests.test_evento import scheda
        from tests.test_posto import GP, P
        ev = carica_evento(scheda(luogo='"piazza-di-prova"'), "festa-in-piazza-2026.md", GP, {"piazza-di-prova": P})
        t = b.tip_da_evento(ev, [], gtfs=GP)
        self.assertEqual(t["place"], {"name": "Piazza di prova", "lat": 45.0, "lon": 7.6})

    def test_guida_luogo_ha_luogo_ma_non_inizio(self):
        t = uno()[0]
        self.assertIn("place", t)
        self.assertNotIn("eventStart", t)

    def test_coordinate_arrotondate(self):
        t = collect([luogo(c=consiglio(), coordinate=(45.07112345678, 7.68571234567))])[0]
        self.assertEqual(t["place"], {"name": "Allianz Stadium", "lat": 45.071123, "lon": 7.685712})

    def test_validate_controlla_luogo_e_inizio(self):
        t = b.tip_da_evento(self.evento(), [], gtfs=self.G)
        ora = datetime(2026, 12, 3, tzinfo=b.ROME)
        for rotto in ({"name": "X"}, {"name": "X", "lat": 95.0, "lon": 7.6}, {"name": "", "lat": 45.0, "lon": 7.6},
                      {"name": "X", "lat": "45", "lon": 7.6}, {"name": "X", "lat": 45.0, "lon": 7.6, "z": 1}):
            with self.assertRaises(b.FeedError, msg=rotto):
                b.validate_feed(b.build_feed([{**t, "place": rotto}], ora))
        with self.assertRaises(b.FeedError):
            b.validate_feed(b.build_feed([{**t, "eventStart": "domani"}], ora))
        with self.assertRaises(b.FeedError):
            b.validate_feed(b.build_feed([{**t, "eventStart": "2026-12-15T21:00:00"}], ora))


class NomeSenzaGiorno(unittest.TestCase):
    """«name»: l'evento senza parole di giorno, per l'elenco «In città» che scrive la data da solo."""

    def evento(self, **s):
        from motore.evento import carica_evento
        from tests.test_evento import scheda, LUOGHI
        from tests.test_pagine import G
        self.G = G
        return carica_evento(scheda(**s), "concerto-di-prova-2026.md", G, LUOGHI)

    def tip(self, avvisi=None, consiglio=None, **s):
        ev = self.evento(**s)
        if consiglio is not None:
            ev = replace(ev, consiglio=consiglio)
        return b.tip_da_evento(ev, [] if avvisi is None else avvisi, gtfs=self.G)

    def test_nome_scritto_nella_scheda(self):
        t = self.tip(nome='"Concerto di prova, 15 dicembre 2026"',
                     consiglio={"titolo": "Oggi il concerto di prova", "nome": "Il concerto di prova"})
        self.assertEqual(t["title"], "Oggi il concerto di prova")
        self.assertEqual(t["name"], "Il concerto di prova")
        b.validate_feed(json.loads(b.dumps(b.build_feed([t], datetime(2026, 12, 3, tzinfo=b.ROME)))))

    def test_senza_nome_vale_il_nome_dell_evento(self):
        self.assertEqual(self.tip()["name"], "Concerto di prova")

    def test_toglie_solo_la_data_di_inizio_in_coda(self):
        self.assertEqual(self.tip(nome='"Tedua allo stadio, 15 dicembre 2026"')["name"], "Tedua allo stadio")
        # La fine dell'evento non sposta la data: conta il giorno d'inizio a Torino.
        t = self.tip(nome='"Notte bianca, 15 dicembre 2026"', inizio="2026-12-15T23:30:00", fine="2026-12-16T02:00:00")
        self.assertEqual(t["name"], "Notte bianca")

    def test_data_diversa_o_anno_nel_nome_niente_name(self):
        for nome in ("Concerto di prova, 16 dicembre 2026", "Concerto di prova 2026", "Festa, dicembre 2026",
                     "Apertura, 11-15 dicembre 2026", "Concerto di prova, 15 dicembre"):
            self.assertNotIn("name", self.tip(nome=f'"{nome}"'), nome)

    def test_nome_dell_evento_troppo_lungo_niente_name(self):
        avvisi = []
        t = self.tip(avvisi, nome='"' + "x" * 61 + '"', consiglio={"titolo": "Oggi il concerto"})
        self.assertNotIn("name", t)
        self.assertEqual(avvisi, [])
        self.assertEqual(self.tip(nome='"' + "x" * 60 + '"', consiglio={"titolo": "Oggi il concerto"})["name"], "x" * 60)

    def test_nome_scritto_vince_e_lungo_avvisa_soltanto(self):
        avvisi = []
        t = self.tip(avvisi, consiglio={"nome": "y" * 61})
        self.assertEqual(t["name"], "y" * 61)
        self.assertEqual(len(avvisi), 1)
        self.assertIn("nome", avvisi[0])

    def test_nome_sbagliato(self):
        for rotto in ("", "  ", " Concerto", "Concerto ", "Con\ncerto", "Concerto \U0001F389", 3, True):
            with self.assertRaises(b.FeedError, msg=repr(rotto)):
                self.tip(consiglio={"nome": rotto})

    def test_guida_luogo_solo_se_scritto(self):
        # Il nome del luogo non è il nome di quello che succede: senza «nome» il tip resta com'era.
        self.assertNotIn("name", uno()[0])
        [t] = uno(nome="Il Villaggio di Natale")
        self.assertEqual(t["name"], "Il Villaggio di Natale")
        self.assertEqual(t["title"], "Come arrivare al Villaggio di Natale")
        for rotto in ("", " x", "Natale ✨", 3):
            with self.assertRaises(b.FeedError, msg=repr(rotto)):
                uno(nome=rotto)

    def test_validate_controlla_name(self):
        t = self.tip()
        ora = datetime(2026, 12, 3, tzinfo=b.ROME)
        b.validate_feed(b.build_feed([t], ora))
        senza = {k: v for k, v in t.items() if k != "name"}
        b.validate_feed(b.build_feed([senza], ora))
        for rotto in ("", " x", "x\ny", 3, None):
            with self.assertRaises(b.FeedError, msg=repr(rotto)):
                b.validate_feed(b.build_feed([{**t, "name": rotto}], ora))


if __name__ == "__main__":
    unittest.main()
