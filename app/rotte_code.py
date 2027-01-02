"""Jack Code: PC collegati, sessioni, anteprime, app pubblicate, schermo, editor, file dei progetti."""
from __future__ import annotations

import asyncio
import base64
import contextlib
import functools
import html
import json
import os
import re
import sys
import time
from fastapi import APIRouter, BackgroundTasks, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from pathlib import Path, PurePosixPath
from urllib.parse import quote
from starlette.concurrency import run_in_threadpool

from . import abilita, agente_pc, argini, auth, codice, collegamento_pc, config, diretta, insieme, lingue, piani, porta, preferenze, push, regole_pagine, sito_chiuso, sono_io, storage, veglia
from .rotte_conversazioni import _ERRORE_PIN, _bloccata_e_chiusa, _e_codice, _nome_leggibile, _segna_codice
from .web_comune import _corpo_json, _indirizzo_client, _require_user, pagina_che_non_ce

router = APIRouter()


# --- Jack Code: i computer collegati ------------------------------------------------
# Jack lavora sui file di un PC dell'utente: il PC si collega a /ws/pc (app/agente_pc.py) e il
# server gli passa le richieste (app/collegamento_pc.py). Le regole su cosa si puo' toccare le
# controlla il PC stesso (app/pc_strumenti.py).

# Nel .env di un PC lo stesso nome puo' essere un interruttore («JACK_ONLINE=1»): qui conta solo se e' un indirizzo.
JACK_ONLINE = os.environ.get("JACK_ONLINE", "").strip().rstrip("/")
if not JACK_ONLINE.startswith("http"):
    JACK_ONLINE = "https://jack-ai-eu.onrender.com"
_ONLINE: dict = {"fermo": None}


def _comando_sfondo() -> list[str] | None:
    """App di Jack sul PC (Windows): come si accende «Jack in sottofondo» (lo passa scripts/app_jack.py)."""
    try:
        comando = json.loads(os.environ.get("JACK_SFONDO") or "null")
    except ValueError:
        return None
    return comando if isinstance(comando, list) and comando and all(isinstance(x, str) for x in comando) else None


def _sfondo_acceso() -> bool:
    import socket

    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", 8795))  # la porta che tiene Jack in sottofondo (desktop/jack_windows.py)
        return False
    except OSError:
        return True
    finally:
        s.close()


def _avvia_online(server: str, codice: str) -> None:
    """Solo sull'app di Jack sul PC: collega questo computer a Jack online (per usarlo dal telefono).
    Su Windows il collegamento lo tiene «Jack in sottofondo», cosi' resta anche a finestra chiusa;
    senza (prove, Linux) lo tiene questo server finche' e' acceso."""
    import subprocess
    import threading

    comando = _comando_sfondo()
    if comando:
        if not _sfondo_acceso():
            try:
                subprocess.Popen(comando, close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, creationflags=0x00000008 | 0x08000000 | 0x00000200)
            except OSError as exc:
                print(f"[pc] sottofondo non avviato: {exc}", file=sys.stderr)
        return
    if _ONLINE["fermo"]:
        _ONLINE["fermo"].set()
    fermo = threading.Event()
    _ONLINE["fermo"] = fermo
    asyncio.get_running_loop().create_task(agente_pc.collegati(server, codice, fermo))


def _ferma_online() -> None:
    if _ONLINE["fermo"]:
        _ONLINE["fermo"].set()
    agente_pc.togli_config()
    agente_pc.STATO.update(stato="spento", messaggio="", nome="")
    if _comando_sfondo() and os.name == "nt":  # non riparte piu' con Windows
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0,
                                winreg.KEY_SET_VALUE) as k:
                winreg.DeleteValue(k, "Jack")
        except OSError:
            pass


def _utente_code(request: Request) -> tuple[str | None, JSONResponse | None]:
    user = _require_user(request)
    if not user:
        return None, JSONResponse({"error": "non autenticato"}, status_code=401)
    if not piani.ammette(user, "jack_code"):
        return None, JSONResponse({"error": piani.messaggio_blocco("jack_code", user), "piano_richiesto": "plus"},
                                  status_code=402)
    return user, None


async def _se_non_e_lui(pc_id: str = "") -> JSONResponse | None:
    """Chi e' entrato con la sola password da un dispositivo mai visto non tocca i PC, nemmeno per scollegarli (sono_io.py)."""
    no = await sono_io.manca(pc_id)
    return JSONResponse({"error": no}, status_code=403) if no else None


def _stato_online() -> dict | None:
    if not collegamento_pc.locale():
        return None
    cfg = agente_pc.leggi_config() or {}
    s = agente_pc.leggi_stato() if _comando_sfondo() else agente_pc.STATO
    return {"configurato": bool(cfg), "server": cfg.get("server", ""), "stato": s.get("stato", "spento") if cfg else "spento",
            "messaggio": s.get("messaggio", "") if cfg else "", "nome": s.get("nome", "") if cfg else "",
            "utente": agente_pc.utente_del_codice(cfg.get("codice", "")) if cfg else "",
            "rifiutato": agente_pc.rifiutato(), "pausa": bool(cfg) and agente_pc.in_pausa()}


async def _aspetta_online(secondi: float = 20) -> None:
    for _ in range(int(secondi * 2)):  # Render gratuito puo' essere addormentato
        await asyncio.sleep(0.5)
        if (_stato_online() or {}).get("stato") in ("collegato", "errore"):
            break


@router.get("/api/code/pc")
async def api_code_pc(request: Request):
    user, errore = _utente_code(request)
    if errore:
        return errore
    if collegamento_pc.locale():
        await asyncio.to_thread(collegamento_pc.migra_questo_pc, user)
    dati = await asyncio.to_thread(preferenze.interni, user)
    mio = collegamento_pc.questo_id()
    return {"pc": collegamento_pc.elenco(user, dati), "locale": collegamento_pc.locale(), "online": _stato_online(),
            "proposte": [x for x in collegamento_pc.proposte(user, dati) if x["id"] != mio]}


_PC_ID = re.compile(r"[A-Za-z0-9_-]{16,64}")


@router.post("/api/code/pc/codice")
async def api_code_pc_codice(request: Request):
    """Il codice con cui un PC si collega a questo account: lo chiede Jack.exe quando l'utente tocca
    «Collega» (li' o sul telefono). Con «pc_id» il PC torna tra quelli buoni anche se era stato tolto, e il
    codice vale solo per quel computer (cosi' «Scollega per sempre» gli toglie davvero la chiave)."""
    user, errore = _utente_code(request)
    if errore:
        return errore
    body = await _corpo_json(request)
    pc_id = str(body.get("pc_id") or "")
    if no := await _se_non_e_lui(pc_id):
        return no
    if _PC_ID.fullmatch(pc_id):
        await collegamento_pc.riammetti(user, pc_id)
    else:  # chi non dice per quale PC: il codice e' quello dell'account, e un computer mai visto lo usa solo adesso
        pc_id = ""
        await asyncio.to_thread(collegamento_pc.ammetti_senza_pc, user)
    try:
        # «vecchio»: per i Jack.exe di prima del 20/12/2026, che accettano solo il codice senza «.p<periodo>».
        # Il server lo accetta fino al 30/6/2027; appena il PC e' collegato gli manda quello nuovo.
        vecchio = body.get("formato") == "vecchio"
        return {"codice": await asyncio.to_thread(collegamento_pc.nuovo_codice, user, vecchio, pc_id)}
    except collegamento_pc.ErroreCollegamento as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)


@router.post("/api/code/pc/proposta")
async def api_code_pc_proposta(request: Request, dopo: BackgroundTasks):
    """Jack aperto su un computer non ancora collegato: lo annuncia, cosi' «Avviare la connessione?» compare
    anche sul telefono, e intanto sa se dal telefono hanno gia' detto di si'."""
    user, errore = _utente_code(request)
    if errore:
        return errore
    body = await _corpo_json(request)
    pc_id, sistema, host = str(body.get("pc_id") or ""), str(body.get("sistema") or ""), str(body.get("host") or "")
    if collegamento_pc.locale():
        import socket

        pc_id, sistema, host = collegamento_pc.questo_id(), collegamento_pc.pc_strumenti.info()["sistema"], socket.gethostname()
    if not _PC_ID.fullmatch(pc_id):
        return JSONResponse({"error": "PC non riconosciuto."}, status_code=400)
    stato, nuova = await asyncio.to_thread(collegamento_pc.proponi, user, pc_id, sistema, host)
    if nuova:  # una notifica sola, la prima volta
        l = await asyncio.to_thread(lingue.di, user)  # noqa: E741
        dopo.add_task(push.manda, user, "Jack", lingue.tr(l, "Hai aperto Jack su un computer. Avviare la connessione?"), "/code")
    return {"stato": stato, "pc_id": pc_id}


