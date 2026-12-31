"""Il browser di Jack (21/12), con un browser finto che registra i comandi (niente Chrome, niente mouse vero):
- apri: una finestra per mano, la pagina, l'elenco numerato nello stesso formato degli elementi dello schermo;
- clicca: controlla numero e nome e clicca DENTRO la pagina (Input.dispatchMouseEvent), mai col cursore vero;
- scrivi: clicca il campo, sostituisce, preme Invio; mai nelle password;
- dopo ogni gesto dice se ha funzionato (23/12): il giudizio vero, su pagine vere, sta in scripts/pc_finti/prova_browser.py;
- piu' mani: finestre affiancate e una freccia col suo colore e il suo nome per ognuna;
- «Ferma» ferma; una verifica «non sono un robot» la fa l'utente; azioni sconosciute e mani chiuse: errori chiari;
- due chat insieme (22/12): ognuna le sue mani, chi finisce chiude solo le sue finestre, il browser si spegne quando e'
  rimasto senza finestre, chiunque le abbia chiuse; una finestra nuova non copre il lavoro in corso di un'altra chat."""
import asyncio, base64, itertools, json, os, pathlib, re, sys, tempfile, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(JACK_PC_DATI=tempfile.mkdtemp())
os.environ.pop("JACK_SENZA_CORNICE", None)
import websockets
from app import cornice, mano, pc_browser, pc_pagina, pc_strumenti, turno_schermo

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
pagina = {"verifica": 0, "password": False, "attivo": None, "cambi": 1, "nomi": {}}
ELEMENTI = [{"i": 0, "t": "campo di testo", "n": "Cerca voli", "v": "", "s": "", "p": False, "c": False, "x": 300, "y": 120, "w": 200, "h": 30, "vista": True},
            {"i": 1, "t": "pulsante", "n": "Cerca", "v": "", "s": "", "p": False, "c": False, "x": 520, "y": 120, "w": 80, "h": 30, "vista": True},
            {"i": 2, "t": "link", "n": "Offerte", "v": "", "s": "", "p": False, "c": False, "x": 100, "y": 1500, "w": 80, "h": 20, "vista": False}]


def nella_pagina(e):
    """Le funzioni di pc_pagina._BASE_JS, come le farebbe una pagina con un campo e un pulsante."""
    che, dentro = re.match(r"/\*jack:(\w+)\*/", e)[1], re.search(r"return J\.\w+\((.*)\); \}\)\(\)$", e, re.S)
    a = json.loads(f"[{dentro[1]}]") if dentro else []
    qui = ELEMENTI[pagina["attivo"]] if pagina["attivo"] is not None else None
    if che == "elementi":
        cerca = a[0].get("cerca", "").lower()
        return {"titolo": "Voli economici", "url": "https://voli.example/", "caricando": False, "verifica": pagina["verifica"], "H": 600, "W": 800,
                "elementi": [{**x, "c": x is qui} for x in ELEMENTI if cerca in x["n"].lower()]}
    if che == "vai":
        x = ELEMENTI[a[0]]
        pagina["attivo"] = a[0] if x["t"] == "campo di testo" else None
        return {"x": x["x"], "y": min(x["y"], 500), "p": False, "t": x["t"], "n": pagina["nomi"].get(a[0], x["n"]), "s": x["s"]}
    if che == "campo":
        return {"c": True, "p": pagina["password"], "t": qui["t"], "n": qui["n"], "v": qui["v"]} if qui else {"c": pagina["password"], "p": pagina["password"]}
    if che == "password":
        return pagina["password"]
    if che == "seleziona" and qui:
        qui["v"] = ""
    if che == "scorso":
        pagina["scorso"] = pagina.get("scorso", 0) + 50
        return {"s": min(pagina["scorso"], 500), "fondo": False, "parte": 60}
    return {"finestra": {"sx": 100, "sy": 50, "ow": 816, "oh": 700, "iw": 800, "ih": 600, "dpr": 1.25}, "misure": {"w": 800, "h": 600},
            "schermo": {"l": 0, "t": 0, "w": 1536, "h": 824}, "quiete": {"cambi": 1, "pronta": True}, "punto": {"l": 900, "d": 900, "n": 3, "t": 300}, "sorveglia": True, "cambi": pagina["cambi"],
            "novita": {"cambi": pagina["cambi"], "righe": [], "lampo": [], "andate": 0, "mosso": 0}, "seleziona": True, "infondo": True,
            "leggi": {"titolo": "Voli economici", "url": "https://voli.example/"}, "testo": "Roma-Londra 39 €", "scritto": "Roma-Londra 39 €", "cookie": "", "pdf": False}.get(che)


