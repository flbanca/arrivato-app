import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from studio.render import rendi_immagine

RADICE = Path(__file__).resolve().parent.parent
VERO = os.environ.get("ARRIVATO_STUDIO_RENDER") == "1"


def misura(jpg: Path) -> tuple[int, int]:
    out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(jpg)], capture_output=True, text=True, check=True).stdout
    w = int(out.split("pixelWidth:")[1].split()[0])
    h = int(out.split("pixelHeight:")[1].split()[0])
    return w, h


class Errori(unittest.TestCase):
    def test_dati_non_validi_non_disegnano(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(ValueError):
                rendi_immagine({"modello": "poster"}, Path(t) / "x.jpg")
            self.assertFalse((Path(t) / "x.jpg").exists())


@unittest.skipUnless(VERO, "imposta ARRIVATO_STUDIO_RENDER=1 per disegnare davvero (serve Chrome)")
class Disegno(unittest.TestCase):
    def test_esempi_alle_misure_giuste(self):
        attese = {"biblioteca-storia.json": (1080, 1920), "museo-cinema-post.json": (1080, 1350), "consigli-weekend.json": (1080, 1920)}
        with tempfile.TemporaryDirectory() as t:
            for nome, misure in attese.items():
                dati = json.loads((RADICE / "studio/esempi" / nome).read_text(encoding="utf-8"))
                jpg = rendi_immagine(dati, Path(t) / nome.replace(".json", ".jpg"))
                self.assertEqual(misura(jpg), misure, nome)
