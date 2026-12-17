import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", SECRET_KEY="prova-connettori")  # Niente servizi veri nelle prove
"""Connettori: collegamenti OAuth (anche piu' account), ritorno senza sessione col codice, gettoni cifrati e
rinnovati, client MCP (scoperta, registrazione, SSE), strumenti di posta e conferme. Tutto contro server finti."""
import asyncio, base64, json, pathlib, sys, tempfile
from urllib.parse import parse_qs, urlparse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import httpx
from app import ai_router, config, connettori as c, connettori_strumenti as s, mcp_client, preferenze
ok = lambda cond, m: print(("OK  " if cond else "FAIL"), m) or (cond or sys.exit(1))

config.GOOGLE_CLIENT_ID, config.GOOGLE_CLIENT_SECRET = "id-google", "segreto-google"
config.SECRET_KEY = "prova-connettori"
RITORNO = "https://jack.prova/connettori/ritorno"
VISTO = {"inviate": [], "rinnovi": 0, "registrazioni": 0, "metodi_mcp": [], "bozze": 0}


def risposta_mcp(req: httpx.Request) -> httpx.Response:
    if not req.headers.get("authorization"):
        return httpx.Response(401, headers={"WWW-Authenticate": 'Bearer resource_metadata="https://mcp.finto.it/.well-known/oauth-protected-resource/mcp"'})
    if req.headers["authorization"] == "Bearer scaduto":
        return httpx.Response(401)
    msg = json.loads(req.content)
    VISTO["metodi_mcp"].append(msg["method"])
    if "id" not in msg:
        return httpx.Response(202)
    if msg["method"] == "initialize":
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": msg["id"], "result": {"serverInfo": {"name": "Finto"}}},
                              headers={"Mcp-Session-Id": "sess-1"})
    ok(req.headers.get("mcp-session-id") == "sess-1", f"MCP: la sessione viene ripetuta ({msg['method']})")
    if msg["method"] == "tools/list":
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": msg["id"], "result": {"tools": [
            {"name": "cerca", "description": "Cerca le pagine", "inputSchema": {"type": "object", "properties": {"q": {"type": "string"}}, "required": ["q"]},
             "annotations": {"readOnlyHint": True}},
            {"name": "crea_pagina", "description": "Crea una pagina", "inputSchema": {"type": "object", "properties": {"titolo": {"type": "string"}}}},
            {"name": "delete_page", "description": "Cancella", "inputSchema": {"type": "object"}}]}})
    if msg["method"] == "tools/call":  # risposta in flusso SSE, con una notifica prima
        corpo = (f"event: message\ndata: {json.dumps({'jsonrpc': '2.0', 'method': 'notifications/progress', 'params': {}})}\n\n"
                 f"event: message\ndata: {json.dumps({'jsonrpc': '2.0', 'id': msg['id'], 'result': {'content': [{'type': 'text', 'text': 'fatto: ' + msg['params']['name'] + ' ' + json.dumps(msg['params']['arguments'])}]}})}\n\n")
        return httpx.Response(200, content=corpo.encode(), headers={"Content-Type": "text/event-stream"})
    return httpx.Response(400)


