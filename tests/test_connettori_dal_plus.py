"""Le app collegate sono da Plus in su e nel Team (31/12/2026). Con Gratis non si collegano e Jack non le usa; quelle di prima restano salvate:
si vedono, si scollegano, e tornano con Plus. Niente servizi veri."""
import os, pathlib, re, sys, warnings
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
if (RADICE / ".env").exists():
    for riga in (RADICE / ".env").read_text(encoding="utf-8").splitlines():
        if m := re.match(r"\s*([A-Z0-9_]+)\s*=", riga):
            os.environ[m[1]] = ""
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", JACK_PERSONALE="", AMMINISTRATORI="", PIANI_ASSEGNATI="", OPENROUTER_API_KEY="", RENDER_EXTERNAL_URL="", SITE_URL="")
os.environ["SECRET_KEY"] = "prova"
warnings.filterwarnings("ignore")
from fastapi.testclient import TestClient
from app import ai_router, assistenza, config, connettori, connettori_strumenti, guida_pulsanti, main, piani, seguito, users
assert not config.SUPABASE_URL
ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else str(extra)[:300])
    ok &= bool(c)


def piano(nome, quale):
    os.environ["PIANI_ASSEGNATI"] = f"{nome}:{quale}"
    connettori._compresi.clear()


users.registra("nina", "nina@prova.it", "password-123", confermata=True)
web = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
web.post("/login", data={"username": "nina", "password": "password-123"})
VOCE = {"id": "todoist-1", "servizio": "todoist", "nome": "Todoist", "account": "nina", "strumenti": ["cerca"]}
connettori._salvati = lambda u: [dict(VOCE)] if u == "nina" else []
inizi = []


async def inizia(*a):
    inizi.append(a)
    return "https://esempio.it/consenti"
connettori.inizia = inizia
apri = lambda: web.post("/api/connettori/inizia", json={"servizio": "todoist"})

piano("nina", "gratis")
ver(piani.piano_di("nina") == "gratis", "si parte da Gratis")
r = apri()
ver(r.status_code == 403 and "Plus" in r.json()["error"] and not inizi, "Gratis: un'app non si collega", r.text)
ver(connettori.collegati("nina") == [] and not connettori_strumenti.strumenti_per("nina") and connettori.per_jack("nina") == "" and ai_router._app_collegate("nina") == [],
    "Gratis: Jack non usa quelle di prima")
d = web.get("/api/connettori").json()
ver(d["compresi"] is False and len(d["collegati"]) == 1 and d["catalogo"], "Gratis: l'elenco c'e', e quelle di prima si vedono per scollegarle", d.get("collegati"))
p = next(x for x in guida_pulsanti.POSTI if x.nome == "connettori")
if p:
    ver("Plus" in guida_pulsanti.per_lui(p, "nina", "", False, False, False).dice, "Gratis: «come collego un'app?» dice da che piano")

for quale in ("plus", "pro", "max"):
    piano("nina", quale)
    ver(len(connettori.collegati("nina")) == 1 and apri().status_code == 200 and web.get("/api/connettori").json()["compresi"] is True, f"{quale}: ritrova le sue e ne collega")
if p:
    ver("scegli l'app" in guida_pulsanti.per_lui(p, "nina", "", False, False, False).dice, "Plus: la strada di sempre")
piano("nina", "gratis")
vero = piani.piano_di
piani.piano_di = lambda u: "plus"   # come nel Team
connettori._compresi.clear()
ver(connettori.compresi("nina"), "nel Team ci sono per tutti")
piani.piano_di = vero
ver(not connettori.compresi("") and connettori.collegati("") == [], "senza nome utente niente")

FRASE = "pubblicalo tu su instagram"
ver("Metricool" in seguito.sui_social(FRASE) and "Metricool" not in seguito.sui_social(FRASE, (), False) and "Plus" in seguito.sui_social(FRASE, (), False), "«pubblicalo tu»: a chi ha Gratis dice la verita' e scrive il post")
ver("Plus" in assistenza.CONOSCENZA.split("- Connettori")[1][:60], "l'assistenza lo sa")
ver(piani.VIDEO["gratis"]["a_settimana"] == 0, "Gratis: niente video")
piani.video_attivi = lambda: True
try:
    piani.prenota_video("nina"); ver(False, "Gratis: un video non parte")
except piani.Limite as e:
    ver("Plus" in str(e), "Gratis: un video non parte nemmeno quando i video saranno accesi")
print("TUTTO BENE" if ok else "FAIL: qualcosa non va")
sys.exit(not ok)
