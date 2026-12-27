"""Il browser nel pannello di Jack Code (25/12/2026), visto dalla parte che lavora sul PC.

La finestra di Jack (desktop/schede_browser.py) ha dentro un browser vero, con le sue schede. Qui c'e' il filo con cui le mani
di Jack (pc_browser.py) chiedono a quella finestra una scheda nuova per la loro chat, e dove trovano il suo indirizzo di controllo.

Il filo e' una «pipe» di Windows (altrove un socket locale) con una parola d'ordine scelta a ogni avvio e scritta nella cartella
dei dati di Jack, che legge solo l'utente di questo PC. La finestra e chi lavora in sottofondo sono due programmi diversi.
"""
from __future__ import annotations

import json
import os
import secrets
import threading
from pathlib import Path

from .pc_strumenti import cartella_dati

ATTESA = 12  # secondi per avere una scheda: la prima volta il motore si deve accendere


def cartella() -> Path:
    return cartella_dati() / "pannello"


def _canale() -> Path:
    return cartella() / "canale.json"


def indirizzo_motore() -> str:
    """L'indirizzo di controllo del browser del pannello ("" = non e' acceso)."""
    try:
        righe = (cartella() / "EBWebView" / "DevToolsActivePort").read_text(encoding="utf-8").split()
        return f"ws://127.0.0.1:{int(righe[0])}{righe[1]}" if len(righe) >= 2 else ""
    except (OSError, ValueError):
        return ""


# ------------------------------------------------------------------ chi chiede (le mani di Jack)

