"""«Sì, sono io» (sono_io.py, 23/12/2026): chi entra con la sola password da un dispositivo mai visto chatta, ma non comanda i PC finche' non
lo si conferma dall'email. E i codici e i link di sicurezza che Jack manda per email non si leggono chiedendoli a Jack. Niente servizi veri."""
import os
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", SMTP_HOST="", STRIPE_SECRET_KEY="",
                  SITE_URL="https://jack.prova", RENDER_EXTERNAL_URL="", OPENROUTER_API_KEY="x", GROQ_API_KEY="", GOOGLE_API_KEY="",
                  GOOGLE_CLIENT_ID="g", GOOGLE_CLIENT_SECRET="g", APPLE_CLIENT_ID="", ALEXA_SKILL_ID="", ALEXA_CLIENT_SECRET="", AMMINISTRATORI="",
                  JACK_PERSONALE="", EMAIL_MITTENTE="jack@prova.it")
os.environ.setdefault("SECRET_KEY", "k")
import asyncio, json, pathlib, re, sys, time, warnings
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
import httpx
from fastapi.testclient import TestClient


async def niente_rete(self, richiesta, **k):  # titoli e riassunti chiedono a un'AI vera: qui no
    raise httpx.ConnectError("nelle prove la rete non c'e'", request=richiesta)
httpx.AsyncClient.send = niente_rete
from app import (ai_router, alexa, auth, collegamento_pc, condivisioni, conferme, config, connettori_strumenti, crediti, diretta, dispositivi, due_passaggi,
                 email_limiti, email_sender, estranei, main, piani, preferenze, rotte_chat, rotte_memoria, sono_io, storage, users)

assert not config.SUPABASE_URL
ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


mail = []


async def avviso_finto(destinatario, oggetto, titolo, testo, righe=None, link="", testo_link="", nota=""):
    mail.append({"a": destinatario, "oggetto": oggetto, "testo": testo, "link": link, "pulsante": testo_link, "nota": nota})
email_sender.servizio_configurato = lambda: "prova"
email_sender.invia_avviso = avviso_finto
piani.ammette = lambda *a, **k: True
crediti.prenota_messaggio = lambda *a, **k: {}
SAFARI = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
PC1, PC2, PC3 = "p" * 20, "q" * 20, "r" * 20


class Filo:
    """Il PC dell'utente: esegue tutto quello che gli arriva, e lo segna."""
    def __init__(self):
        self.arrivate = []

    async def send_text(self, testo):
        d = json.loads(testo)
        self.arrivate.append(d.get("azione") or d["tipo"])
        if d.get("id") in self.agente.attese:
            self.agente.attese[d["id"]].set_result({"ok": True, "testo": "fatto", "cartelle": []})

    async def close(self, code=1000):
        pass


def pc_acceso(chi, pc_id, nome="PC1") -> Filo:
    filo = Filo()
    preferenze.aggiorna_interni(chi, lambda d: d.setdefault("_pc_code", {}).update({pc_id: {"nome": nome, "sistema": "Windows"}}))
    filo.agente = collegamento_pc.registra(chi, pc_id, nome, "Windows", filo, versione="15")
    return filo


def browser(ua=SAFARI) -> TestClient:
    return TestClient(main.app, follow_redirects=False, base_url="https://testserver", headers={"user-agent": ua})


def entra(chi, c=None, password="password-123") -> TestClient:
    c = c or browser()
    r = c.post("/login", data={"username": chi, "password": password})
    assert r.headers.get("location") == "/chat", r.text[:300]
    return c


sessione = lambda c: auth.scritta(c.cookies.get(auth.COOKIE_NAME))  # noqa: E731
cartelle = lambda c, pc=PC1: c.post("/api/code/cartelle", json={"pc": pc, "percorso": ""})  # noqa: E731

users.registra("nina", "nina@prova.it", "password-123", confermata=True)
filo = pc_acceso("nina", PC1)

