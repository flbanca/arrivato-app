+++
tipo = "luogo"
nome = "Mole Antonelliana"
titolo = "Come arrivare alla Mole Antonelliana con i mezzi GTT – arrivaTO"
h1 = "Come arrivare alla Mole Antonelliana con i mezzi"
descrizione = "Come arrivare alla Mole Antonelliana e al Museo Nazionale del Cinema di Torino con bus e tram GTT: da Porta Nuova e Porta Susa, fermate Mole Antonelliana e Accademia Albertina, ritorno."
categoria = "musei"
zona = "centro"
indirizzo = "Via Montebello 20, Torino"
coordinate = [45.0690, 7.6932]
risposta = "La fermata più vicina è {fermata:601}, con il tram {16 CD}. Da Porta Nuova ci metti circa 15 minuti con il bus {68} o {68+} fino a Verdi, oppure a piedi lungo via Po. Da Porta Susa il tram {13} porta ad Accademia Albertina in circa 20 minuti."
ultimo_controllo = 2026-12-03
titolo_fermate = "Le fermate vicino alla Mole"
og_image = "og-mole-antonelliana.jpg"
og_alt = "Come arrivare alla Mole Antonelliana con i mezzi GTT: guida di arrivaTO con linee e tempi."
ritorno = """
> La sera le corse si diradano: giovedì 3 dicembre 2026, dopo le 23, il tram 16 CD passa a Mole Antonelliana alle 23:24 e alle 23:54. Controlla il prossimo passaggio in arrivaTO prima di uscire.
"""
in_questi_giorni = """
In via Po e in centro spesso ci sono eventi e lavori: alcune linee possono essere deviate. Gli avvisi aggiornati sono su [gtt.to.it](https://www.gtt.to.it) e, per le linee che segui, anche in arrivaTO.
"""

[[partenza]]
da = "Da Porta Nuova"
minuti = "15"
dopo = "L'ultimo tratto a piedi segue via Montebello. In alternativa: bus {61} da {fermata:1830|Vittorio Emanuele II Cap} fino a {fermata:770|Po}, poi pochi minuti a piedi. A piedi da Porta Nuova sono circa 20 minuti."

[[partenza.tratta]]
modo = "bus"
linee = ["68", "68+"]
sali = "39"
scendi = "3540"

[[partenza.tratta]]
modo = "piedi"
minuti = 5
fino = "alla Mole"

[[partenza]]
da = "Da Porta Susa"
minuti = "20"
dopo = "Vicino alla Mole ferma anche il tram {16 CD} a {fermata:601}."

[[partenza.tratta]]
modo = "piedi"
minuti = 5
scendi = "27"

[[partenza.tratta]]
modo = "tram"
linee = ["13"]
sali = "27"
scendi = "474"

[[partenza.tratta]]
modo = "piedi"
minuti = 5
fino = "alla Mole"

[[ritorno_per]]
per = "Porta Nuova"
come = "Bus {68} o {18} dalla fermata {fermata:3540|Verdi}, oppure a piedi lungo via Po in circa 20 minuti."

[[ritorno_per]]
per = "Porta Susa"
come = "Tram {13} dalla fermata {fermata:474|Accademia Albertina} fino a {fermata:27|XVIII Dicembre}."

[[fermata]]
codice = "601"
[[fermata]]
codice = "638"
[[fermata]]
codice = "5067"
linee = ["24", "93/"]
[[fermata]]
codice = "5068"
linee = ["24", "93/"]
[[fermata]]
codice = "474"
linee = ["13", "13+", "15", "55", "56"]
[[fermata]]
codice = "3540"
linee = ["6", "18", "68", "68+", "STAR 1"]

[[domanda]]
d = "Come si arriva alla Mole Antonelliana con i mezzi?"
r = "La fermata più vicina è Mole Antonelliana (601), con il tram 16 CD. Da Porta Nuova circa 15 minuti con il bus 68 o 68+ fino a Verdi; da Porta Susa circa 20 minuti con il tram 13 fino ad Accademia Albertina."

[[domanda]]
d = "Quanto ci vuole da Porta Nuova alla Mole?"
r = "Circa 15 minuti in bus fino a Verdi e poi a piedi, oppure circa 20 minuti interamente a piedi lungo via Po."

[[domanda]]
d = "Quali linee fermano vicino alla Mole?"
r = "Il tram 16 CD e 16 CS alle fermate Mole Antonelliana, i bus 24 e 93/ nelle fermate omonime su corso San Maurizio, e tram e bus ad Accademia Albertina (13, 15, 55, 56)."

[[domanda]]
d = "Dove compro il biglietto del bus?"
r = "Il biglietto GTT si compra sui canali ufficiali GTT. arrivaTO non vende biglietti."

[riquadri]
linee = ["16 CD", "13", "68"]
fermata = "601"
da_porta_susa = "circa 20 minuti"
da_porta_nuova = "circa 15 minuti"
+++
