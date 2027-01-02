"""I file dell'utente sul suo PC: Desktop, Download, Documenti, Immagini, Musica, Video (24/12/2026).

«Metti le fatture in una cartella sul desktop», «rinomina le foto delle vacanze», «trova il contratto»: Jack ci provava col mouse dentro Esplora file, o con un
comando per ogni file e una conferma per ogni comando. Qui le fa come le farebbe il computer: subito, tutti i file in un colpo, controllando dopo che sia vero.

- Le cartelle sono quelle VERE dell'utente (spostate in OneDrive, su un altro disco, con un altro nome in un'altra lingua): lo dice il sistema.
- Niente si sovrascrive: se il nome c'e' gia', il nuovo diventa «nome (2)». Niente si cancella per sempre: al massimo il cestino. E si torna indietro (annulla).
- Mai le cartelle del sistema e dei programmi, quelle nascoste, i file con chiavi e password.

Gira sul PC, dentro Jack (azione «file_pc» di pc_strumenti.esegui), su Windows, Mac e Linux. Il permesso lo chiede il server, prima (ai_router._esegui_file).
"""
from __future__ import annotations

import base64
import codecs
import contextlib
import difflib
import errno
import fnmatch
import hashlib
import io
import itertools
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
import zipfile
from collections import OrderedDict
from datetime import datetime
from pathlib import Path

from . import cambia_parole, cestino, dappertutto, doppioni, gesti_delicati, insieme, mail_salvata, mani_file, nel_foglio, parole_dentro, programmi, righe_intere, scritte_foto
from .programmi import piatto

WINDOWS, SU_MAC = os.name == "nt", sys.platform == "darwin"
MOSTRATI = 120           # righe di un elenco
COI_PUNTI = 400          # e quando servono i punti delle foto: contarne solo una parte darebbe numeri falsi
TROVATI = 25
TEMPO_CERCA = 6.0        # secondi per cercare in tutte le cartelle dell'utente
TEMPO_ZIP = 90.0
MASSIMO_ZIP = 8 * 1024 ** 3
MASSIMO_LETTO = 6 * 1024 ** 2    # un documento da leggere: il filo con il server non porta di piu' (argini.FILO_LARGO)
LETTI_INSIEME = 12       # documenti letti in una volta sola
TEMPO_CERCA_FOTO = 12.0  # secondi per guardare dentro alle foto, quando la parola non c'e' ne' nei nomi ne' nei documenti
TEMPO_FOTO = 35.0        # secondi per leggere le parole di piu' foto insieme: il server ne aspetta 60
MASSIMO_FILE = 5000      # quanti in una volta
_TESTI = (".txt", ".md", ".csv", ".tsv", ".log", ".json", ".xml", ".html", ".htm", ".srt", ".ics", ".vcf", ".rtf", ".tex", ".ini", ".yaml", ".yml")
_ANCHE = (".gpx", ".tcx", ".kml", ".eml", ".emlx", ".msg")   # le tracce del GPS (traccia_gps.py) e le mail salvate (mail_salvata.py): li apre il server


class Errore(Exception):
    """Da dire a Jack cosi' com'e'."""


# ------------------------------------------------------------------ le cartelle dell'utente

_GUID = {"desktop": "B4BFCC3A-DB2C-424C-B029-7FE99A87C641", "download": "374DE290-123F-4565-9164-39C4925E467B", "documenti": "FDD39AD0-238F-46AF-ADB4-6C85480369C7",
         "immagini": "33E28130-4E1E-4676-835A-98395C3BC3BB", "musica": "4BD8D571-6D19-48D3-BE97-422220080E43", "video": "18989B1D-99B5-455B-841C-AB7C74E4DDFC"}
_XDG = {"desktop": "DESKTOP", "download": "DOWNLOAD", "documenti": "DOCUMENTS", "immagini": "PICTURES", "musica": "MUSIC", "video": "VIDEOS"}
_SOLITE = {"desktop": ("Desktop", "Scrivania"), "download": ("Downloads", "Scaricati"), "documenti": ("Documents", "Documenti"), "immagini": ("Pictures", "Immagini"),
           "musica": ("Music", "Musica"), "video": ("Movies", "Videos", "Video")}
COME = {"desktop": "Desktop", "download": "Download", "documenti": "Documenti", "immagini": "Immagini", "musica": "Musica", "video": "Video"}
_NOMI = {
    "desktop": "desktop|scrivania|bureau|escritorio|schreibtisch|area de trabalho|ambiente de trabalho|bureaublad|skrivbord|skrivebord|tyopoyta|pulpit|plocha|asztal|spatiu de lucru|рабочий стол|"
               "робочий стіл|работен плот|επιφανεια εργασιας|masaustu|デスクトップ|桌面|바탕 화면|바탕화면|سطح المكتب|שולחן העבודה|radna povrsina|namizje|man hinh nen|escriptori|toolaud|darbvirsma|darbalaukis",
    "download": "download|downloads|scaricati|scaricamenti|file scaricati|telechargements|descargas|transferencias|baixados|nedladdningar|hamtade filer|nedlastinger|overforsler|lataukset|pobrane|"
                "stazene|stazene soubory|prevzate|prevzate subory|letoltesek|descarcari|загрузки|завантаження|изтегляния|ληψεις|indirilenler|ダウンロード|下载|下載|다운로드|التنزيلات|הורדות|preuzimanja|"
                "preuzeto|prenosi|tai xuong|ดาวน์โหลด|डाउनलोड|baixades|unduhan|muat turun|allalaadimised|lejupielades|atsisiuntimai",
    "documenti": "documenti|i miei documenti|documents|my documents|documentos|dokumente|documenten|dokument|dokumenter|asiakirjat|tiedostot|dokumenty|dokumentumok|documente|документы|документи|εγγραφα|"
                 "belgeler|ドキュメント|文档|文件|문서|المستندات|מסמכים|dokumenti|tai lieu|เอกสาร|दस्तावेज़|dokumen",
    "immagini": "immagini|foto|le mie foto|pictures|my pictures|photos|images|imagenes|imagens|bilder|afbeeldingen|billeder|kuvat|obrazy|obrazky|kepek|imagini|изображения|зображення|картини|εικονες|"
                "resimler|ピクチャ|画像|图片|圖片|사진|الصور|תמונות|slike|hinh anh|รูปภาพ|चित्र|imatges|gambar",
    "musica": "musica|music|my music|musique|musik|muziek|musiikki|muzyka|hudba|zene|muzica|музыка|музика|μουσικη|muzik|ミュージック|音乐|音樂|음악|الموسيقى|מוזיקה|glazba|muzika|glasba|nhac|เพลง|संगीत",
    "video": "video|videos|my videos|filmati|film|movies|filmer|videot|wideo|videa|videok|videoclipuri|видео|відео|βιντεο|videolar|ビデオ|视频|影片|비디오|동영상|الفيديوهات|סרטונים|videozapisi",
}
_CHIAVI = {piatto(n): k for k, nomi in _NOMI.items() for n in nomi.split("|")}
_CASA = {piatto(n) for n in ("cartella utente|la mia cartella|cartella personale|home|user folder|benutzerordner|dossier personnel|carpeta personal|~").split("|")}
CESTINO = {piatto(n) for n in ("cestino|recycle bin|trash|bin|papierkorb|corbeille|papelera|papelera de reciclaje|lixeira|reciclagem|prullenbak|papperskorgen|papirkurv|roskakori|kosz|kos|lomtar|"
                               "cos de reciclare|корзина|кошик|кошче|καδος ανακυκλωσης|geri donusum kutusu|ごみ箱|回收站|資源回收筒|휴지통|سلة المحذوفات|סל המיחזור").split("|")}
QUESTO_PC = {piatto(n) for n in ("questo pc|risorse del computer|il mio computer|this pc|my computer|dieser pc|arbeitsplatz|ce pc|mon ordinateur|este equipo|mi pc|este computador|meu computador|deze pc|"
                                 "den har datorn|denne pc|tama tietokone|ten komputer|tento pocitac|ez a gep|acest pc|этот компьютер|цей пк|bu bilgisayar|此电脑|本機|내 pc|هذا الكمبيوتر").split("|")}
_VERE: dict = {}


def _da_windows(guid: str) -> str:
    import ctypes
    from ctypes import wintypes
    import uuid

    class Guid(ctypes.Structure):
        _fields_ = [("a", wintypes.DWORD), ("b", wintypes.WORD), ("c", wintypes.WORD), ("d", ctypes.c_ubyte * 8)]
    u = uuid.UUID(guid)
    g = Guid(u.time_low, u.time_mid, u.time_hi_version, (ctypes.c_ubyte * 8)(*u.bytes[8:]))
    dove = ctypes.c_wchar_p()
    try:
        return dove.value or "" if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(g), 0, None, ctypes.byref(dove)) == 0 else ""
    finally:
        ctypes.windll.ole32.CoTaskMemFree(dove)


def _da_linux() -> dict[str, str]:
    base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "user-dirs.dirs"
    try:
        righe = dict(re.findall(r'^XDG_(\w+)_DIR="([^"\n]+)"', base.read_text(encoding="utf-8"), re.M))
    except OSError:
        return {}
    return {k: righe[x].replace("$HOME", str(Path.home())) for k, x in _XDG.items() if x in righe}


def cartelle() -> dict[str, Path]:
    """Le cartelle vere dell'utente che ci sono davvero su questo computer."""
    if not _VERE:
        dette = _da_linux() if not WINDOWS else {}
        for k in _GUID:
            try:
                detta = _da_windows(_GUID[k]) if WINDOWS else dette.get(k, "")
            except Exception:  # noqa: BLE001
                detta = ""
            for p in ([Path(detta)] if detta else []) + [Path.home() / n for n in _SOLITE[k]]:
                if p.is_dir() and p.resolve() != Path.home().resolve():
                    _VERE[k] = p.resolve()
                    break
    return dict(_VERE)


def nota(nome) -> str:
    """«Scaricati», «la cartella Download», «my documents» -> la sua chiave. "" = non e' una di queste."""
    n = piatto(nome)
    return _CHIAVI.get(n) or _CHIAVI.get(_SENZA_CARTELLA.sub("", n)) or ""


_SENZA_CARTELLA = re.compile(r"^(?:l'|la |il |lo |le |i |gli |the |la mia |le mie |i miei |my )?(?:(?:cartella|directory|folder|ordner|dossier|carpeta|pasta|map) )?(?:l'|la |il |lo |le |i |gli |dei |degli |delle |del |the |my )?"
                             r"(?:di )?(?=\S)")
_LUOGHI = "|".join(sorted((re.escape(n) for n in _CHIAVI), key=len, reverse=True))
# «Fatture sul desktop», «la cartella Foto vacanze che sta sulla scrivania», «gatto.jpg nei Download»: da provare su un testo gia' «piatto», con gli spazi uno per volta
_CHE_STA = re.compile(rf"^(.+?),? (?:che (?:sta|stanno|è|e'|c'è|ho|si trova) |salvat[oaie] )?(?:sul|sulla|nella cartella|nel|nella|nei|nelle|negli|in|dentro|on(?: the| my)?|in(?: the| my)?|auf(?: dem)?|im|sur(?: le)?|dans|en(?: el| la)?|no|na) "
                      rf"(?:la |il |cartella |my |the |mie |miei )*({_LUOGHI})$")


def bella(p: Path) -> str:
    """Un percorso come lo direbbe una persona: «Desktop/Fatture»."""
    for k, base in sorted(cartelle().items(), key=lambda x: -len(str(x[1]))):
        if p == base:
            return COME[k]
        if base in p.parents:
            return f"{COME[k]}/{p.relative_to(base).as_posix()}"
    casa = Path.home().resolve()
    return f"~/{p.relative_to(casa).as_posix()}" if casa in p.parents else str(p)


def _nascosto(p: Path) -> bool:
    if p.name.startswith((".", "~$")) or p.name.lower() in ("desktop.ini", "thumbs.db", "ntuser.dat") or p.name.lower().startswith("ntuser."):
        return True
    if not WINDOWS:
        return False
    try:
        return bool(getattr(os.lstat(p), "st_file_attributes", 0) & 0x6)  # nascosto o di sistema
    except OSError:
        return False


# I programmi stanno in una cartella con questo nome anche su un altro disco, e «Windows.old» e' il Windows di prima.
_DEI_PROGRAMMI = re.compile(r"(?i)program files(?: \(x86\))?|programdata|windows(?:\.old|\.~\w+)?|winnt|\$.*")
_INSTALLATI = re.compile(r"(?i)programmi|programs|programme|programmes|archivos de programa|programas")


def _si_puo(p: Path, cambiare: bool = False) -> Path:
    """Quel posto e' dell'utente? Mai il sistema, i programmi, le cartelle nascoste, le chiavi. «cambiare»: spostarlo, rinominarlo, buttarlo."""
    from . import pc_strumenti
    casa = Path.home().resolve()
    if pc_strumenti._di_sistema(p):
        raise Errore(f"{p} e' una cartella del sistema o dei programmi: li' non tocco niente.")
    if casa in p.parents:
        dentro = p.relative_to(casa).parts
        if any(x.startswith(".") for x in dentro) or dentro[0].lower() in ("appdata", "library", "snap"):
            raise Errore(f"{bella(p)} e' una cartella nascosta dei programmi: li' non tocco niente.")
    elif p != casa:
        parti = [x.lower() for x in p.parts[1:]]
        if p.parent == p and cambiare or parti and (parti[0] in ("users", "home", "recovery", "boot", "perflogs", "msocache", "system volume information", "private", "root", "opt", "srv", "applications", "cores")
                                                    or _DEI_PROGRAMMI.fullmatch(parti[0]) or cambiare and _INSTALLATI.fullmatch(parti[0])):
            raise Errore(f"{p} non e' una cartella dell'utente: li' non vado.")
    if cambiare and (p == casa or {p, p.resolve()} & {*cartelle().values()} or p.parent == p):
        raise Errore(f"{bella(p)} e' una delle cartelle principali dell'utente: non si sposta e non si rinomina. Lavora su quello che c'e' dentro.")
    if pc_strumenti._segreto(p.name):
        raise Errore(f"{p.name} contiene chiavi o password: non lo tocco. Se serve, lo fa l'utente a mano.")
    return p


def _percorso(testo: str) -> Path | None:
    """Un percorso scritto per intero, o che comincia da una cartella nota («Desktop/Fatture»). None = e' solo un nome. L'ultimo pezzo non si segue: «Desktop/Lavoro», se e' un
    collegamento a una cartella dei Documenti, resta quello sul desktop (24/12/2026: «togli Lavoro dal desktop» buttava la cartella vera)."""
    from . import pc_strumenti
    t = str(testo or "").strip().strip("\"'«»").strip()
    pc_strumenti._non_fuori_casa(t)
    p = Path(os.path.expandvars(os.path.expanduser(t)))
    if p.is_absolute():
        return mani_file.senza_seguire(p)
    pezzi = [x for x in re.split(r"[\\/]+", t) if x not in ("", ".")]
    if ".." in pezzi:
        raise Errore("Niente «..» nei percorsi: scrivi il nome della cartella (es. «Desktop/Fatture»).")
    if not pezzi:
        return None
    vere = cartelle()
    if len(pezzi) == 1 and piatto(t) in _CASA:
        return Path.home().resolve()
    if (k := nota(pezzi[0])) and k in vere:
        return mani_file.senza_seguire(vere[k].joinpath(*pezzi[1:])) if pezzi[1:] else vere[k]
    if len(pezzi) == 1 and (m := _CHE_STA.match(piatto(t))) and _CHIAVI[m[2]] in vere:
        nome = next((t[:i] for i in range(len(t), 0, -1) if piatto(t[:i]) == piatto(m[1])), m[1])   # con le sue maiuscole: «Fatture», non «fatture»
        return mani_file.senza_seguire(_giusto(vere[_CHIAVI[m[2]]], _senza_cartella(nome)))
    return None


def _senza_cartella(nome: str) -> str:
    return re.sub(r"(?i)^(?:(?:la|il|l'|una|the|a)\s+)?(?:(?:cartella|folder|ordner|dossier|carpeta|pasta|file)\s+)?(?:nuova\s+|new\s+)?(?:chiamata\s+)?", "", nome.strip()).strip("\"'«» ")


_CON_TIPO = re.compile(r"(?i)\.(?=[a-z0-9]{1,5}$)[a-z0-9]*[a-z][a-z0-9]*$")   # «.pdf» in fondo al nome


def _si_chiama(vero: str, detto: str, cartella: bool) -> bool:
    """«contratto» e' «contratto.pdf»; ma «contratto.pdf» non e' «contratto.pdf.p7m», e la cartella «Fatture» non e' «Fatture.2024»."""
    return piatto(vero) == piatto(detto) or not cartella and not _CON_TIPO.search(detto.strip()) and piatto(vero.rsplit(".", 1)[0]) == piatto(detto)


def _giusto(dove: Path, nome: str) -> Path:
    """Il file con quel nome li' dentro, anche scritto con altre maiuscole, accenti o senza estensione. Se non c'e', il percorso cosi' com'e'."""
    p = dove / nome
    if os.path.lexists(p):
        return p
    try:
        dentro = [x for x in dove.iterdir()]
    except OSError:
        return p
    n = piatto(nome)
    for prova in (lambda x: piatto(x.name) == n, lambda x: _si_chiama(x.name, nome, x.is_dir())):
        trovati = [x for x in dentro if prova(x)]
        if len(trovati) == 1:
            return trovati[0]
    return p


def _posto_per(nome: str, vicino: Path | None) -> str:
    """Dove starebbe una cartella nuova di cui si sa solo il nome: accanto a una che si chiama quasi cosi' («Assemblea 14 gennaio» per «Assemblea 21 gennaio»), o dove sono i file (26/12/2026)."""
    prima = re.match(r"[^\W\d_]{4,}", nome)
    simili = _gira(cartelle().values(), lambda n, _p: piatto(n).startswith(piatto(prima[0])), solo_cartelle=True)[0] if prima else []
    posti = {Path(x["p"]).parent for x in simili}
    li = posti.pop() if len(posti) == 1 else vicino
    return bella(li / nome) if li is not None else f"Desktop/{nome}"


def cartella(testo, creare: bool = False, vicino: Path | None = None) -> Path:
    """La cartella che dice Jack: una nota, un percorso, o il nome di una che sta nelle cartelle dell'utente. vicino: la cartella dei file di cui si parla."""
    t = str(testo or "").strip()
    if not t:
        raise Errore("Di' in quale cartella: «Desktop», «Download», «Documenti», «Immagini»… o «Desktop/Fatture».")
    p = _percorso(t)
    if p is None:
        nome = _senza_cartella(t)
        trovate = [x for x in (_giusto(base, nome) for base in cartelle().values()) if x.is_dir()] or [Path(x["p"]) for x in _gira(cartelle().values(), lambda n, _p: piatto(n) == piatto(nome), solo_cartelle=True)[0]]
        if len(trovate) > 1:
            raise Errore(f"Ci sono piu' cartelle «{nome}»: {', '.join(bella(x) for x in trovate[:8])}. Di' quale, col percorso.")
        if not trovate and creare and (dentro := re.split(r"[\\/](?=[^\\/]*$)", nome))[1:]:   # «Casa/2026», e «Casa» sta nei Documenti: si crea li' dentro, non un'altra «Casa» sul Desktop (26/12/2026)
            try:
                trovate = [cartella(dentro[0]) / _nome_buono(dentro[1])]
            except Errore as exc:
                if "piu' cartelle" in str(exc):
                    raise
        if not trovate:
            raise Errore(f"Non trovo una cartella «{nome}» in {', '.join(COME[k] for k in cartelle())}." + (f" Per crearla scrivi dove: «{_posto_per(nome, vicino)}»." if creare else ""))
        p = trovate[0]
    p = p.resolve()   # qui si va DENTRO: conta la cartella vera
    _si_puo(p)
    if not p.is_dir():
        vicino = _giusto(p.parent, p.name)
        if vicino.is_dir():
            return vicino.resolve()
        if vicino.is_file():
            raise Errore(f"{bella(vicino)} e' un file, non una cartella: per leggerlo azione «leggi» con «file»: «{bella(vicino)}».")
        if not creare and (li := _seguito(p)) is not None and li.is_dir():
            return _si_puo(li.resolve())
        if not creare:
            raise Errore(f"{bella(p)} non c'e'{_dove_l_ho_messo(p)}." + (f" In {bella(p.parent)}{_che_c_e(p.parent)}." if p.parent.is_dir() else ""))
        if not p.parent.is_dir() and not (p.parent.parent.is_dir()):
            raise Errore(f"{bella(p.parent)} non c'e'.")
    return p


def _che_c_e(d: Path) -> str:
    dentro = _pochi(d)
    return " non c'e' niente" if dentro == "niente" else f" ci sono: {dentro}"


def _finito(p: Path) -> Path | None:
    """Dov'e' adesso quello che stava li', se in questa chat l'ha spostato o rinominato Jack. None = non l'ha toccato lui, non c'e' piu', o non si sa quale (nello stesso posto ce ne sono stati due)."""
    _riprendi()
    pari = lambda x: os.path.normcase(str(x))  # noqa: E731 - su Windows «NOCERA» e «Nocera» sono lo stesso file
    coppie = [(str(da), str(a)) for c in _FATTI.get(insieme.chat_adesso() or "", []) if c.get("che") in ("sposta", "rinomina") for da, a in c.get("coppie") or [] if da]   # dalla piu' vecchia: una cosa puo' essere stata spostata due volte
    if not any(pari(p) == pari(da) or pari(p).startswith(pari(da) + os.sep) for da, _a in coppie):   # «contratto Nocera» senza .pdf
        nomi = {da for da, _a in coppie if pari(Path(da).parent) == pari(p.parent) and _si_chiama(Path(da).name, p.name, False)}
        if len(nomi) != 1:
            return None
        p = Path(nomi.pop())
    qui, partito = str(p), False
    for da, a in coppie:
        if pari(qui) == pari(da) or pari(qui).startswith(pari(da) + os.sep):
            qui, partito = a + qui[len(da):], True
        elif partito and pari(p) == pari(da):
            return None
    return Path(qui) if partito and pari(qui) != pari(p) and os.path.lexists(qui) else None


_SEGUITI = threading.local()   # in questa chiamata: quello che Jack ha cercato dove stava prima che lo spostasse


def _seguito(p: Path, a: dict | None = None) -> Path | None:
    """«contratto NOCERA.pdf» in Cantieri, che Jack ha appena messo in Carte: ci si va da soli, e il risultato lo dice (25/12/2026). Non per buttarlo: quello lo chiede di nuovo, sapendo dov'e'."""
    q = None if (a or {}).get("azione") == "cestina" else _finito(p)
    if q is not None:
        _SEGUITI.note = [*getattr(_SEGUITI, "note", []), (p.name, q)]
    return q


def _nota_seguiti() -> str:
    note = list(dict.fromkeys(getattr(_SEGUITI, "note", [])))
    detti = [f"«{q.name}» l'avevi gia' spostato tu in {bella(q.parent)}" if _si_chiama(q.name, nome, False) else f"«{nome}» adesso e' {bella(q)}, l'avevi cambiato tu" for nome, q in note[:3]]
    return "; ".join(detti) + (f"; e cosi' altri {len(note) - 3}" if len(note) > 3 else "") + (": sono andato li'." if len(note) == 1 else ": sono andato dove stanno adesso.") if note else ""


def _dove_l_ho_messo(p: Path) -> str:
    """Non c'e' piu' perche' l'ha spostata Jack in questa chat: lo si dice, con dove sta adesso."""
    qui = _finito(p)
    return f" piu': l'hai spostata tu, adesso e' {bella(qui)} (per rimetterla com'era: azione «annulla»)" if qui is not None else ""


def _pochi(d: Path, quanti: int = 12) -> str:
    try:
        nomi = sorted((x.name + ("/" if x.is_dir() else "") for x in d.iterdir() if not _nascosto(x)), key=str.lower)
    except OSError:
        return "(non si legge)"
    return ", ".join(nomi[:quanti]) + (f" e altri {len(nomi) - quanti}" if len(nomi) > quanti else "") or "niente"


# ------------------------------------------------------------------ guardare

_TIPI = {
    "foto": "jpg jpeg png heic heif webp gif bmp tif tiff raw cr2 nef arw dng", "video": "mp4 mov avi mkv wmv webm m4v 3gp", "musica": "mp3 m4a wav flac ogg wma aac",
    "pdf": "pdf", "word": "doc docx odt rtf", "excel": "xls xlsx xlsm ods csv", "powerpoint": "ppt pptx odp", "zip": "zip rar 7z tar gz", "testo": "txt md",
}
_TIPI = {k: frozenset(v.split()) for k, v in _TIPI.items()}
_ESTENSIONI = frozenset(x for v in _TIPI.values() for x in v) | frozenset(
    ("html htm xml json yaml yml ini log css js ts py java c cpp h cs php sql db sqlite psd ai svg eps indd xd fig exe msi dmg pkg deb rpm appimage iso img apk epub mobi azw3 pages numbers key gdoc gsheet "
     "eml msg ics vcf p7m p7s sig bak tmp dwg dxf stl step obj blend ttf otf woff woff2 srt sub vtt torrent jar bat cmd ps1 sh lnk url webloc one accdb mdb pub vsd vsdx wps tsv tex opus aiff mid flv ts mts m2ts "
     "dotx xltx potx pps ppsx docm pptm xlsb xps oxps cbr cbz djvu").split())
_TIPO_DETTO = {"foto": "foto", "fotografia": "foto", "fotografie": "foto", "immagine": "foto", "immagini": "foto", "photo": "foto", "photos": "foto", "image": "foto", "images": "foto", "picture": "foto", "pictures": "foto",
               "video": "video", "filmato": "video", "filmati": "video", "canzone": "musica", "canzoni": "musica", "musica": "musica", "audio": "musica", "pdf": "pdf", "word": "word", "excel": "excel",
               "powerpoint": "powerpoint", "zip": "zip", "txt": "testo"}
_VUOTE = frozenset(piatto(x) for x in ("il lo la i gli le l un uno una di del dello della dei degli delle d da dal in nel nella nei su sul per con a al alla e o che mio mia miei mie file documento documenti cartella "
                                       "the of my for a an and file files document folder der die das und mein meine datei le la les de du des mon ma mes fichier el los las mi mis archivo").split())


_DATA_NEL_NOME = re.compile(r"(?<!\d)((?:19[89]|20[0-4])\d)([-_.]?)(0[1-9]|1[0-2])\2(0[1-9]|[12]\d|3[01])(?!\d)")


def _quando(p: Path, st) -> float:
    """Per una foto conta quando e' stata scattata, o la data che ha nel nome («IMG-20240203-WA0007.jpg», quelle di WhatsApp dentro non ce l'hanno); per il resto l'ultima modifica.
    Le foto che stanno solo su OneDrive non si aprono: aprirle vuol dire scaricarle, tutte."""
    if p.suffix.lower().lstrip(".") in ("jpg", "jpeg", "tif", "tiff", "heic", "webp") and not getattr(st, "st_file_attributes", 0) & 0x441000:
        try:
            from PIL import Image
            with Image.open(p) as img:
                e = img.getexif()
                detto = e.get_ifd(0x8769).get(0x9003) or e.get(0x0132)
            if detto:
                return datetime.strptime(str(detto).strip("\x00 ")[:19], "%Y:%m:%d %H:%M:%S").timestamp()
        except Exception:  # noqa: BLE001 - senza data dentro, o un formato che non si apre
            pass
    if p.suffix.lower().lstrip(".") in _TIPI["foto"] | _TIPI["video"] and (m := _DATA_NEL_NOME.search(p.stem)):
        with contextlib.suppress(ValueError, OverflowError, OSError):
            detto = datetime(int(m[1]), int(m[3]), int(m[4]), 12)
            if detto.date() != datetime.fromtimestamp(st.st_mtime).date() and detto <= datetime.now():
                return detto.timestamp()
    return st.st_mtime


