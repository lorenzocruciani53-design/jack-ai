"""Un'AI che a meta' di un lavoro (dopo uno strumento) smette di dare segni di vita (30/12/2026). Prima si aspettavano 25 secondi, la si richiamava e se ne
aspettavano altri 25: cinquanta secondi di silenzio. Adesso la stessa domanda le si rifa' mentre la prima resta in piedi, e risponde chi comincia prima; se
tacciono tutt'e due risponde un'altra AI. Nessuna chiamata vera."""
import asyncio, json, os, pathlib, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="", SENZA_AI_DI_PROVA="", OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="",
                  NVIDIA_NIM_API_KEY="", CLOUDFLARE_API_TOKEN="", CLOUDFLARE_ACCOUNT_ID="", ANTHROPIC_API_KEY="")
import httpx
from app import ai_router as r, campi, config, provider_ai, quote_ai, scelta_ai, voce_veloce
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

esiti = []


def chk(nome, c, extra=""):
    esiti.append(bool(c))
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:600])


NIM, ULTRA, SUPER, OSS = "nvidia_nim", "nvidia/nemotron-3-ultra-550b-a55b", "nvidia/nemotron-3.5-super-vl-120b-a12b", "openai/gpt-oss-120b"
PICCOLA = r._GEMELLI_NVIDIA[r.MODELLO_GENERICO]
CHIESTI, COPIONE, CHIUSE = [], {}, []
STRUMENTI = [{"type": "function", "function": {"name": "ricerca_web", "description": "x", "parameters": {"type": "object", "properties": {"query": {"type": "string"}}}}}]


class Pezzi(httpx.AsyncByteStream):
    """Quello che arriva da un'AI: numeri = secondi di silenzio, scritte = pezzi della risposta."""
    def __init__(self, chi, cose): self.chi, self.cose = chi, cose

    async def __aiter__(self):
        for x in self.cose:
            if isinstance(x, (int, float)):
                fine = time.monotonic() + x
                while time.monotonic() < fine:   # tiene viva la linea, ma non dice niente
                    await asyncio.sleep(min(0.05, max(0.0, fine - time.monotonic())))
                    yield b": tienila viva\n\n"
            else:
                yield (f"data: {json.dumps({'choices': [{'delta': x if isinstance(x, dict) else {'content': x}}]})}\n\n").encode()
        yield b"data: [DONE]\n\n"

    async def aclose(self): CHIUSE.append(self.chi)


async def rete(richiesta):
    chi = json.loads(richiesta.content)["model"]
    CHIESTI.append(chi)
    copione = COPIONE.get(chi, ["Risponde un'altra."])
    cosa = copione.pop(0) if copione and isinstance(copione[0], (list, int)) else copione
    if isinstance(cosa, int):
        return httpx.Response(cosa, json={"status": cosa, "title": "no"})
    if not json.loads(richiesta.content).get("stream"):
        return httpx.Response(200, json={"choices": [{"message": {"role": "assistant", "content": "".join(x for x in cosa if isinstance(x, str))}, "finish_reason": "stop"}]})
    return httpx.Response(200, headers={"content-type": "text/event-stream"}, stream=Pezzi(chi, cosa))


class Rete(httpx.AsyncClient):
    def __init__(self, *a, **k): super().__init__(transport=httpx.MockTransport(rete))


async def modelli(provider):
    return [ULTRA, SUPER, PICCOLA] if provider.id == NIM else [OSS]


r.httpx.AsyncClient = provider_ai.httpx.AsyncClient = Rete
provider_ai.modelli_disponibili = modelli
SERVIZI = [provider_ai.Provider(id=NIM, nome="n", base_url="https://integrate.api.nvidia.com/v1", chiave=lambda: "x"),
           provider_ai.Provider(id="groq", nome="g", base_url="https://api.groq.com/openai/v1", chiave=lambda: "x")]
