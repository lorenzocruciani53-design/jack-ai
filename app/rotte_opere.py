"""Rotte: i lavori che si guardano prima di pagarli (opere.py), i siti vivi (siti_vivi.py) e la pagina Credito (credito.py)."""
from __future__ import annotations

import asyncio
from urllib.parse import parse_qsl

from fastapi import APIRouter, BackgroundTasks, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response

from . import a_fondo, config, credito, opere, pubblicate, siti_vivi
from .opere import ErroreOpera
from .rotte_code import _riga_anteprima, _risposta_anteprima, _sul_dominio_delle_app
from .web_comune import _corpo_json, _indirizzo_client, _require_user, pagina_che_non_ce

router = APIRouter()

_NON_ENTRATO = {"error": "non autenticato"}
_SPARITO = {"error": "Questo lavoro non c'è più."}


# ------------------------------------------------------------------ la scheda in chat (static/opera.js)

@router.get("/api/opere/{id}")
async def api_opera(id: str, request: Request, tipo: str = ""):
    user = await asyncio.to_thread(_require_user, request)
    if not user:
        return JSONResponse(_NON_ENTRATO, status_code=401)
    if tipo in a_fondo.TESTI:
        return await a_fondo.scheda(user, id[:40], tipo)
    vista = await opere.scheda(user, id)
    return vista or JSONResponse(_SPARITO, status_code=404)


def _t(d: dict, chiave: str, massimo: int = 2000) -> str:
    v = d.get(chiave)
    return v.strip()[:massimo] if isinstance(v, str) else ""


_AZIONI = {
    "inizia": lambda u, id, d: opere.comincia(u, id, _t(d, "stile", 20), d.get("semplice") is True),
    "ferma": lambda u, id, d: opere.ferma(u, id),
    "bozze": lambda u, id, d: opere.alle_bozze(u, id),
    "rifai": lambda u, id, d: opere.rifai(u, id, _t(d, "testo"), _t(d, "stile", 20)),
    "errore": lambda u, id, d: opere.rifai(u, id, errore=_t(d, "testo", 400) or "?"),
    "lascia": lambda u, id, d: opere.lascia(u, id),
    "tieni": lambda u, id, d: opere.tieni(u, id),
    "modifica": lambda u, id, d: opere.modifica(u, id, _t(d, "testo")),
    "dati": lambda u, id, d: opere.metti_dati(u, id, d),
    "volantino": lambda u, id, d: opere.volantino(u, id, _t(d, "titolo", 60)),
    "accendi": lambda u, id, d: siti_vivi.accendi(u, id),
    "spegni": lambda u, id, d: siti_vivi.spegni(u, id),
}


# Le risposte fatte a fondo: la stessa scheda, senza bozze (a_fondo.py).
_A_FONDO = {
    "inizia": lambda u, id, d: a_fondo.comincia(u, id, _t(d, "conv", 80)),
    "ferma": lambda u, id, d: a_fondo.ferma(u, id),
    "serve": lambda u, id, d: a_fondo.non_serve(u, id),
}


@router.post("/api/opere/{id}/{azione}")
async def api_opera_azione(id: str, azione: str, request: Request):
    user = await asyncio.to_thread(_require_user, request)
    if not user:
        return JSONResponse(_NON_ENTRATO, status_code=401)
    dati = await _corpo_json(request)
    if azione == "richieste":
        return {"richieste": await asyncio.to_thread(siti_vivi.richieste, user, id)}
    if azione == "cancella":
        await asyncio.to_thread(siti_vivi.cancella, user, id, _t(dati, "quale", 20))
        return {"ok": True}
    # Tornando da una ricarica la pagina sa solo quale lavoro aspettava: che lavoro e' lo si guarda qui.
    if dati.get("tipo") in a_fondo.TESTI or azione == "inizia" and await asyncio.to_thread(a_fondo.leggi, user, id):
        return await _risposta_a_fondo(user, id, azione, dati)
    if azione not in _AZIONI:
        return JSONResponse({"error": "Questo lavoro non c'è più."}, status_code=404)
    try:
        esito = await _AZIONI[azione](user, id, dati)
    except ErroreOpera as exc:
        return JSONResponse({"error": str(exc), "manca": exc.manca, "serve": exc.serve}, status_code=409)
    vista = await opere.scheda(user, id)
    if not vista:
        return JSONResponse(_SPARITO, status_code=404)
    return {**vista, "detto": esito[1]} if isinstance(esito, tuple) else vista


