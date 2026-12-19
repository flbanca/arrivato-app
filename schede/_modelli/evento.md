+++
# MODELLO DI SCHEDA EVENTO. Per creare un evento nuovo:
# 1. Su GitHub apri la cartella schede/eventi, poi «Add file» › «Create new file».
# 2. Nome del file: minuscolo con trattini e finisce con l'anno, per esempio concerto-vasco-2027.md.
#    Diventa l'indirizzo https://arriva-to.it/eventi/concerto-vasco-2027.html e non si cambia più.
# 3. Il luogo dell'evento deve avere già la sua guida in schede/luoghi (vedi il campo «luogo»).
# 4. Copia qui sotto tutto questo modello, compila e scegli «Create a new branch» › «Propose changes».
# 5. I controlli sulla pull request ti dicono in italiano cosa manca o cosa non va.
# Le righe che iniziano con # sono commenti: puoi lasciarle o cancellarle.
#
# Il testo dopo la seconda riga +++ è il racconto dell'evento, mostrato nella pagina. Si scrive come nelle guide:
#   {72} linea, {fermata:1197} fermata, **grassetto**, [testo](https://…) link, «> nota» riga evidenziata, «- voce» elenco.
#
# Un campo che non è in questo modello viene rifiutato: così un refuso non finisce pubblicato.

# Tipo di scheda: lascia "evento" così com'è.
tipo = "evento"

# Nome dell'evento, con l'anno se serve (testo libero).
nome = "Concerto di esempio 2027"

# Titolo della pagina per Google (facoltativo). Se manca è «Come arrivare a <nome> con i mezzi – arrivaTO».
# ATTENZIONE: se il nome richiede l'articolo (al, allo, alla, all'…) scrivi tu il titolo, altrimenti esce «a il Villaggio…».
titolo = "Come arrivare al Concerto di esempio all'Inalpi Arena – arrivaTO"

# Titolo grande in cima alla pagina (facoltativo). Se manca è «Come arrivare a <nome> con i mezzi».
# Stesso avviso: con l'articolo scrivilo tu, per esempio «Come arrivare al Villaggio di Natale con i mezzi».
h1 = "Come arrivare al Concerto di esempio con i mezzi"

# Descrizione per i motori di ricerca (facoltativa): date, linee, luogo. Se manca la compone il motore.
descrizione = "Concerto di esempio all'Inalpi Arena di Torino il 15 dicembre 2027: come arrivare con i mezzi GTT, linee e fermate."

# Categoria: una di queste, scritta esattamente così.
#   "concerti"                 Concerti
#   "sport"                    Sport
#   "mercatini-e-feste"        Mercatini e feste
#   "cultura"                  Cultura (mostre, festival, inaugurazioni di musei e biblioteche)
#   "manifestazioni-e-cortei"  Manifestazioni e cortei
categoria = "concerti"

# Luogo: il nome del file della guida del luogo, senza .md (per esempio "inalpi-arena" per schede/luoghi/inalpi-arena.md).
luogo = "inalpi-arena"

# Inizio e fine, ora di Torino. Due modi:
#   solo data:      2027-12-15              (evento che dura giorni interi: l'inizio vale dalle 00:00, la fine fino alle 23:59)
#   data con ora:   2027-12-15T21:00:00     (i secondi servono SEMPRE: 21:00 senza :00 non è una data valida)
# Non si può mescolare: o tutte e due solo date, o tutte e due con l'ora.
inizio = 2027-12-15T21:00:00
fine = 2027-12-15T23:30:00

# Orari in parole (facoltativo), per esempio quando le date non bastano. Se ci sono giorni e ore
# distinti, usa la tabella [[orario]] più sotto: la pagina la mostra come «Quando è aperto».
orari = "Porte alle 19:30"

# Stato delle informazioni: una di queste due voci.
#   "confermato"               date confermate da una fonte ufficiale (organizzatore, Comune)
#   "anticipato dalla stampa"  date solo sui giornali: la pagina avvisa di ricontrollare
stato = "confermato"

# Fonte: OBBLIGATORIA. L'indirizzo (https://…) della pagina ufficiale o dell'articolo che dice le date.
fonte = "https://example.org/concerto-di-esempio"

# Data dell'ultimo controllo della fonte, AAAA-MM-GG.
ultimo_controllo = 2026-12-03

