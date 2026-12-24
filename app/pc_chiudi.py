"""«Chiudi WhatsApp»: chiudere davvero un'app, un sito o una finestra sul PC, e controllare che non ci sia piu'.

Prima Jack non aveva uno strumento per chiudere: doveva portare davanti la finestra giusta e premere alt+f4 o ctrl+w, e
il 22/12/2026 ha risposto «WhatsApp (la scheda del browser) e' chiuso» senza aver premuto niente, con WhatsApp ancora
aperto in Chrome. Qui si cerca dove e' aperto (la sua app, o la scheda di Chrome e di Edge), si chiude SOLO quello, senza
muovere il mouse e senza rubare il primo piano, e poi si riguarda: si dice «chiuso» solo se non c'e' piu'. Nel dubbio
(una finestra che non si lascia leggere) vale «ancora aperto».

- Di una finestra del browser si chiude solo la scheda, col suo pulsante «Chiudi»: le altre restano.
- Se il programma chiede qualcosa («Salvare le modifiche?») resta aperto e si dice cosa chiede: decide l'utente
  («senza_salvare» solo se l'ha detto lui).
- La finestra (o la scheda) di Jack non si chiude mai da qui: l'utente ci sta parlando dentro.
- «Tutte le finestre tranne il gestionale» si fa in un colpo solo: restano quelle da tenere, Jack, i terminali e gli editor
  (dentro puo' esserci un lavoro che gira). Se quella da tenere non si trova non si chiude niente: si chiede.

Gira sul PC dell'utente dentro Jack, come app/dove_app.py: lo chiama pc_schermo (azione «schermo_chiudi»). Le funzioni
che parlano con Windows sono separate, cosi' le prove le sostituiscono.
"""
from __future__ import annotations

import os
import re
import time

from . import dove_app, elementi, mano, parole_pc, programmi
from .strato import mac
from . import pc_schermo as ps

ATTESA = 4.0      # secondi per vederla sparire
MASSIMO = 15      # quante finestre o schede al massimo in una volta
TUTTE = 60        # e quante per «chiudi tutte le finestre»

# Come li chiama l'utente -> il nome usato qui sotto.
ALIAS = {
    "google chrome": "chrome", "microsoft edge": "edge", "msedge": "edge", "mozilla firefox": "firefox",
    "mozilla": "firefox", "chromium": "chrome", "microsoft word": "word", "microsoft excel": "excel", "microsoft powerpoint": "powerpoint",
    "power point": "powerpoint", "notepad": "blocco note", "blocco appunti": "blocco note", "blocco notes": "blocco note",
    "esplora risorse": "esplora file", "esplora": "esplora file", "file explorer": "esplora file", "calc": "calcolatrice",
    "calculator": "calcolatrice", "visual studio code": "vs code", "vscode": "vs code", "task manager": "gestione attivita",
    "impostazioni di windows": "impostazioni", "impostazioni del pc": "impostazioni", "adobe reader": "acrobat",
    "adobe acrobat": "acrobat", "acrobat reader": "acrobat", "ms paint": "paint", "microsoft paint": "paint",
}
# Il programma (.exe) di quelli che nel titolo della finestra non hanno il loro nome.
PROGRAMMI = {
    "chrome": ("chrome.exe",), "edge": ("msedge.exe",), "firefox": ("firefox.exe",), "opera": ("opera.exe",),
    "brave": ("brave.exe",), "word": ("winword.exe",), "excel": ("excel.exe",), "powerpoint": ("powerpnt.exe",),
    "paint": ("mspaint.exe",), "blocco note": ("notepad.exe",), "esplora file": ("explorer.exe",),
    "vs code": ("code.exe",), "gestione attivita": ("taskmgr.exe",), "vlc": ("vlc.exe",), "zoom": ("zoom.exe",),
    "vivaldi": ("vivaldi.exe",), "safari": ("safari.exe",), "steam": ("steam.exe", "steamwebhelper.exe"), "obs": ("obs64.exe", "obs32.exe"), "acrobat": ("acrobat.exe", "acrord32.exe"),
    "photoshop": ("photoshop.exe",), "terminale": ("windowsterminal.exe",),
}
# Le app che si chiamano in un altro modo se Windows e' in inglese.
TITOLI = {"calcolatrice": ("calcolatrice", "calculator"), "impostazioni": ("impostazioni", "settings"),
          "blocco note": ("blocco note", "notepad"), "foto": ("foto", "photos"), "orologio": ("orologio", "clock")}
BROWSER = {"chrome": "Chrome", "edge": "Edge", "firefox": "Firefox", "opera": "Opera", "brave": "Brave", "vivaldi": "Vivaldi", "safari": "Safari"}
_NOMI_BROWSER = {PROGRAMMI[k][0]: v for k, v in BROWSER.items()}
_CODA_BROWSER = re.compile(r"(?i)\s*[-–—]\s*(google chrome|chromium|microsoft\s*edge|mozilla firefox|opera|brave|vivaldi)(?:\s*[-–—]\s*[^-–—]{1,40})?$")
# Editor e terminali: il nome di un file nel titolo («server.py - Visual Studio Code») non basta per chiuderli, dentro c'e' del
# lavoro in corso o un programma che gira. Si chiudono solo se l'utente dice proprio loro.
_DELICATI = re.compile(r"^(?:code|devenv|idea64|pycharm64|sublime_text|notepad\+\+|windowsterminal|cmd|powershell|pwsh|wt|conhost|py(?:thonw?)?[\d.]*)\.exe$")
# La finestra che l'utente ha davanti («chiudi questa finestra»).
_DAVANTI = {"questa", "questa finestra", "questa scheda", "la finestra", "la scheda", "finestra", "scheda", "la finestra davanti",
            "finestra davanti", "quella davanti", "la finestra aperta", "la finestra attiva", "finestra attiva", "la pagina",
            "questa pagina", "pagina"}
_TUTTO = {"tutto", "tutte", "tutti", "tutte le finestre", "tutti i programmi", "tutte le app", "ogni cosa", "tutte le schede", "le altre", "gli altri",
          "tutte le altre", "tutti gli altri", "le altre finestre", "tutte le altre finestre", "tutte le finestre aperte", "le finestre", "le finestre aperte",
          "tutte le applicazioni", "tutti i programmi aperti", "tutte le app aperte", "tutto il resto", "il resto", "all", "everything", "all windows"}
_NON_FINESTRE = {"progman", "workerw", "shell_traywnd", "shell_secondarytraywnd"}  # il desktop e la barra di Windows
_NON_SALVARE = re.compile(r"(?i)^(non salvare( le modifiche)?|non salvo|don['’]?t save|no|esci|esci comunque|chiudi comunque|"
                          r"abbandona|esci senza salvare|leave|close anyway|discard)$")
