+++
# MODELLO DI SCHEDA LUOGO. Per creare una guida nuova:
# 1. Su GitHub apri la cartella schede/luoghi, poi «Add file» › «Create new file».
# 2. Nome del file: minuscolo con trattini, per esempio museo-del-cinema.md. Diventa l'indirizzo
#    https://arriva-to.it/come-arrivare/museo-del-cinema.html e non si cambia più.
# 3. Copia qui sotto tutto questo modello, compila e scegli «Create a new branch» › «Propose changes».
# 4. I controlli sulla pull request ti dicono in italiano cosa manca o cosa non va.
# Le righe che iniziano con # sono commenti: puoi lasciarle o cancellarle.
#
# Come si scrivono i testi (vale per risposta, ritorno, passi, domande e simili):
#   {72}                       linea 72: il sito la mostra in evidenza. Deve esistere nel GTFS.
#   {fermata:1197}             fermata 1197, con il nome e il codice presi dal GTFS.
#   {fermata:1197|Nome}        fermata 1197, ma con il nome «Nome» al posto di quello del GTFS.
#   **parola**                 grassetto.
#   [testo](https://…)         link: l'indirizzo deve iniziare con https://.
#   > nota                     una riga che inizia con «> » diventa una nota evidenziata (in ritorno e in_questi_giorni).
#   - voce                     righe che iniziano con «- » diventano un elenco (in ritorno e in_questi_giorni).
#   ![alt](file.jpg 540x675)   immagine, in ritorno o in_questi_giorni: va da sola in un paragrafo.
#                              540x675 sono larghezza e altezza in pixel; il nome del file è minuscolo con trattini.
#
# Il testo dopo la seconda riga +++ non viene mostrato nella pagina: lascialo vuoto.
#
# Le fermate della tabella e le linee vengono dal GTFS: se il codice o la linea non esistono, il controllo si ferma e dice quale.
# Un campo che non è in questo modello viene rifiutato: così un refuso non finisce pubblicato.

# Tipo di scheda: lascia "luogo" così com'è.
tipo = "luogo"

# Nome del luogo, come lo chiamano i torinesi (testo libero).
nome = "Allianz Stadium"

# Titolo della pagina, quello che vede chi cerca su Google. Di solito «Come arrivare a … con bus e tram GTT – arrivaTO».
titolo = "Come arrivare all'Allianz Stadium con bus e tram GTT – arrivaTO"

# Titolo grande in cima alla pagina (testo libero).
h1 = "Come arrivare all'Allianz Stadium con i mezzi"

# Descrizione per i motori di ricerca, una o due frasi con linee e zona.
descrizione = "Come arrivare all'Allianz Stadium (Juventus Stadium) di Torino con i mezzi GTT: bus 72 da Porta Susa, percorsi da Porta Nuova e dal centro, ritorno dopo la partita, fermate vicine."

# Categoria: una delle voci sotto, scritta esattamente così.
#   "stadi-e-arene"          Stadi e arene
#   "musei"                  Musei
#   "stazioni-e-aeroporto"   Stazioni e aeroporto
#   "piazze-e-mercati"       Piazze e mercati
#   "teatri-e-concerti"      Teatri e concerti
#   "parchi"                 Parchi
#   "universita-e-ospedali"  Università e ospedali
categoria = "stadi-e-arene"

# Zona: una delle voci sotto, scritta esattamente così.
#   "centro"        Centro e Crocetta
#   "san-salvario"  San Salvario, Cavoretto e Borgo Po
#   "santa-rita"    Santa Rita e Mirafiori Nord
#   "mirafiori-sud" Mirafiori Sud
#   "nord-ovest"    Vallette, Madonna di Campagna e Borgo Vittoria
#   "nord-est"      Barriera di Milano, Regio Parco e Barca
#   "ovest"         San Paolo, Cenisia, Pozzo Strada e Parella
#   "nizza-lingotto" Nizza Millefonti, Lingotto e Filadelfia
#   "fuori-torino"  Fuori Torino
zona = "nord-ovest"

# Indirizzo com'è scritto sulle insegne o su Google Maps (testo libero).
indirizzo = "Corso Gaetano Scirea 50, Torino"

# Coordinate [latitudine, longitudine] in gradi decimali, nell'ordine giusto: prima la latitudine.
coordinate = [45.1096, 7.6452]

# Risposta breve in una frase: la prima cosa che legge chi chiede all'assistente AI o a Google.
# Per le fermate usa i segnaposto: {72} è una linea, {fermata:1197} è una fermata con il suo nome e codice,
# {fermata:1197|Porta Susa Cap} è la stessa fermata con un nome diverso da quello del GTFS.
risposta = "Da Porta Susa prendi il bus {72} o {72/} al capolinea Porta Susa Cap: in circa 40 minuti, a piedi compresi, sei allo stadio. Da Porta Nuova calcola 45–50 minuti con un cambio."

