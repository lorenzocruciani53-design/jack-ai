"""Pulsanti, campi e testi veri della finestra in primo piano, letti con le funzioni di accessibilita'
di Windows (quelle degli screen reader): Jack clicca il nome giusto invece di indovinare la
posizione da un'immagine, e vede cosa c'e' scritto nei campi e dove sta il cursore. Si legge solo la
finestra che l'utente ha davanti, e solo quando serve: niente resta salvato.
Sul Mac la stessa cosa la fa l'accessibilita' del Mac (app/mac.py, mac.interroga), con gli stessi tipi.
"""
from __future__ import annotations

import contextvars
import os
import queue
import re
import threading
import time

from . import a_vista, avvisi, campi_data, date_web, elenchi_grandi, finestra_file, griglie, icone, insieme, occupati, parole_pc, pc_pagina, quale_riga, tabelle
from .strato import mac

MASSIMO = 120
MASSIMO_DOPO = 70   # dopo un'azione l'elenco aggiornato arriva da solo: piu' corto
MASSIMO_TESTI = 40  # i testi semplici (etichette, messaggi) non devono coprire i pulsanti
TIPI = {
    "Button": "pulsante", "SplitButton": "pulsante", "Edit": "campo di testo", "Document": "area di testo",
    "Hyperlink": "link", "ListItem": "voce di elenco", "TreeItem": "voce", "MenuItem": "voce di menu",
    "TabItem": "scheda", "CheckBox": "casella", "RadioButton": "scelta", "ComboBox": "menu a tendina",
    "DataItem": "riga", "Slider": "cursore", "Text": "testo",
}
# Tipi che di solito non si cliccano: contano solo se il programma dice che si possono premere (icone e pulsanti fatti a modo suo).
_CAMPI = ("Edit", "Document", "ComboBox")
_SEGNI = ("ProgressBar",)  # non si cliccano: dicono solo che la pagina sta ancora caricando
_INTESTAZIONI = ("Header", "HeaderItem")  # i nomi delle colonne di una tabella (tabelle.py)
_PEZZI = ("ScrollBar", "TitleBar")  # quello che hanno dentro (le freccine per scorrere, i tre pulsanti in alto) non e' roba del programma
_DI_FINESTRA = {"Minimize": "riduci", "Maximize": "ingrandisci", "Restore": "ingrandisci", "Close": "chiudi"}  # come li chiama Windows, in ogni lingua
_TANTE = ("DataItem", "ListItem", "TreeItem", "Text", "Hyperlink")  # quando sono troppe restano fuori le ultime di queste, mai un campo o un pulsante
_CARICA = parole_pc.CARICA
_ultimi: list[dict] = []  # l'ultimo elenco mostrato: i numeri si riferiscono a questo
_ultimi_di: dict[str, list[dict]] = {}  # lo stesso, per ogni chat: i numeri di una non valgono per un'altra
# Per ogni chat, la fila di gesti in corso (pc_passi): quale, l'elenco che Jack aveva davanti quando l'ha decisa, tutto quello che c'era.
_FILE: dict[str, tuple[str, list[dict], dict | None]] = {}
ATTESA_NOME = 3.0  # secondi: dentro una fila, per la voce che compare solo dopo il gesto prima (un menu, la finestra dopo)
# Come sta un elemento (proprieta' di Windows): premuto o spuntato, scelto, aperto. Le parole sono le stesse del browser di Jack.
_PREMUTO, _SCELTO, _APERTO, _SI_PREME, _VALE, _DA, _A = 30086, 30079, 30070, 30031, 30047, 30049, 30050
NON_TROVATO = ("se c'e' un avviso davanti (pulsante «Continua», «Chiudi», «Non ora») chiudilo prima; se e' un contatto, "
               "una chat, una mail o un file, scrivilo nella casella «Cerca» del programma (non nella barra degli "
               "indirizzi del browser); senza «cerca» vedi tutto l'elenco. pc_guarda_schermo solo se la finestra non "
               "si lascia leggere.")


class Errore(Exception):
    pass


class Impegnato(Errore):
    """Il programma sta lavorando e non risponde a nessuno."""


class Altrove(Errore):
    """Quello che Jack cerca stava nella finestra di prima, o davanti c'e' una finestra dei file: insieme all'errore gli serve l'elenco di quella che c'e' adesso."""


class Tanti(Errore):
    """Con quel nome ce n'e' piu' d'uno: scegliere tocca a Jack."""


class Spento(Errore):
    """C'e', ma adesso e' grigio: cliccarlo per un'altra strada non cambierebbe niente."""


def _elenco() -> list[dict]:
    """L'ultimo elenco mostrato alla chat di adesso."""
    chat = insieme.chat_adesso()
    if not chat:
        return _ultimi
    while len(_ultimi_di) > 50:
        _ultimi_di.pop(next(iter(_ultimi_di)))
    return _ultimi_di.setdefault(chat, [])


def in_fila(serie) -> None:
    """Comincia una fila di gesti: i numeri che usera' sono quelli dell'elenco che Jack ha davanti adesso."""
    from . import riscontro
    chat = insieme.chat_adesso() or ""
    if serie and (_FILE.get(chat) or ("",))[0] != str(serie):
        while len(_FILE) > 50:
            _FILE.pop(next(iter(_FILE)))
        _FILE[chat] = (str(serie), list(_elenco()), riscontro.ultimo_letto())


_DA_DOVE: dict[str, tuple[int, str]] = {}   # per ogni chat, di che finestra era l'ultimo elenco


def _segna_da_dove(dati: dict) -> None:
    while len(_DA_DOVE) > 50:
        _DA_DOVE.pop(next(iter(_DA_DOVE)))
    _DA_DOVE[insieme.chat_adesso() or ""] = (int(dati.get("hwnd") or 0), str(dati.get("finestra") or ""))


def _un_altra(letto: dict, nome: str) -> str:
    """«Pencil», e davanti intanto si e' aperta «Stampa»: l'errore di prima («chiama di nuovo pc_elementi») non lo diceva, e l'AI riprovava uguale (24/12/2026)."""
    prima = _DA_DOVE.get(insieme.chat_adesso() or "")
    if not prima or not prima[0] or not letto.get("hwnd") or prima[0] == letto["hwnd"] or not letto.get("finestra"):
        return ""
    return (f"«{nome[:60]}» non c'e' qui: davanti adesso c'e' «{str(letto['finestra'])[:60]}», non piu' «{prima[1][:60]}». Se questa finestra ti serve usa quello che c'e' dentro; "
            "se no chiudila (pc_premi_tasti con «esc») e poi rifai il gesto di prima.")


_CERCATI: dict[str, tuple] = {}   # per ogni chat, i numeri con cui l'utente chiama la cosa che vuole: «la fattura 118»
_GIA_CERCATO: dict[tuple, tuple[float, str]] = {}   # (finestra, numero) -> quando, che cosa si e' trovato: non si rifa' a ogni gesto


def cercati(numeri) -> None:
    """Quello che l'utente ha chiesto di trovare, detto dal server a ogni gesto."""
    while len(_CERCATI) > 50:
        _CERCATI.pop(next(iter(_CERCATI)))
    _CERCATI[insieme.chat_adesso() or ""] = tuple(str(n)[:40] for n in numeri or ())[:quale_riga.MASSIMO] if isinstance(numeri, (list, tuple)) else ()


class NonSiLegge(Errore):
    """Una finestra senza pulsanti leggibili (un gioco, un disegno): il resto lo si legge dall'immagine."""


def _uia():
    if os.name != "nt":
        raise Errore("Qui non c'e' uno schermo da leggere.")
    import ctypes
    from ctypes import wintypes
    try:
        import comtypes
        import comtypes.client
        comtypes.CoInitialize()  # ogni filo che usa Windows cosi' deve presentarsi
        U = comtypes.client.GetModule("UIAutomationCore.dll")
    except (ImportError, OSError) as e:
        raise Errore("Manca il componente per leggere le finestre: usa pc_guarda_schermo.") from e
    u = ctypes.windll.user32
    u.SetProcessDPIAware()  # coordinate in pixel veri, anche con lo schermo ingrandito
    u.GetForegroundWindow.restype = wintypes.HWND
    return U, comtypes.client.CreateObject(U.CUIAutomation, interface=U.IUIAutomation), u


def _stato(e, tipo: str) -> str:
    """Spuntata o no, scelta, aperta, spento: quello che una persona vede guardando il pulsante."""
    def vale(proprieta: int):
        v = e.GetCachedPropertyValueEx(proprieta, True)
        return v if isinstance(v, (int, bool)) else None  # se il programma non lo dice torna un'altra cosa
    s = []
    try:
        if tipo in ("CheckBox", "Button", "SplitButton", "MenuItem") and (v := vale(_PREMUTO)) is not None:
            s += [("non spuntata", "spuntata", "a meta'")[v]] if tipo == "CheckBox" and 0 <= v <= 2 else ["attivo"] if v == 1 else []
        elif tipo in ("RadioButton", "TabItem", "ListItem", "DataItem", "TreeItem") and (v := vale(_SCELTO)) is not None:
            s += ["scelta" if v else "non scelta"] if tipo == "RadioButton" else (["aperta"] if tipo == "TabItem" else ["scelta"]) if v else []
        if tipo in ("ComboBox", "MenuItem", "SplitButton", "Button") and vale(_APERTO) == 1:
            s.append("aperto")
        if tipo == "Slider":
            s.append("da {:g} a {:g}".format(e.GetCachedPropertyValue(_DA), e.GetCachedPropertyValue(_A)))
        if tipo != "Text" and not e.CachedIsEnabled:
            s.append("spento")
    except Exception:  # noqa: BLE001 - certi programmi non rispondono: si resta senza
        pass
    return ", ".join(s)


# Nomi che ha messo la fabbrica, non chi ha fatto il programma: «QToolButton», «TSpeedButton», «toolStripButton3». Non dicono niente: quel pulsante e' senza nome, e lo si va a leggere (icone.py).
_DI_FABBRICA = re.compile(r"(?:Q[A-Z][a-z]\w*|wx[A-Z]\w*|T[A-Z][a-z]\w*(?:Button|Btn|Edit|Panel|Label|Image|Grid|Bar|Box)\d*|Gtk[A-Z]\w*|J[A-Z][a-z]\w*|Afx\w*|qt_\w+|(?i:tool[ _-]?strip[ _-]?(?:split|drop[ _-]?down)?[ _-]?(?:button|item)[ _-]?\d*|"
                          r"(?:push|radio|check|speed|bit|image|icon|pic|picture|cmd|command|ctl|tool|tsb?|tb|link|group|list|combo|text)?[ _-]?(?:button|btn|box|label|lbl|panel|pnl|widget|control|image|picture|img|icon|pane|container|element|item|div|span)[ _-]?\d*|"
                          r"(?:command|cmd)[ _-]?\d+))")


# Le marche di pulsanti piu' usate, e le parole di chi disegna le finestre: «barButtonItem4», «guna2Button4», «ID_FILE_SAVE», «tsbElimina» (revisione del 25/12/2026).
_DI_CASA = re.compile(r"(?i)(?:btns?|buttons?|cmd|command|tool|tools|toolbar|tb|tsb|tsmi|tsddb|sbtn|bbi|lnk|link|img|image|ico|icon|pic|picture|pb|rb|chk|check|cb|cbx|radio|txt|text|lbl|label|frm|form|uc|ctl|ctrl|control|user|part|item|items|bar|strip|split|drop|down|dropdown|nav|menu|mnu|"
                      r"group|box|panel|pnl|pane|page|tab|grid|list|combo|edit|widget|container|element|div|span|push|speed|bit|toggle|simple|standard|default|base|custom|my|round|rounded|circular|circle|flat|large|small|big|ex|adv|x|ui|wx|gtk|qt|afx|mfc|vcl|"
                      r"rad|ultra|krypton|guna|gunaui|material|metro|bunifu|siticone|xam|dx|dev|sf|c|janus|fluent|ribbon|poison|cyber|elegant|telerik|infragistics|syncfusion|component|comp|mat|react|mui|ant|el|ember|sc|id|idc|idm|idr|idb|\d+)")


def _di_fabbrica(nome: str) -> bool:
    """Tolte le parole di chi disegna le finestre e i numeri non resta niente: «krypton Button 4»."""
    parole = re.findall(r"[^\W\d_]+|\d+", re.sub(r"(?<=[a-z\d])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", nome))
    return bool(parole) and all(_DI_CASA.fullmatch(p) for p in parole) and (any(p.isdigit() for p in parole) or "menu" not in nome.lower())   # «menuButton» dice che cos'e', «menuButton3» no


def _nome_nascosto(aiuto, codice) -> str:
    """Un pulsante fatto solo di un'icona: come lo chiama la spiegazione che compare col mouse, o il programma («btnSalvaTutto»)."""
    if str(aiuto or "").strip():
        return " ".join(str(aiuto).split())[:80]
    codice = str(codice or "").rsplit(".", 1)[-1].strip()
    if _DI_FABBRICA.fullmatch(codice) or _di_fabbrica(codice):
        return ""
    codice = re.sub(r"^(?:ctl\d+|IDC?|ID[MRB]|PART)_(?=\w)", "", codice)
    nome = re.sub(r"(?i)^(btn|button|cmd|tool|img|ico|icon|tsb|tsmi|tsddb|sbtn|bbi|lnk|pb|pic|mnu)(?:_|(?-i:(?=[A-Z])))|_?(btn|button|icon)\d*$", "", codice)
    nome = " ".join(re.sub(r"(?<=[a-z])(?=[A-Z])|[_\-]+", " ", nome).split())
    return nome[:60] if len(re.findall(r"[^\W\d_]", nome)) >= 3 and not re.search(r"\d{3}", nome) else ""


# Quello che sta sopra una finestra ma non si usa: suggerimenti, ombre, bordi, la barra di Windows.
_NON_RIQUADRI = re.compile(r"(?i)tooltip|shadow|glow|bordereffect|^ime$|msctfime|ghost|_\w*traywnd$|^progman$|^workerw$")
_CONTENITORI = ("Window", "Pane", "Group", "Tab", "TabItem", "ToolBar", "MenuBar", "Menu", "Custom", "TitleBar", "StatusBar", "Document", "List", "Tree",
                "DataGrid", "Table", "DataItem", "TreeItem", "Header")


