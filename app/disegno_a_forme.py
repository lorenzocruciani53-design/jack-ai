"""Un disegno fatto di forme, per quando il generatore di immagini non risponde (24/12/2026).

Provando Jack con un'AI vera: «Apri Paint e disegna una casa con un albero e il sole». L'opera da dipingere non si poteva creare (quelle gratuite del giorno finiscono), e Jack si metteva a
farla a mano: dodici minuti di matita e trascinamenti, foglio vuoto, e alla fine «ho completato il disegno». Adesso:
- se sono cose che Jack sa gia' disegnare (app/pezzi_disegno.py: case, alberi, animali, barche…) la scena la compone il codice, in mezzo secondo e senza nessuna AI;
- se c'e' altro la scrive un'AI in SVG, usando quei pezzi e aggiungendo il resto;
- se nemmeno lei ce la fa si disegna quello che si sa, e si dice che cosa manca.
Poi il pittore di sempre (app/disegno.py) lo dipinge in Paint.

Dell'SVG si prende solo quello che serve a disegnare: forme, colori, sfumature. Scritte, immagini, indirizzi, file e programmi non si leggono nemmeno.
Sta sul server: non usa numpy ne' altre librerie oltre a Pillow."""
from __future__ import annotations

import asyncio
import io
import math
import re
import time
from xml.etree import ElementTree

from PIL import Image, ImageChops, ImageColor, ImageDraw

from . import pezzi_disegno

FORMATI = {"orizzontale": (1344, 768), "verticale": (768, 1344), "quadrato": (1024, 1024)}
TEMPO = 170           # secondi, in tutto: poi si dice che adesso non riesce
MAX_TESTO = 90_000    # caratteri di SVG
MAX_FORME = 1500
MAX_PUNTI = 60_000
POCHE_FORME = 8       # sotto non e' un disegno
_PIU_GRANDE = 2       # si disegna al doppio e si rimpicciolisce: i bordi vengono lisci


class Errore(Exception):
    pass


# ------------------------------------------------------------------ che cosa si chiede all'AI

def messaggi(descrizione: str, formato: str, chiesto: str = "", non_andava: str = "") -> list[dict]:
    largo, alto = FORMATI.get(formato, FORMATI["orizzontale"])
    pulito = lambda t, n: " ".join(str(t or "").split())[:n]  # noqa: E731
    soggetto = f"«{pulito(descrizione, 1500)}»" + (f"\nParole dell'utente: «{pulito(chiesto, 500)}»" if chiesto else "")
    return [
        {"role": "system", "content": (
            "Sei un illustratore bravissimo che disegna scrivendo SVG. Rispondi SOLO con l'SVG, da <svg a </svg>, senza una parola prima o dopo.\n"
            f"- Il foglio: <svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 {largo} {alto}\">. La x va verso destra, la y va verso il BASSO: il cielo ha y piccole, il terreno y grandi.\n"
            "- Si disegna dal fondo al davanti. Per primo lo sfondo gia' pronto: <sfondo nome=\"prato\"/> (oppure " + ", ".join(n for n in pezzi_disegno.NOMI_SFONDI if n != "prato") + ").\n"
            "- Queste cose sono gia' disegnate benissimo, usale: " + ", ".join(pezzi_disegno.PEZZI) + ".\n"
            f"  Si mettono cosi': <pezzo nome=\"gatto\" x=\"{largo // 2}\" y=\"{round(alto * .92)}\" alto=\"{round(alto * .45)}\" colore=\"#3a3a40\"/>. x = il suo centro; y = dove poggia, cioe' il suo lato basso; alto = "
            f"quanto e' alto; colore solo se deve cambiare; specchio=\"si\" lo gira dall'altra parte. Per terra la y sta fra {round(alto * .86)} e {round(alto * .95)}; in cielo fra {round(alto * .15)} e "
            f"{round(alto * .4)}. Uno sul tetto di una casa ha la y del tetto.\n"
            "- Quello che non c'e' nell'elenco NON esiste come <pezzo>: lo disegni tu con rect, circle, ellipse, polygon, path: grande, con le parti che si toccano, due o tre toni dello stesso colore (luce, colore, ombra) e i "
            "suoi particolari, cosi' si riconosce a colpo d'occhio. Colori vivi, scritti #rrggbb.\n"
            "- Ci sono TUTTE le cose chieste. Il soggetto e' grande e al centro; le altre non lo coprono e non escono dal foglio.\n"
            "- Niente text, image, filter, clipPath, mask, pattern, animazioni, commenti.")},
        {"role": "user", "content": f"Disegna: {soggetto}" + (f"\n\nQuello di prima non andava: {non_andava} Rifallo intero." if non_andava else "")},
    ]


