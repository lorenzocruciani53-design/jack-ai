"""«Accesso da lontano» (solo Windows): Jack scrive il PIN alla schermata di accesso, quando l'utente lo scrive dal
telefono in una casella apposta. Come fanno TeamViewer o Chrome Remote Desktop: e' il PC dell'utente, lo chiede lui.

Il PIN non si salva da nessuna parte: passa dal telefono a Jack online al PC e finisce nella schermata di accesso.
Non va mai all'intelligenza artificiale, nella chat, nei registri o su disco.

Come funziona:
- Si accende dal menu di Jack vicino all'orologio (desktop/jack_windows.py, «Accesso da lontano»). Windows chiede il
  permesso dell'amministratore una volta: si installa una copia di Jack in «Programmi» (dove un programma qualunque
  non puo' cambiarla) e un'attivita' di Windows che la fa partire all'avvio, con l'account di sistema. Solo
  l'account di sistema puo' scrivere nella schermata di accesso.
- Quella copia (servizio) si collega a Jack online con un codice suo, che vale SOLO per questo: dire se il PC e' alla
  schermata di accesso, bloccato o libero, e scrivere il PIN. Niente file, comandi o schermo.
- Per scrivere, fa partire per pochi secondi un suo pezzo (digita) nella sessione di chi sta davanti al PC, sul
  desktop della schermata di accesso; il PIN gli arriva da un tubo, mai dalla riga di comando.
- Al massimo TENTATIVI tentativi ogni FINESTRA_TENTATIVI secondi, contati anche qui (non solo da Jack online).

Solo libreria standard (piu' websockets, gia' dentro Jack.exe): questo file finisce dentro Jack.exe.
"""
from __future__ import annotations

import asyncio
import base64
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

VERSIONE_ACCESSO = "1"
TENTATIVI = 3
FINESTRA_TENTATIVI = 15 * 60
ATTESA_DIGITA = 40         # secondi per il pezzo che scrive il PIN (Jack.exe ci mette qualche secondo a partire)
ATTESA_ENTRATO = 25        # secondi per vedere se Windows ha aperto la sessione
MAX_PIN = 128
CODICE = re.compile(r"jackacc\.[A-Za-z0-9_-]{1,200}\.[0-9a-f]{64}")
PC_ID = re.compile(r"[A-Za-z0-9_-]{16,64}")  # come agente_pc.pc_id() e il server
FILE_CONFIG = "accesso.json"   # nella cartella dei dati dell'utente: il codice cifrato per questo PC
FILE_VOLUTO = "accesso_attivo"  # c'e' = l'utente ha acceso «Accesso da lontano» su questo PC
_TENTATI: list[float] = []


def _windows() -> bool:
    return os.name == "nt"


# ------------------------------------------------------------------ stato della sessione davanti al PC

def stato_console() -> str:
    """«accesso»: nessuno e' entrato (schermata di accesso); «bloccato»: qualcuno e' entrato ma lo schermo e' bloccato;
    «libero»: il PC si sta usando; «sconosciuto»: non si sa (o non e' Windows)."""
    if not _windows():
        return "sconosciuto"
    import ctypes
    from ctypes import wintypes
    wts = ctypes.WinDLL("wtsapi32", use_last_error=True)
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.WTSGetActiveConsoleSessionId.restype = wintypes.DWORD
    wts.WTSQuerySessionInformationW.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_int,
                                                ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(wintypes.DWORD)]
    wts.WTSQuerySessionInformationW.restype = wintypes.BOOL
    wts.WTSFreeMemory.argtypes = [ctypes.c_void_p]
    sessione = k32.WTSGetActiveConsoleSessionId()
    if sessione == 0xFFFFFFFF:
        return "sconosciuto"
    buf, n = ctypes.c_void_p(), wintypes.DWORD()
    if not wts.WTSQuerySessionInformationW(None, sessione, 5, ctypes.byref(buf), ctypes.byref(n)):  # WTSUserName
        return "sconosciuto"
    try:
        utente = ctypes.wstring_at(buf.value) if buf.value else ""
    finally:
        wts.WTSFreeMemory(buf)
    if not utente:
        return "accesso"
    if not wts.WTSQuerySessionInformationW(None, sessione, 25, ctypes.byref(buf), ctypes.byref(n)):  # WTSSessionInfoEx
        return "sconosciuto"
    try:
        # WTSINFOEXW: Level e (allineata a 8 byte, per i LARGE_INTEGER che contiene) WTSINFOEX_LEVEL1_W: SessionId,
        # SessionState, SessionFlags (0 bloccata, 1 libera). Misurato su Windows 11: [1, 0, 1, 0, 1].
        livello, _, _, _, flag = ctypes.cast(buf, ctypes.POINTER(ctypes.c_int32 * 5)).contents
    finally:
        wts.WTSFreeMemory(buf)
    if livello != 1:
        return "sconosciuto"
    return "bloccato" if flag == 0 else "libero" if flag == 1 else "sconosciuto"


