"""Il turno dello schermo: mouse, tastiera e finestra davanti sono uno solo, e le chat di Jack se li passano (22/12/2026).

Due chat che usavano lo schermo insieme si rovinavano il lavoro: una apriva WhatsApp, l'altra ci metteva davanti Chrome e la
prima scriveva li'. Adesso:
- mentre un gesto muove mouse o tastiera gli altri aspettano, anche quelli di un altro Jack acceso sullo stesso PC (quello
  nella finestra e quello collegato al sito sono due programmi diversi): c'e' un file bloccato, che il sistema libera da
  solo se il programma muore;
- la chat che ha cominciato un lavoro tiene lo schermo fino alla fine della risposta, o finche' non sta ferma TIENE secondi;
- chi aspetta sa chi c'e' e cosa sta facendo, e lo puo' dire all'utente.

Chi non dice la chat (un Jack online di prima) tiene lo schermo solo per il suo gesto.
Solo libreria standard: gira anche dentro Jack.exe.
"""
from __future__ import annotations

import json
import os
import threading
import time
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

from . import insieme
from .pc_strumenti import cartella_dati

TIENE = 60.0              # secondi senza gesti: oltre, la chat che aveva lo schermo non lo tiene piu'
FILO = threading.Lock()   # un gesto alla volta dentro questo programma
_FINITE: set[str] = set()  # chat che hanno gia' finito: il loro ultimo gesto non deve tenere lo schermo
_DI = {"chat": ""}        # di chi e' il gesto in corso in questo programma


class Occupato(Exception):
    """E' passato troppo tempo e lo schermo ce l'ha ancora un altro lavoro. «chi»: {"nome", "cosa"}."""

    def __init__(self, chi: dict):
        super().__init__(chi.get("nome") or "")
        self.chi = chi


class Fermato(Exception):
    """L'utente ha fermato la chat mentre aspettava il turno."""


# ------------------------------------------------------------------ quanto si puo' aspettare

# Il server non aspetta all'infinito: se smette lui e il PC agisce lo stesso piu' tardi, Jack ha gia' detto «non riuscito»
# di una cosa che poi succede davvero. Il server dice entro quanto si deve cominciare, e qui non si va oltre.
_ENTRO: ContextVar[float | None] = ContextVar("jack_entro", default=None)


def comincia_entro(secondi) -> None:
    try:
        _ENTRO.set(time.monotonic() + max(0.0, float(secondi)))
    except (TypeError, ValueError):
        _ENTRO.set(None)  # un Jack online di prima non lo dice


def rimane() -> float:
    """I secondi in cui si puo' ancora aspettare prima di cominciare."""
    entro = _ENTRO.get()
    return float("inf") if entro is None else max(0.0, entro - time.monotonic())


# ------------------------------------------------------------------ un file che tiene un programma solo

