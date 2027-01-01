"""Fogli da stampare e riempire a penna: a righe, a quadretti, pentagrammi, planning, orario, liste con le caselle, turni, firme, ricevute, tabelloni, segnapunti, labirinti, esercizi di matematica con le soluzioni, tabelline, righello, tris, battaglia navale, domino, lettere da ricalcare (1/1/2027).

Su trentasette fogli che la gente chiede ne partivano due: il resto finiva in un Word fatto dall'AI, coi quadretti di trattini e i conti degli esercizi sbagliati. Qui le misure sono vere, i risultati li calcola il programma e ogni labirinto ha una strada sola.
`chiesto` capisce la richiesta solo se non avanza niente (un disegno, un tema, un'altra cosa da fare): se no ci pensa l'AI."""
from __future__ import annotations

import random
import re
from datetime import date

from . import da_stampare as S

MM = 200 / 25.4
GIORNI = ("Lunedì", "Martedì", "Mercoledì", "Giovedì", "Venerdì", "Sabato", "Domenica")
RIGA, FINE = (150, 182, 214), (205, 211, 221)
_N = {"un": 1, "uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10, "dodici": 12, "quindici": 15, "sedici": 16, "venti": 20, "trenta": 30, "quaranta": 40, "cinquanta": 50, "cento": 100}


def _num(x, se_no: int = 0) -> int:
    return int(x) if str(x or "").isdigit() else _N.get(str(x or ""), se_no)


def _largo():
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (S.ALTO, S.LARGO), "white")
    return im, ImageDraw.Draw(im)


def _adatta(d, t: str, largo: float, alto: int, peso: int = 400):
    """Il carattere piu' grande, fino ad `alto`, con cui il testo entra."""
    while alto > 16 and d.textlength(t, font=S._font(alto, peso)) > largo:
        alto -= 2
    return S._font(alto, peso)


def _titolo(d, t: str, larga: int = S.LARGO, y: int = 130) -> None:
    S._centro(d, larga / 2, y, t, _adatta(d, t, larga - 200, 64, 700))


# ------------------------------------------------------------------------------------------------ fogli vuoti
def _righe(c: dict):
    im, d = S._foglio()
    passo = c.get("mm", 8) * MM
    y = 200.0
    while y < S.ALTO - 90:
        d.line((90, round(y), S.LARGO - 90, round(y)), fill=RIGA, width=2)
        y += passo
    d.line((240, 90, 240, S.ALTO - 70), fill=(232, 150, 150), width=2)
    return im


def _quadretti(c: dict):
    im, d = S._foglio()
    mm = c.get("mm", 5)
    passo = mm * MM
    nx, ny = int((S.LARGO - 110) / passo), int((S.ALTO - 110) / passo)
    x0, y0 = (S.LARGO - nx * passo) / 2, (S.ALTO - ny * passo) / 2
    for k in range(nx + 1):
        grosso = mm == 1 and k % 10 == 0
        d.line((round(x0 + k * passo), round(y0), round(x0 + k * passo), round(y0 + ny * passo)), fill=(222, 130, 110) if grosso else (240, 200, 188) if mm == 1 else RIGA, width=3 if grosso else 1 if mm == 1 else 2)
    for k in range(ny + 1):
        grosso = mm == 1 and k % 10 == 0
        d.line((round(x0), round(y0 + k * passo), round(x0 + nx * passo), round(y0 + k * passo)), fill=(222, 130, 110) if grosso else (240, 200, 188) if mm == 1 else RIGA, width=3 if grosso else 1 if mm == 1 else 2)
    return im


def _puntini(c: dict):
    im, d = S._foglio()
    passo, r = 5 * MM, 3
    for i in range(1, int(S.ALTO / passo)):
        for k in range(1, int(S.LARGO / passo) + 1):
            x, y = k * passo, i * passo + 10
            if 60 < x < S.LARGO - 60 and 60 < y < S.ALTO - 60:
                d.ellipse((x - r, y - r, x + r, y + r), fill=(165, 172, 184))
    return im


def _pentagramma(c: dict):
    im, d = S._foglio()
    for k in range(12):
        for r in range(5):
            y = round(170 + k * 178 + r * 2 * MM)
            d.line((110, y, S.LARGO - 110, y), fill=(90, 96, 108), width=2)
    return im


# ------------------------------------------------------------------------------------------------ tabelle
def _tabella(titolo: str, teste: list[str], nomi: list[str], righe: int, prima: float = .28, sotto: str = ""):
    """Una griglia in orizzontale: la prima colonna piu' larga, coi nomi se ci sono."""
    im, d = _largo()
    _titolo(d, titolo, S.ALTO, 105)
    righe = max(righe, len(nomi))
    x0, y0, larga, alta = 80, 180, S.ALTO - 160, S.LARGO - 250 - (40 if sotto else 0)
    testa = 74
    passo = min(210, (alta - testa) / righe)
    resto = (larga * (1 - prima)) / max(1, len(teste) - 1)
    xs = [x0, *(x0 + larga * prima + k * resto for k in range(len(teste)))] if len(teste) > 1 else [x0, x0 + larga]
    d.rectangle((x0, y0, x0 + larga, y0 + testa), fill=(238, 241, 247))
    for k, t in enumerate(teste):
        if t:
            S._centro(d, (xs[k] + xs[k + 1]) / 2, y0 + testa / 2, t, _adatta(d, t, xs[k + 1] - xs[k] - 12, 34, 700))
    for r in range(righe):
        y = y0 + testa + r * passo
        if r < len(nomi):
            d.text((x0 + 16, y + passo / 2), nomi[r], font=_adatta(d, nomi[r], xs[1] - xs[0] - 28, int(min(38, passo * .6)), 500), fill=S.NERO, anchor="lm")
        d.line((x0, y + passo, x0 + larga, y + passo), fill=(178, 185, 197), width=2)
    for x in xs:
        d.line((x, y0, x, y0 + testa + righe * passo), fill=(178, 185, 197), width=2)
    d.rectangle((x0, y0, x0 + larga, y0 + testa + righe * passo), outline=S.NERO, width=3)
    if sotto:
        d.text((x0, S.LARGO - 50), sotto, font=S._font(28), fill=S.GRIGIO, anchor="lm")
    return im


