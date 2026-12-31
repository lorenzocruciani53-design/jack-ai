"""Jack Team: la pagina /team e le sue API (vedi app/team.py)."""
from __future__ import annotations

import asyncio
import json
import re

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response

from . import argini, team, team_catalogo, team_chat, team_conti, team_fatture, team_pagamenti, team_resoconto, team_schede, team_stampe, team_tavoli
from .web_comune import _corpo_json, _pagina, _require_user, pagina_che_non_ce

router = APIRouter()


def _non_autenticato():
    return JSONResponse({"error": "non autenticato"}, status_code=401)


_MB = 1024 * 1024


async def _corpo_limitato(request: Request, massimo: int) -> bytes | None:
    """Il file mandato, o None se supera `massimo` byte. Chi dichiara una lunghezza troppo grande si ferma subito,
    prima di leggere qualsiasi cosa; chi non la dichiara (o mente) si ferma appena la supera: prima si leggeva in
    memoria fino a 100 MB e solo dopo si controllava."""
    lunghezza = request.headers.get("content-length") or ""
    if lunghezza.strip().isdigit() and int(lunghezza) > massimo:
        return None
    pezzi, letti = [], 0
    async for pezzo in request.stream():
        letti += len(pezzo)
        if letti > massimo:
            return None
        pezzi.append(pezzo)
    return b"".join(pezzi)


@router.get("/team", response_class=HTMLResponse)
def pagina_team(request: Request):
    user = _require_user(request)
    if not user:
        return RedirectResponse("/")
    from .rotte_accesso import _rinnova_accesso
    return _rinnova_accesso(request, _pagina("team.html"))


@router.get("/api/team")
def api_team(request: Request):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    v = team.vista(user)
    return {"team": v} if v else {"team": None, "inviti": team.inviti_per(user), "si_crea": team.si_crea(user)}


def _manda_invito(request: Request, invito: dict, user: str) -> None:
    """L'email dell'invito, senza link d'invito: chi la riceve entra in Jack con quell'indirizzo e trova l'invito. I nomi li sceglie chi
    invita, e la persona puo' non conoscerlo: niente indirizzi di siti la' dentro."""
    from . import accesso_esterno, email_limiti, email_sender
    s, squadra = email_sender.sicuro, email_sender.senza_link(invito["nome_team"])
    testo = (f"{s(email_sender.senza_link(invito['da_nome']))} ti ha invitato nel Team «{s(squadra)}» come "
             f"{s(team.NOMI_RUOLI[invito['ruolo']].lower())}. Per entrare, accedi a Jack (o registrati) con questo "
             "indirizzo email e apri Team: trovi l'invito da accettare.")
    base = accesso_esterno.indirizzo_base(request)

    async def via() -> None:
        with email_limiti.posto("invito", invito["email"], user):
            await email_sender.invia_avviso(
                invito["email"], f"Invito nel Team «{squadra[:40]}»", "Ti hanno invitato in un Team", testo,
                link=f"{base}/team", testo_link="Apri Jack",
                nota="Non c'è un link d'invito: entra solo chi usa questo indirizzo email. Se non conosci chi ti ha invitato, "
                     f"ignora questa email: l'invito scade da solo tra {team.GIORNI_INVITO} giorni.")
    email_sender.in_sottofondo(via())


