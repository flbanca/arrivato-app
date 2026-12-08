import json
import re
import unittest
from dataclasses import replace
from motore.archivio import (TITOLI_CATEGORIA, TITOLI_ZONA, categorie_usate, indice_ricerca, pagina_archivio,
                             pagina_categoria, pagina_zona, zone_usate)
from motore.elenchi import CATEGORIE, ZONE
from datetime import date, datetime
from zoneinfo import ZoneInfo
from tests.test_pagine import L, G, jsonld
from tests.test_eventi_pagine import CONCERTO, CORTEO, GENNAIO, PRIMA, TUTTI, VILLAGGIO

M = replace(L, slug="museo-egizio", nome="Museo Egizio", h1="Come arrivare al Museo Egizio con i mezzi",
            categoria="musei", zona="centro")

class Archivio(unittest.TestCase):
    def test_link_locali_solo_se_elenco_non_vuoto(self):
        from tests.test_locale import L0
        from motore.tempo import ROME
        adesso = datetime(2026, 12, 7, 9, 0, tzinfo=ROME)
        # Il piè di pagina ha sempre il link: si guarda solo la parte prima del <footer>.
        h = pagina_archivio([L], G, [], adesso, [L0]).split("<footer")[0]
        self.assertIn('<p class="altre-sezioni">Cerchi un locale? <a href="/locali/">Locali del mese</a>, con le fermate vicine.</p>', h)
        self.assertNotIn("Concerti, partite e feste", h)  # nessun evento: niente riga degli eventi
        agosto = replace(L0, mese=(2026, 8))
        senza = pagina_archivio([L], G, [], adesso, [agosto]).split("<footer")[0]
        self.assertNotIn('href="/locali/"', senza)
        self.assertNotIn("altre-sezioni", senza)
        self.assertNotIn("scorciatoie", senza)

    def test_altre_sezioni_con_eventi_e_locali(self):
        from tests.test_locale import L0
        from motore.tempo import ROME
        h = pagina_archivio([L], G, TUTTI, datetime(2026, 12, 7, 9, 0, tzinfo=ROME), [L0]).split("<footer")[0]
        self.assertIn('Concerti, partite e feste: <a href="/eventi/">Eventi a Torino</a>.', h)
        self.assertLess(h.index("Concerti, partite e feste"), h.index("Cerchi un locale?"))
        self.assertLess(h.index('class="per-zona"'), h.index('class="altre-sezioni"'))

    def test_archivio(self):
        h = pagina_archivio([L, M], G)
        self.assertIn('<link rel="canonical" href="https://arriva-to.it/come-arrivare/">', h)
        self.assertIn('<label class="sr" for="q">Cerca un posto, un evento o una linea</label>', h)
        self.assertIn('placeholder="Mole, Allianz, linea 67…"', h)
        self.assertIn('href="/come-arrivare/musei/"', h)
        self.assertIn('data-categoria="stadi-e-arene"', h)
        self.assertIn('aria-live="polite"', h)
        self.assertIn('<script src="/come-arrivare/cerca.js" defer></script>', h)
        self.assertNotIn("eventi-slider.js", h)  # senza eventi niente slider

    def test_cover_dell_indice(self):
        h = pagina_archivio([L, M], G)
        self.assertRegex(h, r'<main class="guide-main">\s*<div class="cover cover-indice">')
        cover = re.search(r'<div class="cover cover-indice">(.*?)</form>', h, re.S).group(1)
        self.assertIn("<h1>Come arrivare con i mezzi a Torino</h1>", cover)
        self.assertIn('<p class="sottotitolo">Per ogni posto: che linea prendere, da dove e quanto ci metti.</p>', cover)
        self.assertIn('<form class="search"', cover)
        self.assertIn("Cerca</button>", cover)
        self.assertNotIn('class="lede"', h)

    def test_invito_finale_senza_linea(self):
        h = pagina_archivio([L, M], G)
        self.assertIn("<h2>Una volta alla fermata, ci pensa l'app.</h2>", h)

    def test_archivio_form_nascosto_e_tutto_corrente(self):
        h = pagina_archivio([L, M], G)
        self.assertRegex(h, r'<form class="search"[^>]* hidden>')
        self.assertIn('<a class="pill" href="/come-arrivare/" data-categoria="" aria-current="page">', h)
        self.assertIn('href="/come-arrivare/zona/centro/"', h)
        self.assertIn('<details class="per-zona"><summary>Cerca per zona</summary><ul class="zone-links">', h)
        self.assertNotIn('<section class="per-zona"', h)
        self.assertNotIn('<nav class="scorciatoie"', h)

    def test_sezione_posti(self):
        h = pagina_archivio([L, M], G)
        sez = re.search(r'<section class="posti" aria-labelledby="posti-h">(.*?)</section>', h, re.S).group(1)
        for prima, dopo in (('<h2 id="posti-h">I posti</h2>', '<nav class="filters"'), ('<nav class="filters"', '<p class="count" aria-live="polite"></p>'),
                            ('<p class="count"', '<ul class="posti-lista">'), ('<ul class="posti-lista">', '<p class="vuoto" hidden>'),
                            ('<p class="vuoto" hidden>', '<details class="per-zona">')):
            self.assertLess(sez.index(prima), sez.index(dopo))
        self.assertIn("Nessun posto con questo nome. Prova con una linea, come 67, o con una zona, come Lingotto.</p>", sez)
        self.assertNotIn("card-text", h)
        self.assertNotIn("card-ic", h)
        self.assertNotIn("card-tag", h)

    def test_posto_con_partenza_a_tratte(self):
        from motore.luogo import Partenza, Tratta
        p = Partenza("Da Porta Nuova", None, [], None, "45–50", None,
                     [Tratta("bus", ("52",), "40", "1765"), Tratta("bus", ("72",), "1765", "2441")])
        h = pagina_archivio([replace(L, partenze=[p])], G)
        li = re.search(r'<li class="posto".*?</li>', h, re.S).group(0)
        self.assertIn('<h3><a href="/come-arrivare/allianz-stadium.html">Allianz Stadium</a></h3>', li)
        self.assertIn('<p class="zona">', li)
        self.assertIn('<p class="partenza"><span class="da">Da Porta Nuova</span><span class="da-breve" aria-hidden="true">P. Nuova</span>'
                      '<span class="linee"><span class="sr">Linee: </span><span class="line">52</span> <span class="line">72</span></span>'
                      '<span class="min">45–50 <span>min</span></span></p>', li)

    def test_posto_senza_partenza_a_tratte(self):
        h = pagina_archivio([replace(L, partenze=[])], G)
        li = re.search(r'<li class="posto".*?</li>', h, re.S).group(0)
        self.assertIn('<p class="partenza"><span class="linee"><span class="sr">Linee: </span><span class="line">72</span>', li)
        for assente in ('class="da"', "da-breve", 'class="min"'):
            self.assertNotIn(assente, li)

    def test_card_cerca_senza_accenti(self):
        h = pagina_archivio([replace(L, nome="Città Università")], G)
        cerca = re.search(r'data-cerca="([^"]*)"', h).group(1)
        self.assertIn("citta universita", cerca)
        self.assertIn("72", cerca)
        self.assertEqual(cerca, cerca.lower())

    def test_card_data_linee_per_cifre_intere(self):
        h = pagina_archivio([L], G)
        linee = re.search(r'data-linee="([^"]*)"', h).group(1)
        self.assertIn("72", linee.split())
        self.assertEqual(linee, linee.lower())

    def test_questa_settimana(self):
        h = pagina_archivio([L, M], G, TUTTI, PRIMA)
        sezione = re.search(r'<section class="settimana" aria-labelledby="settimana-h">(.*?)</section>', h, re.S).group(1)
        self.assertIn('<div class="slider-testa">', sezione)
        self.assertIn('<h2 id="settimana-h">Questa settimana</h2>', sezione)
        self.assertIn('<a class="tutti" href="/eventi/">Tutti gli eventi</a>', sezione)
        self.assertIn('<div class="frecce" hidden>', sezione)
        self.assertRegex(sezione, r'<button type="button" class="freccia" data-verso="-1" aria-label="Evento precedente" aria-controls="agenda">')
        self.assertRegex(sezione, r'<button type="button" class="freccia" data-verso="1" aria-label="Evento successivo" aria-controls="agenda">')
        self.assertIn('<ul class="agenda" id="agenda" tabindex="0" aria-label="Eventi di questa settimana">', sezione)
        self.assertLess(sezione.index("Villaggio di prova"), sezione.index("Concerto di prova"))
        self.assertIn('<li><a class="riga" href="/eventi/concerto-di-prova-2026.html">', sezione)
        self.assertIn('<span class="quando"><time datetime="2026-12-15">15 dic</time> <span class="sotto">Martedì</span></span>', sezione)
        self.assertIn('<span class="cosa"><strong>Concerto di prova</strong><span class="dove">Allianz Stadium</span></span>', sezione)
        self.assertIn('<span class="linee"><span class="sr">Linee: </span><span class="line">72</span>', sezione)
        self.assertNotIn("Corteo di prova", sezione)
        self.assertNotIn("Concerto di gennaio", sezione)
        self.assertNotIn("card-evento", sezione)
        self.assertIn("eventi-slider.js", h)
        # La fascia viene prima della settimana, la settimana prima dei posti.
        self.assertLess(h.index('class="cover cover-indice"'), h.index('class="settimana"'))
        self.assertLess(h.index('class="settimana"'), h.index('class="posti"'))

    def test_eventi_fuori_dalla_ricerca(self):
        # cerca.js filtra li.posto: le righe dell'agenda non devono esserlo.
        h = pagina_archivio([L, M], G, TUTTI, PRIMA)
        sezione = re.search(r'<section class="settimana".*?</section>', h, re.S).group(0)
        self.assertNotIn('class="posto"', sezione)
        self.assertEqual(h.count('<li class="posto"'), 2)

    def test_settimana_vuota(self):
        tardi = datetime(2027, 2, 1, 9, 0, tzinfo=ZoneInfo("Europe/Rome"))
        h = pagina_archivio([L, M], G, TUTTI, tardi)
        self.assertNotIn("Questa settimana", h)
        self.assertNotIn('href="/eventi/"', h)

    def test_settimana_vuota_con_prossimi(self):
        presto = datetime(2026, 11, 1, 9, 0, tzinfo=ZoneInfo("Europe/Rome"))
        h = pagina_archivio([L, M], G, [CONCERTO, GENNAIO], presto)
        self.assertNotIn("Questa settimana", h)
        self.assertNotIn("eventi-slider.js", h)
        self.assertIn('<p class="altre-sezioni">Concerti, partite e feste: <a href="/eventi/">Eventi a Torino</a>.</p>', h)

    def test_archivio_senza_eventi_invariato(self):
        self.assertEqual(pagina_archivio([L, M], G, (), None), pagina_archivio([L, M], G))
        h = pagina_archivio([L, M], G, TUTTI, PRIMA)
        self.assertIn(jsonld(pagina_archivio([L, M], G), "BreadcrumbList"), [jsonld(h, "BreadcrumbList")])
        self.assertIn("<title>Come arrivare con i mezzi GTT a Torino", h)

    def test_categoria(self):
        h = pagina_categoria("musei", [L, M], G)
        self.assertIn('href="https://arriva-to.it/come-arrivare/musei/"', h)
        self.assertIn("museo-egizio.html", h)
        self.assertNotIn("allianz-stadium.html", h)
        self.assertIn("<title>Come arrivare ai musei di Torino con i mezzi – arrivaTO</title>", h)
        self.assertIn("<h1>Come arrivare ai musei di Torino con i mezzi</h1>", h)
        self.assertIn('content="Linee, fermate e tempi per arrivare con bus, tram e metro GTT a: Museo Egizio."', h)
        self.assertIn("og-index.jpg", h)
        voci = jsonld(h, "BreadcrumbList")["itemListElement"]
        self.assertEqual([v["name"] for v in voci], ["arrivaTO", "Come arrivare", "Musei"])
        self.assertEqual(voci[2]["item"], "https://arriva-to.it/come-arrivare/musei/")
        self.assertNotIn("cerca.js", h)
        self.assertRegex(h, r'<div class="cover cover-indice">\s*<nav class="crumbs"')
        self.assertIn('<h2 id="posti-h" class="sr">I posti</h2>', h)
        self.assertIn('<p class="count">1 posto</p>', h)
        self.assertNotIn("per-zona", h)
        self.assertNotIn("<script", h.split("</head>")[1])

    def test_zona(self):
        h = pagina_zona("centro", [L, M], G)
        self.assertIn('https://arriva-to.it/come-arrivare/zona/centro/', h)
        self.assertIn("museo-egizio.html", h)
        self.assertNotIn("allianz-stadium.html", h)
        self.assertIn("<title>Come arrivare con i mezzi in zona Centro e Crocetta, Torino – arrivaTO</title>", h)
        self.assertIn('<div class="cover cover-indice">', h)
        self.assertIn('<p class="count">1 posto</p>', h)
        self.assertEqual(pagina_zona("centro", [L, M, replace(M, slug="x", nome="X")], G).count('<li class="posto"'), 2)
        self.assertIn('<p class="count">2 posti</p>', pagina_zona("centro", [L, M, replace(M, slug="x", nome="X")], G))

    def test_titoli_per_ogni_chiave(self):
        self.assertEqual(set(TITOLI_CATEGORIA), set(CATEGORIE))
        self.assertEqual(set(TITOLI_ZONA), set(ZONE))
        for t in [*TITOLI_CATEGORIA.values(), *TITOLI_ZONA.values()]:
            self.assertTrue(t.startswith("Come arrivare ") and t.endswith(" – arrivaTO"), t)
        self.assertEqual(TITOLI_ZONA["fuori-torino"], "Come arrivare fuori Torino con i mezzi GTT – arrivaTO")

    def test_usate(self):
        self.assertEqual(categorie_usate([L, M]), ["stadi-e-arene", "musei"])
        self.assertEqual(zone_usate([L, M]), ["centro", "nord-ovest"])

    def test_indice(self):
        i = indice_ricerca([L, M], G)
        self.assertEqual([x["slug"] for x in i], ["allianz-stadium", "museo-egizio"])
        self.assertIn("72", i[0]["linee"])
        self.assertIn("VE1", i[0]["linee"])
        self.assertEqual(i[0]["url"], "/come-arrivare/allianz-stadium.html")
        self.assertEqual(i[0]["categoria_nome"], "Stadi e arene")
        self.assertEqual(i[0]["risposta"], "Bus 72 da Porta Susa Cap (1197).")
        json.dumps(i)