def _riquadri(finestra: int) -> list[tuple[int, str]]:
    """Menu, tendine e riquadri che il programma ha aperto in una finestrella a parte, sopra la sua: (maniglia, classe), dal piu' in alto.
    Chi guarda solo la finestra davanti non li vede, o ne vede un pezzo."""
    import ctypes
    from ctypes import wintypes
    u, dwm = ctypes.WinDLL("user32"), ctypes.WinDLL("dwmapi")
    u.GetWindow.argtypes, u.GetWindow.restype = [wintypes.HWND, wintypes.UINT], wintypes.HWND
    u.GetAncestor.argtypes, u.GetAncestor.restype = [wintypes.HWND, wintypes.UINT], wintypes.HWND
    u.GetWindowLongW.argtypes, u.IsWindowVisible.argtypes = [wintypes.HWND, ctypes.c_int], [wintypes.HWND]
    u.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    dwm.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
    suo, pid, nome, r, coperta = wintypes.DWORD(), wintypes.DWORD(), ctypes.create_unicode_buffer(200), wintypes.RECT(), wintypes.DWORD()
    u.GetWindowThreadProcessId(finestra, ctypes.byref(suo))
    fuori, h = [], u.GetWindow(finestra, 3)  # quella subito sopra, e cosi' via
    for _ in range(500):
        if not h:
            break
        if u.IsWindowVisible(h) and not u.GetWindowLongW(h, -20) & 0x20:  # 0x20: i clic ci passano attraverso (una cornice, un effetto)
            u.GetWindowThreadProcessId(h, ctypes.byref(pid))
            u.GetClassNameW(h, nome, 200)
            u.GetWindowRect(h, ctypes.byref(r))
            if ((pid.value == suo.value or nome.value == "#32768" or u.GetAncestor(h, 3) == finestra)
                    and r.right - r.left > 12 and r.bottom - r.top > 12 and not _NON_RIQUADRI.search(nome.value)
                    and not (dwm.DwmGetWindowAttribute(h, 14, ctypes.byref(coperta), 4) == 0 and coperta.value)):
                fuori.append((int(h), nome.value))
        h = u.GetWindow(h, 3)
    return fuori[::-1][:12]


# I tipi com'erano prima di quelli di adesso (MSAA), e i segni che dicono come sta un elemento.
_TIPI_ANTICHI = {12: "MenuItem", 28: "DataItem", 29: "DataItem", 30: "Hyperlink", 34: "ListItem", 36: "TreeItem", 37: "TabItem", 41: "Text", 42: "Edit",
                 43: "Button", 44: "CheckBox", 45: "RadioButton", 46: "ComboBox", 47: "ComboBox", 51: "Slider", 56: "SplitButton", 57: "SplitButton",
                 62: "SplitButton"}


def _stato_antico(tipo: str, segni: int) -> str:
    s = []
    if tipo in ("CheckBox", "RadioButton"):
        fatto = "a meta'" if segni & 0x20 else "spuntata" if segni & 0x10 else "non spuntata"
        s.append(fatto if tipo == "CheckBox" else "scelta" if segni & 0x10 else "non scelta")
    elif tipo == "MenuItem" and segni & 0x10:
        s.append("attivo")
    elif tipo in ("TabItem", "ListItem", "DataItem", "TreeItem") and segni & 0x2:
        s.append("aperta" if tipo == "TabItem" else "scelta")
    if segni & 0x1 and tipo != "Text":
        s.append("spento")
    return ", ".join(s)


def _all_antica(finestra: int, limite: int = 300, secondi: float = 0.6) -> list[dict]:
    """Le stesse cose chieste come si faceva una volta (MSAA). Certi menu e programmi, al modo nuovo, rispondono che dentro non hanno niente, e
    invece le voci ci sono tutte: nome, posto, spente o no."""
    import ctypes
    from ctypes import wintypes

    import comtypes.client
    from comtypes.automation import VARIANT
    comtypes.CoInitialize()   # puo' girare in un filo suo (_antica_entro)
    risposta = ctypes.c_size_t()
    if not ctypes.windll.user32.SendMessageTimeoutW(wintypes.HWND(finestra), 0, 0, 0, 2, 300, ctypes.byref(risposta)):
        return []  # e' bloccato: aspetterebbe anche Jack
    A = comtypes.client.GetModule("oleacc.dll")
    libreria, radice = ctypes.WinDLL("oleacc"), ctypes.POINTER(A.IAccessible)()
    if libreria.AccessibleObjectFromWindow(wintypes.HWND(finestra), 0xFFFFFFFC, ctypes.byref(A.IAccessible._iid_), ctypes.byref(radice)):
        return []
    fuori, fine = [], time.time() + secondi

    def uno(chi, quale: int) -> bool:
        """Lo mette nell'elenco; True = si vede, e si puo' guardare dentro."""
        try:
            segni = int(chi.accState(quale) or 0)
            if segni & 0x18000 and segni & 0x8000:  # invisibile
                return False
            tipo = _TIPI_ANTICHI.get(chi.accRole(quale))
            if tipo and not segni & 0x10000:
                x, y, w, h = chi.accLocation(quale)
                password, nome = bool(segni & 0x20000000), " ".join(str(chi.accName(quale) or "").split())
                legge = tipo in _CAMPI and not password
                valore = " ".join(str(chi.accValue(quale) or "").split()) if legge else ""
                if w >= 4 and h >= 4 and (nome or tipo in _CAMPI):
                    fuori.append({"n": nome, "t": "Text" if tipo == "Edit" and segni & 0x40 else tipo, "x": x + w // 2, "y": y + h // 2, "z": (x, y, x + w, y + h), "p": password,
                                  "v": valore, "c": bool(segni & 0x4), "s": _stato_antico(tipo, segni)})
        except Exception:  # noqa: BLE001 - questo non risponde: gli altri si'
            pass
        return True

    def scendi(chi, profondo: int) -> None:
        quanti, presi = min(int(chi.accChildCount or 0), 500), ctypes.c_long()
        if not quanti:
            return
        figli = (VARIANT * quanti)()
        if libreria.AccessibleChildren(chi, 0, quanti, figli, ctypes.byref(presi)) not in (0, 1):
            return
        for v in figli[:presi.value]:
            if len(fuori) >= limite or time.time() > fine:
                return
            try:
                v = v.value
                if isinstance(v, int):
                    uno(chi, v)
                    continue
                sotto = v.QueryInterface(A.IAccessible)
            except Exception:  # noqa: BLE001
                continue
            if uno(sotto, 0) and profondo < 12:
                try:
                    scendi(sotto, profondo + 1)
                except Exception:  # noqa: BLE001
                    pass
    scendi(radice, 0)
    return fuori


def _a_piani(U, auto, radice, cache, secondi: float = 1.5) -> list:
    """La finestra un piano alla volta, senza entrare nei menu a tendina: con una tendina classica aperta (ComboLBox) Windows crede che accanto
    alla lista ci siano la barra e tutte le finestre del PC, e chi chiede «tutto quello che c'e' dentro» gira in tondo."""
    apre = {getattr(U, f"UIA_{n}ControlTypeId") for n in _CONTENITORI}
    qualunque, fine, fuori = auto.CreateTrueCondition(), time.time() + secondi, []

    def scendi(dentro) -> None:
        figli = dentro.FindAllBuildCache(U.TreeScope_Children, qualunque, cache)
        for i in range(figli.Length):
            e = figli.GetElement(i)
            fuori.append(e)
            if e.CachedControlType in apre and time.time() < fine:
                scendi(e)
    scendi(radice)
    return fuori


def _in_mezzo(z: tuple, una: tuple, altra: tuple) -> bool:
    """Il centro di «z» sta fra la scritta e il campo? Allora quella scritta non e' la sua."""
    centri = [((q[0] + q[2]) / 2, (q[1] + q[3]) / 2) for q in (una, altra)]
    x, y = (z[0] + z[2]) / 2, (z[1] + z[3]) / 2
    dentro = lambda grande, piccolo: grande[0] <= piccolo[0] and grande[1] <= piccolo[1] and grande[2] >= piccolo[2] and grande[3] >= piccolo[3]
    return not dentro(z, altra) and not dentro(altra, z) and min(c[0] for c in centri) - 6 <= x <= max(c[0] for c in centri) + 6 and \
        min(c[1] for c in centri) - 6 <= y <= max(c[1] for c in centri) + 6


def _etichette(voci: list[dict]) -> list[dict]:
    """Un campo o una casella che il programma lascia senza nome prende la scritta che gli sta accanto, come la capisce una persona: per un campo quella a
    sinistra sulla stessa riga, o appena sopra; per una casella quella a destra. «vero» = il nome che gli da' il programma, per ritrovarlo."""
    scritte = [e for e in voci if e["t"] == "Text" and e.get("z") and len(e["n"].strip()) <= 60 and re.search(r"[^\W\d_]", e["n"])]
    altri = [e for e in voci if e["t"] != "Text" and e.get("z")]
    solo = lambda e: re.sub(r"\s+", " ", e["n"]).strip(" :*") if e else ""  # noqa: E731
    for c in altri if scritte else ():
        if not c["n"].strip() and c["t"] in (*_CAMPI, "Slider", "CheckBox", "RadioButton") and (nome := solo(_accanto(c, scritte, altri))):
            c["vero"], c["n"] = c["n"], nome
    # Molti programmi di Windows danno al campo la scritta messa prima di lui nel codice, non quella che ha accanto: il campo della data si chiamava «Note», come quello delle note, e la data finiva li' (31/12/2026)
    nomi, quanti = {solo(s) for s in scritte}, [solo(c) for c in altri if c["t"] in _CAMPI]
    storti = [c for c in altri if c["t"] in _CAMPI and "vero" not in c and solo(c) in nomi and c.get("z") and quanti.count(solo(c)) > 1]   # due campi «Note»: uno dei due mente. «[ ] ore [ ] minuti», con la scritta a destra, va gia' bene
    if storti and len(altri) <= 400:
        giusti = {id(c): _accanto(c, scritte, altri) for c in altri if c["t"] in _CAMPI}
        for c in storti:
            sua = giusti[id(c)]
            if sua and solo(sua) != solo(c) and solo(sua) not in quanti and any(x is not c and solo(giusti.get(id(x))) == solo(c) for x in altri if x["t"] in _CAMPI):
                c["vero"], c["n"] = c["n"], solo(sua)
    return voci


def _accanto(c: dict, scritte: list[dict], altri: list[dict]) -> dict | None:
    """La scritta di quel campo, com'e' messa sullo schermo. None = non ce n'e' una sua."""
    a, b, d, f = c["z"]
    if c["t"] == "Document" and f - b > 300 or any(x["t"] == "ComboBox" and x is not c and x["z"][0] <= a and x["z"][1] <= b and x["z"][2] >= d and x["z"][3] >= f
                                                   for x in altri):
        return None  # la pagina di un programma non e' un campo da riempire; la casella dentro una tendina e' la tendina
    u, trovate = min(max(f - b, 18), 60), []   # quanto e' alta una riga: su uno schermo ingrandito le distanze crescono con lei
    for s in scritte:
        sa, sb, sd, sf = s["z"]
        in_riga = b - 3 <= (sb + sf) / 2 <= f + 3
        if c["t"] in ("CheckBox", "RadioButton"):
            lontano = sa - d if in_riga and -4 <= sa - d <= 2.5 * u else None
        elif in_riga and -6 <= a - sd <= 10 * u:
            lontano = a - sd
        else:
            lontano = 1000 + b - sf if -4 <= b - sf <= 1.1 * u and abs(sa - a) <= 1.2 * u else None
        if lontano is not None:
            trovate.append((lontano, s))
    sua = min(trovate, key=lambda t: t[0])[1] if trovate else None
    return sua if sua and not any(x is not c and _in_mezzo(x["z"], sua["z"], c["z"]) for x in altri) else None


def _ascolta(finestra: int, secondi: float = 5.0) -> bool:
    """Il programma risponde? Mentre apre un file grande o ricalcola non ascolta nessuno, e le domande qui sotto resterebbero appese una per una, anche per un minuto. Gli si
    manda un messaggio vuoto: chi e' libero risponde in un attimo, chi ci sta mettendo un po' lo si aspetta qualche secondo."""
    import ctypes
    fine = time.time() + secondi
    while elenchi_grandi._manda(finestra, 0) is None:
        if ctypes.get_last_error() in (5, 1400):   # e' di un amministratore, o si e' chiusa adesso: lo dira' chi la legge
            return True
        if time.time() >= fine:
            return False
        time.sleep(0.2)
    return True


TEMPO_LETTURA = 6.0                # secondi per una finestra: di solito bastano pochi decimi. Con 8, una che non risponde costava 12 secondi in tutto su un PC lento (25/12/2026)
_LETTORI: list = []                # i fili liberi, pronti a leggere
_APPESE: dict[int, object] = {}    # finestra -> il segnale che la sua risposta, chiesta da troppo, e' arrivata


class _Lettore:
    """Un filo che fa le domande alle finestre. Una domanda a Windows non si puo' interrompere: la fa lui, e se non torna in tempo si va avanti senza. Finche' risponde resta sempre lo
    stesso: presentarsi a Windows a ogni lettura consumerebbe memoria."""

    def __init__(self):
        self.fila = queue.SimpleQueue()
        threading.Thread(target=self._gira, daemon=True, name="jack-lettore").start()

    def _gira(self) -> None:
        while True:
            contesto, fai, esito, fatto = self.fila.get()
            try:
                esito.append((contesto.run(fai), None))
            except BaseException as e:  # noqa: BLE001 - lo riceve chi ha chiesto
                esito.append((None, e.with_traceback(None)))
            basta = len(_LETTORI) >= 4
            if not basta:
                _LETTORI.append(self)
            fatto.set()
            if basta:
                return
            contesto = fai = esito = fatto = None


def _da_parte(fai) -> tuple[list, threading.Event]:
    """Una lettura in un altro filo: (dove arriva l'esito, il segnale che e' arrivato)."""
    try:
        chi = _LETTORI.pop()
    except IndexError:
        chi = _Lettore()
    esito, fatto = [], threading.Event()
    chi.fila.put((contextvars.copy_context(), fai, esito, fatto))
    return esito, fatto


def _antica_entro(finestra: int, **quanto) -> list[dict]:
    """Il modo vecchio con un tempo massimo: guardava l'orologio fra una domanda e l'altra, ma una domanda sola, a «Servizi» che si stava riempiendo, e' durata 54 secondi (26/12/2026)."""
    if os.name != "nt" or mac.altrove():
        return _all_antica(finestra, **quanto)
    esito, fatto = _da_parte(lambda: _all_antica(finestra, **quanto))
    if not fatto.wait(quanto.get("secondi", 0.6) + 1.5):
        return []
    trovati, errore = esito[0]
    if errore:
        raise errore
    return trovati


def _a_occhio(finestra: int, dietro: bool) -> dict:
    """La finestra non ha ancora finito di dire che cosa c'e' dentro: quello che si vede, letto nell'immagine (a_vista.py)."""
    from . import dove_app, mano, posto
    if not dietro:
        dati = a_vista.aggiungi({"finestra": posto._titolo(finestra), "elementi": [], "hwnd": finestra, "tick": mano.adesso(), "app": dove_app._exe(finestra)})
        if dati.get("a_vista"):
            return {**dati, "lenta": True}
    raise Impegnato(f"«{posto._titolo(finestra)[:80]}» ci mette troppo a dire che cosa c'e' dentro: sta ancora caricando, o e' troppo grande. Aspetta con pc_aspetta quello che deve comparire "
                    "e poi riguarda, oppure guardala con pc_guarda_schermo.")