_SCELTE = re.compile(r"(?i)^(salva( con nome)?|non salvare( le modifiche)?|annulla|esci|resta|rimani|s[iì]|no|save|don['’]?t save|"
                     r"cancel|leave|stay|ok|continua|esci comunque|chiudi comunque|termina adesso|chiudi tutte le schede|"
                     r"chiudi scheda corrente)$")
# Sul Mac a un documento mai salvato si risponde «Elimina» (o «Delete»), e i pulsanti possono finire coi puntini («Salva…»).
# Su Linux ogni scrivania ha le sue parole: «Chiudi senza salvare», «Scarta».
_NON_SALVARE_MAC = re.compile(r"(?i)^(non salvare|don['’]?t save|elimina|delete|annulla le modifiche|revert changes|(?:chiudi|esci) senza salvare|"
                              r"(?:close|quit) without saving|scarta(?: (?:tutto|le modifiche))?|discard(?: (?:all|changes))?|abbandona(?: le modifiche)?)$")


# ------------------------------------------------------------------ Windows (le prove li sostituiscono)

def _finestre() -> list[dict]:
    """Le finestre aperte, anche ridotte a icona: quelle «coperte» (un'app dello Store sospesa) per Windows sono aperte, ma
    l'utente non le vede. {"hwnd", "titolo", "exe"}"""
    if mac.altrove():
        tutte = dove_app.finestre(ridotte=True)
        domande = {f["numero"] for f in mac.finestre(ridotte=True) if f.get("di")}  # su Linux si sa: se ne vanno con la loro finestra
        return [f for f in tutte if f["hwnd"] not in domande] or tutte
    tutte = dove_app.finestre()
    if os.name != "nt":
        return tutte
    return [f for f in tutte if not _coperta(f["hwnd"]) and _classe(f["hwnd"]).lower() not in _NON_FINESTRE]


def _coperta(hwnd: int) -> bool:
    import ctypes
    from ctypes import wintypes
    v = wintypes.DWORD()
    try:
        ctypes.windll.dwmapi.DwmGetWindowAttribute(wintypes.HWND(hwnd), 14, ctypes.byref(v), ctypes.sizeof(v))
    except OSError:
        return False
    return bool(v.value)


def _classe(hwnd: int) -> str:
    import ctypes
    buf = ctypes.create_unicode_buffer(256)
    ctypes.windll.user32.GetClassNameW(hwnd, buf, 256)
    return buf.value


def _davanti() -> int:
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    u.GetForegroundWindow.restype = wintypes.HWND
    return int(u.GetForegroundWindow() or 0)


def _esiste(hwnd: int) -> bool:
    import ctypes
    u = ctypes.windll.user32
    return bool(u.IsWindow(hwnd) and u.IsWindowVisible(hwnd)) and not _coperta(hwnd)


def _manda_chiudi(hwnd: int) -> bool:
    """Chiede alla finestra di chiudersi, come la X in alto a destra. False = Windows non lo permette (un programma
    avviato come amministratore)."""
    import ctypes
    u = ctypes.WinDLL("user32", use_last_error=True)
    if u.PostMessageW(hwnd, 0x0010, 0, 0):  # WM_CLOSE
        return True
    return ctypes.get_last_error() != 5  # 5 = accesso negato; altro = nel frattempo non c'e' gia' piu'


def _voci_schede(U, auto, hwnd: int) -> list:
    """Le schede vere di una finestra del browser (non i «tab» dentro una pagina web), come oggetti di Windows."""
    trovate = auto.ElementFromHandle(hwnd).FindAll(
        U.TreeScope_Descendants, auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, U.UIA_TabItemControlTypeId))
    tutte = [trovate.GetElement(i) for i in range(trovate.Length)]
    vere = [t for t in tutte if (t.CurrentClassName or "") in ("Tab", "EdgeTab")]  # Chrome ed Edge
    return vere or [t for t in tutte if _x_della_scheda(U, auto, t)]


def _numero_scheda(t) -> str:
    """Il numero interno di una scheda: resta lo stesso finche' vive, il nome no («(2) WhatsApp» diventa «(3) ...»)."""
    try:
        return ".".join(str(x) for x in t.GetRuntimeId())
    except Exception:  # noqa: BLE001
        return ""


def _x_della_scheda(U, auto, scheda):
    trovato = scheda.FindFirst(U.TreeScope_Descendants,
                               auto.CreatePropertyCondition(U.UIA_ClassNamePropertyId, "TabCloseButton"))
    if trovato:
        return trovato
    pulsanti = scheda.FindAll(U.TreeScope_Descendants,
                              auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, U.UIA_ButtonControlTypeId))
    for i in range(pulsanti.Length):
        p = pulsanti.GetElement(i)
        if parole_pc.CHIUDE.search(p.CurrentName or ""):
            return p
    return None


def _schede(hwnd: int) -> list[dict]:
    """Le schede di una finestra del browser: [{"id", "nome"}]. Vuoto = non si leggono (una finestra del browser aperta ne
    ha sempre almeno una)."""
    if mac.altrove():
        return []
    try:
        U, auto, _u = elementi._uia()
        return [{"id": _numero_scheda(t), "nome": str(t.CurrentName or "")} for t in _voci_schede(U, auto, hwnd)]
    except Exception:  # noqa: BLE001 - finestra chiusa intanto, componente che manca
        return []


def _chiudi_scheda(hwnd: int, scheda: dict) -> bool:
    """Preme la X di quella scheda, senza mouse. Con tante schede strette Chrome la X non la mostra: si sceglie la
    scheda (allora compare) e, chiusa quella, si torna a quella che l'utente stava guardando."""
    try:
        U, auto, _u = elementi._uia()

        def cerca(numero: str, nome: str = ""):
            voci = _voci_schede(U, auto, hwnd)
            return next((v for v in voci if numero and _numero_scheda(v) == numero), None) or (
                next((v for v in voci if v.CurrentName == nome), None) if nome and not numero else None)

        def scelta(t):
            p = t.GetCurrentPattern(U.UIA_SelectionItemPatternId)
            return p.QueryInterface(U.IUIAutomationSelectionItemPattern) if p else None

        def premi_x(t) -> bool:
            x = _x_della_scheda(U, auto, t)
            p = x.GetCurrentPattern(U.UIA_InvokePatternId) if x else None
            if not p:
                return False
            p.QueryInterface(U.IUIAutomationInvokePattern).Invoke()
            return True

        t = cerca(scheda["id"], scheda["nome"])
        if t is None:
            return False
        if premi_x(t):
            return True
        prima = next((_numero_scheda(v) for v in _voci_schede(U, auto, hwnd) if (s := scelta(v)) and s.CurrentIsSelected), "")
        if not (s := scelta(t)):
            return False
        s.Select()
        time.sleep(0.4)
        t = cerca(scheda["id"], scheda["nome"])
        if t is None or not premi_x(t):
            return False
        time.sleep(0.4)
        torna = cerca(prima) if prima and prima != scheda["id"] else None
        if torna is not None and (s := scelta(torna)):
            s.Select()
        return True
    except Exception:  # noqa: BLE001 - si prova con la tastiera
        return False