def _settimana(c: dict):
    im, d = _largo()
    _titolo(d, "Planning della settimana", S.ALTO, 105)
    d.text((80, 190), "Settimana dal ____________  al ____________", font=S._font(30), fill=S.GRIGIO, anchor="lm")
    larga, alta = (S.ALTO - 160) / 4, (S.LARGO - 300) / 2
    for k, g in enumerate((*GIORNI, "Note")):
        x, y = 80 + k % 4 * larga, 230 + k // 4 * alta
        d.rectangle((x, y, x + larga, y + alta), outline=(150, 157, 170), width=3)
        d.rectangle((x + 2, y + 2, x + larga - 2, y + 66), fill=(238, 241, 247))
        d.text((x + 22, y + 34), g, font=S._font(36, 700), fill=S.TINTE[3] if g == "Domenica" else S.NERO, anchor="lm")
        for r in range(1, 9):
            yy = y + 66 + r * (alta - 80) / 9
            d.line((x + 20, yy, x + larga - 20, yy), fill=S.CHIARO, width=2)
    return im


def _lista(c: dict) -> S.Fogli:
    voci, fogli = [S._leggibile(v)[:120] for v in c.get("voci") or []], S.Fogli()
    voci = [v[:1].upper() + v[1:] for v in voci if v]
    colonne = 2 if len(voci) > 22 else 1
    per, passo = 22 * colonne, 88
    blocchi = [voci[i:i + per] for i in range(0, len(voci), per)] or [[]]
    for b in blocchi:
        im, d = S._foglio()
        _titolo(d, c.get("titolo") or "Lista")
        larga = (S.LARGO - 220) / colonne
        for k in range(per if b == blocchi[-1] or not voci else len(b)):
            x, y = 110 + k // 22 * larga, 260 + k % 22 * passo
            d.rounded_rectangle((x, y, x + 42, y + 42), 8, outline=S.NERO, width=4)
            if k < len(b):
                d.text((x + 66, y + 21), b[k], font=_adatta(d, b[k], larga - 110, 42), fill=S.NERO, anchor="lm")
            else:
                d.line((x + 66, y + 44, x + larga - 40, y + 44), fill=FINE, width=2)
        fogli.append(im)
    return fogli


def _ricevuta(c: dict):
    from .conti_piccoli import in_lettere
    im, d = S._foglio()
    n = c["euro"]
    intero, cent = int(n), round((n - int(n)) * 100)
    lettere = f"{in_lettere(intero)}/{cent:02}"
    soldi = S.scritto(n) if cent == 0 else f"{intero:,}".replace(",", ".") + f",{cent:02}"
    for giro, copia in enumerate(("copia per chi paga", "copia per chi riceve")):
        y = 90 + giro * 1120
        d.rounded_rectangle((90, y, S.LARGO - 90, y + 1000), 24, outline=S.NERO, width=4)
        d.text((140, y + 80), "RICEVUTA", font=S._font(64, 800), fill=S.NERO, anchor="lm")
        d.text((S.LARGO - 140, y + 80), copia, font=S._font(28), fill=S.GRIGIO, anchor="rm")
        riga = y + 215
        for nome, valore in (("Numero", ""), ("Ricevo da", c.get("da", "")), ("la somma di", f"€ {soldi}  ({lettere} euro)"), ("per", c.get("per", "")), ("pagata con", ""), ("Luogo e data", "")):
            d.text((140, riga), nome, font=S._font(36), fill=S.GRIGIO, anchor="lm")
            d.line((410, riga + 28, S.LARGO - 140, riga + 28), fill=FINE, width=3)
            if valore:
                d.text((425, riga - 2), valore, font=_adatta(d, valore, S.LARGO - 590, 44, 600), fill=S.NERO, anchor="lm")
            riga += 104
        d.text((950, y + 880), "Firma", font=S._font(36), fill=S.GRIGIO, anchor="lm")
        d.line((1070, y + 908, S.LARGO - 140, y + 908), fill=FINE, width=3)
        if giro == 0:
            for x in range(60, S.LARGO - 60, 36):
                d.line((x, 1150, x + 18, 1150), fill=S.GRIGIO, width=2)
    return im


# ------------------------------------------------------------------------------------------------ giochi
def _torneo(c: dict):
    im, d = _largo()
    nomi = [S._leggibile(n)[:30] for n in c.get("nomi") or []]
    n = c["quante"]
    _titolo(d, c.get("titolo") or "Tabellone", S.ALTO, 95)
    turni = n.bit_length()   # 8 squadre: 4 colonne, l'ultima e' chi vince
    larga, alta, y0 = (S.ALTO - 160) / turni, (S.LARGO - 260) / n, 190
    nome_turno = {2: "Finale", 4: "Semifinali", 8: "Quarti", 16: "Ottavi", 32: "Sedicesimi"}
    for t in range(turni):
        quante = n >> t
        x = 80 + t * larga
        S._centro(d, x + larga * .42, 160, nome_turno.get(quante, "Vince"), S._font(30, 700), S.GRIGIO)
        for k in range(quante):
            y = y0 + alta * (1 << t) * (k + .5)
            d.line((x, y, x + larga * .84, y), fill=S.NERO, width=4)
            if t == 0 and k < len(nomi):
                d.text((x + 6, y - 8), nomi[k], font=_adatta(d, nomi[k], larga * .8, int(min(36, alta * .6)), 600), fill=S.NERO, anchor="ls")
            if quante > 1:
                mezzo = y0 + alta * (1 << t) * ((k | 1) + 0)
                d.line((x + larga * .84, y, x + larga * .84, mezzo), fill=S.NERO, width=4)
                if k % 2 == 0:
                    d.line((x + larga * .84, mezzo, x + larga, mezzo), fill=S.NERO, width=4)
    return im


def labirinto(larga: int, alta: int, caso: random.Random) -> tuple[set, list]:
    """(i passaggi aperti fra due caselle, la strada). Ogni casella si raggiunge in un modo solo: la strada e' una."""
    aperti, viste, pila = set(), {(0, 0)}, [(0, 0)]
    while pila:
        x, y = pila[-1]
        vicine = [(a, b) for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)) if 0 <= a < larga and 0 <= b < alta and (a, b) not in viste]
        if not vicine:
            pila.pop()
            continue
        v = caso.choice(vicine)
        aperti.add(frozenset(((x, y), v)))
        viste.add(v)
        pila.append(v)
    da, coda = {(0, 0): None}, [(0, 0)]
    for p in coda:
        for v in ((p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)):
            if v not in da and frozenset((p, v)) in aperti:
                da[v] = p
                coda.append(v)
    strada, p = [], (larga - 1, alta - 1)
    while p:
        strada.append(p)
        p = da[p]
    return aperti, strada[::-1]


