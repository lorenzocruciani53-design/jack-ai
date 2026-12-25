"""I programmi che si aprono da soli quando si accende il computer: quali sono, spegnerne uno, riaccenderlo (25/12/2026).

«Quando accendo il computer si apre sempre da solo Note Verdolini, non voglio piu' che lo faccia»: Jack girava fra il registro di sistema, una guida di Microsoft e la Gestione attivita',
per venti minuti. Qui lo spegne come fanno le Impostazioni di Windows: il programma resta com'e', non parte piu', e si riaccende con lo stesso comando.

- Windows: le voci «Run» del registro e le cartelle Esecuzione automatica (StartupApproved dice se una e' spenta), e le app del Microsoft Store.
- Linux: i file .desktop in autostart, dell'utente e del sistema («Hidden=true» la spegne).
- Mac: gli elementi di login, e i LaunchAgents dell'utente.

Dopo rilegge: mai «fatto» senza averlo visto. Quelle che valgono per tutti gli utenti su Windows chiedono l'amministratore: lo dice, e dice dove si cambiano."""
from __future__ import annotations

import contextlib
import json
import os
import plistlib
import re
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

from .programmi import genere, piatto

WINDOWS, SU_MAC = os.name == "nt", sys.platform == "darwin"
_RUN, _APPROVATI = r"Software\Microsoft\Windows\CurrentVersion\Run", r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved"
_STORE = r"Software\Classes\Local Settings\Software\Microsoft\Windows\CurrentVersion\AppModel\SystemAppData"
DOVE = "Impostazioni > App > Avvio" if WINDOWS else "Impostazioni di Sistema > Generali > Elementi login" if SU_MAC else "«Applicazioni d'avvio» (o Tweaks)"


def _errore(testo: str):
    from .pc_strumenti import ErrorePC
    return ErrorePC(testo)


# ------------------------------------------------------------------ Windows

def _chiavi() -> list[tuple]:
    """(radice, dove stanno le voci, dove c'e' scritto se sono spente, 32 bit?, per tutti gli utenti?)"""
    import winreg
    u, m = winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE
    return [(u, _RUN, "Run", 0, False), (m, _RUN, "Run", winreg.KEY_WOW64_64KEY, True), (m, _RUN, "Run32", winreg.KEY_WOW64_32KEY, True)]


def _spenta(radice, ramo: str, nome: str) -> bool:
    """Il primo numero e' pari se parte, dispari se e' spenta (2 e 6, 3 e 7); senza niente scritto parte."""
    import winreg
    with contextlib.suppress(OSError):
        with winreg.OpenKey(radice, f"{_APPROVATI}\\{ramo}", 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            return bool(winreg.QueryValueEx(k, nome)[0][0] & 1)
    return False


def _segna(radice, ramo: str, nome: str, accesa: bool) -> None:
    import winreg
    dati = struct.pack("<IQ", 2 if accesa else 3, 0 if accesa else int((time.time() + 11_644_473_600) * 1e7))
    with winreg.CreateKeyEx(radice, f"{_APPROVATI}\\{ramo}", 0, winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY) as k:
        winreg.SetValueEx(k, nome, 0, winreg.REG_BINARY, dati)


def _cartelle_avvio() -> list[tuple[Path, bool]]:
    return [(Path(os.environ[v]) / "Microsoft/Windows/Start Menu/Programs/Startup", tutti) for v, tutti in (("APPDATA", False), ("PROGRAMDATA", True)) if os.environ.get(v)]


def _di_windows() -> list[dict]:
    import winreg
    fuori = []
    for radice, dove, ramo, bit, tutti in _chiavi():
        with contextlib.suppress(OSError):
            with winreg.OpenKey(radice, dove, 0, winreg.KEY_READ | bit) as k:
                for i in range(winreg.QueryInfoKey(k)[1]):
                    nome, comando, _tipo = winreg.EnumValue(k, i)
                    if nome and str(comando).strip():
                        fuori.append({"nome": nome, "comando": str(comando), "accesa": not _spenta(radice, ramo, nome), "tutti": tutti, "cambia": (radice, ramo, nome)})
    for d, tutti in _cartelle_avvio():
        radice = winreg.HKEY_LOCAL_MACHINE if tutti else winreg.HKEY_CURRENT_USER
        with contextlib.suppress(OSError):
            for x in sorted(d.iterdir()):
                if x.name.lower() != "desktop.ini":
                    fuori.append({"nome": x.stem, "comando": str(x), "accesa": not _spenta(radice, "StartupFolder", x.name), "tutti": tutti, "cambia": (radice, "StartupFolder", x.name)})
    with contextlib.suppress(OSError):   # le app dello Store: Spotify, WhatsApp, Teams… (State: 0 e 1 spenta, 2 accesa, 4 accesa da chi gestisce il computer)
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _STORE) as k:
            for i in range(winreg.QueryInfoKey(k)[0]):
                app = winreg.EnumKey(k, i)
                with contextlib.suppress(OSError):
                    with winreg.OpenKey(k, app) as sua:
                        for j in range(winreg.QueryInfoKey(sua)[0]):
                            compito = winreg.EnumKey(sua, j)
                            with contextlib.suppress(OSError):
                                with winreg.OpenKey(sua, compito) as c:
                                    stato = winreg.QueryValueEx(c, "State")[0]
                                    winreg.QueryValueEx(c, "LastDisabledTime")   # solo i compiti di avvio ce l'hanno
                                    fuori.append({"nome": app.split("_")[0].split(".")[-1], "comando": app, "accesa": stato in (2, 4), "tutti": stato == 4, "cambia": ("store", f"{_STORE}\\{app}\\{compito}", "")})
    return fuori


