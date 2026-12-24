"""I campi data e ora dei programmi di Windows (24/12/2026).

Provando Jack con un'AI vera un cliente nuovo e' finito nel gestionale giusto in tutto tranne la data: il campo classico di Windows per le date non dice di essere un
campo, Jack non lo vedeva nemmeno nell'elenco, e le lettere battute li' dentro si perdono. Qui si trova, si legge (anche se e' spento o senza la spunta) e si riempie
una parte alla volta, giorno mese e anno, coi tasti mandati a lui soltanto: niente mouse, niente calendario da sfogliare. L'ordine delle parti lo dice il campo.
"""
from __future__ import annotations

import datetime
import os
import re

from . import date_campo

_CLASSE = re.compile(r"(?i)datetimepick|dtpicker")   # Windows e .NET, Delphi, Visual Basic
_SU, _DESTRA, _FINE = 0x26, 0x27, 0x23
_AM_PM = re.compile(r"(?i)^[ap]\.?m\.?$|^(?:vorm|nachm|dop|μμ|πμ|上午|下午|午前|午後|오전|오후|ص|م)$")
_POI = re.compile(r"(?i)scad|consegn|entro|prenot|arriv|parten|termin|fine\b|\bal\b|due|deadline|deliver|until|expir|book|check")


def _finestre():
    import ctypes
    from ctypes import wintypes
    u = ctypes.WinDLL("user32", use_last_error=True)
    u.SendMessageTimeoutW.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t, wintypes.UINT, wintypes.UINT, ctypes.c_void_p]
    u.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    u.GetWindowLongW.argtypes, u.IsWindowVisible.argtypes, u.IsWindowEnabled.argtypes = [wintypes.HWND, ctypes.c_int], [wintypes.HWND], [wintypes.HWND]
    u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.c_void_p]
    return ctypes, wintypes, u


class Campo:
    """Un campo data vero: gli si parla coi messaggi di Windows, che arrivano anche se non e' davanti."""

    def __init__(self, hwnd: int):
        self.hwnd = int(hwnd)
        self.c, self.w, self.u = _finestre()

    def _manda(self, cosa: int, w: int = 0, l: int = 0) -> int | None:
        esito = self.c.c_ssize_t(0)
        return esito.value if self.u.SendMessageTimeoutW(self.hwnd, cosa, w, l, 2, 1500, self.c.byref(esito)) else None

    def testo(self) -> str:
        t = self.c.create_unicode_buffer(200)
        self._manda(0x000D, 200, self.c.addressof(t))
        return " ".join(re.sub("[\u200e\u200f]", "", t.value).split())

    def tasto(self, quale: int) -> None:
        self._manda(0x0100, quale, 1)
        self._manda(0x0101, quale, 1)

    def batti(self, lettere: str) -> None:
        for x in lettere:
            self._manda(0x0102, ord(x), 1)

    def stile(self) -> int:
        return self.u.GetWindowLongW(self.hwnd, -16)

    def acceso(self) -> bool:
        return bool(self.u.IsWindowEnabled(self.hwnd))

    def ha_la_spunta(self) -> bool:
        return bool(self.stile() & 0x2)

    def spuntato(self) -> bool:
        from . import elementi
        _U, auto, _u = elementi._uia()
        segni = auto.ElementFromHandle(self.hwnd).GetCurrentPropertyValueEx(30096, True)
        return bool(isinstance(segni, int) and segni & 0x10)

    def spunta(self) -> None:
        """La casella che sta dentro il campo: finche' non e' spuntata la data non vale, e i tasti non fanno niente."""
        self.batti(" ")
        if not self.spuntato():
            punto = (12 << 16) | 9
            self._manda(0x0201, 1, punto)
            self._manda(0x0202, 0, punto)

    def davvero_scelto(self) -> bool:
        class Info(self.c.Structure):
            _fields_ = [("cbSize", self.w.DWORD), ("flags", self.w.DWORD), *((n, self.w.HWND) for n in ("attiva", "fuoco", "presa", "menu", "sposta", "cursore")),
                        ("r", self.w.RECT)]
        i = Info()
        i.cbSize = self.c.sizeof(Info)
        filo = self.u.GetWindowThreadProcessId(self.w.HWND(self.hwnd), None)
        return bool(self.u.GetGUIThreadInfo(filo, self.c.byref(i))) and int(i.fuoco or 0) == self.hwnd

    def entra(self) -> bool:
        """Il cursore nel campo, come farebbe un clic: certi programmi tengono buono il valore solo quando poi si esce. Ritorna se c'e' davvero."""
        if self.davvero_scelto():
            return True
        if self.u.GetAncestor(self.w.HWND(self.hwnd), 2) == self.u.GetForegroundWindow():  # se la finestra e' dietro non la si porta davanti: ci si scrive lo stesso
            try:
                from . import elementi
                _U, auto, _u = elementi._uia()
                auto.ElementFromHandle(self.hwnd).SetFocus()
            except Exception:  # noqa: BLE001
                pass
        if self.davvero_scelto():
            return True
        self._manda(0x0007)
        return False

    def esci(self) -> None:
        self._manda(0x0008)


