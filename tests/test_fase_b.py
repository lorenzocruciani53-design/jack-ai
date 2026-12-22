import pathlib as _pl, tempfile as _tf
RADICE = _pl.Path(__file__).resolve().parent.parent
TEMP = _pl.Path(_tf.gettempdir())
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="")  # Niente database vero nelle prove
import asyncio, os, sys, json
sys.path.insert(0, str(RADICE))
os.environ.update(SECRET_KEY="k", OPENROUTER_API_KEY="proxy-injected", DATI_LOCALI="")
import httpx
from app import ai_router, main, users, storage, memoria
from app import dieta
dieta.ACCESA = False  # qui si guarda l'elenco intero degli strumenti: la dieta ha la sua prova (test_dieta.py)

cattura = {"tools": None, "sistema": "", "tool_result": None, "chiama_tool": None}
async def stub(messages, model, tools):
    if tools is not None:
        cattura["sistema"] = messages[0].get("content", "")
    if any(m.get("role") == "tool" for m in messages):
        cattura["tool_result"] = [m for m in messages if m.get("role") == "tool"][-1]["content"]
        return {"choices": [{"message": {"role": "assistant", "content": "fatto"}}]}
    if tools is not None:
        cattura["tools"] = [t["function"]["name"] for t in tools]
    if cattura["chiama_tool"]:
        nome, args = cattura["chiama_tool"]
        return {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [{"id": "c1", "function": {"name": nome, "arguments": json.dumps(args)}}]}}]}
    s = messages[0].get("content", "").lower()
    return {"choices": [{"message": {"role": "assistant", "content": "Titolo" if "titolo" in s[:200] else "Risposta"}}]}
ai_router._chiama_openrouter = stub
ok = lambda c, m: print(("OK  " if c else "FAIL"), m) or (c or sys.exit(1))

