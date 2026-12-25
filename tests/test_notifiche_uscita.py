"""Le notifiche valgono finche' vale l'accesso: uscendo, scollegando un dispositivo da lontano o cambiando la password li'
non arrivano piu'; la stessa persona che rientra le ritrova accese, un'altra nello stesso browser no.
Uso: python tests/test_notifiche_uscita.py"""
import asyncio
import json
import os
import re
import sys
import time
from pathlib import Path

os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="",
                  NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="",
                  BREVO_API_KEY="", RESEND_API_KEY="", STRIPE_SECRET_KEY="", JACK_PERSONALE="", AMMINISTRATORI="",
                  RENDER_EXTERNAL_URL="")
os.environ["SECRET_KEY"] = "prova-prova-prova-prova-prova-prova-prova"
RADICE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))

from starlette.testclient import TestClient  # noqa: E402

from app import auth, dispositivi, main, preferenze, push, users  # noqa: E402

ko = fatti = 0


def ver(cond, cosa, extra=""):
    global ko, fatti
    fatti += 1
    if not cond:
        ko += 1
        print("FAIL", cosa, extra)


def indirizzo(n):
    return f"https://fcm.googleapis.com/fcm/send/{n}"


def iscrizione(n, **altro):
    return {"endpoint": indirizzo(n), "keys": {"p256dh": "a" * 87, "auth": "b" * 22}, **altro}


def accese(u):
    return sorted(s["endpoint"].rsplit("/", 1)[-1] for s in push.sottoscrizioni_di(u))


def righe(u):
    return sorted(s["endpoint"].rsplit("/", 1)[-1] for s in push.tutte(u))


def entra(u):
    c = TestClient(main.app, follow_redirects=False)
    c.cookies.set(auth.COOKIE_NAME, auth.create_session_token(u))
    return c


def accendi(c, n, **altro):
    return c.post("/api/push/sottoscrivi", json=iscrizione(n, **altro)).json().get("ok")


def riprendi(c, n):
    return accendi(c, n, riprendi=True)


for nome in ("nora", "ugo", "vera"):
    users.registra(nome, f"{nome}@example.com", "una-password-1", confermata=True)

# --- «Esci»: li' non arriva piu' niente, sugli altri dispositivi si'
pc, tel = entra("nora"), entra("nora")
ver(accendi(pc, "pc") and accendi(tel, "tel"), "si accendono su due dispositivi")
ver(accese("nora") == ["pc", "tel"], "arrivano su tutti e due", accese("nora"))
ver(pc.get("/api/whoami").json()["notifiche_qui"] and pc.get("/api/push/stato").json()["qui"], "la pagina sa che qui sono accese")
ver(pc.get("/logout").headers["location"] == "/", "esce dal PC")
ver(accese("nora") == ["tel"] and righe("nora") == ["tel"], "uscita dal PC: resta il telefono", (accese("nora"), righe("nora")))

# --- un'altra persona nello stesso browser non se le trova accese; se le vuole, sono sue
altro = entra("ugo")
ver(altro.get("/api/whoami").json()["notifiche_qui"] is False, "chi entra dopo non le ha")
ver(riprendi(altro, "pc") is False and accese("ugo") == [], "e la pagina non gliele accende da sola")
ver(accendi(altro, "pc") and accese("ugo") == ["pc"] and accese("nora") == ["tel"], "le accende lui: arrivano le sue")
altro.get("/logout")

# --- la stessa persona rientra: le ritrova senza rifare niente
di_nuovo = entra("nora")
ver(di_nuovo.get("/api/whoami").json()["notifiche_qui"] is False, "rientrata: ancora spente")
ver(riprendi(di_nuovo, "pc") and accese("nora") == ["pc", "tel"], "la pagina le riaccende", accese("nora"))
ver(di_nuovo.get("/api/whoami").json()["notifiche_qui"] is True, "e adesso lo sa")
ver(riprendi(di_nuovo, "mai-visto") is False, "un browser mai visto non si accende da solo")

# --- un dispositivo scollegato da lontano
sid_tel = auth.scritta(tel.cookies.get(auth.COOKIE_NAME))["s"]
dispositivi.rimuovi("nora", sid_tel)
ver(accese("nora") == ["pc"] and righe("nora") == ["pc"], "telefono scollegato: li' non arriva piu'", accese("nora"))
ver(tel.post("/api/push/sottoscrivi", json=iscrizione("tel")).status_code == 401, "e da li' non si riaccendono")

