"""Gratis dal 23/12/2026: fino a 50 messaggi al giorno, e basta (niente blocchi di poche ore, niente limite della
settimana). I primi 20 del giorno col modello principale; dal 21° prima le riserve (OpenRouter solo se non risponde
nessuna), con un avviso una volta al giorno; un altro quando ne restano 10. Chi paga non cambia. Servizi AI tutti finti: niente rete, niente quote vere."""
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

from app import ai_router, config, crediti, main, pagamenti, piani, preferenze, provider_ai, quote_ai, users
pagamenti.vendita_aperta = lambda: True  # le frasi con la proposta di Plus: senza vendita sono in test_uso_cerchietto.py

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
chk("Gratis: 50 al giorno", g["giorno"] == 50, g)
chk("…conta solo il giorno: ne' le poche ore ne' la settimana fermano prima", not crediti.conta_ore(g) and not crediti.conta_settimana(g), g)
chk("…chi paga ha le ore (tranne con Max) e la settimana", all(crediti.conta_ore(crediti.CREDITI[p]) is (p != "max") and crediti.conta_settimana(crediti.CREDITI[p]) for p in ("plus", "pro", "max")))
chk("…e coi numeri di prima (300 e 1.000) la settimana contava", crediti.conta_settimana({"batteria": 300, "giorno": 300, "settimana": 1000}))
chk("…e il Plus ha ancora piu' uso a settimana", crediti.CREDITI["plus"]["settimana"] > g["settimana"])
chk("soglia del modello principale: 20", crediti.SOGLIA_RISERVE_GRATIS == 20)

# 2. La soglia -----------------------------------------------------------------------------------------------------
chk("anna e' su Gratis", piani.piano_di("anna") == "gratis")
fatti, errore, dopo = manda("anna", 20)
chk("20 messaggi di fila, tutti col modello principale", fatti == 20 and not any(d["solo_riserve"] for d in dopo),
    (fatti, errore))
fatti, errore, dopo = manda("anna", 1)
chk("il 21° passa, ma con le riserve", fatti == 1 and dopo[0]["solo_riserve"], (fatti, errore, dopo))
fatti, errore, dopo = manda("anna", 300)
chk("si continua fino a 50 al giorno, sempre con le riserve", fatti == 29 and all(d["solo_riserve"] for d in dopo), fatti)
chk("il 51° no: dice che l'uso riparte a mezzanotte e propone Plus",
    errore and "Hai finito l'uso di oggi" in errore and "mezzanotte" in errore and "Plus" in errore, errore)
ADESSO[0] = datetime(2030, 3, 14, 0, 1, tzinfo=piani._fuso()).timestamp()  # mezzanotte passata
fatti, _, dopo = manda("anna", 1)
chk("giorno nuovo: di nuovo il modello principale", fatti == 1 and not dopo[0]["solo_riserve"], dopo)
s = crediti.stato("anna")
chk("la pagina sa quale limite conta", s["conta_ore"] is False and s["conta_settimana"] is False and s["regola"] == g and s["giorno_rimasti"] == 49, s)
preferenze.aggiorna_interni("anna", lambda d: d["_crediti"].__setitem__("settimana_usati", 900))
crediti.avvisi("anna")  # quello delle ore o della settimana non deve uscire
fatti, errore, _ = manda("anna", 60)
chk("chi questa settimana ne ha gia' scritti 900 (col limite di prima) oggi ne ha 50 come tutti",
    fatti == 49 and "di oggi" in errore and "settimana" not in errore, (fatti, errore))
chk("…e nessun avviso parla della settimana", not [a for a in crediti.avvisi("anna") if "settimana" in a["testo"]])

fatti, _, dopo = manda("piero", 150)
chk("chi paga (Plus) non passa mai alle riserve", fatti == 150 and not any(d["solo_riserve"] for d in dopo), fatti)
chk("…e non ha il tetto del giorno", "giorno_rimasti" not in crediti.stato("piero"))

# 3. Gli avvisi, una volta al giorno ------------------------------------------------------------------------------
ADESSO[0] = datetime(2030, 3, 13, 9, 0, tzinfo=piani._fuso()).timestamp()
manda("bea", 20)
chk("fino a 20 nessun avviso", not [a for a in crediti.avvisi("bea") if a["testo"] == crediti.avviso_riserve()])
manda("bea", 1)
avvisi = crediti.avvisi("bea")
chk("al 21° l'avviso c'e'", any(a["testo"] == crediti.avviso_riserve() for a in avvisi), avvisi)
chk("…dice che si continua, piu' semplice, e propone Plus",
    all(p in crediti.avviso_riserve() for p in ("puoi continuare", "più semplici", "Plus")), crediti.avviso_riserve())
manda("bea", 1)
chk("al 22° non si ripete", not [a for a in crediti.avvisi("bea") if a["testo"] == crediti.avviso_riserve()])
RESTANO = "Uso di oggi: {}%. Riparte a mezzanotte."
manda("bea", 17)
chk("al 39° ancora niente sulla fine", not crediti.avvisi("bea"), crediti.stato("bea").get("giorno_rimasti"))
manda("bea", 1)
chk("all'80% lo dice", [a["testo"] for a in crediti.avvisi("bea")] == [RESTANO.format(80)], crediti.stato("bea").get("giorno_rimasti"))
manda("bea", 1)
chk("…una volta sola", not crediti.avvisi("bea"))
manda("bea", 20)
chk("finiti: niente «0 rimasti», lo dice gia' la risposta", not crediti.avvisi("bea") and crediti.stato("bea")["giorno_rimasti"] == 0)
ADESSO[0] = datetime(2030, 3, 14, 9, 0, tzinfo=piani._fuso()).timestamp()
manda("bea", 21)
chk("il giorno dopo, oltre i 20, torna una volta", any(a["testo"] == crediti.avviso_riserve() for a in crediti.avvisi("bea")))
chk("Impostazioni › Piano conosce la soglia", crediti.stato("bea").get("soglia_riserve") == 20)

# 4. Le chiamate: dal 21° prima le riserve ------------------------------------------------------------------------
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
    manda("carlo", 19)
    r1 = c.post("/api/chat", data={"message": "il ventesimo"})
    r2 = c.post("/api/chat", data={"message": "il ventunesimo"})
    chk("la chat risponde in tutti e due i casi", r1.status_code == 200 and r2.status_code == 200, (r1.text[:200], r2.text[:200]))
    chk("il 20° col modello principale, il 21° con le riserve", visti == [False, True], visti)
    chk("…e sotto il 21° c'e' l'avviso", crediti.avviso_riserve() in r2.text and crediti.avviso_riserve() not in r1.text,
        r2.text[-400:])
finally:
    ai_router.chat_completion = vera

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