async def _risposta_a_fondo(user: str, id: str, azione: str, dati: dict):
    if azione not in _A_FONDO:
        return JSONResponse(_SPARITO, status_code=404)
    try:
        o = await _A_FONDO[azione](user, id, dati)
    except ErroreOpera as exc:
        return JSONResponse({"error": str(exc), "manca": exc.manca, "serve": exc.serve}, status_code=409)
    return await asyncio.to_thread(a_fondo.vista, user, o)


# Un'app appena scritta che si rompe da sola lo dice alla scheda, che la fa correggere prima di mostrarla.
# Appena aperta, un'app si guarda com'e' sul telefono (comandi sopra le scritte, pagina che scorre di lato) e si prova a usarla: tasti e
# bottoni. Quello che non va torna all'AI, che la corregge prima che l'utente la veda.
_CONTROLLA = """()=>{const larga=document.documentElement.scrollWidth-innerWidth;
if(larga>8)return'La pagina scorre di lato: sul telefono esce dallo schermo di '+larga+'px';
const v=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>4&&r.height>4&&s.visibility!=='hidden'&&+s.opacity>.15?r:null};
const b=[...document.querySelectorAll('button,input,select,textarea')].map(e=>[e,v(e)]).filter(x=>x[1]);
for(const e of document.querySelectorAll('h1,h2,h3,p,li,label,span,td')){if(![...e.childNodes].some(n=>n.nodeType===3&&n.data.trim()))continue;
const a=v(e);if(!a)continue;for(const[c,r]of b){if(c.contains(e)||e.contains(c)||c.closest('.cartello')!==e.closest('.cartello'))continue;const x0=Math.max(a.left,r.left),x1=Math.min(a.right,r.right),y0=Math.max(a.top,r.top),y1=Math.min(a.bottom,r.bottom);
if(x1-x0<8||y1-y0<8)continue;const s=document.elementFromPoint((x0+x1)/2,(y0+y1)/2);if(s&&(c.contains(s)||e.contains(s)||s.contains(e)&&s.contains(c)))return'Sul telefono il comando «'+(c.textContent||c.placeholder||'').trim().slice(0,30)+'» finisce sopra la scritta «'+e.textContent.trim().slice(0,40)+'»: metti ogni cosa sotto l\\'altra'}}
const t=k=>{for(const q of['keydown','keyup'])document.dispatchEvent(new KeyboardEvent(q,{key:k,code:k===' '?'Space':k,bubbles:true}))};
const f=[...document.querySelectorAll('#app form')].find(x=>v(x)&&!x.querySelector('[type=file]')),dice=()=>document.getElementById('app').innerText;let muto='';
if(f){const prima=dice(),d={number:'2',range:'2',email:'prova@esempio.it',tel:'3330000000',date:'2027-01-15',time:'20:30',month:'2027-01',color:'#336699',url:'https://esempio.it'};
for(const c of f.elements){if(c.disabled||c.readOnly||/^(button|submit|reset|hidden)$/.test(c.type))continue;if(c.type==='checkbox'||c.type==='radio')c.checked=true;else if(c.tagName==='SELECT'){if(!c.value&&c.options.length>1)c.selectedIndex=1}else c.value=c.type==='number'&&c.min>2?c.min:d[c.type]||'Prova';for(const q of['input','change'])c.dispatchEvent(new Event(q,{bubbles:true}))}
const b=f.querySelector('button:not([type=button]):not([type=reset]),[type=submit]');if(b){b.click();if(dice()===prima)muto='Con tutti i campi pieni, il comando «'+(b.textContent||b.value||'').trim().slice(0,30)+'» non cambia niente nella pagina: deve far vedere il risultato'}}
[...document.querySelectorAll('button')].filter(e=>v(e)&&!e.form&&!e.disabled).slice(0,6).forEach(e=>e.click());['ArrowRight','ArrowDown',' '].forEach(t);
const g=document.querySelector('.gioco');if(g){const r=g.getBoundingClientRect();for(const[x,y]of[[.1,.1],[.4,.1],[.6,.6]])for(const q of['pointerdown','pointerup'])(g.querySelector('canvas')||g).dispatchEvent(new PointerEvent(q,{bubbles:true,clientX:r.left+r.width*x,clientY:r.top+r.height*y}))}return muto}"""
_SENTINELLA = ("<script>addEventListener('error',e=>parent.postMessage({jack:'errore',testo:(e.message||'?')+' (riga '+(e.lineno||0)+')'},'*'));"
               "addEventListener('unhandledrejection',e=>parent.postMessage({jack:'errore',testo:String(e.reason)},'*'));"
               "addEventListener('load',()=>setTimeout(()=>{const v=(" + _CONTROLLA.replace("\n", "") + ")();if(v)parent.postMessage({jack:'errore',testo:v},'*')},500));"
               "addEventListener('load',()=>setTimeout(()=>parent.postMessage({jack:'pronta'},'*'),1700))</script>")


