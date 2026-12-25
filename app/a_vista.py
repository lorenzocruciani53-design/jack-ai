"""Le finestre che non dicono niente, guardate come le guarda una persona (24/12/2026).

Un gestionale vecchio che si disegna da solo, un gioco, un computer comandato da lontano: di quella finestra il sistema sa solo che ha tre pulsanti in alto. Jack
riceveva quei tre («Riduci», «Ingrandisci», «Chiudi») e concludeva che li' non si poteva fare niente, con davanti «Codice articolo», «Quantita'» e «Registra carico».
Qui la finestra si guarda: le scritte le legge il computer (pc_testo.py, la foto non esce da qui), un riquadro vuoto accanto a una scritta e' il suo campo, un
riquadro con la scritta dentro e' un pulsante. Ne esce lo stesso elenco di sempre, con gli stessi numeri: tutto il resto di Jack (scrivere in un campo per nome,
i passi in una volta sola, ricontrollare com'e' andata) funziona anche li', su Windows, sul Mac e su Linux."""
from __future__ import annotations

import difflib
import functools
import os
import re
import threading
from collections import OrderedDict

from . import parole_pc, pc_testo, righe_a_vista

_CAMPI = ("Edit", "Document", "ComboBox")
_PIATTO = 6          # due punti cosi' vicini (su 255) sono lo stesso fondo
MASSIMO = 220        # scritte: oltre non e' una finestra da usare, e' una pagina fitta
_LETTE: list = []    # le ultime finestre guardate: (quale, dove, la foto, le voci)
_CHIAVE = threading.Lock()
# Che cosa ci ha scritto Jack: il lettore scambia B e 8, O e 0, e prende il cursore che lampeggia per un 1 o una sbarra. Il 24/12/2026 «B7» appena scritto e' stato letto «87 |»:
# Jack l'ha riscritto, e nello scaffale e' finito «B7B7».
_SCRITTI: OrderedDict = OrderedDict()   # (finestra, campo) -> il testo
_CURSORE: dict[int, dict] = {}          # finestra -> il campo dove ha cliccato per ultimo
_SOSIA = str.maketrans("OQDILSZGB|!", "00011526811")


def _simile(testo) -> str:
    return re.sub(r"[\W_]", "", str(testo or "").upper().translate(_SOSIA))


def raddrizza(letto: str, scritto: str, col_cursore: bool = False) -> str:
    """Quello che si legge in un campo; se e' quello che ci ha scritto Jack letto male, quello che ci ha scritto. Se e' un'altra cosa resta l'altra cosa."""
    senza = re.sub(r"\s*\|+\s*$", "", letto)
    prove = [senza, re.sub(r"\s+[1lI|]$", "", letto), *([letto[:-1]] if col_cursore and letto[-1:] in ("1", "l", "I", "|") else [])]
    return scritto if _simile(scritto) and any(_simile(p) == _simile(scritto) for p in prove) else senza


def cliccato(finestra: int, e: dict | None) -> None:
    """Il clic e' finito qui: in un campo visto solo nell'immagine, o altrove (None)."""
    if e and e.get("img") and e.get("t") == "Edit":
        _CURSORE[finestra] = e
    else:
        _CURSORE.pop(finestra, None)


def col_cursore(finestra: int) -> dict | None:
    return _CURSORE.get(finestra)


def scritto(finestra: int, campo: dict, testo: str, adesso: str = "") -> None:
    """Jack ha scritto in quel campo: adesso dovrebbe contenere questo. adesso: solo quello che ha battuto; se il campo sembrava pieno, ed era il cursore preso per un 1, c'e' solo quello."""
    _SCRITTI[(finestra, campo["n"])] = tuple(dict.fromkeys((testo, adesso or testo)))
    _SCRITTI.move_to_end((finestra, campo["n"]))
    while len(_SCRITTI) > 80:
        _SCRITTI.popitem(last=False)


def _coi_miei(finestra: int, viste: list[dict]) -> list[dict]:
    qui = (_CURSORE.get(finestra) or {}).get("n")

    def giusto(e: dict) -> str:
        for suo in _SCRITTI.get((finestra, e["n"]), ()):
            if suo and (v := raddrizza(e["v"], suo, e["n"] == qui)) == suo:
                return v
        return raddrizza(e["v"], "", e["n"] == qui)
    return [{**e, "v": giusto(e)} if e["t"] == "Edit" and e["v"] else dict(e) for e in viste]


