"""Dove sta un'app sul PC dell'utente, e la strada piu' corta per usarla: come farebbe una persona.

«Vai su WhatsApp»: se e' gia' aperto (una finestra, o una scheda di Chrome o di Edge) lo porta davanti; se no
apre l'app installata (anche quelle dello Store, che Windows per nome non trova) e, se li' l'accesso non c'e'
(codice QR, password), va sul sito nel profilo del browser dove l'utente lo usa davvero. Si ricorda la strada
che ha funzionato, per andarci dritto la volta dopo: sul PC, in %LOCALAPPDATA%\\Jack\\app_ricordate.json (solo
il servizio, il browser e la cartella del profilo).

Gira sul PC dell'utente dentro Jack: lo usa pc_schermo.apri. Le funzioni che parlano con Windows sono
separate, cosi' le prove le possono sostituire. Sul Mac le stesse funzioni passano da app/mac.py (le app sono
quelle delle cartelle Applicazioni, la «maniglia» di una finestra e' il suo numero).
"""
from __future__ import annotations

import functools
import json
import os
import re
import subprocess
import time
import unicodedata
from pathlib import Path
from urllib.parse import urlparse

from . import cornice, elementi, mano, parole_pc, programmi
from .strato import mac
from . import pc_schermo as ps

GIORNI_RICORDO = 7       # per una settimana non si riprova l'app che chiedeva l'accesso
ATTESA_APP = 10.0        # secondi per veder comparire la finestra di un'app
ATTESA_SITO = 12.0       # ... e quella del sito (WhatsApp Web ci mette un po' a caricare le chat)
_EPOCA_CHROME = 11644473600  # Chrome conta i microsecondi dal 1601


def _s(nome: str, app: tuple = (), web: str = "", siti: tuple = (), titolo: tuple = (), exe: tuple = (),
       accesso: bool = True) -> dict:
    return {"nome": nome, "app": app, "web": web, "siti": siti, "titolo": titolo or (nome.lower(),), "exe": exe,
            "accesso": accesso}


# I servizi che si usano sia da app sia da sito. «titolo» = come si chiama la scheda; «exe» = il programma.
SERVIZI = {
    "whatsapp": _s("WhatsApp", ("WhatsApp", "WhatsApp Beta"), "https://web.whatsapp.com/", ("web.whatsapp.com",),
                   exe=("whatsapp.exe", "whatsapp.root.exe")),
    "telegram": _s("Telegram", ("Telegram Desktop", "Telegram"), "https://web.telegram.org/", ("web.telegram.org",),
                   ("telegram", "telegram web"), exe=("telegram.exe",)),
    "gmail": _s("Gmail", (), "https://mail.google.com/", ("mail.google.com",)),
    "outlook": _s("Outlook", ("Outlook (new)", "Outlook (nuovo)", "Outlook"), "https://outlook.live.com/mail/",
                  ("outlook.live.com", "outlook.office.com", "outlook.office365.com"), exe=("olk.exe", "outlook.exe")),
    "youtube": _s("YouTube", (), "https://www.youtube.com/", ("www.youtube.com", "youtube.com"), accesso=False),
    "spotify": _s("Spotify", ("Spotify",), "https://open.spotify.com/", ("open.spotify.com",), exe=("spotify.exe",),
                  accesso=False),
    "instagram": _s("Instagram", ("Instagram",), "https://www.instagram.com/", ("www.instagram.com",)),
    "facebook": _s("Facebook", ("Facebook",), "https://www.facebook.com/", ("www.facebook.com",)),
    "messenger": _s("Messenger", ("Messenger",), "https://www.messenger.com/", ("www.messenger.com",)),
    "discord": _s("Discord", ("Discord",), "https://discord.com/app", ("discord.com",), exe=("discord.exe",)),
    "teams": _s("Microsoft Teams", ("Microsoft Teams", "Teams"), "https://teams.microsoft.com/",
                ("teams.microsoft.com", "teams.live.com"), ("microsoft teams", "teams"), exe=("ms-teams.exe", "teams.exe")),
    "netflix": _s("Netflix", ("Netflix",), "https://www.netflix.com/", ("www.netflix.com",)),
    "chatgpt": _s("ChatGPT", ("ChatGPT",), "https://chatgpt.com/", ("chatgpt.com",), accesso=False),
    "x": _s("X", (), "https://x.com/", ("x.com", "twitter.com"), ("x", "twitter")),
    "linkedin": _s("LinkedIn", (), "https://www.linkedin.com/", ("www.linkedin.com",)),
    "drive": _s("Google Drive", (), "https://drive.google.com/", ("drive.google.com",), ("google drive",)),
    "tiktok": _s("TikTok", ("TikTok",), "https://www.tiktok.com/", ("www.tiktok.com",)),
}
ALIAS = {"whatsapp web": "whatsapp", "whatsapp desktop": "whatsapp", "telegram web": "telegram",
         "google mail": "gmail", "posta di google": "gmail", "twitter": "x", "microsoft teams": "teams",
         "google drive": "drive", "outlook web": "outlook", "hotmail": "outlook", "chat gpt": "chatgpt"}
SOLO_SITO = {"whatsapp web", "telegram web", "outlook web"}
# «la mia mail» senza dire quale: quella che l'utente usa davvero (aperta, ricordata, o la piu' usata nel browser).
POSTA = {"mail", "email", "e mail", "le mail", "le mie mail", "la mia mail", "la mail", "posta", "la posta",
         "posta elettronica", "casella di posta", "inbox"}
_ACCESSO = re.compile(
    r"(?i)scansiona|codice qr|qr code|scan (the |this )?qr|collega (un |il |questo )?dispositivo|link (a |with )?"
    r"(phone|device)|accedi con (il )?(numero|telefono)|log ?in with phone|usa \w+ sul (tuo )?computer|"
    r"use \w+ on your computer|scegli un account|choose an account|inserisci (la (tua )?)?password|"
    r"enter (your )?password|email o (numero di )?telefono|email or phone|accedi a (whatsapp|telegram|gmail|google|"
    r"outlook|microsoft|spotify|instagram|facebook|discord|teams|netflix)|sign in to|log in to|"
    r"escanea|código qr|scanne[rz]? (?:le |ce )?(?:code )?qr|code qr|qr-?code scannen|(?:leia|digitalize|escaneie) (?:o )?(?:código|qr)|vincula\w* (?:un )?dispositivo|(?:associer|connecter) un appareil|gerät (?:hinzufügen|verknüpfen|verbinden)|"
    r"conectar (?:um )?(?:aparelho|dispositivo)|elige una cuenta|(?:choisir|choisissez|sélectionne[rz]?) un compte|konto auswählen|escolh(?:a|er) uma conta|introduce (?:tu|la) contraseña|(?:entrez|saisissez) (?:votre |le )?mot de passe|"
    r"(?:passwort|kennwort) eingeben|(?:digite|insira) (?:a |sua |a sua )?(?:senha|palavra-passe)|inicia(?:r)? sesión (?:en|con)|se connecter (?:à|avec)|(?:anmelden|einloggen) bei|(?:iniciar sessão|fazer login) (?:no|na|em|com)")
