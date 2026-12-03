import html
import re
from .errori import SchedaError
from .gtfs import Gtfs

SEGNAPOSTO = re.compile(r"\{(fermata:)?([^{}|]+)(?:\|([^{}]+))?\}")
GRASSETTO = re.compile(r"\*\*(.+?)\*\*")
LINK = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)\s]+)\)")
IMMAGINE = re.compile(r"^!\[([^\]]+)\]\(([a-z0-9-]+\.(?:jpg|png)) (\d+)x(\d+)\)$")
DIDASCALIA = 'Le novità della città anche su Instagram: <a href="https://www.instagram.com/arrivato.app/" rel="noopener">@arrivato.app</a>'

def _sostituisci(testo: str, gtfs: Gtfs, semplice: bool) -> str:
    def seg(m):
        fermata, chiave, etichetta = m.group(1), m.group(2).strip(), m.group(3)
        if fermata:
            f = gtfs.fermata(chiave)
            if f is None:
                raise SchedaError(f"la fermata {chiave} non esiste nel GTFS: controlla il codice sul cartello")
            nome = etichetta.strip() if etichetta else f"{f.nome} ({f.codice})"
            if semplice:
                return nome
            if etichetta:
                return f"<strong>{html.escape(nome)}</strong>"
            return f"<strong>{html.escape(f.nome)}</strong> ({f.codice})"
        if not gtfs.linea_esiste(chiave):
            raise SchedaError(f"la linea {chiave} non esiste nel GTFS")
        return chiave if semplice else f'<span class="line">{html.escape(chiave)}</span>'

    def link(m):
        etichetta, url = m.group(1), m.group(2)
        if not url.startswith("https://"):
            raise SchedaError(f"i link devono iniziare con https://: {url}")
        if semplice:
            return etichetta
        return f'<a href="{html.escape(html.unescape(url))}" rel="noopener">{etichetta}</a>'

    out = testo if semplice else html.escape(testo, quote=False)
    out = SEGNAPOSTO.sub(seg, out)
    out = LINK.sub(link, out)
    out = GRASSETTO.sub(r"\1" if semplice else r"<strong>\1</strong>", out)
    return out

def in_linea(testo: str, gtfs: Gtfs) -> str:
    return _sostituisci(testo.strip(), gtfs, semplice=False)

def testo_semplice(testo: str, gtfs: Gtfs) -> str:
    return _sostituisci(testo.strip(), gtfs, semplice=True)

def blocchi(md: str, gtfs: Gtfs) -> str:
    parti = []
    for blocco in re.split(r"\n\s*\n", md.strip()):
        righe = [r.strip() for r in blocco.split("\n") if r.strip()]
        if not righe:
            continue
        m = IMMAGINE.match(righe[0]) if len(righe) == 1 else None
        if m:
            alt, src, w, h = m.groups()
            parti.append(f'<figure class="social">\n  <img src="{src}" width="{w}" height="{h}" loading="lazy" alt="{html.escape(alt)}">\n'
                         f'  <figcaption>{DIDASCALIA}</figcaption>\n</figure>')
        elif all(r.startswith("- ") for r in righe):
            voci = "\n".join(f"<li>{in_linea(r[2:], gtfs)}</li>" for r in righe)
            parti.append(f"<ul>\n{voci}\n</ul>")
        elif all(r.startswith("> ") for r in righe):
            parti.append(f'<p class="note">{in_linea(" ".join(r[2:] for r in righe), gtfs)}</p>')
        else:
            parti.append(f"<p>{in_linea(' '.join(righe), gtfs)}</p>")
    return "\n".join(parti)
