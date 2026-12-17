# motore/arrivi.py
# Arrivi in fermata sul sito (issue flbanca/arrivato#301): l'elenco leggero delle fermate per la ricerca,
# l'interruttore in dati/arrivi.toml e la pagina /arrivi/. Gli arrivi li chiede il browser a Muoversi a Torino
# (arrivi/arrivi.mjs); il motore prepara solo i file statici.
import json
import tomllib
from pathlib import Path

from .errori import SchedaError
from .layout import BASE, app_store, play, briciole_jsonld, con_arrivato, e, head, jsonld, piede, testata

FILE_IMPOSTAZIONI = "dati/arrivi.toml"

TITOLO = "Arrivi in fermata a Torino in tempo reale – arrivaTO"
DESCRIZIONE = ("Scrivi il nome o il numero della fermata e vedi quando passano bus, tram e metro a Torino, "
               "in tempo reale. Gratis, senza account. App non ufficiale.")
H1 = "Arrivi in fermata a Torino"
LEDE = "Quando passa il prossimo bus, tram o metro alla tua fermata: in tempo reale, senza installare niente."
OG_ALT = "arrivaTO: gli arrivi in fermata di bus, tram e metro a Torino, in tempo reale."

DOMANDE = [
    ("Dove trovo il numero della fermata?",
     "È scritto sulla palina, sotto il nome della fermata. Se non lo vedi, cerca la fermata per nome: "
     "nei suggerimenti trovi anche la via e le linee che passano, così riconosci quella giusta."),
    ("Cosa vogliono dire «live», «In arrivo» e «Nessun mezzo in vista»?",
     "«Live» vuol dire che il tempo arriva dal mezzo in viaggio, in tempo reale. «In arrivo» vuol dire che il mezzo "
     "di quella corsa è in strada; «Previsto» che GTT gli ha già assegnato un mezzo. «Solo orario» è l’orario "
     "programmato. «Nessun mezzo in vista» è un passaggio solo da orario, entro 12 minuti, per cui GTT non mostra "
     "nessun mezzo: spesso non passa, quindi guarda il passaggio dopo."),
    ("Ogni quanto si aggiornano gli arrivi?",
     "Ogni 30 secondi, finché la pagina è aperta e la stai guardando. Se cambi scheda o blocchi il telefono, "
     "la pagina smette di chiedere i dati e riprende quando torni."),
    ("Da dove vengono i dati?",
     "Dal servizio pubblico Muoversi a Torino (5T), con i dati di GTT S.p.A. arrivaTO è un’app non ufficiale, "
     "non affiliata né approvata da GTT o 5T."),
    ("Cosa fa l’app in più?",
     "Ritrova le tue fermate con un tocco, ti mostra dove si trova il mezzo lungo la linea, calcola il percorso "
     "e ti avvisa quando scendere, anche con il telefono bloccato. È gratis, senza pubblicità e senza account."),
]


def attivo(radice: Path) -> bool:
    """L'interruttore di emergenza: false spegne gli arrivi sul sito al prossimo build."""
    p = radice / FILE_IMPOSTAZIONI
    if not p.is_file():
        raise SchedaError("manca il file", FILE_IMPOSTAZIONI)
    valore = tomllib.loads(p.read_text(encoding="utf-8")).get("attivo")
    if not isinstance(valore, bool):
        raise SchedaError("attivo deve essere true o false", FILE_IMPOSTAZIONI, "attivo")
    return valore


def indice_fermate(grezze: list[dict], acceso: bool) -> dict:
    """[[codice, nome, via, [linee]], ...] da dati/fermate.json, ordinato per codice. Spento: elenco vuoto."""
    if not acceso:
        return {"attivo": False, "fermate": []}
    viste, fermate = set(), []
    for f in grezze:
        codice = str(f.get("c") or "").strip()
        if not codice or codice in viste:
            continue
        viste.add(codice)
        fermate.append([codice, f.get("n") or codice, f.get("h") or "", list(f.get("l") or [])])
    fermate.sort(key=lambda x: (len(x[0]), x[0]))
    return {"attivo": True, "fermate": fermate}


