"""Un «troppe richieste» che dura un attimo (24/12/2026): l'AI piu' brava rifiutava una richiesta su dieci per mezzo secondo, Jack la metteva da
parte un minuto e mezzo e intanto rispondeva un'altra che ne sbagliava piu' di meta'. Adesso: si richiede subito una volta, il riposo e' di pochi
secondi e cresce solo se rifiuta di nuovo, e prima di passare all'ultima della catena si aspetta la brava. Nessuna chiamata vera."""
import asyncio, json, os, pathlib, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="", SENZA_AI_DI_PROVA="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", NVIDIA_NIM_API_KEY="", CLOUDFLARE_API_TOKEN="",
                  CLOUDFLARE_ACCOUNT_ID="", ANTHROPIC_API_KEY="")
import httpx
from app import ai_router as r, campi, config, provider_ai, quote_ai, scelta_ai, voce_veloce
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

ok = True


def chk(nome, c, extra=""):
    global ok
    print("OK  " if c else "FAIL", nome, "" if c else extra)
    ok &= bool(c)


SUPER, NIM = "nvidia/nemotron-3.5-super-vl-120b-a12b", "nvidia_nim"
ORA = [1_000_000.0]
vera_ora, quote_ai._ora = quote_ai._ora, lambda: ORA[0]

# ------------------------------------------------------------------ 1. quanto riposa
def rifiuta(stato=503, testo="Internal error", servizio=NIM, modello=SUPER, intestazioni=None):
    quote_ai.da_errore(servizio, modello, stato, testo, intestazioni)
    return quote_ai.torna_tra(servizio, modello)

riposi = []
for _ in range(7):
    riposi.append(rifiuta())
    ORA[0] += riposi[-1] + 1
chk("chi rifiuta per un attimo riposa pochi secondi, sempre: quella brava si riprova a passi piccoli", riposi == [3, 4, 5, 6, 6, 6, 6], riposi)
chk("...e si sa quante volte ha detto di no senza rispondere mai", quote_ai.rifiuti_di_fila(NIM, SUPER) == 7 and quote_ai.rifiuti_di_fila(NIM, "altra") == 0)
altri = []
for _ in range(7):
    altri.append(rifiuta(servizio="groq", modello="openai/gpt-oss-120b"))
    ORA[0] += altri[-1] + 1
chk("gli altri servizi riposano di piu' a ogni rifiuto", altri == [3, 5, 8, 15, 30, 60, 60], altri)
quote_ai.da_risposta(NIM, SUPER, {})
chk("appena risponde si riparte da capo", quote_ai.rifiuti_di_fila(NIM, SUPER) == 0 and rifiuta(429, "Too Many Requests") == 3)
chk("rifiutate insieme: vale come un rifiuto solo", rifiuta() == 3 and rifiuta() == 3)
ORA[0] += 4 + quote_ai.DI_FILA
chk("un rifiuto di prima, passati dei minuti, non conta", rifiuta() == 3)
ORA[0] += 60
chk("se il servizio dice quanto aspettare, si aspetta quello", rifiuta(429, "rate limit", intestazioni={"retry-after": "25"}) == 25)
ORA[0] += 30
rifiuta(429, "daily limit reached")
chk("la quota del giorno non e' un attimo: non si aspetta e non si richiede", quote_ai.torna_tra(NIM, SUPER) is None and not quote_ai.disponibile(NIM, SUPER))
quote_ai.azzera()
quote_ai.da_errore("openrouter", "a:free", 429, "Rate limit exceeded")
chk("OpenRouter conta anche i tentativi andati male: li' un minuto intero", quote_ai.torna_tra("openrouter", "a:free") == 60)
quote_ai.azzera()
quote_ai._ora = vera_ora

# ------------------------------------------------------------------ 2. la risposta vera
DATI = {"rifiuti": 0, "chiesti": []}


def nvidia(richiesta):
    DATI["chiesti"].append(__import__("json").loads(richiesta.content)["model"])
    if DATI["rifiuti"] > 0:
        DATI["rifiuti"] -= 1
        return httpx.Response(503, json={"detail": "content safety screening is temporarily unavailable"})
    return httpx.Response(200, json={"choices": [{"message": {"role": "assistant", "content": "Trenta giorni."}, "finish_reason": "stop"}]})


