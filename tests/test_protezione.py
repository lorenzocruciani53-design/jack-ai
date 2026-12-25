"""La guida «Proteggi il tuo account» (app/protezione.py, 24/12/2026): a chi compare, quando torna dopo «Più tardi», e i pezzi della verifica in
due passaggi che usa (il quadrato da inquadrare, la chiave che si ritrova tornando dall'app dei codici). Niente servizi veri."""
import os
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", SMTP_HOST="", STRIPE_SECRET_KEY="",
                  SITE_URL="https://jack.prova", RENDER_EXTERNAL_URL="", OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", NVIDIA_NIM_API_KEY="",
                  GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET="", APPLE_CLIENT_ID="", AMMINISTRATORI="capa", JACK_PERSONALE="", EMAIL_MITTENTE="jack@prova.it",
                  SECRET_KEY="prova-protezione")
import pathlib, re, sys, time, warnings
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
from datetime import timedelta
from fastapi.testclient import TestClient
from app import auth, collegamento_pc, conferme, config, due_passaggi, email_limiti, email_sender, main, preferenze, protezione, users

assert not config.SUPABASE_URL
ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else str(extra)[:600])
    ok &= bool(c)


codici, avvisi = [], []


async def codice_finto(email, cosa, codice, minuti):
    codici.append(codice)


async def avviso_finto(destinatario, oggetto, *a, **k):
    avvisi.append(oggetto)
email_sender.servizio_configurato = lambda: "prova"
email_sender.invia_codice, email_sender.invia_avviso = codice_finto, avviso_finto
PRIMA, DOPO = (protezione.DAL - timedelta(days=30)).isoformat(), (protezione.DAL + timedelta(minutes=1)).isoformat()
PASSWORD = "UnaPasswordLunga5"


def nasce(nome: str, quando: str | None = PRIMA, password: str | None = PASSWORD, email: bool = True) -> str:
    users.registra(nome, f"{nome}@prova.it" if email else "", password, confermata=True)
    users._ottieni_backend().aggiorna(nome, {"created_at": quando})
    return nome


def dentro(chi: str, **k) -> TestClient:
    c = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
    c.cookies.set(auth.COOKIE_NAME, auth.create_session_token(chi, k.pop("sid", None), **k))
    return c


manca = lambda c: c.get("/api/whoami").json()["proteggi"]  # noqa: E731

# ------------------------------------------------------------------ a chi compare
ada = dentro(nasce("ada"))
ver(manca(ada) == {"password": True}, "chi ha un account da prima: password nuova e codice", manca(ada))
ver(manca(dentro(nasce("bea", None))) == {"password": True}, "anche se dell'account non si sa la data")
ver(manca(dentro(nasce("carla", PRIMA.replace("+01:00", "")))) == {"password": True}, "e se la data non dice il fuso")
ver(manca(dentro(nasce("dina", DOPO))) is None, "chi si e' iscritto dopo: niente")
ver(manca(dentro(nasce("elsa", password=None))) is None, "chi entra solo con Google o Apple: niente")
nasce("mia", email=False)
ver(manca(dentro("mia")) == {"password": True} and manca(dentro("mia", sid="mai-visto", nuovo=True)) is None,
    "senza un'email: sui dispositivi di sempre si', da uno mai visto no (da li' non la potrebbe finire)")
nasce("fede"); preferenze.aggiorna_interni("fede", lambda d: d.update(_da_configurare=True))
nasce("gina"); users._ottieni_backend().aggiorna("gina", {"deve_cambiare_password": True})
ver(manca(dentro("fede")) is None and manca(dentro("gina")) is None, "chi sta ancora configurando Jack, o ha la password provvisoria: non adesso")
collegamento_pc.locale, vero = (lambda: True), collegamento_pc.locale
ver(protezione.manca(users.ottieni_utente("ada"), preferenze.interni("ada")) is None, "nel Jack che gira sul proprio PC: niente")
collegamento_pc.locale = vero
r = dentro("gina").post("/api/imposta-password", json={"password": "SceltaDaGina12"})
ver(r.status_code == 200 and manca(dentro("gina")) == {"password": False}, "scelta la password vera al posto di quella provvisoria: resta solo il codice", r.text)