non_apre = {}   # {indirizzo: l'errore del browser}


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
        return {"result": {"value": nella_pagina(p["expression"])}}
    if metodo == "Page.navigate" and p["url"] in non_apre:
        return {"errorText": non_apre[p["url"]]}
    if metodo == "Page.createIsolatedWorld":
        return {"executionContextId": 7}
    if metodo == "Input.insertText" and pagina["attivo"] is not None:
        ELEMENTI[pagina["attivo"]]["v"] += p["text"]
    if metodo == "Page.captureScreenshot":
        return {"data": base64.b64encode(b"\xff\xd8foto").decode()}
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

# --- un sito che risponde solo con «www.» davanti, o solo senza (27/12/2026)
for scritto, errore, giusto in (("https://pacchi.example/dove?n=1", "net::ERR_NAME_NOT_RESOLVED", "https://www.pacchi.example/dove?n=1"), ("https://www.leggi.example", "net::ERR_CERT_COMMON_NAME_INVALID", "https://leggi.example")):
    non_apre[scritto] = errore
    e = pc_browser.esegui("browser_apri", {"mano": 1, "url": scritto})
    ver(e.get("ok") and [c[1]["url"] for c in comandi if c[0] == "Page.navigate"][-2:] == [scritto, giusto], f"{scritto} non si apre: si prova {giusto}", e)
non_apre.update({"https://chiuso.example": "net::ERR_NAME_NOT_RESOLVED", "https://www.chiuso.example": "net::ERR_NAME_NOT_RESOLVED", "https://spento.example": "net::ERR_INTERNET_DISCONNECTED"})
e = pc_browser.esegui("browser_apri", {"mano": 1, "url": "https://chiuso.example"})
ver(not e.get("ok") and "www.chiuso" not in e["errore"], "se non c'e' nemmeno cosi', si dice quello che si era cercato", e)
prima = len(comandi)
ver(not pc_browser.esegui("browser_apri", {"mano": 1, "url": "https://spento.example"}).get("ok") and sum(c[0] == "Page.navigate" for c in comandi[prima:]) == 1, "senza internet non si riprova per niente")
ver([pc_browser._con_o_senza_www(u) for u in ("http://127.0.0.1:8000/", "http://localhost:3000", "https://jack.localhost/", "about:blank", "https://1.2.3.4/", "file:///c:/a.b")] == [""] * 6, "gli indirizzi di casa restano come sono")
non_apre.clear()
pc_browser.esegui("browser_apri", {"mano": 1, "url": "voli.example"})

# --- clicca: dentro la pagina, mai col cursore vero
ELEMENTI[0]["v"] = "Roma"   # nella casella c'e' gia' qualcosa: con la casella vuota «Cerca» si prova qui sotto
prima = len(comandi)
e = pc_browser.esegui("browser_clicca", {"mano": 1, "numero": 2, "nome": "Cerca"})
mouse = [c for c in comandi[prima:] if c[0] == "Input.dispatchMouseEvent"]
ver(e.get("ok") and [c[1]["type"] for c in mouse] == ["mouseMoved", "mousePressed", "mouseReleased"]
    and mouse[1][1]["x"] == 520, "il clic arriva alla pagina", (e, mouse))
ver(not cursore_toccato, "il cursore vero non si muove")
prima = len(comandi)
e = pc_browser.esegui("browser_clicca", {"mano": 1, "numero": 2, "nome": "Hotel"})
ver(not e.get("ok") and "è «Cerca», non «Hotel»" in e["errore"] and not any(c[0] == "Input.dispatchMouseEvent" for c in comandi[prima:]),
    "numero e nome che non tornano: niente clic", e)
e = pc_browser.esegui("browser_clicca", {"mano": 1, "numero": 2, "nome": "Offerte"})
ver(e.get("ok") and [c[1]["x"] for c in comandi[prima:] if c[0] == "Input.dispatchMouseEvent"][-1:] == [100],
    "numero sbagliato ma il nome e' uno solo nell'elenco: vale il nome", e)
prima = len(comandi)
pagina["nomi"][1] = "Conferma e paga"
e = pc_browser.esegui("browser_clicca", {"mano": 1, "numero": 2, "nome": "Cerca"})
pagina["nomi"].clear()
ver(not e.get("ok") and not any(c[0] == "Input.dispatchMouseEvent" for c in comandi[prima:]), "il pulsante intanto e' diventato un altro: niente clic", e)
pagina["cambi"] = 0
e = pc_browser.esegui("browser_clicca", {"mano": 1, "numero": 2, "nome": "Cerca"})
ver(e["riscontro"]["a_vuoto"] and "SENZA EFFETTO" in e["testo"], "nella pagina non si muove niente: il clic e' andato a vuoto", e)
pagina["cambi"] = 1

