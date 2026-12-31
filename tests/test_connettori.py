import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", SECRET_KEY="prova-connettori")  # Niente servizi veri nelle prove
"""Connettori: collegamenti OAuth (anche piu' account), ritorno senza sessione col codice, gettoni cifrati e
rinnovati, client MCP (scoperta, registrazione, SSE), strumenti di posta e conferme. Tutto contro server finti."""
import asyncio, base64, json, pathlib, sys, tempfile
from urllib.parse import parse_qs, urlparse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import httpx
from app import ai_router, config, connettori as c, connettori_strumenti as s, mcp_client, preferenze
c.compresi = lambda u: True   # qui si provano gli strumenti: chi li ha lo prova test_connettori_dal_plus.py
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

# --- La stessa mail a piu' persone: una a testa, una sola conferma con l'elenco, {nome} di ognuno
prima = len(VISTO["inviate"]); chiesto.clear()
tanti = {"destinatari": "Anna Rossi <anna@ciao.it>, luca@ciao.it; ANNA@ciao.it", "oggetto": "Gita",
         "testo": "Ciao {nome}, domani si parte alle 8.", "account": "mario@gmail.com"}
r = run(s.esegui(stato, "posta_a_tanti", tanti, no))
ok("NON" in r and len(VISTO["inviate"]) == prima and len(chiesto) == 1 and chiesto[0][0]["a"].startswith("2 persone")
   and chiesto[0][1] is False, "a tante persone: senza conferma non parte niente (e i doppioni si tolgono)")
r = run(s.esegui(stato, "posta_a_tanti", tanti, si))
grezzi = [base64.urlsafe_b64decode(x["raw"]).decode() for x in VISTO["inviate"][prima:]]
ok("Mandate 2 mail su 2" in r and len(grezzi) == 2 and "To: Anna Rossi <anna@ciao.it>" in grezzi[0]
   and "Ciao Anna, domani" in grezzi[0] and "To: luca@ciao.it" in grezzi[1] and "Ciao, domani" in grezzi[1]
   and "Subject: Gita" in grezzi[1], "a tante persone: una mail a testa, col nome di ognuno")
troppi = {"destinatari": ", ".join(f"p{i}@x.it" for i in range(51)), "testo": "x", "account": "mario@gmail.com"}
ok("massimo" in run(s.esegui(stato, "posta_a_tanti", troppi, si)), "a tante persone: oltre 50 lo dice")
ok("indirizzi" in run(s.esegui(stato, "posta_a_tanti", {"destinatari": "Anna", "testo": "x", "account": "mario@gmail.com"}, si)),
   "a tante persone: senza indirizzi li chiede")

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
# Un server scritto a mano puo' dichiararsi «sola lettura» anche se non lo e': il pulsante compare lo stesso.
r = run(s.esegui(stato, "connettore_usa", {"connettore": "Finto", "strumento": "cerca", "argomenti": {"q": "spesa"}}, no))
ok("NON" in r and chiesto and chiesto[-1][1] is True, "server aggiunto a mano: «sola lettura» non basta, chiede (con «Sempre» possibile)")
r = run(s.esegui(stato, "connettore_usa", {"connettore": "Finto", "strumento": "cerca", "argomenti": {"q": "spesa"}}, si))
ok(r.startswith("fatto: cerca") and '"q": "spesa"' in r, "dopo il permesso lo strumento parte, risposta SSE letta")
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

# --- Catalogo: 245 app, ognuna con la sua icona vera e una categoria
import re, secrets
ids = [x for _, _, gruppo in c.CATEGORIE for x in gruppo]
ok(len(c.CATALOGO) == 245 and len(ids) == len(set(ids)) and set(ids) == set(c.CATALOGO), "245 app, ognuna in una sola categoria")
cartella = pathlib.Path(c.__file__).resolve().parent.parent / "static" / "connettori"
ok(all(re.fullmatch(rf"/static/connettori/{x}\.(svg|png)\?v=[0-9a-f]{{10}}", c.icona(x)) for x in c.CATALOGO),
   "ogni app ha la sua icona, con l'impronta per la cache")
