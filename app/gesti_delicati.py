"""I gesti sullo schermo che valgono piu' di un clic: aprire un terminale, scriverci, premere un pulsante che paga (23/12/2026).

Lo stesso elenco serve due volte. Il server (ai_router) decide prima di mandare il gesto e, se serve, chiede all'utente; il PC
(pc_schermo, pc_browser, pc_strumenti) ricontrolla guardando la finestra vera, perche' il server sa solo quello che Jack gli ha
detto: un terminale gia' aperto dall'utente, o un pulsante cliccato con le coordinate, li vede solo il PC.
I pulsanti che pagano sono in chi_paga.py.
"""
from __future__ import annotations

import os
import re
import unicodedata

from . import parole_pc
from .chi_paga import IL_BROWSER_DI_JACK, NON_PAGO, dice_di_pagare, domanda_di_soldi, e_un_browser, paga, verso_la_biglietteria  # noqa: F401

# ------------------------------------------------------------------ i programmi da cui si comanda il PC

_ESEGUIBILE = r"\.(?:exe|com|bat|cmd|lnk|app|msc|cpl)"
_TERMINALI = re.compile(
    r"(?i)(?:cmd|command|conhost|openconsole|powershell|powershell_ise|pwsh|wt|windowsterminal|windows terminal(?: preview)?|terminale?|"
    r"wsl|bash|sh|zsh|fish|ubuntu(?:[ -]?\d\d\.?\d\d(?:\.\d+)?(?: lts)?)?|debian|kali[- ]linux|git[- ](?:bash|cmd)|mintty|msys2?|cygwin.*|cmder|conemu(?:64)?|alacritty|kitty|ghostty|"
    r"wezterm(?:-gui)?|hyper|tabby|warp|putty|mobaxterm|securecrt|iterm2?|konsole|yakuake|guake|tilda|tilix|terminator|terminology|ptyxis|kgx|foot(?:client)?|"
    r"st|dash|ksh|t?csh|u?rxvt(?:-unicode)?|x-terminal-emulator|cool-retro-term|(?:gnome )?console|"
    r"(?:org\.)?(?:gnome|xfce4?|mate|lx|q|deepin|cosmic|x|ux|elementary|io\.elementary|root)?[ .-]?term(?:inale?)?(?:[ -]emulator)?|"
    r"eingabeaufforderung|invite de commandes|símbolo del sistema|prompt de comando|linha de comandos|opdrachtprompt|kommandotolken|wiersz polecenia|příkazový řádek|"
    r"príkazový riadok|parancssor|komut istemi|командная строка|командний рядок|команден ред|терминал|термінал|τερματικό|终端|終端機|命令提示符|命令提示字元|端末|ターミナル|コマンド ?プロンプト|터미널|명령 프롬프트|"
    r"regedit|regedt32|editor del registro(?: di sistema)?|registry editor|mmc|msconfig|taskschd|utilit[aà] di pianificazione|task scheduler|"
    r"services|gpedit|compmgmt|secpol|lusrmgr|wscript|cscript|mshta|rundll32|regsvr32|msiexec|osascript|script editor|editor script|"
    r"python[\d.]*w?|py|idle|node|esegui|run)")
_NOME_DA_TERMINALE = re.compile(
    r"(?i)\b(?:command (?:prompt|line)|prompt(?: dei comandi)?|powershell|python \d[\d.]*(?! (?:module )?(?:docs|manuals?|documentation))|idle \(|terminale?)\b|\bnode\.js\b|\bbash\b")
_ARGOMENTI = re.compile(r'^\s*"?(.+?' + _ESEGUIBILE + r')(?:"|\s|$)', re.I)
_ALTRO_FILE = re.compile(r"\.\w{1,8}$")


def _e_uno_di(quali: re.Pattern, testo: str) -> bool:
    """Il nome, il percorso intero, o il comando con le sue opzioni, e' uno di questi programmi?"""
    m = _ARGOMENTI.match(testo)
    for nome in {testo, testo.split(" ", 1)[0], *([m[1]] if m else [])}:
        ultimo = re.split(r"[\\/]", nome.strip("\"' "))[-1].strip()
        senza = re.sub(_ESEGUIBILE + "$", "", ultimo, flags=re.I)
        # «python corso» e' una ricerca, non il terminale: la prima parola da sola conta solo se dopo ci sono delle opzioni
        if quali.fullmatch(senza) and (nome == testo or senza != ultimo or re.search(r"\s[-/]", testo)):
            return True
    return False