def mostra_scheda(hwnd: int, titolo: str, quale: int = 0) -> bool:
    """Mette davanti, dentro la sua finestra, la scheda con quel titolo (la «quale»-esima, se ce n'e' piu' d'una), senza mouse.
    False = non c'e'."""
    if mac.altrove():
        return False
    try:
        U, auto, _u = elementi._uia()
        uguali = [t for t in _voci_schede(U, auto, hwnd) if _stesso(t.CurrentName or "", titolo)]
        p = uguali[quale].GetCurrentPattern(U.UIA_SelectionItemPatternId) if quale < len(uguali) else None
        if not p:
            return False
        p.QueryInterface(U.IUIAutomationSelectionItemPattern).Select()
        return True
    except Exception:  # noqa: BLE001 - finestra chiusa intanto, schede che non si leggono
        return False


def _con_la_tastiera(b: dict) -> bool:
    """Se la X non si preme da sola: la finestra davanti, la scheda scelta col mouse e ctrl+w, come una persona. Solo se
    davanti c'e' davvero quella: ctrl+w chiuderebbe un'altra scheda."""
    dove_app.davanti(b["hwnd"])
    if not _stesso(b["nome"], ps.finestra_davanti()):
        scheda = next((s for s in dove_app.schede(b["hwnd"]) if s["n"] == b["nome"]), None)
        if scheda is None:
            return False
        dove_app.clicca(scheda["x"], scheda["y"])
        if not _stesso(b["nome"], ps.finestra_davanti()):
            return False
    pg = ps._pg()
    mano.prima_di_agire(tastiera=True)
    if mac.altrove() and b["tipo"] == "finestra" and b["dove"] in BROWSER.values():
        pg.hotkey("cmd" if mac.SU_MAC else "ctrl", "shift", "w")  # tutta la finestra del browser: cmd+w chiuderebbe solo la scheda davanti
    else:
        pg.hotkey("ctrl", "w")  # sul Mac diventa cmd+w
    mano.mio()
    return True


def _scelta(nome: str) -> bool:
    """E' il pulsante di una domanda («Salva», «Annulla»)?"""
    n = nome.strip().rstrip("….").strip() if mac.altrove() else nome.strip()
    return bool(_SCELTE.match(n) or parole_pc.RISPOSTE.match(n) or mac.altrove() and _senza_salvare(n))


def _senza_salvare(nome: str) -> bool:
    """E' il pulsante che chiude senza salvare?"""
    n = nome.strip()
    if parole_pc.NON_SALVARE.match(n):
        return True
    return bool(_NON_SALVARE_MAC.match(n) or parole_pc.ELIMINA.match(n)) if mac.altrove() else bool(_NON_SALVARE.match(n))


# Nelle domande di Windows i tre pulsanti hanno un nome interno uguale in ogni lingua: nelle finestre di sempre 6 = si', 7 = no, 2 = annulla; in quelle nuove
# Primary, Secondary e Close. Con tutti e tre insieme la domanda e' «vuoi salvare?»; con due soli puo' essere qualunque cosa.
_INTERNI = {"6": "si", "commandbutton_6": "si", "primarybutton": "si", "7": "no", "commandbutton_7": "no", "secondarybutton": "no",
            "2": "annulla", "commandbutton_2": "annulla", "closebutton": "annulla"}


def _tre_risposte(hwnd: int) -> dict:
    """I pulsanti «Salva», «Non salvare» e «Annulla» trovati dal nome interno, in qualunque lingua. {} = quella domanda non c'e'."""
    if mac.altrove():
        return {}
    try:
        U, auto, _u = elementi._uia()
        trovati = auto.ElementFromHandle(hwnd).FindAll(
            U.TreeScope_Descendants, auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, U.UIA_ButtonControlTypeId))
        tre = {}
        for i in range(trovati.Length):
            b = trovati.GetElement(i)
            quale = _INTERNI.get((b.CurrentAutomationId or "").lower())
            if quale:
                tre.setdefault(quale, b)
        return tre if len(tre) == 3 else {}
    except Exception:  # noqa: BLE001 - finestra chiusa intanto, componente che manca
        return {}


def _chiede_lei(hwnd: int) -> bool:
    """Sul Mac e su Linux la domanda e' una finestra a parte dello stesso programma: se e' davanti si legge quella."""
    if not mac.altrove():
        return False
    try:
        tutte = mac.finestre()
        sua = next((w for w in tutte if w["numero"] == hwnd), None)
        return sua is None or tutte[0]["pid"] == sua["pid"] and tutte[0].get("di", 0) in (0, hwnd)  # la domanda di un altro documento non e' la sua
    except Exception:  # noqa: BLE001
        return True


def _dentro(hwnd: int) -> list[dict]:
    sua = mac.sua_domanda(hwnd) if mac.altrove() and not mac.SU_MAC else hwnd  # su Linux la domanda dice di chi e', anche se davanti c'e' altro
    return elementi._interroga(finestra=sua if sua != hwnd or not _chiede_lei(hwnd) else None)["elementi"]


def _domanda(hwnd: int) -> tuple[str, list[str]]:
    """Cosa chiede la finestra che non si e' chiusa («Salvare le modifiche?») e i pulsanti per rispondere."""
    try:
        el = _dentro(hwnd)
    except Exception:  # noqa: BLE001
        return "", []
    scelte = list(dict.fromkeys(e["n"].strip() for e in el if e["t"] == "Button" and _scelta(e["n"])))
    if not any(_senza_salvare(n) for n in scelte):
        scelte = list(dict.fromkeys([(b.CurrentName or "").strip() for b in _tre_risposte(hwnd).values()] + scelte))
    testi = [" ".join(e["n"].split()) for e in el if e["t"] == "Text" and 6 < len(e["n"]) < 240]
    frase = next((t for t in testi if "?" in t), "") or next(
        (t for t in testi if re.search(r"(?i)salva|save|modific|uscire|chiud", t)), "")
    return (frase, scelte) if scelte else ("", [])


