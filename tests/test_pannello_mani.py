"""Le mani di Jack nel Browser accanto alla chat (app/pc_browser.py, app/pannello.py). Funzioni vere e pagine vere: le schede stanno in un Chrome o Edge
senza finestra, e al posto della finestra di Jack risponde Finestra, come farebbe desktop/schede_browser.py. L'utente usa le stesse schede per conto suo, con
un filo tutto suo: ne apre, ne chiude, ci scrive."""
import asyncio, http.server, itertools, json, os, pathlib, shutil, subprocess, sys, tempfile, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SECRET_KEY="t", JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp(prefix="jack_mani_"))
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  CLOUDFLARE_API_KEY="", ANTHROPIC_API_KEY="", R2_ACCOUNT_ID="")   # una prova passa dalle funzioni del server
from websockets.sync.client import connect  # noqa: E402
from app import come_la_vuole, dove_app, insieme, mano, pannello, pc_browser as b, pc_pagina as p, pc_schermo, ragionamento, sistema  # noqa: E402

ok = True
if sys.platform != "win32":   # la finestra col pannello c'e' solo su Windows: dove la prova gira senza (GitHub, il server) non si puo' sapere da quanto nessuno tocca il mouse
    mano._fermo_da, mano._adesso = lambda: 0.0, lambda: int(time.monotonic() * 1000) & 0xFFFFFFFF
    mano._ultimo_input = mano._adesso


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


# ---------------------------------------------------------------- carte e codici: si dice che ci sono, non quali sono
def campo(nome, valore, **altro):
    return {"t": "campo di testo", "n": nome, "v": valore, **altro}


for e in (campo("Numero carta", "4111 1111 1111 1111"), campo("CVV", "123"), campo("Codice ricevuto per SMS", "482913"), campo("Verification code", "482913"),
          campo("Campo 7", "482913", segreto=1), campo("Dati per il saldo", "5555-5555-5555-4444"), campo("Inserisci il codice", "482913"), campo("Codice a 6 cifre", "482 913"), campo("Codice di conferma", "4829"),
          campo("Inserisci il codice che ti abbiamo mandato al 333", "482913"), campo("Enter code", "482913"), campo("Enter the 6-digit code", "482-913"), campo("Inserire codice", "482913"), campo("Codice d'accesso", "482913")):
    r = p.riga(3, e)
    ver(e["v"] not in r and f"(contiene «{p.NASCOSTO}»)" in r and p.nome_pulito(r.split(": ", 1)[1]) == e["n"], f"«{e['n']}»: nell'elenco non c'e' quello che ha scritto l'utente", r)
for e in (campo("IMEI", "356938035643809"), campo("Numero ordine", "8412345678901234567"), campo("Telefono", "333 1234567"), campo("Codice postale", "20121"), campo("Codice sconto", "NATALE10"), campo("Note", "4111 1111"),
          campo("Codice di conferma", "K7X2PQ"), campo("Inserisci il codice", "NATALE10"), campo("Inserisci il codice postale", "20121"), campo("Inserisci il codice che trovi in bolletta", "482913"), campo("Codice", "482913"), campo("Numero carta d'identità", "CA12345AB")):
    ver(f"(contiene «{e['v']}»)" in p.riga(3, e), f"«{e['n']}»: si legge ancora", p.riga(3, e))
r = p.riga(3, {"t": "menu a tendina", "n": "Mese", "v": "04", "o": ["01", "02", "03", "04"], "segreto": 1})
ver(p.NASCOSTO in r and all(m in r for m in ("01", "02", "03", "04")), "un menu della carta non dice la voce scelta, nemmeno perche' manca dalle altre", r)
prima, dopo = ({"url": "x", "elementi": [{**campo("CVV", v), "i": 1, "x": 1, "y": 1}]} for v in ("", "123"))
r = p.differenze(prima, dopo)
ver(r == [f"«CVV» ora contiene «{p.NASCOSTO}»"] and p.differenze(dopo, prima) == ["«CVV» ora e' vuoto"], "si accorge lo stesso che il campo e' cambiato", r)
elenco = {3: ("campo di testo", "Numero carta", p.NASCOSTO), 4: ("campo di testo", "Nome", "Verdolini")}
r = come_la_vuole.correzioni(["Numero carta: solo cifre, senza spazi"], elenco)
ver(not r[0], "il server non propone di riscrivere un campo nascosto", r)


# ---------------------------------------------------------------- la finestra di Jack e l'utente, finti; il browser e le pagine, veri
class Finestra:
    """Tiene le schede e risponde alle mani (app/pannello.py chiedi), come Schede.rispondi in desktop/schede_browser.py."""

    def __init__(self, indirizzo: str) -> None:
        self.ws, self.numeri, self.risposte, self.sessioni = connect(indirizzo, max_size=None, ping_interval=None), itertools.count(1), {}, {}   # a PC carico il browser puo' tacere anche venti secondi
        self.schede, self.davanti, self.figlie, self.chieste, self.sorda = [], "", {}, [], ()
        self.posto = {"x": 100, "y": 50, "dpr": 1.25}
        self.scrive = False
        threading.Thread(target=self._leggi, daemon=True).start()
        self.manda("Target.setDiscoverTargets", discover=True)

    def _leggi(self) -> None:
        try:
            for testo in self.ws:
                d = json.loads(testo)
                if "id" in d:
                    self.risposte.pop(d["id"])(d)
                elif d["method"] == "Target.targetCreated" and d["params"]["targetInfo"].get("openerId") in self.schede:   # un clic «in una scheda nuova»
                    nata = d["params"]["targetInfo"]
                    self.figlie[nata["openerId"]] = (nata["targetId"], time.time())
                    self.schede.append(nata["targetId"])
                    self.davanti = nata["targetId"]
                elif d["method"] == "Target.targetDestroyed" and (t := d["params"]["targetId"]) in self.schede:   # davanti viene la vicina
                    qui = self.schede.index(t)
                    self.schede.remove(t)
                    if self.davanti == t:
                        self.davanti = self.schede[max(0, qui - 1)] if self.schede else ""
        except Exception:  # noqa: BLE001 - il browser si e' chiuso
            pass

    def manda(self, metodo: str, sessione: str = "", **params) -> dict:
        n, arrivata, esito = next(self.numeri), threading.Event(), {}
        self.risposte[n] = lambda d: (esito.update(d), arrivata.set())
        self.ws.send(json.dumps({"id": n, "method": metodo, "params": params, **({"sessionId": sessione} if sessione else {})}))
        assert arrivata.wait(60), metodo
        return esito.get("result") or {}

    # ---- quello che chiedono le mani
    def rispondi(self, c: dict, attesa: float = 0) -> dict | None:
        fai, chi = c["fai"], c.get("bersaglio")
        self.chieste.append(fai)
        if fai in self.sorda:   # un Jack.exe di prima: quella richiesta non la conosce
            return {}
        if fai == "ospita":
            return {"si": c["chat"] == "A"}
        if fai == "nuova":
            return {"bersaglio": self.apri("about:blank")}
        if fai == "davanti":
            return {"bersaglio": self.davanti} if self.davanti else {}
        if chi not in self.schede:
            return {}
        if fai == "chiudi":
            if c.get("se_altre") and len(self.schede) < 2 and "se_altre" not in self.sorda:
                return {"ok": False}
            era, poi = self.davanti == chi, c.get("poi") if "poi" not in self.sorda else ""
            self.chiudi(chi)
            if era and poi in self.schede:
                self.davanti = poi
        elif fai == "mostra":
            self.davanti = chi
        elif fai == "figlia":
            nata, quando = self.figlie.pop(chi, ("", 0))
            return {"bersaglio": nata} if nata and quando >= float(c.get("dal") or 0) else {}
        elif fai in ("lavora", "dove"):
            return {"ok": True, **(self.posto if self.davanti == chi else {})}
        elif fai == "scrive":
            return {"si": self.scrive and self.davanti == chi}
        return {"ok": True}

    # ---- quello che fa l'utente
    def apri(self, url: str, accanto: bool = False) -> str:
        """«accanto»: nella stessa finestra di quella davanti, che cosi' sa di essere nascosta. In finestre diverse un browser senza schermo le crede tutte davanti."""
        self.davanti = self.manda("Target.createTarget", url=url, newWindow=not accanto)["targetId"]
        self.schede.append(self.davanti)
        if url != "about:blank":
            self.attende(url)
        return self.davanti

    def chiudi(self, scheda: str) -> None:
        self.manda("Target.closeTarget", targetId=scheda)
        fine = time.time() + 5
        while (scheda in self.schede or b._STATO.get("cdp_pannello") and scheda not in b._STATO.get("cdp_pannello").chiuse) and time.time() < fine:
            time.sleep(0.02)

    def nella(self, scheda: str) -> str:
        if scheda not in self.sessioni:
            self.sessioni[scheda] = self.manda("Target.attachToTarget", targetId=scheda, flatten=True)["sessionId"]
        return self.sessioni[scheda]

    def js(self, codice: str, scheda: str = ""):
        r = self.manda("Runtime.evaluate", self.nella(scheda or self.davanti), expression=codice, returnByValue=True, userGesture=True)
        return (r.get("result") or {}).get("value")

    def va(self, url: str) -> None:
        self.manda("Page.navigate", self.nella(self.davanti), url=url)
        self.attende(url)

    def attende(self, url: str) -> None:
        fine = time.time() + 10
        while self.js("document.readyState + location.href") != "complete" + url and time.time() < fine:
            time.sleep(0.05)

    def apre_da(self, scheda: str, url: str) -> str:
        """Un link di quella pagina, aperto in un'altra scheda."""
        c_erano = list(self.schede)
        self.js(f"void open({json.dumps(url)})", scheda)
        while not (nate := [t for t in self.schede if t not in c_erano]):
            time.sleep(0.02)
        time.sleep(0.3)
        return nate[0]

    def preme(self, quale: str, scheda: str = "") -> None:
        """Un clic vero, col mouse."""
        x, y = self.js(f"(() => {{ const r = document.querySelector({json.dumps(quale)}).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }})()", scheda)
        for tipo in ("mousePressed", "mouseReleased"):
            self.manda("Input.dispatchMouseEvent", self.nella(scheda or self.davanti), type=tipo, x=x, y=y, button="left", clickCount=1)

    def tasto(self, nome: str, codice: int, testo: str = "") -> None:
        for tipo in ("keyDown" if testo else "rawKeyDown", "keyUp"):
            self.manda("Input.dispatchKeyEvent", self.nella(self.davanti), type=tipo, key=nome, windowsVirtualKeyCode=codice, **({"text": testo} if testo and tipo == "keyDown" else {}))

    def batte(self, testo: str, campo: str, scheda: str = "") -> None:
        self.js(f"document.querySelector({json.dumps(campo)}).focus()", scheda)
        self.manda("Input.insertText", self.nella(scheda or self.davanti), text=testo)