def gestore(req: httpx.Request) -> httpx.Response:
    host, path = req.url.host, req.url.path
    if host == "oauth2.googleapis.com" and path == "/token":
        form = {k: v[0] for k, v in parse_qs(req.content.decode()).items()}
        if form["grant_type"] == "authorization_code":
            ok(bool(form.get("code_verifier")) and form["client_secret"] == "segreto-google" and form["redirect_uri"] == RITORNO,
               "Google: scambio del codice con PKCE, segreto e stesso indirizzo di ritorno")
            return httpx.Response(200, json={"access_token": "acc-" + form["code"], "refresh_token": "ref-" + form["code"], "expires_in": 3600})
        VISTO["rinnovi"] += 1
        if form["refresh_token"] == "ref-revocato":
            return httpx.Response(400, json={"error": "invalid_grant"})
        return httpx.Response(200, json={"access_token": "acc-rinnovato", "expires_in": 3600})
    if host == "oauth2.googleapis.com" and path == "/revoke":
        return httpx.Response(200)
    if host == "openidconnect.googleapis.com":
        tok = req.headers["authorization"]
        return httpx.Response(200, json={"email": "mario@gmail.com" if "personale" in tok else "lavoro@azienda.it"})
    if host == "gmail.googleapis.com":
        tok = req.headers["authorization"]
        if tok == "Bearer acc-vecchio":
            return httpx.Response(401)
        if path.endswith("/messages") and req.method == "GET":
            mid = "p1" if "personale" in tok or "rinnovato" in tok else "l1"
            return httpx.Response(200, json={"messages": [{"id": mid}]})
        if path.endswith("/messages/send"):
            VISTO["inviate"].append(json.loads(req.content))
            return httpx.Response(200, json={"id": "inviata"})
        if path.endswith("/drafts"):
            VISTO["bozze"] += 1
            return httpx.Response(200, json={"id": "bozza"})
        mid = path.rsplit("/", 1)[-1]
        headers = [{"name": "From", "value": "Anna <anna@ciao.it>"}, {"name": "Subject", "value": "Cena " + mid},
                   {"name": "Date", "value": "Wed, 16 Dec 2026 18:30:00 +0100"}, {"name": "Message-ID", "value": "<abc@ciao.it>"}]
        corpo = {"mimeType": "multipart/alternative", "headers": headers, "parts": [
            {"mimeType": "text/plain", "body": {"data": base64.urlsafe_b64encode("Ci vediamo alle 8!".encode()).decode()}},
            {"mimeType": "application/pdf", "filename": "menu.pdf", "body": {}}]}
        return httpx.Response(200, json={"id": mid, "threadId": "t-" + mid, "snippet": "Ci vediamo alle 8", "labelIds": ["UNREAD"], "payload": corpo})
    if host == "mcp.finto.it" and path == "/mcp":
        return risposta_mcp(req)
    if host == "mcp.finto.it" and path == "/.well-known/oauth-protected-resource/mcp":
        return httpx.Response(200, json={"resource": "https://mcp.finto.it/mcp", "authorization_servers": ["https://auth.finto.it"]})
    if host == "auth.finto.it" and path == "/.well-known/oauth-authorization-server":
        return httpx.Response(200, json={"authorization_endpoint": "https://auth.finto.it/authorize", "token_endpoint": "https://auth.finto.it/token",
                                         "registration_endpoint": "https://auth.finto.it/register", "token_endpoint_auth_methods_supported": ["none"]})
    if host == "auth.finto.it" and path == "/register":
        VISTO["registrazioni"] += 1
        corpo = json.loads(req.content)
        ok(corpo["redirect_uris"] == [RITORNO] and corpo["token_endpoint_auth_method"] == "none", "MCP: Jack si registra da solo")
        return httpx.Response(201, json={"client_id": "cliente-jack"})
    if host == "auth.finto.it" and path == "/token":
        form = {k: v[0] for k, v in parse_qs(req.content.decode()).items()}
        ok(form["client_id"] == "cliente-jack" and form["resource"] == "https://mcp.finto.it/mcp" and form.get("code_verifier"),
           f"MCP: gettoni chiesti con cliente, risorsa e PKCE ({form['grant_type']})")
        return httpx.Response(200, json={"access_token": "mcp-acc", "refresh_token": "mcp-ref", "expires_in": 3600, "workspace_name": "Casa"})
    return httpx.Response(404)


c.TRASPORTO = httpx.MockTransport(gestore)
c.controlla_url = lambda u: u  # i server finti non esistono nel DNS
run = asyncio.run


async def collega_google(utente, servizio, codice, sessione=True):
    url = await c.inizia(utente, servizio, RITORNO)
    q = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
    ok(q["code_challenge_method"] == "S256" and all(x in q["scope"] for x in c.CATALOGO[servizio]["scope"]) and q["access_type"] == "offline"
       and "select_account" in q["prompt"], f"Google: pagina di consenso con PKCE e scelta dell'account ({codice})")
    return await c.completa(utente if sessione else "", q["state"], codice, "")


# --- Gettoni cifrati, mai nella vista
segreto = c._cifra({"access": "GETTONE-SEGRETO", "refresh": "y"})
ok("GETTONE" not in segreto and c._decifra(segreto) == {"access": "GETTONE-SEGRETO", "refresh": "y"}, "gettoni cifrati e leggibili solo dal server")
ok(c._decifra("spazzatura") is None, "chiave cambiata: il collegamento risulta da rifare, senza errori")

