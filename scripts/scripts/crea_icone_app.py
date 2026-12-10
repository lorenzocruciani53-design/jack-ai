"""Genera le icone dell'app che si possono scegliere in Impostazioni > Aspetto.

Ogni icona e' un SVG (sorgente unica). Da qui escono:
  static/icone-app.js            -> elenco + SVG animabili per le anteprime nelle impostazioni
  static/icons/app/<id>.svg      -> sorgente
  static/icons/app/<id>-192/512  -> app installata (telefono / PC), a tutta pagina
  static/icons/app/<id>-180      -> schermata Home di iPhone
  static/icons/app/<id>-64       -> scheda del browser (angoli arrotondati)
  static/icons/app/<id>.ico      -> Windows (collegamento e barra delle applicazioni)

Serve solo a chi disegna le icone (non all'app): pip install resvg-py pillow
Uso: python scripts/crea_icone_app.py   (dalla cartella di Jack)
"""
from __future__ import annotations

import io
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw
import resvg_py

RADICE = Path(__file__).resolve().parent.parent
DEST = RADICE / "static" / "icons" / "app"
APERTURA = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'


def atomo(colore: str, classe: str = "a-ruota") -> str:
    orbite = "".join(
        f'<ellipse cx="50" cy="50" rx="28" ry="10.5" transform="rotate({a} 50 50)"/>' for a in (0, 60, 120)
    )
    nodi = "".join(
        f'<circle cx="{50 + 28 * math.cos(math.radians(a)):.2f}" cy="{50 + 28 * math.sin(math.radians(a)):.2f}" r="4.2"/>'
        for a in range(0, 360, 60)
    )
    return (f'<g class="{classe}"><g fill="none" stroke="{colore}" stroke-width="3.2">{orbite}</g>'
            f'<g fill="{colore}">{nodi}</g></g>')


def stella(x: float, y: float, s: float, colore: str, ritardo: float) -> str:
    return (f'<g transform="translate({x} {y})"><circle class="a-brilla" r="{s}" fill="{colore}" '
            f'style="animation-delay:{ritardo}s"/></g>')


QUATTRO_PUNTE = "M50 18 C52 38 62 48 82 50 C62 52 52 62 50 82 C48 62 38 52 18 50 C38 48 48 38 50 18 Z"


def onda(y: float, ampiezza: float) -> str:
    d = f"M0 {y} " + " ".join(
        f"Q{12.5 + 25 * i} {y - ampiezza if i % 2 == 0 else y + ampiezza} {25 * (i + 1)} {y}" for i in range(8)
    )
    return d + " V100 H0 Z"


