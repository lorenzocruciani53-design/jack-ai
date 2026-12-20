"""Jack per Windows e per Mac: una finestra tutta sua che apre Jack (il sito pubblico), senza barre
del browser. Si compila con PyInstaller: un solo Jack.exe su Windows (.github/workflows/build-windows.yml)
e Jack.app sul Mac (.github/workflows/build-mac.yml). Chi lo scarica dalla pagina /scarica lo apre e
basta, senza installare Python.

Sul Mac: i dati stanno in ~/Library/Application Support/Jack; «Jack in sottofondo» parte all'accesso
(LaunchAgent) senza icona; l'aggiornamento si scarica mentre usi Jack e si applica alla riapertura.

- L'accesso e le scelte restano salvati in %LOCALAPPDATA%\\Jack (come in un browser).
- Mentre il server si sveglia (il piano gratuito di Render dorme dopo un po') si vede un
  caricamento con il logo invece di una pagina bianca.
- I link esterni si aprono nel browser vero; i file esportati si possono scaricare.
- Serve WebView2, gia' presente in Windows 10 e 11 aggiornati.
- Jack Code: la prima volta che entri con un account che ha Jack Code la pagina chiede «Avviare la
  connessione?»; col si' questo computer si collega a quell'account (app/agente_pc.py), prende un nome
  (PC1, PC2...) e da li' in poi si collega da solo. Dal telefono Jack ci lavora sui
  file, ne vede lo schermo e lo puo' usare. Il collegamento lo tiene acceso «Jack in sottofondo»
  (Jack.exe --sfondo): parte con Windows, resta anche a finestra chiusa e ha la sua icona vicino
  all'orologio (Apri Jack, Scollega per ora / Ricollega, Scollega per sempre, Esci). «Per ora» si
  ricollega con un tocco da qualunque dispositivo; «per sempre» lo toglie finche' non lo chiedi da qui.
- Jack.exe --cornice e' la cornice animata che si vede quando Jack usa lo schermo (app/cornice.py).
- Si aggiorna da solo: all'avvio guarda se su GitHub c'e' un Jack.exe piu' nuovo, lo scarica in
  sottofondo e lo mette al posto di questo; dalla volta dopo si apre quello (logo compreso).
"""
from __future__ import annotations

import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

INDIRIZZO = os.environ.get("JACK_INDIRIZZO", "https://jack-ai-koka.onrender.com").rstrip("/")
MAC = sys.platform == "darwin"
DATI = (Path.home() / "Library" / "Application Support" / "Jack") if MAC else \
    Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Jack"
COMPILATO = bool(getattr(sys, "frozen", False))  # dentro Jack.exe (non nelle prove dal codice)
PORTA_SFONDO = 8795  # ne gira uno solo
# Come si accende Jack in sottofondo e come si riapre la finestra. Dentro Jack.exe e' Jack.exe stesso;
# l'app di Jack del progetto (scripts/app_jack.py) li cambia con i suoi. None = niente sottofondo.
COMANDO_SFONDO: list[str] | None = [sys.executable, "--sfondo"] if COMPILATO else None
COMANDO_APRI: list[str] | None = [sys.executable] if COMPILATO else None

# Gli aggiornamenti: la CI pubblica qui Jack.exe e versione.txt (il commit da cui e' compilato).
RILASCIO = "https://github.com/lorenzocruciani53-design/jack-ai/releases/download/jack-windows"
RILASCIO_MAC = "https://github.com/lorenzocruciani53-design/jack-ai/releases/download/jack-mac"
# Chiave pubblica degli aggiornamenti (Ed25519): un pacchetto nuovo si installa solo se la sua firma .firma e' buona
# con questa. La privata sta solo nel segreto JACK_FIRMA_AGGIORNAMENTI di GitHub (vedi desktop/firma_aggiornamento.py).
CHIAVE_AGGIORNAMENTI = "CjwVpI0neuKPVYscwdFv6RTodTo4yizDZ/aG1zIubvc="
AGENTE_MAC = Path.home() / "Library" / "LaunchAgents" / "com.lorenzocruciani.jack.sfondo.plist"

# Il collegamento del PC per Jack Code (nel progetto: app/agente_pc.py; dentro Jack.exe e' incluso).
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
try:
    from app import agente_pc
