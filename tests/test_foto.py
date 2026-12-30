# Tante foto insieme (fino a 20 in un messaggio, il limite di Plus): si rimpiccioliscono, al modello ne arrivano al massimo 5, il messaggio
# resta salvato anche se la risposta si rompe e la chat non viene scartata come vuota.
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="")  # Niente servizi veri nelle prove
import base64, io, pathlib, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
os.environ.update(SECRET_KEY="k", OPENROUTER_API_KEY="x", DATI_LOCALI="0", DATI_LOCALI_DIR=tempfile.mkdtemp())
from fastapi.testclient import TestClient
from PIL import Image
from app import ai_router, immagini, main
import in_prova; in_prova.account_registrati()  # chi si registra qui ha ancora la prova di Plus in corso  # noqa: E402,E702
from app import users as _utenti; _utenti.registra("prova", "prova@example.com", "prova-12345", confermata=True)  # account di prova
ok = lambda c, m: print(("OK  " if c else "FAIL"), m, flush=True) or (c or sys.exit(1))
visto = {}
async def risposta(messages, model, tools):
    ultimo = messages[-1]["content"]
    if isinstance(ultimo, list):
        visto["immagini"] = [p["image_url"]["url"] for p in ultimo if p["type"] == "image_url"]
        visto["testo"] = ultimo[0]["text"]
    if visto.get("rompi"):
        raise MemoryError("finta")
    return {"choices": [{"message": {"role": "assistant", "content": "Le ho viste."}}]}
ai_router._chiama_openrouter = risposta

f = io.BytesIO(); Image.effect_noise((2400, 1800), 60).convert("RGB").save(f, "JPEG", quality=92); grande = f.getvalue()
f = io.BytesIO(); Image.effect_noise((800, 600), 60).convert("RGB").save(f, "JPEG", quality=80); piccola = f.getvalue()
foto = [("file", (f"foto{i}.jpg", grande, "image/jpeg")) for i in range(35)]
c = TestClient(main.app); c.__enter__()
c.post("/login", data={"username": "prova", "password": "prova-12345"})

r = c.post("/api/chat", data={"message": "guarda queste"}, files=[("file", (f"p{i}.jpg", piccola, "image/jpeg")) for i in range(30)])
ok(r.status_code == 400 and "fino a 20 file" in r.json().get("error", "") and not c.get("/api/conversations").json()["conversations"],
   "30 foto in un messaggio: troppe per Plus, lo dice e non apre chat")
r = c.post("/api/chat", data={"message": "guarda queste"}, files=foto)
ok(r.status_code == 413 and "100 MB" in r.json().get("error", "") and not c.get("/api/conversations").json()["conversations"],
   f"35 foto intere ({35 * len(grande) // 1024 // 1024} MB): oltre i 100 MB in tutto, lo dice e non apre chat")
foto = foto[:20]
t = time.time()
r = c.post("/api/chat", data={"message": "guarda queste"}, files=foto)
ok(r.status_code == 200 and r.json()["reply"] == "Le ho viste.", f"20 foto da {len(grande) // 1024} KB: risponde in {time.time() - t:.1f}s")
urls = visto["immagini"]
peso = sum(len(u) for u in urls)
ok(len(urls) == 5 and peso < 4_000_000, f"al modello 5 fogli, {peso // 1024} KB in tutto")
ok("20" in visto["testo"] and "numero" in visto["testo"], "sa che sono 20 e numerate")
lato = Image.open(io.BytesIO(base64.b64decode(urls[0].split(",", 1)[1]))).size
ok(max(lato) <= immagini.LATO_MASSIMO, f"foglio {lato[0]}x{lato[1]}")
conv = r.json()["conversation_id"]
m = c.get(f"/api/conversations/{conv}/messages").json()["messages"]
ok(len(m) == 2 and m[0]["content"].count("/media/") == 20, "chat con le 20 foto, senza doppioni")
salvata = c.get(m[0]["content"].split("](")[1].split(")")[0]).content
ok(len(salvata) < len(grande) / 3, f"salvata alleggerita: {len(salvata) // 1024} KB")

visto["rompi"] = True
r = c.post("/api/chat", data={"message": "di nuovo", "stream": "1"}, files=foto[:3])
conv = [x for x in c.get("/api/conversations").json()["conversations"] if x["id"] != conv][0]["id"]
m = c.get(f"/api/conversations/{conv}/messages").json()["messages"]
ok(len(m) == 2 and m[0]["role"] == "user" and "Non sono riuscito" in m[1]["content"], "se si rompe, messaggio e foto restano nella chat")
c.delete(f"/api/conversations/{conv}?solo_vuota=1")
ok(c.get(f"/api/conversations/{conv}/messages").status_code == 200, "la pulizia delle chat vuote non la tocca")
vuota = c.post("/api/conversations", json={}).json()["id"]
c.delete(f"/api/conversations/{vuota}?solo_vuota=1")
ok(c.get(f"/api/conversations/{vuota}/messages").status_code == 404, "quelle davvero vuote si scartano ancora")
