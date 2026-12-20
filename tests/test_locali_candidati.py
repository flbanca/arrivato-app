import contextlib
import http.client
import io
import importlib.util
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("locali_candidati", RADICE / "scripts" / "locali_candidati.py")
ac = importlib.util.module_from_spec(_spec)
sys.modules["locali_candidati"] = ac  # serve alle dataclass del modulo
_spec.loader.exec_module(ac)

RSS = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Prova</title>
<item><title><![CDATA[A Torino apre un nuovo caffè in via Roma]]></title><link>https://example.org/a</link><pubDate>Fri, 04 Dec 2026 10:00:00 +0100</pubDate></item>
<item><title>Inaugurazione del ristorante Esempio</title><link>https://example.org/b</link><pubDate>Thu, 03 Dec 2026 10:00:00 +0100</pubDate></item>
<item><title>Truffa agli anziani</title><link>https://example.org/c</link><pubDate>Fri, 04 Dec 2026 10:00:00 +0100</pubDate></item>
<item><title>Il bar ha aperto a Milano</title><link>https://example.org/d</link><pubDate>Mon, 02 Nov 2026 10:00:00 +0100</pubDate></item>
<item><title>Quattro amiche decidono di aprirlo a Torino: un bistrot &amp;amp; altro</title><link>https://example.org/e</link></item>
</channel></rss>""".encode("utf-8")
ATOM = b"""<?xml version="1.0" encoding="utf-8"?><feed xmlns="http://www.w3.org/2005/Atom"><title>Prova</title>
<entry><title>Nuovo ristorante in Vanchiglia</title><link rel="alternate" href="https://example.org/f"/><updated>2026-12-04T09:00:00Z</updated></entry>
<entry><title>Notizia qualsiasi</title><link href="https://example.org/g"/><updated>2026-12-04T09:00:00Z</updated></entry>
</feed>"""
INDICE = b"""<?xml version="1.0" encoding="UTF-8"?><sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<sitemap><loc>https://example.org/post-sitemap.xml</loc></sitemap>
<sitemap><loc>https://example.org/evento-sitemap.xml</loc></sitemap>
</sitemapindex>"""
MAPPA = b"""<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<url><loc>https://example.org/ramo-d-oro-bistrot-culturale-torino/</loc><lastmod>2026-12-05T10:00:00+00:00</lastmod></url>
<url><loc>https://example.org/mariu-trattoria-gentile-roma/</loc><lastmod>2026-12-05T10:00:00+00:00</lastmod></url>
<url><loc>https://example.org/guida-ai-panettoni-torino/</loc><lastmod>2026-12-04T10:00:00+00:00</lastmod></url>
<url><loc>https://example.org/vecchio-articolo-torino/</loc><lastmod>2026-10-01T10:00:00+00:00</lastmod></url>
</urlset>"""
ADESSO = datetime(2026, 12, 7, 6, 0, tzinfo=timezone.utc)
METÀ_MESE = datetime(2026, 12, 14, 6, 0, tzinfo=timezone.utc)
PROVA = {"nome": "Prova", "feed": "https://example.org/rss"}


class Lettura(unittest.TestCase):
    def test_rss(self):
        voci = ac.leggi_feed(RSS)
        self.assertEqual(len(voci), 5)
        self.assertEqual(voci[0].titolo, "A Torino apre un nuovo caffè in via Roma")
        self.assertEqual(voci[4].titolo, "Quattro amiche decidono di aprirlo a Torino: un bistrot & altro")
        self.assertIsNone(voci[4].data)
        self.assertEqual(voci[0].data, datetime(2026, 12, 4, 9, 0, tzinfo=timezone.utc))

    def test_atom(self):
        voci = ac.leggi_feed(ATOM)
        self.assertEqual([v.link for v in voci], ["https://example.org/f", "https://example.org/g"])
        self.assertEqual(voci[0].data, datetime(2026, 12, 4, 9, 0, tzinfo=timezone.utc))

    def test_sitemap_indice_e_articoli(self):
        self.assertEqual(ac.leggi_sitemap(INDICE), (["https://example.org/post-sitemap.xml",
                                                     "https://example.org/evento-sitemap.xml"], []))
        _, voci = ac.leggi_sitemap(MAPPA)
        self.assertEqual(voci[0].titolo, "Ramo d oro bistrot culturale torino")
        self.assertEqual(voci[0].data, datetime(2026, 12, 5, 10, 0, tzinfo=timezone.utc))

    def test_sitemap_segue_solo_le_sottomappe_scelte(self):
        chiamate = []
        pagine = {"https://example.org/sitemap.xml": INDICE, "https://example.org/post-sitemap.xml": MAPPA}
        fonte = {"nome": "Le Strade", "sitemap": "https://example.org/sitemap.xml", "sottomappe": "post-sitemap"}
        voci = ac.voci_della_fonte(fonte, lambda u: chiamate.append(u) or pagine[u])
        self.assertEqual(chiamate, ["https://example.org/sitemap.xml", "https://example.org/post-sitemap.xml"])
        self.assertEqual(len(voci), 4)

    def test_normalizza(self):
        self.assertEqual(ac.normalizza("Caffè INAUGURA"), "caffe inaugura")


class Filtro(unittest.TestCase):
    def test_parole_finestra_e_senza_data(self):
        links = [v.link for v in ac.candidati(ac.leggi_feed(RSS), PROVA, ADESSO, set())]
        self.assertEqual(links, ["https://example.org/a", "https://example.org/b", "https://example.org/e"])
        self.assertEqual([v.link for v in ac.candidati(ac.leggi_feed(ATOM), PROVA, ADESSO, set())], ["https://example.org/f"])

    def test_solo_torino(self):
        fonte = dict(PROVA, solo_torino=True)
        self.assertEqual([v.link for v in ac.candidati(ac.leggi_feed(RSS), fonte, ADESSO, set())],
                         ["https://example.org/a", "https://example.org/e"])

    def test_visti_e_nome_fonte(self):
        trovati = ac.candidati(ac.leggi_feed(RSS), PROVA, ADESSO, {"https://example.org/a"})
        self.assertNotIn("https://example.org/a", [v.link for v in trovati])
        self.assertEqual({v.fonte for v in trovati}, {"Prova"})


class Parole(unittest.TestCase):
    def test_locali_di_cui_si_parla(self):
        titoli = ["Nuova trattoria a Torino", "Il cocktail bar di cui si parla", "Lavori in corso Francia"]
        voci = [ac.Voce(t, f"https://example.org/p{i}", None) for i, t in enumerate(titoli)]
        trovati = ac.candidati(voci, PROVA, ADESSO, set())
        self.assertEqual([v.titolo for v in trovati], titoli[:2])

    def test_fuori_tema_della_66(self):
        # Prima raccolta (issue #66): «apre» da solo pescava supermercati, ospedali, spettacoli e musei.
        titoli = ["Lidl apre a Caselle Torinese: 10 assunzioni, 120 posti auto e 1.400 metri quadri di superficie",
                  "Il Poli apre sui posti letto ma resta il nodo difesa",
                  "Bolle & Friends aprono il mese della danza",
                  "A Torino apre il museo dei biscotti e delle caramelle che hanno fatto la storia",
                  "Polizia locale, nuovi controlli in centro"]
        voci = [ac.Voce(t, f"https://example.org/n{i}", None) for i, t in enumerate(titoli)]
        self.assertEqual(ac.candidati(voci, PROVA, ADESSO, set()), [])

    def test_solo_cibo_senza_parola_del_locale(self):
        fonte = {"nome": "Le Strade", "sitemap": "https://example.org/sitemap.xml", "solo_torino": True, "solo_cibo": True}
        _, voci = ac.leggi_sitemap(MAPPA)
        self.assertEqual([v.link for v in ac.candidati(voci, fonte, ADESSO, set())],
                         ["https://example.org/ramo-d-oro-bistrot-culturale-torino/",
                          "https://example.org/guida-ai-panettoni-torino/"])
        senza = dict(fonte, solo_cibo=False)
        self.assertEqual([v.link for v in ac.candidati(voci, senza, ADESSO, set())],
                         ["https://example.org/ramo-d-oro-bistrot-culturale-torino/"])

    def test_cronaca_nei_locali_fuori(self):
        titoli = ["Rapina in un bar di via Nizza", "Incendio nella pizzeria di Barriera",
                  "Torino, il bar degli spari in via Pescatore non riaprirà più: il sindaco revoca la licenza",
                  "Baby Shot, revocata la licenza dopo la sparatoria: il bar non riaprirà",
                  "Estrae la pistola e spara tra i tavolini del bar, paura in piazza Massaua",
                  "Apre una vineria in Vanchiglia"]
        voci = [ac.Voce(t, f"https://example.org/c{i}", None) for i, t in enumerate(titoli)]
        self.assertEqual([v.titolo for v in ac.candidati(voci, PROVA, ADESSO, set())], titoli[-1:])


class Issue(unittest.TestCase):
    def test_titolo_e_testo(self):
        self.assertEqual(ac.titolo_issue(ADESSO), "Locali da valutare, settimana 50 del 2026")
        trovati = ac.candidati(ac.leggi_feed(RSS), PROVA, ADESSO, set())
        testo = ac.testo_issue(trovati, ["Rotta"])
        self.assertIn("- [ ] A Torino apre un nuovo caffè in via Roma (Prova, 04/12): https://example.org/a\n", testo)
        self.assertIn("(Prova, data non indicata): https://example.org/e", testo)
        self.assertIn("Fonti che non hanno risposto: Rotta.", testo)
        self.assertIn("almeno due voci", testo)
        self.assertNotIn("Le Strade", testo)

    def test_profili_da_guardare(self):
        testo = ac.testo_issue([], [], METÀ_MESE, ["lestradeditorino", "guidatorino"])
        self.assertIn("Profili da guardare su Instagram: @\u200blestradeditorino, @\u200bguidatorino.", testo)

    def test_promemoria_le_strade_a_inizio_mese(self):
        primo_lunedi = datetime(2027, 1, 4, 6, 0, tzinfo=timezone.utc)
        testo = ac.testo_issue([], [], primo_lunedi)
        self.assertIn("https://le-strade.com/torino/le-nuove-aperture-a-torino/", testo)
        self.assertNotIn("Le Strade", ac.testo_issue([], [], METÀ_MESE))


class Sicurezza(unittest.TestCase):
    def test_titolo_su_una_riga(self):
        rss = ("<rss><channel><item><title>Apre un bar\n- [ ] finto: https://evil.example</title>"
               "<link>https://example.org/z</link></item></channel></rss>").encode("utf-8")
        voci = ac.leggi_feed(rss)
        self.assertEqual(voci[0].titolo, "Apre un bar - [ ] finto: https://evil.example")
        testo = ac.testo_issue(ac.candidati(voci, PROVA, ADESSO, set()), [])
        self.assertEqual(sum(1 for r in testo.splitlines() if r.startswith("- [ ]")), 1)

    def test_menzioni_neutralizzate(self):
        voci = [ac.Voce("Apre il bar di @utente e @org/team", "https://example.org/m", None, "Prova")]
        testo = ac.testo_issue(voci, [])
        self.assertNotIn("@utente", testo)
        self.assertNotIn("@org/team", testo)


class Esegui(unittest.TestCase):
    def test_incomplete_read_conta_come_fonte_giu(self):
        aperte = []

        def scarica(url):
            if url.endswith("/rss"):
                raise http.client.IncompleteRead(b"")
            return ATOM
        fonti = [PROVA, {"nome": "Atom", "feed": "https://example.org/atom"}]
        self.assertEqual(ac.esegui(fonti, scarica, set(), lambda t, c: aperte.append(c), ADESSO), 0)
        self.assertIn("Fonti che non hanno risposto: Prova.", aperte[0])

    def fonti(self):
        return [PROVA, {"nome": "Atom", "feed": "https://example.org/atom"}, {"nome": "Rotta", "feed": "https://example.org/x"},
                {"nome": "Doppia", "feed": "https://example.org/rss2"}]

    def scarica(self, url):
        dati = {"https://example.org/rss": RSS, "https://example.org/atom": ATOM, "https://example.org/rss2": RSS}
        if url not in dati:
            raise OSError("non raggiungibile")
        return dati[url]

    def test_apre_una_issue_senza_doppioni(self):
        aperte = []
        codice = ac.esegui(self.fonti(), self.scarica, set(), lambda t, c: aperte.append((t, c)), ADESSO)
        self.assertEqual(codice, 0)
        self.assertEqual(len(aperte), 1)
        titolo, testo = aperte[0]
        self.assertEqual(testo.count("https://example.org/a"), 1)
        self.assertIn("https://example.org/f", testo)
        self.assertIn("Fonti che non hanno risposto: Rotta.", testo)

    def test_nessun_candidato_nessuna_issue(self):
        aperte = []
        visti = {f"https://example.org/{x}" for x in "abef"}
        uscita = io.StringIO()
        with contextlib.redirect_stdout(uscita):
            self.assertEqual(ac.esegui(self.fonti(), self.scarica, visti, lambda t, c: aperte.append(t), METÀ_MESE), 0)
        self.assertEqual(aperte, [])
        self.assertIn("nessun candidato", uscita.getvalue())

    def test_inizio_mese_issue_anche_senza_candidati(self):
        aperte = []
        visti = {f"https://example.org/{x}" for x in "abef"}
        self.assertEqual(ac.esegui(self.fonti(), self.scarica, visti, lambda t, c: aperte.append(c), ADESSO), 0)
        self.assertEqual(len(aperte), 1)
        self.assertIn(ac.LE_STRADE, aperte[0])
        self.assertNotIn("- [ ]", aperte[0])

    def test_tutte_le_fonti_giu(self):
        aperte = []
        rotte = [{"nome": "Rotta", "feed": "https://example.org/x"}]
        self.assertEqual(ac.esegui(rotte, self.scarica, set(), lambda t, c: aperte.append(t), ADESSO), 1)
        self.assertEqual(aperte, [])

    def test_xml_rotto_conta_come_fonte_giu(self):
        aperte = []
        codice = ac.esegui([PROVA], lambda u: b"<rss><channel>", set(), lambda t, c: aperte.append(t), ADESSO)
        self.assertEqual(codice, 1)

    def test_al_massimo_cinque_fonti(self):
        chiamate = []
        fonti = [{"nome": f"F{i}", "feed": f"https://example.org/{i}"} for i in range(7)]
        ac.esegui(fonti, lambda u: chiamate.append(u) or ATOM, set(), lambda t, c: None, ADESSO)
        self.assertEqual(len(chiamate), 5)


class Fonti(unittest.TestCase):
    def test_file_delle_fonti(self):
        import tomllib
        fonti = tomllib.loads((RADICE / "dati" / "fonti-locali.toml").read_text(encoding="utf-8"))["fonte"]
        self.assertLessEqual(len(fonti), 5)
        for f in fonti:
            self.assertEqual(("feed" in f) + ("sitemap" in f), 1, f)
            self.assertTrue(f.get("feed", f.get("sitemap", "")).startswith("https://"), f)
            self.assertEqual(set(f) - {"nome", "feed", "sitemap", "sottomappe", "solo_torino", "solo_cibo"}, set(), f)
