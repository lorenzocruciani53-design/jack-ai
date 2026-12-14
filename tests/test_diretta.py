# Diretta dello schermo: server, collegamento del PC e fotogrammi veri, con un'immagine finta
# al posto dello schermo. Con «--resta» lascia il server acceso per provarlo nel browser.
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="", JACK_SENZA_CORNICE="1")  # Niente servizi veri nelle prove
import asyncio, hashlib, io, pathlib, sys, tempfile, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import bcrypt, httpx, uvicorn
os.environ.update(SECRET_KEY="k", ADMIN1_USERNAME="prova", ADMIN1_PASSWORD_HASH=bcrypt.hashpw(b"prova-12345", bcrypt.gensalt()).decode(),
                  OPENROUTER_API_KEY="x", DATI_LOCALI="0", DATI_LOCALI_DIR=tempfile.mkdtemp(), ADMIN2_USERNAME="")
from PIL import Image, ImageDraw
from app import ai_router, collegamento_pc as cp, main, pc, schermo_live
ok = lambda c, m: print(("OK  " if c else "FAIL"), m, flush=True) or (c or os._exit(1))
B = "http://127.0.0.1:8141"
giro = {"n": 0, "fermo": True}

def finta(precedente=""):
    if not giro["fermo"]:
        giro["n"] += 1
    img = Image.new("RGB", (1100, 620), (24, 40, 72))
    d = ImageDraw.Draw(img)
    d.rectangle([80, 80, 520, 360], fill="white"); d.text((100, 100), f"SCHERMO DI PROVA {giro['n']}", fill="black")
    d.rectangle([(giro["n"] * 37) % 900, 500, (giro["n"] * 37) % 900 + 120, 560], fill=(37, 99, 235))
    f = io.BytesIO(); img.save(f, "JPEG"); dati = f.getvalue(); h = hashlib.md5(dati).hexdigest()
    return h, (b"" if h == precedente else dati)
schermo_live.cattura = finta
async def risposta(messages, model, tools): return {"choices": [{"message": {"role": "assistant", "content": "Lo vedi nel pannello a destra."}}]}
ai_router._chiama_openrouter = risposta
def lento(nome, a, cartelle): time.sleep(3); return "fatto", "Fatto"
pc.esegui = lento

server = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=8141, log_level="error"))
threading.Thread(target=server.run, daemon=True).start(); time.sleep(2.5)
cp.salva_config_agente(B, cp.nuovo_codice("prova"), "prova")
ciclo = asyncio.new_event_loop()
threading.Thread(target=lambda: ciclo.run_until_complete(cp.agente()), daemon=True).start()
for _ in range(40):
    if cp.collegato("prova"): break
    time.sleep(0.25)
ok(cp.collegato("prova"), "il PC di prova si collega al server")
if "--resta" in sys.argv:
    giro["fermo"] = False
    while True: time.sleep(5)

c = httpx.Client(base_url=B, timeout=30)
ok(c.get("/api/pc/diretta").status_code == 403, "senza accesso: niente schermo")
c.post("/login", data={"username": "prova", "password": "prova-12345"})
r = c.get("/api/pc/diretta")
ok(r.status_code == 200 and r.headers["content-type"] == "image/jpeg" and r.headers["cache-control"] == "no-store", "arriva il fotogramma, mai salvato")
ok(c.get("/api/pc/diretta", params={"h": r.headers["x-impronta"]}).status_code == 204, "schermo fermo: non si rimanda l'immagine")
ok(c.get("/api/pc/diretta", params={"pc_nome": "PC9"}).status_code == 503, "computer che non c'è: lo dice")
# Mentre il PC e' occupato in un comando lungo, la diretta continua.
async def comando_lungo():
    return await cp.esegui("prova", "pc_leggi_file", {}, [])
@main.app.get("/_prova_comando")
async def _prova():
    return {"t": (await comando_lungo())[0]}
# la rotta va prima di quelle generiche
main.app.router.routes.insert(0, main.app.router.routes.pop())
import concurrent.futures as cf
with cf.ThreadPoolExecutor() as ex:
    lungo = ex.submit(lambda: httpx.get(B + "/_prova_comando", timeout=30).json())
    time.sleep(0.7)
    inizio = time.time(); r = c.get("/api/pc/diretta"); ci_vuole = time.time() - inizio
    ok(r.status_code == 200 and ci_vuole < 1.5 and not lungo.done(), "la diretta va anche mentre il PC esegue un comando")
    ok(lungo.result()["t"] == "fatto", "e il comando arriva in fondo")
ok(c.patch("/api/preferenze", json={"controllo_pc": False}).status_code == 200 and c.get("/api/pc/diretta").status_code == 503, "controllo del PC spento: niente diretta")
server.should_exit = True
os._exit(0)
