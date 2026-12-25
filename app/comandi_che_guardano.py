"""I comandi che guardano e basta: «quanto spazio c'e' sul disco?», «che programmi pesano?», «a che rete sono collegato?» (25/12/2026).

Per vedere com'e' messo un computer Jack usa il terminale (df, systeminfo, Get-Process…), e per ognuno chiedeva il permesso: su 95 comandi che non cambiano niente ne passavano 24. Chi li legge non sa se dire di
si', e dopo tre conferme cosi' dice di si' a tutto. Qui si riconoscono, uno per uno.

La regola e' al contrario del solito: vale solo quello che e' scritto qui, intero, con le sue opzioni. Una parola in piu' che non si conosce, un comando attaccato, una sostituzione ($(…), %VAR%, ^), un file dove
scrivere, un altro computer (\\\\server, -ComputerName) e si torna a chiedere come prima. Fuori apposta, anche se guardano: le variabili d'ambiente, gli appunti, la cronologia e le password del Wi-Fi (key=clear),
perche' ci stanno dentro le chiavi; «wmic product», che mentre elenca i programmi li ripara; quello che c'e' scritto dentro ai file, che lo decide permessi_code.py.
Le cartelle dell'utente (~/Desktop) si guardano solo quando il comando parte da li' (`in_casa`): dalla cartella di un progetto uscirne si chiede. Sta sul server e sul PC, perche' ci sta permessi_code.py."""
from __future__ import annotations

import re

_I = re.IGNORECASE
MASSIMO = 600

