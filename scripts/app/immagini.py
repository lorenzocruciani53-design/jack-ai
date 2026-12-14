"""Foto allegate in chat: si rimpiccioliscono prima di salvarle, e quando sono tante si
uniscono in pochi fogli numerati (i modelli gratuiti ne accettano al massimo 5 per volta,
e decine di foto intere facevano andare il server fuori memoria)."""
from __future__ import annotations

import io
import math

from PIL import Image, ImageDraw, ImageFont, ImageOps

LATO_MASSIMO = 1600
MAX_IMMAGINI = 5  # quante ne vanno al modello in una richiesta
CELLA = 560


def _apri(dati: bytes) -> Image.Image:
    img = Image.open(io.BytesIO(dati))
    img.draft("RGB", (LATO_MASSIMO, LATO_MASSIMO))  # i JPEG si aprono gia' ridotti: poca memoria
    img = ImageOps.exif_transpose(img)  # le foto del telefono restano dritte
    if img.mode != "RGB":
        piena = img.convert("RGBA")
        img = Image.new("RGB", piena.size, "white")
        img.paste(piena, mask=piena.getchannel("A"))
    return img


def _jpeg(img: Image.Image) -> bytes:
    f = io.BytesIO()
    img.save(f, "JPEG", quality=82)
    return f.getvalue()


def riduci(dati: bytes, tipo: str) -> tuple[bytes, str]:
    """La foto a misura di schermo. Se e' gia' piccola, animata o illeggibile resta com'e'."""
    if tipo == "image/gif":
        return dati, tipo
    try:
        with Image.open(io.BytesIO(dati)) as prova:
            if len(dati) <= 500_000 and max(prova.size) <= LATO_MASSIMO:
                return dati, tipo
        img = _apri(dati)
        img.thumbnail((LATO_MASSIMO, LATO_MASSIMO))
        return _jpeg(img), "image/jpeg"
    except Exception:  # noqa: BLE001
        return dati, tipo


def fogli(foto: list[tuple[bytes, str]]) -> list[tuple[bytes, str]]:
    """Fino a 5 foto passano una per una; di piu' diventano al massimo 5 fogli numerati."""
    if len(foto) <= MAX_IMMAGINI:
        return foto
    per_foglio = math.ceil(len(foto) / MAX_IMMAGINI)
    colonne = math.ceil(math.sqrt(per_foglio))
    carattere = ImageFont.load_default(size=34)
    risultato = []
    for inizio in range(0, len(foto), per_foglio):
        gruppo = foto[inizio : inizio + per_foglio]
        righe = math.ceil(len(gruppo) / colonne)
        foglio = Image.new("RGB", (colonne * CELLA, righe * CELLA), (30, 30, 30))
        penna = ImageDraw.Draw(foglio)
        for i, (dati, _) in enumerate(gruppo):
            x, y = (i % colonne) * CELLA, (i // colonne) * CELLA
            try:
                img = _apri(dati)
                img.thumbnail((CELLA - 8, CELLA - 8))
                foglio.paste(img, (x + (CELLA - img.width) // 2, y + (CELLA - img.height) // 2))
            except Exception:  # noqa: BLE001
                pass
            penna.rectangle([x + 6, y + 6, x + 76, y + 50], fill=(0, 0, 0))
            penna.text((x + 14, y + 8), str(inizio + i + 1), fill="white", font=carattere)
        foglio.thumbnail((LATO_MASSIMO, LATO_MASSIMO))
        risultato.append((_jpeg(foglio), "image/jpeg"))
    return risultato
