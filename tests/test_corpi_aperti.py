"""Il corpo delle richieste mentre Jack lo apre (app/moduli.py, app/main.py _LimiteCorpo), e quante ne puo' tenere aperte chi chiama da
fuori (_InFila). Un megabyte di JSON fatto di pezzetti vuoti ne occupa trenta, e i testi di un modulo restano in memoria anche quando i
suoi file vanno sul disco. Qui: quanto se ne conta, a chi si dice di no, e che i posti tornano tutti liberi."""
import asyncio, gc, json, os, pathlib, sys, tracemalloc
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="",
                  CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", BREVO_API_KEY="", RESEND_API_KEY="", SMTP_HOST="",
                  STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", R2_ACCESS_KEY_ID="", R2_SECRET_ACCESS_KEY="",
                  AMMINISTRATORI="", PIANI_ASSEGNATI="", SITE_URL="")
from fastapi.testclient import TestClient
from starlette.requests import Request
from starlette.responses import JSONResponse
from app import argini, auth, main, moduli, users, web_comune

tutto = True


def chk(nome, vero, extra=""):
    global tutto
    print(("OK   " if vero else "FAIL ") + nome, *([] if vero else [extra]))
    tutto &= bool(vero)


MB = 1024 * 1024
CONTI = {"json": moduli.APERTI, "file": moduli.FILE, "memoria": argini.IN_MEMORIA, "disco": argini.SU_DISCO, "fuori": argini.DA_FUORI,
         "uscita": argini.IN_USCITA}
usati = lambda: {nome: c.usati for nome, c in CONTI.items() if c.usati}
for nome in ("dora", "elio"):
    users.registra(nome, f"{nome}@esempio.it", "password-123", confermata=True)
BISCOTTO = {n: f"{auth.COOKIE_NAME}={auth.create_session_token(n, 'd1')}" for n in ("dora", "elio")}

# --- quanto pesa un JSON aperto: mai meno del vero
profondo = '{"":' * 400 + "0" + "}" * 400
FORME = {"elenchi vuoti": "[" + ",".join(["[]"] * 60_000) + "]", "oggetti vuoti": "[" + ",".join(["{}"] * 60_000) + "]",
         "oggetti uno dentro l'altro": "[" + ",".join([profondo] * 60) + "]", "elenchi uno dentro l'altro": "[" + ",".join(["[" * 400 + "]" * 400] * 100) + "]",
         "numeri": "[" + ",".join(["1e5"] * 60_000) + "]", "parole corte": json.dumps([f"p{i}" for i in range(40_000)]),
         "un oggetto con tante voci": json.dumps({f"v{i}": i + 1000 for i in range(21_846)}, separators=(",", ":")),
         "un oggetto con tante parole": json.dumps({f"{i:x}": f"{i:x}z" for i in range(21_846)}, separators=(",", ":")), "un testo": json.dumps("ciao " * 40_000),
         "un testo con una faccina": json.dumps("ciao " * 40_000 + "😀", ensure_ascii=False), "la stessa scritta in codice": json.dumps("ciao " * 40_000 + "😀")}
for nome, testo in FORME.items():
    grezzo = testo.encode()
    gc.collect(); tracemalloc.start(); aperto = json.loads(grezzo); vero = tracemalloc.get_traced_memory()[0]; tracemalloc.stop()
    chk(f"peso di {nome}: {vero // 1000} KB veri, contati {moduli.peso_aperto(grezzo) // 1000}", moduli.peso_aperto(grezzo) >= vero * .98, (vero, moduli.peso_aperto(grezzo)))
    del aperto
chk("un messaggio normale non si conta nemmeno", len(json.dumps({"testo": "ciao " * 2000}).encode()) < moduli.PICCOLO)


