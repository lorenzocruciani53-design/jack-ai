"""Jack Code, seconda parte: messaggi di Code che non finiscono tra le chat, l'editor, lo schermo
del PC dal telefono, Jack che usa mouse e tastiera (col permesso), il collegamento da solo del PC
(un'app alla volta, «non ricollegare» dopo Scollega) e le icone dell'app che si aggiornano.
Niente mouse o tastiera veri: le azioni sullo schermo passano da un PC finto."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", RESEND_API_KEY="", OPENROUTER_API_KEY="", JACK_PERSONALE="1", PIANI_ASSEGNATI="", AMMINISTRATORI="", JACK_SENZA_CORNICE="1")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import asyncio
import base64
import json
import shutil
import socket
import uuid

PROVA = RADICE / "tests" / f"_prova_schermo_{uuid.uuid4().hex[:6]}"
LAVORO = PROVA / "progetto"
os.environ["JACK_PC_DATI"] = str(PROVA / "dati_pc")
LAVORO.mkdir(parents=True)
(LAVORO / "app.py").write_bytes(b"print('ciao')\n")
(LAVORO / "sito").mkdir()
(LAVORO / "sito" / "index.html").write_text("<h1>Ciao</h1>\n", encoding="utf-8")
(LAVORO / ".env").write_text("CHIAVE=segreta\n", encoding="utf-8")

from dal_pc import cliente  # il Jack personale risponde solo al suo computer
from app import agente_pc, ai_router, collegamento_pc, lavoro_pc, main, pc_schermo, pc_strumenti as ps, users

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


def _errore(f):
    try:
        f()
    except Exception:  # noqa: BLE001
        return True
    return False

try:
    users.registra("gianluca.neroni", "g@prova.it", "segreta123", confermata=True)
    with cliente(main.app) as c:
        chk("login sviluppatore", c.post("/login", data={"username": "gianluca.neroni", "password": "segreta123"}).status_code == 200)

        # ------------------------------------------------------------ un messaggio di Code non diventa una chat normale
        r = c.post("/api/chat", data={"message": "scrivimi un file python", "app": "code"})
        chk("Code senza sessione: rifiutato, niente chat nuova", r.status_code == 409 and "Scegli dove lavorare" in r.json()["error"], r.text)
        chk("nessuna chat creata", c.get("/api/conversations").json().get("conversations") in ([], None), c.get("/api/conversations").text[:200])

        s = c.post("/api/code/sessioni", json={"pc": "questo-pc", "cartella": str(LAVORO)}).json()
        chk("sessione su Questo PC (con l'identita' vera del computer)",
            s.get("tipo") == "codice" and s.get("luogo", {}).get("pc") == collegamento_pc.questo_id() and s.get("code") == "cartella", s)
        pid = s["id"]
        chk("sessione segnata come Code (anche senza colonna «tipo»)", pid in main.preferenze.interni("gianluca.neroni").get("_code_progetti", []))
        chk("riconosciuta come Code", main._e_codice("gianluca.neroni", {"id": pid, "tipo": "chat"}))
        chk("una chat normale no", not main._e_codice("gianluca.neroni", {"id": "altro", "tipo": "chat"}))
        main._segna_codice("gianluca.neroni", "progetto-senza-tipo")
        progetti = c.get("/api/conversations").json()["projects"]
        chk("nell'elenco come sessione di Code", next(p for p in progetti if p["id"] == pid).get("tipo") == "codice")

        # ------------------------------------------------------------ editor
        voci = c.post("/api/code/editor", json={"progetto": pid, "azione": "voci"}).json().get("voci", [])
        nomi = {v["nome"]: v for v in voci}
        chk("editor: file e cartelle", {"app.py", "sito", ".env"} <= set(nomi) and nomi["sito"]["cartella"], voci)
        chk("editor: le cartelle prima dei file", voci and voci[0]["cartella"], voci)
        chk("editor: .env segnato come riservato", nomi[".env"]["segreto"], nomi.get(".env"))
        dentro = c.post("/api/code/editor", json={"progetto": pid, "azione": "voci", "percorso": "sito"}).json().get("voci", [])
        chk("editor: dentro una cartella", [v["percorso"] for v in dentro] == ["sito/index.html"], dentro)
        aperto = c.post("/api/code/editor", json={"progetto": pid, "azione": "apri", "percorso": "app.py"}).json()
        chk("editor: apre un file", base64.b64decode(aperto["b64"]).decode() == "print('ciao')\n", aperto)
        salvato = c.post("/api/code/editor", json={"progetto": pid, "azione": "salva", "percorso": "app.py", "contenuto": "print('fine')\n"})
        chk("editor: salva", salvato.status_code == 200 and (LAVORO / "app.py").read_text(encoding="utf-8") == "print('fine')\n", salvato.text)
        uscita = c.post("/api/code/editor", json={"progetto": pid, "azione": "comando", "comando": f'"{sys.executable}" app.py'}).json()
        chk("editor: Esegui nel terminale", "fine" in str(uscita.get("testo")), uscita)
        chk("editor: azione sconosciuta rifiutata", c.post("/api/code/editor", json={"progetto": pid, "azione": "elimina"}).status_code == 400)
        chk("editor: comando vuoto rifiutato", c.post("/api/code/editor", json={"progetto": pid, "azione": "comando", "comando": " "}).status_code == 400)
        chk("editor: sessione di un altro rifiutata", c.post("/api/code/editor", json={"progetto": "nessuna", "azione": "voci"}).status_code == 404)

        # ------------------------------------------------------------ la pagina che ha davanti nel Browser accanto alla chat
        viste, vera_chat = [], ai_router.chat_completion

        async def finta_chat(*_a, **_k):
            viste.append(lavoro_pc.GUARDATA.get())
            return {"reply": "ok"}
        ai_router.chat_completion = finta_chat
        davanti = json.dumps({"titolo": "Accedi", "indirizzo": "posta-verdolini.it/accesso"})
        for x in ({"project_id": pid, "guardata": davanti}, {"project_id": pid, "guardata": davanti, "stream": "1"}, {"project_id": pid}, {"guardata": davanti}):
            c.post("/api/chat", data={"message": "riassumi questa pagina", **({"app": "code"} if "project_id" in x else {}), **x})
        ai_router.chat_completion = vera_chat
        chk("la pagina davanti arriva all'AI, solo nella sessione di quel PC", viste == ["«Accedi», posta-verdolini.it/accesso"] * 2 + ["", ""], viste)

        # ------------------------------------------------------------ schermo dal telefono
        chk("schermo: PC sconosciuto rifiutato", c.post("/api/code/schermo", json={"pc": "nessuno"}).status_code == 404)
        r = c.post("/api/code/schermo/comando", json={"pc": "questo-pc", "tipo": "clic", "x": 0.5, "y": 0.5})
        chk("lo schermo dal telefono e' solo da guardare: niente clic da fuori", r.status_code in (404, 405), r.status_code)
        if pc_schermo.disponibile():
            f = c.post("/api/code/schermo", json={"pc": "questo-pc", "largo": 320}).json()
            chk("schermo: un fotogramma", f.get("img") and f.get("h") and f.get("larghezza", 0) > 0, {k: str(v)[:40] for k, v in f.items()})
            g = c.post("/api/code/schermo", json={"pc": "questo-pc", "largo": 320, "h": f["h"]}).json()
            chk("schermo: risponde anche il secondo", "h" in g, g.keys())
        else:
            print("--   schermo non disponibile qui: salto il fotogramma")
        # «Ferma» premuto sul PC: Jack non tocca piu' niente, ma guardare lo schermo si puo' sempre.
        from app import cornice
        cornice.ferma()
        r = c.post("/api/code/schermo", json={"pc": "questo-pc", "largo": 320})
        chk("dopo «Ferma» lo schermo si guarda lo stesso", r.status_code == 200 or "schermo" in r.text.lower(), r.status_code)
        cornice.nuova_richiesta()
        chk("dopo una richiesta nuova si riparte", not cornice.fermato())

        # ------------------------------------------------------------ icone dell'app: indirizzi nuovi quando cambiano
        icone = c.get("/manifest.webmanifest").json().get("icons", [])
        chk("manifest: ogni icona con la sua versione", icone and all("?v=" in i["src"] for i in icone), icone[:2])

    # ---------------------------------------------------------------- Jack usa mouse e tastiera (PC finto)
    luogo = {"pc": "pc-finto", "pc_nome": "PC2", "cartella": str(LAVORO)}
    chiamate = []
    risposte = {}

    async def chiedi_finto(utente, pc, azione, args, attesa=60):
        chiamate.append((azione, args))
        return risposte.get(azione, {"ok": True, "testo": f"fatto {azione}"})
    vero_chiedi = collegamento_pc.chiedi
    collegamento_pc.chiedi = chiedi_finto
    eventi = []
    ai_router._EVENTI.set(lambda t, d: eventi.append((t, d)))
    try:
        async def rispondi(scelta):
            while not collegamento_pc._CONSENSI:
                await asyncio.sleep(0.01)
            collegamento_pc.rispondi_consenso("gianluca.neroni", next(iter(collegamento_pc._CONSENSI)), scelta)

        async def prova():
            out = {}
            stato = {"luogo_pc": luogo, "username": "gianluca.neroni", "conv_id": "chat-s", "user_message": "apri il blocco note"}
            asyncio.create_task(rispondi("no"))
            out["negato"] = await ai_router._esegui_schermo(stato, "pc_clicca", {"x": 10, "y": 20})
            out["dopo_no"] = list(chiamate)
            asyncio.create_task(rispondi("si"))
            out["clic"] = await ai_router._esegui_schermo(stato, "pc_clicca", {"x": 10, "y": 20, "spiegazione": "apro il menu"})
            out["scrivi"] = await ai_router._esegui_schermo(stato, "pc_scrivi_testo", {"testo": "ciao", "password": "x"})
            asyncio.create_task(rispondi("no"))
            out["exe"] = await ai_router._esegui_schermo(stato, "pc_apri", {"cosa": r"C:\giochi\gioco.exe"})
            out["sito"] = await ai_router._esegui_schermo(stato, "pc_apri", {"cosa": "https://example.com/a/b"})
            risposte["schermo_clicca"] = {"ok": False, "fermato": True, "errore": "FERMATO: l'utente ha premuto Ferma."}
            out["fermato"] = await ai_router._esegui_schermo(stato, "pc_clicca", {"x": 1, "y": 1})
            out["poi"] = await ai_router._esegui_schermo(stato, "pc_scrivi_testo", {"testo": "altro"})
            out["fine"] = len(chiamate)
            await ai_router.fine_schermo("gianluca.neroni", fermato=True)
            return out

        out = asyncio.run(prova())
        consensi = [json.loads(d) for t, d in eventi if t == "consenso"]
        chk("schermo: prima chiede il permesso", consensi and consensi[0].get("tipo") == "schermo" and consensi[0]["pc"] == "PC2", consensi)
        chk("permesso negato: non tocca niente", "NON ha dato il permesso" in out["negato"] and out["dopo_no"] == [], out)
        azioni = [a for a, _ in chiamate]
        chk("permesso dato: nuova richiesta e poi il clic", azioni[:2] == ["schermo_nuova", "schermo_clicca"], azioni)
        clic = next(a for n, a in chiamate if n == "schermo_clicca")
        chk("al PC arrivano coordinate e spiegazione", clic.get("x") == 10 and clic.get("spiegazione") == "apro il menu", clic)
        chk("argomenti estranei non passano", "password" not in dict(chiamate)["schermo_scrivi_testo"])
        chk("dato il permesso non lo richiede piu' (il «no» di prima si)", [x.get("tipo") for x in consensi].count("schermo") == 2, consensi)
        chk("un programma .exe chiede il suo permesso", "NON ha dato il permesso" in out["exe"] and len(consensi) == 3
            and "gioco.exe" in consensi[2]["comando"], (out["exe"], consensi))
        chk("un sito si apre senza chiedere", out["sito"].startswith("fatto") and len(consensi) == 3, out["sito"])
        chk("FERMATO arriva a Jack", out["fermato"].startswith("FERMATO"), out["fermato"])
        chk("dopo FERMATO non tocca piu' niente", out["poi"].startswith("FERMATO") and out["fine"] == len([a for a in azioni if a != "schermo_ferma"]), out)
        chk("Stop in chat: sul PC arriva «ferma»", chiamate[-1][0] == "schermo_ferma", chiamate[-1])

        # La descrizione dello schermo: coordinate da 0-1000 a pixel dell'immagine.
        async def modello_finto(messages, model, tools):
            return {"choices": [{"message": {"content": "Blocco note aperto.\n- [500,250] pulsante File\n- [1000,1000] angolo"}}]}
        vero_modello = ai_router._chiama_con_riserve
        ai_router._chiama_con_riserve = modello_finto
        try:
            testo = asyncio.run(ai_router._descrivi_schermo({"immagine": "data:image/jpeg;base64,AA", "larghezza": 1280, "altezza": 720,
                                                             "finestre": ["» Blocco note", "Esplora file"]}))
        finally:
            ai_router._chiama_con_riserve = vero_modello
        chk("descrizione: coordinate in pixel", "[640,180] pulsante File" in testo and "[1280,720]" in testo, testo)
        chk("descrizione: finestre aperte", "» Blocco note" in testo and "1280x720" in testo, testo)
        nomi_tool = {t["function"]["name"] for t in ai_router.TOOLS_SCHERMO}
        chk("strumenti per usare il PC", {"pc_guarda_schermo", "pc_clicca", "pc_scrivi_testo", "pc_premi_tasti", "pc_apri"} <= nomi_tool)
        chk("strumento per aprire l'editor", any(t["function"]["name"] == "mostra_nell_editor" for t in ai_router.TOOLS_PC))
        eventi.clear()
        esito = asyncio.run(ai_router._esegui_pc({"luogo_pc": luogo, "username": "gianluca.neroni"}, "mostra_nell_editor", {"percorso": "app.py"}))
        chk("Jack apre un file nell'editor", ("editor", json.dumps({"percorso": "app.py"})) in eventi and "editor" in esito, (eventi, esito))
    finally:
        collegamento_pc.chiedi = vero_chiedi

    # ---------------------------------------------------------------- PC: azioni nuove e regole dello schermo
    chk("PC: elenco voci", [v["nome"] for v in ps.voci(LAVORO.resolve(), "")][:1] == ["sito"])
    chk("PC: avvia senza comando rifiutato", ps.esegui("avvia", {"cartella": str(LAVORO), "comando": ""}).get("ok") is False)
    chk("PC: stato dello schermo", ps.esegui("schermo_stato", {}).get("ok") is True)
    chk("schermo: azione sconosciuta", ps.esegui("schermo_formatta", {}).get("ok") is False)
    chk("schermo: un .exe e' delicato", pc_schermo.delicato({"cosa": r"C:\x\y.exe"}) and not pc_schermo.delicato({"cosa": "notepad"}))

    # ---------------------------------------------------------------- Jack usa il PC bene (17/12): WhatsApp, programmi
    chk("un sito .com non e' un programma", not pc_schermo.delicato({"cosa": "https://web.whatsapp.com"})
        and not pc_schermo.delicato({"cosa": "web.whatsapp.com"}) and pc_schermo.delicato({"cosa": r"C:\x\gioco.com"}))
    base_chat = ai_router.SYSTEM_PROMPT + ai_router.NOVITA_E_LIMITI
    in_code = ai_router._prompt_per_code(base_chat)
    chk("in Jack Code niente «in questa chat non comandi il computer»", ai_router._LIMITE_DISPOSITIVI in base_chat
        and ai_router._LIMITE_DISPOSITIVI not in in_code and "JACK CODE" in in_code and "non esegui codice e non vedi" not in in_code)
    con_pc = ai_router._prompt_pc_utente([{"id": "x", "nome": "PC1", "acceso": True}], "auto")
    chk("PC: Jack sa che sono i PC e gli account dell'utente", "lecito" in con_pc and "RICONTROLLA" in con_pc
        and "manda_a" in con_pc, con_pc[-600:])
    chk("richieste sul PC riconosciute", ai_router._vuole_il_pc("apri Chrome e scrivi a Babbo ciao sono Jack")
        and ai_router._vuole_il_pc("abbassa la luminosita' del PC1") and not ai_router._vuole_il_pc("ciao, come stai?"))
    chk("manda_a negli strumenti che possono mandare", all("manda_a" in t["function"]["parameters"]["properties"]
        for t in ai_router.TOOLS_SCHERMO if t["function"]["name"] in ("pc_clicca", "pc_clicca_elemento", "pc_scrivi_testo", "pc_premi_tasti")))
    chk("esegui_comando accetta l'input del programma", "ingresso" in next(
        t for t in ai_router.TOOLS_PC if t["function"]["name"] == "esegui_comando")["function"]["parameters"]["properties"])

    finestra = {"titolo": "WhatsApp - Google Chrome"}
    chiamate2 = []
    async def chiedi_pc(utente, pc, azione, args, attesa=60):
        chiamate2.append((azione, args))
        if azione == "schermo_finestra":
            return {"ok": True, **finestra}
        return {"ok": True, "testo": f"fatto {azione}"}
    vero_chiedi3 = collegamento_pc.chiedi
    collegamento_pc.chiedi = chiedi_pc
    eventi3 = []
    ai_router._EVENTI.set(lambda t, d: eventi3.append((t, d)))
    try:
        luogo3 = {"pc": "pc-finto", "pc_nome": "PC2", "cartella": str(LAVORO)}
        def stato3(modo):
            return {"luogo_pc": luogo3, "username": "gianluca.neroni", "conv_id": "chat-wa", "modo": modo,
                    "model": ai_router.MODELLO_GENERICO, "schermo_ok": {"pc-finto"}}

        async def risposta(scelta):
            while not collegamento_pc._CONSENSI:
                await asyncio.sleep(0.01)
            collegamento_pc.rispondi_consenso("gianluca.neroni", next(iter(collegamento_pc._CONSENSI)), scelta)

        async def giro():
            out = {}
            s = stato3("auto")
            out["elementi"] = await ai_router._esegui_schermo(s, "pc_elementi", {})
            out["modello"] = s["model"]
            out["sito"] = await ai_router._esegui_schermo(s, "pc_apri", {"cosa": "web.whatsapp.com"})
            out["scritto"] = await ai_router._esegui_schermo(s, "pc_scrivi_testo", {"testo": "ciao sono Jack"})
            asyncio.create_task(risposta("no"))
            out["negato"] = await ai_router._esegui_schermo(s, "pc_premi_tasti", {"tasti": "Invio"})
            out["dopo_no"] = [a for a, _ in chiamate2]
            asyncio.create_task(risposta("si"))
            out["mandato"] = await ai_router._esegui_schermo(s, "pc_scrivi_testo", {"testo": "ciao sono Jack", "invio": True,
                                                                                   "manda_a": "Babbo su WhatsApp"})
            asyncio.create_task(risposta("sempre"))
            out["pulsante"] = await ai_router._esegui_schermo(s, "pc_clicca_elemento", {"numero": 7, "nome": "pulsante: Invia"})
            asyncio.create_task(risposta("no"))
            out["ancora"] = await ai_router._esegui_schermo(s, "pc_premi_tasti", {"tasti": "invio"})
            finestra["titolo"] = "Senza nome - Blocco note"
            out["blocco"] = await ai_router._esegui_schermo(s, "pc_premi_tasti", {"tasti": "invio"})
            finestra["titolo"] = "WhatsApp - Google Chrome"
            out["ignora"] = await ai_router._esegui_schermo(stato3("ignora"), "pc_premi_tasti", {"tasti": "invio"})
            out["piano"] = await ai_router._esegui_schermo(stato3("piano"), "pc_premi_tasti", {"tasti": "invio"})
            out["finestre"] = await ai_router._esegui_schermo(stato3("piano"), "pc_finestre", {"porta_davanti": "WhatsApp"})
            return out

        out = asyncio.run(giro())
        consensi = [json.loads(d) for t, d in eventi3 if t == "consenso"]
        azioni3 = [a for a, _ in chiamate2]
        chk("appena usa il PC lavora il cervello grande", out["modello"] == ai_router.MODELLO_FORTE, out["modello"])
        chk("web.whatsapp.com si apre senza chiedere (non e' un programma .com)", out["sito"].startswith("fatto schermo_apri")
            and not consensi[:1] or consensi[0]["tipo"] == "messaggio", (out["sito"], consensi[:1]))
        chk("scrivere nella casella non chiede niente", out["scritto"].startswith("fatto"), out["scritto"])
        chk("Invio in WhatsApp: prima chiede, col testo e la finestra", consensi and consensi[0]["tipo"] == "messaggio"
            and consensi[0]["comando"] == "ciao sono Jack" and "WhatsApp" in consensi[0]["app"], consensi[:1])
        chk("detto no: il messaggio non parte", "NON vuole" in out["negato"] and "schermo_premi_tasti" not in out["dopo_no"], out["negato"])
        chk("con manda_a: si vede a chi va", len(consensi) > 1 and consensi[1]["a"] == "Babbo su WhatsApp", consensi[1:2])
        chk("dopo l'invio Jack deve ricontrollare", "MESSAGGIO MANDATO" in out["mandato"] and "controlla" in out["mandato"], out["mandato"])
        clic = [a for n, a in chiamate2 if n == "schermo_clicca_elemento"]
        chk("il pulsante Invia chiede, e il nome arriva pulito", len(consensi) > 2 and clic and clic[0]["nome"] == "Invia", (clic, len(consensi)))
        chk("«Sempre» non vale per i messaggi: ogni messaggio il suo si'", len(consensi) > 3 and "NON vuole" in out["ancora"], out["ancora"])
        chk("Invio nel Blocco note: niente conferma", out["blocco"].startswith("fatto") and len(consensi) == 4, (out["blocco"], len(consensi)))
        avvisi = [json.loads(d) for t, d in eventi3 if t == "avvertenza"]
        chk("Ignora: lo manda, ma in chat resta l'avviso", out["ignora"].startswith("MESSAGGIO MANDATO")
            and out["ignora"].endswith("fatto schermo_premi_tasti") and len(consensi) == 4
            and avvisi and avvisi[-1]["tipo"] == "messaggio", (out["ignora"], avvisi))
        chk("Pianificazione: niente messaggi", out["piano"].startswith("BLOCCATO"), out["piano"])
        chk("finestre gia' aperte: si mettono davanti", out["finestre"] == "fatto schermo_finestre"
            and dict(chiamate2)["schermo_finestre"].get("porta_davanti") == "WhatsApp", out["finestre"])
        chk("mai mandato senza un si'", azioni3.count("schermo_premi_tasti") == 2 and azioni3.count("schermo_scrivi_testo") == 2, azioni3)
    finally:
        collegamento_pc.chiedi = vero_chiedi3
        ai_router._EVENTI.set(None)

    # Il controllo prima dell'invio con un modello finto: mai l'AI vera nelle prove (consuma la quota gratuita).
    vero_chiama = ai_router._chiama_con_riserve
    risposte_finte = []

    async def finto_modello(messaggi, modello, tools=None, **k):
        risposte_finte.append(messaggi[0]["content"])
        return {"choices": [{"message": {"content": risposte[0]}}]}

    ai_router._chiama_con_riserve = finto_modello
    try:
        def controlla(testo_modello, testo="ciao", a="Babbo su WhatsApp"):
            risposte[:] = [testo_modello]
            s = {"messages": [{"role": "user", "content": "scrivi ciao a Babbo"}], "user_message": "scrivi ciao a Babbo"}
            return asyncio.run(ai_router._controlla_invio(s, {"a": a, "testo": testo}, {}))
        risposte = []
        chk("controllo invio: OK -> nessun dubbio", controlla("CHI: Babbo -> giusto\nTESTO: giusto\nOK") == "")
        dubbio = controlla("CHI: Mamma per Babbo -> no\nNO: la chat aperta e' di Mamma, cerca Babbo")
        chk("controllo invio: NO -> il dubbio arriva a Jack, col CHI", "Mamma" in dubbio and "cerca Babbo" in dubbio, dubbio)
        chk("controllo invio: il modello vede richiesta e destinatario", "Babbo su WhatsApp" in risposte_finte[-1]
            and "scrivi ciao a Babbo" in risposte_finte[-1])
        s = {"messages": [], "user_message": "x"}
        risposte[:] = ["NO: sbagliato"]
        primo = asyncio.run(ai_router._controlla_invio(s, {"a": "Babbo", "testo": "ciao"}, {}))
        secondo = asyncio.run(ai_router._controlla_invio(s, {"a": "Babbo", "testo": "ciao"}, {}))
        chk("controllo invio: rifatta la stessa azione, decide Jack", primo and secondo == "", (primo, secondo))

        async def rotto(*a, **k):
            raise RuntimeError("AI giu'")
        ai_router._chiama_con_riserve = rotto
        chk("controllo invio: AI giu' -> non blocca l'invio", controlla("") == "")
    finally:
        ai_router._chiama_con_riserve = vero_chiama

    from app import elementi
    elementi._ultimi[:] = [{"n": "Cerca", "t": "Edit", "x": 1, "y": 1, "p": 0}, {"n": "Babbo", "t": "ListItem", "x": 5, "y": 5, "p": 0},
                           {"n": "Regali per Babbo", "t": "ListItem", "x": 9, "y": 9, "p": 0}]
    vero_interroga = elementi._interroga
    elementi._interroga = lambda: {"finestra": "WhatsApp", "elementi": list(elementi._ultimi)}
    try:
        chk("nome col tipo davanti: capito lo stesso", elementi.elemento(2, "voce di elenco: Babbo")["n"] == "Babbo")
        chk("numero sbagliato ma nome unico: l'elemento giusto", elementi.elemento(266, "Babbo")["n"] == "Babbo")
        chk("nome che non c'e': errore, niente clic a caso", _errore(lambda: elementi.elemento(1, "Mamma")))
    finally:
        elementi._interroga = vero_interroga

    prova_input = LAVORO / "chiede.py"
    prova_input.write_text("n = input('Numero: ')\nprint('doppio', int(n) * 2)\n", encoding="utf-8")
    senza = ps.comando(LAVORO, f'"{sys.executable}" chiede.py', 30)
    con = ps.comando(LAVORO, f'"{sys.executable}" chiede.py', 30, ingresso="21")
    chk("un programma che chiede input si prova con «ingresso»", "EOFError" in senza and "doppio 42" in con, (senza[-200:], con))
    prova_input.unlink()

    # ---------------------------------------------------------------- collegamento da solo: un'app alla volta
    occupato = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    turno_libero = True
    try:
        occupato.bind(("127.0.0.1", agente_pc.PORTA_TURNO))
        occupato.listen(1)
        chk("un'altra app tiene il turno: questa aspetta", agente_pc.prendi_turno() is False)
    except OSError:
        turno_libero = False  # c'e' Jack vero acceso su questo PC: il turno e' suo
        print("--   porta del turno gia' in uso su questo PC (Jack acceso): salto le prove del turno")
    finally:
        occupato.close()
    if turno_libero:
        chk("turno libero: preso", agente_pc.prendi_turno() is True)
        chk("turno gia' mio: resta mio", agente_pc.prendi_turno() is True)
    codice = collegamento_pc.nuovo_codice("gianluca.neroni")
    chk("di chi e' il codice", agente_pc.utente_del_codice(codice) == "gianluca.neroni" and agente_pc.utente_del_codice("x") == "")
    agente_pc.segna_rifiuto(True)
    chk("dopo Scollega non si ricollega da solo", agente_pc.rifiutato())
    agente_pc.segna_rifiuto(False)
    chk("ricollegato a mano: torna normale", not agente_pc.rifiutato())
    agente_pc._stato(stato="collegato", nome="PC3")
    chk("lo stato si legge da un altro processo", agente_pc.leggi_stato().get("nome") == "PC3")

    # ---------------------------------------------------------------- PC e telefono senza codici
    import re
    chiave = collegamento_pc.nuova_chiave("gianluca.neroni")
    chk("chiave del PC: stesso formato del codice", re.fullmatch(r"jackpc\.[A-Za-z0-9_-]+\.[0-9a-f]{64}", chiave), chiave[:12])
    chk("Jack online riconosce la chiave", collegamento_pc.utente_da_codice(chiave) == "gianluca.neroni")
    chk("nel database solo l'impronta, mai la chiave",
        chiave.split(".")[2] not in json.dumps(main.preferenze.interni("gianluca.neroni").get("_pc_chiavi")))
    chk("chiave inventata: rifiutata", collegamento_pc.utente_da_codice(chiave[:-6] + "abcdef") is None)
    chk("chiave di un altro account: rifiutata",
        collegamento_pc.utente_da_codice("jackpc." + base64.urlsafe_b64encode(b"altro").decode().rstrip("=") + "." + chiave.split(".")[2]) is None)
    chk("il vecchio codice copiato vale ancora", collegamento_pc.utente_da_codice(collegamento_pc.nuovo_codice("gianluca.neroni")) == "gianluca.neroni")
    users.imposta_password("gianluca.neroni", "nuova-segreta-456")
    chk("password cambiata: la chiave vecchia non vale piu'", collegamento_pc.utente_da_codice(chiave) is None)

    avviati = []
    from app import rotte_code
    vero_avvia, vero_aspetta, vero_persistente = rotte_code._avvia_online, rotte_code._aspetta_online, main.storage.is_persistente
    async def aspetta_finto(secondi=20):
        agente_pc._stato(stato="collegato", nome="PC1")
    rotte_code._avvia_online = lambda server, codice: avviati.append((server, codice))
    rotte_code._aspetta_online = aspetta_finto
    try:
        agente_pc.togli_config()
        agente_pc.segna_rifiuto(False)
        with cliente(main.app) as c:
            chk("login (password nuova)", c.post("/login", data={"username": "gianluca.neroni", "password": "nuova-segreta-456"}).status_code == 200)
            chk("l'account dice che e' l'app del PC", c.get("/api/whoami").json().get("pc_locale") is True)
            main.storage.is_persistente = lambda: True  # come col database in comune con Jack online
            s = c.post("/api/code/online/auto", json={}).json()
            main.storage.is_persistente = vero_persistente
            chk("la prima volta non si collega di nascosto: lo propone", s.get("proposta") is True and not s.get("configurato") and not avviati, s)
            s = c.post("/api/code/online/auto", json={"manuale": True}).json()
            chk("col si' si collega, senza codici", s.get("configurato") and s.get("stato") == "collegato" and s.get("utente") == "gianluca.neroni", s)
            chk("acceso verso Jack online con una chiave valida",
                len(avviati) == 1 and collegamento_pc.utente_da_codice(avviati[0][1]) == "gianluca.neroni", avviati)
            c.post("/api/code/online/auto", json={})
            chk("gia' collegato: niente chiave nuova", len(avviati) == 2 and avviati[1][1] == avviati[0][1], avviati)
            c.delete("/api/code/online")
            chk("Scollega: config tolta e ricordato", agente_pc.leggi_config() is None and agente_pc.rifiutato())
            s = c.post("/api/code/online/auto", json={}).json()
            chk("dopo Scollega non si ricollega da solo", not s.get("configurato") and s.get("rifiutato") and len(avviati) == 2, s)
            s = c.post("/api/code/online/auto", json={"manuale": True}).json()
            chk("«Collega questo PC» lo ricollega", s.get("configurato") and not s.get("rifiutato") and len(avviati) == 3, s)
        os.environ["JACK_PERSONALE"] = ""
        chk("sul sito non c'e' il collegamento automatico", collegamento_pc.locale() is False)
        os.environ["JACK_PERSONALE"] = "1"
    finally:
        rotte_code._avvia_online, rotte_code._aspetta_online = vero_avvia, vero_aspetta
        os.environ["JACK_PERSONALE"] = "1"
        agente_pc.togli_config()

    # ---------------------------------------------------------------- Jack Code senza cartella
    import re as _re
    documenti = PROVA / "Documenti"
    documenti.mkdir()
    vero_documenti = ps._documenti
    ps._documenti = lambda: documenti
    try:
        mio = collegamento_pc.questo_id()
        chk("questo computer ha un'identita'", len(mio) >= 16)
        main.preferenze.aggiorna_interni("gianluca.neroni", lambda d: d.setdefault("_pc_code", {}).update(
            {mio: {"nome": "PC1", "sistema": "Windows"}, "altro-pc-0123456789": {"nome": "PC2", "sistema": "Windows"}}))
        voci = collegamento_pc.elenco("gianluca.neroni")
        chk("«Questo PC» e PC1 sono una voce sola", [v["nome"] for v in voci] == ["Questo PC", "PC2"] and voci[0]["id"] == mio, voci)
        chk("il proprio id si usa qui, senza Jack online", asyncio.run(collegamento_pc.chiedi("gianluca.neroni", mio, "info")).get("ok"))
        chk("su questo PC si chiama «Questo PC»", collegamento_pc.nome_di("gianluca.neroni", mio) == "Questo PC")
        main.preferenze.aggiorna_interni("gianluca.neroni", lambda d: d.setdefault("_code_luoghi", {}).update(
            {"vecchia": {"pc": "questo-pc", "cartella": str(LAVORO)}}))
        collegamento_pc.migra_questo_pc("gianluca.neroni")
        chk("le vecchie sessioni prendono l'id vero (si aprono dal telefono)", collegamento_pc.luogo("gianluca.neroni", "vecchia")["pc"] == mio)

        chk("spazio: nome pulito", _re.search(r"Jack Code[\\/]Crea un sito pizzeria da Mario$", ps.spazio("Crea un sito: pizzeria/da Mario?")["percorso"]))
        chk("spazio: mai lo stesso", ps.spazio("Crea un sito: pizzeria/da Mario?")["percorso"].endswith("Mario 2"))
        with cliente(main.app) as c:
            c.post("/login", data={"username": "gianluca.neroni", "password": "nuova-segreta-456"})
            s = c.post("/api/code/sessioni", json={"pc": mio, "testo": "Fammi un gioco del tris"}).json()
            chk("senza cartella: si parte subito", s.get("code") == "sessione" and s["luogo"]["tipo"] == "sessione", s)
            spazio_s = _pl.Path(s["luogo"]["cartella"])
            chk("i file stanno nello spazio di Jack", spazio_s.parent == documenti / "Jack Code" and spazio_s.is_dir(), spazio_s)
            v = c.post("/api/code/editor", json={"progetto": s["id"], "azione": "salva", "percorso": "tris.py", "contenuto": "print('x')\n"})
            chk("l'editor scrive nello spazio", v.status_code == 200 and (spazio_s / "tris.py").exists(), v.text[:200])
            voci_ed = c.post("/api/code/editor", json={"progetto": s["id"], "azione": "voci"}).json().get("voci", [])
            chk("l'editor vede solo i file della sessione", [x["nome"] for x in voci_ed] == ["tris.py"], voci_ed)
            pr = c.post("/api/code/sessioni", json={"pc": "questo-pc", "progetto": "Sito della pizzeria"}).json()
            chk("progetto: col suo nome e il suo spazio", pr.get("code") == "progetto" and _pl.Path(pr["luogo"]["cartella"]).name == "Sito della pizzeria", pr)
            b = c.post("/api/code/sessioni", json={"pc": "browser", "testo": "ciao"}).json()
            chk("nessun PC: si lavora nel browser", b.get("code") == "sessione" and not b.get("luogo"), b)
            bp = c.post("/api/code/sessioni", json={"pc": "browser", "progetto": "Appunti"}).json()
            pp = c.post("/api/code/sessioni", json={"pc": "pc-spento-0123456789", "testo": "ciao"}).json()
            chk("PC spento: nel browser, con l'avviso", not pp.get("luogo") and "non" in pp.get("avviso", ""), pp)
            elenco_p = {x["id"]: x for x in c.get("/api/conversations").json()["projects"]}
            chk("nel menu: senza cartella, progetto, cartella",
                (elenco_p[s["id"]].get("code"), elenco_p[pr["id"]].get("code"), elenco_p[b["id"]].get("code"), elenco_p[bp["id"]].get("code"))
                == ("sessione", "progetto", "sessione", "progetto"), [elenco_p[k].get("code") for k in (s["id"], pr["id"], b["id"], bp["id"])])
        testo = asyncio.run(ai_router._prompt_pc("gianluca.neroni", {"pc": mio, "pc_nome": "Questo PC", "cartella": str(spazio_s), "tipo": "sessione"}))
        chk("Jack sa che e' il suo spazio (niente Desktop)", "NON ha scelto una sua cartella" in testo and "Desktop" in testo, testo[-400:])

        # ------------------------------------------------------------ pieno controllo dei PC e modalita' di autorizzazione
        # Nessun comando distruttivo viene mai eseguito qui: i blocchi si provano sulla decisione, e come
        # comando «pericoloso» si usa attrib (che legge e basta).
        from app import permessi_code as pm
        chk("modalita': Auto fa le cose sicure, chiede le sconosciute e le pericolose, blocca le distruttive",
            (pm.decidi("auto", "comando", "sicuro"), pm.decidi("auto", "comando", "normale"), pm.decidi("auto", "comando", "pericoloso"),
             pm.decidi("auto", "comando", "vietato")) == ("esegui", "chiedi", "chiedi", "blocca"))
        chk("modalita': Manuale chiede per file e comandi, non per leggere",
            (pm.decidi("manuale", "file"), pm.decidi("manuale", "comando", "normale"), pm.decidi("manuale", "comando", "lettura"))
            == ("chiedi", "chiedi", "esegui"))
        chk("modalita': Accetta modifiche fa i file, chiede i comandi", (pm.decidi("accetta", "file"), pm.decidi("accetta", "comando")) == ("esegui", "chiedi"))
        chk("modalita': Pianificazione solo legge", (pm.decidi("piano", "file"), pm.decidi("piano", "comando", "lettura")) == ("blocca", "esegui"))
        chk("modalita': Ignora fa tutto tranne distruggere il sistema",
            (pm.decidi("ignora", "comando", "pericoloso"), pm.decidi("ignora", "comando", "vietato")) == ("esegui", "blocca"))
        chk("modalita' sconosciuta = come prima", pm.valido("boh") == "accetta" and pm.valido("AUTO") == "auto")
        chk("comandi riconosciuti", [pm.rischio_comando(x) for x in ("dir", "python app.py", "python -c 1", "attrib app.py", "rd /s /q C:\\")]
            == ["lettura", "sicuro", "normale", "pericoloso", "vietato"])
        chk("schermo e impostazioni passano dal PC (prima rispondevano «Strumento non disponibile»)",
            {"pc_guarda_schermo", "pc_clicca", "pc_impostazioni", "pc_comando"} <= ai_router._NOMI_PC_TUTTI)

        pcs = collegamento_pc.elenco("gianluca.neroni")
        chk("«Questo PC» si chiama anche PC1", pcs[0]["alias"] == "PC1", pcs[0])
        base = {"username": "gianluca.neroni", "conv_id": "chat-pc", "pc_utente": pcs, "luogo_pc": None}
        chk("PC scelto per nome (PC1 = questo)", ai_router._pc_scelto(base, "pc1")["id"] == mio)
        chk("PC spento: si dice", "spento" in ai_router._pc_scelto(base, "PC2"))
        chk("PC che non esiste: si dice quali ci sono", "PC2" in ai_router._pc_scelto(base, "PC9"))
        chk("senza nome: l'unico acceso", ai_router._pc_scelto(base, "")["id"] == mio)
        testo = ai_router._prompt_pc_utente(pcs, "auto")
        chk("Jack sa quali PC ha e che li comanda", "I PC DELL'UTENTE" in testo and "PC1" in testo and "acceso" in testo
            and "pieno controllo" in testo and "MODALITA' AUTO" in testo, testo)
        chk("senza PC Jack lo sa", "nessuno" in ai_router._prompt_pc_utente([], "manuale"))

        eventi = []
        ai_router._EVENTI.set(lambda tipo, d: eventi.append((tipo, d)))
        def prova(stato, nome, argomenti, risposta=None):
            async def via():
                if risposta:
                    async def rispondi():
                        for _ in range(100):
                            await asyncio.sleep(0.02)
                            if collegamento_pc._CONSENSI:
                                collegamento_pc.rispondi_consenso("gianluca.neroni", next(iter(collegamento_pc._CONSENSI)), risposta)
                                return
                    asyncio.create_task(rispondi())
                return await ai_router._esegui_pc(stato, nome, argomenti)
            return asyncio.run(via())
        luogo = {"pc": mio, "pc_nome": "Questo PC", "cartella": str(LAVORO)}
        st = lambda modo: {**base, "luogo_pc": luogo, "modo": modo}
        batteria = prova({**base, "modo": "manuale"}, "pc_impostazioni", {"cosa": "batteria", "pc": "PC1"})
        chk("leggere la batteria non chiede niente", batteria.startswith("Questo PC: ") and "atteria" in batteria, batteria)
        chk("Pianificazione: niente modifiche ai file", prova(st("piano"), "scrivi_file", {"percorso": "x.txt", "contenuto": "x"}).startswith("BLOCCATO")
            and not (LAVORO / "x.txt").exists())
        chk("Pianificazione: niente impostazioni", prova({**base, "modo": "piano"}, "pc_impostazioni", {"cosa": "luminosita", "valore": "-10"}).startswith("BLOCCATO"))
        eventi.clear()
        negato = prova(st("manuale"), "scrivi_file", {"percorso": "y.txt", "contenuto": "y"}, risposta="no")
        consensi = [json.loads(d) for tipo, d in eventi if tipo == "consenso"]
        chk("Manuale: chiede prima di scrivere un file", "NON ha dato il permesso" in negato and consensi and consensi[0]["tipo"] == "file"
            and "y.txt" in consensi[0]["comando"] and not (LAVORO / "y.txt").exists(), (negato, consensi))
        eventi.clear()
        fatto = prova(st("auto"), "esegui_comando", {"comando": "echo automatico"})
        chk("Auto: un comando normale va senza chiedere", "automatico" in fatto and not any(tipo == "consenso" for tipo, _ in eventi), fatto)
        eventi.clear()
        bloccato = asyncio.run(ai_router._autorizza(st("ignora"), "comando", "vietato", {"pc": "PC1", "cartella": "", "comando": "(distruttivo)"}))
        chk("anche Ignora: un comando distruttivo resta bloccato, con avviso in chat", bloccato.startswith("BLOCCATO")
            and any(tipo == "avvertenza" and '"bloccato"' in d for tipo, d in eventi), bloccato)
        eventi.clear()
        via = prova(st("ignora"), "esegui_comando", {"comando": "attrib app.py"})
        chk("Ignora: un comando pericoloso va senza chiedere, ma con l'avviso", "app.py" in via
            and any(tipo == "avvertenza" and '"pericoloso"' in d for tipo, d in eventi) and not any(tipo == "consenso" for tipo, _ in eventi), via)
        eventi.clear()
        chiesto = prova(st("auto"), "esegui_comando", {"comando": "attrib app.py"}, risposta="no")
        consensi = [json.loads(d) for tipo, d in eventi if tipo == "consenso"]
        chk("Auto: un comando pericoloso chiede", "NON ha dato" in chiesto and consensi and consensi[0]["rischio"] == "pericoloso", consensi)
        comando_pc = prova({**base, "modo": "auto"}, "pc_comando", {"comando": "echo dalla-casa", "pc": "questo pc"})
        chk("comando sul PC fuori dalla cartella", "dalla-casa" in comando_pc, comando_pc)
        chk("progetto online in Pianificazione: niente modifiche", asyncio.run(ai_router._esegui_codice(
            {"username": "gianluca.neroni", "progetto_codice": "nessuno", "modo": "piano"}, "scrivi_file_progetto",
            {"percorso": "a.py", "contenuto": "x"})).startswith("BLOCCATO"))
        ai_router._EVENTI.set(None)
    finally:
        ps._documenti = vero_documenti

    # ---------------------------------------------------------------- dal telefono: niente editor
    eventi_tel = []
    vero_evento, vero_chiedi2 = ai_router._evento, collegamento_pc.chiedi
    ai_router._evento = lambda tipo, dato: eventi_tel.append(tipo)
    try:
        esito = asyncio.run(ai_router._esegui_pc({"luogo_pc": {"pc": "questo-pc", "cartella": str(LAVORO), "telefono": True},
                                                  "username": "gianluca.neroni"}, "mostra_nell_editor", {"percorso": "app.py"}))
        chk("dal telefono l'editor non si apre", "editor" not in eventi_tel and "computer" in esito, (eventi_tel, esito))
        async def chiedi_finto(utente, pc, azione, dati, attesa=0):
            return {"ok": True, "testo": "app.py", "sistema": "Windows 11"}
        collegamento_pc.chiedi = chiedi_finto
        testo = asyncio.run(ai_router._prompt_pc("gianluca.neroni", {"pc": "questo-pc", "pc_nome": "PC1", "cartella": str(LAVORO), "telefono": True}))
        chk("Jack sa che sei al telefono", "TELEFONO" in testo, testo[-300:])
        testo = asyncio.run(ai_router._prompt_pc("gianluca.neroni", {"pc": "questo-pc", "pc_nome": "PC1", "cartella": str(LAVORO)}))
        chk("al computer niente avviso del telefono", "TELEFONO" not in testo)
    finally:
        ai_router._evento, collegamento_pc.chiedi = vero_evento, vero_chiedi2
finally:
    shutil.rmtree(PROVA, ignore_errors=True)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