def _premi_risposta(hwnd: int) -> bool:
    """Preme il pulsante della domanda («Non salvare») senza mouse (sul Mac col mouse)."""
    if mac.altrove():
        try:
            if not _chiede_lei(hwnd):  # davanti c'e' un altro programma, che puo' avere una domanda uguale
                dove_app.davanti(hwnd)
            suoi = [e for e in _dentro(hwnd) if e["t"] == "Button" and _scelta(e["n"])]
            scelto = next((e for e in suoi if _senza_salvare(e["n"])), None)
            if scelto is None or len(suoi) < 2:  # un «Elimina» da solo non e' la risposta a «vuoi salvare?»
                return False
            dove_app.clicca(scelto["x"], scelto["y"])
            return True
        except Exception:  # noqa: BLE001
            return False
    try:
        U, auto, _u = elementi._uia()
        trovati = auto.ElementFromHandle(hwnd).FindAll(
            U.TreeScope_Descendants, auto.CreatePropertyCondition(U.UIA_ControlTypePropertyId, U.UIA_ButtonControlTypeId))
        tutti = [trovati.GetElement(i) for i in range(trovati.Length)]
        for b in [b for b in tutti if _senza_salvare(b.CurrentName or "")] or [b for b in [_tre_risposte(hwnd).get("no")] if b]:
            p = b.GetCurrentPattern(U.UIA_InvokePatternId)
            if p:
                p.QueryInterface(U.IUIAutomationInvokePattern).Invoke()
                return True
    except Exception:  # noqa: BLE001
        pass
    return False


# ------------------------------------------------------------------ cosa chiudere

def pulisci(cosa: str) -> str:
    """«la finestra di Paint» -> «paint», «l'app Spotify» -> «spotify», «Chrome sul PC» -> «chrome»."""
    c = " ".join(str(cosa or "").replace("’", "'").split()).strip(" .!?,;:«»\"'").lower()
    c = re.sub(r"\s+(?:sul|nel|dal|su)\s+(?:mio\s+)?(?:pc\d*|computer|portatile)$", "", c)
    if c in _DAVANTI or c in _TUTTO:
        return c
    c = re.sub(r"^(?:l'app(?:licazione)?|app|il\s+programma|programma|la\s+finestra|finestra|la\s+scheda|scheda|la\s+pagina|pagina|"
               r"il\s+sito|sito)\s+(?:di\s+|del\s+|della\s+|dell'|con\s+|dove\s+c'e'\s+|web\s+di\s+)?", "", c)
    c = re.sub(r"^(?:il|lo|la|i|gli|le|un|uno|una)\s+|^l'", "", c).strip()
    piano = dove_app._piatto(c)
    return ALIAS.get(piano) or programmi.genere(c) or piano or c


def _pezzi(titolo: str) -> list[str]:
    """«(3) Senza titolo - Paint» -> ["senza titolo", "paint"]: i nomi dentro un titolo."""
    t = re.sub(r"^\(\d+\+?\)\s*", "", str(titolo or "").replace("​", "").replace("●", "").strip())
    return [p for p in (dove_app._piatto(x) for x in re.split(r"\s+[-–—|·•]\s+", t)) if p]


def _stesso(nome: str, titolo: str) -> bool:
    """Il titolo della finestra davanti e' quello della scheda? (la scheda puo' avere in coda «Memoria utilizzata - 22
    MB», il titolo «Google Chrome»)."""
    a, b = _pezzi(nome), _pezzi(titolo)
    return bool(a and b and a[0] == b[0])


def _e_programma(nome: str, exe: str) -> bool:
    """La finestra e' di quel programma? Sul Mac il titolo non dice di chi e' («Senza titolo»): lo dice il nome dell'app, che
    l'utente puo' chiamare in italiano."""
    if exe in PROGRAMMI.get(nome, (nome.replace(" ", "") + ".exe",)):
        return True
    return mac.altrove() and dove_app._piatto(exe) in {dove_app._piatto(nome), dove_app._piatto(mac.APP_ITALIANE.get(nome, nome))}


def _somiglia(nome: str, titolo: str) -> int:
    """2 = e' proprio lui («Calcolatrice», «appunti.txt - Blocco note»), 1 = il nome compare nel titolo, 0 = no."""
    pezzi = _pezzi(titolo)
    if any(n in pezzi for n in TITOLI.get(nome, (nome,))):
        return 2
    if nome in programmi.WINDOWS and programmi.genere(re.split(r"\s+[-–—|·•]\s+", str(titolo or ""))[-1]) == nome:
        return 2  # «Rechner», «電卓»: il programma, in fondo al titolo, nella lingua di questo computer
    senza = [re.sub(r"\.\w{2,5}$", "", p) for p in pezzi]  # «la relazione» e' «Relazione.docx - Word»
    return 1 if nome and f" {nome} " in f" {' '.join([*pezzi, *senza])} " else 0


_DOPO_JACK = re.compile(r"^(google chrome|microsoft ?edge|mozilla firefox|opera|brave|memoria|memory|riproduzione|audio|in riproduzione)")


def e_jack(titolo: str, exe: str = "") -> bool:
    """La finestra di Jack, o la scheda del browser con la sua chat aperta (il titolo della pagina e' «Jack»)."""
    pezzi = _pezzi(titolo)
    if "jack team" in pezzi[1:3]:   # «Oggi · Jack Team»: li' il nome della pagina viene prima
        pezzi = pezzi[pezzi.index("jack team"):]
    return exe == "jack.exe" or bool(pezzi) and pezzi[0] in ("jack", "jack code", "jack team") and (
        len(pezzi) == 1 or bool(_DOPO_JACK.match(pezzi[1])))


def _browser(f: dict) -> str:
    """«Chrome», «Edge»... se la finestra e' di un browser, se no ""."""
    if mac.altrove():
        return BROWSER.get(dove_app._browser_di(f), "")
    if not _CODA_BROWSER.search(f["titolo"].replace("​", "")):
        return ""  # un sito installato come app («WhatsApp Web» in una finestra sua, senza schede): e' una finestra
    return _NOMI_BROWSER.get(f["exe"], "")


def _schede_di(f: dict) -> tuple[list[dict], bool]:
    """Le schede di una finestra del browser, e se si sono viste tutte. Se non si leggono (il Mac) resta quella davanti, dal
    titolo della finestra: allora «non c'e'» non si puo' dire."""
    tutte = _schede(f["hwnd"])
    if tutte:
        return tutte, True
    t = _CODA_BROWSER.sub("", f["titolo"].replace("​", ""))
    return ([{"id": "", "nome": t}] if t and dove_app._piatto(t) != _browser(f).lower() else []), False