PAGINE = {
    "/pagamento": """<title>Saldo</title><h1>Saldo del viaggio</h1>
        <input aria-label="Campo A" autocomplete="cc-number" value="4111 1111 1111 1111"><input aria-label="CVV" value="123"><input aria-label="Campo C" autocomplete="one-time-code" value="482913">
        <input aria-label="PIN prenotazione"><input aria-label="Nome" value="Verdolini"><select aria-label="Mese" autocomplete="cc-exp-month"><option>01<option>02<option selected>03</select><button>Paga ora</button>""",
    "/codice": """<title>Codice</title><h1>Ti abbiamo mandato un SMS</h1><input aria-label="Codice" name="userOtp" value="482913"><input aria-label="Codice cliente" id="footprint" value="771204">
        <div>""" + "".join(f'<span><input aria-label="Cifra {n}" maxlength="1" value="{n + 2}" size="1"></span>' for n in range(1, 7)) + """</div><input aria-label="Piano" maxlength="1" value="3">
        <select aria-label="Mese" autocomplete="cc-exp-month"><option>Mese<option>01<option>02</select><select aria-label="Anno" autocomplete="cc-exp-year"><option value="" disabled selected>Scegli<option>27<option>28</select>""",
    "/modulo": """<title>Prenotazione</title><h1>Prenota un tavolo</h1><input aria-label="Citta"><input aria-label="Note"><button onclick="document.body.append('Passo due')">Avanti</button>
        <a href="/accesso" target="_blank" rel="opener">Entra col tuo account</a><button onclick="setTimeout(() => window.open('/accesso'), 900)">Entra con la banca</button>""",
    "/accesso": """<title>Accesso</title><h1>Accesso</h1><p>Conferma che sei tu per tornare alla prenotazione.</p><button onclick="window.close()">Conferma</button>""",
    "/accesso-lento": """<title>Accesso</title><h1>Accesso</h1><button onclick="window.close(); const t = Date.now(); while (Date.now() - t < 1200);">Conferma</button>""",
    "/accesso-premuto": """<title>Accesso</title><h1>Accesso</h1><button onmousedown="window.close(); const t = Date.now(); while (Date.now() - t < 1200);">Conferma</button>""",
    "/posta": """<title>Posta di Verdolini</title><h1>Posta</h1><input aria-label="Cerca nella posta" autofocus><button>Avanti</button><button onclick="document.body.append('Benvenuto')">Accedi</button>
        <script>toccata = 0; for (const t of ["pointerdown", "keydown", "input", "wheel"]) addEventListener(t, () => toccata++, true)</script>""",
    "/entra": """<title>Entra</title><h1>Entra</h1><input type="password" aria-label="Password"><textarea aria-label="Lettera"></textarea><button onclick="confirm('Sicuro?')">Elimina</button>""",
    "/robot": """<title>Controllo</title><h1>Verifica di essere umano</h1><button>Riprova</button>""",
    "/non-esiste": """<title>Pagina non trovata</title><h1>Pagina non trovata</h1><p>Forse l'indirizzo è cambiato.</p><a href="/modulo">Torna alla home</a>""",
    "/foto": """<title>Foto</title><h1>La tua foto</h1><input type="file" aria-label="Foto"><button onclick="window.open('/accesso')">Leggi le regole</button><button onclick="confirm('Sicuro?')">Elimina</button>
        <button onclick="confirm('Al posto di quella di adesso?') && document.querySelector('[type=file]').click()">Cambia</button>""",
    "/negozio": """<title>Negozio</title><meta name="viewport" content="width=device-width"><h1>Negozio</h1><input aria-label="Cerca"><button onclick="document.body.append('Aperto')">Menu</button><button onclick="window.open('/accesso')">Regole</button>""",
    "/tavolo": """<title>Tavolo</title><h1>Il tuo tavolo</h1><input aria-label="Citta"><button onclick="document.body.append('Tavolo prenotato')">Conferma</button>""",
    "/ferie": """<title>Ferie di Verdolini</title><h1>Ferie</h1><input aria-label="Dal"><button onclick="document.body.append('Ferie mandate')">Conferma</button>""",
    "/orologio": """<title>Orologio</title><h1>Orologio</h1><input aria-label="Ora"><input aria-label="Citta"><script>setTimeout(() => document.querySelectorAll('input')[1].value = 'Roma', 700);
        setInterval(() => { const o = document.querySelector('input'); o.value = Date.now(); o.dispatchEvent(new Event('input', { bubbles: true })); history.replaceState(null, '', '#' + o.value); }, 200)</script>""",
    "/risultati": """<title>Risultati</title><h1>Risultati</h1><script>setTimeout(() => location.reload(), 900)</script>""",
    "/attesa": """<title>Attesa</title><h1>Un attimo</h1><script>setTimeout(() => location.href = '/modulo', 900)</script>""",
    "/altro_sito": """<title>Dentro un altro sito</title><h1>Scrivici</h1><iframe src="//localhost:PORTA/modulo" width="500" height="200"></iframe>""",
    "/foglio": """<title>Foglio</title><h1>Foglio</h1><p></p><script>addEventListener('keydown', (e) => { document.querySelector('p').append(e.key); e.preventDefault(); })</script>""",
    "/articolo": """<title>Articolo</title><h1>Articolo</h1><p style="height: 5000px">Da leggere con calma.</p>""",
    "/fatto": """<title>Fatto</title><h1>Fatto</h1><button onclick="setTimeout(() => location.href = '/posta', 2500)">Invia</button>""",
    "/conto": """<title>Conto</title><h1>Conto</h1><button onclick="window.open('//localhost:PORTA/torna')">Entra col conto</button>""",
    "/torna": """<title>Torna</title><h1>Torna</h1><button onclick="opener.location.href = 'http://127.0.0.1:PORTA/posta'; setTimeout(() => window.close(), 50)">Conferma</button>""",
    "/svuota": """<title>Svuota</title><h1>Svuota</h1><button onclick="if (confirm('Svuoto la lista?')) location.href = '/posta'">Svuota tutto</button>""",
    "/cerca": """<title>Cerca</title><h1>Cerca</h1><iframe src="//localhost:PORTA/parole" width="500" height="200"></iframe>""",
    "/parole": """<title>Parole</title><form action="http://127.0.0.1:PORTA/posta" target="_top"><input aria-label="Parole"></form>""",
    "/disegno": """<title>Disegno</title><h1>Disegno</h1><script>fatto = 0; onbeforeunload = (e) => { if (fatto) e.preventDefault(); }</script>""",
}


class Sito(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):
        via = self.path.split("?")[0]
        corpo = PAGINE.get(via, "").replace("PORTA", str(self.server.server_port)).encode()
        self.send_response(200 if corpo and via != "/non-esiste" else 404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)


class Muto(list):
    """Nel pannello vero il motore non dice che una pagina ne ha aperta un'altra: lo sa solo la finestra di Jack."""
    def append(self, x): pass


def arriva(azione: str, a: dict) -> dict:
    if c := b._STATO.get("cdp_pannello"):
        c.nate = Muto()
    return b.esegui(azione, a)


def fai(che, /, **a) -> dict:
    """Un gesto chiesto dall'AI: il server ci mette sempre le parole della richiesta."""
    return arriva(f"browser_{che}", {"parole": [], **a} if che in ("apri", "clicca", "elementi", "leggi") else a)


def dal_server(chiesto: str):
    """Una richiesta nuova, dalle funzioni vere del server: al PC arriva anche quello che aggiunge lui. Ritorna come si usa uno strumento."""
    from app import ai_router, collegamento_pc

    async def chiedi(_utente, _pc, azione, a=None, attesa=0, **_):
        return await asyncio.to_thread(arriva if azione.startswith("browser_") else pc_schermo.esegui, azione, dict(a or {}))

    async def si(*a, **k): return ""
    async def niente(*a, **k): return None
    ai_router._conferma_messaggio, collegamento_pc.consenti, collegamento_pc.chiedi = si, niente, chiedi
    stato = {"username": "marta", "conv_id": "A", "chi": insieme.Chi(chat="A"), "modo": "auto", "messages": [], "media": [], "passi": [], "prefs": {}, "chiesto": chiesto, "user_message": chiesto, "sul_pc": True,
             "quaderno": ragionamento.Quaderno(chiesto), "pc_utente": [{"id": "pc1", "nome": "PC1", "acceso": True, "versione": "24", "sistema": "Windows"}], "luogo_pc": {"pc": "pc1", "tipo": "sessione"},
             "chieste": frozenset(), "chieste_pc": frozenset({"apri"}), "nomi_attivi": set()}
    return lambda strumento, **a: asyncio.run(ai_router._esegui_schermo(stato, strumento, {"mano": 1, **a}))


def si_puo_rifare(r: dict) -> bool:
    """Dopo aver guardato, lo stesso gesto e' quello giusto: il server non deve dire «hai gia' provato»."""
    q = ragionamento.Quaderno("clicca Accedi")
    return bool(q.registra("pc_browser_clicca", {"nome": "Accedi"}, f"Errore: {r['errore']}")) and not q.gia_fallito("pc_browser_clicca", {"nome": "Accedi"})


def nuova_richiesta() -> None:
    """L'utente scrive di nuovo: il server lo dice al PC prima di tutto il resto."""
    assert pc_schermo.esegui("schermo_nuova", {})["ok"]


def da_capo(*sorda) -> None:
    """Come appena acceso: nessuna mano, nessuna scheda."""
    f.sorda = ()
    for m in list(b._MANI.values()):
        b._lascia(m)
    for t in list(f.schede):
        f.chiudi(t)
    f.sorda, f.scrive = sorda, False
    f.chieste.clear()


def carte_e_codici() -> None:
    f.apri(sito + "/pagamento")
    r = fai("elementi")["testo"]
    ver(not any(x in r for x in ("4111", "123»", "482913", "«03»")) and r.count(p.NASCOSTO) == 4 and "Verdolini" in r, "pagina vera: numero, CVV, codice per SMS e scadenza non arrivano all'AI", r)
    f.va(sito + "/codice")
    r = fai("elementi")["testo"]
    ver(all(x in r for x in (f"Codice (contiene «{p.NASCOSTO}»)", f"Cifra 1 (contiene «{p.NASCOSTO}»)", f"Cifra 6 (contiene «{p.NASCOSTO}»)", "Codice cliente (contiene «771204»)", "Piano (contiene «3»)")),
        "il codice per SMS si riconosce dal nome che il campo ha nella pagina, e dalle caselle da una cifra in fila", r)
    ver("Mese (contiene «Mese») (si sceglie tra: 01, 02)" in r and "Anno (contiene «Scegli»)" in r, "un menu della carta ancora da scegliere si vede che e' da scegliere", r)
    fai("scrivi", nome="Mese", testo="02")
    r = fai("elementi")["testo"]
    ver(f"Mese (contiene «{p.NASCOSTO}»)" in r and f.js("document.querySelector('[aria-label=Mese]').value") == "02", "e scelto si nasconde", r)
    f.va(sito + "/pagamento")
    fai("elementi")
    r = fai("scrivi", nome="PIN prenotazione", testo="4821")
    ver(r["ok"] and f.js("document.querySelector('[aria-label^=PIN]').value") == "4821" and "4821" not in r["testo"] and r["riscontro"]["effetto"] == "cambiato", "un PIN detto in chat lo scrive ancora, e vede che c'e'", r)
    vista, vera = [], b._fotografa
    sfocati = "[...document.querySelectorAll('input,select')].filter((e) => getComputedStyle(e).filter.includes('blur')).map((e) => e.getAttribute('aria-label')).join()"
    b._fotografa = lambda m: vista.append(f.js(sfocati)) or vera(m)
    try:
        r = fai("guarda")
    finally:
        b._fotografa = vera
    ver(r.get("immagine") and vista == ["Campo A,CVV,Campo C,PIN prenotazione,Mese"] and not f.js(sfocati), "nella foto sono sfocati, e dopo tornano come prima", (vista, str(r)[:200]))


