#!/usr/bin/env python3
"""Applica una richiesta del pannello «Eventi in città» (spec arrivato 2026-12-09-pannello-eventi-design.md).

Il corpo della issue «pannello» porta un blocco di righe «chiave: valore», per esempio:

    pannello: togli
    id: apertura-biblioteca-centrale-11-dicembre-2026

Azioni: togli, fai-entrare, citta-si, citta-no (con id), citta-accesi, citta-spenti (senza id),
in-home (con numero: 1…5). Il resto del testo della issue si ignora. Lo script cambia una sola
chiave, riscrivendo solo quella riga: il resto del file resta identico byte per byte.

    PANNELLO_CORPO="$corpo" python3 scripts/pannello.py   # oppure il corpo su stdin

Uscita: 0 e il riassunto su stdout; 2 richiesta non valida; 3 niente da cambiare. Messaggio su stderr.
Solo libreria standard.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
# Stesse regole di motore/elenchi.py: con biglietto o posti limitati non si va «per tutta la città».
CATEGORIE_CON_BIGLIETTO = ("concerti", "sport", "spettacoli")
CARTELLE_SCHEDE = ("schede/eventi", "schede/luoghi")
FILE_IMPOSTAZIONI = "dati/consigli.toml"
HOME_MIN, HOME_MAX = 1, 5

AZIONI_CON_ID = ("togli", "fai-entrare", "citta-si", "citta-no")
AZIONI_IMPOSTAZIONI = ("citta-accesi", "citta-spenti")
AZIONI = AZIONI_CON_ID + AZIONI_IMPOSTAZIONI + ("in-home",)

RIGA = re.compile(r"^\s*(pannello|id|numero)\s*:\s*(.*?)\s*$")
ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SEP = "+++"


class ErroreRichiesta(Exception):
    """La richiesta non si può applicare: niente cambia."""


class NienteDaCambiare(Exception):
    """La richiesta è valida ma il valore è già quello chiesto."""


@dataclass
class Richiesta:
    azione: str
    id: str | None = None
    numero: int | None = None


def leggi_richiesta(corpo: str | None) -> Richiesta:
    """Il blocco della issue, letto in modo rigoroso."""
    valori: dict[str, list[str]] = {"pannello": [], "id": [], "numero": []}
    for riga in (corpo or "").replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        m = RIGA.match(riga)
        if m:
            valori[m.group(1)].append(m.group(2))
    if not valori["pannello"]:
        raise ErroreRichiesta("manca la riga «pannello: <azione>».")
    for chiave, righe in valori.items():
        if len(righe) > 1:
            raise ErroreRichiesta(f"la riga «{chiave}:» c'è {len(righe)} volte; ne serve una sola.")
    azione = valori["pannello"][0]
    if azione not in AZIONI:
        raise ErroreRichiesta(f"l'azione «{azione}» non esiste; quelle ammesse sono: {', '.join(AZIONI)}.")
    ric = Richiesta(azione)
    if azione in AZIONI_CON_ID:
        if not valori["id"] or not valori["id"][0]:
            raise ErroreRichiesta(f"l'azione «{azione}» vuole la riga «id: <id del consiglio>».")
        if not ID.match(valori["id"][0]):
            raise ErroreRichiesta(f"l'id «{valori['id'][0]}» non è scritto bene (minuscole, cifre e trattini).")
        ric.id = valori["id"][0]
    elif valori["id"]:
        raise ErroreRichiesta(f"l'azione «{azione}» non vuole la riga «id:».")
    if azione == "in-home":
        if not valori["numero"]:
            raise ErroreRichiesta(f"l'azione «in-home» vuole la riga «numero: {HOME_MIN}…{HOME_MAX}».")
        testo = valori["numero"][0]
        if not re.fullmatch(r"\d{1,2}", testo) or not HOME_MIN <= int(testo) <= HOME_MAX:
            raise ErroreRichiesta(f"il numero «{testo}» non va bene: serve un numero da {HOME_MIN} a {HOME_MAX}.")
        ric.numero = int(testo)
    elif valori["numero"]:
        raise ErroreRichiesta(f"l'azione «{azione}» non vuole la riga «numero:».")
    return ric


# --- Schede -----------------------------------------------------------------------------------

def _leggi(p: Path) -> str:
    # Byte esatti: read_text cambierebbe gli a capo \r\n e il file non resterebbe identico.
    return p.read_bytes().decode("utf-8")


def _spezza(testo: str) -> list[str]:
    """Righe con il loro a capo; solo \n separa le righe, come in TOML."""
    return re.findall(r"[^\n]*\n|[^\n]+$", testo)


def _righe_campi(righe: list[str]) -> tuple[int, int]:
    """Indici delle due righe +++ che chiudono i campi della scheda."""
    if not righe or righe[0].strip() != SEP:
        raise ErroreRichiesta("la scheda non inizia con +++.")
    for i in range(1, len(righe)):
        if righe[i].strip() == SEP:
            return 0, i
    raise ErroreRichiesta("la scheda non ha la seconda riga +++.")


def _campi(testo: str) -> dict:
    righe = _spezza(testo)
    a, b = _righe_campi(righe)
    return tomllib.loads("".join(righe[a + 1:b]))


@dataclass
class Scheda:
    percorso: Path
    slug: str
    tipo: str          # "evento" o "luogo"
    categoria: str
    stato: str | None
    consiglio: dict


def trova_scheda(radice: Path, id_consiglio: str) -> Scheda:
    """La scheda del consiglio con quell'id (senza id nel [consiglio], il nome del file).

    Come il feed: ogni evento dà un consiglio, anche senza tabella [consiglio] (valgono i default);
    una guida luogo solo se ha la tabella."""
    trovate = []
    for cartella in CARTELLE_SCHEDE:
        for p in sorted((radice / cartella).glob("*.md")):
            try:
                c = _campi(_leggi(p))
            except (ErroreRichiesta, tomllib.TOMLDecodeError):
                continue  # una scheda rotta la segnala motore check, non il pannello
            cons = c.get("consiglio")
            if cons is None and cartella.endswith("eventi"):
                cons = {}
            if not isinstance(cons, dict):
                continue
            if cons.get("id", p.stem) == id_consiglio:
                trovate.append(Scheda(p, p.stem, "evento" if cartella.endswith("eventi") else "luogo",
                                      str(c.get("categoria", "")), c.get("stato"), cons))
    if not trovate:
        raise ErroreRichiesta(f"nessuna scheda ha un consiglio con id «{id_consiglio}».")
    if len(trovate) > 1:
        raise ErroreRichiesta(f"l'id «{id_consiglio}» è in più schede: "
                              + ", ".join(s.percorso.relative_to(radice).as_posix() for s in trovate) + ".")
    return trovate[0]


def _valore_toml(valore: bool | int) -> str:
    return ("true" if valore else "false") if isinstance(valore, bool) else str(valore)


def _riga_chiave(chiave: str) -> re.Pattern:
    return re.compile(r"^(\s*" + re.escape(chiave) + r"\s*=\s*)(\S+?)(\s*(?:#.*)?)(\r?\n)?$")


def _imposta_riga(righe: list[str], inizio: int, fine: int, chiave: str, valore: bool | int,
                  dove_inserire: int, dove: str) -> list[str]:
    """Cambia (o aggiunge) la riga `chiave = valore` tra le righe [inizio, fine)."""
    trovate = [i for i in range(inizio, fine) if re.match(r"^\s*" + re.escape(chiave) + r"\s*=", righe[i])]
    if len(trovate) > 1:
        raise ErroreRichiesta(f"«{chiave}» compare più volte in {dove}.")
    nuove = list(righe)
    if trovate:
        i = trovate[0]
        m = _riga_chiave(chiave).match(righe[i])
        if not m:
            raise ErroreRichiesta(f"la riga di «{chiave}» in {dove} non è nella forma «{chiave} = valore».")
        nuove[i] = m.group(1) + _valore_toml(valore) + m.group(3) + (m.group(4) or "")
    else:
        fine_riga = "\r\n" if righe and righe[0].endswith("\r\n") else "\n"
        if dove_inserire > 0 and not nuove[dove_inserire - 1].endswith("\n"):
            nuove[dove_inserire - 1] += fine_riga
        nuove.insert(dove_inserire, f"{chiave} = {_valore_toml(valore)}{fine_riga}")
    return nuove


def imposta_nel_consiglio(testo: str, chiave: str, valore: bool) -> str:
    """Il testo della scheda con `chiave = valore` nella tabella [consiglio]; tutto il resto identico.

    Senza tabella [consiglio] ne aggiunge una minima, in fondo ai campi, con quella sola chiave: il motore
    completa il resto con i default, quindi il consiglio resta lo stesso a parte quella chiave."""
    righe = _spezza(testo)
    a, b = _righe_campi(righe)
    prima = _campi(testo)
    testate = [i for i in range(a + 1, b) if re.match(r"^\s*\[\s*consiglio\s*\]\s*(#.*)?$", righe[i])]
    if not testate and "consiglio" not in prima:
        fine_riga = "\r\n" if righe[0].endswith("\r\n") else "\n"
        nuove = list(righe)
        if not nuove[b - 1].endswith("\n"):
            nuove[b - 1] += fine_riga
        nuove[b:b] = [fine_riga, f"[consiglio]{fine_riga}", f"{chiave} = {_valore_toml(valore)}{fine_riga}"]
    elif len(testate) != 1:
        raise ErroreRichiesta("la scheda non ha una e una sola riga [consiglio]: va cambiata a mano.")
    else:
        h = testate[0]
        fine = next((i for i in range(h + 1, b) if re.match(r"^\s*\[", righe[i])), b)
        nuove = _imposta_riga(righe, h + 1, fine, chiave, valore, h + 1, "[consiglio]")
    nuovo = "".join(nuove)
    dopo = _campi(nuovo)
    atteso = dict(prima)
    atteso["consiglio"] = dict(prima.get("consiglio", {})) | {chiave: valore}
    if dopo != atteso:
        raise ErroreRichiesta(f"non riesco a cambiare solo «{chiave}» nella scheda: va cambiata a mano.")
    return nuovo


def imposta_in_cima(testo: str, chiave: str, valore: bool | int) -> str:
    """Il testo di dati/consigli.toml con `chiave = valore` tra le chiavi di primo livello."""
    righe = _spezza(testo)
    prima_tabella = next((i for i, r in enumerate(righe) if re.match(r"^\s*\[", r)), len(righe))
    nuove = _imposta_riga(righe, 0, prima_tabella, chiave, valore, prima_tabella, FILE_IMPOSTAZIONI)
    nuovo = "".join(nuove)
    try:
        prima = tomllib.loads(testo)
    except tomllib.TOMLDecodeError as e:
        raise ErroreRichiesta(f"{FILE_IMPOSTAZIONI} è scritto male ({e}).") from None
    if tomllib.loads(nuovo) != prima | {chiave: valore}:
        raise ErroreRichiesta(f"non riesco a cambiare solo «{chiave}» in {FILE_IMPOSTAZIONI}: va cambiato a mano.")
    return nuovo


# --- Azioni -----------------------------------------------------------------------------------

def _consigli(n: int) -> str:
    return "1 consiglio" if n == 1 else f"{n} consigli"


def applica(ric: Richiesta, radice: Path = RADICE) -> tuple[Path, str]:
    """Scrive la modifica; restituisce il file cambiato e un riassunto in italiano."""
    if ric.azione in AZIONI_CON_ID:
        s = trova_scheda(radice, ric.id)
        if ric.azione in ("togli", "fai-entrare"):
            chiave, valore = "attivo", ric.azione == "fai-entrare"
            # Default come nel motore: un evento è attivo se confermato, una guida luogo sempre.
            attuale = s.consiglio.get("attivo", s.stato == "confermato" if s.tipo == "evento" else True)
            riassunto = (f"rimesso nell'app il consiglio {ric.id}" if valore
                         else f"tolto dall'app il consiglio {ric.id}")
            gia = "è già nell'app" if valore else "è già fuori dall'app"
        else:
            chiave, valore = "citta", ric.azione == "citta-si"
            if valore and s.categoria in CATEGORIE_CON_BIGLIETTO:
                raise ErroreRichiesta(f"«{ric.id}» è un evento «{s.categoria}», con biglietti o posti limitati: "
                                      "non può essere per tutta la città.")
            attuale = s.consiglio.get("citta", False)
            riassunto = (f"consiglio {ric.id} per tutta la città" if valore
                         else f"consiglio {ric.id} non più per tutta la città")
            gia = "è già per tutta la città" if valore else "già non è per tutta la città"
        if attuale is valore:
            raise NienteDaCambiare(f"il consiglio «{ric.id}» {gia}.")
        testo = _leggi(s.percorso)
        s.percorso.write_bytes(imposta_nel_consiglio(testo, chiave, valore).encode("utf-8"))
        return s.percorso, riassunto

    percorso = radice / FILE_IMPOSTAZIONI
    if not percorso.is_file():
        raise ErroreRichiesta(f"manca il file {FILE_IMPOSTAZIONI}.")
    testo = _leggi(percorso)
    try:
        attuali = tomllib.loads(testo)
    except tomllib.TOMLDecodeError as e:
        raise ErroreRichiesta(f"{FILE_IMPOSTAZIONI} è scritto male ({e}).") from None
    if ric.azione == "in-home":
        chiave, valore = "in_home", ric.numero
        riassunto = f"in Home girano {_consigli(valore)}"
        if attuali.get(chiave, 3) == valore and not isinstance(attuali.get(chiave), bool):
            raise NienteDaCambiare(f"in Home girano già {_consigli(valore)}.")
    else:
        chiave, valore = "citta", ric.azione == "citta-accesi"
        riassunto = f"consigli per tutta la città {'accesi' if valore else 'spenti'}"
        if attuali.get(chiave, True) is valore:
            raise NienteDaCambiare(f"i consigli per tutta la città sono già {'accesi' if valore else 'spenti'}.")
    percorso.write_bytes(imposta_in_cima(testo, chiave, valore).encode("utf-8"))
    return percorso, riassunto


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--radice", type=Path, default=RADICE, help="cartella del repository (per le prove)")
    args = ap.parse_args(argv)
    corpo = os.environ["PANNELLO_CORPO"] if "PANNELLO_CORPO" in os.environ else sys.stdin.read()
    try:
        _, riassunto = applica(leggi_richiesta(corpo), args.radice)
    except ErroreRichiesta as e:
        print(f"Richiesta non valida: {e}", file=sys.stderr)
        return 2
    except NienteDaCambiare as e:
        print(f"Niente da cambiare: {e}", file=sys.stderr)
        return 3
    print(riassunto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
