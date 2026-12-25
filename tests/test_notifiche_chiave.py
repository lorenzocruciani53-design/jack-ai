"""Le notifiche del browser (app/push.py, static/avvisi.js) e la chiave con cui il server le firma.
- La chiave si legge comunque sia stata incollata, e quella pubblica si ricava: due che non vanno insieme non capitano piu'.
- Quello che parte lo accettano Apple e Google (scadenza, firma, mittente), e una consegna fallita si legge nei log.
- Se il server cambia chiave, chi aveva gia' acceso le notifiche le ritrova aprendo Jack: l'iscrizione si rifa' da sola,
  anche se la volta prima si era fermata a meta', e mai per un'altra persona. Questo in un browser vero, senza finestra,
  con un finto servizio di notifiche che si comporta come dice lo standard.
- La domanda «Vuoi le notifiche di Jack?» dell'app installata non copre la prima configurazione e non arriva mentre scrivi.
Uso: python tests/test_notifiche_chiave.py"""
import os
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
for _c in (RADICE, *RADICE.parents):  # il .env vero, anche da una copia di lavoro dentro la cartella del progetto
    if (_c / ".env").exists():
        for _riga in (_c / ".env").read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" in _riga and not _riga.lstrip().startswith("#"):
                os.environ[_riga.split("=", 1)[0].strip()] = ""
        break
os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="",
                  ANTHROPIC_API_KEY="", MISTRAL_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", BREVO_API_KEY="", RESEND_API_KEY="",
                  STRIPE_SECRET_KEY="", JACK_PERSONALE="", AMMINISTRATORI="", RENDER_EXTERNAL_URL="", SITE_URL="", FIREBASE_SERVICE_ACCOUNT="",
                  VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", SECRET_KEY="prova-prova-prova-prova-prova-prova")
import asyncio
import base64
import contextlib
import io
import json
import socket
import sys
import threading
import time

sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
import http_ece  # noqa: E402
import jwt  # noqa: E402
import requests  # noqa: E402
import uvicorn  # noqa: E402
from cryptography.hazmat.primitives.asymmetric import ec, rsa  # noqa: E402
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat  # noqa: E402
from starlette.testclient import TestClient  # noqa: E402

import pilota  # noqa: E402
from app import auth, config, controllo_avvio, gestione, main, preferenze, push, users  # noqa: E402
push._SENZA_ACCESSO_FINO_AL = time.time() + 86400   # il termine vero e' il 1/2/2027: da quel giorno la prova sarebbe caduta da sola

assert not config.SUPABASE_URL and not config.DATI_LOCALI, "mai i dati veri"
ko = fatti = 0


def ver(cond, cosa, extra=""):
    global ko, fatti
    fatti += 1
    if not cond:
        ko += 1
        print("FAIL", cosa, str(extra)[:900], flush=True)


def lettere(byte_: bytes) -> str:
    return base64.urlsafe_b64encode(byte_).rstrip(b"=").decode()


def pubblica(chiave) -> str:
    return lettere(chiave.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint))


def corta(chiave) -> str:
    return lettere(chiave.private_numbers().private_value.to_bytes(32, "big"))


def pem(chiave, forma=PrivateFormat.PKCS8) -> str:
    return chiave.private_bytes(Encoding.PEM, forma, NoEncryption()).decode()


UNA, ALTRA, TERZA, QUARTA = (ec.generate_private_key(ec.SECP256R1()) for _ in range(4))

# ------------------------------------------------------------------ la chiave, comunque sia stata incollata
una_riga = pem(UNA).replace("\n", "\\n")
for come, scritta in {
    "corta": corta(UNA), "corta, con uno spazio e un a capo": f" {corta(UNA)}\n", "il file .pem": pem(UNA), "su una riga, con \\n scritto": una_riga,
    "su una riga, con gli spazi": pem(UNA).replace("\n", " "), "tra virgolette": f'"{una_riga}"', "con gli a capo di Windows": pem(UNA).replace("\n", "\r\n"),
    "il .pem di openssl": pem(UNA, PrivateFormat.TraditionalOpenSSL), "senza la prima e l'ultima riga": "".join(pem(UNA).splitlines()[1:-1]),
}.items():
    config.VAPID_PRIVATE_KEY_PEM = scritta
    ver(push.disponibile() and push.chiave_pubblica() == pubblica(UNA), f"chiave {come}: si legge, e la pubblica e' la sua", push.chiave_pubblica())