# ------------------------------------------------------------------ scrivere nella schermata di accesso

KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
VK_RETURN, VK_SPACE, VK_BACK = 0x0D, 0x20, 0x08


def eventi_testo(testo: str) -> list[tuple[int, int, int]]:
    """I tasti per scrivere un testo qualunque (vk, scan, flag): ogni carattere come Unicode, giu' e su."""
    eventi = []
    dati = testo.encode("utf-16-le")  # i caratteri fuori dal piano base diventano due unita' (coppia surrogata)
    for i in range(0, len(dati), 2):
        u = int.from_bytes(dati[i:i + 2], "little")
        eventi.append((0, u, KEYEVENTF_UNICODE))
        eventi.append((0, u, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP))
    return eventi


def _strutture():
    import ctypes
    from ctypes import wintypes

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                    ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                    ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

    class HARDWAREINPUT(ctypes.Structure):
        _fields_ = [("uMsg", wintypes.DWORD), ("wParamL", wintypes.WORD), ("wParamH", wintypes.WORD)]

    class _UNIONE(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]

    class INPUT(ctypes.Structure):
        _fields_ = [("type", wintypes.DWORD), ("u", _UNIONE)]

    return INPUT, KEYBDINPUT


def _manda(eventi: list[tuple[int, int, int]]) -> int:
    import ctypes
    INPUT, KEYBDINPUT = _strutture()
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    mandati = 0
    for vk, scan, flag in eventi:
        voce = INPUT(type=1)  # INPUT_KEYBOARD
        voce.u.ki = KEYBDINPUT(wVk=vk, wScan=scan, dwFlags=flag, time=0, dwExtraInfo=0)
        mandati += user32.SendInput(1, ctypes.byref(voce), ctypes.sizeof(INPUT))
        time.sleep(0.03)
    return mandati


def _tasto(vk: int) -> int:
    return _manda([(vk, 0, 0), (vk, 0, KEYEVENTF_KEYUP)])


def _desktop_davanti() -> str:
    """Il nome del desktop che riceve la tastiera adesso: «Winlogon» alla schermata di accesso, «Default» dentro."""
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.OpenInputDesktop.restype = wintypes.HANDLE
    user32.OpenInputDesktop.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    user32.SetThreadDesktop.argtypes = [wintypes.HANDLE]
    user32.GetUserObjectInformationW.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
                                                 ctypes.POINTER(wintypes.DWORD)]
    user32.CloseDesktop.argtypes = [wintypes.HANDLE]
    desk = user32.OpenInputDesktop(0, False, 0x01FF)  # DESKTOP_ALL_ACCESS (senza i diritti standard)
    if not desk:
        return ""
    nome = ctypes.create_unicode_buffer(64)
    n = wintypes.DWORD()
    user32.GetUserObjectInformationW(desk, 2, nome, ctypes.sizeof(nome), ctypes.byref(n))  # UOI_NAME
    user32.SetThreadDesktop(desk)  # la tastiera finta va dove c'e' quella vera
    return nome.value