# --- «Cerca» con la casella vuota, in una pagina appena aperta (24/12/2026)
ELEMENTI[0]["v"] = ""
pc_browser.esegui("browser_apri", {"mano": 1, "url": "voli.example"})
prima = len(comandi)
e = pc_browser.esegui("browser_clicca", {"mano": 1, "numero": 2, "nome": "Cerca"})
ver(not e.get("ok") and "la casella «Cerca voli» e' ancora vuota" in e["errore"] and not any(c[0] == "Input.dispatchMouseEvent" for c in comandi[prima:]), "«Cerca» con la casella vuota: lo dice, e non preme", e)
e = pc_browser.esegui("browser_clicca", {"mano": 1, "numero": 2, "nome": "Cerca"})
ver(e.get("ok") and any(c[0] == "Input.dispatchMouseEvent" for c in comandi[prima:]), "ripremuto: allora vuole proprio cosi'", e)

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
ELEMENTI[2]["va"] = "https://voli.example/offerte"
pc_browser.esegui("browser_elementi", {"mano": 1})
prima = len(comandi)
e = pc_browser.esegui("browser_scrivi", {"mano": 1, "numero": 3, "nome": "Offerte", "testo": "Londra"})
ver(not e.get("ok") and "è un link, non un campo" in e["errore"] and "1. «Cerca voli»" in e["errore"] and not any(c[0].startswith("Input.") for c in comandi[prima:]),
    "un testo da scrivere in un link: non si clicca (cambierebbe pagina, e il modulo andrebbe perso) e si dicono i campi", e)
ELEMENTI[2].pop("va")

# --- leggi, cerca, tasti, scorri
ver("39 €" in pc_browser.esegui("browser_leggi", {"mano": 1})["testo"], "legge il testo della pagina")
e = pc_browser.esegui("browser_elementi", {"mano": 1, "cerca": "offerte"})
ver("3. link: Offerte" in e["testo"] and "1. " not in e["testo"], "cerca tra gli elementi: col numero che ha nell'elenco intero", e)
ver(pc_browser.esegui("browser_tasti", {"mano": 1, "tasti": "esc"}).get("ok"), "tasti")
e = pc_browser.esegui("browser_tasti", {"mano": 1, "tasti": "ctrl+boh"})
ver(not e.get("ok") and "non previsto" in e["errore"], "tasto strano: errore chiaro", e)
e = pc_browser.esegui("browser_guarda", {"mano": 1})
ver(e.get("immagine", "").startswith("data:image/jpeg") and (e["larghezza"], e["altezza"]) == (800, 600), "la foto della pagina, con le misure per cliccarci")
ver(pc_browser.esegui("browser_scorri", {"mano": 1, "direzione": "giu"}).get("ok")
    and any(c[0] == "Input.dispatchMouseEvent" and c[1]["type"] == "mouseWheel" for c in comandi), "scorre")

# --- verifica «non sono un robot»
pagina["verifica"] = 2
ver("TOCCA ALL'UTENTE" in pc_browser.esegui("browser_elementi", {"mano": 1})["testo"], "la verifica la fa l'utente")
pagina["verifica"] = 1
e = pc_browser.esegui("browser_elementi", {"mano": 1})["testo"]
ver("TOCCA ALL'UTENTE" not in e and "la spunta l'utente" in e, "una casella in un modulo non ferma il resto", e)
pagina["verifica"] = 0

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

# --- l'utente usa il suo mouse: la mano si ferma solo se sta usando proprio la finestra di Jack
mano.WINDOWS, vere = True, (mano._utente_al_lavoro, mano._finche_non_lascia)
ferme = []
mano._utente_al_lavoro, mano._finche_non_lascia = lambda: True, lambda riposo, ancora: ferme.append(ancora())
mano.aspetta_squadra(lambda: False)
ver(not ferme, "l'utente lavora in un altro programma: le mani vanno avanti")
mano.aspetta_squadra(lambda: True)
ver(ferme == [True], "l'utente sta usando la finestra di Jack: le mani aspettano")
mano.WINDOWS, (mano._utente_al_lavoro, mano._finche_non_lascia) = False, vere

# --- il PC e il server sanno del browser
ver(int(pc_strumenti.VERSIONE) >= 16, "versione del PC 16 o piu' (il browser che si accorge di tutto, e la guardia)")
for app in ("windows", "mac"):
    yml = (pathlib.Path(__file__).resolve().parents[1] / ".github" / "workflows" / f"build-{app}.yml").read_text(encoding="utf-8")
    ver(all(f"--hidden-import app.{m} " in yml and f'"app/{m}.py"' in yml for m in ("pc_browser", "pc_pagina")), f"il browser di Jack e' dentro Jack per {app}")