def _se_cambia(fai):
    """Una cosa sparita proprio mentre si leggeva la finestra (0x80040201) faceva fallire tutta la lettura, e una pagina si leggeva nell'immagine, senza piu' i suoi campi: si rilegge."""
    for volta in range(3):
        try:
            return fai()
        except Exception as e:  # noqa: BLE001
            if getattr(e, "hresult", 0) != -2147220991 or volta == 2:
                raise
            time.sleep(0.05)


def _interroga(altri: tuple = (), limite: int = 600, finestra: int | None = None, nascosti: bool = False, entro: float = 0.0) -> dict:
    """Che cosa c'e' in una finestra, con un tempo massimo. Con un elenco che si riempiva proprio mentre Jack lo leggeva («Servizi» appena aperta, 25/12/2026), o con la tabella enorme di
    un programma che non si conosce, la domanda durava anche 97 secondi e Jack restava appeso. Se intanto compare un elenco lungo si riparte dalla strada che gli gira intorno; se la
    risposta non arriva si legge quello che si vede, e finche' quella domanda e' ancora aperta non se ne fanno altre. «entro»: una seconda lettura, per vedere se la finestra sta ferma;
    se non arriva in quei secondi resta buona la prima ({"scaduta": True})."""
    fai = lambda: _se_cambia(lambda: _chiedi(altri, limite, finestra, nascosti))  # noqa: E731
    if os.name != "nt" or mac.altrove():
        return fai()
    from . import posto
    quale, dietro = int(finestra or posto._davanti() or 0), bool(finestra or nascosti)
    if (vecchia := _APPESE.get(quale)) is not None and not vecchia.is_set():
        return {"scaduta": True} if entro else _a_occhio(quale, dietro)
    _APPESE.pop(quale, None)
    inizio, rifatta, massimo = time.time(), False, entro or TEMPO_LETTURA
    esito, fatto = _da_parte(fai)
    while not fatto.wait(max(0.05, min(1.2, inizio + massimo - time.time()))):
        if time.time() - inizio >= massimo:
            if len(_APPESE) > 50:
                _APPESE.clear()
            _APPESE[quale] = fatto
            if entro:
                return {"scaduta": True}
            print(f"[elementi] «{posto._titolo(quale)[:60]}» non ha risposto in {TEMPO_LETTURA:g} secondi: letta guardandola")
            return _a_occhio(quale, dietro)
        if not rifatta and _ascolta(quale, 0) and elenchi_grandi.comparsi(quale, inizio):
            rifatta = True
            esito, fatto = _da_parte(fai)
    dati, errore = esito[0]
    if errore is not None:
        raise errore
    return dati


def _chiedi(altri: tuple = (), limite: int = 600, finestra: int | None = None, nascosti: bool = False) -> dict:
    """Separata per le prove: qui si parla davvero con Windows. «finestra» = una finestra precisa (hwnd),
    se no quella in primo piano; «nascosti» = anche cio' che non si vede (le schede di un browser ridotto a icona)."""
    if mac.altrove():
        from . import posto
        try:
            dati = {"hwnd": finestra or posto._davanti(), **mac.interroga(limite, nascosti, **({"finestra": finestra} if finestra else {}))}
            dati = finestra_file.col_suo_nome({**dati, "elementi": _etichette(campi_data.col_loro_nome(dati["elementi"]))})
            return dati if finestra or nascosti else icone.nomina(a_vista.aggiungi(dati))
        except mac.ErroreMac as e:
            raise Errore(str(e)) from e
    from . import mano
    U, auto, u = _uia()
    tick, davanti = mano.adesso(), not finestra  # quello che l'utente fa da adesso non si vede qui
    finestra = int(finestra or u.GetForegroundWindow() or 0)
    if finestra and not _ascolta(finestra):
        from . import posto
        raise Impegnato(f"«{posto._titolo(finestra)[:80]}» adesso non risponde: sta lavorando (o si e' bloccato). Aspetta con pc_aspetta quello che deve comparire, poi riguarda. "
                        "Se resta cosi' dillo all'utente, senza chiuderlo: potrebbe perdere il lavoro.")
    if occupati.occupato(finestra):
        return occupati.leggi(finestra, tick)
    radice = auto.ElementFromHandle(finestra)
    cache = auto.CreateCacheRequest()
    for proprieta in (U.UIA_NamePropertyId, U.UIA_ControlTypePropertyId, U.UIA_BoundingRectanglePropertyId,
                      U.UIA_IsPasswordPropertyId, U.UIA_ValueValuePropertyId, U.UIA_HasKeyboardFocusPropertyId,
                      U.UIA_IsEnabledPropertyId, U.UIA_HelpTextPropertyId, U.UIA_AutomationIdPropertyId, U.UIA_IsOffscreenPropertyId,
                      U.UIA_ValueIsReadOnlyPropertyId, U.UIA_NativeWindowHandlePropertyId, _SI_PREME, _PREMUTO, _SCELTO, _APERTO, _VALE, _DA, _A):
        cache.AddProperty(proprieta)
    tutti = (*TIPI, *_SEGNI, *_INTESTAZIONI, *_PEZZI, *altri, *(("Spinner",) if date_web.di_un_browser(finestra) else ()))
    condizione = None
    for nome in tutti:
        c = auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, getattr(U, f"UIA_{nome}ControlTypeId"))
        condizione = c if condizione is None else auto.CreateOrCondition(condizione, c)
    condizione = auto.CreateOrCondition(condizione, auto.CreateAndCondition(auto.CreatePropertyCondition(_SI_PREME, True), auto.CreateNotCondition(
        auto.CreatePropertyCondition(U.UIA_NamePropertyId, ""))))
    visibili = auto.CreatePropertyCondition(U.UIA_IsOffscreenPropertyId, False)
    tipi = {getattr(U, f"UIA_{nome}ControlTypeId"): nome for nome in tutti}

    def dentro(quale: int) -> list:
        # Gli elenchi lunghi (migliaia di righe) non si leggono tutti: al loro posto c'e' un segno, e le righe in vista le dicono loro (elenchi_grandi.py).
        trovati = elenchi_grandi.tutti(U, auto, quale, condizione if nascosti else auto.CreateAndCondition(condizione, visibili), cache, segnaposto=True)
        return _senza_affogare(trovati[:limite * 5], limite, lambda e: not isinstance(e, dict) and tipi.get(e.CachedControlType) in _TANTE)
    trovati, sopra, in_tondo, antichi, colonne, contatori = [], 0, False, [], [], []
    pezzi, cima = {"ScrollBar": [], "TitleBar": [], "tendina": []}, radice.CurrentBoundingRectangle.top
    if davanti and not nascosti:  # prima quello che sta sopra: e' quello che l'utente ha davanti agli occhi
        fine = time.time() + 1.0
        for maniglia, classe in _riquadri(finestra):
            in_tondo = in_tondo or classe == "ComboLBox"
            try:
                quelli = dentro(maniglia) if time.time() < fine else []
                trovati += quelli
                if not quelli and time.time() < fine:
                    antichi += _all_antica(maniglia)
            except Exception:  # noqa: BLE001 - si e' chiuso proprio adesso
                pass
        sopra = len(trovati)
    trovati += [e for e in _a_piani(U, auto, radice, cache) if not e.CachedIsOffscreen and (
        e.CachedControlType in tipi or e.CachedName and e.GetCachedPropertyValue(_SI_PREME) is True)] if in_tondo else dentro(finestra)
    elementi, visti = [{**e, "su": True} for e in antichi], {(e["t"], e["n"]) for e in antichi if e["t"] == "MenuItem"}
    for i, e in enumerate(trovati):
        if isinstance(e, dict):
            sue = []
            try:
                sue = elenchi_grandi.righe(e)
            except Exception as exc:  # noqa: BLE001 - quell'elenco non risponde: il resto della finestra si legge lo stesso
                print(f"[elenchi] {e['tipo']} di {e['quante']} righe non letto: {type(exc).__name__}: {exc}")
            elementi += sue or (a_vista.elenco(e["z"]) if davanti and not nascosti else [])
            continue
        r = e.CachedBoundingRectangle
        if r.right - r.left < 4 or r.bottom - r.top < 4 or len(elementi) >= limite:
            continue
        # quello che si preme e non e' di un tipo solito vale come un pulsante
        tipo, password = tipi.get(e.CachedControlType, "Button"), bool(e.CachedIsPassword)
        if tipo == "Spinner":   # giorno, mese, anno di un campo data (date_web.py)
            contatori.append((len(elementi), e))
            continue
        if e.CachedControlType not in tipi and not (e.CachedName or "").strip():   # i programmi Qt 6 dicono che si preme anche il fondo della finestra
            continue
        valore, cursore, nome, legge, fisso, z, segni = "", False, e.CachedName or "", False, False, (r.left, r.top, r.right, r.bottom), {}
        chi_e = str(e.CachedAutomationId or "")
        if tipo in _PEZZI:
            pezzi[tipo].append(z)
            continue
        if tipo == "Button" and any(tabelle._dentro(z, q) for q in (*pezzi["ScrollBar"], *(pezzi["tendina"] if chi_e == "DropDown" else ()))):
            continue  # la freccina di una barra di scorrimento o di una tendina: si scorre con pc_scorri
        if tipo == "Button" and chi_e in _DI_FINESTRA and z[1] < cima + 90 or tipo == "MenuItem" and z[2] - z[0] <= 48 and any(
                q[0] - 60 <= z[0] and q[1] - 6 <= z[1] <= q[3] for q in pezzi["TitleBar"]):
            segni["cornice"] = _DI_FINESTRA.get(chi_e, "menu")  # riduci, ingrandisci, chiudi: ci sono, ma non si propongono
        elif tipo == "Button" and not chi_e and any(_nella_barra(z, q) for q in pezzi["TitleBar"]):
            segni["cornice"] = "?"   # gli ultimi Windows non dicono piu' il codice: si capisce da dove stanno
        if chi_e == "UIGroupButton":   # Esplora file: la freccina di «Oggi», «Ieri»
            continue
        testa = tipo in _INTESTAZIONI or tipo == "SplitButton" and chi_e.startswith(("HeaderItem", "System."))
        if testa:  # serve a sapere che colonna e'; se si puo' premere (mette in ordine) si clicca per nome
            if nome.strip():
                colonne.append({"n": " ".join(nome.split()).split(". ")[0], "z": z, "t": tipo})
            if tipo != "SplitButton" and (not nome.strip() or e.GetCachedPropertyValue(_SI_PREME) is not True):
                continue
            tipo, segni["testa"] = "Button", True
        if tipo in ("ComboBox", "SplitButton") or testa:
            pezzi["tendina"].append(z)
        try:  # cosa c'e' scritto (mai nelle password) e dove sta il cursore: se non si legge, pazienza
            if tipo == "DataItem":  # la casella di una tabella: il contenuto spesso sta qui, e nel nome c'e' solo «Importo Riga 3»
                v = e.GetCachedPropertyValueEx(U.UIA_ValueValuePropertyId, True)
                legge, valore = isinstance(v, str), " ".join(v.split()) if isinstance(v, str) else ""
            elif tipo in _CAMPI and not password:
                v = e.GetCachedPropertyValueEx(U.UIA_ValueValuePropertyId, True)
                legge = isinstance(v, str)  # se no il programma non lo dice: «vuoto» e «non si sa» non sono la stessa cosa
                valore = " ".join(v.split()) if legge else ""
                fisso = legge and tipo == "Edit" and e.GetCachedPropertyValueEx(U.UIA_ValueIsReadOnlyPropertyId, True) is True
                if chi_e.startswith("System."):  # Esplora file: la casella di una riga, non un campo da riempire
                    segni["casella"] = True
            elif tipo == "Text":  # il risultato di una calcolatrice, una casella di Gestione attivita': il nome dice che cos'e', il valore quanto fa
                v = e.GetCachedPropertyValueEx(U.UIA_ValueValuePropertyId, True)
                legge, valore = isinstance(v, str), " ".join(v.split()) if isinstance(v, str) else ""
                if legge and not valore and nome.strip() and not any(c["n"].startswith(nome.strip()) for c in colonne):
                    legge = False   # da Windows 11 24H2 e' il contrario: il numero e' nel nome, e il valore c'e' ma e' vuoto
            elif tipo == "Slider":
                valore = "{:g}".format(e.GetCachedPropertyValue(_VALE))
            elif not nome and tipo in ("Button", "SplitButton", "CheckBox", "Slider", "TabItem"):
                nome = _nome_nascosto(e.CachedHelpText, e.CachedAutomationId)
            cursore = bool(e.CachedHasKeyboardFocus)
            if tipo == "ComboBox" and davanti and not nascosti and e.CachedNativeWindowHandle:
                segni["tendina"] = int(e.CachedNativeWindowHandle)
        except Exception:  # noqa: BLE001
            pass
        if fisso and any(tabelle._dentro(z, c["z"]) for c in colonne):   # il totale dentro il nome di una colonna (Gestione attivita')
            continue
        chi = (tipo, nome, r.left, r.top, r.right, r.bottom)
        if chi in visti or (tipo, nome) in visti:  # la voce di un menu aperto: la danno sia il menu sia la finestra sotto
            continue
        visti.add(chi)
        elementi.append({"n": nome, "t": tipo, "x": (r.left + r.right) // 2, "y": (r.top + r.bottom) // 2, "z": z,
                         "p": password, "v": valore, "c": cursore, "s": _stato(e, tipo), **segni, **({"su": True} if i < sopra else {}),
                         **({"l": True} if legge else {}), **({"f": True} if fisso else {})})
    _chi_e_chi(elementi, radice.CurrentBoundingRectangle)
    from . import dove_app
    if contatori:
        try:
            elementi = date_web.al_loro_posto(U, auto, finestra, elementi, contatori)
        except Exception as exc:  # noqa: BLE001 - la pagina e' cambiata proprio adesso: il resto si legge lo stesso
            print(f"[date_web] {type(exc).__name__}: {exc}")
    try:  # i campi data di Windows non dicono di essere campi: si cercano a parte
        elementi = campi_data.al_loro_posto(elementi, campi_data.trova(finestra))
    except Exception:  # noqa: BLE001
        pass
    dati = {"finestra": radice.CurrentName or "", "elementi": tabelle.componi(_etichette(_senza_doppioni(elementi)), _colonne_vere(colonne)), "hwnd": finestra,
            "tick": tick, "app": dove_app._exe(finestra)}
    if not davanti or nascosti:
        return dati if nascosti else icone.nomina(dati, dietro=True)
    di_file = finestra_file.guarda(finestra)   # «Apri», «Salva con nome»: qual e' il campo del nome
    if not di_file:
        _con_le_scelte(dati["elementi"])
    else:
        dati["di_file"] = di_file
        for e in dati["elementi"]:
            if e["t"] in ("Edit", "ComboBox") and e.get("z") and tabelle._dentro(di_file["z"], e["z"], 6) and e["z"][3] - e["z"][1] < 80:
                e["nome_file"], di_file["detto"] = di_file["campo"], e["n"]
    return icone.nomina(a_vista.aggiungi(_al_modo_vecchio(dati)))


