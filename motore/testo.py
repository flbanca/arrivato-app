import html
import re
from .errori import SchedaError
from .gtfs import Gtfs
from .layout import rel_esterno

SEGNAPOSTO = re.compile(r"\{(fermata:)?([^{}|]+)(?:\|([^{}]+))?\}")
GRASSETTO = re.compile(r"\*\*(.+?)\*\*")
LINK = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)\s]+)\)")
IMMAGINE = re.compile(r"^!\[([^\]]+)\]\(([a-z0-9-]+\.(?:jpg|png)) (\d+)x(\d+)\)$")
DIDASCALIA = 'Le novità della città anche su Instagram: <a href="https://www.instagram.com/arrivato.app/" rel="noopener">@arrivato.app</a>'

def _inline(testo: str, gtfs: Gtfs, semplice: bool) -> str:
    def seg(m):
        fermata, chiave, etichetta = m.group(1), m.group(2).strip(), m.group(3)
        if fermata:
            f = gtfs.fermata(chiave)
            if f is None:
                raise SchedaError(f"la fermata {chiave} non esiste nel GTFS: controlla il codice sul cartello")
            if etichetta:
                # l'etichetta è già escapata (o è testo semplice): non si riscappa
                nome = etichetta.strip()
                return nome if semplice else f"<strong>{nome}</strong>"
            if semplice:
                return f"{f.nome} ({f.codice})"
            return f"<strong>{html.escape(f.nome)}</strong> ({f.codice})"
        if not gtfs.linea_esiste(chiave):
            raise SchedaError(f"la linea {chiave} non esiste nel GTFS")
        return chiave if semplice else f'<span class="line">{chiave}</span>'

    out = testo if semplice else html.escape(testo, quote=False)
    out = SEGNAPOSTO.sub(seg, out)
    return GRASSETTO.sub(r"\1" if semplice else r"<strong>\1</strong>", out)

def _sostituisci(testo: str, gtfs: Gtfs, semplice: bool) -> str:
    # I link vengono tolti prima dei segnaposto e del grassetto: così né gli
    # uni né gli altri entrano nell'URL. Tornano alla fine, con l'etichetta elaborata.
    link: list[tuple[str, str]] = []

    def tieni(m):
        etichetta, url = m.group(1), m.group(2)
        if not url.startswith("https://"):
            raise SchedaError(f"i link devono iniziare con https://: {url}")
        link.append((etichetta, url))
        return f"\x00{len(link) - 1}\x00"

    def ripristina(m):
        etichetta, url = link[int(m.group(1))]
        etichetta = _inline(etichetta, gtfs, semplice)
        if semplice:
            return etichetta
        return f'<a href="{html.escape(html.unescape(url))}" rel="{rel_esterno(html.unescape(url))}">{etichetta}</a>'

    out = _inline(LINK.sub(tieni, testo), gtfs, semplice)
    return re.sub(r"\x00(\d+)\x00", ripristina, out)

def in_linea(testo: str, gtfs: Gtfs) -> str:
    return _sostituisci(testo.strip(), gtfs, semplice=False)

def testo_semplice(testo: str, gtfs: Gtfs) -> str:
    """Come in_linea, ma senza tag e SENZA escape HTML: chi lo inserisce in HTML deve escapare."""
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
