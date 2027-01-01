"""Correzioni al «cervello» di Jack, soldi e riservatezza: Stop a meta' risposta addebitato, dati riservati protetti
anche nei messaggi dopo, niente modello a pagamento per le chiamate di servizio, allegato non scambiato per la domanda,
foto con riassunto, risposta delle riserve che non sparisce, credito restituito. Nessuna chiamata vera."""
import asyncio, os, pathlib, sys, tempfile, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test scriverebbe nel database vero.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GEMINI_API_KEY="", GOOGLE_API_KEY="", NVIDIA_API_KEY="",
                  CLOUDFLARE_API_TOKEN="", CLOUDFLARE_ACCOUNT_ID="", ANTHROPIC_API_KEY="finta", CLAUDE_TETTO_MESE="1000")
from app import ai_router, config, crediti, preferenze, provider_ai, provider_claude, riassunto_chat, storage, titolo_chat, users
import in_prova; in_prova.account_registrati()  # chi si registra qui ha ancora la prova di Plus in corso  # noqa: E402,E702
from app import pagamenti as _pagamenti
_pagamenti.vendita_aperta = lambda: True  # qui si prova l'uso pieno di Plus: la prova prima che si venda e' in test_prova_stretta.py
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"
config.ANTHROPIC_API_KEY = "finta"
config.OPENROUTER_API_KEY = ""

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


for nome in ("pina", "rita", "lena", "dora"):
    users.registra(nome, f"{nome}@esempio.it", "password-123", confermata=True)  # parte con la prova di Plus


def usati(nome):
    return int((preferenze.interni(nome).get("_crediti") or {}).get("settimana_usati") or 0)


# ------------------------------------------------------------------ 1. Stop a meta' risposta: si paga lo stesso
class FlussoFinto:
    """Un flusso del modello a pagamento che scrive piano: si puo' fermare a meta'."""

    def __init__(self, con_uso=True):
        self.con_uso = con_uso

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    @property
    def current_message_snapshot(self):
        if not self.con_uso:
            raise RuntimeError("ancora nessun dato")
        return types.SimpleNamespace(usage=types.SimpleNamespace(
            input_tokens=20_000, output_tokens=1, cache_read_input_tokens=0, cache_creation_input_tokens=0))

    def __aiter__(self):
        return self._eventi()

    async def _eventi(self):
        for _ in range(1000):
            yield types.SimpleNamespace(type="text", text="parola " * 50)
            await asyncio.sleep(0.01)

    async def get_final_message(self):
        raise AssertionError("non ci deve arrivare: viene fermato prima")


def cliente_finto(con_uso):
    flussi = types.SimpleNamespace(stream=lambda **p: FlussoFinto(con_uso))
    return lambda: types.SimpleNamespace(beta=types.SimpleNamespace(messages=flussi))


async def ferma_a_meta(nome, con_uso=True):
    provider_claude._ottieni_client = cliente_finto(con_uso)
    await crediti.inizia(nome)
    arrivato = []
    lavoro = asyncio.create_task(provider_claude.chiama([{"role": "user", "content": "scrivimi un tema"}],
                                                        su_testo=arrivato.append))
    for _ in range(300):  # si aspetta che abbia scritto abbastanza
        if len("".join(arrivato)) >= 9000:
            break
        await asyncio.sleep(0.01)
    lavoro.cancel()  # il pulsante Stop
    try:
        await lavoro
        return "finita", arrivato
    except asyncio.CancelledError:
        return "fermata", arrivato


prima_crediti, prima_spesa = usati("pina"), provider_claude._da_salvare["dollari"] + provider_claude._spesa["dollari"]
esito, arrivato = asyncio.run(ferma_a_meta("pina"))
dopo_spesa = provider_claude._da_salvare["dollari"] + provider_claude._spesa["dollari"]
ver(esito == "fermata" and arrivato, "Stop: la risposta si ferma davvero (l'interruzione prosegue)", esito)
ver(usati("pina") - prima_crediti >= 20, "Stop: i crediti di quello che ha letto e scritto vengono tolti",
    usati("pina") - prima_crediti)
