"""Test di scripts/pannello.py: le richieste del pannello «Eventi in città»."""
import contextlib
import importlib.util
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RADICE = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("pannello_script", RADICE / "scripts" / "pannello.py")
ps = importlib.util.module_from_spec(_spec)
sys.modules["pannello_script"] = ps  # serve alle dataclass del modulo
_spec.loader.exec_module(ps)

FESTA = """+++
tipo = "evento"
nome = "Festa di prova"
categoria = "mercatini-e-feste"
luogo = "piazza-solferino"
inizio = 2026-12-05
fine = 2027-01-06
stato = "confermato"
fonte = "https://example.org/festa"
ultimo_controllo = 2026-12-03

[[orario]]
giorni = "Tutti i giorni"
ore = "10–20"

[consiglio]
id = "festa-di-prova-2026"
attivo = true   # acceso dal 3/12
priorita = 50
titolo = "C'è la festa"
testo = "In piazza Solferino."
fermate = [
  "1294",
]
linee = ["11"]
+++
Il racconto: attivo = true e [consiglio] qui sotto non contano.
attivo = false
"""

CONCERTO = """+++
tipo = "evento"
nome = "Concerto di prova"
categoria = "concerti"
luogo = "inalpi-arena"
inizio = 2026-12-15
fine = 2026-12-15
stato = "confermato"
fonte = "https://example.org/concerto"
ultimo_controllo = 2026-12-03

[consiglio]
attivo = true
priorita = 50
+++
Il racconto.
"""

ANTICIPATO = """+++
tipo = "evento"
nome = "Mercato anticipato"
categoria = "mercatini-e-feste"
luogo = "piazza-solferino"
inizio = 2027-03-01
fine = 2027-03-01
stato = "anticipato dalla stampa"
fonte = "https://example.org/mercato"
ultimo_controllo = 2026-12-03

[consiglio]
priorita = 40
+++
"""

LUOGO = """+++
tipo = "luogo"
nome = "Luogo di prova"
categoria = "piazze-e-mercati"

[consiglio]
id = "luogo-di-prova"
citta = false
+++
"""

SENZA_TABELLA = """+++
tipo = "evento"
nome = "Mercato senza tabella"
categoria = "mercatini-e-feste"
luogo = "piazza-solferino"
inizio = 2026-12-12
fine = 2026-12-12
stato = "confermato"
fonte = "https://example.org/mercato"
ultimo_controllo = 2026-12-03

[[orario]]
giorni = "Sabato"
ore = "8–18"
+++
Il racconto.
"""

PARTITA_SENZA_TABELLA = SENZA_TABELLA.replace('categoria = "mercatini-e-feste"', 'categoria = "sport"')

LUOGO_SENZA_TABELLA = """+++
tipo = "luogo"
nome = "Altro luogo"
+++
"""

IMPOSTAZIONI = """# Impostazioni di prova.
citta = true      # settings.cityTips

in_home = 3
"""


def corpo(*righe: str) -> str:
    return "\n".join(righe)


