+++
tipo = "luogo"
nome = "Porta Palazzo"
titolo = "Come arrivare a Porta Palazzo con tram e bus GTT – arrivaTO"
h1 = "Come arrivare a Porta Palazzo con i mezzi"
descrizione = "Come arrivare a Porta Palazzo, il mercato di Torino, con i mezzi GTT: tram 4 da Porta Nuova, bus da Porta Susa, fermate Porta Palazzo Nord e Sud, ritorno."
categoria = "piazze-e-mercati"
zona = "centro"
indirizzo = "Piazza della Repubblica, Torino"
coordinate = [45.0768, 7.6826]
risposta = "Da Porta Nuova prendi il tram {4} fino a {fermata:84|Porta Palazzo Nord}: circa 15 minuti in tutto. Da Porta Susa il bus {51} da Bolzano Cap arriva alla stessa fermata in circa 15–20 minuti."
ultimo_controllo = 2026-12-03
titolo_fermate = "Le fermate a Porta Palazzo"
og_image = "og-porta-palazzo.jpg"
og_alt = "Come arrivare a Porta Palazzo con tram e bus GTT: guida di arrivaTO con linee e tempi."
ritorno = """
> Giovedì 3 dicembre 2026, dopo le 23, da Porta Palazzo Sud il tram 4 passa alle 23:03, alle 23:23 e alle 23:48; il bus 51 alle 23:18 e alle 23:53. Controlla il prossimo passaggio prima di lasciare il mercato.
"""
in_questi_giorni = """
Il mercato del sabato e le fiere in piazza della Repubblica possono cambiare la viabilità intorno alle fermate. Gli avvisi aggiornati sono su [gtt.to.it](https://www.gtt.to.it) e in arrivaTO.
"""

[[partenza]]
da = "Da Porta Nuova"
minuti = "15"
dopo = "Dalla fermata al mercato sono un paio di minuti a piedi."

[[partenza.tratta]]
modo = "tram"
linee = ["4"]
sali = "253"
scendi = "84"

[[partenza]]
da = "Da Porta Susa"
minuti = "15–20"
dopo = "Prima vai a piedi fino a {fermata:1118|Bolzano Cap}, in pochi minuti. In alternativa: bus {STAR 2} da {fermata:4109|Bolzano Cap} fino a Corte d'Appello, poi a piedi verso la piazza."

[[partenza.tratta]]
modo = "bus"
linee = ["51"]
sali = "1118"
scendi = "84"

[[ritorno_per]]
per = "Porta Nuova"
come = "Tram {4} dalla fermata {fermata:200|Porta Palazzo Sud}."

[[ritorno_per]]
per = "Porta Susa"
come = "Bus {51} o {8} da {fermata:200} direzione Porta Susa / XVIII Dicembre."

[[fermata]]
codice = "84"
[[fermata]]
codice = "200"
linee = ["4", "8", "11", "19", "27", "51", "92"]
[[fermata]]
codice = "199"
[[fermata]]
codice = "201"
[[fermata]]
codice = "202"
[[fermata]]
codice = "240"
linee = ["4", "11", "19", "50", "51", "92"]

[[domanda]]
d = "Come si arriva a Porta Palazzo con i mezzi?"
r = "Da Porta Nuova il tram 4 fino a Porta Palazzo Nord (84), circa 15 minuti. Da Porta Susa il bus 51 da Bolzano Cap arriva alla stessa fermata."

[[domanda]]
d = "Quali linee fermano a Porta Palazzo?"
r = "Alle fermate Porta Palazzo Nord e Sud passano tram 4 e bus 8, 11, 19, 27, 51 e 92; a Porta Palazzo Est e Ovest passano anche il tram 3 e il 16 CD / 16 CS."

[[domanda]]
d = "Come torno in stazione dal mercato?"
r = "Tram 4 da Porta Palazzo Sud verso Porta Nuova. Per Porta Susa: bus 51 o 8 dalla stessa zona, direzione Porta Susa / XVIII Dicembre."

[[domanda]]
d = "Dove compro il biglietto del bus?"
r = "Il biglietto GTT si compra sui canali ufficiali GTT. arrivaTO non vende biglietti."

[riquadri]
linee = ["4", "11", "51"]
fermata = "84"
da_porta_susa = "15–20 minuti"
da_porta_nuova = "circa 15 minuti"
+++
