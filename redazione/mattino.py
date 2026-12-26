"""Il mattino di Redazione: cosa chiedere oggi, le risposte della owner, la riga della notifica.

Uso:
  python3 -m redazione.mattino riga [--oggi AAAA-MM-GG] [--stato DIR]
  python3 -m redazione.mattino letto [--oggi AAAA-MM-GG] [--stato DIR]    (dopo che la notifica è partita)
  python3 -m redazione.mattino lista [--oggi AAAA-MM-GG] [--stato DIR] [--massimo N]
  python3 -m redazione.mattino registra ID RISPOSTA [--nota TESTO] [--stato DIR]

Una proposta si chiede il giorno in cui il motore la trova e, se resta senza risposta
o con «più tardi», ancora il giorno dopo. Poi non torna più.
"""
import argparse
import json
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROMA = ZoneInfo("Europe/Rome")
STATO = Path.home() / "Library/Application Support/arrivaTO/redazione"
CODA = Path(__file__).resolve().parent.parent / "social" / "posts.json"
DATA_RICONTROLLO = re.compile(r"\s*(\d{1,2})/(\d{1,2})\s*:\s*(.+)", re.S)
RISPOSTE = {"teniamo", "scarta", "piu-tardi", "pubblicato", "ricontrollato"}
CHIUSE = {"teniamo", "scarta", "pubblicato"}
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio",
        "agosto", "settembre", "ottobre", "novembre", "dicembre"]
NOMI_FONTI = {"comune": "La Città", "atts": "ATTS", "circolo": "Circolo dei lettori", "ogr": "OGR",
              "museireali": "Musei Reali", "biblioteche": "Biblioteche civiche",
              "roccafranca": "Cascina Roccafranca", "cecchipoint": "Cecchi Point",
              "gallerie": "Torino Art Galleries", "magazzino": "Magazzino sul Po", "offtopic": "Off Topic",
              "mau": "MAU", "mao": "MAO"}
RANGO_FORMATO = {"post": 0, "storia": 0, "consiglio e storia": 0, "consiglio": 1}
LUNGHEZZA_TITOLO = 60


def _proposte(stato: Path, giorno: date) -> dict | None:
    f = stato / "proposte" / f"{giorno.isoformat()}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def decisioni(stato: Path) -> dict[str, str]:
    """L'ultima risposta data per ogni proposta."""
    f = stato / "decisioni.jsonl"
    out = {}
    if f.exists():
        for r in f.read_text(encoding="utf-8").splitlines():
            if r.strip():
                d = json.loads(r)
                out[d["id"]] = d["risposta"]
    return out