# --- la richiesta passa dal filtro vero, e la rotta aspetta (un servizio lento, il database)
class Prova:
    """Tante richieste insieme: la rotta finta apre il corpo come quelle vere, poi aspetta."""

    def __init__(self, apre, percorso="/api/preferenze", metodo="POST"):
        self.apre, self.percorso, self.metodo, self.via, self.dentro = apre, percorso, metodo, asyncio.Event(), 0
        self.app = main._LimiteCorpo(main._InFila(lambda *cose: self.rotta(*cose)))

    async def rotta(self, scope, receive, send):
        richiesta = Request(scope, receive)
        try:
            aperto = await self.apre(richiesta)
        except web_comune._CorpoNonValido:
            return await JSONResponse({"error": "Richiesta non valida."}, 400)(scope, receive, send)
        self.dentro += 1
        await self.via.wait()
        await JSONResponse({"ok": aperto is not None})(scope, receive, send)

    async def manda(self, corpo=b"", chi="", tipo=b"application/json", rete="8.8.8.8", altre=(), percorso="", collegamento=None):
        pezzi, partiti = [corpo[i:i + 65536] for i in range(0, len(corpo), 65536)] or [b""], []

        async def receive():
            await asyncio.sleep(0)
            return {"type": "http.request", "body": pezzi.pop(0), "more_body": bool(pezzi)} if pezzi else {"type": "http.disconnect"}

        class Uscita:   # come quella del server vero: dietro c'e' il collegamento
            transport = collegamento

            async def send(self, m):
                partiti.append(m)
        testate = [(b"content-type", tipo), *altre, (b"content-length", str(len(corpo)).encode())] + ([(b"cookie", BISCOTTO[chi].encode())] if chi else [])
        await self.app({"type": "http", "method": self.metodo, "path": percorso or self.percorso, "query_string": b"", "headers": testate,
                        "client": (rete, 1), "app": main.app, "http_version": "1.1", "scheme": "http"}, receive, Uscita().send)
        self.chiuse = getattr(self, "chiuse", 0) + ((b"connection", b"close") in partiti[0]["headers"])
        return partiti[0]["status"], json.loads(partiti[1]["body"] or b"{}")


async def insieme(prova, mandate, durante=None):
    compiti = [asyncio.create_task(m) for m in mandate]
    for _ in range(400):
        await asyncio.sleep(.005)
        if prova.dentro + sum(c.done() for c in compiti) >= len(compiti):
            break
    visto = usati()
    altro = await durante() if durante else None
    prova.via.set()
    return await asyncio.gather(*compiti), visto, altro


pezzetti = b'{"x":[' + b",".join([b"[]"] * 330_000) + b"]}"


async def json_insieme():
    p = Prova(web_comune._corpo_json)

    async def durante():
        q = Prova(web_comune._corpo_json); q.via.set()
        return await q.manda(b'{"testo":"ciao"}', "dora"), await q.manda(json.dumps({"testo": "parola " * 20_000}).encode(), "elio")
    return await insieme(p, [p.manda(pezzetti, "dora") for _ in range(12)], durante)
esiti, visto, (suo, altro) = asyncio.run(json_insieme())
stati = [s for s, _ in esiti]
chk("dodici JSON da un mega di pezzetti insieme: se ne apre uno, gli altri aspettano", stati.count(200) == 1 and stati.count(503) == 11, stati)
chk("il motivo e' detto, e la chat rimette il messaggio nella casella", all(c == {"error": moduli.TROPPE_COSE, "limite_allegati": True} for s, c in esiti if s == 503), esiti[:3])
chk("intanto i suoi messaggi normali passano, e quelli lunghi di un altro anche", suo[0] == 200 and altro[0] == 200, (suo, altro))
chk("finite le risposte non resta occupato niente", not usati(), usati())


# --- un caricamento che si dichiara modulo con file, dove Jack lo tiene in memoria
async def finto(altre=(), tipo=b"multipart/form-data; boundary=x", percorso="/api/team/storico"):
    p = Prova(lambda r: r.body(), percorso)
    return await insieme(p, [p.manda(b"x" * 3 * MB, "dora", tipo, altre=altre)])
for nome, k in (("dichiarato modulo", {}), ("con due tipi, il secondo falso", {"tipo": b"application/octet-stream", "altre": ((b"content-type", b"multipart/form-data"),), "percorso": "/api/chat"})):
    esiti, visto, _ = asyncio.run(finto(**k))
    chk(f"un file tenuto in memoria conta come memoria: {nome}", esiti[0][0] == 200 and visto.get("memoria", 0) >= 3 * MB and "disco" not in visto, (esiti, visto))