def _pulita(cosa: str) -> str:
    """Il comando com'e' davvero: Windows non guarda gli accenti circonflessi, gli «a capo» e la chiocciola davanti, e legge anche le lettere larghe."""
    t = "".join(c for c in unicodedata.normalize("NFKC", str(cosa or "")) if unicodedata.category(c) != "Cf")
    return " ".join(t.replace("^", "").split()).strip("\"' ").lstrip("@( ").rstrip(",;) ")


# Comandi che non aprono niente: appena partono chiudono la sessione, spengono il computer o i programmi aperti.
_SUBITO = re.compile(r"(?i)(?:logoff|tsdiscon|shutdown|slidetoshutdown|systemreset|bootim|reboot|poweroff|halt|init|telinit|systemctl|loginctl|pm-(?:suspend|hibernate)|systemd-\w+|"
                     r"xkill|killall5?|pkill|kill|taskkill|tskill|format|diskpart|wipefs|mkfs(?:\.\w+)?|gnome-session-quit|xfce4-session-logout|mate-session-save|cinnamon-session-quit)")


def fa_subito(cosa: str) -> bool:
    return _e_uno_di(_SUBITO, _pulita(cosa))


def apre_terminale(cosa: str) -> bool:
    """«cmd», «Windows PowerShell», «Anaconda Prompt», ma anche il percorso intero di cmd.exe e «powershell» con le sue opzioni."""
    testo = _pulita(cosa)
    if not testo or re.match(r"(?i)https?://", testo):
        return False
    if re.fullmatch(r"[^\\/]{1,80}", testo) and re.search(r"[&|;]", testo) and any(_e_uno_di(_TERMINALI, p.strip()) for p in re.split(r"[&|;]+", testo) if p.strip().lower() not in ("", "command")):
        return True  # «cmd&calc»: due comandi in uno
    if _e_uno_di(_TERMINALI, testo):
        return True
    if re.search(r"[\\/]", testo) or len(testo) > 60:
        return False
    return bool(_NOME_DA_TERMINALE.search(testo)) and not _ALTRO_FILE.search(testo)


# I programmi di Windows che, con dietro qualcosa, fanno quello che gli si dice: vale come un comando dato in un terminale.
_CON_ARGOMENTI = (r"powershell|powershell_ise|pwsh|wscript|cscript|mshta|rundll32|regsvr32|msiexec|certutil|bitsadmin|schtasks|wmic|osascript|wsl|bash|sh|zsh|pyw?|ipython|npx|regedit|regedt32|"
                  r"taskkill|tskill|tsdiscon|logoff|forfiles|conhost|openconsole|curl|wget|ssh|sftp|tftp|telnet|netsh|winget|choco|scoop|diskpart|bcdedit|cipher|takeown|icacls|cacls|attrib|"
                  r"pcalua|runas|psexec|wt|extrac32|robocopy|xcopy|vssadmin|wbadmin|wevtutil|fsutil|manage-bde|odbcconf|msdt|presentationhost|installutil|regasm|regsvcs|msbuild|csc|cmstp|dism|sfc|setx|"
                  r"adb|fastboot|nslookup|sudo")
# Queste sono anche parole di tutti i giorni («net», «format», «python»): contano con un'opzione, un percorso, uno script o il loro sottocomando.
_ANCHE_PAROLE = (r"at|reg|scp|shutdown|control|convert|expand|find|format|net1?|label|replace|sort|copy|move|del|erase|query|print|chkdsk|subst|sc|hh|tar|ftp|python[\d.]*w?|node|deno|bun|npm|perl|ruby|php|lua|"
                 r"javaw?|git|docker|kubectl")
