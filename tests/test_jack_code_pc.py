"""Jack Code sui PC: operazioni sui file chiuse nella cartella, copie e ripristino, codice di
collegamento, un PC finto che si collega a /ws/pc e lavora davvero, sessioni, permesso dei comandi."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", PIANI_ASSEGNATI="", AMMINISTRATORI="")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import asyncio
import json
import shutil
import threading
import uuid

# Cartelle di prova dentro il progetto (le cartelle temporanee di Windows stanno in posti vietati).
PROVA = RADICE / "tests" / f"_prova_pc_{uuid.uuid4().hex[:6]}"
LAVORO = PROVA / "progetto"
os.environ["JACK_PC_DATI"] = str(PROVA / "dati_pc")
LAVORO.mkdir(parents=True)

from fastapi.testclient import TestClient
from app import ai_router, collegamento_pc, main, pc_strumenti as ps, users

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

try:
    # ---------------------------------------------------------------- regole sui percorsi
    def errore(f):
        try:
            f()
        except ps.ErrorePC as exc:
            return str(exc)
        return ""

    chk("radice: niente cartella utente intera", "utente intera" in errore(lambda: ps.radice_valida(str(_pl.Path.home()))))
    chk("radice: niente disco intero", "disco intero" in errore(lambda: ps.radice_valida(_pl.Path(RADICE.anchor).as_posix())))
    chk("radice: cartella inesistente", "non esiste" in errore(lambda: ps.radice_valida(str(PROVA / "nessuna"))))
    r = ps.radice_valida(str(LAVORO))
    chk("radice valida", r == LAVORO.resolve())
    chk("niente uscite con ..", "fuori dalla cartella" in errore(lambda: ps.risolvi(r, "../fuori.txt", False)))
    chk("niente percorsi assoluti fuori", "fuori dalla cartella" in errore(lambda: ps.risolvi(r, str(RADICE / "README.md"))))
    (LAVORO / ".env").write_text("CHIAVE=segreta\n", encoding="utf-8")
    (LAVORO / ".env.example").write_text("CHIAVE=\n", encoding="utf-8")
    chk(".env non si legge", "chiavi o password" in errore(lambda: ps.leggi(r, ".env")))
    chk(".env non si scrive", "chiavi o password" in errore(lambda: ps.scrivi(r, "config/.env", "x")))
    chk(".env.example si legge", "CHIAVE=" in ps.leggi(r, ".env.example"))

    # ---------------------------------------------------------------- scrivere, modificare, annullare
    e = ps.scrivi(r, "src/app.py", "print('ciao')\nprint('fine')\n")
    chk("file nuovo creato", e["nuovo"] and (LAVORO / "src" / "app.py").exists(), e)
    e = ps.modifica(r, "src/app.py", "print('ciao')", "print('ciao mondo')")
    chk("modifica unica", "ciao mondo" in (LAVORO / "src/app.py").read_text(encoding="utf-8"), e)
    chk("modifica ambigua rifiutata", "compare 2 volte" in errore(lambda: ps.modifica(r, "src/app.py", "print(", "x")))
    chk("testo assente rifiutato", "non c'e'" in errore(lambda: ps.modifica(r, "src/app.py", "nulla", "x")))
    ps.ripristina(r, "src/app.py")
    chk("ripristino: torna com'era", (LAVORO / "src/app.py").read_text(encoding="utf-8") == "print('ciao')\nprint('fine')\n")
    (LAVORO / "win.txt").write_bytes(b"uno\r\ndue\r\n")
    ps.modifica(r, "win.txt", "due", "tre")
    chk("a capo di Windows conservati", (LAVORO / "win.txt").read_bytes() == b"uno\r\ntre\r\n")
    ps.elimina(r, "win.txt")
    chk("eliminato (spostato tra le copie)", not (LAVORO / "win.txt").exists())
    ps.ripristina(r, "win.txt")
    chk("eliminato e rimesso", (LAVORO / "win.txt").read_bytes() == b"uno\r\ntre\r\n")
    ps.scrivi(r, "nuovo.md", "# nuovo\n")
    ps.ripristina(r, "nuovo.md")
    chk("creato da Jack e annullato: tolto", not (LAVORO / "nuovo.md").exists())
    chk("copie fuori dal progetto", not any(p.name == "copie" for p in LAVORO.rglob("*")))

    # ---------------------------------------------------------------- cercare e comandi
    chk("cerca file", "src/app.py" in ps.cerca_file(r, "app"))
    chk("cerca nel codice", "src/app.py:1:" in ps.cerca_testo(r, "ciao"))
    chk("la ricerca salta .env", ".env:" not in ps.cerca_testo(r, "CHIAVE") and ".env.example:1" in ps.cerca_testo(r, "CHIAVE"))
    uscita = ps.comando(r, "echo jack-prova")
    chk("comando eseguito nella cartella", "jack-prova" in uscita and "uscita 0" in uscita, uscita)
    chk("schema della cartella", "src/" in ps.schema(r) and "app.py" in ps.schema(r))
    s = ps.esegui("cartelle", {"percorso": str(LAVORO)})
    chk("cartelle per la scelta", s["ok"] and s["valida"] and any(c["nome"] == "src" for c in s["cartelle"]), s)
    chk("scorciatoie senza percorso", ps.esegui("cartelle", {})["ok"])
    chk("esegui: errore spiegato", ps.esegui("leggi", {"cartella": str(LAVORO), "percorso": "../x"})["ok"] is False)

    # ---------------------------------------------------------------- codice di collegamento
    users.registra("gianluca.neroni", "g@prova.it", "segreta123", confermata=True)
    users.registra("carla", "carla@prova.it", "segreta123", confermata=True)
    codice = collegamento_pc.nuovo_codice("gianluca.neroni")
    chk("codice valido", collegamento_pc.utente_da_codice(codice) == "gianluca.neroni")
    chk("codice alterato rifiutato", collegamento_pc.utente_da_codice(codice[:-2] + "00") is None)
    chk("codice di un altro formato rifiutato", collegamento_pc.utente_da_codice("jack2.x.y") is None)

    # ---------------------------------------------------------------- un PC finto collegato davvero
    with TestClient(main.app) as c:
        chk("login sviluppatore", c.post("/login", data={"username": "gianluca.neroni", "password": "segreta123"}).status_code == 200)
        codice_api = c.post("/api/code/pc/codice").json()["codice"]
        chk("codice dall'API", collegamento_pc.utente_da_codice(codice_api) == "gianluca.neroni")
        chk("nessun PC all'inizio", c.get("/api/code/pc").json()["pc"] == [])
        pc_id = uuid.uuid4().hex
        with c.websocket_connect("/ws/pc") as ws:
            ws.send_text(json.dumps({"codice": codice_api, "pc_id": pc_id, "sistema": "Windows 11", "host": "prova"}))
            ciao = json.loads(ws.receive_text())
            chk("PC accolto col nome PC1", ciao.get("ok") and ciao.get("nome") == "PC1", ciao)
            elenco = c.get("/api/code/pc").json()["pc"]
            chk("PC acceso nell'elenco", elenco and elenco[0]["id"] == pc_id and elenco[0]["acceso"], elenco)

            def chiamata(dove, metodo, url, corpo):
                dove["r"] = getattr(c, metodo)(url, json=corpo)

            def fai_il_pc():
                """Il PC finto: riceve una richiesta, la esegue davvero e risponde."""
                dati = json.loads(ws.receive_text())
                esito = ps.esegui(dati["azione"], dati["argomenti"])
                ws.send_text(json.dumps({"tipo": "esito", "id": dati["id"], "esito": esito}))
                return dati

            fuori = {}
            t = threading.Thread(target=chiamata, args=(fuori, "post", "/api/code/cartelle", {"pc": pc_id, "percorso": str(LAVORO)}))
            t.start(); richiesta = fai_il_pc(); t.join(10)
            chk("cartelle chieste al PC", richiesta["azione"] == "cartelle" and fuori["r"].status_code == 200
                and any(x["nome"] == "src" for x in fuori["r"].json()["cartelle"]), fuori.get("r") and fuori["r"].text)

            t = threading.Thread(target=chiamata, args=(fuori, "post", "/api/code/sessioni", {"pc": pc_id, "cartella": str(LAVORO), "testo": "Sistema il login"}))
            t.start(); fai_il_pc(); t.join(10)
            sessione = fuori["r"].json()
            chk("sessione creata", fuori["r"].status_code == 200 and sessione["tipo"] == "codice"
                and sessione["name"].startswith(LAVORO.name) and "Sistema il login" in sessione["name"], sessione)
            progetti = c.get("/api/conversations").json()["projects"]
            p = next((x for x in progetti if x["id"] == sessione["id"]), {})
            chk("sessione nell'elenco con PC e cartella", p.get("tipo") == "codice" and p.get("luogo", {}).get("pc_nome") == "PC1"
                and p["luogo"]["cartella"] == str(LAVORO.resolve()), p)

            t = threading.Thread(target=chiamata, args=(fuori, "post", "/api/code/sessioni", {"pc": pc_id, "cartella": str(_pl.Path.home())}))
            t.start(); fai_il_pc(); t.join(10)
            chk("cartella utente intera rifiutata", fuori["r"].status_code == 400 and "utente intera" in fuori["r"].json()["error"], fuori["r"].text)

            chk("rinomina PC", c.patch(f"/api/code/pc/{pc_id}", json={"nome": "Portatile"}).json().get("nome") == "Portatile")
            chk("nome nuovo nell'elenco", c.get("/api/code/pc").json()["pc"][0]["nome"] == "Portatile")
        # Chiusa la connessione il PC risulta spento ma resta conosciuto.
        for _ in range(20):
            elenco = c.get("/api/code/pc").json()["pc"]
            if elenco and not elenco[0]["acceso"]:
                break
            asyncio.run(asyncio.sleep(0.05))
        chk("PC spento dopo la disconnessione", elenco and not elenco[0]["acceso"], elenco)

        with c.websocket_connect("/ws/pc") as ws:
            ws.send_text(json.dumps({"codice": codice_api[:-1] + "0", "pc_id": pc_id}))
            chk("codice sbagliato: rifiutato per sempre", json.loads(ws.receive_text()).get("definitivo") is True)

        carla = TestClient(main.app)
        carla.post("/login", data={"username": "carla", "password": "segreta123"})
        chk("senza piano: niente Jack Code sui PC", carla.get("/api/code/pc").status_code == 402
            and carla.post("/api/code/pc/codice").status_code == 402)
        chk("«Questo PC» non esiste sul server pubblico", all(x["id"] != "questo-pc" for x in c.get("/api/code/pc").json()["pc"]))
        chk("collegare a Jack online solo dall'app sul PC", c.post("/api/code/online", json={"codice": codice_api}).status_code == 400)

    # ---------------------------------------------------------------- Questo PC e permesso dei comandi
    os.environ["JACK_PERSONALE"] = "1"
    try:
        chk("«Questo PC» nell'app sul PC", collegamento_pc.elenco("gianluca.neroni")[0]["id"] == "questo-pc")
        luogo = {"pc": "questo-pc", "pc_nome": "Questo PC", "cartella": str(LAVORO.resolve())}
        stato = {"luogo_pc": luogo, "username": "gianluca.neroni", "conv_id": "chat-1"}
        eventi = []
        ai_router._EVENTI.set(lambda t, d: eventi.append((t, d)))

        async def prova_strumenti():
            out = {}
            out["scrivi"] = await ai_router._esegui_pc(stato, "scrivi_file", {"percorso": "nota.txt", "contenuto": "ciao\n"})
            out["leggi"] = await ai_router._esegui_pc(stato, "leggi_file", {"percorso": "nota.txt"})

            async def rispondi_no():
                while not collegamento_pc._CONSENSI:
                    await asyncio.sleep(0.01)
                cid = next(iter(collegamento_pc._CONSENSI))
                out["altro_utente"] = collegamento_pc.rispondi_consenso("carla", cid, "si")
                collegamento_pc.rispondi_consenso("gianluca.neroni", cid, "no")
            asyncio.create_task(rispondi_no())
            out["negato"] = await ai_router._esegui_pc(stato, "esegui_comando", {"comando": "echo segreto", "perche": "prova"})

            async def rispondi_sempre():
                while not collegamento_pc._CONSENSI:
                    await asyncio.sleep(0.01)
                collegamento_pc.rispondi_consenso("gianluca.neroni", next(iter(collegamento_pc._CONSENSI)), "sempre")
            asyncio.create_task(rispondi_sempre())
            out["sempre"] = await ai_router._esegui_pc(stato, "esegui_comando", {"comando": "echo uno", "perche": "prova"})
            out["poi"] = await ai_router._esegui_pc(stato, "esegui_comando", {"comando": "echo due", "perche": "prova"})
            return out

        out = asyncio.run(prova_strumenti())
        chk("strumento scrivi sul PC", out["scrivi"].startswith("Creato nota.txt"), out["scrivi"])
        chk("strumento leggi sul PC", "1| ciao" in out["leggi"], out["leggi"])
        chk("un altro account non risponde al permesso", out["altro_utente"] is False)
        chk("comando negato: non eseguito", "NON ha dato il permesso" in out["negato"], out["negato"])
        chk("comando con permesso «sempre»", "uno" in out["sempre"] and "due" in out["poi"], out)
        consensi = [json.loads(d) for t, d in eventi if t == "consenso"]
        chk("in chat arriva la richiesta di permesso col comando", len(consensi) == 2 and consensi[0]["comando"] == "echo segreto"
            and consensi[0]["pc"] == "Questo PC", consensi)
        chk("in chat si sa quale file e' cambiato", any(t == "file-pc" and "nota.txt" in d for t, d in eventi))
        prompt = asyncio.run(ai_router._prompt_pc("gianluca.neroni", luogo))
        chk("istruzioni per Jack con cartella e file", "JACK CODE SUL PC" in prompt and "nota.txt" in prompt and str(LAVORO.resolve()) in prompt)
    finally:
        os.environ["JACK_PERSONALE"] = ""
finally:
    shutil.rmtree(PROVA, ignore_errors=True)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
