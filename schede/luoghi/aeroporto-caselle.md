+++
tipo = "luogo"
nome = "Aeroporto di Caselle"
titolo = "Dall'aeroporto di Torino Caselle al centro: treno e bus – arrivaTO"
h1 = "Dall'aeroporto di Torino Caselle al centro"
descrizione = "Come andare dall'aeroporto di Torino Caselle al centro e a Porta Nuova: treno SFM A fino a Porta Susa, bus fino a piazza Carlo Felice, tempi, corse serali, fermata GTT 14416."
categoria = "stazioni-e-aeroporto"
zona = "fuori-torino"
indirizzo = "Aeroporto di Torino Caselle, Caselle Torinese"
coordinate = [45.1927, 7.6429]
risposta = "Il treno SFM A porta a Torino Porta Susa in circa 40 minuti. Il bus per Torino ferma a Porta Susa dopo circa 30 minuti e arriva in piazza Carlo Felice, davanti a Porta Nuova, in circa 45."
ultimo_controllo = 2026-11-27
titolo_fermate = "La fermata all'aeroporto"
og_image = "og-aeroporto-caselle.jpg"
og_alt = "Dall'aeroporto di Torino Caselle al centro: treno e bus: guida di arrivaTO con linee e tempi."
ritorno = """
Lo stesso bus parte da **piazza Carlo Felice** (Porta Nuova) e ferma a Porta Susa, in corso Bolzano. Martedì 2 dicembre 2026, per esempio, parte alle 7:15 e alle 7:30 la mattina, alle 22:30 e alle 23:00 la sera. In treno, la linea **SFM A** parte da **Porta Susa**.

La sera c'è anche il bus extraurbano GTT {3329} dall'autostazione di corso Bolzano, a Porta Susa, fino a **Caselle (aerostazione)**.

La fermata dei bus GTT all'aeroporto si chiama **Caselle (aerostazione)**, codice **14416**: ci passano le linee extraurbane {3329}, {3382} e {3971}. In arrivaTO la cerchi con il codice per vedere i prossimi passaggi.
"""
in_questi_giorni = """
Scioperi e lavori sulla linea ferroviaria cambiano gli orari del treno: controlla gli avvisi del gestore prima di partire. Gli avvisi GTT sono su [gtt.to.it](https://www.gtt.to.it).
"""

# Invito in fondo: senza linea (il 3329 è solo serale).
cta_linea = ""

[[partenza]]
da = "In treno"
tempo = "circa 40 minuti fino a Porta Susa"
passi = [
  "Dall'aerostazione a piedi fino alla stazione ferroviaria **Torino Aeroporto di Caselle**.",
  "Treno della linea **SFM A** (Trenitalia) fino a **Torino Porta Susa**.",
  "Per Porta Nuova: metro {M1} dalla stazione di Porta Susa, direzione Bengasi.",
]

[[partenza]]
da = "In bus"
tempo = "30–45 minuti"
passi = [
  "Il bus per Torino parte dalla fermata dei bus dell'aeroporto, ferma a **Porta Susa** (corso Bolzano) dopo circa 30 minuti e arriva in **piazza Carlo Felice**, davanti alla stazione di Porta Nuova, dopo circa 45. Di giorno passa ogni 15–30 minuti.",
]
dopo = "Treno e bus dell'aeroporto hanno biglietti propri, diversi dal biglietto urbano GTT. Gli orari cambiano nei festivi: controllali sui siti ufficiali prima di partire."

[[fermata]]
codice = "14416"
# Solo linee extraurbane GTT con poche corse: il collegamento vero è il treno o il bus per Torino (vedi le domande).
poche_corse = true

[[domanda]]
d = "Come si va dall'aeroporto di Torino Caselle al centro?"
r = "Con il treno SFM A fino a Torino Porta Susa, circa 40 minuti, oppure con il bus per Torino che ferma a Porta Susa (corso Bolzano) e arriva in piazza Carlo Felice, davanti a Porta Nuova: 30–45 minuti."

[[domanda]]
d = "Quanto ci vuole dall'aeroporto a Porta Nuova?"
r = "Circa 45 minuti con il bus diretto fino a piazza Carlo Felice. Con il treno scendi a Porta Susa e prendi la metro fino a Porta Nuova: 45–50 minuti in tutto."

[[domanda]]
d = "Il biglietto GTT vale per l'aeroporto?"
r = "Il treno e il bus per l'aeroporto hanno biglietti e tariffe propri, diversi dal biglietto urbano GTT: controllali sui siti ufficiali del gestore prima di partire."

[[domanda]]
d = "Ci sono collegamenti la sera tardi?"
r = "Sì. Martedì 2 dicembre 2026, per esempio, il bus dall'aeroporto per Torino parte alle 23:00, alle 23:30 e a mezzanotte. Gli orari cambiano nei giorni festivi: controllali prima di partire."

[[domanda]]
d = "arrivaTO calcola il percorso dall'aeroporto?"
r = "Non ancora: oggi arrivaTO calcola i percorsi con bus, tram e metro GTT, e il collegamento con l'aeroporto è soprattutto treno e bus di altri gestori. Puoi però cercare la fermata Caselle (aerostazione), codice 14416, per i bus extraurbani GTT."

# Riquadri in cima alla guida: sintesi di quello che dice la scheda, niente di nuovo.
[riquadri]
linee = ["3329", "3382", "3971"]
fermata = "14416"
da_porta_susa = "circa 30 minuti"
da_porta_nuova = "circa 45 minuti"
+++
