import pathlib as _pl, tempfile as _tf
RADICE = _pl.Path(__file__).resolve().parent.parent
TEMP = _pl.Path(_tf.gettempdir())
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="")  # Niente database vero nelle prove
import asyncio, json, os, sys, tempfile
from pathlib import Path
tmp = Path(tempfile.mkdtemp(prefix="jack-test-", dir=Path.home())).resolve(); os.chdir(tmp)
sys.path.insert(0, str(RADICE))
os.environ.update(SECRET_KEY="k", ADMIN1_USERNAME="lorenzo", ADMIN1_PASSWORD_HASH="x", OPENROUTER_API_KEY="x",
                  DATI_LOCALI="1", DATI_LOCALI_DIR=str(tmp / "dati"))
import httpx
from app import ai_router, main, users, pc, config, storage
ok = lambda c, m: print(("OK  " if c else "FAIL"), m) or (c or sys.exit(1))

docs = tmp / "Documenti"; docs.mkdir()
(docs / "voti.txt").write_text("Matematica: 6\nItaliano: 7\n", encoding="utf-8")
lanciati = []; pc._lancia = lambda a: lanciati.append(a); pc._apri_con_sistema = lambda x: lanciati.append(["sistema", x])

copione = []      # lista di risposte del finto modello
viste = []        # (tools passati, n. messaggi)
def tc(_nome, **args):
    return {"choices": [{"message": {"role": "assistant", "content": None,
            "tool_calls": [{"id": f"c{len(viste)}", "type": "function", "function": {"name": _nome, "arguments": json.dumps(args)}}]}}]}
def testo(t): return {"choices": [{"message": {"role": "assistant", "content": t}}]}
async def finto(messages, model, tools):
    viste.append(sorted(t["function"]["name"] for t in tools) if tools else None)
    if not copione: return testo("fine")
    r = copione.pop(0)
    if isinstance(r, Exception): raise r
    return r
ai_router._chiama_openrouter = finto
from app import collegamento_pc
automatici = []  # nelle prove non si va al server vero
async def finto_collega(server, utente, password, otp="", solo_se_libero=False): automatici.append((utente, solo_se_libero))
collegamento_pc.collega_in_automatico = finto_collega