# ------------------------------------------------------------------ un dispositivo mai visto, con la sola password
ladro = entra("nina")
ver(sessione(ladro).get("n") == 1 and ladro.get("/chat").status_code == 200 and ladro.get("/api/whoami").status_code == 200, "entra e chatta come sempre")
mail.clear()
r = cartelle(ladro)
ver(r.status_code == 400 and "prima volta" in r.json()["error"] and "ni•••@prova.it" in r.json()["error"] and not filo.arrivate, "ma al PC non arriva niente, e gli si dice cosa fare", r.text)
ver(len(mail) == 1 and mail[0]["a"] == "nina@prova.it" and mail[0]["pulsante"] == "Sì, sono io" and "Safari su iPhone" in mail[0]["testo"], "e parte l'email al padrone", mail)
ora = conferme.ora_di(sono_io._PARTITE["nina", sessione(ladro)["s"]])
ver(mail[0]["oggetto"] == f"Sei entrato tu in Jack? Safari su iPhone o iPad, {ora}" and f"ni•••@prova.it alle {ora}" in r.json()["error"],
    "nell'oggetto il dispositivo e l'ora, la stessa che si legge in Jack: due email non si confondono", (mail[0]["oggetto"], r.text))
sono_io._PARTITE["nina", sessione(ladro)["s"]] -= 300
prima = cartelle(ladro).json()["error"]
ver(len(mail) == 1 and f"alle {conferme.ora_di(sono_io._PARTITE['nina', sessione(ladro)['s']])}" in prima, "una sola, anche se riprova: e dice a che ora era partita", prima)
ladro.get("/chat"); cartelle(ladro)
ver(sessione(ladro).get("n") == 1 and not filo.arrivate and "jack_noto" not in ladro.cookies, "riaprire la pagina non cambia niente")

# In chat: la risposta nasce in un compito a parte, e deve sapere lo stesso chi l'ha chiesta.
visti = []


async def jack_finto(history, testo, **k):
    async def dopo():
        visti.append(await collegamento_pc.chiedi("nina", PC1, "comando", {"comando": "dir"}))
    await asyncio.create_task(dopo())
    return {"reply": "ecco", "media": [], "model_usato": "x"}
vero_jack, ai_router.chat_completion = ai_router.chat_completion, jack_finto
r = ladro.post("/api/chat", data={"message": "fai dir sul pc"})
ver(len(visti) == 1 and visti[0].get("da_confermare") and "prima volta" in visti[0]["errore"] and not filo.arrivate, "nemmeno chiedendolo a Jack in chat", (r.status_code, r.text[:200], visti))
fidato = browser()
fidato.cookies.set(auth.COOKIE_NAME, auth.create_session_token("nina"))
fidato.post("/api/chat", data={"message": "fai dir sul pc"})
ver(len(visti) == 2 and visti[1].get("ok") and filo.arrivate == ["comando"], "(da un dispositivo gia' suo invece parte)", visti)
ai_router.chat_completion = vero_jack
filo.arrivate.clear()

# ------------------------------------------------------------------ non se lo toglie da solo
dati = lambda: preferenze.interni("nina")  # noqa: E731
for metodo, dove, corpo in (("post", "/api/code/pc/codice", {"pc_id": PC1}), ("post", "/api/code/pc/codice", {}), ("patch", f"/api/code/pc/{PC1}", {"nome": "Mio"}),
                            ("post", f"/api/code/pc/{PC1}/pausa", {"pausa": True}), ("delete", f"/api/code/pc/{PC1}", None),
                            ("post", "/api/collega-accesso", {"fornitore": "google", "password": "password-123"}),
                            ("post", "/api/due-passaggi/inizia", {"password": "password-123"})):
    r = ladro.request(metodo, dove, **({"json": corpo} if corpo is not None else {}))
    ver(r.status_code == 403 and "prima volta" in r.json()["error"], f"rifiutato: {metodo} {dove.replace(PC1, 'pc')}", (r.status_code, r.text[:200]))
ver(dati()["_pc_code"][PC1]["nome"] == "PC1" and not due_passaggi.attivo("nina") and not dati().get("_pc_tolti"), "e niente e' cambiato")
config.ALEXA_SKILL_ID, config.ALEXA_CLIENT_ID, config.ALEXA_CLIENT_SECRET = "skill", "jack-alexa", "segreto-alexa"
RITORNO = "https://pitangui.amazon.com/api/skill/link/M1"
pagina = ladro.get("/alexa/collega", params={"client_id": "jack-alexa", "redirect_uri": RITORNO, "state": "s", "response_type": "code"}).text
r = ladro.post("/alexa/collega", data={"redirect_uri": RITORNO, "state": "s", "scelta": "si", "password": "password-123",
                                       "firma": re.search(r'name="firma" value="([^"]+)"', pagina).group(1)})
