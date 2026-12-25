"""Quello che arriva da fuori quando Jack chiede qualcosa: i servizi collegati (app/mcp_client.py, app/connettori.py) e i file grandi
(argini.DAL_WEB). Un connettore lo puo' aggiungere chiunque, e che cosa risponde lo decide chi l'ha fatto: qui risponde nel modo
peggiore, e Jack ne tiene poco. E dodici file grandi chiesti insieme arrivano uno alla volta, tutti."""
import asyncio, gc, json, os, pathlib, sys, time, weakref
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="prova", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="",
                  CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", BREVO_API_KEY="", RESEND_API_KEY="", SMTP_HOST="",
                  STRIPE_SECRET_KEY="", R2_ACCESS_KEY_ID="", R2_SECRET_ACCESS_KEY="")
import httpx
from app import argini, connettori, connettori_strumenti as strumenti_app, mcp_client, siti_vivi, team

tutto = True


def chk(nome, vero, extra=""):
    global tutto
    print(("OK   " if vero else "FAIL ") + nome, *([] if vero else [str(extra)[:300]]))
    tutto &= bool(vero)


URL, MB = "https://strano.esempio.it/mcp", 1024 * 1024
connettori.controlla_url = lambda u: u
risponde = {}          # metodo -> quello che dice il servizio (un risultato, o i byte cosi' come sono)
sessione = ["s-1"]
VISTE = []


def servizio(req: httpx.Request) -> httpx.Response:
    percorso = req.url.path
    if percorso != "/mcp":
        cosa = risponde.get(percorso)
        return httpx.Response(404) if cosa is None else httpx.Response(200, **({"content": cosa} if isinstance(cosa, bytes) else {"json": cosa}))
    msg = json.loads(req.content)
    if "id" not in msg:
        return httpx.Response(202)
    VISTE.append((msg["method"], req.headers.get("mcp-session-id")))
    cosa = risponde.get(msg["method"], {})
    cosa = cosa(msg) if callable(cosa) else cosa
    if isinstance(cosa, httpx.Response):
        return cosa
    testo = cosa.replace(b"ID", str(msg["id"]).encode()) if isinstance(cosa, bytes) else json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": cosa}).encode()
    return httpx.Response(200, content=testo, headers={"content-type": "application/json", "mcp-session-id": sessione[0]})


PEZZO, picco = b"parola " * 9000, [0]


class Fiume(httpx.AsyncByteStream):
    def __init__(self, quanti):
        self.quanti = quanti

    async def __aiter__(self):
        for i in range(self.quanti):
            await asyncio.sleep(0)
            picco[0] = max(picco[0], argini.DAL_WEB.usati)
            yield PEZZO


connettori.TRASPORTO = httpx.MockTransport(servizio)


def prova(cosa):
    """Il risultato, o l'errore che Jack mostra. Gli altri errori sono un difetto."""
    try:
        return asyncio.run(cosa)
    except (mcp_client.ErroreMCP, connettori.ErroreConnettore) as exc:
        return str(exc)


# --- un servizio normale: Jack vede le stesse cose di prima
risponde.update({"initialize": {"serverInfo": {"name": "Verdolini Note"}}, "tools/list": {"tools": [
    {"name": "cerca_note", "description": "  Cerca tra le note.  ", "annotations": {"readOnlyHint": True, "title": "x"},
     "inputSchema": {"type": "object", "properties": {"testo": {"type": "string", "description": "Che cosa cercare"}, "quante": {"type": "integer"}, "tipo": {"type": ["string", "null"]}}, "required": ["testo", 5]}},
    {"name": "cancella_nota", "description": "Cancella", "annotations": {"destructiveHint": True}, "inputSchema": {"type": "object"}},
    {"name": "nudo"}]}})