async def run():
    main._semina_sviluppatori(); users.imposta_password("lorenzo", "pw1234")
    users.crea_utente("mario", "lorenzo", 50); users.imposta_password("mario", "pw5678")
    async def client(host="127.0.0.1"):
        t = httpx.ASGITransport(app=main.app, client=(host, 5555))
        return httpx.AsyncClient(transport=t, base_url="http://127.0.0.1:8000")
    async def login(c, u, p):
        r = await c.post("/login", data={"username": u, "password": p}); assert r.status_code == 303, r.text
    async def chat(c, msg, conv=""):
        r = await c.post("/api/chat", data={"message": msg, "conversation_id": conv}); return r.status_code, r.json()

    async with await client() as c:
        await login(c, "lorenzo", "pw1234")
        r = await c.get("/api/pc/stato"); d = r.json()
        ok(d["disponibile"] and d["cartelle"] is not None, "stato: disponibile in locale per lo sviluppatore")
        # interruttore spento (di partenza e' acceso): nessuno strumento pc
        ok(d["preferenze"]["controllo_pc"] if "preferenze" in d else (await c.get("/api/preferenze")).json()["preferenze"]["controllo_pc"], "di partenza il controllo e' acceso")
        await c.patch("/api/preferenze", json={"controllo_pc": False})
        copione[:] = [testo("ok")]; viste.clear()
        await chat(c, "ciao")
        ok(viste and not any(n.startswith("pc_") for n in viste[0]), "interruttore spento: nessuno strumento pc_ offerto")
        # preferenze: cartella non valida rifiutata, valida accettata
        r = await c.patch("/api/preferenze", json={"cartelle_pc": [str(tmp / "nonesiste")]}); ok(r.status_code == 400, "cartella inesistente rifiutata nelle preferenze")
        r = await c.patch("/api/preferenze", json={"cartelle_pc": ["/"]}); ok(r.status_code == 400, "radice rifiutata")
        r = await c.patch("/api/preferenze", json={"pc_conferma": "boh"}); ok(r.status_code == 400, "livello di conferma non valido rifiutato")
        r = await c.patch("/api/preferenze", json={"controllo_pc": True, "cartelle_pc": [str(docs)]}); ok(r.status_code == 200 and r.json()["preferenze"]["controllo_pc"], "interruttore e cartella salvati")

        await c.patch("/api/preferenze", json={"pc_conferma": "sempre"})  # in automatico chiede solo per le cose delicate
        # --- scenario 1: cerca -> leggi -> modifica (conferma) ---
        copione[:] = [tc("pc_cerca_file", nome="voti"), tc("pc_leggi_file", percorso=str(docs / "voti.txt")),
                      tc("pc_modifica_file", percorso=str(docs / "voti.txt"), cerca="Matematica: 6", sostituisci="Matematica: 8"),
                      testo("Ho alzato il voto di matematica a 8.")]
        viste.clear()
        st, d = await chat(c, "alza il voto di matematica nel file voti")
        ok(st == 200 and "pc_conferma" in d, "la modifica chiede conferma (modo 'rischiose')")
        ok("pc_modifica_file" in viste[0], "strumenti pc offerti con interruttore acceso")
        ok("Matematica: 8" in d["pc_conferma"]["dettagli"] and (docs / "voti.txt").read_text().startswith("Matematica: 6"), "descrizione chiara e file ancora intatto")
        ok(len(d["pc_conferma"]["azioni_fatte"]) == 2, "le 2 azioni di sola lettura sono già state fatte senza chiedere")
        conv = d["conversation_id"]
        r = await c.post("/api/pc/conferma", json={"id": d["pc_conferma"]["id"], "consenti": True}); d2 = r.json()
        ok(r.status_code == 200 and "alzato il voto" in d2["reply"], "dopo il consenso Jack finisce il lavoro")
        ok((docs / "voti.txt").read_text() == "Matematica: 8\nItaliano: 7\n", "il file è stato modificato davvero")
        ok("Azioni sul PC" in d2["reply"] and "Modificato voti.txt" in d2["reply"], "la risposta elenca le azioni eseguite")
        ok(list((tmp / "dati" / "backup_pc").glob("*_voti.txt")), "backup creato")
        msgs = storage.messaggi(conv); ok(msgs[-1]["role"] == "assistant" and "Azioni sul PC" in msgs[-1]["content"], "risposta salvata nella chat")
        r = await c.post("/api/pc/conferma", json={"id": d["pc_conferma"]["id"], "consenti": True}); ok(r.status_code == 404, "la stessa conferma non vale due volte")

        # --- scenario 2: rifiuto ---
        copione[:] = [tc("pc_scrivi_file", percorso=str(docs / "nuovo.txt"), contenuto="x"), testo("Va bene, non l'ho creato.")]
        st, d = await chat(c, "crea nuovo.txt")
        r = await c.post("/api/pc/conferma", json={"id": d["pc_conferma"]["id"], "consenti": False}); d2 = r.json()
        ok(not (docs / "nuovo.txt").exists() and "Rifiutato dall'utente" in d2["reply"], "rifiuto: niente creato e annotato")

        await c.patch("/api/preferenze", json={"pc_conferma": "rischiose"})
        # --- scenario 3: apertura browser senza conferma (non rischiosa) ---
        lanciati.clear()
        pc._eseguibile_browser = lambda k: "/bin/chrome" if k == "chrome" else None
        bd = tmp / "cd"; bd.mkdir(); (bd / "Local State").write_text(json.dumps({"profile": {"info_cache": {"Profile 2": {"name": "Lorenzo", "user_name": "l@x.it"}}}}))
        pc._dir_dati_browser = lambda k: bd if k == "chrome" else None
        copione[:] = [tc("pc_elenca_browser"), tc("pc_apri_url", cerca="offerte pc", browser="chrome", profilo="Lorenzo"), testo("Fatto, ho aperto Chrome.")]
        st, d = await chat(c, "aprimi chrome con il mio account e cerca offerte pc")
        ok("pc_conferma" not in d and lanciati and lanciati[-1][1] == "--profile-directory=Profile 2", "browser aperto col profilo giusto senza conferma")
        ok("Chrome" in d["reply"] and "Azioni sul PC" in d["reply"], "riepilogo azioni")

        # --- scenario 4: avvia programma chiede conferma; con 'sempre' anche apri_url ---
        r = await c.patch("/api/preferenze", json={"pc_conferma": "sempre"})
        copione[:] = [tc("pc_apri_url", url="https://example.org"), testo("ok")]
        st, d = await chat(c, "apri example.org"); ok("pc_conferma" in d, "modo 'sempre': anche aprire un sito chiede conferma")
        await c.post("/api/pc/conferma", json={"id": d["pc_conferma"]["id"], "consenti": False})
        r = await c.patch("/api/preferenze", json={"pc_conferma": "mai"})
        n = len(lanciati)
        copione[:] = [tc("pc_scrivi_file", percorso=str(docs / "libero.txt"), contenuto="senza ma e senza se"), testo("Creato.")]
        st, d = await chat(c, "crea libero.txt")
        ok("pc_conferma" not in d and (docs / "libero.txt").read_text() == "senza ma e senza se", "modo 'mai': agisce subito")
        r = await c.patch("/api/preferenze", json={"pc_conferma": "rischiose"})

        # --- scenario 5: sicurezza dei percorsi anche se l'AI ci prova ---
        copione[:] = [tc("pc_leggi_file", percorso=str(tmp / "dati" / "x")), tc("pc_scrivi_file", percorso="/etc/passwd", contenuto="x"),
                      tc("pc_leggi_file", percorso=str(Path(str(RADICE / ".env")))), testo("non posso")]
        st, d = await chat(c, "leggi cose che non devi")
        ok("pc_conferma" not in d, "azione certamente vietata: nessun riquadro di conferma inutile")
        ok((not Path("/etc/passwd").exists() or not Path("/etc/passwd").read_text().startswith("x")) and d["reply"].count("Non riuscito") >= 3, "percorsi fuori zona/protetti rifiutati dal codice, non dall'AI")

        # --- scenario 6: errore dell'AI a metà ---
        copione[:] = [tc("pc_leggi_file", percorso=str(docs / "voti.txt")), *[ai_router.AIRouterError("limite raggiunto")] * 30]  # anche i modelli di riserva non rispondono
        st, d = await chat(c, "leggi voti")
        ok(st == 200 and "alcune azioni" in d["reply"] and "limite raggiunto" in d["reply"], "errore AI dopo azioni: lo dice con onestà")
        # --- scenario 7: giri massimi ---
        copione[:] = [tc("pc_elenca_cartella", percorso=str(docs)) for _ in range(30)]
        viste.clear(); st, d = await chat(c, "loop")
        ok(st == 200 and len(viste) <= ai_router.MAX_GIRI_PC + 3 and viste[-1] is None, "numero di passaggi limitato; l'ultimo senza strumenti")
        # --- scenario 8: scadenza / altri utenti ---
        await c.patch("/api/preferenze", json={"pc_conferma": "sempre"})
        copione[:] = [tc("pc_scrivi_file", percorso=str(docs / "z.txt"), contenuto="z"), testo("ok")]
        st, d = await chat(c, "scrivi z")
        pid = d["pc_conferma"]["id"]
        # interruttore spento nel frattempo -> consenso rifiutato
        await c.patch("/api/preferenze", json={"controllo_pc": False})
        r = await c.post("/api/pc/conferma", json={"id": pid, "consenti": True}); ok(r.status_code == 403 and not (docs / "z.txt").exists(), "interruttore spento dopo la richiesta: non si esegue")
        await c.patch("/api/preferenze", json={"controllo_pc": True})

    # chat vista da fuori (telefono/rete): niente controllo
    async with await client("192.168.1.50") as c2:
        await login(c2, "lorenzo", "pw1234")
        d = (await c2.get("/api/pc/stato")).json(); ok(not d["disponibile"] and "finestra" in d["motivo"], "da un altro dispositivo: non disponibile")
        copione[:] = [testo("ok")]; viste.clear(); await chat(c2, "ciao")
        ok(not any(n.startswith("pc_") for n in viste[0]), "da un altro dispositivo nessuno strumento pc_")
    async with await client() as c3:
        await login(c3, "lorenzo", "pw1234")
        c3.headers["x-forwarded-for"] = "1.2.3.4"
        ok(not (await c3.get("/api/pc/stato")).json()["disponibile"], "dietro un proxy (x-forwarded-for): non disponibile")
    # utente normale: comanda il SUO computer, non quello di un altro
    collegamento_pc.salva_config_agente("https://jack.example", "codice", "lorenzo")
    async with await client() as c4:
        await login(c4, "mario", "pw5678")
        ok(("mario", True) in automatici, "un ospite che entra non si porta via il computer gia' collegato")
        await c4.patch("/api/preferenze", json={"controllo_pc": True})
        copione[:] = [testo("ok")]; viste.clear(); await chat(c4, "ciao")
        ok(not any(n.startswith("pc_") for n in viste[0]), "computer di un altro: nessuno strumento pc_")
        ok(not (await c4.get("/api/pc/stato")).json()["disponibile"], "computer di un altro: non disponibile")
        r = await c4.post("/api/pc/conferma", json={"id": "x", "consenti": True}); ok(r.status_code == 404, "non conferma richieste non sue")
        r = await c4.post("/api/conferma-azione", json={"id": "x", "password": "y"}); ok(r.status_code == 403, "la gestione account resta agli sviluppatori")
        collegamento_pc.togli_config_agente()
        ok((await c4.get("/api/pc/stato")).json()["disponibile"], "computer libero: l'account normale comanda il suo")
        copione[:] = [testo("ok")]; viste.clear(); await chat(c4, "ciao")
        ok(any(n.startswith("pc_") for n in viste[0]) and "elenca_utenti" not in viste[0], "strumenti del PC si', gestione account no")
        r = await c4.get("/api/pc/installa?sistema=mac"); ok(r.status_code == 200 and "Mac" in r.headers["content-disposition"], "puo' scaricare il collegamento")
        codice = (await c4.post("/api/pc/accedi-agente", json={"username": "mario", "password": "pw5678"})).json()["codice"]
        ok(collegamento_pc.utente_da_codice(codice) == "mario", "il suo codice vale solo per lui")
        from app import users as u
        u.ottieni_utente("mario")["stato"] = "attivo"
        vero = u.e_bloccato; u.e_bloccato = lambda x: x.get("username") == "mario" or vero(x)
        ok(collegamento_pc.utente_da_codice(codice) is None, "bloccato: il codice non vale piu'")
        for metodo, via in (("get", "/api/pc/installa"), ("get", "/api/pc/diretta"), ("get", "/api/pannello/file?percorso=x"), ("post", "/api/pc/conferma")):
            r = await getattr(c4, metodo)(via); ok(r.status_code == 403, "bloccato: " + via)
        u.e_bloccato = vero
    # il pannello dei file: si legge e si salva, i segreti restano nascosti
    async with await client() as c6:
        await login(c6, "lorenzo", "pw1234")
        await c6.patch("/api/preferenze", json={"controllo_pc": True, "cartelle_pc": [str(docs)]})
        (docs / "sito.html").write_text("<h1>Ciao</h1>", encoding="utf-8")
        (docs / ".env").write_text("CHIAVE_SEGRETA=abc123supersegreto\n", encoding="utf-8")
        r = await c6.get("/api/pannello/file", params={"percorso": str(docs / "sito.html")})
        ok(r.status_code == 200 and "<h1>Ciao" in r.json()["testo"] and not r.json()["sola_lettura"], "pannello: un file si apre e si puo' modificare")
        r = await c6.post("/api/pannello/file", json={"percorso": "sito.html", "testo": "<h1>Nuovo</h1>"})
        ok(r.status_code == 200 and "Nuovo" in (docs / "sito.html").read_text(encoding="utf-8"), "pannello: il salvataggio scrive il file")
        r = await c6.get("/api/pannello/file", params={"percorso": str(docs / ".env")})
        ok(r.status_code == 200 and r.json()["sola_lettura"] and "abc123supersegreto" not in r.json()["testo"], "pannello: .env letto senza segreti e solo in lettura")
        r = await c6.post("/api/pannello/file", json={"percorso": str(docs / ".env"), "testo": r.json()["testo"]})
        ok(r.status_code == 400 and "abc123supersegreto" in (docs / ".env").read_text(encoding="utf-8"), "pannello: non salva i segnaposto sopra i segreti")
        r = await c6.get("/api/pannello/file", params={"percorso": str(Path.home() / "fuori.txt")})
        ok(r.status_code == 400, "pannello: fuori dalle cartelle consentite no")
        ok((await (await client()).get("/api/pannello/file?percorso=x")).status_code == 401, "pannello: serve l'accesso")
        r = await c6.post("/api/pannello/sql", json={"testo": "create table t(a, b); insert into t values (1, 'x'), (2, 'y'); select * from t order by a;"})
        d = r.json()
        ok(r.status_code == 200 and d["risultati"][-1]["righe"] == [[1, "x"], [2, "y"]] and not d["errore"], "sql: crea, inserisce e mostra la tabella")
        d = (await c6.post("/api/pannello/sql", json={"testo": "select * from non_esiste;"})).json()
        ok("no such table" in d["errore"], "sql: un errore si legge")
        d = (await c6.post("/api/pannello/sql", json={"testo": "attach database 'fuori.db' as f;"})).json()
        ok(d["errore"] and not (tmp / "fuori.db").exists(), "sql: ATTACH vietato, nessun file creato")
        d = (await c6.post("/api/pannello/sql", json={"testo": "with recursive r(n) as (select 1 union all select n+1 from r) select count(*) from r;"})).json()
        ok("Tempo massimo" in d["errore"], "sql: una query infinita viene fermata")
        r = await c6.post("/api/pc/esegui-codice", data={"codice": "print(6*7)", "linguaggio": "python"})
        ok(r.status_code == 200 and r.json()["stdout"].strip() == "42", "python: si avvia e restituisce l'output")
        # l'esploratore: cartelle, nuovo file, rinomina, Cestino
        (docs / "sotto").mkdir(exist_ok=True)
        d = (await c6.get("/api/pannello/cartella", params={"percorso": str(docs)})).json()
        nomi = {v["nome"]: v["cartella"] for v in d["voci"]}
        ok(nomi.get("sotto") is True and nomi.get("sito.html") is False, "esploratore: elenca cartelle e file")
        ok([v["cartella"] for v in d["voci"]][:1] == [True], "esploratore: le cartelle vengono prima")
        r = await c6.get("/api/pannello/cartella", params={"percorso": str(Path.home())})
        ok(r.status_code == 400, "esploratore: fuori dalle cartelle consentite no")
        r = await c6.post("/api/pannello/operazione", json={"operazione": "nuovo_file", "percorso": str(docs), "nome": "nuovo.py"})
        ok(r.status_code == 200 and (docs / "nuovo.py").exists(), "esploratore: nuovo file")
        r = await c6.post("/api/pannello/operazione", json={"operazione": "nuovo_file", "percorso": str(docs), "nome": "nuovo.py"})
        ok(r.status_code == 400 and "esiste" in r.json()["error"], "esploratore: non sovrascrive un file che esiste")
        r = await c6.post("/api/pannello/operazione", json={"operazione": "nuovo_file", "percorso": str(docs), "nome": "../fuga.py"})
        ok(r.status_code == 400 and not (tmp / "fuga.py").exists(), "esploratore: nomi con / non passano")
        r = await c6.post("/api/pannello/operazione", json={"operazione": "nuova_cartella", "percorso": str(docs), "nome": "altra"})
        ok(r.status_code == 200 and (docs / "altra").is_dir(), "esploratore: nuova cartella")
        r = await c6.post("/api/pannello/operazione", json={"operazione": "rinomina", "percorso": str(docs / "nuovo.py"), "nome": "vecchio.py"})
        ok(r.status_code == 200 and (docs / "vecchio.py").exists() and not (docs / "nuovo.py").exists(), "esploratore: rinomina")
        r = await c6.post("/api/pannello/operazione", json={"operazione": "cestino", "percorso": str(docs / "vecchio.py")})
        ok(r.status_code == 200 and not (docs / "vecchio.py").exists(), "esploratore: il file va nel Cestino")
        r = await c6.post("/api/pannello/operazione", json={"operazione": "cestino", "percorso": str(Path.home() / "fuori.txt")})
        ok(r.status_code == 400, "esploratore: il Cestino non tocca fuori dalle cartelle")
    # modalità non locale
    config.DATI_LOCALI = False
    async with await client() as c5:
        await login(c5, "lorenzo", "pw1234")
        ok(not (await c5.get("/api/pc/stato")).json()["disponibile"], "server non locale (es. online): non disponibile")
    config.DATI_LOCALI = True
    print("\nTUTTI I TEST PC (API) OK")
asyncio.run(run())