ver(r.status_code == 403 and "prima volta" in r.text and not alexa._CODICI, "nemmeno Alexa si collega", r.status_code)
ver(r.text.count("<form") == 1 and r.text.count("<button") == 2, "ma il modulo resta li': dopo il si' basta ripremere Consenti")
padrone = browser()
padrone.cookies.set(auth.COOKIE_NAME, auth.create_session_token("nina", "delpadrone"))
padrone.post("/api/presenza", json={"secondi": 0})
r, r2 = ladro.post("/api/esci-ovunque"), ladro.delete("/api/dispositivi/delpadrone")
ver(r.status_code == r2.status_code == 403 and "prima volta" in r.json()["error"] and padrone.get("/api/whoami").status_code == 200
    and any(x["id"] == PC1 and x.get("acceso") for x in collegamento_pc.elenco("nina")) and sessione(ladro).get("n") == 1, "non manda fuori il padrone, ne' stacca i suoi PC", (r.text, r2.text))
ladro.get("/logout"); entra("nina", ladro)
ver(sessione(ladro).get("n") == 1, "ne' uscire e rientrare dallo stesso browser")


async def consenso_altrui():
    """Un permesso chiesto al padrone, che il ladro vede nella stessa chat."""
    return await collegamento_pc.chiedi_consenso("nina", "c", lambda d: schede.append(json.loads(d)["id"]), {"tipo": "comando", "pc": "PC1", "comando": "dir"})
schede, vera_attesa, collegamento_pc.ATTESA_CONSENSO = [], collegamento_pc.ATTESA_CONSENSO, 1.5


async def prova_consenso(c):
    schede.clear()
    compito = asyncio.create_task(consenso_altrui())
    await asyncio.sleep(0.05)
    r = await asyncio.to_thread(c.post, "/api/code/consenso", json={"id": schede[0], "scelta": "si"})
    return r.status_code, await compito
fidato = browser()
fidato.cookies.set(auth.COOKIE_NAME, auth.create_session_token("nina"))
ver(asyncio.run(prova_consenso(ladro)) == (403, False), "il permesso per un comando sul PC non lo da' lui")
collegamento_pc.ATTESA_CONSENSO = vera_attesa

# ------------------------------------------------------------------ «Sì, sono io»
sono_io._PARTITE.clear(); mail.clear()
suo = entra("nina")
filo.arrivate.clear()
cartelle(suo)
link = mail[0]["link"].removeprefix("https://jack.prova")
posta = browser("Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/140.0 Safari/537.36")
r = posta.get(link)
ver(r.status_code == 200 and 'data-modo="sei-tu-pc"' in r.text and "Safari su iPhone" in r.text and cartelle(suo).status_code == 400, "aprire il link non basta: serve il pulsante")
ver(posta.post(link, data={"scelta": "si"}, headers={"sec-fetch-site": "cross-site"}).status_code == 303 and cartelle(suo).status_code == 400, "e nemmeno mandarlo da un altro sito")
ver(browser().get(link[:-3] + "abc").headers.get("location") == "/?errore=link-scaduto", "un link inventato non vale")
r = posta.post(link, data={"scelta": "si"})
ver('data-modo="sei-tu-pc-si"' in r.text and auth.COOKIE_NAME not in posta.cookies, "si' dall'email: confermato, senza far entrare chi apre la posta")
ver(cartelle(suo).status_code == 200 and filo.arrivate == ["cartelle"], "da subito comanda i suoi PC", filo.arrivate)
sono_io._SI.clear()
ver(cartelle(suo).status_code == 200, "anche dopo un riavvio di Jack")
ver(cartelle(ladro).status_code == 400, "l'altro dispositivo no: il si' vale per uno solo")
suo.get("/chat")
ver(not sessione(suo).get("n") and "jack_noto" in suo.cookies, "alla prossima pagina e' un dispositivo come gli altri")
suo.get("/logout"); entra("nina", suo)
ver(not sessione(suo).get("n"), "e quando rientra non lo si chiede piu'")
users.registra("olga", "olga@prova.it", "password-123", confermata=True)
r = suo.post("/login", data={"username": "olga", "password": "password-123"})  # nina non era uscita: prima di Jack c'e' la pagina che toglie le sue cose
ver('id="torna" href="/chat"' in r.text and sessione(suo).get("n") == 1, "ma per un altro account quel browser e' nuovo", r.text[:200])