ver(dopo_spesa > prima_spesa, "Stop: la spesa entra nel tetto del mese", prima_spesa, dopo_spesa)
ver(not crediti._IN_VOLO.get("pina"), "Stop: i crediti impegnati vengono liberati")

prima_crediti = usati("rita")
esito, arrivato = asyncio.run(ferma_a_meta("rita", con_uso=False))
ver(esito == "fermata" and usati("rita") - prima_crediti >= 1,
    "Stop prima dei dati d'uso: si addebita la stima del testo gia' scritto", usati("rita") - prima_crediti)
ver(provider_claude._costo_interrotta(FlussoFinto(con_uso=False), 0, False) == 0.0, "fermata prima di cominciare: niente addebito")


async def chiusa_di_forza():
    """Lo streaming chiuso senza annullamento (GeneratorExit): l'addebito parte da solo, senza attese."""
    await crediti.inizia("rita")
    prima = usati("rita")
    await provider_claude._addebita_fermata(FlussoFinto(), 3000, False, annullata=False)
    for _ in range(100):
        if not provider_claude._ADDEBITI_IN_CORSO:
            break
        await asyncio.sleep(0.02)
    return usati("rita") - prima

ver(asyncio.run(chiusa_di_forza()) >= 20, "chiusura forzata dello streaming: addebitata lo stesso")


# ------------------------------------------------------------------ 2. Dati riservati: il segno non si perde
conv = storage.crea_conversazione("lena")["id"]
storage.salva_messaggio(conv, "user", "leggi la mia posta")
storage.salva_messaggio(conv, "assistant", "La mail della banca dice che il saldo e' 1.234 euro.", None, {"riservato": True})
storage.salva_messaggio(conv, "user", "ok")
storage.salva_messaggio(conv, "assistant", "Dimmi pure.")
tutti = storage.messaggi_per_ai(conv)
storia, _lungo, _breve = riassunto_chat.prepara(tutti)
ver(ai_router._dati_riservati(storia), "messaggio dopo: la storia letta dal database resta riservata")
ver(not ai_router._dati_riservati(riassunto_chat.prepara([m for m in tutti if not m.get("riservato")])[0]),
    "una chat senza dati riservati non lo diventa")
# Il messaggio riservato e' finito dentro il riassunto: la storia che resta lo dice lo stesso.
lunghi = [{"role": "user" if i % 2 == 0 else "assistant", "content": f"messaggio {i}"} for i in range(40)]
lunghi[1]["riservato"] = True
copre = 30
lunghi[copre - 1]["riassunto"] = {"v": riassunto_chat.VERSIONE, "copre": copre, "ai_fino": copre, "testo": "Si e' letta la posta.",
                                  "impronta": riassunto_chat._impronta(lunghi[:copre])}
storia, lungo, _breve = riassunto_chat.prepara(lunghi)
ver(lungo and len(storia) == 10, "il riassunto c'e' e copre i messaggi vecchi", len(storia))
ver(ai_router._dati_riservati(storia) and riassunto_chat.riservata(lunghi), "riservato dentro il riassunto: la chat resta riservata")
senza = [{"role": "user", "content": f"m {i}"} for i in range(40)]
senza[0]["riservato"] = True
ver(ai_router._dati_riservati(riassunto_chat.prepara(senza)[0]), "riservato oltre il limite della storia: resta riservata")


# ------------------------------------------------------------------ strada vera: chat_completion con un modello finto
visti = []


# Una risposta che non e' una promessa: «Fatto.» senza strumenti ora viene rimandato a farlo (21/12).
async def modello_finto(messages, model, tools=None):
    visti.append({"model": model, "messages": messages, "riservato": ai_router._dati_riservati(messages)})
    return {"choices": [{"message": {"role": "assistant", "content": "Ecco la risposta."}}]}


