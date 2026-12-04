import html
import re
from functools import cache
from pathlib import Path

CARTELLA = Path(__file__).resolve().parent.parent / "icone"
ICONE = ("directions_walk", "directions_bus", "tram", "subway", "train", "schedule", "location_on", "search",
         "stadium", "museum", "flight", "storefront", "theater_comedy", "park", "school", "arrow_forward", "help", "info", "event",
         "chevron_left", "chevron_right")
ICONA_CATEGORIA = {
    "stadi-e-arene": "stadium", "musei": "museum", "stazioni-e-aeroporto": "flight", "piazze-e-mercati": "storefront",
    "teatri-e-concerti": "theater_comedy", "parchi": "park", "universita-e-ospedali": "school",
}
ICONA_MODO = {"piedi": "directions_walk", "bus": "directions_bus", "tram": "tram", "metro": "subway", "treno": "train"}
VIEWBOX = re.compile(r'viewBox="([^"]+)"')
PATH = re.compile(r"<path[^>]*/>|<path[^>]*>.*?</path>", re.S)

@cache
def _forme(nome: str) -> tuple[str, str]:
    svg = (CARTELLA / f"{nome}.svg").read_text(encoding="utf-8")
    return VIEWBOX.search(svg).group(1), "".join(PATH.findall(svg))

def icona(nome: str, etichetta: str | None = None, classe: str = "ic") -> str:
    viewbox, forme = _forme(nome)
    accessibile = (f'role="img" aria-label="{html.escape(etichetta)}"' if etichetta else 'aria-hidden="true" focusable="false"')
    return f'<svg class="{classe}" viewBox="{viewbox}" fill="currentColor" {accessibile}>{forme}</svg>'