def _scheda(f: dict, s: dict) -> dict:
    return {"tipo": "scheda", "hwnd": f["hwnd"], "id": s["id"], "nome": s["nome"], "dove": f"una scheda di {_browser(f)}"}


def _finestra(f: dict, dove: str = "") -> dict:
    return {"tipo": "finestra", "hwnd": f["hwnd"], "id": "", "nome": f["titolo"], "dove": dove}


def trova(cosa: str, da_tenere: bool = False) -> tuple[str, list[dict]]:
    """Cosa chiudere: ("ok", [...]), ("quale", [...] tra cui scegliere), ("jack", []), ("tutto", []), ("niente", []) se non e'
    aperto, ("non_so", []) se non l'ho visto ma qualche scheda non si lascia leggere. «da_tenere»: si cerca che cosa lasciare aperto, e allora valgono tutte quelle che gli
    somigliano: una cartella che si chiama «Gestionale» non vuol dire che il gestionale vero si puo' chiudere."""
    nome = pulisci(cosa)
    if nome in _TUTTO:
        return "tutto", []
    if nome in ("jack", "jack code"):
        return "jack", []
    tutte = _finestre()
    if nome in _DAVANTI:
        f = next(iter(dove_app.finestre()), None) if mac.altrove() else next((x for x in tutte if x["hwnd"] == _davanti()), None)
        if not f:
            return "niente", []
        if e_jack(f["titolo"], f["exe"]):
            return "jack", []
        s = next((s for s in _schede_di(f)[0] if _stesso(s["nome"], f["titolo"])), None) if _browser(f) else None
        return "ok", [_scheda(f, s) if s else _finestra(f)]

    # Un browser intero: tutte le sue finestre (non quella con dentro la chat di Jack).
    if nome in BROWSER or nome in ("browser", "internet"):
        sue = [f for f in tutte if _browser(f) and (nome not in BROWSER or _browser(f) == BROWSER[nome])]
        libere = [f for f in sue if not any(e_jack(s["nome"]) for s in _schede_di(f)[0])]
        if sue and not libere:
            return "jack", []
        return ("ok", [{**_finestra(f, _browser(f)), "resta_jack": len(libere) < len(sue)} for f in libere]) if libere \
            else ("niente", [])

    schede = [(f, *_schede_di(f)) for f in tutte if _browser(f)]
    viste_tutte = all(completo for _f, _s, completo in schede)
    nessuno = ("niente", []) if viste_tutte else ("non_so", [])

    # Un servizio noto (WhatsApp, Gmail, YouTube...): la sua app e le sue schede, dovunque siano.
    s = dove_app.servizio(cosa if ps.SITO.search(cosa) else dove_app.quale_posta() if nome in dove_app.POSTA else nome)
    if s:
        trovati = [] if s["sito"] and s["app"] else [_finestra(f, "la sua app") for f in tutte if dove_app._e_app(f, s)]
        trovati += [_finestra(f, "la sua finestra") for f in tutte if f["exe"] in _NOMI_BROWSER and not _browser(f)
                    and not e_jack(f["titolo"], f["exe"]) and any(k in _pezzi(f["titolo"]) or f"{k} web" in _pezzi(f["titolo"]) for k in s["titolo"])]
        trovati += [_scheda(f, x) for f, sue, _c in schede for x in sue
                    if dove_app._titolo_del(s, x["nome"]) and not e_jack(x["nome"])]
        if trovati:
            return "ok", trovati
        if nome not in dove_app.POSTA:
            return nessuno

    # Un programma o una finestra qualunque: prima chi e' proprio lui, poi chi ha quel nome nel titolo (se e' uno solo).
    esatti, simili, delicati = [], [], []
    for f in tutte:
        if _browser(f) or e_jack(f["titolo"], f["exe"]):
            continue
        voto = 2 if _e_programma(nome, f["exe"]) else _somiglia(nome, f["titolo"])
        if voto == 2 and _DELICATI.match(f["exe"]) and _pezzi(f["titolo"])[0] == nome and len(_pezzi(f["titolo"])) > 1:
            voto = 1  # «chiudi server.py»: e' il file aperto nell'editor, non il programma
        if voto:
            (esatti if voto == 2 else delicati if _DELICATI.match(f["exe"]) else simili).append(_finestra(f))
    if esatti and not da_tenere:  # «chiudi Paint»: la finestra di Paint, non la scheda di un sito che si chiama «Paint»
        return "ok", esatti
    for f, sue, _c in schede:
        for x in sue:
            voto = 0 if e_jack(x["nome"]) else _somiglia(nome, x["nome"])
            if voto:
                (esatti if voto == 2 else simili).append(_scheda(f, x))
    if da_tenere:
        return ("ok", esatti + simili + delicati) if esatti or simili or delicati else nessuno
    if esatti:
        return "ok", esatti
    if len(simili) == 1 and not delicati:
        return "ok", simili
    return ("quale", simili + delicati) if simili or delicati else nessuno


# ------------------------------------------------------------------ quelle da lasciare aperte

def _da_tenere(tranne: list[str]) -> tuple[dict[int, str], list[str]]:
    """({finestra: come si chiama} da lasciare aperte, i nomi che tra quelle aperte non ci sono). Di una scheda del browser resta tutta la sua finestra."""
    tieni, mancano = {}, []
    for nome in tranne:
        nome = re.sub(r"(?i)^quell[aoei]\s+(?:di\s+|del(?:l[aoei']?)?\s*|con\s+)", "", str(nome).strip())
        come, quali = trova(nome, da_tenere=True)
        if come in ("ok", "quale"):
            tieni |= {b["hwnd"]: b["nome"] for b in quali}
        elif come != "jack":  # quella di Jack resta comunque
            mancano.append(nome)
    return tieni | _compagne(tieni), mancano


_DI_TUTTI = {"explorer.exe", "applicationframehost.exe", *_NOMI_BROWSER}   # un programma solo per finestre che fra loro non c'entrano


def _padrona(hwnd: int) -> int:
    """La finestra da cui e' nata questa: «Salva con nome» e' di quella di Word. Se stessa = e' lei la principale."""
    if os.name != "nt" or mac.altrove():
        return hwnd
    import ctypes
    from ctypes import wintypes
    u = ctypes.WinDLL("user32")
    u.GetAncestor.argtypes, u.GetAncestor.restype = [wintypes.HWND, wintypes.UINT], wintypes.HWND
    return int(u.GetAncestor(hwnd, 3) or hwnd)