class LeggiRichiesta(unittest.TestCase):
    def test_azioni_con_id(self):
        for azione in ("togli", "fai-entrare", "citta-si", "citta-no"):
            r = ps.leggi_richiesta(corpo(f"pannello: {azione}", "id: festa-di-prova-2026"))
            self.assertEqual((r.azione, r.id, r.numero), (azione, "festa-di-prova-2026", None))

    def test_azioni_senza_id(self):
        for azione in ("citta-accesi", "citta-spenti"):
            r = ps.leggi_richiesta(f"pannello: {azione}")
            self.assertEqual((r.azione, r.id, r.numero), (azione, None, None))

    def test_in_home(self):
        for n in range(1, 6):
            self.assertEqual(ps.leggi_richiesta(corpo("pannello: in-home", f"numero: {n}")).numero, n)

    def test_testo_intorno_ignorato_e_a_capo_windows(self):
        r = ps.leggi_richiesta("Ciao,\r\nper favore:\r\n\r\n```\r\npannello: togli\r\nid: festa-di-prova-2026\r\n```\r\n"
                               "Nota: grazie. Dal pannello.\r\n")
        self.assertEqual((r.azione, r.id), ("togli", "festa-di-prova-2026"))

    def errore(self, testo, frammento):
        with self.assertRaises(ps.ErroreRichiesta) as e:
            ps.leggi_richiesta(testo)
        self.assertIn(frammento, str(e.exception))

    def test_blocco_mancante(self):
        self.errore("Togli la festa, grazie.", "manca la riga")
        self.errore("", "manca la riga")
        self.errore(None, "manca la riga")

    def test_blocco_doppio(self):
        self.errore(corpo("pannello: togli", "id: a", "pannello: togli", "id: a"), "2 volte")
        self.errore(corpo("pannello: togli", "id: a", "id: b"), "«id:» c'è 2 volte")
        self.errore(corpo("pannello: in-home", "numero: 3", "numero: 4"), "«numero:» c'è 2 volte")

    def test_azione_sconosciuta(self):
        self.errore(corpo("pannello: cancella", "id: a"), "non esiste")
        self.errore(corpo("pannello: Togli", "id: a"), "non esiste")

    def test_id_mancante_o_storto(self):
        self.errore("pannello: togli", "vuole la riga «id:")
        self.errore(corpo("pannello: togli", "id:"), "vuole la riga «id:")
        self.errore(corpo("pannello: togli", "id: Festa di prova"), "non è scritto bene")

    def test_id_o_numero_di_troppo(self):
        self.errore(corpo("pannello: citta-spenti", "id: a"), "non vuole la riga «id:»")
        self.errore(corpo("pannello: togli", "id: a", "numero: 3"), "non vuole la riga «numero:»")

    def test_numero_fuori_intervallo(self):
        for n in ("0", "6", "9", "-1", "tre", "3.5", ""):
            self.errore(corpo("pannello: in-home", f"numero: {n}"), "numero")
        self.errore("pannello: in-home", "vuole la riga «numero")


