"""Quando Jack usa il computer si vede: un filo di luce attorno allo schermo, un contorno blu al puntatore quando lo muove lui e, in alto
a destra, una scheda con quello che sta facendo e il pulsante per fermarlo (o il tasto Esc). Se ha bisogno di te la scheda si apre e diventa
la domanda (cornice_domanda.py). Anche quando lo schermo e' guardato dal telefono (Jack Code › Schermo) si vedono bordo e scheda, «Schermo
in diretta»: chi e' davanti al PC lo sa sempre e puo' fermarlo.

Gira come programmino a parte (python -m app.cornice, o Jack.exe --cornice), solo su Windows. Jack e la cornice si parlano con dei file nella
cartella dei dati di Jack su questo PC: ultima azione, lavoro finito, fermato. La cornice non compare negli screenshot che Jack guarda.

Con piu' chat al lavoro (22/12/2026) la cornice e' una sola: resta finche' ne lavora una. Esc e il pulsante sul PC fermano tutte quelle al
lavoro in quel momento; lo Stop di una chat ferma solo lei.
"""
from __future__ import annotations

import json
import math
import os
import re
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

from . import cornice_scheda as cs, insieme, parole_pc, turno_schermo
from .pc_strumenti import cartella_dati

PORTA_UNICA = 8798  # ne gira una sola
_CARTELLA = cartella_dati()
_AZIONE = _CARTELLA / "cornice_azione"
_FINE = _CARTELLA / "cornice_fine"
_FERMA = _CARTELLA / "cornice_ferma"
_PASSI = _CARTELLA / "cornice_passi.json"
_PAUSA = _CARTELLA / "cornice_pausa"  # "fino a quando|quanti secondi mancano": il cursore ce l'ha l'utente
_MUOVE = _CARTELLA / "cornice_muove"  # c'e' mentre Jack sta usando mouse o tastiera
_REMOTO = _CARTELLA / "cornice_remoto"  # lo schermo lo sta guardando (o usando) il telefono
_VELOCE = _CARTELLA / "cornice_veloce"  # l'utente ha chiesto di fare veloce (vale per il lavoro di adesso)
_QUALITA = _CARTELLA / "cornice_qualita"  # la qualita' del disegno scelta a lavoro cominciato: basso, medio, alto, massimo
_FRECCE = _CARTELLA / "cornice_frecce.json"  # le frecce aiutanti: [[x, y, colore, etichetta], ...] dove lavora ognuna
_CLIC = _CARTELLA / "cornice_clic"  # Jack sta per premere il mouse: quel clic e' suo, anche se cade sul pulsante che lo ferma
_ESC = _CARTELLA / "cornice_esc"  # lo stesso per il tasto Esc
_PAROLE = _CARTELLA / "cornice_parole.json"  # le frasi di questo file nella lingua di chi usa Jack: {italiano: tradotta} (dal server)
MAX_FRECCE = 20
# I colori delle mani (gli stessi del riquadro «Squadra» in chat, vedi squadra.COLORI).
COLORI_MANI = ("#4f8cff", "#ff6b6b", "#2ec27e", "#f5a623", "#a66cff", "#00b8d9", "#ff7ac6", "#8bc34a", "#ff8a3d",
               "#5c6bc0", "#26a69a", "#e53935", "#ffd23f", "#7e57c2", "#29b6f6", "#ec407a", "#9ccc65", "#ffa726",
               "#78909c", "#d4e157")
WINDOWS = os.name == "nt"
FERMO_PER = 60  # secondi in cui, dopo «Ferma», Jack non puo' fare niente
SENZA_AZIONI = 90  # la cornice se ne va da sola
SU = 48  # la scheda sta sotto i pulsanti delle finestre: non copre la X
# Strumenti che muovono qualcosa sullo schermo: con questi compare la cornice.
SI_VEDE = {"guarda", "clicca", "scrivi_testo", "premi_tasti", "scorri", "apri", "elementi", "clicca_elemento"}