# Data dell'ultimo controllo, in formato AAAA-MM-GG (per esempio 2026-11-27). Aggiornala quando rileggi la guida.
ultimo_controllo = 2026-11-27

# Titolo della tabella delle fermate vicine (testo libero).
titolo_fermate = "Le fermate vicino allo stadio"

# Immagine per le anteprime in chat e sui social: il nome del file, per esempio og-allianz-stadium.jpg.
og_image = "og-allianz-stadium.jpg"

# Testo alternativo dell'immagine di anteprima: descrive la foto a chi non la vede.
og_alt = "Come arrivare all'Allianz Stadium con bus e tram GTT: guida di arrivaTO con linee e tempi."

# Ritorno: come tornare indietro. Testo libero su più righe, tra virgolette triple.
# Segnaposto come sopra, grassetto con **parola**, link con [testo](https://…) (solo https), nota con > all'inizio della riga.
# Facoltativo se c'è [[ritorno_per]]: in quel caso qui vanno solo le note (la sera, i giorni di partita).
ritorno = """
Bus {72} dalla fermata {fermata:2444}, direzione Porta Susa: circa 35 minuti fino a {fermata:29|Questura}, vicino alla stazione di Porta Susa. Per Porta Nuova scendi a {fermata:2436} e prendi il tram {9}.

> La sera le corse si diradano: sabato 6 dicembre 2026, dopo le 23, il 72 parte da Druento alle 23:26 e poi alle 00:13. Controlla il prossimo passaggio prima di uscire dallo stadio.
"""

# Linea nell'invito in fondo alla pagina (facoltativo). Se manca, l'invito dice «Quando passa il prossimo <prima linea dei riquadri>?».
# Scrivi una delle linee di [riquadri] per sceglierla tu, oppure "" per un invito senza linea (utile se la prima non è quella giusta).
# cta_linea = ""

# Avvertenze per giorni di evento o lavori (facoltativo: cancella la riga e il blocco se non servono).
in_questi_giorni = """
Nei giorni di partita o di concerto GTT può deviare le linee vicino allo stadio o aggiungere corse. Gli avvisi aggiornati sono su [gtt.to.it](https://www.gtt.to.it) e, per le linee che segui, anche in arrivaTO.
"""

# PARTENZE: una tabella [[partenza]] per ogni punto da cui si può partire. Almeno una.
# da:    il punto di partenza, per esempio "Da Porta Susa".
# tempo: quanto ci vuole in tutto, per esempio "circa 40 minuti" o "45–50 minuti".
# passi: una lista di passi in ordine, tra virgolette e separati da virgole. Almeno un passo.
# dopo:  (facoltativo) un'alternativa o un consiglio in più.
[[partenza]]
da = "Da Porta Susa"
tempo = "circa 40 minuti"
passi = [
  "A piedi fino al capolinea {fermata:1197|Porta Susa Cap} (fermata 1197), circa 5 minuti.",
  "Bus {72} o {72/} direzione Venaria Reale: scendi a {fermata:2441} o a {fermata:2443}, dopo una ventina di fermate.",
  "A piedi fino allo stadio, circa 5 minuti.",
]

[[partenza]]
da = "Da Porta Nuova"
tempo = "45–50 minuti"
passi = [
  "Bus {52} dalla fermata {fermata:40} fino a {fermata:1765}, 9 fermate.",
  "Cambio sul bus {72} o {72/} direzione Venaria Reale fino a {fermata:2443}.",
]
dopo = "In alternativa: tram {9} fino a Largo Toscana, tram {3} fino a Sansovino e bus {VE1} fino a Stadio."

[[partenza]]
da = "Dal centro (piazza Castello)"
tempo = "circa 40 minuti"
passi = [
  "Bus {11} dalla fermata {fermata:245} fino a {fermata:418}.",
  "A piedi fino alla fermata {fermata:2163}, circa 5 minuti, e bus {72} fino a {fermata:2443}.",
]