GESTI = (("tasti", {"tasti": "invio"}), ("clicca", {"nome": "Avanti"}), ("scrivi", {"testo": "Lisbona"}), ("clicca", {"x": 40, "y": 40}), ("scorri", {"direzione": "giu"}))


def chiusa_a_meta_lavoro() -> None:
    posta = f.apri(sito + "/posta")
    fai("apri", url=sito + "/modulo")
    f.chiudi(f.davanti)
    dette = [fai(che, **a) for che, a in GESTI]
    ver(f.davanti == posta and f.js("toccata") == 0 and not any(r["ok"] for r in dette) and all("non c'è più" in r["errore"] and si_puo_rifare(r) for r in dette),
        "chiusa la scheda di Jack, i suoi gesti non vanno in quella dell'utente", (f.js("toccata"), dette))
    r = fai("elementi")
    ver(r["ok"] and "Posta di Verdolini" in r["testo"] and fai("clicca", nome="Accedi")["ok"] and "Benvenuto" in f.js("document.body.innerText"), "se ci vuole lavorare prima la guarda, e poi puo'", r)
    da_capo()
    f.apri(sito + "/posta")
    fai("apri", url=sito + "/modulo")
    f.chiudi(f.davanti)
    r, poi = fai("elementi"), fai("leggi")
    ver(not r["ok"] and "Non ho toccato niente" in r["errore"] and poi["ok"] and "Posta di Verdolini" in poi["testo"], "la prima volta lo dice anche a chi voleva solo guardare", (r, poi))
    da_capo()
    fai("apri", url=sito + "/modulo")
    f.chiudi(f.davanti)
    r, poi = fai("clicca", nome="Avanti"), fai("elementi")
    ver(not r["ok"] and not poi["ok"] and "pc_browser_apri" in poi["errore"] and fai("apri", url=sito + "/modulo")["ok"], "senza altre schede: si riapre", (r, poi))


def chiusa_fra_due_richieste() -> None:
    f.apri(sito + "/posta")
    r = fai("clicca", nome="Accedi")
    ver(r["ok"] and "Benvenuto" in f.js("document.body.innerText"), "«clicca Accedi» come prima cosa va nella scheda che l'utente ha davanti", r)
    fai("apri", url=sito + "/modulo")
    f.chiudi(f.davanti)
    nuova_richiesta()
    f.js("location.reload()")
    r = fai("clicca", nome="Accedi")
    ver(r["ok"] and "Benvenuto" in f.js("document.body.innerText"), "e anche se quella di Jack l'ha chiusa prima di chiederlo", r)


def conferma_detta_in_chat() -> None:
    """Prima di un pulsante che manda o conferma il server legge la pagina per conto suo: non e' l'utente che chiede di guardare quella che ha davanti."""
    def prenota() -> tuple:
        da_capo()
        sua, usa = f.apri(sito + "/ferie"), dal_server("Prenota un tavolo a Lisbona")
        usa("pc_browser_apri", url=sito + "/tavolo")
        usa("pc_browser_scrivi", nome="Citta", testo="Lisbona")
        return usa, sua, f.davanti
    testo = "document.body.innerText"
    _usa, sua, mia = prenota()
    f.davanti = sua
    r = dal_server("sì, conferma")("pc_browser_clicca", nome="Conferma")
    ver("Tavolo prenotato" in f.js(testo, mia) and "mandate" not in f.js(testo, sua) and f.davanti == mia, "«sì, conferma»: conferma il tavolo, non le ferie che l'utente ha davanti", (r, f.js(testo, mia), f.js(testo, sua)))
    _usa, sua, mia = prenota()
    f.davanti = sua
    nuova_richiesta()
    letta, r = arriva("browser_leggi", {"mano": 1}), fai("clicca", nome="Conferma")
    ver("Tavolo" in letta["testo"] and "Tavolo prenotato" in f.js(testo, mia) and "mandate" not in f.js(testo, sua), "e anche con un server di prima, che di quella lettura non dice il perche'", (letta, r))
    usa, sua, mia = prenota()
    f.chiudi(mia)
    dette = [usa("pc_browser_clicca", nome="Conferma") for _ in range(2)]
    ver(all("non c'è più" in r for r in dette) and "mandate" not in f.js(testo, sua), "chiusa la scheda di Jack, nemmeno il secondo «Conferma» va in quella dell'utente", dette)
    r = [usa("pc_browser_elementi"), usa("pc_browser_clicca", nome="Conferma")]
    ver("Ferie di Verdolini" in r[0] and "Ferie mandate" in f.js(testo, sua), "se invece vuole proprio quella, prima la guarda", r)


def accesso_che_si_chiude() -> None:
    for quale, come in (("", "da sola"), ("-lento", "mentre sta ancora lavorando"), ("-premuto", "gia' quando si preme")):
        fai("apri", url=sito + "/modulo")
        f.js(f"document.querySelector('a').href = '/accesso{quale}'", f.davanti)
        r = fai("clicca", nome="Entra col tuo account")
        ver("«Accesso»" in r["testo"] and len(f.schede) == 2, "un clic che apre una scheda: si va avanti li'", r)
        dal = time.time()
        r = fai("clicca", nome="Conferma")
        ci_mette = time.time() - dal
        ver(r["ok"] and "sei tornato a quella di prima" in r["testo"] and "Prenotazione" in r["testo"] and ci_mette < 7 and fai("scrivi", nome="Citta", testo="Lisbona")["ok"], f"si chiude {come}: si torna alla pagina di prima, senza errori e senza aspettare per niente ({ci_mette:.1f}s)", r)

    class Muto:   # chiesto un istante prima che la scheda si chiuda: il browser non risponde piu'
        async def send(self, _testo: str) -> None: ...

        def __aiter__(self): return self

        async def __anext__(self): await asyncio.sleep(60)

    async def in_volo() -> tuple:
        cdp = b._Cdp(Muto())
        sua, altra = (asyncio.ensure_future(cdp.manda("Runtime.evaluate", {}, x, 20)) for x in ("sua", "altra"))
        await asyncio.sleep(0.05)
        cdp._racconta("Target.detachedFromTarget", {"sessionId": "sua"}, "")
        await asyncio.wait([sua, altra], timeout=1)
        esito = (sua.done() and isinstance(sua.exception(), b.ErroreBrowser), altra.done())
        for x in (altra, sua, cdp.lettore):
            x.cancel()
        return esito
    r = asyncio.run(in_volo())
    ver(r == (True, False), "quello che si era chiesto a una scheda appena chiusa non si aspetta piu', e alle altre si' ", r)


def quella_che_ha_davanti() -> None:
    fai("apri", url=sito + "/modulo")
    fai("scrivi", nome="Citta", testo="Lisbona")
    mia, sua = f.davanti, f.apri(sito + "/posta")
    r = fai("elementi")
    ver("Prenotazione" in r["testo"].split("\n")[0], "a meta' richiesta resta nella sua scheda, anche se l'utente intanto ne guarda un'altra", r)
    nuova_richiesta()
    r = fai("elementi")
    testa, nota = r["testo"].split("\n")[:2]
    ver("Posta di Verdolini" in testa and "«Prenotazione»" in nota and "pc_browser_apri" in nota and "/modulo" in nota and f.davanti == sua, "«e questa?»: legge quella che l'utente ha davanti adesso, e sa qual era quella di prima", r)
    r = fai("elementi")
    ver("Posta di Verdolini" in r["testo"] and "Prenotazione" not in r["testo"], "la nota si dice una volta sola", r)
    r = fai("tasti", tasti="indietro")
    ver(r["ok"] and "Prenotazione" in r["testo"] and "Lisbona" in r["testo"] and f.davanti == mia and sua in f.schede, "«indietro» dove non c'e' niente prima: torna alla sua, com'era, e quella dell'utente resta aperta", r)
    f.davanti = sua
    nuova_richiesta()
    r = fai("clicca", nome="Avanti")
    ver(r["ok"] and f.davanti == mia and "Passo due" in f.js("document.body.innerText", mia) and f.js("toccata", sua) == 0, "«continua»: il clic resta nella scheda di prima, che torna davanti", r)
    f.davanti = sua
    nuova_richiesta()
    r = fai("guarda")
    ver(r.get("immagine") and "«Prenotazione»" in r.get("nota", ""), "anche la foto e' di quella che ha davanti, e la nota arriva", {**r, "immagine": ""})
    f.davanti = mia
    nuova_richiesta()
    r = fai("leggi")
    ver("Prenotazione" in r["testo"].split("\n")[0] and "«Posta di Verdolini»" in r["testo"].split("\n")[1], "tornato lui sulla prima, si legge la prima", r)
    r = fai("apri", url=sito + "/accesso")
    ver(r["ok"] and "«Accesso»" in r["testo"] and f.schede == [mia, sua], "e quella resta di Jack: il sito nuovo si apre li'", (r, f.schede))