# ------------------------------------------------------------------ leggere l'SVG

_NUMERO = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
_FORME = ("rect", "circle", "ellipse", "line", "polyline", "polygon", "path")
_EREDITA = ("fill", "stroke", "stroke-width", "fill-opacity", "stroke-opacity", "fill-rule", "stroke-linecap", "color")


def _tag(e) -> str:
    return e.tag.rsplit("}", 1)[-1] if isinstance(e.tag, str) else ""


def leggi(testo: str):
    """L'albero dell'SVG dentro la risposta di un'AI. Se si interrompe a meta' (troppo lungo, un segno sbagliato) vale quello che c'e' prima."""
    testo = str(testo or "")
    da = testo.find("<svg")
    if da < 0:
        raise Errore("non c'era nessun <svg>.")
    fine = testo.rfind("</svg>")
    testo = re.sub(r"<!--.*?(?:-->|$)", "", testo[da:fine + 6 if fine > da else None][:MAX_TESTO], flags=re.S).replace("<![CDATA[", "").replace("]]>", "")
    if "<!" in testo or "<?" in testo:   # DOCTYPE ed ENTITY: qui non servono, e gonfiano la memoria
        raise Errore("conteneva istruzioni che in un disegno non servono.")
    if "xlink:" in testo and "xmlns:xlink" not in testo:
        testo = testo.replace("<svg", '<svg xmlns:xlink="http://www.w3.org/1999/xlink"', 1)
    testo = re.sub(r"&(?!#?\w{1,8};)", "&amp;", testo)
    lettore, radice = ElementTree.XMLPullParser(["start"]), None
    try:
        lettore.feed(testo)
        for _evento, e in lettore.read_events():
            radice = e if radice is None else radice
    except ElementTree.ParseError:
        for _evento, e in _quelli_letti(lettore):
            radice = e if radice is None else radice
    if radice is None or _tag(radice) != "svg":
        raise Errore("l'SVG era scritto male.")
    return radice


def _quelli_letti(lettore):
    try:
        yield from lettore.read_events()
    except ElementTree.ParseError:
        return


def _numeri(testo) -> list[float]:
    return [float(n) for n in _NUMERO.findall(str(testo or ""))]


def _n(valore, tutto: float = 0.0, se_manca: float = 0.0) -> float:
    """«12», «12px», «50%»."""
    t = str(valore if valore is not None else "").strip()
    trovati = _NUMERO.match(t)
    if not trovati:
        return se_manca
    n = float(trovati[0])
    return n * tutto / 100 if t.endswith("%") else n


def _coppie(testo: str) -> dict:
    return {k.strip().lower(): v.strip() for k, _, v in (p.partition(":") for p in str(testo or "").split(";")) if k.strip() and v.strip()}


# ------------------------------------------------------------------ punti e trasformazioni

_UGUALE = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def _per(m: tuple, n: tuple) -> tuple:
    a, b, c, d, e, f = m
    g, h, i, j, k, o = n
    return a * g + c * h, b * g + d * h, a * i + c * j, b * i + d * j, a * k + c * o + e, b * k + d * o + f


def _trasforma(testo) -> tuple:
    m = _UGUALE
    for nome, dentro in re.findall(r"(\w+)\s*\(([^)]*)\)", str(testo or "")):
        v = _numeri(dentro)
        if nome == "matrix" and len(v) == 6:
            m = _per(m, tuple(v))
        elif nome == "translate" and v:
            m = _per(m, (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0))
        elif nome == "scale" and v:
            m = _per(m, (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0))
        elif nome == "rotate" and v:
            c, s = math.cos(math.radians(v[0])), math.sin(math.radians(v[0]))
            x, y = (v[1], v[2]) if len(v) > 2 else (0, 0)
            m = _per(m, (c, s, -s, c, x - c * x + s * y, y - s * x - c * y))
        elif nome in ("skewX", "skewY") and v:
            t = math.tan(math.radians(max(-80.0, min(80.0, v[0]))))
            m = _per(m, (1, 0, t, 1, 0, 0) if nome == "skewX" else (1, t, 0, 1, 0, 0))
    return m