_NON_PROGRAMMI = re.compile(r"(?i)disinstall|uninstall|leggimi|readme|\bguida\b|\bhelp\b|sito web|website|manuale")


def _piatto(testo: str) -> str:
    t = unicodedata.normalize("NFKD", str(testo or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9.:/ ]", " ", t).split())


# ------------------------------------------------------------------ quale servizio

def servizio(cosa: str) -> dict | None:
    """Se «cosa» e' un servizio noto (per nome o per indirizzo): cosa e', l'indirizzo, se si vuole proprio il
    sito e se e' la pagina principale (allora va bene anche una scheda gia' aperta)."""
    grezzo = " ".join(str(cosa or "").split())
    if ps.SITO.search(grezzo):
        url = grezzo if re.match(r"(?i)^https?://", grezzo) else "https://" + grezzo
        p = urlparse(url)
        host = (p.hostname or "").lower()
        for chiave, s in SERVIZI.items():
            if host.removeprefix("www.") in {x.removeprefix("www.") for x in s["siti"]}:
                casa = not p.query and p.path.rstrip("/") in ("", urlparse(s["web"]).path.rstrip("/"))
                return {"chiave": chiave, **s, "url": url, "sito": True, "casa": casa}
        return None
    c = re.sub(r"^(l ?app( di)?|app|il sito( di)?|sito( di)?|programma) ", "", _piatto(grezzo)).removesuffix(".exe")
    chiave = ALIAS.get(c, c)
    if chiave not in SERVIZI:
        return None
    s = SERVIZI[chiave]
    return {"chiave": chiave, **s, "url": s["web"], "sito": c in SOLO_SITO or not s["app"], "casa": True}


def _titolo_del(s: dict, titolo: str) -> bool:
    """La scheda (o la finestra del browser) e' quella del servizio? «WhatsApp», «(3) WhatsApp», «Posta - Gmail»
    si'; «come usare whatsapp - Cerca con Google» no."""
    t = re.sub(r"(?i)\s*[-–—]\s*(google chrome|chromium|microsoft\s*edge|(mozilla )?firefox|brave|opera|vivaldi)$", "", titolo.replace("​", "")).strip().lower()
    t = re.sub(r"^\(\d+\+?\)\s*", "", t)
    return any(re.search(rf"(^|[-–|/•:]\s*){re.escape(k)}(\s*[-–|/•:]|$)", t) for k in s["titolo"])


# ------------------------------------------------------------------ Windows (separato per le prove)

def _exe(hwnd: int) -> str:
    """Il programma di una finestra (es. chrome.exe): il titolo da solo puo' ingannare."""
    return os.path.basename(_percorso(hwnd)).lower()


def _percorso(hwnd: int) -> str:
    if os.name != "nt":
        return ""
    import ctypes
    from ctypes import wintypes
    pid = wintypes.DWORD()
    ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    k = ctypes.windll.kernel32
    h = k.OpenProcess(0x1000, False, pid.value)  # solo il nome: PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return ""
    try:
        buf, n = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
        return buf.value if k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)) else ""
    finally:
        k.CloseHandle(h)


SOLO_UTENTE = ("«{titolo}» gira come amministratore: Windows non lascia che un altro programma la tocchi, i clic e i tasti di Jack "
               "non arriverebbero. Non ho toccato niente: quella finestra puo' usarla solo l'utente. Dillo, senza riprovare.")


def _livello(processo: int, k, adv) -> int | None:
    """Quanto e' «alto» un programma per Windows (8192 normale, 12288 amministratore). -1 = Windows non lo dice a noi."""
    import ctypes
    from ctypes import wintypes
    gettone, serve = wintypes.HANDLE(), wintypes.DWORD()
    if not adv.OpenProcessToken(processo, 0x0008, ctypes.byref(gettone)):  # TOKEN_QUERY
        return -1 if ctypes.get_last_error() == 5 else None
    try:
        dati = ctypes.create_string_buffer(256)
        if not adv.GetTokenInformation(gettone, 25, dati, 256, ctypes.byref(serve)):  # TokenIntegrityLevel
            return None
        sid = ctypes.cast(dati, ctypes.POINTER(ctypes.c_void_p)).contents.value
        quanti = ctypes.cast(sid + 1, ctypes.POINTER(ctypes.c_ubyte)).contents.value
        return int(ctypes.cast(sid + 8 + 4 * (quanti - 1), ctypes.POINTER(wintypes.DWORD)).contents.value)
    finally:
        k.CloseHandle(gettone)


def da_amministratore(hwnd: int) -> bool:
    """La finestra e' di un programma con piu' permessi di Jack? Windows butta via in silenzio i clic e i tasti che le arrivano da
    qui (UIPI): senza saperlo, Jack diceva «cliccato» e non era successo niente. Nel dubbio False: si prova come prima."""
    if os.name != "nt" or not hwnd:
        return False
    import ctypes
    from ctypes import wintypes
    try:
        k, adv = ctypes.WinDLL("kernel32", use_last_error=True), ctypes.WinDLL("advapi32", use_last_error=True)
        k.OpenProcess.restype = k.GetCurrentProcess.restype = wintypes.HANDLE
        k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        adv.OpenProcessToken.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]
        adv.GetTokenInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
        pid = wintypes.DWORD()
        ctypes.windll.user32.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(pid))
        suo = k.OpenProcess(0x1000, False, pid.value) if pid.value else None
        if not suo:
            return False
        try:
            livello, mio = _livello(suo, k, adv), _livello(k.GetCurrentProcess(), k, adv)
        finally:
            k.CloseHandle(suo)
        return livello == -1 or bool(livello and mio and mio > 0 and livello > mio)
    except Exception:  # noqa: BLE001
        return False


