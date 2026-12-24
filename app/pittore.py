"""Il pittore di Jack: dalla foto ai movimenti della matita. Non tocca il PC: il mouse lo muove disegno.py.

Come una mano vera, ma piu' svelta (misurato sul Paint di Windows 11 il 23 e il 24/12/2026):
- un punto di una linea continua costa un millesimo di secondo, alzare la matita quindici, prendere un colore col contagocce da una
  tavolozza gia' pronta accanto al foglio un decimo di secondo (con la finestra dei colori mezzo);
- quindi tanti colori (mille), punta di un pixel e linee lunghe che scendono a serpentina senza alzarsi mai.
Il 23/12, con 250 colori, nei riflessi e nei cieli si vedevano i gradini fra un colore e l'altro.

Il giro: senza_grana() toglie i puntini che l'occhio non vede, tavole() sceglie i colori della foto, a fasce, scegli() decide pixel
per pixel quale colore usare spendendo pochi tratti, passate() fa passare un colore anche dove dipingera' un altro dopo (come fa un pittore coi fondi), percorsi()
cuce i tratti in linee continue. Si parte sempre da com'e' la tela adesso: cosi' lo stesso codice fa l'abbozzo, i
particolari, il cambio di qualita' a meta' lavoro e i ritocchi finali.

Solo Pillow e libreria standard: gira dentro Jack.exe, dove numpy non c'e'."""
from __future__ import annotations

import math
import re
from array import array
from bisect import bisect_left
from itertools import accumulate
from typing import NamedTuple

LASCIA = 255          # «qui la tela va bene com'e'»: la matita non ci passa
MASSIMO_COLORI = 250  # quanti in una fascia: il numero di un colore sta in un byte, e 255 e' LASCIA
PESO_COLORE = 0.8     # quanto conta la tinta rispetto alla luce (l'occhio e' piu' fine sulla luce)
FASCE = 4             # col contagocce la foto si divide in fasce orizzontali, ognuna coi suoi 250 colori: in tutto mille
SFUMA = 6.0           # due colori vicini alternati riga per riga ne fanno uno di mezzo; piu' lontani di cosi' si vedrebbero le righe
ESATTO = 0.12         # un colore cosi' vicino a quello della foto basta da solo (con 0,35 sulle palle lucide restavano anelli sottili)
OCCHIO = 0.7          # quanto pesa di piu' un errore dove la foto e' liscia: li' un gradino si vede, in mezzo alle foglie no

# Quanto ci mette il Paint vero (secondi): un punto di una linea, alzare la matita, cambiare colore dalla finestra dei colori o col contagocce.
PUNTO, ALZA, CAMBIO, CONTAGOCCE = 0.00105, 0.015, 0.55, 0.12


class Livello(NamedTuple):
    finestra: int     # colori, se si prendono dalla finestra dei colori
    foglio: int       # colori, se si pescano dalla tavolozza accanto al foglio
    costo: float      # quanto pesa un tratto quando la foto viene bene: di meno = piu' particolari
    promessi: float   # minuti detti all'utente (disegni_chat.py)
    minuti: float     # minuti al massimo
    area: int         # pixel di tela al massimo


# Il costo si aggiusta per stare nei minuti promessi; ma se una foto e' cosi' piena da doverlo alzare oltre quello scritto qui, si va avanti fino ai
# minuti al massimo invece di rovinarla. Prove del 24/12 su due foto difficili (tela 1046x654), la differenza che vede l'occhio col contagocce: basso
# 1,3 e 2,6 in 2 minuti e mezzo, medio 1,0 e 1,8 in 4 e mezzo, alto 0,7 e 1,1 in 9 (il 23/12, con 250 colori, 1,0 e 1,6). Sotto 1 e' la foto.
LIVELLI = {"basso": Livello(96, 280, 110.0, 3, 4, 900_000), "medio": Livello(150, 480, 40.0, 5, 7, 900_000),
           "alto": Livello(250, 1000, 9.0, 10, 13, 900_000), "massimo": Livello(250, 1000, 1.2, 40, 40, 4_000_000)}
