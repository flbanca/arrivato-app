import json
import re
import unittest
from datetime import date
from motore.gtfs import Gtfs
from motore.luogo import Luogo, Partenza, FermataVicina, Domanda, Riquadri, Tratta, RitornoPer
from motore.pagine import (pagina_luogo, fermate_righe, html_risposta, html_risposte, html_ritorno, html_fermate, gruppi_fermate,
                           html_laterale_luogo, testo_tratta, NOTA_RISPOSTE)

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
        self.assertIn('<link rel="canonical" href="https://arriva-to.it/come-arrivare/allianz-stadium.html">', self.html)
        self.assertIn("<title>Come arrivare all'Allianz Stadium – arrivaTO</title>", self.html)
        self.assertIn('content="https://arriva-to.it/come-arrivare/og-allianz-stadium.jpg"', self.html)

    def test_jsonld(self):
        self.assertEqual(jsonld(self.html, "BreadcrumbList")["itemListElement"][2]["name"], "Allianz Stadium")
        faq = jsonld(self.html, "FAQPage")
        self.assertEqual(faq["mainEntity"][0]["acceptedAnswer"]["text"], "Circa 40 minuti con il 72.")

    def test_corpo(self):
        self.assertIn('Controllato il <time datetime="2026-11-27">27 novembre 2026</time></h2>', self.html)
        self.assertIn('<p class="fermate-linee">Linee <span class="line">72</span>.', self.html)
        self.assertIn("arrivaTO è un'app non ufficiale", self.html)
        self.assertIn("Dati GTT S.p.A. · Muoversi a Torino – 5T", self.html)
        self.assertNotIn("{72}", self.html)

    def test_righe_fermate_raggruppa_per_direzione(self):
        self.assertEqual(fermate_righe(L, G), [("Stadio", "2442",
            '<span class="line">72</span> <span class="line">72/</span> verso Porta Susa, <span class="line">VE1</span> verso Pozzo Strada')])

    def test_riquadri_e_copertina(self):
        h = pagina_luogo(L, G)
        self.assertIn('<div class="cover cat-stadi-e-arene">', h)
        self.assertIn('<header class="cover-testa">', h)
        self.assertIn('<h3>Da Porta Susa</h3><p class="tempo">circa 40 minuti</p>', h)

    def test_etichetta_categoria_e_zona(self):
        h = pagina_luogo(L, G)
        self.assertIn('<a href="/come-arrivare/stadi-e-arene/">Stadi e arene</a>', h)
        self.assertIn('<a class="sep" href="/come-arrivare/zona/nord-ovest/"><span>Vallette, Madonna di Campagna e Borgo Vittoria</span></a>', h)

    def test_linea_del_tempo_con_icone(self):
        h = pagina_luogo(L, G)
        self.assertIn('<ol class="timeline">', h)
        self.assertIn('<li><svg class="ic"', h)

    def test_prossimi_eventi_qui(self):
        from tests.test_eventi_pagine import CONCERTO, DOPO, PRIMA
        h = pagina_luogo(L, G, [CONCERTO], PRIMA)
        sezione = re.search(r'<section class="card prossimi-eventi"[^>]*>(.*?)</section>', h, re.S).group(1)
        self.assertIn("<h2", sezione)
        self.assertIn("Prossimi eventi qui</h2>", sezione)
        self.assertIn('href="/eventi/concerto-di-prova-2026.html"', sezione)
        self.assertIn('aria-label="Concerto di prova, martedì 15 dicembre 2026, 21:00–23:30"', sezione)
        self.assertLess(h.index('class="risposte"'), h.index('class="card prossimi-eventi"'))
        self.assertLess(h.index('class="card prossimi-eventi"'), h.index('class="dettagli"'))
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
        self.assertIn('<p class="fermate-linee">', h)
        self.assertNotIn('<table', h)

    def test_tourist_attraction(self):
        j = jsonld(pagina_luogo(L, G), "TouristAttraction")
        self.assertEqual(j["name"], "Allianz Stadium")
        self.assertEqual(j["geo"]["latitude"], 45.1)
        self.assertEqual(j["address"], "Corso Scirea 50")
        self.assertEqual(j["url"], "https://arriva-to.it/come-arrivare/allianz-stadium.html")

    def test_cta_con_linea(self):
        self.assertIn("Quando passa il prossimo 72?", pagina_luogo(L, G))

    def test_cta_linea_vuota_senza_linea(self):
        from dataclasses import replace
        html = pagina_luogo(replace(L, cta_linea=""), G)
        self.assertNotIn("Quando passa il prossimo", html)
        self.assertIn("Una volta alla fermata, ci pensa l'app.", html)

    def test_cta_linea_scelta(self):
        from dataclasses import replace
        l = replace(L, riquadri=Riquadri(["72", "72/"], "2442", "a", "b"), cta_linea="72/")
        self.assertIn("Quando passa il prossimo 72/?", pagina_luogo(l, G))

    def test_ordine_delle_sezioni(self):
        h = self.html
        posizioni = [h.index(x) for x in ('<div class="cover', 'class="risposte"', '<div class="dettagli">',
                                           '<section class="ritorno">', '<section class="fermate">',
                                           '<aside class="col-laterale"', 'class="card faq"', 'class="invito')]
        self.assertEqual(posizioni, sorted(posizioni))

    def test_risposte_nella_fascia(self):
        fascia = self.html[self.html.index('<div class="cover'):self.html.index('<div class="dettagli">')]
        self.assertIn('<article class="risposta">', fascia)
        self.assertIn(NOTA_RISPOSTE, fascia)

    def test_sottotitolo_zona_e_indirizzo(self):
        from motore.elenchi import ZONE
        self.assertIn(f'<p class="sottotitolo">{ZONE["nord-ovest"]} · Corso Scirea 50</p>', self.html)

    def test_niente_riquadri_in_breve(self):
        self.assertNotIn('class="facts"', self.html)
        self.assertNotIn('class="answer"', self.html)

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

