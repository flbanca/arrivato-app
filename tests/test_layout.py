# tests/test_layout.py
import unittest
from motore.layout import head, testata, piede, con_arrivato, briciole, briciole_jsonld

class Layout(unittest.TestCase):
    def test_invito_a_tutta_larghezza(self):
        h = con_arrivato("67")
        self.assertIn('<section class="invito con-arrivato">', h)
        self.assertIn('<div class="invito-testo">', h)
        self.assertNotIn('class="card', h)
        self.assertLess(h.index("Quando passa il prossimo 67?"), h.index('class="cta"'))

    def test_head_percorsi_assoluti(self):
        h = head("T – arrivaTO", "D", "come-arrivare/musei/", "https://arriva-to.it/come-arrivare/og-index.jpg", "Alt", [])
        self.assertIn('<link rel="canonical" href="https://arriva-to.it/come-arrivare/musei/">', h)
        self.assertIn('href="/style.css"', h)
        self.assertIn('href="/come-arrivare/come-arrivare.css"', h)
        self.assertNotIn("../", h)

    def test_head_statistiche_senza_cookie(self):
        h = head("T – arrivaTO", "D", "come-arrivare/", "https://example.org/og.jpg", "Alt", [])
        self.assertIn("static.cloudflareinsights.com/beacon.min.js", h)
        self.assertNotIn("googletagmanager", h)
        self.assertLess(h.index("cloudflareinsights"), h.index("</head>"))

    def test_banner_safari_con_campagna(self):
        # Il banner di Safari porta un nome di campagna: Apple attribuisce così i download che passano da lì.
        h = head("T – arrivaTO", "D", "come-arrivare/", "https://example.org/og.jpg", "Alt", [])
        self.assertIn('<meta name="apple-itunes-app" content="app-id=6833643923, '
                      'affiliate-data=pt=121698922&amp;ct=sito-banner">', h)

    def test_testata_scarica_l_app(self):
        t = testata("guide")
        self.assertIn('<a class="cta-sm" href="/#scarica">Scarica l\'app</a>', t)
        self.assertNotIn("Provala gratis", t)

    def test_testata_attiva(self):
        self.assertIn('href="/come-arrivare/" aria-current="page"', testata("guide"))
        self.assertNotIn("aria-current", testata(None))

    def test_piede_regole(self):
        p = piede()
        self.assertIn("arrivaTO è un'app non ufficiale", p)
        self.assertIn("Dati GTT S.p.A. · Muoversi a Torino – 5T", p)
        self.assertIn("Francesca La Banca", p)
        self.assertIn("https://www.instagram.com/arrivato.app/", p)
        self.assertIn("https://www.facebook.com/people/Arrivatoapp/61596681000996/", p)

    def test_con_arrivato_linea(self):
        self.assertIn("Quando passa il prossimo 72?", con_arrivato("72"))
        self.assertIn("apps.apple.com", con_arrivato(None))

    def test_link_app_store_con_campagna(self):
        # Link di campagna di App Store Connect: Apple conta i download per ct=, nessun dato sulle persone.
        self.assertIn('href="https://apps.apple.com/it/app/arrivato-orari-bus-torino/id6833643923?pt=121698922&amp;ct=come-arrivare&amp;mt=8"',
                      con_arrivato(None))
        self.assertIn("ct=eventi&amp;", con_arrivato("72", "eventi"))
        self.assertIn("ct=locali&amp;", con_arrivato(None, "locali"))

    def test_google_play_con_campagna(self):
        from motore.layout import play
        self.assertEqual(play("guida-musei"), "https://play.google.com/store/apps/details?id=it.flbanca.arrivato"
                         "&referrer=utm_source%3Darriva-to.it%26utm_campaign%3Dguida-musei")

    def test_invito_con_tutti_e_due_gli_store(self):
        h = con_arrivato("67", campagna="guida-musei")
        self.assertIn('data-store="apple"', h)
        self.assertIn('data-store="play"', h)
        self.assertIn("utm_campaign%3Dguida-musei", h)
        self.assertNotIn('href="/android.html"', h)

    def test_head_carica_i_pulsanti_per_telefono(self):
        h = head("T", "D", "x/", "https://arriva-to.it/og.jpg", "Alt", [])
        self.assertIn('<script defer src="/scarica.js"></script>', h)

    def test_briciole(self):
        voci = [("Come arrivare", "/come-arrivare/"), ("Musei", None)]
        self.assertIn('<nav class="crumbs" aria-label="Percorso">', briciole(voci))
        j = briciole_jsonld(voci)
        self.assertEqual(j["itemListElement"][0]["name"], "arrivaTO")
        self.assertEqual(j["itemListElement"][2]["name"], "Musei")
