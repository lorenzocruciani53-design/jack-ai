"""Jack Code sul PC: cosa Jack puo' fare sui file di un computer collegato.

Gira SUL PC dell'utente: dentro Jack.exe e nell'app di Jack sul PC (app/agente_pc.py), oppure
direttamente nel server quando il server e' il PC stesso (JACK_PERSONALE=1). Mai sul server
pubblico: li' non ci sono file dell'utente.

Regole, controllate qui (sul PC) e non solo dal server:
- si lavora solo dentro la cartella scelta per la sessione (niente percorsi che ne escono, anche
  con i collegamenti simbolici); la cartella non puo' essere la radice di un disco, la cartella
  utente intera o una cartella di sistema;
- i file con chiavi e password (.env, chiavi private...) non si leggono e non si scrivono;
- prima di riscrivere o eliminare un file se ne fa una copia (si puo' sempre tornare indietro);
  eliminare vuol dire spostare tra le copie, mai cancellare per sempre.

Solo libreria standard: questo file finisce anche dentro Jack.exe. Lo schermo, il mouse e la
tastiera (azioni «schermo_*») stanno in app/pc_schermo.py, che usa mss, Pillow e pyautogui.
"""
from __future__ import annotations

import base64
import contextlib
import difflib
import fnmatch
import hashlib
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

VERSIONE = "10"  # 2: anteprima e modifiche; 3: schermo (Jack e telefono), editor (voci, avvia); 4: spazio;
#                 5: impostazioni del PC (luminosita', volume...) e comandi fuori dalla cartella;
#                 6: finestre gia' aperte, profili del browser, input ai programmi;
#                 7: app trovate come una persona (dove_app), elenco aggiornato dopo ogni azione, testi e campi
#                 8: il browser di Jack (pc_browser: browser_*), le mani con le loro finestre e frecce
#                 9: accendere un altro PC di casa (sveglia, app/pc_rete.py)
#                 10: chiudere davvero un'app, un sito o una finestra (schermo_chiudi, app/pc_chiudi.py); volume letto
#                     e riletto (app/pc_audio.py)
MAX_LETTURA = 400_000        # byte: oltre si legge a pezzi (righe da/a)
MAX_SCRITTURA = 2_000_000
MAX_USCITA = 20_000          # caratteri dell'uscita di un comando
MAX_ANTEPRIMA = 6_000_000    # byte di un file mostrato nell'anteprima
MAX_DIFF = 400_000           # byte oltre i quali non si confrontano le versioni
TEMPO_COMANDO = 120          # secondi massimi per un comando
IGNORATE = {".git", "node_modules", "__pycache__", ".venv", "venv", "env", ".mypy_cache", ".pytest_cache",
            "dist", "build", ".next", ".nuxt", ".idea", ".vs", ".gradle", "target", ".tox", ".cache"}
# File con chiavi e password: Jack non li legge (finirebbero al servizio di intelligenza artificiale)
# e non li scrive. Li gestisce l'utente a mano.
SEGRETI = [".env", ".env.*", "*.pem", "*.key", "*.pfx", "*.p12", "id_rsa*", "id_ed25519*", "id_ecdsa*",
           "*.keystore", "*.jks", "credentials*.json", "service-account*.json", ".npmrc", ".pypirc",
           ".netrc", ".git-credentials", "secrets.*", "*.kdbx"]
ESEMPI_PERMESSI = (".env.example", ".env.sample", ".env.template", ".env.dist")


class ErrorePC(Exception):
    """Un problema da spiegare all'utente (o a Jack) cosi' com'e'."""


# ------------------------------------------------------------------ dove

def cartella_dati() -> Path:
    scelta = os.environ.get("JACK_PC_DATI")
    if scelta:
        return Path(scelta)
    base = os.environ.get("LOCALAPPDATA") if os.name == "nt" else None
    return (Path(base) / "Jack") if base else (Path.home() / ".jack")


def _casa() -> Path:
    return Path.home().resolve()


def _di_sistema(p: Path) -> bool:
    if os.name == "nt":
        vietate = [os.environ.get(v) for v in ("SystemRoot", "ProgramFiles", "ProgramFiles(x86)", "ProgramData", "APPDATA", "LOCALAPPDATA")]
    else:
        vietate = ["/bin", "/sbin", "/usr", "/etc", "/boot", "/dev", "/proc", "/sys", "/lib", "/lib64", "/var", "/System", "/Library"]
    for v in vietate:
        if not v:
            continue
        try:
            base = Path(v).resolve()
        except OSError:
            continue
        if p == base or base in p.parents:
            return True
    return False


def radice_valida(cartella: str) -> Path:
    """La cartella di lavoro di una sessione, controllata."""
    if not cartella or not str(cartella).strip():
        raise ErrorePC("Scegli una cartella in cui lavorare.")
    try:
        p = Path(os.path.expanduser(str(cartella).strip())).resolve()
    except OSError:
        raise ErrorePC("Cartella non valida.") from None
    if not p.is_absolute() or not p.exists():
        raise ErrorePC(f"La cartella {cartella} non esiste su questo computer.")
    if not p.is_dir():
        raise ErrorePC(f"{cartella} non e' una cartella.")
    if p.parent == p:
        raise ErrorePC("Non posso lavorare su un disco intero: scegli una cartella di progetto.")
    casa = _casa()
    if p == casa or p in casa.parents:  # anche C:\Users (o /Users): da li' si arriva a tutti gli utenti del PC
        raise ErrorePC("Non posso lavorare sulla cartella utente intera: scegline una dentro (per esempio un progetto).")
    # Chiavi, programmi e impostazioni dell'utente: non sono cartelle di progetto.
    riservate = [casa / n for n in (".ssh", ".aws", ".gnupg", ".config", "AppData", "Library")]
    if any(p == r or r in p.parents for r in riservate):
        raise ErrorePC("Questa cartella contiene chiavi o impostazioni dei programmi: scegli una cartella di progetto.")
    if _di_sistema(p):
        raise ErrorePC("Questa e' una cartella di sistema: scegli una cartella di progetto.")
    return p


def _segreto(nome: str) -> bool:
    n = nome.lower()
    if n in ESEMPI_PERMESSI:
        return False
    return any(fnmatch.fnmatch(n, m) for m in SEGRETI)


