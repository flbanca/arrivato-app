"""Regole della prova del 10/12/2026: cosa entra, cosa resta in dubbio, cosa è solo un avviso."""
import re
from datetime import date

from redazione.modello import Candidato

PAROLE_SCARTO = re.compile(r"assemblea|tavolo|laboratorio|\bcorso\b|conferenza|presentazione del libro|incontro con|riservat[ao] ai soci", re.I)
SOLO_INCONTRI = {"Laboratorio", "Conferenza", "Formazione", "Lettura"}
MOSTRE = {"Mostra", "Exhibition", "Museum"}
TEATRO = {"Teatro", "Theater", "Danza"}
SPETTACOLI = {"Musica", "Music", "Teatro", "Theater", "Danza", "Cinema", "Sport"}
PER_TUTTI = {"Festival", "Fiera", "Raduno", "Varie"}


def _regola(c: Candidato, oggi: date) -> tuple[str, str]:
    cat = set(c.categorie)
    if PAROLE_SCARTO.search(c.titolo):
        return "scarta", "incontro o laboratorio"
    if cat and cat <= SOLO_INCONTRI:
        return "scarta", "incontro o laboratorio"
    if c.inizio < oggi and (c.fine - c.inizio).days > 30:
        return "scarta", "mostra già aperta" if cat & MOSTRE else "in corso da più di un mese"
    if cat & MOSTRE:
        return "entra", "apre una mostra"
    if cat & TEATRO and (c.fine - c.inizio).days > 7:
        return "scarta", "stagione teatrale"
    if cat & SPETTACOLI and c.prezzo != "gratis":
        return "avviso", "spettacolo a pagamento"
    if c.fonte_nome == "ATTS":
        return "entra", "gita in tram storico"
    if cat & PER_TUTTI or c.prezzo == "gratis":
        return "entra", "evento per tutti"
    return "dubbio", "da guardare"


def classifica(c: Candidato, oggi: date) -> tuple[str, str]:
    stato, motivo = _regola(c, oggi)
    if stato == "entra" and c.fonte_nome != "ATTS" and c.coordinate is None:
        return "dubbio", "manca il luogo"
    return stato, motivo