def _cambia_windows(v: dict, accesa: bool) -> None:
    import winreg
    radice, ramo, nome = v["cambia"]
    if radice == "store":
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, ramo, 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, "State", 0, winreg.REG_DWORD, 2 if accesa else 1)
    else:
        _segna(radice, ramo, nome, accesa)


# ------------------------------------------------------------------ Linux

def _cartelle_linux() -> list[Path]:
    sua = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "autostart"
    return [sua, *(Path(d) / "autostart" for d in (os.environ.get("XDG_CONFIG_DIRS") or "/etc/xdg").split(":") if d)]


def _righe_desktop(testo: str) -> dict:
    """Le voci di [Desktop Entry]: quelle delle azioni («New Private Window») sono di altri pulsanti, e una lasciata vuota («Comment=») non prende la riga dopo."""
    suo = re.split(r"(?m)^\[(?!Desktop Entry\])[^\]\n]*\][ \t]*$", testo.replace("\r\n", "\n"), maxsplit=1)[0]
    return dict(re.findall(r"^([A-Za-z-]+(?:\[[\w@.]+\])?)[ \t]*=[ \t]*(.*?)[ \t]*$", suo, re.M))


def _di_linux() -> list[dict]:
    viste: dict[str, dict] = {}
    sua, *altre = _cartelle_linux()
    for d in (sua, *altre):
        with contextlib.suppress(OSError):
            for x in sorted(d.glob("*.desktop")):
                if x.name in viste:   # quella dell'utente vince su quella del sistema con lo stesso nome
                    continue
                righe = _righe_desktop(x.read_text(encoding="utf-8", errors="replace"))
                lingua = (os.environ.get("LANG") or "").split(".")[0]
                nome = righe.get(f"Name[{lingua}]") or righe.get(f"Name[{lingua.split('_')[0]}]") or righe.get("Name") or x.stem
                if righe.get("NoDisplay", "").lower() == "true" and d != sua:   # i pezzi del desktop: l'utente non li conosce, e senza si rompe
                    continue
                accesa = righe.get("Hidden", "").lower() != "true" and righe.get("X-GNOME-Autostart-enabled", "").lower() != "false"
                viste[x.name] = {"nome": nome, "comando": righe.get("Exec", ""), "accesa": accesa, "tutti": False, "cambia": (x, sua / x.name)}
    return list(viste.values())


def _cambia_linux(v: dict, accesa: bool) -> None:
    da, sua = v["cambia"]
    testo = da.read_text(encoding="utf-8", errors="replace")
    testo = re.sub(r"^(?:Hidden|X-GNOME-Autostart-enabled)[ \t]*=.*\n?", "", testo, flags=re.M)
    testo = re.sub(r"^\[Desktop Entry\][ \t]*$", f"[Desktop Entry]\nHidden={'false' if accesa else 'true'}\nX-GNOME-Autostart-enabled={'true' if accesa else 'false'}", testo, count=1, flags=re.M)
    sua.parent.mkdir(parents=True, exist_ok=True)
    nuovo = sua.with_name(sua.name + ".jack")
    try:
        nuovo.write_text(testo, encoding="utf-8")
        os.replace(nuovo, sua)
    finally:
        with contextlib.suppress(OSError):
            nuovo.unlink(missing_ok=True)


# ------------------------------------------------------------------ Mac

def _sistema_mac(*righe: str, dati: tuple = ()) -> str:
    comando = ["osascript", *[p for r in ("on run a", 'tell application "System Events"', *righe, "end tell", "end run") for p in ("-e", r)], *dati]
    fatto = subprocess.run(comando, capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL)
    if fatto.returncode:
        raise _errore(f"macOS non me lo lascia fare ({(fatto.stderr or 'nessuna risposta').strip()[:140]}): si cambia da {DOVE}.")
    return fatto.stdout


def _di_mac() -> list[dict]:
    fuori = []
    detti = _sistema_mac('set t to ""', "repeat with x in (get login items)", "set p to \"\"", "try", "set p to (path of x)", "end try", "set t to t & (name of x) & tab & p & linefeed", "end repeat", "return t")
    for riga in detti.splitlines():
        if riga.strip():
            nome, _t, dove = riga.partition("\t")
            fuori.append({"nome": nome.strip().removesuffix(".app"), "comando": dove.strip(), "accesa": True, "tutti": False, "cambia": ("login", nome.strip(), dove.strip())})
    spente = subprocess.run(["launchctl", "print-disabled", f"gui/{os.getuid()}"], capture_output=True, text=True, timeout=15, stdin=subprocess.DEVNULL).stdout
    for x in sorted((Path.home() / "Library" / "LaunchAgents").glob("*.plist")):
        with contextlib.suppress(Exception):
            dati = plistlib.loads(x.read_bytes())
            chi = str(dati.get("Label") or x.stem)
            if dati.get("RunAtLoad") or dati.get("KeepAlive"):
                programma = (dati.get("ProgramArguments") or [dati.get("Program") or ""])[0]
                app = re.search(r"/([^/]+)\.app/", str(programma))
                fuori.append({"nome": app[1] if app else chi, "comando": str(programma), "accesa": not re.search(rf'"{re.escape(chi)}" => (?:true|disabled)', spente), "tutti": False, "cambia": ("agente", chi, "")})
    return fuori


