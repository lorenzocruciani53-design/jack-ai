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
# Una porta libera scelta dal sistema, non una fissa: due prove fatte girare insieme finivano sullo stesso server
# (quello dell'altra, col SUO elenco di avvisi) e questa falliva senza motivo.
import socket
with socket.socket() as _presa:
    _presa.bind(("127.0.0.1", 0))
    PORTA = _presa.getsockname()[1]
server = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=PORTA, log_level="error"))
threading.Thread(target=server.run, daemon=True).start()
for _ in range(150):  # di solito parte in un secondo; col computer carico si aspetta finche' e' pronto (fino a 15)
    if server.started:
        break
    time.sleep(0.1)
ok(server.started, "server di prova partito")
with httpx.Client(base_url=f"http://127.0.0.1:{PORTA}", timeout=30) as c:
    r = c.post("/login", data={"username": "prova", "password": "prova-12345"})
    with c.stream("POST", "/api/chat", data={"message": "ciao", "stream": "1"}) as s:
        ok(s.status_code == 200, "flusso avviato")
        time.sleep(0.5)
    for _ in range(50):  # l'avviso parte quando la risposta e' finita (2 secondi): si aspetta lui, fino a 25 secondi
        if avvisi:
            break
        time.sleep(0.5)
    time.sleep(1.5)  # e dopo non ne deve arrivare un secondo
    ok(len(avvisi) == 1 and avvisi[0][2] == "La risposta è pronta.", "app chiusa mentre scrive: arriva l'avviso, senza il testo")
    with c.stream("POST", "/api/chat", data={"message": "ancora", "stream": "1"}) as s:
        "".join(s.iter_text())
    ok(len(avvisi) == 1, "se l'app resta aperta, nessun avviso")
server.should_exit = True
sys.stdout.flush()
os._exit(0)   # il server di prova gira ancora: smontare Python intanto lo farebbe cadere, una volta su tante