_CASA_SCRITTA = re.compile(r"%USERPROFILE%(?=[\\/\s\"']|$)|\$(?:env:USERPROFILE|HOME)(?=[\\/\s\"']|$)|(?<![\w/\\.~:-])(?:[a-z]:[\\/]Users[\\/]|/Users/|/home/)(?!All Users\b|\.)[\w.-]+(?=[\\/\s\"']|$)", _I)
_PEZZO_SUO = r"(?!AppData\b|Library\b)\w[\w.+-]*"
_SUA = rf"(?:~(?:[\\/]{_PEZZO_SUO})*[\\/]?(?:\*(?:\.\w{{1,5}})?)?|\"~(?:[\\/]{_PEZZO_SUO}(?: {_PEZZO_SUO})*)*[\\/]?\")"
_QUI = r"(?:\.|\./|\*|\w[\w-]*/?)"
_DISCO = r"(?:[A-Za-z]:\\?|/)"
_NOME = r"\w[\w@.:-]*"
_CHIAVI_INTERE = r"(?:Software\\(?:WOW6432Node\\)?Microsoft\\Windows\\CurrentVersion\\(?:Run|RunOnce|Uninstall|Themes(?:\\Personalize)?)|Control Panel(?:\\(?:Desktop|Mouse|Keyboard|International|Accessibility))?)"
# queste senza quello che c'e' sotto (i comandi scritti in «Esegui»), e la versione di Windows una voce per volta: li' vicino ci sono la password dell'accesso automatico e la chiave del prodotto
_CHIAVI = r"Software\\Microsoft\\Windows\\CurrentVersion\\Explorer(?:\\Advanced)?"
_VERSIONE = r"Software\\Microsoft\\Windows NT\\CurrentVersion"
# parole che non devono mai esserci: portano a chiavi, password, righe di comando intere, variabili
_MAI = re.compile(r"-delete|-exec(?!utionpolicy)|-ok\b|-fprint|digitalproduct|commandline|startinfo|environ|passw|secret|token|credential|keyprotector|recovery|productkey|licens|history|clipboard|\bkey=", _I)
_ALIAS_WMIC = r"(?:logicaldisk|diskdrive|volume|cpu|os|memorychip|memphysical|computersystem|bios|baseboard|service|printer|nic|nicconfig|startup|qfe|battery|desktopmonitor|sounddev)"
_COLONNE = r"\w+(?: ?, ?\w+){0,20}"
# ---- il comando intero: Windows (maiuscole e minuscole non contano)…
_COMANDI = [re.compile(rf"(?:{r})", _I) for r in (
    r"ipconfig(?: /all)?", r"netstat(?: -[abefnopqrsty]+)*", r"systeminfo(?: /fo (?:list|table|csv))?", r"driverquery(?: /v| /fo (?:list|table|csv))*", r"vol(?: [a-z]:)?", r"getmac(?: /v)?", r"arp -a", r"route print",
    r"quser|query (?:user|session)", r"gpresult /r", r"chkdsk(?: [a-z]:)?", r"ver|hostname", r"fsutil (?:volume diskfree [a-z]:\\?|fsinfo drives)", r"winget (?:list|--version)",
    rf"wmic {_ALIAS_WMIC}(?: where \"?[\w ='.]+\"?)? (?:get {_COLONNE}|list(?: brief| full)?)(?: /value)?", rf"wmic process(?: where \"?[\w ='.]+\"?)? (?:get {_COLONNE}|list brief)(?: /value)?",
    rf"reg query (?P<v>\"?)(?:HKCU|HKLM|HKEY_CURRENT_USER|HKEY_LOCAL_MACHINE)\\{_CHIAVI_INTERE}(?P=v)(?: /v [\w-]+| /s)?",
    rf"reg query (?P<v>\"?)(?:HKCU|HKLM|HKEY_CURRENT_USER|HKEY_LOCAL_MACHINE)\\{_CHIAVI}(?P=v)(?: /v [\w-]+)?", rf"reg query (?P<v>\"?)(?:HKLM|HKEY_LOCAL_MACHINE)\\{_VERSIONE}(?P=v) /v [\w-]+",
    r"netsh wlan show (?:interfaces?|profiles|networks(?: mode=bssid)?|drivers?|all)", r"netsh interface (?:ip |ipv4 |ipv6 )?show (?:config|interfaces?|address(?:es)?|dnsservers)", r"netsh advfirewall show (?:allprofiles|currentprofile)",
    r"powercfg (?:/|-)(?:list|l|getactivescheme|a|availablesleepstates|lastwake|waketimers|requests)", rf"sc(?:\.exe)? (?:query|qc)(?: {_NOME})?", r"schtasks /query(?: /fo (?:list|table|csv)| /v)*",
    r"date /t|time /t", r"whoami(?: /(?:all|groups|user|priv))?",
)] + [re.compile(rf"(?:{r})") for r in (   # …e Mac e Linux, dove «ps -e» elenca i programmi e «ps -E» mostra anche le loro chiavi
    r"df(?: -[hHiTkmPl]+)*(?: /| \.)?", rf"du(?: -[shckmax]+| -d ?\d| --max-depth=\d)*(?: {_QUI})?", r"uname(?: -[asnrvmpo]+)*", r"sw_vers(?: -?-\w+)?", r"system_profiler(?: SP\w{3,40}DataType)+(?: -detailLevel (?:mini|basic))?",
    r"top (?:-l ?[1-3]|-b ?n? ?[1-3]|-bn ?[1-3]|-n ?[1-3] -b)(?: -n ?\d{1,3}| -o -?%?\w+| -stats [\w,]+| -s ?0)*", r"ps(?: -[aAxufwlrmcjLTed]{1,8}| [axufwlrmcjLT]{1,6}| -e?o [\w%,=]+| --sort=-?%?\w+| -p \d+)*",
    r"lsblk(?: -[afmoSpd]+(?: [\w,]+)?)*", r"free(?: -[bkmghtl]+)*", r"uptime(?: -[ps])?", r"ifconfig(?: -a| lo| [a-z]{2,6}\d\w{0,8})?", r"ip(?: -[46]| -br| -brief| -c| -color)*(?: (?:a|addr|address|l|link|r|route|n|neigh)(?: show(?: [a-z][\w-]{1,14})?| list)?)",
    r"nmcli(?: (?:general|g)(?: status)?| (?:device|dev|d)(?: status| show(?: [a-z]\w{1,14})?| wifi(?: list)?)?| (?:connection|con|c)(?: show(?: --active)?)?| (?:radio|r)(?: (?:all|wifi|wwan))?)?", r"iwconfig|iwgetid(?: -r)?|rfkill(?: list)?",
    r"pmset -g(?: (?:batt|ps|therm|assertions|custom|cap|sched))?", r"defaults read (?:com\.apple\.(?:dock|finder|screencapture|menuextra\.clock|trackpad|driver\.\w+)|-g|NSGlobalDomain)(?: \w+)?",
    r"who|w|id|groups|arch|nproc|locale|lscpu|lsusb|lspci|lsmod|sensors|acpi(?: -[bBatV]+)?|last(?: -n? ?\d{1,3})?", r"lsb_release(?: -[aidrcs]+)?", r"xrandr(?: --query| -q| --listmonitors| --current)?", r"inxi(?: -(?!\w*[UWiwy])[A-Za-z]{1,6})?",
    r"hostnamectl(?: status)?|timedatectl(?: status| show)?|localectl(?: status)?|loginctl(?: list-sessions)?", rf"upower (?:-e|-d|-i /org/freedesktop/UPower/devices/{_NOME})",
    rf"systemctl(?: --user)? (?:status|is-active|is-enabled|list-units|list-unit-files|list-timers)(?: --(?:no-pager|all|failed|type=\w+|state=\w+))*(?: {_NOME}){{0,3}}(?: --no-pager)?",
    rf"journalctl(?: -n ?\d{{1,4}}| -u {_NOME}| -b| -k| -x?e| -p (?:\d|err|warning|crit|alert|emerg)| --no-pager)*", r"launchctl list", r"networksetup -(?:get|list)\w+(?: (?:\w+|\"\w[\w /.-]*\")){0,2}", r"scutil --(?:dns|proxy|nwi|get \w+)",
    r"diskutil (?:list|info /|info disk\d\w{0,5})", r"softwareupdate (?:-l|--list)", r"csrutil status|spctl --status|tmutil (?:status|destinationinfo|latestbackup|listbackups)", r"lpstat(?: -[aprstdvoc]+)*",
    r"(?:brew|snap|flatpak) list|apt list(?: --installed| --upgradable)?|dpkg -l|rpm -qa", r"pactl (?:info|get-default-(?:sink|source)|list(?: short)?(?: (?:sinks|sources|cards|sink-inputs))?)|wpctl status",
    r"amixer (?:s?get) \w+", r"brightnessctl(?: get| info| max| -m)?", r"gsettings (?:get|range|describe) org\.[\w.-]+ \w[\w-]*|gsettings list-(?:schemas|keys org\.[\w.-]+)", r"xdg-settings get \w[\w-]*(?: \w+)?|xdg-mime query default [\w./+-]+",
    r"cat (?:/etc/(?:os-release|issue|hostname|lsb-release|timezone)|/proc/(?:cpuinfo|meminfo|version|uptime|loadavg|mounts)|/sys/class/(?:power_supply|thermal|backlight|net)/\w[\w-]*/\w+)",
    r"date(?: -u)?(?: \+(?:[%\w:/.,-]{1,40}|\"[%\w:/., -]{1,40}\"|'[%\w:/., -]{1,40}')| -I(?:date|seconds|minutes)?)?", r"cal(?: \d{1,2})?(?: \d{4})?", r"stat(?: -[fLtx]+)* \w[\w-]*(?:\.\w{1,5})?", r"whoami|hostname",
)]
_IN_CASA = [re.compile(rf"(?:{r})", _I) for r in (
    rf"(?:ls|dir|tree)(?: -[lahtrSRF1]+| /[abosqf](?::[a-z-]+)?)* {_SUA}(?: -[lahtrSRF1]+| /[abosqf](?::[a-z-]+)?)*", rf"du(?: -[shckmax]+| -d ?\d| --max-depth=\d)* {_SUA}", rf"df(?: -[hHiTkmPl]+)* {_SUA}",
    r"mdfind -name (?:\"\w[\w .-]{1,60}\"|\w[\w.-]{1,60})",
)]
# ---- quello che viene dopo «|»: riducono quello che hanno davanti, senza aprire file («grep -F» cerca, «grep -f» apre un file)
_FILTRI = [re.compile(rf"(?:{r})") for r in (
    r"(?:grep|egrep)(?: -[ivcEnowFxh]+| -[ABCm] ?\d{1,3})* (?:[\w.:%][\w.:%-]*|\"[^\"$`\\-][^\"$`\\]{0,80}\"|'[^'-][^']{0,80}')", r"(?i:findstr)(?: /[ibevnrxIBEVNRX])*(?: /[cC]:\"[\w .:][^\"%$\\]{0,79}\"| \"[\w .:][^\"%/$\\]{0,79}\"| \w[\w.:-]*)", r"(?i:find)(?: /[ivcnIVCN])* \"[\w .:][^\"%$\\]{0,79}\"",
    r"(?:head|tail)(?: -n ?\+?\d{1,4}| -\d{1,4})?", r"sort(?: -[bdfghinruVM]+| -k ?\d[\d,.]*[a-z]{0,3}| /[rR])*", r"uniq(?: -[cdiu]+)?", r"wc(?: -[lwcm]+)?", r"cut(?: -[dfc] ?(?:\"[^\"$`]{1,3}\"|'[^']{1,3}'|\w[\w,-]*))+", r"tr -[sd] '[^']{1,20}'",
    r"awk(?: -F ?(?:'[^']{1,3}'|[:,;]))? '\{ ?print [$\w, \"]{1,60}\}'", r"column(?: -t)?", r"more", r"nl|tac|rev",
)]


