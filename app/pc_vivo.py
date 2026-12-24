"""Lo schermo dal vivo nella chat del telefono, mentre Jack usa il PC (24/12/2026): azione «schermo_vivo», la chiede rotte_schermo.py.

Mandare una foto intera ogni volta peserebbe troppo: Jack online ha pochi GB al mese da far uscire, per tutti. Qui il PC si ricorda che
cosa ha gia' visto chi guarda e manda solo i pezzi di schermo cambiati, piu' la strada che ha fatto il puntatore (pochi numeri: sul
telefono poi scorre liscio). Se non cambia niente aspetta un po', invece di rispondere subito che e' tutto uguale.
Si guarda e basta: da qui non parte nessun clic.
"""
from __future__ import annotations

import base64
import io
import os
import threading
import time

from . import cornice, foto
from .strato import mac

LARGO = (320, 1600)      # punti: la larghezza chiesta dal telefono resta qui dentro
LATO = 48                # il quadretto con cui si cerca che cosa e' cambiato
APPENA = 12              # una differenza di colore cosi' piccola non si vede: non si manda
TANTI = 12               # oltre questi pezzi conviene mandarne uno solo, che li prende tutti
QUASI_TUTTO = 0.55       # da qui in su si manda lo schermo intero
ASPETTA = 5.0            # secondi al massimo, prima di dire «tutto uguale»
RIPOSO = (0.2, 6)        # tra una foto e l'altra: almeno 0,2 secondi, e sei volte il tempo che ci vuole a farla (il PC serve a Jack)
STRADA = 0.35            # secondi di puntatore in movimento, poi si manda la strada fatta fin li'
OGNI_PUNTO = 0.03 if os.name == "nt" else 0.08   # altrove chiedere dov'e' il puntatore costa di piu'
CHI_GUARDA = 6           # quanti insieme: il telefono, il tablet, e qualcuno di prima che non e' piu' tornato
DIMENTICA = 120          # secondi: chi non chiede piu' niente ricomincia da capo
CON_LAMPO = {"gnome-screenshot", "import"}   # su qualche Linux resta solo uno di questi: a ogni foto lo schermo lampeggia, o il PC suona

_VISTE: dict[str, dict] = {}   # chi guarda -> che cosa ha gia': {"n", "largo", "giro", "quando", "vera", "piccola", "clic"}
_SERRATURA = threading.Lock()


def _vista(chi: str, n: int, largo: int) -> dict:
    """Che cosa ha gia' chi guarda. Se non torna (Jack ripartito, un pezzo perso per strada, un'altra grandezza) si ricomincia da capo."""
    with _SERRATURA:
        adesso = time.monotonic()
        for k in [k for k, x in _VISTE.items() if adesso - x["quando"] > DIMENTICA]:
            del _VISTE[k]
        v = _VISTE.pop(chi, None)
        giro = (v or {}).get("giro", 0) + 1
        if not v or not n or v["n"] != n or v["largo"] != largo:
            v = {"n": 0, "largo": largo, "vera": None, "piccola": None, "clic": time.time()}
        v.update(giro=giro, quando=adesso)
        _VISTE[chi] = v
        while len(_VISTE) > CHI_GUARDA:
            _VISTE.pop(next(iter(_VISTE)))
        return v


def dimentica() -> None:
    """Jack ha finito con lo schermo: le foto tenute a mente (qualche MB) non servono piu'."""
    with _SERRATURA:
        _VISTE.clear()


class _Mai(Exception):
    """Su questo PC lo schermo dal vivo non si puo' fare."""


def _schermo():
    """La foto dello schermo dove c'e' la finestra davanti, e dove sta. Senza toccare quello che serve a Jack per cliccare (pc_schermo._GEO)."""
    from . import pc_schermo as ps
    if foto.modo() in CON_LAMPO:
        raise _Mai
    if mac.altrove():
        mac.controlla_schermo()
    schermi = ps._quali_schermi()
    dove = schermi[ps._scegli(schermi)]
    return foto.prendi(*dove), dove


def riduci(img, largo: int):
    from PIL import Image
    if img.width <= largo:
        return img
    volte = round(img.width / largo)
    if volte > 1 and abs(img.width / volte - largo) <= largo * 0.08:   # la meta' giusta (o un terzo): piu' nitida, e si fa in un attimo
        return img.reduce(volte)
    return img.resize((largo, max(1, round(img.height * largo / img.width))), Image.BILINEAR, reducing_gap=2.0)