for come, scritta in {
    "vuota": "", "di spazi": "  ", "a caso": "una chiave", "a meta'": pem(UNA)[:90], "quella pubblica": pubblica(UNA), "di zeri": "A" * 43,
    "di un altro tipo": pem(rsa.generate_private_key(public_exponent=65537, key_size=2048)), "di un'altra misura": pem(ec.generate_private_key(ec.SECP384R1())),
}.items():
    config.VAPID_PRIVATE_KEY_PEM = scritta
    ver(not push.disponibile() and push.chiave_pubblica() == "", f"chiave {come}: niente notifiche, e nessun errore")


def servizio_notifiche():
    return next(x for x in gestione.servizi() if x["nome"] == "Notifiche push")


config.SERVER_PUBBLICO, di_casa = True, config.SERVER_PUBBLICO
for scritta, atteso in ((" ", "Chiavi VAPID mancanti"), (pem(UNA)[:90], "VAPID_PRIVATE_KEY_PEM non e' una chiave leggibile"), (corta(UNA), "")):
    config.VAPID_PRIVATE_KEY_PEM = scritta
    detti = [x for x in controllo_avvio.avvisi() if "VAPID" in x]
    ver(len(detti) == bool(atteso) and all(atteso in x and pem(UNA)[30:80] not in x for x in detti), f"all'avvio, nei log: {atteso or 'niente'}", detti)
    ver(servizio_notifiche()["acceso"] is not bool(atteso) and servizio_notifiche()["chiavi"] == "VAPID_PRIVATE_KEY_PEM", "e lo stesso nella pagina Gestione", servizio_notifiche())
config.SERVER_PUBBLICO = di_casa

# ------------------------------------------------------------------ quello che parte davvero
for nome in ("nora", "ugo"):
    users.registra(nome, f"{nome}@example.com", "una-password-1", confermata=True)
partite, risposte = [], {}


class Risposta:
    reason, headers = "", {}

    def __init__(self, status_code=201, text=""):
        self.status_code, self.text = status_code, text


def finto_servizio(indirizzo, data=None, headers=None, timeout=None, **_):
    partite.append({"a": indirizzo, "corpo": data, "testate": {k.lower(): v for k, v in headers.items()}})
    esito = risposte.get(indirizzo, Risposta())
    if isinstance(esito, Exception):
        raise esito
    return esito


requests.post = finto_servizio
SEGRETO, TELEFONO = os.urandom(16), ec.generate_private_key(ec.SECP256R1())
IPHONE, CHROME = "https://web.push.apple.com/Qabc-123", "https://fcm.googleapis.com/fcm/send/abc:123"


def iscrivi_finto(utente, indirizzo):
    push.sottoscrivi(utente, indirizzo, pubblica(TELEFONO), lettere(SEGRETO))


def manda(*a, **k):
    """(quanti dispositivi l'hanno presa, quello che si legge nei log)"""
    fuori = io.StringIO()
    with contextlib.redirect_stdout(fuori):
        n = push.manda("nora", *a, **k)
    return n, fuori.getvalue()


iscrivi_finto("nora", IPHONE)
config.SITE_URL, sito = "https://jack.esempio.it", config.SITE_URL
ver(manda("Jack", "Chiama l'idraulico: è tardi 🔧", "/chat") == (1, ""), "una notifica parte", partite)
p = partite[-1]
ver(json.loads(http_ece.decrypt(p["corpo"], private_key=TELEFONO, auth_secret=SEGRETO, version="aes128gcm"))
    == {"titolo": "Jack", "corpo": "Chiama l'idraulico: è tardi 🔧", "url": "/chat"}, "il telefono la apre con la sua chiave, e il testo e' giusto")
