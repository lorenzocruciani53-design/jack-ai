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
  eliminare vuol dire spostare tra le copie, mai cancellare per sempre;
- piu' chat (e l'utente nell'editor) possono lavorare sugli stessi file: nessuna cancella le modifiche di un'altra
  senza averle viste (app/insieme.py).

Solo libreria standard: questo file finisce anche dentro Jack.exe. Lo schermo, il mouse e la
tastiera (azioni «schermo_*») stanno in app/pc_schermo.py, che usa mss, Pillow e pyautogui.
"""
from __future__ import annotations

import base64
import codecs
import contextlib
import ctypes
import difflib
import fnmatch
import hashlib
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
from collections import deque
from pathlib import Path

from . import gesti_delicati, insieme, pc_git

VERSIONE = "31"  # 2: anteprima e modifiche; 3: schermo (Jack e telefono), editor (voci, avvia); 4: spazio;
#                 5: impostazioni del PC (luminosita', volume...) e comandi fuori dalla cartella;
#                 6: finestre gia' aperte, profili del browser, input ai programmi;
#                 7: app trovate come una persona (dove_app), elenco aggiornato dopo ogni azione, testi e campi
#                 8: il browser di Jack (pc_browser: browser_*), le mani con le loro finestre e frecce
#                 9: accendere un altro PC di casa (sveglia, app/pc_rete.py)
#                 10: chiudere davvero un'app, un sito o una finestra (schermo_chiudi, app/pc_chiudi.py); volume letto
#                     e riletto (app/pc_audio.py)
#                 11: piu' chat sugli stessi file senza cancellarsi le modifiche (app/insieme.py)
#                 12: piu' chat sullo stesso schermo, a turno, ognuna nella sua finestra (turno_schermo.py, posto.py);
#                     nel browser di Jack ogni chat ha le sue mani
#                 13: i disegni in Paint fedeli alla foto (pittore.py), la qualita' che cambia a meta' disegno
#                     (schermo_qualita) e i disegni salvati e rinominati (salva_disegni)
#                 14: dopo ogni gesto il PC dice se ha funzionato (riscontro.py), e cerca cio' che Jack si aspettava
#                 15: lo stesso nel browser di Jack, che adesso vede e usa tutta la pagina (pc_pagina.py)
#                 16: prima di un gesto guarda la finestra vera (pc_guardia.py): un comando in un terminale o un programma da
#                     avviare tornano indietro con «permesso», e il server chiede all'utente; lo stesso per i programmi che
#                     un progetto fa partire da git (pc_git.py: «git_avvia»)
#                 17: lo schermo dal vivo nella chat del telefono: solo i pezzi cambiati (schermo_vivo, app/pc_vivo.py)
#                 18: i programmi di ogni PC in qualunque lingua (programmi.py), si aspetta la finestra che si sta aprendo e si
#                     riusa quella gia' aperta; all'inizio di un lavoro il PC dice quali finestre ci sono;
#                     benvenuti e cookie tolti da soli (avvisi.py), date dette a parole nei campi di un sito (date_campo.py);
#                     file e cartelle dell'utente (file_pc.py), tema, sfondo e tempi dello schermo (impostazioni_pc.py), finestre
#                     affiancate (finestre_pc.py), «chiudi tutte tranne...» (pc_chiudi.py)
#                 27: le notifiche di Jack sul Mac (desktop/avvisi_mac.py)
#                 28: due cartelle a confronto, e i file copiati ognuno nella sua sottocartella (due_cartelle.py)
#                 29: la pagina 2027 uguale a quella del 2026, con le voci, le formule e le caselle vuote (foglio_uguale.py); una scritta
#                     in cima o in fondo a un foglio, fuori dalla tabella (scritta_nel_foglio.py); righe, colonne e caselle
#                     colorate (colori_nel_foglio.py); le foto dentro ai documenti (foto_per_documento.py)
#                 30: il giorno e il punto dello scatto scritti dentro alle foto (file_pc.punto)
#                 31: le foto storte raddrizzate in una copia (converti.py, «gira»); le voci di un foglio ritrovate in qualunque ordine (foglio.py)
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
#                 20: il browser nel pannello di Jack Code (pannello.py) e i programmi in sottofondo col terminale (attivita.py)
#                 21: le richieste di rete del programma in prova (pc_browser_leggi con «rete»), le frecce di Jack restano mentre muovi il mouse
#                 22: i fogli Excel cambiati sul posto senza Excel (azione «foglio»: nel_foglio.py, foglio.py), le parole in piu'
#                     dentro a Word (nel_documento.py), i PDF divisi e uniti (pagine_pdf.py), i documenti pesanti letti lo stesso,
#                     mouse, tastiera e file a vista (mouse_tastiera.py)
#                 23: Jack Code su una copia della cartella, poi «Applica» o «Butta via» (azioni «copia_*»: copia_pc.py)
#                 24: la pagina di un programma in prova guardata da sola, su computer e su telefono (browser_leggi con «controlla»)
#                 25: la guida che fa vedere dove cliccare (azione «browser_guida»: pc_guida.py)
#                 26: leggendo con «cerca» tutto il pezzo sotto un titolo, prezzi e orari anche senza la parola; i giorni dei calendari a tabella si premono


class ErrorePC(Exception):
    """Un problema da spiegare all'utente (o a Jack) cosi' com'e'. «dati»: cosa sapere in piu' per rimediare."""

    def __init__(self, messaggio: str, /, **dati) -> None:
        super().__init__(messaggio)
        self.dati = dati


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


def _non_fuori_casa(percorso: str) -> None:
    """Gia' solo guardare una cartella di rete fa bussare Windows a quel computer con le credenziali dell'utente: va bene il NAS di casa,
    non un indirizzo su internet."""
    if gesti_delicati.rete_sconosciuta(os.path.expanduser(str(percorso or "").strip())):
        raise ErrorePC("Quella cartella e' su un computer fuori dalla rete di casa: Jack non la apre. Se serve, chiedi all'utente di copiarla "
                       "sul PC.")


