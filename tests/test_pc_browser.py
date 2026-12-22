"""Il browser di Jack (21/12), con un browser finto che registra i comandi (niente Chrome, niente mouse vero):
- apri: una finestra per mano, la pagina, l'elenco numerato nello stesso formato degli elementi dello schermo;
- clicca: controlla numero e nome e clicca DENTRO la pagina (Input.dispatchMouseEvent), mai col cursore vero;
- scrivi: clicca il campo, sostituisce, preme Invio; mai nelle password;
- piu' mani: finestre affiancate e una freccia col suo colore e il suo nome per ognuna;
- «Ferma» ferma; una verifica «non sono un robot» la fa l'utente; azioni sconosciute e mani chiuse: errori chiari;
- due chat insieme (22/12): ognuna le sue mani, chi finisce chiude solo le sue finestre, il browser si spegne quando e'
  rimasto senza finestre, chiunque le abbia chiuse; una finestra nuova non copre il lavoro in corso di un'altra chat."""
import asyncio, itertools, json, os, pathlib, sys, tempfile, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(JACK_PC_DATI=tempfile.mkdtemp())
os.environ.pop("JACK_SENZA_CORNICE", None)
import websockets
from app import cornice, mano, pc_browser, pc_strumenti, turno_schermo

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


# --- il browser finto
comandi = []
aperte = {}   # le pagine aperte nel browser finto: bersaglio -> chi l'ha aperta
collegati = set()
numeri = itertools.count(1)
pagina = {"verifica": False, "password": False}
ELEMENTI = [{"t": "campo di testo", "n": "Cerca voli", "v": "", "p": False, "c": False, "x": 300, "y": 120, "vista": True},
            {"t": "pulsante", "n": "Cerca", "v": "", "p": False, "c": False, "x": 520, "y": 120, "vista": True},
            {"t": "link", "n": "Offerte", "v": "", "p": False, "c": False, "x": 100, "y": 1500, "vista": False}]


def risposta(m):
    metodo, p = m["method"], m.get("params") or {}
    if metodo == "Target.createTarget":
        nuovo = f"T{next(numeri)}"
        aperte[nuovo] = ""
        return {"targetId": nuovo}
    if metodo == "Target.getTargets":
        return {"targetInfos": [{"targetId": "SW1", "type": "service_worker"}] + [
            {"targetId": t, "type": "page", **({"openerId": di} if di else {})} for t, di in aperte.items()]}
    if metodo == "Target.attachToTarget":
        return {"sessionId": "S" + p["targetId"][1:]}
    if metodo == "Browser.getWindowForTarget":
        return {"windowId": int(p["targetId"][1:]), "bounds": {}}
    if metodo == "Runtime.evaluate":
        e = p["expression"]
        if "jack:elementi" in e:
            return {"result": {"value": {"titolo": "Voli economici", "url": "https://voli.example/", "caricando": False,
                                         "verifica": pagina["verifica"], "elementi": ELEMENTI}}}
        if "jack:centro" in e:
            return {"result": {"value": {"x": 300, "y": 120, "p": False}}}
        if "jack:finestra" in e:
            return {"result": {"value": {"sx": 100, "sy": 50, "ow": 816, "oh": 700, "iw": 800, "ih": 600, "dpr": 1.25}}}
        if "jack:schermo" in e:
            return {"result": {"value": {"l": 0, "t": 0, "w": 1536, "h": 824}}}
        if "jack:password" in e:
            return {"result": {"value": pagina["password"]}}
        if "jack:pronta" in e:
            return {"result": {"value": "complete"}}
        if "jack:leggi" in e:
            return {"result": {"value": {"titolo": "Voli economici", "url": "https://voli.example/", "testo": "Roma-Londra 39 €"}}}
        if "jack:misure" in e:
            return {"result": {"value": {"w": 800, "h": 600}}}
        return {"result": {"value": None}}
    return {}


async def servizio(ws):
    async for testo in ws:
        m = json.loads(testo)
        comandi.append((m["method"], m.get("params") or {}, m.get("sessionId", "")))
        collegati.add(ws)
        await ws.send(json.dumps({"id": m["id"], "result": risposta(m)}))
        if m["method"] == "Target.closeTarget":
            await chiusa(m["params"]["targetId"])


async def chiusa(bersaglio):
    """Una pagina si chiude, da Jack o dall'utente: il browser lo dice."""
    if aperte.pop(bersaglio, None) is not None:
        for ws in list(collegati):
            try:
                await ws.send(json.dumps({"method": "Target.targetDestroyed", "params": {"targetId": bersaglio}}))
            except Exception:
                collegati.discard(ws)