ok(all((cartella / c.icona(x).split("/")[-1].split("?")[0]).is_file() for x in c.CATALOGO) and c.ICONE_PIENE <= set(c.CATALOGO),
   "i file delle icone ci sono")
sporche = [f.name for f in cartella.glob("*.svg") if re.search(r"<script|javascript:|<foreignobject|<iframe|\son\w+\s*=|href=\"(?!#)",
                                                                f.read_text(encoding="utf-8"), re.I)]
ok(not sporche and all(f.stat().st_size < 64_000 for f in cartella.iterdir()), f"icone pulite e leggere {sporche}")
schede = [x for g in c.catalogo() for x in g["servizi"]]
nascoste = {x for x in c.NASCOSTE if not c.attivo(x)}
ok(c.NASCOSTE <= set(c.CATALOGO) and {x["id"] for x in schede} == set(c.CATALOGO) - nascoste and not {"canva", "box", "github", "alexa"} & c.NASCOSTE, "le app che non si accendono non si vedono; Canva, Box, Discord e Alexa sì")
ok(len(schede) == 245 - len(nascoste) and all({"icona", "piena", "sa", "tipo", "pubblico", "fornitore"} <= set(x) for x in schede),
   "il catalogo per il browser ha icona, cosa sa fare, tipo e fornitore")
ok(next(x for x in schede if x["id"] == "kiwi")["pubblico"] and next(x for x in schede if x["id"] == "youtube")["fornitore"] == "Google"
   and next(x for x in schede if x["id"] == "alexa")["tipo"] == "alexa", "pubblici, fornitore e Alexa riconoscibili")
ok(all(c.vista(v)["icona"] for v in c.collegati("mario") if v["servizio"] in c.CATALOGO), "anche le app collegate hanno l'icona")
try:
    run(c.inizia("mario", "alexa", RITORNO))
    ok(False, "Alexa non si collega da qui")
except c.ErroreConnettore as exc:
    ok("app Alexa" in str(exc), "Alexa non si collega da qui: si dice di usare l'app Alexa")

VISTO.update(segreti_chiave=[], tasks=[], fatte=[], onenote=[], caldi=0)


