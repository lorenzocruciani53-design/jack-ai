"""I 19 disegni delle icone di Jack (l'Originale è la foto dell'atomo di vetro): li usa crea_icone_app.py.
Ogni disegno è un SVG 1024x1024 a tutta pagina; tutti rappresentano Jack: l'atomo, la voce, il codice, il nome."""
from __future__ import annotations

import math
import random

C = 512


def orbite(stroke, w, rx=330, ry=118, cx=C, cy=C, extra="", colori=None, elettroni=None):
    """Le tre orbite dell'atomo; con elettroni=(colore, raggio) un elettrone su ognuna."""
    out = []
    for i, ang in enumerate((0, 60, 120)):
        col = colori[i] if colori else stroke
        out.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" transform="rotate({ang} {cx} {cy})" fill="none" stroke="{col}" stroke-width="{w}" {extra}/>')
    if elettroni:
        ce, re = elettroni
        for ang, t in ((0, 35), (60, 215), (120, 300)):
            a, r = math.radians(t), math.radians(ang)
            x, y = rx * math.cos(a), ry * math.sin(a)
            out.append(f'<circle cx="{cx + x * math.cos(r) - y * math.sin(r):.1f}" cy="{cy + x * math.sin(r) + y * math.cos(r):.1f}" r="{re}" fill="{ce}"/>')
    return "".join(out)


def svg(corpo, defs=""):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024"><defs>{defs}</defs>{corpo}</svg>'


GLOW = lambda i, d: f'<filter id="{i}" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="{d}" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
BLUR = lambda i, d: f'<filter id="{i}" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="{d}"/></filter>'


def vetro():
    d = ('<linearGradient id="f" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#9db7ff"/><stop offset=".55" stop-color="#c9a8f5"/><stop offset="1" stop-color="#ffb8d9"/></linearGradient>'
         + BLUR("b", 60) + GLOW("g", 14) +
         '<radialGradient id="n" cx=".38" cy=".35" r=".7"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#cfe0ff"/></radialGradient>'
         '<linearGradient id="v" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".42"/><stop offset="1" stop-color="#fff" stop-opacity=".12"/></linearGradient>')
    c = ('<rect width="1024" height="1024" fill="url(#f)"/>'
         '<g filter="url(#b)"><circle cx="230" cy="250" r="210" fill="#7fe0ff" opacity=".7"/><circle cx="820" cy="780" r="240" fill="#ff8fc8" opacity=".7"/><circle cx="800" cy="220" r="150" fill="#fff2a8" opacity=".6"/></g>'
         '<rect x="150" y="150" width="724" height="724" rx="170" fill="url(#v)" stroke="#fff" stroke-opacity=".65" stroke-width="5"/>'
         '<path d="M190 330 Q 200 200 330 190 L 700 190" fill="none" stroke="#fff" stroke-opacity=".7" stroke-width="10" stroke-linecap="round"/>'
         + orbite("#ffffff", 30, rx=270, ry=96, extra='stroke-opacity=".92" filter="url(#g)"', elettroni=("#ffffff", 24)) +
         '<circle cx="512" cy="512" r="58" fill="url(#n)" filter="url(#g)"/>')
    return svg(c, d)


def neon():
    d = GLOW("g", 16) + '<radialGradient id="f" cx=".5" cy=".5" r=".7"><stop offset="0" stop-color="#1d0b33"/><stop offset="1" stop-color="#05040a"/></radialGradient>'
    griglia = "".join(f'<path d="M{x} 0 V1024" stroke="#2a1840" stroke-width="2"/>' for x in range(0, 1025, 64)) + "".join(f'<path d="M0 {y} H1024" stroke="#2a1840" stroke-width="2"/>' for y in range(0, 1025, 64))
    c = ('<rect width="1024" height="1024" fill="url(#f)"/>' + f'<g opacity=".55">{griglia}</g>'
         + f'<g filter="url(#g)">{orbite("", 20, colori=("#ff2bd6", "#29e6ff", "#b46bff"), extra='stroke-linecap="round"', elettroni=("#ffffff", 18))}</g>'
         '<circle cx="512" cy="512" r="46" fill="#fff" filter="url(#g)"/><circle cx="512" cy="512" r="70" fill="none" stroke="#ff2bd6" stroke-width="6" filter="url(#g)"/>')
    return svg(c, d)