# ------------------------------------------------------------------ passo dopo passo, anche da un dispositivo mai visto
nuovo = dentro("ada", sid="mai-visto", nuovo=True)
r = nuovo.post("/api/due-passaggi/inizia", json={"password": PASSWORD})
ver(r.status_code == 403 and "prima volta" in r.json()["error"], "da un dispositivo mai visto, con la sola password, il codice non si accende", r.text)
r = nuovo.post("/api/cambia-password", json={"attuale": PASSWORD, "nuova": "Nuovissima-77"})
ver(r.status_code == 202 and len(codici) == 1 and manca(nuovo) == {"password": True}, "la password nuova chiede il codice via email", r.text)
r = nuovo.post("/api/cambia-password", json={"attuale": PASSWORD, "nuova": "Nuovissima-77", "codice": codici[-1]})
ver(r.status_code == 200 and manca(nuovo) == {"password": False}, "cambiata: resta il codice dal telefono", r.text)
ver(ada.get("/api/whoami").status_code == 401, "gli altri dispositivi sono usciti")
r = nuovo.post("/api/due-passaggi/inizia", json={"password": "Nuovissima-77"})
ver(r.status_code == 200, "chi ha scritto il codice dell'email e' lui: il passo dopo non glielo richiede", r.text)
d = r.json()

# ------------------------------------------------------------------ il quadrato
import segno
giusto = segno.make(d["link"], error="m", micro=False).matrix
disegnato = [[0] * d["qr"]["lato"] for _ in range(d["qr"]["lato"])]
pezzi = re.findall(r"M(\d+) (\d+)h(\d+)v1h-(\d+)z", d["qr"]["segno"])
for x, y, n, _ in pezzi:
    for i in range(int(n)):
        disegnato[int(y)][int(x) + i] += 1
ver(disegnato == [[int(bool(v)) for v in riga] for riga in giusto], "il quadrato e' quello del link, quadretto per quadretto")
ver("".join(f"M{x} {y}h{n}v1h-{m}z" for x, y, n, m in pezzi) == d["qr"]["segno"], "...e nel disegno non c'e' altro")
ver(d["segreto"] in d["link"] and "issuer=Jack" in d["link"], "il link e' quello delle app dei codici", d["link"].split("?")[0])

