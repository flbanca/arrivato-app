+++
tipo = "luogo"
nome = "Basilica di Superga"
titolo = "Come arrivare alla Basilica di Superga con i mezzi GTT – arrivaTO"
h1 = "Come arrivare alla Basilica di Superga con i mezzi"
descrizione = "Come arrivare alla Basilica di Superga con i mezzi GTT: bus 61 o tram 15 fino a Sassi-Superga, poi bus 79/ o tranvia Sassi-Superga (SPX) fino alla basilica, tempi e ritorno."
categoria = "musei"
zona = "nord-est"
indirizzo = "Strada della Basilica di Superga 73, Torino"
coordinate = [45.0808, 7.7675]
risposta = "Da Porta Nuova prendi il bus {61} fino a {fermata:589|Sassi-Superga}, poi il bus {79/} (o la tranvia {SPX}) da {fermata:2685|Sassi Cap} fino a {fermata:2691|Basilica di Superga Cap}: in tutto circa 45–60 minuti."
ultimo_controllo = 2026-12-03
titolo_fermate = "Le fermate per Superga"
og_image = "og-basilica-di-superga.jpg"
og_alt = "Come arrivare alla Basilica di Superga con i mezzi GTT: guida di arrivaTO con linee e tempi."
ritorno = """
Dalla fermata {fermata:2691|Basilica di Superga Cap} riprendi il bus {79/} o la {SPX} fino a {fermata:2685|Sassi Cap}. Da Sassi-Superga il bus {61} o il tram {15} riportano verso il centro e Porta Nuova.

> La sera il {79/} e la tranvia verso la basilica si fermano prima: giovedì 3 dicembre 2026, dopo le 23, a Sassi Cap non risultavano più partenze verso Superga. Controlla gli orari in arrivaTO prima di salire.
"""
in_questi_giorni = """
Con neve, vento o lavori sulla collina il {79/} e la tranvia Sassi-Superga possono essere sospesi o limitati. Controlla gli avvisi su [gtt.to.it](https://www.gtt.to.it) e in arrivaTO prima di partire.
"""

[[partenza]]
da = "Da Porta Nuova"
tempo = "45–60 minuti"
passi = [
  "Bus {61} da {fermata:1830|Vittorio Emanuele II Cap} fino a {fermata:589|Sassi-Superga}.",
  "A piedi fino a {fermata:2685|Sassi Cap}, un paio di minuti.",
  "Bus {79/} o tranvia {SPX} fino a {fermata:2691|Basilica di Superga Cap}.",
]

[[partenza]]
da = "Da Porta Susa"
tempo = "circa 60–80 minuti"
passi = [
  "Bus {56} fino a {fermata:471|Castello}, poi tram {15} fino a {fermata:589|Sassi-Superga}.",
  "Bus {79/} o {SPX} da {fermata:2685|Sassi Cap} fino a {fermata:2691}.",
]
dopo = "In alternativa: raggiungi prima Porta Nuova in metro e segui il percorso da lì."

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
r = "Si arriva a Sassi-Superga con il bus 61 o il tram 15, poi si sale con il bus 79/ o la tranvia Sassi-Superga (SPX) fino al capolinea Basilica di Superga Cap. Da Porta Nuova calcola 45–60 minuti."

[[domanda]]
d = "C'è la funicolare o la tranvia?"
r = "Sì: la linea SPX è la tranvia Sassi-Superga. Alternativa GTT sulla stessa tratta è il bus 79/. Entrambe partono da Sassi Cap (2685)."

[[domanda]]
d = "Si può andare la sera tardi?"
r = "Di solito no fino a tardi: dopo le 23 le partenze da Sassi verso la basilica possono essere finite. Controlla gli orari del 79/ e della SPX in arrivaTO prima di salire."

[[domanda]]
d = "Dove compro il biglietto del bus?"
r = "Il biglietto GTT si compra sui canali ufficiali GTT. arrivaTO non vende biglietti. Per la tranvia Sassi-Superga verifica tariffe e orari sul sito GTT."

[riquadri]
linee = ["61", "15", "79/"]
fermata = "2691"
da_porta_susa = "circa 60–80 minuti"
da_porta_nuova = "45–60 minuti"
+++
