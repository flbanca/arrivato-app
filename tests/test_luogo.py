import unittest
from datetime import date
from motore.gtfs import Gtfs
from motore.luogo import carica_luogo
from motore.errori import SchedaError

G = Gtfs.da_righe([
    {"c": "1197", "n": "Porta Susa Cap", "l": ["72"], "d": {"72": "Venaria Reale"}},
    {"c": "2441", "n": "Stadio", "l": ["72"], "d": {"72": "Venaria Reale"}},
    {"c": "40", "n": "Porta Nuova", "l": ["52"], "d": {"52": "Venaria"}},
    {"c": "1765", "n": "Treviso", "l": ["52", "72"], "d": {"52": "Venaria", "72": "Venaria Reale"}},
    {"c": "9", "n": "Altrove", "l": ["9"], "d": {"9": "Stura"}},
])

def scheda(**sostituzioni):
    campi = {
        "nome": '"Allianz Stadium"', "titolo": '"T – arrivaTO"', "h1": '"Come arrivare allo Stadium"',
        "descrizione": '"Descrizione."', "categoria": '"stadi-e-arene"', "zona": '"nord-ovest"',
        "indirizzo": '"Corso Scirea 50"', "coordinate": "[45.1, 7.6]",
        "risposta": '"Bus {72} da {fermata:1197}."', "ultimo_controllo": "2026-11-27",
        "titolo_fermate": '"Le fermate"', "og_image": '"og-x.jpg"', "og_alt": '"Alt."', "ritorno": '"Bus {72}."',
    }
    campi.update(sostituzioni)
    righe = ['tipo = "luogo"'] + [f"{k} = {v}" for k, v in campi.items() if v is not None]
    righe += ['[[partenza]]', 'da = "Da Porta Susa"', 'tempo = "circa 40 minuti"', 'passi = ["Bus {72} fino a {fermata:2441}."]',
              '[[fermata]]', 'codice = "2441"', '[[domanda]]', 'd = "Quanto ci vuole?"', 'r = "Circa 40 minuti."',
              '[riquadri]', 'linee = ["72"]', 'fermata = "2441"', 'da_porta_susa = "circa 40 minuti"', 'da_porta_nuova = "45 minuti"']
    return "+++\n" + "\n".join(righe) + "\n+++\n"

