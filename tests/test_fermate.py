import unittest
from datetime import date

from motore import fermate as F
from motore.indici import sitemap

RIGHE = [
    {"c": "985", "n": "66 Martiri", "h": "V. Spanna / P.66 Martiri Grugliasco", "a": 45.06363, "o": 7.57717,
     "l": ["17", "38S"], "d": {"17": "Ospedali", "38S": "Barocchio"}},
    {"c": "986", "n": "66 Martiri", "h": "P. 66 Martiri Grugliasco", "a": 45.06306, "o": 7.57683,
     "l": ["17", "38S"], "d": {"17": "Rivoli", "38S": "Collegno"}},
    {"c": "376", "n": "Politecnico", "h": "C. Duca degli Abruzzi", "a": 45.0625, "o": 7.6625, "l": ["10"], "d": {"10": "Ospedali"}},
    {"c": "9999", "n": "Senza linee", "h": "", "a": 45.06, "o": 7.66, "l": [], "d": {}},
    {"c": "M1X", "n": "Codice strano", "h": "", "a": 45.06, "o": 7.66, "l": ["M1"], "d": {}},
    {"c": "376", "n": "Doppione", "h": "", "a": 45.0, "o": 7.0, "l": ["4"], "d": {}},
    {"c": "12", "n": "Èrba", "h": "", "a": None, "o": None, "l": ["4"], "d": {"4": "Falchera"}},
    {"c": "13", "n": "4 Novembre", "h": "", "a": 45.2, "o": 7.9, "l": ["4"], "d": {}},
]


class TestFermate(unittest.TestCase):
    def setUp(self):
        self.pf = F.pubblicabili(RIGHE)

    def test_solo_fermate_con_linee_e_numero_valido_una_volta(self):
        self.assertEqual([f.codice for f in self.pf], ["12", "13", "376", "985", "986"])
        self.assertEqual(next(f for f in self.pf if f.codice == "376").nome, "Politecnico")

    def test_vicine_entro_400_metri_per_distanza(self):
        v = F.vicine_tutte(self.pf)
        self.assertEqual([(g.codice, m) for g, m in v["986"]], [("985", 50)])
        self.assertEqual(v["376"], [])
        self.assertEqual(v["12"], [])  # senza coordinate

    def test_le_vicine_con_la_griglia_sono_quelle_del_calcolo_completo(self):
        righe = [{"c": str(100 + i), "n": f"F{i}", "a": 45.06 + (i % 7) * 0.0011, "o": 7.66 + (i // 7) * 0.0013, "l": ["1"]}
                 for i in range(49)]
        pf = F.pubblicabili(righe)
        v = F.vicine_tutte(pf)
        for f in pf:
            tutte = sorted(((F.distanza_m((f.lat, f.lon), (g.lat, g.lon)), len(g.codice), g.codice) for g in pf
                            if g.codice != f.codice and F.distanza_m((f.lat, f.lon), (g.lat, g.lon)) <= 400))[:6]
            self.assertEqual([g.codice for g, _ in v[f.codice]], [c for _, _, c in tutte])

    def test_verso_distingue_i_due_lati(self):
        per = {f.codice: f for f in self.pf}
        self.assertEqual(F.verso(per["985"]), "verso Ospedali e Barocchio")
        self.assertEqual(F.verso(per["986"]), "verso Rivoli e Collegno")
        self.assertEqual(F.verso(per["13"]), "")

    def test_lettere(self):
        self.assertEqual(F.lettera("Èrba"), "e")
        self.assertEqual(F.lettera("4 Novembre"), "0-9")
        self.assertEqual(list(F.gruppi(self.pf)), ["e", "p", "0-9"])
        self.assertEqual([f.codice for f in F.gruppi(self.pf)["0-9"]], ["13", "985", "986"])

    def test_pagina_fermata(self):
        f = next(x for x in self.pf if x.codice == "986")
        p = F.pagina_fermata(f, F.vicine_tutte(self.pf)["986"])
        self.assertIn("<title>Fermata 986 66 Martiri: arrivi in tempo reale – arrivaTO</title>", p)
        self.assertIn('<link rel="canonical" href="https://arriva-to.it/fermate/986/">', p)
        self.assertIn('data-fermata="986"', p)
        self.assertIn('"@type": "BusStop"', p)
        self.assertIn('href="/fermate/985/"', p)
        self.assertIn("Numero 986 · P. 66 Martiri Grugliasco · verso Rivoli e Collegno", p)
        self.assertIn("App non ufficiale · Dati GTT S.p.A. · Muoversi a Torino – 5T", p)
        self.assertIn("le linee 17 e 38S", p)

    def test_pagina_senza_vicine_e_senza_mappa(self):
        f = next(x for x in self.pf if x.codice == "12")
        p = F.pagina_fermata(f, [])
        self.assertNotIn("Fermate vicine", p)
        self.assertNotIn("openstreetmap", p)
        self.assertIn("la linea 4", p)

    def test_indice_e_lettera(self):
        self.assertIn('href="/fermate/lettera/0-9/"', F.pagina_indice(self.pf))
        p = F.pagina_lettera("p", F.gruppi(self.pf)["p"], ["e", "p", "0-9"])
        self.assertIn('aria-current="page">P</a>', p)
        self.assertIn('href="/fermate/376/"', p)

    def test_sitemap_con_le_fermate(self):
        s = sitemap([], [], date(2026, 12, 13), (), None, [("fermate/376/", date(2026, 12, 13))])
        self.assertIn("<loc>https://arriva-to.it/fermate/376/</loc><lastmod>2026-12-13</lastmod>", s)


if __name__ == "__main__":
    unittest.main()
