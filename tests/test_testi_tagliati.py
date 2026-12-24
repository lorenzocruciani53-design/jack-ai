"""Un'AI di riserva ferma a 1.008 caratteri i testi scritti dentro gli strumenti, e dice di aver finito (24/12/2026): il file a meta'
non si scrive, lo rifa' un'altra, e se non c'e' nessun'altra quello buono resta com'era. In Jack Code e nelle chat, a pezzi e in un
colpo solo. I servizi sono finti ma il codice di mezzo e' tutto vero: niente rete, niente quote."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="finta", CLOUDFLARE_ACCOUNT_ID="finto", CLOUDFLARE_API_TOKEN="finta", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", MISTRAL_API_KEY="", OPENROUTER_API_KEY="", ANTHROPIC_API_KEY="", RENDER_EXTERNAL_URL="", SITE_URL="", JACK_PERSONALE="", PIANI_ASSEGNATI="lia:plus")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import asyncio
import json
import time

import httpx

from app import ai_router, codice, config, provider_ai, quote_ai, scelta_ai, storage, users

assert not config.SUPABASE_URL
ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


QWEN, OSS, OSS_CF = "qwen/qwen3.8-27b", "openai/gpt-oss-120b", "@cf/openai/gpt-oss-120b"


def messaggio(argomenti, nome="scrivi_file_progetto"):
    return {"role": "assistant", "content": None, "tool_calls": [{"id": "c1", "type": "function", "function": {
        "name": nome, "arguments": argomenti if isinstance(argomenti, str) else json.dumps(argomenti, ensure_ascii=False)}}]}


def rifiuta(servizio, modello, argomenti):
    try:
        provider_ai.controlla_testi(servizio, modello, messaggio(argomenti))
    except provider_ai.TestoTagliato:
        return True
    return False


# 1. La regola: solo i testi lunghi, solo di chi li taglia -----------------------------------------------------------
CAPITOLO = "è una riga del libro. " * 60
chk("il testo fermato a 1.008 caratteri non si usa", rifiuta("groq", QWEN, {"percorso": "a.py", "contenuto": CAPITOLO[:1008]}))
chk("…nemmeno in fondo alle sezioni di un documento", rifiuta("groq", QWEN, {"titolo": "Libro", "sezioni": [{"titolo": "Uno", "testo": "corto"}, {"testo": CAPITOLO[:1008]}]}))
chk("…anche se il servizio un domani tagliasse un po' piu' in la'", rifiuta("groq", QWEN, {"contenuto": CAPITOLO[:1200]}))
chk("un file corto va bene", not rifiuta("groq", QWEN, {"percorso": "a.py", "contenuto": CAPITOLO[:999]}))
chk("tanti testi corti vanno bene: il limite e' di ognuno", not rifiuta("groq", QWEN, {"sezioni": [{"testo": CAPITOLO[:900]}] * 5}))
chk("chi non taglia puo' scrivere quanto vuole", not rifiuta("groq", OSS, {"contenuto": CAPITOLO}) and not rifiuta("cloudflare", "@cf/qwen/qwen3.8-27b", {"contenuto": CAPITOLO}))
chk("argomenti gia' letti, vuoti o illeggibili non fanno cadere niente", not any(rifiuta("groq", QWEN, x) for x in ("", "{}", '{"contenuto": "a meta', "[1, 2]", "null", "3")))
provider_ai.controlla_testi("groq", QWEN, {"role": "assistant", "content": CAPITOLO})
chk("una risposta lunga scritta in chat non c'entra: li' non taglia", True)

# 2. Servizi finti: arriva la richiesta vera, risponde lui -----------------------------------------------------------
chiamate: list = []     # (modello, con strumenti)
occupate: dict = {}     # modello -> quante volte ancora dice «riprova»
DEL_GIORNO = {"error": {"message": "Rate limit reached for model on requests per day (RPD): Limit 100, Used 100. Please try again in 14m24s."}}
DEL_MINUTO = {"error": {"message": "Rate limit reached for model on tokens per minute (TPM): Limit 8000, Used 7000. Please try again in 1s."}}
minuto: set = set()     # chi e' pieno solo per questo minuto
scrive = lambda modello, corpo: None  # noqa: E731


def servizio(richiesta: httpx.Request) -> httpx.Response:
    if richiesta.method == "GET":
        nomi = [OSS_CF] if "cloudflare" in str(richiesta.url) else [QWEN, OSS]
        return httpx.Response(200, json={"data": [{"id": n} for n in nomi], "result": [{"name": n} for n in nomi]})
    corpo = json.loads(richiesta.content)
    modello = corpo["model"]
    chiamate.append((modello, bool(corpo.get("tools"))))
    if occupate.get(modello, 0) > 0:
        occupate[modello] -= 1
        return httpx.Response(429, json=DEL_MINUTO if modello in minuto else DEL_GIORNO, headers={"retry-after": "1"} if modello in minuto else {})
    m = scrive(modello, corpo)
    fine = "tool_calls" if m.get("tool_calls") else "stop"
    if not corpo.get("stream"):
        return httpx.Response(200, json={"choices": [{"message": m, "finish_reason": fine}]})
    pezzi = [{"delta": {"content": m["content"]}}] if m.get("content") else []
    for i, c in enumerate(m.get("tool_calls") or []):
        a = c["function"]["arguments"]
        pezzi += [{"delta": {"tool_calls": [{"index": i, "id": c["id"], "function": {"name": c["function"]["name"], "arguments": a[:40]}}]}},
                  {"delta": {"tool_calls": [{"index": i, "function": {"arguments": a[40:]}}]}}]
    righe = [json.dumps({"choices": [p]}) for p in [*pezzi, {"delta": {}, "finish_reason": fine}]]
    return httpx.Response(200, content="".join(f"data: {r}\n\n" for r in [*righe, "[DONE]"]).encode(), headers={"content-type": "text/event-stream"})


class ClienteFinto(httpx.AsyncClient):
    def __init__(self, *a, **k):
        super().__init__(*a, **{**k, "transport": httpx.MockTransport(servizio)})
httpx.AsyncClient = ClienteFinto


async def uguale(stato, testo):
    return testo
ai_router._secondo_parere = uguale
users.registra("lia", "lia@prova.it", "UnaPasswordLunga5", confermata=True)
BUONO = "".join(f"def funzione_{i}():\n    return {i}\n\n\n" for i in range(45))
INTERO = "".join(f"def nuova_{i}():\n    return {i}\n\n\n" for i in range(60))
FINE = "Ho riscritto rubrica.py."


def che_scrive(modello, corpo):
    """Dopo lo strumento racconta; se no scrive il file: intero, o fermo a 1.008 caratteri se e' quella che taglia."""
    if corpo["messages"][-1]["role"] == "tool" or not corpo.get("tools"):
        return {"role": "assistant", "content": FINE}
    m = messaggio({"percorso": "rubrica.py", "contenuto": INTERO[:1008] if modello == QWEN else INTERO})
    return {**m, "content": "Ecco, lo sistemo." if modello == QWEN else None}