def punto(p: Path) -> tuple[float, float] | None:
    """Dove e' stata scattata una foto (latitudine, longitudine), se il telefono ce l'ha scritto dentro. Le foto che stanno solo su OneDrive non si aprono: aprirle vuol dire scaricarle."""
    try:
        if getattr(p.stat(), "st_file_attributes", 0) & 0x441000:
            return None
        from PIL import Image
        with Image.open(p) as img:
            g = img.getexif().get_ifd(0x8825)
        lati = []
        for verso, quanto, meno, massimo in ((1, 2, "S", 90), (3, 4, "W", 180)):
            gradi, minuti, secondi = (float(x) for x in g[quanto])
            v = gradi + minuti / 60 + secondi / 3600
            if not 0 <= v <= massimo:   # anche «non un numero»
                return None
            lati.append(-v if str(g.get(verso) or "").strip("\x00 ").upper().startswith(meno) else v)
        return (lati[0], lati[1]) if any(lati) else None   # 0, 0 e' il mare davanti all'Africa: il telefono non aveva ancora trovato il punto
    except Exception:  # noqa: BLE001 - senza punto dentro, o un formato che non si apre
        return None


def _punto_detto(p: Path) -> str:
    return f"scattata nel punto {q[0]:.6f}, {q[1]:.6f}" if (q := punto(p)) else "senza il punto dello scatto"


def _peso(n: int) -> str:
    for u in ("byte", "KB", "MB", "GB"):
        if n < 1024 or u == "GB":
            return f"{n:.0f} {u}" if u == "byte" or n >= 100 else f"{n:.1f} {u}".replace(".", ",")
        n /= 1024
    return str(n)


def _data(t: float) -> str:
    return datetime.fromtimestamp(t).strftime("%d/%m/%Y %H:%M")


def _dentro(d: Path, foto: bool = False) -> list[dict]:
    voci = []
    try:
        for x in os.scandir(d):
            p = Path(x.path)
            if _nascosto(p):
                continue
            try:
                st = x.stat()
                voci.append({"p": p, "n": x.name, "d": x.is_dir(), "b": st.st_size, "t": _quando(p, st) if foto and not x.is_dir() else st.st_mtime, "arrivo": max(st.st_mtime, st.st_ctime)})
            except OSError:
                continue
    except OSError as exc:
        raise Errore(f"{bella(d)} non si lascia leggere ({exc.strerror or 'accesso negato'}).") from exc
    return voci