@router.post("/api/code/pc/proposta/{pc_id}")
async def api_code_pc_proposta_risposta(request: Request, pc_id: str):
    """La risposta dal telefono (o da un altro dispositivo): {"si": true|false}."""
    user, errore = _utente_code(request)
    if errore := errore or await _se_non_e_lui(pc_id):
        return errore
    body = await _corpo_json(request)
    if not await asyncio.to_thread(collegamento_pc.rispondi_proposta, user, pc_id, body.get("si") is True):
        return JSONResponse({"error": "Su quel computer Jack è stato chiuso: riaprilo e riprova."}, status_code=404)
    return {"ok": True}


@router.post("/api/code/pc/{pc_id}/pausa")
async def api_code_pc_pausa(request: Request, pc_id: str):
    """{"pausa": true} = «Scollega per ora», false = «Ricollega». Da qualunque dispositivo dell'account."""
    user, errore = _utente_code(request)
    if errore := errore or await _se_non_e_lui(pc_id):
        return errore
    body = await _corpo_json(request)
    si = body.get("pausa") is True
    pc_id = collegamento_pc.vero_pc(pc_id)
    if collegamento_pc.e_questo(pc_id):
        agente_pc.metti_pausa(si)  # l'app sul PC: lo dice lei a Jack online
    try:
        await collegamento_pc.metti_pausa(user, pc_id, si)
    except collegamento_pc.ErroreCollegamento as exc:
        if not collegamento_pc.e_questo(pc_id):
            return JSONResponse({"error": str(exc)}, status_code=404)
    return {"pausa": si}


@router.patch("/api/code/pc/{pc_id}")
async def api_code_pc_rinomina(request: Request, pc_id: str):
    user, errore = _utente_code(request)
    if errore := errore or await _se_non_e_lui(pc_id):
        return errore
    body = await _corpo_json(request)
    try:
        return {"nome": collegamento_pc.rinomina(user, pc_id, str(body.get("nome") or ""))}
    except collegamento_pc.ErroreCollegamento as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)


@router.delete("/api/code/pc/{pc_id}")
async def api_code_pc_dimentica(request: Request, pc_id: str):
    user, errore = _utente_code(request)
    if errore := errore or await _se_non_e_lui(pc_id):
        return errore
    await collegamento_pc.dimentica(user, pc_id)
    return {"ok": True}


@router.post("/api/code/cartelle")
async def api_code_cartelle(request: Request):
    """Per scegliere la cartella di una sessione: le sottocartelle di un percorso sul PC."""
    user, errore = _utente_code(request)
    if errore:
        return errore
    body = await _corpo_json(request)
    esito = await collegamento_pc.chiedi(user, str(body.get("pc") or ""), "cartelle",
                                         {"percorso": str(body.get("percorso") or "")}, attesa=30)
    if not esito.get("ok"):
        return JSONResponse({"error": esito.get("errore") or "Non riesco a leggere le cartelle."}, status_code=400)
    return esito


@router.post("/api/code/sessioni")
async def api_code_nuova_sessione(request: Request):
    """Nuova sessione di Jack Code. La cartella e' facoltativa:
    - con una cartella del PC: un progetto legato a PC e cartella (le sessioni li' stanno insieme);
    - senza: una sessione con il suo spazio sul PC (Documenti\\Jack Code\\...), o un progetto col suo
      nome se arriva «progetto»; se nessun PC e' acceso i file stanno su Jack online (nel browser)."""
    user, errore = _utente_code(request)
    if errore:
        return errore
    body = await _corpo_json(request)
    pc = collegamento_pc.vero_pc(str(body.get("pc") or ""))
    cartella = str(body.get("cartella") or "").strip()
    if body.get("temporanea"):
        return await _nuova_temporanea(request, user, pc, cartella, str(body.get("da") or ""))
    if not cartella:
        return await _nuova_senza_cartella(user, pc, str(body.get("progetto") or "").strip(), str(body.get("testo") or ""))
    esito = await collegamento_pc.chiedi(user, pc, "cartelle", {"percorso": cartella}, attesa=30)
    if not esito.get("ok"):
        return JSONResponse({"error": esito.get("errore") or "Cartella non raggiungibile."}, status_code=400)
    if not esito.get("valida"):
        return JSONResponse({"error": esito.get("motivo") or "Scegli un'altra cartella."}, status_code=400)
    cartella = esito["percorso"]
    # La stessa cartella dello stesso PC = lo stesso progetto: le sue sessioni stanno insieme.
    gia = collegamento_pc.progetto_per_luogo(user, pc, cartella)
    vecchio = storage.ottieni_progetto(user, gia) if gia else None
    if vecchio and not vecchio.get("locked"):
        return {"id": vecchio["id"], "name": _nome_leggibile(vecchio["name"]), "tipo": "codice", "code": "cartella",
                "luogo": {"pc": pc, "cartella": cartella, "pc_nome": collegamento_pc.nome_di(user, pc)}}
    nome_cartella = Path(cartella.replace("\\", "/")).name or cartella
    nome = nome_cartella if len(nome_cartella) <= 60 else nome_cartella[:59].rstrip() + "…"
    p = _crea_progetto_code(user, nome)
    collegamento_pc.imposta_luogo(user, p["id"], pc, cartella)
    return {"id": p["id"], "name": p["name"], "tipo": "codice", "code": "cartella",
            "luogo": {"pc": pc, "cartella": cartella, "pc_nome": collegamento_pc.nome_di(user, pc)}}


def _crea_progetto_code(user: str, nome: str) -> dict:
    try:
        p = storage.crea_progetto(user, nome, "", "codice")
    except Exception:  # noqa: BLE001 - database senza la colonna «tipo»: basta il segno di Code
        p = storage.crea_progetto(user, nome, "", "chat")
    _segna_codice(user, p["id"])
    return p


async def _nuova_senza_cartella(user: str, pc: str, nome_progetto: str, testo: str) -> dict:
    tipo = "progetto" if nome_progetto else "sessione"
    nome = re.sub(r"\s+", " ", nome_progetto or testo).strip()[:60].strip() or "Nuova sessione"
    avviso = ""
    if pc and pc != "browser":
        esito = await collegamento_pc.chiedi(user, pc, "spazio", {"nome": nome}, attesa=30)
        if esito.get("ok") and esito.get("percorso"):
            p = _crea_progetto_code(user, nome)
            collegamento_pc.imposta_luogo(user, p["id"], pc, esito["percorso"], tipo)
            return {"id": p["id"], "name": p["name"], "tipo": "codice", "code": tipo,
                    "luogo": {"pc": pc, "cartella": esito["percorso"], "pc_nome": collegamento_pc.nome_di(user, pc), "tipo": tipo}}
        avviso = f"{collegamento_pc.nome_di(user, pc)} non risponde: i file stanno su Jack e li provi qui con «Avvia»."
    # Nessun PC acceso: i file stanno su Jack online e si provano nel browser.
    p = _crea_progetto_code(user, nome)
    if tipo == "progetto":
        collegamento_pc.segna_nominato(user, p["id"])
    return {"id": p["id"], "name": p["name"], "tipo": "codice", "code": tipo, "avviso": avviso}


# --- La sessione temporanea: su una copia ----------------------------------------------------------------
# La chat sta sul dispositivo (temporanee.py), i file in una copia del progetto: sul PC o, senza un PC, in un progetto a parte.
# Alla fine «Applica» porta le modifiche nel progetto vero, «Butta via» cancella la copia.

async def _nuova_temporanea(request: Request, user: str, pc: str, cartella: str, da: str) -> dict | JSONResponse:
    """da: il progetto di Code da copiare; senza, la cartella scelta (o nessuna: si parte da una vuota)."""
    asyncio.create_task(_butta_vecchie(user))
    vero = await asyncio.to_thread(storage.ottieni_progetto, user, da) if da else None
    if da and (not vero or not _e_codice(user, vero) or await asyncio.to_thread(collegamento_pc.temporanea, user, da)):
        return JSONResponse({"error": "Sessione non trovata."}, status_code=404)
    if vero and vero.get("locked") and not auth.pin_sbloccato(request, user):
        return JSONResponse(_ERRORE_PIN, status_code=423)
    if vero:
        luogo = await asyncio.to_thread(collegamento_pc.luogo, user, da)
        pc, cartella = (luogo["pc"], luogo["cartella"]) if luogo else ("browser", "")
    adesso, nome = time.time(), "Sessione temporanea"
    if pc and pc != "browser":
        if not collegamento_pc.sa_copiare(user, pc):
            return JSONResponse({"error": "Su questo computer c'è una versione di Jack che non sa ancora lavorare su una copia. Si aggiorna da solo: riprova tra poco."}, status_code=409)
        esito = await collegamento_pc.chiedi(user, pc, "copia_crea", {"origine": cartella, "nome": nome}, attesa=240)
        if not esito.get("ok"):
            return JSONResponse({"error": esito.get("errore") or "Non sono riuscito a fare la copia."}, status_code=400)
        nome = (Path(cartella.replace("\\", "/")).name or nome)[:60] if cartella else nome
        p = _crea_progetto_code(user, nome)
        collegamento_pc.imposta_luogo(user, p["id"], pc, esito["percorso"], "temporanea")
        collegamento_pc.segna_temporanea(user, p["id"], {"origine": cartella, "da": da, "nata": adesso, "usata": adesso})
    else:
        p = _crea_progetto_code(user, vero["name"][:60] if vero else nome)
        segni = await asyncio.to_thread(_copia_file, user, da, p["id"]) if vero else {}
        collegamento_pc.segna_temporanea(user, p["id"], {"origine": da, "da": da, "nata": adesso, "usata": adesso, "file": segni})
    return {"id": p["id"], "name": p["name"], "tipo": "codice", "code": "temporanea"}