# ---- PowerShell
_GET = (r"(?:Get-(?:ChildItem|Item|Process|Service|ComputerInfo|Date|Volume|Disk|PhysicalDisk|Partition|PSDrive|HotFix|NetAdapter|NetAdapterStatistics|NetIPAddress|NetIPConfiguration|NetConnectionProfile|NetTCPConnection|NetRoute|"
        r"DnsClientServerAddress|NetFirewallProfile|Printer|PrintJob|PrinterDriver|PrinterPort|PnpDevice|Package|AppxPackage|StartApps|ScheduledTask|ScheduledTaskInfo|Command|Module|Host|Culture|UICulture|TimeZone|"
        r"WinUserLanguageList|WinSystemLocale|Location|Uptime|EventLog|WinEvent|Counter|FileHash|MpComputerStatus|MpThreat|MpThreatDetection|LocalUser|LocalGroup|ExecutionPolicy|AudioDevice)|"
        r"Test-Path|gci|gps|gsv|ls|dir|ps)")
_CLASSI = (r"(?:Win32_(?:OperatingSystem|ComputerSystem|ComputerSystemProduct|Processor|LogicalDisk|DiskDrive|DiskPartition|PhysicalMemory|PhysicalMemoryArray|VideoController|BaseBoard|BIOS|SystemEnclosure|Battery|PortableBattery|NetworkAdapter|"
           r"NetworkAdapterConfiguration|Printer|PrintJob|QuickFixEngineering|StartupCommand|SoundDevice|DesktopMonitor|Volume|PnPEntity|Service|UserAccount|TimeZone|PageFileUsage|Keyboard|PointingDevice|USBHub|USBController|CDROMDrive|"
           r"TemperatureProbe|Fan|PerfFormattedData_\w+)|MSAcpi_ThermalZoneTemperature|WmiMonitor(?:Brightness|ID|BasicDisplayParams)|Battery(?:FullChargedCapacity|StaticData|Status|CycleCount))")
