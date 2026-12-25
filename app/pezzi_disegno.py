"""I pezzi gia' disegnati per i disegni di Jack: casa, albero, sole, gatto, barca… (24/12/2026).

Quando il generatore di immagini non risponde, il disegno da dipingere in Paint lo compone Jack (app/disegno_a_forme.py). Un'AI piccola le forme non le sa mettere al loro posto: la sua «casa
con un albero» erano tre rettangoli e un ovale. Scegliere i pezzi e dire dove vanno invece le riesce; e per le richieste piu' comuni basta il codice, senza nessuna AI.

Ogni pezzo e' un piccolo SVG con la base in basso. «currentColor» e' il colore che si puo' cambiare («una macchina rossa»); luci e ombre sono bianco e nero trasparenti, cosi' seguono quel colore."""
from __future__ import annotations

import math
import random
import re

# nome: (largo, alto, colore, quanto e' alto in una scena di 768 punti, dove sta, il disegno)
TERRA, CIELO, ACQUA, FONDO = "terra", "cielo", "acqua", "fondo"


def _raggi(quanti: int, cx: float, cy: float, da: float, a: float, largo: float) -> str:
    """Tanti triangolini attorno a un cerchio."""
    fuori = []
    for i in range(quanti):
        t, d = 2 * math.pi * i / quanti, largo / 2 / da
        p = [(cx + da * math.cos(t - d), cy + da * math.sin(t - d)), (cx + a * math.cos(t), cy + a * math.sin(t)), (cx + da * math.cos(t + d), cy + da * math.sin(t + d))]
        fuori.append(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in p)}"/>')
    return "".join(fuori)


def _stella(cx: float, cy: float, r: float, dentro: float = 0.42, punte: int = 5) -> str:
    p = [(cx + (r if i % 2 == 0 else r * dentro) * math.sin(math.pi * i / punte), cy - (r if i % 2 == 0 else r * dentro) * math.cos(math.pi * i / punte)) for i in range(punte * 2)]
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in p)


def _petali(quanti: int, cx: float, cy: float, lontano: float, rx: float, ry: float) -> str:
    return "".join(f'<ellipse cx="{cx}" cy="{cy - lontano}" rx="{rx}" ry="{ry}" transform="rotate({360 * i / quanti:.1f} {cx} {cy})"/>' for i in range(quanti))


def _finestra(x: float, y: float, w: float, h: float) -> str:
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#ffffff"/><rect x="{x + 4}" y="{y + 4}" width="{w - 8}" height="{h - 8}" fill="#a9dcf7"/>'
            f'<polygon points="{x + 4},{y + 4} {x + w - 10},{y + 4} {x + 4},{y + h - 10}" fill="#ffffff" fill-opacity=".35"/>'
            f'<path d="M{x + w / 2} {y + 2}v{h - 4}M{x + 2} {y + h / 2}h{w - 4}" stroke="#ffffff" stroke-width="3"/>')


_ABETE = ('<rect x="56" y="168" width="18" height="30" fill="#7b5230"/><polygon points="65,70 122,176 8,176" fill="currentColor"/><polygon points="65,38 110,124 20,124" fill="currentColor"/>'
          '<polygon points="65,4 98,76 32,76" fill="currentColor"/><g fill="#000000" fill-opacity=".16"><polygon points="65,70 122,176 74,176"/><polygon points="65,38 110,124 72,124"/>'
          '<polygon points="65,4 98,76 70,76"/></g><g fill="#ffffff" fill-opacity=".16"><polygon points="32,76 65,4 50,76"/><polygon points="20,124 56,56 42,124"/><polygon points="8,176 48,102 34,176"/></g>')

_VISO = '<circle cx="{0}" cy="{1}" r="{2}" fill="#2b2b2b"/><circle cx="{3}" cy="{1}" r="{2}" fill="#2b2b2b"/><circle cx="{4}" cy="{5}" r="{6}" fill="#ffffff"/><circle cx="{7}" cy="{5}" r="{6}" fill="#ffffff"/>'


def _occhi(x1: float, x2: float, y: float, r: float) -> str:
    return _VISO.format(x1, y, r, x2, x1 + r * .35, y - r * .35, r * .32, x2 + r * .35)


def _persona(capelli: str, sotto: str) -> str:
    return (f'{sotto}<path d="M30 84 L14 124" stroke="#f1c19b" stroke-width="11" stroke-linecap="round"/><path d="M70 84 L86 124" stroke="#f1c19b" stroke-width="11" stroke-linecap="round"/>'
            '<path d="M30 80 L20 104" stroke="currentColor" stroke-width="15" stroke-linecap="round"/><path d="M70 80 L80 104" stroke="currentColor" stroke-width="15" stroke-linecap="round"/>'
            '<rect x="44" y="60" width="12" height="16" fill="#e5b08a"/><circle cx="50" cy="40" r="26" fill="#f8d0ae"/>' + capelli + _occhi(41, 59, 40, 3.6)
            + '<path d="M41 51 Q50 59 59 51" stroke="#b5523f" stroke-width="2.6" fill="none" stroke-linecap="round"/><g fill="#f39c8b" fill-opacity=".55"><circle cx="33" cy="48" r="4"/><circle cx="67" cy="48" r="4"/></g>')