def _copia_file(user: str, da: str, a: str) -> dict:
    file = codice.tutti(user, da)
    for percorso, contenuto in file.items():
        codice.scrivi(user, a, percorso, contenuto)
    return {p: _segno(t) for p, t in file.items()}


def _via_il_progetto(user: str, pid: str) -> None:
    storage.elimina_progetto(user, pid, elimina_chat=True)
    codice.elimina_progetto(user, pid)
    collegamento_pc.segna_temporanea(user, pid, None)


async def _butta(user: str, pid: str) -> str:
    """Cancella la copia. Il motivo, se il PC non risponde: allora si riprova la prossima volta."""
    luogo = await asyncio.to_thread(collegamento_pc.luogo, user, pid)
    if luogo:
        esito = await collegamento_pc.chiedi(user, luogo["pc"], "copia_butta", {"cartella": luogo["cartella"]}, attesa=60)
        if not esito.get("ok"):
            return esito.get("errore") or "Il PC non risponde."
    await asyncio.to_thread(_via_il_progetto, user, pid)
    return ""


async def _butta_vecchie(user: str) -> None:
    """Quelle rimaste indietro (dispositivo perso, PC spento quando si e' premuto «Butta via»)."""
    tutte = (await asyncio.to_thread(preferenze.interni, user)).get(collegamento_pc.TEMPORANEE) or {}
    for pid, voce in list(tutte.items()):
        if (voce or {}).get("buttata") or time.time() - float((voce or {}).get("usata") or 0) > collegamento_pc.VECCHIA_TEMPORANEA:
            await _butta(user, pid)


async def _sua_temporanea(request: Request) -> tuple[str, str, dict, dict] | JSONResponse:
    user, errore = _utente_code(request)
    if errore:
        return errore
    body = await _corpo_json(request)
    pid = str(body.get("progetto") or "")
    voce = await asyncio.to_thread(collegamento_pc.temporanea, user, pid)
    return (user, pid, voce, body) if voce else JSONResponse({"error": "Questa copia non c'è più."}, status_code=404)


@router.post("/api/code/temporanea/butta")
async def api_code_butta(request: Request):
    trovata = await _sua_temporanea(request)
    if isinstance(trovata, JSONResponse):
        return trovata
    user, pid, voce, _ = trovata
    perche = await _butta(user, pid)
    if perche:   # il PC e' spento: la copia se ne va appena si riaccende e si apre un'altra sessione temporanea, o dopo otto giorni
        await asyncio.to_thread(collegamento_pc.segna_temporanea, user, pid, {**voce, "buttata": True})
    return {"ok": True, "dopo": bool(perche)}


@router.post("/api/code/temporanea/applica")
async def api_code_applica(request: Request):
    """{progetto, forza, guarda}: le modifiche della copia nel progetto vero. Con «guarda» dice solo che cosa cambierebbe."""
    trovata = await _sua_temporanea(request)
    if isinstance(trovata, JSONResponse):
        return trovata
    user, pid, voce, body = trovata
    guarda, forza = bool(body.get("guarda")), bool(body.get("forza"))
    luogo = await asyncio.to_thread(collegamento_pc.luogo, user, pid)
    if not luogo:
        esito = await asyncio.to_thread(_applica_online, user, pid, voce, guarda, forza)
        return esito
    esito = await collegamento_pc.chiedi(user, luogo["pc"], "copia_cambiati" if guarda else "copia_applica", {"cartella": luogo["cartella"], "forza": forza}, attesa=240)
    if not esito.get("ok"):
        return JSONResponse({"error": esito.get("errore") or "Il PC non risponde."}, status_code=400)
    dati = {k: esito.get(k) for k in ("applicato", "nuovi", "cambiati", "tolti", "conflitti")}
    if guarda or not esito.get("applicato"):
        return dati
    # Dove stanno adesso i file: il progetto di prima, o uno nuovo se si era partiti da niente.
    casa = voce.get("da") or await asyncio.to_thread(collegamento_pc.progetto_per_luogo, user, luogo["pc"], esito["percorso"])
    if not casa or not await asyncio.to_thread(storage.ottieni_progetto, user, casa):
        casa = _crea_progetto_code(user, Path(esito["percorso"].replace("\\", "/")).name[:60])["id"]
        collegamento_pc.imposta_luogo(user, casa, luogo["pc"], esito["percorso"], "" if voce.get("origine") else "sessione")
    await asyncio.to_thread(_via_il_progetto, user, pid)
    return {**dati, "progetto": casa}


