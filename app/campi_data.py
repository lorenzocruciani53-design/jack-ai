"""I campi data e ora dei programmi di Windows (24/12/2026).

Provando Jack con un'AI vera un cliente nuovo e' finito nel gestionale giusto in tutto tranne la data: il campo classico di Windows per le date non dice di essere un
campo, Jack non lo vedeva nemmeno nell'elenco, e le lettere battute li' dentro si perdono. Qui si trova, si legge (anche se e' spento o senza la spunta) e si riempie
una parte alla volta, giorno mese e anno, coi tasti mandati a lui soltanto: niente mouse, niente calendario da sfogliare. L'ordine delle parti lo dice il campo, e le parti che
nessuno ha chiesto restano com'erano: «spostalo alle 14:30» non deve spostare anche il giorno (il controllo del 24/12/2026 l'ha visto succedere).

Sul Mac e su Linux i campi data sono fatti in tutt'altro modo: campi_data_mac.py e campi_data_linux.py. Quello che si capisce da «12 gennaio alle 14:30», e che cosa si risponde,
sta qui per tutti.
"""
from __future__ import annotations

import datetime
import os
import re

from . import date_campo, date_web
from .strato import mac

_CLASSE = re.compile(r"(?i)datetimepick|dtpicker")   # Windows e .NET, Delphi, Visual Basic
_SU, _GIU, _DESTRA, _FINE = 0x26, 0x28, 0x27, 0x23
_AM_PM = re.compile(r"(?i)^[ap]\.?m\.?$|^(?:vorm|nachm|dop|μμ|πμ|上午|下午|午前|午後|오전|오후|ص|م)$")
_DOPO_PRANZO = re.compile(r"(?i)^(?:p|nachm|μμ|下午|午後|오후|م)")
ALTO = 60   # piu' alto di cosi' non e' un campo di una riga: e' un calendario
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

    def spunta(self, voluta: bool = True) -> None:
        """La casella che sta dentro il campo: finche' non e' spuntata la data non vale, e i tasti non fanno niente."""
        self.batti(" ")
        if self.spuntato() != voluta:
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


def testata(z: tuple) -> tuple[int, int]:
    """Dove cliccare un calendario senza scegliere un giorno: sul nome del mese, in alto."""
    return round(z[0] + (z[2] - z[0]) * 0.2), z[1] + 12


def col_loro_nome(elementi: list[dict]) -> list[dict]:
    """Un calendario aperto e' alto come cinque campi: la scritta alla sua sinistra, a mezza altezza, di solito e' il nome di un altro. Il suo gli sta sopra, o accanto alla prima riga."""
    scritte = [e for e in elementi if e["t"] == "Text" and e.get("z") and len(e["n"]) <= 60 and re.search(r"[^\W\d_]", e["n"])]
    for c in elementi:
        if not c.get("data") or c["z"][3] - c["z"][1] <= ALTO:
            continue
        c["x"], c["y"] = testata(c["z"])
        if c["n"]:
            continue
        a, b, _d, _f = c["z"]
        sopra = [(b - s["z"][3], s) for s in scritte if -4 <= b - s["z"][3] <= 40 and abs(s["z"][0] - a) <= 60]
        accanto = [(a - s["z"][2], s) for s in scritte if -6 <= a - s["z"][2] <= 200 and b - 6 <= s["z"][1] <= b + 30]
        sua = min(sopra or accanto, key=lambda t: t[0], default=(0, None))[1]
        c["vero"], c["n"] = c["n"], sua["n"].strip(" :*") if sua else "calendario"
    return elementi


# ---- scrivere
def _pezzi(testo: str) -> list[str]:
    return re.findall(r"\d+|[^\W\d_]+\.?", testo)


