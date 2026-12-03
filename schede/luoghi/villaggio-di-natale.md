+++
tipo = "luogo"
nome = "Villaggio di Natale"
titolo = "Come arrivare al Villaggio di Natale in piazza Solferino – arrivaTO"
h1 = "Come arrivare al Villaggio di Natale in piazza Solferino"
descrizione = "Come arrivare al Villaggio di Natale di piazza Solferino a Torino: fermate Solferino e Solferino Cap con i bus 11, 14, 29, 59, 63 e 67, a piedi da Porta Nuova e Porta Susa, il ritorno."
categoria = "piazze-e-mercati"
zona = "centro"
indirizzo = "Piazza Solferino, Torino"
coordinate = [45.0693, 7.6777]
risposta = "In piazza Solferino fermano i bus {11} {14} {29} {59} {63} {67}. Da Porta Nuova sono 12 minuti a piedi, oppure 2 fermate con il {67}."
ultimo_controllo = 2026-11-27
titolo_fermate = "Le fermate in piazza Solferino"
og_image = "og-villaggio-di-natale.jpg"
og_alt = "Come arrivare al Villaggio di Natale in piazza Solferino: guida di arrivaTO con linee e tempi."
ritorno = """
Per Porta Nuova: bus {67} dalla fermata {fermata:527}, in corso Re Umberto, direzione Moncalieri, una fermata. Per Porta Susa: a piedi in un quarto d'ora, oppure bus {59} da {fermata:2531} fino a Siccardi e poi {8} fino a Porta Susa.

> Consiglio: in arrivaTO attiva l'avviso «5′ prima» sulla fermata del ritorno. Esci dalla pista quando il mezzo sta arrivando, non prima.
"""
in_questi_giorni = """
Il Villaggio di Natale, con le casette in legno e la pista di pattinaggio, dovrebbe aprire venerdì 4 dicembre 2026 e restare fino al 6 gennaio 2027. Sono le date anticipate dalla stampa: al 27 novembre il Comune di Torino non aveva ancora pubblicato il calendario ufficiale.
"""

[consiglio]
id = "villaggio-natale-2026"
priorita = 50
titolo = "Come arrivare al Villaggio di Natale"
testo = "In piazza Solferino fermano i bus 11, 14, 29, 59, 63 e 67."
inizio = 2026-12-04
fine = 2027-01-06
posizioni = ["home", "stop", "nearby"]
fermate = ["1294", "2069", "3418", "2529", "2531"]
linee = ["11", "14", "29", "59", "59/", "63", "67"]

[[partenza]]
da = "Da Porta Nuova"
tempo = "circa 10 minuti"
passi = [
  "Bus {67} direzione Cittadella dalla fermata {fermata:40} fino a {fermata:1294}, 2 fermate. A piedi sono circa 12 minuti.",
]

[[partenza]]
da = "Da Porta Susa"
tempo = "circa 12 minuti"
passi = [
  "Bus {29} dalla fermata {fermata:1298} fino a {fermata:2529}, una fermata. A piedi sono circa 15 minuti.",
]

[[fermata]]
codice = "1294"
linee = ["11", "14", "29", "59", "59/", "63", "67"]
[[fermata]]
codice = "2069"
[[fermata]]
codice = "3418"
[[fermata]]
codice = "2529"
[[fermata]]
codice = "2531"
linee = ["59", "59/"]

[[domanda]]
d = "Come si arriva al Villaggio di Natale di piazza Solferino?"
r = "Con i bus 11, 14, 29, 59, 63 e 67, che fermano in piazza Solferino (fermate Solferino e Solferino Cap). Da Porta Nuova sono circa 12 minuti a piedi, oppure il bus 67 per due fermate."

[[domanda]]
d = "Quanto dista il Villaggio di Natale da Porta Nuova?"
r = "Circa un chilometro: 12 minuti a piedi. Con il bus 67 dalla fermata Porta Nuova (40) scendi a Solferino dopo due fermate."

[[domanda]]
d = "E da Porta Susa?"
r = "A piedi sono circa 15 minuti. In bus: il 29 dalla fermata XVIII Dicembre (1298) arriva a Solferino Cap dopo una fermata."

[[domanda]]
d = "Quando apre il Villaggio di Natale 2026?"
r = "Le anticipazioni della stampa indicano dal 4 dicembre 2026 al 6 gennaio 2027. Al 27 novembre il Comune non aveva ancora pubblicato il calendario ufficiale: controllalo prima di andare."

[[domanda]]
d = "Dove compro il biglietto del bus?"
r = "Il biglietto GTT si compra sui canali ufficiali GTT. arrivaTO non vende biglietti."

# Riquadri in cima alla guida: sintesi di quello che dice la scheda, niente di nuovo.
[riquadri]
linee = ["11", "14", "29", "59", "63", "67"]
fermata = "1294"
da_porta_susa = "circa 12 minuti"
da_porta_nuova = "circa 10 minuti"
+++
