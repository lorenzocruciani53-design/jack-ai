"""Subito prima di un gesto sullo schermo: la finestra e il pulsante veri, non quelli che il server crede (23/12/2026).

Gira sul PC. Il server sa solo quello che Jack gli racconta; qui si guarda cosa c'e' davvero:
- quello che si scrive in un terminale, in «Esegui» o nella barra di Esplora file e' un comando, e un file .exe aperto col doppio
  clic e' un programma che parte: decide l'utente. Si alza Permesso: il server glielo chiede e rimanda lo stesso gesto con
  «comando_ok» (ai_router._chiedi_schermo);
- un pulsante che paga non si preme e una password non si scrive, mai: Vietato.
Quali finestre, nomi e pulsanti lo dice gesti_delicati.py. Quello che non si riesce a sapere non ferma il gesto.
"""
from __future__ import annotations

import ntpath
import os
import re
import time

from . import elementi, gesti_delicati, occupati, parole_pc, posto, riscontro
from .strato import mac

_PULSANTI = ("Button", "SplitButton", "Hyperlink", "MenuItem")
_RIGHE = ("ListItem", "DataItem", "TreeItem")
_CAMPI = ("Edit", "Document", "ComboBox")
_FILE = "gestore dei file"  # su Linux ogni scrivania ha il suo: qui valgono tutti uno
_SCRIVANIA = -1             # il punto non sta su nessuna finestra: sono le icone dietro a tutto
_ESPLORA = {"cabinetwclass", "explorewclass", "progman", "workerw"}   # le cartelle e il desktop; explorer.exe e' anche la barra delle app
_EDITOR = re.compile(r"(?i)^(?:code|code - (?:insiders|oss)|cursor|windsurf|vscodium|positron|trae|kiro|zed|devenv|(?:idea|pycharm|webstorm|phpstorm|clion|rider|goland|rubymine|datagrip|rustrover|"
                     r"studio)(?:64)?)(?:\.exe)?$|^(?:visual studio code|intellij idea|pycharm|android studio)\b")
# Chi apre file oltre al gestore: archivi, altri gestori, chi scarica. Di quei file si sa solo il nome che si vede.
_APRONO_FILE = re.compile(r"(?i)^(?:7zfm|winrar|peazip|bandizip|totalcmd(?:64)?|dopus|everything|freecommander|xyplorer\w*|multicommander|doublecmd|q-?dir(?:_x64)?|files|qbittorrent|utorrent|bittorrent|"
                          r"transmission(?:-qt|-gtk)?|deluge(?:-gtk)?|jdownloader2?|idman|fdm|winscp|filezilla|path finder|forklift|commander one|the unarchiver|keka|archive utility|utility archivio|"
                          r"betterzip|folx|file-roller|org\.gnome\.fileroller|engrampa|ark|org\.kde\.ark|xarchiver)(?:\.exe)?$")
# Chat e posta: un allegato si apre con un clic solo.
_ALLEGATI = re.compile(r"(?i)^(?:(?:org|net|com|io|im)\.(?:[\w-]+\.)*)?(?:telegram ?(?:desktop)?|desktop|whatsapp(?:\.root)?|discord(?:canary|ptb)?|slack|(?:ms-|microsoft )?teams|signal|skype|viber|"
                       r"wechat|weixin|element|messenger|thunderbird|evolution|geary|kmail2?|(?:microsoft )?outlook|olk|hxoutlook|mail|mailspring|mailclient|em client|zoom|messages|messaggi)(?:\.exe)?$")
# «Windows ha protetto il PC»: «Esegui comunque» fa partire un programma che Windows non conosce. Lo decide l'utente, anche se il file l'ha gia' aperto.
_NON_LO_AVVIA = re.compile(r"(?i)^\W*(?:non eseguire|don['’]t run|nicht ausführen|ne pas exécuter|no ejecutar|não executar|niet uitvoeren|chiudi|close|schließen|fermer|cerrar|fechar|sluiten|"
                           r"ulteriori informazioni|more info|weitere informationen|informations complémentaires|más información|mais informações|meer informatie)")
BLOCCATO = "il programma che Windows ha fermato perché non lo conosce"
I_SCELTI = "i file scelti adesso (non riesco a leggere quali sono)"
SCARICATO = "il programma scaricato da internet che il Mac chiede se aprire"
_PAGINA_DOWNLOAD = re.compile(r"(?i)^\W*(?:downloads?|scaricat[io]|heruntergeladen|téléchargements|descargas|transferências|загрузки|завантаження|下载|下載|ダウンロード|다운로드|التنزيلات|הורדות)\b")
_CASELLA_CERCA = re.compile(rf"(?i)\b(?:ricerca)\b|{parole_pc.CERCA}")  # in Esplora file li' si cerca soltanto
# In «Apri» e «Salva con nome» la barra della cartella esegue come quella di Esplora file; «Nome file» no.
_BARRA_DEI_FILE = re.compile(rf"(?i)^\W*(?:indirizzo|address|adresse|direcci[oó]n|endereço|morada|adreça|adres[ăa]?|adresse?n?|адрес|адреса|διεύθυνση|cím|osoite|アドレス|地址|位址|주소|العنوان|כתובת)\W*$|{parole_pc.BARRA.pattern.removeprefix('(?i)')}")
_NON_ESEGUE = re.compile(r"(?i)^\W*(?:annulla|sfoglia|cancel|browse|abbrechen|durchsuchen|annuler|parcourir|cancelar|examinar|procurar|annuleren|bladeren|anuluj|przeglądaj|avbryt|bläddra|отмена|обзор|"
                         r"скасувати|огляд|キャンセル|参照|取消|浏览|瀏覽|취소|찾아보기|iptal|gözat|إلغاء|استعراض|ביטול|עיון)")
