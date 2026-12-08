+++
tipo = "luogo"
nome = "Museo Egizio"
titolo = "Come arrivare al Museo Egizio con i mezzi GTT – arrivaTO"
h1 = "Come arrivare al Museo Egizio con i mezzi"
descrizione = "Come arrivare al Museo Egizio di Torino: 10 minuti a piedi da Porta Nuova, bus STAR 1 e STAR 2 fino alla fermata Roma, linee da Porta Susa, fermate vicine."
categoria = "musei"
zona = "centro"
indirizzo = "Via Accademia delle Scienze 6, Torino"
coordinate = [45.0681, 7.6837]
risposta = "Da Porta Nuova ci arrivi a piedi in circa 10 minuti lungo via Roma. La fermata più vicina è Roma (4058), a 60 metri, con i bus {STAR 1} e {STAR 2}; a 200 metri c'è Bertola, con il tram {4} e molti bus."
ultimo_controllo = 2026-11-27
titolo_fermate = "Le fermate vicino al museo"
og_image = "og-museo-egizio.jpg"
og_alt = "Come arrivare al Museo Egizio con i mezzi GTT: guida di arrivaTO con linee e tempi."
ritorno = ""
in_questi_giorni = """
Piazza Castello e via Roma ospitano spesso eventi e manifestazioni: in quei giorni alcune linee del centro sono deviate. Gli avvisi aggiornati sono su [gtt.to.it](https://www.gtt.to.it) e, per le linee che segui, anche in arrivaTO.
"""

[[partenza]]
da = "Da Porta Nuova"
minuti = "10"
dopo = "Segui via Roma fino a piazza San Carlo: il museo è a due passi, in via Accademia delle Scienze 6. Sono circa 900 metri. Con i mezzi: tram {4} direzione Falchera, oppure bus {11} o {58}, dalla fermata {fermata:253} fino a {fermata:469|Bertola}, una fermata."

[[partenza.tratta]]
modo = "piedi"
minuti = 10
fino = "al museo"

[[partenza]]
da = "Da Porta Susa"
minuti = "15"
dopo = "Oppure bus {STAR 2} dalla fermata {fermata:4109} fino a {fermata:4058}, davanti al museo."

[[partenza.tratta]]
modo = "bus"
linee = ["8", "19"]
sali = "1300"
scendi = "469"
fermate = 3

[[partenza.tratta]]
modo = "piedi"
minuti = 5
fino = "al museo"

[[ritorno_per]]
per = "Porta Nuova"
come = "Tram {4} dalla fermata {fermata:246}, due fermate, oppure 10 minuti a piedi."

[[ritorno_per]]
per = "Porta Susa"
come = "Bus {STAR 2} da {fermata:472} direzione Porta Susa, oppure bus {19} da {fermata:244}."

[[fermata]]
codice = "4058"
nome = "Roma (a 60 m)"
[[fermata]]
codice = "247"
[[fermata]]
codice = "1642"
linee = ["11", "15", "55", "58", "92"]
[[fermata]]
codice = "246"
linee = ["4", "11", "15", "55", "92"]
[[fermata]]
codice = "471"
linee = ["15", "55"]
[[fermata]]
codice = "472"
linee = ["15", "55", "STAR 2"]

[[domanda]]
d = "Come si arriva al Museo Egizio da Porta Nuova?"
r = "A piedi in circa 10 minuti lungo via Roma (900 metri). Con i mezzi: tram 4 direzione Falchera, oppure bus 11 o 58, dalla fermata Porta Nuova (253) fino a Bertola, una fermata."

[[domanda]]
d = "Qual è la fermata più vicina al Museo Egizio?"
r = "La fermata Roma (4058), a circa 60 metri, dove passano i bus STAR 1 e STAR 2. A circa 200 metri ci sono le fermate Bertola, con tram 4, 15 e i bus 11, 55, 58, 92."

[[domanda]]
d = "Come si arriva al Museo Egizio da Porta Susa?"
r = "In circa 15 minuti: bus 8 o 19 dalla fermata Porta Susa (1300) fino a Bertola (469), tre fermate, poi 5 minuti a piedi."

[[domanda]]
d = "La metro arriva al Museo Egizio?"
r = "Non direttamente. La fermata metro più vicina è Porta Nuova, da cui il museo è a circa 10 minuti a piedi."

[[domanda]]
d = "Dove compro il biglietto del bus?"
r = "Il biglietto GTT si compra sui canali ufficiali GTT. arrivaTO non vende biglietti."

# Riquadri in cima alla guida: sintesi di quello che dice la scheda, niente di nuovo.
[riquadri]
linee = ["STAR 1", "STAR 2", "4"]
fermata = "4058"
da_porta_susa = "circa 15 minuti"
da_porta_nuova = "10 minuti a piedi"
+++
