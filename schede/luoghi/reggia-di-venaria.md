+++
tipo = "luogo"
nome = "Reggia di Venaria"
titolo = "Come arrivare alla Reggia di Venaria con i mezzi GTT – arrivaTO"
h1 = "Come arrivare alla Reggia di Venaria con i mezzi"
descrizione = "Come arrivare alla Reggia di Venaria Reale con i mezzi: treno SFM da Porta Susa, bus 11 da Porta Nuova, fermate vicine, tempi e ritorno."
categoria = "musei"
zona = "fuori-torino"
indirizzo = "Piazza della Repubblica 4, Venaria Reale"
coordinate = [45.1358, 7.6266]
risposta = "Da Porta Susa il treno SFM fino alla stazione Venaria Reale Reggia: circa 15 minuti, poi 10 minuti a piedi. Da Porta Nuova il bus {11} fino a {fermata:2294|Stazione Venaria}, circa 45 minuti, poi 10 minuti a piedi."
ultimo_controllo = 2026-12-04
titolo_fermate = "Le fermate a Venaria"
og_image = "og-reggia-di-venaria.jpg"
og_alt = "Come arrivare alla Reggia di Venaria con i mezzi GTT: guida di arrivaTO con linee e tempi."
ritorno = """
> Il tratto a piedi dalla fermata alla Reggia è di circa 800–1000 metri: calcola 10 minuti. La sera le corse verso Torino si diradano: controlla il prossimo passaggio in arrivaTO prima di lasciare la visita.
"""
in_questi_giorni = """
In giornate di grande affluenza (mostre, Giornate FAI, ponti) le corse verso Venaria possono essere più piene. Gli avvisi GTT sono su [gtt.to.it](https://www.gtt.to.it) e in arrivaTO.
"""

[[partenza]]
da = "Da Porta Nuova"
minuti = "55"
dopo = "Il bus {11} impiega circa 43 minuti."

[[partenza.tratta]]
modo = "bus"
linee = ["11"]
sali = "253"
scendi = "2294"

[[partenza.tratta]]
modo = "piedi"
minuti = 10
fino = "alla Reggia"

[[partenza]]
da = "Da Porta Susa"
tempo = "circa 30 minuti"
passi = [
  "Treno SFM dalla stazione di Porta Susa fino a Venaria Reale Reggia, 13–18 minuti.",
  "A piedi fino alla Reggia, circa 10 minuti.",
]
dopo = "In bus: {72} o {72/} da {fermata:1197|Porta Susa Cap} fino a {fermata:2455|Trento}, poi circa 10 minuti a piedi. Il bus ci mette più del treno."

[[ritorno_per]]
per = "Porta Nuova"
come = "Bus {11} dalla fermata {fermata:2295|Stazione Venaria} verso Torino / Porta Nuova."

[[ritorno_per]]
per = "Porta Susa"
come = "Dalla fermata {fermata:2455|Trento} partono i bus {72} e {72/} verso Porta Susa, e il {VE1}."

[[fermata]]
codice = "2294"
[[fermata]]
codice = "2295"
[[fermata]]
codice = "2455"
linee = ["72", "72/", "VE1", "VE2"]
[[fermata]]
codice = "2457"

[[domanda]]
d = "Come si arriva alla Reggia di Venaria con i mezzi GTT?"
r = "Da Porta Susa il treno SFM fino a Venaria Reale Reggia, poi 10 minuti a piedi: circa 30 minuti in tutto. Da Porta Nuova il bus 11 fino a Stazione Venaria, poi 10 minuti a piedi: circa 55 minuti."

[[domanda]]
d = "Quanto dista la fermata dalla Reggia?"
r = "Da Stazione Venaria e da Trento sono circa 800–1000 metri a piedi, intorno ai 10 minuti."

[[domanda]]
d = "Quali linee servono Venaria?"
r = "Il bus 11 ferma a Stazione Venaria; i bus 72, 72/ e VE1 fermano a Trento. In paese passano anche altre linee urbane ed extraurbane."

[[domanda]]
d = "Dove compro il biglietto del bus?"
r = "Il biglietto GTT si compra sui canali ufficiali GTT. arrivaTO non vende biglietti. Controlla se per Venaria serve un titolo extraurbano o integrato."

[riquadri]
linee = ["11", "72", "72/"]
fermata = "2294"
da_porta_susa = "circa 30 minuti in treno"
da_porta_nuova = "circa 55 minuti"
+++