def _cambia_mac(v: dict, accesa: bool) -> None:
    che, nome, dove = v["cambia"]
    if che == "agente":
        fatto = subprocess.run(["launchctl", "enable" if accesa else "disable", f"gui/{os.getuid()}/{nome}"], capture_output=True, text=True, timeout=15, stdin=subprocess.DEVNULL)
        if fatto.returncode:
            raise _errore(f"macOS non me lo lascia fare ({(fatto.stderr or '').strip()[:140]}): si cambia da {DOVE}.")
    elif accesa:
        _sistema_mac("make login item at end with properties {path:(item 1 of a), hidden:false}", dati=(dove,))
    else:
        _sistema_mac("delete login item (item 1 of a)", dati=(nome,))


# ------------------------------------------------------------------ per tutti

def voci() -> list[dict]:
    return _di_windows() if WINDOWS else _di_mac() if SU_MAC else _di_linux()


def _cambia(v: dict, accesa: bool) -> None:
    (_cambia_windows if WINDOWS else _cambia_mac if SU_MAC else _cambia_linux)(v, accesa)


_NO = (r"tog(?:li|liere|lilo|lila|limi)|spegn\w{0,8}|spent[oa]|disattiv\w{0,8}|disabilit\w{0,8}|elimin\w{0,8}|rimuov\w{0,8}|leva\w{0,5}|ferma\w{0,5}|blocca\w{0,5}|no|off|mai|non|stop|disabled?|remove|turn off|delete|deaktiv\w{0,8}|"
       r"ausschalten|d[ée]sactiv\w{0,6}|quit[ae]\w{0,3}|desativ\w{0,6}|false|0")
_SI = (r"rimett\w{0,6}|metti\w{0,5}|accend\w{0,6}|acces[oa]|riaccend\w{0,6}|attiv\w{0,6}|riattiv\w{0,6}|abilit\w{0,6}|riabilit\w{0,6}|aggiung\w{0,6}|si|sì|on|enabled?|add|turn on|aktivier\w{0,4}|einschalten|activ(?:e|er|a|ar)|ativ(?:e|a|ar)|true|1")
_PRIMA = re.compile(rf"(?i)^(?:(?P<no>{_NO})|(?P<si>{_SI}))(?![\w-])[\s:=,«\"“'-]{{0,6}}(?P<chi>.{{0,250}})$")
_DOPO = re.compile(rf"(?i)^(?P<chi>.{{1,250}}?)[»\"”']?\s{{0,3}}[:=,\s-]\s{{0,3}}(?:(?P<no>{_NO})|(?P<si>{_SI}))$")
# «Non togliere Discord» e' il contrario di «togli»; «non far partire Discord» invece lo spegne.
_LASCIA_STARE = re.compile(rf"(?i)^(?:non|don['’]?t|do not|nicht)\s+(?!no\b|si\b)(?:{_NO})(?!\w)\s*")
_NON_FARLO_PARTIRE = re.compile(r"(?i)^(?:non|don['’]?t|do not)\s+(?:(?:far\w{0,4}|let|make)\s+)?(?:partire|aprire|aprirsi|avviare|avviarsi|accendere|start|open|launch|run)\s+(?:pi[uù]\s+)?")
_IN_PIU = re.compile(r"(?i)\b(?:dall['’]avvio(?: automatico)?|all['’](?:avvio|accensione)|dall['’]accensione|da solo|da sola|da soli|from (?:the )?start-?up|at start-?up|automatic\w{0,8}|di windows|programma|app|applicazione)(?!\w)")
_TUTTI = re.compile(r"(?i)^(?:tutt[oiea]|everything|all|il resto|gli altri|the rest|alles|todo|tout)(?!\w)")
_TRANNE = re.compile(r"(?i)\s(?:tranne|eccetto|salvo|meno|a parte|esclus[oa]|except|apart from|but not|ma non|au[ßs]er|sauf|menos|excepto)\s")
_ALTRI = re.compile(r"\s*[,;+&]\s*|\s+(?:e|ed|and|und|et|y)\s+", re.I)
_RESTA = re.compile(r"(?i)^(?:lasci\w{1,4}|tieni\w{0,4}|mantieni|non\s|keep|leave)")
# Quelli di Windows e del computer: spegnerli puo' togliere qualcosa che serve (l'antivirus, i tasti del portatile). Si puo', ma si dice.
_DEL_COMPUTER = re.compile(r"(?i)securityhealth|windows ?defender|antivirus|realtek|\brtk|synaptics|touchpad|\belan\b|igfx|intel|nvidia|amd|bluetooth|audio|hotkey|\bvantage\b|bitlocker|vpn|jack")