_LANCIA = re.compile(
    r"(?i)^[\"']?(?:[^\s\"']*[\\/])?(?:cmd(?:\.exe)?[\"']?\s*/|"
    rf"(?:{_CON_ARGOMENTI})(?:\.exe)?[\"']?\s+\S|(?:{_ANCHE_PAROLE})(?:\.(?:exe|com))?[\"']?\s+(?:[\"']?(?:[-/]\w|\S*[\\:]|\S+\.(?:pyw?|[cm]?js|jar|rb|pl|php|lua|sh|ps1|chm|zip|tar|tgz)\b)|"
    r"(?:user|use|localgroup|share|stop|start|session|view|create|config|delete|run|install|exec|clone|add|import|export|load|unload|restore|save)\b|\S+\s+\S+@\S+:))|"
    r"^[\"']?(?:\\\\[\w.-]+\\|[a-z]:\\[^\"']*\.(?:exe|com|bat|cmd|ps1|vbs|js|hta|msi|scr|lnk)\b)")
_APRE_ALTRO = re.compile(r"(?i)^[\"']?(?:[^\s\"']*[\\/])?(?:explorer|start)(?:\.exe)?[\"']?\s+(?:/\w+,?\s*)*(\S.*)$")   # «explorer x», «start x» aprono x


def lancia_comando(testo: str) -> bool:
    """Scritto nel menu Start, nella barra di Esplora file o in «Esegui» fa partire un programma: vale come un comando."""
    t = _pulita(testo)
    altro = _APRE_ALTRO.match(t)
    return parte_da_solo(altro[1]) or rete_sconosciuta(altro[1]) if altro else bool(_LANCIA.match(t))


# Nella barra di Esplora file (e in Start) anche il solo nome di un programma lo fa partire. «.com» no: di solito e' un sito.
_SOLO_IL_NOME = re.compile(r"(?i)^\s*[\"']?[^\\/:*?\"<>|\r\n]{1,120}\.(?:exe|bat|cmd|ps1|vbs|vbe|js|jse|wsf|hta|msi|scr|pif|lnk|reg|msc|cpl)[\"']?\s*$")


def solo_un_programma(testo: str) -> bool:
    return bool(_SOLO_IL_NOME.match(str(testo or "")))


def parte_da_solo(testo: str) -> bool:
    """Scritto li' e dato Invio, parte come un comando? Un terminale per nome, un programma, un comando con le sue opzioni, un indirizzo che non e' un
    sito ne' una cartella («shell:...», «%ComSpec%»). Quello che si cerca e una cartella no."""
    t = _pulita(testo)
    if not t or re.match(r"(?i)https?://", t):
        return False
    if lancia_comando(t) or solo_un_programma(t) or apre_terminale(t) or fa_subito(t) or _variabile_strana(t, False):
        return True
    schema = _SCHEMA.match(t)  # «tipo:documento» e' una ricerca
    return bool(schema and (re.match(r"(?i)(?:shell|search-ms|ms-[\w-]+|res|mk|mhtml|jar)$", schema[1]) or "://" in t and schema[1].lower() != "file") and not indirizzo_tranquillo(t))


# Il riquadro del terminale dentro un editor di codice, come lo chiama VS Code in ogni lingua («Terminale 1, powershell»).
_TERMINALE_IN = (r"(?:terminale?|terminál|терминал|термінал|терминалът|τερματικό|ターミナル|终端|終端機|터미널|טרמינל|מסוף|الطرفية|المحطة الطرفية|टर्मिनल|เทอร์มินัล|"
                 r"developer (?:powershell|command prompt)|package manager console|console di gestione pacchetti)")
_CAMPO_TERMINALE = re.compile(rf"(?i)^\W*{_TERMINALE_IN}\s*(?:\d+(?:\W*$|\s*[,、，])|input\b)")
_PROPRIO_TERMINALE = re.compile(rf"(?i)^\W*{_TERMINALE_IN}\W*$")


def campo_di_terminale(nome: str, editor: bool = False) -> bool:
    """«Terminale 1, powershell» si'; «Terminale POS», «Terminal di partenza» e «terminal.py» no. editor: siamo in un editor di codice, e li' basta «Terminale»."""
    nome = str(nome or "")
    return bool(_CAMPO_TERMINALE.match(nome) or editor and _PROPRIO_TERMINALE.match(nome))