def _nella_barra(z: tuple, barra: tuple) -> bool:
    """Sta dentro la barra del titolo? Quella vera di Windows ci mette solo i suoi pulsanti (24/12/2026: da Windows 11 24H2 non hanno piu' un codice, e una finestra che
    diceva soltanto «Minimize, Maximize, Close» sembrava dire qualcosa: Jack non la guardava piu' nell'immagine)."""
    return barra[0] - 2 <= z[0] and z[2] <= barra[2] + 8 and barra[1] - 8 <= z[1] and z[3] <= barra[3] + 8


def _chi_e_chi(elementi: list[dict], finestra) -> None:
    """I pulsanti della cornice senza codice, dal posto che hanno: chiudi e' sempre quello all'angolo, poi ingrandisci e riduci."""
    senza = sorted((e for e in elementi if e.get("cornice") == "?"), key=lambda e: e["x"])
    if not senza:
        return
    a_destra = senza[0]["x"] + senza[-1]["x"] > finestra.left + finestra.right
    for e, nome in zip(reversed(senza) if a_destra else senza, ("chiudi", "ingrandisci", "riduci")):
        e["cornice"] = nome
    for e in senza:
        e["cornice"] = "menu" if e["cornice"] == "?" else e["cornice"]


def _colonne_vere(teste: list[dict]) -> list[dict]:
    """I nomi delle colonne e basta: non il contenitore che le tiene tutte («Header Control»), ne' la freccina che una ha dentro («Split Button»)."""
    dentro = lambda a, b: a is not b and tabelle._dentro(a["z"], b["z"]) and not tabelle._dentro(b["z"], a["z"], 0)  # noqa: E731
    pieni = [t for t in teste if t.get("t") == "Header" and any(tabelle._dentro(x["z"], t["z"]) and x.get("t") != "Header" for x in teste)]
    vere = [t for t in teste if not any(t is p for p in pieni)]
    return [t for t in vere if not any(dentro(t, x) for x in vere)]


def _area(z: tuple) -> int:
    return max(0, z[2] - z[0]) * max(0, z[3] - z[1])


def _senza_doppioni(elementi: list[dict]) -> list[dict]:
    """Un campo coi numeri e le freccine («Pezzi») Windows lo dice due volte: come menu a tendina, vuoto, e come campo col suo numero. Vale il campo."""
    campi = [e for e in elementi if e["t"] == "Edit" and e.get("z") and e.get("v")]
    tendine = [e for e in elementi if e["t"] == "ComboBox" and e.get("z") and e.get("v")]
    una = lambda c, e: c["n"] == e["n"] and tabelle._dentro(c["z"], e["z"], 1)  # noqa: E731
    doppie = set()
    for i, e in enumerate(elementi):   # le forme di Paint: «voce di elenco: Line» con dentro «pulsante: Line»
        if e["t"] in ("ListItem", "TabItem", "RadioButton") and e.get("z") and e["n"]:
            for d in elementi[i + 1:i + 3]:
                if d["t"] == "Button" and d.get("z") and una(d, e) and _area(d["z"]) * 2 > _area(e["z"]):
                    d["s"] = d.get("s") or e.get("s") or ""
                    doppie.add(id(e))
    elementi = [e for e in elementi if id(e) not in doppie]
    return [e for e in elementi if not (e["t"] == "ComboBox" and e.get("z") and not e.get("v") and any(una(c, e) for c in campi))
            # il campo dentro una tendina dove si puo' anche scrivere e' la tendina
            and not (e["t"] == "Edit" and e.get("z") and not e.get("c") and any(una(e, t) and t["v"] == e.get("v") for t in tendine))]


def _senza_affogare(trovati: list, limite: int, tante) -> list:
    """Una tabella con mille caselle non deve spingere fuori la casella «Cerca» e i pulsanti che vengono dopo: di troppo ci sono solo le ultime righe."""
    if len(trovati) <= limite:
        return trovati
    segni = [tante(e) for e in trovati]
    posto, out = max(limite - segni.count(False), limite // 4), []
    for e, una in zip(trovati, segni):
        if una:
            posto -= 1
        if (posto >= 0 if una else True) and len(out) < limite:
            out.append(e)
    return out


def cursore_in(tipo: str, nome: str) -> bool:
    """Rimette il cursore in un campo della finestra davanti, senza mouse (posto.py). False = non si puo'."""
    if mac.altrove() or os.name != "nt":
        return False
    try:
        U, auto, u = _uia()
        if occupati.occupato(int(u.GetForegroundWindow() or 0)):
            return False
        trovati = elenchi_grandi.tutti(U, auto, int(u.GetForegroundWindow() or 0), auto.CreateAndCondition(
            auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, getattr(U, f"UIA_{tipo}ControlTypeId")),
            auto.CreatePropertyCondition(U.UIA_IsOffscreenPropertyId, False)))
        giusti = [e for e in trovati if " ".join(str(e.CurrentName or "").split()) == nome]
        if len(giusti) != 1:
            return False
        giusti[0].SetFocus()
        return True
    except Exception:  # noqa: BLE001
        return False


def campo_col_cursore() -> dict | None:
    """Il campo dove sta il cursore adesso: tipo, nome e zona. None = non e' in un campo, o il programma non lo dice."""
    try:
        if mac.altrove():
            return mac.campo_col_cursore()
        U, auto, u = _uia()
        if occupati.occupato(int(u.GetForegroundWindow() or 0)):
            return None
        e = auto.GetFocusedElement()
        adesso = e.CurrentControlType
        tipo = next((t for t in _CAMPI if adesso == getattr(U, f"UIA_{t}ControlTypeId")), "")
        if not tipo:
            return None
        r = e.CurrentBoundingRectangle
        return {"t": tipo, "n": e.CurrentName or "", "zona": (r.left, r.top, r.right, r.bottom)}
    except Exception:  # noqa: BLE001 - il programma e' occupato, o non lo dice
        return None


def testo_col_cursore(massimo: int = 20_000) -> str | None:
    """Tutto quello che c'e' nel campo dove sta il cursore, coi suoi «a capo» (nell'elenco sono spazi). None = non si sa, o e' troppo lungo per dire come finisce."""
    try:
        if mac.altrove():
            t = mac.testo_col_cursore(massimo)
        else:
            U, auto, u = _uia()
            if occupati.occupato(int(u.GetForegroundWindow() or 0)):
                return None
            e = auto.GetFocusedElement()
            if e.CurrentIsPassword or e.CurrentControlType not in (U.UIA_EditControlTypeId, U.UIA_DocumentControlTypeId):
                return None
            t = e.GetCurrentPropertyValue(U.UIA_ValueValuePropertyId)
            if not (isinstance(t, str) and t):
                if come := e.GetCurrentPattern(U.UIA_TextPatternId):
                    t = come.QueryInterface(U.IUIAutomationTextPattern).DocumentRange.GetText(massimo) or ""
                elif not e.GetCurrentPropertyValue(U.UIA_IsValuePatternAvailablePropertyId):   # il Blocco note di Windows 10 dice solo il suo «valore»: se e' "" il foglio e' bianco
                    return None
        return re.sub(r"\r\n?|[\x0b\u2028\u2029]", "\n", t) if isinstance(t, str) and len(t) < massimo else None
    except Exception:  # noqa: BLE001 - il programma e' occupato, o non lo dice
        return None


_E_UN_DIALOGO = 30174   # UIA_IsDialog: la finestrella disegnata dentro alla finestra di un programma, o l'avviso di una pagina
_DELLA_CORNICE = {"Close", "Minimize", "Maximize", "Restore", "Minimize-Restore", "Maximize-Restore", "TitleBar", "SystemMenuBar"}


def avviso_col_cursore() -> dict | None:
    """Il cursore sta sul pulsante di un avviso («Non trovo quel file», OK; «Salvare?», Si' No)? Un testo battuto adesso finirebbe li': lo spazio preme il pulsante, una lettera ne sceglie un
    altro (25/12/2026: il Blocco note, riaperto, non trovava il file di ieri; «latte, pane, uova» ha premuto il suo «OK» ed e' sparito). {"testi", "pulsanti", "campi", "su", "dentro": disegnato
    dentro alla finestra del programma, "premi"}; None = no, o non si sa."""
    if mac.altrove():
        try:
            return mac.le_finestre_dei_file().avviso()
        except Exception:  # noqa: BLE001 - il programma non risponde: si va avanti come sempre
            return None
    if os.name != "nt":
        return None
    try:
        U, auto, u = _uia()
        davanti = int(u.GetForegroundWindow() or 0)
        e = None if occupati.occupato(davanti) else auto.GetFocusedElement()
        if not e or e.CurrentControlType != U.UIA_ButtonControlTypeId:
            return None
        sopra, giro = e, auto.ControlViewWalker
        for _ in range(12):
            sopra = giro.GetParentElement(sopra)
            if not sopra:
                return None
            sua = int(sopra.CurrentNativeWindowHandle or 0)
            if _dice_dialogo(sopra) or sua and elenchi_grandi._classe(sua) == "#32770":
                break
            if sua == davanti:
                di_chi = u.GetWindow(davanti, 4)
                if not di_chi or u.IsWindowEnabled(di_chi):   # una finestra principale, o che non ferma la sua: li' i pulsanti col cursore ci sono sempre stati (la Calcolatrice)
                    return None
                break
        else:
            return None
        campi: list[str] = []
        voci = {U.UIA_TextControlTypeId: [], U.UIA_ButtonControlTypeId: [], **dict.fromkeys(
            (U.UIA_EditControlTypeId, U.UIA_DocumentControlTypeId, U.UIA_ComboBoxControlTypeId, U.UIA_CheckBoxControlTypeId, U.UIA_RadioButtonControlTypeId, U.UIA_ListItemControlTypeId), campi)}
        tutte = sopra.FindAll(U.TreeScope_Descendants, auto.ControlViewCondition)
        for i in range(min(tutte.Length, 80)):
            x = tutte.GetElement(i)
            quali, nome = voci.get(x.CurrentControlType), " ".join(str(x.CurrentName or "").split())
            if quali is not None and nome and not x.CurrentIsOffscreen and str(x.CurrentAutomationId or "") not in _DELLA_CORNICE:
                quali.append(nome[:300])
        r = e.CurrentBoundingRectangle
        pulsanti = voci[U.UIA_ButtonControlTypeId]
        testi = [t for t in dict.fromkeys(voci[U.UIA_TextControlTypeId]) if t not in pulsanti]   # ogni pulsante ha dentro la sua scritta: «… Salva Non salvare Annulla» non lo dice l'avviso
        return {"testi": testi, "pulsanti": pulsanti, "campi": campi, "su": " ".join(str(e.CurrentName or "").split()),
                "x": (r.left + r.right) // 2, "y": (r.top + r.bottom) // 2, "dentro": int(sopra.CurrentNativeWindowHandle or 0) != davanti and elenchi_grandi._classe(davanti) != "#32770",
                "premi": lambda: e.GetCurrentPattern(U.UIA_InvokePatternId).QueryInterface(U.IUIAutomationInvokePattern).Invoke()}
    except Exception:  # noqa: BLE001 - il programma e' occupato, o non lo dice: si va avanti come sempre
        return None


def _dice_dialogo(e) -> bool:
    try:
        return e.GetCurrentPropertyValue(_E_UN_DIALOGO) is True
    except Exception:  # noqa: BLE001 - un Windows 10 vecchio non conosce la domanda
        return False


def altro_campo(campo: dict, x: int, y: int) -> str:
    """Dopo il clic in un campo: il cursore e' rimasto in un ALTRO campo, che c'era gia'? Il suo nome; "" = no, o non si sa. Una tendina
    aperta si mangia il primo clic fuori, e quello che si scrive finirebbe li' dentro."""
    from . import riscontro
    c = campo_col_cursore()
    if not c or (c["t"], c["n"]) == (campo["t"], campo["n"]):
        return ""
    a, b, d, e_ = c["zona"]
    if a - 4 <= x <= d + 4 and b - 4 <= y <= e_ + 4:
        return ""
    c_era = next((e for e in (riscontro.ultimo_letto() or {}).get("elementi") or [] if e["t"] == c["t"] and e.get("vero", e["n"]) == c["n"]
                  and a <= e["x"] <= d and b <= e["y"] <= e_), None)
    return (c_era["n"] or "un altro campo") if c_era else ""


def dai_il_cursore(campo: dict) -> bool:
    """Il cursore in quel campo chiedendolo al programma, senza mouse."""
    if mac.altrove():
        return mac.dai_il_cursore(campo)
    try:
        _vero(campo)[2].SetFocus()
        return True
    except Exception:  # noqa: BLE001
        return False


def aspetta_cursore(secondi: float = 0.7) -> bool:
    """Dopo il clic in un campo: il cursore c'e'? Certe caselle di ricerca si aprono solo dopo il clic, e le prime lettere finivano nel
    vuoto. Se il programma non lo dice si va avanti lo stesso."""
    fine = time.time() + secondi
    time.sleep(0.06)
    while True:
        if campo_col_cursore():
            return True
        if time.time() >= fine:
            return False
        time.sleep(0.05)


_MUTE: set = set()   # finestre che non dicono niente nemmeno a chiederglielo due volte: si leggono guardandole (a_vista.py)
_SOLITE: dict[int, tuple[int, int]] = {}   # com'e' una finestra strana quando e' ferma: quante cose dice (se sono poche), quante barre di avanzamento ha


def _poco(dati: dict) -> bool:
    """Quasi niente da leggere, e non si sa ancora se e' perche' si sta aprendo o perche' e' fatta cosi'."""
    return len(dati.get("elementi") or []) < _SOLITE.get(dati.get("hwnd") or 0, (4, 0))[0]


def _barre(dati: dict) -> int:
    return sum(e["t"] in _SEGNI for e in dati.get("elementi") or [])


def _lo_dice(dati: dict) -> bool:
    """La finestra dice che sta lavorando: «Caricamento», «Salvataggio in corso…», «Un attimo…»."""
    return any(len(e["n"]) < 80 and (_CARICA.search(e["n"]) or e["n"].endswith(("…", "...")) and e["t"] == "Text" and (parole_pc.LAVORA.search(e["n"]) or parole_pc.FORSE_LAVORA.match(e["n"])))
               for e in dati.get("elementi") or [])