porta = {}


def server():
    async def main():
        porta["loop"] = asyncio.get_running_loop()
        async with websockets.serve(servizio, "127.0.0.1", 0) as s:
            porta["n"] = s.sockets[0].getsockname()[1]
            await asyncio.Future()
    asyncio.run(main())

threading.Thread(target=server, daemon=True).start()
while "n" not in porta:
    time.sleep(0.05)
os.environ["JACK_BROWSER_WS"] = f"ws://127.0.0.1:{porta['n']}/devtools/browser/finto"
mano.WINDOWS = False  # nessuna pausa per l'utente nelle prove
cornice.azione = lambda *a, **k: None  # nessuna cornice vera sullo schermo durante le prove
cursore_toccato = []
sys.modules.setdefault("pyautogui", type(sys)("pyautogui")).moveTo = lambda *a, **k: cursore_toccato.append(a)

# --- apri
e = pc_browser.esegui("browser_apri", {"mano": 1, "url": "voli.example"})
ver(e.get("ok") and "1. campo di testo: Cerca voli" in e["testo"] and "2. pulsante: Cerca" in e["testo"],
    "apri: elenco numerato come quello dello schermo", e)
nav = [c for c in comandi if c[0] == "Page.navigate"]
ver(nav and nav[-1][1]["url"] == "https://voli.example" and nav[-1][2] == "S1", "va all'indirizzo, nella finestra della mano 1")
ver([c for c in comandi if c[0] == "Target.createTarget"][0][1].get("newWindow"), "ogni mano ha una finestra sua")
e = pc_browser.esegui("browser_apri", {"mano": 1, "url": "voli economici Roma Londra"})
ver("duckduckgo.com/?q=voli+economici" in [c for c in comandi if c[0] == "Page.navigate"][-1][1]["url"],
    "parole invece di un indirizzo: una ricerca")
ver(sum(1 for c in comandi if c[0] == "Target.createTarget") == 1, "la stessa mano riusa la sua finestra")

# --- clicca: dentro la pagina, mai col cursore vero
prima = len(comandi)
e = pc_browser.esegui("browser_clicca", {"mano": 1, "numero": 2, "nome": "Cerca"})
mouse = [c for c in comandi[prima:] if c[0] == "Input.dispatchMouseEvent"]
ver(e.get("ok") and [c[1]["type"] for c in mouse] == ["mouseMoved", "mousePressed", "mouseReleased"]
    and mouse[1][1]["x"] == 300, "il clic arriva alla pagina", mouse)
ver(not cursore_toccato, "il cursore vero non si muove")
e = pc_browser.esegui("browser_clicca", {"mano": 1, "numero": 2, "nome": "Offerte"})
ver(not e.get("ok") and "è «Cerca», non «Offerte»" in e["errore"], "numero e nome che non tornano: niente clic", e)

# --- scrivi
prima = len(comandi)
e = pc_browser.esegui("browser_scrivi", {"mano": 1, "numero": 1, "nome": "Cerca voli", "testo": "Londra",
                                          "sostituisci": True, "invio": True})
dopo = comandi[prima:]
ver(e.get("ok") and any(c[0] == "Input.insertText" and c[1]["text"] == "Londra" for c in dopo)
    and any("jack:seleziona" in c[1].get("expression", "") for c in dopo)
    and any(c[0] == "Input.dispatchKeyEvent" and c[1].get("key") == "Enter" for c in dopo), "scrive, sostituisce, Invio")
pagina["password"] = True
prima = len(comandi)
e = pc_browser.esegui("browser_scrivi", {"mano": 1, "testo": "segreta"})
ver(not e.get("ok") and "password" in e["errore"] and not any(c[0] == "Input.insertText" for c in comandi[prima:]),
    "nelle password non scrive mai")
pagina["password"] = False

# --- leggi, cerca, tasti, scorri
ver("39 €" in pc_browser.esegui("browser_leggi", {"mano": 1})["testo"], "legge il testo della pagina")
e = pc_browser.esegui("browser_elementi", {"mano": 1, "cerca": "offerte"})
ver("1. link: Offerte" in e["testo"], "cerca tra gli elementi", e)
ver(pc_browser.esegui("browser_tasti", {"mano": 1, "tasti": "esc"}).get("ok"), "tasti")
ver(not pc_browser.esegui("browser_tasti", {"mano": 1, "tasti": "ctrl+alt+canc"}).get("ok"), "tasto strano: errore chiaro")
ver(pc_browser.esegui("browser_scorri", {"mano": 1, "direzione": "giu"}).get("ok")
    and any(c[0] == "Input.dispatchMouseEvent" and c[1]["type"] == "mouseWheel" for c in comandi), "scorre")

