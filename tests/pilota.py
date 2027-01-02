"""Un browser vero, senza finestra, guidato da una prova: apre gli indirizzi, tocca, legge la pagina, e dice che cosa il browser ha
fermato (le regole di app/regole_pagine.py) e gli errori del codice. Parla col browser col suo protocollo (DevTools), via websockets.

    async with pilota.Browser() as b:           # None se qui un browser non parte: vedi pilota.si_puo()
        s = await b.scheda()
        await s.apri("http://127.0.0.1:1234/chat", biscotti={"jack_session": "…"})
        await s.valuta("document.title")
        s.fermati, s.errori

Fuori da 127.0.0.1 non esce niente: gli altri nomi non esistono (la rete la nega il browser, non le regole della pagina)."""
import asyncio
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pagina_vera  # noqa: E402

try:
    import websockets  # c'e' con uvicorn[standard]
except ImportError:
    websockets = None
_SENZA_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
_SPIA = """addEventListener("securitypolicyviolation", (e) => (window.__fermati ||= []).push([e.effectiveDirective || e.violatedDirective, e.blockedURI, (e.sourceFile || "").split("/").pop() + ":" + e.lineNumber, e.sample].join(" ")));"""


def si_puo() -> bool:
    return bool(websockets and pagina_vera.trova_browser())


class Scheda:
    def __init__(self, filo):
        self._filo, self._attese, self._numero = filo, {}, 0
        self.errori: list[str] = []
        self.console: list[str] = []
        self._lettore = asyncio.create_task(self._leggi())

    async def _leggi(self):
        async for riga in self._filo:
            m = json.loads(riga)
            if "id" in m:
                attesa = self._attese.pop(m["id"], None)
                if attesa and not attesa.done():
                    attesa.set_result(m)
            elif m["method"] == "Runtime.exceptionThrown":
                d = m["params"]["exceptionDetails"]
                testo = (d.get("exception") or {}).get("description") or d.get("text", "")
                self.errori.append(f"{testo.splitlines()[0] if testo else '?'} @{(d.get('url') or '').split('/')[-1]}:{d.get('lineNumber', 0) + 1}")
            elif m["method"] == "Log.entryAdded":
                self.console.append(m["params"]["entry"].get("text", ""))
            elif m["method"] == "Page.javascriptDialogOpening":
                asyncio.create_task(self.manda("Page.handleJavaScriptDialog", accept=True))

    async def manda(self, metodo: str, **parametri):
        self._numero += 1
        numero, attesa = self._numero, asyncio.get_running_loop().create_future()
        self._attese[numero] = attesa
        await self._filo.send(json.dumps({"id": numero, "method": metodo, "params": parametri}))
        esito = await asyncio.wait_for(attesa, 40)
        if "error" in esito:
            raise RuntimeError(f"{metodo}: {esito['error']}")
        return esito["result"]

    async def valuta(self, codice: str, come_la_pagina: bool = False):
        """Il valore di un'espressione (anche una promessa). come_la_pagina: con le regole della pagina, anche per eval()."""
        r = await self.manda("Runtime.evaluate", expression=codice, awaitPromise=True, returnByValue=True, userGesture=True,
                             **({"allowUnsafeEvalBlockedByCSP": False} if come_la_pagina else {}))
        if "exceptionDetails" in r:
            d = r["exceptionDetails"]
            return {"errore": ((d.get("exception") or {}).get("description") or d.get("text", ""))[:400]}
        return r["result"].get("value")

    async def apri(self, indirizzo: str, biscotti: dict | None = None, attesa: float = 0.6, quando: str = "true") -> None:
        """Apre l'indirizzo e aspetta che la pagina sia finita e «quando» sia vero; poi ancora un momento."""
        self.errori.clear()
        self.console.clear()
        for nome, valore in (biscotti or {}).items():
            await self.manda("Network.setCookie", name=nome, value=valore, url=indirizzo)
        await self.manda("Page.navigate", url=indirizzo)
        await self.finche(f"document.readyState === 'complete' && location.href !== 'about:blank' && ({quando})", 20)
        await asyncio.sleep(attesa)

    async def finche(self, condizione: str, secondi: float = 10) -> bool:
        fine = time.monotonic() + secondi
        while time.monotonic() < fine:
            if await self.valuta(f"!!({condizione})") is True:
                return True
            await asyncio.sleep(0.05)
        return False

    async def fermati(self) -> list[str]:
        """Che cosa ha fermato il browser in questa pagina, da quando e' aperta."""
        return await self.valuta("window.__fermati || []")