class CaricaLuogo(unittest.TestCase):
    def test_valido(self):
        l = carica_luogo(scheda(), "allianz-stadium.md", G)
        self.assertEqual(l.slug, "allianz-stadium")
        self.assertEqual(l.ultimo_controllo, date(2026, 11, 27))
        self.assertEqual(l.partenze[0].passi, ["Bus {72} fino a {fermata:2441}."])
        self.assertEqual(l.fermate[0].codice, "2441")
        self.assertIsNone(l.consiglio)

    def test_etichetta_con_segnaposto_rifiutata(self):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(scheda(h1='"Allo stadio col {72}"'), "a.md", G)
        self.assertEqual(e.exception.campo, "h1")
        self.assertIn("testo semplice", str(e.exception))

    def test_tempo_con_segnaposto_rifiutato(self):
        testo = scheda().replace('tempo = "circa 40 minuti"', 'tempo = "circa 40 minuti col {72}"')
        with self.assertRaises(SchedaError) as e:
            carica_luogo(testo, "a.md", G)
        self.assertEqual(e.exception.campo, "partenza[1].tempo")

    def test_riquadri(self):
        l = carica_luogo(scheda(), "a.md", G)
        self.assertEqual(l.riquadri.linee, ["72"])
        self.assertEqual(l.riquadri.fermata, "2441")

    def test_cta_linea_assente_usa_la_prima(self):
        l = carica_luogo(scheda(), "a.md", G)
        self.assertIsNone(l.cta_linea)
        self.assertEqual(l.linea_invito, "72")

    def test_cta_linea_valida(self):
        l = carica_luogo(scheda(cta_linea='"72"'), "a.md", G)
        self.assertEqual(l.linea_invito, "72")

    def test_cta_linea_vuota_niente_linea(self):
        l = carica_luogo(scheda(cta_linea='""'), "a.md", G)
        self.assertEqual(l.cta_linea, "")
        self.assertIsNone(l.linea_invito)

    def test_cta_linea_non_tra_le_linee(self):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(scheda(cta_linea='"99"'), "a.md", G)
        self.assertEqual(e.exception.campo, "cta_linea")

    def test_cta_linea_non_testo(self):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(scheda(cta_linea="72"), "a.md", G)
        self.assertEqual(e.exception.campo, "cta_linea")

    def test_riquadri_mancanti(self):
        testo = scheda().split("[riquadri]")[0] + "+++\n"
        with self.assertRaises(SchedaError) as e:
            carica_luogo(testo, "a.md", G)
        self.assertEqual(e.exception.campo, "riquadri")

    def test_riquadri_linea_inesistente(self):
        testo = scheda().replace('linee = ["72"]', 'linee = ["73"]')
        with self.assertRaises(SchedaError) as e:
            carica_luogo(testo, "a.md", G)
        self.assertEqual(e.exception.campo, "riquadri.linee")

    def test_filtro_linee_fermata(self):
        testo = scheda().replace('[[fermata]]\ncodice = "2441"', '[[fermata]]\ncodice = "2441"\nlinee = ["72"]')
        self.assertEqual(carica_luogo(testo, "a.md", G).fermate[0].linee, ("72",))

    def test_filtro_linea_che_non_passa_li(self):
        testo = scheda().replace('[[fermata]]\ncodice = "2441"', '[[fermata]]\ncodice = "2441"\nlinee = ["VE1"]')
        with self.assertRaises(SchedaError) as e:
            carica_luogo(testo, "a.md", G)
        self.assertEqual(e.exception.campo, "fermata[1].linee")

    def test_campo_mancante(self):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(scheda(risposta=None), "a.md", G)
        self.assertEqual(e.exception.campo, "risposta")

    def test_categoria_sconosciuta(self):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(scheda(categoria='"pizzerie"'), "a.md", G)
        self.assertIn("stadi-e-arene", str(e.exception))

    def test_zona_sconosciuta(self):
        with self.assertRaises(SchedaError):
            carica_luogo(scheda(zona='"marte"'), "a.md", G)

    def test_fermata_inesistente_nei_passi(self):
        testo = scheda().replace("{fermata:2441}", "{fermata:9999}")
        with self.assertRaises(SchedaError) as e:
            carica_luogo(testo, "a.md", G)
        self.assertEqual(e.exception.campo, "partenza[1].passi")

    def test_slug_non_valido(self):
        with self.assertRaises(SchedaError):
            carica_luogo(scheda(), "Allianz Stadium.md", G)

    def test_tipo_sbagliato(self):
        with self.assertRaises(SchedaError):
            carica_luogo(scheda().replace('tipo = "luogo"', 'tipo = "evento"'), "a.md", G)

    def test_campo_sconosciuto(self):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(scheda(sponsor='"x"'), "a.md", G)
        self.assertIn("sponsor", str(e.exception))

