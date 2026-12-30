"""La pagina di un progetto: file, memoria, di cosa si tratta e quello che Jack ha trovato (progetti_vivi.py, progetti_controllo.py)."""
from __future__ import annotations

import asyncio
import contextlib

from fastapi import APIRouter, File, Form, Request, UploadFile
from fastapi.responses import JSONResponse

from . import allegati, attachments, auth, media, piani, preferenze, progetti_controllo as controllo, progetti_nascita as nascita, progetti_rientro as rientro, progetti_scadenze as scadenze, progetti_vivi as vivi, storage
from .rotte_chat import _in_memoria, _riferimenti_allegati
from .rotte_conversazioni import _ERRORE_PIN, _e_codice
from .web_comune import _corpo_json, _require_user

router = APIRouter()


def _errore(testo: str, stato: int = 400) -> JSONResponse:
    return JSONResponse({"error": testo}, status_code=stato)


async def _mio(request: Request, pid: str) -> tuple[str, dict | None, JSONResponse | None]:
    """(utente, progetto, errore): il progetto e' suo, non e' di codice e, se ha il PIN, e' sbloccato."""
    user = _require_user(request)
    if not user:
        return "", None, _errore("non autenticato", 401)
    p = await asyncio.to_thread(storage.ottieni_progetto, user, pid)
    if not p or await asyncio.to_thread(_e_codice, user, p):
        return user, None, _errore("progetto non trovato", 404)
    if p.get("locked") and not await asyncio.to_thread(auth.pin_sbloccato, request, user):
        return user, None, JSONResponse(_ERRORE_PIN, status_code=423)
    return user, p, None


async def _vista(user: str, p: dict, apre: bool = False) -> dict:
    lavora = controllo.al_lavoro(p["id"])  # prima di leggere: se finisse intanto, la pagina avrebbe le cose vecchie con scritto «ho finito», e non chiederebbe piu'
    cambiato = await asyncio.to_thread(rientro.guarda, p["id"], apre)
    nome = (await asyncio.to_thread(storage.ottieni_progetto, user, p["id"]) or p)["name"]  # puo' averlo appena scelto Jack
    return {**await asyncio.to_thread(vivi.vista, user, p["id"]), "nome": nome, "rientro": cambiato, "al_lavoro": lavora, "esito": controllo.esito(p["id"])}


def _lingua(user: str) -> str:
    codice = preferenze.ottieni(user).get("lingua_app") or "it"
    return codice if codice in preferenze.LINGUE else "it"


@router.post("/api/projects/nasce")
async def api_progetto_nasce(request: Request):
    """Un progetto da una frase. Torna subito: nome, tappe e primo passo arrivano mentre la pagina e' gia' aperta."""
    user = _require_user(request)
    if not user:
        return _errore("non autenticato", 401)
    body = await _corpo_json(request)
    frase, nome = str(body.get("frase") or "").strip(), str(body.get("name") or "").strip()
    if len(frase) < 4:
        return _errore("Racconta in una frase cosa vuoi fare.")
    lingua = await asyncio.to_thread(_lingua, user)
    p = await asyncio.to_thread(nascita.crea, user, frase, nome, str(body.get("instructions") or "").strip()[:4000], lingua)
    nascita.avvia(user, p, not nome, lingua)
    return {"id": p["id"], "name": p["name"], "tipo": "chat"}


@router.get("/api/projects/{pid}/vivo")
async def api_progetto_vivo(request: Request, pid: str, guarda: int = 0):
    """guarda=1: la pagina si e' appena aperta. Se nel progetto c'e' qualcosa di nuovo, Jack lo controlla intanto che la persona legge."""
    user, p, errore = await _mio(request, pid)
    if errore:
        return errore
    if guarda and not controllo.al_lavoro(pid):
        dati = await asyncio.to_thread(vivi.leggi, pid)
        if await asyncio.to_thread(controllo.serve, user, p, dati) and await asyncio.to_thread(controllo.resta, user):
            controllo.avvia(user, p, await asyncio.to_thread(_lingua, user))
    return await _vista(user, p, bool(guarda))


@router.delete("/api/projects/{pid}/rientro")
async def api_progetto_rientro(request: Request, pid: str):
    """«Da quando manchi»: letto."""
    user, p, errore = await _mio(request, pid)
    if errore:
        return errore
    await asyncio.to_thread(rientro.chiudi, pid)
    return await _vista(user, p)


@router.post("/api/projects/{pid}/controlla")
async def api_progetto_controlla(request: Request, pid: str):
    user, p, errore = await _mio(request, pid)
    if errore:
        return errore
    controllo.avvia(user, p, await asyncio.to_thread(_lingua, user), a_mano=True)
    return await _vista(user, p)


