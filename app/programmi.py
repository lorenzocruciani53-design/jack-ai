"""I programmi che ogni computer ha gia', riconosciuti per quello che fanno (24/12/2026).

«Apri la calcolatrice» su un Windows in inglese non trovava niente: nel menu Start c'e' «Calculator», e Jack cercava la parola italiana.
Qui il nome, detto in una qualunque di queste lingue, diventa un genere («calcolatrice»); per ogni genere c'e' il comando o l'identita' che
Windows gli da', uguali in tutte le lingue e in tutte le versioni. Mac e Linux partono dallo stesso genere e poi usano le loro tabelle.

Solo parole e tabelle: niente da importare, niente che tocchi il computer.
"""
from __future__ import annotations

import re
import unicodedata

# genere: come lo chiama la gente. Il primo nome e' anche quello del genere.
_NOMI = {
    "calcolatrice": "calcolatrice|calcolatrice di windows|calculator|windows calculator|calc|calc.exe|rechner|taschenrechner|calculatrice|calculadora|rekenmachine|kalkylatorn|kalkylator|"
                    "lommeregner|kalkulator|laskin|kalkulačka|számológép|калкулатор|калькулятор|αριθμομηχανή|hesap makinesi|الحاسبة|آلة حاسبة|מחשבון|電卓|计算器|小算盤|"
                    "계산기|เครื่องคิดเลข|máy tính|računalo|skaičiuotuvas|kalkulators|kalkulaator|कैलकुलेटर|ماشین حساب",
    "blocco note": "blocco note|blocco note di windows|blocco appunti|notepad|windows notepad|notepad.exe|bloc-notes|bloc de notas|bloco de notas|kladblok|anteckningar|notesblok|notisblokk|"
                   "muistio|notatnik|poznámkový blok|jegyzettömb|блокнот|σημειωματάριο|not defteri|المفكرة|פנקס רשימות|メモ帳|记事本|記事本|메모장|blok za pisanje|beležnica|užrašinė",
    "esplora file": "esplora file|esplora risorse|gestore file|gestione file|file explorer|windows explorer|explorer|explorer.exe|datei-explorer|explorateur de fichiers|"
                    "explorador de archivos|explorador de arquivos|explorador de ficheiros|verkenner|utforskaren|stifinder|filutforsker|resurssienhallinta|eksplorator plików|"
                    "průzkumník souborů|průzkumník|prieskumník|fájlkezelő|проводник|провідник|файловий провідник|εξερεύνηση αρχείων|dosya gezgini|مستكشف الملفات|סייר הקבצים|"
                    "エクスプローラー|文件资源管理器|檔案總管|파일 탐색기",
    "impostazioni": "impostazioni|impostazioni di windows|impostazioni di sistema|impostazioni del pc|settings|windows settings|einstellungen|paramètres|configuración|configurações|definições|"
                    "instellingen|inställningar|indstillinger|innstillinger|asetukset|ustawienia|nastavení|nastavenia|gépház|beállítások|setări|параметры|настройки|параметри|налаштування|"
                    "ρυθμίσεις|ayarlar|الإعدادات|הגדרות|設定|设置|설정",
    "pannello di controllo": "pannello di controllo|control panel|control|systemsteuerung|panneau de configuration|panel de control|painel de controle|painel de controlo|"
                             "configuratiescherm|kontrollpanelen|kontrolpanel|kontrollpanel|ohjauspaneeli|panel sterowania|ovládací panely|ovládací panel|vezérlőpult|panou de control|"
                             "панель управления|панель керування|πίνακας ελέγχου|denetim masası|لوحة التحكم|לוח הבקרה|コントロール パネル|コントロールパネル|控制面板|控制台|제어판",
    "gestione attivita": "gestione attività|gestione attivita'|task manager|taskmgr|taskmgr.exe|task-manager|gestionnaire des tâches|administrador de tareas|gerenciador de tarefas|"
                         "gestor de tarefas|taakbeheer|aktivitetshanteraren|jobliste|oppgavebehandling|tehtävienhallinta|menedżer zadań|správce úloh|správca úloh|feladatkezelő|"
                         "manager de activități|диспетчер задач|диспетчер завдань|διαχείριση εργασιών|görev yöneticisi|إدارة المهام|מנהל המשימות|タスク マネージャー|タスクマネージャー|任务管理器|"
                         "工作管理員|작업 관리자",
    "paint": "paint|microsoft paint|ms paint|mspaint|mspaint.exe|画图|小畫家|ペイント|그림판",
    "strumento di cattura": "strumento di cattura|cattura e annota|snipping tool|snip & sketch|snip and sketch|snippingtool|ausschneiden und skizzieren|outil capture d'écran|outil capture|"
                            "herramienta recortes|recortes|ferramenta de captura|ferramenta de recorte|knipprogramma|skärmklippverktyget|klippeværktøj|utklippsverktøy|narzędzie wycinanie|"
                            "výstřižky|képmetsző|ножницы|εργαλείο αποκομμάτων|ekran alıntısı aracı|截图工具|剪取工具|캡처 도구",
    "foto": "foto|foto di windows|le foto|photos|microsoft photos|fotos|foton|billeder|bilder|valokuvat|zdjęcia|fotky|fotografie|fényképek|fotografii|фотографии|фотографії|"
            "φωτογραφίες|fotoğraflar|フォト|照片|相片|사진",
    "fotocamera": "fotocamera|videocamera|webcam|camera|windows camera|kamera|caméra|cámara|câmera|câmara|камера|κάμερα|カメラ|相机|相機|카메라",
    "orologio": "orologio|sveglie e orologio|sveglia|clock|alarms & clock|uhr|alarm & uhr|horloge|alarmes et horloge|reloj|alarmas y reloj|relógio|klok|klocka|ur|klokke|kello|zegar|hodiny|"
                "часы|годинник|ρολόι|saat|クロック|时钟|時鐘|시계",
    "note adesive": "note adesive|post-it|postit|sticky notes|haftnotizen|kurznotizen|pense-bête|notas rápidas|notas autoadesivas|plaknotities|付箋|便笺|스티커 메모",
    "registratore": "registratore di suoni|registratore vocale|registratore|sound recorder|voice recorder|sprachrekorder|audiorecorder|enregistreur vocal|magnétophone|grabadora de voz|"
                    "grabadora de sonidos|gravador de voz|gravador de som",
    "microsoft store": "microsoft store|store|windows store|ms store",
    "lettore multimediale": "lettore multimediale|media player|groove musica|groove music|medienwiedergabe|lecteur multimédia|reproductor multimedia|reprodutor multimídia",
    "mappe": "mappe|maps|windows maps|mappe di windows|karten|cartes|mapas|kaarten",
    "calendario": "calendario|calendar|kalender|calendrier|agenda|kalendarz|kalendář|naptár|календарь|календар|ημερολόγιο|takvim|カレンダー|日历|行事曆|캘린더|달력",
    "meteo": "meteo|msn meteo|weather|msn weather|wetter|météo|clima|el tiempo",
    "connessione desktop remoto": "connessione desktop remoto|desktop remoto|remote desktop connection|remote desktop|mstsc|remotedesktopverbindung|connexion bureau à distance|"
                                  "conexión a escritorio remoto",
    "pulizia disco": "pulizia disco|disk cleanup|cleanmgr|datenträgerbereinigung|nettoyage de disque|liberador de espacio en disco",
    "mappa caratteri": "mappa caratteri|character map|charmap|zeichentabelle|table des caractères|mapa de caracteres",
    "tastiera su schermo": "tastiera su schermo|tastiera sullo schermo|on-screen keyboard|osk|bildschirmtastatur|clavier visuel|teclado en pantalla",
    "lente di ingrandimento": "lente di ingrandimento|magnifier|magnify|bildschirmlupe|loupe|lupa",
}