# --- il server: niente clic che paga, conferma prima di mandare, versione vecchia
os.environ.setdefault("SECRET_KEY", "t")
from app import ai_router, collegamento_pc, guida_chat
ver(pc_pagina.MANDA.pattern == ai_router._PULSANTE_INVIO.pattern, "server e PC riconoscono gli stessi pulsanti che mandano (quelli che pagano: test_gesti_delicati)")
chieste, consensi, dal_pc = [], [], {}
async def chiedi_finto(utente, pc_id, azione, a, attesa=0):
    chieste.append((azione, a))
    return {"ok": True, "testo": "elenco", **dal_pc}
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
srv("pc_browser_scrivi", {"mano": 1, "numero": 4, "nome": "Il testo della pagina", "testo": "Titolo", "in_cima": True})
ver(chieste and chieste[-1][0] == "browser_scrivi" and chieste[-1][1].get("in_cima") is True, "«aggiungi un titolo»: che va in cima arriva fino al browser (25/12/2026)", chieste)
chieste.clear()
srv("pc_browser_scrivi", {"mano": 1, "numero": 4, "nome": "area di testo: Messaggio", "testo": "Ciao Marco"})
ver(chieste[-1][0] == "browser_scrivi" and chieste[-1][1]["nome"] == "Messaggio" and not consensi,
    "scrivere soltanto non chiede conferma (e toglie «area di testo:»)", chieste[-1])
r = srv("pc_browser_clicca", {"mano": 1, "numero": 6, "nome": "Invia", "manda_a": "Marco"})
ver(consensi and consensi[-1]["comando"] == "Ciao Marco" and consensi[-1]["a"] == "Marco" and "NON vuole" in r
    and chieste[-1][0] != "browser_clicca", "prima di mandare chiede, con il testo scritto; se dice no non manda", r)
risposta_consenso["si"] = True
r = srv("pc_browser_clicca", {"mano": 1, "numero": 6, "nome": "Invia", "manda_a": "Marco"})
ver(r.startswith("MANDATO") and [x[1]["confermato"] for x in chieste if x[0] == "browser_clicca"] == [True] and chieste[-1][0] == "browser_leggi", "se dice sì manda, una volta, e Jack rilegge la pagina", r)
srv("pc_browser_clicca", {"mano": 1, "numero": 6, "nome": "Avanti", "confermato": True})
ver("confermato" not in chieste[-1][1], "che l'utente ha confermato lo dice solo il codice, mai l'AI", chieste[-1])
dal_pc.update(testo="Browser di Jack, mano 1: «Lavora con noi» (https://www.negozio.example/lavoro). 1. campo file: Curriculum")
srv("pc_browser_elementi", {"mano": 1})
r, risposta_consenso["si"] = None, False
r = srv("pc_browser_scrivi", {"mano": 1, "numero": 1, "nome": "Curriculum", "testo": "", "file": "C:\\Documenti\\cv.pdf"})
ver("NON vuole" in r and chieste[-1][0] == "browser_elementi" and consensi[-1]["a"] == "negozio.example" and "cv.pdf" in consensi[-1]["comando"],
    "un file del PC a un sito: l'utente vede quale e a chi, e puo' dire no", (r, consensi[-1]))
risposta_consenso["si"], stato["mandato_davvero"] = True, False
r = srv("pc_browser_scrivi", {"mano": 1, "numero": 1, "nome": "Curriculum", "testo": "", "file": "C:\\Documenti\\cv.pdf"})
ver(chieste[-1][1]["file"].endswith("cv.pdf") and chieste[-1][1]["confermato"] and not stato["mandato_davvero"] and "MANDATO" not in r,
    "se dice sì lo carica, e non passa per un messaggio mandato", r)
dal_pc["riscontro"] = {"effetto": "niente", "atteso": None, "a_vuoto": True}
r = srv("pc_browser_clicca", {"mano": 1, "numero": 2, "nome": "Avanti", "mi_aspetto": "Fatto"})
ver(r.startswith("SENZA EFFETTO") and chieste[-1][1]["mi_aspetto"] == "Fatto", "un clic a vuoto non conta come fatto", r)
dal_pc.pop("riscontro")
from app import documenti
dal_pc.update(testo="Mano 1: «Bolletta» (https://luce.example/b.pdf)", pdf=base64.b64encode(documenti._pdf("Bolletta", [{"titolo": "Totale", "testo": "Importo 48,20 euro"}], None)).decode())
r = srv("pc_browser_leggi", {"mano": 1, "cerca": "importo"})
ver("48,20" in r and "«importo»" in r, "un PDF aperto nel browser si legge", r)
dal_pc.pop("pdf")
n_prima = len(chieste)
r = srv("pc_browser_apri", {"url": "example.com"}, pc={"id": "pc1", "nome": "PC vecchio", "versione": "7"})
ver("versione vecchia" in r and len(chieste) == n_prima, "PC con la versione di prima: lo dice, senza provarci")
ver(all(n in ai_router._SCHERMO_LEGGE for n in ("pc_browser_elementi", "pc_browser_leggi"))
    and ai_router._AZIONI_SCHERMO["pc_browser_leggi"] == "browser_leggi", "gli strumenti del server portano al PC")
