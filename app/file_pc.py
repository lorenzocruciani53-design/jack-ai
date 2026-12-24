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
import fnmatch
import io
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
from collections import OrderedDict
from datetime import datetime
from pathlib import Path

from . import gesti_delicati, insieme
from .programmi import piatto

WINDOWS, SU_MAC = os.name == "nt", sys.platform == "darwin"
MOSTRATI = 120           # righe di un elenco
TROVATI = 25
TEMPO_CERCA = 6.0        # secondi per cercare in tutte le cartelle dell'utente
TEMPO_ZIP = 90.0
MASSIMO_ZIP = 8 * 1024 ** 3
MASSIMO_LETTO = 6 * 1024 ** 2    # un documento da leggere: il filo con il server non porta di piu' (argini.FILO_LARGO)
MASSIMO_FILE = 5000      # quanti in una volta
_TESTI = (".txt", ".md", ".csv", ".tsv", ".log", ".json", ".xml", ".html", ".htm", ".srt", ".ics", ".vcf", ".rtf", ".tex", ".ini", ".yaml", ".yml")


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
# «Fatture sul desktop», «la cartella Foto vacanze che sta sulla scrivania», «gatto.jpg nei Download»
_CHE_STA = re.compile(rf"^(.+?),?\s+(?:che (?:sta|stanno|è|e'|c'è|ho|si trova)\s+|salvat[oaie]\s+)?(?:sul|sulla|nella cartella|nel|nella|nei|nelle|negli|in|dentro|on(?: the| my)?|in(?: the| my)?|auf(?: dem)?|im|sur(?: le)?|dans|en(?: el| la)?|no|na)\s+"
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
        return bool(os.lstat(p).st_file_attributes & 0x6)  # nascosto o di sistema
    except OSError:
        return False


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
        if p.parent == p and cambiare or parti and (parti[0] in ("users", "home", "windows", "recovery", "boot", "perflogs", "msocache", "system volume information", "private", "root", "opt", "srv", "applications", "cores")
                                                    or parti[0].startswith("$")):
            raise Errore(f"{p} non e' una cartella dell'utente: li' non vado.")
    if cambiare and (p == casa or p in cartelle().values() or p.parent == p):
        raise Errore(f"{bella(p)} e' una delle cartelle principali dell'utente: non si sposta e non si rinomina. Lavora su quello che c'e' dentro.")
    if pc_strumenti._segreto(p.name):
        raise Errore(f"{p.name} contiene chiavi o password: non lo tocco. Se serve, lo fa l'utente a mano.")
    return p


def _percorso(testo: str) -> Path | None:
    """Un percorso scritto per intero, o che comincia da una cartella nota («Desktop/Fatture»). None = e' solo un nome."""
    from . import pc_strumenti
    t = str(testo or "").strip().strip("\"'«»").strip()
    pc_strumenti._non_fuori_casa(t)
    p = Path(os.path.expandvars(os.path.expanduser(t)))
    if p.is_absolute():
        return p.resolve()
    pezzi = [x for x in re.split(r"[\\/]+", t) if x not in ("", ".")]
    if ".." in pezzi:
        raise Errore("Niente «..» nei percorsi: scrivi il nome della cartella (es. «Desktop/Fatture»).")
    if not pezzi:
        return None
    vere = cartelle()
    if len(pezzi) == 1 and piatto(t) in _CASA:
        return Path.home().resolve()
    if (k := nota(pezzi[0])) and k in vere:
        return vere[k].joinpath(*pezzi[1:]).resolve()
    if len(pezzi) == 1 and (m := _CHE_STA.match(piatto(t))) and _CHIAVI[m[2]] in vere:
        nome = next((t[:i] for i in range(len(t), 0, -1) if piatto(t[:i]) == piatto(m[1])), m[1])   # con le sue maiuscole: «Fatture», non «fatture»
        return _giusto(vere[_CHIAVI[m[2]]], _senza_cartella(nome)).resolve()
    return None


def _senza_cartella(nome: str) -> str:
    return re.sub(r"(?i)^(?:(?:la|il|l'|una|the|a)\s+)?(?:(?:cartella|folder|ordner|dossier|carpeta|pasta|file)\s+)?(?:nuova\s+|new\s+)?(?:chiamata\s+)?", "", nome.strip()).strip("\"'«» ")


def _giusto(dove: Path, nome: str) -> Path:
    """Il file con quel nome li' dentro, anche scritto con altre maiuscole, accenti o senza estensione. Se non c'e', il percorso cosi' com'e'."""
    p = dove / nome
    if p.exists():
        return p
    try:
        dentro = [x for x in dove.iterdir()]
    except OSError:
        return p
    n = piatto(nome)
    for prova in (lambda x: piatto(x.name) == n, lambda x: piatto(x.stem) == n):
        trovati = [x for x in dentro if prova(x)]
        if len(trovati) == 1:
            return trovati[0]
    return p


def cartella(testo, creare: bool = False) -> Path:
    """La cartella che dice Jack: una nota, un percorso, o il nome di una che sta nelle cartelle dell'utente."""
    t = str(testo or "").strip()
    if not t:
        raise Errore("Di' in quale cartella: «Desktop», «Download», «Documenti», «Immagini»… o «Desktop/Fatture».")
    p = _percorso(t)
    if p is None:
        nome = _senza_cartella(t)
        trovate = [x for x in (_giusto(base, nome) for base in cartelle().values()) if x.is_dir()] or [Path(x["p"]) for x in _gira(cartelle().values(), lambda n, _p: piatto(n) == piatto(nome), solo_cartelle=True)[0]]
        if len(trovate) > 1:
            raise Errore(f"Ci sono piu' cartelle «{nome}»: {', '.join(bella(x) for x in trovate[:8])}. Di' quale, col percorso.")
        if not trovate:
            raise Errore(f"Non trovo una cartella «{nome}» in {', '.join(COME[k] for k in cartelle())}." + (" Per crearla scrivi dove, es. «Desktop/" + nome + "»." if creare else ""))
        p = trovate[0].resolve()
    _si_puo(p)
    if not p.is_dir():
        vicino = _giusto(p.parent, p.name)
        if vicino.is_dir():
            return vicino.resolve()
        if not creare:
            raise Errore(f"{bella(p)} non c'e'." + (f" In {bella(p.parent)} ci sono: {_pochi(p.parent)}." if p.parent.is_dir() else ""))
        if not p.parent.is_dir() and not (p.parent.parent.is_dir()):
            raise Errore(f"{bella(p.parent)} non c'e'.")
    return p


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
_TIPO_DETTO = {"foto": "foto", "fotografia": "foto", "fotografie": "foto", "immagine": "foto", "immagini": "foto", "photo": "foto", "photos": "foto", "image": "foto", "images": "foto", "picture": "foto", "pictures": "foto",
               "video": "video", "filmato": "video", "filmati": "video", "canzone": "musica", "canzoni": "musica", "musica": "musica", "audio": "musica", "pdf": "pdf", "word": "word", "excel": "excel",
               "powerpoint": "powerpoint", "zip": "zip", "txt": "testo"}
_VUOTE = frozenset(piatto(x) for x in ("il lo la i gli le l un uno una di del dello della dei degli delle d da dal in nel nella nei su sul per con a al alla e o che mio mia miei mie file documento documenti cartella "
                                       "the of my for a an and file files document folder der die das und mein meine datei le la les de du des mon ma mes fichier el los las mi mis archivo").split())


def _quando(p: Path, st) -> float:
    """Per una foto conta quando e' stata scattata; per il resto l'ultima modifica."""
    if p.suffix.lower().lstrip(".") in ("jpg", "jpeg", "tif", "tiff", "heic", "webp"):
        try:
            from PIL import Image
            with Image.open(p) as img:
                e = img.getexif()
                detto = e.get_ifd(0x8769).get(0x9003) or e.get(0x0132)
            if detto:
                return datetime.strptime(str(detto).strip("\x00 ")[:19], "%Y:%m:%d %H:%M:%S").timestamp()
        except Exception:  # noqa: BLE001 - senza data dentro, o un formato che non si apre
            pass
    return st.st_mtime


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
                voci.append({"p": p, "n": x.name, "d": x.is_dir(), "b": st.st_size, "t": _quando(p, st) if foto and not x.is_dir() else st.st_mtime})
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
        return any(fnmatch.fnmatch(piatto(nome), piatto(f)) for f in re.split(r"[;,|]\s*", filtro) if f.strip())
    parole, tipi = _parole(filtro)
    est = nome.rsplit(".", 1)[-1].lower() if "." in nome else ""
    n = piatto(nome)
    return (not tipi or est in tipi) and all(w in n for w in parole)


def elenca(a: dict) -> dict:
    d = cartella(a.get("cartella"))
    if not d.is_dir():
        raise Errore(f"{bella(d)} non e' una cartella.")
    voci = _dentro(d, foto=True)
    filtro = str(a.get("cerca") or "").strip()
    if filtro:
        voci = [v for v in voci if _va_bene(v["n"], filtro)]
    voci = _in_ordine(voci, str(a.get("ordina") or ""))
    sotto, file = [v for v in voci if v["d"]], [v for v in voci if not v["d"]]
    testa = f"{bella(d)} ({d})" + (f", solo «{filtro}»" if filtro else "") + f": {_quanti(len(sotto), 'cartella', 'cartelle')}, {len(file)} file."
    righe = [f"- {v['n']}{'/' if v['d'] else ''}" + ("" if v["d"] else f" — {_peso(v['b'])}, {_data(v['t'])}") for v in voci[:MOSTRATI]]
    if len(voci) > MOSTRATI:
        righe.append(f"… altri {len(voci) - MOSTRATI}: restringi con «cerca».")
    return {"testo": "\n".join([testa, *righe])}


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


def _voto(filtro: str):
    """La funzione che dice quanto un file somiglia a «filtro»: 1 = ha tutte le parole nel nome, 0 = nessuna."""
    jolly, (parole, tipi) = any(c in filtro for c in "*?"), _parole(filtro)

    def voto(n: str, p: Path) -> float:
        if jolly:
            return 1.0 if _va_bene(n, filtro) else 0.0
        if tipi and n.rsplit(".", 1)[-1].lower() not in tipi:
            return 0.0
        if not parole:
            return 1.0
        nome, sopra = piatto(n), piatto(" ".join(p.parent.parts[-3:]))
        return sum(1.0 if w in nome or len(w) > 4 and w[:-1] in nome else 0.6 if w in sopra else 0.0 for w in parole) / len(parole)
    return voto


def cerca(a: dict) -> dict:
    """Un file di cui si sa solo qualche parola, anche senza sapere dove sta: contano il nome e le cartelle in cui si trova."""
    filtro = str(a.get("cerca") or "").strip()
    if not filtro:
        raise Errore("Di' che cosa cercare: qualche parola del nome (es. «contratto affitto»).")
    basi, voto = [cartella(a["cartella"])] if str(a.get("cartella") or "").strip() else list(cartelle().values()), _voto(filtro)
    trovati, tagliato = _gira(basi, lambda n, p: voto(n, p) > 0, massimo=3000, tempo=float(a.get("tempo") or TEMPO_CERCA))
    for v in trovati:
        v["voto"] = voto(v["n"], v["p"])
    buoni = [v for v in trovati if v["voto"] >= 0.99] or [v for v in trovati if v["voto"] >= 0.5]
    buoni.sort(key=lambda v: (-v["voto"], -v["t"]))
    dove = ", ".join(bella(b) for b in basi)
    if not buoni:
        return {"testo": f"Nessun file con «{filtro}» nel nome in {dove}" + (" (non ho fatto in tempo a guardare tutto)" if tagliato else "") + ". Prova con meno parole, o con un'altra parola del nome."}
    esatti = buoni[0]["voto"] >= 0.99
    righe = [f"- {bella(v['p'])}{'/' if v['d'] else ''}" + ("" if v["d"] else f" — {_peso(v['b'])}, {_data(v['t'])}") for v in buoni[:TROVATI]]
    return {"testo": "\n".join([f"Trovati {len(buoni)} con «{filtro}» in {dove}:" if esatti else f"Con tutte le parole di «{filtro}» niente; con alcune:", *righe]
                               + ([f"… altri {len(buoni) - TROVATI}: aggiungi una parola."] if len(buoni) > TROVATI else [])
                               + ["Per aprirne uno: pc_apri con quel percorso. Per sapere che cosa c'e' scritto: azione «leggi»."])}


def leggi(a: dict) -> dict:
    """Il file cosi' com'e': le parole le tira fuori il server (PDF, Word, Excel…)."""
    p = _uno(a)
    if p.is_dir():
        raise Errore(f"{bella(p)} e' una cartella: usa «elenca».")
    dati = _alleggerito(p)
    if len(dati) > MASSIMO_LETTO:
        raise Errore(f"{bella(p)} e' troppo grande da leggere da qui ({_peso(len(dati))}): aprilo con pc_apri e leggilo sullo schermo.")
    return {"nome": p.name, "dove": bella(p), "peso": p.stat().st_size, "dati": base64.b64encode(dati).decode()}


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


def _quali(a: dict, cambiare: bool = False, massimo: int = MASSIMO_FILE) -> list[Path]:
    """I file detti da Jack: percorsi, nomi dentro «cartella», o un gruppo («*.pdf», «foto»). Se uno non c'e' non si comincia nemmeno."""
    detti = a.get("file")
    detti = [detti] if isinstance(detti, str) else [str(x) for x in detti or [] if str(x).strip()]
    base = cartella(a["cartella"]) if str(a.get("cartella") or "").strip() else None
    if not detti and base and massimo > 1:
        detti = ["*"]
    if not detti:
        raise Errore("Di' quali file: i nomi in «file», e in «cartella» dove stanno.")
    scelti: list[Path] = []
    for t in detti:
        t = t.strip().strip("\"'«»")
        gruppo = any(c in t for c in "*?")
        if gruppo:
            dove, nome = base, t
            if re.search(r"[\\/]", t):
                testa, nome = re.split(r"[\\/](?=[^\\/]*$)", t)
                dove = cartella(testa)
            if not dove:
                raise Errore(f"«{t}»: di' anche in quale «cartella».")
            voci = [v for v in _dentro(dove, foto=True) if _va_bene(v["n"], nome) and (not v["d"] or nome == "*" and not a.get("solo_file"))]
            if not voci:
                raise Errore(f"In {bella(dove)} non c'e' niente come «{nome}»: ci sono {_pochi(dove)}.")
            scelti += [v["p"] for v in _in_ordine(voci, str(a.get("ordina") or ""))]
            continue
        p = _percorso(t)
        if p is not None:
            p = _giusto(p.parent, p.name)
        elif base:
            p = _giusto(base, t)
        else:
            trovati = _gira(cartelle().values(), lambda n, _p, t=t: piatto(n) == piatto(t) or piatto(n.rsplit(".", 1)[0]) == piatto(t))[0]
            if len(trovati) > 1:
                raise Errore(f"«{t}» c'e' in piu' posti: {', '.join(bella(v['p']) for v in trovati[:8])}. Di' quale, col percorso.")
            if not trovati:
                raise Errore(f"Non trovo «{t}» nelle cartelle dell'utente: cercalo con «cerca», o di' in quale «cartella» sta.")
            p = trovati[0]["p"]
        if not p.exists():
            raise Errore(f"«{t}» non c'e' in {bella(p.parent)}" + (f": ci sono {_pochi(p.parent)}." if p.parent.is_dir() else ", e nemmeno quella cartella."))
        scelti.append(p)
    scelti = [_si_puo(p.resolve() if not p.is_symlink() else p.absolute(), cambiare) for p in dict.fromkeys(scelti)]
    if len(scelti) > massimo:
        raise Errore("Uno alla volta: di' il nome di un file solo." if massimo == 1 else f"Sono {len(scelti)} file: troppi in una volta (al massimo {massimo}).")
    return scelti


def _libero(p: Path, presi=()) -> Path:
    """Quel nome, o «nome (2)» se c'e' gia': niente si sovrascrive."""
    if not os.path.lexists(p) and p not in presi:
        return p
    base, est = (p.name, "") if p.is_dir() else (p.stem, p.suffix)
    m = re.fullmatch(r"(.+) \((\d+)\)", base)
    radice, n = (m[1], int(m[2]) + 1) if m else (base, 2)
    while os.path.lexists(q := p.with_name(f"{radice} ({n}){est}")) or q in presi:
        n += 1
    return q


def _nome_buono(nome, vecchio: Path | None = None) -> str:
    n = " ".join(re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", str(nome or "")).split()).strip(" .")[:180]
    if not n:
        raise Errore("Manca il nome nuovo.")
    if re.fullmatch(r"(?i)(?:con|prn|aux|nul|com\d|lpt\d)(?:\..*)?", n):
        n = "_" + n
    if vecchio is not None and vecchio.is_file() and vecchio.suffix and not re.search(r"(?i)\.(?=[a-z0-9]{1,5}$)[a-z0-9]*[a-z][a-z0-9]*$", n):
        n += vecchio.suffix  # «Sardegna 1» resta una foto
    return n


# ------------------------------------------------------------------ cambiare, e tornare indietro

_FATTI: OrderedDict[str, list[dict]] = OrderedDict()  # per chat: le ultime cose fatte, da poter disfare


def _segna(cosa: dict) -> None:
    chat = insieme.chat_adesso() or ""
    _FATTI.setdefault(chat, []).append(cosa)
    _FATTI.move_to_end(chat)
    del _FATTI[chat][:-30]
    while len(_FATTI) > 60:
        _FATTI.popitem(last=False)


def _elenco(nomi: list[str], quanti: int = 12) -> str:
    return ", ".join(f"«{n}»" for n in nomi[:quanti]) + (f" e altri {len(nomi) - quanti}" if len(nomi) > quanti else "")


def _crea(d: Path) -> list[Path]:
    fatte = [x for x in (d, *d.parents) if not x.exists()]
    d.mkdir(parents=True, exist_ok=True)
    return fatte


def _muovi(da: Path, a: Path) -> None:
    try:
        os.rename(da, a)
    except OSError:  # un altro disco
        shutil.move(str(da), str(a))


def _spiega(exc: OSError, p: Path) -> str:
    if isinstance(exc, PermissionError) or getattr(exc, "winerror", 0) in (5, 32, 33):
        return f"«{p.name}» e' aperto in un programma, o e' protetto: chiudilo e riprova."
    return f"«{p.name}»: {exc.strerror or exc}."


def _stona(quali: list[Path], a: dict) -> None:
    """«Le fatture»: tre si chiamano fattura, il quarto e' il manuale della lavatrice. Prima di toccare qualcosa lo si fa notare a Jack, una volta sola (se la richiesta e' proprio
    quella la ripete, e il server allora non manda piu' «chiesto»). Vale solo se una parola detta dall'utente sta nella maggior parte dei nomi e non in tutti."""
    nomi = {p: piatto(p.name) for p in quali}
    if len(nomi) < 2 or any(p.is_dir() for p in quali):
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


def sposta(a: dict, copia: bool = False) -> dict:
    quali = _quali(a, cambiare=not copia)
    if not copia:
        _solo_i_nuovi(quali, a)
    dove = cartella(a.get("in"), creare=True)
    for p in quali:
        if p == dove or p in dove.parents:
            raise Errore(f"«{p.name}» non si puo' mettere dentro se stessa.")
    da_fare = [p for p in quali if copia or p.parent != dove]
    _stona(da_fare, a)
    if not da_fare:
        return {"testo": f"Sono gia' in {bella(dove)}: {_elenco([p.name for p in quali])}.", "quanti": 0, "file": [p.name for p in quali], "in": bella(dove)}
    if a.get("prova"):
        return _anteprima("Copiare" if copia else "Spostare", da_fare, dove, not dove.is_dir())
    nuove, fatti, no = _crea(dove), [], []
    for p in da_fare:
        q = _libero(dove / p.name)
        try:
            if copia:
                shutil.copytree(p, q, symlinks=True) if p.is_dir() else shutil.copy2(p, q)
            else:
                _muovi(p, q)
            fatti.append((p, q))
        except OSError as exc:
            no.append(_spiega(exc, p))
    veri = [(p, q) for p, q in fatti if q.exists() and (copia or not p.exists())]
    _segna({"che": "copia" if copia else "sposta", "coppie": [(str(p), str(q)) for p, q in veri], "nuove": [str(x) for x in nuove], "detto": f"{len(veri)} file {'copiati' if copia else 'spostati'} in {bella(dove)}"})
    cambiati = [f"«{p.name}» c'era gia': il nuovo si chiama «{q.name}»" for p, q in veri if p.name != q.name]
    return {"testo": _fatto(f"{'Copiati' if copia else 'Spostati'} in {bella(dove)}", [q.name for _, q in veri], no, (["cartella creata adesso"] if nuove else []) + cambiati), "quanti": len(veri),
            "in": bella(dove), "file": [q.name for _, q in veri], "no": len(no)}


def _anteprima(verbo: str, quali: list[Path], dove: Path | None = None, nuova: bool = False, altro: str = "") -> dict:
    """Quello che si farebbe, per la domanda all'utente: niente e' stato toccato."""
    da = {p.parent for p in quali}
    return {"prova": True, "quanti": len(quali), "testo": f"{verbo} {_quanti(len(quali), 'elemento', 'elementi')}" + (f" da {bella(next(iter(da)))}" if len(da) == 1 else "")
            + (f" in {bella(dove)}{' (cartella nuova)' if nuova else ''}" if dove else "") + ": " + (altro or _elenco([p.name for p in quali], 20))}


def _fatto(testa: str, nomi: list[str], no: list[str], note: list[str]) -> str:
    t = f"{testa}: {len(nomi)}, controllato che ci siano" + (f" ({'; '.join(note[:6])})" if note else "") + f". {_elenco(nomi)}." if nomi else "Niente di fatto."
    if no:
        t += f" NON riusciti {len(no)}: " + " ".join(no[:8])
    return t + (" Per tornare com'era: azione «annulla»." if nomi else "")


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


def rinomina(a: dict) -> dict:
    """Uno o tanti. «Sardegna {n}» = lo stesso nome coi numeri, nell'ordine detto (per data: dalla piu' vecchia). L'ordine lo mette sempre questo codice, anche quando Jack ha
    gia' scritto i nomi uno per uno: guardando le date cinque foto su cinque erano rinominate, e due coppie scambiate (24/12/2026)."""
    quali = _quali({**a, "solo_file": True}, cambiare=True)
    _solo_i_nuovi(quali, a)
    nomi = a.get("nomi")
    nomi = [nomi] if isinstance(nomi, str) else [str(x) for x in nomi or []]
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
    vecchi = {str(p).lower() for p in quali}
    occupati = [q.name for p, q in zip(quali, nuovi) if q.exists() and str(q).lower() not in vecchi]
    if occupati:
        raise Errore(f"In {bella(nuovi[0].parent)} c'e' gia' {_elenco(occupati, 5)}, che non e' fra quelli da rinominare: scegli un altro nome.")
    coppie = [(p, q) for p, q in zip(quali, nuovi) if p.name != q.name]
    if a.get("prova"):
        return _anteprima("Rinominare", quali, altro=", ".join(f"«{p.name}» → «{q.name}»" for p, q in coppie[:20]) + (f" e altri {len(coppie) - 20}" if len(coppie) > 20 else ""))
    quando = {p: _data(_quando(p, p.stat())) for p in quali[:30]} if "vecchi" in come else {}   # la data accanto al nome: chi legge vede che l'ordine e' giusto
    # In due tempi: cosi' «1» e «2» si possono anche scambiare.
    passati, segno = [], f"~jack{int(time.time() * 1000) % 10 ** 8}"
    try:
        for i, (p, _q) in enumerate(coppie):
            t = p.with_name(f"{segno}-{i}{p.suffix}")
            os.rename(p, t)
            passati.append(t)
        for (p, q), t in zip(coppie, passati):
            os.rename(t, q)
    except OSError as exc:
        for (p, q), t in zip(coppie, passati):  # tutto o niente: si rimette com'era
            for x in (t, q):
                if x.exists() and not p.exists():
                    os.rename(x, p)
                    break
        raise Errore("Non rinominati: " + _spiega(exc, p) + " Li ho lasciati tutti com'erano.") from exc
    _segna({"che": "rinomina", "coppie": [(str(p), str(q)) for p, q in coppie], "nuove": [], "detto": f"{len(coppie)} file rinominati in {bella(quali[0].parent)}"})
    ci_sono = [q.name for _, q in coppie if q.exists()]
    mostra = ", ".join(f"«{p.name}» → «{q.name}»" + (f" ({quando[p]})" if p in quando else "") for p, q in coppie[:30]) + (f" e altri {len(coppie) - 30}" if len(coppie) > 30 else "")
    return {"testo": f"Rinominati in {bella(quali[0].parent)}{come}: {len(ci_sono)}, controllato. {mostra}. Per tornare com'era: azione «annulla».", "quanti": len(ci_sono),
            "in": bella(quali[0].parent), "file": ci_sono, "no": 0}


def comprimi(a: dict) -> dict:
    """Uno o piu' file, o una cartella intera, in uno zip accanto (o dove dice «in»)."""
    quali = _quali(a)
    primo, detto = quali[0], str(a.get("in") or "").strip()
    nome = primo.name if primo.is_dir() else primo.stem
    if not detto:
        z = primo.parent / f"{nome if len(quali) == 1 else primo.parent.name}.zip"
    elif detto.lower().endswith(".zip"):
        p = _percorso(detto)
        z = p if p is not None else primo.parent / _nome_buono(detto)
    else:
        z = cartella(detto, creare=True) / f"{nome if len(quali) == 1 else primo.parent.name}.zip"
    _si_puo(z)
    if not z.parent.is_dir() and not a.get("prova"):
        _crea(z.parent)
    z = _libero(z)
    dentro = [(f, Path(p.name) / f.relative_to(p)) for p in quali if p.is_dir() for f in sorted(p.rglob("*")) if f.is_file() and not f.is_symlink()] + [(p, Path(p.name)) for p in quali if p.is_file()]
    peso = sum(f.stat().st_size for f, _ in dentro)
    if not dentro:
        raise Errore("Non c'e' nessun file da comprimere.")
    if peso > MASSIMO_ZIP:
        raise Errore(f"Sono {_peso(peso)}: troppi per uno zip solo.")
    if a.get("prova"):
        return _anteprima("Comprimere", quali, altro=f"{_elenco([p.name for p in quali], 10)} ({len(dentro)} file, {_peso(peso)}) in «{z.name}», in {bella(z.parent)}")
    fine, provvisorio = time.monotonic() + TEMPO_ZIP, z.with_name(z.name + ".jack")
    try:
        with zipfile.ZipFile(provvisorio, "w", zipfile.ZIP_DEFLATED, compresslevel=5) as f:
            for vero, come in dentro:
                if time.monotonic() > fine:
                    raise Errore(f"Sono {_peso(peso)}: ci vuole troppo per farlo da qui. Fallo con Esplora file (tasto destro, «Comprimi»).")
                f.write(vero, come.as_posix())
        with zipfile.ZipFile(provvisorio) as f:
            if len(f.namelist()) != len(dentro):
                raise Errore("Lo zip e' venuto incompleto: non l'ho tenuto.")
        os.rename(provvisorio, z)
    except OSError as exc:
        raise Errore("Non compresso: " + _spiega(exc, primo)) from exc
    finally:
        provvisorio.unlink(missing_ok=True)
    _segna({"che": "copia", "coppie": [("", str(z))], "nuove": [], "detto": f"creato {bella(z)}"})
    return {"testo": f"Creato {bella(z)}: {len(dentro)} file, {_peso(z.stat().st_size)}, controllato. Gli originali sono ancora al loro posto.", "quanti": len(dentro), "in": bella(z.parent), "file": [z.name], "no": 0}


def estrai(a: dict) -> dict:
    z = _uno(a)
    if not zipfile.is_zipfile(z):
        raise Errore(f"«{z.name}» non e' uno zip che so aprire: aprilo con pc_apri.")
    detto = str(a.get("in") or "").strip()
    with zipfile.ZipFile(z) as f:
        voci = [i for i in f.infolist() if not i.is_dir()]
        peso = sum(i.file_size for i in voci)
        if len(voci) > 50_000 or peso > MASSIMO_ZIP or shutil.disk_usage(z.parent).free < peso * 1.05:
            raise Errore(f"«{z.name}» aperto sarebbe {_peso(peso)} in {len(voci)} file: troppo.")
        if any(i.flag_bits & 0x1 for i in voci):
            raise Errore(f"«{z.name}» e' protetto da una password: lo apre l'utente.")
        dove = _libero(cartella(detto, creare=True) / z.stem if detto else z.parent / z.stem)
        if a.get("prova"):
            return _anteprima("Estrarre", [z], altro=f"«{z.name}» ({len(voci)} file) in {bella(dove)}")
        nuove, base, fine = _crea(dove), dove.resolve(), time.monotonic() + TEMPO_ZIP
        try:
            for i in voci:
                if time.monotonic() > fine:
                    raise Errore("Ci vuole troppo: aprilo con Esplora file.")
                q = (dove / i.filename.replace("\\", "/")).resolve()
                if base not in q.parents:  # un nome che uscirebbe dalla cartella («../../»)
                    raise Errore(f"«{z.name}» ha dentro file che vogliono finire fuori dalla sua cartella: non lo apro.")
                q.parent.mkdir(parents=True, exist_ok=True)
                with f.open(i) as da, open(q, "wb") as verso:
                    shutil.copyfileobj(da, verso, 1 << 20)
        except (OSError, zipfile.BadZipFile, RuntimeError, Errore) as exc:
            shutil.rmtree(dove, ignore_errors=True)
            raise exc if isinstance(exc, Errore) else Errore(f"«{z.name}» e' rovinato o non si apre: non ho lasciato niente a meta'.") from exc
    _segna({"che": "copia", "coppie": [("", str(dove))], "nuove": [str(x) for x in nuove if x != dove], "detto": f"estratto {z.name}"})
    return {"testo": f"Estratti {len(voci)} file in {bella(dove)}: {_pochi(dove)}. Lo zip e' ancora al suo posto.", "quanti": len(voci), "in": bella(dove), "file": [dove.name], "no": 0}


def _nel_cestino(p: Path) -> None:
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
        return
    from .strato import SU_LINUX
    comando = ["gio", "trash", "--", str(p)] if SU_LINUX else ["osascript", "-e", "on run a", "-e", "tell application \"Finder\" to delete (POSIX file (item 1 of a) as alias)", "-e", "end run", str(p)]
    fatto = subprocess.run(comando, capture_output=True, text=True, timeout=30)
    if fatto.returncode or os.path.lexists(p):
        raise OSError(fatto.returncode or 1, (fatto.stderr or "il cestino non l'ha preso").strip()[:160])


def cestina(a: dict) -> dict:
    quali = _quali(a, cambiare=True)
    _stona(quali, a)
    if a.get("prova"):
        return _anteprima("Mettere nel cestino", quali)
    fatti, no = [], []
    for p in quali:
        try:
            _nel_cestino(p)
            fatti.append(p.name)
        except (OSError, subprocess.TimeoutExpired) as exc:
            no.append(_spiega(exc, p) if isinstance(exc, OSError) else f"«{p.name}»: il cestino non risponde.")
    if fatti:
        _segna({"che": "cestino", "coppie": [], "nuove": [], "detto": f"{len(fatti)} file nel cestino"})
    return {"testo": (f"Nel cestino: {len(fatti)}, controllato. {_elenco(fatti)}. Si possono riprendere aprendo il Cestino («Ripristina»)." if fatti else "Niente di fatto.")
            + (f" NON riusciti {len(no)}: " + " ".join(no[:8]) if no else ""), "quanti": len(fatti), "in": "Cestino", "file": fatti, "no": len(no)}


def scrivi(a: dict) -> dict:
    """Un file di testo nuovo, dove vuole l'utente. Se c'e' gia' non si tocca: quello nuovo si chiama «nome (2)», o il vecchio va nel cestino se l'utente vuole sostituirlo."""
    detto = [a["file"]] if isinstance(a.get("file"), str) else list(a.get("file") or [])
    if len(detto) != 1 or not str(detto[0]).strip():
        raise Errore("Di' il nome del file da scrivere, es. «Desktop/spesa.txt».")
    t, testo = str(detto[0]).strip().strip("\"'«»"), str(a.get("testo") or "")
    if not testo.strip():
        raise Errore("Manca il testo da scrivere.")
    p = _percorso(t)
    if p is None:
        p = cartella(a.get("cartella") or "Desktop") / t
    p = p.with_name(_nome_buono(p.name))
    if not re.search(r"\.[A-Za-z0-9]{1,5}$", p.name):
        p = p.with_name(p.name + ".txt")
    if p.suffix.lower() not in _TESTI:
        raise Errore(f"Un file {p.suffix} non e' un file di testo: per Word, Excel o PDF usa lo strumento dei documenti, o il programma.")
    _si_puo(p)
    if not p.parent.is_dir() and not p.parent.parent.is_dir():
        raise Errore(f"{bella(p.parent)} non c'e'.")
    c_era, sostituisci = p.exists(), str(a.get("sostituisci")).lower() in ("true", "si", "sì", "1")
    if a.get("prova"):
        return _anteprima("Scrivere", [p], altro=f"«{p.name}» in {bella(p.parent)}" + (" al posto di quello che c'e' (va nel cestino)" if c_era and sostituisci else ""))
    nuove = _crea(p.parent)
    if c_era and sostituisci:
        try:
            _nel_cestino(p)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise Errore(f"Quello che c'era non si lascia togliere: «{p.name}» forse e' aperto. Non ho scritto niente.") from exc
    q = _libero(p)
    with open(q, "w", encoding="utf-8-sig" if WINDOWS and q.suffix.lower() == ".csv" else "utf-8", newline="\r\n" if WINDOWS else "\n") as f:
        f.write(testo.replace("\r\n", "\n"))
    _segna({"che": "copia", "coppie": [("", str(q))], "nuove": [str(x) for x in nuove], "detto": f"scritto {bella(q)}"})
    return {"testo": f"Scritto {bella(q)} ({len(testo)} caratteri), controllato." + (f" «{p.name}» c'era gia' e non l'ho toccato: il nuovo si chiama «{q.name}»." if q != p else " Quello di prima e' nel cestino." if c_era else ""),
            "quanti": 1, "in": bella(q.parent), "file": [q.name], "no": 0}


def crea_cartella(a: dict) -> dict:
    d = cartella(a.get("in") or a.get("cartella") or a.get("file") if isinstance(a.get("in") or a.get("cartella") or a.get("file"), str) else (a.get("file") or [""])[0], creare=True)
    if d.is_dir():
        return {"testo": f"{bella(d)} c'era gia'.", "quanti": 0, "in": bella(d.parent), "file": [d.name], "no": 0}
    if a.get("prova"):
        return _anteprima("Creare", [d], altro=f"la cartella «{d.name}» in {bella(d.parent)}")
    nuove = _crea(d)
    _segna({"che": "sposta", "coppie": [], "nuove": [str(x) for x in nuove], "detto": f"creata {bella(d)}"})
    return {"testo": f"Creata la cartella {bella(d)}, controllato.", "quanti": 1, "in": bella(d.parent), "file": [d.name], "no": 0}


def annulla(a: dict) -> dict:
    """L'ultima cosa fatta in questa chat torna com'era: i file al loro posto e col loro nome; quello che Jack aveva creato va nel cestino."""
    fatti = _FATTI.get(insieme.chat_adesso() or "") or []
    if not fatti:
        raise Errore("In questa chat non ho spostato ne' rinominato niente da rimettere a posto.")
    u = fatti[-1]
    if u["che"] == "cestino":
        raise Errore("L'ultima cosa e' stata mettere dei file nel cestino: per riprenderli apri il Cestino (pc_apri «Cestino») e scegli «Ripristina».")
    if a.get("prova"):
        return {"prova": True, "quanti": len(u["coppie"]) or 1, "testo": f"Tornare indietro: {u['detto']}"}
    rimessi, no = 0, []
    if u["che"] == "rinomina":
        segno = f"~jack{int(time.time() * 1000) % 10 ** 8}"
        meta = []
        for i, (da, verso) in enumerate(u["coppie"]):
            q = Path(verso)
            if q.exists():
                t = q.with_name(f"{segno}-{i}{q.suffix}")
                os.rename(q, t)
                meta.append((t, Path(da)))
            else:
                no.append(f"«{q.name}» non c'e' piu'.")
        for t, p in meta:
            os.rename(t, _libero(p))
            rimessi += 1
    else:
        for da, verso in reversed(u["coppie"]):
            p, q = Path(da) if da else None, Path(verso)
            if not q.exists():
                no.append(f"«{q.name}» non c'e' piu'.")
                continue
            try:
                if u["che"] == "sposta" and p is not None:
                    p.parent.mkdir(parents=True, exist_ok=True)
                    _muovi(q, _libero(p))
                else:
                    _nel_cestino(q)
                rimessi += 1
            except (OSError, subprocess.TimeoutExpired) as exc:
                no.append(_spiega(exc, q) if isinstance(exc, OSError) else f"«{q.name}»: non risponde.")
    for d in sorted(u["nuove"], key=len, reverse=True):
        with_niente = Path(d)
        if with_niente.is_dir() and not any(with_niente.iterdir()):
            with_niente.rmdir()
    fatti.pop()
    return {"testo": f"Tornato com'era: {u['detto']} (rimessi {rimessi})." + (f" NON riusciti {len(no)}: " + " ".join(no[:8]) if no else ""), "quanti": rimessi, "in": "", "file": [], "no": len(no)}


def stampa(a: dict) -> dict:
    from . import stampa as da_stampare
    return da_stampare.stampa(a)


AZIONI = {"elenca": elenca, "cerca": cerca, "leggi": leggi, "stampa": stampa, "sposta": sposta, "copia": lambda a: sposta(a, copia=True), "rinomina": rinomina, "comprimi": comprimi, "estrai": estrai, "cestina": cestina,
          "scrivi": scrivi, "crea_cartella": crea_cartella, "annulla": annulla}


def esegui(a: dict) -> dict:
    from . import pc_strumenti
    fai = AZIONI.get(str(a.get("azione") or ""))
    if not fai:
        return {"ok": False, "errore": "Azione sconosciuta: " + ", ".join(AZIONI) + "."}
    try:
        return {"ok": True, **fai(a)}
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
        if not p.exists() and not scritto_intero:
            raise Errore(f"{bella(p)} non c'e'." + (f" In {bella(p.parent)} ci sono: {_pochi(p.parent)}." if p.parent.is_dir() else ""))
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
