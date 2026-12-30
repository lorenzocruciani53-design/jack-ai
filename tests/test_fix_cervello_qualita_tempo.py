"""Il «cervello» di Jack, qualita': tetto di tempo per risposta (con i servizi lenti non si resta piu' sui puntini per
molti minuti: passati 3 minuti persi in tentativi a vuoto ci si ferma con un errore chiaro; una risposta che procede
non viene mai tagliata) e strumenti che non leggono piu' il database sul ciclo principale. Il tempo e' finto: nessuna
attesa vera, nessuna chiamata vera."""
import asyncio, contextvars, json, os, pathlib, sys, tempfile, threading, types
import time as tempo_vero
from datetime import datetime, timedelta
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test scriverebbe nel database vero.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GEMINI_API_KEY="", GOOGLE_API_KEY="", NVIDIA_API_KEY="",
                  NVIDIA_NIM_API_KEY="", CLOUDFLARE_API_TOKEN="", CLOUDFLARE_ACCOUNT_ID="", ANTHROPIC_API_KEY="",
                  POLLINATIONS_API_KEY="", BRAVE_API_KEY="", RESEND_API_KEY="", R2_ACCESS_KEY_ID="", R2_SECRET_ACCESS_KEY="",
                  VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="")
from app import ai_router, config, lavori, memoria, promemoria, provider_ai, push, scelta_ai, storage, users
import in_prova; in_prova.account_registrati()  # chi si registra qui ha ancora la prova di Plus in corso  # noqa: E402,E702
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


class Orologio:
    """Il tempo di ai_router, finto: va avanti solo quando un modello finto «ci mette» dei secondi."""

    def __init__(self):
        self.t = tempo_vero.monotonic()

    def monotonic(self):
        return self.t

    def avanza(self, secondi):
        self.t += secondi

    def __getattr__(self, nome):
        return getattr(tempo_vero, nome)


orologio = Orologio()
ai_router.time = orologio
config.OPENROUTER_API_KEY = "finta"
SEI_MODELLI = [ai_router.MODELLO_GENERICO, "b/due:free", "c/tre:free", "d/quattro:free", "e/cinque:free", "f/sei:free"]
ai_router.MODELLI_ALTERNATIVI = list(SEI_MODELLI)
LENTO = "Il servizio AI è lento in questo momento: riprova tra poco."
users.registra("tina", "tina@esempio.it", "password-123", confermata=True)

copione: list[tuple] = []   # cosa fa ogni tentativo: ("lento", secondi) oppure ("ok", secondi, messaggio)
tentativi: list[str] = []
limiti_visti: list[float] = []


async def modello_finto(messages, m, tools):
    tentativi.append(m)
    stato = ai_router._TEMPO.get()
    limiti_visti.append(stato.limite if stato else -1)
    passo = copione.pop(0) if copione else ("lento", 75)
    orologio.avanza(passo[1])
    if passo[0] == "lento":
        raise ai_router.AIRouterError(LENTO, puo_cambiare_modello=True)
    return {"choices": [{"message": passo[2]}]}


ai_router._chiama_modello = modello_finto


def con_strumento(nome, argomenti):
    return {"role": "assistant", "content": None, "tool_calls": [
        {"id": f"c{len(tentativi)}", "type": "function", "function": {"name": nome, "arguments": json.dumps(argomenti)}}]}


def finale(testo):
    return {"role": "assistant", "content": testo}


async def chiedi(testo, passi, **altro):
    """Una risposta di Jack col copione dato; ritorna (risposta o errore, tentativi fatti, secondi passati)."""
    copione[:] = passi
    tentativi.clear()
    limiti_visti.clear()
    partenza = orologio.t
    try:
        esito = await ai_router.chat_completion([], testo, username="tina", **altro)
    except ai_router.AIRouterError as exc:
        esito = exc
    return esito, list(tentativi), orologio.t - partenza