ICONE: list[dict] = [
    {"id": "atomo", "nome": "Atomo", "svg": (
        '<defs><linearGradient id="atomo-g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#4285F4"/>'
        '<stop offset=".55" stop-color="#6C8CFF"/><stop offset="1" stop-color="#9B6DFF"/></linearGradient></defs>'
        '<rect width="100" height="100" fill="#fff"/>' + atomo("url(#atomo-g)"))},
    {"id": "aurora", "nome": "Aurora", "svg": (
        '<defs><linearGradient id="aurora-f" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#4285F4"/>'
        '<stop offset=".55" stop-color="#9B6DFF"/><stop offset="1" stop-color="#FF6D9B"/></linearGradient>'
        '<radialGradient id="aurora-l"><stop offset="0" stop-color="#fff" stop-opacity=".55"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient></defs>'
        '<rect width="100" height="100" fill="url(#aurora-f)"/>'
        '<circle class="a-deriva" cx="28" cy="26" r="46" fill="url(#aurora-l)"/>' + atomo("#fff"))},
    {"id": "notte", "nome": "Notte", "svg": (
        '<defs><linearGradient id="notte-f" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0b1030"/>'
        '<stop offset="1" stop-color="#2a1a63"/></linearGradient>'
        '<linearGradient id="notte-l" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffe59a"/>'
        '<stop offset="1" stop-color="#ff9d6b"/></linearGradient>'
        '<mask id="notte-m"><rect width="100" height="100" fill="#fff"/><circle cx="62" cy="40" r="20" fill="#000"/></mask></defs>'
        '<rect width="100" height="100" fill="url(#notte-f)"/>'
        + stella(24, 26, 1.8, "#fff", 0) + stella(76, 22, 1.4, "#fff", -0.8) + stella(80, 70, 1.8, "#fff", -1.6)
        + stella(30, 76, 1.2, "#fff", -1.2) + stella(68, 84, 1.1, "#fff", -2)
        + '<g class="a-dondola"><circle cx="50" cy="50" r="24" fill="url(#notte-l)" mask="url(#notte-m)"/></g>')},
    {"id": "tramonto", "nome": "Tramonto", "svg": (
        '<defs><linearGradient id="tramonto-f" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffb36b"/>'
        '<stop offset=".55" stop-color="#ff6f91"/><stop offset="1" stop-color="#845ec2"/></linearGradient>'
        '<linearGradient id="tramonto-s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff7cf"/>'
        '<stop offset="1" stop-color="#ffcf6b"/></linearGradient>'
        '<clipPath id="tramonto-c"><rect width="100" height="61"/></clipPath></defs>'
        '<rect width="100" height="100" fill="url(#tramonto-f)"/>'
        '<g clip-path="url(#tramonto-c)"><circle class="a-pulsa" cx="50" cy="58" r="21" fill="url(#tramonto-s)"/></g>'
        '<g fill="#fff"><rect class="a-scivola" x="26" y="65" width="48" height="2.8" rx="1.4" opacity=".9"/>'
        '<rect class="a-scivola" style="animation-delay:-1s" x="32" y="71" width="36" height="2.8" rx="1.4" opacity=".65"/>'
        '<rect class="a-scivola" style="animation-delay:-2s" x="38" y="77" width="24" height="2.8" rx="1.4" opacity=".4"/></g>')},
    {"id": "oceano", "nome": "Oceano", "svg": (
        '<defs><linearGradient id="oceano-f" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#00d2ff"/>'
        '<stop offset="1" stop-color="#3a47d5"/></linearGradient></defs>'
        '<rect width="100" height="100" fill="url(#oceano-f)"/>'
        '<circle class="a-pulsa" cx="50" cy="35" r="11" fill="#fff" opacity=".95"/>'
        f'<path class="a-onda" style="animation-duration:7s" d="{onda(54, 4)}" fill="#fff" opacity=".22"/>'
        f'<path class="a-onda" style="animation-duration:5s;animation-delay:-2s" d="{onda(63, 4)}" fill="#fff" opacity=".35"/>'
        f'<path class="a-onda" style="animation-duration:3.6s" d="{onda(72, 3.5)}" fill="#fff" opacity=".6"/>')},
    {"id": "scintilla", "nome": "Scintilla", "svg": (
        '<defs><linearGradient id="scintilla-f" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1a1446"/>'
        '<stop offset="1" stop-color="#3b1d78"/></linearGradient>'
        '<linearGradient id="scintilla-g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#8ab4ff"/>'
        '<stop offset=".5" stop-color="#c58aff"/><stop offset="1" stop-color="#ff8ab4"/></linearGradient></defs>'
        '<rect width="100" height="100" fill="url(#scintilla-f)"/>'
        f'<path class="a-stella" d="{QUATTRO_PUNTE}" fill="url(#scintilla-g)"/>'
        f'<g transform="translate(72 28) scale(.3) translate(-50 -50)"><path class="a-brilla" d="{QUATTRO_PUNTE}" fill="#fff"/></g>'
        f'<g transform="translate(29 74) scale(.18) translate(-50 -50)"><path class="a-brilla" style="animation-delay:-1.2s" d="{QUATTRO_PUNTE}" fill="#fff"/></g>')},
    {"id": "pianeta", "nome": "Pianeta", "svg": (
        '<defs><linearGradient id="pianeta-f" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff4e6"/>'
        '<stop offset="1" stop-color="#ffd3c0"/></linearGradient>'
        '<linearGradient id="pianeta-p" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffa35a"/>'
        '<stop offset="1" stop-color="#ff4f7b"/></linearGradient></defs>'
        '<rect width="100" height="100" fill="url(#pianeta-f)"/>'
        '<g transform="rotate(-20 50 50)"><ellipse cx="50" cy="50" rx="33" ry="9" fill="none" stroke="#7a4cff" stroke-width="3"/></g>'
        '<circle cx="50" cy="50" r="19" fill="url(#pianeta-p)"/>'
        '<g transform="rotate(-20 50 50)"><path d="M17 50 A33 9 0 0 0 83 50" fill="none" stroke="#7a4cff" stroke-width="3"/></g>'
        '<g class="a-ruota" style="animation-duration:6s"><circle cx="50" cy="15" r="3.6" fill="#7a4cff"/></g>')},
    {"id": "voce", "nome": "Voce", "svg": (
        '<defs><linearGradient id="voce-f" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7f00ff"/>'
        '<stop offset="1" stop-color="#e100ff"/></linearGradient></defs>'
        '<rect width="100" height="100" fill="url(#voce-f)"/><g fill="#fff">'
        + "".join(
            f'<rect class="a-barra" style="animation-delay:{-0.18 * i:.2f}s" x="{c - 3}" y="{50 - h / 2}" width="6" height="{h}" rx="3"/>'
            for i, (c, h) in enumerate(((30, 18), (40, 32), (50, 46), (60, 32), (70, 18)))
        ) + "</g>")},
    {"id": "natura", "nome": "Natura", "svg": (
        '<defs><linearGradient id="natura-f" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#e3fca0"/>'
        '<stop offset="1" stop-color="#96e6a1"/></linearGradient>'
        '<linearGradient id="natura-g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#34b46b"/>'
        '<stop offset="1" stop-color="#127a43"/></linearGradient></defs>'
        '<rect width="100" height="100" fill="url(#natura-f)"/>'
        '<g class="a-dondola" style="transform-origin:50px 80px">'
        '<path d="M50 19 C73 29 77 58 51 80 C28 63 27 35 50 19 Z" fill="url(#natura-g)"/>'
        '<path d="M50 27 Q52 52 51 79" fill="none" stroke="#dbffe6" stroke-width="2" stroke-linecap="round" opacity=".85"/></g>')},
    {"id": "prisma", "nome": "Prisma", "svg": (
        '<defs><radialGradient id="prisma-l"><stop offset="0" stop-color="#8b5cf6" stop-opacity=".45"/>'
        '<stop offset="1" stop-color="#8b5cf6" stop-opacity="0"/></radialGradient></defs>'
        '<rect width="100" height="100" fill="#0f172a"/><circle cx="50" cy="50" r="44" fill="url(#prisma-l)"/>'
        '<g class="a-ruota" style="animation-duration:24s">'
        + "".join(
            f'<path d="M50 50 L{50 + 30 * math.cos(math.radians(-90 + 60 * k)):.2f} {50 + 30 * math.sin(math.radians(-90 + 60 * k)):.2f} '
            f'L{50 + 30 * math.cos(math.radians(-30 + 60 * k)):.2f} {50 + 30 * math.sin(math.radians(-30 + 60 * k)):.2f} Z" fill="{c}"/>'
            for k, c in enumerate(("#22d3ee", "#3b82f6", "#8b5cf6", "#ec4899", "#f59e0b", "#10b981"))
        ) + '<circle cx="50" cy="50" r="4" fill="#fff"/></g>')},
]