def doppie(tutte: list[tuple[int, str]]) -> set[int]:
    """Di queste finestre (quale, titolo), le finestrelle senza cornice che hanno lo stesso titolo della finestra vera del loro programma: il suggerimento di un'icona nei programmi in
    Python, l'ombra di certi menu. Non sono finestre da nominare o da mettere davanti (25/12/2026: davanti ci andava il suggerimento, e il programma non ascoltava piu')."""
    if mac.altrove() or os.name != "nt" or len({t for _h, t in tutte}) == len(tutte):
        return set()
    import ctypes
    from ctypes import wintypes
    u, fuori = ctypes.windll.user32, set()

    def com_e(h: int) -> tuple[int, bool, int]:
        di, r = wintypes.DWORD(), wintypes.RECT()
        u.GetWindowThreadProcessId(wintypes.HWND(h), ctypes.byref(di))
        u.GetWindowRect(wintypes.HWND(h), ctypes.byref(r))
        return di.value, u.GetWindowLongW(wintypes.HWND(h), -16) & 0xC00000 == 0xC00000, max(0, r.right - r.left) * max(0, r.bottom - r.top)
    for titolo in {t for i, (_h, t) in enumerate(tutte) if any(t == q for _g, q in tutte[:i])}:
        sue = [(h, *com_e(h)) for h, t in tutte if t == titolo]
        fuori |= {h for h, di, cornice, grande in sue if not cornice and any(g != h and altro == di and (c or q > 3 * grande) for g, altro, c, q in sue)}
    return fuori


def nascoste(quali: list[int]) -> set[int]:
    """Di queste finestre, quelle che Windows dichiara visibili e tiene nascoste: «Esperienza input di Windows», i Widget, un'app dello Store chiusa e tenuta pronta. Jack le diceva aperte, e provava a
    usarle (26/12/2026). Quelle nascoste perche' stanno su un'altra scrivania virtuale ci sono davvero, e restano."""
    if mac.altrove() or os.name != "nt":
        return set()
    import ctypes
    from ctypes import wintypes
    fuori = set()
    for h in quali:
        com_e, classe = wintypes.DWORD(), ctypes.create_unicode_buffer(200)
        try:
            ctypes.windll.dwmapi.DwmGetWindowAttribute(wintypes.HWND(h), 14, ctypes.byref(com_e), 4)
        except OSError:
            return set()
        if com_e.value:
            ctypes.windll.user32.GetClassNameW(wintypes.HWND(h), classe, 200)
            if classe.value == "Windows.UI.Core.CoreWindow" or not _su_un_altra_scrivania(h):
                fuori.add(h)
    return fuori


@functools.cache
def _scrivanie():
    from ctypes import POINTER, wintypes
    from comtypes import COMMETHOD, GUID, HRESULT, IUnknown

    class Scrivanie(IUnknown):
        _iid_ = GUID("{a5cd92ff-29be-454c-8d04-d82879fb3f1b}")
        _methods_ = [COMMETHOD([], HRESULT, "IsWindowOnCurrentVirtualDesktop", (["in"], wintypes.HWND, "finestra"), (["out"], POINTER(wintypes.BOOL), "qui"))]
    return GUID("{aa509086-5ca9-4c25-8f95-589d3c07b48a}"), Scrivanie


def _su_un_altra_scrivania(hwnd: int) -> bool:
    """Nel dubbio si': una finestra in piu' nell'elenco e' meglio di una vera che manca."""
    try:
        import comtypes
        chi, come = _scrivanie()
        comtypes.CoInitialize()
        return not comtypes.CoCreateInstance(chi, interface=come).IsWindowOnCurrentVirtualDesktop(hwnd)
    except Exception:  # noqa: BLE001
        return True


def finestre(ridotte: bool = False) -> list[dict]:
    """Le finestre aperte: maniglia, titolo e programma (sul Mac: numero, titolo o app, nome dell'app). «ridotte»: anche quelle ridotte
    a icona (su Windows ci sono sempre) e quelle su un'altra scrivania («altrove»)."""
    if mac.altrove():
        try:
            return [{"hwnd": w["numero"], "titolo": w["titolo"] or w["app"], "exe": w["app"].lower(),
                     **{k: True for k in ("ridotta", "altrove") if ridotte and w.get(k)}} for w in (mac.finestre(ridotte=True) if ridotte else mac.finestre())]
        except Exception:  # noqa: BLE001
            return []
    try:
        import pygetwindow
        tutte = [w for w in pygetwindow.getAllWindows() if w.title and w.title.strip() and w.visible
                 and not parole_pc.FINESTRA_FINTA.match(w.title.strip())]
    except Exception:  # noqa: BLE001
        return []
    in_piu = doppie([(int(w._hWnd), w.title.strip()) for w in tutte]) | nascoste([int(w._hWnd) for w in tutte])
    return [{"hwnd": int(w._hWnd), "titolo": w.title.strip(), "exe": _exe(int(w._hWnd))} for w in tutte if int(w._hWnd) not in in_piu]


def schede(hwnd: int) -> list[dict]:
    return elementi.schede(hwnd)


def davanti(hwnd: int) -> bool:
    return ps._metti_davanti(hwnd)


def leggi(pronto: float) -> dict:
    return elementi._leggi_dati(pronto)


def clicca(x: int, y: int) -> None:
    pg = ps._pg()
    mano.prima_di_agire()
    mano.muovi(x, y, 0.3)
    pg.click(x, y)
    mano.mio()
    time.sleep(0.3)


CON_QUALE = "openwith.exe"   # «Scegli un'app per aprire questo file .xlsx»: il programma si chiama cosi' in tutte le lingue
ATTESA_LANCIO = 8.0          # secondi: dopo, o Windows sta facendo una domanda o e' lento, e la finestra l'aspetta chi ha chiamato


# La stessa domanda, riconosciuta da quello che c'e' scritto: serve se un giorno il programma si chiamera' in un altro modo.
CHIEDE_CON_QUALE = re.compile(r"(?i)\b(?:(?:select|pick|choose) an app to open|how do you want to open|(?:seleziona|scegli|selezionare) un['’ ]\s?app(?:licazione)? per aprire|(?:come|con (?:quale|che)) (?:app )?(?:vuoi|si vuole|desideri) aprire|"
                              r"w[äa]hlen sie eine app|wie soll(?:en)? (?:diese|die) datei|(?:s[ée]lectionne[rz]|choisi(?:r|ssez)) une application pour ouvrir|comment voulez-vous ouvrir|(?:selecciona|elige|seleccione|elija) una (?:aplicaci[óo]n|app) para abrir|"
                              r"c[óo]mo (?:quieres|desea) abrir|(?:selecione|selecionar|escolha|escolher) uma? (?:aplica(?:ção|tivo)|app)\w* para abrir|como (?:pretende|deseja|quer) abrir)")


