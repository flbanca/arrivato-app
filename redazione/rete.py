"""Scarica una pagina con un User-Agent onesto e pochi tentativi educati."""
import http.client
import time
import urllib.error
import urllib.request

UA = "arrivaTO-redazione/1.0 (unofficial; +https://arriva-to.it/)"
RIPROVABILI = {429, 500, 502, 503, 504}


class ErroreFonte(Exception):
    pass


def scarica(url: str, *, tentativi: int = 3, pausa: float = 2.0, apri=None, dormi=time.sleep) -> bytes:
    apri = apri or urllib.request.urlopen
    ultimo = None
    for n in range(tentativi):
        if n:
            dormi(pausa * n)
        richiesta = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with apri(richiesta, timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code not in RIPROVABILI:
                raise ErroreFonte(f"{url}: HTTP {e.code}") from e
            ultimo = e
        except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException) as e:
            # Rete giù, timeout, server che chiude la connessione senza risposta: si riprova.
            ultimo = e
    raise ErroreFonte(f"{url}: {ultimo}")