# --- verifica «non sono un robot»
pagina["verifica"] = True
ver("TOCCA ALL'UTENTE" in pc_browser.esegui("browser_elementi", {"mano": 1})["testo"], "la verifica la fa l'utente")
pagina["verifica"] = False

# --- piu' mani: finestre affiancate, una freccia colorata ciascuna
for n in (2, 3, 4):
    pc_browser.esegui("browser_apri", {"mano": n, "url": f"sito{n}.example", "etichetta": f"Sito {n}"})
posti = [c[1]["bounds"] for c in comandi if c[0] == "Browser.setWindowBounds" and "left" in c[1]["bounds"]]
ultimi = {(b["left"], b["top"]) for b in posti[-4:]}
ver(len(ultimi) == 4 and all(b["width"] == 768 and b["height"] == 412 for b in posti[-4:]),
    "quattro finestre affiancate (2 x 2)", posti[-4:])
frecce = cornice._leggi_frecce()
ver(len(frecce) == 4 and len({f[2] for f in frecce}) == 4 and frecce[1][3] == "Sito 2",
    "una freccia per mano, col suo colore e il suo nome", frecce)
# mano 1 ha scorso per ultima: la freccia e' al centro della pagina (400, 300), portato sullo schermo
ver(frecce[0][:2] == (int((100 + 8 + 400) * 1.25), int((50 + 92 + 300) * 1.25)), "la freccia sta sulla pagina, sullo schermo",
    frecce[0])

# --- in parallelo: quattro mani insieme non si intralciano
esiti = []
fili = [threading.Thread(target=lambda n=n: esiti.append(pc_browser.esegui("browser_leggi", {"mano": n})))
        for n in (1, 2, 3, 4)]
[f.start() for f in fili]
[f.join() for f in fili]
ver(len(esiti) == 4 and all(x.get("ok") for x in esiti), "quattro mani lavorano insieme", esiti)

# --- mano chiusa, Ferma, azione sconosciuta
e = pc_browser.esegui("browser_leggi", {"mano": 9})
ver(not e.get("ok") and "non è aperta" in e["errore"], "mano mai aperta: errore chiaro")
cornice.ferma()
e = pc_browser.esegui("browser_clicca", {"mano": 1, "numero": 1, "nome": "Cerca voli"})
ver(not e.get("ok") and e.get("fermato"), "«Ferma» ferma le mani")
cornice.nuova_richiesta()
ver("sconosciuta" in pc_browser.esegui("browser_vola", {"mano": 1}).get("errore", ""), "azione sconosciuta")
pc_browser.esegui("browser_chiudi", {"mano": 4})
ver(any(c[0] == "Target.closeTarget" and c[1]["targetId"] == "T4" for c in comandi), "chiude la finestra di una mano")
pc_browser.esegui("browser_fine", {})
ver(any(c[0] == "Browser.close" for c in comandi) and not pc_browser._MANI and not cornice._leggi_frecce(),
    "a fine lavoro il browser si chiude e le frecce spariscono")

# --- due chat insieme: ognuna le sue mani
def chat(quale, azione, **a):
    return pc_strumenti.esegui("browser_" + azione, {"chat": quale, "titolo": {"a": "Voli per Londra", "b": "Hotel"}[quale], **a})


def quanti(metodo):
    return sum(1 for c in comandi if c[0] == metodo)


def aspetta(che, secondi=4):
    fine = time.time() + secondi
    while not che() and time.time() < fine:
        time.sleep(0.05)
    return che()


comandi.clear()
aperte.clear()
numeri = itertools.count(1)
ra, rb = chat("a", "apri", mano=1, url="voli.example"), chat("b", "apri", mano=1, url="hotel.example")
ver(ra["ok"] and rb["ok"] and quanti("Target.createTarget") == 2 and [c[2] for c in comandi if c[0] == "Page.navigate"] == ["S1", "S2"],
    "la «mano 1» di due chat sono due finestre", (ra, rb))