@router.get("/api/team/catalogo")
def api_catalogo(request: Request):
    """Settori e moduli per l'avvio guidato e per «Aggiungi un modulo» (uguale per tutti: si tiene in cache)."""
    if not _require_user(request):
        return _non_autenticato()
    dati = {"settori": team_catalogo.settori_per_pagina(), "moduli": team_catalogo.moduli_per_pagina(),
            "sempre": list(team_catalogo.SEMPRE), "prezzo_da": min(team_pagamenti.TEAM_FASCE.values()) // 100}
    return JSONResponse(dati, headers={"Cache-Control": "private, max-age=3600"})


@router.post("/api/team")
async def api_team_azione(request: Request):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    body = await _corpo_json(request)
    azione = str(body.get("azione") or "")
    try:
        if azione == "crea":
            if not await asyncio.to_thread(team.si_crea, user):
                raise ValueError(team.NON_SI_CREA)
            moduli = body.get("moduli")
            await asyncio.to_thread(team.crea, user, str(body.get("nome") or ""), str(body.get("tipo") or ""),
                                    str(body.get("settore") or ""), body.get("azienda") or {},
                                    [str(m) for m in moduli] if isinstance(moduli, list) else None,
                                    str(body.get("descrizione") or ""))
        elif azione == "proponi_moduli":
            return {"moduli": team.proponi_moduli(str(body.get("descrizione") or ""))}
        elif azione == "impostazioni":
            await asyncio.to_thread(team.imposta, user, body.get("impostazioni") or {})
        elif azione == "moduli":
            await asyncio.to_thread(team.cambia_moduli, user, list(body.get("accendi") or []),
                                    list(body.get("spegni") or []))
        elif azione == "permesso":
            await asyncio.to_thread(team.cambia_permesso, user, str(body.get("persona") or ""),
                                    str(body.get("modulo") or ""), str(body.get("livello") or ""))
        elif azione == "ruolo":
            await asyncio.to_thread(team.cambia_ruolo, user, str(body.get("persona") or ""), str(body.get("ruolo") or ""))
        elif azione == "tipo":
            await asyncio.to_thread(team.cambia_tipo, user, str(body.get("tipo") or ""))
        elif azione == "profilo":
            await asyncio.to_thread(team.cambia_profilo, user, str(body.get("testo") or ""))
        elif azione == "azienda":
            await asyncio.to_thread(team.cambia_azienda, user, body.get("azienda") or {})
        elif azione == "ricorda":
            await asyncio.to_thread(team.ricorda, user, str(body.get("testo") or ""))
        elif azione == "dimentica":
            await asyncio.to_thread(team.dimentica, user, str(body.get("id") or ""))
        elif azione == "invita":
            invito = await asyncio.to_thread(team.invita, user, str(body.get("email") or ""), str(body.get("ruolo") or ""))
            if invito["manda_email"]:
                _manda_invito(request, invito, user)
        elif azione == "annulla_invito":
            await asyncio.to_thread(team.annulla_invito, user, str(body.get("id") or ""))
        elif azione == "togli":
            await asyncio.to_thread(team.togli_persona, user, str(body.get("persona") or ""))
        elif azione == "esci":
            await asyncio.to_thread(team.esci, user)
        elif azione == "rispondi_invito":
            await asyncio.to_thread(team.rispondi_invito, user, str(body.get("team") or ""), str(body.get("id") or ""),
                                    bool(body.get("accetta")))
        else:
            return JSONResponse({"error": "Azione sconosciuta."}, status_code=400)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    return await asyncio.to_thread(api_team, request)


@router.post("/api/team/logo")
async def api_logo(request: Request):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    dati = await _corpo_limitato(request, 8 * _MB)
    if dati is None:
        return JSONResponse({"error": "Immagine troppo grande (massimo 8 MB)."}, status_code=400)
    try:
        await argini.in_corsia("foto", team.metti_logo, user, dati)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    return {"ok": True}


@router.get("/api/team/logo")
def api_vedi_logo(request: Request):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    dati = team.logo(team.di(user))
    if not dati:
        return Response(status_code=404)
    return Response(dati, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=300"})


# --- schede dei moduli (app/team_schede.py) ----------------------------------------------------------------------
def _errore(exc: ValueError):
    return JSONResponse({"error": str(exc)}, status_code=400)


def _intero(v, base: int = 0) -> int:
    """Un numero intero da quello che manda il browser; se non lo e', ValueError con un messaggio chiaro."""
    try:
        return int(v if v not in (None, "") else base)
    except (TypeError, ValueError):
        raise ValueError("Numero non valido.") from None


@router.get("/api/team/schede/{modulo}")
def api_schede(request: Request, modulo: str):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    try:
        return {"schede": team_schede.schede_del_modulo(user, modulo)}
    except ValueError as exc:
        return _errore(exc)


@router.get("/api/team/righe/{modulo}/{scheda}")
def api_righe(request: Request, modulo: str, scheda: str, cerca: str = "", da: int = 0, limite: int = 200, id: str = ""):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    try:
        if id:
            return {"riga": team_schede.leggi_riga(user, modulo, scheda, id)}
        return team_schede.elenca(user, modulo, scheda, cerca, None, da, limite)
    except ValueError as exc:
        return _errore(exc)


@router.get("/api/team/scelte")
def api_scelte(request: Request, rif: str):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    try:
        return {"scelte": team_schede.scelte_rif(user, rif)}
    except ValueError as exc:
        return _errore(exc)


@router.post("/api/team/righe/{modulo}/{scheda}")
async def api_righe_azione(request: Request, modulo: str, scheda: str):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    body = await _corpo_json(request)
    azione, rid = str(body.get("azione") or ""), str(body.get("id") or "")
    valori = body.get("valori") if isinstance(body.get("valori"), dict) else {}
    try:
        if azione == "aggiungi":
            return {"riga": await asyncio.to_thread(team_schede.aggiungi, user, modulo, scheda, valori)}
        if azione == "modifica":
            return {"riga": await asyncio.to_thread(team_schede.modifica, user, modulo, scheda, rid, valori)}
        if azione == "elimina":
            await asyncio.to_thread(team_schede.elimina, user, modulo, scheda, rid)
            return {"ok": True}
        if azione == "fatto":
            return {"riga": await asyncio.to_thread(team_schede.segna_fatto, user, modulo, scheda, rid, str(body.get("quando") or ""))}
        if azione == "procedura":
            return {"riga": await asyncio.to_thread(team_schede.spunta_procedura, user, modulo, scheda, rid,
                                                    str(body.get("procedura") or ""), _intero(body.get("passo")),
                                                    bool(body.get("fatto")))}
        if azione == "registro":
            return {"registro": await asyncio.to_thread(team_schede.registro, user, modulo, scheda, rid)}
    except ValueError as exc:
        return _errore(exc)
    return JSONResponse({"error": "Azione sconosciuta."}, status_code=400)


@router.post("/api/team/importa/{modulo}/{scheda}")
async def api_importa(request: Request, modulo: str, scheda: str, nome: str = "", abbinamento: str = ""):
    """Senza abbinamento: l'anteprima (colonne, esempi, abbinamento proposto). Con: importa davvero."""
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    dati = await _corpo_limitato(request, 20 * _MB)
    if dati is None:
        return JSONResponse({"error": "File troppo grande (massimo 20 MB)."}, status_code=400)
    try:
        if not abbinamento:
            return await argini.in_corsia("documenti", team_schede.anteprima_import, user, modulo, scheda, dati, nome)
        return await argini.in_corsia("documenti", team_schede.importa, user, modulo, scheda, dati, json.loads(abbinamento), nome)
    except ValueError as exc:
        return _errore(exc)


@router.get("/api/team/esporta/{modulo}/{scheda}")
async def api_esporta(request: Request, modulo: str, scheda: str):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    try:
        dati = await asyncio.to_thread(team_schede.esporta, user, modulo, scheda)
    except ValueError as exc:
        return _errore(exc)
    nome = re.sub(r"[^A-Za-z0-9_-]", "_", f"{modulo}_{scheda}") + ".xlsx"
    return Response(dati, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="{nome}"'})


@router.get("/team/pdf/{modulo}/{scheda}")
@router.get("/team/pdf/{modulo}/{scheda}/{rid}")
async def pdf_scheda(request: Request, modulo: str, scheda: str, rid: str = "", cerca: str = ""):
    """Una riga, un elenco (o un preventivo: /team/pdf/documento/<id>) in PDF. Fuori da /api/ perche' Jack ne mette il link nelle risposte."""
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    try:
        if modulo == "documento":
            nome, dati = await argini.in_corsia("documenti", team_fatture.pdf, user, scheda)
        elif rid:
            nome, dati = await argini.in_corsia("documenti", team_stampe.riga, user, modulo, scheda, rid)
        else:
            nome, dati = await argini.in_corsia("documenti", team_stampe.elenco, user, modulo, scheda, cerca)
    except ValueError as exc:
        return _errore(exc)
    return Response(dati, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{nome}"', "Cache-Control": "private, no-store"})


@router.post("/api/team/file")
async def api_file(request: Request, tipo: str = "foto"):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    dati = await _corpo_limitato(request, 15 * _MB)
    if dati is None:
        return JSONResponse({"error": "File troppo grande (massimo 15 MB)."}, status_code=400)
    try:
        return {"id": await argini.in_corsia("foto", team_schede.salva_file, user, dati, tipo)}
    except ValueError as exc:
        return _errore(exc)


@router.get("/api/team/file/{mid}")
def api_vedi_file(request: Request, mid: str):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    trovato = team_schede.leggi_file(user, mid)
    if not trovato:
        return Response(status_code=404)
    return Response(trovato[1], media_type=trovato[0], headers={"Cache-Control": "private, max-age=31536000, immutable"})


@router.get("/api/team/conti")
async def api_conti(request: Request):
    """Che cosa falsa i conti dell'azienda e chi li vede, per la pagina Conti."""
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    try:
        r = await asyncio.to_thread(team_conti.pagina, user)
    except ValueError as exc:
        return _errore(exc)
    return {**r, "vedono": [team.nome_di(u) for u in r["vedono"]]}


@router.get("/api/team/oggi")
def api_oggi(request: Request):
    """Le scadenze vicine dei moduli che la persona vede (per «Oggi»)."""
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    t = team.di(user)
    if not t:
        return {"scadenze": [], "proposte": []}
    proposte = team_fatture.proposte(t) if team.livello(t, user, "fatture") == "gestisce" else []
    return {"scadenze": team_schede.scadenze(t, giorni=7, username=user)[:60], "proposte": proposte[:30],
            "resoconto": team_resoconto.per_oggi(user)}


# --- preventivi e fatture -------------------------------------------------------------------------------------
@router.get("/api/team/documenti")
def api_documenti(request: Request, tipo: str = "", stato: str = "", cerca: str = "", id: str = ""):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    try:
        if id:
            return {"documento": team_fatture.leggi(user, id)}
        return team_fatture.elenco(user, tipo, stato, cerca)
    except ValueError as exc:
        return _errore(exc)


@router.post("/api/team/documenti")
async def api_documenti_azione(request: Request):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    body = await _corpo_json(request)
    azione, did = str(body.get("azione") or ""), str(body.get("id") or "")
    dati = body.get("dati") if isinstance(body.get("dati"), dict) else {}
    F = team_fatture
    azioni = {
        "crea": lambda: {"documento": F.crea(user, str(body.get("tipo") or "preventivo"), dati)},
        "modifica": lambda: {"documento": F.modifica(user, did, dati)},
        "elimina": lambda: F.elimina(user, did) or {"ok": True},
        "emetti": lambda: {"documento": F.emetti(user, did)},
        "fattura": lambda: {"documento": F.da_preventivo(user, did)},
        "nota": lambda: {"documento": F.nota_di_credito(user, did)},
        "scartata": lambda: {"documento": F.segna_scartata(user, did, str(body.get("motivo") or ""))},
        "rimanda": lambda: {"documento": F.rimanda(user, did)},
        "numerazione": lambda: F.imposta_numerazione(user, body.get("ultimo"), body.get("anno")),
        "pagamento": lambda: {"documento": F.segna_pagamento(user, did, body.get("importo") or 0, str(body.get("quando") or ""),
                                                             str(body.get("metodo") or "bonifico"))},
        "togli_pagamento": lambda: {"documento": F.togli_pagamento(user, did, _intero(body.get("indice")))},
        "stato": lambda: {"documento": F.cambia_stato(user, did, str(body.get("stato") or ""))},
        "link": lambda: {"link": F.link_cliente(user, did)},
        "proposta": lambda: F.segna_proposta(user, str(body.get("proposta") or ""), str(body.get("esito") or "fatto")) or {"ok": True},
        "controlla": lambda: {"manca": F.controlla(team.di(user), F.leggi(user, did))},
    }
    if azione not in azioni:
        return JSONResponse({"error": "Azione sconosciuta."}, status_code=400)
    try:
        return await asyncio.to_thread(azioni[azione])
    except ValueError as exc:
        return _errore(exc)


@router.get("/api/team/documenti/{did}/{formato}")
async def api_documento_file(request: Request, did: str, formato: str):
    """Il PDF (anche da vedere nel browser) o il file XML per la fattura elettronica."""
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    try:
        if formato == "pdf":
            nome, dati = await asyncio.to_thread(team_fatture.pdf, user, did)
            tipo = "application/pdf"
        elif formato == "xml":
            nome, dati = await asyncio.to_thread(team_fatture.xml, user, did)
            tipo = "application/xml"
        else:
            return Response(status_code=404)
    except ValueError as exc:
        return _errore(exc)
    modo = "inline" if formato == "pdf" and request.query_params.get("vedi") else "attachment"
    return Response(dati, media_type=tipo, headers={"Content-Disposition": f'{modo}; filename="{nome}"',
                                                    "Cache-Control": "private, no-store"})


@router.post("/api/team/storico")
async def api_storico(request: Request, nome: str = ""):
    """Le fatture vecchie (XML, P7M o uno ZIP che le contiene): clienti nella scheda e fatture nell'archivio."""
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    dati = await _corpo_limitato(request, 50 * _MB)
    if dati is None:
        return JSONResponse({"error": "File troppo grande (massimo 50 MB)."}, status_code=400)
    try:
        return await argini.in_corsia("documenti", team_fatture.importa_storico, user, dati, nome)
    except ValueError as exc:
        return _errore(exc)


# --- la pagina del preventivo per il cliente (senza account) ------------------------------------------------
_TESTATA_PUBBLICA = {"Cache-Control": "no-store", "X-Robots-Tag": "noindex", "Referrer-Policy": "no-referrer",
                     "X-Frame-Options": "DENY"}


def _non_trovato() -> HTMLResponse:
    pagina = pagina_che_non_ce("Questo link non è valido o non esiste più.")
    pagina.headers.update(_TESTATA_PUBBLICA)
    return pagina


@router.get("/p/{token}", response_class=HTMLResponse)
async def pagina_preventivo(token: str):
    pagina = await asyncio.to_thread(team_fatture.pagina_pubblica, token)
    if pagina is None:
        return _non_trovato()
    return HTMLResponse(pagina, headers=_TESTATA_PUBBLICA)


@router.get("/p/{token}/pdf")
async def pdf_preventivo(token: str):
    trovato = await asyncio.to_thread(team_fatture._da_token, token)
    if not trovato:
        return _non_trovato()
    t, doc = trovato
    dati = await asyncio.to_thread(team_fatture.crea_pdf, t, doc)
    return Response(dati, media_type="application/pdf", headers={**_TESTATA_PUBBLICA, "Content-Disposition":
                    f'inline; filename="{team_fatture._nome_file(t, doc, "pdf")}"'})


@router.post("/p/{token}", response_class=HTMLResponse)
async def accetta_preventivo(request: Request, token: str):
    from urllib.parse import parse_qs
    grezzo = (await request.body())[:4000].decode("utf-8", "replace")
    modulo = parse_qs(grezzo)
    nome, versione = (modulo.get("nome") or [""])[0], (modulo.get("versione") or [""])[0][:32]
    try:
        pagina = await asyncio.to_thread(team_fatture.accetta_pubblico, token, nome, versione)
        if pagina is not None:  # ricaricare la pagina non rimanda il modulo
            return RedirectResponse(f"/p/{token}", status_code=303, headers=_TESTATA_PUBBLICA)
    except ValueError as exc:
        pagina = await asyncio.to_thread(team_fatture.pagina_pubblica, token)
        if pagina:
            from html import escape
            pagina = pagina.replace("<form", f"<p class=no>{escape(str(exc))}</p><form", 1)
    if pagina is None:
        return _non_trovato()
    return HTMLResponse(pagina, headers=_TESTATA_PUBBLICA)


# --- chat del Team ----------------------------------------------------------------------------------------------
_RISPOSTE_JACK: set = set()


def _jack_in_sottofondo(user: str, cid: str) -> None:
    """Jack risponde mentre chi ha scritto continua: la risposta arriva con l'aggiornamento della chat."""
    async def lavoro():
        try:
            await team_chat.risposta_di_jack(user, cid)
        except Exception as exc:  # noqa: BLE001
            print(f"[team_chat] Jack: {exc}")
    compito = asyncio.get_running_loop().create_task(lavoro())
    _RISPOSTE_JACK.add(compito)
    compito.add_done_callback(_RISPOSTE_JACK.discard)


@router.get("/api/team/chat")
def api_chat_elenco(request: Request):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    try:
        return team_chat.elenco(user)
    except ValueError as exc:
        return _errore(exc)


@router.get("/api/team/chat/non_letti")
def api_chat_non_letti(request: Request):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    return {"non_letti": team_chat.non_letti(user)}


@router.get("/api/team/chat/{cid}")
async def api_chat_leggi(request: Request, cid: str, dal: int = 0, prima_di: int = 0):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    try:
        return await asyncio.to_thread(team_chat.leggi, user, cid, max(0, dal), max(0, prima_di))
    except ValueError as exc:
        return _errore(exc)


@router.post("/api/team/chat")
async def api_chat_azione(request: Request):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    body = await _corpo_json(request)
    azione = str(body.get("azione") or "")
    persone = [str(p) for p in body.get("persone") or [] if isinstance(p, str)]
    try:
        if azione == "gruppo":
            return {"conversazione": await asyncio.to_thread(team_chat.crea_gruppo, user, str(body.get("nome") or ""), persone)}
        if azione == "due":
            return {"conversazione": await asyncio.to_thread(team_chat.apri_a_due, user, str(body.get("persona") or ""))}
        if azione == "cerca":
            return {"trovati": await asyncio.to_thread(team_chat.cerca, user, str(body.get("testo") or ""))}
        if azione == "perso":
            return {"riassunto": await team_chat.cosa_mi_sono_perso(user)}
    except ValueError as exc:
        return _errore(exc)
    return JSONResponse({"error": "Azione sconosciuta."}, status_code=400)


@router.post("/api/team/chat/{cid}")
async def api_chat_messaggio(request: Request, cid: str):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    body = await _corpo_json(request)
    azione = str(body.get("azione") or "manda")
    try:
        if azione == "manda":
            file = body.get("file") if isinstance(body.get("file"), dict) else None
            m = await asyncio.to_thread(team_chat.manda, user, cid, str(body.get("testo") or ""), file, bool(body.get("urgente")))
            if team_chat.JACK in m.get("menzioni", []):
                _jack_in_sottofondo(user, cid)
            return {"messaggio": m}
        if azione == "jack":
            _jack_in_sottofondo(user, cid)
            return {"ok": True}
        if azione in ("modifica", "cancella"):
            testo = str(body.get("testo") or "") if azione == "modifica" else None
            return {"messaggio": await asyncio.to_thread(team_chat.modifica, user, cid, _intero(body.get("id")), testo)}
        if azione == "silenzia":
            await asyncio.to_thread(team_chat.silenzia, user, cid, bool(body.get("si")))
            return {"ok": True}
        if azione == "cambia":
            nome = body.get("nome")
            return {"conversazione": await asyncio.to_thread(team_chat.cambia_gruppo, user, cid,
                                                             str(nome) if nome is not None else None,
                                                             [str(p) for p in body["persone"]] if isinstance(body.get("persone"), list) else None)}
    except ValueError as exc:
        return _errore(exc)
    return JSONResponse({"error": "Azione sconosciuta."}, status_code=400)


# --- Tavoli -----------------------------------------------------------------------------------------------------
@router.get("/api/team/tavoli")
async def api_tavoli(request: Request):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    try:
        return await asyncio.to_thread(team_tavoli.elenco, user)
    except ValueError as exc:
        return _errore(exc)


@router.get("/api/team/tavoli/{vid}")
async def api_tavolo(request: Request, vid: str):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    try:
        return {"tavolo": await asyncio.to_thread(team_tavoli.leggi, user, vid)}
    except ValueError as exc:
        return _errore(exc)


@router.get("/api/team/tavoli/{vid}/verbale")
async def api_verbale(request: Request, vid: str):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    try:
        testo = await asyncio.to_thread(team_tavoli.verbale, user, vid)
    except ValueError as exc:
        return _errore(exc)
    return Response(testo, media_type="text/plain; charset=utf-8",
                    headers={"Content-Disposition": f'inline; filename="verbale_{vid}.txt"'})


@router.post("/api/team/tavoli")
async def api_tavoli_azione(request: Request):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    b = await _corpo_json(request)
    azione, vid = str(b.get("azione") or ""), str(b.get("id") or "")
    proposta = b.get("proposta")
    proposta = int(proposta) if isinstance(proposta, (int, float)) and not isinstance(proposta, bool) and abs(proposta) < 1000 else None
    persone = b.get("persone") if isinstance(b.get("persone"), list) else []
    V = team_tavoli
    azioni = {
        "apri": lambda: V.apri(user, str(b.get("obiettivo") or ""), [str(p) for p in persone], _intero(b.get("giri"), 3)),
        "intervieni": lambda: V.intervieni(user, vid, str(b.get("testo") or "")),
        "ferma": lambda: V.ferma(user, vid),
        "vota": lambda: V.vota(user, vid, proposta, str(b.get("parere") or "")),
        "decidi": lambda: V.decidi(user, vid, proposta, str(b.get("nota") or "")),
        "compito": lambda: V.compito(user, vid, b.get("indice") if isinstance(b.get("indice"), int) else None,
                                     str(b.get("testo") or ""), str(b.get("chi") or ""), str(b.get("scadenza") or ""),
                                     b.get("fatto") if isinstance(b.get("fatto"), bool) else None),
        "chiudi": lambda: V.chiudi(user, vid),
    }
    if azione not in azioni:
        return JSONResponse({"error": "Azione sconosciuta."}, status_code=400)
    try:
        tavolo = await asyncio.to_thread(azioni[azione])
    except ValueError as exc:
        return _errore(exc)
    if azione in ("apri", "intervieni") and tavolo.get("in_corso"):
        t = await asyncio.to_thread(team.di, user)  # legge l'archivio: mai nel ciclo del server
        if t:
            V.avvia_giri(t["id"], tavolo["id"])  # i giri partono qui, nel ciclo del server
    return {"tavolo": tavolo}


# --- pagamento e monte crediti ---------------------------------------------------------------------------------
@router.get("/api/team/pagamento")
async def api_team_pagamento(request: Request):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    return await asyncio.to_thread(team_pagamenti.stato, user)


@router.post("/api/team/pagamento")
async def api_team_pagamento_azione(request: Request):
    from .pagamenti import PagamentoError
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    b = await _corpo_json(request)
    azione, base = str(b.get("azione") or ""), str(request.base_url)
    numero = lambda k: b.get(k) if isinstance(b.get(k), int) and not isinstance(b.get(k), bool) else 0
    try:
        if azione == "scegli":
            return await team_pagamenti.scegli(user, numero("persone"), str(b.get("periodo") or "mese"), base, b.get("accetto") is True,
                                               b.get("lascia_piano") is True)
        if azione == "disdici":
            return await team_pagamenti.disdici(user, b.get("riattiva") is True)
        if azione == "portale":
            return {"url": await team_pagamenti.portale(user, base)}
        if azione == "crediti":
            return {"url": await team_pagamenti.compra_crediti(user, numero("euro"), base, b.get("ok") is True)}
        if azione == "conferma":
            return await team_pagamenti.conferma(user, str(b.get("sessione") or ""))
        if azione == "potenziato":
            return await team_pagamenti.potenzia(user, str(b.get("persona") or ""), b.get("si") is True)
    except PagamentoError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    return JSONResponse({"error": "Azione sconosciuta."}, status_code=400)


# --- resoconto del mese ed esportazione ------------------------------------------------------------------------
@router.get("/api/team/resoconto")
def api_resoconto(request: Request, mese: str = ""):
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    try:
        return team_resoconto.resoconto(user, mese)
    except ValueError as exc:
        return _errore(exc)


@router.get("/api/team/esporta")
async def api_esporta_tutto(request: Request):  # un nome suo: «api_esporta» e' gia' l'esportazione di una scheda
    user = _require_user(request)
    if not user:
        return _non_autenticato()
    try:
        nome, f = await asyncio.to_thread(team_resoconto.esporta_su_file, user)
    except ValueError as exc:
        return _errore(exc)
    from urllib.parse import quote
    from starlette.background import BackgroundTask
    from starlette.responses import StreamingResponse

    def pezzi():  # dal file temporaneo, a pezzi: l'archivio non passa mai tutto in memoria
        f.seek(0)
        while blocco := f.read(256 * 1024):
            yield blocco
    dimensione = f.seek(0, 2)
    return StreamingResponse(pezzi(), media_type="application/zip", background=BackgroundTask(f.close), headers={
        "Content-Disposition": f"attachment; filename=\"jack-team.zip\"; filename*=UTF-8''{quote(nome)}",
        "Content-Length": str(dimensione), "Cache-Control": "no-store"})

