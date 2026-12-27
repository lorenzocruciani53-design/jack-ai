"""Le attivita' in sottofondo di Jack Code e il suo terminale (25/12/2026), sul PC: programmi che restano accesi (un sito in prova,
un server, un controllo che gira) e comandi di cui si leggono le scritte mentre escono.

Un'attivita' e' un programma avviato da Jack o dall'utente in una cartella, per una chat. Si legge un pezzo alla volta («da qui in
poi»), le si scrive (un programma che fa domande), si ferma con tutto quello che ha avviato. Finita, resta in elenco col suo esito.
Le scritte stanno in memoria, le ultime MAX_TESTO: chi legge in ritardo sa che l'inizio non c'e' piu'.

Il permesso lo decide chi chiede (permessi_code, come per esegui_comando); qui valgono gli stessi divieti di pc_strumenti.comando.
Solo libreria standard: finisce anche dentro Jack.exe.
"""
from __future__ import annotations

import atexit
import hashlib
import itertools
import os
import re
import subprocess
import threading
import time
from pathlib import Path

from . import insieme, pc_git, pc_strumenti
from .pc_strumenti import ErrorePC

MAX_TESTO = 200_000      # caratteri tenuti per attivita'
MAX_PEZZO = 24_000       # e mandati in una volta
MAX_ACCESE = 12          # per tutto il PC
MAX_FINITE = 12          # ricordate per chat
ATTESA = 8.0             # secondi al massimo ad aspettare scritte nuove
RACCOLTA = 0.12          # appena ne arriva una si aspetta questo: molte righe insieme fanno una risposta sola

# Colori e spostamenti del cursore: il pannello mostra testo semplice.
_SEGNI = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)|[@-Z\\-_])")
_INDIRIZZO = re.compile(r"https?://(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1?\])(?::\d+)?[^\s\"'<>)\]]*", re.I)

# Un programma acceso che da' errore: Jack se ne accorge anche se non finisce (veglia.py, 26/12/2026). Si guardano righe intere, dall'inizio:
# «error» in mezzo a una frase o a un indirizzo non e' un guasto.
_ORA_DAVANTI = r"^[\d\[\]():.,TZ/+|\s-]{0,40}"
_NOME_ERRORE = re.compile(_ORA_DAVANTI + r"(?:Uncaught |Unhandled )?[A-Za-z_][\w.$]{0,60}(?:Error|Exception)\b(?: \[\w+\])?:")
_GUASTO = re.compile(_ORA_DAVANTI + r"(?:(?i:Traceback \(most recent|error(?:\[\w+\])?: (?!0\b)|fatal(?: error)?: |panic: |uncaught |unhandled |failed to compile|module not found|build failed|internal server error)|"
                     r"\[?(?:ERROR|CRITICAL|FATAL|SEVERE)\b|[✘✖⨯] )|\" 5\d\d\b|\bEADDRINUSE\b")
_NIENTE_GUASTI = re.compile(r"(?i)\b(?:0|no) (?:errors?|failures?)\b")
_DI_NUOVO_BENE = re.compile(r"(?i)\bcompiled\b(?! with \d+ error)|\bready in\b|startup complete|\bfound 0 errors|\bhmr update\b|\bpage reload\b|\blistening (?:on|at)\b|\brunning (?:on|at) http|\bbuilt in\b|development server at")

_TUTTE: dict[int, "Attivita"] = {}
_NUMERI = itertools.count(1)
_LOCK = threading.Lock()