def _specie(testo: str, stile: int) -> str:
    ore = bool(re.search(r"\d{1,2}[:.]\d{2}(?!\d*[./]\d)", testo)) and not re.fullmatch(r"\d{1,2}\.\d{2}\.\d{2,4}", testo)
    giorni = bool(re.search(r"\d{1,4}\s?[./\-]\s?\d{1,2}\s?[./\-]\s?\d{1,4}|\d{4}|[^\W\d_]{3,}", testo))
    return "un orario" if stile & 0xC == 0x8 or ore and not giorni else "data e ora" if ore else "una data"


def trova(finestra: int) -> list[dict]:
    """I campi data che si vedono in quella finestra, come elementi dell'elenco: senza nome, che e' la scritta accanto (elementi._etichette)."""
    if os.name != "nt" or not finestra:
        return []
    c, w, u = _finestre()
    classe, trovati = c.create_unicode_buffer(200), []

    def guarda(h, _l) -> bool:
        if u.GetClassNameW(h, classe, 200) and _CLASSE.search(classe.value) and u.IsWindowVisible(h):
            trovati.append(int(h))
        return len(trovati) < 40
    u.EnumChildWindows(w.HWND(int(finestra)), c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)(guarda), 0)
    fuori = []
    for h in trovati:
        r, campo = w.RECT(), Campo(h)
        if not u.GetWindowRect(h, c.byref(r)) or r.right - r.left < 20 or r.bottom - r.top < 8:
            continue
        testo, stile = campo.testo(), campo.stile()
        stato = [_specie(testo, stile)] + (["spuntata" if campo.spuntato() else "non spuntata: la data non vale"] if stile & 0x2 else []) + ([] if campo.acceso() else ["spento"])
        fuori.append({"n": "", "t": "Edit", "x": (r.left + r.right) // 2, "y": (r.top + r.bottom) // 2, "z": (r.left, r.top, r.right, r.bottom), "p": False, "v": testo,
                      "c": campo.davvero_scelto(), "s": ", ".join(stato), "l": True, "data": h})
    return fuori


def al_loro_posto(elementi: list[dict], campi: list[dict]) -> list[dict]:
    """Ognuno dopo la scritta che ha accanto (o sopra): in fondo all'elenco sembrerebbe un campo di un'altra parte della finestra."""
    fuori = list(elementi)
    for c in campi:
        a, b, _d, f = c["z"]
        sue = [i for i, e in enumerate(fuori) if e.get("z") and e["z"][2] <= a + 6 and b - 3 <= (e["z"][1] + e["z"][3]) / 2 <= f + 3] or [
            i for i, e in enumerate(fuori) if e.get("z") and (e["z"][1] + e["z"][3]) / 2 < b]
        fuori.insert(sue[-1] + 1 if sue else len(fuori), c)
    return fuori


# ---- scrivere
def _pezzi(testo: str) -> list[str]:
    return re.findall(r"\d+|[^\W\d_]+\.?", testo)