# Quello che l'AI puo' dire a questi strumenti arriva fino al PC: «come si vede su un telefono» si perdeva per strada, e la pagina larga passava per quella del telefono (27/12/2026).
async def niente_foto(*a, **k): return ""
vera, ai_router._descrivi_schermo = ai_router._descrivi_schermo, niente_foto
stato.update(chiave_copiata={"da": "sito", "lungo": 20}, browser_dove={"3": "sito.example"})
per_il_server, finte, perse = {"spiegazione", "manda_a", "domanda", "pc"}, {"string": "prova", "integer": 3, "boolean": True}, {}
for s in ai_router.TOOLS_BROWSER:
    nome, voci = s["function"]["name"], s["function"]["parameters"]["properties"]
    if nome == guida_chat.NOME:   # la guida «clicca qui»: al PC ci pensa lei, un passo alla volta (test_guida_chat.py)
        continue
    dette = {k: (v.get("enum") or [finte[v["type"]]])[-1] for k, v in voci.items() if k not in per_il_server}
    chieste.clear()
    srv(nome, dette, pc={**pc, "versione": pc_strumenti.VERSIONE})
    arrivate = next((a for azione, a in chieste if azione == ai_router._AZIONI_SCHERMO[nome]), {})
    if manca := [k for k in dette if k not in arrivate]:
        perse[nome] = manca
ver(len(ai_router.TOOLS_BROWSER) > 9 and not perse, "nessuna voce degli strumenti del browser si perde prima del PC", perse)
chieste.clear()
r = srv("pc_browser_apri", {"url": "negozio.example", "misura": "telefono"}, pc={**pc, "versione": "23"})
ver("si aggiorna" in r and not chieste, "un Jack di prima la stringe ma non la riallarga piu': lo dice, e non la stringe", (r, chieste))
srv("pc_browser_apri", {"url": "negozio.example", "misura": "computer"}, pc={**pc, "versione": "23"})
ver(chieste and "misura" not in chieste[0][1], "e una pagina larga la apre come sempre", chieste)
ai_router._descrivi_schermo = vera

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
    and ai_router._mano_libera(chiamata(8, "pc_browser_scrivi", mano=4, testo="", file="C:/cv.pdf")) == ""
    and ai_router._mano_libera(chiamata(7, "pc_clicca", x=1, y=1)) == "", "invii, file e mouse vero: uno alla volta")
ai_router._esegui_chiamata = vera

# --- link uguali, nomi copiati, le altre pagine del sito
L = lambda n, va, **a: {"n": n, "va": va, "h": 20, "t": "link", **a}  # noqa: E731
casa = "https://sport.example/"
due = [L("Corsa", casa + "corsa", sotto=True), L("Corsa", casa + "corsa", vista=True)]
ver(pc_pagina.stessa_meta(due) == [due[1]] and len(pc_pagina.stessa_meta([due[0], L("Corsa", casa + "corsa-donna")])) == 2, "due link uguali per lo stesso posto sono uno, per posti diversi no")
carte = [{"n": "Aggiungi al carrello", "t": "pulsante", "h": 31, "vista": True, "g": g} for g in ("Lago 43 Tempo libero", "Bosco 41 Trekking", "Bosco 41")]
ver(pc_pagina.del_gruppo(carte, "Aggiungi al carrello (di: Lago 43 Tempo libero € 59)") == [carte[0]] and pc_pagina.del_gruppo(carte, "Aggiungi al carrello") == carte
    and pc_pagina.del_gruppo(carte, "Aggiungi al carrello (di: Bosco 41 Trekking)") != [carte[0]], "«(di: …)» dice di quale prodotto", pc_pagina.del_gruppo(carte, "Aggiungi al carrello (di: Bosco 41 Trekking)"))
ver(len(pc_pagina.ordina(carte)[0]) == 3 and len(pc_pagina.ordina(due)[0]) == 1, "tre pulsanti uguali restano tre (contano i link per lo stesso posto, non le misure)", pc_pagina.ordina(carte))
A = lambda n, y, h=36, t="campo di testo": {"n": n, "t": t, "y": y, "h": h, "vista": True}  # noqa: E731
for che, voci in (("due campi accanto, uno un punto più giù", [A("NAME_OF_VARIABLE", 401), A("value", 400), A("Save", 480, t="pulsante")]), ("un'area alta accanto a un campo basso", [A("Nome", 420), A("Valore", 412, 90), A("Aggiungi", 560, t="pulsante")]),
                  ("uno sotto l'altro", [A("Nome", 100), A("Cognome", 140), A("Email", 180)]), ("righe fitte", [A(f"riga {i}", 100 + 18 * i, 16, "link") for i in range(12)])):
    ver([x["n"] for x in pc_pagina.ordina(voci)[0]] == [x["n"] for x in voci], f"in ordine di lettura: {che}", [x["n"] for x in pc_pagina.ordina(voci)[0]])
