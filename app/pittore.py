"""Il pittore di Jack: dalla foto ai movimenti della matita. Non tocca il PC: il mouse lo muove disegno.py.

Come una mano vera, ma piu' svelta (misurato sul Paint di Windows 11 il 23/12/2026):
- cambiare colore costa mezzo secondo, un punto di una linea continua un millesimo, alzare la matita quindici;
- quindi tanti colori (fino a 250), punta di un pixel e linee lunghe che scendono a serpentina senza alzarsi mai.
Prima (24 colori, quadretti da 5 pixel, ogni riga un tratto a parte) i disegni venivano sgranati e coi colori sbagliati.

Il giro: tavolozza() sceglie i colori della foto, scegli() decide pixel per pixel quale colore usare spendendo pochi
tratti, passate() fa passare un colore anche dove dipingera' un altro dopo (come fa un pittore coi fondi), percorsi()
cuce i tratti in linee continue. Si parte sempre da com'e' la tela adesso: cosi' lo stesso codice fa l'abbozzo, i
particolari, il cambio di qualita' a meta' lavoro e i ritocchi finali.

Solo Pillow e libreria standard: gira dentro Jack.exe, dove numpy non c'e'."""
from __future__ import annotations

import re
from array import array
from bisect import bisect_left
from itertools import accumulate

LASCIA = 255          # «qui la tela va bene com'e'»: la matita non ci passa
MASSIMO_COLORI = 250  # il numero di un colore sta in un byte, e 255 e' LASCIA
PESO_COLORE = 0.8     # quanto conta la tinta rispetto alla luce (l'occhio e' piu' fine sulla luce)

# Quanto ci mette il Paint vero (secondi): un punto di una linea, alzare la matita, cambiare colore.
PUNTO, ALZA, CAMBIO = 0.00105, 0.015, 0.55

# livello -> (colori, quanto «costa» un tratto: di meno = piu' particolari, minuti al massimo, pixel di tela al massimo).
# Prove del 23/12 su quattro foto (tela 1046x655), con l'errore che vede l'occhio: basso 2,5-2,9 in 2-4 minuti (meglio
# del vecchio «alto», 14 minuti), medio 1,9 in 4-6, alto 1,3 in 8-12, massimo 1,0 in 13-20. Sotto 2 e' quasi la foto.
LIVELLI = {"basso": (96, 100.0, 4, 900_000), "medio": (150, 40.0, 7, 900_000), "alto": (250, 9.0, 13, 900_000),
           "massimo": (250, 2.5, 40, 4_000_000)}
# I minuti che dice il pulsante (disegni_chat.py) e quanto puo' calare il costo di un tratto: una foto semplice finirebbe molto
# prima, e il tempo che avanza si usa per altri particolari. Prova del 23/12, un cielo sfumato con «alto»: da 3,7 a 8,5 minuti,
# un quinto di errore in meno e niente strisce. «medio» non scende sotto 15: con 8 veniva meglio di «alto».
PROMESSI = {"medio": (5, 15.0), "alto": (10, 2.5)}
ABBOZZO = (14, 60.0)  # colori e costo di un tratto dell'abbozzo, fatto con la punta grossa
ISOLATO = 6.0         # un tratto senza niente dello stesso colore sopra vuol dire alzare la matita: costa di piu'

_PEZZI = re.compile(rb"(.)\1*", re.S)


# ------------------------------------------------------------------ i colori come li vede l'occhio

_LUCE = [(v / 255 / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4) for v in range(256)]


def _luce(v: float) -> float:
    i = int(v)
    f = v - i
    return _LUCE[i] if not f or i >= 255 else _LUCE[i] * (1 - f) + _LUCE[i + 1] * f


def _curva(t: float) -> float:
    return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116