# --- password cambiata o «Esci da tutti»: tutte, anche quelle accese con lo stesso cookie copiato
accendi(di_nuovo, "copiato")
nuovo = dispositivi.nuovo_id()
vecchio = auth.scritta(di_nuovo.cookies.get(auth.COOKIE_NAME))
dispositivi.chiudi_tutte("nora", nuovo, vecchio["s"])
ver(accese("nora") == [] and righe("nora") == [], "chiusi tutti: nessuna resta accesa", righe("nora"))
ver(push.sottoscrivi("nora", indirizzo("copiato"), "a" * 87, "b" * 22, vecchio) is False and righe("nora") == [],
    "una richiesta gia' partita con l'accesso chiuso non salva niente")
time.sleep(0.01)
qui = TestClient(main.app, follow_redirects=False)
qui.cookies.set(auth.COOKIE_NAME, auth.create_session_token("nora", nuovo))
ver(riprendi(qui, "pc") and accese("nora") == ["pc"], "chi ha chiuso gli altri le riprende col suo accesso nuovo")

# --- spente dalle Impostazioni: non tornano da sole
ver(qui.post("/api/push/annulla", json={"endpoint": indirizzo("pc")}).json()["ok"] and righe("nora") == [], "spente da chi le aveva")
ver(riprendi(qui, "pc") is False, "e aprendo Jack restano spente")
ver("_push" not in preferenze.interni("nora"), "nella riga non resta niente di acceso", preferenze.interni("nora").get("_push"))

# --- il browser ha cambiato indirizzo da solo: quello vecchio non risponde, quello nuovo si riprende
accendi(qui, "primo")
push.annulla_sottoscrizione(indirizzo("primo"), "nora", morta=True)
ver(qui.get("/api/whoami").json()["notifiche_qui"] is False and riprendi(qui, "secondo") and accese("nora") == ["secondo"],
    "indirizzo cambiato dal browser: le notifiche continuano")

# --- le iscrizioni di prima di questo aggiornamento (nessun accesso scritto). Il termine vero e' il 1/2/2027: qui e' sempre domani
push._SENZA_ACCESSO_FINO_AL = time.time() + 86400
retro = push._ottieni_backend()
retro.salva("vera", indirizzo("vecchia-1"), "a" * 87, "b" * 22)
retro.salva("vera", indirizzo("vecchia-2"), "a" * 87, "b" * 22)
ver(accese("vera") == ["vecchia-1", "vecchia-2"], "quelle di prima continuano ad arrivare")
v1 = entra("vera")
ver(riprendi(v1, "vecchia-1") and push.qui(preferenze.interni("vera"), auth.scritta(v1.cookies.get(auth.COOKIE_NAME))["s"]),
    "aprendo Jack si legano all'accesso")
dispositivi.chiudi_tutte("vera")
ver(accese("vera") == [] and righe("vera") == [], "«Esci da tutti» spegne anche quelle mai legate")
retro.salva("vera", indirizzo("vecchia-3"), "a" * 87, "b" * 22)
ver(accese("vera") == [], "e una riga rimasta da prima non vale piu'")
v2 = entra("vera")
ver(riprendi(v2, "vecchia-2") and riprendi(v2, "vecchia-3") and accese("vera") == ["vecchia-2", "vecchia-3"], "rientrando le ritrova", accese("vera"))
retro.salva("ugo", indirizzo("di-allora"), "a" * 87, "b" * 22)
vero_tempo = push.time.time
try:
    push.time = type("T", (), {"time": staticmethod(lambda: push._SENZA_ACCESSO_FINO_AL + 1)})
    ver(accese("ugo") == [], "passato il termine non valgono piu'")
    push.togli_spente("ugo")
finally:
    push.time = time
ver("di-allora" not in righe("ugo"), "e si tolgono")
u2 = entra("ugo")
ver(riprendi(u2, "di-allora") and accese("ugo") == ["di-allora"], "ma chi torna dopo mesi le ritrova", accese("ugo"))