# --- Due account Gmail per la stessa persona
e1 = run(collega_google("mario", "gmail", "personale"))
e2 = run(collega_google("mario", "gmail", "lavoro"))
ok(e1["esito"] == "fatto" and e1["account"] == "mario@gmail.com" and e2["account"] == "lavoro@azienda.it", "due account Gmail collegati")
vista = c.elenco("mario")
ok(len(vista) == 2 and all("segreto" not in v for v in vista) and "acc-" not in json.dumps(vista), "la vista per il browser non ha gettoni")
ok("acc-" not in json.dumps(preferenze.ottieni("mario")), "le preferenze esportate non contengono i gettoni")
e3 = run(collega_google("mario", "gmail", "personale"))
ok(len(c.elenco("mario")) == 2, "ricollegare lo stesso account aggiorna, non duplica")
ok(c.rinomina("mario", vista[1]["id"], "  Lavoro  ") and c.elenco("mario")[1]["nome"] == "Lavoro", "nome dato dall'utente")
ok([v["account"] for v in c.trova("mario", gruppo="posta", account="lavoro")] == ["lavoro@azienda.it"], "account trovato per nome")
ok(len(c.trova("mario", gruppo="posta")) == 2 and not c.trova("mario", gruppo="musica"), "account trovati per tipo")
ok("lavoro@azienda.it (Lavoro)" in c.per_jack("mario") and "posta_" in c.per_jack("mario"), "Jack sa quali app sono collegate")

# --- Lo stato si usa una volta sola, e solo dallo stesso account
url = run(c.inizia("mario", "gmail", RITORNO))
stato = parse_qs(urlparse(url).query)["state"][0]
ok(run(c.completa("luigi", stato, "x", ""))["esito"] == "errore", "ritorno in un browser con un altro account: rifiutato")
ok(run(c.completa("mario", stato, "x", ""))["esito"] == "errore", "lo stesso ritorno non vale due volte")
ok(run(c.completa("mario", "inventato", "x", ""))["esito"] == "errore", "stato inventato: rifiutato")

# --- Ritorno senza sessione (app Android -> Chrome): serve il codice, dentro l'account giusto
e4 = run(collega_google("anna", "google_drive", "personale", sessione=False))
ok(e4["esito"] == "codice" and len(e4["codice"]) == 6 and not c.elenco("anna") and c.in_attesa("anna"), "senza sessione: in attesa del codice")
try:
    run(c.conferma_codice("luigi", e4["codice"]))
    ok(False, "un altro account non puo' usare il codice")
except c.ErroreConnettore:
    ok(not c.elenco("luigi"), "un altro account non puo' usare il codice")
fatto = run(c.conferma_codice("anna", e4["codice"].replace("", " ").strip()))
ok(fatto["nome"] == "Google Drive" and len(c.elenco("anna")) == 1 and not c.in_attesa("anna"), "il codice giusto collega l'app")
e5 = run(collega_google("anna", "google_calendar", "personale", sessione=False))
for _ in range(c.MAX_TENTATIVI_CODICE):
    try:
        run(c.conferma_codice("pirata", e5["codice"]))
    except c.ErroreConnettore:
        pass
ok(e5["codice"] not in c._DA_CONFERMARE, "troppi tentativi sbagliati: il codice smette di valere")

# --- Strumenti: solo quelli dei tipi collegati
nomi = {t["function"]["name"] for t in s.strumenti_per("mario")}
ok({"posta_cerca", "posta_leggi", "posta_scrivi"} <= nomi and "musica" not in nomi and "file_cerca" not in nomi, "strumenti solo per le app collegate")
ok(not s.strumenti_per("nessuno"), "niente app, niente strumenti in piu'")

# --- Posta su due account insieme, lettura, invio con conferma
stato = {"username": "mario", "conv_id": "c1"}
testo = run(s.esegui(stato, "posta_cerca", {"cerca": "cena"}, None))
ok("mario@gmail.com" in testo and "lavoro@azienda.it" in testo and "DA LEGGERE" in testo and "«Cena" in testo, "cerca in tutte le caselle insieme")
mid = next(r for r in testo.split("[") if r.startswith(c.elenco("mario")[0]["id"])).split("]")[0]
letta = run(s.esegui(stato, "posta_leggi", {"id": mid}, None))
ok("Ci vediamo alle 8!" in letta and "menu.pdf" in letta and "anna@ciao.it" in letta, "legge testo e allegati di una mail")
ok("piu' account" in run(s.esegui(stato, "posta_scrivi", {"a": "x@y.it", "testo": "ciao"}, None)), "due account: chiede quale usare")
chiesto = []