def risolvi(radice: Path, percorso: str, deve_esistere: bool = True) -> Path:
    testo = str(percorso or "").strip().replace("\\", "/")
    if testo in ("", ".", "./"):
        p = radice
    else:
        candidato = Path(testo)
        p = (candidato if candidato.is_absolute() else radice / candidato).resolve()
    if p != radice and radice not in p.parents:
        raise ErrorePC(f"{percorso} e' fuori dalla cartella della sessione: li' non posso andare.")
    if deve_esistere and not p.exists():
        raise ErrorePC(f"{_relativo(radice, p)} non esiste.")
    if p != radice and _segreto(p.name):
        raise ErrorePC(f"{p.name} contiene chiavi o password: per sicurezza non lo apro e non lo modifico. "
                       "Se serve, chiedi all'utente di cambiarlo lui.")
    return p


def _relativo(radice: Path, p: Path) -> str:
    try:
        r = p.relative_to(radice).as_posix()
    except ValueError:
        return str(p)
    return r or "."


def _dim(n: int) -> str:
    for unita in ("B", "KB", "MB", "GB"):
        if n < 1024 or unita == "GB":
            return f"{n:.0f} {unita}" if unita == "B" else f"{n:.1f} {unita}"
        n /= 1024
    return str(n)


# ------------------------------------------------------------------ informazioni e cartelle

def info() -> dict:
    return {"nome": socket.gethostname(), "sistema": f"{platform.system()} {platform.release()}".strip(),
            "casa": str(_casa()), "versione": VERSIONE}


def scorciatoie() -> list[dict]:
    casa = _casa()
    voci = []
    # Con OneDrive il Desktop e i Documenti veri stanno dentro OneDrive (quelli in casa restano vuoti).
    onedrive = [Path(v) for v in (os.environ.get("OneDrive"), os.environ.get("OneDriveConsumer")) if v] + [casa / "OneDrive"]
    for nome, sotto in (("Desktop", ["Desktop", "Scrivania"]), ("Documenti", ["Documents", "Documenti"]),
                        ("Download", ["Downloads"]), ("Progetti", ["source/repos", "Projects", "projects", "dev", "code"])):
        candidati = [od / s for od in onedrive for s in sotto if nome in ("Desktop", "Documenti")] + [casa / s for s in sotto]
        for p in candidati:
            if p.is_dir():
                voci.append({"nome": nome, "percorso": str(p)})
                break
    if os.name == "nt":
        for lettera in "CDEFGH":
            d = Path(f"{lettera}:\\")
            if d.exists():
                voci.append({"nome": f"Disco {lettera}:", "percorso": str(d)})
    else:
        voci.append({"nome": "Cartella utente", "percorso": str(casa)})
    return voci


def _documenti() -> Path:
    casa = _casa()
    onedrive = [Path(v) for v in (os.environ.get("OneDrive"), os.environ.get("OneDriveConsumer")) if v] + [casa / "OneDrive"]
    for p in [od / s for od in onedrive for s in ("Documents", "Documenti")] + [casa / "Documents", casa / "Documenti"]:
        if p.is_dir():
            return p
    return casa


def spazio(nome: str) -> dict:
    """Lo spazio di Jack Code per una sessione o un progetto senza una cartella scelta: una cartella
    tutta sua in Documenti\\Jack Code, dove Jack scrive e avvia i file (nel menu non la vedi)."""
    pulito = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', " ", str(nome or "")).strip(" .")
    pulito = re.sub(r"\s+", " ", pulito)[:40].strip(" .") or "Sessione"
    base = _documenti() / "Jack Code"
    p, n = base / pulito, 2
    while p.exists():
        p, n = base / f"{pulito} {n}", n + 1
    p.mkdir(parents=True)
    return {"percorso": str(p.resolve())}


def cartelle(percorso: str = "") -> dict:
    """Per scegliere la cartella di una sessione: solo i nomi delle sottocartelle, mai i file."""
    if not percorso:
        return {"percorso": "", "su": None, "cartelle": scorciatoie(), "valida": False, "motivo": ""}
    try:
        p = Path(os.path.expanduser(percorso)).resolve()
    except OSError:
        raise ErrorePC("Cartella non valida.") from None
    if not p.is_dir():
        raise ErrorePC("Cartella non trovata.")
    voci = []
    try:
        for f in sorted(p.iterdir(), key=lambda x: x.name.lower()):
            if len(voci) >= 400:
                break
            try:
                if f.is_dir() and not f.name.startswith(("$", ".")) and f.name not in ("System Volume Information",):
                    voci.append({"nome": f.name, "percorso": str(f)})
            except OSError:
                continue
    except PermissionError:
        raise ErrorePC("Non ho il permesso di aprire questa cartella.") from None
    try:
        radice_valida(str(p))
        valida, motivo = True, ""
    except ErrorePC as exc:
        valida, motivo = False, str(exc)
    progetto = any((p / segno).exists() for segno in (".git", "package.json", "pyproject.toml", "requirements.txt", "index.html"))
    return {"percorso": str(p), "su": (str(p.parent) if p.parent != p else ""), "cartelle": voci,
            "valida": valida, "motivo": motivo, "progetto": progetto}


# ------------------------------------------------------------------ lettura