def _tutte_le_finestre() -> list[int]:
    """Anche quelle che EnumWindows non elenca: su Windows 11 la domanda «Select an app to open this .xlsx file» sta in una fascia sopra a tutte, e Jack diceva «Aperto» con lei davanti (26/12/2026, su un Windows vero)."""
    import ctypes
    from ctypes import wintypes
    u, fuori = ctypes.WinDLL("user32"), []   # una copia nostra: i tipi scritti qui non cambiano quelli degli altri

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def una(h, _l):
        fuori.append(int(h or 0))
        return True

    u.EnumWindows(una, 0)
    u.FindWindowExW.argtypes, u.FindWindowExW.restype = [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR], wintypes.HWND
    u.GetForegroundWindow.restype = wintypes.HWND
    h, viste = None, set()
    for _ in range(3000):
        h = u.FindWindowExW(None, h, None, None)
        if not h or h in viste:
            break
        viste.add(h)
        fuori.append(int(h))
    return [x for x in dict.fromkeys([*fuori, int(u.GetForegroundWindow() or 0)]) if x]


def con_quale() -> set[int]:
    """Le domande «Con quale app vuoi aprirlo?» che Windows tiene aperte adesso: anche dietro alle altre finestre, anche senza titolo."""
    if os.name != "nt" or mac.altrove():
        return set()
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    return {h for h in _tutte_le_finestre() if u.IsWindowVisible(wintypes.HWND(h)) and _exe(h) == CON_QUALE}


def lancia(cosa: str) -> None:
    """Fa aprire qualcosa a Windows senza restarci appesi. Se nessun programma apre quel tipo di file, su certi Windows la chiamata torna solo quando qualcuno risponde alla domanda «con quale app?»: Jack restava li' undici
    minuti col mouse in mano, e ogni altro gesto aspettava lui (26/12/2026)."""
    import contextvars
    import threading
    c_erano, esito = con_quale(), {}

    def fai():
        try:
            os.startfile(cosa)  # noqa: S606
        except Exception as exc:  # noqa: BLE001 - lo rialza chi ha chiamato
            esito["errore"] = exc

    filo = threading.Thread(target=contextvars.copy_context().run, args=(fai,), daemon=True)
    filo.start()
    fine = time.monotonic() + ATTESA_LANCIO
    filo.join(0.3)
    while filo.is_alive() and time.monotonic() < fine and not con_quale() - c_erano:
        filo.join(0.2)
    if exc := esito.get("errore"):
        raise exc


def chiudi_con_quale(c_erano: set[int]) -> bool:
    """Windows non sa con che cosa aprirlo, e lo chiede? Installare o scegliere un'app non tocca a Jack: la domanda si chiude, e il file si legge in un altro modo. Quelle che c'erano gia' restano li'."""
    if not (nuove := con_quale() - c_erano):
        return False
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    mano.mio()
    for h in nuove:
        u.PostMessageW(wintypes.HWND(h), 0x0010, 0, 0)   # WM_CLOSE
    fine = time.monotonic() + 2.0
    while time.monotonic() < fine and con_quale() & nuove:
        time.sleep(0.05)
    if not c_erano and (restano := con_quale() & nuove):   # non si chiude con le buone: il programma della domanda non fa altro, e finche' e' li' la chiamata non torna
        k = ctypes.windll.kernel32
        for h in restano:
            pid = wintypes.DWORD()
            u.GetWindowThreadProcessId(wintypes.HWND(h), ctypes.byref(pid))
            if p := k.OpenProcess(0x0001, False, pid.value):   # PROCESS_TERMINATE
                k.TerminateProcess(p, 0)
                k.CloseHandle(p)
    return True


def avvia(cosa: str, argomenti: list[str] | None = None) -> None:
    """Apre un programma: con «argomenti» = quell'eseguibile con quegli argomenti; se no come da Start."""
    mano.mio()
    if mac.altrove():  # sul Mac: open (con gli argomenti: open -na App --args ...)
        if argomenti is not None:
            mac.lancia(cosa, argomenti)
        else:
            mac.apri(cosa)
        return
    if argomenti is not None:
        subprocess.Popen([cosa, *argomenti], close_fds=True)  # noqa: S603 - il browser dell'utente
    else:
        lancia(cosa)


_APPS: dict = {"t": 0.0, "v": []}


def _dal_menu_start() -> list[dict]:
    """Le stesse app che elenca PowerShell (Get-StartApps), chieste a Windows direttamente: un terzo di secondo invece di uno, e su un PC lento PowerShell la prima volta ce ne metteva
    quasi venti (24/12/2026). [] = non si puo': si passa da PowerShell."""
    try:
        import comtypes
        import comtypes.client
        comtypes.CoInitialize()
    except Exception:  # noqa: BLE001 - manca la libreria, o il thread e' gia' impegnato in un altro modo
        return []

    def leggi() -> list[dict]:   # gli oggetti di Windows si lasciano andare qui dentro, prima di chiudere
        voci = comtypes.client.CreateObject("Shell.Application", dynamic=True).NameSpace("shell:AppsFolder").Items()
        coppie = [(str(x.Name or "").strip(), str(x.Path or "")) for x in (voci.Item(i) for i in range(voci.Count))]
        return [{"nome": n, "id": i} for n, i in coppie if n and i]
    try:
        return leggi()
    except Exception:  # noqa: BLE001
        return []
    finally:
        comtypes.CoUninitialize()


def app_installate(forza: bool = False) -> list[dict]:
    """Le app del menu Start (anche quelle dello Store): nome e AppID per aprirle. Si ricordano 10 minuti."""
    if not forza and _APPS["v"] and time.time() - _APPS["t"] < 600:
        return _APPS["v"]
    if mac.altrove():  # le .app delle cartelle Applicazioni (id = il percorso)
        _APPS.update(t=time.time(), v=mac.app_installate())
        return _APPS["v"]
    if os.name != "nt":
        return []
    if sue := _dal_menu_start():
        _APPS.update(t=time.time(), v=sue)
        return _APPS["v"]
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command",
             "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-StartApps | Select-Object Name,AppID | "
             "ConvertTo-Json -Compress"],
            capture_output=True, timeout=25, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        dati = json.loads(r.stdout.decode("utf-8", "replace") or "[]")
    except (OSError, ValueError, subprocess.SubprocessError):
        return _APPS["v"]
    dati = [dati] if isinstance(dati, dict) else dati
    _APPS.update(t=time.time(), v=[{"nome": str(d.get("Name") or "").strip(), "id": str(d.get("AppID") or "")}
                                   for d in dati if isinstance(d, dict) and d.get("Name") and d.get("AppID")])
    return _APPS["v"]