async def claude_finto(messages, tools, veloce=False):
    visti.append({"model": "claude-veloce" if veloce else "claude", "messages": messages,
                  "riservato": ai_router._dati_riservati(messages)})
    return {"choices": [{"message": {"role": "assistant", "content": "Ecco la risposta."}}]}

vera_riserve, vero_claude = ai_router._chiama_con_riserve, ai_router._chiama_claude


async def chiedi(chi, testo, storia=(), **altro):
    visti.clear()
    ai_router._chiama_con_riserve, ai_router._chiama_claude = modello_finto, claude_finto
    try:
        return await ai_router.chat_completion(list(storia), testo, username=chi, **altro)
    finally:
        ai_router._chiama_con_riserve, ai_router._chiama_claude = vera_riserve, vero_claude

asyncio.run(chiedi("lena", "e poi cosa diceva?", [{"role": "user", "content": "ok"}], riservata=True))
ver(visti and all(v["riservato"] for v in visti), "chat con dati riservati nel riassunto: ogni chiamata resta protetta")
asyncio.run(chiedi("lena", "perché gli uccelli cantano al mattino?"))
ver(visti and not any(v["riservato"] for v in visti), "chat normale: nessun vincolo")


# ------------------------------------------------------------------ 4. L'allegato non e' la domanda
documento = "[Contenuto del file bilancio.pdf]\n" + ("Nel 2023 i ricavi sono stati 1.250.000 euro, i costi 980.000 euro, "
                                                     "quindi il margine e' del 21,6%? Confronta e spiega perche'. ") * 60
guardati = {"vigile": [], "modello": []}
vero_valuta, vero_scegli = ai_router.ragionamento.valuta, ai_router.scegli_modello
ai_router.ragionamento.valuta = lambda t: (guardati["vigile"].append(t), vero_valuta(t))[1]
ai_router.scegli_modello = lambda t: (guardati["modello"].append(t), vero_scegli(t))[1]
try:
    asyncio.run(chiedi("lena", "riassumi\n\n" + documento, domanda="riassumi"))
    con_domanda = [v["model"] for v in visti]
    ver(guardati["vigile"] and all(len(t) < 100 for t in guardati["vigile"]) and all(len(t) < 100 for t in guardati["modello"]),
        "con un allegato il vigile e la scelta del modello guardano la domanda scritta",
        [len(t) for t in guardati["vigile"] + guardati["modello"]])
    ver("claude" not in con_domanda, "«riassumi» con un PDF pieno di numeri non va piu' sul modello forte", con_domanda)
    ultimo = visti[0]["messages"][-1]["content"]
    ver(isinstance(ultimo, str) and "bilancio.pdf" in ultimo and "1.250.000" in ultimo, "il modello riceve tutto, file compreso")
    sistema = visti[0]["messages"][0]["content"]
    asyncio.run(chiedi("lena", "riassumi"))
    ver(len(sistema) <= len(visti[0]["messages"][0]["content"]) + 200,
        "le novita' scelte sono quelle della domanda, non del file", len(sistema), len(visti[0]["messages"][0]["content"]))
    guardati["vigile"].clear()
    asyncio.run(chiedi("lena", "\n\n" + documento, domanda=""))
    ver(guardati["vigile"] and all(t == ai_router._DOMANDA_SOLO_ALLEGATO for t in guardati["vigile"]),
        "solo un allegato, senza scrivere niente: vale come una richiesta normale")
    guardati["vigile"].clear()
    asyncio.run(chiedi("lena", "Perché gli uccelli cantano al mattino?"))
    ver(guardati["vigile"] and all(t == "Perché gli uccelli cantano al mattino?" for t in guardati["vigile"]),
        "senza allegati tutto come prima: si guarda il messaggio")
finally:
    ai_router.ragionamento.valuta, ai_router.scegli_modello = vero_valuta, vero_scegli