# PARTENZA CON LE TRATTE (facoltativa, consigliata): la pagina disegna la linea del tempo.
# Se la usi, togli il commento a tutto il blocco. Il modello sopra resta valido anche senza.
# minuti: il tempo totale, a piedi compresi; "40" oppure "45–50" con il trattino lungo.
# titolo: facoltativo; senza, il motore scrive «Bus 52, poi 72» o «Bus 72, senza cambi».
# Con le tratte, tempo e passi non servono più.
# [[partenza]]
# da = "Da Porta Nuova"
# minuti = "45–50"
# dopo = "In alternativa: tram {9}, poi bus {VE1} fino a Stadio."
#
# Una [[partenza.tratta]] per tratta, in ordine. modo: piedi, bus, tram, metro o treno.
# Con un mezzo: linee e scendi sono obbligatori, sali e fermate (da 1 a 60) facoltativi.
# Almeno una delle linee deve fermare a sali e a scendi.
# [[partenza.tratta]]
# modo = "bus"
# linee = ["52"]
# sali = "40"
# scendi = "1765"
# fermate = 9
#
# A piedi: minuti, e scendi (una fermata) oppure fino (per esempio "allo stadio").
# [[partenza.tratta]]
# modo = "piedi"
# minuti = 5
# fino = "allo stadio"
#
# RITORNO A DUE COLONNE (facoltativo): una riga per destinazione. Il testo ritorno resta sotto, per le note.
# [[ritorno_per]]
# per = "Porta Susa"
# come = "Bus {72} dalla fermata {fermata:2444}, direzione Porta Susa."

# FERMATE VICINE: una tabella [[fermata]] per ogni fermata da mostrare in tabella. Almeno una.
# codice: il codice della fermata sul cartello, tra virgolette (per esempio "2441"). Deve esistere nel GTFS.
# nome:   (facoltativo) il nome da mostrare al posto di quello del GTFS, se è più chiaro.
# linee:  (facoltativo) mostra in tabella solo queste linee, tra virgolette e separate da virgole. Ognuna deve passare da quel codice.
#         Serve quando una fermata ha tante linee che la guida non nomina: tieni quelle citate nel testo. Senza «linee» le mostra tutte,
#         tranne quelle che passano meno di 10 volte al giorno (dati/passaggi.json). Una linea così scritta in «linee» è un errore.
# poche_corse: (facoltativo) scrivi poche_corse = true solo se la fermata serve anche se da lì passano poche corse
#         (per esempio all'aeroporto): la tabella la mostra com'è, senza controllo sui passaggi.
[[fermata]]
codice = "2441"
[[fermata]]
codice = "2442"
[[fermata]]
codice = "2703"
[[fermata]]
codice = "2443"
linee = ["72", "72/"]
[[fermata]]
codice = "2444"
linee = ["72", "72/", "VE1"]

# RIQUADRI: i numeri in evidenza in cima alla guida. Tutti obbligatori; i valori vengono dal testo della scheda, mai inventati.
# linee:          le linee principali, tra virgolette (per esempio ["72", "72/"]). Devono esistere nel GTFS.
# fermata:        il codice della fermata più comoda, tra virgolette. Deve esistere nel GTFS.
# da_porta_susa:  quanto ci vuole da Porta Susa, testo semplice (niente {72} né **grassetto**).
# da_porta_nuova: quanto ci vuole da Porta Nuova, testo semplice.
[riquadri]
linee = ["72", "72/"]
fermata = "2441"
da_porta_susa = "circa 40 minuti"
da_porta_nuova = "45–50 minuti"

# DOMANDE FREQUENTI: una tabella [[domanda]] per domanda. Sono anche i dati strutturati per Google e per gli assistenti AI.
# d: la domanda, come la scriverebbe una persona.
# r: la risposta, in una o due frasi.
[[domanda]]
d = "Quanto ci vuole da Porta Susa all'Allianz Stadium con i mezzi?"
r = "Circa 40 minuti in tutto, a piedi compresi: bus 72 o 72/ dal capolinea Porta Susa Cap (fermata 1197) fino a Stadio o Druento, poi 5 minuti a piedi."

[[domanda]]
d = "Quali linee GTT passano vicino all'Allianz Stadium?"
r = "Alle fermate Stadio (2441 e 2442) passano il 72, il 72/ e il VE1. A Stadio Nord passano il 159 e il VE1."

[[domanda]]
d = "Come torno in centro dopo una partita o un concerto?"
r = "Il bus 72 dalla fermata Druento (2444), direzione Porta Susa, arriva vicino alla stazione in circa 35 minuti. Dopo le 23 le corse si diradano: sabato 6 dicembre 2026 il 72 parte alle 23:26 e poi alle 00:13. Nei giorni di evento GTT può aggiungere corse: guarda gli avvisi."

[[domanda]]
d = "Si può arrivare allo stadio in metro?"
r = "No, la metro non arriva allo stadio. Da Porta Nuova o Porta Susa conviene il bus 72, oppure il tram 9 fino a Largo Toscana, il tram 3 fino a Sansovino e poi il bus VE1."

[[domanda]]
d = "Dove compro il biglietto?"
r = "Il biglietto GTT si compra sui canali ufficiali GTT. arrivaTO non vende biglietti."
+++
