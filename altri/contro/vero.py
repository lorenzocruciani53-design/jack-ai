"""(copia mia) Il motore vero (app/guida.py) + il PC vero (app/pc_guida.py dentro app/pc_browser.py) + un browser vero senza finestra. L'utente e' finto: fa quello che la nuvoletta gli dice."""
import os, sys, pathlib
RADICE_ = pathlib.Path(os.environ.get("JACK_COPIA") or r"C:/WINDOWS/TEMP/claude/s/415852538747/scratchpad/revisione/jack")
__file__ = str(RADICE_ / "tests" / "test_guida_pc.py")
sys.path[:0] = [str(RADICE_), str(RADICE_ / "tests")]
exec(compile(pathlib.Path(__file__).read_text("utf-8").split("\naltrui = sorted(")[0], __file__, "exec"), globals())
from app import guida as G, lingue


class Auto(Utente):
    """Fa quello che dice la guida. gesti: {testo del passo: funzione} per fare altro; scrive: che cosa mette nei campi."""
    def __init__(self, filo, mano, gesti=None, valori=None):
        super().__init__(filo, mano); self.gesti, self.valori, self.visti, self.fermo = gesti or {}, valori or {}, [], False

    async def vivi(self):
        ultimo = None
        while not self.fermo:
            await asyncio.sleep(.15)
            m = pc_browser._MANI.get(f"m{self.mano}") or {}
            qui = m.get("guida")
            if not qui or qui is ultimo or qui["successo"].is_set():
                continue
            ultimo = qui; a = qui["a"]
            self.visti.append((a.get("testo"), a.get("perche")))
            await asyncio.sleep(.5)
            try:
                await self.fa(a, qui)
            except Exception as e:  # noqa: BLE001
                print("   (utente:", type(e).__name__, str(e)[:160], ")", flush=True)

    async def fa(self, a, qui):
        if g := self.gesti.get(a.get("testo")):
            return await g(self, a)
        fai, nome = qui["fai"], a.get("nome")
        if fai == "scrivi":
            await self.clicca_per_nome(nome); await asyncio.sleep(.1)
            await self.js("(()=>{const x=document.activeElement;if(x&&'value' in x)x.select&&x.select()})()")
            await self.scrivi(self.valori.get(nome, "Verdolini1")); await asyncio.sleep(.2)
            await self.clic(6, 6)   # esce dal campo
        else:
            await self.clicca_per_nome(nome)

    async def clicca_per_nome(self, nome):
        q = await self.js("(()=>{const q=%s;const n=(x)=>(x.getAttribute('aria-label')||(x.labels&&x.labels[0]?[...x.labels[0].childNodes].filter(c=>c.nodeType===3).map(c=>c.data).join(' '):'')||x.innerText||x.placeholder||x.value||'').replace(/\\s+/g,' ').trim();"
                          "const e=[...document.querySelectorAll('a,button,input,select,textarea,[role=button]')].find(x=>n(x)===q&&x.getClientRects().length)||[...document.querySelectorAll('a,button,input,select,textarea,[role=button]')].find(x=>n(x).startsWith(q)&&x.getClientRects().length);if(!e)return null;"
                          "e.scrollIntoView({block:'nearest'});const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()" % json.dumps(nome))
        if not q:
            raise RuntimeError(f"non trovo {nome!r}")
        await self.clic(*q)


async def una_guida(pagina, vuole, ai=None, gesti=None, valori=None, tempo=60, prima_di=None, **altro):
    """Apre quella pagina col browser di Jack, e fa la guida intera. Ritorna (utente, fine, quante volte ha chiesto all'AI)."""
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Sito)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base, chieste, dette, passi = f"http://127.0.0.1:{srv.server_address[1]}", [], [], []
    try:
        async with pilota.Browser("--window-size=1000,800") as b:
            filo = await Filo().apri(b.porta)
            os.environ["JACK_BROWSER_WS"] = filo.dove
            MIA.set(1)
            u = Auto(filo, 1, gesti, valori)
            r = await jackA("apri", url=f"{base}/{pagina}?m1"); assert r["ok"], r
            await u.segui(f"{pagina}?m1")
            async def usa(che, **a):
                r = await jackA("guida", che=che, **a)
                passi.append((che, {k: r.get(k) for k in ("ok", "esito", "altra", "vuoto", "nuova", "avanti", "n", "errore", "cambi") if r.get(k) is not None}))
                return r
            async def apri(dove):
                r = await jackA("apri", url=dove if dove.startswith("http") else base); return "" if r.get("ok") else "no"
            async def fallo(p):
                r = await jackA("clicca", numero=p.numero, nome=p.nome); return "" if r.get("ok") else "no"
            async def chiedi(messaggi):
                chieste.append(messaggi[1]["content"]); x = ai(messaggi[1]["content"], len(chieste)) if ai else ""
                return x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)
            mani = G.Mani(usa=usa, apri=apri, fallo=fallo, ai=chiedi, dire=dette.append, tr=lambda f, *v: lingue.tr("it", f, *v))
            rich = vuole if isinstance(vuole, G.Richiesta) else G.chiede(vuole)
            g = G.Guida(mani, rich, "it", ("prova", "vera"), **altro)
            vivo = asyncio.create_task(u.vivi())
            if prima_di: asyncio.create_task(prima_di(u, g))
            try:
                fine = await asyncio.wait_for(g.fai(), tempo)
            except asyncio.TimeoutError:
                fine = "NON FINITA dopo %d secondi" % tempo
            u.fermo = True; await vivo
            u.passi, u.g = passi, g
            u.dove = await u.js("location.pathname + ' · ' + document.title")
            return u, fine, chieste
    finally:
        srv.shutdown()


def dico(titolo, u, fine, chieste):
    print(f"\n=== {titolo}")
    for i, (t, p) in enumerate(u.visti, 1):
        print(f"   {i}. {t}" + (f"  — {p}" if p else ""))
    print("   FINE:", fine if isinstance(fine, str) else f"bene={fine.bene} riprende={fine.riprende} ai={fine.ai} testo={fine.testo!r}")
    print("   AI chiesta", len(chieste), "volte · pagina alla fine:", u.dove, flush=True)
