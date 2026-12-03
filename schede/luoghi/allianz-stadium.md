+++
tipo = "luogo"
nome = "Allianz Stadium"
titolo = "Come arrivare all'Allianz Stadium con bus e tram GTT – arrivaTO"
h1 = "Come arrivare all'Allianz Stadium con i mezzi"
descrizione = "Come arrivare all'Allianz Stadium (Juventus Stadium) di Torino con i mezzi GTT: bus 72 da Porta Susa, percorsi da Porta Nuova e dal centro, ritorno dopo la partita, fermate vicine."
categoria = "stadi-e-arene"
zona = "nord-ovest"
indirizzo = "Corso Gaetano Scirea 50, Torino"
coordinate = [45.1096, 7.6452]
risposta = "Da Porta Susa prendi il bus {72} o {72/} al capolinea Porta Susa Cap: in circa 40 minuti, a piedi compresi, sei allo stadio. Da Porta Nuova calcola 45–50 minuti con un cambio."
ultimo_controllo = 2026-11-27
titolo_fermate = "Le fermate vicino allo stadio"
og_image = "og-allianz-stadium.jpg"
og_alt = "Come arrivare all'Allianz Stadium con bus e tram GTT: guida di arrivaTO con linee e tempi."
ritorno = """
Bus {72} dalla fermata {fermata:2444}, direzione Porta Susa: circa 35 minuti fino a {fermata:29|Questura}, vicino alla stazione di Porta Susa. Per Porta Nuova scendi a {fermata:2436} e prendi il tram {9}.

> La sera le corse si diradano: sabato 6 dicembre 2026, dopo le 23, il 72 parte da Druento alle 23:26 e poi alle 00:13. Controlla il prossimo passaggio prima di uscire dallo stadio.
"""
in_questi_giorni = """
Nei giorni di partita o di concerto GTT può deviare le linee vicino allo stadio o aggiungere corse. Gli avvisi aggiornati sono su [gtt.to.it](https://www.gtt.to.it) e, per le linee che segui, anche in arrivaTO.
"""

[[partenza]]
da = "Da Porta Susa"
tempo = "circa 40 minuti"
passi = [
  "A piedi fino al capolinea {fermata:1197|Porta Susa Cap} (fermata 1197), circa 5 minuti.",
  "Bus {72} o {72/} direzione Venaria Reale: scendi a {fermata:2441} o a {fermata:2443}, dopo una ventina di fermate.",
  "A piedi fino allo stadio, circa 5 minuti.",
]

[[partenza]]
da = "Da Porta Nuova"
tempo = "45–50 minuti"
passi = [
  "Bus {52} dalla fermata {fermata:40} fino a {fermata:1765}, 9 fermate.",
  "Cambio sul bus {72} o {72/} direzione Venaria Reale fino a {fermata:2443}.",
]
dopo = "In alternativa: tram {9} fino a Largo Toscana, tram {3} fino a Sansovino e bus {VE1} fino a Stadio."

[[partenza]]
da = "Dal centro (piazza Castello)"
tempo = "circa 40 minuti"
passi = [
  "Bus {11} dalla fermata {fermata:245} fino a {fermata:418}.",
  "A piedi fino alla fermata {fermata:2163}, circa 5 minuti, e bus {72} fino a {fermata:2443}.",
]

[[fermata]]
codice = "2441"
[[fermata]]
codice = "2442"
[[fermata]]
codice = "2703"
[[fermata]]
codice = "2443"
linee = ["72", "72/"]
[[fermata]]
codice = "2444"
linee = ["72", "72/", "VE1"]
[[fermata]]
codice = "3376"
nome = "Scirea (corso Grosseto)"

[[domanda]]
d = "Quanto ci vuole da Porta Susa all'Allianz Stadium con i mezzi?"
r = "Circa 40 minuti in tutto, a piedi compresi: bus 72 o 72/ dal capolinea Porta Susa Cap (fermata 1197) fino a Stadio o Druento, poi 5 minuti a piedi."

[[domanda]]
d = "Quali linee GTT passano vicino all'Allianz Stadium?"
r = "Alle fermate Stadio (2441 e 2442) passano il 72, il 72/ e il VE1. A Stadio Nord passano il 159 e il VE1. In corso Grosseto, alla fermata Scirea, passa il 90."

[[domanda]]
d = "Come torno in centro dopo una partita o un concerto?"
r = "Il bus 72 dalla fermata Druento (2444), direzione Porta Susa, arriva vicino alla stazione in circa 35 minuti. Dopo le 23 le corse si diradano: sabato 6 dicembre 2026 il 72 parte alle 23:26 e poi alle 00:13. Nei giorni di evento GTT può aggiungere corse: guarda gli avvisi."

[[domanda]]
d = "Si può arrivare allo stadio in metro?"
r = "No, la metro non arriva allo stadio. Da Porta Nuova o Porta Susa conviene il bus 72, oppure il tram 9 fino a Largo Toscana, il tram 3 fino a Sansovino e poi il bus VE1."

[[domanda]]
d = "Dove compro il biglietto?"
r = "Il biglietto GTT si compra sui canali ufficiali GTT. arrivaTO non vende biglietti."

# Riquadri in cima alla guida: sintesi di quello che dice la scheda, niente di nuovo.
[riquadri]
linee = ["72", "72/"]
fermata = "2441"
da_porta_susa = "circa 40 minuti"
da_porta_nuova = "45–50 minuti"
+++
