"""Jack per Windows, per Mac e per Linux: una finestra tutta sua che apre Jack (il sito pubblico), senza barre
del browser. Si compila con PyInstaller: un solo Jack.exe su Windows (.github/workflows/build-windows.yml),
Jack.app sul Mac (build-mac.yml) e un file solo, Jack-Linux.AppImage, che gira su ogni Linux (build-linux.yml).
Chi lo scarica dalla pagina /scarica lo apre e basta, senza installare Python.

Su Linux: i dati stanno in ~/.jack; «Jack in sottofondo» parte all'accesso (~/.config/autostart), come sul Mac
senza icona; la prima volta Jack si mette da solo nel menu dei programmi; l'aggiornamento prende il posto del file.

Sul Mac: i dati stanno in ~/Library/Application Support/Jack; «Jack in sottofondo» parte all'accesso
(LaunchAgent) senza icona; l'aggiornamento si scarica mentre usi Jack e si applica alla riapertura.

- L'accesso e le scelte restano salvati in %LOCALAPPDATA%\\Jack (come in un browser).
- Aprendo si vede il logo di Jack, nel tema scelto, e da li' continua la pagina (desktop/sigla.py): mai una scritta
  d'attesa. Senza rete Jack si apre lo stesso, con quello che e' rimasto nel computer.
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
- Si aggiorna da solo: all'avvio guarda se su GitHub c'e' un Jack.exe piu' nuovo (e firmato), lo scarica in
  sottofondo e lo mette al posto di questo; dalla volta dopo si apre quello (logo compreso). Su Windows lo
  guarda anche «Jack in sottofondo», ogni qualche ora, e quando il programma e' cambiato riparte da solo
  appena Jack non sta lavorando: cosi' non resta acceso per giorni quello vecchio.
- La prima volta che questo computer viene collegato a un account lo chiede una finestra del programma
  (non della pagina), col nome dell'account: una pagina non puo' collegarlo di nascosto a un estraneo.
- Jack.exe --prova controlla che il programma compilato abbia tutti i suoi pezzi (lo usano le build).
"""
from __future__ import annotations

import html
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

INDIRIZZO = os.environ.get("JACK_INDIRIZZO", "https://jack-ai-eu.onrender.com").rstrip("/")
MAC, LINUX = sys.platform == "darwin", sys.platform.startswith("linux")
DATI = (Path.home() / "Library" / "Application Support" / "Jack") if MAC else (Path.home() / ".jack") if LINUX else \
    Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Jack"
COMPILATO = bool(getattr(sys, "frozen", False))  # dentro Jack.exe (non nelle prove dal codice)


def programma() -> Path:
    """Il file di Jack che l'utente ha sul suo computer. Su Linux e' un file solo che si apre al volo (AppImage): conta quello,
    non la copia aperta da cui gira."""
    return Path((os.environ.get("APPIMAGE") if LINUX else "") or sys.executable)


PORTA_SFONDO = 8795  # ne gira uno solo
# Come si accende Jack in sottofondo e come si riapre la finestra. Dentro Jack.exe e' Jack.exe stesso;
# l'app di Jack del progetto (scripts/app_jack.py) li cambia con i suoi. None = niente sottofondo.
COMANDO_SFONDO: list[str] | None = [str(programma()), "--sfondo"] if COMPILATO else None
COMANDO_APRI: list[str] | None = [str(programma())] if COMPILATO else None
# Chi ha acceso questo Jack.exe puo' avergli chiesto di partire «per conto suo» (vedi ambiente_nuovo): vale solo
# per lui, non per i programmi che accende lui (la cornice deve continuare a usare i suoi stessi file).
os.environ.pop("PYINSTALLER_RESET_ENVIRONMENT", None)

# Gli aggiornamenti: la CI pubblica qui Jack.exe e versione.txt (il commit da cui e' compilato).
RILASCIO = "https://github.com/lorenzocruciani53-design/jack-ai/releases/download/jack-windows"
RILASCIO_MAC = "https://github.com/lorenzocruciani53-design/jack-ai/releases/download/jack-mac"
RILASCIO_LINUX = "https://github.com/lorenzocruciani53-design/jack-ai/releases/download/jack-linux"
# Chiave pubblica degli aggiornamenti (Ed25519): un pacchetto nuovo si installa solo se la sua firma .firma e' buona
# con questa. La privata sta solo nel segreto JACK_FIRMA_AGGIORNAMENTI di GitHub (vedi desktop/firma_aggiornamento.py).
CHIAVE_AGGIORNAMENTI = "CjwVpI0neuKPVYscwdFv6RTodTo4yizDZ/aG1zIubvc="
AGENTE_MAC = Path.home() / "Library" / "LaunchAgents" / "com.lorenzocruciani.jack.sfondo.plist"
AVVIO_LINUX = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "autostart" / "jack.desktop"
MENU_LINUX = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "applications" / "jack.desktop"

# Il collegamento del PC per Jack Code (nel progetto: app/agente_pc.py; dentro Jack.exe e' incluso).
sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent)]
import pezzi  # noqa: E402 - per primo: i pezzi di Jack.exe si leggono quando servono, anche dopo che l'aggiornamento gli ha cambiato nome
PEZZI_A_POSTO = pezzi.tieni()
import avvisi_mac  # noqa: E402 - le notifiche sul Mac (sta qui accanto; non carica niente finche' non serve)
import sigla  # noqa: E402 - l'apertura e la domanda, nello stile dell'app (sta qui accanto)
try:
    from app import agente_pc
except Exception:  # noqa: BLE001 - senza, Jack si apre lo stesso (solo Jack Code non collega il PC)
    agente_pc = None


# ------------------------------------------------------------------ Il si' di chi e' davanti al computer

ATTESA_CONFERMA = 120  # secondi: una domanda rimasta senza risposta vale «No»
_FINESTRA: dict = {"f": None}  # la finestra di Jack (la mette main): dice quale pagina sta chiedendo
_CONFERMA = threading.Lock()   # una domanda alla volta


def pagina_estranea() -> bool:
    """La pagina aperta nella finestra non e' di Jack? Allora non puo' collegare il PC. Se non si riesce a saperlo
    (prove dal codice, pagina che sta cambiando) si va avanti: resta la domanda fatta dal programma."""
    finestra = _FINESTRA["f"]
    if finestra is None:
        return False
    try:
        if not finestra.events.loaded.is_set():
            return False
        from urllib.parse import urlsplit
        qui, giusto = urlsplit(str(finestra.get_current_url() or "")), urlsplit(INDIRIZZO)
    except Exception:  # noqa: BLE001
        return False
    if not qui.scheme:
        return False
    return (qui.scheme.lower(), qui.netloc.lower()) != (giusto.scheme.lower(), giusto.netloc.lower())


def _chiedi_windows(testo: str) -> bool | None:
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.WinDLL("user32")
        # Si'/No con il punto di domanda, «No» gia' scelto (un Invio di troppo non collega niente), davanti a tutto.
        stile = 0x04 | 0x20 | 0x100 | 0x10000 | 0x40000
        try:
            a_tempo = user32.MessageBoxTimeoutW  # come MessageBoxW, ma si chiude da sola
        except AttributeError:
            a_tempo = None
        if a_tempo is not None:
            a_tempo.argtypes = [wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.UINT, wintypes.WORD,
                                wintypes.DWORD]
            a_tempo.restype = ctypes.c_int
            esito = a_tempo(None, testo, "Jack", stile, 0, int(ATTESA_CONFERMA * 1000))
        else:
            semplice = user32.MessageBoxW
            semplice.argtypes = [wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.UINT]
            semplice.restype = ctypes.c_int
            esito = semplice(None, testo, "Jack", stile)
    except Exception:  # noqa: BLE001
        return None
    return None if not esito else esito == 6  # 6 = «Si'»; 0 = la finestrella non si e' aperta