def digita(testo: str) -> int:
    """Scrive testo nella schermata di accesso (deve girare sul suo desktop). 0 = scritto; 2 = non c'e' la
    schermata di accesso davanti; 3 = Windows non ha preso i tasti."""
    if _desktop_davanti().lower() != "winlogon":
        return 2
    _tasto(VK_SPACE)       # alza la tendina con l'ora (se c'e')
    time.sleep(1.5)
    _desktop_davanti()
    _manda([(VK_BACK, 0, 0), (VK_BACK, 0, KEYEVENTF_KEYUP)] * 4)  # via un eventuale carattere rimasto nella casella
    if not _manda(eventi_testo(testo)):
        return 3
    time.sleep(2)
    if _desktop_davanti().lower() == "winlogon":
        _tasto(VK_RETURN)  # la password vuole Invio; col PIN giusto Windows e' gia' entrato e qui non arriva niente
    return 0


def digita_da_ingresso() -> int:
    """Il pezzo che parte nella schermata di accesso: legge il PIN dal tubo (mai dalla riga di comando) e lo scrive."""
    if not _windows():
        return 1
    import ctypes
    from ctypes import wintypes
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.GetStdHandle.restype = wintypes.HANDLE
    k32.ReadFile.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
                             ctypes.c_void_p]
    h = k32.GetStdHandle(-10)  # STD_INPUT_HANDLE
    buf = ctypes.create_string_buffer(MAX_PIN * 4 + 4)
    n = wintypes.DWORD()
    if not h or not k32.ReadFile(h, buf, len(buf) - 1, ctypes.byref(n), None) or not n.value:
        return 1
    try:
        testo = buf.raw[:n.value].decode("utf-8", "replace").rstrip("\r\n")
        return digita(testo) if testo else 1
    finally:
        ctypes.memset(buf, 0, len(buf))