COSTO_MINIMO = 0.5    # sotto non si guadagna piu' niente: una foto semplice finisce prima dei minuti promessi
PARTENZA = {"basso": 45.0, "medio": 14.0, "alto": 4.5, "massimo": 1.2}   # il costo giusto di solito: il primo giro prova con questo
ABBOZZO = (14, 60.0)  # colori e costo di un tratto dell'abbozzo, fatto con la punta grossa
ISOLATO = 6.0         # un tratto senza niente dello stesso colore sopra vuol dire alzare la matita: costa di piu'
ALTERNO = 3.0         # se il suo colore e' due righe sopra (le righe alternate delle sfumature), una via di mezzo
LATO, MARGINE = 5, 9  # pixel di un quadratino della tavolozza accanto al foglio, e del bianco che le si lascia attorno
SCAVALCA = 9.0        # per non alzare la matita si passa anche sopra un pixel gia' dipinto, se il suo colore e' quasi lo stesso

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


def _colore(k: int, bit: int = 6) -> tuple[float, float, float]:
    mezzo = ((1 << (8 - bit)) - 1) / 2 if bit < 8 else 0   # il centro giusto: con mezzo livello in piu' tutto il disegno veniva piu' chiaro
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


def _coppie(im, pesati: list, sfuma: float) -> tuple[bytes, bytes]:
    """Per ogni pixel il colore da usare sulle righe pari e su quelle dispari. Fra due colori vicini della tavolozza l'occhio vede
    quello di mezzo: il piu' vicino al pixel, e quello che gli pareggia l'errore (se non e' troppo diverso)."""
    from PIL import Image
    vicino = _Vicino(pesati)
    numeri = _numeri(im, 8)
    diversi = set(numeri)
    if len(diversi) <= 30_000:
        voci = {x: _pesato(_colore(x, 8)) for x in diversi}
    else:   # tante tinte: si contano dopo averle passate in luce e colore, che sono la meta' e all'occhio le stesse
        numeri = _numeri(Image.merge("RGB", _canali(im)), 8)
        voci = {x: ((x & 255) / 2.55, ((x >> 8 & 255) - 128) * PESO_COLORE, ((x >> 16 & 255) - 128) * PESO_COLORE) for x in set(numeri)}
    pari, dispari, limite = {}, {}, sfuma * sfuma
    for x, (y, u, v) in voci.items():
        i = vicino(y, u, v)
        a, b, c = pesati[i]
        if (y - a) * (y - a) + (u - b) * (u - b) + (v - c) * (v - c) <= ESATTO:
            pari[x] = dispari[x] = i
            continue
        k = vicino(2 * y - a, 2 * u - b, 2 * v - c)
        p, q, s = pesati[k]
        if (p - a) * (p - a) + (q - b) * (q - b) + (s - c) * (s - c) > limite:
            k = i
        pari[x], dispari[x] = (i, k) if a <= p else (k, i)
    return bytes(map(pari.__getitem__, numeri)), bytes(map(dispari.__getitem__, numeri))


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