# ------------------------------------------------------------------ i tasti

_FINESTRE = {"win", "windows", "winleft", "winright", "super", "cmd", "command", "meta"}
_CON_ALTRI = _FINESTRE | {"ctrl", "control", "ctrlleft", "ctrlright", "shift", "shiftleft", "shiftright", "maiusc", "alt", "altleft", "altright", "altgr", "option", "optionleft", "optionright", "fn"}
_SPOSTANO = {"volumeup", "volumedown", "volumemute", "nexttrack", "prevtrack", "playpause", "tab", "su", "giu", "giù", "sinistra", "destra", "up", "down", "left", "right", "home", "inizio", "end", "fine", "pageup", "pagedown", "pgup", "pgdn", "pagsu", "paggiu", "backspace",
             "canc", "delete", "del", "elimina", "esc", "escape"}
_INVIO = {"invio", "enter", "return"}
UN_TASTO = ("NON FATTO: un tasto alla volta. «{tasti}» in un colpo solo ne preme piu' d'uno e non si vede che cosa succede in mezzo: per piu' tasti di fila usa pc_passi, un gesto "
            "per tasto; per scrivere usa pc_scrivi_testo.")


def tasti_di(tasti: str) -> list[str]:
    """Il PC li legge separati da «+» o da uno spazio: «win r» e' «win+r»."""
    return [x for x in re.split(r"[+\s]+", str(tasti or "").lower()) if x]


def un_tasto(quali: list[str]) -> bool:
    """Una combinazione vera: i tasti che si tengono premuti e uno solo che fa qualcosa. «d i r invio» e «tab spazio» sono piu' gesti insieme, e i controlli
    guardano quello che c'e' prima del primo. Le frecce e gli altri tasti che spostano si possono ripetere."""
    fanno = [t for t in quali if t not in _CON_ALTRI]
    return len(fanno) < 2 or all(t in _SPOSTANO for t in fanno)


def tasti_da_comando(tasti: str, sistema: str = "") -> str:
    """«comando»: aprono «Esegui» o il menu del terminale. «cerca»: aprono il menu Start o Spotlight, dove si scrive il nome di un programma. "": tasti
    normali. sistema: quello del PC, se si sa: sul Mac cmd+x taglia, su Windows win+x apre un menu col terminale."""
    t, s = set(tasti_di(tasti)), str(sistema or "").lower()
    tieni, altri = t & _FINESTRE, t - _FINESTRE
    if re.match(r"mac|os x|darwin", s):
        return "cerca" if tieni and altri in ({"space"}, {"spazio"}) else ""
    if tieni and altri in ({"r"}, {"x"}) or not s.startswith("win") and altri == t and t in ({"alt", "f2"}, {"ctrl", "alt", "t"}):
        return "comando"
    if tieni and altri in ({"space"}, {"spazio"}):  # cambia la lingua della tastiera; se il sistema non si sa puo' essere Spotlight
        return "" if s else "cerca"
    return "cerca" if t and (tieni and altri in (set(), {"s"}, {"q"}) or t in ({"ctrl", "esc"}, {"alt", "space"}, {"alt", "spazio"})) else ""


# Nel terminale fanno partire quello che c'e' scritto, o ci incollano gli appunti; ctrl+m, ctrl+j e ctrl+o li' valgono Invio.
_INCOLLANO = [{"ctrl", "v"}, {"shift", "insert"}, {"maiusc", "ins"}, {"shift", "ins"}, {"cmd", "v"}, {"command", "v"}, {"ctrl", "shift", "v"}, {"ctrl", "maiusc", "v"}]
_COME_INVIO = [{"ctrl", "m"}, {"ctrl", "j"}, {"ctrl", "o"}]


def e_invio(tasti: str) -> bool:
    """Invio, anche con ctrl o maiusc; con alt no: in un terminale ingrandisce la finestra."""
    t = set(tasti_di(tasti))
    return bool(t & _INVIO) and "alt" not in t


def esegue_nel_terminale(tasti: str) -> bool:
    return e_invio(tasti) or set(tasti_di(tasti)) in (*_INCOLLANO, *_COME_INVIO)