# ------------------------------------------------------------------ 1. Servizi lenti: ci si ferma dopo 3 minuti persi
esito, fatti, passati = asyncio.run(chiedi("ciao", []))  # ogni modello resta muto per 75 secondi
ver(isinstance(esito, ai_router.TempoScaduto), "servizi lenti: la risposta si ferma col tetto di tempo", repr(esito))
ver(str(esito) == LENTO and isinstance(esito, ai_router.AIRouterError), "l'errore e' chiaro (e la chat lo tratta come gli altri)", str(esito))
ver(not esito.puo_ripiegare_senza_tool and not esito.puo_cambiare_modello and not esito.puo_cambiare_servizio,
    "oltre il tetto non si riprova in nessun altro modo")
ver(len(fatti) == 3 and len(SEI_MODELLI) == 6, "3 tentativi da 75 secondi, non tutti e 6 i modelli (prima: 7 minuti e mezzo)", fatti)
ver(passati <= ai_router.TEMPO_PERSO_CHAT + ai_router.ATTESA_PRIMA_PAROLA, "l'attesa resta entro il tetto piu' un tentativo", passati)
ver(not any(n in str(esito) for n in ("Claude", "GPT", "Gemini", "Grok", "OpenRouter", "Nemotron")), "nessun nome di AI nell'errore")
ver(ai_router.TEMPO_PERSO_CHAT == 180, "in chat il tetto e' 3 minuti")

# ------------------------------------------------------------------ 2. Oltre il tetto non si provano nemmeno le riserve
riserva = types.SimpleNamespace(id="groq")
chiamate_riserva: list[str] = []


async def riserva_finta(provider, messages, scelto, con_strumenti, timeout=0, **altro):
    chiamate_riserva.append(scelto)
    return {"choices": [{"message": {"role": "assistant", "content": "risposta dalla riserva"}}]}


async def modelli_finti(provider):
    return ["x/uno", "x/due"]


veri = (ai_router._servizi_di_riserva, ai_router._modelli_per, provider_ai.chiama, provider_ai.modelli_disponibili)
scaletta_vera, scelta_ai.scaletta = scelta_ai.scaletta, lambda *a, **k: []  # le AI del campo tutte piene: tocca alla catena
ai_router._servizi_di_riserva = lambda: [riserva]
ai_router._modelli_per = lambda pid, modelli, categoria, quanti=2: ["x/uno", "x/due"]
provider_ai.chiama, provider_ai.modelli_disponibili = riserva_finta, modelli_finti
ai_router.MODELLI_ALTERNATIVI = SEI_MODELLI[:2]
try:
    esito, fatti, _ = asyncio.run(chiedi("ciao", [("lento", 100), ("lento", 100)]))
    ver(isinstance(esito, ai_router.TempoScaduto) and len(fatti) == 2 and not chiamate_riserva,
        "200 secondi persi: le riserve non partono, errore subito", repr(esito), fatti, chiamate_riserva)
    esito, fatti, _ = asyncio.run(chiedi("ciao", [("lento", 10), ("lento", 10)]))
    ver(isinstance(esito, dict) and esito["reply"] == "risposta dalla riserva" and len(chiamate_riserva) == 1,
        "20 secondi persi: la riserva risponde, come prima", repr(esito), chiamate_riserva)

    # Il tetto vale anche per le AI del campo, che si provano per prime (22/12/2026).
    async def riserva_lenta(provider, messages, scelto, con_strumenti, timeout=0, **altro):
        chiamate_riserva.append(scelto)
        orologio.avanza(100)
        raise ai_router.AIRouterError(LENTO)

    provider_ai.chiama = riserva_lenta
    scelta_ai.scaletta = lambda *a, **k: [scelta_ai.Passo("qwen", "groq", f"x/{n}", "spento") for n in ("a", "b", "c")]
    chiamate_riserva.clear()
    esito, fatti, _ = asyncio.run(chiedi("ciao", []))
    ver(isinstance(esito, ai_router.TempoScaduto) and chiamate_riserva == ["x/a", "x/b"] and not fatti,
        "anche le AI del campo si fermano al tetto: 200 secondi persi, la terza non parte", repr(esito), fatti, chiamate_riserva)