class Rete(httpx.AsyncClient):
    def __init__(self, *a, **k):
        super().__init__(transport=httpx.MockTransport(nvidia))


vero, r.httpx.AsyncClient = r.httpx.AsyncClient, Rete
provider = provider_ai.Provider(id=NIM, nome="n", base_url="https://integrate.api.nvidia.com/v1", chiave=lambda: "x")
groq = provider_ai.Provider(id="groq", nome="g", base_url="https://api.groq.com/openai/v1", chiave=lambda: "x")
domanda = [{"role": "user", "content": "Quanti giorni ho per il ricorso?"}]
su_openrouter = r._su_openrouter(SUPER)
r.SUBITO_DI_NUOVO = 0.02


def riparti(rifiuti):
    quote_ai.azzera(); r._RIPOSA.clear(); r._LENTE.clear(); voce_veloce.LENTE.clear()
    DATI.update(rifiuti=rifiuti, chiesti=[])


riparti(1)
d = asyncio.run(r._chiama_gemello_nvidia(provider, domanda, su_openrouter, None))
chk("un rifiuto: si richiede subito, e risponde", d and d["choices"][0]["message"]["content"] == "Trenta giorni." and len(DATI["chiesti"]) == 2, (d, DATI))
chk("...e dopo non resta a riposo", quote_ai.torna_tra(NIM, SUPER) is not None or quote_ai.disponibile(NIM, SUPER))
riparti(9)
d = asyncio.run(r._chiama_gemello_nvidia(provider, domanda, su_openrouter, None))
chk("due rifiuti: si passa a un'altra, ma riposa pochi secondi", d is None and len(DATI["chiesti"]) == 2 and not r._RIPOSA and 0 < quote_ai.torna_tra(NIM, SUPER) <= 10, (d, DATI, quote_ai.torna_tra(NIM, SUPER)))

# ------------------------------------------------------------------ 3. si aspetta la brava, invece dell'ultima della catena
quote_ai.RIPOSI_DI = {}
quote_ai.RIPOSI_PASSEGGERI = (1, 1.2, 1.5, 60)
r.SPARPAGLIA = 0
r._servizi_di_riserva = lambda: [provider]
r._GEMELLI_NVIDIA.setdefault(su_openrouter, SUPER)


def scaletta(*a, **k):
    return [scelta_ai.Passo("super", NIM, SUPER, "spento")]


async def chiedi(campo=campi.TESTO):
    r._SCELTA.set(type("S", (), {"campo": campo, "modello": r.MODELLO_GENERICO, "a_fondo": False, "pensiero_minimo": "", "evita": ""})())
    inizio = time.monotonic()
    d = await r._chiama_libero(domanda, r.MODELLO_GENERICO, None)
    return d["choices"][0]["message"]["content"], time.monotonic() - inizio


vera_scaletta, scelta_ai.scaletta = scelta_ai.scaletta, scaletta
riparti(3)   # rifiuta, rifiuta di nuovo, poi (dopo il riposo) ancora una volta, e alla quarta risponde
detto, tempo = asyncio.run(chiedi())
chk("rifiuta per un paio di secondi: la si aspetta", detto == "Trenta giorni." and set(DATI["chiesti"]) == {SUPER} and len(DATI["chiesti"]) == 4, (detto, DATI))
r.ASPETTA_LA_BRAVA = 1.5
riparti(99)
try:
    asyncio.run(chiedi())
    chk("se non torna non si resta fermi", False)
except r.AIRouterError:
    chk("se non torna non si resta fermi", {SUPER} <= set(DATI["chiesti"]) and len(DATI["chiesti"]) < 12, DATI)
# Le domande che chiedono l'AI piu' grande (i conti), con le grandi ferme: risponde la piu' piccola, non «riprova tra poco».
PICCOLA = r._GEMELLI_NVIDIA[r.MODELLO_GENERICO]


