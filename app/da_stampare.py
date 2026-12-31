"""Grafici, sudoku, cruciverba, parole nascoste ed etichette: li disegna il programma (31/12/2026).

Chiesti all'AI gratuita uscivano rotti: il grafico «non so farlo», il sudoku con la soluzione sbagliata, il cruciverba con parole che non si incrociano, le etichette in un Excel.
Qui le caselle, i numeri e gli incroci li fa il programma e tornano sempre; all'AI si chiedono solo le parole e le definizioni. Un foglio e' un A4: la prima pagina si vede in chat, il PDF si stampa."""
from __future__ import annotations

import io
import math
import random
import re
import unicodedata
from pathlib import Path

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


def in_pdf(fogli: list) -> bytes:
    fuori = io.BytesIO()
    fogli[0].save(fuori, "PDF", save_all=True, append_images=fogli[1:], resolution=200, quality=90)
    return fuori.getvalue()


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
    fatti, fogli = [sudoku(numeri) for _ in range(max(1, min(8, quanti)))], []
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
    fogli, titolo = [], _leggibile(titolo)[:60]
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
    fogli, titolo, c = [], _leggibile(titolo)[:60], 1300 / lato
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

def fogli_etichette(testi: list[str], quante: int = 24) -> tuple[list, int]:
    """Fogli A4 di etichette tutte uguali, o una per testo. (fogli, quante per foglio)"""
    testi = [t for t in ("\n".join(filter(None, map(_leggibile, str(x or "").splitlines())))[:200] for x in testi) if t][:500]
    if not testi:
        raise ValueError("manca cosa scrivere sulle etichette.")
    if len(testi) == 1:
        testi = testi * max(1, min(500, quante))
    per_foglio = next((n for n in (8, 10, 14, 21, 24, 40, 65) if n >= len(testi)), 24)
    colonne = {8: 2, 10: 2, 14: 2, 21: 3, 24: 3, 40: 4, 65: 5}[per_foglio]
    righe, fogli = per_foglio // colonne, []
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


# ------------------------------------------------------------------ che cosa ha chiesto

_FAI = r"(?:fa(?:mmi|i|cci|resti)?|fammene|crea(?:mi)?|genera(?:mi)?|disegna(?:mi)?|prepara(?:mi)?|voglio|vorrei|mi serv(?:e|ono)|dammi|stampa(?:mi)?|puoi farmi|mi fai|riesci a farmi|puoi (?:fare|creare|disegnare))"
_ALTRO = re.compile(r"\b(?:come (?:si|faccio|posso|funzion\w*)|risolv\w+|aiutami|spieg\w+|regole|app|sito|gioco online|html|programma|codice|python|excel|word|foglio di calcolo|powerpoint|slide|bitcoin|azion[ei]|borsa|gantt|perche|cos e|che cos)\b")
_VOCE = re.compile(r"^(?:e |poi |con |di |per |del |della |delle |dei )*([^\d:=]{2,40}?)(?:\s*(?::|=|->)|\s+(?:sono|e|è|fa|e di))?\s*(-?(?:€ ?)?\d[\d.]*(?:,\d+)?)\s*(€|euro|eur|%|kg|km|kwh|ore|h|persone|voti|litri|punti|g|m2|mq|cm)?\s*$", re.I)
_TEMPO = re.compile(r"(?i)^(?:gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic|lun|mart|mer|gio|ven|sab|dom|sett|anno|giorno|mese|\d)")
_NUM = {"un": 1, "uno": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "dieci": 10, "dodici": 12, "quindici": 15, "venti": 20}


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