def _applica_online(user: str, pid: str, voce: dict, guarda: bool, forza: bool) -> dict | JSONResponse:
    da = voce.get("origine") or ""
    if da and not storage.ottieni_progetto(user, da):
        da = ""
    qui = codice.tutti(user, pid)
    if not da:   # non c'era un progetto prima: la copia diventa lei una sessione normale
        if guarda:
            return {"nuovi": sorted(qui), "cambiati": [], "tolti": [], "conflitti": []}
        collegamento_pc.segna_temporanea(user, pid, None)
        return {"applicato": True, "nuovi": sorted(qui), "cambiati": [], "tolti": [], "conflitti": [], "progetto": pid}
    # Com'era ogni file quando e' nata la copia: dice che cosa e' cambiato qui e che cosa, intanto, nel progetto vero.
    prima, la = voce.get("file") or {}, codice.tutti(user, da)
    segno = lambda t: "" if t is None else _segno(t)  # noqa: E731
    nuovi = sorted(p for p in qui if p not in prima)
    cambiati = sorted(p for p in qui if p in prima and _segno(qui[p]) != prima[p])
    tolti = sorted(p for p in prima if p not in qui)
    conflitti = sorted(p for p in nuovi + cambiati + tolti if segno(la.get(p)) not in (prima.get(p, ""), segno(qui.get(p))))
    esito = {"nuovi": nuovi, "cambiati": cambiati, "tolti": tolti, "conflitti": conflitti}
    if guarda or (conflitti and not forza):
        return {"applicato": False, **esito}
    # Si guarda prima se ci sta tutto: fermarsi a meta' lascerebbe il progetto vero rotto.
    l = lingue.di(user)  # noqa: E741
    peso = lambda t: len((t or "").encode("utf-8"))  # noqa: E731
    dopo = {p: t for p, t in la.items() if p not in tolti} | {p: qui[p] for p in nuovi + cambiati}
    if len(dopo) > codice.MAX_FILE:
        return JSONResponse({"error": lingue.tr(l, "Il progetto avrebbe più di {} file: eliminane qualcuno.", codice.MAX_FILE)}, status_code=400)
    if sum(map(peso, dopo.values())) > codice.MAX_BYTE_PROGETTO:
        return JSONResponse({"error": lingue.tr(l, "Il progetto supererebbe {} MB.", codice.MAX_BYTE_PROGETTO // 1_000_000)}, status_code=400)
    if cartella := next((c.as_posix() for p in dopo for c in PurePosixPath(p).parents if c.as_posix() in dopo), ""):
        return JSONResponse({"error": lingue.tr(l, "{} è già una cartella.", cartella)}, status_code=400)
    try:
        for p in tolti:   # prima questi: «src» puo' essere diventato una cartella
            if p in la:
                codice.elimina(user, da, p)
        for p in sorted(nuovi + cambiati, key=lambda p: peso(qui[p]) - peso(la.get(p))):   # chi si accorcia per primo: mai oltre il massimo nemmeno in mezzo
            codice.scrivi(user, da, p, qui[p])
    except codice.ErroreCodice as exc:   # il progetto e' cambiato in questo istante
        return _errore_codice(exc)
    _via_il_progetto(user, pid)
    return {"applicato": True, **esito, "progetto": da}


def _segno(testo: str) -> str:
    return insieme.impronta(testo)[:12]


def _luogo_di(user: str, body: dict) -> tuple[str, dict] | JSONResponse:
    pid = str(body.get("progetto") or "")
    luogo = collegamento_pc.luogo(user, pid) if pid else None
    if not luogo:
        return JSONResponse({"error": "Sessione non trovata."}, status_code=404)
    return pid, luogo


async def _luogo_aperto(request: Request, user: str, body: dict) -> tuple[str, dict] | JSONResponse:
    """Come _luogo_di, ma il PIN del progetto vale anche per i file sul PC, come per quelli su Jack (_progetto_codice)."""
    trovato = _luogo_di(user, body)
    if isinstance(trovato, tuple) and not auth.pin_sbloccato(request, user) and (
            await asyncio.to_thread(storage.ottieni_progetto, user, trovato[0]) or {}).get("locked"):
        return JSONResponse(_ERRORE_PIN, status_code=423)
    return trovato


@router.post("/api/code/anteprima")
async def api_code_anteprima(request: Request):
    """Indirizzo dell'anteprima dei siti di una sessione e le pagine HTML della cartella."""
    user, errore = _utente_code(request)
    if errore:
        return errore
    trovato = await _luogo_aperto(request, user, await _corpo_json(request))
    if isinstance(trovato, JSONResponse):
        return trovato
    pid, luogo = trovato
    esito = await collegamento_pc.chiedi(user, luogo["pc"], "cerca_file", {"cartella": luogo["cartella"], "nome": "*.html", "da_se": True}, attesa=20)
    pagine = []
    if esito.get("ok"):
        pagine = [r.strip() for r in str(esito.get("testo") or "").splitlines()
                  if r.strip().lower().endswith(".html") and not r.startswith("…")][:40]
        pagine.sort(key=lambda r: (r.count("/"), r.lower() != "index.html", r.lower()))
    return {"base": f"/code/anteprima/{collegamento_pc.firma_anteprima(user, pid)}/", "pagine": pagine,
            "acceso": bool(esito.get("ok")), "errore": None if esito.get("ok") else esito.get("errore")}


_TIPI_WEB = {
    "html": "text/html; charset=utf-8", "htm": "text/html; charset=utf-8", "css": "text/css; charset=utf-8",
    "js": "text/javascript; charset=utf-8", "mjs": "text/javascript; charset=utf-8", "json": "application/json",
    "svg": "image/svg+xml", "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "gif": "image/gif",
    "webp": "image/webp", "avif": "image/avif", "ico": "image/x-icon", "bmp": "image/bmp",
    "woff": "font/woff", "woff2": "font/woff2", "ttf": "font/ttf", "otf": "font/otf",
    "mp3": "audio/mpeg", "wav": "audio/wav", "ogg": "audio/ogg", "mp4": "video/mp4", "webm": "video/webm",
    "wasm": "application/wasm", "txt": "text/plain; charset=utf-8", "md": "text/plain; charset=utf-8",
    "xml": "application/xml", "csv": "text/plain; charset=utf-8", "pdf": "application/pdf",
}


def _risposta_anteprima(contenuto: bytes, tipo: str, stato: int = 200, regole: str = "") -> Response:
    # Isolata: «sandbox» senza allow-same-origin = la pagina non e' di Jack, non vede i suoi cookie
    # e non puo' usarne l'accesso, anche se aperta da sola in una scheda.
    # regole: per le pagine che apre chiunque, con chi possono parlare (pubblicate.CSP).
    return Response(contenuto, status_code=stato, media_type=tipo, headers={
        "Content-Security-Policy": "sandbox allow-scripts allow-forms allow-modals allow-popups allow-pointer-lock allow-downloads"
                                   + (f"; {regole}" if regole else ""),
        "X-Content-Type-Options": "nosniff", "Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
        # La pagina isolata ha un'origine «null»: senza questo i suoi moduli JS e fetch('dati.json') non partono.
        "Access-Control-Allow-Origin": "*",
        **({"X-DNS-Prefetch-Control": "off"} if regole else {}),
    })


def _riga_anteprima(testo: str, stato: int) -> Response:
    """Una riga al posto dell'anteprima, al centro. La pagina e' isolata, niente fogli di stile di Jack: un grigio che si legge sul
    chiaro e sullo scuro."""
    return _risposta_anteprima(("<!DOCTYPE html><meta charset='utf-8'><meta name='viewport' content='width=device-width'><style>body{display:grid;place-items:center;min-height:100vh;margin:0;padding:24px;box-sizing:border-box;"
                                f"font:15px/1.5 Inter,system-ui,sans-serif;color:#8a8780;text-align:center}}</style><p>{html.escape(testo)}</p>").encode(),
                               "text/html; charset=utf-8", stato)


# La pagina vuota in cui Code fa girare quello che si avvia (static/code.js, faiGirare): isolata come un'anteprima e senza le regole delle
# pagine di Jack (regole_pagine.py), dove il codice di un utente non girerebbe. Chiede che cosa mostrare a chi la tiene in cornice, e a
# nessun altro: aperta da sola resta vuota. Quello che usa localStorage parte con la stessa memoria delle app online (MEMORIA:
# pubblicate._MEMORIA). Se cambia lei, o quella, cambia anche il numero nell'indirizzo in code.js.
_RIQUADRO = """<!DOCTYPE html><meta charset="utf-8"><title>Jack Code</title><script>(function () {
  if (parent === window) return;
  addEventListener("message", function scrivi(e) {
    if (e.source !== parent || !e.data || typeof e.data.riquadro !== "string") return;
    removeEventListener("message", scrivi);
    if (e.data.ricorda) return MEMORIA(function () {}, e.data.riquadro);
    document.open(); document.write(e.data.riquadro); document.close();
  });
  parent.postMessage("riquadro", "*");
})()</script>"""


@router.get("/code/riquadro")
def riquadro_dei_programmi():
    from . import pubblicate
    risposta = _risposta_anteprima(_RIQUADRO.replace("MEMORIA", pubblicate._MEMORIA).encode(), "text/html; charset=utf-8")
    risposta.headers["Cache-Control"] = "public, max-age=31536000, immutable"  # il browser la tiene: si avvia anche senza rete
    return risposta


# La stessa pagina per i programmi che Jack si scrive da solo in chat (app/abilita.py, static/abilita.js), con in piu' il divieto di
# parlare con chiunque: dentro ci sono i dati dell'utente. Se cambia, cambia anche il numero nell'indirizzo in abilita.js.
_RIQUADRO_CHIUSO = ("default-src 'none'; script-src 'unsafe-inline' 'unsafe-eval' blob:; worker-src blob:; connect-src 'none'; form-action 'none'; "
                    "base-uri 'none'; frame-ancestors 'self'")


@router.get("/code/riquadro/chiuso")
def riquadro_senza_rete():
    risposta = _risposta_anteprima(_RIQUADRO.replace("    if (e.data.ricorda) return MEMORIA(function () {}, e.data.riquadro);\n", "").encode(),
                                   "text/html; charset=utf-8", regole=_RIQUADRO_CHIUSO)
    risposta.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    return risposta


@router.post("/api/programma/{numero}")
async def api_programma(numero: str, request: Request):
    """La pagina prende un programma da far girare, o ne porta l'esito (abilita.arrivato)."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"ok": abilita.arrivato(user, numero, await _corpo_json(request))}


# --- App online (app/pubblicate.py): l'app che Jack ha scritto, aperta da chiunque abbia il link ---
_BARRA_APP = """<div class="barra"><b>{titolo}</b><a href="{segnala}" title="Pagina sospetta? Scrivici e la togliamo">Segnala</a><a href="{jack}/" target="_blank" rel="noopener" title="Pagina creata da un utente con Jack: non inserire qui le tue password">Fatta con Jack ↗</a></div>
"""
_CORNICE_APP = """<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>{titolo}</title><link rel="icon" type="image/png" href="/static/icons/jack-favicon.png">
<style>html,body{{margin:0;height:100%;background:#fff}}body{{display:flex;flex-direction:column;font:13px system-ui,-apple-system,sans-serif}}
.barra{{flex:none;display:flex;align-items:center;gap:10px;padding:6px 12px;border-bottom:1px solid #e6e6e6;color:#555;background:#fafafa}}
.barra b{{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:#222;font-weight:600}}
.barra a{{color:#555;text-decoration:none;white-space:nowrap}}.barra a:hover{{color:#111}}
iframe{{flex:1;width:100%;border:0}}@media (prefers-color-scheme:dark){{.barra{{background:#1c1c1c;border-color:#333;color:#aaa}}.barra b{{color:#eee}}.barra a{{color:#aaa}}}}</style></head>
<body>{barra}<iframe src="{pagina}" title="{titolo}" sandbox="allow-scripts allow-forms allow-modals allow-popups allow-pointer-lock allow-downloads" allow="fullscreen"></iframe><script src="/static/app-online.js"></script></body></html>"""


def _cornice(request: Request, titolo: str, pagina: str, cosa: str, indirizzo: str) -> HTMLResponse:
    """La pagina di qualcuno, dentro la cornice di Jack: la barra dice da dove viene e come segnalarla. Senza «cosa» la guarda il suo padrone, e
    non c'e' niente da segnalare: la cornice serve solo a tenere i dati della pagina."""
    segnala = ("mailto:" + (config.SEGNALAZIONI_EMAIL or "") + "?subject=" + quote(f"Segnalo {cosa}")
               + "&body=" + quote(f"{config.INDIRIZZO_APP}{indirizzo}\n\nCosa non va: "))  # il link serve a chi la deve togliere (gestione.py)
    barra = _BARRA_APP.format(titolo=html.escape(titolo), segnala=html.escape(segnala), jack=html.escape(config.SITE_URL)) if cosa else ""
    return HTMLResponse(_CORNICE_APP.format(titolo=html.escape(titolo), pagina=html.escape(pagina), barra=barra), headers={
        "Content-Security-Policy": f"default-src 'none'; script-src {regole_pagine.di_jack(request.headers.get('host', ''))}; style-src 'unsafe-inline'; img-src 'self'; "
                                   "frame-src 'self'; frame-ancestors 'none'",
        # Chi apre il link da un altro sito non resta attaccato alla pagina: l'app non puo' passargli niente. Al padrone no, com'e' sempre stato:
        # aperta da una sua pagina isolata il browser non la mostrerebbe affatto (static/app-online.js).
        **({"Cross-Origin-Opener-Policy": "same-origin"} if cosa else {}),
        "X-Robots-Tag": "noindex", "Referrer-Policy": "no-referrer", "Cache-Control": "no-store"})


def _da_sola(request: Request) -> bool:
    """Aperta come pagina intera, non dentro una cornice (lo dice il browser; i piu' vecchi non lo dicono)."""
    return request.headers.get("sec-fetch-dest") == "document"


def _da_mostrare(request: Request) -> bool:
    """Chiesta per vederla, da sola o in una cornice, e non letta da uno script (fetch("menu.html")), che la vuole com'e' scritta."""
    dove = request.headers.get("sec-fetch-dest")
    return dove in ("document", "iframe", "frame", "object", "embed") if dove else "text/html" in request.headers.get("accept", "")


def _sul_dominio_delle_app(request: Request) -> RedirectResponse | None:
    """Con un dominio a parte per le app (config.INDIRIZZO_APP), i link vecchi sul dominio di Jack ci rimandano."""
    if config.HOST_APP and request.url.hostname != config.HOST_APP:
        return RedirectResponse(config.INDIRIZZO_APP + request.url.path, status_code=301)
    return None


@router.get("/app/{app_id}")
async def app_pubblicata(app_id: str, request: Request):
    from . import pubblicate
    altrove = _sul_dominio_delle_app(request)
    if altrove:
        return altrove
    trovata = await asyncio.to_thread(pubblicate.leggi, app_id)
    if not trovata:
        return pagina_che_non_ce("Questa app non è più online.", config.SITE_URL if config.HOST_APP else "")
    return _cornice(request, trovata[0], f"/app/{app_id}/pagina", f"l'app {app_id}", f"/app/{app_id}")


@router.get("/app/{app_id}/pagina")
async def app_pubblicata_pagina(app_id: str, request: Request):
    from . import pubblicate
    altrove = _sul_dominio_delle_app(request)
    if altrove:
        return altrove
    trovata = await asyncio.to_thread(pubblicate.leggi, app_id)
    if not trovata:
        return _risposta_anteprima(b"", "text/plain", 404)
    if _da_sola(request):  # sempre con la barra di Jack: senza, sembrava una pagina di Jack
        return RedirectResponse(f"/app/{app_id}", status_code=302)
    pagina, chiusa = pubblicate.da_aprire(trovata[1], request.headers.get("user-agent", ""), request.headers.get("host", "") + request.url.path)
    risposta = _risposta_anteprima(pagina, "text/html; charset=utf-8", regole=pubblicate.CSP)
    risposta.headers.update({**chiusa, "X-Robots-Tag": "noindex"})
    return risposta


@router.get("/api/app-pubblicate")
async def api_app_pubblicate(request: Request):
    from . import pubblicate
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"app": await asyncio.to_thread(pubblicate.elenca, user)}


@router.delete("/api/app-pubblicate/{app_id}")
async def api_app_pubblicate_ritira(request: Request, app_id: str):
    from . import pubblicate
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not await asyncio.to_thread(pubblicate.ritira, user, app_id):
        return JSONResponse({"error": "App non trovata."}, status_code=404)
    return {"ok": True}


# Un progetto provato in Code ricorda come un'app online (pubblicate.in_prova). Se localStorage lo usa uno script a parte la pagina non lo
# nomina, e lo si scopre quando passa lo script, con lei gia' partita senza memoria: quella volta lo script la fa ripartire, e da li' in poi le
# pagine del progetto che hanno uno script aspettano i loro dati. Le altre arrivano come sono scritte.
_CON_MEMORIA: set[tuple[str, str]] = set()  # (utente, progetto)
_SCRIPT = ("js", "mjs", "jsx", "ts", "tsx")
_RIPARTI = b'if(typeof document=="object"){location.reload();throw""}'
_TITOLO = re.compile(rb"<title[^<>]*>([^<]{1,300})", re.I)


def _in_prova(request: Request, di: tuple[str, str], contenuto: bytes, e_pagina: bool, indirizzo: str, isolata: bool) -> bytes | HTMLResponse:
    """Una pagina o uno script di un progetto, cosi' com'e' se la memoria non c'entra. di: (utente, progetto). Al suo padrone, in una scheda, i
    dati li tiene una cornice senza barra. isolata: li' la cornice non puo' stare, e la pagina ricorda da sola finche' resta aperta."""
    from . import pubblicate
    usa, si_sapeva = pubblicate.usa_memoria(contenuto), di in _CON_MEMORIA
    if usa:
        _CON_MEMORIA.add(di)
    if not e_pagina:
        return _RIPARTI + contenuto if usa and not si_sapeva else contenuto
    if not (usa or si_sapeva and b"<script" in contenuto.lower()) or not _da_mostrare(request):
        return contenuto
    if _da_sola(request) and not isolata:
        titolo = _TITOLO.search(contenuto)
        titolo = " ".join(html.unescape(titolo[1].decode("utf-8", "replace")).split()) if titolo else ""
        return _cornice(request, titolo or "Anteprima di un progetto", indirizzo, "", indirizzo)
    return pubblicate.in_prova(contenuto)


@router.get("/code/anteprima/{gettone}/")
@router.get("/code/anteprima/{gettone}/{percorso:path}")
async def code_anteprima_file(gettone: str, request: Request, percorso: str = ""):
    isolata = gettone.endswith("~")  # la scheda l'ha aperta una pagina isolata (static/app-online.js)
    trovato = collegamento_pc.leggi_anteprima(gettone.rstrip("~"))
    if not trovato:
        return _riga_anteprima("Anteprima scaduta: riaprila da Jack Code.", 403)
    user, pid = trovato
    # Aperta da chi non e' entrato come il suo padrone (il link passato a qualcuno, o il browser del telefono fuori
    # dall'app): con la barra di Jack, come le app online. Il suo progetto resta libero di collegarsi dove gli serve.
    # scope, non url.path: quello si ferma al «#» o al «?» di un nome come «lista #1.html».
    domanda = request.scope["query_string"].decode("latin-1")
    indirizzo = quote(request.scope["path"]) + (f"?{domanda}" if domanda else "")
    if _da_sola(request) and await asyncio.to_thread(_require_user, request) != user:
        return _cornice(request, "Anteprima di un progetto", indirizzo, "un'anteprima", indirizzo)
    luogo = collegamento_pc.luogo(user, pid)
    if not luogo or not piani.ammette(user, "jack_code"):
        return _risposta_anteprima(b"", "text/plain", 404)
    esito = await collegamento_pc.chiedi(user, luogo["pc"], "grezzo", {"cartella": luogo["cartella"], "percorso": percorso}, attesa=40)
    if not esito.get("ok"):
        return _riga_anteprima(str(esito.get("errore") or "File non trovato."), 404)
    nome = str(esito.get("percorso") or percorso)
    estensione = nome.rsplit(".", 1)[-1].lower() if "." in nome else ""
    contenuto, e_pagina = base64.b64decode(esito.get("b64") or ""), estensione in ("html", "htm")
    if e_pagina or estensione in _SCRIPT:
        contenuto = _in_prova(request, (user, pid), contenuto, e_pagina, indirizzo, isolata)
        if isinstance(contenuto, Response):
            return contenuto
    return _risposta_anteprima(contenuto, _TIPI_WEB.get(estensione, "application/octet-stream"))


@router.post("/api/code/modifiche")
async def api_code_modifiche(request: Request):
    """I file che Jack ha cambiato in questa sessione (azione "modifiche", "differenze", "riporta" o "rimetti")."""
    user, errore = _utente_code(request)
    if errore:
        return errore
    body = await _corpo_json(request)
    trovato = await _luogo_aperto(request, user, body)
    if isinstance(trovato, JSONResponse):
        return trovato
    _, luogo = trovato
    azione = str(body.get("azione") or "modifiche")
    if azione not in ("modifiche", "differenze", "riporta", "rimetti"):
        return JSONResponse({"error": "Azione non valida."}, status_code=400)
    try:
        da = max(0.0, float(body.get("da") or 0))
    except (TypeError, ValueError):
        da = 0.0
    esito = await collegamento_pc.chiedi(user, luogo["pc"], azione, {
        "cartella": luogo["cartella"], "da": da, "percorso": str(body.get("percorso") or ""),
        "chat": _chat_della_pagina(body), "forza": body.get("forza") is True}, attesa=40)
    return _esito_pc(esito)


@router.post("/api/code/risveglio")
async def api_code_risveglio(request: Request):
    """La pagina davanti a una chat chiede se un programma in sottofondo e' finito: il messaggio con cui Jack riparte, una volta sola."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    chat = _chat_della_pagina(await _corpo_json(request))
    if not chat or not await asyncio.to_thread(storage.ottieni_conversazione, user, chat):
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    if await asyncio.to_thread(_bloccata_e_chiusa, request, user, chat):
        return JSONResponse(_ERRORE_PIN, status_code=423)
    return {"testo": await veglia.prendi(user, chat)}


@router.post("/api/code/consenso")
async def api_code_consenso(request: Request):
    """Risposta al «Posso eseguire questo comando?» mostrato in chat."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    cid = str(body.get("id") or "")
    if sono_io.nuovo()[1] and (pc := await asyncio.to_thread(collegamento_pc.pc_del_consenso, user, cid)):
        if no := await _se_non_e_lui(pc):
            return no
    ok = collegamento_pc.rispondi_consenso(user, cid, str(body.get("scelta") or "no"))
    gia = "" if ok else collegamento_pc.gia_deciso(user, cid)
    return {"ok": ok, **({"gia": gia} if gia else {})}


@router.post("/api/code/accesso-pc")
async def api_code_accesso_pc(request: Request):
    """Il PIN (o la password) di Windows scritto nella casella della chat: va al PC e basta. Non si salva, non va
    al modello e non finisce nei registri. Vuoto = «Annulla»."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    pin = str(body.get("pin") or "")[:128]
    ok = collegamento_pc.consegna_pin(user, str(body.get("id") or ""), pin)
    return {"ok": ok}


@router.post("/api/code/online")
async def api_code_online(request: Request):
    """App di Jack sul PC: collega questo computer a Jack online col codice copiato da li'."""
    user, errore = _utente_code(request)
    if errore:
        return errore
    if not collegamento_pc.locale():
        return JSONResponse({"error": "Si fa dall'app di Jack sul computer."}, status_code=400)
    body = await _corpo_json(request)
    codice = "".join(str(body.get("codice") or "").split())
    if not re.fullmatch(r"jackpc\.[A-Za-z0-9_-]+\.[0-9a-f]{64}(?:\.p\d{1,6})?", codice):
        return JSONResponse({"error": "Codice non valido: copialo di nuovo da Jack online, in Jack Code."}, status_code=400)
    server = str(body.get("server") or JACK_ONLINE).rstrip("/")
    if not server.startswith("https://"):
        return JSONResponse({"error": "Indirizzo di Jack online non valido."}, status_code=400)
    agente_pc.segna_rifiuto(False)
    agente_pc.metti_pausa(False)
    agente_pc.salva_config(server, codice)
    _avvia_online(server, codice)
    await _aspetta_online()
    return _stato_online()


@router.post("/api/code/online/auto")
async def api_code_online_auto(request: Request):
    """App di Jack sul PC: collega questo computer all'account aperto, senza codici da copiare (il
    database e' lo stesso di Jack online). La prima volta (o se cambia account) non lo fa di nascosto:
    risponde «proposta» e la pagina chiede «Avviare la connessione?»; col si' arriva {"manuale": true}.
    Dopo «Scollega per sempre» non lo propone piu': serve il pulsante «Collega»."""
    user, errore = _utente_code(request)
    if errore:
        return errore
    if not collegamento_pc.locale():
        return JSONResponse({"error": "Si fa dall'app di Jack sul computer."}, status_code=400)
    body = await _corpo_json(request)
    manuale = bool(body.get("manuale"))
    stato = _stato_online() or {}
    if stato.get("rifiutato") and not manuale:
        return stato
    cfg = agente_pc.leggi_config()
    if cfg and stato.get("utente") == user and not manuale:
        _avvia_online(cfg["server"], cfg["codice"])  # gia' collegato: si assicura che sia acceso
        return stato
    if not manuale:
        return {**stato, "proposta": storage.is_persistente()}  # senza il database in comune non serve chiedere
    await collegamento_pc.riammetti(user, collegamento_pc.questo_id())
    try:
        # La chiave vale solo per questo computer: scollegandolo per sempre smette di valere.
        codice = await asyncio.to_thread(collegamento_pc.nuova_chiave, user, collegamento_pc.questo_id())
    except collegamento_pc.ErroreCollegamento as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    agente_pc.segna_rifiuto(False)
    agente_pc.metti_pausa(False)
    agente_pc.salva_config(JACK_ONLINE, codice)
    _avvia_online(JACK_ONLINE, codice)
    await _aspetta_online(25)
    return _stato_online()


@router.delete("/api/code/online")
async def api_code_online_scollega(request: Request):
    user, errore = _utente_code(request)
    if errore:
        return errore
    if not collegamento_pc.locale():
        return JSONResponse({"error": "Si fa dall'app di Jack sul computer."}, status_code=400)
    _ferma_online()
    agente_pc.metti_pausa(False, da_dire=False)
    agente_pc.segna_rifiuto(True)  # scollegato per sempre: non si ricollega da solo
    mio = collegamento_pc.questo_id()
    if mio:  # sparisce anche dall'elenco sugli altri dispositivi, e la sua chiave non vale piu' (come dal telefono)
        await collegamento_pc.dimentica(user, mio)
    return _stato_online()


# --- Jack Code: lo schermo di un PC dal telefono (come AnyDesk) e l'editor ------------------

def _pc_dell_utente(user: str, pc: str) -> bool:
    return collegamento_pc.e_questo(pc) or any(x["id"] == pc for x in collegamento_pc.elenco(user))


def _chat_della_pagina(body: dict) -> str:
    """L'id della chat aperta nella pagina: serve solo a riconoscere chi ha cambiato un file."""
    return re.sub(r"[^\w-]", "", str(body.get("chat") or ""))[:64]


async def _usata(user: str, pid: str, body: dict, esito: dict) -> dict:
    """L'utente ha salvato un file o acceso un programma: la sessione resta nel menu anche se a Jack non ha scritto niente, e la pagina ne sa subito
    il nome («usata»). Del comando solo le prime parole: puo' contenere una chiave."""
    comando = str(body.get("comando") or "").strip()
    nome = (veglia._nome(comando) or "Terminale") if comando else Path(str(body.get("percorso") or "")).name
    with contextlib.suppress(Exception):  # il file c'e' gia': col database fermo si segna la prossima volta
        if nome := await asyncio.to_thread(collegamento_pc.segna_usata, user, pid, _chat_della_pagina(body), nome):
            diretta.elenco(user)
            return {**esito, "usata": nome}
    return esito


def _da_editor(body: dict) -> dict:
    """Cosa ha aperto l'utente nell'editor (impronta e testo di allora) e cosa ha scelto se le righe erano le stesse."""
    dati = {k: body[k] for k in ("vista", "base", "tieni") if isinstance(body.get(k), str) and len(body[k]) <= 2_000_000}
    return {**dati, "forza": body.get("forza") is True}


_CONFLITTO = ("conflitto", "da", "quando", "chat", "testo", "impronta", "scontri", "anche", "fuori")


def _esito_pc(esito: dict, vecchio: str = "") -> dict | JSONResponse:
    if esito.get("ok"):
        return esito
    if esito.get("conflitto"):
        return JSONResponse({"error": esito.get("errore"), **{k: esito[k] for k in _CONFLITTO if k in esito}}, status_code=409)
    errore = str(esito.get("errore") or "Non riuscito.")
    if "sconosciut" in errore.lower() and vecchio:
        errore = vecchio
    return JSONResponse({"error": errore, "fermato": bool(esito.get("fermato"))}, status_code=409 if esito.get("fermato") else 400)


_VECCHIO = "Jack su quel PC è una versione vecchia: riaprilo (o riscarica Jack per Windows) per usare questa funzione."


async def _comando_scritto(body: dict) -> str | JSONResponse:
    """Il comando scritto a mano nella pagina: parte intero, o si dice perche' no (fino al 27/12/2026 oltre i 2.000 caratteri ne partiva un pezzo)."""
    from . import permessi_code
    comando = str(body.get("comando") or "").strip()
    if not comando:
        no = "Comando vuoto."
    elif len(comando) > 8000:   # cmd.exe si ferma a 8.191
        no = "Comando troppo lungo: mettilo in un file e avvia quello."
    # Cancellare un disco o il sistema non parte mai, nemmeno scritto a mano: protegge anche chi ha un Jack.exe vecchio.
    # In un filo a parte: su un testo lunghissimo le regole ci mettono fino a un secondo.
    elif await asyncio.to_thread(permessi_code.rischio_comando, comando) == "vietato":
        no = "Questo comando cancellerebbe il disco o il sistema: Jack non lo avvia."
    else:
        return comando
    return JSONResponse({"error": no}, status_code=400)


def _intero(valore, riserva: int) -> int:
    """Un numero mandato dalla pagina: scritto male (o assente) vale quello di riserva, non un errore interno."""
    try:
        return int(float(valore)) if valore else riserva
    except (TypeError, ValueError, OverflowError):
        return riserva


@router.post("/api/code/schermo")
async def api_code_schermo(request: Request):
    """Un fotogramma dello schermo di un PC collegato (vuoto se non e' cambiato dal precedente)."""
    user, errore = _utente_code(request)
    if errore:
        return errore
    body = await _corpo_json(request)
    pc = str(body.get("pc") or "")
    if not _pc_dell_utente(user, pc):
        return JSONResponse({"error": "Computer non trovato."}, status_code=404)
    esito = await collegamento_pc.chiedi(user, pc, "schermo_diretta", {
        "h": str(body.get("h") or "")[:40], "largo": _intero(body.get("largo"), 1100), "qualita": _intero(body.get("qualita"), 55),
    }, attesa=20)
    return _esito_pc(esito, _VECCHIO)


# Niente mouse e tastiera del PC da qui: lo schermo dal telefono o da un altro computer e' solo da guardare
# (li usa Jack, con i permessi della modalita' scelta). L'indirizzo che li muoveva non lo usava nessuna pagina.


@router.post("/api/code/editor")
async def api_code_editor(request: Request):
    """L'editor di Jack Code (al computer): cartelle, file, salvare e avviare, nella cartella della sessione."""
    user, errore = _utente_code(request)
    if errore:
        return errore
    body = await _corpo_json(request)
    trovato = await _luogo_aperto(request, user, body)
    if isinstance(trovato, JSONResponse):
        return trovato
    pid, luogo = trovato
    azione = str(body.get("azione") or "")
    percorso = str(body.get("percorso") or "")
    base = {"cartella": luogo["cartella"]}
    if azione == "voci":
        a = {**base, "percorso": percorso}
    elif azione == "apri":
        azione, a = "grezzo", {**base, "percorso": percorso, "vista": str(body.get("vista") or "")[:80]}
    elif azione == "salva":
        contenuto = str(body.get("contenuto") or "")
        if len(contenuto) > 2_000_000:
            return JSONResponse({"error": "File troppo grande da salvare da qui."}, status_code=400)
        azione, a = "scrivi", {**base, "percorso": percorso, "contenuto": contenuto, **_da_editor(body),
                               "chat": insieme.editor_di(_chat_della_pagina(body))}
    elif azione in ("comando", "avvia"):
        comando = await _comando_scritto(body)
        if isinstance(comando, JSONResponse):
            return comando
        # git_ok: l'ha scritto l'utente, come nel suo terminale (permessi_pc.comando)
        a = {**base, "comando": comando, "secondi": max(5, min(_intero(body.get("secondi"), 60), 120)), "git_ok": True}
    elif azione in ("attivita_avvia", "attivita_leggi", "attivita_elenco", "attivita_scrivi", "attivita_ferma"):
        chat = _chat_della_pagina(body)
        if not chat:
            return JSONResponse({"error": "Azione non valida."}, status_code=400)
        testo = str(body.get("testo") or "")
        if len(testo) > 4000:   # il PC tiene i primi 4.000: meglio dirlo che mandarne un pezzo
            return JSONResponse({"error": "Testo troppo lungo: mettilo in un file."}, status_code=400)
        a = {**base, "chat": chat, "numero": _intero(body.get("numero"), 0), "da": max(0, _intero(body.get("da"), 0)),
             "attesa": max(0, min(_intero(body.get("attesa"), 0), 8)), "testo": testo, "coda": body.get("coda") is True}
        if azione == "attivita_avvia":
            # Il resto di una riga come «npm install && cd sito && npm start»: la porta in fondo il PC, anche se intanto la pagina si chiude.
            passi = [{"comando": str(p.get("comando") or ""), "prepara": p.get("prepara") is True}
                     for p in (body.get("passi") if isinstance(body.get("passi"), list) else []) if isinstance(p, dict)]
            comando = str(body.get("comando") or "").strip()
            no = await _comando_scritto({"comando": " && ".join([comando, *(p["comando"] for p in passi)])})   # si guarda tutta insieme
            if isinstance(no, JSONResponse):
                return no
            a |= {"comando": comando, "passi": passi, "di": "utente", "git_ok": True, "attesa": 0,
                  "scheda": str(body.get("scheda") or "")[:40], "prepara": body.get("prepara") is True, "pronta": body.get("pronta") is True}   # «activate», «set X=…»: vedi attivita.Attivita
            if not collegamento_pc.sa_attivita(user, luogo["pc"]):   # Jack di prima su quel PC: come una volta, tutto alla fine
                esito = await collegamento_pc.chiedi(user, luogo["pc"], "comando", {**base, "comando": comando, "secondi": 120, "git_ok": True}, attesa=140)
                if not esito.get("ok"):
                    return _esito_pc(esito, _VECCHIO)
                testa, _, resto = str(esito.get("testo") or "").partition("\n")
                com_e_finito = re.match(r"Codice di uscita (-?\d+)", testa)
                return await _usata(user, pid, body, {"ok": True, "n": 0, "accesa": False, "codice": int(com_e_finito[1]) if com_e_finito else 1,
                                                      "testo": resto if com_e_finito else f"{testa}\n{resto}"})
    else:
        return JSONResponse({"error": "Azione non valida."}, status_code=400)
    esito = await collegamento_pc.chiedi(user, luogo["pc"], azione, a, attesa=30 if azione.startswith("attivita_") else 140)
    if esito.get("ok") and azione in ("scrivi", "comando", "avvia", "attivita_avvia"):
        esito = await _usata(user, pid, body, esito)
    return _esito_pc(esito, _VECCHIO)


async def _manda_codice_accesso(agente) -> None:
    with contextlib.suppress(Exception):
        codice = await asyncio.to_thread(collegamento_pc.codice_accesso, agente.utente, agente.pc_id)
        await agente.manda({"tipo": "codice_accesso", "codice": codice})


_TROPPI_FILI = "Hai già troppi computer collegati insieme a Jack: chiudilo su uno e riprova."


async def _filo_accesso(ws: WebSocket, ciao: dict, filo: argini.Filo) -> None:
    """Il filo col servizio dell'accesso da lontano: puo' solo rispondere (com'e' la schermata, PIN scritto)."""
    pc_id = str(ciao.get("pc_id") or "")
    if not _PC_ID.fullmatch(pc_id):
        await ws.send_text(json.dumps({"ok": False, "definitivo": True, "errore": "PC non riconosciuto."}))
        return
    try:
        utente = await asyncio.to_thread(collegamento_pc.riconosci_accesso, str(ciao.get("codice") or ""), pc_id)
    except Exception:  # noqa: BLE001 - database che non risponde: il servizio riprova
        await ws.send_text(json.dumps({"ok": False, "errore": "Jack online non risponde: riprovo…"}))
        return
    if not utente:
        await ws.send_text(json.dumps({"ok": False, "definitivo": True, "errore": "Codice dell'accesso da lontano non "
                                       "più valido: riaccendilo dal menu di Jack vicino all'orologio."}))
        return
    if not await asyncio.to_thread(porta.puo_entrare, utente):  # non definitivo: quando Jack apre il PC torna da solo
        await ws.send_text(json.dumps({"ok": False, "errore": sito_chiuso.NON_ANCORA}))
        return
    if not piani.ammette(utente, "jack_code"):
        await ws.send_text(json.dumps({"ok": False, "definitivo": True, "errore": piani.messaggio_blocco("jack_code", utente)}))
        return
    if not filo.conosciuto(utente, largo=False):  # risponde solo con poche righe
        await ws.send_text(json.dumps({"ok": False, "errore": _TROPPI_FILI}))
        return
    agente = collegamento_pc.registra_accesso(utente, pc_id, ws, str(ciao.get("versione") or "")[:20])
    try:
        await ws.send_text(json.dumps({"ok": True}))
        while True:
            dati = None   # il messaggio di prima non resta in memoria mentre si aspetta il prossimo
            try:
                dati = await filo.prossimo(ws)
            except ValueError:
                continue
            if isinstance(dati, dict) and dati.get("tipo") == "esito":
                collegamento_pc.ricevuto(agente, dati)
    finally:
        collegamento_pc.togli_accesso(agente)


@router.websocket("/ws/pc")
async def ws_pc(ws: WebSocket):
    """Il filo con un PC: il primo messaggio porta il codice, poi arrivano gli esiti."""
    filo = argini.Filo(ws.scope.get("jack_filo"), _indirizzo_client(ws))
    if not filo.entra():
        await ws.close()
        return
    agente = None
    try:
        await ws.accept()
        ciao = await asyncio.wait_for(filo.prossimo(ws), 30)
        if not isinstance(ciao, dict):
            ciao = {}
        if ciao.get("ruolo") == "accesso":  # il servizio dell'accesso da lontano (app/pc_accesso.py)
            await _filo_accesso(ws, ciao, filo)
            return
        codice_pc = str(ciao.get("codice") or "")
        pc_id = str(ciao.get("pc_id") or "")
        pc_buono = bool(_PC_ID.fullmatch(pc_id))
        try:
            # Ogni PC ha il suo codice: si guarda se vale per QUESTO computer (e se e' stato scollegato per sempre).
            utente, tipo_codice = await asyncio.to_thread(collegamento_pc.riconosci, codice_pc, pc_id if pc_buono else "")
        except Exception as exc:  # noqa: BLE001 - database che non risponde: non e' un «no» definitivo, il PC riprova da solo
            print(f"[pc] codice non controllato: {exc.__class__.__name__}", file=sys.stderr)
            await ws.send_text(json.dumps({"ok": False, "errore": "Jack online non risponde: riprovo…"}))
            return
        if not utente:
            if pc_buono:  # e' acceso, solo da ricollegare: l'elenco dei PC non deve dire «spento». Prima del «no»: poi il PC chiude il filo
                with contextlib.suppress(Exception):
                    await asyncio.to_thread(collegamento_pc.codice_rifiutato, codice_pc, pc_id)
            await ws.send_text(json.dumps({"ok": False, "definitivo": True, "errore": "Codice di collegamento non più "
                                           "valido: collega di nuovo il PC da Jack Code."}))
            return
        if not await asyncio.to_thread(porta.puo_entrare, utente):  # non definitivo: quando Jack apre il PC torna da solo
            await ws.send_text(json.dumps({"ok": False, "errore": sito_chiuso.NON_ANCORA}))
            return
        if not piani.ammette(utente, "jack_code"):
            await ws.send_text(json.dumps({"ok": False, "definitivo": True, "errore": piani.messaggio_blocco("jack_code", utente)}))
            return
        if not pc_buono:
            await ws.send_text(json.dumps({"ok": False, "definitivo": True, "errore": "PC non riconosciuto."}))
            return
        if not filo.conosciuto(utente):
            await ws.send_text(json.dumps({"ok": False, "errore": _TROPPI_FILI}))
            return
        sistema = str(ciao.get("sistema") or "")[:60]
        versione = str(ciao.get("versione") or "")[:20]
        pausa = ciao.get("pausa") if isinstance(ciao.get("pausa"), bool) else None
        voce = await asyncio.to_thread(lambda: collegamento_pc.accogli(
            utente, pc_id, sistema, pausa, revocato=tipo_codice == "revocato", suo=tipo_codice == "suo", versione=versione))
        await ws.send_text(json.dumps({"ok": True, "nome": voce["nome"], "pausa": voce["pausa"]}))
        if voce["tolto"]:  # scollegato per sempre (mentre era spento, o con un codice che non vale piu')
            await ws.send_text(json.dumps({"tipo": "scollega"}))
            return
        # Il codice del periodo nuovo, o quello tutto suo se ne ha ancora uno di prima: il PC lo salva.
        nuovo = await asyncio.to_thread(collegamento_pc.codice_da_mandare, utente, pc_id, codice_pc)
        if nuovo:
            await ws.send_text(json.dumps({"tipo": "codice", "codice": nuovo}))
        agente = collegamento_pc.registra(utente, pc_id, voce["nome"], sistema, ws, str(ciao.get("host") or "")[:60],
                                          voce["pausa"], versione)
        if not voce["pausa"]:
            asyncio.get_running_loop().run_in_executor(None, collegamento_pc.avvisa_se_sospesa, utente, pc_id, voce["nome"])
        veglie = asyncio.create_task(veglia.riprendi(utente, pc_id))  # noqa: F841 - i programmi rimasti accesi
        if ciao.get("vuole_accesso") is True:  # «Accesso da lontano» acceso su quel PC: il codice per il suo servizio
            await _manda_codice_accesso(agente)
        while True:
            dati = None   # il messaggio di prima non resta in memoria mentre si aspetta il prossimo
            try:
                dati = await filo.prossimo(ws)
            except ValueError:
                continue
            if not isinstance(dati, dict):
                continue
            if dati.get("tipo") == "esito":
                collegamento_pc.ricevuto(agente, dati)
            elif dati.get("tipo") == "pausa":  # dal menu vicino all'orologio o dall'app sul PC
                with contextlib.suppress(collegamento_pc.ErroreCollegamento):
                    await collegamento_pc.metti_pausa(utente, pc_id, dati.get("valore") is True, dal_pc=True)
            elif dati.get("tipo") == "dimentica":
                await collegamento_pc.dimentica(utente, pc_id)
                return
            elif dati.get("tipo") == "vuole_accesso":
                await _manda_codice_accesso(agente)
            elif dati.get("tipo") == "rete":  # le sue schede di rete: per accenderlo da lontano (Wake-on-LAN)
                with contextlib.suppress(Exception):
                    await asyncio.to_thread(collegamento_pc.salva_rete, utente, pc_id, dati.get("rete"))
    except (WebSocketDisconnect, asyncio.TimeoutError, ValueError, RuntimeError):
        pass
    finally:
        if agente:
            collegamento_pc.togli(agente)
        filo.esce()
        with contextlib.suppress(Exception):
            await ws.close()


# --- Jack Code: file dei progetti di codice ----------------------------------------
# Tutto gira nel browser di chi usa Jack Code: il server tiene solo i file (testo).


def _progetto_codice(request: Request, pid: str) -> tuple[str | None, JSONResponse | None]:
    user = _require_user(request)
    if not user:
        return None, JSONResponse({"error": "non autenticato"}, status_code=401)
    if not piani.ammette(user, "jack_code"):
        return None, JSONResponse({"error": piani.messaggio_blocco("jack_code", user), "piano_richiesto": "plus"},
                                  status_code=402)
    p = storage.ottieni_progetto(user, pid)
    if not p or not _e_codice(user, p):
        return None, JSONResponse({"error": "progetto non trovato"}, status_code=404)
    if p.get("locked") and not auth.pin_sbloccato(request, user):
        return None, JSONResponse(_ERRORE_PIN, status_code=423)
    return user, None


def _errore_codice(exc: Exception) -> JSONResponse:
    dati = getattr(exc, "dati", None) or {}
    if dati.get("conflitto"):
        return JSONResponse({"error": str(exc), **{k: dati[k] for k in _CONFLITTO if k in dati}}, status_code=409)
    return JSONResponse({"error": str(exc)}, status_code=400)


@router.get("/api/codice/{pid}/file")
def api_codice_elenco(request: Request, pid: str, percorso: str = ""):
    """Senza percorso: l'elenco dei file. Con percorso: il contenuto di quel file."""
    user, errore = _progetto_codice(request, pid)
    if errore:
        return errore
    try:
        if percorso:
            testo = codice.leggi(user, pid, percorso)
            return {"percorso": codice.normalizza(percorso), "contenuto": testo, "impronta": insieme.impronta(testo)}
        return {"file": codice.elenca(user, pid)}
    except codice.ErroreCodice as exc:
        return _errore_codice(exc)


@router.get("/api/codice/{pid}/tutti")
def api_codice_tutti(request: Request, pid: str):
    """Tutti i file con il contenuto: servono all'anteprima, che li unisce nel browser."""
    user, errore = _progetto_codice(request, pid)
    if errore:
        return errore
    try:
        file = codice.tutti(user, pid)
        return {"file": file, "impronte": {p: insieme.impronta(t) for p, t in file.items()}}
    except codice.ErroreCodice as exc:
        return _errore_codice(exc)


@router.put("/api/codice/{pid}/file")
async def api_codice_scrivi(request: Request, pid: str):
    user, errore = _progetto_codice(request, pid)
    if errore:
        return errore
    body = await _corpo_json(request)
    try:
        if body.get("rinomina_da"):
            nuovo = await run_in_threadpool(codice.rinomina, user, pid, str(body["rinomina_da"]), str(body.get("percorso") or ""))
            return {"percorso": nuovo}
        return await _usata(user, pid, body, await run_in_threadpool(functools.partial(
            codice.scrivi, user, pid, str(body.get("percorso") or ""), body.get("contenuto", ""),
            insieme.Chi(insieme.editor_di(_chat_della_pagina(body))), **_da_editor(body))))
    except codice.ErroreCodice as exc:
        return _errore_codice(exc)


@router.delete("/api/codice/{pid}/file")
def api_codice_elimina(request: Request, pid: str, percorso: str = ""):
    user, errore = _progetto_codice(request, pid)
    if errore:
        return errore
    try:
        codice.elimina(user, pid, percorso)
        return {"ok": True}
    except codice.ErroreCodice as exc:
        return _errore_codice(exc)


@router.get("/api/codice/{pid}/zip")
def api_codice_zip(request: Request, pid: str):
    user, errore = _progetto_codice(request, pid)
    if errore:
        return errore
    p = storage.ottieni_progetto(user, pid) or {}
    nome = re.sub(r"[^A-Za-z0-9_-]+", "-", p.get("name") or "progetto").strip("-") or "progetto"
    try:
        dati = codice.zip_progetto(user, pid)
    except codice.ErroreCodice as exc:
        return _errore_codice(exc)
    return Response(dati, media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="{nome}.zip"'})