def _sposta(m: tuple, punti: list) -> list:
    a, b, c, d, e, f = m
    return [(a * x + c * y + e, b * x + d * y + f) for x, y in punti]


def _ovale(cx: float, cy: float, rx: float, ry: float, da: float = 0.0, a: float = 360.0, quanti: int = 72) -> list:
    return [(cx + rx * math.cos(t), cy + ry * math.sin(t)) for t in (math.radians(da + (a - da) * i / quanti) for i in range(quanti + 1))]


def _rettangolo(x: float, y: float, w: float, h: float, rx: float, ry: float) -> list:
    rx, ry = min(rx or ry, w / 2), min(ry or rx, h / 2)
    if rx <= 0 or ry <= 0:
        return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    return (_ovale(x + w - rx, y + ry, rx, ry, -90, 0, 10) + _ovale(x + w - rx, y + h - ry, rx, ry, 0, 90, 10)
            + _ovale(x + rx, y + h - ry, rx, ry, 90, 180, 10) + _ovale(x + rx, y + ry, rx, ry, 180, 270, 10))


def _arco(p0: tuple, rx: float, ry: float, giro: float, grande: bool, orario: bool, p1: tuple) -> list:
    """L'arco di un path, dai suoi due capi al centro (le formule sono quelle della guida dell'SVG)."""
    rx, ry = abs(rx), abs(ry)
    if not rx or not ry or p0 == p1:
        return [p1]
    cos, sen = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    dx, dy = (p0[0] - p1[0]) / 2, (p0[1] - p1[1]) / 2
    x, y = cos * dx + sen * dy, -sen * dx + cos * dy
    piu = (x / rx) ** 2 + (y / ry) ** 2
    if piu > 1:
        rx, ry = rx * math.sqrt(piu), ry * math.sqrt(piu)
    sotto = (rx * y) ** 2 + (ry * x) ** 2
    k = math.sqrt(max(0.0, ((rx * ry) ** 2 - sotto) / sotto)) if sotto else 0.0
    k = -k if grande == orario else k
    cx1, cy1 = k * rx * y / ry, -k * ry * x / rx
    cx, cy = cos * cx1 - sen * cy1 + (p0[0] + p1[0]) / 2, sen * cx1 + cos * cy1 + (p0[1] + p1[1]) / 2
    da = math.atan2((y - cy1) / ry, (x - cx1) / rx)
    quanto = math.atan2((-y - cy1) / ry, (-x - cx1) / rx) - da
    quanto += 2 * math.pi if orario and quanto < 0 else -2 * math.pi if not orario and quanto > 0 else 0
    passi = max(4, int(abs(quanto) / math.radians(6)))
    fuori = []
    for i in range(1, passi + 1):
        t = da + quanto * i / passi
        fuori.append((cos * rx * math.cos(t) - sen * ry * math.sin(t) + cx, sen * rx * math.cos(t) + cos * ry * math.sin(t) + cy))
    return fuori


def _curva(punti: list, passi: int = 18) -> list:
    """Una curva di Bézier (tre o quattro punti), senza il primo."""
    fuori = []
    for i in range(1, passi + 1):
        t, q = i / passi, punti
        while len(q) > 1:
            q = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(q, q[1:])]
        fuori.append(q[0])
    return fuori


_QUANTI = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}


def _comandi(d: str):
    """I comandi di un path coi loro numeri. Negli archi i due «si'/no» possono essere attaccati a quello dopo («0 01 10 10»)."""
    for lettera, dentro in re.findall(r"([MmLlHhVvCcSsQqTtAaZz])([^MmLlHhVvCcSsQqTtAaZz]*)", str(d or "")):
        if lettera in "Aa":
            v = []
            while dentro.strip(" ,\t\r\n"):
                dentro = dentro.lstrip(" ,\t\r\n")
                m = re.match(r"[01]", dentro) if len(v) % 7 in (3, 4) else _NUMERO.match(dentro)
                if not m:
                    break
                v.append(float(m[0]))
                dentro = dentro[m.end():]
        else:
            v = _numeri(dentro)
        quanti = _QUANTI[lettera.upper()]
        if not quanti:
            yield lettera, []
        for i in range(0, len(v) - quanti + 1, quanti or 1):
            yield ({"M": "L", "m": "l"}.get(lettera, lettera) if i else lettera), v[i:i + quanti]