finally:
    scelta_ai.scaletta = scaletta_vera
    ai_router._servizi_di_riserva, ai_router._modelli_per, provider_ai.chiama, provider_ai.modelli_disponibili = veri
    ai_router.MODELLI_ALTERNATIVI = list(SEI_MODELLI)

# ------------------------------------------------------------------ 3. Una risposta che procede non viene tagliata
esito, fatti, passati = asyncio.run(chiedi("quanto fa 2+2 e che giorno e' oggi?", [
    ("ok", 400, con_strumento("calcola", {"espressione": "2+2"})),
    ("ok", 400, con_strumento("data_ora", {})),
    ("ok", 400, finale("Fa 4.")),
]))
ver(isinstance(esito, dict) and esito["reply"] == "Fa 4." and len(fatti) == 3 and passati >= 1199.9,  # 1199.9999 su Linux: i decimali
    "20 minuti di lavoro vero (3 giri che rispondono): nessun taglio", repr(esito), fatti, passati)

# ------------------------------------------------------------------ 4. Il tetto vale per tutta la risposta, non per giro
esito, fatti, _ = asyncio.run(chiedi("quanto fa 2+2? usa la calcolatrice", [
    ("lento", 100), ("ok", 1, con_strumento("calcola", {"espressione": "2+2"})),   # primo giro: 100 secondi persi
    ("lento", 100), ("ok", 1, finale("Fa 4.")),                                    # secondo giro: altri 100
]))
ver(isinstance(esito, ai_router.TempoScaduto) and len(fatti) == 3,
    "100 + 100 secondi persi in due giri della stessa risposta: ci si ferma", repr(esito), fatti)
uno, _, _ = asyncio.run(chiedi("ciao", [("lento", 100), ("ok", 1, finale("Ciao!"))]))
due, _, _ = asyncio.run(chiedi("ciao", [("lento", 100), ("ok", 1, finale("Ciao di nuovo!"))]))
ver(isinstance(uno, dict) and isinstance(due, dict) and due["reply"] == "Ciao di nuovo!",
    "due risposte diverse: ognuna ha il suo tetto", repr(uno), repr(due))

# ------------------------------------------------------------------ 5. Di piu' in Jack Code e nei lavori
# Una risposta qualsiasi che non sia una promessa: «Fatto.» senza strumenti ora viene rimandato a farlo (21/12).
persi_200 = [("lento", 100), ("lento", 100), ("ok", 1, finale("Ecco la pagina con l'orologio."))]
esito, _, _ = asyncio.run(chiedi("crea una pagina con un orologio", list(persi_200)))
ver(isinstance(esito, ai_router.TempoScaduto) and set(limiti_visti) == {ai_router.TEMPO_PERSO_CHAT},
    "chat: 200 secondi persi sono troppi", repr(esito), limiti_visti)
esito, _, _ = asyncio.run(chiedi("crea una pagina con un orologio", list(persi_200), progetto_codice="progetto-finto"))
ver(isinstance(esito, dict) and esito["reply"].startswith("Ecco la pagina") and set(limiti_visti) == {ai_router.TEMPO_PERSO_CODE},
    "Jack Code: con 200 secondi persi si va avanti (tetto piu' alto)", repr(esito), limiti_visti)


def tetto_nel_lavoro():
    ai_router._IN_LAVORO.set(True)
    return ai_router._tetto_di_tempo(False), ai_router._tetto_di_tempo(True)


ver(ai_router._tetto_di_tempo(False) == ai_router.TEMPO_PERSO_CHAT < ai_router._tetto_di_tempo(True) == ai_router.TEMPO_PERSO_CODE,
    "tetti: chat 3 minuti, Jack Code di piu'")
ver(contextvars.copy_context().run(tetto_nel_lavoro) == (ai_router.TEMPO_PERSO_LAVORO, ai_router.TEMPO_PERSO_LAVORO)
    and ai_router.TEMPO_PERSO_LAVORO > ai_router.TEMPO_PERSO_CODE, "tetti: nei lavori in sottofondo ancora di piu'")