class Attivita:
    def __init__(self, radice: Path, comando: str, chat: str, di: str, segno: str = "") -> None:
        self.n, self.radice, self.comando, self.chat, self.di = next(_NUMERI), radice, comando, chat, di   # di: "jack" o "utente"
        self.inizio, self.fine, self.codice, self.fermata = time.time(), 0.0, None, False
        self.testo, self.tolti = "", 0          # «tolti»: caratteri dell'inizio gia' buttati
        self.indirizzo = ""                     # http://localhost:3000, se lo dice: il browser del pannello ci va da solo
        self.guasti, self.rotto, self.guasto_t, self.guasto_riga, self.meta_riga = 0, False, 0.0, "", ""
        self.novita = threading.Condition()
        ambiente = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1", "NO_COLOR": "1", "BROWSER": "none",
                    **pc_git.ambiente(comando, radice)}
        opzioni: dict = {}
        if os.name == "nt":
            opzioni["creationflags"] = (getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x200)
                                        | pc_strumenti._PARTE_FERMO)
        else:
            opzioni["start_new_session"] = True
        try:
            self.p = subprocess.Popen(comando, shell=True, cwd=str(radice), env=ambiente, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                      stderr=subprocess.STDOUT, bufsize=0, **opzioni)
        except OSError as exc:
            raise ErrorePC(f"Il comando non parte: {exc}") from None
        # Nel suo gruppo, come pc_strumenti.comando: fermandola si chiude anche quello che ha avviato.
        pc_strumenti._PROCESSI[self.p] = (pc_strumenti._in_gruppo(self.p) if os.name == "nt" else 0, segno or f"attivita-{self.n}")
        threading.Thread(target=self._leggi, daemon=True, name=f"jack-attivita-{self.n}").start()

    def _leggi(self) -> None:
        # Un programma vecchio di Windows scrive nella pagina di codici del PC, non in utf-8: le sue lettere si leggono lo stesso, e un carattere sbagliato non ferma niente.
        a_testo = pc_strumenti.ManMano()
        try:
            while pezzo := self.p.stdout.read(65536):
                self._aggiungi(a_testo.decode(pezzo))
        except (OSError, ValueError):
            pass
        self._aggiungi(a_testo.decode(b"", True))
        codice = self.p.wait()
        if gruppo := pc_strumenti._PROCESSI.pop(self.p, (0, ""))[0]:
            import ctypes
            ctypes.WinDLL("kernel32").CloseHandle(ctypes.c_void_p(gruppo))
        with self.novita:
            self.codice, self.fine = codice, time.time()
            self.novita.notify_all()

    def _aggiungi(self, pezzo: str) -> None:
        pezzo = _SEGNI.sub("", pezzo).replace("\r\n", "\n")
        if not pezzo:
            return
        with self.novita:
            self.testo += pezzo
            if (troppi := len(self.testo) - MAX_TESTO) > 0:
                self.testo, self.tolti = self.testo[troppi:], self.tolti + troppi
            if not self.indirizzo and (m := _INDIRIZZO.search(self.testo[-4000:])):
                self.indirizzo = re.sub(r"0\.0\.0\.0|\[::1?\]", "localhost", m[0]).rstrip(".,;")
            self._come_va(pezzo)
            self.novita.notify_all()

    def _come_va(self, pezzo: str) -> None:
        """Righe d'errore e segni che va di nuovo bene. Gli errori usciti insieme sono un guasto solo."""
        *righe, resto = (self.meta_riga + pezzo).split("\n")
        self.meta_riga = resto[-500:]
        for riga in righe[-400:]:
            riga = riga[:500]
            if _DI_NUOVO_BENE.search(riga):
                self.rotto = False
            elif (preciso := _NOME_ERRORE.match(riga)) or _GUASTO.search(riga) and not _NIENTE_GUASTI.search(riga):
                adesso = time.time()
                nuovo = not self.rotto or adesso - self.guasto_t > 2
                if nuovo:
                    self.guasti += 1
                if nuovo or preciso or not _NOME_ERRORE.match(self.guasto_riga):   # «ValueError: ...» dice piu' di «Traceback»
                    self.guasto_riga = riga
                self.rotto, self.guasto_t = True, adesso

    def _guasto(self) -> dict:
        if not (self.rotto and self.accesa):
            return {}
        segno = hashlib.sha1(re.sub(r"\d+", "", self.guasto_riga).encode()).hexdigest()[:10]
        return {"guasto": self.guasti, "guasto_da": round(time.time() - self.guasto_t), "guasto_segno": segno}

    @property
    def accesa(self) -> bool:
        return self.codice is None

    def leggi(self, da: int, attesa: float) -> dict:
        fine = time.monotonic() + max(0.0, min(attesa, ATTESA))
        with self.novita:
            while self.tolti + len(self.testo) <= da and self.accesa and (resta := fine - time.monotonic()) > 0:
                self.novita.wait(resta)
        if attesa and self.accesa:
            time.sleep(RACCOLTA)
        with self.novita:
            tutto = self.tolti + len(self.testo)
            da = max(self.tolti, min(max(0, da), tutto))
            if tutto - da > MAX_PEZZO:   # restati indietro: contano le ultime righe
                da = tutto - MAX_PEZZO
            return {**self.scheda(), "testo": self.testo[da - self.tolti:], "da": da, "a": tutto}

    def scheda(self) -> dict:
        ultima = next((r.strip() for r in reversed(self.testo[-2000:].splitlines()) if r.strip()), "")
        return {"n": self.n, "comando": self.comando[:300], "di": self.di, "accesa": self.accesa, "codice": self.codice, "fermata": self.fermata,
                "secondi": round((self.fine or time.time()) - self.inizio), "ultima": ultima[:200], "indirizzo": self.indirizzo, **self._guasto()}

    def da_sola(self) -> None:
        """Partita: da adesso «Stop» in chat non la tocca piu', si ferma dal pannello."""
        if (suo := pc_strumenti._PROCESSI.get(self.p)) and suo[1] in pc_strumenti._FERMATI:   # «Stop» arrivato proprio adesso
            self.ferma()
        elif suo:
            pc_strumenti._PROCESSI[self.p] = (suo[0], f"attivita-{self.n}")

    def scrivi(self, testo: str) -> None:
        pc_strumenti._mai_sul_pc(testo, self.radice)   # dentro un terminale acceso una riga e' un comando
        if not self.accesa:
            raise ErrorePC("Quel programma è già finito.")
        try:
            self.p.stdin.write((testo[:4000] + "\n").encode("utf-8"))
        except (OSError, ValueError):
            raise ErrorePC("Quel programma non ascolta quello che gli si scrive.") from None

    def ferma(self) -> None:
        if self.accesa:
            self.fermata = True
            pc_strumenti._uccidi_albero(self.p)


