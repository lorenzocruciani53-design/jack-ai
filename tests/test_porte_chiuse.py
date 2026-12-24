"""Le porte dell'account (23/12/2026): un accesso copiato non sopravvive a un cambio di password, il codice in due passaggi
non si indovina cambiando rete, il link della conferma non fa entrare chi non si e' iscritto, Google e Alexa si collegano solo
con la password, e nessun link fa entrare qualcuno nell'account di un altro. Niente servizi e dati veri."""
import os
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", SMTP_HOST="", STRIPE_SECRET_KEY="",
                  SITE_URL="https://jack.prova", RENDER_EXTERNAL_URL="", OPENROUTER_API_KEY="x", GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET="",
                  APPLE_CLIENT_ID="", ALEXA_SKILL_ID="", ALEXA_CLIENT_SECRET="", AMMINISTRATORI="", JACK_PERSONALE="")
os.environ.setdefault("SECRET_KEY", "k")
import asyncio, pathlib, re, sys, time, warnings
from urllib.parse import parse_qs, urlparse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
from fastapi.testclient import TestClient
from app import (accesso_esterno, alexa, auth, config, conferme, dispositivi, diretta, due_passaggi, email_sender, gestione, main, preferenze,
                 rotte_accesso, users)

assert not config.SUPABASE_URL
conti = {"ok": 0, "fail": 0}


def ver(cond, nome, extra=""):
    conti["ok" if cond else "fail"] += 1
    print(("OK  " if cond else "FAIL") + " " + nome + ("" if cond else f"  {extra}"))


avvisi, link = [], []
email_sender.servizio_configurato = lambda: "prova"
conferme.serve = lambda username: False  # qui niente codice via email per cambiare la password: lo prova test_conferme
vero_avvisa = conferme.avvisa
conferme.avvisa = lambda username, tipo, base="", dettaglio="", a="": avvisi.append((username, tipo, dettaglio))


async def link_finto(destinatario, indirizzo, cambio=False):
    link.append(indirizzo.rsplit("/", 1)[-1])

email_sender.invia_email_conferma = email_sender.invia_email_reset = link_finto


def browser(**testate) -> TestClient:
    return TestClient(main.app, follow_redirects=False, base_url="https://testserver", headers=testate)


def entra(chi: str, password: str = "password-123") -> TestClient:
    c = browser()
    assert c.post("/login", data={"username": chi, "password": password}).headers.get("location") == "/chat"
    c.post("/api/presenza", json={"secondi": 0})
    return c


def copia_di(c: TestClient) -> TestClient:
    """Chi ha copiato il cookie di quel browser."""
    ladro = browser()
    ladro.cookies.set(auth.COOKIE_NAME, c.cookies.get(auth.COOKIE_NAME))
    return ladro


dentro = lambda c: c.get("/api/whoami").status_code == 200  # noqa: E731

# ------------------------------------------------------------------ un accesso copiato
users.registra("rita", "rita@prova.it", "password-123", confermata=True)
mio, telefono = entra("rita"), entra("rita")
ladro = copia_di(mio)
prima = auth.read_session(mio.cookies.get(auth.COOKIE_NAME))
ver(dentro(ladro), "chi copia il cookie e' dentro (e' quello che si vuole poter chiudere)")
r = mio.post("/api/cambia-password", json={"attuale": "password-123", "nuova": "password-456"})
ver(r.status_code == 200 and r.json()["scollegati"] == 1, "password cambiata: era collegato un altro dispositivo", r.text)
ver(dentro(mio) and not dentro(telefono), "chi l'ha cambiata resta dentro, l'altro dispositivo esce")
ver(not dentro(ladro), "e fuori anche chi aveva copiato il cookie proprio di questo dispositivo")
dopo = auth.read_session(mio.cookies.get(auth.COOKIE_NAME))
ver(dopo["s"] != prima["s"], "questo dispositivo ha un identificativo nuovo")
elenco = mio.get("/api/dispositivi").json()["dispositivi"]
ver(len(elenco) == 1 and elenco[0]["questo"] and elenco[0]["nome"], "nell'elenco c'e' una volta sola, col suo nome", elenco)
# Un cookie del vecchio identificativo, firmato un istante dopo (la pagina si stava rinnovando proprio in quel momento).
ladro.cookies.set(auth.COOKIE_NAME, auth.create_session_token("rita", prima["s"]))
ver(not dentro(ladro), "il vecchio identificativo non vale piu', nemmeno firmato un istante dopo")

