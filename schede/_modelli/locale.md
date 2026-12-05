+++
# Un locale di cui si parla: ristorante, bar, locale serale, pasticceria o gelateria a Torino.
# Il file va in schede/locali/ con un nome minuscolo con trattini: trattoria-esempio.md (diventa /locali/trattoria-esempio.html).
# Criterio: ne parlano almeno due testate o guide diverse, in articoli degli ultimi 60 giorni.
# Non scrivere giudizi («il migliore», «imperdibile», «il più buono»), prezzi, orari o voti: non li abbiamo provati.
tipo = "locale"
# Nome del locale, testo semplice.
nome = "Trattoria Esempio"
# Una tra: ristoranti, bar-e-caffe, locali-serali, pasticcerie-e-gelaterie.
categoria = "ristoranti"
# Perché è qui questo mese, al massimo 40 caratteri: «L'apertura del mese», «Il cinese del mese», «Il ritorno del mese».
etichetta = "L'apertura del mese"
# Il mese della segnalazione, AAAA-MM.
mese = "2026-12"
# Indirizzo leggibile, controllato sul profilo o sul sito del locale oppure su OpenStreetMap.
indirizzo = "Piazza Castello, Torino"
# [latitudine, longitudine] da openstreetmap.org (tasto destro sul punto › «Mostra indirizzo»).
# Il motore trova da solo le fermate GTT entro 400 m.
coordinate = [45.0711, 7.6857]
# Le testate che ne parlano: almeno due diverse, con il link all'articolo e la data dell'articolo.
ne_parlano = [
  { testata = "Testata uno", url = "https://www.esempio.it/articolo-uno", data = 2026-12-02 },
  { testata = "Testata due", url = "https://www.esempio.org/articolo-due", data = 2026-11-20 },
]
# Facoltativo: giorno di apertura, solo se lo dice una delle testate citate o il locale.
# apertura = 2026-12-01
# Facoltativo: il sito o il profilo del locale.
# sito = "https://www.esempio.it/"
# Una o due frasi scritte da noi, al massimo 160 caratteri: cosa si trova, senza giudizi.
descrizione = "Cucina piemontese con piatti da condividere."
# Quando hai controllato i link e l'indirizzo.
ultimo_controllo = 2026-12-05
+++