# ------------------------------------------------------------------ 6. Chi non e' la risposta non viene fermato
async def tetto_finito():
    """Dentro una risposta che ha gia' perso troppo tempo: chi viene fermato e chi no."""
    stato = ai_router._TempoRisposta(10)
    stato.perso = 50
    segno = ai_router._TEMPO.set(stato)
    try:
        fermati = {}
        try:
            ai_router._apri_tentativi()
            fermati["risposta"] = False
        except ai_router.TempoScaduto:
            fermati["risposta"] = True
        servizio = ai_router._DI_SERVIZIO.set(True)  # titoli, riassunti, controlli: hanno i loro tempi
        try:
            ai_router._apri_tentativi()
            ai_router._altro_tentativo()
            fermati["servizio"] = False
        except ai_router.TempoScaduto:
            fermati["servizio"] = True
        finally:
            ai_router._DI_SERVIZIO.reset(servizio)

        async def figlio():  # un lavoro in sottofondo nato dalla risposta: copia il contesto, ma ha i suoi tempi
            ai_router._apri_tentativi()
            ai_router._altro_tentativo()
            return False

        try:
            fermati["figlio"] = await asyncio.create_task(figlio())
        except ai_router.TempoScaduto:
            fermati["figlio"] = True
        return fermati
    finally:
        ai_router._TEMPO.reset(segno)


fermati = asyncio.run(tetto_finito())
ver(fermati == {"risposta": True, "servizio": False, "figlio": False},
    "tetto finito: si ferma la risposta, non le chiamate di servizio ne' i lavori nati da li'", fermati)


async def dopo_la_risposta():
    """Finita (male) una risposta, lo stesso compito puo' chiamare ancora il modello: il tetto non gli resta addosso."""
    copione[:] = []
    try:
        await ai_router.chat_completion([], "ciao", username="tina")
        finita = "bene"
    except ai_router.TempoScaduto:
        finita = "tetto"
    resto = ai_router._TEMPO.get()
    copione[:] = [("lento", 500), ("ok", 1, finale("eccomi"))]
    data = await ai_router._chiama_con_riserve([{"role": "user", "content": "ciao"}], ai_router.MODELLO_GENERICO, None)
    return finita, resto, data["choices"][0]["message"]["content"]


finita, resto, testo = asyncio.run(dopo_la_risposta())
ver(finita == "tetto" and resto is None and testo == "eccomi",
    "il tetto finisce con la risposta: una chiamata fatta dopo non lo eredita", finita, resto, testo)
novita = " ".join(ai_router.NOVITA_E_LIMITI.split())
detto = (f"piu' di {ai_router.TEMPO_PERSO_CHAT // 60} minuti in tentativi a vuoto, {ai_router.TEMPO_PERSO_CODE // 60} in Jack Code "
         f"e {ai_router.TEMPO_PERSO_LAVORO // 60} nei lavori in sottofondo")
ver(detto in novita and "5 minuti in tutto" not in novita and f"{ai_router.DURATA_MASSIMA // 60} minuti per modello" in novita,
    "le novita' dicono i tempi veri (non piu' «5 minuti in tutto»)", detto)

# ------------------------------------------------------------------ 7. Gli strumenti non leggono il database sul ciclo
ai_router.time = tempo_vero
principale = threading.main_thread()
sul_ciclo: list[str] = []   # letture e scritture fatte sul ciclo principale: fermerebbero le risposte di tutti
fuori: list[str] = []
VERE: dict[str, object] = {}   # le funzioni vere, per le letture che fa il test stesso


def spia(modulo, nome):
    vera = VERE[f"{modulo.__name__.split('.')[-1]}.{nome}"] = getattr(modulo, nome)

    def spiata(*a, **k):
        (sul_ciclo if threading.current_thread() is principale else fuori).append(f"{modulo.__name__.split('.')[-1]}.{nome}")
        return vera(*a, **k)

    setattr(modulo, nome, spiata)


for modulo, nomi in ((memoria, ("elenca_fatti", "esiste_gia", "salva_fatto", "dimentica_fatto")), (storage, ("cerca_messaggi",)),
                     (promemoria, ("elenca", "crea", "elimina")), (push, ("sottoscrizioni_di",)), (lavori, ("e_gratis",))):
    for nome in nomi:
        spia(modulo, nome)