ver(0 < int(p["testate"]["ttl"]) <= 30 * 86400 and p["testate"]["urgency"] == "high", "aspetta un telefono spento (con zero Apple la rifiuta) e suona subito", p["testate"])
schema, resto = p["testate"]["authorization"].split(" ", 1)
pezzi = dict(x.split("=", 1) for x in resto.split(","))
detto = jwt.decode(pezzi["t"], UNA.public_key(), algorithms=["ES256"], audience="https://web.push.apple.com")
ver(schema == "vapid" and pezzi["k"] == push.chiave_pubblica() == pubblica(UNA), "firmata con la chiave data ai browser", pezzi)
ver(detto["sub"] == "https://jack.esempio.it" and 0 < detto["exp"] - time.time() <= 86400, "chi manda e' un indirizzo vero, e la firma dura al massimo un giorno", detto)
manda("Jack", "due")
ver(partite[-1]["testate"]["authorization"] == p["testate"]["authorization"], "la firma e' la stessa per tutte (Apple non vuole che cambi ogni volta)")
manda("📞 Jack ti chiama", "sveglia", extra={"chiamata": True, "codice": "x"})
ver(int(partite[-1]["testate"]["ttl"]) == 60, "una chiamata o squilla adesso o niente", partite[-1]["testate"])
config.VAPID_PRIVATE_KEY_PEM = corta(ALTRA)
manda("Jack", "tre")
ver(f"k={pubblica(ALTRA)}" in partite[-1]["testate"]["authorization"], "cambiata la chiave, cambia la firma")
config.VAPID_PRIVATE_KEY_PEM = corta(UNA)
push._firme.clear()
for scritto, email, atteso in (("http://localhost:8000", "", "mailto:jack@localhost"), ("https://jack.esempio.it:8443", "", "https://jack.esempio.it"), ("https://jack.esempio.it", "posta@esempio.it", "mailto:posta@esempio.it")):
    config.SITE_URL, config.VAPID_CONTACT_EMAIL = scritto, email
    push._firme.clear()
    manda("Jack", "x")
    t = partite[-1]["testate"]["authorization"].split("t=")[1].split(",")[0]
    ver(jwt.decode(t, options={"verify_signature": False})["sub"] == atteso, f"chi manda: {atteso}", t)
config.SITE_URL, config.VAPID_CONTACT_EMAIL = sito, ""

# Quando non va: si legge nei log, senza indirizzi ne' nomi, una volta l'ora; e si toglie solo un indirizzo morto.
iscrivi_finto("nora", CHROME)
risposte[IPHONE] = Risposta(403, '{"reason":\n "BadJwtToken"}')
n, log = manda("Jack", "x")
ver(n == 1 and log == '[notifiche] web.push.apple.com: 403, {"reason": "BadJwtToken"}\n', "rifiutata da uno, arriva all'altro; il motivo e' nei log", (n, log))
ver(manda("Jack", "x") == (1, ""), "la stessa riga non si ripete a ogni giro")
push._dette = {k: v - 3601 for k, v in push._dette.items()}
ver("BadJwtToken" in manda("Jack", "x")[1], "un'ora dopo si'")
risposte[IPHONE] = requests.ConnectionError("https://web.push.apple.com/Qabc-123 non risponde")
n, log = manda("Jack", "x")
ver(n == 1 and log == "[notifiche] web.push.apple.com: ConnectionError\n", "senza rete: niente indirizzi nei log", (n, log))
ver(len(push.tutte("nora")) == 2, "e nessuna iscrizione si toglie: si riprova", push.tutte("nora"))
risposte[CHROME] = Risposta(410, "push subscription has unsubscribed or expired.\n")
ver(manda("Jack", "x") == (0, "") and [s["endpoint"] for s in push.tutte("nora")] == [IPHONE], "un indirizzo che non esiste piu' si toglie, senza dire niente")
push._ottieni_backend().salva("nora", "https://web.push.apple.com/rotta", "a" * 87, "b" * 22)
risposte.clear()
n, log = manda("Jack", "x")
ver(n == 1 and log.count("\n") == 1 and "web.push.apple.com" in log and "rotta" not in log, "un'iscrizione rovinata non ferma le altre", (n, log))
for s in push.tutte("nora"):
    push.annulla_sottoscrizione(s["endpoint"], "nora")


