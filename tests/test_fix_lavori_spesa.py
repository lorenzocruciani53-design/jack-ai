"""Lavori in sottofondo: se il tempo scade (di una parte, di tutto il lavoro, di chi unisce i risultati) o l'utente
preme «Ferma» mentre il modello a pagamento sta scrivendo, quello che ha gia' letto e scritto si paga lo stesso, va
sotto «Lavori in sottofondo» e conta nel tetto del mese: l'interruzione di lavori.py arriva fino a
provider_claude, che la addebita. Le parti passano dal codice vero di ai_router.chat_completion: di finto c'e' solo
il flusso del modello, che comincia a scrivere e non finisce mai. Nessuna chiamata vera (la rete e' chiusa)."""
import asyncio, os, pathlib, sys, tempfile, time, types
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test scriverebbe nel database vero.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GEMINI_API_KEY="", GOOGLE_API_KEY="", NVIDIA_API_KEY="",
                  NVIDIA_NIM_API_KEY="", CLOUDFLARE_API_TOKEN="", CLOUDFLARE_ACCOUNT_ID="", VAPID_PRIVATE_KEY_PEM="",
                  VAPID_PUBLIC_KEY="", ANTHROPIC_API_KEY="finta", CLAUDE_TETTO_MESE="1000")
import anthropic  # noqa: F401 - caricato qui: il tempo che ci mette non deve contare nelle scadenze del test
import httpx
from app import ai_router, config, crediti, lavori, preferenze, provider_claude, storage, users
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


# La rete e' chiusa: se qualcosa provasse a uscire, il test lo dice (e non parte nessuna chiamata vera).
in_rete: list[str] = []


async def _chiusa(self, request, *a, **k):
    in_rete.append(str(request.url))
    raise httpx.ConnectError("rete chiusa nel test")


def _chiusa_anche(self, request, *a, **k):
    in_rete.append(str(request.url))
    raise httpx.ConnectError("rete chiusa nel test")

httpx.AsyncClient.send = _chiusa
httpx.Client.send = _chiusa_anche


class FlussoFinto:
    """Il modello a pagamento: legge una domanda lunga, comincia a scrivere e non finisce mai."""
    partiti = 0
    pezzi = 0

    async def __aenter__(self):
        FlussoFinto.partiti += 1
        return self

    async def __aexit__(self, *a):
        return False

    @property
    def current_message_snapshot(self):
        return types.SimpleNamespace(usage=types.SimpleNamespace(
            input_tokens=20_000, output_tokens=1, cache_read_input_tokens=0, cache_creation_input_tokens=0))

    def __aiter__(self):
        return self._eventi()

    async def _eventi(self):
        while True:
            FlussoFinto.pezzi += 1
            yield types.SimpleNamespace(type="text", text="parola " * 5)
            await asyncio.sleep(0.01)

    async def get_final_message(self):
        raise AssertionError("non ci deve arrivare: viene fermato prima")

provider_claude._ottieni_client = lambda: types.SimpleNamespace(
    beta=types.SimpleNamespace(messages=types.SimpleNamespace(stream=lambda **p: FlussoFinto())))
lavori.push.manda = lambda *a, **k: 0

UTENTI = ("pina", "rita", "lena", "dora")
for nome in UTENTI:
    users.registra(nome, f"{nome}@esempio.it", "password-123", confermata=True)  # parte con la prova di Plus


def conto(nome):
    s = preferenze.interni(nome).get("_crediti") or {}
    return int(s.get("settimana_usati") or 0), int((s.get("per_tipo") or {}).get("lavoro") or 0)


def spesa_mese():
    return provider_claude._da_salvare["dollari"] + provider_claude._spesa["dollari"]


def in_chat(conv):
    return [m["content"] for m in storage.messaggi(conv, limit=200) if m["role"] == "assistant"]


def lavoro_di(utente, stato):
    return next((v for v in lavori._LAVORI.values() if v["username"] == utente and v["stato"] == stato), None)


async def aspetta(condizione, secondi=15.0):
    fine = time.monotonic() + secondi
    while time.monotonic() < fine:
        if condizione():
            return True
        await asyncio.sleep(0.02)
    return bool(condizione())


async def senza_piano(messages):
    raise RuntimeError("niente piano: tutto in una parte")


async def prova(nome, etichetta, stato_finale, dopo_la_partenza=None):
    """Fa partire un lavoro di una parte sola (dal codice vero della chat), aspetta che si chiuda e guarda i conti."""
    conv = storage.crea_conversazione(nome)["id"]
    prima, prima_mese, partiti, pezzi = conto(nome), spesa_mese(), FlussoFinto.partiti, FlussoFinto.pezzi
    lav = lavori.avvia(nome, "Fammi una ricerca completa sugli aspirapolvere senza filo", conv)
    scriveva = await aspetta(lambda: FlussoFinto.partiti > partiti and FlussoFinto.pezzi > pezzi + 20)
    ver(scriveva and lavoro_di(nome, "in_corso") is not None, f"{etichetta}: il modello a pagamento stava scrivendo",
        FlussoFinto.partiti - partiti, lavori._LAVORI.get(lav["id"]))
    if dopo_la_partenza:
        dopo_la_partenza(lav)
    chiuso = await aspetta(lambda: lavoro_di(nome, stato_finale) is not None)
    await aspetta(lambda: not provider_claude._ADDEBITI_IN_CORSO and lav["id"] not in lavori._TASK)
    dopo = conto(nome)
    tolti, ai_lavori = dopo[0] - prima[0], dopo[1] - prima[1]
    ver(chiuso, f"{etichetta}: il lavoro si chiude", lavori._LAVORI.get(lav["id"]))
    ver(tolti >= 1, f"{etichetta}: i crediti di quello che ha letto e scritto vengono tolti (prima: niente)", tolti)
    ver(ai_lavori == tolti, f"{etichetta}: e vanno sotto «Lavori in sottofondo»", tolti, ai_lavori)
    ver(spesa_mese() > prima_mese, f"{etichetta}: la spesa entra nel tetto del mese", prima_mese, spesa_mese())
    ver(not crediti._IN_VOLO.get(nome), f"{etichetta}: i crediti impegnati vengono liberati", crediti._IN_VOLO)
    return conv