def oro():
    d = ('<radialGradient id="f" cx=".5" cy=".42" r=".75"><stop offset="0" stop-color="#22202b"/><stop offset="1" stop-color="#060608"/></radialGradient>'
         '<linearGradient id="o" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff4b8"/><stop offset=".35" stop-color="#e2b13c"/><stop offset=".6" stop-color="#9a6a0c"/><stop offset=".8" stop-color="#f6d77a"/><stop offset="1" stop-color="#b8860b"/></linearGradient>'
         '<radialGradient id="n" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#fff8d6"/><stop offset=".5" stop-color="#e2b13c"/><stop offset="1" stop-color="#7a5200"/></radialGradient>' + GLOW("g", 6))
    c = ('<rect width="1024" height="1024" fill="url(#f)"/>'
         '<circle cx="512" cy="512" r="420" fill="none" stroke="url(#o)" stroke-width="5" opacity=".8"/>'
         '<circle cx="512" cy="512" r="400" fill="none" stroke="url(#o)" stroke-width="1.5" opacity=".6"/>'
         + orbite("url(#o)", 16, rx=320, ry=112) + '<circle cx="512" cy="512" r="56" fill="url(#n)" filter="url(#g)"/>'
         + "".join(f'<circle cx="{512 + 320 * math.cos(math.radians(a)) * math.cos(math.radians(r)) - 112 * math.sin(math.radians(a)) * math.sin(math.radians(r)):.1f}" cy="{512 + 320 * math.cos(math.radians(a)) * math.sin(math.radians(r)) + 112 * math.sin(math.radians(a)) * math.cos(math.radians(r)):.1f}" r="14" fill="url(#n)"/>' for a, r in ((40, 0), (200, 60), (310, 120))))
    return svg(c, d)


def cromo():
    d = ('<linearGradient id="f" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2f3746"/><stop offset="1" stop-color="#0b0e14"/></linearGradient>'
         '<linearGradient id="m" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset=".3" stop-color="#9aa4b5"/><stop offset=".5" stop-color="#eef1f6"/><stop offset=".7" stop-color="#4e586a"/><stop offset="1" stop-color="#dfe4ec"/></linearGradient>'
         '<radialGradient id="n" cx=".35" cy=".3" r=".85"><stop offset="0" stop-color="#fff"/><stop offset=".45" stop-color="#aab3c2"/><stop offset="1" stop-color="#2c3340"/></radialGradient>')
    c = ('<rect width="1024" height="1024" fill="url(#f)"/><ellipse cx="512" cy="900" rx="420" ry="60" fill="#000" opacity=".35"/>'
         + orbite("#11151d", 52, rx=320, ry=116) + orbite("url(#m)", 38, rx=320, ry=116, elettroni=("url(#n)", 30))
         + '<circle cx="512" cy="512" r="78" fill="#11151d"/><circle cx="512" cy="512" r="70" fill="url(#n)"/>'
         '<ellipse cx="490" cy="486" rx="24" ry="14" fill="#fff" opacity=".9"/>')
    return svg(c, d)


def synthwave():
    d = ('<linearGradient id="f" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#140736"/><stop offset=".45" stop-color="#5a1667"/><stop offset=".62" stop-color="#ff5f6d"/><stop offset=".62" stop-color="#12052a"/><stop offset="1" stop-color="#0a0318"/></linearGradient>'
         '<linearGradient id="s" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffe36e"/><stop offset="1" stop-color="#ff3d9a"/></linearGradient>'
         '<mask id="r"><rect width="1024" height="1024" fill="#fff"/>' + "".join(f'<rect x="0" y="{y}" width="1024" height="{h}" fill="#000"/>' for y, h in ((470, 10), (505, 14), (540, 18), (575, 22), (610, 26))) + '</mask>' + GLOW("g", 12))
    linee = "".join(f'<path d="M512 635 L{x} 1024" stroke="#ff4fd8" stroke-width="3" opacity=".7"/>' for x in range(-600, 1700, 150))
    oriz = "".join(f'<path d="M0 {y:.0f} H1024" stroke="#ff4fd8" stroke-width="3" opacity=".7"/>' for y in (650, 672, 702, 745, 805, 890, 1010))
    c = ('<rect width="1024" height="1024" fill="url(#f)"/>'
         '<circle cx="512" cy="470" r="230" fill="url(#s)" mask="url(#r)"/>' + linee + oriz +
         f'<g filter="url(#g)">{orbite("#4ff3ff", 16, rx=300, ry=104, cy=440)}</g><circle cx="512" cy="440" r="40" fill="#fff" filter="url(#g)"/>')
    return svg(c, d)