def _chiedi_mac(testo: str) -> bool | None:
    # Il testo passa come argomento (mai dentro lo script): il nome dell'account non puo' cambiare la domanda.
    righe = ["on run argv", "try", "tell me to activate", "end try",
             'set r to display dialog (item 1 of argv) with title "Jack" buttons {"No", "Collega"} default button "No" '
             f"with icon caution giving up after {ATTESA_CONFERMA}",
             'if gave up of r then return "tempo"', "return button returned of r", "end run"]
    comando = ["/usr/bin/osascript"]
    for riga in righe:
        comando += ["-e", riga]
    try:
        r = subprocess.run([*comando, testo], capture_output=True, text=True, timeout=ATTESA_CONFERMA + 30,
                           stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return False
    except Exception:  # noqa: BLE001
        return None
    if r.returncode != 0:  # -128 = finestrella chiusa senza scegliere; il resto = non si e' riusciti a chiedere
        return False if "-128" in (r.stderr or "") else None
    return (r.stdout or "").strip() == "Collega"


def _chiedi_linux(testo: str) -> bool | None:
    """La finestrella la fa la finestra di Jack (Qt), non la pagina; se non c'e', gli strumenti della scrivania."""
    finestra = _FINESTRA["f"]
    if finestra is not None:
        try:
            return bool(finestra.create_confirmation_dialog("Jack", testo))
        except Exception:  # noqa: BLE001
            pass
    for comando in (["zenity", "--question", "--title=Jack", "--no-markup", "--default-cancel", f"--timeout={ATTESA_CONFERMA}", f"--text={testo}"],
                    ["kdialog", "--title", "Jack", "--warningyesno", testo]):
        if shutil.which(comando[0]):
            try:
                return subprocess.run(comando, stdin=subprocess.DEVNULL, capture_output=True, timeout=ATTESA_CONFERMA + 30).returncode == 0
            except subprocess.TimeoutExpired:
                return False
            except OSError:
                pass
    return None


class Scelta:
    """Il ponte della finestra con la domanda. E' un'altra finestra: la pagina di Jack non la vede e non ci puo' rispondere."""

    def __init__(self) -> None:
        self._si = False
        self._data = threading.Event()

    def rispondi(self, si) -> None:
        self._si = si is True and not self._data.is_set()  # vale la prima
        self._data.set()


def _chiedi_jack(nome: str) -> bool | None:
    """La stessa domanda in una finestra con lo stile dell'app, davanti a quella di Jack. Chiusa o senza risposta in tempo = no.
    None = non si e' aperta: la fa la finestrella di sistema."""
    madre = _FINESTRA["f"]
    if os.name != "nt" or madre is None:
        return None
    try:
        import webview
        if webview.renderer != "edgechromium" or not madre.events.shown.is_set():
            return None
        c, scelta, larga, alta = sigla.colori(profilo()), Scelta(), 420, 232 + 24 * (len(nome) // 24)  # un nome lungo va a capo
        no = lambda: scelta._data.set()  # noqa: E731
        try:
            posto = {"x": int(madre.x + (madre.width - larga) / 2), "y": int(madre.y + (madre.height - alta) / 2)}
        except Exception:  # noqa: BLE001 - in mezzo allo schermo
            posto = {}
        f = webview.create_window("Jack", js_api=scelta, width=larga, height=alta, min_size=(larga, alta), resizable=False,
                                  frameless=True, on_top=True, background_color=c["scheda"], **posto, html=sigla.domanda(
                                      c, "Collegare questo computer?",
                                      [f"Chi usa l'account <b>{html.escape(nome)}</b> potrà far lavorare Jack qui: file, comandi e schermo.",
                                       "Se non l'hai chiesto tu, annulla."], "Collega"))
        f.events.closed += no
        madre.events.closed += no
        if not f.events.loaded.wait(15):
            f.destroy()
            return None
    except Exception:  # noqa: BLE001
        return None
    try:
        sigla.arrotonda(f)
        scelta._data.wait(ATTESA_CONFERMA)
        return scelta._si
    finally:
        madre.events.closed -= no
        f.events.closed -= no
        try:
            f.destroy()
        except Exception:  # noqa: BLE001 - l'ha gia' chiusa lui
            pass


def chiedi_sul_pc(utente: str) -> bool | None:
    """La domanda del programma (non della pagina) a chi e' davanti al computer: collegarlo a quell'account?
    True = si'; False = no, o nessuna risposta in tempo; None = qui non si riesce a chiedere."""
    nome = "".join(c for c in utente if c.isprintable() and not (LINUX and c in "<>&"))[:80]  # li' la finestrella legge i segni come una pagina web
    risposta = _chiedi_jack(nome)
    if risposta is not None:
        return risposta
    testo = (f"Collegare questo computer all'account «{nome}» di Jack?\n\n"
             "Da quel momento chi usa quell'account può far lavorare Jack su questo computer: file, comandi e schermo.\n\n"
             "Se non l'hai chiesto tu, rispondi No.")
    if os.name == "nt":
        return _chiedi_windows(testo)
    if MAC:
        return _chiedi_mac(testo)
    return _chiedi_linux(testo) if LINUX else None


def consenso_qui(utente: str) -> bool:
    """Si puo' collegare questo computer a quell'account? Si', senza chiedere, se e' quello a cui e' gia' collegato
    o se qui gli e' gia' stato detto di si'; altrimenti lo si chiede con la finestrella del programma. Prima bastava
    che una pagina dentro la finestra chiamasse collega_pc col codice di un estraneo."""
    with _CONFERMA:
        cfg = agente_pc.leggi_config()
        if cfg and agente_pc.utente_del_codice(cfg.get("codice") or "") == utente:
            agente_pc.segna_confermato(utente)  # gia' collegato a lui (anche da prima che esistesse la domanda)
            return True
        if agente_pc.confermato(utente):
            return True
        risposta = chiedi_sul_pc(utente)
        if risposta is False or (risposta is None and LINUX and COMPILATO):  # il programma per Linux la finestrella ce l'ha sempre
            return False
        if risposta:
            agente_pc.segna_confermato(utente)
        return True  # None: su questo sistema la finestrella non c'e'. Resta la domanda della pagina, come prima.


_SCHEDE: dict = {"s": None}
_UNA = threading.Lock()


def _schede():
    """Il browser del pannello: si prepara alla prima richiesta, non a ogni apertura di Jack."""
    with _UNA:
        if _SCHEDE["s"] is None:
            import schede_browser
            from app import pannello
            finestra = _FINESTRA["f"]

            def dillo(cosa: dict) -> None:
                # In un filo a parte: chi lo dice sta nel filo della finestra, e aspettare la pagina la fermerebbe.
                try:
                    finestra.run_js(f"window.jackBrowser&&jackBrowser({json.dumps(cosa)})")
                except Exception:  # noqa: BLE001 - la pagina sta cambiando
                    pass
            pannello.cartella().mkdir(parents=True, exist_ok=True)
            s = schede_browser.Schede(finestra, pannello.cartella(), _in_fila(dillo))
            s._fa(s.pagina_nuova)   # prima di farsi trovare: se la finestra non risponde si riprova da capo, e nessuno ci conta
            pannello.ascolta(s.rispondi)
            finestra.events.closed += pannello.smetti
            _SCHEDE["s"] = s
        return _SCHEDE["s"]


def annota(dove: str, exc: BaseException) -> None:
    """Che cosa non e' andato nella finestra, in %LOCALAPPDATA%\\Jack\\finestra.log: il 28/12/2026 il browser del pannello non partiva, e non restava scritto da nessuna parte."""
    try:
        f = DATI / "finestra.log"
        prima = f.read_text(encoding="utf-8", errors="replace").splitlines()[-99:] if f.exists() else []
        f.write_text("\n".join([*prima, f"{time.strftime('%Y-%m-%d %H:%M:%S')} {versione_mia()[:8]} {dove}: {type(exc).__name__}: {' '.join(str(exc).split())[:300]}"]) + "\n", encoding="utf-8")
    except OSError:
        pass


def _in_fila(dillo):
    """Le notizie alla pagina una dopo l'altra, senza far aspettare chi le da'."""
    import queue
    coda: queue.SimpleQueue = queue.SimpleQueue()

    def giro() -> None:
        while True:
            dillo(coda.get())
    threading.Thread(target=giro, daemon=True, name="jack-notizie").start()
    return coda.put


class Ponte:
    """Cio' che la pagina di Jack puo' chiedere all'app (window.pywebview.api.*). Accetta solo il server di
    Jack, da una pagina di Jack, con un codice nel formato giusto; e la prima volta per ogni account lo chiede
    il programma stesso a chi e' davanti al computer (consenso_qui): una pagina non puo' dirottare il PC."""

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
        if str(server or "").rstrip("/") != INDIRIZZO or pagina_estranea():
            return {**self.stato_pc(), "stato": "errore", "messaggio": "Indirizzo non valido."}
        codice = str(codice or "").strip()
        # Due formati: «jackpc.<utente>.<64 hex>» e, dal 20/12/2026, con il periodo in fondo («.p123»).
        if not re.fullmatch(r"jackpc\.[A-Za-z0-9_-]+\.[0-9a-f]{64}(?:\.p\d{1,6})?", codice):
            return {**self.stato_pc(), "stato": "errore", "messaggio": "Codice non valido."}
        utente = agente_pc.utente_del_codice(codice)
        if not utente:
            return {**self.stato_pc(), "stato": "errore", "messaggio": "Codice non valido."}
        if not consenso_qui(utente):  # «annullato»: la pagina lo dice e non riprova da sola
            return {**self.stato_pc(), "stato": "errore", "annullato": True,
                    "messaggio": "Collegamento annullato su questo computer."}
        agente_pc.metti_pausa(False)
        agente_pc.salva_config(INDIRIZZO, codice)
        agente_pc.segna_rifiuto(False)
        if COMPILATO:
            avvio_automatico(True)
            assicura_sfondo()
        else:
            agente_pc.avvia_in_thread(INDIRIZZO, codice)
        return self.stato_pc()

    def barre(self, aspetto: dict) -> None:
        """Il tema scelto in Jack (static/aspetto.js): la barra della finestra prende il colore della pagina, e la prossima volta
        ci si apre gia' cosi'. Di quello che arriva si tengono solo due si'/no e un colore."""
        if not pagina_estranea():
            sigla.barra(_FINESTRA["f"], sigla.ricorda(profilo(), aspetto, INDIRIZZO))

    def browser(self, comando: dict) -> dict:
        """Le schede del browser nel pannello di Jack Code (static/pannello-browser.js -> desktop/schede_browser.py). Con
        {"fai": "c_e"} la pagina sa se questo programma ce l'ha: i Jack.exe di prima e gli altri sistemi no."""
        if not isinstance(comando, dict) or pagina_estranea() or os.name != "nt":
            return {"ok": False}
        try:
            if _SCHEDE["s"] is None and comando.get("fai") in ("dimentica", "aperte", "accanto"):   # lo chiede ogni pagina di Jack: se non c'e' niente di aperto non si prepara niente
                return {"ok": True}
            schede = _schede()
            return {"ok": True} if comando.get("fai") == "c_e" else schede.comando(comando)
        except ValueError as exc:
            return {"ok": False, "errore": str(exc)}
        except Exception as exc:  # noqa: BLE001 - finestra che si chiude, o un Windows senza WebView2. La pagina ci riprova; il perche' resta scritto
            annota(f"browser, {comando.get('fai')}", exc)
            return {"ok": False, "guasto": True}

    def avvisi(self, comando: dict) -> dict:
        """Le notifiche sul Mac (static/avvisi.js -> desktop/avvisi_mac.py): la finestra di Jack.app non ha quelle del browser.
        Altrove, e nei Jack di prima, la pagina sa che non ci sono."""
        if not MAC or not isinstance(comando, dict) or pagina_estranea():
            return {"ok": False, "stato": "no"}
        fai = comando.get("fai")
        if fai == "mostra":
            return {"ok": avvisi_mac.mostra(str(comando.get("titolo") or "Jack"), str(comando.get("corpo") or ""))}
        s = avvisi_mac.chiedi() if fai == "chiedi" else avvisi_mac.stato()
        return {"ok": True, "stato": s, "pc_id": agente_pc.pc_id() if agente_pc and agente_pc.leggi_config() else ""}

    def versione_app(self) -> dict:
        """C'e' (app nuova, che si aggiorna da sola) o manca (app vecchia): cosi' la pagina sa se
        proporre di scaricare il nuovo Jack.exe."""
        return {"versione": versione_mia(), "aggiornata": AGGIORNAMENTO.get("pronto", False)}

    def scollega_pc(self) -> dict:
        if agente_pc is not None:
            agente_pc.dimentica_conferma_attuale()  # per ricollegarlo servira' di nuovo il si' dato qui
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


def scarica_firma(indirizzo_firma: str) -> bytes | None:
    """La firma pubblicata accanto a un pacchetto, o None se non c'e' (o non e' una firma). E' un file minuscolo e
    si guarda PRIMA del pacchetto: senza firma non lo si installerebbe, quindi non lo si scarica nemmeno (prima
    ogni avvio scaricava decine di megabyte per poi buttarli)."""
    try:
        import base64
        with urllib.request.urlopen(indirizzo_firma, timeout=20) as r:
            firma = base64.b64decode(r.read(400).decode("ascii").strip())
    except Exception:  # noqa: BLE001 - non pubblicata, o niente rete
        return None
    return firma if len(firma) == 64 else None


def impronta_buona(file: Path, versione: str, firma: bytes | None) -> str:
    """L'impronta (SHA-256) del pacchetto, se la firma e' quella di Jack per quel pacchetto e quella versione. Altrimenti ""."""
    try:
        import base64
        import hashlib
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        h = hashlib.sha256()
        with open(file, "rb") as f:
            for pezzo in iter(lambda: f.read(1 << 20), b""):
                h.update(pezzo)
        Ed25519PublicKey.from_public_bytes(base64.b64decode(CHIAVE_AGGIORNAMENTI)).verify(
            firma or b"", f"jack-aggiornamento|{versione}|{h.hexdigest()}".encode())
        return h.hexdigest()
    except Exception:  # noqa: BLE001 - niente firma o firma sbagliata: come se non ci fosse
        return ""


def firma_buona(file: Path, versione: str, indirizzo_firma: str, firma: bytes | None = None) -> bool:
    """La firma del pacchetto scaricato e' quella di Jack? Senza firma, o con una firma sbagliata, no.
    `firma`: quella gia' presa con scarica_firma (se manca la si scarica adesso da indirizzo_firma)."""
    return bool(impronta_buona(file, versione, firma if firma is not None else scarica_firma(indirizzo_firma)))


def _passate() -> list[str]:
    """Le versioni che questo computer ha avuto e poi cambiato: non ci si torna. Un Jack di mesi fa resta firmato per sempre, coi difetti
    di allora: chi riuscisse a ripubblicarlo non deve poterlo rimettere qui."""
    try:
        return (_cartella_pc() / "versioni_passate.txt").read_text(encoding="ascii").split()
    except (OSError, ValueError):
        return []


def _segna_passata(versione: str) -> None:
    tenute = [v for v in _passate() if v != versione][-300:] + [versione]
    try:
        _cartella_pc().mkdir(parents=True, exist_ok=True)
        (_cartella_pc() / "versioni_passate.txt").write_text("\n".join(tenute), encoding="ascii")
    except OSError:
        pass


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
    # Anche Jack in sottofondo deve ripartire dal pacchetto nuovo. Solo sul Mac vero: su Windows os.kill chiude il
    # processo di colpo, e nelle prove (che fingono un Mac) chiudeva Jack in sottofondo di questo PC.
    try:
        pid = int((agente_pc.leggi_stato() if agente_pc else {}).get("pid") or 0)
        if pid and pid != os.getpid() and os.name != "nt" and sfondo_acceso():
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
    if not ultima or ultima == mia or ultima in _passate():
        return
    nome = f"Jack-Mac-{tipo}.zip"
    firma = scarica_firma(f"{RILASCIO_MAC}/{nome}.firma")
    if firma is None:
        return  # pacchetto non firmato: non lo si installerebbe, quindi non lo si scarica
    nuovo = p.with_name(".Jack-nuovo.app")
    try:
        with tempfile.TemporaryDirectory(dir=p.parent, prefix=".jack-") as tmp:
            archivio = Path(tmp) / nome
            with urllib.request.urlopen(f"{RILASCIO_MAC}/{nome}", timeout=60) as r, open(archivio, "wb") as f:
                shutil.copyfileobj(r, f, 1 << 20)
            if not firma_buona(archivio, ultima, f"{RILASCIO_MAC}/{nome}.firma", firma):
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
    _segna_passata(mia)
    AGGIORNAMENTO["pronto"] = True


# ---- Linux: Jack e' un file solo. Il nuovo prende il posto del vecchio anche mentre gira: chi lo sta usando va avanti con quello
# che ha aperto, dalla volta dopo si apre il nuovo.

def nome_linux() -> str:
    import platform
    return "Jack-Linux-ARM.AppImage" if platform.machine().lower() in ("aarch64", "arm64") else "Jack-Linux.AppImage"


def scarica_aggiornamento_linux() -> None:
    mia, qui, nome = versione_mia(), programma(), nome_linux()
    if not mia or not os.environ.get("APPIMAGE") or not os.access(qui.parent, os.W_OK) or impronta_programma() != _ALL_AVVIO:
        return  # dal codice, una cartella che non e' dell'utente, o gia' aggiornato da un altro Jack acceso
    ultima = _ultima_versione(RILASCIO_LINUX, f"versione-{nome}.txt")
    if not ultima or ultima == mia or ultima in _passate():
        return
    firma = scarica_firma(f"{RILASCIO_LINUX}/{nome}.firma")
    if firma is None:
        return  # pacchetto non firmato: non lo si installerebbe, quindi non lo si scarica
    nuovo = qui.with_name(f".{qui.name}.nuovo")
    try:
        with urllib.request.urlopen(f"{RILASCIO_LINUX}/{nome}", timeout=60) as r, open(nuovo, "wb") as f:
            shutil.copyfileobj(r, f, 1 << 20)
        with open(nuovo, "rb") as f:
            if f.read(4) != b"\x7fELF" or nuovo.stat().st_size < 20_000_000:
                raise ValueError("non e' un programma")
        if not firma_buona(nuovo, ultima, f"{RILASCIO_LINUX}/{nome}.firma", firma):
            raise ValueError("firma mancante o sbagliata")
        nuovo.chmod(0o755)
        nuovo.replace(qui)
    except Exception:  # noqa: BLE001 - qualunque intoppo: resta quello di prima, si riprova la prossima volta
        nuovo.unlink(missing_ok=True)
        return
    _segna_passata(mia)
    AGGIORNAMENTO["pronto"] = True


def aggiorna_da_solo() -> None:
    """Scarica il Jack.exe nuovo, se c'e', e lo mette al posto di questo. Windows lascia rinominare
    un .exe aperto: questo diventa Jack-vecchio.exe (si cancella all'avvio dopo) e il nuovo prende il
    suo nome, quindi collegamenti, avvio con Windows e barra delle applicazioni restano validi.
    Qualunque intoppo (niente rete, cartella protetta, file strano) lascia tutto com'era."""
    if MAC:
        scarica_aggiornamento_mac()
        return
    if LINUX:
        scarica_aggiornamento_linux()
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
    if not ultima or ultima == mia or ultima in _passate():
        return
    firma = scarica_firma(f"{RILASCIO}/Jack.exe.firma")
    if firma is None:
        return  # pacchetto non firmato: non lo si installerebbe, quindi non lo si scarica
    try:
        with urllib.request.urlopen(f"{RILASCIO}/Jack.exe", timeout=60) as r, open(nuovo, "wb") as f:
            shutil.copyfileobj(r, f, 1 << 20)
        with open(nuovo, "rb") as f:
            if f.read(2) != b"MZ" or nuovo.stat().st_size < 5_000_000:
                raise ValueError("non e' un programma")
        if not firma_buona(nuovo, ultima, f"{RILASCIO}/Jack.exe.firma", firma):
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
    _segna_passata(mia)
    AGGIORNAMENTO["pronto"] = True
    # Windows tiene le icone in memoria: senza questo il collegamento mostrerebbe ancora il logo vecchio.
    try:
        subprocess.Popen(["ie4uinit.exe", "-show"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, creationflags=0x08000000)
    except OSError:
        pass


# ------------------------------------------------------------------ Jack in sottofondo

def avvio_automatico(si: bool) -> bool:
    """Jack in sottofondo parte all'accesso: su Windows col custode (vedi sotto) o, se Windows non lo accetta, con la
    chiave «Esegui» dell'utente; sul Mac con un LaunchAgent dell'utente (niente amministratore in nessun caso).
    Ritorna True se su Windows c'e' il custode."""
    if not COMANDO_SFONDO:
        return False
    if MAC:
        _avvio_mac(si)
        return False
    if LINUX:
        _avvio_linux(si)
        return False
    if not _su_windows():
        return False
    if si and custode(True):
        _chiave_esegui(False)  # una partenza sola all'accesso: quella del custode
        return True
    if not si:
        custode(False)
    _chiave_esegui(si)
    return False


def _su_windows() -> bool:
    return os.name == "nt"


def _chiave_esegui(si: bool) -> None:
    """La chiave «Esegui» dell'utente: fa partire Jack in sottofondo all'accesso a Windows (quando il custode non c'e')."""
    if not COMANDO_SFONDO or not _su_windows():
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


# ---- Il custode (Windows). Prima Jack in sottofondo partiva solo all'accesso, con la chiave «Esegui»: se poi si
# chiudeva (un errore, il programma terminato), il PC restava scollegato fino al riavvio, e dal telefono Jack diceva
# che il collegamento non c'era anche col PC acceso. Ora lo fa partire un'attivita' pianificata dell'utente, all'accesso
# e ogni 5 minuti, ma solo se non sta gia' girando (IgnoreNew: finche' gira, ogni 5 minuti non parte niente, nemmeno per
# un attimo). Niente amministratore, niente finestre, anche a batteria, senza limite di durata e a priorita' normale
# (quella di base delle attivita' pianificate e' bassa: i comandi chiesti dal telefono andrebbero piu' lenti).
CUSTODE = "Jack"
OGNI_CUSTODE = 5          # minuti
DAL_CUSTODE = "--custode"  # il sottofondo acceso dal custode (gli altri gli passano il posto, vedi sfondo)
_CUSTODE: dict = {"pronto": False}


def _schtasks(*argomenti: str) -> bool:
    try:
        r = subprocess.run(["schtasks", *argomenti], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=30, creationflags=0x08000000)  # senza finestra
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError, ValueError):
        return False


def xml_custode(comando: list[str], utente: str) -> str:
    """L'attivita' pianificata del custode, nel formato che schtasks legge (/xml)."""
    import ntpath  # percorsi di Windows anche quando le prove girano su Linux (GitHub)
    from xml.sax.saxutils import escape

    chi = f"<UserId>{escape(utente)}</UserId>" if utente else ""
    return f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>Tiene questo PC collegato a Jack: fa partire Jack in sottofondo all'accesso e, se si chiude da solo, lo riaccende entro {OGNI_CUSTODE} minuti.</Description></RegistrationInfo>
  <Triggers>
    <LogonTrigger><Enabled>true</Enabled>{chi}</LogonTrigger>
    <TimeTrigger><Repetition><Interval>PT{OGNI_CUSTODE}M</Interval><StopAtDurationEnd>false</StopAtDurationEnd></Repetition><StartBoundary>2026-01-01T00:00:00</StartBoundary><Enabled>true</Enabled></TimeTrigger>
  </Triggers>
  <Principals><Principal id="Author">{chi}<LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <AllowHardTerminate>true</AllowHardTerminate>
    <StartWhenAvailable>true</StartWhenAvailable>
    <RunOnlyIfNetworkAvailable>false</RunOnlyIfNetworkAvailable>
    <IdleSettings><StopOnIdleEnd>false</StopOnIdleEnd><RestartOnIdle>false</RestartOnIdle></IdleSettings>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <Enabled>true</Enabled>
    <Hidden>false</Hidden>
    <RunOnlyIfIdle>false</RunOnlyIfIdle>
    <WakeToRun>false</WakeToRun>
    <ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
    <Priority>5</Priority>
  </Settings>
  <Actions Context="Author"><Exec><Command>{escape(comando[0])}</Command><Arguments>{escape(subprocess.list2cmdline([*comando[1:], DAL_CUSTODE]))}</Arguments><WorkingDirectory>{escape(ntpath.dirname(comando[0]))}</WorkingDirectory></Exec></Actions>
</Task>
"""


def custode(si: bool) -> bool:
    """Mette (o toglie) il custode. True se c'e' (o se e' stato tolto)."""
    if not COMANDO_SFONDO or not _su_windows():
        return False
    if not si:
        _CUSTODE["pronto"] = False
        return _schtasks("/delete", "/tn", CUSTODE, "/f")
    if _CUSTODE["pronto"]:
        return True
    dominio, nome = os.environ.get("USERDOMAIN", ""), os.environ.get("USERNAME", "")
    f = DATI / "custode.xml"
    try:
        DATI.mkdir(parents=True, exist_ok=True)
        f.write_text(xml_custode(COMANDO_SFONDO, f"{dominio}\\{nome}" if dominio and nome else nome), encoding="utf-16")
    except OSError:
        return False
    _CUSTODE["pronto"] = _schtasks("/create", "/tn", CUSTODE, "/xml", str(f), "/f")
    try:
        f.unlink()
    except OSError:
        pass
    return _CUSTODE["pronto"]


def avvia_custode() -> bool:
    """Fa partire Jack in sottofondo dal custode (se gira gia', il custode non ne accende un altro)."""
    return _CUSTODE["pronto"] and _schtasks("/run", "/tn", CUSTODE)


def sospendi_custode() -> None:
    """«Esci da Jack» dall'icona: il custode non lo riaccende fra 5 minuti. Come prima, torna al prossimo accesso a
    Windows (chiave «Esegui»), e da li' rimette il custode."""
    if COMANDO_SFONDO and _su_windows() and _schtasks("/change", "/tn", CUSTODE, "/disable"):
        _CUSTODE["pronto"] = False
        _chiave_esegui(True)


def riparti_aggiornato() -> None:
    """Accende il sottofondo col programma nuovo, dopo un aggiornamento. Se questo e' quello acceso dal custode, il
    custode non ne accende un altro finche' questo non si chiude: glielo si richiede tra 6 secondi e, se questo non si
    era ancora chiuso, tra 25 (a 20 si chiude comunque, vedi spegni_comunque). Senza custode lo si accende subito, e il
    nuovo aspetta che questo gli lasci il posto."""
    if DAL_CUSTODE in sys.argv and _su_windows():
        subprocess.Popen(f'cmd /d /c "ping -n 7 127.0.0.1 >nul & schtasks /run /tn {CUSTODE} >nul 2>&1 & '
                         f'ping -n 20 127.0.0.1 >nul & schtasks /run /tn {CUSTODE} >nul 2>&1"', close_fds=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=0x00000008 | 0x08000000 | 0x00000200)  # staccato, senza finestra, gruppo suo
        return
    accendi_sfondo(("--dopo",))


# ------------------------------------------------------------------ Accesso da lontano (solo Windows)
# Jack scrive il PIN alla schermata di accesso quando lo scrivi tu dal telefono (app/pc_accesso.py). Solo l'account di
# sistema puo' scrivere li': si installa, col si' dell'amministratore, una copia di Jack in «Programmi» (un programma
# qualunque non puo' cambiarla: se fosse nella cartella dell'utente, un virus la sostituirebbe e avrebbe il PC in
# mano) e un'attivita' di Windows che la fa partire all'avvio. Il PIN non si salva da nessuna parte.

NOME_ACCESSO = "Jack accesso"          # l'attivita' di Windows
CARTELLA_ACCESSO = "Jack Accesso"      # in C:\Program Files
PORTA_ACCESSO = 8797                   # ne gira uno solo
ATTESA_INSTALLA = 600                  # secondi: scarica Jack (decine di MB) e prepara l'attivita'


def _cartella_pc() -> Path:
    if agente_pc is not None:
        return agente_pc.pc_strumenti.cartella_dati()
    return DATI


def accesso_attivo() -> bool:
    return os.name == "nt" and (_cartella_pc() / "accesso_attivo").exists()


def impronta_firmata() -> str:
    """L'impronta del Jack.exe pubblicato, dopo averne controllato la firma: quello che gira come amministratore deve ritrovare la stessa
    nella copia che scarica lui (PowerShell questa firma non la sa leggere). "" = non c'e', non e' firmato o e' arrivato male."""
    import tempfile
    versione = _ultima_versione(RILASCIO)
    firma = scarica_firma(f"{RILASCIO}/Jack.exe.firma") if versione and versione not in _passate() else None
    if firma is None:
        return ""
    if versione_mia() == versione and (mia := impronta_buona(Path(sys.executable), versione, firma)):
        return mia  # e' proprio questo programma: non si riscarica
    try:
        with tempfile.TemporaryDirectory(prefix="jack-", ignore_cleanup_errors=True) as tmp:
            copia = Path(tmp) / "Jack.exe"
            with urllib.request.urlopen(f"{RILASCIO}/Jack.exe", timeout=60) as r, open(copia, "wb") as f:
                shutil.copyfileobj(r, f, 1 << 20)
            return impronta_buona(copia, versione, firma)
    except Exception:  # noqa: BLE001 - niente rete, disco pieno
        return ""


def script_accesso(si: bool, cartella: Path, impronta: str = "") -> str:
    """Il comando di PowerShell che gira come amministratore, una volta, dopo il si' di Windows. Scarica Jack
    direttamente in «Programmi» (mai una copia passata dalla cartella dell'utente, che un virus potrebbe cambiare
    nel frattempo), controlla che sia quello firmato (impronta_firmata) e registra l'attivita' con l'account di sistema."""
    togli = (f"Unregister-ScheduledTask -TaskName '{NOME_ACCESSO}' -Confirm:$false -ErrorAction SilentlyContinue; "
             "Get-Process JackAccesso -ErrorAction SilentlyContinue | Stop-Process -Force; ")
    if not si:
        return togli + f"Remove-Item -Recurse -Force (Join-Path $env:ProgramFiles '{CARTELLA_ACCESSO}') -ErrorAction SilentlyContinue"
    return ("$ErrorActionPreference = 'Stop'; $ProgressPreference = 'SilentlyContinue'; "
            "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; " + togli +
            f"$d = Join-Path $env:ProgramFiles '{CARTELLA_ACCESSO}'; New-Item -ItemType Directory -Force -Path $d | Out-Null; "
            "$e = Join-Path $d 'JackAccesso.exe'; "
            f"Invoke-WebRequest -UseBasicParsing -Uri '{RILASCIO}/Jack.exe' -OutFile ($e + '.nuovo'); "
            "$i = [BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash([IO.File]::ReadAllBytes($e + '.nuovo'))).Replace('-', ''); "
            f"if ($i -ne '{impronta or 'nessuna'}') {{ Remove-Item -Force ($e + '.nuovo'); throw 'non firmato' }}; "
            "Move-Item -Force ($e + '.nuovo') $e; "
            f"$a = New-ScheduledTaskAction -Execute $e -Argument '--accesso \"{cartella}\"'; "
            "$t = @((New-ScheduledTaskTrigger -AtStartup), "
            "(New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 5))); "
            "$p = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest; "
            "$s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries "
            "-ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew -StartWhenAvailable; "
            f"Register-ScheduledTask -TaskName '{NOME_ACCESSO}' -Action $a -Trigger $t -Principal $p -Settings $s -Force | Out-Null; "
            f"Start-ScheduledTask -TaskName '{NOME_ACCESSO}'")


def _come_amministratore(script: str, attesa: float = ATTESA_INSTALLA) -> int | None:
    """Fa girare uno script di PowerShell come amministratore: Windows chiede il permesso (finestra di Controllo
    account utente). None = permesso negato o non partito; altrimenti il codice di uscita (0 = tutto bene)."""
    import base64
    import ctypes
    from ctypes import wintypes

    class SHELLEXECUTEINFOW(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("fMask", ctypes.c_ulong), ("hwnd", wintypes.HWND),
                    ("lpVerb", wintypes.LPCWSTR), ("lpFile", wintypes.LPCWSTR), ("lpParameters", wintypes.LPCWSTR),
                    ("lpDirectory", wintypes.LPCWSTR), ("nShow", ctypes.c_int), ("hInstApp", wintypes.HINSTANCE),
                    ("lpIDList", ctypes.c_void_p), ("lpClass", wintypes.LPCWSTR), ("hkeyClass", wintypes.HKEY),
                    ("dwHotKey", wintypes.DWORD), ("hIcon", wintypes.HANDLE), ("hProcess", wintypes.HANDLE)]

    codificato = base64.b64encode(script.encode("utf-16-le")).decode()  # niente virgolette da proteggere
    info = SHELLEXECUTEINFOW()
    info.cbSize = ctypes.sizeof(info)
    info.fMask = 0x40 | 0x400  # SEE_MASK_NOCLOSEPROCESS | SEE_MASK_NOASYNC
    info.lpVerb = "runas"
    info.lpFile = "powershell.exe"
    info.lpParameters = f"-NoProfile -NonInteractive -ExecutionPolicy Bypass -WindowStyle Hidden -EncodedCommand {codificato}"
    info.nShow = 0
    shell32 = ctypes.WinDLL("shell32", use_last_error=True)
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    shell32.ShellExecuteExW.argtypes = [ctypes.POINTER(SHELLEXECUTEINFOW)]
    k32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    k32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    if not shell32.ShellExecuteExW(ctypes.byref(info)) or not info.hProcess:
        return None  # «No» nella finestra di Windows (o non partito)
    try:
        k32.WaitForSingleObject(info.hProcess, int(attesa * 1000))
        uscita = wintypes.DWORD()
        k32.GetExitCodeProcess(info.hProcess, ctypes.byref(uscita))
        return int(uscita.value)
    finally:
        k32.CloseHandle(info.hProcess)


def accesso_da_lontano(si: bool) -> str:
    """Accende o spegne l'accesso da lontano su questo PC. Ritorna cosa dire all'utente."""
    if os.name != "nt":
        return "L'accesso da lontano per ora c'è solo sui PC Windows."
    cartella = _cartella_pc()
    if any(c in str(cartella) for c in "'\"`$"):
        return "La cartella di Jack ha un nome che Windows legge male: l'accesso da lontano non si può accendere."
    from app import pc_accesso
    if not si:
        esito = _come_amministratore(script_accesso(False, cartella), attesa=120)
        pc_accesso.dimentica(cartella)
        return ("Accesso da lontano spento." if esito == 0 else
                "Accesso da lontano spento per Jack (Windows non ha dato il permesso di togliere anche l'attività).")
    impronta = impronta_firmata()
    if not impronta:
        return "Accesso da lontano non acceso: adesso non riesco a scaricare la parte che serve. Riprova più tardi."
    cartella.mkdir(parents=True, exist_ok=True)
    (cartella / pc_accesso.FILE_VOLUTO).write_text("1", encoding="utf-8")  # prima: il servizio appena partito aspetta il codice
    esito = _come_amministratore(script_accesso(True, cartella, impronta))
    if esito != 0:
        pc_accesso.dimentica(cartella)
        return ("Accesso da lontano non acceso: Windows non ha dato il permesso." if esito is None else
                "Accesso da lontano non acceso: non sono riuscito a scaricare o installare la parte che serve. Riprova.")
    return "Accesso da lontano acceso: dal telefono, quando il PC è alla schermata di accesso, Jack ti chiede il PIN."


def accesso_sistema() -> int:
    """JackAccesso.exe --accesso <cartella dei dati dell'utente>: il servizio, con l'account di sistema."""
    try:
        cartella = Path(sys.argv[sys.argv.index("--accesso") + 1])
    except (ValueError, IndexError):
        return 1
    unico = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        unico.bind(("127.0.0.1", PORTA_ACCESSO))
    except OSError:
        unico.close()
        return 0  # c'e' gia'
    from app import pc_accesso
    registro = Path(sys.executable).resolve().parent / "accesso.log" if COMPILATO else None
    try:
        return pc_accesso.servizio(cartella, INDIRIZZO, registro)
    finally:
        unico.close()


def registro_sfondo() -> None:
    """Jack in sottofondo non ha una finestra (pythonw, Jack.exe senza console): i suoi errori finivano nel nulla e,
    quando si chiudeva, non si sapeva perche'. Ora vanno in sfondo.log, con l'ora di partenza e di uscita (il file
    resta piccolo: oltre 256 KB il vecchio diventa sfondo.log.1)."""
    if sys.stderr is not None:
        return  # acceso da un terminale: gli errori si vedono li'
    f = DATI / "sfondo.log"
    try:
        DATI.mkdir(parents=True, exist_ok=True)
        if f.exists() and f.stat().st_size > 256 * 1024:
            f.replace(DATI / "sfondo.log.1")
        registro = open(f, "a", encoding="utf-8", buffering=1)  # noqa: SIM115 - resta aperto finche' gira
    except OSError:
        return
    sys.stderr = registro  # gli errori dei thread (threading.excepthook) e quelli che chiudono il programma
    import atexit
    import faulthandler

    try:
        # Anche i crolli dentro le librerie scritte in C. Solo il filo che cade: per scrivere anche gli altri li legge mentre lavorano, e per una finestra sparita a
        # meta' lettura (Windows avvisa, e non e' un crollo) era proprio lui a far cadere il programma (visto su un Windows vero, 26/12/2026).
        faulthandler.enable(registro, all_threads=False)
    except (OSError, ValueError, RuntimeError):
        pass
    def scrivi(cosa: str) -> None:
        try:
            print(f"{time.strftime('%d/%m/%Y %H:%M:%S')} {cosa} (pid {os.getpid()})", file=registro)
        except (OSError, ValueError):
            pass

    scrivi(f"partito: {' '.join(sys.argv[1:])}")
    atexit.register(scrivi, "uscito")


def _avvio_mac(si: bool) -> None:
    import plistlib
    try:
        if not si or da_spostare():
            AGENTE_MAC.unlink(missing_ok=True)
            return
        AGENTE_MAC.parent.mkdir(parents=True, exist_ok=True)
        # KeepAlive: se si chiude per un errore, macOS lo riaccende (come il custode su Windows); se lo chiudi tu, no.
        dati = {"Label": "com.lorenzocruciani.jack.sfondo", "ProgramArguments": list(COMANDO_SFONDO),
                "RunAtLoad": True, "ProcessType": "Background", "KeepAlive": {"SuccessfulExit": False}}
        if not AGENTE_MAC.exists() or plistlib.loads(AGENTE_MAC.read_bytes()) != dati:
            AGENTE_MAC.write_bytes(plistlib.dumps(dati))
    except (OSError, ValueError):
        pass


def _riga_exec(comando: list[str]) -> str:
    """Il comando come lo vuole una scheda .desktop: ogni pezzo fra virgolette, coi segni speciali protetti."""
    return " ".join('"' + re.sub(r'(["`$\\\\])', r"\\\1", p).replace("%", "%%") + '"' for p in comando)


def _scheda_linux(dove: Path, comando: list[str], in_piu: str) -> None:
    testo = ("[Desktop Entry]\nType=Application\nName=Jack\nIcon=jack\nTerminal=false\n"
             f"Exec={_riga_exec(comando)}\n{in_piu}")
    if not dove.exists() or dove.read_text(encoding="utf-8") != testo:
        dove.parent.mkdir(parents=True, exist_ok=True)
        dove.write_text(testo, encoding="utf-8")


def _avvio_linux(si: bool) -> None:
    """«Jack in sottofondo» all'accesso: una scheda in ~/.config/autostart, che ogni scrivania legge."""
    try:
        if si:
            _scheda_linux(AVVIO_LINUX, list(COMANDO_SFONDO), "NoDisplay=true\nX-GNOME-Autostart-enabled=true\n")
        else:
            AVVIO_LINUX.unlink(missing_ok=True)
    except (OSError, UnicodeDecodeError):
        pass


def nel_menu_linux() -> None:
    """Un file scaricato non compare fra i programmi: Jack ci si mette da solo, col suo logo. Se il file viene spostato, si corregge all'apertura."""
    if not (LINUX and COMPILATO and os.environ.get("APPIMAGE")):
        return
    try:
        logo = MENU_LINUX.parent.parent / "icons" / "hicolor" / "512x512" / "apps" / "jack.png"
        mio = Path(getattr(sys, "_MEIPASS", "")) / "jack.png"
        if mio.is_file() and (not logo.exists() or logo.stat().st_size != mio.stat().st_size):
            logo.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(mio, logo)
        _scheda_linux(MENU_LINUX, list(COMANDO_APRI), "Categories=Utility;Office;\nStartupWMClass=Jack\n")
    except (OSError, UnicodeDecodeError):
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
    if accesso_attivo():  # la parte in «Programmi» e la sua attivita': le toglie l'amministratore (Windows lo chiede)
        try:
            accesso_da_lontano(False)
        except Exception:  # noqa: BLE001 - resta ferma da sola: senza i dati dell'utente il servizio esce
            pass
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


def ambiente_nuovo() -> dict:
    """L'ambiente per accendere un altro Jack.exe che vive per conto suo (il sottofondo dalla finestra, la finestra
    dal sottofondo, il sottofondo nuovo dopo un aggiornamento). Un programma fatto con PyInstaller, se ne lancia un
    altro uguale, gli fa usare i propri file gia' scompattati: sparirebbero quando si chiude chi l'ha lanciato e, dopo
    un aggiornamento, sarebbero quelli vecchi. PYINSTALLER_RESET_ENVIRONMENT gli fa scompattare i suoi."""
    ambiente = dict(os.environ)
    ambiente.pop("_MEIPASS2", None)
    ambiente["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    if LINUX:  # le librerie di quello di adesso non sono quelle del nuovo
        prima = ambiente.pop("LD_LIBRARY_PATH_ORIG", None)
        ambiente.pop("LD_LIBRARY_PATH", None)
        if prima:
            ambiente["LD_LIBRARY_PATH"] = prima
    return ambiente


def accendi_sfondo(in_piu: tuple[str, ...] = ()) -> None:
    """Fa partire Jack in sottofondo, staccato da chi lo lancia."""
    comando = [*COMANDO_SFONDO, *in_piu]
    if os.name == "nt":
        subprocess.Popen(comando, close_fds=True, stdin=subprocess.DEVNULL, env=ambiente_nuovo(),
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=0x00000008 | 0x08000000 | 0x00000200)  # staccato, senza finestra, gruppo suo
    else:
        subprocess.Popen(comando, close_fds=True, stdin=subprocess.DEVNULL, env=ambiente_nuovo(),
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def assicura_sfondo() -> None:
    """Se il PC e' collegato e Jack in sottofondo non gira, lo accende (staccato dalla finestra)."""
    if agente_pc is None:
        return
    if not COMANDO_SFONDO:
        ricollega_pc()  # dalle prove: il collegamento sta dentro la finestra
        return
    if not agente_pc.leggi_config() or sfondo_acceso():
        return
    if avvio_automatico(True) and avvia_custode():
        return  # lo accende il custode: cosi' lo riaccende anche se mai si chiudesse
    accendi_sfondo()


# ---- Il sottofondo resta aggiornato (Windows). L'aggiornamento prima si cercava solo aprendo la finestra, e il
# sottofondo gia' acceso (quello che esegue comandi e controlli) restava il programma vecchio fino al riavvio del PC.

PRIMO_CONTROLLO = 10 * 60    # secondi dall'accensione al primo controllo degli aggiornamenti
OGNI_CONTROLLO = 6 * 3600    # e poi ogni quanto
RIPOSO_PRIMA = 120           # Jack deve essere fermo da tanto, prima di far ripartire il sottofondo
PAZIENZA_CAMBIO = 6 * 3600   # se dopo tanto non e' mai fermo cosi' a lungo, basta che non stia facendo niente adesso
ATTESA_CAMBIO = 40           # secondi che il sottofondo nuovo aspetta che quello vecchio gli lasci il posto


def impronta_programma() -> tuple[int, int] | None:
    """Il file del programma com'e' adesso sul disco (None nell'attimo in cui viene cambiato)."""
    try:
        s = os.stat(programma())
    except OSError:
        return None
    return s.st_size, s.st_mtime_ns


_ALL_AVVIO = impronta_programma()   # il file com'era quando questo Jack si e' aperto


def da_far_ripartire(partenza: tuple[int, int] | None, cambiato_da: float | None, adesso: float) -> bool:
    """Il sottofondo acceso e' ancora il programma di prima di un aggiornamento, e Jack non sta lavorando?
    `partenza`: il file com'era quando questo sottofondo e' partito; `cambiato_da`: da quando lo si vede diverso."""
    ora = impronta_programma()
    if partenza is None or ora is None or ora == partenza or cambiato_da is None:
        return False
    riposo = RIPOSO_PRIMA if adesso - cambiato_da < PAZIENZA_CAMBIO else 0
    return not agente_pc.al_lavoro(riposo)


def sorveglia_aggiornamenti(fermo: threading.Event) -> None:
    """Dentro Jack in sottofondo: ogni qualche ora cerca l'aggiornamento e, quando il programma sul disco e' cambiato
    (l'ha aggiornato lui o la finestra), accende il sottofondo nuovo e spegne questo. Mai a meta' di un lavoro."""
    partenza = impronta_programma()
    prossimo = time.monotonic() + PRIMO_CONTROLLO
    cambiato_da = None
    while not fermo.wait(60):
        try:
            if impronta_programma() in (None, partenza):  # il programma e' ancora quello: si guarda se ce n'e' uno nuovo
                cambiato_da = None
                if time.monotonic() >= prossimo:
                    prossimo = time.monotonic() + OGNI_CONTROLLO
                    aggiorna_da_solo()
                continue
            cambiato_da = cambiato_da or time.monotonic()
            if da_far_ripartire(partenza, cambiato_da, time.monotonic()):
                print(f"{time.strftime('%d/%m/%Y %H:%M:%S')} riparto col programma aggiornato", file=sys.stderr)
                agente_pc._accese()  # i programmi in sottofondo: rimasti soli non li potrebbe piu' fermare nessuno
                riparti_aggiornato()  # quello nuovo aspetta che questo gli lasci il posto (vedi _posto_unico)
                fermo.set()
                spegni_comunque()
        except Exception:  # noqa: BLE001 - qualunque intoppo: si riprova al giro dopo
            pass


def spegni_comunque(secondi: float = 20) -> None:
    """Il sottofondo vecchio ha gia' acceso quello nuovo e si sta chiudendo: se tra poco e' ancora qui (l'icona
    che non si chiude), esce lo stesso. Rimasto a meta', terrebbe il posto senza tenere collegato il PC."""
    timer = threading.Timer(secondi, os._exit, args=(0,))
    timer.daemon = True
    timer.start()


def _posto_unico(dopo: bool) -> socket.socket | None:
    """Il posto dell'unico Jack in sottofondo (una porta del computer). `dopo`: e' quello nuovo dopo un
    aggiornamento, e aspetta un momento che quello vecchio si spenga."""
    fine = time.monotonic() + (ATTESA_CAMBIO if dopo else 0)
    while True:
        unico = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            unico.bind(("127.0.0.1", PORTA_SFONDO))
            unico.listen(1)
            return unico
        except OSError:
            unico.close()
            if time.monotonic() >= fine:
                return None
            time.sleep(1)


def sfondo(dopo: bool = False) -> int:
    """Jack.exe --sfondo: tiene il PC collegato a Jack anche a finestra chiusa, con un'icona
    vicino all'orologio per aprire Jack, scollegare il PC o chiudere tutto."""
    if agente_pc is None:
        return 0
    registro_sfondo()
    dal_custode = DAL_CUSTODE in sys.argv
    # Quello del custode aspetta un momento il posto: puo' essere appena acceso da un altro che glielo sta passando.
    unico = _posto_unico(dopo or dal_custode)
    if unico is None:
        return 0  # gia' acceso
    if not dal_custode and agente_pc.leggi_config() and avvio_automatico(True) and avvia_custode():
        # Acceso da fuori (all'accesso con la chiave «Esegui» di prima, dalla finestra, dopo un aggiornamento): passa
        # il posto al custode, che cosi' lo tiene in piedi. Senza custode resta lui, con la chiave «Esegui».
        unico.close()
        return 0
    fermo = threading.Event()
    if MAC:
        agente_pc.AVVISA = mostra_avviso
    threading.Thread(target=agente_pc.servizio, args=(INDIRIZZO, fermo), daemon=True, name="jack-sottofondo").start()
    if COMPILATO and (os.name == "nt" or LINUX):
        threading.Thread(target=sorveglia_aggiornamenti, args=(fermo,), daemon=True, name="jack-aggiornamenti").start()
    if MAC or LINUX:
        # Sul Mac niente icona nella barra: un processo con l'icona conterebbe come Jack aperto e il clic
        # sull'app non aprirebbe la finestra. Su Linux molte scrivanie un'icona li' non la mostrano piu'.
        # Si scollega dalla finestra di Jack (Jack Code > I tuoi PC).
        while not fermo.is_set():
            fermo.wait(3600)
        return 0
    vassoio(fermo)
    fermo.set()
    time.sleep(0.5)
    return 0


def mostra_avviso(dati: dict) -> bool:
    """Una notifica arrivata dal server (app/collegamento_pc.py, avvisa)."""
    return avvisi_mac.mostra(dati.get("titolo"), dati.get("corpo"), pagina_di_jack(dati.get("url")), str(dati.get("segno") or ""))


def pagina_di_jack(url) -> str:
    """Una pagina di Jack («/chat?c=...»), mai un altro sito."""
    url = str(url or "")
    return url if re.fullmatch(r"/(?![/\\])[^\s\\]{0,499}", url) else "/chat"


_TOCCO: dict = {"url": "", "dentro": False}  # la notifica toccata, e se la finestra e' gia' passata dal logo a Jack


def notifica_toccata(url: str) -> None:
    """Il Mac apre Jack (o lo porta davanti) da solo: qui si va alla pagina della notifica."""
    url = pagina_di_jack(url)
    finestra = _FINESTRA["f"]
    if not _TOCCO["dentro"] or finestra is None:
        _TOCCO["url"] = url  # Jack si sta aprendo: ci va apri_jack
        return

    def vai() -> None:
        try:
            finestra.restore()
            finestra.load_url(INDIRIZZO + url)
        except Exception as exc:  # noqa: BLE001 - finestra che si sta chiudendo
            annota("notifica toccata", exc)
    threading.Thread(target=vai, daemon=True).start()  # mai dal filo della finestra: aspetterebbe se stesso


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
        return "Un altro dispositivo guarda lo schermo"
    if not agente_pc.leggi_config():
        return "Questo PC non è collegato"
    if agente_pc.in_pausa():
        return "Scollegato per ora"
    if s.get("stato") == "collegato":
        return f"Collegato come {s.get('nome') or 'PC'}"
    if s.get("stato") == "altrove":
        return "Collegato da un'altra app di Jack"
    return (s.get("messaggio") or "Mi collego").rstrip(" .…")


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
            subprocess.Popen(COMANDO_APRI, close_fds=True, env=ambiente_nuovo())  # una finestra tutta sua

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
        print(f"{time.strftime('%d/%m/%Y %H:%M:%S')} «Esci da Jack» dall'icona", file=sys.stderr)
        sospendi_custode()  # chiuso da te: il custode non lo riaccende (torna al prossimo accesso a Windows)
        fermo.set()
        icon.stop()

    def togli_jack(icon, item=None):
        disinstalla()
        esci(icon)

    in_corso = threading.Event()

    def accesso(icon, item=None):
        if in_corso.is_set():
            return
        in_corso.set()

        def fai():
            try:
                esito = accesso_da_lontano(not accesso_attivo())
            except Exception:  # noqa: BLE001
                esito = "Accesso da lontano: non ci sono riuscito. Riprova."
            in_corso.clear()
            try:
                icon.notify(esito[:250], "Jack")  # la notifica del computer, col logo di Jack
                icon.update_menu()
            except Exception:  # noqa: BLE001
                pass
        threading.Thread(target=fai, daemon=True).start()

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
        # A che serve si legge qui, prima di accenderlo: nessuna finestra in piu', il permesso lo chiede gia' Windows.
        pystray.MenuItem(lambda item: "Accesso da lontano: acceso" if accesso_attivo() else "Accesso da lontano", pystray.Menu(
            pystray.MenuItem("A PC bloccato scrivi il PIN dal telefono e Jack lo scrive qui", None, enabled=False),
            pystray.MenuItem("Il PIN non si salva. Windows chiede il permesso (PowerShell)", None, enabled=False),
            pystray.MenuItem(lambda item: "Aspetto Windows" if in_corso.is_set() else "Spegni" if accesso_attivo() else "Accendi",
                             accesso, enabled=lambda item: not in_corso.is_set()),
        ), visible=lambda item: os.name == "nt" and collegato()),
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


def profilo() -> Path:
    """Dove la finestra tiene l'accesso, le scelte e la copia di Jack per quando manca la rete."""
    return DATI / "profilo"


class Bussata:
    """Jack risponde? Si comincia a chiederlo mentre la finestra si prepara: quando e' pronta di solito si sa gia'."""

    def __init__(self) -> None:
        self.risposto = threading.Event()
        self.manca_rete = False  # l'ultima volta non si e' trovato nessuno (diverso da: ci mette tanto)
        threading.Thread(target=self._bussa, daemon=True, name="jack-bussa").start()

    def _bussa(self) -> None:
        while True:
            try:
                with urllib.request.urlopen(f"{INDIRIZZO}/salute", timeout=20):
                    self.risposto.set()
                    return
            except (TimeoutError, urllib.error.HTTPError):
                self.manca_rete = False
            except Exception:  # noqa: BLE001
                self.manca_rete = True
            time.sleep(2)


def gia_aperto() -> bool:
    """Jack si e' gia' aperto in questa finestra? Allora la sua pagina e' rimasta nel computer (static/sw.js) e si apre anche
    senza rete, coi messaggi che aspettano. Sul Mac la finestra non la tiene; su Linux non e' provato."""
    return os.name == "nt" and sigla.vista(profilo()) == INDIRIZZO and \
        (profilo() / "EBWebView" / "Default" / "Service Worker" / "CacheStorage").is_dir()


def apri_jack(finestra, bussata: Bussata, subito: float = 3, poi: float = 60) -> None:
    """Dal logo alla pagina vera. Se Jack non risponde, chi lo ha gia' aperto qui dopo un momento entra lo stesso; chi lo apre per
    la prima volta legge che manca la connessione, e la pagina va avanti da sola appena torna (sigla.senza_rete)."""
    # Il logo a schermo: la pagina vera lo ritrova li'. La prima volta il motore della finestra si prepara con calma, e
    # chiedergli la pagina prima non la fa arrivare prima: si vedrebbe solo una finestra vuota.
    finestra.events.loaded.wait(15)
    inizio = time.monotonic()
    while not bussata.risposto.wait(0.25):
        passati = time.monotonic() - inizio
        if passati > subito and gia_aperto():
            break
        if passati > (subito if bussata.manca_rete else poi):
            _TOCCO["dentro"] = True
            finestra.evaluate_js(sigla.senza_rete(INDIRIZZO))
            return
    _TOCCO["dentro"] = True
    if _TOCCO["url"]:
        finestra.load_url(INDIRIZZO + _TOCCO["url"])
    else:
        sigla.avanti(finestra, INDIRIZZO)


def icona() -> str | None:
    # Dentro Jack.exe i file aggiunti con --add-data stanno in sys._MEIPASS.
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    for p in ((base / "jack.png",) if LINUX else ()) + (base / "jack.ico", base / "static" / "icons" / "jack.ico"):
        if p.exists():
            return str(p)
    return None


def prova() -> int:
    """Jack.exe --prova (lo usano le build, prima di pubblicare): il programma compilato parte e ha dentro i suoi
    pezzi? Ritorna 0 se si', 1 se manca qualcosa. Non apre finestre e non si collega a niente. Con JACK_PROVA_ESITO
    scrive in quel file che cosa manca (un programma senza console non puo' stamparlo)."""
    import importlib
    mancanti = []
    if os.environ.get("JACK_PROVA_SCAMBIO") and COMPILATO and os.name == "nt":   # come fa l'aggiornamento: a Jack aperto, al suo posto arriva un altro file. I pezzi si devono trovare lo stesso
        qui = Path(sys.executable)
        qui.replace(qui.with_name(qui.stem + "-vecchio.exe"))
        qui.write_bytes(b"MZ" + bytes(range(256)) * 40_000)
    if COMPILATO and (os.name == "nt" or LINUX) and not re.fullmatch(r"[0-9a-f]{40}", versione_mia()):
        mancanti.append("versione.txt")  # senza, Jack.exe non saprebbe mai di essere vecchio
    if agente_pc is None:
        mancanti.append("app.agente_pc")
    moduli = ["webview", "websockets", "app.pc_strumenti", "app.permessi_code", "app.pc_rete", "app.pc_schermo", "app.pc_guardia", "app.pc_git"]
    if os.name == "nt":  # l'icona vicino all'orologio, lo schermo, la firma degli aggiornamenti, l'accesso da lontano
        moduli += ["pystray", "PIL.Image", "mss", "pyautogui", "cryptography.hazmat.primitives.asymmetric.ed25519",
                   "app.pc_accesso", "app.cornice", "app.cornice_scheda", "app.cornice_domanda", "app.pc_browser", "app.pannello", "app.attivita", "schede_browser"]
    if MAC:  # lo schermo, il mouse, i pulsanti, le scritte e la firma degli aggiornamenti
        moduli += ["PIL.Image", "mss", "Quartz", "ApplicationServices", "Vision", "UserNotifications", "app.mac", "app.pc_schermo", "app.pc_browser",
                   "cryptography.hazmat.primitives.asymmetric.ed25519"]
    if LINUX:  # la finestra, lo schermo, il mouse, i pulsanti e la firma degli aggiornamenti
        moduli += ["PyQt6.QtWebEngineWidgets", "webview.platforms.qt", "PIL.Image", "mss", "Xlib.display", "Xlib.ext.xtest", "Xlib.ext.randr", "jeepney.io.blocking",
                   "app.linux", "app.linux_gnome", "app.linux_kde", "app.pc_schermo", "app.pc_browser", "cryptography.hazmat.primitives.asymmetric.ed25519"]
    for modulo in moduli:
        try:
            importlib.import_module(modulo)
        except Exception as exc:  # noqa: BLE001
            mancanti.append(f"{modulo} ({exc.__class__.__name__}: {exc})")
    if os.name == "nt":  # la scheda sullo schermo scrive coi caratteri dell'app: senza, userebbe quelli di Windows e nessuno se ne accorgerebbe
        try:
            from app import cornice_scheda
            cornice_scheda.caratteri_a_posto()
        except Exception as exc:  # noqa: BLE001
            mancanti.append(f"i caratteri della scheda ({exc.__class__.__name__}: {exc})")
    try:  # lo schermo dal vivo sul telefono: senza WebP ogni immagine peserebbe il doppio, e nessuno se ne accorgerebbe
        from PIL import Image
        from app import pc_vivo
        if not pc_vivo._scrivi(Image.new("RGB", (64, 48), (36, 99, 235)), 50).startswith("UklGR"):  # «RIFF» in base64
            mancanti.append("le immagini leggere dello schermo dal vivo (WebP)")
    except Exception as exc:  # noqa: BLE001
        mancanti.append(f"lo schermo dal vivo ({exc.__class__.__name__}: {exc})")
    esito = os.environ.get("JACK_PROVA_ESITO")
    if esito:
        try:
            Path(esito).write_text("\n".join(mancanti) if mancanti else "ok", encoding="utf-8")
        except OSError:
            pass
    return 1 if mancanti else 0


def prepara_linux() -> None:
    """Prima di aprire la finestra su Linux: le pagine girano in un recinto (la «sandbox» di Chromium), che certe distribuzioni non lasciano fare ai
    programmi scaricati. Li' la finestra non si aprirebbe: si va senza, e dentro ci si apre solo Jack (i link esterni vanno nel browser)."""
    os.environ.setdefault("QT_API", "pyqt6")
    try:
        recinto = subprocess.run(["unshare", "--user", "--map-root-user", "true"], stdin=subprocess.DEVNULL, capture_output=True, timeout=5).returncode == 0
    except (OSError, subprocess.SubprocessError):
        recinto = False
    if not recinto:
        os.environ["QTWEBENGINE_DISABLE_SANDBOX"] = "1"
    nel_menu_linux()


def main() -> None:
    applica_aggiornamento_mac()
    bussata = Bussata()
    if LINUX:
        prepara_linux()
    import webview

    try:
        webview.settings["ALLOW_DOWNLOADS"] = True
        webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
    except Exception:
        pass
    c = sigla.colori(profilo())
    logo = sigla.apertura(c)
    finestra = webview.create_window("Jack", html=logo, width=1200, height=820,
                                     min_size=(420, 560), background_color=c["fondo"], js_api=Ponte())
    _FINESTRA["f"] = finestra
    if MAC:
        avvisi_mac.ascolta(notifica_toccata)
    if agente_pc is not None:
        agente_pc.riprova_subito()  # hai aperto Jack: se il sottofondo stava aspettando dopo un rifiuto, riprova adesso
    assicura_sfondo()
    if COMPILATO:
        threading.Thread(target=aggiorna_da_solo, daemon=True).start()
    try:
        finestra.events.before_show += lambda: (sigla.barra(finestra, c), sigla.di_casa(finestra, logo, INDIRIZZO))
    except Exception:
        pass

    def apri():
        if os.name == "nt" and webview.renderer != "edgechromium":
            # Un Windows vecchio senza WebView2: qui dentro si aprirebbe Internet Explorer. Jack si apre nel browser.
            webbrowser.open(f"{INDIRIZZO}/chat")
            finestra.destroy()
            return
        apri_jack(finestra, bussata)

    profilo().mkdir(parents=True, exist_ok=True)
    opzioni = {"private_mode": False, "storage_path": str(profilo())}
    if os.name == "nt":
        opzioni["gui"] = "edgechromium"
    elif LINUX:
        opzioni["gui"] = "qt"
    if icona():
        opzioni["icon"] = icona()
    parti = lambda: threading.Thread(target=apri, daemon=True).start()  # noqa: E731
    try:
        try:
            webview.start(parti, **opzioni)
        except TypeError:  # pywebview vecchio, senza l'opzione icon
            opzioni.pop("icon", None)
            webview.start(parti, **opzioni)
    except Exception:  # noqa: BLE001 - la finestra non si apre proprio: Jack nel browser, non un errore di Windows
        if finestra.events.shown.is_set():
            raise
        webbrowser.open(f"{INDIRIZZO}/chat")


if __name__ == "__main__":
    if "--digita" in sys.argv:  # il pezzo che scrive il PIN nella schermata di accesso (lo fa partire il servizio)
        from app import pc_accesso
        sys.exit(pc_accesso.digita_da_ingresso())
    if "--accesso" in sys.argv:
        sys.exit(accesso_sistema())
    if "--prova" in sys.argv:
        sys.exit(prova())
    if "--cornice" in sys.argv:
        from app import cornice
        sys.exit(cornice.main())
    if "--sfondo" in sys.argv:
        sys.exit(sfondo("--dopo" in sys.argv))
    main()