def un_gesto_detto_subito() -> None:
    """Ha cambiato scheda e scrive «scorri», «ricarica», «clicca Accedi»: parla di quella che ha davanti, e Jack non gliene mette davanti un'altra."""
    fai("apri", url=sito + "/modulo")
    fai("scrivi", nome="Citta", testo="Lisbona")
    mia, sua = f.davanti, f.apri(sito + "/articolo")
    for che, a, fatto in (("scorri", {}, "scrollY > 300"), ("tasti", {"tasti": "pagina giu"}, "scrollY > 300"), ("tasti", {"tasti": "ricarica"}, "!window.segno"), ("tasti", {"tasti": "F5"}, "!window.segno"),
                          ("aspetta", {"testo": "con calma", "secondi": 2}, "document.title == 'Articolo'")):
        for x in (mia, sua):
            f.js("scrollTo(0, 0); window.segno = 1", x)
        nuova_richiesta()
        r = fai(che, **a)
        fine = time.time() + 3
        while not f.js(fatto, sua) and time.time() < fine:
            time.sleep(0.05)
        ver(r["ok"] and f.davanti == sua and f.js(fatto, sua) and f.js("window.segno", mia) == 1 and "Articolo" in r["testo"].split("\n")[0] and "«Prenotazione»" in r["testo"],
            f"«{a.get('tasti') or che}» vale per la pagina che l'utente ha davanti", (r, f.davanti == sua))
        fai("apri", url=sito + "/modulo")
        f.davanti = sua
    sua = f.apri(sito + "/posta")
    for che, a in (("clicca", {"nome": "Accedi"}), ("clicca", {"nome": "Accedi", "numero": 2}), ("scrivi", {"nome": "Cerca nella posta", "testo": "bolletta"}), ("copia", {"nome": "Accedi"})):
        nuova_richiesta()
        r = fai(che, **a)
        ver(not r["ok"] and f"non c'è «{a['nome']}»" in r["errore"] and "«Posta di Verdolini»" in r["errore"] and "pc_browser_elementi" in r["errore"] and si_puo_rifare(r) and f.davanti == sua and f.js("toccata", sua) == 0,
            f"{che} «{a['nome']}», che nella scheda di Jack non c'e': non tocca niente, non la mette davanti e dice dov'e' l'utente", (r, f.davanti == sua))
    r = [fai("elementi"), fai("clicca", nome="Accedi")]
    ver("Posta di Verdolini" in r[0]["testo"] and r[1]["ok"] and "Benvenuto" in f.js("document.body.innerText", sua), "la guarda, e clicca li'", r)
    fai("apri", url=sito + "/entra")
    fai("clicca", nome="Elimina")
    f.davanti = sua
    nuova_richiesta()
    r = [fai("clicca", nome="Accedi"), f.davanti == sua, fai("clicca", nome="Annulla")]
    ver(not r[0]["ok"] and "«Posta di Verdolini»" in r[0]["errore"] and r[1] and r[2]["ok"] and "ho risposto Annulla" in r[2]["testo"] and f.davanti == mia, "se la sua pagina aspetta una risposta, «Annulla» e' per lei e «Accedi» no", r)
    elenco = fai("elementi")["testo"]
    for che, a, bene in (("clicca", {"nome": "Elimina subito", "numero": 3}, True), ("clicca", {"numero": 3}, True), ("clicca", {"x": 5, "y": 5, "nome": "lo sfondo"}, True), ("clicca", {"nome": "Invia", "confermato": True}, False)):
        f.davanti = sua
        nuova_richiesta()
        r = fai(che, **a)
        if bene and "numero" in a:
            fai("clicca", nome="Annulla")
        ver(r["ok"] is bene and f.davanti == mia and "«Posta di Verdolini»" not in str(r), f"{a}: resta nella scheda di Jack", (r, elenco))


def indietro_e_della_pagina() -> None:
    dove = lambda x: f.js("location.pathname", x)  # noqa: E731
    lunga = "/modulo?viaggio=" + "lisbona" * 30
    for che, indirizzo in (("«e questa? torna indietro»", "/modulo"), ("con un indirizzo lungo", lunga)):
        da_capo()
        fai("apri", url=sito + indirizzo)
        fai("scrivi", nome="Citta", testo="Lisbona")
        mia, sua = f.davanti, f.apri(sito + "/ferie")
        f.va(sito + "/posta")
        nuova_richiesta()
        letta = fai("elementi")
        r = fai("tasti", tasti="indietro")
        ver(r["ok"] and "Ferie di Verdolini" in r["testo"] and f.davanti == sua and dove(sua) == "/ferie", f"{che}: indietro nella pagina dell'utente, e non nella scheda di prima", (r, dove(sua)))
        detto = next(p for p in letta["testo"].split("\n")[1].split() if p.startswith("http"))
        f.js("window.segno = 1", mia)
        for scritto in (detto, detto + "/"):
            r = fai("apri", url=scritto)
            ver(r["ok"] and "com'era" in r["testo"] and "Lisbona" in r["testo"] and f.davanti == mia and f.js("window.segno", mia) == 1 and f.schede == [mia, sua], "con l'indirizzo che gli e' stato detto torna alla sua, senza ricaricarla", (scritto, r))
            f.davanti = sua
            nuova_richiesta()
            fai("elementi")
    ver(b._pari("treni-verdolini.test/orari") == b._pari("https://www.treni-verdolini.test/orari/") != b._pari("https://treni-verdolini.test/orari#oggi"), "anche se l'AI lo scrive senza «https://www.»")
    r = fai("apri", url=sito + "/tavolo")
    ver(r["ok"] and dove(mia) == "/tavolo" and f.schede == [mia, sua], "un altro indirizzo si apre davvero, sempre li'", (r, dove(mia)))
    r = fai("apri", url=detto)
    ver(r["ok"] and dove(mia) == "/modulo" and "com'era" not in r["testo"] and "Lisbona" not in r["testo"], "e poi quello di prima e' una pagina nuova", r)
    f.js("window.segno = 1", mia)
    nuova_richiesta()
    r = fai("apri", url=detto)
    ver(r["ok"] and "com'era" not in r["testo"] and not f.js("window.segno", mia) and f.schede == [mia, sua], "in un'altra richiesta quell'indirizzo vuol dire aprirlo da capo", r)
    f.davanti = sua
    f.va(sito + "/posta")
    nuova_richiesta()
    r = fai("tasti", tasti="indietro")
    ver(r["ok"] and "Ferie di Verdolini" in r["testo"].split("\n")[0] and "«Prenotazione»" in r["testo"] and f.davanti == sua and dove(mia) == "/modulo", "anche detto come prima cosa", r)
    f.va(sito + "/modulo")
    r = [fai("elementi"), fai("clicca", nome="Entra col tuo account")]
    nata = f.davanti
    f.va(sito + "/posta")
    r.append(fai("tasti", tasti="indietro"))
    ver("«Accesso»" in r[2]["testo"] and f.davanti == nata and dove(nata) == "/accesso" and f.schede == [mia, sua, nata], "in una scheda nata da un clic: prima le sue pagine", (r[2], f.schede))
    r.append(fai("tasti", tasti="indietro"))
    ver("sei tornato a quella di prima" in r[3]["testo"] and f.davanti == sua and f.schede == [mia, sua], "poi quella del clic, e la nata non resta li'", (r[3], f.schede))


def dopo_che_l_ha_usata() -> None:
    def poi(da: str, gesto, *prima) -> tuple:
        da_capo()
        fai("apri", url=sito + da)
        mia = f.davanti
        gesto()
        nuova_richiesta()
        for che, a in prima:
            fai(che, **a)
        return mia, fai("apri", url=sito + "/accesso")
    mia, r = poi("/modulo", lambda: None, ("clicca", {"nome": "Avanti"}))
    ver(r["ok"] and "«Accesso»" in r["testo"] and f.schede == [mia], "se l'utente non l'ha toccata il sito nuovo si apre li', e le schede non si ammucchiano", r)
    ha_scritto = "document.querySelector('[aria-label=Note]').value == 'Ciao Verdolini'"
    for che, da, gesto, resta in (("ci ha scritto", "/modulo", lambda: f.batte("Ciao Verdolini", "[aria-label=Note]"), ha_scritto),
                                  ("ci ha messo una password", "/entra", lambda: f.batte("segreta", "[type=password]"), "document.querySelector('[type=password]').value == 'segreta'"),
                                  ("ci ha cliccato", "/modulo", lambda: f.preme("button"), "document.body.innerText.includes('Passo due')"),
                                  ("ci ha scritto, e non e' un campo", "/foglio", lambda: f.tasto("a", 65, "a"), "document.querySelector('p').innerText == 'a'"),
                                  ("e' andato altrove", "/modulo", lambda: f.va(sito + "/posta"), "location.pathname == '/posta'"),
                                  ("ha una domanda a cui rispondere", "/entra", lambda: (f.js("void setTimeout(() => document.querySelector('button').click())"), time.sleep(0.5)), ""),
                                  ("ci sta facendo qualcosa che il sito non vuole perdere", "/disegno", lambda: f.js("fatto = 1"), "fatto == 1")):
        for prima in ((), (("elementi", {}),)):
            mia, r = poi(da, gesto, *prima)
            ver(r["ok"] and "«Accesso»" in r["testo"] and len(f.schede) == 2 and f.davanti != mia and (not resta or f.js(resta, mia)),
                f"nella scheda di Jack l'utente {che}{', e prima di aprire Jack la guarda' if prima else ''}: resta com'e', e il sito nuovo va in un'altra", (r, f.schede))
            if not resta:
                f.manda("Page.handleJavaScriptDialog", f.nella(mia), accept=False)
    mia, r = poi("/modulo", lambda: f.batte("Ciao Verdolini", "[aria-label=Note]"), ("scrivi", {"nome": "Citta", "testo": "Lisbona"}), ("clicca", {"nome": "Avanti"}))
    ver(len(f.schede) == 2 and f.js(ha_scritto, mia), "e anche se prima di aprire Jack ci ha scritto e cliccato", (r, f.schede))
    # (un attimo vero: qui sotto si scrivono quattordici lettere in un centesimo di secondo, e una macchina veloce le finiva insieme al gesto di Jack)
    mia, r = poi("/modulo", lambda: (f.batte("Ciao Verdolini", "[aria-label=Note]"), time.sleep(0.06)), ("scorri", {"direzione": "giu"}))
    ver(len(f.schede) == 2 and f.js(ha_scritto, mia), "un gesto di Jack subito dopo non si prende quello che ha scritto l'utente un attimo prima", (r, f.schede))
    mia, r = poi("/entra", lambda: None, ("clicca", {"nome": "Elimina"}))
    ver(r["ok"] and f.schede == [mia], "la domanda aperta da un clic di Jack non e' dell'utente", (r, f.schede))
    da_capo()
    fai("apri", url=sito + "/altro_sito")
    mia = f.davanti
    dentro = next(t["targetId"] for t in f.manda("Target.getTargets")["targetInfos"] if t["type"] == "iframe")
    f.batte("Ciao Verdolini", "[aria-label=Note]", dentro)
    nuova_richiesta()
    r = fai("apri", url=sito + "/accesso")
    ver(len(f.schede) == 2 and f.js(ha_scritto, dentro), "vale anche per quello che scrive in un riquadro di un altro sito", (r, f.schede))
    da_capo()
    fai("apri", url=sito + "/modulo", mano=1)
    mia = f.davanti
    fai("apri", url=sito + "/modulo", mano=2)
    f.batte("Ciao Verdolini", "[aria-label=Note]", mia)
    r = fai("apri", url=sito + "/accesso", mano=1), fai("apri", url=sito + "/posta", mano=2)
    ver(len(f.schede) == 3 and f.js(ha_scritto, mia), "e con due mani al lavoro, anche a meta' richiesta: resta la sua, l'altra si riusa", (r, f.schede))
    da_capo()
    fai("apri", url=sito + "/modulo")
    mia = f.davanti
    f.batte("Ciao Verdolini", "[aria-label=Note]")
    sua = f.apri(sito + "/posta")
    nuova_richiesta()
    for che, a in (("elementi", {}), ("tasti", {"tasti": "indietro"}), ("apri", {"url": sito + "/accesso"})):
        fai(che, **a)
    ver(len(f.schede) == 3 and f.js(ha_scritto, mia) and f.js("location.pathname", sua) == "/posta", "guardata quella dell'utente e tornato alla sua: nemmeno adesso gliela porta via", f.schede)
    da_capo()
    fai("apri", url=sito + "/entra")
    mia, lunga = f.davanti, "Gentile Verdolini, " * 10
    f.batte(lunga, "textarea")
    fai("elementi")
    f.batte("e grazie", "textarea")
    nuova_richiesta()
    ver(fai("apri", url=sito + "/accesso")["ok"] and f.js("document.querySelector('textarea').value", mia) == lunga + "e grazie", "anche se ha continuato una lettera lunga, dove l'inizio e' uguale a prima", f.schede)
    da_capo()
    fai("apri", url=sito + "/modulo")
    f.batte("Ciao", "[aria-label=Note]")
    nuova_richiesta()
    r = fai("chiudi")
    ver(r["ok"] and len(f.schede) == 1 and "lasciata aperta" in r["testo"], "e «chiudi» non gliela chiude", r)
    da_capo()
    fai("apri", url=sito + "/modulo")
    f.batte("Ciao", "[aria-label=Note]")
    nuova_richiesta()
    fai("elementi")
    r = fai("chiudi")
    ver(len(f.schede) == 1 and "lasciata aperta" in r["testo"], "nemmeno se prima la guarda", r)