async def main_test():
    veri = (lavori._testo, lavori.DURATA_PARTE, lavori.DURATA_MASSIMA, lavori.TEMPO_SINTESI, lavori.TEMPO_VERIFICA)

    # ---------------------------------------------------------------- 1. scade il tempo di una parte
    lavori._testo = senza_piano
    lavori.DURATA_PARTE = 5.0
    conv = await prova("pina", "parte scaduta", "fallito")
    ver(any("non ero ancora arrivato in fondo" in m for m in in_chat(conv)), "parte scaduta: in chat si dice che era troppo lungo",
        in_chat(conv))

    # ---------------------------------------------------------------- 2. scade il tempo di tutto il lavoro
    lavori.DURATA_PARTE, lavori.DURATA_MASSIMA = 600, 3.0
    conv = await prova("rita", "tempo massimo", "fallito")
    ver(any("Lavoro non finito" in m and "tempo massimo" in m for m in in_chat(conv)), "tempo massimo: in chat c'e' scritto chiaro",
        in_chat(conv))
    lavori.DURATA_MASSIMA = veri[2]

    # ---------------------------------------------------------------- 3. l'utente preme «Ferma»
    conv = await prova("lena", "Ferma", "fermato", lambda lav: ver(lavori.ferma("lena", lav["id"]), "Ferma: il lavoro si ferma"))
    ver(any(m.startswith("⏹") for m in in_chat(conv)), "Ferma: in chat resta scritto che e' stato fermato", in_chat(conv))
    lavori.DURATA_PARTE = veri[1]

    # ---------------------------------------------------------------- 4. scade chi unisce e ricontrolla i risultati
    # Nessun servizio gratuito risponde: a unire e ricontrollare arriva il modello a pagamento (ultima riserva), e il
    # lavoro e' partito fuori da una chat (come dopo un riavvio): chi paga lo deve sapere il lavoro stesso.
    async def due_parti(lav):
        return [{"titolo": n, "compito": f"studia {n}", "stato": "attesa"} for n in ("Alfa", "Beta")]

    async def chat_finta(history, user_message, **altro):
        return {"reply": "RISULTATO di " + user_message.split("COMPITO:\n", 1)[1]}

    vero_organizza, vera_chat = lavori._organizza, ai_router.chat_completion
    lavori._testo, lavori._organizza, ai_router.chat_completion = veri[0], due_parti, chat_finta
    lavori.TEMPO_SINTESI, lavori.TEMPO_VERIFICA = 3.0, 1.5
    try:
        conv = storage.crea_conversazione("dora")["id"]
        prima, prima_mese, partiti = conto("dora"), spesa_mese(), FlussoFinto.partiti
        lav = lavori.avvia("dora", "Confronta due aspirapolvere", conv)
        ver(await aspetta(lambda: lavoro_di("dora", "fatto") is not None), "unione scaduta: il lavoro arriva in fondo lo stesso",
            lavori._LAVORI.get(lav["id"]))
        await aspetta(lambda: not provider_claude._ADDEBITI_IN_CORSO)
    finally:
        lavori._organizza, ai_router.chat_completion = vero_organizza, vera_chat
        lavori.TEMPO_SINTESI, lavori.TEMPO_VERIFICA = veri[3], veri[4]
    dopo = conto("dora")
    ver(FlussoFinto.partiti - partiti == 2, "unione scaduta: il modello a pagamento e' stato interrotto due volte (unire, ricontrollare)",
        FlussoFinto.partiti - partiti)
    ver(dopo[0] - prima[0] >= 2 and dopo[1] - prima[1] == dopo[0] - prima[0],
        "unione scaduta: tutte e due le volte i crediti vengono tolti, sotto «Lavori in sottofondo»", prima, dopo)
    ver(spesa_mese() > prima_mese and not crediti._IN_VOLO.get("dora"), "unione scaduta: la spesa entra nel tetto del mese")
    finale = next((m for m in in_chat(conv) if "Lavoro finito" in m), "")
    ver("RISULTATO di studia Alfa" in finale and "RISULTATO di studia Beta" in finale,
        "unione scaduta: in chat arrivano comunque i risultati delle parti", in_chat(conv))

    ver(not in_rete, "nessuna richiesta e' uscita in rete", in_rete)

asyncio.run(main_test())
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