class Browser:
    def __init__(self, *opzioni: str, rete: bool = False):
        """rete=True: il browser arriva davvero su internet (solo per guardare a mano: le prove non ne dipendono)."""
        self._opzioni, self._fili = opzioni if rete else ("--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1 , EXCLUDE localhost , EXCLUDE *.localhost", *opzioni), []

    async def __aenter__(self):
        self._cartella = pathlib.Path(tempfile.mkdtemp(prefix="jack-pilota-"))
        # Quello che una pagina fa scaricare resta col profilo, che si butta. Senza dirglielo finisce nella cartella Download di chi lancia
        # le prove: il 27/12/2026 ce n'erano quindici, tutti di qui.
        self.scaricati = self._cartella / "scaricati"
        self.scaricati.mkdir()
        (self._cartella / "Default").mkdir()
        (self._cartella / "Default" / "Preferences").write_text(json.dumps(
            {"download": {"default_directory": str(self.scaricati), "prompt_for_download": False}, "savefile": {"default_directory": str(self.scaricati)}}), encoding="utf-8")
        self._processo = subprocess.Popen([
            pagina_vera.trova_browser(), "--headless=new", "--force-prefers-no-reduced-motion", "--disable-gpu", "--no-first-run", "--disable-extensions", "--disable-sync",
            "--disable-background-networking", "--disable-component-update", "--disable-default-apps", "--mute-audio", "--lang=it-IT", "--accept-lang=it-IT",
            "--remote-debugging-port=0", "--window-size=1280,900",
            # un computer col mouse anche dove il mouse non c'e' (GitHub): Jack certe cose le mostra solo li' (static/aspetto.js)
            "--blink-settings=primaryPointerType=4,availablePointerTypes=4,primaryHoverType=2,availableHoverTypes=2",
            f"--user-data-dir={self._cartella}", *self._opzioni, "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(300):
            try:
                self.porta = int((self._cartella / "DevToolsActivePort").read_text().split()[0])
                break
            except (OSError, ValueError, IndexError):
                await asyncio.sleep(0.1)
        else:
            await self.__aexit__()
            raise RuntimeError("il browser non si lascia guidare")
        return self

    def schede(self) -> bytes:
        """Quelle aperte adesso, come le elenca il browser (json)."""
        return _SENZA_PROXY.open(f"http://127.0.0.1:{self.porta}/json", timeout=20).read()

    async def scheda(self) -> Scheda:
        def nuova():
            richiesta = urllib.request.Request(f"http://127.0.0.1:{self.porta}/json/new?about:blank", method="PUT")
            return json.load(_SENZA_PROXY.open(richiesta, timeout=20))
        filo = await websockets.connect((await asyncio.to_thread(nuova))["webSocketDebuggerUrl"], max_size=None)
        self._fili.append(filo)
        s = Scheda(filo)
        for dominio in ("Page", "Runtime", "Log", "Network"):
            await s.manda(f"{dominio}.enable")
        await s.manda("Page.addScriptToEvaluateOnNewDocument", source=_SPIA)
        return s

    async def __aexit__(self, *_):
        for filo in self._fili:
            try:
                await asyncio.wait_for(filo.close(), 3)
            except Exception:
                pass
        self._processo.kill()
        try:
            await asyncio.to_thread(self._processo.wait, 20)
        except subprocess.TimeoutExpired:
            pass
        for _ in range(20):
            shutil.rmtree(self._cartella, ignore_errors=True)
            if not self._cartella.exists():
                break
            await asyncio.sleep(0.25)