def prepara() -> None:
    """All'inizio di una richiesta: l'elenco delle app si prepara in sottofondo (la prima volta ci mette un secondo)."""
    if not _APPS["v"] or time.time() - _APPS["t"] > 600:
        import threading
        threading.Thread(target=app_installate, daemon=True).start()


def browser_predefinito() -> str:
    if mac.altrove():
        return mac.browser_predefinito()
    if os.name != "nt":
        return ""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\Shell\Associations\UrlAssociations"
                                                      r"\https\UserChoice") as k:
            progid = str(winreg.QueryValueEx(k, "ProgId")[0]).lower()
    except OSError:
        return ""
    return "chrome" if progid.startswith("chromehtml") else "edge" if progid.startswith("msedgehtm") else ps.quale_browser(progid) or "altro"


# ------------------------------------------------------------------ app installate

def trova_app(cercato, esatta: bool = False):
    """L'app del menu Start con quel nome (dict), piu' d'una se non si capisce quale (list), o None."""
    nomi = (cercato,) if isinstance(cercato, str) else tuple(cercato)
    apps = [a for a in app_installate() if not _NON_PROGRAMMI.search(a["nome"])]
    for nome in nomi:  # per i servizi l'ordine conta: «WhatsApp» prima di «WhatsApp Beta»
        uguali = [a for a in apps if _piatto(a["nome"]) == _piatto(nome)]
        if uguali:
            return uguali[0]
    if esatta:
        return None
    # «Calcolatrice» su un Windows in inglese: nel menu Start c'e' «Calculator», ma l'identita' che le da' Windows e' la stessa ovunque.
    gen = programmi.genere(nomi[0])
    if gen and (sue := [a for a in apps if programmi.e_lei(gen, a["id"])]):
        return sue[0]
    c = _piatto(nomi[0])
    if len(c) < 3:
        return None
    for prova in (lambda n: n.startswith(c), lambda n: all(p in n.split() for p in c.split())):
        simili = [a for a in apps if prova(_piatto(a["nome"]))]
        if len(simili) == 1:
            return simili[0]
        if simili:
            return simili[:8]
    return None


def apri_app(app: dict) -> None:
    avvia(app["id"] if mac.altrove() else "shell:AppsFolder\\" + app["id"])


def installati(massimo: int = 2200) -> str:
    """I programmi che questo computer ha, da far leggere a Jack quando un nome non si trova: spesso c'e' con un altro nome, o in un'altra lingua."""
    nomi = sorted({a["nome"] for a in app_installate() if not _NON_PROGRAMMI.search(a["nome"])}, key=str.casefold)
    fuori, lungo = [], 0
    for n in nomi:
        lungo += len(n) + 2
        if lungo > massimo:
            fuori.append(f"e altri {len(nomi) - len(fuori)}")
            break
        fuori.append(n)
    return ", ".join(fuori)


def gia_aperta(nome: str) -> dict | None:
    """La finestra gia' aperta che si chiama cosi' («gestionale» = «Gestionale Verdolini - Clienti»). None se non c'e' o se non si capisce quale. Le schede
    dei browser no: il titolo di una pagina puo' dire qualunque cosa."""
    cerca = _piatto(nome).removesuffix(".exe").split()
    if not cerca or len("".join(cerca)) < 3:
        return None
    sue = [f for f in finestre() if not _browser_di(f) and (all(p in _piatto(f["titolo"]).split() for p in cerca)
                                                           or _piatto(f["exe"]).removesuffix(".exe") == "".join(cerca))]
    return sue[0] if len({f["exe"] for f in sue}) == 1 else None


def suoi(nomi, attesa: float = 2.0) -> list[str]:
    """Quali di quei nomi sono un programma di questo computer: una finestra gia' aperta (non la scheda di un browser), o uno installato che si chiama proprio cosi'.
    Con la minuscola («sul registro») solo una finestra aperta: tra i programmi installati una parola comune vuol dire qualunque cosa."""
    nomi = [str(n) for n in nomi or [] if isinstance(n, str) and n.strip()][:4]
    if trovati := [n for n in nomi if gia_aperta(n)]:
        return trovati
    propri = [n for n in nomi if n[:1].isupper() and len(_piatto(n)) > 3]
    if propri:
        prepara()
        fine = time.monotonic() + attesa
        while not _APPS["v"] and time.monotonic() < fine:
            time.sleep(0.05)
    return [n for n in propri if _APPS["v"] and trova_app(n, esatta=True)]


# ------------------------------------------------------------------ profili del browser

def _ultimo_uso(cartella: Path, siti) -> float:
    """Quando quel profilo ha usato il sito l'ultima volta (microsecondi alla Chrome), dalle sue preferenze
    («quanto usi un sito», che Chrome tiene per ogni profilo) e dai dati che il sito ci ha salvato."""
    migliore = 0.0
    try:
        prefs = json.loads((cartella / "Preferences").read_text(encoding="utf-8"))
        uso = prefs.get("profile", {}).get("content_settings", {}).get("exceptions", {}).get("site_engagement") or {}
        for chiave, v in uso.items():
            if (urlparse(chiave.split(",")[0]).hostname or "") in siti and isinstance(v, dict):
                quando = (v.get("setting") or {}).get("lastEngagementTime") or v.get("last_modified") or 0
                migliore = max(migliore, float(quando))
    except (OSError, ValueError, AttributeError, TypeError):
        pass
    for host in siti:
        for nome in (f"https_{host}_0.indexeddb.leveldb", f"https_{host}_0.indexeddb.blob"):
            try:
                migliore = max(migliore, (os.path.getmtime(cartella / "IndexedDB" / nome) + _EPOCA_CHROME) * 1e6)
            except OSError:
                pass
    return migliore


def profili_col_sito(browser: str, siti) -> list[dict]:
    """I profili dove l'utente ha usato quel sito, dal piu' recente."""
    cartella = ps._cartella_browser(browser) if browser in ps._BROWSER else None
    if not cartella:
        return []
    usati = [{**p, "quando": q} for p in ps.profili(browser) if (q := _ultimo_uso(cartella / p["cartella"], siti))]
    return sorted(usati, key=lambda p: -p["quando"])


def _nome_profilo(p: dict) -> str:
    return p.get("nome") or p.get("cartella") or "predefinito"


# ------------------------------------------------------------------ ricordi (sul PC)

def _file_ricordi() -> Path:
    from .pc_strumenti import cartella_dati
    return cartella_dati() / "app_ricordate.json"