# ------------------------------------------------------------------ si va nell'app dei codici e si torna
inizia = lambda c, p="Nuovissima-77": c.post("/api/due-passaggi/inizia", json={"password": p}).json()  # noqa: E731
ver(inizia(nuovo)["segreto"] == d["segreto"], "la pagina si e' ricaricata: la chiave e' ancora quella gia' aggiunta")
altro = inizia(dentro("ada", sid="un-altro"))
ver(altro["segreto"] != d["segreto"], "da un altro dispositivo la chiave e' nuova: chi ne avesse chiesta una prima non ce l'ha")
ver(inizia(nuovo)["segreto"] not in (d["segreto"], altro["segreto"]), "...e quella di prima non torna piu'")
ultimo = inizia(nuovo)["segreto"]
preferenze.aggiorna_interni("ada", lambda x: x["_2fa"].update(dal=int(time.time()) - due_passaggi.RIPRENDE - 1))
ver(inizia(nuovo)["segreto"] != ultimo, "dopo un quarto d'ora se ne fa una nuova")
ultimo = inizia(nuovo)["segreto"]
r = nuovo.post("/api/due-passaggi/conferma", json={"codice": due_passaggi._codice(ultimo, int(time.time() // 30))})
ver(r.status_code == 200 and len(r.json()["recuperi"]) == 8 and manca(nuovo) is None, "acceso il codice: la guida non torna piu'", r.text[:80])
ver(nuovo.post("/api/due-passaggi/inizia", json={"password": "Nuovissima-77"}).status_code == 400 and "sid" not in preferenze.interni("ada")["_2fa"], "da acceso non si ricomincia")

# ------------------------------------------------------------------ «Più tardi»
GIORNO = 86400


def rimandi(c, chi: str, quante: int) -> list[float]:
    """Quanti giorni resta via, ogni volta che si tocca «Più tardi»."""
    esiti = []
    for _ in range(quante):
        assert c.post("/api/protezione/dopo").json() == {"ok": True}
        esiti.append((preferenze.interni(chi)["_protezione"]["fino"] - time.time()) / GIORNO)
        assert manca(c) is None, "rimandata, ma c'e' ancora"
        preferenze.aggiorna_interni(chi, lambda d: d["_protezione"].update(fino=int(time.time()) - 1))
        assert manca(c), "passato il tempo, non torna"
    return esiti


bea = dentro("bea")
giorni = rimandi(bea, "bea", 5)
ver([round(g) for g in giorni] == [1, 3, 7, 7, 7] and all(g < round(g) for g in giorni), "«Più tardi»: torna il giorno dopo, poi dopo tre, poi una volta a settimana", giorni)
capa = dentro(nasce("capa"))
ver([round(g) for g in rimandi(capa, "capa", 4)] == [1, 1, 1, 1], "a chi gestisce Jack ogni giorno")
estraneo = dentro("bea", sid="di-un-altro", nuovo=True)
ver(estraneo.post("/api/protezione/dopo").status_code == 200 and manca(bea) == {"password": True}, "da un dispositivo da confermare «Più tardi» non la nasconde agli altri")
ver(TestClient(main.app).post("/api/protezione/dopo").status_code == 401, "chi non e' entrato: no")

# ------------------------------------------------------------------ la password nuova dal link via email
token = users.genera_reset("carla")
r = TestClient(main.app, follow_redirects=False, base_url="https://testserver").post(f"/reset-password/{token}", data={"password": "Dal-link-1234"})
ver(r.status_code == 303 and manca(dentro("carla")) == {"password": False}, "chi non la ricordava e l'ha rifatta dal link: resta solo il codice", (r.status_code, r.headers.get("location")))

# ------------------------------------------------------------------ la Gestione si apre solo con la verifica accesa
os.environ["AMMINISTRATORI"] = "capa, nuova, senzapassword"
gestione = lambda c: c.get("/api/gestione/utenti")  # noqa: E731
capa.post("/api/protezione/dopo")
r = gestione(capa)
ver(manca(capa) is None and r.status_code == 403 and r.json()["proteggi"] == {"password": True} and "verifica in due passaggi" in r.json()["error"],
    "chi gestisce Jack e la rimanda non apre la Gestione: gli dice che cosa manca", r.text)
protezione.password_nuova("capa")
ver(gestione(capa).json()["proteggi"] == {"password": False}, "la password l'ha gia' cambiata: resta il codice")
ver(gestione(dentro(nasce("nuova", DOPO))).json()["proteggi"] == {"password": False}, "e a chi si e' iscritto dopo non si chiede di cambiarla")
r = gestione(dentro(nasce("senzapassword", password=None)))
ver(r.status_code == 403 and r.json()["proteggi"] == {}, "chi entra senza una password la accende dalle impostazioni", r.text)
veri_interni, preferenze.interni = preferenze.interni, lambda u: (_ for _ in ()).throw(RuntimeError("database fermo"))
fermo = TestClient(main.app, base_url="https://testserver", raise_server_exceptions=False, cookies={auth.COOKIE_NAME: auth.create_session_token("capa")})
r = gestione(fermo)
preferenze.interni = veri_interni
ver(r.status_code >= 400 and "utenti" not in r.text, "se il database non risponde non si sa, quindi resta chiusa", (r.status_code, r.text[:200]))
os.environ["JACK_PERSONALE"] = "1"
ver(protezione.prima_della_gestione("capa") is None, "nel Jack del proprio PC non serve")
os.environ["JACK_PERSONALE"] = ""
due_passaggi.conferma("capa", due_passaggi._codice(due_passaggi.inizia("capa")[0], int(time.time() // 30)))
ver(gestione(capa).status_code == 200 and gestione(bea).json() == {"error": "Solo per chi gestisce Jack."}, "accesa, si apre; agli altri resta chiusa come prima", gestione(bea).text)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
