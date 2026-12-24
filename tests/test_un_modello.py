"""Un modello per tutta la richiesta (21/12): chi risponde alla prima chiamata risponde anche dopo ogni strumento e
alla fine. Se non risponde piu', prima lo stesso modello su un altro servizio, poi un modello diverso.
Servizi tutti finti: niente rete, niente quote vere."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", OPENROUTER_API_KEY="", ANTHROPIC_API_KEY="", JACK_PERSONALE="", JACK_SENZA_CORNICE="1")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import asyncio
import json

import httpx

from app import ai_router, config, provider_ai, quote_ai

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


LIGHTNING, ULTRA = ai_router.MODELLO_GENERICO, ai_router.MODELLO_FORTE
chiamate: list = []        # (servizio, modello) di ogni tentativo
guasti: set = set()        # (servizio, modello) che non rispondono


def risposta(testo="ok"):
    return {"choices": [{"message": {"role": "assistant", "content": testo}}]}


async def openrouter_finto(messages, model, tools):
    chiamate.append(("openrouter", model))
    if ("openrouter", model) in guasti or ("openrouter", "*") in guasti:
        raise ai_router.AIRouterError("troppe richieste al minuto", puo_cambiare_modello=True)
    return risposta()


async def gemello_finto(provider, messages, model, tools):
    gemello = ai_router._GEMELLI_NVIDIA.get(model)
    if not gemello:
        return None
    chiamate.append(("nvidia_nim", gemello))
    return None if ("nvidia_nim", gemello) in guasti else risposta()


def servizio(nome):
    return provider_ai.Provider(id=nome, nome=nome, base_url="http://finto.invalid", chiave=lambda: "x")
SERVIZI = [servizio("groq"), servizio("cloudflare"), servizio("nvidia_nim")]
CATALOGO = {"groq": ["qwen/qwen3.8-27b", "openai/gpt-oss-120b"],
            "cloudflare": ["@cf/qwen/qwen3.8-27b", "@cf/zai-org/glm-4.7-flash", "@cf/openai/gpt-oss-120b"],
            "nvidia_nim": ["nvidia/nemotron-3-ultra-550b-a55b"]}


async def modelli_finti(provider):
    return CATALOGO[provider.id]


async def riserva_finta(provider, messages, model, tools, timeout=120, extra=None):
    chiamate.append((provider.id, model))
    if (provider.id, model) in guasti:
        raise httpx.HTTPStatusError("429", request=httpx.Request("POST", "http://finto.invalid"),
                                    response=httpx.Response(429, text="rate limit"))
    return risposta()


veri = (ai_router._chiama_modello, ai_router._chiama_gemello_nvidia, ai_router._servizi_di_riserva,
        provider_ai.modelli_disponibili, provider_ai.chiama, config.OPENROUTER_API_KEY, ai_router._RISERVE_A_PEZZI)
ai_router._chiama_modello, ai_router._chiama_gemello_nvidia = openrouter_finto, gemello_finto
ai_router._servizi_di_riserva = lambda: list(SERVIZI)
provider_ai.modelli_disponibili, provider_ai.chiama = modelli_finti, riserva_finta
config.OPENROUTER_API_KEY = "finta"
ai_router._RISERVE_A_PEZZI = ()


def da_capo(*rotti):
    chiamate.clear(); guasti.clear(); guasti.update(rotti)
    ai_router._RIPOSA.clear(); quote_ai.azzera(); ai_router._openrouter_fermo_fino = 0


async def richiesta(passi, model=LIGHTNING, fissa=True):
    """passi: per ogni chiamata, i servizi da rompere prima di farla. Ritorna chi ha risposto a ogni chiamata."""
    if fissa:
        ai_router.fissa_modello()
    chi = []
    for rompi in passi:
        guasti.update(rompi)
        prima = len(chiamate)
        await ai_router._chiama_con_riserve([{"role": "user", "content": "ciao"}], model, None)
        chi.append(chiamate[-1])
        chi[-1] = (chi[-1], chiamate[prima:])
    return chi


try:
    # 1. Tutto bene: sempre lo stesso modello, al primo colpo.
    da_capo()
    r = asyncio.run(richiesta([set(), set(), set()]))
    chk("tutto bene: tre chiamate, sempre Lightning su OpenRouter",
        [x[0] for x in r] == [("openrouter", LIGHTNING)] * 3, r)

    # 2. A meta' richiesta Lightning su OpenRouter e' pieno: prima lo stesso modello su NVIDIA, non Ultra.
    da_capo()
    r = asyncio.run(richiesta([set(), {("openrouter", LIGHTNING)}, set()]))
    gemello = ai_router._GEMELLI_NVIDIA[LIGHTNING]
    chk("Lightning pieno: risponde Lightning su NVIDIA (lo stesso modello)", r[1][0] == ("nvidia_nim", gemello), r[1])
    chk("e non si passa a Ultra, un altro modello", ("openrouter", ULTRA) not in r[1][1], r[1][1])

    # Prima (senza la richiesta fissata) OpenRouter passava subito a Ultra: e' il comportamento di sempre fuori chat.
    da_capo()
    r = asyncio.run(richiesta([set(), {("openrouter", LIGHTNING)}], fissa=False))
    chk("fuori da una richiesta (lavori, titoli): come prima, Ultra subito", r[1][0] == ("openrouter", ULTRA), r[1])

    # 3. OpenRouter fermo: risponde Qwen su Groq. Si riempie Groq: Qwen su Cloudflare, non gpt-oss su Groq.
    da_capo(("openrouter", "*"), ("nvidia_nim", gemello))
    r = asyncio.run(richiesta([set(), {("groq", "qwen/qwen3.8-27b")}, set()]))
    chk("OpenRouter fermo: la prima la fa Qwen su Groq", r[0][0] == ("groq", "qwen/qwen3.8-27b"), r[0])
    chk("Groq pieno: Qwen su Cloudflare (lo stesso modello)", r[1][0] == ("cloudflare", "@cf/qwen/qwen3.8-27b"), r[1])
    chk("senza provare gpt-oss, un altro modello", ("groq", "openai/gpt-oss-120b") not in r[1][1], r[1][1])
    chk("e senza ripassare da OpenRouter, che era fermo (tempo risparmiato)",
        not any(s == "openrouter" for s, _m in r[1][1]), r[1][1])
    chk("la chiamata dopo resta su Qwen, dove ha risposto l'ultima volta",
        r[2][0] == ("cloudflare", "@cf/qwen/qwen3.8-27b") and len(r[2][1]) == 1, r[2])

    # 4. Lo stesso modello non c'e' piu' da nessuna parte: si risponde lo stesso, con un altro.
    da_capo(("openrouter", "*"), ("nvidia_nim", gemello))
    r = asyncio.run(richiesta([set(), {("groq", "qwen/qwen3.8-27b"), ("cloudflare", "@cf/qwen/qwen3.8-27b")}, set()]))
    chk("Qwen sparito ovunque: risponde comunque un altro modello", r[1][0][1] != "qwen/qwen3.8-27b"
        and "qwen" not in r[1][0][1], r[1])
    chk("e da li' in poi resta quello nuovo", r[2][0] == r[1][0] and len(r[2][1]) == 1, (r[1], r[2]))

    # 5. Modelli chiesti diversi (veloce e forte) hanno ognuno il suo.
    da_capo()

    async def due():
        ai_router.fissa_modello()
        await ai_router._chiama_con_riserve([{"role": "user", "content": "a"}], LIGHTNING, None)
        await ai_router._chiama_con_riserve([{"role": "user", "content": "b"}], ULTRA, None)
        return {k: v for k, v in ai_router._MODELLO_FISSO.get().items() if k != "_ultimo"}
    fisso = asyncio.run(due())
    chk("veloce e forte hanno ognuno il suo modello", fisso == {LIGHTNING: ("openrouter", LIGHTNING),
                                                               ULTRA: ("openrouter", ULTRA)}, fisso)

    # 6. Le chiamate di servizio (controlli, revisore) non cambiano il modello della risposta.
    da_capo()

    async def con_servizio():
        ai_router.fissa_modello()
        await ai_router._chiama_con_riserve([{"role": "user", "content": "a"}], LIGHTNING, None)
        guasti.add(("openrouter", LIGHTNING))
        await ai_router._chiama_muta([{"role": "user", "content": "controlla"}], LIGHTNING, None)
        return {k: v for k, v in ai_router._MODELLO_FISSO.get().items() if k != "_ultimo"}
    fisso = asyncio.run(con_servizio())
    chk("una chiamata di servizio non tocca il modello della risposta", fisso == {LIGHTNING: ("openrouter", LIGHTNING)}, fisso)

    # 7. Ogni richiesta riparte da capo: il modello fissato non passa alla richiesta dopo.
    da_capo()
    asyncio.run(richiesta([set()]))
    chk("ogni richiesta ha il suo (fuori dalla richiesta non resta niente)", ai_router._MODELLO_FISSO.get() is None)

    # Dalla revisione (21/12) -----------------------------------------------------------------------------------
    # 10. Il modello fisso caduto non si richiama subito dopo (prima: Lightning, gemello, di nuovo Lightning, Ultra).
    da_capo()
    r = asyncio.run(richiesta([set(), {("openrouter", LIGHTNING), ("nvidia_nim", gemello)}]))
    tentativi = r[1][1]
    chk("modello fisso caduto ovunque: non lo si richiama", tentativi.count(("openrouter", LIGHTNING)) == 1, tentativi)
    chk("…e risponde il prossimo (Ultra)", r[1][0] == ("openrouter", ULTRA), r[1])

    # 11. A voce: se ha risposto il gemello su NVIDIA, la chiamata dopo non torna su OpenRouter.
    grande = ai_router._GEMELLI_NVIDIA[ai_router.MODELLO_VISIONE]

    async def a_voce(*anche):
        ai_router.fissa_modello()
        ai_router._SOLO_VELOCE.set(True)
        rotti = {(p, m) for p, ms in CATALOGO.items() if p != "nvidia_nim" for m in ms} | set(anche)
        guasti.update(rotti)  # la prima volta Groq e Cloudflare sono pieni: risponde il gemello su NVIDIA
        await ai_router._chiama_con_riserve([{"role": "user", "content": "a"}], LIGHTNING, None)
        guasti.difference_update(rotti)
        ai_router._RIPOSA.clear(); quote_ai.azzera()
        prima = len(chiamate)
        await ai_router._chiama_con_riserve([{"role": "user", "content": "b"}], LIGHTNING, None)
        return chiamate[prima:]
    da_capo()
    chiave_groq = config.GROQ_API_KEY
    config.GROQ_API_KEY = "finta"
    try:
        dopo = asyncio.run(a_voce())
        prima_volta = list(chiamate)
        da_capo()
        dopo_piccola = asyncio.run(a_voce(("nvidia_nim", grande)))
    finally:
        config.GROQ_API_KEY = chiave_groq
    chk("a voce, col gemello NVIDIA: la seconda chiamata va al gemello, non su OpenRouter",
        dopo_piccola == [("nvidia_nim", gemello)], dopo_piccola)
    chk("a voce, finite le quote degli altri, risponde la sorella grande e non la piu' piccola",
        dopo == [("nvidia_nim", grande)] and ("nvidia_nim", gemello) not in prima_volta, prima_volta)

    # 8. Il nome base: lo stesso modello su servizi diversi.
    chk("nome base: Qwen su Groq e su Cloudflare", ai_router._nome_base("@cf/qwen/qwen3.8-27b") == ai_router._nome_base("qwen/qwen3.8-27b"))
    chk("nome base: gpt-oss", ai_router._nome_base("@cf/openai/gpt-oss-120b") == ai_router._nome_base("openai/gpt-oss-120b"))
    chk("nome base: Ultra su OpenRouter e NVIDIA", ai_router._nome_base(ULTRA) == ai_router._nome_base("nvidia/nemotron-3-ultra-550b-a55b"))
    chk("nome base: modelli diversi restano diversi", ai_router._nome_base(ULTRA) != ai_router._nome_base(LIGHTNING))

    # 9. Una chat intera con uno strumento: la risposta dopo lo strumento la scrive lo stesso modello. (NVIDIA pieno: per un
    #    conto tocca a gpt-oss su Groq, vedi scelta_ai.CLASSIFICA.)
    da_capo(("openrouter", "*"), *(("nvidia_nim", g) for g in ai_router._GEMELLI_NVIDIA.values()))
    turni = iter([{"content": None, "tool_calls": [{"id": "c1", "type": "function", "function": {
                     "name": "calcola", "arguments": json.dumps({"espressione": "2+2"})}}]},
                  {"content": "Fa 4."}])

    async def riserva_con_strumento(provider, messages, model, tools, timeout=120, extra=None):
        chiamate.append((provider.id, model))
        if any(m.get("role") == "tool" for m in messages):
            guasti.add(("groq", "openai/gpt-oss-120b"))  # dopo lo strumento Groq si riempie
        if (provider.id, model) in guasti:
            raise httpx.HTTPStatusError("429", request=httpx.Request("POST", "http://finto.invalid"),
                                        response=httpx.Response(429, text="rate limit"))
        return {"choices": [{"message": {"role": "assistant", **next(turni, {"content": "Fa 4."})}}]}
    provider_ai.chiama = riserva_con_strumento
    vero_parere = ai_router._secondo_parere

    async def nessun_parere(stato, content):
        return content
    ai_router._secondo_parere = nessun_parere
    try:
        esito = asyncio.run(ai_router.chat_completion([], "quanto fa 2+2? usa la calcolatrice", username="un_modello"))
    finally:
        ai_router._secondo_parere = vero_parere
        provider_ai.chiama = riserva_finta
    modelli_usati = {_m for s, _m in chiamate if s != "openrouter" and (s, _m) not in guasti}
    chk("chat con strumento: una risposta arriva", bool(esito.get("reply")), esito)
    chk("chat con strumento: sempre gpt-oss, anche dopo lo strumento (prima Groq, poi Cloudflare)",
        modelli_usati and all("gpt-oss" in m for m in modelli_usati) and chiamate[-1][0] == "cloudflare", chiamate)
finally:
    (ai_router._chiama_modello, ai_router._chiama_gemello_nvidia, ai_router._servizi_di_riserva,
     provider_ai.modelli_disponibili, provider_ai.chiama, config.OPENROUTER_API_KEY, ai_router._RISERVE_A_PEZZI) = veri

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