r._servizi_di_riserva = lambda: SERVIZI
r.SUBITO_DI_NUOVO, r.SPARPAGLIA = 0.02, 0
r.RICHIAMA_A_META, r.POI_UN_ALTRA, r.FRETTA_A_META = dict.fromkeys(r.RICHIAMA_A_META, 0.5), 0.4, 1.6
scelta_ai.PAZIENZA = dict.fromkeys(scelta_ai.PAZIENZA, 0.3)
quote_ai.RIPOSI_DI, quote_ai.RIPOSI_PASSEGGERI = {}, (0.3, 0.3, 0.3, 60)
DOMANDA = [{"role": "system", "content": "sei Jack"}, {"role": "user", "content": "che film danno stasera?"},
           {"role": "assistant", "content": "", "tool_calls": [{"id": "a", "type": "function", "function": {"name": "ricerca_web", "arguments": "{}"}}]},
           {"role": "tool", "tool_call_id": "a", "content": "Avengers 21:00"}]


async def lavoro(copione, chi=(NIM, ULTRA), guardato=True, ferma_dopo=0.0, limite=360, messaggi=DOMANDA, voce=False):
    """La seconda chiamata di una richiesta: la prima l'aveva fatta `chi`."""
    quote_ai.azzera(); r._RIPOSA.clear(); r._LENTE.clear(); r._MUTE.clear(); voce_veloce.LENTE.clear(); CHIESTI.clear(); CHIUSE.clear(); COPIONE.clear()
    COPIONE.update({k: list(v) for k, v in copione.items()})
    schermo = []
    r._EVENTI.set((lambda tipo, dato="": schermo.append((tipo, dato))) if guardato else None)
    r._SCELTA.set(r._Scelta(campo=campi.DOMANDA, modello=r.MODELLO_FORTE)); r._PENSIERO.set("spento"); r._SOLO_VELOCE.set(voce)
    fisso = r.fissa_modello()
    fisso[r.MODELLO_FORTE] = (chi[0], r._su_openrouter(chi[1]) or chi[1]) if chi[0] == NIM else chi

    async def risposta():
        r._TEMPO.set(r._TempoRisposta(limite))   # vale solo per il compito che scrive la risposta
        return await r._chiama_con_riserve_subito(messaggi, r.MODELLO_FORTE, STRUMENTI)
    da = time.monotonic()
    compito = asyncio.create_task(risposta())
    if ferma_dopo:
        await asyncio.sleep(ferma_dopo)
        compito.cancel()
        await asyncio.gather(compito, return_exceptions=True)
        await asyncio.sleep(0.1)
        return "", "", 0, [t for t in asyncio.all_tasks() if t is not asyncio.current_task()], fisso
    try:
        detto = (await compito)["choices"][0]["message"].get("content")
    except r.AIRouterError as e:
        detto = e.__class__.__name__
    quanto = time.monotonic() - da
    await asyncio.sleep(0.1)
    testo = ""
    for tipo, dato in schermo:
        testo = "" if tipo == "reset" else testo + dato if tipo == "testo" else testo
    return detto, testo, quanto, [t for t in asyncio.all_tasks() if t is not asyncio.current_task()], fisso


def prova(*a, **k): return asyncio.run(lavoro(*a, **k))