_STAMPA = "<script>addEventListener('load',()=>setTimeout(()=>print(),500))</script>"


@router.get("/opere/{id}/pagina")
async def opera_pagina(id: str, request: Request, prova: str = "", stile: str = "", stampa: str = ""):
    """La pagina com'e' adesso, solo per chi l'ha chiesta. Isolata: non vede i cookie di Jack. Una volta tenuta e' come la vedono gli altri,
    senza i posti vuoti."""
    user = await asyncio.to_thread(_require_user, request)
    o = await asyncio.to_thread(opere.leggi, user, id) if user else None
    if not o:
        return _riga_anteprima("Questo lavoro non c'è più.", 404)
    if stile in o["c"]["stili"] and not o.get("file") and o["stato"] in opere.FERMI:
        o = {**o, "stile": stile}
    pagina = await asyncio.to_thread(opere.pagina_di, user, o, o["stato"] not in ("tenuto", "semplice"))
    if prova or stampa:
        testa, in_piu = pagina.lower().find("<head>"), _SENTINELLA if prova else _STAMPA
        pagina = pagina[:testa + 6] + in_piu + pagina[testa + 6:] if testa >= 0 else in_piu + pagina
    return _risposta_anteprima(pagina.encode("utf-8"), "text/html; charset=utf-8", regole=pubblicate.CSP)


# ------------------------------------------------------------------ i siti vivi

def _spento() -> HTMLResponse:
    pagina = pagina_che_non_ce("Questo sito adesso è spento.", config.SITE_URL if config.HOST_APP else "", forse=False)
    pagina.headers["Cache-Control"] = "no-store"
    return pagina


_ROBOT = ("bot", "crawl", "spider", "preview", "facebookexternalhit", "whatsapp", "telegram", "curl", "python", "headless")


@router.get("/s/{slug}")
async def sito_vivo(slug: str, request: Request, dopo: BackgroundTasks):
    altrove = _sul_dominio_delle_app(request)
    if altrove:
        return altrove
    trovata = await asyncio.to_thread(siti_vivi.pagina, slug)
    if not trovata:
        return _spento()
    chi = request.headers.get("user-agent", "").lower()
    if chi and not any(r in chi for r in _ROBOT):
        impronta = _indirizzo_client(request)

        def conta() -> None:
            if _require_user(request) != trovata[1]:  # chi ha il sito non e' un visitatore
                siti_vivi.conta(slug, impronta)
        dopo.add_task(conta)
    return HTMLResponse(trovata[0], background=dopo, headers={"Content-Security-Policy": siti_vivi.CSP, "Referrer-Policy": "no-referrer", "Cache-Control": "no-cache"})