# --- Collezione: 6 simboli x 8 sfondi, ferme (niente animazioni) ---------------------------

def _simbolo(tipo: str, c: str) -> str:
    if tipo == "atomo":
        return atomo(c, classe="")
    if tipo == "scintilla":
        return f'<path d="{QUATTRO_PUNTE}" fill="{c}"/>'
    if tipo == "anello":
        return (f'<circle cx="50" cy="50" r="15" fill="{c}"/>'
                f'<ellipse cx="50" cy="50" rx="31" ry="9" transform="rotate(-22 50 50)" fill="none" stroke="{c}" stroke-width="3.6"/>')
    if tipo == "onde":
        barre = zip((26, 38, 50, 62, 74), (18, 34, 46, 34, 18))
        return "".join(f'<rect x="{x - 3.5}" y="{50 - h / 2}" width="7" height="{h}" rx="3.5" fill="{c}"/>' for x, h in barre)
    if tipo == "esagono":
        punti = " ".join(f"{50 + 27 * math.cos(math.radians(30 + 60 * k)):.2f},{50 + 27 * math.sin(math.radians(30 + 60 * k)):.2f}" for k in range(6))
        return (f'<polygon points="{punti}" fill="none" stroke="{c}" stroke-width="4.5" stroke-linejoin="round"/>'
                f'<circle cx="50" cy="50" r="7" fill="{c}"/>')
    if tipo == "lettera":
        return (f'<path d="M60 25 V58 A13 13 0 0 1 34 58" fill="none" stroke="{c}" stroke-width="9" stroke-linecap="round"/>'
                f'<circle cx="60" cy="25" r="0.1" fill="{c}"/>')
    raise ValueError(tipo)


