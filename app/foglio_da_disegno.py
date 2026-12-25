"""Che cosa si vede in un programma da disegno, qualunque sia: dov'e' il foglio, che segno ha lasciato il mouse, dove sono i quadratini dei colori, quanto somiglia il disegno.

Solo immagini: mouse e tastiera li muove app/disegno_ovunque.py. Gira sul PC dell'utente, dentro Jack.exe, dove numpy non c'e': Pillow e libreria standard."""
from __future__ import annotations

import re
from typing import NamedTuple

PASSO = 4                      # il foglio si cerca su una copia piccola: un pixel ogni quattro
LARGO, ALTO = 160, 120         # un foglio piu' piccolo di cosi' non serve a niente
PARTE = 0.045                  # e almeno questa parte della finestra
QUADRO = (7, 64)               # il lato di un quadratino dei colori
GRUPPO, DIVERSI, VIVACI = 6, 5, 3   # una tavolozza: almeno tanti quadratini uguali, tanti colori diversi, tanti accesi
CERTO = 26                     # quanto deve cambiare un pixel (su 255) perche' l'abbia cambiato il mouse


class Foglio(NamedTuple):
    zona: tuple        # sinistra, alto, destra, basso (dentro l'immagine; destra e basso esclusi)
    colore: tuple
    vuoto: bool        # finisce dappertutto dove finisce il suo colore: dentro non c'e' disegnato niente


class Segno(NamedTuple):
    spesso: int        # pixel
    colore: tuple      # quello che si vede in mezzo al tratto
    pieno: float       # quanta parte dello spessore e' di quel colore: una punta sfumata sta sotto 0,6


# ------------------------------------------------------------------ il foglio

def simile(img, colore, quanto: int = 4):
    """Bianco dove l'immagine e' di quel colore."""
    from PIL import Image, ImageChops
    r, g, b = ImageChops.difference(img, Image.new("RGB", img.size, tuple(colore))).split()
    return ImageChops.lighter(ImageChops.lighter(r, g), b).point([255 if v <= quanto else 0 for v in range(256)])


def cambiato(prima, dopo, soglia: int = CERTO):
    """Bianco dove le due foto sono diverse."""
    from PIL import ImageChops
    r, g, b = ImageChops.difference(prima, dopo).split()
    return ImageChops.lighter(ImageChops.lighter(r, g), b).point([255 if v > soglia else 0 for v in range(256)])


def quanti(maschera) -> int:
    return maschera.histogram()[255]


def _piu_grande(m) -> tuple[int, int, int, int]:
    """Il rettangolo piu' grande tutto bianco in una maschera."""
    w, h = m.size
    dati, altezze, migliore, area = m.tobytes(), [0] * w, (0, 0, 0, 0), 0
    for y in range(h):
        altezze = [a + 1 if v else 0 for a, v in zip(altezze, dati[y * w:(y + 1) * w])]
        pila: list[tuple[int, int]] = []       # (da dove comincia, quanto e' alto)
        for x, a in enumerate((*altezze, 0)):
            da = x
            while pila and pila[-1][1] >= a:
                da, alto = pila.pop()
                if alto * (x - da) > area:
                    area, migliore = alto * (x - da), (da, y - alto + 1, x, y + 1)
            if a:
                pila.append((da, a))
    return migliore


def _bordi(m, z: tuple) -> tuple[int, int, int, int]:
    """Il rettangolo trovato sulla copia piccola, coi bordi precisi: ogni lato si sposta in fuori finche' e' (quasi) tutto di quel colore, e al massimo di due passi: oltre c'e' altro."""
    w, h = m.size
    x0, y0, x1, y1 = z

    def piena(q: tuple) -> bool:
        return 0 <= q[0] and 0 <= q[1] and q[2] <= w and q[3] <= h and quanti(m.crop(q)) >= 0.97 * (q[2] - q[0]) * (q[3] - q[1])

    for _ in range(2 * PASSO):
        x0 -= piena((x0 - 1, y0, x0, y1))
        x1 += piena((x1, y0, x1 + 1, y1))
        y0 -= piena((x0, y0 - 1, x1, y0))
        y1 += piena((x0, y1, x1, y1 + 1))
    return x0, y0, x1, y1


def _tutto_vuoto(m, z: tuple) -> bool:
    """Appena fuori dal rettangolo il colore del foglio non c'e' piu' (o finisce la finestra)? Se da un lato continua, quel bianco e' un pezzo di un foglio con dentro qualcosa,
    o di una lavagna senza bordi."""
    x0, y0, x1, y1 = z
    w, h = m.size
    for q in ((x0, y0 - 8, x1, y0 - 2), (x0, y1 + 2, x1, y1 + 8), (x0 - 8, y0, x0 - 2, y1), (x1 + 2, y0, x1 + 8, y1)):
        q = (max(0, q[0]), max(0, q[1]), min(w, q[2]), min(h, q[3]))
        if q[2] - q[0] < 2 or q[3] - q[1] < 2:
            continue
        if quanti(m.crop(q)) > 0.25 * (q[2] - q[0]) * (q[3] - q[1]):
            return False
    return True