class ControlliCompleti(unittest.TestCase):
    def test_segnaposto_sbagliato_in_una_risposta_frequente(self):
        testo = scheda().replace('r = "Circa 40 minuti."', 'r = "Vai al {fermata:9999}."')
        with self.assertRaises(SchedaError) as e:
            carica_luogo(testo, "a.md", G)
        self.assertEqual(e.exception.campo, "domanda[1].r")

    def test_segnaposto_sbagliato_nel_corpo(self):
        testo = scheda() + "\nTesto con la linea {99}.\n"
        with self.assertRaises(SchedaError) as e:
            carica_luogo(testo, "a.md", G)
        self.assertEqual(e.exception.campo, "corpo")

    def test_chiave_sconosciuta_in_fermata(self):
        testo = scheda().replace('codice = "2441"', 'codice = "2441"\nsconosciuto = "x"')
        with self.assertRaises(SchedaError) as e:
            carica_luogo(testo, "a.md", G)
        self.assertEqual(e.exception.campo, "fermata[1]")
        self.assertIn("sconosciuto", str(e.exception))

    def test_passi_stringa_invece_di_lista(self):
        testo = scheda().replace('passi = ["Bus {72} fino a {fermata:2441}."]', 'passi = "Bus {72}"')
        with self.assertRaises(SchedaError) as e:
            carica_luogo(testo, "a.md", G)
        self.assertEqual(e.exception.campo, "partenza[1].passi")

    def test_partenza_non_tabella(self):
        blocco = '[[partenza]]\nda = "Da Porta Susa"\ntempo = "circa 40 minuti"\npassi = ["Bus {72} fino a {fermata:2441}."]'
        testo = scheda().replace(blocco, 'partenza = ["x"]')
        self.assertNotIn("[[partenza]]", testo)
        with self.assertRaises(SchedaError) as e:
            carica_luogo(testo, "a.md", G)
        self.assertEqual(e.exception.campo, "partenza")

    def test_og_image_formato(self):
        for brutto in ('"../x.jpg"', '"X.jpg"', '"og.gif"', '"og"'):
            with self.assertRaises(SchedaError, msg=brutto) as e:
                carica_luogo(scheda(og_image=brutto), "a.md", G)
            self.assertEqual(e.exception.campo, "og_image")

    def test_consiglio_fermata_inesistente(self):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(scheda(consiglio='{fermate = ["9999"]}'), "a.md", G)
        self.assertEqual(e.exception.campo, "consiglio.fermate")
        self.assertIn("9999", str(e.exception))

    def test_consiglio_linea_inesistente(self):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(scheda(consiglio='{linee = ["72", "999"]}'), "a.md", G)
        self.assertEqual(e.exception.campo, "consiglio.linee")
        self.assertIn("999", str(e.exception))

    def test_consiglio_valori_esistenti(self):
        l = carica_luogo(scheda(consiglio='{fermate = ["2441"], linee = ["72"]}'), "a.md", G)
        self.assertEqual(l.consiglio["linee"], ["72"])

    def test_consiglio_non_tabella(self):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(scheda(consiglio='"x"'), "a.md", G)
        self.assertEqual(e.exception.campo, "consiglio")

    def test_titolo_con_segnaposto_sbagliato(self):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(scheda(titolo='"Vai da {99}"'), "a.md", G)
        self.assertEqual(e.exception.campo, "titolo")


def con_partenza(*righe: str) -> str:
    """La scheda di prova con la [[partenza]] sostituita da queste righe TOML."""
    vecchia = '[[partenza]]\nda = "Da Porta Susa"\ntempo = "circa 40 minuti"\npassi = ["Bus {72} fino a {fermata:2441}."]'
    testo = scheda()
    assert vecchia in testo
    return testo.replace(vecchia, "\n".join(righe))

STRUTTURATA = (
    '[[partenza]]', 'da = "Da Porta Nuova"', 'minuti = "45–50"',
    '[[partenza.tratta]]', 'modo = "bus"', 'linee = ["52"]', 'sali = "40"', 'scendi = "1765"', 'fermate = 9',
    '[[partenza.tratta]]', 'modo = "bus"', 'linee = ["72"]', 'scendi = "2441"',
    '[[partenza.tratta]]', 'modo = "piedi"', 'minuti = 5', 'fino = "allo stadio"',
)