# Su Windows: il comando (ce l'hanno tutte le versioni, in tutte le lingue) e il pezzo di AppID che la dice con certezza. «» = nessun comando: le app dello
# Store si aprono solo se sono installate, se no Windows chiede con quale programma aprire il collegamento.
WINDOWS = {
    "calcolatrice": ("calc", r"^Microsoft\.WindowsCalculator_"),
    "blocco note": ("notepad", r"^Microsoft\.WindowsNotepad_|\\notepad\.exe$"),
    "esplora file": ("explorer", r"^Microsoft\.Windows\.Explorer$"),
    "impostazioni": ("ms-settings:", r"^windows\.immersivecontrolpanel_"),
    "pannello di controllo": ("control", r"^Microsoft\.Windows\.ControlPanel$"),
    "gestione attivita": ("taskmgr", r"\\taskmgr\.exe$"),
    "paint": ("mspaint", r"^Microsoft\.Paint_|\\mspaint\.exe$"),
    "strumento di cattura": ("snippingtool", r"^Microsoft\.ScreenSketch_|\\snippingtool\.exe$"),
    "connessione desktop remoto": ("mstsc", r"^Microsoft\.Windows\.RemoteDesktop$"),
    "pulizia disco": ("cleanmgr", r"\\cleanmgr\.exe$"),
    "mappa caratteri": ("charmap", r"\\charmap\.exe$"),
    "tastiera su schermo": ("osk", r"\\osk\.exe$"),
    "lente di ingrandimento": ("magnify", r"\\magnify\.exe$"),
    "foto": ("", r"^Microsoft\.Windows\.Photos_"),
    "fotocamera": ("", r"^Microsoft\.WindowsCamera_"),
    "orologio": ("", r"^Microsoft\.WindowsAlarms_"),
    "note adesive": ("", r"^Microsoft\.MicrosoftStickyNotes_"),
    "registratore": ("", r"^Microsoft\.WindowsSoundRecorder_"),
    "microsoft store": ("", r"^Microsoft\.WindowsStore_"),
    "lettore multimediale": ("", r"^Microsoft\.ZuneMusic_|^Microsoft\.Windows\.MediaPlayer"),
    "mappe": ("", r"^Microsoft\.WindowsMaps_"),
    "calendario": ("", r"(?i)windowslive\.calendar|^Microsoft\.OutlookForWindows_"),
    "meteo": ("", r"^Microsoft\.BingWeather_"),
}