def chiedi(cosa: dict, attesa: float = ATTESA) -> dict | None:
    """Chiede una cosa alla finestra di Jack. None = la finestra non c'e', o non risponde."""
    from multiprocessing.connection import Client
    try:
        d = json.loads(_canale().read_text(encoding="utf-8"))
        dove, chiave = str(d["dove"]), bytes.fromhex(d["chiave"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    esito: dict = {}

    def vai() -> None:
        try:
            with Client(dove, authkey=chiave) as filo:
                filo.send_bytes(json.dumps(cosa).encode("utf-8"))
                if filo.poll(attesa):
                    esito["r"] = json.loads(filo.recv_bytes(1_000_000))
        except Exception:  # noqa: BLE001 - finestra chiusa: il file era rimasto li'
            pass
    filo = threading.Thread(target=vai, daemon=True)  # aprire una pipe occupata non ha un tempo massimo suo
    filo.start()
    filo.join(attesa + min(attesa, 2))
    r = esito.get("r")
    return r if isinstance(r, dict) else None


def ospita(chat: str) -> bool:
    """La finestra di Jack puo' far vedere il browser di quella sessione? Se e' quella aperta, o se l'utente c'e' gia' stato e adesso guarda altro:
    ma solo se e' davanti al PC (da quanto non lo tocca lo dice mano.py). Dal telefono no, li' si guarda lo schermo."""
    if not chat or not _canale().exists():
        return False
    from . import mano
    return bool((chiedi({"fai": "ospita", "chat": chat, "fermo": mano._fermo_da()}, 2) or {}).get("si"))


def scheda_nuova(chat: str) -> str:
    """Una scheda per quella chat: ritorna il suo bersaglio per il motore, "" se non si e' potuto."""
    return str((chiedi({"fai": "nuova", "chat": chat}) or {}).get("bersaglio") or "")


def scheda_davanti(chat: str) -> str:
    """La scheda che l'utente ha davanti in quella sessione ("" = nessuna)."""
    return str((chiedi({"fai": "davanti", "chat": chat}, 5) or {}).get("bersaglio") or "")


def posto(bersaglio: str) -> dict | None:
    """Dove sta la scheda sullo schermo ({"x", "y", "dpr"} in pixel veri); None = non si vede. E la tiene sveglia: Jack la usa."""
    r = chiedi({"fai": "lavora", "bersaglio": bersaglio}, 3) or {}
    return r if r.get("dpr") else None


def dove(bersaglio: str) -> dict | None:
    """Dove si vede adesso la scheda ({"x", "y", "w", "h", "dpr"} in pixel veri); None = non e' quella davanti, o la copre un'altra finestra.
    Solo una domanda, da fare anche ogni secondo: non la tiene sveglia, e se la finestra non risponde subito si va avanti."""
    r = chiedi({"fai": "dove", "bersaglio": bersaglio}, 0.5) or {}
    return r if r.get("dpr") else None


def mostra(bersaglio: str, guida: bool = False) -> bool:
    """Porta quella scheda davanti nella sua sessione, e apre il pannello se la sessione e' quella che l'utente ha davanti. «guida»: l'utente ci
    segue una guida, e fino a fine_guida niente gli passa davanti da solo (altre mani di Jack, finestre dei siti)."""
    return bool((chiedi({"fai": "mostra", "bersaglio": bersaglio, "guida": guida}, 5) or {}).get("ok"))


def fine_guida(chat: str) -> None:
    chiedi({"fai": "fine_guida", "chat": chat}, 2)


def scrive_l_utente(bersaglio: str) -> bool:
    """L'utente sta usando proprio quella pagina: la finestra di Jack in primo piano, la scheda davanti e la tastiera dentro di lei (non nella
    chat). Se la finestra non risponde subito: no, Jack non si ferma per niente."""
    return bool((chiedi({"fai": "scrive", "bersaglio": bersaglio}, 0.5) or {}).get("si"))


def figlia(bersaglio: str, dal: float = 0.0) -> str:
    """La scheda aperta da quella pagina (un link «in una scheda nuova»), se ce n'e' una. «dal»: time.time() di quando e' cominciato il gesto;
    una nata prima l'aveva aperta l'utente, e resta sua."""
    return str((chiedi({"fai": "figlia", "bersaglio": bersaglio, "dal": dal}) or {}).get("bersaglio") or "")


def chiudi_scheda(bersaglio: str) -> bool:
    return bool((chiedi({"fai": "chiudi", "bersaglio": bersaglio}, 5) or {}).get("ok"))


# ------------------------------------------------------------------ chi risponde (la finestra di Jack)

def ascolta(rispondi) -> None:
    """Apre il filo e risponde a chi chiede, uno alla volta per filo. «rispondi»: dict -> dict."""
    from multiprocessing.connection import Listener
    chiave = secrets.token_bytes(32)
    cartella().mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        ascolto = Listener(rf"\\.\pipe\jack-pannello-{secrets.token_hex(12)}", "AF_PIPE", authkey=chiave)
    else:
        ascolto = Listener(str(cartella() / f"filo-{secrets.token_hex(6)}"), "AF_UNIX", authkey=chiave)
    provvisorio = _canale().with_suffix(".nuovo")
    provvisorio.write_text(json.dumps({"dove": ascolto.address, "chiave": chiave.hex(), "pid": os.getpid()}), encoding="utf-8")
    os.replace(provvisorio, _canale())

    def servi(filo) -> None:
        try:
            with filo:
                if filo.poll(5):
                    cosa = json.loads(filo.recv_bytes(100_000))
                    filo.send_bytes(json.dumps(rispondi(cosa) if isinstance(cosa, dict) else {}).encode("utf-8"))
        except Exception:  # noqa: BLE001 - chi chiedeva se n'e' andato
            pass

    def giro() -> None:
        sbagli = 0
        while sbagli < 50:
            try:
                filo = ascolto.accept()
            except Exception:  # noqa: BLE001 - parola d'ordine sbagliata o filo caduto: avanti il prossimo
                sbagli += 1
                continue
            sbagli = 0
            threading.Thread(target=servi, args=(filo,), daemon=True).start()
    threading.Thread(target=giro, daemon=True, name="jack-pannello").start()


def smetti() -> None:
    """La finestra si chiude: chi lavora sul PC torna al browser a parte."""
    try:
        if json.loads(_canale().read_text(encoding="utf-8")).get("pid") == os.getpid():
            _canale().unlink()
    except (OSError, ValueError, AttributeError):
        pass