async def run():
    users.registra("lorenzo", "lorenzo@example.com", "pw1234", confermata=True)
    t = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=t, base_url="http://t") as c:
        ok((await c.get("/api/preferenze")).status_code == 401, "preferenze: serve il login")
        r = await c.post("/login", data={"username": "lorenzo", "password": "pw1234"}); ok(r.status_code == 303, "login")

        # --- preferenze ---
        P = (await c.get("/api/preferenze")).json()
        ok(P["preferenze"]["ricerca_web"] is True and P["preferenze"]["siti_consentiti"] == [] and P["preferenze"]["stile_risposte"] == "equilibrato", "predefiniti ok")
        ok((await c.patch("/api/preferenze", json={"ricerca_web": "si"})).status_code == 400, "booleano non valido rifiutato")
        ok((await c.patch("/api/preferenze", json={"stile_risposte": "urlato"})).status_code == 400, "stile non valido rifiutato")
        ok((await c.patch("/api/preferenze", json={"siti_consentiti": ["non un sito"]})).status_code == 400, "sito non valido rifiutato")
        ok((await c.patch("/api/preferenze", json={"siti_consentiti": ["localhost"]})).status_code == 400, "dominio senza punto rifiutato")
        r = await c.patch("/api/preferenze", json={"siti_consentiti": ["https://www.Wikipedia.org/wiki/Roma", "wikipedia.org", "esempio.it"]})
        ok(r.status_code == 200 and r.json()["preferenze"]["siti_consentiti"] == [], "siti consentiti non piu' usati: sempre nessun limite")
        ok((await c.patch("/api/preferenze", json={"campo_inventato": 1})).json()["preferenze"].get("campo_inventato") is None, "campi sconosciuti ignorati")

        # --- le funzioni spente tolgono gli strumenti all'AI ---
        await c.post("/api/chat", data={"message": "ciao"})
        ok({"ricerca_web", "genera_immagine", "ricorda_informazione", "cerca_nelle_conversazioni_passate"} <= set(cattura["tools"]), "di base Jack ha tutti gli strumenti")
        await c.patch("/api/preferenze", json={"ricerca_web": False, "immagini_video": False, "memoria": False, "cerca_chat": False, "leggi_link": False})
        await c.post("/api/chat", data={"message": "ciao due"})
        spenti = {"ricorda_informazione", "elenca_informazioni_salvate", "dimentica_informazione", "cerca_nelle_conversazioni_passate"}
        ok(not (spenti & set(cattura["tools"])), "memoria spenta: strumenti tolti: " + str(cattura["tools"]))
        ok({"ricerca_web", "genera_immagine"} <= set(cattura["tools"]), "ricerca e immagini restano sempre (sezione Funzioni tolta)")
        # un modello che prova comunque a usarli viene fermato
        cattura["chiama_tool"] = ("cerca_nelle_conversazioni_passate", {"query": "meteo"})
        await c.post("/api/chat", data={"message": "che tempo fa?"})
        ok("spenta nelle impostazioni" in (cattura["tool_result"] or ""), "uno strumento spento non si esegue lo stesso")
        from app import ragionamento
        ok(ragionamento.fallito("cerca_nelle_conversazioni_passate", cattura["tool_result"]),
           "e conta come non fatto (Jack non puo' dire di averlo fatto)")
        stato_finto = {"prefs": {}}
        for nome in (sorted(ai_router._NOMI_PC_TUTTI)[0], sorted(ai_router.connettori_strumenti.NOMI)[0], "squadra_avvia",
                     "genera_video", "strumento_inventato"):
            ok(ragionamento.fallito(nome, ai_router._strumento_mancante(nome, stato_finto)),
               f"strumento che qui non c'e' ({nome}): conta come non fatto")
        cattura["chiama_tool"] = None
        # stile e memoria nel prompt
        from app import ai_router as _ar; memoria.salva_fatto(_ar._chiave_memoria("lorenzo"), "ama il rosso")
        await c.patch("/api/preferenze", json={"stile_risposte": "breve"})
        await c.post("/api/chat", data={"message": "tre"})
        ok("BREVI" in cattura["sistema"], "stile 'breve' arriva nel prompt")
        ok("ama il rosso" not in cattura["sistema"], "con la memoria spenta Jack non usa i ricordi")
        await c.patch("/api/preferenze", json={"memoria": True, "stile_risposte": "equilibrato"})
        await c.post("/api/chat", data={"message": "quattro"})
        ok("ama il rosso" in cattura["sistema"] and "BREVI" not in cattura["sistema"], "memoria riaccesa: i ricordi tornano nel prompt")

        # --- elenco siti consentiti ---
        await c.patch("/api/preferenze", json={"leggi_link": True})
        cattura["chiama_tool"] = ("leggi_pagina_web", {"url": "https://sito-di-prova.invalid/pagina"})
        await c.post("/api/chat", data={"message": "leggi questo"})
        ok("non è tra questi" not in (cattura["tool_result"] or ""), "nessun sito bloccato")
        from app import preferenze as pf
        ok(pf.dominio_consentito("it.wikipedia.org", ["wikipedia.org"]) and not pf.dominio_consentito("wikipedia.org.evil.com", ["wikipedia.org"]) and not pf.dominio_consentito("evilwikipedia.org", ["wikipedia.org"]) and pf.dominio_consentito("qualsiasi.it", []), "match dominio: sottodomini sì, trucchi no")
        cattura["chiama_tool"] = None

        # --- memoria: vedi e cancella ---
        F = (await c.get("/api/memoria")).json()["fatti"]; ok(len(F) == 1 and F[0]["testo"] == "ama il rosso", "memoria visibile")
        ok((await c.delete("/api/memoria/inesistente")).status_code == 404, "elimina fatto inesistente -> 404")
        ok((await c.delete(f"/api/memoria/{F[0]['id']}")).status_code == 200 and (await c.get("/api/memoria")).json()["fatti"] == [], "singolo ricordo eliminato")
        memoria.salva_fatto(_ar._chiave_memoria("lorenzo"), "uno"); memoria.salva_fatto(_ar._chiave_memoria("lorenzo"), "due")
        ok((await c.post("/api/memoria/cancella-tutto", json={"password": "sbagliata"})).status_code == 401, "cancella memoria: password errata rifiutata")
        r = await c.post("/api/memoria/cancella-tutto", json={"password": "pw1234"}); ok(r.json()["eliminate"] == 2, "cancella memoria con password")

        # --- esporta ---
        r = await c.post("/api/projects", json={"name": "Scuola", "instructions": "breve"})
        ok((await c.post("/api/pin/imposta", json={"pin": "4821"})).status_code == 200, "PIN")
        r = await c.post("/api/chat", data={"message": "segreto-bloccato"}); cid_s = r.json()["conversation_id"]
        await c.patch(f"/api/conversations/{cid_s}", json={"locked": True})
        await c.post("/api/pin/blocca")
        r = await c.get("/api/esporta"); D = r.json()
        ok("attachment" in r.headers["content-disposition"], "esporta scarica un file")
        ok(D["account"]["utente"] == "lorenzo" and D["progetti"][0]["nome"] == "Scuola", "esporta: account e progetti")
        testo = json.dumps(D, ensure_ascii=False)
        ok("segreto-bloccato" not in testo and D["conversazioni_protette_escluse"] == 1, "esporta: chat protette escluse senza PIN")
        await c.post("/api/pin/sblocca", json={"pin": "4821"})
        ok("segreto-bloccato" in json.dumps((await c.get("/api/esporta")).json(), ensure_ascii=False), "esporta: con il PIN le chat protette entrano")

        # --- cancella chat ---
        await c.post("/api/pin/blocca")
        ok((await c.post("/api/cancella-chat", json={"password": "no"})).status_code == 401, "cancella chat: password errata")
        r = await c.post("/api/cancella-chat", json={"password": "pw1234"}).__await__().__next__ if False else await c.post("/api/cancella-chat", json={"password": "pw1234"})
        J = r.json(); ok(J["saltate"] == 1 and J["eliminate"] >= 1, f"cancella chat: elimina le libere e salta la protetta {J}")
        L = (await c.get("/api/conversations")).json()["conversations"]
        ok(len(L) == 1 and L[0]["nascosta"], "resta solo la chat protetta")
        ok((await c.get("/api/conversations")).json()["projects"][0]["name"] == "Scuola", "i progetti non vengono toccati")

        # --- password ---
        ok((await c.post("/api/imposta-password", json={"password": "nuovissima"})).status_code == 403, "imposta-password non basta per cambiarla (niente flag di password provvisoria)")
        ok((await c.post("/api/cambia-password", json={"attuale": "x", "nuova": "abcd1234"})).status_code == 401, "cambia password: attuale errata")
        ok((await c.post("/api/cambia-password", json={"attuale": "pw1234", "nuova": "ab"})).status_code == 400, "cambia password: nuova troppo corta")
        ok((await c.post("/api/cambia-password", json={"attuale": "pw1234", "nuova": "nuova5678"})).status_code == 200, "password cambiata")
        c2 = httpx.AsyncClient(transport=t, base_url="http://t")
        ok((await c2.post("/login", data={"username": "lorenzo", "password": "pw1234"})).status_code != 303, "la vecchia password non vale più")
        ok((await c2.post("/login", data={"username": "lorenzo", "password": "nuova5678"})).status_code == 303, "la nuova password funziona")
        # pausa dopo troppi errori
        for _ in range(5): r = await c.post("/api/cambia-password", json={"attuale": "x", "nuova": "abcd1234"})
        ok((await c.post("/api/cambia-password", json={"attuale": "nuova5678", "nuova": "abcd1234"})).status_code == 429, "dopo 5 errori la password è in pausa")
    print("\nTUTTI I TEST FASE B (BACKEND) OK")
asyncio.run(run())
