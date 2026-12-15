# motore/posto.py
# Un posto: un indirizzo con le coordinate, senza guida scritta a mano. Le fermate vicine le calcola il
# motore dalla copia GTFS (dati/fermate.json), senza rete. Spec: 2026-12-05-posti-da-indirizzo-design.md.
from dataclasses import dataclass
from datetime import date, datetime
from .errori import SchedaError
from .gtfs import Gtfs, metri_mostrati
from .luogo import SLUG, FermataVicina, _etichetta, _stringa
from .scheda import leggi_scheda

RAGGIO_M = 400
MASSIMO_FERMATE = 6
PASSAGGI_MINIMI = 10        # passaggi al giorno: sotto, la linea non va nel riquadro (il 94 alle OGR ne fa 3)
LINEE_RIQUADRO = 4
LINEE_CARD = 3
NOTI = {"tipo", "nome", "indirizzo", "coordinate", "fonte", "ultimo_controllo"}


@dataclass
class Posto:
    slug: str
    nome: str
    indirizzo: str
    coordinate: tuple[float, float]
    fonte: str
    ultimo_controllo: date
    fermate: list[FermataVicina]
    distanze: dict[str, int]  # codice → metri mostrati (arrotondati ai 50)
    linee: list[str]          # linee delle fermate, dalla più vicina, senza doppioni

    @property
    def linea_invito(self) -> str | None:
        return self.linee[0] if self.linee else None


def carica_posto(testo: str, file: str, gtfs: Gtfs) -> Posto:
    slug = file.rsplit("/", 1)[-1].removesuffix(".md")
    if not SLUG.match(slug):
        raise SchedaError("il nome del file deve essere minuscolo con trattini, per esempio piazza-castello.md", file)
    c, corpo = leggi_scheda(testo, file)
    if c.get("tipo") != "posto":
        raise SchedaError('in schede/posti/ serve tipo = "posto"', file, "tipo")
    sconosciuti = set(c) - NOTI
    if sconosciuti:
        raise SchedaError(f"campi non previsti: {', '.join(sorted(sconosciuti))}", file)
    if corpo.strip():
        raise SchedaError("un posto non ha testo dopo la seconda riga +++: il racconto va nella scheda dell'evento", file, "corpo")

    nome = _etichetta(c.get("nome"), file, "nome")
    indirizzo = _etichetta(c.get("indirizzo"), file, "indirizzo")
    fonte = _stringa(c.get("fonte"), file, "fonte")
    if not fonte.startswith("https://"):
        raise SchedaError("la fonte deve essere un indirizzo che inizia con https://", file, "fonte")
    ultimo = c.get("ultimo_controllo")
    if not isinstance(ultimo, date) or isinstance(ultimo, datetime):
        raise SchedaError("serve una data, per esempio 2026-12-05", file, "ultimo_controllo")
    return crea_posto(slug, nome, indirizzo, c.get("coordinate"), fonte, ultimo, gtfs, file)


def _utili(gtfs: Gtfs, punto: tuple[float, float]) -> list:
    """Le fermate del riquadro: dalla più vicina, senza le linee che passano meno di PASSAGGI_MINIMI volte
    al giorno, e solo se portano almeno una linea in una direzione che le fermate più vicine non hanno già
    (alle OGR, senza questa regola, il 12 e il 56 ripetuti lasciavano fuori Ferrucci)."""
    scelte, viste = [], set()
    for f, d in gtfs.vicine(punto, RAGGIO_M, 100, PASSAGGI_MINIMI):
        nuove = {(l, f.direzioni.get(l)) for l in f.linee} - viste
        if not nuove:
            continue
        viste |= nuove
        scelte.append((f, d))
        if len(scelte) == MASSIMO_FERMATE:
            break
    return scelte


def crea_posto(slug: str, nome: str, indirizzo: str, coordinate, fonte: str, ultimo_controllo: date,
               gtfs: Gtfs, file: str) -> Posto:
    """Valida le coordinate e calcola le fermate vicine: la usano le schede posto e le schede locale."""
    if not (isinstance(coordinate, list) and len(coordinate) == 2
            and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in coordinate)):
        raise SchedaError("servono [latitudine, longitudine], per esempio [45.0711, 7.6857]", file, "coordinate")
    punto = (float(coordinate[0]), float(coordinate[1]))
    vicine = _utili(gtfs, punto)
    if not vicine:
        raise SchedaError(f"nessuna fermata GTT entro {RAGGIO_M} m: controlla le coordinate o scrivi una guida luogo", file, "coordinate")
    linee: list[str] = []
    for f, _ in vicine:
        for x in f.linee:
            if x not in linee:
                linee.append(x)
    return Posto(slug=slug, nome=nome, indirizzo=indirizzo, coordinate=punto, fonte=fonte, ultimo_controllo=ultimo_controllo,
                 fermate=[FermataVicina(f.codice, None, None if f.linee == gtfs.fermata(f.codice).linee else f.linee)
                          for f, _ in vicine],
                 distanze={f.codice: metri_mostrati(d) for f, d in vicine}, linee=linee)
