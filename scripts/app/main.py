from __future__ import annotations

import asyncio
import html
import contextlib
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
import threading
import time

import httpx
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

from starlette.concurrency import run_in_threadpool
from fastapi import BackgroundTasks, FastAPI, File, Form, Request, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.gzip import GZipMiddleware

from . import immagini
from . import cornice, pc_avanzato
from . import copia
from . import (
    ai_router, attachments, auth, collegamento_pc, condivisioni, config, email_sender, media, memoria, pc, segreti, sql_prova, voce, webpage,
    dispositivi, due_passaggi, lavori, preferenze, promemoria, push, schermo_live, schermo_remoto, storage, telefono, users,
)

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "static"

app = FastAPI(title="Jack")
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/salute")
def salute():
    """Per il risveglio automatico (.github/workflows/sveglia.yml): tiene acceso il server."""
    return {"ok": True}


class _GzipSenzaStreaming:
    """Comprime solo le GET (pagine, js, css, json): la POST /api/chat e' uno stream SSE
    e il GZipMiddleware di questa versione di Starlette la tratterrebbe in un buffer,
    facendo arrivare la risposta a blocchi invece che parola per parola. /media/ sono
    foto e video gia' compressi: ricomprimerli costerebbe solo CPU."""

    def __init__(self, app_asgi):
        self.app = app_asgi
        self.gzip = GZipMiddleware(app_asgi, minimum_size=800)

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["method"] == "GET" and not scope["path"].startswith("/media/"):
            await self.gzip(scope, receive, send)
        else:
            await self.app(scope, receive, send)


app.add_middleware(_GzipSenzaStreaming)

_RE_ASSET = re.compile(r'(["\'])(/static/[A-Za-z0-9_./-]+\.(?:js|css|png|ico|json))\1')
_IMPRONTE: dict[Path, tuple[float, str]] = {}


def _impronta(file: Path) -> str:
    """Hash breve del contenuto, ricalcolato solo se il file e' cambiato."""
    mtime = file.stat().st_mtime
    salvata = _IMPRONTE.get(file)
    if salvata and salvata[0] == mtime:
        return salvata[1]
    valore = hashlib.sha1(file.read_bytes()).hexdigest()[:10]
    _IMPRONTE[file] = (mtime, valore)
    return valore


def _pagina(nome: str) -> HTMLResponse:
    """Serve una pagina con gli asset in versione "?v=<hash>": il browser li tiene in cache
    per un anno senza richiederli al server a ogni apertura, e quando un file cambia
    cambia anche l'indirizzo, quindi non si vede mai una versione vecchia."""
    html = (STATIC / nome).read_text(encoding="utf-8")

    def versiona(m: re.Match) -> str:
        file = STATIC / m.group(2)[len("/static/"):]
        if not file.is_file():
            return m.group(0)
        return f"{m.group(1)}{m.group(2)}?v={_impronta(file)}{m.group(1)}"

    return HTMLResponse(_RE_ASSET.sub(versiona, html), headers={"Cache-Control": "no-cache"})


class _CorpoNonValido(Exception):
    pass


async def _corpo_json(request: Request) -> dict:
    """Corpo JSON della richiesta come dict ({} se vuoto); se malformato o non oggetto → 400, mai un 500."""
    grezzo = await request.body()
    if not grezzo:
        return {}
    try:
        dati = json.loads(grezzo)
    except ValueError:
        raise _CorpoNonValido from None
    if not isinstance(dati, dict):
        raise _CorpoNonValido
    return dati


@app.exception_handler(_CorpoNonValido)
async def _gestisci_corpo_non_valido(request: Request, exc: _CorpoNonValido):
    return JSONResponse({"error": "Richiesta non valida."}, status_code=400)


@app.middleware("http")
async def _intestazioni_sicurezza(request: Request, call_next):
    risposta = await call_next(request)
    risposta.headers.setdefault("X-Content-Type-Options", "nosniff")
    risposta.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    risposta.headers.setdefault("Referrer-Policy", "same-origin")
    if request.url.path.startswith("/static/"):
        # Con "?v=" l'indirizzo cambia a ogni modifica del file: si puo' tenere un anno.
        # Senza (es. sw.js, manifest) il browser ricontrolla ogni volta.
        immutabile = "v" in request.query_params and risposta.status_code == 200
        risposta.headers["Cache-Control"] = "public, max-age=31536000, immutable" if immutabile else "no-cache"
    # Su https (Render, tunnel) i cookie di accesso viaggiano solo su connessioni cifrate.
    if request.url.scheme == "https" or request.headers.get("x-forwarded-proto", "").split(",")[0].strip() == "https":
        risposta.raw_headers = [
            (k, v + b"; Secure" if k.lower() == b"set-cookie" and b"secure" not in v.lower() else v)
            for k, v in risposta.raw_headers
        ]
    return risposta


@app.on_event("startup")
def _semina_sviluppatori() -> None:
    """Crea i 2 account sviluppatori nel database se non esistono già (prima volta
    che l'app parte). Da quel momento in poi il database ha l'ultima parola: queste
    variabili d'ambiente servono solo come punto di partenza/recupero."""
    users.semina_sviluppatore(config.ADMIN1_USERNAME, config.ADMIN1_PASSWORD_HASH)
    users.semina_sviluppatore(config.ADMIN2_USERNAME, config.ADMIN2_PASSWORD_HASH)


_INTERVALLO_PROMEMORIA_SECONDI = 60


async def _ciclo_promemoria() -> None:
    """Gira per tutta la vita del server: ogni minuto guarda se qualche promemoria e'
    scaduto e manda la notifica push a chi l'ha attivata. Non blocca mai le richieste
    normali (e' un task separato); un errore qui non deve mai far cadere il server."""
    while True:
        try:
            # In un thread: push e database sono chiamate bloccanti e qui dentro
            # fermerebbero tutte le richieste degli utenti mentre partono le notifiche.
            for attivita in await asyncio.to_thread(_manda_promemoria_scaduti):
                lavoro = asyncio.create_task(_esegui_attivita(attivita))
                _LAVORI_IN_CORSO.add(lavoro)
                lavoro.add_done_callback(_LAVORI_IN_CORSO.discard)
        except Exception as exc:  # noqa: BLE001
            print(f"[promemoria] giro fallito: {exc!r}", file=sys.stderr)
        await asyncio.sleep(_INTERVALLO_PROMEMORIA_SECONDI)


async def _esegui_attivita(p: dict) -> None:
    """All'ora stabilita Jack fa il lavoro richiesto e lo lascia in una chat nuova (mai sul computer)."""
    user, richiesta = p["username"], promemoria.da_eseguire(p)
    ripresa = lavori.da_riprendere(richiesta)
    if ripresa:  # un lavoro in sottofondo interrotto da un riavvio del server: riparte
        conv_id, testo = ripresa
        try:
            if not await asyncio.to_thread(storage.ottieni_conversazione, user, conv_id):
                conv_id = (await asyncio.to_thread(storage.crea_conversazione, user, None))["id"]
            lavori.avvia(user, testo, conv_id)
            await asyncio.to_thread(storage.salva_messaggio, conv_id, "assistant",
                                    "🔄 Jack si era riavviato a metà lavoro: lo riprendo da capo, ti avviso quando ho finito.")
        except Exception as exc:  # noqa: BLE001
            print(f"[lavori] ripresa fallita: {exc!r}", file=sys.stderr)
        return
    try:
        conv = await asyncio.to_thread(storage.crea_conversazione, user, None)
        await asyncio.to_thread(storage.salva_messaggio, conv["id"], "user", f"⏰ {richiesta}")
        esito = await ai_router.chat_completion(
            [], f"E' l'ora di un'attività che ti avevo chiesto di fare: falla adesso e scrivi il risultato.\n{richiesta}",
            username=user, conv_id_corrente=conv["id"])
        await asyncio.to_thread(storage.salva_messaggio, conv["id"], "assistant", esito["reply"])
        await asyncio.to_thread(push.manda, user, "Jack", f"Ho fatto: {richiesta[:80]}", "/chat")
    except Exception as exc:  # noqa: BLE001
        print(f"[attivita] {p.get('id')} fallita: {exc!r}", file=sys.stderr)
        await asyncio.to_thread(push.manda, user, "Jack", f"Non sono riuscito a fare: {richiesta[:80]}", "/chat")


def _manda_promemoria_scaduti() -> list[dict]:
    attivita = []
    for p in promemoria.scaduti():
        # Ogni promemoria per conto suo: uno che fallisce non deve bloccare gli altri
        # (prima tornava primo in coda ogni minuto e fermava tutti quelli dopo).
        try:
            if promemoria.da_eseguire(p):
                if promemoria.completa(p):  # prima la prenotazione: non si esegue due volte
                    attivita.append(p)
            # Se nessun dispositivo l'ha ricevuta resta in attesa: la mostra l'app.
            elif push.manda(p["username"], "Jack", p["testo"], url="/chat"):
                promemoria.completa(p)
        except Exception as exc:  # noqa: BLE001
            print(f"[promemoria] invio di {p.get('id')} fallito: {exc!r}", file=sys.stderr)
    return attivita


@app.on_event("startup")
async def _avvia_ciclo_promemoria() -> None:
    asyncio.create_task(_ciclo_promemoria())
    asyncio.create_task(_ciclo_sveglia())


@app.on_event("shutdown")
def _salva_lavori_a_meta() -> None:
    """Render spegne il server a ogni aggiornamento: i lavori a meta' ripartono da soli dopo."""
    try:
        quanti = lavori.riprogramma_in_corso()
        if quanti:
            print(f"[lavori] {quanti} lavori riprogrammati per dopo il riavvio", file=sys.stderr)
    except Exception as exc:  # noqa: BLE001
        print(f"[lavori] riprogrammazione fallita: {exc!r}", file=sys.stderr)


# Render gratuito spegne il server dopo 15 minuti senza visite: con lui si fermerebbero i lavori in
# sottofondo, le risposte che girano ad app chiusa e i promemoria. Finche' c'e' qualcosa da fare il
# server "si visita da solo" (dall'indirizzo pubblico, che e' quello che Render conta) ogni 9 minuti.
# Senza niente in sospeso non lo fa: le ore gratuite del mese non si sprecano.
_INTERVALLO_SVEGLIA = 9 * 60


def _qualcosa_in_sospeso() -> bool:
    if lavori.attivi_totali() or _LAVORI_IN_CORSO:
        return True
    try:
        return promemoria.ce_ne_in_attesa()
    except Exception:  # noqa: BLE001 - nel dubbio meglio restare svegli
        return True


async def _ciclo_sveglia() -> None:
    indirizzo = os.environ.get("RENDER_EXTERNAL_URL", "").rstrip("/")
    if not indirizzo:  # sul PC o sul mini PC non si addormenta nessuno
        return
    async with httpx.AsyncClient(timeout=30) as client:
        while True:
            await asyncio.sleep(_INTERVALLO_SVEGLIA)
            try:
                if await asyncio.to_thread(_qualcosa_in_sospeso):
                    await client.get(f"{indirizzo}/salute")
            except Exception as exc:  # noqa: BLE001
                print(f"[sveglia] {exc!r}", file=sys.stderr)


# Azioni di gestione account decise da Jack in chat, in attesa che lo sviluppatore
# riconfermi la sua password (vedi /api/chat e /api/conferma-azione). In memoria:
# vivono al massimo 10 minuti, va bene perdere il resto a un riavvio del server.
_AZIONI_IN_SOSPESO: dict[str, dict] = {}
_AZIONE_TTL_MINUTI = 10


def _pulisci_azioni_scadute() -> None:
    adesso = datetime.now(timezone.utc)
    scadute = [t for t, a in _AZIONI_IN_SOSPESO.items() if a["scade"] <= adesso]
    for t in scadute:
        _AZIONI_IN_SOSPESO.pop(t, None)


# Azioni sul PC in attesa di conferma dell'utente (riquadro "Consenti / Non ora" in chat).
# Contengono lo stato del ragionamento di Jack: si riprende da li' dopo la risposta.
_PC_IN_SOSPESO: dict[str, dict] = {}
_PC_TTL_MINUTI = 15
_LOCALI = {"127.0.0.1", "::1", "localhost"}


def _indirizzo_client(request: Request) -> str:
    """Indirizzo di chi chiama, per il blocco dei tentativi di login. X-Forwarded-For lo scrive
    chi sta davanti a Jack (Render, tunnel) aggiungendo in fondo l'indirizzo vero: conta l'ultimo
    valore, perche' i precedenti li puo' inventare chi chiama. Sul PC, se chi chiama non e' il
    PC stesso (telefono in Wi-Fi) nessun proxy e' davanti: l'intestazione si ignora."""
    peer = request.client.host if request.client else "?"
    if config.DATI_LOCALI and peer not in _LOCALI:
        return peer
    inoltrato = request.headers.get("x-forwarded-for", "").split(",")[-1].strip()
    return inoltrato or peer


_HOST_LOCALI = {"127.0.0.1", "localhost", "[::1]"}


def _nome_host(request: Request) -> str:
    """Il nome usato per raggiungere il server (intestazione Host), senza la porta."""
    h = request.headers.get("host", "").strip().lower()
    if h.startswith("["):
        return h.split("]")[0] + "]"
    return h.rsplit(":", 1)[0] if ":" in h else h
_INTESTAZIONI_PROXY = ("x-forwarded-for", "x-forwarded-host", "x-real-ip", "forwarded", "cf-connecting-ip", "cf-ray")


def _richiesta_dal_pc_stesso(request: Request) -> bool:
    host = request.client.host if request.client else ""
    return host in _LOCALI and _nome_host(request) in _HOST_LOCALI and not any(h in request.headers for h in _INTESTAZIONI_PROXY)


