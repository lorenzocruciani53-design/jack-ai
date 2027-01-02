"""Banco mio: le classi di tests/test_guida_pc.py (senza le sue prove) e qualche aiuto. Non cambia niente nella copia."""
import asyncio, base64, http.server, json, os, pathlib, re, sys, threading, time, traceback
IO = pathlib.Path(__file__).resolve().parent
J = pathlib.Path(os.environ.get("JACK_COPIA") or IO.parent / "jack")
(IO / "tmp").mkdir(exist_ok=True); (IO / "foto").mkdir(exist_ok=True)
os.environ["TEMP"] = os.environ["TMP"] = str(IO / "tmp")
import tempfile
tempfile.tempdir = str(IO / "tmp")
os.environ["FOTO_GUIDA"] = str(IO / "foto")
_src = (J / "tests/test_guida_pc.py").read_text(encoding="utf-8").split("async def clic(u, apri):")[0]
ns = {"__file__": str(J / "tests/test_guida_pc.py"), "__name__": "base_guida"}
exec(compile(_src, "base_guida", "exec"), ns)
PAGINE, Sito, Filo, Utente, jack, jackA, passo, numero, MIA, PAROLE = (ns[k] for k in ("PAGINE", "Sito", "Filo", "Utente", "jack", "jackA", "passo", "numero", "MIA", "PAROLE"))
pc_browser, pc_guida, pc_schermo, pc_strumenti, cornice, pilota = (ns[k] for k in ("pc_browser", "pc_guida", "pc_schermo", "pc_strumenti", "cornice", "pilota"))
esiti = []
LENTE = {}   # percorso -> (secondi, testo, tipo)


class SitoMio(Sito):
    def do_GET(self):
        p = self.path.split("?")[0]
        if p in LENTE:
            secondi, testo, tipo = LENTE[p]
            time.sleep(secondi)
            self.send_response(200); self.send_header("Content-Type", tipo); self.end_headers()
            return self.wfile.write(testo.encode())
        return super().do_GET()
    do_POST = do_GET


def dico(che, x=""):
    print(f"   {che}" + (f": {x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)[:1500]}" if x != "" else ""), flush=True)


def difetto(si, che, visto=""):
    esiti.append((bool(si), che))
    print(("DIFETTO " if si else "regge   ") + che + (f" -> {str(visto)[:1400]}" if visto != "" else ""), flush=True)


async def segni(u):
    """Dove sta davvero il disegno della guida nella pagina: {classe: [x, y, w, h]} come lo misura il browser."""
    r = await u.manda("DOM.getDocument", {"depth": -1, "pierce": True})
    trovati = {}
    def gira(n, in_guida=False):
        attr = dict(zip(n.get("attributes", [])[::2], n.get("attributes", [])[1::2]))
        cl = attr.get("class", "")
        for c in cl.split():
            if c in ("segno", "nuvola", "pillola", "freccia", "velo", "orbita"):
                trovati.setdefault(c, []).append(n["nodeId"])
        for f in [*(n.get("children") or []), *(n.get("shadowRoots") or []), *([n["contentDocument"]] if n.get("contentDocument") else [])]:
            gira(f)
    gira(r["root"])
    fuori = {}
    for c, nodi in trovati.items():
        for n in nodi:
            try:
                q = (await u.manda("DOM.getBoxModel", {"nodeId": n}))["model"]["border"]
                fuori.setdefault(c, []).append([round(q[0]), round(q[1]), round(q[4] - q[0]), round(q[5] - q[1])])
            except RuntimeError:
                fuori.setdefault(c, []).append(None)
    return fuori


async def scatta(u, nome):
    d = await u.manda("Page.captureScreenshot", {"format": "jpeg", "quality": 80})
    (IO / "foto" / f"{nome}.jpg").write_bytes(base64.b64decode(d["data"]))


def corri(prove, *opzioni, finestra=(900, 760)):
    """prove: {nome: async f(u, apri, porta)}; una alla volta, ognuna con una mano nuova."""
    quali = [x for x in sys.argv[1:] if x in prove] or list(prove)

    async def tutto():
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), SitoMio)
        srv.daemon_threads = True
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        porta = srv.server_address[1]
        async with pilota.Browser(f"--window-size={finestra[0]},{finestra[1]}", *opzioni) as b:
            filo = await Filo().apri(b.porta)
            os.environ["JACK_BROWSER_WS"] = filo.dove
            for mano, nome in enumerate(quali, 1):
                MIA.set(mano)
                u, t = Utente(filo, mano), time.time()

                async def apri(pagina, vedi=True, **piu):
                    r = await jackA("apri", url=f"http://127.0.0.1:{porta}/{pagina}?m{mano}")
                    assert r["ok"], r
                    await u.segui(f"{pagina}?m{mano}")
                    if vedi:
                        r = await jackA("guida", che="vedi", col_testo=True, **piu)
                        assert r.get("ok"), r
                    return r
                print(f"\n--- {nome}", flush=True)
                try:
                    await prove[nome](u, apri, porta)
                except BaseException as e:  # noqa: BLE001
                    print("CADUTA", nome, "".join(traceback.format_exception(e))[-1800:], flush=True)
                try:
                    await jackA("guida", che="fine")
                except BaseException as e:  # noqa: BLE001
                    print("fine:", e)
                print(f"   ({time.time() - t:.0f}s)", flush=True)
        srv.shutdown()
    asyncio.run(tutto())
    print("\n== difetti:", *[c for s, c in esiti if s], sep="\n   ")


CAPO = '<!doctype html><html lang="it"><head><meta charset="utf-8"><title>%s</title><style nonce="x">%s</style></head><body>%s<script nonce="x">%s</script></body></html>'
def pagina(titolo, stile="body{margin:0;font:16px/1.5 Arial;padding:24px}", corpo="", codice=""):
    return CAPO % (titolo, stile, corpo, codice)
