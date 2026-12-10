"""Collegamento tra il server di Jack (Render o mini PC) e il PC dell'utente, per Jack Code.

Lato server: il PC si collega a /ws/pc-agente con un codice di collegamento e resta in
attesa; quando Jack Code deve agire sul PC (leggere/modificare file, eseguire codice,
aprire il browser...) il server gli manda il comando e aspetta il risultato.

Lato PC (app di Windows / server locale): agente() si collega al server, riceve i comandi
e li esegue con app/pc.py, nelle cartelle consentite su QUEL PC. Si ricollega da solo.

Il codice di collegamento e' un segreto lungo e casuale legato all'account: sul server se ne
tiene solo l'impronta (sha256). Le conferme per le azioni rischiose restano quelle di Jack.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import secrets
import socket
import time
from pathlib import Path

from . import config

# ------------------------------------------------------------------ lato server

_AGENTI: dict[str, dict] = {}          # utente -> {"ws", "nome", "da", "attese": {id: Future}}
_CODICI: dict[str, str] = {}           # impronta del codice -> utente
_FILE_CODICI = Path(config.DATI_LOCALI_DIR) / "codici_pc.json"
ATTESA_MASSIMA = 180


def _impronta(codice: str) -> str:
    return hashlib.sha256(codice.encode()).hexdigest()


def _carica_codici() -> None:
    try:
        _CODICI.update(json.loads(_FILE_CODICI.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        pass


def _salva_codici() -> None:
    try:
        _FILE_CODICI.parent.mkdir(parents=True, exist_ok=True)
        _FILE_CODICI.write_text(json.dumps(_CODICI), encoding="utf-8")
    except OSError:
        pass  # su Render il disco non e' permanente: al riavvio si rigenera il codice


_carica_codici()


def nuovo_codice(utente: str) -> str:
    """Un nuovo codice sostituisce i precedenti dello stesso utente."""
    for imp in [i for i, u in _CODICI.items() if u == utente]:
        _CODICI.pop(imp, None)
    codice = "jack-" + secrets.token_urlsafe(24)
    _CODICI[_impronta(codice)] = utente
    _salva_codici()
    return codice


def utente_da_codice(codice: str) -> str | None:
    return _CODICI.get(_impronta(codice or ""))


def stato(utente: str) -> dict:
    a = _AGENTI.get(utente)
    if not a:
        return {"collegato": False}
    return {"collegato": True, "nome": a["nome"], "da_secondi": int(time.time() - a["da"])}


def collegato(utente: str) -> bool:
    return utente in _AGENTI


async def gestisci_agente(ws, utente: str, nome_pc: str) -> None:
    """Tiene aperto il canale con un PC finche' non si scollega."""
    vecchio = _AGENTI.get(utente)
    if vecchio:
        try:
            await vecchio["ws"].close()
        except Exception:
            pass
    agente = {"ws": ws, "nome": (nome_pc or "PC")[:60], "da": time.time(), "attese": {}}
    _AGENTI[utente] = agente
    try:
        while True:
            msg = json.loads(await ws.receive_text())
            futuro = agente["attese"].pop(msg.get("id"), None)
            if futuro and not futuro.done():
                futuro.set_result((str(msg.get("testo", "")), str(msg.get("riga", ""))))
    except Exception:
        pass
    finally:
        if _AGENTI.get(utente) is agente:
            _AGENTI.pop(utente, None)
        for f in agente["attese"].values():
            if not f.done():
                f.set_result(("ERRORE: il PC si è scollegato.", "PC scollegato"))


async def esegui(utente: str, nome: str, argomenti: dict, cartelle_scelte: list | None) -> tuple[str, str]:
    agente = _AGENTI.get(utente)
    if not agente:
        return "ERRORE: nessun PC collegato.", "Nessun PC collegato"
    id_ = secrets.token_hex(8)
    futuro = asyncio.get_running_loop().create_future()
    agente["attese"][id_] = futuro
    await agente["ws"].send_text(json.dumps({"id": id_, "nome": nome, "argomenti": argomenti, "cartelle": cartelle_scelte or []}))
    try:
        return await asyncio.wait_for(futuro, ATTESA_MASSIMA)
    except asyncio.TimeoutError:
        agente["attese"].pop(id_, None)
        return "ERRORE: il PC non ha risposto in tempo.", "Il PC non ha risposto"


# ------------------------------------------------------------------ lato PC

_FILE_CONFIG = Path(config.DATI_LOCALI_DIR) / "collegamento_pc.json"
_compito: asyncio.Task | None = None
stato_agente = {"attivo": False, "server": "", "errore": ""}


def config_agente() -> dict | None:
    try:
        return json.loads(_FILE_CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def salva_config_agente(server: str, codice: str) -> None:
    _FILE_CONFIG.parent.mkdir(parents=True, exist_ok=True)
    _FILE_CONFIG.write_text(json.dumps({"server": server.rstrip("/"), "codice": codice}), encoding="utf-8")


def togli_config_agente() -> None:
    try:
        _FILE_CONFIG.unlink()
    except OSError:
        pass


def _esegui_locale(nome: str, argomenti: dict, cartelle_scelte: list) -> tuple[str, str]:
    from . import pc

    cartelle = pc.cartelle_effettive(cartelle_scelte)
    motivo = pc.pre_controllo(nome, argomenti, cartelle)
    if motivo:
        return f"ERRORE: {motivo}", f"Non consentito: {motivo}"
    return pc.esegui(nome, argomenti, cartelle)


async def agente() -> None:
    """Resta collegato al server e esegue i comandi che arrivano. Si ricollega da solo."""
    import websockets

    attesa = 2
    while True:
        cfg = config_agente()
        if not cfg:
            stato_agente.update(attivo=False, errore="")
            return
        url = cfg["server"].replace("https://", "wss://").replace("http://", "ws://") + "/ws/pc-agente"
        stato_agente["server"] = cfg["server"]
        try:
            async with websockets.connect(url, additional_headers={"X-Codice-Pc": cfg["codice"], "X-Nome-Pc": socket.gethostname()},
                                          ping_interval=25, max_size=20 * 1024 * 1024) as ws:
                stato_agente.update(attivo=True, errore="")
                attesa = 2
                async for grezzo in ws:
                    msg = json.loads(grezzo)
                    testo, riga = await asyncio.to_thread(_esegui_locale, msg.get("nome", ""), msg.get("argomenti") or {}, msg.get("cartelle") or [])
                    await ws.send(json.dumps({"id": msg.get("id"), "testo": testo[:200_000], "riga": riga}))
        except Exception as exc:  # rete assente, server che dorme, codice sbagliato...
            stato_agente.update(attivo=False, errore=str(exc)[:200])
        await asyncio.sleep(attesa)
        attesa = min(attesa * 2, 60)


def avvia_agente() -> None:
    global _compito
    if _compito and not _compito.done():
        _compito.cancel()
    if config_agente():
        _compito = asyncio.get_running_loop().create_task(agente())