def _tracciato(d: str) -> list[tuple[list, bool]]:
    """Le linee di un path: [(punti, chiusa)]."""
    fuori, linea, qui, prima, di_prima = [], [], (0.0, 0.0), None, ""
    for lettera, v in _comandi(d):
        su, rel = lettera.upper(), lettera.islower()
        ox, oy = qui if rel else (0.0, 0.0)
        if su == "M":
            if len(linea) > 1:
                fuori.append((linea, False))
            qui = (ox + v[0], oy + v[1])
            linea = [qui]
        elif su == "Z":
            if linea:
                fuori.append((linea, True))
                qui = linea[0]
                linea = [qui]
        else:
            linea = linea or [qui]
            if su == "L":
                nuovi = [(ox + v[0], oy + v[1])]
            elif su == "H":
                nuovi = [(ox + v[0], qui[1])]
            elif su == "V":
                nuovi = [(qui[0], oy + v[0])]
            elif su == "A":
                nuovi = _arco(qui, v[0], v[1], v[2], bool(v[3]), bool(v[4]), (ox + v[5], oy + v[6]))
            else:
                p = [(ox + v[i], oy + v[i + 1]) for i in range(0, len(v), 2)]
                if su in "ST":   # il primo punto di controllo e' lo specchio di quello prima
                    p.insert(0, (2 * qui[0] - prima[0], 2 * qui[1] - prima[1]) if prima and di_prima in ("CS" if su == "S" else "QT") else qui)
                prima, nuovi = p[-2], _curva([qui, *p])
            if su not in "CSQT":
                prima = None
            linea += nuovi
            qui = linea[-1]
        di_prima = su
        if sum(len(x) for x, _c in fuori) + len(linea) > MAX_PUNTI:
            break
    if len(linea) > 1:
        fuori.append((linea, False))
    return fuori


# ------------------------------------------------------------------ dipingere

