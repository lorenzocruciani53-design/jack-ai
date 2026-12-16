"""Jack Code: il PC si collega a Jack online e fa quello che Jack gli chiede.

Gira sul PC dell'utente, in Jack.exe (desktop/jack_windows.py) o nell'app di Jack sul PC
(il server locale lo avvia da solo se il PC e' stato collegato). Si collega a <server>/ws/pc col
codice di collegamento dell'account, resta in ascolto e si ricollega da solo se cade la rete o
il server si riavvia. Le operazioni vere stanno in app/pc_strumenti.py, che decide da se' cosa
e' permesso (cartella della sessione, file con chiavi, copie di sicurezza).

Il collegamento si sceglie una volta (pulsante «Collega questo PC» in Jack Code) e resta salvato
in collegamento.json, nella cartella dei dati di Jack su questo PC. «Scollega» lo toglie.
Solo libreria standard + websockets: finisce anche dentro Jack.exe.
"""
from __future__ import annotations

import asyncio
import json
import platform
import socket
import threading
import uuid

from . import pc_strumenti

STATO = {"stato": "spento", "messaggio": "", "nome": "", "server": ""}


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

    STATO.update(server=server.rstrip("/"))
    attesa = 2
    serratura = asyncio.Lock()

    async def rispondi(ws, dati: dict) -> None:
        esito = await asyncio.to_thread(pc_strumenti.esegui, str(dati.get("azione") or ""), dati.get("argomenti") or {})
        async with serratura:
            await ws.send(json.dumps({"tipo": "esito", "id": dati.get("id"), "esito": esito}, ensure_ascii=False))

    while not (fermo and fermo.is_set()):
        STATO.update(stato="collegamento", messaggio="Mi collego a Jack…")
        try:
            async with websockets.connect(_indirizzo_ws(server), max_size=16 * 2**20, ping_interval=20,
                                          ping_timeout=40, open_timeout=60) as ws:
                await ws.send(json.dumps({"codice": codice, "pc_id": pc_id(), "host": socket.gethostname(),
                                          "sistema": f"{platform.system()} {platform.release()}".strip(),
                                          "versione": pc_strumenti.VERSIONE}))
                ciao = json.loads(await asyncio.wait_for(ws.recv(), 60))
                if not ciao.get("ok"):
                    STATO.update(stato="errore", messaggio=ciao.get("errore") or "Collegamento rifiutato.")
                    if ciao.get("definitivo"):
                        return
                    raise ConnectionError(STATO["messaggio"])
                STATO.update(stato="collegato", nome=ciao.get("nome") or "", messaggio="")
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
                        STATO["nome"] = str(dati.get("nome") or "")
                    elif tipo == "scollega":
                        togli_config()
                        STATO.update(stato="spento", messaggio="Scollegato da Jack online.")
                        return
        except asyncio.CancelledError:
            raise
        except Exception:
            if STATO["stato"] != "errore":
                STATO.update(stato="collegamento", messaggio="Jack online non risponde: riprovo…")
        if fermo and fermo.is_set():
            break
        await asyncio.sleep(attesa)
        attesa = min(attesa * 2, 30)
    STATO.update(stato="spento")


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
    STATO.update(stato="spento", messaggio="")