# Il programma vero di una calcolatrice, qualunque sia la lingua del titolo.
_CALCOLATRICI = re.compile(r"(?i)(?:^|[\\/])(?:calculator(?:app)?|calc1?|win32calc|gnome-calculator|kcalc|galculator|mate-calc|qalculate(?:-\w+)?|speedcrunch|xcalc|elementary-calculator|"
                           r"deepin-calculator)(?:\.exe)?$")


def piatto(testo) -> str:
    """Tutto minuscolo, senza accenti, spazi doppi e virgolette."""
    t = unicodedata.normalize("NFKD", str(testo or "")).casefold()
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).replace("’", "'").split()).strip(" .,;:\"'«»")


_GENERI = {piatto(nome): genere for genere, nomi in _NOMI.items() for nome in nomi.split("|")}
_DAVANTI = re.compile(r"^(?:l'|la |il |lo |le |i |the |app |programma |applicazione |l'app |il programma |l'applicazione )+")


def genere(nome) -> str:
    """«Rechner», «Calculator», «la calcolatrice» -> «calcolatrice». "" = non e' uno di questi programmi."""
    n = piatto(nome)
    return _GENERI.get(n) or _GENERI.get(_DAVANTI.sub("", n)) or _GENERI.get(re.sub(r"\s+(?:app|di windows)$", "", n)) or ""


def comando(gen: str) -> str:
    """Come si apre su un Windows in qualunque lingua. "" = solo cercandola tra le app installate."""
    return WINDOWS.get(gen, ("", ""))[0]