def chiude_solo_le_sue() -> None:
    """«Chiudi questa», «chiudi la pagina che avevi aperto»: si chiude quella di Jack, e si dice sempre quale."""
    fai("apri", url=sito + "/modulo")
    mia, sua = f.davanti, f.apri(sito + "/posta")
    nuova_richiesta()
    r = fai("chiudi")
    ver(f.schede == [sua] and "Chiusa «Prenotazione»" in r["testo"] and "«Posta di Verdolini», la usa l'utente" in r["testo"], "detto davanti alla pagina dell'utente chiude la sua, e dice quale delle due", (r, f.schede))
    nuova_richiesta()
    r = fai("chiudi")
    ver(f.schede == [sua] and r["testo"].startswith("NON CHIUSO: «Posta di Verdolini»") and "rifai" not in r["testo"], "se non ne ha aperte, non ne chiude", r)
    fai("apri", url=sito + "/modulo")
    f.davanti = sua
    nuova_richiesta()
    fai("elementi")
    quaderno, r = ragionamento.Quaderno("chiudi la pagina che avevi aperto"), fai("chiudi")
    non_fatto = quaderno.registra("pc_browser_chiudi", {"mano": 1}, r["testo"])
    ver(len(f.schede) == 2 and r["testo"].startswith("NON CHIUSO: «Posta di Verdolini»") and "«Prenotazione», c'è ancora" in r["testo"] and non_fatto and not quaderno.gia_fallito("pc_browser_chiudi", {"mano": 1}),
        "se prima guarda quella dell'utente: non la chiude, il server lo conta non fatto, e Jack sa come chiudere la sua", (r, non_fatto))
    r = fai("chiudi")
    ver(f.schede == [sua] and f.davanti == sua and "Chiusa «Prenotazione»" in r["testo"], "e la chiude", (r, f.schede))
    for che, gesto, indietro, restano, detto in (("non l'ha toccata nessuno", lambda mia, nata: None, False, [], "Chiusa «Accesso»"), ("l'utente e' tornato in quella di prima e ci ha scritto", lambda mia, nata: f.batte("Ciao", "[aria-label=Note]", mia), False, ["/modulo"], "Chiusa «Accesso»"),
                                                 ("l'utente ci ha scritto, e Jack torna indietro", lambda mia, nata: f.tasto("a", 65, "a"), True, ["/modulo", "/accesso"], "l'altra la usa l'utente")):
        da_capo()
        fai("apri", url=sito + "/modulo")
        mia = f.davanti
        fai("clicca", nome="Entra col tuo account")
        gesto(mia, f.davanti)
        r = fai("tasti", tasti="indietro") if indietro else fai("chiudi")
        ver([f.js("location.pathname", x) for x in f.schede] == restano and detto in r["testo"], f"una scheda nata da un clic: {che}", (r, f.schede))


def cambia_da_sola() -> None:
    """Un orologio, un campo che si riempie tardi, una pagina che si ricarica o va avanti da sola: non l'ha usata nessuno."""
    for pagina in ("/orologio", "/risultati", "/attesa"):
        da_capo()
        fai("apri", url=sito + pagina)
        for guarda in (False, True):
            time.sleep(1.5)
            nuova_richiesta()
            if guarda:
                fai("elementi")
            r = fai("apri", url=sito + pagina)
        time.sleep(1.5)
        nuova_richiesta()
        quante, poi = len(f.schede), fai("chiudi")
        ver(r["ok"] and quante == 1 and not f.schede, f"{pagina} cambia da sola: ogni sito nuovo si apre li', e «chiudi» la chiude", (quante, f.schede, poi))


def nessuno_l_ha_usata() -> None:
    """Quello che nasce da un gesto di Jack e' di Jack, anche se succede dopo o altrove; e chi legge soltanto non ha usato niente."""
    foto = pathlib.Path(os.environ["JACK_PC_DATI"]) / "gatto.png"
    foto.write_bytes(b"x")

    def legge() -> None:
        largo = f.js("innerWidth")
        for tipo, y in (("mousePressed", 40), ("mouseMoved", 120), ("mouseReleased", 120)):   # la barra di scorrimento
            f.manda("Input.dispatchMouseEvent", f.nella(f.davanti), type=tipo, x=largo - 5, y=y, button="left", clickCount=1, buttons=int(tipo != "mouseReleased"))
        for nome, codice in (("ArrowDown", 40), ("PageDown", 34)):
            f.tasto(nome, codice)
        f.manda("Input.dispatchMouseEvent", f.nella(f.davanti), type="mouseWheel", x=100, y=100, deltaX=0, deltaY=300)
        fine = time.time() + 5
        while f.js("scrollY") < 300 and time.time() < fine:
            time.sleep(0.05)
        ver(f.js("scrollY") >= 300, "l'utente e' andato piu' giu' nella pagina", f.js("scrollY"))
    for che, da, gesti in (("ha messo un file nella pagina", "/foto", (("scrivi", {"nome": "Foto", "file": str(foto), "confermato": True}),)),
                           ("ha premuto Invia, e la pagina va avanti dopo due secondi", "/fatto", (("clicca", {"nome": "Invia"}),)),
                           ("e' entrato da una finestra di accesso", "/conto", (("clicca", {"nome": "Entra col conto"}), ("clicca", {"nome": "Conferma"}))),
                           ("ha risposto OK a una domanda", "/svuota", (("clicca", {"nome": "Svuota tutto"}), ("clicca", {"nome": "OK"}))),
                           ("ha premuto Invio in un riquadro", "/cerca", (("scrivi", {"nome": "Parole", "testo": "Lisbona"}), ("tasti", {"tasti": "invio"}))),
                           ("l'ha solo aperta, e l'utente l'ha letta", "/articolo", ())):
        da_capo()
        fai("apri", url=sito + da)
        mia, r = f.davanti, [fai(gesto, **a) for gesto, a in gesti] or legge()
        if da not in ("/foto", "/articolo"):
            f.attende(sito + "/posta" + "?" * (da == "/cerca"))
        nuova_richiesta()
        arrivata, poi = f.js("location.pathname", mia), fai("apri", url=sito + "/accesso")
        ver(poi["ok"] and f.schede == [mia] and arrivata in (da, "/posta"), f"Jack {che}: il sito dopo si apre li'", (arrivata, f.schede, r))


def le_schede_non_si_ammucchiano() -> None:
    """Guardare una pagina dell'utente e poi aprire un sito: sempre nella stessa scheda di Jack."""
    sua, quante = f.apri(sito + "/posta"), []
    for un_altra_richiesta in (False, True, False, True):
        f.davanti = sua
        nuova_richiesta()
        letta = fai("leggi")
        if un_altra_richiesta:
            nuova_richiesta()
        r = fai("apri", url=sito + "/accesso")
        quante.append(len(f.schede))
    ver(quante == [2, 2, 2, 2] and "Posta di Verdolini" in letta["testo"] and "«Accesso»" in r["testo"] and f.davanti != sua, "guarda la pagina dell'utente e poi apre un sito, quattro volte: la scheda di Jack e' una", (quante, r))
    mia = f.davanti
    f.chiudi(sua)
    for a_meta in (False, True):
        sua = f.apri(sito + "/posta")
        nuova_richiesta()
        fai("elementi")
        f.chiudi(sua)
        dette = [] if a_meta else [nuova_richiesta()]
        if a_meta:
            dette = [fai("clicca", nome="Accedi")]
        r = fai("apri", url=sito + "/modulo")
        ver(r["ok"] and f.schede == [mia] and (not a_meta or "non c'è più" in dette[0]["errore"]), f"e se l'utente ha chiuso la pagina che gli aveva fatto guardare{', a meta richiesta' if a_meta else ''}", (dette, r, f.schede))
    f.chiudi(f.apri(sito + "/posta"))
    sua = f.apri(sito + "/posta")
    nuova_richiesta()
    fai("elementi")
    f.chiudi(sua)
    nuova_richiesta()
    r = fai("leggi")
    ver("Prenotazione" in r["testo"].split("\n")[0] and f.davanti == mia and not b._MANI["A/m1"].get("dell_utente"), "chiusa la sua, davanti resta quella di Jack: la riconosce", r)
    una, due = f.apri(sito + "/posta"), f.apri(sito + "/ferie")
    for x in (una, due, una, mia, due):
        f.davanti = x
        nuova_richiesta()
        fai("elementi")
    r = fai("apri", url=sito + "/accesso")
    ver(f.schede == [mia, una, due] and [f.js("location.pathname", x) for x in f.schede] == ["/accesso", "/posta", "/ferie"], "e girando fra due pagine dell'utente", (r, f.schede))