def _ricordi() -> dict:
    try:
        dati = json.loads(_file_ricordi().read_text(encoding="utf-8"))
        return dati if isinstance(dati, dict) else {}
    except (OSError, ValueError):
        return {}


def ricordo(chiave: str) -> dict:
    voce = _ricordi().get(chiave)
    return voce if isinstance(voce, dict) else {}


def ricorda(chiave: str, /, **dati) -> None:   # «/»: anche la posta si ricorda una «chiave», e senza cadeva sempre: «apri la posta» rispondeva «Problema con lo schermo» (26/12/2026)
    tutti = _ricordi()
    tutti[chiave] = {**(tutti.get(chiave) if isinstance(tutti.get(chiave), dict) else {}), **dati, "quando": time.time()}
    try:
        f = _file_ricordi()
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(tutti, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


# ------------------------------------------------------------------ come ci si arriva

def chiede_accesso(dati: dict) -> str:
    """La frase che dice che qui l'accesso non c'e' (codice QR, password, scegli un account), o "".
    Se si vede un elenco (chat, mail) l'accesso c'e': un messaggio che parla di QR non inganna."""
    el = dati.get("elementi") or []
    if sum(1 for e in el if e["t"] in ("ListItem", "DataItem", "TreeItem")) >= 4:
        return ""
    for e in el:
        if len(e["n"]) <= 160 and _ACCESSO.search(e["n"]):
            return " ".join(e["n"].split())[:100]
    return ""


def _aspetta(prova, secondi: float):
    fine = time.time() + secondi
    while True:
        trovato = prova()
        if trovato or time.time() >= fine:
            return trovato
        time.sleep(0.3)


# Il programma di una finestra (su Windows il suo .exe, sul Mac e su Linux il nome dell'app) -> che browser e'.
_PROGRAMMA_BROWSER = {"chrome.exe": "chrome", "msedge.exe": "edge", "google chrome": "chrome", "chromium": "chrome", "microsoft edge": "edge",
                      **{x + coda: x for x in ("firefox", "brave", "opera", "vivaldi", "safari") for coda in ("", ".exe")}, "brave browser": "brave"}


def _browser_di(f: dict) -> str:
    b = _PROGRAMMA_BROWSER.get(f["exe"])
    if b:
        return b
    t = f["titolo"].replace("​", "").lower()
    return "chrome" if t.endswith("google chrome") else "edge" if re.search(r"microsoft\s*edge$", t) else "firefox" if t.endswith("mozilla firefox") else ""


def _e_app(f: dict, s: dict) -> bool:
    return not _browser_di(f) and (f["exe"] in s["exe"] or f["titolo"].lower() == s["nome"].lower()
                                   or (mac.altrove() and f["exe"] in {a.lower() for a in s["app"]}))  # sul Mac: l'app


def quella_davanti() -> dict | None:
    """La finestra davanti adesso, come la danno finestre()."""
    from . import posto
    tutte = finestre()
    if mac.altrove():
        return tutte[0] if tutte else None
    sua = posto._davanti()
    return next((f for f in tutte if f["hwnd"] == sua), None)


def aspetta_browser(quale: str, prima: str, secondi: float = 12.0) -> bool:
    """Un sito appena aperto: aspetta che davanti ci sia quel browser, con una pagina nuova. Se si e' aperto dietro lo porta davanti.
    False = la sua finestra non c'e'."""
    inizio, portata = time.time(), False
    while True:
        f, passati = quella_davanti(), time.time() - inizio
        if f and _browser_di(f) == quale:
            if passati > 3 or f["titolo"] != prima and not prima.startswith(f["titolo"] + " — "):
                return True
        elif passati > 2.5 and not portata:
            dietro = next((x for x in finestre() if _browser_di(x) == quale), None)
            if dietro:
                portata = True
                davanti(dietro["hwnd"])
        if passati > secondi or cornice.fermato():
            return bool(f and _browser_di(f) == quale)
        time.sleep(0.2)


def cerca_aperto(s: dict, browser: str = "", solo_sito: bool = False) -> list[dict]:
    """Dove il servizio e' gia' aperto: la sua app, una finestra del browser che lo mostra, o una scheda
    dietro le altre. Prima l'app (se va bene anche quella), poi le schede davanti, poi quelle dietro."""
    tutte = finestre()
    trovati = []
    if not solo_sito:
        trovati += [{"tipo": "app", "f": f, "dove": "nella sua app"} for f in tutte if _e_app(f, s)]
    browser_aperti = [f for f in tutte if _browser_di(f) and (not browser or _browser_di(f) == browser)]
    for f in browser_aperti:
        if _titolo_del(s, f["titolo"]):
            trovati.append({"tipo": "sito", "f": f, "dove": f"in {_browser_di(f).title()}"})
    for f in browser_aperti:
        if any(t["f"] is f for t in trovati):
            continue
        for scheda in schede(f["hwnd"]):
            if _titolo_del(s, scheda["n"]):
                trovati.append({"tipo": "sito", "f": f, "scheda": scheda, "dove": f"in una scheda di {_browser_di(f).title()}"})
                break
    return trovati


def _usa_aperto(trovato: dict) -> dict:
    davanti(trovato["f"]["hwnd"])
    if trovato.get("scheda"):
        # Riletta adesso che e' davanti: se il browser era ridotto a icona, prima la scheda non aveva una posizione vera.
        nome = trovato["scheda"]["n"]
        scheda = next((x for x in schede(trovato["f"]["hwnd"]) if x["n"] == nome), trovato["scheda"])
        clicca(scheda["x"], scheda["y"])
    return leggi(6.0)


def _passo(frase: str) -> float:
    return cornice.passo(frase)


def _fine(racconto: list[str], dati: dict | None) -> str:
    testo = "\n".join(r for r in racconto if r)
    if dati is None:
        return testo + "\nControlla con pc_elementi."
    try:
        return testo + "\n\n" + elementi.formatta(dati, dopo=True)
    except Exception:  # noqa: BLE001
        return testo + "\nControlla con pc_elementi (o pc_guarda_schermo se la finestra non si lascia leggere)."


def _prova_app(s: dict) -> tuple[str, dict | None, str]:
    """Apre l'app installata e guarda se ha l'accesso: ("ok"|"accesso"|"lenta"|"manca", dati, nome dell'app)."""
    app = trova_app(s["app"], esatta=True)
    if not isinstance(app, dict):
        return "manca", None, ""
    segno = _passo(f"Apro l'app {app['nome']}")
    apri_app(app)
    f = _aspetta(lambda: next((x for x in finestre() if _e_app(x, s)), None), ATTESA_APP)
    if not f:
        cornice.esito(segno, 2)
        return "lenta", None, app["nome"]
    davanti(f["hwnd"])
    dati = leggi(8.0)
    accesso = chiede_accesso(dati) if s["accesso"] else ""
    cornice.esito(segno, 2 if accesso else 1)
    return ("accesso" if accesso else "ok"), dati, app["nome"]


def sito_senza_accesso(ricordato: dict) -> dict:
    """{"chrome|Profile 1": quando}: i profili dove di recente il sito chiedeva l'accesso."""
    v = ricordato.get("sito_senza_accesso")
    limite = time.time() - GIORNI_RICORDO * 86400
    return {k: t for k, t in v.items() if isinstance(t, (int, float)) and t > limite} if isinstance(v, dict) else {}


def ordina_profili(browser: str, tutte: list[str], usate: list[str], ricordato: dict) -> list[str]:
    """Le cartelle dei profili da provare, in ordine: quella dove il sito ha funzionato l'ultima volta, poi quelle
    dove l'utente lo usa (dalla piu' recente); in fondo quelle che di recente chiedevano l'accesso."""
    no = {k.split("|", 1)[1] for k in sito_senza_accesso(ricordato) if k.startswith(browser + "|")}
    buono = ricordato.get("profilo") if ricordato.get("modo") == "sito" and ricordato.get("browser") == browser else None
    ordine = ([buono] if buono in tutte and buono not in no else []) + [c for c in usate if c not in no]
    return list(dict.fromkeys(ordine + [c for c in usate if c in no]))


def _profilo_per(browser: str, s: dict, voluto: str, ricordato: dict) -> tuple[str, str, list[str]]:
    """La cartella del profilo da usare, il perche' in parole (lo legge Jack) e gli altri profili dove l'utente usa
    il sito (da provare se nel primo manca l'accesso)."""
    if browser not in ps._BROWSER:
        return "", "", []
    if voluto:
        p = ps._trova_profilo(browser, voluto)
        return p["cartella"], f"col profilo «{_nome_profilo(p)}» che hai chiesto", []
    elenco = ps.profili(browser)
    if len(elenco) <= 1:
        return (elenco[0]["cartella"] if elenco else ""), "", []
    per_cartella = {p["cartella"]: p for p in elenco}
    usati = [p["cartella"] for p in profili_col_sito(browser, s["siti"])]
    ordine = ordina_profili(browser, list(per_cartella), usati, ricordato)
    if ordine:
        primo = per_cartella[ordine[0]]
        no = {k.split("|", 1)[1] for k in sito_senza_accesso(ricordato) if k.startswith(browser + "|")}
        if ordine[0] == ricordato.get("profilo") and ricordato.get("modo") == "sito":
            perche = f"col profilo «{_nome_profilo(primo)}»: li' {s['nome']} ha funzionato l'ultima volta"
        elif no and ordine[0] not in no:
            perche = (f"col profilo «{_nome_profilo(primo)}» (in «{', '.join(_nome_profilo(per_cartella[c]) for c in no if c in per_cartella)}» "
                      f"l'ultima volta chiedeva l'accesso)")
        else:
            perche = f"col profilo «{_nome_profilo(primo)}»: e' quello dove usi {s['nome']}"
        return ordine[0], perche, [c for c in ordine[1:] if c in usati and c not in no]
    nomi = ", ".join(_nome_profilo(p) for p in elenco)
    return "", f"nel profilo che {browser.title()} usa di solito (profili: {nomi})", []


def _apri_sito(s: dict, browser: str, cartella_profilo: str) -> None:
    exe = ps._eseguibile_browser(browser) if browser and browser != "altro" else ""
    if exe and mac.altrove() and not cartella_profilo:  # Safari e Firefox gia' aperti prendono l'indirizzo solo cosi'
        mano.mio()
        mac.apri(s["url"], exe)
    elif exe:
        avvia(exe, ([f"--profile-directory={cartella_profilo}"] if cartella_profilo else []) + [s["url"]])
    else:
        avvia(s["url"])


def _finestra_del_sito(s: dict, browser: str) -> dict | None:
    for f in finestre():
        if _browser_di(f) and (not browser or _browser_di(f) == browser) \
                and _titolo_del(s, f["titolo"]):
            return f
    return None


def quale_posta(browser: str = "") -> str:
    """Gmail o Outlook: quello gia' aperto, se no quello che ha funzionato l'ultima volta, se no quello usato piu' di
    recente nel browser; nel dubbio Gmail."""
    candidati = [servizio(k) for k in ("gmail", "outlook")]
    for s in candidati:
        if cerca_aperto(s, browser):
            return s["chiave"]
    ricordata = ricordo("posta").get("chiave")
    if ricordata in ("gmail", "outlook"):
        return ricordata
    b = browser or browser_predefinito()
    uso = {s["chiave"]: max((p["quando"] for p in profili_col_sito(b, s["siti"])), default=0.0) for s in candidati}
    return max(uso, key=uso.get) if any(uso.values()) else "gmail"


def vai(cosa: str, browser: str = "", profilo: str = "") -> str | None:
    """Porta l'utente sul servizio come farebbe lui e racconta come (con l'elenco di cosa c'e' adesso nella
    finestra). None = «cosa» non e' un servizio noto: si apre come un programma qualunque."""
    if _piatto(cosa) in POSTA:
        cosa = quale_posta(_piatto(browser))
        ricorda("posta", chiave=cosa)
    s = servizio(cosa)
    if not s:
        return None
    nome, chiave = s["nome"], s["chiave"]
    browser = ps.quale_browser(browser)
    ricordato = ricordo(chiave)
    racconto: list[str] = []
    provata_app = False

    # 1. E' gia' aperto? (con un profilo chiesto apposta no: quella scheda potrebbe essere di un altro account)
    if s["casa"] and not profilo:
        for t in cerca_aperto(s, browser, solo_sito=s["sito"] or bool(browser)):
            dati = _usa_aperto(t)
            accesso = chiede_accesso(dati) if s["accesso"] else ""
            if not accesso:
                ricorda(chiave, modo=t["tipo"], **({"browser": _browser_di(t["f"])} if t["tipo"] == "sito" else {}))
                return _fine(racconto + [f"{nome} era gia' aperto {t['dove']}: l'ho messo davanti."], dati)
            racconto.append(f"{nome} era aperto {t['dove']} ma senza accesso (dice: «{accesso}»).")
            provata_app = provata_app or t["tipo"] == "app"

    # 2. L'app installata (se l'utente non ha chiesto il sito, e se di recente non chiedeva l'accesso)
    senza_accesso = ricordato.get("app_senza_accesso", 0) > time.time() - GIORNI_RICORDO * 86400
    saltata = False
    if not (s["sito"] or browser or profilo or provata_app) and s["app"]:
        if senza_accesso and s["web"]:
            saltata = True
            quando = time.strftime("%d/%m", time.localtime(ricordato["app_senza_accesso"]))
            racconto.append(f"Ricordo che l'app {s['app'][0]} non aveva l'accesso (il {quando}): vado diretto sul sito.")
        else:
            esito, dati, nome_app = _prova_app(s)
            provata_app = esito != "manca"
            if esito == "ok":
                ricorda(chiave, modo="app", app_senza_accesso=0)
                return _fine(racconto + [f"Ho aperto l'app {nome_app}."], dati)
            if esito == "accesso":
                ricorda(chiave, app_senza_accesso=time.time())
                racconto.append(f"L'app {nome_app} e' installata ma non ha fatto l'accesso (dice: «{chiede_accesso(dati)}»)"
                                + (f", quindi vado su {nome} dal browser." if s["web"] else "."))
            elif esito == "lenta":
                racconto.append(f"L'app {nome_app} non si e' aperta in tempo.")
    if not s["web"]:
        return _fine(racconto + [f"Chiedi all'utente di fare l'accesso a {nome}."], None) if racconto else None

    # 3. Il sito, nel browser e nel profilo dove l'utente lo usa davvero
    b = browser or ricordato.get("browser") or browser_predefinito()
    if b not in ps._BROWSER and not (b and b != "altro" and ps._eseguibile_browser(b)):  # Firefox, Brave...: se c'e' si usa quello
        b = next((x for x in ("chrome", "edge") if ps._eseguibile_browser(x)), "") if b != "altro" else ""
    cartella_profilo, perche, altri_profili = _profilo_per(b, s, profilo, ricordato)

    def apri_e_guarda(cartella: str, frase: str) -> tuple[dict, str]:
        segno = _passo(frase)
        _apri_sito(s, b, cartella)
        f = _aspetta(lambda: _finestra_del_sito(s, b), ATTESA_SITO)
        if f:
            davanti(f["hwnd"])
        letti = leggi(ATTESA_SITO if s["chiave"] == "whatsapp" else 8.0)
        manca = chiede_accesso(letti) if s["accesso"] else ""
        cornice.esito(segno, 2 if manca else 1)
        return letti, manca

    def segna(cartella: str, ok: bool) -> None:
        """Si ricorda dove il sito ha l'accesso e dove no (per non riprovare ogni volta la strada sbagliata)."""
        no = sito_senza_accesso(ricordo(chiave))
        no.pop(f"{b}|{cartella}", None)
        if ok:
            ricorda(chiave, modo="sito", browser=b, profilo=cartella, sito_senza_accesso=no)
        else:
            ricorda(chiave, sito_senza_accesso={**no, f"{b}|{cartella}": time.time()})

    dati, accesso = apri_e_guarda(cartella_profilo, f"Apro {nome} in {b.title() if b else 'nel browser'}")
    dove = f"{s['url']} in {b.title()}" if b else s["url"]
    racconto.append(f"Ho aperto {dove}" + (f" {perche}" if perche else "") + ".")
    if not accesso:
        segna(cartella_profilo, True)
        return _fine(racconto, dati)
    segna(cartella_profilo, False)
    racconto.append(f"Ma qui {nome} chiede l'accesso: nella finestra c'e' scritto «{accesso}» (non serve guardare lo schermo).")
    if altri_profili:  # come una persona: prova l'altro profilo dove usa il sito
        nomi = {p["cartella"]: _nome_profilo(p) for p in ps.profili(b)}
        alt = altri_profili[0]
        dati_alt, accesso_alt = apri_e_guarda(alt, f"Provo {nome} nel profilo {nomi.get(alt, alt)}")
        if not accesso_alt:
            segna(alt, True)
            return _fine(racconto + [f"Allora l'ho aperto nel profilo «{nomi.get(alt, alt)}», dove usi {nome}: li' "
                                     "l'accesso c'e' (me lo ricordo per la prossima volta)."], dati_alt)
        segna(alt, False)
        racconto.append(f"Anche nel profilo «{nomi.get(alt, alt)}» chiede l'accesso.")
        dati = dati_alt
    if not browser and not profilo:  # e l'altro browser, se l'utente ci usa il sito (es. WhatsApp su Edge)
        for ob in (x for x in ps._BROWSER if x != b and ps._eseguibile_browser(x)):
            no_ob = {k.split("|", 1)[1] for k in sito_senza_accesso(ricordo(chiave)) if k.startswith(ob + "|")}
            usati_ob = [p for p in profili_col_sito(ob, s["siti"]) if p["cartella"] not in no_ob]
            if not usati_ob:
                continue
            b_prima, b = b, ob
            dati_ob, accesso_ob = apri_e_guarda(usati_ob[0]["cartella"], f"Provo {nome} in {ob.title()}")
            if not accesso_ob:
                segna(usati_ob[0]["cartella"], True)
                return _fine(racconto + [f"Allora l'ho aperto in {ob.title()} (profilo «{_nome_profilo(usati_ob[0])}»), dove "
                                         f"usi {nome}: li' l'accesso c'e' (me lo ricordo per la prossima volta)."], dati_ob)
            segna(usati_ob[0]["cartella"], False)
            racconto.append(f"Anche in {ob.title()} chiede l'accesso.")
            b, dati = b_prima, dati_ob
            break
    if saltata:  # l'app la settimana scorsa non aveva l'accesso: magari adesso si'
        esito, dati_app, nome_app = _prova_app(s)
        if esito == "ok":
            ricorda(chiave, modo="app", app_senza_accesso=0)
            return _fine(racconto + [f"Allora ho aperto l'app {nome_app}: li' l'accesso c'e'."], dati_app)
        if esito == "accesso":
            ricorda(chiave, app_senza_accesso=time.time())
            racconto.append(f"Anche l'app {nome_app} non ha l'accesso.")
    gia = {cartella_profilo, *altri_profili[:1]}
    altri = [_nome_profilo(p) for p in profili_col_sito(b, s["siti"]) if p["cartella"] not in gia]
    if altri:
        racconto.append(f"L'utente ha usato {nome} anche nei profili: {', '.join(altri)} (pc_apri con «profilo»).")
    racconto.append("Se non c'e' altra strada, chiedi all'utente di fare l'accesso (es. scansionare il codice QR col "
                    "telefono): non farlo tu.")
    return _fine(racconto, dati)