_CIM = re.compile(rf"(?:Get-CimInstance|gcim|Get-WmiObject|gwmi)(?:\s+-Namespace\s+[\"']?root[\\/](?:WMI|cimv2)[\"']?)?(?:\s+-(?:ClassName|Class))?\s+(?P<v>[\"']?){_CLASSI}(?P=v)(?=\s|$)", _I)
_REGISTRO = re.compile(rf"(?:Get-ItemProperty|gp)(?:\s+-(?:Path|LiteralPath))?\s+(?P<v>[\"']?)(?:HKCU|HKLM):\\(?:(?:{_CHIAVI_INTERE}(?:\\\*)?|{_CHIAVI})(?P=v)(?:\s+-Name\s+[\w-]+)?|{_VERSIONE}(?P=v)\s+-Name\s+[\w-]+)", _I)
_RIDUCE = r"(?:Sort-Object|sort|Select-Object|select|Where-Object|where|\?|Measure-Object|measure|Format-Table|ft|Format-List|fl|Format-Wide|fw|Group-Object|group|Out-String|ConvertTo-Json|ConvertTo-Csv|Get-Unique|Get-Member|Get-ScheduledTaskInfo)"
_OPZIONI = frozenset(("recurse path literalpath filter include exclude file directory name force hidden depth first last skip property descending ascending id status sum average maximum minimum line word character autosize "
                      "wrap format uformat expandproperty excludeproperty unique erroraction ea object listavailable driveletter interfacealias addressfamily logname maxevents newest entrytype algorithm notypeinformation groupby noelement "
                      "width compress state localport displayname allusers taskname taskpath psprovider physical printername online counter samplinginterval maxsamples pathtype").split())
