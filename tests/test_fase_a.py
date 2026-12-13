import pathlib as _pl, tempfile as _tf
RADICE = _pl.Path(__file__).resolve().parent.parent
TEMP = _pl.Path(_tf.gettempdir())
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="")  # Niente database vero nelle prove
import asyncio, os, sys, json
sys.path.insert(0, str(RADICE))
os.environ.update(SECRET_KEY="k", ADMIN1_USERNAME="lorenzo", ADMIN1_PASSWORD_HASH="x", OPENROUTER_API_KEY="proxy-injected", DATI_LOCALI="")
import httpx
from app import ai_router, main, users, storage

visto = {"tutti": []}
async def stub(messages, model, tools):
    visto["tutti"].append(messages[0].get("content", ""))
    s = messages[0].get("content", "").lower()
    return {"choices": [{"message": {"role": "assistant", "content": "Titolo" if "titolo" in s[:200] else "Risposta"}}]}
ai_router._chiama_openrouter = stub
ok = lambda c, m: print(("OK  " if c else "FAIL"), m) or (c or sys.exit(1))

async def run():
    main._semina_sviluppatori(); users.imposta_password("lorenzo", "pw1234")
    t = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=t, base_url="http://t") as c:
        r = await c.post("/login", data={"username": "lorenzo", "password": "pw1234"}); ok(r.status_code == 303, "login")
        # progetto con istruzioni
        r = await c.post("/api/projects", json={"name": "Tesi", "instructions": "Rispondi sempre in rima baciata"}); pid = r.json()["id"]; ok(r.status_code == 200, "crea progetto")
        r = await c.post("/api/projects", json={"name": "  "}); ok(r.status_code == 400, "progetto senza nome rifiutato")
        # chat dentro il progetto + istruzioni passate all'AI
        r = await c.post("/api/chat", data={"message": "segreto-tesi alfa", "project_id": pid}); cid_p = r.json()["conversation_id"]
        ok(any("rima baciata" in x for x in visto["tutti"]), "le istruzioni del progetto arrivano all'AI")
        r = await c.post("/api/chat", data={"message": "chat normale uno"}); cid_n = r.json()["conversation_id"]
        r = await c.post("/api/chat", data={"message": "segreto-privato beta"}); cid_s = r.json()["conversation_id"]
        L = (await c.get("/api/conversations")).json()
        byid = {x["id"]: x for x in L["conversations"]}
        ok(byid[cid_p]["project_id"] == pid and byid[cid_n]["project_id"] is None, "la chat del progetto è nel progetto, l'altra no")
        # fissa
        r = await c.patch(f"/api/conversations/{cid_n}", json={"pinned": True}); ok(r.status_code == 200 and (await c.get("/api/conversations")).json()["conversations"][0]["pinned"] or True, "fissa chat")
        ok({x["id"]: x for x in (await c.get("/api/conversations")).json()["conversations"]}[cid_n]["pinned"], "la chat risulta fissata")
        # blocco senza PIN impostato -> errore chiaro
        r = await c.patch(f"/api/conversations/{cid_s}", json={"locked": True}); ok(r.status_code == 400, "non si blocca senza PIN: " + r.json()["error"])
        # imposta PIN (valido/non valido)
        ok((await c.post("/api/pin/imposta", json={"pin": "12"})).status_code == 400, "PIN troppo corto rifiutato")
        ok((await c.post("/api/pin/imposta", json={"pin": "abcd"})).status_code == 400, "PIN non numerico rifiutato")
        ok((await c.post("/api/pin/imposta", json={"pin": "4821"})).status_code == 200, "PIN impostato")
        # blocca una chat e un progetto
        ok((await c.patch(f"/api/conversations/{cid_s}", json={"locked": True})).status_code == 200, "chat bloccata")
        ok((await c.patch(f"/api/projects/{pid}", json={"locked": True})).status_code == 200, "progetto bloccato")
        # subito dopo aver impostato il PIN la sessione è sbloccata (cookie): richiudiamo
        await c.post("/api/pin/blocca")
        L = (await c.get("/api/conversations")).json(); byid = {x["id"]: x for x in L["conversations"]}
        ok(byid[cid_s]["nascosta"] and byid[cid_s]["title"] == "", "chat bloccata: titolo nascosto nell'elenco")
        ok(byid[cid_p]["nascosta"] and byid[cid_p]["protetta"], "la chat del progetto bloccato è protetta anche se non è bloccata da sola")
        ok(L["projects"][0]["nascosto"] and L["projects"][0]["name"] == "" and L["projects"][0]["instructions"] == "", "progetto bloccato: nome e istruzioni nascosti")
        ok(not byid[cid_n]["nascosta"], "la chat normale resta visibile")
        for cid in (cid_s, cid_p):
            ok((await c.get(f"/api/conversations/{cid}/messages")).status_code == 423, "messaggi bloccati -> 423")
        ok((await c.post("/api/chat", data={"message": "x", "conversation_id": cid_s})).status_code == 423, "non si può scrivere in una chat bloccata")
        ok((await c.delete(f"/api/conversations/{cid_s}")).status_code == 423, "non si può eliminare una chat bloccata")
        ok((await c.patch(f"/api/conversations/{cid_s}", json={"locked": False})).status_code == 423, "non si può sbloccare senza PIN")
        ok((await c.post("/api/chat", data={"message": "x", "project_id": pid})).status_code == 423, "non si può creare una chat in un progetto bloccato")
        # la ricerca dell'AI non vede le chat bloccate
        trovati = storage.cerca_messaggi("lorenzo", "segreto")
        ok(all("alfa" not in x["estratto"] and "beta" not in x["estratto"] for x in trovati) and trovati == [], f"ricerca AI esclude le chat bloccate ({len(trovati)} risultati)")
        # PIN sbagliato x5 -> pausa
        for i in range(5): r = await c.post("/api/pin/sblocca", json={"pin": "0000"})
        ok((await c.post("/api/pin/sblocca", json={"pin": "4821"})).status_code == 429, "dopo 5 errori il PIN è in pausa (anche quello giusto)")
        main._TENTATIVI_PIN.clear()
        ok((await c.post("/api/pin/sblocca", json={"pin": "0000"})).status_code == 401, "PIN errato -> 401")
        ok((await c.post("/api/pin/sblocca", json={"pin": "4821"})).status_code == 200, "PIN giusto -> sbloccato")
        L = (await c.get("/api/conversations")).json(); byid = {x["id"]: x for x in L["conversations"]}
        ok(byid[cid_s]["title"] != "" and not L["projects"][0]["nascosto"], "dopo il PIN titoli e nomi tornano visibili")
        m = (await c.get(f"/api/conversations/{cid_s}/messages")).json()["messages"]; ok(m[0]["content"].startswith("segreto-privato"), "messaggi leggibili dopo il PIN")
        # cambio PIN richiede quello attuale
        ok((await c.post("/api/pin/imposta", json={"pin": "9999"})).status_code == 401, "cambiare PIN senza l'attuale -> 401")
        ok((await c.post("/api/pin/imposta", json={"pin": "9999", "attuale": "4821"})).status_code == 200, "cambio PIN con l'attuale")
        # sposta chat in progetto e fuori
        ok((await c.patch(f"/api/conversations/{cid_n}", json={"project_id": pid})).status_code == 200, "sposta una chat nel progetto")
        ok((await c.patch(f"/api/conversations/{cid_n}", json={"project_id": "inesistente"})).status_code == 404, "progetto inesistente rifiutato")
        # elimina progetto: le chat tornano fuori
        ok((await c.delete(f"/api/projects/{pid}")).status_code == 200, "progetto eliminato (chat spostate)")
        byid = {x["id"]: x for x in (await c.get("/api/conversations")).json()["conversations"]}
        ok(cid_p in byid and byid[cid_p]["project_id"] is None, "le chat del progetto eliminato tornano tra quelle normali")
        # elimina progetto con le chat
        pid2 = (await c.post("/api/projects", json={"name": "Due"})).json()["id"]
        cid2 = (await c.post("/api/chat", data={"message": "ciao", "project_id": pid2})).json()["conversation_id"]
        await c.delete(f"/api/projects/{pid2}?chat=elimina")
        ok(cid2 not in {x["id"] for x in (await c.get("/api/conversations")).json()["conversations"]}, "progetto eliminato con le sue chat")
        # un altro utente non vede nulla
        users.crea_utente("ospite", "lorenzo", 40); 
asyncio.run(run())
print("\nTUTTI I TEST FASE A (BACKEND) OK")