nuove = [c[1] for c in comandi if c[0] == "Target.createTarget"]
ver(all(p.get("background") and p.get("newWindow") for p in nuove), "si aprono senza prendere la tastiera a chi scrive", nuove)
ver(len({f[2] for f in cornice._leggi_frecce()}) == 2, "due frecce di due colori", cornice._leggi_frecce())
ver(chat("a", "stato")["mani"] == ["m1"] and "mano 1" in rb["testo"], "ognuna vede solo le sue")
comandi.clear()
chat("b", "clicca", mano=1, numero=2, nome="Cerca")
ver({c[2] for c in comandi if c[0] == "Input.dispatchMouseEvent"} == {"S2"}, "il clic di una non finisce nella pagina dell'altra")
ver("non è aperta" in chat("b", "leggi", mano=2).get("errore", ""), "una mano che ha aperto l'altra non e' sua")
aperte["T9"] = "T2"  # la pagina dell'hotel ha aperto da sola un'altra finestra
comandi.clear()
chat("b", "fine")
ver({c[1]["targetId"] for c in comandi if c[0] == "Target.closeTarget"} == {"T2", "T9"} and not quanti("Browser.close"),
    "chi finisce chiude le sue finestre (e quelle aperte dalle sue pagine), non quelle dell'altra", [c for c in comandi if "arget" in c[0]])
ver(chat("a", "leggi", mano=1)["ok"], "l'altra continua a lavorare")
asyncio.run_coroutine_threadsafe(chiusa("T1"), porta["loop"])  # l'utente chiude a mano l'ultima finestra
ver(aspetta(lambda: quanti("Browser.close") == 1), "senza piu' finestre il browser si spegne da solo")
ver("non è aperta" in chat("a", "leggi", mano=1).get("errore", ""), "e la chat lo sa", chat("a", "leggi", mano=1))
comandi.clear()
ver(chat("a", "apri", mano=1, url="voli.example")["ok"] and quanti("Target.createTarget") == 1, "poi si riapre")

# --- le due mani aperte nello stesso istante dalla stessa chat sono una finestra sola
comandi.clear()
fili = [threading.Thread(target=lambda: chat("a", "apri", mano=2, url="uno.example")) for _ in range(3)]
[f.start() for f in fili]
[f.join() for f in fili]
ver(quanti("Target.createTarget") == 1, "tre richieste insieme per la stessa mano: una finestra", quanti("Target.createTarget"))

# --- mentre un'altra chat muove il mouse non si apre una finestra che la copre
lucchetto = turno_schermo.Lucchetto()
lucchetto.prendi()
turno_schermo._scrivi({**turno_schermo._vuoto(), "chat": "z", "nome": "la chat «Gatto»", "cosa": "Disegno", "adesso": True, "fino": time.time() + 60})
prima = turno_schermo.leggi()["n"]
comandi.clear()
t = time.time()
r = chat("b", "apri", mano=1, url="hotel.example", entro=0.4)
ver(not r["ok"] and "«Gatto»" in r["errore"] and not quanti("Target.createTarget") and time.time() - t < 2, "aspetta, e poi dice chi c'e'", r)
ver(chat("a", "leggi", mano=1, entro=0.4)["ok"], "le mani gia' aperte intanto lavorano")
lucchetto.lascia()
ver(chat("b", "apri", mano=1, url="hotel.example")["ok"] and turno_schermo.leggi()["n"] == prima + 1
    and turno_schermo.leggi()["chat"] == "z", "finito il gesto si apre, e chi stava lavorando sa che e' comparsa una finestra")

# --- non piu' di venti finestre in tutto
pc_browser.MASSIMO_MANI, prima = 3, len(aperte)
r = chat("b", "apri", mano=5, url="x.example")
ver(prima == 3 and not r["ok"] and "pc_browser_chiudi" in r["errore"], "troppe finestre: lo dice, non chiude quelle degli altri", (prima, r))
pc_browser.MASSIMO_MANI = 20
chat("a", "fine")
chat("b", "fine")
ver(quanti("Browser.close") == 1 and not aperte and not cornice._leggi_frecce(), "finite tutte e due, il browser si spegne")

# --- il PC e il server sanno del browser
ver(int(pc_strumenti.VERSIONE) >= 8, "versione del PC 8 o piu' (col browser)")
yml = (pathlib.Path(__file__).resolve().parents[1] / ".github" / "workflows" / "build-windows.yml").read_text(encoding="utf-8")
ver("app.pc_browser" in yml, "il browser di Jack e' dentro Jack.exe")

# --- il server: niente clic che paga, conferma prima di mandare, versione vecchia
os.environ.setdefault("SECRET_KEY", "t")
from app import ai_router, collegamento_pc
chieste, consensi = [], []
async def chiedi_finto(utente, pc_id, azione, a, attesa=0):
    chieste.append((azione, a))
    return {"ok": True, "testo": "elenco"}
risposta_consenso = {"si": False}
async def consenso_finto(utente, chiave, manda, dettagli):
    consensi.append(dettagli)
    return risposta_consenso["si"]
