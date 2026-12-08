+++
tipo = "luogo"
nome = "Basilica di Superga"
titolo = "Come arrivare alla Basilica di Superga con i mezzi GTT – arrivaTO"
h1 = "Come arrivare alla Basilica di Superga con i mezzi"
descrizione = "Come arrivare alla Basilica di Superga con i mezzi GTT: bus 61 o tram 15 fino a Sassi-Superga, poi bus 79/ fino alla basilica, tempi e ritorno."
categoria = "musei"
zona = "nord-est"
indirizzo = "Strada della Basilica di Superga 73, Torino"
coordinate = [45.0808, 7.7675]
risposta = "Da Porta Nuova prendi il bus {61} fino a {fermata:589|Sassi-Superga}, poi il bus {79/} da {fermata:2685|Sassi Cap} fino a {fermata:2691|Basilica di Superga Cap}: in tutto circa 65–70 minuti."
ultimo_controllo = 2026-12-04
titolo_fermate = "Le fermate per Superga"
og_image = "og-basilica-di-superga.jpg"
og_alt = "Come arrivare alla Basilica di Superga con i mezzi GTT: guida di arrivaTO con linee e tempi."
ritorno = """
> La sera il {79/} verso la basilica si ferma prima: giovedì 3 dicembre 2026, dopo le 23, a Sassi Cap non risultavano più partenze verso Superga. Controlla gli orari in arrivaTO prima di salire.
"""
in_questi_giorni = """
Con neve, vento o lavori sulla collina il {79/} può essere sospeso o limitato. Controlla gli avvisi su [gtt.to.it](https://www.gtt.to.it) e in arrivaTO prima di partire.
"""

[[partenza]]
da = "Da Porta Nuova"
minuti = "65–70"
dopo = "Il bus {79/} da Sassi alla basilica impiega circa 12 minuti."

[[partenza.tratta]]
modo = "bus"
linee = ["61"]
sali = "1830"
scendi = "589"

[[partenza.tratta]]
modo = "piedi"
minuti = 2
scendi = "2685"

[[partenza.tratta]]
modo = "bus"
linee = ["79/"]
sali = "2685"
scendi = "2691"

[[partenza]]
da = "Da Porta Susa"
minuti = "60"

[[partenza.tratta]]
modo = "piedi"
minuti = 10
scendi = "2010"

[[partenza.tratta]]
modo = "tram"
linee = ["15"]
sali = "2010"
scendi = "589"

[[partenza.tratta]]
modo = "bus"
linee = ["79/"]
sali = "2685"
scendi = "2691"

[[ritorno_per]]
per = "il centro e Porta Nuova"
come = "Dalla fermata {fermata:2691|Basilica di Superga Cap} riprendi il bus {79/} fino a {fermata:2685|Sassi Cap}. Da Sassi-Superga il bus {61} o il tram {15} riportano verso il centro e Porta Nuova."

[[fermata]]
codice = "2691"
[[fermata]]
codice = "2685"
[[fermata]]
codice = "589"
linee = ["15", "61", "68"]
[[fermata]]
codice = "590"
linee = ["15", "61", "68"]
[[fermata]]
codice = "2630"

[[domanda]]
d = "Come si arriva alla Basilica di Superga con i mezzi?"
r = "Si arriva a Sassi-Superga con il bus 61 o il tram 15, poi si sale con il bus 79/ fino al capolinea Basilica di Superga Cap. Da Porta Nuova calcola 65–70 minuti."

[[domanda]]
d = "Si può andare la sera tardi?"
r = "Di solito no fino a tardi: dopo le 23 le partenze da Sassi verso la basilica possono essere finite. Controlla gli orari del 79/ in arrivaTO prima di salire."

[[domanda]]
d = "Dove compro il biglietto del bus?"
r = "Il biglietto GTT si compra sui canali ufficiali GTT. arrivaTO non vende biglietti."

[riquadri]
linee = ["61", "15", "79/"]
fermata = "2691"
da_porta_susa = "circa 60 minuti"
da_porta_nuova = "circa 65–70 minuti"
+++