def sta_caricando(dati: dict) -> bool:
    """La pagina non e' ancora pronta: barra di avanzamento, «Caricamento…», o quasi niente da leggere. Le barre che ci sono sempre (lo spazio
    dei dischi) non contano."""
    return _poco(dati) or _barre(dati) > _SOLITE.get(dati.get("hwnd") or 0, (4, 0))[1] or _lo_dice(dati)


def _firma(dati: dict) -> tuple:
    return tuple((e["t"], e["n"], e.get("v", ""), e.get("s", "")) for e in dati.get("elementi") or [])


def _al_modo_vecchio(dati: dict) -> dict:
    """Un programma vecchio di Windows, se al modo di adesso non dice quasi niente, forse risponde al modo vecchio."""
    suoi = [e for e in dati["elementi"] if not e.get("cornice")]
    if len(suoi) < 3 and not mac.altrove() and dati.get("hwnd") and not dati.get("antica"):
        dati["antica"] = True
        try:
            altri = _antica_entro(dati["hwnd"])
        except Exception:  # noqa: BLE001 - il modo vecchio e' solo un aiuto: quello che si e' gia' letto resta
            altri = []
        dati["elementi"] = [*(e for e in dati["elementi"] if e.get("cornice")), *(altri if len(altri) > len(suoi) else suoi)]
    return dati


def _leggi_dati(pronto: float = 0.0, subito: bool = False) -> dict:
    """Legge la finestra; con «pronto» aspetta (al massimo quei secondi) che abbia finito di caricare e
    di cambiare, come una persona che aspetta che la pagina si apra prima di guardarla. «subito»: dopo un gesto, se si vede gia'
    che cosa e' cambiato e lo schermo e' fermo, una lettura basta. Una finestra con poche cose dentro, o con una barra che non si muove, non si
    aspetta fino in fondo: se resta ferma un po' e' fatta cosi', e la volta dopo si sa gia'."""
    from . import riscontro

    durata = [0.0]

    def leggi(**k) -> dict:
        prima = time.time()
        letti = _interroga(**k)
        durata[0] = time.time() - prima
        return letti

    def ancora() -> dict:
        """Un'altra lettura. Se quella di prima e' stata lenta, questa ha solo il tempo che resta: due da 5 secondi una dopo l'altra erano 12 secondi fermi («Servizi» che si riempie, 25/12/2026).
        Conta quanto e' durata lei, non da quanto si aspetta: una pagina che si riempie piano si rilegge per intero."""
        return leggi(entro=max(1.0, TEMPO_LETTURA - (time.time() - inizio))) if durata[0] > TEMPO_LETTURA / 3 else leggi()
    try:
        foto, inizio = riscontro.scatto() if subito else None, time.time()
        dati = leggi()
        if dati.get("lenta"):   # il tempo massimo e' gia' passato: aspettare che stia ferma, rileggendola a occhio, costava altri 5 secondi senza dire di piu' («Servizi» che si riempie, 25/12/2026)
            return {**dati, "caricando": True}
        muta = lambda: bool(dati.get("a_vista")) and not dati.get("lenta") and dati.get("hwnd") not in _MUTE  # noqa: E731
        if len(dati["elementi"]) < 3 and _poco(dati) or muta():  # i browser preparano l'elenco solo alla prima richiesta
            time.sleep(0.6)
            nuovi = ancora()
            dati = dati if nuovi.get("scaduta") else nuovi
            if muta():
                _MUTE.add(dati.get("hwnd"))
        dati = _al_modo_vecchio(dati)
        if foto and not sta_caricando(dati):
            time.sleep(max(0.0, 0.15 - (time.time() - inizio)))
            if riscontro.basta_cosi(dati, foto):
                return {**dati, "caricando": False}
        ferma, strana, e_cosi = time.time(), lambda: len(dati["elementi"]) < 4 or _barre(dati) > 0, False
        fine = ferma + pronto
        foto = riscontro.scatto() if pronto and strana() else None
        while time.time() < fine:
            caricando = sta_caricando(dati)
            time.sleep(0.5 if caricando else 0.3)
            nuovi = ancora()
            if nuovi.get("scaduta") or nuovi.get("lenta"):
                return {**(dati if nuovi.get("scaduta") else nuovi), "caricando": True}
            nuovi = _al_modo_vecchio(nuovi)
            stabile = _firma(nuovi) == _firma(dati)
            dati = nuovi
            ora = riscontro.scatto() if strana() else None
            if not stabile or ora and riscontro.cambiata(foto, ora):  # se dice poco si guarda anche se si muove
                ferma, foto = time.time(), ora
                continue
            foto = ora
            e_cosi = strana() and not _lo_dice(dati) and time.time() - ferma > 0.3 * pronto and not riscontro.vuota(ora)
            if e_cosi or not sta_caricando(dati):
                break
        if pronto and dati.get("hwnd"):
            if len(_SOLITE) > 300:
                _SOLITE.clear()
            if e_cosi or len(dati["elementi"]) < 4 and not _barre(dati):
                _SOLITE[dati["hwnd"]] = min(4, len(dati["elementi"])), _barre(dati)
            elif not strana():
                _SOLITE.pop(dati["hwnd"], None)
        dati["caricando"] = sta_caricando(dati) if pronto else False
        return dati
    except Errore:
        raise
    except Exception as e:  # finestre protette, chiuse nel frattempo, componenti mancanti
        raise NonSiLegge("Questa finestra non si lascia leggere: usa pc_guarda_schermo.") from e


def _scegli(dati: dict, filtro: str) -> list[dict]:
    cercato = filtro.strip().lower()
    # Le caselle di una tabella stanno gia' nella loro riga; una vuota di un foglio («B7») si trova solo cercandola.
    el = [e for e in dati["elementi"] if e["t"] in TIPI and (e["n"] or e["t"] in _CAMPI) and (cercato or not (e.get("b") or e.get("cornice") or e.get("testa")))
          and (not e.get("cella") or cercato and cercato.upper() == tabelle.cella_foglio(e["n"]))]
    # Un testo che ripete il nome di un pulsante o di una riga non aggiunge niente.
    grande = "\n".join(f"{e['n']}\n{e.get('riga') or ''}" for e in el if e["t"] != "Text")
    visti, scelti, testi = set(), [], 0
    riga_prima = ""
    for e in el:
        if e["t"] == "DataItem" and not e.get("riga"):
            # WhatsApp & co. danno ogni chat 3-4 volte (la riga intera, di nuovo, «nome ora», «Chat fissata»):
            # basta la prima, il resto e' rumore che fa sbagliare il clic.
            nome = " ".join(e["n"].split())
            if riga_prima and nome in riga_prima:
                continue
            riga_prima = nome
        if e["t"] == "Text":
            nome = e["n"].strip()
            if len(nome) < (3 if e.get("su") else 2) or nome in visti or nome in grande:  # in un menu «V», «W1» sono i tasti da premere
                continue
            visti.add(nome)
            testi += 1
            if testi > MASSIMO_TESTI and not cercato:
                continue
        if not cercato or cercato in e["n"].lower() or cercato in e.get("v", "").lower() or e.get("riga") and tabelle.parole_in(cercato, e["riga"]):
            scelti.append(e)
    return scelti


def _riga(i: int, e: dict, quanto: int = 220) -> str:
    # Le righe (una chat con l'ultimo messaggio, una mail) piu' lunghe: a 80 lettere il messaggio arrivava tagliato.
    che = "testo" if e.get("f") else TIPI.get(e["t"], e["t"])   # un campo che si legge e basta non e' un campo
    return (f"{i}. {che}: {pc_pagina.visibile(tabelle.corta(e.get('riga') or '') or e['n'][:200 if e['t'] == 'DataItem' else 80]) or '(senza nome)'}"
            + (f" [= {e['nota']}]" if e.get("nota") else "") + (f" ({e['s']})" if e.get("s") else "")
            + (f" (contiene «{e['v'][:60]}»)" if e.get("v") and not e.get("riga") and e["v"] != e["n"] else "") + pc_pagina.si_sceglie(e.get("o"), e.get("v"), quanto) + (" [password]" if e["p"] else "")
            + (" [cursore qui]" if e.get("c") else ""))


def _avviso_davanti(elementi: list[dict]) -> dict | None:
    """Una finestrella (novita', pubblicita', «Continua») davanti a tutto: pochi elementi, niente elenchi, un pulsante
    che la chiude. Jack la chiude subito invece di cercare cio' che c'e' sotto."""
    propri = [e for e in elementi if e["t"] not in ("TabItem",)]
    if len(propri) > 12 or any(e["t"] in ("ListItem", "DataItem", "TreeItem") for e in propri):
        return None
    pulsanti = [e for e in propri if e["t"] == "Button"]  # prima quelli che dicono di no: «Non ora» e non «Continua», che puo' accettare qualcosa
    return next((e for parole in (avvisi.NO, parole_pc.AVVISO) for e in pulsanti if parole.match(e["n"].strip())), None)


def note_whatsapp(dati: dict, scelti: list[dict]) -> list[str]:
    """WhatsApp (sito o app) ha due trappole vere: il pulsante «Tu» in basso a sinistra e' il PROFILO (apre le
    impostazioni, non la chat con se stessi), e dentro una chat aperta il testo dei messaggi non si legge con
    l'accessibilita' (si vede solo «Verdolini:», «Apri immagine», «Consegnato»). Qui si segnano sull'elenco."""
    tutti = dati.get("elementi") or []
    if "whatsapp" not in str(dati.get("finestra", "")).lower():
        return []
    # I nomi sono nella lingua di WhatsApp: si riconoscono con parole_pc, e all'AI si dicono come sono scritti li'.
    a_sinistra = [e["n"].strip() for e in tutti if e["t"] == "Button" and e["x"] < 120]
    barra = next((n for n in a_sinistra if n in parole_pc.WA_LE_CHAT), "")
    campi = [e["n"].strip() for e in tutti if e["t"] in _CAMPI]
    nelle_chat = next((n for n in campi if parole_pc.cerca_una_chat(n)), "")
    aperta = next((a for a in map(parole_pc.a_chi_scrive, campi) if a is not None), None)
    if not nelle_chat and aperta is None and not barra:
        return []
    for e in scelti:
        if e["t"] == "Button" and e["n"].strip() in parole_pc.WA_TU and e["x"] < 120:
            e["nota"] = "il TUO profilo e le impostazioni, NON una chat"
        elif e["t"] == "Button" and e["n"].strip() in parole_pc.WA_SEZIONI and e["x"] < 120:
            e["nota"] = "sezione dell'app, non una chat"
    note = []
    tu = next((n for n in a_sinistra if n in parole_pc.WA_TU), "Tu" if not campi or any(re.match(r"(?i)cerca o|digita|scrivi", n) for n in campi) else "You")
    if aperta is not None:
        note.append(f"(Chat aperta{f': «{aperta[0]}»' if aperta else ''}. Il testo dei messaggi qui dentro NON si legge da "
                    f"questo elenco: l'ULTIMO messaggio di ogni chat e' nella sua riga (senza «{tu}:» davanti = l'ha scritto "
                    f"l'altro; con «{tu}:» o «{tu} :» = l'hai scritto tu, quindi non ha ancora risposto). Per i messaggi prima "
                    f"dell'ultimo usa {'pc_guarda_schermo' if mac.SU_MAC else 'pc_leggi_schermo'} (a destra i tuoi, a sinistra i "
                    "suoi); per quelli vecchi pc_leggi_schermo con «indietro». Riferisci solo parole lette adesso, mai a memoria.)")
    if not nelle_chat and barra:
        note.append("(Sei in una SEZIONE di WhatsApp (profilo, stato, community...), non nell'elenco delle chat: chat e "
                    "gruppi, anche se il nome comincia come una sezione (es. «Stato di famiglia»), si trovano cliccando "
                    f"«{barra}» nella barra a sinistra e cercando il nome nel campo {'«Cerca o avvia una nuova chat»' if barra == 'Chat' else 'della ricerca'}.)")
    elif aperta is None:
        note.append(f"(WhatsApp: per aprire una chat o un gruppo scrivi il nome nel campo «{nelle_chat}» "
                    f"e clicca la sua riga. La chat con te stesso e' la riga col tuo nome e «({tu})» o «Messaggi a te "
                    "stesso».)")
    return note