def lab(rgb) -> tuple[float, float, float]:
    """Luce, rosso-verde, giallo-blu (CIE Lab, bianco D50 come in Pillow): qui le distanze somigliano a quelle che vediamo."""
    r, g, b = _luce(rgb[0]), _luce(rgb[1]), _luce(rgb[2])
    x = _curva((0.4360747 * r + 0.3850649 * g + 0.1430804 * b) / 0.96422)
    y = _curva(0.2225045 * r + 0.7168786 * g + 0.0606169 * b)
    z = _curva((0.0139322 * r + 0.0971045 * g + 0.7141733 * b) / 0.82521)
    return 116 * y - 16, 500 * (x - y), 200 * (y - z)


def _pesato(rgb) -> tuple[float, float, float]:
    luce, a, b = lab(rgb)
    return luce, a * PESO_COLORE, b * PESO_COLORE


_TRASFORMA: list = []


def _canali(im):
    """La foto in tre immagini (luce, a, b) fatte da Pillow; senza littlecms si contano una per una."""
    from PIL import Image
    if not _TRASFORMA:
        try:
            from PIL import ImageCms
            _TRASFORMA.append(ImageCms.buildTransform(ImageCms.createProfile("sRGB"), ImageCms.createProfile("LAB"),
                                                      "RGB", "LAB"))
        except Exception:  # noqa: BLE001 - un Pillow senza littlecms
            _TRASFORMA.append(None)
    if _TRASFORMA[0] is not None:
        from PIL import ImageCms
        return ImageCms.applyTransform(im, _TRASFORMA[0]).split()
    k = _numeri(im, 6)
    voci = {x: lab(_colore(x, 6)) for x in set(k)}
    righe = [{x: min(255, max(0, round(v[0] * 2.55))) for x, v in voci.items()}]
    righe += [{x: min(255, max(0, round(v[i] + 128))) for x, v in voci.items()} for i in (1, 2)]
    return tuple(Image.frombytes("L", im.size, bytes(map(r.__getitem__, k))) for r in righe)


def _numeri(im, bit: int = 6) -> array:
    """Per ogni pixel un numero solo: il suo colore, arrotondato a «bit» bit per canale."""
    if bit < 8:
        im = im.point([(v >> (8 - bit)) << (8 - bit) for v in range(256)] * 3)
    a = array("I")
    a.frombytes(im.convert("RGBX").tobytes())
    return a


def _colore(k: int, bit: int = 6) -> tuple[int, int, int]:
    mezzo = 1 << (7 - bit) if bit < 8 else 0
    return (k & 255) + mezzo, (k >> 8 & 255) + mezzo, (k >> 16 & 255) + mezzo


class _Vicino:
    """Il colore piu' vicino fra tanti senza guardarli tutti: in ordine di luce, dal piu' simile in fuori."""

    def __init__(self, colori: list):
        self.ordine = sorted(range(len(colori)), key=lambda i: colori[i][0])
        self.colori = [colori[i] for i in self.ordine]
        self.luci = [c[0] for c in self.colori]

    def __call__(self, y: float, u: float, v: float) -> int:
        colori, n = self.colori, len(self.colori)
        su = bisect_left(self.luci, y)
        giu = su - 1
        meglio, quale = 1e18, 0
        while su < n or giu >= 0:
            if su < n:
                a, b, c = colori[su]
                q = (y - a) * (y - a)
                if q < meglio:
                    q += (u - b) * (u - b) + (v - c) * (v - c)
                    if q < meglio:
                        meglio, quale = q, su
                    su += 1
                else:
                    su = n
            if giu >= 0:
                a, b, c = colori[giu]
                q = (y - a) * (y - a)
                if q < meglio:
                    q += (u - b) * (u - b) + (v - c) * (v - c)
                    if q < meglio:
                        meglio, quale = q, giu
                    giu -= 1
                else:
                    giu = -1
        return self.ordine[quale]


def _indici(im, vicino) -> bytes:
    """Per ogni pixel il colore piu' vicino della tavolozza. Col colore preciso del pixel: arrotondandolo, una tinta piatta
    (l'asfalto, lo sfondo di un logo) prendeva quello accanto anche se il suo c'era."""
    for bit in (8, 7, 6):
        numeri = _numeri(im, bit)
        diversi = set(numeri)
        if len(diversi) <= 250_000:
            break
    tabella = {x: vicino(*_pesato(_colore(x, bit))) for x in diversi}
    return bytes(map(tabella.__getitem__, numeri))