def in_code(frase, a_pezzi, **pieni):
    """Una richiesta intera di Jack Code. pieni: chi e' occupata, e quante volte. Ritorna (risposta o errore, file, eventi)."""
    chiamate.clear(); occupate.clear(); occupate.update({{"oss": OSS, "cf": OSS_CF, "qwen": QWEN}[n]: v for n, v in pieni.items()})
    quote_ai.azzera(); ai_router._RIPOSA.clear(); ai_router._LENTE.clear()
    progetto = storage.crea_progetto("lia", "Rubrica", "", "codice")["id"]
    codice.scrivi("lia", progetto, "rubrica.py", BUONO)
    eventi: list = []

    async def fai():
        segno = ai_router._EVENTI.set((lambda tipo, dato="": eventi.append((tipo, dato))) if a_pezzi else None)
        try:
            return (await ai_router.chat_completion([], frase, username="lia", progetto_codice=progetto))["reply"]
        except ai_router.AIRouterError as exc:
            return exc
        finally:
            ai_router._EVENTI.reset(segno)
    esito = asyncio.run(fai())
    return esito, codice.leggi("lia", progetto, "rubrica.py"), eventi


# 3. Jack Code intero -----------------------------------------------------------------------------------------------
RISCRIVI = "Riscrivi rubrica.py più ordinato"
SEMPRE = 99
for a_pezzi in (False, True):
    come = "a pezzi" if a_pezzi else "in un colpo solo"
    scrive = che_scrive
    esito, file, _ = in_code(RISCRIVI, a_pezzi)
    chk(f"{come}: se la riserva buona e' libera scrive lei, chi taglia non si chiama nemmeno", INTERO in file and {m for m, _ in chiamate} == {OSS}, chiamate)

    esito, file, eventi = in_code(RISCRIVI, a_pezzi, oss=SEMPRE)
    chi = [m for m, _ in chiamate]
    chk(f"{come}: il file a meta' non si scrive, lo fa intero un'altra", INTERO in file and chi[:3] == [OSS, QWEN, OSS_CF], (chi, len(file)))
    chk(f"{come}: chi l'ha tagliato si chiama una volta sola", chi.count(QWEN) == 1, chi)
    chk(f"{come}: e alla fine Jack racconta com'e' andata", isinstance(esito, str) and FINE in esito, esito)
    if a_pezzi:
        visto = ""
        for tipo, dato in eventi:
            visto = "" if tipo == "reset" else visto + dato if tipo == "testo" else visto
        chk("quello che aveva gia' cominciato a scrivere sparisce dallo schermo", "Ecco, lo sistemo." not in visto, visto)

    esito, file, _ = in_code(RISCRIVI, a_pezzi, oss=SEMPRE, cf=SEMPRE)
    chk(f"{come}: se non c'e' nessun'altra il file buono resta com'era", BUONO in file and "nuova_" not in file and isinstance(esito, Exception), (esito, len(file)))
    chk(f"{come}: e a chi taglia non si richiede, nemmeno senza strumenti", [x for x in chiamate if x[0] == QWEN] == [(QWEN, True)], chiamate)

    scrive = lambda modello, corpo: che_scrive(OSS, {**corpo, "tools": None}) if corpo["messages"][-1]["role"] == "tool" else messaggio({"percorso": "rubrica.py", "vecchio": "return 44\n", "nuovo": "return 4400\n"}, "modifica_file_progetto")  # noqa: E731
    esito, file, _ = in_code("Cambia l'ultima funzione: deve dare 4400", a_pezzi, oss=SEMPRE, cf=SEMPRE)
    chk(f"{come}: una modifica corta la fa anche lei", "return 4400" in file and "return 43" in file, (esito, chiamate))