def _limiti(h: int, fasce: int) -> list[int]:
    return [h * i // fasce for i in range(fasce + 1)]


def tavole(im, fasce: int = FASCE) -> list[list]:
    """I colori della foto fascia per fascia, tutti quelli che ci stanno. Ogni fascia guarda anche un po' di quelle accanto: sul confine
    i colori devono andare d'accordo, se no si vedrebbe la riga."""
    w, h = im.size
    y, oltre = _limiti(h, fasce), h // 40
    return [tavolozza(im.crop((0, max(0, y[i] - oltre), w, min(h, y[i + 1] + oltre))), MASSIMO_COLORI) for i in range(fasce)]


def _sfoltita(piena: list, im, quanti: int) -> list:
    """I «quanti» colori migliori per quel pezzo di foto fra quelli gia' pronti accanto al foglio."""
    if quanti >= len(piena):
        return piena
    vicino = _Vicino([_pesato(c) for c in piena])
    return list(dict.fromkeys(piena[vicino(*_pesato(c))] for c in tavolozza(im, quanti)))


def _in_piu(lungo: int, quanti: int) -> int:
    """Quanti pixel prende la tavolozza accanto a un lato lungo cosi': un filo, le file di quadratini e il margine."""
    return 3 + -(-quanti // max(1, (lungo - 2 * MARGINE) // LATO)) * LATO + MARGINE


def misure_foglio(rapporto: float, larga: int, alta: int, quanti: int, area: int = 0) -> tuple[int, int, bool]:
    """Il disegno piu' grande che sta in larga x alta insieme alla tavolozza di «quanti» colori: larghezza, altezza, e se la tavolozza conviene
    metterla sotto (di solito sta a destra, dove su uno schermo largo avanza posto). «area»: al massimo tanti pixel."""
    prove = []
    for sotto in (False, True):
        w = h = 0
        spazio_l, spazio_a = larga, alta
        for _ in range(3):   # quanto prende la tavolozza dipende da quanto e' lungo il lato, e viceversa
            h = min(spazio_a, spazio_l / rapporto, (area / rapporto) ** 0.5 if area else 1e9)
            w = h * rapporto
            spazio_l, spazio_a = (larga, alta - _in_piu(int(w), quanti)) if sotto else (larga - _in_piu(int(h), quanti), alta)
        h = min(spazio_a, spazio_l / rapporto, (area / rapporto) ** 0.5 if area else 1e9)
        prove.append((int(h) * h * rapporto, max(1, int(h * rapporto)), max(1, int(h)), sotto))
    return max(prove, key=lambda p: p[0])[1:]


def foglio_pronto(w: int, h: int, tinte: list, sotto: bool = False):
    """Il foglio bianco w x h con accanto (a destra, o «sotto») la tavolozza: un quadratino per colore, da prendere col contagocce.
    Ritorna l'immagine e dove sta ogni colore ({"#RRGGBB": (x, y)}). Fra il foglio e la tavolozza c'e' un filo grigio, cosi' si vede dove
    finisce il bianco; fuori un margine, perche' sul bordo Paint afferra il foglio."""
    from PIL import Image, ImageDraw

    def posto(rgb) -> tuple:   # i grigi, poi il giro delle tinte, ognuna dallo scuro al chiaro
        luce, a, b = lab(rgb)
        return (-1 if a * a + b * b < 60 else int((math.atan2(b, a) + math.pi) * 2.2)), luce

    tinte = sorted(dict.fromkeys(map(tuple, tinte)), key=posto)
    lungo, lato = max(1, ((w if sotto else h) - 2 * MARGINE) // LATO), LATO
    in_piu = _in_piu(w if sotto else h, len(tinte))
    foglio = Image.new("RGB", (w, h + in_piu) if sotto else (w + in_piu, h), "white")
    d, dove = ImageDraw.Draw(foglio), {}
    d.rectangle((0, h, w, h + 1) if sotto else (w, 0, w + 1, h), fill=(150, 150, 150))
    for i, c in enumerate(tinte):
        x, y = MARGINE + i % lungo * lato, 3 + i // lungo * lato
        x, y = (x, h + y) if sotto else (w + y, x)
        d.rectangle((x, y, x + lato - 1, y + lato - 1), fill=c)
        dove["#%02X%02X%02X" % c] = (x + lato // 2, y + lato // 2)
    return foglio, dove


# ------------------------------------------------------------------ la grana

GRANA = 8             # fin qui (livelli su 255, in media) puo' essere grana; oltre e' trama vera, come le foglie


def senza_grana(im):
    """La foto senza la grana (i puntini delle foto di sera o fatte col telefono): a un passo di distanza non si vede, ma la matita la inseguiva,
    e per le sfumature restavano pochi colori e poco tempo (24/12/2026: una strada scura veniva a strisce, e ci volevano nove minuti invece di
    quattro). Si riconosce perche' sfocando appena sparisce, mentre foglie e tessuti restano. Vicino ai contorni la toglie la mediana, che i
    contorni li lascia dove sono. Una foto pulita torna com'era."""
    from PIL import Image, ImageChops, ImageFilter
    sfoca = ImageFilter.GaussianBlur
    poco, tanto = im.filter(sfoca(1.2)), im.filter(sfoca(3.5))
    otto = [min(255, 8 * v) for v in range(256)] * 3

    def piu_grande(a, b):
        r, g, z = ImageChops.difference(a, b).split()
        return ImageChops.lighter(ImageChops.lighter(r, g), z)

    fine, larga = (piu_grande(a, b).point(otto[:256]).filter(sfoca(4)) for a, b in ((im, poco), (poco, tanto)))
    dove = ImageChops.subtract(fine.point([v * 3 // 5 for v in range(256)]), larga).point([min(255, 55 * v) for v in range(256)])
    dove = ImageChops.darker(dove, fine.point([max(0, min(255, 255 - 10 * (v - 8 * GRANA))) for v in range(256)])).filter(sfoca(1))
    conta = list(accumulate(fine.histogram(dove.point([0] * 200 + [255] * 56))))
    if conta[-1] > 0.03 * im.width * im.height:
        mediana, quanta = im.filter(ImageFilter.MedianFilter(5)), bisect_left(conta, conta[-1] / 2) / 8
        disegno = piu_grande(im, mediana).point([0 if v <= max(1, 5 * quanta) else 255 for v in range(256)])   # troppo per essere grana
        im = Image.composite(im, mediana, disegno)
    return Image.composite(tanto, im, dove) if dove.getbbox() else im


# ------------------------------------------------------------------ quale colore in ogni punto

def _mosso(im) -> tuple:
    """Quanto e' mossa la foto intorno a ogni pixel (un'immagine: 0 = liscia come un cielo), e per ogni valore quanto pesa li' un errore."""
    from PIL import ImageChops, ImageFilter
    luce = _canali(im)[0]
    m = ImageChops.difference(luce, luce.filter(ImageFilter.GaussianBlur(1.5))).point([min(255, 8 * v) for v in range(256)])
    m = m.filter(ImageFilter.GaussianBlur(3))
    pesi = [1 / (0.3 + v / 24.5) for v in range(256)]
    conta = m.histogram()
    medio = sum(p * n for p, n in zip(pesi, conta)) / max(1, sum(conta))
    return m, [(p / medio) ** OCCHIO for p in pesi]


def scegli(im, tela, colori: list, costo: float, isolato: float = ISOLATO, sfuma: float = 0.0, mosso=None, conti: dict | None = None,
           bordi: tuple = (0, 0)) -> bytes:
    """Per ogni pixel il numero del colore da dipingere (o LASCIA), riga dopo riga: si cerca la somma piu' piccola fra
    l'errore che resta e il costo dei tratti. «tela» e' com'e' adesso il foglio. Un tratto che continua lo stesso colore
    della riga sopra costa poco (la matita scende e basta), uno isolato di piu'. «mosso»: dove gli errori pesano di piu' (_mosso).
    «conti»: un dizionario dove tenere quello che non dipende dal costo, per chi prova piu' costi. «bordi»: quante righe in alto e in basso sono
    copie di quella accanto (allarga_bordo): li' la matita passa da una all'altra, e i colori non si alternano."""
    from PIL import ImageChops
    w, h = im.size
    conti = {} if conti is None else conti
    if not conti:
        pesati = [_pesato(c) for c in colori]
        conti["righe"] = _coppie(im, pesati, sfuma) if sfuma else (_indici(im, _Vicino(pesati)),) * 2
        conti["lontano"] = [[(y - a) * (y - a) + (u - b) * (u - b) + (v - c) * (v - c) for a, b, c in pesati] for y, u, v in pesati]
        conti["tela"] = [ImageChops.difference(a, b).tobytes() for a, b in zip(_canali(im), _canali(tela))]
    righe, lontano, (dY, dU, dV) = conti["righe"], conti["lontano"], conti["tela"]
    dluce, dtinta = [(v / 2.55) ** 2 for v in range(256)].__getitem__, [(v * PESO_COLORE) ** 2 for v in range(256)].__getitem__
    quanto, pesi = (mosso[0].tobytes(), mosso[1]) if mosso else (bytes(w * h), [1.0])

    def somma(a, b, c):
        return a + b + c

    fuori = bytearray(w * h)
    sopra = due_sopra = bytes((LASCIA,)) * w
    solo, alterno = costo * isolato, costo * min(isolato, ALTERNO)
    for riga in range(h):
        i0 = riga * w
        i1 = i0 + w
        quali = righe[max(bordi[0], min(h - 1 - bordi[1], riga)) & 1][i0:i1]
        resta = [0, *accumulate(map(somma, map(dluce, dY[i0:i1]), map(dtinta, dU[i0:i1]), map(dtinta, dV[i0:i1])))]
        pezzi = [(m.start(), m.end()) for m in _PEZZI.finditer(quali)]
        tinte = [quali[a] for a, _ in pezzi]
        prima = {LASCIA: 0.0}   # con quale colore si arriva fin qui -> quanto e' costato
        minimo, chi = 0.0, LASCIA
        indietro = []
        for j, (a, b) in enumerate(pezzi):
            mezzo = (a + b) >> 1
            peso = pesi[quanto[i0 + mezzo]]
            sbaglia, n = lontano[tinte[j]], (b - a) * peso
            qui_sopra, li_sopra = sopra[a:b], due_sopra[a:b]
            prove = {qui_sopra[0], qui_sopra[-1], sopra[mezzo], due_sopra[mezzo], chi}
            prove.update(tinte[j - 2 if j > 1 else 0:j + 3])
            prove.discard(LASCIA)
            errore = (resta[b] - resta[a]) * peso
            v = prima[LASCIA]
            if minimo <= v:
                ora, da = {LASCIA: minimo + errore}, {LASCIA: chi}
            else:
                ora, da = {LASCIA: v + errore}, {LASCIA: LASCIA}
            meglio, quale = ora[LASCIA], LASCIA
            for k in prove:
                e = n * sbaglia[k]
                nuovo = minimo + (costo if k in qui_sopra else alterno if k in li_sopra else solo)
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
        due_sopra, sopra = sopra, bytes(fuori[i0:i1])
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


def percorsi(strato: list, turno: int, mappa, w: int, h: int, salto: int = 40, massimo: int = 600, simili=(), scelta=None, colore: int = 0) -> list:
    """I tratti di un colore cuciti in linee continue: finito un tratto si scende (o si sale) al piu' comodo fra quelli
    vicini, passando solo dove la tela e' ancora libera, o in verticale sopra un pixel dei turni «simili» (che allora prende il
    colore nuovo: si segna in «mappa» e «scelta»). Ritorna liste di punti (x, y)."""
    per_riga: dict[int, list] = {}
    for t in strato:
        per_riga.setdefault(t[0], []).append(t)
    destre = {y: [t[4] for t in tr] for y, tr in per_riga.items()}
    si_no = bytes(49 if v >= turno else 48 for v in range(256))
    quasi = bytes(49 if v >= turno or v in simili else 48 for v in range(256))
    libere: dict[int, tuple] = {}   # riga -> due numeri con un bit per colonna: 1 = ci si passa, 1 = ci si passa in verticale
    ultimo = w - 1
    linee = []

    def riga_libera(y: int) -> tuple:
        m = libere.get(y)
        if m is None:
            riga = mappa[y * w:y * w + w]
            stretta = int(riga.translate(si_no), 2)
            m = libere[y] = (stretta, int(riga.translate(quasi), 2) if simili else stretta)
        return m

    def arriva(x: int, y: int, t: list, yy: int, strada: int, larga: int):
        """Da (x, y) al tratto t sulla riga yy, passando per le colonne «strada», o scendendo dritto per una di quelle «larghe»:
        (punti in piu', quali punti, dove finisce, per quale colonna si scende)."""
        suo = ((1 << (t[4] - t[3] + 1)) - 1) << (ultimo - t[4])
        comune, strada = larga & suo, strada & suo
        if not comune:
            return None
        lungo = 0 if t[1] == t[2] else 1
        meglio = None
        for capo, altro in ((t[1], t[2]), (t[2], t[1])):
            sin, des = (x, capo) if x < capo else (capo, x)
            tutte = ((1 << (des - sin + 1)) - 1) << (ultimo - des)
            if strada & tutte == tutte:            # in diagonale, un punto solo
                return 1 + lungo, ((capo, yy),), altro, -1
            if comune >> (ultimo - capo) & 1:
                if capo == x:
                    return 1 + lungo, ((capo, yy),), altro, capo
                if meglio is None:
                    meglio = 2 + lungo, ((capo, y), (capo, yy)), altro, capo
        if meglio:
            return meglio
        comune = strada or comune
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
        return 3 + len(prima), (*prima, (colonna, yy), (vicino, yy)), lontano, colonna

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
                    strada = larga = ((1 << (t[4] - t[3] + 1)) - 1) << (ultimo - t[4])
                    limite, d, yy = salto, 0, y
                    while d < limite and larga:
                        d += 1
                        yy += verso
                        if not 0 <= yy < h:
                            break
                        tratti = per_riga.get(yy)
                        if tratti:
                            i = bisect_left(destre[yy], t[3])
                            while i < len(tratti) and tratti[i][3] <= t[4]:
                                come = arriva(x, y, tratti[i], yy, strada, larga)
                                if come and come[0] < costo:
                                    costo, scelto = come[0], (come, yy, i)
                                    limite = min(limite, d + 2)
                                if costo <= 2:
                                    break
                                i += 1
                            if costo <= 1 or (costo == 2 and d == 1):
                                break
                        stretta, comoda = riga_libera(yy)
                        strada &= stretta
                        larga &= comoda
                    if costo <= 2:
                        break
                if not scelto:
                    break
                (_, via, x, colonna), yy, i = scelto
                if colonna >= 0 and simili:
                    for r in range(min(y, yy) + 1, max(y, yy)):
                        if mappa[r * w + colonna] < turno:
                            mappa[r * w + colonna], scelta[r * w + colonna] = turno, colore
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
    pesati = [_pesato(colori[c]) for c in ordine]
    mappa, scelta, linee = bytearray(mappa), bytearray(scelta), []
    for i, s in enumerate(strati, 1):
        y, u, v = pesati[i - 1]
        simili = {t for t, (a, b, c) in enumerate(pesati[:i - 1], 1) if (y - a) * (y - a) + (u - b) * (u - b) + (v - c) * (v - c) <= SCAVALCA}
        linee.append(percorsi(s, i, mappa, w, h, simili=simili, scelta=scelta, colore=ordine[i - 1]))
    mappa, scelta = bytes(mappa), bytes(scelta)
    return {"w": w, "h": h, "colori": colori, "scelta": scelta, "mappa": mappa, "voluto": _immagine(scelta, colori, tela),
            "strati": [{"colore": "#%02X%02X%02X" % tuple(colori[c]), "linee": li} for c, li in zip(ordine, linee)],
            "tratti": sum(map(len, strati)), "punti": sum(len(p) for li in linee for p in li),
            "alzate": sum(map(len, linee))}


def durata(piano: dict, da: int = 0, velocita: float = 1.0, cambio: float | None = None) -> float:
    """Secondi che servono per gli strati da «da» in poi: i tratti col passo misurato su questo PC (1 = come nelle prove), i colori col
    tempo che ci mette lui a cambiarli («cambio»; se no quello con cui e' fatto il piano)."""
    resti = piano.get("resti")
    if resti is None:   # i tratti che restano da ogni strato in poi: si chiede a ogni colore, e i colori sono mille
        resti = piano["resti"] = [0.0]
        for s in reversed(piano["strati"]):
            resti.append(resti[-1] + sum(map(len, s["linee"])) * PUNTO + len(s["linee"]) * ALZA)
        resti.reverse()
    da = min(da, len(resti) - 1)
    return resti[da] * velocita + (len(resti) - 1 - da) * (piano.get("cambio", CAMBIO) if cambio is None else cambio)


def _insieme(fatte: list, tela, cambio: float) -> dict:
    """Le fasce in un piano solo: i loro colori si dipingono a turno, cosi' il quadro cresce tutto insieme."""
    from PIL import Image
    voluto, y, strati = Image.new("RGB", tela.size), _limiti(tela.height, len(fatte)), []
    for f, alto in zip(fatte, y):
        voluto.paste(f["voluto"], (0, alto))
    for turno in range(max(len(f["strati"]) for f in fatte)):
        for i, f in enumerate(fatte):
            if turno < len(f["strati"]):
                s = f["strati"][turno]
                strati.append({"colore": s["colore"], "fascia": i, "turno": turno + 1,
                               "linee": [[(x, su + y[i]) for x, su in p] for p in s["linee"]] if y[i] else s["linee"]})
    return {"w": tela.width, "h": tela.height, "voluto": voluto, "strati": strati, "cambio": cambio, "fasce": fatte,
            **{k: sum(f[k] for f in fatte) for k in ("tratti", "punti", "alzate")}}


def piano(im, tela, livello: str = "alto", velocita: float = 1.0, cella: int = 1, pronte: list | None = None, cambio: float = 0.0,
          bordi: tuple = (0, 0), passati: float = 0.0) -> dict:
    """Il piano per portare il foglio da «tela» a «im» (stessa misura) nei minuti promessi per quel livello: se ci si mette troppo i tratti
    diventano piu' cari e se ne fanno di meno, se avanza tempo il contrario. «pronte»: le tavole dei colori gia' accanto al foglio (tavole()),
    se si usa il contagocce; «cambio»: i secondi per cambiare colore su questo PC. «cella»: quanti pixel e' grossa la punta, se un Paint non
    arriva a quella da uno. «bordi»: come in scegli(). «passati»: i secondi gia' spesi, se si rifanno i conti a disegno cominciato."""
    from PIL import Image
    v = LIVELLI[livello]
    cambio = cambio or (CONTAGOCCE if pronte else CAMBIO) * velocita
    if cella > 1:
        im, tela = (x.resize((max(1, x.width // cella), max(1, x.height // cella)), Image.BOX) for x in (im, tela))
    # Su un PC lento cambiare colore costa caro: al massimo quattro decimi del tempo, il resto sono i tratti.
    quanti = min(v.foglio if pronte else v.finestra, max(24, int(v.promessi * 60 * 0.4 / cambio)))
    y = _limiti(im.height, len(pronte) if pronte and im.height > 8 * len(pronte) else 1)
    zone = [(0, a, im.width, b) for a, b in zip(y, y[1:])]
    pezzi_foto, pezzi_tela = [im.crop(z) for z in zone], [tela.crop(z) for z in zone]
    if pronte:
        if len(zone) < len(pronte):
            pronte = [list(dict.fromkeys(c for t in pronte for c in t))[:MASSIMO_COLORI]]
        colori = [_sfoltita(t, p, max(6, quanti // len(zone))) for t, p in zip(pronte, pezzi_foto)]
    else:
        colori = [tavolozza(im, quanti)]
    mosso, pesi = _mosso(im)
    mossi, conti = [mosso.crop(z) for z in zone], [{} for _ in zone]
    copie = [(bordi[0] if not i else 0, bordi[1] if i == len(zone) - 1 else 0) for i in range(len(zone))] if cella == 1 else [(0, 0)] * len(zone)

    def giro(costo: float) -> tuple[list, float]:
        fatte = [_da_scelta(scegli(p, t, c, costo, sfuma=SFUMA, mosso=(m, pesi), conti=n, bordi=b), c, t)
                 for p, t, c, m, n, b in zip(pezzi_foto, pezzi_tela, colori, mossi, conti, copie)]
        return fatte, sum(f["punti"] * PUNTO + f["alzate"] * ALZA for f in fatte) * velocita + sum(len(f["strati"]) for f in fatte) * cambio

    # Piu' il tratto costa, meno se ne fanno: si cerca il costo giusto per i minuti promessi (con un margine per i controlli). Per una foto piena, che
    # vorrebbe piu' di v.costo, ci si ferma li' se si sta nei minuti al massimo.
    costo, meta, prima, buona = PARTENZA[livello], max(40.0, v.promessi * 60 * 0.88 - passati), None, None
    for _ in range(6):
        fatte, dura = giro(costo)
        dura = max(0.01, dura)
        if dura > meta and costo >= v.costo:
            meta = min(dura, max(meta, v.minuti * 60 * 0.96 - passati))
        if not buona or abs(math.log(dura / meta)) < abs(math.log(buona[1] / meta)):
            buona = fatte, dura
        if meta * 0.88 <= dura <= meta * 1.06 or dura < meta and costo <= COSTO_MINIMO:
            break
        fisso = min(sum(len(f["strati"]) for f in fatte) * cambio, meta * 0.6)
        tratti, voluti = max(1.0, dura - fisso), max(1.0, meta - fisso)
        esponente = 1.55   # quanto calano i tratti se costano di piu': dipende dalla foto, dopo due giri si sa
        if prima and abs(math.log(prima[1] / tratti)) > 0.03:
            esponente = min(3.0, max(0.8, math.log(costo / prima[0]) / math.log(prima[1] / tratti)))
        prima = costo, tratti
        nuovo = max(COSTO_MINIMO, costo * (tratti / voluti) ** esponente)
        costo = v.costo if costo < v.costo < nuovo else nuovo
    fatte = buona[0]
    fatto = _insieme(fatte, tela, cambio)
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


def abbozzo(im, passo: int, pronte: list | None = None) -> dict:
    """Il primo giro, con la punta grossa «passo» pixel: in una ventina di secondi il quadro c'e' gia' tutto. I punti sono
    gia' in pixel della tela. «pronte»: le tavole dei colori accanto al foglio, se si usa il contagocce."""
    from PIL import Image
    cella = max(1, passo - 1)  # le righe si sovrappongono di un pixel: la punta e' tonda
    w, h = max(1, im.width // cella), max(1, im.height // cella)
    piccola = im.resize((w, h), Image.BOX)
    colori = _sfoltita([c for t in pronte for c in t], piccola, ABBOZZO[0]) if pronte else tavolozza(piccola, ABBOZZO[0])
    fatto = _da_scelta(scegli(piccola, Image.new("RGB", (w, h), "white"), colori, ABBOZZO[1], 3.0), colori,
                       Image.new("RGB", (w, h), "white"))
    fatto["cambio"] = CONTAGOCCE if pronte else CAMBIO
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


def dove(piano_: dict, primo: int, ultimo: int):
    """La maschera (bianco = si') dei pixel dipinti dagli strati dal numero «primo» all'«ultimo» (1, 2, ...)."""
    from PIL import Image
    m, y = Image.new("L", (piano_["w"], piano_["h"]), 0), _limiti(piano_["h"], len(piano_["fasce"]))
    for i, f in enumerate(piano_["fasce"]):
        turni = {s["turno"] for s in piano_["strati"][primo - 1:ultimo] if s["fascia"] == i}
        if turni:
            m.paste(Image.frombytes("L", (f["w"], f["h"]), f["mappa"].translate(bytes(255 if v in turni else 0 for v in range(256)))), (0, y[i]))
    return m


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
    ne hanno di piu' in ogni fascia; per gli altri si usa il piu' vicino fra quelli."""
    y = _limiti(piano_["h"], len(piano_["fasce"]))
    fatte = [_ritocca(f, visto.crop((0, a, piano_["w"], b)), massimo_colori) for f, a, b in zip(piano_["fasce"], y, y[1:])]
    return {**_insieme(fatte, visto, piano_["cambio"]), "sbagliati": sum(f["sbagliati"] for f in fatte)}


def _ritocca(piano_: dict, visto, massimo_colori: int) -> dict:
    from PIL import Image, ImageChops
    sbagliati, quanti = diversi(visto, piano_["voluto"])
    colori, tela = list(piano_["colori"]), visto
    if not quanti:
        return {**_da_scelta(bytes((LASCIA,)) * (visto.width * visto.height), colori, visto), "sbagliati": 0}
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
