"""Gratis dal 21/12/2026: fino a 300 messaggi al giorno e 1.000 a settimana, senza piu' il blocco di 30 ogni 6 ore.
I primi 100 del giorno col modello principale; dal 101° prima le riserve (OpenRouter solo se non risponde nessuna),
con un avviso una volta al giorno. Chi paga non cambia. Servizi AI tutti finti: niente rete, niente quote vere."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", PIANI_ASSEGNATI="piero:plus", ANTHROPIC_API_KEY="", POLLINATIONS_API_KEY="", JACK_SENZA_CORNICE="1")
for nome in ("TETTO_GIORNO_GRATIS", "SOGLIA_RISERVE_GRATIS"):
    os.environ.pop(nome, None)  # i numeri veri, quelli che vedono gli utenti
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import asyncio
from datetime import datetime

from fastapi.testclient import TestClient

from app import ai_router, config, crediti, main, piani, preferenze, provider_ai, quote_ai, users

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

for nome in ("anna", "bea", "piero", "carlo"):
    users.registra(nome, f"{nome}@prova.it", "segreta123", confermata=True)
for nome in ("anna", "bea", "carlo"):  # la prova di Plus gia' finita: sono su Gratis
    preferenze.aggiorna_interni(nome, lambda d: d.__setitem__("_prova", {"piano": "plus", "fino": "2000-01-01T00:00:00+00:00"}))
ADESSO = [datetime(2030, 3, 13, 9, 0, tzinfo=piani._fuso()).timestamp()]  # mercoledi' mattina
crediti._ora = lambda: ADESSO[0]


def manda(nome, n):
    """Prenota n messaggi; ritorna (quanti passati, l'errore, i «dopo» di ognuno)."""
    fatti, errore, dopo = 0, None, []
    for _ in range(n):
        try:
            dopo.append(crediti.prenota_messaggio(nome)); fatti += 1
        except crediti.Esauriti as exc:
            errore = str(exc); break
    return fatti, errore, dopo


# 1. I numeri ------------------------------------------------------------------------------------------------------
g = crediti.CREDITI["gratis"]
chk("Gratis: 300 al giorno, 1.000 a settimana", g["giorno"] == 300 and g["settimana"] == 1000, g)
chk("…la batteria non ferma prima del giorno (niente piu' 30 ogni 6 ore)", g["batteria"] >= g["giorno"], g)
chk("…e il Plus ha ancora piu' uso a settimana", crediti.CREDITI["plus"]["settimana"] > g["settimana"])
chk("soglia del modello principale: 100", crediti.SOGLIA_RISERVE_GRATIS == 100)

# 2. La soglia -----------------------------------------------------------------------------------------------------
chk("anna e' su Gratis", piani.piano_di("anna") == "gratis")
fatti, errore, dopo = manda("anna", 100)
chk("100 messaggi di fila, tutti col modello principale", fatti == 100 and not any(d["solo_riserve"] for d in dopo),
    (fatti, errore))
fatti, errore, dopo = manda("anna", 1)
chk("il 101° passa, ma con le riserve", fatti == 1 and dopo[0]["solo_riserve"], (fatti, errore, dopo))
fatti, errore, dopo = manda("anna", 300)
chk("si continua fino a 300 al giorno, sempre con le riserve", fatti == 199 and all(d["solo_riserve"] for d in dopo), fatti)
chk("il 301° no: dice che ripartono a mezzanotte e propone Plus",
    errore and "300 messaggi di oggi" in errore and "mezzanotte" in errore and "Plus" in errore, errore)
ADESSO[0] = datetime(2030, 3, 14, 0, 1, tzinfo=piani._fuso()).timestamp()  # mezzanotte passata
fatti, _, dopo = manda("anna", 1)
chk("giorno nuovo: di nuovo il modello principale", fatti == 1 and not dopo[0]["solo_riserve"], dopo)
s = crediti.stato("anna")
chk("la settimana conta tutti i 301", s["settimana_rimasti"] == 1000 - 301, s)
preferenze.aggiorna_interni("anna", lambda d: d["_crediti"].__setitem__("settimana_usati", 998))
fatti, errore, _ = manda("anna", 5)
chk("la settimana finisce a 1.000 e lo dice", fatti == 2 and "settimana" in errore and "lunedì" in errore, (fatti, errore))

fatti, _, dopo = manda("piero", 150)
chk("chi paga (Plus) non passa mai alle riserve", fatti == 150 and not any(d["solo_riserve"] for d in dopo), fatti)
chk("…e non ha il tetto del giorno", "giorno_rimasti" not in crediti.stato("piero"))

# 3. L'avviso, una volta al giorno --------------------------------------------------------------------------------
ADESSO[0] = datetime(2030, 3, 13, 9, 0, tzinfo=piani._fuso()).timestamp()
manda("bea", 100)
chk("fino a 100 nessun avviso", not [a for a in crediti.avvisi("bea") if a["testo"] == crediti.AVVISO_RISERVE])
manda("bea", 1)
avvisi = crediti.avvisi("bea")
chk("al 101° l'avviso c'e'", any(a["testo"] == crediti.AVVISO_RISERVE for a in avvisi), avvisi)
chk("…dice che si continua, piu' semplice, e propone Plus",
    all(p in crediti.AVVISO_RISERVE for p in ("puoi continuare", "più semplici", "Plus")), crediti.AVVISO_RISERVE)
manda("bea", 1)
chk("al 102° non si ripete", not [a for a in crediti.avvisi("bea") if a["testo"] == crediti.AVVISO_RISERVE])
ADESSO[0] = datetime(2030, 3, 14, 9, 0, tzinfo=piani._fuso()).timestamp()
manda("bea", 101)
chk("il giorno dopo, oltre i 100, torna una volta", any(a["testo"] == crediti.AVVISO_RISERVE for a in crediti.avvisi("bea")))
chk("Impostazioni › Piano conosce la soglia", crediti.stato("bea").get("soglia_riserve") == 100)

# 4. Le chiamate: dal 101° prima le riserve -----------------------------------------------------------------------
config.OPENROUTER_API_KEY = "finta"
chiamati: list = []


async def openrouter_risponde(messages, model, tools):
    chiamati.append("openrouter")
    return {"choices": [{"message": {"role": "assistant", "content": "Da OpenRouter."}}]}


def servizio(nome):
    return provider_ai.Provider(id=nome, nome=nome, base_url="http://finto.invalid", chiave=lambda: "x")


async def modelli_finti(provider):
    return {"groq": ["qwen/qwen3.8-27b", "openai/gpt-oss-120b"], "cloudflare": ["@cf/qwen/qwen3.8-27b"]}[provider.id]


ferme: set = set()


async def riserva(provider, messages, model, tools, timeout=120, extra=None):
    chiamati.append(provider.id)
    if provider.id in ferme:
        import httpx
        raise httpx.HTTPStatusError("pieno", request=httpx.Request("POST", "http://x"),
                                    response=httpx.Response(429, text="rate limit", request=httpx.Request("POST", "http://x")))
    return {"choices": [{"message": {"role": "assistant", "content": "Dalle riserve."}}]}


ai_router._chiama_modello = openrouter_risponde
ai_router._servizi_di_riserva = lambda: [servizio("groq"), servizio("cloudflare")]
provider_ai.modelli_disponibili, provider_ai.chiama = modelli_finti, riserva
ai_router._RISERVE_A_PEZZI = ()


async def nessun_parere(stato, contenuto):
    return contenuto
ai_router._secondo_parere = nessun_parere


def da_capo():
    chiamati.clear(); ferme.clear()
    ai_router._RIPOSA.clear(); quote_ai.azzera(); ai_router._openrouter_fermo_fino = 0


async def chiedi(riserve: bool):
    if riserve:
        ai_router.solo_riserve()
    return await ai_router._chiama_libero([{"role": "system", "content": "Sei Jack."}, {"role": "user", "content": "ciao"}],
                                          ai_router.MODELLO_GENERICO, None)

da_capo()
asyncio.run(chiedi(False))
chk("sotto la soglia: risponde OpenRouter, come prima", chiamati == ["openrouter"], chiamati)
da_capo()
r = asyncio.run(chiedi(True))
chk("oltre la soglia: risponde una riserva, OpenRouter non si tocca",
    chiamati and chiamati[0] == "groq" and "openrouter" not in chiamati, chiamati)
da_capo()
ferme.update({"groq", "cloudflare"})
r = asyncio.run(chiedi(True))
chk("riserve tutte piene: risponde lo stesso OpenRouter (mai senza risposta)",
    chiamati[-1] == "openrouter" and "OpenRouter" in r["choices"][0]["message"]["content"], chiamati)
da_capo()
asyncio.run(chiedi(True))
asyncio.run(chiedi(False))
chk("vale solo per quella richiesta: la successiva torna a OpenRouter", chiamati[-1] == "openrouter", chiamati)

# 5. Dalla chat vera (/api/chat) ----------------------------------------------------------------------------------
visti: list = []


async def chat_finta(*a, **k):
    visti.append(ai_router._RISPARMIA_OPENROUTER.get())
    return {"reply": "ok", "model": "finto"}
vera = ai_router.chat_completion
ai_router.chat_completion = chat_finta
try:
    c = TestClient(main.app)
    chk("login carlo", c.post("/login", data={"username": "carlo", "password": "segreta123"}).status_code == 200)
    ADESSO[0] = datetime(2030, 3, 13, 10, 0, tzinfo=piani._fuso()).timestamp()
    preferenze.aggiorna_interni("carlo", lambda d: d.__setitem__("_crediti", {}))
    manda("carlo", 99)
    r1 = c.post("/api/chat", data={"message": "il centesimo"})
    r2 = c.post("/api/chat", data={"message": "il centounesimo"})
    chk("la chat risponde in tutti e due i casi", r1.status_code == 200 and r2.status_code == 200, (r1.text[:200], r2.text[:200]))
    chk("il 100° col modello principale, il 101° con le riserve", visti == [False, True], visti)
    chk("…e sotto il 101° c'e' l'avviso", crediti.AVVISO_RISERVE in r2.text and crediti.AVVISO_RISERVE not in r1.text,
        r2.text[-400:])
finally:
    ai_router.chat_completion = vera

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