def _labirinti(c: dict, caso: random.Random | None = None) -> S.Fogli:
    caso, fogli = caso or random.Random(), S.Fogli()
    larga = {"facile": 12, "medio": 20, "difficile": 32}[c.get("livello", "medio")]
    lato = (S.LARGO - 260) / larga
    alta = int((S.ALTO - 520) / lato)
    aperti, strada = labirinto(larga, alta, caso)
    for soluzione in (False, True):
        im, d = S._foglio()
        _titolo(d, "Labirinto: la strada" if soluzione else "Labirinto")
        x0, y0 = 130, 300
        px = lambda x, y: (x0 + x * lato, y0 + y * lato)  # noqa: E731
        grosso = max(4, int(lato / 9))
        if soluzione:
            d.line([px(x + .5, y + .5) for x, y in strada], fill=S.TINTE[3], width=max(6, int(lato / 4)), joint="curve")
        for y in range(alta):
            for x in range(larga):
                if y and frozenset(((x, y), (x, y - 1))) not in aperti:
                    d.line((*px(x, y), *px(x + 1, y)), fill=S.NERO, width=grosso)
                if x and frozenset(((x, y), (x - 1, y))) not in aperti:
                    d.line((*px(x, y), *px(x, y + 1)), fill=S.NERO, width=grosso)
        for a, b in ((px(1, 0), px(larga, 0)), (px(0, alta), px(larga - 1, alta)), (px(0, 0), px(0, alta)), (px(larga, 0), px(larga, alta))):
            d.line((*a, *b), fill=S.NERO, width=grosso + 2)
        S._centro(d, x0 + lato / 2, y0 - 34, "Entrata", S._font(30, 700), S.TINTE[2])
        S._centro(d, x0 + (larga - .5) * lato, y0 + alta * lato + 36, "Uscita", S._font(30, 700), S.TINTE[2])
        fogli.append(im)
    return fogli


def _tris(c: dict):
    im, d = S._foglio()
    _titolo(d, "Tris")
    for k in range(6):
        x, y, q = 170 + k % 2 * 720, 290 + k // 2 * 670, 190
        for r in (1, 2):
            d.line((x + r * q, y, x + r * q, y + 3 * q), fill=S.NERO, width=8)
            d.line((x, y + r * q, x + 3 * q, y + r * q), fill=S.NERO, width=8)
    return im


def _battaglia(c: dict):
    im, d = S._foglio()
    _titolo(d, "Battaglia navale", y=90)
    q = 88
    for giro, nome in enumerate(("Le mie navi", "Le navi nemiche")):
        x0, y0 = (S.LARGO - 11 * q) / 2, 215 + giro * 1075
        S._centro(d, S.LARGO / 2, y0 - 40, nome, S._font(40, 700))
        for r in range(11):
            for k in range(11):
                d.rectangle((x0 + k * q, y0 + r * q, x0 + (k + 1) * q, y0 + (r + 1) * q), outline=(150, 157, 170), width=3, fill=(238, 241, 247) if not r or not k else None)
                if bool(r) != bool(k):
                    S._centro(d, x0 + (k + .5) * q, y0 + (r + .5) * q, str(k) if not r else "ABCDEFGHIL"[r - 1], S._font(40, 700))
    S._centro(d, S.LARGO / 2, S.ALTO - 50, "A testa: 1 nave da 4, 2 da 3, 3 da 2, 4 da 1. Non si toccano.", S._font(30), S.GRIGIO)
    return im


def _domino(c: dict) -> S.Fogli:
    im, d = S._foglio()
    tessere = [(a, b) for a in range(7) for b in range(a, 7)]
    punti = {0: (), 1: (4,), 2: (0, 8), 3: (0, 4, 8), 4: (0, 2, 6, 8), 5: (0, 2, 4, 6, 8), 6: (0, 2, 3, 5, 6, 8)}
    q = 180
    for n, t in enumerate(tessere):
        x, y = 77 + n % 4 * 380, 90 + n // 4 * 310
        d.rounded_rectangle((x, y, x + 2 * q, y + q), 22, outline=S.NERO, width=5)
        d.line((x + q, y + 18, x + q, y + q - 18), fill=S.NERO, width=5)
        for m, v in enumerate(t):
            for p in punti[v]:
                cx, cy = x + m * q + q / 2 + (p % 3 - 1) * 50, y + q / 2 + (p // 3 - 1) * 50
                d.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), fill=S.NERO)
    return S._uno(im)


