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


# Al Circolo dei lettori «Incontro con …» è proprio l'evento (un autore): lì si scartano solo corsi e laboratori.
SCARTO_CIRCOLO = re.compile(r"laboratorio|\bcorso\b|riservat[ao] ai soci|gruppo di lettura|wikicampus", re.I)


# Case del quartiere e Biblioteche civiche: feste, spettacoli e letture restano da guardare; corsi e servizi no.
CASE_DEL_QUARTIERE = {"Cascina Roccafranca", "Cecchi Point"}
SCARTO_CASE = re.compile(r"\bcors[oi]\b|formazione|conferenz|volontari|sportello|assemblea|chiusur|sostieni|bozza", re.I)
SCARTO_BIBLIOTECHE = re.compile(r"convers|english|talk|aiuto per lo studio|gruppo di lettura"
                                r"|\bcors[oi]\b|wikipedia|sportello|digitale", re.I)


def _regola(c: Candidato, oggi: date) -> tuple[str, str]:
    cat = set(c.categorie)
    if c.fonte_nome in CASE_DEL_QUARTIERE:
        if SCARTO_CASE.search(c.titolo) or SCARTO_CASE.search(" ".join(c.categorie)):
            return "scarta", "corso o servizio della Casa"
        return "dubbio", "evento in una Casa del quartiere"
    if c.fonte_nome == "Biblioteche civiche":
        if SCARTO_BIBLIOTECHE.search(c.titolo):
            return "scarta", "corso o gruppo in biblioteca"
        return "dubbio", "evento in biblioteca"
    if c.fonte_nome == "Circolo dei lettori":
        if SCARTO_CIRCOLO.search(c.titolo):
            return "scarta", "corso o gruppo di lettura"
        return "dubbio", "incontro al Circolo dei lettori"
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