def formatta(dati: dict, filtro: str = "", dopo: bool = False) -> str:
    """L'elenco numerato da dare a Jack (e i numeri da usare con pc_clicca_elemento).
    «dopo» = l'elenco che arriva da solo dopo un'azione: piu' corto."""
    from . import posto, riscontro
    riscontro.visto(dati)
    posto.letto(dati)  # da adesso la finestra di questa chat e' questa, com'e' adesso
    scelti, ultimi = _scegli(dati, filtro), _elenco()
    massimo = MASSIMO_DOPO if dopo else MASSIMO
    if not scelti and filtro.strip():  # una ricerca a vuoto non cancella l'elenco di prima: i suoi numeri valgono ancora
        raise Errore(f"In «{dati['finestra']}» non c'e' niente con «{filtro}» (i numeri dell'ultimo elenco valgono "
                     f"ancora): {_dove_cercare(dati, filtro)}")
    in_breve = lambda quali, quanti: _senza_affogare(quali, quanti, lambda e: e["t"] in _TANTE and not e.get("su"))  # noqa: E731
    mostrati = in_breve(scelti, massimo)
    if not mostrati:
        raise NonSiLegge(f"In «{dati['finestra']}» non trovo niente da toccare: usa pc_guarda_schermo.")
    # In un elenco cercato ogni cosa tiene il numero che ha in quello intero: se no l'1 di adesso e l'1 del gesto dopo sono due cose diverse, e un'AI piccola li scambia.
    interi = in_breve(_scegli(dati, ""), MASSIMO) if filtro.strip() else mostrati
    ultimi[:] = interi + [e for e in mostrati if not any(e is x for x in interi)]
    _segna_da_dove(dati)
    numero = {id(e): i for i, e in enumerate(ultimi, 1)}
    note, quanto = note_whatsapp(dati, mostrati), pc_pagina.quanto_dire(mostrati)
    righe, colonne = [], ""
    for i, e in ((numero[id(e)], e) for e in mostrati):
        if e.get("colonne") and e["colonne"] != colonne or e.get("di"):
            colonne = e.get("colonne") or ""
            da, a, quante = e.get("di") or (0, 0, 0)
            quali = (f"righe {da}-{a} di {quante}, le altre con «cerca»" if da else f"{quante} voci, qui quelle in vista" if quante else
                     "ce ne sono altre piu' giu' o piu' su, «cerca» guarda anche quelle" if colonne and e.get("riga") and tabelle.continua(dati.get("hwnd") or 0) else "")
            righe.append(f"({'Tabella, colonne: ' + colonne if colonne else 'Elenco'}{'; ' + quali if quali and colonne else ': ' + quali if quali else ''})")
        righe.append(_riga(i, e, quanto))
    if dati.get("a_vista"):
        righe.append("(Questo programma non dice i suoi campi e pulsanti: li ho letti guardando la finestra. Si usano uguale: pc_scrivi_testo con «nome» = il campo, "
                     "pc_clicca_elemento col nome. Quello che c'e' scritto adesso nei campi e' qui sopra.)")
    if dati.get("di_file"):
        righe.append(finestra_file.riga(dati["di_file"], dati["di_file"].get("detto") or ""))
    from . import pc_schermo
    if not filtro and (foglio := pc_schermo.dove_disegnare(dati)):
        righe.append(foglio)
    if (su := sum(1 for e in mostrati if e.get("su"))) and not filtro.strip():
        righe.append(f"(Sopra la finestra e' aperto un menu o un riquadro: {'la voce 1' if su == 1 else f'le voci da 1 a {su}'}.)")
    righe += note
    if len(scelti) > len(mostrati):
        righe.append(f"… altri {len(scelti) - len(mostrati)}: pc_elementi con «cerca» per trovarli.")
    if any(e.get("foglio") for e in dati["elementi"]):
        righe.append("(E' un foglio di calcolo: le caselle vuote non sono in elenco. Per scriverci: pc_scrivi_testo con «nome» = la casella, es. «B7», e «invio».)")
    if len([e for e in mostrati if e["t"] in ("Edit", "ComboBox") and e["n"] and not e.get("v") and not e["p"]]) >= 3:
        righe.append("(Ci sono piu' campi vuoti: riempili tutti in una volta con pc_passi, dove = schermo.)")
    in_alto = [e["n"] for e in dati["elementi"] if e.get("b")]
    if in_alto and not filtro:
        righe.append("Menu in alto: " + ", ".join(in_alto) + ". Una voce si sceglie con pc_clicca_elemento, solo «nome» («" + in_alto[min(1, len(in_alto) - 1)]
                     + " > …»); per trovare un comando, pc_elementi con «cerca».")
    if not filtro.strip() and (mute := icone.spiega(dati, insieme.chat_adesso() or "")):
        righe.append(mute)
    if dati.get("caricando"):
        righe.append("(sta ancora caricando: se manca qualcosa, rileggi tra poco con pc_elementi)")
    avviso = _avviso_davanti(scelti)
    if avviso:
        righe.append(f"(C'e' un avviso davanti che copre il resto: per andare avanti clicca «{avviso['n']}».)")
    testa = (f"Adesso, finestra «{dati['finestra']}» (usa questi numeri con pc_clicca_elemento):" if dopo else
             f"Finestra «{dati['finestra']}». Per cliccare usa pc_clicca_elemento con numero e nome.")
    return testa + "\n" + "\n".join(righe)


def _quella_chiesta(dati: dict) -> tuple[dict, str]:
    """«La fattura 118»: se fra le righe in vista non c'e', si guarda subito anche fra quelle che non si vedono. Senza saperlo l'AI prendeva un'altra riga dello stesso cliente
    (24/12/2026: importo sbagliato, detto come giusto). -> (la finestra, riletta se la tabella e' scorsa; che cosa dire)"""
    hwnd, note, scorsa = dati.get("hwnd") or 0, [], False
    if not hwnd or dati.get("di_file") or dati.get("antica") or not any(e.get("riga") for e in dati["elementi"]):
        return dati, ""
    casella = next((e["n"] for e in dati["elementi"] if e["t"] in ("Edit", "ComboBox") and not e["p"] and tabelle.CERCA.search(e["n"]) and not _BARRA_INDIRIZZI.search(e["n"])), "")
    if dati.get("a_vista"):   # una tabella letta guardandola: di quello che sta piu' giu' non si sa niente
        fuori = [n for n in _CERCATI.get(insieme.chat_adesso() or "", ()) if not any(quale_riga.c_e(n, e.get("riga") or e["n"]) for e in dati["elementi"] if e["t"] not in _CAMPI)]
        return dati, "\n".join(f"(«{n}», che l'utente ha chiesto, fra le righe che si vedono non c'e': " + (f"cercalo nella casella «{casella[:60]}»" if casella else "fai scorrere l'elenco (pc_scorri)")
                               + ", e non prendere un'altra riga al suo posto.)" for n in fuori[:3])
    for numero in _CERCATI.get(insieme.chat_adesso() or "", ()):
        if any(quale_riga.c_e(numero, e.get("riga") or e["n"]) for e in dati["elementi"] if e["t"] not in _CAMPI):
            continue
        quando, detto = _GIA_CERCATO.get((hwnd, numero), (0.0, ""))
        if time.time() - quando > 45:
            righe, giu, tutto = tabelle.nascoste(hwnd, quale_riga.da_cercare(numero))
            righe, scorsa = [r for r in righe if quale_riga.c_e(numero, r)], scorsa or giu
            come = f"«{righe[0].split(' | ')[0][:60]}»" if len(righe) == 1 else "la prima casella di quella giusta"
            detto = (f"(ECCO «{numero}», che l'utente ha chiesto: sta piu' giu', fra le righe che adesso non si vedono.\n" + "\n".join(f"- {r[:300]}" for r in righe)
                     + f"\nSe l'utente vuole solo saperlo, la risposta e' in questa riga: non serve cliccare. Per aprirla o usarla: pc_clicca_elemento con «nome» = {come}, e la "
                     "tabella ci va da sola.)" if righe else
                     f"(La riga con «{numero}» era piu' giu': ho fatto scorrere la tabella fin li'.)" if giu else
                     f"(ATTENZIONE: «{numero}», che l'utente ha chiesto, in questa tabella NON c'e'" + ("" if tutto else ", almeno in quello che ho fatto in tempo a guardare")
                     + ": non prendere un'altra riga al suo posto." + (f" Prova la casella «{casella[:60]}»." if casella else " Se non lo trovi, dillo.") + ")")
            if len(_GIA_CERCATO) > 60:
                _GIA_CERCATO.clear()
            if not giu:
                _GIA_CERCATO[(hwnd, numero)] = (time.time(), detto)
        note.append(detto)
    if scorsa:
        dati = _leggi_dati()
    return dati, "\n".join(note)


def _in_cima(testo: str, chiesta: str) -> str:
    """Subito sotto il nome della finestra: in fondo, dopo trenta voci, un'AI piccola non la guardava e andava a caso fra le altre righe (24/12/2026)."""
    testa, _, resto = testo.partition("\n")
    return f"{testa}\n{chiesta}\n{resto}" if chiesta else testo


def _col_codice(letto: dict, nome: str) -> dict | None:
    """«118» per la riga «2026/118 | Rossetti»: il numero detto dall'utente e' solo un pezzo della prima casella. In vista o piu' giu', ma dev'essere una sola."""
    numero = quale_riga.solo_codice(nome)
    if not numero:
        return None
    giuste = lambda dati: [e for e in dati["elementi"] if e.get("riga") and quale_riga.c_e(numero, e["riga"])]  # noqa: E731
    trovate = giuste(letto)
    if not trovate:
        sotto = [r for r in tabelle.nascoste(letto.get("hwnd") or 0, quale_riga.da_cercare(numero), scorri=False)[0] if quale_riga.c_e(numero, r)]
        if len(sotto) > 1:
            raise Tanti(f"Con «{numero}» ce n'e' piu' d'una, piu' giu':\n" + "\n".join(f"- {r[:200]}" for r in sotto) + "\nRifai lo stesso gesto con «nome» = la prima casella di quella giusta.")
        if sotto and tabelle.porta_in_vista(letto.get("hwnd") or 0, sotto[0]):
            letto.update(_ora())
            trovate = giuste(letto)
    if len(trovate) > 1:
        raise Tanti(_quali(nome, trovate))
    return trovate[0] if trovate else None


def _anche_piu_giu(dati: dict, filtro: str) -> str:
    """«cerca: Rossetti» deve dire tutte le sue righe, non solo quelle in vista."""
    in_vista = [e["riga"] for e in dati["elementi"] if e.get("riga")]
    if not in_vista or dati.get("di_file") or dati.get("antica"):
        return ""
    viste = {tabelle.piatto(r) for r in in_vista}
    righe, _scorsa, tutto = tabelle.nascoste(dati.get("hwnd") or 0, filtro, 12, scorri=False)
    altre = [r for r in righe if tabelle.piatto(r) not in viste]
    if not altre and not tutto:
        return f"\n(Fra le righe che adesso non si vedono non ho finito di cercare: ce ne possono essere altre con «{filtro.strip()[:60]}».)"
    return ("\n(Altre righe con «" + filtro.strip()[:60] + "», piu' giu', che adesso non si vedono:\n" + "\n".join(f"- {r[:300]}" for r in altre)
            + ("" if tutto else "\nCe ne possono essere ancora: non ho guardato tutta la tabella.")
            + "\nPer usarne una: pc_clicca_elemento con «nome» = la sua prima casella.)") if altre else ""


def _dove_cercare(dati: dict, filtro: str) -> str:
    """Che cosa fare quando quella parola non si vede: se il programma ha la sua casella «Cerca», quella, col suo nome."""
    if d := dati.get("di_file"):
        return finestra_file.non_c_e(d, filtro)
    casella = next((e["n"] for e in dati["elementi"] if e["t"] in ("Edit", "ComboBox") and not e["p"] and tabelle.CERCA.search(e["n"])
                    and not _BARRA_INDIRIZZI.search(e["n"])), "")
    fretta = "" if dati.get("cercata_tutta", True) else "l'elenco e' molto lungo e non ho finito di guardarlo, quindi non e' detto che non ci sia; "
    if casella:
        return fretta + (f"il programma ha la sua ricerca: pc_scrivi_testo con «nome» = «{casella[:60]}», «testo» = «{filtro}», «sostituisci» e «invio». "
                "Se davanti c'e' un avviso («Continua», «Chiudi», «Non ora»), prima chiudilo.")
    barra = list(dict.fromkeys(e["n"][:30] for e in dati["elementi"] if e["t"] == "MenuItem" and e["n"].strip() and not e.get("su")))[:12]
    if len(barra) >= 2:
        return fretta + "se cerchi un comando del programma puo' stare in un menu: " + ", ".join(f"«{n}»" for n in barra) + ". Aprine uno con pc_clicca_elemento e guarda. Oppure " + NON_TROVATO
    return fretta + ("cerca una parola della prima colonna (il numero, il nome), oppure " if fretta else "") + NON_TROVATO


def _piu_giu(dati: dict, filtro: str) -> str:
    """La parola cercata sta in una riga della tabella che adesso non si vede. "" = non c'e' nemmeno li'."""
    if dati.get("di_file"):   # e' una cartella: si guarda sul disco, non si fa scorrere
        return finestra_file.ci_sono(dati["di_file"], filtro)
    if not any(e.get("riga") for e in dati["elementi"]) and not griglie.a_meta(dati):
        return ""
    righe, scorsa, dati["cercata_tutta"] = tabelle.nascoste(dati.get("hwnd") or 0, filtro)
    if scorsa:
        try:
            return "(Era piu' giu' nella tabella: l'ho fatta scorrere fin li'.)\n" + formatta(_leggi_dati(), filtro)
        except Errore:
            return ""
    if not righe:
        return ""
    colonne = next((e["colonne"] for e in dati["elementi"] if e.get("colonne")), "")
    return (f"In «{dati['finestra']}» c'e', in una parte della tabella che adesso non si vede" + (f" (colonne: {colonne})" if colonne else "") + ":\n"
            + "\n".join(f"- {r[:300]}" for r in righe) + ("" if dati["cercata_tutta"] else "\nCe ne possono essere altre: non ho guardato tutta la tabella.")
            + "\nPer usarne una: pc_clicca_elemento con «nome» = la sua prima casella, e la tabella ci va da sola.")


def leggi(filtro: str = "", pronto: float = 0.0, dopo: bool = False) -> tuple[str, str]:
    """Elenco numerato di quello che si puo' toccare (e leggere) nella finestra in primo piano."""
    from . import menu
    dati = _leggi_dati(pronto)
    dati, chiesta = (dati, "") if filtro.strip() else _quella_chiesta(dati)
    nei_menu = menu.scritte(menu.cerca(filtro, any(e["t"] == "MenuItem" for e in dati["elementi"]))) if filtro.strip() else ""
    try:
        testo = _in_cima(formatta(dati, filtro, dopo), chiesta) + (_anche_piu_giu(dati, filtro) if filtro.strip() else "")
    except Errore:
        piu_giu = _piu_giu(dati, filtro)
        if not nei_menu and not piu_giu:
            if dati.get("cercata_tutta") is False:   # adesso si sa che la tabella non e' stata guardata tutta: «non c'e'» sarebbe falso
                formatta(dati, filtro, dopo)
            raise
        testo = piu_giu or f"In «{dati['finestra']}» non si vede niente con «{filtro}»."
    return testo + (nei_menu if filtro.strip() else menu.in_vista(dati, insieme.chat_adesso() or "")), f"Letti i pulsanti di «{dati['finestra'][:60]}»"


def dopo_azione(pronto: float = 4.0, scritto: str = "") -> str:
    """Dopo un'azione: cosa c'e' adesso nella finestra davanti (aspettando che carichi), cosi' Jack non
    deve chiederlo con un passaggio in piu'. Se non si legge, niente: lo dira' pc_elementi.
    «scritto»: il testo appena battuto, per accorgersi se e' finito nel vuoto (nessun campo col cursore)."""
    from . import menu, posto
    dati, intrusa = None, posto.scosta_intrusa()
    try:
        dati = _leggi_dati(pronto, subito=True)
        dati, chiesta = _quella_chiesta(dati)
        testo = "\n\n" + _in_cima(formatta(dati, dopo=True), chiesta) + menu.in_vista(dati, insieme.chat_adesso() or "")
        if intrusa:
            testo += f"\n(Intanto Windows ha aperto per conto suo la finestra nera «{intrusa}»: non viene da questo programma, l'ho lasciata dietro.)"
    except Exception as exc:  # noqa: BLE001
        if dati is None:
            from . import riscontro
            riscontro.visto(None)
            posto.illeggibile()
        if isinstance(exc, Impegnato):
            return f"\n\n{exc}"
        from . import pc_schermo
        scritte = pc_schermo.al_posto_dell_elenco()
        return "\n\n" + (f"Adesso. {scritte}" if scritte else
                         "Per controllare usa pc_elementi (o pc_guarda_schermo se la finestra non si lascia leggere).")
    pezzo = " ".join(scritto.split())[:20].lower()
    if pezzo and not dati.get("a_vista") and not any(e.get("c") or pezzo in " ".join(str(e.get("v") or "").split()).lower()
                                                     for e in dati["elementi"]):
        testo += ("\n(Attenzione: non vedo il cursore in nessun campo e il testo non compare: forse non e' finito in un "
                  "campo. Clicca il campo giusto, es. «Cerca» o «Scrivi un messaggio», e riscrivi con «sostituisci».)")
    return testo


