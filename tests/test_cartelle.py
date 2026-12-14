# Le cartelle di Jack Code: gruppi di sessioni che restano fuori dalla chat normale, col
# percorso di lavoro dato a Jack; togliendone una le sessioni restano in Jack Code.
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="", JACK_SENZA_CORNICE="1")
import pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import bcrypt
os.environ.update(SECRET_KEY="k", ADMIN1_USERNAME="prova", ADMIN1_PASSWORD_HASH=bcrypt.hashpw(b"prova-12345", bcrypt.gensalt()).decode(),
                  OPENROUTER_API_KEY="x", DATI_LOCALI="0", DATI_LOCALI_DIR=tempfile.mkdtemp(), ADMIN2_USERNAME="")
from fastapi.testclient import TestClient
from app import ai_router, main
ok = lambda c, m: print(("OK  " if c else "FAIL"), m, flush=True) or (c or os._exit(1))
visto = []
async def finta(messages, model, tools=None):
    visto.append(messages[0]["content"])
    return {"choices": [{"message": {"role": "assistant", "content": "Fatto."}}]}
ai_router._chiama_openrouter = finta

c = TestClient(main.app, base_url="https://testserver").__enter__()  # con l'avvio: crea l'account
c.post("/login", data={"username": "prova", "password": "prova-12345"})
c.get("/api/conversations?code=1")  # nasce il gruppo di Jack Code
r = c.post("/api/projects", json={"name": "__jack_code__/sito G7", "instructions": "C:\\lavori\\g7"})
ok(r.status_code == 200, "creo una cartella")
cartella = r.json()["id"]
conv = c.post("/api/conversations", json={"project_id": cartella}).json()["id"]
d = c.get("/api/conversations?code=1").json()
ok([x["name"] for x in d["cartelle_code"]] == ["sito G7"] and d["cartelle_code"][0]["percorso"] == "C:\\lavori\\g7", "Jack Code la elenca col percorso")
ok(any(x["id"] == conv and x["project_id"] == cartella for x in d["conversations"]), "la sessione sta nella cartella")
n = c.get("/api/conversations").json()
ok(not n["cartelle_code"] and not any("jack_code" in p["name"] or p["name"] == "sito G7" for p in n["projects"]) and not any(x["id"] == conv for x in n["conversations"]), "nella chat normale non si vede niente")
r = c.post("/api/chat", data={"conversation_id": conv, "message": "ciao"})
ok(r.status_code == 200 and visto and "sito G7" in visto[0] and "C:\\lavori\\g7" in visto[0] and ai_router.PROMPT_CODE[:60] in visto[0], "Jack sa di essere in Jack Code e in quale cartella lavorare")
ok(c.delete(f"/api/projects/{cartella}").status_code == 200, "tolgo la cartella")
d = c.get("/api/conversations?code=1").json()
ok(not d["cartelle_code"] and any(x["id"] == conv and x["project_id"] == d["progetto_code"] for x in d["conversations"]), "la sessione resta in Jack Code, senza cartella")
ok(not any(x["id"] == conv for x in c.get("/api/conversations").json()["conversations"]), "e non finisce nella chat normale")
os._exit(0)