def _processo(hwnd: int) -> int:
    from . import posto
    return 0 if os.name != "nt" or mac.altrove() else posto._processo(hwnd)


def _due_documenti(a: str, b: str) -> bool:
    """«Relazione.docx - Word» e «Lettera.docx - Word»: chi vuole tenere il primo non ha parlato del secondo."""
    x, y = _pezzi(a), _pezzi(b)
    return len(x) > 1 and len(y) > 1 and x[-1].split()[0] == y[-1].split()[0]


def _compagne(tieni: dict[int, str]) -> dict[int, str]:
    """Le altre finestre di quello che resta aperto: la domanda che sta facendo, la scheda del cliente lasciata a meta'. Chiudendole si perdeva il lavoro proprio nel programma
    da tenere (24/12/2026). Nel dubbio restano aperte."""
    if not tieni:
        return {}
    tutte, padrone, suoi = _finestre(), {_padrona(h) for h in tieni}, {}
    for f in tutte:
        if f["hwnd"] in tieni and f["exe"] not in _DI_TUTTI and (p := _processo(f["hwnd"])):
            suoi.setdefault(p, []).append(f["titolo"])
    fuori = {}
    for f in tutte:
        if f["hwnd"] in tieni:
            continue
        titoli = suoi.get(_processo(f["hwnd"])) if f["exe"] not in _DI_TUTTI else None
        if _padrona(f["hwnd"]) in padrone or titoli and not any(_due_documenti(f["titolo"], t) for t in titoli):
            fuori[f["hwnd"]] = f["titolo"]
    return fuori


def _al_lavoro(f: dict) -> bool:
    """Un terminale o un editor: chiuderli ferma quello che ci gira dentro, e quasi mai chiedono prima."""
    from . import gesti_delicati, pc_guardia
    return bool(_DELICATI.match(f["exe"])) or gesti_delicati.e_un_terminale(*pc_guardia.finestra(f["hwnd"]))


def _di_servizio(hwnd: int) -> bool:
    """Una finestrella che nella barra di Windows non c'e' (un riquadro sopra i giochi, la tastiera a schermo): non e' un programma da chiudere."""
    if os.name != "nt" or mac.altrove():
        return False
    import ctypes
    from ctypes import wintypes
    stile = ctypes.windll.user32.GetWindowLongW(wintypes.HWND(hwnd), -20)
    return bool(stile & 0x08000080) and not stile & 0x40000  # WS_EX_NOACTIVATE, WS_EX_TOOLWINDOW, e non WS_EX_APPWINDOW


def _tra_virgolette(nomi: list[str], massimo: int = 12) -> str:
    return "; ".join(f"«{n}»" for n in nomi[:massimo]) + (f" e altre {len(nomi) - massimo}" if len(nomi) > massimo else "")


def _chiudi_tutte(a: dict, tieni: dict[int, str], attesa: float) -> dict:
    """Tutte le finestre meno quelle da tenere, una dietro l'altra dalla piu' davanti: cosi' una domanda aperta se ne va prima della sua finestra."""
    chiuse, restano, ferme, dubbie, jack, tutte = [], [], [], [], False, _finestre()
    schede = {f["hwnd"]: _schede_di(f) for f in tutte if _browser(f)}
    si_vede = any(e_jack(f["titolo"], f["exe"]) or any(e_jack(s["nome"]) for s in schede.get(f["hwnd"], ([], True))[0]) for f in tutte)
    for f in [f for f in tutte if f["hwnd"] not in tieni and not f.get("altrove") and not _di_servizio(f["hwnd"])][:TUTTE]:
        sue, complete = schede.get(f["hwnd"], ([], True))
        if e_jack(f["titolo"], f["exe"]) or any(e_jack(s["nome"]) for s in sue):
            jack = True
        elif not complete and not si_vede:   # le schede dietro non si leggono, e la chat con cui l'utente sta parlando non si vede da nessuna parte: puo' essere li'
            dubbie.append(_breve(f["titolo"]))
        elif _al_lavoro(f):
            ferme.append(_breve(f["titolo"]))
        elif resta := _chiudi_uno(_finestra(f), bool(a.get("senza_salvare")), attesa):
            restano.append(resta)
        else:
            chiuse.append({"nome": _breve(f["titolo"]), "dove": ""})
    lasciate, nomi = [_breve(n) for n in tieni.values()], [c["nome"] for c in chiuse]
    testo = ((f"CHIUSE e controllate {len(chiuse)} finestre: {_tra_virgolette(nomi, 20)}." if len(chiuse) > 1 else f"CHIUSA e controllata: {_tra_virgolette(nomi)}." if chiuse
              else "NON HO CHIUSO NIENTE" + (": non c'era altro da chiudere." if not restano and not ferme and not dubbie else "."))
             + (f" LASCIATE APERTE come vuole l'utente: {_tra_virgolette(lasciate)}." if lasciate else "")
             + "".join(f" ANCORA APERTA «{r['nome']}»: {r['perche']}" + (f" (pulsanti: {', '.join(r['scelte'])}): chiedi all'utente cosa vuole fare" if r.get("scelte") else "") + "."
                       for r in restano[:6])
             + (f" NON TOCCATI, perche' chiuderli ferma quello che ci gira dentro: {_tra_virgolette(ferme)}. Diglielo; se li vuole chiusi, uno per volta col loro nome." if ferme else "")
             + (f" NON CHIUSE, perche' non vedo tutte le loro schede e in una puo' esserci questa chat: {_tra_virgolette(dubbie)}. Diglielo; se le vuole chiuse, col loro nome." if dubbie else "")
             + (" La finestra di Jack resta aperta." if jack and not chiuse else ""))
    return {"esito": "aperto" if restano else "chiuso" if chiuse else "non_aperto", "testo": testo, "chiuse": chiuse, "lasciate": lasciate, "ferme": ferme, "dubbie": dubbie, "tutte": True,
            "restano": [{k: v for k, v in x.items() if k != "hwnd"} for x in restano], "dove": "", "resta_jack": jack}


# ------------------------------------------------------------------ chiudere e controllare

def _breve(nome: str, n: int = 60) -> str:
    nome = re.sub(r"\s+-\s+(?:Memoria utilizzata|Memory usage).*$", "", " ".join(str(nome or "").split()))
    return nome if len(nome) <= n else nome[:n].rstrip() + "…"