def _nome_pulito(nome) -> str:
    """Il nome come compare nell'elenco, anche se Jack ha copiato il numero, il tipo o le note
    («3. pulsante: Invia», «Cerca (contiene «x») [cursore qui]»)."""
    n = re.sub(r"\s*\[=[^\]]*\]", "", str(nome or ""))
    n = n.replace("(senza nome)", "").replace("[password]", "").replace("[cursore qui]", "")
    n = pc_pagina.nome_pulito(re.sub(r"\s*\(contiene «.*»\)\s*$", "", n.strip()))
    tipi = "|".join(sorted({re.escape(t) for t in TIPI.values()}, key=len, reverse=True))
    return re.sub(rf"(?i)^\s*(?:\d+\.\s*)?(?:{tipi})\s*:\s*", "", n).strip()


def _ora() -> dict:
    try:
        return _interroga()
    except Errore:
        raise
    except Exception as e:
        raise Errore("La finestra e' cambiata: chiama di nuovo pc_elementi.") from e


_BARRA_INDIRIZZI = re.compile(r"(?i)indirizz|adress|address|adres\b|adresu|direcciones|endere[cç]o|\burl\b|cerca o digita|search or enter|адрес")


def _nella_pagina(trovati: list[dict], tutti: list[dict]) -> list[dict]:
    """«Avanti» in un modulo e «Avanti» del browser, che sta sulla riga dell'indirizzo: chi lo dice pensa alla pagina."""
    barra = next((e for e in tutti if e["t"] == "Edit" and _BARRA_INDIRIZZI.search(e["n"])), None)
    if not barra:
        return trovati
    z = barra.get("z") or (0, barra["y"] - 16, 0, barra["y"] + 16)
    return [e for e in trovati if e["y"] > z[3] + 2] or trovati


def _un_posto_solo(trovati: list[dict]) -> list[dict]:
    """Lo stesso punto, detto due volte dal programma: «File name» e' una tendina con dentro il suo campo. Con lo schermo ingrandito i due centri si allontanano, ma il campo resta dentro."""
    if len(trovati) < 2:
        return trovati
    a = trovati[0]
    vicini = all(abs(e["x"] - a["x"]) + abs(e["y"] - a["y"]) < 12 for e in trovati)
    dentro = a["t"] == "ComboBox" and a.get("z") and all(e["t"] == "Edit" and e["n"] == a["n"] and e.get("z") and tabelle._dentro(e["z"], a["z"], 2) for e in trovati[1:])
    return trovati[:1] if vicini or dentro else trovati


def _per_nome(letto: dict, nome: str, fila: tuple | None, scrivere: bool) -> list[dict]:
    """Quelli che si chiamano cosi' nella finestra com'e' adesso. Fra piu' d'uno: il campo se si deve scrivere, il pulsante e non la
    scritta che gli sta accanto se si deve cliccare, e dentro una fila quello comparso adesso."""
    trovati = pc_pagina.con_nome([e for e in letto["elementi"] if e["t"] in TIPI], nome, anche_dentro=bool(fila)) or \
        [e for e in letto["elementi"] if tabelle.si_chiama(e, nome)]
    trovati = [e for e in trovati if (e["t"] in (*_CAMPI, "Slider") if scrivere else e["t"] != "Text")] or trovati
    trovati = [e for e in trovati if not e.get("b")] or trovati  # «Aiuto» nella finestra viene prima del menu «Aiuto»
    if len(trovati) > 1 and fila:
        c_erano = {(e["t"], e["n"], e["x"], e["y"]) for e in (fila[2] or {}).get("elementi") or []}
        nuovi = [e for e in trovati if (e["t"], e["n"], e["x"], e["y"]) not in c_erano]
        trovati = nuovi if len(nuovi) == 1 else trovati
    trovati = _un_posto_solo(trovati)
    if len(trovati) > 1:
        trovati = _nella_pagina(trovati, letto["elementi"])
    accesi = [e for e in trovati if "spento" not in str(e.get("s") or "").split(", ")]
    return accesi if len(accesi) == 1 else trovati


_DI_RICERCA = re.compile(r"(?i)\b(?:cerca|ricerca|trova|filtra|filtro|search|find|filter|such\w*|rechercher?|chercher|buscar|b[uú]squeda|pesquisar|procurar)\b")
_SENZA_RIGHE = re.compile(r"(?i)^(?:salva|ok|avanti|continua|conferma|invia|accedi|entra|registra|cerca|save|next|continue|confirm|submit|send|sign ?in|log ?in|weiter|speichern|senden|anmelden|suivant|enregistrer|envoyer|siguiente|guardar|enviar)\b")


def _righe_da_scegliere(e: dict, voci: list[dict]) -> list[str]:
    """Le prime righe dell'elenco o della tabella della finestra, se nessuna e' scelta: un pulsante spento accanto a un elenco aspetta quasi sempre quella scelta. [] = non c'entra."""
    if e["t"] not in ("Button", "MenuItem", "SplitButton") or _SENZA_RIGHE.search(e["n"]):   # «Salva» e «Avanti» aspettano i campi, non una riga
        return []
    fuori = []
    for tipo in ("DataItem", "TreeItem", "ListItem"):
        sue = [x for x in voci if x["t"] == tipo and x["n"] and x["n"] != e["n"] and (tipo != "ListItem" or x.get("riga"))]
        if scelte := [x for x in sue if "scelta" in str(x.get("s") or "").split(", ")]:
            if any(x.get("riga") for x in scelte):   # una riga della tabella c'e' gia': il pulsante aspetta altro
                return []
            continue   # l'albero di fianco (le cartelle, le sezioni) ha sempre una voce scelta: non e' l'elenco di cui si parla
        fuori += [tabelle.corta(x["n"])[:40] for x in sue]
    return list(dict.fromkeys(fuori))[:4]


def _acceso(e: dict, letto: dict) -> dict:
    spento = lambda x: "spento" in str(x.get("s") or "").split(", ")
    if not spento(e):
        return e
    vuoti = [f"«{x['n'][:40]}»" for x in letto["elementi"] if x["t"] == "Edit" and x["n"] and not x.get("v") and not x["p"] and not spento(x) and not _DI_RICERCA.search(x["n"])][:5]   # quelli grigi non si possono riempire neanche loro
    # Per un campo grigio il nome della colonna «Nome», che si preme, non e' «un altro Nome acceso» (26/12/2026)
    adatti = (*_CAMPI, "Slider") if e["t"] in (*_CAMPI, "Slider") else TIPI
    altro = next((x for x in letto["elementi"] if x["n"] == e["n"] and x["t"] in adatti and x["t"] not in ("Text", e["t"]) and not x.get("testa") and not spento(x)), None)
    if altro:   # in Paint «Size» e' un pulsante spento e, di lato, il cursore vero (24/12/2026)
        numero = next((i for i, x in enumerate(_elenco(), 1) if x["n"] == altro["n"] and x["t"] == altro["t"]), 0)
        come = "si cambia con pc_scrivi_testo e il valore in «testo»" if altro["t"] in (*_CAMPI, "Slider", "ComboBox") else "usa quello"
        raise Spento(f"NON CLICCATO: questo «{e['n'][:50]}» e' spento (grigio). Ce n'e' un altro acceso: {TIPI[altro['t']]}{f', numero {numero}' if numero else ''}"
                     + (f", adesso «{str(altro['v'])[:20]}»" if altro.get("v") else "") + f": {come}.")
    if righe := _righe_da_scegliere(e, letto["elementi"]):   # «Disattiva» in Gestione attivita' si accende quando si sceglie il programma: Jack ha cercato altrove per due minuti (25/12/2026)
        raise Spento(f"NON CLICCATO: «{e['n'][:50]}» adesso e' spento (grigio): si accende dopo aver scelto una riga dell'elenco, e adesso non ce n'e' nessuna scelta. Prima clicca la riga giusta (per esempio "
                     + ", ".join(f"«{r}»" for r in righe) + f"), poi «{e['n'][:50]}».")
    raise Spento(f"NON CLICCATO: «{e['n'][:50]}» adesso e' spento (grigio), e non risponde. Di solito prima manca qualcosa"
                 + (f": sono vuoti {', '.join(vuoti)}." if vuoti else ": un campo da riempire, una scelta da fare, una cosa da selezionare."))


def elemento(numero, nome: str, dati: dict | None = None, serie: str = "", scrivere: bool = False) -> dict:
    """L'elemento scelto, riletto adesso (o in «dati», se la finestra e' appena stata riletta): se e' cambiata non si clicca
    alla cieca. Dentro una fila di gesti («serie») basta il nome, e quello che non c'e' ancora si aspetta un attimo."""
    # spazi «strani» (WhatsApp mette «Tu :\xa0 ciao») e a capo: Jack li ricopia come spazi normali
    piano = lambda t: " ".join(pc_pagina.visibile(t).split())
    fila = _FILE.get(insieme.chat_adesso() or "") if serie else None
    fila = fila if fila and fila[0] == str(serie) else None
    nome, ultimi = piano(_nome_pulito(nome))[:80], fila[1] if fila else _elenco()
    try:
        scelto = ultimi[int(numero) - 1] if int(numero) >= 1 else None
    except (IndexError, TypeError, ValueError):
        scelto = None
    # Il numero senza il nome basta: e' quello dell'elenco che Jack ha appena avuto, e qui sotto si controlla che quella cosa ci sia ancora, li' e con quel nome.
    if not scelto or nome and piano(scelto["n"])[:80] != nome and not tabelle.si_chiama(scelto, nome):
        # Numero sbagliato (o le coordinate al posto del numero) ma nome chiaro: si usa l'unico con quel nome.
        uguali = [e for e in ultimi if nome and piano(e["n"])[:80] == nome] or [e for e in ultimi if tabelle.si_chiama(e, nome)]
        if not uguali and len(nome) >= 3:
            uguali = [e for e in ultimi if piano(e["n"]).lower().startswith(nome.lower()) and not pc_pagina.un_altra_azione(e["n"], nome, e["t"])]
        scelto = uguali[0] if len(uguali) == 1 else None
    letto = dati
    if scelto:
        letto = letto or _ora()
        adesso = [e for e in letto["elementi"] if e["n"] == scelto["n"] and e["t"] == scelto["t"]]
        if scelto.get("riga"):
            adesso = _la_stessa_riga(scelto, adesso, ultimi)
        if adesso:
            vicino = min(adesso, key=lambda e: abs(e["x"] - scelto["x"]) + abs(e["y"] - scelto["y"]))
            return _acceso(tabelle.casella_giusta(vicino, nome, letto["elementi"]), letto)
    trovati, fine = [], time.time() + (ATTESA_NOME if fila else 0)
    while nome:
        letto = letto or _ora()
        trovati = _per_nome(letto, nome, fila, scrivere)
        if len(trovati) == 1:
            return _acceso(trovati[0], letto)
        if time.time() >= fine or _fermato():
            break
        time.sleep(0.2)
        letto = None
    if nome and not trovati and letto and not scrivere and (vero := finestra_file.il_pulsante(letto["di_file"], nome) if letto.get("di_file") else ""):
        trovati = [e for e in letto["elementi"] if e["t"] in ("Button", "SplitButton") and piano(e["n"]) == piano(vero)][:1]
    if nome and not trovati and letto:   # «Stampa» su un computer in inglese e' «Print»
        altri = parole_pc.altre_lingue(nome)
        trovati = _un_posto_solo([e for e in letto["elementi"] if e["t"] in TIPI and (e["t"] in _CAMPI) is scrivere and e["t"] != "Text" and not e.get("cornice") and parole_pc.netto(e["n"]) in altri])
    if len(trovati) == 1 and letto:
        return _acceso(trovati[0], letto)
    if nome and not trovati and letto and letto.get("di_file"):
        raise Altrove(finestra_file.non_c_e(letto["di_file"], nome))
    if nome and not trovati and letto and (any(e.get("riga") for e in letto["elementi"]) or griglie.a_meta(letto)) and tabelle.porta_in_vista(letto.get("hwnd") or 0, nome):
        letto = _ora()   # la riga c'era, piu' giu': adesso si vede
        trovati = _per_nome(letto, nome, fila, scrivere)
        if len(trovati) == 1:
            return _acceso(trovati[0], letto)
    if nome and not trovati and letto and not scrivere and not letto.get("di_file") and any(e.get("riga") for e in letto["elementi"]) and (quella := _col_codice(letto, nome)):
        return _acceso(quella, letto)
    if len(trovati) > 1 and (not scelto or scelto.get("riga")):
        raise Tanti(_quali(nome, trovati))
    if nome and not trovati and letto and (altra := _un_altra(letto, nome)):
        raise Altrove(altra)
    if scelto:
        raise Errore("Quel comando non c'e' piu': la finestra e' cambiata, chiama di nuovo pc_elementi.")
    qui = f"«{nome[:60]}» non c'e' in questa finestra" + (f" («{str(letto['finestra'])[:60]}»)" if letto.get("finestra") else "") + ". " if letto and nome else ""
    raise Errore(qui + "Numero e nome non corrispondono all'ultimo elenco: chiama di nuovo pc_elementi e usa il numero "
                 "a sinistra e il nome dopo i due punti." + (pc_pagina.somiglianti(letto["elementi"], nome) if letto and nome else ""))


def nome_del_numero(numero) -> str:
    """Che cosa c'era scritto accanto a quel numero nell'ultimo elenco dato a Jack. "" = non c'era."""
    try:
        return _nome_pulito(_elenco()[int(numero) - 1]["n"]) if int(numero) >= 1 else ""
    except (IndexError, TypeError, ValueError):
        return ""


def risposte(e: dict, letto: dict | None) -> list[str]:
    """«Il file c'e' gia'. Sostituirlo?» [Si'] [No], e Jack clicca la domanda: i pulsanti con cui si risponde. [] = non e' una domanda."""
    voci = (letto or {}).get("elementi") or []
    if e.get("t") != "Text" or len(e.get("n") or "") < 12 or any(x["t"] in (*_CAMPI, "CheckBox", "RadioButton", "ListItem", "DataItem", "TabItem", "Hyperlink") for x in voci):
        return []
    tasti = [x["n"] for x in voci if x["t"] == "Button" and x["n"] and not x.get("cornice") and "spento" not in str(x.get("s") or "").split(", ")]
    return tasti if 1 <= len(tasti) <= 4 and ("?" in e["n"] or len(e["n"]) >= 25) else []