def schema(radice: Path, massimo: int = 120) -> str:
    """Un colpo d'occhio sulla cartella (per le istruzioni di Jack): cartelle e file principali."""
    righe: list[str] = []

    def giro(cartella: Path, livello: int) -> None:
        try:
            voci = sorted(cartella.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
        except OSError:
            return
        for f in voci:
            if len(righe) >= massimo:
                return
            rientro = "  " * livello
            if f.is_dir():
                if f.name in IGNORATE or f.name.startswith("."):
                    if f.name == ".git":
                        continue
                    righe.append(f"{rientro}{f.name}/ (…)")
                    continue
                righe.append(f"{rientro}{f.name}/")
                if livello < 1:
                    giro(f, livello + 1)
            else:
                try:
                    righe.append(f"{rientro}{f.name} ({_dim(f.stat().st_size)})")
                except OSError:
                    righe.append(f"{rientro}{f.name}")

    giro(radice, 0)
    if len(righe) >= massimo:
        righe.append("… (altri file: usa elenca_cartella)")
    return "\n".join(righe) or "(cartella vuota)"


def elenca(radice: Path, percorso: str = "") -> str:
    p = risolvi(radice, percorso)
    if not p.is_dir():
        raise ErrorePC(f"{_relativo(radice, p)} e' un file, non una cartella.")
    righe = []
    for f in sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))[:500]:
        try:
            if f.is_dir():
                righe.append(f"{f.name}/" + (" (ignorata nelle ricerche)" if f.name in IGNORATE else ""))
            else:
                righe.append(f"{f.name}  {_dim(f.stat().st_size)}" + ("  [chiavi: non apribile]" if _segreto(f.name) else ""))
        except OSError:
            continue
    return f"{_relativo(radice, p)}/\n" + ("\n".join(righe) or "(vuota)")


def voci(radice: Path, percorso: str = "") -> list[dict]:
    """Il contenuto di una cartella per l'editor: prima le cartelle, poi i file."""
    p = risolvi(radice, percorso)
    if not p.is_dir():
        raise ErrorePC(f"{_relativo(radice, p)} e' un file, non una cartella.")
    out = []
    for f in sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))[:1000]:
        try:
            cartella = f.is_dir()
            out.append({"nome": f.name, "percorso": _relativo(radice, f), "cartella": cartella,
                        "dim": 0 if cartella else f.stat().st_size, "segreto": _segreto(f.name),
                        "ignorata": cartella and f.name in IGNORATE})
        except OSError:
            continue
    return out


def _testo_di(p: Path) -> tuple[str, bool]:
    dati = p.read_bytes()
    if b"\x00" in dati[:8000]:
        raise ErrorePC(f"{p.name} non e' un file di testo.")
    for codifica in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            testo = dati.decode(codifica)
            break
        except UnicodeDecodeError:
            continue
    crlf = "\r\n" in testo
    return testo.replace("\r\n", "\n"), crlf


def leggi(radice: Path, percorso: str, da: int = 0, a: int = 0) -> str:
    p = risolvi(radice, percorso)
    if p.is_dir():
        return elenca(radice, percorso)
    if p.stat().st_size > MAX_LETTURA * 10:
        raise ErrorePC(f"{p.name} e' troppo grande ({_dim(p.stat().st_size)}).")
    testo, _ = _testo_di(p)
    righe = testo.split("\n")
    if len(righe) > 1 and righe[-1] == "":  # l'a capo finale non e' una riga in piu' («37 righe», non 38)
        righe.pop()
    inizio = max(1, int(da or 1))
    fine = min(len(righe), int(a or len(righe)))
    pezzo = righe[inizio - 1:fine]
    numerato = "\n".join(f"{inizio + i:>5}| {r}" for i, r in enumerate(pezzo))
    if len(numerato) > MAX_LETTURA:
        numerato = numerato[:MAX_LETTURA] + "\n… (troppo lungo: leggi il resto indicando le righe da/a)"
    return (f"{_relativo(radice, p)} ({len(righe)} righe; i numeri a sinistra NON fanno parte del file)"
            + (f", righe {inizio}-{fine}" if (inizio > 1 or fine < len(righe)) else "") + f":\n{numerato}")


def cerca_file(radice: Path, nome: str) -> str:
    modello = (nome or "").strip().lower()
    if not modello:
        raise ErrorePC("Dimmi cosa cercare.")
    if not any(c in modello for c in "*?["):
        modello = f"*{modello}*"
    trovati = []
    for cartella, sotto, files in os.walk(radice):
        sotto[:] = [s for s in sotto if s not in IGNORATE and not s.startswith(".")]
        for f in sotto + files:
            if fnmatch.fnmatch(f.lower(), modello):
                trovati.append(_relativo(radice, Path(cartella) / f) + ("/" if f in sotto else ""))
                if len(trovati) >= 200:
                    return "\n".join(trovati) + "\n… (altri risultati: restringi la ricerca)"
    return "\n".join(trovati) or "Nessun file trovato."


def cerca_testo(radice: Path, testo: str, estensione: str = "") -> str:
    cercato = (testo or "").strip()
    if not cercato:
        raise ErrorePC("Dimmi cosa cercare.")
    minuscolo = cercato.lower()
    est = (estensione or "").strip().lower().lstrip("*").lstrip(".")
    risultati, letti = [], 0
    for cartella, sotto, files in os.walk(radice):
        sotto[:] = [s for s in sotto if s not in IGNORATE and not s.startswith(".")]
        for f in files:
            if est and not f.lower().endswith("." + est):
                continue
            if _segreto(f):
                continue
            p = Path(cartella) / f
            try:
                if p.stat().st_size > 1_000_000:
                    continue
                dati = p.read_bytes()
            except OSError:
                continue
            if b"\x00" in dati[:4000]:
                continue
            letti += 1
            for n, riga in enumerate(dati.decode("utf-8", "replace").splitlines(), 1):
                if minuscolo in riga.lower():
                    risultati.append(f"{_relativo(radice, p)}:{n}: {riga.strip()[:200]}")
                    if len(risultati) >= 150:
                        return "\n".join(risultati) + "\n… (altri risultati: restringi la ricerca)"
            if letti > 5000:
                break
    return "\n".join(risultati) or "Nessun risultato."


# ------------------------------------------------------------------ copie di sicurezza

def _cartella_copie(radice: Path) -> Path:
    chiave = hashlib.sha1(str(radice).lower().encode()).hexdigest()[:12]
    return cartella_dati() / "copie" / f"{radice.name}-{chiave}"


def _registro(radice: Path) -> Path:
    return _cartella_copie(radice) / "registro.jsonl"


def _annota(radice: Path, percorso: str, copia: str | None, azione: str) -> None:
    reg = _registro(radice)
    reg.parent.mkdir(parents=True, exist_ok=True)
    with reg.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"t": time.time(), "percorso": percorso, "copia": copia, "azione": azione}, ensure_ascii=False) + "\n")


