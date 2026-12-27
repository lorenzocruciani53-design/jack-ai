"""Le domande di Jack in parole semplici (24/12/2026): «Aggiorno Firefox sul Portatile?», non piu' «Jack vuole eseguire un comando su
Portatile». Vale per la scheda in chat (jackcode.js) e per quella sopra lo schermo del PC (attese.per_schermo).

La frase la scrive il codice, mai l'AI: chi legge «Aggiorno Firefox» deve potersi fidare. Un comando si riconosce solo se e' uno, scritto in
un modo solo e capito per intero, opzioni comprese; al primo dubbio si dice «Eseguo questo comando?». Il comando vero si legge comunque
sempre, sotto. Il titolo non decide niente: il rischio lo da' permessi_code.
Le frasi si traducono come le altre: estrai_frasi.py le prende da FRASI, BREVI e SI.
"""
from __future__ import annotations

import re
from urllib.parse import urlparse

from . import lingue

# Che cosa sta per fare -> (la domanda, il pulsante che dice di si').
FRASI = {
    "comando": ("Eseguo questo comando su {}?", "Esegui"),
    "aggiorna": ("Aggiorno {} su {}?", "Aggiorna"),
    "aggiorna-tutto": ("Aggiorno tutti i programmi su {}?", "Aggiorna"),
    "installa": ("Installo {} su {}?", "Installa"),
    "installa-progetto": ("Installo quello che serve al progetto?", "Installa"),
    "disinstalla": ("Disinstallo {} da {}?", "Disinstalla"),
    "elimina-file": ("Elimino {} da {}?", "Elimina"),
    "elimina-cartella": ("Elimino la cartella {} da {}?", "Elimina"),
    "cartella": ("Creo la cartella {} su {}?", "Crea"),
    "copia": ("Copio {} in {}?", "Copia"),
    "sposta": ("Sposto {} in {}?", "Sposta"),
    "rinomina": ("Rinomino {} in {}?", "Rinomina"),
    "apri": ("Apro {} su {}?", "Apri"),
    "apri-questo": ("Apro questo su {}?", "Apri"),
    "chiudi": ("Chiudo {} su {}?", "Chiudi"),
    "avvia": ("Avvio {} su {}?", "Avvia"),
    "avvia-questo": ("Avvio questo programma su {}?", "Avvia"),
    "avvia-progetto": ("Avvio il progetto su {}?", "Avvia"),
    "prove": ("Lancio le prove del progetto?", "Lancia"),
    "salva-git": ("Salvo le modifiche del progetto con git?", "Salva"),
    "manda-git": ("Mando online le modifiche del progetto?", "Manda"),
    "premi": ("Premo questi tasti su {}?", "Premi"),
    "incolla": ("Incollo gli appunti nel terminale di {}?", "Incolla"),
    "spegni": ("Spengo {}?", "Spegni"),
    "riavvia": ("Riavvio {}?", "Riavvia"),
    "controlla-windows": ("Controllo i file di Windows su {}?", "Controlla"),
    "controlla-disco": ("Controllo il disco di {}?", "Controlla"),
    # le impostazioni del PC
    "impostazione": ("Cambio questa impostazione su {}?", "Cambia"),
    "luminosita": ("Metto la luminosità di {} al {}%?", "Cambia"),
    "volume": ("Metto il volume di {} al {}%?", "Cambia"),
    "muto": ("Tolgo l'audio a {}?", "Togli"),
    "audio": ("Riaccendo l'audio di {}?", "Riaccendi"),
    "blocca": ("Blocco {}?", "Blocca"),
    "schermo-spento": ("Spengo lo schermo di {}?", "Spegni"),
    "schermo": ("Posso usare mouse e tastiera di {}?", "Sì"),
    "accendi": ("Accendo {}?", "Accendi"),
    # i file del progetto
    "file": ("Cambio questo file?", "Cambia"),
    "file-scrivi": ("Scrivo il file {}?", "Scrivi"),
    "file-modifica": ("Modifico il file {}?", "Modifica"),
    "file-elimina": ("Elimino il file {}?", "Elimina"),
    "file-ripristina": ("Riporto {} com'era prima?", "Ripristina"),
    # nei siti: quello che poi non si riprende (permessi_pc._per_sempre)
    "sito-account": ("Chiudo il tuo account su {}?", "Elimina l'account"),   # «Chiudi», da solo, si scambia per «chiudi questo riquadro»
    "sito-sempre": ("Elimino per sempre su {}?", "Elimina"),
    "sito-altro": ("Premo {} su {}?", "Premi"),
    # i messaggi e le app collegate
    "messaggio": ("Mando questo messaggio?", "Manda"),
    "messaggio-a": ("Mando questo a {}?", "Manda"),
    "foglio": ("Creo questo foglio?", "Crea"),
    "documento": ("Creo questo documento?", "Crea"),
    "evento": ("Aggiungo questo al calendario?", "Aggiungi"),
    "playlist": ("Creo questa playlist?", "Crea"),
    "da-fare": ("Aggiungo questo alle cose da fare?", "Aggiungi"),
    "fatta": ("Segno questa cosa come fatta?", "Segna"),
    "pagina": ("Scrivo questa pagina?", "Scrivi"),
    "usa": ("Posso usare {} di {}?", "Sì"),
    "app": ("Posso usare quest'app?", "Sì"),
    # le chat
    "chat-una": ("Elimino questa chat?", "Elimina"),
    "chat": ("Elimino {} chat?", "Elimina"),
    "chat-code": ("Elimino {} sessioni di Jack Code?", "Elimina"),
    "chat-titolo": ("Elimino {} chat con «{}» nel titolo?", "Elimina"),
    # quello che non ha chiesto l'utente (estranei._COSA)
    "crea_promemoria": ("Creo questo promemoria?", "Crea"),
    "chiamami": ("Programmo questa chiamata per te?", "Programma"),
    "elimina_promemoria": ("Elimino questo promemoria?", "Elimina"),
    "pubblica_app": ("Pubblico questa pagina su internet?", "Pubblica"),
    "app_online": ("Tolgo questa tua app da internet?", "Togli"),
    "team_scrivi": ("Scrivo questo nel Team?", "Scrivi"),
    "team_schede": ("Cambio le schede del Team?", "Cambia"),
    "team_documenti": ("Creo questo documento nel Team?", "Crea"),
    "registra_nel_registro": ("Scrivo questo nel tuo registro?", "Scrivi"),
    "elimina_dal_registro": ("Tolgo questa voce dal tuo registro?", "Togli"),
    "archivia_chat": ("Archivio queste chat?", "Archivia"),
    "ricorda_cosa": ("Segno dove sta questa cosa?", "Segna"),
    "dimentica_cosa": ("Tolgo questa cosa segnata?", "Togli"),
    "crea_schede": ("Creo queste schede per studiare?", "Crea"),
    "programma_ripasso": ("Cambio l'ora del ripasso?", "Cambia"),
    "scrivi_diario": ("Scrivo questo nel tuo diario?", "Scrivi"),
    "ferma_lavoro_in_sottofondo": ("Fermo questo lavoro?", "Ferma"),
    "pc_apri": ("Apro questo indirizzo sul PC?", "Apri"),
    "pc_browser_apri": ("Apro questo indirizzo sul PC?", "Apri"),
    "pc_scrivi_testo": ("Apro questo indirizzo sul PC?", "Apri"),
}
# Le stesse cose dette mentre le fa, nei passaggi della chat: «Aggiorno Firefox su Portatile».
BREVI = {
    "aggiorna": "Aggiorno {} su {}", "aggiorna-tutto": "Aggiorno tutti i programmi su {}", "installa": "Installo {} su {}",
    "installa-progetto": "Installo quello che serve al progetto", "disinstalla": "Disinstallo {} da {}", "elimina-file": "Elimino {} da {}",
    "elimina-cartella": "Elimino la cartella {} da {}", "cartella": "Creo la cartella {} su {}", "copia": "Copio {} in {}",
    "sposta": "Sposto {} in {}", "rinomina": "Rinomino {} in {}", "apri": "Apro {} su {}", "chiudi": "Chiudo {} su {}",
    "avvia": "Avvio {} su {}", "avvia-progetto": "Avvio il progetto su {}", "prove": "Lancio le prove del progetto",
    "salva-git": "Salvo le modifiche del progetto con git", "manda-git": "Mando online le modifiche del progetto", "spegni": "Spengo {}",
    "riavvia": "Riavvio {}", "controlla-windows": "Controllo i file di Windows su {}", "controlla-disco": "Controllo il disco di {}",
}
# Quando permessi_code dice che e' pericoloso: che cosa puo' succedere davvero. Gli altri: PERICOLOSO.
RISCHI = {
    "elimina-file": "Non va nel Cestino: poi non si può recuperare.", "elimina-cartella": "Non va nel Cestino: poi non si può recuperare.",
    "chiudi": "Quello che non hai salvato si può perdere.", "spegni": "Quello che non hai salvato si può perdere.",
    "riavvia": "Quello che non hai salvato si può perdere.", "manda-git": "Le modifiche escono dal tuo PC.",
    "controlla-windows": "Può durare parecchi minuti.",
    "chat": "Non si può annullare.", "chat-code": "Non si può annullare.", "chat-titolo": "Non si può annullare.", "chat-una": "Non si può annullare.",
    "usa": "Può cancellare o cambiare cose nell'app.",
    "sito-account": "Non si può annullare.", "sito-sempre": "Non si può annullare.", "sito-altro": "Non si può annullare.",
}
PERICOLOSO = "Comando pericoloso: può cancellare o cambiare molte cose."