# ------------------------------------------------------------------ 5. Foto: riassunto e storia accorciata
FOTO = "data:image/png;base64,iVBORw0KGgo="
storia_lunga = [{"role": "user" if i % 2 == 0 else "assistant", "content": f"{i} " + "bla " * 1500} for i in range(30)]
asyncio.run(chiedi("lena", "cosa vedi in questa foto?", storia_lunga, image_data_url=FOTO,
                   riassunto_chat="\n\nRIASSUNTO-DELL-INIZIO: si parlava del viaggio a Parigi."))
ver(len(visti) == 1 and isinstance(visti[0]["messages"][-1]["content"], list), "la foto arriva al modello che vede")
ver("RIASSUNTO-DELL-INIZIO" in visti[0]["messages"][0]["content"], "foto in una chat lunga: il riassunto dell'inizio c'e'")
lunghezza = sum(len(m["content"]) for m in visti[0]["messages"][1:-1])
ver(lunghezza == sum(len(m["content"]) for m in ai_router.compatta_storia(storia_lunga)) < sum(len(m["content"]) for m in storia_lunga),
    "foto in una chat lunga: la storia viene accorciata", lunghezza)
ver(visti[0]["model"] == "claude-veloce", "foto: risponde lo stesso modello di prima", visti[0]["model"])


# ------------------------------------------------------------------ 3. Chiamate di servizio: mai il modello a pagamento
chiamato = []


async def claude_spia(messages, tools, veloce=False):
    chiamato.append(veloce)
    return {"choices": [{"message": {"role": "assistant", "content": "dal modello a pagamento"}}]}


async def servizi_fermi():
    """Nessun servizio gratuito configurato: l'ultima riserva sarebbe il modello a pagamento."""
    ai_router._chiama_claude = claude_spia
    domanda = [{"role": "user", "content": "x"}]
    try:
        await crediti.inizia("dora")  # ha un piano, con crediti
        chiamato.clear()
        testo = await ai_router.chiamata_di_servizio(domanda)
        ver(testo == "" and not chiamato, "chiamata di servizio coi gratuiti fermi: niente modello a pagamento", testo, chiamato)
        try:
            await ai_router._chiama_muta(domanda, ai_router.MODELLO_FORTE)
            ver(False, "controllo di servizio coi gratuiti fermi: errore, non il modello a pagamento")
        except ai_router.AIRouterError:
            ver(not chiamato, "controllo di servizio coi gratuiti fermi: errore, non il modello a pagamento")
        ver(await titolo_chat.genera(domanda) == "" and not chiamato, "titolo della chat: mai il modello a pagamento")
        esito = await ai_router._chiama_con_riserve(domanda, ai_router.MODELLO_FORTE, None)
        ver(chiamato == [False] and "pagamento" in esito["choices"][0]["message"]["content"],
            "risposta a chi paga coi gratuiti fermi: resta l'ultima riserva (non resta senza risposta)", chiamato)
    finally:
        ai_router._chiama_claude = vero_claude

asyncio.run(servizi_fermi())


async def permesso(nome):
    crediti._UTENTE.set(None)
    if nome:
        await crediti.inizia(nome)
    return crediti.claude_permesso(), provider_claude.disponibile()

ver(asyncio.run(permesso("")) == (False, False), "utente non noto: niente modello a pagamento")
ver(asyncio.run(permesso("banco_jack")) == (False, False), "banco di prova: niente modello a pagamento")
ver(crediti._chi("banco_jack").get("interno") is True, "il banco di prova resta interno (nessun conto)")
ver(asyncio.run(permesso("dora")) == (True, True), "chi ha un piano e crediti: si'")


