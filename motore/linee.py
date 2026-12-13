"""Una pagina per ogni linea GTT: /linee/<linea>/ con il percorso principale nelle due direzioni (issue flbanca/arrivato#310).

Dati da dati/linee.json, scritto da scripts/linee_da_gtfs.py. Ogni fermata del percorso porta alla sua pagina
(/fermate/<numero>/), dove ci sono gli arrivi in tempo reale, e mostra le altre linee che ci passano. L'indice /linee/
è diviso in metro, tram, bus urbani e suburbani, extraurbani.
"""
import re
from typing import NamedTuple

from .layout import BASE, briciole_jsonld, con_arrivato, e, head, jsonld, piede, testata

TIPI = {"metro": "Metro", "tram": "Tram", "bus": "Bus", "extra": "Bus extraurbano"}
SEZIONI = [("metro", "Metro"), ("tram", "Tram"), ("bus", "Bus urbani e suburbani"), ("extra", "Bus extraurbani")]


class Direzione(NamedTuple):
    verso: str
    fermate: tuple[str, ...]


class Linea(NamedTuple):
    nome: str
    slug: str
    tipo: str
    descrizione: str
    direzioni: tuple[Direzione, ...]


def slug(nome: str) -> str:
    """«4» → «4», «58/» → «58-barrato», «13+» → «13-piu», «16 CD» → «16-cd», «STAR 1» → «star-1»."""
    s = nome.strip().lower().replace("/", " barrato").replace("+", " piu")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def carica(dati: dict) -> list[Linea]:
    linee, visti = [], set()
    for r in dati.get("linee", []):
        s = slug(r["n"])
        if not s or s in visti:
            continue
        visti.add(s)
        linee.append(Linea(r["n"], s, r.get("t", "bus"), r.get("nome", ""),
                           tuple(Direzione(d.get("verso", ""), tuple(d.get("f", []))) for d in r.get("dir", []))))
    return linee


def pagine_per_nome(linee: list[Linea]) -> dict[str, str]:
    """Nome della linea → indirizzo della sua pagina, per i collegamenti dalle pagine delle fermate."""
    return {l.nome: f"/linee/{l.slug}/" for l in linee}


def etichetta(l: Linea) -> str:
    return f"Metro {l.nome}" if l.tipo == "metro" else f"Linea {l.nome}"


def _maiuscola(testo: str) -> str:
    return testo[:1].upper() + testo[1:]


def _capolinea(l: Linea, nomi: dict[str, str]) -> tuple[str, str] | None:
    if not l.direzioni or not l.direzioni[0].fermate:
        return None
    d = l.direzioni[0]
    return nomi.get(d.fermate[0], d.fermate[0]), d.verso or nomi.get(d.fermate[-1], d.fermate[-1])


def mete(l: Linea, nomi: dict[str, str]) -> list[str]:
    """Il titolo di ogni direzione. Se le due direzioni hanno lo stesso cartello («Chieri» e «Chieri», le circolari),
    si usa il nome dell'ultima fermata, senza «Cap»; se coincide ancora, si aggiunge da dove parte."""
    titoli = [d.verso for d in l.direzioni]
    if len(set(titoli)) < len(titoli):
        titoli = [re.sub(r"\s+Cap$", "", nomi.get(d.fermate[-1], d.fermate[-1])) for d in l.direzioni]
    if len(set(titoli)) < len(titoli):
        titoli = [f"{t} (da {nomi.get(d.fermate[0], d.fermate[0])})" for t, d in zip(titoli, l.direzioni)]
    return titoli


def titolo(l: Linea) -> str:
    return f"{etichetta(l)} GTT: percorso e fermate, arrivi in tempo reale – arrivaTO"


def descrizione(l: Linea, nomi: dict[str, str]) -> str:
    estremi = _capolinea(l, nomi)
    tratta = f", da {estremi[0]} a {estremi[1]}" if estremi else ""
    chi = f"della metro {l.nome}" if l.tipo == "metro" else f"della linea {l.nome}"
    return (f"Il percorso {chi} GTT a Torino{tratta}: "
            "tutte le fermate in ordine, ognuna con gli arrivi in tempo reale. App non ufficiale.")


def _fermata(codice: str, nome: str, altre: tuple[str, ...], con_pagina: bool) -> str:
    testo = f'<b>{e(nome)}</b> <span class="num">fermata {e(codice)}</span>'
    voce = f'<a href="/fermate/{e(codice)}/">{testo}</a>' if con_pagina else f"<span>{testo}</span>"
    cambi = ""
    if altre:
        cambi = '<span class="linea-cambi"><span class="visually-hidden">Altre linee: </span>' + "".join(
            f'<span class="line">{e(a)}</span>' for a in altre) + "</span>"
    return f"          <li>{voce}{cambi}</li>"