ver([x["n"] for x in pc_pagina.ordina([A("sotto", 300), A("sopra", 100)])[0]] == ["sopra", "sotto"], "e quello che sta più in alto viene prima, anche se nel codice viene dopo")
# «Create» si spegne e basta, e la chiave nuova compare mezzo secondo dopo (31/12/2026).
premuto, acceso, spento = {"i": 7, "t": "pulsante"}, {"elementi": [{"i": 7, "s": ""}], "url": "u"}, {"elementi": [{"i": 7, "s": "spento"}], "url": "u"}
ver(pc_pagina.lavora({"righe": []}, spento, premuto) == (pc_pagina.SI_E_SPENTO, 3.0) and pc_pagina.lavora({"righe": []}, acceso, premuto) == ("", 0.0) and pc_pagina.lavora({"righe": ["Chiave creata"]}, spento, premuto) == ("", 0.0),
    "un pulsante che si spegne sta lavorando, finché la pagina non dice qualcosa")
vere = {k: getattr(pc_browser, k) for k in ("_leggi_pagina", "_novita", "_assesta", "_deve_rispondere")}
for che, quando_risponde, in_volo, vuole in (("risponde dopo un momento", 3, False, ["Chiave creata"]), ("sta ancora salvando, e ci mette di più", 16, True, ["Chiave creata"]), ("resta spento e basta", 999, False, [])):
    giri = [0]
    pc_browser._leggi_pagina = lambda m, **k: (giri.__setitem__(0, giri[0] + 1), spento if giri[0] < quando_risponde else acceso)[1]
    pc_browser._novita = lambda m, r: {"righe": ["Chiave creata"] if giri[0] >= quando_risponde else [], "lampo": []}
    pc_browser._assesta, pc_browser._deve_rispondere = lambda m, s=0: None, lambda m: in_volo
    t0 = time.time()
    novita, dice = pc_browser._finche_lavora({}, [], {"righe": []}, {"_elemento": premuto})
    ver(novita["righe"] == vuole and dice == "" and time.time() - t0 < 6, f"un pulsante che si spegne: {che}", (novita, dice, time.time() - t0))
for k, v in vere.items():
    setattr(pc_browser, k, v)
nomi = {"Aggiungi al carrello (di: Lago 43": "Aggiungi al carrello", "Corsa → https://sport.example/corsa": "Corsa", "Vento 2 (costa 39,90 €)": "Vento 2", "Mario (rossi)": "Mario (rossi)", "Offerte (di Natale)": "Offerte (di Natale)"}
ver(all(pc_pagina.nome_pulito(k) == v for k, v in nomi.items()), "un nome copiato con le note di Jack torna quello vero", {k: pc_pagina.nome_pulito(k) for k in nomi})
sito = {"url": casa, "elementi": [L("Home", casa), L("Trekking", casa + "trekking"), L("Corsa", casa + "corsa"), L("Carrello", casa + "carrello"), L("Facebook", "https://facebook.com/x"), L("Uomo", "https://altro.example/u")]}
r = pc_pagina.altre_pagine(sito, ["scarpe", "corsa"])
ver("Le altre: «Corsa», «Trekking»." in r and "apri «Corsa»" in r, "le altre pagine del sito, prima quella che c'entra", r)
ver(pc_pagina.altre_pagine({"url": casa, "elementi": [L("Home", casa), L("Privacy", casa + "privacy")]}, ["corsa"]) == "", "se non ce ne sono non dice niente")
ver(pc_pagina.altre_pagine(sito, ["prenota"], giuste=True) == "" and "«Corsa»" in pc_pagina.altre_pagine(sito, ["corsa"], giuste=True) and "Trekking" not in pc_pagina.altre_pagine(sito, ["corsa"], giuste=True),
    "quando il sito ha la sua ricerca si nominano solo le pagine che c'entrano")
C, T = (lambda n, s="", **a: {"n": n, "t": "campo di testo", "s": s, **a}), (lambda n: {"n": n, "t": "pulsante", "s": ""})  # noqa: E731
for nome, voci, atteso in (("il nome lo dice", [L("Home", casa), C("Cerca prodotti")], ("Cerca prodotti", "")), ("lo dice il pulsante accanto", [C("Titolo, autore o argomento"), T("Cerca")], ("Titolo, autore o argomento", "Cerca")),
                           ("in un'altra lingua", [C("Search Amazon.it"), T("Go")], ("Search Amazon.it", "")), ("in giapponese", [C("商品を検索")], ("商品を検索", "")), ("un modulo non e' una ricerca", [C("Nome"), C("Email"), T("Invia")], ("", "")),
                           ("una data no", [C("Quando", "una data"), T("Cerca")], ("", "")), ("spenta no", [C("Cerca", "spento")], ("", "")), ("«ricercatore» no", [C("Nome del ricercatore")], ("", ""))):
    ver(pc_pagina.casella_cerca({"elementi": voci}) == atteso, f"la casella di ricerca: {nome}", pc_pagina.casella_cerca({"elementi": voci}))
