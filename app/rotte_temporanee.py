"""Le chat temporanee (temporanee.py): chiuderle, tenerne un pezzo, rimandare i loro file. Scriverci passa da /api/chat come sempre."""
from __future__ import annotations

import asyncio

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from . import argini, auth, diretta, media, storage, temporanee
from .web_comune import _corpo_json, _require_user

router = APIRouter()


def _non_autenticato() -> JSONResponse:
    return JSONResponse({"error": "non autenticato"}, status_code=401)


@router.post("/api/temporanee/chiudi")
async def api_chiudi(request: Request):
    """{chat: [numeri]}: chiuse o scadute sul dispositivo. Se Jack ci sta ancora lavorando si ferma, e quello che ha scritto si perde."""
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    from .rotte_chat import _INVII

    chat = (await _corpo_json(request)).get("chat")
    chiuse = [c for c in (chat if isinstance(chat, list) else [])[:50] if temporanee.valida(c)]
    for utente, lavoro, ctx in list(_INVII.values()):
        if utente == user and ctx.get("conv_id") in chiuse and not lavoro.done():
            ctx["salvato"] = True   # niente da conservare
            lavoro.cancel()
    for c in chiuse:
        temporanee.dimentica(user, c)
        diretta.vista(user, c)
    return {"ok": True}


@router.post("/api/temporanee/mancano")
async def api_mancano(request: Request):
    """{chat, file: [numeri]}: quali file di questa chat il server ha gia' dimenticato, e il dispositivo deve rimandare."""
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    corpo = await _corpo_json(request)
    file = corpo.get("file")
    return {"mancano": temporanee.quali_mancano(user, str(corpo.get("chat") or ""), file if isinstance(file, list) else [])}


@router.put("/api/temporanee/file/{conv_id}/{nome}")
async def api_rimanda_file(request: Request, conv_id: str, nome: str):
    """Un file della chat che torna dal dispositivo: serve solo a Jack per rileggerlo, e tra poco sparisce di nuovo."""
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    fid, _, est = nome.partition(".")
    if not temporanee.valida(conv_id) or not est.isalnum() or not temporanee.apri(user, conv_id, None):
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    dati = await request.body()
    try:
        temporanee.metti_file(user, media.tipo_di(nome), dati, conv_id, fid)
    except temporanee.Troppo as exc:
        return JSONResponse({"error": str(exc)}, status_code=413)
    return {"ok": True}


def _tieni(user: str, messaggi: list[dict], titolo: str, dove: str, progetto: str) -> dict:
    """I messaggi scelti in una chat normale: una nuova, o `dove`. I loro file passano dalla memoria a dove stanno quelli di tutti."""
    if not dove:
        dove = storage.crea_conversazione(user, progetto or None)["id"]
        if titolo:
            storage.aggiorna_titolo_automatico(dove, titolo)
    persi, nuovi = 0, {}
    for m in messaggi:
        testo = m["content"]
        for url in media.indirizzi_in(testo):
            fid = url.rsplit("/", 1)[-1].split(".")[0]
            suo = temporanee.file(fid, user)
            if suo and url not in nuovi:
                try:
                    nuovi[url] = media.salva_media(user, suo["tipo"], suo["dati"])
                    if suo["testo"]:
                        media.salva_testo(user, nuovi[url], suo["testo"])
                except (argini.TroppoGrande, ValueError):
                    persi += url not in nuovi
            if url in nuovi:
                testo = testo.replace(url, nuovi[url])
            elif not suo and not media.proprietario_ok(url, user):
                persi += 1
        storage.salva_messaggio(dove, m["role"], testo, None, m["extra"])
    return {"id": dove, "file_persi": persi}


@router.post("/api/temporanee/tieni")
async def api_tieni(request: Request):
    """{messaggi, titolo, dove, progetto}: quello che l'utente vuole tenere diventa una chat normale (o si aggiunge a `dove`)."""
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    corpo = await _corpo_json(request)
    grezzi = corpo.get("messaggi")
    messaggi = [x for m in (grezzi if isinstance(grezzi, list) else [])[:temporanee.MASSIMO_MESSAGGI] if (x := temporanee._messaggio(m))]
    if not messaggi:
        return JSONResponse({"error": "Non c'è niente da tenere."}, status_code=400)
    if await asyncio.to_thread(argini.NEL_DATABASE.basta, user, sum(len(m["content"].encode()) for m in messaggi)):
        return JSONResponse({"error": argini.NEL_DATABASE.perche}, status_code=429)
    dove, progetto = str(corpo.get("dove") or ""), str(corpo.get("progetto") or "")
    if dove:
        if temporanee.e_temporanea(dove) or not await asyncio.to_thread(storage.ottieni_conversazione, user, dove):
            return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
        if await asyncio.to_thread(storage.conversazione_bloccata, user, dove) and not auth.pin_sbloccato(request, user):
            return JSONResponse({"error": "Chat o progetto bloccato: inserisci il PIN per aprirlo.", "bloccata": True}, status_code=423)
    if progetto and not await asyncio.to_thread(storage.ottieni_progetto, user, progetto):
        progetto = ""
    esito = await asyncio.to_thread(_tieni, user, messaggi, " ".join(str(corpo.get("titolo") or "").split())[:48], dove, progetto)
    argini.NEL_DATABASE.somma(sum(len(m["content"].encode()) for m in messaggi), user)
    diretta.elenco(user)
    if dove:
        diretta.cambiata(user, dove)
    return esito