def _c_e_ancora(b: dict) -> bool:
    """La scheda o la finestra c'e' ancora? Se non si riesce a guardare vale si': «chiuso» si dice solo se si e' visto."""
    if mac.altrove():
        try:
            sua = next((f for f in mac.finestre(ridotte=True) if f["numero"] == b["hwnd"]), None)
        except Exception:  # noqa: BLE001
            return True
        if sua is None or b["tipo"] == "finestra":
            return sua is not None
        t = sua["titolo"] or sua["app"]
        return t == b["nome"] or _stesso(b["nome"], t)
    if not _esiste(b["hwnd"]):
        return False
    if b["tipo"] == "finestra":
        return True
    adesso = _schede(b["hwnd"])
    if not adesso:
        return True
    return any(s["id"] == b["id"] if b["id"] else _stesso(s["nome"], b["nome"]) for s in adesso)


def _ridotta(hwnd: int) -> bool:
    if mac.altrove():
        try:
            return any(f["numero"] == hwnd and f.get("ridotta") for f in mac.finestre(ridotte=True))
        except Exception:  # noqa: BLE001
            return False
    if os.name != "nt":
        return False
    import ctypes
    from ctypes import wintypes
    return bool(ctypes.windll.user32.IsIconic(wintypes.HWND(hwnd)))


def _in_vista(hwnd: int) -> None:
    try:
        dove_app.davanti(hwnd)
    except Exception:  # noqa: BLE001
        pass


def _chiudi_uno(b: dict, senza_salvare: bool, attesa: float) -> dict | None:
    """Chiude una scheda o una finestra e aspetta di non vederla piu'. None = chiusa; se no {"nome", "perche", "scelte"}."""
    risposto = False
    if b["tipo"] == "scheda" or mac.altrove():
        if mac.altrove() and not _c_e_ancora(b):  # se n'e' andata con quella di prima (la domanda «vuoi salvare?» e' una finestra)
            return None
        if mac.altrove() and b["tipo"] == "finestra" and senza_salvare and _domanda(b["hwnd"])[1]:  # lo sta gia' chiedendo: si risponde
            risposto = _premi_risposta(b["hwnd"])
    if risposto:
        pass
    elif b["tipo"] == "scheda" or mac.altrove():
        if b["tipo"] == "finestra" and mac.altrove() and (mac.chiudi(b["hwnd"]) or not mac.SU_MAC):  # come con la sua X, o col pulsante rosso del Mac
            pass
        elif not ((not mac.altrove() and _chiudi_scheda(b["hwnd"], b)) or _con_la_tastiera(b)):
            time.sleep(0.5)
            if mac.altrove() and not _c_e_ancora(b):  # stava sparendo proprio adesso
                return None
            return {"nome": _breve(b["nome"]), "perche": "non sono riuscito a portarla davanti per chiuderla", "scelte": []}
    elif not _manda_chiudi(b["hwnd"]):
        return {"nome": _breve(b["nome"]), "perche": "Windows non me lo lascia chiudere (e' un programma avviato come "
                                                     "amministratore): puo' chiuderlo solo l'utente", "scelte": []}
    inizio = time.time()
    fine, guarda = inizio + attesa, inizio + min(0.8, attesa / 2)
    while True:
        time.sleep(0.15)
        if not _c_e_ancora(b):
            return None
        adesso = time.time()
        if adesso >= guarda and not risposto:  # sta chiedendo qualcosa? Allora aspettare non serve
            guarda = adesso + 0.6
            if _ridotta(b["hwnd"]):  # una domanda fatta da un'icona non la vede nessuno
                _in_vista(b["hwnd"])
            if _domanda(b["hwnd"])[1]:
                if not senza_salvare:
                    break
                risposto = _premi_risposta(b["hwnd"])  # l'utente ha detto «senza salvare»
                fine = max(fine, adesso + 2.0)
        if adesso >= fine:
            break
    frase, scelte = _domanda(b["hwnd"])
    perche = (f"chiede «{frase}»" if frase else "chiede cosa fare") if scelte else "non si e' chiusa"
    return {"nome": _breve(b["nome"]), "perche": perche, "scelte": scelte, "hwnd": b["hwnd"]}


def _ricontrolla(cosa: str, senza_salvare: bool, attesa: float, tieni=()) -> list[dict]:
    """Chiuse tutte, si cerca da capo quello che ha chiesto l'utente: «chiuso» vuol dire che non si trova piu', non che e'
    sparita la prima finestra. Un'app dello Store ne lascia un'altra per un attimo (Calcolatrice, prova vera del
    22/12/2026); un programma puo' averne aperta una nuova: se dopo un secondo c'e' ancora, si chiude anche quella."""
    inizio, riprovato = time.time(), False
    while True:
        come, ancora = trova(cosa)
        ancora = [b for b in ancora if b["hwnd"] not in tieni]
        if come not in ("ok", "quale") or not ancora:
            return []
        passati = time.time() - inizio
        if passati > 1.0 and not riprovato and come == "ok":
            riprovato = True
            resta = [r for r in (_chiudi_uno(b, senza_salvare, attesa) for b in ancora[:MASSIMO]) if r]
            if resta:
                return resta
        elif passati > attesa:
            return [{"nome": _breve(b["nome"]), "perche": "si e' riaperta o non si e' chiusa", "scelte": []} for b in ancora[:3]]
        time.sleep(0.25)


def _aperte(massimo: int = 12) -> str:
    nomi = list(dict.fromkeys(_breve(f["titolo"], 70) for f in _finestre()))
    return ("; ".join(nomi[:massimo]) + (f" e altre {len(nomi) - massimo}" if len(nomi) > massimo else "")) or "nessuna"


_UN_AVVISO = re.compile(r"(?i)^(?:ok|avviso|messaggio|finestrella|riquadro|pop-?up|message|notice|alert)\b")


def _solo_un_ok(hwnd: int) -> str:
    """Un messaggio di Windows con un pulsante solo («Elenco esportato: 40 righe», OK): quello che dice. "" = non lo e'. Con due pulsanti e' una domanda, e la risposta non la sceglie Jack."""
    if mac.altrove() or not hwnd or _classe(hwnd) != "#32770":
        return ""
    import ctypes
    from ctypes import wintypes
    from . import finestra_file
    u, tasti, testi = ctypes.windll.user32, [], []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def uno(h, _l):
        if h and u.IsWindowVisible(h):
            (tasti if _classe(h) == "Button" else testi).append(" ".join(finestra_file._testo(h).split()))
        return True

    u.EnumChildWindows(hwnd, uno, 0)
    return " ".join(t for t in testi if t)[:200] if len(tasti) == 1 else ""


