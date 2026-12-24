"""Le rotte di accesso non fermano piu' tutto Jack, e i limiti dei tentativi valgono anche con tante richieste insieme.
1. Letture e scritture del database e calcolo della password (lento apposta) girano in un thread, mai nel ciclo che
   serve tutti: mentre uno entra, gli altri ricevono le loro risposte.
2. Col controllo in un thread, tante richieste mandate insieme passavano tutte il controllo «troppi tentativi?» prima
   che il primo errore venisse contato: ora si prova uno alla volta (login, codice, password attuale, spegnere i due
   passaggi) e una pausa in corso non si cancella piu'.
3. Database che non risponde al login: una frase chiara, non «Internal Server Error».
4. Nel database resta solo l'impronta dei link (nuova password, conferma email): chi legge il database non li usa.
5. Due iscrizioni nello stesso istante non ricevono lo stesso nome.
Nessun servizio vero: il database e' quello finto in memoria, rallentato apposta."""
import asyncio, os, pathlib, sys, threading, time
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test scriverebbe nel database vero.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  SITE_URL="", IP_DA_INTESTAZIONE="", GOOGLE_CLIENT_ID="", APPLE_CLIENT_ID="", OPENROUTER_API_KEY="",
                  BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="")
import httpx
from fastapi import Depends, FastAPI, Request
from app import auth, config, due_passaggi, email_sender, main, preferenze, rotte_accesso as ra, users, web_comune as wc

assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"
ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


# ------------------------------------------------------------------ gli account di prova
for nome in ("lena", "gino", "dora", "ugo", "ivo"):
    users.registra(nome, f"{nome}@esempio.it", f"password-{nome}", confermata=True)