def _righello(c: dict):
    im, d = _largo()
    x0 = 160
    for giro in range(3):
        y = 200 + giro * 430
        d.rectangle((x0 - 40, y, round(x0 + 250 * MM) + 40, y + 200), outline=S.NERO, width=3)
        for k in range(251):
            x = round(x0 + k * MM)
            d.line((x, y, x, y + (95 if k % 10 == 0 else 70 if k % 5 == 0 else 42)), fill=S.NERO, width=3 if k % 10 == 0 else 2)
            if k % 10 == 0:
                S._centro(d, x, y + 130, str(k // 10), S._font(40, 600))
    d.text((x0 - 40, 1500), "Stampalo «a dimensione reale» (100%). Per controllare: una carta di credito è larga 8,56 cm.", font=S._font(28), fill=S.GRIGIO, anchor="lm")
    return im


# ------------------------------------------------------------------------------------------------ scuola
SEGNI = {"addizioni": "+", "sottrazioni": "−", "moltiplicazioni": "×", "divisioni": ":"}


def esercizi(tipi: list[str], quanti: int, cifre: int = 0, massimo: int = 0, caso: random.Random | None = None) -> list[tuple[int, str, int, int]]:
    """[(a, segno, b, risultato)], tutti diversi: le sottrazioni non vanno sotto zero, le divisioni tornano senza resto."""
    caso, fuori, visti, giri = caso or random.Random(), [], set(), 0
    while len(fuori) < quanti and giri < 20000:
        giri += 1
        che = tipi[len(fuori) % len(tipi)]
        lo, hi = (10 ** (cifre - 1) if cifre > 1 else 1, 10 ** cifre - 1) if cifre else (1, massimo or 100)
        if che in ("addizioni", "sottrazioni"):
            a, b = caso.randint(lo, hi), caso.randint(lo, hi)
            if che == "sottrazioni":
                a, b = max(a, b), min(a, b)
                r = a - b
            else:
                r = a + b
                if massimo and not cifre and r > massimo:
                    continue
        elif che == "moltiplicazioni":
            if not cifre:
                lo, hi = 2, 10
            a, b = caso.randint(max(2, lo), hi), caso.randint(max(2, lo), hi)
            r = a * b
        else:
            b = caso.randint(2, 9)
            r = caso.randint(2, 10) if not cifre else caso.randint(max(2, -(-lo // b)), hi // b)
            a = b * r
        if (a, che, b) in visti:
            continue
        visti.add((a, che, b))
        fuori.append((a, SEGNI[che], b, r))
    return fuori


def _esercizi(c: dict, caso: random.Random | None = None) -> S.Fogli:
    conti, fogli = esercizi(c["tipi"], c["quanti"], c.get("cifre", 0), c.get("massimo", 0), caso), S.Fogli()
    per = 30
    for soluzioni in (False, True):
        for da in range(0, len(conti), per):
            im, d = S._foglio()
            _titolo(d, "Soluzioni" if soluzioni else " e ".join(c["tipi"]).capitalize())
            if not soluzioni and da == 0:
                d.text((110, 220), "Nome ______________________      Data ______________", font=S._font(32), fill=S.GRIGIO, anchor="lm")
            righe = -(-min(per, len(conti) - da) // 2)
            passo = min(130, 1880 / max(1, righe))
            for k, (a, s, b, r) in enumerate(conti[da:da + per]):
                x, y = 110 + k % 2 * 740, 320 + k // 2 * passo
                d.text((x, y), f"{da + k + 1}.", font=S._font(28), fill=S.GRIGIO, anchor="lm")
                f = S._font(46, 500)
                t = f"{a} {s} {b} ="
                d.text((x + 80, y), t, font=f, fill=S.NERO, anchor="lm")
                fine = x + 96 + d.textlength(t, font=f)
                if soluzioni:
                    d.text((fine, y), str(r), font=S._font(46, 700), fill=S.TINTE[2], anchor="lm")
                else:
                    d.line((fine, y + 26, min(fine + 190, x + 690), y + 26), fill=S.GRIGIO, width=3)
            fogli.append(im)
    return fogli


def _tabelline(c: dict):
    im, d = S._foglio()
    una = c.get("quale")
    if una:
        _titolo(d, f"Tabellina del {una}")
        for k in range(1, 11):
            S._centro(d, S.LARGO / 2, 260 + k * 180, f"{una} × {k} = {una * k}", S._font(96, 600))
        return im
    _titolo(d, "Le tabelline")
    q = 130
    x0, y0 = (S.LARGO - 11 * q) / 2, 330
    for r in range(11):
        for k in range(11):
            testa = not r or not k
            d.rectangle((x0 + k * q, y0 + r * q, x0 + (k + 1) * q, y0 + (r + 1) * q), outline=(160, 167, 180), width=3, fill=(226, 233, 250) if testa else (246, 248, 252) if r == k else None)
            S._centro(d, x0 + (k + .5) * q, y0 + (r + .5) * q, "×" if not r and not k else str(max(r, 1) * max(k, 1)), S._font(50, 700 if testa else 400))
    return im


def _ricalca(c: dict):
    im, d = S._foglio()
    t = S._leggibile(c["testo"])[:24]
    _titolo(d, t if len(t) > 1 else f"La lettera {t}")
    alto = 150
    while d.textlength(t, font=S._font(alto, 300)) > S.LARGO - 260:
        alto -= 10
    f = S._font(alto, 300)
    passo = alto * 1.75
    spazio = d.textlength(t, font=f) + alto * .55
    y, r = 330.0, 0
    while y + alto < S.ALTO - 90:
        base = y + alto
        d.line((110, base, S.LARGO - 110, base), fill=RIGA, width=3)
        d.line((110, base - alto * .73, S.LARGO - 110, base - alto * .73), fill=(215, 227, 240), width=2)
        quante = int((S.LARGO - 260 + alto * .55) / spazio)
        for k in range(max(1, quante) if r % 3 != 2 else 1):   # due righe da ricalcare, una da fare da soli
            d.text((130 + k * spazio, base), t, font=f, fill=S.GRIGIO if r == 0 and k == 0 else (205, 210, 220), anchor="ls")
        y += passo
        r += 1
    return im


def _anno(c: dict):
    import calendar
    im, d = S._foglio()
    anno, rosse = c["anno"], S.feste(c["anno"])
    _titolo(d, str(anno), y=110)
    larga, alta = (S.LARGO - 180) / 3, (S.ALTO - 260) / 4
    for m in range(12):
        x0, y0 = 90 + m % 3 * larga, 210 + m // 3 * alta
        d.text((x0 + 12, y0), S._MESI[m].capitalize(), font=S._font(40, 700), fill=S.NERO, anchor="lm")
        q = (larga - 36) / 7
        for k, g in enumerate("LMMGVSD"):
            S._centro(d, x0 + (k + .5) * q, y0 + 56, g, S._font(24, 600), S.TINTE[3] if k == 6 else S.GRIGIO)
        for r, sett in enumerate(calendar.Calendar(0).monthdatescalendar(anno, m + 1)):
            for k, g in enumerate(sett):
                if g.month == m + 1:
                    S._centro(d, x0 + (k + .5) * q, y0 + 106 + r * 62, str(g.day), S._font(30, 700 if g in rosse else 400), S.TINTE[3] if k == 6 or g in rosse else S.NERO)
    return im


# ------------------------------------------------------------------------------------------------ capire
_STAMPA = re.compile(r"\b(?:da stampare|stampabil[ei]|stampa\w*|in pdf|pdf|per la stampa)\b")
_RIEMPIE = frozenset("fammi fai fa fare farmi mi me crea creami genera generami disegna disegnami prepara preparami voglio vorrei serve servono dammi puoi riesci un uno una il lo la i gli le l di del della dello dei delle degli da per con in a al alla ad e ed che sia si no "
                     "stampare stampa stampami stampabile stampabili pdf a4 foglio fogli pagina modello favore grazie jack ciao semplice bel bello bella piccolo piccola vuoto vuota vuoti vuote nuovo nuova mio mia bianco bianca scrivere riempire compilare "
                     "bambini bambino bambina bimbi bimbo bimba scuola casa penna frigo appendere tutto tutti tutte nostro nostra mano ragazzi figlio figlia giocare ritagliare".split())


def _solo(t: str, *via: str) -> bool:
    """Vero se, tolte le parole capite, non avanza niente che conta."""
    for v in via:
        t = re.sub(v, " ", t)
    return not [p for p in re.findall(r"[a-z0-9]+", t) if p not in _RIEMPIE]


def _elenco(testo: str) -> list[str]:
    """Le voci dopo i due punti, o dopo «con»."""
    m = re.search(r"(?s):\s*(.+)$", testo) or re.search(r"(?is)\bcon\s+(?:scritto\s+|i nomi\s+(?:di\s+)?|dentro\s+)?(.+)$", testo)
    if not m:
        return []
    voci = [re.sub(r"(?i)^(?:e|poi)\s+", "", v).strip(" .!?;\"«»") for v in re.split(r"[,;\n]|\s+e\s+", re.sub(r"(?i),?\s*(?:da stampare|in pdf|per favore|grazie)[.!]?\s*$", "", m[1]))]
    return [v for v in voci if v]


def _prima(t: str) -> str:
    return re.split(r":", t, maxsplit=1)[0]


_ORE = r"\b(?:di |da |a )?(?:\d{1,2}|una|due|tre|quattro|cinque|sei|sette|otto|nove|dieci) ore\b"


def chiesto(testo: str) -> dict | None:
    """Quale foglio, o None. `tipo` e' sempre «foglio»: lo fa `fatto`."""
    if not isinstance(testo, str) or not 6 <= len(testo.strip()) <= 700 or "/media/" in testo:
        return None
    t = S._piano(testo).strip(" .!?")
    testa = _prima(t)[:220]
    if re.search(r"\b(?:come (?:si|faccio|posso|funzion\w*|costruisc\w+)|perche|cos e|che cos|spieg\w+|regole|excel|word|app|sito|codice|html|python|gioco online|scriv\w+ (?:un|una|il|la) (?:mail|lettera|messaggio)|non)\b", testa):
        return None
    stampa = bool(_STAMPA.search(t)) or bool(re.search(rf"\b{S._FAI}\b", t) and (re.search(r"\bbattaglia navale\b|\bpentagramm\w+\b|\btessere del domino\b", t) or re.search(r"\b(?:\d{1,3}|dieci|venti|trenta) \w+", t) and re.search(r"\bcon (?:le |i )?(?:soluzion\w+|risultat\w+)\b", t)))
    f = lambda quale, **k: {"tipo": "foglio", "quale": quale, **k}  # noqa: E731
    foglio = bool(re.search(r"\bfogl[io]\w*\b|\bpagin[ae]\b", testa))
    # fogli vuoti
    if (foglio or stampa) and ":" not in t:
        if m := re.search(r"\b(?:a )?(?:quadretti|quadrettat[oa]|quadri)\b(?: (?:da |di )?(?:(\d{1,2}) ?(?:mm|millimetri)|(mezzo centimetro)|(?:(?:un|1) (?:cm|centimetro))))?", t):
            mm = int(m[1]) if m[1] else 10 if re.search(r"cm|un centimetro", m[0]) else 5
            return f("quadretti", mm=mm) if 2 <= mm <= 30 and _solo(t, re.escape(m[0])) else None
        if re.search(r"\bmillimetrat[oa]\b", t):
            return f("quadretti", mm=1) if _solo(t, r"\b(?:carta )?millimetrat[oa]\b") else None
        if re.search(r"\b(?:a righe|rigat[oa])\b", t):
            return f("righe") if _solo(t, r"\b(?:a righe|rigat[oa])\b") else None
        if re.search(r"\b(?:a puntini|puntinat[oa]|dot grid|bullet journal)\b", t):
            return f("puntini") if _solo(t, r"\b(?:a puntini|puntinat[oa]|dot grid|bullet journal)\b") else None
    if (m := re.search(r"\bpentagramm\w+\b", t)) and (foglio or stampa):
        return f("pentagramma") if _solo(t, r"\bpentagramm\w+\b", r"\b(?:di |da |per )?musica\b") else None
    # settimana, orario, tabelle
    if m := re.search(r"\b(?:planning|planner|agenda|programma|pianificatore) settimanale\b|\bplanning della settimana\b", t):
        return f("settimana") if stampa and ":" not in t and _solo(t, re.escape(m[0])) else None
    if (m := re.search(r"\borario (?:scolastico|delle lezioni|di scuola|della scuola)\b", t)) and ":" not in t and (stampa or "vuoto" in t):
        ore = re.search(r"\b(\d|cinque|sei|sette|otto) ore\b", t)
        sabato = not re.search(r"\b(?:senza (?:il )?sabato|fino al venerdi|(?:dal |da )?lunedi (?:al|a) venerdi|settimana corta)\b", t)
        return f("orario", ore=min(9, max(4, _num(ore[1]) if ore else 6)), sabato=sabato) if _solo(t, re.escape(m[0]), _ORE, r"\b(?:senza (?:il )?sabato|fino al venerdi|(?:dal |da )?lunedi (?:al|a) (?:venerdi|sabato)|settimana corta)\b") else None
    if stampa or foglio:
        for quale, r in (("turni", r"\b(?:tabella|foglio|griglia|schema) (?:dei |di |per i )?turni(?: di lavoro| settimanali)?\b"), ("pulizie", r"\b(?:tabella|foglio|griglia|schema|turni) (?:delle |per le |di )?pulizie(?: di casa)?(?: settimanali)?\b"),
                         ("presenze", r"\b(?:foglio|registro|tabella) (?:delle |di |per le )?presenze?\b"), ("firme", r"\b(?:foglio|raccolta|modulo) (?:delle |di |per le |per la raccolta )?firme?\b"),
                         ("spese", r"\b(?:registro|foglio|tabella) (?:delle |di |per le )?spese(?: mensili| del mese)?\b"), ("allenamento", r"\b(?:scheda|tabella) (?:di |dell |per l )?(?:allenamento|palestra)\b")):
            if m := re.search(r, testa):
                resto = t.replace(m[0], " ", 1)
                nomi = _elenco(testo) if re.search(r":|\bcon\b", resto) else []
                if nomi and (len(nomi) > 30 or any(len(n) > 40 or len(n.split()) > 5 for n in nomi)):
                    return None
                titolo = ""
                if quale == "firme" and (q := re.search(r"(?i)\bfirm[ae]\s+(?:da stampare\s+)?(?:per|della|del|dell['’])\s+(.{4,90}?)(?:,?\s+(?:da stampare|in pdf))?[.!]?$", " ".join(testo.split()))):
                    q = re.sub(r"(?i)^(?:il|lo|la|i|gli|le|l['’])\s?", "", q[1]) or q[1]
                    return f("firme", titolo=q[:1].upper() + q[1:], nomi=[])
                if not nomi and not _solo(resto):
                    return None
                if nomi and ":" not in testo and not _solo(re.split(r"\bcon\b", resto)[0]):
                    return None
                return f(quale, nomi=[n[:1].upper() + n[1:] for n in nomi], titolo=titolo)
    # liste con le caselle
    if (m := re.search(r"\b(?:lista della spesa|lista delle cose da fare|cose da fare|to do list|todo list|checklist|check list|lista (?:per la|della) valigia|lista)\b", testa)) and stampa and not re.search(r"\b(?:nozze|prezz\w+|numerata)\b", t):
        voci = _elenco(testo)
        giro = re.sub(re.escape(m[0]), " ", re.split(r"\bcon\b", testa)[0] if ":" not in t else testa)
        tema = re.sub(r"\b(?:da stampare|stampabile|in pdf|fammi|una?|stampami|crea(?:mi)?|prepara(?:mi)?|mi serve|vorrei|voglio|con le caselle|da spuntare)\b", " ", giro)
        tema = " ".join(tema.split())
        if len(voci) == 1 or len(voci) > 88 or len(tema.split()) > 7 or not voci and tema or any(len(v) > 90 or re.search(r"[.!?]\s", v) for v in voci) or re.search(r"\b(?:\w+) (?:cose|voci|oggetti|idee)\b", tema):
            return None
        nome = {"lista": "", "checklist": "", "check list": ""}.get(m[0], m[0])
        orig = re.search(r"(?i)\b(?:per|del|della|dei|delle)\s+[^:]{2,40}$", re.sub(r"(?i)\s*(?:da stampare|in pdf|stampabile)\s*", " ", testo.split(":")[0]).strip()) if tema else None
        titolo = (nome.capitalize() + (" " + orig[0] if orig else "")).strip() if nome else ("Lista " + orig[0] if orig else "Cose da fare")
        return f("lista", voci=voci, titolo=titolo)
    if m := re.search(r"(?i)\bricevuta\b.{0,30}?\b(?:di|per|da)\s+(?:€\s?)?(\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d{1,6}(?:[.,]\d{1,2})?)(?![\d.,]*\d)\s?(?:€|euro\b)?(.*)$", " ".join(testo.split())):
        if not re.search(rf"\b{S._FAI}\b", t) and not stampa or re.search(r"\b(?:fiscale|fattura|iva|ritenuta|prestazione occasionale|scontrino|ritorno|raccomandata)\b", t):
            return None
        coda = re.sub(r"(?i)(?:,?\s*(?:da stampare|in pdf|per favore|grazie))+[.!]?$", "", m[2]).strip(" .,")
        euro = S._numero(m[1])
        q = re.fullmatch(r"(?i)(?:,? ?(?:ricevut[ia]|pagat[ia]|incassat[ia]|avut[ia]))?\s*(?:da(?:l|lla)?\s+(?P<da>.{2,50}?))?(?:,?\s*per\s+(?P<per>.{2,80}))?", coda) if coda else None
        if coda and not q or not euro or euro > 999_999:
            return None
        return f("ricevuta", euro=euro, da=(q and q["da"] or "").strip(), per=(q and q["per"] or "").strip())
    # giochi
    if (m := re.search(r"\b(?:tabellone|torneo)\b", testa)) and (stampa or "tabellone" in testa):
        nomi = _elenco(testo) if ":" in testo else []
        n = re.search(r"\b(\d{1,2}|quattro|otto|sedici) (?:squadre|giocatori|persone|partecipanti|coppie|concorrenti)\b", t)
        quante = _num(n[1]) if n else len(nomi)
        if quante not in (4, 8, 16) or len(nomi) > quante or re.search(r"\bgiron[ei]\b", t) or not _solo(testa, r"\b(?:tabellone|torneo|eliminazione diretta|calcetto|calcio|tennis|ping pong|padel|briscola|carte|scacchi|burraco|biliardino|fifa)\b", re.escape(n[0]) if n else "$^"):
            return None
        return f("torneo", quante=quante, nomi=nomi)
    if re.search(r"\bsegnapunti\b", testa) and (stampa or foglio):
        nomi = _elenco(testo)
        if len(nomi) > 8 or not nomi and not _solo(testa, r"\bsegnapunti\b", r"\b(?:burraco|scala 40|scala quaranta|briscola|carte|scopa|tennis|ping pong|bowling|pinnacola|ramino|freccette|uno)\b", r"\b(?:quattro|due|tre|cinque|sei|\d) giocatori\b"):
            return None
        return f("segnapunti", nomi=nomi)
    if re.search(r"\blabirint[oi]\b", t) and (stampa or re.search(rf"\b{S._FAI}\b", t)):
        livello = "facile" if re.search(r"\bfacil\w+|\bpiccol\w+|\b[3-6] anni|\bbimb\w+|\bbambin\w+", t) else "difficile" if re.search(r"\bdifficil\w+|\bcomplicat\w+|\bgrande\b", t) else "medio"
        return f("labirinto", livello=livello) if _solo(t, r"\blabirint[oi]\b", r"\b(?:facil\w+|difficil\w+|medi[oa]|complicat\w+|grande|piccol\w+|con (?:la )?soluzione)\b", r"\b(?:di )?\d{1,2} anni\b") else None
    if stampa and ":" not in t:
        for quale, r in (("tris", r"\b(?:griglie? (?:del |di |per il )?)?tris\b"), ("battaglia", r"\b(?:un |una |le |due )?(?:griglie? (?:della |di |per la |per giocare a )?)?battaglia navale\b"), ("domino", r"\b(?:tessere (?:del |di )?)?domino\b"), ("righello", r"\brighello\b(?: (?:di|da) \d{1,2} ?(?:cm|centimetri))?")):
            if re.search(r, t):
                return f(quale) if _solo(t, r, r"\b(?:tessere|gioco|griglie|griglia)\b") else None
    # scuola
    if (q := re.findall(r"\b(addizion[ei]|somme|sottrazion[ei]|moltiplicazion[ei]|division[ei])\b", t)) and (stampa or foglio or re.search(r"\b(?:scheda|schede)\b", t)) and ":" not in t:
        tipi = list(dict.fromkeys({"add": "addizioni", "som": "addizioni", "sot": "sottrazioni", "mol": "moltiplicazioni", "div": "divisioni"}[x[:3]] for x in q))
        n = re.search(r"\b(\d{1,3}|dieci|quindici|venti|trenta|quaranta|cinquanta) (?:\w+ )?(?:esercizi|operazioni|conti|calcoli|addizion\w+|sottrazion\w+|moltiplicazion\w+|division\w+|somme)\b", t)
        cifre = re.search(r"\b(?:a |di |con |da )(una|due|tre|1|2|3) cifr[ae]\b", t)
        mass = re.search(r"\b(?:entro|fino a|fino al|entro il) (?:il )?(\d{2,4})\b", t)
        classe = re.search(r"\b(prima|seconda|terza|quarta|quinta)(?: elementare| primaria)?\b", t)
        massimo = int(mass[1]) if mass else {"prima": 20, "seconda": 100, "terza": 1000, "quarta": 1000, "quinta": 1000}.get(classe[1] if classe else "", 0)
        quanti = _num(n[1]) if n else 20
        if not 1 <= quanti <= 120 or not _solo(t, re.escape(n[0]) if n else "$^", r"\b(?:addizion\w+|somme|sottrazion\w+|moltiplicazion\w+|division\w+|esercizi|operazioni|conti|calcoli|scheda|schede|matematica)\b", re.escape(cifre[0]) if cifre else "$^", re.escape(mass[0]) if mass else "$^",
                                               r"\b(?:per la |di |della )?(?:prima|seconda|terza|quarta|quinta)(?: elementare| primaria)?\b", r"\b(?:con|e) (?:le )?(?:soluzioni|risultati|risposte)\b|\bcon (?:le )?soluzion\w+\b", r"\b(?:in riga|facili|semplici|classe|elementari|primaria)\b"):
            return None
        return f("esercizi", tipi=tipi, quanti=quanti, cifre=_num(cifre[1]) if cifre else 0, massimo=massimo)
    if (m := re.search(r"\b(?:tutte le |le )?tabelline\b|\btabellina del (\d{1,2}|due|tre|quattro|cinque|sei|sette|otto|nove|dieci)\b", t)) and stampa and ":" not in t:
        return f("tabelline", una=_num(m[1]) if m[1] else 0) if _solo(t, re.escape(m[0]), r"\b(?:tabella|tavola pitagorica)\b") else None
    if m := re.search(r"(?i)\b(?:pregrafismo|ricalcare|tratteggiat[oa]|da ripassare)\b", t):
        q = re.search(r"(?i)\b(?:letter[ae]|parola|nome|scritta|numero)\s+[«\"“]?([^\s«»\"“”.,:]{1,18})[»\"”]?(?=[\s.!,]|$)", testo)
        if not q or not _solo(t, r"\b(?:pregrafismo|ricalcare|tratteggiat[oa]|da ripassare|scheda|con|letter[ae]|parola|nome|scritta|numero)\b", rf"\b{re.escape(S._piano(q[1]))}\b"):
            return None
        return f("ricalca", testo=q[1] if len(q[1]) > 1 else q[1].upper())
    if (m := re.search(r"\bcalendario\b(?: (?:del|dell anno|anno|annuale))* ?((?:19|20)\d\d)?\b", t)) and re.search(r"\b(?:in |su |tutto in )?(?:un|una|1|sol[oa]|unic[oa]) (?:sol[oa] )?(?:pagina|foglio)\b|\bannuale\b", t):
        return f("anno", anno=int(m[1]) if m[1] else date.today().year) if _solo(t, re.escape(m[0]), r"\b(?:su|sol[oa]|unic[oa]|1|annuale|tutto|con le feste|con i giorni festivi)\b") else None
    if m := re.search(r"\b(?:bigliettin\w+|biglietti|cartellini|etichette|numeri|numerini)\b.{0,25}\b(?:da|dall) ?(?:l )?(\d{1,3}) (?:a|al|fino a) (\d{1,3})\b", t):
        a, b = int(m[1]), int(m[2])
        if stampa + bool(re.search(r"\britaglia\w+|\bestra\w+|\blotteria\b", t)) and 2 <= b - a + 1 <= 200 and _solo(t, re.escape(m[0]), r"\b(?:estrarre|lotteria|sorteggio|estrazione)\b"):
            return f("numeri", da=a, a=b)
    return None


def _disegna(c: dict) -> tuple[S.Fogli, str, str]:
    """(pagine, nome del file, frase)."""
    q, uno = c["quale"], S._uno
    nomi = [S._leggibile(n)[:40] for n in c.get("nomi") or []]
    if q == "righe":
        return uno(_righe(c)), "Foglio a righe", "Ecco il foglio a righe, 8 millimetri l'una, col margine. Stampane quanti ne vuoi."
    if q == "quadretti":
        return (uno(_quadretti(c)), "Carta millimetrata", "Ecco la carta millimetrata, col segno più forte ogni centimetro. Stampala «a dimensione reale» (100%), se no i millimetri non tornano.") if c["mm"] == 1 else (
            uno(_quadretti(c)), "Foglio a quadretti", f"Ecco il foglio a quadretti da {str(c['mm']) + ' millimetri' if c['mm'] != 10 else 'un centimetro'}. Per la misura esatta stampalo «a dimensione reale» (100%).")
    if q == "puntini":
        return uno(_puntini(c)), "Foglio a puntini", "Ecco il foglio a puntini, uno ogni 5 millimetri."
    if q == "pentagramma":
        return uno(_pentagramma(c)), "Pentagrammi", "Ecco il foglio pentagrammato: dodici righi, con lo spazio per il testo."
    if q == "settimana":
        return uno(_settimana(c)), "Planning settimanale", "Ecco il planning: i sette giorni con le righe per scrivere, e un riquadro per le note."
    if q == "orario":
        g = GIORNI[:6 if c["sabato"] else 5]
        return uno(_tabella("Orario scolastico", ["Ora", *g], [f"{k}ª ora" for k in range(1, c["ore"] + 1)], c["ore"], .12)), "Orario scolastico", f"Ecco l'orario da riempire: {c['ore']} ore, da lunedì a {g[-1].lower()}."
    if q in ("turni", "pulizie"):
        teste = ["Nome" if q == "turni" else "Cosa", *GIORNI]
        return uno(_tabella("Turni della settimana" if q == "turni" else "Pulizie di casa", teste, nomi, max(10, len(nomi)), .2)), "Turni" if q == "turni" else "Pulizie", \
            f"Ecco la tabella dei {'turni' if q == 'turni' else 'giorni per le pulizie'}, da lunedì a domenica{', con ' + str(len(nomi)) + ' righe già scritte' if nomi else ''}."
    if q == "presenze":
        return uno(_tabella("Foglio presenze   mese: ______________", ["Nome", *map(str, range(1, 32))], nomi, max(16, len(nomi)), .2)), "Foglio presenze", "Ecco il foglio presenze di un mese: una riga per persona e una casella per ogni giorno" + (f", coi {len(nomi)} nomi già scritti." if nomi else ".")
    if q == "firme":
        t = S._leggibile(c.get("titolo"))[:90]
        return uno(_tabella(t or "Foglio firme", ["Nome e cognome", "Contatto", "Firma"], nomi, max(16, len(nomi)), .36)), "Foglio firme", "Ecco il foglio firme, con sedici righe: nome, contatto e firma."
    if q == "spese":
        return uno(_tabella("Spese   mese: ______________", ["Che cosa", "Data", "Categoria", "Pagato con", "Importo €"], [], 16, .36)), "Registro spese", "Ecco il registro delle spese di un mese, con sedici righe."
    if q == "allenamento":
        return uno(_tabella("Scheda di allenamento", ["Esercizio", "Serie", "Ripetizioni", "Peso", "Recupero", "Note"], nomi, max(12, len(nomi)), .3)), "Scheda allenamento", "Ecco la scheda da riempire: esercizio, serie, ripetizioni, peso, recupero e note."
    if q == "lista":
        return _lista(c), S._leggibile(c["titolo"])[:60] or "Lista", (f"Ecco la lista con le caselle da spuntare: {len(c['voci'])} voci, e le righe libere per aggiungerne altre." if c["voci"] else "Ecco la lista vuota, con le caselle da spuntare.")
    if q == "ricevuta":
        c = {**c, "da": S._leggibile(c["da"]), "per": S._leggibile(c["per"])}
        return uno(_ricevuta(c)), "Ricevuta", "Ecco la ricevuta, in due copie da tagliare a metà: numero, data, modo di pagamento e firma si mettono a penna. È una ricevuta tra privati: se hai la partita IVA serve la fattura o lo scontrino. Sopra 77,47 euro di solito va anche la marca da bollo da 2 euro."
    if q == "torneo":
        return uno(_torneo(c)), "Tabellone", f"Ecco il tabellone a eliminazione diretta per {c['quante']}" + (", coi nomi nell'ordine in cui me li hai dati: si incontrano il primo col secondo, il terzo col quarto e così via." if nomi else ": scrivi i nomi a sinistra e vai avanti verso destra.")
    if q == "segnapunti":
        g = nomi or ["", "", "", ""]
        return uno(_tabella("Segnapunti", ["Mano", *g], [str(k) for k in range(1, 19)] + ["Totale"], 19, .12)), "Segnapunti", f"Ecco il segnapunti: diciotto mani e il totale, {'coi nomi già scritti' if nomi else 'per quattro giocatori'}."
    if q == "labirinto":
        return _labirinti(c), "Labirinto", f"Ecco il labirinto, livello {c['livello']}: la strada è una sola, e sta nella seconda pagina."
    if q == "tris":
        return uno(_tris(c)), "Tris", "Ecco sei griglie del tris in un foglio."
    if q == "battaglia":
        return uno(_battaglia(c)), "Battaglia navale", "Ecco la battaglia navale: un foglio a testa, sopra le tue navi e sotto i colpi che spari."
    if q == "domino":
        return _domino(c), "Domino", "Ecco le 28 tessere del domino, da stampare su cartoncino e ritagliare."
    if q == "righello":
        return uno(_righello(c)), "Righello", "Ecco tre righelli da 25 centimetri. Stampa «a dimensione reale» (100%, senza adattare alla pagina) e controlla un centimetro con qualcosa di noto: una carta di credito è larga 8,56 cm."
    if q == "esercizi":
        n = len(esercizi(c["tipi"], c["quanti"], c["cifre"], c["massimo"], random.Random(1)))
        c = {**c, "quanti": n}
        return _esercizi(c), "Esercizi", f"Ecco {n} {' e '.join(c['tipi'])}, tutte diverse. Le soluzioni sono {'nell’ultima pagina' if n <= 30 else 'nelle ultime pagine'}, calcolate una per una."
    if q == "tabelline":
        c = {**c, "quale": c.get("una")}
        return uno(_tabelline(c)), "Tabelline", "Ecco la tabellina, in grande." if c.get("una") else "Ecco le tabelline fino al 10 in una pagina: si incrociano riga e colonna."
    if q == "ricalca":
        return uno(_ricalca(c)), "Da ricalcare", f"Ecco il foglio per ricalcare «{S._leggibile(c['testo'])}»: due righe da ripassare e una da fare da soli, a ripetizione."
    if q == "anno":
        return uno(_anno(c)), f"Calendario {c['anno']}", f"Ecco il {c['anno']} in una pagina, con domeniche e feste in rosso."
    if q == "numeri":
        testi = [str(n) for n in range(c["da"], c["a"] + 1)]
        fogli, _per = S.fogli_etichette(testi, 1, 40)
        return fogli, f"Numeri da {c['da']} a {c['a']}", f"Ecco i numeri da {c['da']} a {c['a']}, da ritagliare lungo le linee leggere."
    from . import cartoncini
    if altro := cartoncini.disegna(c):
        return altro
    raise ValueError("che foglio?")


def fatto(c: dict) -> tuple[list[tuple[str, str, bytes]], str]:
    fogli, nome, detto = _disegna(c)
    nome = re.sub(r'[\\/:*?"<>|]', " ", nome)
    return [(nome + ".png", "image/png", S.in_png(fogli.prima)), (nome + ".pdf", "application/pdf", S.in_pdf(fogli))], detto.replace("’", "'")