class Tratte(unittest.TestCase):
    def test_partenza_strutturata(self):
        l = carica_luogo(con_partenza(*STRUTTURATA), "a.md", G)
        p = l.partenze[0]
        self.assertEqual(p.minuti, "45–50")
        self.assertIsNone(p.tempo)
        self.assertEqual(p.passi, [])
        self.assertEqual([t.modo for t in p.tratte], ["bus", "bus", "piedi"])
        self.assertEqual(p.tratte[0].linee, ("52",))
        self.assertEqual(p.tratte[0].fermate, 9)
        self.assertIsNone(p.tratte[1].sali)
        self.assertEqual(p.tratte[2].fino, "allo stadio")

    def test_titolo_composto(self):
        l = carica_luogo(con_partenza(*STRUTTURATA), "a.md", G)
        self.assertEqual(l.partenze[0].titolo_mostrato, "Bus 52, poi 72")

    def test_titolo_una_tratta(self):
        righe = ('[[partenza]]', 'da = "Da Porta Susa"', 'minuti = "40"',
                 '[[partenza.tratta]]', 'modo = "piedi"', 'minuti = 5', 'scendi = "1197"',
                 '[[partenza.tratta]]', 'modo = "bus"', 'linee = ["72"]', 'sali = "1197"', 'scendi = "2441"')
        p = carica_luogo(con_partenza(*righe), "a.md", G).partenze[0]
        self.assertEqual(p.titolo_mostrato, "Bus 72, senza cambi")

    def test_titolo_modo_diverso(self):
        from motore.luogo import Tratta, titolo_partenza
        self.assertEqual(titolo_partenza([Tratta("bus", ("11",), None, "1"), Tratta("tram", ("9",), None, "2")]),
                         "Bus 11, poi tram 9")
        self.assertEqual(titolo_partenza([Tratta("piedi", minuti=5, fino="al museo")]), "A piedi")

    def test_titolo_scritto_vince(self):
        righe = STRUTTURATA[:3] + ('titolo = "Prendi il 52, poi il 72"',) + STRUTTURATA[3:]
        self.assertEqual(carica_luogo(con_partenza(*righe), "a.md", G).partenze[0].titolo_mostrato, "Prendi il 52, poi il 72")

    def test_senza_tratte_resta_il_testo(self):
        p = carica_luogo(scheda(), "a.md", G).partenze[0]
        self.assertEqual(p.tratte, [])
        self.assertIsNone(p.titolo_mostrato)
        self.assertEqual(p.tempo, "circa 40 minuti")

    def errore(self, *righe):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(con_partenza(*righe), "a.md", G)
        return e.exception

    def test_linea_che_non_ferma_a_sali(self):
        e = self.errore('[[partenza]]', 'da = "X"', 'minuti = "10"',
                        '[[partenza.tratta]]', 'modo = "bus"', 'linee = ["72"]', 'sali = "40"', 'scendi = "2441"')
        self.assertEqual(e.campo, "partenza[1].tratta[1].sali")
        self.assertIn("nessuna delle linee", str(e))

    def test_linea_che_non_ferma_a_scendi(self):
        e = self.errore('[[partenza]]', 'da = "X"', 'minuti = "10"',
                        '[[partenza.tratta]]', 'modo = "bus"', 'linee = ["52"]', 'scendi = "2441"')
        self.assertEqual(e.campo, "partenza[1].tratta[1].scendi")

    def test_modo_sconosciuto(self):
        e = self.errore('[[partenza]]', 'da = "X"', 'minuti = "10"',
                        '[[partenza.tratta]]', 'modo = "funivia"', 'linee = ["72"]', 'scendi = "2441"')
        self.assertEqual(e.campo, "partenza[1].tratta[1].modo")

    def test_piedi_con_linee(self):
        e = self.errore('[[partenza]]', 'da = "X"', 'minuti = "10"',
                        '[[partenza.tratta]]', 'modo = "piedi"', 'linee = ["72"]', 'minuti = 5', 'fino = "allo stadio"')
        self.assertEqual(e.campo, "partenza[1].tratta[1].linee")

    def test_piedi_senza_meta(self):
        e = self.errore('[[partenza]]', 'da = "X"', 'minuti = "10"',
                        '[[partenza.tratta]]', 'modo = "piedi"', 'minuti = 5')
        self.assertEqual(e.campo, "partenza[1].tratta[1]")

    def test_fermate_fuori_intervallo(self):
        for n in ("0", "61", '"9"'):
            e = self.errore('[[partenza]]', 'da = "X"', 'minuti = "10"',
                            '[[partenza.tratta]]', 'modo = "bus"', 'linee = ["72"]', 'scendi = "2441"', f'fermate = {n}')
            self.assertEqual(e.campo, "partenza[1].tratta[1].fermate")

    def test_minuti_obbligatori_con_le_tratte(self):
        e = self.errore('[[partenza]]', 'da = "X"',
                        '[[partenza.tratta]]', 'modo = "bus"', 'linee = ["72"]', 'scendi = "2441"')
        self.assertEqual(e.campo, "partenza[1].minuti")

    def test_minuti_con_trattino_corto_rifiutati(self):
        e = self.errore('[[partenza]]', 'da = "X"', 'minuti = "45-50"',
                        '[[partenza.tratta]]', 'modo = "bus"', 'linee = ["72"]', 'scendi = "2441"')
        self.assertEqual(e.campo, "partenza[1].minuti")

    def test_linea_invito_dall_ultima_tratta_con_mezzo(self):
        self.assertEqual(carica_luogo(con_partenza(*STRUTTURATA), "a.md", G).linea_invito, "72")

    def test_cta_linea_vince_sulle_tratte(self):
        testo = con_partenza(*STRUTTURATA).replace('tipo = "luogo"', 'tipo = "luogo"\ncta_linea = ""')
        self.assertIsNone(carica_luogo(testo, "a.md", G).linea_invito)