def solo_la_piccola(richiesta):
    chi = json.loads(richiesta.content)["model"]
    DATI["chiesti"].append(chi)
    if chi != PICCOLA:
        return httpx.Response(404 if "ultra" in chi else 429, json={"status": 404 if "ultra" in chi else 429, "title": "no"})
    return httpx.Response(200, json={"choices": [{"message": {"role": "assistant", "content": "Trentuno euro e cinquanta."}, "finish_reason": "stop"}]})


class SoloLaPiccola(vero):
    def __init__(self, *a, **k):
        super().__init__(transport=httpx.MockTransport(solo_la_piccola))


async def i_conti():
    r._SCELTA.set(type("S", (), {"campo": campi.CONTI, "modello": r.MODELLO_FORTE, "a_fondo": False, "pensiero_minimo": "", "evita": ""})())
    return (await r._chiama_libero(domanda, r.MODELLO_FORTE, None))["choices"][0]["message"]["content"]


riparti(0)
prima, r.httpx.AsyncClient, provider_ai.httpx.AsyncClient = (r.httpx.AsyncClient, provider_ai.httpx.AsyncClient), SoloLaPiccola, SoloLaPiccola
chk("con le AI grandi ferme risponde la piu' piccola", asyncio.run(i_conti()) == "Trentuno euro e cinquanta." and DATI["chiesti"][-1] == PICCOLA, DATI)
r.httpx.AsyncClient, provider_ai.httpx.AsyncClient = prima

# ------------------------------------------------------------------ 3 bis. intanto parte di scorta la piu' piccola: risponde chi comincia prima
quote_ai.RIPOSI_DI = {NIM: (1,)}
r.ASPETTA_LA_BRAVA, r.LA_PICCOLA_DOPO, r.TROPPI_NO = 6, 1.5, 99
SCENA = {"brava_dopo": 0.0, "piccola_ci_mette": 0.0, "piccola_pensa": 0.0, "da": 0.0, "piccole_finite": 0}


async def due(richiesta):
    chi = json.loads(richiesta.content)["model"]
    DATI["chiesti"].append(chi)
    if chi == PICCOLA:
        SCENA["corpo"] = json.loads(richiesta.content)
        await asyncio.sleep(SCENA["piccola_ci_mette"])
        SCENA["piccole_finite"] += 1
    elif time.monotonic() - SCENA["da"] < SCENA["brava_dopo"]:
        return httpx.Response(429, json={"status": 429, "title": "Too Many Requests"})
    detto = "Sessanta giorni, credo." if chi == PICCOLA else "Trenta giorni."
    if chi == PICCOLA and SCENA["piccola_pensa"]:   # si fa viva subito, ma poi rimugina
        async def a_pezzi():
            yield b"data: " + json.dumps({"choices": [{"delta": {"reasoning_content": "Dunque, vediamo."}}]}).encode() + b"\n\n"
            await asyncio.sleep(SCENA["piccola_pensa"])
            yield b"data: " + json.dumps({"choices": [{"delta": {"content": detto}}]}).encode() + b"\n\ndata: [DONE]\n\n"
        return httpx.Response(200, content=a_pezzi())
    if not json.loads(richiesta.content).get("stream"):
        return httpx.Response(200, json={"choices": [{"message": {"role": "assistant", "content": detto}, "finish_reason": "stop"}]})
    return httpx.Response(200, text="".join("data: " + json.dumps({"choices": [{"delta": {"content": p}}]}) + "\n\n" for p in (detto[:9], detto[9:])) + "data: [DONE]\n\n")


class Due(vero):
    def __init__(self, *a, **k):
        super().__init__(transport=httpx.MockTransport(due))


