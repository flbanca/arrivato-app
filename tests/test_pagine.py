import json
import re
import unittest
from datetime import date
from motore.gtfs import Gtfs
from motore.luogo import Luogo, Partenza, FermataVicina, Domanda, Riquadri
from motore.pagine import pagina_luogo, fermate_righe

G = Gtfs.da_righe([
    {"c": "1197", "n": "Porta Susa Cap", "l": ["72"], "d": {"72": "Venaria Reale"}},
    {"c": "2442", "n": "Stadio", "l": ["72", "72/", "VE1"], "d": {"72": "Porta Susa", "72/": "Porta Susa", "VE1": "Pozzo Strada"}},
])

L = Luogo(slug="allianz-stadium", nome="Allianz Stadium", titolo="Come arrivare all'Allianz Stadium – arrivaTO",
          h1="Come arrivare all'Allianz Stadium con i mezzi", descrizione="Descrizione.", categoria="stadi-e-arene",
          zona="nord-ovest", indirizzo="Corso Scirea 50", coordinate=(45.1, 7.6), risposta="Bus {72} da {fermata:1197}.",
          ultimo_controllo=date(2026, 11, 27), partenze=[Partenza("Da Porta Susa", "circa 40 minuti", ["Bus {72}."], None)],
          ritorno="Bus {72}.", fermate=[FermataVicina("2442", None, None)], titolo_fermate="Le fermate vicino allo stadio",
          in_questi_giorni=None, domande=[Domanda("Quanto ci vuole?", "Circa 40 minuti con il {72}.")], consiglio=None,
          og_image="og-allianz-stadium.jpg", og_alt="Alt.", riquadri=Riquadri(["72"], "2442", "circa 40 minuti", "45 minuti"), corpo="")

def jsonld(html, tipo):
    for blocco in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        d = json.loads(blocco)
        if d["@type"] == tipo:
            return d

class RigheFermate(unittest.TestCase):
    def test_righe_fermate_con_filtro(self):
        from dataclasses import replace
        l = replace(L, fermate=[FermataVicina("2442", None, ("VE1",))])
        self.assertEqual(fermate_righe(l, G), [("Stadio", "2442", '<span class="line">VE1</span> verso Pozzo Strada')])