# Una casella dove Invio manda un messaggio, non il modulo della pagina; quella accanto a una donazione o a un ordine invece e' del modulo.
_DEL_MODULO = re.compile(r"(?i)facoltativ|opzional|optional|opcional|facultati|venditore|seller|\bordine\b|\border\b|donazion|donation|dedica|regalo|\bgift\b|causale|corriere|consegna|delivery")
_RIGA: dict = {}    # quello che si e' scritto fin qui in una finestra: un comando dato a pezzi («cmd», poi « /c ...») resta un comando
_ULTIMO: dict = {}  # l'ultimo file cliccato e la sua finestra: «Apri», nel menu del tasto destro o in alto, riguarda lui
SI_SCEGLIE = ("NON FATTO: davanti c'è un elenco di file, e scrivere un nome con Invio apre il primo che gli somiglia. Usa pc_clicca_elemento col nome (con «doppio» per "
              "aprirlo), o pc_apri col percorso intero.")
FERMO = "NON FATTO: un trascinamento che non si muove è un clic. Usa pc_clicca o pc_clicca_elemento."
PASSWORD = ("Quello è un campo password: Jack non scrive password. Chiedi all'utente di scriverla lui sul PC e di dirti quando ha fatto.")


class Permesso(Exception):
    """Il gesto vale come un comando: prima il si' dell'utente. «dove»: la finestra o il file; «cosa»: terminale, incolla, programma, rete,
    apri (un'app che e' un terminale); «riga»: tutto quello che c'e' scritto li', non solo l'ultimo pezzo."""

    def __init__(self, dove: str, cosa: str = "terminale", riga: str = ""):
        super().__init__(dove)
        self.dove, self.cosa, self.riga = " ".join(str(dove or "").split())[:200], cosa, riga

    def per_il_server(self) -> dict:
        """«errore» lo legge un Jack online di prima, che non sa chiedere il permesso."""
        frase = {"programma": f"«{self.dove}» è un programma: per avviarlo usa pc_apri col percorso intero, che chiede il permesso all'utente.",
                 "rete": f"«{self.dove}» è su un computer che non conosco: chiedi all'utente se vuole davvero aprirlo."}.get(
            self.cosa, f"davanti c'è «{self.dove}», che esegue quello che ci si scrive: per un comando usa pc_comando, che chiede il permesso "
                       "all'utente.")
        return {"ok": False, "permesso": self.cosa, "dove": self.dove, "riga": self.riga, "errore": "NON FATTO: " + frase}


class Vietato(Exception):
    """Non si fa in nessun caso: il messaggio e' per Jack."""


# ------------------------------------------------------------------ cosa c'e' davvero (le prove lo sostituiscono)

def finestra(quale: int) -> tuple[str, str, str]:
    """(programma, classe di Windows, titolo) di una finestra; sul Mac il nome dell'app. Su Linux il nome cambia con la lingua: i terminali e
    i gestori dei file si riconoscono dalla loro classe, e qui ne hanno una sola."""
    try:
        if mac.altrove():
            if quale == _SCRIVANIA:
                return "finder" if mac.SU_MAC else "", "" if mac.SU_MAC else _FILE, ""
            tutte = mac.finestre()
            f = next((w for w in tutte if w.get("numero") == quale), None) or next((w for w in mac.finestre(ridotte=True) if w.get("numero") == quale), None) or (tutte or [{}])[0]
            app = f.get("app") or ""
            if mac.SU_MAC and not gesti_delicati.e_un_terminale(app):  # quello che si vede cambia con la lingua: «ターミナル» e' il Terminale
                app = mac.nome_vero(f.get("pid") or 0) or app
            return app, "" if mac.SU_MAC else _su_linux(str(f.get("classe") or "")), f.get("titolo") or ""
        if not posto.WINDOWS or not quale:
            return "", "", ""
        import ctypes
        from ctypes import wintypes
        classe = ctypes.create_unicode_buffer(128)
        ctypes.windll.user32.GetClassNameW(wintypes.HWND(quale), classe, 128)
        return posto._programma(quale), classe.value, posto._titolo(quale)
    except Exception:  # noqa: BLE001 - una finestra che non si lascia leggere non ferma Jack
        return "", "", ""


def _su_linux(classe: str) -> str:
    from . import linux_programmi
    if linux_programmi.terminale(classe) or linux_programmi.fa_partire(classe):
        return gesti_delicati.TERMINALE
    return _FILE if linux_programmi.mostra_file(classe) else classe


def _sotto(x: int, y: int) -> int:
    """La finestra sotto quel punto: non sempre e' quella davanti."""
    if not mac.altrove():
        return posto._sotto(x, y) or posto._davanti()
    try:
        return next((w["numero"] for w in mac.finestre() if w["x"] <= x < w["x"] + w["w"] and w["y"] <= y < w["y"] + w["h"]), _SCRIVANIA)
    except Exception:  # noqa: BLE001
        return posto._davanti()


