"""Il giro intero di Jack Code (26/12/2026): chi risponde e' recitato, ma programma in sottofondo, file e browser sono veri.
- cambia una pagina e dice «fatto»: l'app la apre, la guarda su computer e telefono, e Jack la sistema prima di rispondere;
- un programma lo sveglia: le scritte e i file dell'errore li ha davanti dalla prima domanda all'AI."""
import asyncio, json, os, pathlib, shutil, subprocess, sys, tempfile, time
import casa_finta  # noqa: F401 - vuota le chiavi e sposta la casa
from casa_finta import ver, CASA
os.environ["PIANI_ASSEGNATI"] = "pia:plus"
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
from app import ai_router, attivita, collegamento_pc, config, diretta, pc_browser, pc_strumenti, push, storage, users, veglia
assert not config.SUPABASE_URL
eseguibile = "" if os.environ.get("JACK_SENZA_BROWSER") else pc_browser.trova_browser()   # sul PC di chi lavora non si apre niente, nemmeno nascosto
if not eseguibile:
    print("SALTATO: su questo computer non c'e' un browser")
    sys.exit(0)
push.manda = lambda *a, **k: 0
diretta.risveglio = lambda *a: None
casa = CASA / "sito"
casa.mkdir()
(casa / "server.py").write_text("""import http.server, functools, sys
s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), http.server.SimpleHTTPRequestHandler)
print(f'Running on http://127.0.0.1:{s.server_port}/', flush=True)
s.serve_forever()
""")
(casa / "conti.py").write_text("def sconto(prezzo, percento):\n    return prezzo - percento\n")
(casa / "prove.py").write_text("import time\nfrom conti import sconto\ntime.sleep(0.5)\nassert sconto(200, 10) == 180, 'deve fare 180'\n")
VIEW = '<!doctype html><meta name="viewport" content="width=device-width, initial-scale=1"><link rel="icon" href="data:,">'
azioni = []


async def chiedi(u, pc, azione, a=None, attesa=0):
    azioni.append((azione, a or {}))
    return await asyncio.to_thread(pc_strumenti.esegui, azione, a or {})


async def si(*a, **k):
    return True
collegamento_pc.chiedi, collegamento_pc.collegato, collegamento_pc.sa_attivita, collegamento_pc.chiedi_consenso = chiedi, lambda *a: True, lambda *a: True, si
collegamento_pc.elenco = lambda *a, **k: [{"id": "p1", "nome": "PC", "acceso": True, "questo": False, "pausa": False, "in_linea": True, "da_ricollegare": False, "torna": False, "sistema": "Windows 11",
                                           "visto": time.time(), "versione": pc_strumenti.VERSIONE, "accendibile": False, "accesso": False}]
users.registra("pia", "pia@esempio.it", "password-123", confermata=True)
copione, viste = [], []


async def recita(messages, model=None, tools=None, **k):
    viste.append(json.loads(json.dumps(messages, default=str)))
    battuta = copione.pop(0) if copione else "Fatto."
    if isinstance(battuta, str):
        return {"choices": [{"message": {"role": "assistant", "content": battuta}}]}
    return {"choices": [{"message": {"role": "assistant", "content": "", "tool_calls": [
        {"id": f"c{len(viste)}", "type": "function", "function": {"name": battuta[0], "arguments": json.dumps(battuta[1])}}]}}]}


async def niente(*a, **k):
    return ""
ai_router._chiama_con_riserve, ai_router._secondo_sguardo = recita, niente
eventi = []


async def turno(testo, battute, modo="auto"):
    copione[:], viste[:], azioni[:], eventi[:] = battute, [], [], []
    ai_router._EVENTI.set(lambda t, d="": eventi.append((t, d)))
    chat = storage.crea_conversazione("pia", None)["id"]
    e = await asyncio.wait_for(ai_router.chat_completion([], testo, username="pia", conv_id_corrente=chat, progetto_codice="p", modo_code=modo,
                               luogo_pc={"pc": "p1", "pc_nome": "PC", "cartella": str(casa), "tipo": "cartella"}), 90)
    return e, chat


