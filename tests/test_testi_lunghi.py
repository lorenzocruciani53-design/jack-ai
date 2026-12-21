"""Testi lunghi (21/12): i modelli da un milione di token (Nemotron, GLM) leggono un file lungo a otto parti per volta
invece che una; una richiesta enorme non va a chi non la regge (Gemma) ma a GLM. Niente rete, niente quote vere."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", OPENROUTER_API_KEY="", ANTHROPIC_API_KEY="", JACK_PERSONALE="", JACK_SENZA_CORNICE="1")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import asyncio
import json

from app import ai_router, allegati, config, media, quote_ai

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


LIGHTNING, ULTRA, GLM = ai_router.MODELLO_GENERICO, ai_router.MODELLO_FORTE, "z-ai/glm-5.3:free"
GEMMA = "google/gemma-4-31b-it:free"
P = allegati.PARTE

# ---------------------------------------------------------------- leggi_parte: piu' parti di fila
LIBRO = "".join(f"[{i:03d}]" + "x" * (P - 5) for i in range(20))  # 20 parti esatte, ognuna col suo numero
veri_media = (media.indirizzi_in, media.proprietario_ok, media.leggi_testo)
media.indirizzi_in = lambda url: [url]
media.proprietario_ok = lambda url, user: True
media.leggi_testo = lambda url: LIBRO
try:
    uno = allegati.leggi_parte("u", "/media/libro.pdf", 1)
    chk("una parte (come prima)", uno.startswith("Parte 1 di 20 del file. Per continuare: parte=2.") and "[001]" not in uno, uno[:90])
    otto = allegati.leggi_parte("u", "/media/libro.pdf", 1, quante=8)
    chk("otto parti insieme", otto.startswith("Parti da 1 a 8 di 20 del file. Per continuare: parte=9."), otto[:90])
    chk("…con dentro esattamente le parti 1-8", "[000]" in otto and "[007]" in otto and "[008]" not in otto)
    fine = allegati.leggi_parte("u", "/media/libro.pdf", 17, quante=8)
    chk("verso la fine si ferma all'ultima", fine.startswith("Parti da 17 a 20 di 20 del file. È la fine del file."), fine[:90])
    chk("…e la contiene", "[019]" in fine and "[015]" not in fine)
    ultima = allegati.leggi_parte("u", "/media/libro.pdf", 20, quante=8)
    chk("l'ultima da sola", ultima.startswith("Parte 20 di 20 del file. È la fine del file."), ultima[:90])
    cerca = allegati.leggi_parte("u", "/media/libro.pdf", 1, "[012]", quante=8)
    chk("la ricerca resta per parti da 25.000 (numeri stabili)", "parte 13" in cerca, cerca[:120])
    # Tutto il libro, a otto per volta: tre letture, niente perso e niente ripetuto.
    letto, parte, letture = "", 1, 0
    while True:
        r = allegati.leggi_parte("u", "/media/libro.pdf", parte, quante=8)
        letture += 1
        letto += r.split("\n\n", 1)[1]
        if "parte=" not in r.split("\n", 1)[0]:
            break
        parte = int(r.split("parte=")[1].split(".")[0])
    chk("un libro di 500.000 caratteri in 3 letture invece di 20", letture == 3, letture)
    chk("…letto tutto, una volta sola", letto == LIBRO)
finally:
    media.indirizzi_in, media.proprietario_ok, media.leggi_testo = veri_media


# ---------------------------------------------------------------- chi regge cosa
def richiesta(caratteri):
    return [{"role": "user", "content": "x" * caratteri}]
chk("richiesta normale: entra in tutti", all(ai_router._entra(m, richiesta(20_000), None) for m in (LIGHTNING, GEMMA, GLM)))
chk("un libro (1,5 milioni di caratteri): Gemma no", not ai_router._entra(GEMMA, richiesta(1_500_000), None))
chk("…Nemotron e GLM si'", ai_router._entra(LIGHTNING, richiesta(1_500_000), None) and ai_router._entra(GLM, richiesta(1_500_000), None))
chk("modello sconosciuto: si prova", ai_router._entra("altro/modello", richiesta(9_000_000), None))

chiamati: list = []
pieni: set = set()


async def openrouter_finto(messages, model, tools):
    chiamati.append(model)
    if model in pieni:
        raise ai_router.AIRouterError("troppe richieste al minuto", puo_cambiare_modello=True)
    return {"choices": [{"message": {"role": "assistant", "content": "ok"}}]}
vero_modello = ai_router._chiama_modello
ai_router._chiama_modello = openrouter_finto
quote_ai.azzera()
try:
    pieni.update({LIGHTNING, ULTRA})
    chiamati.clear()
    asyncio.run(ai_router._chiama_openrouter(richiesta(1_500_000), LIGHTNING, None))
    chk("libro e Nemotron pieno: risponde GLM", chiamati[-1] == GLM, chiamati)
    chk("…senza perdere tempo con Gemma, che non lo regge", not any("gemma" in m for m in chiamati), chiamati)
    chiamati.clear()
    asyncio.run(ai_router._chiama_openrouter(richiesta(10_000), LIGHTNING, None))
    chk("domanda corta e Nemotron pieno: l'ordine di sempre (Gemma prima di GLM)", chiamati[2] == GEMMA, chiamati)
    pieni.clear()
finally:
    ai_router._chiama_modello = vero_modello


# ---------------------------------------------------------------- quante parti per volta
config_vera = config.OPENROUTER_API_KEY
config.OPENROUTER_API_KEY = "finta"
ai_router._openrouter_fermo_fino = 0
try:
    async def parti(fisso, stato):
        segno = ai_router._MODELLO_FISSO.set(fisso)
        try:
            return ai_router._parti_insieme(stato)
        finally:
            ai_router._MODELLO_FISSO.reset(segno)
    corto = {"model": LIGHTNING, "messages": richiesta(5_000), "tools": None}
    chk("risponde Nemotron: 8 parti per volta", asyncio.run(parti({LIGHTNING: ("openrouter", LIGHTNING)}, corto)) == 8)
    chk("non ha ancora risposto nessuno (Nemotron di solito): 8", asyncio.run(parti({}, corto)) == 8)
    chk("risponde GLM: 8", asyncio.run(parti({LIGHTNING: ("openrouter", GLM)}, corto)) == 8)
    chk("risponde Gemma (un quarto): una per volta",
        asyncio.run(parti({LIGHTNING: ("openrouter", GEMMA)}, corto)) == 1)
    chk("risponde una riserva (Groq): una per volta",
        asyncio.run(parti({LIGHTNING: ("groq", "qwen/qwen3.8-27b")}, corto)) == 1)
    chk("modello a pagamento: una per volta (come prima)", asyncio.run(parti({}, {**corto, "model": "claude"})) == 1)
    pieno = {**corto, "messages": richiesta(2_300_000)}
    chk("richiesta gia' quasi piena: meno parti", asyncio.run(parti({}, pieno)) == 4)
    chk("piena del tutto: una", asyncio.run(parti({}, {**corto, "messages": richiesta(2_500_000)})) == 1)
    # Dalla revisione (21/12): il modello di stato appena cambiato, il gemello NVIDIA, la quota finita.
    chk("modello appena passato al forte: conta chi ha risposto per ultimo",
        asyncio.run(parti({LIGHTNING: ("groq", "qwen/qwen3.8-27b"), "_ultimo": ("groq", "qwen/qwen3.8-27b")},
                          {**corto, "model": ULTRA})) == 1)
    chk("ha risposto il gemello su NVIDIA (non si sa quanto regge): una per volta",
        asyncio.run(parti({LIGHTNING: ("nvidia_nim", LIGHTNING)}, corto)) == 1)
    quote_ai.riposa("openrouter", LIGHTNING, 600, "prova")
    chk("quota di Nemotron finita su OpenRouter: una per volta",
        asyncio.run(parti({LIGHTNING: ("openrouter", LIGHTNING)}, corto)) == 1)
    quote_ai.azzera()
    grandi = [{"role": "system", "content": "s"}, {"role": "tool", "tool_call_id": "1", "content": "y" * 200_000},
              {"role": "tool", "tool_call_id": "2", "content": "corto"}]
    accorciati = ai_router._accorcia_per_riserve(grandi)
    chk("alle riserve i risultati lunghi arrivano accorciati a una parte",
        len(accorciati[1]["content"]) < P + 400 and "rileggilo a pezzi" in accorciati[1]["content"])
    chk("…quelli corti e le istruzioni restano uguali", accorciati[0] == grandi[0] and accorciati[2] == grandi[2])
    chk("…e i messaggi veri non si toccano", len(grandi[1]["content"]) == 200_000)
    ai_router._openrouter_fermo_fino = __import__("time").monotonic() + 600
    chk("OpenRouter fermo: una per volta (risponderanno le riserve)", asyncio.run(parti({}, corto)) == 1)
    ai_router._openrouter_fermo_fino = 0

    # ------------------------------------------------------------ una chat vera: il modello legge il libro
    usate: list = []
    vero_leggi = allegati.leggi_parte

    def leggi_finto(user, url, parte=1, cerca="", quante=1):
        usate.append((url, parte, quante))
        return f"Parti da {parte} a {parte + quante - 1} di 20 del file. Per continuare: parte={parte + quante}.\n\ntesto"
    turni = iter([{"content": None, "tool_calls": [{"id": "c1", "type": "function", "function": {
                     "name": "leggi_allegato", "arguments": json.dumps({"file": "/media/libro.pdf", "parte": 2})}}]},
                  {"content": "Il libro parla di un viaggio."}])

    async def modello_finto(messages, model, tools):
        return {"choices": [{"message": {"role": "assistant", **next(turni, {"content": "Il libro parla di un viaggio."})}}]}
    vero_parere = ai_router._secondo_parere

    async def nessun_parere(stato, content):
        return content
    ai_router._chiama_modello, allegati.leggi_parte, ai_router._secondo_parere = modello_finto, leggi_finto, nessun_parere
    try:
        storia = [{"role": "user", "content": "ecco il libro ![libro.pdf](/media/libro.pdf)"},
                  {"role": "assistant", "content": "L'ho ricevuto: e' lungo, ne ho letto l'inizio."}]
        esito = asyncio.run(ai_router.chat_completion(storia, "riassumimi tutto il libro", username="testi_lunghi"))
    finally:
        ai_router._chiama_modello, allegati.leggi_parte, ai_router._secondo_parere = vero_modello, vero_leggi, vero_parere
    chk("chat: Jack legge il libro con leggi_allegato", usate and usate[0][:2] == ("/media/libro.pdf", 2), usate)
    chk("chat: e ne riceve 8 parti per volta", usate and usate[0][2] == 8, usate)
    chk("chat: la risposta arriva", "viaggio" in esito.get("reply", ""), esito)
finally:
    config.OPENROUTER_API_KEY = config_vera

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
