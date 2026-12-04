from __future__ import annotations

import secrets
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, File, Form, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from . import ai_router, attachments, auth, config, email_sender, media, storage, users

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "static"

app = FastAPI(title="Jack")
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.on_event("startup")
def _semina_sviluppatori() -> None:
    """Crea i 2 account sviluppatori nel database se non esistono già (prima volta
    che l'app parte). Da quel momento in poi il database ha l'ultima parola: queste
    variabili d'ambiente servono solo come punto di partenza/recupero."""
    users.semina_sviluppatore(config.ADMIN1_USERNAME, config.ADMIN1_PASSWORD_HASH)
    users.semina_sviluppatore(config.ADMIN2_USERNAME, config.ADMIN2_PASSWORD_HASH)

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
    return FileResponse(STATIC / "login.html")


@app.post("/login")
async def login_submit(username: str = Form(...), password: str = Form(...)):
    try:
        ruolo = auth.verifica_login(username, password)
    except auth.LoginError as exc:
        return HTMLResponse(
            (STATIC / "login.html").read_text(encoding="utf-8").replace(
                "<!--ERRORE-->", f'<p class="errore">{exc}</p>'
            ),
            status_code=401,
        )
    token = auth.create_session_token(username, ruolo)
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
def logout():
    resp = RedirectResponse("/", status_code=303)
    resp.delete_cookie(auth.COOKIE_NAME)
    return resp


@app.get("/chat", response_class=HTMLResponse)
def chat_page(request: Request):
    user = _require_user(request)
    if not user:
        return RedirectResponse("/")
    return FileResponse(STATIC / "chat.html")


@app.get("/admin", response_class=HTMLResponse)
def admin_page(request: Request):
    if not _require_sviluppatore(request):
        return RedirectResponse("/chat")
    return FileResponse(STATIC / "admin.html")


def _target_e_sviluppatore(username: str) -> bool:
    utente = users.ottieni_utente(username)
    return bool(utente and users.e_sviluppatore(utente))


@app.get("/api/admin/utenti")
def api_admin_lista_utenti(request: Request):
    if not _require_sviluppatore(request):
        return JSONResponse({"error": "non autorizzato"}, status_code=403)
    return {"utenti": users.elenca_utenti()}


@app.post("/api/admin/utenti/{username}/blocca")
async def api_admin_blocca(request: Request, username: str):
    if not _require_sviluppatore(request):
        return JSONResponse({"error": "non autorizzato"}, status_code=403)
    if _target_e_sviluppatore(username):
        return JSONResponse({"error": "non puoi bloccare un account sviluppatore"}, status_code=403)
    body = await request.json() if await request.body() else {}
    durata_ore = body.get("durata_ore") or 0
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
    return {"link": f"{config.SITE_URL}/invito/{token}"}


@app.patch("/api/admin/utenti/{username}")
async def api_admin_limite(request: Request, username: str):
    if not _require_sviluppatore(request):
        return JSONResponse({"error": "non autorizzato"}, status_code=403)
    if _target_e_sviluppatore(username):
        return JSONResponse({"error": "non puoi limitare un account sviluppatore"}, status_code=403)
    body = await request.json()
    limite = body.get("limite_messaggi_giorno")
    limite = None if not limite else int(limite)
    if not users.imposta_limite(username, limite):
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