_VUOLE_SOLO = {"logname": re.compile(r"[\"']?(?:System|Application|Setup)[\"']?", _I)}
_PAROLA = r"(?:\"[^\"$`]{0,160}\"|'[^']{0,160}'|[\w.*?\\/~][\w.*?:\\/+-]*)"
_VALORE = re.compile(rf"{_PAROLA}(?: ?, ?{_PAROLA}){{0,20}}")
# un altro computer, le «unita'» che non sono dischi (variabili, funzioni, certificati), i file con le chiavi
_NON_VALE = re.compile(r"[\\/]{2}|::|^\W*(?:env|variable|function|alias|cert|wsman|hk\w\w|registry)\w*:|\.(?:env|pem|key|pfx|p12|kdbx)\b|(?:^[\"']?|[\\/])(?:\.\w|(?:AppData|Library)\b)", _I)
_ESCE = re.compile(r"\.\.|^[\"']?(?:~|[\\/]|[a-z]:)", _I)
_SU = re.compile(r"\.\.|^[\"']?(?:[\\/]|[a-z]:)", _I)
_CONDIZIONE = re.compile(r"(?:\s|\$_(?:\.\w{1,40}+){1,3}+(?!\s?\()|\$(?:true|false|null)\b|\d+(?:\.\d+)?(?:[KMGT]B)?\b|'[^']{0,80}'|\"[^\"$`]{0,80}\"|-(?:not|and|or|eq|ne|gt|lt|ge|le|like|notlike|match|notmatch|in|notin|contains|notcontains|f)\b|"
                         r"\[math\]::(?:Round|Floor|Ceiling|Truncate|Abs)(?=\()|\[(?:int|double|long|string|datetime)\]|[()+*/,!-])*", _I)
_CALCOLATA = re.compile(r"@\{\s*(?:n|name|l|label)\s*=\s*(?:'[^']{0,60}'|\"[^\"$`]{0,60}\"|\w{1,40})\s*;\s*(?:e|expression)\s*=\s*\{(?P<dentro>[^{}]{1,200})\}\s*\}", _I)
_CONTO_IN_FONDO = re.compile(r"(?:\.(?:Sum|Count|Length|Average|Maximum|Minimum|Name|Status|Free|Used|Size|SizeRemaining|LastBootUpTime|Caption|Version|TotalPhysicalMemory|FreePhysicalMemory|TotalVisibleMemorySize|EstimatedChargeRemaining|FullName|"
                             r"DisplayName|Days|Hours|StartTime|CurrentHorizontalResolution|CurrentVerticalResolution|CurrentBrightness)){0,2}(?: ?[/*] ?\d{1,6}(?:[KMGT]B)?){0,3}", _I)
_LANCIA = re.compile(r"\s*(?:powershell|pwsh)(?:\.exe)?(?:\s+-(?:NoProfile|NonInteractive|NoLogo|nop)|\s+-(?:ExecutionPolicy|ep)\s+\w+)*\s+(?:-(?:Command|c)\s+)?(?P<dentro>\"[^\"]*\"|'[^']*')\s*", _I)
_COME_SCRITTA = re.compile(r"\s*+\(?\s*+(?:Get|Test)-[A-Z]", _I)   # gia' dentro a PowerShell


def _taglia(testo: str, dove: str) -> list[str] | None:
    """Il testo diviso a ogni «dove» che sta fuori da virgolette e parentesi. None = virgolette o parentesi non chiuse."""
    pezzi, da, virgola, aperte = [], 0, "", 0
    for i, c in enumerate(testo):
        if virgola:
            virgola = "" if c == virgola else virgola
        elif c in "\"'":
            virgola = c
        elif c in "({":
            aperte += 1
        elif c in ")}":
            aperte -= 1
            if aperte < 0:
                return None
        elif c == dove and not aperte:
            pezzi.append(testo[da:i])
            da = i + 1
    return None if virgola or aperte else [*pezzi, testo[da:]]


