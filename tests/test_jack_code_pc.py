"""Jack Code sui PC: operazioni sui file chiuse nella cartella, copie e ripristino, codice di
collegamento, un PC finto che si collega a /ws/pc e lavora davvero, sessioni, permesso dei comandi."""
import pathlib as _pl
import time
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", PIANI_ASSEGNATI="", AMMINISTRATORI="")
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

    # ---------------------------------------------------------------- anteprima e modifiche della sessione
    import base64, time as _t
    _t.sleep(0.05); inizio = _t.time()
    ps.scrivi(r, "sito/index.html", "<h1>Ciao</h1>\n")
    ps.scrivi(r, "sito/stile.css", "h1 { color: red; }\n")
    ps.modifica(r, "src/app.py", "print('fine')", "print('fine!')\nprint('altro')")
    g = ps.esegui("grezzo", {"cartella": str(LAVORO), "percorso": "sito"})
    chk("anteprima: una cartella vuol dire la sua index.html", g["ok"] and g["percorso"] == "sito/index.html"
        and base64.b64decode(g["b64"]) == b"<h1>Ciao</h1>\n", g)
    chk("anteprima: niente .env", ps.esegui("grezzo", {"cartella": str(LAVORO), "percorso": ".env"})["ok"] is False)
    m = {f["percorso"]: f for f in ps.modifiche(r, inizio)}
    chk("modifiche della sessione", set(m) == {"sito/index.html", "sito/stile.css", "src/app.py"}, m)
    chk("modifiche: nuovo e modificato con le righe", m["sito/index.html"]["stato"] == "nuovo" and m["src/app.py"]["stato"] == "modificato"
        and m["src/app.py"]["piu"] == 2 and m["src/app.py"]["meno"] == 1, m)
    chk("modifiche di prima della sessione escluse", "win.txt" not in m)
    d = ps.differenze(r, "src/app.py", inizio)
    chk("differenze riga per riga", "-print('fine')" in d["righe"] and "+print('altro')" in d["righe"], d)
    ps.riporta(r, "src/app.py", inizio)
    chk("annulla la sessione: file com'era", (LAVORO / "src/app.py").read_text(encoding="utf-8") == "print('ciao')\nprint('fine')\n")
    ps.riporta(r, "sito/stile.css", inizio)
    chk("annulla un file creato in sessione: tolto", not (LAVORO / "sito/stile.css").exists())
    chk("file tornati com'erano non sono piu' modifiche", set(f["percorso"] for f in ps.modifiche(r, inizio)) == {"sito/index.html"})

    # ---------------------------------------------------------------- codice di collegamento
    users.registra("gianluca.neroni", "g@prova.it", "segreta123", confermata=True)
    users.registra("carla", "carla@prova.it", "segreta123", confermata=True)
    # Ogni account nuovo ha 7 giorni di Plus: per provare «senza piano», quella di carla e' gia' finita.
    from datetime import datetime as _dt, timedelta as _td, timezone as _tz
    main.preferenze.aggiorna_interni("carla", lambda d: d.__setitem__("_prova", {
        "piano": "plus", "iniziata": (_dt.now(_tz.utc) - _td(days=8)).isoformat(), "fino": (_dt.now(_tz.utc) - _td(days=1)).isoformat()}))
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
            fine = time.time() + 5  # «accolto» arriva un istante prima che il server lo metta tra gli accesi
            while not ((elenco := c.get("/api/code/pc").json()["pc"]) and elenco[0]["acceso"]) and time.time() < fine:
                time.sleep(0.02)
            chk("PC acceso nell'elenco", elenco and elenco[0]["id"] == pc_id and elenco[0]["acceso"], elenco)

            def chiamata(dove, metodo, url, corpo):
                dove["r"] = getattr(c, metodo)(url, json=corpo)

            altri = []  # quello che il server manda al PC oltre alle richieste (es. il codice tutto suo)

            def fai_il_pc():
                """Il PC finto: riceve una richiesta, la esegue davvero e risponde."""
                while True:
                    dati = json.loads(ws.receive_text())
                    if dati.get("tipo") == "richiesta":
                        break
                    altri.append(dati)
                esito = ps.esegui(dati["azione"], dati["argomenti"])
                ws.send_text(json.dumps({"tipo": "esito", "id": dati["id"], "esito": esito}))
                return dati

            fuori = {}
            t = threading.Thread(target=chiamata, args=(fuori, "post", "/api/code/cartelle", {"pc": pc_id, "percorso": str(LAVORO)}))
            t.start(); richiesta = fai_il_pc(); t.join(10)
            chk("cartelle chieste al PC", richiesta["azione"] == "cartelle" and fuori["r"].status_code == 200
                and any(x["nome"] == "src" for x in fuori["r"].json()["cartelle"]), fuori.get("r") and fuori["r"].text)
            # Collegato con un codice «di tutti» (chiesto senza dire per quale PC): riceve subito quello tutto suo.
            suo = next((m.get("codice") for m in altri if m.get("tipo") == "codice"), "")
            chk("il PC riceve il codice tutto suo", collegamento_pc.riconosci(suo, pc_id) == ("gianluca.neroni", "suo")
                and collegamento_pc.utente_da_codice(suo, uuid.uuid4().hex) is None, altri)

            t = threading.Thread(target=chiamata, args=(fuori, "post", "/api/code/sessioni", {"pc": pc_id, "cartella": str(LAVORO), "testo": "Sistema il login"}))
            t.start(); fai_il_pc(); t.join(10)
            sessione = fuori["r"].json()
            chk("sessione creata col nome della cartella", fuori["r"].status_code == 200 and sessione["tipo"] == "codice"
                and sessione["name"] == LAVORO.name, sessione)
            t = threading.Thread(target=chiamata, args=(fuori, "post", "/api/code/sessioni", {"pc": pc_id, "cartella": str(LAVORO), "testo": "Altro"}))
            t.start(); fai_il_pc(); t.join(10)
            chk("stessa cartella: stesso progetto", fuori["r"].json().get("id") == sessione["id"], fuori["r"].text)

            # Anteprima: indirizzo firmato, la pagina arriva dal PC isolata (niente cookie di Jack).
            t = threading.Thread(target=chiamata, args=(fuori, "post", "/api/code/anteprima", {"progetto": sessione["id"]}))
            t.start(); fai_il_pc(); t.join(10)
            ant = fuori["r"].json()
            chk("anteprima: pagine trovate sul PC", ant.get("acceso") and "sito/index.html" in ant.get("pagine", []), ant)
            esterno = TestClient(main.app)  # senza accesso: vale solo l'indirizzo firmato
            fuori["r"] = None
            def prendi():  # (stesso client: il PC finto vive nel suo ciclo di eventi)
                fuori["r"] = c.get(ant["base"] + "sito/")
            t = threading.Thread(target=prendi)
            t.start(); fai_il_pc(); t.join(10)
            ris = fuori["r"]
            chk("anteprima: la pagina dal PC", ris.status_code == 200 and ris.text == "<h1>Ciao</h1>\n"
                and ris.headers["content-type"].startswith("text/html")
                and "sandbox" in ris.headers.get("content-security-policy", "") and "allow-same-origin" not in ris.headers["content-security-policy"], ris.headers)
            falso = ant["base"].replace("/code/anteprima/", "/code/anteprima/x")
            chk("anteprima: indirizzo alterato rifiutato", esterno.get(falso + "sito/").status_code == 403)
            scaduto = collegamento_pc.firma_anteprima("gianluca.neroni", sessione["id"], int(_t.time()) - 10)
            chk("anteprima: indirizzo scaduto rifiutato", esterno.get(f"/code/anteprima/{scaduto}/sito/").status_code == 403)

            def prendi_mod():
                fuori["r"] = c.post("/api/code/modifiche", json={"progetto": sessione["id"], "da": inizio})
            t = threading.Thread(target=prendi_mod)
            t.start(); fai_il_pc(); t.join(10)
            chk("modifiche dall'API", fuori["r"].status_code == 200 and [f["percorso"] for f in fuori["r"].json()["file"]] == ["sito/index.html"], fuori["r"].text)
            chk("modifiche: azione non valida", c.post("/api/code/modifiche", json={"progetto": sessione["id"], "azione": "comando"}).status_code == 400)
            chk("modifiche: sessione di un altro rifiutata", c.post("/api/code/modifiche", json={"progetto": "nessuno"}).status_code == 404)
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

        pagina = c.get("/code")
        chk("Jack Code e' un'app a parte su /code", pagina.status_code == 200 and '<body class="app-code">' in pagina.text
            and "<title>Jack Code</title>" in pagina.text)
        chk("la chat resta la chat", '<body class="app-code">' not in c.get("/chat").text)
        carla = TestClient(main.app)
        carla.post("/login", data={"username": "carla", "password": "segreta123"})
        chk("senza piano /code torna alla chat", carla.get("/code", follow_redirects=False).headers.get("location") == "/chat")
        chk("senza piano: niente Jack Code sui PC", carla.get("/api/code/pc").status_code == 402
            and carla.post("/api/code/pc/codice").status_code == 402)
        chk("«Questo PC» non esiste sul server pubblico", all(x["id"] != "questo-pc" for x in c.get("/api/code/pc").json()["pc"]))
        chk("collegare a Jack online solo dall'app sul PC", c.post("/api/code/online", json={"codice": codice_api}).status_code == 400)

    # ---------------------------------------------------------------- Questo PC e permesso dei comandi
    os.environ["JACK_PERSONALE"] = "1"
    try:
        primo = collegamento_pc.elenco("gianluca.neroni")[0]
        chk("«Questo PC» nell'app sul PC", primo["questo"] and primo["id"] == collegamento_pc.questo_id() and primo["nome"] == "Questo PC", primo)
        luogo = {"pc": "questo-pc", "pc_nome": "Questo PC", "cartella": str(LAVORO.resolve())}
        stato = {"luogo_pc": luogo, "username": "gianluca.neroni", "conv_id": "chat-1"}
        eventi = []
        ai_router._EVENTI.set(lambda t, d: eventi.append((t, d)))

        # Un comando «normale» (echo da solo conta come lettura e non chiede mai il permesso).
        guscio = "cmd /c" if os.name == "nt" else "sh -c"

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
            out["negato"] = await ai_router._esegui_pc(stato, "esegui_comando", {"comando": f'{guscio} "echo segreto"', "perche": "prova"})

            async def rispondi_sempre():
                while not collegamento_pc._CONSENSI:
                    await asyncio.sleep(0.01)
                collegamento_pc.rispondi_consenso("gianluca.neroni", next(iter(collegamento_pc._CONSENSI)), "sempre")
            asyncio.create_task(rispondi_sempre())
            out["sempre"] = await ai_router._esegui_pc(stato, "esegui_comando", {"comando": f'{guscio} "echo uno"', "perche": "prova"})
            out["poi"] = await ai_router._esegui_pc(stato, "esegui_comando", {"comando": f'{guscio} "echo due"', "perche": "prova"})
            out["crea"] = await ai_router._esegui_pc(stato, "esegui_comando", {"comando": f'{guscio} "echo tre > da-un-comando.txt"', "perche": "prova"})
            return out

        out = asyncio.run(prova_strumenti())
        chk("strumento scrivi sul PC", out["scrivi"].startswith("Creato nota.txt"), out["scrivi"])
        chk("strumento leggi sul PC", "1| ciao" in out["leggi"], out["leggi"])
        chk("un altro account non risponde al permesso", out["altro_utente"] is False)
        chk("comando negato: non eseguito", "NON ha dato il permesso" in out["negato"], out["negato"])
        chk("comando con permesso «sempre»", "uno" in out["sempre"] and "due" in out["poi"], out)
        consensi = [json.loads(d) for t, d in eventi if t == "consenso"]
        chk("in chat arriva la richiesta di permesso col comando", len(consensi) == 2 and consensi[0]["comando"] == f'{guscio} "echo segreto"'
            and consensi[0]["pc"] == "Questo PC", consensi)
        chk("in chat si sa quale file e' cambiato, e se e' nuovo", [json.loads(d) for t, d in eventi if t == "file-pc"] == [{"azione": "scrivi_file", "percorso": "nota.txt", "nuovo": True}], eventi)
        chk("e quali ne ha cambiati un comando", [json.loads(d) for t, d in eventi if t == "comando-pc"] == [{"cambiati": [["da-un-comando.txt", "nato"]]}], eventi)
        prompt = asyncio.run(ai_router._prompt_pc("gianluca.neroni", luogo))
        chk("istruzioni per Jack con cartella e file", "JACK CODE SUL PC" in prompt and "nota.txt" in prompt and str(LAVORO.resolve()) in prompt)
    finally:
        os.environ["JACK_PERSONALE"] = ""
finally:
    shutil.rmtree(PROVA, ignore_errors=True)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
