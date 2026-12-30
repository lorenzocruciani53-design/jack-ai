"""Le notifiche di Jack sul Mac: si accendono per un computer collegato, il server le manda a quel filo, il programma le mostra e,
toccandole, si va alla pagina giusta. Il Mac qui e' finto (UserNotifications). Uso: python tests/test_notifiche_mac.py"""
import asyncio
import json
import os
import sys
import threading
import time
import types
from pathlib import Path

os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="",
                  GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", BREVO_API_KEY="", RESEND_API_KEY="",
                  STRIPE_SECRET_KEY="", JACK_PERSONALE="", AMMINISTRATORI="", RENDER_EXTERNAL_URL="", FIREBASE_SERVICE_ACCOUNT="",
                  VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="")
os.environ["SECRET_KEY"] = "prova-prova-prova-prova-prova-prova-prova"
RADICE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RADICE), str(RADICE / "desktop")]

from starlette.testclient import TestClient  # noqa: E402

from app import auth, collegamento_pc as cp, main, pc_strumenti, preferenze, push, users  # noqa: E402

ko = fatti = 0


def ver(cond, cosa, extra=""):
    global ko, fatti
    fatti += 1
    if not cond:
        ko += 1
        print("FAIL", cosa, extra)


# ------------------------------------------------------------------ il server: si accendono solo per un Mac collegato
MAC, ALTRO = "a" * 32, "b" * 32
for nome in ("anna", "bruno"):
    users.registra(nome, f"{nome}@example.com", "una-password-1", confermata=True)
c = TestClient(main.app, follow_redirects=False)


def entra(chi):
    c.cookies.clear()
    c.cookies.set(auth.COOKIE_NAME, auth.create_session_token(chi))


def pc(fai, pc_id=MAC):
    r = c.post("/api/push/pc", json={"pc_id": pc_id, "fai": fai})
    return r.status_code, r.json()


ver(pc("accendi")[0] == 401, "senza accesso niente")
entra("anna")
ver(pc("accendi")[0] == 400, "un computer mai collegato non si iscrive", pc("accendi"))
cp.accogli("anna", MAC, "macOS")
ver(pc("stato") == (200, {"ok": True, "accese": False}), "all'inizio sono spente", pc("stato"))
ver(pc("accendi") == (200, {"ok": True, "accese": True}), "si accendono", pc("stato"))
ver(pc("boh")[0] == 400 and pc("accendi", ALTRO)[0] == 400, "solo richieste conosciute e computer propri")
ver(len(push.sottoscrizioni_di("anna")) == 1 and push.arriva(push.sottoscrizioni_di("anna")[0]["endpoint"]), "una sola iscrizione, che arriva")
entra("bruno")
cp.accogli("bruno", MAC, "macOS")  # lo stesso Mac con due account: nessuno toglie le notifiche all'altro
ver(pc("riprendi") == (200, {"ok": True, "accese": False}), "a chi entra dopo non si accendono da sole", pc("stato"))
pc("accendi")
ver(len(push.sottoscrizioni_di("anna")) == 1 and len(push.sottoscrizioni_di("bruno")) == 1, "ognuno la sua")
pc("spegni")
ver(pc("stato")[1]["accese"] is False and len(push.sottoscrizioni_di("anna")) == 1, "si spengono solo le proprie")

# ------------------------------------------------------------------ dal server al filo del Mac
giro = asyncio.new_event_loop()
threading.Thread(target=giro.run_forever, daemon=True).start()
mandati = []


class Filo:
    risponde = True

    async def send_text(self, testo):
        dati = json.loads(testo)
        mandati.append(dati)
        if self.risponde is not None:
            cp.ricevuto(agente, {"id": dati["id"], "esito": {"ok": self.risponde}})


async def collega(versione):
    return cp.registra("anna", MAC, "Mac", "macOS", Filo(), versione=versione)


ver(push.manda("anna", "Jack", "ciao") == 0, "Mac spento: non e' arrivata, il promemoria resta in attesa")
agente = asyncio.run_coroutine_threadsafe(collega("26"), giro).result(5)
ver(push.manda("anna", "Jack", "ciao") == 0 and not mandati, "un programma di prima non sa farlo: non gli si manda")
agente = asyncio.run_coroutine_threadsafe(collega(pc_strumenti.VERSIONE), giro).result(5)
ver(push.manda("anna", "Jack", "Chiama Luca", url="/chat?c=1", extra={"tag": "t1"}) == 1, "arriva")
ver(mandati and {k: mandati[-1][k] for k in ("tipo", "titolo", "corpo", "url", "segno")} ==
    {"tipo": "avviso", "titolo": "Jack", "corpo": "Chiama Luca", "url": "/chat?c=1", "segno": "t1"}, "com'e' fatta", mandati[-1:])
