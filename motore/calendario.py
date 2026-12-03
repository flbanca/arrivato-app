# motore/calendario.py
"""Il tempo degli eventi: in corso, prossimi, conclusi, questa settimana, mesi e testo delle date."""
from datetime import datetime, time, timedelta
from .evento import Evento
from .layout import MESI
from .tempo import ROME

GIORNI = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]

def stato_temporale(ev: Evento, adesso: datetime) -> str:
    if adesso < ev.inizio:
        return "prossimo"
    if adesso <= ev.fine:
        return "in_corso"
    return "concluso"

def questa_settimana(eventi: list[Evento], adesso: datetime) -> list[Evento]:
    limite = datetime.combine(adesso.astimezone(ROME).date() + timedelta(days=7), time(23, 59, 59), tzinfo=ROME)
    scelti = [e for e in eventi if e.fine >= adesso and e.inizio <= limite]
    return sorted(scelti, key=lambda e: (e.inizio, e.slug))

def prossimi(eventi: list[Evento], adesso: datetime) -> list[Evento]:
    return sorted((e for e in eventi if e.fine >= adesso), key=lambda e: (e.inizio, e.slug))

def conclusi(eventi: list[Evento], adesso: datetime) -> list[Evento]:
    return sorted((e for e in eventi if e.fine < adesso), key=lambda e: (e.fine, e.slug), reverse=True)

def per_mese(eventi: list[Evento]) -> list[tuple[str, list[Evento]]]:
    gruppi: dict[tuple[int, int], list[Evento]] = {}
    for e in sorted(eventi, key=lambda e: (e.inizio, e.slug)):
        gruppi.setdefault((e.inizio.year, e.inizio.month), []).append(e)
    return [(f"{MESI[m - 1]} {a}", lista) for (a, m), lista in sorted(gruppi.items())]

def _giorno(d) -> str:
    return f"{GIORNI[d.weekday()]} {d.day} {MESI[d.month - 1]} {d.year}"

def quando(ev: Evento) -> str:
    i, f = ev.inizio, ev.fine
    if ev.tutto_il_giorno:
        return _giorno(i) if i.date() == f.date() else f"{_giorno(i)} – {_giorno(f)}"
    if i.date() == f.date():
        ora_i, ora_f = i.strftime("%H:%M"), f.strftime("%H:%M")
        return f"{_giorno(i)}, ore {ora_i}" if ora_i == ora_f else f"{_giorno(i)}, {ora_i}–{ora_f}"
    return f"{_giorno(i)}, ore {i.strftime('%H:%M')} – {_giorno(f)}, ore {f.strftime('%H:%M')}"
