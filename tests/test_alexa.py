import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", SECRET_KEY="prova-alexa")  # Niente servizi veri nelle prove
"""Alexa: collegamento dell'account (OAuth con Jack come fornitore), verifica della firma di Amazon con una
catena di certificati generata qui, risposte della skill, crediti, chat «Alexa» e risposte lente. Tutto finto."""
import asyncio, base64, datetime as dt, json, pathlib, re, sys, time
from urllib.parse import parse_qs, urlparse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import httpx
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID
from cryptography.x509.verification import Store
from fastapi.testclient import TestClient
from app import ai_router, alexa, auth, config, crediti, main, push, storage, users
ok = lambda cond, m: print(("OK  " if cond else "FAIL"), m) or (cond or sys.exit(1))

SKILL = "amzn1.ask.skill.prova"
config.SECRET_KEY = "prova-alexa"
config.ALEXA_SKILL_ID, config.ALEXA_CLIENT_ID, config.ALEXA_CLIENT_SECRET = SKILL, "jack-alexa", "segreto-alexa"
RITORNO = "https://pitangui.amazon.com/api/skill/link/M2PROVA"
CATENA = "https://s3.amazonaws.com/echo.api/echo-api-cert-prova.pem"
CATENA_FALSA = "https://s3.amazonaws.com/echo.api/echo-api-cert-falsa.pem"
users.registra("ada", "ada@esempio.it", "UnaPasswordLunga1", confermata=True)
users.registra("bruno", "bruno@esempio.it", "UnaPasswordLunga2", confermata=True)


# --- Una piccola autorita' di certificazione di prova, al posto di quella vera di Amazon
def certificato(nome, emittente=None, chiave_emittente=None, ca=False):
    chiave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    adesso = dt.datetime.now(dt.timezone.utc)
    soggetto = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, nome)])
    b = (x509.CertificateBuilder().subject_name(soggetto).issuer_name(emittente.subject if emittente else soggetto)
         .public_key(chiave.public_key()).serial_number(x509.random_serial_number())
         .not_valid_before(adesso - dt.timedelta(days=1)).not_valid_after(adesso + dt.timedelta(days=30))
         .add_extension(x509.SubjectKeyIdentifier.from_public_key(chiave.public_key()), critical=False))
    usi = dict(content_commitment=False, data_encipherment=False, key_agreement=False, encipher_only=False, decipher_only=False)
    if ca:
        b = (b.add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
             .add_extension(x509.KeyUsage(digital_signature=True, key_encipherment=False, key_cert_sign=True, crl_sign=True, **usi), critical=True))
    else:
        b = (b.add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
             .add_extension(x509.KeyUsage(digital_signature=True, key_encipherment=True, key_cert_sign=False, crl_sign=False, **usi), critical=True)
             .add_extension(x509.SubjectAlternativeName([x509.DNSName(nome)]), critical=False)
             .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
             .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(chiave_emittente.public_key()), critical=False))
    return b.sign(chiave_emittente or chiave, hashes.SHA256()), chiave


radice, chiave_radice = certificato("Radice di prova", ca=True)
foglia, chiave_foglia = certificato("echo-api.amazon.com", radice, chiave_radice)
falsa, chiave_falsa = certificato("non-amazon.esempio.it", radice, chiave_radice)
alexa._RADICI = Store([radice])
pem = lambda *cc: b"".join(c.public_bytes(serialization.Encoding.PEM) for c in cc)  # noqa: E731
VISTO = {"scaricate": 0, "progressive": [], "push": [], "domande": [], "prenotati": 0, "restituiti": 0}


def amazon(req: httpx.Request) -> httpx.Response:
    if req.url.host == "s3.amazonaws.com":
        VISTO["scaricate"] += 1
        return httpx.Response(200, content=pem(foglia, radice) if str(req.url) == CATENA else pem(falsa, radice))
    if req.url.host == "api.eu.amazonalexa.com" and req.url.path == "/v1/directives":
        VISTO["progressive"].append((req.headers["authorization"], json.loads(req.content)))
        return httpx.Response(204)
    return httpx.Response(404)


