"""File e allegati."""
from __future__ import annotations

import asyncio
import contextlib
import re
import sys
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, RedirectResponse, Response, StreamingResponse

from urllib.parse import quote

from . import allegati, archivio, argini, media, piani, progetti_vivi, storage, temporanee
from .web_comune import _corpo_json, _require_user

router = APIRouter()


def _col_nome(nome: str, come: str) -> str:
    """Il nome con cui si salva il file («Contratto.docx»), chiesto dalla pagina. L'estensione e' sempre quella vera."""
    est = nome.rsplit(".", 1)[-1].lower()
    pulito = re.sub(r"[^\w .,'’&+-]", "", str(come or "")[:120]).strip(" .")
    return pulito if pulito.lower().endswith("." + est) and len(pulito) > len(est) + 1 else ""


@router.get("/media/{nome}")
def serve_media(request: Request, nome: str, come: str = ""):
    # I media generati (immagini/video creati da Jack) sono accessibili solo da
    # chi è loggato: non sono URL pubblici.
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    # Solo i file del proprio account: un indirizzo /media/ passato a qualcun altro non apre niente.
    # (Le chat condivise mostrano i loro file da una strada a parte.)
    if media.e_archivio(nome):
        # Nell'archivio R2: si manda li', con un indirizzo firmato che vale un'ora (anche per scorrere un video).
        mio = media.proprietario_ok(nome, user)
        indirizzo = media.indirizzo_lettura(nome, _col_nome(nome, come)) if mio and media.archivio_attivo() else None
        if not indirizzo:
            return JSONResponse({"error": "media non trovato"}, status_code=404)
        return RedirectResponse(indirizzo, status_code=302, headers={"Cache-Control": "private, max-age=600"})
    try:
        trovato = media.apri_media(nome, user)
    except argini.TroppoGrande as exc:
        return JSONResponse({"error": f"Il file {exc}"}, status_code=503)
    if not trovato:
        return JSONResponse({"error": "media non trovato"}, status_code=404)
    risposta = risposta_media(request, *trovato)
    if col_nome := _col_nome(nome, come):
        risposta.headers["Content-Disposition"] = f"{'inline' if media.tipo_sicuro(trovato[0])[1] else 'attachment'}; filename*=UTF-8''{quote(col_nome, safe='')}"
    if temporanee.e_un_file(nome.split(".")[0]):   # chat temporanea: il browser non se ne tiene una copia per conto suo
        risposta.headers["Cache-Control"] = "no-store"
    return risposta


def risposta_media(request: Request, content_type: str, file: argini.SulDisco) -> Response:
    """Un file salvato nel database. HTML, SVG e gli altri tipi che il browser eseguirebbe si scaricano
    soltanto; video e audio si danno a pezzi (Range), se no su iPhone e iPad non partono."""
    tipo, in_linea = media.tipo_sicuro(content_type)
    intestazioni = {"Cache-Control": "private, max-age=86400", "X-Content-Type-Options": "nosniff", "Accept-Ranges": "bytes"}
    if not in_linea:
        intestazioni["Content-Disposition"] = "attachment"
    pezzo = re.fullmatch(r"bytes=(\d{0,15})-(\d{0,15})", (request.headers.get("range") or "").strip())
    totale, stato, inizio, fine = file.peso, 200, 0, file.peso - 1
    if pezzo and (pezzo[1] or pezzo[2]):
        if pezzo[1]:
            inizio, fine = int(pezzo[1]), min(int(pezzo[2]) if pezzo[2] else totale - 1, totale - 1)
        else:
            inizio, fine = max(0, totale - int(pezzo[2])), totale - 1
        if inizio >= totale or inizio > fine:
            return Response(status_code=416, headers={"Content-Range": f"bytes */{totale}"})
        stato, intestazioni["Content-Range"] = 206, f"bytes {inizio}-{fine}/{totale}"
    intestazioni["Content-Length"] = str(fine + 1 - inizio)
    return StreamingResponse(file.pezzi(inizio, fine + 1), status_code=stato, media_type=tipo, headers=intestazioni)


# --- Allegati: limiti del piano e caricamento diretto nell'archivio ---------------------------------