# ------------------------------------------------------------------ il server, quando un indirizzo ne sostituisce un altro
def indirizzo(n):
    return f"https://fcm.googleapis.com/fcm/send/{n}"


def righe(u):
    return sorted(s["endpoint"].rsplit("/", 1)[-1] for s in push.tutte(u))


def entra(u):
    c = TestClient(main.app, follow_redirects=False)
    c.cookies.set(auth.COOKIE_NAME, auth.create_session_token(u))
    return c


def accendi(c, n, **altro):
    return c.post("/api/push/sottoscrivi", json={"endpoint": indirizzo(n), "keys": {"p256dh": "a" * 87, "auth": "b" * 22}, **altro}).json().get("ok")


nora, ugo = entra("nora"), entra("ugo")
ver(nora.get("/api/whoami").json()["notifiche_chiave"] == nora.get("/api/push/stato").json()["chiave_pubblica"] == pubblica(UNA), "la pagina riceve la chiave di adesso")
accendi(nora, "prima")
ver(accendi(nora, "dopo", riprendi=True) is False and righe("nora") == ["prima"], "un indirizzo mai visto non basta a riaccenderle")
ver(accendi(nora, "dopo", riprendi=True, vecchia=indirizzo("prima")) and righe("nora") == ["dopo"], "al posto di quello che aveva, si'; e quello vecchio se ne va", righe("nora"))
accendi(ugo, "di-ugo")
ver(accendi(nora, "ladra", riprendi=True, vecchia=indirizzo("di-ugo")) is False and righe("ugo") == ["di-ugo"] and righe("nora") == ["dopo"], "con l'indirizzo di un altro no")
ver(accendi(nora, "dopo", riprendi=True, vecchia=indirizzo("di-ugo")) and righe("ugo") == ["di-ugo"], "e quello dell'altro non si tocca", righe("ugo"))
ver(accendi(nora, "dopo", riprendi=True, vecchia=indirizzo("dopo")) and righe("nora") == ["dopo"], "se e' lo stesso, resta")
ver(all(accendi(nora, "dopo", riprendi=True, vecchia=x) and righe("nora") == ["dopo"] for x in (None, 7, ["x"], {"a": 1})), "scritto male: come se non ci fosse")
push._ottieni_backend().salva("nora", indirizzo("di-allora"), "a" * 87, "b" * 22)  # di prima che le iscrizioni dicessero da quale accesso vengono
push.annulla_sottoscrizione(indirizzo("di-allora"), "nora", morta=True)
ver(accendi(entra("nora"), "nuovo", riprendi=True, vecchia=indirizzo("di-allora")), "un'iscrizione di allora, gia' tolta perche' morta, si riconosce lo stesso")
for u in ("nora", "ugo"):
    for s in push.tutte(u):
        push.annulla_sottoscrizione(s["endpoint"], u)