class Applica(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.radice = Path(self._t.name)
        for cartella in ("schede/eventi", "schede/luoghi", "dati"):
            (self.radice / cartella).mkdir(parents=True)
        self.file = {
            "festa": self.radice / "schede/eventi/festa-di-prova-2026.md",
            "concerto": self.radice / "schede/eventi/concerto-di-prova-2026.md",
            "anticipato": self.radice / "schede/eventi/mercato-anticipato-2027.md",
            "luogo": self.radice / "schede/luoghi/luogo-di-prova.md",
            "impostazioni": self.radice / "dati/consigli.toml",
            "senza": self.radice / "schede/eventi/mercato-senza-tabella-2026.md",
            "partita": self.radice / "schede/eventi/partita-senza-tabella-2026.md",
            "altro-luogo": self.radice / "schede/luoghi/altro-luogo.md",
        }
        for chiave, testo in (("festa", FESTA), ("concerto", CONCERTO), ("anticipato", ANTICIPATO),
                              ("luogo", LUOGO), ("impostazioni", IMPOSTAZIONI), ("senza", SENZA_TABELLA),
                              ("partita", PARTITA_SENZA_TABELLA), ("altro-luogo", LUOGO_SENZA_TABELLA)):
            self.file[chiave].write_bytes(testo.encode("utf-8"))
        self.prima = {k: p.read_bytes() for k, p in self.file.items()}

    def tearDown(self):
        self._t.cleanup()

    def applica(self, *righe):
        return ps.applica(ps.leggi_richiesta(corpo(*righe)), self.radice)

    def solo_cambiato(self, chiave, atteso: str):
        """Il file chiave è uguale ad atteso; tutti gli altri sono identici a prima."""
        for k, p in self.file.items():
            if k == chiave:
                self.assertEqual(p.read_bytes(), atteso.encode("utf-8"))
            else:
                self.assertEqual(p.read_bytes(), self.prima[k], k)

    def niente_cambiato(self):
        for k, p in self.file.items():
            self.assertEqual(p.read_bytes(), self.prima[k], k)

    def test_togli_cambia_solo_la_riga_e_tiene_il_commento(self):
        percorso, riassunto = self.applica("pannello: togli", "id: festa-di-prova-2026")
        self.assertEqual(percorso, self.file["festa"])
        self.assertEqual(riassunto, "tolto dall'app il consiglio festa-di-prova-2026")
        self.solo_cambiato("festa", FESTA.replace("attivo = true   # acceso", "attivo = false   # acceso"))

    def test_fai_entrare(self):
        self.applica("pannello: togli", "id: festa-di-prova-2026")
        _, riassunto = self.applica("pannello: fai-entrare", "id: festa-di-prova-2026")
        self.assertEqual(riassunto, "rimesso nell'app il consiglio festa-di-prova-2026")
        self.niente_cambiato()  # andata e ritorno: byte per byte come prima

    def test_fai_entrare_aggiunge_la_chiave_mancante(self):
        # Evento anticipato dalla stampa, senza id e senza attivo: di default è spento.
        _, riassunto = self.applica("pannello: fai-entrare", "id: mercato-anticipato-2027")
        self.assertEqual(riassunto, "rimesso nell'app il consiglio mercato-anticipato-2027")
        self.solo_cambiato("anticipato", ANTICIPATO.replace("[consiglio]\n", "[consiglio]\nattivo = true\n"))

    def test_citta_si_aggiunge_la_riga_nel_consiglio(self):
        _, riassunto = self.applica("pannello: citta-si", "id: festa-di-prova-2026")
        self.assertEqual(riassunto, "consiglio festa-di-prova-2026 per tutta la città")
        self.solo_cambiato("festa", FESTA.replace("[consiglio]\n", "[consiglio]\ncitta = true\n"))

    def test_citta_no(self):
        self.applica("pannello: citta-si", "id: festa-di-prova-2026")
        _, riassunto = self.applica("pannello: citta-no", "id: festa-di-prova-2026")
        self.assertEqual(riassunto, "consiglio festa-di-prova-2026 non più per tutta la città")
        self.solo_cambiato("festa", FESTA.replace("[consiglio]\n", "[consiglio]\ncitta = false\n"))

    def test_citta_si_su_guida_luogo_con_chiave_presente(self):
        self.applica("pannello: citta-si", "id: luogo-di-prova")
        self.solo_cambiato("luogo", LUOGO.replace("citta = false", "citta = true"))

    def test_citta_accesi_e_spenti(self):
        _, riassunto = self.applica("pannello: citta-spenti")
        self.assertEqual(riassunto, "consigli per tutta la città spenti")
        self.solo_cambiato("impostazioni", IMPOSTAZIONI.replace("citta = true      #", "citta = false      #"))
        _, riassunto = self.applica("pannello: citta-accesi")
        self.assertEqual(riassunto, "consigli per tutta la città accesi")
        self.niente_cambiato()

    def test_in_home(self):
        _, riassunto = self.applica("pannello: in-home", "numero: 5")
        self.assertEqual(riassunto, "in Home girano 5 consigli")
        self.solo_cambiato("impostazioni", IMPOSTAZIONI.replace("in_home = 3", "in_home = 5"))
        _, riassunto = self.applica("pannello: in-home", "numero: 1")
        self.assertEqual(riassunto, "in Home girano 1 consiglio")

    def test_impostazione_mancante_aggiunta_in_fondo(self):
        self.file["impostazioni"].write_bytes(b"citta = true")
        self.prima["impostazioni"] = b"citta = true"
        self.applica("pannello: in-home", "numero: 4")
        self.solo_cambiato("impostazioni", "citta = true\nin_home = 4\n")

    def test_a_capo_windows_restano(self):
        crlf = FESTA.replace("\n", "\r\n")
        self.file["festa"].write_bytes(crlf.encode("utf-8"))
        self.prima["festa"] = crlf.encode("utf-8")
        self.applica("pannello: togli", "id: festa-di-prova-2026")
        self.solo_cambiato("festa", crlf.replace("attivo = true   #", "attivo = false   #"))
        self.applica("pannello: citta-si", "id: festa-di-prova-2026")
        self.assertIn(b"[consiglio]\r\ncitta = true\r\nid = ", self.file["festa"].read_bytes())

    def test_evento_senza_tabella_riceve_un_consiglio_minimo(self):
        for azione, riga in (("togli", "attivo = false"), ("citta-si", "citta = true")):
            with self.subTest(azione=azione):
                self.file["senza"].write_text(SENZA_TABELLA, encoding="utf-8")
                self.applica(f"pannello: {azione}", "id: mercato-senza-tabella-2026")
                self.solo_cambiato("senza", SENZA_TABELLA.replace("ore = \"8–18\"\n+++",
                                                                  f"ore = \"8–18\"\n\n[consiglio]\n{riga}\n+++"))

    def test_evento_senza_tabella_a_capo_windows(self):
        crlf = SENZA_TABELLA.replace("\n", "\r\n")
        self.file["senza"].write_bytes(crlf.encode("utf-8"))
        self.prima["senza"] = crlf.encode("utf-8")
        self.applica("pannello: citta-si", "id: mercato-senza-tabella-2026")
        self.solo_cambiato("senza", crlf.replace("+++\r\nIl", "\r\n[consiglio]\r\ncitta = true\r\n+++\r\nIl"))

    def test_evento_senza_tabella_niente_da_cambiare(self):
        for righe in (("pannello: fai-entrare", "id: mercato-senza-tabella-2026"),
                      ("pannello: citta-no", "id: mercato-senza-tabella-2026")):
            with self.subTest(righe=righe), self.assertRaises(ps.NienteDaCambiare):
                self.applica(*righe)
        self.niente_cambiato()

    def test_partita_senza_tabella_mai_per_tutta_la_citta(self):
        self.errore("biglietti", "pannello: citta-si", "id: partita-senza-tabella-2026")

    def test_guida_luogo_senza_tabella_non_ha_consiglio(self):
        self.errore("nessuna scheda", "pannello: togli", "id: altro-luogo")

    def errore(self, frammento, *righe):
        with self.assertRaises(ps.ErroreRichiesta) as e:
            self.applica(*righe)
        self.assertIn(frammento, str(e.exception))
        self.niente_cambiato()

    def test_id_sconosciuto(self):
        self.errore("nessuna scheda", "pannello: togli", "id: non-esiste")

    def test_citta_si_su_concerto_rifiutato(self):
        self.errore("biglietti", "pannello: citta-si", "id: concerto-di-prova-2026")

    def test_citta_no_su_concerto_ammesso_ma_gia_cosi(self):
        with self.assertRaises(ps.NienteDaCambiare):
            self.applica("pannello: citta-no", "id: concerto-di-prova-2026")
        self.niente_cambiato()

    def test_niente_da_cambiare(self):
        for righe in (("pannello: fai-entrare", "id: festa-di-prova-2026"),
                      ("pannello: togli", "id: mercato-anticipato-2027"),
                      ("pannello: citta-no", "id: festa-di-prova-2026"),
                      ("pannello: citta-accesi",),
                      ("pannello: in-home", "numero: 3")):
            with self.subTest(righe=righe), self.assertRaises(ps.NienteDaCambiare):
                self.applica(*righe)
        self.niente_cambiato()

    def test_id_doppio(self):
        copia = self.radice / "schede/eventi/festa-copia-2026.md"
        copia.write_text(FESTA, encoding="utf-8")
        self.prima["copia"], self.file["copia"] = copia.read_bytes(), copia
        self.errore("in più schede", "pannello: togli", "id: festa-di-prova-2026")

    def test_consiglio_in_linea_va_cambiato_a_mano(self):
        in_linea = ANTICIPATO.replace("[consiglio]\npriorita = 40\n", 'consiglio = { id = "in-linea-2027", priorita = 40 }\n')
        self.file["anticipato"].write_text(in_linea, encoding="utf-8")
        self.prima["anticipato"] = self.file["anticipato"].read_bytes()
        self.errore("a mano", "pannello: fai-entrare", "id: in-linea-2027")

    def test_file_impostazioni_mancante(self):
        self.file.pop("impostazioni").unlink()
        self.prima.pop("impostazioni")
        self.errore("manca il file", "pannello: citta-spenti")


class Main(unittest.TestCase):
    def test_codici_di_uscita(self):
        with tempfile.TemporaryDirectory() as t:
            radice = Path(t)
            (radice / "dati").mkdir()
            (radice / "dati/consigli.toml").write_text(IMPOSTAZIONI, encoding="utf-8")
            for testo, codice, uscita in (("pannello: citta-spenti", 0, "consigli per tutta la città spenti\n"),
                                          ("pannello: citta-spenti", 3, ""),
                                          ("pannello: boh", 2, "")):
                out, err = io.StringIO(), io.StringIO()
                with mock.patch.dict(os.environ, {"PANNELLO_CORPO": testo}), \
                        contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    self.assertEqual(ps.main(["--radice", str(radice)]), codice)
                self.assertEqual(out.getvalue(), uscita)
                if codice:
                    self.assertTrue(err.getvalue())


if __name__ == "__main__":
    unittest.main()