# PER GOOGLE (facoltativi): vanno nei dati strutturati dell'evento e si vedono sotto la fonte.
# Scrivili SOLO se la pagina ufficiale li riporta. Niente prezzi: solo il link alla biglietteria.
# Artista o gruppo che si esibisce, come lo scrive la fonte.
artista = "Artista di esempio"
# Chi organizza o produce l'evento (il promoter), e il suo sito (facoltativo, https://).
organizzatore = "Promoter di esempio"
organizzatore_url = "https://example.org/"
# Pagina ufficiale dove si comprano i biglietti (https://).
biglietti = "https://example.org/biglietti"

# Edizione precedente (facoltativo): il nome del file di un altro evento, senza .md. Collega le edizioni di anno in anno.
# edizione_precedente = "concerto-di-esempio-2026"

# Linee e deviazioni (facoltativo): cosa cambia per i mezzi durante l'evento. Segnaposto come nel racconto.
effetti_mezzi = "Nelle ore del concerto il {72} può avere corse in più. Controlla gli avvisi GTT."

# Orari a giorni (facoltativi): una tabella per ogni riga. Senza, la pagina mostra solo il testo di «orari».
# Va qui in fondo ai campi, prima del consiglio: in TOML una tabella [[...]] chiude i campi semplici che la seguono.
[[orario]]
giorni = "Lun, mer, gio, ven"
ore = "12–21"

# CONSIGLIO nell'app (facoltativo): la scheda che l'app mostra a chi è vicino. Cancella il blocco se non serve.
# id:         nome unico del consiglio, minuscolo con trattini; non cambiarlo dopo la pubblicazione.
# attivo:     true o false.
# priorita:   numero, più alto passa avanti.
# titolo, testo: i testi mostrati nell'app (in italiano).
# nome:       (facoltativo) l'evento senza parole di giorno, per esempio "Tedua all'Inalpi Arena" o
#             "Le Luci d'Artista". L'elenco «In città» dell'app mostra gli eventi anche settimane prima e
#             scrive la data da solo: lì «Oggi …» o «Sabato …» suonerebbero sbagliati. Stesse regole del
#             titolo: una riga, niente emoji, meglio entro 60 caratteri. Scrivilo quando il titolo ha un
#             giorno («Oggi», «Domenica», «fino al 10 gennaio») o quando vuoi un nome più corto.
#             Senza la riga il motore prende il «nome» dell'evento qui sopra, tolta la data d'inizio in
#             coda («…, 15 dicembre 2027»); se nel nome resta un anno o una data, o supera 60 caratteri,
#             l'app continua a mostrare il titolo.
# inizio, fine: da quando a quando si vede (stesso formato di sopra).
# posizioni:  dove compare nell'app: "home", "stop", "nearby".
# fermate, linee: i codici delle fermate e le linee per cui compare; devono esistere nel GTFS.
#             Se togli la riga linee, il motore usa le linee del luogo: per non averne scrivi linee = [].
# citta:      (facoltativo) true = consiglio per tutta la città, in Home per tutti (app 1.7). Solo eventi
#             aperti a tutti: con categoria concerti, sport o spettacoli il controllo lo rifiuta.
#             Di solito lo accende il pannello «Eventi in città»; senza la riga vale false.
# quando:     (facoltativo) etichetta breve della data sulla card, al massimo 30 caratteri, niente emoji,
#             per esempio "Sabato" o "Fino al 6 gennaio". Senza, l'app la scrive da sola dalla fine.
#
# Che tipo di consiglio scrivere:
# - Evento a pagamento o con posti limitati (concerti, partite, spettacoli): senza biglietto non ci
#   si va, quindi è un avviso, non un invito. Solo le fermate del luogo, linee = [], inizio e fine
#   nel giorno dell'evento, titolo «Oggi …» (non «Stasera»: di solito la fonte dà il giorno, non l'ora).
# - Evento aperto a tutti (mercatini, feste, luci, villaggi): è un invito. Può valere anche per le
#   linee e durare tutto il periodo dell'evento.
[consiglio]
id = "concerto-di-esempio-2027"
attivo = true
priorita = 50
titolo = "Oggi Artista di Esempio in concerto"
nome = "Artista di Esempio in concerto"
testo = "Se ci vai, qui trovi come arrivare e tornare con i mezzi."
inizio = 2027-12-15
fine = 2027-12-15
posizioni = ["home", "stop", "nearby"]
fermate = ["2441"]
linee = []
# citta = true
# quando = "Sabato"
+++
Il racconto dell'evento: che cosa succede, a che ora arrivare, come ci si muove. Solo cose che dice la fonte.