# ------------------------------------------------------------------ la pagina vera, in un browser vero
# Un servizio di notifiche finto (quello vero vuole internet) che fa come dice lo standard: una sola iscrizione, e con un'altra chiave
# nessuna nuova finche' c'e' la vecchia. Sta in localStorage, cosi' resta quando si chiude Jack. I 4 secondi di attesa diventano 0,2.
SERVIZIO = """(() => {
  const D = "prova-push", leggi = () => JSON.parse(localStorage.getItem(D) || "null");
  const lettere = (b) => btoa(String.fromCharCode(...b)).replaceAll("+", "-").replaceAll("/", "_").replace(/=+$/, "");
  const byte = (t) => Uint8Array.from(atob(t.replaceAll("-", "+").replaceAll("_", "/")), (c) => c.charCodeAt(0));
  const P = window.__p = { fatto: [], mandate: 0, aperte: 0, aspetta: 0, quattro: 0 }, guasto = () => sessionStorage.getItem("guasto");
  const sub = (s) => ({ endpoint: s.a, options: { userVisibleOnly: true, applicationServerKey: byte(s.k).buffer },
    toJSON: () => ({ endpoint: s.a, expirationTime: null, keys: { p256dh: "a".repeat(87), auth: "b".repeat(22) } }),
    unsubscribe: async () => { P.fatto.push("toglie"); localStorage.removeItem(D); return true; } });
  const gestore = {
    getSubscription: async () => { P.fatto.push("guarda"); const s = leggi(); return s && sub(s); },
    subscribe: async ({ userVisibleOnly, applicationServerKey }) => {
      const k = lettere(applicationServerKey), gia = leggi();
      if (!userVisibleOnly || applicationServerKey.length !== 65) throw new DOMException("chiave sbagliata", "InvalidAccessError");
      if (gia && gia.k !== k) throw new DOMException("c'e' gia' un'iscrizione con un'altra chiave", "InvalidStateError");
      if (guasto() === "tocco" && !P.toccata) throw new DOMException("serve un tocco", "NotAllowedError");
      if (!gia) { P.fatto.push("iscrive"); localStorage.setItem(D, JSON.stringify({ k, a: "https://fcm.googleapis.com/fcm/send/n" + Math.random().toString(36).slice(2) })); }
      return sub(leggi());
    } };
  Object.defineProperty(ServiceWorkerRegistration.prototype, "pushManager", { get: () => gestore, configurable: true });
  Object.defineProperty(Notification, "permission", { get: () => localStorage.getItem("prova-permesso") || "granted", configurable: true });
  Notification.requestPermission = async () => { if (Notification.permission === "default") localStorage.setItem("prova-permesso", "granted"); return Notification.permission; };
  Object.defineProperty(navigator, "standalone", { get: () => localStorage.getItem("prova-installata") === "1", configurable: true });
  const attendi = window.setTimeout;
  window.setTimeout = (f, ms, ...a) => {
    if (ms !== 4000) return attendi(f, ms, ...a);
    P.quattro++; P.aspetta++;
    return attendi(() => { P.aspetta--; f(...a); }, 200);
  };
  const chiama = window.fetch;
  window.fetch = async (u, o = {}) => {
    if (!String(u).endsWith("/api/push/sottoscrivi")) return chiama(u, o);
    P.mandate++; P.aperte++;
    try {
      if (guasto() === "rete" || (guasto() === "meta" && JSON.parse(o.body).vecchia)) throw new TypeError("Failed to fetch");
      return await chiama(u, o);
    } finally { P.aperte--; }
  };
  addEventListener("jack-account", () => { P.conto = true; });
})();"""

with socket.socket() as s_:
    s_.bind(("127.0.0.1", 0))
    porta = s_.getsockname()[1]
B = f"http://127.0.0.1:{porta}"
PROMEMORIA = "document.querySelector('#imp-contenuto input[aria-label=Promemoria]')"