def _pc_disponibile(request: Request, user: str | None) -> tuple[bool, str]:
    """Il controllo del PC esiste solo se: uso locale sul PC dell'utente, richiesta fatta dalla
    finestra locale (non dal telefono o da altri computer in rete), computer non di un altro account."""
    if not config.DATI_LOCALI:
        return False, "Il controllo del PC funziona solo nell'app installata sul tuo computer."
    host = request.client.host if request.client else ""
    nome_host = _nome_host(request)
    # Oltre all'indirizzo di chi chiama, conta il nome con cui e' stato raggiunto il server: un
    # tunnel (internet) o un altro computer in rete non usano mai 127.0.0.1/localhost.
    if host not in _LOCALI or nome_host not in _HOST_LOCALI or any(h in request.headers for h in _INTESTAZIONI_PROXY):
        return False, "Il controllo del PC si può usare solo dalla finestra di Jack sul computer stesso."
    if not _computer_suo(user, auth.get_current_role(request)):
        return False, "Questo computer è collegato a un altro account."
    return True, ""


def _computer_suo(user: str | None, ruolo: str | None) -> bool:
    """Per il computer su cui gira Jack: gli sviluppatori come prima, gli altri account solo se
    non e' gia' collegato a qualcun altro."""
    return collegamento_pc.permesso(user) and (ruolo == "sviluppatore" or not collegamento_pc.di_un_altro(user))


def _pc_attivo(request: Request, user: str | None) -> bool:
    ok, _ = _pc_disponibile(request, user)
    return ok and bool(user) and preferenze.ottieni(user)["controllo_pc"]


def _pulisci_pc_scaduti() -> None:
    adesso = datetime.now(timezone.utc)
    for t in [t for t, a in _PC_IN_SOSPESO.items() if a["scade"] <= adesso]:
        _PC_IN_SOSPESO.pop(t, None)


def _richiama_attenzione(user: str, remoto: bool) -> None:
    with contextlib.suppress(Exception):
        if not remoto:
            cornice.pensiero("Aspetto il tuo «Consenti» nella finestra di Jack")
            pc_avanzato.porta_davanti("Jack")
    with contextlib.suppress(Exception):  # sul telefono: una notifica, senza il testo dell'azione
        push.manda(user, "Jack aspetta il tuo «Consenti»", "Apri Jack per rispondere.", "/chat")


def _registra_pausa_pc(esito: dict, user: str, conv_id: str, msg_utente: str, e_primo: bool) -> dict:
    _pulisci_pc_scaduti()
    pid = secrets.token_urlsafe(16)
    pausa = esito["pausa_pc"]
    # Mentre Jack usa il PC la sua finestra sta dietro: la domanda va fatta vedere, non aspettata.
    threading.Thread(target=_richiama_attenzione, args=(user, bool(esito["stato"].get("pc_remoto"))), daemon=True).start()
    _PC_IN_SOSPESO[pid] = {
        "stato": esito["stato"], "user": user, "conv_id": conv_id, "msg_utente": msg_utente,
        "e_primo": e_primo, "scade": datetime.now(timezone.utc) + timedelta(minutes=_PC_TTL_MINUTI),
    }
    return {"conversation_id": conv_id, "reply": "", "pc_conferma": {
        "id": pid, "descrizione": pausa["descrizione"], "strumento": pausa["strumento"],
        "dettagli": pausa.get("dettagli", ""), "delicata": bool(pausa.get("delicata")),
        "azioni_fatte": esito.get("azioni_pc", []),
    }}


def _descrizione_azione(tool: str, argomenti: dict) -> str:
    username = argomenti.get("username", "")
    return {
        "crea_account_utente": f"Creare l'account '{username}'?",
        "blocca_account_utente": f"Bloccare l'account '{username}'?",
        "sblocca_account_utente": f"Sbloccare l'account '{username}'?",
        "elimina_account_utente": f"Eliminare definitivamente l'account '{username}'?",
        "imposta_limite_utente": f"Cambiare il limite di messaggi di '{username}'?",
    }.get(tool, "Confermi l'azione?")


def _require_user(request: Request) -> str | None:
    return auth.get_current_user(request)


def _require_sviluppatore(request: Request) -> str | None:
    user = auth.get_current_user(request)
    if user and auth.get_current_role(request) == "sviluppatore":
        return user
    return None


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    if _require_user(request):
        return RedirectResponse("/chat")
    return _pagina("login.html")


@app.post("/login")
async def login_submit(request: Request, background_tasks: BackgroundTasks, username: str = Form(...), password: str = Form(...),
                       codice: str = Form("")):
    ip = _indirizzo_client(request)
    attesa = auth.secondi_di_blocco(ip, username)
    if attesa:
        return HTMLResponse(
            (STATIC / "login.html").read_text(encoding="utf-8").replace(
                "<!--ERRORE-->", f'<p class="errore">Troppi tentativi sbagliati: riprova tra {attesa // 60 + 1} minuti.</p>'
            ),
            status_code=429,
        )
    try:
        ruolo = auth.verifica_login(username, password)
    except auth.LoginError as exc:
        auth.registra_fallimento(ip, username)
        return HTMLResponse(
            (STATIC / "login.html").read_text(encoding="utf-8").replace(
                "<!--ERRORE-->", f'<p class="errore">{exc}</p>'
            ),
            status_code=401,
        )
    if not due_passaggi.verifica(username, codice):
        if codice:
            auth.registra_fallimento(ip, username)
        messaggio = ("Codice sbagliato o già usato: aspetta quello nuovo." if codice
                     else "Serve anche il codice a sei cifre: riscrivi la password e aggiungi il codice.")
        campo = ('<input type="text" name="codice" placeholder="Codice (o codice di riserva)" inputmode="numeric" '
                 'autocomplete="one-time-code" autofocus required />')
        return HTMLResponse(
            (STATIC / "login.html").read_text(encoding="utf-8")
            .replace("<!--ERRORE-->", f'<p class="errore">{messaggio}</p>{campo}')
            .replace('placeholder="Utente"', f'placeholder="Utente" value="{html.escape(username)}"'),
            status_code=401,
        )
    auth.azzera_fallimenti(ip, username)
    token = auth.create_session_token(username, ruolo)
    # App sul PC: entrando con il tuo account, il PC si collega da solo a Jack online (stesso
    # accesso), cosi' dal telefono Jack puo' lavorarci. Solo dalla finestra sul PC stesso.
    if config.DATI_LOCALI and _richiesta_dal_pc_stesso(request):
        background_tasks.add_task(collegamento_pc.collega_in_automatico, config.SERVER_ONLINE, username, password, codice,
                                  ruolo != "sviluppatore")
    resp = RedirectResponse("/chat", status_code=303)
    resp.set_cookie(auth.COOKIE_NAME, token, max_age=auth.COOKIE_MAX_AGE, httponly=True, samesite="lax")
    return resp


@app.get("/invito/{token}")
def apri_invito(token: str):
    username = users.consuma_invito(token)
    if not username:
        return HTMLResponse(
            (STATIC / "login.html")
            .read_text(encoding="utf-8")
            .replace("<!--ERRORE-->", '<p class="errore">Link di invito non valido o scaduto.</p>'),
            status_code=404,
        )
    sess_token = auth.create_session_token(username, "utente")
    resp = RedirectResponse("/chat", status_code=303)
    resp.set_cookie(auth.COOKIE_NAME, sess_token, max_age=auth.COOKIE_MAX_AGE, httponly=True, samesite="lax")
    return resp


@app.get("/logout")
def logout(request: Request):
    sessione = auth.get_session(request)
    if sessione and sessione.get("s"):
        dispositivi.rimuovi(sessione["u"], sessione["s"])
    resp = RedirectResponse("/", status_code=303)
    resp.delete_cookie(auth.COOKIE_NAME)
    return resp


@app.get("/chat", response_class=HTMLResponse)
def chat_page(request: Request):
    user = _require_user(request)
    if not user:
        return RedirectResponse("/")
    risposta = _pagina("chat.html")
    # L'accesso si rinnova a ogni apertura: chi usa Jack non viene mai buttato fuori.
    sessione = auth.get_session(request)
    risposta.set_cookie(auth.COOKIE_NAME, auth.create_session_token(sessione["u"], sessione["r"], sessione.get("s")),
                        max_age=auth.COOKIE_MAX_AGE, httponly=True, samesite="lax")
    return risposta


@app.get("/code", response_class=HTMLResponse)
def code_page(request: Request):
    """Jack Code: la stessa app, in modalita' programmazione (vedi chat.js, MODO_CODE)."""
    user = _require_user(request)
    if not user:
        return RedirectResponse("/")
    return _pagina("chat.html")


@app.get("/schermo-remoto", response_class=HTMLResponse)
def pagina_schermo_remoto(request: Request):
    user = _require_user(request)
    if not user or auth.get_current_role(request) != "sviluppatore":
        return RedirectResponse("/")
    return _pagina("schermo-remoto.html")


@app.get("/admin", response_class=HTMLResponse)
def admin_page(request: Request):
    if not _require_sviluppatore(request):
        return RedirectResponse("/chat")
    return _pagina("admin.html")


def _target_e_sviluppatore(username: str) -> bool:
    utente = users.ottieni_utente(username)
    return bool(utente and users.e_sviluppatore(utente))


@app.get("/api/admin/utenti")
def api_admin_lista_utenti(request: Request):
    if not _require_sviluppatore(request):
        return JSONResponse({"error": "non autorizzato"}, status_code=403)
    utenti = users.elenca_utenti()
    adesso = datetime.now(timezone.utc)

    def scheda(u: dict) -> dict:
        # Solo quello che serve alla pagina: mai hash della password o token di invito.
        try:
            oggi = storage.conta_messaggi_oggi(u["username"])
        except Exception:  # noqa: BLE001
            oggi = None
        scade = u.get("invito_scade")
        try:
            invito_valido = bool(u.get("invito_token")) and datetime.fromisoformat(str(scade)) > adesso
        except (TypeError, ValueError):
            invito_valido = False
        return {
            "username": u["username"],
            "stato": u.get("stato", "attivo"),
            "bloccato_fino": u.get("bloccato_fino"),
            "limite_messaggi_giorno": u.get("limite_messaggi_giorno"),
            "creato_da": u.get("creato_da"),
            "created_at": u.get("created_at"),
            "attivato": bool(u.get("password_hash")),
            "invito_valido": invito_valido,
            "messaggi_oggi": oggi,
        }

    if not utenti:
        return {"utenti": []}
    with ThreadPoolExecutor(max_workers=min(8, len(utenti))) as pool:
        return {"utenti": list(pool.map(scheda, utenti))}


@app.post("/api/admin/utenti")
async def api_admin_crea_utente(request: Request):
    """Pulsante "Crea account" della gestione account: come chiederlo a Jack in chat."""
    user = _require_sviluppatore(request)
    if not user:
        return JSONResponse({"error": "non autorizzato"}, status_code=403)
    body = await _corpo_json(request)
    username = str(body.get("username") or "").strip()
    motivo = users.username_valido(username)
    if motivo:
        return JSONResponse({"error": motivo}, status_code=400)
    if users.ottieni_utente(username):
        return JSONResponse({"error": f"Esiste già un account «{username}»."}, status_code=409)
    limite = body.get("limite_messaggi_giorno", users.LIMITE_MESSAGGI_DEFAULT)
    try:
        limite = int(limite) if limite not in (None, "") else 0
    except (TypeError, ValueError):
        return JSONResponse({"error": "Il limite deve essere un numero (0 = nessun limite)."}, status_code=400)
    if limite < 0 or limite > 100000:
        return JSONResponse({"error": "Limite non valido."}, status_code=400)
    users.crea_utente(username, user, limite or None)
    token = users.genera_invito(username)
    return {"ok": True, "username": username, "link": f"{config.SITE_URL}/invito/{token}",
            "giorni": users.INVITO_VALIDO_GIORNI}


@app.post("/api/admin/utenti/{username}/blocca")
async def api_admin_blocca(request: Request, username: str):
    if not _require_sviluppatore(request):
        return JSONResponse({"error": "non autorizzato"}, status_code=403)
    if _target_e_sviluppatore(username):
        return JSONResponse({"error": "non puoi bloccare un account sviluppatore"}, status_code=403)
    body = await _corpo_json(request)
    try:
        durata_ore = int(body.get("durata_ore") or 0)
    except (TypeError, ValueError):
        return JSONResponse({"error": "Durata non valida."}, status_code=400)
    fino = datetime.now(timezone.utc) + timedelta(hours=int(durata_ore)) if durata_ore else None
    if not users.blocca_utente(username, fino):
        return JSONResponse({"error": "utente non trovato"}, status_code=404)
    return {"ok": True}


@app.post("/api/admin/utenti/{username}/sblocca")
def api_admin_sblocca(request: Request, username: str):
    if not _require_sviluppatore(request):
        return JSONResponse({"error": "non autorizzato"}, status_code=403)
    if not users.sblocca_utente(username):
        return JSONResponse({"error": "utente non trovato"}, status_code=404)
    return {"ok": True}


@app.post("/api/admin/utenti/{username}/invito")
def api_admin_nuovo_invito(request: Request, username: str):
    if not _require_sviluppatore(request):
        return JSONResponse({"error": "non autorizzato"}, status_code=403)
    if _target_e_sviluppatore(username):
        return JSONResponse({"error": "non applicabile a un account sviluppatore"}, status_code=403)
    token = users.genera_invito(username)
    if not token:
        return JSONResponse({"error": "utente non trovato"}, status_code=404)
    return {"link": f"{config.SITE_URL}/invito/{token}", "giorni": users.INVITO_VALIDO_GIORNI}


@app.patch("/api/admin/utenti/{username}")
async def api_admin_limite(request: Request, username: str):
    if not _require_sviluppatore(request):
        return JSONResponse({"error": "non autorizzato"}, status_code=403)
    if _target_e_sviluppatore(username):
        return JSONResponse({"error": "non puoi limitare un account sviluppatore"}, status_code=403)
    body = await _corpo_json(request)
    try:
        limite = int(body.get("limite_messaggi_giorno") or 0)
    except (TypeError, ValueError):
        return JSONResponse({"error": "Il limite deve essere un numero."}, status_code=400)
    if limite < 0 or limite > 100000:
        return JSONResponse({"error": "Limite non valido."}, status_code=400)
    if not users.imposta_limite(username, limite or None):
        return JSONResponse({"error": "utente non trovato"}, status_code=404)
    return {"ok": True}