def _copia(radice: Path, p: Path, sposta: bool = False) -> str | None:
    if not p.exists():
        return None
    dest = _cartella_copie(radice) / time.strftime("%Y%m%d-%H%M%S") / _relativo(radice, p)
    n = 1
    while dest.exists():
        dest = dest.with_name(f"{dest.stem}.{n}{dest.suffix}")
        n += 1
    dest.parent.mkdir(parents=True, exist_ok=True)
    if sposta:
        shutil.move(str(p), str(dest))
    else:
        shutil.copy2(p, dest)
    return str(dest)


# ------------------------------------------------------------------ modifica

def _scrivi_atomico(p: Path, testo: str, crlf: bool) -> None:
    if crlf:
        testo = testo.replace("\r\n", "\n").replace("\n", "\r\n")
    p.parent.mkdir(parents=True, exist_ok=True)
    temp = p.with_name(f".{p.name}.jack-tmp")
    temp.write_text(testo, encoding="utf-8", newline="")
    os.replace(temp, p)


def scrivi(radice: Path, percorso: str, contenuto: str) -> dict:
    p = risolvi(radice, percorso, deve_esistere=False)
    if p == radice or (p.exists() and p.is_dir()):
        raise ErrorePC("Serve il percorso di un file, non di una cartella.")
    if len(contenuto.encode("utf-8")) > MAX_SCRITTURA:
        raise ErrorePC("Contenuto troppo grande per un file solo.")
    nuovo = not p.exists()
    crlf = False
    if not nuovo:
        _, crlf = _testo_di(p)
    copia = _copia(radice, p)
    _scrivi_atomico(p, contenuto, crlf)
    rel = _relativo(radice, p)
    _annota(radice, rel, copia, "crea" if nuovo else "riscrivi")
    return {"percorso": rel, "nuovo": nuovo, "righe": contenuto.count("\n") + 1}


def modifica(radice: Path, percorso: str, vecchio: str, nuovo: str, tutte: bool = False) -> dict:
    p = risolvi(radice, percorso)
    if p.is_dir():
        raise ErrorePC(f"{_relativo(radice, p)} e' una cartella.")
    testo, crlf = _testo_di(p)
    vecchio = (vecchio or "").replace("\r\n", "\n")
    nuovo = (nuovo or "").replace("\r\n", "\n")
    if not vecchio:
        raise ErrorePC("Indica il testo da sostituire.")
    volte = testo.count(vecchio)
    if volte == 0:
        raise ErrorePC("Il testo da sostituire non c'e' nel file: rileggi il file e copialo esatto.")
    if volte > 1 and not tutte:
        raise ErrorePC(f"Il testo compare {volte} volte: allargalo con le righe vicine perche' sia unico.")
    copia = _copia(radice, p)
    risultato = testo.replace(vecchio, nuovo) if tutte else testo.replace(vecchio, nuovo, 1)
    _scrivi_atomico(p, risultato, crlf)
    rel = _relativo(radice, p)
    _annota(radice, rel, copia, "modifica")
    return {"percorso": rel, "righe": risultato.count("\n") + 1, "sostituzioni": volte if tutte else 1}


def elimina(radice: Path, percorso: str) -> dict:
    p = risolvi(radice, percorso)
    if p == radice:
        raise ErrorePC("Non posso eliminare la cartella della sessione.")
    copia = _copia(radice, p, sposta=True)
    rel = _relativo(radice, p)
    _annota(radice, rel, copia, "elimina")
    return {"percorso": rel}


def ripristina(radice: Path, percorso: str) -> dict:
    """Torna alla versione di prima dell'ultima modifica di Jack (anche per un file eliminato).
    Se l'ultima cosa fatta era crearlo, lo toglie (spostandolo tra le copie)."""
    p = risolvi(radice, percorso, deve_esistere=False)
    rel = _relativo(radice, p)
    reg = _registro(radice)
    voci = []
    if reg.exists():
        for riga in reg.read_text(encoding="utf-8").splitlines():
            try:
                v = json.loads(riga)
            except ValueError:
                continue
            if v.get("percorso") == rel and v.get("azione") in ("crea", "riscrivi", "modifica", "elimina"):
                voci.append(v)
    if not voci:
        raise ErrorePC(f"Non ho copie di {rel}: Jack non l'ha mai modificato.")
    ultima = voci[-1]
    if ultima["azione"] == "crea":
        copia_corrente = _copia(radice, p, sposta=True) if p.exists() else None
        _annota(radice, rel, copia_corrente, "annulla")
        return {"percorso": rel, "esito": "tolto (era stato creato da Jack)"}
    copia = Path(ultima.get("copia") or "")
    if not copia.is_file():
        raise ErrorePC(f"La copia di {rel} non c'e' piu'.")
    copia_corrente = _copia(radice, p) if p.exists() else None
    p.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(copia, p)
    _annota(radice, rel, copia_corrente, "annulla")
    return {"percorso": rel, "esito": "tornato com'era prima"}


# ------------------------------------------------------------------ anteprima e modifiche

def grezzo(radice: Path, percorso: str) -> dict:
    """Un file cosi' com'e' (per l'anteprima dei siti accanto alla chat). Una cartella vuol dire
    la sua index.html."""
    p = risolvi(radice, percorso)
    if p.is_dir():
        p = risolvi(radice, _relativo(radice, p / "index.html") if p != radice else "index.html")
    if not p.is_file():
        raise ErrorePC(f"{_relativo(radice, p)} non e' un file.")
    if p.stat().st_size > MAX_ANTEPRIMA:
        raise ErrorePC(f"{p.name} e' troppo grande per l'anteprima ({_dim(p.stat().st_size)}).")
    return {"percorso": _relativo(radice, p), "b64": base64.b64encode(p.read_bytes()).decode("ascii")}


def _voci_registro(radice: Path, da: float = 0.0) -> list[dict]:
    reg = _registro(radice)
    voci = []
    if reg.exists():
        for riga in reg.read_text(encoding="utf-8").splitlines():
            try:
                v = json.loads(riga)
            except ValueError:
                continue
            if isinstance(v, dict) and v.get("percorso") and float(v.get("t") or 0) >= da:
                voci.append(v)
    return voci