def gestore_nuovi(req: httpx.Request):
    host, path = req.url.host, req.url.path
    corpo = lambda: json.loads(req.content or b"{}")  # noqa: E731
    if host == "mcp.chiave.it" and path == "/mcp":
        if not req.headers.get("authorization"):
            return httpx.Response(401, headers={"WWW-Authenticate": 'Bearer resource_metadata="https://mcp.chiave.it/.well-known/oauth-protected-resource/mcp"'})
        return risposta_mcp(req)
    if host == "mcp.chiave.it" and path == "/.well-known/oauth-protected-resource/mcp":
        return httpx.Response(200, json={"resource": "https://mcp.chiave.it/mcp", "authorization_servers": ["https://auth.chiave.it"]})
    if host == "auth.chiave.it" and path == "/.well-known/oauth-authorization-server":  # niente registration_endpoint
        return httpx.Response(200, json={"authorization_endpoint": "https://auth.chiave.it/authorize", "token_endpoint": "https://auth.chiave.it/token",
                                         "token_endpoint_auth_methods_supported": ["client_secret_post"]})
    if host == "auth.chiave.it" and path == "/token":
        form = {k: v[0] for k, v in parse_qs(req.content.decode()).items()}
        VISTO["segreti_chiave"].append((form["grant_type"], form.get("client_id"), form.get("client_secret")))
        return httpx.Response(200, json={"access_token": "slack-acc", "refresh_token": "slack-ref", "expires_in": 3600, "team_name": "Squadra"})
    if host == "mcp.pubblico.it" and path == "/mcp":
        if req.method != "POST":
            return httpx.Response(404)
        msg = corpo()
        if "id" not in msg:
            return httpx.Response(202)
        risultato = {"serverInfo": {"name": "Voli"}} if msg["method"] == "initialize" else {"tools": [
            {"name": "search-flight", "description": "Cerca voli", "inputSchema": {"type": "object"}, "annotations": {"readOnlyHint": True}}]}
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": msg["id"], "result": risultato})
    if host == "tasks.googleapis.com":
        if path == "/tasks/v1/users/@me/lists":
            return httpx.Response(200, json={"items": [{"id": "L1", "title": "Le mie attività"}, {"id": "L2", "title": "Spesa"}]})
        if path == "/tasks/v1/lists/L1/tasks" and req.method == "POST":
            VISTO["tasks"].append(corpo())
            return httpx.Response(200, json={"id": "T9"})
        if path == "/tasks/v1/lists/L1/tasks":
            return httpx.Response(200, json={"items": [{"id": "T1", "title": "Chiamare Luca", "status": "needsAction", "due": "2026-12-20T00:00:00.000Z"}]})
        if path == "/tasks/v1/lists/L2/tasks":
            return httpx.Response(200, json={"items": [{"id": "T2", "title": "Pane", "status": "needsAction", "notes": "integrale"}]})
        if path == "/tasks/v1/lists/L1/tasks/T1":
            if req.method == "PATCH":
                VISTO["fatte"].append(corpo())
            return httpx.Response(200, json={"id": "T1", "title": "Chiamare Luca"})
    if host == "people.googleapis.com":
        if path == "/v1/people:searchContacts":
            if not req.url.params.get("query"):
                VISTO["caldi"] += 1
                return httpx.Response(200, json={})
            return httpx.Response(200, json={"results": [{"person": {"names": [{"displayName": "Giulia Rossi"}],
                                                                       "emailAddresses": [{"value": "giulia@esempio.it"}],
                                                                       "phoneNumbers": [{"value": "+39 333 1234567"}]}}]})
        if path == "/v1/otherContacts:search":
            return httpx.Response(403, json={"error": {"message": "non permesso"}})
    if host == "www.googleapis.com" and path == "/youtube/v3/search":
        ok(req.url.params.get("q") == "carbonara" and req.url.params.get("type") == "video", "YouTube: ricerca di video")
        return httpx.Response(200, json={"items": [{"id": {"videoId": "abc123"}, "snippet": {"title": "Carbonara perfetta", "channelTitle": "Cucina",
                                                                                         "publishedAt": "2026-01-02T00:00:00Z"}}]})
    if host == "graph.microsoft.com":
        if path == "/v1.0/me/onenote/pages" and req.method == "POST":
            VISTO["onenote"].append(req.content.decode())
            return httpx.Response(201, json={"links": {"oneNoteWebUrl": {"href": "https://onenote.esempio/p2"}}})
        if path == "/v1.0/me/onenote/pages":
            return httpx.Response(200, json={"value": [{"id": "P1", "title": "Idee viaggio", "lastModifiedDateTime": "2026-12-01T10:00:00Z"},
                                                       {"id": "P2", "title": "Ricette", "lastModifiedDateTime": "2026-11-01T10:00:00Z"}]})
        if path == "/v1.0/me/onenote/pages/P1/content":
            return httpx.Response(200, text="<html><body><p>Lisbona a marzo</p><script>x()</script></body></html>")
        if path == "/v1.0/me/contacts":
            return httpx.Response(200, json={"value": [{"displayName": "Marco Bianchi", "emailAddresses": [{"address": "marco@lavoro.it"}],
                                                        "mobilePhone": "+39 347 0000000"},
                                                       {"displayName": "Altra Persona", "emailAddresses": [{"address": "x@y.it"}]}]})
    return None


c.TRASPORTO = httpx.MockTransport(lambda req: gestore_nuovi(req) or gestore(req))