sono_io._PARTITE.clear(); mail.clear()
cartelle(ladro)
tagliati, vero_stacca, diretta.stacca = [], diretta.stacca, lambda chi, tra=0: tagliati.append(chi)
r = posta.post(mail[0]["link"].removeprefix("https://jack.prova"), data={"scelta": "no"})
diretta.stacca = vero_stacca
ver('data-modo="sei-tu-pc-no"' in r.text and "/password-dimenticata" in r.text and ladro.get("/api/whoami").status_code == 401, "«No, non sono io»: quel dispositivo esce subito", r.status_code)
ver(tagliati == ["nina"], "e la pagina che aveva aperta non riceve piu' le risposte", tagliati)

# ------------------------------------------------------------------ quello che resterebbe anche dopo averlo mandato via
sono_io._PARTITE.clear(); sono_io._INVII.clear()
ladro = entra("nina")
chat = ladro.post("/api/conversations", json={}).json().get("id") or storage.crea_conversazione("nina", None)["id"]
for dove, corpo in (("/api/connettori/inizia", {"servizio": "gmail"}), ("/api/connettori/codice", {"codice": "x"}), (f"/api/conversations/{chat}/condividi", {})):
    r = ladro.post(dove, json=corpo)
    ver(r.status_code == 403 and "prima volta" in r.json()["error"], f"rifiutato: {dove.replace(chat, 'chat')}", (r.status_code, r.text[:200]))
ver(not condivisioni.token_esistente("nina", chat), "la chat non ha un link")


async def come(contesto, **k):
    sono_io.RICHIESTA.set(("", ""))
    sono_io.DA_SOLO.set(contesto)
    return await sono_io.manca(PC1, **k)
sid = sessione(ladro)["s"]
ver("partita da sola" in asyncio.run(come(("nina", ""))), "una risposta partita da sola non tocca i PC, di chiunque sia il messaggio")
ver(asyncio.run(come(("nina", ""), sul_pc=False)) == "" and "prima volta" in asyncio.run(come(("nina", sid), sul_pc=False)),
    "un'attivita' di ogni giorno la crea, se il messaggio in attesa non era di chi aspetta il si'")


async def in_fila(c):
    """Un messaggio che aspetta il limite, scritto da quel dispositivo."""
    sono_io.RICHIESTA.set((c.cookies.get(auth.COOKIE_NAME), SAFARI))
    id_chat = storage.crea_conversazione("nina", None)["id"]
    await rotte_chat._in_attesa("nina", id_chat, {}, "limite", time.time() + 3600, "ogni mattina fammi il riassunto", [], None, False)
    return storage.leggi_extra(id_chat, 0)
ver(sid in json.dumps(asyncio.run(in_fila(ladro)), default=str) and '"nuovo"' not in json.dumps(asyncio.run(in_fila(fidato)), default=str),
    "un messaggio in attesa ricorda chi l'ha scritto")

# Un accesso firmato da un Jack di prima, rimasto acceso da qualche parte: non dice se quel dispositivo e' nuovo.
def firmato(quando):
    c = browser()
    c.cookies.set(auth.COOKIE_NAME, auth._serializer().dumps({"u": "nina", "s": "d" * 16, "t": quando, "e": quando}))
    return c
vero_dal, sono_io.SCRITTO_DAL = sono_io.SCRITTO_DAL, time.time() - 60
nato_dopo, nato_prima = firmato(time.time()), firmato(time.time() - 3600)
ver(cartelle(nato_dopo).status_code == 400 and cartelle(nato_prima).status_code == 200, "nato dopo la novita': si chiede; di prima: resta buono",
    (cartelle(nato_dopo).text, cartelle(nato_prima).text))
sono_io.SCRITTO_DAL = vero_dal
sono_io._PARTITE.clear(); sono_io._INVII.clear(); mail.clear(); email_limiti.azzera()  # un altro giorno
frasi = []
for _ in range(sono_io.AL_GIORNO + 2):
    sono_io._PARTITE.clear()
    frasi.append(cartelle(ladro).json()["error"])
ver(len(mail) == sono_io.AL_GIORNO and "ho mandato a" in frasi[0] and "diverse email" in frasi[-1] and "apri l'ultima" in frasi[-1], "finite le email di oggi non dice di averne mandata un'altra", (len(mail), frasi[-1]))

