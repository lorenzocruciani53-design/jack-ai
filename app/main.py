from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from . import ai_router, auth, search, storage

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


@app.get("/api/models")
def api_models():
    return {"models": ai_router.AVAILABLE_MODELS, "default": None}


@app.get("/api/history")
def api_history(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)
    return {"messages": storage.get_history(user), "memoria_attiva": storage.is_enabled()}


@app.post("/api/chat")
async def api_chat(request: Request):
    user = _require_user(request)
    if not user:
        return JSONResponse({"error": "non autenticato"}, status_code=401)

    body = await request.json()
    message: str = (body.get("message") or "").strip()
    model: str | None = body.get("model") or None
    use_web_search: bool = bool(body.get("web_search"))

    if not message:
        return JSONResponse({"error": "messaggio vuoto"}, status_code=400)

    history = storage.get_history(user)
    messages = list(history)

    if use_web_search:
        risultati = search.web_search(message)
        messages.append(
            {
                "role": "system",
                "content": f"Risultati di una ricerca web per '{message}':\n{risultati}",
            }
        )

    messages.append({"role": "user", "content": message})

    try:
        reply = await ai_router.chat_completion(messages, model=model)
    except ai_router.AIRouterError as exc:
        return JSONResponse({"error": str(exc)}, status_code=502)

    storage.save_message(user, "user", message)
    storage.save_message(user, "assistant", reply)

    return {"reply": reply}