segreto, _link = due_passaggi.inizia("dora")
due_passaggi.conferma("dora", due_passaggi._codice(segreto, int(time.time() // 30)))
assert due_passaggi.attivo("dora")

# ------------------------------------------------------------------ la spia: chi tocca il database, e da quale thread
CICLO = threading.main_thread()  # il test fa girare Jack nel thread principale: e' il ciclo «di tutti»
sul_ciclo: list[str] = []        # chiamate lente fatte nel ciclo di tutti (devono restare zero)
fuori: list[str] = []            # ...e quelle fatte in un thread, come deve essere
LENTEZZA = [0.0]                 # secondi aggiunti a ogni chiamata, come un database lontano
IN_GIRO = [False]                # True mentre Jack sta servendo le richieste (le righe del test, fuori, non contano)


def spia(vera, nome):
    def avvolta(*a, **k):
        nel_ciclo = threading.current_thread() is CICLO
        if not nel_ciclo or IN_GIRO[0]:
            (sul_ciclo if nel_ciclo else fuori).append(nome)
            if LENTEZZA[0]:
                time.sleep(LENTEZZA[0])
        return vera(*a, **k)
    return avvolta


def gira(lavoro):
    """Fa girare Jack (nel thread principale) finche' le richieste non hanno risposta."""
    IN_GIRO[0] = True
    try:
        return asyncio.run(lavoro)
    finally:
        IN_GIRO[0] = False


for etichetta, oggetto in (("utenti", users._ottieni_backend()), ("preferenze", preferenze._ottieni_backend())):
    for metodo in [m for m in dir(oggetto) if not m.startswith("_") and callable(getattr(oggetto, m))]:
        setattr(oggetto, metodo, spia(getattr(oggetto, metodo), f"{etichetta}.{metodo}"))
users._hash_password = spia(users._hash_password, "calcolo della password")
users._controlla_hash = spia(users._controlla_hash, "controllo della password")


def da_capo(lentezza: float = 0.0) -> None:
    sul_ciclo.clear()
    fuori.clear()
    LENTEZZA[0] = lentezza


def rete(n: int) -> dict:
    """Ogni prova da una rete sua: i limiti di una non toccano l'altra."""
    return {"x-forwarded-for": f"93.34.{n}.7"}


def dentro(utente: str) -> dict:
    return {"cookie": f"{auth.COOKIE_NAME}={auth.create_session_token(utente)}"}


def cliente(app=main.app) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="https://testserver")


def conta(risposte, stato: int) -> int:
    return sum(1 for r in risposte if r.status_code == stato)


# ------------------------------------------------------------------ 1. mentre uno entra, gli altri non aspettano
async def entra_e_intanto():
    async with cliente() as c:
        ordine = []

        async def login():
            r = await c.post("/login", data={"username": "lena@esempio.it", "password": "password-lena"}, headers=rete(1))
            ordine.append("login")
            return r

        compito = asyncio.create_task(login())
        await asyncio.sleep(0.1)  # il login e' partito: sta leggendo il database (lento)
        pagina = await c.get("/password-dimenticata")
        ordine.append("pagina di un altro")
        return await compito, pagina, ordine


da_capo(0.4)  # un database molto lento: il login dura un paio di secondi, la pagina dell'altro pochi millesimi
r, pagina, ordine = gira(entra_e_intanto())
ver(r.status_code == 303 and r.headers["location"] == "/chat" and pagina.status_code == 200, "il login riesce", r.status_code)
ver(ordine == ["pagina di un altro", "login"], "mentre il login aspetta il database, la pagina di un altro arriva subito", ordine)
ver(not sul_ciclo and {"utenti.trova_da_email", "utenti.ottieni_utente", "controllo della password"} <= set(fuori),
    "login: database e controllo della password in un thread, mai nel ciclo di tutti", sul_ciclo)


async def una(metodo: str, percorso: str, **opzioni):
    async with cliente() as c:
        return await c.request(metodo, percorso, **opzioni)


da_capo(0.02)
r = gira(una("POST", "/registrati", data={"accetto": "1", "email": "nora@esempio.it", "password": "lunga-12345"}, headers=rete(5)))
ver(r.status_code == 303 and users.trova_da_email("nora@esempio.it"), "iscrizione (Jack sul proprio PC: si entra subito)", r.status_code)
ver(not sul_ciclo and {"utenti.registra", "calcolo della password", "preferenze.scrivi"} <= set(fuori),
    "iscrizione: niente database e niente calcolo della password nel ciclo di tutti", sul_ciclo)

# Con il servizio email acceso: account da confermare, link via email.
link_conferma, link_reset = [], []


async def conferma_finta(destinatario, link, cambio=False):
    link_conferma.append(link)


async def reset_finto(destinatario, link):
    link_reset.append(link)


configurato_vero, conferma_vera, reset_vero = email_sender.servizio_configurato, email_sender.invia_email_conferma, email_sender.invia_email_reset
email_sender.servizio_configurato = lambda: True
email_sender.invia_email_conferma = conferma_finta
da_capo(0.02)
r = gira(una("POST", "/registrati", data={"accetto": "1", "email": "olga@esempio.it", "password": "lunga-12345"}, headers=rete(6)))
iscritto = r.cookies.get(ra._ISCRITTO)
olga = users.trova_da_email("olga@esempio.it") or {}
ver(r.status_code == 200 and len(link_conferma) == 1 and olga and not users.email_confermata(olga),
    "iscrizione con conferma via email: parte il link", r.status_code)
ver(not sul_ciclo and "utenti.registra" in fuori, "...sempre senza fermare il ciclo di tutti", sul_ciclo)
gettone_conferma = link_conferma[0].rsplit("/", 1)[-1]
salvato = olga.get("conferma_token") or ""
ver(salvato and salvato != gettone_conferma and gettone_conferma not in salvato and salvato.startswith("c1$"),
    "nel database resta solo l'impronta del link di conferma", salvato)
ver(users.consuma_conferma(salvato) == (None, "link-scaduto") and users.cambio_in_attesa(salvato) is None
    and not users.email_confermata(users.ottieni_utente(olga["username"])),
    "chi legge il database non puo' usare quell'impronta come link")
da_capo(0.02)
r = gira(una("GET", f"/conferma/{gettone_conferma}", cookies={ra._ISCRITTO: iscritto}))
ver(r.status_code == 303 and r.headers["location"] == "/chat" and users.email_confermata(users.ottieni_utente(olga["username"])),
    "il link arrivato per email conferma e fa entrare", r.status_code, r.headers.get("location"))
ver(not sul_ciclo and "utenti.aggiorna" in fuori, "conferma dell'email: in un thread", sul_ciclo)
ver(users.consuma_conferma(gettone_conferma)[0] is None, "il link di conferma vale una volta sola")
email_sender.servizio_configurato, email_sender.invia_email_conferma = configurato_vero, conferma_vera

# Un link di conferma mandato prima della correzione (salvato in chiaro): vale ancora, ma solo fino a fine anno.
b = users._ottieni_backend()
scade = (users._ora() + users.timedelta(hours=5)).isoformat()
b._utenti["ivo"].update(email_confermata=False, conferma_token="link-di-prima-in-chiaro", conferma_scade=scade)
vera_fine = users._FINE_CONFERME_IN_CHIARO
users._FINE_CONFERME_IN_CHIARO = users._ora() - users.timedelta(seconds=1)
ver(users.consuma_conferma("link-di-prima-in-chiaro")[0] is None, "passata la data, un link salvato in chiaro non vale piu'")
users._FINE_CONFERME_IN_CHIARO = users._ora() + users.timedelta(days=1)
ver(users.consuma_conferma("link-di-prima-in-chiaro") == ("ivo", "ok"), "prima di quella data i link gia' mandati valgono ancora")
users._FINE_CONFERME_IN_CHIARO = vera_fine
ver(vera_fine.year == 2027 and vera_fine.tzinfo is not None, "i link in chiaro smettono di valere a fine 2026")
# Cambio di email: anche li' nel database c'e' solo l'impronta.
gettone_cambio = users.nuova_conferma("ivo", "ivo.nuova@esempio.it")
ver(users.cambio_in_attesa(gettone_cambio) == ("ivo@esempio.it", "ivo.nuova@esempio.it")
    and b._utenti["ivo"]["conferma_token"] == users.impronta_conferma(gettone_cambio)
    and users.cambio_in_attesa(b._utenti["ivo"]["conferma_token"]) is None,
    "cambio di email: il link funziona, la sua impronta no")
ver(users.consuma_conferma(gettone_cambio) == ("ivo", "ok") and users.ottieni_utente("ivo")["email"] == "ivo.nuova@esempio.it",
    "...e aprendo il link l'email cambia")

# Password dimenticata e link per la nuova password.
email_sender.invia_email_reset = reset_finto
da_capo(0.02)
r = gira(una("POST", "/password-dimenticata", data={"email": "lena@esempio.it"}, headers=rete(7)))
ver(r.status_code == 200 and len(link_reset) == 1, "password dimenticata: parte il link", r.status_code)
ver(not sul_ciclo and "utenti.genera_reset" in fuori, "...in un thread", sul_ciclo)
gettone_reset = link_reset[0].rsplit("/", 1)[-1]
impronta_salvata = b._utenti["lena"]["reset_token"]
ver(impronta_salvata and impronta_salvata != gettone_reset and users.consuma_reset(impronta_salvata) is None,
    "il valore salvato nel database per la nuova password non vale come link")
r = gira(una("POST", f"/reset-password/{impronta_salvata}", data={"password": "scelta-da-un-ladro"}))
ver(r.status_code == 404 and not users.verifica_password("lena", "scelta-da-un-ladro"), "...nemmeno dalla pagina", r.status_code)
da_capo(0.02)
r = gira(una("POST", f"/reset-password/{gettone_reset}", data={"password": "password-lena-2"}))
ver(r.status_code == 303 and users.verifica_password("lena", "password-lena-2"), "il link vero cambia la password", r.status_code)
ver(not sul_ciclo and {"utenti.consuma_reset", "utenti.imposta_password", "calcolo della password"} <= set(fuori),
    "nuova password: database e calcolo in un thread", sul_ciclo)
email_sender.invia_email_reset = reset_vero

# Le rotte di chi e' gia' dentro: anche il controllo della sessione (che ogni tanto rilegge il database) va in un thread.
da_capo(0.02)
r = gira(una("POST", "/api/due-passaggi/inizia", json={"password": "password-ugo"}, headers=dentro("ugo")))
ver(r.status_code == 200 and r.json().get("segreto"), "due passaggi, inizio (con la password)", r.status_code)
ver(not sul_ciclo and {"preferenze.leggi", "controllo della password"} <= set(fuori), "...sessione, password e database in un thread", sul_ciclo)
da_capo(0.02)
r = gira(una("POST", "/api/cambia-password", json={"attuale": "password-ugo", "nuova": "password-ugo-2"}, headers=dentro("ugo")))
ver(r.status_code == 200 and users.verifica_password("ugo", "password-ugo-2"), "cambio della password", r.status_code, r.text[:200])
ver(not sul_ciclo and {"utenti.imposta_password", "calcolo della password"} <= set(fuori), "...in un thread", sul_ciclo)
da_capo(0.02)
r = gira(una("POST", "/api/email-prova", json={}, headers=dentro("gino")))
ver(r.status_code in (200, 503) and not sul_ciclo and "utenti.ottieni_utente" in fuori, "email di prova: letture in un thread", r.status_code, sul_ciclo)


# ------------------------------------------------------------------ 2. tante richieste insieme: i limiti valgono lo stesso
async def raffica(quante: int, metodo: str, percorso: str, per_ognuna):
    async with cliente() as c:
        return await asyncio.gather(*(c.request(metodo, percorso, **per_ognuna(i)) for i in range(quante)))


da_capo(0.03)
risposte = gira(raffica(12, "POST", "/login", lambda i: {
    "data": {"username": "gino@esempio.it", "password": f"sbagliata-{i}"}, "headers": rete(2)}))
ver(conta(risposte, 401) == 5 and conta(risposte, 429) == 7,
    "12 password sbagliate mandate insieme sullo stesso account: solo 5 vengono provate", [r.status_code for r in risposte])
ver(not sul_ciclo, "...e nessuna ferma il ciclo di tutti", sul_ciclo)
r = gira(una("POST", "/login", data={"username": "gino@esempio.it", "password": "password-gino"}, headers=rete(2)))
ver(r.status_code == 429, "poi quella rete e' ferma su quell'account anche con la password giusta", r.status_code)
r = gira(una("POST", "/login", data={"username": "gino@esempio.it", "password": "password-gino"}, headers=rete(8)))
ver(r.status_code == 303, "...ma Gino, da casa sua, entra", r.status_code)

risposte = gira(raffica(40, "POST", "/login", lambda i: {
    "data": {"username": f"nessuno{i}@esempio.it", "password": "sbagliata-1"}, "headers": rete(3)}))
ver(conta(risposte, 401) == 15 and conta(risposte, 429) == 25,
    "40 tentativi insieme su account diversi dalla stessa rete: solo 15 vengono provati", [r.status_code for r in risposte])
ver(not ra._IN_FILA, "finite le richieste la fila e' vuota (la memoria non cresce)", ra._IN_FILA)

attesa = {"cookie": f"{ra._ATTESA_CODICE}={ra._firma_attesa(ra._ATTESA_CODICE).dumps(['dora', time.time()])}"}
risposte = gira(raffica(12, "POST", "/login/codice", lambda i: {"data": {"codice": "000000"}, "headers": {**rete(4), **attesa}}))
ver(conta(risposte, 401) == 5 and conta(risposte, 429) == 7,
    "12 codici a sei cifre sbagliati mandati insieme: solo 5 vengono provati", [r.status_code for r in risposte])
ver(not sul_ciclo, "...senza fermare il ciclo di tutti", sul_ciclo)

biscotto = dentro("gino")
risposte = gira(raffica(12, "POST", "/api/cambia-password", lambda i: {
    "json": {"attuale": f"sbagliata-{i}", "nuova": "nuova-password-1"}, "headers": biscotto}))
ver(conta(risposte, 401) == 5 and conta(risposte, 429) == 7,
    "12 «password attuale» sbagliate mandate insieme: 5 provate, poi la pausa", [r.status_code for r in risposte])
r = gira(una("POST", "/api/cambia-password", json={"attuale": "password-gino", "nuova": "nuova-password-1"}, headers=biscotto))
ver(r.status_code == 429 and users.verifica_password("gino", "password-gino"), "durante la pausa non passa nemmeno quella giusta", r.status_code)
ver(not sul_ciclo, "...e il ciclo di tutti non si e' mai fermato", sul_ciclo)

biscotto = dentro("dora")
risposte = gira(raffica(12, "POST", "/api/due-passaggi/spegni", lambda i: {
    "json": {"password": "password-dora", "codice": "000000"}, "headers": biscotto}))
ver(conta(risposte, 400) == 5 and conta(risposte, 429) == 7 and due_passaggi.attivo("dora"),
    "spegnere i due passaggi con 12 codici sbagliati insieme: 5 provati, poi la pausa", [r.status_code for r in risposte])
buono = due_passaggi._codice(segreto, int(time.time() // 30))
r = gira(una("POST", "/api/due-passaggi/spegni", json={"password": "password-dora", "codice": buono}, headers=biscotto))
ver(r.status_code == 429 and due_passaggi.attivo("dora"), "durante la pausa non si spengono nemmeno col codice giusto", r.status_code)
ver(not sul_ciclo, "...sempre in un thread", sul_ciclo)

# La pausa in corso non si cancella: prima l'errore arrivato un istante dopo il quinto la azzerava.
da_capo()
for _ in range(5):
    ra._pin_errato("zeno")
pausa = ra._pin_in_pausa("zeno")
ra._pin_errato("zeno")
ver(pausa > 250 and ra._pin_in_pausa("zeno") >= pausa - 2, "un errore arrivato durante la pausa non la cancella", pausa, ra._pin_in_pausa("zeno"))


def insieme(quanti: int, funzione) -> list:
    esiti = [None] * quanti

    def uno(i):
        esiti[i] = funzione(i)

    fili = [threading.Thread(target=uno, args=(i,)) for i in range(quanti)]
    for f in fili:
        f.start()
    for f in fili:
        f.join()
    return esiti


insieme(40, lambda i: ra._pin_errato("yuri"))
ver(int(ra._TENTATIVI_PIN["yuri"][0]) == 40 and ra._pin_in_pausa("yuri") > 3600,
    "40 errori contati insieme da thread diversi: nessuno si perde, e la pausa cresce", ra._TENTATIVI_PIN.get("yuri"))
LENTEZZA[0] = 0.03
esiti = insieme(12, lambda i: ra._controlla_password("ugo", f"sbagliata-{i}"))
ver(sorted(e.status_code for e in esiti) == [401] * 5 + [429] * 7,
    "il controllo della password, chiamato insieme da 12 thread: 5 prove e poi la pausa", [e.status_code for e in esiti])

# Lo stesso, pronto per chi controlla PIN e codici negli altri file: «in pausa? -> prova -> conta l'errore» tutto insieme.
provate = []


def pin_sbagliato() -> bool:
    provate.append(1)
    time.sleep(0.03)  # come una lettura del database
    return False


esiti = insieme(12, lambda i: ra._prova_limitata("pin:tino", pin_sbagliato))
ver(len(provate) == 5 and sum(1 for riuscita, attesa in esiti if attesa > 0) == 7 and not any(riuscita for riuscita, _ in esiti),
    "12 PIN sbagliati provati insieme: solo 5 vengono controllati, gli altri trovano la pausa", len(provate), esiti)
riuscita, attesa = ra._prova_limitata("pin:tino", lambda: provate.append(2) or True)
ver(not riuscita and attesa > 250 and 2 not in provate, "durante la pausa il PIN giusto non viene nemmeno controllato", riuscita, attesa)
ra._pin_errato("pin:rita")
ver(ra._prova_limitata("pin:rita", lambda: True) == (True, 0) and "pin:rita" not in ra._TENTATIVI_PIN,
    "una prova riuscita azzera il conto degli errori")

# ------------------------------------------------------------------ 3. database che non risponde: una frase chiara
def rotto(*a, **k):
    raise ConnectionError("il database non risponde")


da_capo()
vera_lettura = users.ottieni_utente
users.ottieni_utente = rotto
r = gira(una("POST", "/login", data={"username": "lena", "password": "password-lena-2"}, headers=rete(9)))
users.ottieni_utente = vera_lettura
ver(r.status_code == 503 and "problema momentaneo" in r.text and "Internal Server Error" not in r.text and 'value="lena"' in r.text,
    "login col database che non risponde: «Jack ha un problema momentaneo», non la pagina bianca d'errore", r.status_code)
r = gira(una("POST", "/login", data={"username": "lena", "password": "password-lena-2"}, headers=rete(9)))
ver(r.status_code == 303, "...e appena il database torna si entra (l'errore del server non conta come password sbagliata)", r.status_code)

# ------------------------------------------------------------------ 5. iscrizioni nello stesso istante: nomi diversi
da_capo(0.03)
nomi = insieme(8, lambda i: users.registra_con_nome_libero(f"mario@dominio{i}.it", None, True))
ver(len(set(nomi)) == 8 and all(users.trova_da_email(f"mario@dominio{i}.it")["username"] == nomi[i] for i in range(8)),
    "8 mario@... iscritti nello stesso istante: 8 nomi diversi, ognuno col suo account", sorted(nomi))
chiusa_durante_il_calcolo = []
vero_calcolo = users._hash_password
users._hash_password = lambda password: (chiusa_durante_il_calcolo.append(users._serratura_nomi.locked()), vero_calcolo(password))[1]
users.registra_con_nome_libero("piero@esempio.it", "lunga-12345", True)
users._hash_password = vero_calcolo
ver(chiusa_durante_il_calcolo == [False] and users.verifica_password("piero", "lunga-12345"),
    "il calcolo della password (lento) si fa prima di chiudere la serratura dei nomi: chi si iscrive insieme non lo aspetta")
risposte = gira(raffica(6, "POST", "/registrati", lambda i: {
    "data": {"accetto": "1", "email": f"carlo@dominio{i}.it", "password": "lunga-12345"}, "headers": rete(20 + i)}))
carli = {(users.trova_da_email(f"carlo@dominio{i}.it") or {}).get("username") for i in range(6)}
ver(conta(risposte, 303) == 6 and len(carli) == 6 and None not in carli,
    "6 iscrizioni insieme dalla pagina: 6 account con nomi diversi", [r.status_code for r in risposte], carli)
ver(not sul_ciclo, "...senza fermare il ciclo di tutti", sul_ciclo)

# ------------------------------------------------------------------ 6. il controllo della sessione per le rotte degli altri file
# Le rotte async degli altri file chiamano _require_user nel ciclo: con scalda_sessione come dipendenza di tutta
# l'app il controllo (che ogni tanto rilegge il database) e' gia' stato fatto in un thread.
con = FastAPI(dependencies=[Depends(wc.scalda_sessione)])


@con.get("/chi")
async def chi(request: Request):
    return {"utente": wc._require_user(request)}


for cache in (auth.dispositivi._revocati, auth.dispositivi._chiuse, users._BLOCCATI):
    cache.clear()  # come dopo un minuto: il controllo deve rileggere il database


async def chiedi(app, intestazioni):
    async with cliente(app) as c:
        return await c.get("/chi", headers=intestazioni)


da_capo(0.05)
r = gira(chiedi(con, dentro("lena")))
ver(r.status_code == 200 and r.json() == {"utente": "lena"}, "con scalda_sessione la rotta riconosce chi e' dentro", r.text[:100])
ver(not sul_ciclo and "preferenze.leggi" in fuori, "...e la rilettura del database e' avvenuta in un thread, non nel ciclo di tutti", sul_ciclo, fuori)
da_capo()
r = gira(chiedi(con, {}))
ver(r.status_code == 200 and r.json() == {"utente": None} and not fuori and not sul_ciclo, "senza cookie non fa niente")
r = gira(chiedi(con, {"cookie": f"{auth.COOKIE_NAME}=finto"}))
ver(r.status_code == 200 and r.json() == {"utente": None}, "un cookie non valido non rompe niente")
vera_sessione = auth.read_session
chiamate = []


def sessione_rotta(gettone):
    chiamate.append(threading.current_thread() is CICLO)
    if len(chiamate) == 1:
        raise ConnectionError("il database non risponde")
    return vera_sessione(gettone)


auth.read_session = sessione_rotta
for cache in (auth.dispositivi._revocati, auth.dispositivi._chiuse, users._BLOCCATI):
    cache.clear()  # memoria scaduta: il controllo in anticipo (in un thread) deve rileggere il database
r = gira(chiedi(con, dentro("lena")))
auth.read_session = vera_sessione
ver(r.status_code == 200 and r.json() == {"utente": "lena"} and chiamate == [False, True],
    "se il controllo in anticipo fallisce, decide la rotta come prima", r.text[:100], chiamate)

# Con il controllo gia' in memoria (quasi sempre) niente thread: prima ogni richiesta faceva la fila per uno degli 8
# thread delle sessioni, anche senza niente da leggere (prova di carico del 21/12: con 300 persone, secondi di attesa).
chiamate.clear()
auth.read_session = sessione_rotta
chiamate.append(None)  # cosi' sessione_rotta non solleva: qui si guarda solo DOVE viene chiamata
r = gira(chiedi(con, dentro("lena")))
auth.read_session = vera_sessione
ver(r.status_code == 200 and r.json() == {"utente": "lena"} and chiamate == [None, True],
    "controllo gia' in memoria: lo fa la rotta, senza passare da un thread", chiamate)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
