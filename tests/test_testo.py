import unittest
from motore.gtfs import Gtfs
from motore.testo import in_linea, blocchi, testo_semplice
from motore.errori import SchedaError

G = Gtfs.da_righe([{"c": "1197", "n": "Porta Susa Cap", "l": ["72", "72/"], "d": {}}])

class Segnaposto(unittest.TestCase):
    def test_linea(self):
        self.assertEqual(in_linea("Bus {72} o {72/}", G), 'Bus <span class="line">72</span> o <span class="line">72/</span>')

    def test_linea_inesistente(self):
        with self.assertRaises(SchedaError) as e:
            in_linea("Bus {73}", G)
        self.assertIn("73", str(e.exception))

    def test_fermata(self):
        self.assertEqual(in_linea("al capolinea {fermata:1197}", G), "al capolinea <strong>Porta Susa Cap</strong> (1197)")

    def test_fermata_con_testo(self):
        self.assertEqual(in_linea("{fermata:1197|il capolinea}", G), "<strong>il capolinea</strong>")

    def test_fermata_inesistente(self):
        with self.assertRaises(SchedaError):
            in_linea("{fermata:9999}", G)

    def test_escape_e_grassetto_e_link(self):
        self.assertEqual(in_linea("a < b **c** [GTT](https://www.gtt.to.it)", G),
                         'a &lt; b <strong>c</strong> <a href="https://www.gtt.to.it" rel="nofollow noopener">GTT</a>')

    def test_fermata_etichetta_con_e_commerciale(self):
        self.assertEqual(in_linea("{fermata:1197|Tom & Jerry}", G), "<strong>Tom &amp; Jerry</strong>")

    def test_link_con_linea_nell_etichetta(self):
        self.assertEqual(in_linea("[GTT {72}](https://www.gtt.to.it/a_b?x=1&y=2)", G),
                         '<a href="https://www.gtt.to.it/a_b?x=1&amp;y=2" rel="nofollow noopener">GTT <span class="line">72</span></a>')

    def test_url_con_doppi_asterischi_resta_intatta(self):
        self.assertEqual(in_linea("[x](https://a.it/**b**)", G), '<a href="https://a.it/**b**" rel="nofollow noopener">x</a>')

    def test_url_con_segnaposto_non_viene_toccata(self):
        self.assertEqual(in_linea("[x](https://a.it/{72})", G), '<a href="https://a.it/{72}" rel="nofollow noopener">x</a>')

    def test_link_non_https(self):
        with self.assertRaises(SchedaError):
            in_linea("[x](javascript:alert(1))", G)

class Blocchi(unittest.TestCase):
    def test_paragrafi_elenco_nota(self):
        md = "Primo {72}.\n\n- uno\n- due\n\n> Attenzione."
        self.assertEqual(blocchi(md, G),
            '<p>Primo <span class="line">72</span>.</p>\n<ul>\n<li>uno</li>\n<li>due</li>\n</ul>\n<p class="note">Attenzione.</p>')

    def test_immagine(self):
        self.assertEqual(blocchi("![Grafica dei concerti](inalpi-dicembre-2026.jpg 540x675)", G),
            '<figure class="social">\n  <img src="inalpi-dicembre-2026.jpg" width="540" height="675" loading="lazy" alt="Grafica dei concerti">\n'
            '  <figcaption>Le novità della città anche su Instagram: <a href="https://www.instagram.com/arrivato.app/" rel="noopener">@arrivato.app</a></figcaption>\n</figure>')

    def test_testo_semplice(self):
        self.assertEqual(testo_semplice("Bus {72} da {fermata:1197} **ora**", G), "Bus 72 da Porta Susa Cap (1197) ora")