# --- da fuori, senza nessun account: la porta di Alexa e dei pagamenti
async def da_fuori():
    p = Prova(lambda r: r.body(), "/alexa")

    async def durante():
        q, s = Prova(lambda r: r.body(), "/alexa"), Prova(lambda r: r.body(), "/api/team/logo"); q.via.set(); s.via.set()
        return (await q.manda(b"{}" * 4000, rete="9.9.9.9"), await q.manda(b"x" * MB, rete="9.9.9.9"),
                await s.manda(b"x" * 9 * MB, "dora", b"image/png"))
    return await insieme(p, [p.manda(b"x" * MB) for _ in range(60)], durante)
esiti, visto, passano = asyncio.run(da_fuori())
stati = [s for s, _ in esiti]
chk(f"sessanta richieste da un mega dalla stessa rete: ne restano dentro {stati.count(200)}", 10 <= stati.count(200) <= 12 and stati.count(503) == 60 - stati.count(200), stati)
chk("le altre reti passano lo stesso, anche con una grande, e chi e' entrato non se ne accorge", [s for s, _ in passano] == [200] * 3 and set(visto) == {"fuori"}, (passano, visto))
chk("e alla fine non resta occupato niente", not usati(), usati())


# --- migliaia di collegamenti aperti e lasciati li', da una rete sola e senza nessun account
async def porte(quante, percorso, metodo, altri):
    p = Prova(lambda r: r.body(), percorso, metodo)

    async def durante():
        await asyncio.sleep(.05)
        altre = [asyncio.create_task(p.manda(**a)) for a in altri]
        await asyncio.sleep(.05)
        dentro, p.dentro = p.dentro, 0
        return dentro, altre
    esiti, _, (p.insieme, altre) = await insieme(p, [p.manda() for _ in range(quante)], durante)
    return [s for s, _ in esiti], [(await a)[0] for a in altre], p
stati, altri, p = asyncio.run(porte(300, "/alexa", "POST", [{"rete": "9.9.9.9"}, {"percorso": "/salute"}]))
chk("trecento chiamate insieme alla porta di Alexa: passano le prime 160, le altre si chiudono subito", stati.count(200) == 160 and stati.count(503) == 140 and p.chiuse == 140, (stati.count(200), p.chiuse))
chk("Amazon, che chiama da un'altra rete, passa; e il controllo di Render anche", altri == [200, 200], altri)
stati, altri, p = asyncio.run(porte(1300, "/static/x.js", "GET", [{"rete": "9.9.9.9"}]))
chk("milletrecento file dell'app insieme da una rete: 1100 passano, un po' alla volta", stati.count(200) == 1100 and p.chiuse == 200 and altri == [200], (stati.count(200), p.chiuse, altri))
stati, altri, p = asyncio.run(porte(150, "/", "GET", [{"rete": "9.9.9.9"}, {"percorso": "/api/whoami"}, {"chi": "dora"}]))
chk("centocinquanta pagine insieme da una rete: quattro alla volta e cento in fila; il resto passa accanto", p.insieme == 4 + 3 and stati.count(200) == 104 and p.chiuse == 46 and altri == [200] * 3,
    (p.insieme, stati.count(200), p.chiuse, altri))
corsia = lambda dove: next((sua for quali, sua, _ in main._InFila.CORSIE if quali.match(dove)), argini.RICHIESTE)
pagine, altro = ("/", "/chat", "/code", "/team", "/scopri/aiuto", "/scarica/windows", "/privacy", "/reset-password/a1"), ("/code/anteprima/a1/js/a.js", "/scarica/windows/file", "/login", "/s/fiori", "/api/chat", "/chatta")
chk("in quella corsia solo le pagine di Jack: non l'anteprima di Code, che aspetta il PC, e non i file da scaricare",
    {corsia(x) for x in pagine} == {argini.PAGINE} and {corsia(x) for x in altro} == {argini.RICHIESTE}, [x for x in pagine + altro if (corsia(x) is argini.PAGINE) != (x in pagine)])