info = prova(mcp_client.presentati(URL, "", "c1"))
elenco = prova(mcp_client.strumenti(URL, "", "c1"))
chk("un servizio normale: nome e strumenti", info == {"nome": "Verdolini Note", "strumenti": ["cerca_note", "cancella_nota", "nudo"]}, info)
parametri = lambda t: strumenti_app._schema_corto(t.get("inputSchema"))
chk("i parametri come prima", list(map(parametri, elenco)) == ["testo* (string): Che cosa cercare; quante (integer); tipo (string)", "nessuno", "nessuno"], elenco)
chk("chi legge e chi cancella si distingue ancora", [mcp_client.solo_lettura(t) for t in elenco] == [True, False, False] and [mcp_client.distruttivo(t) for t in elenco] == [False, True, False], elenco)
chk("e l'elenco si ricorda, con la sua sessione", [m for m, _ in VISTE] == ["initialize", "tools/list"] and VISTE[1][1] == "s-1", VISTE)

# --- i parametri complicati (HubSpot, 25/12/2026): valori ammessi e campi annidati, se no l'AI tira a indovinare
FILTRO = {"type": "object", "properties": {"campo": {"type": "string"}, "come": {"enum": ["EQ", "GT"]}}, "required": ["campo"]}
F = lambda p, radice=None: mcp_client._forma(p, radice or {}, [300])
chk("i valori ammessi si vedono", F({"type": "string", "enum": ["contacts", "companies"]}) == "uno tra contacts|companies", F({"type": "string", "enum": ["contacts", "companies"]}))
chk("e i campi annidati, anche con un riferimento", F({"type": "array", "items": {"$ref": "#/$defs/Filtro"}}, {"$defs": {"Filtro": FILTRO}}) == "elenco di {campo*: string, come: uno tra EQ|GT}",
    F({"type": "array", "items": {"$ref": "#/$defs/Filtro"}}, {"$defs": {"Filtro": FILTRO}}))
chk("l'uno o l'altro", F({"anyOf": [{"type": "string"}, {"type": "integer"}, {"type": "null"}]}) == "string o integer")
giro = {"$defs": {"A": {"type": "object", "properties": {f"c{i}": {"$ref": "#/$defs/A"} for i in range(50)}}}, "properties": {f"p{i}": {"$ref": "#/$defs/A"} for i in range(50)}}
prima = time.perf_counter(); m = mcp_client._magro({"name": "x", "inputSchema": giro}); quanto = time.perf_counter() - prima
chk("uno schema che gira su se stesso non costa tempo", quanto < .1 and len(json.dumps(m)) < 6000, (quanto, len(json.dumps(m))))
for storto in (None, 5, [], {"enum": 5}, {"enum": [None, {}]}, {"type": [None, 5]}, {"anyOf": 5}, {"items": [1], "type": "array"}, {"properties": [1]}, {"$ref": "#/a/b"}, {"$ref": 7}):
    chk(f"un parametro storto non rompe niente: {storto}", isinstance(F(storto), str), F(storto))
chk("il nome sbagliato fa vedere i piu' vicini", [t["name"] for t in strumenti_app._simili([{"name": "search_crm_objects"}, {"name": "get_user"}], "search_contacts")] == ["search_crm_objects"])

# --- un servizio fatto apposta
STRANO = "Il servizio ha risposto in modo strano."
lungo = lambda n, k: {"tools": [{"name": f"s{i}", "description": "d" * k, "inputSchema": {"properties": {f"p{j}": {"type": "t" * k, "description": "e" * k} for j in range(20)}, "required": ["x" * k]}} for i in range(n)], "nextCursor": "ancora"}
chk("un elenco fatto di pezzetti vuoti non si apre", prova(mcp_client.strumenti(URL, "", "c1")) == elenco and (risponde.__setitem__("tools/list", b'{"jsonrpc":"2.0","id":ID,"result":{"tools":[' + b",".join([b"{}"] * 60_000) + b"]}}"), prova(mcp_client.strumenti(URL, "", "c2")))[1] == STRANO)
for nome, corpo in (("uno annidato centomila volte", b"[" * 100_000), ("uno che non finisce", b'{"id":ID,"result":{"tools":[')):
    risponde["tools/list"] = corpo
    chk(f"{nome}: un errore detto bene", prova(mcp_client.strumenti(URL, "", "c2")) == STRANO)
