"""Il browser nel pannello di Jack Code (25/12/2026), visto dalla parte che lavora sul PC.

La finestra di Jack (desktop/schede_browser.py) ha dentro un browser vero, con le sue schede. Qui c'e' il filo con cui le mani
di Jack (pc_browser.py) chiedono a quella finestra una scheda nuova per la loro chat, e dove trovano il suo indirizzo di controllo.

Il filo e' una «pipe» di Windows (altrove un socket locale) con una parola d'ordine scelta a ogni avvio e scritta nella cartella
dei dati di Jack, che legge solo l'utente di questo PC. La finestra e chi lavora in sottofondo sono due programmi diversi. Le finestre
di Jack possono essere piu' d'una (ogni «Apri Jack» ne apre una): ognuna ha il suo filo, e si chiede a tutte.
"""
from __future__ import annotations

import contextlib
import json
import os
import queue
import secrets
import threading
import time
from pathlib import Path

from .pc_strumenti import cartella_dati

ATTESA = 12  # secondi per avere una scheda: la prima volta il motore si deve accendere


def cartella() -> Path:
    return cartella_dati() / "pannello"


def _canale(pid: int | None = None) -> Path:
    """Dove sta scritto il filo di una finestra. Senza pid l'ultimo di tutte: lo legge chi lavora in sottofondo con una versione di prima."""
    return cartella() / (f"canale-{pid}.json" if pid else "canale.json")


def _canali() -> list[Path]:
    """I fili delle finestre aperte. L'ultimo di tutte conta solo se e' di una finestra di prima, che ha solo quello."""
    suoi = list(cartella().glob("canale-*.json"))
    try:
        ultimo = _canale(json.loads(_canale().read_text(encoding="utf-8")).get("pid"))
    except (OSError, ValueError, AttributeError):
        return suoi
    return suoi if ultimo in suoi else [*suoi, _canale()]


def indirizzo_motore() -> str:
    """L'indirizzo di controllo del browser del pannello ("" = non e' acceso)."""
    try:
        righe = (cartella() / "EBWebView" / "DevToolsActivePort").read_text(encoding="utf-8").split()
        return f"ws://127.0.0.1:{int(righe[0])}{righe[1]}" if len(righe) >= 2 else ""
    except (OSError, ValueError):
        return ""


# ------------------------------------------------------------------ chi chiede (le mani di Jack)

def _una(canale: Path, cosa: dict, attesa: float) -> dict | None:
    from multiprocessing.connection import Client
    try:
        d = json.loads(canale.read_text(encoding="utf-8"))
        with Client(str(d["dove"]), authkey=bytes.fromhex(d["chiave"])) as filo:
            filo.send_bytes(json.dumps(cosa).encode("utf-8"))
            r = json.loads(filo.recv_bytes(1_000_000)) if filo.poll(attesa) else None
        return r if isinstance(r, dict) else None
    except (FileNotFoundError, ConnectionRefusedError):  # la finestra si e' chiusa di colpo, e il suo file era rimasto li'
        with contextlib.suppress(OSError):
            canale.unlink()
    except Exception:  # noqa: BLE001 - si sta chiudendo adesso
        pass
    return None


def _tutte(canali: list[Path], cosa: dict, attesa: float):
    """(filo, risposta) di ogni finestra, man mano che arrivano. Ognuna in un filo a parte: aprire una pipe occupata non ha un tempo massimo suo."""
    arrivate: queue.SimpleQueue = queue.SimpleQueue()
    for c in canali:
        threading.Thread(target=lambda c=c: arrivate.put((c, _una(c, cosa, attesa))), daemon=True).start()
    scade = time.monotonic() + attesa + min(attesa, 2)
    for _ in canali:
        try:
            yield arrivate.get(timeout=max(0.0, scade - time.monotonic()))
        except queue.Empty:
            return


def chiedi(cosa: dict, attesa: float = ATTESA) -> dict | None:
    """Chiede una cosa alle finestre di Jack: vale la risposta di quella che ha la scheda, o la sessione. None = non ce n'e', o non rispondono."""
    canali, detta = _canali(), None
    if len(canali) > 1 and cosa.get("fai") in ("nuova", "davanti"):   # una finestra sola: quella dove la sessione si vede adesso. Se si vede in due
        # («Apri Jack» torna nell'ultima) una scheda nasce in quella che l'utente sta usando, e «questa pagina» sta in quella che ne ha una
        ordine = ("aperta", "in_uso", "pagina") if cosa["fai"] == "nuova" else ("aperta", "pagina", "in_uso")
        si = [(c, r) for c, r in _tutte(canali, {"fai": "ospita", "chat": cosa.get("chat"), **_da_dove()}, 2) if r and r.get("si")]
        canali = [c for c, r in sorted(si, key=lambda x: [not x[1].get(k, k == "aperta") for k in ordine] + [x[0].name])][:1]
    for _, r in _tutte(canali, cosa, attesa):
        if r and any(r.values()):
            return r
        detta = detta if r is None else r
    return detta


def _da_dove() -> dict:
    """Quello che la finestra di Jack deve sapere di dov'e' l'utente. Se chiede dal telefono, o segue lo schermo da li', non e' davanti al PC. Se no vale da
    quanto nessuno tocca mouse e tastiera: puo' chiedere da un altro computer, e un Jack online di prima non dice nemmeno se e' al telefono."""
    from . import cornice, insieme, mano
    chi = insieme.ADESSO.get()
    return {"fermo": 1e6, "telefono": True} if chi and chi.telefono or cornice._remoto_ora() else {"fermo": mano._fermo_da()}


def ospita(chat: str) -> bool:
    """La finestra di Jack puo' far vedere il browser di quella sessione? Se e' quella aperta, o se l'utente c'e' gia' stato e adesso guarda altro.
    Dal telefono si guarda lo schermo: solo se li' si vede davvero."""
    if not chat or not _canali():
        return False
    return bool((chiedi({"fai": "ospita", "chat": chat, **_da_dove()}, 2) or {}).get("si"))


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


def chiudi_scheda(bersaglio: str, poi: str = "", se_altre: bool = False) -> bool:
    """«poi»: la scheda che viene davanti, se davanti c'era questa (se no una vicina). «se_altre»: l'unica scheda di quella sessione non si chiude."""
    return bool((chiedi({"fai": "chiudi", "bersaglio": bersaglio, **({"poi": poi} if poi else {}), **({"se_altre": True} if se_altre else {})}, 5) or {}).get("ok"))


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
    for canale in (_canale(os.getpid()), _canale()):
        provvisorio = canale.with_suffix(".nuovo")
        provvisorio.write_text(json.dumps({"dove": ascolto.address, "chiave": chiave.hex(), "pid": os.getpid()}), encoding="utf-8")
        os.replace(provvisorio, canale)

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
    """La finestra si chiude: chi lavora sul PC torna al browser a parte, o a un'altra finestra di Jack."""
    with contextlib.suppress(OSError):
        _canale(os.getpid()).unlink()
    try:
        if json.loads(_canale().read_text(encoding="utf-8")).get("pid") == os.getpid():
            _canale().unlink()
    except (OSError, ValueError, AttributeError):
        pass