collegamento_pc.chiedi, collegamento_pc.chiedi_consenso = chiedi_finto, consenso_finto
ai_router._evento = lambda *a, **k: None
stato = {"username": "prova", "conv_id": "c1"}
pc = {"id": "pc1", "nome": "PC di casa", "versione": "8"}
def srv(nome, argomenti, pc=pc):
    return asyncio.run(ai_router._esegui_browser(stato, pc, nome, argomenti, "chiedi"))
r = srv("pc_browser_clicca", {"mano": 2, "numero": 5, "nome": "pulsante: Procedi al pagamento"})
ver(r.startswith("NON CLICCATO") and not chieste, "il pulsante che paga non si clicca mai", r)
r = srv("pc_browser_clicca", {"numero": 3, "nome": "Acquista ora"})
ver(r.startswith("NON CLICCATO") and not chieste, "neanche «Acquista ora»")
srv("pc_browser_scrivi", {"mano": 1, "numero": 4, "nome": "area di testo: Messaggio", "testo": "Ciao Marco"})
ver(chieste[-1][0] == "browser_scrivi" and chieste[-1][1]["nome"] == "Messaggio" and not consensi,
    "scrivere soltanto non chiede conferma (e toglie «area di testo:»)", chieste[-1])
r = srv("pc_browser_clicca", {"mano": 1, "numero": 6, "nome": "Invia", "manda_a": "Marco"})
ver(consensi and consensi[-1]["comando"] == "Ciao Marco" and consensi[-1]["a"] == "Marco" and "NON vuole" in r
    and chieste[-1][0] != "browser_clicca", "prima di mandare chiede, con il testo scritto; se dice no non manda", r)
risposta_consenso["si"] = True
r = srv("pc_browser_clicca", {"mano": 1, "numero": 6, "nome": "Invia", "manda_a": "Marco"})
ver(r.startswith("MANDATO") and chieste[-1][0] == "browser_clicca", "se dice sì manda e Jack controlla", r)
n_prima = len(chieste)
r = srv("pc_browser_apri", {"url": "example.com"}, pc={"id": "pc1", "nome": "PC vecchio", "versione": "7"})
ver("versione vecchia" in r and len(chieste) == n_prima, "PC con la versione di prima: lo dice, senza provarci")
ver(all(n in ai_router._SCHERMO_LEGGE for n in ("pc_browser_elementi", "pc_browser_leggi"))
    and ai_router._AZIONI_SCHERMO["pc_browser_leggi"] == "browser_leggi", "gli strumenti del server portano al PC")

# --- le chiamate di fila al browser con mani diverse partono insieme; gli invii no
def chiamata(i, strumento, **a):
    return {"id": f"c{i}", "function": {"name": strumento, "arguments": json.dumps(a)}}
async def esegui_finta(stato, call):
    await asyncio.sleep(0.4 if call["id"] == "c1" else 0.2)  # la prima finisce per ultima
    stato["messages"].append({"role": "tool", "tool_call_id": call["id"], "content": "ok"})
vera = ai_router._esegui_chiamata
ai_router._esegui_chiamata = esegui_finta
coda = [chiamata(2, "pc_browser_apri", url="a.it", mano=2), chiamata(3, "pc_browser_leggi", mano=3),
        chiamata(4, "pc_browser_leggi", mano=3), chiamata(5, "pc_browser_clicca", mano=4, numero=1, nome="Invia")]
st = {"coda": coda, "messages": [], "schermo_ok": {"pc1"}}
gruppo = ai_router._mani_insieme(st, chiamata(1, "pc_browser_apri", url="b.it", mano=1))
ver([c["id"] for c in gruppo] == ["c1", "c2", "c3"] and [c["id"] for c in st["coda"]] == ["c4", "c5"],
    "si raggruppano le mani diverse; la stessa mano due volte aspetta", [c["id"] for c in gruppo])
inizio = time.time()
asyncio.run(ai_router._esegui_mani(st, gruppo))
ver(time.time() - inizio < 0.6 and [m["tool_call_id"] for m in st["messages"]] == ["c1", "c2", "c3"],
    "lavorano insieme e i risultati restano in ordine", round(time.time() - inizio, 2))
ver(ai_router._mano_libera(chiamata(5, "pc_browser_clicca", mano=4, numero=1, nome="pulsante: Invia")) == ""
    and ai_router._mano_libera(chiamata(6, "pc_browser_scrivi", mano=4, testo="x", manda_a="Marco")) == ""
    and ai_router._mano_libera(chiamata(7, "pc_clicca", x=1, y=1)) == "", "invii e mouse vero: uno alla volta")
ai_router._esegui_chiamata = vera

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