@app.post("/api/imposta-password")
async def api_imposta_password(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await request.json()
    password = (body.get("password") or "").strip()
    if len(password) < 4:
        return JSONResponse({"error": "password troppo corta (minimo 4 caratteri)"}, status_code=400)
    users.imposta_password(user, password)
    return {"ok": True}


@app.post("/api/mia-email")
async def api_mia_email(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await request.json()
    email = (body.get("email") or "").strip()
    if "@" not in email or "." not in email.split("@")[-1]:
        return JSONResponse({"error": "indirizzo email non valido"}, status_code=400)
    users.imposta_email(user, email)
    return {"ok": True}


@app.get("/password-dimenticata", response_class=HTMLResponse)
def pagina_password_dimenticata():
    return FileResponse(STATIC / "password-dimenticata.html")


@app.post("/api/password-dimenticata")
async def api_password_dimenticata(request: Request):
    body = await request.json()
    email = (body.get("email") or "").strip()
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
    return FileResponse(STATIC / "reset-password.html")


@app.post("/api/reset-password")
async def api_reset_password(request: Request):
    body = await request.json()
    token = body.get("token", "")
    password = (body.get("password") or "").strip()
    if len(password) < 4:
        return JSONResponse({"error": "password troppo corta (minimo 4 caratteri)"}, status_code=400)
    username = users.consuma_reset(token)
    if not username:
        return JSONResponse({"error": "link non valido o scaduto: richiedine uno nuovo"}, status_code=404)
    users.imposta_password(username, password)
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
        "limite_messaggi_giorno": profilo.get("limite_messaggi_giorno"),
        "email": profilo.get("email"),
    }


@app.post("/api/conferma-azione")
async def api_conferma_azione(request: Request):
    user = _require_sviluppatore(request)
    if not user:
        return JSONResponse({"error": "non autorizzato"}, status_code=403)
    body = await request.json()
    azione_id = body.get("id", "")
    password = body.get("password", "")

    _pulisci_azioni_scadute()
    azione = _AZIONI_IN_SOSPESO.get(azione_id)
    if not azione or azione["creato_da"] != user:
        return JSONResponse({"error": "azione non trovata o scaduta: chiedi di nuovo a Jack"}, status_code=404)

    if not auth.verifica_password_sviluppatore(user, password):
        return JSONResponse({"error": "password errata"}, status_code=401)

    _AZIONI_IN_SOSPESO.pop(azione_id, None)
    risultato = await ai_router.esegui_azione_admin(azione["tool"], azione["argomenti"], creato_da=user)
    storage.salva_messaggio(azione["conv_id"], "assistant", risultato)
    return {"reply": risultato, "conversation_id": azione["conv_id"]}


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
    }


@app.get("/api/conversations")
def api_list_conversations(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"conversations": storage.elenca_conversazioni(user), "memoria_persistente": storage.is_persistente()}