PEZZI: dict[str, tuple] = {
    # ---- il cielo
    "sole": (200, 200, "#ffc83d", 190, CIELO, f'<g fill="#ffb01f">{_raggi(14, 100, 100, 66, 97, 17)}</g><circle cx="100" cy="100" r="60" fill="currentColor"/><circle cx="100" cy="100" r="60" fill="none" stroke="#f59b14" stroke-width="3"/>'
             '<circle cx="84" cy="82" r="30" fill="#ffffff" fill-opacity=".28"/>'),
    "luna": (100, 100, "#fff2b8", 140, CIELO, '<path d="M62 6 A46 46 0 1 0 94 74 A38 38 0 1 1 62 6 Z" fill="currentColor"/><g fill="#000000" fill-opacity=".09"><circle cx="24" cy="52" r="7"/><circle cx="38" cy="76" r="5"/><circle cx="32" cy="28" r="4"/></g>'),
    "luna piena": (100, 100, "#fff2b8", 140, CIELO, '<circle cx="50" cy="50" r="46" fill="currentColor"/><path d="M72 9 A46 46 0 1 1 9 72 A46 46 0 0 0 72 9 Z" fill="#000000" fill-opacity=".07"/><g fill="#000000" fill-opacity=".09"><circle cx="34" cy="38" r="9"/><circle cx="62" cy="62" r="11"/><circle cx="66" cy="28" r="6"/><circle cx="36" cy="70" r="6"/><circle cx="80" cy="46" r="4"/></g>'),
    "stella": (100, 100, "#ffd54a", 90, CIELO, f'<polygon points="{_stella(50, 52, 48)}" fill="currentColor" stroke="#f0a91c" stroke-width="3"/><polygon points="{_stella(46, 48, 22)}" fill="#ffffff" fill-opacity=".45"/>'),
    "stella cometa": (240, 100, "#ffd54a", 110, CIELO, '<path d="M186 40 C130 34 70 48 6 84 C76 70 132 74 188 66 Z" fill="#ffe9a3"/><path d="M186 48 C134 46 84 60 44 82 C92 70 140 72 188 60 Z" fill="#ffffff" fill-opacity=".7"/>'
                      f'<polygon points="{_stella(192, 50, 46)}" fill="currentColor" stroke="#f0a91c" stroke-width="3"/>'),
    "nuvola": (170, 90, "#ffffff", 95, CIELO, '<g fill="currentColor"><circle cx="42" cy="58" r="28"/><circle cx="78" cy="38" r="36"/><circle cx="122" cy="54" r="32"/><rect x="40" y="56" width="86" height="30" rx="15"/></g>'
               '<g fill="#7fa6c4" fill-opacity=".22"><ellipse cx="86" cy="78" rx="60" ry="9"/></g>'),
    "arcobaleno": (320, 170, "#ffffff", 330, CIELO, "".join(f'<path d="M{10 + 9 * i} 166 A{150 - 9 * i} {150 - 9 * i} 0 0 1 {310 - 9 * i} 166" fill="none" stroke="{c}" stroke-width="10"/>'
                                                       for i, c in enumerate(("#e8453c", "#f58a2e", "#ffd23f", "#4fb84f", "#3a9bdc", "#4b5fc4", "#8e4fb8")))),
    "uccello": (130, 80, "#4a7fc1", 80, CIELO, '<path d="M66 46 C52 14 28 4 4 10 C26 20 34 38 48 54 Z" fill="currentColor"/><path d="M70 44 C76 16 96 4 118 6 C102 18 96 36 84 52 Z" fill="currentColor"/><g fill="#000000" fill-opacity=".18">'
                '<path d="M66 46 C52 14 28 4 4 10 C30 14 46 34 56 52 Z"/></g><ellipse cx="66" cy="54" rx="34" ry="16" fill="currentColor"/><ellipse cx="62" cy="60" rx="24" ry="8" fill="#ffffff" fill-opacity=".45"/>'
                '<polygon points="34,54 8,64 14,50" fill="currentColor"/><circle cx="98" cy="46" r="13" fill="currentColor"/><polygon points="109,42 127,48 109,52" fill="#f5a623"/><circle cx="101" cy="43" r="3" fill="#222222"/>'),
    "farfalla": (130, 110, "#e8683c", 90, CIELO, '<g fill="currentColor"><path d="M64 54 C48 6 4 2 8 36 C10 60 42 62 64 58 Z"/><path d="M66 54 C82 6 126 2 122 36 C120 60 88 62 66 58 Z"/><path d="M64 58 C36 60 20 84 36 98 C50 108 64 84 65 62 Z"/>'
                 '<path d="M66 58 C94 60 110 84 94 98 C80 108 66 84 65 62 Z"/></g><g fill="#ffffff" fill-opacity=".6"><circle cx="28" cy="32" r="8"/><circle cx="102" cy="32" r="8"/><circle cx="42" cy="82" r="6"/><circle cx="88" cy="82" r="6"/></g>'
                 '<g fill="#3a2a22"><ellipse cx="65" cy="62" rx="4.5" ry="28"/><circle cx="65" cy="32" r="6"/></g><path d="M63 28 Q56 12 46 10 M67 28 Q74 12 84 10" stroke="#3a2a22" stroke-width="2.4" fill="none" stroke-linecap="round"/>'),
    "aereo": (260, 120, "#f4f7fa", 130, CIELO, '<polygon points="22,20 52,20 78,58 40,58" fill="#d8433b"/><path d="M20 58 C60 46 180 42 226 52 C250 58 256 68 244 76 C200 90 80 88 40 78 C24 74 16 64 20 58 Z" fill="currentColor"/>'
              '<path d="M24 66 C70 84 190 88 248 72 C240 80 226 84 200 84 C130 90 60 86 36 76 Z" fill="#000000" fill-opacity=".13"/><polygon points="120,70 164,70 104,116 82,116" fill="#d8433b"/><polygon points="126,50 156,50 118,20 102,20" fill="#b9322b"/>'
              '<g fill="#6fc3ee">' + "".join(f'<circle cx="{84 + 18 * i}" cy="60" r="5"/>' for i in range(7)) + '<path d="M218 53 L238 58 L236 65 L216 63 Z"/></g>'),
    "mongolfiera": (150, 220, "#e4573d", 260, CIELO, '<path d="M75 4 C20 4 2 46 8 80 C14 116 48 138 58 160 L92 160 C102 138 136 116 142 80 C148 46 130 4 75 4 Z" fill="currentColor"/><path d="M75 4 C54 4 40 46 44 80 C47 116 62 138 66 160 L84 160 C88 138 103 116 106 80 C110 46 96 4 75 4 Z" fill="#ffd23f"/>'
                    '<path d="M75 4 C68 4 64 46 66 80 C67 116 72 138 73 160 L77 160 C78 138 83 116 84 80 C86 46 82 4 75 4 Z" fill="currentColor"/><path d="M112 14 C134 34 142 60 140 84 C134 116 102 138 92 160 L84 160 C104 124 124 80 112 14 Z" fill="#000000" fill-opacity=".12"/>'
                    '<path d="M60 160 L62 188 M90 160 L88 188" stroke="#6b4a2b" stroke-width="3"/><rect x="56" y="186" width="38" height="30" rx="5" fill="#a5713d"/><path d="M56 196h38M56 206h38" stroke="#7d5229" stroke-width="3"/>'),
    "razzo": (110, 230, "#eef2f6", 330, CIELO, '<path d="M40 188 L55 228 L70 188 Z" fill="#ff8a1f"/><path d="M47 188 L55 212 L63 188 Z" fill="#ffe066"/><path d="M26 132 L6 178 L32 170 Z" fill="#d8433b"/><path d="M84 132 L104 178 L78 170 Z" fill="#b9322b"/>'
              '<path d="M55 4 C84 40 90 110 78 186 L32 186 C20 110 26 40 55 4 Z" fill="currentColor"/><path d="M55 4 C84 40 90 110 78 186 L62 186 C72 110 70 40 55 4 Z" fill="#000000" fill-opacity=".12"/><path d="M55 4 C67 18 75 36 80 56 L30 56 C35 36 43 18 55 4 Z" fill="#d8433b"/>'
              '<circle cx="55" cy="88" r="17" fill="#8a99a8"/><circle cx="55" cy="88" r="12" fill="#7fd0f2"/><circle cx="51" cy="84" r="4" fill="#ffffff"/><circle cx="55" cy="134" r="10" fill="#8a99a8"/><circle cx="55" cy="134" r="6.5" fill="#7fd0f2"/>'),
    "palloncino": (90, 190, "#e8453c", 240, CIELO, '<path d="M45 108 C52 130 36 150 46 188" stroke="#7d7d7d" stroke-width="2.4" fill="none"/><path d="M45 4 C14 4 6 34 10 56 C15 84 36 98 45 102 C54 98 75 84 80 56 C84 34 76 4 45 4 Z" fill="currentColor"/>'
                   '<polygon points="45,100 37,111 53,111" fill="currentColor"/><path d="M62 12 C78 26 80 46 76 62 C70 84 54 96 45 102 C62 80 72 46 62 12 Z" fill="#000000" fill-opacity=".12"/><ellipse cx="29" cy="34" rx="8" ry="15" fill="#ffffff" fill-opacity=".5" transform="rotate(20 29 34)"/>'),
    "fiocco di neve": (100, 100, "#7cc4ee", 90, CIELO, '<g stroke="currentColor" stroke-width="6" stroke-linecap="round" fill="none">' + "".join(
        f'<path d="M50 50V6M50 20L38 10M50 20L62 10M50 34L40 26M50 34L60 26" transform="rotate({60 * i} 50 50)"/>' for i in range(6)) + '</g>'),
    # ---- il paesaggio
    "montagna": (320, 200, "#7d8ea3", 330, FONDO, '<polygon points="4,198 92,64 156,142 206,40 316,198" fill="currentColor"/><polygon points="92,64 60,113 82,104 94,118 106,100 124,103" fill="#ffffff"/><polygon points="206,40 164,126 188,104 204,120 222,100 246,98" fill="#ffffff"/>'
                 '<polygon points="92,64 156,142 128,198 104,198" fill="#000000" fill-opacity=".13"/><polygon points="206,40 316,198 226,198" fill="#000000" fill-opacity=".13"/>'),
    "albero": (160, 210, "#3f9c35", 400, TERRA, '<path d="M66 208 C74 168 72 140 68 112 L92 112 C88 140 90 168 98 208 Z" fill="#7b5230"/><path d="M78 142 L50 112 M84 150 L112 118" stroke="#7b5230" stroke-width="10" stroke-linecap="round"/><path d="M80 126 C82 156 80 184 84 206 M74 150 C76 172 74 190 76 206" stroke="#5f3d22" stroke-width="2.6" fill="none"/>'
               '<g fill="currentColor"><circle cx="80" cy="50" r="47"/><circle cx="42" cy="82" r="37"/><circle cx="120" cy="80" r="37"/><circle cx="82" cy="94" r="40"/></g><g fill="#000000" fill-opacity=".15"><circle cx="122" cy="90" r="28"/><circle cx="88" cy="108" r="27"/><circle cx="48" cy="98" r="22"/></g>'
               '<g fill="#ffffff" fill-opacity=".2"><circle cx="62" cy="34" r="20"/><circle cx="30" cy="70" r="13"/><circle cx="106" cy="60" r="13"/></g>'),
    "abete": (130, 200, "#2f7d3b", 400, TERRA, _ABETE),
    "albero di natale": (150, 230, "#2f7d3b", 470, TERRA, f'<g transform="translate(10 26)">{_ABETE}</g><path d="M46 96 Q76 112 104 94 M34 148 Q78 170 118 144 M24 194 Q76 218 132 190" stroke="#ffd54a" stroke-width="4" fill="none"/>'
                         + "".join(f'<circle cx="{x}" cy="{y}" r="6.5" fill="{c}"/><circle cx="{x - 2}" cy="{y - 2}" r="2" fill="#ffffff"/>' for x, y, c in (
                             (74, 74, "#e8453c"), (58, 90, "#4aa3e0"), (92, 88, "#ffd54a"), (48, 134, "#ffd54a"), (76, 128, "#e8453c"), (102, 138, "#c25bd1"), (62, 168, "#4aa3e0"), (94, 176, "#e8453c"), (38, 186, "#e8453c"), (116, 190, "#ffd54a"), (74, 194, "#c25bd1")))
                         + f'<polygon points="{_stella(75, 24, 22)}" fill="#ffd54a" stroke="#f0a91c" stroke-width="2"/>'),
    "palma": (190, 220, "#3da04a", 430, TERRA, '<path d="M84 218 C92 160 88 110 98 74 L112 76 C106 112 110 160 108 218 Z" fill="#a9763f"/><path d="M87 196h22M89 174h20M91 152h17M92 130h17M94 108h16" stroke="#80552b" stroke-width="4"/><g fill="currentColor"><path d="M104 74 C70 40 30 44 6 78 C44 62 72 68 104 80 Z"/><path d="M104 74 C138 40 172 46 186 82 C152 62 134 68 104 80 Z"/>'
              '<path d="M104 74 C80 30 48 14 22 26 C56 32 76 50 102 78 Z"/><path d="M104 74 C122 28 150 14 176 28 C146 34 128 50 108 78 Z"/><path d="M104 76 C90 90 60 100 48 134 C76 116 96 104 108 82 Z"/><path d="M106 76 C124 92 146 102 152 134 C132 114 114 104 102 82 Z"/></g><g fill="#000000" fill-opacity=".14"><path d="M104 76 C72 52 34 56 6 78 C44 62 72 68 104 80 Z"/><path d="M104 76 C136 52 168 58 186 82 C152 62 134 68 104 80 Z"/></g>'
              '<g fill="#6b4423"><circle cx="98" cy="84" r="8"/><circle cx="112" cy="86" r="8"/></g>'),
    "cespuglio": (170, 90, "#4a9e3f", 130, TERRA, '<g fill="currentColor"><circle cx="38" cy="58" r="30"/><circle cx="82" cy="42" r="38"/><circle cx="128" cy="56" r="32"/><rect x="12" y="58" width="146" height="30" rx="14"/></g><g fill="#ffffff" fill-opacity=".18"><circle cx="70" cy="30" r="15"/><circle cx="30" cy="48" r="10"/></g>'),
    "fiore": (90, 170, "#e8506e", 210, TERRA, '<path d="M45 60 C48 100 44 130 46 168" stroke="#3f8f38" stroke-width="7" fill="none"/><path d="M46 132 C30 104 12 104 4 108 C14 126 28 136 46 138 Z" fill="#4fae45"/><path d="M46 146 C60 118 78 118 86 122 C78 140 64 150 46 152 Z" fill="#3f9c38"/>'
              f'<g fill="currentColor">{_petali(8, 45, 44, 25, 11, 18)}</g><circle cx="45" cy="44" r="14" fill="#ffd23f"/><circle cx="41" cy="40" r="5" fill="#ffffff" fill-opacity=".5"/>'),
    "tulipano": (80, 170, "#e4405c", 210, TERRA, '<path d="M40 60 C42 100 40 130 41 168" stroke="#3f8f38" stroke-width="7" fill="none"/><path d="M41 160 C18 134 14 108 18 92 C32 112 40 136 42 156 Z" fill="#4fae45"/><path d="M41 162 C62 140 66 118 64 102 C50 120 44 140 41 156 Z" fill="#3f9c38"/>'
                 '<path d="M12 14 C22 24 26 30 28 34 C32 20 36 10 40 4 C44 10 48 20 52 34 C54 30 58 24 68 14 C74 46 64 70 40 70 C16 70 6 46 12 14 Z" fill="currentColor"/><path d="M40 4 C44 10 48 20 52 34 C52 50 48 62 40 70 C32 62 28 50 28 34 C32 20 36 10 40 4 Z" fill="#ffffff" fill-opacity=".2"/>'),
    "fungo": (110, 110, "#d93f35", 170, TERRA, '<path d="M38 56 C42 80 38 96 32 106 L78 106 C72 96 68 80 72 56 Z" fill="#f4e3c5"/><path d="M4 60 C4 26 28 6 55 6 C82 6 106 26 106 60 C80 70 30 70 4 60 Z" fill="currentColor"/><g fill="#ffffff"><circle cx="54" cy="26" r="9"/><circle cx="28" cy="44" r="8"/><circle cx="82" cy="42" r="8"/><circle cx="56" cy="52" r="6"/></g>'),
    # ---- le costruzioni
    "casa": (200, 190, "#f5dcab", 400, TERRA, '<rect x="18" y="84" width="164" height="104" fill="currentColor"/><rect x="18" y="177" width="164" height="11" fill="#8d7458"/><rect x="18" y="86" width="164" height="12" fill="#000000" fill-opacity=".14"/><rect x="138" y="18" width="20" height="46" fill="#a34f3b"/><rect x="134" y="12" width="28" height="9" fill="#7c3528"/>'
             '<polygon points="100,6 197,90 3,90" fill="#c04a34"/><path d="M64 46h72M48 60h104M32 74h136" stroke="#9c3522" stroke-width="3"/><path d="M4 89 L100 8 L196 89" fill="none" stroke="#8b2e1d" stroke-width="7" stroke-linecap="round"/>'
             '<rect x="83" y="124" width="36" height="64" rx="3" fill="#7a4a22"/><rect x="89" y="131" width="24" height="20" fill="#9a6230"/><rect x="89" y="157" width="24" height="24" fill="#9a6230"/><circle cx="113" cy="155" r="3" fill="#ffd95a"/>'
             + _finestra(32, 108, 38, 38) + _finestra(132, 108, 38, 38) + '<g fill="#8a5a33"><rect x="30" y="146" width="42" height="7"/><rect x="130" y="146" width="42" height="7"/></g><g fill="#e8506e"><circle cx="37" cy="144" r="4"/><circle cx="51" cy="143" r="4.5"/><circle cx="65" cy="144" r="4"/><circle cx="137" cy="144" r="4"/><circle cx="151" cy="143" r="4.5"/><circle cx="165" cy="144" r="4"/></g>'
             '<circle cx="100" cy="64" r="11" fill="#ffffff"/><circle cx="100" cy="64" r="8" fill="#a9dcf7"/>'),
    "castello": (280, 240, "#b9bec9", 470, TERRA, '<rect x="60" y="104" width="160" height="134" fill="currentColor"/><path d="M60 104v-16h20v16h20v-16h20v16h40v-16h20v16h20v-16h20v16Z" fill="currentColor"/><rect x="14" y="84" width="56" height="154" fill="currentColor"/><rect x="210" y="84" width="56" height="154" fill="currentColor"/><rect x="112" y="46" width="56" height="70" fill="currentColor"/>'
                 '<g fill="#000000" fill-opacity=".12"><rect x="52" y="84" width="18" height="154"/><rect x="248" y="84" width="18" height="154"/><rect x="150" y="46" width="18" height="58"/><rect x="60" y="104" width="160" height="9"/></g><g fill="#c94a3b"><polygon points="42,24 76,86 8,86"/><polygon points="238,24 272,86 204,86"/><polygon points="140,2 172,48 108,48"/></g>'
                 '<path d="M42 24V6M238 24V6" stroke="#6d6d6d" stroke-width="3"/><path d="M43 6l22 7-22 7ZM239 6l22 7-22 7Z" fill="#ffd23f"/><path d="M112 238 V184 A28 28 0 0 1 168 184 V238 Z" fill="#6d4322"/><path d="M126 238V160M140 238V156M154 238V160M112 196h56M112 218h56" stroke="#4e2e15" stroke-width="3"/>'
                 '<g fill="#4c5a70"><path d="M34 118a8 8 0 0 1 16 0v18h-16ZM230 118a8 8 0 0 1 16 0v18h-16ZM132 72a8 8 0 0 1 16 0v18h-16ZM34 168a8 8 0 0 1 16 0v18h-16ZM230 168a8 8 0 0 1 16 0v18h-16ZM84 138a7 7 0 0 1 14 0v14h-14ZM182 138a7 7 0 0 1 14 0v14h-14Z"/></g>'),
    "palazzo": (130, 260, "#8fa3bd", 480, TERRA, '<rect x="10" y="20" width="110" height="238" fill="currentColor"/><rect x="92" y="20" width="28" height="238" fill="#000000" fill-opacity=".13"/><rect x="6" y="14" width="118" height="9" fill="#5e6f86"/><rect x="60" y="0" width="5" height="16" fill="#5e6f86"/><g fill="#ffe9a3">'
                + "".join(f'<rect x="{22 + 25 * c}" y="{36 + 26 * r}" width="14" height="16"/>' for r in range(7) for c in range(4)) + '</g><g fill="#5d7ba0">'
                + "".join(f'<rect x="{22 + 25 * c}" y="{36 + 26 * r}" width="14" height="16"/>' for r, c in ((0, 1), (1, 3), (2, 0), (3, 2), (4, 1), (5, 3), (6, 0), (2, 3))) + '</g><rect x="50" y="224" width="30" height="34" fill="#46566b"/><path d="M65 224v34" stroke="#8fa3bd" stroke-width="2"/>'),
    "faro": (110, 240, "#f7f7f7", 440, TERRA, '<polygon points="34,66 76,66 90,236 20,236" fill="currentColor"/><g fill="#d8433b"><polygon points="32,90 78,90 81,124 29,124"/><polygon points="26,158 84,158 87,194 23,194"/></g><polygon points="60,66 76,66 90,236 66,236" fill="#000000" fill-opacity=".12"/><rect x="26" y="58" width="58" height="9" fill="#50606f"/>'
             '<rect x="38" y="28" width="34" height="31" fill="#ffe066"/><path d="M38 28v31M49 28v31M61 28v31M72 28v31" stroke="#50606f" stroke-width="3"/><polygon points="55,4 80,29 30,29" fill="#d8433b"/><path d="M45 236V214a10 10 0 0 1 20 0V236Z" fill="#6d4322"/><rect x="49" y="134" width="12" height="16" fill="#50606f"/>'),
    "tenda": (200, 130, "#f08a32", 190, TERRA, '<polygon points="100,6 194,126 6,126" fill="currentColor"/><polygon points="100,6 194,126 132,126" fill="#000000" fill-opacity=".14"/><polygon points="100,34 132,126 68,126" fill="#5a3a22"/><polygon points="100,34 68,126 84,126" fill="#ffd9ad"/><path d="M100 6V0" stroke="#5a3a22" stroke-width="4"/>'),
    # ---- gli animali
    "gatto": (160, 190, "#f09a3e", 250, TERRA, '<path d="M118 176 C156 176 162 132 140 116 C132 110 124 120 132 128 C142 140 136 158 112 160 Z" fill="currentColor"/><path d="M80 78 C44 84 36 132 38 184 L122 184 C124 132 116 84 80 78 Z" fill="currentColor"/><ellipse cx="80" cy="150" rx="24" ry="34" fill="#ffffff" fill-opacity=".5"/>'
              '<polygon points="36,46 34,2 70,22" fill="currentColor"/><polygon points="124,46 126,2 90,22" fill="currentColor"/><polygon points="42,34 41,14 58,24" fill="#f7b6b0"/><polygon points="118,34 119,14 102,24" fill="#f7b6b0"/><ellipse cx="80" cy="56" rx="50" ry="42" fill="currentColor"/>'
              '<g stroke="#000000" stroke-opacity=".28" stroke-width="5" stroke-linecap="round" fill="none"><path d="M80 18v13M66 20l3 12M94 20l-3 12M40 122l14 4M120 122l-14 4M39 144l14 3M121 144l-14 3"/></g>'
              '<ellipse cx="60" cy="54" rx="9" ry="10.5" fill="#d7f08a"/><ellipse cx="100" cy="54" rx="9" ry="10.5" fill="#d7f08a"/><ellipse cx="60" cy="54" rx="3.6" ry="9" fill="#222222"/><ellipse cx="100" cy="54" rx="3.6" ry="9" fill="#222222"/><ellipse cx="80" cy="77" rx="19" ry="12" fill="#ffffff" fill-opacity=".6"/><polygon points="74,69 86,69 80,76" fill="#e5737a"/>'
              '<path d="M80 76v5M80 81q-7 7-13 1M80 81q7 7 13 1" stroke="#5a3a2a" stroke-width="2.4" fill="none" stroke-linecap="round"/><path d="M58 76L26 70M58 81L26 84M102 76L134 70M102 81L134 84" stroke="#5a4a42" stroke-width="1.8"/>'
              '<g fill="currentColor"><ellipse cx="60" cy="180" rx="19" ry="9"/><ellipse cx="100" cy="180" rx="19" ry="9"/></g><path d="M54 182v5M62 182v5M96 182v5M104 182v5" stroke="#000000" stroke-opacity=".3" stroke-width="2"/>'),
    "cane": (170, 190, "#c98d52", 260, TERRA, '<path d="M126 172 C158 160 162 132 150 118" stroke="currentColor" stroke-width="13" fill="none" stroke-linecap="round"/><path d="M85 82 C48 88 40 134 42 184 L128 184 C130 134 122 88 85 82 Z" fill="currentColor"/><ellipse cx="85" cy="146" rx="25" ry="36" fill="#ffffff" fill-opacity=".55"/><ellipse cx="85" cy="54" rx="46" ry="44" fill="currentColor"/>'
             '<path d="M46 26 C18 24 10 66 26 92 C42 94 48 62 52 40 Z" fill="#7f5128"/><path d="M124 26 C152 24 160 66 144 92 C128 94 122 62 118 40 Z" fill="#7f5128"/><ellipse cx="85" cy="74" rx="27" ry="21" fill="#fff4e4"/>' + _occhi(68, 102, 48, 6.5)
             + '<ellipse cx="85" cy="64" rx="10" ry="7" fill="#2b2b2b"/><ellipse cx="82" cy="62" rx="3" ry="2" fill="#ffffff"/><path d="M85 71v7M85 78q-9 8-16 1M85 78q9 8 16 1" stroke="#2b2b2b" stroke-width="2.6" fill="none" stroke-linecap="round"/><path d="M78 83 h14 v8 a7 7 0 0 1 -14 0 Z" fill="#ee7b86"/>'
             '<path d="M56 100 Q85 114 114 100" stroke="#d8433b" stroke-width="9" fill="none"/><circle cx="85" cy="114" r="7" fill="#ffd23f"/><g fill="currentColor"><ellipse cx="64" cy="180" rx="20" ry="9"/><ellipse cx="106" cy="180" rx="20" ry="9"/></g><path d="M58 182v5M67 182v5M101 182v5M110 182v5" stroke="#000000" stroke-opacity=".3" stroke-width="2"/>'),
    "coniglio": (130, 200, "#cdbfae", 220, TERRA, '<g fill="currentColor"><ellipse cx="46" cy="42" rx="13" ry="40" transform="rotate(-8 46 42)"/><ellipse cx="84" cy="42" rx="13" ry="40" transform="rotate(8 84 42)"/></g><g fill="#f4bcb8"><ellipse cx="46" cy="44" rx="6" ry="28" transform="rotate(-8 46 44)"/><ellipse cx="84" cy="44" rx="6" ry="28" transform="rotate(8 84 44)"/></g>'
                 '<ellipse cx="65" cy="150" rx="42" ry="46" fill="currentColor"/><ellipse cx="65" cy="156" rx="25" ry="33" fill="#ffffff" fill-opacity=".65"/><circle cx="65" cy="92" r="35" fill="currentColor"/>' + _occhi(52, 78, 88, 5)
                 + '<g fill="#ffffff" fill-opacity=".75"><circle cx="58" cy="106" r="9"/><circle cx="72" cy="106" r="9"/></g><polygon points="60,98 70,98 65,104" fill="#e5737a"/><rect x="60.5" y="112" width="9" height="8" fill="#ffffff"/><path d="M50 106L24 102M50 110L25 114M80 106L106 102M80 110L105 114" stroke="#7a6c60" stroke-width="1.6"/><g fill="currentColor"><ellipse cx="44" cy="192" rx="20" ry="8"/><ellipse cx="86" cy="192" rx="20" ry="8"/></g>'),
    "pulcino": (120, 130, "#ffd23f", 170, TERRA, '<path d="M46 116v10M74 116v10M46 126l-9 3M46 126l9 3M74 126l-9 3M74 126l9 3" stroke="#f08a1f" stroke-width="4" stroke-linecap="round"/><ellipse cx="60" cy="78" rx="46" ry="42" fill="currentColor"/><circle cx="60" cy="38" r="31" fill="currentColor"/><path d="M58 8q-6-8-12-4M61 8q4-9 11-5" stroke="#f0b41c" stroke-width="4" fill="none" stroke-linecap="round"/>'
                '<path d="M16 72 C22 100 44 104 50 86 Z" fill="#f0b41c"/><path d="M104 72 C98 100 76 104 70 86 Z" fill="#f0b41c"/>' + _occhi(48, 72, 34, 5) + '<polygon points="52,43 68,43 60,54" fill="#f08a1f"/>'),
    "gufo": (120, 150, "#9a6b43", 210, TERRA, '<path d="M60 14 C16 14 8 66 14 100 C18 130 38 142 60 142 C82 142 102 130 106 100 C112 66 104 14 60 14 Z" fill="currentColor"/><polygon points="22,34 20,4 48,20" fill="currentColor"/><polygon points="98,34 100,4 72,20" fill="currentColor"/><path d="M14 74 C4 104 18 126 32 128 C26 108 24 92 26 76 Z" fill="#000000" fill-opacity=".22"/><path d="M106 74 C116 104 102 126 88 128 C94 108 96 92 94 76 Z" fill="#000000" fill-opacity=".22"/>'
             '<ellipse cx="60" cy="104" rx="29" ry="33" fill="#efd9b8"/><path d="M42 90q6 7 12 0M54 90q6 7 12 0M66 90q6 7 12 0M42 106q6 7 12 0M54 106q6 7 12 0M66 106q6 7 12 0M48 121q6 7 12 0M60 121q6 7 12 0" stroke="#b08558" stroke-width="2.6" fill="none"/><g fill="#ffffff"><circle cx="41" cy="50" r="19"/><circle cx="79" cy="50" r="19"/></g><g fill="#ffb01f"><circle cx="41" cy="50" r="13"/><circle cx="79" cy="50" r="13"/></g>'
             + _occhi(41, 79, 50, 7.5) + '<polygon points="53,58 67,58 60,72" fill="#f08a1f"/><path d="M46 142v6M52 142v6M68 142v6M74 142v6" stroke="#f08a1f" stroke-width="4" stroke-linecap="round"/>'),
    "tartaruga": (190, 110, "#5aa653", 130, TERRA, '<g fill="#8fc46a"><ellipse cx="162" cy="58" rx="22" ry="19"/><rect x="34" y="78" width="28" height="28" rx="11"/><rect x="104" y="78" width="28" height="28" rx="11"/><polygon points="22,80 4,92 30,90"/><rect x="128" y="60" width="26" height="20"/></g><path d="M14 84 C14 34 48 8 82 8 C118 8 150 34 150 84 Z" fill="currentColor"/>'
                  '<g fill="none" stroke="#000000" stroke-opacity=".25" stroke-width="4"><polygon points="82,24 106,40 100,66 64,66 58,40"/><path d="M58 40L32 34M106 40L132 34M64 66L56 84M100 66L108 84M82 24V8"/></g><rect x="10" y="80" width="144" height="10" rx="5" fill="#3f7d3b"/><circle cx="168" cy="52" r="3.6" fill="#222222"/><path d="M168 66q8 3 13-2" stroke="#41702f" stroke-width="2.4" fill="none"/>'),
    "pesce": (180, 110, "#f58a2e", 170, ACQUA, '<path d="M40 56 L6 18 C16 44 16 66 6 94 Z" fill="currentColor"/><path d="M84 22 C96 2 122 4 132 20 Z" fill="currentColor"/><path d="M88 88 C96 104 114 106 122 92 Z" fill="currentColor"/><path d="M32 56 C56 14 126 6 172 54 C130 104 58 98 32 56 Z" fill="currentColor"/><path d="M36 60 C62 94 130 98 172 54 C140 78 86 84 36 60 Z" fill="#000000" fill-opacity=".12"/>'
              '<path d="M74 28 C62 44 62 68 74 86 L88 90 C76 68 76 44 88 22 Z" fill="#ffffff"/><path d="M120 20 C110 40 110 72 120 92 L130 88 C122 70 122 42 130 22 Z" fill="#ffffff"/><circle cx="148" cy="46" r="8" fill="#ffffff"/><circle cx="150" cy="46" r="4.4" fill="#222222"/><path d="M168 60q-9 3-13-2" stroke="#8a3b12" stroke-width="2.6" fill="none"/>'),
    "delfino": (220, 130, "#5f93bd", 200, ACQUA, '<path d="M8 104 C30 40 104 4 158 32 C178 42 196 48 214 52 C206 62 188 66 174 64 C150 98 90 84 42 112 L52 128 L20 122 L2 126 Z" fill="currentColor"/><path d="M104 22 C112 4 124 0 136 2 C130 12 130 22 134 28 Z" fill="currentColor"/><path d="M174 64 C150 98 90 84 42 112 C84 74 134 82 160 56 Z" fill="#ffffff" fill-opacity=".6"/><path d="M118 74 C112 92 100 102 88 104 C92 92 94 82 98 74 Z" fill="currentColor"/><circle cx="168" cy="48" r="3.6" fill="#1d2b38"/><path d="M212 54 C200 60 188 60 180 58" stroke="#1d2b38" stroke-width="2" fill="none"/>'),
    # ---- i mezzi
    "auto": (260, 120, "#d93f35", 170, TERRA, '<path d="M58 54 C70 20 84 12 108 12 L156 12 C180 12 192 26 206 54 Z" fill="currentColor"/><path d="M72 52 C80 28 90 22 106 22 L124 22 L124 52 Z" fill="#a9dcf7"/><path d="M134 22 L154 22 C172 22 180 32 190 52 L134 52 Z" fill="#a9dcf7"/><path d="M10 92 C6 66 20 56 52 54 L212 54 C240 58 252 66 252 92 Z" fill="currentColor"/>'
             '<rect x="8" y="80" width="246" height="13" rx="5" fill="#000000" fill-opacity=".2"/><path d="M129 56v34" stroke="#000000" stroke-opacity=".3" stroke-width="2.4"/><rect x="138" y="62" width="16" height="4" rx="2" fill="#000000" fill-opacity=".45"/><path d="M236 62q12 4 13 14h-13Z" fill="#fff3a8"/><path d="M12 66h10v10H10Z" fill="#ffb3a8"/>'
             '<g fill="#2e2e33"><circle cx="66" cy="93" r="25"/><circle cx="200" cy="93" r="25"/></g><g fill="#c9ced6"><circle cx="66" cy="93" r="13"/><circle cx="200" cy="93" r="13"/></g><g fill="#7e8691"><circle cx="66" cy="93" r="5"/><circle cx="200" cy="93" r="5"/></g>'),
    "autobus": (270, 140, "#f5b51f", 210, TERRA, '<rect x="8" y="10" width="252" height="106" rx="14" fill="currentColor"/><rect x="8" y="82" width="252" height="10" fill="#000000" fill-opacity=".18"/><g fill="#a9dcf7"><rect x="22" y="26" width="36" height="34" rx="4"/><rect x="66" y="26" width="36" height="34" rx="4"/><rect x="110" y="26" width="36" height="34" rx="4"/><rect x="154" y="26" width="36" height="34" rx="4"/><path d="M226 26h22c6 0 8 4 8 10v30h-30Z"/></g>'
                '<rect x="196" y="26" width="24" height="86" rx="3" fill="#7fbfe0"/><path d="M208 26v86" stroke="#ffffff" stroke-width="2"/><circle cx="252" cy="98" r="6" fill="#fff3a8"/><g fill="#2e2e33"><circle cx="62" cy="116" r="22"/><circle cx="178" cy="116" r="22"/></g><g fill="#c9ced6"><circle cx="62" cy="116" r="11"/><circle cx="178" cy="116" r="11"/></g>'),
    "treno": (320, 150, "#c63a33", 220, TERRA, '<rect x="204" y="42" width="110" height="76" rx="6" fill="#3f77b5"/><g fill="#ffe9a3"><rect x="216" y="56" width="24" height="26"/><rect x="247" y="56" width="24" height="26"/><rect x="278" y="56" width="24" height="26"/></g><rect x="190" y="100" width="18" height="8" fill="#4a4a50"/><rect x="118" y="18" width="74" height="100" fill="currentColor"/><rect x="110" y="10" width="90" height="12" rx="4" fill="#3a3a40"/><rect x="132" y="34" width="46" height="34" fill="#a9dcf7"/>'
              '<rect x="22" y="58" width="100" height="58" rx="22" fill="currentColor"/><path d="M52 58v58M84 58v58" stroke="#ffd23f" stroke-width="5"/><polygon points="36,58 40,22 32,14 66,14 58,22 62,58" fill="#3a3a40"/><circle cx="24" cy="86" r="10" fill="#fff3a8"/><polygon points="4,130 30,108 30,130" fill="#3a3a40"/><rect x="16" y="112" width="300" height="10" fill="#4a4a50"/>'
              '<g fill="#2e2e33"><circle cx="52" cy="128" r="18"/><circle cx="96" cy="128" r="18"/><circle cx="154" cy="128" r="18"/><circle cx="232" cy="130" r="16"/><circle cx="288" cy="130" r="16"/></g><g fill="#ffd23f"><circle cx="52" cy="128" r="6"/><circle cx="96" cy="128" r="6"/><circle cx="154" cy="128" r="6"/><circle cx="232" cy="130" r="5"/><circle cx="288" cy="130" r="5"/></g><path d="M52 128H154" stroke="#c9ced6" stroke-width="5"/>'),
    "bicicletta": (230, 150, "#2f7fc1", 190, TERRA, '<g fill="none" stroke="#2e2e33" stroke-width="7"><circle cx="50" cy="100" r="43"/><circle cx="180" cy="100" r="43"/></g><g stroke="#9aa3ad" stroke-width="2">' + "".join(
        f'<path d="M{cx - 40} 100h80" transform="rotate({30 * i} {cx} 100)"/>' for cx in (50, 180) for i in range(6)) + '</g><path d="M50 100 L84 48 L158 48 L112 100 Z M84 48 L112 100 M158 48 L180 100 M84 48 L78 32 M158 48 L152 24" fill="none" stroke="currentColor" stroke-width="8" stroke-linecap="round"/>'
        '<path d="M60 30h36" stroke="#5a3a22" stroke-width="11" stroke-linecap="round"/><path d="M152 24 h22 q12 2 8 14" fill="none" stroke="#2e2e33" stroke-width="7" stroke-linecap="round"/><circle cx="112" cy="100" r="11" fill="#5b6570"/><path d="M112 100l10 24M102 126h22" stroke="#2e2e33" stroke-width="5" stroke-linecap="round"/>'),
    "barca": (210, 220, "#b5522f", 330, ACQUA, '<path d="M104 8V168" stroke="#7b5230" stroke-width="7"/><path d="M112 14 C158 60 182 104 188 150 L112 150 Z" fill="#ffffff"/><path d="M112 96 C140 96 160 98 176 100 C184 120 187 138 188 150 L112 150 Z" fill="#e8574a"/><path d="M96 34 C66 74 40 110 28 150 L96 150 Z" fill="#fff4dc"/><path d="M106 6l28 8-28 9Z" fill="#ffd23f"/>'
              '<path d="M8 164 L202 164 C194 196 176 214 150 214 L58 214 C32 214 16 196 8 164 Z" fill="currentColor"/><path d="M8 164 L202 164 L198 178 L12 178 Z" fill="#ffffff" fill-opacity=".3"/><path d="M16 190 H194" stroke="#000000" stroke-opacity=".2" stroke-width="4"/>'),
    # ---- le persone e i personaggi
    "bambino": (100, 200, "#3f8fd6", 250, TERRA, _persona('<path d="M24 38 C22 10 40 6 52 8 C68 6 80 18 76 40 C72 28 62 24 50 26 C38 24 30 28 24 38 Z" fill="#6b4226"/>',
                '<rect x="33" y="122" width="14" height="66" fill="#3b4a63"/><rect x="53" y="122" width="14" height="66" fill="#3b4a63"/><path d="M22 196 q2-12 25-10 v10ZM78 196 q-2-12-25-10 v10Z" fill="#c63a33"/><path d="M30 74 q20-8 40 0 l2 54 h-44 Z" fill="currentColor"/>')),
    "bambina": (100, 200, "#e0588f", 245, TERRA, _persona('<path d="M22 44 C16 8 42 4 52 7 C74 4 84 20 78 46 L82 66 L70 62 C76 40 66 26 50 26 C34 26 24 40 30 62 L18 66 Z" fill="#8a4b22"/><circle cx="26" cy="18" r="6" fill="#ffd23f"/>',
                '<rect x="36" y="140" width="10" height="48" fill="#f1c19b"/><rect x="54" y="140" width="10" height="48" fill="#f1c19b"/><path d="M24 196 q2-12 22-10 v10ZM76 196 q-2-12-22-10 v10Z" fill="#7a3f9c"/><path d="M34 74 q16-7 32 0 l16 74 h-64 Z" fill="currentColor"/><path d="M20 140h60l2 8h-64Z" fill="#ffffff" fill-opacity=".45"/>')),
    "pupazzo di neve": (150, 220, "#d8433b", 330, TERRA, '<g fill="#ffffff" stroke="#c6dbe8" stroke-width="3"><circle cx="75" cy="164" r="52"/><circle cx="75" cy="96" r="38"/><circle cx="75" cy="48" r="28"/></g><path d="M38 94L6 70M12 76L4 82M112 94L144 70M138 76L146 82" stroke="#6b4423" stroke-width="5" stroke-linecap="round" fill="none"/>'
                        '<rect x="50" y="2" width="50" height="24" fill="#33363d"/><rect x="40" y="23" width="70" height="8" rx="3" fill="#33363d"/><rect x="50" y="16" width="50" height="7" fill="currentColor"/>' + _occhi(65, 85, 44, 3.6) + '<polygon points="75,50 104,57 75,58" fill="#f08a1f"/><path d="M63 62q12 8 24 0" stroke="#2b2b2b" stroke-width="3" fill="none" stroke-dasharray="2"/>'
                        '<path d="M50 70 Q75 86 100 70 L102 80 Q75 96 48 80 Z" fill="currentColor"/><path d="M92 80l12 32-12 4-10-30Z" fill="currentColor"/><g fill="#33363d"><circle cx="75" cy="102" r="4"/><circle cx="75" cy="118" r="4"/><circle cx="75" cy="146" r="4.5"/><circle cx="75" cy="166" r="4.5"/></g>'),
    "babbo natale": (170, 210, "#cf3030", 330, TERRA, '<g fill="#2e2e33"><rect x="48" y="186" width="30" height="20" rx="6"/><rect x="92" y="186" width="30" height="20" rx="6"/></g><path d="M85 82 C36 84 26 140 30 190 L140 190 C144 140 134 84 85 82 Z" fill="currentColor"/><path d="M46 104L18 146M124 104L152 146" stroke="currentColor" stroke-width="22" stroke-linecap="round"/><g fill="#ffffff"><circle cx="17" cy="150" r="12"/><circle cx="153" cy="150" r="12"/><rect x="77" y="90" width="16" height="100"/><rect x="28" y="180" width="114" height="14" rx="7"/></g>'
                     '<rect x="30" y="140" width="110" height="13" fill="#2e2e33"/><rect x="74" y="136" width="22" height="20" rx="3" fill="#ffd23f"/><rect x="80" y="142" width="10" height="8" fill="#2e2e33"/><circle cx="85" cy="56" r="29" fill="#f8d0ae"/><path d="M52 56 C50 110 74 122 85 124 C96 122 120 110 118 56 C112 72 100 70 85 70 C70 70 58 72 52 56 Z" fill="#ffffff"/>'
                     '<path d="M52 40 C56 14 78 4 96 6 C122 8 138 28 142 52 C130 40 124 38 118 40 Z" fill="currentColor"/><circle cx="142" cy="56" r="9" fill="#ffffff"/><rect x="48" y="34" width="74" height="13" rx="6.5" fill="#ffffff"/>' + _occhi(74, 96, 56, 3.6) + '<circle cx="85" cy="65" r="5.5" fill="#ee8c7a"/><path d="M66 74q10-7 19 0q9-7 19 0q-9 9-19 3q-10 6-19-3Z" fill="#eef1f4"/><path d="M78 84q7 6 14 0" stroke="#b5523f" stroke-width="3" fill="none"/>'),
    "robot": (150, 200, "#8fa9bf", 280, TERRA, '<path d="M75 18V4" stroke="#5b6b7b" stroke-width="5"/><circle cx="75" cy="6" r="6" fill="#e8453c"/><rect x="36" y="18" width="78" height="56" rx="10" fill="currentColor"/><rect x="46" y="30" width="58" height="24" rx="8" fill="#26323d"/><g fill="#6ff0d8"><circle cx="62" cy="42" r="7"/><circle cx="88" cy="42" r="7"/></g><path d="M58 64h34" stroke="#26323d" stroke-width="4"/><rect x="64" y="74" width="22" height="9" fill="#5b6b7b"/>'
              '<rect x="28" y="82" width="94" height="68" rx="9" fill="currentColor"/><path d="M28 96 L10 128 M122 96 L140 128" stroke="#5b6b7b" stroke-width="12" stroke-linecap="round"/><g fill="#ffd23f"><circle cx="10" cy="134" r="10"/><circle cx="140" cy="134" r="10"/></g><rect x="46" y="96" width="58" height="26" rx="4" fill="#26323d"/><path d="M50 110h10l5-8 8 15 6-11 4 4h17" stroke="#6ff0d8" stroke-width="3" fill="none"/>'
              '<g><circle cx="55" cy="136" r="5" fill="#e8453c"/><circle cx="75" cy="136" r="5" fill="#ffd23f"/><circle cx="95" cy="136" r="5" fill="#4fb84f"/></g><g fill="#5b6b7b"><rect x="44" y="150" width="18" height="34"/><rect x="88" y="150" width="18" height="34"/></g><g fill="#26323d"><rect x="34" y="182" width="36" height="16" rx="6"/><rect x="80" y="182" width="36" height="16" rx="6"/></g>'),
    "fantasma": (130, 160, "#f4f6fb", 240, TERRA, '<path d="M65 6 C22 6 12 44 12 80 L12 150 Q24 136 34 150 Q46 164 56 150 Q65 136 76 150 Q86 164 98 150 Q108 136 118 150 L118 80 C118 44 108 6 65 6 Z" fill="currentColor" stroke="#aebbd0" stroke-width="3"/><path d="M92 18 C110 34 114 56 114 82 L114 144 Q106 138 98 150 C100 100 104 60 92 18 Z" fill="#7f90b0" fill-opacity=".22"/><ellipse cx="48" cy="62" rx="9" ry="13" fill="#2b2f3a"/><ellipse cx="82" cy="62" rx="9" ry="13" fill="#2b2f3a"/><circle cx="51" cy="57" r="3.4" fill="#ffffff"/><circle cx="85" cy="57" r="3.4" fill="#ffffff"/><ellipse cx="65" cy="92" rx="10" ry="13" fill="#2b2f3a"/>'),
    # ---- le cose
    "cuore": (130, 120, "#e0303f", 420, TERRA, '<path d="M65 116 C20 80 4 58 4 36 C4 14 20 4 36 4 C50 4 60 12 65 24 C70 12 80 4 94 4 C110 4 126 14 126 36 C126 58 110 80 65 116 Z" fill="currentColor"/><path d="M104 7 C118 12 126 22 126 36 C126 58 110 80 65 116 C96 78 118 50 104 7 Z" fill="#000000" fill-opacity=".13"/><path d="M20 38 C20 24 28 17 38 17" stroke="#ffffff" stroke-width="8" stroke-opacity=".6" fill="none" stroke-linecap="round"/>'),
    "pallone": (110, 110, "#ffffff", 130, TERRA, '<circle cx="55" cy="55" r="51" fill="currentColor" stroke="#33363d" stroke-width="3"/><g fill="#33363d"><polygon points="55,34 75,49 67,72 43,72 35,49"/><polygon points="55,5 68,9 64,20 46,20 42,9"/><polygon points="105,46 105,64 95,66 89,50 96,40"/><polygon points="5,46 5,64 15,66 21,50 14,40"/><polygon points="82,98 68,105 63,95 74,82 86,86"/><polygon points="28,98 42,105 47,95 36,82 24,86"/></g>'
                '<path d="M55 34V20M75 49L89 50M67 72L74 82M43 72L36 82M35 49L21 50" stroke="#33363d" stroke-width="3"/>'),
    "ombrello": (170, 180, "#d8433b", 250, TERRA, '<path d="M85 20V154a13 13 0 0 1-26 0" stroke="#6b4423" stroke-width="7" fill="none" stroke-linecap="round"/><path d="M4 88 C8 38 44 14 85 14 C126 14 162 38 166 88 Q152 74 139 88 Q125 74 112 88 Q98 74 85 88 Q72 74 58 88 Q45 74 31 88 Q18 74 4 88 Z" fill="currentColor"/><path d="M58 88 C60 50 70 26 85 14 C100 26 110 50 112 88 Q98 74 85 88 Q72 74 58 88 Z" fill="#ffffff" fill-opacity=".25"/><path d="M85 14V4" stroke="#6b4423" stroke-width="6" stroke-linecap="round"/>'),
    "torta": (190, 180, "#f7a8bd", 330, TERRA, '<g fill="#5fb8e8"><rect x="60" y="26" width="9" height="34"/><rect x="91" y="22" width="9" height="36"/><rect x="122" y="26" width="9" height="34"/></g><g fill="#ffb01f"><path d="M64.5 6q9 12 0 19q-9-7 0-19ZM95.500 2q9 12 0 19q-9-7 0-19ZM126.500 6q9 12 0 19q-9-7 0-19Z"/></g><ellipse cx="95" cy="168" rx="92" ry="11" fill="#c9d3dd"/><path d="M42 62h106v46H42Z" fill="currentColor"/><ellipse cx="95" cy="62" rx="53" ry="10" fill="#fff4f7"/><path d="M42 62v12q9 12 18 0q9 14 18 0q9 12 17 0q9 14 18 0q9 12 18 0q8 12 17 0V62Z" fill="#fff4f7"/>'
              '<path d="M18 104h154v60H18Z" fill="#a4683f"/><path d="M18 104v14q11 14 22 0q11 16 22 0q11 14 22 0q11 16 22 0q11 14 22 0q11 16 22 0q11 14 22 0V104Z" fill="currentColor"/><path d="M18 142h154" stroke="#fff4f7" stroke-width="7"/><g fill="#d8303f"><circle cx="30" cy="102" r="6"/><circle cx="160" cy="102" r="6"/></g>'),
    "gelato": (100, 200, "#f6a9c0", 330, TERRA, '<polygon points="16,92 84,92 50,198" fill="#dfa45a"/><path d="M26 92L58 172M42 92L64 150M74 92L42 172M58 92L36 150" stroke="#b97a35" stroke-width="3"/><circle cx="32" cy="70" r="28" fill="#fff0c2"/><circle cx="68" cy="70" r="28" fill="#8a5636"/><circle cx="50" cy="38" r="31" fill="currentColor"/><path d="M8 84q8 14 17 2q8 14 17 2q8 12 16 0q8 12 17 0q8 10 17-4v10H8Z" fill="#fff0c2"/><circle cx="50" cy="8" r="8" fill="#d8303f"/><path d="M50 2q6-4 12 0" stroke="#4f8f3a" stroke-width="2.4" fill="none"/><ellipse cx="38" cy="26" rx="8" ry="6" fill="#ffffff" fill-opacity=".5"/>'),
    "mela": (120, 130, "#d8303f", 330, TERRA, '<path d="M60 34 C44 18 8 26 8 66 C8 102 34 126 48 124 C54 122 66 122 72 124 C86 126 112 102 112 66 C112 26 76 18 60 34 Z" fill="currentColor"/><path d="M92 30 C108 38 112 52 112 66 C112 102 86 126 72 124 C98 100 106 64 92 30 Z" fill="#000000" fill-opacity=".13"/><path d="M60 36 C58 22 60 12 68 4" stroke="#6b4423" stroke-width="6" fill="none" stroke-linecap="round"/><path d="M66 20 C78 4 96 4 104 10 C96 26 80 28 66 20 Z" fill="#4fae45"/><ellipse cx="32" cy="58" rx="8" ry="15" fill="#ffffff" fill-opacity=".5" transform="rotate(18 32 58)"/>'),
    "tazza": (170, 150, "#4a8fc7", 300, TERRA, '<path d="M50 42q-9-11 0-20t0-19M78 42q-9-11 0-20t0-19M106 42q-9-11 0-20t0-19" stroke="#b9c4ce" stroke-width="5" fill="none" stroke-linecap="round"/><path d="M130 72 C166 66 166 116 122 114" stroke="currentColor" stroke-width="12" fill="none"/><path d="M18 58h118v44c0 26-18 40-59 40s-59-14-59-40Z" fill="currentColor"/><path d="M112 58h24v44c0 26-18 40-59 40c30-6 36-40 35-84Z" fill="#000000" fill-opacity=".13"/><ellipse cx="77" cy="58" rx="59" ry="11" fill="#ffffff"/><ellipse cx="77" cy="59" rx="51" ry="8" fill="#7a4a2a"/><path d="M34 76v28" stroke="#ffffff" stroke-width="7" stroke-opacity=".45" stroke-linecap="round"/>'),
    "regalo": (150, 150, "#d8433b", 170, TERRA, '<path d="M75 38 C54 2 20 12 34 32 C42 42 60 40 75 40 C90 40 108 42 116 32 C130 12 96 2 75 38 Z" fill="#ffd23f" stroke="#e0a81c" stroke-width="3"/><rect x="12" y="66" width="126" height="80" fill="currentColor"/><rect x="4" y="38" width="142" height="30" rx="3" fill="currentColor"/><rect x="12" y="68" width="126" height="8" fill="#000000" fill-opacity=".18"/><rect x="62" y="38" width="26" height="108" fill="#ffd23f"/><rect x="108" y="76" width="30" height="70" fill="#000000" fill-opacity=".1"/>'),
    "faccina": (130, 130, "#ffd23f", 420, TERRA, '<circle cx="65" cy="65" r="60" fill="currentColor" stroke="#e5a91c" stroke-width="4"/><ellipse cx="45" cy="52" rx="8" ry="12" fill="#3a2a22"/><ellipse cx="85" cy="52" rx="8" ry="12" fill="#3a2a22"/><path d="M32 78 Q65 118 98 78 Q65 92 32 78 Z" fill="#7a2e22"/><path d="M48 97 Q65 106 82 97 Q65 90 48 97 Z" fill="#ee7b86"/><ellipse cx="40" cy="26" rx="16" ry="8" fill="#ffffff" fill-opacity=".45" transform="rotate(-24 40 26)"/>'),
}

