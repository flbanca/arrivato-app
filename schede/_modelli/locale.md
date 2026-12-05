+++
# Un locale di cui si parla: ristorante, bar, locale serale, pasticceria o gelateria a Torino.
# Il file va in schede/locali/ con un nome minuscolo con trattini: caffe-esempio.md (diventa /locali/caffe-esempio.html).
# I fatti (nome, indirizzo, data) vengono dalla fonte del locale: sito, profilo o comunicato. Un articolo serve
# a scoprire il locale, non a scriverne la scheda.
tipo = "locale"
# Nome del locale, testo semplice.
nome = "Caffè Esempio"
# Una tra: ristoranti, bar-e-caffe, locali-serali, pasticcerie-e-gelaterie.
categoria = "bar-e-caffe"
# Indirizzo leggibile, testo semplice.
indirizzo = "Piazza Castello, Torino"
# [latitudine, longitudine] da openstreetmap.org (tasto destro sul punto › «Mostra indirizzo»).
# Il motore trova da solo le fermate GTT entro 400 m.
coordinate = [45.0711, 7.6857]
# Titolo breve della scheda, al massimo 40 caratteri.
etichetta = "Il caffè del mese"
# Mese della segnalazione, AAAA-MM (non dopo il mese di ultimo_controllo).
mese = "2026-12"
# Almeno due testate diverse che ne parlano; ogni articolo degli ultimi 60 giorni prima di ultimo_controllo.
ne_parlano = [
  { testata = "Testata uno", url = "https://www.esempio.it/articolo-uno", data = 2026-12-02 },
  { testata = "Testata due", url = "https://www.esempio.it/articolo-due", data = 2026-11-20 },
]
# Facoltativo: giorno di apertura (al massimo 60 giorni dopo ultimo_controllo).
# apertura = 2026-12-01
# Facoltativo: il sito del locale.
# sito = "https://www.esempio.it/"
# Una o due frasi scritte da noi, al massimo 160 caratteri: cosa si trova, senza giudizi.
# Non si scrive «il migliore», «imperdibile», «il più buono»; niente prezzi né orari.
descrizione = "Caffetteria con colazioni e pranzi veloci."
# Quando hai controllato la fonte.
ultimo_controllo = 2026-12-05
+++