SIMBOLI = {"atomo": "Atomo", "scintilla": "Scintilla", "anello": "Anello", "onde": "Onde", "esagono": "Esagono", "lettera": "Lettera J"}
SFONDI = {
    "mezzanotte": ("Mezzanotte", "#0b1026", "#1d2b64", "#ffffff"),
    "corallo": ("Corallo", "#ff7e5f", "#feb47b", "#ffffff"),
    "menta": ("Menta", "#d4fc79", "#96e6a1", "#1f4d3a"),
    "viola": ("Viola", "#7f00ff", "#e100ff", "#ffffff"),
    "carbone": ("Carbone", "#1c1d1f", "#414345", "#e8e8e8"),
    "oro": ("Oro", "#f7971e", "#ffd200", "#3a2a00"),
    "ghiaccio": ("Ghiaccio", "#e0eafc", "#cfdef3", "#2b4c7e"),
    "ciliegia": ("Ciliegia", "#eb3349", "#f45c43", "#ffffff"),
}
for _s, _nome_s in SIMBOLI.items():
    for _f, (_nome_f, _da, _a, _col) in SFONDI.items():
        _id = _s + _f
        ICONE.append({"id": _id, "nome": f"{_nome_s} {_nome_f}", "svg": (
            f'<defs><linearGradient id="{_id}-g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{_da}"/>'
            f'<stop offset="1" stop-color="{_a}"/></linearGradient></defs>'
            f'<rect width="100" height="100" fill="url(#{_id}-g)"/>' + _simbolo(_s, _col))})


def svg_completo(icona: dict) -> str:
    return APERTURA + icona["svg"] + "</svg>"


def rasterizza(svg: str, lato: int) -> Image.Image:
    dati = bytes(resvg_py.svg_to_bytes(svg_string=svg, width=lato, height=lato))
    return Image.open(io.BytesIO(dati)).convert("RGBA")


def arrotonda(img: Image.Image, raggio: float = 0.22) -> Image.Image:
    lato = img.width
    S = 4
    maschera = Image.new("L", (lato * S, lato * S), 0)
    ImageDraw.Draw(maschera).rounded_rectangle((0, 0, lato * S - 1, lato * S - 1), radius=lato * S * raggio, fill=255)
    fuori = img.copy()
    fuori.putalpha(maschera.resize((lato, lato), Image.LANCZOS))
    return fuori


def main() -> None:
    DEST.mkdir(parents=True, exist_ok=True)
    for ic in ICONE:
        svg = svg_completo(ic)
        (DEST / f"{ic['id']}.svg").write_text(svg, encoding="utf-8")
        for lato in (192, 512, 180):
            rasterizza(svg, lato).convert("RGB").save(DEST / f"{ic['id']}-{lato}.png", optimize=True)
        arrotonda(rasterizza(svg, 64)).save(DEST / f"{ic['id']}-64.png", optimize=True)
        misure = (16, 24, 32, 48, 64, 128, 256)
        immagini = [arrotonda(rasterizza(svg, n)) for n in misure]
        immagini[-1].save(DEST / f"{ic['id']}.ico", sizes=[(n, n) for n in misure], append_images=immagini[:-1])
    elenco = [{"id": ic["id"], "nome": ic["nome"], "svg": svg_completo(ic)} for ic in ICONE]
    (RADICE / "static" / "icone-app.js").write_text(
        "// Generato da scripts/crea_icone_app.py: non modificare a mano.\n"
        "window.ICONE_APP = " + json.dumps(elenco, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8",
    )
    print(f"{len(ICONE)} icone create in {DEST}")


if __name__ == "__main__":
    main()
