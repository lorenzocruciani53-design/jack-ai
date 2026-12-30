"""Crea una presentazione PowerPoint scaricabile a partire da titolo e diapositive."""
from __future__ import annotations

import io

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Emu, Pt

TIPO = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
MAX_DIAPOSITIVE = 30
PUNTI = 10  # in una diapositiva
_SCURO, _CHIARO, _BLU = RGBColor(0x0F, 0x17, 0x2A), RGBColor(0xF8, 0xFA, 0xFC), RGBColor(0x25, 0x63, 0xEB)


def _scrivi(diapositiva, x, y, w, h, righe: list[str], punti: int, colore, grassetto=False) -> None:
    cornice = diapositiva.shapes.add_textbox(x, y, w, h).text_frame
    cornice.word_wrap = True
    for i, riga in enumerate(righe):
        p = cornice.paragraphs[0] if i == 0 else cornice.add_paragraph()
        p.text = riga
        p.space_after = Pt(10)
        p.font.size, p.font.bold, p.font.color.rgb = Pt(punti), grassetto, colore


def _sfondo(diapositiva, colore) -> None:
    riempimento = diapositiva.background.fill
    riempimento.solid()
    riempimento.fore_color.rgb = colore


def crea(titolo: str, diapositive: list, sottotitolo: str = "") -> bytes:
    pagine, quante = [], 0
    for d in diapositive if isinstance(diapositive, list) else []:
        if not isinstance(d, dict):
            continue
        punti = d.get("punti") or []
        punti = [punti] if isinstance(punti, str) else [str(p).strip() for p in punti if str(p).strip()]
        if str(d.get("titolo") or "").strip() or punti:
            quante += 1
            for i in range(0, max(1, len(punti)), PUNTI):  # piu' di dieci punti continuano nella diapositiva dopo: prima sparivano
                pagine.append((str(d.get("titolo") or "").strip(), punti[i:i + PUNTI]))
    if not pagine:
        raise ValueError("Servono le diapositive: per ognuna un titolo e l'elenco dei punti.")
    if quante > MAX_DIAPOSITIVE:
        raise ValueError(f"Sono {quante} diapositive e il massimo è {MAX_DIAPOSITIVE}: dividila in due presentazioni.")

    p = Presentation()
    p.slide_width, p.slide_height = Emu(12192000), Emu(6858000)  # 16:9
    vuota = p.slide_layouts[6]
    margine, larghezza = Emu(838200), Emu(10515600)

    copertina = p.slides.add_slide(vuota)
    _sfondo(copertina, _SCURO)
    _scrivi(copertina, margine, Emu(2100000), larghezza, Emu(1900000), [str(titolo).strip()[:150] or "Presentazione"], 44, _CHIARO, True)
    if sottotitolo:
        _scrivi(copertina, margine, Emu(4300000), larghezza, Emu(700000), [str(sottotitolo)[:200]], 20, _CHIARO)

    for nome, punti in pagine:
        s = p.slides.add_slide(vuota)
        _sfondo(s, _CHIARO)
        barra = s.shapes.add_shape(1, margine, Emu(1500000), Emu(900000), Emu(76200))
        barra.fill.solid()
        barra.fill.fore_color.rgb = _BLU
        barra.line.fill.background()
        _scrivi(s, margine, Emu(500000), larghezza, Emu(900000), [nome[:120]], 32, _SCURO, True)
        if punti:
            lungo = sum(len(x) for x in punti)
            corpo = 22 if lungo < 380 else 18 if lungo < 700 else 14
            _scrivi(s, margine, Emu(1850000), larghezza, Emu(4500000), ["•  " + x for x in punti], corpo, _SCURO)

    fuori = io.BytesIO()
    p.save(fuori)
    return fuori.getvalue()