def collega_finto(utente, servizio, account, access):
    return c._salva_collegamento(utente, {"id": "c" + secrets.token_hex(5), "servizio": servizio, "account": account, "nome": "", "dal": "",
                                          "rotto": False, "segreto": c._cifra({"access": access, "refresh": "", "scade": 4e9})})


# --- MCP con la chiave di Jack (Slack, GitHub...): niente registrazione, la chiave non resta nei dati della persona
config.SLACK_CLIENT_ID = config.SLACK_CLIENT_SECRET = ""
ok(not c.attivo("slack") and not any(x["id"] == "slack" for g in c.catalogo() for x in g["servizi"]), "Slack senza la chiave di Jack: non si vede")
config.SLACK_CLIENT_ID, config.SLACK_CLIENT_SECRET = "id-slack", "segreto-slack"
ok(c.attivo("slack") and any(x["id"] == "slack" for g in c.catalogo() for x in g["servizi"]), "con la chiave di Jack si accende e ricompare")
url_vero = c.CATALOGO["slack"]["url"]
c.CATALOGO["slack"]["url"] = "https://mcp.chiave.it/mcp"
prima = VISTO["registrazioni"]
url = run(c.inizia("lucia", "slack", RITORNO))
q = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
ok(url.startswith("https://auth.chiave.it/authorize?") and q["client_id"] == "id-slack" and VISTO["registrazioni"] == prima,
   "Slack: si usa la chiave di Jack, senza registrarsi")
e = run(c.completa("lucia", q["state"], "cod-slack", ""))
voce_slack = next(v for v in c.collegati("lucia") if v["servizio"] == "slack")
ok(e["esito"] == "fatto" and voce_slack["account"] == "Squadra" and VISTO["segreti_chiave"][-1] == ("authorization_code", "id-slack", "segreto-slack"),
   "Slack collegato con la chiave di Jack")
ok("segreto-slack" not in json.dumps(c.segreto_di(voce_slack)), "la chiave di Jack non finisce nei gettoni della persona")
config.SLACK_CLIENT_SECRET = "segreto-nuovo"
ok(run(c.gettone("lucia", voce_slack, forza=True)) == "slack-acc" and VISTO["segreti_chiave"][-1] == ("refresh_token", "id-slack", "segreto-nuovo"),
   "il rinnovo rilegge la chiave di Jack dalla configurazione")
c.CATALOGO["slack"]["url"] = url_vero

# --- MCP pubblico (Kiwi.com): si collega subito, senza nessuna pagina di consenso
url_vero = c.CATALOGO["kiwi"]["url"]
c.CATALOGO["kiwi"]["url"] = "https://mcp.pubblico.it/mcp"
ok(run(c.inizia("lucia", "kiwi", RITORNO)) == "", "pubblico: nessuna pagina da aprire")
kiwi = [v for v in c.collegati("lucia") if v["servizio"] == "kiwi"]
ok(len(kiwi) == 1 and kiwi[0]["strumenti"] == ["search-flight"], "pubblico: collegato subito, con i suoi strumenti")
run(c.inizia("lucia", "kiwi", RITORNO))
ok(len([v for v in c.collegati("lucia") if v["servizio"] == "kiwi"]) == 1, "pubblico: non si collega due volte")
c.CATALOGO["kiwi"]["url"] = url_vero

# --- Cose da fare, contatti, YouTube, appunti
config.MICROSOFT_CLIENT_ID, config.MICROSOFT_CLIENT_SECRET = "id-ms", "segreto-ms"
collega_finto("sara", "google_tasks", "sara@gmail.com", "acc-tasks")
collega_finto("sara", "google_contacts", "sara@gmail.com", "acc-contatti")
collega_finto("sara", "youtube", "sara@gmail.com", "acc-yt")
collega_finto("sara", "onenote", "sara@outlook.it", "acc-note")
collega_finto("sara", "outlook", "sara@outlook.it", "acc-outlook")
nomi = {t["function"]["name"] for t in s.strumenti_per("sara")}
ok({"attivita_elenco", "attivita_aggiungi", "attivita_fatta", "contatti_cerca", "youtube", "note_cerca", "note_leggi", "note_crea"} <= nomi,
   "strumenti nuovi per le app nuove")