async def col_browser():
    async with pilota.Browser() as b:
        s = await b.scheda()
        await s.manda("Page.addScriptToEvaluateOnNewDocument", source=SERVIZIO)
        conti = {u: {auth.COOKIE_NAME: auth.create_session_token(u)} for u in ("nora", "ugo")}

        async def apri(chi="nora", guasto=""):
            await s.valuta(f"sessionStorage.setItem('guasto', '{guasto}')")
            await s.apri(f"{B}/chat", conti[chi], quando="window.__p?.conto", attesa=0)

        async def nel_browser():
            return await s.valuta("JSON.parse(localStorage.getItem('prova-push') || 'null')")

        async def a_posto(chiave, chi="nora", sola=True):
            """Il browser e' iscritto con questa chiave, il server ha quell'indirizzo (sola: e nessun altro) e la pagina ha finito."""
            for _ in range(200):
                c = await nel_browser()
                sue, sua = righe(chi), c and c["a"].rsplit("/", 1)[-1]
                if c and c["k"] == pubblica(chiave) and (sue == [sua] if sola else sua in sue):
                    return await s.finche("!__p.aperte && !localStorage.getItem('jack_push_vecchia')", 8)
                await asyncio.sleep(0.05)
            return False

        async def ferma(quando="true"):
            """Com'e' quando la sua attesa e' passata, «quando» e' vero, e da mezzo secondo non si muove piu' niente."""
            await s.finche(f"__p.quattro && !__p.aspetta && ({quando})", 8)
            prima, uguali = None, 0
            while uguali < 5:
                adesso = await s.valuta("({ ...__p, resta: localStorage.getItem('jack_push_vecchia') })")
                uguali = uguali + 1 if adesso == prima and not adesso["aperte"] else 0
                prima = adesso
                await asyncio.sleep(0.1)
            return prima

        async def interruttore():
            await s.valuta("apriImpostazioni('notifiche')")
            await s.finche(PROMEMORIA)
            return await s.valuta(f"{PROMEMORIA}.checked")

        await s.apri(B + "/salute", attesa=0)
        await s.valuta("localStorage.setItem('jack-lingua-app', 'it')")  # qui sotto si cerca «Promemoria», e su GitHub il browser e' in inglese
        # --- si accendono dalle Impostazioni
        await apri()
        ver(await interruttore() is False, "all'inizio sono spente")
        await s.valuta(f"{PROMEMORIA}.click()")
        ver(await a_posto(UNA), "accese dalle Impostazioni", (await nel_browser(), righe("nora"), s.errori))
        await apri()
        p = await ferma()
        ver(p["fatto"] == ["guarda"] and p["mandate"] == 0 and p["quattro"], "aprendo Jack si guarda soltanto, dopo quattro secondi, senza chiamare il server", p)

        # --- il server cambia chiave: aprendo Jack si rifanno da sole
        prima = await nel_browser()
        config.VAPID_PRIVATE_KEY_PEM = corta(ALTRA)
        await apri()
        ver(await a_posto(ALTRA), "chiave nuova: l'iscrizione si rifa' da sola", (prima, await nel_browser(), righe("nora"), s.errori))
        p = await ferma()
        ver([x for x in p["fatto"] if x != "guarda"] == ["toglie", "iscrive"] and p["mandate"] == 2 and p["resta"] is None, "una volta sola, e senza lasciare niente in giro", p)
        ver(not await s.valuta("document.querySelector('dialog[open], .invito-notifiche, #avviso')") and not s.errori, "senza chiedere ne' dire niente", s.errori)
        ver(await interruttore() is True, "nelle Impostazioni risultano accese")
        await apri()
        p = await ferma()
        ver(p["mandate"] == 0 and "toglie" not in p["fatto"], "la volta dopo e' tutto a posto: non si rifa'", p)

        # --- due schede di Jack riaperte insieme dal browser: il lavoro lo fa una sola
        config.VAPID_PRIVATE_KEY_PEM = corta(QUARTA)
        altra = await b.scheda()
        await altra.manda("Page.addScriptToEvaluateOnNewDocument", source=SERVIZIO)
        await asyncio.gather(*(x.apri(f"{B}/chat", conti["nora"], quando="window.__p?.conto", attesa=0) for x in (s, altra)))
        ver(await a_posto(QUARTA), "due schede insieme: l'iscrizione resta una, quella giusta", (await nel_browser(), righe("nora")))
        await asyncio.gather(*(x.finche("__p.fatto.filter((f) => f === 'guarda').length > 1 && !__p.aperte", 8) for x in (s, altra)))  # tutt'e due
        await asyncio.sleep(0.4)
        ver([*(await s.valuta("__p.fatto")), *(await altra.valuta("__p.fatto"))].count("iscrive") == 1 and righe("nora") == [(await nel_browser())["a"].rsplit("/", 1)[-1]],
            "e si rifa' una volta sola", (await s.valuta("__p"), await altra.valuta("__p")))
        await altra.manda("Page.navigate", url="about:blank")

        # --- si ferma a meta': Jack chiuso dopo aver rifatto l'iscrizione ma prima di dirlo al server
        config.VAPID_PRIVATE_KEY_PEM = corta(TERZA)
        prima = righe("nora")
        await apri(guasto="meta")
        p = await ferma("__p.mandate === 2 && !__p.aperte")
        ver((await nel_browser())["k"] == pubblica(TERZA) and righe("nora") == prima and p["resta"], "a meta': il browser ha la chiave nuova, il server non lo sa", (p, righe("nora")))
        await apri()
        ver(await a_posto(TERZA) and (await ferma())["resta"] is None, "riaprendo si finisce", (await nel_browser(), righe("nora")))

        # --- un browser che per iscriversi vuole un tocco
        config.VAPID_PRIVATE_KEY_PEM = corta(QUARTA)
        await apri(guasto="tocco")
        await ferma("__p.fatto.includes('toglie')")
        ver(await nel_browser() is None, "senza il tocco non ci riesce")
        await s.valuta("__p.toccata = true; document.body.click()")
        ver(await a_posto(QUARTA), "al primo tocco si'", (await nel_browser(), righe("nora")))

        # --- senza rete: resta tutto com'era, le Impostazioni le danno spente, e riaccendendole a mano funziona
        config.VAPID_PRIVATE_KEY_PEM = corta(UNA)
        await apri(guasto="rete")
        await ferma("__p.mandate === 1 && !__p.aperte")
        ver((await nel_browser())["k"] == pubblica(QUARTA), "senza rete non si toglie niente", await nel_browser())
        ver(await interruttore() is False, "con la chiave vecchia non possono arrivare: risultano spente")
        await s.valuta(f"sessionStorage.setItem('guasto', ''); {PROMEMORIA}.click()")
        ver(await a_posto(UNA, sola=False), "riaccese a mano: il browser accetta la chiave nuova", (await nel_browser(), righe("nora"), await s.valuta("document.body.innerText.slice(-300)")))

        # --- spente apposta: non tornano, nemmeno se prima ci si era fermati a meta'
        await s.valuta("localStorage.setItem('jack_push_vecchia', 'https://fcm.googleapis.com/fcm/send/x')")
        await s.valuta(f"{PROMEMORIA}.click()")
        for _ in range(100):
            if await nel_browser() is None:
                break
            await asyncio.sleep(0.05)
        await asyncio.sleep(0.3)
        await apri()
        p = await ferma()
        ver(await nel_browser() is None and "iscrive" not in p["fatto"] and p["mandate"] == 0, "spente apposta: restano spente", p)

        # --- nello stesso browser entra un'altra persona, e intanto la chiave e' cambiata
        for riga in push.tutte("nora"):
            push.annulla_sottoscrizione(riga["endpoint"], "nora")
        await interruttore()
        await s.valuta(f"{PROMEMORIA}.click()")
        ver(await a_posto(UNA), "nora le riaccende", (await nel_browser(), righe("nora")))
        di_nora = await nel_browser()
        entrata = TestClient(main.app, follow_redirects=False)
        entrata.cookies.set(auth.COOKIE_NAME, conti["nora"][auth.COOKIE_NAME])
        entrata.get("/logout")
        config.VAPID_PRIVATE_KEY_PEM = corta(ALTRA)
        await apri("ugo")
        p = await ferma()
        ver(await nel_browser() == di_nora and righe("ugo") == [] and "toglie" not in p["fatto"], "a chi entra dopo non si accendono, e quelle di nora non si toccano", (p, righe("ugo")))
        await asyncio.sleep(0.05)
        conti["nora"] = {auth.COOKIE_NAME: auth.create_session_token("nora")}
        await apri("nora")
        ver(await a_posto(ALTRA), "lei rientra e le ritrova, con la chiave nuova", (await nel_browser(), righe("nora")))
        config.VAPID_PRIVATE_KEY_PEM = corta(TERZA)
        await apri("nora", guasto="meta")
        await ferma("__p.mandate === 2 && !__p.aperte")
        await apri("ugo")
        ver((await ferma("__p.mandate && !__p.aperte"))["resta"] and righe("ugo") == [], "si ferma a meta' e poi entra un altro: a lui non si accendono", righe("ugo"))
        await apri("nora")
        ver(await a_posto(TERZA) and (await ferma())["resta"] is None, "e lei le ritrova anche cosi'", (await nel_browser(), righe("nora")))

        # --- senza il permesso non si guarda nemmeno
        await s.valuta("localStorage.setItem('prova-permesso', 'default')")
        await apri()
        p = await ferma()
        ver(p["fatto"] == [] and p["mandate"] == 0, "senza permesso non succede niente", p)

        # --- un telefono nuovo, un account nuovo: la domanda copriva «Salta» e «Avanti» della prima configurazione
        lia = users.registra_con_nome_libero("lia.prova@example.com", "prova-prova-1", True)
        preferenze.aggiorna_interni(lia, lambda d: d.update(_da_configurare=True))
        conti[lia] = {auth.COOKIE_NAME: auth.create_session_token(lia)}
        await s.manda("Emulation.setDeviceMetricsOverride", width=390, height=844, deviceScaleFactor=1, mobile=True)
        await s.valuta("localStorage.removeItem('prova-push'); localStorage.setItem('prova-installata', '1')")
        domanda, scrivi = "document.querySelector('.invito-notifiche')", "document.getElementById('input-messaggio').value = "
        await apri(lia)
        ver(await s.finche("document.querySelector('#conf .conf-avanti')"), "al primo accesso si apre la configurazione")
        await ferma()
        await asyncio.sleep(2)  # riguarda ogni secondo e mezzo
        libero = '''[...document.querySelectorAll("#conf .conf-piede button")].filter((b) => ["Salta", "Avanti"].includes(b.textContent)).map((b) => {
          const r = b.getBoundingClientRect(); return b.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)); })'''
        ver(await s.valuta(libero) == [True, True] and not await s.valuta(f"!!{domanda}"), "intanto la domanda aspetta, e i pulsanti si toccano", await s.valuta(libero))
        await s.valuta(scrivi + "'sto scrivendo'")
        await s.valuta('''(async () => { for (let i = 0; i < 40 && document.getElementById("conf"); i++) {
          [...document.querySelectorAll("#conf .conf-piede button")].find((b) => !b.hidden && ["Salta", "Inizia"].includes(b.textContent))?.click();
          await new Promise((ok) => setTimeout(ok, 100)); } })()''')
        await asyncio.sleep(2)
        ver(not await s.valuta(f"!!document.getElementById('conf') || !!{domanda}"), "e non arriva mentre scrivi")
        await s.valuta(scrivi + "''")
        ver(await s.finche(domanda, 8), "poi arriva")
        await s.valuta(f"[...{domanda}.querySelectorAll('button')].find((b) => b.textContent === 'Attiva').click()")
        ver(await a_posto(TERZA, lia), "e «Attiva» le accende", (await nel_browser(), righe(lia)))
        await apri(lia)
        await ferma()
        await asyncio.sleep(2)
        ver(not await s.valuta(f"!!{domanda}"), "la volta dopo non lo richiede")
        ver(not s.errori, "nessun errore nella pagina", s.errori)


config.VAPID_PRIVATE_KEY_PEM = corta(UNA)
if pilota.si_puo():
    servitore = uvicorn.Server(uvicorn.Config(main.app, host="127.0.0.1", port=porta, log_level="error", lifespan="off"))
    threading.Thread(target=servitore.run, daemon=True).start()
    while not servitore.started:
        time.sleep(0.05)
    asyncio.run(col_browser())
else:
    print("(qui un browser non parte: la parte col browser vero e' saltata)")

print(f"{'TUTTO OK' if not ko else 'QUALCOSA NON VA'}: {fatti - ko} su {fatti}")
sys.stdout.flush()
os._exit(1 if ko else 0)