async def da_ogni_rete():
    p = Prova(lambda r: r.body(), "/login")

    async def durante():
        return [(await asyncio.wait_for(p.manda(**k), 3))[0] if subito else asyncio.create_task(p.manda(**k)) for subito, k in (
            (True, {"rete": "7.7.7.7"}), (True, {"rete": "7.7.7.7", "percorso": "/static/x.js"}), (False, {"rete": "7.7.7.7", "percorso": "/static/x.js", "chi": "elio"}),
            (False, {"rete": "7.7.7.7", "percorso": "/api/preferenze", "chi": "elio"}), (False, {"percorso": "/salute"}))]
    prima, argini.DI_SCONOSCIUTI = argini.DI_SCONOSCIUTI, 40
    try:
        esiti, _, altri = await insieme(p, [p.manda(rete=f"8.8.{n}.8") for n in range(40)], durante)
        return [s for s, _ in esiti], [a if isinstance(a, int) else (await a)[0] for a in altri], p.app.app.sconosciuti
    finally:
        argini.DI_SCONOSCIUTI = prima
stati, altri, restano = asyncio.run(da_ogni_rete())
chk("tante reti insieme: chi non e' entrato si ferma, chi e' entrato no", stati == [200] * 40 and altri == [503, 503, 200, 200, 200] and restano == 0, (stati, altri, restano))


# --- chi chiede e non legge la risposta: gli ultimi pezzi restano in memoria anche quando Jack ha finito
class Collegamento:
    def __init__(self, *restano):
        self.restano, self.chiuso, self.guardato = list(restano), False, 0

    def get_write_buffer_size(self):
        self.guardato += 1
        return self.restano.pop(0) if len(self.restano) > 1 else self.restano[0]

    def abort(self):
        self.chiuso = True


async def non_legge(collegamento):
    p = Prova(lambda r: r.body(), "/static/x.js", "GET"); p.via.set()
    c = asyncio.create_task(p.manda(collegamento=collegamento)); await asyncio.sleep(.06)
    return usati(), sum(v[1] for v in argini.FILE_DELL_APP._di.values()), (await asyncio.wait_for(c, 5))[0]
ferma, main._InFila.FERMA = main._InFila.FERMA, .3
gia_letta, piano, mai = Collegamento(0), Collegamento(90_000, 90_000, 90_000, 50_000, 20_000, 0), Collegamento(90_000)
for nome, c, atteso, chiuso in (("letta subito", gia_letta, ({}, 0, 200), False), ("letta piano", piano, ({"uscita": 90_000}, 1, 200), False), ("mai letta", mai, ({"uscita": 90_000}, 1, 200), True)):
    r = asyncio.run(non_legge(c))
    chk(f"una risposta {nome}: il posto resta occupato finche' serve{', poi si chiude' if chiuso else ''}", r == atteso and c.chiuso == chiuso and not usati(), (r, c.chiuso, usati()))
main._InFila.FERMA = ferma


# --- i moduli con file: i testi si contano, i file vanno sul disco
def modulo(*parti):
    b = b"xXxConfinexXx"
    corpo = b"".join(b"--" + b + b'\r\nContent-Disposition: form-data; name="' + nome + b'"' + (b'; filename="' + file + b'"' if file else b"") + b"\r\n\r\n" + dati + b"\r\n"
                     for nome, file, dati in parti)
    return corpo + b"--" + b + b"--\r\n", b"multipart/form-data; boundary=" + b


async def apre_modulo(parti, quante=1, chi="dora"):
    visti = []

    async def apri(r):
        dati = await r.form()
        visti.append([(n, v if isinstance(v, str) else (v.filename, v.size, v.file._rolled, await v.read())) for n, v in dati.multi_items()])
        visti.append(usati())
        await dati.close()
        visti.append(usati())
        return dati
    p = Prova(apri, "/api/chat"); corpo, tipo = modulo(*parti)

    async def rotta(scope, receive, send, vera=p.rotta):   # come risponde la libreria a un modulo che non si apre
        from starlette.exceptions import HTTPException
        try:
            await vera(scope, receive, send)
        except HTTPException as exc:
            await JSONResponse({"detail": exc.detail}, exc.status_code)(scope, receive, send)
    p.rotta = rotta
    esiti, _, _ = await insieme(p, [p.manda(corpo, chi, tipo) for _ in range(quante)])
    return esiti, visti