def boreale():
    random.seed(4)
    d = ('<linearGradient id="f" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#020817"/><stop offset=".7" stop-color="#06263b"/><stop offset="1" stop-color="#0a3442"/></linearGradient>'
         '<linearGradient id="a1" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#3dffb0" stop-opacity="0"/><stop offset=".4" stop-color="#3dffb0"/><stop offset="1" stop-color="#9b5cff" stop-opacity=".2"/></linearGradient>'
         '<linearGradient id="a2" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#7affd9" stop-opacity=".1"/><stop offset=".6" stop-color="#b06bff"/><stop offset="1" stop-color="#ff6bd0" stop-opacity="0"/></linearGradient>'
         + BLUR("b", 28) + GLOW("g", 10))
    stelle = "".join(f'<circle cx="{random.randint(0, 1024)}" cy="{random.randint(0, 700)}" r="{random.choice((1.5, 2, 2.5, 3.5))}" fill="#fff" opacity="{random.uniform(.4, 1):.2f}"/>' for _ in range(90))
    c = ('<rect width="1024" height="1024" fill="url(#f)"/>' + stelle +
         '<g filter="url(#b)" opacity=".85"><path d="M-50 420 C 200 260, 420 520, 620 330 S 980 260, 1100 380 L1100 470 C 900 380, 760 560, 560 450 S 180 420, -50 560 Z" fill="url(#a1)"/>'
         '<path d="M-50 300 C 260 160, 480 380, 700 240 S 1000 200, 1100 260 L1100 320 C 860 290, 720 420, 520 330 S 160 330, -50 400 Z" fill="url(#a2)" opacity=".8"/></g>'
         '<path d="M0 1024 L0 860 L150 760 L260 830 L400 700 L540 820 L660 740 L800 840 L900 780 L1024 860 L1024 1024 Z" fill="#020a12"/>'
         f'<g filter="url(#g)">{orbite("#e9fff7", 9, rx=250, ry=88, cy=520, extra='stroke-opacity=".9"')}</g><circle cx="512" cy="520" r="30" fill="#fff" filter="url(#g)"/>')
    return svg(c, d)


def abisso():
    random.seed(7)
    d = ('<radialGradient id="f" cx=".5" cy="0" r="1.1"><stop offset="0" stop-color="#1477a8"/><stop offset=".55" stop-color="#062a52"/><stop offset="1" stop-color="#010814"/></radialGradient>'
         + GLOW("g", 18) + BLUR("b", 22))
    raggi = "".join(f'<polygon points="{x},0 {x + 70},0 {x + 260},1024 {x + 120},1024" fill="#fff" opacity=".05"/>' for x in (60, 300, 560, 780))
    bolle = "".join(f'<circle cx="{random.randint(80, 950)}" cy="{random.randint(80, 950)}" r="{random.randint(6, 22)}" fill="none" stroke="#bff7ff" stroke-width="3" opacity=".45"/>' for _ in range(16))
    c = ('<rect width="1024" height="1024" fill="url(#f)"/><g filter="url(#b)">' + raggi + '</g>' + bolle +
         f'<g filter="url(#g)">{orbite("#62f6ff", 14, rx=300, ry=110, extra='stroke-opacity=".85"')}</g>'
         '<circle cx="512" cy="512" r="90" fill="#62f6ff" opacity=".25" filter="url(#g)"/><circle cx="512" cy="512" r="44" fill="#e8feff" filter="url(#g)"/>')
    return svg(c, d)