def _argomenti(resto: str, blocchi: bool, in_casa: bool) -> bool:
    """Le opzioni e i valori di un comando di PowerShell: solo quelle che si conoscono."""
    ultima = ""
    while resto := resto.strip():
        if m := re.match(r"-(\w+)(?=\s|$|:)", resto):
            if (ultima := m[1].lower()) not in _OPZIONI:
                return False
            resto = resto[m.end():].lstrip(":")
        elif blocchi and resto[0] == "{":
            fine = resto.find("}")
            if fine < 0 or not _CONDIZIONE.fullmatch(resto[1:fine]):
                return False
            resto = resto[fine + 1:]
        elif blocchi and (m := _CALCOLATA.match(resto)):
            if not _CONDIZIONE.fullmatch(m["dentro"]):
                return False
            resto = resto[m.end():].lstrip()
            resto = resto[1:] if resto[:1] == "," else resto
        elif m := _VALORE.match(resto):
            valori = [v.strip() for v in m[0].split(",")]
            if ultima in _VUOLE_SOLO and not _VUOLE_SOLO[ultima].fullmatch(m[0]) or any(_NON_VALE.search(v) or (_SU if in_casa else _ESCE).search(v) for v in valori):
                return False
            ultima, resto = "", resto[m.end():].lstrip()
            resto = resto[1:] if blocchi and resto[:1] == "," else resto
        else:
            return False
    return True


def _powershell(testo: str, in_casa: bool, livello: int = 0) -> bool:
    if livello > 2 or (frasi := _taglia(testo, ";")) is None:
        return False
    for frase in (f.strip() for f in frasi):
        if not frase:
            continue
        if frase[0] == "(":   # «(Get-ChildItem … | Measure-Object …).Sum / 1GB»
            aperte = 0
            for i, c in enumerate(frase):
                aperte += (c == "(") - (c == ")")
                if not aperte:
                    break
            if aperte or not _CONTO_IN_FONDO.fullmatch(frase[i + 1:].strip()) or not _powershell(frase[1:i], in_casa, livello + 1):
                return False
            continue
        if (tubo := _taglia(frase, "|")) is None:
            return False
        programmi, scelte = False, False
        for n, pezzo in enumerate(p.strip() for p in tubo):
            if not n and _REGISTRO.fullmatch(pezzo):
                continue
            m = (None if n else _CIM.match(pezzo)) or re.match(rf"({_RIDUCE if n else _GET})(?=\s|$|\{{)", pezzo, _I)
            if not m or not _argomenti(resto := pezzo[m.end():], bool(n), in_casa):
                return False
            nome = m[0].lower()
            if not n and (nome in ("test-path", "get-item") and not resto.strip() or nome in ("get-winevent", "get-eventlog") and "-logname" not in resto.lower()):
                return False
            # di un programma aperto, tutto insieme, si leggerebbero anche le variabili d'ambiente
            programmi = programmi or not n and nome in ("get-process", "gps", "ps")
            colonne = re.sub(r"\{[^{}]*\}", "", re.sub(r"\{[^{}]*\}", "", resto))   # un «*» dentro a «{$_.Name -like 'x*'}» sceglie le righe, non le colonne
            if programmi and (re.search(r"[*?\[]" if n else r"(?:^|[\s,])\*", colonne) or nome.startswith("convertto") and not scelte):
                return False
            scelte = scelte or nome in ("select-object", "select") and bool(resto.strip())
    return True


def _come_li_divide_cmd(testo: str) -> bool:
    """Il terminale di Windows conosce solo le virgolette doppie, quelli di Mac e Linux anche gli apici e «\\»: le barre «|» devono dividere il comando negli stessi pezzi per tutti, e in mezzo agli apici non ci
    dev'essere niente che uno dei due prenda per un comando."""
    if re.search(r"\\[\"']", testo):
        return False
    fuori = re.sub(r"\"[^\"]*\"", " ", testo)
    return '"' not in fuori and not re.search(r"[|&;%()]", " ".join(re.findall(r"'([^']*)'?", fuori)))


