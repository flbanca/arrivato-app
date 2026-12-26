"""Il giro del mattino: fonti, filtro, fermate, giorni liberi, file delle proposte.

Uso: python3 -m redazione [--oggi AAAA-MM-GG] [--stato DIR] [--giorni N]
"""
import argparse
import json
import sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from motore.gtfs import Gtfs
from redazione import atts, biblioteche, case, circolo, comune, museireali, ogr, scena
from redazione.fermate import migliori
from redazione.filtro import classifica
from redazione.modello import Proposta, proposta_in_json
from redazione.rete import ErroreFonte, scarica as scarica_vero
from redazione.slot import assegna

ROMA = ZoneInfo("Europe/Rome")
STATO = Path.home() / "Library/Application Support/arrivaTO/redazione"
FONTI = {"comune": comune.leggi, "atts": atts.leggi, "circolo": circolo.leggi, "ogr": ogr.leggi,
         "museireali": museireali.leggi, "biblioteche": biblioteche.leggi,
         "roccafranca": case.lettore("roccafranca"), "cecchipoint": case.lettore("cecchipoint"),
         "gallerie": scena.leggi_gallerie, "magazzino": scena.leggi_magazzino, "offtopic": scena.leggi_off_topic,
         "mau": scena.leggi_mau, "mao": scena.leggi_mao}
# Fonti con tanti eventi: al massimo questi per mattina, i più vicini; gli altri arrivano nei giorni dopo.
# Il Circolo ne dà uno solo (dal 18/12/2026), così non riempie la lista da solo; le Case contano insieme.
# Le fonti piccole («scena-») contano insieme anche loro; i loro avvisi hanno un limite a parte.
LIMITE = {"circolo": 1, "bct": 3, "case": 3, "scena": 3, "scena-avviso": 3}
ORDINE = {"entra": 0, "dubbio": 1, "avviso": 2}


def giro(oggi: date, radice: Path, stato: Path, scarica, giorni: int = 10) -> dict:
    esito, candidati = {}, []
    for nome, leggi in FONTI.items():
        try:
            candidati += leggi(scarica, oggi, giorni)
            esito[nome] = "ok"
        except (ErroreFonte, ValueError) as e:
            esito[nome] = f"errore: {e}"
        except Exception as e:           # un guasto imprevisto ferma solo questa fonte, non il giro
            esito[nome] = f"errore: {type(e).__name__}: {e}"
    visti_file = stato / "visti.json"
    visti = set(json.loads(visti_file.read_text())) if visti_file.exists() else set()
    gtfs = Gtfs.da_file(radice / "dati" / "fermate.json")
    proposte = []
    titoli = set()
    usati: dict[str, int] = {}
    def gia_aperta(c):                   # mostre piccole già aperte: dopo le novità, e una sola per mattina
        return c.id.startswith("scena-") and c.inizio < oggi
    for c in sorted(candidati, key=lambda c: (gia_aperta(c), c.inizio, c.id)):
        chiave = " ".join(c.titolo.lower().split())
        if c.id in visti or chiave in titoli:
            continue                     # stesso spettacolo in più date: basta la prima
        s, motivo = classifica(c, oggi)
        if s == "scarta":
            titoli.add(chiave)
            continue
        fonte = c.id.split("-", 1)[0]
        if fonte == "scena" and s == "avviso":
            fonte = "scena-avviso"       # le serate a pagamento non tolgono il posto a quelle da valutare
        if fonte == "scena" and gia_aperta(c):
            if usati.get("scena-aperta"):
                continue
            usati["scena-aperta"] = usati.get(fonte, 0) < LIMITE[fonte]
        if fonte in LIMITE and usati.get(fonte, 0) >= LIMITE[fonte]:
            continue                     # resta fuori dai visti: torna domani
        usati[fonte] = usati.get(fonte, 0) + 1
        titoli.add(chiave)
        fermate = migliori(gtfs, c.coordinate) if c.coordinate else []
        proposte.append(Proposta(candidato=c, stato=s, motivo=motivo, fermate=fermate))
    coda = json.loads((radice / "social" / "posts.json").read_text(encoding="utf-8"))
    assegna(proposte, coda, oggi, giorni)
    proposte.sort(key=lambda p: (ORDINE[p.stato], p.giorno or p.candidato.inizio, p.candidato.id))
    out = {"data": oggi.isoformat(), "generato": datetime.now(ROMA).isoformat(timespec="seconds"),
           "fonti": esito, "proposte": [proposta_in_json(p) for p in proposte]}
    (stato / "proposte").mkdir(parents=True, exist_ok=True)
    (stato / "proposte" / f"{oggi.isoformat()}.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    visti_file.write_text(json.dumps(sorted(visti | {p.candidato.id for p in proposte}), indent=0) + "\n")
    return out


def main(argv=None) -> int:
    a = argparse.ArgumentParser(prog="python3 -m redazione")
    a.add_argument("--oggi", type=date.fromisoformat, default=None)
    a.add_argument("--stato", type=Path, default=STATO)
    a.add_argument("--giorni", type=int, default=10)
    x = a.parse_args(argv)
    oggi = x.oggi or datetime.now(ROMA).date()
    out = giro(oggi, Path(__file__).resolve().parent.parent, x.stato, scarica_vero, x.giorni)
    conta = {s: sum(p["stato"] == s for p in out["proposte"]) for s in ORDINE}
    print(f"{oggi}: {conta['entra']} entrano, {conta['dubbio']} in dubbio, {conta['avviso']} avvisi; fonti {out['fonti']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