# ------------------------------------------------------------------ 6. Riserve: la risposta non sparisce
async def con_riserva(risposta):
    eventi = []
    finto = provider_ai.Provider(id="groq", nome="Riserva", base_url="http://finto.invalid", chiave=lambda: "x")

    async def modelli(p):
        return ["openai/gpt-oss-120b"]

    async def chiama(provider, messages, model, tools, timeout=120, extra=None):
        return risposta

    ai_router._RISERVE_A_PEZZI = ()  # qui si prova la risposta intera della riserva (quella a pezzi: test_quote_ai)
    veri = (ai_router._servizi_di_riserva, provider_ai.modelli_disponibili, provider_ai.chiama)
    ai_router._servizi_di_riserva, provider_ai.modelli_disponibili, provider_ai.chiama = (lambda: [finto]), modelli, chiama
    segno = ai_router._EVENTI.set(lambda tipo, dato="": eventi.append(tipo))
    try:
        await ai_router._chiama_con_riserve([{"role": "user", "content": "ciao"}], ai_router.MODELLO_GENERICO, None)
    finally:
        ai_router._EVENTI.reset(segno)
        ai_router._servizi_di_riserva, provider_ai.modelli_disponibili, provider_ai.chiama = veri
    return eventi

eventi = asyncio.run(con_riserva({"choices": [{"message": {"role": "assistant", "content": "Ecco la risposta."}}]}))
ver("testo" in eventi and "reset" not in eventi[eventi.index("testo"):], "servizio di riserva: la risposta resta sullo schermo", eventi)
eventi = asyncio.run(con_riserva({"choices": [{"message": {"role": "assistant", "content": "Cerco…", "tool_calls": [
    {"id": "1", "type": "function", "function": {"name": "ricerca_web", "arguments": "{}"}}]}}]}))
ver(eventi[-2:] == ["testo", "reset"], "servizio di riserva con strumenti: il testo diventa un passaggio", eventi)


# ------------------------------------------------------------------ 7. Credito restituito
from app import lavagna, rotte_utente


async def lavagna_muta():
    async def niente(*a, **k):
        return ""

    async def corpo(request):
        return {"testo": "Un testo da cambiare.", "richiesta": "rendilo piu' corto"}

    veri = (rotte_utente._require_user, rotte_utente._corpo_json, lavagna.modifica)
    rotte_utente._require_user, rotte_utente._corpo_json, lavagna.modifica = (lambda r: "dora"), corpo, niente
    try:
        return await rotte_utente.api_lavagna_modifica(None)
    finally:
        rotte_utente._require_user, rotte_utente._corpo_json, lavagna.modifica = veri

prima = usati("dora")
risposta = asyncio.run(lavagna_muta())
ver(getattr(risposta, "status_code", 0) == 503 and usati("dora") == prima, "lavagna senza risposta: il credito torna", usati("dora") - prima)


def stato(nome):
    return dict(preferenze.interni(nome).get("_crediti") or {})

piano = crediti.piani.piano_di("dora")


def svuota_barre(dati):
    s = crediti._stato(dati, piano)
    s["batteria_usata"] = float(crediti.CREDITI[piano]["batteria"])
    s["extra"] = 5
    dati[crediti._CHIAVE] = s

preferenze.aggiorna_interni("dora", svuota_barre)
barre = stato("dora")["settimana_usati"]
try:
    crediti.prenota_messaggio("dora"); ver(False, "limite finito: ci si ferma")
except crediti.Esauriti:
    ver(stato("dora")["extra"] == 5 and stato("dora")["settimana_usati"] == barre, "limite finito: ci si ferma, il credito comprato non si tocca", stato("dora"))
crediti.prenota_messaggio("pina")
dopo_prenota = stato("pina")
crediti.restituisci_messaggio("pina")
ver(stato("pina")["settimana_usati"] == dopo_prenota["settimana_usati"] - 1 and stato("pina")["extra"] == dopo_prenota["extra"],
    "preso dal piano: torna sulle barre, come prima")


# ------------------------------------------------------------------ 8. Il nome della AI non va all'app
sorgente = (pathlib.Path(__file__).resolve().parents[1] / "app" / "rotte_chat.py").read_text(encoding="utf-8")
ver("segui_ai(" not in sorgente and '"ai":' not in sorgente, "il nome del modello non si salva piu' nei messaggi della chat")

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