def _la_stessa_riga(scelta: dict, adesso: list[dict], ultimi: list[dict]) -> list[dict]:
    """Di una tabella vale tutta la riga: la prima casella (la data, il cliente) si ripete, e intanto puo' esserne arrivata una nuova sopra. Se la riga e' cambiata (era «Da pagare»,
    adesso e' «Pagata») vale la prima casella, ma solo se era ed e' di una riga sola."""
    adesso = [e for e in adesso if e.get("riga")]
    if stesse := [e for e in adesso if e["riga"] == scelta["riga"]]:
        return stesse
    return adesso if len(adesso) == 1 and sum(1 for e in ultimi if e.get("riga") and e["n"] == scelta["n"]) == 1 else []


def _quali(nome: str, trovati: list[dict]) -> str:
    """Piu' d'uno con quel nome: subito quali sono, col numero da dire la prossima volta. Prima Jack doveva chiedere un altro elenco solo per saperlo."""
    ultimi, chi = _elenco(), lambda e: (e["t"], e["n"], e["x"], e["y"])  # noqa: E731
    gia = {chi(e): i for i, e in reversed(list(enumerate(ultimi, 1)))}
    numeri = [gia.get(chi(e), 0) for e in trovati[:12]]   # se stanno nell'elenco che ha davanti tengono il numero che hanno li'
    if not all(numeri) or len(set(numeri)) < len(numeri):
        ultimi[:], numeri = trovati[:12], list(range(1, len(numeri) + 1))
    dove = lambda e: f" — sulla stessa riga di «{e['riga'][:60]}»" if e.get("riga") else f" — nel punto {e['x']}, {e['y']}"  # noqa: E731
    return (f"Di «{nome}» ce n'e' piu' d'uno. Eccoli, da sinistra a destra e dall'alto in basso; rifai lo stesso gesto col «numero» di quello giusto:\n"
            + "\n".join(_riga(i, e) + dove(e) for i, e in zip(numeri, trovati)))


def _fermato() -> bool:
    from . import cornice
    return cornice.fermato()


def la_voce(e: dict, voci: list[dict], voce: str) -> dict:
    """Quella giusta fra le voci di un menu a tendina; se non c'e', dice quali ci sono."""
    giuste = pc_pagina.con_nome(voci, voce)
    if len(giuste) != 1 and (sua := pc_pagina.voce_detta([v["n"] for v in voci], voce, e.get("n") or "")):
        giuste = [v for v in voci if v["n"] == sua][:1]
    if len(giuste) != 1:
        raise Errore(f"Nel menu «{e['n'][:50]}» " + ("ce n'e' piu' d'una cosi'" if giuste else f"non c'e' «{voce[:60]}»") + ". Si sceglie tra: "
                     + ", ".join(f"«{v['n'][:50]}»" for v in (giuste or voci)[:30] if v["n"]) + ".")
    return giuste[0]


def quanto(e: dict, testo: str) -> float:
    """«60», «60%», «al massimo»: il valore da dare a un cursore."""
    da, a = (float(x) for x in re.search(r"da (\S+) a (\S+?)(?:,|$)", e.get("s") or "da 0 a 100").groups())
    if re.search(r"(?i)massim|max", testo):
        return a
    if re.search(r"(?i)minim|\bmin\b", testo):
        return da
    n = re.search(r"-?\d+(?:[.,]\d+)?", testo)
    if not n:
        raise Errore(f"«{e['n'][:50]}» e' un cursore da {da:g} a {a:g}: scrivi un numero.")
    v = float(n[0].replace(",", "."))
    return max(da, min(a, da + (a - da) * v / 100 if "%" in testo else v))


def _con_le_scelte(elementi: list[dict], secondi: float = 0.3) -> None:
    """«Durata (contiene «1 mese») (si sceglie tra: 3 mesi, 6 mesi)»: le voci dei menu a tendina di sempre si sanno anche a menu chiuso. Cosi' si sceglie in un gesto solo, e se
    prima di «Conferma» ce n'e' uno rimasto sulla voce sbagliata si vede (24/12/2026)."""
    fine = time.time() + secondi
    for e in [e for e in elementi if e.get("tendina")][:20]:
        try:
            u, chiedi = _parla_alla_tendina(e["tendina"]) if time.time() < fine else (None, None)
            voci = _voci_della_tendina(chiedi, 60, fine) if chiedi else []
            altre = chiedi(0x0146) - 60 if len(voci) == 60 else 0   # le nazioni, i comuni: si dicono le prime, e quante sono
        except Exception:  # noqa: BLE001 - si e' chiusa proprio adesso
            continue
        nomi = list(dict.fromkeys(" ".join(v["n"].split()) for v in voci if v["n"].strip()))
        if 1 < len(nomi) and all(len(n) <= 120 for n in nomi):
            e["o"] = nomi + ["…"] * max(0, min(altre, 5000))


def _parla_alla_tendina(finestra: int) -> tuple:
    """(user32, come si chiede qualcosa a un menu a tendina dei programmi di sempre). (user32, None) = non e' uno di quelli, o le sue voci non hanno un nome."""
    import ctypes
    from ctypes import wintypes
    u, classe = ctypes.WinDLL("user32", use_last_error=True), ctypes.create_unicode_buffer(200)
    u.SendMessageTimeoutW.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t, wintypes.UINT, wintypes.UINT, ctypes.c_void_p]
    u.GetClassNameW.argtypes, u.GetParent.argtypes, u.GetParent.restype = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int], [wintypes.HWND], wintypes.HWND
    u.GetDlgCtrlID.argtypes, u.GetWindowLongW.argtypes = [wintypes.HWND], [wintypes.HWND, ctypes.c_int]
    u.GetClassNameW(finestra, classe, 200)
    come = u.GetWindowLongW(finestra, -16)
    if "combo" not in classe.value.lower() or come & 0x30 and not come & 0x200:   # si disegna le voci da solo, e non sono parole
        return u, None

    def chiedi(cosa: int, w: int = 0, l: int = 0, chi: int = 0) -> int:
        esito = ctypes.c_ssize_t(-1)
        return esito.value if u.SendMessageTimeoutW(chi or finestra, cosa, w, l, 2, 800, ctypes.byref(esito)) else -1
    return u, chiedi


def _voci_della_tendina(chiedi, massimo: int = 3000, fine: float = 0.0) -> list[dict]:
    import ctypes
    voci = []
    for i in range(min(chiedi(0x0146), massimo)):  # CB_GETCOUNT, poi il testo di ogni voce
        if fine and time.time() > fine:
            break
        lungo = chiedi(0x0149, i)
        if 0 < lungo < 2000:
            nome = ctypes.create_unicode_buffer(lungo + 1)
            chiedi(0x0148, i, ctypes.addressof(nome))
            voci.append({"n": nome.value, "i": i})
    return voci


def _tendina_classica(finestra: int, e: dict, testo: str) -> str | None:
    """I menu a tendina dei programmi di sempre (WinForms, Delphi, le finestre di Windows): le voci si chiedono al menu, e scelta quella
    giusta si avvisa il programma come dopo un clic. None = non e' uno di quelli, o e' un campo dove si puo' scrivere altro."""
    u, chiedi = _parla_alla_tendina(finestra)
    voci = _voci_della_tendina(chiedi) if chiedi else []
    if not voci:
        return None
    try:
        giusta = la_voce(e, voci, testo)
    except Errore:
        if u.GetWindowLongW(finestra, -16) & 3 == 3:  # si puo' solo scegliere
            raise
        return None
    if chiedi(0x014E, giusta["i"]) != giusta["i"]:  # CB_SETCURSEL
        return None
    padre, numero = u.GetParent(finestra), u.GetDlgCtrlID(finestra) & 0xFFFF
    for avviso in (9, 1):  # CBN_SELENDOK, CBN_SELCHANGE
        chiedi(0x0111, avviso << 16 | numero, finestra, padre)
    return f"Scelto «{giusta['n'][:60]}» in «{e['n'][:50]}»"


def si_legge() -> bool:
    """Su questo computer le finestre dicono i loro pulsanti? Si chiede al sistema, senza guardarne una in particolare."""
    if mac.altrove():
        return mac.si_legge()
    U, auto, _u = _uia()
    return auto.GetRootElement().FindAll(U.TreeScope_Children, auto.CreateTrueCondition()).Length > 0


def _vero(e: dict) -> tuple:
    """L'elemento vero di Windows che sta dietro a quello dell'elenco: stesso tipo, stesso nome se si puo', il piu' vicino."""
    U, auto, u = _uia()
    if occupati.occupato(int(u.GetForegroundWindow() or 0)):
        raise Errore(occupati.ASPETTA_LUI)
    finestra, tipo = int(u.GetForegroundWindow() or 0), auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, getattr(U, f"UIA_{e.get('tipo_vero', e['t'])}ControlTypeId"))
    vero = e.get("vero", e["n"])
    col_nome = auto.CreateAndCondition(tipo, auto.CreatePropertyCondition(U.UIA_NamePropertyId, vero))
    if e.get("lungo"):
        raise Errore("Le righe di un elenco lungo si scelgono da li'.")
    dove = [h for h, _c in _riquadri(finestra)] if e.get("su") else [finestra]

    def lontano(x) -> int:
        r = x.CurrentBoundingRectangle
        return abs((r.left + r.right) // 2 - e["x"]) + abs((r.top + r.bottom) // 2 - e["y"])
    for condizione in (col_nome, tipo) if vero else (tipo,):
        trovati = [x for h in dove for x in elenchi_grandi.tutti(U, auto, h, condizione)[:300]]
        if trovati:
            return U, auto, min(trovati, key=lontano)
    raise Errore("Quel comando non c'e' piu'.")


def come_prima(e: dict, ora: dict, niente: bool) -> bool:
    """Il clic non e' arrivato? Una casella e una scelta lo dicono da sole; una scheda, una voce, un menu solo se («niente») sullo schermo
    non e' cambiato niente."""
    stato = ora.get("s") or ""
    if ora["t"] == "CheckBox":
        return stato == (e.get("s") or "") and "spuntata" in stato and "spento" not in stato
    if ora["t"] == "RadioButton":
        return "non scelta" in stato and "spento" not in stato
    return niente and ora["t"] in ("TabItem", "ListItem", "TreeItem", "DataItem", "MenuItem", "ComboBox", "SplitButton") and not re.search("scelta|apert|spento", stato)


def senza_clic(e: dict) -> bool:
    """Spunta, sceglie o apre chiedendolo al programma, come fa un lettore di schermo. Mai i pulsanti: premerli due volte non e' lo stesso."""
    if mac.altrove():
        return mac.senza_clic(e)
    if e.get("lungo"):
        try:
            return elenchi_grandi.scegli(e)
        except elenchi_grandi.Cambiato:
            return False
    try:
        U, _auto, chi = _vero(e)
        modo = lambda n: (p := chi.GetCurrentPattern(getattr(U, f"UIA_{n}PatternId"))) and p.QueryInterface(getattr(U, f"IUIAutomation{n}Pattern"))
        if e["t"] == "CheckBox":
            modo("Toggle").Toggle()
        elif e["t"] in ("MenuItem", "ComboBox", "SplitButton"):
            modo("ExpandCollapse").Expand()
        else:
            modo("SelectionItem").Select()
        return True
    except Exception:  # noqa: BLE001 - il programma non lo permette
        return False


def metti(e: dict, testo: str) -> bool:
    """Il testo dritto nel campo, senza tastiera (sostituisce quello che c'era)."""
    if mac.altrove():
        return mac.metti(e, testo)
    try:
        U, _auto, chi = _vero(e)
        campo = chi.GetCurrentPattern(U.UIA_ValuePatternId).QueryInterface(U.IUIAutomationValuePattern)
        if campo.CurrentIsReadOnly:
            return False
        campo.SetValue(testo)
        return True
    except Exception:  # noqa: BLE001
        return False


def imposta(e: dict, testo: str) -> str | None:
    """Menu a tendina e cursori si regolano come fanno i lettori di schermo: niente elenco da aprire e scorrere, niente trascinamenti.
    Ritorna cosa ha fatto; None = qui non si puo', e allora si usano mouse e tastiera."""
    if e.get("data"):
        try:
            return campi_data.scrivi(e, testo)
        except ValueError as exc:
            raise Errore(str(exc)) from exc
        except Exception:  # noqa: BLE001 - un campo fatto a modo suo: si prova coi tasti
            return None
    if mac.altrove():
        return mac.imposta(e, testo)
    if os.name != "nt":
        return None
    try:
        U, auto, menu = _vero(e)
        if e["t"] == "Slider":
            cursore = menu.GetCurrentPattern(U.UIA_RangeValuePatternId).QueryInterface(U.IUIAutomationRangeValuePattern)
            cursore.SetValue(quanto(e, testo))
            return f"Messo «{e['n'][:50]}» a {cursore.CurrentValue:g}"
        if menu.CurrentNativeWindowHandle and (fatto := _tendina_classica(int(menu.CurrentNativeWindowHandle), e, testo)):
            return fatto
        apre = menu.GetCurrentPattern(U.UIA_ExpandCollapsePatternId).QueryInterface(U.IUIAutomationExpandCollapsePattern)
        dentro = menu.FindFirst(U.TreeScope_Children, auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, U.UIA_EditControlTypeId)) if e["t"] == "ComboBox" else None
        si_scrive = bool(dentro) and dentro.GetCurrentPropertyValueEx(U.UIA_ValueIsReadOnlyPropertyId, True) is not True
        apre.Expand()
        time.sleep(0.15)
        try:
            righe = menu.FindAll(U.TreeScope_Descendants, auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, U.UIA_ListItemControlTypeId))
            voci = [{"n": righe.GetElement(i).CurrentName or "", "chi": righe.GetElement(i)} for i in range(min(righe.Length, 500))]
            if not voci:
                return None
            if si_scrive and len(pc_pagina.con_nome(voci, testo)) != 1:   # non e' tra le voci, ma li' si puo' anche scrivere
                return None
            giusta = la_voce(e, voci, testo)
            giusta["chi"].GetCurrentPattern(U.UIA_SelectionItemPatternId).QueryInterface(U.IUIAutomationSelectionItemPattern).Select()
        finally:
            apre.Collapse()
        return f"Scelto «{giusta['n'][:60]}» in «{e['n'][:50]}»"
    except Errore:
        raise
    except Exception:  # noqa: BLE001 - un menu fatto a modo suo
        return None


def schede(finestra: int) -> list[dict]:
    """Le schede di una finestra del browser (anche se non e' davanti): nome e centro, per cliccarla."""
    if mac.altrove():  # sul Mac si leggono solo le finestre davanti: le schede dietro non si cercano
        return []
    try:
        return [e for e in _interroga(finestra=finestra, nascosti=True)["elementi"] if e["t"] == "TabItem"]
    except Exception:  # noqa: BLE001
        return []