# La buona e' piena solo per questo minuto: si aspetta il suo posto invece di tenersi il file a meta'.
scrive = che_scrive
minuto.add(OSS)
inizio = time.monotonic()
esito, file, _ = in_code(RISCRIVI, True, oss=1, cf=SEMPRE)
chk("piena solo per un momento: Jack aspetta il suo posto e il file esce intero", INTERO in file and [m for m, _ in chiamate].count(QWEN) == 1, (esito, chiamate, round(time.monotonic() - inizio, 1)))
minuto.clear()

# 4. Le chat normali: la fila delle AI scelte per l'argomento ---------------------------------------------------------
PASSO = scelta_ai.Passo("qwen", "groq", QWEN, scelta_ai.SPENTO)
GROQ = next(p for p in provider_ai.PROVIDERS if p.id == "groq")
DOCUMENTO = [{"type": "function", "function": {"name": "crea_file", "description": "x", "parameters": {"type": "object", "properties": {}}}}]
scrive = lambda modello, corpo: messaggio({"titolo": "Castelli", "sezioni": [{"testo": CAPITOLO[:1008]}]}, "crea_file")  # noqa: E731


async def in_chat(a_pezzi):
    ai_router.fissa_modello()
    segno = ai_router._EVENTI.set((lambda *a: None) if a_pezzi else None)
    try:
        prima = ai_router._taglierebbe("groq", QWEN, DOCUMENTO)
        esito = await ai_router._prova_passo(PASSO, GROQ, [{"role": "user", "content": "una relazione sui castelli"}], DOCUMENTO)
        dopo = ai_router._taglierebbe("groq", QWEN, DOCUMENTO), ai_router._taglierebbe("groq", QWEN, None), ai_router._taglierebbe("groq", OSS, DOCUMENTO)
        ai_router.fissa_modello()
        return esito, prima, dopo, ai_router._taglierebbe("groq", QWEN, DOCUMENTO)
    finally:
        ai_router._EVENTI.reset(segno)