class PaginaLuogo(unittest.TestCase):
    def setUp(self):
        self.html = pagina_luogo(L, G)

    def test_head(self):
        self.assertIn('<link rel="canonical" href="https://arrivato.flbanca.it/come-arrivare/allianz-stadium.html">', self.html)
        self.assertIn("<title>Come arrivare all'Allianz Stadium – arrivaTO</title>", self.html)
        self.assertIn('content="https://arrivato.flbanca.it/come-arrivare/og-allianz-stadium.jpg"', self.html)

    def test_jsonld(self):
        self.assertEqual(jsonld(self.html, "BreadcrumbList")["itemListElement"][2]["name"], "Allianz Stadium")
        faq = jsonld(self.html, "FAQPage")
        self.assertEqual(faq["mainEntity"][0]["acceptedAnswer"]["text"], "Circa 40 minuti con il 72.")

    def test_corpo(self):
        self.assertIn('<p class="answer">Bus <span class="line">72</span> da <strong>Porta Susa Cap</strong> (1197).</p>', self.html)
        self.assertIn('<time datetime="2026-11-27">27 novembre 2026</time>', self.html)
        self.assertIn("arrivaTO è un'app non ufficiale", self.html)
        self.assertIn("Dati GTT S.p.A. · Muoversi a Torino – 5T", self.html)
        self.assertNotIn("{72}", self.html)

    def test_righe_fermate_raggruppa_per_direzione(self):
        self.assertEqual(fermate_righe(L, G), [("Stadio", "2442",
            '<span class="line">72</span> <span class="line">72/</span> verso Porta Susa, <span class="line">VE1</span> verso Pozzo Strada')])

    def test_riquadri_e_copertina(self):
        h = pagina_luogo(L, G)
        self.assertIn('<header class="cover cat-stadi-e-arene">', h)
        self.assertIn('<section class="facts" aria-label="In breve">', h)
        self.assertIn('<span class="k">Da Porta Susa</span>', h)
        self.assertIn("circa 40 minuti", h)

    def test_etichetta_categoria_e_zona(self):
        h = pagina_luogo(L, G)
        self.assertIn('<a href="/come-arrivare/stadi-e-arene/">Stadi e arene</a>', h)
        self.assertIn('<a class="sep" href="/come-arrivare/zona/nord-ovest/"><span>Vallette, Madonna di Campagna e Borgo Vittoria</span></a>', h)

    def test_linea_del_tempo_con_icone(self):
        h = pagina_luogo(L, G)
        self.assertIn('<ol class="timeline">', h)
        self.assertIn('class="ic"', h)

    def test_prossimi_eventi_qui(self):
        from tests.test_eventi_pagine import CONCERTO, DOPO, PRIMA
        h = pagina_luogo(L, G, [CONCERTO], PRIMA)
        sezione = re.search(r'<section class="card prossimi-eventi"[^>]*>(.*?)</section>', h, re.S).group(1)
        self.assertIn("<h2", sezione)
        self.assertIn("Prossimi eventi qui</h2>", sezione)
        self.assertIn('href="/eventi/concerto-di-prova-2026.html"', sezione)
        self.assertIn('aria-label="Concerto di prova, martedì 15 dicembre 2026, 21:00–23:30"', sezione)
        self.assertLess(h.index('class="facts"'), h.index('class="card prossimi-eventi"'))
        self.assertLess(h.index('class="card prossimi-eventi"'), h.index('class="story"'))
        self.assertNotIn("prossimi-eventi", pagina_luogo(L, G, [CONCERTO], DOPO))

    def test_prossimi_eventi_una_card_per_artista(self):
        from tests.test_eventi_pagine import evento, PRIMA
        date = ("2026-12-11", "2026-12-12", "2026-12-14")
        serate = [evento(f"cesare-cremonini-allianz-stadium-{g[-2:]}-dicembre-2026",
                         nome=f'"Cesare Cremonini all\'Allianz Stadium, {int(g[-2:])} dicembre 2026"', inizio=g, fine=g)
                  for g in reversed(date)]
        altro = evento("anna-allianz-stadium-2026", nome='"Anna all\'Allianz Stadium, 13 dicembre 2026"',
                       inizio="2026-12-13", fine="2026-12-13", orari='"porte alle 19:00"')
        h = pagina_luogo(L, G, serate + [altro], PRIMA)
        sezione = re.search(r'<section class="card prossimi-eventi"[^>]*>(.*)</section>', h, re.S).group(1)
        card = re.findall(r'<li class="serie">(.*?)</ul>\n\s*</li>', sezione, re.S)
        self.assertEqual(len(card), 2)
        self.assertIn("<h3>Cesare Cremonini</h3>", card[0])
        self.assertIn("<h3>Anna</h3>", card[1])
        self.assertIn("Concerti · porte alle 19:00", card[1])
        link = re.findall(r'<a class="foglio" href="([^"]+)"', card[0])
        self.assertEqual(link, [f"/eventi/cesare-cremonini-allianz-stadium-{g[-2:]}-dicembre-2026.html" for g in date])
        self.assertIn('aria-label="Cesare Cremonini, venerdì 11 dicembre 2026"', card[0])
        self.assertIn('<span class="m">dic</span><span class="g">11</span><span class="w">ven</span>', card[0])
        self.assertNotIn("In corso", sezione)

    def test_prossimi_eventi_slider(self):
        from tests.test_eventi_pagine import CONCERTO, DOPO, PRIMA
        h = pagina_luogo(L, G, [CONCERTO], PRIMA)
        self.assertIn('<ul class="eventi-qui" id="eventi-qui">', h)
        self.assertIn('<div class="frecce" hidden>', h)
        self.assertIn('aria-label="Eventi precedenti" aria-controls="eventi-qui"', h)
        self.assertIn('aria-label="Eventi successivi" aria-controls="eventi-qui"', h)
        script = '<script src="/come-arrivare/eventi-slider.js" defer></script>'
        self.assertEqual(h.count(script), 1)
        self.assertLess(h.index("</footer>"), h.index(script))
        self.assertNotIn("eventi-slider.js", pagina_luogo(L, G, [CONCERTO], DOPO))
        self.assertNotIn("eventi-slider.js", pagina_luogo(L, G))

    def test_prossimi_eventi_in_corso(self):
        from tests.test_eventi_pagine import evento, PRIMA
        festa = evento("festa-2026", nome='"Festa d\'inverno"', inizio="2026-12-05", fine="2026-12-20")
        h = pagina_luogo(L, G, [festa], PRIMA)
        self.assertIn('<span class="ora">In corso</span>', h)
        self.assertIn(", in corso\"", h)

    def test_nome_breve(self):
        from tests.test_eventi_pagine import evento
        from motore.pagine import nome_breve
        casi = {"Cesare Cremonini all'Allianz Stadium, 9 dicembre 2026": "Cesare Cremonini",
                "Derby al Allianz Stadium": "Derby",
                "Juventus-Inter, 3 gennaio 2027": "Juventus-Inter",
                "Villaggio di Natale 2026": "Villaggio di Natale 2026",
                "Festa all'allianz stadium": "Festa all'allianz stadium",
                "All'Allianz Stadium, 9 dicembre 2026": "All'Allianz Stadium"}
        for nome, atteso in casi.items():
            ev = evento(nome=f'"{nome}"')
            self.assertEqual(nome_breve(ev), atteso, nome)

    def test_eventi_di_altri_luoghi_non_compaiono(self):
        from dataclasses import replace
        from tests.test_eventi_pagine import CONCERTO, PRIMA
        altrove = replace(CONCERTO, luogo=replace(L, slug="museo-egizio"))
        self.assertNotIn("prossimi-eventi", pagina_luogo(L, G, [altrove], PRIMA))

    def test_senza_eventi_guida_invariata(self):
        self.assertEqual(pagina_luogo(L, G, (), None), pagina_luogo(L, G))

    def test_icona_del_modo_dalla_prima_parola(self):
        from motore.pagine import modo_passo
        self.assertEqual(modo_passo("A piedi fino allo stadio"), "piedi")
        self.assertEqual(modo_passo("Bus {72} direzione Venaria"), "bus")
        self.assertEqual(modo_passo("Tram {10} direzione Mirafiori"), "tram")
        self.assertEqual(modo_passo("Metro {M1} da Porta Susa"), "metro")
        self.assertEqual(modo_passo("Treno della linea SFM A"), "treno")
        self.assertEqual(modo_passo("Il treno parte ogni 30 minuti"), "treno")
        self.assertIsNone(modo_passo("Scendi a Stadio"))
        self.assertIsNone(modo_passo("Busto Arsizio"))

    def test_fermate_come_righe(self):
        h = pagina_luogo(L, G)
        self.assertIn('<li data-codice="2442">', h)
        self.assertNotIn('<table', h)

    def test_tourist_attraction(self):
        j = jsonld(pagina_luogo(L, G), "TouristAttraction")
        self.assertEqual(j["name"], "Allianz Stadium")
        self.assertEqual(j["geo"]["latitude"], 45.1)
        self.assertEqual(j["address"], "Corso Scirea 50")
        self.assertEqual(j["url"], "https://arrivato.flbanca.it/come-arrivare/allianz-stadium.html")

    def test_cta_con_linea(self):
        self.assertIn("Quando passa il prossimo 72?", pagina_luogo(L, G))

    def test_cta_linea_vuota_senza_linea(self):
        from dataclasses import replace
        html = pagina_luogo(replace(L, cta_linea=""), G)
        self.assertNotIn("Quando passa il prossimo", html)
        self.assertIn("Con arrivaTO", html)

    def test_cta_linea_scelta(self):
        from dataclasses import replace
        l = replace(L, riquadri=Riquadri(["72", "72/"], "2442", "a", "b"), cta_linea="72/")
        self.assertIn("Quando passa il prossimo 72/?", pagina_luogo(l, G))

    def test_titoli_in_ordine(self):
        livelli = [int(x) for x in re.findall(r"<h([1-6])", pagina_luogo(L, G))]
        self.assertEqual(livelli[0], 1)
        for a, b in zip(livelli, livelli[1:]):
            self.assertLessEqual(b, a + 1)


class JsonLdSicuro(unittest.TestCase):
    def test_chiusura_script_nelle_risposte(self):
        from dataclasses import replace
        l = replace(L, domande=[Domanda("Domanda?", "Risposta </script><b>x</b>")])
        html = pagina_luogo(l, G)
        blocchi = re.findall(r'<script type="application/ld\+json">(.*?)\n  </script>', html, re.S)
        for b in blocchi:
            self.assertNotIn("</", b)
        faq = [json.loads(b) for b in blocchi if "FAQPage" in b][0]
        self.assertIn("</script>", faq["mainEntity"][0]["acceptedAnswer"]["text"])