class _Foglio:
    def __init__(self, radice):
        vb = _numeri(radice.get("viewBox"))
        if len(vb) != 4 or vb[2] <= 0 or vb[3] <= 0:
            vb = [0.0, 0.0, _n(radice.get("width"), 0, 1344) or 1344, _n(radice.get("height"), 0, 768) or 768]
        self.vb = vb
        rapporto = max(0.4, min(2.5, vb[2] / vb[3]))
        largo = 1344 if rapporto >= 1.2 else 1024 if rapporto > 0.84 else round(1344 * rapporto)
        self.misura = (largo * _PIU_GRANDE, max(200, round(largo / rapporto)) * _PIU_GRANDE)
        self.img = Image.new("RGB", self.misura, "white")
        self.matita = ImageDraw.Draw(self.img)
        self.base = (self.misura[0] / vb[2], 0, 0, self.misura[1] / vb[3], -vb[0] * self.misura[0] / vb[2], -vb[1] * self.misura[1] / vb[3])
        self.ids, self.classi, self.forme, self.punti = {}, {}, 0, 0
        self.inventati: list[str] = []   # pezzi che non ci sono: «dragon_body»
        self.sue = 0                     # forme disegnate da chi ha scritto l'SVG, non pezzi pronti
        for e in radice.iter():
            if e.get("id"):
                self.ids.setdefault(e.get("id"), e)
            if _tag(e) == "style":
                for nomi, dentro in re.findall(r"([^{}]+)\{([^{}]*)\}", e.text or ""):
                    for nome in nomi.split(","):
                        self.classi.setdefault(nome.strip(), {}).update(_coppie(dentro))

    def stile(self, e, sopra: dict) -> dict:
        s = {k: v for k, v in sopra.items() if k in _EREDITA}
        s.update({k: e.get(k) for k in (*_EREDITA, "opacity", "display", "visibility") if e.get(k) is not None})
        for nome in (_tag(e), *("." + c for c in (e.get("class") or "").split()), "#" + (e.get("id") or "")):
            s.update(self.classi.get(nome) or {})
        s.update(_coppie(e.get("style")))
        return s

    def colore(self, valore, s: dict):
        """(r, g, b), la sfumatura, o None."""
        v = str(valore if valore is not None else "").strip()
        if not v or v.lower() in ("none", "transparent"):
            return None
        if m := re.match(r"url\(\s*['\"]?#([^)'\"\s]+)", v):
            e, giri = self.ids.get(m[1]), 0
            while e is not None and giri < 4 and not self.fermate(e):   # una sfumatura che ne copia un'altra
                e, giri = self.ids.get(str(e.get("href") or e.get("{http://www.w3.org/1999/xlink}href") or "").lstrip("#")), giri + 1
            return (self.ids[m[1]], self.fermate(e)) if e is not None and self.fermate(e) and _tag(self.ids[m[1]]).endswith("Gradient") else None
        if v.lower() in ("currentcolor", "inherit"):
            v = str(s.get("color") or "#000000")
        try:
            return ImageColor.getrgb(re.sub(r"\s+(?=[\d.])", ",", re.sub(r"\s*,\s*", ",", v)) if v.lower().startswith(("rgb", "hsl")) and "," not in v else v)[:3]
        except ValueError:
            return (128, 128, 128)

    def fermate(self, e) -> list:
        """I colori di una sfumatura, ognuno col suo posto da 0 a 1."""
        fuori = []
        for x in e:
            if _tag(x) != "stop":
                continue
            s = self.stile(x, {})
            col = self.colore(s.get("stop-color") or x.get("stop-color") or "#000000", s)
            if isinstance(col, tuple) and len(col) == 3 and all(isinstance(c, int) for c in col):
                posto = str(x.get("offset") or "0").strip()
                fuori.append((max(0.0, min(1.0, _n(posto, 1.0) if posto.endswith("%") else _n(posto))), col))
        return sorted(fuori, key=lambda f: f[0])

    def sfumatura(self, dove: tuple, chi, fermate: list, m: tuple):
        """Il riquadro `dove` colorato con la sfumatura."""
        x0, y0, x1, y1 = dove
        largo, alto = x1 - x0, y1 - y0
        nel_foglio = str(chi.get("gradientUnits") or "") == "userSpaceOnUse"

        def posto(k: str, se_manca: float) -> float:
            v = chi.get(k)
            return se_manca if v is None else _n(v, 1.0) if str(v).strip().endswith("%") else _n(v)
        if _tag(chi) == "radialGradient":
            r = 0.5 if nel_foglio else max(0.05, posto("r", 0.5))
            rampa, da, a = Image.radial_gradient("L"), 0.0, r * 2
        else:
            p = [posto("x1", 0.0), posto("y1", 0.0), posto("x2", 0.0 if nel_foglio else 1.0), posto("y2", 0.0)]
            if nel_foglio:
                (ax, ay), (bx, by) = _sposta(m, [(p[0], p[1]), (p[2], p[3])])
                p = [(ax - x0) / largo, (ay - y0) / alto, (bx - x0) / largo, (by - y0) / alto]
            per_largo = abs(p[2] - p[0]) * largo > abs(p[3] - p[1]) * alto
            rampa = Image.linear_gradient("L")   # nera in alto, bianca in basso
            rampa = rampa.transpose(Image.Transpose.ROTATE_90) if per_largo else rampa
            da, a = (p[0], p[2]) if per_largo else (p[1], p[3])
        if abs(a - da) < 0.001:
            a = da + 0.001
        tabelle = ([], [], [])
        for i in range(256):
            t = (i / 255 - da) / (a - da)
            prima = next((f for f in reversed(fermate) if f[0] <= t), fermate[0])
            dopo = next((f for f in fermate if f[0] > t), fermate[-1])
            q = 0.0 if dopo[0] <= prima[0] else max(0.0, min(1.0, (t - prima[0]) / (dopo[0] - prima[0])))
            for n in range(3):
                tabelle[n].append(round(prima[1][n] + (dopo[1][n] - prima[1][n]) * q))
        rampa = rampa.resize((largo, alto), Image.Resampling.BILINEAR)
        return Image.merge("RGB", [rampa.point(t) for t in tabelle])

    def riempi(self, linee: list, colore, quanto: float, m: tuple, pari: bool = False, spessore: float = 0.0, tondo: bool = False) -> None:
        """Un'area (o un tratto, con lo spessore) di un colore. `linee` = [(punti sul foglio, chiusa)]."""
        if colore is None or quanto <= 0.01:
            return
        tutti = [p for punti, _c in linee for p in punti]
        if not tutti or not all(map(math.isfinite, (c for p in tutti for c in p))):
            return
        largo = spessore / 2 + 2
        x0, y0 = max(0, math.floor(min(p[0] for p in tutti) - largo)), max(0, math.floor(min(p[1] for p in tutti) - largo))
        x1, y1 = min(self.misura[0], math.ceil(max(p[0] for p in tutti) + largo)), min(self.misura[1], math.ceil(max(p[1] for p in tutti) + largo))
        if x1 - x0 < 1 or y1 - y0 < 1:
            return
        self.forme += 1
        if not spessore and len(linee) == 1 and quanto >= 0.99 and len(colore) == 3:
            if len(tutti) > 2:
                self.matita.polygon([(max(-30000, min(30000, x)), max(-30000, min(30000, y))) for x, y in tutti], fill=colore)
            return
        maschera = Image.new("L", (x1 - x0, y1 - y0), 0)
        penna, aree = ImageDraw.Draw(maschera), []
        for punti, chiusa in linee:
            qui = [(max(-30000, min(30000, x - x0)), max(-30000, min(30000, y - y0))) for x, y in punti]
            if spessore:
                if chiusa and len(qui) > 2:
                    qui = [*qui, qui[0], qui[1]]
                w = max(1, round(spessore))
                penna.line(qui, fill=255, width=w, joint="curve")
                if tondo and not chiusa and w > 2:
                    for x, y in (qui[0], qui[-1]):
                        penna.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=255)
            elif len(qui) > 2:
                aree.append((qui, sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(qui, qui[1:] + qui[:1])) > 0))
        if aree and (pari or len({verso for _q, verso in aree}) > 1):
            maschera = _coi_buchi(aree, maschera.size, pari)
        else:
            for qui, _verso in aree:
                penna.polygon(qui, fill=255)
        if quanto < 0.99:
            maschera = maschera.point([round(i * quanto) for i in range(256)])
        if len(colore) == 3:
            self.img.paste(colore, (x0, y0, x1, y1), maschera)
        else:
            self.img.paste(self.sfumatura((x0, y0, x1, y1), *colore, m), (x0, y0), maschera)

    def forma(self, e, s: dict, m: tuple) -> None:
        tipo, vb = _tag(e), self.vb
        if tipo == "rect":
            w, h = _n(e.get("width"), vb[2]), _n(e.get("height"), vb[3])
            if w <= 0 or h <= 0:
                return
            linee = [(_rettangolo(_n(e.get("x"), vb[2]), _n(e.get("y"), vb[3]), w, h, _n(e.get("rx"), w), _n(e.get("ry"), h)), True)]
        elif tipo in ("circle", "ellipse"):
            rx, ry = (_n(e.get("r"), vb[2]),) * 2 if tipo == "circle" else (_n(e.get("rx"), vb[2]), _n(e.get("ry"), vb[3]))
            if rx <= 0 or ry <= 0:
                return
            linee = [(_ovale(_n(e.get("cx"), vb[2]), _n(e.get("cy"), vb[3]), rx, ry), True)]
        elif tipo == "line":
            linee = [([(_n(e.get("x1"), vb[2]), _n(e.get("y1"), vb[3])), (_n(e.get("x2"), vb[2]), _n(e.get("y2"), vb[3]))], False)]
        elif tipo in ("polyline", "polygon"):
            v = _numeri(e.get("points"))
            linee = [(list(zip(v[::2], v[1::2])), tipo == "polygon")]
        else:
            linee = _tracciato(e.get("d"))
        linee = [(_sposta(m, punti), chiusa) for punti, chiusa in linee if len(punti) > 1]
        self.punti += sum(len(p) for p, _c in linee)
        if not linee or self.punti > MAX_PUNTI:
            return
        intera = max(0.0, min(1.0, _n(s.get("opacity"), 1.0, 1.0))) * s.get("_velo", 1.0)
        if tipo != "line":
            self.riempi(linee, self.colore(s.get("fill", "#000000"), s), intera * max(0.0, min(1.0, _n(s.get("fill-opacity"), 1.0, 1.0))), m, s.get("fill-rule") == "evenodd")
        scala = math.sqrt(abs(m[0] * m[3] - m[1] * m[2]))
        spessore = _n(s.get("stroke-width"), vb[2], 1.0) * scala
        if spessore > 0:
            self.riempi(linee, self.colore(s.get("stroke"), s), intera * max(0.0, min(1.0, _n(s.get("stroke-opacity"), 1.0, 1.0))), m, spessore=max(1.0, spessore),
                        tondo=s.get("stroke-linecap") == "round")

    def disegna(self, e, sopra: dict, m: tuple, giu: int = 0, entro: float = 0.0) -> None:
        for x in e:
            tipo = _tag(x)
            if giu > 24 or self.forme >= MAX_FORME or time.monotonic() > entro:
                return
            if tipo in ("pezzo", "sfondo"):
                self.gia_pronto(x, sopra, m, giu, entro)
                continue
            if tipo not in (*_FORME, "g", "svg", "a", "use"):
                continue
            s = self.stile(x, sopra)
            if str(s.get("display")) == "none" or str(s.get("visibility")) == "hidden":
                continue
            s["_velo"] = sopra.get("_velo", 1.0)
            qui = _per(m, _trasforma(x.get("transform")))
            if tipo in _FORME:
                self.sue += 1
                self.forma(x, s, qui)
                continue
            s["_velo"] *= max(0.0, min(1.0, _n(s.pop("opacity", None), 1.0, 1.0)))
            if tipo == "use":
                chi = self.ids.get(str(x.get("href") or x.get("{http://www.w3.org/1999/xlink}href") or "").lstrip("#"))
                if chi is not None:
                    qui = _per(qui, (1, 0, 0, 1, _n(x.get("x")), _n(x.get("y"))))
                    dentro = ElementTree.Element("g")
                    dentro.extend(list(chi) if _tag(chi) == "symbol" else [chi])
                    self.disegna(dentro, s, qui, giu + 4, entro)
            else:
                self.disegna(x, s, qui, giu + 1, entro)


    def gia_pronto(self, x, sopra: dict, m: tuple, giu: int, entro: float) -> None:
        """<pezzo nome="gatto" x="600" y="700" alto="300"/> e <sfondo nome="prato"/>: li disegna Jack (app/pezzi_disegno.py)."""
        largo, alto = self.vb[2], self.vb[3]
        nome = " ".join(str(x.get("nome") or x.get("name") or "").lower().replace("_", " ").split())
        if _tag(x) == "sfondo":
            pronto = pezzi_disegno.sfondo(nome, largo, alto)
        else:
            pronto = pezzi_disegno.pezzo(nome, _n(x.get("x"), largo, largo / 2), _n(x.get("y"), alto, alto * 0.92), _n(x.get("alto") or x.get("height"), alto, alto * 0.4),
                                         str(x.get("colore") or x.get("fill") or ""), _n(x.get("gira")), str(x.get("specchio") or "").lower() in ("si", "sì", "true", "1", "yes"))
        if pronto:
            dentro = ElementTree.fromstring(f"<g>{pronto}</g>")
            self.ids.update({e.get("id"): e for e in dentro.iter() if e.get("id")})
            sue = self.sue
            self.disegna(dentro, {"_velo": sopra.get("_velo", 1.0)}, m, giu + 1, entro)
            self.sue = sue
        elif nome and nome not in self.inventati:
            self.inventati.append(nome)