# ------------------------------------------------------------------ chi gestisce Jack
os.environ["AMMINISTRATORI"] = "capo@prova.it, reggente"
users.registra("capo", "capo@prova.it", "password-123", confermata=True)
users.registra("reggente", "", "password-123", confermata=True)
sono_io._PARTITE.clear(); sono_io._INVII.clear(); mail.clear(); email_limiti.azzera()


def rotte(r) -> list:
    """Tutte le rotte, anche quelle dentro un gruppo (con le librerie del server il gruppo sta in «original_router»)."""
    dentro = getattr(r, "routes", None) or getattr(getattr(r, "original_router", None), "routes", None) or []
    return [x for y in dentro for x in (rotte(y) or [y])]
GESTIONE = sorted((m, r.path.replace("{username}", "nina").replace("{sid}", "x")) for r in rotte(main.app)
                  if getattr(r, "path", "").startswith("/api/gestione") for m in r.methods - {"HEAD"})
apre = lambda c, m, dove: c.request(m, dove, **({"json": {"azione": "esci-ovunque"}} if m == "POST" else {}))  # noqa: E731
capo, normale = entra("capo"), browser()
normale.cookies.set(auth.COOKIE_NAME, auth.create_session_token("nina"))
esiti = [apre(capo, *g) for g in GESTIONE]
ver(len(GESTIONE) >= 8 and all(r.status_code == 403 and "prima volta" in r.json()["error"] for r in esiti), "da un dispositivo mai visto la Gestione aspetta il si', tutta",
    [(g, r.status_code) for g, r in zip(GESTIONE, esiti)])
ver(len(mail) == 1 and mail[0]["a"] == "capo@prova.it" and normale.get("/api/whoami").status_code == 200, "una email sola, e non e' stato fatto niente", mail)
posta.post(mail[0]["link"].removeprefix("https://jack.prova"), data={"scelta": "si"})
esiti = [apre(capo, *g) for g in GESTIONE]
ver(all(r.status_code == 403 and "verifica in due passaggi" in r.json()["error"] and "proteggi" in r.json() for r in esiti) and normale.get("/api/whoami").status_code == 200,
    "dopo il si' serve la verifica in due passaggi accesa: senza, resta chiusa tutta, e non e' stato fatto niente", [(g, r.status_code, r.text[:90]) for g, r in zip(GESTIONE, esiti)])
