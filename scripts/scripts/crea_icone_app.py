"""Genera le 20 icone di Jack: l'Originale (static/icons/origine/atomo.png, l'atomo di vetro)
e i 19 disegni di disegni_icone.py (fotografati con Chrome in static/icons/origine/disegni/).

  static/icons/jack-*.png, jack.ico, jack-logo.webp  -> logo principale (app, scheda, pagine)
  static/icons/app/<id>-*                            -> le icone di Impostazioni > Aspetto
  static/icone-app.js                                -> elenco e anteprime per le impostazioni

Serve solo a chi disegna le icone (non all'app): pip install pillow
Uso: python scripts/crea_icone_app.py [--ridisegna]   (dalla cartella di Jack)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance

RADICE = Path(__file__).resolve().parent.parent
if RADICE.name == "scripts" and (RADICE.parent / "static").exists():  # nel progetto: si lavora sugli originali
    RADICE = RADICE.parent
ICONE = RADICE / "static" / "icons"
DEST = ICONE / "app"
DISEGNI_DIR = ICONE / "origine" / "disegni"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from disegni_icone import DISEGNI, rendi  # noqa: E402


def arrotonda(img: Image.Image, lato: int, raggio: float = 0.245) -> Image.Image:
    maschera = Image.new("L", (lato * 4, lato * 4), 0)
    ImageDraw.Draw(maschera).rounded_rectangle((2, 2, lato * 4 - 3, lato * 4 - 3), radius=lato * 4 * raggio, fill=255)
    fuori = img.resize((lato, lato), Image.LANCZOS).convert("RGBA")
    fuori.putalpha(maschera.resize((lato, lato), Image.LANCZOS))
    return fuori


def versioni(quadro: Image.Image):
    """(a tutta pagina senza cornice, per le misure minuscole: solo l'atomo, piu' deciso)."""
    pieno = quadro.crop((62, 62, 962, 962))
    piccolo = ImageEnhance.Contrast(quadro.crop((150, 150, 874, 874))).enhance(1.18)
    return pieno, piccolo


def ico(quadro: Image.Image, piccolo: Image.Image, percorso: Path) -> None:
    misure = (16, 24, 32, 48, 64, 128, 256)
    imm = [arrotonda(piccolo if n <= 32 else quadro, n) for n in misure]
    imm[-1].save(percorso, sizes=[(n, n) for n in misure], append_images=imm[:-1])


# Stelline che brillano sopra l'anteprima (si muovono con le classi di style.css).
STELLE = "".join(
    f'<circle class="a-brilla" style="animation-delay:{r}s" cx="{x}" cy="{y}" r="{d}" fill="#fff"/>'
    for x, y, d, r in ((17, 14, 1.3, 0), (22, 24, 0.9, -0.8), (80, 22, 1.1, -1.6))
)


def main() -> None:
    DEST.mkdir(parents=True, exist_ok=True)
    mancano = [i for i, _, _ in DISEGNI if not (DISEGNI_DIR / f"{i}.webp").exists()]
    if "--ridisegna" in sys.argv or mancano:
        rendi(DISEGNI_DIR, None if "--ridisegna" in sys.argv else mancano)
        for png in DISEGNI_DIR.glob("*.png"):
            Image.open(png).convert("RGB").save(png.with_suffix(".webp"), quality=94, method=6)
            png.unlink()
    sorgenti = [("atomo", "Originale", ICONE / "origine" / "atomo.png")] + [(i, n, DISEGNI_DIR / f"{i}.webp") for i, n, _ in DISEGNI]
    elenco = []
    for ident, nome, sorgente in sorgenti:
        quadro = Image.open(sorgente).convert("RGB").resize((1024, 1024), Image.LANCZOS)
        pieno, piccolo = versioni(quadro)
        for lato in (192, 512, 180):
            pieno.resize((lato, lato), Image.LANCZOS).save(DEST / f"{ident}-{lato}.png", optimize=True)
        arrotonda(quadro, 64).save(DEST / f"{ident}-64.png", optimize=True)
        arrotonda(quadro, 256).save(DEST / f"{ident}.webp", quality=90)
        ico(quadro, piccolo, DEST / f"{ident}.ico")
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
               f'<image href="/static/icons/app/{ident}.webp" width="100" height="100"/>{STELLE}</svg>')
        (DEST / f"{ident}.svg").write_text(svg, encoding="utf-8")
        elenco.append({"id": ident, "nome": nome, "svg": svg})
        if ident == "atomo":
            for lato in (192, 512):
                pieno.resize((lato, lato), Image.LANCZOS).save(ICONE / f"jack-{lato}.png", optimize=True)
            pieno.resize((180, 180), Image.LANCZOS).save(ICONE / "jack-apple-180.png", optimize=True)
            arrotonda(quadro, 64).save(ICONE / "jack-favicon.png", optimize=True)
            arrotonda(quadro, 320).save(ICONE / "jack-logo.webp", quality=92)
            ico(quadro, piccolo, ICONE / "jack.ico")
    (RADICE / "static" / "icone-app.js").write_text(
        "// Generato da scripts/crea_icone_app.py: non modificare a mano.\n"
        "window.ICONE_APP = " + json.dumps(elenco, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8",
    )
    vive = {s[0] for s in sorgenti}
    for f in DEST.glob("*"):
        if f.name.split(".")[0].rsplit("-", 1)[0] not in vive:
            f.unlink()
    print(f"{len(elenco)} icone create")


if __name__ == "__main__":
    main()