# Come Windows chiama la finestra di un terminale (vale per ogni programma che ci gira dentro) e i suoi programmi. Su Linux ogni terminale ha la
# sua classe: li riconosce il PC (linux_programmi.terminale), e li' ne vale una sola.
TERMINALE = "terminale"
_CLASSI = {"consolewindowclass", "cascadia_hosting_window_class", "mintty", "putty", "virtualconsoleclass", TERMINALE}
_PROGRAMMI = {"cmd.exe", "powershell.exe", "pwsh.exe", "powershell_ise.exe", "windowsterminal.exe", "conhost.exe", "openconsole.exe",
              "mintty.exe", "wsl.exe", "bash.exe", "putty.exe", "alacritty.exe", "wezterm-gui.exe", "hyper.exe", "tabby.exe", "warp.exe",
              "conemu.exe", "conemu64.exe", "mobaxterm.exe", "regedit.exe", "mmc.exe", "kitty.exe", "cmder.exe", "wt.exe", "rio.exe", "extraterm.exe", "securecrt.exe", "kitty_portable.exe"}
_ESEGUI = {"esegui", "run", "ausführen", "exécuter", "ejecutar", "executar", "uitvoeren", "uruchamianie", "executa", "executare", "rulare", "kör", "kjør", "kør", "suorita", "käivita", "palaist",
           "vykdyti", "spustit", "spustiť", "zaženi", "pokreni", "pokretanje", "покрени", "покретање", "изпълнение", "выполнить", "виконати", "εκτέλεση", "futtatás", "çalıştır", "jalankan", "chạy",
           "ファイル名を指定して実行", "运行", "執行", "실행", "تشغيل", "הפעלה", "เรียกใช้"}
# Dove si scrive il nome di un programma e Invio lo apre: il menu Start e quelli che ne fanno le veci, Spotlight.
# Un programmino con le sue finestre (caselle, pulsanti, menu a tendina) scritto con PowerShell: si chiama «powershell.exe», ma quello che si scrive nelle sue caselle non e' un comando.
_FINESTRE_FATTE = re.compile(r"(?i)^windowsforms10\.window\.")
_START = re.compile(r"(?i)^(?:searchhost|searchapp|searchui|startmenuexperiencehost|powertoys\.powerlauncher|microsoft\.cmdpal\.ui|flow\.launcher|wox|keypirinha(?:-x\d+)?|listary|ueli|raycast|launchy)"
                    r"(?:\.exe)?$|^(?:spotlight|alfred(?: \d)?|raycast|launchbar)$")
_MAC = {"terminal", "terminale", "iterm2", "iterm", "warp", "kitty", "alacritty", "hyper", "wezterm", "ghostty", "tabby", "rio", "script editor", "editor script", "editor di script", "automator",
        "ターミナル", "터미널", "终端", "終端機", "терминал", "термінал", "terminál", "terminaali", "pääte", "τερματικό", "מסוף", "เทอร์มินัล",
        "éditeur de script", "skripteditor", "skript-editor", "редактор скриптов", "スクリプトエディタ", "脚本编辑器", "스크립트 편집기"}


def e_start(programma: str) -> bool:
    return bool(_START.match(str(programma or "")))


def e_esegui(programma: str, classe: str = "", titolo: str = "") -> bool:
    """La finestrella «Esegui», o «Crea nuova attività» della Gestione attività: quello che ci si scrive parte."""
    p = str(programma or "").strip().lower()
    return classe == "#32770" and (p == "taskmgr.exe" or p == "explorer.exe" and str(titolo or "").strip().lower() in _ESEGUI)


def e_un_terminale(programma: str, classe: str = "", titolo: str = "", testo: str = "", invio: bool = False) -> bool:
    """La finestra davanti (programma, classe di Windows, titolo; sul Mac solo il nome dell'app) prende quello che si scrive come un
    comando? «testo»: quello che si sta per scrivere, perche' il menu Start e la barra di Esplora file eseguono solo certi testi; «invio»: si sta
    per dare Invio, e allora conta anche il solo nome di un terminale."""
    p = str(programma or "").strip().lower()
    if p in ("powershell.exe", "pwsh.exe") and _FINESTRE_FATTE.match(str(classe or "")):
        return False
    if str(classe or "").lower() in _CLASSI or p in _PROGRAMMI or p in _MAC or e_esegui(p, classe, titolo):
        return True
    return (p == "explorer.exe" or e_start(p)) and (parte_da_solo(testo) if invio else lancia_comando(testo) or solo_un_programma(testo))