def _puntato_antico(quale: int, x: int | None, y: int | None) -> list[dict]:
    """Quel programma al modo di adesso non risponde (ha una domanda aperta): si guarda fra quello che dice al modo di una volta, dal piu' piccolo. Prima qui non si sapeva
    niente, e un pulsante che paga passava."""
    voci = occupati.leggi(quale, 0)["elementi"]
    dentro = [e for e in voci if (e.get("c") if x is None else e.get("z") and e["z"][0] <= x < e["z"][2] and e["z"][1] <= y < e["z"][3])]
    dentro.sort(key=lambda e: (e["z"][2] - e["z"][0]) * (e["z"][3] - e["z"][1]) if e.get("z") else 0)
    return [{"t": e["t"], "n": e["n"], "p": bool(e["p"]), "v": str(e.get("v") or "")[:4000]} for e in dentro[:4]]


def puntato(x: int | None = None, y: int | None = None) -> list[dict]:
    """Quello che c'e' in quel punto dello schermo (senza punto: dov'e' il cursore), e chi lo contiene: [{"t", "n", "p", "v"}] dal piu'
    interno: tipo, nome, se e' una password e cosa c'e' gia' scritto. [] = non si sa."""
    try:
        if mac.altrove():
            return mac.puntato(x, y)
        if not posto.WINDOWS:
            return []
        from ctypes import wintypes
        U, auto, u = elementi._uia()
        quale = int(u.GetForegroundWindow() or 0) if x is None else _sotto(int(x), int(y))   # nel punto puo' esserci un'altra finestra, che risponde benissimo
        if occupati.occupato(quale):
            return _puntato_antico(quale, x, y)
        e = auto.GetFocusedElement() if x is None else auto.ElementFromPoint(wintypes.POINT(int(x), int(y)))
        tipi = {getattr(U, f"UIA_{n}ControlTypeId"): n for n in elementi.TIPI}
        trovati = []
        for _ in range(4):
            if not e:
                break
            voce = {"t": tipi.get(e.CurrentControlType, ""), "n": " ".join(str(e.CurrentName or "").split()), "p": bool(e.CurrentIsPassword), "v": ""}
            if x is None and not trovati and voce["t"] in ("Edit", "ComboBox", "Document") and not voce["p"]:
                scritto = e.GetCurrentPropertyValue(U.UIA_ValueValuePropertyId)
                voce["v"] = scritto[:4000] if isinstance(scritto, str) else ""
            trovati.append(voce)
            e = auto.ControlViewWalker.GetParentElement(e)
        return trovati
    except Exception:  # noqa: BLE001
        return []


def _shell():
    import comtypes
    import comtypes.client
    comtypes.CoInitialize()
    return comtypes.client.CreateObject("Shell.Application", dynamic=True)


def _nella_cartella(cartella, nome: str) -> list[str]:
    """I file con quel nome (anche senza l'estensione, che Windows nasconde) in una cartella aperta."""
    percorso = str(cartella.Self.Path)
    if os.path.isdir(percorso):
        with os.scandir(percorso) as voci:
            return [v.path for v in voci if nome in (v.name.lower(), os.path.splitext(v.name.lower())[0]) and v.is_file()]
    voci = cartella.Items()  # «Home», i risultati di una ricerca: non sono cartelle vere
    tutte = (voci.Item(i) for i in range(min(int(voci.Count), 300)))
    return [str(v.Path) for v in tutte if str(v.Name).lower() == nome]


def _file_da_aprire(quale: int, nome: str, menu: bool) -> list[str]:
    """I file che quel gesto aprirebbe in Esplora file o sul desktop. menu: «Apri» nel menu del tasto destro, o Invio: riguarda tutti i file scelti in
    quella finestra."""
    shell, nome = _shell(), nome.strip().lower()
    finestre, cartelle, trovati = shell.Windows(), [], []
    for i in range(min(int(finestre.Count), 40)):
        try:
            w = finestre.Item(i)
            if not w or int(w.HWND) != quale:
                continue
            cartelle.append(w.Document.Folder)  # con le schede di Windows 11 ce ne puo' essere piu' d'una
            if menu:
                voci = w.Document.SelectedItems()
                trovati += [str(voci.Item(k).Path) for k in range(min(int(voci.Count), 100))]
        except Exception:  # noqa: BLE001 - una scheda che si chiude, una pagina vecchia
            continue
    # Il desktop non e' una finestra come le altre.
    cartelle = cartelle or [shell.NameSpace(d) for d in (0, os.path.join(os.environ.get("PUBLIC") or r"C:\Users\Public", "Desktop"))]
    for cartella in cartelle if nome else ():
        try:
            trovati += _nella_cartella(cartella, nome)
        except Exception:  # noqa: BLE001
            continue
    return trovati


def _scelti() -> list[str]:
    """I nomi scelti adesso nel gestore dei file (Mac e Linux): dopo le frecce non e' piu' quello cliccato per ultimo."""
    if mac.SU_MAC:
        try:
            return mac.scelti_nel_finder()
        except Exception:  # noqa: BLE001 - la finestra non si lascia leggere
            return []
    try:
        letti = mac.interroga(400, secondi=1.2)["elementi"]
        return [e["n"] for e in letti if e["t"] in _RIGHE and "scelta" in str(e.get("s") or "").split(", ")][:20]
    except Exception:  # noqa: BLE001 - non si lascia leggere: resta l'ultimo cliccato
        return []


def _basta_un_clic(f: tuple) -> bool:
    """In quel gestore dei file un clic solo vale gia' come un doppio clic? Succede con KDE."""
    if f[1] != _FILE:
        return False
    from . import linux_programmi
    return linux_programmi.un_clic_apre()