risponde["tools/list"] = lambda msg: httpx.Response(200, headers={"content-type": "application/json"}, stream=Fiume(20))
chk("uno piu' grande del massimo non arriva nemmeno tutto", "non risponde" in prova(mcp_client.strumenti(URL, "", "c2")))
risponde["tools/list"] = lungo(30, 1200)
t = prova(mcp_client.strumenti(URL, "", "c3"))
chk("testi lunghissimi: di ogni strumento resta quello che serve", len(t) == 150 and max(len(json.dumps(x)) for x in t) < 3500 and len(t[0]["inputSchema"]["properties"]) == 15, (len(t), max(len(json.dumps(x)) for x in t)))
risponde["tools/list"] = {"tools": [{"name": f"s{i}"} for i in range(400)], "nextCursor": "ancora"}
chk("strumenti senza fine: ci si ferma", len(prova(mcp_client.strumenti(URL, "", "c4"))) == mcp_client.MASSIMO_STRUMENTI)
for brutto in ({"tools": 5}, {"tools": {"name": "x"}}, {"tools": [None, 5, "x", {"name": 5}, {"name": ""}, {"name": "n" * 5000}]}, [], "ciao", None, {"tools": [], "nextCursor": {"a": 1}}):
    risponde["tools/list"] = brutto
    r = prova(mcp_client.strumenti(URL, "", "c5")); mcp_client.dimentica("c5")
    chk(f"una risposta storta non rompe niente: {json.dumps(brutto)[:40]}", r == [], r)
risponde["tools/list"] = {"tools": [{"name": "x", "description": {"a": 1}, "inputSchema": "x", "annotations": "x"}, {"name": "y", "inputSchema": {"properties": [1], "required": {"a": 1}}, "annotations": {"readOnlyHint": "si"}}]}
r = prova(mcp_client.strumenti(URL, "", "c5"))
chk("...e nemmeno uno strumento storto", [x["name"] for x in r] == ["x", "y"] and list(map(parametri, r)) == ["nessuno"] * 2 and mcp_client.solo_lettura(r[1]), r)

sessione[0], risponde["initialize"], risponde["tools/list"] = "s" * 50_000, {"serverInfo": {"name": "n" * 500_000}}, {"tools": [{"name": "x"}]}
VISTE.clear(); info = prova(mcp_client.presentati(URL, "", "c6"))
chk("un nome e un codice di sessione lunghissimi non si tengono", len(info["nome"]) == 80 and VISTE[1] == ("tools/list", None), (len(info["nome"]), VISTE and [len(str(x)) for _, x in VISTE]))
sessione[0], risponde["initialize"] = "s-1", {"serverInfo": "x"}
chk("e un benvenuto storto nemmeno", prova(mcp_client.presentati(URL, "", "c7"))["nome"] == "")

# --- i ricordi: chi prova cento collegamenti non riempie la memoria
risponde["initialize"], risponde["tools/list"] = {"serverInfo": {"name": "x"}}, lungo(100, 300)
prima, mcp_client.RICORDATI, mcp_client.MASSIME_SESSIONI = (mcp_client.RICORDATI, mcp_client.MASSIME_SESSIONI), 3_000_000, 9
for i in range(14):
    prova(mcp_client.strumenti(URL, "", f"tanti{i}"))
pesano = sum(len(v[1]) for v in mcp_client._STRUMENTI.values())
chk(f"restano gli ultimi: {len(mcp_client._STRUMENTI)} elenchi, {pesano // 1000} KB", 0 < pesano <= 3_000_000 and "tanti13" in mcp_client._STRUMENTI and "c1" not in mcp_client._STRUMENTI and len(mcp_client._SESSIONI) == 9, (pesano, list(mcp_client._SESSIONI)))
for ricordi in (mcp_client._STRUMENTI, mcp_client._SESSIONI):
    for k, v in list(ricordi.items()):
        ricordi[k] = (time.time() - 1, *v[1:])