def _chiudi_avviso(nome: str, attesa: float) -> dict | None:
    """«Chiudi l'avviso», «OK»: e' il messaggio che sta davanti, non un programma. Prima Jack rispondeva «non era aperto», e il messaggio restava li' (24/12/2026)."""
    if not _UN_AVVISO.match(nome) or not (detto := _solo_un_ok(hwnd := 0 if mac.altrove() else _davanti())) or not _manda_chiudi(hwnd):
        return None
    fine = time.time() + attesa
    while _esiste(hwnd):
        if time.time() > fine:
            return None
        time.sleep(0.05)
    return {"esito": "chiuso", "avviso": True, "testo": f"CHIUSO e controllato: l'avviso che c'era davanti («{detto}»); adesso non c'e' piu'.",
            "chiuse": [{"nome": _breve(detto), "dove": "l'avviso"}], "restano": [], "dove": "l'avviso", "resta_jack": False}


def _racconta(chiuse: list[dict]) -> str:
    """«una scheda di Chrome», «3 schede di Chrome», «la sua app», «2 finestre di Chrome»."""
    conti: dict[str, int] = {}
    for b in chiuse:
        dove = b["dove"] or "la sua finestra"
        conti[dove] = conti.get(dove, 0) + 1
    pezzi = []
    for dove, n in conti.items():
        del_browser = dove in BROWSER.values()
        if n == 1:
            pezzi.append(f"una finestra di {dove}" if del_browser else dove)
        elif dove.startswith("una scheda di "):
            pezzi.append(f"{n} schede di {dove.removeprefix('una scheda di ')}")
        else:
            pezzi.append(f"{n} finestre" + (f" di {dove}" if del_browser else ""))
    return " e ".join(pezzi)


def chiudi(a: dict, attesa: float = ATTESA) -> dict:
    """{"cosa", "tranne", "senza_salvare"} -> {"esito", "testo", "chiuse", "restano"}. L'esito e' quello visto dopo: «chiuso» solo
    se non c'e' piu'. «testo» e' per Jack; il resto serve al server per la risposta e per la ricevuta."""
    cosa = " ".join(str(a.get("cosa") or "").split())
    nome = pulisci(cosa)
    if not nome:
        raise ps.ErroreSchermo("Dimmi cosa chiudere: il nome dell'app, del sito o della finestra.")
    vuoto = {"chiuse": [], "restano": []}
    tieni, mancano = _da_tenere([str(x) for x in a.get("tranne") or [] if str(x).strip()][:8])
    if mancano:
        return {**vuoto, "esito": "quale", "testo": (
            f"NON HO CHIUSO NIENTE: tra le finestre aperte non trovo {_tra_virgolette(mancano)}, quindi non so quale lasciare. Aperte adesso: {_aperte()}. Se e' una di "
            "queste richiamami con quel nome, se no chiedi all'utente.")}
    come, bersagli = trova(cosa)
    if come == "tutto":
        return _chiudi_tutte(a, tieni, attesa)
    if come in ("ok", "quale") and tieni:
        bersagli = [b for b in bersagli if b["hwnd"] not in tieni]
        come = "ok" if len(bersagli) == 1 else come if bersagli else "tenute"
        if come == "tenute":
            return {**vuoto, "esito": "non_aperto", "testo": f"NON CHIUSO: resta solo quello che l'utente vuole aperto ({_tra_virgolette([_breve(n) for n in tieni.values()])})."}
    if come == "jack":
        return {**vuoto, "esito": "jack", "testo": (
            "NON CHIUSO: li' dentro c'e' la chat di Jack, che da qui non si chiude (l'utente la sta usando). Diglielo in una riga.")}
    if come == "niente" and (chiuso := _chiudi_avviso(nome, attesa)):
        return chiuso
    if come == "niente":
        return {**vuoto, "esito": "non_aperto", "testo": (
            f"NON ERA APERTO: ho guardato le finestre e le schede del browser e «{nome}» non c'e', quindi non c'era niente da "
            f"chiudere. Di' che non era aperto (non dire che l'hai chiuso). Aperte adesso: {_aperte()}.")}
    if come == "non_so":
        return {**vuoto, "esito": "non_so", "testo": (
            f"NON CHIUSO: «{nome}» non lo vedo tra le finestre, ma le schede dietro le altre qui non le posso leggere: puo' "
            f"essere in una di quelle. Se serve portalo davanti con pc_apri e richiama pc_chiudi. Aperte adesso: {_aperte()}.")}
    if come == "quale":
        quali = [_breve(b["nome"]) for b in bersagli[:8]]
        return {**vuoto, "esito": "quale", "quali": quali, "testo": (
            f"NON CHIUSO: con «{nome}» nel nome ce n'e' piu' d'una: " + "; ".join(f"«{q}»" for q in quali)
            + ". Chiedi all'utente quale, coi loro nomi.")}
    senza_salvare = bool(a.get("senza_salvare"))
    chiuse, restano = [], []
    for b in bersagli[:MASSIMO]:
        resta = _chiudi_uno(b, senza_salvare, attesa)
        (restano if resta else chiuse).append(resta or b)
    if not restano and nome not in _DAVANTI:
        restano = _ricontrolla(cosa, senza_salvare, attesa, tieni)
    resta_jack = bool(bersagli[0].get("resta_jack"))
    dove = _racconta(chiuse)
    fatte = [{"nome": _breve(b["nome"]), "dove": b["dove"]} for b in chiuse]
    if restano:
        r = restano[0]
        if r.get("scelte"):  # la domanda si porta davanti: l'utente (o Jack, quando glielo dice) risponde li'
            _in_vista(r["hwnd"])
        testo = (f"NON CHIUSO: «{r['nome']}» e' ANCORA APERTO: {r['perche']}"
                 + (f" (pulsanti: {', '.join(r['scelte'])}). Chiedi all'utente cosa vuole fare, poi clicca quel pulsante: non "
                    "scegliere tu" if r.get("scelte") else "") + "."
                 + (f" Il resto e' chiuso: {dove}." if chiuse else "") + " NON dire che l'hai chiuso.")
        return {"esito": "aperto", "testo": testo, "chiuse": fatte, "dove": dove, "resta_jack": resta_jack,
                "restano": [{k: v for k, v in x.items() if k != "hwnd"} for x in restano]}
    return {"esito": "chiuso", "testo": f"CHIUSO e controllato: {dove}; adesso non c'e' piu'."
            + (" (Una finestra del browser l'ho lasciata aperta: dentro c'e' la chat di Jack.)" if resta_jack else ""),
            "chiuse": fatte, "restano": [], "dove": dove, "resta_jack": resta_jack}
