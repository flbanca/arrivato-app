"""Sceglie le fermate da scrivere in un post: tante linee vicine battono una linea sola sotto casa."""
import re

MAX_FERMATE = 2
MAX_LINEE = 5
RAGGIO_M = 400
LINEE_CHE_CONTANO = 4   # oltre la quarta linea, una in più non vale la camminata


# Linee che servono a chi legge un post: urbane e suburbane, tram 16, STAR e metro.
# Fuori: notturne (10N, N08), navette e scolastiche a 4 cifre, varianti (93/, 68+), speciali (E68, S18, 1C, 44S).
UTILE = re.compile(r"\d{1,3}|16 C[DS]|STAR \d|M1S?")


def linee_utili(linee: tuple[str, ...]) -> list[str]:
    out = []
    for l in linee:
        if not UTILE.fullmatch(l):
            continue
        l = "M1" if l == "M1S" else l
        if l not in out:
            out.append(l)
    return out


def migliori(gtfs, punto: tuple[float, float]) -> list[dict]:
    candidate = []
    for f, d in gtfs.vicine(punto, raggio_m=RAGGIO_M, massimo=20):
        linee = linee_utili(f.linee)
        if linee:
            candidate.append((min(len(linee), LINEE_CHE_CONTANO) - d / 100, f.nome, int(round(d)), linee))
    candidate.sort(key=lambda x: (-x[0], x[2]))
    scelte, nomi, usate = [], set(), 0
    for _, nome, d, linee in candidate:
        if nome in nomi or len(scelte) == MAX_FERMATE or usate >= MAX_LINEE:
            continue
        linee = [l for l in linee if all(l not in s["linee"] for s in scelte)][: MAX_LINEE - usate]
        if not linee:
            continue
        scelte.append({"nome": nome, "distanza_m": d, "linee": linee})
        nomi.add(nome)
        usate += len(linee)
    return scelte
