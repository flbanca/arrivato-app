# Il nuovo aspetto non cambia i testi delle pagine di servizio: le frasi visibili restano quelle
# salvate in tests/testi_servizio/ (prese da main prima del passo 5), tranne i cambi in AMMESSI.
import unittest
from pathlib import Path
from scripts.testi_servizio import frasi

RADICE = Path(__file__).resolve().parent.parent
PAGINE = ["supporto", "novita", "accessibilita", "privacy", "android", "arrivo", "viaggio"]
# pagina -> (frasi tolte, frasi aggiunte), ognuna con il motivo in un commento. La privacy non ne ha.
AMMESSI: dict[str, tuple[set[str], set[str]]] = {
    # riquadro di contatto e colonna destra (spec 4)
    "supporto": (
        {
            # i dettagli da indicare diventano i chip del riquadro di contatto
            "Se segnali un problema, indica se puoi la fermata, la linea, l'ora e il modello di telefono (iPhone o Android).",
            # le fonti diventano un dl: la parte prima dei due punti va nel dt, il resto nel dd
            "Fermate, linee e orari: open data GTFS di GTT S.p.A. – Gruppo Torinese Trasporti (licenza).",
            "Passaggi in tempo reale e calcolo dei percorsi: Muoversi a Torino (5T S.r.l.).",
            "Ricerca di indirizzi e luoghi, mappe: Apple Maps (su iPhone).",
        },
        {
            # riquadro di contatto nella fascia: etichette, indirizzo grande, chip e pulsante
            "Scrivi a",
            "hello@flbanca.it",
            "Se segnali un problema, aiutaci con",
            "la fermata",
            "la linea",
            "l'ora",
            "iPhone o Android",
            "Scrivi un'email",
            # riquadro del reclamo nella colonna destra; la frase resta anche nell'ultima domanda
            "Un reclamo sul servizio?",
            "Per reclami sul servizio di trasporto rivolgiti a GTT.",
            # le stesse fonti divise in dt e dd, parola per parola
            "Fermate, linee e orari",
            "open data GTFS di GTT S.p.A. – Gruppo Torinese Trasporti (licenza).",
            "Passaggi in tempo reale e calcolo dei percorsi",
            "Muoversi a Torino (5T S.r.l.).",
            "Ricerca di indirizzi e luoghi, mappe",
            "Apple Maps (su iPhone).",
        },
    ),
    "novita": (
        {"In arrivo a dicembre 2026: la versione è in verifica presso Apple."},  # 1.6 uscita il 2026-12-07
        {"Sull'App Store dal 7 dicembre 2026."},  # 1.6 uscita il 2026-12-07
    ),
}

class TestiServizio(unittest.TestCase):
    def test_stesse_frasi(self):
        for nome in PAGINE:
            with self.subTest(pagina=nome):
                prima = (RADICE / "tests" / "testi_servizio" / f"{nome}.txt").read_text(encoding="utf-8").splitlines()
                dopo = frasi((RADICE / f"{nome}.html").read_text(encoding="utf-8"))
                tolte, aggiunte = AMMESSI.get(nome, (set(), set()))
                self.assertEqual(set(prima) - set(dopo), tolte, "frasi sparite")
                self.assertEqual(set(dopo) - set(prima), aggiunte, "frasi nuove")

    def test_privacy_senza_cambi(self):
        self.assertNotIn("privacy", AMMESSI)