# ------------------------------------------------------------------ le parole: italiano (chi chiede) e inglese (le descrizioni che scrive l'AI)

_PAROLE = {
    "sole": "sole soli solicello sun", "luna": "luna mezzaluna moon crescent", "stella": "stella stelle stellina stelline star stars", "nuvola": "nuvola nuvole nuvoletta nuvolette nube nubi cloud clouds",
    "stella cometa": "cometa comete comet comets", "arcobaleno": "arcobaleno arcobaleni rainbow rainbows", "uccello": "uccello uccelli uccellino uccellini gabbiano gabbiani rondine rondini bird birds seagull seagulls",
    "farfalla": "farfalla farfalle farfallina butterfly butterflies", "aereo": "aereo aerei aeroplano aeroplani aeroplanino plane planes airplane airplanes aeroplane", "mongolfiera": "mongolfiera mongolfiere balloon-air",
    "razzo": "razzo razzi astronave astronavi rocket rockets spaceship", "palloncino": "palloncino palloncini balloon balloons", "fiocco di neve": "fiocco fiocchi snowflake snowflakes",
    "montagna": "montagna montagne monte monti mountain mountains", "albero": "albero alberi alberello alberelli quercia tree trees oak", "abete": "abete abeti pino pini fir firs pine pines", "palma": "palma palme palm palms",
    "cespuglio": "cespuglio cespugli siepe bush bushes hedge", "fiore": "fiore fiori fiorellino fiorellini margherita margherite girasole girasoli flower flowers daisy daisies sunflower sunflowers", "tulipano": "tulipano tulipani tulip tulips",
    "fungo": "fungo funghi mushroom mushrooms", "casa": "casa case casetta casette casina villetta villa house houses home cottage", "castello": "castello castelli castle castles", "palazzo": "palazzo palazzi grattacielo grattacieli edificio edifici building buildings skyscraper skyscrapers",
    "faro": "faro fari lighthouse", "tenda": "tenda tende tent tents", "gatto": "gatto gatti gattino gattini gatta micio micino cat cats kitten kittens", "cane": "cane cani cagnolino cagnolini cucciolo dog dogs puppy puppies",
    "coniglio": "coniglio conigli coniglietto coniglietti bunny rabbit rabbits", "pulcino": "pulcino pulcini chick chicks", "gufo": "gufo gufi gufetto civetta owl owls", "tartaruga": "tartaruga tartarughe turtle turtles tortoise",
    "pesce": "pesce pesci pesciolino pesciolini fish fishes", "delfino": "delfino delfini dolphin dolphins", "auto": "auto automobile automobili macchina macchine macchinina car cars", "autobus": "autobus pullman scuolabus bus buses",
    "treno": "treno treni trenino train trains", "bicicletta": "bicicletta biciclette bici bike bikes bicycle bicycles", "barca": "barca barche barchetta barchette veliero velieri nave navi boat boats sailboat ship ships",
    "bambino": "bambino bambini ragazzo ragazzi uomo uomini persona persone omino omini papa' papà boy boys man men person people kid kids child children", "bambina": "bambina bambine ragazza ragazze donna donne mamma principessa girl girls woman women princess",
    "robot": "robot robottino robots", "fantasma": "fantasma fantasmi fantasmino ghost ghosts", "cuore": "cuore cuori cuoricino cuoricini heart hearts", "pallone": "pallone palloni palla palle ball balls football", "ombrello": "ombrello ombrelli umbrella umbrellas",
    "torta": "torta torte cake cakes", "gelato": "gelato gelati cono ice-cream", "mela": "mela mele apple apples", "tazza": "tazza tazze tazzina caffe' caffè cappuccino mug cup cups coffee", "regalo": "regalo regali pacco pacchetto gift gifts present presents",
    "faccina": "faccina faccine smile smiley emoji sorriso",
}
CHE_PEZZO = {p: nome for nome, parole in _PAROLE.items() for p in parole.split()}
_DUE = ((r"alber[oi] di natale|christmas trees?|xmas trees?", "alberodinatale"), (r"pupazz[oi] di neve|snow ?m[ae]n", "pupazzodineve"), (r"babb[oi] natale|santa claus|santa", "babbonatale"), (r"stell[ae] comet[ae]", "cometa"), (r"luna piena|full moon", "lunapiena"), (r"fiocc(?:o|hi) di neve", "fiocco"),
        (r"barc(?:a|he) a vela|sail(?:ing)? ?boats?", "barca"), (r"hot air balloons?", "mongolfiera"), (r"ice ?creams?(?: cones?)?|con[oi] gelat[oi]", "gelato"), (r"pallon[ei] da calcio|soccer balls?", "pallone"), (r"palm trees?", "palma"), (r"pine trees?|fir trees?", "abete"),
        (r"tazz[ae] di (?:caff[eè]'?|t[eè]'?|latte)", "tazza"), (r"faccin[ae] (?:che (?:sorride|ride|sorridono)|sorridenti?|felic[ei])", "faccina"), (r"in riva al mare|sulla spiaggia|al mare|in mare|nel mare|sul mare", "almare"),
        (r"nello spazio|in the space|in space|outer space", "nellospazio"), (r"di notte|at night|nella notte|night sky|cielo stellato|starry sky", "dinotte"), (r"al tramonto|at sunset|at dusk|all'alba|at dawn", "altramonto"), (r"in montagna|tra i monti|in the mountains", "inmontagna"),
        (r"sott'acqua|sotto il mare|in fondo al mare|under ?water|under the sea", "sottacqua"), (r"in citt[aà]'?|in the city|in town", "incitta"), (r"sulla neve|nella neve|in the snow|d'inverno|in winter", "sullaneve"),
        (r"in campagna|nel prato|su un prato|sul prato|in un prato|in giardino|nel bosco|in the (?:garden|meadow|country(?:side)?|field)", "nelprato"))
