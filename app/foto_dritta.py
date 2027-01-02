"""«La foto della squadra si vede girata di lato, me la raddrizzi?»: da che parte va girata (2/1/2027).

Jack le foto sul computer non le sapeva girare: «non e' un PDF», «e' gia' in JPG, niente da convertire», e si arrendeva. Adesso le gira il PC (converti.py, «gira»), in una copia; ma l'AI che lavora la foto non la vede, e
«90» lo tirava a indovinare. Qui:
- l'ha detto lui («girala verso destra», «e' a testa in giu'»): quello. «E' girata a destra, raddrizzala» non e' un ordine di girarla a destra;
- se no la guarda un'AI che vede: la stessa foto in quattro versi, coi numeri, due volte in due ordini diversi. Se non risponde la stessa cosa resta quello che si era pensato, e si dice che non e' sicuro.
Sta sul server; le foto arrivano piccole (foto_per_documento.py) e non si tengono."""
from __future__ import annotations

import asyncio
import base64
import io
import re

from .quale_riga import liscio

DA_VERSIONE, QUANTE = 31, 8
FOTO = (".jpg", ".jpeg", ".jfif", ".png", ".webp", ".heic", ".heif", ".bmp", ".tif", ".tiff", ".gif", ".dng", ".cr2", ".cr3", ".nef", ".arw")
_GIRA = r"(?:gira|ruota|volta)(?:l[aeio]|mel[aeio]|tel[aeio]|re|rl[aeio]|temi|tem[ae]l[aeio])?"
_ORDINE = ((90, re.compile(rf"\b{_GIRA}\b[^.;!?\n]{{0,40}}?\b(?:(?:a|verso|sulla) destra|in senso orario|(?<!anti)orari[oa])\b|\brotate\b[^.;!?\n]{{0,30}}\b(?:right|clockwise)\b(?<!counterclockwise)")),
           (270, re.compile(rf"\b{_GIRA}\b[^.;!?\n]{{0,40}}?\b(?:(?:a|verso|sulla) sinistra|(?:in senso )?antiorario)\b|\brotate\b[^.;!?\n]{{0,30}}\b(?:left|counter-?clockwise|anti-?clockwise)\b")),
           (180, re.compile(r"\b(?:sottosopra|sotto sopra|capovolt[aeio]|capovolgi\w{0,4}|a testa in giu|di 180|upside down|a rovescio)\b")))
ORDINI = ((0, 90, 180, 270), (180, 270, 0, 90))   # lo stesso verso non sta mai nello stesso posto
DOMANDA = ("Qui c'è la stessa foto quattro volte, girata in quattro modi, coi numeri 1, 2, 3 e 4. In quale è dritta, cioè con le persone in piedi, le case e gli alberi verso l'alto, le scritte che si leggono? "
           "Rispondi solo col numero. Se non si capisce rispondi 0.")


def sono_foto(a: dict) -> bool:
    """Tutti i «file» di questa chiamata sono foto."""
    file = [a["file"]] if isinstance(a.get("file"), str) else a.get("file")
    return isinstance(file, list) and bool(file) and all(isinstance(f, str) and f.lower().strip(" \"'»").endswith(FOTO) for f in file)


def detto(chiesto) -> int | None:
    """Quanto girarla, in senso orario, se l'ha detto lui."""
    t = liscio(str(chiesto or "")[:3000]).replace("’", "'")
    quali = {n for n, come in _ORDINE if come.search(t)}
    return quali.pop() if len(quali) == 1 else None


def quattro(dati: bytes, ordine: tuple[int, ...]) -> str:
    """Un'immagine sola, la foto nei quattro versi coi numeri: «data:image/jpeg;base64,…»."""
    from PIL import Image, ImageDraw
    im = Image.open(io.BytesIO(dati)).convert("RGB")
    im.thumbnail((440, 440))
    lato = max(im.size)
    foglio = Image.new("RGB", (lato * 2 + 90, lato * 2 + 90), "white")
    penna = ImageDraw.Draw(foglio)
    for i, gradi in enumerate(ordine):
        x, y = 30 + (i % 2) * (lato + 40), 30 + (i // 2) * (lato + 30)
        girata = im.rotate(-gradi, expand=True)
        foglio.paste(girata, (x + (lato - girata.width) // 2, y + (lato - girata.height) // 2))
        penna.text((x - 24, y), str(i + 1), fill="red", font_size=30)
    fuori = io.BytesIO()
    foglio.save(fuori, "JPEG", quality=82)
    return "data:image/jpeg;base64," + base64.b64encode(fuori.getvalue()).decode()


async def _quale(dati: bytes, guarda) -> int | None:
    """Di quanto va girata, se le due volte dice lo stesso. None = non si sa."""
    async def una(ordine):
        m = re.search(r"(?<!\d)[0-4](?!\d)", str(await guarda(DOMANDA, [quattro(dati, ordine)]) or "")[:200])
        return ordine[int(m[0]) - 1] if m and m[0] != "0" else None
    a, b = await asyncio.gather(*(una(o) for o in ORDINI))
    return a if a == b else None


async def verso(stato: dict, a: dict, chiesto, prendi, guarda) -> tuple[dict, str]:
    """(la chiamata col verso giusto per ogni foto, la nota). prendi(a) = le foto piccole dal PC; guarda(domanda, immagini) = l'AI che vede."""
    if (suo := detto(chiesto)) is not None:
        return {**a, "gira": str(suo)}, ""
    file = [a["file"]] if isinstance(a["file"], str) else list(a["file"])
    pensato = str(a.get("gira") or "90") if not isinstance(a.get("gira"), list) else "90"
    versi, incerte = [], []
    if len(file) <= QUANTE and not any("*" in f for f in file):
        esito = await prendi({"azione": "foto_piccole", "file": file, "lato": 640, **({"cartella": a["cartella"]} if a.get("cartella") else {})})
        foto = {}
        for f in (esito.get("foto") or []) if esito.get("ok") else []:
            try:
                foto[str(f["chiesta"])] = base64.b64decode(f["dati"])
            except (KeyError, TypeError, ValueError):
                continue

        async def una(f):
            try:
                return await _quale(foto[f], guarda) if f in foto else None
            except Exception:  # noqa: BLE001 - non si apre, o l'AI che vede non c'e': si gira come si era pensato, e si dice
                return None
        versi = list(await asyncio.gather(*(una(f) for f in file)))
    else:
        versi = [None] * len(file)
    incerte = [re.split(r"[\\/]", f)[-1] for f, v in zip(file, versi) if v is None]
    fuori = {**a, "gira": [str(v) if v is not None else pensato for v in versi] if len(file) > 1 else str(versi[0]) if versi[0] is not None else pensato}
    return fuori, (f"\n(Da che parte andava girata non e' sicuro per {', '.join(f'«{x}»' for x in incerte[:8])}: l'ho girata di {pensato} gradi in senso orario. Dillo in una frase: se andava dall'altra parte basta che te lo dica, e la giri.)" if incerte else
                   "\n(Da che parte andava l'ho guardato nella foto: adesso e' dritta.)")