def _parti(testo: str) -> list[tuple[int, str]]:
    """Le parti che si possono cambiare, nell'ordine in cui stanno: (quale pezzo, «a» anno, «m» mese, «g» giorno, «h» ore, «n» minuti, «s» secondi, «p» mattina o sera).
    «?» = una parte della data che a guardarla non si capisce: lo dice il campo (_riconosci)."""
    pezzi, fuori = _pezzi(testo), []
    numeri = [i for i, p in enumerate(pezzi) if p.isdigit()]
    ore = re.search(r"(?<!\d)(\d{1,2})[:.](\d{2})(?:[:.](\d{2}))?(?!\d*[./]\d)(?!\d)", re.sub(r"\d{1,4}\s?[./\-]\s?\d{1,2}\s?[./\-]\s?\d{1,4}", lambda m: "x" * len(m[0]), testo))
    prima = len(re.findall(r"\d+", testo[:ore.start()])) if ore else len(numeri)
    quante = sum(1 for g in ore.groups() if g) if ore else 0
    mesi = [i for i, p in enumerate(pezzi) if not p.isdigit() and date_campo._che_mese(date_campo._piano(p))
            and not any(re.match(s, date_campo._piano(p)) for s in date_campo._SETTIMANA)]
    della_data = [i for posto, i in enumerate(numeri) if not prima <= posto < prima + quante]
    anno = next((i for i in della_data if len(pezzi[i]) == 4 or int(pezzi[i]) > 31), None)
    if anno is None and mesi and len(della_data) == 2:      # «24 dic 26»: l'anno corto sta in fondo
        anno = della_data[1]
    corte = [i for i in della_data if i != anno]
    if mesi or anno is None and len(corte) == 1:            # col mese a parole l'altro numero e' il giorno
        nomi = {i: "g" for i in corte}
    elif len(corte) == 2 and max(alti := [int(pezzi[i]) for i in corte]) > 12:   # «05/24/2026»: il 24 e' il giorno, l'altro e' il mese
        nomi = {i: "g" if n > 12 else "m" for i, n in zip(corte, alti)}
    else:
        nomi = {i: "?" for i in corte}
    for posto, i in enumerate(numeri):
        fuori.append((i, "hns"[posto - prima] if prima <= posto < prima + quante else "a" if i == anno else nomi[i]))
    if len(mesi) > 1 and anno is not None:   # «mar 12 gen 2027»: il martedi' si scrive come marzo, e il mese e' quello accanto all'anno
        mesi = [min(mesi, key=lambda i: abs(i - anno))]
    fuori += [(i, "m") for i in mesi[:1]] + [(i, "p") for i, p in enumerate(pezzi) if ore and not p.isdigit() and i not in mesi and _AM_PM.match(p)]
    return sorted(fuori)


def _scelta(campo, prima: str) -> int | None:
    """Quale parte e' scelta adesso: un colpo di freccia in su, si guarda che cosa e' cresciuto, e uno in giu' per rimetterla com'era. Se e' gia' al massimo, il contrario.
    None = nessuna (la casella della spunta)."""
    era, buoni = _pezzi(prima), {i for i, _q in _parti(prima)}
    for colpo, indietro in ((_SU, _GIU), (_GIU, _SU)):
        campo.tasto(colpo)
        dopo = _pezzi(campo.testo())
        if dopo == era:
            continue
        campo.tasto(indietro)
        if len(dopo) != len(era):
            return None
        mossi = [i for i in buoni if dopo[i] != era[i]]
        cresciuti = [i for i in mossi if era[i].isdigit() and dopo[i].isdigit() and (abs(int(dopo[i]) - int(era[i])) == 1 or int(dopo[i]) <= 1)]
        a_parole = [i for i in mossi if not era[i].isdigit()]
        return (a_parole or cresciuti or mossi or [None])[0]
    return None


def _vai(campo, parti: list, quale: int, da: int | None) -> int | None:
    """Porta sulla parte «quale» (il numero del suo pezzo), contando le frecce a destra dalla parte «da»; poi guarda se c'e' davvero: certi campi hanno una parte che non si vede
    (mattina o sera, in italiano) e contare non basta."""
    ordine = [i for i, _q in parti]
    if da in ordine and da != quale:
        passi = ordine.index(quale) - ordine.index(da)
        for _ in range(passi if passi > 0 else len(ordine) + passi + (1 if campo.ha_la_spunta() else 0)):
            campo.tasto(_DESTRA)
        da = _scelta(campo, campo.testo())
    for _ in range(len(ordine) + 3):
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


def chiesto(testo: str, specie: str, nome: str, oggi: datetime.date | None = None) -> tuple[datetime.date | None, str | None, str]:
    """(giorno, orario, nota) da mettere in un campo di quella specie; None = quella parte resta com'e'. ValueError = non si capisce."""
    giorno, ora, nota = _quando(testo, specie, nome, oggi or datetime.date.today())
    if not giorno and not ora:
        raise ValueError(f"«{nome}» vuole {'un orario come 14:30' if specie == 'un orario' else 'una data come 25/12/2026'}: «{str(testo)[:40]}» non si capisce.")
    return giorno, ora, nota


