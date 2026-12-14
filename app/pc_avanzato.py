"""Poteri in piu' di Jack sul PC: vedere lo schermo, mouse e tastiera, comandi del
terminale, documenti Word/Excel/PDF. Usati da pc.py con le stesse regole di sempre:
cartelle consentite, file protetti, copie di sicurezza e conferma per le azioni rischiose.

Sicurezza in piu':
- mouse e tastiera: se sposti il mouse nell'angolo in alto a sinistra dello schermo,
  pyautogui si ferma subito (freno di emergenza);
- comandi: niente comandi distruttivi noti (formattare dischi, cancellare tutto...) e
  niente comandi che nominano chiavi/credenziali; il resto passa dalla conferma.
"""
from __future__ import annotations

import base64
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

LARGHEZZA_SCREENSHOT = 1280
from . import elementi, mano

PREFISSO_SCHERMO = "IMMAGINE_SCHERMO:"
MAX_OUTPUT = 12000


class Errore(Exception):
    pass


# ------------------------------------------------------------------ schermo

def _scala(larghezza_reale: int) -> float:
    return max(1.0, larghezza_reale / LARGHEZZA_SCREENSHOT)


def finestre_aperte() -> list[str]:
    try:
        import pygetwindow

        titoli = [t.strip() for t in pygetwindow.getAllTitles() if t and t.strip()]
        attiva = pygetwindow.getActiveWindow()
        nome_attiva = attiva.title.strip() if attiva and attiva.title else ""
    except Exception:
        return []
    visti, out = set(), []
    for t in titoli:
        if t not in visti and t not in ("Program Manager",):
            visti.add(t)
            out.append(("» " if t == nome_attiva else "") + t)
    return out[:25]


def porta_davanti(*pezzi: str) -> bool:
    """La prima finestra col titolo che contiene uno di quei nomi torna davanti (anche se abbassata)."""
    if os.name != "nt" or os.environ.get("JACK_SENZA_CORNICE"):  # nelle prove non si toccano le finestre vere
        return False
    try:
        import ctypes

        import pygetwindow

        for pezzo in pezzi:
            for f in pygetwindow.getAllWindows():
                if pezzo.lower() not in (f.title or "").lower():
                    continue
                u = ctypes.windll.user32
                if u.IsIconic(f._hWnd):
                    u.ShowWindow(f._hWnd, 9)  # ripristina
                u.keybd_event(0x12, 0, 0, 0)  # un tocco di Alt: senza, Windows non lascia cambiare finestra
                u.SetForegroundWindow(f._hWnd)
                u.keybd_event(0x12, 0, 2, 0)
                time.sleep(0.4)
                return True
    except Exception:  # noqa: BLE001
        pass
    return False


def guarda_schermo() -> tuple[str, str]:
    """Screenshot dello schermo principale, rimpicciolito: lo descrive poi un modello che vede
    le immagini (vedi ai_router). Le coordinate restano quelle dell'immagine: pc_clicca le
    riporta da sola alla dimensione vera dello schermo."""
    try:
        import mss
        from PIL import Image
    except ImportError as exc:
        raise Errore("Mancano i componenti per vedere lo schermo (mss, Pillow).") from exc
    with mss.mss() as sct:
        mon = sct.monitors[1]
        grezzo = sct.grab(mon)
        img = Image.frombytes("RGB", grezzo.size, grezzo.bgra, "raw", "BGRX")
    scala = _scala(img.width)
    if scala > 1:
        img = img.resize((round(img.width / scala), round(img.height / scala)), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=60)
    dati = {
        "larghezza": img.width, "altezza": img.height,
        "finestre": finestre_aperte(),
        "immagine": "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode(),
    }
    return PREFISSO_SCHERMO + json.dumps(dati), "Guardato lo schermo"


# ------------------------------------------------------------------ mouse e tastiera

def _pyautogui():
    try:
        import pyautogui
    except ImportError as exc:
        raise Errore("Manca il componente per mouse e tastiera (pyautogui).") from exc
    pyautogui.FAILSAFE = True  # mouse nell'angolo in alto a sinistra = stop
    pyautogui.PAUSE = 0.08
    pyautogui.MINIMUM_SLEEP = 0.01  # di suo si muove a 20 scatti al secondo: cosi' scorre liscio
    return pyautogui


