"""Su che computer sta Jack, e che cosa li' funziona davvero (23/12/2026).

Un sistema nuovo (Windows 12, il prossimo macOS, un Linux mai visto) non si riconosce da un elenco di versioni scritto prima che uscisse: si
prova. La prima volta, e ogni volta che il sistema cambia, Jack fa in silenzio quello che gli serve: una foto dello schermo, i pulsanti della
finestra, le scritte di un'immagine fatta apposta, gli appunti. Quello che non va lo sa prima di cominciare e parte dalla strada che va.
Non apre niente, non muove il mouse, non batte tasti, e non salva niente di quello che vede: solo «va» o «non va».
"""
from __future__ import annotations

import json
import os
import platform
import re
import sys
import threading
import time

# Fin dove si e' provato davvero (scripts/pc_finti): oltre, Jack non da' per buono quello che sa a memoria. Windows si conta in build.
PROVATI = {"windows": 26200, "mac": 26}
_VISTO: dict = {}
_CHIAVE = threading.Lock()
_DETTO: set[str] = set()   # le chat a cui, in questa richiesta, si e' gia' detto com'e' questo computer


class _NonSiSa(Exception):
    """Adesso non si puo' provare senza disturbare l'utente (un permesso ancora da dare)."""


_LINGUE = {"it": "italiano", "en": "inglese", "fr": "francese", "de": "tedesco", "es": "spagnolo", "pt": "portoghese", "nl": "olandese", "pl": "polacco",
           "ro": "rumeno", "ru": "russo", "uk": "ucraino", "tr": "turco", "ar": "arabo", "zh": "cinese", "ja": "giapponese", "ko": "coreano",
           "el": "greco", "sv": "svedese", "da": "danese", "fi": "finlandese", "cs": "ceco", "hu": "ungherese", "sq": "albanese", "hr": "croato"}


# ------------------------------------------------------------------ come si chiama

def _windows() -> tuple[str, int]:
    """Il nome che gli da' Windows stesso («Windows 11 Home»): uno nuovo si chiama da solo col suo."""
    import ctypes
    build = sys.getwindowsversion().build
    try:
        w = ctypes.WinDLL("winbrand")
        w.BrandingFormatString.argtypes, w.BrandingFormatString.restype = [ctypes.c_wchar_p], ctypes.c_void_p
        nome = ctypes.wstring_at(w.BrandingFormatString("%WINDOWS_LONG%"))
    except (AttributeError, OSError, ValueError):
        nome = ""
    return (nome if nome.startswith("Windows") else f"Windows {platform.release()}"), build


def _mac() -> tuple[str, int]:
    versione = platform.mac_ver()[0] or "?"
    return f"macOS {versione} ({'Apple' if platform.machine() == 'arm64' else 'Intel'})", int(re.match(r"\d*", versione).group() or 0)


def _linux() -> tuple[str, int]:
    try:
        nome = platform.freedesktop_os_release().get("PRETTY_NAME") or "Linux"
    except (AttributeError, OSError):
        nome = "Linux"
    dove = (os.environ.get("XDG_CURRENT_DESKTOP") or "").split(":")[-1]
    return "Linux " + ", ".join(x for x in (nome.removeprefix("Linux "), dove, os.environ.get("XDG_SESSION_TYPE") or "") if x), 0


def _lingua() -> str:
    """La lingua dei menu: e' quella delle parole da cercare («Salva con nome» o «Save as»)."""
    codice = ""
    try:
        if os.name == "nt":
            import ctypes
            k, b = ctypes.windll.kernel32, ctypes.create_unicode_buffer(90)
            codice = b.value if k.LCIDToLocaleName(k.GetUserDefaultUILanguage(), b, 90, 0) else ""
        elif sys.platform == "darwin":
            import subprocess
            r = subprocess.run(["defaults", "read", "-g", "AppleLanguages"], capture_output=True, text=True, timeout=5)
            codice = (re.search(r"[A-Za-z]{2}(?=[-_\"\s,)])", r.stdout) or [""])[0]
        else:
            codice = os.environ.get("LANGUAGE") or os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or ""
    except Exception:  # noqa: BLE001 - senza lingua si va avanti lo stesso
        pass
    return _LINGUE.get(codice[:2].lower(), "")


def _chi() -> dict:
    """Nome, numero e lingua del sistema: si chiedono una volta sola."""
    if "nome" not in _VISTO:
        try:
            nome, numero = _windows() if os.name == "nt" else _mac() if sys.platform == "darwin" else _linux()
        except Exception:  # noqa: BLE001
            nome, numero = f"{platform.system()} {platform.release()}".strip(), 0
        _VISTO.update(nome=nome, numero=numero, lingua=_lingua())
    return _VISTO


def descrivi() -> str:
    """«Windows 11 Home, in italiano»."""
    c = _chi()
    return c["nome"] + (f", in {c['lingua']}" if c["lingua"] else "")


def breve() -> str:
    """«Windows 11», «macOS 15.2», «Ubuntu 24.04»: quello che si legge nell'app, accanto al nome del PC."""
    nome = _chi()["nome"]
    if nome.startswith("Linux "):
        corto = re.sub(r"(\d+\.\d+)\.\d+", r"\1", nome[6:].split(",")[0]).removesuffix(" LTS")[:40]
        return "Linux " + corto if corto.startswith("Mint") else corto
    return (re.match(r"Windows \d+|macOS [\d.]+", nome) or [nome])[0][:40]