alexa.TRASPORTO = httpx.MockTransport(amazon)


def richiesta(tipo="IntentRequest", gettone="", domanda="", intento="DomandaIntent", attributi=None, skill=SKILL, quando=None):
    utente = {"userId": "amzn1.account.prova", **({"accessToken": gettone} if gettone else {})}
    d = {"version": "1.0",
         "session": {"new": True, "sessionId": "sess", "application": {"applicationId": skill}, "attributes": attributi or {}, "user": utente},
         "context": {"System": {"application": {"applicationId": skill}, "user": utente,
                                "apiEndpoint": "https://api.eu.amazonalexa.com", "apiAccessToken": "gettone-api"}},
         "request": {"type": tipo, "requestId": "amzn1.echo-api.request.1", "locale": "it-IT",
                     "timestamp": (quando or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")}}
    if tipo == "IntentRequest":
        d["request"]["intent"] = {"name": intento, "slots": {"domanda": {"name": "domanda", **({"value": domanda} if domanda else {})}}}
    return d


def firmata(dati, chiave=chiave_foglia, catena=CATENA):
    corpo = json.dumps(dati).encode()
    firma = base64.b64encode(chiave.sign(corpo, padding.PKCS1v15(), hashes.SHA256())).decode()
    return corpo, {"SignatureCertChainUrl": catena, "Signature-256": firma, "Content-Type": "application/json"}


def verifica(dati, **kw):
    corpo, intestazioni = firmata(dati, **kw)
    return asyncio.run(alexa.verifica(corpo, httpx.Headers(intestazioni)))


def rifiutata(corpo, intestazioni):
    try:
        asyncio.run(alexa.verifica(corpo, httpx.Headers(intestazioni)))
        return False
    except alexa.ErroreAlexa:
        return True


# --- Firma di Amazon
ok(verifica(richiesta("LaunchRequest"))["request"]["type"] == "LaunchRequest", "richiesta firmata da Amazon: accettata")
verifica(richiesta("LaunchRequest"))
ok(VISTO["scaricate"] == 1, "la catena dei certificati si scarica una volta e resta in memoria")
corpo, intest = firmata(richiesta("LaunchRequest"))
ok(rifiutata(corpo.replace(b"LaunchRequest", b"IntentRequest"), intest), "corpo cambiato dopo la firma: rifiutata")
ok(rifiutata(corpo, {**intest, "Signature-256": ""}), "senza firma: rifiutata")
ok(rifiutata(*firmata(richiesta("LaunchRequest"), chiave=chiave_falsa)), "firmata con un'altra chiave: rifiutata")
ok(rifiutata(*firmata(richiesta("LaunchRequest"), chiave=chiave_falsa, catena=CATENA_FALSA)),
   "certificato valido ma non di echo-api.amazon.com: rifiutata")
vecchia = dt.datetime.now(dt.timezone.utc) - dt.timedelta(seconds=200)
ok(rifiutata(*firmata(richiesta("LaunchRequest", quando=vecchia))), "richiesta di piu' di 150 secondi fa: rifiutata")
ok(rifiutata(*firmata(richiesta("LaunchRequest", skill="amzn1.ask.skill.altra"))), "skill di qualcun altro: rifiutata")
for sbagliato in ("http://s3.amazonaws.com/echo.api/c.pem", "https://notamazon.com/echo.api/c.pem", "https://s3.amazonaws.com/EcHo.aPi/c.pem",
                  "https://s3.amazonaws.com/invalid.path/c.pem", "https://s3.amazonaws.com:563/echo.api/c.pem",
                  "https://s3.amazonaws.com/echo.api/../invalid.path/c.pem"):
    ok(not alexa.indirizzo_catena_valido(sbagliato), f"indirizzo della catena rifiutato: {sbagliato}")
ok(alexa.indirizzo_catena_valido("https://s3.amazonaws.com:443/echo.api/../echo.api/c.pem")
   and alexa.indirizzo_catena_valido("HTTPS://s3.AmazonAWS.com/echo.api/c.pem"), "indirizzi validi secondo Amazon")
ok(rifiutata(*firmata(richiesta("LaunchRequest"), catena="https://s3.amazonaws.com/altro/c.pem")), "catena fuori da /echo.api/: rifiutata")

# --- Collegamento dell'account (OAuth: Jack fornitore)
ok(alexa.ritorno_valido(RITORNO) and alexa.ritorno_valido("https://layla.amazon.com/api/skill/link/X")
   and alexa.ritorno_valido("https://alexa.amazon.co.jp/api/skill/link/X"), "ritorni di Amazon accettati (tre regioni)")
for sbagliato in ("https://pitangui.amazon.com.cattivo.it/api/skill/link/X", "http://pitangui.amazon.com/api/skill/link/X",
                  "https://pitangui.amazon.com/altro", "https://utente@pitangui.amazon.com/api/skill/link/X", "https://cattivo.it/api/skill/link/X"):
    ok(not alexa.ritorno_valido(sbagliato), f"ritorno rifiutato: {sbagliato}")
web = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
domanda = {"client_id": "jack-alexa", "redirect_uri": RITORNO, "state": "stato-amazon", "response_type": "code"}
r = web.get("/alexa/collega", params={**domanda, "client_id": "altro"})
ok(r.status_code == 400 and "Non collegato" in r.text and "<form" not in r.text and "client" not in r.text,
   "client sconosciuto: niente pagina di consenso, e niente parole da tecnici")
r = web.get("/alexa/collega", params={**domanda, "redirect_uri": "https://cattivo.it/api/skill/link/X"})
ok(r.status_code == 400, "ritorno non di Amazon: niente pagina di consenso")
r = web.get("/alexa/collega", params=domanda)
ok(r.status_code == 303 and r.headers["location"] == "/" and alexa.COOKIE_DOPO in web.cookies, "senza accesso: prima si entra in Jack")
web.cookies.set(auth.COOKIE_NAME, auth.create_session_token("ada"))
r = web.get("/chat")
dopo = urlparse(r.headers["location"])
ok(r.status_code == 303 and dopo.path == "/alexa/collega" and parse_qs(dopo.query)["state"] == ["stato-amazon"]
   and alexa.COOKIE_DOPO not in web.cookies, "dopo l'accesso /chat riporta alla pagina di Alexa, una volta sola")
r = web.get("/chat")
ok(r.status_code == 200, "poi /chat torna normale")
r = web.get("/alexa/collega", params=domanda)
firma = re.search(r'name="firma" value="([^"]+)"', r.text).group(1)
ok(r.status_code == 200 and "Collegare Alexa a Jack?" in r.text and "ada" in r.text and r.headers["x-frame-options"] == "DENY"
   and "frame-ancestors 'none'" in r.headers["content-security-policy"], "pagina «Collegare Alexa?» protetta (niente cornici)")
ok("/static/accesso.css" in r.text and "/static/aspetto.js" in r.text and "/static/connettori/alexa.svg" in r.text and "<style" not in r.text,
   "ed e' nello stile di Jack, col tema scelto, come la pagina di accesso")
r = web.post("/alexa/collega", data={"redirect_uri": RITORNO, "state": "stato-amazon", "firma": firma, "scelta": "no"})
q = parse_qs(urlparse(r.headers["location"]).query)
ok(r.headers["location"].startswith(RITORNO) and q == {"error": ["access_denied"], "state": ["stato-amazon"]}, "Annulla: Amazon sa che non e' collegato")
r = web.post("/alexa/collega", data={"redirect_uri": "https://layla.amazon.com/api/skill/link/X", "state": "stato-amazon", "firma": firma,
                                     "scelta": "si"})
ok(r.status_code == 400, "la firma del modulo vale solo per quel ritorno")
altro = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
altro.cookies.set(auth.COOKIE_NAME, auth.create_session_token("bruno"))
r = altro.post("/alexa/collega", data={"redirect_uri": RITORNO, "state": "stato-amazon", "firma": firma, "scelta": "si"})
ok(r.status_code == 400, "un altro account non puo' usare il modulo di Ada")
r = web.post("/alexa/collega", data={"redirect_uri": RITORNO, "state": "stato-amazon", "firma": firma, "scelta": "si"})
q = parse_qs(urlparse(r.headers["location"]).query)
codice = q["code"][0]
ok(r.status_code == 303 and r.headers["location"].startswith(RITORNO + "?") and q["state"] == ["stato-amazon"] and len(codice) > 30,
   "Consenti: codice monouso ad Amazon")
basic = {"Authorization": "Basic " + base64.b64encode(b"jack-alexa:segreto-alexa").decode()}
r = web.post("/alexa/token", data={"grant_type": "authorization_code", "code": codice, "redirect_uri": RITORNO},
             headers={"Authorization": "Basic " + base64.b64encode(b"jack-alexa:sbagliato").decode()})
ok(r.status_code == 401 and r.json()["error"] == "invalid_client", "chiave di Amazon sbagliata: rifiutata")
r = web.post("/alexa/token", data={"grant_type": "authorization_code", "code": codice, "redirect_uri": RITORNO}, headers=basic)
g = r.json()
ok(r.status_code == 200 and g["token_type"] == "Bearer" and g["expires_in"] == 3600 and g["refresh_token"] and r.headers["cache-control"] == "no-store",
   "il codice diventa gettoni (chiave in Basic)")
r = web.post("/alexa/token", data={"grant_type": "authorization_code", "code": codice, "redirect_uri": RITORNO}, headers=basic)
ok(r.status_code == 400 and r.json()["error"] == "invalid_grant", "lo stesso codice non vale due volte")
ok(alexa.chi_e(g["access_token"]) == "ada" and alexa.stato("ada")["collegata"] and not alexa.stato("bruno")["collegata"], "il gettone porta ad Ada")
ok(web.get("/api/connettori").json()["alexa"] == {"attiva": True, "collegata": True, "dal": alexa.stato("ada")["dal"]},
   "Impostazioni › Connettori sanno che Alexa e' collegata")
# In prova (Amazon non l'ha ancora approvata): «Presto» per chi non e' invitato, che nell'app Alexa non la troverebbe.
from app import connettori
ok(not alexa.stato("bruno")["attiva"] and not connettori.attivo("alexa"), "skill in prova: agli altri Jack dice «Presto»")
config.ALEXA_PUBBLICA = True
ok(alexa.stato("bruno") == {"attiva": True, "collegata": False, "dal": ""} and connettori.attivo("alexa"), "skill approvata: i passi li vedono tutti")
config.ALEXA_PUBBLICA = False
r = web.post("/alexa/token", data={"grant_type": "refresh_token", "refresh_token": g["refresh_token"],
                                   "client_id": "jack-alexa", "client_secret": "segreto-alexa"})
g2 = r.json()
ok(r.status_code == 200 and alexa.chi_e(g2["access_token"]) == "ada", "rinnovo (chiave nel corpo)")
ok(alexa.chi_e("inventato") == "" and alexa.chi_e(g["refresh_token"]) == "", "gettoni inventati o di rinnovo non aprono Jack")

# --- La skill: risposte
config_risposte = {"testo": "**Domani** hai il dentista alle 10. [Dettagli](https://cal.esempio/1) 🦷", "attesa": 0.0, "errore": False}


async def jack_finto(storia, messaggio, **kw):
    VISTO["domande"].append((messaggio, kw.get("vocale"), kw.get("username"), kw.get("conv_id_corrente"), len(storia)))
    VISTO["riservata"] = kw.get("riservata")
    await asyncio.sleep(config_risposte["attesa"])
    if config_risposte["errore"]:
        raise ai_router.AIRouterError("servizi pieni")
    return {"reply": config_risposte["testo"], "passi": [], "fonti": []}


def prenota(utente, tipo="chat"):
    if utente == "bruno":
        raise crediti.Esauriti("Hai finito i messaggi di oggi: tornano domani alle 9.")
    VISTO["prenotati"] += 1
    return {}


ai_router.chat_completion = jack_finto
crediti.prenota_messaggio = prenota
crediti.restituisci_messaggio = lambda u, t="chat": VISTO.__setitem__("restituiti", VISTO["restituiti"] + 1)
push.manda = lambda u, titolo, corpo, url="/": VISTO["push"].append((u, corpo, url)) or 1
gestisci = lambda dati: asyncio.run(alexa.gestisci(dati, time.monotonic()))  # noqa: E731
parla = lambda r: r["response"]["outputSpeech"]["text"]  # noqa: E731

r = gestisci(richiesta("SessionEndedRequest", gettone=g2["access_token"]))
ok(r == {"version": "1.0", "response": {}}, "fine sessione: risposta vuota")
r = gestisci(richiesta("LaunchRequest"))
ok(r["response"]["card"] == {"type": "LinkAccount"} and r["response"]["shouldEndSession"], "senza account collegato: scheda per collegarlo")
corpo, intest = firmata(richiesta("LaunchRequest", gettone=g2["access_token"]))
r = web.post("/alexa", content=corpo, headers=intest)
ok(r.status_code == 200 and "Ciao, sono Jack" in parla(r.json()) and not r.json()["response"]["shouldEndSession"]
   and r.json()["sessionAttributes"]["aperta"], "«Alexa, apri Jack»: saluta e aspetta la domanda")
ok(web.post("/alexa", content=corpo, headers={**intest, "Signature-256": base64.b64encode(b"x" * 256).decode()}).status_code == 400,
   "POST /alexa senza firma valida: 400")
r = gestisci(richiesta(gettone=g2["access_token"], domanda="cosa ho domani", attributi={"aperta": True}))
ok(parla(r) == "Domani hai il dentista alle 10. Dettagli" and not r["response"]["shouldEndSession"] and r["response"]["reprompt"],
   "risposta a voce senza markdown, link ed emoji; la sessione aperta resta aperta")
domanda_fatta = VISTO["domande"][-1]
ok(domanda_fatta[:3] == ("cosa ho domani", True, "ada") and VISTO["prenotati"] == 1, "Jack risponde a voce, per Ada, e consuma un messaggio")
conv = r["sessionAttributes"]["conv"]
c_dati = storage.ottieni_conversazione("ada", conv)
messaggi = storage.messaggi_per_ai(conv)
ok(c_dati and c_dati.get("title") == "Alexa" and [m["role"] for m in messaggi] == ["user", "assistant"] and "cosa ho domani" in messaggi[0]["content"],
   "domanda e risposta restano nella chat «Alexa»")
r = gestisci(richiesta(gettone=g2["access_token"], domanda="e dopodomani?"))
ok(r["sessionAttributes"]["conv"] == conv and VISTO["domande"][-1][4] == 2 and r["response"]["shouldEndSession"],
   "domanda secca poco dopo: stessa chat (Jack ricorda), e Alexa chiude")
ok(VISTO["riservata"] is False, "una chat come le altre")
storage.salva_messaggio(conv, "assistant", "La posta dice che il pacco arriva martedì.", None, {"azioni": ["posta_leggi"], "riservato": True})
gestisci(richiesta(gettone=g2["access_token"], domanda="e chi lo consegna?"))
ok(VISTO["riservata"] is True, "dopo una mail letta la chat e' riservata: solo le AI che non addestrano coi testi")
r = gestisci(richiesta(gettone=g2["access_token"], domanda="ciao", attributi={"conv": "conv-di-qualcun-altro"}))
ok(r["sessionAttributes"]["conv"] == conv, "una chat che non e' di Ada non si usa mai")
ok("A presto" in parla(gestisci(richiesta(gettone=g2["access_token"], intento="AMAZON.StopIntent"))), "Stop: saluta e chiude")
r = gestisci(richiesta(gettone=g2["access_token"], intento="AMAZON.HelpIntent"))
ok("Chiedimi" in parla(r) and not r["response"]["shouldEndSession"], "Aiuto: esempi e resta in ascolto")
r = gestisci(richiesta(gettone=g2["access_token"], intento="AMAZON.FallbackIntent"))
ok("ripeti" in parla(r) and not r["response"]["shouldEndSession"], "non capito: chiede di ripetere")
config_risposte["testo"] = "Parola " * 600
ok(len(parla(gestisci(richiesta(gettone=g2["access_token"], domanda="raccontami tutto")))) < 1600, "risposte lunghe: Alexa ne legge un pezzo, il resto e' in chat")

# --- Errori, crediti finiti, risposte lente
config_risposte["errore"] = True
prima = VISTO["restituiti"]
r = gestisci(richiesta(gettone=g2["access_token"], domanda="ciao"))
ok("Non sono riuscito" in parla(r) and VISTO["restituiti"] == prima + 1, "Jack non risponde: lo dice e il messaggio torna")
config_risposte.update(errore=False, testo="Ecco la ricerca completa.", attesa=0.6)
alexa.TEMPO_RISPOSTA, alexa.ATTESA_PRIMA_DI_AVVISARE = 0.3, 0.05


async def lenta():
    r = await alexa.gestisci(richiesta(gettone=g2["access_token"], domanda="cerca voli per Lisbona"), time.monotonic())
    await asyncio.gather(*list(alexa._IN_CORSO))
    return r

r = asyncio.run(lenta())
ok("chat Alexa" in parla(r) and VISTO["progressive"] and VISTO["progressive"][-1][0] == "Bearer gettone-api"
   and VISTO["progressive"][-1][1]["directive"]["type"] == "VoicePlayer.Speak", "risposta lenta: «ci penso» subito, poi Alexa rimanda alla chat")
ok(VISTO["push"] and VISTO["push"][-1][0] == "ada" and "Ecco la ricerca completa" in VISTO["push"][-1][1]
   and storage.messaggi_per_ai(conv)[-1]["content"] == "Ecco la ricerca completa.", "la risposta arriva comunque in chat, con una notifica")

# --- Scollegare: tutti i gettoni dati ad Amazon smettono di valere
bruno = alexa._gettoni("bruno", alexa._segna_collegata("bruno"))
ok("finito i messaggi" in parla(gestisci(richiesta(gettone=bruno["access_token"], domanda="ciao"))), "crediti finiti: Alexa lo dice")
ok(web.delete("/api/alexa").json() == {"ok": True} and not alexa.stato("ada")["collegata"], "Scollega Alexa")
ok(alexa.chi_e(g2["access_token"]) == "" and gestisci(richiesta("LaunchRequest", gettone=g2["access_token"]))["response"].get("card")
   == {"type": "LinkAccount"}, "dopo Scollega il vecchio gettone non apre piu' Jack")
r = web.post("/alexa/token", data={"grant_type": "refresh_token", "refresh_token": g2["refresh_token"]}, headers=basic)
ok(r.status_code == 400 and r.json()["error"] == "invalid_grant", "e non si puo' nemmeno rinnovare")
ok(alexa.chi_e(bruno["access_token"]) == "bruno", "scollegare Ada non tocca Bruno")
codice = alexa.nuovo_codice("ada", RITORNO)
nuovi = alexa.scambia("authorization_code", codice, RITORNO)
ok(alexa.chi_e(nuovi["access_token"]) == "ada" and alexa.chi_e(g2["access_token"]) == "", "ricollegando valgono solo i gettoni nuovi")
for _ in range(20):
    web.post("/alexa/token", data={"grant_type": "refresh_token"}, headers={"Authorization": "Basic eDp5"})
ok(web.post("/alexa/token", data={"grant_type": "refresh_token"}, headers=basic).status_code == 429, "troppe chiavi sbagliate: si rallenta")
ok(alexa.per_voce("```py\nx=1\n```") == "(ti ho scritto del codice in chat)", "il codice non si legge ad alta voce")
config.ALEXA_SKILL_ID = ""
ok(not alexa.attivo() and web.get("/alexa/collega", params=domanda).status_code == 400, "senza chiavi Alexa resta spenta")
print("tutto ok")