CHE_PEZZO.update(lunapiena="luna piena", alberodinatale="albero di natale", pupazzodineve="pupazzo di neve", babbonatale="babbo natale")
SFONDI = {"almare": "mare", "mare": "mare", "spiaggia": "mare", "sea": "mare", "ocean": "mare", "beach": "mare", "nellospazio": "spazio", "spazio": "spazio", "space": "spazio", "dinotte": "notte", "notte": "notte", "night": "notte", "altramonto": "tramonto", "tramonto": "tramonto",
          "sunset": "tramonto", "alba": "tramonto", "inmontagna": "montagna", "sottacqua": "sottacqua", "incitta": "citta", "citta'": "citta", "città": "citta", "city": "citta", "strada": "citta", "sullaneve": "neve", "neve": "neve", "snow": "neve", "nelprato": "prato", "prato": "prato", "collina": "prato",
          "colline": "prato", "campagna": "prato", "giardino": "prato", "bosco": "prato", "meadow": "prato", "garden": "prato", "hills": "prato", "erba": "prato", "grass": "prato", "cielo": "", "sky": "", "paesaggio": "prato", "landscape": "prato"}
COLORI = {"#d93636": "rosso rossa rossi rosse red", "#2f74c8": "blu blue", "#6cb8ec": "azzurro azzurra azzurri azzurre celeste celesti", "#f7c92e": "giallo gialla gialli gialle yellow", "#43a047": "verde verdi green", "#f28a2a": "arancione arancioni arancio orange", "#8e4fb8": "viola purple violet",
          "#ef7fae": "rosa pink", "#3a3a40": "nero nera neri nere black", "#f7f7f7": "bianco bianca bianchi bianche white", "#9aa2ad": "grigio grigia grigi grigie grey gray", "#8a5a33": "marrone marroni brown", "#e2b53c": "oro dorato dorata gold golden"}