from motore.archivio import RigaAgenda, PrimaPartenza, da_breve, prima_partenza, righe_settimana
from motore.luogo import Partenza, Tratta
from tests.test_eventi_pagine import evento
R = ZoneInfo("Europe/Rome")

def _serata(giorno: int, mese: int = 12, anno: int = 2026, nome: str = "Cantante di prova all'{luogo}, {g} dicembre 2026"):
    # Stesso nome breve, stesso luogo, date diverse: come i concerti di Cremonini all'Inalpi Arena.
    # Il file di un evento deve finire con l'anno: lo slug «senza anno» si imposta dopo il caricamento.
    ev = evento(f"cantante-di-prova-{giorno:02d}-{mese:02d}-{anno}", nome=f'"{nome.format(luogo=L.nome, g=giorno)}"',
                inizio=f"{anno}-{mese:02d}-{giorno:02d}T21:00:00", fine=f"{anno}-{mese:02d}-{giorno:02d}T23:30:00")
    return replace(ev, slug=f"cantante-di-prova-{giorno:02d}-{mese:02d}")

class Agenda(unittest.TestCase):
    def test_serate_dello_stesso_artista_in_una_riga(self):
        adesso = datetime(2026, 12, 8, 10, 0, tzinfo=R)
        righe = righe_settimana([_serata(9), _serata(10), _serata(12)], adesso)
        self.assertEqual(len(righe), 1)
        r = righe[0]
        self.assertEqual(r.quando, "9, 10, 12 dic")
        self.assertEqual(r.sotto, "3 date")
        self.assertEqual(r.titolo, "Cantante di prova")
        self.assertEqual(r.url, "/eventi/cantante-di-prova-09-12.html")

    def test_link_alla_prima_data_non_passata(self):
        adesso = datetime(2026, 12, 10, 8, 0, tzinfo=R)  # la sera del 9 è passata
        r = righe_settimana([_serata(9), _serata(10), _serata(12)], adesso)[0]
        self.assertEqual(r.quando, "10, 12 dic")
        self.assertEqual(r.url, "/eventi/cantante-di-prova-10-12.html")

    def test_date_a_cavallo_del_mese(self):
        adesso = datetime(2026, 12, 28, 10, 0, tzinfo=R)
        r = righe_settimana([_serata(30), _serata(2, 1, 2027)], adesso)[0]
        self.assertEqual(r.quando, "30 dic, 2 gen")

    def test_una_data_sola(self):
        r = righe_settimana([_serata(12)], datetime(2026, 12, 8, 10, 0, tzinfo=R))[0]
        self.assertEqual((r.quando, r.sotto), ("12 dic", "Sabato"))
        self.assertEqual(r.data_iso, "2026-12-12")

    def test_evento_lungo_in_corso(self):
        r = [x for x in righe_settimana(TUTTI, PRIMA) if x.titolo == "Villaggio di prova"][0]
        self.assertEqual((r.quando, r.sotto), ("Fino al 6 gen", "In corso"))
        self.assertEqual(r.data_iso, "2027-01-06")

    def test_evento_lungo_che_deve_iniziare(self):
        adesso = datetime(2026, 12, 1, 10, 0, tzinfo=R)
        r = [x for x in righe_settimana(TUTTI, adesso) if x.titolo == "Villaggio di prova"][0]
        self.assertEqual((r.quando, r.sotto), ("5 dic – 6 gen", "Da sabato"))

    def test_ordine_e_fuso(self):
        # Ordine per prima data; le date in Europe/Rome anche se il Mac di CI è su un altro fuso.
        righe = righe_settimana(TUTTI, PRIMA)
        self.assertEqual([x.titolo for x in righe][:2], ["Villaggio di prova", nome_breve_concerto()])

    def test_linee_come_card_evento(self):
        from motore.eventi_pagine import linee_evento
        r = [x for x in righe_settimana(TUTTI, PRIMA) if x.titolo == "Villaggio di prova"][0]
        self.assertEqual(list(r.linee), linee_evento(VILLAGGIO))