except Exception:  # noqa: BLE001 - senza, Jack si apre lo stesso (solo Jack Code non collega il PC)
    agente_pc = None


class Ponte:
    """Cio' che la pagina di Jack puo' chiedere all'app (window.pywebview.api.*). Accetta solo il
    server di Jack e un codice nel formato giusto: una pagina diversa non puo' dirottare il PC."""

    def stato_pc(self) -> dict:
        if agente_pc is None:
            return {"stato": "errore", "messaggio": "Questa versione dell'app non puo' collegare il PC.", "configurato": False}
        cfg = agente_pc.leggi_config()
        s = agente_pc.leggi_stato() if COMPILATO else agente_pc.STATO
        return {"stato": s.get("stato") or "spento", "messaggio": s.get("messaggio") or "", "nome": s.get("nome") or "",
                "configurato": bool(cfg), "pc_id": agente_pc.pc_id(), "rifiutato": agente_pc.rifiutato(),
                "utente": agente_pc.utente_del_codice(cfg["codice"]) if cfg else "", "sottofondo": COMPILATO,
                "pausa": bool(cfg) and agente_pc.in_pausa(), "host": socket.gethostname(),
                "sistema": "mac" if MAC else ("windows" if os.name == "nt" else "linux"), "da_spostare": da_spostare()}

    def collega_pc(self, server: str, codice: str) -> dict:
        if agente_pc is None:
            return self.stato_pc()
        if str(server or "").rstrip("/") != INDIRIZZO:
            return {**self.stato_pc(), "stato": "errore", "messaggio": "Indirizzo non valido."}
        codice = str(codice or "").strip()
        # Due formati: «jackpc.<utente>.<64 hex>» e, dal 20/12/2026, con il periodo in fondo («.p123»).
        if not re.fullmatch(r"jackpc\.[A-Za-z0-9_-]+\.[0-9a-f]{64}(?:\.p\d{1,6})?", codice):
            return {**self.stato_pc(), "stato": "errore", "messaggio": "Codice non valido."}
        agente_pc.metti_pausa(False)
        agente_pc.salva_config(INDIRIZZO, codice)
        agente_pc.segna_rifiuto(False)
        if COMPILATO:
            avvio_automatico(True)
            assicura_sfondo()
        else:
            agente_pc.avvia_in_thread(INDIRIZZO, codice)
        return self.stato_pc()

    def versione_app(self) -> dict:
        """C'e' (app nuova, che si aggiorna da sola) o manca (app vecchia): cosi' la pagina sa se
        proporre di scaricare il nuovo Jack.exe."""
        return {"versione": versione_mia(), "aggiornata": AGGIORNAMENTO.get("pronto", False)}

    def scollega_pc(self) -> dict:
        if agente_pc is not None:
            agente_pc.togli_config()
            agente_pc.metti_pausa(False, da_dire=False)
            agente_pc.segna_rifiuto(True)
            avvio_automatico(False)
            if not COMPILATO:
                agente_pc.ferma_thread()
        return self.stato_pc()


# ------------------------------------------------------------------ Aggiornamento da solo

AGGIORNAMENTO: dict = {}


def versione_mia() -> str:
    """Il commit da cui e' compilato questo Jack.exe ("" provando dal codice)."""
    try:
        return (Path(getattr(sys, "_MEIPASS", "")) / "versione.txt").read_text(encoding="utf-8").strip() if COMPILATO else ""
    except OSError:
        return ""


def firma_buona(file: Path, versione: str, indirizzo_firma: str) -> bool:
    """La firma del pacchetto scaricato e' quella di Jack? Senza firma, o con una firma sbagliata, no."""
    try:
        import base64
        import hashlib
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        with urllib.request.urlopen(indirizzo_firma, timeout=20) as r:
            firma = base64.b64decode(r.read(400).decode("ascii").strip())
        h = hashlib.sha256()
        with open(file, "rb") as f:
            for pezzo in iter(lambda: f.read(1 << 20), b""):
                h.update(pezzo)
        Ed25519PublicKey.from_public_bytes(base64.b64decode(CHIAVE_AGGIORNAMENTI)).verify(
            firma, f"jack-aggiornamento|{versione}|{h.hexdigest()}".encode())
        return True
    except Exception:  # noqa: BLE001 - niente firma, firma sbagliata o rete: niente aggiornamento
        return False