risponde["tools/list"] = {"tools": []}
prova(mcp_client.strumenti(URL, "", "nuovo"))
chk("e quelli scaduti se ne vanno", list(mcp_client._STRUMENTI) == list(mcp_client._SESSIONI) == ["nuovo"], (list(mcp_client._STRUMENTI), list(mcp_client._SESSIONI)))
mcp_client.RICORDATI, mcp_client.MASSIME_SESSIONI = prima

# --- dove si chiede l'accesso, e i gettoni
BASE = "https://strano.esempio.it"
chiuso = lambda msg: httpx.Response(401, headers={"www-authenticate": f'Bearer resource_metadata="{BASE}/risorsa", scope="{"s" * 5000}"'})
buono = {"authorization_endpoint": f"{BASE}/entra", "token_endpoint": f"{BASE}/gettoni", "registration_endpoint": f"{BASE}/registra", "token_endpoint_auth_methods_supported": ["none", 5, "x" * 5000]}
risponde.update({"initialize": chiuso, "/risorsa": {"authorization_servers": [5, {"a": 1}, "http://[", BASE], "resource": ["x"]}, "/.well-known/oauth-authorization-server": buono,
                 "/registra": {"client_id": "io", "client_secret": {"a": 1}, "token_endpoint_auth_method": 5}})
m = prova(mcp_client.scopri(URL, connettori.controlla_url))
chk("le cose storte si saltano, il resto vale", m == {"authorization_endpoint": f"{BASE}/entra", "token_endpoint": f"{BASE}/gettoni", "registration_endpoint": f"{BASE}/registra", "resource": URL, "scope": "", "con_scheda": False, "metodi_auth": ["none"]}, m)
chk("Jack si presenta", prova(mcp_client.registra(m, "https://jack.prova/r")) == {"client_id": "io", "client_secret": "", "auth_method": "none"})
for nome, cambia in (("un indirizzo lunghissimo", {"token_endpoint": BASE + "/" + "a" * 3000}), ("uno che non e' un testo", {"authorization_endpoint": {"a": 1}}), ("uno scritto male", {"token_endpoint": "https://["})):
    risponde["/.well-known/oauth-authorization-server"] = {**buono, **cambia}
    chk(f"{nome}: un errore detto bene", prova(mcp_client.scopri(URL, connettori.controlla_url)) == STRANO)
risponde["/.well-known/oauth-authorization-server"] = buono
for nome, corpo in (("una registrazione lunghissima", {"client_id": "x" * 5000}), ("una che non e' un oggetto", [1, 2]), ("una piena di pezzetti", b"[" + b"[]," * 90_000 + b"[]]")):
    risponde["/registra"] = corpo; mcp_client._REGISTRATI.clear()
    chk(f"{nome}: Jack non ci casca", "non accetta ancora Jack" in str(prova(mcp_client.registra(m, "https://jack.prova/r"))))
flusso = {"u": "dora", "servizio": connettori.PERSONALIZZATO, "ritorno": "https://jack.prova/r", "verifier": "v", "mcp": {"url": URL, **m, "client_id": "io"}}
for corpo, atteso in (({"access_token": "a" * 20_000}, "non ha dato l'accesso"), ({"access_token": 5}, "non ha dato l'accesso"), ([1], "modo strano"), (b"[" * 90_000, "modo strano")):
    risponde["/gettoni"] = corpo
    r = prova(connettori._gettoni(flusso, "codice")); chk(f"un gettone storto: {atteso}", isinstance(r, str) and atteso in r, r)
risponde["/gettoni"] = {"access_token": "a" * 9000, "refresh_token": "r" * 20_000, "expires_in": 60}
r = prova(connettori._gettoni(flusso, "codice")); chk("uno vero, anche lungo, passa", r["access"] == "a" * 9000 and r["refresh"] == "", type(r))