agente.pausa = True
ver(push.manda("anna", "Jack", "ciao") == 1, "«Scollega per ora» non spegne gli avvisi")
push.manda("anna", "Jack ti chiama", "La riunione", extra={"chiamata": True, "codice": "c-1&x"})
ver(mandati[-1]["url"] == "/chat?chiamata=c-1%26x&risposto=1" and mandati[-1]["segno"] == "jack-chiamata", "la chiamata", mandati[-1])
push.manda("anna", "Jack", "ciao", url="https://altro.example")
ver(mandati[-1]["url"] == "/chat", "mai un altro sito")
Filo.risponde = False
ver(push.manda("anna", "Jack", "ciao") == 0, "il Mac dice di no (permesso tolto): non e' arrivata")
Filo.risponde, cp.ATTESA_AVVISO = None, 0.3
ver(push.manda("anna", "Jack", "ciao") == 0 and not agente.attese, "nessuna risposta: si smette di aspettare e non resta niente")
Filo.risponde, cp.ATTESA_AVVISO = True, 15


async def dal_giro():
    prima = time.monotonic()
    return cp.avvisa("anna", MAC, {"titolo": "x"}), time.monotonic() - prima


esito, tempo = asyncio.run_coroutine_threadsafe(dal_giro(), giro).result(5)
ver(esito == "ok" and tempo < 0.2, "chiamata dal giro principale non lo ferma", tempo)

entra("anna")
pc("accendi")  # adesso sono di questo accesso
c.get("/logout")
ver(push.manda("anna", "Jack", "ciao") == 0 and not push.tutte("anna"), "uscendo da Jack si spengono")
entra("anna")
ver(pc("stato")[1]["accese"] is False and pc("riprendi")[1]["accese"] is True, "chi rientra le ritrova")
cp._AGENTI["anna"] = {ALTRO: agente}  # un altro suo computer e' acceso
preferenze.aggiorna_interni("anna", lambda d: d.pop("_pc_code", None))
push.sottoscrivi("anna", push.indirizzo_pc("anna", MAC), "pc", "-")
push.manda("anna", "Jack", "ciao")
ver(not push.tutte("anna"), "un Mac tolto dall'elenco perde anche l'iscrizione", push.tutte("anna"))

# ------------------------------------------------------------------ il programma: permesso, notifica e tocco
un = types.ModuleType("UserNotifications")
un.UNAuthorizationOptionAlert, un.UNAuthorizationOptionSound = 4, 2
un.UNNotificationPresentationOptionBanner, un.UNNotificationPresentationOptionList, un.UNNotificationPresentationOptionSound = 16, 8, 2
un.UNNotificationDefaultActionIdentifier = "apri"
un.UNNotificationSound = types.SimpleNamespace(defaultSound=lambda: "suono")
permesso, mostrate, ascolta = {"ora": 0, "poi": 2}, [], {}


class Contenuto:
    @classmethod
    def alloc(cls):
        return cls()

    def init(self):
        self.d = {}
        return self

    def __getattr__(self, nome):
        return lambda v: self.d.__setitem__(nome, v)


class Centro:
    def getNotificationSettingsWithCompletionHandler_(self, f):
        threading.Thread(target=f, args=(types.SimpleNamespace(authorizationStatus=lambda: permesso["ora"]),)).start()

    def requestAuthorizationWithOptions_completionHandler_(self, _cosa, f):
        permesso["ora"] = permesso["poi"]
        f(permesso["ora"] == 2, None)

    def addNotificationRequest_withCompletionHandler_(self, r, f):
        mostrate.append(r)
        f(None)

    def setDelegate_(self, d):
        ascolta["d"] = d


centro = Centro()
un.UNMutableNotificationContent = Contenuto
un.UNUserNotificationCenter = types.SimpleNamespace(currentNotificationCenter=lambda: centro)
un.UNNotificationRequest = types.SimpleNamespace(requestWithIdentifier_content_trigger_=lambda s, x, t: (s, x.d))