# I programmi piu' comuni col nome che conoscono tutti. Solo questi: di un altro si scrive il codice intero, perche' chiunque puo'
# pubblicare un «Qualcuno.Firefox».
_PROGRAMMI = {
    "mozilla.firefox": "Firefox", "google.chrome": "Chrome", "microsoft.edge": "Edge", "brave.brave": "Brave", "opera.opera": "Opera",
    "vivaldi.vivaldi": "Vivaldi", "videolan.vlc": "VLC", "spotify.spotify": "Spotify", "9nksqgp7f2nh": "WhatsApp", "whatsapp.whatsapp": "WhatsApp",
    "telegram.telegramdesktop": "Telegram", "discord.discord": "Discord", "zoom.zoom": "Zoom", "microsoft.teams": "Teams",
    "openwhispersystems.signal": "Signal", "microsoft.visualstudiocode": "VS Code", "git.git": "Git", "github.githubdesktop": "GitHub Desktop",
    "openjs.nodejs": "Node.js", "openjs.nodejs.lts": "Node.js", "python.python.3.11": "Python 3.11", "python.python.3.12": "Python 3.12",
    "python.python.3.13": "Python 3.13", "python.python.3.14": "Python 3.14", "7zip.7zip": "7-Zip", "rarlab.winrar": "WinRAR",
    "adobe.acrobat.reader.64-bit": "Adobe Reader", "adobe.acrobat.reader.32-bit": "Adobe Reader", "thedocumentfoundation.libreoffice": "LibreOffice",
    "gimp.gimp": "GIMP", "inkscape.inkscape": "Inkscape", "audacity.audacity": "Audacity", "obsproject.obsstudio": "OBS Studio",
    "blenderfoundation.blender": "Blender", "notepad++.notepad++": "Notepad++", "dropbox.dropbox": "Dropbox", "google.googledrive": "Google Drive",
    "microsoft.onedrive": "OneDrive", "valve.steam": "Steam", "epicgames.epicgameslauncher": "Epic Games", "mozilla.thunderbird": "Thunderbird",
    "teamviewer.teamviewer": "TeamViewer", "anydesksoftwaregmbh.anydesk": "AnyDesk", "microsoft.powertoys": "PowerToys", "voidtools.everything": "Everything",
    "canva.canva": "Canva", "figma.figma": "Figma", "notion.notion": "Notion", "obsidian.obsidian": "Obsidian", "apple.itunes": "iTunes",
    "malwarebytes.malwarebytes": "Malwarebytes", "microsoft.windowsterminal": "Terminale di Windows", "microsoft.powershell": "PowerShell",
}
# Gli stessi come si chiamano da aperti (chrome.exe) e quando si avviano (start chrome).
_APERTI = {
    "chrome": "Chrome", "firefox": "Firefox", "msedge": "Edge", "brave": "Brave", "opera": "Opera", "spotify": "Spotify", "whatsapp": "WhatsApp",
    "telegram": "Telegram", "discord": "Discord", "zoom": "Zoom", "teams": "Teams", "ms-teams": "Teams", "vlc": "VLC", "code": "VS Code",
    "winword": "Word", "excel": "Excel", "powerpnt": "PowerPoint", "outlook": "Outlook", "onenote": "OneNote", "onedrive": "OneDrive",
    "notepad": "Blocco note", "calc": "Calcolatrice", "mspaint": "Paint", "explorer": "Esplora file", "taskmgr": "Gestione attività",
    "steam": "Steam", "obs64": "OBS Studio", "thunderbird": "Thunderbird", "acrobat": "Adobe Reader", "photoshop": "Photoshop",
}