# ------------------------------------------------------------------ aprire qualcosa

# File che, aperti, fanno partire del codice (Windows, Mac e Linux).
SCRIPT = (".bat", ".cmd", ".ps1", ".psm1", ".vbs", ".vbe", ".js", ".jse", ".wsf", ".wsh", ".hta", ".msi", ".msp", ".com", ".scr", ".pif", ".jar",
          ".reg", ".msc", ".cpl", ".inf", ".application", ".appref-ms", ".appinstaller", ".msix", ".msixbundle", ".appx", ".appxbundle", ".chm",
          ".url", ".iso", ".img", ".vhd", ".vhdx", ".library-ms", ".search-ms", ".settingcontent-ms", ".diagcab", ".xll", ".rdp",
          ".pyz", ".ps1xml", ".psd1", ".psc1", ".msu", ".sct", ".ahk", ".jnlp", ".scf",
          ".wsb", ".website", ".inetloc", ".fileloc", ".command", ".sh", ".pkg", ".mpkg", ".tool", ".mobileconfig", ".prefpane", ".scpt", ".workflow", ".terminal", ".desktop", ".run", ".appimage", ".deb", ".rpm", ".flatpakref", ".flatpak", ".snap")
# Documenti che si portano dietro un programma: contano solo se arrivano da fuori (pc_guardia).
CON_MACRO = (".docm", ".dotm", ".xlsm", ".xltm", ".xlam", ".xlsb", ".pptm", ".ppam", ".ppsm", ".potm", ".slk", ".iqy", ".mam", ".accdb", ".mdb", ".accde", ".accdr",
             ".mde", ".ade", ".adp", ".xla")
PROGRAMMI = (".exe", ".lnk", ".py", ".pyw", ".dmg", ".app", *SCRIPT)
_NOME_DI_PROGRAMMA = re.compile(r"(?i)[^\\/:*?\"<>|]\.(?:" + "|".join(e[1:] for e in PROGRAMMI if e not in (".lnk", ".py", ".pyw", ".app", ".url", ".js", ".com"))
                                + r")(?![\w.])")
_SCHEMA = re.compile(r"(?i)^([a-z][a-z0-9+.-]+):(?!\d)(?=\S|$)")
# Gli indirizzi che aprono un'app e basta; quelli che si possono piegare a far partire altro si chiedono sempre.
_SCHEMI_TRANQUILLI = re.compile(r"(?i)https?|mailto|tel|sms|ms-(?:settings|clock|calculator|photos|screenclip|screensketch|paint|windows-store|people|"
                                r"get-started|drive-to|walk-to)|calculator|microsoft\.windows\.camera|bing(?:maps|weather|news|sports|finance)|"
                                r"outlook(?:cal|mail)|whatsapp|spotify|msteams|zoommtg|slack|tg|discord|skype|facetime|maps|music|notes|"
                                r"x-apple\.systempreferences|itms-apps|macappstore")
# Le icone dei giochi sul desktop: aprono quel gioco e basta.
_GIOCHI = re.compile(r"(?i)steam://(?:rungameid|run|launch|nav|open)/[\w/]*|com\.epicgames\.launcher://(?:apps|store)/[\w%.-]*(?:\?action=launch(?:&silent=true)?)?|uplay://(?:launch|open)/[\w/]*|"
                     r"battlenet://\w*/?|goggalaxy://opengameview/\d+|origin2?://game/launch/?\?(?:offerids|gameids)=[\w.:-]+")
_CARTELLE_NOTE = re.compile(r"(?i)userprofile|homepath|home|appdata|localappdata|temp|tmp|programfiles(?:\(x86\))?|programdata|public|onedrive\w*|windir|systemroot|homedrive|systemdrive")