@router.get("/api/allegati/limiti")
def api_allegati_limiti(request: Request):
    """Per la chat (controlli prima di caricare) e per la pagina Piano."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    try:
        spazio = media.spazio_usato(user)
    except archivio.ErroreArchivio:
        spazio = None
    return piani.uso_allegati(user, media.archivio_attivo(), spazio)


@router.post("/api/allegati/prepara")
async def api_allegati_prepara(request: Request):
    """Il browser sta per allegare dei file: si controllano i limiti del piano e per ognuno si da' un indirizzo
    firmato a cui mandarlo direttamente (archivio R2), senza passare dal server. Contano come allegati di oggi."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not media.archivio_attivo():
        return JSONResponse({"error": "archivio spento", "diretto": True}, status_code=409)
    body = await _corpo_json(request)
    elenco = []
    for f in (body.get("file") or [])[:50]:
        if not isinstance(f, dict):
            continue
        nome = str(f.get("nome") or "file")[:200]
        try:
            peso, durata = max(0, int(f.get("peso") or 0)), max(0.0, float(f.get("durata") or 0))
        except (TypeError, ValueError):
            return JSONResponse({"error": "dati del file non validi"}, status_code=400)
        elenco.append({"nome": nome, "tipo": allegati.tipo_da(nome, str(f.get("tipo") or "")), "peso": peso, "durata": durata})
    if not elenco:
        return JSONResponse({"error": "nessun file"}, status_code=400)
    try:
        await asyncio.to_thread(archivio.prepara)  # la prima volta: bucket, CORS e pulizia automatica
        spazio = await asyncio.to_thread(media.spazio_usato, user)
        await asyncio.to_thread(piani.prenota_allegati, user, elenco, True, spazio)
    except piani.Limite as exc:
        return JSONResponse({"error": str(exc), "limite_allegati": True}, status_code=400)
    except archivio.ErroreArchivio:
        return JSONResponse({"error": "L'archivio dei file non risponde: riprova tra poco."}, status_code=503)
    breve = piani.regole_allegati(user, True)[1]["video_un_giorno"]
    pronti = []
    for f in elenco:
        url, chiave = media.nuovo_nel_archivio(user, f["tipo"], breve=breve and piani.genere_allegato(f["tipo"], f["nome"]) == "video")
        pronti.append({"url": url, "nome": f["nome"], "carica": archivio.indirizzo_caricamento(chiave, peso=f["peso"])})
    media.aggiungi_spazio(user, sum(f["peso"] for f in elenco))
    return {"file": pronti}


@router.post("/api/allegati/annulla")
async def api_allegati_annulla(request: Request):
    """Caricamento non riuscito o annullato: i file mezzi caricati si cancellano e non contano."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    indirizzi = [str(u) for u in (body.get("file") or [])[:50] if media.e_archivio(str(u))]
    miei = [u for u in indirizzi if media.proprietario_ok(u, user)]
    if miei:
        with contextlib.suppress(Exception):
            await asyncio.to_thread(media.elimina_media, user, miei)
        await asyncio.to_thread(piani.restituisci_allegati, user, len(miei))
    return {"ok": True}


def _file_delle_chat(conv_ids: list[str]) -> list[str]:
    """Gli indirizzi /media/… nei messaggi di queste chat: allegati e immagini create da Jack."""
    indirizzi: list[str] = []
    for cid in conv_ids:
        with contextlib.suppress(Exception):
            for m in storage.messaggi_per_ai(cid):
                indirizzi += media.indirizzi_in(m.get("content") or "")
    return indirizzi


def _cancella_file(user: str, indirizzi: list[str]) -> None:
    """In sottofondo, dopo aver risposto: la chat e' gia' sparita, i suoi file la seguono."""
    if indirizzi:
        try:
            indirizzi = progetti_vivi.senza_quelli_dei_progetti(user, indirizzi)  # citati in una chat, ma di un progetto
            media.elimina_media(user, indirizzi)
        except Exception as exc:  # noqa: BLE001
            print(f"[media] non riesco a cancellare i file di una chat eliminata: {exc}", file=sys.stderr)