_NASCOSTI = re.compile(r"[\x00-\x1f\x7f-\x9f\u00ad\u061c\u180e\u200b-\u200f\u2028-\u202e\u2060-\u206f\ufeff]")
_PAROLA = re.compile(r'"([^"]*)"|([^\s"\']+)')      # nel terminale di Windows tengono insieme solo le virgolette doppie
_PAROLA_PS = re.compile(r"'([^']*)'|([^\s\"']+)")   # dentro powershell -Command "…", quelle semplici
_IN_POWERSHELL = re.compile(r'(?i)(?:powershell|pwsh)(?:\.exe)?(?:\s+-(?:noprofile|nop|nologo|noninteractive|(?:executionpolicy|ep)\s+\w+))*\s+-(?:command|c)\s+"([^"%!^]+)"')
# Uniscono piu' comandi, li girano altrove o ne nascondono un pezzo. Tra virgolette lo fanno solo alcuni.
_SEGNI, _SEGNI_PS, _SEGNI_DENTRO = re.compile(r"[;&|<>()^!`$%{}]"), re.compile(r"[;&|<>()^!`$%{}@#,]"), re.compile(r"[`$%!^]")
# «%USERPROFILE%\Desktop\Foto»: il nome che si dice e' l'ultimo, da dove parte e' una cartella conosciuta.
_CASA = re.compile(r"(?i)^(?:%(?:userprofile|homedrive%%homepath|appdata|localappdata|temp|tmp|public|programfiles|onedrive|cd)%|\$env:(?:userprofile|appdata|"
                   r"localappdata|temp|tmp|public|programfiles|onedrive)|\$home|~)(?=[\\/])")


