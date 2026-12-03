import tomllib
from .errori import SchedaError

SEP = "+++"

def leggi_scheda(testo: str, file: str) -> tuple[dict, str]:
    righe = testo.replace("\r\n", "\n").split("\n")
    if not righe or righe[0].strip() != SEP:
        raise SchedaError("la scheda deve iniziare con una riga +++, poi i campi, poi un'altra riga +++", file)
    try:
        fine = next(i for i in range(1, len(righe)) if righe[i].strip() == SEP)
    except StopIteration:
        raise SchedaError("manca la seconda riga +++ che chiude i campi", file) from None
    try:
        campi = tomllib.loads("\n".join(righe[1:fine]))
    except tomllib.TOMLDecodeError as e:
        # tomllib dice "(at line N, column M)": la riga del file è N + 1 (la prima +++)
        raise SchedaError(f"campi scritti male ({e}); la riga conta dalla prima +++", file) from None
    return campi, "\n".join(righe[fine + 1:])
