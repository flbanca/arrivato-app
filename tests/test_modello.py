import unittest
from pathlib import Path
from motore.gtfs import Gtfs
from motore.evento import carica_evento
from motore.luogo import carica_luogo
from motore.posto import carica_posto
from motore.locale import carica_locale, leggi_profili

RADICE = Path(__file__).resolve().parent.parent

class Modello(unittest.TestCase):
    def test_il_modello_e_una_scheda_valida(self):
        g = Gtfs.da_file(RADICE / "dati" / "fermate.json")
        carica_luogo((RADICE / "schede/_modelli/luogo.md").read_text(encoding="utf-8"), "modello.md", g)

    def test_il_modello_evento_e_una_scheda_valida(self):
        g = Gtfs.da_file(RADICE / "dati" / "fermate.json")
        luoghi = {"inalpi-arena": carica_luogo((RADICE / "schede/luoghi/inalpi-arena.md").read_text(encoding="utf-8"), "schede/luoghi/inalpi-arena.md", g)}
        ev = carica_evento((RADICE / "schede/_modelli/evento.md").read_text(encoding="utf-8"), "schede/eventi/concerto-di-esempio-2027.md", g, luoghi)
        self.assertEqual(ev.luogo.slug, "inalpi-arena")
        self.assertFalse(ev.tutto_il_giorno)

    def test_il_modello_posto_e_una_scheda_valida(self):
        g = Gtfs.da_file(RADICE / "dati" / "fermate.json")
        p = carica_posto((RADICE / "schede/_modelli/posto.md").read_text(encoding="utf-8"), "schede/posti/piazza-castello.md", g)
        self.assertEqual(p.fermate[0].codice, "472")

    def test_il_modello_locale_e_una_scheda_valida(self):
        g = Gtfs.da_file(RADICE / "dati" / "fermate.json")
        profili = leggi_profili((RADICE / "dati/profili-locali.toml").read_text(encoding="utf-8"))
        a = carica_locale((RADICE / "schede/_modelli/locale.md").read_text(encoding="utf-8"), "schede/locali/trattoria-esempio.md", g,
                          profili)
        self.assertEqual(a.categoria, "ristoranti")
        self.assertEqual(len(a.ne_parlano), 2)