def tace(dati: dict) -> bool:
    """Di quella finestra si sa solo la cornice, il menu in alto (sul Mac c'e' sempre) o qualche scritta: ne' un campo, ne' un pulsante, ne' una riga."""
    return not any(e["t"] not in ("Text", "ProgressBar") and not e.get("cornice") and not e.get("b") and (str(e.get("n") or "").strip() or e["t"] in _CAMPI) for e in dati.get("elementi") or [])


def _dentro(finestra: int, zona: tuple) -> tuple:
    """La finestra senza la barra del titolo (dove si sa: su Windows)."""
    if os.name != "nt":
        return zona
    import ctypes
    from ctypes import wintypes
    r, p = wintypes.RECT(), wintypes.POINT(0, 0)
    u = ctypes.windll.user32
    if not u.GetClientRect(wintypes.HWND(finestra), ctypes.byref(r)) or not u.ClientToScreen(wintypes.HWND(finestra), ctypes.byref(p)):
        return zona
    dentro = (max(zona[0], p.x), max(zona[1], p.y), min(zona[2], p.x + r.right), min(zona[3], p.y + r.bottom))
    return dentro if dentro[2] - dentro[0] > 60 and dentro[3] - dentro[1] > 40 else zona


def _uguali(una, altra) -> bool:
    """La stessa finestra, a parte la lineetta del cursore che lampeggia."""
    from PIL import ImageChops
    if una.size != altra.size:
        return False
    dove = ImageChops.difference(una, altra).point(lambda v: 255 if v > 16 else 0).getbbox()
    return not dove or dove[2] - dove[0] <= 5 and dove[3] - dove[1] <= 70


def aggiungi(dati: dict) -> dict:
    """Se la finestra davanti non dice niente, le sue voci lette dall'immagine. Se dice qualcosa, o non si puo' fotografare, resta com'era."""
    if not tace(dati):
        return dati
    try:
        from . import pc_schermo
        finestra, zona = int(dati.get("hwnd") or 0), pc_schermo._zona_davanti()
        if not zona or zona[2] - zona[0] < 100 or zona[3] - zona[1] < 60:
            return dati
        viste = guarda(finestra, _dentro(finestra, tuple(int(v) for v in zona)), "" if os.name == "nt" else str(dati.get("finestra") or ""))
    except Exception as exc:  # noqa: BLE001 - PC bloccato, senza lettore di scritte: resta quello che la finestra dice
        print(f"[a vista] non letta: {type(exc).__name__}: {exc}")
        return dati
    if not viste:
        return dati
    gia = {re.sub(r"\W", "", str(e["n"])).lower() for e in dati["elementi"]} | {re.sub(r"\W", "", str(dati.get("finestra") or "")).lower()}
    nuove = [e for e in viste if e["t"] != "Text" or re.sub(r"\W", "", e["n"]).lower() not in gia]
    return {**dati, "elementi": [*dati["elementi"], *nuove], "a_vista": True} if nuove else dati


