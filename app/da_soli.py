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
import struct
import subprocess
import sys
import time
from pathlib import Path

from .programmi import piatto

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


def _di_linux() -> list[dict]:
    viste: dict[str, dict] = {}
    sua, *altre = _cartelle_linux()
    for d in (sua, *altre):
        with contextlib.suppress(OSError):
            for x in sorted(d.glob("*.desktop")):
                if x.name in viste:   # quella dell'utente vince su quella del sistema con lo stesso nome
                    continue
                righe = dict(re.findall(r"^([A-Za-z-]+(?:\[\w+\])?)\s*=\s*(.*?)\s*$", x.read_text(encoding="utf-8", errors="replace"), re.M))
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
    testo = re.sub(r"^(?:Hidden|X-GNOME-Autostart-enabled)\s*=.*\n?", "", testo, flags=re.M)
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


_NO = (r"tog(?:li|liere|lilo|lila)|spegn\w*|spent[oa]|disattiv\w*|disabilit\w*|elimin\w*|rimuov\w*|lev[ao]\w*|ferm[ao]\w*|blocc[ao]\w*|no|off|mai|non|stop|disable\w*|remove|turn off|delete|deaktiv\w*|ausschalt\w*|désactiv\w*|"
       r"quit[ae]\w*|desactiv\w*|desativ\w*|false|0")
_SI = (r"rimett\w*|metti\w*|accend\w*|acces[oa]|riaccend\w*|attiv\w*|riattiv\w*|abilit\w*|riabilit\w*|aggiung\w*|si|sì|on|enable\w*|add|turn on|aktivier\w*|einschalt\w*|activ\w*|ativ\w*|true|1")
_COMANDO = re.compile(rf"(?i)^\W{{0,6}}(?:(?P<no>{_NO})|(?P<si>{_SI}))(?!\w)[\s:=,«\"“'-]{{0,6}}(?P<chi>.{{0,120}}?)[»\"”'\s.]{{0,6}}$|"
                      rf"^\W{{0,6}}(?P<chi2>.{{1,120}}?)[»\"”']?\s{{0,3}}[:=,\s-]\s{{0,3}}(?:(?P<no2>{_NO})|(?P<si2>{_SI}))\W{{0,6}}$")
_IN_PIU = re.compile(r"(?i)\b(?:dall['’]avvio(?: automatico)?|all['’](?:avvio|accensione)|dall['’]accensione|da solo|da sola|da soli|from (?:the )?start-?up|at start-?up|automatic\w*|di windows|programma|app|applicazione)\b")
# Quelli di Windows e del computer: spegnerli puo' togliere qualcosa che serve (l'antivirus, i tasti del portatile). Si puo', ma si dice.
_DEL_COMPUTER = re.compile(r"(?i)securityhealth|windows ?defender|antivirus|realtek|\brtk|synaptics|touchpad|\belan\b|igfx|intel|nvidia|amd|bluetooth|audio|hotkey|\bvantage\b|bitlocker|vpn|jack")


def cambia(valore) -> bool:
    """«togli Spotify» cambia, «Spotify» e niente leggono."""
    return bool(_COMANDO.match(_IN_PIU.sub(" ", str(valore or "")).strip()))


# «Quando accendo il computer si apre sempre da solo Note Verdolini. Non voglio piu' che lo faccia.»
_PC = r"(?:(?:il|la|lo|l['’]|un|the|my|this|el|mi|la|le|mon|den|meinen|o|meu|quest[oa])\s?)?(?:computer|pc|mac|macbook|portatile|windows|laptop|ordenador|ordinateur|rechner|computador)"
_ALL_AVVIO = (r"(?:(?:ogni volta |tutte le volte )?(?:quando|appena|che)\s+(?:accendo|avvio|apro|riavvio|si accende|si avvia|parte)\s+" + _PC + r"|all['’](?:avvio|accensione)(?:\s+(?:di\s+|del\s+)?" + _PC + r")?|dall['’](?:avvio|accensione)(?: automatic[oa])?(?:\s+(?:di\s+|del\s+)?" + _PC + r")?|"
              r"(?:every time |whenever |when |as soon as )(?:i\s+)?(?:turn on|switch on|start|boot|open|power on)\s+(?:up\s+)?" + _PC + r"|(?:at|on|from) (?:start-?up|boot|login)|" + r"(?:when )?" + _PC + r" (?:starts|boots)(?: up)?)")
