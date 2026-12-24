"""La verifica in due passaggi: accenderla, entrare (la password e poi una pagina solo per il codice), i codici di riserva, spegnerla."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="")  # Niente servizi veri nelle prove
import copy, pathlib, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
os.environ.update(SECRET_KEY="k", OPENROUTER_API_KEY="x", DATI_LOCALI_DIR=tempfile.mkdtemp())
from fastapi.testclient import TestClient
from app import auth, conferme, due_passaggi as d, main, preferenze, rotte_accesso as ra, sono_io
from app import users as _utenti; _utenti.registra("prova", "prova@example.com", "prova-12345", confermata=True)  # account di prova
ok = lambda c, m: print(("OK  " if c else "FAIL"), m) or (c or sys.exit(1))
# Vettore ufficiale RFC 6238 (SHA1, tempo 59 s).
ok(d._codice("GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ", 59 // 30) == "287082", "codici uguali a quelli delle app")

browser = lambda: TestClient(main.app, follow_redirects=False)
password = lambda c, scritta="prova-12345": c.post("/login", data={"username": "prova", "password": scritta})
dove = lambda r: r.headers.get("location")
dentro = lambda c: c.get("/api/preferenze").status_code == 200


def col_codice(codice, c=None, **altro):
    """Un browser che ha gia' scritto la password giusta, e adesso questo codice."""
    c = c or browser()
    if not c.cookies.get(ra._ATTESA_CODICE):
        password(c)
    return c, c.post("/login/codice", data={"codice": codice, **altro})


