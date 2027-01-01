"""Memoria, esportazione dei dati, cancellazione delle chat, email dell'utente."""
from __future__ import annotations

import asyncio
import time
from fastapi import APIRouter, BackgroundTasks, Request
from fastapi.responses import JSONResponse, StreamingResponse

from . import abilita, ai_router, argini, auth, backup, collegamento_pc, config, email_sender, email_temporanee, memoria, sono_io, storage, users
from .rotte_accesso import _ULTIMO_INVIO, _codice_email, _controlla_password, _manda_conferma
from .web_comune import _corpo_json, _require_user

router = APIRouter()


@router.get("/api/memoria")
def api_memoria(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {
        "fatti": [_vista_fatto(f) for f in memoria.elenca_fatti(ai_router._chiave_memoria(user))],
        "categorie": [{"id": k, "nome": v} for k, v in memoria.CATEGORIE.items()],
        "abilita": [{"id": a["nome"], "testo": a.get("cosa") or a["nome"]} for a in reversed(abilita.tutte(user))],
    }


@router.delete("/api/abilita/{nome}")
def api_dimentica_abilita(request: Request, nome: str):
    """Una cosa che Jack ha imparato a fare (abilita.py), tolta dalle Impostazioni."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not abilita.dimentica(user, nome):
        return JSONResponse({"error": "informazione non trovata"}, status_code=404)
    return {"ok": True}


def _vista_fatto(f: dict) -> dict:
    return {"id": f["id"], "testo": f["testo"], "categoria": f.get("categoria", "altro"), "created_at": f.get("created_at")}


@router.delete("/api/memoria/{fatto_id}")
def api_elimina_fatto(request: Request, fatto_id: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not memoria.elimina_fatto(ai_router._chiave_memoria(user), fatto_id):
        return JSONResponse({"error": "informazione non trovata"}, status_code=404)
    return {"ok": True}


@router.post("/api/memoria")
async def api_aggiungi_fatto(request: Request):
    """Un ricordo scritto a mano dall'utente in Impostazioni > Memoria."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    corpo = await _corpo_json(request)
    testo = " ".join(str(corpo.get("testo") or "").split())
    if not testo:
        return JSONResponse({"error": "Scrivi cosa deve ricordare."}, status_code=400)
    if len(testo) > 300:
        return JSONResponse({"error": "Al massimo 300 caratteri."}, status_code=400)
    chiave = ai_router._chiave_memoria(user)
    if memoria.esiste_gia(chiave, testo):
        return JSONResponse({"error": "Lo sa già."}, status_code=409)
    if len(memoria.elenca_fatti(chiave)) >= memoria.MAX_RICORDI:
        return JSONResponse({"error": "La memoria è piena: togli qualche ricordo che non serve più."}, status_code=400)
    f = memoria.salva_fatto(chiave, testo, corpo.get("categoria"))
    return {"fatto": _vista_fatto(f)}


@router.patch("/api/memoria/{fatto_id}")
async def api_modifica_fatto(request: Request, fatto_id: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    corpo = await _corpo_json(request)
    testo = " ".join(str(corpo.get("testo") or "").split())
    if not testo:
        return JSONResponse({"error": "Il ricordo non può essere vuoto: per toglierlo usa la ×."}, status_code=400)
    if len(testo) > 300:
        return JSONResponse({"error": "Al massimo 300 caratteri."}, status_code=400)
    f = memoria.modifica_fatto(ai_router._chiave_memoria(user), fatto_id, testo, corpo.get("categoria"))
    if not f:
        return JSONResponse({"error": "informazione non trovata"}, status_code=404)
    return {"fatto": _vista_fatto(f)}


@router.post("/api/memoria/cancella-tutto")
async def api_cancella_memoria(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    errore = await asyncio.to_thread(_controlla_password, user, body.get("password") or "", request)  # lenta apposta
    if errore:
        return errore
    await asyncio.to_thread(abilita.dimentica, user)
    return {"eliminate": await asyncio.to_thread(memoria.elimina_tutti, ai_router._chiave_memoria(user))}


@router.get("/api/esporta")
def api_esporta(request: Request):
    """Scarica tutti i dati dell'utente in un file JSON. Le chat protette dal PIN
    entrano solo se il PIN e' stato inserito."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    try:
        dati = argini.SulDisco(user)
        backup.scrivi_dati(user, auth.pin_sbloccato(request, user), dati)
    except argini.TroppoGrande as exc:
        return JSONResponse({"error": f"Il file con i tuoi dati {exc}"}, status_code=503)
    return StreamingResponse(dati.pezzi(), media_type="application/json", headers={
        "Content-Length": str(dati.peso), "Content-Disposition": 'attachment; filename="jack-i-miei-dati.json"'})


@router.post("/api/cancella-chat")
async def api_cancella_chat(request: Request, background_tasks: BackgroundTasks):
    """Elimina tutte le chat dell'utente (non i progetti). Chiede la password. Le chat
    protette dal PIN si eliminano solo se sbloccate."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    errore = await asyncio.to_thread(_controlla_password, user, body.get("password") or "", request)  # lenta apposta
    if errore:
        return errore
    sbloccato = auth.pin_sbloccato(request, user)
    return await asyncio.to_thread(_cancella_le_chat, user, sbloccato, background_tasks)  # tante scritture: non nel ciclo di tutti


def _cancella_le_chat(user: str, sbloccato: bool, background_tasks: BackgroundTasks) -> dict:
    protette = storage.conv_bloccate(user)
    tutte = storage.elenca_conversazioni(user)
    via = [c for c in tutte if sbloccato or c["id"] not in protette]
    background_tasks.add_task(collegamento_pc.eliminate, user, collegamento_pc.sessioni_di(user, via))
    for c in via:
        storage.elimina_conversazione(user, c["id"])
    return {"eliminate": len(via), "saltate": len(tutte) - len(via)}


@router.post("/api/mia-email")
async def api_mia_email(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    email = str(body.get("email") or "").strip().lower()
    if not users.email_valida(email):
        return JSONResponse({"error": "Indirizzo email non valido."}, status_code=400)
    if email_temporanee.e_temporanea(email):
        return JSONResponse({"error": email_temporanee.MESSAGGIO}, status_code=400)
    attuale = ((users.ottieni_utente(user) or {}).get("email") or "").lower()
    if email == attuale:
        return {"ok": True, "in_attesa": False}
    if not attuale and (no := await sono_io.manca(sul_pc=False)):  # la prima email la mette chi e' gia' di casa: e' li' che poi si chiede «sei tu?»
        return JSONResponse({"error": no}, status_code=403)
    altro = users.trova_da_email(email)
    if altro and altro["username"] != user:
        return JSONResponse({"error": "Questa email è già usata da un altro account."}, status_code=409)
    if not email_sender.servizio_configurato():
        if config.SERVER_PUBBLICO:  # sul server mai un'email cambiata senza conferma
            return JSONResponse({"error": "Non riesco a mandare email in questo momento: riprova più tardi."}, status_code=503)
        users.imposta_email(user, email)  # Jack sul proprio PC: nessun link da mandare
        return {"ok": True, "in_attesa": False}
    if time.time() - _ULTIMO_INVIO.get(email, 0) < 60:
        return JSONResponse({"error": "Aspetta un minuto prima di chiedere un altro link."}, status_code=429)
    # Prima il codice alla email di adesso (e' davvero lui?), poi il link a quella nuova (e' davvero sua?).
    errore = await _codice_email(user, "email", body.get("codice"))
    if errore:
        return errore
    try:
        await _manda_conferma(request, user, email, cambio=True)
    except email_sender.EmailError as exc:
        print(f"[email] link per la nuova email non inviato: {exc}", flush=True)  # i dettagli solo nei log
        return JSONResponse({"error": "Il link non è partito: riprova tra qualche minuto."}, status_code=503)
    return {"ok": True, "in_attesa": True,
            "messaggio": f"Ti abbiamo mandato un link a {email}: l'email cambia quando lo apri."}
