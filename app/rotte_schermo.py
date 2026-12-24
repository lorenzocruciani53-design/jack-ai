"""Lo schermo del PC dal vivo nella chat del telefono, mentre Jack ci lavora (24/12/2026).

Il telefono fa POST /api/chat/schermo e riceve gli eventi (SSE) finche' Jack usa quel PC in quella chat: il PC manda solo i pezzi di schermo
cambiati (app/pc_vivo.py) e il telefono li rimette insieme (static/schermo.js). Si guarda e basta: da qui non parte nessun clic.

Chi guarda: chi e' entrato, con la chat aperta (PIN) e il «Sì, sono io» se serve; e solo mentre Jack usa lo schermo in quella chat, non un
momento di piu'. Ogni minuto e mezzo il telefono si ricollega da solo, cosi' si ricontrolla tutto.

Quanto pesa: Render da' pochi GB al mese per tutti. Un secchiello tiene la media bassa anche con un film sullo schermo, e
argini.SCHERMI e' la parte di traffico del giorno che ci puo' andare: finita quella, nella chat restano i passaggi scritti, come prima.

Eventi:
- pc   {nome}: quale computer si vede (Jack puo' passare da uno all'altro)
- vivo {n, w, h, pezzi, strada, fuori, ms, intero, nero, clic}: vedi pc_vivo.guarda
- ok   : tutto uguale, ma il collegamento c'e'
- fine {perche}: «finito» (Jack non usa piu' lo schermo), «riprendi» (ci si ricollega subito), «dopo» (il PC non risponde: si riprova
         tra poco), «basta» (per oggi s'e' visto abbastanza, o quel PC non lo sa fare), «superata» (guarda gia' da un altro collegamento)
"""
from __future__ import annotations

import asyncio
import json
import re
import time
from collections import Counter

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response, StreamingResponse

from . import ai_router, argini, collegamento_pc, sono_io
from .rotte_conversazioni import _ERRORE_PIN, _bloccata_e_chiusa
from .web_comune import _corpo_json, _require_user, _sse

router = APIRouter()

DURATA = 90          # secondi, poi il telefono si ricollega e si ricontrolla chi e'
ASPETTA = 2.5        # quanto il PC aspetta che cambi qualcosa: e' anche il battito del collegamento
RESPIRO = 0.12       # secondi, almeno, tra un'immagine e l'altra
RIPROVA = (1.5, 4)   # il PC non risponde: ogni quanti secondi, e quante volte di fila
INSIEME = 3          # quanti schermi guarda insieme una persona: telefono, tablet, e un collegamento appena caduto
GRANDE = 1000        # punti: oltre, e' aperto a tutto schermo
AL_SECONDO = {False: 16_000, True: 28_000}   # byte, in media
SCORTA = 4           # secondi di media messi da parte: il primo schermo, e quello di una finestra che si apre, arrivano subito

_APERTI: Counter[str] = Counter()


def in_uso(utente: str, chat: str) -> str:
    """Il PC di cui Jack sta usando lo schermo adesso in quella chat, «» se nessuno. L'ultimo e' quello di adesso (ai_router._usa_schermo)."""
    pcs = (ai_router.SCHERMI_IN_USO.get(utente) or {}).get(chat)
    return next(reversed(pcs), "") if pcs else ""


def _errore(esito: dict) -> str:
    """Perche' il PC non ha mandato niente: come finisce il collegamento, «» se vale la pena riprovare."""
    testo = str(esito.get("errore") or "").lower()
    if "superata" in testo:
        return "superata"
    return "basta" if esito.get("mai") or esito.get("da_confermare") or esito.get("pausa") or "sconosciut" in testo else ""


async def _flusso(utente: str, chat: str, chi: str, n: int, largo: int):
    al_secondo, adesso = AL_SECONDO[largo > GRANDE], time.monotonic
    scade, da_parte, quando, visto, guasti = adesso() + DURATA, SCORTA * al_secondo, adesso(), "", 0
    _APERTI[utente] += 1
    try:
        while adesso() < scade:
            pc = in_uso(utente, chat)
            if not pc:
                yield _sse("fine", {"perche": "finito"})
                return
            if pc != visto:
                visto = pc
                yield _sse("pc", {"nome": collegamento_pc.nome_di(utente, pc)})
            if argini.SCHERMI.pieno(utente) and await asyncio.to_thread(argini.SCHERMI.basta, utente):
                yield _sse("fine", {"perche": "basta"})
                return
            esito = await collegamento_pc.chiedi(utente, pc, "schermo_vivo", {"chi": chi, "n": n, "largo": largo, "aspetta": ASPETTA}, attesa=ASPETTA + 15)
            if not esito.get("ok"):
                guasti += 1
                if (perche := _errore(esito)) or guasti > RIPROVA[1]:
                    yield _sse("fine", {"perche": perche or "dopo"})
                    return
                await asyncio.sleep(RIPROVA[0])   # senza dire niente: dopo un po' il telefono toglie «dal vivo»
                continue
            guasti, n = 0, int(esito.get("n") or 0)
            if not (esito.get("pezzi") or esito.get("strada") or esito.get("fuori") or esito.get("clic") is not None):
                yield _sse("ok", "")
                continue
            esito.pop("ok", None)
            riga = f"data: {json.dumps({'t': 'vivo', 'd': esito}, separators=(',', ':'))}\n\n".encode("ascii")
            argini.SCHERMI.somma(len(riga), utente)
            yield riga
            ora = adesso()
            da_parte = min(SCORTA * al_secondo, da_parte + (ora - quando) * al_secondo) - len(riga)
            quando = ora
            attesa = max(RESPIRO, -da_parte / al_secondo)
            while attesa > ASPETTA:   # un'immagine pesante: il telefono intanto sa che il collegamento c'e'
                await asyncio.sleep(ASPETTA)
                attesa -= ASPETTA
                yield _sse("ok", "")
            await asyncio.sleep(attesa)
        yield _sse("fine", {"perche": "riprendi"})
    finally:
        _APERTI[utente] -= 1
        if _APERTI[utente] <= 0:
            del _APERTI[utente]


def _numero(valore) -> int:
    try:
        return max(0, min(int(valore or 0), 2**31))
    except (TypeError, ValueError, OverflowError):
        return 0


@router.post("/api/chat/schermo")
async def api_chat_schermo(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    chat = str(body.get("c") or "")
    if chat and await asyncio.to_thread(_bloccata_e_chiusa, request, user, chat):
        return JSONResponse(_ERRORE_PIN, status_code=423)
    pc = in_uso(user, chat)
    # Senza parole, perche' non le leggerebbe nessuno: nella chat restano i passaggi scritti, come prima (static/schermo.js).
    if not pc:
        return Response(status_code=404)
    if not await asyncio.to_thread(sono_io.puo, sono_io.nuovo(), pc):   # entrato con la sola password, da un dispositivo mai visto
        return Response(status_code=403)
    if _APERTI[user] >= INSIEME:
        return Response(status_code=429)
    chi = re.sub(r"[^\w-]", "", str(body.get("chi") or ""))[:40]
    return StreamingResponse(_flusso(user, chat, chi, _numero(body.get("n")), _numero(body.get("largo")) or 960), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