# ------------------------------------------------------------------ 1. chi risponde, e dopo quanto
detto, testo, tempo, resta, fisso = prova({ULTRA: [["Ecco ", "i film."]]})
chk("se risponde subito la si chiama una volta sola", detto == testo == "Ecco i film." and CHIESTI == [ULTRA] and tempo < 0.45 and not resta, (detto, testo, tempo, CHIESTI))
detto, testo, tempo, resta, fisso = prova({ULTRA: [[30], ["Ecco i film."]]})
chk("si e' incantata: la stessa domanda rifatta ha la risposta", detto == testo == "Ecco i film." and CHIESTI == [ULTRA, ULTRA] and 0.45 < tempo < 1.0, (detto, testo, tempo, CHIESTI))
chk("...la prima chiamata si chiude", not resta and len(CHIUSE) == 2, (resta, CHIUSE))
chk("...lei non finisce ne' a riposo ne' in fondo, e il lavoro continua con lei", not r._RIPOSA and not r._LENTE and not r._MUTE and fisso[r.MODELLO_FORTE][1] == (r._su_openrouter(ULTRA) or ULTRA), (r._RIPOSA, r._LENTE, r._MUTE, fisso))
detto, testo, tempo, resta, fisso = prova({ULTRA: [[0.7, "Prima."], [5, "Seconda."]]})
chk("era solo lenta: risponde la prima chiamata, e a schermo c'e' una risposta sola", detto == testo == "Prima." and CHIESTI == [ULTRA, ULTRA] and tempo < 1.0, (detto, testo, tempo, CHIESTI))
detto, testo, tempo, resta, fisso = prova({ULTRA: [[{"reasoning_content": "Vediamo."}, 1.2, "Ecco i film."]]})
chk("sta pensando: la si lascia pensare", detto == testo == "Ecco i film." and CHIESTI == [ULTRA], (detto, testo, CHIESTI))
detto, testo, tempo, resta, fisso = prova({ULTRA: [["Ecco ", 1.2, "i film."]]})
chk("ha gia' cominciato a scrivere: nessuno la interrompe", detto == testo == "Ecco i film." and CHIESTI == [ULTRA], (detto, testo, CHIESTI))
detto, testo, tempo, resta, fisso = prova({ULTRA: [[30], [30], [30]]})
chk("tace due volte: risponde un'altra AI, senza aspettare oltre", detto == testo == "Risponde un'altra." and CHIESTI[:3] == [ULTRA, ULTRA, SUPER] and ULTRA not in CHIESTI[2:] and 0.85 < tempo < 1.5, (detto, testo, tempo, CHIESTI))
chk("...lei per qualche minuto va in fondo alla fila, e il lavoro continua con l'altra", (NIM, ULTRA) in r._LENTE and not resta and fisso[r.MODELLO_FORTE][1] == (r._su_openrouter(SUPER) or SUPER), (r._LENTE, resta, fisso))
detto, testo, tempo, resta, fisso = prova({ULTRA: [[30], [{"tool_calls": [{"index": 0, "id": "b", "function": {"name": "ricerca_web", "arguments": "{}"}}]}]]})
chk("anche se risponde con uno strumento", detto in ("", None) and CHIESTI == [ULTRA, ULTRA] and tempo < 1.0, (detto, tempo, CHIESTI))

# ------------------------------------------------------------------ 2. rifiuti e guasti: come prima
detto, testo, tempo, resta, fisso = prova({ULTRA: [429, ["Ecco i film."]]})
chk("un rifiuto di un attimo: si richiede, risponde lei", detto == testo == "Ecco i film." and set(CHIESTI) == {ULTRA}, (detto, CHIESTI))
detto, testo, tempo, resta, fisso = prova({ULTRA: [404, 404, 404, 404]})
chk("un guasto vero: subito un'altra", detto == testo == "Risponde un'altra." and tempo < 0.6, (detto, tempo, CHIESTI))
detto, testo, tempo, resta, fisso = prova({ULTRA: [[30], 429, 429, 429, 429]})
chk("tace, e la seconda volta rifiuta: subito un'altra", detto == testo == "Risponde un'altra." and 0.85 < tempo < 1.5, (detto, tempo, CHIESTI))
detto, testo, tempo, resta, fisso = prova({ULTRA: [429, 429, [30], [30], [30]]})
# Due rifiuti (si aspetta un secondo ogni volta), poi mezzo secondo di silenzio, la richiama, e altri quattro decimi.
chk("rifiuta, si aspetta che torni e poi tace: un'altra, senza silenzi lunghi", detto == testo == "Risponde un'altra." and tempo < 3.6 and CHIESTI.count(ULTRA) == 4, (detto, tempo, CHIESTI))
detto, testo, tempo, resta, fisso = prova({ULTRA: [[0.75, "Eccola."], 404, 404]})
chk("tace, la seconda chiamata cade ma la prima si sveglia: risponde lei", detto == testo == "Eccola." and tempo < 1.0, (detto, tempo, CHIESTI))

