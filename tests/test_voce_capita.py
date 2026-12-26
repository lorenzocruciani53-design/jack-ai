"""Jack scrive giusti i nomi che usi e capisce le frasi dette a voce (26/12). «Ferrosud» diventava «Ferro Sud»; un messaggio dettato
arrivava all'AI come scritto a mano, con le sue parole sbagliate. Niente rete: i servizi sono finti, i nomi inventati."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", MISTRAL_API_KEY="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", AMMINISTRATORI="")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import asyncio

import httpx

from app import ai_router, attachments, config, memoria, parole_sue, preferenze, storage, voce

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


# --- i nomi
nomi = parole_sue.nomi_in
chk("i nomi in mezzo alla frase", nomi("Scrivi a Verdolini e poi chiama Gualtiero Spadoni.") == ["Verdolini", "Gualtiero Spadoni"], nomi("Scrivi a Verdolini e poi chiama Gualtiero Spadoni."))
chk("la prima parola della frase non e' un nome", nomi("Domani piove. Allora resto a casa") == [])
chk("mesi, giorni, saluti e Jack no", nomi("ci vediamo a Gennaio con Jack, di Lunedì") == [])
chk("indirizzi, siti e sigle no", nomi("scrivi a Mario@esempio.it e guarda www.Sito.it o il PDF") == [], nomi("scrivi a Mario@esempio.it e guarda www.Sito.it o il PDF"))
scelti = parole_sue.scegli(["La sorella si chiama Marilena"], ["chiama Ferro per me", "il cliente Ferrosud non paga", "ancora Ferrosud"])
chk("prima i ricordi, poi quelli scritti almeno due volte", scelti == ["Marilena", "Ferrosud"], scelti)
tanti = parole_sue.scegli([f"conosce Nome{'abcdefghilmnopqrstuvz'[i % 21]}{'abcdefghilmnopqrstuvz'[i // 21]}lunghissimo" for i in range(100)], [])
chk("l'elenco resta corto", 0 < len(tanti) <= parole_sue.MASSIMO and sum(map(len, tanti)) <= parole_sue.LETTERE, len(tanti))


async def giro_nomi():
    memoria.salva_fatto("ada", "Lavora con Tiziano Belfiore")
    c = storage.crea_conversazione("ada")
    for t in ("il cliente Ferrosud non paga", "scrivi a Ferrosud"):
        storage.salva_messaggio(c["id"], "user", t)
    storage.salva_messaggio(c["id"], "assistant", "Ecco Napoleone, e ancora Napoleone")
    aiuto = await parole_sue.di("ada")
    chk("dai ricordi e dai messaggi suoi, non dalle risposte di Jack", set(aiuto.nomi) == {"Tiziano Belfiore", "Ferrosud"}, aiuto)
    chk("nomi di un altro: mai", (await parole_sue.di("bruno")).nomi == ())
    parole_sue.dimentica("ada")
    preferenze.imposta("ada", {"memoria": False, "cerca_chat": False})
    chk("memoria e ricerca spente: nessun nome", (await parole_sue.di("ada")).nomi == ())
    vero, parole_sue._leggi = parole_sue._leggi, lambda u: 1 / 0
    try:
        chk("il database non risponde: si va avanti senza", (await parole_sue.di("carla")).nomi == ())
    finally:
        parole_sue._leggi = vero
asyncio.run(giro_nomi())

# --- il suggerimento e chi lo ripete
A = attachments.Aiuto(("Verdolini", "Ferrosud", "Oreste"), "Vuoi che scriva a Verdolini che arrivi tardi domani mattina?")
s = attachments.suggerimento("auto", A)
chk("suggerimento: nomi e in fondo il contesto", "Ferrosud" in s and s.endswith("domani mattina?"), s)
chk("a chi usa Jack in inglese niente parole italiane", "Conversazione" not in attachments.suggerimento("auto", attachments.Aiuto(attesa="en")))
pul = attachments.pulisci_trascrizione
chk("l'elenco dei nomi ripetuto dal modello si butta", pul("Verdolini, Ferrosud, Oreste.", A) == "")
chk("un nome detto da solo resta", pul("Oreste.", A) == "Oreste." and pul("Ferrosud", A) == "Ferrosud")
chk("le ultime parole di Jack ripetute si buttano", pul("che scriva a Verdolini che arrivi tardi domani", A) == "")
chk("una frase vera resta", pul("Sì, scrivi a Verdolini che arrivo tardi", A) != "")
chk("una frase corta in spagnolo di uno spagnolo resta sua", not attachments.da_rifare_in_italiano("auto", "spanish", "hola", "es") and attachments.da_rifare_in_italiano("auto", "spanish", "hola"))

# --- cosa parte davvero verso i servizi
viste = []
def finto(r: httpx.Request) -> httpx.Response:
    viste.append((r.url.host, r.read()))
    return httpx.Response(500) if "mistral" not in r.url.host else httpx.Response(200, json={"text": "Scrivi a Verdolini"})
class Cliente(httpx.AsyncClient):
    def __init__(self, **k):
        super().__init__(transport=httpx.MockTransport(finto), **{x: y for x, y in k.items() if x != "transport"})
vero = httpx.AsyncClient
httpx.AsyncClient = Cliente
client_vero = attachments._client_trascrizione
attachments._client_trascrizione = lambda: Cliente()
config.GROQ_API_KEY = config.CLOUDFLARE_ACCOUNT_ID = config.CLOUDFLARE_API_TOKEN = config.MISTRAL_API_KEY = "x"
try:
    testo = asyncio.run(voce.trascrivi(b"audio", "voce.webm", "auto", aiuto=A))
finally:
    httpx.AsyncClient, attachments._client_trascrizione = vero, client_vero
    config.GROQ_API_KEY = config.CLOUDFLARE_ACCOUNT_ID = config.CLOUDFLARE_API_TOKEN = config.MISTRAL_API_KEY = ""
con = {h: b"Ferrosud" in c for h, c in viste}
chk("i nomi vanno ai primi due servizi e mai all'ultima riserva", testo == "Scrivi a Verdolini" and len(con) == 3 and con.pop("api.mistral.ai") is False and all(con.values()), con)

# --- il messaggio dettato
def prova_nota():
    prima = ai_router._DETTATO.get()
    ai_router.nota_dettato()
    return prima, ai_router._DETTATO.get()
import contextvars
prima, dopo = contextvars.copy_context().run(prova_nota)
chk("un messaggio scritto non ha note, uno dettato si'", prima == "" and "a voce" in dopo and "trascrizione" in dopo)
chk("la nota non passa al messaggio dopo", ai_router._DETTATO.get() == "")

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