def spento(nome: str) -> str:
    return f"«{nome}» adesso e' spento (grigio): prima va scelto o riempito qualcos'altro."


def non_preso(nome: str, giorno: datetime.date | None, ora: str | None, fermo_a: str, adesso: str) -> str:
    detto = " ".join(filter(None, [date_campo.scritta(giorno) if giorno else "", ora or ""]))
    return f"«{nome}» non ha preso {detto}: si e' fermato a «{fermo_a}», e adesso c'e' di nuovo «{adesso}». Puo' darsi che accetti solo certe date."


def come_si_legge(quando: datetime.datetime, specie: str) -> str:
    """Una data che il programma da' come data, e non come scritta (il Mac, i calendari). Dove si scrive prima il mese, «03/11/2026» vorrebbe dire due giorni diversi."""
    giorno = f"{quando:%Y-%m-%d}" if _prima_il_mese() else date_campo.scritta(quando)
    return f"{quando:%H:%M}" if specie == "un orario" else giorno if specie == "una data" else f"{giorno} {quando:%H:%M}"


def riempi(campo, testo: str, nome: str = "", oggi: datetime.date | None = None) -> str:
    """Mette quella data (e quell'ora) nel campo e dice com'e' rimasto. ValueError = non si puo', col perche'."""
    era = campo.testo()
    if not campo.acceso():
        raise ValueError(spento(nome))
    giorno, ora, nota = chiesto(testo, _specie(era, campo.stile()), nome, oggi)
    vero, aveva_la_spunta = campo.entra(), not campo.ha_la_spunta() or campo.spuntato()
    try:
        if not aveva_la_spunta:
            campo.spunta()
        parti = _riconosci(campo)
        prima = _valori(era, parti)
        voluti = {**({"a": giorno.year, "m": giorno.month, "g": giorno.day} if giorno else {}),
                  **({"h": int(ora[:2]), "n": int(ora[3:]), "s": 0} if ora else {})}
        preso = _porta(campo, parti, {**prima, **voluti}, "h" if "h" in voluti else "")
        adesso = campo.testo()
        if preso and _dodici(adesso, voluti, parti):
            nota += f" (sono le {ora}: questo campo fa vedere le ore solo fino a dodici)"
        if not preso:   # non resta li' una data a meta': si rimette quella che c'era
            _porta(campo, parti, prima)
            if not aveva_la_spunta:
                campo.spunta(False)
    finally:
        if not vero:
            campo.esci()
    if not preso:
        raise ValueError(non_preso(nome, giorno, ora, adesso, campo.testo()))
    return f"Messo «{adesso}» in «{nome or 'data'}»{nota}"


def _riconosci(campo) -> list[tuple[int, str]]:
    """Che cos'e' ogni parte del campo, chiesto a lui una volta sola. Di «05/06/2026» non si vede qual e' il giorno, e di «24/12/26» nemmeno l'anno: si porta al massimo la prima,
    e da dove si ferma si capisce (12 = il mese, 30 o 31 = il giorno, 99 = l'anno). Quello che si sposta torna a posto alla fine (_porta)."""
    parti = _parti(campo.testo())
    dubbie = [i for i, q in parti if q == "?"]
    if not dubbie:
        return parti
    if len(dubbie) == 1:
        nomi = "m" if any(q == "g" for _i, q in parti) else "g"
    else:
        massimo = 31
        if _vai(campo, parti, dubbie[0], None) is not None:
            campo.tasto(_FINE)
            massimo = int(_pezzi(campo.testo())[dubbie[0]] or 0)
        nomi = "mga" if massimo <= 12 else "gma" if massimo <= 31 else "amg"
    chi = dict(zip(dubbie, nomi))
    return [(i, chi.get(i, q)) for i, q in parti]


def _valori(testo: str, parti: list) -> dict:
    """Quello che c'e' scritto, parte per parte (le ore da 0 a 23)."""
    pezzi, fuori = _pezzi(testo), {}
    for i, q in parti:
        if i < len(pezzi) and q != "p":
            fuori[q] = int(pezzi[i]) if pezzi[i].isdigit() else date_campo._che_mese(date_campo._piano(pezzi[i])) if q == "m" else None
    sera = next((i for i, q in parti if q == "p"), None)
    if sera is not None and sera < len(pezzi) and fuori.get("h") is not None:
        fuori["h"] = fuori["h"] % 12 + (12 if _DOPO_PRANZO.match(pezzi[sera]) else 0)
    return {q: n for q, n in fuori.items() if n is not None}