ok(not {"attivita_elenco", "youtube", "note_cerca"} & {t["function"]["name"] for t in s.strumenti_per("mario")}, "e solo a chi le ha collegate")
stato_s = {"username": "sara", "conv_id": "c9"}
elenco = run(s.esegui(stato_s, "attivita_elenco", {}, None))
ok("Chiamare Luca (scade 20/12/2026)" in elenco and "Pane — integrale" in elenco and "### Spesa" in elenco, "elenca le cose da fare di tutte le liste")
tid = re.search(r"id (c\w+:L1\|T1)", elenco).group(1)
chiesto.clear()
r = run(s.esegui(stato_s, "attivita_aggiungi", {"titolo": "Comprare il regalo", "scadenza": "2026-12-23"}, no))
ok("NON" in r and not VISTO["tasks"] and chiesto[-1][0]["icona"].startswith("/static/connettori/google_tasks."), "aggiungere chiede (con l'icona dell'app)")
r = run(s.esegui(stato_s, "attivita_aggiungi", {"titolo": "Comprare il regalo", "scadenza": "2026-12-23"}, si))
ok("Aggiunta" in r and VISTO["tasks"][-1] == {"title": "Comprare il regalo", "notes": "", "due": "2026-12-23T00:00:00.000Z"}, "aggiunge nella lista principale, con la scadenza")
r = run(s.esegui(stato_s, "attivita_fatta", {"id": tid}, si))
ok("spuntata" in r and VISTO["fatte"][-1] == {"status": "completed"}, "spunta una cosa fatta")
contatti = run(s.esegui(stato_s, "contatti_cerca", {"cerca": "Giulia"}, None))
ok("Giulia Rossi · giulia@esempio.it · tel +39 333 1234567" in contatti and "Marco" not in contatti, "contatti Google (gli «altri contatti» non permessi non bloccano)")
run(s.esegui(stato_s, "contatti_cerca", {"cerca": "Giulia"}, None))
ok(VISTO["caldi"] == 1, "la ricerca nei contatti Google si «scalda» una volta sola")
ok("Marco Bianchi · marco@lavoro.it · tel +39 347 0000000" in run(s.esegui(stato_s, "contatti_cerca", {"cerca": "marco"}, None)),
   "contatti di Outlook")
video = run(s.esegui(stato_s, "youtube", {"azione": "cerca", "cosa": "carbonara"}, None))
ok("Carbonara perfetta — Cucina" in video and "https://www.youtube.com/watch?v=abc123" in video, "YouTube: video con link")
note = run(s.esegui(stato_s, "note_cerca", {"cerca": "viaggio"}, None))
ok("Idee viaggio" in note and "Ricette" not in note, "OneNote: cerca le pagine")
pid = re.search(r"id (c\w+:P1)", note).group(1)
letta = run(s.esegui(stato_s, "note_leggi", {"id": pid}, None))
ok("Lisbona a marzo" in letta and "x()" not in letta, "OneNote: legge il testo, senza script")
r = run(s.esegui(stato_s, "note_crea", {"titolo": "Spesa <casa>", "testo": "latte\npane"}, si))
ok("scritta" in r and "<title>Spesa &lt;casa&gt;</title>" in VISTO["onenote"][-1] and "<p>pane</p>" in VISTO["onenote"][-1],
   "OneNote: scrive la pagina (testo protetto)")
testo_jack = c.per_jack("sara")
ok("attivita_*" in testo_jack and "contatti" in testo_jack, "Jack sa usare cose da fare e contatti")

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