def cristallo():
    d = '<radialGradient id="f" cx=".5" cy=".45" r=".75"><stop offset="0" stop-color="#1c2156"/><stop offset="1" stop-color="#080a1f"/></radialGradient>' + GLOW("g", 8)
    top, bot = (512, 150), (512, 900)
    anello = [(512 + 330 * math.cos(math.radians(a)), 400 + 70 * math.sin(math.radians(a))) for a in range(0, 360, 45)]
    colori = ["#7aa2ff", "#a98bff", "#5fd3ff", "#c58cff", "#4f7dff", "#8ed8ff", "#9f7bff", "#6ab0ff"]
    facce = []
    for i in range(8):
        a, b = anello[i], anello[(i + 1) % 8]
        if a[1] + b[1] > 800:  # dietro: non si vede
            pass
        facce.append(f'<polygon points="{top[0]},{top[1]} {a[0]:.0f},{a[1]:.0f} {b[0]:.0f},{b[1]:.0f}" fill="{colori[i]}" opacity=".92"/>')
        facce.append(f'<polygon points="{bot[0]},{bot[1]} {a[0]:.0f},{a[1]:.0f} {b[0]:.0f},{b[1]:.0f}" fill="{colori[(i + 3) % 8]}" opacity=".88"/>')
    contorni = "".join(f'<path d="M{top[0]} {top[1]} L{x:.0f} {y:.0f} L{bot[0]} {bot[1]}" stroke="#fff" stroke-opacity=".35" stroke-width="3" fill="none"/>' for x, y in anello)
    c = ('<rect width="1024" height="1024" fill="url(#f)"/>' + "".join(facce) + contorni +
         '<polygon points="512,150 600,400 512,470 424,400" fill="#fff" opacity=".25"/>'
         + orbite("#ffffff", 10, rx=300, ry=104, cy=500, extra='stroke-opacity=".9" filter="url(#g)"') + '<circle cx="512" cy="500" r="30" fill="#fff" filter="url(#g)"/>')
    return svg(c, d)


def carta():
    d = '<filter id="o" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="14" stdDeviation="16" flood-color="#5a2a10" flood-opacity=".28"/></filter>'
    c = ('<rect width="1024" height="1024" fill="#f6ebdd"/>'
         '<circle cx="512" cy="512" r="400" fill="#ffd3b5" filter="url(#o)"/>'
         '<circle cx="512" cy="512" r="320" fill="#ffab8a" filter="url(#o)"/>'
         '<circle cx="512" cy="512" r="236" fill="#f0735f" filter="url(#o)"/>'
         + f'<g filter="url(#o)">{orbite("#fff8ee", 30, rx=330, ry=118, extra='stroke-linecap="round"')}</g>'
         '<circle cx="512" cy="512" r="56" fill="#fff8ee" filter="url(#o)"/><circle cx="512" cy="512" r="26" fill="#f0735f"/>')
    return svg(c, d)


def pixel():
    lato, n = 1024, 32
    cella = lato // n
    pezzi = ['<rect width="1024" height="1024" fill="#13142a"/>']
    colori = ("#5fd0ff", "#ff6bd6", "#ffd86b")
    for gy in range(n):
        for gx in range(n):
            x, y = (gx + 0.5) * cella - C, (gy + 0.5) * cella - C
            col = None
            if x * x + y * y < 60 ** 2:
                col = "#ffffff" if x * x + y * y < 34 ** 2 else "#ff9ad5"
            else:
                for i, ang in enumerate((0, 60, 120)):
                    a = math.radians(-ang)
                    xr, yr = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
                    v = (xr / 340) ** 2 + (yr / 124) ** 2
                    if abs(v - 1) < 0.16:
                        col = colori[i]
                        break
            if col:
                pezzi.append(f'<rect x="{gx * cella}" y="{gy * cella}" width="{cella}" height="{cella}" fill="{col}"/>')
                pezzi.append(f'<rect x="{gx * cella}" y="{gy * cella}" width="{cella}" height="6" fill="#fff" opacity=".22"/>')
    for k in range(0, lato + 1, cella):
        pezzi.append(f'<path d="M{k} 0 V1024 M0 {k} H1024" stroke="#000" stroke-opacity=".25" stroke-width="2"/>')
    return svg("".join(pezzi))