def _ultima_versione(rilascio: str, file: str = "versione.txt") -> str:
    try:
        with urllib.request.urlopen(f"{rilascio}/{file}", timeout=20) as r:
            ultima = r.read(100).decode("ascii", "replace").strip()
    except Exception:  # noqa: BLE001
        return ""
    return ultima if re.fullmatch(r"[0-9a-f]{40}", ultima) else ""


# ---- Mac: Jack.app non si puo' cambiare mentre gira (i pezzi si caricano man mano dal pacchetto). Il nuovo
# si scarica accanto (.Jack-nuovo.app) e prende il posto del vecchio alla prossima apertura, prima di tutto.

def pacchetto_mac() -> Path | None:
    """Jack.app che sta girando (None provando dal codice o se non e' un pacchetto vero)."""
    if not (MAC and COMPILATO):
        return None
    p = Path(sys.executable).resolve().parents[2]
    return p if p.suffix == ".app" else None


def da_spostare() -> bool:
    """Mac: Jack aperto direttamente da Download senza spostarlo in Applicazioni. macOS lo fa girare da una
    copia temporanea in sola lettura: niente aggiornamenti e niente avvio all'accesso finche' non lo sposti."""
    p = pacchetto_mac()
    return bool(p and ("AppTranslocation" in str(p) or not os.access(p.parent, os.W_OK)))


def applica_aggiornamento_mac() -> None:
    """All'apertura: se c'e' un Jack.app nuovo gia' scaricato, prende il posto di questo e si riparte da li'."""
    p = pacchetto_mac()
    if not p or da_spostare():
        return
    nuovo = p.with_name(".Jack-nuovo.app")
    vecchio = p.with_name(".Jack-vecchio.app")
    shutil.rmtree(vecchio, ignore_errors=True)
    eseguibile = nuovo / "Contents" / "MacOS" / p.stem
    if not eseguibile.is_file():
        return
    try:
        p.rename(vecchio)
        try:
            nuovo.rename(p)
        except OSError:
            vecchio.rename(p)
            raise
    except OSError:
        return
    shutil.rmtree(vecchio, ignore_errors=True)
    # Anche Jack in sottofondo deve ripartire dal pacchetto nuovo.
    try:
        pid = int((agente_pc.leggi_stato() if agente_pc else {}).get("pid") or 0)
        if pid and pid != os.getpid() and sfondo_acceso():
            os.kill(pid, 15)
            time.sleep(0.5)
    except (OSError, ValueError):
        pass
    os.execv(str(p / "Contents" / "MacOS" / p.stem), [str(p / "Contents" / "MacOS" / p.stem), *sys.argv[1:]])


def tipi_mac() -> list[str]:
    """Pacchetti adatti a questo Mac, il migliore prima. Coi chip Apple Jack Intel gira con Rosetta (macOS lo
    fa sembrare Intel): appena c'e' il pacchetto per i chip Apple passa a quello, che va piu' veloce."""
    import platform
    if platform.machine() == "arm64":
        return ["Apple"]
    try:
        rosetta = subprocess.run(["/usr/sbin/sysctl", "-n", "sysctl.proc_translated"], capture_output=True,
                                 text=True, timeout=5, stdin=subprocess.DEVNULL).stdout.strip() == "1"
    except Exception:  # noqa: BLE001
        rosetta = False
    return ["Apple", "Intel"] if rosetta else ["Intel"]