def _punto_reale(x, y) -> tuple[int, int]:
    pg = _pyautogui()
    larghezza, altezza = pg.size()
    s = _scala(larghezza)
    try:
        xr, yr = round(float(x) * s), round(float(y) * s)
    except (TypeError, ValueError) as exc:
        raise Errore("Coordinate non valide: servono numeri (x, y) presi dall'ultimo pc_guarda_schermo.") from exc
    if not (0 <= xr < larghezza and 0 <= yr < altezza):
        raise Errore("Quel punto è fuori dallo schermo: rifai pc_guarda_schermo e usa le sue coordinate.")
    return xr, yr


def clicca(x, y, tasto: str = "sinistro", doppio: bool = False) -> tuple[str, str]:
    pg = _pyautogui()
    mano.prima_di_agire()
    xr, yr = _punto_reale(x, y)
    bottone = "right" if str(tasto).lower().startswith(("d", "r")) else "left"
    mano.muovi(xr, yr, 0.55)  # si vede il cursore andare; se lo prendi tu, aspetta
    pg.click(xr, yr, clicks=2 if doppio else 1, interval=0.12, button=bottone)
    mano.mio()
    time.sleep(0.5)
    tipo = "Doppio clic" if doppio else ("Clic destro" if bottone == "right" else "Clic")
    return f"{tipo} fatto in ({x}, {y}). Se serve controllare il risultato, guarda di nuovo lo schermo.", f"{tipo} sullo schermo"


def clicca_elemento(numero, nome: str, tasto: str = "sinistro", doppio: bool = False) -> tuple[str, str]:
    """Clic su un comando scelto per nome dall'elenco di pc_elementi (vedi elementi.py)."""
    pg = _pyautogui()
    mano.prima_di_agire()
    try:
        e = elementi.elemento(numero, nome)
    except elementi.Errore as exc:
        raise Errore(str(exc)) from exc
    bottone = "right" if str(tasto).lower().startswith(("d", "r")) else "left"
    mano.muovi(e["x"], e["y"], 0.35)
    pg.click(e["x"], e["y"], clicks=2 if doppio else 1, interval=0.12, button=bottone)
    mano.mio()
    time.sleep(0.4)
    detto = (e["n"] or "campo senza nome")[:50]
    return f"Cliccato «{detto}». Se serve controllare il risultato, guarda lo schermo.", f"Clic su «{detto}»"


def guarda_elementi(cerca: str = "") -> tuple[str, str]:
    try:
        return elementi.leggi(cerca)
    except elementi.Errore as exc:
        raise Errore(str(exc)) from exc


MAC = sys.platform == "darwin"


def _negli_appunti(testo: str) -> None:
    if MAC:
        subprocess.run(["pbcopy"], input=testo.encode("utf-8"), capture_output=True, timeout=20,
                       env={**os.environ, "LANG": "it_IT.UTF-8"})
        return
    subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command",
         "[Console]::InputEncoding=[Text.Encoding]::UTF8; Set-Clipboard -Value ([Console]::In.ReadToEnd())"],
        input=testo.encode("utf-8"), capture_output=True, timeout=20,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def scrivi_testo(testo: str, invio: bool = False) -> tuple[str, str]:
    pg = _pyautogui()
    mano.prima_di_agire(tastiera=True)
    testo = str(testo or "")
    if not testo and not invio:
        raise Errore("Manca il testo da scrivere.")
    if len(testo) > 5000:
        raise Errore("Testo troppo lungo da scrivere a mano (massimo 5000 caratteri): per file lunghi usa pc_scrivi_file.")
    if testo:
        if testo.isascii() and len(testo) <= 200:
            for i in range(0, len(testo), 8):
                pg.write(testo[i:i + 8], interval=0.01)
                mano.mio()
                time.sleep(0.1)
                if mano.toccato():  # ha preso il mouse o la tastiera mentre scrivevo
                    mano.aspetta()
                    mano.mio()
                    return (f"PAUSA: l'utente ha usato il PC mentre scrivevi. Hai scritto solo «{testo[:i + 8]}». Guarda lo "
                            "schermo, controlla dove sei e scrivi il resto.", "Interrotto mentre scrivevo")
        else:  # lettere accentate e testi lunghi: si incolla, che e' anche piu' veloce
            _negli_appunti(testo)
            pg.hotkey("command" if MAC else "ctrl", "v")
            mano.mio()
    if invio:
        pg.press("enter")
        mano.mio()
    time.sleep(0.4)
    return f"Scritto ({len(testo)} caratteri){' e premuto Invio' if invio else ''}.", "Scritto con la tastiera"