def radice_valida(cartella: str) -> Path:
    """La cartella di lavoro di una sessione, controllata."""
    if not cartella or not str(cartella).strip():
        raise ErrorePC("Scegli una cartella in cui lavorare.")
    _non_fuori_casa(cartella)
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
    elif testo.startswith("//") and not testo.lower().startswith(radice.as_posix().lower() + "/") and testo.lower() != radice.as_posix().lower():
        raise ErrorePC(f"{percorso} e' fuori dalla cartella della sessione: li' non posso andare.")  # prima di andare a guardare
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
    from . import sistema as questo_computer
    return {"nome": socket.gethostname(), "sistema": questo_computer.breve(),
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
    _non_fuori_casa(percorso)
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


def _senza_accento(e: UnicodeError):
    """Cinque byte negli accenti di Windows non ci sono, ma i .bat del Prompt dei comandi ne sono pieni («ì» e' 8D): passano col loro numero,
    come nella pagina (decodifica in jackcode.js), e tornano com'erano. Un carattere nuovo che non ci sta no."""
    c = e.object[e.start:e.start + 1]
    if isinstance(e, UnicodeDecodeError):
        return c.decode("latin-1"), e.start + 1
    if c in "\x81\x8d\x8f\x90\x9d":
        return c.encode("latin-1"), e.start + 1
    raise e


codecs.register_error("jack-senza-accento", _senza_accento)


def _testo_e_forma(dati: bytes, nome: str) -> tuple[str, str]:
    """(testo con gli a capo che ha, codifica) di un file: riscrivendolo si tengono gli uni e l'altra."""
    if b"\x00" in dati[:8000]:
        raise ErrorePC(f"{nome} non e' un file di testo.")
    codifica = "utf-8-sig" if dati.startswith(codecs.BOM_UTF8) else "utf-8"
    try:
        return dati.decode(codifica), codifica
    except UnicodeDecodeError:
        return dati.decode("cp1252", "jack-senza-accento"), "cp1252"


def _testo_di(p: Path) -> str:
    return _testo_e_forma(p.read_bytes(), p.name)[0].replace("\r\n", "\n")


def leggi(radice: Path, percorso: str, da: int = 0, a: int = 0, chi: insieme.Chi | None = None) -> str:
    p = risolvi(radice, percorso)
    if p.is_dir():
        testo = elenca(radice, percorso)
        if chi:
            _VISTI.letto(chi.chat, _nome(p), "cartella")
        return testo
    if p.stat().st_size > MAX_LETTURA * 10:
        raise ErrorePC(f"{p.name} e' troppo grande ({_dim(p.stat().st_size)}).")
    dati = p.read_bytes()
    righe = _righe(_testo_e_forma(dati, p.name)[0].replace("\r\n", "\n")) or [""]
    inizio = max(1, int(da or 1))
    fine = min(len(righe), int(a or len(righe)))
    numerate = [f"{inizio + i:>5}| {r}" for i, r in enumerate(righe[inizio - 1:fine])]
    numerato = "\n".join(numerate)
    lette = fine
    if len(numerato) > MAX_LETTURA:
        numerato = numerato[:MAX_LETTURA] + "\n… (troppo lungo: leggi il resto indicando le righe da/a)"
        lette = inizio - 2 + numerato.count("\n")  # le righe arrivate intere
    if chi:
        _VISTI.letto(chi.chat, _nome(p), insieme.impronta(dati), inizio, lette, len(righe))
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


_SCRIVE_REGISTRO = threading.Lock()


def _annota(radice: Path, percorso: str, copia: str | None, azione: str, chi: insieme.Chi | None = None,
            segno: str | None = None, toglie: list | None = None, **altro) -> None:
    """Una riga del registro. segno: l'impronta del file dopo l'azione ("" = non c'e' piu'); toglie: per «annulla», le
    azioni annullate."""
    voce = {"id": secrets.token_hex(4), "t": time.time(), "percorso": percorso, "copia": copia, "azione": azione, **altro}
    if chi:
        voce.update(chat=chi.chat, titolo=chi.titolo)
    if segno is not None:
        voce["segno"] = segno
    if toglie is not None:
        voce["toglie"] = toglie
    reg = _registro(radice)
    with _SCRIVE_REGISTRO:
        reg.parent.mkdir(parents=True, exist_ok=True)
        with reg.open("a", encoding="utf-8") as f:
            f.write(json.dumps(voce, ensure_ascii=False) + "\n")
        _CAMBIATI.pop(_nome(radice / percorso), None)
        _CAMBIATI[_nome(radice / percorso)] = voce
        while len(_CAMBIATI) > 2000:
            _CAMBIATI.pop(next(iter(_CAMBIATI)))


def _copia(radice: Path, p: Path, sposta: bool = False) -> str | None:
    if not p.exists():
        return None
    base, n = _cartella_copie(radice) / time.strftime("%Y%m%d-%H%M%S"), 2
    dest = base / _relativo(radice, p)
    while dest.exists():
        dest, n = base.with_name(f"{base.name}-{n}") / _relativo(radice, p), n + 1
    dest.parent.mkdir(parents=True, exist_ok=True)
    if sposta:
        shutil.move(str(p), str(dest))
    else:
        shutil.copy2(p, dest)
    return str(dest)


# ------------------------------------------------------------------ piu' chat sugli stessi file

_VISTI = insieme.Visti()             # cosa ha visto ogni chat (in memoria: dopo un riavvio si rilegge)
_CAMBIATI: dict[str, dict] = {}      # file -> l'ultima cosa che ci ha fatto Jack, da qualunque cartella di sessione
_AL_LAVORO: dict[str, dict] = {}     # cartella -> {chat: (quando, titolo)}
_LUCCHETTI = [threading.RLock() for _ in range(64)]
RECENTE = 2 * 3600                   # secondi in cui il lavoro di un'altra chat su un file conta ancora come «in corso»
ADESSO = 180                         # secondi senza far niente dopo i quali una chat non e' piu' «al lavoro adesso»
SUBITO = 12_000                      # un file fino a questi byte si manda gia' con l'avviso: un passaggio in meno


def _nome(p: Path) -> str:
    return os.path.normcase(str(p))


def _lucchetto(p: Path):
    """Un file alla volta: due chat che scrivono lo stesso file nello stesso momento fanno la fila."""
    return _LUCCHETTI[hash(_nome(p)) % len(_LUCCHETTI)]


def _segno_di(p: Path) -> str:
    return insieme.impronta(p.read_bytes()) if p.is_file() else ""


def _chi_e_stato(radice: Path, p: Path, segno: str, chi: insieme.Chi | None = None) -> dict:
    """Chi ha portato il file alla versione che ha adesso, e quando: {"da", "quando", "chat"}."""
    voce = _CAMBIATI.get(_nome(p))
    if not voce or voce.get("segno") != segno:
        rel = _relativo(radice, p)
        voce = next((v for v in reversed(_voci_registro(radice)) if v["percorso"] == rel and v.get("segno") == segno), None)
    if voce and voce.get("chat"):
        return {"da": _di_chi(voce, chi), "chat": voce["chat"], "quando": insieme.quanto_fa(voce["t"]), "comando": voce["azione"] in _DAI_COMANDI}
    try:
        quando = insieme.quanto_fa(p.stat().st_mtime)
    except OSError:
        quando = "da poco"
    return {"da": "un comando, un programma o l'utente", "chat": "", "quando": quando}


def _di_chi(voce: dict, chi: insieme.Chi | None = None) -> str:
    """Chi ha fatto quell'azione, come si dice: «questa chat», «la chat «…»», «un comando della chat «…»»."""
    chat = voce.get("chat") or ""
    nome = "questa chat" if chi and chat == chi.chat else insieme.nome_chat(chat, voce.get("titolo"))
    if voce["azione"] not in _DAI_COMANDI:
        return nome
    return "un comando dell'utente" if insieme.e_editor(chat) else "un comando " + (f"del{nome}" if nome.startswith("la ") else f"di {nome}")


def _prima_di_riscrivere(radice: Path, p: Path, segno: str, chi: insieme.Chi, corto: bool) -> None:
    """Una chat puo' riscrivere tutto un file solo se lo conosce tutto e se e' ancora come lo conosce lei. corto: insieme
    al «no» riceve gia' il testo di adesso, quindi non le si dice di rileggerlo."""
    problema = _VISTI.problema(chi.chat, _nome(p), segno)
    if not problema:
        return
    rel, stato = _relativo(radice, p), _chi_e_stato(radice, p, segno, chi)
    if problema == "mai" and stato["chat"] == chi.chat and not stato.get("comando"):
        return  # la versione di adesso l'ha scritta questa chat (Jack sul PC si era riavviato e non se lo ricordava)
    if problema == "cambiato":
        raise ErrorePC(f"Non l'ho riscritto: {rel} e' cambiato dopo che l'hai letto ({stato['da']}, {stato['quando']}) e "
                       f"quelle modifiche andrebbero perse. {'Rifai' if corto else 'Rileggilo con leggi_file e rifai'} solo "
                       "le tue modifiche sulla versione nuova, con modifica_file.", conflitto="cambiato", **stato)
    if problema == "a_pezzi":
        raise ErrorePC(f"Non l'ho riscritto: di {rel} hai letto solo una parte e il resto andrebbe perso. "
                       f"{'Riscrivilo tenendo quello che serve' if corto else 'Leggilo tutto'}, oppure cambia solo le righe "
                       "che servono con modifica_file.", conflitto="a_pezzi")
    altri = f" L'ha cambiato {stato['da']}, {stato['quando']}." if stato["chat"] else ""
    raise ErrorePC(f"Non l'ho riscritto: {rel} esiste gia' e in questa chat non l'hai letto.{altri} "
                   f"{'Riscrivilo' if corto else 'Leggilo con leggi_file, poi riscrivilo'} tenendo quello che serve, oppure "
                   "cambia solo le righe che servono con modifica_file.", conflitto="mai", **stato)


def _prima_di_eliminare(radice: Path, p: Path, chi: insieme.Chi) -> None:
    """Un file (o una cartella) che qualcun altro ha appena cambiato si elimina solo dopo averlo guardato."""
    rel, visto = _relativo(radice, p), _VISTI.quando(chi.chat, _nome(p))
    if p.is_file() and visto:
        segno = _segno_di(p)
        if _VISTI.problema(chi.chat, _nome(p), segno) != "cambiato":
            return  # e' ancora quello che ha letto
        stato = _chi_e_stato(radice, p, segno, chi)
        raise ErrorePC(f"Non l'ho eliminato: {rel} e' cambiato dopo che l'hai letto ({stato['da']}, {stato['quando']}). "
                       "Rileggilo: se va eliminato lo stesso, ripeti.", conflitto="cambiato", **stato)
    for v in reversed(_voci_registro(radice, max(visto, time.time() - RECENTE))):
        if (v.get("chat") and v["chat"] != chi.chat and v.get("azione") not in ("elimina", "sparito")
                and (v["percorso"] == rel or v["percorso"].startswith(rel + "/"))):
            nome, quando = _di_chi(v, chi), insieme.quanto_fa(v["t"])
            raise ErrorePC(f"Non l'ho eliminato: {nome} ha cambiato {v['percorso']} {quando}. Guardalo con "
                           f"{'leggi_file' if p.is_file() else 'elenca_cartella'}: se va eliminato lo stesso, ripeti.",
                           conflitto="cambiato", da=nome, quando=quando)


def _presente(radice: Path, chi: insieme.Chi | None) -> None:
    """Questa chat sta lavorando in questa cartella."""
    if insieme.una_chat(chi):
        qui = _AL_LAVORO.setdefault(_nome(radice), {})
        qui[chi.chat] = (time.time(), chi.titolo)
        if len(qui) > 100:
            qui.pop(min(list(qui), key=lambda c: qui[c][0]), None)


def altri(radice: Path, chi: insieme.Chi | None = None, entro: float = 3600) -> list[dict]:
    """Le altre chat che lavorano in questa cartella, dalla piu' recente: titolo, da quanto, se stanno lavorando adesso e
    quali file hanno cambiato nell'ultima ora."""
    ora, chat = time.time(), {}
    for c, (quando, titolo) in list(_AL_LAVORO.get(_nome(radice), {}).items()):
        if ora - quando < ADESSO:
            chat[c] = {"t": quando, "titolo": titolo, "adesso": True, "file": []}
    for v in _voci_registro(radice, ora - entro):
        c = v.get("chat") or ""
        if c and v["percorso"] and not insieme.e_editor(c):
            voce = chat.setdefault(c, {"t": 0.0, "titolo": "", "adesso": False, "file": []})
            voce["t"], voce["titolo"] = max(voce["t"], float(v["t"])), v.get("titolo") or voce["titolo"]
            voce["file"] = [f for f in voce["file"] if f != v["percorso"]] + [v["percorso"]]
    chat.pop(chi.chat if chi else "", None)
    return [{"nome": insieme.nome_chat(c, v["titolo"]), "adesso": v["adesso"], "quando": insieme.quanto_fa(v["t"], ora),
             "file": v["file"][-12:][::-1]} for c, v in sorted(chat.items(), key=lambda x: -x[1]["t"])][:8]


# ------------------------------------------------------------------ modifica

def _scrivi_atomico(p: Path, dati: bytes, prima: bytes | None) -> bool:
    """Scrive tutto il file in un colpo, mai a meta'. prima: com'era quando si e' deciso cosa scrivere (None = non
    c'era): se in questi millisecondi ci ha scritto un altro programma non si tocca niente e ritorna False."""
    if prima is not None and not os.access(p, os.W_OK):
        raise PermissionError(p.name)
    p.parent.mkdir(parents=True, exist_ok=True)
    temp = p.with_name(f".{p.name}.{secrets.token_hex(4)}.jack-tmp")
    try:
        temp.write_bytes(dati)
        if prima is not None and os.name != "nt":
            shutil.copymode(p, temp)  # uno script resta avviabile
        for tentativo in range(6):
            if (p.read_bytes() if p.exists() else None) != prima:
                return False
            try:
                os.replace(temp, p)
                return True
            except PermissionError:  # OneDrive, l'antivirus o un editor lo stanno leggendo proprio adesso
                if tentativo == 5:
                    raise
                time.sleep(0.05 * (tentativo + 1))
        return False
    finally:
        with contextlib.suppress(OSError):
            temp.unlink(missing_ok=True)


def _in_byte(testo: str, codifica: str) -> bytes:
    """Il testo nella codifica che il file aveva gia'; se un carattere nuovo non ci sta, tutto in UTF-8."""
    try:
        return testo.encode(codifica, "jack-senza-accento")
    except UnicodeEncodeError:
        return testo.encode("utf-8")


def _a_capo(testo: str) -> str:
    """L'a capo piu' usato nel testo: quello di Windows o quello semplice."""
    return "\r\n" if testo.count("\r\n") * 2 > testo.count("\n") else "\n"


def scrivi(radice: Path, percorso: str, contenuto: str, chi: insieme.Chi | None = None, vista: str | None = None,
           base: str | None = None, forza: bool = False, tieni: str = "") -> dict:
    """Crea un file o lo riscrive tutto. chi: la chat che scrive (deve conoscere la versione di adesso). Per l'editor,
    vista: l'impronta della versione che ha aperto l'utente ("" = un file nuovo); base: il testo di quella versione, per
    unire da soli le sue modifiche e quelle arrivate intanto; tieni: quali restano dove le righe sono le stesse («mie» o
    «altre»). forza: l'utente sa che e' cambiato e vuole la sua, tutta."""
    p = risolvi(radice, percorso, deve_esistere=False)
    if p == radice or (p.exists() and p.is_dir()):
        raise ErrorePC("Serve il percorso di un file, non di una cartella.")
    if len(contenuto.encode("utf-8")) > MAX_SCRITTURA:
        raise ErrorePC("Contenuto troppo grande per un file solo.")
    rel, unito = _relativo(radice, p), False
    with _lucchetto(p):
        if not p.exists():
            prima, segno, testo, codifica = None, "", "", "utf-8"
        else:
            prima = p.read_bytes()
            segno = insieme.impronta(prima)
            testo, codifica = _testo_e_forma(prima, p.name)
        attuale = testo.replace("\r\n", "\n")
        if prima is not None and contenuto.replace("\r\n", "\n") == attuale:  # e' gia' cosi': niente copie inutili
            if chi:
                _VISTI.scritto(chi.chat, _nome(p), segno)
            return {"percorso": rel, "nuovo": False, "righe": len(_righe(attuale)), "impronta": segno}
        if vista is not None:
            if vista != segno and not forza:
                stato = _chi_e_stato(radice, p, segno, chi)
                if prima is None:
                    raise ErrorePC(f"{rel} non c'e' piu': l'ha eliminato o spostato {stato['da']}.", conflitto="eliminato", **stato)
                if not vista:
                    raise ErrorePC(f"{rel} esiste gia'.", conflitto="esiste", **stato)
                mio = contenuto.replace("\r\n", "\n")
                uniti = insieme.unisci(base, mio, attuale, tieni) if base is not None else None
                if uniti is None:
                    raise ErrorePC(f"{rel} e' cambiato mentre lo modificavi ({stato['da']}, {stato['quando']}).",
                                   conflitto="cambiato", testo=attuale, impronta=segno, **stato,
                                   scontri=insieme.scontri(base, mio, attuale) if base is not None else [])
                contenuto, unito = uniti, True
        elif insieme.una_chat(chi) and not forza:
            if prima:
                corto = len(prima) <= SUBITO
                try:
                    _prima_di_riscrivere(radice, p, segno, chi, corto)
                except ErrorePC as exc:
                    if corto:
                        exc.dati["adesso"] = leggi(radice, percorso, chi=chi)
                    raise
            elif prima is None and _VISTI.quando(chi.chat, _nome(p)):
                _VISTI.dimentica(chi.chat, _nome(p))  # detto una volta: se serve davvero, al secondo tentativo si crea
                stato = _chi_e_stato(radice, p, "", chi)
                raise ErrorePC(f"Non l'ho scritto: {rel} non c'e' piu', dopo che l'hai letto l'ha eliminato o spostato "
                               f"{stato['da']}. Controlla (cerca_file): se va creato di nuovo, ripeti.", conflitto="eliminato", **stato)
        dati = (contenuto.encode("utf-8") if prima is None else
                _in_byte(contenuto.replace("\r\n", "\n").replace("\n", _a_capo(testo)), codifica))
        copia = _copia(radice, p)
        if not _scrivi_atomico(p, dati, prima):
            raise ErrorePC(f"{rel} e' cambiato proprio adesso: rileggilo e riprova.", conflitto="cambiato",
                           **_chi_e_stato(radice, p, _segno_di(p), chi))
        nuovo_segno = insieme.impronta(dati)
        if chi:
            _VISTI.scritto(chi.chat, _nome(p), nuovo_segno)
        _annota(radice, rel, copia, "crea" if prima is None else "riscrivi", chi, nuovo_segno)
    return {"percorso": rel, "nuovo": prima is None, "righe": len(_righe(contenuto)), "righe_prima": len(_righe(attuale)),
            "impronta": nuovo_segno, **({"unito": True, "testo": contenuto} if unito else {})}


def _sostituisci(testo: str, vecchio: str, nuovo: str, tutte: bool) -> tuple[str, int]:
    """(il testo cambiato, quante volte c'era il pezzo). Si toccano solo le righe del pezzo: gli a capo di tutte le altre
    restano com'erano, anche nei file che ne mescolano due tipi."""
    semplici, windows = testo.count("\n"), testo.count("\r\n")
    if windows in (0, semplici):
        fine = "\r\n" if windows else "\n"
        vecchio, nuovo = vecchio.replace("\n", fine), nuovo.replace("\n", fine)
        return testo.replace(vecchio, nuovo, -1 if tutte else 1), testo.count(vecchio)
    cerca = re.compile("\r?\n".join(re.escape(r) for r in vecchio.split("\n")))

    def al_posto(m: re.Match) -> str:
        return nuovo.replace("\n", _a_capo(m.group(0) if "\n" in m.group(0) else testo))

    return cerca.sub(al_posto, testo, count=0 if tutte else 1), len(cerca.findall(testo))


def modifica(radice: Path, percorso: str, vecchio: str, nuovo: str, tutte: bool = False,
             chi: insieme.Chi | None = None) -> dict:
    p = risolvi(radice, percorso)
    rel = _relativo(radice, p)
    if p.is_dir():
        raise ErrorePC(f"{rel} e' una cartella.")
    vecchio = (vecchio or "").replace("\r\n", "\n")
    nuovo = (nuovo or "").replace("\r\n", "\n")
    if not vecchio:
        raise ErrorePC("Indica il testo da sostituire.")
    with _lucchetto(p):
        for _ in range(3):
            prima = p.read_bytes()
            segno = insieme.impronta(prima)
            testo, codifica = _testo_e_forma(prima, p.name)
            risultato, volte = _sostituisci(testo, vecchio, nuovo, tutte)
            if volte == 0:
                intanto = ""
                if chi and _VISTI.problema(chi.chat, _nome(p), segno) == "cambiato":
                    stato = _chi_e_stato(radice, p, segno, chi)
                    intanto = f" E' cambiato dopo che l'hai letto ({stato['da']}, {stato['quando']})."
                raise ErrorePC(f"Il testo da sostituire non c'e' nel file: rileggi il file e copialo esatto.{intanto}")
            if volte > 1 and not tutte:
                raise ErrorePC(f"Il testo compare {volte} volte: allargalo con le righe vicine perche' sia unico.")
            copia, dati = _copia(radice, p), _in_byte(risultato, codifica)
            if _scrivi_atomico(p, dati, prima):
                break
        else:
            raise ErrorePC(f"{rel} sta cambiando di continuo (ci scrive un altro programma): riprova tra poco.")
        nuovo_segno, intanto = insieme.impronta(dati), {}
        if chi and _VISTI.modificato(chi.chat, _nome(p), segno, nuovo_segno):
            intanto = {"intanto": _chi_e_stato(radice, p, segno, chi)}
        _annota(radice, rel, copia, "modifica", chi, nuovo_segno)
    return {"percorso": rel, "righe": len(_righe(risultato)), "sostituzioni": volte if tutte else 1,
            "impronta": nuovo_segno, **intanto}


def elimina(radice: Path, percorso: str, chi: insieme.Chi | None = None) -> dict:
    p = risolvi(radice, percorso)
    if p == radice:
        raise ErrorePC("Non posso eliminare la cartella della sessione.")
    rel = _relativo(radice, p)
    with _lucchetto(p):
        if chi:
            _prima_di_eliminare(radice, p, chi)
        copia = _copia(radice, p, sposta=True)
        if chi:
            _VISTI.dimentica(chi.chat, _nome(p))
        _annota(radice, rel, copia, "elimina", chi, "")
    return {"percorso": rel}


def _id(voce: dict):
    return voce.get("id") or voce.get("t")


_DI_JACK = ("crea", "riscrivi", "modifica", "elimina")
_DAI_COMANDI = ("nato", "cambiato", "sparito")     # vedi DaUnComando: di questi una copia di prima non c'e', tranne dei dati («salvata»)
_NUOVI = ("crea", "nato")


def _ancora_valide(voci: list[dict]) -> list[dict]:
    """Le azioni che nessuno ha ancora annullato, dalla piu' vecchia; anche quelle dei comandi."""
    valide: list[dict] = []
    ripensati = {v["rimette"] for v in voci if v.get("rimette")}
    for v in voci:
        if _id(v) in ripensati:
            continue
        if v.get("azione") in _DI_JACK + _DAI_COMANDI:
            valide.append(v)
        elif isinstance(v.get("toglie"), list):
            valide = [x for x in valide if _id(x) not in v["toglie"]]
        elif valide:
            valide.pop()  # un «annulla» di prima del 22/12/2026: toglieva l'ultima
    return valide


def _toccato_dopo(radice: Path, p: Path, voci: list[dict], valide: list[dict], mia: dict, chi: insieme.Chi) -> str:
    """Chi altro ha cambiato il file dopo quell'azione: tornare indietro cancellerebbe anche quello. "" = nessuno."""
    dopo = [v for v in valide[valide.index(mia) + 1:] if v.get("chat") != chi.chat or v["azione"] in _DAI_COMANDI and not v.get("salvata")]
    if dopo:
        return f"{_di_chi(dopo[-1], chi)}, {insieme.quanto_fa(dopo[-1]['t'])}"
    if voci[-1].get("segno") is not None and p.is_file() and (adesso := _segno_di(p)) != voci[-1]["segno"]:
        stato = _chi_e_stato(radice, p, adesso, chi)
        return f"{stato['da']}, {stato['quando']}"
    if mia.get("chat") not in (None, "", chi.chat) and time.time() - float(mia["t"]) < ADESSO:
        return f"{insieme.nome_chat(mia['chat'], mia.get('titolo'))}, che ci sta lavorando adesso"
    return ""


def ripristina(radice: Path, percorso: str, chi: insieme.Chi | None = None, forza: bool = False, da_secondi: int = 0, solo_prove: bool = False) -> dict:
    """Toglie l'ultima modifica di Jack a un file (anche un file eliminato: lo rimette; se era averlo creato, lo toglie
    spostandolo tra le copie). Richiamato, torna indietro ancora di una. Con «chi», l'ultima fatta da quella chat: se dopo
    ci ha lavorato qualcun altro non si tocca niente, a meno di forza.
    da_secondi: i comandi lanciati uno dopo l'altro da allora si annullano insieme (le prove di un programma).
    solo_prove: se l'ultima modifica non e' di un comando ma di Jack, non si tocca niente."""
    p = risolvi(radice, percorso, deve_esistere=False)
    rel = _relativo(radice, p)
    with _lucchetto(p):
        voci = [v for v in _voci_registro(radice) if v["percorso"] == rel]
        valide = _ancora_valide(voci)
        if not valide:
            raise ErrorePC(f"Non c'e' altro da annullare in {rel}." if voci else
                           f"Non ho copie di {rel}: Jack non l'ha mai modificato.")
        di_jack = [v for v in valide if v["azione"] in _DI_JACK or v.get("salvata")]
        if not di_jack:
            raise ErrorePC(f"{rel} l'ha cambiato un comando, e una copia di prima non c'e': rimettilo a posto con un altro comando.")
        mie = [v for v in di_jack if chi and v.get("chat") == chi.chat]
        ultima = mie[-1] if mie else di_jack[-1]
        if solo_prove and not ultima.get("salvata"):
            raise ErrorePC(f"Non ho annullato niente: dopo la prova {rel} e' stato cambiato ancora.", conflitto="misto")
        if ultima.get("salvata") and da_secondi:
            for v in reversed(valide[:valide.index(ultima)]):
                if not v.get("salvata") or v.get("chat") != ultima.get("chat") or float(v["t"]) < time.time() - da_secondi:
                    break
                ultima = v
        if chi and not forza and (altro := _toccato_dopo(radice, p, voci, valide, ultima, chi)):
            raise ErrorePC(f"Non ho annullato niente: {rel} l'ha cambiato anche {altro}, e tornare indietro cancellerebbe "
                           "anche quelle modifiche. Leggi il file e togli solo le righe giuste con modifica_file; oppure, "
                           "se l'utente e' d'accordo a perdere anche quelle, ripeti con anche_altri=true.",
                           conflitto="cambiato", da=altro)
        _torna(radice, p, rel, ultima, [_id(v) for v in valide[valide.index(ultima):]], chi)
    di_altri = {"di": insieme.nome_chat(ultima["chat"], ultima.get("titolo"))} \
        if chi and ultima.get("chat") not in (None, "", chi.chat) else {}
    return {"percorso": rel, "esito": "tolto (era stato creato da Jack)" if ultima["azione"] == "crea"
            else "tornato com'era prima", **di_altri}


def _torna(radice: Path, p: Path, rel: str, voce: dict, tolte: list, chi: insieme.Chi | None) -> str | None:
    """Riporta il file a com'era prima di quell'azione. Ritorna la copia della versione di adesso."""
    if voce["azione"] in _NUOVI:
        copia_corrente = _copia(radice, p, sposta=True) if p.exists() else None
    else:
        copia = Path(voce.get("copia") or voce.get("salvata") or "")
        if not (voce.get("copia") or voce.get("salvata")) or not copia.exists():
            raise ErrorePC(f"La copia di {rel} non c'e' piu'.")
        copia_corrente = _copia(radice, p) if p.is_file() else None
        if copia.is_dir():  # una cartella eliminata
            shutil.copytree(copia, p, dirs_exist_ok=True)
        elif not _scrivi_atomico(p, copia.read_bytes(), p.read_bytes() if p.exists() else None):
            raise ErrorePC(f"{rel} e' cambiato proprio adesso: riprova.")
    if chi:
        _VISTI.dimentica(chi.chat, _nome(p))  # com'e' adesso non l'ha letto: prima di riscriverlo deve guardarlo
    _annota(radice, rel, copia_corrente, "annulla", chi, _segno_di(p), tolte)
    return copia_corrente


# ------------------------------------------------------------------ anteprima e modifiche

def grezzo(radice: Path, percorso: str, vista: str = "") -> dict:
    """Un file cosi' com'e' (per l'anteprima dei siti accanto alla chat e per l'editor). Una cartella vuol dire
    la sua index.html. vista: l'impronta di quello che l'editor ha gia'; se e' ancora quella non si rimanda il testo."""
    p = risolvi(radice, percorso)
    if p.is_dir():
        p = risolvi(radice, _relativo(radice, p / "index.html") if p != radice else "index.html")
    if not p.is_file():
        raise ErrorePC(f"{_relativo(radice, p)} non e' un file.")
    if p.stat().st_size > MAX_ANTEPRIMA:
        raise ErrorePC(f"{p.name} e' troppo grande per l'anteprima ({_dim(p.stat().st_size)}).")
    dati = p.read_bytes()
    segno = insieme.impronta(dati)
    if vista == segno:
        return {"percorso": _relativo(radice, p), "uguale": True, "impronta": segno}
    return {"percorso": _relativo(radice, p), "b64": base64.b64encode(dati).decode("ascii"), "impronta": segno}


def _voci_registro(radice: Path, da: float = 0.0) -> list[dict]:
    reg = _registro(radice)
    voci = []
    if reg.exists():
        for riga in reg.read_text(encoding="utf-8").splitlines():
            try:
                v = json.loads(riga)
            except ValueError:
                continue
            if isinstance(v, dict) and isinstance(v.get("percorso"), str) and float(v.get("t") or 0) >= da:
                voci.append(v)
    return voci


def _testo_o_nulla(p: Path | None) -> str | None:
    """Il testo di un file per il confronto; "" se non c'e', None se non si puo' confrontare."""
    if p is None or not p.is_file():
        return ""
    if p.stat().st_size > MAX_DIFF:
        return None
    try:
        return _testo_di(p)
    except ErrorePC:
        return None


def _inizio(voci: list[dict]) -> dict | None:
    """L'azione da cui si torna indietro: la prima. Se pero' il file c'era e l'ha cambiato, tolto o spostato un comando, com'era prima non si sa:
    allora e' la prima di Jack venuta dopo."""
    if voci[0].get("azione") == "nato" and not voci[0].get("era"):
        return voci[0]
    return next((v for v in voci if v.get("azione") not in _DAI_COMANDI), None)


def _prima_e_adesso(radice: Path, rel: str, voci: list[dict]) -> tuple[str | None, str | None, Path, bool]:
    """Com'era il file prima della prima modifica di Jack (da `da` in poi), com'e' adesso, dov'e', e se quello che c'e' di diverso l'ha fatto
    un comando: com'era prima allora non si sa."""
    p = risolvi(radice, rel, deve_esistere=False)
    prima, adesso = _inizio(voci), _testo_o_nulla(p)
    if prima is None:
        return None, adesso, p, True
    base = _testo_o_nulla(Path(prima["copia"])) if prima.get("copia") and prima["azione"] not in _NUOVI else ""
    comando = prima is not voci[0] and base is not None and base == adesso
    return None if comando else base, adesso, p, comando


def _righe(testo: str) -> list[str]:
    righe = testo.split("\n") if testo else []
    return righe[:-1] if righe and righe[-1] == "" else righe  # l'a capo finale non e' una riga in piu'


def _conta(base: str, adesso: str) -> tuple[int, int, list[str]]:
    righe = list(difflib.unified_diff(_righe(base), _righe(adesso), lineterm="", n=3))
    # Le prime due sono l'intestazione. Si salta per posizione: anche un commento «-- cosi'» tolto comincia con «---».
    return sum(r.startswith("+") for r in righe[2:]), sum(r.startswith("-") for r in righe[2:]), righe


def _della_sessione(radice: Path, da: float, chi: insieme.Chi | None, rel: str = "") -> dict[str, tuple[list, list]]:
    """Per ogni file cambiato in questa sessione: (le sue voci del registro, quelle di altre chat fatte intanto). Sono
    della sessione le modifiche di questa chat, dell'utente nel suo editor, e quelle di quando non si segnava chi era."""
    mie_chat = (None, "", chi.chat, insieme.editor_di(chi.chat)) if chi else ()
    gruppi: dict[str, tuple[list, list]] = {}
    for v in _voci_registro(radice, da):
        if rel and v["percorso"] != rel:
            continue
        mie, altre = gruppi.setdefault(v["percorso"], ([], []))
        if not chi or v.get("chat") in mie_chat:
            mie.append(v)
        elif mie:  # quelle di prima che ci mettesse mano questa sessione fanno gia' parte del punto di partenza
            altre.append(v)
    return {f: (mie, altre) for f, (mie, altre) in gruppi.items() if mie}


def _nomi(voci: list[dict]) -> list[str]:
    return list(dict.fromkeys(insieme.nome_chat(v["chat"], v.get("titolo")) for v in voci))


def _era_cartella(voci: list[dict]) -> bool:
    return bool(voci[0].get("copia")) and Path(voci[0]["copia"]).is_dir()


def modifiche(radice: Path, da: float = 0.0, chi: insieme.Chi | None = None, sue: dict | None = None) -> list[dict]:
    """I file cambiati in questa sessione da `da` (il suo inizio) in poi, con righe aggiunte e tolte. «anche»: le altre
    chat che intanto hanno cambiato lo stesso file (le loro righe sono nel conto). sue: _della_sessione, se c'e' gia'."""
    esito = []
    for rel, (voci, altre) in (_della_sessione(radice, da, chi) if sue is None else sue).items():
        if not rel:
            continue  # «puo' mancarne qualcuno» (DaUnComando): non e' un file
        try:
            base, adesso, p, _ = _prima_e_adesso(radice, rel, voci)
        except ErrorePC:
            continue
        nuovo = voci[0].get("azione") in _NUOVI
        voce = {"percorso": rel, "quando": voci[-1].get("t"), "volte": len(voci),
                "stato": "eliminato" if not p.is_file() else "spostato" if voci[0].get("era") else "nuovo" if nuovo else "modificato"}
        if _era_cartella(voci):
            if p.exists():
                continue  # la cartella e' tornata al suo posto
            voce["cartella"] = True
        elif (not p.exists()) if nuovo else (base is not None and base == adesso):
            continue  # tornato com'era: nessuna modifica. Uno nuovo c'e' anche se e' vuoto
        elif base is not None and adesso is not None:
            voce["piu"], voce["meno"], _ = _conta(base, adesso)
        if voci[0].get("azione") in _DAI_COMANDI:
            voce["comando"] = True
        if voce["stato"] == "eliminato" and voci[-1].get("azione") != "elimina":
            voce["sparito"] = True   # non l'ha eliminato Jack, che ne tiene una copia: la scheda aperta in File non si chiude, e' l'unica
        if altre:
            voce["anche"] = _nomi(altre)
        esito.append((all(v.get("azione") in _DAI_COMANDI for v in voci), -float(voce["quando"] or 0), voce))
    # Un comando puo' cambiarne tanti: prima quelli che ha scritto Jack.
    return [voce for *_, voce in sorted(esito, key=lambda x: x[:2])][:100]


def differenze(radice: Path, percorso: str, da: float = 0.0, chi: insieme.Chi | None = None) -> dict:
    rel = _relativo(radice, risolvi(radice, percorso, deve_esistere=False))
    voci, altre = _della_sessione(radice, da, chi, rel).get(rel) or ([], [])
    if not voci:
        raise ErrorePC(f"Jack non ha cambiato {rel} in questa sessione.")
    anche = {"anche": _nomi(altre)} if altre else {}
    if _era_cartella(voci):
        return {"percorso": rel, "binario": True, "cartella": True, "righe": [], **anche}
    base, adesso, _, comando = _prima_e_adesso(radice, rel, voci)
    if comando:
        return {"percorso": rel, "binario": True, "comando": True, "era": voci[0].get("era") or "", "ora": voci[-1].get("ora") or "", "righe": [], **anche}
    if base is None or adesso is None:
        return {"percorso": rel, "binario": True, "righe": [], **anche}
    piu, meno, righe = _conta(base, adesso)
    return {"percorso": rel, "piu": piu, "meno": meno, "righe": righe[2:3002], **anche}


def _da_fuori(radice: Path, p: Path, rel: str, chi: insieme.Chi | None) -> dict:
    """Chi ha portato il file a una versione che il registro di questa cartella non conosce: un altro programma, o una
    chat aperta su un'altra cartella. {} = nessuno (o un registro di prima, che non segnava le versioni)."""
    adesso, segni = _segno_di(p), [v.get("segno") for v in _voci_registro(radice) if v["percorso"] == rel]
    return _chi_e_stato(radice, p, adesso, chi) if adesso and segni[-1] is not None and adesso not in segni else {}


def riporta(radice: Path, percorso: str, da: float = 0.0, chi: insieme.Chi | None = None, forza: bool = False) -> dict:
    """Annulla TUTTE le modifiche di questa sessione a un file da `da` in poi: torna com'era prima (se l'aveva creato
    Jack, lo toglie). Il file di adesso finisce tra le copie, come sempre. Se intanto ci hanno lavorato altre chat («anche»)
    o un altro programma («fuori») non si tocca niente, a meno di forza (l'utente l'ha visto e va bene cosi')."""
    p = risolvi(radice, percorso, deve_esistere=False)
    rel = _relativo(radice, p)
    with _lucchetto(p):
        voci, altre = _della_sessione(radice, da, chi, rel).get(rel) or ([], [])
        if not voci:
            raise ErrorePC(f"Jack non ha cambiato {rel} in questa sessione.")
        if _prima_e_adesso(radice, rel, voci)[3]:
            raise ErrorePC(f"Com'era {rel} prima non si sa: l'ha cambiato un comando.")
        if not forza:
            nomi, altro = _nomi(altre), _da_fuori(radice, p, rel, chi)
            fuori = bool(altro) and not altro["chat"]
            if altro and not fuori and altro["da"] not in nomi:
                nomi.append(altro["da"])
            if nomi or fuori:
                da = " e ".join([*nomi, altro["da"]] if fuori else nomi)
                raise ErrorePC(f"{rel} l'ha cambiato anche {da}: tornando indietro si perdono anche quelle modifiche.",
                               conflitto="cambiato", da=da, anche=nomi, fuori=fuori)
        prima = _inizio(voci)
        utente = insieme.Chi(insieme.editor_di(chi.chat)) if chi else None  # lo fa lui, dal pannello «Modifiche»
        copia = _torna(radice, p, rel, prima, [_id(v) for v in _voci_registro(radice, float(prima["t"])) if v["percorso"] == rel], utente)
    return {"percorso": rel, "esito": "tolto (l'aveva creato Jack)" if prima.get("azione") == "crea" else "tolto (l'aveva creato un comando)" if prima.get("azione") == "nato"
            else "tornato com'era all'inizio della sessione" if prima is voci[0] else "tolte le modifiche di Jack, resta quello che aveva cambiato un comando",
            "rimettibile": bool(copia and utente)}


def rimetti(radice: Path, percorso: str, chi: insieme.Chi | None = None) -> dict:
    """L'utente ci ha ripensato: rimette quello che ha appena tolto con «Annulla» dal pannello, se il file e' ancora come
    l'ha lasciato. Non e' un passo di ripristina: quello, richiamato, torna ancora piu' indietro."""
    p = risolvi(radice, percorso, deve_esistere=False)
    rel = _relativo(radice, p)
    with _lucchetto(p):
        voci = [v for v in _voci_registro(radice) if v["percorso"] == rel]
        ultima = voci[-1] if voci else {}
        if ultima.get("azione") != "annulla" or not insieme.e_editor(ultima.get("chat") or "") or ultima.get("segno") != _segno_di(p):
            raise ErrorePC(f"Intanto {rel} è cambiato: non l'ho toccato.", conflitto="cambiato")
        if not ultima.get("copia") or not Path(ultima["copia"]).is_file():
            raise ErrorePC(f"La copia di {rel} non c'è più.")
        prima, adesso = p.read_bytes() if p.exists() else None, _copia(radice, p)
        if not _scrivi_atomico(p, Path(ultima["copia"]).read_bytes(), prima):
            raise ErrorePC(f"{rel} è cambiato proprio adesso: riprova.")
        # Per il registro e' come se quell'«annulla» non ci fosse mai stato. Anche il segno e' quello di prima: se il file l'aveva
        # cambiato un altro programma, il prossimo «Annulla» lo chiede di nuovo.
        _annota(radice, rel, adesso, "rimetti", insieme.Chi(insieme.editor_di(chi.chat)) if chi else None,
                voci[-2].get("segno") if len(voci) > 1 else None, [], rimette=_id(ultima))
    return {"percorso": rel}


# ------------------------------------------------------------------ che cosa cambia un comando

MAX_FOTO = 20_000        # file oltre i quali una cartella non si guarda
TEMPO_FOTO = 0.7         # secondi: un comando non deve partire in ritardo
RIPROVA_FOTO = 120       # secondi prima di riguardare una cartella che era troppo grande
MAX_DAI_COMANDI = 100    # file che si segnano di un comando solo
DURA_POCO = TEMPO_COMANDO + 20   # oltre e' un programma che resta acceso: quello che scrive (un database, un diario) non e' il lavoro della sessione
# Dei dati invece si tiene una copia, perche' un programma si prova: «rientro SC02» ha fatto rientrare davvero un paio di sci ancora fuori (1/1/2027).
_DATI = frozenset((".csv", ".tsv", ".txt", ".json", ".jsonl", ".xml", ".yaml", ".yml", ".ini", ".cfg", ".toml", ".md", ".dat", ".db", ".sqlite", ".sqlite3", ".xlsx", ".xlsm", ".ods", ".docx", ".odt"))
UNO_DEI_DATI, TUTTI_I_DATI, QUANTI_DATI = 1_000_000, 8_000_000, 80   # byte, byte, file
_NON_E_QUI = 0x441000   # OneDrive: il file sta online, e leggerlo lo scaricherebbe
_GUARDANO: list["DaUnComando"] = []
_CHI_GUARDA = threading.Lock()
_IMMENSE: dict[str, float] = {}      # cartelle con troppi file, e quando si e' visto


def _foto(radice: Path) -> dict[str, tuple[int, int]] | None:
    """Dimensione e data di ogni file della cartella (di quelli riservati no). None = sono troppi."""
    foto, fine, resta = {}, time.monotonic() + TEMPO_FOTO, [str(radice)]
    while resta:
        with contextlib.suppress(OSError), os.scandir(resta.pop()) as voci:
            for v in voci:
                if len(foto) >= MAX_FOTO or time.monotonic() > fine:
                    _IMMENSE[_nome(radice)] = time.time()
                    return None
                with contextlib.suppress(OSError):  # sparito proprio adesso
                    if v.is_dir(follow_symlinks=False):
                        if v.name.lower() not in IGNORATE and not getattr(v, "is_junction", bool)():
                            resta.append(v.path)
                    elif v.is_file(follow_symlinks=False) and not _segreto(v.name) and not v.name.endswith(".jack-tmp"):
                        s = v.stat(follow_symlinks=False)
                        foto[v.path] = (s.st_size, s.st_mtime_ns)
    return foto


class DaUnComando:
    """I file che un comando fa nascere, cambia o fa sparire vanno nel registro con quelli che scrive Jack: cosi' si vedono in Modifiche e in File.
    Si confrontano dimensione e data, prima e dopo: com'era un file prima non si sa, quindi si annullano solo quelli nati."""

    def __init__(self, radice: Path, testo: str, chi: insieme.Chi | None) -> None:
        from . import permessi_code
        self.radice, self.chi, self.inizio, self.prima, self.mescolato, self.dati, self.salvati = radice, chi, time.time(), None, False, {}, []
        self.sessione = chi.chat.removeprefix(insieme.EDITOR) if chi else ""
        self.legge = permessi_code.rischio_comando(testo) == "lettura"
        if self.legge:
            return
        with _CHI_GUARDA:
            _GUARDANO[:] = [x for x in _GUARDANO if self.inizio - x.inizio < DURA_POCO]
            for x in _GUARDANO:  # due sessioni insieme nella stessa cartella: chi ha cambiato che cosa non si sa
                if x.sessione != self.sessione and (x.radice == radice or x.radice in radice.parents or radice in x.radice.parents):
                    x.mescolato = self.mescolato = True
            _GUARDANO.append(self)
        if time.time() - _IMMENSE.get(_nome(radice), 0) > RIPROVA_FOTO:
            self.prima = _foto(radice)
            self._tieni_i_dati()

    def _tieni_i_dati(self) -> None:
        resta = TUTTI_I_DATI
        for p, (peso, _quando) in sorted((self.prima or {}).items(), key=lambda x: (x[0].count(os.sep), x[0])):
            if os.path.splitext(p)[1].lower() not in _DATI or not 0 < peso <= min(UNO_DEI_DATI, resta):
                continue
            with contextlib.suppress(OSError):
                if getattr(os.stat(p), "st_file_attributes", 0) & _NON_E_QUI:
                    continue
                self.dati[p] = Path(p).read_bytes()
                resta -= peso
            if len(self.dati) >= QUANTI_DATI:
                break

    def _salva(self, p: str, rel: str) -> str:
        """Com'era prima del comando, tra le copie di Jack. "" = non si e' tenuto, o e' rimasto uguale (riscritto identico)."""
        dati = self.dati.get(p)
        try:
            if dati is None or os.path.exists(p) and Path(p).read_bytes() == dati:
                return ""
            dove = _cartella_copie(self.radice) / f"{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2)}" / rel
            dove.parent.mkdir(parents=True, exist_ok=True)
            dove.write_bytes(dati)
        except OSError:
            return ""
        self.salvati.append(rel)
        return str(dove)

    def fine(self, segna: bool = True) -> list[list[str]] | None:
        """[[percorso, «nato» | «cambiato» | «sparito»]] di quelli segnati (di uno che ha cambiato nome, in fondo, quello nuovo); None = non si sa.
        segna: no, se non e' nemmeno partito."""
        with _CHI_GUARDA, contextlib.suppress(ValueError):
            _GUARDANO.remove(self)
        if self.legge or not segna:
            return []
        try:
            return self._confronta()
        except Exception:  # noqa: BLE001 - il comando e' riuscito: un elenco in meno non deve farlo sembrare fallito
            return None

    def _confronta(self) -> list[list[str]] | None:
        prima, dopo = self.prima, None if self.prima is None else _foto(self.radice)
        if not self.radice.is_dir():
            return []
        diversi = None if dopo is None else sorted(p for p in prima.keys() | dopo.keys() if prima.get(p) != dopo.get(p))
        if diversi is not None and len(diversi) <= MAX_DAI_COMANDI:
            registro, spariti, nuovi, nati_qui = _voci_registro(self.radice), prima.keys() - dopo.keys(), [], {}
            segni = {v["percorso"]: v.get("segno") for v in registro}
            for p in diversi:
                rel, segno = _relativo(self.radice, Path(p)), "" if p in spariti else None
                if segno is None and dopo[p][0] <= MAX_SCRITTURA:
                    with contextlib.suppress(OSError):  # lo tiene stretto un altro programma
                        segno = _segno_di(Path(p))
                if segno is None or segni.get(rel) != segno:  # se no l'ha gia' segnato chi l'ha scritto: intanto l'hai salvato tu, o un'altra chat
                    nuovi.append((p, rel, segno))
            if not nuovi:
                return []
            if not self.mescolato and time.time() - self.inizio < DURA_POCO:
                for v in registro:
                    if (v.get("chat") or "").removeprefix(insieme.EDITOR) == self.sessione:
                        nati_qui.setdefault(v["percorso"], v["azione"] in _NUOVI and not v.get("era"))
                # Uno nato uguale a uno sparito e' lui, con un altro nome o in un'altra cartella: toglierlo con «Annulla» vorrebbe dire perderlo.
                nomi, fatti = {rel: {} for _, rel, _ in nuovi}, []
                for p, rel, _ in nuovi:
                    stessi = [q for q in spariti if prima[q] == dopo[p]] if p not in prima else []
                    if stessi:
                        q = min(stessi, key=lambda q: os.path.basename(q) != os.path.basename(p))
                        spariti.remove(q)
                        era = _relativo(self.radice, Path(q))
                        nomi[rel] = {} if nati_qui.get(era) else {"era": era}
                        nomi[era] = {"ora": rel}
                for p, rel, segno in nuovi:
                    come = "nato" if p not in prima else "cambiato" if p in dopo else "sparito"
                    salvata = self._salva(p, rel) if come != "nato" and not nomi[rel] else ""
                    _annota(self.radice, rel, None, come, self.chi, segno, [], **nomi[rel], **({"salvata": salvata} if salvata else {}))
                    fatti.append([rel, come, *([nomi[rel]["ora"]] if nomi[rel].get("ora") else [])])
                return fatti
        _annota(self.radice, "", None, "comando", self.chi, None, [])  # nell'elenco si dice che puo' mancarne qualcuno
        return None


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


def _programmi_di_git(radice: Path, testo: str) -> None:
    """Un progetto che fa partire programmi suoi da git: decide l'utente (il server glielo chiede e rimanda con «git_ok»)."""
    trovati = pc_git.programmi(testo, radice)
    if trovati:
        raise ErrorePC("NON FATTO: le impostazioni di git di questo progetto fanno partire altri programmi (" + "; ".join(trovati)
                       + "). Chiedi all'utente se li conosce.", git_avvia=trovati)


_STRADE: dict = {}   # Mac e Linux: dove cerca i programmi la shell dell'utente


def leggi_strade() -> None:
    """Mac e Linux: dove stanno npm e python (Homebrew, nvm...) lo sa la shell dell'utente. Glielo si chiede quando Jack si collega, in un filo a parte:
    con certe configurazioni ci mette secondi. I suoi file possono scrivere di tutto: contano solo le parole fra i due segni."""
    segno = "jack" + secrets.token_hex(8)
    try:
        p = subprocess.Popen([os.environ.get("SHELL") or "/bin/sh", "-ilc", f"echo {segno}; /usr/bin/printenv PATH; echo {segno}"], env=ambiente_utente(),
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True)
        detto = p.communicate(timeout=5)[0]
    except subprocess.TimeoutExpired as exc:
        detto = exc.output or b""
        _uccidi_albero(p)
    except OSError:
        return
    pezzi = detto.decode("utf-8", "replace").split(segno)
    if len(pezzi) == 3 and pezzi[1].strip():
        _STRADE["utente"] = pezzi[1].strip()


def _dal_registro(nome: str) -> list[str]:
    """Una variabile com'e' adesso nelle impostazioni di Windows: quella di tutti, poi quella dell'utente."""
    import winreg
    trovate = []
    for radice, dove in ((winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"), (winreg.HKEY_CURRENT_USER, "Environment")):
        with contextlib.suppress(OSError), winreg.OpenKey(radice, dove) as k:
            trovate.append(str(winreg.QueryValueEx(k, nome)[0]))
    return trovate


def ambiente_utente() -> dict:
    """Le variabili con cui parte un programma dell'utente. Jack in sottofondo ha quelle di quando si e' acceso il computer: senza quello che e' stato
    installato dopo e, sul Mac, senza npm e python di Homebrew. Qui trova i programmi dove li trova un terminale aperto adesso."""
    if os.name != "nt":
        from . import linux_programmi
        mac = sys.platform == "darwin"
        a = dict(os.environ) if mac else linux_programmi.ambiente()
        strade = [_STRADE.get("utente", ""), a.get("PATH", ""), "/opt/homebrew/bin:/usr/local/bin" if mac else ""]
        a["PATH"] = ":".join(dict.fromkeys(v for v in ":".join(strade).split(":") if v.startswith("/")))   # mai la cartella in cui si e'
        return a
    a = dict(os.environ)

    def aperta(m: re.Match) -> str:   # «%NVM_HOME%»: se e' nuova anche lei, al programma serve pure da sola
        nome = m[1].upper()
        if nome not in a and (v := _dal_registro(nome)):
            a[nome] = os.path.expandvars(v[-1])
        return a.get(nome, m[0])

    # Nell'ordine delle impostazioni, e in fondo quelle che ha solo Jack: se no davanti a un Python appena installato resta il segnaposto del
    # Microsoft Store.
    dalle_impostazioni = [re.sub(r"%([^%]+)%", aperta, v.strip(' "')) for v in ";".join(_dal_registro("Path")).split(";")]
    strade: dict[str, str] = {}
    for v in [v for v in dalle_impostazioni if os.path.isabs(v)] + a.get("PATH", "").split(";"):
        if v:
            strade.setdefault(os.path.normcase(v.strip(' "').rstrip("\\/")), v)
    a["PATH"] = ";".join(strade.values())
    return a


# Un comando scritto per PowerShell («Get-ChildItem», «$x = …»): in cmd.exe, dove partono gli altri, non esiste.
_PER_POWERSHELL = re.compile(r"\s{0,20}+\(?\s{0,9}+(?:(?:Get|Test|Set|New|Remove|Copy|Move|Rename|Clear|Add|Select|Sort|Where|ForEach|Measure|Group|Start|Stop|Restart|Resume|Suspend|Wait|Invoke|Import|Export|Out|Write|"
                             r"Read|Convert|ConvertTo|ConvertFrom|Compare|Compress|Expand|Resolve|Join|Split|Format|Update|Find|Install|Uninstall|Enable|Disable|Register|Unregister|Mount|Dismount|Unblock|Show|Search|"
                             r"Send|Receive|Connect|Disconnect|Push|Pop|Save|Restore|Repair|Reset|Resize|Checkpoint|Tee|Optimize)-[A-Z][A-Za-z]{2,}\b(?![.\\/])|\$(?:(?i:env):)?+\w{1,40}+\s{0,9}+=|\[[A-Z][\w.]{2,60}+\]::)")


def _per_il_terminale(testo: str):
    """Come si lancia: (il comando, con la shell?)."""
    if os.name != "nt" or not _PER_POWERSHELL.match(testo):
        return testo, True
    return ["powershell", "-NoProfile", "-NonInteractive", "-Command", "[Console]::OutputEncoding = [Text.Encoding]::UTF8; " + testo], False


def _solo_da_fuori(testo: str) -> dict:
    """Un comando che guarda e basta parte senza domande: dev'essere proprio quello del computer, e non un file della cartella con lo stesso nome."""
    from . import permessi_code
    guarda = os.name == "nt" and "lettura" in (permessi_code.rischio_comando(testo), permessi_code.rischio_comando(testo, True))
    return {"NoDefaultCurrentDirectoryInExePath": "1"} if guarda else {}


_DI_WINDOWS = {"ls": "dir", "export": "set", "cat": "type", "pwd": "cd", "grep": "findstr", "which": "where", "cp": "copy", "mv": "move (o ren per cambiare il nome)", "rm": "del", "ps": "tasklist", "kill": "taskkill", "ifconfig": "ipconfig",
               "clear": "cls", "uname": "ver", "open": "start", "xdg-open": "start", "touch": "type nul > file", "head": "powershell -Command \"Get-Content file -TotalCount 20\"",
               "tail": "powershell -Command \"Get-Content file -Tail 20\"", "df": "powershell -Command \"Get-PSDrive -PSProvider FileSystem\"", "wc": "powershell -Command \"(Get-Content file).Count\""}


def _come_si_dice_qui(testo: str, errori: str) -> str:
    """«ls» in cmd.exe non c'e': chi l'ha chiesto riceve subito quello giusto, e non prova a caso."""
    parola = (re.match(r"\s*+([\w-]+)", testo) or [""] * 2)[1].lower()
    return f"\n(Qui «{parola}» non c'è: su Windows si usa {_DI_WINDOWS[parola]}.)" if os.name == "nt" and parola in _DI_WINDOWS and f'"{parola}"' in errori.lower().replace("'", '"') else ""


def _ha_senso(testo: str) -> int:
    """Quanto le lettere accentate stanno dove possono stare: «città» si', «cittÓ», «cittþ» e «cittα» (un Windows inglese) no."""
    conto = 0
    for i, c in enumerate(testo):
        if c > "\x7f":
            prima, dopo = testo[i - 1:i], testo[i + 1:i + 2]
            latina = c <= "\u024f" or "\u1e00" <= c <= "\u1eff"
            vicine = [x for x in (prima, dopo) if x.isascii() and x.isalpha()]   # «cittα»: una lettera greca in mezzo a quelle nostre
            conto += 1 if c.isalpha() and (latina or not vicine) and not (c.isupper() and (prima.islower() or dopo.islower() and prima.isalpha())) else -1
    return conto


def _in_chiaro(dati: bytes | None) -> str:
    """Le parole di un comando. I programmi di oggi scrivono in UTF-8; «dir», «echo» e gli avvisi di Windows con le lettere vecchie del terminale, e un file di anni fa con quelle di
    Windows: lette tutte come UTF-8, di «perché.txt» resta «perch\ufffd.txt», e quel file poi non si trova (26/12/2026)."""
    dati = (dati or b"")[-MAX_USCITA * 4:]
    try:
        return dati.decode("utf-8")
    except UnicodeDecodeError:
        pass
    righe = []
    for riga in dati.split(b"\n"):
        try:
            righe.append(riga.decode("utf-8"))
            continue
        except UnicodeDecodeError:
            prove = []
        for n in _lettere_vecchie():
            with contextlib.suppress(LookupError):
                prove.append(riga.decode(f"cp{n}", "replace"))
        righe.append(max(prove, key=_ha_senso) if prove else riga.decode("utf-8", "replace"))
    return "\n".join(righe)


class ManMano:
    """Come _in_chiaro, per un programma ancora acceso: le parole escono appena arrivano, e una lettera arrivata a meta' aspetta il pezzo dopo."""

    def __init__(self) -> None:
        self.resto = b""

    def decode(self, pezzo: bytes, ultimo: bool = False) -> str:
        dati, manca = self.resto + pezzo, 0
        for k in () if ultimo else range(1, min(3, len(dati)) + 1):
            if dati[-k] >= 0xC2 and k < (2 if dati[-k] < 0xE0 else 3 if dati[-k] < 0xF0 else 4):
                manca = k
            if not 0x80 <= dati[-k] < 0xC0:   # l'inizio di una lettera, o una lettera semplice
                break
        self.resto = dati[len(dati) - manca:]
        return _in_chiaro(dati[:len(dati) - manca])


def _lettere_vecchie() -> tuple[int, ...]:
    """Le tabelle delle lettere di questo Windows: quella del terminale e quella dei programmi."""
    if os.name != "nt":
        return ()
    k = ctypes.windll.kernel32
    return int(k.GetOEMCP()), int(k.GetACP())


def comando(radice: Path, testo: str, secondi: int = 60, ingresso: str = "", segno: str = "", git_ok: bool = False) -> str:
    """segno: chi lo chiede lo riconosce cosi', per fermare solo questo (ferma_comandi). git_ok: l'utente ha gia' detto di si' ai
    programmi che questo progetto fa partire da git."""
    testo = (testo or "").strip()
    if not testo:
        raise ErrorePC("Comando vuoto.")
    _mai_sul_pc(testo, radice)
    if not git_ok:
        _programmi_di_git(radice, testo)
    secondi = max(5, min(int(secondi or 60), TEMPO_COMANDO))
    opzioni: dict = {}
    if os.name == "nt":
        opzioni["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    ambiente = {**ambiente_utente(), "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "NO_COLOR": "1", "CI": "1", **pc_git.ambiente(testo, radice), **_solo_da_fuori(testo)}
    inizio = time.time()
    try:
        # «ingresso»: le risposte che l'utente scriverebbe (per provare davvero un programma che chiede input).
        dati = (ingresso if ingresso.endswith("\n") else ingresso + "\n").encode("utf-8") if ingresso else None
        if os.name == "nt":
            opzioni["creationflags"] |= getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x200) | _PARTE_FERMO
        else:
            opzioni["start_new_session"] = True
        da_lanciare, nella_shell = _per_il_terminale(testo)
        p = subprocess.Popen(da_lanciare, shell=nella_shell, cwd=str(radice), env=ambiente, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, stdin=subprocess.PIPE if dati else subprocess.DEVNULL, **opzioni)
        _PROCESSI[p] = (_in_gruppo(p) if os.name == "nt" else 0, segno)
        if segno and segno in _FERMATI:  # «Stop» arrivato mentre il comando stava partendo
            _uccidi_albero(p)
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
            uscita = _in_chiaro(out) + _in_chiaro(err)
            return f"Fermato dopo {secondi} secondi (non finiva). Ultima uscita:\n{uscita[-MAX_USCITA:]}"
        finally:
            if gruppo := _PROCESSI.pop(p, (0, ""))[0]:
                ctypes.WinDLL("kernel32").CloseHandle(ctypes.c_void_p(gruppo))
    except OSError as exc:
        raise ErrorePC(f"Il comando non parte: {exc}") from None
    r = subprocess.CompletedProcess(testo, p.returncode, out, err)
    uscita, errori = _in_chiaro(r.stdout), _in_chiaro(r.stderr)
    tutto = uscita + (("\n[errori]\n" + errori.rstrip() + (_come_si_dice_qui(testo, errori) if p.returncode else "")) if errori.strip() else "")
    if len(tutto) > MAX_USCITA:
        tutto = "… (inizio tagliato)\n" + tutto[-MAX_USCITA:]
    return f"Codice di uscita {r.returncode} ({time.time() - inizio:.1f} s).\n{tutto.strip() or '(nessuna uscita)'}"


# I comandi in corso: processo -> (il suo gruppo su Windows, il segno di chi l'ha chiesto). «Stop» in chat chiude i suoi.
_PROCESSI: dict = {}
_FERMATI: deque = deque(maxlen=100)  # i segni dei comandi fermati
_PARTE_FERMO = 0x4    # CREATE_SUSPENDED: prima di partire entra nel suo gruppo


def _in_gruppo(p: subprocess.Popen) -> int:
    """Windows: mette il comando, ancora fermo, in un gruppo (job) e lo fa partire. Tutto quello che avviera' ci nasce
    dentro, e si chiude in un colpo solo: taskkill, col PC carico, a volte non finiva in tempo e il programma restava
    acceso. Chi finisce normalmente non cambia niente: un server lasciato in sottofondo resta acceso. 0 = niente gruppo."""
    k = ctypes.WinDLL("kernel32")
    if not getattr(p, "_handle", None):  # non e' un processo vero (nelle prove)
        return 0
    h = ctypes.c_void_p(int(p._handle))
    try:
        k.CreateJobObjectW.restype = ctypes.c_void_p
        gruppo = k.CreateJobObjectW(None, None)
        # JOBOBJECT_BASIC_LIMIT_INFORMATION con solo BREAKAWAY_OK: un programma che vuole uscire dal gruppo puo'
        limiti = (ctypes.c_uint64 * 8)()
        limiti[2] = 0x800
        k.SetInformationJobObject(ctypes.c_void_p(gruppo), 2, ctypes.byref(limiti), ctypes.sizeof(limiti))
        if gruppo and not k.AssignProcessToJobObject(ctypes.c_void_p(gruppo), h):
            k.CloseHandle(ctypes.c_void_p(gruppo))
            gruppo = 0
        return gruppo or 0
    except Exception:  # noqa: BLE001 - senza gruppo resta taskkill
        return 0
    finally:
        ctypes.WinDLL("ntdll").NtResumeProcess(h)


def ferma_comandi(segno: str = "") -> int:
    """Chiude il comando con quel segno (e i programmi che ha avviato), senza toccare quelli delle altre chat. Senza segno
    tutti, come chiede un Jack online di prima. Ritorna quanti."""
    if segno:
        _FERMATI.append(segno)
    in_corso = [p for p, (_, suo) in list(_PROCESSI.items()) if not segno or suo == segno]
    for p in in_corso:
        _uccidi_albero(p)
    return len(in_corso)


def _uccidi_albero(p: subprocess.Popen) -> None:
    """Chiude il processo e tutti quelli che ha avviato."""
    try:
        if gruppo := _PROCESSI.get(p, (0, ""))[0]:
            ctypes.WinDLL("kernel32").TerminateJobObject(ctypes.c_void_p(gruppo), 1)
        elif os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True, timeout=10,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        else:
            import signal
            os.killpg(p.pid, signal.SIGKILL)
    except Exception:  # noqa: BLE001 - gia' finito o non si puo': si prova almeno col processo principale
        pass
    with contextlib.suppress(Exception):
        p.kill()


def avvia(radice: Path, testo: str, git_ok: bool = False) -> str:
    """Avvia un programma in una finestra sua (giochi, finestre, server): non si aspetta che finisca.
    L'uscita la vede l'utente in quella finestra (o dal telefono, in «Schermo»)."""
    testo = (testo or "").strip()
    if not testo:
        raise ErrorePC("Comando vuoto.")
    _mai_sul_pc(testo, radice)
    if not git_ok:
        _programmi_di_git(radice, testo)
    ambiente = {**ambiente_utente(), "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", **pc_git.ambiente(testo, radice)}
    if os.name == "nt":
        # Una finestra del terminale che resta aperta alla fine, per leggere errori e risultati.
        subprocess.Popen(f'cmd /k "{testo}"', cwd=str(radice), env=ambiente,
                         creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0x10))
    else:
        subprocess.Popen(testo, shell=True, cwd=str(radice), env=ambiente, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return f"Avviato{' in una finestra a parte' if os.name == 'nt' else ''}: {testo}"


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


_QUALI_IMPOSTAZIONI = "Impostazione sconosciuta: luminosita, volume, muto, blocca, spegni_schermo, batteria, disco, computer, avvio, tema, sfondo, schermo_si_spegne, pc_si_sospende, doppio_clic, velocita_mouse, mano_mouse, grandezza_freccia, estensioni_file o file_nascosti."


def sistema(cosa: str, valore=None) -> dict:
    """Le impostazioni del PC che Jack cambia su richiesta: luminosita', volume, muto, blocca, schermo, batteria; tema, sfondo e tempi (impostazioni_pc.py)."""
    from . import impostazioni_pc
    cosa = str(cosa or "").strip().lower().replace("à", "a").replace("'", "")
    cosa = {"luce": "luminosita", "silenzia": "muto", "audio": "muto", "blocca_pc": "blocca", "schermo_spento": "spegni_schermo"}.get(cosa, cosa)
    muto = str(valore or "").strip().lower() not in _NO if cosa == "muto" else None
    fatta = impostazioni_pc.nuova(cosa, valore)
    if fatta is None and not _windows():
        fatta = impostazioni_pc.altrove("volume" if cosa == "muto" else cosa, valore, muto)
    if fatta is not None:
        return fatta
    if not _windows():
        raise ErrorePC(_QUALI_IMPOSTAZIONI)
    if cosa == "luminosita":
        return luminosita(valore)
    if cosa in ("volume", "muto"):
        return volume(valore if cosa == "volume" else None, muto)
    if cosa == "batteria":
        return batteria()
    import ctypes
    if cosa == "blocca":
        ctypes.windll.user32.LockWorkStation()
        return {"testo": "PC bloccato: per riaprirlo serve il PIN o la password di Windows."}
    if cosa == "spegni_schermo":
        ctypes.windll.user32.PostMessageW(0xFFFF, 0x0112, 0xF170, 2)
        return {"testo": "Schermo spento adesso: si riaccende muovendo il mouse o premendo un tasto. Dopo quanto si spegne da solo non e' cambiato (quello e' schermo_si_spegne)."}
    raise ErrorePC(_QUALI_IMPOSTAZIONI)


# ------------------------------------------------------------------ smistamento

def esegui(azione: str, a: dict) -> dict:
    """Unico ingresso (dal server o dall'agente): ritorna {"ok": True, ...} o {"ok": False, "errore": ...}."""
    chi = insieme.chi_da(a)  # la chat che lo chiede (None: un Jack online di prima)
    segno = insieme.ADESSO.set(chi)
    try:
        return _esegui(azione, a, chi)
    finally:
        insieme.ADESSO.reset(segno)


def _esegui(azione: str, a: dict, chi: insieme.Chi | None) -> dict:
    try:
        if azione == "info":
            return {"ok": True, **info()}
        if azione == "cartelle":
            return {"ok": True, **cartelle(str(a.get("percorso") or ""))}
        if azione == "spazio":
            return {"ok": True, **spazio(str(a.get("nome") or ""))}
        if azione == "sistema":
            return {"ok": True, **sistema(str(a.get("cosa") or ""), a.get("valore"))}
        if azione == "file_pc":
            from . import file_pc  # le cartelle dell'utente: Desktop, Download, Documenti...
            return file_pc.esegui(a)
        if azione == "ferma_comandi":
            return {"ok": True, "fermati": ferma_comandi(str(a.get("segno") or ""))}
        if azione in ("sveglia", "rete"):
            from . import pc_rete  # accendere un altro PC di casa (Wake-on-LAN)
            return pc_rete.sveglia(a) if azione == "sveglia" else {"ok": True, "rete": pc_rete.per_server()}
        if azione == "comando_pc":
            # Un comando sul PC fuori da una cartella di progetto: parte dalla cartella dell'utente.
            return {"ok": True, "testo": comando(_casa(), str(a.get("comando") or ""), int(a.get("secondi") or 60),
                                                 segno=str(a.get("segno") or ""), git_ok=bool(a.get("git_ok")))}
        if azione.startswith("browser_"):
            from . import pc_browser  # il browser di Jack, comandato da dentro (niente mouse vero)
            return pc_browser.esegui(azione, a)
        if azione.startswith("schermo_"):
            from . import pc_schermo  # mss, Pillow e pyautogui servono solo qui
            return pc_schermo.esegui(azione, a)
        if azione.startswith("copia_"):
            from . import copia_pc  # la sessione temporanea di Jack Code
            return {"ok": True, **copia_pc.esegui(azione, a, chi)}
        radice = radice_valida(str(a.get("cartella") or ""))
        percorso = str(a.get("percorso") or "")
        if azione.startswith("attivita_"):
            from . import attivita  # programmi che restano accesi, e il terminale del pannello
            return attivita.esegui(azione, a, radice)
        _presente(radice, chi)
        if azione == "schema":
            return {"ok": True, "testo": schema(radice), "altri": altri(radice, chi)}
        if azione == "altri":
            return {"ok": True, "altri": altri(radice, chi, float(a.get("entro") or 3600))}
        if azione == "elenca":
            testo = elenca(radice, percorso)
            if chi:
                _VISTI.letto(chi.chat, _nome(risolvi(radice, percorso)), "cartella")
            return {"ok": True, "testo": testo}
        if azione == "leggi":
            return {"ok": True, "testo": leggi(radice, percorso, int(a.get("da") or 0), int(a.get("a") or 0), chi)}
        if azione == "cerca_file":
            return {"ok": True, "testo": cerca_file(radice, str(a.get("nome") or ""))}
        if azione == "cerca_testo":
            return {"ok": True, "testo": cerca_testo(radice, str(a.get("testo") or ""), str(a.get("estensione") or ""))}
        if azione == "scrivi":
            vista, base = a.get("vista"), a.get("base")
            return {"ok": True, **scrivi(radice, percorso, str(a.get("contenuto") or ""), chi,
                                         None if vista is None else str(vista), None if base is None else str(base),
                                         bool(a.get("forza")), str(a.get("tieni") or ""))}
        if azione == "modifica":
            return {"ok": True, **modifica(radice, percorso, str(a.get("vecchio") or ""), str(a.get("nuovo") or ""),
                                           bool(a.get("tutte")), chi)}
        if azione == "elimina":
            return {"ok": True, **elimina(radice, percorso, chi)}
        if azione == "ripristina":
            return {"ok": True, **ripristina(radice, percorso, chi, bool(a.get("forza")), int(a.get("da_secondi") or 0), bool(a.get("solo_prove")))}
        if azione == "grezzo":
            return {"ok": True, **grezzo(radice, percorso, str(a.get("vista") or ""))}
        if azione == "modifiche":
            sue = _della_sessione(radice, float(a.get("da") or 0), chi)
            return {"ok": True, "file": modifiche(radice, sue=sue), "mancano": "" in sue}
        if azione == "differenze":
            return {"ok": True, **differenze(radice, percorso, float(a.get("da") or 0), chi)}
        if azione == "riporta":
            return {"ok": True, **riporta(radice, percorso, float(a.get("da") or 0), chi, bool(a.get("forza")))}
        if azione == "rimetti":
            return {"ok": True, **rimetti(radice, percorso, chi)}
        if azione == "comando":
            cambia = DaUnComando(radice, str(a.get("comando") or ""), chi)
            try:
                testo = comando(radice, str(a.get("comando") or ""), int(a.get("secondi") or 60),
                                str(a.get("ingresso") or ""), str(a.get("segno") or ""), bool(a.get("git_ok")))
            except BaseException:
                cambia.fine(False)
                raise
            return {"ok": True, "testo": testo, "cambiati": cambia.fine(), "salvati": cambia.salvati}
        if azione == "avvia":
            return {"ok": True, "testo": avvia(radice, str(a.get("comando") or ""), bool(a.get("git_ok")))}
        if azione == "voci":
            return {"ok": True, "voci": voci(radice, percorso)}
        return {"ok": False, "errore": "Azione sconosciuta."}
    except ErrorePC as exc:
        return {"ok": False, "errore": str(exc), **exc.dati}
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