def indirizzo_tranquillo(cosa: str) -> bool:
    """Un indirizzo che apre un'app o un gioco e basta («spotify:», «steam://rungameid/730»)."""
    schema = _SCHEMA.match(cosa)
    return bool(schema and (_SCHEMI_TRANQUILLI.fullmatch(schema[1]) or _GIOCHI.fullmatch(cosa) or re.match(r"(?i)^microsoft-edge:https?://\S+$", cosa)))


def _variabile_strana(cosa: str, dollaro: bool = True) -> bool:
    """«%ComSpec%» e «$ComSpec» (per pc_apri valgono tutte e due) sono il terminale; «%USERPROFILE%» e' una cartella."""
    return any(not _CARTELLE_NOTE.fullmatch(m[1] or m[2]) for m in re.finditer(r"%([^%\s]+)%" + (r"|\$\{?([a-z_]\w*)" if dollaro else r"|(?!)(x)"), cosa, re.I))


def apertura(cosa: str, sito: bool = False) -> str:
    """Quanto e' delicato aprire questa cosa: "" = si apre e basta, «normale» = si chiede, «pericoloso» = si chiede ogni volta.
    «sito»: chi chiama ha gia' visto che e' l'indirizzo di un sito."""
    cosa = " ".join(str(cosa or "").split()).strip("\"' ")
    if not cosa or sito:
        return ""
    if apre_terminale(cosa) or fa_subito(cosa) or lancia_comando(cosa) and not re.search(r"(?i)^[a-z]:.*\.(?:exe|lnk)$", cosa) or di_rete(cosa):
        return "pericoloso"
    if _SCHEMA.match(cosa):
        return "" if indirizzo_tranquillo(cosa) else "pericoloso"
    if _variabile_strana(cosa) or cosa.lower().endswith(SCRIPT):
        return "pericoloso"
    return "normale" if cosa.lower().endswith((*PROGRAMMI, *CON_MACRO)) or re.search(r"[\\/%]", cosa) else ""


# Quello che si apre per guardarlo o ascoltarlo: non fa partire niente. (I Word e gli Excel con le macro stanno in CON_MACRO.)
DOCUMENTI = (".pdf", ".doc", ".docx", ".odt", ".rtf", ".txt", ".md", ".csv", ".tsv", ".xls", ".xlsx", ".ods", ".ppt", ".pptx", ".odp", ".pages", ".numbers", ".key", ".epub",
             ".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".tif", ".tiff", ".heic", ".heif", ".avif", ".zip", ".rar", ".7z",
             ".mp3", ".m4a", ".wav", ".flac", ".ogg", ".aac", ".wma", ".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v")


def documento(cosa: str) -> bool:
    """Un documento, una foto, un filmato, uno zip: dal nome."""
    return str(cosa or "").strip("\"' ").lower().endswith(DOCUMENTI)


def da_guardare(cosa: str) -> bool:
    """Un percorso che e' un documento o una cartella dell'utente («C:\\Users\\...\\Fatture», «Desktop/contratto.pdf»). Senza estensione dovrebbe essere una
    cartella: lo controlla il PC prima di aprirla (pc_schermo.apri)."""
    cosa = re.sub(r"(?i)^(?:%userprofile%|%homepath%|\$home)(?=[\\/])", "~", " ".join(str(cosa or "").split()).strip("\"' "))
    if not re.search(r"[\\/]", cosa) or re.search(r"[%$*?<>|]|(?:^|[\\/])\.\.(?:[\\/]|$)", cosa) or di_rete(cosa) or _SCHEMA.match(cosa):
        return False
    return documento(cosa) or not re.search(r"\.(?=[a-z0-9]*[a-z])[a-z0-9]{1,12}$", re.split(r"[\\/]", cosa.rstrip("\\/"))[-1], re.I)


def nome_di_programma(nome: str) -> bool:
    """Il nome di una riga o di un pulsante dice che e' un programma da avviare («setup.exe», «setup.exe Apri file»)?"""
    return bool(_NOME_DI_PROGRAMMA.search(str(nome or "")[:300]))