def argilla():
    d = ('<linearGradient id="f" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffe1cc"/><stop offset="1" stop-color="#ffc4dc"/></linearGradient>'
         '<filter id="o" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="10" dy="22" stdDeviation="20" flood-color="#b0567a" flood-opacity=".35"/></filter>' + BLUR("b", 6) +
         '<radialGradient id="n" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#ffc0d4"/><stop offset="1" stop-color="#ff6f9c"/></radialGradient>')
    c = ('<rect width="1024" height="1024" fill="url(#f)"/>'
         + f'<g filter="url(#o)">{orbite("", 64, rx=310, ry=112, colori=("#8ec5ff", "#b39cff", "#7fe0c0"), extra='stroke-linecap="round"')}</g>'
         + f'<g filter="url(#b)" transform="translate(-8 -12)">{orbite("#ffffff", 14, rx=310, ry=112, extra='stroke-opacity=".55"')}</g>'
         '<circle cx="512" cy="512" r="92" fill="url(#n)" filter="url(#o)"/><ellipse cx="482" cy="476" rx="34" ry="22" fill="#fff" opacity=".6" filter="url(#b)"/>')
    return svg(c, d)


def galassia():
    random.seed(11)
    d = ('<radialGradient id="f" cx=".5" cy=".5" r=".75"><stop offset="0" stop-color="#1a1238"/><stop offset="1" stop-color="#03020a"/></radialGradient>'
         '<radialGradient id="c" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#fff7e0"/><stop offset=".3" stop-color="#ffc98a" stop-opacity=".8"/><stop offset="1" stop-color="#ff7ad9" stop-opacity="0"/></radialGradient>' + BLUR("b", 3))
    punti = []
    for braccio in (0, math.pi):
        for k in range(420):
            t = k / 420 * 3.4
            r = 40 + 115 * t
            a = braccio + t * 1.6 + random.gauss(0, 0.12)
            x, y = C + r * math.cos(a) + random.gauss(0, 12), C + 0.62 * r * math.sin(a) + random.gauss(0, 10)
            col = random.choice(("#9ab8ff", "#c8a6ff", "#ff9ad5", "#ffffff"))
            punti.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{random.choice((1.5, 2, 2.5, 3)):.1f}" fill="{col}" opacity="{random.uniform(.35, .95):.2f}"/>')
    stelle = "".join(f'<circle cx="{random.randint(0, 1024)}" cy="{random.randint(0, 1024)}" r="{random.choice((1, 1.5, 2))}" fill="#fff" opacity="{random.uniform(.3, .9):.2f}"/>' for _ in range(120))
    c = ('<rect width="1024" height="1024" fill="url(#f)"/>' + stelle + f'<g transform="rotate(-20 512 512)"><g filter="url(#b)">{"".join(punti)}</g></g>'
         + orbite("#ffffff", 4, rx=360, ry=126, extra='stroke-opacity=".35"') + '<circle cx="512" cy="512" r="150" fill="url(#c)"/><circle cx="512" cy="512" r="26" fill="#fff"/>')
    return svg(c, d)


def ghiaccio():
    random.seed(3)
    d = ('<linearGradient id="f" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e8f7ff"/><stop offset=".55" stop-color="#a7d8f7"/><stop offset="1" stop-color="#5aa3d6"/></linearGradient>' + GLOW("g", 8))
    fiocchi = "".join(
        f'<g transform="translate({random.randint(60, 960)} {random.randint(60, 960)}) scale({random.uniform(.5, 1.2):.2f})" stroke="#fff" stroke-width="3" opacity=".8">'
        + "".join(f'<path d="M0 0 L{18 * math.cos(math.radians(a)):.1f} {18 * math.sin(math.radians(a)):.1f}"/>' for a in range(0, 360, 60)) + '</g>' for _ in range(18))
    ghiaccioli = "".join(f'<polygon points="{x},0 {x + w},0 {x + w / 2},{h}" fill="#fff" opacity=".85"/>' for x, w, h in ((40, 60, 120), (130, 40, 80), (210, 70, 160), (330, 50, 100), (420, 80, 190), (560, 46, 90), (640, 70, 150), (760, 54, 110), (850, 76, 170), (950, 50, 90)))
    esagono = " ".join(f"{512 + 64 * math.cos(math.radians(a)):.0f},{545 + 64 * math.sin(math.radians(a)):.0f}" for a in range(30, 390, 60))
    c = ('<rect width="1024" height="1024" fill="url(#f)"/>' + fiocchi + ghiaccioli
         + orbite("#6aa9d9", 44, rx=300, ry=108, cy=545) + orbite("#ffffff", 28, rx=300, ry=108, cy=545, elettroni=("#ffffff", 26))
         + f'<polygon points="{esagono}" fill="#fff" stroke="#6aa9d9" stroke-width="10" filter="url(#g)"/>')
    return svg(c, d)