def _testo_o_nulla(p: Path | None) -> str | None:
    """Il testo di un file per il confronto; "" se non c'e', None se non si puo' confrontare."""
    if p is None or not p.is_file():
        return ""
    if p.stat().st_size > MAX_DIFF:
        return None
    try:
        return _testo_di(p)[0]
    except ErrorePC:
        return None


def _prima_e_adesso(radice: Path, rel: str, voci: list[dict]) -> tuple[str | None, str | None, Path]:
    """Com'era il file prima della prima modifica di Jack (da `da` in poi) e com'e' adesso."""
    p = risolvi(radice, rel, deve_esistere=False)
    prima = voci[0]
    if prima.get("azione") == "crea":
        base = ""
    else:
        base = _testo_o_nulla(Path(prima["copia"])) if prima.get("copia") else ""
    return base, _testo_o_nulla(p), p


def _righe(testo: str) -> list[str]:
    righe = testo.split("\n") if testo else []
    return righe[:-1] if righe and righe[-1] == "" else righe  # l'a capo finale non e' una riga in piu'


def _conta(base: str, adesso: str) -> tuple[int, int, list[str]]:
    righe = list(difflib.unified_diff(_righe(base), _righe(adesso), lineterm="", n=3))
    piu = sum(1 for r in righe if r.startswith("+") and not r.startswith("+++"))
    meno = sum(1 for r in righe if r.startswith("-") and not r.startswith("---"))
    return piu, meno, righe


def modifiche(radice: Path, da: float = 0.0) -> list[dict]:
    """I file che Jack ha cambiato da `da` (inizio della sessione) in poi, con righe aggiunte e tolte."""
    gruppi: dict[str, list[dict]] = {}
    for v in _voci_registro(radice, da):
        gruppi.setdefault(v["percorso"], []).append(v)
    esito = []
    for rel, voci in gruppi.items():
        try:
            base, adesso, p = _prima_e_adesso(radice, rel, voci)
        except ErrorePC:
            continue
        esiste = p.is_file()
        if base == adesso and base is not None:
            continue  # tornato com'era: nessuna modifica
        stato = "eliminato" if not esiste else ("nuovo" if voci[0].get("azione") == "crea" else "modificato")
        voce = {"percorso": rel, "stato": stato, "quando": voci[-1].get("t"), "volte": len(voci)}
        if base is not None and adesso is not None:
            voce["piu"], voce["meno"], _ = _conta(base, adesso)
        esito.append(voce)
    esito.sort(key=lambda v: -float(v.get("quando") or 0))
    return esito[:100]


def differenze(radice: Path, percorso: str, da: float = 0.0) -> dict:
    rel = _relativo(radice, risolvi(radice, percorso, deve_esistere=False))
    voci = [v for v in _voci_registro(radice, da) if v["percorso"] == rel]
    if not voci:
        raise ErrorePC(f"Jack non ha cambiato {rel} in questa sessione.")
    base, adesso, _ = _prima_e_adesso(radice, rel, voci)
    if base is None or adesso is None:
        return {"percorso": rel, "binario": True, "righe": []}
    piu, meno, righe = _conta(base, adesso)
    return {"percorso": rel, "piu": piu, "meno": meno, "righe": righe[2:3002]}


def riporta(radice: Path, percorso: str, da: float = 0.0) -> dict:
    """Annulla TUTTE le modifiche di Jack a un file da `da` in poi: torna com'era prima (se l'aveva
    creato Jack, lo toglie). Il file di adesso finisce tra le copie, come sempre."""
    p = risolvi(radice, percorso, deve_esistere=False)
    rel = _relativo(radice, p)
    voci = [v for v in _voci_registro(radice, da) if v["percorso"] == rel]
    if not voci:
        raise ErrorePC(f"Jack non ha cambiato {rel} in questa sessione.")
    prima = voci[0]
    if prima.get("azione") == "crea":
        copia_corrente = _copia(radice, p, sposta=True) if p.exists() else None
        _annota(radice, rel, copia_corrente, "annulla")
        return {"percorso": rel, "esito": "tolto (l'aveva creato Jack)"}
    copia = Path(prima.get("copia") or "")
    if not copia.is_file():
        raise ErrorePC(f"La copia di {rel} non c'e' piu'.")
    copia_corrente = _copia(radice, p) if p.exists() else None
    p.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(copia, p)
    _annota(radice, rel, copia_corrente, "annulla")
    return {"percorso": rel, "esito": "tornato com'era all'inizio della sessione"}


# ------------------------------------------------------------------ comandi

def _mai_sul_pc(testo: str, radice: Path | None = None) -> None:
    """Il controllo si rifa' qui, sul PC: anche se il server sbagliasse (o fosse preso da qualcuno), i comandi che
    cancellerebbero un disco, il sistema o tutta la cartella dell'utente non partono mai."""
    from . import permessi_code
    if permessi_code.rischio_comando(testo) == "vietato":
        raise ErrorePC("Bloccato sul PC: questo comando potrebbe cancellare un disco, il sistema o tutta la cartella "
                       "dell'utente.")
    # Solo qui si sanno la cartella vera dell'utente e quella da cui parte il comando: «rd /s /q ..» dato dalla
    # cartella di un progetto, o «del /s /q *» nella cartella utente, cancellerebbero tutto senza nominarla.
    try:
        tutto = radice is not None and permessi_code.cancella_tutto(
            testo, cartella=str(Path(radice).resolve()), casa=str(_casa()))
    except Exception:  # noqa: BLE001 - un controllo in piu' non deve mai impedire i comandi normali
        tutto = False
    if tutto:
        raise ErrorePC("Bloccato sul PC: questo comando cancellerebbe tutta la cartella dell'utente (o una che la "
                       "contiene). Cancella solo la sottocartella che serve.")