def tavolozza(im, quanti: int, giri: int = 4, campioni: int = 90_000, celle: int = 9_000) -> list[tuple]:
    """I colori da usare: tanti dove l'occhio li distingue (i cieli e le carrozzerie lisce, dove i gradini si vedono),
    e un posto anche per quelli piccoli ma diversi da tutti (un faro, una scritta)."""
    from PIL import Image, ImageChops, ImageFilter
    quanti = max(2, min(MASSIMO_COLORI, int(quanti)))
    passo = max(1, int((im.width * im.height / campioni) ** 0.5))
    piccola = im.resize((max(1, im.width // passo), max(1, im.height // passo)), Image.NEAREST)
    grigi = im.convert("L")
    mosso = ImageChops.difference(grigi.filter(ImageFilter.MaxFilter(5)), grigi.filter(ImageFilter.MinFilter(5)))
    mosso = mosso.filter(ImageFilter.BoxBlur(2)).resize(piccola.size, Image.NEAREST).tobytes()
    pesi = [3 if v < 14 else 2 if v < 28 else 1 for v in range(256)]
    conta: dict[int, int] = {}
    for x, v in zip(_numeri(piccola, 8), mosso):
        conta[x] = conta.get(x, 0) + pesi[v]
    gruppi: dict[int, list] = {}
    for bit in (7, 6, 5, 4):  # colori quasi uguali insieme, finche' non sono abbastanza pochi da contarli in fretta
        gruppi = {}
        maschera = (256 - (1 << (8 - bit))) * 0x010101
        for x, n in conta.items():
            g = gruppi.get(x & maschera)
            if g is None:
                g = gruppi[x & maschera] = [0, 0, 0, 0]
            g[0] += n
            g[1] += (x & 255) * n
            g[2] += (x >> 8 & 255) * n
            g[3] += (x >> 16 & 255) * n
        if len(gruppi) <= celle:
            break
    punti = []
    for n, r, g, b in gruppi.values():
        rgb = (r / n, g / n, b / n)
        punti.append((*_pesato(rgb), n ** 0.75, rgb))
    if len(punti) <= quanti:
        return list(dict.fromkeys(tuple(round(v) for v in p[4]) for p in punti))
    # Si parte dal colore piu' usato e si aggiunge ogni volta quello che manca di piu'...
    punti.sort(key=lambda p: -p[3])
    centri = [punti[0][:3]]
    distanze = [1e18] * len(punti)
    for _ in range(quanti - 1):
        a, b, c = centri[-1]
        massimo, quale = -1.0, 0
        for i, p in enumerate(punti):
            d = distanze[i]
            q = p[0] - a
            q *= q
            if q < d:
                t = p[1] - b
                q += t * t
                t = p[2] - c
                q += t * t
                if q < d:
                    distanze[i] = d = q
            d *= p[3]
            if d > massimo:
                massimo, quale = d, i
        centri.append(punti[quale][:3])
    # ...poi ogni colore si sposta in mezzo ai pixel che gli toccano.
    somme: list = []
    for _ in range(giri):
        somme = [[0.0] * 7 for _ in centri]
        vicino = _Vicino(centri)
        for y, u, v, w, (r, g, b) in punti:
            s = somme[vicino(y, u, v)]
            s[0] += w
            s[1] += y * w
            s[2] += u * w
            s[3] += v * w
            s[4] += r * w
            s[5] += g * w
            s[6] += b * w
        centri = [(s[1] / s[0], s[2] / s[0], s[3] / s[0]) if s[0] else centri[i] for i, s in enumerate(somme)]
    return list(dict.fromkeys(tuple(min(255, max(0, round(s[i] / s[0]))) for i in (4, 5, 6)) for s in somme if s[0]))


# ------------------------------------------------------------------ quale colore in ogni punto

def scegli(im, tela, colori: list, costo: float, isolato: float = ISOLATO) -> bytes:
    """Per ogni pixel il numero del colore da dipingere (o LASCIA), riga dopo riga: si cerca la somma piu' piccola fra
    l'errore che resta e il costo dei tratti. «tela» e' com'e' adesso il foglio. Un tratto che continua lo stesso colore
    della riga sopra costa poco (la matita scende e basta), uno isolato di piu'."""
    from PIL import ImageChops
    w, h = im.size
    pesati = [_pesato(c) for c in colori]
    indici = _indici(im, _Vicino(pesati))
    ch = _canali(im)
    Y, U, V = (c.tobytes() for c in ch)
    dY, dU, dV = (ImageChops.difference(a, b).tobytes() for a, b in zip(ch, _canali(tela)))
    luce = [v / 2.55 for v in range(256)]
    tinta = [(v - 128) * PESO_COLORE for v in range(256)]
    luce1, tinta1 = luce.__getitem__, tinta.__getitem__
    luce2, tinta2 = [v * v for v in luce].__getitem__, [v * v for v in tinta].__getitem__
    dluce, dtinta = [(v / 2.55) ** 2 for v in range(256)].__getitem__, [(v * PESO_COLORE) ** 2 for v in range(256)].__getitem__

    def somma(a, b, c):
        return a + b + c

    fuori = bytearray(w * h)
    sopra = bytes((LASCIA,)) * w
    solo = costo * isolato
    for riga in range(h):
        i0 = riga * w
        i1 = i0 + w
        quali, ry, ru, rv = indici[i0:i1], Y[i0:i1], U[i0:i1], V[i0:i1]
        sy = [0, *accumulate(map(luce1, ry))]
        su = [0, *accumulate(map(tinta1, ru))]
        sv = [0, *accumulate(map(tinta1, rv))]
        quadrati = [0, *accumulate(map(somma, map(luce2, ry), map(tinta2, ru), map(tinta2, rv)))]
        resta = [0, *accumulate(map(somma, map(dluce, dY[i0:i1]), map(dtinta, dU[i0:i1]), map(dtinta, dV[i0:i1])))]
        pezzi = [(m.start(), m.end()) for m in _PEZZI.finditer(quali)]
        tinte = [quali[a] for a, _ in pezzi]
        prima = {LASCIA: 0.0}   # con quale colore si arriva fin qui -> quanto e' costato
        minimo, chi = 0.0, LASCIA
        indietro = []
        for j, (a, b) in enumerate(pezzi):
            n = b - a
            my, mu, mv = (sy[b] - sy[a]) / n, (su[b] - su[a]) / n, (sv[b] - sv[a]) / n
            base = quadrati[b] - quadrati[a] - n * (my * my + mu * mu + mv * mv)
            qui_sopra = sopra[a:b]
            prove = {qui_sopra[0], qui_sopra[-1], qui_sopra[n >> 1], chi}
            prove.update(tinte[j - 2 if j > 1 else 0:j + 3])
            prove.discard(LASCIA)
            errore = resta[b] - resta[a]
            v = prima[LASCIA]
            if minimo <= v:
                ora, da = {LASCIA: minimo + errore}, {LASCIA: chi}
            else:
                ora, da = {LASCIA: v + errore}, {LASCIA: LASCIA}
            meglio, quale = ora[LASCIA], LASCIA
            for k in prove:
                p, q, s = pesati[k]
                p -= my
                q -= mu
                s -= mv
                e = base + n * (p * p + q * q + s * s)
                nuovo = minimo + (costo if k in qui_sopra else solo)
                v = prima.get(k, 1e18)
                if v <= nuovo:
                    e += v
                    da[k] = k
                else:
                    e += nuovo
                    da[k] = chi
                ora[k] = e
                if e < meglio:
                    meglio, quale = e, k
            indietro.append(da)
            prima, minimo, chi = ora, meglio, quale
        k = chi
        for j in range(len(pezzi) - 1, -1, -1):
            a, b = pezzi[j]
            fuori[i0 + a:i0 + b] = bytes((k,)) * (b - a)
            k = indietro[j][k]
        sopra = bytes(fuori[i0:i1])
    return bytes(fuori)


# ------------------------------------------------------------------ in che ordine, e senza alzare la matita

def passate(scelta: bytes, w: int, h: int) -> tuple[list, list, bytes]:
    """L'ordine dei colori e, per ognuno, i tratti [riga, da, a, libero da, libero fino a]: fra i due «liberi» la matita
    puo' passare, perche' li' dipingera' un colore che viene dopo. Prima i colori fatti di pezzetti corti (hanno ancora
    tutta la tela libera), per ultimi quelli delle zone grandi. Terzo valore: per ogni pixel il turno del suo colore
    (0 = non toccare)."""
    righe = []
    pezzi, area = [0] * 256, [0] * 256
    for r in range(h):
        riga = [(m.start(), m.end() - 1, m.group(1)[0]) for m in _PEZZI.finditer(scelta[r * w:(r + 1) * w])]
        righe.append(riga)
        for a, b, c in riga:
            pezzi[c] += 1
            area[c] += b - a + 1
    ordine = sorted((c for c in range(LASCIA) if pezzi[c]), key=lambda c: area[c] / pezzi[c])
    turno = [-1] * 256
    for i, c in enumerate(ordine):
        turno[c] = i
    strati: list[list] = [[] for _ in ordine]
    for y, riga in enumerate(righe):
        aperti: list = []
        fine = -1
        for a, b, c in riga:
            o = turno[c]
            while aperti and aperti[-1][0] > o:
                aperti.pop()[1][4] = a - 1
            if o < 0:
                fine = b
            elif aperti and aperti[-1][0] == o:
                aperti[-1][1][2] = b     # lo stesso colore dopo un'isola che si dipinge dopo: un tratto solo
            else:
                t = [y, a, b, (aperti[-1][1][2] if aperti else fine) + 1, -1]
                strati[o].append(t)
                aperti.append((o, t))
        for _, t in aperti:
            t[4] = riga[-1][1]
    return ordine, strati, scelta.translate(bytes(t + 1 if t >= 0 else 0 for t in turno))


def percorsi(strato: list, turno: int, mappa: bytes, w: int, h: int, salto: int = 40, massimo: int = 600) -> list:
    """I tratti di un colore cuciti in linee continue: finito un tratto si scende (o si sale) al piu' comodo fra quelli
    vicini, passando solo dove la tela e' ancora libera. Ritorna liste di punti (x, y)."""
    per_riga: dict[int, list] = {}
    for t in strato:
        per_riga.setdefault(t[0], []).append(t)
    destre = {y: [t[4] for t in tr] for y, tr in per_riga.items()}
    si_no = bytes(49 if v >= turno else 48 for v in range(256))
    libere: dict[int, int] = {}   # riga -> un numero con un bit per colonna: 1 = ci si passa
    ultimo = w - 1
    linee = []

    def riga_libera(y: int) -> int:
        m = libere.get(y)
        if m is None:
            m = libere[y] = int(mappa[y * w:y * w + w].translate(si_no), 2)
        return m

    def arriva(x: int, y: int, t: list, yy: int, strada: int):
        """Da (x, y) al tratto t sulla riga yy, passando per le colonne «strada»: (punti in piu', quali punti, dove finisce)."""
        comune = strada & (((1 << (t[4] - t[3] + 1)) - 1) << (ultimo - t[4]))
        if not comune:
            return None
        lungo = 0 if t[1] == t[2] else 1
        meglio = None
        for capo, altro in ((t[1], t[2]), (t[2], t[1])):
            sin, des = (x, capo) if x < capo else (capo, x)
            tutte = ((1 << (des - sin + 1)) - 1) << (ultimo - des)
            if comune & tutte == tutte:            # in diagonale, un punto solo
                return 1 + lungo, ((capo, yy),), altro
            if meglio is None and comune >> (ultimo - capo) & 1:
                meglio = 2 + lungo, ((capo, y), (capo, yy)), altro
        if meglio:
            return meglio
        if comune >> (ultimo - x) & 1:
            colonna = x
        else:                                       # la colonna libera piu' vicina a dove siamo
            a_sinistra, a_destra = comune >> (ultimo - x), comune & ((1 << (ultimo - x)) - 1)
            colonna = None
            if a_sinistra:
                colonna = x - ((a_sinistra & -a_sinistra).bit_length() - 1)
            if a_destra:
                z = ultimo - (a_destra.bit_length() - 1)
                if colonna is None or z - x < x - colonna:
                    colonna = z
        vicino, lontano = (t[1], t[2]) if abs(colonna - t[1]) <= abs(colonna - t[2]) else (t[2], t[1])
        prima = ((colonna, y),) if colonna != x else ()
        return 3 + len(prima), (*prima, (colonna, yy), (vicino, yy)), lontano

    for y0 in sorted(per_riga):
        while per_riga[y0]:
            t = per_riga[y0].pop(0)
            destre[y0].pop(0)
            x = t[2]
            punti = [(t[1], y0), (x, y0)]
            while len(punti) < massimo:
                y = t[0]
                scelto, costo = None, 6
                for verso in (1, -1):
                    strada = ((1 << (t[4] - t[3] + 1)) - 1) << (ultimo - t[4])
                    limite, d, yy = salto, 0, y
                    while d < limite and strada:
                        d += 1
                        yy += verso
                        if not 0 <= yy < h:
                            break
                        tratti = per_riga.get(yy)
                        if tratti:
                            i = bisect_left(destre[yy], t[3])
                            while i < len(tratti) and tratti[i][3] <= t[4]:
                                come = arriva(x, y, tratti[i], yy, strada)
                                if come and come[0] < costo:
                                    costo, scelto = come[0], (come, yy, i)
                                    limite = min(limite, d + 2)
                                if costo <= 2:
                                    break
                                i += 1
                            if costo <= 1 or (costo == 2 and d == 1):
                                break
                        strada &= riga_libera(yy)
                    if costo <= 2:
                        break
                if not scelto:
                    break
                (_, via, x), yy, i = scelto
                t = per_riga[yy].pop(i)
                destre[yy].pop(i)
                punti.extend(via)
                if punti[-1] != (x, yy):
                    punti.append((x, yy))
            linee.append(punti)
    return linee


# ------------------------------------------------------------------ il piano intero

def _immagine(scelta: bytes, colori: list, tela):
    """Come deve venire il foglio: i colori scelti, e dove c'e' LASCIA la tela di prima."""
    from PIL import Image
    m = Image.frombytes("P", tela.size, scelta)
    piatta = [v for c in colori for v in c]
    m.putpalette(piatta + [0] * (768 - len(piatta)))
    lascia = Image.frombytes("L", tela.size, scelta.translate(bytes(255 if v == LASCIA else 0 for v in range(256))))
    return Image.composite(tela, m.convert("RGB"), lascia)


def _da_scelta(scelta: bytes, colori: list, tela) -> dict:
    w, h = tela.size
    ordine, strati, mappa = passate(scelta, w, h)
    linee = [percorsi(s, i, mappa, w, h) for i, s in enumerate(strati, 1)]
    return {"w": w, "h": h, "colori": colori, "scelta": scelta, "mappa": mappa, "voluto": _immagine(scelta, colori, tela),
            "strati": [{"colore": "#%02X%02X%02X" % tuple(colori[c]), "linee": li} for c, li in zip(ordine, linee)],
            "tratti": sum(map(len, strati)), "punti": sum(len(p) for li in linee for p in li),
            "alzate": sum(map(len, linee))}


def durata(piano: dict, da: int = 0, velocita: float = 1.0) -> float:
    """Secondi che servono per gli strati da «da» in poi, col passo misurato su questo PC (1 = come nelle prove)."""
    strati = piano["strati"][da:]
    punti = sum(len(p) for s in strati for p in s["linee"])
    return (punti * PUNTO + sum(len(s["linee"]) for s in strati) * ALZA + len(strati) * CAMBIO) * velocita


def piano(im, tela, livello: str = "alto", velocita: float = 1.0, cella: int = 1) -> dict:
    """Il piano per portare il foglio da «tela» a «im» (stessa misura): se con quel livello ci si mette troppo, i tratti
    diventano piu' cari e se ne fanno di meno, finche' non si sta nei minuti del livello; se avanza tempo, il contrario.
    «cella»: quanti pixel e' grossa la punta, se un Paint non arriva a quella da uno."""
    from PIL import Image
    quanti, costo, minuti, _ = LIVELLI[livello]
    if cella > 1:
        im, tela = (x.resize((max(1, x.width // cella), max(1, x.height // cella)), Image.BOX) for x in (im, tela))
    # Su un PC lento cambiare colore costa caro: al massimo quattro decimi del tempo, il resto sono i tratti.
    colori = tavolozza(im, min(quanti, max(24, int(minuti * 60 * 0.4 / (CAMBIO * velocita)))))
    fatto: dict = {}
    for _ in range(4):
        fatto = _da_scelta(scegli(im, tela, colori, costo), colori, tela)
        dura = durata(fatto, 0, velocita)
        if dura <= minuti * 60 * 1.05:
            break
        costo *= max(1.3, (dura / (minuti * 60 * 0.88)) ** 1.1)   # quel tanto che basta: di piu' butterebbe via particolari
    promessi, minimo = PROMESSI.get(livello, (0, costo))
    usato = durata(fatto, 0, velocita) / max(1, promessi * 60)
    if costo > minimo and usato < 0.75:  # un giro in piu' e basta: su una foto con la grana ognuno sono cinque secondi
        fine = _da_scelta(scegli(im, tela, colori, max(minimo, costo * (usato / 0.85) ** 1.1)), colori, tela)
        if durata(fine, 0, velocita) < promessi * 60 * 1.1:
            fatto = fine
    if cella > 1:
        _allarga(fatto, cella, cella // 2, cella // 2)
    return fatto


def allarga_bordo(im, dentro: tuple):
    """I pixel fuori da «dentro» (x0, y0, x1, y1) prendono il colore di quello piu' vicino dentro: sul bordo del foglio la matita
    non puo' partire, ci arriva da li', e cosi' passa sempre su pixel dello stesso colore."""
    from PIL import Image
    (x0, y0, x1, y1), (w, h) = dentro, im.size
    im = im.copy()
    for da, dove in (((0, y0, w, y0 + 1), (0, 0, w, y0)), ((0, y1 - 1, w, y1), (0, y1, w, h)),
                     ((x0, 0, x0 + 1, h), (0, 0, x0, h)), ((x1 - 1, 0, x1, h), (x1, 0, w, h))):
        if dove[0] < dove[2] and dove[1] < dove[3]:
            im.paste(im.crop(da).resize((dove[2] - dove[0], dove[3] - dove[1]), Image.NEAREST), dove[:2])
    return im


def _allarga(fatto: dict, cella: int, sx: int, sy: int) -> None:
    """I punti dalla griglia piccola ai pixel della tela."""
    for s in fatto["strati"]:
        s["linee"] = [[(sx + x * cella, sy + y * cella) for x, y in p] for p in s["linee"]]


def abbozzo(im, passo: int) -> dict:
    """Il primo giro, con la punta grossa «passo» pixel: in una ventina di secondi il quadro c'e' gia' tutto. I punti sono
    gia' in pixel della tela."""
    from PIL import Image
    cella = max(1, passo - 1)  # le righe si sovrappongono di un pixel: la punta e' tonda
    w, h = max(1, im.width // cella), max(1, im.height // cella)
    piccola = im.resize((w, h), Image.BOX)
    colori = tavolozza(piccola, ABBOZZO[0])
    fatto = _da_scelta(scegli(piccola, Image.new("RGB", (w, h), "white"), colori, ABBOZZO[1], 3.0), colori,
                       Image.new("RGB", (w, h), "white"))
    _allarga(fatto, cella, (im.width - w * cella) // 2 + cella // 2, (im.height - h * cella) // 2 + cella // 2)
    return fatto


def diversi(visto, voluto, dove=None, soglia: int = 10):
    """I pixel del foglio che non sono come devono: un'immagine bianca dove e' sbagliato (solo dentro «dove»), e quanti."""
    from PIL import ImageChops
    r, g, b = ImageChops.difference(visto, voluto).split()
    m = ImageChops.lighter(ImageChops.lighter(r, g), b).point([255 if v > soglia else 0 for v in range(256)])
    if dove is not None:
        m = ImageChops.darker(m, dove)
    return m, m.histogram()[255]


def dove_turno(piano_: dict, turno: int):
    """La maschera (bianco = si') dei pixel dipinti dal colore numero «turno» (1, 2, ...)."""
    from PIL import Image
    return Image.frombytes("L", (piano_["w"], piano_["h"]),
                           piano_["mappa"].translate(bytes(255 if v == turno else 0 for v in range(256))))


def pezzi(maschera) -> list:
    """Le linee che coprono i pixel bianchi di una maschera (e solo quelli)."""
    w, h = maschera.size
    dati = maschera.point([1 if v else 0 for v in range(256)]).tobytes()
    strato = []
    for y in range(h):
        for m in re.finditer(rb"\x01+", dati[y * w:(y + 1) * w]):
            strato.append([y, m.start(), m.end() - 1, m.start(), m.end() - 1])
    return percorsi(strato, 1, dati, w, h)


def ritocchi(piano_: dict, visto, massimo_colori: int = 40) -> dict:
    """Quello che sul foglio non e' venuto come nel piano (un tratto perso, uno sbaffo): solo quei pixel, coi colori che
    ne hanno di piu'; per gli altri si usa il piu' vicino fra quelli."""
    from PIL import Image, ImageChops
    sbagliati, quanti = diversi(visto, piano_["voluto"])
    colori, tela = list(piano_["colori"]), visto
    if not quanti:
        return {"strati": [], "sbagliati": 0}
    # Anche dove il foglio andava lasciato com'era (il bianco) puo' esserci uno sbaffo: li' serve il colore di prima.
    scelta = piano_["scelta"]
    lasciati = Image.frombytes("L", visto.size, scelta.translate(bytes(255 if v == LASCIA else 0 for v in range(256))))
    if ImageChops.darker(sbagliati, lasciati).getbbox():
        ovunque = _indici(piano_["voluto"], _Vicino([_pesato(c) for c in colori]))
        scelta = Image.composite(Image.frombytes("L", visto.size, ovunque), Image.frombytes("L", visto.size, scelta),
                                 lasciati).tobytes()
    da_fare = Image.composite(Image.frombytes("L", visto.size, scelta), Image.new("L", visto.size, LASCIA), sbagliati)
    conta = da_fare.histogram()
    tieni = sorted((c for c in range(LASCIA) if conta[c]), key=lambda c: -conta[c])[:massimo_colori]
    vicino = _Vicino([_pesato(colori[c]) for c in tieni])
    scelta = da_fare.tobytes().translate(bytes(
        v if v in tieni or v >= len(colori) or not conta[v] else tieni[vicino(*_pesato(colori[v]))] for v in range(256)))
    return {**_da_scelta(scelta, colori, tela), "sbagliati": quanti}


def rendi(piano_: dict, tela=None, spessore: int = 1):
    """Come viene il disegno, senza Paint (per le prove): i percorsi passati uno dopo l'altro."""
    from PIL import Image, ImageDraw
    tela = (tela or Image.new("RGB", (piano_["w"], piano_["h"]), "white")).copy()
    d = ImageDraw.Draw(tela)
    r = spessore / 2
    for s in piano_["strati"]:
        for punti in s["linee"]:
            if spessore == 1:
                if len(set(punti)) == 1:
                    d.point(punti[0], fill=s["colore"])
                else:
                    d.line(punti, fill=s["colore"])
            else:
                d.line(punti, fill=s["colore"], width=spessore, joint="curve")
                for x, y in punti:
                    d.ellipse((x - r, y - r, x + r - 1, y + r - 1), fill=s["colore"])
    return tela
