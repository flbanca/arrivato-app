# Le frasi visibili di una pagina di servizio, per provare che il nuovo aspetto non cambia i testi.
# Uso: python3.12 scripts/testi_servizio.py <file.html | ->   (una frase per riga)
import sys
from html.parser import HTMLParser

VUOTI = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
FUORI = {"head", "script", "style", "footer", "template"}
BLOCCHI = {"p", "li", "h1", "h2", "h3", "h4", "h5", "h6", "summary", "dt", "dd", "td", "th", "tr", "ul", "ol", "dl",
           "table", "section", "article", "main", "div", "header", "nav", "details", "figure", "figcaption",
           "blockquote", "pre", "address", "br", "hr", "body", "html"}


class _Frasi(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.pila: list[tuple[str, bool, bool, bool]] = []  # (tag, salta)
        self.salto = 0
        self.frasi: list[str] = []
        self.corrente: list[str] = []

    def _chiudi(self):
        testo = " ".join("".join(self.corrente).split())
        if testo:
            self.frasi.append(testo)
        self.corrente = []

    def _salta(self, tag, a, genitore):
        classi = (a.get("class") or "").split()
        return (tag in FUORI
                or (tag == "header" and "sitebar" in classi)
                or (tag == "nav" and genitore == ("div", "wrap"))   # vecchia testata
                or (tag == "nav" and "in-pagina" in classi)         # indice «In questa pagina»
                or (tag == "p" and "lang-switch" in classi)         # link della lingua
                or (tag == "a" and "lingua" in classi)
                or a.get("aria-hidden") == "true")

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in BLOCCHI or (tag == "a" and "button" in (a.get("class") or "").split()):
            self._chiudi()
        if tag in VUOTI:
            return
        genitore = None
        if self.pila:
            g = self.pila[-1]
            genitore = (g[0], "wrap" if g[2] else "")
        salta = self._salta(tag, a, genitore)
        classi = (a.get("class") or "").split()
        self.pila.append((tag, salta, "wrap" in classi, tag == "a" and "button" in classi))
        if salta:
            self.salto += 1

    def handle_startendtag(self, tag, attrs):
        if tag in BLOCCHI:
            self._chiudi()

    def handle_endtag(self, tag):
        if tag in BLOCCHI or any(t[0] == "a" and t[3] for t in self.pila[-1:]) and tag == "a":
            self._chiudi()
        for i in range(len(self.pila) - 1, -1, -1):
            if self.pila[i][0] == tag:
                for t in self.pila[i:]:
                    if t[1]:
                        self.salto -= 1
                del self.pila[i:]
                break

    def handle_data(self, dati):
        if not self.salto:
            self.corrente.append(dati)


def frasi(html: str) -> list[str]:
    """Le frasi visibili: il testo fuori da head, script, style e footer, diviso a ogni elemento di blocco,
    con gli spazi compressi. Salta anche navigazione e ripetizioni, che non sono testo della pagina:
    la testata (header.sitebar e il vecchio nav dentro div.wrap, già provata da test_testata), il link della
    lingua (p.lang-switch, a.lingua), l'indice nav.in-pagina e tutto ciò che ha aria-hidden="true"."""
    p = _Frasi()
    p.feed(html)
    p._chiudi()
    return p.frasi


if __name__ == "__main__":
    sorgente = sys.stdin.read() if sys.argv[1] == "-" else open(sys.argv[1], encoding="utf-8").read()
    print("\n".join(frasi(sorgente)))