_CHE_COLORE = {p: c for c, parole in COLORI.items() for p in parole.split()}
_NUMERI = {"un": 1, "uno": 1, "una": 1, "un'": 1, "a": 1, "an": 1, "one": 1, "due": 2, "two": 2, "coppia": 2, "tre": 3, "three": 3, "quattro": 4, "four": 4, "cinque": 5, "five": 5, "sei": 6, "six": 6, "tanti": 5, "tante": 5, "molti": 5, "molte": 5, "alcuni": 3, "alcune": 3, "many": 5, "some": 3, "qualche": 3, "pieno": 5, "piena": 5, "full": 5, "dei": 3,
           "delle": 3, "degli": 3}
# Non cambiano il disegno: si puo' comporre lo stesso. Tutto il resto («che dorme», «sul tetto») vuol dire che i pezzi non bastano, e si chiede all'AI.
_NIENTE = set("il lo la i gli le l' the e ed and con with di d' del dello della dell' of vicino accanto affianco fianco lato next to by near al alla all' allo nel nella in nell' da per me mi molto very bello bella belli belle bel bei grande grandi piccolo piccola piccoli piccole big small little nice beautiful cute "
              "semplice semplici simple carino carina carini carine luminoso bright poi che who that which c'e' c'è ci sta stanno is are anche also pure tutto piu' più colorato colorata colorati colorate davanti dietro intorno attorno around sfondo sullo background disegno drawing".split())