def dumps_indice(indice: dict) -> str:
    return json.dumps(indice, ensure_ascii=False, separators=(",", ":")) + "\n"


def riquadro(ident: str, campagna: str, corta: bool, pagina: bool, rientro: str = "      ", fermata: str | None = None) -> str:
    """Il riquadro della ricerca: identico nella home (corta), nella pagina /arrivi/ (pagina) e nelle pagine delle
    fermate (fermata: si apre già su quella fermata)."""
    attributi = " data-corta" if corta else ""
    attributi += " data-pagina" if pagina else ""
    attributi += f' data-fermata="{e(fermata)}"' if fermata else ""
    righe = f'''<section class="arrivi" data-arrivi{attributi} aria-labelledby="{ident}-titolo">
  <h2 id="{ident}-titolo">Quando passa alla tua fermata?</h2>
  <div class="arrivi-cerca">
    <label class="arrivi-campo">
      <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
      <input id="{ident}-q" type="search" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="{ident}-sugg" autocomplete="off" spellcheck="false" placeholder="Nome o numero della fermata" aria-label="Nome o numero della fermata">
    </label>
    <!-- [html-validate-disable-next prefer-native-element -- casella con suggerimenti: lo schema ARIA combobox vuole un listbox, non un select] -->
    <ul id="{ident}-sugg" class="arrivi-sugg" role="listbox" aria-label="Fermate trovate" hidden></ul>
  </div>
  <div class="arrivi-esito"></div>
  <p class="arrivi-annuncio" aria-live="polite"></p>
  <div class="arrivi-dopo" hidden>
    <p>Con l’app ritrovi questa fermata con un tocco, vedi dove si trova il mezzo e ti avvisa quando scendere.</p>
    <a class="arrivi-cta" data-store="apple" href="{e(app_store(campagna))}">Scarica sull’App Store</a>
    <a class="arrivi-cta" data-store="play" href="{e(play(campagna))}">Scarica su Google Play</a>
  </div>
  <p class="arrivi-fonte">App non ufficiale · Dati GTT S.p.A. · Muoversi a Torino – 5T</p>
  <noscript><p class="arrivi-msg">Per vedere gli arrivi serve JavaScript. Li trovi anche nell’app.</p></noscript>
</section>'''
    return "\n".join(rientro + r if r else r for r in righe.split("\n"))


def faq_jsonld() -> dict:
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": d, "acceptedAnswer": {"@type": "Answer", "text": r}} for d, r in DOMANDE]}


def pagina_arrivi() -> str:
    voci = [("Arrivi in fermata", "/arrivi/")]
    extra = ['  <link rel="stylesheet" href="/arrivi/arrivi.css">',
             '  <script type="module" src="/arrivi/arrivi.mjs"></script>',
             jsonld(briciole_jsonld(voci)), jsonld(faq_jsonld())]
    testa = head(TITOLO, DESCRIZIONE, "arrivi/", f"{BASE}og.jpg", OG_ALT, extra, og_type="website")
    domande = "\n".join(
        f'        <details>\n          <summary>{e(d)}</summary>\n          <p>{e(r)}</p>\n        </details>'
        for d, r in DOMANDE)
    corpo = f'''<body>
{testata(None)}
  <div class="wrap wide guide arrivi-pagina">
    <main class="guide-main">
      <div class="cover cover-indice">
        <h1>{e(H1)}</h1>
        <p class="sottotitolo">{e(LEDE)}</p>
      </div>
{riquadro("arrivi", "sito-arrivi", corta=False, pagina=True)}
      <p class="arrivi-elenco"><a class="arrivi-tutti" href="/fermate/">Tutte le fermate GTT, per nome</a> · <a class="arrivi-tutti" href="/linee/">Tutte le linee</a></p>
      <section class="arrivi-domande" aria-labelledby="domande">
        <h2 id="domande">Domande</h2>
{domande}
      </section>
{con_arrivato(None, "sito-arrivi")}
    </main>
{piede()}
  </div>
</body>
</html>
'''
    return testa + "\n" + corpo
