import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="")  # Niente servizi veri nelle prove
import asyncio, pathlib, sys, tempfile, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import httpx, uvicorn
os.environ.update(SECRET_KEY="k", OPENROUTER_API_KEY="x", DATI_LOCALI_DIR=tempfile.mkdtemp())
from app import ai_router, main, push
from app import users as _utenti; _utenti.registra("prova", "prova@example.com", "prova-12345", confermata=True)  # account di prova
ok = lambda c, m: print(("OK  " if c else "FAIL"), m) or (c or sys.exit(1))
avvisi = []
push.manda = lambda *a, **k: avvisi.append(a) or 1
async def lenta(messages, model, tools):
    await asyncio.sleep(2)
    return {"choices": [{"message": {"role": "assistant", "content": "fatto"}}]}
ai_router._chiama_openrouter = lenta
server = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=8151, log_level="error"))
threading.Thread(target=server.run, daemon=True).start(); time.sleep(2)
with httpx.Client(base_url="http://127.0.0.1:8151", timeout=30) as c:
    r = c.post("/login", data={"username": "prova", "password": "prova-12345"})
    with c.stream("POST", "/api/chat", data={"message": "ciao", "stream": "1"}) as s:
        ok(s.status_code == 200, "flusso avviato")
        time.sleep(0.5)
    time.sleep(5)
    ok(len(avvisi) == 1 and avvisi[0][2] == "La risposta è pronta.", "app chiusa mentre scrive: arriva l'avviso, senza il testo")
    with c.stream("POST", "/api/chat", data={"message": "ancora", "stream": "1"}) as s:
        "".join(s.iter_text())
    ok(len(avvisi) == 1, "se l'app resta aperta, nessun avviso")
server.should_exit = True
