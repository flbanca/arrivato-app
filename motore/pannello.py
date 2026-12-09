# motore/pannello.py
"""Elenco per il pannello «Eventi in città» (consigli/pannello.json).

Una voce per ogni scheda che può dare un consiglio nel feed, con la stessa regola del feed: ogni evento
(anche senza tabella [consiglio]: valgono i default) e ogni guida luogo con la tabella [consiglio].
Le voci ci sono anche se il consiglio è spento o concluso, così la proprietaria può togliere o far
rientrare qualunque consiglio dell'app. Solo dati già pubblici.
I nomi delle chiavi sono un contratto con la pagina del pannello (arrivato-dati): non cambiarli.
"""
from __future__ import annotations

import json
from datetime import datetime

from .elenchi import CATEGORIE_CON_BIGLIETTO
from .feed import FeedError, meta_evento, meta_luogo
from .tempo import ErroreTempo, iso, rome_datetime

CHIAVI_VOCE = ("id", "nome", "categoria", "fonte", "ultimo_controllo", "inizio", "fine", "linee",
               "attivo", "citta", "citta_permessa", "url")


def _data(valore, fine: bool) -> datetime | None:
    try:
        return rome_datetime(valore, fine) if valore is not None else None
    except ErroreTempo:
        return None


def _voce(meta: dict, attivo: bool, url: str, nome: str, categoria: str, fonte: str | None, ultimo) -> tuple:
    inizio = _data(meta["consiglio_start"], False)
    fine = _data(meta["consiglio_end"], True)
    linee = meta["consiglio_line_ids"]
    voce = {
        "id": meta["consiglio_id"],
        "nome": nome,
        "categoria": categoria or "",
        "fonte": fonte,
        "ultimo_controllo": ultimo.isoformat() if ultimo is not None else None,
        "inizio": iso(inizio) if inizio else None,
        "fine": iso(fine) if fine else None,
        "linee": list(linee) if isinstance(linee, list) else [],
        "attivo": attivo,
        "citta": meta["consiglio_city"] is True,
        "citta_permessa": categoria not in CATEGORIE_CON_BIGLIETTO,
        "url": url,
    }
    return fine, voce


def voci_pannello(luoghi, eventi, gtfs) -> list[dict]:
    """Le voci del pannello, ordinate per fine del consiglio e poi per id (senza fine in fondo)."""
    righe = []
    for l in luoghi:
        if l.consiglio is None:
            continue
        meta, attivo, url = meta_luogo(l)
        righe.append(_voce(meta, attivo, url, l.nome, l.categoria, None, l.ultimo_controllo))
    for ev in eventi:
        meta, attivo, url = meta_evento(ev, gtfs)
        righe.append(_voce(meta, attivo, url, ev.nome, ev.categoria, ev.fonte, ev.ultimo_controllo))
    visti: set[str] = set()
    for _, v in righe:
        if v["id"] in visti:
            raise FeedError(f"id {v['id']!r} usato da due consigli: il pannello non saprebbe quale cambiare")
        visti.add(v["id"])
    righe.sort(key=lambda r: (r[0] is None, r[0] or datetime.min, r[1]["id"]))
    return [v for _, v in righe]


def build_pannello(voci: list[dict], settings: dict, adesso: datetime) -> dict:
    return {
        "generato": iso(adesso),
        "impostazioni": {"citta": settings["cityTips"], "in_home": settings["homeCount"]},
        "eventi": voci,
    }


def dumps(pannello: dict) -> str:
    return json.dumps(pannello, ensure_ascii=False, indent=2) + "\n"