@router.post("/api/projects/{pid}/file")
async def api_progetto_file(request: Request, pid: str, file: list[UploadFile] = File(default=[]), allegati_caricati: str = Form("", alias="allegati")):
    """Un file nel progetto (la pagina ne manda uno per volta): dentro la richiesta, o gia' caricato nell'archivio (allegati)."""
    user, p, errore = await _mio(request, pid)
    if errore:
        return errore
    riferimenti = _riferimenti_allegati(allegati_caricati)
    if len(file) + len(riferimenti) != 1:
        return _errore("Un file per volta.")
    nome = riferimenti[0]["nome"] if riferimenti else (file[0].filename or "file")
    genere = piani.genere_allegato(allegati.tipo_da(nome, "" if riferimenti else file[0].content_type or ""), nome)
    url = ""
    try:
        await asyncio.to_thread(vivi.posto_per, user, pid, 1)
        if genere == "video":
            raise vivi.Errore("I video in un progetto non ci stanno: mandalo in una sua chat.")
        letti = await allegati.leggi(user, await _in_memoria(user, file), riferimenti)
        url = media.indirizzi_in(letti.marcatori[0])[0]
        testo, da = await asyncio.to_thread(media.leggi_testo, url) or "", "file"
        if not testo.strip() and letti.foto:  # una foto, o un PDF fatto di foto: cosa c'e' scritto lo legge un'AI
            from . import ai_router
            testo, da = await ai_router.leggi_nelle_foto([attachments.image_to_data_url(d, t) for d, t in letti.foto[:4]]), "foto"
            if testo:
                await asyncio.to_thread(media.salva_testo, user, url, testo)
        voce = {"url": url, "nome": allegati.nome_marcatore(nome), "tipo": genere, "testo": testo, "da": da}
        await asyncio.to_thread(vivi.aggiungi_file, user, pid, [voce])
    except Exception as exc:
        for u in [url] if url else [r["url"] for r in riferimenti if media.e_archivio(r["url"])]:  # non resta un file che nessuno vede
            if await asyncio.to_thread(media.proprietario_ok, u, user):
                with contextlib.suppress(Exception):
                    await asyncio.to_thread(media.elimina_media, user, [u])
        if isinstance(exc, (vivi.Errore, allegati.ErroreAllegati)):
            return _errore(str(exc), getattr(exc, "stato", 400))
        raise
    return await _vista(user, p)


@router.delete("/api/projects/{pid}/file/{fid}")
async def api_progetto_togli_file(request: Request, pid: str, fid: str):
    user, p, errore = await _mio(request, pid)
    if errore:
        return errore
    await asyncio.to_thread(vivi.togli_file, user, pid, fid)
    return await _vista(user, p)


@router.post("/api/projects/{pid}/memoria")
async def api_progetto_ricorda(request: Request, pid: str):
    user, p, errore = await _mio(request, pid)
    if errore:
        return errore
    testo = str((await _corpo_json(request)).get("testo") or "").strip()
    if not testo:
        return _errore("Scrivi cosa deve ricordare Jack.")
    try:
        await asyncio.to_thread(vivi.ricorda, pid, [testo], "tu")
    except vivi.MemoriaPiena:
        return _errore("La memoria di questo progetto è piena: togli qualcosa e riprova.")
    return await _vista(user, p)


@router.delete("/api/projects/{pid}/memoria/{mid}")
async def api_progetto_dimentica(request: Request, pid: str, mid: str):
    user, p, errore = await _mio(request, pid)
    if errore:
        return errore
    await asyncio.to_thread(vivi.dimentica, pid, mid)
    return await _vista(user, p)


@router.post("/api/projects/{pid}/trovati/{xid}/va-bene")
async def api_progetto_va_bene(request: Request, pid: str, xid: str):
    user, p, errore = await _mio(request, pid)
    if errore:
        return errore
    await asyncio.to_thread(controllo.va_bene_cosi, pid, xid)
    return await _vista(user, p)


@router.post("/api/projects/{pid}/scadenze/{sid}/fatta")
async def api_progetto_scadenza(request: Request, pid: str, sid: str):
    user, p, errore = await _mio(request, pid)
    if errore:
        return errore
    await asyncio.to_thread(scadenze.fatta, user, pid, sid)
    return await _vista(user, p)


@router.patch("/api/projects/{pid}/trovati/{xid}/pronto")
async def api_progetto_pronto(request: Request, pid: str, xid: str):
    user, p, errore = await _mio(request, pid)
    if errore:
        return errore
    testo = str((await _corpo_json(request)).get("testo") or "").strip()
    if testo:
        await asyncio.to_thread(controllo.scrivi_pronto, pid, xid, testo)
    return {"ok": True}


@router.patch("/api/projects/{pid}/vivo")
async def api_progetto_cambia(request: Request, pid: str):
    """separato: sì o no. cosa: «di cosa si tratta» scritto dalla persona ('' = torna a scriverlo Jack)."""
    user, p, errore = await _mio(request, pid)
    if errore:
        return errore
    body = await _corpo_json(request)
    if "separato" in body:
        await asyncio.to_thread(vivi._separa, user, pid, bool(body["separato"]))
    if "cosa" in body:
        await asyncio.to_thread(vivi.scrivi_cosa, pid, str(body.get("cosa") or ""))
    return await _vista(user, p)
