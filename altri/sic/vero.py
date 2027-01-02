"""Attrezzo: un browser vero senza finestra, pagine finte cattive, il motore della guida vero (app/guida.py) e la parte sul PC vera (app/pc_guida.py). L'AI e' finta e si registra che cosa riceve."""
import asyncio, contextlib, http.server, json, os, pathlib, sys, tempfile, threading, time, traceback
import base  # noqa: F401
os.environ.update(JACK_PC_DATI=tempfile.mkdtemp(prefix="jack-sicurezza-"))
import urllib.request
import pilota, websockets
from app import guida as G, guida_chat as C, lingue, pc_browser, pc_guida, pc_strumenti

PAGINE = {}


class Sito(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        pagina = PAGINE.get(self.path.split("?")[0].strip("/"))
        if callable(pagina):
            pagina = pagina(self.path)
        self.send_response(200 if pagina else 404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write((pagina or "<title>vuota</title>").encode())

    def handle(self):
        with contextlib.suppress(ConnectionError):
            super().handle()

    def log_message(self, *a):
        pass


class Filo:
    async def apri(self, porta):
        v = json.load(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f"http://127.0.0.1:{porta}/json/version", timeout=20))
        self.dove = v["webSocketDebuggerUrl"]
        self.ws, self.n, self.attese = await websockets.connect(self.dove, max_size=None, ping_interval=None), 0, {}
        self.legge = asyncio.create_task(self._leggi())
        return self

    async def _leggi(self):
        with contextlib.suppress(websockets.ConnectionClosed):
            async for riga in self.ws:
                d = json.loads(riga)
                if (attesa := self.attese.pop(d.get("id"), None)) and not attesa.done():
                    attesa.set_result(d)

    async def manda(self, metodo, p=None, sessione=None):
        self.n += 1
        attesa = self.attese[self.n] = asyncio.get_running_loop().create_future()
        await self.ws.send(json.dumps({"id": self.n, "method": metodo, "params": p or {}, **({"sessionId": sessione} if sessione else {})}))
        d = await asyncio.wait_for(attesa, 30)
        if "error" in d:
            raise RuntimeError(d["error"])
        return d["result"]


class Utente:
    def __init__(self, filo, mano=1):
        self.filo, self.mano, self.sessione = filo, mano, None

    async def manda(self, metodo, p=None):
        return await self.filo.manda(metodo, p, self.sessione)

    async def segui(self, pezzo):
        for _ in range(60):
            if t := [x for x in (await self.filo.manda("Target.getTargets"))["targetInfos"] if x["type"] == "page" and pezzo in x["url"]]:
                break
            await asyncio.sleep(.1)
        self.sessione = (await self.filo.manda("Target.attachToTarget", {"targetId": t[-1]["targetId"], "flatten": True}))["sessionId"]
        await self.manda("Page.enable")

    async def js(self, codice):
        r = await self.manda("Runtime.evaluate", {"expression": codice, "returnByValue": True, "awaitPromise": True})
        if r.get("exceptionDetails"):
            raise RuntimeError(json.dumps(r["exceptionDetails"])[:900])
        return r["result"].get("value")

    async def clic(self, x, y):
        k = pc_browser._MANI[f"m{self.mano}"]["scala"]
        for t in ("mouseMoved", "mousePressed", "mouseReleased"):
            await self.manda("Input.dispatchMouseEvent", {"type": t, "x": x * k, "y": y * k, "button": "none" if t == "mouseMoved" else "left", "clickCount": 0 if t == "mouseMoved" else 1})

    async def scrivi(self, testo):
        await self.manda("Input.insertText", {"text": testo})

    async def tasto(self, key, code, n, text=""):
        for t in ("keyDown", "keyUp"):
            await self.manda("Input.dispatchKeyEvent", {"type": t, "key": key, "code": code, "windowsVirtualKeyCode": n, "text": text if t == "keyDown" else ""})

    async def dove(self, scritta):
        return await self.js("(()=>{const q=%s;const e=[...document.querySelectorAll('a,button,input,select,label,[role=button],[role=option],li')].find(x=>(x.innerText||x.id||'').trim()===q||x.id===q);if(!e)return null;"
                             "const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()" % json.dumps(scritta))

    async def clicca(self, scritta):
        q = None
        for _ in range(40):
            q, prima = await self.dove(scritta), q
            if q and q == prima:
                break
            await asyncio.sleep(.12)
        await self.clic(*q)

    async def foto(self, nome):
        import base64
        d = await self.manda("Page.captureScreenshot", {"format": "jpeg", "quality": 80})
        (pathlib.Path(__file__).parent / f"{nome}.jpg").write_bytes(base64.b64decode(d["data"]))


def jack(azione, **a):
    return pc_strumenti.esegui("browser_" + azione, {"mano": 1, **a})


async def jackA(azione, **a):
    return await asyncio.to_thread(jack, azione, **a)


class Prova:
    """La guida intera su una pagina: usati = tutto quello che il PC ha mandato al server; chieste = tutto quello che e' andato all'AI."""

    def __init__(self, base_url, ai=None):
        self.base, self.usati, self.chieste, self.righe, self.gesti, self.passi, self._ai = base_url, [], [], [], [], [], ai
        Prova.ultima = self

    async def usa(self, che, **a):
        r = await jackA("guida", che=che, **a)
        self.usati.append((che, r))
        if che == "passo":
            self.passi.append((a, r))
        return r

    async def apri(self, dove):
        r = await jackA("apri", url=dove)
        self.usati.append(("apri", r))
        return "" if r.get("ok") else "no"

    async def fallo(self, p):
        r = await jackA("clicca", numero=p.numero, nome=p.nome, **({"acceso": True} if p.fai == "spunta" else {}))
        self.gesti.append((p.nome, r))
        return "" if r.get("ok") else "no"

    async def ai(self, messaggi):
        self.chieste.append(messaggi)
        r = self._ai(messaggi[1]["content"]) if self._ai else ""
        return r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)

    async def guida(self, frase, pagina=None, tempo=40):
        r = frase if isinstance(frase, G.Richiesta) else G.chiede(frase)
        gia = None
        if pagina:
            x = await jackA("apri", url=self.base + pagina)
            assert x["ok"], x
            v = await self.usa("vedi", parole_utili=G.parole_utili(r.obiettivo))
            assert v.get("ok"), v
            gia = v["pagina"]
        mani = G.Mani(self.usa, self.apri, self.fallo, self.ai, self.righe.append, lambda f, *v: lingue.tr("it", f, *v))
        self.g = G.Guida(mani, r, "it", ("prova", "c"), gia_vista=gia)
        return await asyncio.wait_for(self.g.fai(), tempo)


async def lancia(prove):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Sito)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base_url = f"http://127.0.0.1:{srv.server_address[1]}/"
    async with pilota.Browser("--window-size=1000,800") as b:
        filo = await Filo().apri(b.porta)
        os.environ["JACK_BROWSER_WS"] = filo.dove
        for p in prove:
            t = time.time()
            print(f"\n######## {p.__name__}: {(p.__doc__ or '').strip()}", flush=True)
            try:
                await p(Utente(filo), base_url)
            except BaseException as e:  # noqa: BLE001
                print("  !! caduta:", "".join(traceback.format_exception(e))[-1500:], flush=True)
            print(f"   ({time.time() - t:.0f}s)", flush=True)
    srv.shutdown()


async def disegnata(prima=None, secondi=12):
    """Aspetta che il passo sia disegnato."""
    for _ in range(int(secondi / .05)):
        m = pc_browser._MANI.get("m1") or {}
        g = getattr(Prova.ultima, "g", None)
        if m.get("guida") and m["guida"] is not prima and g and g.ora:   # non il riquadro rimasto dalla prova di prima
            return m["guida"]
        await asyncio.sleep(.05)
    return None