G2 = Gtfs.da_righe([
    {"c": "40", "n": "Porta Nuova", "l": ["52"], "d": {"52": "Venaria"}},
    {"c": "1765", "n": "Treviso", "l": ["52", "72"], "d": {"52": "Venaria", "72": "Venaria Reale"}},
    {"c": "2441", "n": "Stadio", "l": ["72", "VE1"], "d": {"72": "Venaria Reale", "VE1": "Venaria Reale"}},
    {"c": "2442", "n": "Stadio", "l": ["72"], "d": {"72": "Porta Susa"}},
    {"c": "2703", "n": "Stadio Nord", "l": ["159"], "d": {"159": "Pianezza"}},
])
PARTENZA = Partenza("Da Porta Nuova", None, [], "In alternativa: tram {72}.", "45–50", None, [
    Tratta("bus", ("52",), "40", "1765", 9),
    Tratta("bus", ("72",), None, "2441"),
    Tratta("piedi", minuti=5, fino="allo stadio"),
])

class PezziNuovi(unittest.TestCase):
    def test_testo_tratta_con_mezzo(self):
        html = testo_tratta(PARTENZA.tratte[0], G2)
        self.assertIn('<span class="line">52</span>', html)
        self.assertIn("direzione Venaria, da <strong>Porta Nuova</strong> (40) a <strong>Treviso</strong> (1765), 9 fermate", html)

    def test_testo_tratta_senza_sali(self):
        self.assertIn("direzione Venaria Reale, fino a <strong>Stadio</strong> (2441)", testo_tratta(PARTENZA.tratte[1], G2))

    def test_testo_tratta_con_direzione(self):
        html = testo_tratta(PARTENZA.tratte[0], G2)
        self.assertIn('<span class="line">52</span> direzione Venaria, da <strong>Porta Nuova</strong> (40)', html)

    def test_direzione_da_scendi_senza_sali(self):
        self.assertIn("direzione Venaria Reale, fino a <strong>Stadio</strong> (2441)", testo_tratta(PARTENZA.tratte[1], G2))

    def test_senza_direzione_nel_gtfs(self):
        g = Gtfs.da_righe([{"c": "1", "n": "A", "l": ["5"], "d": {}}, {"c": "2", "n": "B", "l": ["5"], "d": {}}])
        self.assertIn('<span class="line">5</span> da <strong>A</strong> (1)', testo_tratta(Tratta("bus", ("5",), "1", "2"), g))

    def test_metro_senza_direzione_doppia(self):
        # Le fermate della metro hanno un solo codice per i due sensi: il GTFS dà «Metro Bengasi / Metro Fermi».
        g = Gtfs.da_righe([{"c": "3492", "n": "Porta Nuova", "l": ["M1S"], "d": {"M1S": "Metro Bengasi / Metro Fermi"}},
                           {"c": "3500", "n": "Lingotto", "l": ["M1S"], "d": {"M1S": "Metro Bengasi / Metro Fermi"}}])
        html = testo_tratta(Tratta("metro", ("M1S",), "3492", "3500"), g)
        self.assertNotIn("direzione", html)
        self.assertIn("da <strong>Porta Nuova</strong> (3492) a <strong>Lingotto</strong> (3500)", html)

    def test_ritorno_senza_testo(self):
        from dataclasses import replace
        l = replace(L, ritorno="", ritorno_per=[RitornoPer("Porta Susa", "Bus {72}.")])
        self.assertNotIn("ritorno-nota", html_ritorno(l, G))

    def test_testo_tratta_una_fermata(self):
        self.assertIn(", una fermata", testo_tratta(Tratta("bus", ("52",), "40", "1765", 1), G2))

    def test_testo_tratta_a_piedi(self):
        self.assertEqual(testo_tratta(PARTENZA.tratte[2], G2).split("</svg>")[-1], "5 min fino allo stadio")
        self.assertIn("5 min fino a <strong>Treviso</strong> (1765)", testo_tratta(Tratta("piedi", scendi="1765", minuti=5), G2))

    def test_risposta(self):
        html = html_risposta(PARTENZA, G2)
        self.assertIn('<h3>Da Porta Nuova</h3>', html)
        self.assertIn('<p class="minuti">45–50 <span>min</span></p>', html)
        self.assertIn('<p class="titolo-percorso">Bus 52, poi 72</p>', html)
        self.assertEqual(html.count('<li class="tratta'), 3)
        self.assertIn('<li class="tratta piedi">', html)
        self.assertIn('<span class="punto" aria-hidden="true"></span>', html)
        self.assertIn('<p class="alt">', html)

    def test_risposta_senza_tratte(self):
        html = html_risposta(L.partenze[0], G)
        self.assertIn('<p class="tempo">circa 40 minuti</p>', html)
        self.assertIn('<ol class="timeline">', html)
        self.assertNotIn("titolo-percorso", html)

    def test_risposte_con_nota(self):
        html = html_risposte(L, G, NOTA_RISPOSTE)
        self.assertIn('<h2 id="risposte-h" class="sr">Da dove parti</h2>', html)
        self.assertIn(f'<p class="nota">{NOTA_RISPOSTE}</p>', html)

    def test_ritorno_a_due_colonne(self):
        from dataclasses import replace
        l = replace(L, ritorno_per=[RitornoPer("Porta Susa", "Bus {72} dalla fermata {fermata:1197}.")])
        html = html_ritorno(l, G)
        self.assertIn("<dt>Per Porta Susa</dt>", html)
        self.assertIn('<dl class="ritorno-lista">', html)
        self.assertIn('class="ritorno-nota"', html)

    def test_ritorno_solo_testo(self):
        html = html_ritorno(L, G)
        self.assertNotIn("<dl", html)
        self.assertIn("<h2>Il ritorno</h2>", html)
        self.assertNotIn('class="card', html)

    def test_gruppi_per_nome(self):
        from dataclasses import replace
        l = replace(L, fermate=[FermataVicina("2441", None), FermataVicina("2703", None), FermataVicina("2442", None)])
        gruppi = gruppi_fermate(l, G2)
        self.assertEqual([nome for nome, _ in gruppi], ["Stadio", "Stadio Nord"])
        self.assertEqual([c for c, _ in gruppi[0][1]], ["2441", "2442"])

    def test_fermate_in_fisarmonica(self):
        from dataclasses import replace
        l = replace(L, fermate=[FermataVicina("2441", None), FermataVicina("2442", None), FermataVicina("2703", None)],
                    riquadri=Riquadri(["72", "VE1", "159"], "2441", "a", "b"))
        html = html_fermate(l, G2)
        self.assertEqual(html.count("<details>"), 2)
        self.assertIn("<summary><strong>Stadio</strong> <span class=\"nota\">· 2 fermate</span></summary>", html)
        self.assertIn("<summary><strong>Stadio Nord</strong> <span class=\"nota\">· fermata 2703</span></summary>", html)
        self.assertIn('<li data-codice="2442">', html)
        self.assertIn('<p class="fermate-linee">Linee <span class="line">72</span> <span class="line">VE1</span> <span class="line">159</span>.', html)

    def test_laterale_luogo(self):
        from dataclasses import replace
        html = html_laterale_luogo(replace(L, in_questi_giorni="Lavori in corso."), G)
        self.assertIn("<h2>In questi giorni</h2>", html)
        self.assertIn('<h2>Controllato il <time datetime="2026-11-27">27 novembre 2026</time></h2>', html)
        self.assertNotIn("Che cos'è", html)
        self.assertIn("<h2>Che cos'è</h2>", html_laterale_luogo(replace(L, corpo="Un museo."), G))