for a_pezzi in (False, True):
    quote_ai.azzera(); ai_router._RIPOSA.clear()
    esito, prima, dopo, altra = asyncio.run(in_chat(a_pezzi))
    chk(f"in chat {'a pezzi' if a_pezzi else 'in un colpo solo'}: il documento a meta' non si usa e tocca alla prossima", esito is None and not prima, esito)
    chk("…in questa richiesta non le si richiede uno strumento, ma puo' ancora parlare", dopo == (True, False, False), dopo)
    chk("…e la richiesta dopo ricomincia da capo", not altra)

# 5. La gara delle chat normali: chi taglia comincia per prima e ferma le altre; poi tocca lo stesso a loro ---------------------
CF = scelta_ai.Passo("oss", "cloudflare", OSS_CF, scelta_ai.SPENTO)
scrive = lambda modello, corpo: messaggio({"titolo": "Castelli", "sezioni": [{"testo": CAPITOLO[:1008] if modello == QWEN else CAPITOLO}]}, "crea_file")  # noqa: E731


async def in_gara(a_pezzi):
    ai_router.fissa_modello()
    segno = ai_router._EVENTI.set((lambda *a: None) if a_pezzi else None)
    try:
        r = await ai_router._chiama_con_riserve([{"role": "user", "content": "una relazione sui castelli in Word"}], ai_router.MODELLO_GENERICO, DOCUMENTO)
        return json.loads(r["choices"][0]["message"]["tool_calls"][0]["function"]["arguments"])["sezioni"][0]["testo"]
    except ai_router.AIRouterError as exc:
        return exc
    finally:
        ai_router._EVENTI.reset(segno)
vera_scaletta, ai_router._la_scaletta = ai_router._la_scaletta, lambda *a, **k: [PASSO, CF]
ai_router.ATTESA_POSTO = 0
for a_pezzi in (False, True):
    for sola in (False, True):
        chiamate.clear(); occupate.clear(); quote_ai.azzera(); ai_router._RIPOSA.clear(); ai_router._LENTE.clear()
        occupate.update({OSS: SEMPRE, OSS_CF: SEMPRE} if sola else {})
        testo = asyncio.run(in_gara(a_pezzi))
        chi, come = [m for m, _ in chiamate], "a pezzi" if a_pezzi else "in un colpo solo"
        if sola:
            chk(f"in chat {come}: se le altre sono finite Jack lo dice, non consegna il documento a meta'", isinstance(testo, Exception) and chi.count(QWEN) == 1, (testo, chi))
        else:
            chk(f"in chat {come}: il documento arriva intero dalla seconda", testo == CAPITOLO and chi == [QWEN, OSS_CF], (chi, str(testo)[:80]))
ai_router._la_scaletta = vera_scaletta

print("\ntutto ok" if ok else "\nQualcosa non va")
sys.exit(0 if ok else 1)
