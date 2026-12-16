"""Jack Code: il PC si collega a Jack online e fa quello che Jack gli chiede.

Gira sul PC dell'utente, in Jack.exe (desktop/jack_windows.py) o nell'app di Jack sul PC
(il server locale lo avvia da solo se il PC e' stato collegato). Si collega a <server>/ws/pc col
codice di collegamento dell'account, resta in ascolto e si ricollega da solo se cade la rete o
il server si riavvia. Le operazioni vere stanno in app/pc_strumenti.py, che decide da se' cosa
e' permesso (cartella della sessione, file con chiavi, copie di sicurezza).

Il collegamento parte da solo: aprendo Jack.exe con un account che ha Jack Code, il PC si collega a
quell'account (si puo' anche scollegare). Resta salvato in collegamento.json, nella cartella dei
dati di Jack su questo PC; in Jack.exe lo tiene acceso un processo in sottofondo (Jack.exe --sfondo,
che parte con Windows), cosi' Jack ci lavora anche con la finestra chiusa.
Su un PC si collega una sola app di Jack alla volta (porta locale PORTA_TURNO): se ce ne sono due
(Jack.exe e l'app per sviluppatori) la seconda aspetta il suo turno invece di litigare.
Solo libreria standard + websockets: finisce anche dentro Jack.exe.
"""
from __future__ import annotations

import asyncio
import json
import os
import platform
import socket
import threading
import time
import uuid

from . import pc_strumenti

STATO = {"stato": "spento", "messaggio": "", "nome": "", "server": ""}
PORTA_TURNO = 8796
_turno: dict = {"s": None}


def prendi_turno() -> bool:
    """Questa app e' quella che collega il PC? (Una sola per computer.)"""
    if _turno["s"] is not None:
        return True
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", PORTA_TURNO))
        s.listen(1)
    except OSError:
        s.close()
        return False
    _turno["s"] = s
    return True


def _file_stato():
    return pc_strumenti.cartella_dati() / "stato_pc.json"


def _stato(**valori) -> None:
    """Aggiorna lo stato e lo scrive su file: la finestra di Jack.exe lo legge da li'."""
    STATO.update(valori)
    try:
        f = _file_stato()
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({**STATO, "quando": time.time(), "pid": os.getpid()}), encoding="utf-8")
    except OSError:
        pass


def leggi_stato() -> dict:
    """Lo stato scritto dal processo in sottofondo (vale se e' recente)."""
    try:
        dati = json.loads(_file_stato().read_text(encoding="utf-8"))
        if isinstance(dati, dict) and time.time() - float(dati.get("quando") or 0) < 90:
            return dati
    except (OSError, ValueError):
        pass
    return {"stato": "spento", "messaggio": "", "nome": ""}


def _file_rifiuto():
    return pc_strumenti.cartella_dati() / "non_collegare"


def rifiutato() -> bool:
    """L'utente ha scollegato questo PC: non si ricollega da solo."""
    return _file_rifiuto().exists()


def segna_rifiuto(si: bool) -> None:
    try:
        if si:
            _file_rifiuto().parent.mkdir(parents=True, exist_ok=True)
            _file_rifiuto().write_text("1", encoding="utf-8")
        else:
            _file_rifiuto().unlink(missing_ok=True)
    except OSError:
        pass


def utente_del_codice(codice: str) -> str:
    """Di che account e' il codice salvato (serve a ricollegare il PC se cambia account)."""
    import base64
    parti = str(codice or "").split(".")
    if len(parti) != 3:
        return ""
    try:
        return base64.urlsafe_b64decode(parti[1] + "=" * (-len(parti[1]) % 4)).decode()
    except (ValueError, UnicodeDecodeError):
        return ""


def _file_config():
    return pc_strumenti.cartella_dati() / "collegamento.json"


def pc_id() -> str:
    """Un'identita' fissa per questo computer (la stessa per Jack.exe e per l'app sul PC)."""
    f = pc_strumenti.cartella_dati() / "pc_id.txt"
    try:
        testo = f.read_text(encoding="utf-8").strip()
        if len(testo) >= 16:
            return testo
    except OSError:
        pass
    nuovo = uuid.uuid4().hex
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(nuovo, encoding="utf-8")
    return nuovo


def leggi_config() -> dict | None:
    try:
        dati = json.loads(_file_config().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if isinstance(dati, dict) and str(dati.get("server", "")).startswith(("https://", "http://")) and dati.get("codice"):
        return dati
    return None


def salva_config(server: str, codice: str) -> None:
    f = _file_config()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"server": server.rstrip("/"), "codice": codice}), encoding="utf-8")


def togli_config() -> None:
    try:
        _file_config().unlink()
    except OSError:
        pass


def _indirizzo_ws(server: str) -> str:
    server = server.rstrip("/")
    if server.startswith("https://"):
        return "wss://" + server[len("https://"):] + "/ws/pc"
    return "ws://" + server.removeprefix("http://") + "/ws/pc"