# --- l'app Android: stesso legame, e mai piu' di 20 dispositivi
app_tel = entra("ugo")
gettone = "t" * 120
ver(app_tel.post("/api/push/app", json={"token": gettone}).json()["ok"], "l'app manda il suo indirizzo")
ver(any(s["endpoint"] == "fcm:" + gettone for s in push.sottoscrizioni_di("ugo")), "e le notifiche arrivano li'")
app_tel.get("/logout")
ver(all(s["endpoint"] != "fcm:" + gettone for s in push.tutte("ugo")), "uscendo dall'app non arrivano piu' (nemmeno «Jack ti chiama»)")
ver(entra("ugo").post("/api/push/app", json={"token": gettone}).json()["ok"], "rientrando nell'app si')")
for n in range(30):
    push.sottoscrivi_app("ugo", f"{n:03d}" + "x" * 120)
ver(len(push.tutte("ugo")) == push.MAX_DISPOSITIVI and len(preferenze.interni("ugo")["_push"]) <= push.MAX_DISPOSITIVI, "al massimo 20, anche dall'app", len(push.tutte("ugo")))

# --- `manda` non si fida delle righe: una rimasta da un accesso chiuso non riceve
from app import notifiche_app  # noqa: E402
mandate = []
notifiche_app.disponibile = lambda: True
notifiche_app.manda = lambda token, *a, **k: mandate.append(token) or "ok"
push.disponibile = lambda: False
s3 = entra("vera")
s3.post("/api/push/app", json={"token": gettone})
dispositivi.rimuovi("vera", auth.scritta(s3.cookies.get(auth.COOKIE_NAME))["s"])
retro.salva("vera", "fcm:" + gettone, "android", "-")  # come se la riga non si fosse tolta
ver(push.manda("vera", "Promemoria", "testo privato") == 0 and not mandate, "niente a un telefono scollegato", mandate)
ver(all(s["endpoint"] != "fcm:" + gettone for s in push.tutte("vera")), "e la riga si toglie")

# --- buttato fuori mentre la richiesta sta ancora arrivando: chi la manda un pezzo alla volta non la finisce
def a_pezzi(c, percorso, corpo, in_mezzo, metodo="POST"):
    """La richiesta vera, in due pezzi; fra l'uno e l'altro succede qualcosa. Ritorna (stato, risposta)."""
    dati, uscita, passo = json.dumps(corpo).encode(), [], [0]
    pezzi = [dati[:9], dati[9:]]

    async def receive():
        passo[0] += 1
        if passo[0] == 2:
            await asyncio.sleep(0.04)  # l'orologio di Windows va a scatti di 15 millesimi: l'accesso dev'essere di prima
            in_mezzo()
        if passo[0] <= 2:
            return {"type": "http.request", "body": pezzi[passo[0] - 1], "more_body": passo[0] == 1}
        await asyncio.sleep(30)
        return {"type": "http.disconnect"}

    async def send(m):
        uscita.append(m)
    asyncio.run(main.app({"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": metodo, "scheme": "http", "path": percorso,
                          "raw_path": percorso.encode(), "query_string": b"", "root_path": "", "client": ("127.0.0.1", 5000), "server": ("testserver", 80),
                          "headers": [(b"host", b"testserver"), (b"content-type", b"application/json"), (b"content-length", str(len(dati)).encode()),
                                      (b"cookie", f"{auth.COOKIE_NAME}={c.cookies.get(auth.COOKIE_NAME)}".encode())]}, receive, send))
    return uscita[0]["status"], json.loads(b"".join(m.get("body") or b"" for m in uscita[1:]) or b"null")


users.registra("lento", "lento@example.com", "una-password-1", confermata=True)
di_serie = main._LimiteCorpo.A_RILENTO
for nome, soglia in (("la rotta da sola", 10 ** 9), ("il controllo che vale per tutte", -1)):
    main._LimiteCorpo.A_RILENTO = soglia
    for percorso, corpo in (("/api/push/sottoscrivi", iscrizione("ladro")), ("/api/push/sottoscrivi", iscrizione("ladro", riprendi=True)),
                            ("/api/push/app", {"token": "z" * 120})):
        ladro = entra("lento")
        accendi(ladro, "ladro")  # le aveva: con «riprendi» gli tornerebbero
        stato, detto = a_pezzi(ladro, percorso, corpo, lambda: dispositivi.chiudi_tutte("lento"))
        ver(righe("lento") == [] and (stato == 401 or detto.get("ok") is False), f"{percorso}: chiuso in mezzo, non resta niente ({nome})", (stato, detto, righe("lento")))
        ver(a_pezzi(entra("lento"), percorso, corpo, lambda: None)[0] == 200, f"{percorso}: a pezzi ma ancora dentro, funziona ({nome})")
        dispositivi.chiudi_tutte("lento")