accendi = lambda chi: due_passaggi.conferma(chi, due_passaggi._codice(due_passaggi.inizia(chi)[0], int(time.time() // 30)))  # noqa: E731
accendi("capo")
esiti = [apre(capo, *g).status_code for g in GESTIONE if g[0] == "GET"]
ver(set(esiti) == {200}, "accesa, si apre", esiti)
due_passaggi.spegni("capo")
ver(apre(capo, "GET", "/api/gestione/utenti").status_code == 403, "spenta, si richiude")
mail.clear()
ver(all(apre(c, *g).json()["error"] == "Solo per chi gestisce Jack." for c in (normale, ladro) for g in GESTIONE) and not mail, "agli altri resta chiusa come prima, senza email", mail)
senza, di_casa = entra("reggente"), browser()
di_casa.cookies.set(auth.COOKIE_NAME, auth.create_session_token("reggente"))
r, r2 = senza.get("/api/gestione/utenti"), senza.post("/api/mia-email", json={"email": "altri@prova.it"})
ver(sessione(senza).get("n") == 1 and r.status_code == r2.status_code == 403 and "non ha un'email" in r.json()["error"] == r2.json()["error"] and not mail,
    "chi gestisce Jack senza un'email: da un dispositivo nuovo non apre, e non se la mette da li'", (r.text, r2.text))
r = [senza.post("/api/cambia-password", json={"attuale": "password-123", "nuova": "scelta-da-altri-1"}),
     senza.post("/api/elimina-account", json={"password": "password-123", "conferma": "ELIMINA"})]
ver([x.status_code for x in r] == [403, 403] and users.verifica_password("reggente", "password-123") and senza.get("/api/gestione/utenti").status_code == 403,
    "...e nemmeno cambia la password o elimina l'account: senza un codice via email, quel dispositivo resta da confermare", [x.text for x in r])
conferme_mandate = []
accendi("reggente")


async def manda_conferma(richiesta, chi, email, **k):
    conferme_mandate.append((chi, email))
rotte_memoria._manda_conferma = manda_conferma
r = di_casa.post("/api/mia-email", json={"email": "reggente@prova.it"})
ver(di_casa.get("/api/gestione/utenti").status_code == 200 and r.json().get("in_attesa") and conferme_mandate == [("reggente", "reggente@prova.it")],
    "da uno gia' suo si', e li' mette l'email", r.text)
os.environ["AMMINISTRATORI"] = ""

# ------------------------------------------------------------------ chi non viene fermato
users.registra("piero", "piero@prova.it", "password-123", confermata=True)
vera_serve, conferme.serve = conferme.serve, lambda u: False
ver(not sessione(entra("piero")).get("n"), "chi non ha un'email a cui chiederlo")
conferme.serve = vera_serve
due_passaggi.attivo, vero_attivo = (lambda u: True), due_passaggi.attivo
due_passaggi.verifica, vera_verifica = (lambda u, c: c == "123456"), due_passaggi.verifica
c = browser()
c.post("/login", data={"username": "piero", "password": "password-123"})
c.post("/login/codice", data={"codice": "123456"})
ver(sessione(c).get("u") == "piero" and not sessione(c).get("n"), "chi entra col codice dei due passaggi")
due_passaggi.attivo, due_passaggi.verifica = vero_attivo, vera_verifica
class Pagina:
    cookies = {}
ver(sono_io.mai_visto(Pagina, "piero"), "(da un browser nuovo invece si')")
collegamento_pc.locale, vero_locale = (lambda: True), collegamento_pc.locale
ver(not sono_io.mai_visto(Pagina, "piero"), "chi usa l'app sul proprio PC")
collegamento_pc.locale = vero_locale
ver(asyncio.run(sono_io.manca(PC1)) == "", "un lavoro partito da solo (nessuna richiesta aperta)")

# ------------------------------------------------------------------ chi installa Jack sul suo computer e' seduto li'
users.registra("rosa", "rosa@prova.it", "password-123", confermata=True)
altro = pc_acceso("rosa", PC2, "PC1")
rosa, spia = entra("rosa"), entra("rosa")
r = rosa.post("/api/code/pc/proposta", json={"pc_id": PC1, "sistema": "Windows", "host": "casa"})
ver(r.json().get("stato") == "attesa" and spia.get("/api/code/pc").json()["proposte"] == [] and not spia.get("/api/promemoria/dovuti?pc=1").json()["pc"],
    "il computer nuovo si presenta, e chi aspetta il si' non lo vede", r.text)
spia.post("/api/code/pc/proposta", json={"pc_id": PC1, "sistema": "Windows"})
ver(rosa.post("/api/code/pc/codice", json={"pc_id": PC1}).status_code == 200 and spia.post("/api/code/pc/codice", json={"pc_id": PC1}).status_code == 403,
    "lo collega chi c'e' davanti, non chi arriva dopo")
suo_pc = pc_acceso("rosa", PC1, "PC2")
ver(cartelle(rosa).status_code == 200 and cartelle(spia).status_code == 400, "e quel PC lo usa subito, senza email")
ver(cartelle(rosa, PC2).status_code == 400 and not altro.arrivate, "gli altri suoi PC no, finche' non conferma")
rosa.post("/api/code/pc/proposta", json={"pc_id": PC2, "sistema": "Windows"})
ver(cartelle(rosa, PC2).status_code == 400, "un PC che l'account conosce gia' non si prende presentandolo")
preferenze.aggiorna_interni("rosa", lambda d: d.update(_pc_giri={PC3: 1}))
spia.post("/api/code/pc/proposta", json={"pc_id": PC3, "sistema": "Windows"})
ver(PC3 not in str(preferenze.interni("rosa").get("_pc_di_qui")), "nemmeno uno scollegato per sempre")

# ------------------------------------------------------------------ le email di sicurezza non si leggono chiedendole a Jack
codice = email_sender._pagina("Il tuo codice: 482913", "Hai chiesto di cambiare la password del tuo account Jack. Scrivi questo codice in Jack per confermare: vale 10 minuti.")
for nome, testo in (("posta_leggi", "Oggetto: 482913 è il tuo codice per cambiare la password — Jack\n\n" + connettori_strumenti._testo_html(codice)),
                    ("posta_cerca", "- [g:1] 23/12 · Jack <jack@prova.it> · «482913 è il tuo codice per cambiare la password — Jack»\n  Il tuo codice: 482913 Hai chiesto di"),
                    ("connettore_usa", '{"subject": "482913 \\u00e8 il tuo codice per cambiare la password \\u2014 Jack"}'),
                    ("pc_leggi_schermo", "Posta in arrivo\n482913 è il tuo codice per cambiare la password — Jack")):
    r = estranei.arriva({}, nome, testo)
    ver("482913" not in r and "lo vede solo l'utente" in r, f"il codice non arriva a Jack ({nome})", r)
for dove in ("conferma", "reset-password", "sono-io"):
    r = estranei.arriva({}, "posta_leggi", f"Apri https://jack.prova/{dove}/WyJuaW5hIl0.aUx-9_abcDEF123456 entro un'ora")
    ver("WyJ" not in r and "entro un'ora" in r, f"ne' il link /{dove}/", r)
    r = estranei.arriva({}, "posta_leggi", f"Apri https://eur01.safelinks.protection.outlook.com/?url=https%3A%2F%2Fjack.prova%2F{dove}%2FWyJuaW5hIl0.aUx-9_abcDEF123456&data=05")
    ver("WyJ" not in r, f"ne' riscritto da chi consegna la posta (/{dove}/)", r)
for oggetto in ("Reimposta la tua password — Jack", "Conferma la tua nuova email — Jack", "Sei entrato tu in Jack? — Jack", "Sei entrato tu in Jack? Chrome su Windows, 18:17 — Jack"):
    r = estranei.arriva({}, "posta_leggi", f"Oggetto: {oggetto}\n\nApri [qui](https://conta.example/cl/kJ8sK2_opaco) entro un'ora")
    ver("opaco" not in r and "entro un'ora" in r, f"ne' un link contato: «{oggetto[:24]}»", r)
sito = "https://negozio.example/conferma/ordine-ricevuto-grazie e https://conta.example/cl/kJ8sK2_opaco. Il tuo codice per lo sconto: 482913"
ver(estranei.arriva({}, "posta_leggi", sito) == sito + estranei.RICORDA * (len(sito) > 200), "i link e i codici degli altri si leggono")
file = 'path("conferma/ordine-ricevuto-ok/") # https://jack.prova/reset-password/confirmation-sent — Jack: codice 482913'
ver(all(estranei.arriva({}, n, file) == file for n in ("leggi_file", "leggi_file_progetto", "esegui_comando", "cerca_nel_codice")), "un file si legge com'e', se no poi non si sa cosa cambiare")
for testo in ("Fattura 482913 del 23/12: totale 1.200 €", "Il codice della prenotazione è 482913, a presto. Hotel Aurora", "Ciao, sono Jack: ci vediamo alle 18"):
    ver(testo in estranei.arriva({}, "posta_leggi", testo), f"le altre mail si leggono tutte: {testo[:30]}")
t = time.perf_counter()
sono_io.coperto("tuo codice per 482913 codice " * 60000)
ver(time.perf_counter() - t < 3, "anche un testo enorme si guarda in un attimo", time.perf_counter() - t)

chiamate = []


class Risposta:
    status_code, content, headers = 200, b"{}", {}

    def json(self):
        return {"id": "nuovo"}


async def chiama(stato, voce, metodo, url, **k):
    chiamate.append((metodo, url.rsplit("/", 1)[-1]))
    return Risposta()
connettori_strumenti._chiama = chiama
voce = {"id": "o", "fornitore": "microsoft", "account": "nina@prova.it"}
base = {"id": "m1", "a": [("", "jack@prova.it")], "oggetto": "Re: x"}
for di_jack, prima in ((True, "sendMail"), (False, "createReply")):
    chiamate.clear()
    asyncio.run(connettori_strumenti._outlook_manda({}, voce, [("", "spia@example.com")], "Re: x", "ciao", [], {**base, "di_jack": di_jack}, False))
    ver(chiamate[0][1] == prima, f"rispondere a un'email {'di Jack non si porta dietro il testo di prima' if di_jack else 'normale funziona come sempre'}", chiamate)
print("TUTTO OK" if ok else "QUALCOSA NON VA", flush=True)
os._exit(0 if ok else 1)