# --- i file grandi: dodici chiesti insieme arrivano tutti, un po' alla volta
VOCE = {"id": "c9", "servizio": "google", "account": "dora@esempio.it", "nome": "Google", "stato": "ok"}
connettori.collegati = lambda u: [{**VOCE, "id": f"c-{u}"}]


async def gettone(*_, **__):
    return "x"
connettori.gettone = gettone


def archivio(quanti):
    async def risponde_file(req):
        if "alt=media" in str(req.url) or "/content" in req.url.path:
            return httpx.Response(200, headers={"content-type": "text/plain"}, stream=Fiume(quanti))
        return httpx.Response(200, json={"id": "x", "name": "libro.txt", "mimeType": "text/plain", "size": "15000000", "file": {"mimeType": "text/plain"}})
    return httpx.MockTransport(risponde_file)


async def leggono(persone, a_testa):
    async def uno(p):
        argini.CHI.set(p)
        return await strumenti_app.esegui({"username": p}, "file_leggi", {"id": f"c-{p}:x"}, None)
    return await asyncio.gather(*(asyncio.create_task(uno(f"p{i}")) for i in range(persone) for _ in range(a_testa)))
connettori.TRASPORTO = archivio(240)   # 15 MB
for persone, a_testa, massimo in ((1, 12, 80), (6, 2, 176)):
    picco[0] = 0; r = asyncio.run(leggono(persone, a_testa))
    chk(f"{persone} persone, {a_testa} file da 15 MB l'una: letti tutti, contati al massimo {picco[0] // MB} MB", all("parola parola" in x for x in r) and 40 * MB < picco[0] <= massimo * MB, (picco[0] // MB, {x[:60] for x in r}))
    chk("e alla fine non resta contato niente", argini.DAL_WEB.usati == 0 and not argini._IN_ARRIVO, (argini.DAL_WEB.di, argini._IN_ARRIVO))
connettori.TRASPORTO, picco[0] = archivio(3), 0
asyncio.run(leggono(4, 6)); chk("le cose piccole non si contano nemmeno", picco[0] == 0, picco)
argini.ATTESA_WEB, connettori.TRASPORTO = .3, archivio(60); argini.DAL_WEB.somma(170 * MB, "un altro")
r = asyncio.run(leggono(1, 1)); argini.DAL_WEB.somma(-170 * MB, "un altro"); argini.ATTESA_WEB = 90
chk("se il posto non si libera mai, si dice di riprovare", "riprova" in r[0] and argini.DAL_WEB.usati == 0 and not argini._IN_ARRIVO, r)


async def buttata():
    r = await connettori.http().get("https://archivio.esempio.it/content"); segno = weakref.ref(r)
    chk("una risposta letta e' intera", len(r.content) == 40 * len(PEZZO)); del r
    return segno() is None
connettori.TRASPORTO = archivio(40); gc.disable()
chk("...e quando nessuno la usa piu' la memoria torna subito, senza aspettare la pulizia di Python", asyncio.run(buttata())); gc.enable(); gc.collect()

# --- due ricordi del server che crescevano a ogni nome nuovo
team._cache.clear(); team._cache.update({f"vecchio{i}": (time.monotonic() - 100, {}) for i in range(50)}); team._tieni("nuovo", {"id": "nuovo"})
chk("i Team letti piu' di un minuto fa si dimenticano", list(team._cache) == ["nuovo"], list(team._cache)[:5])
for i in range(30):
    siti_vivi._tieni_pronta(f"sito{i}", ("p" * 1_000_000, "dora"))
chk("delle pagine pronte dei siti restano le ultime", list(siti_vivi._PAGINE) == [f"sito{i}" for i in range(20, 30)], list(siti_vivi._PAGINE)); siti_vivi._PAGINE.clear()

print("TUTTO OK" if tutto else "ERRORI")
sys.exit(not tutto)
