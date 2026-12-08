+++
tipo = "luogo"
nome = "Piazza Solferino"
titolo = "Come arrivare in piazza Solferino con i mezzi – arrivaTO"
h1 = "Come arrivare in piazza Solferino con i mezzi"
descrizione = "Come arrivare in piazza Solferino a Torino con i mezzi GTT: fermate Solferino e Solferino Cap con i bus 11, 14, 29, 59, 63 e 67, a piedi da Porta Nuova e Porta Susa, il ritorno."
categoria = "piazze-e-mercati"
zona = "centro"
indirizzo = "Piazza Solferino, Torino"
coordinate = [45.0693, 7.6777]
risposta = "In piazza Solferino fermano i bus {11} {14} {29} {59} {63} {67}. Da Porta Nuova sono 12 minuti a piedi, oppure 2 fermate con il {67}."
ultimo_controllo = 2026-11-27
titolo_fermate = "Le fermate in piazza Solferino"
og_image = "og-villaggio-di-natale.jpg"
og_alt = "Come arrivare in piazza Solferino: guida di arrivaTO con linee e tempi."
# Invito in fondo: il 67, la linea consigliata da Porta Nuova (la prima dei riquadri, l'11, non è quella del percorso).
cta_linea = "67"
ritorno = """
Per Porta Nuova: bus {67} dalla fermata {fermata:527}, in corso Re Umberto, direzione Moncalieri, una fermata. Per Porta Susa: a piedi in un quarto d'ora, oppure bus {59} da {fermata:2531} fino a Siccardi e poi {8} fino a Porta Susa.

> Consiglio: in arrivaTO attiva l'avviso «5′ prima» sulla fermata del ritorno e muoviti quando il mezzo sta arrivando, non prima.
"""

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
d = "Come si arriva in piazza Solferino con i mezzi?"
r = "Con i bus 11, 14, 29, 59, 63 e 67, che fermano in piazza Solferino (fermate Solferino e Solferino Cap). Da Porta Nuova sono circa 12 minuti a piedi, oppure il bus 67 per due fermate."

[[domanda]]
d = "Quanto dista piazza Solferino da Porta Nuova?"
r = "Circa un chilometro: 12 minuti a piedi. Con il bus 67 dalla fermata Porta Nuova (40) scendi a Solferino dopo due fermate."

[[domanda]]
d = "E da Porta Susa?"
r = "A piedi sono circa 15 minuti. In bus: il 29 dalla fermata XVIII Dicembre (1298) arriva a Solferino Cap dopo una fermata."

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