def _parti(testo: str) -> list[tuple[int, str]]:
    """Le parti che si possono cambiare, nell'ordine in cui stanno: (quale pezzo, «a» anno, «m» mese, «g» giorno, «?» giorno o mese, «h» ore, «n» minuti, «s» secondi, «p» mattina o sera)."""
    pezzi, fuori = _pezzi(testo), []
    numeri = [i for i, p in enumerate(pezzi) if p.isdigit()]
    ore = re.search(r"(?<!\d)(\d{1,2})[:.](\d{2})(?:[:.](\d{2}))?(?!\d*[./]\d)(?!\d)", re.sub(r"\d{1,4}\s?[./\-]\s?\d{1,2}\s?[./\-]\s?\d{1,4}", lambda m: "x" * len(m[0]), testo))
    prima = len(re.findall(r"\d+", testo[:ore.start()])) if ore else len(numeri)
    quante = sum(1 for g in ore.groups() if g) if ore else 0
    a_parole = any(date_campo._che_mese(date_campo._piano(p)) for p in pezzi if not p.isdigit())
    for posto, i in enumerate(numeri):
        if prima <= posto < prima + quante:
            fuori.append((i, "hns"[posto - prima]))
        elif len(pezzi[i]) == 4 or int(pezzi[i]) > 31:
            fuori.append((i, "a"))
        else:
            fuori.append((i, "g" if a_parole or int(pezzi[i]) > 12 else "?"))
    for i, p in enumerate(pezzi):
        if not p.isdigit() and date_campo._che_mese(date_campo._piano(p)) and sum(1 for k in range(len(date_campo._SETTIMANA)) if re.match(date_campo._SETTIMANA[k], date_campo._piano(p))) == 0:
            fuori.append((i, "m"))
        elif ore and _AM_PM.match(p):
            fuori.append((i, "p"))
    fuori.sort()
    corte = [k for k, (_i, q) in enumerate(fuori) if q == "?"]
    if len(corte) == 1 and any(q == "g" for _i, q in fuori):       # «05/24/2026»: il 24 e' il giorno, l'altro e' il mese
        fuori[corte[0]] = (fuori[corte[0]][0], "m")
    elif len(corte) == 1 and not any(q == "a" for _i, q in fuori):  # «24/12/26» col giorno chiaro ricade sopra; qui l'anno e' di due cifre
        fuori[corte[0]] = (fuori[corte[0]][0], "m")
    elif len(corte) == 3:                                           # «05/06/07»: l'anno corto sta in fondo
        fuori[corte[2]] = (fuori[corte[2]][0], "a")
    elif len([q for _i, q in fuori if q in "g?"]) == 2 and not any(q in "am" for _i, q in fuori):
        fuori = [(i, "m" if q == "?" else q) for i, q in fuori]
    return fuori


def _scelta(campo, prima: str) -> int | None:
    """Quale parte e' scelta adesso: un colpo di freccia in su, e si guarda che cosa e' cresciuto. None = nessuna (la casella della spunta)."""
    campo.tasto(_SU)
    dopo, era = _pezzi(campo.testo()), _pezzi(prima)
    if len(dopo) != len(era):
        return None
    buoni = {i for i, _q in _parti(prima)}
    mossi = [i for i in buoni if dopo[i] != era[i]]
    cresciuti = [i for i in mossi if era[i].isdigit() and dopo[i].isdigit() and (int(dopo[i]) == int(era[i]) + 1 or int(dopo[i]) <= 1)]
    a_parole = [i for i in mossi if not era[i].isdigit()]
    return (a_parole or cresciuti or mossi or [None])[0]


def _vai(campo, parti: list, quale: int, da: int | None) -> int | None:
    """Porta sulla parte «quale» (il numero del suo pezzo), contando le frecce a destra dalla parte «da»; poi si fida solo di quello che vede."""
    ordine = [i for i, _q in parti]
    if da in ordine and da != quale:
        for _ in range((ordine.index(quale) - ordine.index(da)) % (len(ordine) + (1 if campo.ha_la_spunta() else 0)) if ordine.index(quale) >= ordine.index(da)
                       else len(ordine) - ordine.index(da) + ordine.index(quale) + (1 if campo.ha_la_spunta() else 0)):
            campo.tasto(_DESTRA)
        return quale
    for _ in range(len(ordine) + 2):
        if da == quale:
            return quale
        campo.tasto(_DESTRA)
        da = _scelta(campo, campo.testo())
    return None