def fogli(img, massimo: int = 4) -> list[Foglio]:
    """I posti della finestra che possono essere un foglio, dal piu' probabile: zone grandi tutte di un colore, prima quelle bianche. Se lo sono davvero lo dice un tratto di prova."""
    from PIL import Image
    w, h = max(1, img.width // PASSO), max(1, img.height // PASSO)
    piccola = img.resize((w, h), Image.NEAREST)
    comuni = sorted(piccola.getcolors(w * h) or [], reverse=True)[:40]
    scelti: list[tuple] = []
    for n, c in comuni:
        if n < 0.02 * w * h or len(scelti) >= 7:
            break
        if all(max(abs(a - b) for a, b in zip(c, s)) > 3 for s in scelti):
            scelti.append(c)
    trovati = []
    for c in scelti:
        z = tuple(v * PASSO for v in _piu_grande(simile(piccola, c, 3)))
        if z[2] - z[0] < LARGO or z[3] - z[1] < ALTO or (z[2] - z[0]) * (z[3] - z[1]) < PARTE * img.width * img.height:
            continue
        m = simile(img, c, 3)
        z = _bordi(m, z)
        chiaro = min(c) >= 238
        trovati.append(((z[2] - z[0]) * (z[3] - z[1]) * (4.0 if chiaro else 1.0), Foglio(z, c, _tutto_vuoto(m, z))))
    return [f for _, f in sorted(trovati, key=lambda t: -t[0])[:massimo]]


# ------------------------------------------------------------------ il tratto di prova

def percorso(z: tuple, quale: int = 0) -> list[tuple[int, int]]:
    """Dove passa il tratto di prova dentro al foglio: una L rovesciata. Una linea dritta, un rettangolo o una selezione lasciano un segno diverso."""
    x0, y0, x1, y1 = z
    lungo, alto = min(80, (x1 - x0) // 4), min(56, (y1 - y0) // 4)
    x = x0 + (x1 - x0) * (30, 52, 14, 40)[quale % 4] // 100
    y = y0 + (y1 - y0) * (36, 58, 64, 20)[quale % 4] // 100
    return [(x, y), (x + lungo, y), (x + lungo, y + alto)]


def segno(prima, dopo, punti: list, z: tuple) -> Segno | None:
    """Che cosa ha lasciato il mouse passando per «punti» (due foto della stessa zona, che comincia in z[0], z[1]). None = niente, o non un tratto a mano libera."""
    (ax, ay), (bx, by), (_cx, cy) = ((x - z[0], y - z[1]) for x, y in punti)
    m = cambiato(prima, dopo)
    if not m.getbbox():
        return None
    p, d, (w, h) = m.load(), dopo.load(), m.size
    lungo, alto = bx - ax, cy - by

    def fila(x: int, y: int, dx: int, dy: int) -> list[tuple[int, int]]:
        """I punti cambiati attaccati a (x, y), di traverso al tratto."""
        vicini = next(((x + k * dx, y + k * dy) for n in range(7) for k in (n, -n) if 0 <= x + k * dx < w and 0 <= y + k * dy < h and p[x + k * dx, y + k * dy]), None)
        if not vicini:
            return []
        fuori = [vicini]
        for verso in (1, -1):
            x, y = vicini[0] + verso * dx, vicini[1] + verso * dy
            while 0 <= x < w and 0 <= y < h and p[x, y] and len(fuori) < 160:
                fuori.append((x, y))
                x, y = x + verso * dx, y + verso * dy
        return fuori

    prime = [fila(ax + round(lungo * k), ay, 0, 1) for k in (0.3, 0.45, 0.6)]
    ultime = [fila(bx, by + round(alto * k), 1, 0) for k in (0.55, 0.8)]
    if any(not f for f in prime) or not any(ultime):
        return None
    spesso = sorted(map(len, prime))[1]
    if spesso > 140:
        return None
    # Un rettangolo ha anche gli altri due lati, una selezione pure: dalla parte opposta della L non ci deve essere niente.
    if spesso < alto * 0.5:
        lato, sotto = [(ax, by + round(alto * k)) for k in (0.6, 0.8)], [(ax + round(lungo * k), cy) for k in (0.25, 0.45)]
        margine = spesso // 2 + 3
        if all(any(0 <= x + k < w and 0 <= y < h and p[x + k, y] for k in range(-margine, margine + 1)) for x, y in lato) or \
                all(any(0 <= x < w and 0 <= y + k < h and p[x, y + k] for k in range(-margine, margine + 1)) for x, y in sotto):
            return None
    mezzi = [d[f_[0]] for f_ in ([sorted(f, key=lambda q: (q[1], q[0]))[len(f) // 2]] for f in prime)]
    colore = tuple(sorted(c[i] for c in mezzi)[1] for i in range(3))
    del_suo = sum(max(abs(a - b) for a, b in zip(d[q], colore)) <= 24 for f in prime for q in f)
    dentro = sum(max(1, len(f) - 2) for f in prime)   # i due bordi sono sfumati in ogni programma, e di una riga sottile sono quasi tutto
    return Segno(spesso, colore, round(min(1.0, del_suo / dentro), 2))


def serpentina(x: int, y: int, largo: int, passo: int) -> list[tuple[int, int]]:
    """Righe vicine di lunghezza diversa, avanti e indietro: se la mano corre troppo per quel programma gli angoli saltano, e si vede."""
    punti = []
    for i, quanto in enumerate((1.0, 0.8, 1.0, 0.55, 1.0, 0.3)):
        riga = [(x, y + i * passo), (x + round(largo * quanto), y + i * passo)]
        punti += riga if i % 2 == 0 else riga[::-1]
    return punti


def trattini(x: int, y: int, largo: int, passo: int) -> list[list]:
    """Quattro trattini, uno di qua e uno di la': un programma che non si accorge della mano alzata li unisce, e si vede."""
    corto, alto = max(6, largo // 8), max(6, 2 * passo)
    return [[(a, y + i * alto), (a + corto, y + i * alto)] for i, a in enumerate((x, x + largo - corto) * 2)]


def come_doveva(prima, dopo, linee: list, spesso: int, z: tuple) -> float:
    """Quanto le linee sono venute come dovevano, da 0 a 1: contano i pezzi che mancano e quelli finiti fuori."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    giusta = Image.new("L", prima.size, 0)
    for punti in linee:
        ImageDraw.Draw(giusta).line([(x - z[0], y - z[1]) for x, y in punti], fill=255, width=max(1, spesso), joint="curve")
    visto = cambiato(prima, dopo)
    larga = giusta.filter(ImageFilter.MaxFilter(7))
    vicino = visto.filter(ImageFilter.MaxFilter(3))
    tanti = max(1, quanti(giusta))
    mancano = quanti(ImageChops.subtract(giusta, vicino))
    fuori = quanti(ImageChops.subtract(visto, larga))
    return max(0.0, 1 - (mancano + fuori) / tanti)


# ------------------------------------------------------------------ i quadratini dei colori

_FILA = re.compile(rb"(...)\1{5,}+", re.S)


def quadrati(img, escludi: tuple | None = None, lato: tuple = QUADRO) -> list[tuple]:
    """I quadratini tutti di un colore che si vedono nella finestra: (sinistra, alto, destra, basso, colore). «escludi»: il foglio."""
    w, h = img.size
    dati, fuori, aperti = img.tobytes(), [], {}
    x0, y0, x1, y1 = escludi or (0, 0, 0, 0)
    for y in range(h + 1):
        nuovi = {}
        if y < h:
            riga = dati[y * w * 3:(y + 1) * w * 3]
            for m in _FILA.finditer(riga):
                a, b = -(-m.start() // 3), m.end() // 3
                if not lato[0] <= b - a <= lato[1] or y0 <= y < y1 and a < x1 and b > x0:
                    continue
                chi = (a, b, riga[a * 3:a * 3 + 3])
                nuovi[chi] = aperti.pop(chi, y)
        for (a, b, c), da in aperti.items():
            if lato[0] <= y - da <= lato[1] and 0.55 <= (b - a) / (y - da) <= 2.2:
                fuori.append((a, da, b, y, tuple(c)))
        aperti = nuovi
    return fuori


def _acceso(c: tuple) -> bool:
    return max(c) - min(c) > 60


def tavolozze(img, escludi: tuple | None = None) -> list[list[tuple]]:
    """I gruppi di quadratini uguali, vicini e di tanti colori, dal piu' ricco: ognuno una lista di (colore, x, y del centro)."""
    tutti = quadrati(img, escludi)
    gruppi: list[list[tuple]] = []
    rimasti = set(range(len(tutti)))
    while rimasti:
        i = rimasti.pop()
        gruppo, coda = [i], [i]
        while coda:
            a = tutti[coda.pop()]
            la, ha = a[2] - a[0], a[3] - a[1]
            for j in list(rimasti):
                b = tutti[j]
                if abs((b[2] - b[0]) - la) > 3 or abs((b[3] - b[1]) - ha) > 3:
                    continue
                fianco = abs(a[1] - b[1]) <= 3 and max(a[0], b[0]) - min(a[2], b[2]) <= la * 1.2 + 6
                sotto = abs(a[0] - b[0]) <= 3 and max(a[1], b[1]) - min(a[3], b[3]) <= ha * 1.2 + 6
                if fianco or sotto:
                    rimasti.discard(j)
                    gruppo.append(j)
                    coda.append(j)
        gruppi.append([tutti[k] for k in gruppo])
    buoni = []
    for g in gruppi:
        colori: dict[tuple, tuple] = {}
        for a, b, c, d, tinta in sorted(g, key=lambda q: (q[1], q[0])):
            colori.setdefault(tinta, (tinta, (a + c) // 2, (b + d) // 2))
        if len(g) >= GRUPPO and len(colori) >= DIVERSI and sum(map(_acceso, colori)) >= VIVACI:
            buoni.append(list(colori.values()))
    return sorted(buoni, key=len, reverse=True)


def campioni(img, colore, escludi: tuple | None = None) -> list[tuple[int, int]]:
    """I quadrati del colore che si ha in mano: uno e' il pulsante che lo cambia. Il centro di ognuno: prima quello con dietro, in basso a destra, il quadrato dell'altro colore
    (primo piano e sfondo: ce l'hanno quasi tutti), poi dal piu' grande."""
    trovati = [q for q in quadrati(img, escludi, (9, 90)) if max(abs(a - b) for a, b in zip(q[4], colore)) <= 6]
    p, (w, h) = img.load(), img.size

    def doppio(q: tuple) -> bool:
        a, b, c, d, _ = q
        qui = lambda x, y: p[min(w - 1, max(0, round(x))), min(h - 1, max(0, round(y)))]   # noqa: E731
        lato = (c - a + d - b) / 2
        dietro, fuori = qui(c + 0.28 * lato, d + 0.1 * lato), qui(a - 0.6 * lato, b - 0.6 * lato)
        return min(dietro) > 225 and max(abs(u - v) for u, v in zip(dietro, fuori)) > 12

    trovati.sort(key=lambda q: (not doppio(q), -(q[2] - q[0]) * (q[3] - q[1])))
    fuori: list[tuple[int, int]] = []
    for a, b, c, d, _ in trovati:
        x, y = (a + c) // 2, (b + d) // 2
        if all(abs(x - u) > 6 or abs(y - v) > 6 for u, v in fuori):
            fuori.append((x, y))
    return fuori[:6]


def pulsante_acceso(img) -> tuple[int, int] | None:
    """Il pulsante colorato in cima o in fondo a una finestrella: e' quello che dice «va bene», anche quando la scritta bianca sul colore non si legge."""
    w, h = img.size
    for alto, basso in ((0, h // 6), (h - h // 5, h)):
        striscia = img.crop((0, alto, w, basso))
        for _, c in sorted(((n, c) for n, c in striscia.getcolors(w * h) or [] if n > 40 and max(c) - min(c) >= 70), reverse=True)[:4]:
            m = simile(striscia, c, 12)
            a, b, d, e = m.getbbox()
            if 30 <= d - a <= 220 and 16 <= e - b <= 64 and quanti(m) >= 0.5 * (d - a) * (e - b):
                return (a + d) // 2, alto + (b + e) // 2
    return None


# ------------------------------------------------------------------ un colore solo, e il giudizio

_SOGLIE = (18, 170, 92, 215, 48, 192, 120, 240)   # quanto dev'essere scuro (su 255) perche' passi la riga numero 0, 1, 2… di otto: piu' scuro, righe piu' fitte


def tratteggio(im, w: int, h: int):
    """La foto con una penna sola: righe orizzontali, piu' fitte dove e' piu' scura. Bianco dove la penna passa (w x h caselle)."""
    from PIL import Image, ImageOps
    grigia = ImageOps.autocontrast(im.convert("L").resize((w, h), Image.BOX), cutoff=1)
    scura = ImageOps.invert(grigia)
    fuori = Image.new("L", (w, h), 0)
    for y in range(h):
        soglia = _SOGLIE[y % len(_SOGLIE)]
        fuori.paste(scura.crop((0, y, w, y + 1)).point([255 if v > soglia else 0 for v in range(256)]), (0, y))
    return fuori


def somiglia(visto, voluto, prima) -> int:
    """Quanto il foglio somiglia all'immagine voluta, da 0 (com'era prima di cominciare) a 100 (uguale), guardandola come da un passo di distanza: i trattini si confondono fra loro."""
    from PIL import Image, ImageChops, ImageStat
    w, h = max(1, voluto.width // 6), max(1, voluto.height // 6)
    a, b, c = (x.convert("RGB").resize((w, h), Image.BOX) for x in (visto, voluto, prima))
    lontano = lambda x: sum(ImageStat.Stat(ImageChops.difference(x, b)).rms) / 3   # noqa: E731
    era = lontano(c)
    return 100 if era < 1 else max(0, min(100, round(100 * (1 - lontano(a) / era))))