class NSObject:
    @classmethod
    def alloc(cls):
        return cls()

    def init(self):
        return self


sys.modules.update(UserNotifications=un, Foundation=types.SimpleNamespace(NSObject=NSObject))
import avvisi_mac  # noqa: E402
import jack_windows as jw  # noqa: E402

ver(jw.Ponte().avvisi({"fai": "stato"}) == {"ok": False, "stato": "no"}, "fuori dal Mac non ci sono")
jw.MAC = True
ver(jw.Ponte().avvisi({"fai": "stato"})["stato"] == "chiedi", "mai chiesto")
ver(not avvisi_mac.mostra("Jack", "ciao") and not mostrate, "senza permesso non si manda niente")
ver(jw.Ponte().avvisi({"fai": "chiedi"})["stato"] == "si", "chiesto e dato")
ver(jw.mostra_avviso({"titolo": "Jack", "corpo": "ciao", "url": "//altro.example", "segno": "s"}) is True, "mostrata")
ver(mostrate[-1][0] == "s" and mostrate[-1][1]["setUserInfo_"] == {"url": "/chat"} and mostrate[-1][1]["setBody_"] == "ciao", "com'e' fatta", mostrate[-1])
permesso["ora"] = 1
ver(avvisi_mac.stato() == "bloccate" and avvisi_mac.chiedi() == "bloccate" and not avvisi_mac.mostra("a", "b"), "negate")

aperte = []
finestra = types.SimpleNamespace(restore=lambda: None, load_url=aperte.append, evaluate_js=lambda s: None,
                                 events=types.SimpleNamespace(loaded=threading.Event()))
finestra.events.loaded.set()
jw._FINESTRA["f"] = finestra
ver(avvisi_mac.ascolta(jw.notifica_toccata) and ascolta["d"] is not None, "ascolta i tocchi")


def tocca(url, azione="apri"):
    richiesta = types.SimpleNamespace(content=lambda: types.SimpleNamespace(userInfo=lambda: {"url": url}))
    risposta = types.SimpleNamespace(actionIdentifier=lambda: azione, notification=lambda: types.SimpleNamespace(request=lambda: richiesta))
    detto = []
    ascolta["d"].userNotificationCenter_didReceiveNotificationResponse_withCompletionHandler_(None, risposta, lambda: detto.append(1))
    time.sleep(0.2)
    return bool(detto)


bussata = types.SimpleNamespace(risposto=threading.Event(), manca_rete=False)
bussata.risposto.set()
ver(tocca("/chat?c=7") and not aperte, "Jack si sta aprendo: si aspetta il logo")
jw.apri_jack(finestra, bussata)
ver(aperte == [jw.INDIRIZZO + "/chat?c=7"], "e si va dritti alla chat della notifica", aperte)
tocca("/chat?c=8")
ver(aperte[-1].endswith("/chat?c=8"), "a Jack gia' aperto ci va subito", aperte)
tocca("/chat?c=9", "chiusa")
ver(not aperte[-1].endswith("c=9"), "chiuderla non apre niente")
for brutto in ("https://altro.example", "//altro.example", "/\\altro.example", "", None, "/chat c"):
    ver(jw.pagina_di_jack(brutto) == "/chat", "mai fuori da Jack", brutto)
visto = []
ascolta["d"].userNotificationCenter_willPresentNotification_withCompletionHandler_(None, None, visto.append)
ver(visto == [26], "si vede anche con Jack davanti", visto)

# ------------------------------------------------------------------ la pagina e la costruzione
js = (RADICE / "static" / "avvisi.js").read_text(encoding="utf-8")
ver('typeof window.pywebview?.api?.avvisi === "function"' in js and '"/api/push/pc"' in js, "la pagina usa il programma")
costruzione = (RADICE / ".github" / "workflows" / "build-mac.yml").read_text(encoding="utf-8")
ver("--hidden-import UserNotifications" in costruzione, "la libreria e' dentro Jack.app")
ver(int(pc_strumenti.VERSIONE) >= cp.VERSIONE_AVVISI, "il programma dichiara di saperlo fare")

print(f"{fatti - ko} su {fatti}")
print("TUTTO OK" if not ko else "QUALCOSA NON VA")
sys.exit(1 if ko else 0)