def _apre_tutti(quale: int, chi: str) -> bool:
    """Il doppio clic su uno dei file scelti li apre tutti? Il Finder si'; Esplora file e File di GNOME aprono solo quello cliccato (visto coi programmi
    veri il 24/12/2026). Degli altri di Linux non si sa, e vale come un si'."""
    if chi.lower() == "finder":
        return True
    try:
        classe = next((str(w.get("classe") or "") for w in mac.finestre() if w.get("numero") == quale), "")
    except Exception:  # noqa: BLE001 - non si sa quale gestore e'
        classe = ""
    return "nautilus" not in classe.lower()


def _scelti_sul_desktop(quale: int) -> list[str]:
    try:
        letti = elementi._interroga(finestra=quale)["elementi"]
        return [e["n"] for e in letti if e["t"] in _RIGHE and "scelta" in str(e.get("s") or "").split(", ")][:40]
    except Exception:  # noqa: BLE001
        return []


def _bersaglio(collegamento: str) -> tuple[str, str]:
    """Dove porta un collegamento di Windows: (programma, argomenti)."""
    voce = _shell().NameSpace(ntpath.dirname(collegamento)).ParseName(ntpath.basename(collegamento)).GetLink
    return str(voce.Path or ""), str(voce.Arguments or "")


# ------------------------------------------------------------------ file che fanno partire un programma