mio.post("/api/presenza", json={"secondi": 0})
ladro = copia_di(mio)
r = mio.post("/api/esci-ovunque", json={})
ver(r.status_code == 200 and dentro(mio) and not dentro(ladro), "«esci da tutti gli altri dispositivi»: fuori anche la copia di questo", r.text)

# Chi non ha una password: «esci ovunque» non fa sembrare appena entrato chi e' dentro da un pezzo.
users.registra("gino", "gino@prova.it", None, confermata=True)
vecchia = browser()
vecchia.cookies.set(auth.COOKIE_NAME, auth.create_session_token("gino", "g1", time.time() - 7200))
ver(vecchia.post("/api/memoria/cancella-tutto", json={}).status_code == 401, "dentro da due ore senza password: le cose delicate no")
vecchia.post("/api/esci-ovunque", json={})
ver(dentro(vecchia) and vecchia.post("/api/memoria/cancella-tutto", json={}).status_code == 401, "...e «esci ovunque» non lo cambia")

# La pagina lasciata aperta dal ladro perde il filo delle risposte.
async def filo_tagliato():
    visti = []

    async def leggi():
        async for pezzo in diretta.flusso("rita", "pagina-del-ladro"):
            visti.append(pezzo)

    lettore = asyncio.create_task(leggi())
    await asyncio.sleep(0.05)
    diretta.stacca("rita")
    await asyncio.wait_for(lettore, 2)
    return bool(visti) and not diretta._PAGINE.get("rita")

ver(asyncio.run(filo_tagliato()), "le pagine aperte si staccano e devono rientrare")

# Chi gestisce Jack: «scollega da tutti» prende anche Alexa e i PC.
preferenze.aggiorna_interni("rita", lambda d: d.update(_alexa={"collegata": True, "gen": 3, "dal": "x"}))
generazione = int(preferenze.interni("rita").get("_pc_gen") or 0)
esito = asyncio.run(gestione.agisci("capo", "rita", "esci-ovunque"))
interni = preferenze.interni("rita")
ver(not dentro(mio) and not interni["_alexa"]["collegata"] and interni["_pc_gen"] == generazione + 1 and "2 dispositivi" in esito,
    "chi gestisce Jack scollega tutto: browser, Alexa e PC", esito)