class _Pc(str):
    """Il nome di un computer: in italiano vuole l'articolo («sul Portatile»), se e' un nome comune."""


_COMUNE = re.compile(r"(?i)(?:portatile|fisso|pc|mini ?pc|mac|macbook|imac|computer|notebook|laptop|desktop|server)(?=\s|$)")


def _italiano(modello: str, valori) -> str:
    fuori = ""
    for pezzo, valore in zip(modello.split("{}"), [*valori, ""]):
        if isinstance(valore, _Pc) and _COMUNE.match(valore):
            if m := re.search(r"\b(su|da|di|a) $", pezzo):
                pezzo = pezzo[:m.start()] + {"su": "sul ", "da": "dal ", "di": "del ", "a": "al "}[m[1]]
            else:
                pezzo += "il "
        fuori += pezzo + str(valore)
    return re.sub(r"\bal (?=(?:8\d?|11?)%)", "all'", fuori)


def _parole(testo: str, ps: bool = False) -> list[str] | None:
    """Il comando a parole, come lo legge il terminale di Windows (ps: PowerShell). None: non e' un comando solo, o non si sa."""
    fuori, dove = [], 0
    for m in (_PAROLA_PS if ps else _PAROLA).finditer(testo):
        if testo[dove:m.start()].strip() or dove and m.start() == dove:  # un pezzo che non si e' capito, o due parole attaccate
            return None
        nuda = m[1] is None
        parola = _CASA.sub("C:", m[2] if nuda else m[1])
        if ((_SEGNI_PS if ps else _SEGNI) if nuda else _SEGNI_DENTRO).search(parola):
            return None
        fuori.append(parola)
        dove = m.end()
    return None if testo[dove:].strip() else fuori


def _nome(percorso: str) -> str:
    """L'ultimo pezzo di un percorso, tra virgolette. «» se non e' una cosa sola con un nome (un disco, «..», *.txt, due file uniti da
    una virgola) o sta su un altro computer (\\\\server\\x)."""
    if re.search(r'[*?"<>|\[\],;=]', percorso) or re.match(r"[\\/]{2}", percorso):
        return ""
    ultimo = re.split(r"[\\/]", percorso.strip().rstrip("\\/"))[-1].strip()
    return "" if not ultimo.strip(". ~") or ":" in ultimo or len(ultimo) > 80 else f"«{ultimo}»"