def comando(radice: Path, testo: str, secondi: int = 60, ingresso: str = "") -> str:
    testo = (testo or "").strip()
    if not testo:
        raise ErrorePC("Comando vuoto.")
    _mai_sul_pc(testo, radice)
    secondi = max(5, min(int(secondi or 60), TEMPO_COMANDO))
    opzioni: dict = {}
    if os.name == "nt":
        opzioni["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    ambiente = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "NO_COLOR": "1", "CI": "1"}
    inizio = time.time()
    try:
        # «ingresso»: le risposte che l'utente scriverebbe (per provare davvero un programma che chiede input).
        dati = (ingresso if ingresso.endswith("\n") else ingresso + "\n").encode("utf-8") if ingresso else None
        if os.name == "nt":
            opzioni["creationflags"] |= getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x200)
        else:
            opzioni["start_new_session"] = True
        p = subprocess.Popen(testo, shell=True, cwd=str(radice), env=ambiente, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, stdin=subprocess.PIPE if dati else subprocess.DEVNULL, **opzioni)
        _PROCESSI.add(p)
        try:
            out, err = p.communicate(dati, timeout=secondi)
        except subprocess.TimeoutExpired:
            # subprocess.run qui uccideva solo la shell e poi aspettava senza limite i figli (un server, un
            # programma che resta aperto): Jack restava fermo. Si chiude tutto l'albero dei processi.
            _uccidi_albero(p)
            try:
                out, err = p.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                out, err = b"", b""
            uscita = ((out or b"") + (err or b"")).decode("utf-8", "replace")
            return f"Fermato dopo {secondi} secondi (non finiva). Ultima uscita:\n{uscita[-MAX_USCITA:]}"
        finally:
            _PROCESSI.discard(p)
    except OSError as exc:
        raise ErrorePC(f"Il comando non parte: {exc}") from None
    r = subprocess.CompletedProcess(testo, p.returncode, out, err)
    uscita = r.stdout.decode("utf-8", "replace")
    errori = r.stderr.decode("utf-8", "replace")
    tutto = uscita + (("\n[errori]\n" + errori) if errori.strip() else "")
    if len(tutto) > MAX_USCITA:
        tutto = "… (inizio tagliato)\n" + tutto[-MAX_USCITA:]
    return f"Codice di uscita {r.returncode} ({time.time() - inizio:.1f} s).\n{tutto.strip() or '(nessuna uscita)'}"


_PROCESSI: set = set()  # i comandi in corso: «Stop» in chat li chiude (azione «ferma_comandi»)


def ferma_comandi() -> int:
    """Chiude tutti i comandi in corso (e i programmi che hanno avviato). Ritorna quanti."""
    in_corso = list(_PROCESSI)
    for p in in_corso:
        _uccidi_albero(p)
    return len(in_corso)


def _uccidi_albero(p: subprocess.Popen) -> None:
    """Chiude il processo e tutti quelli che ha avviato."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True, timeout=10,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        else:
            import signal
            os.killpg(p.pid, signal.SIGKILL)
    except Exception:  # noqa: BLE001 - gia' finito o non si puo': si prova almeno col processo principale
        pass
    with contextlib.suppress(Exception):
        p.kill()


def avvia(radice: Path, testo: str) -> str:
    """Avvia un programma in una finestra sua (giochi, finestre, server): non si aspetta che finisca.
    L'uscita la vede l'utente in quella finestra (o dal telefono, in «Schermo»)."""
    testo = (testo or "").strip()
    if not testo:
        raise ErrorePC("Comando vuoto.")
    _mai_sul_pc(testo, radice)
    ambiente = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    if os.name == "nt":
        # Una finestra del terminale che resta aperta alla fine, per leggere errori e risultati.
        subprocess.Popen(f'cmd /k "{testo}"', cwd=str(radice), env=ambiente,
                         creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0x10))
    else:
        subprocess.Popen(testo, shell=True, cwd=str(radice), env=ambiente, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return f"Avviato in una finestra a parte: {testo}"


# ------------------------------------------------------------------ impostazioni del PC (pieno controllo)

def _windows() -> bool:
    return os.name == "nt"


def _numero(valore, attuale: int | None = None, passo: int = 10) -> int:
    """«40» -> 40; «+10»/«-10» rispetto ad adesso; «meno»/«piu'» = un passo. Sempre tra 0 e 100."""
    testo = str(valore if valore is not None else "").strip().lower().replace("%", "")
    if testo in ("meno", "giu", "giù", "abbassa", "-"):
        testo = f"-{passo}"
    elif testo in ("piu", "più", "piu'", "su", "alza", "+"):
        testo = f"+{passo}"
    try:
        n = float(testo)
    except ValueError:
        raise ErrorePC("Valore non valido: un numero da 0 a 100, oppure +10 / -10.") from None
    if testo.startswith(("+", "-")):
        n = (attuale if attuale is not None else 50) + n
    return int(max(0, min(100, round(n))))


def _powershell(script: str, secondi: int = 20) -> str:
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], capture_output=True,
                       timeout=secondi, stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode != 0:
        raise ErrorePC((r.stderr.decode("utf-8", "replace").strip().splitlines() or ["non riuscito"])[0][:200])
    return r.stdout.decode("utf-8", "replace").strip()


def _monitor_ddc():
    """Gli schermi esterni che si regolano da Windows (DDC/CI): [(maniglia, minimo, attuale, massimo)]."""
    import ctypes
    from ctypes import wintypes

    class Fisico(ctypes.Structure):
        _fields_ = [("maniglia", wintypes.HANDLE), ("descrizione", wintypes.WCHAR * 128)]

    dxva2, user32 = ctypes.windll.dxva2, ctypes.windll.user32
    trovati = []
    PROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HANDLE, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)

    def ogni(hmon, _hdc, _rect, _lp):
        n = wintypes.DWORD()
        if dxva2.GetNumberOfPhysicalMonitorsFromHMONITOR(hmon, ctypes.byref(n)) and n.value:
            fisici = (Fisico * n.value)()
            if dxva2.GetPhysicalMonitorsFromHMONITOR(hmon, n.value, fisici):
                for f in fisici:
                    lo, ora, hi = wintypes.DWORD(), wintypes.DWORD(), wintypes.DWORD()
                    if dxva2.GetMonitorBrightness(f.maniglia, ctypes.byref(lo), ctypes.byref(ora), ctypes.byref(hi)):
                        trovati.append((f.maniglia, lo.value, ora.value, hi.value))
                    else:
                        dxva2.DestroyPhysicalMonitor(f.maniglia)
        return True

    user32.EnumDisplayMonitors(None, None, PROC(ogni), 0)
    return trovati