_NOMI_TASTI = {
    "invio": "enter", "esc": "esc", "escape": "esc", "tab": "tab", "spazio": "space", "canc": "delete",
    "elimina": "delete", "backspace": "backspace", "su": "up", "giu": "down", "giù": "down",
    "sinistra": "left", "destra": "right", "maiusc": "shift", "windows": "win", "cmd": "win",
    "pagsu": "pageup", "paggiu": "pagedown", "inizio": "home", "fine": "end",
}


def premi_tasti(tasti: str) -> tuple[str, str]:
    pg = _pyautogui()
    combinazione = [t.strip().lower() for t in re.split(r"[+\s]+", str(tasti or "")) if t.strip()]
    if not combinazione or len(combinazione) > 4:
        raise Errore("Dimmi i tasti come 'ctrl+s', 'alt+tab', 'invio' o 'win+r'.")
    reali = [_NOMI_TASTI.get(t, t) for t in combinazione]
    if MAC:  # sul Mac le scorciatoie usano Comando, anche quando vengono dette «ctrl+s»
        reali = [{"win": "command", "ctrl": "command", "alt": "option"}.get(t, t) for t in reali]
    sconosciuti = [t for t in reali if t not in pg.KEY_NAMES]
    if sconosciuti:
        raise Errore(f"Tasto sconosciuto: {', '.join(sconosciuti)}.")
    if set(reali) >= {"ctrl", "alt", "delete"}:
        raise Errore("Ctrl+Alt+Canc non lo premo.")
    mano.prima_di_agire(tastiera=True)
    pg.hotkey(*reali)
    mano.mio()
    time.sleep(0.5)
    return f"Premuto {'+'.join(reali)}.", f"Premuto {'+'.join(reali)}"


def scorri(direzione: str = "giu", quantita: int = 5, x=None, y=None) -> tuple[str, str]:
    pg = _pyautogui()
    mano.prima_di_agire()
    passi = max(1, min(int(quantita or 5), 30)) * 120
    if x is not None and y is not None:
        mano.muovi(*_punto_reale(x, y), 0.35)
    pg.scroll(passi if str(direzione).lower().startswith("s") else -passi)
    mano.mio()
    time.sleep(0.4)
    return "Pagina scorsa.", "Scorso lo schermo"


# ------------------------------------------------------------------ luminosita' e volume


def imposta(cosa: str, valore) -> tuple[str, str]:
    try:
        v = max(0, min(int(valore), 100))
    except (TypeError, ValueError):
        raise Errore("Serve un numero da 0 a 100.") from None
    if MAC and cosa == "volume":
        subprocess.run(["osascript", "-e", f"set volume output volume {v}"], capture_output=True, timeout=20)
        return f"Volume impostato a {v}%.", f"Volume a {v}%"
    if os.name != "nt":
        raise Errore("Funziona solo sul PC Windows.")
    if cosa == "volume":
        import ctypes

        # Tasti multimediali: ogni pressione vale 2. Si scende a zero e si risale.
        def premi(tasto: int, volte: int) -> None:
            for _ in range(volte):
                ctypes.windll.user32.keybd_event(tasto, 0, 0, 0)
                ctypes.windll.user32.keybd_event(tasto, 0, 2, 0)

        premi(0xAE, 50)
        premi(0xAF, round(v / 2))
        return f"Volume impostato a circa {v}%.", f"Volume a {v}%"
    if cosa == "luminosita":
        script = ("$m=Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightnessMethods -ErrorAction Stop; "
                  f"$m | Invoke-CimMethod -MethodName WmiSetBrightness -Arguments @{{Timeout=[uint32]0; Brightness=[byte]{v}}} | Out-Null")
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], capture_output=True,
                           timeout=30, stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if r.returncode != 0:
            raise Errore("Questo schermo non permette di cambiare la luminosità da programma (succede coi monitor esterni).")
        return f"Luminosità impostata a {v}%.", f"Luminosità a {v}%"
    raise Errore("Posso regolare solo luminosità o volume.")


# ------------------------------------------------------------------ spegnimento e amministratore