def _di(chat: str) -> list[Attivita]:
    return [x for x in list(_TUTTE.values()) if x.chat == chat]


def _quale(a: dict, chat: str) -> Attivita:
    x = _TUTTE.get(int(a.get("numero") or 0))
    if not x or x.chat != chat:
        raise ErrorePC("Quell'attività non c'è più.")
    return x


def avvia(radice: Path, comando: str, chat: str, di: str = "jack", git_ok: bool = False, segno: str = "") -> Attivita:
    comando = (comando or "").strip()
    if not comando:
        raise ErrorePC("Comando vuoto.")
    pc_strumenti._mai_sul_pc(comando, radice)
    if not git_ok:
        pc_strumenti._programmi_di_git(radice, comando)
    with _LOCK:
        if sum(x.accesa for x in _TUTTE.values()) >= MAX_ACCESE:
            raise ErrorePC(f"Su questo PC ci sono già {MAX_ACCESE} programmi accesi in sottofondo: fermane qualcuno.")
        x = Attivita(radice, comando, chat, di, segno)
        _TUTTE[x.n] = x
        for vecchia in [y for y in _di(chat) if not y.accesa][:-MAX_FINITE]:
            _TUTTE.pop(vecchia.n, None)
    return x


def esegui(azione: str, a: dict, radice: Path) -> dict:
    """Azioni «attivita_*» (vedi pc_strumenti.esegui)."""
    chat = insieme.chat_adesso() or str(a.get("chat") or "")
    if not chat:
        raise ErrorePC(str("Manca la chat."))
    nome = azione.removeprefix("attivita_")
    if nome == "avvia":
        x = avvia(radice, str(a.get("comando") or ""), chat, "utente" if a.get("di") == "utente" else "jack", bool(a.get("git_ok")), str(a.get("segno") or ""))
        # Chi ha chiesto vede subito com'e' partito: un server dice il suo indirizzo, uno script sbagliato il suo errore.
        fine = time.monotonic() + max(0.0, min(float(a.get("attesa") or 0), 20))
        while time.monotonic() < fine and x.accesa and not x.indirizzo:
            time.sleep(0.1)
        x.da_sola()
        return {"ok": True, **x.leggi(0, 0)}
    if nome == "elenco":
        return {"ok": True, "attivita": [x.scheda() for x in _di(chat)]}
    x = _quale(a, chat)
    if nome == "leggi":
        return {"ok": True, **x.leggi(int(a.get("da") or 0), float(a.get("attesa") or 0))}
    if a.get("di") == "jack" and x.di == "utente" and nome in ("scrivi", "ferma"):
        raise ErrorePC(str("Quel programma l'ha acceso l'utente nel suo Terminale: non è tuo. Se serve, chiedigli di farlo lui."))
    if nome == "scrivi":
        x.scrivi(str(a.get("testo") or ""))
        return {"ok": True}
    if nome == "ferma":
        x.ferma()
        return {"ok": True, **x.scheda()}
    return {"ok": False, "errore": "Azione sconosciuta: aggiorna Jack su questo PC."}


def accese() -> int:
    return sum(x.accesa for x in list(_TUTTE.values()))


def ferma_in(cartella: Path) -> None:
    """Quello che gira in questa cartella: sta per sparire (copia_pc.py)."""
    for x in list(_TUTTE.values()):
        if x.radice == cartella and x.accesa:
            x.ferma()


def ferma_tutte() -> None:
    """Jack si chiude, o il PC si scollega: niente programmi orfani."""
    for x in list(_TUTTE.values()):
        x.ferma()


atexit.register(ferma_tutte)