_NOME = r"[«\"“']?(?P<chi>[^\W_][^.,;:!?«»\"“”\n]{1,48}?)[»\"”']?"
_SEMPRE = r"(?:\s+(?:sempre|ogni volta|subito|anche|da sol[oaie]|automaticamente|in automatico|always|automatically|by itself|on its own)){0,3}"
_PARTE = r"(?:si apr(?:e|ono)|si avvi(?:a|ano)|part(?:e|ono)|si accend(?:e|ono)|compar(?:e|ono)|opens?|starts?|launch(?:es)?|runs?|pops up)"
_APRE = (re.compile(rf"\b{_ALL_AVVIO},?\s+(?:mi\s+)?{_PARTE}{_SEMPRE}\s+(?:il programma |l['’]app |the app )?{_NOME}(?=\s*(?:[.,;:!?\n]|$|\s(?:e|ed|ma|anche|sempre|da sol[oa]|and|but|che)\b))", re.I),
         re.compile(rf"(?:^|[.;:!?\n]\s*|\b(?:che|ma|e|that|but|and)\s+)(?:il programma |l['’]app |the app )?{_NOME}\s+(?:mi\s+)?(?:{_PARTE}|part[ae]|si apra|si avvii){_SEMPRE}\s+{_ALL_AVVIO}", re.I),
         re.compile(rf"\b(?:tog(?:li|liere|limi)|lev[ao]|levami|disattiv[ao]|disabilit[ao]|elimin[ao]|rimuov[io]|non (?:far(?:e)? )?(?:partire|aprire|avviare)|remove|disable|stop|quita|enl[èe]ve|entferne)\s+(?:il programma |l['’]app |the app )?{_NOME}(?:\s+from (?:starting|opening|launching)(?: up)?)?{_SEMPRE}\s+{_ALL_AVVIO}", re.I))
_FA_PARTIRE = re.compile(rf"\b(?:fa(?:i|mmi|re)? (?:partire|aprire|avviare)|metti(?:mi)?|aggiungi|rimetti|voglio che|vorrei che|make|add)\s+(?:il programma |l['’]app |the app )?{_NOME}(?:\s+(?:si apra|parta|si avvii|start|open|to))?{_SEMPRE}\s+{_ALL_AVVIO}", re.I)
_BASTA = re.compile(r"\bnon (?:lo |la |li |le )?(?:voglio|vorrei|deve|devono|mi serve|farl[oa]|far(?:e)?)\b|\btog|\blev[ao]|\bdisattiv|\bdisabilit|\bsmett|\bbasta\b|\bevit|\bimpedi|\belimin|\brimuov|\bspegn|\bferma|\bstop|\bdon['’]?t want|\bdisable|\bremove|\bprevent|"
                    r"\bfastid|\bquita|\benl[èe]v|\bentfern", re.I)
_QUALI = re.compile(rf"\b(?:quali|che|elenc\w+|which|what|list|show)\b[^.!?\n]{{0,40}}\b(?:programm\w+|app\w*|cose|programs?|things)\b[^.!?\n]{{0,40}}(?:{_ALL_AVVIO}|da sol[ie]\b)", re.I)
_GENERICO = re.compile(r"(?i)^(?:un[a']? ?|il |la |a |the )?(?:strana? |nuova? )?(?:pagina|finestra|sito|schermata|cosa|scritta|window|page|site)\b|^(?:il |lo |la |le |i |gli |un |una |the |a |an |questo |quel |quello |tutto |tutti |lui |it |this |that |everything |programmi?|app|qualcosa|niente|lento|lentamente|jack)\b.{0,3}$|^(?:lent|tropp[oaie]|molt[oaie]|tant[oaie]|altr[oaie]|male|bene|piano|tardi|subito|too many|many|lots)\b|^(?:tropp|molt|tant|lent)")


def pronta(chiesto) -> str:
    """La chiamata gia' scritta, da dare insieme alla richiesta. "" = non parla di questo, o il nome non si capisce."""
    testo = " ".join(chiesto[:1500].split()) if isinstance(chiesto, str) else ""
    m = _FA_PARTIRE.search(testo) if testo and not _BASTA.search(testo) else None
    verbo = "metti"
    if not m and testo and _BASTA.search(testo):
        m, verbo = next((x for come in _APRE if (x := come.search(testo))), None), "togli"
    chi = re.sub(r"(?i)^(?:sempre|anche|da solo|da sola|always)\s+", "", re.split(r"(?i)\b(?:che|that)\s+", m["chi"].strip())[-1]) if m else ""
    if not chi or _GENERICO.search(chi) or len(chi.split()) > 6:
        if testo and _QUALI.search(testo) or m:   # «quali programmi si aprono da soli?», «si apre una pagina strana»: prima si guarda chi parte
            return 'quali programmi partono da soli all\'accensione lo dice una chiamata: pc_impostazioni con {"cosa": "avvio"}. Per toglierne uno: valore «togli» e il suo nome.'
        return ""
    chiama = json.dumps({"cosa": "avvio", "valore": f"{verbo} {chi}"}, ensure_ascii=False)
    return f"si fa con una chiamata: pc_impostazioni con {chiama}. Il programma resta installato, e gli altri che partono da soli non si toccano: niente registro di sistema, niente Gestione attivita'."