def luminosita(valore=None) -> dict:
    """Legge o cambia la luminosita' dello schermo (portatili da Windows; monitor esterni via DDC/CI)."""
    if not _windows():
        raise ErrorePC("Per ora la luminosita' si cambia solo sui PC Windows.")
    try:
        ora = int(_powershell("(Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightness -ErrorAction Stop "
                              "| Select-Object -First 1).CurrentBrightness"))
        interno = True
    except (ErrorePC, ValueError, subprocess.TimeoutExpired):
        interno, ora = False, None
    if interno:
        if valore is None or str(valore).strip() == "":
            return {"testo": f"Luminosita' dello schermo: {ora}%.", "valore": ora}
        nuovo = _numero(valore, ora)
        _powershell("Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightnessMethods -ErrorAction Stop | "
                    f"ForEach-Object {{ Invoke-CimMethod -InputObject $_ -MethodName WmiSetBrightness "
                    f"-Arguments @{{Timeout=[uint32]0; Brightness=[byte]{nuovo}}} | Out-Null }}")
        return {"testo": f"Luminosita' portata da {ora}% a {nuovo}%.", "valore": nuovo}
    import ctypes
    from ctypes import wintypes
    monitor = _monitor_ddc()
    if not monitor:
        raise ErrorePC("Questo schermo non si lascia regolare da Windows (succede con alcuni monitor esterni): "
                       "la luminosita' si cambia dai tasti del monitor.")
    try:
        _m, lo, ora_m, hi = monitor[0]
        ora = round((ora_m - lo) * 100 / max(1, hi - lo))
        if valore is None or str(valore).strip() == "":
            return {"testo": f"Luminosita' dello schermo: {ora}%.", "valore": ora}
        nuovo = _numero(valore, ora)
        for maniglia, lo, _o, hi in monitor:
            ctypes.windll.dxva2.SetMonitorBrightness(maniglia, wintypes.DWORD(lo + round((hi - lo) * nuovo / 100)))
        return {"testo": f"Luminosita' portata da {ora}% a {nuovo}%.", "valore": nuovo}
    finally:
        for maniglia, *_ in monitor:
            ctypes.windll.dxva2.DestroyPhysicalMonitor(maniglia)


def _tasto_media(codice: int, volte: int = 1) -> None:
    import ctypes
    for _ in range(max(0, volte)):
        ctypes.windll.user32.keybd_event(codice, 0, 0, 0)
        ctypes.windll.user32.keybd_event(codice, 0, 2, 0)


_NO = ("no", "off", "0", "false", "spento", "riattiva", "attiva", "acceso", "togli")


def volume(valore=None, muto=None) -> dict:
    """Legge o cambia il volume del PC, e dice quello che si legge dopo (app/pc_audio.py). «muto»: True = silenzia, False =
    riattiva l'audio. Se l'audio di Windows non si lascia leggere, coi tasti multimediali come prima (e allora non si dice
    un numero come se si fosse visto)."""
    if not _windows():
        raise ErrorePC("Per ora il volume si cambia solo sui PC Windows.")
    from . import pc_audio
    try:
        prima, era_muto = pc_audio.leggi()
        if muto is not None:
            if muto == era_muto:
                return {"testo": "L'audio era gia' muto." if muto else f"L'audio era gia' acceso, volume al {prima}%.", "valore": prima}
            ora, e_muto = pc_audio.imposta(muto=bool(muto))
            if e_muto != bool(muto):
                raise ErrorePC("Windows non ha cambiato l'audio: riprova.")
            return {"testo": "Audio silenziato." if e_muto else f"Audio riacceso, volume al {ora}%.", "valore": ora}
        testo = str(valore if valore is not None else "").strip()
        if not testo:
            return {"testo": f"Volume al {prima}%" + (", ma l'audio e' muto." if era_muto else "."), "valore": prima}
        nuovo = _numero(testo, prima)
        ora, e_muto = pc_audio.imposta(nuovo, muto=False if era_muto and nuovo > 0 else None)
        if abs(ora - nuovo) > 2:
            raise ErrorePC(f"Windows non ha cambiato il volume: e' al {ora}%.")
        return {"testo": f"Volume al {ora}%" + (f" (era al {prima}%)" if prima != ora else ", com'era gia'") + ".", "valore": ora}
    except pc_audio.ErroreAudio:
        pass
    if muto is not None:
        _tasto_media(0xAD)  # silenzia / riattiva: un interruttore, com'era prima non si sa
        return {"testo": "Ho premuto il tasto muto: se l'audio era acceso ora e' muto, se era muto ora e' acceso."}
    testo = str(valore if valore is not None else "").strip().lower()
    if not testo:
        raise ErrorePC("Dimmi il volume: un numero da 0 a 100, oppure +10 / -10.")
    relativo = testo.startswith(("+", "-")) or testo in ("meno", "piu", "più", "piu'", "su", "giu", "giù", "alza", "abbassa")
    if relativo:
        passi = _numero(testo, 50) - 50
        _tasto_media(0xAF if passi > 0 else 0xAE, round(abs(passi) / 2))
        return {"testo": f"Volume {'alzato' if passi > 0 else 'abbassato'} di circa {abs(passi)}%."}
    nuovo = _numero(testo)
    _tasto_media(0xAE, 50)              # a zero...
    _tasto_media(0xAF, round(nuovo / 2))  # ...poi su fino al valore
    return {"testo": f"Volume portato a circa {nuovo}% coi tasti (non l'ho potuto rileggere).", "valore": nuovo}


def batteria() -> dict:
    if not _windows():
        raise ErrorePC("Per ora la batteria si legge solo sui PC Windows.")
    import ctypes

    class Stato(ctypes.Structure):
        _fields_ = [("rete", ctypes.c_byte), ("flag", ctypes.c_byte), ("percento", ctypes.c_byte),
                    ("riservato", ctypes.c_byte), ("secondi", ctypes.c_ulong), ("pieni", ctypes.c_ulong)]

    s = Stato()
    ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(s))
    if s.flag & 128 or s.percento == -1 or s.percento == 255:
        return {"testo": "Questo PC non ha una batteria (e' collegato alla corrente)."}
    rete = "in carica" if s.rete == 1 else "a batteria"
    return {"testo": f"Batteria al {s.percento & 0xFF}%, {rete}.", "valore": s.percento & 0xFF}