# ------------------------------------------------------------------ 3. le altre tutte ferme
fermi = {SUPER: [[30]] * 9, PICCOLA: [[30]] * 9, OSS: [404] * 9}
SERVIZI_VERI, r.ATTESA_PRIMA_PAROLA = SERVIZI[:], 1.0
detto, testo, tempo, resta, fisso = prova({ULTRA: [[30], [30], ["Eccomi."]], SUPER: [404] * 9, PICCOLA: [404] * 9, OSS: [404] * 9})
chk("le altre non ci sono: una terza volta a lei, e risponde", detto == testo == "Eccomi." and CHIESTI.count(ULTRA) == 3, (detto, CHIESTI))
detto, testo, tempo, resta, fisso = prova({ULTRA: [404] * 9, SUPER: [404] * 9, PICCOLA: [404] * 9, OSS: [404] * 9})
chk("nessuna risponde: un errore, e non un giro senza fine", detto == "AIRouterError" and len(CHIESTI) < 14 and not resta, (detto, CHIESTI))

# ------------------------------------------------------------------ 4. servizi con poche risposte al giorno, richieste lunghe
detto, testo, tempo, resta, fisso = prova({OSS: [[30], ["no"]]}, chi=("groq", OSS))
chk("gli altri servizi non si richiamano: tacciono, e risponde un'altra", detto == testo == "Risponde un'altra." and CHIESTI.count(OSS) == 1 and 0.85 < tempo < 1.6, (detto, tempo, CHIESTI))
detto, testo, tempo, resta, fisso = prova({OSS: [["Ecco i film."]]}, chi=("groq", OSS))
chk("...e se rispondono la risposta e' la loro", detto == testo == "Ecco i film." and CHIESTI == [OSS], (detto, CHIESTI))
lunga = [{"role": "system", "content": "x" * 40_000}, *DOMANDA[1:]]
detto, testo, tempo, resta, fisso = prova({ULTRA: [[1.2, "Ho letto tutto."], ["no"]]}, messaggi=lunga)
chk("una richiesta lunga ha piu' tempo", detto == testo == "Ho letto tutto." and CHIESTI == [ULTRA], (detto, tempo, CHIESTI))

# ------------------------------------------------------------------ 5. Stop, tetto di tempo, lavori che nessuno guarda, voce
for quando in (0.2, 0.7, 1.1):
    resta = prova({ULTRA: [[30], [30]], SUPER: [[30]] * 5, PICCOLA: [[30]] * 5, OSS: [[30]] * 5}, ferma_dopo=quando)[3]
    chk(f"Stop dopo {quando} s ferma ogni chiamata", not resta and len(CHIUSE) == len(CHIESTI), (resta, CHIUSE, CHIESTI))
detto, testo, tempo, resta, fisso = prova({ULTRA: [[30], [30]]}, limite=0.3)
chk("il tetto di tempo della risposta vale anche qui", detto == "TempoScaduto" and tempo < 0.8 and not resta, (detto, tempo, resta))
detto, testo, tempo, resta, fisso = prova({ULTRA: [["Ecco i film."]]}, guardato=False)
chk("un lavoro che nessuno guarda va come prima", detto == "Ecco i film." and CHIESTI == [ULTRA], (detto, CHIESTI))
detto, testo, tempo, resta, fisso = prova({ULTRA: [["Ecco i film."]]}, voce=True)
chk("a voce va come prima", detto == "Ecco i film.", (detto, CHIESTI))

# ------------------------------------------------------------------ 6. i tempi veri
import importlib.util
sorgente = pathlib.Path(r.__file__).read_text(encoding="utf-8")
chk("in tutto, dal silenzio a un'altra AI: meno di venti secondi", 'RICHIAMA_A_META = {scelta_ai.SPENTO: 10, scelta_ai.MEDIO: 10, scelta_ai.ALTO: 15}\nPOI_UN_ALTRA = 6\n' in sorgente)
print(f"{sum(esiti)}/{len(esiti)}")
sys.exit(0 if all(esiti) else 1)
