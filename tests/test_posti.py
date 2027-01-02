"""Posti limitati e lista d'attesa: i posti seguono l'uso vero, chi arriva dopo aspetta, chi ha un account non perde niente."""
import os; os.environ.update(JACK_APERTO="1", SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="",
                             GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET="", APPLE_CLIENT_ID="", SECRET_KEY="k", GROQ_API_KEY="",
                             OPENROUTER_API_KEY="", BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="", MISTRAL_API_KEY="",
                             NVIDIA_NIM_API_KEY="", CLOUDFLARE_API_TOKEN="", STRIPE_SECRET_KEY="",
                             SUPPORTO_EMAIL="", SEGNALAZIONI_EMAIL="")  # Niente servizi e dati veri
import asyncio, datetime, pathlib, sys, time, warnings
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")
from fastapi.testclient import TestClient
from app import accesso_esterno, config, email_limiti, email_sender, main, posti, preferenze, quote_ai, rotte_accesso, team, uso_gratis, users

falliti = 0


def ver(cond, nome, extra=""):
    global falliti
    falliti += not cond
    print(("OK   " if cond else "FAIL ") + nome + (f"  {extra}" if not cond else ""))


def riconta():
    posti._ultimo["ts"] = 0
    return posti.liberi()


c = TestClient(main.app, follow_redirects=False, base_url="https://testserver")
ver(posti.liberi() is None and posti.puo_entrare("a@prova.it"), "sul PC di qualcuno nessun limite")
config.SERVER_PUBBLICO = True
config.OPENROUTER_API_KEY = "finta"
os.environ["POSTI_LIMITATI"] = "0"
ver(riconta() is None and posti.puo_entrare("a@prova.it") and "ti mettiamo in lista" not in c.get("/scopri/aiuto").text, "spenta con POSTI_LIMITATI=0: entrano tutti")
os.environ.pop("POSTI_LIMITATI")
ver(posti.accesi(), "accesa se nessuno la spegne")
config.OPENROUTER_API_KEY = ""
os.environ["POSTI_LIMITATI"] = "1"
ver(riconta() is None, "senza quote da dividere nessun limite")
config.OPENROUTER_API_KEY = "finta"
os.environ["OPENROUTER_GRATIS_AL_GIORNO"] = "1000"
ver(riconta() == 43, "1.000 richieste: 43 persone nuove (il 70%, 8 messaggi da 2 richieste)", posti.liberi())
for _ in range(540):
    quote_ai.conta("openrouter")
ver(riconta() == 10, "piu' si usa, meno posti", posti.liberi())
users.registra("nuovo1", "nuovo1@prova.it", "segreta123", confermata=True)
ver(riconta() == 9, "chi e' appena entrato occupa gia' il suo posto", posti.liberi())

# --- la giornata di ieri conta anche dopo mezzanotte
uso_gratis.segna()
vero = quote_ai._giorno
domani = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
ieri = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
preferenze.aggiorna_interni("_uso_gratis", lambda d: d.__setitem__("_ieri", {"giorno": ieri, "conti": {"openrouter": 690}}))
ver(riconta() == 0, "ieri quasi piene: niente posti anche se oggi e' vuoto", posti.liberi())
quote_ai._giorno = lambda: domani
quote_ai.conta("openrouter"); uso_gratis.segna()
d = preferenze.interni("_uso_gratis")
ver(d["_ieri"]["conti"]["openrouter"] == 540 and d["_conti"]["giorno"] == domani, "a mezzanotte il conto di oggi diventa quello di ieri", d)
quote_ai._giorno = vero
preferenze.aggiorna_interni("_uso_gratis", lambda d: d.__setitem__("_ieri", {"giorno": ieri, "conti": {"openrouter": 690}}))

# --- finiti i posti: in lista
riconta()
modulo = lambda e: {"accetto": "1", "email": e, "password": "segreta123"}
r = c.post("/registrati", data=modulo("Bea@prova.it"))
ver(r.status_code == 200 and 'data-modo="in-lista"' in r.text and "bea@prova.it" in r.text and not users.trova_da_email("bea@prova.it"), "posti finiti: in lista, nessun account", r.status_code)
c.post("/registrati", data=modulo("bea@prova.it")); c.post("/registrati", data=modulo("ugo@prova.it"))
ver(posti.quanti_aspettano() == 2, "la stessa email una volta sola")
ver(c.post("/registrati", data=modulo("nuovo1@prova.it")).status_code == 409, "chi ha gia' un account non finisce in lista")
try:
    accesso_esterno.account_per("google", "s1", "ada@prova.it"); esito = ""
except accesso_esterno.AccessoErrore as e:
    esito = e.codice
ver(esito == "in-lista" and posti.quanti_aspettano() == 3 and "Sei in lista" in c.get("/?errore=in-lista").text, "con Google lo stesso", esito)
ver(accesso_esterno.account_per("google", "s2", "nuovo1@prova.it") == ("nuovo1", False), "con Google chi ha un account entra")
invito, team.ha_invito = team.ha_invito, lambda e: e == "ivo@prova.it"
ver(posti.puo_entrare("ivo@prova.it") and not posti.puo_entrare("eva@prova.it"), "chi e' invitato in un Team entra")
team.ha_invito = invito

# --- si libera un posto
mandate = []


async def finta(a, oggetto, titolo, testo, righe=None, link="", testo_link="", nota=""):
    mandate.append((a, link))

email_sender.invia_avviso, email_sender.servizio_configurato = finta, lambda: True
ver(asyncio.run(posti.chiama()) == 0 and not mandate, "senza posti non si chiama nessuno")
posti._ultimo.update(ts=time.time(), liberi=2)
ver(asyncio.run(posti.chiama()) == 2 and [m[0] for m in mandate] == ["bea@prova.it", "ugo@prova.it"] and "modo=registrati" in mandate[0][1], "si chiama chi aspetta da piu' tempo", mandate)
ver(asyncio.run(posti.chiama()) == 0 and len(mandate) == 2, "i posti promessi non si danno due volte")
ver(posti.puo_entrare("BEA@prova.it") and not posti.puo_entrare("ada@prova.it") and not posti.puo_entrare("altro@prova.it"), "entra chi e' stato chiamato, gli altri aspettano")
email_sender.servizio_configurato = lambda: False
config.SERVER_PUBBLICO = True
nome, _ = accesso_esterno.account_per("google", "s3", "bea@prova.it")
ver(nome and all(v["email"] != "bea@prova.it" for v in preferenze.interni("_posti")["_lista"]), "entrato: fuori dalla lista")
preferenze.aggiorna_interni("_posti", lambda d: d.__setitem__("_lista", [{"email": "x@prova.it", "da": 1}, {"email": "y@prova.it", "da": 1, "chiamato": time.time() - 4 * 86400}, {"email": "z@prova.it", "da": time.time()}]))
ver([v["email"] for v in posti._lista(preferenze.interni("_posti"))] == ["z@prova.it"], "dopo 3 giorni dall'invito, o 6 mesi, l'email sparisce")
posti.MASSIMO = 1
ver(not posti.metti_in_lista("w@prova.it") and posti.metti_in_lista("z@prova.it"), "lista piena: lo dice")


def rotto(*_):
    raise RuntimeError("giu'")


conta, users.conta = users.conta, rotto
ver(riconta() is None, "se il conto non riesce la porta resta aperta")
users.conta = conta
from app import gestione
ver(set(gestione.numeri()["posti"]) == {"liberi", "in_lista"}, "si vedono nella Gestione")
print("TUTTO OK" if not falliti else f"{falliti} FALLITI"); sys.exit(bool(falliti))
