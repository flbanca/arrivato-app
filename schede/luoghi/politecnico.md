+++
tipo = "luogo"
nome = "Politecnico di Torino"
titolo = "Come arrivare al Politecnico di Torino con tram e bus GTT – arrivaTO"
h1 = "Come arrivare al Politecnico di Torino con i mezzi"
descrizione = "Come arrivare al Politecnico di Torino (corso Duca degli Abruzzi) con i mezzi GTT: tram 10 da Porta Susa, bus 58/ e 33 da Porta Nuova, fermate Politecnico, ritorno."
categoria = "universita-e-ospedali"
zona = "ovest"
indirizzo = "Corso Duca degli Abruzzi 24, Torino"
coordinate = [45.0628, 7.6622]
risposta = "Da Porta Susa prendi il tram {10} a {fermata:29|Questura} e scendi a {fermata:376|Politecnico}: circa 12 minuti in tutto. Da Porta Nuova il bus {58/} o {33} arriva alla stessa fermata in circa 10–15 minuti."
ultimo_controllo = 2026-12-03
titolo_fermate = "Le fermate al Politecnico"
og_image = "og-politecnico.jpg"
og_alt = "Come arrivare al Politecnico di Torino con tram e bus GTT: guida di arrivaTO con linee e tempi."
ritorno = """
> La sera le corse si diradano: giovedì 3 dicembre 2026, dopo le 23, il tram 10 parte da Politecnico alle 23:23, alle 23:48 e alle 00:13. Controlla il prossimo passaggio prima di lasciare l'ateneo.
"""
in_questi_giorni = """
In sessione e nei giorni di orientamento le fermate in corso Duca degli Abruzzi sono più affollate. Gli avvisi sulle linee sono su [gtt.to.it](https://www.gtt.to.it) e in arrivaTO.
"""

[[partenza]]
da = "Da Porta Susa"
minuti = "12"

[[partenza.tratta]]
modo = "piedi"
minuti = 5
scendi = "29"

[[partenza.tratta]]
modo = "tram"
linee = ["10"]
sali = "29"
scendi = "376"

[[partenza.tratta]]
modo = "piedi"
minuti = 1
fino = "all'ingresso"

[[partenza]]
da = "Da Porta Nuova"
minuti = "10–15"
dopo = "In alternativa: bus {33} da {fermata:40}, oppure metro {M1} fino a Vinzaglio e circa 10 minuti a piedi."

[[partenza.tratta]]
modo = "bus"
linee = ["58/"]
sali = "252"
scendi = "376"

[[ritorno_per]]
per = "Porta Susa"
come = "Tram {10} dalla fermata {fermata:670}, direzione piazza Statuto, fino a {fermata:29|Questura}, vicino a Porta Susa."

[[ritorno_per]]
per = "Porta Nuova"
come = "Bus {33}, {58} o {58/} dalla stessa fermata {fermata:670|Politecnico}."

[[fermata]]
codice = "376"
[[fermata]]
codice = "670"
[[fermata]]
codice = "3283"
[[fermata]]
codice = "3284"
[[fermata]]
codice = "3333"
linee = ["12", "33", "58", "58/", "STAR 1"]

[[domanda]]
d = "Come si arriva al Politecnico di Torino con i mezzi?"
r = "Il modo più semplice da Porta Susa è il tram 10 da Questura fino alla fermata Politecnico: circa 12 minuti. Da Porta Nuova il bus 58/ o 33 arriva alla stessa fermata."

[[domanda]]
d = "Quali linee passano al Politecnico?"
r = "Alla fermata Politecnico passano il tram 10 e i bus 33, 58, 58/ e 91. Vicino, a Duca degli Abruzzi, passano anche 12 e STAR 1."

[[domanda]]
d = "Come torno in stazione dal Politecnico?"
r = "Tram 10 direzione piazza Statuto fino a Questura per Porta Susa. Per Porta Nuova: bus 33, 58 o 58/ dalla fermata Politecnico."

[[domanda]]
d = "Dove compro il biglietto del bus?"
r = "Il biglietto GTT si compra sui canali ufficiali GTT. arrivaTO non vende biglietti."

[riquadri]
linee = ["10", "58/", "33"]
fermata = "376"
da_porta_susa = "circa 12 minuti"
da_porta_nuova = "10–15 minuti"
+++
