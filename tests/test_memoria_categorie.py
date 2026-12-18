"""Memoria automatica divisa per categorie: prefisso salvato, testo pulito, vecchi ricordi indovinati, doppioni, dimentica."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", RESEND_API_KEY="")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
from fastapi.testclient import TestClient
from app import main, users, memoria, ai_router

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

users.registra("elena", "elena@prova.it", "segreta123", confermata=True)
c = TestClient(main.app)
chk("login", c.post("/login", data={"username": "elena", "password": "segreta123"}).status_code == 200)
k = ai_router._chiave_memoria("elena")

f = memoria.salva_fatto(k, "Lavora come grafica a Torino", "lavoro")
chk("testo pulito e categoria", f["testo"] == "Lavora come grafica a Torino" and f["categoria"] == "lavoro", f)
grezzo = memoria._ottieni_backend().elenca_fatti(k)[0]["testo"]
chk("salvato col prefisso", grezzo == "[lavoro] Lavora come grafica a Torino", grezzo)
memoria._ottieni_backend().salva_fatto(k, "Ha un gatto di nome Miro")  # un ricordo di prima, senza categoria
memoria.salva_fatto(k, "Ama la pizza napoletana", "inventata")  # categoria sconosciuta: si indovina
cat = {x["testo"]: x["categoria"] for x in memoria.elenca_fatti(k)}
chk("vecchio ricordo indovinato", cat["Ha un gatto di nome Miro"] == "persone", cat)
chk("categoria sconosciuta indovinata", cat["Ama la pizza napoletana"] == "gusti", cat)
chk("doppione riconosciuto", memoria.esiste_gia(k, "ama la pizza napoletana!"))

r = c.get("/api/memoria").json()
chk("API: categorie in ordine", [x["id"] for x in r["categorie"]][:2] == ["su_di_te", "lavoro"] and r["categorie"][-1]["id"] == "altro")
chk("API: fatti con categoria", all("categoria" in x for x in r["fatti"]) and not any(x["testo"].startswith("[") for x in r["fatti"]))
r = c.post("/api/memoria", json={"testo": "Vive a Torino", "categoria": "su_di_te"})
chk("a mano con categoria", r.status_code == 200 and r.json()["fatto"]["categoria"] == "su_di_te", r.text)
chk("a mano doppione", c.post("/api/memoria", json={"testo": "vive a torino."}).status_code == 409)
fid = r.json()["fatto"]["id"]
r = c.patch(f"/api/memoria/{fid}", json={"testo": "Vive a Milano"})
chk("correggi tiene la categoria", r.json()["fatto"]["categoria"] == "su_di_te" and r.json()["fatto"]["testo"] == "Vive a Milano", r.text)

# «dimentica» cerca nel testo, non nel nome della categoria
memoria.salva_fatto(k, "Studia chitarra il martedì", "progetti")
tolti = memoria.dimentica_fatto(k, "lavoro")
chk("dimentica non tocca la categoria", tolti == [] and any(x["categoria"] == "lavoro" for x in memoria.elenca_fatti(k)), tolti)
tolti = memoria.dimentica_fatto(k, "chitarra")
chk("dimentica per testo", tolti == ["Studia chitarra il martedì"], tolti)

# lo strumento dell'AI: salva da solo, una volta sola
import asyncio, json
async def usa(testo, categoria):
    stato = {"username": "elena", "prefs": {"memoria": True}, "user_message": "", "nomi_attivi": {"ricorda_informazione"}, "messages": []}
    call = {"id": "x", "function": {"name": "ricorda_informazione", "arguments": json.dumps({"testo": testo, "categoria": categoria})}}
    await ai_router._esegui_chiamata(stato, call)
    return stato
s1 = asyncio.run(usa("Ha due figli", "persone"))
s2 = asyncio.run(usa("ha due figli", "persone"))
chk("strumento: salva da solo", "salvato" in s1["messages"][-1]["content"] and "Memoria aggiornata" in s1.get("passi", []), s1)
chk("strumento: niente doppioni", "già" in s2["messages"][-1]["content"] and sum(x["testo"].lower() == "ha due figli" for x in memoria.elenca_fatti(k)) == 1, s2["messages"])
chk("strumento: categoria", next(x for x in memoria.elenca_fatti(k) if x["testo"] == "Ha due figli")["categoria"] == "persone")
chk("prompt senza domanda di permesso", "Vuoi che me lo ricordi" not in ai_router.PROPONI_MEMORIA and "senza chiedere" in ai_router.PROPONI_MEMORIA)

print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(0 if ok else 1)