prima = preferenze.ottieni("lento")
stato, detto = a_pezzi(entra("lento"), "/api/preferenze", {"tono": "formale"}, lambda: dispositivi.chiudi_tutte("lento"), "PATCH")
ver(stato == 401 and preferenze.ottieni("lento") == prima, "e vale per ogni altra richiesta", (stato, detto))
stato, detto = a_pezzi(entra("lento"), "/api/preferenze", {"tono": "formale"}, lambda: None, "PATCH")
ver(stato == 200 and preferenze.ottieni("lento") != prima, "che invece, se e' ancora dentro, arriva in fondo", (stato, detto))
main._LimiteCorpo.A_RILENTO = di_serie
letti = []
vera_lettura, main._ancora_dentro = main._ancora_dentro, lambda scope: letti.append(1) or True
ver(accendi(entra("lento"), "svelto") and not letti, "chi manda tutto insieme non fa rileggere niente")
main._ancora_dentro = vera_lettura

# --- la pagina di accesso aperta da un link (la password, «Sei tu?») sa se in questo browser c'e' gia' qualcuno
dentro = lambda r: "data-dentro" in re.search(r"<body[^>]*>", r.text)[0]  # noqa: E731
casa = entra("nora")
ver(all(dentro(casa.get(p)) for p in ("/password-dimenticata", "/reset-password/abc")), "c'e' qualcuno: la pagina lo sa, e non pulisce")
ver(dentro(casa.post("/login", data={"username": "ugo", "password": "sbagliata"})), "anche sbagliando la password in una scheda rimasta aperta")
ver(not any(dentro(TestClient(main.app).get(p)) for p in ("/", "/password-dimenticata", "/reset-password/abc")), "nessuno: pulisce")
chiuso = entra("nora")
dispositivi.rimuovi("nora", auth.scritta(chiuso.cookies.get(auth.COOKIE_NAME))["s"])
ver(not dentro(chiuso.get("/", follow_redirects=True)) and not dentro(chiuso.get("/password-dimenticata")), "scollegato da lontano: pulisce")


# --- al posto di uno che non era uscito entra un altro: per il primo e' un'uscita
def link_password(chi):
    return "/reset-password/" + users.genera_reset(chi)


accendi(casa, "di-casa")
sid = auth.scritta(casa.cookies.get(auth.COOKIE_NAME))["s"]
stesso = casa.post(link_password("nora"), data={"password": "una-password-2"})
ver(stesso.status_code == 303 and stesso.headers["location"] == "/chat", "la stessa persona che cambia la password va dritta in Jack", stesso.status_code)
casa = entra("nora")
accendi(casa, "di-casa")
sid = auth.scritta(casa.cookies.get(auth.COOKIE_NAME))["s"]
r = casa.post(link_password("ugo"), data={"password": "una-password-3"})
ver(r.status_code == 200 and "/static/pulizia.js" in r.text and "data-subito" in r.text and 'id="torna" href="/chat"' in r.text
    and r.text.index("pulizia.js") < r.text.index("torna.js"), "un'altra persona: prima una pagina che ripulisce", (r.status_code, r.text[-600:]))
ver(casa.get("/api/whoami").json()["username"] == "ugo", "e poi e' dentro lei")
ver(dispositivi.revocato("nora", sid) and "di-casa" not in accese("nora"), "l'accesso di prima e' chiuso, con le sue notifiche", accese("nora"))
ver(TestClient(main.app, follow_redirects=False).post(link_password("vera"), data={"password": "una-password-4"}).headers.get("location") == "/chat",
    "se non c'era nessuno si va dritti in Jack")

# --- il database delle notifiche che non risponde non impedisce di uscire
vere = push.tutte
push.tutte = lambda u: (_ for _ in ()).throw(RuntimeError("giu'"))
try:
    dispositivi.chiudi_tutte("vera")
    dispositivi.rimuovi("vera", "x")
    ver(True, "si esce lo stesso")
except Exception as exc:  # noqa: BLE001
    ver(False, "si esce lo stesso", repr(exc))
finally:
    push.tutte = vere

print(f"\n{fatti - ko} ok, {ko} falliti")
sys.exit(1 if ko else 0)