def di_chi_e_la_scheda_nata() -> None:
    fai("apri", url=sito + "/modulo")
    mia = f.davanti
    sua = f.apre_da(mia, sito + "/posta")
    r = fai("clicca", nome="Avanti")
    ver(r["ok"] and "Passo due" in f.js("document.body.innerText", mia) and "Posta" not in r["testo"], "un link aperto dall'utente dalla pagina di Jack: Jack resta nella sua", r)
    r = fai("clicca", nome="Entra con la banca")
    ver("«Accesso»" in r["testo"] and len(f.schede) == 3, "una scheda aperta dal clic di Jack, anche dopo un secondo: si va avanti li'", r)
    r = fai("tasti", tasti="indietro")
    ver("ho chiuso la scheda" in r["testo"] and set(f.schede) == {mia, sua}, "«indietro» chiude quella, non quella dell'utente", (r, f.schede))
    fai("chiudi")
    ver(f.schede == [sua], "e alla fine nemmeno", f.schede)
    da_capo()
    sua = f.apri(sito + "/modulo")
    fai("clicca", nome="Entra col tuo account")
    fai("apri", url=sito + "/posta")
    ver(len(f.schede) == 2, "partito dalla scheda dell'utente, il clic di Jack ne apre una: e' di Jack, e la riusa", f.schede)
    r = fai("chiudi")
    ver(r["ok"] and f.schede == [sua] and not b._MANI, "la chiude, e quella dell'utente resta", (r, f.schede))
    da_capo()
    fai("apri", url=sito + "/modulo")
    mia, m = f.davanti, b._MANI["A/m1"]
    m["guidata"] = True
    segno = b._DOVE.set("pannello")
    segni = b._segna(m)
    sua = f.apre_da(mia, sito + "/accesso")
    seguita = b._segue_scheda(m, segni["nate"])
    b._DOVE.reset(segno)
    m["guidata"] = False
    r = fai("tasti", tasti="indietro")
    ver(seguita and f.schede == [mia, sua] and f.davanti == mia and "rimasta aperta" in r["testo"] and "Prenotazione" in r["testo"], "aperta dall'utente seguendo la guida: Jack la segue ma non la chiude", (r, f.schede))
    r = fai("chiudi")
    ver(f.schede == [mia, sua] and "lasciata aperta" in r["testo"], "e nemmeno quella da cui l'ha aperta", (r, f.schede))


def i_siti_che_non_vanno() -> None:
    """«Entra nel sito di Verdolini Forniture e dimmi com'e'» (31/12/2026): il primo non si apre, il secondo vuole sapere se sei un robot, il terzo va bene. I primi due restavano li'."""
    rotto, muro, buono, finita = "http://127.0.0.1:9/", sito + "/robot", sito + "/modulo", lambda: pc_schermo.esegui("schermo_fine", {})["ok"]

    def dove_sono(quante: int) -> list:
        fine = time.time() + 6
        while len(f.schede) != quante and time.time() < fine:
            time.sleep(0.05)
        return [f.js("location.pathname", t) for t in f.schede]

    def aspetta_l_errore() -> None:
        fine = time.time() + 5
        while not str(f.js("location.href", b._MANI["A/m1"]["target"])).startswith("chrome-error:") and time.time() < fine:
            time.sleep(0.05)
        time.sleep(0.3)   # la notizia della pagina d'errore arriva dopo la risposta
    # quella della richiesta di prima l'utente l'ha usata: e' sua
    fai("apri", url=sito + "/posta")
    sua = f.davanti
    f.preme("button")
    nuova_richiesta()
    r = fai("apri", url=rotto)
    aspetta_l_errore()
    ver(not r["ok"] and len(f.schede) == 2 and f.davanti != "", "il primo sito non si apre", (r, f.schede))
    r = fai("apri", url=muro)
    ver(r["ok"] and "TOCCA ALL'UTENTE" in r["testo"] and len(f.schede) == 2, "il secondo si apre nella scheda di quello che non andava, non in un'altra", (len(f.schede), r))
    f.preme("button", b._MANI["A/m1"]["target"])   # l'utente intanto prova lui
    r = fai("apri", url=buono)
    ver(r["ok"] and dove_sono(3) == ["/posta", "/robot", "/modulo"], "se intanto l'utente ci sta provando quella resta dov'e', e il terzo va in un'altra", dove_sono(3))
    assert finita()
    ver(dove_sono(3) == ["/posta", "/robot", "/modulo"], "e finche' ci prova non gli sparisce sotto le dita", dove_sono(3))
    time.sleep(0.4)
    prima, b.CI_PROVA = getattr(b, "CI_PROVA", 45.0), 0.2
    try:
        assert finita()
        ver(dove_sono(2) == ["/posta", "/modulo"] and f.schede[0] == sua and f.davanti == f.schede[1], "finita la risposta restano la pagina dell'utente e il sito buono, che e' davanti", (dove_sono(2), f.davanti == f.schede[1]))
        nuova_richiesta()
        ver("Prenota un tavolo" in fai("leggi")["testo"] and fai("clicca", nome="Avanti")["ok"] and len(f.schede) == 2, "e la richiesta dopo riparte da li'")

        # tre frecce insieme, una per sito
        da_capo()
        for n, dove in enumerate((buono, rotto, muro, sito + "/non-esiste", sito + "/accesso", sito + "/vuota"), 1):   # «/vuota» risponde 404 e basta: la pagina d'errore la disegna il browser
            fai("apri", url=dove, mano=n)
        assert finita()
        ver(dove_sono(2) == ["/modulo", "/accesso"] and not {"A/m2", "A/m3", "A/m4", "A/m6"} & set(b._MANI), "con piu' frecce insieme: via l'errore, il «robot» e la pagina che non esiste, restano le altre", (dove_sono(2), sorted(b._MANI)))
        ver(fai("elementi", mano=1)["ok"] and fai("elementi", mano=5)["ok"], "e le frecce dei siti rimasti ci sono ancora")

        # davanti c'era quella che si chiude: viene avanti il sito buono, non la vicina
        da_capo()
        fai("apri", url=buono, mano=1)
        fai("apri", url=sito + "/accesso", mano=2)
        fai("apri", url=rotto, mano=3)
        fai("leggi", mano=1)
        guasta, f.davanti = b._MANI["A/m3"]["target"], b._MANI["A/m3"]["target"]
        assert finita()
        ver(dove_sono(2) == ["/modulo", "/accesso"] and f.davanti == b._MANI["A/m1"]["target"] and guasta not in f.schede, "davanti viene l'ultimo sito dove ha lavorato", (dove_sono(2), f.schede.index(f.davanti)))
        da_capo("poi", "se_altre")   # un Jack.exe di prima
        fai("apri", url=buono, mano=1)
        fai("apri", url=rotto, mano=2)
        assert finita()
        ver(dove_sono(1) == ["/modulo"], "e con un Jack.exe di prima", dove_sono(1))

        # l'utente guarda altro: non gli si cambia niente davanti
        da_capo()
        fai("apri", url=buono, mano=1)
        fai("apri", url=rotto, mano=2)
        sua = f.apri(sito + "/ferie")
        assert finita()
        ver(dove_sono(2) == ["/modulo", "/ferie"] and f.davanti == sua, "se l'utente guarda una pagina sua resta davanti quella", (dove_sono(2), f.davanti == sua))
        fai("apri", url=rotto, mano=1)
        aspetta_l_errore()
        assert finita()
        ver(dove_sono(1) == ["/ferie"], "se Jack non ha trovato niente resta solo quella dell'utente", dove_sono(1))

        # non c'e' altro da vedere: resta, cosi' si capisce perche'
        da_capo()
        fai("apri", url=rotto)
        aspetta_l_errore()
        assert finita()
        ver(len(f.schede) == 1 and "A/m1" in b._MANI, "un sito che non si apre, se e' l'unica scheda, resta li'", f.schede)
        nuova_richiesta()
        ver(fai("apri", url=buono)["ok"] and dove_sono(1) == ["/modulo"], "e il sito dopo si apre al suo posto", dove_sono(1))
        for dove, che in ((muro, "un «non sono un robot» che e' l'ultima cosa trovata"), (sito + "/non-esiste", "una pagina che non esiste, se Jack si e' fermato li'")):
            fai("apri", url=dove)
            f.preme("body", b._MANI["A/m1"]["target"])
            time.sleep(0.4)
            assert finita()
            ver(len(f.schede) == 1, che + ": resta, ne sta parlando", f.schede)
            da_capo()

        # quella che gli ho lasciato da fare non si tocca, qualunque cosa succeda intanto
        fai("apri", url=muro)
        b._MANI["A/m1"]["tocca_a_lui"] = time.time()
        fai("apri", url=buono)
        assert finita()
        nuova_richiesta()
        ver(dove_sono(2) == ["/robot", "/modulo"], "quella dove tocca all'utente aspetta li'", dove_sono(2))
        b._LIBERE.clear()
    finally:
        b.CI_PROVA = prima


def mentre_ci_scrive() -> None:
    tasto, sempre, rimasta, vere = [0.0], [False], [], (mano._sente, mano._fermo_da, mano._utente_al_lavoro, mano.RIPOSO, mano.ATTESA)
    mano._sente, mano._fermo_da, mano.RIPOSO = lambda: True, lambda: 0.0 if sempre[0] else time.time() - tasto[0], 0.8
    mano._utente_al_lavoro = lambda: mano._fermo_da() < mano.RIPOSO

    def scrive(testo: str, scheda: str) -> threading.Thread:
        """L'utente scrive, una lettera alla volta: finiscono dov'e' il cursore."""
        def vai() -> None:
            for x in testo:
                tasto[0] = time.time()
                f.manda("Input.insertText", f.nella(scheda), text=x)
                time.sleep(0.08)
            rimasta.append(f.davanti == scheda)
        filo = threading.Thread(target=vai)
        tasto[0] = time.time()
        filo.start()
        return filo
    try:
        fai("apri", url=sito + "/modulo")
        mia = f.davanti
        f.batte("", "[aria-label=Note]", mia)
        f.scrive = True
        filo = scrive("un tavolo vicino alla finestra", mia)
        r = fai("scrivi", nome="Citta", testo="Lisbona")
        filo.join()
        scritto = f.js("[...document.querySelectorAll('input')].map((e) => e.value).join('|')", mia)
        ver(r["ok"] and scritto == "Lisbona|un tavolo vicino alla finestra", "l'utente scrive nella pagina: Jack aspetta che finisca, e le lettere non si mescolano", (r, scritto))
        sua = f.apri(sito + "/posta")
        for che, altro in (("clicca", {"nome": "Avanti"}), ("apri", {"url": sito + "/pagamento"})):
            f.davanti = sua
            nuova_richiesta()
            rimasta.clear()
            filo = scrive("fattura di dicembre", sua)
            r = fai(che, **altro)
            filo.join()
            ver(r["ok"] and rimasta == [True] and f.davanti != sua, f"«{che}»: la pagina dove sta scrivendo non gli sparisce da davanti, e poi si va avanti", (r, rimasta, f.davanti == sua))
        f.scrive = False
        nuova_richiesta()
        fai("apri", url=sito + "/modulo")
        mia = f.davanti
        f.davanti = sua
        f.scrive, sempre[0], mano.ATTESA = True, True, 2
        dette = [fai("apri", url=sito + x) for x in ("/accesso", "/ferie", "/modulo")]
        f.davanti = mia
        dette.append(fai("apri", url=sito + "/accesso"))
        ver([r["ok"] for r in dette] == [True, True, True, False] and "non l'ha lasciato" in dette[3]["errore"], "una pagina dopo l'altra nella scheda di Jack, che sta dietro: non aspetta chi ne usa un'altra; se scrive li' si'", dette)
        m = b._MANI["A/m1"]
        dette = [fai("scorri", direzione="giu")]
        f.scrive = False
        dette.append(fai("scorri", direzione="su"))
        f.scrive, f.sorda = True, ("scrive",)
        dette.append(fai("scorri", direzione="giu"))
        f.sorda, m["guidata"] = (), True
        dette.append(fai("scorri", direzione="su"))
        m["guidata"] = False
        ver([r["ok"] for r in dette] == [False, True, True, True] and "non l'ha lasciato" in dette[0]["errore"], "aspetta solo li': non se scrive in chat, se la finestra non lo sa dire, o se segue la guida", dette)
    finally:
        mano._sente, mano._fermo_da, mano._utente_al_lavoro, mano.RIPOSO, mano.ATTESA = vere