def avvia_in_console(argomenti: list[str], ingresso: bytes, attesa: float = ATTESA_DIGITA) -> int:
    """Fa partire un programma nella sessione davanti al PC, sul desktop della schermata di accesso, con l'account di
    sistema (serve essere l'account di sistema: lo e' il servizio). ingresso: quello che legge da stdin.
    Ritorna il suo codice di uscita (-1 = non partito, -2 = troppo lento, fermato)."""
    import ctypes
    from ctypes import wintypes
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    adv = ctypes.WinDLL("advapi32", use_last_error=True)
    H = wintypes.HANDLE

    class SECURITY_ATTRIBUTES(ctypes.Structure):
        _fields_ = [("nLength", wintypes.DWORD), ("lpSecurityDescriptor", ctypes.c_void_p), ("bInheritHandle", wintypes.BOOL)]

    class STARTUPINFOW(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("lpReserved", wintypes.LPWSTR), ("lpDesktop", wintypes.LPWSTR),
                    ("lpTitle", wintypes.LPWSTR), ("dwX", wintypes.DWORD), ("dwY", wintypes.DWORD),
                    ("dwXSize", wintypes.DWORD), ("dwYSize", wintypes.DWORD), ("dwXCountChars", wintypes.DWORD),
                    ("dwYCountChars", wintypes.DWORD), ("dwFillAttribute", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
                    ("wShowWindow", wintypes.WORD), ("cbReserved2", wintypes.WORD), ("lpReserved2", ctypes.c_void_p),
                    ("hStdInput", H), ("hStdOutput", H), ("hStdError", H)]

    class PROCESS_INFORMATION(ctypes.Structure):
        _fields_ = [("hProcess", H), ("hThread", H), ("dwProcessId", wintypes.DWORD), ("dwThreadId", wintypes.DWORD)]

    k32.GetCurrentProcess.restype = H
    k32.WTSGetActiveConsoleSessionId.restype = wintypes.DWORD
    k32.CreatePipe.argtypes = [ctypes.POINTER(H), ctypes.POINTER(H), ctypes.c_void_p, wintypes.DWORD]
    k32.SetHandleInformation.argtypes = [H, wintypes.DWORD, wintypes.DWORD]
    k32.WriteFile.argtypes = [H, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
    k32.CloseHandle.argtypes = [H]
    k32.WaitForSingleObject.argtypes = [H, wintypes.DWORD]
    k32.WaitForSingleObject.restype = wintypes.DWORD
    k32.GetExitCodeProcess.argtypes = [H, ctypes.POINTER(wintypes.DWORD)]
    k32.TerminateProcess.argtypes = [H, wintypes.UINT]
    adv.OpenProcessToken.argtypes = [H, wintypes.DWORD, ctypes.POINTER(H)]
    adv.DuplicateTokenEx.argtypes = [H, wintypes.DWORD, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.POINTER(H)]
    adv.SetTokenInformation.argtypes = [H, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    adv.CreateProcessAsUserW.argtypes = [H, wintypes.LPCWSTR, wintypes.LPWSTR, ctypes.c_void_p, ctypes.c_void_p,
                                         wintypes.BOOL, wintypes.DWORD, ctypes.c_void_p, wintypes.LPCWSTR,
                                         ctypes.POINTER(STARTUPINFOW), ctypes.POINTER(PROCESS_INFORMATION)]

    sessione = wintypes.DWORD(k32.WTSGetActiveConsoleSessionId())
    if sessione.value == 0xFFFFFFFF:
        return -1
    token, doppio, lettura, scrittura = H(), H(), H(), H()
    pi = PROCESS_INFORMATION()
    da_chiudere = []
    try:
        if not adv.OpenProcessToken(k32.GetCurrentProcess(), 0xF01FF, ctypes.byref(token)):  # TOKEN_ALL_ACCESS
            return -1
        da_chiudere.append(token)
        # SecurityImpersonation (2), TokenPrimary (1): un token per far partire un programma
        if not adv.DuplicateTokenEx(token, 0x02000000, None, 2, 1, ctypes.byref(doppio)):
            return -1
        da_chiudere.append(doppio)
        if not adv.SetTokenInformation(doppio, 12, ctypes.byref(sessione), ctypes.sizeof(sessione)):  # TokenSessionId
            return -1  # non siamo l'account di sistema
        sa = SECURITY_ATTRIBUTES(ctypes.sizeof(SECURITY_ATTRIBUTES), None, True)
        if not k32.CreatePipe(ctypes.byref(lettura), ctypes.byref(scrittura), ctypes.byref(sa), 0):
            return -1
        da_chiudere += [lettura, scrittura]
        k32.SetHandleInformation(scrittura, 1, 0)  # il nostro capo del tubo non passa al programma
        si = STARTUPINFOW()
        si.cb = ctypes.sizeof(STARTUPINFOW)
        si.lpDesktop = "winsta0\\winlogon"
        si.dwFlags = 0x100 | 0x1  # STARTF_USESTDHANDLES | STARTF_USESHOWWINDOW
        si.wShowWindow = 0
        si.hStdInput = lettura
        riga = ctypes.create_unicode_buffer(subprocess.list2cmdline(argomenti))
        # CREATE_NO_WINDOW | CREATE_UNICODE_ENVIRONMENT
        if not adv.CreateProcessAsUserW(doppio, None, riga, None, None, True, 0x08000000 | 0x400, None, None,
                                        ctypes.byref(si), ctypes.byref(pi)):
            return -1
        da_chiudere += [pi.hProcess, pi.hThread]
        k32.CloseHandle(lettura)
        da_chiudere.remove(lettura)
        dati = ctypes.create_string_buffer(ingresso, len(ingresso))
        scritti = wintypes.DWORD()
        k32.WriteFile(scrittura, dati, len(ingresso), ctypes.byref(scritti), None)
        ctypes.memset(dati, 0, len(ingresso))
        k32.CloseHandle(scrittura)
        da_chiudere.remove(scrittura)
        if k32.WaitForSingleObject(pi.hProcess, int(attesa * 1000)) != 0:
            k32.TerminateProcess(pi.hProcess, 1)
            return -2
        uscita = wintypes.DWORD()
        k32.GetExitCodeProcess(pi.hProcess, ctypes.byref(uscita))
        return int(uscita.value)
    finally:
        for h in da_chiudere:
            if h:
                k32.CloseHandle(h)


def _comando_digita() -> list[str] | None:
    """Come far partire il pezzo che scrive: Jack.exe stesso (la copia in «Programmi»)."""
    if getattr(sys, "frozen", False):
        return [sys.executable, "--digita"]
    return None


def _pochi_tentativi(adesso: float | None = None) -> bool:
    adesso = time.time() if adesso is None else adesso
    _TENTATI[:] = [t for t in _TENTATI if adesso - t < FINESTRA_TENTATIVI]
    if len(_TENTATI) >= TENTATIVI:
        return False
    _TENTATI.append(adesso)
    return True


def accedi(pin: str) -> dict:
    """Scrive il PIN (o la password) nella schermata di accesso e guarda se Windows apre la sessione."""
    pin = str(pin or "")
    if not pin or len(pin) > MAX_PIN or any(ord(c) < 32 for c in pin):
        return {"ok": False, "errore": "PIN non valido."}
    prima = stato_console()
    if prima == "libero":
        return {"ok": True, "entrato": True, "gia": True, "stato": prima}
    if prima not in ("accesso", "bloccato"):
        return {"ok": False, "errore": "Non riesco a vedere la schermata di accesso di questo PC."}
    comando = _comando_digita()
    if not comando:
        return {"ok": False, "errore": "L'accesso da lontano funziona solo con Jack per Windows installato."}
    if not _pochi_tentativi():
        return {"ok": False, "errore": f"Troppi tentativi: riprova tra {FINESTRA_TENTATIVI // 60} minuti."}
    dati = (pin + "\n").encode("utf-8")
    uscita = avvia_in_console(comando, dati)
    del dati, pin
    if uscita == -1:
        return {"ok": False, "errore": "Windows non mi lascia scrivere nella schermata di accesso."}
    if uscita == 2:
        return {"ok": False, "errore": "Davanti al PC adesso non c'è la schermata di accesso."}
    fine = time.monotonic() + ATTESA_ENTRATO
    stato = stato_console()
    while stato != "libero" and time.monotonic() < fine:
        time.sleep(1)
        stato = stato_console()
    return {"ok": True, "entrato": stato == "libero", "stato": stato}


def esegui(azione: str, a: dict) -> dict:
    """Le sole cose che il servizio fa: dire com'e' la schermata e scrivere il PIN. Nient'altro."""
    try:
        if azione == "accesso_stato":
            return {"ok": True, "stato": stato_console()}
        if azione == "accedi":
            return accedi(str((a or {}).get("pin") or ""))
    except Exception:  # noqa: BLE001 - mai il PIN in un messaggio d'errore
        return {"ok": False, "errore": "Qualcosa è andato storto sul PC: riprova."}
    return {"ok": False, "errore": "Azione non permessa all'accesso da lontano."}


# ------------------------------------------------------------------ il codice per il servizio

def _dpapi_macchina(dati: bytes, cifra: bool) -> bytes | None:
    """Cifra con la chiave di QUESTO computer (DPAPI, ambito macchina): la legge anche l'account di sistema, copiata
    su un altro PC non vale niente. Il file sta nella cartella dell'utente, che gli altri utenti non leggono."""
    if not _windows():
        return None
    import ctypes
    from ctypes import wintypes

    class _Blob(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.LocalFree.argtypes = [ctypes.c_void_p]
    buffer = ctypes.create_string_buffer(dati, len(dati))
    ingresso = _Blob(len(dati), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char)))
    uscita = _Blob()
    funzione = crypt32.CryptProtectData if cifra else crypt32.CryptUnprotectData
    # CRYPTPROTECT_UI_FORBIDDEN | CRYPTPROTECT_LOCAL_MACHINE
    if not funzione(ctypes.byref(ingresso), None, None, None, None, 0x1 | 0x4, ctypes.byref(uscita)):
        return None
    try:
        return ctypes.string_at(uscita.pbData, uscita.cbData)
    finally:
        k32.LocalFree(ctypes.cast(uscita.pbData, ctypes.c_void_p))


def salva_codice(cartella: Path, codice: str, pc_id: str) -> bool:
    """Il programma dell'utente salva il codice che Jack online gli ha dato per il servizio. True = cambiato."""
    if not CODICE.fullmatch(codice or "") or not PC_ID.fullmatch(pc_id or ""):
        return False
    f = Path(cartella) / FILE_CONFIG
    attuale = leggi_codice(cartella)
    if attuale and attuale == (codice, pc_id):
        return False
    cifrato = _dpapi_macchina(codice.encode(), cifra=True)
    if cifrato is None:
        return False
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"pc_id": pc_id, "codice_cifrato": base64.b64encode(cifrato).decode()}), encoding="utf-8")
    return True