def scarica_aggiornamento_mac() -> None:
    p = pacchetto_mac()
    mia = versione_mia()
    if not p or not mia or da_spostare():
        return
    import tempfile
    for tipo in tipi_mac():
        ultima = _ultima_versione(RILASCIO_MAC, f"versione-{tipo}.txt")
        if ultima:
            break
    if not ultima or ultima == mia:
        return
    nome = f"Jack-Mac-{tipo}.zip"
    nuovo = p.with_name(".Jack-nuovo.app")
    try:
        with tempfile.TemporaryDirectory(dir=p.parent, prefix=".jack-") as tmp:
            archivio = Path(tmp) / nome
            with urllib.request.urlopen(f"{RILASCIO_MAC}/{nome}", timeout=60) as r, open(archivio, "wb") as f:
                shutil.copyfileobj(r, f, 1 << 20)
            if not firma_buona(archivio, ultima, f"{RILASCIO_MAC}/{nome}.firma"):
                raise ValueError("firma mancante o sbagliata")
            fuori = Path(tmp) / "fuori"
            subprocess.run(["/usr/bin/ditto", "-x", "-k", str(archivio), str(fuori)], check=True, timeout=120,
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            app = next(fuori.glob("*.app"))
            if not (app / "Contents" / "MacOS" / p.stem).is_file():
                raise ValueError("pacchetto strano")
            shutil.rmtree(nuovo, ignore_errors=True)
            app.rename(nuovo)
    except Exception:  # noqa: BLE001 - qualunque intoppo: si riprova la prossima volta
        shutil.rmtree(nuovo, ignore_errors=True)
        return
    AGGIORNAMENTO["pronto"] = True


def aggiorna_da_solo() -> None:
    """Scarica il Jack.exe nuovo, se c'e', e lo mette al posto di questo. Windows lascia rinominare
    un .exe aperto: questo diventa Jack-vecchio.exe (si cancella all'avvio dopo) e il nuovo prende il
    suo nome, quindi collegamenti, avvio con Windows e barra delle applicazioni restano validi.
    Qualunque intoppo (niente rete, cartella protetta, file strano) lascia tutto com'era."""
    if MAC:
        scarica_aggiornamento_mac()
        return
    mia = versione_mia()
    if not mia or os.name != "nt":
        return
    exe = Path(sys.executable)
    vecchio = exe.with_name(exe.stem + "-vecchio.exe")
    nuovo = exe.with_name(exe.stem + "-nuovo.exe")
    for resto in (vecchio, nuovo):  # avanzi della volta prima
        try:
            resto.unlink(missing_ok=True)
        except OSError:
            pass
    ultima = _ultima_versione(RILASCIO)
    if not ultima or ultima == mia:
        return
    try:
        with urllib.request.urlopen(f"{RILASCIO}/Jack.exe", timeout=60) as r, open(nuovo, "wb") as f:
            shutil.copyfileobj(r, f, 1 << 20)
        with open(nuovo, "rb") as f:
            if f.read(2) != b"MZ" or nuovo.stat().st_size < 5_000_000:
                raise ValueError("non e' un programma")
        if not firma_buona(nuovo, ultima, f"{RILASCIO}/Jack.exe.firma"):
            raise ValueError("firma mancante o sbagliata")
        exe.replace(vecchio)
        try:
            nuovo.replace(exe)
        except OSError:
            vecchio.replace(exe)  # si rimette a posto quello di prima
            raise
    except Exception:  # noqa: BLE001
        try:
            nuovo.unlink(missing_ok=True)
        except OSError:
            pass
        return
    AGGIORNAMENTO["pronto"] = True
    # Windows tiene le icone in memoria: senza questo il collegamento mostrerebbe ancora il logo vecchio.
    try:
        subprocess.Popen(["ie4uinit.exe", "-show"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, creationflags=0x08000000)
    except OSError:
        pass


# ------------------------------------------------------------------ Jack in sottofondo

def avvio_automatico(si: bool) -> None:
    """Jack in sottofondo parte all'accesso: su Windows con la chiave «Esegui» dell'utente, sul Mac con un
    LaunchAgent dell'utente (niente amministratore in nessuno dei due)."""
    if not COMANDO_SFONDO:
        return
    if MAC:
        _avvio_mac(si)
        return
    if os.name != "nt":
        return
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0,
                            winreg.KEY_SET_VALUE) as k:
            if si:
                winreg.SetValueEx(k, "Jack", 0, winreg.REG_SZ, subprocess.list2cmdline(COMANDO_SFONDO))
            else:
                try:
                    winreg.DeleteValue(k, "Jack")
                except FileNotFoundError:
                    pass
    except OSError:
        pass


def _avvio_mac(si: bool) -> None:
    import plistlib
    try:
        if not si or da_spostare():
            AGENTE_MAC.unlink(missing_ok=True)
            return
        AGENTE_MAC.parent.mkdir(parents=True, exist_ok=True)
        dati = {"Label": "com.lorenzocruciani.jack.sfondo", "ProgramArguments": list(COMANDO_SFONDO),
                "RunAtLoad": True, "ProcessType": "Background"}
        if not AGENTE_MAC.exists() or plistlib.loads(AGENTE_MAC.read_bytes()) != dati:
            AGENTE_MAC.write_bytes(plistlib.dumps(dati))
    except (OSError, ValueError):
        pass


def disinstalla() -> bool:
    """«Disinstalla Jack» (menu vicino all'orologio): niente piu' avvio all'accesso, PC scollegato per sempre e, appena
    Jack si chiude, via Jack.exe e i suoi dati (accesso salvato, cache). Tutto dell'utente: niente amministratore.
    Ritorna False se non c'e' niente da cancellare (prove dal codice, o non Windows)."""
    if agente_pc is not None:
        try:
            agente_pc.scollega_per_sempre()
        except Exception:  # noqa: BLE001
            pass
    avvio_automatico(False)
    if os.name != "nt" or not COMPILATO:
        return False
    exe = Path(sys.executable).resolve()
    base = Path(os.environ.get("LOCALAPPDATA") or "").resolve()
    dati = DATI.resolve()
    # ping al posto di timeout: timeout si ferma subito se non ha una tastiera (stdin chiuso).
    passi = ["ping -n 3 127.0.0.1 >nul", f'taskkill /f /im "{exe.name}" >nul 2>&1', "ping -n 3 127.0.0.1 >nul",
             f'del /f /q "{exe}"']
    if os.environ.get("LOCALAPPDATA") and dati.name == "Jack" and dati.parent == base:
        passi.append(f'rmdir /s /q "{dati}"')
    if any(c in str(x) for x in (exe, dati) for c in '%^"'):
        return False  # un carattere che il prompt dei comandi legge a modo suo: meglio non toccare niente
    subprocess.Popen(f'cmd /d /c "{" & ".join(passi)}"', close_fds=True, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     creationflags=0x00000008 | 0x08000000 | 0x00000200)  # staccato, senza finestra, gruppo suo
    return True


def sfondo_acceso() -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", PORTA_SFONDO))
        return False
    except OSError:
        return True
    finally:
        s.close()


def assicura_sfondo() -> None:
    """Se il PC e' collegato e Jack in sottofondo non gira, lo accende (staccato dalla finestra)."""
    if agente_pc is None:
        return
    if not COMANDO_SFONDO:
        ricollega_pc()  # dalle prove: il collegamento sta dentro la finestra
        return
    if not agente_pc.leggi_config() or sfondo_acceso():
        return
    avvio_automatico(True)
    if os.name == "nt":
        subprocess.Popen(COMANDO_SFONDO, close_fds=True, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=0x00000008 | 0x08000000 | 0x00000200)  # staccato, senza finestra, gruppo suo
    else:
        subprocess.Popen(COMANDO_SFONDO, close_fds=True, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def sfondo() -> int:
    """Jack.exe --sfondo: tiene il PC collegato a Jack anche a finestra chiusa, con un'icona
    vicino all'orologio per aprire Jack, scollegare il PC o chiudere tutto."""
    if agente_pc is None:
        return 0
    unico = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        unico.bind(("127.0.0.1", PORTA_SFONDO))
        unico.listen(1)
    except OSError:
        return 0  # gia' acceso
    fermo = threading.Event()
    threading.Thread(target=agente_pc.servizio, args=(INDIRIZZO, fermo), daemon=True, name="jack-sottofondo").start()
    if agente_pc.leggi_config():
        avvio_automatico(True)
    if MAC:
        # Sul Mac niente icona nella barra: un processo con l'icona conterebbe come Jack aperto e il clic
        # sull'app non aprirebbe la finestra. Si scollega dalla finestra di Jack (Jack Code > I tuoi PC).
        while not fermo.is_set():
            fermo.wait(3600)
        return 0
    vassoio(fermo)
    fermo.set()
    time.sleep(0.5)
    return 0


def _guardato() -> bool:
    """Lo schermo di questo PC lo sta guardando il telefono (o un altro computer) in questo momento?"""
    try:
        from app import cornice
        return cornice._remoto_ora()
    except Exception:  # noqa: BLE001
        return False


def _testo_stato() -> str:
    s = agente_pc.STATO
    if _guardato():
        return "Lo schermo e' guardato da un altro dispositivo"
    if not agente_pc.leggi_config():
        return "Questo PC non e' collegato"
    if agente_pc.in_pausa():
        return "Scollegato per ora"
    if s.get("stato") == "collegato":
        return f"Collegato come {s.get('nome') or 'PC'}"
    if s.get("stato") == "altrove":
        return "Collegato da un'altra app di Jack"
    return s.get("messaggio") or "Mi collego a Jack…"


def vassoio(fermo: threading.Event) -> None:
    """L'icona di Jack vicino all'orologio. Senza pystray si resta in sottofondo e basta."""
    try:
        import pystray
        from PIL import Image
    except Exception:  # noqa: BLE001
        while not fermo.is_set():
            fermo.wait(3600)
        return

    def apri(icon=None, item=None):
        if COMANDO_APRI:
            subprocess.Popen(COMANDO_APRI, close_fds=True)

    def pausa(si: bool):
        def fai(icon=None, item=None):
            agente_pc.metti_pausa(si)
            if icon:
                icon.title = f"Jack · {_testo_stato()}"
                icon.update_menu()
        return fai

    def scollega(icon=None, item=None):
        agente_pc.scollega_per_sempre()
        avvio_automatico(False)

    def collegato(item=None) -> bool:
        return bool(agente_pc.leggi_config())

    def esci(icon, item=None):
        fermo.set()
        icon.stop()

    def togli_jack(icon, item=None):
        disinstalla()
        esci(icon)

    try:
        immagine = Image.open(icona()) if icona() else Image.new("RGB", (64, 64), "black")
    except Exception:  # noqa: BLE001
        immagine = Image.new("RGB", (64, 64), "black")
    # Mentre lo schermo e' guardato da lontano l'icona ha un punto rosso: sul Mac non c'e' la cornice, e anche su
    # Windows chi e' davanti al PC lo vede sempre, anche a cornice chiusa.
    try:
        from PIL import ImageDraw
        guardato = immagine.convert("RGBA").resize((64, 64))
        ImageDraw.Draw(guardato).ellipse((38, 38, 62, 62), fill=(235, 50, 60, 255), outline=(255, 255, 255, 255), width=3)
    except Exception:  # noqa: BLE001
        guardato = immagine
    icon = pystray.Icon("Jack", immagine, "Jack", pystray.Menu(
        pystray.MenuItem(lambda item: _testo_stato(), None, enabled=False),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Apri Jack", apri, default=True),
        pystray.MenuItem("Ricollega questo PC", pausa(False), visible=lambda item: collegato() and agente_pc.in_pausa()),
        pystray.MenuItem("Scollega per ora", pausa(True), visible=lambda item: collegato() and not agente_pc.in_pausa()),
        pystray.MenuItem("Scollega per sempre", scollega, visible=collegato),
        pystray.MenuItem("Esci da Jack", esci),
        pystray.Menu.SEPARATOR,
        # Un passo in piu' (il sottomenu) al posto di una finestra «Sei sicuro?».
        pystray.MenuItem("Disinstalla Jack", pystray.Menu(
            pystray.MenuItem("Sì, togli Jack da questo PC", togli_jack),
        ), visible=lambda item: COMPILATO and os.name == "nt"),
    ))

    def aggiorna():
        prima = False
        while not fermo.is_set():
            try:
                ora = _guardato()
                if ora != prima:
                    icon.icon = guardato if ora else immagine
                    prima = ora
                icon.title = f"Jack · {_testo_stato()}"
                icon.update_menu()
            except Exception:  # noqa: BLE001
                pass
            fermo.wait(2)
        try:
            icon.stop()
        except Exception:  # noqa: BLE001
            pass

    threading.Thread(target=aggiorna, daemon=True).start()
    try:
        icon.run()
    except Exception:  # noqa: BLE001 - l'icona non parte (es. Mac senza barra dei menu): si resta in sottofondo
        while not fermo.is_set():
            fermo.wait(3600)


def ricollega_pc() -> None:
    """Se questo PC era gia' collegato a Jack Code, si ricollega subito (anche prima della pagina)."""
    if agente_pc is None:
        return
    cfg = agente_pc.leggi_config()
    if cfg and cfg.get("server", "").rstrip("/") == INDIRIZZO:
        agente_pc.avvia_in_thread(INDIRIZZO, cfg["codice"])

CARICAMENTO = """<!DOCTYPE html><html lang="it"><head><meta charset="utf-8">
<style>
  html, body { height: 100%; margin: 0; background: #1b1b1b; color: #ececec; font: 15px "Segoe UI", system-ui, sans-serif; }
  body { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 22px; }
  svg { width: 84px; height: 84px; animation: entra .5s ease-out, respira 2.4s ease-in-out .5s infinite; }
  p { margin: 0; color: #9a9a9a; animation: entra .6s ease-out .15s both; }
  @keyframes entra { from { opacity: 0; transform: translateY(6px) scale(.97); } }
  @keyframes respira { 50% { opacity: .55; } }
</style></head><body>
<svg viewBox="0 0 100 100" fill="none" stroke="currentColor" stroke-width="6">
  <ellipse cx="50" cy="50" rx="41" ry="14.5" transform="rotate(32 50 50)"/>
  <ellipse cx="50" cy="50" rx="41" ry="14.5" transform="rotate(-32 50 50)"/>
  <circle cx="50" cy="50" r="10.5" fill="currentColor" stroke="none"/>
  <circle cx="84.8" cy="28.3" r="10.5" fill="#1b1b1b" stroke="none"/>
  <circle cx="84.8" cy="28.3" r="6.8" fill="currentColor" stroke="none"/>
</svg>
<p>__TESTO__</p>
</body></html>"""


def pagina(testo: str) -> str:
    return CARICAMENTO.replace("__TESTO__", testo)


def server_sveglio(attesa: float = 75) -> bool:
    """Bussa a /salute finche' risponde (al massimo `attesa` secondi)."""
    fine = time.time() + attesa
    while time.time() < fine:
        try:
            with urllib.request.urlopen(f"{INDIRIZZO}/salute", timeout=20) as r:
                if r.status < 500:
                    return True
        except Exception:
            time.sleep(2)
    return False


def scurisci_barra(finestra) -> None:
    """Barra del titolo scura come Jack (Windows 11), invece di quella chiara di sistema."""
    if os.name != "nt":
        return
    try:
        import ctypes

        hwnd = 0
        nativa = getattr(finestra, "native", None)
        if nativa is not None:
            try:
                hwnd = int(nativa.Handle.ToInt64())
            except Exception:
                hwnd = 0
        hwnd = hwnd or ctypes.windll.user32.FindWindowW(None, "Jack")
        if not hwnd:
            return
        for attributo, valore in ((20, 1), (19, 1), (35, 0x001B1B1B), (34, 0x002A2A2A), (36, 0x00ECECEC)):
            v = ctypes.c_int(valore)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(hwnd), attributo, ctypes.byref(v), ctypes.sizeof(v))
    except Exception:
        pass


def icona() -> str | None:
    # Dentro Jack.exe i file aggiunti con --add-data stanno in sys._MEIPASS.
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    for p in (base / "jack.ico", base / "static" / "icons" / "jack.ico"):
        if p.exists():
            return str(p)
    return None


def main() -> None:
    applica_aggiornamento_mac()
    import webview

    try:
        webview.settings["ALLOW_DOWNLOADS"] = True
        webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
    except Exception:
        pass
    finestra = webview.create_window("Jack", html=pagina("Sto aprendo Jack…"), width=1200, height=820,
                                     min_size=(420, 560), background_color="#1B1B1B", js_api=Ponte())
    assicura_sfondo()
    if COMPILATO:
        threading.Thread(target=aggiorna_da_solo, daemon=True).start()
    try:
        finestra.events.shown += lambda: scurisci_barra(finestra)
    except Exception:
        pass

    def apri():
        if server_sveglio():
            finestra.load_url(f"{INDIRIZZO}/chat")
            return
        finestra.load_html(pagina("Jack non risponde: controlla la connessione a Internet e riapri l'app."))

    DATI.mkdir(parents=True, exist_ok=True)
    opzioni = {"private_mode": False, "storage_path": str(DATI / "profilo")}
    if os.name == "nt":
        opzioni["gui"] = "edgechromium"
    if icona():
        opzioni["icon"] = icona()
    try:
        webview.start(lambda: threading.Thread(target=apri, daemon=True).start(), **opzioni)
    except TypeError:  # pywebview vecchio, senza l'opzione icon
        opzioni.pop("icon", None)
        webview.start(lambda: threading.Thread(target=apri, daemon=True).start(), **opzioni)


if __name__ == "__main__":
    if "--cornice" in sys.argv:
        from app import cornice
        sys.exit(cornice.main())
    if "--sfondo" in sys.argv:
        sys.exit(sfondo())
    main()