def il_secondo_sito_si_vede() -> None:
    nuova_richiesta()
    fai("apri", url=sito + "/modulo")
    mia = f.davanti
    ver("mostra" not in f.chieste, "il primo sito e' in una scheda nuova: il pannello si apre da solo", f.chieste)
    sua = f.apri(sito + "/posta")
    f.chieste.clear()
    nuova_richiesta()
    r = fai("apri", url=sito + "/accesso")
    ver(r["ok"] and f.davanti == mia and f.chieste.count("mostra") == 1, "«apri anche…»: il secondo si apre nella stessa scheda, e torna davanti", (r, f.chieste))
    f.davanti = sua
    for che, a in (("apri", {"url": sito + "/modulo"}), ("elementi", {}), ("clicca", {"nome": "Avanti"}), ("leggi", {}), ("apri", {"url": sito + "/accesso"})):
        fai(che, **a)
    ver(f.davanti == sua and f.chieste.count("mostra") == 1, "poi, nella stessa richiesta, non gli toglie piu' da davanti quello che sta guardando", f.chieste)
    nuova_richiesta()
    r = fai("apri", url="http://127.0.0.1:9/")
    ver(not r["ok"] and f.davanti == sua, "un sito che non si apre non si porta davanti", (r, f.chieste))
    da_capo("mostra")
    fai("apri", url=sito + "/modulo")
    f.apri(sito + "/posta")
    nuova_richiesta()
    ver(fai("apri", url=sito + "/accesso")["ok"], "con un Jack.exe di prima si apre come una volta")


def quando_tocca_a_lui() -> None:
    sua = f.apri(sito + "/posta")
    for pagina, che, altro, detto in (("/entra", "scrivi", {"nome": "Password", "testo": "segreta"}, "campo password"), ("/entra", "tasti", {"tasti": "a"}, "campo password"),
                                      ("/pagamento", "clicca", {"nome": "Paga ora"}, "quel clic lo fa lui"), ("/robot", "elementi", {}, "TOCCA ALL'UTENTE")):
        fai("apri", url=sito + pagina)
        mia = b._MANI["A/m1"]["target"]
        if che == "tasti":
            f.js("document.querySelector('[type=password]').focus()", mia)
        f.davanti = sua   # intanto guarda altro
        r = fai(che, **altro)
        testo = r.get("errore") or r.get("testo") or ""
        ver(detto in testo and "nel Browser accanto alla chat" in testo and "finestra della mano" not in testo and f.davanti == mia, f"«{detto}»: lo manda dove sta davvero, e gliela mette davanti", (r, f.davanti == mia))
    r = fai("chiudi")["testo"]
    ver("Chiusa «Controllo»" in r and "inestra" not in r and "avanti" not in r, "chiude una scheda, non una finestra, e dice quale", r)


def dove_indica_la_freccia() -> None:
    def adesso(giusta) -> bool:
        fine = time.time() + 10   # si riguarda ogni secondo
        while not giusta(m["punta"]) and time.time() < fine:
            time.sleep(0.05)
        return giusta(m["punta"])
    fai("apri", url=sito + "/modulo")
    fai("clicca", nome="Avanti")
    m, posto = b._MANI["A/m1"], f.posto
    prima = m["punta"]
    f.chieste.clear()
    try:
        f.posto = {**posto, "x": posto["x"] + 300, "y": posto["y"] + 40}
        ver(prima and adesso(lambda p: p == (prima[0] + 300, prima[1] + 40)), "spostata la finestra di Jack, la freccia la segue", (prima, m["punta"]))
        sua = f.apri(sito + "/posta")
        ver(adesso(lambda p: p is None), "l'utente guarda un'altra scheda: niente freccia sopra le sue cose", m["punta"])
        ver(set(f.chieste) == {"dove"}, "mentre Jack pensa si chiede soltanto dov'e' la pagina", f.chieste)
        f.davanti = m["target"]
        fai("clicca", nome="Avanti")
        ver(m["punta"] and f.davanti != sua, "al gesto dopo la freccia torna", m["punta"])
        assert pc_schermo.esegui("schermo_fine", {})["ok"]
        time.sleep(1)   # la domanda gia' partita
        f.chieste.clear()
        time.sleep(1.5)
        ver(not m["punta"] and not f.chieste, "finita la risposta non chiede piu' niente", (m["punta"], f.chieste))
        for perche in ("la finestra di Jack aperta prima dell'aggiornamento non sa rispondere", "la finestra di Jack e' occupata"):
            f.posto = posto
            nuova_richiesta()
            if vecchia := "prima" in perche:
                b._STATO["cdp_pannello"].sa_dove, f.sorda = False, ("dove",)   # come appena collegato
            fai("clicca", nome="Avanti")
            prima = m["punta"]
            if not vecchia:
                pannello.chiedi = lambda c, attesa=0: f.rispondi(c, attesa) if c["fai"] != "dove" else f.chieste.append("dove")
            f.chieste.clear()
            fine = time.time() + 15
            while f.chieste.count("dove") < 3 and time.time() < fine:
                time.sleep(0.05)
            ver(prima and m["punta"] == prima and f.chieste.count("dove") >= 3, f"{perche}: la freccia resta dov'e'", (prima, m["punta"], f.chieste))
            f.sorda, pannello.chiedi = (), f.rispondi
        f.posto = {**posto, "x": posto["x"] + 300}
        ver(adesso(lambda p: p == (prima[0] + 300, prima[1])), "e appena sa rispondere la segue di nuovo", (prima, m["punta"]))
    finally:
        f.posto = posto


def come_sul_telefono() -> None:
    fai("apri", url=sito + "/negozio")
    mia, larga = f.davanti, f.js("innerWidth")
    r = fai("apri", url=sito + "/negozio", misura="telefono")
    fai("clicca", nome="Menu")
    ver("larga come su un telefono" in r["testo"] and f.js("innerWidth", mia) == 375 and larga > 375, "«aprilo come su un telefono»: e' larga cosi', e ci resta mentre Jack la prova", (r, f.js("innerWidth", mia), larga))
    fai("apri", url=sito + "/negozio")
    ver(f.js("innerWidth", mia) == larga, "il sito aperto dopo torna largo", (f.js("innerWidth", mia), larga))
    fai("apri", url=sito + "/negozio", misura="telefono")
    fai("clicca", nome="Regole")
    fai("apri", url=sito + "/negozio", misura="tablet")
    r = f.js("innerWidth")
    fai("tasti", tasti="indietro")
    fai("tasti", tasti="indietro")
    fai("apri", url=sito + "/negozio")
    ver(r == 768 and f.schede == [mia] and f.js("innerWidth", mia) == larga, "due schede strette: ognuna torna larga quando tocca a lei", (r, f.js("innerWidth", mia), larga))
    fai("apri", url=sito + "/negozio", misura="telefono")
    f.batte("Ciao", "input", mia)
    nuova_richiesta()
    fai("apri", url=sito + "/posta")
    ver(f.davanti != mia and f.js("innerWidth", mia) == larga, "e anche quella che resta all'utente, se Jack la lascia", (f.js("innerWidth", mia), larga))


def finito_il_lavoro() -> None:
    come = "document.visibilityState + ' ' + document.hasFocus()"
    sua = f.apri(sito + "/posta")
    fai("leggi")
    f.apri(sito + "/modulo", accanto=True)   # intanto l'utente guarda altro
    prima = f.js(come, sua)
    assert pc_schermo.esegui("schermo_fine", {})["ok"]
    fine = time.time() + 10
    while f.js(come, sua) != "hidden false" and time.time() < fine:
        time.sleep(0.05)
    ver(prima == "visible true" and f.js(come, sua) == "hidden false", "finita la risposta, la pagina dell'utente non si crede piu' quella che ha davanti", (prima, f.js(come, sua)))
    f.davanti = sua
    nuova_richiesta()
    f.js("document.querySelector('button').addEventListener('click', () => attiva = document.hasFocus())", sua)
    ver(fai("clicca", nome="Avanti")["ok"] and f.js("attiva", sua), "e al primo gesto della richiesta dopo si', se no certi campi non si aprono", f.js("attiva", sua))
    da_capo()

    def se_la_tiene_jack() -> bool:
        """L'utente preme «Carica foto»: si apre la sua finestra, o la scelta del file arriva a Jack?"""
        pag["file"] = None
        f.js("document.querySelector('[type=file]').click()", mia)
        time.sleep(0.5)
        return bool(pag["file"])
    fai("apri", url=sito + "/foto")
    mia, sessione = f.davanti, b._MANI["A/m1"]["sessione"]
    pag = b._STATO["cdp_pannello"].pagina(sessione)
    f.manda("Page.enable", f.nella(mia))
    r = fai("clicca", nome="Leggi le regole")
    ver("«Accesso»" in r["testo"] and not se_la_tiene_jack(), "dopo un clic di Jack che ha aperto un'altra scheda «Carica foto» funziona ancora", r)
    fai("tasti", tasti="indietro")
    r = fai("clicca", nome="Elimina")
    f.manda("Page.handleJavaScriptDialog", f.nella(mia), accept=False)
    time.sleep(0.5)
    ver("Sicuro?" in r["testo"] and not se_la_tiene_jack(), "e anche se alla domanda aperta dal clic di Jack risponde l'utente", r)
    fai("clicca", nome="Cambia")
    r = fai("clicca", nome="OK")
    ver("chiede un file del PC" in r["testo"] and not se_la_tiene_jack(), "se risponde Jack, il file che la pagina chiede subito dopo lo sa lui; poi basta", r)


def in_tanti() -> None:
    fai("apri", url=sito + "/modulo", mano=1)
    fai("apri", url=sito + "/accesso", mano=2)
    f.apri(sito + "/posta")
    nuova_richiesta()
    r = fai("elementi", mano=1)
    ver("Prenotazione" in r["testo"].split("\n")[0], "con piu' mani al lavoro ognuna resta nella sua", r)
    da_capo()
    fai("apri", url=sito + "/modulo")
    m = b._MANI["A/m1"]
    m["guidata"] = True
    nuova_richiesta()
    ver(not m.get("di_prima"), "la guida accesa resta dov'e'", m)


