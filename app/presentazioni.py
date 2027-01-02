"""Crea una presentazione PowerPoint scaricabile a partire da titolo e diapositive."""
from __future__ import annotations

import io
import re

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Emu, Pt

from . import documenti

TIPO = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
MAX_DIAPOSITIVE = 30
PUNTI = 10  # in una diapositiva
_SCURO, _CHIARO, _BLU = RGBColor(0x0F, 0x17, 0x2A), RGBColor(0xF8, 0xFA, 0xFC), RGBColor(0x25, 0x63, 0xEB)


def _scrivi(diapositiva, x, y, w, h, righe: list[str], punti: int, colore, grassetto=False) -> None:
    cornice = diapositiva.shapes.add_textbox(x, y, w, h).text_frame
    cornice.word_wrap, cornice.margin_left = True, 0   # il testo comincia dove comincia la riga blu
    for i, riga in enumerate(righe):
        p = cornice.paragraphs[0] if i == 0 else cornice.add_paragraph()
        p.text = riga
        p.space_after = Pt(10)
        p.font.size, p.font.bold, p.font.color.rgb = Pt(punti), grassetto, colore


def _sfondo(diapositiva, colore) -> None:
    riempimento = diapositiva.background.fill
    riempimento.solid()
    riempimento.fore_color.rgb = colore


_UNA_FOTO = re.compile(r"\[foto:(\d{1,3})\]")


def _con_le_foto(punti: list[str]) -> tuple[list[str], list[tuple]]:
    """(i punti senza i segni, le foto): «[foto:2]» lo prepara foto_nei_documenti.py, e qui diventa la foto vera (2/1/2027)."""
    ci_sono, parole, foto = documenti.FOTO.get() or {}, [], []
    for p in punti:
        foto += [ci_sono[n] for n in _UNA_FOTO.findall(p) if n in ci_sono]
        if resta := re.sub(r"\s{2,}", " ", _UNA_FOTO.sub(" ", p)).strip(" •-–—:;,"):
            parole.append(resta)
    return parole, foto


def _metti_le_foto(s, foto: list[tuple], x: int, y: int, w: int, h: int) -> None:
    """Le foto dentro a quel riquadro, intere e senza deformarle: una, due una sotto l'altra (o accanto, se il posto e' largo), fino a sei in griglia."""
    foto = foto[:6]
    colonne = 1 if len(foto) == 1 or len(foto) == 2 and w < h * 1.4 else 2 if len(foto) < 5 or w < h * 1.4 else 3
    righe, aria = -(-len(foto) // colonne), 120000
    cw, ch = (w - aria * (colonne - 1)) // colonne, (h - aria * (righe - 1)) // righe
    for i, (dati, largo, alto) in enumerate(foto):
        k = min(cw / largo, ch / alto)
        fw, fh = int(largo * k), int(alto * k)
        s.shapes.add_picture(io.BytesIO(dati), Emu(x + (i % colonne) * (cw + aria) + (cw - fw) // 2), Emu(y + (i // colonne) * (ch + aria) + (ch - fh) // 2), Emu(fw), Emu(fh))


def crea(titolo: str, diapositive: list, sottotitolo: str = "") -> bytes:
    pagine, quante = [], 0
    for d in diapositive if isinstance(diapositive, list) else []:
        if not isinstance(d, dict):
            continue
        punti = d.get("punti") or []
        punti = [punti] if isinstance(punti, str) else [str(p).strip() for p in punti if str(p).strip()]
        if str(d.get("titolo") or "").strip() or punti:
            quante += 1
            punti, foto = _con_le_foto(punti)
            for i in range(0, max(1, len(punti)), PUNTI):  # piu' di dieci punti continuano nella diapositiva dopo: prima sparivano
                pagine.append((str(d.get("titolo") or "").strip(), punti[i:i + PUNTI], [] if i else foto))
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
    _scrivi(copertina, margine, Emu(2100000), larghezza, Emu(1900000), [t := str(titolo).strip()[:150] or "Presentazione"], 44 if len(t) < 60 else 36 if len(t) < 100 else 30, _CHIARO, True)
    if sottotitolo:
        _scrivi(copertina, margine, Emu(4300000), larghezza, Emu(700000), [str(sottotitolo)[:200]], 20, _CHIARO)

    for nome, punti, foto in pagine:
        s = p.slides.add_slide(vuota)
        _sfondo(s, _CHIARO)
        barra = s.shapes.add_shape(1, margine, Emu(1500000), Emu(900000), Emu(76200))
        barra.fill.solid()
        barra.fill.fore_color.rgb = _BLU
        barra.line.fill.background()
        barra.shadow.inherit = False
        _scrivi(s, margine, Emu(500000), larghezza, Emu(900000), [nome[:120]], 32 if len(nome) < 43 else 26 if len(nome) < 90 else 22, _SCURO, True)   # due righe al massimo: la terza finiva sulla riga blu e sul testo (2/1/2027)
        if punti:
            lungo = sum(len(x) for x in punti) * (2 if foto else 1)   # con la foto accanto il posto e' la meta'
            corpo = 22 if lungo < 380 else 18 if lungo < 700 else 14
            _scrivi(s, margine, Emu(1850000), Emu(5000000) if foto else larghezza, Emu(4500000), ["•  " + x for x in punti], corpo, _SCURO)
        if foto:
            _metti_le_foto(s, foto, *((6100000, 1850000, 5253800, 4400000) if punti else (838200, 1750000, 10515600, 4600000)))

    fuori = io.BytesIO()
    p.save(fuori)
    return fuori.getvalue()