def _capisci(valore) -> tuple[bool | None, str]:
    """(si accende o si spegne?, chi). None = lo chiede e basta, o ha detto di lasciarlo stare."""
    if valore is None or isinstance(valore, bool):
        return None, ""
    if isinstance(valore, dict):
        valore = " ".join(f"{k} {', '.join(map(str, v)) if isinstance(v, (list, tuple)) else v}" for k, v in valore.items())
    elif isinstance(valore, (list, tuple)):
        valore = " ".join(map(str, valore))
    detto = " ".join(_IN_PIU.sub(" ", str(valore)[:400]).split()).strip(" .!?«»\"“”")
    if m := _NON_FARLO_PARTIRE.match(detto):
        return False, detto[m.end():]
    if m := _LASCIA_STARE.match(detto):
        return None, detto[m.end():]
    if m := _PRIMA.match(detto) or _DOPO.match(detto):
        return bool(m["si"]), m["chi"].strip(" .«»\"“”'")
    return None, detto


def cambia(valore) -> bool:
    """«togli Spotify» cambia, «Spotify» e niente leggono."""
    return _capisci(valore)[0] is not None


# ------------------------------------------------------------------ dalla richiesta dell'utente

# «Quando accendo il computer si apre sempre da solo Note Verdolini. Non voglio piu' che lo faccia.»
_PC = r"(?:(?:il|la|lo|l['’]|un|the|my|this|el|mi|la|le|mon|den|meinen|o|meu|quest[oa])\s?)?(?:computer|pc|mac|macbook|portatile|windows|laptop|ordenador|ordinateur|rechner|computador)"
_ALL_AVVIO = (r"(?:(?:ogni volta |tutte le volte )?(?:quando|appena|che)\s+(?:accendo|avvio|apro|riavvio|entro in|si accende|si avvia|parte)\s+" + _PC + r"|(?:all['’]|dall['’]|ad? ogni\s)(?:avvio|accensione)(?: automatic[oa])?(?:\s+(?:di\s+|del\s+)?" + _PC +
              r")?(?!\s+(?:di|del|della|dello|dei|degli|delle)\s|\s+dell['’])|"   # «all'avvio della riunione» e' un'altra cosa
              r"(?:every time |whenever |when |as soon as )(?:i\s+)?(?:turn on|switch on|start|boot|open|power on)\s+(?:up\s+)?" + _PC + r"|(?:at|on|from) (?:start-?up|boot|login)|" + r"(?:when )?" + _PC + r" (?:starts|boots)(?: up)?|"
              r"au d[ée]marrage|al (?:encender|iniciar|arrancar) " + _PC + r"|ao (?:ligar|iniciar) " + _PC + r"|beim (?:start|hochfahren|einschalten))")
_NOME = r"[«\"“']?(?P<chi>[^\W_][^.,;:!?«»\"“”\n]{1,48}?)[»\"”']?"
_SEMPRE = r"(?:\s+(?:sempre|ogni volta|subito|anche|pi[uù]|da sol[oaie]|automaticamente|in automatico|always|automatically|by itself|on its own)){0,3}"
_PARTE = r"(?:si apr(?:e|ono)|si avvi(?:a|ano)|part(?:e|ono)|compar(?:e|ono)|opens?|starts?|launch(?:es)?|runs?|pops up)"
_PARTISSE = r"(?:mi\s+)?(?:si\s+apr(?:a|ano|isse|issero)|part(?:a|ano|isse|issero)|si\s+avvi(?:i|ino|asse|assero)|si\s+accend(?:a|ano|esse|essero)|compa(?:ia|iano|risse|rissero))"
_PROG = r"(?:il programma |l['’]app(?:licazione)? |the (?:app|program) )?"
_TOGLI = r"(?:tog(?:li|liere|limi)|lev[ao]|levami|levare|disattiv(?:a|o|are|ami)|disabilit(?:a|o|are|ami)|elimin(?:a|o|are|ami)|rimuov(?:i|o|ere)|remove|disable|stop|quita|enl[èe]ve|entferne|d[ée]sactive|deaktiviere|desactiva|desativ[ae])"
_FRA_QUELLI = (r"(?:(?:lista|elenco|list)\s+(?:dei|delle|di|of)\s+)?(?:programmi|app(?:licazioni)?|cose|voci|programs?|apps)\s+(?:(?:di|all['’]|in|d['’])\s*(?:avvio|accensione|esecuzione automatica)|che\s+(?:partono|si aprono|si avviano)\b|"
               r"that\s+(?:start|open|run)\b)")
_VIA = tuple(re.compile(x, re.I) for x in (
    rf"\bche\s+{_PROG}{_NOME}\s+non\s+{_PARTISSE}{_SEMPRE}\s+{_ALL_AVVIO}",
    rf"{_ALL_AVVIO},?\s+non\s+{_PARTISSE}{_SEMPRE}\s+{_PROG}{_NOME}(?=\s*(?:[.,;:!?\n]|$))",
    rf"\bimpedi(?:sci|re|te)\s+(?:all['’]|(?:a|ad|al|alla)\s)\s*{_PROG}{_NOME}\s+di\s+(?:aprirsi|partire|avviarsi|accendersi){_SEMPRE}\s+{_ALL_AVVIO}",
    rf"\bbasta\s+(?:con\s+)?{_PROG}{_NOME}\s+che\s+(?:mi\s+)?{_PARTE}{_SEMPRE}\s+{_ALL_AVVIO}",
    rf"\b{_TOGLI}\s+{_PROG}{_NOME}\s+(?:da|dai|dalla|dalle|dagli|from)\s+(?:(?:la|the|my)\s+)?{_FRA_QUELLI}",
    rf"\bdon['’]?t want\s+{_PROG}{_NOME}\s+to\s+(?:open|start|launch|run){_SEMPRE}\s+{_ALL_AVVIO}",
    rf"(?:^|[.;:!?\n]\s*){_PROG}{_NOME}\s+keeps\s+(?:opening|starting|launching|running){_SEMPRE}\s+{_ALL_AVVIO}",
    rf"\b{_ALL_AVVIO},?\s+(?:mi\s+)?{_PARTE}{_SEMPRE}\s+{_PROG}{_NOME}(?=\s*(?:[.,;:!?\n]|$|\s(?:ma|anche|sempre|da sol[oaie]|but|che)\b))",
    rf"(?:^|[.;:!?\n]\s*|\b(?:che|ma|that|but)\s+){_PROG}{_NOME}\s+(?:mi\s+)?(?:{_PARTE}|{_PARTISSE}){_SEMPRE}\s+{_ALL_AVVIO}",
    rf"\b(?:{_TOGLI}|non (?:far(?:e|mi)? )?(?:partire|aprire|avviare))\s+{_PROG}{_NOME}(?:\s+from (?:starting|opening|launching)(?: up)?)?{_SEMPRE}\s+{_ALL_AVVIO}"))