def _diverse(testo: str, voluti: dict, parti: list) -> list[str]:
    """Le parti che non sono ancora come si vuole. L'anno si confronta con le cifre che il campo fa vedere."""
    adesso, pezzi = _valori(testo, parti), _pezzi(testo)
    corto = any(q == "a" and i < len(pezzi) and len(pezzi[i]) <= 2 for i, q in parti)
    return [q for q in "amghns" if q in adesso and q in voluti and (adesso[q] % 100 != voluti[q] % 100 if q == "a" and corto else adesso[q] != voluti[q])]


def _dodici(testo: str, voluti: dict, parti: list) -> bool:
    """Le ore sono giuste, ma il campo le conta fino a dodici e non dice se e' mattina o sera: per le 14:30 fa vedere «02:30»."""
    adesso = _valori(testo, parti).get("h")
    return "h" in voluti and adesso is not None and adesso != voluti["h"] and adesso == (voluti["h"] % 12 or 12) and not any(q == "p" for _i, q in parti)


def _porta(campo, parti: list, voluti: dict, per_forza: str = "") -> bool:
    """Le parti diverse da come si vogliono, finche' ci sono tutte: il 31 entra solo quando il mese e' tornato il suo, e percio' puo' volerci un giro in piu'.
    «per_forza»: le ore chieste si scrivono comunque una volta, perche' un «02» che c'e' gia' puo' voler dire le due di notte."""
    for giro in range(4):
        mancano = _diverse(campo.testo(), voluti, parti)
        if giro or not per_forza:
            mancano = [q for q in mancano if q != "h" or not _dodici(campo.testo(), voluti, parti)]
        elif not any(q == "p" for _i, q in parti):
            mancano = [q for q in "amghns" if q in mancano or q in per_forza]
        if not mancano:
            return True
        if giro < 3:
            _metti(campo, parti, voluti, mancano)
    return False


def _metti(campo, parti: list, voluti: dict, quali: list) -> None:
    da = _scelta(campo, campo.testo())
    for q in "amgphns":  # l'anno e il mese prima del giorno: il 31 c'e' solo se il mese ne ha trentuno; mattina o sera prima delle ore
        sua = next((i for i, x in parti if x == q), None)
        if sua is None or ("h" if q == "p" else q) not in quali:
            continue
        da = _vai(campo, parti, sua, da)
        if da is None:
            continue
        if q == "p":
            campo.batti("a" if voluti["h"] < 12 else "p")
            continue
        n, era = voluti[q], _pezzi(campo.testo())[sua]
        if q == "h" and any(x == "p" for _i, x in parti):
            n = n % 12 or 12
        elif q == "h" and n <= 12 and era.isdigit() and 0 < int(era) <= 12:
            campo.batti("13")   # se fa vedere «01» conta fino a dodici senza dire se e' mattina o sera, e «09» battuto di pomeriggio vorrebbe dire le ventuno: si scende da qui
            if int(_pezzi(campo.testo())[sua]) != 13:
                for _ in range(13 - n):
                    campo.tasto(_GIU)
                continue
        campo.batti(f"{n:04d}" if q == "a" and len(era) != 2 else f"{n % 100:02d}")


def scrivi(e: dict, testo: str) -> str | None:
    if mac.altrove():
        return mac.le_date().scrivi(e, testo)
    if isinstance(e["data"], dict):   # il campo di una pagina, nel browser
        return date_web.scrivi(e, testo)
    return riempi(Campo(e["data"]), testo, e.get("n") or "data")


def sotto_il_cursore() -> int | dict | None:
    """Il campo data che ha il cursore adesso, se ce n'e' uno: le lettere battute li' dentro («3 novembre 2026») si perderebbero."""
    if mac.altrove():
        return mac.le_date().sotto_il_cursore()
    if os.name != "nt":
        return None
    try:
        c, _w, u = _finestre()
        davanti = u.GetForegroundWindow()
        if date_web.di_un_browser(davanti):
            return date_web.sotto_il_cursore(int(davanti))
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
    if mac.altrove():
        return mac.le_date().prima_il_mese()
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