# ------------------------------------------------------------------ due passaggi: il codice non si indovina cambiando rete
users.registra("dora", "dora@prova.it", "password-123", confermata=True)
segreto, _ = due_passaggi.inizia("dora")
passo = lambda: int(time.time() // 30)  # noqa: E731
due_passaggi.conferma("dora", due_passaggi._codice(segreto, passo()))
reti = iter(range(10_000))
rete_vera = rotte_accesso._indirizzo_client
rotte_accesso._indirizzo_client = lambda request: f"rete-{next(reti)}"  # ogni richiesta da una rete diversa
buono = lambda: due_passaggi._codice(segreto, passo())  # noqa: E731


def prova_codice(codice: str, password: str = "password-123"):
    """Un browser nuovo ogni volta: la password, e poi (se era giusta) il codice nella sua pagina. Senza codice si ferma li'."""
    b = browser()
    r = b.post("/login", data={"username": "dora", "password": password})
    return b.post("/login/codice", data={"codice": codice}) if codice else r


for _ in range(8):
    prova_codice("", "sbagliata")
    prova_codice("000000", "sbagliata")
ver(not avvisi or avvisi[-1][1] != "codici-sbagliati", "chi non sa la password non arriva ai codici: nessuna pausa per il padrone")
avvisi.clear()
ver([prova_codice("").headers.get("location") for _ in range(7)] == ["/?modo=codice"] * 7, "la password giusta senza codice non conta come errore")
falso = "000000" if buono() != "000000" else "111111"
esiti = [prova_codice(falso).status_code for _ in range(7)]
ver(esiti == [401] * 5 + [429] * 2, "cinque codici sbagliati, ognuno da una rete diversa: poi l'account aspetta", esiti)
ver(prova_codice(buono()).status_code == 429, "in pausa non passa nemmeno il codice giusto")
ver(avvisi == [("dora", "codici-sbagliati", "")], "il padrone lo sa per email, una volta: qualcuno ha la sua password", avvisi)
# Una password sola e tanti codici, senza riscriverla: la pausa e' la stessa (e anche con Google o col link).
meta = browser()
rotte_accesso._aspetta(type("R", (), {"set_cookie": lambda s, nome, valore, **k: meta.cookies.set(nome, valore)})(), rotte_accesso._ATTESA_CODICE, "dora")
ver(meta.post("/login/codice", data={"codice": buono()}).status_code == 429, "la stessa pausa vale sulla pagina del codice")
# Il padrone sceglie una password nuova dal link: non aspetta per colpa di chi sbagliava, e chi era a meta' strada e' fuori.
gettone = users.genera_reset("dora")
r = browser().post(f"/reset-password/{gettone}", data={"password": "password-nuova"})
ver(r.headers["location"] == "/?ok=password-cambiata", "password nuova dal link", r.headers)
ver(meta.post("/login/codice", data={"codice": buono()}).headers.get("location") == "/?errore=codice-scaduto",
    "chi aveva passato il primo passaggio con la password vecchia ricomincia da capo")
due_passaggi._contatore_giusto.__globals__["time"].sleep(0)
preferenze.aggiorna_interni("dora", lambda d: d["_2fa"].pop("ultimo", None))
ver(prova_codice(buono(), "password-nuova").headers.get("location") == "/chat", "e il padrone entra subito")
rotte_accesso._indirizzo_client = rete_vera

# ------------------------------------------------------------------ il link della conferma
CHROME = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"


def iscrivi(email: str, password: str = "password-123"):
    c = browser(**{"user-agent": CHROME})
    rotte_accesso._REGISTRAZIONI.clear()
    r = c.post("/registrati", data={"accetto": "1", "email": email, "password": password})
    assert r.status_code == 200 and 'data-modo="inviata"' in r.text, r.status_code
    return c, link[-1]


pc, gettone = iscrivi("anna@prova.it")
ver(pc.get("/conferma/pronta").json() == {"aspetta": True, "pronta": False}, "la pagina «Controlla la tua email» aspetta")
ver(pc.get("/conferma").headers["location"] == "/" and not dentro(pc), "prima della conferma non si entra")
r = pc.get(f"/conferma/{gettone}")
ver(r.headers["location"] == "/chat" and dentro(pc), "stesso browser: il link conferma e fa entrare, come sempre")
ver(pc.get("/conferma").headers["location"] == "/", "il segno dell'iscrizione vale una volta")
# Confermata da un'altra parte, e intanto da qui si entra con la password: il segno non resta li' ad aspettare il prossimo.
pc, gettone = iscrivi("ivo@prova.it")
browser().post(f"/conferma/{gettone}/scelta", data={"scelta": "si"})
pc.post("/login", data={"username": "ivo", "password": "password-123"})
ver(dentro(pc) and list(pc.cookies.keys()) == [auth.COOKIE_NAME] or sorted(pc.cookies.keys()) == sorted([auth.COOKIE_NAME, "jack_noto"]), "entrando il segno dell'iscrizione si toglie", list(pc.cookies.keys()))
pc.get("/logout")
ver(pc.get("/conferma").headers["location"] == "/" and not dentro(pc), "e dopo «Esci» non si rientra da /conferma")

pc, gettone = iscrivi("bice@prova.it")
altrove = browser()
r = altrove.get(f"/conferma/{gettone}")
ver(r.status_code == 200 and 'data-modo="sei-tu"' in r.text and "bice@prova.it" in r.text and "Chrome su Windows" in r.text,
    "da un'altra parte: «sei stato tu?», con quando e da dove", r.status_code)
ver(not users.email_confermata(users.ottieni_utente("bice")) and altrove.get(f"/conferma/{gettone}").status_code == 200,
    "aprire il link (o farlo aprire a un antivirus della posta) non conferma niente")
r = altrove.post(f"/conferma/{gettone}/scelta", data={"scelta": "si"})
ver(r.headers["location"] == "/?ok=email-confermata" and not dentro(altrove), "«Sì, sono io»: email confermata, ma da li' non si entra", r.headers)
ver(pc.get("/conferma/pronta").json()["pronta"] and pc.get("/conferma").headers["location"] == "/chat" and dentro(pc),
    "dove si e' iscritto entra da solo")
ver(altrove.post(f"/conferma/{gettone}/scelta", data={"scelta": "no"}).headers["location"] == "/?errore=link-scaduto"
    and users.ottieni_utente("bice"), "un link gia' usato non cancella piu' niente")

# Qualcuno si iscrive con l'email di un altro: il padrone dell'email dice di no.
ladro, gettone = iscrivi("carla@prova.it", "password-del-ladro")
r = browser().post(f"/conferma/{gettone}/scelta", data={"scelta": "no"})
ver(r.headers["location"] == "/?ok=non-confermata" and users.trova_da_email("carla@prova.it") is None and not preferenze.interni("carla"),
    "«No, non sono io»: quell'account sparisce")
carla, gettone = iscrivi("carla@prova.it")
carla.get(f"/conferma/{gettone}")
ver(dentro(carla) and users.trova_da_email("carla@prova.it")["username"] == "carla", "Carla poi si iscrive davvero, con lo stesso nome")
ver(not ladro.get("/conferma/pronta").json()["aspetta"] and ladro.get("/conferma").headers["location"] == "/" and not dentro(ladro),
    "e chi ci aveva provato prima non entra nel suo account")

# Il segno dell'iscrizione non scavalca un cambio di password.
pc, gettone = iscrivi("dina@prova.it")
browser().post(f"/conferma/{gettone}/scelta", data={"scelta": "si"})
browser().post(f"/reset-password/{users.genera_reset('dina')}", data={"password": "password-nuova"})
ver(pc.get("/conferma").headers["location"] == "/" and not dentro(pc), "password cambiata nel frattempo: il vecchio browser non entra")

# Cambio di email aperto da chi non e' dentro.
gettone = users.nuova_conferma("dina", "sbagliata@prova.it")
r = browser().post(f"/conferma/{gettone}/scelta", data={"scelta": "no"})
ver(r.headers["location"] == "/?ok=email-rifiutata" and users.ottieni_utente("dina")["email"] == "dina@prova.it"
    and users.consuma_conferma(gettone)[0] is None, "email scritta male: chi la riceve dice di no, e non succede niente")
ver(browser().post(f"/conferma/{gettone}/scelta", data={"scelta": "si"}).headers["location"] == "/?errore=link-scaduto", "e il link non vale piu'")

# ------------------------------------------------------------------ Google: per collegarlo serve la password
config.GOOGLE_CLIENT_ID, config.GOOGLE_CLIENT_SECRET = "id-prova", "segreto"
identita = {"sub": "google-del-ladro", "email": ""}


async def identita_finta(request, fornitore, codice):
    return identita["sub"], identita["email"]

accesso_esterno.identita = identita_finta
stato = lambda r: parse_qs(urlparse(r.headers["location"]).query)["state"][0]  # noqa: E731
users.registra("elsa", "elsa@prova.it", "password-123", confermata=True)
elsa = entra("elsa")
trovato_aperto = copia_di(elsa)
r = trovato_aperto.get("/auth/google?collega=1")
ver(r.headers["location"] == "/chat?account=non-riuscito", "Jack trovato aperto: collegare un Google senza password non parte", r.headers["location"])
r = trovato_aperto.post("/api/collega-accesso", json={"fornitore": "google", "password": "provo"})
ver(r.status_code == 401 and users.trova_da_accesso("google", "google-del-ladro") is None, "con la password sbagliata nemmeno", r.status_code)
avvisi.clear()
r = elsa.post("/api/collega-accesso", json={"fornitore": "google", "password": "password-123"})
vai = r.json()["vai"]
ver(entra("rita", "password-456").get(vai).headers["location"] == "/chat?account=non-riuscito", "quel permesso non vale per un altro account")
ver(entra("elsa").get(vai).headers["location"] == "/chat?account=non-riuscito", "ne' da un altro dispositivo")
ver(elsa.get(vai.replace("/auth/google", "/auth/apple")).headers["location"].startswith("/chat?account=non-"), "ne' per Apple")
identita["sub"] = "google-di-elsa"
r = elsa.get("/auth/google/callback", params={"code": "x", "state": stato(elsa.get(vai))})
ver(r.headers["location"] == "/chat?account=google-collegato" and users.trova_da_accesso("google", "google-di-elsa")["username"] == "elsa",
    "con la password giusta si collega", r.headers["location"])
ver(("elsa", "collegato", "Google") in avvisi, "e parte l'email che lo dice", avvisi)
vera_durata, accesso_esterno._COLLEGA_VALE = accesso_esterno._COLLEGA_VALE, -1
ver(elsa.get(vai).headers["location"] == "/chat?account=non-riuscito", "il permesso scade")
accesso_esterno._COLLEGA_VALE = vera_durata
# Entrato con Google in un account che c'era gia' (stessa email): si collega da solo, e il padrone lo sa.
users.registra("fede", "fede@prova.it", "password-123", confermata=True)
identita.update(sub="google-di-fede", email="fede@prova.it")
avvisi.clear()
f = browser()
f.get("/auth/google/callback", params={"code": "x", "state": stato(f.get("/auth/google"))})
ver(dentro(f) and ("fede", "collegato", "Google") in avvisi, "Google si aggancia da solo a un account con la stessa email: parte l'avviso", avvisi)
avvisi.clear()
f = browser()
f.get("/auth/google/callback", params={"code": "x", "state": stato(f.get("/auth/google"))})
ver(dentro(f) and not [a for a in avvisi if a[1] == "collegato"], "dalla volta dopo no", avvisi)
# Qualcuno si iscrive con l'email di un altro e aspetta; il padrone entra con Google: quell'account e' suo, e chi aspettava resta fuori.
ladro, gettone = iscrivi("lia@prova.it", "password-del-ladro")
identita.update(sub="google-di-lia", email="lia@prova.it")
lia = browser()
lia.get("/auth/google/callback", params={"code": "x", "state": stato(lia.get("/auth/google"))})
ver(dentro(lia) and not users.ha_password(users.trova_da_email("lia@prova.it")), "il padrone entra con Google, e la password scelta da un altro non c'e' piu'")
ver(not ladro.get("/conferma/pronta").json()["pronta"] and ladro.get("/conferma").headers["location"] == "/" and not dentro(ladro),
    "chi si era iscritto al posto suo non ci entra")
browser().post(f"/conferma/{gettone}/scelta", data={"scelta": "no"})
ver(dentro(lia) and users.trova_da_email("lia@prova.it"), "e il «No» premuto dopo, su quella vecchia email, non cancella l'account di chi e' entrato")

# ------------------------------------------------------------------ Alexa
config.ALEXA_SKILL_ID, config.ALEXA_CLIENT_ID, config.ALEXA_CLIENT_SECRET = "skill", "jack-alexa", "segreto-alexa"
RITORNO = "https://pitangui.amazon.com/api/skill/link/M1"
domanda = {"client_id": "jack-alexa", "redirect_uri": RITORNO, "state": "s", "response_type": "code"}
vecchio = browser()
vecchio.cookies.set(auth.COOKIE_NAME, auth.create_session_token("elsa", "e9", time.time() - 7200))
pagina = vecchio.get("/alexa/collega", params=domanda).text
modulo = {"redirect_uri": RITORNO, "state": "s", "firma": re.search(r'name="firma" value="([^"]+)"', pagina).group(1), "scelta": "si"}
ver('name="password"' in pagina, "dentro da un pezzo: la pagina di Alexa chiede la password")
avvisi.clear()
r = vecchio.post("/alexa/collega", data=modulo)
ver(r.status_code == 401 and "Password errata" in r.text and 'name="password"' in r.text and not alexa._CODICI, "senza, niente codice per Amazon", r.status_code)
r = vecchio.post("/alexa/collega", data={**modulo, "password": "password-123"})
ver(r.headers.get("location", "").startswith(RITORNO) and ("elsa", "collegato", "Alexa") in avvisi, "con la password si'", r.status_code)
codice = parse_qs(urlparse(r.headers["location"]).query)["code"][0]
gettoni = alexa.scambia("authorization_code", code=codice, redirect_uri=RITORNO)
in_sospeso = alexa.nuovo_codice("elsa", RITORNO)
ver(alexa.chi_e(gettoni["access_token"]) == "elsa", "Alexa e' collegata")
elsa = entra("elsa")
r = elsa.post("/api/cambia-password", json={"attuale": "password-123", "nuova": "password-789"})


def rifiutato(**k) -> bool:
    try:
        alexa.scambia(**k)
    except alexa.ErroreGettone:
        return True
    return False


ver(r.status_code == 200 and not alexa.chi_e(gettoni["access_token"]) and rifiutato(grant_type="refresh_token", refresh_token=gettoni["refresh_token"]),
    "password cambiata: gli Echo collegati prima non parlano piu' a nome suo")
ver(rifiutato(grant_type="authorization_code", code=in_sospeso, redirect_uri=RITORNO), "nemmeno con un codice preso un attimo prima")

# Chi e' nato con Google non ha una password da riscrivere: rientra con Google e si ritrova qui.
identita.update(sub="google-di-lia", email="lia@prova.it")
nome_lia = users.trova_da_email("lia@prova.it")["username"]
lia = browser()
lia.cookies.set(auth.COOKIE_NAME, auth.create_session_token(nome_lia, "l9", time.time() - 7200))
r = lia.get("/alexa/collega", params=domanda)
ver('name="password"' not in r.text and 'href="/auth/google"' in r.text and "Consenti</button>" not in r.text, "senza password la pagina di Alexa fa rientrare con Google")
r = lia.get("/auth/google/callback", params={"code": "x", "state": stato(lia.get("/auth/google"))})
r = lia.get(r.headers["location"])
ver(r.headers.get("location", "").startswith("/alexa/collega?client_id=jack-alexa"), "e dopo si torna alla pagina di Alexa", r.headers)
r = lia.get(r.headers["location"])
ver("Consenti</button>" in r.text and 'name="password"' not in r.text, "dove adesso basta «Consenti»")

# ------------------------------------------------------------------ nessun link fa entrare nell'account di un altro
from itsdangerous import URLSafeTimedSerializer  # noqa: E402
biglietto = URLSafeTimedSerializer(config.SECRET_KEY or "jack-chiave-di-sviluppo", salt="jack-trasloco").dumps(auth.create_session_token("fede"))
vittima = browser()
r = vittima.get("/trasloco", params={"t": biglietto, "vai": "/chat?c=1"})
ver(r.headers["location"] == "/chat?c=1" and "set-cookie" not in r.headers and not dentro(vittima), "arrivando dal server vecchio l'accesso non si porta nell'indirizzo")

segreto_app = "segreto-di-chi-manda-il-link-" + "x" * 14
app, chrome, vittima = browser(), browser(), browser()
inizio = app.get("/auth/google", params={"app": rotte_accesso._impronta(segreto_app)})
pagina = chrome.get("/auth/google/callback", params={"code": "x", "state": stato(inizio)}).text
codice = pagina.split("entra=", 1)[1].split("#", 1)[0]
r = vittima.get("/auth/app-entra", params={"c": codice, "v": segreto_app})
ver(r.headers["location"] == "/?errore=non-riuscito" and not dentro(vittima), "il codice dell'app Android non fa entrare un altro telefono")
inizio = app.get("/auth/google", params={"app": rotte_accesso._impronta(segreto_app)})
codice = chrome.get("/auth/google/callback", params={"code": "x", "state": stato(inizio)}).text.split("entra=", 1)[1].split("#", 1)[0]
app.get("/auth/app-entra", params={"c": codice, "v": segreto_app})
ver(dentro(app), "nell'app da cui e' partito si'")

DA_FUORI = {"sec-fetch-site": "cross-site"}
modulo = {"username": "fede", "password": "password-123"}
vittima = browser(**DA_FUORI)
ver(vittima.post("/login", data=modulo).headers["location"] == "/" and not dentro(vittima), "il modulo d'ingresso mandato da un altro sito non fa entrare")
gettone = users.genera_reset("fede")
vittima.post(f"/reset-password/{gettone}", data={"password": "scelta-da-fuori"})
ver(users.verifica_password("fede", "password-123") and not dentro(vittima), "ne' quello della password nuova")
r = vittima.post("/api/reset-password", content='{"token":"%s","password":"scelta-da-fuori","x":"="}' % gettone, headers={"content-type": "text/plain"})
ver(r.status_code == 403 and "set-cookie" not in r.headers and users.verifica_password("fede", "password-123"), "ne' quello mandato all'app", r.text)
ver(browser(**{"sec-fetch-site": "same-origin"}).post("/login", data=modulo).headers["location"] == "/chat", "dalla pagina di Jack come sempre")

# ------------------------------------------------------------------ gli avvisi nuovi si scrivono davvero
mandate = []


async def avviso_finto(dest, oggetto, titolo, testo, righe=None, link="", testo_link="", nota=""):
    mandate.append((dest, oggetto, testo + nota))


async def manda_tutti():
    email_sender.invia_avviso = avviso_finto
    for tipo, dettaglio in (("codici-sbagliati", ""), ("collegato", "Google"), ("collegato", "Alexa")):
        vero_avvisa("elsa", tipo, "https://jack.prova", dettaglio)
    await asyncio.sleep(0.3)

asyncio.run(manda_tutti())
ver([m[1] for m in mandate] == ["Qualcuno sta provando a entrare nel tuo account", "Google è collegato al tuo account", "Alexa è collegato al tuo account"]
    and all(m[0] == "elsa@prova.it" and "password-dimenticata" in m[2] for m in mandate), "gli avvisi dicono cosa e' successo e cosa fare", mandate)

print(conti["ok"], "ok,", conti["fail"], "fail")
sys.exit(1 if conti["fail"] else 0)
