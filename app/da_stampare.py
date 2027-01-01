"""Grafici, sudoku, cruciverba, parole nascoste ed etichette: li disegna il programma (31/12/2026).

Chiesti all'AI gratuita uscivano rotti: il grafico «non so farlo», il sudoku con la soluzione sbagliata, il cruciverba con parole che non si incrociano, le etichette in un Excel.
Qui le caselle, i numeri e gli incroci li fa il programma e tornano sempre; all'AI si chiedono solo le parole e le definizioni. Un foglio e' un A4: la prima pagina si vede in chat, il PDF si stampa."""
from __future__ import annotations

import calendar
import io
import math
import random
import re
import unicodedata
from datetime import date, timedelta
from pathlib import Path

from . import maniere

LARGO, ALTO, BORDO = 1654, 2339, 110   # un A4 a 200 punti per pollice
NERO, GRIGIO, CHIARO = (28, 30, 38), (112, 118, 130), (226, 229, 235)
TINTE = ((74, 108, 247), (242, 140, 40), (38, 166, 134), (222, 82, 105), (142, 92, 214), (60, 160, 214), (196, 160, 32), (120, 130, 146))
_FONT = Path(__file__).resolve().parent.parent / "static" / "font" / "inter-latin.woff2"
_pronti: dict = {}


def _font(alto: int, peso: int = 400):
    from PIL import ImageFont
    if (alto, peso) not in _pronti:
        if len(_pronti) > 60:
            _pronti.clear()
        f = ImageFont.truetype(str(_FONT), max(8, alto))
        f.set_variation_by_axes([peso])
        _pronti[alto, peso] = f
    return _pronti[alto, peso]


def _leggibile(t) -> str:
    """Il carattere ha le lettere latine: il resto (emoji, altri alfabeti) uscirebbe a quadretti."""
    return " ".join("".join(c for c in unicodedata.normalize("NFC", str(t or "")) if c == "\n" or 32 <= ord(c) < 0x180 or c in "€–—’‘“”…").split())


def _a_capo(d, testo: str, font, largo: float) -> list[str]:
    righe, riga = [], ""
    for p in testo.split():
        while d.textlength(p, font=font) > largo and len(p) > 1:   # una parola piu' larga dello spazio si spezza
            n = next(i for i in range(len(p), 0, -1) if i == 1 or d.textlength(p[:i], font=font) <= largo)
            righe += [riga] if riga else []
            riga, p = "", p[n:] if righe.append(p[:n]) is None else ""
        prova = f"{riga} {p}".strip()
        if riga and d.textlength(prova, font=font) > largo:
            righe.append(riga)
            riga = p
        else:
            riga = prova
    return righe + ([riga] if riga else [])


def _foglio():
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (LARGO, ALTO), "white")
    return im, ImageDraw.Draw(im)


class Fogli(list):
    """Le pagine, gia' chiuse in PDF una per una: dodici aperte insieme sono 140 MB, e il server ne ha pochi. In `prima` la prima, da mostrare."""

    def append(self, im) -> None:
        if not self:
            self.prima = im
        fuori = io.BytesIO()
        im.save(fuori, "PDF", resolution=200, quality=90)
        super().append(fuori.getvalue())


def in_pdf(fogli: Fogli) -> bytes:
    if len(fogli) == 1:
        return fogli[0]
    from pypdf import PdfReader, PdfWriter
    tutto, fuori = PdfWriter(), io.BytesIO()
    for f in fogli:
        tutto.append(PdfReader(io.BytesIO(f)))
    tutto.write(fuori)
    return fuori.getvalue()


def _uno(im) -> Fogli:
    fogli = Fogli()
    fogli.append(im)
    return fogli


def in_png(im, largo: int = 1000) -> bytes:
    fuori, piccola = io.BytesIO(), im.copy()
    piccola.thumbnail((largo, largo * 2))
    piccola.save(fuori, "PNG", optimize=True)
    return fuori.getvalue()


def _centro(d, x: float, y: float, t: str, font, tinta=NERO) -> None:
    d.text((x, y), t, font=font, fill=tinta, anchor="mm")


# ------------------------------------------------------------------ i grafici

def _numero(v) -> float | None:
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v) if math.isfinite(v) else None
    t = re.sub(r"[^\d.,-]", "", str(v or ""))
    if re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+(?:,\d+)?", t):
        t = t.replace(".", "")
    try:
        return float(t.replace(",", ".")) if t.count(",") + t.count(".") <= 1 else None
    except ValueError:
        return None


def scritto(n: float, unita: str = "") -> str:
    """1370 → «1.370 €»."""
    t = f"{n:,.2f}" if abs(n - round(n)) > 0.004 else f"{n:,.0f}"
    t = t.replace(",", " ").replace(".", ",").replace(" ", ".")
    return f"{t} {unita}".strip() if unita != "%" else t + "%"


def _bel_passo(massimo: float) -> float:
    base = 10 ** math.floor(math.log10(massimo / 4)) if massimo > 0 else 1
    return next(base * k for k in (1, 2, 2.5, 5, 10) if base * k * 5 >= massimo)


def grafico(voci: list, tipo: str = "barre", titolo: str = "", unita: str = "") -> bytes:
    """Un PNG. voci: [(nome, numero)]. ValueError se coi numeri dati quel grafico non si puo' fare."""
    from PIL import Image, ImageDraw
    dati = [(_leggibile(n)[:60] or "–", x) for n, v in list(voci or [])[:40] if (x := _numero(v)) is not None]
    tipo = {"torta": "torta", "ciambella": "torta", "linee": "linee", "linea": "linee", "andamento": "linee"}.get(str(tipo or "").lower(), "barre")
    if len(dati) < 2:
        raise ValueError("per un grafico servono almeno due voci col loro numero.")
    if tipo == "torta" and (min(x for _n, x in dati) < 0 or not sum(x for _n, x in dati)):
        raise ValueError("una torta si fa solo coi numeri sopra lo zero: usa le barre.")
    unita, L, A = _leggibile(unita)[:12], 1400, 900
    if tipo == "barre":
        A = max(500, 190 + 78 * len(dati))
    im = Image.new("RGB", (L, A), "white")
    d = ImageDraw.Draw(im)
    alto = 60
    if titolo := _leggibile(titolo)[:120]:
        for r in _a_capo(d, titolo, _font(44, 700), L - 140)[:2]:
            d.text((70, alto), r, font=_font(44, 700), fill=NERO)
            alto += 56
        alto += 24
    if tipo == "torta":
        totale, dati = sum(x for _n, x in dati), [v for v in dati if v[1]]
        if len(dati) > 8:   # oltre, le fette non si distinguono: le piu' piccole insieme
            dati.sort(key=lambda v: -v[1])
            dati = dati[:7] + [("Altro", sum(x for _n, x in dati[7:]))]
        lato = A - alto - 70
        grande = Image.new("RGB", (lato * 2, lato * 2), "white")   # al doppio e poi ridotta: i bordi vengono lisci
        g, da = ImageDraw.Draw(grande), -90.0
        for i, (_n, x) in enumerate(dati):
            a = da + 360 * x / totale
            g.pieslice((0, 0, lato * 2 - 1, lato * 2 - 1), da, a, fill=TINTE[i % 8], outline="white", width=6 if len(dati) > 1 else 0)
            da = a
        g.ellipse((lato * 0.56, lato * 0.56, lato * 1.44, lato * 1.44), fill="white")
        im.paste(grande.resize((lato, lato), Image.LANCZOS), (70, alto))
        _centro(d, 70 + lato / 2, alto + lato / 2 - 18, scritto(totale, unita), _font(38, 700))
        _centro(d, 70 + lato / 2, alto + lato / 2 + 26, "in tutto", _font(24), GRIGIO)
        x0, passo = 70 + lato + 70, min(84, lato / len(dati))
        y = alto + (lato - passo * len(dati)) / 2
        for i, (n, x) in enumerate(dati):
            d.rounded_rectangle((x0, y + passo / 2 - 13, x0 + 26, y + passo / 2 + 13), 7, fill=TINTE[i % 8])
            quota = f"{100 * x / totale:.1f}".replace(".", ",").removesuffix(",0") + "%"
            d.text((x0 + 44, y + passo / 2 - 4), (_a_capo(d, n, _font(28, 600), L - x0 - 110) or ["–"])[0], font=_font(28, 600), fill=NERO, anchor="lb")
            d.text((x0 + 44, y + passo / 2 + 2), f"{scritto(x, unita)} · {quota}", font=_font(23), fill=GRIGIO, anchor="lt")
            y += passo
    elif tipo == "barre":
        nomi = min(420, max(d.textlength(n, font=_font(28, 600)) for n, _x in dati) + 10)
        basso, sopra = min(0, *(x for _n, x in dati)), max(0, *(x for _n, x in dati))
        valori = max(d.textlength(scritto(x, unita), font=_font(27, 600)) for _n, x in dati) + 30
        x0, spazio = 70 + nomi + 24, L - 140 - nomi - 24 - valori - (valori if basso < 0 else 0)
        zero = x0 + (valori if basso < 0 else 0) + spazio * -basso / ((sopra - basso) or 1)
        for i, (n, x) in enumerate(dati):
            y = alto + 10 + i * 78
            d.text((70, y + 26), (_a_capo(d, n, _font(28, 600), nomi) or ["–"])[0], font=_font(28, 600), fill=NERO, anchor="lm")
            fine = zero + spazio * x / ((sopra - basso) or 1)
            d.rounded_rectangle((min(zero, fine), y, max(zero, fine, min(zero, fine) + 6), y + 52), 10, fill=TINTE[0] if x >= 0 else TINTE[3])
            d.text((fine + (14 if x >= 0 else -14), y + 26), scritto(x, unita), font=_font(27, 600), fill=NERO, anchor="lm" if x >= 0 else "rm")
    else:
        sopra, basso = max(0, *(x for _n, x in dati)), min(0, *(x for _n, x in dati))
        passo = _bel_passo((sopra - basso) or 1)
        su, giu = math.ceil(sopra / passo) or 1, math.floor(basso / passo)
        sinistra = 70 + max(d.textlength(scritto(passo * k, unita), font=_font(23)) for k in range(giu, su + 1)) + 22
        fondo, tetto = A - 110, alto + 40
        dove = lambda x: fondo - (fondo - tetto) * (x / passo - giu) / (su - giu)   # noqa: E731
        for k in range(giu, su + 1):
            d.line((sinistra, dove(passo * k), L - 70, dove(passo * k)), fill=GRIGIO if k == 0 else CHIARO, width=2)
            d.text((sinistra - 18, dove(passo * k)), scritto(passo * k, unita), font=_font(23), fill=GRIGIO, anchor="rm")
        larga = (L - 130 - sinistra) / (len(dati) - 1)
        punti = [(sinistra + 30 + i * larga, dove(x)) for i, (_n, x) in enumerate(dati)]
        d.line(punti, fill=TINTE[0], width=6, joint="curve")
        ogni = max(1, math.ceil(max(d.textlength(n[:14], font=_font(23)) + 18 for n, _x in dati) / larga))
        for i, ((n, x), (px, py)) in enumerate(zip(dati, punti)):
            d.ellipse((px - 9, py - 9, px + 9, py + 9), fill=TINTE[0], outline="white", width=3)
            if i % ogni == 0:
                _centro(d, px, fondo + 34, n[:14], _font(23), GRIGIO)
            if len(dati) <= 13 and ogni == 1:
                d.text((px, py - 18), scritto(x), font=_font(23, 600), fill=NERO, anchor="mb")
    fuori = io.BytesIO()
    im.save(fuori, "PNG", optimize=True)
    return fuori.getvalue()


