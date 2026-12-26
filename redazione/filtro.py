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


# Gallerie, Magazzino sul Po, Off Topic, MAU e MAO: sempre da valutare, a pagamento solo avvisi (26/12/2026).
SCENA = {"Torino Art Galleries", "Magazzino sul Po", "Off Topic", "MAU", "MAO"}
SCARTO_SCENA = re.compile(r"\bcors[oi]\b|laborator|atelier|formazione|chiusur|\borari\b|5\s*[×x]\s*1000", re.I)
TESSERA_ARCI = re.compile(r"con (?:la )?tessera arci", re.I)


def _regola_scena(c: Candidato, oggi: date) -> tuple[str, str]:
    cat = set(c.categorie)
    if SCARTO_SCENA.search(c.titolo) or cat & {"Visita guidata", "Laboratorio"} or cat == {"Attività"}:
        return "scarta", "corso, laboratorio o visita guidata"
    if cat & MOSTRE and c.inizio < oggi:
        return "dubbio", f"mostra già aperta, si vede fino al {c.fine.day}/{c.fine.month}"
    if c.inizio < oggi and (oggi - c.inizio).days > 14:
        return "scarta", "in corso da più di due settimane"
    if cat & MOSTRE:
        return "dubbio", "mostra in uno spazio piccolo" if c.fonte_nome != "MAO" else "mostra al MAO"
    if c.prezzo == "pagamento":
        return "avviso", "spettacolo a pagamento"
    if TESSERA_ARCI.search(c.testo):
        return "dubbio", "ingresso gratuito, ma solo con la tessera Arci"
    if c.prezzo == "?":
        return "dubbio", "la fonte non dice il prezzo"
    return "dubbio", f"evento gratuito, {c.fonte_nome}"


def _regola(c: Candidato, oggi: date) -> tuple[str, str]:
    cat = set(c.categorie)
    if c.fonte_nome in SCENA:
        return _regola_scena(c, oggi)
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
