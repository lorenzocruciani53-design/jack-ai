"""Voce (parla e trascrivi) e interprete."""
from __future__ import annotations

import re
import time
from datetime import datetime, timezone
from fastapi import APIRouter, File, Form, Request, UploadFile
from fastapi.responses import JSONResponse, Response

from . import attachments, preferenze, voce
from .web_comune import _corpo_json, _require_user

router = APIRouter()


# --- Conversazione vocale ---

# Limite per persona sulla voce (frasi dette e frasi ascoltate): largo per una conversazione
# normale, ma un programma che chiede a raffica non consuma la quota gratuita di tutti.
_VOCE_USO: dict[tuple[str, str], list[float]] = {}
VOCE_MAX_AL_MINUTO = 60
_VOCE_TROPPO = "Stai usando la voce molto in fretta: aspetta qualche secondo e riprova."


def _voce_troppo(user: str, tipo: str) -> bool:
    """True se `user` ha gia' fatto troppe richieste di `tipo` nell'ultimo minuto."""
    adesso = time.monotonic()
    recenti = [t for t in _VOCE_USO.get((user, tipo), ()) if adesso - t < 60]
    troppe = len(recenti) >= VOCE_MAX_AL_MINUTO
    if not troppe:
        recenti.append(adesso)
    _VOCE_USO[(user, tipo)] = recenti
    return troppe


@router.get("/api/voce/voci")
def api_voci(request: Request):
    if not _require_user(request):
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"voci": voce.VOCI}


# --- Interprete a tavola (app/interprete.py, static/interprete.js): traduce e lo dice nella lingua dell'altro ---
@router.get("/api/interprete/lingue")
async def api_interprete_lingue(request: Request):
    from . import interprete
    if not _require_user(request):
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"lingue": interprete.elenco()}


@router.post("/api/interprete/traduci")
async def api_interprete_traduci(request: Request):
    from . import interprete
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    if not interprete.conta(user):
        return JSONResponse({"error": "Per oggi l'interprete ha tradotto tantissimo: riprende domani."}, status_code=429)
    try:
        tradotto = await interprete.traduci(str(body.get("testo") or ""), str(body.get("da") or ""), str(body.get("a") or ""))
    except interprete.ErroreInterprete as exc:
        return JSONResponse({"error": str(exc)}, status_code=400 if "Lingua" in str(exc) or "sentito" in str(exc) else 503)
    return {"traduzione": tradotto}


@router.post("/api/interprete/parla")
async def api_interprete_parla(request: Request):
    from . import interprete
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if _voce_troppo(user, "parla"):
        return JSONResponse({"error": _VOCE_TROPPO}, status_code=429)
    body = await _corpo_json(request)
    try:
        audio = await interprete.parla(str(body.get("testo") or ""), str(body.get("lingua") or ""))
    except interprete.ErroreInterprete as exc:
        return JSONResponse({"error": str(exc)}, status_code=503)
    return Response(content=audio, media_type="audio/mpeg", headers={"Cache-Control": "no-store"})


@router.post("/api/voce/parla")
async def api_voce_parla(request: Request):
    """Mp3 con la voce scelta dall'utente (o quella indicata, per l'anteprima)."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if _voce_troppo(user, "parla"):
        return JSONResponse({"error": _VOCE_TROPPO}, status_code=429)
    body = await _corpo_json(request)
    # La voce arriva dall'app: leggere le preferenze a ogni frase rallentava. Il ritmo e' sempre
    # quello naturale (la scelta della velocita' non c'e' piu').
    prefs = {} if body.get("voce") else preferenze.ottieni(user)
    try:
        audio = await voce.parla(
            str(body.get("testo") or "")[:6000],
            str(body.get("voce") or prefs.get("voce") or voce.VOCE_PREDEFINITA),
        )
    except voce.VoceError as exc:
        return JSONResponse({"error": str(exc)}, status_code=503)
    return Response(audio, media_type=voce.tipo_audio(audio), headers={"Cache-Control": "no-store"})


_RICHIAMI: dict[str, tuple[str, int]] = {}
MAX_RICHIAMI_GIORNO = 400


@router.post("/api/voce/trascrivi")
async def api_voce_trascrivi(request: Request, audio: UploadFile = File(...), lingua: str = Form("auto"), richiamo: str = Form("")):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if _voce_troppo(user, "trascrivi"):
        return JSONResponse({"error": _VOCE_TROPPO}, status_code=429)
    dati = await audio.read()
    if not dati or len(dati) > 15 * 1024 * 1024:
        return JSONResponse({"error": "Audio vuoto o troppo lungo."}, status_code=400)
    if richiamo:
        # «Ehi Jack» senza il riconoscimento del browser: frasi brevi, e non troppe al giorno
        # (il servizio gratuito di trascrizione e' lo stesso di tutto il resto).
        if len(dati) > 300 * 1024:
            return JSONResponse({"error": "Frase troppo lunga."}, status_code=400)
        oggi = datetime.now(timezone.utc).date().isoformat()
        giorno, n = _RICHIAMI.get(user, (oggi, 0))
        n = n + 1 if giorno == oggi else 1
        _RICHIAMI[user] = (oggi, n)
        if n > MAX_RICHIAMI_GIORNO:
            return JSONResponse({"error": "«Ehi Jack» ha ascoltato abbastanza per oggi: tocca il pulsante della voce."}, status_code=429)
    try:
        testo = await voce.trascrivi(dati, audio.filename or "voce.webm", lingua if re.fullmatch(r"[a-z]{2}", lingua or "") else "auto")  # l'interprete usa anche altre lingue
    except (voce.VoceError, attachments.AttachmentError) as exc:
        return JSONResponse({"error": str(exc)}, status_code=503)
    return {"testo": testo}