def leggi_codice(cartella: Path) -> tuple[str, str] | None:
    """(codice, pc_id) per il servizio, o None. Il servizio legge e basta: nella cartella dell'utente non scrive mai."""
    try:
        dati = json.loads((Path(cartella) / FILE_CONFIG).read_text(encoding="utf-8")[:4000])
        chiaro = _dpapi_macchina(base64.b64decode(str(dati.get("codice_cifrato") or "")), cifra=False)
    except (OSError, ValueError, AttributeError):
        return None
    codice = chiaro.decode("utf-8", "replace") if chiaro else ""
    pc_id = str(dati.get("pc_id") or "")
    if not CODICE.fullmatch(codice) or not PC_ID.fullmatch(pc_id):
        return None
    return codice, pc_id


def voluto(cartella: Path) -> bool:
    return (Path(cartella) / FILE_VOLUTO).exists()


def dimentica(cartella: Path) -> None:
    for nome in (FILE_CONFIG, FILE_VOLUTO):
        try:
            (Path(cartella) / nome).unlink(missing_ok=True)
        except OSError:
            pass


# ------------------------------------------------------------------ il servizio (account di sistema)

def _indirizzo_ws(server: str) -> str:
    s = server.rstrip("/")
    return ("wss://" + s[len("https://"):] if s.startswith("https://") else "ws://" + s[len("http://"):]) + "/ws/pc"