# ------------------------------------------------------------------ caselle collegate e fasi nel tempo

def schema(voci: list, tipo: str = "albero", titolo: str = "") -> bytes:
    """Un PNG. ValueError, con quello che manca, se non si puo' disegnare."""
    voci = [v for v in list(voci or [])[:60] if isinstance(v, dict) and _leggibile(v.get("nome"))] if isinstance(voci, list) else []
    if len(voci) < 2:
        raise ValueError("servono almeno due voci, ognuna col suo «nome».")
    return _gantt(voci, _leggibile(titolo)[:90]) if str(tipo).lower() == "gantt" else _albero(voci, _leggibile(titolo)[:90])


def _albero(voci: list[dict], titolo: str) -> bytes:
    from PIL import Image, ImageDraw
    nomi = [_leggibile(v["nome"])[:80] for v in voci]
    primo: dict[str, int] = {}
    for i, n in enumerate(nomi):
        primo.setdefault(n.casefold(), i)
    padre = [primo.get(_leggibile(v.get("sotto")).casefold(), -1) for v in voci]
    for i in range(len(voci)):   # chi dipende da se stesso, anche alla lontana, torna in cima
        visti, p = {i}, padre[i]
        while p >= 0:
            if p in visti:
                padre[i] = -1
                break
            visti.add(p)
            p = padre[p]
    figli: dict[int, list[int]] = {}
    for i, p in enumerate(padre):
        figli.setdefault(p, []).append(i)
    posto, livello, prossimo = {}, {}, 0.0
    fila = [(i, 0, False) for i in reversed(figli.get(-1, []))]
    while fila:
        i, liv, dopo = fila.pop()
        livello[i] = liv
        if dopo:
            posto[i] = (posto[figli[i][0]] + posto[figli[i][-1]]) / 2
        elif i in figli:
            fila += [(i, liv, True), *((f, liv + 1, False) for f in reversed(figli[i]))]
        else:
            posto[i], prossimo = prossimo, prossimo + 1
    giu, W, H = prossimo <= 6, 270, 104   # dall'alto in basso finche' ci sta; se no da sinistra a destra
    passo, salto = (W + 34, H + 90) if giu else (H + 22, W + 110)
    alto = 130 if titolo else 50
    punto = {i: (60 + posto[i] * passo, alto + livello[i] * salto) if giu else (60 + livello[i] * salto, alto + posto[i] * passo) for i in posto}
    im = Image.new("RGB", (int(max(max(x for x, _y in punto.values()) + W + 60, 700)), int(max(y for _x, y in punto.values()) + H + 50)), "white")
    d = ImageDraw.Draw(im)
    if titolo:
        d.text((60, 62), (_a_capo(d, titolo, _font(42, 700), im.width - 120) or [""])[0], font=_font(42, 700), fill=NERO, anchor="lm")
    for i, p in enumerate(padre):
        if p < 0:
            continue
        (x, y), (px, py) = punto[i], punto[p]
        if giu:
            m = py + H + 45
            punti = [(px + W / 2, py + H), (px + W / 2, m), (x + W / 2, m), (x + W / 2, y)]
        else:
            m = px + W + 55
            punti = [(px + W, py + H / 2), (m, py + H / 2), (m, y + H / 2), (x, y + H / 2)]
        for (ax, ay), (bx, by) in zip(punti, punti[1:]):
            d.rectangle((int(min(ax, bx)) - 2, int(min(ay, by)) - 2, int(max(ax, bx)) + 1, int(max(ay, by)) + 1), fill=(170, 176, 190))
    for i, (x, y) in punto.items():
        tinta = TINTE[livello[i] % 7]
        d.rounded_rectangle((x, y, x + W, y + H), 18, fill="white", outline=tinta, width=5)
        nota = _leggibile(voci[i].get("nota"))[:60]
        spazio = 1 if nota else 3
        for alto_n in range(30, 14, -2):
            righe = _a_capo(d, nomi[i], _font(alto_n, 600), W - 28)
            if len(righe) <= spazio and " ".join(righe).split() == nomi[i].split():
                break
        righe = righe[:spazio]
        for k, r in enumerate(righe):
            _centro(d, x + W / 2, y + H / 2 + (k - (len(righe) - 1) / 2) * alto_n * 1.2 - (16 if nota else 0), r, _font(alto_n, 600))
        if nota:
            _centro(d, x + W / 2, y + H / 2 + 24, (_a_capo(d, nota, _font(21), W - 24) or [""])[0], _font(21), GRIGIO)
    fuori = io.BytesIO()
    im.save(fuori, "PNG", optimize=True)
    return fuori.getvalue()


def _gantt(voci: list[dict], titolo: str) -> bytes:
    from PIL import Image, ImageDraw
    fasi = []
    for v in voci:
        try:
            a = date.fromisoformat(str(v.get("inizio") or "")[:10])
            b = date.fromisoformat(str(v.get("fine") or v.get("inizio"))[:10])
        except ValueError:
            raise ValueError(f"per «{_leggibile(v['nome'])[:40]}» servono «inizio» e «fine» scritti AAAA-MM-GG. Se l'utente non ha detto le date, chiedigliele.") from None
        fasi.append((_leggibile(v["nome"])[:60], *sorted((a, b))))
    da, al = min(a for _n, a, _b in fasi), max(b for _n, _a, b in fasi)
    giorni = (al - da).days + 1
    if giorni > 3700:
        raise ValueError("le date vanno oltre i dieci anni: controllale.")
    alto = 190 if titolo else 120
    im = Image.new("RGB", (1500, alto + len(fasi) * 74 + 50), "white")
    d = ImageDraw.Draw(im)
    if titolo:
        d.text((60, 62), (_a_capo(d, titolo, _font(42, 700), 1380) or [""])[0], font=_font(42, 700), fill=NERO, anchor="lm")
    x0 = 60 + min(420, max(d.textlength(n, font=_font(26, 600)) for n, _a, _b in fasi) + 30)
    largo = 1500 - 60 - x0
    dove = lambda g: x0 + largo * (g - da).days / giorni   # noqa: E731
    ogni = 1 if giorni <= 12 else 7 if giorni <= 80 else 0
    tacche = [da + timedelta(k) for k in range(0, giorni, ogni)] if ogni else [date(a, m, 1) for a in range(da.year, al.year + 1) for m in range(1, 13) if da <= date(a, m, 1) <= al]
    while len(tacche) > 14:
        tacche = tacche[::2]
    for g in tacche:
        d.line((dove(g), alto - 20, dove(g), im.height - 40), fill=CHIARO, width=2)
        d.text((dove(g) + 4, alto - 44), f"{g.day} {_MESI[g.month - 1][:3]}" if ogni else f"{_MESI[g.month - 1][:3]} {g.year}", font=_font(21), fill=GRIGIO)
    for k, (n, a, b) in enumerate(fasi):
        y = alto + k * 74
        d.text((60, y + 26), (_a_capo(d, n, _font(26, 600), x0 - 80) or [""])[0], font=_font(26, 600), fill=NERO, anchor="lm")
        x1, x2 = dove(a), max(dove(b + timedelta(1)), dove(a) + 12)
        d.rounded_rectangle((x1, y, x2, y + 52), 12, fill=TINTE[k % 7])
        quando = f"{a.day} {_MESI[a.month - 1][:3]} – {b.day} {_MESI[b.month - 1][:3]}" if a != b else f"{a.day} {_MESI[a.month - 1][:3]}"
        lungo = d.textlength(quando, font=_font(21, 600))
        if x2 - x1 > lungo + 20:
            _centro(d, (x1 + x2) / 2, y + 26, quando, _font(21, 600), (255, 255, 255))
        else:
            fuori_a_destra = x2 + lungo + 20 < 1490
            d.text((x2 + 10 if fuori_a_destra else x1 - 10, y + 26), quando, font=_font(21, 600), fill=NERO, anchor="lm" if fuori_a_destra else "rm")
    fuori = io.BytesIO()
    im.save(fuori, "PNG", optimize=True)
    return fuori.getvalue()


# ------------------------------------------------------------------ il sudoku