def sistema(cosa: str, valore=None) -> dict:
    """Le impostazioni del PC che Jack cambia su richiesta: luminosita', volume, muto, blocca, schermo, batteria."""
    cosa = str(cosa or "").strip().lower().replace("à", "a").replace("'", "")
    if cosa in ("luminosita", "luce"):
        return luminosita(valore)
    if cosa == "volume":
        return volume(valore)
    if cosa in ("muto", "silenzia", "audio"):
        return volume(muto=str(valore or "").strip().lower() not in _NO)
    if cosa == "batteria":
        return batteria()
    if not _windows():
        raise ErrorePC("Per ora questa impostazione si cambia solo sui PC Windows.")
    import ctypes
    if cosa in ("blocca", "blocca_pc"):
        ctypes.windll.user32.LockWorkStation()
        return {"testo": "PC bloccato: per riaprirlo serve il PIN o la password di Windows."}
    if cosa in ("spegni_schermo", "schermo_spento"):
        ctypes.windll.user32.PostMessageW(0xFFFF, 0x0112, 0xF170, 2)
        return {"testo": "Schermo spento: si riaccende muovendo il mouse o premendo un tasto."}
    raise ErrorePC("Impostazione sconosciuta: luminosita, volume, muto, blocca, spegni_schermo o batteria.")


# ------------------------------------------------------------------ smistamento

def esegui(azione: str, a: dict) -> dict:
    """Unico ingresso (dal server o dall'agente): ritorna {"ok": True, ...} o {"ok": False, "errore": ...}."""
    try:
        if azione == "info":
            return {"ok": True, **info()}
        if azione == "cartelle":
            return {"ok": True, **cartelle(str(a.get("percorso") or ""))}
        if azione == "spazio":
            return {"ok": True, **spazio(str(a.get("nome") or ""))}
        if azione == "sistema":
            return {"ok": True, **sistema(str(a.get("cosa") or ""), a.get("valore"))}
        if azione == "ferma_comandi":
            return {"ok": True, "fermati": ferma_comandi()}
        if azione in ("sveglia", "rete"):
            from . import pc_rete  # accendere un altro PC di casa (Wake-on-LAN)
            return pc_rete.sveglia(a) if azione == "sveglia" else {"ok": True, "rete": pc_rete.per_server()}
        if azione == "comando_pc":
            # Un comando sul PC fuori da una cartella di progetto: parte dalla cartella dell'utente.
            return {"ok": True, "testo": comando(_casa(), str(a.get("comando") or ""), int(a.get("secondi") or 60))}
        if azione.startswith("browser_"):
            from . import pc_browser  # il browser di Jack, comandato da dentro (niente mouse vero)
            return pc_browser.esegui(azione, a)
        if azione.startswith("schermo_"):
            from . import pc_schermo  # mss, Pillow e pyautogui servono solo qui
            return pc_schermo.esegui(azione, a)
        radice = radice_valida(str(a.get("cartella") or ""))
        if azione == "schema":
            return {"ok": True, "testo": schema(radice)}
        if azione == "elenca":
            return {"ok": True, "testo": elenca(radice, str(a.get("percorso") or ""))}
        if azione == "leggi":
            return {"ok": True, "testo": leggi(radice, str(a.get("percorso") or ""), int(a.get("da") or 0), int(a.get("a") or 0))}
        if azione == "cerca_file":
            return {"ok": True, "testo": cerca_file(radice, str(a.get("nome") or ""))}
        if azione == "cerca_testo":
            return {"ok": True, "testo": cerca_testo(radice, str(a.get("testo") or ""), str(a.get("estensione") or ""))}
        if azione == "scrivi":
            return {"ok": True, **scrivi(radice, str(a.get("percorso") or ""), str(a.get("contenuto") or ""))}
        if azione == "modifica":
            return {"ok": True, **modifica(radice, str(a.get("percorso") or ""), str(a.get("vecchio") or ""),
                                           str(a.get("nuovo") or ""), bool(a.get("tutte")))}
        if azione == "elimina":
            return {"ok": True, **elimina(radice, str(a.get("percorso") or ""))}
        if azione == "ripristina":
            return {"ok": True, **ripristina(radice, str(a.get("percorso") or ""))}
        if azione == "grezzo":
            return {"ok": True, **grezzo(radice, str(a.get("percorso") or ""))}
        if azione == "modifiche":
            return {"ok": True, "file": modifiche(radice, float(a.get("da") or 0))}
        if azione == "differenze":
            return {"ok": True, **differenze(radice, str(a.get("percorso") or ""), float(a.get("da") or 0))}
        if azione == "riporta":
            return {"ok": True, **riporta(radice, str(a.get("percorso") or ""), float(a.get("da") or 0))}
        if azione == "comando":
            return {"ok": True, "testo": comando(radice, str(a.get("comando") or ""), int(a.get("secondi") or 60),
                                                 str(a.get("ingresso") or ""))}
        if azione == "avvia":
            return {"ok": True, "testo": avvia(radice, str(a.get("comando") or ""))}
        if azione == "voci":
            return {"ok": True, "voci": voci(radice, str(a.get("percorso") or ""))}
        return {"ok": False, "errore": "Azione sconosciuta."}
    except ErrorePC as exc:
        return {"ok": False, "errore": str(exc)}
    except subprocess.TimeoutExpired:
        return {"ok": False, "errore": "Windows non ha risposto in tempo: riprova."}
    except PermissionError:
        return {"ok": False, "errore": "Windows non mi da' il permesso su questo file (forse e' aperto in un altro programma)."}
    except OSError as exc:
        return {"ok": False, "errore": f"Problema con il file: {exc.strerror or exc}"}
    except (ValueError, TypeError):  # un numero scritto male dall'AI («dieci», «5s»): si dice, non si cade
        return {"ok": False, "errore": "Un valore non e' valido: usa numeri semplici (per esempio secondi: 30)."}


if __name__ == "__main__":  # prova a mano: python -m app.pc_strumenti info
    print(json.dumps(esegui(sys.argv[1] if len(sys.argv) > 1 else "info", {}), ensure_ascii=False, indent=2))
