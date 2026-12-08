+++
tipo = "luogo"
nome = "Inalpi Arena"
titolo = "Come arrivare all'Inalpi Arena con tram e bus GTT – arrivaTO"
h1 = "Come arrivare all'Inalpi Arena con i mezzi"
descrizione = "Come arrivare all'Inalpi Arena (Palasport Olimpico) di Torino con i mezzi GTT: tram 10 fino a Filadelfia, percorsi da Porta Susa e Porta Nuova, ritorno dopo i concerti, fermate vicine."
categoria = "stadi-e-arene"
zona = "nizza-lingotto"
indirizzo = "Corso Sebastopoli 123, Torino"
coordinate = [45.0415, 7.6477]
risposta = "Prendi il tram {10} direzione Mirafiori Sud e scendi a Filadelfia: da lì sono 5–8 minuti a piedi. Da Porta Susa ci vogliono circa 25 minuti in tutto, da Porta Nuova circa 22 con il {4}."
ultimo_controllo = 2026-12-04
titolo_fermate = "Le fermate vicino all'arena"
og_image = "og-inalpi-arena.jpg"
og_alt = "Come arrivare all'Inalpi Arena con tram e bus GTT: guida di arrivaTO con linee e tempi."
ritorno = """
> Dopo un concerto le corse si diradano: martedì 15 dicembre 2026, dopo le 23:30, il tram 10 parte da Filadelfia alle 23:38, alle 00:03 e alle 00:28. Controlla il prossimo passaggio prima di uscire.
"""
in_questi_giorni = """
Nelle sere di concerto GTT può cambiare le linee della zona: guarda gli avvisi su [gtt.to.it](https://www.gtt.to.it) o in arrivaTO.

![Grafica di arrivaTO: dal 15 al 21 dicembre Anna, Il Volo e Irama all'Inalpi Arena, corso Sebastopoli 123. Dopo il concerto, controlla gli avvisi GTT sulle linee della zona prima di tornare.](inalpi-dicembre-2026.jpg 540x675)
"""

[[partenza]]
da = "Da Porta Susa"
minuti = "25"
dopo = "La fermata {fermata:29} è a pochi passi dalla stazione. Da {fermata:390} all'arena si cammina da 5 a 8 minuti."

[[partenza.tratta]]
modo = "tram"
linee = ["10"]
sali = "29"
scendi = "390"
fermate = 9

[[partenza]]
da = "Da Porta Nuova"
minuti = "22"
dopo = "Il tram impiega circa 15 minuti. A dicembre 2026 Muoversi a Torino indica su questa tratta il bus 4N, con le stesse fermate: in arrivaTO vedi quale passa. In alternativa: bus {58/} dalla fermata {fermata:252} fino a {fermata:376}, poi tram {10} fino a {fermata:390}."

[[partenza.tratta]]
modo = "tram"
linee = ["4"]
sali = "3492"
scendi = "2533"

[[partenza.tratta]]
modo = "piedi"
minuti = 5
fino = "all'arena"

[[partenza]]
da = "Dal centro (piazza Castello)"
minuti = "35"

[[partenza.tratta]]
modo = "bus"
linee = ["56"]
sali = "472"
scendi = "27"

[[partenza.tratta]]
modo = "tram"
linee = ["10"]
sali = "27"
scendi = "390"

[[ritorno_per]]
per = "Porta Susa"
come = "Tram {10} dalla fermata {fermata:391}, direzione piazza Statuto: in 9 fermate sei a {fermata:29|Questura}, vicino a Porta Susa."

[[ritorno_per]]
per = "Porta Nuova"
come = "Tram {4} dalla fermata {fermata:2534|Filadelfia} (2534), direzione Falchera."

[[fermata]]
codice = "390"
[[fermata]]
codice = "391"
[[fermata]]
codice = "388"
[[fermata]]
codice = "389"
[[fermata]]
codice = "2533"
linee = ["4", "92"]
[[fermata]]
codice = "2534"
[[fermata]]
codice = "3135"
[[fermata]]
codice = "3136"

[[domanda]]
d = "Come si arriva all'Inalpi Arena con i mezzi?"
r = "Il modo più semplice è il tram 10 direzione Mirafiori Sud fino alla fermata Filadelfia, poi 5–8 minuti a piedi. Da Porta Susa sono circa 25 minuti in tutto."

[[domanda]]
d = "Come arrivo all'Inalpi Arena da Porta Nuova?"
r = "Con il 4 direzione Mirafiori Sud dalla fermata Porta Nuova (3492) fino a Filadelfia (2533), poi 5 minuti a piedi: circa 22 minuti in tutto."

[[domanda]]
d = "Come torno dopo un concerto all'Inalpi Arena?"
r = "Tram 10 dalla fermata Filadelfia (391), direzione piazza Statuto, fino a Questura, vicino a Porta Susa. Martedì 15 dicembre 2026, dopo le 23:30, parte alle 23:38, alle 00:03 e alle 00:28. Per Porta Nuova c'è il 4 dalla fermata Filadelfia (2534), direzione Falchera."

[[domanda]]
d = "Quali linee passano vicino all'Inalpi Arena?"
r = "Il tram 10 e il bus 91 alle fermate Filadelfia e Sebastopoli, i bus 17 e 17/ alla fermata Agnelli Est."

[[domanda]]
d = "Dove compro il biglietto del bus?"
r = "Il biglietto GTT si compra sui canali ufficiali GTT. arrivaTO non vende biglietti."

# Riquadri in cima alla guida: sintesi di quello che dice la scheda, niente di nuovo.
[riquadri]
linee = ["10", "4"]
fermata = "390"
da_porta_susa = "circa 25 minuti"
da_porta_nuova = "circa 22 minuti"
+++