def olografico():
    d = ('<linearGradient id="f" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffd1f0"/><stop offset=".2" stop-color="#c9d4ff"/><stop offset=".4" stop-color="#b8fff0"/><stop offset=".6" stop-color="#fff7b8"/><stop offset=".8" stop-color="#ffc2c2"/><stop offset="1" stop-color="#d9c2ff"/></linearGradient>'
         '<linearGradient id="h" x1="1" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8af5ff" stop-opacity=".6"/><stop offset=".5" stop-color="#ff9bf0" stop-opacity="0"/><stop offset="1" stop-color="#a3ffb5" stop-opacity=".6"/></linearGradient>'
         '<radialGradient id="l" cx=".3" cy=".25" r=".6"><stop offset="0" stop-color="#fff" stop-opacity=".8"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
         '<filter id="o" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="10" stdDeviation="14" flood-color="#6a5cff" flood-opacity=".35"/></filter>')
    c = ('<rect width="1024" height="1024" fill="url(#f)"/><rect width="1024" height="1024" fill="url(#h)"/><rect width="1024" height="1024" fill="url(#l)"/>'
         + f'<g filter="url(#o)">{orbite("#ffffff", 30, rx=320, ry=114, elettroni=("#ffffff", 30))}</g><circle cx="512" cy="512" r="60" fill="#fff" filter="url(#o)"/>')
    return svg(c, d)


def terminale():
    d = '<linearGradient id="f" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1b2333"/><stop offset="1" stop-color="#0a0e15"/></linearGradient>' + GLOW("g", 8)
    c = ('<rect width="1024" height="1024" fill="url(#f)"/>'
         '<rect x="110" y="170" width="804" height="684" rx="56" fill="#0d1117" stroke="#30363d" stroke-width="6"/>'
         '<path d="M110 226 Q110 170 166 170 H858 Q914 170 914 226 V260 H110 Z" fill="#161b22"/>'
         '<circle cx="180" cy="216" r="16" fill="#ff5f57"/><circle cx="232" cy="216" r="16" fill="#febc2e"/><circle cx="284" cy="216" r="16" fill="#28c840"/>'
         '<text x="190" y="590" font-family="Consolas, Menlo, monospace" font-size="290" font-weight="700" fill="#3fdc7a" filter="url(#g)">&gt;_</text>'
         '<rect x="640" y="380" width="120" height="210" rx="8" fill="#3fdc7a" opacity=".85"/>'
         '<text x="190" y="760" font-family="Consolas, Menlo, monospace" font-size="72" fill="#8b949e">jack code</text>')
    return svg(c, d)


def voce():
    d = ('<radialGradient id="f" cx=".5" cy=".5" r=".75"><stop offset="0" stop-color="#1d1240"/><stop offset="1" stop-color="#06040f"/></radialGradient>'
         '<radialGradient id="s" cx=".35" cy=".3" r=".9"><stop offset="0" stop-color="#9f8bff"/><stop offset=".45" stop-color="#6c5cff"/><stop offset=".75" stop-color="#ff5ca8"/><stop offset="1" stop-color="#ffb35c"/></radialGradient>' + GLOW("g", 30))
    barre = "".join(f'<rect x="{512 + (i - 3) * 64 - 18}" y="{512 - h / 2}" width="36" height="{h}" rx="18" fill="#fff"/>' for i, h in enumerate((90, 170, 270, 340, 270, 170, 90)))
    c = ('<rect width="1024" height="1024" fill="url(#f)"/><circle cx="512" cy="512" r="330" fill="url(#s)" filter="url(#g)" opacity=".55"/>'
         '<circle cx="512" cy="512" r="310" fill="url(#s)"/><circle cx="512" cy="512" r="310" fill="none" stroke="#fff" stroke-opacity=".35" stroke-width="6"/>' + barre)
    return svg(c, d)