def alimentazione(azione: str) -> tuple[str, str]:
    if os.name != "nt":
        raise Errore("Funziona solo sul PC Windows.")
    senza = {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0), "stdin": subprocess.DEVNULL}
    if azione in ("spegni", "riavvia"):
        r = subprocess.run(["shutdown", "/s" if azione == "spegni" else "/r", "/t", "30"], capture_output=True, timeout=20, **senza)
        if r.returncode != 0:
            raise Errore("Windows non ha accettato il comando (forse c'è già uno spegnimento in attesa).")
        verbo = "spegne" if azione == "spegni" else "riavvia"
        return (f"Il computer si {verbo} tra 30 secondi. Per fermarlo: pc_alimentazione con azione 'annulla'.",
                f"Il computer si {verbo} tra 30 secondi")
    if azione == "annulla":
        r = subprocess.run(["shutdown", "/a"], capture_output=True, timeout=20, **senza)
        if r.returncode != 0:
            raise Errore("Non c'era nessuno spegnimento in attesa.")
        return "Spegnimento annullato.", "Spegnimento annullato"
    if azione == "blocca":
        subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"], timeout=20, **senza)
        return "Schermo bloccato.", "Schermo bloccato"
    if azione == "sospendi":
        # Parte tra qualche secondo, cosi' la risposta fa in tempo a tornare.
        subprocess.Popen(["powershell", "-NoProfile", "-Command", "Start-Sleep 8; Add-Type -AssemblyName System.Windows.Forms; "
                          "[System.Windows.Forms.Application]::SetSuspendState('Suspend',$false,$false)"], **senza)
        return ("Il computer va in sospensione tra pochi secondi. Da sospeso non lo posso più raggiungere: va risvegliato a mano.",
                "Computer in sospensione")
    raise Errore("Azioni possibili: spegni, riavvia, sospendi, blocca, annulla.")


def comando_amministratore(comando: str, cartella: Path, attesa: int = 120) -> tuple[str, str]:
    """Esegue un comando come amministratore: Windows mostra la sua richiesta sullo schermo del
    PC e va accettata li'. Jack non puo' premerla al posto dell'utente."""
    motivo = controlla_comando(comando)
    if motivo:
        raise Errore(motivo)
    if os.name != "nt":
        raise Errore("Funziona solo sul PC Windows.")
    fd, uscita = tempfile.mkstemp(suffix=".txt")
    os.close(fd)

    def q(t: str) -> str:
        return str(t).replace("'", "''")

    interno = (f"Set-Location -LiteralPath '{q(cartella)}'; $ProgressPreference='SilentlyContinue'; "
               f"& {{ {comando} }} *>&1 | Out-File -LiteralPath '{q(uscita)}' -Encoding utf8")
    codificato = base64.b64encode(interno.encode("utf-16-le")).decode("ascii")
    esterno = ("$ErrorActionPreference='Stop'; Start-Process powershell -Verb RunAs -WindowStyle Hidden -Wait "
               f"-ArgumentList '-NoProfile','-EncodedCommand','{codificato}'")
    attesa = max(60, min(int(attesa or 120), 300))
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", esterno], capture_output=True,
                           timeout=attesa, stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        testo = Path(uscita).read_text(encoding="utf-8-sig", errors="replace")[-MAX_OUTPUT:]
    except subprocess.TimeoutExpired:
        raise Errore("Nessuno ha risposto alla richiesta di amministratore sul PC (o il comando è troppo lungo).") from None
    finally:
        Path(uscita).unlink(missing_ok=True)
    if r.returncode != 0:
        raise Errore("Richiesta di amministratore rifiutata o non accettata sullo schermo del PC.")
    corto = comando if len(comando) <= 70 else comando[:70] + "…"
    return f"Eseguito come amministratore.\nOutput:\n{testo or '(vuoto)'}", f"Eseguito da amministratore: {corto}"


# ------------------------------------------------------------------ terminale