def pagina_linea(l: Linea, nomi: dict[str, str], linee_fermata: dict[str, tuple[str, ...]], con_pagina: set[str]) -> str:
    """nomi: numero → nome della fermata; linee_fermata: numero → linee che ci passano; con_pagina: fermate con pagina."""
    percorso = f"linee/{l.slug}/"
    voci = [("Linee", "/linee/"), (etichetta(l), f"/{percorso}")]
    extra = ['  <link rel="stylesheet" href="/fermate/fermate.css">', jsonld(briciole_jsonld(voci))]
    testa = head(titolo(l), descrizione(l, nomi), percorso, f"{BASE}og.jpg", f"arrivaTO: {etichetta(l)} GTT.", extra, og_type="website")
    sotto = " · ".join(x for x in (TIPI.get(l.tipo, "Bus"), _maiuscola(l.descrizione)) if x)
    blocchi = []
    for i, (d, verso) in enumerate(zip(l.direzioni, mete(l, nomi))):
        righe = "\n".join(
            _fermata(c, nomi.get(c, c), tuple(x for x in linee_fermata.get(c, ()) if x != l.nome), c in con_pagina)
            for c in d.fermate)
        partenza = nomi.get(d.fermate[0], d.fermate[0])
        blocchi.append(f'''      <section class="fermata-blocco" aria-labelledby="dir{i}">
        <h2 id="dir{i}">Verso {e(verso)}</h2>
        <p class="fermata-nota">Da {e(partenza)}, {len(d.fermate)} fermate.</p>
        <ol class="linea-fermate">
{righe}
        </ol>
      </section>''')
    corpo = f'''<body>
{testata(None)}
  <div class="wrap wide guide fermata-pagina linea-pagina">
    <main class="guide-main">
      <div class="cover cover-indice">
        <h1>{e(etichetta(l))}</h1>
        <p class="sottotitolo">{e(sotto)}</p>
      </div>
      <p class="linea-intro">Apri una fermata per vedere quando passa il prossimo {e(l.nome)} e le altre linee in tempo reale.</p>
      <div class="linea-direzioni">
{chr(10).join(blocchi)}
      </div>
      <p class="fermata-nota linea-nota">Percorso principale, quello della maggior parte delle corse: alcune corse possono fare un tragitto più corto o diverso.</p>
      <p class="fermata-tutte"><a href="/linee/">Tutte le linee GTT</a> · <a href="/fermate/">Tutte le fermate</a></p>
{con_arrivato(l.nome, "sito-linee")}
    </main>
{piede()}
  </div>
</body>
</html>
'''
    return testa + "\n" + corpo


def pagina_indice(linee: list[Linea], nomi: dict[str, str]) -> str:
    extra = ['  <link rel="stylesheet" href="/fermate/fermate.css">', jsonld(briciole_jsonld([("Linee", "/linee/")]))]
    testa = head("Linee GTT a Torino: percorsi e fermate di metro, tram e bus – arrivaTO",
                 f"Le {len(linee)} linee GTT di Torino e dintorni: metro, tram, bus urbani ed extraurbani, ognuna con il percorso, "
                 "le fermate in ordine e gli arrivi in tempo reale. App non ufficiale.",
                 "linee/", f"{BASE}og.jpg", "arrivaTO: linee GTT a Torino.", extra, og_type="website")
    sezioni = []
    for chiave, nome in SEZIONI:
        gruppo = [l for l in linee if l.tipo == chiave]
        if not gruppo:
            continue
        voci = "\n".join(
            f'          <li><a href="/linee/{l.slug}/"><span class="line">{e(l.nome)}</span> <span class="linea-nome">{e(_maiuscola(l.descrizione))}</span></a></li>'
            for l in gruppo)
        sezioni.append(f'''      <section class="fermata-blocco" aria-labelledby="{chiave}">
        <h2 id="{chiave}">{e(nome)}</h2>
        <ul class="linee-elenco">
{voci}
        </ul>
      </section>''')
    corpo = f'''<body>
{testata(None)}
  <div class="wrap wide guide fermate-indice linee-indice">
    <main class="guide-main">
      <div class="cover cover-indice">
        <h1>Linee GTT a Torino</h1>
        <p class="sottotitolo">Scegli una linea per vedere il percorso e le fermate. Ogni fermata ha gli arrivi in tempo reale.</p>
      </div>
{chr(10).join(sezioni)}
      <p class="fermata-tutte"><a href="/fermate/">Tutte le fermate GTT, per nome</a></p>
{con_arrivato(None, "sito-linee")}
    </main>
{piede()}
  </div>
</body>
</html>
'''
    return testa + "\n" + corpo