def _leggi_passi() -> list:
    """Il diario dei passaggi: [[quando, frase, stato, dove]], stato 0 in corso, 1 fatto, 2 non riuscito, 3 pensiero; dove: il sito, se c'e'."""
    try:
        return json.loads(_PASSI.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def _scrivi_passi(passi: list) -> None:
    try:
        _CARTELLA.mkdir(parents=True, exist_ok=True)
        nuovo = _PASSI.with_suffix(".tmp")
        # Quello che sta ancora facendo resta, anche se intanto ha detto molte cose (un disegno dura minuti).
        passi = [p for p in passi[:-12] if p[2] == 0][-3:] + passi[-12:]
        nuovo.write_text(json.dumps(passi, ensure_ascii=False), encoding="utf-8")
        for _ in range(5):
            try:
                os.replace(nuovo, _PASSI)
                return
            except OSError:  # la cornice lo sta leggendo proprio adesso
                time.sleep(0.02)
    except OSError:
        pass


def passo(frase: str, stato: int = 0, dove: str = "") -> float:
    """Scrive un passaggio nel diario; ritorna il suo segno, per chiuderlo con esito(). dove: il sito su cui lo fa, se c'e'."""
    frase = " ".join(str(frase or "").split())[:160]
    if not frase or os.environ.get("JACK_SENZA_CORNICE"):
        return 0.0
    passi = _leggi_passi()
    ora = time.time()
    if passi and ora - passi[-1][0] > 180:  # roba di un lavoro vecchio
        passi = []
    _scrivi_passi(passi + [[ora, frase, stato, dove]])
    return ora


def esito(segno: float, stato: int) -> None:
    passi = _leggi_passi()
    for p in passi:
        if p[0] == segno:
            p[2] = int(stato)
            _scrivi_passi(passi)
            return


def pausa(restano: float) -> None:
    """Jack aspetta che l'utente lasci mouse e tastiera (0 = riparte)."""
    if os.environ.get("JACK_SENZA_CORNICE"):
        return
    if restano > 0:
        _segna(_PAUSA, f"{restano:.1f}")
    else:
        _PAUSA.unlink(missing_ok=True)


def muove(si: bool) -> None:
    if os.environ.get("JACK_SENZA_CORNICE"):
        return
    if si:
        _segna(_MUOVE)
    else:
        _MUOVE.unlink(missing_ok=True)


_ULTIMO_CLIC = [0.0]


def clicco() -> None:
    """Jack sta per premere il mouse: la cornice cosi' riconosce i suoi clic dai tuoi, e sul telefono si vedono (pc_vivo.py)."""
    _ULTIMO_CLIC[0] = time.time()
    if WINDOWS and not os.environ.get("JACK_SENZA_CORNICE"):
        _segna(_CLIC)


def ultimo_clic() -> float:
    """Quando Jack ha premuto il mouse l'ultima volta (time.time), 0 se mai."""
    return _ULTIMO_CLIC[0]


def premo_esc() -> None:
    """Jack sta per premere Esc (chiude un menu): non e' l'utente che lo ferma."""
    if WINDOWS and not os.environ.get("JACK_SENZA_CORNICE"):
        _segna(_ESC)


def parole(tradotte) -> None:
    """Le frasi di bordo e scheda nella lingua di chi usa Jack; {} = italiano. Da un Jack online di prima non arriva niente."""
    if not isinstance(tradotte, dict) or os.environ.get("JACK_SENZA_CORNICE"):
        return
    try:
        if tradotte:
            _PAROLE.parent.mkdir(parents=True, exist_ok=True)
            _PAROLE.write_text(json.dumps({str(k)[:120]: str(v)[:200] for k, v in list(tradotte.items())[:80]}, ensure_ascii=False), encoding="utf-8")
        else:
            _PAROLE.unlink(missing_ok=True)
    except OSError:
        pass


_LETTE: tuple = (0.0, {})  # (di quando e' il file, le parole)
# Tutte le frasi di «dice»: il server le manda nella lingua di chi usa Jack (ai_router), estrai_frasi.py le fa tradurre.
FRASI = (
    "Jack sta usando il tuo PC", "Per fermare Jack premi Esc", "Ferma Jack · anche con Esc", "Fermato", "Non tocco più niente", "Fatto",
    "{} passaggi in {}", "Ci ho messo {}", "Sto pensando", "Il mouse è tuo", "Riparto tra {} s", "Schermo in diretta", "Si vede sul tuo telefono",
    "Diretta finita", "Lo schermo non si vede più", "Apro la pagina", "Clicco «{}»", "Scrivo «{}»", "Aspetto «{}»", "Aspetto un attimo", "Premo {}",
    "Scorro in su", "Scorro in giù", "Apro {}", "Chiudo {}", "Porto davanti {}", "Guardo le finestre aperte", "Clicco {}", "Clicco",
    "Guardo lo schermo", "Leggo i pulsanti", "Leggo lo schermo", "Disegno in Paint", "Salvo i disegni", "Trascino il mouse", "Lavoro sul PC",
    "Apro un foglio nuovo in Paint", "Faccio l'abbozzo", "Guardo i particolari della foto", "Dipingo i particolari", "manca meno di un minuto",
    "manca circa un minuto", "manca circa {} minuti", "Cambio la qualità", "Ultimi ritocchi",
    "Disegno in {}", "Aspetto che {} finisca di aprirsi", "Prendo un foglio nuovo", "Cerco la matita", "Provo la mano", "Guardo quali colori ci sono", "Disegno con un colore solo", "Disegno",
)


def dice(frase: str, *valori) -> str:
    """La frase nella lingua di chi usa Jack; al posto di ogni «{}» un valore, in ordine."""
    global _LETTE
    try:
        quando = _PAROLE.stat().st_mtime
        if quando != _LETTE[0]:
            _LETTE = quando, json.loads(_PAROLE.read_text(encoding="utf-8"))
        frase = _LETTE[1].get(frase) or frase
    except (OSError, ValueError, AttributeError):
        pass
    for v in valori:
        frase = frase.replace("{}", str(v), 1)
    return frase


def in_pausa() -> float:
    """Secondi che mancano alla ripartenza, 0 se non e' in pausa."""
    try:
        quando, _, restano = _PAUSA.read_text(encoding="ascii").partition("|")
        return float(restano) if time.time() - float(quando) < 0.6 else 0.0
    except (OSError, ValueError):
        return 0.0


def veloce() -> None:
    """L'utente ha chiesto «fai veloce» (dalla chat). Per un disegno vuol dire la qualita' «basso»."""
    _segna(_VELOCE)
    qualita("basso")


def qualita(livello: str) -> None:
    """La qualita' scelta dall'utente mentre Jack disegna (la domanda in chat): vale per il lavoro di adesso."""
    _segna(_QUALITA, livello)


def qualita_chiesta(dal: float) -> str:
    """L'ultima qualita' scelta dopo l'istante «dal», o «»."""
    return _cosa(_QUALITA) if _quando(_QUALITA) > dal else ""


def veloce_chiesto(dal: float) -> bool:
    """«Fai veloce» chiesto dopo l'istante «dal» (l'inizio del lavoro di adesso)?"""
    return _quando(_VELOCE) > dal


def frecce(punti: list | None, di: str = "") -> None:
    """Dove lavorano le frecce aiutanti, una per mano o per zona del lavoro: (x, y) oppure
    {"x", "y", "colore", "etichetta"}. Senza colore, quello della mano col suo numero. None o [] = nessuna.
    «di»: chi le muove, se non e' il lavoro in corso col mouse («mani» = quelle del browser, che lavorano insieme a lui)."""
    if os.environ.get("JACK_SENZA_CORNICE"):
        return
    file = _FRECCE.with_name(f"{_FRECCE.stem}_{di}_{os.getpid()}.json") if di else _FRECCE
    try:
        if punti:
            righe = []
            for i, p in enumerate(punti[:MAX_FRECCE]):
                x, y, colore, etichetta = ((p.get("x"), p.get("y"), p.get("colore"), p.get("etichetta"))
                                           if isinstance(p, dict) else (p[0], p[1], None, None))
                colore = colore if isinstance(colore, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", colore) else \
                    COLORI_MANI[i % len(COLORI_MANI)]
                righe.append([int(x), int(y), colore, " ".join(str(etichetta or "").split())[:24]])
            # Scritto a parte e messo al suo posto intero: svuotato e riempito, chi disegna ogni tanto lo trovava vuoto e la freccia lampeggiava.
            nuovo = file.with_name(f"{file.stem}.{os.getpid()}-{threading.get_ident()}.tmp")
            nuovo.write_text(json.dumps(righe, ensure_ascii=False), encoding="utf-8")
            for _ in range(20):
                try:
                    os.replace(nuovo, file)
                    break
                except PermissionError:   # Windows: qualcuno lo sta leggendo proprio adesso
                    time.sleep(0.002)
            else:
                nuovo.unlink(missing_ok=True)   # resta la posizione di prima: la prossima arriva entro un secondo
        else:
            for _ in range(20):
                try:
                    file.unlink(missing_ok=True)
                    break
                except PermissionError:
                    time.sleep(0.002)
    except OSError:
        pass


def _riprova(cosa):
    """Windows, nell'istante in cui un file prende il posto di un altro, puo' dire di no: si richiede subito."""
    for _ in range(10):
        try:
            return cosa()
        except PermissionError:
            time.sleep(0.002)
    return cosa()


def _intero(file: Path) -> str:
    return _riprova(lambda: file.read_text(encoding="utf-8"))


_FRECCE_VISTE: set[Path] = set()   # i file letti bene l'ultima volta


def _leggi_frecce() -> list:
    """Le frecce da disegnare adesso. Su Windows, nell'istante in cui un file prende il posto di un altro, quel nome puo' non esserci (1 lettura su 3.000, 2/1/2027): se un attimo fa c'era si riguarda subito."""
    tutte: list = []
    for file in (_FRECCE, *sorted({*_FRECCE.parent.glob(f"{_FRECCE.stem}_*.json"), *(f for f in _FRECCE_VISTE if f != _FRECCE)})):
        for ancora in ((0.002, 0.004, 0.008, 0) if file in _FRECCE_VISTE else (0,)):
            try:
                vecchia = time.time() - _riprova(file.stat).st_mtime
                if vecchia > 3:  # un lavoro finito o fermato non lascia frecce sullo schermo
                    _FRECCE_VISTE.discard(file)
                    if vecchia > 3600 and file != _FRECCE:
                        file.unlink(missing_ok=True)  # di un Jack spento mentre le mani lavoravano
                    break
                # Anche [x, y] da solo: il Jack del PC acceso prima di un aggiornamento scrive ancora cosi'.
                tutte += [(int(p[0]), int(p[1]), str(p[2]) if len(p) > 2 else COLORI_MANI[i % len(COLORI_MANI)],
                           str(p[3]) if len(p) > 3 else "")
                          for i, p in enumerate(json.loads(_intero(file))[:MAX_FRECCE])]
                _FRECCE_VISTE.add(file)
                break
            except (OSError, ValueError, TypeError, IndexError):
                if ancora:
                    time.sleep(ancora)
                else:
                    _FRECCE_VISTE.discard(file)   # non c'e' piu' davvero
    return tutte[:MAX_FRECCE]


def pensiero(frase: str) -> None:
    """Quello che Jack dice tra un'azione e l'altra (solo se sta gia' usando il PC)."""
    if _leggi_passi():
        passo(frase, 3)


def frase(nome: str, a: dict) -> str:
    """Cosa sta facendo, in prima persona: la sua spiegazione se c'e', altrimenti una frase fatta."""
    detta = " ".join(str(a.get("spiegazione") or "").split()).rstrip(" .")
    if detta:
        return detta[:1].upper() + detta[1:]

    def corto(chiave: str, n: int = 40) -> str:
        v = " ".join(str(a.get(chiave) or "").split())
        return v if len(v) <= n else v[:n].rstrip() + "…"

    if nome == "scrivi_testo":
        return dice("Scrivo «{}»", corto("testo"))
    if nome == "premi_tasti":
        return dice("Premo {}", corto("tasti", 30))
    if nome == "scorri":
        return dice("Scorro in su" if str(a.get("direzione", "")).lower().startswith("su") else "Scorro in giù")
    if nome == "apri":
        return dice("Apro {}", corto("cosa"))
    if nome == "chiudi":
        return dice("Chiudo {}", corto("cosa"))
    if nome == "finestre":
        return dice("Porto davanti {}", corto("porta_davanti")) if a.get("porta_davanti") else dice("Guardo le finestre aperte")
    if nome == "disegna" and a.get("programma"):
        return dice("Disegno in {}", corto("programma"))
    if nome == "clicca_elemento" and a.get("nome"):
        return dice("Clicco {}", str(a["nome"])[:40])
    fisse = {"guarda": "Guardo lo schermo", "clicca": "Clicco", "elementi": "Leggo i pulsanti", "testo": "Leggo lo schermo",
             "disegna": "Disegno in Paint", "salva_disegni": "Salvo i disegni", "trascina": "Trascino il mouse"}
    return dice(fisse.get(nome, "Lavoro sul PC"))


def _segna(file: Path, cosa: str = "") -> None:
    try:
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(f"{time.time()}|{cosa}", encoding="ascii")
    except OSError:
        pass


def _quando(file: Path) -> float:
    try:
        return float(file.read_text(encoding="ascii").split("|")[0])
    except (OSError, ValueError):
        return 0.0


def _cosa(file: Path | None = None) -> str:
    """Lo strumento dell'ultima azione, per la scritta in alto (o quello che dice un altro dei file)."""
    try:
        return (file or _AZIONE).read_text(encoding="ascii").partition("|")[2]
    except (OSError, ValueError):
        return ""


_INIZI: dict[str, float] = {}      # chat -> quando e' cominciata la richiesta a cui sta lavorando
_AL_LAVORO: dict[str, float] = {}  # chat -> l'ultima cosa fatta sullo schermo (o nel browser di Jack)
_FERMATE: set[str] = set()         # le chat dove l'utente ha premuto Stop: ferme fino alla loro richiesta dopo


def fermato() -> bool:
    """L'utente ha fermato Jack? Esc e il pulsante sul PC valgono per tutte le chat che stavano lavorando, lo Stop di una
    chat solo per lei; per tutte, fino alla loro richiesta dopo. Chi non dice la chat (un Jack online di prima) resta fermo
    un minuto."""
    chat = insieme.chat_adesso()
    if chat and chat in _FERMATE:
        return True
    sul_pc, inizio = _quando(_FERMA), _INIZI.get(chat) if chat else None
    return time.time() - sul_pc < FERMO_PER if inizio is None else sul_pc >= inizio


def nuova_richiesta() -> None:
    """Una richiesta nuova dell'utente: per lei il «Ferma» di prima non vale piu'."""
    chat = insieme.chat_adesso()
    if chat:
        for ricordi in (_INIZI, _AL_LAVORO):
            while len(ricordi) > 200:
                ricordi.pop(next(iter(ricordi)))
        ora = time.time()   # su Windows va a scatti di 15 millesimi: nello stesso scatto di un «Ferma», la richiesta viene dopo
        _INIZI[chat] = ora + 0.001 if _quando(_FERMA) == ora else ora
        _FERMATE.discard(chat)
        if turno_schermo.in_corso():
            return  # pausa e movimento sono di un'altra chat che sta lavorando
    else:
        try:
            _FERMA.unlink()
        except OSError:
            pass
    for f in (_PAUSA, _MUOVE):  # rimasti da un lavoro interrotto
        f.unlink(missing_ok=True)


def ferma() -> None:
    """«Ferma» dato da lontano (pulsante Stop in chat): quella chat non tocca piu' niente. Senza chat (un Jack online di
    prima, il PC scollegato) si fermano tutte."""
    chat = insieme.chat_adesso()
    if not chat:
        _segna(_FERMA)
        return
    if len(_FERMATE) > 500:
        _FERMATE.clear()
    _FERMATE.add(chat)
    fine(fermata=True)


def guardato() -> None:
    """Chi segue la chat dal telefono vede lo schermo mentre Jack ci lavora (pc_vivo.py): la scheda lo dice, e basta. Non e' un'azione: se
    no, quando il telefono smette di guardare, la scheda crederebbe finito anche il lavoro di Jack."""
    _segna(_REMOTO)


def remoto() -> None:
    """Il telefono guarda lo schermo da Jack Code: la cornice lo dice anche se Jack non sta facendo niente (e si puo' fermare)."""
    guardato()
    if not al_lavoro():
        azione("remoto")


def _remoto_ora() -> bool:
    return time.time() - _quando(_REMOTO) < 6


def fine(fermata: bool = False) -> None:
    """La chat di adesso ha finito (o l'utente l'ha fermata): la cornice se ne va, se non sta lavorando un'altra."""
    chat, ora = insieme.chat_adesso(), time.time()
    _AL_LAVORO.pop(chat, None)
    if chat and (any(ora - t < turno_schermo.TIENE for t in _AL_LAVORO.values()) or turno_schermo.un_altro()):
        return
    if _quando(_AZIONE):
        _segna(_FINE, "fermato" if fermata else "")


def azione(cosa: str = "") -> None:
    """Jack sta per fare (o ha appena fatto) qualcosa: accende la cornice se serve."""
    _segna(_AZIONE, cosa)
    if cosa != "remoto":  # chi guarda dal telefono non e' una chat al lavoro
        _AL_LAVORO[insieme.chat_adesso()] = time.time()
    accendi()


def _solo(cosa: str) -> bool:
    """Non sta usando il computer: qualcuno guarda dal telefono, o Jack naviga nel pannello di Jack Code, che si vede gia' li'."""
    return cosa in ("remoto", "pannello")


def al_lavoro() -> bool:
    """Una chat sta usando lo schermo, anche se da un po' non tocca niente (sta pensando, o aspetta una risposta)?"""
    return any(time.time() - t < 600 for t in _AL_LAVORO.values())


def accendi() -> None:
    """La cornice, se non c'e' gia'."""
    if os.name != "nt" or os.environ.get("JACK_SENZA_CORNICE"):
        return
    prova = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        prova.bind(("127.0.0.1", PORTA_UNICA))
    except OSError:
        return  # gia' accesa
    finally:
        prova.close()
    eseguibile = Path(sys.executable)
    senza_finestra = eseguibile.with_name("pythonw.exe")
    if getattr(sys, "frozen", False):  # dentro Jack.exe: lo stesso programma, in modalita' cornice
        comando = [str(eseguibile), "--cornice"]
    else:
        comando = [str(senza_finestra if senza_finestra.exists() else eseguibile), "-m", "app.cornice"]
    try:
        subprocess.Popen(comando, cwd=Path(__file__).resolve().parent.parent, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=subprocess.CREATE_NO_WINDOW)
        time.sleep(0.7)  # il tempo di comparire prima che il mouse si muova
    except OSError:
        pass


# ------------------------------------------------------------------ i disegni

# Il bordo dello schermo: la tinta, quella della cometa che ci gira intorno, quanta cometa c'e' e quanto si vede.
TINTE = {"lavora": {"tinta": (37, 99, 235), "chiara": (191, 219, 254), "cometa": 1.0, "forza": 1.0},
         "serve": {"tinta": (224, 138, 18), "chiara": (255, 220, 150), "cometa": 0.0, "forza": 1.0},   # ambra: ha bisogno di te
         "tuo": {"tinta": (120, 128, 146), "chiara": (205, 210, 222), "cometa": 0.0, "forza": 0.55},
         "fermo": {"tinta": (217, 45, 32), "chiara": (254, 202, 202), "cometa": 0.0, "forza": 1.0}}
TINTE["finita"] = {**TINTE["lavora"], "cometa": 0.0}
_FRECCIA = [(0, 0), (0, 17), (4.2, 13.2), (7.1, 19.6), (10.6, 18), (7.6, 11.8), (13.4, 11.8)]


class Disegni:
    """Il bordo dello schermo, il contorno del puntatore e le frecce delle mani. Quello che non cambia si calcola una volta sola."""

    def __init__(self, larghezza: int, altezza: int, scala: float):
        from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

        self.Image, self.ImageChops, self.ImageDraw = Image, ImageChops, ImageDraw
        self.ImageFilter, self.ImageFont = ImageFilter, ImageFont
        self.w, self.h, self.s = larghezza, altezza, scala
        self.penna = cs.Penna(self)
        self.spessore = t = self.px(18)
        self.zone = [(0, 0, larghezza, t), (larghezza - t, t, larghezza, altezza - t),
                     (0, altezza - t, larghezza, altezza), (0, t, t, altezza - t)]

        # Un filo pieno sul margine e un alone che sfuma verso l'interno; negli angoli gira in tondo.
        def quanto(dentro: float) -> int:
            filo = max(0.0, min(1.0, 2.4 * scala + 0.5 - dentro))
            return round(255 * max(0.95 * filo, 0.45 * max(0.0, 1 - dentro / t) ** 1.8))

        r = self.px(26)
        angolo = Image.new("L", (r, r))
        angolo.putdata([quanto(max(0.0, r - math.hypot(r - x - 0.5, r - y - 0.5))) for y in range(r) for x in range(r)])
        profilo = Image.new("L", (1, t))
        profilo.putdata([quanto(y + 0.5) for y in range(t)])
        alto = profilo.resize((larghezza, t))
        alto.paste(angolo.crop((0, 0, r, t)), (0, 0))
        alto.paste(angolo.crop((0, 0, r, t)).transpose(Image.FLIP_LEFT_RIGHT), (larghezza - r, 0))
        lato = profilo.transpose(Image.TRANSPOSE).resize((t, altezza - 2 * t))
        lato.paste(angolo.crop((0, t, t, r)), (0, 0))
        lato.paste(angolo.crop((0, t, t, r)).transpose(Image.FLIP_TOP_BOTTOM), (0, altezza - t - r))
        self.forme = [Image.merge("RGBA", (f,) * 4) for f in (alto, lato.transpose(Image.FLIP_LEFT_RIGHT), alto.transpose(Image.FLIP_TOP_BOTTOM), lato)]
        # La cometa: quanta luce c'e' in ogni punto del giro. Due giri di fila, per poterlo tagliare da qualsiasi punto.
        self.giro = giro = 2 * (larghezza + altezza - 2 * t)
        testa, davanti = giro // 2, self.px(60)
        self.nastro = Image.new("L", (giro * 2, 1))
        self.nastro.putdata([round(255 * (math.exp(-(testa - i) / (giro * 0.075)) if i <= testa else math.exp(-((i - testa) / davanti) ** 2))) for i in range(giro)] * 2)
        self._aiutanti: dict = {}

    def px(self, v: float) -> int:
        return int(round(v * self.s))

    def pronta(self, immagine):
        """Come la vuole Windows: rosso e blu scambiati, e i colori gia' moltiplicati per la trasparenza."""
        r, g, b, a = immagine.split()
        m = self.ImageChops.multiply
        return self.Image.merge("RGBA", (m(b, a), m(g, a), m(r, a), a))

    def _liscio(self, w: int, h: int, disegna):
        """Disegna grande e poi rimpicciolisce: bordi senza scalini."""
        im = self.Image.new("RGBA", (w * 3, h * 3), (0, 0, 0, 0))
        disegna(self.ImageDraw.Draw(im), 3)
        return im.resize((w, h), self.Image.LANCZOS)

    def bordo(self, secondi: float, tema: dict, lampo: float = 0.0) -> list:
        """Le quattro strisce (alto, destra, basso, sinistra) in questo istante, gia' pronte per Windows. lampo: si accende tutto un momento
        (Jack guarda lo schermo)."""
        Image, giro = self.Image, self.giro
        tinta, base = cs.misto(tema["tinta"], tema["chiara"], lampo * 0.6), 0.72 + 0.28 * max(lampo, 1 - tema["cometa"])
        luce = [v / 255 for v in range(256)]
        quanto = [base + (1 - base) * v for v in luce]   # dove passa la cometa si vede di piu'
        colori = [[round((a + (b - a) * v * tema["cometa"]) * q) for v, q in zip(luce, quanto)] for a, b in zip(tinta[::-1], tema["chiara"][::-1])]
        inizio = (giro // 2 - int(secondi / 6 * giro)) % giro   # un giro ogni sei secondi
        riga = self.nastro.crop((inizio, 0, inizio + giro, 1))
        riga = Image.merge("RGBA", [riga.point(c) for c in (*colori, [round(255 * q) for q in quanto])])
        fuori, da = [], 0
        for i, forma in enumerate(self.forme):
            lungo = forma.height if i % 2 else forma.width
            pezzo = riga.crop((da, 0, da + lungo, 1))
            da += lungo
            if i >= 2:  # sotto e a sinistra si va al contrario: la cometa gira in tondo
                pezzo = pezzo.transpose(Image.FLIP_LEFT_RIGHT)
            pezzo = (pezzo.transpose(Image.TRANSPOSE) if i % 2 else pezzo).resize(forma.size, Image.NEAREST)
            fuori.append(self.ImageChops.multiply(pezzo, forma).tobytes())
        return fuori

    # ---- il puntatore

    @property
    def punta(self) -> int:
        return self.px(14)  # dove sta la punta della freccia dentro i disegni qui sotto

    @property
    def intorno(self) -> int:
        return self.px(20)  # quanto e' piu' largo, da ogni parte, il contorno qui sotto

    def contorno(self, sagoma=None):
        """Il puntatore quando lo muove Jack: dietro a quello di Windows, della stessa forma (freccia, mano, testo), una sagoma blu piu' larga
        col filo bianco e un po' di luce intorno. sagoma: la forma, gia' grande come si vede; senza, la freccia di Jack."""
        Image, m, k = self.Image, self.intorno, 3
        if sagoma is None:
            sagoma = self._liscio(self.px(15), self.px(21), lambda g, k: g.polygon([(x * self.s * k, y * self.s * k) for x, y in _FRECCIA], fill=(0, 0, 0, 255))).getchannel("A")
        w, h = sagoma.width + 2 * m, sagoma.height + 2 * m
        grande = Image.new("L", (w * k, h * k), 0)
        grande.paste(sagoma.resize((sagoma.width * k, sagoma.height * k), Image.LANCZOS), (m * k, m * k))

        def sfuma(im, di: float):
            return im.filter(self.ImageFilter.GaussianBlur(di * self.s * k))

        def larga(di: float):  # la sagoma, piu' larga di tanto da ogni parte: resta la sua forma, con le punte tonde
            fuori = grande
            for gradi in range(0, 360, 15):
                x, y = math.cos(math.radians(gradi)), math.sin(math.radians(gradi))
                fuori = self.ImageChops.lighter(fuori, self.ImageChops.offset(grande, round(x * di * self.s * k), round(y * di * self.s * k)))
            return fuori

        blu, bianca = larga(2.7), larga(4)
        im = Image.new("RGBA", grande.size, (*cs.BLU, 0))
        im.putalpha(sfuma(larga(5), 4).point([v // 2 for v in range(256)]))
        for tinta, forma in (((10, 20, 60), sfuma(self.ImageChops.offset(bianca, 0, self.px(1.5) * k), 1.6).point([v // 3 for v in range(256)])), (cs.BIANCO, bianca), (cs.BLU, blu)):
            sopra = Image.new("RGBA", grande.size, (*tinta, 0))
            sopra.putalpha(forma)
            im.alpha_composite(sopra)
        return im.resize((w, h), Image.LANCZOS)

    @property
    def grande_aiutante(self) -> tuple[int, int]:
        return self.px(44) + self.px(150), self.px(56)

    def aiutante(self, colore: str, etichetta: str = ""):
        """La freccia di una mano: il suo colore, ferma (con 20 frecce che pulsano lo schermo non sarebbe calmo) e,
        se c'e', una piccola etichetta accanto alla punta. Una volta per colore ed etichetta."""
        chiave = (colore, etichetta)
        if chiave in self._aiutanti:
            return self._aiutanti[chiave]
        try:
            rgb = tuple(int(colore[i:i + 2], 16) for i in (1, 3, 5))
        except (TypeError, ValueError):
            rgb = cs.BLU
        lato = self.px(44)

        def forma(g, k):
            punti = [((self.punta + x * self.s) * k, (self.punta + y * self.s) * k) for x, y in _FRECCIA]
            g.polygon(punti, fill=(*rgb, 255))
            g.line(punti + punti[:2], fill=(255, 255, 255, 255), width=int(1.5 * self.s * k), joint="curve")

        w, h = self.grande_aiutante
        im = self.Image.new("RGBA", (w, h), (0, 0, 0, 0))
        sopra = self._liscio(lato, lato, forma)
        ombra = self.Image.new("RGBA", (lato, lato), (0, 0, 20, 0))
        ombra.putalpha(sopra.getchannel("A").point(lambda v: v * 2 // 5))
        im.alpha_composite(ombra.filter(self.ImageFilter.GaussianBlur(self.px(2))), (self.px(1), self.px(2)))
        im.alpha_composite(sopra)
        if etichetta:
            x0, y0, alto = self.px(30), self.px(30), self.px(20)
            scura = sum(rgb) > 560  # sui colori chiari (giallo) il testo scuro si legge meglio
            testo = self.penna.scritta(self.penna.corta(etichetta, 10.6, "forte", w - x0 - self.px(16)), 10.6, "forte", cs.NERO if scura else cs.BIANCO)
            largo = testo.width + self.px(13)
            im.alpha_composite(self._liscio(largo, alto, lambda g, k: g.rounded_rectangle((0, 0, largo * k - 1, alto * k - 1), radius=alto * k // 2, fill=(*rgb, 240))), (x0, y0))
            im.alpha_composite(testo, (x0 + self.px(7), y0 + (alto - testo.height) // 2))
        self._aiutanti[chiave] = im
        return im

    def onde(self) -> list:
        """L'onda di un clic di Jack: un cerchio che si allarga e svanisce."""
        lato, fotogrammi = self.px(60), []
        for i in range(16):
            q = cs.morbido(i / 15)

            def disegna(g, k, q=q):
                c, r = lato * k / 2, self.px(5 + 23 * q) * k
                g.ellipse((c - r, c - r, c + r, c + r), fill=(*cs.BLU, int(60 * (1 - q))), outline=(*cs.BLU, int(255 * (1 - q))),
                          width=max(1, int((3 - 1.8 * q) * self.s * k)))

            fotogrammi.append(self._liscio(lato, lato, disegna))
        return fotogrammi


# ------------------------------------------------------------------ il programmino

def _programma(u) -> str:
    """Il programma che si vede davanti, dal titolo della sua finestra («Nuovo messaggio - Google Chrome» -> «Google Chrome»)."""
    import ctypes
    titolo = ctypes.create_unicode_buffer(200)
    u.GetWindowTextW(u.GetForegroundWindow(), titolo, 200)
    nome = re.split(r"\s[-–—|]\s", re.sub("[\u200b-\u200f\u202a-\u202e\ufeff]", "", titolo.value))[-1].strip()
    return "" if nome == "Jack" or parole_pc.FINESTRA_FINTA.match(nome) else nome[:60]


def _schermi(u, principale: tuple) -> list:
    """(x, y, larghezza, altezza) di ogni schermo, il principale per primo."""
    finti = os.environ.get("JACK_CORNICE_SCHERMI")  # per le prove con un solo monitor: "x,y,w,h;x,y,w,h"
    if finti:
        return [tuple(int(v) for v in s.split(",")) for s in finti.split(";")]
    import ctypes
    from ctypes import wintypes
    trovati: list = []
    tipo = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HANDLE, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)

    def uno(_m, _dc, r, _d):
        q = r.contents
        trovati.append((q.left, q.top, q.right - q.left, q.bottom - q.top))
        return True

    u.EnumDisplayMonitors(None, None, tipo(uno), 0)
    altri = [s for s in trovati if s[:2] != (0, 0)]
    return [principale, *altri]


def main(clic_di_prova: bool = False) -> int:
    """clic_di_prova: solo per le prove, che non hanno una mano (scripts/pc_finti/prova_domanda.py)."""
    if os.name != "nt":
        return 0
    unico = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        unico.bind(("127.0.0.1", PORTA_UNICA))
    except OSError:
        return 0

    import ctypes
    from ctypes import wintypes as W

    u, g = ctypes.windll.user32, ctypes.windll.gdi32
    u.SetProcessDPIAware()
    from . import cornice_domanda, pc_schermo
    pc_schermo.pixel_veri()  # le frecce arrivano in pixel veri, anche con due schermi ingranditi in modo diverso
    u.CreateWindowExW.restype = W.HWND
    u.CreateWindowExW.argtypes = [W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD, ctypes.c_int, ctypes.c_int,
                                  ctypes.c_int, ctypes.c_int, W.HWND, W.HMENU, W.HINSTANCE, W.LPVOID]
    u.SetWindowPos.argtypes = [W.HWND, W.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.UINT]
    u.GetForegroundWindow.restype, u.GetWindowTextW.argtypes = W.HWND, [W.HWND, W.LPWSTR, ctypes.c_int]
    u.GetDC.restype = g.CreateCompatibleDC.restype = W.HDC
    g.CreateDIBSection.restype = g.SelectObject.restype = W.HANDLE
    g.CreateCompatibleDC.argtypes = [W.HDC]
    g.SelectObject.argtypes = [W.HDC, W.HANDLE]
    g.GetCurrentObject.restype = W.HANDLE

    class Intestazione(ctypes.Structure):
        _fields_ = [("biSize", W.DWORD), ("biWidth", W.LONG), ("biHeight", W.LONG), ("biPlanes", W.WORD),
                    ("biBitCount", W.WORD), ("biCompression", W.DWORD), ("biSizeImage", W.DWORD),
                    ("x", W.LONG), ("y", W.LONG), ("usati", W.DWORD), ("importanti", W.DWORD)]

    class Fusione(ctypes.Structure):
        _fields_ = [("op", ctypes.c_byte), ("flags", ctypes.c_byte), ("alfa", ctypes.c_ubyte), ("formato", ctypes.c_byte)]

    g.CreateDIBSection.argtypes = [W.HDC, ctypes.c_void_p, W.UINT, ctypes.POINTER(ctypes.c_void_p), W.HANDLE, W.DWORD]
    u.UpdateLayeredWindow.argtypes = [W.HWND, W.HDC, ctypes.c_void_p, ctypes.c_void_p, W.HDC,
                                      ctypes.c_void_p, W.DWORD, ctypes.c_void_p, W.DWORD]
    schermo = u.GetDC(None)

    class Strato:
        """Una finestrella trasparente, sempre sopra, che non ruba il fuoco."""

        def __init__(self, w: int, h: int, cliccabile: bool = False):
            self.w, self.h = w, h
            stile = 0x00080000 | 0x00000008 | 0x00000080 | 0x08000000 | (0 if cliccabile else 0x00000020)
            self.hwnd = u.CreateWindowExW(stile & ~0x00080000, "STATIC", None,
                                          0x80000000 | (0x100 if cliccabile else 0), 0, 0, w, h, None, None, None, None)
            # Invisibile negli screenshot di Jack. Va detto PRIMA di renderla a strati, dopo Windows rifiuta.
            if not os.environ.get("JACK_CORNICE_FOTOGRAFABILE"):
                u.SetWindowDisplayAffinity(W.HWND(self.hwnd), 0x11)
            u.SetWindowLongW(W.HWND(self.hwnd), -20, stile)
            self.dc = g.CreateCompatibleDC(schermo)
            info = Intestazione(ctypes.sizeof(Intestazione), w, -h, 1, 32)
            self.punti = ctypes.c_void_p()
            g.SelectObject(self.dc, g.CreateDIBSection(self.dc, ctypes.byref(info), 0, ctypes.byref(self.punti), None, 0))
            self.visibile = self.passa = False

        def mostra(self, x: int, y: int, alfa: int = 255, immagine=None) -> None:
            if immagine is not None:   # puo' essere piu' bassa della finestra: la scheda si allunga e si accorcia
                dati = immagine if isinstance(immagine, bytes) else disegni.pronta(immagine).tobytes()
                self.h = len(dati) // (4 * self.w)
                ctypes.memmove(self.punti, dati, len(dati))
            dove, grande, origine = W.POINT(x, y), W.SIZE(self.w, self.h), W.POINT(0, 0)
            u.UpdateLayeredWindow(self.hwnd, schermo, ctypes.byref(dove), ctypes.byref(grande), self.dc,
                                  ctypes.byref(origine), 0, ctypes.byref(Fusione(0, 0, max(0, min(255, alfa)), 1)), 2)
            if not self.visibile:
                u.ShowWindow(W.HWND(self.hwnd), 8)
                self.visibile = True

        def nascondi(self) -> None:
            if self.visibile:
                u.ShowWindow(W.HWND(self.hwnd), 0)
                self.visibile = False

        def lascia_passare(self, si: bool) -> None:
            """Si vede, ma i clic arrivano a quello che c'e' sotto."""
            if self.passa != si:
                self.passa = si
                stile = u.GetWindowLongW(W.HWND(self.hwnd), -20)
                u.SetWindowLongW(W.HWND(self.hwnd), -20, stile | 0x20 if si else stile & ~0x20)

    larghezza, altezza = u.GetSystemMetrics(0), u.GetSystemMetrics(1)
    scala = max(1.0, u.GetDpiForSystem() / 96)
    disegni = Disegni(larghezza, altezza, scala)
    px = disegni.px
    # Il bordo su tutti gli schermi, la scheda solo sul principale.
    schermi = [(0, 0, disegni), *((sx, sy, Disegni(sw, sh, scala)) for sx, sy, sw, sh in _schermi(u, (0, 0, larghezza, altezza))[1:])]
    bordi = [(sx, sy, d, [Strato(z[2] - z[0], z[3] - z[1]) for z in d.zone]) for sx, sy, d in schermi]
    alta_massimo, m = altezza - px(SU) - px(16), px(cs.MARGINE)
    scheda = cs.Scheda(disegni, alta_massimo)
    ombra, alone = (Strato(scheda.w + 2 * m, alta_massimo + 2 * m) for _ in range(2))
    tavola = Strato(scheda.w, alta_massimo, cliccabile=True)
    x0, y0 = larghezza - px(16) - scheda.w, px(SU)
    onde = disegni.onde()
    onda = Strato(*onde[0].size)
    aiutanti: list = []      # le frecce delle mani (spariscono quando il cursore e' dell'utente)
    dove_aiutanti: list = []   # dove stanno adesso (scivolano verso il punto nuovo)
    punti_aiutanti: list = []

    # Il contorno del puntatore: la forma si legge da quello di Windows, che resta com'e' (cambiarlo vorrebbe dire lasciarlo cambiato se questo
    # programma cade).
    class Puntatore(ctypes.Structure):
        _fields_ = [("grande", W.DWORD), ("si_vede", W.DWORD), ("chi", W.HANDLE), ("dove", W.POINT)]

    class Forma(ctypes.Structure):
        _fields_ = [("icona", W.BOOL), ("x", W.DWORD), ("y", W.DWORD), ("maschera", W.HANDLE), ("colori", W.HANDLE)]

    class Misura(ctypes.Structure):
        _fields_ = [("tipo", W.LONG), ("w", W.LONG), ("h", W.LONG), ("riga", W.LONG), ("piani", W.WORD), ("bit", W.WORD), ("punti", ctypes.c_void_p)]

    u.GetIconInfo.argtypes = [W.HANDLE, ctypes.POINTER(Forma)]
    u.DrawIconEx.argtypes = [W.HDC, ctypes.c_int, ctypes.c_int, W.HANDLE, ctypes.c_int, ctypes.c_int, W.UINT, W.HANDLE, W.UINT]
    g.GetObjectW.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p]
    puntatore, foglio = Puntatore(ctypes.sizeof(Puntatore)), Strato(128, 128)
    freccia = Strato(px(96), px(96))
    contorni: dict = {None: (disegni.contorno(), 0, 0)}   # il puntatore di Windows -> (il contorno, la punta x, y)

    def contorno_di(chi):
        """Il contorno per il puntatore di adesso; None se e' troppo grande (o non si legge)."""
        if chi not in contorni:
            if len(contorni) > 40:
                for vecchio in list(contorni)[1:]:
                    contorni.pop(vecchio)
            contorni[chi] = None
            forma, misura = Forma(), Misura()
            if u.GetIconInfo(chi, ctypes.byref(forma)):
                g.GetObjectW(forma.colori or forma.maschera, ctypes.sizeof(Misura), ctypes.byref(misura))
                w, h = misura.w, misura.h if forma.colori else misura.h // 2
                for pezzo in (forma.maschera, forma.colori):
                    if pezzo:
                        g.DeleteObject(W.HANDLE(pezzo))
                quanto = max(1.0, min(1.5, 32 * scala / max(1, u.GetSystemMetrics(13))))   # Windows lo mostra ingrandito come lo schermo
                if 0 < w <= 128 and 0 < h <= 128 and max(w, h) * quanto <= freccia.w - 2 * disegni.intorno:
                    viste = []
                    for fondo in (0, 255):   # disegnato sul nero e sul bianco: dove non cambia, li' c'e' il puntatore
                        ctypes.memset(foglio.punti, fondo, 128 * 128 * 4)
                        u.DrawIconEx(foglio.dc, 0, 0, chi, 0, 0, 0, None, 3)
                        viste.append(disegni.Image.frombytes("RGBA", (128, 128), ctypes.string_at(foglio.punti, 128 * 128 * 4)).getchannel("G").crop((0, 0, w, h)))
                    sagoma = disegni.ImageChops.invert(disegni.ImageChops.subtract(viste[1], viste[0]))
                    if sagoma.getbbox():
                        contorni[chi] = (disegni.contorno(sagoma.resize((round(w * quanto), round(h * quanto)), disegni.Image.LANCZOS)), round(forma.x * quanto), round(forma.y * quanto))
        return contorni[chi]

    passi: list = []
    fatti: dict = {}         # i passaggi di questo lavoro: quando -> com'e' andato
    pausa = 0.0              # secondi che mancano alla ripartenza
    tuo_fino = 0.0           # l'utente ha appena mosso il mouse mentre Jack non lo usava
    mosso, ultimo_punto = 0.0, None
    muove_jack, fermo_da = False, 0.0
    di_jack = False          # l'ultimo a muovere il mouse e' stato lui
    si_vede_mio = si_vedono_mani = 0.0
    sopra_da = 0.0           # da quando il mouse dell'utente e' sulla scheda
    disegnato = None         # il contorno che c'e' adesso sullo schermo
    tema = dict(TINTE["lavora"])

    ctypes.windll.winmm.timeBeginPeriod(1)  # pause precise: senza, l'animazione va a scatti
    tasto = int(os.environ.get("JACK_CORNICE_TASTO") or "0x1B", 0)  # Esc (le prove ne usano uno che non fa niente)
    u.GetAsyncKeyState(tasto), u.GetAsyncKeyState(0x01)  # azzera i tasti premuti prima
    msg, punto = W.MSG(), W.POINT()

    class Origine(ctypes.Structure):
        _fields_ = [("dispositivo", ctypes.c_int), ("origine", ctypes.c_int)]

    origine = Origine()

    def clic_vero() -> bool:
        """Il clic appena letto l'ha fatto un mouse, un touchpad o un dito, non un programma: Jack il mouse lo muove davvero, e
        non deve poter premere «Consenti» da solo. Nel dubbio e' no: resta la chat."""
        return bool(u.GetCurrentInputMessageSource(ctypes.byref(origine))) and origine.origine == 1  # IMO_HARDWARE

    carta = None             # la domanda aperta (cornice_domanda.py)
    aperte: list = []
    in_arrivo, pronte = "", []    # quella che un thread sta disegnando: intanto cursore e cornice non si fermano
    risposte: set = set()
    ultima_domanda = 0.0

    def prepara(domanda: dict, quante: int) -> None:
        try:
            pronte.append(cornice_domanda.Carta(disegni, domanda, alta_massimo, quante).scalda())
        except Exception:  # noqa: BLE001 - non si riesce a disegnarla: resta la chat, e la cornice va avanti
            pronte.append(domanda["id"])

    avvio = time.perf_counter()
    avvio_ora = time.time()
    ultimo_bordo = ultimo_file = ultima_scheda = ultimo_sopra = ultimo_davanti = ultima_forma = 0.0
    azione_t, cosa, finito = avvio_ora, _cosa(), 0.0
    vista_azione, sguardo, davanti = 0.0, -9.0, ""
    clic_t = None
    clic_dove = (0, 0)
    premuto = False
    ombra_ora = None
    # Bordo e scheda ci sono quando Jack usa davvero il computer (26/12/2026). Nel pannello restano solo le sue frecce; a chi guarda dal telefono
    # si dice all'inizio, con la scheda e basta, e poi se ne va. Una domanda aperta si vede sempre.
    usa_t = 0.0 if _solo(cosa) else avvio_ora
    avvisa_fino = avvio + 6 if cosa == "remoto" else 0.0
    solo = _solo(cosa)
    si_vede_bordo, si_vede_scheda = 0.0 if solo else 1.0, 0.0 if cosa == "pannello" else 1.0
    uscita = None  # (inizio, «fatto», «fermato», «diretta» finita, o «via»: se n'e' andata da sola, non faceva niente da un po')

    while True:
        ferma_adesso = False
        while u.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
            if msg.message in (0x201, 0x202, 0x203) and msg.hWnd == tavola.hwnd and uscita is None:  # giu', su, giu' del doppio clic
                vero, giu = clic_vero() or clic_di_prova, msg.message != 0x202
                mx, my = ctypes.c_short(msg.lParam & 0xFFFF).value, ctypes.c_short((msg.lParam >> 16) & 0xFFFF).value
                if giu and scheda.sul_pulsante(mx, my):
                    ferma_adesso = vero   # quello di un programma si guarda piu' sotto: puo' essere di Jack
                elif carta and not vero:
                    carta.clic_finto()
                elif carta and (scelta := carta.premuto(mx, my, giu, time.perf_counter())) is not None:
                    if cornice_domanda.rispondi(carta.domanda["id"], scelta):
                        risposte.add(carta.domanda["id"])
                    else:
                        carta.scelta = None  # non e' partita: la domanda resta li'
            u.TranslateMessage(ctypes.byref(msg))
            u.DispatchMessageW(ctypes.byref(msg))
        adesso = time.perf_counter()
        ora = time.time()
        t_ = adesso - avvio
        u.GetCursorPos(ctypes.byref(punto))

        if adesso - ultimo_file > 0.12:
            ultimo_file = adesso
            azione_t = max(_quando(_AZIONE), avvio_ora)
            cosa, finito = _cosa(), _quando(_FINE)
            passi = [p for p in _leggi_passi() if p[0] > avvio_ora - 8]   # quello di prima era un altro lavoro
            fatti.update({p[0]: p[2] for p in passi if p[2] != 3})
            aperte = [d for d in cornice_domanda.leggi() if d["id"] not in risposte]
            if aperte or carta:
                ultima_domanda = ora  # aspettare te non e' stare senza far niente
            if carta and carta.scelta is None and not carta.chiude and carta.domanda["id"] not in {d["id"] for d in aperte}:
                carta.chiude = adesso  # risposto dalla chat, o non serve piu'
            if not carta and not in_arrivo and aperte and uscita is None:
                in_arrivo = aperte[0]["id"]
                threading.Thread(target=prepara, args=(aperte[0], len(aperte)), daemon=True).start()
            if pronte:
                carta, in_arrivo = pronte.pop(), ""
                if not isinstance(carta, cornice_domanda.Carta):
                    risposte.add(carta)
                    carta = None
                elif uscita or carta.domanda["id"] not in {d["id"] for d in aperte}:
                    carta = None  # intanto hai risposto dalla chat
                else:
                    carta.nata = adesso
            pausa = in_pausa()
            punti_aiutanti = _leggi_frecce()
            if pausa:
                azione_t = ora  # aspettare l'utente non e' stare senza far niente
            if cosa == "guarda" and _quando(_AZIONE) - vista_azione > 0.6 and adesso - sguardo > 1:
                sguardo = adesso
            vista_azione = _quando(_AZIONE)
            if not _solo(cosa) and vista_azione > avvio_ora - 1:
                usa_t = vista_azione
            solo = not carta and not aperte and _solo(cosa) and ora - usa_t > 20
        if ogni_tanto := adesso - ultimo_davanti > 0.6:
            ultimo_davanti, davanti = adesso, _programma(u)

        # Se il mouse si muove e non e' Jack a muoverlo, ce l'ha l'utente. (Il segno si legge a ogni
        # fotogramma: in ritardo, i movimenti di Jack sembrerebbero dell'utente.)
        muoveva, muove_jack = muove_jack, _MUOVE.exists()
        if muoveva and not muove_jack:
            fermo_da = adesso
        if ultimo_punto and not muove_jack and adesso - fermo_da > 0.15:
            mosso = mosso * 0.9 + abs(punto.x - ultimo_punto[0]) + abs(punto.y - ultimo_punto[1])
            if mosso > px(24):
                tuo_fino, di_jack = adesso + 2.0, False
        else:
            mosso = 0.0
        ultimo_punto = (punto.x, punto.y)
        if muove_jack and not pausa:
            tuo_fino, di_jack = 0.0, True
        elif pausa:
            di_jack = False

        stato_tasto = u.GetAsyncKeyState(0x01)
        giu = bool(stato_tasto & 0x8000)
        cliccato = giu and not premuto  # solo la pressione di adesso, mai una vecchia
        premuto = giu
        if carta and not giu:
            carta.lasciato(adesso)
        mouse_tuo = pausa > 0 or (tuo_fino > adesso and not muove_jack)
        sulla_scheda = x0 <= punto.x < x0 + scheda.w and y0 <= punto.y < y0 + scheda.h
        sul_pulsante = sulla_scheda and scheda.sul_pulsante(punto.x - x0, punto.y - y0)
        if uscita and uscita[1] != "fermato" and (aperte or _quando(_AZIONE) > avvio_ora + (uscita[0] - avvio)):
            uscita = None  # e' ripartito (o ti chiede qualcosa) mentre stava salutando
            azione_t = _quando(_AZIONE)
        if uscita is None:
            # Un clic vero sul pulsante, e Esc, valgono subito; se la scheda il clic non l'ha ricevuto (o l'ha fatto un programma), solo se
            # non puo' essere di Jack.
            esc = u.GetAsyncKeyState(tasto) & 0x8000 and ora - _quando(_ESC) > 0.9
            if solo and si_vede_scheda < 0.5:
                esc = ferma_adesso = sul_pulsante = False   # niente scheda: Esc e' tuo, e per fermarlo c'e' lo Stop in chat
            if ferma_adesso or esc or cliccato and sul_pulsante and ora - max(_quando(_CLIC), _quando(_AZIONE)) > 0.9:
                _segna(_FERMA)
                uscita = (adesso, "fermato")
            elif carta or aperte:
                pass  # c'e' una domanda aperta: resta
            elif finito > azione_t and ora - finito > 1.2:
                # Fermato dalla chat (Stop): la cornice lo dice subito, invece di restare accesa fino a 90 secondi.
                uscita = (adesso, _cosa(_FINE) or "fatto")
            elif cosa == "remoto" and ora - azione_t > 6:  # il telefono ha smesso di guardare
                uscita = (adesso, "fatto" if fatti else "diretta")
            elif ora - max(azione_t, ultima_domanda) > SENZA_AZIONI:
                uscita = (adesso, "via")
        if uscita and carta and not carta.chiude:
            carta.chiude = adesso
        if carta and carta.finita(adesso):
            carta = None

        # I clic passano sotto la scheda finche' il mouse non lo prendi tu: quello che c'e' li' sotto Jack lo deve poter vedere e toccare.
        # Una domanda che lo ferma, invece, si tocca subito.
        passa = bool(uscita) or not mouse_tuo and (muove_jack or not carta or bool(carta.chiude) or not carta.domanda["ferma"])
        tavola.lascia_passare(passa or not carta and solo and si_vede_scheda < 0.5)
        su_scheda = sulla_scheda and not passa
        if carta:
            carta.sopra = carta.tasto_a(punto.x - x0, punto.y - y0) if su_scheda and not carta.chiude else None
            if su_scheda and not carta.chiude and adesso - ultimo_sopra > 0.15:
                ultimo_sopra = adesso
                _segna(cornice_domanda._SOPRA)
        if su_scheda and not di_jack:
            tuo_fino = max(tuo_fino, adesso + 0.5)  # stai leggendo o scegliendo: il cursore e' tuo anche se sta fermo
            sopra_da = math.inf if carta else sopra_da or adesso   # dopo una risposta l'elenco si apre solo se ci torni
        else:
            sopra_da = 0.0
        if (cliccato or stato_tasto & 1) and ora - _quando(_CLIC) < 0.6:
            clic_t, clic_dove = adesso, (punto.x, punto.y)

        # Entrata e uscita: la scheda arriva da destra e se ne va sfumando.
        entra, via = cs.morbido(t_ / 0.5), 0.0
        if uscita:
            via = max(0.0, (adesso - uscita[0] - {"fatto": 1.9, "diretta": 1.4, "fermato": 1.4}.get(uscita[1], 0.0)) / 0.4)
            if via >= 1:
                return 0
        forza = entra * (1 - via)
        aspetta_te = bool(carta and carta.domanda["ferma"] and carta.scelta is None and not carta.chiude)
        come = {"fermato": "fermo", "via": "lavora"}.get(uscita[1], "finita") if uscita else "serve" if aspetta_te else "tuo" if pausa else "lavora"

        cs.scivola(tema, TINTE[come], 0.12)
        si_vede_bordo += ((0.0 if solo else 1.0) - si_vede_bordo) * 0.12
        si_vede_scheda += ((0.0 if solo and adesso > avvisa_fino else 1.0) - si_vede_scheda) * 0.12
        c_e_bordo, c_e_scheda = si_vede_bordo > 0.02, si_vede_scheda > 0.02
        if not c_e_bordo:
            for *_, strati in bordi:
                for strato in strati:
                    strato.nascondi()
        if not c_e_scheda:
            for strato in (tavola, ombra, alone):
                strato.nascondi()
        if c_e_bordo and adesso - ultimo_bordo > 1 / 30:
            ultimo_bordo = adesso
            respiro = 0.8 + 0.2 * cs.colpo(adesso) if come == "serve" else 1.0
            da_sguardo = adesso - (uscita[0] if come == "finita" else sguardo)
            lampo = max(0.0, math.sin(min(1.0, da_sguardo / 0.9) * math.pi)) if da_sguardo > 0 else 0.0
            for sx, sy, d, strati in bordi:
                for strato, zona, striscia in zip(strati, d.zone, d.bordo(t_, tema, lampo)):
                    strato.mostra(sx + zona[0], sy + zona[1], int(255 * forza * si_vede_bordo * respiro * tema["forza"]), striscia)

        # La scheda, con la sua ombra e, quando ha bisogno di te, un alone d'ambra che bussa.
        if c_e_scheda and (entra < 1 or via or si_vede_scheda < 0.98 or adesso - ultima_scheda > (0 if scheda.si_muove(adesso, carta) else 1 / 26)):
            ultima_scheda = adesso
            detto = cs.racconta(passi, ora, (uscita[0] - avvio) if uscita else t_, dice, pausa=pausa, remoto=_remoto_ora(), uscita=uscita[1] if uscita else "",
                                davanti=davanti, fatti=list(fatti.values()), su_ferma=su_scheda and sul_pulsante and not di_jack, elenco=bool(sopra_da) and adesso - sopra_da > 0.35, chiede=aspetta_te,
                                lavora=not _solo(cosa))
            try:
                punti = scheda.dati(adesso, detto, carta)
            except Exception as exc:  # noqa: BLE001 - la cornice non si ferma per una domanda: resta la chat
                if not carta:
                    raise
                print(f"[cornice] domanda non disegnata: {exc!r}", file=sys.stderr)
                risposte.add(carta.domanda["id"])
                carta, punti = None, None
            x, alfa = x0 + round((1 - entra) * px(28)), int(255 * forza * si_vede_scheda)
            tavola.mostra(x, y0, alfa, punti)
            if (x, alfa, scheda.h) != ombra_ora:
                ombra.mostra(x - m, y0 - m, alfa, scheda.ombra(scheda.h) if ombra.h != scheda.h + 2 * m or not ombra.visibile else None)
                ombra_ora = (x, alfa, scheda.h)
            bussa = scheda.par["bussa"]
            if bussa > 0.02:
                alone.mostra(x - m, y0 - m, int(255 * forza * si_vede_scheda * bussa * (0.35 + 0.65 * cs.colpo(adesso))),
                             scheda.ombra(scheda.h, (236, 150, 24), 0.85, 0, 10) if alone.h != scheda.h + 2 * m or not alone.visibile else None)
            else:
                alone.nascondi()
        if ogni_tanto and c_e_scheda:   # torna sopra a tutto: un altro programma puo' essersi messo davanti
            u.SetWindowPos(W.HWND(tavola.hwnd), W.HWND(-1), 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)

        # Il puntatore: finche' lo muove Jack ha il contorno blu; appena lo prendi tu sfuma via, e resta il tuo.
        si_vede_mio += ((1.0 if di_jack and not uscita else 0.0) - si_vede_mio) * 0.2
        si_vedono_mani += ((0.0 if uscita or pausa else 1.0) - si_vedono_mani) * 0.2
        if si_vede_mio < 0.03:
            freccia.nascondi()
        else:
            if adesso - ultima_forma > 0.05:
                ultima_forma = adesso
                puntatore.grande = ctypes.sizeof(Puntatore)
                letto = u.GetCursorInfo(ctypes.byref(puntatore))
                contorno = contorno_di(puntatore.chi if letto and puntatore.si_vede & 1 else None)
            if contorno is None:
                freccia.nascondi()
            else:
                im, cx, cy = contorno
                dove = (punto.x - disegni.intorno - cx, punto.y - disegni.intorno - cy)
                if (im, round(si_vede_mio, 2)) != disegnato or not freccia.visibile or forza < 1:
                    disegnato = (im, round(si_vede_mio, 2))
                    tela = disegni.Image.new("RGBA", (freccia.w, freccia.h), (0, 0, 0, 0))
                    tela.paste(im, (0, 0))
                    freccia.mostra(*dove, int(255 * forza * min(1.0, si_vede_mio * 1.05)), tela)
                else:
                    u.SetWindowPos(W.HWND(freccia.hwnd), W.HWND(-1), *dove, 0, 0, 0x0001 | 0x0010)

        # Le frecce delle mani: una per zona del lavoro, scivolano dove lavora ognuna. Restano anche mentre l'utente muove
        # il suo mouse: sono di Jack, e si lavora insieme (26/12/2026).
        while len(aiutanti) < len(punti_aiutanti):
            aiutanti.append(Strato(*disegni.grande_aiutante))
            dove_aiutanti.append(None)
        for i, strato in enumerate(aiutanti):
            if i >= len(punti_aiutanti) or forza * si_vedono_mani < 0.05:
                strato.nascondi()
                dove_aiutanti[i] = None
                continue
            tx, ty, colore, etichetta = punti_aiutanti[i]
            ax, ay = dove_aiutanti[i] or (tx, ty)
            ax, ay = ax + (tx - ax) * 0.35, ay + (ty - ay) * 0.35
            dove_aiutanti[i] = (ax, ay)
            immagine = disegni.aiutante(colore, etichetta)
            strato.mostra(int(ax) - disegni.punta, int(ay) - disegni.punta, int(230 * forza * si_vedono_mani),
                          immagine if getattr(strato, "immagine", None) is not immagine else None)
            strato.immagine = immagine

        if clic_t is not None:
            q = (adesso - clic_t) / 0.45
            if q >= 1:
                clic_t = None
                onda.nascondi()
            else:
                onda.mostra(clic_dove[0] - onda.w // 2, clic_dove[1] - onda.h // 2, int(255 * forza), onde[int(q * len(onde))])
        time.sleep(max(0.0, 1 / 50 - (time.perf_counter() - adesso)))


if __name__ == "__main__":
    sys.exit(main())