async def collegati(server: str, codice: str, fermo: threading.Event | None = None) -> None:
    import websockets

    _stato(server=server.rstrip("/"))
    attesa = 2
    serratura = asyncio.Lock()
    # Un'altra app di Jack sta gia' collegando questo PC: si aspetta il turno.
    while not prendi_turno():
        _stato(stato="altrove", messaggio="Questo PC e' gia' collegato da un'altra app di Jack.")
        for _ in range(30):
            if fermo and fermo.is_set():
                return
            await asyncio.sleep(1)

    async def rispondi(ws, dati: dict) -> None:
        esito = await asyncio.to_thread(pc_strumenti.esegui, str(dati.get("azione") or ""), dati.get("argomenti") or {})
        async with serratura:
            await ws.send(json.dumps({"tipo": "esito", "id": dati.get("id"), "esito": esito}, ensure_ascii=False))

    while not (fermo and fermo.is_set()):
        _stato(stato="collegamento", messaggio="Mi collego a Jack…")
        try:
            async with websockets.connect(_indirizzo_ws(server), max_size=16 * 2**20, ping_interval=20,
                                          ping_timeout=40, open_timeout=60) as ws:
                await ws.send(json.dumps({"codice": codice, "pc_id": pc_id(), "host": socket.gethostname(),
                                          "sistema": f"{platform.system()} {platform.release()}".strip(),
                                          "versione": pc_strumenti.VERSIONE}))
                ciao = json.loads(await asyncio.wait_for(ws.recv(), 60))
                if not ciao.get("ok"):
                    _stato(stato="errore", messaggio=ciao.get("errore") or "Collegamento rifiutato.")
                    if ciao.get("definitivo"):
                        return
                    raise ConnectionError(STATO["messaggio"])
                _stato(stato="collegato", nome=ciao.get("nome") or "", messaggio="")
                attesa = 2
                if fermo:
                    async def sorveglia() -> None:  # «Scollega» o codice cambiato: chiude subito
                        while not fermo.is_set():
                            await asyncio.sleep(1)
                        await ws.close()
                    asyncio.create_task(sorveglia())
                async for testo in ws:
                    if fermo and fermo.is_set():
                        return
                    try:
                        dati = json.loads(testo)
                    except ValueError:
                        continue
                    tipo = dati.get("tipo")
                    if tipo == "richiesta":
                        asyncio.create_task(rispondi(ws, dati))
                    elif tipo == "nome":
                        _stato(nome=str(dati.get("nome") or ""))
                    elif tipo == "scollega":
                        togli_config()
                        segna_rifiuto(True)  # tolto dall'elenco dei PC: non si ricollega da solo
                        _stato(stato="spento", messaggio="Scollegato da Jack online.")
                        return
        except asyncio.CancelledError:
            raise
        except Exception:
            if STATO["stato"] != "errore":
                _stato(stato="collegamento", messaggio="Jack online non risponde: riprovo…")
        if fermo and fermo.is_set():
            break
        await asyncio.sleep(attesa)
        attesa = min(attesa * 2, 30)
    if fermo is None or _thread.get("fermo") in (None, fermo):  # se e' gia' partito un collegamento nuovo, parla lui
        _stato(stato="spento")


# ------------------------------------------------------------------ in un thread (Jack.exe)

_thread: dict = {"t": None, "fermo": None, "codice": ""}


def avvia_in_thread(server: str, codice: str) -> None:
    """Avvia (o riavvia, se il codice e' cambiato) il collegamento in sottofondo."""
    t = _thread["t"]
    if t and t.is_alive():
        if _thread["codice"] == codice:
            return
        _thread["fermo"].set()
    fermo = threading.Event()
    nuovo = threading.Thread(target=lambda: asyncio.run(collegati(server, codice, fermo)), daemon=True, name="jack-pc")
    _thread.update(t=nuovo, fermo=fermo, codice=codice)
    nuovo.start()


def ferma_thread() -> None:
    if _thread["fermo"]:
        _thread["fermo"].set()
    _thread["codice"] = ""
    _stato(stato="spento", messaggio="")


def servizio(server: str, fermo: threading.Event) -> None:
    """Jack.exe in sottofondo: tiene il PC collegato secondo collegamento.json (che la finestra di
    Jack scrive e toglie) finche' non lo si chiude. Si accorge da solo dei cambi."""
    attuale = None
    while not fermo.is_set():
        cfg = leggi_config()
        codice = cfg["codice"] if cfg and cfg.get("server", "").rstrip("/") == server.rstrip("/") else None
        if codice != attuale:
            if codice:
                avvia_in_thread(server, codice)
            else:
                ferma_thread()
            attuale = codice
        elif codice and not (_thread["t"] and _thread["t"].is_alive()):
            attuale = None  # il collegamento si e' fermato (es. codice non piu' valido): riprova piu' tardi
            fermo.wait(30)
            continue
        if STATO["stato"] != "spento" or codice:
            _stato()  # «sono vivo»: la finestra sa che il sottofondo c'e'
        fermo.wait(1.5)
    ferma_thread()