# Come si chiamano da un terminale i programmi con una finestra: il comando aspetterebbe che l'utente la chiuda («notepad», 15 secondi persi e il programma ucciso, 24/12/2026).
_DAL_TERMINALE = {"winword": "Word", "excel": "Excel", "powerpnt": "PowerPoint", "outlook": "Outlook", "msedge": "Microsoft Edge", "chrome": "Google Chrome", "firefox": "Firefox", "wordpad": "WordPad",
                  "write": "WordPad", "vlc": "VLC", "gimp": "GIMP", "brave": "Brave", "opera": "Opera", "spotify": "Spotify", "photoshop": "Photoshop", "acrobat": "Acrobat",
                  **{c.rstrip(":"): g for g, (c, _id) in WINDOWS.items() if c}}
_LANCIA = re.compile(r"""^\s*(?:start\s+(?:"[^"]*"\s+)?|cmd\s+/c\s+)?(?:"(?P<tra>[^"]+)"|(?P<nome>[^\s"&|<>]+))(?P<resto>(?:\s+[^&|<>\n]*)?)$""", re.I)


def da_comando(comando) -> tuple[str, str]:
    """(il programma, il resto) quando il comando apre soltanto un programma con la sua finestra: «notepad», «start mspaint», «notepad C:\\conti.txt». ("", "") = e' un comando vero."""
    m = _LANCIA.match(str(comando or ""))
    if not m:
        return "", ""
    chi = re.split(r"[\\/]", (m["tra"] or m["nome"]).strip())[-1].lower()
    nome = _DAL_TERMINALE.get(re.sub(r"\.exe$", "", chi).rstrip(":"), "")
    return (nome, m["resto"].strip()) if nome and not re.search(r"(?:^|\s)(?:/\?|--?(?:headless|version|help|print\S*)\b)", m["resto"]) else ("", "")


def e_lei(gen: str, id_app: str) -> bool:
    """L'app installata con questa identita' e' di questo genere?"""
    regola = WINDOWS.get(gen, ("", ""))[1]
    return bool(regola and re.search(regola, id_app or "", re.I))


def terminale(id_app: str) -> bool:
    """Un'app che esegue comandi, dall'identita' che le da' Windows: il nome cambia con la lingua («Eingabeaufforderung»)."""
    return bool(re.search(r"(?i)^Microsoft\.(?:WindowsTerminal|PowerShell)|[\\/](?:cmd|powershell(?:_ise)?|pwsh|wt|bash|wsl|regedit|git-(?:bash|cmd))\.exe$", id_app or ""))


def e_una_calcolatrice(titolo: str = "", programma: str = "") -> bool:
    return bool(_CALCOLATRICI.search(programma or "")) or genere(titolo) == "calcolatrice"


# ------------------------------------------------------------------ i dati di una chiamata, scritti come capita
def nomi_di(detti) -> list[str]:
    """«file»: 5, {"nome": "a.txt"}, [["a.txt"]], [None]: sempre un elenco di nomi. Con un numero cadeva tutto, sul server e sul PC (25/12/2026)."""
    if detti is None or isinstance(detti, bool):
        return []
    if isinstance(detti, dict):
        detti = list(detti.values())
    return [x for y in detti for x in nomi_di(y)] if isinstance(detti, (list, tuple, set)) else [str(detti)]


def righe_di(testo) -> str:
    """«testo»: ["pane", "latte"] sono due righe: nel file finiva scritto «['pane', 'latte']»."""
    if isinstance(testo, dict):
        return "\n".join(righe_di(v) if str(k).strip().isdigit() else f"{k}: {righe_di(v)}" for k, v in testo.items())
    return "\n".join(righe_di(x) for x in testo) if isinstance(testo, (list, tuple)) else "" if testo is None else str(testo)


def dati_puliti(a: dict) -> dict:
    """Quelli di un'azione sui file: «file» e «nomi» sono elenchi, il resto e' testo."""
    return {**a, **{k: nomi_di(a[k]) for k in ("file", "nomi") if k in a and not isinstance(a[k], str)}, **{k: righe_di(a[k]) for k in ("testo", "cerca", "cartella", "in") if k in a and not isinstance(a[k], (str, bool))}}