def chiesto(testo) -> dict | None:
    """«Un sudoku facile», «24 etichette con scritto…», «un grafico: affitto 700, cibo 350»: che cosa disegnare. None = non e' questo."""
    if not isinstance(testo, str) or not 8 <= len(testo.strip()) <= 900 or "/media/" in testo:
        return None
    t = _piano(testo)
    if not re.search(rf"^(?:ciao |ehi |jack |per favore |ok )*{_FAI}\b|^(?:un|una|due|tre|\d+) (?:sudoku|cruciverba|crucipuzzle|etichette|grafico)\b", t):
        return None
    altro = _ALTRO.search(t.split(":")[0][:200])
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
        sue = re.search(r"(?is)\b(?:con|usando) (?:queste |le |le seguenti )?parole\s*:?\s*([^.!?]{8,400})", testo) if not quante else None
        tema = re.search(r"(?is)\b(?:sul(?:la|le|l['’]| ?gli)?|sui|sugli|a tema|tema|su|dedicat\w+ a(?:l|lla|i)?|che parl\w+ di)\s+([^.,;:!?\n]{2,60})", testo[max(0, testo.lower().find(m[1][:6])):])
        return {"tipo": "nascoste" if nascoste else "cruciverba", "quante": min(20, max(5, int(quante[1]) if quante[1].isdigit() else _NUM[quante[1]])) if quante else 10,
                "tema": re.sub(r"(?i)\s+(?:da stampare|per (?:una?|i|mi[oa]) .*|con .*)$", "", tema[1]).strip() if tema else "",
                "parole": [p for p in re.split(r"[,;\n]|\be\b", sue[1]) if lettere(p)][:24] if sue else [],
                "bimbi": bool(re.search(r"\bbamb\w+|\bbimb\w+|\bfigli\w+|\bnipotin\w+|\b[4-9] anni|\belementar\w+|\bprimaria|\bscuola\b|\bclasse\b", t))}
    if re.search(r"\betichett\w+\b", t) and not altro:
        m = re.search(r"(?is)\b(?:con (?:su )?scritto|con scritta|con la scritta|che dic(?:e|ano)|con il testo|scritto|con su)\s*:?\s*[«\"“]?(.{2,200}?)[»\"”]?\s*(?:,? da stampare.*|,? grazie.*|,? per favore.*)?[.!]?$", testo.strip())
        n = re.search(r"\b(\d{1,3}) (?:\w+ )?etichett", t)
        if not m or re.search(r"\bqr\b|\bnome di ogn|\blogo\b|\bfoto\b|\bnumer\w+ progress", t):
            return None
        return {"tipo": "etichette", "testi": [m[1].strip()], "quante": int(n[1]) if n else 24}
    if re.search(r"\b(?:grafic[oi]|diagramma a (?:torta|barre|colonne)|istogramma)\b", t) and not altro and not re.search(r"\bscaric\w+|\bpdf\b", t):
        m = re.search(r"(?is)(?:graf|diagr|istogr).{0,120}?:\s*(.{5,700})$", testo) or re.search(r"(?is)(?:graf|diagr|istogr)\w*[^\d]{0,60}? con (.{5,700})$", testo)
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
    bimbi = " Le legge un bambino: parole facili, frasi corte." if c.get("bimbi") else ""
    return [{"role": "system", "content": "Scrivi parole e definizioni per un cruciverba in italiano. Solo parole vere, scritte giuste, e definizioni vere."},
            {"role": "user", "content": f"{servono} parole italiane singole{' sul tema «' + c['tema'][:80] + '»' if c.get('tema') else ' di uso comune'}, da 3 a 11 lettere, di lunghezza diversa, tutte differenti, senza spazi e senza sigle.{bimbi}\n"
             "Una per riga, cosi':\nPAROLA: definizione corta, al massimo 9 parole, che non contiene la parola\nNient'altro."}]


def fatto(c: dict, parole: list[tuple[str, str]] | None = None) -> tuple[list[tuple[str, str, bytes]], str]:
    """([(nome, tipo, dati)], la frase per l'utente): prima l'immagine da vedere, poi il PDF da stampare. ValueError se non viene."""
    if c["tipo"] == "grafico":
        png = grafico(c["voci"], c.get("come", ""), c.get("titolo", ""), c.get("unita", ""))
        tot = sum(x for _n, x in c["voci"])
        return [("Grafico.png", "image/png", png)], "Ecco il grafico." + (f" In tutto sono **{scritto(tot, c.get('unita', ''))}**." if c.get("come") != "linee" and min(x for _n, x in c["voci"]) >= 0 else "")
    if c["tipo"] == "sudoku":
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
        fogli, per = fogli_etichette(c["testi"], c["quante"])
        nome, detto = "Etichette", f"Ecco {'le ' + str(c['quante']) + ' etichette' if len(c['testi']) == 1 else 'le etichette'}, {'tutte in un foglio A4' if len(fogli) == 1 else f'{per} per foglio A4'}, coi segni leggeri dove tagliare. Stampa «a dimensione reale», senza adattare alla pagina."
    return [(nome + ".png", "image/png", in_png(fogli[0])), (nome + ".pdf", "application/pdf", in_pdf(fogli))], detto
