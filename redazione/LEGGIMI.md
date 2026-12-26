# Redazione: il motore degli eventi

Ogni mattina alle 7:00 il Mac di Francesca esegue questo motore. Legge il calendario eventi della Città di Torino,
il feed RSS dei tram storici (ATTS) e tre fonti culturali aggiunte il 14/12/2026: gli incontri del Circolo dei
lettori (pagina /eventi/, uno per mattina dal 18/12/2026), gli eventi in evidenza delle OGR (dati della pagina
/eventi/) e il calendario iCal dei Musei Reali. Dal 18/12/2026 legge anche gli eventi delle Biblioteche civiche
(pagina /eventi-attivita del sito BCT, solo eventi di al massimo tre giorni, al massimo tre per mattina) e i feed RSS di
due Case del quartiere, Cascina Roccafranca e Cecchi Point (al massimo tre per mattina, insieme). Le proposte di queste
fonti arrivano sempre da valutare. Dal 26/12/2026 legge anche cinque fonti
più piccole (`scena.py`): le gallerie di Torino Art Galleries, il Magazzino sul Po, Off Topic, il MAU e il MAO. Insieme
danno al massimo tre proposte per mattina, sempre da valutare, più al massimo tre avvisi per le serate a pagamento;
una delle tre può essere una
mostra già aperta, se resta almeno una settimana per vederla; corsi, visite guidate e mostre fuori Torino si scartano. Il Magazzino è un circolo Arci: «entrata libera» vale solo con
la tessera, e il motivo della proposta lo dice. Bunker (il suo calendario ha solo corsi) e Sodo (nessun calendario) si
segnalano a mano. Se una di queste pagine cambia forma, la fonte risulta in errore e il messaggio
del mattino dice che «non ha risposto». Il motore scarta quello che non serve (laboratori, assemblee, stagioni teatrali,
mostre già aperte), sceglie le fermate e le linee migliori vicino all'evento, trova i giorni liberi nella coda di
Instagram (`social/posts.json`) e scrive le proposte del giorno in un file JSON. Il passo successivo (la notifica
del mattino) legge quel file.

Non è pubblicato sul sito: la cartella `redazione/` è esclusa dalla build.

## Uso

```bash
python3 -m redazione [--oggi AAAA-MM-GG] [--stato DIR] [--giorni N]
```

- `--oggi`: il giorno da usare al posto di oggi (data di Torino).
- `--stato`: la cartella dello stato, di solito quella predefinita.
- `--giorni`: quanti giorni guardare avanti, 10 se non lo scrivi.

Solo libreria standard di Python 3.12. Il motore va sul server una richiesta alla volta, con lo User-Agent
`arrivaTO-redazione/1.0 (unofficial; +https://arriva-to.it/)`, e viene lanciato una sola volta al giorno.

## Dove stanno i file

Tutto fuori da git, in `~/Library/Application Support/arrivaTO/redazione/`:

- `proposte/AAAA-MM-GG.json`: le proposte del giorno (`data`, `generato`, `fonti`, `proposte`);
- `visti.json`: gli id già proposti, così lo stesso evento non torna il giorno dopo;
- il clone dedicato del motore sta invece in `~/Developer/arrivato-redazione`, così non tocca le copie di lavoro: l'app di Claude non accetta cartelle dentro `~/Library` per le attività pianificate;
- `decisioni.jsonl`: una riga per ogni risposta della owner (`id`, `risposta`, `ora`, `nota`);
- `letti/AAAA-MM-GG`: c'è se una sessione ha letto le proposte del giorno; `AAAA-MM-GG-riserva` se è partito l'iMessage;
- `numero`: il numero della owner per l'iMessage di riserva. Lo scrive lei, non va mai nel repo.

## Il mattino

- 7:00, `mattina.sh`: il motore scrive le proposte.
- 7:45, attività pianificata dell'app desktop di Claude sulla cartella del clone dedicato (`~/Developer/arrivato-redazione`, sempre su `origin/main`): skill `proposte`, che manda subito l'iMessage (le push di Claude dalle attività pianificate non arrivano) e fa le domande. I comandi che la sessione usa senza chiedere sono in `.claude/settings.json`.
- 8:30, `riserva.sh`: se la sessione delle 7:45 non è partita, manda la stessa riga via iMessage.

```bash
python3 -m redazione.mattino riga|letto|lista|registra ID RISPOSTA [--nota TESTO] [--oggi AAAA-MM-GG] [--stato DIR]
python3 -m redazione.coda studio/lavori/<id>.post.json
python3 -m redazione.riserva [--oggi AAAA-MM-GG] [--stato DIR]
```

Una proposta si chiede il giorno in cui il motore la trova e, senza risposta o con «più tardi», ancora il giorno dopo. Poi non torna più.

Il log del lancio programmato è in `~/Library/Logs/arrivato-redazione.log`.

## Installare il lancio programmato

Serve l'OK esplicito di Francesca, dopo il merge. Dalla radice del repo:

```bash
B="$HOME/Library/Application Support/arrivaTO/redazione"; mkdir -p "$B"
cp scripts/redazione/mattina.sh "$B/mattina.sh"; chmod +x "$B/mattina.sh"
sed "s#__HOME__#$HOME#g" scripts/redazione/it.arrivato.redazione.plist > ~/Library/LaunchAgents/it.arrivato.redazione.plist
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/it.arrivato.redazione.plist
launchctl kickstart gui/$(id -u)/it.arrivato.redazione   # prima prova subito
```

La riserva delle 8:30 si installa allo stesso modo, sempre con l'OK di Francesca:

```bash
B="$HOME/Library/Application Support/arrivaTO/redazione"
cp scripts/redazione/riserva.sh "$B/riserva.sh"; chmod +x "$B/riserva.sh"
sed "s#__HOME__#$HOME#g" scripts/redazione/it.arrivato.redazione-riserva.plist > ~/Library/LaunchAgents/it.arrivato.redazione-riserva.plist
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/it.arrivato.redazione-riserva.plist
```

Il numero lo scrive Francesca nel file `numero` della cartella di stato. Al primo invio macOS chiede il permesso di usare Messaggi.

## Toglierlo

```bash
launchctl bootout gui/$(id -u)/it.arrivato.redazione
launchctl bootout gui/$(id -u)/it.arrivato.redazione-riserva
rm ~/Library/LaunchAgents/it.arrivato.redazione.plist ~/Library/LaunchAgents/it.arrivato.redazione-riserva.plist
```

## Prove

```bash
TZ=America/New_York python3 -m unittest discover -s tests
```

I test non usano la rete: lavorano sui file salvati in `tests/redazione_dati/`.