class RitornoPerTest(unittest.TestCase):
    def test_ritorno_per(self):
        testo = scheda().replace("[riquadri]", '[[ritorno_per]]\nper = "Porta Susa"\ncome = "Bus {72} dalla fermata {fermata:2441}."\n[riquadri]')
        l = carica_luogo(testo, "a.md", G)
        self.assertEqual(l.ritorno_per[0].per, "Porta Susa")
        self.assertIn("{72}", l.ritorno_per[0].come)

    def test_ritorno_vuoto_con_ritorno_per(self):
        testo = scheda(ritorno='""').replace("[riquadri]", '[[ritorno_per]]\nper = "Porta Susa"\ncome = "Bus {72}."\n[riquadri]')
        self.assertEqual(carica_luogo(testo, "a.md", G).ritorno, "")

    def test_ritorno_vuoto_senza_ritorno_per(self):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(scheda(ritorno='""'), "a.md", G)
        self.assertEqual(e.exception.campo, "ritorno")

    def test_ritorno_per_assente(self):
        self.assertEqual(carica_luogo(scheda(), "a.md", G).ritorno_per, [])

    def test_ritorno_per_con_segnaposto_sbagliato(self):
        testo = scheda().replace("[riquadri]", '[[ritorno_per]]\nper = "Porta Susa"\ncome = "Dalla {fermata:99999}."\n[riquadri]')
        with self.assertRaises(SchedaError) as e:
            carica_luogo(testo, "a.md", G)
        self.assertEqual(e.exception.campo, "ritorno_per[1].come")


# Passaggi al giorno (dati/passaggi.json): il 52 passa da Treviso solo 4 volte, il 72 tante.
G_PASSAGGI = Gtfs.da_righe([
    {"c": "1197", "n": "Porta Susa Cap", "l": ["72"], "d": {"72": "Venaria Reale"}},
    {"c": "2441", "n": "Stadio", "l": ["72"], "d": {"72": "Venaria Reale"}},
    {"c": "1765", "n": "Treviso", "l": ["52", "72"], "d": {"52": "Venaria", "72": "Venaria Reale"}},
    {"c": "40", "n": "Porta Nuova", "l": ["52"], "d": {"52": "Venaria"}},
], passaggi={"2441": {"72": 80}, "1765": {"52": 4, "72": 80}, "40": {"52": 3}})


def con_fermata(blocco: str) -> str:
    return scheda().replace('[[domanda]]', blocco + '\n[[domanda]]', 1)


class FermateConLineeRare(unittest.TestCase):
    def test_linea_rara_scritta_nella_scheda_e_un_errore(self):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(con_fermata('[[fermata]]\ncodice = "1765"\nlinee = ["52", "72"]'), "a.md", G_PASSAGGI)
        self.assertEqual(e.exception.campo, "fermata[2].linee")
        self.assertIn("la linea 52 passa da qui solo 4 volte al giorno", str(e.exception))

    def test_senza_linee_la_pagina_mostra_solo_quelle_frequenti(self):
        l = carica_luogo(con_fermata('[[fermata]]\ncodice = "1765"'), "a.md", G_PASSAGGI)
        self.assertEqual(l.fermate[1].linee, ("72",))
        self.assertIsNone(l.fermate[0].linee)

    def test_fermata_con_sole_linee_rare_e_un_errore(self):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(con_fermata('[[fermata]]\ncodice = "40"'), "a.md", G_PASSAGGI)
        self.assertEqual(e.exception.campo, "fermata[2]")
        self.assertIn("togli la fermata", str(e.exception))

    def test_fermata_senza_dati_sui_passaggi_resta_com_e(self):
        l = carica_luogo(con_fermata('[[fermata]]\ncodice = "1197"'), "a.md", G_PASSAGGI)
        self.assertIsNone(l.fermate[1].linee)

    def test_poche_corse_dichiarate_restano(self):
        l = carica_luogo(con_fermata('[[fermata]]\ncodice = "40"\npoche_corse = true'), "a.md", G_PASSAGGI)
        self.assertIsNone(l.fermate[1].linee)

    def test_poche_corse_deve_essere_vero(self):
        with self.assertRaises(SchedaError) as e:
            carica_luogo(con_fermata('[[fermata]]\ncodice = "40"\npoche_corse = false'), "a.md", G_PASSAGGI)
        self.assertEqual(e.exception.campo, "fermata[2].poche_corse")