_SU = tuple(re.compile(x, re.I) for x in (
    rf"\b(?:vorrei|voglio|mi piacerebbe|fa(?:i|mmi|re)?\s+(?:in modo|s[iì]))\s+che\s+{_PROG}{_NOME}\s+{_PARTISSE}{_SEMPRE}\s+{_ALL_AVVIO}",
    rf"\b(?:metti(?:mi)?|aggiungi(?:mi)?|rimetti(?:mi)?|add|put)\s+{_PROG}{_NOME}\s+(?:tra|fra|nei|ai|to|in|among)\s+(?:(?:i|le|the|my)\s+)?{_FRA_QUELLI}",
    rf"\b(?:fa(?:i|mmi|re)? (?:partire|aprire|avviare)|metti(?:mi)?|aggiungi|rimetti|make|add)\s+{_PROG}{_NOME}(?:\s+(?:start|open|to))?{_SEMPRE}\s+{_ALL_AVVIO}"))
_BASTA = re.compile(rf"\bnon (?:lo |la |li |le )?(?:voglio|vorrei|deve|devono|mi serve|farl[oa]|far(?:e)?)\b|\bnon\s+{_PARTISSE}|\btog|\blev[ao]|\bdisattiv|\bdisabilit|\bsmett|\bbasta\b|\bevit|\bimpedi|\belimin|\brimuov|\bspegn|\bferma|\bstop|\bdon['’]?t want|"
                    r"\bdisable|\bremove|\bprevent|\bfastid|\bquita|\benl[èe]v|\bentfern|\bd[ée]sactiv|\bdeaktiv|\bdesativ", re.I)
_QUALI = re.compile(rf"\b(?:quali|che|elenc\w+|which|what|list|show)\b[^.!?\n]{{0,40}}\b(?:programm\w+|app\w*|cose|programs?|things)\b[^.!?\n]{{0,40}}(?:{_ALL_AVVIO}|da sol[ie]\b)", re.I)
# «Una finestra di Epson», «tutto»: non e' il nome di un programma, e prima si guarda chi parte. La schermata blu e la ventola non c'entrano coi programmi.
_GENERICO = re.compile(r"(?i)^(?:un['’]|l['’]|(?:un|uno|una|il|lo|la|le|i|gli|a|an|the|questo|questa|quel|quella|quello|das|der|die|ein|eine|el|los|las|une|les)\s)|"
                       r"^(?:tutt[oiea]|lui|lei|it|this|that|they|everything|all|programmi?|app|qualcosa|niente|nulla|lent\w*|trop\w+|molt\w+|tant\w+|altr\w+|male|bene|piano|tardi|subito|sempre|too|many|lots|jack|windows|\d+)(?!\w)|"
                       r"\b(?:non|not|voglio|vorrei|want|don['’]?t|quando|when|computer)\b")
_NON_PROGRAMMI = re.compile(r"(?i)\b(?:schermata|screen|password|pin|errore|error|stampante|printer|ventol[ae]|rumor[ei]|fischio|bip|luc[ei]|monitor|schermo|tastiera|mouse|router|modem|windows)\b")
_PER_CAPIRE = 'quali programmi partono da soli all\'accensione lo dice una chiamata: pc_impostazioni con {"cosa": "avvio"}. Per toglierne uno: valore «togli» e il suo nome.'


def _nomi(detto: str) -> list[str]:
    """«Teams e Skype» → due; «il blocco note» → il programma; «una finestra strana» → nessuno."""
    detto, fuori = re.split(r"(?i)\b(?:che|that)\s+", detto.strip())[-1], []
    for n in _ALTRI.split(detto):
        n = re.sub(r"(?i)^(?:(?:sempre|anche|pi[uù]|da sol[oaie]|always)\s+)+", "", n).strip()
        noto = re.sub(r"(?i)^(?:(?:il|lo|la|the)\s+|l['’])", "", n)
        n = noto if genere(noto) else n
        if 1 < len(n) and len(n.split()) <= 5 and not _GENERICO.search(n):
            fuori.append(n)
    return fuori