class Lucchetto:
    """Un file bloccato: lo tiene un programma solo, e se il programma muore il sistema lo libera."""

    def __init__(self, file: Path | None = None):
        self._file, self._aperto = file, None

    def prendi(self) -> bool:
        """True = adesso e' nostro. Se il file non si puo' nemmeno aprire (disco pieno, permessi) non si blocca Jack:
        resta il turno dentro questo programma."""
        file = self._file or _cartella() / "schermo.turno"
        try:
            file.parent.mkdir(parents=True, exist_ok=True)
            aperto = open(file, "a+b")  # noqa: SIM115 - resta aperto finche' lo teniamo
        except OSError:
            return True
        try:
            if os.name == "nt":
                import msvcrt
                aperto.seek(0)
                msvcrt.locking(aperto.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(aperto, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            aperto.close()
            return False
        self._aperto = aperto
        return True

    def lascia(self) -> None:
        aperto, self._aperto = self._aperto, None
        if aperto is None:
            return
        try:
            if os.name == "nt":
                import msvcrt
                aperto.seek(0)
                msvcrt.locking(aperto.fileno(), msvcrt.LK_UNLCK, 1)
        except OSError:
            pass  # chiudendo il file si libera comunque
        finally:
            aperto.close()


_LUCCHETTO = Lucchetto()


# ------------------------------------------------------------------ chi ha lo schermo

def _cartella() -> Path:
    return cartella_dati()


def _vuoto() -> dict:
    return {"chat": "", "nome": "", "cosa": "", "fino": 0.0, "adesso": False, "n": 0, "ultimo": ["", ""], "mio": 0,
            "posto": None}


def leggi() -> dict:
    """Chi ha lo schermo («chat», «nome», «cosa», «fino», «adesso» = un gesto e' in corso), quanti gesti ci sono stati in
    tutto («n», di tutte le chat e di tutti i Jack di questo PC), di chi era l'ultimo («ultimo»: chat e nome) e l'ultimo
    tocco di Jack («mio», «posto»: vedi mano.py)."""
    for _ in range(4):
        try:
            d = json.loads((_cartella() / "schermo.json").read_text(encoding="utf-8"))
            return {**_vuoto(), **d} if isinstance(d, dict) else _vuoto()
        except FileNotFoundError:
            return _vuoto()
        except (OSError, ValueError):  # un altro Jack lo sta riscrivendo proprio adesso
            time.sleep(0.02)
    return _vuoto()


def _scrivi(d: dict) -> None:
    file = _cartella() / "schermo.json"
    nuovo = file.with_name(f"schermo.{os.getpid()}.tmp")
    try:
        nuovo.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        for _ in range(10):
            try:
                os.replace(nuovo, file)
                return
            except OSError:  # lo stanno leggendo
                time.sleep(0.02)
    except OSError:
        pass


def _tiene(stato: dict) -> bool:
    return bool(stato["chat"]) and stato["fino"] > time.time()


def _insieme(fine: float, fermato) -> bool:
    """Prende il filo di questo programma e il file di tutto il PC. False = non entro «fine»."""
    while True:
        if fermato():
            raise Fermato()
        if FILO.acquire(timeout=0.1):
            if _LUCCHETTO.prendi():
                return True
            FILO.release()
        if time.monotonic() >= fine:
            return False
        time.sleep(0.05)


def _libera() -> None:
    _DI["chat"] = ""
    _LUCCHETTO.lascia()
    FILO.release()


def prendi(cosa: str, attesa: float, fermato=lambda: False) -> dict:
    """Aspetta il turno per la chat di adesso e lo prende (poi va sempre lasciato con lascia()). Ritorna com'era lo
    schermo prima (leggi). Occupato = dopo «attesa» secondi ce l'ha ancora un'altra chat."""
    chi = insieme.ADESSO.get()
    chat = chi.chat if chi else ""
    fine = time.monotonic() + max(0.0, min(attesa, rimane()))
    while True:
        if not _insieme(fine, fermato):
            stato = leggi()
            raise Occupato({"nome": stato["nome"], "cosa": stato["cosa"]})
        stato = leggi()
        # Il gesto di un programma morto a meta': il file bloccato ce l'abbiamo noi, quindi non e' in corso niente.
        if stato["chat"] in ("", chat) or stato["adesso"] or not _tiene(stato):
            break
        _libera()
        if time.monotonic() >= fine:
            raise Occupato({"nome": stato["nome"], "cosa": stato["cosa"]})
        time.sleep(0.15)
    _DI["chat"] = chat
    _scrivi({**stato, "chat": chat, "nome": chi.nome if chi else "", "cosa": " ".join(cosa.split())[:120], "adesso": True,
             "fino": time.time() + TIENE})
    return stato


def lascia(mio: int = 0, posto=None, agito: bool = True) -> int:
    """Il gesto e' finito. La chat tiene ancora lo schermo (per i suoi prossimi gesti), se non ha gia' finito la risposta.
    «agito» = False se ha solo guardato. Ritorna quanti gesti ci sono stati in tutto."""
    chat = _DI["chat"]
    try:
        stato = leggi()
        resta = bool(chat) and chat not in _FINITE
        stato.update(adesso=False, n=stato["n"] + bool(agito), fino=time.time() + TIENE if resta else 0.0)
        if agito:
            stato["ultimo"] = [chat, stato["nome"]]
        if not resta:
            stato.update(chat="", nome="", cosa="")
        if mio:
            stato.update(mio=mio, posto=list(posto) if posto else None)
        _scrivi(stato)
        return stato["n"]
    finally:
        _libera()


@contextmanager
def fermi_tutti(attesa: float, fermato=lambda: False):
    """Un momento in cui nessuna chat muove mouse e tastiera (si apre una finestra: comparirebbe sotto il clic di un'altra).
    Non cambia chi ha lo schermo. Occupato = c'e' un gesto lungo in corso (un disegno)."""
    if not _insieme(time.monotonic() + max(0.0, min(attesa, rimane())), fermato):
        stato = leggi()
        raise Occupato({"nome": stato["nome"], "cosa": stato["cosa"]})
    try:
        yield
    finally:
        _libera()


def comparsa() -> None:
    """Dentro fermi_tutti: e' comparsa una finestra sullo schermo. Chi ci sta lavorando, prima del prossimo gesto, controlla
    che la sua sia ancora in vista (posto.py)."""
    chi, stato = insieme.ADESSO.get(), leggi()
    _scrivi({**stato, "n": stato["n"] + 1, "ultimo": [chi.chat if chi else "", chi.nome if chi else ""]})


def ricomincia() -> None:
    """Una richiesta nuova della chat di adesso."""
    _FINITE.discard(insieme.chat_adesso())


def finito() -> None:
    """La risposta della chat di adesso e' finita, o l'utente l'ha fermata: lo schermo passa a chi aspetta."""
    chat = insieme.chat_adesso()
    if not chat:
        return
    if len(_FINITE) > 500:
        _FINITE.clear()
    _FINITE.add(chat)
    presta()


def presta() -> None:
    """Lo schermo passa a chi aspetta: la chat di adesso ha finito, oppure aspetta qualcosa (un'installazione, una pagina lenta) senza
    toccare niente, e al prossimo gesto se lo riprende col suo turno."""
    chat = insieme.chat_adesso()
    if not chat or _DI["chat"] == chat or leggi()["chat"] != chat:
        return  # sta ancora facendo il suo ultimo gesto (lo lascia lui), oppure lo schermo non e' suo
    try:
        with fermi_tutti(1.0):
            stato = leggi()
            if stato["chat"] == chat:
                _scrivi({**stato, "chat": "", "nome": "", "cosa": "", "fino": 0.0, "adesso": False})
    except Occupato:
        pass  # scade da solo


def in_corso() -> bool:
    """Jack sta muovendo mouse o tastiera proprio adesso, per una chat qualunque di questo PC?"""
    if FILO.locked():
        return True
    prova = Lucchetto()
    if not prova.prendi():
        return True
    prova.lascia()
    return False


def un_altro() -> dict | None:
    """L'altra chat che adesso ha lo schermo: {"nome", "cosa"}. None = nessuna, o solo quella che lo chiede."""
    stato = leggi()
    if not stato["chat"] or stato["chat"] == insieme.chat_adesso():
        return None
    if in_corso() if stato["adesso"] else _tiene(stato):
        return {"nome": stato["nome"], "cosa": stato["cosa"]}
    return None
