"""Un programma di Jack Code finisce a Jack chiuso: la notifica arriva DAVVERO (Chrome senza finestra e servizio di Google), e riaprendo la chat Jack riparte
(26/12/2026). Jack e PC di prova, chiave usa e getta. Solo sulle macchine di GitHub: niente dati di nessuno."""
import asyncio, os, pathlib, secrets, subprocess, sys, tempfile, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
if not os.environ.get("GITHUB_ACTIONS"):
    sys.exit("Solo sulle macchine di GitHub.")
for k in ("SUPABASE_URL", "SUPABASE_KEY", "OPENROUTER_API_KEY", "GROQ_API_KEY", "GOOGLE_API_KEY", "ANTHROPIC_API_KEY", "BREVO_API_KEY", "RENDER_EXTERNAL_URL", "JACK_PERSONALE", "DATI_LOCALI"):
    os.environ[k] = ""
os.environ.update(DATI_LOCALI_DIR=tempfile.mkdtemp(), JACK_PC_DATI=tempfile.mkdtemp(), SECRET_KEY="t", JACK_SENZA_CORNICE="1", VAPID_PRIVATE_KEY_PEM=secrets.token_urlsafe(32), PIANI_ASSEGNATI="pia:plus")
import uvicorn
from app import collegamento_pc, config, main, pc_browser, push, storage, users, veglia
assert not config.SUPABASE_URL
esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f" -> {str(extra)[:500]}"), flush=True)
    print(f"::{'notice' if c else 'error'}::{nome} {'' if c else str(extra)[:500]}".replace("\n", " "), flush=True)


users.registra("pia", "pia@esempio.it", "password-123", confermata=True)
scheda = {"n": 1, "comando": "npm test", "accesa": True, "codice": None, "fermata": False, "secondi": 1}


async def chiedi(u, pc, azione, a=None, attesa=0):
    return {"ok": True, "attivita": [scheda], **scheda}
collegamento_pc.chiedi, collegamento_pc.collegato = chiedi, lambda *a: True
veglia.PASSO = 0.5
mandate = []
vero = push.manda
push.manda = lambda *a, **k: mandate.append((a, vero(*a, **k))) or mandate[-1][1]
server = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=8123, log_level="warning"))
threading.Thread(target=server.run, daemon=True).start()
while not server.started:
    time.sleep(0.1)
giro = asyncio.new_event_loop()
threading.Thread(target=giro.run_forever, daemon=True).start()
profilo = pathlib.Path(tempfile.mkdtemp())
chrome = subprocess.Popen([pc_browser.trova_browser(), "--headless=new", f"--user-data-dir={profilo}", "--remote-debugging-port=0", "--no-first-run", "--no-sandbox", "about:blank"],
                          stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    fine = time.time() + 30
    while not (w := pc_browser._indirizzo_attivo(profilo)) and time.time() < fine:
        time.sleep(0.1)
    os.environ["JACK_BROWSER_WS"] = w
    casa = "http://127.0.0.1:8123"
    pc_browser.esegui("apri", {"mano": 1, "url": casa + "/login"})
    m = pc_browser._MANI[next(iter(pc_browser._MANI))]

    def js(codice, attesa=60):   # nella pagina vera: il mondo a parte di Jack non ha il service worker
        r = pc_browser._cdp("Runtime.evaluate", {"expression": codice, "awaitPromise": True, "returnByValue": True, "userGesture": True}, m["sessione"], attesa)
        return (r.get("result") or {}).get("value")
    pc_browser._cdp("Browser.grantPermissions", {"permissions": ["notifications"], "origin": casa})
    ver(js("fetch('/login',{method:'POST',body:new URLSearchParams({username:'pia',password:'password-123'})}).then(r=>r.status)") == 200, "entrata")
    pubblica = push.chiave_pubblica()
    r = js("""(async () => { const reg = await navigator.serviceWorker.register('/sw.js'); await navigator.serviceWorker.ready;
      const c = atob('%s'.replace(/-/g,'+').replace(/_/g,'/')); const s = await reg.pushManager.subscribe({userVisibleOnly:true, applicationServerKey: Uint8Array.from(c, x => x.charCodeAt(0))});
      return (await fetch('/api/push/sottoscrivi',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(s.toJSON())})).status })().catch(e => String(e))""" % pubblica, 90)
    ver(r == 200, "iscritta al servizio di Google", r)
    for nome in ("pushMessaging", "notifications"):
        pc_browser._cdp("BackgroundService.setRecording", {"shouldRecord": True, "service": nome}, m["sessione"])
    progetto = storage.crea_progetto("pia", "Negozio", "", "codice")["id"]
    chat = storage.crea_conversazione("pia", progetto)["id"]
    storage.salva_messaggio(chat, "user", "Lancia le prove del negozio")
    storage.salva_messaggio(chat, "assistant", "Le ho accese, riprendo quando finiscono.")
    pc_browser._cdp("Page.navigate", {"url": "about:blank"}, m["sessione"])   # Jack chiuso
    time.sleep(1)
    asyncio.run_coroutine_threadsafe(veglia.segui("pia", chat, "p1", {"cartella": "C:/x", "chat": chat}, dict(scheda)), giro).result(10)
    scheda.update(accesa=False, codice=1)
    fine = time.time() + 30
    while not mandate and time.time() < fine:
        time.sleep(0.2)
    ver(mandate and mandate[0][1], "Google l'ha presa in consegna", mandate)
    url = mandate[0][0][3] if mandate else ""
    time.sleep(8)
    ver(url == f"/code?c={chat}", "porta a quella chat", url)
    # Che cosa ha mostrato il browser: riaprendo Jack si legge dal suo service worker.
    pc_browser.esegui("apri", {"mano": 1, "url": casa + url})
    viste = js("navigator.serviceWorker.ready.then(r => r.getNotifications()).then(l => l.map(n => n.body))")
    ver(any("finito con un errore" in x for x in viste or []), "mostrata a Jack chiuso", viste)
    fine = time.time() + 25
    while not (scritti := [x for x in storage.messaggi(chat) if "🔔" in str(x)] if hasattr(storage, "messaggi") else []) and time.time() < fine and "Il programma 1" not in str(js("document.body.innerText")):
        time.sleep(0.5)
    ver(scritti or "Il programma 1" in str(js("document.body.innerText")), "riaperta la chat, Jack riparte", js("document.body.innerText"))
finally:
    chrome.kill()
sys.exit(not all(esiti))