def firma():
    d = '<linearGradient id="o" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#c9932e"/><stop offset=".5" stop-color="#f3d27a"/><stop offset="1" stop-color="#b47b1c"/></linearGradient>'
    c = ('<rect width="1024" height="1024" fill="#f6efe3"/>'
         '<text x="512" y="640" text-anchor="middle" font-family="Georgia, \'Times New Roman\', serif" font-style="italic" font-weight="700" font-size="330" fill="#1c1930" letter-spacing="-8">Jack</text>'
         '<path d="M230 720 C 420 660, 640 770, 820 690" fill="none" stroke="url(#o)" stroke-width="14" stroke-linecap="round"/>'
         + orbite("url(#o)", 7, rx=70, ry=25, cx=800, cy=300) + '<circle cx="800" cy="300" r="12" fill="#c9932e"/>')
    return svg(c, d)


def minimal():
    c = ('<rect width="1024" height="1024" fill="#ffffff"/>' + orbite("#111111", 18, rx=320, ry=114, elettroni=("#111111", 30)) + '<circle cx="512" cy="512" r="44" fill="#111111"/>')
    return svg(c)


def mezzanotte():
    d = '<linearGradient id="f" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#101638"/><stop offset="1" stop-color="#3b1c5e"/></linearGradient>' + GLOW("g", 10)
    c = ('<rect width="1024" height="1024" fill="url(#f)"/>' + orbite("#ffffff", 20, rx=320, ry=114, extra='stroke-opacity=".95"', elettroni=("#ffd3f2", 22))
         + '<circle cx="512" cy="512" r="46" fill="#fff" filter="url(#g)"/>'
         '<circle cx="190" cy="200" r="6" fill="#fff" opacity=".8"/><circle cx="840" cy="230" r="4" fill="#fff" opacity=".7"/><circle cx="800" cy="840" r="5" fill="#fff" opacity=".6"/>')
    return svg(c, d)


DISEGNI = [
    ("vetro", "Vetro", vetro), ("neon", "Neon", neon), ("oro", "Oro", oro), ("cromo", "Cromo", cromo),
    ("synthwave", "Anni '80", synthwave), ("boreale", "Aurora boreale", boreale), ("abisso", "Abisso", abisso),
    ("cristallo", "Cristallo", cristallo), ("carta", "Carta", carta), ("pixel", "Pixel", pixel), ("argilla", "Argilla", argilla),
    ("galassia", "Galassia", galassia), ("ghiaccio", "Ghiaccio", ghiaccio), ("olografico", "Olografico", olografico),
    ("terminale", "Jack Code", terminale), ("voce", "Voce", voce), ("firma", "Firma", firma), ("minimal", "Essenziale", minimal),
    ("mezzanotte", "Mezzanotte", mezzanotte),
]

def rendi(cartella, solo=None):
    """Disegna gli SVG e li fotografa con Chrome (1024x1024) in <cartella>/<id>.png."""
    import pathlib
    import subprocess
    import tempfile
    cartella = pathlib.Path(cartella)
    cartella.mkdir(parents=True, exist_ok=True)
    chrome = next((p for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                               r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                               r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe") if pathlib.Path(p).exists()), None)
    if not chrome:
        raise SystemExit("Serve Chrome o Edge per disegnare le icone.")
    with tempfile.TemporaryDirectory() as tmp:
        for ident, _, f in DISEGNI:
            if solo and ident not in solo:
                continue
            p = pathlib.Path(tmp) / f"{ident}.svg"
            p.write_text(f(), encoding="utf-8")
            subprocess.run([chrome, "--headless", "--disable-gpu", f"--user-data-dir={pathlib.Path(tmp) / 'profilo'}", "--hide-scrollbars",
                            "--force-device-scale-factor=1", "--window-size=1024,1024", f"--screenshot={cartella / (ident + '.png')}", p.as_uri()],
                           check=True, capture_output=True, timeout=60)