def _quando(testo: str, specie: str, nome: str, oggi: datetime.date) -> tuple[datetime.date | None, str | None, str]:
    """(giorno, orario, nota) capiti da quello che Jack vuole scrivere. Senza anno: il piu' vicino, e il prossimo se il campo parla di scadenze o prenotazioni."""
    ora = date_campo.orario(testo) if specie != "una data" else None
    if specie == "un orario":
        return None, ora, ""
    modi = date_campo._giorni(testo, oggi)
    if not modi:
        return None, ora, ""
    anno, mese, g = modi[0]
    if anno is not None:
        return next((d for a, m, x in modi if (d := date_campo._data(a, m, x))), None), ora, ""
    vicini = [d for a in range(oggi.year - 1, oggi.year + 5) if (d := date_campo._data(a, mese, g))]
    if _POI.search(nome):
        vicini = [d for d in vicini if d >= oggi] or vicini
    scelto = min(vicini, key=lambda d: (d - oggi).days if d >= oggi else (oggi - d).days * 1.5) if vicini else None
    return scelto, ora, f" (l'anno non era detto: ho messo {scelto.year})" if scelto else ""


def riempi(campo, testo: str, nome: str = "", oggi: datetime.date | None = None) -> str:
    """Mette quella data (e quell'ora) nel campo e dice com'e' rimasto. ValueError = non si puo', col perche'."""
    oggi, era = oggi or datetime.date.today(), campo.testo()
    if not campo.acceso():
        raise ValueError(f"«{nome}» adesso e' spento (grigio): prima va scelto o riempito qualcos'altro.")
    specie = _specie(era, campo.stile())
    giorno, ora, nota = _quando(testo, specie, nome, oggi)
    if not giorno and not ora:
        raise ValueError(f"«{nome}» vuole {'un orario come 14:30' if specie == 'un orario' else 'una data come 25/12/2026'}: «{str(testo)[:40]}» non si capisce.")
    vero = campo.entra()
    try:
        if campo.ha_la_spunta() and not campo.spuntato():
            campo.spunta()
        voluti = {**({"a": giorno.year, "m": giorno.month, "g": giorno.day} if giorno else {}),
                  **({"h": int(ora[:2]), "n": int(ora[3:]), "s": 0} if ora else {})}
        for _giro in range(2):
            _metti(campo, voluti)
            if _come_voluto(campo.testo(), voluti):
                break
    finally:
        if not vero:
            campo.esci()
    adesso = campo.testo()
    if not _come_voluto(adesso, voluti):
        detto = " ".join(filter(None, [date_campo.scritta(giorno) if giorno else "", ora or ""]))
        raise ValueError(f"«{nome}» non ha preso {detto}: adesso c'e' scritto «{adesso}». Puo' darsi che accetti solo certe date.")
    return f"Messo «{adesso}» in «{nome or 'data'}»{nota}"


def _metti(campo, voluti: dict) -> None:
    da = _scelta(campo, campo.testo())
    for q in "amgphns":  # l'anno e il mese prima del giorno: il 31 c'e' solo se il mese ne ha trentuno; mattina o sera prima delle ore
        parti = _parti(campo.testo())
        if q == "p":
            sua = next((i for i, x in parti if x == "p"), None)
            if sua is not None and "h" in voluti:
                da = _vai(campo, parti, sua, da)
                campo.batti("a" if voluti["h"] < 12 else "p")
            continue
        if q not in voluti:
            continue
        corte = [i for i, x in parti if x == "?"]
        sue = [i for i, x in parti if x == q]
        if not sue and corte and q in "mg":
            sue = [corte[_giorno_prima(campo, parti, corte, da) ^ (q == "m")]] if len(corte) == 2 else corte[:1]
            da = None
        if not sue:
            continue
        da = _vai(campo, parti, sue[0], da)
        if da is None:
            continue
        era = _pezzi(campo.testo())[sue[0]]
        n = voluti[q]
        if q == "h" and any(x == "p" for _i, x in parti):
            n = n % 12 or 12
        campo.batti(f"{n:04d}" if q == "a" and len(era) != 2 else f"{n % 100:02d}")


def _giorno_prima(campo, parti: list, corte: list, da: int | None) -> int:
    """Di «05/06/2026» non si sa qual e' il giorno: si porta la prima parte al massimo. 0 = la prima e' il giorno (arriva a 30 o 31), 1 = e' il mese (si ferma a 12)."""
    if _vai(campo, parti, corte[0], da) is None:
        return 0
    campo.tasto(_FINE)
    return 0 if int(_pezzi(campo.testo())[corte[0]] or 0) > 12 else 1