async def no(dettagli, sempre):
    chiesto.append((dettagli, sempre))
    return False


async def si(dettagli, sempre):
    chiesto.append((dettagli, sempre))
    return True

r = run(s.esegui(stato, "posta_scrivi", {"a": "anna@ciao.it", "oggetto": "Cena", "testo": "Arrivo!", "account": "Lavoro"}, no))
ok("NON" in r and not VISTO["inviate"] and chiesto[-1][0]["tipo"] == "messaggio" and chiesto[-1][1] is False,
   "senza conferma la mail non parte (e niente «Sempre»)")
r = run(s.esegui(stato, "posta_scrivi", {"rispondi_a": mid, "testo": "Perfetto, a dopo"}, si))
grezzo = base64.urlsafe_b64decode(VISTO["inviate"][-1]["raw"]).decode()
ok("mandata" in r and "To: Anna <anna@ciao.it>" in grezzo and "Subject: Re: Cena" in grezzo and "In-Reply-To: <abc@ciao.it>" in grezzo
   and VISTO["inviate"][-1]["threadId"].startswith("t-"), "risposta nella stessa conversazione, al mittente")
r = run(s.esegui(stato, "posta_scrivi", {"a": "x@y.it", "testo": "bozza", "account": "lavoro", "solo_bozza": True}, no))
ok("Bozza" in r and VISTO["bozze"] == 1, "la bozza non chiede conferma e non parte")
ok("Id non valido" in run(s.esegui(stato, "posta_leggi", {"id": "inventato"}, None)), "id inventato: messaggio chiaro")

# --- Gettone scaduto: si rinnova da solo; permesso tolto: «da ricollegare»
voce = c.elenco("mario")[0]
interna = next(v for v in c.collegati("mario") if v["id"] == voce["id"])
segr = c.segreto_di(interna); segr.update(access="acc-vecchio", scade=0)
interna["segreto"] = c._cifra(segr)
testo = run(s.esegui(stato, "posta_cerca", {"account": "mario@gmail.com"}, None))
ok(VISTO["rinnovi"] >= 1 and "Cena p1" in testo, "gettone scaduto rinnovato da solo")
segr = c.segreto_di(next(v for v in c.collegati("mario") if v["id"] == voce["id"]))
ok(segr["access"] == "acc-rinnovato" and segr["refresh"] == "ref-personale", "il gettone nuovo e' salvato, il refresh resta")
interna = next(v for v in c.collegati("mario") if v["id"] == voce["id"])
segr.update(scade=0, refresh="ref-revocato"); interna["segreto"] = c._cifra(segr)
testo = run(s.esegui(stato, "posta_cerca", {"account": "mario@gmail.com"}, None))
ok("ricollegato" in testo and c.elenco("mario")[0]["rotto"], "permesso tolto: Jack lo dice e l'app risulta da ricollegare")

# --- MCP: scoperta, registrazione, sessione, flusso SSE, conferme
url = run(c.inizia("mario", "mcp", RITORNO, "https://mcp.finto.it/mcp"))
q = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
ok(url.startswith("https://auth.finto.it/authorize?") and q["client_id"] == "cliente-jack" and q["resource"] == "https://mcp.finto.it/mcp"
   and q["code_challenge_method"] == "S256", "MCP: pagina di consenso del servizio, con risorsa e PKCE")
e = run(c.completa("mario", q["state"], "cod", ""))
mcp = next(v for v in c.collegati("mario") if v["servizio"] == "mcp")
ok(e["esito"] == "fatto" and mcp["account"] == "Casa" and mcp["strumenti"] == ["cerca", "crea_pagina", "delete_page"] and mcp["titolo"] == "Finto",
   "MCP collegato: nome, account e strumenti ricordati")
run(c.inizia("mario", "mcp", RITORNO, "https://mcp.finto.it/mcp"))
ok(VISTO["registrazioni"] == 1, "MCP: la registrazione si fa una volta sola")
ok("connettore_usa" in {t["function"]["name"] for t in s.strumenti_per("mario")} and f"«{mcp['id']}»" in c.per_jack("mario"),
   "Jack vede il connettore e i suoi strumenti")
