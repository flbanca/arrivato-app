+++
tipo = "luogo"
nome = "Parco del Valentino"
titolo = "Come arrivare al Parco del Valentino con tram e bus GTT – arrivaTO"
h1 = "Come arrivare al Parco del Valentino con i mezzi"
descrizione = "Come arrivare al Parco del Valentino di Torino con i mezzi GTT: tram 9 da Porta Nuova fino a Valentino, percorsi da Porta Susa, fermate vicine, ritorno."
categoria = "parchi"
zona = "san-salvario"
indirizzo = "Viale Virgilio, Torino"
coordinate = [45.0535, 7.6865]
risposta = "Da Porta Nuova prendi il tram {9} fino a {fermata:610|Valentino}: circa 15 minuti in tutto, a piedi compresi. Da Porta Susa conviene la metro {M1} fino a Marconi e poi circa 10 minuti a piedi, oppure il tram {9} da Vinzaglio."
ultimo_controllo = 2026-12-03
titolo_fermate = "Le fermate al Valentino"
og_image = "og-parco-del-valentino.jpg"
og_alt = "Come arrivare al Parco del Valentino con tram e bus GTT: guida di arrivaTO con linee e tempi."
ritorno = ""
in_questi_giorni = """
Durante fiere, concerti al Castello del Valentino o eventi sul Po alcune linee in corso Massimo d'Azeglio possono essere deviate. Gli avvisi aggiornati sono su [gtt.to.it](https://www.gtt.to.it) e in arrivaTO.
"""

[[partenza]]
da = "Da Porta Nuova"
minuti = "15"
dopo = "In alternativa: bus {67} da {fermata:39} fino a Marconi, poi a piedi verso il parco."

[[partenza.tratta]]
modo = "tram"
linee = ["9"]
sali = "39"
scendi = "610"

[[partenza.tratta]]
modo = "piedi"
minuti = 5
fino = "all'ingresso del parco"

[[partenza]]
da = "Da Porta Susa"
minuti = "20–30"
dopo = "La metro va presa in direzione Bengasi. In alternativa: a piedi fino a Vinzaglio e tram {9} fino a {fermata:610|Valentino}."

[[partenza.tratta]]
modo = "metro"
linee = ["M1"]
sali = "8221"
scendi = "8225"

[[partenza.tratta]]
modo = "piedi"
minuti = 10
fino = "al parco"

[[ritorno_per]]
per = "Porta Nuova"
come = "Tram {9} dalla fermata {fermata:629|Valentino} verso Porta Nuova / Statuto."

[[ritorno_per]]
per = "Porta Susa"
come = "Lo stesso tram {9} fino a Vinzaglio o XVIII Dicembre, oppure a piedi fino a {fermata:8225|Metro Marconi} e metro {M1}."

[[fermata]]
codice = "610"
[[fermata]]
codice = "629"
[[fermata]]
codice = "3402"
[[fermata]]
codice = "8225"

[[domanda]]
d = "Come si arriva al Parco del Valentino con i mezzi?"
r = "Da Porta Nuova il tram 9 fino alla fermata Valentino, poi pochi minuti a piedi: circa 15 minuti in tutto. Da Porta Susa la metro M1 fino a Marconi e circa 10 minuti a piedi."

[[domanda]]
d = "Quali linee passano al Valentino?"
r = "Alle fermate Valentino passano il tram 9 e i tram 16 CD / 16 CS; sulla sponda del parco ferma anche lo STAR 2."

[[domanda]]
d = "Si può arrivare in metro?"
r = "Sì, scendendo a Metro Marconi (8225) e camminando circa 10 minuti verso il Po e viale Virgilio."

[[domanda]]
d = "Dove compro il biglietto del bus?"
r = "Il biglietto GTT si compra sui canali ufficiali GTT. arrivaTO non vende biglietti."

[riquadri]
linee = ["9", "16 CD", "M1"]
fermata = "610"
da_porta_susa = "20–30 minuti"
da_porta_nuova = "circa 15 minuti"
+++