def pronta(chiesto) -> str:
    """La chiamata gia' scritta, da dare insieme alla richiesta. "" = non parla di questo, o il nome non si capisce."""
    testo = " ".join(chiesto[:1500].split()) if isinstance(chiesto, str) else ""
    if not testo or re.search(r"(?i)\bnon\s+smett", testo):
        return ""
    via = bool(_BASTA.search(testo))
    m = next((x for come in (_VIA if via else _SU) if (x := come.search(testo))), None)
    nomi = _nomi(m["chi"]) if m else []
    if not nomi:   # «quali programmi si aprono da soli?», «si apre una pagina strana», «togli tutto tranne…»: prima si guarda chi parte
        return _PER_CAPIRE if _QUALI.search(testo) or m and not _NON_PROGRAMMI.search(m["chi"]) else ""
    chiama = json.dumps({"cosa": "avvio", "valore": f"{'togli' if via else 'metti'} {', '.join(nomi)}"}, ensure_ascii=False)
    return f"si fa con una chiamata: pc_impostazioni con {chiama}. Il programma resta installato, e gli altri che partono da soli non si toccano: niente registro di sistema, niente Gestione attivita'."


# ------------------------------------------------------------------ sul computer

_PEZZI = re.compile(r"[A-ZÀ-Þ]+(?![a-zà-ÿ])|[A-ZÀ-Þ]?[a-zà-ÿ]+|\d+|[^\W\d_A-Za-zÀ-ÿ]+")
_DI_TUTTI_I_PERCORSI = re.compile(r"(?i)^(?:[a-z]:?|users|utenti|home|appdata|local|locallow|roaming|programs?|programmi|program files(?: \(x86\))?|programdata|windows|system32|syswow64|usr|bin|lib\d*|opt|snap|applications|contents|macos|library|microsoft|"
                                  r"start menu|startup|common files|app(?:-[\d.]+)?|[\d.]+)$")


def _nudo(t) -> str:
    return re.sub(r"[^\w]+", "", piatto(t))


def _parole(t: str) -> list[str]:
    return [x for x in (_nudo(p) for p in _PEZZI.findall(str(t))) if x]


# Parole che non distinguono un programma da un altro: «Microsoft Teams» e «Teams» sono lo stesso, «Steam Link» e «Steam» no.
_DITTE = frozenset("microsoft ms google adobe apple windows win desktop app programma program com org net squirrel 32 64 x64 x86 bit autostart autorun auto launch launcher helper agent tray startup start update updater process client service "
                   "di del della il lo la l the of by da per inc ab hp".split())


def _somiglia(chi: str, nome: str) -> int:
    """3 lo stesso nome, 2 e' lui («Teams» in «Microsoft Teams», in «MSTeams»), 1 forse («Drive» in «OneDrive», «Steam Link» e «Steam»), 0 no. Sempre a parole intere (25/12/2026: per spegnere
    Teams ha spento Steam, e per Word 1Password)."""
    stretto, suo = _nudo(chi), _nudo(nome)
    if not stretto or not suo:
        return 0
    if stretto == suo:
        return 3
    pezzi = [(p, i == 0) for parola in re.findall(r"[^\W_]+", str(nome))[:40] for i, p in enumerate(_parole(parola))]   # (il pezzo, comincia una parola?)
    voto = 0
    for i in range(len(pezzi)):
        insieme = ""
        for p, _inizio in pezzi[i:]:
            insieme += p
            if len(insieme) >= len(stretto):
                break
        if insieme == stretto:
            prima = i
            while prima and not pezzi[prima][1]:
                prima -= 1
            voto = max(voto, 2 if all(p in _DITTE for p, _inizio in pezzi[prima:i]) else 1)
    parole = [p for p in _parole(chi) if p not in _DITTE]
    sue = {p for p, _inizio in pezzi}
    if len(parole) > 1 and set(parole) <= sue:
        return max(voto, 2)
    if parole and not voto and len(parole) < len(_parole(chi)):   # «Microsoft Teams» e «MSTeams», «Adobe Reader» e «Adobe Acrobat Reader»; ma «Google Drive» non e' «OneDrive»
        if sorted(parole) == sorted(p for p in sue if p not in _DITTE) or set(parole) <= sue and sue & (set(_parole(chi)) - set(parole)):
            return 2
    if not voto and len(suo) > 2 and _intere(suo, chi):   # tutto il nome della voce sta nella richiesta: e' lei se il resto non dice niente
        voto = 2 if all(p in _DITTE or p in sue for p in _parole(chi)) else 1
    return voto


def _intere(stretto: str, testo: str) -> bool:
    pezzi = _parole(testo)[:80]
    for i in range(len(pezzi)):
        insieme = ""
        for p in pezzi[i:]:
            insieme += p
            if len(insieme) >= len(stretto):
                break
        if insieme == stretto:
            return True
    return False


def _programma(v: dict) -> str:
    """Il programma che fa partire: «…\\Update.exe --processStart Discord.exe» → «Discord»."""
    c = str(v["comando"])
    nomi = [re.split(r"\s(?:-{1,2}|/)\S+\s+", f" {n}")[-1].strip() for n in re.findall(r"([^\\/\"'|<>:*?]{1,80})\.(?:exe|lnk|cmd|bat|vbs|com|app|desktop|jar|appref-ms)(?!\w)", c, re.I)]
    nomi = [n for n in nomi if _nudo(n) not in _DITTE and _nudo(n) not in ("cmd", "powershell", "pwsh", "rundll", "rundll32", "wscript", "cscript", "explorer", "conhost", "javaw", "java", "python", "pythonw")]
    return " ".join(nomi) or (re.split(r"[\\/]", c.split()[0])[-1] if c.split() and not re.search(r"(?i)\.exe\b", c) else "")