def la_guida_comincia_da() -> None:
    """La guida si segue nella pagina che l'utente ha davanti. Se e' per un altro sito quella resta com'e', con quello che ci ha scritto."""
    altro = sito.replace("127.0.0.1", "bianchini.localhost")

    def guida(che="vedi", **a):
        return arriva("browser_guida", {"che": che, "mano": 1, **({"qui": True} if che == "vedi" else {}), **a})

    def titolo(r):
        return (r.get("pagina") or {}).get("titolo")

    sua = f.apri(sito + "/modulo")
    f.batte("Roma", "input")
    nuova_richiesta()
    r = guida(siti=["bianchini.localhost"])
    ver(r["ok"] and r["esito"] == "altrove" and "pagina" not in r and not b._MANI["A/m1"].get("guidata"), "la guida e' per un altro sito: la pagina che ha davanti non si tocca", r)
    fai("apri", url=altro + "/posta")
    r = guida()
    ver(titolo(r) == "Posta di Verdolini" and len(f.schede) == 2 and f.davanti != sua and f.js("document.querySelector('input').value", sua) == "Roma", "il sito si apre in un'altra scheda, davanti, e il modulo a meta' resta", (r, f.schede))
    guida("fine")
    da_capo()
    sua = f.apri(sito + "/modulo")
    f.batte("Roma", "input")
    nuova_richiesta()
    r = guida()
    guida("fine", di_jack=True)
    fai("apri", url=altro + "/posta")
    ver(titolo(r) == "Prenotazione" and len(f.schede) == 2 and f.js("document.querySelector('input').value", sua) == "Roma", "e anche se il sito si e' dovuto cercare dopo aver guardato la sua", (r, f.schede))
    da_capo()
    fai("apri", url=sito + "/modulo", mano=1)
    fai("apri", url=altro + "/posta", mano=2)
    f.davanti = b._MANI["A/m2"]["target"]
    nuova_richiesta()
    r = guida()
    ver(r.get("mano") == 2 and titolo(r) == "Posta di Verdolini" and not b._MANI["A/m1"].get("guidata"), "davanti ha quella di un'altra mano: la guida si segue li'", r)
    da_capo()
    fai("apri", url=sito + "/modulo")
    mia = f.davanti
    guida()
    guida("fine")
    f.apri(altro + "/posta")
    nuova_richiesta()
    r = guida(torna=True, siti=["127.0.0.1"])
    ver(titolo(r) == "Prenotazione" and f.davanti == mia, "riprende la guida mentre guarda un altro sito: si torna nella scheda dov'era", (r, f.davanti == mia))
    guida("fine")
    f.apri(sito + "/accesso")
    nuova_richiesta()
    r = guida(torna=True, siti=["127.0.0.1"])
    ver(titolo(r) == "Accesso", "se quella che guarda e' dello stesso sito (aperta dalla mail) si va avanti da li'", r)
    guida("fine")
    f.js("location.href = " + json.dumps(altro + "/posta"))
    f.attende(altro + "/posta")
    nuova_richiesta()
    r = guida(torna=True, siti=["127.0.0.1"])
    ver(titolo(r) == "Posta di Verdolini", "ed e' passata a un altro sito nella scheda della guida (un accesso): resta quella", r)
    guida("fine")
    f.chiudi(f.davanti)
    f.davanti = f.apri(altro + "/posta")
    f.batte("bolletta", "input")
    nuova_richiesta()
    r = guida(torna=True, siti=["127.0.0.1"])
    ver(r["esito"] == "altrove" and f.js("document.querySelector('input').value") == "bolletta", "la scheda della guida l'ha chiusa: lo si sa, e quella che ha davanti non si tocca", r)



def quella_lasciata_a_lui() -> None:
    """«Quando hai fatto scrivimi «fatto»» (31/12/2026): la pagina del controllo, o dell'accesso, resta li' ad aspettarlo; quando torna si riparte da quella; e quello che ci ha fatto non la rende sua."""
    muro, buono, finita, dove = sito + "/robot", sito + "/modulo", lambda: pc_schermo.esegui("schermo_fine", {})["ok"], lambda: [f.js("location.pathname", t) for t in f.schede]
    guida = lambda che="vedi", **a: arriva("browser_guida", {"che": che, "qui": True, **a})   # noqa: E731
    prima, b.CI_PROVA = b.CI_PROVA, 0.2

    def tocca_a_lui(**fine) -> str:
        r = guida()
        assert r["ok"] and r["esito"] == "vista", r
        f.preme("button", b._MANI["A/m1"]["target"])   # ci prova, e poi «non adesso»
        guida("fine", **fine)
        time.sleep(0.4)
        return b._MANI["A/m1"]["target"]
    try:
        fai("apri", url=muro)
        sua = tocca_a_lui(di_jack=True, tocca_a_lui=True)
        assert finita()
        ver(dove() == ["/robot"], "finita la risposta resta li'", dove())
        nuova_richiesta()
        r = fai("apri", url=buono)
        assert finita()
        ver(r["ok"] and dove() == ["/robot", "/modulo"] and f.davanti != sua, "un altro sito si apre in un'altra scheda, e la sua non si chiude", (dove(), r))
        nuova_richiesta()
        r = fai("elementi", ripiglia=True)
        ver(r["ok"] and "Controllo" in r["testo"] and f.davanti == sua and b._MANI["A/m1"]["target"] == sua, "«fatto»: si riparte da quella, e torna davanti", (r, f.davanti == sua))
        ver(not b._MANI["A/m1"].get("tocca_a_lui") and not b._MANI["A/m1"].get("dell_utente"), "da qui e' di nuovo una pagina di Jack", b._MANI["A/m1"])
        fai("leggi")
        fai("apri", url=sito + "/accesso")
        assert finita()
        ver(sorted(dove()) == ["/accesso", "/modulo"], "quello che ci ha fatto gliel'aveva chiesto Jack: ci si apre il sito dopo, e non ne restano tre", dove())

        # la guarda lui, e scrive «fatto»: e' quella, senza «guarda un'altra scheda»
        da_capo()
        fai("apri", url=muro)
        sua = tocca_a_lui(di_jack=True, tocca_a_lui=True)
        nuova_richiesta()
        altra = f.apri(sito + "/ferie")
        r = fai("elementi", ripiglia=True)
        ver(r["ok"] and "Controllo" in r["testo"] and f.davanti == sua, "anche se intanto guardava una pagina sua", (r, f.davanti == altra))

        # fatto subito: la guida finisce bene, e la pagina e' di Jack come prima
        da_capo()
        fai("apri", url=sito + "/accesso")
        tocca_a_lui(di_jack=True)
        fai("apri", url=buono)
        ver(dove() == ["/modulo"], "fatto subito: Jack va avanti nella stessa scheda", dove())

        # una pagina dell'utente: gliela si lascia, si ritrova, e non diventa di Jack
        da_capo()
        f.apri(sito + "/negozio")
        nuova_richiesta()
        r = fai("elementi")
        ver("Negozio" in r["testo"], "«entra qui»: e' la pagina che ha davanti", r)
        sua = tocca_a_lui(di_jack=True, tocca_a_lui=True)
        nuova_richiesta()
        fai("apri", url=buono)
        nuova_richiesta()
        r = fai("elementi", ripiglia=True)
        ver(r["ok"] and f.davanti == sua and dove() == ["/negozio", "/modulo"] and b._MANI["A/m1"].get("dell_utente"), "anche una pagina sua si ritrova, e resta sua", (r, dove(), b._MANI["A/m1"].get("dell_utente")))

        # non e' piu' tornato
        da_capo()
        fai("apri", url=muro)
        tocca_a_lui(di_jack=True, tocca_a_lui=True)
        nuova_richiesta()
        fai("apri", url=buono)
        assert finita()
        ver(dove() == ["/robot", "/modulo"], "per un po' lo aspetta, anche se Jack ha fatto altro", dove())
        tempo, b.ASPETTA_LUI = b.ASPETTA_LUI, 0.2
        try:
            assert finita()
        finally:
            b.ASPETTA_LUI = tempo
        ver(dove() == ["/modulo"], "se non ci torna piu' nessuno non resta li' per sempre", dove())
    finally:
        b.CI_PROVA = prima


PROVE = (carte_e_codici, la_guida_comincia_da, chiusa_a_meta_lavoro, chiusa_fra_due_richieste, conferma_detta_in_chat, accesso_che_si_chiude, quella_che_ha_davanti, un_gesto_detto_subito, indietro_e_della_pagina, i_siti_che_non_vanno, quella_lasciata_a_lui, dopo_che_l_ha_usata, cambia_da_sola, nessuno_l_ha_usata, chiude_solo_le_sue, le_schede_non_si_ammucchiano, di_chi_e_la_scheda_nata, mentre_ci_scrive, il_secondo_sito_si_vede, quando_tocca_a_lui, dove_indica_la_freccia, come_sul_telefono, finito_il_lavoro, in_tanti)

eseguibile = "" if os.environ.get("JACK_SENZA_BROWSER") else b.trova_browser()   # sul PC di chi lavora non si apre niente, nemmeno nascosto
if not eseguibile:
    print("SALTATO: su questo computer non c'e' un browser per il resto")
    sys.exit(not ok)
servito = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Sito)
servito.handle_error = lambda *a: None   # il browser che si chiude con una richiesta a meta'
threading.Thread(target=servito.serve_forever, daemon=True).start()
sito, profilo = f"http://127.0.0.1:{servito.server_port}", pathlib.Path(tempfile.mkdtemp(prefix="jack_mani_browser_"))
chrome = subprocess.Popen([eseguibile, "--headless=new", "--force-prefers-no-reduced-motion", f"--user-data-dir={profilo}", "--remote-debugging-port=0", "--no-first-run", "--no-sandbox", "about:blank"],
                          stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    fine = time.time() + 30
    while not (indirizzo := b._indirizzo_attivo(profilo)) and time.time() < fine:
        time.sleep(0.1)
    f = Finestra(indirizzo)
    pannello.indirizzo_motore, pannello.chiedi = lambda: indirizzo, f.rispondi
    pannello.cartella().mkdir(parents=True, exist_ok=True)
    pannello._canale().write_text("{}", encoding="utf-8")
    mano._utente_al_lavoro = lambda: False
    pc_schermo.finestre_aperte, dove_app.prepara, sistema.prepara = list, lambda: None, lambda *a: None   # di questo computer non si guarda niente
    insieme.ADESSO.set(insieme.Chi(chat="A"))
    solo = sys.argv[1:]   # per provarne una: python tests/test_pannello_mani.py carte_e_codici
    for prova in PROVE:
        if not solo or prova.__name__ in solo:
            da_capo()
            prova()
finally:
    chrome.kill()
    chrome.wait()
    servito.shutdown()
    shutil.rmtree(profilo, ignore_errors=True)
print("TUTTO OK" if ok else "CI SONO ERRORI")
sys.exit(not ok)
