"""Impostazioni > Chat e Memoria: archivio delle chat, elenco e revoca dei link condivisi, ricordi scritti a mano."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", RESEND_API_KEY="")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
from fastapi.testclient import TestClient
from app import main, users

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

users.registra("anna", "anna@prova.it", "segreta123", confermata=True)
users.registra("bruno", "bruno@prova.it", "segreta123", confermata=True)
a, b = TestClient(main.app), TestClient(main.app)
chk("login anna", a.post("/login", data={"username": "anna", "password": "segreta123"}).status_code == 200)
chk("login bruno", b.post("/login", data={"username": "bruno", "password": "segreta123"}).status_code == 200)
ids = [a.post("/api/conversations", json={}).json()["id"] for _ in range(3)]
a.patch(f"/api/conversations/{ids[0]}", json={"pinned": True})

r = a.patch(f"/api/conversations/{ids[0]}", json={"archived": True})
conv = {c["id"]: c for c in a.get("/api/conversations").json()["conversations"]}
chk("archivia", r.status_code == 200 and conv[ids[0]]["archived"] and not conv[ids[0]]["pinned"])
chk("le altre restano", not conv[ids[1]]["archived"])
a.patch(f"/api/conversations/{ids[0]}", json={"archived": False})
chk("riprendi", not {c["id"]: c for c in a.get("/api/conversations").json()["conversations"]}[ids[0]]["archived"])
chk("bruno non archivia chat di anna", b.patch(f"/api/conversations/{ids[1]}", json={"archived": True}).status_code == 404)
r = a.post("/api/archivia-tutte", json={})
chk("archivia tutte", r.status_code == 200 and r.json()["archiviate"] == 3, r.text)
chk("tutte archiviate", all(c["archived"] for c in a.get("/api/conversations").json()["conversations"]))

a.post(f"/api/conversations/{ids[1]}/condividi")
a.post(f"/api/conversations/{ids[2]}/condividi")
el = a.get("/api/condivisioni").json()["condivisioni"]
chk("elenco link", len(el) == 2 and all("/condivisi/" in v["url"] for v in el))
chk("bruno non vede i link di anna", b.get("/api/condivisioni").json()["condivisioni"] == [])
chk("revoca uno", a.delete(f"/api/conversations/{ids[1]}/condividi").status_code == 200 and len(a.get("/api/condivisioni").json()["condivisioni"]) == 1)
r = a.delete("/api/condivisioni")
chk("revoca tutti", r.json()["revocati"] == 1 and a.get("/api/condivisioni").json()["condivisioni"] == [])

r = a.post("/api/memoria", json={"testo": "  Sono   vegetariano "})
chk("ricordo a mano", r.status_code == 200 and r.json()["fatto"]["testo"] == "Sono vegetariano")
chk("ricordo doppio", a.post("/api/memoria", json={"testo": "sono vegetariano"}).status_code == 409)
chk("ricordo vuoto", a.post("/api/memoria", json={"testo": "  "}).status_code == 400)
chk("ricordo lungo", a.post("/api/memoria", json={"testo": "x" * 301}).status_code == 400)
chk("in memoria", any(f["testo"] == "Sono vegetariano" for f in a.get("/api/memoria").json()["fatti"]))
chk("non in quella di bruno", b.get("/api/memoria").json()["fatti"] == [])
sys.exit(0 if ok else 1)