def nuovo() -> bool:
    """Piu' nuovo di quelli su cui Jack e' stato provato?"""
    c = _chi()
    limite = PROVATI.get("windows" if c["nome"].startswith("Windows") else "mac" if c["nome"].startswith("mac") else "", 0)
    return bool(limite and c["numero"] > limite)


# ------------------------------------------------------------------ che cosa funziona

def _prova_foto() -> bool:
    from . import foto
    from .strato import mac
    if mac.SU_MAC and not mac.schermo_permesso():
        raise _NonSiSa  # guardare lo schermo farebbe comparire la domanda del Mac: la fa chi ne ha bisogno davvero
    from . import pc_schermo
    s = foto.schermi()[0]
    if not foto.nera(foto.prendi(s["left"], s["top"], s["width"], s["height"])):
        return True
    if not pc_schermo.finestra_davanti():
        raise _NonSiSa  # niente di aperto: puo' essere nera la scrivania
    return False


def _prova_pulsanti() -> bool:
    from . import elementi
    return elementi.si_legge()


def _prova_scritte() -> bool:
    from PIL import Image, ImageDraw, ImageFont

    from . import pc_testo
    img = Image.new("RGB", (560, 90), "white")
    ImageDraw.Draw(img).text((20, 20), "Buongiorno 2580", fill="black", font=ImageFont.load_default(size=40))
    return any("2580" in riga[0].replace(" ", "") for riga in pc_testo.righe(img))


PROVE = {"foto": _prova_foto, "pulsanti": _prova_pulsanti, "scritte": _prova_scritte}


def _firma() -> str:
    from . import pc_strumenti
    c = _chi()
    return f"{c['nome']}|{c['numero']}|{pc_strumenti.VERSIONE}|{os.environ.get('XDG_SESSION_TYPE') or ''}"


def _file():
    from . import pc_strumenti
    return pc_strumenti.cartella_dati() / "questo_computer.json"


def prova() -> dict:
    """{"foto": True, "pulsanti": True, "scritte": False}: che cosa va su questo computer. Si rifa' quando il sistema cambia; quello che
    non andava si riprova dopo un po': puo' essere stato un permesso che mancava, o il PC bloccato."""
    with _CHIAVE:
        firma, va = _firma(), {k: True for k, v in (_VISTO.get("va") or {}).items() if v}
        if not va:
            try:
                salvato = json.loads(_file().read_text("utf-8"))
                va = {k: True for k, v in salvato["va"].items() if v is True and k in PROVE} if salvato.get("firma") == firma else {}
            except (OSError, ValueError, KeyError, AttributeError):
                pass
        mancano = [k for k in PROVE if k not in va]
        for nome in mancano:
            try:
                va[nome] = bool(PROVE[nome]())
            except _NonSiSa:
                pass
            except Exception:  # noqa: BLE001 - non va, e basta
                va[nome] = False
        _VISTO["provato"] = time.monotonic()
        if mancano:
            try:
                file = _file()
                file.with_suffix(".tmp").write_text(json.dumps({"firma": firma, "va": va, "quando": int(time.time())}), "utf-8")
                os.replace(file.with_suffix(".tmp"), file)
            except OSError:
                pass
        _VISTO["va"] = va
        return va


def prepara(chat: str = "") -> None:
    """All'inizio di una richiesta, in sottofondo: quando Jack arriva al primo gesto lo sa gia'."""
    _DETTO.discard(chat)
    if len(_VISTO.get("va") or {}) < len(PROVE) or not all(_VISTO["va"].values()) and time.monotonic() - _VISTO["provato"] > 60:
        threading.Thread(target=prova, name="jack-questo-computer", daemon=True).start()


_SENZA = {
    "foto": "la foto dello schermo non viene: lavora con pc_elementi e coi nomi dei pulsanti, pc_leggi_schermo e pc_guarda_schermo non servono",
    "pulsanti": "i nomi dei pulsanti non si leggono: usa pc_leggi_schermo e clicca le scritte col loro nome (pc_clicca_elemento le trova anche "
                "nell'immagine), e la tastiera",
    "scritte": "le scritte dentro le immagini non si leggono: usa pc_elementi, e pc_guarda_schermo dove non basta",
}


def racconta(chat: str) -> str:
    """Al primo gesto di una richiesta: che computer e', in che lingua sono i menu, e se c'e' qualcosa che qui non va."""
    if chat in _DETTO or "nome" not in _VISTO:
        return ""
    righe = [descrivi()]
    if nuovo():
        righe.append("e' piu' nuovo dei sistemi che conosci: menu, impostazioni e pulsanti possono avere un altro posto o un altro nome. Non andare a "
                     "memoria: leggi quello che c'e', usa la ricerca e «cerca», e controlla ogni passo")
    righe += [_SENZA[k] for k, va in (_VISTO.get("va") or {}).items() if not va]
    if len(_DETTO) > 300:
        _DETTO.clear()
    _DETTO.add(chat)
    return "\n\nQUESTO COMPUTER: " + "; ".join(righe) + "."
