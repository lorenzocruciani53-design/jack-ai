"""Richieste leggere per le riserve e smistamento per tipo (21/12): quando OpenRouter finisce le risposte del giorno,
Groq, Cloudflare e Gemini ricevono solo gli strumenti che servono, le istruzioni senza le parti accessorie e gli
ultimi messaggi. Le domande difficili vanno prima al modello che ragiona; le foto top passano al modello dopo se il
primo non risponde. Servizi tutti finti: niente rete, niente quote vere."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", OPENROUTER_API_KEY="", ANTHROPIC_API_KEY="", JACK_PERSONALE="", JACK_SENZA_CORNICE="1", POLLINATIONS_API_KEY="")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import asyncio
import json

from app import ai_router, config, generatore, provider_ai, quote_ai, storage

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


async def nessun_parere(stato, contenuto):
    return contenuto
ai_router._secondo_parere = nessun_parere


async def niente_rete(domanda, consentiti=None, recente=False):
    return ""
ai_router.ricerca_profonda.subito = niente_rete  # «le ultime notizie sulla Ferrari»: Jack cerca prima di rispondere, qui no


async def serve_un_ai(*_a, **_k):
    return None
ai_router._senza_ai = serve_un_ai  # meteo e promemoria li farebbe il programma (subito.py): qui si guarda che cosa arriva alle AI
ai_router.guida_pulsanti.capita = lambda *_a, **_k: None  # e «come disdico l'abbonamento di Jack?» la guida coi pulsanti


def richiesta_vera(frase: str) -> tuple[list, list]:
    """I messaggi e gli strumenti che chat_completion manda davvero per questa frase."""
    visti = []
    vecchia = ai_router._chiama_con_riserve

    async def finta(messages, model, tools=None, **k):
        visti.append((messages, tools))
        return {"choices": [{"message": {"role": "assistant", "content": "ok"}}]}
    ai_router._chiama_con_riserve = finta
    try:
        cid = storage.crea_conversazione("leggere", None)["id"]
        asyncio.run(ai_router.chat_completion([], frase, username="leggere", conv_id_corrente=cid))
    finally:
        ai_router._chiama_con_riserve = vecchia
    return visti[0]


def nomi(tools):
    return [t["function"]["name"] for t in tools or []]


def peso(messages, tools):
    return len(json.dumps(messages, ensure_ascii=False)) + len(json.dumps(tools or [], ensure_ascii=False))


# 1. Gli strumenti giusti per le richieste comuni ------------------------------------------------------------------
attesi = {
    "cancella tutte le chat di jack code": "elimina_chat",
    "fammi una foto di un gatto sulla luna": "genera_immagine",
    "quanto fa il 22% di 1450? fammi vedere i passaggi": "calcola",
    "che tempo fa a Roma domani?": "meteo",
    "ricordami domani alle 9 di chiamare Marco": "crea_promemoria",
    "cerca le ultime notizie sulla Ferrari": "ricerca_web",
    "preparami una presentazione sul rinascimento": "crea_presentazione",
    "interrogami su storia": "ripasso",
    "leggimi questo link https://esempio.it/pagina": "leggi_pagina_web",
}
for frase, strumento in attesi.items():
    messages, tools = richiesta_vera(frase)
    m2, t2 = ai_router.richiesta_per_riserve(messages, tools)
    chk(f"«{frase}»: alle riserve va {strumento}", strumento in nomi(t2), nomi(t2))
    chk(f"«{frase}»: al massimo {ai_router.STRUMENTI_PER_RISERVE} strumenti",
        len(t2 or []) <= ai_router.STRUMENTI_PER_RISERVE, nomi(t2))

messages, tools = richiesta_vera("ciao come stai")
m2, t2 = ai_router.richiesta_per_riserve(messages, tools)
chk("una chiacchiera non si porta dietro strumenti", not t2, nomi(t2))

# 2. Quanto pesa ---------------------------------------------------------------------------------------------------
messages, tools = richiesta_vera("cancella tutte le chat di jack code")
originale = json.dumps(messages, ensure_ascii=False)
m2, t2 = ai_router.richiesta_per_riserve(messages, tools)
chk("la richiesta per le riserve pesa meno della meta'", peso(m2, t2) < peso(messages, tools) / 2,
    (peso(m2, t2), peso(messages, tools)))
chk("i messaggi veri non si toccano", json.dumps(messages, ensure_ascii=False) == originale)
chk("…e gli strumenti veri neppure", len(tools) > ai_router.STRUMENTI_PER_RISERVE)
sistema = m2[0]["content"]
chk("restano chi e' Jack e la regola di non mentire", "Ti chiami Jack" in sistema and "NON MENTIRE MAI" in sistema)
chk("resta la data di oggi", "Oggi e'" in sistema)
chk("via la guida «COSA SAI FARE» (la domanda non e' su Jack)", "COSA SAI FARE" not in sistema)
chk("c'e' la nota onesta sugli strumenti che mancano", "non fingere mai di averlo fatto" in sistema)

messages, tools = richiesta_vera("cosa sai fare?")
m2, t2 = ai_router.richiesta_per_riserve(messages, tools)
chk("«cosa sai fare?»: la guida resta", "COSA SAI FARE" in m2[0]["content"])
chk("…ma le istruzioni stanno nel tetto", len(m2[0]["content"]) <= ai_router._ISTRUZIONI_MAX_RISERVE + 400,
    len(m2[0]["content"]))
chk("…e prima erano molto di piu'", len(messages[0]["content"]) > ai_router._ISTRUZIONI_MAX_RISERVE)

# Le domande su Jack: il pezzo della guida che risponde arriva anche alle riserve (fino al 24/12/2026 la guida, che sta in fondo, andava via per
# prima: a «Jack vuole la password, e' una truffa?» rispondevano senza averne letto niente).
for frase, serve in {
    "Ho aperto Jack e mi è uscita una schermata che dice Proteggi il tuo account e vuole la password. È una truffa?": "La mostra Jack: non è una truffa",
    "Jack mi chiede di cambiare la password, è vero o è una truffa?": "La mostra Jack: non è una truffa",
    "Ho cambiato telefono e Jack mi chiede il codice": "sul nuovo il codice di solito non c'è ancora",
    "Mi hanno rubato il cellulare, come rientro in Jack?": "Persi telefono e codici",
    "Come disdico l'abbonamento di Jack?": "Disdetta senza penali",
    "Jack legge i miei messaggi di WhatsApp?": "WHATSAPP E LE ALTRE CHAT",
    "Jack è lento ad aprirsi, perché?": "può essere il server che si risveglia",
}.items():
    messages, tools = richiesta_vera(frase)
    s2 = ai_router.richiesta_per_riserve(messages, tools)[0][0]["content"]
    chk(f"«{frase}»: la guida che risponde arriva anche alle riserve", serve in messages[0]["content"] and serve in s2, (serve in messages[0]["content"], len(s2)))
    chk("…nel tetto, con la regola di non mentire", len(s2) <= ai_router._ISTRUZIONI_MAX_RISERVE + 700 and "NON MENTIRE MAI" in s2, len(s2))

# 3. Gli strumenti gia' usati restano, la chat si accorcia senza spezzare le coppie chiamata/risultato --------------
def chiamata(nome, i):
    return {"role": "assistant", "content": None,
            "tool_calls": [{"id": f"c{i}", "type": "function", "function": {"name": nome, "arguments": "{}"}}]}
storia = [{"role": "system", "content": "Ti chiami Jack."}]
for i in range(12):
    storia += [{"role": "user", "content": f"domanda {i}"}, {"role": "assistant", "content": f"risposta {i}"}]
storia += [{"role": "user", "content": "che tempo fa a Roma?"}, chiamata("meteo", 1),
           {"role": "tool", "tool_call_id": "c1", "content": "sole"}, chiamata("crea_file", 2),
           {"role": "tool", "tool_call_id": "c2", "content": "fatto"}]
_, tutti = richiesta_vera("ciao")
m2, t2 = ai_router.richiesta_per_riserve(storia, tutti)
chk("lo strumento gia' usato in questa richiesta resta (crea_file)", "crea_file" in nomi(t2), nomi(t2))
chk("la chat si accorcia agli ultimi messaggi", len(m2) <= ai_router._MESSAGGI_PER_RISERVE + 2, len(m2))
chk("…e non comincia mai da un risultato di strumento", m2[1].get("role") != "tool", m2[1])
chk("…e l'ultimo messaggio e' quello di adesso", m2[-1] == storia[-1])
for inizio in range(1, len(storia)):
    if storia[inizio].get("role") == "tool":
        continue  # la chat data gia' comincia da un risultato: non e' un taglio nostro
    m3, _ = ai_router.richiesta_per_riserve(storia[:1] + storia[inizio:], tutti)
    if m3[1:] and m3[1].get("role") == "tool":
        chk(f"nessun taglio comincia da un risultato (da {inizio})", False)
        break

# 3 bis. Gli strumenti chiesti con «altri_strumenti» arrivano davvero, e cercare sul web c'e' sempre (22/12/2026) --------
from app import dieta  # noqa: E402

for frase in ("Mi spieghi a cosa serve il condensatore in un vecchio ventilatore?", "In che anno hanno chiuso la miniera di Balangero?",
              "Il regolamento condominiale puo' vietare i cani di grossa taglia?"):
    messages, tools = richiesta_vera(frase)
    m1, t1 = dieta.richiesta(messages, tools)
    m2, t2 = ai_router.richiesta_per_riserve(m1, t1)
    chk(f"«{frase[:40]}…»: puo' cercare sul web", "ricerca_web" in nomi(t2), nomi(t2))
    elenco = next(t["function"]["description"] for t in t2 if t["function"]["name"] == dieta.ALTRI)
    non_visti = [n for n in nomi(tools) if n not in nomi(t2)]
    chk("…sa di avere tutti quelli che non vede", all(n in elenco for n in non_visti), [n for n in non_visti if n not in elenco])
    chk("…e le istruzioni dicono di chiederli, non che non puo' farlo",
        "chiedilo con «altri_strumenti»" in m2[0]["content"] and "adesso non riesci a farlo" not in m2[0]["content"])
    chk("…senza dire mai di aver fatto quello che non ha fatto", "non fingere mai di averlo fatto" in m2[0]["content"])
    persi = []
    for voluto in non_visti:
        dopo = messages + [
            {"role": "assistant", "content": None, "tool_calls": [{"id": "x", "type": "function", "function": {
                "name": dieta.ALTRI, "arguments": json.dumps({"nomi": [voluto]})}}]},
            {"role": "tool", "tool_call_id": "x", "content": dieta.dai_altri({"nomi": [voluto]}, tools)}]
        if voluto not in nomi(ai_router.richiesta_per_riserve(*dieta.richiesta(dopo, tools))[1]):
            persi.append(voluto)
    chk(f"…e ognuno dei {len(non_visti)} che chiede gli arriva", non_visti and not persi, persi)
messages, tools = richiesta_vera("In che anno hanno chiuso la miniera di Balangero?")
cercato = messages + [chiamata("ricerca_web", 1), {"role": "tool", "tool_call_id": "c1", "content": "1. Una pagina"}]
chk("dopo una ricerca puo' aprire le pagine trovate", "leggi_pagina_web" in nomi(ai_router.richiesta_per_riserve(cercato, tools)[1]))

# Gli strumenti si scelgono dalle parole dell'utente, non da quelle della forma della risposta
frase = "Scrivi una mail al padrone di casa: la caldaia perde da lunedi'"
messages, tools = richiesta_vera(frase)
STAMPO = "\n\n(Forma della risposta: prima i passaggi del conto, poi quanto costa. Segna le date, ricorda le scadenze, niente foto.)"
gettone = ai_router._FORMA.set((messages[-1]["content"], STAMPO))  # alla frase ci sono gia' attaccate le note del programma
try:
    con_forma = ai_router._con_la_forma(messages)
    m2, t2 = ai_router.richiesta_per_riserve(con_forma, tools)
    chk("le parole della forma non fanno scegliere altri strumenti", nomi(t2) == nomi(ai_router.richiesta_per_riserve(messages, tools)[1]), nomi(t2))
    chk("…ma la forma arriva lo stesso", con_forma != messages and m2[-1]["content"].endswith(STAMPO), m2[-1]["content"][-80:])
finally:
    ai_router._FORMA.reset(gettone)

# 4. Dentro il giro: Groq riceve la richiesta leggera, NVIDIA quella intera, e il messaggio quando tutti sono pieni --
config.OPENROUTER_API_KEY = "finta"
config.GROQ_API_KEY = ""
ricevuto: list = []
pieni: set = set()


async def openrouter_finito(messages, model, tools):
    raise ai_router._errore_http(429, '{"error":{"message":"Rate limit exceeded: free-models-per-day"}}')


def servizio(nome):
    return provider_ai.Provider(id=nome, nome=nome, base_url="http://finto.invalid", chiave=lambda: "x")
CATALOGO = {"groq": ["qwen/qwen3.8-27b", "openai/gpt-oss-120b"],
            "cloudflare": ["@cf/qwen/qwen3.8-27b", "@cf/openai/gpt-oss-120b"],
            "nvidia_nim": ["nvidia/nemotron-3-ultra-550b-a55b"]}


async def modelli_finti(provider):
    return CATALOGO[provider.id]


async def riserva_finta(provider, messages, model, tools, timeout=120, extra=None):
    ricevuto.append((provider.id, model, len(tools or []), len(messages[0]["content"]), ai_router._TIPO_RICHIESTA.get()))
    if provider.id in pieni:
        import httpx
        raise httpx.HTTPStatusError("pieno", request=httpx.Request("POST", "http://x"),
                                    response=httpx.Response(429, text="rate limit", request=httpx.Request("POST", "http://x")))
    return {"choices": [{"message": {"role": "assistant", "content": "Fatto."}}]}


async def gemello_fermo(provider, messages, model, tools):
    return None
ai_router._chiama_modello = openrouter_finito
ai_router._servizi_di_riserva = lambda: [servizio("groq"), servizio("cloudflare"), servizio("nvidia_nim")]
provider_ai.modelli_disponibili, provider_ai.chiama = modelli_finti, riserva_finta
ai_router._chiama_gemello_nvidia = gemello_fermo
ai_router._RISERVE_A_PEZZI = ()


def da_capo():
    ricevuto.clear(); pieni.clear()
    ai_router._RIPOSA.clear(); quote_ai.azzera(); ai_router._openrouter_fermo_fino = 0


def chiedi(frase):
    cid = storage.crea_conversazione("leggere", None)["id"]
    try:
        return asyncio.run(ai_router.chat_completion([], frase, username="leggere", conv_id_corrente=cid))
    except ai_router.AIRouterError as exc:
        return {"errore": str(exc)}


da_capo()
esito = chiedi("cancella tutte le chat di jack code")
chk("OpenRouter finito e NVIDIA ferma: risponde una riserva, con la richiesta leggera (per un'azione prima Gemma)",
    esito.get("reply") and ricevuto and ricevuto[0][:2] == ("cloudflare", "@cf/google/gemma-4-26b-a4b-it"), (esito, ricevuto))
chk("…con pochi strumenti (non 37)", ricevuto and 0 < ricevuto[0][2] <= ai_router.STRUMENTI_PER_RISERVE, ricevuto)

da_capo()
pieni.update({"groq", "cloudflare"})
chiedi("cancella tutte le chat di jack code")
nim = [r for r in ricevuto if r[0] == "nvidia_nim"]
leggere = [r for r in ricevuto if r[0] in ("groq", "cloudflare")]
chk("NVIDIA (regge un milione di token) riceve tutti gli strumenti",
    nim and leggere and nim[0][2] > max(r[2] for r in leggere), ricevuto)

da_capo()
pieni.update({"groq", "cloudflare", "nvidia_nim"})
esito = chiedi("cancella tutte le chat di jack code")
chk("tutti pieni: non dice piu' «riprova domani»", "domani" not in esito.get("errore", ""), esito)
chk("…ma che i servizi sono tutti pieni", esito.get("errore") == ai_router.MESSAGGIO_TUTTI_PIENI, esito)
ai_router._openrouter_fermo_fino = 0

# 5. Smistamento per tipo ------------------------------------------------------------------------------------------
da_capo()
chiedi("scrivimi una funzione python che ordina una lista")
chk("una richiesta di codice e' di tipo «codice»", ricevuto and ricevuto[0][4] == "codice", ricevuto)
da_capo()
chiedi("scrivimi una lettera di dimissioni")
chk("una lettera e' di tipo «scrittura»", ricevuto and ricevuto[0][4] == "scrittura", ricevuto)
da_capo()
chiedi("ciao come stai")
chk("una chiacchiera e' di tipo «generico»", ricevuto and ricevuto[0][4] == "generico", ricevuto)
chk("…e tra le riserve la prima e' Gemma, che chiacchiera nell'italiano migliore",
    ricevuto and ricevuto[0][1] == "@cf/google/gemma-4-26b-a4b-it", ricevuto)
chk("domanda difficile su Groq: prima gpt-oss-120b, che ragiona",
    ai_router._modelli_per("groq", CATALOGO["groq"], provider_ai.CAPACITA_GENERICO, tipo="difficile")[0]
    == "openai/gpt-oss-120b")
chk("…su Cloudflare uguale",
    ai_router._modelli_per("cloudflare", CATALOGO["cloudflare"], provider_ai.CAPACITA_GENERICO, tipo="difficile")[0]
    == "@cf/openai/gpt-oss-120b")
chk("gli altri tipi come prima (Qwen per primo)",
    ai_router._modelli_per("groq", CATALOGO["groq"], provider_ai.CAPACITA_GENERICO, tipo="codice")[0]
    == "qwen/qwen3.8-27b")
chk("un modello che oggi il servizio non ha si salta",
    ai_router._modelli_per("groq", ["qwen/qwen3.8-27b"], provider_ai.CAPACITA_GENERICO, tipo="difficile")
    == ["qwen/qwen3.8-27b"])

# 6. Foto top: se il primo modello non risponde, il prossimo --------------------------------------------------------
chk("la fila dei modelli delle foto", generatore.modelli_in_fila(" nanobanana, seedream ,,") == ["nanobanana", "seedream"])
provati = []
config.POLLINATIONS_API_KEY = "finta"
vecchio_scarica = generatore._scarica


def scarica_finto(url, headers):
    provati.append(url)
    return None if "model=nanobanana" in url else b"\x89PNG\r\n\x1a\n" + b"0" * 10
generatore._scarica = scarica_finto
try:
    tipo, dati = generatore.genera_immagine("un gatto", "quadrato", "nanobanana,seedream")
    chk("nanobanana non risponde: la foto la fa seedream", tipo == "image/png" and len(provati) == 2
        and "model=seedream" in provati[1], provati)
    provati.clear()
    generatore._scarica = lambda url, headers: provati.append(url)
    try:
        generatore.genera_immagine("un gatto", "quadrato", "nanobanana,seedream")
        chk("nessuno risponde: TopNonRiuscita (poi la foto standard, che non si paga)", False)
    except generatore.TopNonRiuscita:
        chk("nessuno risponde: TopNonRiuscita (poi la foto standard, che non si paga)", len(provati) == 2, provati)
finally:
    generatore._scarica = vecchio_scarica
    config.POLLINATIONS_API_KEY = ""

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