def _in_ordine(voci: list[dict], ordina: str) -> list[dict]:
    o = piatto(ordina)
    if re.search(r"recent|nuov|new", o):
        return sorted(voci, key=lambda v: (-v["t"], v["n"].lower()))
    if re.search(r"dat|vecch|old|time", o):
        return sorted(voci, key=lambda v: (v["t"], v["n"].lower()))
    if re.search(r"grand|dimens|peso|size|big", o):
        return sorted(voci, key=lambda v: -v["b"])
    return sorted(voci, key=lambda v: (not v["d"], [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", piatto(v["n"]))]))  # «foto 2» prima di «foto 10»


def _parole(testo) -> tuple[list[str], frozenset]:
    """Le parole da cercare nel nome e i tipi di file («il contratto in pdf», «foto del mare»)."""
    parole, tipi = [], set()
    for w in re.findall(r"[^\W_]+", piatto(testo)):
        if w in _TIPO_DETTO:
            tipi |= _TIPI[_TIPO_DETTO[w]]
        elif w not in _VUOTE and (len(w) > 1 or w.isdigit()):
            parole.append(w)
    return parole, frozenset(tipi)


def _va_bene(nome: str, filtro: str) -> bool:
    if any(c in filtro for c in "*?"):
        # «*.jpg, *.png» sono due gruppi; la virgola di «Rossi, Mario*.pdf» fa parte del nome.
        gruppi = [g.strip() for f in re.split(r"[;|]", filtro) for g in (f.split(",") if all(x.strip().startswith("*") for x in f.split(",")) else [f]) if g.strip()]
        return any("." not in nome if g == "*." else fnmatch.fnmatch(piatto(nome), piatto(g)) for g in gruppi)
    parole, tipi = _parole(filtro)
    est = nome.rsplit(".", 1)[-1].lower() if "." in nome else ""
    n = piatto(nome)
    return (not tipi or est in tipi) and all(w in n for w in parole)


def elenca(a: dict) -> dict:
    if _e_il_cestino(a.get("cartella")):
        return _elenco_del_cestino(str(a.get("cerca") or "").strip())
    d = cartella(a.get("cartella"))
    if not d.is_dir():
        raise Errore(f"{bella(d)} non e' una cartella.")
    voci = _dentro(d, foto=d != cartelle().get("download"))   # nei Download conta quando e' arrivata, anche per una foto scattata anni fa
    filtro = str(a.get("cerca") or "").strip()
    if filtro:
        voci = [v for v in voci if _va_bene(v["n"], filtro)]
    voci = _in_ordine(voci, str(a.get("ordina") or ""))
    sotto, file = [v for v in voci if v["d"]], [v for v in voci if not v["d"]]
    testa = f"{bella(d)} ({d})" + (f", solo «{filtro}»" if filtro else "") + f": {_quanti(len(sotto), 'cartella', 'cartelle')}, {len(file)} file."
    fine = time.monotonic() + 0.4   # contare e' un attimo, ma un disco di rete puo' essere lento
    mostrati = COI_PUNTI if a.get("punti") else MOSTRATI
    righe = [f"- {v['n']}/{_quanti_dentro(v['p'], fine)}" if v["d"] else f"- {v['n']} — {_peso(v['b'])}, {_data(v['t'])}" for v in voci[:mostrati]]
    if a.get("punti"):   # «dentro ogni foto c'è scritto il punto dove l'ho scattata»: lo chiede il server, solo quando l'utente parla del posto (2/1/2027)
        fine = time.monotonic() + 6
        righe = [r + (f", {_punto_detto(v['p']) if time.monotonic() < fine else 'punto non ancora letto'}" if not v["d"] and scritte_foto.e_foto(v["n"]) else "") for r, v in zip(righe, voci)]
    if len(voci) > mostrati:
        righe.append(f"… altri {len(voci) - mostrati}: restringi con «cerca».")
    if len(file) > 2:   # «qual è il più grande?», «l'ultimo che ho scaricato?», «quanto occupano?»: si chiede ogni giorno, e il conto lo fa il codice
        grande, ultimo = max(file, key=lambda v: v["b"]), max(file, key=lambda v: v["arrivo"])
        righe.append(f"Il piu' grande: {grande['n']} ({_peso(grande['b'])}). L'ultimo arrivato o cambiato: {ultimo['n']} ({_data(ultimo['arrivo'])}). In tutto {_peso(sum(v['b'] for v in file))}.")
    righe += _identici([v["p"] for v in file])
    if len(sotto) == 1 and not file and not filtro and not a.get("dentro") and os.path.isdir(sotto[0]["p"]):   # c'e' solo quella: quello che cerca sta li'
        with contextlib.suppress(Errore):
            righe += ["", "Dentro c'e': " + elenca({"cartella": str(sotto[0]["p"]), "ordina": a.get("ordina"), "dentro": True})["testo"]]
    return {"testo": "\n".join([testa, *righe])}


def _identici(file: list[Path]) -> list[str]:
    """Quali sono lo stesso file con un altro nome: dai nomi non si capisce («IMG_2219 (1).jpg» era un'altra foto, 24/12/2026)."""
    uguali, intero, saltati = doppioni.gruppi(file, 0.8)
    intero = intero and not saltati
    if uguali:
        return ["Identici, stesso contenuto byte per byte: " + "; ".join(" = ".join(p.name for p in g[:6]) for g in uguali[:20]) + ("; …" if len(uguali) > 20 else "")
                + (". Gli altri sono diversi, anche se il nome si somiglia." if intero else ". Gli altri non li ho confrontati tutti.")]
    if intero and (copie := [p.name for p in file if doppioni.sembra_una_copia(p)]):
        return [f"Nessuno e' identico a un altro: {_elenco(copie, 4)} {'ha' if len(copie) == 1 else 'hanno'} un nome da copia, ma il contenuto e' diverso."]
    return [f"Se {_elenco([p.name for p in saltati], 4)} {'e uguale' if len(saltati) == 1 else 'sono uguali'} a un altro file non lo so: {_perche_saltati(saltati)}.".replace(" e uguale", " e' uguale")] if saltati else []


def _perche_saltati(saltati: list[Path]) -> str:
    return "stanno solo su OneDrive, e per confrontarli andrebbero prima scaricati" if any(doppioni.solo_lontano(p) for p in saltati) else "non si lasciano leggere"


def _quanti_dentro(d: Path, fine: float) -> str:
    """« (5 file)», « (vuota)»: «2 cartelle, 0 file» faceva dire a Jack che le foto non c'erano piu', senza aver guardato dentro (24/12/2026). "" = non si sa."""
    cartelle_, file = 0, 0
    try:
        for x in os.scandir(d):
            if time.monotonic() > fine or cartelle_ + file >= 2000:
                return ""
            if not _nascosto(Path(x.path)):
                dentro = x.is_dir()
                cartelle_, file = cartelle_ + dentro, file + (not dentro)
    except OSError:
        return ""
    return " (" + (", ".join([*([_quanti(cartelle_, "cartella", "cartelle")] if cartelle_ else []), *([f"{file} file"] if file else [])]) or "vuota") + ")"


def _quanti(n: int, uno: str, tanti: str) -> str:
    return f"{n} {uno if n == 1 else tanti}"


_SALTA = {"node_modules", "__pycache__", "venv", ".venv", "site-packages", "appdata", "library", "$recycle.bin"}


_DI_JACK_CODE = "jack code"   # Documenti/Jack Code: le cartelle delle sessioni, che si chiamano come la richiesta («Apri Photoshop e schiarisci la foto»)


def _gira(basi, prova, solo_cartelle: bool = False, massimo: int = 400, tempo: float = TEMPO_CERCA, salta: str = "") -> tuple[list[dict], bool]:
    """Tutte le cartelle dell'utente, prima quelle vicine: (trovati, finito il tempo?)."""
    fine, trovati, coda, viste = time.monotonic() + tempo, [], list(dict.fromkeys(basi)), set()
    while coda:
        d = coda.pop(0)
        if d in viste:
            continue
        viste.add(d)
        if time.monotonic() > fine or len(trovati) >= massimo:
            return trovati, True
        try:
            for x in os.scandir(d):
                p = Path(x.path)
                if x.name.lower() in _SALTA or x.name.lower() == salta or _nascosto(p):
                    continue
                e_dir = x.is_dir(follow_symlinks=False)
                if (e_dir or not solo_cartelle) and prova(x.name, p):
                    st = x.stat()
                    trovati.append({"p": p, "n": x.name, "d": e_dir, "b": st.st_size, "t": st.st_mtime})
                if e_dir:
                    coda.append(p)
        except OSError:
            continue
    return trovati, False


_FRA_ASTERISCHI = re.compile(r"\*?([^\W\d_]{3,}(?:[ *'’-]{1,3}[^\W_]{2,}){0,6})\*?(?:\.\*|\.(\w{2,5}))?")


def _a_parole(filtro: str) -> str:
    """«*vernice*» e' «vernice», «*fattura*marzo*.pdf» e' «fattura marzo pdf»: con gli asterischi non si guardava dentro ai documenti, e la risposta era che non c'era niente (26/12/2026).
    «*.pdf», «IMG_*.jpg» e «foto_0*» restano gruppi."""
    m = _FRA_ASTERISCHI.fullmatch(filtro.strip()) if "*" in filtro and "?" not in filtro else None
    tipo = next((w for w, k in _TIPO_DETTO.items() if m[2].lower() in _TIPI[k]), "") if m and m[2] else ""   # «.docx» si dice «word»
    return " ".join([*m[1].replace("*", " ").split(), *([tipo] if tipo else [])]) if m and (tipo or not m[2]) else filtro


def _voto(filtro: str, vicine=None):
    """La funzione che dice quanto un file somiglia a «filtro»: 1 = ha tutte le parole nel nome, 0 = nessuna. vicine: {parola: [quelle che dicono lo stesso]}, che valgono un po' meno."""
    jolly, (parole, tipi) = any(c in filtro for c in "*?"), _parole(filtro)
    come = parole_dentro.ricerche(parole, vicine) if isinstance(vicine, dict) and vicine and not jolly else ()

    def voto(n: str, p: Path) -> float:
        if jolly:
            return 1.0 if _va_bene(n, filtro) else 0.0
        if tipi and n.rsplit(".", 1)[-1].lower() not in tipi:
            return 0.0
        if not parole:
            return 1.0
        nome, sopra = piatto(n), piatto(" ".join(p.parent.parts[-3:]))
        punti = [1.0 if w in nome or len(w) > 4 and w[:-1] in nome else 0.6 if w in sopra else 0.0 for w in parole]
        if come and not all(punti):   # «la polizza della macchina», e il file si chiama «assicurazione auto.pdf»
            punti = [x or 0.8 * y for x, y in zip(punti, parole_dentro.punti(nome.replace("_", " "), come), strict=True)]
        return sum(punti) / len(parole)
    return voto


def _di_una_chat(p: Path) -> bool:
    """La cartella vuota che Jack fa da solo per una chat di Jack Code: si chiama come la domanda, e cercando «contratto» usciva lei (24/12/2026)."""
    if p.parent.name != "Jack Code":
        return False
    try:
        return not any(True for _ in os.scandir(p))
    except OSError:
        return False


_SIGLE = frozenset("haccp isee imu tari tasi iva cud cu irpef inps inail spid cie pec asl ags durc scia cila ape rspp dvr rca rc gdpr iban bic ral tfr naspi unico dsu cqc pos pin puk ddt pdf isbn ean sdi aire ztl usb".split())


def _e_una_sigla(filtro: str) -> bool:
    """«haccp», «isee», «730», una parola sola e precisa: chi ce l'ha scritta dentro e' quello giusto, e uno con altre parole della richiesta non gli passa davanti (1/1/2027: fra due attestati aveva aperto quello sbagliato)."""
    t = filtro.strip()
    if not re.fullmatch(r"\w{2,40}", t) or re.fullmatch(r"(?:19|20)\d\d", t):   # un anno sta scritto dappertutto
        return False
    return t.lower() in _SIGLE or any(c.isdigit() for c in t) or len(t) <= 6 and (t.isupper() or not re.search(r"[aeiouyàèéìòù]", t.lower()))   # «casa», «luce», «mutuo» sono parole come le altre


def cerca(a: dict) -> dict:
    """Un file di cui si sa solo qualche parola, anche senza sapere dove sta: contano il nome e le cartelle in cui si trova."""
    filtro = str(a.get("cerca") or "").strip()
    if not filtro:
        if str(a.get("cartella") or "").strip():
            return elenca(a)   # «cerca nei Download», senza dire che cosa: si vede che cosa c'e', invece di un errore e un'altra domanda (24/12/2026)
        raise Errore("Di' che cosa cercare: qualche parola del nome (es. «contratto affitto»).")
    if _e_il_cestino(a.get("cartella")):
        return _elenco_del_cestino(filtro)
    filtro, vicine = _a_parole(filtro), a.get("vicine") if isinstance(a.get("vicine"), dict) else None
    basi, voto = [cartella(a["cartella"])] if str(a.get("cartella") or "").strip() else list(cartelle().values()), _voto(filtro, vicine)
    trovati, tagliato = _gira(basi, lambda n, p: voto(n, p) > 0, massimo=3000, tempo=float(a.get("tempo") or TEMPO_CERCA))
    trovati = [v for v in trovati if not (v["d"] and _di_una_chat(v["p"]))]
    for v in trovati:
        v["voto"] = voto(v["n"], v["p"])
    buoni = [v for v in trovati if v["voto"] >= 0.99] or [v for v in trovati if v["voto"] >= 0.5]
    buoni.sort(key=lambda v: (-v["voto"], -v["t"]))
    dove = ", ".join(bella(b) for b in basi)
    esatti = bool(buoni) and buoni[0]["voto"] >= 0.99
    mute: list[dict] = []
    dentro, a_meta = ([], False) if esatti and not a.get("dentro") else _scritto_dentro(basi, filtro, float(a.get("tempo") or parole_dentro.TEMPO), a.get("parole_sue"), mute, vicine)
    uno = lambda v: f"- {bella(v['p'])}, {_data(v['t'])}" + (f" — «{v['riga']}»" if v["riga"] else "") + (f" ({', '.join(v['cioe'][:3])})" if v.get("cioe") else "")  # noqa: E731
    foto, lette, altre = ([], 0, 0) if esatti or a.get("tempo") or dentro and dentro[0]["voto"] >= 0.99 else _scritto_nelle_foto(basi, filtro, mute, voto)
    nelle_foto = [f"C'E' SCRITTO DENTRO {'QUESTA FOTO (o scansione), che ho letto' if len(foto) == 1 else 'QUESTE FOTO (o scansioni), che ho letto'} adesso:", *map(uno, foto),
                  "Per tutte le parole che ci sono: azione «leggi», con quel percorso."] if foto else []
    if foto and not buoni and not dentro:
        return {"testo": "\n".join([f"Nel nome di nessun file c'e' «{filtro}», e nemmeno dentro ai documenti.", *nelle_foto])}
    if not buoni and not dentro:
        guardate = f", ne' nelle {lette} foto e scansioni piu' recenti" + (f" (ce ne sono altre {altre}: per leggerle, azione «leggi» con la loro cartella)" if altre else "") if lette > 1 else ", ne' nell'unica foto" if lette and not altre else ""
        return {"testo": f"Nessun file con «{filtro}» nel nome in {dove}" + ("" if any(c in filtro for c in "*?") else ", e nemmeno scritto dentro ai documenti" + guardate)
                         + (" (non ho fatto in tempo a guardare tutto)" if tagliato or a_meta else "") + "." + (_anche_nel_cestino(filtro) or " Prova con meno parole, o con un'altra parola.")}
    if dentro:
        tutte = dentro[0]["voto"] >= 0.99
        a_pezzi = [v for v in dentro if v["voto"] < 0.99] if tutte else []
        dentro = dentro[:len(dentro) - len(a_pezzi)]
        sigle = [w for w in filtro.split() if _e_una_sigla(w)] if tutte and len(filtro.split()) > 1 else []
        sigle = [w for w in sigle if not any(piatto(w) in piatto(v["riga"] or "") for v in a_pezzi)]   # «attestato haccp»: chi ha solo «attestato» non e' quello (1/1/2027)
        trovati_dentro = [f"C'E' SCRITTO DENTRO {'questo documento' if len(dentro) == 1 else 'questi documenti'}" + ("" if tutte else f" (non tutte le parole di «{filtro}»)") + (", ma non ho fatto in tempo a guardarli tutti" if a_meta else "") + ":",
                          *map(uno, dentro[:12]), *([f"… altri {len(dentro) - 12}: aggiungi una parola."] if len(dentro) > 12 else []),
                          *([f"Questi non hanno tutte le parole di «{filtro}», ma altre che ha detto l'utente, o che vogliono dire lo stesso, e possono essere PIU' VICINI a quello che cerca:" if not sigle and (not _e_una_sigla(filtro) or any(v.get("cioe") for v in a_pezzi)) else f"In questi «{sigle[0] if sigle else filtro}» NON c'e' scritto: hanno solo altre parole che ha detto l'utente (se cerca proprio «{sigle[0] if sigle else filtro}», il file e' quello di sopra):", *map(uno, a_pezzi)] if a_pezzi else []),
                          "Se la risposta e' gia' in quelle righe, dalla" + (": guarda quale riga parla proprio di quella cosa, non di un'altra" if len(dentro) + len(a_pezzi) > 1 else "") + "; per leggerne uno per intero: azione «leggi»."]
        if not buoni or tutte and not esatti:
            nomi_vicini = [f"- {bella(v['p'])}{'/' if v['d'] else ''}, {_data(v['t'])}" for v in buoni[:4] if vicine and v["voto"] >= 0.75]   # «assicurazione auto.pdf», cercando la polizza della macchina
            return {"testo": "\n".join([f"Nel nome di nessun file c'e' «{filtro}»." + _anche_nel_cestino(filtro), *(["Questi pero' si chiamano con parole che vogliono dire lo stesso:", *nomi_vicini] if nomi_vicini else []),
                                        *trovati_dentro, *(["", *nelle_foto] if foto else [])])}
    righe = [f"- {bella(v['p'])}{'/' if v['d'] else ''}" + ("" if v["d"] else f" — {_peso(v['b'])}, {_data(v['t'])}") for v in buoni[:TROVATI]]
    return {"testo": "\n".join([f"Trovati {len(buoni)} con «{filtro}» in {dove}:" if esatti else f"Con tutte le parole di «{filtro}» niente; con alcune:", *righe]
                               + ([f"… altri {len(buoni) - TROVATI}: aggiungi una parola."] if len(buoni) > TROVATI else [])
                               + [f"Per aprirne uno: pc_apri con quel percorso. Per sapere che cosa c'e' scritto: azione «leggi», «file»: «{bella(buoni[0]['p'])}»."] + ([] if esatti else [x for x in (_anche_nel_cestino(filtro).strip(),) if x])
                               + (["", *trovati_dentro] if dentro else []) + (["", *nelle_foto] if foto else []))}


def _scritto_nelle_foto(basi: list[Path], filtro: str, mute: list[dict], voto) -> tuple[list[dict], int, int]:
    """Non c'e' nel nome, ne' dentro ai documenti: forse e' solo fotografato, o passato nello scanner («trovami lo scontrino della trattoria», e la foto si chiama IMG_2031.jpg: 26/12/2026).
    Si leggono le piu' vicine per nome e le piu' recenti, finche' c'e' tempo: ([dove c'e' scritto], quante lette, quante restano)."""
    parole, tipi = _parole(filtro)
    if any(c in filtro for c in "*?") or not parole:
        return [], 0, 0
    from . import pc_strumenti
    foto, _tagliato = _gira(basi, lambda n, p: scritte_foto.e_foto(n) and not pc_strumenti._segreto(n), massimo=4000, tempo=2.0)
    tutte = sorted((v for v in [*foto, *mute] if not v["d"] and v["b"] > 3000 and (not tipi or v["p"].suffix.lower().lstrip(".") in tipi)), key=lambda v: (-voto(v["n"], v["p"]), -v["t"]))
    entro, trovate, lette, andate_male = time.monotonic() + TEMPO_CERCA_FOTO, [], 0, 0
    for v in tutte[:scritte_foto.FOTO_INSIEME]:
        if time.monotonic() > entro or andate_male > 1 and not lette:   # qui il lettore non c'e' (un Linux senza tesseract)
            break
        try:
            if parole_dentro.lontano(v["p"]) or not _solo_immagini(v["p"]):
                continue
            t = scritte_foto.testo(v["p"], entro)
        except (scritte_foto.NonLetta, OSError):
            andate_male += 1
            continue
        lette += 1
        dentro, nome = parole_dentro._quante(piatto(t), parole), parole_dentro._quante(piatto(" ".join([v["n"], *v["p"].parent.parts[-3:]])), parole)
        if any(dentro) and (quanto := sum(x or y for x, y in zip(dentro, nome, strict=True)) / len(parole)) >= 0.5:
            trovate.append({**v, "riga": parole_dentro._riga(t, parole), "voto": quanto})
    trovate.sort(key=lambda v: (-v["voto"], -v["t"]))
    return [v for v in trovate if v["voto"] >= 0.99] or trovate, lette, len(tutte) - lette


def _scritto_dentro(basi: list[Path], filtro: str, tempo: float, sue=(), mute: list | None = None, vicine=None) -> tuple[list[dict], bool]:
    """«In quale documento c'è scritto della garanzia?»: le parole cercate dentro i file, e non nel nome."""
    parole, tipi = _parole(filtro)
    if any(c in filtro for c in "*?") or not parole:
        return [], False
    from . import pc_strumenti
    file, _tagliato = _gira(basi, lambda n, p: p.suffix.lower().lstrip(".") in parole_dentro.LEGGIBILI and not pc_strumenti._segreto(n), massimo=6000, tempo=tempo / 2)   # chiavi e password: nemmeno una riga
    return parole_dentro.cerca(basi, parole, tipi, file, tempo, sue if isinstance(sue, list) else (), mute, vicine)


def leggi(a: dict) -> dict:
    """Il file cosi' com'e': le parole le tira fuori il server (PDF, Word, Excel…). Di piu' file, di un gruppo («*.pdf») o di una cartella, tutti insieme: uno per volta cinque ricevute
    erano sei domande all'AI (25/12/2026)."""
    detti = _elenco_di(a.get("file"))
    if len(detti) == 1 and not any(c in detti[0] for c in "*?") and not (p := _uno({**a, "file": detti})).is_dir():
        if _solo_immagini(p):
            return _dalla_foto(p, dove=bool(a.get("punti")))
        dati = _alleggerito(p)
        if len(dati) > MASSIMO_LETTO:
            raise Errore(f"{bella(p)} e' troppo grande da leggere da qui ({_peso(len(dati))}): aprilo con pc_apri e leggilo sullo schermo.")
        return {**_da_mandare(p, dati), **_con_le_mute(p)}
    quali, no = _da_leggere(a, detti)
    pronti, peso, entro = [], 0, time.monotonic() + TEMPO_FOTO
    for p in quali:
        try:
            if _solo_immagini(p):
                if time.monotonic() > entro:
                    no.append(f"«{p.name}»: e' una foto, e non ho fatto in tempo. Leggila da sola.")
                else:
                    pronti.append(_dalla_foto(p, entro, bool(a.get("punti"))))
                continue
            dati = _alleggerito(p)
        except (Errore, OSError) as exc:
            no.append(str(exc) if isinstance(exc, Errore) else _spiega(exc, p))
            continue
        if peso + len(dati) > MASSIMO_LETTO:   # il filo col server ha un limite: quello che resta fuori lo si dice per nome
            no.append(f"«{p.name}» ({_peso(len(dati))}): insieme agli altri pesa troppo, leggilo da solo.")
            continue
        peso += len(dati)
        pronti.append({**_da_mandare(p, dati), **(_con_le_mute(p, entro) if time.monotonic() < entro else {})})
    if not pronti:
        raise Errore(" ".join(no[:4]) or "Non c'e' niente da leggere.")
    return {"documenti": pronti, "non_letti": no[:20]}


def _solo_immagini(p: Path) -> bool:
    """Una foto, una schermata salvata, o un PDF uscito dallo scanner: di parole da copiare non ce n'e', si leggono guardandole."""
    return scritte_foto.e_foto(p.name) or p.suffix.lower() == ".pdf" and p.stat().st_size < 300 * 1024 ** 2 and scritte_foto.senza_parole(p)


def _con_le_mute(p: Path, entro: float = 0) -> dict:
    """Le pagine passate nello scanner in mezzo a un PDF scritto: le parole di quelle si leggono qui, e vanno insieme al file."""
    lette = scritte_foto.pagine_mute(p, entro) if p.suffix.lower() == ".pdf" else {}
    return {"pagine_foto": lette} if lette else {}


def _dalla_foto(p: Path, entro: float = 0, dove: bool = False) -> dict:
    """Le parole che si vedono nella foto, lette qui: al server parte solo il testo."""
    try:
        testo = scritte_foto.testo(p, entro)
    except scritte_foto.NonLetta as exc:
        raise Errore(f"{bella(p)}: che cosa c'e' scritto da qui non riesco a leggerlo ({exc}). Aprilo con pc_apri e leggilo sullo schermo con pc_leggi_schermo.") from exc
    if not testo.strip():
        if dove and p.suffix.lower() != ".pdf":   # le parole non ci sono, ma l'utente parla del posto: quello c'e' (2/1/2027)
            return {**_da_mandare(p, f"Una foto senza parole scritte, del {_data(_quando(p, p.stat()))}, {_punto_detto(p)}.".encode("utf-8")), "scritte": True}
        raise Errore(f"{bella(p)}: e' {'una scansione' if p.suffix.lower() == '.pdf' else 'una foto'}, e di parole scritte non ce ne trovo. Se serve quello che si vede, aprila con pc_apri.")
    if dove and p.suffix.lower() != ".pdf":
        testo += f"\n(Foto del {_data(_quando(p, p.stat()))}, {_punto_detto(p)}.)"
    return {**_da_mandare(p, testo.encode("utf-8")), "scritte": True}


def _da_mandare(p: Path, dati: bytes) -> dict:
    return {"nome": p.name, "dove": bella(p), "peso": p.stat().st_size, "quando": p.stat().st_mtime, "dati": base64.b64encode(dati).decode()}


def _da_leggere(a: dict, detti: list[str]) -> tuple[list[Path], list[str]]:
    """(i documenti da leggere, che cosa resta fuori e perche'). Di un gruppo solo quelli che hanno parole dentro."""
    from . import pc_strumenti
    base, quali, no, altri, foto = cartella(a["cartella"]) if str(a.get("cartella") or "").strip() else None, [], [], 0, []
    if not detti and base is None:
        raise Errore("Quale file? Dimmi il nome, o la cartella.")
    for t in detti or ["*"]:
        try:   # uno col nome sbagliato, o un gruppo vuoto, non ferma gli altri
            if any(c in t for c in "*?"):
                gruppo = _gruppo(t, base, {**a, "solo_file": True})
            elif not (p := _uno({**a, "file": [t]})).is_dir():
                quali.append(p)
                continue
            elif not (gruppo := [v["p"] for v in _in_ordine([v for v in _dentro(p) if not v["d"]], str(a.get("ordina") or "nome"))]):
                raise Errore(f"{bella(p)} e' una cartella, e li' non ci sono file{': ' + _pochi(p) if _pochi(p) != 'niente' else ''}. Per vederla: «elenca».")
        except Errore as exc:
            no.append(str(exc))
            continue
        tutto = not any(c in t for c in "*?") or not re.sub(r"[*.?\s]", "", re.split(r"[\\/]", t)[-1])   # «*.jpg» le foto le vuole; una cartella intera, forse
        for p in gruppo:
            if tutto and scritte_foto.e_foto(p.name):
                foto.append(p)
            elif p.suffix[1:].lower() not in parole_dentro.LEGGIBILI and p.suffix.lower() not in _ANCHE and not scritte_foto.e_foto(p.name):
                altri += 1
            elif pc_strumenti._segreto(p.name):
                no.append(f"«{p.name}» contiene chiavi o password: non lo leggo.")
            else:
                quali.append(_si_puo(mani_file.senza_seguire(p)))
    quali, foto = [p for p in dict.fromkeys(quali) if _si_puo(p.resolve())], [p for p in dict.fromkeys(foto) if not pc_strumenti._segreto(p.name)]
    if len(foto) <= scritte_foto.FOTO_INSIEME and len(quali) + len(foto) <= LETTI_INSIEME:
        quali += [_si_puo(mani_file.senza_seguire(p)) for p in foto if _si_puo(p.resolve())]
    elif foto and len(quali) <= LETTI_INSIEME:   # quelle delle vacanze, non dei documenti: ma che ci sono si dice
        no.append(f"Ci sono anche {len(foto)} foto, che non ho guardato: se ti serve che cosa c'e' scritto, leggile coi loro nomi, al massimo {LETTI_INSIEME} per volta ({_elenco([p.name for p in foto], 12)}).")
    corti = len(quali) <= 30 and all(p.suffix.lower() in (*_TESTI, ".eml", ".emlx") for p in quali) and sum(p.stat().st_size for p in quali) <= 30_000   # quindici mail di tre righe: una lettura, non quindici (2/1/2027)
    if len(quali) > LETTI_INSIEME and not corti:
        raise Errore(f"Sono {len(quali)} documenti: in un colpo se ne leggono al massimo {LETTI_INSIEME}. Se cerchi una cosa precisa usa «cerca», che guarda dentro a tutti; se servono proprio tutti, leggili un "
                     f"gruppo per volta coi nomi separati da «;»: {_elenco([p.name for p in quali], 40)}.")
    if not quali and altri and not foto:
        raise Errore(f"Li' non c'e' nessun documento con delle parole da leggere: {_quanti(altri, 'file', 'file')} di altro tipo (musica, programmi…). Per vedere quali: «elenca».")
    return quali, no


def _alleggerito(p: Path) -> bytes:
    """Il file da mandare al server per leggerne le parole: di un Word, Excel o PowerPoint pieno di foto solo i testi, di un testo lunghissimo l'inizio."""
    peso, tipo = p.stat().st_size, p.suffix.lower()
    if peso <= MASSIMO_LETTO:
        return p.read_bytes()
    if tipo in (".docx", ".xlsx", ".pptx", ".docm", ".xlsm", ".pptm") and zipfile.is_zipfile(p):
        fuori = io.BytesIO()
        with zipfile.ZipFile(p) as da, zipfile.ZipFile(fuori, "w", zipfile.ZIP_DEFLATED) as verso:
            for i in da.infolist():
                if i.filename.lower().endswith((".xml", ".rels")) and i.file_size < 60 * 1024 ** 2:
                    verso.writestr(i, da.read(i))
        return fuori.getvalue()
    if tipo in _TESTI:
        with open(p, "rb") as f:
            return f.read(2 * 1024 ** 2)
    raise Errore(f"{bella(p)} e' troppo grande da leggere da qui ({_peso(peso)}): aprilo con pc_apri e leggilo sullo schermo.")


# ------------------------------------------------------------------ quali file

def _uno(a: dict) -> Path:
    quali = _quali(a, massimo=1)
    return quali[0]


def _elenco_di(detti) -> list[str]:
    if isinstance(detti, str) and (m := re.fullmatch(r"\s*\[([^\[\]]*)\]\s*", detti)):   # l'elenco scritto come una parola sola: ["m-035.pdf"]
        try:   # in un percorso di Windows, «Documenti\nuovo», le barre vanno raddoppiate: se no «\n» diventa un a capo. Quelle gia' doppie, e «\u00e9», sono giuste cosi'
            detti = json.loads(re.sub(r"(?<!\\)\\(?!\\|u[0-9A-Fa-f]{4})", r"\\\\", detti))
        except ValueError:   # ['a.pdf', 'b.pdf'] oppure [gatto.jpg], [a.pdf, b.pdf]
            dentro = m[1].strip()
            if dentro[:1] == dentro[-1:] == "'" and len(dentro) > 2:
                detti = re.split(r"'\s*,\s*'", dentro[1:-1])
            elif re.search(r"\.\w{1,5}$", dentro):
                detti = [dentro]   # se sono piu' d'uno li divide _piu_d_uno
    voci = [x.strip().strip("\"'«»") for x in ([detti] if isinstance(detti, str) else [str(x) for x in (detti if isinstance(detti, (list, tuple, set, dict)) else [detti] if detti else [])]) if x.strip()]
    return [y for x in voci for y in _piu_d_uno(x)]


def _piu_d_uno(t: str) -> list[str]:
    """«a.pdf; b.pdf», «a.pdf, b.pdf»: piu' nomi scritti in uno. «Rossi, Mario.pdf» e «Fattura Verdi S.r.l, gennaio.pdf» sono un nome solo; «*.jpg;*.png» e' un gruppo."""
    pezzi = [x.strip().strip("\"'«»") for x in re.split(r"[;,\n]", t)]
    return pezzi if len(pezzi) > 1 and not any(c in t for c in "*?") and all("." in x and x.rsplit(".", 1)[-1].lower() in _ESTENSIONI for x in pezzi) else [t]


_MANCANO: OrderedDict[str, list[str]] = OrderedDict()   # di quella prova, i file detti che non ci sono: si ridice dopo averla fatta
_IN_FILA: dict[str, list[Path]] = {}   # di quella prova, i file nell'ordine detto, anche due volte lo stesso: il canto che apre e chiude la serata (1/1/2027)
_PROVE: OrderedDict[str, dict[Path, str]] = OrderedDict()   # quello che si e' fatto vedere all'utente, da rifare uguale dopo il suo «si'»


def _come_visto(quali: list[Path], nomi: dict | None = None, mancano=()) -> dict:
    """Il segno per rifare proprio quello che l'utente ha visto: quei file, e i nomi nuovi che ha letto («a.txt» → «primo.txt»)."""
    segno = secrets.token_hex(8)
    _PROVE[segno] = {p: (nomi or {}).get(p, "") for p in quali}
    _MANCANO[segno], _IN_FILA[segno] = list(mancano), list(quali)
    while len(_PROVE) > 40:
        _IN_FILA.pop(_PROVE.popitem(last=False)[0], None)
        _MANCANO.popitem(last=False)
    return {"come_prova": segno}


def _dentro_a(base: Path, t: str) -> Path | None:
    """«Foto» o «Foto/mare.jpg» dentro la cartella detta, un pezzo per volta. None = li' non c'e'."""
    p = base
    for x in [x for x in re.split(r"[\\/]+", t) if x not in ("", ".")]:
        if x == "..":
            return None
        p = _giusto(p, x)
    return p if p != base and os.path.lexists(p) else None


def _gruppo(t: str, base: Path | None, a: dict) -> list[Path]:
    """«*.jpg», «Foto/*.jpg»: quelli che ci sono, nell'ordine chiesto."""
    dove, nome = base, t
    if re.search(r"[\\/]", t):
        testa, nome = re.split(r"[\\/](?=[^\\/]*$)", t)
        li = _dentro_a(base, testa) if base and not os.path.isabs(testa) else None
        dove = _si_puo(li.resolve()) if li is not None and li.is_dir() else cartella(testa)
    if not dove:
        raise Errore(f"«{t}»: di' anche in quale «cartella».")
    voci = [v for v in _dentro(dove, foto=True) if _va_bene(v["n"], nome) and (not v["d"] or nome == "*" and not a.get("solo_file"))]
    if not voci and not a.get("solo_file") and len(re.findall(r"[^\W_]", nome)) > 2 and not re.search(r"\.\w{1,5}$", nome):   # «Ricerca*», e sono cartelle
        voci = [v for v in _dentro(dove, foto=True) if v["d"] and _va_bene(v["n"], nome)]
    if not voci:
        andati = {x[1] for c in _FATTI.get(insieme.chat_adesso() or "", []) if c.get("che") in ("sposta", "rinomina") for x in c.get("coppie") or [] if x[0] and Path(x[0]).parent == dove and _va_bene(Path(x[0]).name, nome) and os.path.lexists(x[1])}
        if andati:   # «*.pdf» in Cantieri, che Jack ha gia' messo in Carte: dirgli solo «non c'e' niente» gli fa credere che non ci fossero (25/12/2026)
            raise Errore(f"In {bella(dove)} non c'e' piu' niente come «{nome}»: {_quanti(len(andati), 'file', 'file')} l'hai gia' messo tu in {', '.join(sorted({bella(Path(x).parent) for x in andati})[:4])}. Li'{_che_c_e(dove)}.")
        # «Documenti/*opere.xlsx», e sta in Documenti/Mostra (26/12/2026)
        sotto = [] if len(re.findall(r"[^\W_]", re.sub(r"\.\w{1,5}\Z", "", nome))) < 3 else [bella(Path(v["p"])) for v in _gira([dove], lambda n, _p: _va_bene(n, nome), massimo=30, tempo=2.0)[0]]
        if len(sotto) == 1 and str(a.get("azione") or "") == "leggi":
            return [Path(v["p"]) for v in _gira([dove], lambda n, _p: _va_bene(n, nome), massimo=1, tempo=2.0)[0]]
        raise Errore(f"In {bella(dove)} non c'e' niente come «{nome}»: li'{_che_c_e(dove)}." + (f" Ma piu' dentro si': {', '.join(sotto[:6])}{' e altri' if len(sotto) > 6 else ''}." if sotto else ""))
    return [v["p"] for v in _in_ordine(voci, str(a.get("ordina") or ""))]


def _uno_solo(dove: Path | None, e_quello) -> Path | None:
    """Il file che va bene, se ce n'e' uno solo: in quella cartella, o (None) in tutte quelle dell'utente."""
    try:
        trovati = ([v["p"] for v in _dentro(dove) if not v["d"] and e_quello(v["n"], v["p"])] if dove is not None
                   else [v["p"] for v in _gira(cartelle().values(), lambda n, p: e_quello(n, p) and not p.is_dir())[0]])
    except (Errore, OSError):
        return None
    return trovati[0] if len(trovati) == 1 else None


def _senza_segni(dove: Path | None, detto: str) -> Path | None:
    """«mare dinverno.txt», e si chiama «mare d'inverno.txt»: le stesse lettere e gli stessi numeri, cambiano solo spazi, apostrofi e trattini (26/12/2026)."""
    nome = re.split(r"[\\/]", detto)[-1]
    solo, numeri = (lambda n: re.sub(r"[\W_]+", "", piatto(n))), (lambda n: re.findall(r"\d+", n))
    vero = (lambda n: n) if Path(nome).suffix else (lambda n: Path(n).stem)
    return _uno_solo(dove, lambda n, _p: solo(vero(n)) == solo(nome) and numeri(vero(n)) == numeri(nome)) if len(solo(nome)) >= 6 else None


def _voleva_dire(dove: Path | None, detto: str, a: dict) -> Path | None:
    """«photo-nonna.zip» non c'e', ma l'utente ha scritto «foto-nonna.zip», ed e' li': un'AI piccola i nomi li traduce, o ci sbaglia una lettera (25/12/2026). Solo se le parole del nome
    vero le ha dette tutte l'utente e quelle dell'AI no, i numeri sono gli stessi, il tipo pure, ed e' uno solo. dove=None: in tutte le cartelle dell'utente."""
    if vero := _senza_segni(dove, detto):
        return vero
    sue = {piatto(x) for x in a.get("parole_sue") or [] if isinstance(x, str)}
    ceppo, tipo = Path(re.split(r"[\\/]", detto)[-1]).stem, Path(detto).suffix.lower()
    pezzi = lambda n: re.findall(r"[^\W\d_]+|\d+", piatto(n))  # noqa: E731
    numeri = lambda n: [x for x in pezzi(n) if x.isdigit()]  # noqa: E731
    if not sue or not tipo or not any(len(x) > 2 for x in pezzi(ceppo)) or all(x in sue for x in pezzi(ceppo)):
        return None

    def e_quello(n: str, p: Path) -> bool:
        vero, suo = Path(n).stem, Path(n).suffix.lower()
        return suo == tipo and any(len(x) > 2 for x in pezzi(vero)) and all(x in sue for x in pezzi(vero)) and numeri(vero) == numeri(ceppo) and (
            difflib.SequenceMatcher(None, piatto(vero), piatto(ceppo)).ratio() >= 0.7)
    return _uno_solo(dove, e_quello)


def _dappertutto(t: str, cambiare: bool) -> Path:
    """Un nome solo, senza dire dove: vale se in tutte le cartelle dell'utente ce n'e' uno. «*affitto.txt»: un nome che finisce cosi' («lettera affitto.txt»)."""
    come = (lambda n, p: fnmatch.fnmatchcase(piatto(n), piatto(t)) and not p.is_dir()) if "*" in t else (lambda n, p: piatto(n) == piatto(t) or _si_chiama(n, t, p.is_dir()))
    trovati, tagliato = _gira(cartelle().values(), come)
    if len(trovati) > 1:
        raise Errore(f"«{t}» c'e' in piu' posti: {', '.join(bella(v['p']) for v in trovati[:8])}. Di' quale, col percorso.")
    if not trovati:
        raise Errore(f"Non trovo «{t}» nelle cartelle dell'utente" + (" (non ho fatto in tempo a guardare tutto)" if tagliato else "") + ": cercalo con «cerca», o di' in quale «cartella» sta.")
    p = trovati[0]["p"]
    if tagliato and cambiare:
        raise Errore(f"Ho trovato {bella(p)}, ma non ho fatto in tempo a guardare dappertutto e potrebbero essercene altri con quel nome. Se e' quello, ripeti col percorso «{bella(p)}».")
    return p


def _a_meta_strada(t: str) -> Path | None:
    """«Moduli/Amato.pdf», e «Moduli» sta dentro a «Documenti/Gita»: una strada detta da meta' (25/12/2026). Vale se ce n'e' una sola."""
    pezzi = [x for x in re.split(r"[\\/]+", t) if x not in ("", ".")]
    sopra = [piatto(x) for x in pezzi[:-1]]
    if not sopra or any(c in t for c in "*?"):
        return None
    trovati, tagliato = _gira(cartelle().values(), lambda n, p: _si_chiama(n, pezzi[-1], p.is_dir()) and [piatto(x) for x in p.parent.parts[-len(sopra):]] == sopra)
    return trovati[0]["p"] if len(trovati) == 1 and not tagliato else None


def _piu_dentro(p: Path, detto: str) -> Path | None:
    """«Documenti/pittura scale.pdf», e sta in «Documenti/Casa/2025»: la cartella e' giusta, ma e' piu' dentro. Vale se con quel nome ce n'e' uno solo (26/12/2026)."""
    if not p.parent.is_dir() or not re.search(r"\.\w{1,8}$", p.name):
        return None
    trovati, tagliato = _gira([p.parent], lambda n, q: _si_chiama(n, p.name, q.is_dir()) and not q.is_dir())
    if len(trovati) > 1:
        raise Errore(f"«{detto}» non c'e' in {bella(p.parent)}, ma piu' dentro ce n'e' piu' d'uno: {', '.join(bella(v['p']) for v in trovati[:8])}. Di' quale, col percorso.")
    return trovati[0]["p"] if trovati and not tagliato else None


def _ovunque_sia(t: str, a: dict, cambiare: bool) -> Path:
    if vero := _a_meta_strada(t):
        return vero
    try:
        return _dappertutto(t, cambiare)
    except Errore as exc:
        if str(exc).startswith("Non trovo") and (vero := _voleva_dire(None, t, a)):
            return vero
        raise


def _quali_ci_sono(a: dict, cambiare: bool) -> tuple[list[Path], list[str]]:
    """(quelli che ci sono, che cosa non va degli altri). Di cinque file uno non c'e' piu', o l'AI ne ha scritto male il nome: gli altri quattro si spostano lo stesso, e di quello si dice (26/12/2026:
    non se ne muoveva nessuno). Se non ce n'e' nemmeno uno, l'errore di prima."""
    detti = _elenco_di(a.get("file"))
    if a.get("come_prova") or a.get("nomi") or len(detti) < 2:   # coi nomi nuovi ogni nome e' di quel file: o tutti o nessuno
        return _quali(a, cambiare), list(_MANCANO.get(str(a.get("come_prova") or ""), ()))
    try:
        return _quali(a, cambiare), []
    except Errore as exc:
        ci_sono, no = [], []
        for t in detti:
            try:
                ci_sono += _quali({**a, "file": [t]}, cambiare)
            except Errore as uno:
                no.append(str(uno))
        if not ci_sono or len(no) > max(3, len(detti) // 2):   # quasi tutti sbagliati: e' la cartella che non e' quella
            raise exc
        return list(dict.fromkeys(ci_sono)), no


def _quali(a: dict, cambiare: bool = False, massimo: int = MASSIMO_FILE, ripetuti: bool = False) -> list[Path]:
    """I file detti da Jack: percorsi, nomi dentro «cartella», o un gruppo («*.pdf», «foto»). Se uno non c'e' non si comincia nemmeno."""
    if a.get("come_prova"):   # l'utente ha detto di si' a un elenco preciso: quello, anche se nel frattempo ne e' arrivato un altro che somiglia
        visti = _PROVE.get(str(a["come_prova"]))
        if visti is None:
            raise Errore("Nel frattempo Jack su questo PC e' ripartito: rifai la stessa chiamata.")
        scelti = [_si_puo(p, cambiare) for p in (_IN_FILA.get(str(a["come_prova"]), visti) if ripetuti else visti) if os.path.lexists(p)]
        if not scelti:
            raise Errore("Quei file non ci sono piu': qualcuno li ha gia' spostati o tolti.")
        return scelti
    detti = _elenco_di(a.get("file"))
    base = cartella(a["cartella"]) if str(a.get("cartella") or "").strip() else None
    if not detti and base and massimo > 1:
        detti = ["*"]
    if not detti:
        raise Errore("Di' quali file: i nomi in «file», e in «cartella» dove stanno.")
    scelti: list[Path] = []
    for t in detti:
        if re.match(r"(?i)(?:https?|ftp)://", t):   # «copia https://…/modulo.pdf in Documenti» (24/12/2026)
            raise Errore(f"{t[:200]} e' un indirizzo del web, non un file di questo computer: prima si scarica (pc_browser_clicca sul link, o su «Download» se il PDF e' gia' aperto nel browser), poi lo trovi in "
                         "Download col suo nome e lo sposti da li'.")
        if base is None and re.fullmatch(r"\*[^*?\\/]{3,}\.\w{1,8}", t):   # un file solo, col nome detto a meta'
            scelti.append(_dappertutto(t, cambiare))
            continue
        if any(c in t for c in "*?"):
            scelti += _gruppo(t, base, a)
            continue
        intero = os.path.isabs(os.path.expandvars(os.path.expanduser(t)))
        # Prima dentro la cartella detta: «Foto» in Desktop/Matrimonio non sono tutte le Immagini dell'utente.
        p = _dentro_a(base, t) if base and not intero else None
        if p is None and base and not intero and not re.search(r"[\\/]", t):
            if tipo := _TIPO_DETTO.get(piatto(t)):
                scelti += _gruppo(";".join(f"*.{x}" for x in sorted(_TIPI[tipo])), base, a)
                continue
            if (p := _seguito(base / t, a) or _voleva_dire(base, t, a)) is None:
                raise Errore(f"«{t}» non c'e'{_dove_l_ho_messo(base / t)} in {bella(base)}: li'{_che_c_e(base)}.")
        if p is None:
            p = _percorso(t)
            p = _giusto(p.parent, p.name) if p is not None else _ovunque_sia(t, a, cambiare)
        if not os.path.lexists(p) and (vero := _seguito(p, a) or _voleva_dire(p.parent, t, a)):
            p = vero
        if not os.path.lexists(p) and (vero := _piu_dentro(p, t)):
            p = vero
        if not os.path.lexists(p):
            raise Errore(f"«{t}» non c'e'{_dove_l_ho_messo(p)} in {bella(p.parent)}" + (f": li'{_che_c_e(p.parent)}." if p.parent.is_dir() else ", e nemmeno quella cartella."))
        scelti.append(p)
    scelti = [_si_puo(mani_file.senza_seguire(p), cambiare) for p in (scelti if ripetuti else dict.fromkeys(scelti))]
    if not cambiare:
        for p in scelti:   # si va a leggere quello che c'e' dietro
            _si_puo(p.resolve())
    if len(scelti) > massimo:
        raise Errore("Uno alla volta: di' il nome di un file solo." if massimo == 1 else f"Sono {len(scelti)} file: troppi in una volta (al massimo {massimo}).")
    return scelti


_libero = mani_file.libero


def _nome_buono(nome, vecchio: Path | None = None) -> str:
    n = " ".join(re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", str(nome or "")).split()).strip(" .")[:180]
    n = re.sub(r" (?=\.[A-Za-z0-9]{1,5}\Z)", "", n) if re.search(r'[<>:"/\\|?*] *\.[A-Za-z0-9]{1,5} *\Z', str(nome or "")) else n   # «E adesso?.txt»: «E adesso.txt», senza lo spazio al posto del «?»
    if not n:
        raise Errore("Manca il nome nuovo.")
    if re.fullmatch(r"(?i)(?:con|prn|aux|nul|com\d|lpt\d)(?:\..*)?", n):
        n = "_" + n
    if vecchio is not None and vecchio.is_file() and vecchio.suffix and n.rsplit(".", 1)[-1].lower() not in (*_ESTENSIONI, vecchio.suffix[1:].lower()):
        n += vecchio.suffix  # «Sardegna 1» resta una foto, e «Contratto via G.Verdi» resta un PDF
    return n


# ------------------------------------------------------------------ cambiare, e tornare indietro

_FATTI: OrderedDict[str, list[dict]] = OrderedDict()  # per chat: le ultime cose fatte, da poter disfare
_LETTI: set[str] = set()     # i quaderni gia' ripresi dal disco
_RESTA = 7 * 86400           # secondi: dopo una settimana non si torna piu' indietro


def _quaderno() -> Path:
    from . import pc_strumenti
    return pc_strumenti.cartella_dati() / "file_da_rimettere.json"


def _riprendi() -> None:
    """Jack si aggiorna da solo e riparte: «rimettili com'erano» deve valere lo stesso."""
    f = _quaderno()
    if str(f) in _LETTI:
        return
    _LETTI.add(str(f))
    try:
        for chat, cose in json.loads(f.read_text(encoding="utf-8")).items():
            if chat not in _FATTI:
                _FATTI[chat] = [c for c in cose if time.time() - float(c.get("quando") or 0) < _RESTA]
    except (OSError, ValueError, AttributeError, TypeError):
        pass


def _salva() -> None:
    recenti = sorted(((c.get("quando") or 0, chat, i) for chat, cose in _FATTI.items() for i, c in enumerate(cose)), reverse=True)[:60]
    tenute, quanti = {}, 0
    for _q, chat, i in recenti:   # i piu' recenti interi; dei lavori enormi di prima resta il segno, se no «annulla» disfaceva quello prima ancora (25/12/2026)
        quanti += len(_FATTI[chat][i]["coppie"])
        tenute[(chat, i)] = quanti <= 4 * MASSIMO_FILE
    da_tenere = {chat: [{**{k: v for k, v in c.items() if k != "vecchio"}, **({} if tenute[(chat, i)] else {"coppie": [], "troppi": len(c["coppie"])})} for i, c in enumerate(cose) if (chat, i) in tenute]
                 for chat, cose in list(_FATTI.items())}
    f = _quaderno()
    try:
        f.parent.mkdir(parents=True, exist_ok=True)
        provvisorio = f.with_name(f"{f.name}.{os.getpid()}.{secrets.token_hex(3)}")
        provvisorio.write_text(json.dumps({k: v for k, v in da_tenere.items() if v}, ensure_ascii=False), encoding="utf-8")
        provvisorio.replace(f)
    except (OSError, TypeError, ValueError):   # disco pieno: si potra' tornare indietro solo finche' Jack resta aperto
        pass


def _segna(cosa: dict) -> None:
    _riprendi()
    chat = insieme.chat_adesso() or ""
    _FATTI.setdefault(chat, []).append({**cosa, "quando": time.time()})
    _FATTI.move_to_end(chat)
    del _FATTI[chat][:-30]
    while len(_FATTI) > 60:
        _FATTI.popitem(last=False)
    _salva()


def _elenco(nomi: list[str], quanti: int = 12) -> str:
    return ", ".join(f"«{n}»" for n in nomi[:quanti]) + (f" e altri {len(nomi) - quanti}" if len(nomi) > quanti else "")


def _crea(d: Path) -> list[Path]:
    fatte = [x for x in (d, *d.parents) if not x.exists()]
    d.mkdir(parents=True, exist_ok=True)
    return fatte


def _spiega(exc: OSError, p: Path) -> str:
    guaio = getattr(exc, "winerror", 0) or 0
    if exc.errno == errno.ENOSPC or guaio in (39, 112):
        return f"«{p.name}»: sul disco non c'e' abbastanza spazio."
    if isinstance(exc, PermissionError) or guaio in (5, 32, 33):
        chi = mani_file.chi_lo_usa(p)
        if chi:
            return (f"dentro «{p.name}» c'e' un file aperto in" if p.is_dir() else f"«{p.name}» e' aperto in") + f" {', '.join(chi)}: chiudilo e riprova."
        return (f"«{p.name}» e' in uso: c'e' dentro qualcosa di aperto, o un programma (anche un terminale) che ci sta lavorando. Chiudilo e riprova." if p.is_dir() else
                f"«{p.name}» e' aperto in un programma, o e' protetto: chiudilo e riprova.")
    return f"«{p.name}»: {exc.strerror or exc}."


def _stona(quali: list[Path], a: dict) -> None:
    """«Le fatture»: tre si chiamano fattura, il quarto e' il manuale della lavatrice. Prima di toccare qualcosa lo si fa notare a Jack, una volta sola (se la richiesta e' proprio
    quella la ripete, e il server allora non manda piu' «chiesto»). Vale solo se una parola detta dall'utente sta nella maggior parte dei nomi e non in tutti."""
    nomi = {p: piatto(p.name) for p in quali}
    if len(nomi) < 2 or any(p.is_dir() for p in quali):
        return
    la = piatto(re.split(r"[\\/]", str(a.get("in") or "").rstrip("\\/"))[-1])
    if len(la) > 3 and all(la in n for n in nomi.values()):   # «… da rifare» in «Da rifare»: vanno li' tutti per lo stesso motivo (26/12/2026)
        return
    dette = [w for w in (piatto(x) for x in a.get("chiesto") or []) if len(w) > 4 and w.isalpha()]
    nominati = {p for p, n in nomi.items() if any(w in n for w in dette)}   # detti proprio cosi' come si chiamano
    for w in dette:
        con = {p for p, n in nomi.items() if w[:-1] in n}
        fuori = [p for p in quali if p not in con and p not in nominati]
        if fuori and len(con) * 2 > len(quali):
            raise Errore(f"Non ho toccato niente: l'utente ha parlato di «{w}», e {_elenco([p.name for p in fuori], 6)} non sembra{'no' if len(fuori) > 1 else ''} dello stesso tipo. Se non "
                         "c'entra rifai senza; se non sei sicuro leggilo con pc_file_leggi; se invece va bene cosi', ripeti la stessa identica chiamata.")


def _quando_nato(p: Path) -> float:
    st = p.stat()
    return max(st.st_mtime, st.st_ctime)   # un file copiato o scaricato si porta dietro la data dell'originale: conta anche quando e' arrivato qui


def _solo_i_nuovi(quali: list[Path], a: dict) -> None:
    """L'utente non ha chiesto di mettere a posto i file: si toccano solo quelli nati facendo questo lavoro («nati_da» secondi fa)."""
    if not a.get("nati_da"):
        return
    prima = time.time() - float(a["nati_da"])
    vecchi = [p for p in quali if _quando_nato(p) < prima]
    if vecchi:
        raise Errore(f"Non ho toccato niente: l'utente non ha chiesto di spostare i suoi file o di cambiargli nome, e {_elenco([p.name for p in vecchi], 4)} c'era{'no' if len(vecchi) > 1 else ''} "
                     f"gia'. Lascia{'li' if len(vecchi) > 1 else 'lo'} dov'e', e vai avanti con quello che ha chiesto: per aprire, stampare o allegare un file basta dire dove sta.")


# «Una cartella per ogni anno», «dividi i Download per tipo»: un'AI vera ha messo le foto di tre anni tutte in una cartella «Anni», e ha detto fatto (24/12/2026).
_PER = {x: come for come, parole in {
    "anno": "anno anni year years jahr annee ano", "mese": "mese mesi month months monat mois mes", "giorno": "giorno giorni day days data date tag jour dia", "tipo": "tipo tipi type types kind typ genere",
    "formato": "formato formati estensione estensioni format extension endung", "iniziale": "iniziale iniziali lettera nome initial letter alfabeto"}.items() for x in parole.split()}
_NOMI_DEI_TIPI = {"foto": ("Foto", "Photos"), "video": ("Video", "Videos"), "musica": ("Musica", "Music"), "pdf": ("PDF", "PDF"), "word": ("Word", "Word"), "excel": ("Excel", "Excel"),
                  "powerpoint": ("PowerPoint", "PowerPoint"), "zip": ("Zip", "Zip"), "testo": ("Testi", "Text"), "programmi": ("Programmi", "Programs"), "altro": ("Altro", "Other")}


def _gruppo_di(p: Path, per: str, italiano: bool) -> str:
    """In quale cartella va: «2024», «2024-08», «Foto», «JPG», «R»."""
    tipo = p.suffix.lower().lstrip(".")
    if per in ("anno", "mese", "giorno"):
        if (m := re.match(r"((?:19|20)\d\d)[-_. ](0[1-9]|1[0-2])[-_. ](0[1-9]|[12]\d|3[01])(?!\d)", p.name)):   # «2026-03-12 - Idraulica Bassi.pdf»: la sua data e' quella, non il giorno in cui e' stato salvato (1/1/2027)
            return "-".join(m.groups()[:{"anno": 1, "mese": 2, "giorno": 3}[per]])
        return datetime.fromtimestamp(_quando(p, p.stat())).strftime({"anno": "%Y", "mese": "%Y-%m", "giorno": "%Y-%m-%d"}[per])
    if per == "tipo":
        chi = "programmi" if tipo in ("exe", "msi", "msix", "dmg", "pkg", "deb", "rpm", "appimage", "apk") else next((k for k, v in _TIPI.items() if tipo in v), "altro")
        return _NOMI_DEI_TIPI[chi][0 if italiano else 1]
    if per == "formato":
        return tipo.upper() if re.fullmatch(r"\w{1,10}", tipo) else _NOMI_DEI_TIPI["altro"][0 if italiano else 1]
    prima = next((c for c in piatto(p.stem) if c.isalnum()), "")
    return prima.upper() if prima.isalpha() else "0-9" if prima else "#"


def _smista(a: dict, copia: bool) -> dict:
    """Ogni file nella cartella del suo anno, del suo mese, del suo tipo: tutti insieme, con le date e i tipi veri dei file. Le cartelle che ci sono gia' restano dove sono."""
    if not (per := _PER.get(piatto(str(a["per"])).strip())):
        raise Errore("«per» puo' essere: anno, mese, giorno, tipo, formato, iniziale.")
    quali = _quali(a, cambiare=not copia)
    if len(quali) == 1 and quali[0].is_dir():   # «Da ordinare», detta come se fosse un file
        a = {**a, "cartella": str(quali[0]), "file": ["*"]}
        quali = _quali(a, cambiare=not copia)
    quali = [p for p in quali if not p.is_dir()]
    if not quali:
        raise Errore("Li' ci sono solo cartelle: non c'e' nessun file da dividere.")
    if not copia:
        _solo_i_nuovi(quali, a)
    dove = cartella(a["in"], creare=True) if str(a.get("in") or "").strip() else cartella(a["cartella"]) if str(a.get("cartella") or "").strip() else quali[0].parent
    from . import sistema
    italiano = "italiano" in str(sistema.descrivi())
    gruppi: dict[str, list[Path]] = {}
    for p in quali:
        try:
            gruppi.setdefault(_gruppo_di(p, per, italiano), []).append(p)
        except OSError as exc:
            raise Errore(_spiega(exc, p)) from exc
    da_fare = [(p, dove / g) for g in sorted(gruppi) for p in gruppi[g] if p.parent != dove / g]
    in_breve = "; ".join(f"{g}: {len(pp)} ({', '.join('«' + p.name + '»' for p in pp[:6])}{'…' if len(pp) > 6 else ''})" for g, pp in sorted(gruppi.items())[:40])
    if not da_fare:
        return {"testo": f"Sono gia' divisi cosi' in {bella(dove)}: {in_breve}.", "quanti": 0, "file": [], "in": bella(dove)}
    if a.get("prova"):
        return _anteprima("Copiare" if copia else "Spostare", [p for p, _d in da_fare], dove, not dove.is_dir(), f"una cartella per {per}. {in_breve}")
    nuove, fatti, no = [], [], []
    for p, d in da_fare:
        try:
            nuove += _crea(d)
            if copia:
                q, mancati = mani_file.copia(p, d / p.name)
                no += [_spiega(m, Path(str(m.filename or p))) for m in mancati[:5]]
            else:
                q, _altro = mani_file.sposta(p, d / p.name)
            if os.path.lexists(q):
                fatti.append((p, q))
        except OSError as exc:
            no.append(_spiega(exc, p))
    if fatti:
        _segna({"che": "copia" if copia else "sposta", "coppie": [(str(p), str(q)) for p, q in fatti], "nuove": [str(x) for x in nuove], "detto": f"{len(fatti)} file divisi per {per} in {bella(dove)}"})
    else:
        _togli_vuote(nuove)
    cambiati = [f"«{p.name}» c'era gia': il nuovo si chiama «{q.name}»" for p, q in fatti if p.name != q.name]
    return {"testo": (f"{'Copiati' if copia else 'Spostati'} in {bella(dove)}, una cartella per {per}: {len(fatti)} file in {_quanti(len({q.parent for _p, q in fatti}), 'cartella', 'cartelle')}, controllato che ci siano. "
                      f"{in_breve}." if fatti else "Niente di fatto.") + "".join(f" {c}." for c in cambiati[:6]) + (f" NON riusciti {len(no)}: " + " ".join(no[:8]) if no else "")
            + (" Per tornare com'era: azione «annulla»." if fatti else ""), "quanti": len(fatti), "in": bella(dove), "file": [q.name for _p, q in fatti], "erano": [p.name for p, _q in fatti], "no": len(no)}


MASSIMO_AL_POSTO = 100 * 1024 ** 2


def _da_sostituire(a: dict, quali: list[Path]) -> Path | None:
    """«copia» con «sostituisci»: il file che c'e' gia', e che deve prendere il contenuto di quello scelto. None = li' non c'e' ancora niente con quel nome: si copia e basta."""
    detto, nomi = str(a.get("in") or "").strip().strip("\"'«»"), _elenco_di(a.get("nomi"))
    if len(quali) != 1 or quali[0].is_dir() or not detto:
        return None
    p = _percorso(detto)
    if p is None and re.search(r"\.\w{1,8}$", detto):   # solo il nome, «ricordi.txt»: accanto a quello scelto, o dovunque sia
        p = next((q for d in (quali[0].parent, quali[0].parent.parent) if (q := _giusto(d, detto)).is_file() and q != quali[0]), None) or _ovunque_sia(detto, {}, True)
    if p is None:
        p = cartella(detto, creare=True)
    p = _giusto(p.parent, p.name)
    if not os.path.lexists(p):
        p = _seguito(p) or p
    if p.is_dir():
        p = _giusto(p, nomi[0] if len(nomi) == 1 else quali[0].name)
    return p if p.is_file() else None


def _al_posto_di(p: Path, q: Path, a: dict) -> dict:
    """«Rimettimi quella»: il contenuto di una versione di prima va nel file di adesso, che tiene il suo nome e il suo posto. Quello che c'era resta da parte («annulla») e la versione scelta resta
    anche dov'era. Prima «copia» la metteva accanto, «ricordi 20 dicembre (2).txt», e l'AI poi riscriveva il testo a mano, male (25/12/2026)."""
    if mani_file._stesso(p, q):
        raise Errore(f"{bella(q)} e' gia' quel file: in «file» va la versione da rimettere, in «in» quello da sostituire.")
    if p.suffix.lower() != q.suffix.lower():
        raise Errore(f"NON SOSTITUITO: «{p.name}» e «{q.name}» sono di due tipi diversi, e il documento non si aprirebbe piu'.")
    _si_puo(q, True)
    if q.is_symlink():   # dietro a un collegamento c'e' il file vero: conta quello
        _si_puo(q.resolve(), True)
    if max(p.stat().st_size, q.stat().st_size) > MASSIMO_AL_POSTO:
        raise Errore(f"NON SOSTITUITO: sono troppo grandi per tenerne da parte la versione di prima ({_peso(max(p.stat().st_size, q.stat().st_size))}). Rinomina quello di adesso, poi copia l'altro col suo nome.")
    prima, dopo = q.read_bytes(), p.read_bytes()
    if prima == dopo:
        return {"testo": f"{bella(q)} e' gia' uguale a «{p.name}»: non c'era niente da cambiare.", "quanti": 0, "gia": 1, "in": bella(q.parent), "file": [], "sostituito": bella(q)}
    if a.get("prova"):
        return {**_anteprima("Mettere", [p]), "testo": f"Mettere quello che c'è in {bella(p)} al posto di quello che c'è adesso in {bella(q)} (si può tornare indietro)"}
    _rimetti_al_suo_posto(q, prima, dopo, f"«{p.name}» al posto di {bella(q)}", "")
    return {"testo": f"In {bella(q)} adesso c'e' quello che c'era in «{p.name}» ({_peso(len(dopo))}), controllato. «{p.name}» resta anche dov'era, e la versione che c'era prima e' da parte: per rimetterla azione «annulla».",
            "quanti": 1, "in": bella(q.parent), "file": [q.name], "sostituito": bella(q), "da": p.name, "no": 0}


def sposta(a: dict, copia: bool = False) -> dict:
    if str(a.get("per") or "").strip():
        return _smista(a, copia)
    if str(a.get("stesse_cartelle")).lower() in _SI:   # «nella stessa sottocartella» (1/1/2027)
        from . import due_cartelle
        return due_cartelle.al_suo_posto(a, copia)
    if str(a.get("sostituisci")).lower() in _SI and (al_posto := _da_sostituire(a, quali := _quali(a, cambiare=False))) is not None:
        return _al_posto_di(quali[0], al_posto, a)
    doppi = ""
    if not copia and str(a.get("in") or "").strip() and not a.get("come_prova") and _vuole_i_doppi(a):   # «le copie in più non cancellarle, mettile in una cartella Doppioni» (1/1/2027)
        quali, doppi, resta, certo = _solo_i_doppi(a, _percorso(str(a["in"]).strip()))
        if not quali:
            return {"testo": ("Nessun doppione: i file sono tutti diversi fra loro" if certo else "Fra i file che ho potuto confrontare non ci sono doppioni") + ", e non ho spostato niente." + doppi, "quanti": 0, "in": "", "file": [], "no": 0}
        doppi, mancano = f" Di ognuno ne e' rimasto uno dov'era: {_elenco(sorted(set(resta.values())), 20)}. Gli altri file sono tutti diversi fra loro, anche quelli che si chiamano uguale.{doppi}", []
    else:
        quali, mancano = _quali_ci_sono(a, cambiare=not copia)
    if not copia and not doppi:
        _solo_i_nuovi(quali, a)
    # «Documenti/Contratto 2026.pdf» come posto: e' la cartella E il nome nuovo, non una cartella che si chiama cosi'.
    detto, col_nome = str(a.get("in") or "").strip().strip("\"'«»"), ""
    if not detto:
        raise Errore("Manca «in»: la cartella dove metterli («cartella» e' quella dove stanno adesso). Rifai la stessa chiamata con «in» in piu', per esempio «in»: «Documenti» o «in»: «Desktop/Fatture».")
    if detto.rsplit(".", 1)[-1].lower() in _ESTENSIONI and "." in detto and re.search(r"[\\/]", detto) and not ((_percorso(detto) or Path(detto)).is_dir()):
        if len(quali) != 1 or quali[0].is_dir():
            raise Errore(f"«{detto}» e' il nome di un file, e qui ce ne sono {len(quali)} da mettere: in «in» scrivi la cartella.")
        detto, col_nome = re.split(r"[\\/](?=[^\\/]*$)", detto)
    dove, detti, nomi = cartella(detto, creare=True, vicino=quali[0].parent if quali else None), _elenco_di(a.get("file")), _elenco_di(a.get("nomi"))
    stessa = {p for p in quali if p == dove or p in dove.parents}
    if stessa and (not detti or any(c in t for t in detti for c in "*?")) and len(stessa) < len(quali):   # «tutto il desktop in Vecchi»: tutto il resto
        quali = [p for p in quali if p not in stessa]
    elif stessa:
        raise Errore(f"«{next(iter(stessa)).name}» non si puo' mettere dentro se stessa.")
    # Coi nomi nuovi («sposta» con «nomi»: ["benvenuto"]): spostati e rinominati insieme. Prima non se ne teneva conto, e Jack diceva «l'ho chiamato benvenuto.txt» (24/12/2026).
    nuovi = [col_nome] if col_nome else nomi if len(nomi) == len(quali) else []
    visti = _PROVE.get(str(a.get("come_prova") or "")) or {}
    if any(visti.values()):
        nuovi = [visti.get(p) or p.name for p in quali]
    come = ({p: _nome_buono(n, p) for p, n in zip(quali, nuovi)} if nuovi else {p: p.name for p in quali}).__getitem__
    da_fare = [p for p in quali if copia or p.parent != dove or p.name != come(p)]
    _stona(da_fare, a)
    if not da_fare:
        return {"testo": f"Sono gia' in {bella(dove)}: {_elenco([p.name for p in quali])}." + (f" NON riusciti {len(mancano)}: " + " ".join(mancano[:8]) if mancano else ""), "quanti": 0, "file": [p.name for p in quali], "in": bella(dove)}
    if a.get("prova"):
        return _anteprima("Copiare" if copia else "Spostare", da_fare, dove, not dove.is_dir(), ", ".join(f"«{p.name}» → «{come(p)}»" for p in da_fare[:20]) if nuovi else "", {p: come(p) for p in da_fare} if nuovi else None, mancano)
    nuove, fatti, no, da_sapere = _crea(dove), [], list(mancano), []
    for p in da_fare:
        try:
            if copia:
                q, mancati = mani_file.copia(p, dove / come(p))
                no += [f"dentro «{p.name}» manca " + _spiega(m, Path(str(m.filename or p))) for m in mancati[:5]] + ([f"(e altri {len(mancati) - 5} li' dentro)"] if len(mancati) > 5 else [])
            else:
                q, altro = mani_file.sposta(p, dove / come(p))
                da_sapere += [f"«{p.name}»: {altro}"] if altro else []
            fatti.append((p, q))
        except OSError as exc:
            no.append(_spiega(exc, p))
    veri = [(p, q) for p, q in fatti if os.path.lexists(q) and (copia or da_sapere or not os.path.lexists(p) or mani_file._stesso(p, q))]
    if veri:
        _segna({"che": "copia" if copia else "sposta", "coppie": [(str(p), str(q)) for p, q in veri], "nuove": [str(x) for x in nuove], "detto": f"{len(veri)} file {'copiati' if copia else 'spostati'} in {bella(dove)}"})
    else:
        _togli_vuote(nuove)
    if copia and veri and (altrove := _altrove([p for p, _q in veri]).strip()):
        da_sapere.append(altrove.rstrip("."))
    cambiati = da_sapere + [f"«{come(p)}» c'era gia': il nuovo si chiama «{q.name}»" for p, q in veri if come(p) != q.name] \
        + ([f"i nomi sono rimasti quelli: i nomi nuovi erano {len(nomi)} e i file {len(quali)}; per cambiarli usa «rinomina»"] if nomi and not nuovi else [])
    return {"testo": _fatto(f"{'Copiati' if copia else 'Spostati'} in {bella(dove)}", [q.name for _, q in veri], no, (["cartella creata adesso"] if nuove else []) + cambiati) + doppi, "quanti": len(veri),
            "in": bella(dove), "file": [q.name for _, q in veri], "erano": [p.name for p, _ in veri], "no": len(no)}


def _anteprima(verbo: str, quali: list[Path], dove: Path | None = None, nuova: bool = False, altro: str = "", nomi: dict | None = None, mancano=()) -> dict:
    """Quello che si farebbe, per la domanda all'utente: niente e' stato toccato."""
    da = {p.parent for p in quali}
    return {**_come_visto(quali, nomi, mancano), "prova": True, "quanti": len(quali), "testo": f"{verbo} {_quanti(len(quali), 'elemento', 'elementi')}" + (f" da {bella(next(iter(da)))}" if len(da) == 1 else "")
            + (f" in {bella(dove)}{' (cartella nuova)' if nuova else ''}" if dove else "") + ": " + (altro or _elenco([p.name for p in quali], 20))}


def _fatto(testa: str, nomi: list[str], no: list[str], note: list[str]) -> str:
    t = f"{testa}: {len(nomi)}, controllato che ci siano" + (f" ({'; '.join(note[:6])})" if note else "") + f". {_elenco(nomi)}." if nomi else "Niente di fatto."
    if no:
        t += f" NON riusciti {len(no)}: " + " ".join(no[:8]) + ("" if nomi else " Tutto e' rimasto dov'era.")
    return t + (" Per tornare com'era: azione «annulla»." if nomi else "")


def _togli_vuote(nuove) -> None:
    """Le cartelle create da Jack, se sono rimaste vuote."""
    for d in sorted((Path(x) for x in nuove), key=lambda x: len(str(x)), reverse=True):
        try:
            if d.is_dir() and not any(d.iterdir()):
                d.rmdir()
        except OSError:
            pass


def _che_ordine(a: dict, quali: list[Path]) -> str:
    o = piatto(str(a.get("ordina") or ""))
    return (", dal piu' recente al piu' vecchio" if re.search(r"recent|nuov|new", o) else ", dal piu' vecchio al piu' recente" if re.search(r"dat|vecch|old|time", o) else
            ", dal piu' grande al piu' piccolo" if re.search(r"grand|dimens|peso|size|big", o) else ", in ordine alfabetico" if o else "") if len(quali) > 1 else ""


def _serie(nomi: list[str], quali: list[Path]) -> list[str] | None:
    """«Mare 2.jpg», «Mare 1.jpg», «Mare 3.png»: gli stessi nomi in ordine di numero, senza estensione (resta quella di ogni file). None = non e' una serie numerata."""
    visti = []
    for n, p in zip(nomi, quali):
        n = n.strip()
        if e := re.search(r"(?i)\.(?=[a-z0-9]{1,5}$)[a-z0-9]*[a-z][a-z0-9]*$", n):
            if e[0].lower() != p.suffix.lower():
                return None
            n = n[:e.start()]
        if not (m := re.fullmatch(r"(.*?)(\d+)(\D*)", n)):
            return None
        visti.append((int(m[2]), (m[1], m[3]), n))
    numeri = {v[0] for v in visti}
    if len(visti) < 2 or len({v[1] for v in visti}) > 1 or len(numeri) < len(visti) or max(numeri) - min(numeri) != len(visti) - 1:
        return None
    return [n for _i, _t, n in sorted(visti, key=lambda v: v[0])]


def _cambia_nomi(coppie: list[tuple[Path, Path]]) -> None:
    """Tutti o nessuno. In due tempi solo quelli che si scambiano il nome fra loro; se uno e' aperto si rimettono com'erano gli altri."""
    da_tutti = {str(p).lower() for p, _q in coppie}
    segno, fatti, dopo, chi = f"~jack{int(time.time() * 1000) % 10 ** 8}", [], [], None
    scambi = {i for i, (p, q) in enumerate(coppie) if str(q).lower() in da_tutti and str(p).lower() != str(q).lower()}
    try:
        for i in sorted(scambi):
            chi, q = coppie[i]
            t = chi.with_name(f"{segno}-{i}{chi.suffix}")
            mani_file.rinomina(chi, t)
            fatti.append((chi, t))
            dopo.append((chi, t, q))
        for i, (p, q) in enumerate(coppie):
            if i not in scambi:
                chi = p
                mani_file.rinomina(p, q)
                fatti.append((p, q))
        for chi, t, q in dopo:
            mani_file.rinomina(t, q)
            fatti.append((t, q))
    except OSError as exc:
        restano = []
        for era, adesso in reversed(fatti):
            try:
                mani_file.rinomina(adesso, era)
            except OSError:
                restano.append(f"«{era.name}» adesso si chiama «{adesso.name}»")
        perche = f"in quella cartella c'e' gia' un altro file col nome che doveva avere «{chi.name}»." if isinstance(exc, FileExistsError) else _spiega(exc, chi)
        raise Errore("Nessuno ha cambiato nome: " + perche + (" Li ho lasciati tutti com'erano." if not restano else f" Attenzione: {'; '.join(restano[:5])}.")) from exc


def rinomina(a: dict) -> dict:
    """Uno o tanti. «Sardegna {n}» = lo stesso nome coi numeri, nell'ordine detto (per data: dalla piu' vecchia). L'ordine lo mette sempre questo codice, anche quando Jack ha
    gia' scritto i nomi uno per uno: guardando le date cinque foto su cinque erano rinominate, e due coppie scambiate (24/12/2026)."""
    quali = _quali({**a, "solo_file": True}, cambiare=True)
    _solo_i_nuovi(quali, a)
    nomi = a.get("nomi")
    nomi = [nomi] if isinstance(nomi, str) else [str(x) for x in nomi or []]
    if len(nomi) == 1 and len(quali) > 1:   # «208 a.pdf; 209 b.pdf; 210 c.pdf», i nomi in una parola sola: tutti prendevano quello intero, con un numero in fondo (2/1/2027)
        pezzi = [x.strip().strip("\"'«»") for x in re.split(r"\s*[;|\n]\s*", nomi[0].strip().strip("[]")) if x.strip()]
        if len(pezzi) != len(quali):
            pezzi = [x.strip().strip("\"'«»") for x in re.split(r"(?<=\.[a-zA-Z0-9]{3})[\"'»]?\s*,\s*|(?<=\.[a-zA-Z0-9]{4})[\"'»]?\s*,\s*", nomi[0].strip().strip("[]")) if x and x.strip()]
        nomi = pezzi if len(pezzi) == len(quali) else nomi
    uno_per_tutti = len(nomi) == 1 and (len(quali) > 1 or "{n}" in nomi[0])
    serie = _serie(nomi, quali) if a.get("ordina") and len(nomi) == len(quali) and not uno_per_tutti else None
    if a.get("ordina") and a.get("file") and (serie or uno_per_tutti):
        quali = [v["p"] for v in _in_ordine([{"p": p, "n": p.name, "d": p.is_dir(), "b": p.stat().st_size, "t": _quando(p, p.stat())} for p in quali], str(a["ordina"]))]
    nomi = serie or nomi
    if uno_per_tutti:
        modello = nomi[0] if "{n}" in nomi[0] else nomi[0] + " {n}"
        nomi = [modello.replace("{n}", str(i)) for i in range(1, len(quali) + 1)]
    come = _che_ordine(a, quali) if serie or uno_per_tutti else ""
    if len(nomi) != len(quali):
        raise Errore(f"I file sono {len(quali)} e i nomi nuovi {len(nomi)}: devono essere uno per ognuno, oppure un nome solo con «{{n}}» al posto del numero (es. «Sardegna {{n}}»).")
    nuovi = [p.with_name(_nome_buono(n, p)) for p, n in zip(quali, nomi)]
    doppi = {str(q).lower() for q in nuovi if [str(x).lower() for x in nuovi].count(str(q).lower()) > 1}
    if doppi:
        raise Errore(f"Due file finirebbero con lo stesso nome: {_elenco([q.name for q in nuovi if str(q).lower() in doppi], 4)}.")
    vecchi = {str(p).lower(): p for p in quali}   # «mare.jpg» e «Mare.jpg»: su certi dischi sono due file diversi
    occupati = [q.name for p, q in zip(quali, nuovi) if os.path.lexists(q) and not (str(q).lower() in vecchi and mani_file._stesso(vecchi[str(q).lower()], q))]
    if occupati:
        raise Errore(f"In {bella(nuovi[0].parent)} c'e' gia' {_elenco(occupati, 5)}, che non e' fra quelli da rinominare: scegli un altro nome.")
    coppie = [(p, q) for p, q in zip(quali, nuovi) if p.name != q.name]
    if not coppie:   # ripetuta uguale: non si segna un lavoro vuoto, se no «annulla» non troverebbe piu' quello vero
        return {"testo": f"Si {'chiamano' if len(quali) > 1 else 'chiama'} gia' cosi', in {bella(quali[0].parent)}: {_elenco([p.name for p in quali])}.", "quanti": 0, "gia": len(quali), "file": [], "in": bella(quali[0].parent)}
    if a.get("prova"):
        return _anteprima("Rinominare", quali, altro=", ".join(f"«{p.name}» → «{q.name}»" for p, q in coppie[:20]) + (f" e altri {len(coppie) - 20}" if len(coppie) > 20 else ""))
    quando = {p: _data(_quando(p, p.stat())) for p in quali[:30]} if "vecchi" in come else {}   # la data accanto al nome: chi legge vede che l'ordine e' giusto
    _cambia_nomi(coppie)
    _segna({"che": "rinomina", "coppie": [(str(p), str(q)) for p, q in coppie], "nuove": [], "detto": f"{len(coppie)} file rinominati in {bella(quali[0].parent)}"})
    ci_sono = [q.name for _, q in coppie if q.exists()]
    mostra = ", ".join(f"«{p.name}» → «{q.name}»" + (f" ({quando[p]})" if p in quando else "") for p, q in coppie[:30]) + (f" e altri {len(coppie) - 30}" if len(coppie) > 30 else "")
    return {"testo": f"Rinominati in {bella(quali[0].parent)}{come}: {len(ci_sono)}, controllato. {mostra}. Per tornare com'era: azione «annulla».", "quanti": len(ci_sono),
            "in": bella(quali[0].parent), "file": ci_sono, "no": 0}


def _altrove(quali: list[Path]) -> str:
    """Dentro una cartella copiata o compressa c'erano collegamenti ad altre cartelle: non si seguono, e si dice."""
    nomi = []
    for d in (p for p in quali if p.is_dir()):
        for sopra, sotto, file in os.walk(d):
            nomi += [x for x in (*sotto, *file) if mani_file.collegamento(Path(sopra, x)) and not _nascosto(Path(sopra, x))]
            sotto[:] = [x for x in sotto if not mani_file.collegamento(Path(sopra, x))]
            if len(nomi) > 20:
                break
    return f" Non ci ho messo {_elenco(nomi, 4)}: li' dentro {'era solo un collegamento' if len(nomi) == 1 else 'erano solo collegamenti'} ad altre cartelle." if nomi else ""


def comprimi(a: dict) -> dict:
    """Uno o piu' file, o una cartella intera, in uno zip accanto (o dove dice «in»)."""
    nomi = [str(x or "").strip() for x in ([a["nomi"]] if isinstance(a.get("nomi"), str) else a["nomi"] if isinstance(a.get("nomi"), list) else [])]   # una casella vuota = quel file tiene il suo nome. Come si chiamano li' dentro: i suoi file restano col loro nome (1/1/2027)
    nomi = nomi if any(nomi) else []
    if len(nomi) == 1 and nomi[0].lower().endswith(".zip"):   # e' il nome dello zip, non di quello che ci va dentro
        detto, nomi, nome_zip = str(a.get("in") or "").strip(), [], _nome_buono(re.split(r"[\\/]", nomi[0])[-1])
        if not detto.lower().endswith(".zip"):
            a = {**a, "in": detto.rstrip("/\\") + "/" + nome_zip if detto else nome_zip}
    quali = _quali(a)
    primo, detto = quali[0], str(a.get("in") or "").strip()
    nome = primo.name if primo.is_dir() else primo.stem
    if not detto:
        z = primo.parent / f"{nome if len(quali) == 1 else primo.parent.name}.zip"
    elif detto.lower().endswith(".zip"):
        p = _percorso(detto)
        z = p if p is not None else primo.parent / _nome_buono(detto)
    elif (est := re.search(r"(?i)\.(pdf|docx?|xlsx?|txt|jpe?g|png|rar|7z)$", detto)) and not ((p := _percorso(detto)) and p.is_dir()):   # faceva una cartella che si chiamava «referti.pdf»
        raise Errore(f"«comprimi» fa solo zip, non un file {est[0].lower()}." + (" Per unire piu' PDF in uno solo: azione «unisci», con «in» = il PDF nuovo." if est[1].lower() == "pdf" else ""))
    else:
        z = cartella(detto, creare=True) / f"{nome if len(quali) == 1 else primo.parent.name}.zip"
    _si_puo(z)
    if not z.parent.is_dir() and not a.get("prova"):
        _crea(z.parent)
    z = _libero(z)
    if len(nomi) == 1 and (len(quali) > 1 or "{n}" in nomi[0]):
        modello = nomi[0] if "{n}" in nomi[0] else re.sub(r"(\.\w{1,5})?$", r" {n}\1", nomi[0], count=1)
        foto = (".jpg", ".jpeg", ".png", ".webp", ".heic", ".bmp", ".tif", ".tiff", ".gif")
        che, k = Path(modello).suffix.lower(), iter(range(1, len(quali) + 1))   # «COGNOME_{n}.jpg» con dentro anche titoli.txt: quello non e' una foto, e resta com'e'
        nomi = ["" if che in foto and p.suffix.lower() not in foto and p.is_file() else modello.replace("{n}", str(next(k))) for p in quali]
    if nomi and len(nomi) != len(quali):
        raise Errore(f"I file sono {len(quali)} ({_elenco([p.name for p in quali], 12)}) e i nomi {len(nomi)}: devono essere uno per ognuno, nello stesso ordine di «file».")
    lato = int(m[0]) if (m := re.search(r"\d{2,5}", str(a.get("lato") or ""))) else 0
    dentro, presi = [], set()
    for i, p in enumerate(quali):
        suo = nomi[i] if nomi else ""
        nome, n = _nome_buono(suo, p) if suo else p.name, 1
        if suo and nome.lower() in presi:
            raise Errore(f"Due file nello zip avrebbero lo stesso nome, «{nome}».")
        while nome.lower() in presi:   # due «foto.jpg» da due cartelle: nello zip il secondo prenderebbe il posto del primo
            n += 1
            nome = f"{p.stem} ({n}){p.suffix}" if p.is_file() else f"{p.name} ({n})"
        presi.add(nome.lower())
        dentro += [(x, Path(nome) / x.relative_to(p)) for x in mani_file.tutti(p)] if p.is_dir() else [(p, Path(nome))]
    peso = sum(f.stat().st_size for f, _ in dentro)
    if not dentro:
        raise Errore("Non c'e' nessun file da comprimere.")
    if peso > MASSIMO_ZIP:
        raise Errore(f"Sono {_peso(peso)}: troppi per uno zip solo.")
    if a.get("prova"):
        return _anteprima("Comprimere", quali, altro=f"{_elenco([p.name + (f' (li’ dentro «{x}»)' if x and x != p.name else '') for p, x in zip(quali, nomi or [''] * len(quali))], 10)} ({len(dentro)} file, {_peso(peso)}) in «{z.name}», in {bella(z.parent)}")
    fine, provvisorio = time.monotonic() + TEMPO_ZIP, mani_file.provvisorio(z)
    cassetto, venute = tempfile.TemporaryDirectory(prefix="jack-zip-", ignore_cleanup_errors=True), {}
    try:
        if lato or nomi or a.get("formato"):   # le foto piu' grandi del lato, e quelle di un altro formato, ci vanno rifatte: le sue non si toccano
            from . import converti as rifare
            for i, (vero, come) in enumerate(dentro):
                if time.monotonic() > fine:
                    raise Errore("Sono troppe foto da rimpicciolire in una volta: falle un po' per volta.")
                q, nome, com_e = rifare.per_lo_zip(vero, come.name, lato, str(a.get("formato") or "").lower().strip(" .*"), Path(cassetto.name), i)
                if nome != come.name:   # «mare.png» diventa «mare.jpg», e c'era gia' (anche due volte, con «mare.webp»)
                    occupati, base, n = {x.as_posix().lower() for j, (_v, x) in enumerate(dentro) if j != i}, Path(nome), 1
                    while come.with_name(nome).as_posix().lower() in occupati:
                        n += 1
                        nome = f"{base.stem} ({n}){base.suffix}"
                dentro[i] = (q, come.with_name(nome))
                venute[i] = com_e
        with zipfile.ZipFile(provvisorio, "w", zipfile.ZIP_DEFLATED, compresslevel=5, strict_timestamps=False) as f:
            for vero, come in dentro:
                if time.monotonic() > fine:
                    raise Errore(f"Sono {_peso(peso)}: ci vuole troppo per farlo da qui. Fallo con Esplora file (tasto destro, «Comprimi»).")
                f.write(vero, come.as_posix())
        with zipfile.ZipFile(provvisorio) as f:
            if len(set(f.namelist())) != len(dentro):
                raise Errore("Lo zip e' venuto incompleto: non l'ho tenuto.")
        z = mani_file.sposta(provvisorio, z)[0]
    except OSError as exc:
        raise Errore("Non compresso: " + _spiega(exc, primo)) from exc
    finally:
        provvisorio.unlink(missing_ok=True)
        cassetto.cleanup()
    _segna({"che": "copia", "coppie": [("", str(z))], "nuove": [], "detto": f"creato {bella(z)}"})
    fuori = _altrove(quali)
    if venute:   # che cosa c'e' dentro, com'e' venuto
        fuori = " Li' dentro: " + ", ".join(f"«{come.as_posix()}»" + (f" ({venute[i]})" if venute.get(i) else "") for i, (_q, come) in enumerate(dentro[:30])) + (f" e altri {len(dentro) - 30}" if len(dentro) > 30 else "") + "." + fuori
    return {"testo": f"Creato {bella(z)}: {len(dentro)} file, {_peso(z.stat().st_size)}, controllato. Gli originali sono ancora al loro posto.{fuori}", "quanti": len(dentro), "in": bella(z.parent), "file": [z.name], "no": 0}


def _nome_nello_zip(i: zipfile.ZipInfo) -> Path:
    """Il posto di quel file, con nomi che questo computer accetta: «Nota 12:30.txt» fatto su un Mac, «Perché no?.txt», gli accenti degli zip vecchi."""
    nome = i.filename
    if not i.flag_bits & 0x800 and not nome.isascii():   # chi l'ha fatto non ha detto in che alfabeto: il Mac usa utf-8, Windows quello della sua lingua
        try:
            grezzo = nome.encode("cp437")
            nome = next((t for c in ("utf-8", "cp850") for t in [_prova_a_leggere(grezzo, c)] if t), nome)
        except UnicodeError:
            pass
    pezzi = []
    for x in re.split(r"[\\/]+", nome):
        if x in ("", "."):
            continue
        if x == ".." or not pezzi and re.fullmatch(r"[A-Za-z]:", x):
            raise ValueError(nome)
        if WINDOWS:
            x = re.sub(r'[<>:"|?*\x00-\x1f]', "_", x).rstrip(". ") or "_"
            x = "_" + x if re.fullmatch(r"(?i)(?:con|prn|aux|nul|com\d|lpt\d)(?:\..*)?", x) else x
        pezzi.append(x[:200])
    if not pezzi:
        raise ValueError(nome)
    return Path(*pezzi)


def _prova_a_leggere(grezzo: bytes, come: str) -> str:
    try:
        return grezzo.decode(come)
    except UnicodeError:
        return ""


def _mail_dette(a: dict) -> list[Path]:
    """Le mail salvate da cui vuole gli allegati: dette per nome, o tutte quelle di una cartella. [] = e' uno zip."""
    detti = _elenco_di(a.get("file"))
    if len(detti) == 1 and re.search(r"(?i)\.(?:zip|7z|rar|tar|gz)$", detti[0]) or not detti and not str(a.get("cartella") or "").strip():
        return []
    try:
        quali, _no = _quali_ci_sono({k: v for k, v in a.items() if k != "nomi"}, False)
    except Errore:
        if any(mail_salvata.e_una_mail(t) for t in detti):
            raise
        return []
    quali = [x for p in quali for x in (sorted(p.iterdir()) if p.is_dir() else [p])]
    return [] if any(p.suffix.lower() == ".zip" for p in quali) else [p for p in quali if mail_salvata.e_una_mail(p.name)]


def _allegati(a: dict, mail: list[Path]) -> dict:
    """Gli allegati delle mail salvate, ognuno col suo nome (due «F24.pdf» diversi prendono l'oggetto della mail). Le mail restano dove sono (1/1/2027: «non li so tirare fuori»)."""
    detto = str(a.get("in") or "").strip()
    dove = cartella(detto, creare=True) if detto else mail[0].parent / ("Allegati" if len(mail) > 1 else f"Allegati {mail[0].stem}"[:120].strip(" ."))
    lette, no, senza, disegnini, tagliate, fine = [], [], [], [], [], time.monotonic() + TEMPO_ZIP
    for p in mail:
        if p.stat().st_size > 300 * 1024 ** 2 or time.monotonic() > fine:
            no.append(f"«{p.name}» e' troppo grande.")
            continue
        try:
            m = mail_salvata.apri(p.read_bytes(), p.name)
        except ValueError:
            no.append(f"«{p.name}» non e' una mail che so aprire.")
            continue
        suoi = [x for x in m["allegati"] if not x["disegnino"]]
        disegnini += [x["nome"] for x in m["allegati"] if x["disegnino"]]
        if not suoi:
            senza.append(p.name)
        elif m.get("tagliata"):
            tagliate.append(p.name)
        lette.append((p, m["oggetto"], [(x["nome"], hashlib.sha256(x["dati"]).hexdigest()) for x in suoi], sum(len(x["dati"]) for x in suoi)))
    salva, uguali, virus = mail_salvata.nomi([(p.name, o, s) for p, o, s, _n in lette])
    if not salva:
        raise Errore((" ".join(no) + " " if no else "") + (f"Dentro {'a queste mail' if len(lette) > 1 else 'a questa mail'} non ci sono allegati{', solo immagini piccole dentro al testo (di solito la firma): ' + _elenco(disegnini) if disegnini else ''}." if lette and not virus else "") + (f" Ci sono solo programmi ({_elenco(virus)}), e non li tiro fuori: per mail di solito sono virus." if virus else ""))
    if a.get("prova"):
        return _anteprima("Estrarre", [p for p, *_x in lette], altro=f"{len(salva)} allegati in {bella(dove)}: {_elenco([n for _i, _j, n in salva])}")
    if shutil.disk_usage(next(x for x in (dove, *dove.parents) if x.exists())).free < sum(x[3] for x in lette) * 1.05:
        raise Errore("Sul disco non c'e' posto per questi allegati.")
    nuove, messi, detti, gia = _crea(dove), [], [], []
    try:
        for i, (p, _o, suoi, _n) in enumerate(lette):
            miei = [(j, n) for k, j, n in salva if k == i]
            dati = [x["dati"] for x in mail_salvata.apri(p.read_bytes(), p.name)["allegati"] if not x["disegnino"]] if miei else []
            for j, n in miei:
                q = dove / n
                if q.is_file() and q.stat().st_size == len(dati[j]) and q.read_bytes() == dati[j]:   # tirato fuori prima
                    gia.append(n)
                    continue
                q = _libero(q, cartella=False)
                messi.append(q)
                with open(q, "xb") as verso:
                    verso.write(dati[j])
                detti.append(f"«{q.name}»" + (f" (da «{p.name}»)" if len(lette) > 1 else ""))
        if any(not q.is_file() for q in messi):
            raise Errore("Qualche allegato non e' rimasto sul disco (l'antivirus?): non ho lasciato niente a meta'.")
    except (OSError, Errore) as exc:
        for q in messi:
            q.unlink(missing_ok=True)
        _togli_vuote(nuove)
        raise exc if isinstance(exc, Errore) else Errore(f"Gli allegati non si riescono a salvare: {exc.strerror or exc}.") from exc
    if messi:
        _segna({"che": "copia", "coppie": [("", str(x)) for x in messi], "nuove": [str(x) for x in nuove], "detto": f"gli allegati di {len(lette)} mail"})
    return {"testo": (f"{'Estratti ' + str(len(messi)) + ' allegati' if len(messi) != 1 else 'Estratto 1 allegato'} in {bella(dove)}, controllato: {', '.join(detti[:40])}{f' e altri {len(detti) - 40}' if len(detti) > 40 else ''}." if messi else f"Gli allegati sono gia' tutti in {bella(dove)}.")
            + (f" C'erano gia', uguali: {_elenco(gia)}." if gia and messi else "") + (f" Allegati uguali in piu' mail, salvati una volta: {_elenco(list(dict.fromkeys(uguali)))}." if uguali else "") + (f" Senza allegati: {_elenco(senza)}." if senza else "")
            + (f" NON tirati fuori perche' sono programmi, e per mail di solito sono virus: {_elenco(virus)}. Dillo all'utente." if virus else "") + (f" Non riusciti: {' '.join(no[:8])}" if no else "") + " Le mail sono ancora al loro posto."
            + (f" Nel testo c'erano anche immagini piccole, di solito la firma, e non le ho salvate: {_elenco(list(dict.fromkeys(disegnini)))}." if disegnini else "") + (f" ATTENZIONE: {_elenco(tagliate)} finisce a meta' (salvata o scaricata male): l'ultimo allegato puo' essere rovinato. Dillo all'utente." if tagliate else "")
            + (f" Vuoti, zero byte, perche' la mail non e' stata scaricata tutta: {_elenco(vuoti)}. Dillo all'utente." if (vuoti := [q.name for q in messi if not q.stat().st_size]) else ""),
            "quanti": len(messi), "in": bella(dove), "file": [q.name for q in messi] or gia, "no": len(no)}


def estrai(a: dict) -> dict:
    """Tutto lo zip nella cartella detta, se e' nuova o vuota («in una cartella Nonna sul desktop»); se c'e' gia' dell'altro, o se ha detto solo «sul desktop», in una che si chiama come lo zip."""
    if mail := _mail_dette(a):
        return _allegati(a, mail)
    z = _uno(a)
    if not zipfile.is_zipfile(z):
        raise Errore(f"«{z.name}» non e' uno zip che so aprire: aprilo con pc_apri.")
    detto = str(a.get("in") or "").strip()
    with zipfile.ZipFile(z) as f:
        voci = [i for i in f.infolist() if not i.is_dir()]
        peso = sum(i.file_size for i in voci)
        meta = cartella(detto, creare=True) if detto else None
        sua = meta is not None and meta not in cartelle().values() and meta.parent != meta and not (meta.is_dir() and _dentro(meta))   # una chiavetta vuota no: sarebbero tutti sparsi
        dove = meta if sua else _libero((meta or z.parent) / z.stem)
        disco = next(x for x in (dove, *dove.parents) if x.exists())
        if len(voci) > 50_000 or peso > MASSIMO_ZIP or shutil.disk_usage(disco).free < peso * 1.05:
            raise Errore(f"«{z.name}» aperto sarebbe {_peso(peso)} in {len(voci)} file: troppo.")
        if any(i.flag_bits & 0x1 for i in voci):
            raise Errore(f"«{z.name}» e' protetto da una password: lo apre l'utente.")
        try:
            nomi = [_nome_nello_zip(i) for i in voci]
        except ValueError as exc:   # un nome che uscirebbe dalla cartella («../../»)
            raise Errore(f"«{z.name}» ha dentro file che vogliono finire fuori dalla sua cartella: non lo apro.") from exc
        if nomi and all(len(n.parts) > 1 for n in nomi) and len(prime := {piatto(n.parts[0]) for n in nomi}) == 1 and prime & {piatto(dove.name), piatto(z.stem)}:
            nomi = [Path(*n.parts[1:]) for n in nomi]   # «Nonna.zip» con dentro «Nonna»: una cartella sola, non «Nonna/Nonna»
        if a.get("prova"):
            return _anteprima("Estrarre", [z], altro=f"«{z.name}» ({len(voci)} file) in {bella(dove)}")
        nuove, base, fine, messi = _crea(dove), dove.resolve(), time.monotonic() + TEMPO_ZIP, []
        try:
            for i, nome in zip(voci, nomi):
                if time.monotonic() > fine:
                    raise Errore("Ci vuole troppo: aprilo con Esplora file.")
                q = dove / nome
                if base not in q.resolve().parents:
                    raise Errore(f"«{z.name}» ha dentro file che vogliono finire fuori dalla sua cartella: non lo apro.")
                q.parent.mkdir(parents=True, exist_ok=True)
                q = _libero(q, cartella=False)   # due nomi uguali, o diversi solo nelle maiuscole
                messi.append(q)
                with f.open(i) as da, open(q, "xb") as verso:
                    shutil.copyfileobj(da, verso, 1 << 20)
            if (arrivati := sum(os.path.lexists(q) for q in messi)) != len(voci):
                raise Errore(f"«{z.name}»: dentro ci sono {len(voci)} file e ne sono usciti {arrivati}. Non ho lasciato niente a meta': aprilo con Esplora file.")
        except (OSError, zipfile.BadZipFile, RuntimeError, Errore) as exc:
            for x in [dove] if dove in nuove else _in_cima_a(dove, messi):   # solo quello che ci ha messo Jack: la cartella vuota c'era gia'
                shutil.rmtree(x, ignore_errors=True) if x.is_dir() else x.unlink(missing_ok=True)
            _togli_vuote([x for x in nuove if x != dove])
            raise exc if isinstance(exc, Errore) else Errore(f"«{z.name}» e' rovinato o non si apre: non ho lasciato niente a meta'.") from exc
    fatti = [dove] if dove in nuove else _in_cima_a(dove, messi)
    _segna({"che": "copia", "coppie": [("", str(x)) for x in fatti], "nuove": [str(x) for x in nuove if x != dove], "detto": f"estratto {z.name}"})
    altro = f" In {bella(meta)} c'era gia' dell'altro: per non mescolarli stanno in una cartella loro." if meta is not None and not sua and meta not in cartelle().values() else ""
    return {"testo": f"Estratti {len(voci)} file in {bella(dove)}: {_pochi(dove)}.{altro} Lo zip e' ancora al suo posto.", "quanti": len(voci), "in": bella(dove), "file": [dove.name], "no": 0}


def _in_cima_a(dove: Path, messi: list[Path]) -> list[Path]:
    """Le voci di quella cartella che contengono i file messi."""
    return list(dict.fromkeys(dove / q.relative_to(dove).parts[0] for q in messi))


def _nel_cestino(p: Path) -> str | None:
    """Lo butta, e sul Mac dice come si chiama adesso nel Cestino: a chi trova gia' il suo nome il Finder aggiunge l'ora («nota 15.25.10.txt»)."""
    if mani_file.senza_cestino(p):
        raise OSError(errno.ENOTSUP, "su una chiavetta o una cartella di rete il cestino non c'e', e li' sparirebbe per sempre: lo toglie l'utente, se vuole")
    if WINDOWS:
        import ctypes
        from ctypes import wintypes

        class Op(ctypes.Structure):
            _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT), ("pFrom", ctypes.c_wchar_p), ("pTo", ctypes.c_wchar_p), ("fFlags", ctypes.c_ushort), ("fAnyOperationsAborted", wintypes.BOOL),
                        ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", ctypes.c_wchar_p)]
        nomi = ctypes.create_unicode_buffer(str(p) + "\0\0")
        op = Op(None, 3, ctypes.cast(nomi, ctypes.c_wchar_p), None, 0x40 | 0x10 | 0x4 | 0x400 | 0x4000, False, None, None)  # annullabile, in silenzio; se non ci sta nel cestino non cancella
        esito = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
        if esito or op.fAnyOperationsAborted or os.path.lexists(p):
            raise OSError(esito, "il cestino non l'ha preso")
        return None
    from .strato import SU_LINUX
    if SU_LINUX:
        from . import linux_programmi
    comando = linux_programmi.nel_cestino(p) if SU_LINUX else ["osascript", *[x for r in (
        "on run a", 'tell application "Finder"', "set x to delete (POSIX file (item 1 of a) as alias)", "try", "return name of x", "end try", "end tell", 'return ""', "end run") for x in ("-e", r)], str(p)]
    fatto = subprocess.run(comando, capture_output=True, text=True, timeout=30)
    if fatto.returncode or os.path.lexists(p):
        raise OSError(fatto.returncode or 1, (fatto.stderr or "il cestino non l'ha preso").strip()[:160])
    return "" if SU_LINUX else (fatto.stdout or "").strip()


_DOPPI = re.compile(r"(?i)^(?:(?:i|le|gli|tutti|tutte|the|all) ){0,2}(?:(?:file|files|foto|immagini|photos?|images?) )?(?:doppi[aeo]?|doppion[ei]|duplicat[ieao]|duplicates?|copie|doublons?|duplikate|duplicados?)(?: files?| photos?)?$")


def _vuole_i_doppi(a: dict) -> bool:
    """«doppioni» e' il comando; ma se li' c'e' proprio una cartella (o un file) che si chiama «Doppioni», o «Copie», e' lei: al suo posto finivano nel cestino i file uguali (25/12/2026)."""
    if str(a.get("doppioni") or "").lower() in _SI:
        return True
    detti = [t for t in _elenco_di(a.get("file")) if _DOPPI.match(t)]
    return bool(detti) and not (str(a.get("cartella") or "").strip() and any(_dentro_a(cartella(a["cartella"]), t) for t in detti))


def _solo_i_doppi(a: dict, tranne: Path | None = None) -> tuple[list[Path], str, dict[Path, str], bool]:
    """«Butta i doppioni»: di ogni gruppo di file identici uno resta, e quello che si somiglia solo nel nome non si tocca.
    -> (da buttare, che cosa dire, {file: chi resta al suo posto}, li ho confrontati proprio tutti?)."""
    detti = [t for t in _elenco_di(a.get("file")) if not _DOPPI.match(t)]
    base = cartella(a["cartella"]) if str(a.get("cartella") or "").strip() else None
    scelti = _quali({**a, "file": detti or ["*"], "come_prova": ""}, cambiare=True) if detti or base else []
    if not scelti:
        raise Errore("Di' in quale «cartella» cercare i doppioni.")
    if len(scelti) == 1 and scelti[0].is_dir():
        base, detti, scelti = scelti[0], [], []
    dove, programmi = [base] if base and not detti else list(dict.fromkeys(p.parent for p in scelti)), []
    fuori = lambda p: tranne is not None and (p == tranne or tranne in p.parents)  # noqa: E731
    tutti = [p for d in dove for p in (v["p"] for v in _dentro(d) if not v["d"]) if not fuori(p)]
    a_fondo = str(a.get("anche_dentro") or "").lower() in _SI   # «sparsi nelle sottocartelle» (1/1/2027)
    uguali, intero, saltati = ([], True, []) if a_fondo else doppioni.gruppi(tutti, 30)
    solo_qui = bool(uguali) and not detti and any(v["d"] for d in dove for v in _dentro(d))
    if not uguali and not detti:   # in quella cartella no: in quelle dentro?
        tutti, visti = [], intero
        for d in dove:
            file, suoi, tutto = doppioni.sotto(d)
            tutti, programmi, visti = tutti + [p for p in file if not fuori(p)], programmi + suoi, visti and tutto
        uguali, intero, saltati = doppioni.gruppi(tutti, 30)
        intero = intero and visti
    chiesti, via, resta, protetti = {str(p).lower() for p in scelti if p.is_file()} if detti else set(), [], {}, []

    def come(p: Path) -> str:   # «licenza.txt» (resta «licenza.txt») non diceva quale
        return next((p.relative_to(d).as_posix() for d in dove if d in p.parents), p.name)
    for g in uguali:
        nominati = [p for p in g if str(p).lower() in chiesti]
        if detti and not nominati:
            continue
        restano = [p for p in g if p not in nominati] if detti else []
        chi = doppioni.chi_resta(restano or g)
        for p in (nominati if restano else [x for x in g if x != chi]):
            try:
                resta[_si_puo(p, True)] = come(chi)
                via.append(p)
            except Errore:   # uno che non si tocca non ferma gli altri
                protetti.append(p)
    unici = [p.name for p in scelti if p.is_file() and not any(p == x or str(p).lower() == str(x).lower() for g in uguali for x in g)] if detti else []
    nota = (f" NON {'e un doppione' if len(unici) == 1 else 'sono doppioni'}, il contenuto e' diverso da tutti gli altri, e {'resta' if len(unici) == 1 else 'restano'} dov'{'e' if len(unici) == 1 else 'erano'}: {_elenco(unici, 8)}."
            .replace("NON e un", "NON e' un").replace("dov'e:", "dov'e':") if unici else "") + ("" if intero else " Il confronto non e' finito, sono tanti o molto grandi: qualcuno puo' essere sfuggito.")
    nota += " Ho confrontato solo i file di questa cartella, non quelli nelle cartelle dentro." if solo_qui else ""
    nota += f" Non confrontati {len(saltati)}: {_elenco([come(p) for p in saltati], 6)}, {_perche_saltati(saltati)}." if saltati else ""
    nota += f" Dentro {_elenco([come(p) for p in programmi], 4)} non ho guardato: li' c'e' un programma, e le sue copie gli servono." if programmi else ""
    nota += f" Lasciati dove sono, perche' possono contenere chiavi o password: {_elenco([come(p) for p in protetti], 4)}." if protetti else ""
    return via, nota, resta, intero and not saltati


def _dove_sta_il_doppio(p: Path, resta: str) -> str:
    """Il nome, e quando chi resta sta in un'altra cartella (o si chiama uguale) anche dove: tante cartelle quante bastano a distinguerli."""
    pezzi = resta.split("/")
    return p.name if len(pezzi) == 1 and pezzi[0] != p.name else "/".join(p.parts[-max(2, len(pezzi)):])


def cestina(a: dict) -> dict:
    nota, resta, certo = "", {}, True
    if _vuole_i_doppi(a):
        try:
            quali, nota, resta, certo = _solo_i_doppi(a)
        except Errore:
            if not a.get("come_prova"):
                raise
        if a.get("come_prova"):
            quali = _quali(a, cambiare=True)
        elif not quali:
            return {"testo": ("Nessun doppione: i file sono tutti diversi fra loro" if certo else "Fra i file che ho potuto confrontare non ci sono doppioni") + ", e non ho buttato niente." + nota,
                    "quanti": 0, "in": "Cestino", "file": [], "no": 0}
    else:
        quali = _quali(a, cambiare=True)
        _stona(quali, a)
    if a.get("prova"):
        return _anteprima("Mettere nel cestino", quali, altro=", ".join(f"«{_dove_sta_il_doppio(p, resta[p])}» (resta «{resta[p]}», identico)" for p in quali[:40]) + (f" e altri {len(quali) - 40}" if len(quali) > 40 else "") if resta else "")
    fatti, buttati, no, collegati, diversi, cominciato = [], [], [], [], {}, time.time()
    for p in quali:
        try:
            if WINDOWS and mani_file.collegamento(p):   # si toglie il collegamento; la cartella vera, che sta altrove, resta dov'e'
                vera = p.resolve()
                mani_file.butta(p)
                collegati.append(f"«{p.name}» era solo un collegamento: l'ho tolto, e la cartella vera e' ancora in {bella(vera)}.")
                continue
            nome = _nel_cestino(p)
            if nome and isinstance(nome, str) and nome != p.name:
                diversi[str(p)] = nome
            fatti.append(_dove_sta_il_doppio(p, resta[p]) if p in resta else p.name)
            buttati.append((str(p), ""))
        except (OSError, subprocess.TimeoutExpired) as exc:
            no.append(_spiega(exc, p) if isinstance(exc, OSError) else f"«{p.name}»: il cestino non risponde.")
    if collegati and not fatti:
        return {"testo": " ".join([*collegati[:8], *(["NON riusciti: " + " ".join(no[:8])] if no else [])]), "quanti": len(collegati), "in": "Cestino", "file": [], "no": len(no)}
    if fatti:
        _segna({"che": "cestino", "coppie": buttati, "nuove": [], "detto": f"{len(fatti)} file nel cestino", "da": cominciato, **({"nel_cestino": diversi} if diversi else {})})
    return {"testo": (f"Nel cestino: {len(fatti)}, controllato. {_elenco(fatti)}. Si possono riprendere: azione «annulla», o «Ripristina» nel Cestino." if fatti else "Niente di fatto.")
            + (f" Resta{'no' if len(set(resta.values())) > 1 else ''}: {_elenco(sorted(set(resta.values())))}." if resta and fatti else "") + nota
            + "".join(f" {c}" for c in collegati[:8]) + (f" NON riusciti {len(no)}: " + " ".join(no[:8]) if no else ""), "quanti": len(fatti), "in": "Cestino", "file": fatti, "no": len(no)}


def _e_il_cestino(t) -> bool:
    n = piatto(str(t or "").strip().strip("\"'«»/\\"))
    return bool(n) and (n in CESTINO or _SENZA_CARTELLA.sub("", n) in CESTINO)


_CON_L_ORA = r" \d{1,2}[.:]\d{2}[.:]\d{2}(?:[ \u202f\u00a0]?[AaPp]\.?[Mm]\.?)?"   # quello che il Finder aggiunge al nome


def _da_dove_venivano(voci: list[dict]) -> None:
    """Sul Mac da dove veniva ogni cosa lo scrive il Finder, e a volte molto dopo. Quelle buttate da Jack le sa Jack: il posto di prima, e il nome vero (25/12/2026)."""
    if not cestino.SU_MAC and all(v["p"] for v in voci):
        return
    _riprendi()
    piano, per_nome, con_l_ora = lambda t: unicodedata.normalize("NFC", str(t)), {}, {}
    for v in voci:
        per_nome.setdefault(piano(v["n"]), []).append(v)
        if m := re.fullmatch("(.+?)" + _CON_L_ORA + r"(\.[^.]{1,20})?", piano(v["n"])):
            con_l_ora.setdefault(m[1] + (m[2] or ""), []).append(v)
    for c in sorted((c for cose in list(_FATTI.values()) for c in cose if c.get("che") == "cestino"), key=lambda c: -float(c.get("quando") or 0)):
        quando, altri = float(c.get("quando") or 0), c.get("nel_cestino") or {}
        for coppia in c.get("coppie") or []:
            p = Path(coppia[0])
            # Sul Mac un appunto del Finder puo' essere di un altro file con lo stesso nome, ripreso da tempo: per quello buttato da Jack in quel momento vale il posto che sa Jack (25/12/2026).
            da = float(c.get("da") or quando - 3600) - 120
            suoi = lambda q, da=da: [v for v in q if v["t"] <= quando + 5 and (v["p"] is None or cestino.SU_MAC and not v.get("di_jack") and da <= v["t"])]  # noqa: B023, E731
            v = next(iter(suoi(per_nome.get(piano(altri.get(coppia[0]) or p.name)) or [])), None)
            if v is None and str(p) not in altri:   # il Finder non ha detto come l'ha chiamato
                v = next((v for v in suoi(con_l_ora.get(piano(p.name)) or []) if quando - 120 <= v["t"]), None)
            if v is not None:
                v.update(p=p, chi=v["qui"].name if v["qui"] is not None else v["n"], n=p.name, di_jack=True)


def _dal_cestino(**come) -> tuple[list[dict], bool]:
    try:
        voci, a_meta = cestino.voci(**come)
        _da_dove_venivano(voci)
        return voci, a_meta
    except (OSError, subprocess.SubprocessError) as exc:
        raise Errore(f"Il Cestino non si lascia leggere ({getattr(exc, 'strerror', '') or exc}): aprilo con pc_apri «Cestino», e da li' «Ripristina».") from exc


def _stava(v: dict) -> str:
    return ", ".join([*([f"stava in {bella(v['p'].parent)}"] if v["p"] else []), *([f"buttat{'a' if v['d'] else 'o'} {_data(v['t'])}"] if v["t"] > 0 else [])])


def _elenco_del_cestino(filtro: str = "", voci=None, a_meta: bool = False) -> dict:
    """Che cosa c'e' nel Cestino, dal piu' recente. Non e' una cartella come le altre: ogni cosa ha un posto suo dove tornare."""
    if voci is None:
        voci, a_meta = _dal_cestino()
    voto = _voto(filtro)
    buone = [v for v in voci if not filtro or voto(v["n"], v["p"] or Path(v["n"])) >= 0.99]
    if not buone:
        return {"testo": f"Nel Cestino non c'e' niente{f' con «{filtro}» nel nome' if filtro else ''}." + (f" Ci sono: {_elenco([v['n'] for v in voci])}." if filtro and voci else "") + (" (Non ho fatto in tempo a guardarlo tutto.)" if a_meta else "")}
    righe = [f"- «{v['n']}»{' (cartella)' if v['d'] else ''}" + (f" — {_stava(v)}" if _stava(v) else "") for v in buone[:TROVATI]]
    return {"testo": "\n".join([f"Nel Cestino{f', con «{filtro}» nel nome' if filtro else ''}: {len(buone)}{' o piu' + chr(39) if a_meta else ''}, dal piu' recente.", *righe, *([f"… altri {len(buone) - TROVATI}: restringi con qualche parola del nome."] if len(buone) > TROVATI else []),
                                "Per rimetterne uno dov'era: pc_file_cambia con azione «ripristina» e in «file» il suo nome."])}


_NON_DICE = frozenset(piatto(x) for x in ("file documento documenti cartella foto immagine immagini video cosa cose roba quello quella quelli quelle questo questa mio mia miei mie suo sua il lo la i gli le l un uno una del della dei delle di che ho "
                                          "hai buttato buttata cancellato cancellata eliminato eliminata prima ieri oggi ultimo ultima the my that this it file files document folder photo picture image thing i deleted last").split())


def _proprio_lui(detto: str, nome: str) -> bool:
    """«fattura 3» non e' «fattura 2023»: i numeri devono essere quelli. E «il file», «mia», «x» non sono il nome di niente (25/12/2026: tornava la prima cosa che capitava)."""
    parole, sue = re.findall(r"\w+", piatto(detto)), re.findall(r"\d+|[^\W\d_]+", piatto(nome))
    senza_zeri = {x.lstrip("0") or "0" for x in sue if x.isdigit()}
    if any((n.lstrip("0") or "0") not in senza_zeri for n in re.findall(r"\d+", piatto(Path(detto).stem))):
        return False
    return any(len(p) >= 2 and p not in _NON_DICE for p in parole)


def _quelle_nel_cestino(nome: str, voci: list[dict]) -> list[dict]:
    """Le cose del Cestino che si chiamano cosi': quel percorso, quel nome, o tutte quelle parole. Dello stesso file buttato piu' volte, l'ultima."""
    try:
        p = _percorso(nome)
    except Exception:  # noqa: BLE001 - un nome strano non e' un percorso
        p = None
    if p is not None and _e_il_cestino(nome.replace("\\", "/").split("/")[0]):
        p = None
    solo = re.split(r"[\\/]", nome)[-1].strip() or nome
    voto, stesso = _voto(solo), lambda a, b: os.path.normcase(str(a)) == os.path.normcase(str(b))
    if any(c in nome for c in "*?"):
        return [v for v in voci if _va_bene(v["n"], solo)]
    prese = ([v for v in voci if p is not None and v["p"] and (stesso(v["p"], p) or stesso(v["p"].parent, p.parent) and _si_chiama(v["n"], p.name, v["d"]))]
             or [v for v in voci if _si_chiama(v["n"], solo, v["d"])] or [v for v in voci if _proprio_lui(solo, v["n"]) and voto(v["n"], v["p"] or Path(v["n"])) >= 0.99])
    if p is not None and re.search(r"[\\/]", nome) and (li := [v for v in prese if v["p"] and p.parent in v["p"].parents]):   # «Desktop/conti.txt», e dei due «conti.txt» uno stava in Desktop/a
        prese = li
    viste, fuori = set(), []
    for v in prese:   # dal piu' recente
        chiave = os.path.normcase(str(v["p"] or v["n"]))
        if chiave not in viste:
            viste.add(chiave)
            fuori.append(v)
    return fuori


def _dove_torna(v: dict, a: dict) -> tuple[Path, str]:
    """(il percorso intero dove rimetterla, quello che c'e' da dire): dov'era; o dove vuole l'utente, se ha detto un altro posto."""
    if str(a.get("in") or "").strip():
        detto = str(a["in"]).strip()
        ultimo = re.split(r"[\\/]", detto.rstrip("\\/"))[-1]
        if not v["d"] and Path(v["n"]).suffix and Path(ultimo).suffix.lower() == Path(v["n"]).suffix.lower():   # ha scritto anche il nome del file
            detto = detto.rstrip("\\/")[:-len(ultimo)].rstrip("\\/") or (str(v["p"].parent) if v["p"] else "Desktop")
        base = cartella(detto, creare=True)
        if not v["p"] or base not in (v["p"].parent, *v["p"].parents):   # «sul desktop», e stava in Desktop/Ricette: torna li'
            return base / v["n"], ""
    if v["p"]:
        return v["p"], ""
    return (cartelle().get("desktop") or Path.home().resolve()) / v["n"], " Dove stava prima su questo computer non si sa: dillo all'utente, e se lo vuole altrove spostalo."


def ripristina(a: dict) -> dict:
    """Dal Cestino al suo posto, col suo nome. Senza nomi dice che cosa c'e' dentro. Se quelle parole vanno bene a piu' cose dice quali, e non rimette niente."""
    nomi = [a["file"]] if isinstance(a.get("file"), str) else [str(x) for x in a.get("file") or []]
    nomi = [n for n in (x.strip().strip("\"'«»").strip() for x in nomi) if n] or [x for x in (str(a.get("cerca") or "").strip(),) if x]
    voci, a_meta = _dal_cestino()
    if not nomi or all(_e_il_cestino(n) for n in nomi):
        return _elenco_del_cestino("", voci, a_meta)
    prese, no = [], []
    for nome in nomi[:MASSIMO_FILE]:
        quali = _quelle_nel_cestino(nome, voci)
        if not quali:
            no.append(f"«{nome}»: nel Cestino non c'e'.")
        elif len(quali) > 1 and not any(c in nome for c in "*?"):
            return {"testo": f"NON FATTO: nel Cestino «{nome}» puo' essere {len(quali)} cose diverse:\n" + "\n".join(f"- «{v['n']}»{' (cartella)' if v['d'] else ''} — {_stava(v)}" for v in quali[:TROVATI])
                    + "\nRimetti quella che ha chiesto l'utente, col nome intero in «file»; se dalle sue parole non si capisce, chiediglielo."
                    + (f" Non ho rimesso niente, nemmeno {_elenco([n for n in nomi if n != nome], 6)}: ripeti con tutti i nomi." if len(nomi) > 1 else ""), "quanti": 0, "in": "", "file": [], "no": 0}
        prese += [v for v in quali if v not in prese]
    if not prese:
        ci_sono = f" Ci sono: {_elenco([v['n'] for v in voci])}." if voci else " E' vuoto."
        raise Errore("Niente di fatto. " + " ".join(no[:8]) + ci_sono + (" (Non ho fatto in tempo a guardarlo tutto.)" if a_meta else ""))
    posti = [(v, *_dove_torna(v, a)) for v in prese]
    if a.get("prova"):
        return _anteprima("Rimettere dal Cestino", [d for _v, d, _n in posti], altro=", ".join(f"«{v['n']}» in {bella(d.parent)}" for v, d, _n in posti[:40]) + (f" e altri {len(posti) - 40}" if len(posti) > 40 else ""))
    tornate, nuove, note = [], [], []
    for v, dove, nota_ in posti:
        try:
            _si_puo(dove)
            nate = _crea(dove.parent)
            nuove += nate
            try:
                q = cestino.rimetti(v, dove)
            except BaseException:
                _togli_vuote(nate)
                raise
            tornate.append(q)
            if q.name != dove.name:
                note.append(f"li' c'era gia' un altro «{dove.name}», e non l'ho toccato: quello ripreso si chiama «{q.name}»")
            if nota_ and nota_.strip() not in note:
                note.append(nota_.strip())
        except Errore as exc:
            no.append(str(exc))
        except (OSError, subprocess.SubprocessError) as exc:
            no.append(_spiega(exc, dove) if isinstance(exc, OSError) else f"«{v['n']}»: il Finder non risponde.")
    if not tornate:   # niente di fatto e' un no: detto «bene», finiva fra le cose riuscite
        raise Errore("Dal Cestino non e' tornato niente. " + " ".join(no[:8]))
    _segna({"che": "copia", "coppie": [("", str(q)) for q in tornate], "nuove": [str(x) for x in nuove], "detto": f"ripresi dal Cestino {_elenco([q.name for q in tornate], 3)}"})
    dove = sorted({bella(q.parent) for q in tornate})
    restano = len(voci) - len(tornate)
    return {"testo": (f"Ripres{'o' if len(tornate) == 1 else 'i ' + str(len(tornate))} dal Cestino, controllato: " + ", ".join(f"«{q.name}» in {bella(q.parent)}" for q in tornate[:12]) + (f" e altri {len(tornate) - 12}" if len(tornate) > 12 else "")
                      + "." + "".join(f" Attenzione: {n.rstrip('.')}." for n in note[:4]) + (f" Il resto del Cestino e' rimasto li' ({restano}{' o piu' + chr(39) if a_meta else ''})." if restano > 0 else "") if tornate else "Niente di fatto.")
            + (f" NON riusciti {len(no)}: " + " ".join(no[:8]) if no else ""), "quanti": len(tornate), "in": ", ".join(dove[:3]), "file": [q.name for q in tornate], "no": len(no)}


def _riprendi_i_buttati(u: dict, fatti: list) -> dict:
    """«Annulla» dopo un «cestina»: proprio quei file, dal Cestino a dov'erano. Quelli che non tornano restano da riprendere, e si riprova ripetendo «annulla»."""
    voci, a_meta = _dal_cestino(tempo=4 + 0.006 * len(u["coppie"]))
    tornati, restano, no, note, quando = [], [], [], [], float(u.get("quando") or 0)
    # Quelli buttati allora, non uno di un mese fa con lo stesso nome: se il suo l'ha gia' ripreso l'utente, tornava l'altro (25/12/2026).
    sue = {}
    for v in voci:
        if not v["t"] or float(u.get("da") or quando - 3600) - 120 <= v["t"] <= quando + 5:
            sue.setdefault(os.path.normcase(str(v["p"])) if v["p"] else (v["n"],), []).append(v)
    for coppia in u["coppie"]:
        p = Path(coppia[0])
        stesse = sue.get(os.path.normcase(str(p))) or sue.get((p.name,))
        try:
            if not stesse:
                raise FileNotFoundError(errno.ENOENT, "il Cestino e' grande, e non ho fatto in tempo a guardarlo tutto: ripeti «annulla»" if a_meta else "nel Cestino non c'e' piu'")
            v = stesse.pop(0)
            _crea(p.parent)
            tornati.append(q := cestino.rimetti(v, p))
            if q.name != p.name:
                note.append(f"«{p.name}» adesso si chiama «{q.name}»")
        except (OSError, subprocess.SubprocessError) as exc:
            restano.append(coppia)
            no.append(f"«{p.name}»: {getattr(exc, 'strerror', '') or 'il Cestino non risponde'}.")
    if restano:
        u["coppie"] = restano
    else:
        fatti.pop()
    _salva()
    if not tornati:
        raise Errore("Dal Cestino non e' tornato niente. " + " ".join(no[:8]))
    return {"testo": f"Ripresi dal Cestino e rimessi dov'erano: {_elenco([q.name for q in tornati])}." + (f" Attenzione: {'; '.join(note[:6])}, perche' il suo nome l'ha preso un altro file." if note else "")
            + (f" NON riusciti {len(no)}: " + " ".join(no[:8]) if no else ""), "quanti": len(tornati), "in": "", "file": [], "no": len(no)}


def _anche_nel_cestino(filtro: str) -> str:
    """Nelle cartelle non c'e', ma e' nel Cestino: si dice subito, con la chiamata per riprenderlo (25/12/2026: lo cercava in giro e poi diceva che era perso)."""
    if any(c in filtro for c in "*?"):
        return ""
    try:
        buone = _quelle_nel_cestino(filtro, _dal_cestino(chiedi=False, tempo=1.5)[0])[:5]
    except Exception:  # noqa: BLE001 - e' un aiuto in piu'
        return ""
    if not buone:
        return ""
    chiama = json.dumps({"azione": "ripristina", "file": [buone[0]["n"]]}, ensure_ascii=False)
    return " NEL CESTINO pero' c'e' " + ", ".join(f"«{v['n']}»" + (f" ({_stava(v)})" if _stava(v) else "") for v in buone) + f": se l'utente lo rivuole, pc_file_cambia con {chiama}."


_A_RIGHE = (".txt", ".md", ".csv", ".tsv", ".log", ".ini", ".yaml", ".yml", ".srt")   # in fondo a un .html o a un .json una riga in piu' lo rompe
_SI = ("true", "si", "sì", "1")


_PAROLINE = frozenset("il lo la i gli le l un uno una di del dello della dei degli delle d da dal dalla a al alla ai alle in nel nella su sul sulla per con e ed the of for to and a an der die das fur von und le les du des pour et el los las de para y o os as do da dos das em".split())


def _che_contano(nome: str) -> frozenset:
    """«spesa per la baita» e «spesa baita»: lo stesso nome, per chi parla (1/1/2027: la riga e' finita in un file nuovo, accanto a quello vero)."""
    return frozenset(p for p in re.findall(r"[^\W_]+", nome) if p not in _PAROLINE)


def _a_cui_aggiungere(a: dict, t: str) -> Path | None:
    """Il file di testo che c'e' gia': dove ha detto Jack, o dove sta davvero. None = non c'e' da nessuna parte, e si fa nuovo."""
    nome = [x for x in re.split(r"[\\/]+", t) if x][-1]
    try:
        return next((p for p in _quali({"file": [t], "cartella": a.get("cartella")}, cambiare=True, massimo=1) if p.is_file()), None)
    except Errore as exc:
        if "piu' posti" in str(exc) or "Ho trovato" in str(exc):
            raise
    ceppo = piatto(nome.rsplit(".", 1)[0] if _CON_TIPO.search(nome) else nome)
    sue = _che_contano(ceppo)
    altri, _t = _gira(cartelle().values(), lambda n, p: not p.is_dir() and (difflib.SequenceMatcher(None, piatto(n.rsplit(".", 1)[0]), ceppo).ratio() >= 0.85 or len(sue) >= 2 and _che_contano(piatto(n.rsplit(".", 1)[0])) == sue), tempo=2.0)
    if altri:   # «diario.txt» sul Desktop non c'e': sta nei Documenti, o e' un Word. Farne uno nuovo sarebbe un doppione
        raise Errore(f"«{t}» non c'e'. C'e' {', '.join(bella(v['p']) for v in altri[:5])}: se e' quello, ripeti con quel percorso in «file».")
    return None


def _aggiungi(p: Path, testo: str, a: dict) -> dict:
    """In fondo a un file di testo, senza toccare il resto: le lettere accentate, gli a capo e tutto quello che c'era restano byte per byte. Se Jack ha riscritto tutto il file con
    la riga nuova alla fine, si prende solo quello che mancava."""
    from . import nel_documento, pc_strumenti
    if p.suffix.lower() in nel_documento.TIPI:
        return _aggiungi_al_documento(p, testo, a)
    if p.suffix.lower() not in _A_RIGHE:
        raise Errore(f"In fondo a un file {p.suffix or 'cosi'} non si aggiungono righe: " + ("e' un foglio di calcolo, le righe nuove si mettono con pc_foglio." if p.suffix.lower() in (".xlsx", ".xlsm") else "se e' un documento aprilo col suo programma."))
    if p.stat().st_size > 50 * 1024 ** 2:
        raise Errore(f"{bella(p)} e' troppo grande ({_peso(p.stat().st_size)}): aprilo col suo programma.")
    prima = p.read_bytes()
    if prima[:2] in (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE):
        come = "utf-16-le" if prima[:2] == codecs.BOM_UTF16_LE else "utf-16-be"
        vecchio = prima[2:].decode(come, "replace")
    else:
        vecchio, come = pc_strumenti._testo_e_forma(prima, p.name)
        come = "utf-8" if come == "utf-8-sig" else come
    capo = "\r\n" if "\r\n" in vecchio else "\n" if "\n" in vecchio or not WINDOWS else "\r\n"
    nuovo = testo.replace("\r\n", "\n").replace("\r", "\n").strip("\n")
    lisce = lambda t: [" ".join(r.split()) for r in t.splitlines() if r.strip()]  # noqa: E731
    gia, tutte = lisce(vecchio), lisce(nuovo)
    if gia and tutte[:len(gia)] == gia:   # l'ha riscritto dall'inizio
        quante, righe = 0, nuovo.split("\n")
        while quante < len(gia):
            quante += bool(righe.pop(0).strip())
        nuovo = "\n".join(righe).strip("\n")
        if not nuovo.strip():
            return {"testo": f"In {bella(p)} c'e' gia' tutto questo, e non ho cambiato niente. Se manca una riga, ripeti con «testo» = solo quella.", "quanti": 0, "in": bella(p.parent), "file": [], "no": 0}
    nuovo = come_le_altre_righe(vecchio, nuovo, p.suffix)
    ultimo = (_FATTI.get(insieme.chat_adesso() or "") or [{}])[-1]
    if ultimo.get("aggiunto") == [str(p), nuovo] and time.time() - (ultimo.get("quando") or 0) < 900 and lisce(vecchio)[-len(lisce(nuovo)):] == lisce(nuovo):
        return {"testo": f"E' gia' in fondo a {bella(p)}: l'hai aggiunto un momento fa, e non lo ripeto.", "quanti": 0, "in": bella(p.parent), "file": [], "no": 0}
    if str(a.get("cerca") or "").strip() or str(a.get("in_cima")).lower() in _SI:
        return _in_mezzo(p, prima, vecchio, come, nuovo, a)
    if a.get("prova"):
        return _anteprima("Aggiungere", [p], altro=f"in fondo a «{p.name}» in {bella(p.parent)}: «{nuovo[:400]}»")
    finisce = vecchio.endswith(("\n", "\r"))
    coda = ("" if finisce or not vecchio else capo) + nuovo.replace("\n", capo) + (capo if finisce or not vecchio else "")
    try:
        dopo = prima + coda.encode(come, "jack-senza-accento")
    except UnicodeEncodeError:   # un file vecchio, e una lettera che il suo alfabeto non ha: diventa UTF-8, con le stesse parole
        dopo = (vecchio + coda).encode("utf-8")
    stesso_alfabeto = dopo.startswith(prima)
    try:
        if stesso_alfabeto:
            with open(p, "ab") as f:
                f.write(dopo[len(prima):])
        else:
            mani_file.riscrivi(p, dopo, era=prima)   # tutto il file da rifare: quello di prima resta intero finche' l'altro non e' pronto
    except OSError as exc:
        raise Errore(_spiega(exc, p) + (" Non ho scritto niente." if _come_prima(p, prima) else f" ATTENZIONE: in fondo a {bella(p)} e' rimasto un pezzo di quello che stavo aggiungendo, e non si "
                                        "lascia togliere: dillo all'utente, e che il resto e' com'era.")) from exc
    if p.read_bytes() != dopo:
        raise Errore(f"Ho scritto in {bella(p)}, ma rileggendolo non torna: aprilo e guarda com'e'.")
    _segna({"che": "aggiunta", "coppie": [], "nuove": [], "detto": f"aggiunto in fondo a {bella(p)}", "aggiunto": [str(p), nuovo], "coda": base64.b64encode(coda.encode(come if stesso_alfabeto else "utf-8", "jack-senza-accento")).decode(),
            **({} if stesso_alfabeto else {"vecchio": prima, "dopo": hashlib.sha256(dopo).hexdigest()})})
    fine = [r for r in (vecchio + coda).splitlines() if r.strip()][-3:]
    quante = len(lisce(nuovo))
    return {"testo": f"Aggiunt{'a 1 riga' if quante == 1 else f'e {quante} righe'} in fondo a {bella(p)}, controllato: il resto e' rimasto com'era. Adesso finisce cosi':\n" + "\n".join(r[:200] for r in fine),
            "quanti": 1, "in": bella(p.parent), "file": [p.name], "no": 0}


_PUNTO_ELENCO = re.compile(r"[ \t]*(?:(?P<segno>[-*•–·])[ \t]+|(?P<n>\d{1,3})(?P<dopo>[.)])[ \t]+)(?=\S)")
_NON_E_UNA_VOCE = re.compile(r"\s*(?:total|somma\b|nota\b|note\b|n\.?b\b|p\.?s\b|firm|aggiornat|saluti|grazie)|.*:\s*\Z", re.I)


def come_le_altre_righe(vecchio: str, nuovo: str, tipo: str) -> str:
    """«Aggiungi le pile alla lista»: una riga come quelle che ci sono. Senza trattino se non ce l'hanno, col trattino o col numero dopo se ce l'hanno (1/1/2027). Nel dubbio resta com'e'."""
    if tipo.lower() not in (".txt", ".md", "") or not nuovo.strip() or len(nuovo) > 4000:
        return nuovo
    blocco = []
    for r in reversed(vecchio.replace("\r\n", "\n").rstrip().split("\n")[-60:]):
        if not r.strip():
            break
        blocco.append(r)
    blocco.reverse()
    blocco = blocco[1:] if len(blocco) > 2 and blocco[0].rstrip().endswith(":") else blocco   # «Da comprare:»
    righe = nuovo.split("\n")
    if len(blocco) < 2 or any(not r.strip() for r in righe) or max(map(len, blocco)) > 90:
        return nuovo
    loro, sue = [_PUNTO_ELENCO.match(r) for r in blocco], [_PUNTO_ELENCO.match(r) for r in righe]
    if not any(loro):
        return "\n".join(r[m.end():] for r, m in zip(righe, sue)) if tipo.lower() != ".md" and all(m and m["segno"] for m in sue) else nuovo
    if not all(loro) or any(map(_NON_E_UNA_VOCE.match, righe)) or max(map(len, righe)) > 90:
        return nuovo
    if len(segni := {m["segno"] for m in loro}) != 1:
        return nuovo
    testi = [r[m.end():] if m else r.strip() for r, m in zip(righe, sue)]
    if segni != {None}:
        return "\n".join(loro[-1][0] + t for t in testi)
    numeri = [int(m["n"]) for m in loro]
    if numeri != list(range(numeri[0], numeri[0] + len(numeri))) or any(m and m["n"] is None for m in sue):
        return nuovo
    fine = loro[-1]
    return "\n".join(f"{numeri[-1] + i}{fine['dopo']} {t}" for i, t in enumerate(testi, 1))


def _posto_detto(a: dict) -> str:
    return "in cima a" if str(a.get("in_cima")).lower() in _SI else f"dopo «{str(a['cerca']).strip()[:60]}» in" if str(a.get("cerca") or "").strip() else "in fondo a"


def _rimetti_al_suo_posto(p: Path, prima: bytes, dopo: bytes, detto: str, nuovo: str) -> None:
    """Il documento con dentro la riga nuova prende il posto di quello di prima, che resta da parte per «annulla»."""
    tenuto = _metti_da_parte(prima)
    try:
        mani_file.riscrivi(p, dopo, era=prima)
        if p.read_bytes() != dopo:
            raise OSError(errno.EIO, "rileggendolo non torna")
    except OSError as exc:
        raise Errore(_spiega(exc, p) + " Quel file e' rimasto com'era.") from exc
    _segna({"che": "parole", "coppie": [], "nuove": [], "detto": detto, "cambiati": [[str(p), tenuto, hashlib.sha256(dopo).hexdigest()]], **({"aggiunto": [str(p), nuovo]} if nuovo else {})})


def _in_mezzo(p: Path, prima: bytes, vecchio: str, come: str, nuovo: str, a: dict) -> dict:
    """Una riga dopo quella detta, o in cima, in un file di testo."""
    from . import cambia_parole, nel_documento
    try:
        dove, che, vicino = nel_documento.in_un_testo(vecchio, nuovo, str(a.get("cerca") or ""), str(a.get("in_cima")).lower() in _SI)
    except cambia_parole.Errore as exc:
        raise Errore(_perche(exc, p, str(a.get("cerca") or ""))) from exc
    if a.get("prova"):
        return _anteprima("Aggiungere", [p], altro=f"{_posto_detto(a)} «{p.name}» in {bella(p.parent)}: «{nuovo[:400]}»")
    testo, segno = vecchio[:dove] + che + vecchio[dove:], prima[:3] if prima.startswith(codecs.BOM_UTF8) else prima[:2] if prima[:2] in (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE) else b""
    try:
        dopo = segno + testo.lstrip("\ufeff").encode(come, "jack-senza-accento")   # c'e' in pc_strumenti
    except UnicodeEncodeError:
        dopo = testo.encode("utf-8")
    _rimetti_al_suo_posto(p, prima, dopo, f"aggiunto {_posto_detto(a)} {bella(p)}", nuovo)
    righe = che.strip("\r\n").splitlines()
    return {"testo": f"Aggiunt{'a 1 riga' if len(righe) == 1 else f'e {len(righe)} righe'} {_posto_detto(a)} {bella(p)}, controllato: il resto e' rimasto com'era. Adesso li' dice:\n" + "\n".join(r[:200] for r in (
        [*righe[:6], vicino] if str(a.get("in_cima")).lower() in _SI else [vicino, *righe[:6]])), "quanti": 1, "in": bella(p.parent), "file": [p.name], "no": 0}


def _perche(exc: Exception, p: Path, cerca: str) -> str:
    """Il motivo detto da cambia_parole o da nel_documento, con quello che serve per rifare la chiamata."""
    perche, _capo, vicine = str(exc).partition("\n")
    if perche == "NON C'E'":
        return f"In {bella(p)} non c'e' scritto «{cerca[:80]}»" + (f". Le righe che gli somigliano:\n{vicine}\nSe e' una di queste, ripeti con «cerca» scritto uguale a com'e' li'." if vicine else ".")
    return f"«{p.name}»: {perche}."


def _aggiungi_al_documento(p: Path, testo: str, a: dict) -> dict:
    """Righe nuove dentro a un Word o a un testo di LibreOffice, con l'aspetto di quelle accanto (nel_documento.py)."""
    from . import cambia_parole, nel_documento
    prima = p.read_bytes()
    try:
        gia, tutte = nel_documento.righe(prima, p.name), [" ".join(r.split()) for r in testo.splitlines() if r.strip()]
        if len(gia) > 1 and tutte[:len(gia)] == gia:   # l'ha riscritto dall'inizio: conta solo quello che manca
            resta, k = testo.replace("\r\n", "\n").split("\n"), 0
            while k < len(gia):
                k += bool(resta.pop(0).strip())
            testo = "\n".join(resta)
            if not testo.strip():
                return {"testo": f"In {bella(p)} c'e' gia' tutto questo, e non ho cambiato niente. Se manca una riga, ripeti con «testo» = solo quella.", "quanti": 0, "in": bella(p.parent), "file": [], "no": 0}
        ultimo = (_FATTI.get(insieme.chat_adesso() or "") or [{}])[-1]
        if ultimo.get("aggiunto") == [str(p), testo] and time.time() - (ultimo.get("quando") or 0) < 900 and all(" ".join(t.split()) in gia for t in testo.splitlines() if t.strip()):
            return {"testo": f"E' gia' in {bella(p)}: l'hai aggiunto un momento fa, e non lo ripeto.", "quanti": 0, "in": bella(p.parent), "file": [], "no": 0}
        dopo, detto = nel_documento.aggiungi(prima, p.name, testo, str(a.get("cerca") or ""), str(a.get("in_cima")).lower() in _SI)
    except cambia_parole.Errore as exc:
        raise Errore(_perche(exc, p, str(a.get("cerca") or ""))) from exc
    if a.get("prova"):
        return _anteprima("Aggiungere", [p], altro=f"{_posto_detto(a)} «{p.name}» in {bella(p.parent)}: «{' / '.join(detto['aggiunte'])[:400]}»")
    _rimetti_al_suo_posto(p, prima, dopo, f"aggiunto {_posto_detto(a)} {bella(p)}", testo)
    che = "riga della tabella" if detto["tabella"] else "riga"
    n = len(detto["aggiunte"])
    return {"testo": f"Aggiunt{'a 1 ' + che if n == 1 else f'e {n} righe' + (' della tabella' if detto['tabella'] else '')} {_posto_detto(a)} {bella(p)}, controllato: ha l'aspetto di quelle accanto, e il resto e' rimasto com'era. Adesso li' dice:\n"
            + "\n".join(r[:200] for r in ([*detto["aggiunte"][:6], detto["vicino"]] if str(a.get("in_cima")).lower() in _SI else [detto["vicino"], *detto["aggiunte"][:6]]))
            + (f"\nIl totale in fondo e' passato da {detto['totale'][1]} a {detto['totale'][2]}." if detto["totale"] else "")
            + (f"\nATTENZIONE: sotto c'e' una riga coi totali scritta a mano («{detto['riga_totale'][:120]}») che non si rifa' da sola: se va cambiata usa «cambia_testo», se no dillo all'utente." if detto["a_mano"] else ""),
            "quanti": 1, "in": bella(p.parent), "file": [p.name], "no": 0}


def _come_prima(p: Path, prima: bytes) -> bool:
    """La scrittura si e' fermata a meta' (disco pieno): il pezzo rimasto in fondo si toglie. False = non ci si riesce."""
    try:
        adesso = p.read_bytes()
        if len(adesso) > len(prima) and adesso.startswith(prima):
            with open(p, "r+b") as f:
                f.truncate(len(prima))
            adesso = p.read_bytes()
        return adesso == prima
    except OSError:
        return False


_COME_COMINCIA = {**dict.fromkeys((".docx", ".xlsx", ".pptx", ".docm", ".xlsm", ".odt", ".ods", ".odp"), b"PK\x03\x04"), ".pdf": b"%PDF"}


def _documento_fatto(a: dict) -> bytes:
    """Un Word, un Excel, una presentazione o un PDF che il server ha gia' composto («dati»): qui gli si trova solo il posto. b"" = e' un testo."""
    if not a.get("dati"):
        return b""
    try:
        dati = base64.b64decode(str(a["dati"]), validate=True)
    except ValueError as exc:
        raise Errore("Il documento non e' arrivato intero: riprova.") from exc
    return _con_le_sue_foto(dati, _uno({"file": [str(a["completa_da"])]})) if a.get("completa_da") and not a.get("prova") else dati


def _con_le_sue_foto(dati: bytes, originale: Path) -> bytes:
    """Un documento tradotto che pesava troppo per il filo: di la' sono andate solo le parole (_alleggerito), e le foto si riprendono dall'originale, che e' qui."""
    fuori = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(dati)) as nuovo, zipfile.ZipFile(originale) as prima, zipfile.ZipFile(fuori, "w") as w:
        nuovi = set(nuovo.namelist())
        for v in prima.infolist():
            w.writestr(v, nuovo.read(v.filename) if v.filename in nuovi else prima.read(v), compress_type=v.compress_type)
    return fuori.getvalue()


def scrivi(a: dict) -> dict:
    """Un file nuovo, dove vuole l'utente: un testo, o un documento gia' fatto. Se c'e' gia' non si tocca: quello nuovo si chiama «nome (2)», o il vecchio va nel cestino se l'utente
    vuole sostituirlo."""
    detto = [a["file"]] if isinstance(a.get("file"), str) else list(a.get("file") or [])
    if len(detto) != 1 or not str(detto[0]).strip():
        raise Errore("Di' il nome del file da scrivere, es. «Desktop/spesa.txt».")
    t, testo, fatto = str(detto[0]).strip().strip("\"'«»"), str(a.get("testo") or ""), _documento_fatto(a)
    if not testo.strip() and not fatto:
        raise Errore("Manca il testo da scrivere.")
    dentro = any(str(a.get(k)).lower() in _SI for k in ("in_fondo", "in_cima")) or bool(str(a.get("cerca") or "").strip())
    if not fatto and dentro and (li := _a_cui_aggiungere(a, t)):
        return _aggiungi(li, testo, a)
    p = _percorso(t)
    if p is None:
        p = cartella(a.get("cartella") or "Desktop") / t
    p = p.with_name(_nome_buono(p.name))
    if not re.search(r"\.[A-Za-z0-9]{1,5}$", p.name):
        p = p.with_name(p.name + ".txt")
    if fatto and not (p.suffix.lower() in _COME_COMINCIA and fatto.startswith(_COME_COMINCIA[p.suffix.lower()])):
        raise Errore(f"Quello che e' arrivato non e' un file {p.suffix}: non ho scritto niente.")
    if not fatto and p.suffix.lower() not in _TESTI:
        raise Errore(f"Un file {p.suffix} non e' un file di testo: per un Word, Excel o PDF nuovo usa lo strumento dei documenti (crea_file); per aggiungere righe a un Word che c'e' gia' metti «in_fondo».")
    _si_puo(p)
    if not p.parent.is_dir() and not p.parent.parent.is_dir():
        raise Errore(f"{bella(p.parent)} non c'e'.")
    c_era, sostituisci = p.exists(), str(a.get("sostituisci")).lower() in _SI
    if sostituisci and not c_era and (li := _seguito(p)) is not None and li.is_file():   # al posto di un file che intanto Jack ha messo altrove: e' quello, non un altro nel posto vecchio
        p, c_era = _si_puo(li), True
    if a.get("prova"):
        return _anteprima("Scrivere", [p], altro=f"«{p.name}» in {bella(p.parent)}" + (" al posto di quello che c'e' (va nel cestino)" if c_era and sostituisci else ""))
    nuove, vecchio = _crea(p.parent), b""
    dati = fatto or testo.replace("\r\n", "\n").replace("\n", "\r\n" if WINDOWS or p.suffix.lower() in (".ics", ".vcf") else "\n").encode("utf-8-sig" if WINDOWS and p.suffix.lower() == ".csv" else "utf-8", "replace")
    provvisorio, tolto = mani_file.provvisorio(p), False
    try:
        provvisorio.write_bytes(dati)   # prima quello nuovo, intero: se il disco e' pieno quello che c'era non e' ancora stato toccato
        if c_era and sostituisci:
            vecchio = p.read_bytes() if p.stat().st_size <= 5 * 1024 ** 2 else b""   # per «annulla»: dal cestino non lo si riprende da qui
            try:
                _nel_cestino(p)
                tolto = True
            except (OSError, subprocess.TimeoutExpired) as exc:
                raise Errore(f"Quello che c'era non si lascia togliere: «{p.name}» forse e' aperto. Non ho scritto niente.") from exc
        q = mani_file.sposta(provvisorio, p)[0]
    except OSError as exc:
        raise Errore(_spiega(exc, p) + (" Quello di prima e' nel Cestino: si riprende da li' con «Ripristina»." if tolto else " Non ho scritto niente.")) from exc
    finally:
        with contextlib.suppress(OSError):
            provvisorio.unlink(missing_ok=True)
        if not p.exists():
            _togli_vuote(nuove)
    _segna({"che": "copia", "coppie": [("", str(q))], "nuove": [str(x) for x in nuove], "detto": f"scritto {bella(q)}", **({"vecchio": vecchio, "sostituito": str(p)} if c_era and sostituisci else {})})
    return {"testo": f"Scritto {bella(q)} ({_peso(len(fatto)) if fatto else f'{len(testo)} caratteri'}), controllato." + (f" «{p.name}» c'era gia' e non l'ho toccato: il nuovo si chiama «{q.name}»." if q != p else " Quello di prima e' nel cestino." if c_era else ""),
            "quanti": 1, "in": bella(q.parent), "file": [q.name], "no": 0, "dove": str(q)}


def _metti_da_parte(dati: bytes) -> str:
    """Com'era un file prima che Jack ci cambiasse dentro qualcosa: una settimana, nella cartella dei dati di Jack, cosi' «rimettilo com'era» vale anche dopo un riavvio."""
    from . import pc_strumenti
    d = pc_strumenti.cartella_dati() / "com_era"
    d.mkdir(parents=True, exist_ok=True)
    vecchi, spazio = sorted(d.glob("*.prima"), key=lambda p: -p.stat().st_mtime), 0
    for p in vecchi:
        spazio, ore = spazio + p.stat().st_size, (time.time() - p.stat().st_mtime) / 3600
        if ore > _RESTA / 3600 or ore > 1 and spazio > 300 * 1024 ** 2:   # quelle di adesso no: con tanti file grandi si buttavano le prime dello stesso lavoro, e «annulla» non le trovava piu'
            with contextlib.suppress(OSError):
                p.unlink()
    nome = secrets.token_hex(12) + ".prima"
    (d / nome).write_bytes(dati)
    return nome


def _cose_diverse(cerca: str, righe: list[str]) -> str:
    """Un numero corto da solo, che in quelle righe conta cose diverse («6 euro», «6 anni», «mazza: 6»). Torna un esempio con le parole accanto. "" = e' sempre la stessa cosa, o non e' un numero corto."""
    if not re.fullmatch(r"\d{1,2}", cerca):
        return ""
    accanto, esempi = set(), []
    pulita = lambda t: re.sub(r"&nbsp;|\u00a0", " ", re.sub(r"(?i)&euro;|\beuro\b", "€", t))  # noqa: E731
    for r in righe:
        r = str(r)
        for m in itertools.islice(re.finditer(rf"(?<![\w.,/:]){cerca}(?![\w]|[.,/:]\d)", r), 2000):
            dopo, prima = re.match(r"\s*([^\W\d_]{2,}|€|%)", pulita(r[m.end():m.end() + 40])), re.search(r"([^\W\d_]{2,}|€)[\s:=\"'>«(]*$", pulita(r[max(0, m.start() - 40):m.start()]))
            accanto.add("€" if (dopo and dopo[1] == "€") or (prima and prima[1] == "€") else (dopo or prima)[1].lower() if dopo or prima else "")
            if len(esempi) < 1:   # com'e' scritto nel file, parola per parola: copiato in «cerca» si deve trovare
                esempi.append((re.search(r"(?:[^\s<>]+[ \u00a0]){0,3}[^\s<>]*$", r[max(0, m.start() - 30):m.start()])[0] + m[0] + re.match(r"[^\s<>]{0,20}(?:[ \u00a0][^\s<>]{1,20})?", r[m.end():])[0]).strip())
    return esempi[0] if len(accanto) > 1 else ""


def _chi_resta_accanto(prima: bytes, nome: str, tolta: str) -> str:
    """Tolta «Baby sitter, famiglia privata», il suo periodo e la sua descrizione erano rimasti li' da soli, e la risposta diceva «tolta» (1/1/2027). Le due righe attaccate si fanno vedere."""
    from . import nel_documento
    if "\n" in tolta or " | " in tolta or " (e quello che le stava sotto" in tolta or not nome.lower().endswith((".docx", ".odt", ".txt", ".md")):
        return ""
    try:
        vicine = nel_documento.chi_resta_accanto(prima, nome, tolta)
    except (cambia_parole.Errore, UnicodeDecodeError, ValueError):
        return ""
    return ("\n  ATTENZIONE: attaccat" + ("a a quella riga c'e' ancora: " if len(vicine) == 1 else "e a quella riga ci sono ancora: ") + " e ".join(f"«{r[:120]}»" for r in vicine)
            + ". Se parlavano della stessa cosa, togli anche quelle: «cerca» = tutte le righe insieme, una sotto l'altra, e «togli»: true.") if vicine else ""


def _nei_programmi(quali: list[Path], cerca: str) -> list[str]:
    """Dove sta anche in un programma della cartella: li' non si tocca da soli, ma si dice."""
    fuori = []
    for p in quali[:60]:
        try:
            righe = [(n, " ".join(r.split())[:120]) for n, r in enumerate(cambia_parole.righe_di(p.read_bytes(), p.name), 1) if cerca.casefold() in r.casefold()] if p.stat().st_size < 3_000_000 else []
        except OSError:
            continue
        if righe:
            fuori.append(f"«{p.name}» e' un pezzo di programma, e l'ho lasciato com'era: c'e' alla riga {'; alla riga '.join(f'{n}: {r}' for n, r in righe[:3])}. Se va cambiato anche li', ripeti con «file»: [\"{p.name}\"] e in «cerca» le parole che ha accanto.")
    return fuori


def cambia_testo(a: dict) -> dict:
    """Una parola, un importo o una frase diversa dentro a uno o piu' file che ci sono gia': il resto non si tocca (vedi cambia_parole)."""
    from . import nel_documento
    cerca, nuovo = str(a.get("cerca") or "").strip(), str(a.get("testo") or "").strip("\r\n")
    if not cerca:
        raise Errore("Manca «cerca»: le parole da cambiare, com'e' scritto adesso nel file." + (" Se in «testo» c'e' il file intero, riscritto: azione «scrivi», con «sostituisci»: true." if nuovo.count("\n") > 1 or len(nuovo) > 200 else ""))
    if not nuovo.strip() and str(a.get("togli")).lower() not in _SI:
        raise Errore("Manca «testo»: che cosa ci va al posto di quelle parole. Se invece vanno tolte e basta: «togli»: true. Se la riga va spostata sotto a un altro titolo: azione «sposta_righe», "
                     f"«righe»: [{{\"riga\": \"{cerca[:60]}\", \"sotto\": \"il titolo del gruppo dove va\"}}].")
    quali = [p for p in _quali(a, cambiare=True, massimo=200) if p.is_file()]
    detti = {re.split(r"[\\/]", str(f).strip())[-1].lower() for f in ([a["file"]] if isinstance(a.get("file"), str) else a.get("file") or [])}
    saltati = [p for p in quali if p.suffix.lower() not in cambia_parole.TIPI] if len(quali) > 1 else []
    quali = [p for p in quali if p not in saltati]
    programmi_li = [p for p in quali if p.suffix.lower() in cambia_parole.PROGRAMMI and not any(fnmatch.fnmatch(p.name.lower(), d) for d in detti)] if len(quali) > 1 else []
    quali = [p for p in quali if p not in programmi_li]
    if not quali:
        raise Errore("Li' non c'e' un file dove cambiare delle parole." + "".join(f" {x}" for x in _nei_programmi(programmi_li, cerca)[:6]))
    if sum(p.stat().st_size for p in quali) > 400 * 1024 ** 2:
        raise Errore("Sono troppo grandi per farli tutti insieme: fallo in piu' volte, pochi file alla volta.")
    che = f"«{cerca[:80]}»" + (f" → «{nuovo[:80]}»" if nuovo.strip() else " (tolto)")
    pronti, gia, no = [], [], [*_nei_programmi(programmi_li, cerca), *(f"«{p.name}» e' rimasto com'era: dentro a un file {p.suffix.lower() or 'cosi'} da qui non si cambiano parole." for p in saltati if p.name.lower() in detti)]   # detto per nome, e saltato senza dirlo (31/12/2026)
    for p in quali:
        try:
            prima = p.read_bytes()
            if not nuovo.strip() and (tolta := righe_intere.togli(prima, p.name, cerca) or cambia_parole.senza_la_riga(prima, p.name, cerca)):   # una riga intera se ne va tutta: non resta il buco, ne' il trattino da solo
                pronti.append((p, prima, tolta[0], 1, [(tolta[1], f"(via tutto questo: «{tolta[1].strip(chr(0xfeff) + ' ')[:400]}»)" + (_chi_resta_accanto(prima, p.name, tolta[1]) if len(quali) == 1 else ""))]))   # quello che se n'e' andato con lei l'utente lo deve sapere
                continue
            if insieme_ := nel_documento.piu_righe(prima, p.name, cerca, nuovo):   # un blocco intero, ogni riga col suo aspetto
                pronti.append((p, prima, insieme_[0], 1, [(cerca.replace("\n", " / "), insieme_[1].replace("\n", "\n  ") if nuovo.strip() else f"(via tutte quelle righe; adesso li' c'e': {insieme_[1].replace(chr(10), ' / ')})")]))
                continue
            pronti.append((p, prima, *cambia_parole.cambia(prima, p.name, cerca, nuovo, len(quali) > 1)))
        except OSError as exc:
            no.append(_spiega(exc, p))
        except cambia_parole.GiaCosi:
            gia.append(p)
        except cambia_parole.Errore as exc:
            perche, _capo, vicine = str(exc).partition("\n")
            if perche == "NON C'E'":
                no.append(f"in {bella(p)} non c'e' scritto «{cerca[:80]}»" + (f". Le righe che gli somigliano:\n{vicine}\nSe e' una di queste, ripeti con «cerca» scritto uguale a com'e' li'." if vicine and len(quali) == 1 else "."))
            elif perche == "SOLO IL NOME":
                no.append(f"in {bella(p)} «{cerca[:80]}» e' il nome del dato, non il dato: li' c'e' scritto «{vicine}». Ripeti con «cerca» = solo la parte da cambiare, com'e' scritta li'.")
            else:
                no.append(f"«{p.name}» {perche}.")
        except Exception as exc:  # noqa: BLE001 - un file fatto male non deve fermare gli altri
            no.append(f"«{p.name}» non si lascia leggere ({type(exc).__name__}): aprilo col suo programma.")
    if gia and not pronti:
        return {"testo": f"In {', '.join(bella(p) for p in gia[:6])} c'e' gia' scritto «{nuovo[:80]}»: non c'era altro da cambiare." + (f" Negli altri: {' '.join(no[:6])}" if no else ""),
                "quanti": 0, "gia": True, "in": bella(gia[0].parent), "file": [], "no": len(no)}
    if not pronti:
        raise Errore((no[0][:1].upper() + no[0][1:]) if len(no) == 1 else f"In nessuno di quei {len(quali)} file: " + " ".join(no[:6]))
    punti = sum(x[3] for x in pronti)
    righe = [(p, prima, dopo) for p, _b, _d, _n, rr in pronti for prima, dopo in rr]
    if punti > 1 and nuovo.strip() and re.fullmatch(r"\d{1,2}", cerca) and (diverse := _cose_diverse(cerca, [r for p, b, *_x in pronti for r in cambia_parole.righe_di(b, p.name) if cerca in r])):   # «6» → «7», e i «bambini sotto i 6 anni» diventavano 7 (31/12/2026)
        raise Errore(f"«{cerca}» da solo sta in {punti} punti che dicono cose diverse, e non ho cambiato niente:\n" + "\n".join(f"- {bella(p)}: {prima}" for p, prima, _d in righe[:12])
                     + f"\nCambia solo quelli giusti, uno per volta: in «cerca» metti il numero con le parole che ha accanto li' (per esempio «{diverse[:60]}»), e in «testo» le stesse parole col numero nuovo.")
    sue, altre = dappertutto.di_altro(cerca, [prima for _p, prima, _d in righe], a.get("frase_sua") or a.get("parole_sue"), [x[0].stem for x in pronti]) if punti > 1 and nuovo.strip() else ([], [])
    if altre:   # «6,00 euro» → «7,00 euro» per il ridotto, ed era aumentata anche la mazza rotta (31/12/2026)
        detta = lambda i: f"\n- {bella(righe[i][0])}: {righe[i][1]}"  # noqa: E731
        raise Errore(f"«{cerca}» sta in righe che parlano di cose diverse, e non ho cambiato niente. Queste parlano di quello che ha chiesto l'utente:" + "".join(map(detta, sue[:12])) + "\nQueste no:" + "".join(map(detta, altre[:12]))
                     + "\nCambia solo quelle giuste, una per volta: in «cerca» metti la riga com'e' scritta li', con le parole che ha accanto, e in «testo» la stessa col valore nuovo.")
    if a.get("prova"):
        return _anteprima("Cambiare", [x[0] for x in pronti], altro=f"{', '.join(bella(x[0]) for x in pronti[:6])}: {che}, in {_quanti(punti, 'punto', 'punti')}.\n"
                          + "\n".join(f"- com'e': {prima}\n- come sara': {dopo}" for _p, prima, dopo in righe[:5]))
    fatti = []
    for p, prima, dopo, n, _rr in pronti:
        try:
            tenuto = _metti_da_parte(prima)
            mani_file.riscrivi(p, dopo, era=prima)
            if p.read_bytes() != dopo:
                raise OSError(errno.EIO, "rileggendolo non torna")
            fatti.append((p, tenuto, hashlib.sha256(dopo).hexdigest(), n))
        except OSError as exc:
            no.append(_spiega(exc, p) + " Quel file e' rimasto com'era.")
    if not fatti:
        raise Errore(" ".join(no[:4]))
    _segna({"che": "parole", "coppie": [], "nuove": [], "detto": f"cambiato {che} in {', '.join(bella(x[0]) for x in fatti[:4])}", "cambiati": [[str(p), t, h] for p, t, h, _n in fatti]})
    buoni = {x[0]: x[3] for x in fatti}
    adesso = "\n".join(f"- {str(dopo).replace(chr(0xfeff), '')}" for p, _prima, dopo in righe if p in buoni)
    quanti = sum(buoni.values())
    altre = list(dict.fromkeys(x for p, _b, dopo, _n, _rr in pronti if p in buoni for x in cambia_parole.rimaste(dopo, p.name, cerca, nuovo)))[:5]
    return {"testo": f"Cambiato {che} in {', '.join(bella(x[0]) for x in fatti[:8])}, controllato: {_quanti(quanti, 'punto', 'punti')}{', tutti quelli che c’erano' if quanti > 1 and not altre else ''}, e il resto e' rimasto com'era. "
            f"Adesso dice:\n{adesso}" + (f"\nC'e' ancora {', '.join(f'«{x[:60]}»' for x in altre)}, scritto in un altro modo, e non l'ho toccato: se va cambiato anche quello, ripeti con «cerca» scritto cosi'; se no dillo all'utente." if altre else "")
            + (f"\nGia' cosi': {', '.join(bella(p) for p in gia[:6])}." if gia else "")
            + (f"\nNON cambiati {len(no)}: " + " ".join(no[:6]) if no else "") + _ancora_li(a, fatti[0][0].parent, cerca, nuovo, [d for p, _p, d in righe if p in buoni]), "quanti": len(fatti), "in": bella(fatti[0][0].parent), "file": [x[0].name for x in fatti], "no": len(no)}


def _ancora_li(a: dict, dove: Path, cerca: str, nuovo: str, righe: list[str]) -> str:
    """«Dappertutto»: quello di prima c'e' ancora, in un altro file della stessa cartella? (dappertutto.py)"""
    if str(a.get("dappertutto")).lower() not in _SI or not dappertutto.che_cosa(cerca, nuovo):
        return ""
    fine, file, peso = time.monotonic() + 3, [], 0
    sole = dove in {Path(v) for v in _VERE.values()} or dove == Path.home()   # il Desktop e i Documenti: solo quelli li', non tutto quello che c'e' sotto
    for cartella, sotto, nomi in os.walk(dove):
        sotto[:] = [] if sole or len(Path(cartella).relative_to(dove).parts) >= 3 else sorted(s for s in sotto if not s.startswith((".", "__", "node_modules")))
        for n in sorted(nomi):
            p = Path(cartella) / n
            if p.suffix.lower() not in cambia_parole.TIPI or n.startswith((".", "~$")):
                continue
            try:
                grande = p.stat().st_size
                if grande > 5_000_000 or len(file) >= 200 or (peso := peso + grande) > 30_000_000 or time.monotonic() > fine:
                    continue
                file.append((p.relative_to(dove).as_posix(), cambia_parole.righe_di(p.read_bytes(), n)))
            except OSError:
                continue
    return dappertutto.nota(dappertutto.restano(file, cerca, nuovo, righe, a.get("parole_sue") or ""))


def sposta_righe(a: dict) -> dict:
    """Righe intere che cambiano posto dentro a un file: sotto a un altro titolo, accanto a un'altra, scambiate, in ordine alfabetico (righe_intere.py)."""
    quali = [p for p in _quali(a, cambiare=True, massimo=20) if p.is_file()]
    if len(quali) != 1:
        raise Errore("Di' in quale file: uno solo, in «file»." if not quali else f"Le righe si spostano in un file alla volta, e qui sono {len(quali)}: metti in «file» quello giusto.")
    p, mosse = quali[0], a.get("righe") or []
    if not mosse and str(a.get("cerca") or "").strip():
        mosse = [{"riga": a["cerca"], "sotto": a.get("sotto") or a.get("in")}]
    ordina = str(a.get("ordina") or "").strip()
    prima = p.read_bytes()
    try:
        dopo, cose, adesso = righe_intere.sposta(prima, p.name, mosse, ordina, str(a.get("sotto") or a.get("in") or "") if ordina else "")
    except cambia_parole.GiaCosi as exc:
        return {"testo": f"In {bella(p)} {exc}: non c'era altro da spostare.", "quanti": 0, "gia": True, "in": bella(p.parent), "file": [], "no": 0}
    except cambia_parole.Errore as exc:
        perche, _capo, vicine = str(exc).partition("\n")
        raise Errore(f"In {bella(p)} non trovo quella riga. " + (f"Le piu' vicine:\n{vicine}\nRipeti con le parole scritte uguali a li'." if vicine else "") if perche == "NON C'E'" else f"«{p.name}»: {perche}.") from exc
    except UnicodeEncodeError as exc:
        raise Errore(f"«{p.name}» e' scritto in un alfabeto vecchio: aprilo col suo programma.") from exc
    if a.get("prova"):
        return _anteprima("Spostare", [p], altro=f"dentro a «{p.name}» in {bella(p.parent)}: " + "; ".join(cose[:12]))
    tenuto = _metti_da_parte(prima)
    try:
        mani_file.riscrivi(p, dopo, era=prima)
        if p.read_bytes() != dopo:
            raise OSError(errno.EIO, "rileggendolo non torna")
    except OSError as exc:
        raise Errore(_spiega(exc, p) + " Quel file e' rimasto com'era.") from exc
    _segna({"che": "parole", "coppie": [], "nuove": [], "detto": f"spostate righe in {bella(p)}: {'; '.join(cose[:4])}", "cambiati": [[str(p), tenuto, hashlib.sha256(dopo).hexdigest()]]})
    return {"testo": f"Fatto in {bella(p)}, controllato: " + "; ".join(cose[:40]) + f". Il resto e' rimasto com'era. Adesso li' c'e':\n{adesso}", "quanti": 1, "in": bella(p.parent), "file": [p.name], "no": 0}


def _rimetti_parole(u: dict) -> dict:
    """I file dove ha cambiato delle parole tornano com'erano, byte per byte; quello che intanto ha cambiato l'utente resta com'e'. «restano»: quelli da riprovare, uno era aperto altrove."""
    from . import pc_strumenti
    tornati, no, restano = [], [], []
    for dove, tenuto, com_e in u.get("cambiati") or []:
        p, copia = Path(dove), pc_strumenti.cartella_dati() / "com_era" / tenuto
        try:
            adesso = p.read_bytes()
            if hashlib.sha256(adesso).hexdigest() != com_e:
                no.append(f"«{p.name}» dopo e' cambiato ancora, e non lo tocco.")
                continue
            mani_file.riscrivi(p, copia.read_bytes(), era=adesso)
            tornati.append(p)
        except OSError as exc:
            no.append(_spiega(exc, p))
            if copia.is_file() and p.is_file():
                restano.append([dove, tenuto, com_e])
    if not tornati:
        raise Errore("Non e' tornato com'era: " + " ".join(no[:6]))
    return {"testo": f"Tornato com'era: {', '.join(bella(p) for p in tornati[:8])}." + (f" NON riusciti {len(no)}: " + " ".join(no[:6]) if no else "") + (" Quando e' a posto ripeti «annulla»: riprovo con quelli." if restano else ""),
            "quanti": len(tornati), "in": bella(tornati[0].parent), "file": [p.name for p in tornati], "no": len(no), "restano": restano}


def salva_foto(img, dove: str, nome: str = "") -> dict:
    """La foto dello schermo in un file, dove l'ha chiesta l'utente («salvala sul desktop»): un PNG in piu', che «annulla» toglie."""
    d = cartella(dove or "Immagini", creare=True)
    nuove = _crea(d)
    q = _libero(d / ((re.sub(r"(?i)\.(?:png|jpe?g)$", "", _nome_buono(nome)) if nome else time.strftime("Screenshot %Y-%m-%d %H.%M.%S")) + ".png"))
    provvisorio = mani_file.provvisorio(q)
    try:
        img.convert("RGB").save(provvisorio, "PNG", compress_level=4)
        q = mani_file.sposta(provvisorio, q)[0]
    finally:
        with contextlib.suppress(OSError):
            provvisorio.unlink(missing_ok=True)
    _segna({"che": "copia", "coppie": [("", str(q))], "nuove": [str(x) for x in nuove], "detto": f"creato {bella(q)}"})
    return {"salvata": bella(q), "file": [q.name], "in": bella(d)}


def crea_cartella(a: dict) -> dict:
    """Una o piu' cartelle: «in» = «Desktop/Lavoro/2026», oppure «in» = dove e i nomi in «nomi» (o in «file»)."""
    if str(a.get("cartella") or "").strip() and re.fullmatch(r"[^\\/]+", str(a.get("in") or "").strip()) and not nota(str(a["in"])) and not _elenco_di(a.get("nomi")):   # «cartella»: Desktop/Uncinetto, «in»: Schemi (26/12/2026)
        a = {**a, "in": a["cartella"], "nomi": [a["in"]]}
    dove, nomi = next((str(a[k]) for k in ("in", "cartella") if str(a.get(k) or "").strip()), ""), [*_elenco_di(a.get("nomi")), *_elenco_di(a.get("file"))]
    if dove and nomi:
        base = cartella(dove, creare=True)
        nuove = []
        for n in nomi:
            p = _percorso(n) if os.path.isabs(n) or re.search(r"[\\/]", n) and nota(re.split(r"[\\/]", n)[0]) else None
            nuove.append(p if p is not None else base.joinpath(*[_nome_buono(x) for x in re.split(r"[\\/]+", n) if x.strip(". ")]))
    else:
        nuove = [cartella(x, creare=True) for x in ([dove] if dove else nomi)]
    if not nuove:
        raise Errore("Di' che cartella creare, es. «in» = «Desktop/Fatture».")
    nuove = [_si_puo(d) for d in dict.fromkeys(nuove)]
    c_erano, da_fare = [d for d in nuove if d.is_dir()], [d for d in nuove if not d.is_dir()]
    if any(os.path.lexists(d) for d in da_fare):
        raise Errore(f"C'e' gia' un file che si chiama {_elenco([d.name for d in da_fare if os.path.lexists(d)])}: scegli un altro nome.")
    gia = f"{', '.join(bella(d) for d in c_erano)} c'era{'no' if len(c_erano) > 1 else ''} gia'." if c_erano else ""
    if not da_fare:
        return {"testo": gia, "quanti": 0, "in": bella(nuove[0].parent), "file": [d.name for d in nuove], "no": 0}
    if a.get("prova"):
        return _anteprima("Creare", da_fare, altro=("la cartella " if len(da_fare) == 1 else "le cartelle ") + ", ".join(f"«{bella(d)}»" for d in da_fare[:20]))
    fatte = [x for d in da_fare for x in _crea(d)]
    _segna({"che": "sposta", "coppie": [], "nuove": [str(x) for x in fatte], "detto": f"create {len(da_fare)} cartelle" if len(da_fare) > 1 else f"creata {bella(da_fare[0])}"})
    return {"testo": f"Creat{'a la cartella' if len(da_fare) == 1 else 'e le cartelle'} {', '.join(bella(d) for d in da_fare)}, controllato." + (f" {gia}" if gia else ""), "quanti": len(da_fare),
            "in": bella(da_fare[0].parent), "file": [d.name for d in da_fare], "no": 0}


def _rimetti_nomi(u: dict) -> tuple[list[tuple[Path, Path]], list, list[str]]:
    """-> (quelli tornati: dove volevano stare e dove stanno, quelli da riprovare, che cosa non va)."""
    ci_sono = [(Path(verso), Path(da)) for da, verso in u["coppie"] if os.path.lexists(verso)]
    no = [f"«{Path(verso).name}» non c'e' piu'." for _da, verso in u["coppie"] if not os.path.lexists(verso)]
    suoi, presi, giri = {str(q).lower() for q, _p in ci_sono}, set(), []
    for q, p in ci_sono:   # il nome di prima adesso ce l'ha un altro file, che non e' di questi: «nome (2)»
        meta = p if str(p).lower() in suoi and p not in presi else _libero(p, presi, cartella=q.is_dir())
        presi.add(meta)
        giri.append((q, meta))
    try:
        _cambia_nomi([(q, m) for q, m in giri if str(q) != str(m)])   # su Windows «Foto.jpg» e «foto.jpg» sono lo stesso percorso: se cambiano solo le maiuscole si vede cosi'
    except Errore as exc:
        return [], [(str(p), str(q)) for q, p in ci_sono], [*no, str(exc)]
    return [(p, m) for (_q, p), (_q2, m) in zip(ci_sono, giri)], [], no


def _rimetti(u: dict) -> tuple[list[tuple[Path, Path]], list, list[str]]:
    """Come _rimetti_nomi, per quello che era stato spostato (torna al suo posto) o creato (va nel cestino)."""
    tornati, restano, no = [], [], []
    for da, verso in reversed(u["coppie"]):
        p, q = Path(da) if da else None, Path(verso)
        if not os.path.lexists(q):
            no.append(f"«{q.name}» non c'e' piu'.")
            continue
        try:
            if u["che"] == "sposta" and p is not None:
                p.parent.mkdir(parents=True, exist_ok=True)
                tornati.append((p, mani_file.sposta(q, p)[0]))
            else:
                _nel_cestino(q)
                tornati.append((q, q))
        except (OSError, subprocess.TimeoutExpired) as exc:
            restano.insert(0, (da, verso))
            no.append(_spiega(exc, q) if isinstance(exc, OSError) else f"«{q.name}»: non risponde.")
    return tornati, restano, no


def _togli_aggiunta(u: dict) -> dict:
    """Le righe messe in fondo si tolgono; se intanto l'utente ci ha scritto dell'altro, il file resta com'e'."""
    p, coda = Path(u["aggiunto"][0]), base64.b64decode(u["coda"])
    if not p.is_file():
        raise Errore(f"{bella(p)} non c'e' piu': non ho niente da togliere.")
    adesso, nota = p.read_bytes(), ""
    if not coda or not adesso.endswith(coda):
        raise Errore(f"Dopo la mia aggiunta {bella(p)} e' cambiato: non lo tocco. Per togliere quelle righe aprilo, o di' che cosa ci deve restare.")
    try:
        if u.get("vecchio") and hashlib.sha256(adesso).hexdigest() == u.get("dopo"):   # per quell'aggiunta il file aveva cambiato alfabeto: torna quello di prima, byte per byte
            mani_file.riscrivi(p, u["vecchio"], era=adesso)
        else:
            nota = " Le parole sono quelle di prima; le lettere accentate adesso sono scritte nel modo di oggi (UTF-8)." if u.get("dopo") else ""
            with open(p, "r+b") as f:
                f.truncate(len(adesso) - len(coda))
    except OSError as exc:
        raise Errore(_spiega(exc, p)) from exc
    return {"testo": f"Tornato com'era: ho tolto da {bella(p)} quello che avevo aggiunto in fondo.{nota}", "quanti": 1, "in": bella(p.parent), "file": [p.name], "no": 0}


def annulla(a: dict) -> dict:
    """L'ultima cosa fatta in questa chat torna com'era: i file al loro posto e col loro nome; quello che Jack aveva creato va nel cestino. Quelli che non ci riescono (uno e'
    aperto) restano da rimettere: ripetendo «annulla» si riprova con loro, non con il lavoro di prima."""
    _riprendi()
    fatti = _FATTI.get(insieme.chat_adesso() or "") or []
    if not fatti:
        raise Errore("Non ho segnato niente da rimettere com'era in questa chat: non ci ho spostato, rinominato o creato file, o e' passata piu' di una settimana.")
    u = fatti[-1]
    if u.get("troppi"):
        raise Errore(f"L'ultima cosa fatta e' stata: {u['detto']}. Erano {u['troppi']}, troppi per ricordarseli dopo un riavvio di Jack"
                     + (": quelli nel Cestino si riprendono da li', con azione «ripristina»." if u["che"] == "cestino" else ": da qui non si puo' piu' tornare indietro."))
    if u["che"] == "cestino" and not u["coppie"]:   # scritto da un Jack di prima
        raise Errore("L'ultima cosa e' stata mettere dei file nel cestino: per riprenderli usa azione «ripristina» coi loro nomi.")
    if a.get("prova"):
        return {"prova": True, "quanti": len(u["coppie"]) or 1, "testo": f"Tornare indietro: {u['detto']}"}
    if u["che"] == "cestino":
        return _riprendi_i_buttati(u, fatti)
    if u["che"] in ("aggiunta", "parole"):
        esito = (_togli_aggiunta if u["che"] == "aggiunta" else _rimetti_parole)(u)
        if restano := esito.pop("restano", None):   # se si toglieva dall'elenco, il secondo «annulla» disfaceva il lavoro di prima, e questo file restava cambiato (25/12/2026)
            u["cambiati"] = restano
        else:
            fatti.pop()
        _salva()
        return esito
    tornati, restano, no = (_rimetti_nomi if u["che"] == "rinomina" else _rimetti)(u)
    note = [f"«{p.name}» adesso si chiama «{q.name}», perche' il suo nome nel frattempo l'ha preso un altro file" for p, q in tornati if p.name != q.name]
    if u.get("sostituito") and not restano:
        p = Path(u["sostituito"])
        if u.get("vecchio") and not os.path.lexists(p):
            mani_file.scrivi(p, u["vecchio"])
            note.append(f"«{p.name}» e' di nuovo quello di prima")
        else:
            note.append(f"«{p.name}» di prima e' nel Cestino: si riprende da li' con «Ripristina»")
    _togli_vuote(u["nuove"])
    if restano:
        u["coppie"] = restano
        testo = (f"NON ancora com'era ({u['detto']}): rimessi {len(tornati)}, ne restano {len(restano)}. " + " ".join(no[:8]) + " Quando e' a posto ripeti «annulla»: riprovo con questi.")
    else:
        fatti.pop()
        testo = (f"Tornato com'era: {u['detto']} (rimessi {len(tornati) or len(u['nuove'])})." if tornati or not u["coppie"] else f"Niente da rimettere ({u['detto']}).") + (f" NON riusciti {len(no)}: " + " ".join(no[:8]) if no else "")
    _salva()
    return {"testo": testo + (f" Attenzione: {'; '.join(note[:6])}." if note else ""), "quanti": len(tornati), "in": "", "file": [], "no": len(no)}


def stampa(a: dict) -> dict:
    from . import stampa as da_stampare
    return da_stampare.stampa(a)


def converti(a: dict) -> dict:
    from . import converti as da_convertire
    return da_convertire.converti(a)


def confronta(a: dict) -> dict:
    from . import due_cartelle
    return due_cartelle.confronta(a)


def unisci(a: dict) -> dict:
    from . import converti as da_unire
    return da_unire.unisci(a)


def dividi(a: dict) -> dict:
    from . import pagine_pdf
    return pagine_pdf.dividi(a)


def foto_piccole(a: dict) -> dict:
    from . import foto_per_documento   # le foto da mettere in un Word o in un PDF (2/1/2027)
    return foto_per_documento.prendi(a)


AZIONI = {"elenca": elenca, "cerca": cerca, "leggi": leggi, "confronta": confronta, "stampa": stampa, "converti": converti, "unisci": unisci, "dividi": dividi, "sposta": sposta, "copia": lambda a: sposta(a, copia=True), "rinomina": rinomina, "comprimi": comprimi, "estrai": estrai, "cestina": cestina,
          "scrivi": scrivi, "cambia_testo": cambia_testo, "sposta_righe": sposta_righe, "foglio": nel_foglio.fai, "crea_cartella": crea_cartella, "ripristina": ripristina, "annulla": annulla, "foto_piccole": foto_piccole}


_CON_ARRIVO = ("sposta", "copia", "estrai", "comprimi", "converti", "unisci")


def _arrivo(a: dict) -> dict:
    """«estrai» con «file»: «Download/foto-nonna.zip» e «cartella»: «Desktop/Nonna»: lo zip dice gia' dove sta, quella cartella e' dove aprirlo. Jack la prendeva per il posto dove
    cercarlo, e le foto finivano nei Download (25/12/2026). Vale anche col solo nome del file, se quella cartella non c'e' ancora: li' dentro non puo' stare."""
    from . import pc_strumenti
    detta, detti = str(a.get("cartella") or "").strip(), _elenco_di(a.get("file"))
    if not detta or not detti or str(a.get("in") or "").strip() or str(a.get("per") or "").strip() or a.get("azione") not in _CON_ARRIVO:
        return a
    try:
        meta, veri = cartella(detta, creare=True), []
        for t in detti:
            nome, p = re.split(r"[\\/]", t)[-1], _percorso(t)
            gruppo = any(c in nome for c in "*?")
            if meta.is_dir() and (p is None and a["azione"] != "estrai" or not gruppo and not os.path.isabs(t) and _dentro_a(meta, t)) or p is None and gruppo:
                return a   # sta li' dentro, o potrebbe
            p = _ovunque_sia(t, a, False) if p is None else p if gruppo else _giusto(p.parent, p.name)
            p = p if gruppo or os.path.lexists(p) else _voleva_dire(p.parent, t, a) or p
            if not (p.parent.is_dir() if gruppo else os.path.lexists(p)) or p == meta or p.parent == meta or meta in p.parents:
                return a
            veri.append(t if gruppo else str(p))
    except (Errore, pc_strumenti.ErrorePC):
        return a
    return {**{k: v for k, v in a.items() if k != "cartella"}, "in": detta, "file": veri}


def esegui(a: dict) -> dict:
    from . import pc_strumenti
    fai = AZIONI.get(str(a.get("azione") or ""))
    if not fai:
        return {"ok": False, "errore": "Azione sconosciuta: " + ", ".join(AZIONI) + "."}
    _SEGUITI.note = []
    try:
        esito = {"ok": True, **fai(_arrivo(programmi.dati_puliti(a)))}
        if (nota := _nota_seguiti()) and not esito.get("prova"):
            esito.update({"testo": f"{esito['testo']}\n({nota})"} if esito.get("testo") else {"seguito": nota})
        return esito
    except (Errore, pc_strumenti.ErrorePC) as exc:
        return {"ok": False, "errore": str(exc)}
    except OSError as exc:
        return {"ok": False, "errore": f"Il computer non me lo lascia fare: {exc.strerror or exc}."}


# ------------------------------------------------------------------ aprire (pc_apri)

_DICE_CARTELLA = re.compile(r"^(?:la |il |the |my |la mia |mi |a |una )?(?:cartella|folder|directory|ordner|dossier|carpeta|pasta)\b")


def da_aprire(cosa: str) -> str:
    """Per pc_apri: «Download», «la cartella Immagini», «Fatture sul desktop», «gatto.jpg nei Download», «il cestino» -> che cosa aprire davvero.
    "" = e' altro (un programma, un sito): si continua come sempre. Se parla di una cartella che non c'e' lo dice (Errore)."""
    t = str(cosa or "").strip().strip("\"'«»").strip()
    n = piatto(t)
    senza = _SENZA_CARTELLA.sub("", n)
    if n in CESTINO or senza in CESTINO:
        return "shell:RecycleBinFolder" if WINDOWS else str(Path.home() / ".Trash") if SU_MAC else "trash:///"
    if n in QUESTO_PC or senza in QUESTO_PC:
        return "shell:MyComputerFolder" if WINDOWS else str(Path.home())
    if not t or n.endswith((*gesti_delicati.PROGRAMMI, *gesti_delicati.CON_MACRO)):
        return ""
    e_cartella = bool(_DICE_CARTELLA.match(n))
    if not e_cartella and n in ("foto", "photos", "fotos", *(("musica", "music", "musik", "musique") if SU_MAC else ())):
        return ""  # e' anche il nome di un'app, ed e' piu' facile che voglia quella
    try:
        p = _percorso(t)
        if p is None:
            return str(cartella(t)) if e_cartella else ""
        p = _giusto(p.parent, p.name)
        scritto_intero = os.path.isabs(os.path.expandvars(os.path.expanduser(t)))
        if not p.exists():   # l'ha spostato Jack in questa chat: si apre dov'e' adesso
            p = _seguito(p) or p
        if not p.exists() and not scritto_intero:
            raise Errore(f"{bella(p)} non c'e'{_dove_l_ho_messo(p)}." + (f" In {bella(p.parent)}{_che_c_e(p.parent)}." if p.parent.is_dir() else ""))
        return str(_si_puo(p)) if p.exists() else ""
    except Errore:
        if e_cartella or not re.search(r"[\\/]", t) or not os.path.isabs(os.path.expanduser(t)):
            raise
        return ""  # un percorso fuori dalle sue cartelle: decide il permesso, come prima
    except Exception:  # noqa: BLE001 - un nome strano non e' un file
        return ""


def forse(cosa: str) -> tuple[str, str]:
    """Nessun programma si chiama cosi': c'e' un file o una cartella dell'utente? (quello da aprire, "") se e' uno solo e si chiama proprio cosi';
    ("", quelli che gli somigliano) se tocca a Jack scegliere."""
    n = piatto(_senza_cartella(str(cosa or "")))
    if len(n) < 3:
        return "", ""
    try:
        voto, uguale = _voto(n), lambda x: piatto(x) == n or piatto(x.rsplit(".", 1)[0]) == n
        visti = _gira(cartelle().values(), lambda x, p: uguale(x) or voto(x, p) >= 0.5, massimo=300, tempo=2.5, salta=_DI_JACK_CODE)[0]   # una passata sola: erano due
        buoni = [v for v in visti if uguale(v["n"]) and (v["d"] or gesti_delicati.documento(v["n"]))]
        if len(buoni) == 1:
            return str(_si_puo(buoni[0]["p"])), ""
        simili = sorted(visti, key=lambda v: (-voto(v["n"], v["p"]), -v["t"]))
        if any(voto(v["n"], v["p"]) >= 0.99 for v in simili):
            simili = [v for v in simili if voto(v["n"], v["p"]) >= 0.99]
        return "", "\n".join(f"- {bella(v['p'])}{'/' if v['d'] else ''}" for v in (buoni or simili)[:8])
    except Exception:  # noqa: BLE001 - era solo un tentativo in piu'
        return "", ""