avviati: list[tuple] = []


def avvia_finto(username, richiesta, conv_id, titolo="", gratis=False):
    """Niente lavoro vero; pero' deve restare sul ciclo principale (crea un task)."""
    avviati.append((threading.current_thread() is principale, gratis))
    return {"id": "lav1", "titolo": titolo or richiesta}


lavori.avvia = avvia_finto
push.disponibile = lambda: True  # cosi' si guarda anche chi ha le notifiche
TUTTI = ("ricorda_informazione", "elenca_informazioni_salvate", "dimentica_informazione", "cerca_nelle_conversazioni_passate",
         "avvia_lavoro_in_sottofondo", "lavori_in_sottofondo", "crea_promemoria", "elenca_promemoria", "elimina_promemoria")


def usa(nome, argomenti, **altro):
    stato = {"messages": [], "username": "tina", "prefs": {"memoria": True}, "user_message": "", "nomi_attivi": set(TUTTI),
             "conv_id": "chat1", **altro}
    asyncio.run(ai_router._esegui_chiamata(stato, {"id": "s1", "function": {"name": nome, "arguments": json.dumps(argomenti)}}))
    return stato["messages"][-1]["content"]


k = ai_router._chiave_memoria("tina")
ver("salvato" in usa("ricorda_informazione", {"testo": "Ha una barca a vela"}), "ricorda: salva")
ver("già" in usa("ricorda_informazione", {"testo": "ha una barca a vela"}), "ricorda: niente doppioni")
ver("barca a vela" in usa("elenca_informazioni_salvate", {}, conv_protetta=True), "elenca i ricordi (anche della chat protetta)")
ver("Rimossi 1" in usa("dimentica_informazione", {"indizio": "barca"}), "dimentica")
ver("Nessun risultato" in usa("cerca_nelle_conversazioni_passate", {"query": "barca"}), "cerca nelle chat passate")
ver("Lavoro avviato" in usa("avvia_lavoro_in_sottofondo", {"richiesta": "prepara un riassunto", "titolo": "Riassunto"})
    and avviati == [(True, False)], "avvia un lavoro: il lavoro parte sul ciclo principale (crea un task)", avviati)
ver("Nessun lavoro" in usa("lavori_in_sottofondo", {}), "elenca i lavori")
domani = (datetime.now() + timedelta(days=1)).replace(microsecond=0).isoformat()
esito = usa("crea_promemoria", {"testo": "chiamare Luca", "quando": domani})
ver("Promemoria creato" in esito and "notifiche non sono attive" in esito, "crea un promemoria", esito)
ver("Promemoria creato" in usa("crea_promemoria", {"testo": "guarda il volo", "quando": domani, "avvisa_se": "il prezzo scende"}),
    "crea un «avvisami se»")
ver("Non sono riuscito" in usa("crea_promemoria", {"testo": "ieri", "quando": "2020-01-01T09:00"}),
    "promemoria nel passato: l'errore arriva a Jack come prima")
elenco = usa("elenca_promemoria", {})
ver("chiamare Luca" in elenco, "elenca i promemoria", elenco)
pid = VERE["promemoria.elenca"]("tina")[0]["id"]
ver("eliminato" in usa("elimina_promemoria", {"id": pid}), "elimina un promemoria")
ver(sul_ciclo == [], "nessuno strumento legge o scrive il database sul ciclo principale", sul_ciclo)
attesi = {"memoria.elenca_fatti", "memoria.esiste_gia", "memoria.salva_fatto", "memoria.dimentica_fatto", "storage.cerca_messaggi",
          "promemoria.elenca", "promemoria.crea", "promemoria.elimina", "push.sottoscrizioni_di", "lavori.e_gratis"}
ver(attesi <= set(fuori), "ogni lettura e scrittura e' passata da un thread", sorted(attesi - set(fuori)))

print("\nTUTTO OK" if ok else "\nQUALCOSA NON VA")
sys.exit(0 if ok else 1)
