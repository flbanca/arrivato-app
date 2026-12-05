+++
# Un locale di cui si parla: ristorante, bar, locale serale, pasticceria o gelateria a Torino.
# Il file va in schede/locali/ con un nome minuscolo con trattini: trattoria-esempio.md (diventa /locali/trattoria-esempio.html).
# Criterio: ne parlano almeno due voci diverse (testate o profili Instagram di dati/profili-locali.toml),
# in articoli o post degli ultimi 60 giorni. I post sponsorizzati non contano.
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
# Chi ne parla: almeno due voci diverse, con il link e la data dell'articolo o del post.
# Un post Instagram: testata = "@nome" di un profilo in dati/profili-locali.toml e url al post (/p/…) o al reel (/reel/…).
# Un profilo e la sua testata (@guidatorino e Guida Torino) contano come una voce sola.
ne_parlano = [
  { testata = "Testata uno", url = "https://www.esempio.it/articolo-uno", data = 2026-12-02 },
  { testata = "@lestradeditorino", url = "https://www.instagram.com/p/CODICE/", data = 2026-11-20 },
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
