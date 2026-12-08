+++
tipo = "luogo"
nome = "Ospedale Molinette"
titolo = "Come arrivare all'ospedale Molinette con metro e bus GTT – arrivaTO"
h1 = "Come arrivare all'ospedale Molinette con i mezzi"
descrizione = "Come arrivare all'ospedale Molinette (Città della Salute) di Torino con i mezzi GTT: metro M1 fino a Carducci, bus 67 e 18, fermate Molinette e Molinette Est, ritorno."
categoria = "universita-e-ospedali"
zona = "nizza-lingotto"
indirizzo = "Corso Bramante 88, Torino"
coordinate = [45.0415, 7.6738]
risposta = "Da Porta Nuova prendi la metro {M1} direzione Bengasi e scendi a Carducci: da lì sono circa 5 minuti a piedi. In tutto circa 15 minuti. Da Porta Susa la stessa metro, dalla fermata Porta Susa, ci mette circa 20 minuti."
ultimo_controllo = 2026-12-03
titolo_fermate = "Le fermate alle Molinette"
og_image = "og-ospedale-molinette.jpg"
og_alt = "Come arrivare all'ospedale Molinette con metro e bus GTT: guida di arrivaTO con linee e tempi."
ritorno = ""
in_questi_giorni = """
Accessi e cantieri intorno alla Città della Salute possono allungare il tratto a piedi dalla metro. Gli avvisi sulle linee sono su [gtt.to.it](https://www.gtt.to.it) e in arrivaTO.
"""

[[partenza]]
da = "Da Porta Nuova"
minuti = "15"
dopo = "La metro va presa in direzione Bengasi. In alternativa: bus {67} da {fermata:39} fino a {fermata:2058|Molinette Est}."

[[partenza.tratta]]
modo = "metro"
linee = ["M1"]
sali = "8224"
scendi = "8228"

[[partenza.tratta]]
modo = "piedi"
minuti = 5
fino = "all'ospedale"

[[partenza]]
da = "Da Porta Susa"
minuti = "20"
dopo = "La metro va presa in direzione Bengasi."

[[partenza.tratta]]
modo = "metro"
linee = ["M1"]
sali = "8221"
scendi = "8228"

[[partenza.tratta]]
modo = "piedi"
minuti = 5
fino = "all'ospedale"

[[ritorno_per]]
per = "Porta Nuova"
come = "Metro {M1} dalla fermata {fermata:8228|Metro Carducci} verso Fermi / Porta Nuova. In superficie: bus {67} dalla fermata {fermata:2058|Molinette Est} verso Porta Nuova, oppure bus {18} dalla fermata {fermata:68|Molinette Ovest}."

[[fermata]]
codice = "8228"
[[fermata]]
codice = "2058"
[[fermata]]
codice = "2057"
[[fermata]]
codice = "68"
linee = ["17", "17/", "18", "24", "35"]
[[fermata]]
codice = "1238"
[[fermata]]
codice = "1237"

[[domanda]]
d = "Come si arriva alle Molinette con i mezzi?"
r = "Il modo più semplice è la metro M1 fino a Carducci, poi circa 5 minuti a piedi. Da Porta Nuova sono circa 15 minuti in tutto; da Porta Susa circa 20."

[[domanda]]
d = "Quali bus passano all'ospedale Molinette?"
r = "A Molinette Est passano 42 e 67; a Molinette Ovest 17, 17/, 18, 24 e 35; alle fermate Molinette / Ospedale Molinette anche 45, 45/, 47 e 66."

[[domanda]]
d = "La metro arriva davanti all'ingresso?"
r = "No: scendi a Metro Carducci (8228) e cammina circa 5 minuti. Controlla l'ingresso indicato sulla convocazione o sul sito dell'ospedale."

[[domanda]]
d = "Dove compro il biglietto del bus?"
r = "Il biglietto GTT si compra sui canali ufficiali GTT. arrivaTO non vende biglietti."

[riquadri]
linee = ["M1", "67", "18"]
fermata = "8228"
da_porta_susa = "circa 20 minuti"
da_porta_nuova = "circa 15 minuti"
+++