def _come_voluto(testo: str, voluti: dict) -> bool:
    pezzi, parti = _pezzi(testo), _parti(testo)
    corte = sorted(int(pezzi[i]) for i, q in parti if q in "?gm" and pezzi[i].isdigit())
    for i, q in parti:
        if q == "a" and "a" in voluti and int(pezzi[i]) % (10 ** len(pezzi[i])) != voluti["a"] % (10 ** len(pezzi[i])):
            return False
        if q == "m" and not pezzi[i].isdigit() and "m" in voluti and date_campo._che_mese(date_campo._piano(pezzi[i])) != voluti["m"]:
            return False
        if q == "h" and "h" in voluti and int(pezzi[i]) % 12 != voluti["h"] % 12 or q == "n" and "n" in voluti and int(pezzi[i]) != voluti["n"]:
            return False
    if "g" in voluti and corte:
        attesi = sorted([voluti["g"], voluti["m"]]) if len(corte) == 2 else [voluti["g"]]
        return corte == attesi
    return True


def scrivi(e: dict, testo: str) -> str:
    return riempi(Campo(e["data"]), testo, e.get("n") or "data")


def sotto_il_cursore() -> int | None:
    """Il campo data che ha il cursore adesso, se ce n'e' uno: le lettere battute li' dentro («3 novembre 2026») si perderebbero."""
    if os.name != "nt":
        return None
    try:
        c, _w, u = _finestre()
        davanti = u.GetForegroundWindow()
        for e in trova(int(davanti or 0)):
            if e["c"]:
                return e["data"]
    except Exception:  # noqa: BLE001
        pass
    return None


# ---- i campi di testo fatti per le date: «__/__/____»
_MASCHERA = re.compile(r"^[_\d ]{1,2}\s?([/.\-])\s?[_\d ]{1,2}\s?\1\s?[_\d ]{2,4}$|^[_\d ]{4}\s?([/.\-])\s?[_\d ]{1,2}\s?\2\s?[_\d ]{1,2}$")
_SOLO_DATA = re.compile(r"(?i)\b(?:il|lo|the|di|de|do|del|of|le|el|am|den|dem|al|per|alle?|ore|at|um)\b|[\d\s.,/°ºª\-:]+|\b(?:er|st|nd|rd|th)\b")


def _prima_il_mese() -> bool:
    """Come scrive le date questo computer: negli Stati Uniti prima il mese."""
    try:
        import ctypes
        t = ctypes.create_unicode_buffer(80)
        ctypes.windll.kernel32.GetLocaleInfoEx(None, 0x1F, t, 80)   # LOCALE_SSHORTDATE
        return t.value.strip().lower().startswith("m")
    except Exception:  # noqa: BLE001
        return False


def come_nel_campo(valore: str, testo: str, oggi: datetime.date | None = None) -> str:
    """«3 novembre 2026» in un campo che adesso dice «__/__/____» o «24/12/2026»: «03/11/2026», nell'ordine di quel campo. Il resto torna com'e'."""
    m = _MASCHERA.match(str(valore or "").strip())
    if not m or len(str(testo)) > 40 or not re.search(r"[^\W\d_]", str(testo)):
        return testo
    resto = _SOLO_DATA.sub(" ", str(testo)).split()
    if any(not date_campo._che_mese(date_campo._piano(p)) and not any(re.match(rf"(?:{s})", date_campo._piano(p)) for s in date_campo._SETTIMANA) and date_campo._piano(p) not in date_campo._OGGI
           for p in resto):
        return testo
    g, _ora, _nota = _quando(testo, "una data", "", oggi or datetime.date.today())
    if not g:
        return testo
    segno, pezzi = m[1] or m[2], re.split(r"[/.\-]", str(valore).strip())
    if len(pezzi[0].strip()) == 4:
        return f"{g.year:04d}{segno}{g.month:02d}{segno}{g.day:02d}"
    anno = f"{g.year:04d}" if len(pezzi[2].strip() or "____") == 4 else f"{g.year % 100:02d}"
    primo, secondo = (int(p) if p.strip().isdigit() else 0 for p in pezzi[:2])
    mese_prima = secondo > 12 or not primo > 12 and _prima_il_mese()
    return segno.join([f"{g.month:02d}", f"{g.day:02d}", anno] if mese_prima else [f"{g.day:02d}", f"{g.month:02d}", anno])