def _togli(parole: list[str], senza: str = "", con: str = "") -> list[str] | None:
    """Le parole senza le opzioni conosciute. senza: opzioni da sole; con: quelle col loro valore dopo. None: ce n'e' una che non si conosce."""
    da_sole, col_valore, fuori, k = set(senza.split()), set(con.split()), [], 0
    while k < len(parole):
        p = parole[k].lower()
        if p in col_valore and k + 1 < len(parole):
            k += 1
        elif p not in da_sole:
            if p.startswith("-") or re.match(r"/\w{1,12}(?::|$)", p):
                return None
            fuori.append(parole[k])
        k += 1
    return fuori


def _una(parole: list[str], senza: str = "", con: str = "") -> str:
    """La sola cosa che resta tolte le opzioni conosciute; «» se non e' una."""
    cosa = _togli(parole, senza, con)
    return cosa[0] if cosa and len(cosa) == 1 else ""


_WINGET = ("-e --exact --silent -h --force --accept-package-agreements --accept-source-agreements --disable-interactivity --include-unknown -u --id --name "
           "--cask --formula -q --quiet")
_AZIONI = {"install": "installa", "add": "installa", "upgrade": "aggiorna", "update": "aggiorna", "uninstall": "disinstalla", "remove": "disinstalla"}


def _programma(resto: list[str]) -> tuple | None:  # winget, brew
    azione, basso = _AZIONI.get(resto[0].lower() if resto else ""), [p.lower() for p in resto]
    if any(p in ("--source", "-s") and basso[k + 1:k + 2] not in (["winget"], ["msstore"]) for k, p in enumerate(basso)):
        return None  # preso da un altro posto, «Firefox» puo' essere un'altra cosa
    if azione == "aggiorna" and "--all" in basso:
        return ("aggiorna-tutto",) if _togli(resto[1:], _WINGET + " --all", "--source -s --scope") == [] else None
    cosa = _una(resto[1:], _WINGET, "--source -s --scope --version -v") if azione else ""
    return (azione, _PROGRAMMI.get(cosa.lower(), f"«{cosa}»")) if re.fullmatch(r"[\w.+() -]{2,80}", cosa) else None


def _pacchetti(resto: list[str], senza: str) -> tuple | None:  # npm, pip: i nomi come sono scritti
    cosa = _togli(resto, senza)
    if cosa is None or len(cosa) > 3 or any(not re.fullmatch(r"@?\w[\w.-]*(?:/[\w.-]+)?(?:\[[\w,-]+\])?(?:[=@~<>]=?[\w.*]+)?", c) for c in cosa):
        return None
    return ("installa", ", ".join(cosa)) if cosa else ("installa-progetto",)


def _file(verbo: str, resto: list[str]) -> tuple | None:
    """Eliminare, creare una cartella, copiare, spostare, rinominare: solo una cosa alla volta, con un nome chiaro."""
    basso = [p.lower() for p in resto]
    if verbo in ("del", "erase"):  # con /s prende tutti i file con quel nome, dappertutto: non si riconosce
        return ("elimina-file", nome) if (nome := _nome(_una(resto, "/q /f"))) else None
    if verbo in ("rd", "rmdir"):
        return ("elimina-cartella", nome) if (nome := _nome(_una(resto, "/s /q"))) else None
    if verbo in ("rm", "remove-item", "ri"):
        tutta = {"-r", "-rf", "-fr", "-recurse"} & set(basso)
        nome = _nome(_una(resto, "-r -f -rf -fr -recurse -force -path -literalpath"))
        return ("elimina-cartella" if tutta else "elimina-file", nome) if nome else None
    if verbo in ("new-item", "ni"):
        k = next((k for k, p in enumerate(basso) if p in ("-itemtype", "-type")), -1)
        if k < 0 or basso[k + 1:k + 2] != ["directory"]:
            return None
        verbo, resto = "md", resto[:k] + resto[k + 2:]
    if verbo in ("mkdir", "md"):
        return ("cartella", nome) if (nome := _nome(_una(resto, "-p -path -force"))) else None
    chiave = {"copy": "copia", "copy-item": "copia", "cp": "copia", "move": "sposta", "move-item": "sposta", "mv": "sposta",
              "ren": "rinomina", "rename": "rinomina", "rename-item": "rinomina"}.get(verbo)
    if not chiave:
        return None
    k = next((k for k, p in enumerate(basso) if p in ("-destination", "-newname")), -1)  # col suo nome puo' stare anche prima
    if k >= 0:
        resto = resto[:k] + resto[k + 2:] + resto[k + 1:k + 2]
    cosa = _togli(resto, "/y -r -force -recurse -path -literalpath")
    if not cosa or len(cosa) != 2 or not (da := _nome(cosa[0])) or not (a := _nome(cosa[1])):
        return None
    return chiave, da, a


