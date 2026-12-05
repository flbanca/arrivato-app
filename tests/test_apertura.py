import unittest
from datetime import date
from motore.apertura import carica_apertura
from motore.errori import SchedaError
from tests.test_posto import GP


def SCHEDA_APERTURA(corpo="", **s):
    c = {"nome": '"Caffè di prova"', "categoria": '"bar-e-caffe"', "indirizzo": '"Piazza di prova 1, Torino"',
         "coordinate": "[45.0, 7.6]", "apertura": "2026-12-01", "fonte": '"https://caffe-di-prova.example/"',
         "sito": '"https://caffe-di-prova.example/"', "descrizione": '"Caffetteria con colazioni e pranzi veloci."',
         "ultimo_controllo": "2026-12-05"}
    c.update(s)
    righe = ['tipo = "apertura"'] + [f"{k} = {v}" for k, v in c.items() if v is not None]
    return "+++\n" + "\n".join(righe) + "\n+++\n" + corpo


A = carica_apertura(SCHEDA_APERTURA(), "schede/aperture/caffe-di-prova.md", GP)


class CaricaApertura(unittest.TestCase):
    def test_valida(self):
        self.assertEqual((A.slug, A.nome, A.categoria), ("caffe-di-prova", "Caffè di prova", "bar-e-caffe"))
        self.assertEqual(A.apertura, date(2026, 12, 1))
        self.assertEqual(A.sito, "https://caffe-di-prova.example/")
        self.assertEqual(A.posto.slug, "caffe-di-prova")
        self.assertEqual([f.codice for f in A.posto.fermate], ["501", "502", "503"])
        self.assertEqual(A.posto.linee, ["4", "15", "56"])

    def test_index_non_ammesso(self):
        with self.assertRaises(SchedaError):
            carica_apertura(SCHEDA_APERTURA(), "schede/aperture/index.md", GP)

    def test_sito_facoltativo(self):
        self.assertIsNone(carica_apertura(SCHEDA_APERTURA(sito=None), "schede/aperture/x.md", GP).sito)

    def errore(self, testo, file="schede/aperture/caffe-di-prova.md"):
        with self.assertRaises(SchedaError) as e:
            carica_apertura(testo, file, GP)
        return e.exception

    def test_obbligatori(self):
        for campo in ("nome", "categoria", "indirizzo", "coordinate", "apertura", "fonte", "descrizione", "ultimo_controllo"):
            self.assertEqual(self.errore(SCHEDA_APERTURA(**{campo: None})).campo, campo, campo)

    def test_categoria(self):
        e = self.errore(SCHEDA_APERTURA(categoria='"negozi"'))
        self.assertEqual(e.campo, "categoria")
        self.assertIn("ristoranti, bar-e-caffe, locali-serali, pasticcerie-e-gelaterie", e.messaggio)

    def test_descrizione_lunga(self):
        e = self.errore(SCHEDA_APERTURA(descrizione='"' + "x" * 161 + '"'))
        self.assertEqual(e.campo, "descrizione")
        self.assertIn("160", e.messaggio)
        carica_apertura(SCHEDA_APERTURA(descrizione='"' + "x" * 160 + '"'), "schede/aperture/x.md", GP)

    def test_apertura_troppo_avanti(self):
        carica_apertura(SCHEDA_APERTURA(apertura="2027-02-03"), "schede/aperture/x.md", GP)  # 60 giorni esatti
        self.assertEqual(self.errore(SCHEDA_APERTURA(apertura="2027-02-04")).campo, "apertura")

    def test_https(self):
        self.assertEqual(self.errore(SCHEDA_APERTURA(fonte='"http://x.example"')).campo, "fonte")
        self.assertEqual(self.errore(SCHEDA_APERTURA(sito='"http://x.example"')).campo, "sito")

    def test_date_non_datetime(self):
        self.assertEqual(self.errore(SCHEDA_APERTURA(apertura="2026-12-01T10:00:00")).campo, "apertura")

    def test_nessuna_fermata(self):
        self.assertEqual(self.errore(SCHEDA_APERTURA(coordinate="[44.0, 8.0]")).campo, "coordinate")

    def test_etichette_corpo_sconosciuti_tipo_file(self):
        self.assertEqual(self.errore(SCHEDA_APERTURA(descrizione='"Il **migliore**"')).campo, "descrizione")
        self.assertEqual(self.errore(SCHEDA_APERTURA(corpo="Testo.\n")).campo, "corpo")
        self.assertIn("campi non previsti: orari", self.errore(SCHEDA_APERTURA(orari='"9-18"')).messaggio)
        self.assertEqual(self.errore(SCHEDA_APERTURA().replace('tipo = "apertura"', 'tipo = "posto"')).campo, "tipo")
        self.assertIn("minuscolo", self.errore(SCHEDA_APERTURA(), "schede/aperture/Caffe_Prova.md").messaggio)