def _coi_buchi(aree: list, misura: tuple, pari: bool):
    """Piu' contorni in un path solo: e' vuoto dove quelli girati in un verso e quelli girati nell'altro si pareggiano (con «evenodd»: dove passano in numero pari)."""
    conto = [Image.new("L", misura, 0), Image.new("L", misura, 0)]
    for punti, verso in aree:
        una = Image.new("L", misura, 0)
        ImageDraw.Draw(una).polygon(punti, fill=255 if pari else 1)
        if pari:
            conto[0] = ImageChops.difference(conto[0], una)
        else:
            conto[verso] = ImageChops.add(conto[verso], una)
    return conto[0] if pari else ImageChops.difference(*conto).point([0] + [255] * 255)


def dipingi(testo: str) -> Image.Image:
    """L'immagine di un SVG. Errore se non e' un disegno."""
    return dipingi_e_guarda(testo)[0]


def dipingi_e_guarda(testo: str) -> tuple[Image.Image, list[str], bool]:
    """(l'immagine, i pezzi che chi l'ha scritta si e' inventato, se e' fatta solo di pezzi pronti)."""
    radice = leggi(testo)
    foglio = _Foglio(radice)
    foglio.disegna(radice, foglio.stile(radice, {}), foglio.base, entro=time.monotonic() + 12)
    img = foglio.img.reduce(_PIU_GRANDE)
    if no := _che_non_va(img, foglio.forme):
        raise Errore(no)
    return img, foglio.inventati, not foglio.sue