def _da_aprire(cosa: str) -> str:
    if re.match(r"(?i)https?://", cosa):
        try:
            casa = (urlparse(cosa).hostname or "").removeprefix("www.")
        except ValueError:
            return ""
        return casa if re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,24}", casa) else ""  # in lettere latine: un nome che ne imita un altro non passa
    return _APERTI.get(re.sub(r"\.exe$", "", cosa.lower())) or _nome(cosa)


_BROWSER = {"chrome", "firefox", "msedge", "brave", "opera"}


def _riconosci(testo: str, ps: bool = False) -> tuple | None:
    if not ps and (dentro := _IN_POWERSHELL.fullmatch(testo)):
        return _riconosci(dentro[1], True)
    parole = _parole(re.sub(r"(?i)\s-confirm:\$false\b", "", testo) if ps else testo, ps)
    if not parole:
        return None
    verbo, resto = re.sub(r"\.(?:exe|cmd)$", "", parole[0].lower()), parole[1:]
    basso = [p.lower() for p in resto]
    if verbo in ("winget", "brew"):
        return _programma(resto)
    if verbo in ("python", "python3", "py") and basso[:2] == ["-m", "pip"]:
        verbo, resto, basso = "pip", resto[2:], basso[2:]
    if verbo in ("pip", "pip3") and basso[:1] == ["install"]:
        if basso == ["install", "-r", "requirements.txt"]:
            return ("installa-progetto",)
        return _pacchetti(resto[1:], "-u --upgrade --user -q --quiet") if len(resto) > 1 else None
    if verbo in ("npm", "pnpm", "yarn"):
        if basso in (["test"], ["t"], ["run", "test"]):
            return ("prove",)
        if basso in (["start"], ["run", "dev"], ["run", "start"], ["dev"]):
            return ("avvia-progetto",)
        return _pacchetti(resto[1:], "-d --save-dev --save -s --silent --no-audit --no-fund -g --global") if basso[:1] and basso[0] in ("install", "i", "add", "ci") else None
    if verbo == "pytest" and _togli(resto, "-q -v -x -vv") == [] or verbo in ("python", "python3", "py") and basso in (["-m", "pytest"], ["-m", "unittest"]):
        return ("prove",)
    if verbo in ("python", "python3", "py", "node"):
        nome = _nome(resto[0]) if len(resto) == 1 and re.search(r"(?i)\.(?:py|m?js|cjs)$", resto[0]) else ""
        return ("avvia", nome) if nome else None
    if verbo == "git":
        if basso[:1] == ["commit"] and {"-m", "-am"} & set(basso) and _togli(resto[1:], "-a", "-m -am") == []:
            return ("salva-git",)
        return ("manda-git",) if basso in (["push"], ["push", "origin", "main"], ["push", "origin", "master"], ["push", "-u", "origin", "main"]) else None
    if verbo in ("start", "start-process", "saps", "open", "xdg-open", "explorer"):
        cosa = resto[1:] if verbo == "start" and resto[:1] == [""] else _togli(resto, "-filepath -a")
        if cosa and len(cosa) == 2 and cosa[0].lower() in _BROWSER and _da_aprire(cosa[1]):
            cosa = cosa[1:]  # start chrome https://…
        nome = _da_aprire(cosa[0]) if cosa and len(cosa) == 1 else ""
        return ("apri", nome) if nome else None
    if verbo in ("taskkill", "stop-process", "spps") and {"/im", "-name", "-processname"} & set(basso):
        cosa = re.sub(r"(?i)\.exe$", "", _una(resto, "/f /t /im" if verbo == "taskkill" else "-name -force -processname"))
        return ("chiudi", _APERTI.get(cosa.lower(), f"«{cosa}»")) if re.fullmatch(r"[\w .+-]{2,60}", cosa) else None
    if verbo in ("restart-computer", "stop-computer"):
        return ("riavvia" if verbo[0] == "r" else "spegni",) if _togli(resto, "-force") == [] else None
    if verbo == "shutdown":
        opzioni = [re.sub(r"^-", "/", p) for p in basso]
        quando = opzioni[opzioni.index("/t") + 1:][:1] if "/t" in opzioni else ["0"]
        che = {"/s", "/r", "/p"} & set(opzioni)
        subito = bool(quando) and quando[0].isdigit() and int(quando[0]) <= 60  # tra un'ora: si legge nel comando
        return ("riavvia" if che == {"/r"} else "spegni",) if len(che) == 1 and subito and _togli(opzioni, "/s /r /f /p /hybrid", "/t") == [] else None
    if verbo == "sfc" and basso == ["/scannow"]:
        return ("controlla-windows",)
    if verbo == "chkdsk" and all(re.fullmatch(r"[a-z]:|/scan", p) for p in basso):
        return ("controlla-disco",)
    return _file(verbo, resto)


