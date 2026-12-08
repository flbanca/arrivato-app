# motore/motivo.py
# Il motivo della fascia blu: icone Material Symbols bianche, piccole e trasparenti, ripetute come una carta
# da parati. Si genera a ogni build dagli SVG di icone/, così non resta indietro rispetto alle icone.
import re
from pathlib import Path

LARGHEZZA, ALTEZZA = 620, 390
# (icona, x, y, scala, rotazione in gradi, opacità). Scala 1 = 24 px.
POSIZIONI = (
    ("directions_bus", 24, 22, 2.3, -8, 0.13), ("tram", 172, 14, 1.2, 10, 0.11),
    ("route", 250, 34, 2.4, 0, 0.09), ("location_on", 404, 16, 1.2, 6, 0.12),
    ("subway", 500, 40, 1.8, -10, 0.10), ("schedule", 100, 120, 1.0, 0, 0.11),
    ("signpost", 198, 150, 1.5, 8, 0.11), ("train", 330, 128, 2.1, -6, 0.09),
    ("confirmation_number", 470, 172, 1.1, 14, 0.11), ("location_on", 566, 128, 1.4, -8, 0.10),
    ("tram", 26, 226, 1.9, -12, 0.09), ("directions_walk", 142, 272, 1.1, -6, 0.12),
    ("departure_board", 258, 262, 2.0, -4, 0.09), ("schedule", 402, 278, 1.5, 10, 0.10),
    ("signpost", 522, 262, 1.0, -10, 0.12), ("directions_bus", 560, 330, 0.9, 6, 0.11),
    ("near_me", 322, 350, 0.9, -6, 0.12), ("subway", 82, 350, 0.8, 12, 0.11),
    ("route", 470, 62, 0.9, 0, 0.12),
)
PATH = re.compile(r"<path[^>]*/>|<path[^>]*>.*?</path>", re.S)


def icone_del_motivo() -> list[str]:
    return sorted({p[0] for p in POSIZIONI})


def motivo_svg(cartella: Path) -> str:
    simboli = []
    for nome in icone_del_motivo():
        forme = "".join(PATH.findall((cartella / f"{nome}.svg").read_text(encoding="utf-8")))
        simboli.append(f'<symbol id="{nome}" viewBox="0 -960 960 960">{forme}</symbol>')
    usi = [f'<use href="#{n}" width="24" height="24" transform="translate({x} {y}) rotate({r} 12 12) scale({s})" opacity="{o}"/>'
           for n, x, y, s, r, o in POSIZIONI]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{LARGHEZZA}" height="{ALTEZZA}" '
            f'viewBox="0 0 {LARGHEZZA} {ALTEZZA}"><defs>{"".join(simboli)}</defs>'
            f'<g fill="#ffffff">{"".join(usi)}</g></svg>\n')