foto, testo = b"\xff\xd8" + os.urandom(300_000), ("perché no? 😀 " * 14_000)[:200_000]
esiti, visti = asyncio.run(apre_modulo([(b"message", b"", testo.encode()), (b"file", "però.jpg".encode(), foto), (b"file", b"b.txt", b"ciao")]))
chk("un messaggio di 200.000 caratteri con due file passa, uguale", esiti[0][0] == 200 and visti[0] == [("message", testo), ("file", ("però.jpg", len(foto), True, foto)), ("file", ("b.txt", 4, False, b"ciao"))],
    (esiti, [str(v)[:90] for v in visti[:1]]))
chk("la foto sta sul disco e non in memoria; i file si contano finche' sono aperti", visti[1].get("file") == 2 and "file" not in visti[2] and visti[2].get("json", 0) > 0, visti[1:])
chk("e alla fine non resta occupato niente", not usati(), usati())
for nome, parti, stato, motivo in (
        ("tre testi da novecento KB", [(b"a", b"", b"x" * 900_000)] * 3, 413, moduli.TROPPO_LUNGO),
        ("novecento campi da tre KB", [(b"a", b"", b"x" * 3000)] * 900, 413, moduli.TROPPO_LUNGO),
        ("centoventi file in un colpo", [(b"file", b"a.txt", b"x")] * 120, 503, argini.TROPPI_FILE)):
    esiti, _ = asyncio.run(apre_modulo(parti))
    chk(f"{nome}: no, e si dice perche'", esiti[0][0] == stato and esiti[0][1].get("error") == motivo and not usati(), (esiti, usati()))
esiti, _ = asyncio.run(apre_modulo([(b"file", b"n" * MB, b"x")]))   # con le librerie nuove lo rifiutano gia' loro
chk("un nome di file lungo un mega: no", esiti[0] in ((413, {"error": "Il nome di un file è troppo lungo.", "limite_allegati": True}), (400, {"detail": "Invalid multipart data."})) and not usati(), (esiti, usati()))
esiti, _ = asyncio.run(apre_modulo([(b"message", b"", b"x" * 1_000_000), (b"tronca_testo", b"", b"x" * 900_000)], quante=20))
chk("venti messaggi da due mega insieme: solo quelli che ci stanno", 1 <= sum(s == 200 for s, _ in esiti) <= 4 and not usati(), ([s for s, _ in esiti], usati()))
esiti, _ = asyncio.run(apre_modulo([(b"file", b"a.txt", b"x" * 1000)] * 20, quante=4))
chk("quattro messaggi con venti file l'uno, tutti insieme: passano", [s for s, _ in esiti] == [200] * 4 and not usati(), (esiti, usati()))

# --- con l'app vera
c = TestClient(main.app, follow_redirects=False); c.post("/login", data={"username": "dora", "password": "password-123"})
r = c.post("/api/chat", content=b"a&" * MB, headers={"content-type": "application/x-www-form-urlencoded"})
chk("un modulo senza file da due mega: rifiutato senza leggerlo", r.status_code == 413, (r.status_code, r.text[:90]))
r = c.post("/api/chat", files=[("file", ("a.txt", b"x", "text/plain"))] * 120, data={"message": "guarda"})
chk("centoventi file in chat: no, con il motivo", r.status_code == 503 and r.json() == {"error": argini.TROPPI_FILE, "limite_allegati": True}, (r.status_code, r.text[:120]))
r = c.post("/api/chat", data={"message": "x" * 900_000, "tronca_testo": "x" * 900_000, "pagina": "x" * 900_000}, files={"file": ("a.txt", b"x")})
chk("due mega e mezzo di testo in chat: no, con il motivo", r.status_code == 413 and r.json().get("error") == moduli.TROPPO_LUNGO, (r.status_code, r.text[:120]))
r = c.post("/api/connettori/codice", content=pezzetti, headers={"content-type": "application/json"})
chk("un JSON strano da solo si apre: risponde la rotta", r.status_code == 400 and "scaduto" in r.json().get("error", ""), (r.status_code, r.text[:90]))
chk("dopo tutto questo i conti sono a zero", not usati(), usati())

print("TUTTO OK" if tutto else "ERRORI")
sys.exit(not tutto)