for url, si in (("https://x.example/?q=la+luna", True), ("https://x.example/s?k=scarpe&ref=nb", True), ("https://x.example/search/scarpe", True), ("https://x.example/cerca?titolo=La%20luna", True), ("https://x.example/ricerca?testo=gatti", True),
                ("https://x.example/", False), ("https://x.example/?utm_term=scarpe", False), ("https://x.example/libro?id=12", False), ("https://x.example/?q=", False), ("https://x.example/search", False), ("https://x.example/ordine?task=3", False)):
    ver(bool(pc_pagina.RISULTATI.search(url)) == si, f"{'una' if si else 'non e una'} pagina di risultati: {url}")
ver(pc_pagina.cercalo_li({"url": "https://x.example/?q=la+luna", "elementi": [C("Cerca")]}) == "", "nei risultati non si dice di cercare un'altra volta")
BIB = {"url": "https://x.example/", "elementi": [L("Catalogo", casa), C("Titolo, autore o argomento"), T("Cerca")]}
ver("testo = «La luna e i falò»" in pc_pagina.cerca_quello(BIB, "Più di 40.000 libri", "La luna e i falò") and pc_pagina.cerca_quello(BIB, "In evidenza: la LUNA e i falo'", "La luna e i falò") == ""
    and pc_pagina.cerca_quello(BIB, "Benvenuti", "") == "" and pc_pagina.cerca_quello({**BIB, "url": "https://x.example/?q=luna"}, "Nessun risultato", "La luna e i falò") == ""
    and pc_pagina.cerca_quello({**BIB, "elementi": [L("Catalogo", casa)]}, "Benvenuti", "La luna e i falò") == "", "quello che vuole non e' nella pagina: la casella dove scriverlo", pc_pagina.cerca_quello(BIB, "In evidenza: la LUNA e i falo'", "La luna e i falò"))
ver(pc_browser._gia_cosi({"t": "casella", "n": "Newsletter", "s": "spuntata"}, True) and not pc_browser._gia_cosi({"t": "casella", "n": "Newsletter", "s": "spuntata"}, False)
    and not pc_browser._gia_cosi({"t": "casella", "n": "Newsletter", "s": "non spuntata"}, True) and not pc_browser._gia_cosi({"t": "pulsante", "n": "Salva", "s": ""}, True)
    and not pc_browser._gia_cosi({"t": "casella", "n": "Newsletter", "s": "spuntata"}, None), "una casella gia' come la si vuole non si clicca")

# --- ogni cosa tiene il suo numero finche' si resta nella pagina
B = lambda i, n, **a: {"i": i, "n": n, "t": "pulsante", "s": "", "v": "", **a}  # noqa: E731
mia, uno_, due_, tre_ = {"elementi": []}, B(0, "Home"), B(1, "Nome", t="campo di testo"), B(2, "Salva")
pagina_ = lambda *e, url="https://x.example/": {"url": url, "elementi": list(e)}  # noqa: E731
ver(pc_browser._numera(mia, pagina_(uno_, due_, tre_), [uno_, due_, tre_]) == [1, 2, 3] and pc_browser._numera(mia, pagina_(uno_, due_, tre_), [due_]) == [2],
    "in un elenco cercato «Nome» resta il numero 2")
rifatto = [B(7, "Home"), B(8, "Nome", t="campo di testo"), B(9, "Avviso"), B(10, "Salva")]
ver(pc_browser._numera(mia, pagina_(*rifatto), rifatto) == [1, 2, 4, 3], "il sito ridisegna tutto: ogni cosa ha il numero di prima, quella nuova ne ha uno nuovo")
ver(pc_browser._mostrati(mia)[2]["i"] == 8 and pc_browser._mostrati(mia)[3]["n"] == "Salva", "e il numero porta alla cosa di adesso, non a quella sparita")
ver(pc_browser._numera(mia, pagina_(tre_, url="https://x.example/altra"), [tre_]) == [1], "in un'altra pagina si ricomincia da 1")

# --- una mail nuova ha gia' la firma in fondo, una risposta ha sotto il messaggio di prima: si scrive sopra (25/12/2026)
for nome, c_e in (("la firma di una mail nuova", "\n\n-- \nPiero Serra"), ("la firma senza trattini", "\r\n\r\nPiero Serra\r\nUfficio acquisti\r\nTel. 06 555"), ("senza la riga vuota", "-- \nPiero Serra"),
                  ("la risposta", "\n\nIl giorno 24 dic 2026 alle 10:00 Marta <m@x.example> ha scritto:\n> A che ora?\n" + "> riga\n" * 60), ("la risposta di Outlook", "\n\n\n" + "_" * 32 + "\nDa: Marta\nOggetto: cena\n" + "testo " * 300),
                  ("dal telefono", "\n\nInviato da iPhone"), ("in inglese", "On Thu, 24 Dec 2026 at 10:00, Marta wrote:\n> hi"), ("in tedesco", "\n\nAm 24.12.2026 um 10:00 schrieb Marta <m@x.example>:\n> hallo"),
                  ("in francese", "Le jeu. 24 déc. 2026 à 10:00, Marta a écrit :\n> salut"), ("in spagnolo", "El jue, 24 dic 2026 a las 10:00, Marta escribió:\n> hola")):
    ver(pc_pagina.sotto_c_e_la_firma(c_e), f"si scrive sopra: {nome}", c_e[:80])