def _senza_titolo(scritte: list[tuple], titolo: str) -> list[tuple]:
    """Dove la foto prende anche la barra del titolo (Mac e Linux): il titolo sta gia' in cima all'elenco, e coi pulsanti che ha accanto sembrava un campo («[n | Rubrica x»)."""
    netto = lambda t: re.sub(r"[\W_]", "", str(t)).lower()  # noqa: E731
    pezzi = [p for p in map(netto, re.split(r"\s[—–|-]\s", titolo)) if len(p) > 3]
    if not scritte or not pezzi:
        return scritte
    u, mezzo = max(9.0, sorted(s[4] for s in scritte)[len(scritte) // 2]), lambda s: s[2] + s[4] / 2
    barra = [mezzo(s) for s in scritte if mezzo(s) < 2.6 * u and any(p in netto(s[0]) and len(netto(s[0])) <= len(p) + 6 for p in pezzi)]
    # Il titolo, o la X e gli altri segni della finestra («nn OX a»); «Apri» e «Salva» accanto al titolo sono pulsanti veri.
    suo = lambda t: not re.search(r"[^\W\d_]{3,}", str(t)) or any(p in netto(t) or netto(t) in p for p in pezzi)  # noqa: E731
    return [s for s in scritte if not (suo(s[0]) and any(abs(mezzo(s) - b) <= 0.7 * u for b in barra))]


def _rileggi_le_saltate(g, scritte: list[tuple], t: dict) -> None:
    """Le caselle di una tabella dove si vede dell'inchiostro e il lettore non ha detto niente (un numero di telefono in mezzo agli altri, 25/12/2026): lette da sole, ingrandite.
    Vuote davvero, o ancora illeggibili: restano com'erano."""
    file = [*([t["testata"]] if t["testata"] else []), *t["righe"]]
    fatte = 0
    for k in range(len(file[0])):
        sue = [scritte[r[k]] for r in file if r[k] >= 0]
        if len(sue) < 0.6 * len(file):
            continue
        x0, x1, alta = min(s[1] for s in sue), max(s[1] + s[3] for s in sue), max(s[4] for s in sue)
        for r in file:
            if r[k] >= 0 or fatte >= 4 or not (vicine := [scritte[i] for i in r if i >= 0]):
                continue
            mezzo = sum(s[2] + s[4] / 2 for s in vicine) / len(vicine)
            z = tuple(round(v) for v in (max(0, x0 - 4), max(0, mezzo - 0.75 * alta), min(g.width, x1 + 0.2 * (x1 - x0) + 4), min(g.height, mezzo + 0.75 * alta)))
            netto, dove = _pulita(g.crop(z)) if z[2] - z[0] > 8 and z[3] - z[1] > 6 else (None, None)
            if not dove or dove[2] - dove[0] <= 3:
                continue
            from PIL import Image
            foglio = Image.new("L", (netto.width + 2 * netto.height, 3 * netto.height), 255)
            foglio.paste(netto, (netto.height, netto.height))
            fatte += 1
            if letto := " ".join(q[0] for q in pc_testo.righe(foglio, 3.0)).strip():
                scritte.append((letto, z[0] + dove[0], z[1] + dove[1], dove[2] - dove[0], dove[3] - dove[1]))
                r[k] = len(scritte) - 1


def guarda(finestra: int, zona: tuple, titolo: str = "") -> list[dict]:
    """Le voci di quella parte di schermo. Se da prima non e' cambiato niente, le stesse di prima: leggere le scritte costa qualche decimo di secondo."""
    from . import foto
    img = foto.prendi(zona[0], zona[1], zona[2] - zona[0], zona[3] - zona[1])
    grigia = img.convert("L")
    with _CHIAVE:
        prima = next((x for x in _LETTE if x[0] == finestra and x[1] == zona and _uguali(x[2], grigia)), None)
    if prima:
        return _coi_miei(finestra, prima[3])
    f = img.width / max(1, zona[2] - zona[0])   # sul Mac la foto puo' avere il doppio dei punti
    trovate = voci(img, zona[0], zona[1], f, titolo)
    with _CHIAVE:
        _LETTE[:] = [(finestra, zona, grigia, trovate), *(x for x in _LETTE if x[0] != finestra)][:3]
    return _coi_miei(finestra, trovate)


def elenco(zona: tuple) -> list[dict]:
    """Le righe di un elenco che non sa dire le sue, lette guardando quella parte della finestra. Vuoto = non si legge."""
    try:
        from . import foto
        img = foto.prendi(zona[0], zona[1], zona[2] - zona[0], zona[3] - zona[1])
        f, fuori = img.width / max(1, zona[2] - zona[0]), []
        for testo, x, y, w, h in pc_testo.righe(img)[:MASSIMO]:
            if re.search(r"\w", testo):
                z = tuple(round(v) for v in (zona[0] + x / f, zona[1] + y / f, zona[0] + (x + w) / f, zona[1] + (y + h) / f))
                fuori.append({"n": testo, "t": "ListItem", "x": (z[0] + z[2]) // 2, "y": (z[1] + z[3]) // 2, "z": z, "p": False, "v": "", "c": False, "s": "", "img": True})
        return fuori
    except Exception as exc:  # noqa: BLE001 - schermo bloccato, senza lettore di scritte: il resto della finestra c'e' lo stesso
        print(f"[a vista] elenco non letto: {type(exc).__name__}: {exc}")
        return []


def _piano(p, largo: int, alto: int, x: int, y: int, dx: int, dy: int, colore: int, massimo: int) -> int:
    """Di quanti punti si va avanti da (x, y) restando su quel colore."""
    n = 0
    while n < massimo and 0 <= x < largo and 0 <= y < alto and abs(p[x, y] - colore) <= _PIATTO:
        x, y, n = x + dx, y + dy, n + 1
    return n


def _riquadro(g, scritta: tuple) -> tuple | None:
    """Il riquadro che contiene quella scritta e poco altro: (sinistra, alto, destra, basso) dell'interno. None = la scritta sta sulla finestra e basta."""
    p, (largo, alto) = g.load(), g.size
    x, y, w, h = (round(v) for v in scritta[1:5])
    u = max(9, h)
    a, b, meta = x - 3, x + w + 3, y + h // 2
    if a <= 0 or b >= largo - 1 or not 0 < meta < alto - 1:
        return None
    fondo = p[a, meta]
    if abs(p[b, meta] - fondo) > _PIATTO:   # una scritta letta un po' piu' corta di com'e': appena piu' in la'
        b = min(largo - 2, b + 3)
        if abs(p[b, meta] - fondo) > _PIATTO:
            return None
    x0 = a - _piano(p, largo, alto, a, meta, -1, 0, fondo, 40 * u) + 1
    x1 = b + _piano(p, largo, alto, b, meta, 1, 0, fondo, 60 * u) - 1
    if x0 <= 1 or x1 >= largo - 2 or x1 - x0 > 0.92 * largo:
        return None
    su, giu = [], []
    for c in {x0 + 3, a, b, x1 - 3, (x0 + a) // 2, (b + x1) // 2}:
        su.append(meta - _piano(p, largo, alto, c, meta, 0, -1, fondo, 6 * u) + 1)
        giu.append(meta + _piano(p, largo, alto, c, meta, 0, 1, fondo, 6 * u) - 1)
    y0, y1 = sorted(su)[len(su) // 2], sorted(giu)[len(giu) // 2]
    if y0 <= 0 or y1 >= alto - 1 or not 1.2 * u <= y1 - y0 + 1 <= 5.5 * u or y0 > y + 2 or y1 < y + h - 3:
        return None
    if max(abs(v - y0) for v in su) > 3 + u // 3 or max(abs(v - y1) for v in giu) > 3 + u // 3:   # non e' dritto: e' un disegno, non un riquadro
        return None
    return x0, y0, x1, y1


def _colorato(img, g, s: tuple) -> int:
    """Dietro alla scritta c'e' un colore vero, non bianco, grigio o quasi nero? 2 = e la scritta sopra e' chiara: cosi' si fanno i pulsanti, mai i campi."""
    if img.mode == "L":
        return 0
    x, y = max(0, round(s[1]) - 3), min(img.height - 1, round(s[2] + s[4] / 2))
    p = img.getpixel((x, y))[:3]
    if max(p) - min(p) <= 40 or max(p) < 90:
        return 0
    fondo, (scuro, chiaro) = g.getpixel((x, y)), g.crop(tuple(round(v) for v in (s[1], s[2], s[1] + s[3], s[2] + s[4]))).getextrema()
    return 2 if chiaro - fondo > fondo - scuro else 1


def _e_un_pulsante(z: tuple, s: tuple, colorato: int = 0) -> bool:
    """In un pulsante la scritta sta in mezzo, o comunque staccata dal bordo; in un campo comincia subito a sinistra (o finisce subito a destra, un numero)."""
    u, prima, dopo = max(9, s[4]), s[1] - z[0], z[2] - (s[1] + s[3])
    if colorato == 2 or abs(prima - dopo) <= max(0.25 * max(prima, dopo), 0.5 * u):
        return True
    return prima > (0.9 if colorato else 1.6) * u and dopo > 0.8 * u


NON_SI_LEGGE = "c'e' scritto qualcosa che non si legge"


def _e_l_etichetta(parola: str, nome: str) -> bool:
    """«scarrale» e' «Scaffale» letto male, non quello che c'e' nel campo."""
    return len(parola) > 3 and any(difflib.SequenceMatcher(None, parola.lower(), n.lower()).ratio() > 0.6 for n in (nome, *nome.split()))


def _pulita(pezzo):
    """(l'inchiostro in nero su bianco, dov'e'): etichetta e campo possono avere fondi diversi."""
    fondo = max(range(256), key=pezzo.histogram().__getitem__)
    netto = pezzo.point(lambda v: max(0, 255 - 2 * abs(v - fondo)))
    return netto, netto.point(lambda v: 255 if v < 135 else 0).getbbox()


def _da_vicino(g, z: tuple, etichetta: tuple) -> tuple[str, str]:
    """Un campo dove si vede dell'inchiostro ma non si e' letto niente («B7», «3»): una parola di due lettere, da sola, il lettore la salta. Messa in mezzo a due copie
    della sua etichetta, che ha appena letto bene ed e' scritta nella stessa finestra, la legge: 368 volte su 372 (24/12/2026), prima 4 su 10. Ritorna (che cosa c'e'
    scritto, che cosa se ne sa): se due letture non sono d'accordo si dice che non si legge, che e' meglio di un numero sbagliato."""
    x0, y0, x1, y1 = z[0] + 2, z[1] + 2, z[2] - 1, z[3] - 1
    if x1 - x0 < 12 or y1 - y0 < 8:
        return "", ""
    netto, dove = _pulita(g.crop((x0, y0, x1, y1)))
    if not dove or dove[2] - dove[0] <= 3:     # vuoto, o c'e' solo la lineetta del cursore
        return "", ""
    nome, ex, ey, ew, eh = etichetta[0], *(round(v) for v in etichetta[1:5])
    accanto, suo = _pulita(g.crop((max(0, ex - 2), max(0, ey - 3), min(g.width, ex + ew + 2), min(g.height, ey + eh + 3))))
    if dove[2] - dove[0] > 6 * netto.height or not suo:   # non e' una parola corta: se il lettore non l'ha vista e' un disegno
        return "", NON_SI_LEGGE
    from PIL import Image
    parola = netto.crop((max(0, dove[0] - 2), max(0, dove[1] - 3), min(netto.width, dove[2] + 2), min(netto.height, dove[3] + 3)))
    alto = max(parola.height, accanto.height)
    spazio, voti = max(5, round(alto * 0.4)), {}
    for copie, ingrandisci in ((2, 3.0), (2, 2.0), (3, 3.0)):
        pezzi = [accanto, *(x for _ in range(copie - 1) for x in (parola, accanto))]
        foglio, x = Image.new("L", (sum(p.width + spazio for p in pezzi) + 2 * alto, 3 * alto), 255), alto
        for p in pezzi:
            foglio.paste(p, (x, 2 * alto - p.height))   # sulla stessa riga: i piedi delle lettere alla stessa altezza
            x += p.width + spazio
        letto = " ".join(r[0] for r in pc_testo.righe(foglio, ingrandisci))
        in_mezzo = [q for p in re.split(re.escape(nome.strip(" :*")), letto, flags=re.I) if (q := " ".join(w for w in p.strip(" :*").split() if not _e_l_etichetta(w, nome)))]
        visto = {"O": "0", "o": "0"}.get(in_mezzo[0], in_mezzo[0]) if in_mezzo and len(in_mezzo) < copie else ""   # una O da sola in un campo e' uno zero
        if visto:
            voti[visto] = voti.get(visto, 0) + 1
            if voti[visto] >= 2:
                return visto, ""
    return "", NON_SI_LEGGE


def _stesso(a: tuple, b: tuple) -> bool:
    return all(abs(p - q) <= 6 for p, q in zip(a, b))


def voci(img, dx: int = 0, dy: int = 0, f: float = 1.0, titolo: str = "") -> list[dict]:
    """Dall'immagine di una finestra all'elenco di quello che c'e' dentro, dall'alto in basso: campi (col nome della scritta accanto e quello che contengono),
    pulsanti, scritte. (dx, dy) = dove comincia sullo schermo, «f» = quanti punti dell'immagine fanno un punto dello schermo."""
    g = img if img.mode == "L" else img.convert("L")
    scritte = _senza_titolo([s for s in pc_testo.righe(img) if re.search(r"\w", s[0])][:MASSIMO], titolo)
    pulsanti: dict[int, tuple] = {}
    riquadri: list[dict] = []       # {"z", "nomi": [(distanza, quale)], "dentro": [quale]}

    def quale_riquadro(z: tuple) -> dict:
        r = next((r for r in riquadri if _stesso(r["z"], z)), None)
        if r is None:
            r = {"z": z, "nomi": [], "dentro": []}
            riquadri.append(r)
        return r
    for i, s in enumerate(scritte):
        z = _riquadro(g, s)
        if z and _e_un_pulsante(z, s, _colorato(img, g, s)):
            pulsanti[i] = z
        elif z:
            quale_riquadro(z)["dentro"].append(i)
    for i, s in enumerate(scritte):
        if i in pulsanti or any(i in r["dentro"] for r in riquadri):
            continue
        z = pc_testo.casella(g, s)
        if not z or any(_stesso(z, q) or q[0] >= z[0] - 2 and q[1] >= z[1] - 2 and q[2] <= z[2] + 2 and q[3] <= z[3] + 2 for q in pulsanti.values()):
            continue
        r, cx, cy = quale_riquadro(z), s[1] + s[3] / 2, s[2] + s[4] / 2
        if z[0] <= cx <= z[2] and z[1] <= cy <= z[3]:
            r["dentro"].append(i)
        else:
            r["nomi"].append((max(0, z[0] - (s[1] + s[3])) + 3 * max(0, z[1] - (s[2] + s[4])), i))
    fuori, usate = [], set()

    def punto(x: float, y: float) -> tuple[int, int]:
        return round(dx + x / f), round(dy + y / f)

    def voce(nome: str, tipo: str, z: tuple, valore: str = "", stato: str = "") -> dict:
        (x0, y0), (x1, y1) = punto(z[0], z[1]), punto(z[2], z[3])
        return {"n": nome, "t": tipo, "x": (x0 + x1) // 2, "y": (y0 + y1) // 2, "z": (x0, y0, x1, y1), "p": tipo == "Edit" and bool(parole_pc.SEGRETO.search(nome)),
                "v": valore, "c": False, "s": stato, "img": True, "frase": nome}
    colorata = functools.lru_cache(maxsize=None)(lambda i: bool(_colorato(img, g, scritte[i])))
    for n, t in enumerate(righe_a_vista.trova(scritte, riquadri, pulsanti, colorata), 1):   # una tabella: righe intere, e non campi e pulsanti finti
        _rileggi_le_saltate(g, scritte, t)
        intorno = lambda s: (s[1], s[2], s[1] + s[3], s[2] + s[4])  # noqa: E731
        nomi = [scritte[i][0] if i >= 0 else "–" for i in t["testata"] or ()]
        while nomi and nomi[-1] == "–":
            nomi.pop()
        fuori += [{**voce(scritte[i][0], "Text", intorno(scritte[i])), "cella": -1, "testa": True} for i in t["testata"] or () if i >= 0]
        for k, r in enumerate(t["righe"]):
            sue = [i for i in r if i >= 0]
            testi = [scritte[i][0] if i >= 0 else "–" for i in r]
            while testi and testi[-1] == "–":
                testi.pop()
            prima = voce(scritte[sue[0]][0], "DataItem" if len(sue) > 1 else "ListItem", intorno(scritte[sue[0]]), stato="scelta" if k == t["scelta"] else "")
            if len(sue) > 1:
                prima.update(riga=" | ".join(testi), id=n * 1000 + k + 1, **({"colonne": " | ".join(nomi)} if nomi else {}))
            fuori += [prima, *({**voce(scritte[i][0], "Text", intorno(scritte[i])), "cella": n * 1000 + k + 1} for i in sue[1:])]
        usate |= t["sue"] | {i for r in (*t["righe"], t["testata"] or ()) for i in r if i >= 0}
        riquadri[:] = [r for r in riquadri if not ({q for _d, q in r["nomi"]} | set(r["dentro"])) & t["sue"]]
    for r in riquadri:
        for i, s in enumerate(scritte):     # quello che c'e' scritto dentro, anche se da solo non sembrava stare in un riquadro
            if i not in r["dentro"] and i not in pulsanti and r["z"][0] <= s[1] + s[3] / 2 <= r["z"][2] and r["z"][1] <= s[2] + s[4] / 2 <= r["z"][3]:
                r["dentro"].append(i)
        r["nomi"] = [n for n in r["nomi"] if n[1] not in r["dentro"]]
        contiene = " ".join(scritte[i][0] for i in sorted(r["dentro"], key=lambda i: (round(scritte[i][2] / 8), scritte[i][1])))
        if r["nomi"]:
            suo, stato = min(r["nomi"])[1], ""
            if not contiene:
                contiene, stato = _da_vicino(g, r["z"], scritte[suo])
            fuori.append(voce(re.sub(r"\s+", " ", scritte[suo][0]).strip(" :*"), "Edit", r["z"], contiene, stato))
            usate.update({suo, *r["dentro"]})
        elif contiene:
            fuori.append(voce(contiene, "Edit", r["z"], contiene))
            usate.update(r["dentro"])
    for i, z in pulsanti.items():
        if i not in usate:
            fuori.append(voce(scritte[i][0], "Button", z))
            usate.add(i)
    for i, s in enumerate(scritte):
        if i not in usate and (len(re.sub(r"\W", "", s[0])) > 1 or s[0].strip().isdigit()):
            fuori.append(voce(s[0], "Text", (s[1], s[2], s[1] + s[3], s[2] + s[4])))
    fuori.sort(key=lambda e: (round(e["y"] / 12), e["x"]))
    return fuori
