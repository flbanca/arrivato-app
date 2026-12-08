+++
tipo = "luogo"
nome = "Museo Nazionale dell'Automobile"
titolo = "Come arrivare al Museo dell'Automobile con metro e bus GTT – arrivaTO"
h1 = "Come arrivare al Museo dell'Automobile con i mezzi"
descrizione = "Come arrivare al Museo Nazionale dell'Automobile (MAUTO) di Torino con i mezzi GTT: metro M1 fino a Lingotto, bus 45 e 63/, fermata Mauto, ritorno."
categoria = "musei"
zona = "nizza-lingotto"
indirizzo = "Corso Unità d'Italia 40, Torino"
coordinate = [45.0318, 7.6740]
risposta = "Da Porta Nuova prendi la metro {M1} direzione Bengasi e scendi a Lingotto: da lì sono circa 10 minuti a piedi. In tutto circa 20–25 minuti. La fermata bus più vicina è {fermata:3764|Mauto}, con le linee {45} e {63/}."
ultimo_controllo = 2026-12-03
titolo_fermate = "Le fermate al Museo dell'Automobile"
og_image = "og-museo-automobile.jpg"
og_alt = "Come arrivare al Museo dell'Automobile con metro e bus GTT: guida di arrivaTO con linee e tempi."
ritorno = """
> Giovedì 3 dicembre 2026, dopo le 23, alla fermata Mauto il 63/ passa alle 23:27 e a mezzanotte; il 45 alle 23:33. Controlla il prossimo passaggio prima di uscire dal museo.
"""
in_questi_giorni = """
Durante saloni e eventi al Lingotto il tratto a piedi dalla metro può essere più affollato. Gli avvisi GTT sono su [gtt.to.it](https://www.gtt.to.it) e in arrivaTO.
"""

[[partenza]]
da = "Da Porta Nuova"
minuti = "20–25"
dopo = "La metro va presa in direzione Bengasi. Dalla metro al museo si cammina lungo corso Unità d'Italia. In alternativa: bus fino a {fermata:3764|Mauto} (linee {45} o {63/}), se parti già dalla zona sud."

[[partenza.tratta]]
modo = "metro"
linee = ["M1"]
sali = "8224"
scendi = "8230"

[[partenza.tratta]]
modo = "piedi"
minuti = 10
fino = "al museo"

[[partenza]]
da = "Da Porta Susa"
minuti = "30"
dopo = "La metro va presa in direzione Bengasi."

[[partenza.tratta]]
modo = "metro"
linee = ["M1"]
sali = "8221"
scendi = "8230"

[[partenza.tratta]]
modo = "piedi"
minuti = 10
fino = "al museo"

[[ritorno_per]]
per = "Porta Nuova"
come = "Metro {M1} dalla fermata {fermata:8230|Metro Lingotto} verso Fermi / Porta Nuova: per il centro conviene tornare in metro."

[[ritorno_per]]
per = "Lingotto e Mirafiori"
come = "In bus, dalla fermata {fermata:3764|Mauto} le linee {45} e {63/} collegano la zona Lingotto e Mirafiori."

[[fermata]]
codice = "3764"
[[fermata]]
codice = "8230"
[[fermata]]
codice = "912"
linee = ["18", "24", "34", "35"]
[[fermata]]
codice = "3070"
linee = ["45", "45/", "63/"]

[[domanda]]
d = "Come si arriva al Museo dell'Automobile con i mezzi?"
r = "Metro M1 fino a Lingotto, poi circa 10 minuti a piedi lungo corso Unità d'Italia. Da Porta Nuova sono 20–25 minuti in tutto; da Porta Susa circa 30. La fermata bus più vicina è Mauto (3764)."

[[domanda]]
d = "Quali linee passano vicino al museo?"
r = "Alla fermata Mauto passano i bus 45, 45/ e 63/. Vicino ci sono anche Metro Lingotto (M1) e le fermate Lingotto e Ospedale Cto."

[[domanda]]
d = "Quanto si cammina dalla metro?"
r = "Da Metro Lingotto al museo sono circa 800–900 metri, intorno ai 10 minuti a passo tranquillo."

[[domanda]]
d = "Dove compro il biglietto del bus?"
r = "Il biglietto GTT si compra sui canali ufficiali GTT. arrivaTO non vende biglietti."

[riquadri]
linee = ["M1", "45", "63/"]
fermata = "3764"
da_porta_susa = "circa 30 minuti"
da_porta_nuova = "20–25 minuti"
+++