def _cartelle_di(v: dict, chi_sono: str) -> list[str]:
    pezzi = re.split(r"[\\/]+", str(v["comando"]).replace('"', " "))[:-1]
    return [p.strip() for p in pezzi if p.strip() and not _DI_TUTTI_I_PERCORSI.match(p.strip()) and p.strip().lower() != chi_sono]


def _quale(chi: str, tutte: list[dict]) -> tuple[list[dict], bool]:
    """(le voci che si chiamano cosi', sono proprio loro?). Prima il nome, poi il programma che fanno partire («Note» = «NoteVerdolini.exe»), poi la sua cartella."""
    if not _nudo(chi):
        return [], False
    casa, che = Path.home().name.lower(), genere(chi)
    forse: list[dict] = []
    for voto in (lambda v: _somiglia(chi, v["nome"]), lambda v: _somiglia(chi, _programma(v)), lambda v: 2 if che and che in (genere(v["nome"]), *map(genere, _programma(v).split())) else 0,
                 lambda v: max([min(2, _somiglia(chi, c)) if _somiglia(chi, c) != 2 else 1 for c in _cartelle_di(v, casa)] or [0])):
        voti = [(voto(v), v) for v in tutte]
        if (meglio := max([n for n, _v in voti] or [0])) >= 2:
            return [v for n, v in voti if n == meglio], True
        forse = forse or [v for n, v in voti if n == 1]
    return forse, False


def _elenco(voci_: list[dict]) -> str:
    return ", ".join(dict.fromkeys(f"«{v['nome']}»" for v in voci_)) or "nessuno"


def _come_stanno(tutte: list[dict]) -> str:
    accese, spente = [v for v in tutte if v["accesa"]], [v for v in tutte if not v["accesa"]]
    return f"Quando si accende il computer partono da soli: {_elenco(accese)}." + (f" Spenti: {_elenco(spente)}." if spente else "")


def _da_aggiungere(chi: str) -> Path | None:
    """«Fai partire Spotify quando accendo il computer», e fra quelli che partono non c'e': la sua icona, fra i programmi installati. None = non c'e', o sono piu' d'uno."""
    if WINDOWS:
        dove, che = [Path(os.environ[v]) / "Microsoft/Windows/Start Menu/Programs" for v in ("APPDATA", "PROGRAMDATA") if os.environ.get(v)], "**/*.lnk"
    elif SU_MAC:
        dove, che = [Path("/Applications"), Path.home() / "Applications", Path("/System/Applications")], "*.app"
    else:
        dove, che = [Path(d) / "applications" for d in (Path.home() / ".local/share", "/usr/local/share", "/usr/share", "/var/lib/flatpak/exports/share", "/var/lib/snapd/desktop")], "*.desktop"
    trovati: dict[str, Path] = {}
    for d in dove:
        with contextlib.suppress(OSError):
            for x in d.glob(che):
                if WINDOWS and "startup" in (p.lower() for p in x.parts):
                    continue
                nome = x.stem if WINDOWS or SU_MAC else _righe_desktop(x.read_text(encoding="utf-8", errors="replace")).get("Name", x.stem)
                trovati.setdefault(nome, x)
    if re.search(r"(?i)disinstall|uninstall", chi):
        return None
    stretto = _nudo(chi)
    if uguali := [x for n, x in trovati.items() if _nudo(n) == stretto]:
        return uguali[0]
    simili = [x for n, x in trovati.items() if _somiglia(chi, n) == 2 and not re.search(r"(?i)uninstall|disinstall|help|guida|readme", n)]
    return simili[0] if len(simili) == 1 else None


def _aggiungi(x: Path) -> str:
    """Come si fa a mano: la sua icona fra quelle dell'esecuzione automatica. Torna il nome della voce."""
    if SU_MAC:
        _sistema_mac("make login item at end with properties {path:(item 1 of a), hidden:false}", dati=(str(x),))
        return x.stem
    d = _cartelle_avvio()[0][0] if WINDOWS else _cartelle_linux()[0]
    d.mkdir(parents=True, exist_ok=True)
    if WINDOWS:
        shutil.copyfile(x, d / x.name)
        return x.stem
    _cambia_linux({"cambia": (x, d / x.name)}, True)
    return _righe_desktop(x.read_text(encoding="utf-8", errors="replace")).get("Name", x.stem)