_VIETATI = [
    r"\bformat-volume\b", r"(?<![-\w])format(\.com)?\s+[a-z]:", r"\bdiskpart\b", r"\bbcdedit\b", r"\bcipher\s+/w", r"vssadmin\s+delete",
    r"clear-disk", r"initialize-disk",
    r"remove-item\b.*\s[a-z]:\\?\s*(-|$)", r"\brm\s+-rf\s+/", r"\brd\s+/s\s+/q\s+[a-z]:\\?\s*$",
    r"reg\s+delete\s+hk(lm|ey_local_machine)", r"set-executionpolicy\s+unrestricted",
]
def controlla_comando(comando: str) -> str | None:
    c = (comando or "").strip()
    if not c:
        return "Manca il comando."
    if len(c) > 4000:
        return "Comando troppo lungo."
    basso = c.lower()
    for pat in _VIETATI:
        if re.search(pat, basso):
            return "Questo comando può cancellare dischi o rompere l'avvio di Windows: non lo eseguo. Per spegnere o riavviare usa pc_alimentazione."
    return None


def esegui_comando(comando: str, cartella: Path, attesa: int = 60, sottofondo: bool = False) -> tuple[str, str]:
    motivo = controlla_comando(comando)
    if motivo:
        raise Errore(motivo)
    if os.name == "nt":
        argv = ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command",
                "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $ProgressPreference='SilentlyContinue'; " + comando]
        opzioni = {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}
    else:
        argv = ["bash", "-lc", comando]
        opzioni = {}
    corto = comando if len(comando) <= 70 else comando[:70] + "…"
    if sottofondo:
        registro = cartella / f".jack_comando_{int(time.time())}.log"
        with open(registro, "wb") as f:
            proc = subprocess.Popen(argv, cwd=cartella, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, **opzioni)
        time.sleep(3)
        stato = "è ancora in esecuzione" if proc.poll() is None else f"è già terminato (codice {proc.returncode})"
        inizio = registro.read_text(encoding="utf-8", errors="replace")[-3000:]
        return (f"Avviato in sottofondo (processo {proc.pid}) in {cartella}: {stato}. L'output va in {registro}.\n"
                f"Prime righe:\n{inizio or '(ancora niente)'}"), f"Avviato in sottofondo: {corto}"
    attesa = max(5, min(int(attesa or 60), 300))
    try:
        r = subprocess.run(argv, cwd=cartella, capture_output=True, timeout=attesa, stdin=subprocess.DEVNULL, **opzioni)
    except subprocess.TimeoutExpired:
        return (f"Il comando ci ha messo più di {attesa} secondi ed è stato fermato. Se deve restare acceso "
                "(un server, un watcher), rilancialo con sottofondo=true."), f"Comando fermato (troppo lungo): {corto}"
    uscita = (r.stdout or b"").decode("utf-8", "replace")
    errori = (r.stderr or b"").decode("utf-8", "replace")
    testo = f"Cartella: {cartella}\nCodice di uscita: {r.returncode}\nOutput:\n{uscita[-MAX_OUTPUT:] or '(vuoto)'}"
    if errori.strip():
        testo += f"\nErrori:\n{errori[-4000:]}"
    return testo, f"Eseguito: {corto}"


# ------------------------------------------------------------------ documenti

ESTENSIONI_DOCUMENTI = {".docx", ".xlsx", ".xlsm", ".pptx", ".pdf"}


def leggi_documento(p: Path, max_caratteri: int) -> str:
    from . import attachments

    dati = p.read_bytes()
    est = p.suffix.lower()
    try:
        if est == ".pdf":
            return attachments.extract_pdf_text(dati, max_chars=max_caratteri)
        if est == ".docx":
            return attachments.extract_docx_text(dati, max_chars=max_caratteri)
        if est in (".xlsx", ".xlsm"):
            return _leggi_excel(p, max_caratteri)
        if est == ".pptx":
            return attachments.extract_pptx_text(dati, max_chars=max_caratteri)
    except attachments.AttachmentError as exc:
        raise Errore(str(exc)) from exc
    raise Errore("Tipo di documento non supportato.")


