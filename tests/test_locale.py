import unittest
from datetime import date
from motore.locale import carica_locale
from motore.errori import SchedaError
from tests.test_posto import GP


def SCHEDA_LOCALE(corpo="", **s):
    c = {"nome": '"Caffè di prova"', "categoria": '"bar-e-caffe"', "indirizzo": '"Piazza di prova 1, Torino"',
         "coordinate": "[45.0, 7.6]", "apertura": "2026-12-01", "fonte": '"https://caffe-di-prova.example/"',
         "sito": '"https://caffe-di-prova.example/"', "descrizione": '"Caffetteria con colazioni e pranzi veloci."',
         "ultimo_controllo": "2026-12-05"}
    c.update(s)
    righe = ['tipo = "locale"'] + [f"{k} = {v}" for k, v in c.items() if v is not None]
    return "+++\n" + "\n".join(righe) + "\n+++\n" + corpo


L0 = carica_locale(SCHEDA_LOCALE(), "schede/locali/caffe-di-prova.md", GP)


class CaricaLocale(unittest.TestCase):
    def test_valida(self):
        self.assertEqual((L0.slug, L0.nome, L0.categoria), ("caffe-di-prova", "Caffè di prova", "bar-e-caffe"))
        self.assertEqual(L0.apertura, date(2026, 12, 1))
        self.assertEqual(L0.sito, "https://caffe-di-prova.example/")
        self.assertEqual(L0.posto.slug, "caffe-di-prova")
        self.assertEqual([f.codice for f in L0.posto.fermate], ["501", "502", "503"])
        self.assertEqual(L0.posto.linee, ["4", "15", "56"])

    def test_index_non_ammesso(self):
        with self.assertRaises(SchedaError):
            carica_locale(SCHEDA_LOCALE(), "schede/locali/index.md", GP)

    def test_sito_facoltativo(self):
        self.assertIsNone(carica_locale(SCHEDA_LOCALE(sito=None), "schede/locali/x.md", GP).sito)

    def errore(self, testo, file="schede/locali/caffe-di-prova.md"):
        with self.assertRaises(SchedaError) as e:
            carica_locale(testo, file, GP)
        return e.exception

    def test_obbligatori(self):
        for campo in ("nome", "categoria", "indirizzo", "coordinate", "apertura", "fonte", "descrizione", "ultimo_controllo"):
            self.assertEqual(self.errore(SCHEDA_LOCALE(**{campo: None})).campo, campo, campo)

    def test_categoria(self):
        e = self.errore(SCHEDA_LOCALE(categoria='"negozi"'))
        self.assertEqual(e.campo, "categoria")
        self.assertIn("ristoranti, bar-e-caffe, locali-serali, pasticcerie-e-gelaterie", e.messaggio)

    def test_descrizione_lunga(self):
        e = self.errore(SCHEDA_LOCALE(descrizione='"' + "x" * 161 + '"'))
        self.assertEqual(e.campo, "descrizione")
        self.assertIn("160", e.messaggio)
        carica_locale(SCHEDA_LOCALE(descrizione='"' + "x" * 160 + '"'), "schede/locali/x.md", GP)

    def test_apertura_troppo_avanti(self):
        carica_locale(SCHEDA_LOCALE(apertura="2027-02-03"), "schede/locali/x.md", GP)  # 60 giorni esatti
        self.assertEqual(self.errore(SCHEDA_LOCALE(apertura="2027-02-04")).campo, "apertura")

    def test_https(self):
        self.assertEqual(self.errore(SCHEDA_LOCALE(fonte='"http://x.example"')).campo, "fonte")
        self.assertEqual(self.errore(SCHEDA_LOCALE(sito='"http://x.example"')).campo, "sito")

    def test_date_non_datetime(self):
        self.assertEqual(self.errore(SCHEDA_LOCALE(apertura="2026-12-01T10:00:00")).campo, "apertura")

    def test_nessuna_fermata(self):
        self.assertEqual(self.errore(SCHEDA_LOCALE(coordinate="[44.0, 8.0]")).campo, "coordinate")

    def test_etichette_corpo_sconosciuti_tipo_file(self):
        self.assertEqual(self.errore(SCHEDA_LOCALE(descrizione='"Il **migliore**"')).campo, "descrizione")
        self.assertEqual(self.errore(SCHEDA_LOCALE(corpo="Testo.\n")).campo, "corpo")
        self.assertIn("campi non previsti: orari", self.errore(SCHEDA_LOCALE(orari='"9-18"')).messaggio)
        self.assertEqual(self.errore(SCHEDA_LOCALE().replace('tipo = "locale"', 'tipo = "posto"')).campo, "tipo")
        self.assertIn("minuscolo", self.errore(SCHEDA_LOCALE(), "schede/locali/Caffe_Prova.md").messaggio)