@router.get("/s/{slug}/privacy")
async def sito_vivo_privacy(slug: str, request: Request):
    altrove = _sul_dominio_delle_app(request)
    if altrove:
        return altrove
    testo = await asyncio.to_thread(siti_vivi.privacy, slug)
    if not testo:
        return _spento()
    return HTMLResponse(testo, headers={
        "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'self'", "Cache-Control": "no-cache"})


@router.post("/s/{slug}")
async def sito_vivo_modulo(slug: str, request: Request):
    grezzo = await request.body()
    try:
        dati = dict(parse_qsl(grezzo[:20_000].decode("utf-8"), max_num_fields=12))
        esito, stato = {"ok": True, "testo": await asyncio.to_thread(siti_vivi.ricevi, slug, dati, _indirizzo_client(request))}, 200
    except ErroreOpera as exc:
        esito, stato = {"error": str(exc)}, 409
    except (ValueError, UnicodeDecodeError):
        esito, stato = {"error": "richiesta non valida"}, 400
    if "text/html" in request.headers.get("accept", ""):  # senza JavaScript il modulo cambia pagina: una riga da leggere, non codice
        import html
        return HTMLResponse(f"<!DOCTYPE html><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><p style='font:18px/1.5 system-ui;padding:15vh 24px;text-align:center'>"
                            f"{html.escape(esito.get('testo') or esito['error'])}<br><br><a href='/s/{html.escape(slug)}'>←</a></p>", status_code=stato)
    return JSONResponse(esito, status_code=stato)


# ------------------------------------------------------------------ la pagina Credito (static/credito.js)

def _credito_di(user: str) -> dict:
    credito.scaduti(user, 8)  # soldi rimasti da parte per un lavoro che non c'e' piu' (ai lavori che ci sono pensa opere._scaduta, dopo 7 giorni)
    return {**credito.stato(user), "siti": siti_vivi.elenco(user)}


@router.get("/api/credito")
async def api_credito(request: Request):
    user = await asyncio.to_thread(_require_user, request)
    if not user:
        return JSONResponse(_NON_ENTRATO, status_code=401)
    return await asyncio.to_thread(_credito_di, user)


@router.get("/api/credito/breve")
async def api_credito_breve(request: Request):
    user = await asyncio.to_thread(_require_user, request)
    if not user:
        return JSONResponse(_NON_ENTRATO, status_code=401)
    return await asyncio.to_thread(credito.breve, user)


@router.post("/api/credito/continua")
async def api_credito_continua(request: Request):
    """«Continua subito»: finito il limite, altro uso preso dal credito (static/limite.js)."""
    user = await asyncio.to_thread(_require_user, request)
    if not user:
        return JSONResponse(_NON_ENTRATO, status_code=401)
    esito = await credito.con(credito.continua, user)
    return esito if esito["ok"] else JSONResponse({"error": "", **esito}, status_code=409)


@router.post("/api/credito/{cosa}")
async def api_credito_scelta(cosa: str, request: Request):
    user = await asyncio.to_thread(_require_user, request)
    if not user:
        return JSONResponse(_NON_ENTRATO, status_code=401)
    dati = await _corpo_json(request)
    fai = {"massimo": lambda: credito.imposta_massimo(user, dati.get("euro")), "prova": lambda: credito.imposta_prova(user, dati.get("accesa") is True),
           "limite-finto": lambda: credito.imposta_limite_finto(user, dati.get("acceso") is True),
           "ricarica-finta": lambda: credito.ricarica_finta(user, dati.get("pacchetto"))}.get(cosa)
    if not fai or not await asyncio.to_thread(fai):
        return Response(status_code=404) if not fai else JSONResponse({"error": "Scelta non valida."}, status_code=400)
    return await asyncio.to_thread(_credito_di, user)