# Finiscono come un plurale, ma sono una cosa sola.
_UNO_SOLO = set("sole lunapiena cane pesce pallone fiore siepe nube nave monte alberodinatale babbonatale pupazzodineve bici auto autobus scuolabus bus santa tree house home cottage lighthouse turtle tortoise plane airplane aeroplane bike bicycle "
                "apple cake snowflake hedge smile balloon-air ice-cream".split())
_MISTI = {"bambini", "kids", "children", "persone", "people"}   # un maschio e una femmina
_A_COLORI = ("fiore", "tulipano", "palloncino", "regalo", "farfalla", "auto", "ombrello", "uccello")   # tre palloncini: di tre colori
# Parole che non cambiano il disegno, ma solo dette di quelle cose: «una farfalla che vola» si', «un cane che vola» no.
_GIA_COSI = {p: set(chi.split("|")) for parole, chi in {
    "vola volano volando flying flies": "uccello|farfalla|aereo|mongolfiera|razzo|palloncino", "nuota nuotano nuotando swimming swims": "pesce|delfino", "naviga navigano sailing": "barca", "vela": "barca",
    "splende splendono splendenti brilla brillano brillante shining shines": "sole|luna|stella|stella cometa|albero di natale", "gioca giocano giocando playing": "bambino|bambina|cane|gatto|pallone",
    "sorride sorridono sorridente sorridenti smiling": "bambino|bambina|cane|faccina|babbo natale|pupazzo di neve", "felice felici happy": "bambino|bambina|cane|faccina|babbo natale", "seduto seduta seduti sitting": "gatto|cane|gufo|coniglio",
    "compleanno birthday": "torta|regalo|palloncino", "fumante calda caldo hot": "tazza", "fresco": "gelato", "medievale": "castello", "fatato fatata": "castello", "vapore": "treno|barca", "corsa": "auto|bicicletta", "calcio": "pallone"}.items() for p in parole.split()}
