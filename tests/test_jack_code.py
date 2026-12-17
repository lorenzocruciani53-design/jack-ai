"""Jack Code: dal piano Plus in su, file del progetto al sicuro (percorsi, limiti, persone diverse),
strumenti di Jack solo nei progetti di codice."""
import pathlib as _pl, tempfile as _tf
RADICE = _pl.Path(__file__).resolve().parent.parent
TEMP = _pl.Path(_tf.gettempdir())
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", ANTHROPIC_API_KEY="")  # Niente database vero nelle prove
import asyncio, io, json, sys, zipfile
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
os.environ["OPENROUTER_API_KEY"] = "finta"
os.environ["PIANI_ASSEGNATI"] = "abbonato:plus, ricco:MAX, strano:oro"
os.environ.pop("JACK_PERSONALE", None)
from fastapi.testclient import TestClient
from app import ai_router, codice, main, piani, storage, users

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

# ---- piani
chk("gratis di base", piani.piano_di("chiunque") == "gratis" and not piani.ammette("chiunque", "jack_code"))
chk("plus assegnato", piani.piano_di("abbonato") == "plus" and piani.ammette("abbonato", "jack_code"))
chk("max assegnato (maiuscole)", piani.ammette("ricco", "jack_code"))
chk("piano inventato = gratis", piani.piano_di("strano") == "gratis")
os.environ["JACK_PERSONALE"] = "1"
chk("Jack personale: tutto acceso", piani.ammette("chiunque", "jack_code"))
os.environ.pop("JACK_PERSONALE")

# ---- percorsi
for cattivo in ("../x", "a/../../b", "C:\\Windows\\x", "", "con\x00null", "a/./b/..", "a/ b"):
    try:
        codice.normalizza(cattivo); chk(f"rifiutato {cattivo!r}", False, "accettato")
    except codice.ErroreCodice:
        chk(f"rifiutato {cattivo!r}", True)
chk("la barra iniziale resta dentro il progetto", codice.normalizza("/etc/passwd") == "etc/passwd")
chk("percorso pulito", codice.normalizza("./src\\gioco.js") == "src/gioco.js")

# ---- file
pid = storage.crea_progetto("abbonato", "Prova", "", "codice")["id"]
codice.scrivi("abbonato", pid, "index.html", "<h1>ciao</h1>")
codice.scrivi("abbonato", pid, "js/app.js", "console.log(1)\nconsole.log(2)\n")
chk("elenco", [f["percorso"] for f in codice.elenca("abbonato", pid)] == ["index.html", "js/app.js"])
chk("altri non leggono", codice.elenca("altro", pid) == [])
try:
    codice.leggi("altro", pid, "index.html"); chk("altri non leggono il file", False)
except codice.ErroreCodice:
    chk("altri non leggono il file", True)
codice.modifica("abbonato", pid, "index.html", "ciao", "salve")
chk("modifica", codice.leggi("abbonato", pid, "index.html") == "<h1>salve</h1>")
try:
    codice.modifica("abbonato", pid, "js/app.js", "console.log", "x"); chk("modifica ambigua rifiutata", False)
except codice.ErroreCodice as e:
    chk("modifica ambigua rifiutata", "2 volte" in str(e))
try:
    codice.scrivi("abbonato", pid, "js", "x"); chk("file sopra una cartella rifiutato", False)
except codice.ErroreCodice:
    chk("file sopra una cartella rifiutato", True)
try:
    codice.scrivi("abbonato", pid, "grande.txt", "x" * (codice.MAX_BYTE_FILE + 1)); chk("file troppo grande", False)
except codice.ErroreCodice:
    chk("file troppo grande", True)
chk("rinomina", codice.rinomina("abbonato", pid, "js/app.js", "app.js") == "app.js" and "app.js" in codice.tutti("abbonato", pid))
z = zipfile.ZipFile(io.BytesIO(codice.zip_progetto("abbonato", pid)))
chk("zip", sorted(z.namelist()) == ["app.js", "index.html"])

# ---- strumenti di Jack solo nei progetti di codice
visti = {}
async def finto(messages, model, tools):
    nomi = {t["function"]["name"] for t in tools or []}
    if tools and "scrivi_file_progetto" in nomi and not any(m.get("role") == "tool" for m in messages):
        visti["prompt"] = "JACK CODE" in messages[0]["content"] and "index.html" in messages[0]["content"]
        return {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
            {"id": "c1", "type": "function", "function": {"name": "scrivi_file_progetto",
             "arguments": json.dumps({"percorso": "nuovo.py", "contenuto": "print('ciao')\n"})}}]}}]}
    visti.setdefault("senza", nomi)
    return {"choices": [{"message": {"role": "assistant", "content": "fatto"}}]}