elenco = run(s.esegui(stato, "connettore_strumenti", {"connettore": mcp["id"]}, None))
ok("cerca: Cerca le pagine" in elenco and "q* (string)" in elenco, "elenco strumenti con i parametri")
chiesto.clear()
r = run(s.esegui(stato, "connettore_usa", {"connettore": "Finto", "strumento": "cerca", "argomenti": {"q": "spesa"}}, no))
ok(r.startswith("fatto: cerca") and '"q": "spesa"' in r and not chiesto, "strumento di sola lettura: niente conferma, risposta SSE letta")
r = run(s.esegui(stato, "connettore_usa", {"connettore": mcp["id"], "strumento": "crea_pagina", "argomenti": '{"titolo": "Lista"}'}, no))
ok("NON" in r and chiesto[-1][0]["rischio"] == "normale" and chiesto[-1][1] is True, "strumento che cambia qualcosa: chiede, con «Sempre» possibile")
r = run(s.esegui(stato, "connettore_usa", {"connettore": mcp["id"], "strumento": "delete_page", "argomenti": {}}, si))
ok(r.startswith("fatto: delete_page") and chiesto[-1][0]["rischio"] == "pericoloso" and chiesto[-1][1] is False, "strumento che cancella: avviso rosso, mai «Sempre»")
ok("non ha lo strumento" in run(s.esegui(stato, "connettore_usa", {"connettore": mcp["id"], "strumento": "boh"}, si)), "strumento inventato: elenca quelli veri")
ok(VISTO["metodi_mcp"].count("initialize") <= 2, "MCP: la sessione si riusa fra un'azione e l'altra")

# --- Indirizzi scritti a mano: solo https e pubblici
for sbagliato in ("http://esempio.it/mcp", "https://127.0.0.1/mcp", "https://10.0.0.5/mcp", "https://[::1]/mcp", "ftp://x"):
    try:
        c.url_pubblico(sbagliato)
        ok(False, f"rifiutato {sbagliato}")
    except c.ErroreConnettore:
        ok(True, f"rifiutato {sbagliato}")

# --- Scollegare toglie anche il permesso su Google
prima = len(c.elenco("mario"))
ok(run(c.scollega("mario", c.elenco("mario")[1]["id"])) and len(c.elenco("mario")) == prima - 1, "scollega un account, gli altri restano")

# --- Servizi integrati senza chiavi: «Presto»
config.SPOTIFY_CLIENT_ID = ""
ok(not c.attivo("spotify") and c.attivo("notion") and c.attivo("gmail"), "senza chiavi Spotify resta spento, gli MCP vanno sempre")
try:
    run(c.inizia("mario", "spotify", RITORNO))
    ok(False, "Spotify senza chiavi: non parte")
except c.ErroreConnettore:
    ok(True, "Spotify senza chiavi: non parte")

# --- A voce o in un lavoro in sottofondo niente pulsante: Jack lo dice invece di aspettare
try:
    run(ai_router._consenso_connettore({"vocale": True, "username": "mario"}, {"dove": "Gmail"}, False))
    ok(False, "a voce non si aspetta un pulsante che non c'e'")
except c.ErroreConnettore as exc:
    ok("chat scritta" in str(exc), "a voce non si aspetta un pulsante che non c'e'")

# --- Calendario: date in ora italiana, tutto il giorno
inizio, giornata = s._data("2026-12-20")
fine, _ = s._data("2026-12-20", fine_giornata=True)
ok(giornata and (fine - inizio).days == 1 and inizio.utcoffset().total_seconds() == 3600, "giornata intera, fuso italiano")
ok(s._data("2026-07-01T15:30")[0].utcoffset().total_seconds() == 7200, "ora legale d'estate")

# --- App Android: il ritorno con «Torna su Jack» apre l'app
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "mobile"))
import prepara_android as pa
with tempfile.TemporaryDirectory() as cartella:
    pa.ANDROID = pathlib.Path(cartella)
    (pa.ANDROID / "AndroidManifest.xml").write_text(
        '<manifest><application><activity android:name=".MainActivity"><intent-filter>'
        '<action android:name="android.intent.action.MAIN" /><category android:name="android.intent.category.LAUNCHER" />'
        '</intent-filter></activity></application></manifest>', encoding="utf-8")
    pa.patch_manifest(["atomo"], "abc123")
    testo = (pa.ANDROID / "AndroidManifest.xml").read_text(encoding="utf-8")
    ok('android:scheme="com.lorenzocruciani.jack"' in testo and testo.index("android:scheme") < testo.index("</activity>"),
       "AndroidManifest: Jack si apre dal link «Torna su Jack»")
print("tutto ok")