def _che_non_va(img, forme: int) -> str:
    if forme < POCHE_FORME:
        return f"c'erano solo {forme} forme: ne servono almeno 35, coi particolari."
    colori = sorted((n for n, _c in img.resize((160, 100), Image.Resampling.NEAREST).quantize(48).getcolors() or []), reverse=True)
    if colori and colori[0] > 160 * 100 * 0.93:
        return "il foglio era quasi tutto di un colore solo: il soggetto deve essere grande, e lo sfondo dipinto."
    if len([n for n in colori if n >= 40]) < 4:
        return "c'erano troppo pochi colori."
    return ""


# ------------------------------------------------------------------ tutto insieme

async def fai(descrizione: str, formato: str, soggetto: str, chiedi) -> tuple[str, bytes, str]:
    """(tipo, immagine, che cosa manca) del disegno. `soggetto`: le parole dell'utente («una casa con un albero e il sole»); `chiedi(messaggi)`: la domanda all'AI, ritorna il suo testo."""
    largo, alto = FORMATI.get(formato, FORMATI["orizzontale"])
    capito = pezzi_disegno.capisci(soggetto or descrizione)
    lo_sa = bool(capito["cose"] or capito["sfondo"])
    if lo_sa and not capito["ignote"]:
        return await _da_solo(capito, largo, alto)
    fine, non_andava, quasi = time.monotonic() + TEMPO, "", None
    for _volta in range(2):
        resta = fine - time.monotonic()
        if resta < 15:
            break
        try:
            testo = await asyncio.wait_for(chiedi(messaggi(descrizione, formato, soggetto, non_andava)), resta)
            img, inventati, solo_pezzi = await asyncio.to_thread(dipingi_e_guarda, testo)
        except Errore as exc:
            non_andava = str(exc)
            continue
        except Exception as exc:  # noqa: BLE001 - nessuna AI libera, o un SVG impossibile: si riprova una volta, poi si disegna quello che si sa
            non_andava = f"non si riusciva a leggere ({type(exc).__name__})."
            continue
        if not inventati:
            return (*_png(img), "")
        # Manca proprio quello che si e' inventata: «dragon_body». Le si dice, e si riprova. Se e' fatta solo di pezzi pronti resta buona; le sue forme a meta' (due ali nere e nessun drago) no.
        quasi = quasi or (img if solo_pezzi else None)
        non_andava = (f"questi <pezzo> non esistono e sul foglio non si sono visti: {', '.join(inventati[:14])}. Quelle cose disegnale tu, con path, polygon, ellipse e circle, grandi e coi loro colori.")
    if quasi is not None:
        return (*_png(quasi), " ".join(capito["ignote"]))
    if lo_sa:   # l'AI non ce l'ha fatta: quello che Jack sa disegnare, e detto che cosa manca
        return await _da_solo(capito, largo, alto)
    raise Errore(non_andava or "nessuno ha risposto in tempo.")


async def _da_solo(capito: dict, largo: int, alto: int) -> tuple[str, bytes, str]:
    img = await asyncio.to_thread(dipingi, pezzi_disegno.componi(capito, pezzi_disegno.foglio(largo, alto)))
    return (*_png(img), " ".join(capito["ignote"]))


def _png(img) -> tuple[str, bytes]:
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return "image/png", buf.getvalue()