@app.delete("/api/admin/utenti/{username}")
def api_admin_elimina(request: Request, username: str):
    if not _require_sviluppatore(request):
        return JSONResponse({"error": "non autorizzato"}, status_code=403)
    if _target_e_sviluppatore(username):
        return JSONResponse({"error": "non puoi eliminare un account sviluppatore"}, status_code=403)
    if not users.elimina_utente(username):
        return JSONResponse({"error": "utente non trovato"}, status_code=404)
    return {"ok": True}


MINIMO_PASSWORD = 8  # vale per le password nuove: quelle gia' scelte restano buone


@app.post("/api/imposta-password")
async def api_imposta_password(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    password = str(body.get("password") or "").strip()
    if len(password) < MINIMO_PASSWORD:
        return JSONResponse({"error": "password troppo corta (minimo 8 caratteri)"}, status_code=400)
    # Senza password attuale e' ammesso solo per la scelta obbligatoria della prima volta
    # (password provvisoria): per cambiarla dopo c'e' /api/cambia-password.
    if not (users.ottieni_utente(user) or {}).get("deve_cambiare_password"):
        return JSONResponse({"error": "Per cambiare la password serve quella attuale."}, status_code=403)
    users.imposta_password(user, password)
    return {"ok": True}


def _controlla_password(user: str, password: str) -> JSONResponse | None:
    """None se la password e' giusta; altrimenti la risposta d'errore (con pausa dopo 5 errori)."""
    chiave = f"pw:{user}"
    attesa = _pin_in_pausa(chiave)
    if attesa:
        return JSONResponse({"error": f"Troppi tentativi: riprova tra {attesa // 60 + 1} minuti."}, status_code=429)
    if not users.verifica_password(user, password or ""):
        _pin_errato(chiave)
        return JSONResponse({"error": "Password errata."}, status_code=401)
    _TENTATIVI_PIN.pop(chiave, None)
    return None


@app.get("/api/due-passaggi")
def api_due_passaggi(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"attivo": due_passaggi.attivo(user)}


@app.post("/api/due-passaggi/{azione}")
async def api_due_passaggi_azione(azione: str, request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    codice = str(body.get("codice") or "")
    if azione == "conferma":
        recuperi = due_passaggi.conferma(user, codice)
        if recuperi is None:
            return JSONResponse({"error": "Codice sbagliato: controlla che l'ora del telefono sia giusta."}, status_code=400)
        return {"ok": True, "recuperi": recuperi}
    if azione not in ("inizia", "spegni"):
        return JSONResponse({"error": "azione sconosciuta"}, status_code=404)
    errore = _controlla_password(user, str(body.get("password") or ""))
    if errore:
        return errore
    if azione == "inizia":
        if due_passaggi.attivo(user):
            return JSONResponse({"error": "È già acceso."}, status_code=400)
        segreto, link = due_passaggi.inizia(user)
        return {"segreto": segreto, "link": link}
    if not due_passaggi.verifica(user, codice):
        return JSONResponse({"error": "Codice sbagliato o già usato."}, status_code=400)
    due_passaggi.spegni(user)
    return {"ok": True}


@app.post("/api/cambia-password")
async def api_cambia_password(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    nuova = str(body.get("nuova") or "").strip()
    if len(nuova) < MINIMO_PASSWORD:
        return JSONResponse({"error": "La nuova password è troppo corta (minimo 8 caratteri)."}, status_code=400)
    errore = _controlla_password(user, body.get("attuale") or "")
    if errore:
        return errore
    users.imposta_password(user, nuova)
    return {"ok": True}


# --- Preferenze, memoria e dati personali (Impostazioni) -----------------------------

@app.get("/api/lavori")
def api_lavori(request: Request):
    """I lavori in sottofondo di chi e' collegato: in corso e finiti nelle ultime 24 ore."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"lavori": lavori.elenco(user)}


@app.post("/api/lavori/{lid}/ferma")
def api_ferma_lavoro(lid: str, request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not lavori.ferma(user, lid):
        return JSONResponse({"error": "lavoro non trovato o gia' finito"}, status_code=404)
    return {"ok": True}


@app.get("/api/promemoria/futuri")
def api_promemoria_futuri(request: Request):
    """Promemoria ancora da suonare: l'app del telefono li mette nella sua sveglia."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    dovuti = {p["id"] for p in promemoria.dovuti(user)}
    return {"promemoria": [{"id": p["id"], "testo": p["testo"], "quando": p["quando"]}
                           for p in promemoria.elenca(user) if p["id"] not in dovuti and not promemoria.da_eseguire(p)]}


@app.get("/api/promemoria/dovuti")
def api_promemoria_dovuti(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"promemoria": [{"id": p["id"], "testo": p["testo"]} for p in promemoria.dovuti(user)]}


@app.post("/api/promemoria/{pid}/visto")
def api_promemoria_visto(pid: str, request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    for p in promemoria.dovuti(user):
        if str(p["id"]) == pid:
            promemoria.completa(p)
    return {"ok": True}


@app.post("/api/profilo/compila")
async def api_profilo_compila(request: Request):
    """Nome completo e «come chiamarti» ricavati dall'account. Non sovrascrive quello
    che hai scritto tu, a meno che non chieda di rifarlo."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    rifai = bool((await _corpo_json(request)).get("rifai"))
    prefs = preferenze.ottieni(user)
    mancanti = [k for k in ("nome_completo", "nome_preferito") if rifai or not prefs[k]]
    if mancanti:
        email = ((users.ottieni_utente(user) or {}).get("email") or "").split("@")[0]
        trovato = await ai_router.indovina_nome(user, email)
        nuovi = {k: trovato[k] for k in mancanti if trovato.get(k)}
        if nuovi:
            prefs, _ = preferenze.imposta(user, nuovi)
    return {"preferenze": prefs, "trovato": bool(prefs["nome_completo"] or prefs["nome_preferito"])}


@app.get("/api/preferenze")
def api_preferenze(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"preferenze": preferenze.ottieni(user), "predefinite": preferenze.PREDEFINITE}


@app.get("/api/novita")
def api_novita(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"viste": preferenze.interni(user).get("_novita") or []}


@app.post("/api/novita")
async def api_novita_viste(request: Request):
    """Le novità già mostrate: restano sull'account, così non ricompaiono su un altro dispositivo."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    nuove = body.get("viste") if isinstance(body, dict) else None
    if not isinstance(nuove, list):
        return JSONResponse({"error": "richiesta non valida"}, status_code=400)
    nuove = [v for v in nuove[:100] if isinstance(v, str) and 0 < len(v) <= 40]

    def aggiorna(dati: dict) -> None:
        dati["_novita"] = list(dict.fromkeys([*(dati.get("_novita") or []), *nuove]))[-100:]

    await run_in_threadpool(preferenze.aggiorna_interni, user, aggiorna)
    return {"ok": True}


@app.patch("/api/preferenze")
async def api_aggiorna_preferenze(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    if not isinstance(body, dict):
        return JSONResponse({"error": "richiesta non valida"}, status_code=400)
    nuove, errore = preferenze.imposta(user, body)
    if errore:
        return JSONResponse({"error": errore}, status_code=400)
    if "icona_app" in body and config.DATI_LOCALI:
        _segna_icona_windows(nuove["icona_app"])
    return {"preferenze": nuove}


def _segna_icona_windows(icona: str) -> None:
    """Jack su Windows: app_jack.py legge questo file all'avvio per l'icona della finestra,
    della barra delle applicazioni e dei collegamenti."""
    try:
        cartella = Path(config.DATI_LOCALI_DIR)
        cartella.mkdir(exist_ok=True)
        (cartella / "icona_app.txt").write_text(icona, encoding="utf-8")
    except OSError:
        pass


@app.get("/manifest.webmanifest")
def manifest_app(request: Request):
    """Il manifest dell'app installabile, con l'icona scelta dall'utente nelle impostazioni
    (la pagina lo chiede con crossorigin="use-credentials", quindi arriva il cookie)."""
    dati = json.loads((STATIC / "manifest.json").read_text(encoding="utf-8"))
    user = _require_user(request)
    icona = preferenze.ottieni(user).get("icona_app", "atomo") if user else "atomo"
    if icona in preferenze.ICONE_APP and icona != "atomo":
        dati["icons"] = [
            {"src": f"/static/icons/app/{icona}-{lato}.png", "sizes": f"{lato}x{lato}", "type": "image/png", "purpose": uso}
            for uso in ("any", "maskable") for lato in (192, 512)
        ]
    return JSONResponse(dati, media_type="application/manifest+json", headers={"Cache-Control": "no-cache"})


@app.get("/api/memoria")
def api_memoria(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"fatti": [{"id": f["id"], "testo": f["testo"], "created_at": f.get("created_at")} for f in memoria.elenca_fatti(ai_router._chiave_memoria(user))]}


@app.delete("/api/memoria/{fatto_id}")
def api_elimina_fatto(request: Request, fatto_id: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not memoria.elimina_fatto(ai_router._chiave_memoria(user), fatto_id):
        return JSONResponse({"error": "informazione non trovata"}, status_code=404)
    return {"ok": True}


@app.post("/api/memoria/cancella-tutto")
async def api_cancella_memoria(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    errore = _controlla_password(user, body.get("password") or "")
    if errore:
        return errore
    return {"eliminate": memoria.elimina_tutti(ai_router._chiave_memoria(user))}


@app.get("/api/esporta")
def api_esporta(request: Request):
    """Scarica tutti i dati dell'utente in un file JSON. Le chat protette dal PIN
    entrano solo se il PIN e' stato inserito."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    sbloccato = auth.pin_sbloccato(request, user)
    protette = storage.conv_bloccate(user)
    profilo = users.ottieni_utente(user) or {}
    chat, escluse = [], 0
    for c in storage.elenca_conversazioni(user):
        if c["id"] in protette and not sbloccato:
            escluse += 1
            continue
        chat.append({
            "titolo": c["title"], "progetto": c.get("project_id"), "fissata": bool(c.get("pinned")),
            "messaggi": [{"ruolo": m["role"], "testo": m["content"]} for m in storage.tutti_messaggi(c["id"])],
        })
    progetti = [
        {"id": p["id"], "nome": p["name"], "istruzioni": p.get("instructions", "")}
        for p in storage.elenca_progetti(user) if not (p.get("locked") and not sbloccato)
    ]
    dati = {
        "esportato_il": datetime.now(timezone.utc).isoformat(),
        "account": {"utente": user, "email": profilo.get("email")},
        "preferenze": preferenze.ottieni(user),
        "memoria": [f["testo"] for f in memoria.elenca_fatti(ai_router._chiave_memoria(user))],
        "progetti": progetti,
        "conversazioni": chat,
        "conversazioni_protette_escluse": escluse,
    }
    return JSONResponse(dati, headers={"Content-Disposition": 'attachment; filename="jack-i-miei-dati.json"'})


@app.post("/api/cancella-chat")
async def api_cancella_chat(request: Request):
    """Elimina tutte le chat dell'utente (non i progetti). Chiede la password. Le chat
    protette dal PIN si eliminano solo se sbloccate."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    errore = _controlla_password(user, body.get("password") or "")
    if errore:
        return errore
    sbloccato = auth.pin_sbloccato(request, user)
    protette = storage.conv_bloccate(user)
    eliminate = saltate = 0
    for c in storage.elenca_conversazioni(user):
        if c["id"] in protette and not sbloccato:
            saltate += 1
            continue
        storage.elimina_conversazione(user, c["id"])
        eliminate += 1
    return {"eliminate": eliminate, "saltate": saltate}


@app.post("/api/mia-email")
async def api_mia_email(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    email = str(body.get("email") or "").strip()
    if "@" not in email or "." not in email.split("@")[-1]:
        return JSONResponse({"error": "indirizzo email non valido"}, status_code=400)
    users.imposta_email(user, email)
    return {"ok": True}


# --- Collegamento PC (Jack Code) ---

# Risposte in preparazione, per utente: {conv_id: inizio}. Il lavoro continua sul server anche
# se la pagina si chiude, e il risultato viene salvato nella conversazione.
_IN_CORSO: dict[str, dict[str, float]] = {}
_TESTI_IN_CORSO: dict[tuple, str] = {}


def _file_del_pannello(user: str, request: Request):
    """Cartelle e impostazioni per leggere o scrivere un file dal pannello (stesse regole di Jack sul PC)."""
    prefs = preferenze.ottieni(user)
    if not prefs["controllo_pc"]:
        raise ValueError("Il controllo del PC è spento (Impostazioni → Dispositivi).")
    includi = _target_e_sviluppatore(user) and bool(prefs.get("jack_modifica_se_stesso")) and config.e_proprietario(user)
    return prefs, pc.cartelle_effettive(prefs["cartelle_pc"], includi_cartella_jack=includi)


@app.get("/api/pannello/file")
async def api_pannello_file_leggi(request: Request, percorso: str = "", pc_nome: str = ""):
    """Il pannello di Jack Code: un file di testo, da vedere e modificare. I valori segreti restano nascosti
    e un file che li contiene si puo' solo leggere: salvarlo scriverebbe i segnaposto al posto dei valori."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not collegamento_pc.permesso(user):
        return JSONResponse({"error": "Accedi con un account attivo."}, status_code=403)
    try:
        prefs, cartelle = _file_del_pannello(user, request)
        if _pc_disponibile(request, user)[0]:
            def leggi():
                p = pc.risolvi(percorso, cartelle)
                testo = pc._leggi_testo(p)
                mascherato = segreti.maschera(testo, segreti.e_file_segreto(p.name))
                return str(p), p.name, mascherato, mascherato != testo
            percorso_vero, nome, testo, segnato = await asyncio.to_thread(leggi)
        else:
            risposta, _ = await collegamento_pc.esegui(user, "pc_leggi_file", {"percorso": percorso, "pc": pc_nome}, prefs["cartelle_pc"])
            if risposta.startswith("ERRORE"):
                raise ValueError(risposta[7:].strip(" :"))
            testa, _, testo = risposta.partition(":\n")
            percorso_vero = testa.removeprefix("Contenuto di ").strip()
            nome = Path(percorso_vero).name
            originale = testo
            testo = segreti.maschera(testo, segreti.e_file_segreto(nome))  # doppia sicurezza: anche dal PC remoto
            segnato = testo != originale or "[[SEGRETO_" in testo or "[… file lungo" in testo
    except (pc.PCError, ValueError) as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    return JSONResponse({
        "percorso": percorso_vero, "nome": nome, "testo": testo, "sola_lettura": segnato,
        "motivo": "Contiene valori segreti (o è molto lungo): li vedi nascosti e non si modifica da qui." if segnato else "",
        "pc": pc_nome,
    }, headers={"Cache-Control": "no-store"})


@app.post("/api/pannello/file")
async def api_pannello_file_salva(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not collegamento_pc.permesso(user):
        return JSONResponse({"error": "Accedi con un account attivo."}, status_code=403)
    corpo = await _corpo_json(request)
    percorso, testo = str(corpo.get("percorso") or ""), corpo.get("testo")
    if not percorso or not isinstance(testo, str):
        return JSONResponse({"error": "Manca il percorso o il testo."}, status_code=400)
    try:
        prefs, cartelle = _file_del_pannello(user, request)
        if "[[SEGRETO_" in testo:
            raise ValueError("Questo file contiene valori nascosti: non lo salvo da qui per non cancellarli.")
        if _pc_disponibile(request, user)[0]:
            await asyncio.to_thread(pc.scrivi_file, percorso, testo, cartelle)
        else:
            risposta, _ = await collegamento_pc.esegui(
                user, "pc_scrivi_file", {"percorso": percorso, "contenuto": testo, "pc": str(corpo.get("pc") or "")}, prefs["cartelle_pc"])
            if risposta.startswith("ERRORE"):
                raise ValueError(risposta[7:].strip(" :"))
    except (pc.PCError, ValueError) as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    return {"ok": True}


@app.post("/api/pannello/sql")
async def api_pannello_sql(request: Request):
    """Prova di una query SQL nel pannello: database in memoria, mai su file."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    corpo = await _corpo_json(request)
    testo = str(corpo.get("testo") or "")
    if not testo.strip() or len(testo) > 200_000:
        return JSONResponse({"error": "Scrivi del SQL (al massimo 200 mila caratteri)."}, status_code=400)
    return await asyncio.to_thread(sql_prova.esegui, testo)


@app.get("/api/code/attivita")
def api_code_attivita(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    adesso = time.time()
    voci = []
    for cid, inizio in list(_IN_CORSO.get(user, {}).items()):
        c = storage.ottieni_conversazione(user, cid) or {}
        if storage.conversazione_bloccata(user, cid):
            continue
        voci.append({"id": cid, "titolo": c.get("title") or "", "secondi": int(adesso - inizio)})
    return {"attivita": voci}


@app.get("/api/pc/collegamento")
def api_pc_collegamento(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    locale, _ = _pc_disponibile(request, user)
    return {
        **collegamento_pc.stato(user),
        "sviluppatore": auth.get_current_role(request) == "sviluppatore",
        "pc_qui": locale,
        "controllo": locale and preferenze.ottieni(user)["controllo_pc"],
        "agente": collegamento_pc.stato_agente() if locale else None,
    }


@app.patch("/api/pc/computer/{host}")
async def api_pc_rinomina(host: str, request: Request):
    user = _require_user(request)
    if not collegamento_pc.permesso(user):
        return JSONResponse({"error": "non autorizzato"}, status_code=403)
    try:
        await run_in_threadpool(collegamento_pc.rinomina, user, host, str((await _corpo_json(request)).get("nome") or ""))
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    return {"computer": collegamento_pc.computer(user)}


@app.delete("/api/pc/computer/{host}")
def api_pc_dimentica(host: str, request: Request):
    user = _require_user(request)
    if not collegamento_pc.permesso(user):
        return JSONResponse({"error": "non autorizzato"}, status_code=403)
    collegamento_pc.dimentica(user, host)
    return {"computer": collegamento_pc.computer(user)}


@app.get("/api/pc/installa")
def api_pc_installa(request: Request, sistema: str = ""):
    """Il programmino che collega un computer nuovo (Windows o Mac) con un doppio clic."""
    user = _require_user(request)
    if not collegamento_pc.permesso(user):
        return JSONResponse({"error": "Accedi con un account attivo per collegare un computer."}, status_code=403)
    server = str(request.base_url).rstrip("/") if config.SITE_URL.endswith(".local") else config.SITE_URL.rstrip("/")
    mac = sistema == "mac" or (not sistema and "Macintosh" in request.headers.get("user-agent", ""))
    try:
        fa = collegamento_pc.installatore_mac if mac else collegamento_pc.installatore
        testo = fa(server, user, collegamento_pc.nuovo_codice(user))
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    return Response(testo, media_type="application/octet-stream",
                    headers={"Content-Disposition": f'attachment; filename="{"Collega-questo-Mac.zip" if mac else "Collega-questo-PC.bat"}"',
                             "Cache-Control": "no-store"})


@app.post("/api/pc/accedi-agente")
async def api_pc_accedi_agente(request: Request):
    """Il PC entra con l'account Jack (nome e password scritti dall'utente sul PC, una volta)
    e riceve il codice segreto del collegamento, che resta salvato solo sul PC."""
    body = await _corpo_json(request)
    username = str(body.get("username") or "").strip()
    password = str(body.get("password") or "")
    ip = _indirizzo_client(request)
    attesa = auth.secondi_di_blocco(ip, username)
    if attesa:
        return JSONResponse({"error": f"Troppi tentativi sbagliati: riprova tra {attesa // 60 + 1} minuti."}, status_code=429)
    try:
        await run_in_threadpool(auth.verifica_login, username, password)
    except auth.LoginError as exc:
        auth.registra_fallimento(ip, username)
        return JSONResponse({"error": str(exc)}, status_code=401)
    # Il codice e' appena stato usato per entrare nell'app sul PC: qui vale ancora per i suoi 30 secondi.
    if not due_passaggi.verifica(username, str(body.get("codice") or ""), consuma=False):
        return JSONResponse({"error": "Hai l'accesso in due passaggi: esci e rientra in Jack sul PC, si collega da solo."},
                            status_code=401)
    auth.azzera_fallimenti(ip, username)
    try:
        return {"codice": collegamento_pc.nuovo_codice(username)}
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=403)


@app.post("/api/pc/collega-a-server")
async def api_pc_collega_a_server(request: Request):
    """Dalla finestra di Jack sul PC: collega QUESTO PC al tuo account Jack online (Render o
    mini PC), con nome e password una volta sola. Poi resta collegato da solo, anche a
    finestra chiusa e dopo un riavvio."""
    user = _require_user(request)
    ok, motivo = _pc_disponibile(request, user)
    if not ok:
        return JSONResponse({"error": motivo}, status_code=403)
    body = await _corpo_json(request)
    if body.get("scollega"):
        collegamento_pc.togli_config_agente()
        await run_in_threadpool(collegamento_pc.imposta_avvio_automatico, False)
        return {"ok": True}
    server = str(body.get("server") or "").strip().rstrip("/")
    username = str(body.get("username") or "").strip()
    password = str(body.get("password") or "")
    if not server.startswith(("https://", "http://")) or not username or not password:
        return JSONResponse({"error": "Servono l'indirizzo di Jack online, il tuo nome utente e la password."}, status_code=400)
    try:
        codice = await collegamento_pc.chiedi_codice(server, username, password)
    except (ValueError, httpx.HTTPError) as exc:
        return JSONResponse({"error": f"Collegamento non riuscito: {exc}"}, status_code=400)
    collegamento_pc.salva_config_agente(server, codice, username)
    await run_in_threadpool(collegamento_pc.imposta_avvio_automatico, True)
    collegamento_pc.avvia_agente()
    return {"ok": True}


@app.websocket("/ws/pc-agente")
async def ws_pc_agente(websocket: WebSocket):
    utente = collegamento_pc.utente_da_codice(websocket.headers.get("x-codice-pc", ""))
    if not utente:
        await websocket.close(code=4401)
        return
    await websocket.accept()
    await collegamento_pc.gestisci_agente(websocket, utente, websocket.headers.get("x-nome-pc", "PC"),
                                          websocket.headers.get("x-sistema-pc", ""))


async def _ciclo_copie() -> None:
    """Sul PC di casa: una copia del database al giorno, senza rallentare niente."""
    await asyncio.sleep(90)
    while True:
        try:
            await asyncio.to_thread(copia.fai)
        except Exception:
            pass  # si riprova al giro dopo
        await asyncio.sleep(6 * 3600)


@app.on_event("startup")
async def _avvia_copie() -> None:
    if copia.serve():
        asyncio.create_task(_ciclo_copie())


@app.on_event("startup")
async def _avvia_agente_pc() -> None:
    if config.DATI_LOCALI:
        collegamento_pc.avvia_agente()


# --- Conversazione vocale ---


@app.get("/api/voce/voci")
def api_voci(request: Request):
    if not _require_user(request):
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"voci": voce.VOCI}


@app.post("/api/voce/parla")
async def api_voce_parla(request: Request):
    """Mp3 con la voce scelta dall'utente (o quella indicata, per l'anteprima)."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    # Voce e velocita' arrivano dall'app: leggere le preferenze a ogni frase rallentava.
    prefs = {} if body.get("voce") and body.get("velocita") else preferenze.ottieni(user)
    try:
        audio = await voce.parla(
            str(body.get("testo") or "")[:6000],
            str(body.get("voce") or prefs.get("voce") or voce.VOCE_PREDEFINITA),
            str(body.get("velocita") or prefs.get("velocita_voce") or "normale"),
        )
    except voce.VoceError as exc:
        return JSONResponse({"error": str(exc)}, status_code=503)
    return Response(audio, media_type="audio/mpeg", headers={"Cache-Control": "no-store"})


# Meteo per l'atmosfera viva (neve, pioggia, nuvole dietro la chat): Open-Meteo, gratuito e senza chiave.
_METEO_CIELO: dict[tuple[float, float], tuple[float, dict]] = {}


@app.post("/api/atmosfera")
async def api_atmosfera(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    try:
        corpo = await request.json()
        lat, lon = float(corpo["lat"]), float(corpo["lon"])
    except (ValueError, KeyError, TypeError):
        return JSONResponse({"error": "Posizione non valida."}, status_code=400)
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return JSONResponse({"error": "Posizione non valida."}, status_code=400)
    chiave = (round(lat, 1), round(lon, 1))
    adesso = time.time()
    salvato = _METEO_CIELO.get(chiave)
    if salvato and adesso - salvato[0] < 900:
        return salvato[1]
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            r = await client.get("https://api.open-meteo.com/v1/forecast", params={
                "latitude": chiave[0], "longitude": chiave[1], "timezone": "auto",
                "current": "temperature_2m,weather_code,wind_speed_10m,cloud_cover",
            })
            r.raise_for_status()
            c = r.json().get("current") or {}
    except (httpx.HTTPError, ValueError):
        return JSONResponse({"error": "Meteo non disponibile."}, status_code=503)
    dati = {"codice": c.get("weather_code"), "temperatura": c.get("temperature_2m"),
            "vento": c.get("wind_speed_10m"), "nuvole": c.get("cloud_cover")}
    if len(_METEO_CIELO) > 500:
        _METEO_CIELO.clear()
    _METEO_CIELO[chiave] = (adesso, dati)
    return dati


@app.post("/api/voce/trascrivi")
async def api_voce_trascrivi(request: Request, audio: UploadFile = File(...), lingua: str = Form("it")):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    dati = await audio.read()
    if not dati or len(dati) > 15 * 1024 * 1024:
        return JSONResponse({"error": "Audio vuoto o troppo lungo."}, status_code=400)
    try:
        testo = await voce.trascrivi(dati, audio.filename or "voce.webm", lingua if lingua in ("it", "en", "es", "fr", "de") else "it")
    except (voce.VoceError, attachments.AttachmentError) as exc:
        return JSONResponse({"error": str(exc)}, status_code=503)
    return {"testo": testo}


_ULTIMA_PROVA_EMAIL: dict[str, float] = {}


@app.post("/api/email-prova")
async def api_email_prova(request: Request):
    """Manda un'email di prova all'indirizzo di recupero: cosi' si vede subito se arriva."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    email = ((users.ottieni_utente(user) or {}).get("email") or "").strip()
    if not email:
        return JSONResponse({"error": "Prima salva la tua email di recupero."}, status_code=400)
    adesso = time.time()
    if adesso - _ULTIMA_PROVA_EMAIL.get(user, 0) < 60:
        return JSONResponse({"error": "Aspetta un minuto prima di mandarne un'altra."}, status_code=429)
    _ULTIMA_PROVA_EMAIL[user] = adesso
    try:
        await email_sender.invia_email_prova(email)
    except email_sender.EmailError as exc:
        return JSONResponse({"error": str(exc)}, status_code=503)
    return {"ok": True, "messaggio": f"Email di prova inviata a {email}: controlla anche lo spam."}


@app.get("/password-dimenticata", response_class=HTMLResponse)
def pagina_password_dimenticata():
    return _pagina("password-dimenticata.html")


@app.post("/api/password-dimenticata")
async def api_password_dimenticata(request: Request):
    body = await _corpo_json(request)
    email = str(body.get("email") or "").strip()
    messaggio_generico = "Se l'indirizzo è collegato a un account, riceverai un'email con le istruzioni."
    utente = users.trova_da_email(email) if email else None
    if utente:
        token = users.genera_reset(utente["username"])
        link = f"{config.SITE_URL}/reset-password/{token}"
        try:
            await email_sender.invia_email_reset(email, link)
        except email_sender.EmailError as exc:
            return JSONResponse({"error": str(exc)}, status_code=503)
    return {"ok": True, "messaggio": messaggio_generico}


@app.get("/reset-password/{token}", response_class=HTMLResponse)
def pagina_reset_password(token: str):
    return _pagina("reset-password.html")


@app.post("/api/reset-password")
async def api_reset_password(request: Request):
    body = await _corpo_json(request)
    token = body.get("token", "")
    password = str(body.get("password") or "").strip()
    if len(password) < MINIMO_PASSWORD:
        return JSONResponse({"error": "password troppo corta (minimo 8 caratteri)"}, status_code=400)
    username = users.consuma_reset(token)
    if not username:
        return JSONResponse({"error": "link non valido o scaduto: richiedine uno nuovo"}, status_code=404)
    users.imposta_password(username, password)
    if due_passaggi.attivo(username):  # il link via email non salta il secondo passaggio: si rientra dal modulo
        return JSONResponse({"ok": True})
    utente = users.ottieni_utente(username)
    sess_token = auth.create_session_token(username, utente["ruolo"])
    resp = JSONResponse({"ok": True})
    resp.set_cookie(auth.COOKIE_NAME, sess_token, max_age=auth.COOKIE_MAX_AGE, httponly=True, samesite="lax")
    return resp


@app.get("/media/{nome}")
def serve_media(request: Request, nome: str):
    # I media generati (immagini/video creati da Jack) sono accessibili solo da
    # chi è loggato: non sono URL pubblici.
    if not _require_user(request):
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    risultato = media.ottieni_media(nome)
    if not risultato:
        return JSONResponse({"error": "media non trovato"}, status_code=404)
    content_type, dati = risultato
    return Response(content=dati, media_type=content_type, headers={"Cache-Control": "private, max-age=86400"})


@app.get("/api/mio-utilizzo")
def api_mio_utilizzo(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    profilo = users.ottieni_utente(user) or {}
    return {
        "secondi_oggi": storage.tempo_utilizzo_oggi(user),
        "messaggi_oggi": storage.conta_messaggi_oggi(user),
        "uso": dispositivi.utilizzo(user),
        "limite_messaggi_giorno": profilo.get("limite_messaggi_giorno"),
        "email": profilo.get("email"),
    }


@app.post("/api/presenza")
async def api_presenza(request: Request):
    """Battito dell'app aperta: registra il dispositivo e il tempo di utilizzo."""
    sessione = auth.get_session(request)
    if not sessione:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    try:
        secondi = max(0, min(60, int((await _corpo_json(request)).get("secondi") or 0)))
    except (TypeError, ValueError):
        secondi = 0
    if sessione.get("s"):
        await asyncio.to_thread(dispositivi.segna, sessione["u"], sessione["s"],
                                request.headers.get("user-agent", ""), secondi)
    return {"ok": True}


@app.get("/api/dispositivi")
def api_dispositivi(request: Request):
    sessione = auth.get_session(request)
    if not sessione:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"dispositivi": dispositivi.elenco(sessione["u"], sessione.get("s"))}


@app.delete("/api/dispositivi/{sid}")
def api_scollega_dispositivo(sid: str, request: Request):
    sessione = auth.get_session(request)
    if not sessione:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if sid == sessione.get("s"):
        return JSONResponse({"error": "Per scollegare questo dispositivo usa «Esci da Jack»."}, status_code=400)
    dispositivi.rimuovi(sessione["u"], sid)
    return {"ok": True}


@app.post("/api/conferma-azione")
async def api_conferma_azione(request: Request):
    user = _require_sviluppatore(request)
    if not user:
        return JSONResponse({"error": "non autorizzato"}, status_code=403)
    body = await _corpo_json(request)
    azione_id = body.get("id", "")
    password = body.get("password", "")

    _pulisci_azioni_scadute()
    azione = _AZIONI_IN_SOSPESO.get(azione_id)
    if not azione or azione["creato_da"] != user:
        return JSONResponse({"error": "azione non trovata o scaduta: chiedi di nuovo a Jack"}, status_code=404)

    ip = _indirizzo_client(request)
    attesa = auth.secondi_di_blocco(ip, user)
    if attesa:
        return JSONResponse({"error": f"Troppi tentativi sbagliati: riprova tra {attesa // 60 + 1} minuti."}, status_code=429)
    if not auth.verifica_password_sviluppatore(user, password):
        auth.registra_fallimento(ip, user)
        return JSONResponse({"error": "password errata"}, status_code=401)
    auth.azzera_fallimenti(ip, user)

    _AZIONI_IN_SOSPESO.pop(azione_id, None)
    risultato = await ai_router.esegui_azione_admin(azione["tool"], azione["argomenti"], creato_da=user)
    storage.salva_messaggio(azione["conv_id"], "assistant", risultato)
    return {"reply": risultato, "conversation_id": azione["conv_id"]}


@app.post("/api/pc/conferma")
async def api_pc_conferma(request: Request):
    user = _require_user(request)
    if not collegamento_pc.permesso(user):
        return JSONResponse({"error": "non autorizzato"}, status_code=403)
    body = await _corpo_json(request)
    _pulisci_pc_scaduti()
    rec = _PC_IN_SOSPESO.pop(str(body.get("id", "")), None)
    if not rec or rec["user"] != user:
        return JSONResponse({"error": "richiesta scaduta o già gestita: chiedi di nuovo a Jack"}, status_code=404)
    consenti = body.get("consenti") is True
    remoto = rec["stato"].get("pc_remoto")
    if consenti and not (collegamento_pc.collegato(user) if remoto else _pc_attivo(request, user)):
        return JSONResponse({"error": "Il controllo del PC non è più attivo."}, status_code=403)
    if body.get("stream") is True:
        return _flusso_conferma(rec, user, consenti)
    return await _concludi_conferma(rec, user, consenti)


_LAVORI_IN_CORSO: set = set()  # un lavoro lungo va avanti anche se il telefono si spegne


def _flusso_conferma(rec: dict, user: str, consenti: bool) -> StreamingResponse:
    coda: asyncio.Queue = asyncio.Queue()

    async def lavoro():
        ai_router._EVENTI.set(lambda tipo, dato="": coda.put_nowait((tipo, dato)))
        try:
            esito = await _concludi_conferma(rec, user, consenti)
            if isinstance(esito, JSONResponse):
                coda.put_nowait(("fine", {"status": esito.status_code, "corpo": json.loads(esito.body)}))
            else:
                coda.put_nowait(("fine", {"status": 200, "corpo": esito}))
        except Exception as exc:  # noqa: BLE001
            coda.put_nowait(("fine", {"status": 500, "corpo": {"error": f"Errore interno: {exc}"}}))

    async def generatore():
        task = asyncio.create_task(lavoro())
        _LAVORI_IN_CORSO.add(task)
        task.add_done_callback(_LAVORI_IN_CORSO.discard)
        while True:
            try:
                tipo, dato = await asyncio.wait_for(coda.get(), timeout=15)
            except asyncio.TimeoutError:
                yield b": ping\n\n"
                continue
            yield _sse(tipo, dato)
            if tipo == "fine":
                return

    return StreamingResponse(generatore(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


async def _concludi_conferma(rec: dict, user: str, consenti: bool):
    conv_id = rec["conv_id"]
    try:
        esito = await ai_router.riprendi_pc(rec["stato"], consenti)
    except ai_router.AIRouterError as exc:
        return JSONResponse({"error": str(exc)}, status_code=502)
    if esito.get("pausa_pc"):
        return _registra_pausa_pc(esito, user, conv_id, rec["msg_utente"], rec["e_primo"])
    reply = esito["reply"]
    storage.salva_messaggio(conv_id, "assistant", reply)
    risposta = {"reply": reply, "conversation_id": conv_id}
    if rec["e_primo"]:
        scambio = [{"role": "user", "content": rec["msg_utente"]}, {"role": "assistant", "content": reply}]
        titolo = await _genera_e_salva_titolo(conv_id, scambio)
        if titolo:
            risposta["title"] = titolo
    return risposta


@app.get("/api/telefono/stato")
def api_telefono_stato(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not config.DATI_LOCALI:
        return {"disponibile": False, "motivo": "Disponibile nell'app installata sul tuo computer."}
    host = request.client.host if request.client else ""
    if host not in _LOCALI or any(h in request.headers for h in _INTESTAZIONI_PROXY):
        return {"disponibile": False, "motivo": "Questa impostazione si cambia dal computer su cui gira Jack."}
    url = telefono.indirizzo()
    risposta = {"disponibile": True, "richiesto": telefono.richiesto(), "attivo": telefono.attivo_ora(), "url": url}
    if url and telefono.attivo_ora():
        risposta["qr"] = telefono.qr_svg(url)
    return risposta


@app.post("/api/telefono/imposta")
async def api_telefono_imposta(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    ok, motivo = _pc_disponibile(request, user)
    if not ok:  # stesse regole del controllo del PC: solo dalla finestra locale e da uno sviluppatore
        return JSONResponse({"error": motivo}, status_code=403)
    try:
        dati = await _corpo_json(request)
    except Exception:  # noqa: BLE001
        dati = {}
    telefono.imposta(bool(dati.get("attivo")))
    return {"ok": True, "richiesto": telefono.richiesto(), "attivo": telefono.attivo_ora()}


# --- Controllo remoto del PC in tempo reale (video + click/testo dal telefono) -----
# L'accensione/spegnimento (come "Jack sul telefono") si fa solo dalla finestra sul PC
# stesso: _pc_disponibile lo garantisce. Il collegamento vero e proprio (sotto, websocket)
# arriva invece DAL telefono sulla rete di casa: lì il controllo è sviluppatore+rete locale+
# interruttore acceso, non "richiesta fatta da localhost" (il telefono non lo è mai).

@app.get("/api/schermo/stato")
def api_schermo_stato(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    ok, motivo = _pc_disponibile(request, user)
    if not ok:
        return {"disponibile": False, "motivo": motivo}
    prefs = preferenze.ottieni(user)
    risposta = {
        "disponibile": schermo_remoto.disponibile(),
        "motivo": "" if schermo_remoto.disponibile() else "Mancano dei componenti sul server (mss/pyautogui): reinstalla le dipendenze.",
        "attivo": bool(prefs.get("controllo_remoto_video")),
        "telefono_attivo": telefono.attivo_ora(),
    }
    url_base = telefono.indirizzo()
    if risposta["attivo"] and risposta["telefono_attivo"] and url_base:
        risposta["qr"] = telefono.qr_svg(f"{url_base}/schermo-remoto")
    return risposta


@app.post("/api/schermo/imposta")
async def api_schermo_imposta(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    ok, motivo = _pc_disponibile(request, user)
    if not ok:
        return JSONResponse({"error": motivo}, status_code=403)
    try:
        dati = await _corpo_json(request)
    except Exception:  # noqa: BLE001
        dati = {}
    _, errore = preferenze.imposta(user, {"controllo_remoto_video": bool(dati.get("attivo"))})
    if errore:
        return JSONResponse({"error": errore}, status_code=400)
    return {"ok": True}


def _schermo_ws_autorizzato(websocket: WebSocket) -> str | None:
    """None se il collegamento non è autorizzato (sessione, ruolo, rete locale attiva,
    interruttore acceso): stessa idea di _pc_disponibile ma per chi si collega DAL
    telefono (mai da 127.0.0.1), quindi niente controllo sull'indirizzo del chiamante -
    conta solo che Jack sia configurato per ascoltare sulla rete di casa."""
    if not config.DATI_LOCALI or not telefono.attivo_ora():
        return None
    sessione = auth.read_session(websocket.cookies.get(auth.COOKIE_NAME, ""))
    if not sessione or not _computer_suo(sessione.get("u"), sessione.get("r")):
        return None
    user = sessione.get("u")
    if not user or not preferenze.ottieni(user).get("controllo_remoto_video"):
        return None
    if not schermo_remoto.disponibile():
        return None
    return user


@app.websocket("/ws/schermo")
async def ws_schermo(websocket: WebSocket):
    user = _schermo_ws_autorizzato(websocket)
    if not user:
        await websocket.close(code=4403)
        return
    await websocket.accept()

    async def manda_fotogrammi():
        while True:
            frame = await asyncio.to_thread(schermo_remoto.cattura_frame)
            await websocket.send_bytes(frame)
            await asyncio.sleep(0.12)  # ~8 fotogrammi al secondo: fluido, non eccessivo sulla Wi-Fi

    async def ricevi_comandi():
        while True:
            dato = await websocket.receive_json()
            schermo_remoto.segna_attivita(user)
            tipo = dato.get("tipo")
            try:
                if tipo == "muovi":
                    schermo_remoto.muovi(float(dato["x"]), float(dato["y"]))
                elif tipo == "click":
                    schermo_remoto.click(float(dato["x"]), float(dato["y"]), dato.get("tasto", "sinistro"), bool(dato.get("doppio")))
                elif tipo == "scorri":
                    schermo_remoto.scorri(float(dato["x"]), float(dato["y"]), int(dato.get("delta", 0)))
                elif tipo == "testo":
                    schermo_remoto.scrivi(str(dato.get("valore", "")))
                elif tipo == "tasto":
                    schermo_remoto.tasto(str(dato.get("nome", "")))
            except (KeyError, ValueError, TypeError):
                pass  # comando malformato: lo ignora, non vale la pena chiudere il collegamento

    try:
        invio = asyncio.create_task(manda_fotogrammi())
        ricezione = asyncio.create_task(ricevi_comandi())
        fatto, in_corso = await asyncio.wait({invio, ricezione}, return_when=asyncio.FIRST_COMPLETED)
        for t in in_corso:
            t.cancel()
        for t in fatto:
            t.exception()  # consuma un'eventuale eccezione (es. disconnessione) senza farla propagare
    except WebSocketDisconnect:
        pass


# --- Notifiche push (promemoria) --------------------------------------------

@app.get("/api/push/stato")
def api_push_stato(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"disponibile": push.disponibile(), "chiave_pubblica": push.chiave_pubblica() if push.disponibile() else ""}


@app.post("/api/push/sottoscrivi")
async def api_push_sottoscrivi(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    try:
        dati = await _corpo_json(request)
        chiavi = dati["keys"]
        endpoint, p256dh, auth = dati["endpoint"], chiavi["p256dh"], chiavi["auth"]
    except (KeyError, TypeError, json.JSONDecodeError):
        return JSONResponse({"error": "sottoscrizione non valida"}, status_code=400)
    push.sottoscrivi(user, endpoint, p256dh, auth)
    return {"ok": True}


@app.post("/api/push/annulla")
async def api_push_annulla(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    try:
        dati = await _corpo_json(request)
        endpoint = dati["endpoint"]
    except (KeyError, TypeError, json.JSONDecodeError):
        return JSONResponse({"error": "richiesta non valida"}, status_code=400)
    push.annulla_sottoscrizione(endpoint)
    return {"ok": True}


@app.get("/api/pc/diretta")
async def api_pc_diretta(request: Request, pc_nome: str = "", h: str = ""):
    """Un fotogramma dello schermo del PC per il pannello di Jack Code (mai salvato)."""
    user = _require_user(request)
    if not collegamento_pc.permesso(user):
        return JSONResponse({"error": "Accedi con un account attivo."}, status_code=403)
    try:
        if not (await asyncio.to_thread(preferenze.ottieni, user))["controllo_pc"]:
            raise ValueError("Il controllo del PC è spento (Impostazioni → Dispositivi).")
        if _pc_disponibile(request, user)[0]:  # la finestra di Jack su questo stesso PC
            impronta, dati = await asyncio.to_thread(schermo_live.cattura, h)
        else:
            impronta, dati = await collegamento_pc.fotogramma(user, pc_nome, h)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=503)
    except Exception:  # noqa: BLE001 - schermo bloccato o non catturabile
        return JSONResponse({"error": "Non riesco a vedere lo schermo adesso."}, status_code=503)
    intestazioni = {"Cache-Control": "no-store", "X-Impronta": impronta}
    if not dati:
        return Response(status_code=204, headers=intestazioni)
    return Response(content=dati, media_type="image/jpeg", headers=intestazioni)


@app.get("/api/pc/stato")
def api_pc_stato(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    ok, motivo = _pc_disponibile(request, user)
    risposta: dict = {"disponibile": ok, "motivo": motivo, "proprietario": config.e_proprietario(user)}
    if not ok and collegamento_pc.permesso(user):
        risposta["remoto"] = collegamento_pc.stato(user)  # PC collegato a distanza (telefono, altro PC)
    if ok:
        prefs_pc = preferenze.ottieni(user)
        scelte = prefs_pc["cartelle_pc"]
        includi_jack = (
            _target_e_sviluppatore(user) and bool(prefs_pc.get("jack_modifica_se_stesso")) and config.e_proprietario(user)
        )
        risposta["cartelle"] = [str(c) for c in pc.cartelle_effettive(scelte, includi_cartella_jack=includi_jack)]
        risposta["cartelle_predefinite"] = not scelte
        risposta["cartelle_solite"] = pc.cartelle_predefinite()
        risposta["browser"] = [
            {"id": b["id"], "nome": b["nome"], "profili": [{"nome": p["nome"], "email": p["email"]} for p in b["profili"]]}
            for b in pc.browser_disponibili()
        ]
    return risposta


@app.post("/api/pc/esegui-codice")
async def api_pc_esegui_codice(request: Request, codice: str = Form(...), linguaggio: str = Form("python")):
    """Esegue un blocco di codice (pulsante "Esegui" sotto un blocco di codice in chat).
    Stesse regole del resto del controllo del PC: solo sviluppatore, solo dalla finestra
    locale, solo se il controllo del PC e' acceso. Per ora solo Python. Il limite di tempo
    e' piu' alto di prima (60s): qui c'e' solo lo sviluppatore sul proprio PC, non serve
    essere cosi' stretti come se fosse un servizio aperto a chiunque."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    ok, motivo = _pc_disponibile(request, user)
    if not ok:
        return JSONResponse({"error": motivo}, status_code=403)
    if linguaggio.strip().lower() not in ("python", "py"):
        return JSONResponse({"error": "Per ora posso eseguire solo codice Python."}, status_code=400)
    return await asyncio.to_thread(pc.esegui_python, codice, 60)


_CODICE_SCEGLI_CARTELLA = (
    "import tkinter as tk\nfrom tkinter import filedialog\n"
    "r = tk.Tk(); r.withdraw(); r.attributes('-topmost', True)\n"
    "print(filedialog.askdirectory(title='Scegli una cartella per Jack', mustexist=True) or '')"
)


@app.post("/api/pc/scegli-cartella")
async def api_pc_scegli_cartella(request: Request):
    """Apre sul PC la finestra di Windows per scegliere una cartella (si usa solo in locale)."""
    user = _require_user(request)
    ok, motivo = _pc_disponibile(request, user)
    if not ok:
        return JSONResponse({"error": motivo}, status_code=403)

    def _finestra() -> str:
        r = subprocess.run([sys.executable, "-c", _CODICE_SCEGLI_CARTELLA], capture_output=True, text=True, timeout=180)
        if r.returncode != 0:
            raise RuntimeError(r.stderr.strip()[-200:] or "finestra non disponibile")
        return r.stdout.strip()

    try:
        scelto = await asyncio.to_thread(_finestra)
    except Exception:
        return JSONResponse({"error": "Non riesco ad aprire la finestra di scelta: scrivi il percorso a mano."}, status_code=501)
    return {"percorso": scelto}


@app.get("/api/cerca")
def api_cerca(request: Request, q: str = ""):
    """Cerca nel testo dei messaggi dell'utente (mai nelle chat protette da PIN)."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    q = q.strip()[:100]
    if len(q) < 2:
        return {"risultati": []}
    visti: set[str] = set()
    risultati = []
    for r in storage.cerca_messaggi(user, q, limit=40):
        if r["conversation_id"] in visti:
            continue
        visti.add(r["conversation_id"])
        testo = " ".join(r["estratto"].split())
        i = testo.lower().find(q.lower())
        inizio = max(0, i - 40) if i >= 0 else 0
        estratto = ("…" if inizio else "") + testo[inizio:inizio + 140]
        risultati.append({"id": r["conversation_id"], "titolo": r["titolo"] or "Chat", "estratto": estratto})
        if len(risultati) >= 15:
            break
    return {"risultati": risultati}


@app.get("/api/whoami")
def api_whoami(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    profilo = users.ottieni_utente(user) or {}
    return {
        "username": user,
        "ruolo": auth.get_current_role(request),
        "deve_cambiare_password": profilo.get("deve_cambiare_password", False),
        "email": profilo.get("email"),
        "email_attiva": bool(email_sender.servizio_configurato()),
    }


@app.get("/api/conversations")
def api_list_conversations(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return _elenco_chat(user, auth.pin_sbloccato(request, user), code=request.query_params.get("code") == "1")


# Le sessioni di Jack Code sono chat dentro un progetto nascosto: nessuna modifica al
# database, e si vedono da tutti i dispositivi con lo stesso account.
NOME_PROGETTO_CODE = "__jack_code__"


def _e_code(progetto: dict | None) -> bool:
    """Il gruppo di Jack Code: quello senza cartella, o una delle cartelle («__jack_code__/sito G7»)."""
    nome = str((progetto or {}).get("name") or "")
    return nome == NOME_PROGETTO_CODE or nome.startswith(NOME_PROGETTO_CODE + "/")


def _progetto_code(user: str, crea: bool = False, progetti: list | None = None) -> str | None:
    for p in progetti if progetti is not None else storage.elenca_progetti(user):
        if p.get("name") == NOME_PROGETTO_CODE:
            return p["id"]
    return storage.crea_progetto(user, NOME_PROGETTO_CODE, "")["id"] if crea else None


def _in_parallelo(*funzioni):
    """Esegue insieme letture indipendenti dal database: con Supabase ognuna e' una
    richiesta in rete, una dopo l'altra sommavano i tempi (l'elenco chat ci metteva 1-2 s)."""
    with ThreadPoolExecutor(max_workers=len(funzioni)) as ex:
        return [f.result() for f in [ex.submit(fn) for fn in funzioni]]


def _elenco_chat(user: str, sbloccato: bool, code: bool = False) -> dict:
    protette, progetti_raw, tutte, pin = _in_parallelo(
        lambda: storage.conv_bloccate(user),
        lambda: storage.elenca_progetti(user),
        lambda: storage.elenca_conversazioni(user),
        lambda: users.ha_pin(user),
    )
    id_code = _progetto_code(user, crea=code, progetti=progetti_raw)
    cartelle = sorted(
        ({"id": p["id"], "name": p["name"].split("/", 1)[1], "percorso": p.get("instructions", "")}
         for p in progetti_raw if _e_code(p) and p["id"] != id_code),
        key=lambda x: x["name"].lower())
    di_code = {x["id"] for x in cartelle} | ({id_code} if id_code else set())
    progetti_raw = [p for p in progetti_raw if not _e_code(p)]
    convs = []
    for c in tutte:
        in_code = c.get("project_id") in di_code
        if in_code != code:
            continue  # in Jack Code solo le sessioni di codice, nella chat tutto il resto
        protetta = c["id"] in protette
        nascosta = protetta and not sbloccato
        convs.append({**c, "protetta": protetta, "nascosta": nascosta, "title": "" if nascosta else c["title"]})
    progetti = []
    for p in progetti_raw:
        nascosto = bool(p.get("locked")) and not sbloccato
        progetti.append({
            "id": p["id"], "name": "" if nascosto else p["name"],
            "instructions": "" if nascosto else p.get("instructions", ""),
            "pinned": bool(p.get("pinned")), "locked": bool(p.get("locked")), "nascosto": nascosto,
        })
    return {
        "conversations": convs,
        "projects": progetti,
        "pin_impostato": pin,
        "sbloccato": sbloccato,
        "memoria_persistente": storage.is_persistente() or config.DATI_LOCALI,
        "progetto_code": id_code if code else None,
        "cartelle_code": cartelle if code else [],
    }


def _bloccata_e_chiusa(request: Request, user: str, conv_id: str) -> bool:
    """True se la chat è protetta col PIN e questo browser non l'ha sbloccata."""
    return storage.conversazione_bloccata(user, conv_id) and not auth.pin_sbloccato(request, user)


_ERRORE_PIN = {"error": "Chat o progetto bloccato: inserisci il PIN per aprirlo.", "bloccata": True}


@app.post("/api/conversations")
async def api_create_conversation(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    try:
        body = await _corpo_json(request)
    except Exception:
        body = {}
    project_id = (body or {}).get("project_id") or None
    if project_id:
        p = storage.ottieni_progetto(user, project_id)
        if not p:
            return JSONResponse({"error": "progetto non trovato"}, status_code=404)
        if p.get("locked") and not auth.pin_sbloccato(request, user):
            return JSONResponse(_ERRORE_PIN, status_code=423)
    conv = storage.crea_conversazione(user, project_id)
    # Creata da dentro l'area protetta: nasce gia' bloccata col PIN.
    protetta = bool((body or {}).get("protetta")) and users.ha_pin(user) and auth.pin_sbloccato(request, user)
    if protetta and not project_id:
        storage.aggiorna_conversazione(user, conv["id"], {"locked": True})
    return {"id": conv["id"], "title": conv["title"], "project_id": project_id, "locked": protetta and not project_id}


@app.get("/api/conversations/{conv_id}/messages")
def api_conversation_messages(request: Request, conv_id: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    conv, bloccata, messaggi = _in_parallelo(
        lambda: storage.ottieni_conversazione(user, conv_id),
        lambda: storage.conversazione_bloccata(user, conv_id),
        lambda: storage.tutti_messaggi(conv_id),
    )
    if not conv:
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    if bloccata and not auth.pin_sbloccato(request, user):
        return JSONResponse(_ERRORE_PIN, status_code=423)
    return {"messages": messaggi}


@app.get("/api/conversations/{conv_id}/condividi")
def api_condividi_stato(request: Request, conv_id: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not storage.ottieni_conversazione(user, conv_id):
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    token = condivisioni.token_esistente(user, conv_id)
    return {"condivisa": bool(token), "token": token}


@app.post("/api/conversations/{conv_id}/condividi")
def api_condividi_crea(request: Request, conv_id: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    conv = storage.ottieni_conversazione(user, conv_id)
    if not conv:
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    if conv.get("locked"):
        return JSONResponse({"error": "Una chat bloccata col PIN non si può condividere: togli prima il blocco."}, status_code=400)
    token = condivisioni.crea(user, conv_id)
    return {"token": token, "url": f"{config.SITE_URL}/condivisi/{token}"}


@app.delete("/api/conversations/{conv_id}/condividi")
def api_condividi_revoca(request: Request, conv_id: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not storage.ottieni_conversazione(user, conv_id):
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    condivisioni.revoca(user, conv_id)
    return {"ok": True}


@app.get("/api/condivisi/{token}")
def api_condivisi_pubblico(token: str):
    """Nessuna autenticazione: chiunque col link vede i messaggi, come ChatGPT/Claude
    con i loro link di condivisione. Una chat bloccata col PIN non è mai visibile qui,
    anche se era stata condivisa prima di essere bloccata."""
    voce = condivisioni.voce_di(token)
    if not voce:
        return JSONResponse({"error": "Link non valido o non più attivo."}, status_code=404)
    conv = storage.ottieni_conversazione(voce["username"], voce["conv_id"])
    if not conv or conv.get("locked"):
        return JSONResponse({"error": "Link non valido o non più attivo."}, status_code=404)
    return {
        "titolo": conv.get("title") or "Conversazione condivisa",
        "messaggi": [{"role": m["role"], "content": m["content"]} for m in storage.tutti_messaggi(voce["conv_id"])],
    }


@app.get("/condivisi/{token}")
def pagina_condivisa(token: str):
    if not condivisioni.conv_id_di(token):
        return HTMLResponse("<h1>Link non valido o non più attivo.</h1>", status_code=404)
    return _pagina("condiviso.html")


@app.patch("/api/conversations/{conv_id}")
async def api_update_conversation(request: Request, conv_id: str):
    """Rinomina, fissa, sposta in un progetto o blocca col PIN (i campi presenti)."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not storage.ottieni_conversazione(user, conv_id):
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    if _bloccata_e_chiusa(request, user, conv_id):
        return JSONResponse(_ERRORE_PIN, status_code=423)
    body = await _corpo_json(request)
    campi: dict = {}
    if "pinned" in body:
        campi["pinned"] = bool(body["pinned"])
    if "locked" in body:
        if body["locked"] and not users.ha_pin(user):
            return JSONResponse({"error": "Imposta prima un PIN nelle impostazioni."}, status_code=400)
        campi["locked"] = bool(body["locked"])
    if "project_id" in body:
        campi["project_id"] = body["project_id"] or None
    if "title" in body:
        titolo = str(body.get("title") or "").strip()
        if not titolo:
            return JSONResponse({"error": "titolo vuoto"}, status_code=400)
        if not storage.rinomina_conversazione(user, conv_id, titolo[:60]):
            return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    if campi and not storage.aggiorna_conversazione(user, conv_id, campi):
        return JSONResponse({"error": "progetto non trovato"}, status_code=404)
    return {"ok": True}


@app.delete("/api/conversations/{conv_id}")
def api_delete_conversation(request: Request, conv_id: str, solo_vuota: bool = False):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not storage.ottieni_conversazione(user, conv_id):
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    if _bloccata_e_chiusa(request, user, conv_id):
        return JSONResponse(_ERRORE_PIN, status_code=423)
    # La pulizia automatica delle chat vuote non tocca mai quelle piene o con Jack al lavoro.
    if solo_vuota and (conv_id in _IN_CORSO.get(user, {}) or storage.messaggi(conv_id)):
        return {"ok": False}
    storage.elimina_conversazione(user, conv_id)
    return {"ok": True}


# --- Progetti ---------------------------------------------------------------

@app.post("/api/projects")
async def api_create_project(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    nome = str(body.get("name") or "").strip()
    if not nome:
        return JSONResponse({"error": "Dai un nome al progetto."}, status_code=400)
    p = storage.crea_progetto(user, nome[:60], str(body.get("instructions") or "").strip()[:4000])
    return {"id": p["id"], "name": p["name"]}


@app.patch("/api/projects/{pid}")
async def api_update_project(request: Request, pid: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    p = storage.ottieni_progetto(user, pid)
    if not p:
        return JSONResponse({"error": "progetto non trovato"}, status_code=404)
    if p.get("locked") and not auth.pin_sbloccato(request, user):
        return JSONResponse(_ERRORE_PIN, status_code=423)
    body = await _corpo_json(request)
    campi: dict = {}
    if "name" in body:
        nome = str(body.get("name") or "").strip()
        if not nome:
            return JSONResponse({"error": "Dai un nome al progetto."}, status_code=400)
        campi["name"] = nome[:60]
    if "instructions" in body:
        campi["instructions"] = str(body.get("instructions") or "").strip()[:4000]
    if "pinned" in body:
        campi["pinned"] = bool(body["pinned"])
    if "locked" in body:
        if body["locked"] and not users.ha_pin(user):
            return JSONResponse({"error": "Imposta prima un PIN nelle impostazioni."}, status_code=400)
        campi["locked"] = bool(body["locked"])
    storage.aggiorna_progetto(user, pid, campi)
    return {"ok": True}


@app.delete("/api/projects/{pid}")
def api_delete_project(request: Request, pid: str, chat: str = "sposta"):
    """chat=sposta (predefinito): le chat del progetto tornano tra quelle normali;
    chat=elimina: vengono eliminate insieme al progetto."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    p = storage.ottieni_progetto(user, pid)
    if not p:
        return JSONResponse({"error": "progetto non trovato"}, status_code=404)
    if p.get("locked") and not auth.pin_sbloccato(request, user):
        return JSONResponse(_ERRORE_PIN, status_code=423)
    if _e_code(p) and chat != "elimina":  # le sessioni restano in Jack Code, senza cartella
        base = _progetto_code(user, crea=True)
        for conv in storage.elenca_conversazioni(user):
            if conv.get("project_id") == pid and base != pid:
                storage.aggiorna_conversazione(user, conv["id"], {"project_id": base})
    storage.elimina_progetto(user, pid, elimina_chat=(chat == "elimina"))
    return {"ok": True}


# --- PIN ----------------------------------------------------------------------

_TENTATIVI_PIN: dict[str, tuple[int, float]] = {}  # utente -> (errori, bloccato fino a)
_MAX_TENTATIVI_PIN = 5
_PAUSA_PIN_SECONDI = 300


def _pin_in_pausa(user: str) -> int:
    """Secondi che mancano prima di poter riprovare il PIN (0 = si può provare)."""
    errori, fino = _TENTATIVI_PIN.get(user, (0, 0.0))
    return max(0, int(fino - time.time())) if errori >= _MAX_TENTATIVI_PIN else 0


def _pin_errato(user: str) -> None:
    errori, fino = _TENTATIVI_PIN.get(user, (0, 0.0))
    if errori >= _MAX_TENTATIVI_PIN and fino <= time.time():
        errori = 0
    errori += 1
    _TENTATIVI_PIN[user] = (errori, time.time() + _PAUSA_PIN_SECONDI if errori >= _MAX_TENTATIVI_PIN else 0.0)


def _pin_valido(pin: str) -> bool:
    return pin.isdigit() and 4 <= len(pin) <= 8


@app.post("/api/pin/imposta")
async def api_pin_imposta(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    nuovo = str(body.get("pin") or "")
    if not _pin_valido(nuovo):
        return JSONResponse({"error": "Il PIN deve essere di 4-8 cifre."}, status_code=400)
    if users.ha_pin(user):
        attesa = _pin_in_pausa(user)
        if attesa:
            return JSONResponse({"error": f"Troppi tentativi: riprova tra {attesa // 60 + 1} minuti."}, status_code=429)
        if not await run_in_threadpool(users.verifica_pin, user, str(body.get("attuale") or "")):
            _pin_errato(user)
            return JSONResponse({"error": "PIN attuale errato."}, status_code=401)
        _TENTATIVI_PIN.pop(user, None)
    await run_in_threadpool(users.imposta_pin, user, nuovo)
    risposta = JSONResponse({"ok": True})
    risposta.set_cookie(auth.PIN_COOKIE, auth.crea_token_pin(user), max_age=auth.PIN_VALIDITA, httponly=True, samesite="lax")
    return risposta


@app.post("/api/pin/sblocca")
async def api_pin_sblocca(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not users.ha_pin(user):
        return JSONResponse({"error": "Nessun PIN impostato."}, status_code=400)
    attesa = _pin_in_pausa(user)
    if attesa:
        return JSONResponse({"error": f"Troppi tentativi: riprova tra {attesa // 60 + 1} minuti."}, status_code=429)
    body = await _corpo_json(request)
    # bcrypt è lento apposta: in un thread a parte, così il server non si blocca intanto.
    if not await run_in_threadpool(users.verifica_pin, user, str(body.get("pin") or "")):
        _pin_errato(user)
        return JSONResponse({"error": "PIN errato."}, status_code=401)
    _TENTATIVI_PIN.pop(user, None)
    # L'elenco sbloccato viaggia già nella risposta: il telefono non deve fare un altro giro.
    risposta = JSONResponse({"ok": True, "elenco": await run_in_threadpool(_elenco_chat, user, True)})
    risposta.set_cookie(auth.PIN_COOKIE, auth.crea_token_pin(user), max_age=auth.PIN_VALIDITA, httponly=True, samesite="lax")
    return risposta


@app.post("/api/pin/blocca")
def api_pin_blocca(request: Request):
    """Richiude subito tutto ciò che è protetto (senza aspettare la scadenza)."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    risposta = JSONResponse({"ok": True})
    risposta.delete_cookie(auth.PIN_COOKIE)
    return risposta


async def _genera_e_salva_titolo(conv_id: str, history_per_titolo: list[dict]) -> str:
    titolo = await ai_router.genera_titolo(history_per_titolo)
    storage.aggiorna_titolo_automatico(conv_id, titolo)
    return titolo


class _FileLetto:
    """Copia in memoria di un allegato (la risposta in streaming vive piu' della richiesta)."""

    def __init__(self, nome: str, tipo: str, dati: bytes):
        self.filename, self.content_type, self._dati = nome, tipo, dati

    async def read(self) -> bytes:
        return self._dati


def _sse(tipo: str, dato) -> bytes:
    return f"data: {json.dumps({'t': tipo, 'd': dato}, ensure_ascii=False)}\n\n".encode("utf-8")


@app.post("/api/chat")
async def api_chat(
    request: Request,
    background_tasks: BackgroundTasks,
    conversation_id: str = Form(""),
    message: str = Form(""),
    project_id: str = Form(""),
    tronca_da: str = Form(""),
    tronca_testo: str = Form(""),
    id_invio: str = Form(""),
    stream: str = Form(""),
    vocale: str = Form(""),
    file: list[UploadFile] | None = File(None),
):
    # Accetta uno o piu' allegati nello stesso campo "file": puo' essere sia una lista (piu'
    # file nella stessa richiesta, nuovo frontend multi-chip) sia un singolo UploadFile
    # (vecchi client / ripristino conversazione / test con un file solo).
    files: list[UploadFile] = []
    if file is not None:
        files = file if isinstance(file, list) else [file]
    if not stream:
        return await _chat_core(request, background_tasks, conversation_id, message, project_id, tronca_da, files,
                                {"vocale": bool(vocale), "tronca_testo": tronca_testo})

    # Risposta in streaming (SSE): testo a pezzi, stato degli strumenti, poi l'esito finale
    # identico a quello della modalita' normale. Se la connessione cade (app chiusa, telefono in
    # tasca) il lavoro va avanti e la risposta si salva; lo ferma solo il pulsante Stop.
    files = [_FileLetto(f.filename or "", f.content_type or "", await f.read()) for f in files]
    coda: asyncio.Queue = asyncio.Queue()
    ctx: dict = {"parziale": [], "vocale": bool(vocale), "tronca_testo": tronca_testo}
    utente = _require_user(request)
    bt = BackgroundTasks()

    def evento(tipo: str, dato: str = "") -> None:
        if tipo == "testo":
            ctx["parziale"].append(dato)
        elif tipo == "reset":
            ctx["parziale"].clear()
        coda.put_nowait((tipo, dato))

    async def lavoro():
        ai_router._EVENTI.set(evento)
        try:
            esito = await _chat_core(request, bt, conversation_id, message, project_id, tronca_da, files, ctx)
            if isinstance(esito, JSONResponse):
                coda.put_nowait(("fine", {"status": esito.status_code, "corpo": json.loads(esito.body)}))
            else:
                coda.put_nowait(("fine", {"status": 200, "corpo": esito}))
                if ctx.get("chiusa") and utente:  # ha chiuso l'app mentre scrivevo: lo avviso
                    with contextlib.suppress(Exception):
                        # Senza il testo: la chat puo' essere bloccata col PIN.
                        await asyncio.to_thread(push.manda, utente, "Jack", "La risposta è pronta.", "/chat")
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001
            corpo = {"error": f"Errore interno: {exc}"}
            if ctx.get("utente_salvato") and not ctx.get("salvato"):
                with contextlib.suppress(Exception):
                    storage.salva_messaggio(ctx["conv_id"], "assistant", "_Non sono riuscito a rispondere: riprova._")
                    corpo.update(salvato=True, conversation_id=ctx["conv_id"])
            coda.put_nowait(("fine", {"status": 500, "corpo": corpo}))
        await bt()  # qui e non nella connessione: vale anche se l'app e' gia' chiusa

    async def generatore():
        task = asyncio.create_task(lavoro())
        _LAVORI_IN_CORSO.add(task)
        task.add_done_callback(_LAVORI_IN_CORSO.discard)
        if id_invio and utente:
            _INVII[id_invio] = (utente, task, ctx)
            task.add_done_callback(lambda _: _INVII.pop(id_invio, None))
        consegnata = False
        try:
            while True:
                try:
                    tipo, dato = await asyncio.wait_for(coda.get(), timeout=15)
                except asyncio.TimeoutError:
                    yield b": ping\n\n"
                    continue
                yield _sse(tipo, dato)
                if tipo == "fine":
                    consegnata = True
                    return
        finally:
            if not consegnata:
                ctx["chiusa"] = True

    return StreamingResponse(
        generatore(), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


_INVII: dict[str, tuple] = {}  # id_invio -> (utente, lavoro, contesto): serve al pulsante Stop


@app.post("/api/chat/ferma")
async def api_chat_ferma(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await _corpo_json(request)
    for chiave, (utente, task, ctx) in list(_INVII.items()):
        mio = chiave == body.get("id") or (body.get("conv_id") and ctx.get("conv_id") == body.get("conv_id"))
        if utente == user and mio and not task.done() and not ctx.get("salvato"):
            task.cancel()
            _salva_interrotta(ctx)
    return {"ok": True}


@app.get("/api/chat/in-corso")
def api_chat_in_corso(request: Request, conv: str = ""):
    """L'app riaperta chiede se Jack sta ancora rispondendo in questa chat."""
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    in_corso = conv in _IN_CORSO.get(user, {})
    return {"in_corso": in_corso, "testo": _TESTI_IN_CORSO.get((user, conv), "") if in_corso else ""}


def _posizione_da_riscrivere(tutti: list[dict], indice: int, testo: str) -> int | None:
    """Il messaggio da modificare o rimandare. Se lo schermo del telefono e il server non
    combaciano (un invio fallito) si cerca per testo; se non c'e', e' un messaggio nuovo."""
    def e_lui(i: int) -> bool:
        return 0 <= i < len(tutti) and tutti[i]["role"] == "user" and (not testo or tutti[i]["content"].strip().endswith(testo))

    if e_lui(indice):
        return indice
    if testo:
        for i in range(len(tutti) - 1, -1, -1):
            if e_lui(i):
                return i
    return None


def _salva_interrotta(ctx: dict) -> None:
    """L'utente ha premuto Stop: conserva il suo messaggio e la parte di risposta gia' scritta."""
    if not ctx.get("conv_id") or ctx.get("salvato"):
        return
    testo = "".join(ctx.get("parziale", [])).strip()
    if not testo:
        return
    try:
        if ctx.get("trunc") is not None:
            storage.tronca_messaggi(ctx["conv_id"], ctx["trunc"])
        if not ctx.get("utente_salvato"):
            storage.salva_messaggio(ctx["conv_id"], "user", ctx["testo_utente"])
        storage.salva_messaggio(ctx["conv_id"], "assistant", testo + "\n\n_(risposta interrotta)_")
    except Exception:  # noqa: BLE001
        pass


async def _chat_core(request, background_tasks, conversation_id, message, project_id, tronca_da, files, ctx):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)

    ruolo = auth.get_current_role(request)
    e_sviluppatore = ruolo == "sviluppatore"

    if ruolo == "utente":
        profilo = users.ottieni_utente(user)
        if not profilo or users.e_bloccato(profilo):
            return JSONResponse({"error": "Il tuo account è bloccato."}, status_code=403)
        limite = profilo.get("limite_messaggi_giorno")
        if limite and storage.conta_messaggi_oggi(user) >= limite:
            return JSONResponse(
                {"error": f"Hai raggiunto il limite di {limite} messaggi di oggi. Riprova domani."},
                status_code=429,
            )

    message = message.strip()
    if not message and not files:
        return JSONResponse({"error": "messaggio vuoto"}, status_code=400)

    if conversation_id:
        if not storage.ottieni_conversazione(user, conversation_id):
            return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
        if _bloccata_e_chiusa(request, user, conversation_id):
            return JSONResponse(_ERRORE_PIN, status_code=423)
        conv_id = conversation_id
    else:
        if project_id:
            p = storage.ottieni_progetto(user, project_id)
            if not p:
                return JSONResponse({"error": "progetto non trovato"}, status_code=404)
            if p.get("locked") and not auth.pin_sbloccato(request, user):
                return JSONResponse(_ERRORE_PIN, status_code=423)
        conv_id = storage.crea_conversazione(user, project_id or None)["id"]

    # Istruzioni del progetto a cui appartiene la chat (se ce ne sono)
    istruzioni_progetto = ""
    modalita_code = False
    conv_dati = storage.ottieni_conversazione(user, conv_id) or {}
    if conv_dati.get("project_id"):
        pr = storage.ottieni_progetto(user, conv_dati["project_id"])
        modalita_code = _e_code(pr)
        istruzioni_progetto = "" if modalita_code else ((pr or {}).get("instructions", "") or "")
        if modalita_code and pr.get("name") != NOME_PROGETTO_CODE:
            istruzioni_progetto = f"Questa sessione di Jack Code è nel progetto «{pr['name'].split('/', 1)[1]}»."
            if pr.get("instructions"):
                istruzioni_progetto += (f" La cartella di lavoro sul PC è {pr['instructions']}: lavora lì dentro "
                                        "(percorsi, comandi e file nuovi) se l'utente non dice altro.")
    # PC: quello su cui gira Jack (finestra locale) oppure, in Jack Code, quello collegato a distanza.
    pc_qui = _pc_attivo(request, user)
    # Il PC collegato si usa da qualsiasi dispositivo (anche dalla chat normale, non solo in
    # Jack Code): le azioni che cambiano qualcosa chiedono comunque conferma.
    pc_remoto = collegamento_pc.collegato(user) and collegamento_pc.permesso(user)

    # Modifica di un messaggio / rigenerazione: "tronca_da" è la posizione del messaggio
    # dell'utente da sostituire. Quel messaggio e tutto ciò che lo segue verranno
    # eliminati, ma solo dopo che la nuova risposta è arrivata (se l'AI fallisce,
    # la conversazione resta com'era).
    indice_troncamento: int | None = None
    if tronca_da.strip():
        tutti = storage.tutti_messaggi(conv_id)
        try:
            indice_troncamento = int(tronca_da)
        except ValueError:
            return JSONResponse({"error": "posizione del messaggio non valida"}, status_code=400)
        indice_troncamento = _posizione_da_riscrivere(tutti, indice_troncamento, str(ctx.get("tronca_testo") or "").strip())
        history = tutti[:indice_troncamento][-config.HISTORY_LIMIT:]
    else:
        history = storage.messaggi(conv_id)
    e_primo_messaggio = len(history) == 0 and not indice_troncamento

    foto: list[tuple[bytes, str]] = []
    video_frames: list[str] | None = None
    video_transcript: str | None = None
    pezzi_testo_allegati: list[str] = []
    note_allegato: list[str] = []

    for file in files:
        dati = await file.read()
        if len(dati) > attachments.MAX_FILE_SIZE:
            return JSONResponse({"error": f"file troppo grande (max 20 MB): {file.filename}"}, status_code=400)
        tipo = (file.content_type or "").split(";")[0].strip().lower()
        nome_file = file.filename or "file"
        try:
            # CSV e codice arrivano con tipi strani (o nessuno): decide l'estensione. Salvati
            # come testo semplice, cosi' riaprendoli il browser non li esegue mai.
            if Path(nome_file).suffix.lower() in attachments.ESTENSIONI_TESTO:
                tipo = "text/plain"
            # Fuori dal giro principale: con tante foto il server deve restare reattivo.
            if tipo.startswith("image/"):
                dati, tipo = await asyncio.to_thread(immagini.riduci, dati, tipo)
            url_media = await asyncio.to_thread(media.salva_media, user, tipo or "application/octet-stream", dati)
            marker = f"![{nome_file}]({url_media})"
            note_allegato.append(marker)
            if tipo.startswith("image/"):
                foto.append((dati, tipo))
            elif tipo.startswith("audio/"):
                trascritto = await attachments.transcribe_audio(dati, file.filename or "audio")
                pezzi_testo_allegati.append(f"Trascrizione dell'audio allegato ({nome_file}):\n{trascritto}")
            elif tipo == "application/pdf":
                pezzi_testo_allegati.append(f"Contenuto del file allegato ({nome_file}):\n{attachments.extract_pdf_text(dati)}")
            elif tipo.startswith("text/"):
                testo_file = dati.decode("utf-8", errors="ignore")
                pezzi_testo_allegati.append(f"Contenuto del file allegato ({nome_file}):\n{testo_file[:12000]}")
            elif tipo == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
                pezzi_testo_allegati.append(f"Contenuto del file allegato ({nome_file}):\n{attachments.extract_docx_text(dati)}")
            elif tipo == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet":
                pezzi_testo_allegati.append(f"Contenuto del file allegato ({nome_file}):\n{attachments.extract_xlsx_text(dati)}")
            elif tipo == "application/vnd.openxmlformats-officedocument.presentationml.presentation":
                pezzi_testo_allegati.append(f"Contenuto del file allegato ({nome_file}):\n{attachments.extract_pptx_text(dati)}")
            elif tipo.startswith("video/"):
                # Un solo video per messaggio (l'analisi dei fotogrammi e' pesante sul server
                # free). Se ce ne sono piu' di uno, gli altri video restano salvati come link,
                # senza analisi dei fotogrammi.
                if video_frames is None:
                    analisi = await attachments.analizza_video(dati, file.filename or "video")
                    video_frames = analisi["frames"]
                    video_transcript = analisi["trascrizione"]
                else:
                    pezzi_testo_allegati.append(f"(Altro video allegato: {nome_file} - non analizzato nei fotogrammi perche' c'e' gia' un video principale.)")
            else:
                pezzi_testo_allegati.append(f"(L'utente ha allegato un file di tipo non riconosciuto: {nome_file})")
        except attachments.AttachmentError as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    immagini_ai = await asyncio.to_thread(immagini.fogli, foto)
    image_data_urls = [attachments.image_to_data_url(d, t) for d, t in immagini_ai]
    if len(immagini_ai) < len(foto):
        pezzi_testo_allegati.append(
            f"(Le foto allegate sono {len(foto)}: le vedi unite in {len(immagini_ai)} fogli, ognuna col suo numero in alto a sinistra.)"
        )

    testo_per_ai = message
    if pezzi_testo_allegati:
        testo_per_ai = (message + "\n\n" + "\n\n".join(pezzi_testo_allegati)).strip()
    nota_allegato = (" ".join(note_allegato) + " ") if note_allegato else ""
    image_data_url = image_data_urls if len(image_data_urls) > 1 else (image_data_urls[0] if image_data_urls else None)
    messaggio_utente_salvato = f"{nota_allegato}{message}".strip() or nota_allegato.strip()
    ctx.update(conv_id=conv_id, trunc=indice_troncamento, testo_utente=messaggio_utente_salvato)
    ai_router._evento("conv", conv_id)
    inizio = time.perf_counter()
    _IN_CORSO.setdefault(user, {})[conv_id] = time.time()
    _TESTI_IN_CORSO[(user, conv_id)] = messaggio_utente_salvato
    # Con degli allegati il messaggio si salva subito: se la risposta si pianta o il server si
    # riavvia, la chat non resta vuota (e quindi non viene scartata).
    gia_salvato = bool(files) and indice_troncamento is None
    if gia_salvato:
        storage.salva_messaggio(conv_id, "user", messaggio_utente_salvato)
        ctx["utente_salvato"] = True
        _TESTI_IN_CORSO[(user, conv_id)] = ""  # e' gia' nella chat: non va ridisegnato
    try:
        esito = await ai_router.chat_completion(
            history,
            testo_per_ai,
            image_data_url=image_data_url,
            video_frames=video_frames,
            video_transcript=video_transcript,
            e_sviluppatore=e_sviluppatore,
            username=user,
            istruzioni_progetto=istruzioni_progetto,
            pc_attivo=pc_qui or pc_remoto,
            pc_remoto=pc_remoto and not pc_qui,
            pc_spento=not pc_qui and _pc_disponibile(request, user)[0],
            modalita_code=modalita_code,
            vocale=bool(ctx.get("vocale")),
            conv_id_corrente=conv_id,
            conv_protetta=storage.conversazione_bloccata(user, conv_id),
        )
    except ai_router.AIRouterError as exc:
        corpo_errore = {"error": str(exc), "conversation_id": conv_id}
        if indice_troncamento is None:
            # il messaggio resta nella chat (si puo' rimandare), non sparisce
            ctx["salvato"] = True
            if not gia_salvato:
                storage.salva_messaggio(conv_id, "user", messaggio_utente_salvato)
            storage.salva_messaggio(conv_id, "assistant", f"_Non sono riuscito a rispondere: {exc}_")
            corpo_errore["salvato"] = True
        return JSONResponse(corpo_errore, status_code=502)
    finally:
        _IN_CORSO.get(user, {}).pop(conv_id, None)
        _TESTI_IN_CORSO.pop((user, conv_id), None)
    durata = time.perf_counter() - inizio

    ctx["salvato"] = True
    if indice_troncamento is not None:
        storage.tronca_messaggi(conv_id, indice_troncamento)
    if not gia_salvato:
        storage.salva_messaggio(conv_id, "user", messaggio_utente_salvato)
    if esito.get("pausa_pc"):
        return _registra_pausa_pc(esito, user, conv_id, messaggio_utente_salvato, e_primo_messaggio)
    reply = esito["reply"]
    extra = {"passi": esito.get("passi", []), "fonti": esito.get("fonti", [])} if esito.get("passi") or esito.get("fonti") else None
    storage.salva_messaggio(conv_id, "assistant", reply, durata_secondi=durata, extra=extra)
    ai_router._EVENTI.set(None)  # da qui in poi (titolo, ecc.) niente streaming verso l'utente

    risposta = {"reply": reply, "conversation_id": conv_id}

    if esito["azione_in_sospeso"]:
        _pulisci_azioni_scadute()
        azione_id = secrets.token_urlsafe(16)
        tool = esito["azione_in_sospeso"]["tool"]
        argomenti = esito["azione_in_sospeso"]["argomenti"]
        _AZIONI_IN_SOSPESO[azione_id] = {
            "tool": tool,
            "argomenti": argomenti,
            "creato_da": user,
            "conv_id": conv_id,
            "scade": datetime.now(timezone.utc) + timedelta(minutes=_AZIONE_TTL_MINUTI),
        }
        risposta["azione_in_sospeso"] = {"id": azione_id, "descrizione": _descrizione_azione(tool, argomenti)}
        return risposta

    titolo_aggiornato = None
    scambio = [{"role": "user", "content": messaggio_utente_salvato}, {"role": "assistant", "content": reply}]
    if e_primo_messaggio:
        # Sul primo scambio generiamo il titolo subito, così appare immediatamente in barra laterale.
        # ...ma senza far aspettare: se il modello e' lento il titolo arriva dopo, e intanto puoi
        # gia' scrivere il messaggio successivo senza che finisca in coda.
        lavoro_titolo = asyncio.create_task(_genera_e_salva_titolo(conv_id, scambio))
        _LAVORI_IN_CORSO.add(lavoro_titolo)
        lavoro_titolo.add_done_callback(_LAVORI_IN_CORSO.discard)
        pronti, _ = await asyncio.wait({lavoro_titolo}, timeout=2.5)
        if pronti and not lavoro_titolo.exception():
            titolo_aggiornato = lavoro_titolo.result()
    else:
        # Sui messaggi successivi lo rigeneriamo in background (non deve rallentare la risposta);
        # aggiorna_titolo_automatico non lo cambia se il nuovo titolo non è diverso da quello attuale.
        background_tasks.add_task(_genera_e_salva_titolo, conv_id, history[-4:] + scambio)

    if titolo_aggiornato:
        risposta["title"] = titolo_aggiornato
    return risposta