@app.post("/api/conversations")
def api_create_conversation(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    conv = storage.crea_conversazione(user)
    return {"id": conv["id"], "title": conv["title"]}


@app.get("/api/conversations/{conv_id}/messages")
def api_conversation_messages(request: Request, conv_id: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not storage.ottieni_conversazione(user, conv_id):
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    return {"messages": storage.tutti_messaggi(conv_id)}


@app.patch("/api/conversations/{conv_id}")
async def api_rename_conversation(request: Request, conv_id: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    body = await request.json()
    titolo = (body.get("title") or "").strip()
    if not titolo:
        return JSONResponse({"error": "titolo vuoto"}, status_code=400)
    if not storage.rinomina_conversazione(user, conv_id, titolo[:60]):
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    return {"ok": True}


@app.delete("/api/conversations/{conv_id}")
def api_delete_conversation(request: Request, conv_id: str):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    if not storage.elimina_conversazione(user, conv_id):
        return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
    return {"ok": True}


async def _genera_e_salva_titolo(conv_id: str, history_per_titolo: list[dict]) -> str:
    titolo = await ai_router.genera_titolo(history_per_titolo)
    storage.aggiorna_titolo_automatico(conv_id, titolo)
    return titolo


@app.post("/api/chat")
async def api_chat(
    request: Request,
    background_tasks: BackgroundTasks,
    conversation_id: str = Form(""),
    message: str = Form(""),
    tronca_da: str = Form(""),
    file: UploadFile | None = File(None),
):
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
    if not message and not file:
        return JSONResponse({"error": "messaggio vuoto"}, status_code=400)

    if conversation_id:
        if not storage.ottieni_conversazione(user, conversation_id):
            return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
        conv_id = conversation_id
    else:
        conv_id = storage.crea_conversazione(user)["id"]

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
        if not (0 <= indice_troncamento < len(tutti)) or tutti[indice_troncamento]["role"] != "user":
            return JSONResponse({"error": "messaggio da modificare non trovato"}, status_code=400)
        history = tutti[:indice_troncamento][-config.HISTORY_LIMIT:]
    else:
        history = storage.messaggi(conv_id)
    e_primo_messaggio = len(history) == 0 and not indice_troncamento

    image_data_url: str | None = None
    video_frames: list[str] | None = None
    video_transcript: str | None = None
    testo_per_ai = message
    nota_allegato = ""

    if file is not None:
        dati = await file.read()
        if len(dati) > attachments.MAX_FILE_SIZE:
            return JSONResponse({"error": "file troppo grande (max 20 MB)"}, status_code=400)
        tipo = file.content_type or ""
        try:
            if tipo.startswith("image/"):
                image_data_url = attachments.image_to_data_url(dati, tipo)
                nota_allegato = f"[immagine allegata: {file.filename}] "
            elif tipo.startswith("audio/"):
                trascritto = await attachments.transcribe_audio(dati, file.filename or "audio")
                testo_per_ai = f"{message}\n{trascritto}".strip()
                nota_allegato = f"[vocale trascritto: {file.filename}] "
            elif tipo == "application/pdf":
                testo_pdf = attachments.extract_pdf_text(dati)
                testo_per_ai = f"{message}\n\nContenuto del file allegato ({file.filename}):\n{testo_pdf}".strip()
                nota_allegato = f"[documento allegato: {file.filename}] "
            elif tipo.startswith("text/"):
                testo_file = dati.decode("utf-8", errors="ignore")
                testo_per_ai = f"{message}\n\nContenuto del file allegato ({file.filename}):\n{testo_file[:12000]}".strip()
                nota_allegato = f"[documento allegato: {file.filename}] "
            elif tipo.startswith("video/"):
                analisi = await attachments.analizza_video(dati, file.filename or "video")
                video_frames = analisi["frames"]
                video_transcript = analisi["trascrizione"]
                nota_allegato = f"[video allegato: {file.filename}] "
            else:
                testo_per_ai = f"{message}\n\n(L'utente ha allegato un file di tipo non riconosciuto: {file.filename})".strip()
                nota_allegato = f"[file allegato: {file.filename}] "
        except attachments.AttachmentError as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    inizio = time.perf_counter()
    try:
        esito = await ai_router.chat_completion(
            history,
            testo_per_ai,
            image_data_url=image_data_url,
            video_frames=video_frames,
            video_transcript=video_transcript,
            e_sviluppatore=e_sviluppatore,
            username=user,
        )
    except ai_router.AIRouterError as exc:
        return JSONResponse({"error": str(exc)}, status_code=502)
    durata = time.perf_counter() - inizio

    reply = esito["reply"]
    messaggio_utente_salvato = f"{nota_allegato}{message}".strip() or nota_allegato.strip()
    if indice_troncamento is not None:
        storage.tronca_messaggi(conv_id, indice_troncamento)
    storage.salva_messaggio(conv_id, "user", messaggio_utente_salvato)
    storage.salva_messaggio(conv_id, "assistant", reply, durata_secondi=durata)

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
        titolo_aggiornato = await _genera_e_salva_titolo(conv_id, scambio)
    else:
        # Sui messaggi successivi lo rigeneriamo in background (non deve rallentare la risposta);
        # aggiorna_titolo_automatico non lo cambia se il nuovo titolo non è diverso da quello attuale.
        background_tasks.add_task(_genera_e_salva_titolo, conv_id, history[-4:] + scambio)

    if titolo_aggiornato:
        risposta["title"] = titolo_aggiornato
    return risposta