async def _collegati(cartella: Path, server: str, scrivi) -> None:
    import websockets
    attesa = 5
    while True:
        letto = leggi_codice(cartella)
        if not letto:
            if not voluto(cartella):
                scrivi("accesso da lontano spento: esco")
                return
            await asyncio.sleep(60)  # il programma dell'utente non ha ancora ricevuto il codice
            continue
        codice, pc_id = letto
        try:
            async with websockets.connect(_indirizzo_ws(server), ping_interval=20, ping_timeout=40, open_timeout=60,
                                          max_size=2 ** 20) as ws:
                await ws.send(json.dumps({"ruolo": "accesso", "codice": codice, "pc_id": pc_id,
                                          "versione": VERSIONE_ACCESSO}))
                ciao = json.loads(await asyncio.wait_for(ws.recv(), 60))
                if not ciao.get("ok"):
                    scrivi(f"rifiutato: {str(ciao.get('errore') or '')[:200]}")
                    if ciao.get("definitivo"):
                        await asyncio.sleep(1800)  # codice che non vale (password cambiata...): si riprova di rado
                    raise ConnectionError("rifiutato")
                scrivi("collegato")
                attesa = 5
                async for testo in ws:
                    try:
                        dati = json.loads(testo)
                    except ValueError:
                        continue
                    if not isinstance(dati, dict) or dati.get("tipo") != "richiesta":
                        continue
                    rid = str(dati.get("id") or "")
                    esito = await asyncio.to_thread(esegui, str(dati.get("azione") or ""), dati.get("argomenti") or {})
                    del dati, testo  # il PIN non resta in giro piu' del necessario
                    await ws.send(json.dumps({"tipo": "esito", "id": rid, "esito": esito}))
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 - si riprova
            scrivi(f"scollegato: {exc.__class__.__name__}")
        await asyncio.sleep(attesa)
        attesa = min(attesa * 2, 60)


def servizio(cartella: Path, server: str, registro: Path | None = None) -> int:
    """Il servizio dell'accesso da lontano: gira con l'account di sistema dalla copia di Jack in «Programmi»."""
    def scrivi(testo: str) -> None:
        if not registro:
            return
        try:
            if registro.exists() and registro.stat().st_size > 256 * 1024:
                registro.replace(registro.with_suffix(".log.1"))
            with open(registro, "a", encoding="utf-8") as f:
                f.write(f"{time.strftime('%d/%m/%Y %H:%M:%S')} {testo}\n")
        except OSError:
            pass

    scrivi(f"partito (pid {os.getpid()})")
    asyncio.run(_collegati(Path(cartella), server, scrivi))
    return 0


if __name__ == "__main__":  # prova a mano: python -m app.pc_accesso
    print(json.dumps({"stato": stato_console()}, ensure_ascii=False))