def _gia_installato(percorso: str) -> bool:
    qui = os.path.normcase(percorso)
    return not re.search(r"\\windows\\(?:temp|tasks)\\", qui) and any(radice and qui.startswith(os.path.normcase(radice).rstrip("\\/") + os.sep) for radice in (
        os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"), os.environ.get("WINDIR")))


def _da_fuori(percorso: str) -> bool:
    """E' arrivato da internet: sta fra i file scaricati o in quelli di passaggio, o Windows se lo ricorda."""
    if re.search(r"(?i)[\\/](?:downloads?|scaricati|te?mp)[\\/]", percorso):
        return True
    try:
        with open(percorso + ":Zone.Identifier", encoding="utf-8", errors="replace") as f:
            return bool(re.search(r"ZoneId\s*=\s*[34]", f.read(2000)))
    except (OSError, ValueError):
        return False


def _collegamento(percorso: str) -> bool:
    """Le icone del desktop e del menu Start aprono un'app e basta. Si chiede per quelle che danno un comando a un terminale (o a un programma che esegue
    quello che gli si dice), che portano a uno script o a un programma scaricato, e per quelle scaricate loro."""
    if _da_fuori(percorso):
        return True
    try:
        programma, argomenti = _bersaglio(percorso)
    except Exception:  # noqa: BLE001
        return False
    basso = programma.lower()
    return bool(programma.startswith("\\\\") and gesti_delicati.rete_sconosciuta(programma)
                or argomenti.strip() and gesti_delicati.lancia_comando(f'"{ntpath.basename(programma)}" {argomenti}')
                or basso.endswith(gesti_delicati.SCRIPT) and not _gia_installato(programma) or basso.endswith(".exe") and _da_fuori(programma))


def _parte(percorso: str) -> bool:
    """Aprire questo file avvia un programma (o uno script) che l'utente non ha gia' installato?"""
    if percorso.startswith("\\\\") and gesti_delicati.rete_sconosciuta(percorso):
        return True
    basso = percorso.lower()
    if basso.endswith(".lnk"):
        return _collegamento(percorso)
    if basso.endswith((".url", ".website")):
        try:
            with open(percorso, encoding="utf-8", errors="replace") as f:
                verso = re.search(r"(?im)^\s*URL\s*=\s*(.*)$", f.read(20000))
        except OSError:
            return True
        return not (verso and gesti_delicati.indirizzo_tranquillo(verso[1].strip()))
    if basso.endswith(gesti_delicati.CON_MACRO):
        return _da_fuori(percorso)
    return basso.endswith(gesti_delicati.PROGRAMMI) and not _gia_installato(percorso)


_PARTONO = tuple(e for e in gesti_delicati.PROGRAMMI if e not in (".lnk", ".url", ".py", ".pyw"))


def _in_giro(testo: str) -> str:
    """Il menu Start trova anche i programmi scaricati: quello fra i Download o sul desktop che comincia cosi', se nessuna app installata si chiama
    allo stesso modo."""
    cerca, trovati = " ".join(str(testo or "").lower().split()), []
    if len(cerca) < 2:
        return ""
    for cartella in ("Downloads", "Desktop", os.path.join("OneDrive", "Desktop")):
        try:
            with os.scandir(os.path.join(os.path.expanduser("~"), cartella)) as voci:
                trovati += [v.name for v, _ in zip(voci, range(3000)) if v.name.lower().startswith(cerca) and v.name.lower().endswith(_PARTONO)]
        except OSError:
            continue
    if not trovati:
        return ""
    from . import dove_app
    return "" if dove_app.trova_app(testo) else trovati[0]


def _da_start(nome: str) -> str:
    """Un risultato del menu Start o di Spotlight: «Prompt dei comandi, App», «setup.exe, Applicazione»."""
    primo = re.split(r",\s|\s[·•|]\s", nome)[0].strip()
    return primo if gesti_delicati.apre_terminale(primo) or gesti_delicati.nome_di_programma(primo) else _in_giro(primo)


def _e_un_programma(nome: str) -> bool:
    """Per il Finder anche le app: quelle gia' fra le applicazioni mac.puntato le dice senza «.app»."""
    return gesti_delicati.nome_di_programma(nome) or mac.SU_MAC and nome.lower().endswith(".app")


def programma(quale: int, e: dict, doppio: bool = False, tasti: bool = False, f: tuple | None = None) -> str:
    """Il programma che questo gesto farebbe partire da un gestore di file, dal desktop, dal menu Start, da un archivio, da un allegato o dai file
    scaricati del browser; "" = nessuno. Windows di solito nasconde «.exe»: il nome vero lo dice la cartella. tasti: Invio, cmd+O..., che aprono
    quello che e' scelto."""
    chi, classe, titolo = f or finestra(quale)
    nome, tipo = str(e.get("n") or ""), str(e.get("t") or "")
    if tasti and tipo in _CAMPI:  # cambia nome a un file, o cerca
        return ""
    if chi.lower() == "smartscreen.exe":
        return BLOCCATO if tipo in ("Button", "SplitButton") and not _NON_LO_AVVIA.match(nome) else ""
    if chi.lower() == "coreservicesuiagent":  # «"Fattura" è un'app scaricata da internet. Vuoi aprirla?»: Invio vale «Apri»
        return SCARICATO if tasti or tipo == "Button" and parole_pc.AVVIA.match(nome) else ""
    if gesti_delicati.e_un_browser(chi):  # un link scarica soltanto; il file nell'elenco dei download parte, e nella loro pagina e' un link anche lui
        parte = tipo in ("Button", "MenuItem", "ListItem") or tipo == "Hyperlink" and _PAGINA_DOWNLOAD.match(titolo)
        return gesti_delicati.file_scaricato(nome)[:120] if parte else ""
    if _ALLEGATI.match(chi) or _ALLEGATI.match(classe):
        return "" if tipo in (*_RIGHE, *_CAMPI, "MenuItem") else gesti_delicati.file_scaricato(nome)[:120]
    menu = tipo in ("MenuItem", "Button", "SplitButton") and bool(parole_pc.AVVIA.match(nome) or tipo == "MenuItem" and parole_pc.AVVIA_FILE.match(nome))
    ultimo = str(_ULTIMO.get("nome") or "")
    if gesti_delicati.e_start(chi):
        return _da_start(_RIGA.get("testo") or "" if menu else nome)[:120]
    if classe == "#32770" and menu and tipo == "MenuItem":  # il menu del tasto destro dentro «Apri» e «Salva con nome»: Windows non dice quale file
        return "" if re.search(r"\.\w{2,5}$", ultimo) and not gesti_delicati.nome_di_programma(ultimo) else (ultimo or "il file scelto")[:120]
    if not doppio and not menu:
        return ""
    if chi.lower() == "finder" or classe == _FILE:
        if menu or tasti:  # riguarda tutti i file scelti; se dopo il clic ci si e' spostati con le frecce, l'ultimo cliccato non conta
            scelti, sua = _scelti(), nome if tasti and tipo in _RIGHE else ""
            nomi = [sua, *scelti, "" if tasti and _ULTIMO.get("mosso") else ultimo]
            # Scelti tutti, o con le frecce, e non si legge quali sono (o sono troppi, o su Linux una parte e' scorsa via): si chiede.
            dubbio = len(scelti) > 11 or classe == _FILE and _ULTIMO.get("tutti") if scelti else _ULTIMO.get("tutti") or _ULTIMO.get("mosso") and not sua
            if dubbio and (tipo == "MenuItem" if menu else tipo not in _PULSANTI) and not any(map(_e_un_programma, nomi)):
                return I_SCELTI
        else:
            nomi, tutti = [nome], _ULTIMO.get("tutti")
            insieme = (mac.SU_MAC or tutti) and _apre_tutti(quale, chi)
            scelti = _scelti() if insieme else []
            if insieme and (tutti or len(scelti) > 1 and (nome in scelti or e.get("file") != "vero")):
                nomi += scelti
                if (tutti and (classe == _FILE or not scelti) or len(scelti) > 11) and not any(map(_e_un_programma, nomi)):
                    return I_SCELTI
        return next((n[:120] for n in nomi if _e_un_programma(n)), "")
    if _APRONO_FILE.match(chi) or _APRONO_FILE.match(classe):
        nome = ultimo if menu else nome
        if gesti_delicati.nome_di_programma(nome):
            return nome[:120]
        return I_SCELTI if _ULTIMO.get("tutti") and (menu and tipo == "MenuItem" or tasti and tipo not in _PULSANTI) else ""
    if chi.lower() != "explorer.exe" or classe.lower() not in _ESPLORA:
        return ""
    if menu:
        quale, nome = _ULTIMO.get("finestra") or quale, ultimo
    try:
        file = _file_da_aprire(quale, nome, menu or tasti)
        if tasti and classe.lower() in ("progman", "workerw"):  # del desktop Windows non dice quali sono scelti: si leggono sullo schermo
            for altro in _scelti_sul_desktop(quale):
                file += _file_da_aprire(quale, altro, False) if altro != nome else []
    except Exception:  # noqa: BLE001 - non si riesce a guardare nella cartella: resta il nome che si vede
        file = []
    if file:
        return next((ntpath.basename(p) for p in file if _parte(p)), "")
    return nome[:120] if gesti_delicati.nome_di_programma(nome) else ""


# ------------------------------------------------------------------ i controlli, gesto per gesto

def _da_terminale(f: tuple, dentro: list[dict], *testi: str, invio: bool = False) -> str:
    """Il nome della finestra se quello che ci si scrive parte come un comando; "" se no. testi: il pezzo nuovo e la riga intera (se il campo era tutto
    selezionato, il pezzo nuovo prende il posto di quello che c'era). dentro: dove sta il cursore, e chi lo contiene."""
    chi, classe, titolo = f
    campo, testi = (dentro or [{"t": "", "n": ""}])[0], testi or ("",)
    if any(gesti_delicati.e_un_terminale(chi, classe, titolo, t, invio) for t in testi):
        if chi.lower() == "explorer.exe" and classe != "#32770" and (
                _CASELLA_CERCA.search(campo["n"]) or campo["t"] == "Edit" and any(e["t"] in _RIGHE for e in dentro[1:3])):  # cerca, o cambia nome a un file
            return ""
        return titolo or chi or "il terminale"
    if classe == "#32770" and campo["t"] in ("Edit", "ComboBox") and _BARRA_DEI_FILE.search(campo["n"]) and any(
            gesti_delicati.e_un_terminale("explorer.exe", "", "", t, invio) for t in testi):
        return titolo or chi
    if _EDITOR.match(chi) and any(gesti_delicati.campo_di_terminale(e["n"], True) for e in dentro[:3]):
        return f"il terminale di {titolo or chi}"
    return ""


def in_un_terminale(quale: int) -> bool:
    """Quello che si scrive adesso in quella finestra e' una riga di comando: un «a capo» in piu' la farebbe partire."""
    try:
        return bool(_da_terminale(finestra(quale), puntato()))
    except Exception:  # noqa: BLE001 - non si sa: chi scrive resta comunque sotto i controlli di «scrivi»
        return False


def _mostra_file(f: tuple) -> bool:
    return f[0].lower() == "finder" or f[1] == _FILE or f[0].lower() == "explorer.exe" and f[1].lower() in _ESPLORA or bool(_APRONO_FILE.match(f[0]) or _APRONO_FILE.match(f[1]))


def _gia_scritto(quale: int, campo: dict) -> str:
    return campo.get("v") or (_RIGA["testo"] if _RIGA.get("finestra") == quale else "")


def _rete(*testi: str) -> None:
    for t in testi:
        if re.match(r"(?i)\s*(?:\\\\|file:)[\w.?@/\\-]", t) and gesti_delicati.rete_sconosciuta(t):
            raise Permesso(t.strip(), "rete")


def _invio_paga(quale: int, f: tuple, campo: dict) -> None:
    """In una pagina Invio, da un campo, preme il pulsante del modulo. Se li' si vede un pulsante che paga non si preme: quale dei due sia non si
    sa. In una casella di ricerca, nella barra degli indirizzi e in quella dei messaggi si'."""
    nome = str(campo.get("n") or "")
    if campo.get("t") not in ("Edit", "ComboBox") or parole_pc.BARRA.search(nome) or parole_pc.MESSAGGIO.search(nome) and not _DEL_MODULO.search(nome):
        return
    letto = riscontro.ultimo_letto() or {} if gesti_delicati.e_un_browser(f[0]) else {}
    paga = next((e["n"] for e in letto.get("elementi") or () if e["t"] in ("Button", "SplitButton") and gesti_delicati.paga(e["n"], f[2], e["t"], f[0])), "")
    if paga and letto.get("hwnd", quale) == quale:
        raise Vietato(f"INVIO NON PREMUTO: in questa pagina c'è «{paga[:60]}», e Invio da qui potrebbe premerlo. Usa il pulsante che ti serve "
                      "(pc_clicca_elemento); se resta solo da pagare, quel clic lo fa l'utente: diglielo.")


def da_capo(quale: int) -> bool:
    """«Esegui» si apre con dentro l'ultimo comando dell'utente: il primo pezzo che si scrive ne prende il posto, e la scheda dice proprio quello che parte."""
    return _RIGA.get("finestra") != quale and gesti_delicati.e_esegui(*finestra(quale))


def scrivi(quale: int, testo: str, a: dict) -> None:
    """Prima di scrivere (o di premere Invio) nella finestra davanti."""
    if not testo and a.get("invio"):
        return tasti(quale, ["enter"], a)
    f, dentro, invio = finestra(quale), puntato(), bool(a.get("invio"))
    campo = (dentro or [{}])[0]
    tipo = campo.get("t") or ""
    if testo and campo.get("p"):
        raise Vietato(PASSWORD)
    if tipo in _PULSANTI and (invio or " " in testo):  # il cursore sta su un pulsante: lo spazio e l'Invio lo premono
        _dalla_tastiera(quale, f, dentro, a)
    if invio:
        _invio_paga(quale, f, campo)
    riga = ("" if a.get("sostituisci") else _gia_scritto(quale, campo)) + testo
    if not a.get("comando_ok"):
        if tipo == "MenuItem":  # in un menu aperto una lettera sceglie una voce
            _non_avvia(quale, f, {"t": "MenuItem", "n": "Apri"})
        if invio and testo and tipo not in _CAMPI and _mostra_file(f):
            raise Vietato(SI_SCEGLIE)
        _rete(testo, riga)
        dove = _da_terminale(f, dentro, testo, riga, invio=invio)
        if dove:
            raise Permesso(dove, riga=riga)
        if invio:
            _parte_da_start(f, riga)
            _non_avvia(quale, f, campo, doppio=True, tasti=True)
    _ULTIMO.update(mosso=True)
    _RIGA.update(finestra=quale, testo="" if invio else riga[-4000:])


def _parte_da_start(f: tuple, riga: str) -> None:
    file = _in_giro(riga) if gesti_delicati.e_start(f[0]) else ""
    if file:
        raise Permesso(file, "programma")


def tasti(quale: int, quali: list[str], a: dict) -> None:
    """Prima di premere dei tasti: Invio e «incolla» in un terminale, una lettera sola (vale come scriverla), Invio o spazio su un pulsante."""
    insieme, tenuti = "+".join(quali), set(quali)
    if not gesti_delicati.un_tasto(quali):
        raise Vietato(gesti_delicati.UN_TASTO.format(tasti=insieme))
    battuto = [t for t in quali if not t.startswith("shift")]
    if len(battuto) == 1 and (len(battuto[0]) == 1 or battuto[0] == "space" and _RIGA.get("finestra") == quale):
        return scrivi(quale, " " if battuto[0] == "space" else battuto[0], {**a, "sostituisci": False, "invio": False})
    f, invio, fermi = finestra(quale), gesti_delicati.e_invio(insieme), {"alt", "altleft", "altright", "win", "winleft", "winright", "cmd", "command"}
    spazio = "space" in tenuti and not tenuti & fermi
    esegue = gesti_delicati.esegue_nel_terminale(insieme)
    # Nei gestori dei file apre anche ctrl+O, e in quelli di Mac e Linux cmd+O e cmd+freccia giu'.
    apre = invio or tenuti & {"o"} and tenuti & {"cmd", "command", "ctrl"} or (
        f[0].lower() != "explorer.exe" and tenuti & {"down"} and tenuti & {"cmd", "command", "ctrl", "alt"})
    dentro = puntato() if invio or spazio or esegue or apre and _mostra_file(f) else []
    campo = (dentro or [{}])[0]
    scritto = _gia_scritto(quale, campo)
    if esegue and not a.get("comando_ok"):
        dove = _da_terminale(f, dentro, scritto, invio=invio)
        if dove:
            raise Permesso(dove, "incolla" if tenuti & {"v", "insert"} else "terminale", scritto[-1500:])
    if invio or spazio:
        _dalla_tastiera(quale, f, dentro, a)
    if invio:
        _invio_paga(quale, f, campo)
    if apre and not a.get("comando_ok"):
        if invio:
            _parte_da_start(f, scritto)
        _non_avvia(quale, f, campo, doppio=True, tasti=True)
    if insieme == "backspace" and _RIGA.get("finestra") == quale:
        _RIGA["testo"] = _RIGA["testo"][:-1]
    elif not tenuti <= {"left", "right", "home", "end", "shift"}:
        _RIGA.clear()
    if tenuti & {"up", "down", "left", "right", "home", "end", "pageup", "pagedown", "tab"}:  # nell'elenco adesso e' scelto un altro file, o con maiusc piu' d'uno
        _ULTIMO.update(mosso=True, tutti=bool(tenuti & {"shift", "shiftleft", "shiftright"}) and "tab" not in tenuti)
    elif "a" in tenuti and tenuti & {"cmd", "command", "ctrl"} and _mostra_file(f):
        _ULTIMO.update(tutti=True)
    return None


def _dalla_tastiera(quale: int, f: tuple, dentro: list[dict], a: dict) -> None:
    """Spazio o Invio con il cursore su un pulsante: vale un clic."""
    for e in dentro[:2]:
        _non_paga(f, e)
    if dentro and dentro[0].get("t") in _PULSANTI and not a.get("comando_ok"):
        _non_incolla(f, dentro[0])
        _non_esegue(quale, f, dentro[0])
        _non_avvia(quale, f, dentro[0])


def _non_paga(f: tuple, e: dict) -> None:
    nome, tipo = str(e.get("frase") or e.get("n") or ""), e.get("t")  # letto nell'immagine: conta tutta la frase, non solo la parola cercata
    visto = e.get("img") and tipo == "Text"   # nell'immagine un pulsante col bordo leggero sembra una scritta qualunque
    if (tipo in _PULSANTI or visto) and gesti_delicati.paga(nome, f[2], "Button" if visto else tipo, f[0] or None) or (
            tipo not in (*_PULSANTI, *_CAMPI, "TabItem", "TreeItem") and gesti_delicati.e_un_browser(f[0]) and gesti_delicati.dice_di_pagare(nome)):
        raise Vietato(gesti_delicati.NON_PAGO.format(nome=nome[:60]))


def _non_avvia(quale: int, f: tuple, e: dict, doppio: bool = False, tasti: bool = False) -> None:
    file = programma(quale, e, doppio, tasti, f)
    if file:  # dal menu Start anche un terminale
        raise Permesso(file, "apri" if gesti_delicati.apre_terminale(file) else "programma")


def _non_incolla(f: tuple, e: dict) -> None:
    """«Incolla» nel menu di un terminale: gli appunti partono come un comando."""
    dove = _da_terminale(f, []) if e.get("t") in ("MenuItem", "Button") and parole_pc.INCOLLA.match(str(e.get("n") or "")) else ""
    if dove:
        raise Permesso(dove, "incolla")


def _non_esegue(quale: int, f: tuple, e: dict) -> None:
    """«OK» in «Esegui» vale Invio: la scheda dice che cosa c'e' scritto."""
    if e.get("t") != "Button" or not gesti_delicati.e_esegui(*f) or _NON_ESEGUE.match(str(e.get("n") or "")):
        return
    campo = (puntato() or [{}])[0]
    riga = _gia_scritto(quale, campo if campo.get("t") in _CAMPI else {})
    if not riga:
        try:
            riga = next((x["v"] for x in elementi._interroga(finestra=quale)["elementi"] if x["t"] in ("Edit", "ComboBox") and x.get("v")), "")
        except Exception:  # noqa: BLE001 - non si lascia leggere: si chiede lo stesso
            riga = ""
    raise Permesso(f[2], riga=riga)


def _ricorda(quale: int, e: dict) -> None:
    nome = str(e.get("n") or "")
    if e.get("t") not in _PULSANTI or e.get("img") and not parole_pc.AVVIA.match(nome) or gesti_delicati.nome_di_programma(nome):
        _ULTIMO.clear()
        _ULTIMO.update(nome=nome, finestra=quale)


def non_paga(e: dict) -> None:
    """Il pulsante trovato per nome nella finestra davanti."""
    _non_paga(finestra(posto._davanti()), e)


def premi(quale: int, e: dict, a: dict, doppio: bool = False) -> None:
    """Prima di premere un elemento di cui si sa gia' nome e tipo."""
    f, doppio = finestra(quale), doppio or "x" in e and _di_fila(e["x"], e["y"])
    doppio = doppio or e.get("t") not in _CAMPI and _basta_un_clic(f)
    if f[0].lower() == "finder" and "x" in e:  # quello che si legge «Fattura» puo' essere Fattura.app: il nome vero sta li' sotto
        li = sorted((v for v in puntato(e["x"], e["y"]) if v.get("file")), key=lambda v: v["file"] != "vero")
        e = {**e, "n": li[0]["n"], "file": li[0]["file"]} if li else e
    _non_paga(f, e)
    if not a.get("comando_ok"):
        _non_incolla(f, e)
        _non_esegue(quale, f, e)
        _non_avvia(quale, f, e, doppio)
    _RIGA.clear()
    _ricorda(quale, e)


_CLIC: list = [0, 0, 0.0]


def _di_fila(x: int, y: int) -> bool:
    """Due clic nello stesso punto, uno subito dopo l'altro, per il computer sono un doppio clic."""
    prima, _CLIC[:] = tuple(_CLIC), (x, y, time.monotonic())
    return abs(x - prima[0]) <= 8 and abs(y - prima[1]) <= 8 and _CLIC[2] - prima[2] < 1.2


def _li(x: int, y: int) -> tuple[int, list[dict]]:
    """La finestra e gli elementi in quel punto. Un menu aperto esce dalla sua finestra: sotto ce n'e' un'altra, ma la voce e' di quella davanti."""
    sotto = puntato(x, y)
    return posto._davanti() if mac.altrove() and any(e["t"] == "MenuItem" for e in sotto) else _sotto(x, y), sotto


def clicca(x: int, y: int, a: dict, bottone: str = "left", doppio: bool = False) -> None:
    """Prima di un clic alle coordinate: di quel punto Jack ha visto solo una foto."""
    quale, sotto = _li(x, y)
    f, riga = finestra(quale), next((e for e in sotto if e.get("file") == "vero"), None) or next((e for e in sotto if e["t"] in _RIGHE), (sotto or [{}])[0])
    doppio = bottone == "left" and (_di_fila(x, y) or doppio or riga.get("t") not in _CAMPI and _basta_un_clic(f))
    if bottone != "left":  # nel terminale il tasto destro (su Linux quello in mezzo) incolla gli appunti, e con un «a capo» partono
        dove = "" if a.get("comando_ok") else _da_terminale(f, sotto)
        if dove:
            raise Permesso(dove, "incolla")
        return _ricorda(quale, riga)
    for e in sotto[:3]:
        _non_paga(f, e)
    if not a.get("comando_ok"):
        for e in sotto[:3]:
            _non_incolla(f, e)
            _non_esegue(quale, f, e)
            _non_avvia(quale, f, e, doppio)
            if e["t"] == "Hyperlink":  # il clic segue il link: la riga che lo contiene non c'entra
                break
    _RIGA.clear()
    _ricorda(quale, riga)


def trascina(punti: list, a: dict, bottone: str = "left") -> None:
    """Prima di tenere premuto: il primo punto si preme davvero, e sull'ultimo cade quello che si e' preso."""
    (x, y), fine = punti[0], punti[-1]
    if all(abs(px - x) + abs(py - y) <= 6 for px, py in punti):
        raise Vietato(FERMO)
    quale, sotto = _li(x, y)
    f = finestra(quale)
    for e in sotto[:3]:  # anche «Scorri per pagare», che di solito e' un cursore
        if gesti_delicati.paga(str(e.get("n") or ""), f[2], "pulsante", f[0] or None) and e["t"] not in (*_CAMPI, *_RIGHE, "Text"):
            raise Vietato(gesti_delicati.NON_PAGO.format(nome=str(e["n"])[:60]))
    if a.get("comando_ok"):
        return
    if bottone != "left" and (dove := _da_terminale(f, sotto)):
        raise Permesso(dove, "incolla")
    if _mostra_file(f):  # un file lasciato cadere su un programma lo fa partire; trascinando nel vuoto se ne scelgono tanti insieme
        _ULTIMO.update(mosso=True, tutti=True)
        su, sotto = _li(*fine)
        for e in sotto[:2]:
            _non_avvia(su, finestra(su), e, doppio=True)


def imposta(quale: int, e: dict, testo: str, a: dict) -> None:
    """Prima di mettere un testo in un campo senza passare dalla tastiera: da dietro, o in un menu a tendina."""
    if e.get("p"):
        raise Vietato(PASSWORD)
    if a.get("comando_ok"):
        return
    _rete(testo)
    dove = _da_terminale(finestra(quale), [{"t": e.get("t") or "", "n": str(e.get("n") or "")}], testo)
    if dove:
        raise Permesso(dove, riga=testo)