def comando(testo: str) -> tuple | None:
    """Che cosa fa un comando, se si capisce tutto: («aggiorna», «Firefox»). None: si dira' solo che e' un comando."""
    testo = str(testo or "").strip()
    return _riconosci(testo) if testo and len(testo) <= 400 and not _NASCOSTI.search(testo) else None


# Dicono gia' tutto: il computer si legge sotto, in piccolo. Alle altre si aggiunge.
_SENZA_PC = {"copia", "sposta", "rinomina", "installa-progetto", "prove", "salva-git", "manda-git"}
_GESTI = ((re.compile(r"Apri "), "apri-questo"), (re.compile(r"Premi "), "premi"), (re.compile(r"Incolla gli appunti"), "incolla"), (re.compile(r"Avvia «"), "avvia-questo"))
_SUI_FILE = {"Crea o riscrive": "file-scrivi", "Crea": "file-scrivi", "Riscrive": "file-scrivi", "Scrive": "file-scrivi", "Modifica": "file-modifica",
             "Elimina": "file-elimina", "Ripristina": "file-ripristina"}
_CON_APP = {"creare un foglio": "foglio", "creare un documento": "documento", "aggiungere un evento al calendario": "evento", "creare una playlist": "playlist",
            "aggiungere una cosa da fare": "da-fare", "spuntare una cosa da fare": "fatta", "scrivere una pagina": "pagina"}


def _impostazione(testo: str, pc: _Pc) -> tuple:
    cosa, _, valore = testo.partition(": ")
    numero = re.fullmatch(r"(\d{1,3})\s*%?", valore)
    if cosa in ("Luminosità", "Volume") and numero and int(numero[1]) <= 100:
        return "luminosita" if cosa[0] == "L" else "volume", pc, str(int(numero[1]))
    if cosa == "Audio muto":
        return "audio" if valore.lower() in ("no", "off", "false", "0") else "muto", pc
    return {"Blocca il PC": "blocca", "Spegni lo schermo": "schermo-spento"}.get(testo, "impostazione"), pc


def _che(d: dict) -> tuple | None:
    """(quale frase di FRASI, i valori). None: un permesso di un tipo che qui non si conosce."""
    tipo, pc, testo = str(d.get("tipo") or ""), _Pc(" ".join(str(d.get("pc") or "PC").split())), str(d.get("comando") or "")
    if tipo == "comando":
        capito = comando(testo)
        if capito:
            return (*capito, *(() if capito[0] in _SENZA_PC else (pc,)))
        return next((chiave for inizio, chiave in _GESTI if inizio.match(testo)), "comando"), pc
    if tipo in ("schermo", "accendi"):
        return tipo, pc
    if tipo == "sistema":
        return _impostazione(testo, pc)
    if tipo == "file":
        che = next((c for c in _SUI_FILE if testo.startswith(c + " ")), "")
        nome = _nome(testo[len(che) + 1:]) if che else ""
        return (_SUI_FILE[che], nome) if nome else ("file",)
    if tipo == "messaggio":
        return ("messaggio-a", " ".join(str(d["a"]).split())) if d.get("a") else ("messaggio",)
    if tipo == "connettore":
        azione = str(d.get("azione") or "")
        strumento = re.fullmatch(r"usare («.+»)", azione, re.S)
        if strumento and d.get("dove"):
            return "usa", strumento[1], str(d["dove"])
        return (_CON_APP[azione],) if azione in _CON_APP else None if azione else ("app",)
    if tipo == "sito":
        che = f"sito-{d.get('che')}"
        return (che, f"«{testo}»", str(d.get("dove") or "")) if che == "sito-altro" else (che if che in FRASI else "sito-sempre", str(d.get("dove") or ""))
    if tipo == "elimina":
        quante, cosa = int(d.get("quante") or 0), str(d.get("cosa") or "")
        if quante == 1:
            return ("chat-una",)
        if filtro := re.search(r" con «(.*)» nel titolo$", cosa, re.S):
            return "chat-titolo", quante, filtro[1]
        return "chat-code" if cosa.startswith("sessioni") else "chat", quante
    if tipo == "estraneo":
        from .estranei import _COSA
        return next(((nome,) for nome, cosa in _COSA.items() if cosa == d.get("azione") and nome in FRASI), None)
    return None


