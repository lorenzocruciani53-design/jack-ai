"""Il contatore del Gratis in Gestione (app/uso_gratis.py): persone con Gratis attive oggi, richieste dei servizi
gratuiti, livello (ok / attenzione / pieno) e l'email all'assistenza, al massimo una al giorno. Tutto finto."""
import asyncio, os, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test scriverebbe nel database vero.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", NVIDIA_NIM_API_KEY="", CLOUDFLARE_API_TOKEN="",
                  CLOUDFLARE_ACCOUNT_ID="", ANTHROPIC_API_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", PIANI_ASSEGNATI="",
                  GRATIS_SOGLIA_ATTIVI="3", OPENROUTER_GRATIS_AL_GIORNO="")
from app import config, crediti, email_sender, gestione, piani, preferenze, quote_ai, users, uso_gratis
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

ok = True


def ver(c, n, extra=""):
    global ok
    print("OK  " if c else "FAIL", n, "" if c else extra)
    ok &= bool(c)


config.OPENROUTER_API_KEY, config.GROQ_API_KEY = "finta", "finta"
for nome in ("a1", "a2", "a3", "a4"):
    users.registra(nome, f"{nome}@prova.it", "segreta123", confermata=True)
    preferenze.aggiorna_interni(nome, lambda d: d.__setitem__("_prova", {"piano": "plus", "fino": "2000-01-01T00:00:00+00:00"}))

s = uso_gratis.stato()
ver(s["attivi_oggi"] == 0 and s["livello"] == "ok", "nessuno ha scritto: tutto bene", s)
ver(s["richieste_al_giorno"] == 250 and s["openrouter_al_giorno"] == 50 and {v["servizio"] for v in s["servizi"]} == {"openrouter", "groq"},
    "quote dei servizi accesi: OpenRouter 50 (senza i 10 $) + Groq 200", s)
crediti.prenota_messaggio("a1")
crediti.prenota_messaggio("a1")
crediti.prenota_messaggio("a2")
ver(uso_gratis.stato()["attivi_oggi"] == 2, "due persone con Gratis hanno scritto oggi (non conta i messaggi)")
quote_ai.conta("openrouter")
ver(next(v for v in uso_gratis.stato()["servizi"] if v["servizio"] == "openrouter")["usate"] == 1, "richieste di oggi per servizio")
crediti.prenota_messaggio("a3")
ver(uso_gratis.stato()["livello"] == "attenzione", "alla soglia (3): attenzione")

# --- email all'assistenza, al massimo una al giorno
mandate = []


async def avviso_finto(dest, oggetto, titolo, testo, righe=None, link="", testo_link="", nota=""):
    mandate.append((dest, oggetto, righe))

email_sender.invia_avviso = avviso_finto
email_sender.servizio_configurato = lambda: True
config.SUPPORTO_EMAIL = "assistenza@prova.it"
ver(asyncio.run(uso_gratis.controlla()) and len(mandate) == 1 and mandate[0][0] == "assistenza@prova.it",
    "vicino al limite: parte l'email", mandate)
ver(any("10 $" in r for r in mandate[0][2]), "l'email ricorda i 10 $ di OpenRouter quando e' ancora a 50", mandate[0][2])
ver(not asyncio.run(uso_gratis.controlla()) and len(mandate) == 1, "la seconda volta lo stesso giorno no")

# --- quota del giorno di OpenRouter finita: pieno
quote_ai.da_errore("openrouter", "x:free", 429, "free-models-per-day")
s = uso_gratis.stato()
ver(s["livello"] == "pieno" and next(v for v in s["servizi"] if v["servizio"] == "openrouter")["finito"], "OpenRouter finito per oggi: pieno", s)

# --- in Gestione
n = gestione.numeri()
ver(n["gratis"]["attivi_oggi"] == 3, "Gestione: il contatore c'e'", n.get("gratis"))
os.environ["OPENROUTER_GRATIS_AL_GIORNO"] = "1000"
ver(uso_gratis.stato()["richieste_al_giorno"] == 1200, "con i 10 $ (1000 al giorno) la capacita' sale")

# --- Gratis attivi: chi paga non conta
users.registra("p1", "p1@prova.it", "segreta123", confermata=True)
piani_prima = os.environ.get("PIANI_ASSEGNATI")
preferenze.aggiorna_interni("p1", lambda d: d.__setitem__("_crediti", {"giorno": uso_gratis._oggi(), "piano": "plus"}))
ver(uso_gratis.stato()["attivi_oggi"] == 3, "chi ha un piano non conta tra i Gratis")

config.MISTRAL_API_KEY = "x"
con_mistral = uso_gratis.stato()["richieste_al_giorno"]
quote_ai.da_errore("mistral", "mistral-medium", 402, "payment required")
ver(con_mistral - uso_gratis.stato()["richieste_al_giorno"] == uso_gratis.RISERVE_AL_GIORNO["mistral"],
    "un servizio che vuole un piano a pagamento non conta piu' tra le risposte gratuite", uso_gratis.stato())
quote_ai.azzera()
config.MISTRAL_API_KEY = ""

# --- il conto non riparte da zero a ogni riavvio del server
os.environ["OPENROUTER_GRATIS_AL_GIORNO"] = ""
for _ in range(10):
    quote_ai.conta("groq")
uso_gratis.segna()
quote_ai.azzera()             # il server riparte: la memoria e' vuota
uso_gratis._PRIMA.update(giorno="", conti={})
quote_ai.conta("groq")
voce = lambda nome: next(v for v in uso_gratis.stato()["servizi"] if v["servizio"] == nome)
ver(voce("groq")["usate"] == 11, "dopo un riavvio si contano anche le risposte di prima", voce("groq"))
o = uso_gratis.oggi()
ver(o["percento"] == round(100 * 11 / 250) and o["restano"] == 239 // 2 and 0 < o["riparte_ts"] - __import__("time").time() <= 86401, "l'orbita di chi gestisce Jack: quante ne restano a tutti", o)

# --- quelle di OpenRouter le dice OpenRouter
import httpx
class Risposta:
    status_code = 200
    def __init__(self, dati): self.dati = dati
    def json(self): return self.dati
chieste = []
def openrouter_finto(url, headers=None, timeout=None):
    chieste.append(url)
    return Risposta({"data": {"free_model_daily_requests": {"used": 50, "limit": 50, "remaining": 0}}})
vero_get, httpx.get, config.OPENROUTER_API_KEY = httpx.get, openrouter_finto, "sk-or-finta"
v = voce("openrouter")
ver(v["usate"] == 50 and v["al_giorno"] == 50 and v["finito"] and uso_gratis.stato()["livello"] == "pieno" and len(chieste) == 1, "il numero vero, chiesto una volta ogni due minuti", v, )
ver(uso_gratis.oggi()["restano"] == 189 // 2, "finite quelle, restano le riserve", uso_gratis.oggi())
def openrouter_rotto(*a, **k):
    raise httpx.ConnectError("giu'")
httpx.get = openrouter_rotto
uso_gratis._VERO.update(ts=0.0)
ver(voce("openrouter")["usate"] == 0 and not voce("openrouter")["finito"], "se non risponde vale il conto di Jack", voce("openrouter"))
httpx.get = vero_get
config.OPENROUTER_API_KEY = config.GROQ_API_KEY = ""
ver(uso_gratis.stato()["livello"] == "pieno" and uso_gratis.oggi()["percento"] == 100, "nessuna AI accesa non e' «tutto bene»", uso_gratis.stato())

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