def _una(chi: str, accesa: bool, tutte: list[dict]) -> tuple[str, str]:
    """(«si», «gia'» o «no», che cosa dire)"""
    quali, certe = _quale(chi, tutte)
    if not certe and accesa and (x := _da_aggiungere(chi)):
        try:
            nome = _aggiungi(x)
        except OSError as exc:
            raise _errore(f"Il computer non me lo lascia fare: {exc.strerror or exc}. Si cambia da {DOVE}.") from exc
        if any(v["accesa"] for v in voci() if _nudo(v["nome"]) == _nudo(nome)):
            return "si", f"Fatto, riletto: quando si accende il computer «{nome}» adesso parte da solo."
        return "no", f"NON FATTO: «{nome}» non parte ancora da solo: il computer non l'ha preso. Si cambia da {DOVE}."
    if not quali:
        come = (" Se parte lo stesso lo decide lui, dalle sue impostazioni («Avvia all'accensione»), o un'attivita' pianificata: apri il programma e guarda li'." if not accesa
                else " Si accende dalle sue impostazioni («Avvia all'accensione»): apri il programma e guarda li'.")
        return "no", f"NON FATTO: fra i programmi che partono da soli non c'e' «{chi}»." + come
    if len({piatto(v["nome"]) for v in quali}) > 1:
        return "no", f"NON FATTO: «{chi}» puo' essere {_elenco(quali)}. Di' quale, col nome intero."
    if not certe:
        return "no", f"NON FATTO: «{chi}» non c'e', c'e' «{quali[0]['nome']}». Se e' quello che vuole l'utente ripeti con quel nome intero, se no digli che «{chi}» non parte da solo."
    nome = quali[0]["nome"]
    if all(v["accesa"] == accesa for v in quali):
        return "gia", f"Era gia' cosi': «{nome}» {'parte' if accesa else 'non parte'} da solo quando si accende il computer."
    negati = []
    for v in quali:
        if v["accesa"] != accesa:
            try:
                _cambia(v, accesa)
            except PermissionError:
                negati.append(v)
            except OSError as exc:
                raise _errore(f"Il computer non me lo lascia fare: {exc.strerror or exc}. Si cambia da {DOVE}.") from exc
    dopo = [v for v in voci() if any(v["nome"] == q["nome"] and v["comando"] == q["comando"] for q in quali)]   # proprio quelle: su un Mac «Dropbox» tolto passava per acceso, con «Dropbox Helper» li' accanto
    riuscito = not any(v["accesa"] for v in dopo) if not accesa else any(v["accesa"] for v in dopo)
    if not riuscito:
        perche = "lo ha messo l'amministratore per tutti gli utenti, e da qui non ho il permesso" if negati or any(v["tutti"] for v in quali) else "il computer non l'ha preso"
        return "no", f"NON FATTO: «{nome}» {'parte ancora' if not accesa else 'non parte ancora'} da solo: {perche}. Si cambia da {DOVE}" + (" (pc_apri «ms-settings:startupapps», poi l'interruttore accanto al nome)." if WINDOWS else ".")
    attento = " E' un programma del computer: se dopo manca qualcosa (l'audio, i tasti, la protezione) si rimette allo stesso modo." if not accesa and _DEL_COMPUTER.search(nome + " " + quali[0]["comando"]) else ""
    return "si", f"Fatto, riletto: quando si accende il computer «{nome}» {'parte' if accesa else 'da adesso non parte'} da solo." + ("" if accesa else " Il programma c'e' ancora, e se adesso e' aperto resta aperto.") + attento


def avvio(valore=None) -> dict:
    """«togli Spotify» lo spegne, «metti Spotify» lo riaccende (o lo aggiunge), senza niente dice quali sono."""
    tutte, (accesa, chi) = voci(), _capisci(valore)
    intero = " ".join(str(valore or "").split())
    if accesa is not None and any(_nudo(v["nome"]) == _nudo(intero) for v in tutte):   # «Stop Motion Studio» e' un programma, non un ordine
        accesa, chi = None, intero
    if accesa is None:
        if not chi or piatto(chi) in ("tutti", "tutto", "elenco", "lista", "leggi", "quali", "all", "list"):
            return {"testo": _come_stanno(tutte)}
        quali, _certe = _quale(re.sub(r"(?i)\s+(?:parte|si apre|starts?|opens?)$", "", chi), tutte)
        if len({piatto(v["nome"]) for v in quali}) != 1:
            return {"testo": (f"«{chi}» puo' essere {_elenco(quali)}. " if quali else f"Fra i programmi che partono da soli non c'e' «{chi}». ") + _come_stanno(tutte)}
        nome = quali[0]["nome"]
        return {"testo": f"«{nome}» {'parte da solo' if any(v['accesa'] for v in quali) else 'non parte da solo'} quando si accende il computer. Per cambiarlo: valore «togli {nome}» o «metti {nome}»."}
    if not chi or _TUTTI.match(chi) or _TRANNE.search(f" {chi} "):   # «togli tutto tranne OneDrive»: mai a indovinare, il contrario di quello che vuole e' a un passo
        return {"testo": f"NON FATTO: qui si dice il nome, uno o piu' d'uno separati da virgole («{'metti' if accesa else 'togli'} Spotify, Skype»). " + _come_stanno(tutte)}
    if re.search(r"(?i)\b(?:non|not)\b", chi) and not _quale(chi, tutte)[1]:   # «metti Skype non partisse piu'»: acceso o spento?
        return {"testo": f"NON FATTO: non si capisce se «{chi}» va tolto o messo. Scrivi soltanto «togli» o «metti» e il nome del programma. " + _come_stanno(tutte)}
    nomi = [chi] if any(_nudo(v["nome"]) == _nudo(chi) for v in tutte) else [n for n in _ALTRI.split(chi) if n.strip() and not _RESTA.match(n.strip())] or [chi]
    esiti = [_una(n.strip(), accesa, tutte) for n in nomi[:12]]
    detto = " ".join(t for _e, t in sorted(esiti, key=lambda e: e[0] != "no"))
    return {"testo": f"{detto} {_come_stanno(voci())}", **({"gia": True} if all(e == "gia" for e, _t in esiti) else {})}