def scrivi(lin: str, modello: str, valori=()) -> str:
    """La frase nella lingua di chi la legge. In italiano con l'articolo al posto giusto: «sul Portatile», «su PC1»."""
    return _italiano(modello, valori) if lin == "it" else lingue.tr(lin, modello, *valori)


def _luogo(d: dict, che: tuple) -> str:
    """Dove succede, in piccolo sotto la domanda: quello che la domanda non dice gia'."""
    tipo, detti = d.get("tipo"), {str(v) for v in che[1:]}
    if tipo in ("schermo", "accendi", "sistema"):
        return ""
    pezzi = [d.get("app"), d.get("pc")] if tipo == "messaggio" else [d.get("dove"), d.get("pc") if d.get("pc") != "Jack online" else "", d.get("cartella")]
    return " · ".join(str(p) for p in pezzi if p and str(p) not in detti)


def _sotto(d: dict, che: tuple) -> str:
    """Quello che si legge per intero sotto la domanda: il comando vero, il messaggio, il percorso. «» se la domanda dice gia' tutto."""
    tipo, testo = d.get("tipo"), str(d.get("comando") or "")
    if tipo in ("schermo", "accendi", "elimina") or tipo == "sistema" and che[0] != "impostazione":
        return ""
    if tipo == "sito":   # il pulsante vero, e la domanda che fa il sito
        return "\n".join(x for x in ("" if che[0] == "sito-altro" else f"«{testo}»", str(d.get("domanda") or "")) if x)
    if tipo == "file" and che[0] != "file":
        percorso = testo.partition(f"{next(c for c in _SUI_FILE if testo.startswith(c + ' '))} ")[2]
        return "" if f"«{percorso}»" == che[1] else percorso
    return testo


def domanda(d: dict, lin: str = "it") -> dict | None:
    """Un permesso in parole semplici, nella lingua di chi legge: titolo, si (il pulsante), testo da leggere sotto (mono: scritto come nel
    terminale), luogo e, se e' pericoloso, che cosa puo' succedere. None: e' di un tipo che qui non si conosce."""
    che = _che(d)
    if not che:
        return None
    modello, si = FRASI[che[0]]
    rischio = RISCHI.get(che[0], PERICOLOSO) if d.get("rischio") == "pericoloso" else ""
    return {"titolo": scrivi(lin, modello, che[1:]), "si": lingue.tr(lin, si), "testo": _sotto(d, che), "mono": d.get("tipo") in ("comando", "file", "sistema"),
            "luogo": _luogo(d, che), "rischio": lingue.tr(lin, rischio) if rischio else ""}


def con_parole(d: dict) -> dict:
    """Lo stesso per la pagina, che traduce da se': in italiano la domanda e' gia' scritta, nelle altre lingue si fa dal «modello» coi suoi
    valori (rileggendo la frase intera, un nome con dentro « su » si sarebbe spezzato nel punto sbagliato)."""
    che = _che(d)
    parole = domanda(d)
    if not che or not parole:
        return d
    return {**d, "parole": {**parole, "modello": [FRASI[che[0]][0], *(str(v) for v in che[1:])]}}


def passo(testo: str, pc: str = "") -> str:
    """Un comando detto mentre lo fa, nei passaggi della chat: «Aggiorno Firefox su Portatile». «» se non si riconosce."""
    che = comando(testo)
    if not che or che[0] not in BREVI or not (pc or che[0] in _SENZA_PC):
        return ""
    return lingue.tr("it", BREVI[che[0]], *che[1:], pc)