ai_router._chiama_openrouter = finto
eventi = []
ai_router._EVENTI.set(lambda t, d="": eventi.append((t, d)))
asyncio.run(ai_router.chat_completion([], "crea un file", username="abbonato", progetto_codice=pid))
chk("Jack scrive nel progetto", codice.leggi("abbonato", pid, "nuovo.py") == "print('ciao')\n")
chk("prompt di Jack Code con i file", visti.get("prompt"))
chk("evento per aggiornare l'editor", ("file", "nuovo.py") in eventi)
visti.clear()
asyncio.run(ai_router.chat_completion([], "ciao", username="abbonato"))
chk("chat normale senza strumenti di codice", "scrivi_file_progetto" not in visti.get("senza", {"?"}))

# ---- API
users.registra("abbonato", "a@example.com", "password-123", confermata=True)
users.registra("gratuito", "g@example.com", "password-123", confermata=True)
# Ogni account nuovo parte con 7 giorni di Plus: per provare Gratis la prova di «gratuito» e' gia' finita.
from datetime import datetime as _dt, timedelta as _td, timezone as _tz
from app import preferenze
preferenze.aggiorna_interni("gratuito", lambda d: d.__setitem__("_prova", {
    "piano": "plus", "iniziata": (_dt.now(_tz.utc) - _td(days=8)).isoformat(), "fino": (_dt.now(_tz.utc) - _td(days=1)).isoformat()}))
def cliente(nome):
    c = TestClient(main.app)
    r = c.post("/login", data={"username": nome, "password": "password-123"}, follow_redirects=False)
    assert r.status_code == 303, r.text
    return c
a, g = cliente("abbonato"), cliente("gratuito")
chk("whoami dice il piano", a.get("/api/whoami").json()["jack_code"] is True and g.get("/api/whoami").json()["piano"] == "gratis")
r = g.post("/api/projects", json={"name": "X", "tipo": "codice"})
chk("gratis non crea progetti di codice", r.status_code == 402 and "Plus" in r.json()["error"])
chk("gratis crea progetti normali", g.post("/api/projects", json={"name": "Y"}).status_code == 200)
chk("gratis non legge i file", g.get(f"/api/codice/{pid}/file").status_code == 402)
r = a.post("/api/projects", json={"name": "Mio", "tipo": "codice"})
chk("plus crea progetti di codice", r.status_code == 200 and r.json()["tipo"] == "codice")
pid2 = r.json()["id"]
chk("elenco progetti col tipo", any(p["id"] == pid2 and p["tipo"] == "codice" for p in a.get("/api/conversations").json()["projects"]))
chk("salva", a.put(f"/api/codice/{pid2}/file", json={"percorso": "a.py", "contenuto": "x = 1\n"}).status_code == 200)
chk("legge", a.get(f"/api/codice/{pid2}/file", params={"percorso": "a.py"}).json()["contenuto"] == "x = 1\n")
chk("tutti", a.get(f"/api/codice/{pid2}/tutti").json()["file"] == {"a.py": "x = 1\n"})
chk("percorso cattivo via API", a.put(f"/api/codice/{pid2}/file", json={"percorso": "../a", "contenuto": ""}).status_code == 400)
pnorm = a.post("/api/projects", json={"name": "Normale"}).json()["id"]
chk("progetto normale non ha file", a.get(f"/api/codice/{pnorm}/file").status_code == 404)
chk("zip via API", a.get(f"/api/codice/{pid2}/zip").headers["content-type"] == "application/zip")
chk("elimina file", a.delete(f"/api/codice/{pid2}/file", params={"percorso": "a.py"}).status_code == 200
    and a.get(f"/api/codice/{pid2}/file").json()["file"] == [])
a.put(f"/api/codice/{pid2}/file", json={"percorso": "b.py", "contenuto": "y"})
a.delete(f"/api/projects/{pid2}")
chk("eliminando il progetto spariscono i file", codice.elenca("abbonato", pid2) == [])
sys.exit(0 if ok else 1)