async def prove():
    py = f'"{sys.executable}"'
    accendi = ("esegui_comando", {"comando": f"{py} server.py", "sottofondo": True, "perche": "provo il sito"})
    rotta = ("scrivi_file", {"percorso": "index.html", "contenuto": VIEW + '<h1>Listino</h1><div class="largo" style="width:1000px">prezzi</div>'})
    giusta = ("modifica_file", {"percorso": "index.html", "vecchio": "width:1000px", "nuovo": "max-width:1000px"})
    e, _ = await turno("Fammi la pagina del listino e provala.", [accendi, rotta, "Ho creato la pagina del listino.", giusta, "La pagina del listino e' pronta, anche sul telefono."])
    detto = json.dumps(viste[3] if len(viste) > 3 else [], ensure_ascii=False)
    ver("esce di lato" in detto and "div.largo" in detto, "ha detto «fatto» con la pagina storta: l'app l'ha guardata e gliel'ha detto", detto[-900:])
    ver("max-width" in (casa / "index.html").read_text(), "e Jack l'ha sistemata")
    ver("anche sul telefono" in e["reply"], "l'utente legge la risposta di dopo", e["reply"])
    ver(sum(a.get("controlla") is True for _, a in azioni) == 2, "riguardata dopo la correzione, e basta", [n for n, _ in azioni])
    ver(len(viste) == 5, "nessuna domanda in piu' all'AI quando va tutto bene", len(viste))
    ver(any("Guardo la pagina su computer e telefono" in str(d) for _, d in eventi), "chi aspetta legge che cosa sta facendo")

    for modo, che in (("piano", "nel piano"), ("chiedi", "quando vuole decidere lui")):
        await turno("Cambia il titolo.", [accendi, ("modifica_file", {"percorso": "index.html", "vecchio": "Listino", "nuovo": "Prezzi"}), "Fatto."], modo)
        ver(not any(n.startswith("browser_") for n, _ in azioni), f"{che} il browser non si apre da solo", [n for n, _ in azioni])
        (casa / "index.html").write_text((casa / "index.html").read_text().replace("Prezzi", "Listino"))
    await turno("Aggiungi una funzione.", [("scrivi_file", {"percorso": "altro.py", "contenuto": "x = 1\n"}), "Fatto."])
    ver(not any(n.startswith("browser_") for n, _ in azioni), "non ha toccato pagine: non guarda niente")

    await turno("In index.html cambia Listino con Prezzi.", [("modifica_file", {"percorso": "index.html", "vecchio": "Listino", "nuovo": "Prezzi"}), "Fatto."], "chiedi")
    ver("Listino" in json.dumps(viste[0][-1]) and len(viste) == 2, "il file nominato dall'utente e' gia' letto alla prima domanda all'AI", (len(viste), viste[0][-1]))

    await turno("In index.html cambia Prezzi con Listino.", [("leggi_file", {"percorso": "index.html"}), ("modifica_file", {"percorso": "index.html", "vecchio": "Prezzi", "nuovo": "Listino"}), ("leggi_file", {"percorso": "index.html"}), "Fatto."], "chiedi")
    ver("gia' qui sopra" in viste[1][-1]["content"], "se lo richiede uguale non glielo si ridà", viste[1][-1])
    ver("Listino" in viste[3][-1]["content"], "ma dopo una modifica sì", viste[3][-1])

    x = attivita.avvia(casa, f"{py} prove.py", "pia-chat")
    vero, attivita._quale = attivita._quale, lambda a, chat: x
    while x.accesa:
        await asyncio.sleep(0.1)
    await turno(veglia._messaggio([{"n": x.n, "nome": "python", "codice": 1}]), [("modifica_file", {"percorso": "conti.py", "vecchio": "prezzo - percento", "nuovo": "prezzo - prezzo * percento / 100"}), "Corretto."])
    attivita._quale = vero
    prima = json.dumps(viste[0], ensure_ascii=False)
    ver("deve fare 180" in prima and "return prezzo - percento" in prima, "svegliato: scritte e file dell'errore gia' alla prima domanda all'AI", prima[-900:])
    ver("percento / 100" in (casa / "conti.py").read_text(), "e corregge subito, senza andare a leggere")

profilo = pathlib.Path(tempfile.mkdtemp(prefix="jack_guarda_"))
chrome = subprocess.Popen([eseguibile, "--headless=new", "--force-prefers-no-reduced-motion", f"--user-data-dir={profilo}", "--remote-debugging-port=0", "--no-first-run", "--no-sandbox", "about:blank"],
                          stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    fine = time.time() + 20
    while not (indirizzo := pc_browser._indirizzo_attivo(profilo)) and time.time() < fine:
        time.sleep(0.1)
    os.environ["JACK_BROWSER_WS"] = indirizzo
    asyncio.run(prove())
finally:
    attivita.ferma_tutte()
    chrome.kill()
    chrome.wait()
    shutil.rmtree(profilo, ignore_errors=True)
print("TUTTO OK" if all(casa_finta.esiti) else "CI SONO ERRORI")
sys.exit(not all(casa_finta.esiti))