c = browser(); c.__enter__()  # l'avvio crea l'account di prova
ok(dove(password(c)) == "/chat", "senza due passaggi si entra come prima")
ok(c.post("/api/due-passaggi/inizia", json={"password": "sbagliata"}).status_code != 200, "serve la password per attivare")
segreto = c.post("/api/due-passaggi/inizia", json={"password": "prova-12345"}).json()["segreto"]
ok(dove(password(browser())) == "/chat", "finché non confermi non è attivo")
adesso = lambda passo=0: d._codice(segreto, int(time.time() // 30) + passo)
recuperi = c.post("/api/due-passaggi/conferma", json={"codice": adesso(-1)}).json()["recuperi"]
ok(len(recuperi) == 8 and c.get("/api/due-passaggi").json()["attivo"], "confermato: 8 codici di riserva")

# ------------------------------------------------------------------ la password giusta apre una pagina solo per il codice
via = browser()
r = password(via)
ok(r.status_code == 303 and dove(r) == "/?modo=codice" and not dentro(via), "password giusta: si va alla pagina del codice, e ancora non si e' dentro")
pagina = via.get(dove(r)).text
ok('data-modo="codice"' in pagina and 'action="/login/codice"' in pagina, "la pagina del codice")
ok('data-modo="codice"' in via.get("/").text, "riaprendo Jack (sul telefono si passa all'app dei codici) si ritrova quella")
ok('data-modo="registrati"' in via.get("/?modo=registrati").text, "...ma chi vuole registrarsi si registra")
ok(password(browser(), "sbagliata-1").status_code == 401, "con la password sbagliata si resta all'accesso")
ok('data-modo="accedi"' in browser().get("/?modo=codice").text, "senza la password la pagina del codice non si apre")
ok(dove(browser().post("/login/codice", data={"codice": adesso()})) == "/?errore=codice-scaduto", "...e il codice da solo non basta")

# ------------------------------------------------------------------ sbagliato: se ne scrive un altro li'
r = via.post("/login/codice", data={"codice": "000000"})
ok(r.status_code == 401 and 'data-modo="codice"' in r.text and "Codice sbagliato, scaduto o già usato" in r.text and not dentro(via), "codice sbagliato: si resta li'")
ok(dove(via.post("/login/codice", data={"codice": "  "})) == "/?modo=codice", "niente di scritto: non e' un errore")
buono = adesso()
r = via.post("/login/codice", data={"codice": f"{buono[:3]} {buono[3:]}"})
ok(dove(r) == "/chat" and dentro(via), "poi quello giusto, senza rimettere la password: dentro")
ok(not via.cookies.get(ra._ATTESA_CODICE), "entrati, quel passaggio e' finito")
ok(col_codice(buono)[1].status_code == 401, "lo stesso codice non vale due volte")

# ------------------------------------------------------------------ i codici di riserva
via, r = col_codice(recuperi[0], riserva="1")
ok(dove(r) == "/chat" and dentro(via), "codice di riserva")
via, r = col_codice(recuperi[0], riserva="1")
ok(r.status_code == 401 and 'data-modo="riserva"' in r.text and "Codice di riserva sbagliato o già usato" in r.text, "riserva usata una volta sola, e si resta coi codici di riserva")
ok(dove(col_codice(recuperi[1].replace("-", "").upper(), via)[1]) == "/chat", "...anche senza trattino, in maiuscolo e scritto nella casella del codice")

# ------------------------------------------------------------------ quanti ne restano, e averne di nuovi
rifai = lambda codice, scritta="prova-12345": c.post("/api/due-passaggi/riserve", json={"password": scritta, "codice": codice})
restano = lambda: c.get("/api/due-passaggi").json()["riserve"]
ok(restano() == 6, "ne ha usati due: ne restano sei")
ok(browser().post("/api/due-passaggi/riserve", json={"password": "prova-12345", "codice": recuperi[4]}).status_code == 401, "codici nuovi: solo chi e' entrato")
ok(rifai(recuperi[4], "sbagliata-1").status_code != 200 and rifai("000000").status_code == 400 and rifai("").status_code == 400 and restano() == 6, "...con la password e un codice giusto")
avvisi, conferme.avvisa, vero_avvisa = [], (lambda user, tipo, *a, **k: avvisi.append((user, tipo))), conferme.avvisa
r = rifai(recuperi[4])
nuovi = r.json()["recuperi"]
ok(r.status_code == 200 and len(set(nuovi)) == 8 == restano() and not set(nuovi) & set(recuperi), "otto codici nuovi")
ok(avvisi == [("prova", "riserve-nuove")], "...e lo sa per email")
conferme.avvisa = vero_avvisa
ok(col_codice(recuperi[5], riserva="1")[1].status_code == 401, "quelli di prima non valgono piu'")
ok(dove(col_codice(nuovi[0], riserva="1")[1]) == "/chat" and restano() == 7, "quelli nuovi si'")
ok(nuovi[1].replace("-", "") not in str(preferenze.interni("prova")), "qui restano solo le impronte")
recuperi = nuovi

# ------------------------------------------------------------------ lo stesso codice, due volte nello stesso istante
def insieme(codice, quanti=5):
    """Quante volte vale, se arriva tante volte insieme: tutte leggono prima che la prima lo consumi."""
    cancello, leggi = threading.Barrier(quanti), preferenze.interni

    def tutte_prima(chi):
        dati = copy.deepcopy(leggi(chi))
        cancello.wait(10)
        return dati
    preferenze.interni = tutte_prima
    try:
        with ThreadPoolExecutor(quanti) as fili:
            return sum(fili.map(lambda _: d.verifica("prova", codice), range(quanti)))
    finally:
        preferenze.interni = leggi


ok(insieme(recuperi[1]) == 1 and restano() == 6, "un codice di riserva mandato cinque volte insieme vale una volta")
preferenze.aggiorna_interni("prova", lambda p: p["_2fa"].pop("ultimo", None))
ok(insieme(adesso()) == 1, "...e anche quello dell'app")
preferenze.aggiorna_interni("prova", lambda p: p["_2fa"].pop("ultimo", None))

# ------------------------------------------------------------------ uscire, e il tempo che finisce
via = browser(); password(via)
ok('data-modo="accedi"' in via.get("/?modo=accedi").text and not via.cookies.get(ra._ATTESA_CODICE), "«Torna all'accesso»: si ricomincia dalla password")
ok(dove(via.post("/login/codice", data={"codice": recuperi[2]})) == "/?errore=codice-scaduto", "...e il codice non basta piu'")
via = browser(); password(via)
vero = time.time
time.time = lambda: vero() + 601
r = via.post("/login/codice", data={"codice": recuperi[2]})
ok(dove(r) == "/?errore=codice-scaduto" and "Il tempo per il codice è finito" in via.get(dove(r)).text, "dopo dieci minuti si ricomincia")
ok('data-modo="accedi"' in via.get("/").text, "...dalla password")
time.time = vero

# ------------------------------------------------------------------ in un browser dove c'e' gia' dentro un altro
_utenti.registra("altra", "altra@example.com", "altra-12345", confermata=True)
via = browser(); via.post("/login", data={"username": "altra", "password": "altra-12345"})
ok(dentro(via) and 'data-modo="codice"' in via.get(dove(password(via))).text, "chi entra al posto di un altro vede la pagina del codice")
ok(dove(via.get("/")) == "/chat", "...e finche' non lo scrive resta dentro l'altro")

# ------------------------------------------------------------------ spenti mentre qualcuno, con la sola password, aspettava alla pagina del codice
via = browser(); password(via)
ladro = browser(); password(ladro)
ok("_2fa" not in c.get("/api/preferenze").text and segreto not in c.get("/api/preferenze").text, "il segreto non esce dalle preferenze")
preferenze.azzera("prova")
ok(d.attivo("prova"), "azzerare le preferenze non lo spegne")
ok(c.post("/api/due-passaggi/spegni", json={"password": "prova-12345", "codice": recuperi[3]}).status_code == 200 and not d.attivo("prova"), "si spegne con password e codice")
ok(rifai("123456").status_code == 400 and c.get("/api/due-passaggi").json() == {"attivo": False, "riserve": 0}, "da spenti non ci sono codici di riserva")
r = ladro.post("/login/codice", data={"codice": "123456"})
ok(dove(r) == "/?errore=codice-scaduto" and not dentro(ladro) and not ladro.cookies.get(ra._ATTESA_CODICE), "chi aspettava col codice non entra: si ricomincia dalla password")
sono_io.mai_visto, vero = (lambda request, user: True), sono_io.mai_visto
password(ladro)
ok(auth.read_session(ladro.cookies.get(auth.COOKIE_NAME)).get("n") == 1, "...e di li' passa dai controlli di chi entra con la sola password")
sono_io.mai_visto = vero

# ------------------------------------------------------------------ le cifre delle altre tastiere
ok([d._pulisci(x) for x in ("١٢٣٤٥٦", "۱۲۳۴۵۶", "१२३४५६", "é²12345", "ABCDE-12345")] == ["123456"] * 3 + ["12345", "abcde12345"], "le cifre arabe, persiane e hindi valgono come le nostre")