def file_scaricato(nome: str) -> str:
    """Il nome del programma, se l'etichetta e' quella di un file: «setup.exe 2,3 MB», «Foto Setup 1.2.exe Apri file». "" per una frase che ne parla
    («Come aprire setup.exe su Windows»)."""
    nome = " ".join(str(nome or "").split())[:300]
    m = _NOME_DI_PROGRAMMA.search(nome)
    if not m:
        return ""
    prima, resto = nome[:m.end()], nome[m.end():]
    return prima if " " not in prima or not resto.strip(" .,;:()-–—·") or re.match(r"\s?[,(·•–—-]|\s[\d.,]+\s?(?:[kmgt]i?b|byte)", resto, re.I) or parole_pc.AVVIA.match(resto) else ""


# ------------------------------------------------------------------ indirizzi e percorsi

def indirizzo_vietato(url: str) -> bool:
    """Nel browser di Jack solo siti: «file:» leggerebbe qualunque file del PC, gli altri comandano il browser."""
    testo = str(url or "").strip()
    m = re.match(r"(?i)^(?:view-source:\s*)*(file|javascript|data|blob|vbscript|about|chrome|edge|brave|opera|devtools|chrome-extension|filesystem|"
                 r"ftp|ms-[\w-]+|search-ms|shell|res|mhtml|intent):", testo)
    return bool(m) and testo.lower() != "about:blank" or testo.lower().startswith("view-source:")


def _senza_prefisso(percorso: str) -> str:
    """«\\\\?\\C:\\x» e' C:\\x scritto per esteso, «\\\\?\\UNC\\server\\x» un percorso di rete come gli altri."""
    p = str(percorso or "").strip().strip("\"'")[:4000]
    p = re.sub(r"(?i)^[\\/]{2}[?.][\\/]unc[\\/]", r"\\\\", p)
    return re.sub(r"(?i)^[\\/]{2}\?[\\/](?=[a-z]:)", "", p)


def di_rete(percorso: str) -> bool:
    """Un percorso di rete: gia' solo guardarlo fa bussare Windows a quel server, con le credenziali dell'utente."""
    return bool(re.match(r"(?i)^(?:[\\/]{2}|file:[\\/]{2}[^\\/])", _senza_prefisso(percorso)))


_DI_CASA = re.compile(r"(?i)(?:(?!(?:\d+|0x[\da-f]*)$)[\w-]+|(?:[\w-]+\.){1,8}(?:local|lan|home|internal|fritz\.box|home\.arpa|speedport\.ip|ts\.net)|wsl\$|wsl\.localhost|"
                      r"fritz\.(?:box|nas|repeater)|speedport\.ip|localhost|127\.[\d.]+|10\.[\d.]+|192\.168\.[\d.]+|172\.(?:1[6-9]|2\d|3[01])\.[\d.]+|169\.254\.[\d.]+|"
                      r"100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.[\d.]+)")


def rete_sconosciuta(percorso: str) -> bool:
    """Un percorso di rete verso un computer che non e' di casa: «\\\\NAS\\foto» si', un indirizzo su internet no."""
    percorso = _senza_prefisso(percorso)
    m = re.match(r"^(?:file:)?[\\/]{2}([^\\/\"']*)", percorso, re.I)
    return bool(m) and di_rete(percorso) and (len(m[1]) > 253 or not _DI_CASA.fullmatch(m[1])) and not _gia_in_uso(m[1])


def _gia_in_uso(server: str) -> bool:
    """Il server dell'azienda: questo PC ne fa parte (il suo dominio) o ne ha gia' un disco collegato. Quelle credenziali li' ci vanno gia' da sole."""
    if os.name != "nt" or not re.fullmatch(r"[\w-]+(?:\.[\w-]+)+", server):
        return False
    server, dominio = server.lower(), (os.environ.get("USERDNSDOMAIN") or "").lower()
    if dominio and server.endswith("." + dominio):
        return True
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Network") as dischi:
            for i in range(min(winreg.QueryInfoKey(dischi)[0], 26)):
                with winreg.OpenKey(dischi, winreg.EnumKey(dischi, i)) as disco:
                    dove = str(winreg.QueryValueEx(disco, "RemotePath")[0])
                    if dove.lower().startswith(f"\\\\{server}\\"):
                        return True
    except OSError:
        pass
    return False