def _quale(chi: str, tutte: list[dict]) -> list[dict]:
    """Le voci che si chiamano cosi': prima il nome uguale, poi quello che lo contiene, poi il programma che fanno partire («Note» = «NoteVerdolini.exe»)."""
    n = piatto(chi)
    stretto = re.sub(r"[^\w]+", "", n)
    if not stretto:
        return []
    nudo = lambda t: re.sub(r"[^\w]+", "", piatto(t))  # noqa: E731
    parole = [p for p in re.findall(r"[^\W_]+", n) if len(p) > 1]
    for prova in (lambda v: nudo(v["nome"]) == stretto, lambda v: stretto in nudo(v["nome"]) or len(nudo(v["nome"])) > 3 and nudo(v["nome"]) in stretto, lambda v: parole and all(p in nudo(v["nome"] + " " + v["comando"]) for p in parole)):
        if trovate := [v for v in tutte if prova(v)]:
            return trovate
    return []


def _elenco(voci_: list[dict]) -> str:
    return ", ".join(dict.fromkeys(f"«{v['nome']}»" for v in voci_)) or "nessuno"


def _come_stanno(tutte: list[dict]) -> str:
    accese, spente = [v for v in tutte if v["accesa"]], [v for v in tutte if not v["accesa"]]
    return f"Quando si accende il computer partono da soli: {_elenco(accese)}." + (f" Spenti: {_elenco(spente)}." if spente else "")


def avvio(valore=None) -> dict:
    """«togli Spotify» lo spegne, «metti Spotify» lo riaccende, senza niente dice quali sono."""
    detto = _IN_PIU.sub(" ", str(valore or "")).strip()
    tutte = voci()
    if not detto or piatto(detto) in ("tutti", "elenco", "lista", "leggi", "all", "list"):
        return {"testo": _come_stanno(tutte)}
    m = _COMANDO.match(detto)
    chi = ((m["chi"] or m["chi2"]) if m else detto).strip(" «»\"“”'")
    accesa = None if not m else bool(m["si"] or m["si2"])
    quali = _quale(chi, tutte)
    if not quali:
        return {"testo": f"NON FATTO: fra i programmi che partono da soli non c'e' «{chi}». " + _come_stanno(tutte) + " Se parte lo stesso lo decide lui, dalle sue impostazioni («Avvia all'accensione»), "
                         "o un'attivita' pianificata: apri il programma e guarda li'."}
    if len({piatto(v["nome"]) for v in quali}) > 1:
        return {"testo": f"NON FATTO: «{chi}» puo' essere {_elenco(quali)}. Di' quale, col nome intero."}
    nome = quali[0]["nome"]
    if accesa is None:
        return {"testo": f"«{nome}» {'parte da solo' if any(v['accesa'] for v in quali) else 'non parte da solo'} quando si accende il computer. Per cambiarlo: valore «togli {nome}» o «metti {nome}»."}
    if all(v["accesa"] == accesa for v in quali):
        return {"testo": f"Era gia' cosi': «{nome}» {'parte' if accesa else 'non parte'} da solo quando si accende il computer. " + _come_stanno(tutte), "gia": True}
    negati = []
    for v in quali:
        if v["accesa"] != accesa:
            try:
                _cambia(v, accesa)
            except PermissionError:
                negati.append(v)
            except OSError as exc:
                raise _errore(f"Il computer non me lo lascia fare: {exc.strerror or exc}. Si cambia da {DOVE}.") from exc
    dopo = _quale(nome, voci())
    riuscito = not any(v["accesa"] for v in dopo) if not accesa else any(v["accesa"] for v in dopo)
    if not riuscito:
        perche = "lo ha messo l'amministratore per tutti gli utenti, e da qui non ho il permesso" if negati or any(v["tutti"] for v in quali) else "il computer non l'ha preso"
        return {"testo": f"NON FATTO: «{nome}» {'parte ancora' if not accesa else 'non parte ancora'} da solo: {perche}. Si cambia da {DOVE}" + (" (pc_apri «ms-settings:startupapps», poi l'interruttore accanto al nome)." if WINDOWS else ".")}
    attento = " E' un programma del computer: se dopo manca qualcosa (l'audio, i tasti, la protezione) si rimette allo stesso modo." if not accesa and _DEL_COMPUTER.search(nome + " " + quali[0]["comando"]) else ""
    return {"testo": (f"Fatto, riletto: quando si accende il computer «{nome}» {'parte' if accesa else 'da adesso non parte'} da solo." + ("" if accesa else " Il programma c'e' ancora, e se adesso e' aperto resta aperto.") + attento
                      + " " + _come_stanno(voci()))}