def registra(stato: Path, id_: str, risposta: str, ora: datetime, nota: str = "") -> None:
    if risposta not in RISPOSTE:
        raise ValueError(f"risposta sconosciuta: {risposta} (valide: {', '.join(sorted(RISPOSTE))})")
    stato.mkdir(parents=True, exist_ok=True)
    riga_ = {"id": id_, "risposta": risposta, "ora": ora.isoformat(timespec="seconds"), "nota": nota}
    with (stato / "decisioni.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(riga_, ensure_ascii=False) + "\n")


def da_chiedere(stato: Path, oggi: date, massimo: int = 8) -> list[dict]:
    chiuse = {k for k, v in decisioni(stato).items() if v in CHIUSE}
    scelte, presi = [], set()
    for giorno in (oggi, oggi - timedelta(days=1)):
        dati = _proposte(stato, giorno)
        if not dati:
            continue
        for p in dati["proposte"]:
            if p["stato"] not in ("entra", "dubbio") or p["id"] in chiuse or p["id"] in presi:
                continue
            if date.fromisoformat(p["fine"]) < oggi:
                continue
            p = {**p, "da_ieri": giorno != oggi}
            if p["giorno"] and date.fromisoformat(p["giorno"]) < oggi:
                p.update(giorno=None, formato="consiglio")   # il giorno del post è passato
            presi.add(p["id"])
            scelte.append(p)
    scelte.sort(key=lambda p: (p["stato"] != "entra", RANGO_FORMATO.get(p["formato"], 2),
                               p["giorno"] or p["inizio"], p["id"]))
    return scelte[:massimo]


def avvisi(stato: Path, oggi: date) -> list[str]:
    dati = _proposte(stato, oggi) or {"proposte": []}
    return [p["titolo"] for p in dati["proposte"] if p["stato"] == "avviso"]


def ricontrolli(coda: dict, oggi: date, fatti: set[str] = frozenset()) -> list[dict]:
    """I «check_before» con una data («14/12: ricontrollare …») già arrivata, per i post che devono ancora uscire.

    `fatti` sono gli id già registrati come «ricontrollo:<id del post>».
    """
    out = []
    for p in coda["posts"]:
        if p.get("status") != "scheduled":
            continue
        uscita = datetime.fromisoformat(p["publish_at"]).astimezone(ROMA).date()
        if uscita < oggi or f"ricontrollo:{p['id']}" in fatti:
            continue
        for voce in p.get("check_before") or []:
            m = DATA_RICONTROLLO.fullmatch(voce)
            if not m:
                continue
            giorno, mese, cosa = int(m[1]), int(m[2]), m[3].strip()
            quando = date(uscita.year, mese, giorno)
            if quando > uscita:
                quando = date(uscita.year - 1, mese, giorno)
            if quando <= oggi:
                out.append({"id": p["id"], "uscita": p["publish_at"], "giorno": quando.isoformat(), "cosa": cosa})
    return sorted(out, key=lambda r: (r["uscita"], r["id"]))


def _data(d: date, oggi: date) -> str:
    testo = f"{d.day} {MESI[d.month - 1]}"
    return testo if d.year == oggi.year else f"{testo} {d.year}"


def _quando(p: dict, oggi: date) -> str:
    inizio, fine = date.fromisoformat(p["inizio"]), date.fromisoformat(p["fine"])
    if inizio <= oggi:
        return "oggi" if fine == oggi else f"fino al {_data(fine, oggi)}"
    return f"il {_data(inizio, oggi)}" if inizio == fine else f"dal {_data(inizio, oggi)}"


def _corto(titolo: str) -> str:
    titolo = " ".join(titolo.split())
    if len(titolo) <= LUNGHEZZA_TITOLO:
        return titolo
    return titolo[:LUNGHEZZA_TITOLO].rsplit(" ", 1)[0].rstrip(" :,;.-") + "…"


def riga(stato: Path, oggi: date) -> str:
    dati = _proposte(stato, oggi)
    if dati is None:
        return "Fra, stamattina il motore non ha girato. Scrivimi in Redazione e guardo cosa è successo."
    lista = da_chiedere(stato, oggi, massimo=1000)
    if not lista:
        testo = "Fra, oggi niente di nuovo da decidere."
    else:
        p, n = lista[0], len(lista)
        parola = "proposta" if n == 1 else "proposte"
        testo = f"Fra, {n} {parola}: {_corto(p['titolo'])}, {_quando(p, oggi)}. Rispondi in Redazione."
    giu = [NOMI_FONTI.get(k, k) for k, v in dati["fonti"].items() if v != "ok"]
    if giu:
        testo += f" {' e '.join(giu)} non {'ha' if len(giu) == 1 else 'hanno'} risposto."
    return testo


def segna_letto(stato: Path, oggi: date) -> None:
    (stato / "letti").mkdir(parents=True, exist_ok=True)
    (stato / "letti" / oggi.isoformat()).touch()


def letto(stato: Path, oggi: date) -> bool:
    return (stato / "letti" / oggi.isoformat()).exists()


def main(argv=None) -> int:
    a = argparse.ArgumentParser(prog="python3 -m redazione.mattino")
    a.add_argument("comando", choices=["riga", "letto", "lista", "registra"])
    a.add_argument("id", nargs="?")
    a.add_argument("risposta", nargs="?")
    a.add_argument("--nota", default="")
    a.add_argument("--oggi", type=date.fromisoformat, default=None)
    a.add_argument("--stato", type=Path, default=STATO)
    a.add_argument("--massimo", type=int, default=8)
    x = a.parse_args(argv)
    ora = datetime.now(ROMA)
    oggi = x.oggi or ora.date()
    if x.comando == "riga":
        print(riga(x.stato, oggi))
    elif x.comando == "letto":
        segna_letto(x.stato, oggi)
    elif x.comando == "lista":
        coda = json.loads(CODA.read_text(encoding="utf-8"))
        out = {"da_chiedere": da_chiedere(x.stato, oggi, x.massimo), "avvisi": avvisi(x.stato, oggi),
               "ricontrolli": ricontrolli(coda, oggi, set(decisioni(x.stato)))}
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        if not (x.id and x.risposta):
            a.error("registra vuole ID e RISPOSTA")
        registra(x.stato, x.id, x.risposta, ora, x.nota)
        print(f"{x.id}: {x.risposta}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
