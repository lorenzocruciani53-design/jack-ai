from __future__ import annotations

from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, File, Form, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from . import ai_router, attachments, auth, storage

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "static"

app = FastAPI(title="Jack")
app.mount("/static", StaticFiles(directory=STATIC), name="static")


def _require_user(request: Request) -> str | None:
    return auth.get_current_user(request)


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    if _require_user(request):
        return RedirectResponse("/chat")
    return FileResponse(STATIC / "login.html")


@app.post("/login")
async def login_submit(username: str = Form(...), password: str = Form(...)):
    if not auth.verify_credentials(username, password):
        return HTMLResponse(
            (STATIC / "login.html").read_text(encoding="utf-8").replace(
                "<!--ERRORE-->", '<p class="errore">Credenziali non valide.</p>'
            ),
            status_code=401,
        )
    token = auth.create_session_token(username)
    resp = RedirectResponse("/chat", status_code=303)
    resp.set_cookie(auth.COOKIE_NAME, token, max_age=auth.COOKIE_MAX_AGE, httponly=True, samesite="lax")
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
    return {"messages": storage.messaggi(conv_id)}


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
    file: UploadFile | None = File(None),
):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)

    message = message.strip()
    if not message and not file:
        return JSONResponse({"error": "messaggio vuoto"}, status_code=400)

    if conversation_id:
        if not storage.ottieni_conversazione(user, conversation_id):
            return JSONResponse({"error": "conversazione non trovata"}, status_code=404)
        conv_id = conversation_id
    else:
        conv_id = storage.crea_conversazione(user)["id"]

    history = storage.messaggi(conv_id)
    e_primo_messaggio = len(history) == 0

    image_data_url: str | None = None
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
                testo_per_ai = (
                    f"{message}\n\n(L'utente ha allegato un video chiamato '{file.filename}': per ora non puoi "
                    "analizzarne il contenuto visivo. Dillo con chiarezza e aiutalo comunque in base a quello "
                    "che scrive.)"
                ).strip()
                nota_allegato = f"[video allegato: {file.filename}] "
            else:
                testo_per_ai = f"{message}\n\n(L'utente ha allegato un file di tipo non riconosciuto: {file.filename})".strip()
                nota_allegato = f"[file allegato: {file.filename}] "
        except attachments.AttachmentError as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    try:
        reply = await ai_router.chat_completion(history, testo_per_ai, image_data_url=image_data_url)
    except ai_router.AIRouterError as exc:
        return JSONResponse({"error": str(exc)}, status_code=502)

    messaggio_utente_salvato = f"{nota_allegato}{message}".strip() or nota_allegato.strip()
    storage.salva_messaggio(conv_id, "user", messaggio_utente_salvato)
    storage.salva_messaggio(conv_id, "assistant", reply)

    titolo_aggiornato = None
    scambio = [{"role": "user", "content": messaggio_utente_salvato}, {"role": "assistant", "content": reply}]
    if e_primo_messaggio:
        # Sul primo scambio generiamo il titolo subito, così appare immediatamente in barra laterale.
        titolo_aggiornato = await _genera_e_salva_titolo(conv_id, scambio)
    else:
        # Sui messaggi successivi lo rigeneriamo in background (non deve rallentare la risposta);
        # aggiorna_titolo_automatico non lo cambia se il nuovo titolo non è diverso da quello attuale.
        background_tasks.add_task(_genera_e_salva_titolo, conv_id, history[-4:] + scambio)

    risposta = {"reply": reply, "conversation_id": conv_id}
    if titolo_aggiornato:
        risposta["title"] = titolo_aggiornato
    return risposta