def _quante_soluzioni(righe: list[list[int]], massimo: int = 2) -> int:
    r, c, q, vuote = [0] * 9, [0] * 9, [0] * 9, []
    for i in range(9):
        for j in range(9):
            if v := righe[i][j]:
                b = 1 << v
                r[i] |= b
                c[j] |= b
                q[i // 3 * 3 + j // 3] |= b
            else:
                vuote.append((i, j))

    def prova() -> int:
        if not vuote:
            return 1
        k, scelte = min(((k, 1022 & ~(r[i] | c[j] | q[i // 3 * 3 + j // 3])) for k, (i, j) in enumerate(vuote)), key=lambda x: bin(x[1]).count("1"))
        i, j = vuote.pop(k)
        trovate = 0
        while scelte and trovate < massimo:
            b = scelte & -scelte
            scelte ^= b
            for dove, n in ((r, i), (c, j), (q, i // 3 * 3 + j // 3)):
                dove[n] ^= b
            trovate += prova()
            for dove, n in ((r, i), (c, j), (q, i // 3 * 3 + j // 3)):
                dove[n] ^= b
        vuote.insert(k, (i, j))
        return trovate
    return prova()


def sudoku(quanti_numeri: int = 40, caso: random.Random | None = None) -> tuple[list, list]:
    """(schema, soluzione): lo schema ha una soluzione sola."""
    caso = caso or random.Random()
    ordine = lambda: [t * 3 + k for t in caso.sample(range(3), 3) for k in caso.sample(range(3), 3)]   # noqa: E731
    righe, colonne, cifre = ordine(), ordine(), caso.sample(range(1, 10), 9)
    pieno = [[cifre[(3 * (i % 3) + i // 3 + j) % 9] for j in colonne] for i in righe]
    schema, restano = [r[:] for r in pieno], 81
    for n in caso.sample(range(81), 81):
        if restano <= quanti_numeri:
            break
        i, j = divmod(n, 9)
        schema[i][j] = 0
        if _quante_soluzioni(schema) == 1:
            restano -= 1
        else:
            schema[i][j] = pieno[i][j]
    return schema, pieno


def _disegna_sudoku(d, x: int, y: int, lato: int, righe: list, dati: list | None = None) -> None:
    c = lato / 9
    for i in range(9):
        for j in range(9):
            if v := righe[i][j]:
                _centro(d, x + c * (j + 0.5), y + c * (i + 0.5), str(v), _font(int(c * 0.58), 600), NERO if dati is None or dati[i][j] else TINTE[0])
    for k in range(10):
        s = 7 if k % 3 == 0 else 2
        d.line((x + c * k, y, x + c * k, y + lato), fill=NERO, width=s)
        d.line((x, y + c * k, x + lato, y + c * k), fill=NERO, width=s)


def fogli_sudoku(quanti: int = 1, livello: str = "facile") -> list:
    numeri = {"facile": 40, "medio": 33, "difficile": 27}.get(livello, 40)
    fatti, fogli = [sudoku(numeri) for _ in range(max(1, min(8, quanti)))], Fogli()
    for n, (schema, _p) in enumerate(fatti, 1):
        im, d = _foglio()
        _centro(d, LARGO / 2, 230, f"Sudoku {livello}" + (f" · {n}" if len(fatti) > 1 else ""), _font(74, 700))
        _disegna_sudoku(d, 177, 420, 1300, schema)
        for i, r in enumerate(_a_capo(d, "Ogni riga, ogni colonna e ogni riquadro devono avere tutti i numeri da 1 a 9, una volta sola.", _font(36), 1200)):
            _centro(d, LARGO / 2, 1850 + i * 52, r, _font(36), GRIGIO)
        fogli.append(im)
    for da in range(0, len(fatti), 4):   # le soluzioni in fondo, piccole
        im, d = _foglio()
        _centro(d, LARGO / 2, 170, "Soluzioni" if len(fatti) > 1 else "Soluzione", _font(60, 700))
        for k, (schema, pieno) in enumerate(fatti[da:da + 4]):
            x, y = (130 + k % 2 * 740, 340 + k // 2 * 860) if len(fatti) > 1 else (377, 420)
            lato = 640 if len(fatti) > 1 else 900
            if len(fatti) > 1:
                d.text((x, y - 58), str(da + k + 1), font=_font(38, 600), fill=GRIGIO)
            _disegna_sudoku(d, x, y, lato, pieno, schema)
        fogli.append(im)
    return fogli


# ------------------------------------------------------------------ parole: cruciverba e parole nascoste

def lettere(parola) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", str(parola or "").upper()) if "A" <= c <= "Z")


def parole_dette(testo: str) -> list[tuple[str, str]]:
    """Dalle righe dell'AI («ONDA: si muove sull'acqua»): [(parola, definizione)], senza quelle doppie e senza la risposta dentro alla definizione."""
    fuori, viste = [], set()
    for riga in str(testo or "")[:8000].splitlines():
        m = re.match(r"^[\s\d.)*•-]{0,8}([^\W\d_][\w'’]{1,16})[\s*]{0,4}[:=–—-]\s{0,4}(.{3,160})$", riga.strip())
        if not m:
            continue
        p, detta = lettere(m[1]), _leggibile(m[2]).strip(" *.")
        if 3 <= len(p) <= 13 and p not in viste and p[:max(4, len(p) - 2)] not in lettere(detta):
            viste.add(p)
            fuori.append((p, detta))
    return fuori


def incrocia(parole: list[str], caso: random.Random | None = None, prove: int = 40) -> dict[str, tuple[int, int, bool]]:
    """{parola: (riga, colonna, orizzontale)}: ognuna ne incrocia un'altra, e nessuna ne tocca una per sbaglio."""
    caso, meglio, voto_meglio = caso or random.Random(), {}, None
    for _ in range(prove):
        ordine = sorted(parole, key=lambda p: -len(p) + caso.uniform(-1.5, 1.5))
        celle: dict = {(0, k): c for k, c in enumerate(ordine[0])}
        messe, verso = {ordine[0]: (0, 0, True)}, {(0, k): 1 for k in range(len(ordine[0]))}   # 1 = orizzontale, 2 = verticale, 3 = tutte e due
        for p in ordine[1:] + ordine[1:]:
            if p in messe:
                continue
            buone = []
            for (r, c), l in list(celle.items()):
                for k, x in enumerate(p):
                    if x != l or verso[r, c] == 3:
                        continue
                    orizz = verso[r, c] == 2
                    dr, dc = (0, 1) if orizz else (1, 0)
                    r0, c0 = r - dr * k, c - dc * k
                    if (r0 - dr, c0 - dc) in celle or (r0 + dr * len(p), c0 + dc * len(p)) in celle:
                        continue
                    incroci = 0
                    for n, y in enumerate(p):
                        qui = (r0 + dr * n, c0 + dc * n)
                        if qui in celle:
                            if celle[qui] != y or verso[qui] & (1 if orizz else 2):
                                break
                            incroci += 1
                        elif (qui[0] + dc, qui[1] + dr) in celle or (qui[0] - dc, qui[1] - dr) in celle:
                            break
                    else:
                        rr, cc = [a for a, _b in celle] + [r0, r0 + dr * (len(p) - 1)], [b for _a, b in celle] + [c0, c0 + dc * (len(p) - 1)]
                        buone.append((incroci * 6 - max(max(rr) - min(rr), max(cc) - min(cc)) - abs((max(rr) - min(rr)) - (max(cc) - min(cc))) * 0.3 + caso.random(), r0, c0, orizz))
            if buone:
                _v, r0, c0, orizz = max(buone)
                messe[p] = (r0, c0, orizz)
                for n, y in enumerate(p):
                    qui = (r0 + (0 if orizz else n), c0 + (n if orizz else 0))
                    celle[qui] = y
                    verso[qui] = verso.get(qui, 0) | (1 if orizz else 2)
        righe, colonne = [a for a, _b in celle], [b for _a, b in celle]
        voto = (len(messe), -max(max(righe) - min(righe), max(colonne) - min(colonne)))
        if voto_meglio is None or voto > voto_meglio:
            voto_meglio = voto
            meglio = {p: (r - min(righe), c - min(colonne), o) for p, (r, c, o) in messe.items()}
    return meglio


def fogli_cruciverba(parole: list[tuple[str, str]], titolo: str = "", quante: int = 10, caso: random.Random | None = None) -> tuple[list, int]:
    """(fogli, quante parole): lo schema con le definizioni, poi la soluzione. ValueError se se ne incrociano meno di quattro."""
    dette = dict(parole)
    tutte = list(dette)[:40]
    scelte = incrocia(tutte[:quante], caso)
    if len(scelte) < min(quante, len(tutte)):   # qualcuna non si incrocia con niente: si prova con quelle di scorta
        prova = incrocia(tutte, caso)
        while len(prova) > quante:   # via una alla volta, senza staccare le altre
            for p in sorted(prova, key=lambda p: tutte.index(p), reverse=True):
                resto = {k: v for k, v in prova.items() if k != p}
                if _attaccate(resto):
                    prova = resto
                    break
            else:
                break
        scelte = prova if len(prova) > len(scelte) else scelte
    if len(scelte) < 4:
        raise ValueError("si incrociano troppo poche parole.")
    basso_r, basso_c = min(r for r, _c, _o in scelte.values()), min(c for _r, c, _o in scelte.values())
    scelte = {p: (r - basso_r, c - basso_c, o) for p, (r, c, o) in scelte.items()}
    celle = {(r + (0 if o else n), c + (n if o else 0)): x for p, (r, c, o) in scelte.items() for n, x in enumerate(p)}
    inizi = {q: n for n, q in enumerate(sorted({(r, c) for r, c, _o in scelte.values()}), 1)}
    R, C = max(r for r, _c in celle) + 1, max(c for _r, c in celle) + 1
    fogli, titolo = Fogli(), _leggibile(titolo)[:60]
    for risolto in (False, True):
        im, d = _foglio()
        _centro(d, LARGO / 2, 170, ("Soluzione" if risolto else "Cruciverba") + (f" · {titolo}" if titolo else ""), _font(60, 700))
        lato = min(100, (LARGO - 2 * BORDO) // C, 1050 // R)
        x0, y0 = (LARGO - lato * C) / 2, 290
        for (r, c), x in celle.items():
            q = (x0 + c * lato, y0 + r * lato, x0 + (c + 1) * lato, y0 + (r + 1) * lato)
            d.rectangle(q, outline=NERO, width=3)
            if (r, c) in inizi:
                d.text((q[0] + 7, q[1] + 4), str(inizi[r, c]), font=_font(int(lato * 0.25), 600), fill=GRIGIO)
            if risolto:
                _centro(d, q[0] + lato / 2, q[1] + lato * 0.56, x, _font(int(lato * 0.52), 600), TINTE[0])
        fogli.append(im)
        if risolto:
            break
        y, grande = y0 + R * lato + 80, 36
        gruppi = [(nome, sorted((inizi[r, c], f"{dette[p]} ({len(p)})") for p, (r, c, o) in scelte.items() if o == orizz)) for nome, orizz in (("Orizzontali", True), ("Verticali", False))]
        while grande > 18:   # ci devono stare tutte, senza finire fuori dal foglio
            righe = [[(n, _a_capo(d, t, _font(grande), 640)) for n, t in voci] for _nome, voci in gruppi]
            if max(sum(len(r) for _n, r in g) * (grande + 12) + len(g) * 10 for g in righe) + 70 < ALTO - y - 60:
                break
            grande -= 2
        for k, ((nome, _voci), g) in enumerate(zip(gruppi, righe)):
            x, yy = BORDO + k * 750, y
            d.text((x, yy), nome, font=_font(40, 700), fill=NERO)
            yy += 66
            for n, r in g:
                d.text((x, yy), str(n), font=_font(grande, 700), fill=TINTE[0])
                for pezzo in r:
                    d.text((x + 56, yy), pezzo, font=_font(grande), fill=NERO)
                    yy += grande + 12
                yy += 10
    return fogli, len(scelte)


def _attaccate(messe: dict) -> bool:
    """Stanno ancora tutte insieme, senza una parola per conto suo?"""
    di = {p: {(r + (0 if o else n), c + (n if o else 0)) for n in range(len(p))} for p, (r, c, o) in messe.items()}
    if not di:
        return False
    viste, coda = set(), [next(iter(di))]
    while coda:
        p = coda.pop()
        if p not in viste:
            viste.add(p)
            coda += [q for q in di if q not in viste and di[q] & di[p]]
    return len(viste) == len(di)


def nascondi(parole: list[str], lato: int, caso: random.Random | None = None) -> tuple[list[list[str]], dict]:
    caso = caso or random.Random()
    for _ in range(60):
        griglia, dove = [[""] * lato for _ in range(lato)], {}
        for p in sorted(parole, key=len, reverse=True):
            for _k in range(300):
                dr, dc = caso.choice(((0, 1), (1, 0), (1, 1), (-1, 1)))
                r = caso.randrange(lato) if not dr else caso.randrange(0, lato - len(p) + 1) if dr > 0 else caso.randrange(len(p) - 1, lato)
                c = caso.randrange(lato) if not dc else caso.randrange(0, lato - len(p) + 1)
                if all(griglia[r + dr * n][c + dc * n] in ("", x) for n, x in enumerate(p)):
                    for n, x in enumerate(p):
                        griglia[r + dr * n][c + dc * n] = x
                    dove[p] = (r, c, dr, dc)
                    break
            else:
                break
        if len(dove) == len(parole):
            return [[x or caso.choice("AAEEIIOOLNRSTCDMPBGUVFZ") for x in riga] for riga in griglia], dove
    raise ValueError("le parole non ci stanno tutte.")


def fogli_nascoste(parole: list[str], titolo: str = "", caso: random.Random | None = None) -> tuple[list, int]:
    parole = [p for p in dict.fromkeys(lettere(p) for p in parole) if 3 <= len(p) <= 14][:24]
    parole = [p for p in parole if not any(p != q and p in q for q in parole)]   # «MARE» dentro «MAREMOTO» si troverebbe due volte
    if len(parole) < 3:
        raise ValueError("servono almeno tre parole.")
    lato = max(11, max(map(len, parole)) + 1, math.ceil(math.sqrt(sum(map(len, parole)) * 1.9)))
    griglia, dove = nascondi(parole, lato, caso)
    fogli, titolo, c = Fogli(), _leggibile(titolo)[:60], 1300 / lato
    for risolto in (False, True):
        im, d = _foglio()
        _centro(d, LARGO / 2, 170, ("Soluzione" if risolto else "Trova le parole") + (f" · {titolo}" if titolo else ""), _font(60, 700))
        if risolto:
            for p, (r, k, dr, dc) in dove.items():
                a, b = (177 + (k + 0.5) * c, 290 + (r + 0.5) * c), (177 + (k + dc * (len(p) - 1) + 0.5) * c, 290 + (r + dr * (len(p) - 1) + 0.5) * c)
                d.line((a, b), fill=(200, 212, 255), width=int(c * 0.72))
                for x, y in (a, b):
                    d.ellipse((x - c * 0.36, y - c * 0.36, x + c * 0.36, y + c * 0.36), fill=(200, 212, 255))
        for i, riga in enumerate(griglia):
            for j, x in enumerate(riga):
                _centro(d, 177 + (j + 0.5) * c, 290 + (i + 0.5) * c, x, _font(int(c * 0.52), 600))
        d.rounded_rectangle((157, 270, 1497, 1610), 24, outline=NERO, width=4)
        for i, p in enumerate(sorted(parole)):
            d.text((177 + i % 4 * 335, 1690 + i // 4 * 62), p, font=_font(34, 500), fill=NERO)
        fogli.append(im)
    return fogli, len(parole)


# ------------------------------------------------------------------ le etichette

def fogli_etichette(testi: list[str], quante: int = 24, almeno: int = 8) -> tuple[list, int]:
    """Fogli A4 di etichette tutte uguali, o una per testo. (fogli, quante per foglio)"""
    testi = [t for t in ("\n".join(filter(None, map(_leggibile, str(x or "").splitlines())))[:200] for x in testi) if t][:240]
    if not testi:
        raise ValueError("manca cosa scrivere sulle etichette.")
    if len(testi) == 1:
        testi = testi * max(1, min(240, quante))
    per_foglio = next((n for n in (8, 10, 14, 21, 24, 40, 65) if n >= max(len(testi), almeno)), 24)
    colonne = {8: 2, 10: 2, 14: 2, 21: 3, 24: 3, 40: 4, 65: 5}[per_foglio]
    righe, fogli = per_foglio // colonne, Fogli()
    larga, alta = (LARGO - 120) / colonne, (ALTO - 120) / righe
    for da in range(0, len(testi), per_foglio):
        im, d = _foglio()
        for k, t in enumerate(testi[da:da + per_foglio]):
            x, y, grande = 60 + k % colonne * larga, 60 + k // colonne * alta, 64
            while grande > 14:
                pezzi = [r for riga in t.splitlines() for r in _a_capo(d, riga, _font(grande, 600), larga - 50)]
                if len(pezzi) * grande * 1.25 <= alta - 40 and len(pezzi) <= 5 and max(map(len, t.split())) <= max(map(len, " ".join(pezzi).split())):
                    break
                grande -= 2
            d.rectangle((x, y, x + larga, y + alta), outline=CHIARO, width=2)   # dove si taglia
            for i, r in enumerate(pezzi):
                _centro(d, x + larga / 2, y + alta / 2 + (i - (len(pezzi) - 1) / 2) * grande * 1.25, r, _font(grande, 600))
        fogli.append(im)
    return fogli, per_foglio


# ------------------------------------------------------------------ calendario, cartello, tombola, biglietti da visita

_MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()


def pasqua(anno: int) -> date:
    a, b, c = anno % 19, anno // 100, anno % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    i = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * i) // 451
    return date(anno, (h + i - 7 * m + 114) // 31, (h + i - 7 * m + 114) % 31 + 1)


def feste(anno: int) -> dict[date, str]:
    p = pasqua(anno)
    f = {(1, 1): "Capodanno", (1, 6): "Epifania", (4, 25): "Liberazione", (5, 1): "Festa del lavoro", (6, 2): "Festa della Repubblica", (8, 15): "Ferragosto", (11, 1): "Ognissanti",
         (12, 8): "Immacolata", (12, 25): "Natale", (12, 26): "Santo Stefano"}
    if anno >= 2026:   # di nuovo festa nazionale dal 2026 (legge 151/2025)
        f[10, 4] = "San Francesco"
    return {**{date(anno, m, g): n for (m, g), n in f.items()}, p: "Pasqua", p + timedelta(1): "Pasquetta"}


def fogli_calendario(anno: int, mesi: list[int]) -> list:
    """Un foglio per mese, in orizzontale, con lo spazio per scriverci."""
    from PIL import Image, ImageDraw
    rosse, fogli = feste(anno), Fogli()
    for mese in mesi:
        im = Image.new("RGB", (ALTO, LARGO), "white")
        d = ImageDraw.Draw(im)
        d.text((90, 110), f"{_MESI[mese - 1].capitalize()} {anno}", font=_font(92, 700), fill=NERO, anchor="lm")
        settimane = calendar.Calendar(0).monthdatescalendar(anno, mese)
        larga, alta = (ALTO - 180) / 7, (LARGO - 340) / len(settimane)
        for k, g in enumerate(("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")):
            _centro(d, 90 + (k + 0.5) * larga, 225, g, _font(32, 600), TINTE[3] if k == 6 else GRIGIO)
        for r, giorni in enumerate(settimane):
            for k, g in enumerate(giorni):
                x, y = 90 + k * larga, 260 + r * alta
                d.rectangle((x, y, x + larga, y + alta), outline=(190, 195, 205), width=3)
                if g.month == mese:
                    d.text((x + 20, y + 14), str(g.day), font=_font(52, 700), fill=TINTE[3] if k == 6 or g in rosse else NERO)
                    if g in rosse:
                        d.text((x + larga - 16, y + 32), rosse[g], font=_font(22, 500), fill=TINTE[3], anchor="ra")
        fogli.append(im)
    return fogli


def foglio_cartello(scritta: str):
    """Una scritta sola, piu' grande che si puo', in un A4 in orizzontale."""
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (ALTO, LARGO), "white")
    d, righe = ImageDraw.Draw(im), [r for r in map(_leggibile, scritta.splitlines()) if r]
    if not righe:
        raise ValueError("manca che cosa scrivere sul cartello.")
    for alto in range(620, 40, -20):
        f = _font(alto, 800)
        pezzi = [p for r in righe for p in _a_capo(d, r, f, ALTO - 300)]
        if len(pezzi) * alto * 1.18 <= LARGO - 260 and " ".join(pezzi).split() == " ".join(righe).split():
            break
    d.rounded_rectangle((60, 60, ALTO - 60, LARGO - 60), 50, outline=NERO, width=14)
    for i, p in enumerate(pezzi):
        _centro(d, ALTO / 2, LARGO / 2 + (i - (len(pezzi) - 1) / 2) * alto * 1.18, p, f)
    return im


def cartella(caso: random.Random) -> list[list[int]]:
    """Una cartella della tombola: 3 file da 5 numeri, da uno a tre per colonna, in ordine dall'alto in basso."""
    while True:
        file = [set(caso.sample(range(9), 5)) for _ in range(3)]
        if len(set.union(*file)) == 9:
            break
    griglia = [[0] * 9 for _ in range(3)]
    for c in range(9):
        qui = [r for r in range(3) if c in file[r]]
        for r, n in zip(qui, sorted(caso.sample(range(1 if c == 0 else c * 10, 91 if c == 8 else c * 10 + 10), len(qui)))):
            griglia[r][c] = n
    return griglia


def fogli_tombola(quante: int, caso: random.Random | None = None) -> list:
    caso, fatte, fogli = caso or random.Random(), [], Fogli()
    while len(fatte) < quante:
        if (nuova := cartella(caso)) not in fatte:
            fatte.append(nuova)
    c = (LARGO - 200) / 9
    for da in range(0, quante, 4):
        im, d = _foglio()
        for k, griglia in enumerate(fatte[da:da + 4]):
            y0 = 90 + k * 555
            d.text((100, y0), f"Cartella {da + k + 1}", font=_font(30, 600), fill=GRIGIO)
            for r in range(3):
                for j in range(9):
                    x, y = 100 + j * c, y0 + 48 + r * 142
                    d.rectangle((x, y, x + c, y + 142), outline=NERO, width=4, fill="white" if griglia[r][j] else CHIARO)
                    if griglia[r][j]:
                        _centro(d, x + c / 2, y + 71, str(griglia[r][j]), _font(74, 700))
        fogli.append(im)
    return fogli


def fogli_biglietti(nome: str, mestiere: str, contatti: list[str]) -> tuple:
    """(il biglietto da solo, il foglio A4 con dieci da ritagliare, 85 per 55 millimetri)."""
    from PIL import Image, ImageDraw
    L, A = 1338, 866   # 85x55 mm a 400 punti per pollice
    uno = Image.new("RGB", (L, A), "white")
    d = ImageDraw.Draw(uno)
    d.rectangle((0, 0, 26, A), fill=TINTE[0])
    nome, contatti = _leggibile(nome)[:60], [x for x in (_leggibile(c)[:70] for c in contatti) if x][:5]
    if not nome:
        raise ValueError("manca il nome per il biglietto.")
    alto = next((n for n in range(110, 40, -6) if d.textlength(nome, font=_font(n, 700)) <= L - 220), 40)
    d.text((110, 120), nome, font=_font(alto, 700), fill=NERO)
    d.text((110, 120 + alto * 1.4), (_a_capo(d, _leggibile(mestiere)[:80], _font(52, 500), L - 220) or [""])[0], font=_font(52, 500), fill=TINTE[0])
    for i, x in enumerate(contatti):
        d.text((110, A - 110 - (len(contatti) - 1 - i) * 66), (_a_capo(d, x, _font(46), L - 220) or [""])[0], font=_font(46), fill=NERO, anchor="lm")
    im, f = _foglio()
    piccolo = uno.resize((669, 433), Image.LANCZOS)
    for k in range(10):
        x, y = 158 + k % 2 * 669, 87 + k // 2 * 433
        im.paste(piccolo, (x, y))
        f.rectangle((x, y, x + 669, y + 433), outline=(205, 209, 217), width=1)
    return uno, im


# ------------------------------------------------------------------ attestato, menu, segnaposto

def foglio_attestato(nome: str, per: str, che: str = "partecipazione"):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (ALTO, LARGO), "white")
    d, m = ImageDraw.Draw(im), ALTO / 2
    d.rectangle((70, 70, ALTO - 70, LARGO - 70), outline=TINTE[0], width=12)
    d.rectangle((98, 98, ALTO - 98, LARGO - 98), outline=TINTE[0], width=3)
    _centro(d, m, 330, "ATTESTATO", _font(130, 800), TINTE[0])
    _centro(d, m, 450, f"di {_leggibile(che)[:40]}", _font(56, 500), GRIGIO)
    _centro(d, m, 640, "si attesta che", _font(44), GRIGIO)
    nome = _leggibile(nome)[:60]
    alto = next((n for n in range(130, 50, -6) if d.textlength(nome, font=_font(n, 700)) <= ALTO - 400), 50)
    _centro(d, m, 780, nome, _font(alto, 700))
    _centro(d, m, 920, "ha partecipato a" if che == "partecipazione" else "per", _font(44), GRIGIO)
    for i, r in enumerate(_a_capo(d, _leggibile(per)[:160], _font(66, 600), ALTO - 460)[:2]):
        _centro(d, m, 1030 + i * 84, r, _font(66, 600))
    for x, t in ((560, "Data"), (ALTO - 560, "Firma")):
        d.line((x - 260, 1400, x + 260, 1400), fill=GRIGIO, width=3)
        _centro(d, x, 1440, t, _font(36), GRIGIO)
    return im


def foglio_menu(titolo: str, piatti: list[str]):
    im, d = _foglio()
    piatti = [x for x in map(_leggibile, piatti) if x][:16]
    d.rounded_rectangle((80, 80, LARGO - 80, ALTO - 80), 40, outline=TINTE[0], width=6)
    alto = next((n for n in range(110, 50, -6) if d.textlength(titolo, font=_font(n, 700)) <= LARGO - 320), 50)
    _centro(d, LARGO / 2, 330, titolo, _font(alto, 700), TINTE[0])
    d.line((LARGO / 2 - 120, 440, LARGO / 2 + 120, 440), fill=TINTE[0], width=5)
    passo = min(260, (ALTO - 820) / len(piatti))
    y = 620 + max(0, (ALTO - 820 - passo * len(piatti)) / 2)
    for p in piatti:
        righe = _a_capo(d, p[:1].upper() + p[1:], _font(int(min(64, passo * 0.42)), 600), LARGO - 360)[:2]
        for i, r in enumerate(righe):
            _centro(d, LARGO / 2, y + (i - (len(righe) - 1) / 2) * passo * 0.45, r, _font(int(min(64, passo * 0.42)), 600))
        y += passo
    return im


def foglio_avviso(sopra: str, titolo: str, righe: list[str]):
    """Un invito o un volantino: il titolo grande in alto, sotto i dati uno per riga. Le parole sono le sue, qui non si aggiunge niente."""
    im, d = _foglio()
    d.rectangle((0, 0, LARGO, 900), fill=TINTE[0])
    if sopra := _leggibile(sopra)[:40]:
        _centro(d, LARGO / 2, 230, sopra, _font(72, 600), "white")
    titolo = _leggibile(titolo)[:90]
    alto, pezzi = next(((a, p) for a in range(180, 70, -8) if len(p := _a_capo(d, titolo, _font(a, 800), LARGO - 240)) <= 3 and len(p) * a * 1.15 <= 500
                        and all(d.textlength(x, font=_font(a, 800)) <= LARGO - 240 for x in p)), (70, _a_capo(d, titolo, _font(70, 800), LARGO - 240)[:4]))
    for i, r in enumerate(pezzi):
        _centro(d, LARGO / 2, (560 if sopra else 450) + (i - (len(pezzi) - 1) / 2) * alto * 1.15, r, _font(alto, 800), "white")
    righe = [x for x in map(_leggibile, righe) if x][:8]
    passo = min(250, (ALTO - 1180) / max(1, len(righe)))
    y = 1040 + max(0, (ALTO - 1180 - passo * len(righe)) / 2) + passo / 2
    for r in righe:
        corpo = int(min(84, passo * 0.42))
        scritte = _a_capo(d, r[:1].upper() + r[1:], _font(corpo, 600), LARGO - 260)[:2]
        for i, x in enumerate(scritte):
            _centro(d, LARGO / 2, y + (i - (len(scritte) - 1) / 2) * corpo * 1.15, x, _font(corpo, 600))
        y += passo
    return im


def fogli_segnaposto(nomi: list[str]) -> Fogli:
    """Da ritagliare e piegare a meta': il nome si legge da tutti e due i lati."""
    from PIL import Image, ImageDraw
    fogli, nomi = Fogli(), [n for n in (_leggibile(x)[:40] for x in nomi) if n][:120]
    larga, alta = 717, 550   # 91 per 70 millimetri aperto
    for da in range(0, len(nomi), 8):
        im, d = _foglio()
        for k, n in enumerate(nomi[da:da + 8]):
            x, y = 110 + k % 2 * larga, 70 + k // 2 * alta
            alto = next((a for a in range(96, 30, -4) if d.textlength(n, font=_font(a, 700)) <= larga - 90), 30)
            mezzo = Image.new("RGB", (larga, alta // 2), "white")
            _centro(ImageDraw.Draw(mezzo), larga / 2, alta / 4, n, _font(alto, 700))
            im.paste(mezzo.rotate(180), (x, y))
            im.paste(mezzo, (x, y + alta // 2))
            d.rectangle((x, y, x + larga, y + alta), outline=(190, 195, 205), width=2)
            for t in range(x + 10, x + larga - 10, 26):   # la piega
                d.line((t, y + alta // 2, t + 12, y + alta // 2), fill=(190, 195, 205), width=2)
        fogli.append(im)
    return fogli


# ------------------------------------------------------------------ che cosa ha chiesto

_FAI = r"(?:fa(?:mmi|i|cci|resti)?|fammene|crea(?:mi)?|genera(?:mi)?|disegna(?:mi)?|prepara(?:mi)?|voglio|vorrei|mi serv(?:e|ono)|dammi|stampa(?:mi)?|puoi farmi|mi fai|riesci a farmi|puoi (?:fare|creare|disegnare))"
_ALTRO = re.compile(r"\b(?:come (?:si|faccio|posso|funzion\w*)|risolv\w+|aiutami|spieg\w+|regole|app|sito|gioco online|html|programma|codice|python|excel|word|foglio di calcolo|powerpoint|slide|bitcoin|azion[ei]|borsa|gantt|perche|cos e|che cos)\b")
_VOCE = re.compile(r"^(?:e |poi |con |di |per |del |della |delle |dei )*([^\d:=]{2,40}?)(?:\s*(?::|=|->)|\s+(?:sono|e|è|fa|e di))?\s*(-?(?:€ ?)?\d[\d.]*(?:,\d+)?)\s*(€|euro|eur|%|kg|km|kwh|ore|h|persone|voti|litri|punti|g|m2|mq|cm)?\s*$", re.I)
_TEMPO = re.compile(r"(?i)^(?:gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic|lun|mart|mer|gio|ven|sab|dom|sett|anno|giorno|mese|\d)")
_NUM = {"un": 1, "uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "dieci": 10, "dodici": 12, "quindici": 15, "venti": 20}


# La cosa da disegnare viene subito dopo «fammi»: «mi serve un regalo per la nonna, le piacciono i cruciverba» non ne chiede uno (31/12/2026).
_COSA = r"(?:sudoku|cruciverb\w+|parole (?:crociate|intrecciate|nascoste)|crucipuzzle|crucinteressi|cerca ?parole|trova le parole|word ?search|etichett\w+|grafic[oi]|istogramm\w+|diagramma a|cartell[ioae]|calendario|bigliett[oi] da visita|attestato|segnapost[oi]|tombola da stampare|menu|invit[oi]|volantin[oi]|locandin[ae])\b"
_IN_MEZZO = r"(?:(?:un|uno|una|il|lo|la|i|gli|le|dei|delle|degli|del|qualche|altr[oaie]|nuov[oaie]|bel|bell[oaie]|piccol[oaie]|semplic[ei]|facil[ei]|medi[oa]|difficil[ei]|per favore|vedere|foglio|pagina|schema|pdf|in|con|di|\d{1,3}|due|tre|quattro|cinque|sei|otto|dieci|dodici|venti) )*"
_LO_CHIEDE = re.compile(rf"(?:\b{_FAI} (?:(?:mi|me) )?{_IN_MEZZO}|^{_IN_MEZZO}){_COSA}")


def _piano(t: str) -> str:
    return " ".join("".join(c for c in unicodedata.normalize("NFD", t.lower()) if not unicodedata.combining(c)).replace("'", " ").replace("’", " ").split())


def voci_dette(testo: str) -> tuple[list[tuple[str, float]], str]:
    """«affitto 700, cibo 350 e auto 200» → ([(«Affitto», 700)…], unita'). [] se anche un pezzo solo non si capisce."""
    voci, unita = [], ""
    for p in re.split(r"[;\n]|,(?!\d)|(?<=[\d€%o]) e (?=[^\W\d])", testo.strip(" .!?")):
        p = p.strip(" .-•*")
        if not p:
            continue
        m = _VOCE.match(p)
        if not m or (n := _numero(m[2])) is None:
            return [], ""
        voci.append((m[1].strip()[:1].upper() + m[1].strip()[1:], n))
        unita = unita or {"euro": "€", "eur": "€"}.get((m[3] or "").lower(), (m[3] or "").lower()) or ("€" if "€" in m[2] else "")
    return voci, unita


_ATTESTATO = re.compile(r"(?i)\battestato(?: di (partecipazione|frequenza|merito|ringraziamento))?(?: in pdf| da stampare)? ?(?:per|a nome di|a|di|:) ")
_FINE_NOME = re.compile(r"(?i)[,;:] ?| che ha partecipato (?:alla|al|a) | per (?=il |la |l['’]|aver )")
_CORTESIE_SOLE = r"(?i)(?:in pdf|da stampare|grazie|per favore)"
_CORTESIE = re.compile(r"(?i),? ?(?:in pdf|da stampare|grazie|per favore)[.!]?$")


def _attestato(testo: str) -> dict | None:
    """«Un attestato di partecipazione per Leo Verdi, corso di nuoto»: a chi e per che cosa. A pezzi: una ricerca sola su un testo enorme durava venti secondi."""
    if not (m := _ATTESTATO.search(testo)) or not (fine := _FINE_NOME.search(resto := testo[m.end():])):
        return None
    nome, per = resto[:fine.start()].strip(), re.sub(r"(?i)^(?:per |ha partecipato (?:alla |al |a ))", "", resto[fine.end():]).strip()
    for _ in range(3):
        per = _CORTESIE.sub("", per).strip(" .!")
    if not 3 <= len(nome) <= 60 or len(nome.split()) > 5 or not nome[0].isupper() or not 4 <= len(per) <= 160:
        return None
    return {"tipo": "attestato", "che": (m[1] or "partecipazione").lower(), "nome": nome, "per": per}


_AVVISO = re.compile(r"(?i)\b(invito|volantino|locandina)(?: in pdf| da stampare| stampabile| semplice)* ?(?:per|al|alla|all'|allo|a|di|:) ?")
# Chi vuole un testo, un'idea, un disegno o una pagina da aprire col telefono non vuole questo foglio: ci pensa l'AI.
_AVVISO_NO = re.compile(r"(?i)\b(?:scriv\w+|scritt\w+|test[oi]|messaggi\w*|e?-?mail|whatsapp|frase|frasi|rim[ae]|simpatic\w+|divertent\w+|spiritos\w+|formal\w+|elegant\w+|foto|immagin\w+|disegn\w+|color\w+|sfond\w+|qr|online|link|word|"
                        r"inglese|tedesco|francese|spagnolo|mettici|metti|aggiungi|invent\w+|che|se|poi|dove|come|cosa|quando|perch[eé]|tema|stile|tipo|usa|usando|allegat\w+|file|logo)\b|[?\[]")

_GIORNO_ATTACCATO = re.compile(rf"(?i) (?:per |di |il |l['’])?((?:lunedì|martedì|mercoledì|giovedì|venerdì|sabato|domenica)(?: \d{{1,2}}(?: (?:{'|'.join(_MESI)}))?)?|\d{{1,2}} (?:{'|'.join(_MESI)})|domani|oggi|stasera)(?: (dalle \d{{1,2}}(?:[:.]\d\d)? alle \d{{1,2}}(?:[:.]\d\d)?|(?:alle|dalle|ore|alle ore) \d{{1,2}}(?:[:.]\d\d)?))?(?: [^\d]{{0,0}})?$")


def _avviso(testo: str) -> dict | None:
    """«Un invito per il compleanno di Leo, sabato 16 gennaio alle 16, via Roma 3»: il titolo e le righe, solo se i dati ci sono gia' (1/1/2027)."""
    if not (m := _AVVISO.search(testo)) or len(testo) > 500 or _AVVISO_NO.search(testo):
        return None
    pezzi = [p.strip(" .!") for p in re.split(r"[,;:]\s+|\n+|\s[-–•]\s|\.\s+(?=[A-ZÀ-Þ])", testo[m.end():])]
    if pezzi:
        for _ in range(3):
            pezzi[-1] = _CORTESIE.sub("", pezzi[-1]).strip(" .!")
    pezzi = [re.sub(r"(?i)^e (?=\w)", "", p) for p in pezzi if p and not re.fullmatch(_CORTESIE_SOLE, p)]
    titolo, righe = (re.sub(r"(?i)^(?:il|lo|la|i|gli|le|un|una|uno) |^l['’]", "", pezzi[0]), pezzi[1:]) if pezzi else ("", [])
    # «per il compleanno di Leo sabato alle 16»: il giorno e l'ora sono attaccati al titolo (1/1/2027)
    if (m2 := _GIORNO_ATTACCATO.search(titolo)) and re.search(r"\d{1,2}", m2[0]) and (m2[2] or righe):
        titolo, righe = titolo[:m2.start()].strip(), [x[:1].upper() + x[1:] for x in (m2[1], m2[2]) if x] + righe
    # senza un giorno, un'ora, un prezzo o un numero non e' ancora un invito: l'AI chiede quello che manca
    if not 3 <= len(titolo) <= 90 or not 2 <= len(righe) <= 8 or any(len(r) > 90 for r in righe) or not re.search(r"\d", " ".join(righe)):
        return None
    return {"tipo": "avviso", "che": m[1].lower(), "titolo": titolo[:1].upper() + titolo[1:], "righe": righe}


# «Come si risolve un sudoku?», «cruciverba: cinque lettere, capitale della Norvegia»: vuole una mano, non un foglio nuovo (1/1/2027).
_VUOLE_AIUTO = re.compile(r"\b(?:risolv\w+|trucc\w+|strategi\w+|orizzontal\w+|vertical\w+|definizione|giornale|enigmistic\w+|finir\w+|nel testo|regole|si gioca)\b")
_LETTERE_DETTE = re.compile(r"\b(?:\d{1,2}|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|undici|dodici) lettere\b")
_CARTELLO_DIRETTO = re.compile(r"(?i)\bcartell[oi]\s{1,3}[«\"“:]{0,2}\s{0,2}((?:vietat[oa]|attenzione|attenti|chius[oi]|apert[oi]|torno|non|si prega|vendesi|affittasi|in vendita|lavori in corso|guasto|fuori servizio|proprietà privata|divieto|silenzio|benvenut[oiae])\b[^?\n]{0,90})$")


def chiesto(testo) -> dict | None:
    """Com'e' scritto, o tolta la maniera di chiedere: «mi potresti fare un sudoku?» vale «fammi un sudoku» (maniere.py)."""
    return (_chiesto(liscia) if (liscia := maniere.liscia(testo)) else None) or _chiesto(testo)


def _chiesto(testo) -> dict | None:
    """«Un sudoku facile», «24 etichette con scritto…», «un grafico: affitto 700, cibo 350»: che cosa disegnare. None = non e' questo."""
    if not isinstance(testo, str) or not 8 <= len(testo.strip()) <= 12000 or "/media/" in testo:
        return None
    if len(testo.strip()) > 900:   # solo un testo lungo da mettere in un file
        from . import file_dettato
        return file_dettato.chiesto(testo)
    from . import fogli_da_scrivere   # solo qui: disegna con le funzioni di questo file
    if foglio := fogli_da_scrivere.chiesto(testo):   # a righe, planning, liste, esercizi, labirinti, ricevute... (1/1/2027)
        return foglio
    from . import cartoncini   # buono regalo, flashcard, prezzi, codici a barre, linea del tempo
    if cartoncino := cartoncini.chiesto(testo):
        return cartoncino
    from . import file_dettato   # «un Word con scritto: …»: quelle parole, e basta
    if dettato := file_dettato.chiesto(testo):
        return dettato
    t = _piano(testo)
    if re.fullmatch(r"(?i)(?:un |il )?cartello ?(?:: ?[«\"“]?|[«\"“])[^«»\"“”]{2,120}[»\"”]?(?: da stampare| in pdf)?[.!]?", testo.strip()):   # «un cartello "Torno subito"», senza «fammi»
        testo, t = "fammi " + testo.strip(), "fammi " + t
    if re.search(r"\bdiploma (?:per|a|di merito)\b", t) and not re.search(r"\b(?:laurea|maturita|superiori|scuola|tecnico|liceo|terza media|scrutin\w+)\b", t):
        testo, t = re.sub(r"(?i)\bdiploma\b", "attestato", testo), t.replace("diploma", "attestato")
    if not _LO_CHIEDE.search(t) or not re.search(rf"\b{_FAI}\b", t) and re.search(r"\b(?:cartello|attestato|menu|segnapost\w+|bigliett\w+|cartell\w+|invit\w+|volantin\w+|locandin\w+)\b", t) and "tombola da stampare" not in t:
        return None
    altro = _ALTRO.search(t.split(":")[0][:200])
    if re.search(r"\b(?:sudoku|cruciverb\w+|parole (?:crociate|nascoste|intrecciate))\b", t) and (_VUOLE_AIUTO.search(t) or _LETTERE_DETTE.search(t) and not re.search(rf"\b{_FAI}\b", t)):
        return None
    if re.search(r"\bsudoku\b", t):
        m = re.search(r"\b(\d{1,2}|un|uno|una|due|tre|quattro|cinque|sei|sette|otto|dieci) (?:\w+ )?sudoku\b", t)
        if altro or len(t) > 160 or re.search(r"\b(?:4x4|6x6|16x16|killer|colori|animali|lettere)\b", t):
            return None
        return {"tipo": "sudoku", "quanti": min(8, int(m[1]) if m[1].isdigit() else _NUM[m[1]]) if m else 1,
                "livello": "difficile" if re.search(r"\bdifficil\w+|\besper\w+|\btost\w+", t) else "medio" if re.search(r"\bmedi[oa]\b|\bmedie\b|\bintermedi", t) else "facile"}
    if m := re.search(r"\b(cruciverb\w+|parole crociate|parole intrecciate|crucipuzzle|crucinteressi|parole nascoste|cerca ?parole|trova le parole|word ?search)\b", t):
        if altro or len(t) > 400:
            return None
        nascoste = not re.match(r"cruciverb|parole crociate", m[1])
        quante = re.search(r"\b(\d{1,2}|cinque|sei|sette|otto|dieci|dodici|quindici|venti) (?:parole|definizioni)\b", t)
        sue = re.search(r"(?is)\b(?:con|usando) (?:queste |le |le seguenti )?parole\s*+:?\s*+(?!di |del|su|che |facili|difficili|semplici)([^.!?]{8,400})", testo) if not quante else None
        if nascoste and not sue and not quante and ":" in testo and len(elenco := [p.strip(" .!?") for p in re.split(r"[,;\n]", testo.split(":", 1)[1]) if lettere(p)]) >= 3 and all(len(p.split()) == 1 for p in elenco):   # «parole nascoste: casa, mare, sole»
            return {"tipo": "nascoste", "quante": len(elenco[:24]), "tema": "", "parole": elenco[:24], "bimbi": False}
        if not nascoste and not quante and ":" in testo and len(elenco := list(dict.fromkeys(p.strip(" .!?") for p in re.split(r"[,;\n]|\s+e\s+", testo.split(":", 1)[1]) if lettere(p)))) >= 3 and all(len(p.split()) == 1 and 2 < len(lettere(p)) < 14 for p in elenco):   # le parole le ha date lui: l'AI scrive solo le definizioni
            return {"tipo": "cruciverba", "quante": len(elenco[:20]), "tema": "", "parole": elenco[:20], "bimbi": False}
        tema = re.search(r"(?is)\b(?:sul(?:la|le|l['’]| ?gli)?|sui|sugli|a tema|tema|su|dedicat\w+ a(?:l|lla|i)?|che parl\w+ di)\s+([^.,;:!?\n]{2,60})", testo[max(0, testo.lower().find(m[1][:6])):])
        return {"tipo": "nascoste" if nascoste else "cruciverba", "quante": min(20, max(5, int(quante[1]) if quante[1].isdigit() else _NUM[quante[1]])) if quante else 10,
                "tema": re.sub(r"(?i)\s+(?:da stampare|per (?:una?|i|mi[oa]) .*|con .*)$", "", tema[1]).strip() if tema else "",
                "parole": [p for p in re.split(r"[,;\n]|\be\b", sue[1]) if lettere(p)][:24] if sue else [],
                "bimbi": bool(re.search(r"\bbamb\w+|\bbimb\w+|\bfigli\w+|\bnipotin\w+|\b[4-9] anni|\belementar\w+|\bprimaria|\bscuola\b|\bclasse\b", t))}
    if m := re.search(rf"\bcalendario (?:(?:di|del|per|da stampare|mensile|vuoto|stampabile|il|mese|tutto|anno) )*(?:({'|'.join(_MESI)}) ?)?(?:del )?((?:19|20)\d\d)?\b(.*)$", t):
        if altro or re.search(r"[a-z]", re.sub(r"\b(?:da stampare|in|pdf|per favore|grazie|con le feste|con i giorni festivi|con le festivita|italiane?|a4|tutto|anno|intero|mensile|per|il|frigo|e|appendere|da|vuoto)\b", "", m[3])) or not (m[1] or m[2]):
            return None
        oggi = date.today()
        mese, anno = _MESI.index(m[1]) + 1 if m[1] else 0, int(m[2]) if m[2] else oggi.year
        return {"tipo": "calendario", "anno": anno + (1 if mese and not m[2] and mese < oggi.month else 0), "mesi": [mese] if mese else list(range(1, 13))}
    if re.search(r"\bcartell[oi]\b", t) and not altro:
        m = re.search(r"(?is)\b(?:con (?:su )?scritto|con scritta|con la scritta|che dic(?:e|a)|scritto)\s{0,3}:?\s{0,3}[«\"“]?(.{2,160}?)[»\"”]?\s{0,3}(?:,? da stampare.*|,? grazie.*|,? per favore.*|,? in pdf)?[.]?$", testo.strip())
        m = m or _CARTELLO_DIRETTO.search(re.sub(r"(?i)(?:,? (?:da stampare|in pdf|grazie|per favore))+[.!]?$", "", " ".join(testo.split())))
        return {"tipo": "cartello", "scritta": m[1].strip(" «»\"“”")[:1].upper() + m[1].strip(" «»\"“”")[1:]} if m and not re.search(r"\bqr\b|\bfoto\b|\blogo\b|\bimmagin\w+|\bdisegn\w+ di\b", t) else None
    if (m := re.search(r"\b(?:(\d{1,2}|una|due|tre|quattro|cinque|sei|otto|dieci|dodici|venti) )?cartell[ea] (?:della |per la |per giocare a |da |di )?tombola\b", t) or re.search(r"\btombola da stampare,? (?:con )?(\d{1,2}|due|tre|quattro|cinque|sei|otto|dieci|dodici|venti) cartelle\b", t)) and not altro and len(t) < 140:
        return {"tipo": "tombola", "quante": max(1, min(60, int(m[1]) if (m[1] or "").isdigit() else _NUM.get(m[1] or "", 1 if "cartella" in m[0] else 6)))}
    if (m := re.search(r"(?is)\bbigliett[oi] da visita\s*(?:per|di|a nome(?: di)?|con|:)\s*(.{4,300})$", testo.strip())) and not altro and not re.search(r"\blogo\b|\bqr\b|\bfoto\b|\bcolor\w+|\bsfondo\b|\belegant\w+|\bstile\b", t):
        pezzi = [p.strip(" .") for p in re.split(r"[,;\n]|\s-\s", m[1]) if p.strip(" .")]
        dato = lambda p: bool(re.search(r"\d|@|www\.|\.(?:it|com)\b|^(?:via|viale|piazza|corso)\b", p, re.I))   # noqa: E731
        if len(pezzi) < 2 or dato(pezzi[0]) or len(pezzi[0].split()) > 5 or not any(map(dato, pezzi)):
            return None
        resto = pezzi[1:]
        mestiere = resto.pop(0) if not dato(resto[0]) else ""
        return {"tipo": "biglietti", "nome": pezzi[0], "mestiere": mestiere[:1].upper() + mestiere[1:],
                "contatti": [re.sub(r"(?i)^(?:il mio |numero di |numero )?(?:telefono|tel|cell|cellulare|numero)\.?:? ", "Tel. ", x) for x in resto]}
    if re.search(r"\battestato\b", t) and not altro:
        return _attestato(" ".join(testo.split()))
    if re.search(r"\b(?:invito|volantino|locandina)\b", t) and not altro:
        return _avviso(testo.strip())
    if re.search(r"\bsegnapost[oi]\b", t) and not altro and not re.search(r"\bcolor\w+|\bfoto\b|\bidee\b|\bfior\w+", t):
        detti = testo.split(":", 1)[1] if ":" in testo else m[1] if (m := re.search(r"(?i)\bsegnapost[oi](?: da stampare)? (?:per|con|con i nomi(?: di)?|di) ((?:[A-ZÀ-Þ][\w'’]{1,20}(?: [A-ZÀ-Þ][\w'’]{1,20})?(?:, ?| e |$)){2,40})$", _CORTESIE.sub("", " ".join(testo.split())).strip(" .!"))) else ""
        nomi = [x.strip(" .!") for x in re.split(r"[,;\n]|\s+e\s+", detti)]
        nomi = [x for x in nomi if x]
        return {"tipo": "segnaposto", "nomi": nomi} if nomi and all(len(x) <= 40 and len(x.split()) <= 4 for x in nomi) else None
    if re.search(r"\bmenu\b", t) and ":" in testo and re.search(r"\bstamp\w+|\bpdf\b|\bcartaceo\b", t) and not altro and not re.search(r"\bprezz\w+|\d ?€|\beuro\b|\bqr\b|\bonline\b|\bsettiman\w+|\bidee\b", t):
        prima, dopo = testo.split(":", 1)
        piatti = [re.sub(r"(?i)^(?:e |poi )", "", x.strip(" .!")) for x in re.split(r"[,;\n]", dopo)]
        piatti = [x for x in piatti if x]
        titolo = re.search(r"(?i)\bmen[uù] (?:del(?:la|lo|l['’])?|di|per (?:il|la|lo|l['’])?)\s*(.{3,40}?)(?:\s+(?:da stampare|in pdf).*)?$", prima.strip())
        return {"tipo": "menu", "titolo": _leggibile(titolo[1])[:1].upper() + _leggibile(titolo[1])[1:] if titolo else "Menu", "piatti": piatti} if 2 <= len(piatti) <= 16 and all(len(x) <= 90 for x in piatti) else None
    if re.search(r"\betichett\w+\b", t) and not altro:
        m = re.search(r"(?is)\b(?:con (?:su )?scritto|con scritta|con la scritta|che dic(?:e|ano)|con il testo|scritto|con su)\s{0,3}:?\s{0,3}[«\"“]?(.{2,200}?)[»\"”]?\s{0,3}(?:,? da stampare.*|,? grazie.*|,? per favore.*)?[.!]?$", testo.strip())
        n = re.search(r"\b(\d{1,3}) (?:\w+ )?etichett", t)
        # «etichette per i barattoli: sale, zucchero, farina»: una per nome
        nomi = [x.strip(" .!") for x in re.split(r"[,;\n]|\s+e\s+", testo.split(":", 1)[1])] if not m and not n and testo.count(":") == 1 and re.search(r"\betichett\w+ (?:da stampare )?(?:per|dei|delle|degli|da (?:attaccare|mettere))\b", t) else []
        nomi = [x[:1].upper() + x[1:] for x in nomi if x]
        if 2 <= len(nomi) <= 65 and all(len(x) <= 40 and len(x.split()) <= 4 for x in nomi) and not re.search(r"\bqr\b|\blogo\b|\bfoto\b|\bcolor\w+|\bdisegn\w+", t):
            return {"tipo": "etichette", "testi": nomi, "quante": len(nomi)}
        if not m or re.search(r"\bqr\b|\bnome di ogn|\blogo\b|\bfoto\b|\bnumer\w+ progress", t):
            return None
        return {"tipo": "etichette", "testi": [m[1].strip()], "quante": min(240, int(n[1])) if n else 24}
    if re.search(r"\b(?:grafic[oi]|diagramma a (?:torta|barre|colonne)|istogramma)\b", t) and not altro and not re.search(r"\bscaric\w+|\bpdf\b", t):
        m = re.search(r"(?is)(?:graf|diagr|istogr).{0,120}?:\s*(.{5,700})$", testo) or re.search(r"(?is)(?:graf|diagr|istogr)\w{0,20}[^\d]{0,60}? con (.{5,700})$", testo)
        voci, unita = voci_dette(m[1]) if m else ([], "")
        if len(voci) < 2:
            return None
        titolo = re.search(r"(?is)(?:grafico|istogramma|diagramma)(?: a \w+| \w+iamo)?\s+(?:delle|dei|degli|del|della|dell['’]|di|con le|con i|su|sulle|sui)\s*([^:]{3,60}):", testo)
        if not unita and re.search(r"\bspes\w+|\bcost\w+|\beuro\b|\bstipend\w+|\bguadagn\w+|\bincass\w+|\bbollett\w+", t):
            unita = "€"
        tipo = "torta" if "torta" in t else "linee" if re.search(r"\blinee?\b|\bandament\w+|\bnel tempo\b", t) or len(voci) > 3 and all(_TEMPO.match(n) for n, _x in voci) and "barre" not in t and "istogramma" not in t else "barre"
        return {"tipo": "grafico", "come": tipo, "voci": voci, "unita": unita, "titolo": (titolo[1].strip()[:1].upper() + titolo[1].strip()[1:]) if titolo else ""}
    return None


def domanda_parole(c: dict) -> list[dict]:
    """Le parole le sa l'AI: una per riga, con la definizione."""
    servono = c["quante"] + 8
    if c.get("parole"):
        return [{"role": "system", "content": "Scrivi definizioni per un cruciverba in italiano. Vere, e senza la parola dentro."},
                {"role": "user", "content": f"Una definizione per ognuna di queste parole, nessuna esclusa: {', '.join(c['parole'])}.\nUna per riga, cosi':\nPAROLA: definizione corta, al massimo 9 parole\nNient'altro."}]
    bimbi = " Le legge un bambino: parole facili, frasi corte." if c.get("bimbi") else ""
    return [{"role": "system", "content": "Scrivi parole e definizioni per un cruciverba in italiano. Solo parole vere, scritte giuste, e definizioni vere."},
            {"role": "user", "content": f"{servono} parole italiane singole{' sul tema «' + c['tema'][:80] + '»' if c.get('tema') else ' di uso comune'}, da 3 a 11 lettere, di lunghezza diversa, tutte differenti, senza spazi e senza sigle.{bimbi}\n"
             "Una per riga, cosi':\nPAROLA: definizione corta, al massimo 9 parole, che non contiene la parola\nNient'altro."}]


def fatto(c: dict, parole: list[tuple[str, str]] | None = None) -> tuple[list[tuple[str, str, bytes]], str]:
    """([(nome, tipo, dati)], la frase per l'utente): prima l'immagine da vedere, poi il PDF da stampare. ValueError se non viene."""
    if c["tipo"] == "foglio":
        from . import fogli_da_scrivere
        return fogli_da_scrivere.fatto(c)
    if c["tipo"] == "dettato":
        from . import file_dettato
        return file_dettato.fatto(c)
    if c["tipo"] == "grafico":
        png = grafico(c["voci"], c.get("come", ""), c.get("titolo", ""), c.get("unita", ""))
        tot = sum(x for _n, x in c["voci"])
        return [("Grafico.png", "image/png", png)], "Ecco il grafico." + (f" In tutto sono **{scritto(tot, c.get('unita', ''))}**." if c.get("come") != "linee" and min(x for _n, x in c["voci"]) >= 0 else "")
    if c["tipo"] == "biglietti":
        uno, foglio = fogli_biglietti(c["nome"], c["mestiere"], c["contatti"])
        return [("Biglietto da visita.png", "image/png", in_png(uno, 1200)), ("Biglietti da visita.pdf", "application/pdf", in_pdf(_uno(foglio)))], \
            "Ecco il biglietto da visita. Nel PDF ce ne sono dieci per foglio, 85 × 55 millimetri, coi segni per ritagliarli: stampa «a dimensione reale» su cartoncino. L'immagine qui sotto la puoi mandare così com'è."
    if c["tipo"] == "calendario":
        fogli = fogli_calendario(c["anno"], c["mesi"])
        nome = f"Calendario {_MESI[c['mesi'][0] - 1] + ' ' if len(c['mesi']) == 1 else ''}{c['anno']}"
        detto = f"Ecco il calendario di {_MESI[c['mesi'][0] - 1]} {c['anno']}, con le feste in rosso e lo spazio per scrivere." if len(c["mesi"]) == 1 else f"Ecco il calendario del {c['anno']}: una pagina per mese, con le feste in rosso e lo spazio per scrivere."
    elif c["tipo"] == "cartello":
        fogli, nome, detto = _uno(foglio_cartello(c["scritta"])), "Cartello", "Ecco il cartello, un A4 in orizzontale con la scritta più grande possibile."
    elif c["tipo"] == "attestato":
        fogli, nome, detto = _uno(foglio_attestato(c["nome"], c["per"], c["che"])), f"Attestato {_leggibile(c['nome'])}", f"Ecco l'attestato per {_leggibile(c['nome'])}, un A4 in orizzontale. Data e firma le metti tu a penna."
    elif c["tipo"] == "menu":
        fogli, nome, detto = _uno(foglio_menu(c["titolo"], c["piatti"])), "Menu", "Ecco il menu, un foglio A4 pronto da stampare."
    elif c["tipo"] == "avviso":
        invito = c["che"] == "invito"
        fogli, nome = _uno(foglio_avviso("Sei invitato!" if invito else "", c["titolo"], c["righe"])), c["che"].capitalize()
        detto = f"Ecco {'l’invito' if invito else 'il volantino' if c['che'] == 'volantino' else 'la locandina'}: il PDF è un A4 da stampare, l'immagine la puoi mandare così com'è. Ho usato solo quello che mi hai scritto."
    elif c["tipo"] == "segnaposto":
        fogli, nome = fogli_segnaposto(c["nomi"]), "Segnaposto"
        detto = f"Ecco {len(c['nomi'])} segnaposto, otto per foglio. Ritagliali lungo i bordi e piegali a metà sul tratteggio: il nome si legge da tutti e due i lati."
    elif c["tipo"] == "tombola":
        fogli, nome = fogli_tombola(c["quante"]), "Cartelle della tombola"
        detto = f"Ecco {'la cartella' if c['quante'] == 1 else str(c['quante']) + ' cartelle, tutte diverse'}: 15 numeri, cinque per fila, come quelle vere. Stampale e ritagliale."
    elif c["tipo"] == "sudoku":
        fogli = fogli_sudoku(c["quanti"], c["livello"])
        nome, detto = "Sudoku", (f"Ecco {'il sudoku' if c['quanti'] == 1 else str(c['quanti']) + ' sudoku'}, livello {c['livello']}: ognuno ha una soluzione sola, e {'sta' if c['quanti'] == 1 else 'le soluzioni stanno'} nell'ultima pagina."
                                 if c["quanti"] > 1 else f"Ecco il sudoku, livello {c['livello']}: ha una soluzione sola, che trovi nella seconda pagina.")
    elif c["tipo"] == "cruciverba":
        fogli, n = fogli_cruciverba(parole or [], c.get("tema", ""), c["quante"])
        nome, detto = "Cruciverba", f"Ecco il cruciverba, con {n} parole che si incrociano davvero. La soluzione è nella seconda pagina."
    elif c["tipo"] == "nascoste":
        fogli, n = fogli_nascoste(c.get("parole") or [p for p, _d in (parole or [])][:c["quante"]], c.get("tema", ""))
        nome, detto = "Trova le parole", f"Ecco lo schema con {n} parole da trovare: in orizzontale, in verticale e in diagonale. La soluzione è nella seconda pagina."
    else:
        fogli, per = fogli_etichette(c["testi"], c["quante"], 14)
        nome, detto = "Etichette", f"Ecco {'le ' + str(c['quante']) + ' etichette' if len(c['testi']) == 1 else 'le etichette'}, {'tutte in un foglio A4' if len(fogli) == 1 else f'{per} per foglio A4'}, coi segni leggeri dove tagliare. Stampa «a dimensione reale», senza adattare alla pagina."
    return [(nome + ".png", "image/png", in_png(fogli.prima)), (nome + ".pdf", "application/pdf", in_pdf(fogli))], detto
