# Redazione: il motore degli eventi

Ogni mattina alle 7:00 il Mac di Francesca esegue questo motore. Legge il calendario eventi della Città di Torino
e il feed RSS dei tram storici (ATTS), scarta quello che non serve (laboratori, assemblee, stagioni teatrali,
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
- `arrivato-app/`: il clone dedicato che usa `mattina.sh`, così non tocca le copie di lavoro.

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

## Toglierlo

```bash
launchctl bootout gui/$(id -u)/it.arrivato.redazione
rm ~/Library/LaunchAgents/it.arrivato.redazione.plist
```

## Prove

```bash
TZ=America/New_York python3 -m unittest discover -s tests
```

I test non usano la rete: lavorano sui file salvati in `tests/redazione_dati/`.
