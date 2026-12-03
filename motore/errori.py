class SchedaError(Exception):
    """Errore in una scheda, spiegato in italiano a chi la scrive."""

    def __init__(self, messaggio: str, file: str | None = None, campo: str | None = None):
        self.messaggio, self.file, self.campo = messaggio, file, campo
        super().__init__(": ".join(p for p in (file, campo, messaggio) if p))