def cambiati(prima, dopo) -> list[tuple[int, int, int, int]]:
    """I rettangoli (sinistra, alto, destra, basso) di «dopo» diversi da «prima». Uno solo, tutto intero, se e' cambiato quasi tutto."""
    from PIL import ImageChops
    larga, alta = dopo.size
    if prima is None or prima.size != dopo.size:
        return [(0, 0, larga, alta)]
    diversi = ImageChops.difference(prima, dopo).point([0 if v < APPENA else 255 for v in range(256)] * 3)
    zona = diversi.getbbox()
    if not zona:
        return []
    fuori: list[list[int]] = []
    for riga in range(zona[1] // LATO, (zona[3] - 1) // LATO + 1):
        y0, y1, da = riga * LATO, min(alta, (riga + 1) * LATO), None
        for colonna in range(zona[0] // LATO, (zona[2] - 1) // LATO + 2):   # una in piu': li' si chiude l'ultimo pezzo della riga
            x0 = colonna * LATO
            if x0 < zona[2] and diversi.crop((x0, y0, min(larga, x0 + LATO), y1)).getbbox():
                da = x0 if da is None else da
            elif da is not None:
                x1 = min(larga, x0)
                sopra = next((p for p in fuori if p[0] == da and p[2] == x1 and p[3] == y0), None)
                if sopra:   # continua quello della riga prima
                    sopra[3] = y1
                else:
                    fuori.append([da, y0, x1, y1])
                da = None
    if len(fuori) > TANTI:
        fuori = [[min(p[0] for p in fuori), min(p[1] for p in fuori), max(p[2] for p in fuori), max(p[3] for p in fuori)]]
    if sum((p[2] - p[0]) * (p[3] - p[1]) for p in fuori) > larga * alta * QUASI_TUTTO:
        return [(0, 0, larga, alta)]
    return [tuple(p) for p in fuori]


def _scrivi(img, qualita: int) -> str:
    buf = io.BytesIO()
    try:
        img.save(buf, "WEBP", quality=qualita, method=2)   # pesa meno della meta' di un JPEG, e le scritte restano nitide
    except Exception:  # noqa: BLE001 - una libreria delle immagini senza WebP
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=qualita)
    return base64.b64encode(buf.getvalue()).decode()


def _dentro(p, dove: tuple) -> bool:
    return bool(p) and dove[0] <= p[0] < dove[0] + dove[2] and dove[1] <= p[1] < dove[1] + dove[3]


def _punta(strada: list, dove: tuple, da: float) -> bool:
    """Aggiunge alla strada dov'e' adesso il puntatore, da 0 a 1 dentro lo schermo che si guarda. True se si e' mosso dall'ultima volta."""
    from . import pc_schermo as ps
    p = ps._cursore()
    if not _dentro(p, dove):   # e' su un altro schermo
        return False
    qui = [round((p[0] - dove[0]) / dove[2], 4), round((p[1] - dove[1]) / dove[3], 4)]
    if strada and strada[-1][1:] == qui:
        return False
    strada.append([round((time.monotonic() - da) * 1000), *qui])
    return len(strada) > 1


SUPERATA = {"ok": False, "errore": "Richiesta superata."}


def guarda(a: dict) -> dict:
    """Che cosa e' cambiato dall'ultima volta. a: «chi» guarda, l'ultimo «n» che ha ricevuto, «largo» quanti punti, «aspetta» quanti secondi.
    Ritorna «n», la grandezza «w» e «h», i «pezzi» [x, y, larghezza, altezza, immagine], «intero» se e' lo schermo da capo, la «strada» del
    puntatore [millisecondi, x, y], «fuori» se il puntatore e' su un altro schermo, «ms» quanto e' durata questa richiesta e «clic», quanti
    millisecondi fa Jack ha cliccato."""
    cornice.guardato()
    largo = max(LARGO[0], min(int(a.get("largo") or 900), LARGO[1]))
    v = _vista(str(a.get("chi") or "")[:60], int(a.get("n") or 0), largo)
    mio, da = v["giro"], time.monotonic()
    scade = da + max(0.0, min(float(a.get("aspetta") or 0), ASPETTA))
    strada: list = []
    mosso = ultima_mossa = 0.0
    while True:
        inizio = time.monotonic()
        try:
            img, dove = _schermo()
        except _Mai:
            return {"ok": False, "mai": True, "errore": "Su questo PC lo schermo si può vedere solo una foto alla volta."}
        _punta(strada, dove, da)
        vera, pezzi = img.tobytes(), []
        if vera != v["vera"]:   # se e' uguale fino all'ultimo punto non si riduce nemmeno
            piccola = riduci(img, largo)
            pezzi = cambiati(v["piccola"], piccola)
        costo = time.monotonic() - inizio
        with _SERRATURA:
            if v["giro"] != mio:   # chi guarda ha gia' fatto un'altra richiesta: questa non la aspetta piu' nessuno
                return SUPERATA
            v["vera"] = vera
            if pezzi:   # quello che ha adesso chi guarda: i pezzi mandati, e il resto com'era
                if v["piccola"] is None or pezzi[0] == (0, 0, *piccola.size):
                    v["piccola"] = piccola
                else:
                    v["piccola"] = v["piccola"].copy()
                    for p in pezzi:
                        v["piccola"].paste(piccola.crop(p), p[:2])
                v["n"] += 1
        if pezzi or inizio >= scade:
            break
        # Fino alla prossima foto si guarda solo il puntatore: costa niente, e sul telefono si vede muovere come qui.
        prossima = time.monotonic() + max(RIPOSO[0], RIPOSO[1] * costo)
        while (adesso := time.monotonic()) < min(prossima, scade):
            time.sleep(OGNI_PUNTO)
            if _punta(strada, dove, da):
                mosso, ultima_mossa = mosso or adesso, adesso
            if mosso and (adesso - ultima_mossa > 0.12 or adesso - mosso > STRADA):
                break
        else:
            continue
        break
    larga, alta = v["piccola"].size
    intero = bool(pezzi) and pezzi[0] == (0, 0, larga, alta)
    esito = {"ok": True, "n": v["n"], "w": larga, "h": alta, "ms": round((time.monotonic() - da) * 1000), "strada": strada[-40:],
             "pezzi": [[p[0], p[1], p[2] - p[0], p[3] - p[1], _scrivi(piccola.crop(p), 50 if intero else 60)] for p in pezzi]}
    if intero:
        esito["intero"] = True
        if foto.nera(piccola):   # lo schermo e' spento o bloccato: non c'e' niente da vedere
            esito["nero"] = True
    if not strada:   # fermo dov'era, oppure su un altro schermo: li' non si deve vedere
        from . import pc_schermo as ps
        if not _dentro(ps._cursore(), dove):
            esito["fuori"] = True
    if (clic := cornice.ultimo_clic()) > v["clic"]:
        v["clic"] = clic
        esito["clic"] = round((time.time() - clic) * 1000)
    return esito