async def scena(brava_dopo, piccola_ci_mette, guardato=True, solo=None, ferma_dopo=None, pensa=0.0):
    riparti(0)
    SCENA.update(brava_dopo=brava_dopo, piccola_ci_mette=piccola_ci_mette, piccola_pensa=pensa, da=time.monotonic(), piccole_finite=0)
    schermo = []
    r._EVENTI.set((lambda tipo, dato="": schermo.append((tipo, dato))) if guardato else None)
    r._SCELTA.set(type("S", (), {"campo": campi.TESTO, "modello": r.MODELLO_GENERICO, "a_fondo": False, "pensiero_minimo": "", "evita": ""})())
    compito = asyncio.create_task(r._chiama_libero(domanda, r.MODELLO_GENERICO, None, solo=solo))
    if ferma_dopo:
        await asyncio.sleep(ferma_dopo)
        compito.cancel()
        await asyncio.gather(compito, return_exceptions=True)
        await asyncio.sleep(0.05)
        return "", "", [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
    d = await compito
    await asyncio.sleep(0.05)   # il tempo di fermarsi, a chi ha perso
    testo = ""
    for tipo, dato in schermo:
        testo = "" if tipo == "reset" else testo + dato if tipo == "testo" else testo
    return d["choices"][0]["message"]["content"], testo, time.monotonic() - SCENA["da"]


prima, r.httpx.AsyncClient = r.httpx.AsyncClient, Due
detto, sullo_schermo, tempo = asyncio.run(scena(3.2, 5))
chk("la brava torna prima che la piccola cominci: risponde lei", detto == sullo_schermo == "Trenta giorni." and PICCOLA in DATI["chiesti"] and not SCENA["piccole_finite"] and tempo < 5, (detto, sullo_schermo, tempo, DATI))
detto, sullo_schermo, tempo = asyncio.run(scena(99, 1.2))
chk("la piccola comincia prima: risponde lei, e la brava non si chiama piu'", detto == sullo_schermo == "Sessanta giorni, credo." and DATI["chiesti"].count(PICCOLA) == 1 and tempo < 4, (detto, sullo_schermo, tempo, DATI))
detto, sullo_schermo, tempo = asyncio.run(scena(99, 5.5))
chk("se non torna piu' si aspetta la piccola, partita una volta sola", detto == sullo_schermo == "Sessanta giorni, credo." and DATI["chiesti"].count(PICCOLA) == 1, (detto, sullo_schermo, tempo, DATI))
detto, sullo_schermo, tempo = asyncio.run(scena(2.5, 0.1, guardato=False))
chk("senza nessuno che guarda si aspetta la brava, senza fretta", detto == "Trenta giorni." and PICCOLA not in DATI["chiesti"], (detto, DATI))
# 24/12/2026: la piccola si faceva viva subito e poi pensava due minuti, mentre la brava era gia' libera.
detto, sullo_schermo, tempo = asyncio.run(scena(4.2, 0.1, pensa=30))
chk("la piccola pensa e basta: intanto si richiama la brava, e risponde lei", detto == sullo_schermo == "Trenta giorni." and PICCOLA in DATI["chiesti"] and tempo < 7, (detto, sullo_schermo, tempo, DATI))
detto, sullo_schermo, tempo = asyncio.run(scena(99, 0.1, pensa=2.5))
chk("se la brava non torna, risponde la piccola appena ha finito di pensare", detto == sullo_schermo == "Sessanta giorni, credo." and DATI["chiesti"].count(PICCOLA) == 1 and tempo < 6.5, (detto, sullo_schermo, tempo, DATI))
chk("un messaggio da scrivere lo scrive di getto", SCENA["corpo"].get("chat_template_kwargs") == {"enable_thinking": False} and "reasoning_budget" not in SCENA["corpo"], SCENA["corpo"].keys())


async def quanto_pensa(campo):
    r._SCELTA.set(type("S", (), {"campo": campo, "modello": r.MODELLO_GENERICO, "a_fondo": False, "pensiero_minimo": "", "evita": ""})())
    r._PENSIERO.set("medio")
    r._EVENTI.set(lambda *a: None)
    SCENA.update(piccola_ci_mette=0, piccola_pensa=0)
    nim = next(p for p in r._servizi_di_riserva() if p.id == NIM)
    await r._chiama_gemello_nvidia(nim, domanda, r.MODELLO_GENERICO, None)
    return SCENA["corpo"].get("reasoning_budget"), SCENA["corpo"].get("chat_template_kwargs")
chk("a una domanda pensa, ma poco", asyncio.run(quanto_pensa(campi.DOMANDA)) == (r.scelta_ai.LA_PICCOLA_PENSA, None), SCENA["corpo"].keys())
r.TROPPI_NO = 1
detto, sullo_schermo, tempo = asyncio.run(scena(99, 0.3))
chk("se non risponde piu' a nessuno la piccola parte subito", detto == "Sessanta giorni, credo." and tempo < 1.6, (detto, tempo, DATI))
r.TROPPI_NO = 99
resta = asyncio.run(scena(99, 30, ferma_dopo=2.6))[2]
chk("Stop ferma anche quella di scorta", PICCOLA in DATI["chiesti"] and not resta, resta)


# Accetta la chiamata e tace: di solito e' quella chiamata che si e' incantata (24/12/2026: quattro minuti di puntini, e la stessa domanda rifatta ha avuto la
# risposta in sette secondi). Dopo un po' si richiama, e parte anche la piccola.
FERMA = {"brave": 0, "piccole": 0}


async def si_incanta(richiesta):
    chi = json.loads(richiesta.content)["model"]
    DATI["chiesti"].append(chi)
    quale = "piccole" if chi == PICCOLA else "brave"
    if FERMA[quale] > 0:
        FERMA[quale] -= 1
        await asyncio.sleep(60)
    return await due(richiesta)


class SiIncanta(vero):
    def __init__(self, *a, **k):
        super().__init__(transport=httpx.MockTransport(si_incanta))


veri_tempi = scelta_ai.ATTESA, scelta_ai.PAZIENZA, r.ATTESA_PRIMA_PAROLA
r.httpx.AsyncClient, r.TACE_TROPPO = SiIncanta, 0.6
scelta_ai.ATTESA, scelta_ai.PAZIENZA = dict.fromkeys(veri_tempi[0], 4), dict.fromkeys(veri_tempi[1], 0.3)
FERMA.update(brave=1, piccole=1)
detto, sullo_schermo, tempo = asyncio.run(scena(0, 0))
chk("una chiamata incantata: si richiama lei e risponde", detto == sullo_schermo == "Trenta giorni." and tempo < 2 and not r._RIPOSA and not r._LENTE, (detto, sullo_schermo, tempo, DATI, r._RIPOSA, r._LENTE))
FERMA.update(brave=9, piccole=0)
detto, sullo_schermo, tempo = asyncio.run(scena(0, 0))
chk("se tace anche la seconda volta risponde la piccola", detto == sullo_schermo == "Sessanta giorni, credo." and tempo < 2, (detto, sullo_schermo, tempo, DATI))
r._LENTE.clear(), r._RIPOSA.clear(), r._MUTE.clear()
scelta_ai.ATTESA, r.TACE_TROPPO = dict.fromkeys(veri_tempi[0], 1), 9
FERMA.update(brave=1, piccole=9)
detto, sullo_schermo, tempo = asyncio.run(scena(0, 0))
chk("caduta prima di essere richiamata: si richiama lo stesso", detto == sullo_schermo == "Trenta giorni." and tempo < 3 and not r._RIPOSA and not r._MUTE, (detto, sullo_schermo, tempo, DATI, r._RIPOSA, r._MUTE))
r._LENTE.clear(), r._RIPOSA.clear(), r._MUTE.clear()
r.ATTESA_PRIMA_PAROLA = 1
FERMA.update(brave=1, piccole=0)
detto, sullo_schermo, tempo = asyncio.run(scena(0, 0, solo=(NIM, su_openrouter)))
chk("a meta' richiesta si richiama una volta, e non va a riposo", detto == "Trenta giorni." and tempo < 2 and not r._RIPOSA and not r._MUTE, (detto, tempo, DATI, r._RIPOSA, r._MUTE))
FERMA.update(brave=2, piccole=0)
try:
    asyncio.run(scena(0, 0, solo=(NIM, su_openrouter)))
    chk("se tace due volte di fila riposa", False)
except r.AIRouterError:
    chk("se tace due volte di fila riposa", list(r._RIPOSA) == [(NIM, SUPER)], r._RIPOSA)
FERMA.update(brave=0, piccole=0)
r._LENTE.clear(), r._RIPOSA.clear(), r._MUTE.clear()
(scelta_ai.ATTESA, scelta_ai.PAZIENZA, r.ATTESA_PRIMA_PAROLA), r.TACE_TROPPO, r.httpx.AsyncClient = veri_tempi, 10, Due


async def a_meta(brava_dopo):
    riparti(0)
    SCENA.update(brava_dopo=brava_dopo, piccola_ci_mette=0, da=time.monotonic(), piccole_finite=0)
    r._EVENTI.set(None)
    r._MODELLO_FISSO.set({r.MODELLO_GENERICO: (NIM, su_openrouter)})
    return (await r._chiama_con_riserve_subito(domanda, r.MODELLO_GENERICO, None))["choices"][0]["message"]["content"]
detto = asyncio.run(a_meta(1.9))
chk("a meta' di una richiesta si richiama lei piu' volte, prima di cambiarla", detto == "Trenta giorni." and set(DATI["chiesti"]) == {SUPER} and len(DATI["chiesti"]) >= 3, (detto, DATI))
r.httpx.AsyncClient = prima
quote_ai.RIPOSI_DI = {}
r.ASPETTA_LA_BRAVA = 1.5

# ------------------------------------------------------------------ 4. la domanda di una parola (chi sta male, cosa cercare)
r._servizi_di_riserva = lambda: [provider]
vero_provider, provider_ai.httpx.AsyncClient = provider_ai.httpx.AsyncClient, Rete
riparti(1)
detto = asyncio.run(r._una_riga(domanda))
chk("la domanda di una parola si richiede una volta", detto == "Trenta giorni." and len(DATI["chiesti"]) == 2, (detto, DATI))
quote_ai.RIPOSI_PASSEGGERI = (1, 1.2, 1.5, 60)
riparti(3)
detto = asyncio.run(r._una_riga(domanda, tempo=6, gettoni=900))
chk("un testo intero ha piu' tempo: si aspetta che si liberi un posto", detto == "Trenta giorni." and len(DATI["chiesti"]) == 4, (detto, DATI))
riparti(99)
inizio = time.monotonic()
chk("...ma non oltre il suo tempo", asyncio.run(r._una_riga(domanda, tempo=2.5, gettoni=900)) == "" and time.monotonic() - inizio < 2.6 and len(DATI["chiesti"]) <= 5, DATI)
riparti(3)
chk("la domanda di una parola invece non aspetta", asyncio.run(r._una_riga(domanda)) == "" and len(DATI["chiesti"]) == 2, DATI)
quote_ai.RIPOSI_PASSEGGERI = (3, 5, 8, 15, 30, 60)
riparti(0)
quote_ai.riposa(NIM, SUPER, 2.5, quote_ai.ERRORE)
DATI["chiesti"].clear()
chk("e chi ha rifiutato un attimo fa a un altro si prova lo stesso", asyncio.run(r._una_riga(domanda)) == "Trenta giorni.", DATI)
riparti(0)
quote_ai.riposa(NIM, SUPER, 3600, quote_ai.GIORNO_FINITO)
chk("con la quota finita no", asyncio.run(r._una_riga(domanda)) == "" and not DATI["chiesti"], DATI)
scelta_ai.scaletta = vera_scaletta

# ------------------------------------------------------------------ 5. a voce
config.GROQ_API_KEY, config.NVIDIA_NIM_API_KEY = "finta", "finta"
sentiti = []


def a_voce(richiesta):
    sentiti.append("nvidia" if "nvidia" in richiesta.url.host else "groq")
    if sentiti[-1] == "nvidia" and DATI["rifiuti"] > 0:
        DATI["rifiuti"] -= 1
        return httpx.Response(503, text="temporarily unavailable")
    return httpx.Response(200, text='data: {"choices":[{"delta":{"content":"Sessanta giorni."}}]}\n\ndata: [DONE]\n\n')


async def parla():
    voce_veloce._client = vero(transport=httpx.MockTransport(a_voce))
    return await voce_veloce.rispondi([], "Quanto preavviso serve?", "", lambda x: None)
voce_veloce._SUBITO_DI_NUOVO = 0.01
riparti(1)
chk("a voce: un rifiuto e si richiede a lei", asyncio.run(parla()) == "Sessanta giorni." and sentiti == ["nvidia", "nvidia"], sentiti)
riparti(2)
sentiti.clear()
chk("due rifiuti: parla un'altra", asyncio.run(parla()) == "Sessanta giorni." and sentiti == ["nvidia", "nvidia", "groq"], sentiti)
voce_veloce._client = None

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
