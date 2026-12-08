# motore/agenda.py
# L'agenda degli eventi: più serate dello stesso evento nello stesso posto diventano una riga sola.
# La usano «Questa settimana» nell'indice «Come arrivare» e il calendario per mese di /eventi/.
from dataclasses import dataclass
from datetime import datetime
from .calendario import GIORNI, questa_settimana, stato_temporale
from .evento import Evento
from .layout import MESI
from .pagine import nome_breve
from .posto import LINEE_CARD, Posto
from .tempo import ROME


def url_evento(ev: Evento) -> str:
    return f"/eventi/{ev.slug}.html"


def linee_evento(ev: Evento) -> list[str]:
    """Le linee da mostrare per un evento: quelle del posto (le prime LINEE_CARD) o quelle dei riquadri della guida."""
    return list(ev.luogo.linee[:LINEE_CARD]) if isinstance(ev.luogo, Posto) else list(ev.luogo.riquadri.linee)


@dataclass(frozen=True)
class RigaAgenda:
    """Una riga dell'agenda: più serate dello stesso evento nello stesso posto diventano una riga sola."""
    quando: str            # «9, 10, 12 dic», «12 dic», «Fino al 6 gen», «5 dic – 6 gen»
    sotto: str             # «3 date», «Sabato», «In corso», «Da sabato»
    titolo: str            # il nome breve: «Cesare Cremonini»
    luogo: str
    url: str               # la prima data non ancora passata
    linee: tuple[str, ...]
    data_iso: str          # per <time datetime>: il giorno della prima data, o della fine con «Fino al …»
    date: tuple[tuple[str, str], ...] = ()   # («mer 9», "/eventi/….html") per ogni serata, solo se sono più di una
    orari: str | None = None
    da_confermare: bool = False
    categoria: str = ""    # la chiave di CATEGORIE_EVENTO del primo evento


def _giorno_mese(d) -> str:
    return f"{d.day} {MESI[d.month - 1][:3]}"


def _quando_riga(lista: list[Evento], adesso: datetime) -> tuple[str, str]:
    primo = lista[0]
    i, f = primo.inizio.astimezone(ROME), primo.fine.astimezone(ROME)
    if len(lista) > 1:
        giorni = [x.inizio.astimezone(ROME) for x in lista]
        if len({(g.year, g.month) for g in giorni}) == 1:
            quando = ", ".join(str(g.day) for g in giorni) + " " + MESI[giorni[0].month - 1][:3]
        else:
            quando = ", ".join(_giorno_mese(g) for g in giorni)
        return quando, f"{len(lista)} date"
    in_corso = stato_temporale(primo, adesso) == "in_corso"
    if i.date() != f.date():
        if in_corso:
            return f"Fino al {_giorno_mese(f)}", "In corso"
        quando = f"{i.day}–{_giorno_mese(f)}" if (i.year, i.month) == (f.year, f.month) else f"{_giorno_mese(i)} – {_giorno_mese(f)}"
        return quando, f"Da {GIORNI[i.weekday()]}"
    return _giorno_mese(i), "In corso" if in_corso else GIORNI[i.weekday()].capitalize()


def righe_agenda(eventi: list[Evento], adesso: datetime) -> list[RigaAgenda]:
    """Una riga per evento e posto, nell'ordine dato (già per inizio): le serate dello stesso evento stanno insieme."""
    gruppi: dict[tuple[str, str], list[Evento]] = {}
    for ev in eventi:
        gruppi.setdefault((nome_breve(ev), ev.luogo.slug), []).append(ev)
    righe = []
    for (breve, _), lista in gruppi.items():
        primo = lista[0]
        quando, sotto = _quando_riga(lista, adesso)
        giorno = primo.fine if quando.startswith("Fino al") else primo.inizio  # la data che il testo mostra
        date = ()
        if len(lista) > 1:
            date = tuple((f"{GIORNI[g.weekday()][:3]} {g.day}", url_evento(x))
                         for x in lista for g in (x.inizio.astimezone(ROME),))
        righe.append(RigaAgenda(quando, sotto, breve, primo.luogo.nome, url_evento(primo),
                                tuple(linee_evento(primo)), giorno.astimezone(ROME).date().isoformat(),
                                date=date, orari=primo.orari,
                                da_confermare=any(x.stato != "confermato" for x in lista), categoria=primo.categoria))
    return righe


def righe_settimana(eventi: list[Evento], adesso: datetime) -> list[RigaAgenda]:
    return righe_agenda(questa_settimana(eventi, adesso), adesso)