def nome_breve_concerto():
    from motore.pagine import nome_breve
    return nome_breve(CONCERTO)

class PrimaPartenzaPosto(unittest.TestCase):
    def test_partenza_solo_a_piedi(self):
        from motore.archivio import _posto
        a_piedi = Partenza("Da Porta Nuova", None, [], None, "10", None, [Tratta("piedi", minuti=10, fino="al museo")])
        h = _posto(replace(L, partenze=[a_piedi]), G)
        self.assertIn('<span class="linee a-piedi">a piedi</span><span class="min">10 <span>min</span></span>', h)

    def test_prima_partenza_con_tratte(self):
        p0 = Partenza("Dal centro (piazza Castello)", "circa 35 minuti", ["Bus {72}."], None)  # a testo: saltata
        p1 = Partenza("Da Porta Nuova", None, [], None, "45–50", None,
                      [Tratta("bus", ("52",), "40", "1765"), Tratta("bus", ("72", "72/"), "1765", "2441"),
                       Tratta("piedi", minuti=5, fino="allo stadio"), Tratta("bus", ("72",), "2441", "2442")])
        pp = prima_partenza(replace(L, partenze=[p0, p1]))
        self.assertEqual(pp, PrimaPartenza("Da Porta Nuova", "P. Nuova", ("52", "72", "72/"), "45–50"))

    def test_senza_tratte_le_linee_dei_riquadri(self):
        pp = prima_partenza(replace(L, partenze=[Partenza("In treno", "circa 20 minuti", ["Treno SFM A."], None)]))
        self.assertEqual(pp, PrimaPartenza(None, None, tuple(L.riquadri.linee), None))

    def test_da_breve(self):
        self.assertEqual(da_breve("Da Porta Nuova"), "P. Nuova")
        self.assertEqual(da_breve("Da Porta Susa"), "P. Susa")
        self.assertEqual(da_breve("Dal centro (piazza Castello)"), "Centro")
        self.assertEqual(da_breve("Dalla stazione"), "Stazione")


if __name__ == "__main__":
    unittest.main()