def _leggi_excel(p: Path, max_caratteri: int) -> str:
    """Con i riferimenti delle celle (A1, B2...), cosi' Jack sa dove scrivere dopo."""
    from openpyxl import load_workbook

    # Due letture: i valori calcolati (come li vede Excel) e le formule, per le celle con una
    # formula mai calcolata (es. appena scritta da Jack: Excel la calcola alla prossima apertura).
    wb = load_workbook(p, data_only=True, read_only=True)
    formule = load_workbook(p, read_only=True)
    righe = []
    for ws in wb.worksheets:
        righe.append(f"## Foglio «{ws.title}»")
        wf = formule[ws.title]
        for riga, riga_f in zip(ws.iter_rows(), wf.iter_rows()):
            celle = []
            for c, cf in zip(riga, riga_f):
                if c.value not in (None, ""):
                    extra = f" ({cf.value})" if isinstance(cf.value, str) and cf.value.startswith("=") else ""
                    celle.append(f"{c.coordinate}={c.value}{extra}")
                elif isinstance(cf.value, str) and cf.value.startswith("="):
                    celle.append(f"{cf.coordinate}={cf.value}")
            if celle:
                righe.append("  ".join(celle))
            if sum(len(r) for r in righe) > max_caratteri:
                righe.append("[… foglio lungo, troncato]")
                break
    wb.close()
    formule.close()
    return "\n".join(righe)[:max_caratteri]


def _paragrafi_word(doc):
    yield from doc.paragraphs
    for tabella in doc.tables:
        for riga in tabella.rows:
            for cella in riga.cells:
                yield from cella.paragraphs


def modifica_word(p: Path, cerca: str, sostituisci: str, tutte: bool) -> int:
    """Sostituisce testo in un .docx tenendo lo stile del paragrafo (se il testo cade dentro
    un solo pezzo di formattazione, la tiene anche quella)."""
    from docx import Document

    doc = Document(p)
    contati = 0
    for par in _paragrafi_word(doc):
        if cerca not in par.text:
            continue
        fatto = False
        for run in par.runs:  # caso semplice: il testo sta tutto in un pezzo
            if cerca in run.text:
                volte = run.text.count(cerca) if tutte else 1
                run.text = run.text.replace(cerca, sostituisci, -1 if tutte else 1)
                contati += volte
                fatto = True
                if not tutte:
                    break
        if not fatto and par.runs:  # il testo attraversa piu' pezzi: si unisce il paragrafo
            volte = par.text.count(cerca) if tutte else 1
            nuovo = par.text.replace(cerca, sostituisci, -1 if tutte else 1)
            par.runs[0].text = nuovo
            for run in par.runs[1:]:
                run.text = ""
            contati += volte
        if contati and not tutte:
            break
    if contati:
        doc.save(p)
    return contati


def crea_word(p: Path, contenuto: str) -> None:
    from docx import Document

    doc = Document()
    for riga in contenuto.split("\n"):
        r = riga.rstrip()
        if r.startswith("# "):
            doc.add_heading(r[2:], level=1)
        elif r.startswith("## "):
            doc.add_heading(r[3:], level=2)
        elif r.startswith(("- ", "* ")):
            doc.add_paragraph(r[2:], style="List Bullet")
        else:
            doc.add_paragraph(r)
    doc.save(p)


def _valore_cella(v: str):
    t = str(v)
    if t.startswith("="):
        return t  # formula
    try:
        return int(t) if re.fullmatch(r"-?\d+", t) else float(t.replace(",", ".")) if re.fullmatch(r"-?\d+[.,]\d+", t) else t
    except ValueError:
        return t


def crea_excel(p: Path, contenuto: str) -> None:
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    for riga in contenuto.splitlines():
        sep = "\t" if "\t" in riga else ";"
        ws.append([_valore_cella(c.strip()) for c in riga.split(sep)])
    wb.save(p)


def scrivi_celle_excel(p: Path, celle: dict, foglio: str | None) -> int:
    from openpyxl import load_workbook

    if not isinstance(celle, dict) or not celle:
        raise Errore("Servono le celle da scrivere, per esempio {\"B2\": 30, \"C5\": \"=SOMMA(B1:B4)\"}.")
    if len(celle) > 500:
        raise Errore("Troppe celle in una volta (massimo 500).")
    wb = load_workbook(p, keep_vba=p.suffix.lower() == ".xlsm")
    if foglio:
        if foglio not in wb.sheetnames:
            raise Errore(f"Il foglio «{foglio}» non c'è. Fogli: {', '.join(wb.sheetnames)}.")
        ws = wb[foglio]
    else:
        ws = wb.active
    for rif, valore in celle.items():
        if not re.fullmatch(r"[A-Za-z]{1,3}[1-9]\d{0,6}", str(rif)):
            raise Errore(f"«{rif}» non è una cella valida (es. B2).")
        ws[str(rif).upper()] = _valore_cella(valore) if isinstance(valore, str) else valore
    wb.save(p)
    return len(celle)
