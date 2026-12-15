import unittest
from datetime import date
from pathlib import Path
from motore.errori import SchedaError
from motore.gtfs import Gtfs
from motore.posto import carica_posto

RADICE = Path(__file__).resolve().parent.parent

GP = Gtfs.da_righe([
    {"c": "501", "n": "Piazza di prova", "a": 45.001, "o": 7.6, "l": ["4", "15"], "d": {"4": "Falchera", "15": "Sassi"}},
    {"c": "502", "n": "Piazza di prova", "a": 45.0012, "o": 7.6, "l": ["4"], "d": {"4": "Lingotto"}},
    {"c": "503", "n": "Via lontana", "a": 45.0035, "o": 7.6, "l": ["56"], "d": {"56": "Grugliasco"}},
    {"c": "504", "n": "Troppo lontana", "a": 45.004, "o": 7.6, "l": ["11"], "d": {}},
])


def SCHEDA_POSTO(corpo="", **s):
    c = {"nome": '"Piazza di prova"', "indirizzo": '"Piazza di prova 1, Torino"', "coordinate": "[45.0, 7.6]",
         "fonte": '"https://www.openstreetmap.org/?mlat=45.0&mlon=7.6"', "ultimo_controllo": "2026-12-05"}
    c.update(s)
    righe = ['tipo = "posto"'] + [f"{k} = {v}" for k, v in c.items() if v is not None]
    return "+++\n" + "\n".join(righe) + "\n+++\n" + corpo


P = carica_posto(SCHEDA_POSTO(), "schede/posti/piazza-di-prova.md", GP)


class CaricaPosto(unittest.TestCase):
    def test_valido(self):
        self.assertEqual(P.slug, "piazza-di-prova")
        self.assertEqual(P.nome, "Piazza di prova")
        self.assertEqual(P.coordinate, (45.0, 7.6))
        self.assertEqual(P.ultimo_controllo, date(2026, 12, 5))
        self.assertEqual([f.codice for f in P.fermate], ["501", "502", "503"])
        self.assertTrue(all(f.nome_mostrato is None and f.linee is None for f in P.fermate))
        self.assertEqual(P.distanze, {"501": 100, "502": 150, "503": 400})
        self.assertEqual(P.linee, ["4", "15", "56"])
        self.assertEqual(P.linea_invito, "4")

    def errore(self, testo, file="schede/posti/piazza-di-prova.md"):
        with self.assertRaises(SchedaError) as e:
            carica_posto(testo, file, GP)
        return e.exception

    def test_nessuna_fermata(self):
        e = self.errore(SCHEDA_POSTO(coordinate="[44.0, 8.0]"))
        self.assertEqual(e.campo, "coordinate")
        self.assertIn("nessuna fermata GTT entro 400 m", e.messaggio)

    def test_coordinate_sbagliate(self):
        for valore in ('"45.0, 7.6"', "[45.0]", "[45.0, 7.6, 1.0]", '["45.0", "7.6"]', "[true, 7.6]"):
            self.assertEqual(self.errore(SCHEDA_POSTO(coordinate=valore)).campo, "coordinate", valore)

    def test_campi_obbligatori(self):
        for campo in ("nome", "indirizzo", "coordinate", "fonte", "ultimo_controllo"):
            self.assertEqual(self.errore(SCHEDA_POSTO(**{campo: None})).campo, campo, campo)

    def test_fonte_https(self):
        self.assertEqual(self.errore(SCHEDA_POSTO(fonte='"http://example.org"')).campo, "fonte")

    def test_etichette_semplici(self):
        self.assertEqual(self.errore(SCHEDA_POSTO(nome='"Piazza {4}"')).campo, "nome")
        self.assertEqual(self.errore(SCHEDA_POSTO(indirizzo='"Via **grande** 1"')).campo, "indirizzo")

    def test_corpo_vietato(self):
        self.assertEqual(self.errore(SCHEDA_POSTO(corpo="Un racconto.\n")).campo, "corpo")

    def test_campo_sconosciuto(self):
        self.assertIn("campi non previsti: zona", self.errore(SCHEDA_POSTO(zona='"centro"')).messaggio)

    def test_tipo_e_nome_file(self):
        self.assertEqual(self.errore(SCHEDA_POSTO().replace('tipo = "posto"', 'tipo = "luogo"')).campo, "tipo")
        self.errore(SCHEDA_POSTO(), "schede/posti/Piazza_Prova.md")

    def test_file_vero_piazza_castello(self):
        g = Gtfs.da_file(RADICE / "dati" / "fermate.json")
        p = carica_posto(SCHEDA_POSTO(coordinate="[45.0711, 7.6857]"), "schede/posti/piazza-castello.md", g)
        self.assertEqual([f.codice for f in p.fermate][:3], ["472", "471", "245"])
        self.assertEqual(p.distanze["472"], 100)


class FermateUtili(unittest.TestCase):
    def test_salta_le_fermate_che_non_portano_linee_nuove(self):
        g = Gtfs.da_righe([
            {"c": "1", "n": "A", "a": 45.001, "o": 7.6, "l": ["12"], "d": {"12": "Porta Nuova"}},
            {"c": "2", "n": "A", "a": 45.0011, "o": 7.6, "l": ["12"], "d": {"12": "Mirafiori"}},
            {"c": "3", "n": "B", "a": 45.002, "o": 7.6, "l": ["12"], "d": {"12": "Porta Nuova"}},
            {"c": "4", "n": "C", "a": 45.0025, "o": 7.6, "l": ["12", "15"], "d": {"12": "Porta Nuova", "15": "Lesna"}},
        ])
        p = carica_posto(SCHEDA_POSTO(), "schede/posti/piazza-di-prova.md", g)
        self.assertEqual([f.codice for f in p.fermate], ["1", "2", "4"])
        self.assertEqual(p.linee, ["12", "15"])

    def test_linee_rare_fuori_dal_riquadro(self):
        g = Gtfs.da_righe([
            {"c": "1", "n": "A", "a": 45.001, "o": 7.6, "l": ["94"], "d": {"94": "Centro"}},
            {"c": "2", "n": "B", "a": 45.002, "o": 7.6, "l": ["12", "94"], "d": {"12": "Porta Nuova", "94": "Mirafiori"}},
        ], {"1": {"94": 3}, "2": {"12": 57, "94": 2}})
        p = carica_posto(SCHEDA_POSTO(), "schede/posti/piazza-di-prova.md", g)
        self.assertEqual([(f.codice, f.linee) for f in p.fermate], [("2", ("12",))])
        self.assertEqual(p.linee, ["12"])

    def test_file_vero_ogr(self):
        g = Gtfs.da_file(RADICE / "dati" / "fermate.json")
        p = carica_posto(SCHEDA_POSTO(coordinate="[45.064943, 7.65835]"), "schede/posti/ogr-torino.md", g)
        self.assertNotIn("94", p.linee)
        self.assertEqual([f.codice for f in p.fermate][:2], ["3284", "3283"])
        self.assertIn("618", [f.codice for f in p.fermate])     # Ferrucci: 15, 16 CD, 33, 42