for nome, c_e in (("una nota", "Cliente dal 2019.\nPaga sempre a fine mese."), ("vuoto", ""), ("solo righe vuote", "\n\n"), ("una riga", "Ciao Marta"), ("una mail gia' scritta, con la firma", "Ciao Marta,\narrivo alle otto.\n\n-- \nPiero Serra"),
                  ("un elenco", "- pane\n- latte"), ("un elenco coi trattini", "--pane\n--latte"), ("un testo lungo", "\n" + "Capitolo primo. " * 200), ("«Dal 2019»", "Dal 2019 cliente"), ("niente", None), ("un numero", 12)):
    ver(not pc_pagina.sotto_c_e_la_firma(c_e), f"si aggiunge in fondo: {nome}", str(c_e)[:80])

# Fuori dalla posta una riga vuota in cima non e' una firma: un elenco puo' cominciare cosi'
for c_e, si in (("\nlatte\npane", False), ("\n\nSpesa di sabato\n--\nlatte", False), ("\n\nPiero Serra", False), ("\n\nInviato da iPhone", True), ("\n\nIl 24/12/2026 alle 10 Marta ha scritto:\n> vengo", True)):
    ver(pc_pagina.sotto_c_e_la_firma(c_e, False) == si, f"fuori dalla posta «{c_e.strip()[:24]}»: {'si scrive sopra' if si else 'si aggiunge in fondo'}".replace("\n", " "))
for dove, si in ((("Corpo del messaggio", ""), True), (("", "https://mail.example/compose"), True), (("outlook.exe", "rctrl_renwnd32", "Senza titolo"), True), (("notepad.exe", "Notepad", "spesa.txt - Blocco note"), False),
                 (("Note", "https://gestionale.example/clienti/12", "Anna Verdolini"), False), ((None, None), False)):
    ver(pc_pagina.e_una_mail(*dove) == si, f"{dove}: {'posta' if si else 'non e posta'}")

# --- quello che si aggiunge non si attacca all'ultima parola
MEZZA = "Gentile Direzione,\n\ncon la presente comunico a tutti gli effetti di legge e di contratto"
for testo, c_e, voluto in (("la disdetta dal 31 gennaio.", MEZZA, " la disdetta dal 31 gennaio."), ("La disdetta parte dal 31 gennaio.", MEZZA + ".", "\nLa disdetta parte dal 31 gennaio."), ("pane", "- " + "due litri di latte parzialmente scremato, " * 2 + "quello fresco", "\npane"),
                           ("Piero Serra", MEZZA, "\nPiero Serra")):
    ver(pc_pagina.staccato(testo, c_e, True) == voluto, f"«…{c_e[-14:]}» + «{testo[:24]}»: {'la frase va avanti' if voluto[0] == ' ' else 'su una riga sua'}", pc_pagina.staccato(testo, c_e, True))
for testo, c_e, righe, voluto in (("uova", "pane\nlatte", True, "\nuova"), ("uova", "pane\nlatte\n", True, "uova"), (" mondo", "ciao", True, " mondo"), ("Maria", "Anna", False, " Maria"), ("Serra", "Piero ", False, "Serra"),
                                  ("o il sabato", "chiamare la sera", True, " o il sabato"), ("O il sabato", "chiamare la sera.", True, "\nO il sabato"), (", detta Nina", "Anna", False, ", detta Nina"), ("4790", "TV-", False, "4790"),
                                  ("corsi", "https://x.example/", False, "corsi"), ("22", "0773 5550", False, "22"), ("Vuole la fattura", "Cliente dal 2019.", False, " Vuole la fattura"), ("ciao", "", True, "ciao"), ("ciao", "  \n", True, "ciao"),
                                  ("«Rossi»", "il signor", False, " «Rossi»"), ("luca@posta.example", "anna@posta.example", False, "luca@posta.example"), ("", "ciao", True, "")):
    ver(pc_pagina.staccato(testo, c_e, righe) == voluto, f"«{c_e[-12:]}» + «{testo}»", pc_pagina.staccato(testo, c_e, righe))
for c_e, si in (("Da: Roma\nA: Milano\nData: 3 maggio", False), ("From: Marta\nSent: ieri\nSubject: cena\ntesto", True), ("Il mio amico Paolo ha scritto: vengo", False), ("Il 24/12/2026 alle 10 Marta ha scritto: vengo", True),
                ("Inviato da Roma il 3", False), ("Inviato da iPhone", True), ("from:marta", False)):
    ver(pc_pagina.sotto_c_e_la_firma(c_e) == si, f"«{c_e[:30]}» {'e il messaggio di prima' if si else 'e un testo suo'}".replace("\n", " "))

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
