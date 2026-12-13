"""Test di scripts/linee_da_gtfs.py: dal GTFS ai percorsi principali delle linee."""
import importlib.util
import unittest
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("linee_da_gtfs", RADICE / "scripts" / "linee_da_gtfs.py")
lg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lg)

ROUTES = [
    {"route_id": "4U", "agency_id": "U", "route_short_name": "4", "route_long_name": "via delle Querce - strada del Drosso", "route_type": "0"},
    {"route_id": "1432E", "agency_id": "E", "route_short_name": "1432", "route_long_name": "None - Alpignano (Linea di Gronda)", "route_type": "3"},
    {"route_id": "7U", "agency_id": "T", "route_short_name": "7", "route_long_name": "circolare Tram Storici", "route_type": "0"},
]
NOMI = {"1": "Falchera Cap", "2": "Porta Nuova", "3": "Drosso Cap", "4": "Lingotto", "9": "Alpignano"}


def corsa(tid, rid, d, head):
    return {"trip_id": tid, "route_id": rid, "direction_id": d, "trip_headsign": head}


class TestPercorsi(unittest.TestCase):
    def test_vince_la_sequenza_piu_frequente_con_la_sua_meta(self):
        trips = [corsa("a", "4U", "0", "STRADA DEL DROSSO"), corsa("b", "4U", "0", "STRADA DEL DROSSO"),
                 corsa("c", "4U", "0", "LINGOTTO, VIA NIZZA"), corsa("d", "4U", "1", "FALCHERA")]
        seq = {"a": ["1", "2", "3"], "b": ["1", "2", "3"], "c": ["1", "2", "4"], "d": ["3", "2", "1"]}
        dati = lg.riassumi(ROUTES, trips, seq, NOMI)
        quattro = dati["linee"][0]
        self.assertEqual((quattro["n"], quattro["t"], quattro["nome"]), ("4", "tram", "via delle Querce – strada del Drosso"))
        self.assertEqual(quattro["dir"], [{"verso": "Strada del Drosso", "f": ["1", "2", "3"]},
                                          {"verso": "Falchera", "f": ["3", "2", "1"]}])
        self.assertEqual(dati["nomi"], {"1": "Falchera Cap", "2": "Porta Nuova", "3": "Drosso Cap"})

    def test_cartello_che_non_e_un_posto_usa_l_ultima_fermata_senza_cap(self):
        self.assertEqual(lg.meta("LINEA 4 ROSSO", "Falchera Cap"), "Falchera")
        self.assertEqual(lg.meta("SAN SALVARIO, CORSO D'AZEGLIO", "x"), "San Salvario")

    def test_solo_urbane_ed_extraurbane_e_nome_senza_none(self):
        trips = [corsa("x", "1432E", "0", "ALPIGNANO"), corsa("y", "7U", "0", "CASTELLO")]
        dati = lg.riassumi(ROUTES, trips, {"x": ["2", "9"], "y": ["2", "4"]}, NOMI)
        self.assertEqual([(l["n"], l["t"], l["nome"]) for l in dati["linee"]], [("1432", "extra", "Alpignano (Linea di Gronda)")])
        self.assertEqual(len(dati["linee"][0]["dir"]), 1)  # una sola direzione, come le circolari

    def test_parita_scelta_stabile(self):
        self.assertEqual(lg.principale([(("1", "2"), "A"), (("1", "2", "3"), "B")]), (("1", "2", "3"), "B"))
        self.assertIsNone(lg.principale([(("1",), "A")]))


if __name__ == "__main__":
    unittest.main()