def _con_la_casa(comando) -> str:
    return _CASA_SCRITTA.sub("~", str(comando or "").strip())


def guarda(comando, in_casa: bool = False) -> bool:
    """Questo comando, tutto intero, legge com'e' messo il computer e non cambia niente. False = non si sa: si chiede come prima.
    `in_casa` = parte dalla cartella dell'utente, e non da quella di un progetto."""
    testo = _con_la_casa(comando)
    if not testo or len(testo) > MASSIMO or _MAI.search(testo) or re.search(r"[\n\r`^<>\x00-\x08\u2018-\u201f]|\$\(|%[\w().-]+%|%[^%]*:(?:~|[^%]*=)[^%]*%", testo):
        return False
    if re.match(r"\s*(?:powershell|pwsh)\b", testo, _I):
        if not (m := _LANCIA.fullmatch(testo)):
            return False
        dentro = m["dentro"]
        if dentro[0] == "'" and re.search(r"[|&;]", dentro):   # fra apici semplici il «|» lo legge il terminale, non PowerShell
            return False
        if re.search(r"\$(?!_\b|(?:true|false|null)\b)", dentro, _I):   # fra virgolette doppie Mac e Linux mettono il valore di «$NOME» prima che PowerShell lo legga
            return False
        if testo.lstrip()[:4].lower() == "pwsh" and not re.search(r"\s-c(?:ommand)?\s", testo, _I):   # «pwsh x» avvia il file x
            return False
        return _powershell(dentro[1:-1], in_casa)
    if not _come_li_divide_cmd(testo):
        return False
    if _COME_SCRITTA.match(testo):   # scritto cosi' lo legge il terminale di Windows, dove «sort x», «where x» e «ps e» sono altri programmi: dopo «|» e «;» solo i nomi interi
        fuori = re.sub(r"\"[^\"]*\"", " ", testo)
        for _ in range(2):   # «@{n='MB';e={$_.WS/1MB}}»: due graffe una dentro l'altra
            fuori = re.sub(r"\{[^{}]*\}", " ", fuori)
        return _powershell(testo, in_casa) and all(re.match(r"[\s(]*[A-Za-z]+-[A-Za-z]", p) for p in re.split(r"[;|]", fuori) if p.strip())
    for frase in re.split(r"\s*(?:&&|;)\s*", testo):
        if "&" in frase or (tubo := _taglia(frase, "|")) is None:
            return False
        for n, pezzo in enumerate(" ".join(p.split()) for p in tubo):
            if not any(r.fullmatch(pezzo) for r in (_FILTRI if n else _COMANDI + _IN_CASA if in_casa else _COMANDI)):
                return False
    return True


def dentro_powershell(comando) -> str:
    """«powershell -Command "Get-Content note.txt"» -> «Get-Content note.txt»: leggere un file della cartella si giudica come «type note.txt» scritto da solo. "" = e' altro."""
    m = _LANCIA.fullmatch(str(comando or "").strip()[:MASSIMO + 1])
    dentro = m["dentro"][1:-1].strip() if m else ""
    return dentro if re.fullmatch(r"(?:Get-Content|gc|type|cat)(?: -(?:Path|LiteralPath|Raw|Tail|TotalCount|Head|Encoding)(?=\s|$)| [\w.*][\w.\\/*-]*)+", dentro, _I) else ""


_CHIAVE_SCRITTA = re.compile(r"((?:--?[\w-]{0,20}(?:passw(?:or)?d|passphrase|secret|token|api-?key|access-?key)(?:\s+|=)|\b\w{0,20}(?:passw(?:or)?d|passphrase|secret|token|api_?key|access_?key|private_?key)[\"']?\s?[=:]\s?|\bbearer\s+)[\"']?)[^\s\"',;&]{4,}", _I)
_CON_LA_PASSWORD = re.compile(r"(://[^\s:/@]{1,80}:)[^\s@/]{1,200}(?=@)")


def senza_chiavi(testo: str) -> str:
    """Quello che risponde un comando che guarda, senza le chiavi scritte nelle righe con cui sono partiti gli altri programmi («--token abc»)."""
    return _CON_LA_PASSWORD.sub(r"\1…", _CHIAVE_SCRITTA.sub(r"\1…", str(testo or "")))
