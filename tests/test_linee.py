"""Test di motore/linee.py: le pagine /linee/<linea>/ e l'indice /linee/."""
import unittest

from motore import fermate as F
from motore import linee as L

DATI = {"linee": [
    {"n": "4", "id": "4U", "t": "tram", "nome": "via delle Querce – strada del Drosso",
     "dir": [{"verso": "Strada del Drosso", "f": ["1", "2", "3"]}, {"verso": "Falchera", "f": ["3", "2", "1"]}]},
    {"n": "58/", "id": "58BU", "t": "bus", "nome": "corso Romania – via Bertola", "dir": [{"verso": "Bertola", "f": ["2", "9"]}]},
    {"n": "M1", "id": "METROU", "t": "metro", "nome": "metropolitana, stazione Fermi (Collegno) – stazione Bengasi",
     "dir": [{"verso": "Bengasi", "f": ["8", "9"]}]},
    {"n": "4", "id": "4X", "t": "tram", "nome": "doppione", "dir": []},
], "nomi": {"1": "Falchera Cap", "2": "Porta Nuova", "3": "Drosso", "8": "Fermi", "9": "Bengasi"}}
NOMI = {**DATI["nomi"], "2": "Porta Nuova <stazione>"}


class TestLinee(unittest.TestCase):
    def setUp(self):
        self.linee = L.carica(DATI)

    def test_slug_leggibili(self):
        self.assertEqual([L.slug(x) for x in ("4", "58/", "13+", "16 CD", "STAR 1")], ["4", "58-barrato", "13-piu", "16-cd", "star-1"])

    def test_carica_scarta_i_doppioni(self):
        self.assertEqual([l.slug for l in self.linee], ["4", "58-barrato", "m1"])
        self.assertEqual(L.pagine_per_nome(self.linee)["58/"], "/linee/58-barrato/")

    def test_pagina_linea_con_due_direzioni_e_cambi(self):
        quattro = self.linee[0]
        html = L.pagina_linea(quattro, NOMI, {"2": ("4", "15", "58/")}, {"1", "2"})
        self.assertIn("<title>Linea 4 GTT: percorso e fermate, arrivi in tempo reale – arrivaTO</title>", html)
        self.assertIn("da Falchera Cap a Strada del Drosso", html)
        self.assertIn('<h2 id="dir0">Verso Strada del Drosso</h2>', html)
        self.assertIn('<h2 id="dir1">Verso Falchera</h2>', html)
        self.assertIn('<a href="/fermate/1/"><b>Falchera Cap</b>', html)
        self.assertIn("<span><b>Drosso</b>", html)  # la fermata 3 non ha una pagina: niente link
        self.assertIn("Porta Nuova &lt;stazione&gt;", html)
        self.assertIn('<span class="line">15</span><span class="line">58/</span>', html)
        self.assertNotIn('<span class="line">4</span>', html)  # la linea stessa non è un cambio
        self.assertIn("Quando passa il prossimo 4?", html)
        self.assertIn('<link rel="canonical" href="https://arriva-to.it/linee/4/">', html)
        self.assertNotIn('class="crumbs"', html)

    def test_metro_e_una_direzione(self):
        html = L.pagina_linea(self.linee[2], NOMI, {}, set())
        self.assertIn("<h1>Metro M1</h1>", html)
        self.assertIn("Il percorso della metro M1 GTT a Torino", html)
        self.assertEqual(html.count("<ol class=\"linea-fermate\">"), 1)

    def test_direzioni_con_lo_stesso_cartello(self):
        l = L.Linea("1C", "1c", "bus", "", (L.Direzione("Chieri", ("1", "3")), L.Direzione("Chieri", ("3", "1"))))
        self.assertEqual(L.mete(l, NOMI), ["Drosso", "Falchera"])
        giro = L.Linea("16 CD", "16-cd", "tram", "", (L.Direzione("Circolare", ("1", "2")), L.Direzione("Circolare", ("3", "2"))))
        self.assertEqual(L.mete(giro, NOMI), ["Porta Nuova <stazione> (da Falchera Cap)", "Porta Nuova <stazione> (da Drosso)"])

    def test_indice_per_tipo(self):
        html = L.pagina_indice(self.linee, NOMI)
        self.assertLess(html.index('<h2 id="metro">Metro</h2>'), html.index('<h2 id="tram">Tram</h2>'))
        self.assertLess(html.index('<h2 id="tram">Tram</h2>'), html.index('<h2 id="bus">Bus urbani e suburbani</h2>'))
        self.assertNotIn('id="extra"', html)  # nessuna extraurbana: niente sezione vuota
        self.assertIn('<a href="/linee/58-barrato/"><span class="line">58/</span> <span class="linea-nome">Corso Romania – via Bertola</span></a>', html)

    def test_le_fermate_portano_alle_linee(self):
        f = F.pubblicabili([{"c": "2", "n": "Porta Nuova", "a": 45.06, "o": 7.67, "l": ["4", "99"], "d": {}}])[0]
        html = F.pagina_fermata(f, [], L.pagine_per_nome(self.linee))
        self.assertIn('<a class="line" href="/linee/4/" aria-label="Linea 4, percorso e fermate">4</a>', html)
        self.assertIn('<span class="line">99</span>', html)  # senza pagina resta testo


if __name__ == "__main__":
    unittest.main()