_PICCOLO, _GRANDE = {"piccolo", "piccola", "piccoli", "piccole", "small", "little", "tiny"}, {"grande", "grandi", "big", "large", "enorme", "enormi", "huge"}


def capisci(testo: str) -> dict:
    """«Una casa con due alberi verdi e il sole» -> {"cose": [(pezzo, quanti, colore, misura)], "sfondo": "", "ignote": []}. «ignote»: le parole che non dicono niente a questo codice."""
    t = " " + re.sub(r"\s+", " ", str(testo or "").lower().replace("’", "'")) + " "
    for come, nome in _DUE:
        t = re.sub(rf"(?<![\wàèéìòù])(?:{come})(?![\wàèéìòù])", lambda m, n=nome: f" {'dei ' if re.match('alberi|pupazzi|barche|stelle|palloni|coni|fiocchi|tazze|faccine', m[0]) else ''}{n} ", t)
    parole = re.findall(r"(?:l|d|un|dell|all|nell|sull|dall)'|[a-zàèéìòù-]+'?", t)
    cose, ignote, sfondo, quanti, misura = [], [], "", 0, 1.0
    for p in parole:
        nudo = p.rstrip("'") if p not in _NIENTE and p not in _NUMERI and p not in CHE_PEZZO and p not in SFONDI else p
        if nudo in CHE_PEZZO:
            nome = CHE_PEZZO[nudo]
            if not any(c[0] == nome for c in cose):
                quante = max(1, min(7, quanti or (3 if re.search(r"[ies]$", nudo) and nudo not in _UNO_SOLO or nudo in _MISTI else 1)))
                cose.append([nome, quante - quante // 2 if nudo in _MISTI else quante, "", misura])
                if nudo in _MISTI and quante > 1:
                    cose.append(["bambina", quante // 2, "", misura])
            quanti, misura = 0, 1.0
        elif nudo in SFONDI:
            sfondo, quanti = sfondo or SFONDI[nudo], 0
        elif nudo in _CHE_COLORE:
            if cose and not cose[-1][2]:
                cose[-1][2] = _CHE_COLORE[nudo]
        elif nudo in _NUMERI:
            quanti = quanti if quanti and nudo in ("dei", "delle", "degli") else _NUMERI[nudo]
        elif nudo in _GIA_COSI and any(c[0] in _GIA_COSI[nudo] for c in cose):
            continue
        elif nudo in _PICCOLO | _GRANDE:
            q = 0.72 if nudo in _PICCOLO else 1.2
            if quanti == 0 and cose and nudo not in ("big", "small", "little", "large", "tiny", "huge"):   # in italiano dopo: «una casa grande»
                cose[-1][3] = q
            else:
                misura = q
        elif nudo not in _NIENTE:
            ignote.append(nudo)
    return {"cose": [tuple(c) for c in cose], "sfondo": sfondo, "ignote": ignote}


# ------------------------------------------------------------------ gli sfondi e la scena

LARGO, ALTO = 1344, 768


def _sfuma(nome: str, *colori) -> str:
    n = len(colori) - 1
    return f'<linearGradient id="{nome}" x1="0" y1="0" x2="0" y2="1">' + "".join(f'<stop offset="{i / n:.2f}" stop-color="{c}"/>' for i, c in enumerate(colori)) + "</linearGradient>"


def _colline(h: int, lontane: str, vicine: str, davanti: str) -> str:
    y = h * 0.70
    return (f'<path d="M0 {y - 30:.0f} Q {LARGO * .2:.0f} {y - 130:.0f} {LARGO * .46:.0f} {y - 40:.0f} T {LARGO} {y - 70:.0f} V{h} H0 Z" fill="{lontane}"/>'
            f'<path d="M0 {y + 40:.0f} Q {LARGO * .3:.0f} {y - 40:.0f} {LARGO * .62:.0f} {y + 24:.0f} T {LARGO} {y - 4:.0f} V{h} H0 Z" fill="{vicine}"/>'
            f'<path d="M0 {y + 96:.0f} Q {LARGO * .4:.0f} {y + 56:.0f} {LARGO * .7:.0f} {y + 92:.0f} T {LARGO} {y + 74:.0f} V{h} H0 Z" fill="{davanti}"/>')


def _ciuffi(h: int, colore: str, caso) -> str:
    fuori = []
    for _ in range(26):
        x, y = caso.randint(12, LARGO - 12), caso.randint(round(h * .87), h - 8)
        fuori.append(f"M{x} {y}l-6 -14M{x} {y}l0 -18M{x} {y}l6 -14")
    return f'<path d="{"".join(fuori)}" stroke="{colore}" stroke-width="3" stroke-linecap="round" fill="none"/>'


def _fiorellini(h: int, caso) -> str:
    return "".join(f'<circle cx="{x}" cy="{y}" r="6" fill="{c}"/><circle cx="{x}" cy="{y}" r="2.4" fill="#ffd23f"/>' for x, y, c in (
        (caso.randint(16, LARGO - 16), caso.randint(round(h * .90), h - 12), caso.choice(("#ffffff", "#f7a8bd", "#fff3a8"))) for _ in range(16)))


def _stelline(h: int, fino: float, quante: int, caso) -> str:
    return '<g fill="#fff8d6">' + "".join(f'<circle cx="{caso.randint(8, LARGO - 8)}" cy="{caso.randint(8, round(h * fino))}" r="{caso.choice((2, 2.5, 3, 4))}"/>' for _ in range(quante)) + "</g>"


def _sfondo(quale: str, h: int, caso) -> tuple[str, str]:
    """(le sfumature, lo sfondo) di un foglio largo 1344 e alto h."""
    tutto = f'<rect width="{LARGO}" height="{h}" fill="url(#fondo-cielo)"/>'
    if quale == "notte":
        return _sfuma("fondo-cielo", "#0d1b45", "#1f3a78", "#46619c"), tutto + _stelline(h, .55, 70, caso) + _colline(h, "#27506b", "#1f5a4a", "#174637")
    if quale == "tramonto":
        return _sfuma("fondo-cielo", "#5b3f8f", "#d8607a", "#f9a75c", "#ffe0a0"), tutto + f'<circle cx="{LARGO * .24:.0f}" cy="{h * .56:.0f}" r="92" fill="#fff0b8"/>' + _colline(h, "#8a5a7d", "#5d6b4f", "#465a3c") + _ciuffi(h, "#34462c", caso)
    if quale == "mare":
        o = round(h * .54)
        onde = "".join(f"M{x} {y}q14 -9 28 0t28 0" for x, y in ((caso.randint(0, LARGO - 60), caso.randint(o + 14, round(h * .80))) for _ in range(34)))
        return (_sfuma("fondo-cielo", "#4fb0ea", "#e2f5ff") + _sfuma("fondo-acqua", "#1f7fc0", "#4fc0dc"), tutto + f'<rect y="{o}" width="{LARGO}" height="{h - o}" fill="url(#fondo-acqua)"/><path d="{onde}" stroke="#d9f4ff" stroke-width="3" fill="none" stroke-linecap="round"/>'
                f'<path d="M0 {h * .86:.0f} Q {LARGO * .3:.0f} {h * .80:.0f} {LARGO * .55:.0f} {h * .87:.0f} T {LARGO} {h * .84:.0f} V{h} H0 Z" fill="#fff6dc"/><path d="M0 {h * .89:.0f} Q {LARGO * .3:.0f} {h * .83:.0f} {LARGO * .55:.0f} {h * .90:.0f} T {LARGO} {h * .87:.0f} V{h} H0 Z" fill="#f2d795"/>')
    if quale == "spazio":
        return (_sfuma("fondo-cielo", "#090d24", "#1b1f4d", "#3a2a63"), tutto + _stelline(h, .97, 120, caso) + f'<circle cx="170" cy="{h * .24:.0f}" r="62" fill="#e29a55"/><circle cx="190" cy="{h * .24 + 12:.0f}" r="48" fill="#000000" fill-opacity=".14"/>'
                f'<ellipse cx="170" cy="{h * .24:.0f}" rx="104" ry="18" fill="none" stroke="#f3cf98" stroke-width="8" transform="rotate(-18 170 {h * .24:.0f})"/><circle cx="1170" cy="{h * .80:.0f}" r="96" fill="#4d9ad6"/><path d="M1090 {h * .77:.0f}q40 -46 80 -20t70 -10q30 40 10 60t-70 6t-90 10Z" fill="#6cc27a"/>')
    if quale == "neve":
        return _sfuma("fondo-cielo", "#8fc1e6", "#eef7fd"), tutto + _colline(h, "#d5e6f2", "#e9f3fa", "#ffffff") + '<g fill="#ffffff">' + "".join(f'<circle cx="{caso.randint(6, LARGO - 6)}" cy="{caso.randint(6, round(h * .7))}" r="{caso.choice((3, 4, 5, 6))}"/>' for _ in range(70)) + "</g>"
    if quale == "citta":
        case, x = [], -20
        while x < LARGO:
            w, a = caso.randint(70, 130), caso.randint(round(h * .22), round(h * .50))
            case.append(f'<rect x="{x}" y="{h * .76 - a:.0f}" width="{w}" height="{a}" fill="{caso.choice(("#a9bed3", "#b8cadc", "#9db3ca"))}"/>')
            case += [f'<rect x="{x + 12 + 24 * c}" y="{h * .76 - a + 14 + 30 * r:.0f}" width="12" height="16" fill="#e8f1f8"/>' for c in range((w - 14) // 24) for r in range((a - 20) // 30)]
            x += w + caso.randint(4, 18)
        return (_sfuma("fondo-cielo", "#6db9ea", "#eaf6fd"), tutto + "".join(case) + f'<rect y="{h * .76:.0f}" width="{LARGO}" height="{h * .05:.0f}" fill="#c9cfd6"/><rect y="{h * .80:.0f}" width="{LARGO}" height="{h * .20:.0f}" fill="#6a727c"/>'
                f'<path d="M0 {h * .905:.0f}H{LARGO}" stroke="#ffffff" stroke-width="8" stroke-dasharray="70"/>')
    if quale == "sottacqua":
        bolle = "".join(f'<circle cx="{caso.randint(20, LARGO - 20)}" cy="{caso.randint(20, round(h * .8))}" r="{caso.choice((5, 7, 10, 13))}"/>' for _ in range(26))
        alghe = "".join(f'<path d="M{x} {h * .92:.0f}q-22 -40 0 -80t0 -{caso.randint(50, 90)}" stroke="{caso.choice(("#2f9c5a", "#3fb36a", "#248a5e"))}" stroke-width="13" fill="none" stroke-linecap="round"/>' for x in range(50, LARGO, 104))
        return _sfuma("fondo-cielo", "#55c3e6", "#2178b5", "#124f8a"), tutto + f'<g fill="none" stroke="#ffffff" stroke-opacity=".55" stroke-width="3">{bolle}</g>{alghe}<path d="M0 {h * .90:.0f} Q {LARGO * .3:.0f} {h * .85:.0f} {LARGO * .6:.0f} {h * .91:.0f} T {LARGO} {h * .88:.0f} V{h} H0 Z" fill="#ecd08c"/>'
    if quale == "montagna":
        m = PEZZI["montagna"]
        monti = "".join(f'<g transform="translate({x} {y:.0f}) scale({s})" color="{c}">{m[5]}</g>' for x, y, s, c in ((-60, h * .74 - 380, 1.9, "#8fa3ba"), (820, h * .74 - 400, 2.0, "#8fa3ba"), (320, h * .74 - 500, 2.5, "#74879d")))
        return _sfuma("fondo-cielo", "#5fb4ea", "#e6f5ff"), tutto + monti + _colline(h, "#8fcb74", "#74bd57", "#5aa83f") + _ciuffi(h, "#418a2e", caso)
    if quale == "neutro":
        return _sfuma("fondo-cielo", "#fdf3dc", "#fbe2bd"), tutto + f'<rect y="{h * .80:.0f}" width="{LARGO}" height="{h * .20:.0f}" fill="#efc894"/><rect y="{h * .80:.0f}" width="{LARGO}" height="7" fill="#dcae74"/>'
    return _sfuma("fondo-cielo", "#57b1ea", "#dff3ff"), tutto + _colline(h, "#a9d790", "#82c763", "#5fae45") + _ciuffi(h, "#418a2e", caso) + _fiorellini(h, caso)


NOMI_SFONDI = ("prato", "mare", "montagna", "citta", "neve", "notte", "tramonto", "spazio", "sottacqua", "neutro")
_OGGETTI = {"cuore", "torta", "gelato", "mela", "tazza", "regalo", "faccina", "ombrello"}
_VICINI = {"gatto", "cane", "coniglio", "pulcino", "gufo", "tartaruga", "bambino", "bambina", "fiore", "tulipano", "fungo", "cespuglio", "pallone", "regalo", "auto", "autobus", "bicicletta", "treno", "robot", "fantasma", "mela", "torta", "gelato", "tazza", "ombrello", "cuore", "faccina"}


# «Un paesaggio», «il mare», «un tramonto» e basta: che cosa ci si mette.
_DI_SOLITO = {"prato": (("albero", 2), ("casa", 1), ("sole", 1), ("fiore", 3)), "mare": (("barca", 1), ("sole", 1), ("uccello", 2)), "montagna": (("abete", 4), ("sole", 1)), "citta": (("auto", 1), ("albero", 2)),
              "neve": (("abete", 3), ("pupazzo di neve", 1)), "notte": (("abete", 3), ("luna", 1)), "tramonto": (("albero", 1), ("uccello", 2)), "spazio": (("razzo", 1),), "sottacqua": (("pesce", 3), ("tartaruga", 1))}


def _quale_sfondo(nomi: list[str], chiesto: str) -> str:
    if chiesto:
        return chiesto
    s = set(nomi)
    if s & {"razzo"}:
        return "spazio"
    if s & {"luna", "luna piena", "stella", "stella cometa", "fantasma"} and "sole" not in s:
        return "notte"
    if s & {"pesce"} and not s & {"barca", "faro", "delfino"}:
        return "sottacqua"
    if s & {"barca", "delfino", "faro", "palma", "pesce"}:
        return "mare"
    if s & {"pupazzo di neve", "babbo natale", "fiocco di neve", "albero di natale"}:
        return "neve"
    if s & {"montagna"}:
        return "montagna"
    if s & {"palazzo", "autobus"} and not s & {"casa", "castello", "albero"}:
        return "citta"
    return "neutro" if s and s <= _OGGETTI else "prato"


def _nel_foglio(px: float, largo: float) -> float:
    """Il centro di una cosa larga `largo`, senza che esca dai lati."""
    return max(largo / 2 + 8, min(LARGO - largo / 2 - 8, LARGO * px))


def _metti(nome: str, cx: float, base: float, alto: float, colore: str = "") -> str:
    """Un pezzo con la base a «base», centrato in «cx»."""
    w, h, suo, _scena, _dove, disegno = PEZZI[nome]
    s = alto / h
    return f'<g transform="translate({cx - w * s / 2:.1f} {base - alto:.1f}) scale({s:.4f})" color="{colore or suo}">{disegno}</g>'


def foglio(largo: float, alto: float) -> int:
    """L'altezza di una scena larga 1344 con le proporzioni di quel foglio."""
    return round(LARGO * alto / max(1.0, largo))


def pezzo(nome: str, x: float, y: float, alto: float, colore: str = "", gira: float = 0.0, specchio: bool = False) -> str:
    """Un pezzo pronto dentro il disegno di un'AI: x = il centro, y = dove poggia. "" = quel pezzo non c'e'."""
    nome = nome if nome in PEZZI else CHE_PEZZO.get(nome, "")
    if not nome or not 4 <= alto <= 4000:
        return ""
    colore = colore if re.fullmatch(r"#[0-9a-fA-F]{6}|#[0-9a-fA-F]{3}", colore or "") else _CHE_COLORE.get(str(colore or "").lower(), "")
    giro = f"translate({x:.1f} {y:.1f}) " + (f"rotate({gira:.1f}) " if gira else "") + ("scale(-1 1) " if specchio else "") + f"translate({-x:.1f} {-y:.1f})"
    return f'<g transform="{giro}">{_metti(nome, x, y, alto, colore)}</g>'


def sfondo(nome: str, largo: float, alto: float) -> str:
    """Uno sfondo pronto, grande come il foglio dell'AI."""
    nome = str(nome or "").lower().strip()
    nome = nome if nome in NOMI_SFONDI else SFONDI.get(nome, "") or "prato"
    sfumature, dietro = _sfondo(nome, foglio(largo, alto), random.Random(nome))
    return f'<g transform="scale({largo / LARGO:.5f})"><defs>{sfumature}</defs>{dietro}</g>'


def componi(capito: dict, h: int = ALTO) -> str:
    """L'SVG della scena. "" = non c'e' niente che si sappia disegnare."""
    cose = [(n, q, c, m) for n, q, c, m in capito["cose"] if n in PEZZI] or [(n, q, "", 1.0) for n, q in _DI_SOLITO.get(capito.get("sfondo") or "", ())]
    if not cose:
        return ""
    nomi = [c[0] for c in cose]
    sfondo = _quale_sfondo(nomi, capito.get("sfondo") or "")
    caso = random.Random("|".join(nomi) + sfondo)   # la stessa richiesta fa lo stesso disegno
    sfumature, dietro = _sfondo(sfondo, h, caso)
    su = min(1.6, h / ALTO)   # su un foglio verticale le cose crescono, ma non piu' larghe del foglio
    cielo = [c for c in cose if PEZZI[c[0]][4] == CIELO]
    terra = [c for c in cose if PEZZI[c[0]][4] in (TERRA, ACQUA) or PEZZI[c[0]][4] == FONDO and sfondo != "montagna"]
    pezzi: list[tuple[float, str]] = []

    # ---- quello che sta in terra (o in acqua): il primo nominato al centro, gli altri ai lati, uno di qua e uno di la'
    di = lambda n, c, i: c or ("" if n not in _A_COLORI or not i else ("#2f74c8", "#f7c92e", "#43a047", "#8e4fb8", "#ef7fae", "#f28a2a")[(i - 1) % 6])  # noqa: E731
    fila = [(n, di(n, c, i if q > 1 else 0), m) for n, q, c, m in terra for i in range(q)]
    solo = len({n for n, _c, _m in fila}) == 1 and len(fila) <= 3
    voci = []
    for i, (n, c, m) in enumerate(fila):
        w, a, _c, scena, _d, _s = PEZZI[n]
        alto = (h * (0.60 if len(fila) == 1 else 0.44) if solo and scena < 400 * su else scena * su) * m * (1 if solo or i % 2 == 0 or sum(1 for x in fila if x[0] == n) < 3 else 0.86)
        voci.append([n, c, alto, w * alto / a])
    spazio = 34
    largo_tutto = max(1.0, sum(v[3] for v in voci) + spazio * max(0, len(voci) - 1))
    misura = min(LARGO * 0.93 / largo_tutto, 1.0)
    if voci and not cielo and max(v[2] for v in voci) < h * 0.5:   # un cane e un gatto da soli: piu' grandi, se no sono persi nel prato
        misura = min(LARGO * 0.78 / largo_tutto, h * 0.54 / max(v[2] for v in voci), 1.8)
    for v in voci:
        v[2], v[3] = v[2] * misura, v[3] * misura
    ordine: list = []
    for i, v in enumerate(voci):
        ordine.insert(0 if i % 2 == 0 and i else len(ordine), v)
    x = (LARGO - sum(v[3] for v in ordine) - spazio * (len(ordine) - 1)) / 2
    for v in ordine:
        n, c, alto, largo = v
        dove = PEZZI[n][4]
        if sfondo == "mare":
            base = h * (0.74 if n == "barca" else 0.72 if dove == ACQUA else 0.93)
        elif dove == ACQUA:
            base = h * 0.5 + alto / 2 + caso.randint(-60, 60) * su
        elif sfondo == "spazio":
            base = h * 0.92
        else:
            base = h * (0.94 if n in _VICINI else 0.88 if dove == TERRA else 0.76)
        if dove == TERRA:
            pezzi.append((base - 1, f'<ellipse cx="{x + largo / 2:.0f}" cy="{base:.0f}" rx="{largo * .46:.0f}" ry="{max(6, largo * .045):.0f}" fill="#000000" fill-opacity=".16"/>'))
        pezzi.append((base, _metti(n, x + largo / 2, base, alto, c)))
        x += largo + spazio

    # ---- il cielo: i lati prima del centro, cosi' niente finisce dietro ai tetti
    posti = [(0.86, 0.19), (0.15, 0.17), (0.66, 0.13), (0.36, 0.13), (0.93, 0.42), (0.07, 0.40), (0.50, 0.10), (0.76, 0.34), (0.25, 0.33)]
    if sfondo == "spazio" and not terra:
        posti = [(0.5, 0.5)] + posti
    da_solo = not terra and len(cielo) == 1 and cielo[0][1] == 1
    volanti = [(n, i, q) for n, q, _c, _m in cielo if n in ("palloncino", "uccello", "farfalla", "aereo", "mongolfiera", "razzo", "stella", "fiocco di neve") for i in range(q)]
    gruppo = {(n, i): k for k, (n, i, _q) in enumerate(volanti)} if not terra and not da_solo and len(volanti) <= 5 else {}   # tre palloncini e basta: insieme, in mezzo al foglio
    for n, q, c, m in sorted(cielo, key=lambda c: c[0] not in ("sole", "luna", "luna piena")):
        w, a, _c, scena, _d, _s = PEZZI[n]
        for i in range(q):
            alto = min(h * 0.56, LARGO * 0.6 * a / w) if da_solo else scena * su * m * (1 if i % 2 == 0 else 0.8)
            if n == "arcobaleno":
                pezzi.append((0, _metti(n, LARGO * 0.5, h * 0.74, min(h * 0.62, LARGO * 0.9 * a / w), c)))
                continue
            if (n, i) in gruppo:
                k, tutti = gruppo[(n, i)], len(gruppo)
                alto = min(h * (0.50 if tutti < 4 else 0.38), LARGO * 0.8 / tutti * a / w) * (1 if k % 2 == 0 else 0.86)
                px, py = 0.5 + (k - (tutti - 1) / 2) * min(0.2, 0.8 / tutti), 0.42 if k % 2 == 0 else 0.36
            else:
                px, py = (0.5, 0.46) if da_solo else posti.pop(0) if posti else (caso.uniform(0.05, 0.95), caso.uniform(0.08, 0.4))
            pezzi.append((1, _metti(n, _nel_foglio(px, w * alto / a), max(alto + 8, h * py + alto / 2), alto, di(n, c, i if q > 1 else 0))))
    if sfondo in ("prato", "mare", "montagna") and "nuvola" not in nomi:   # un cielo vuoto e' triste: due nuvole, dove c'e' posto
        for px, py in posti[:2]:
            pezzi.append((0.5, _metti("nuvola", _nel_foglio(px, 160 * su), h * py + 40, 84 * su)))
    pezzi.sort(key=lambda p: p[0])
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {LARGO} {h}"><defs>{sfumature}</defs>{dietro}{"".join(p for _y, p in pezzi)}</svg>'
