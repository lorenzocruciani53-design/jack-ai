"""Un lavoro lungo quando finisce il limite (app/lavori.py): si mette in pausa, non lo finiscono i modelli gratuiti; le parti pronte
restano, e riprende da solo quando il limite riparte. Su Gratis un lavoro che oggi non ci sta parte da solo domani. Tutto finto."""
import asyncio, json, os, pathlib, re, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test scriverebbe nel database vero.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", NVIDIA_NIM_API_KEY="", MISTRAL_API_KEY="", CLOUDFLARE_API_TOKEN="",
                  CLOUDFLARE_ACCOUNT_ID="", ANTHROPIC_API_KEY="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", AMMINISTRATORI="",
                  PIANI_ASSEGNATI="olga:plus,rita:plus,anna:plus")
from datetime import datetime, timedelta, timezone
from app import ai_router, config, crediti, lavori, main, preferenze, promemoria, storage, users
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


for nome in ("olga", "rita", "anna", "gino"):
    users.registra(nome, f"{nome}@esempio.it", "password-123", confermata=True)
preferenze.aggiorna_interni("gino", lambda d: d.__setitem__("_prova", {"piano": "plus", "fino": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()}))
SPOSTA = [0.0]
crediti._ora = lambda: time.time() + SPOSTA[0]
lavori.push.manda = lambda *a, **k: 0
fatte: list[str] = []
COSTO = {"studia Beta": 2.0}  # dollari: Beta da sola va ben oltre il limite di queste ore (300 crediti)


async def chat_finta(history, user_message, **altro):
    compito = user_message.split("COMPITO:\n", 1)[1]
    fatte.append(compito)
    if COSTO.get("studia Beta"):  # l'ordine non dipende da quanto e' occupato il PC: Alfa finisce, Beta finisce il limite, Gamma sta ancora lavorando
        if compito == "studia Beta":
            await aspetta(lambda: any(p["titolo"] == "Alfa" and p["stato"] == "fatto" for v in lavori._LAVORI.values()
                                      if v["username"] == altro["username"] for p in v["parti"]))
        if compito == "studia Gamma":
            await aspetta(lambda: crediti.fermo(altro["username"]) is not None)
    await crediti.inizia(altro["username"])
    ai_router._evento("stato", "Cerco…")
    if crediti.claude_permesso():  # su Gratis il modello che costa non lavora mai
        await crediti.addebita_dollari(COSTO.get(compito, 0.01))
    ai_router._evento("stato", "Scrivo…")
    await asyncio.sleep(0)
    return {"reply": f"RISULTATO di {compito}"}


async def testo_finto(messages):
    contenuto = messages[-1]["content"]
    if messages[0]["role"] == "system":
        return json.dumps({"titolo": "Tre aspirapolvere", "parti": [{"titolo": n, "compito": f"studia {n}"} for n in ("Alfa", "Beta", "Gamma")]})
    return "OK" if contenuto.startswith("Ricontrolla") else "SINTESI: " + " + ".join(sorted(re.findall(r"RISULTATO di studia (\w+)", contenuto)))

ai_router.chat_completion, lavori._testo = chat_finta, testo_finto


def in_chat(conv):
    return [m["content"] for m in storage.messaggi(conv, limit=200) if m["role"] == "assistant"]


def righe(nome):
    return [p for p in promemoria.elenca(nome, anche_di_jack=True) if lavori.da_riprendere(promemoria.da_eseguire(p))]


def di(nome, stato):
    return next((v for v in lavori._LAVORI.values() if v["username"] == nome and v["stato"] == stato), None)


def voci():
    return preferenze.interni(lavori.APERTI).get("_voci") or {}


async def aspetta(condizione, secondi=20.0):
    fine = time.monotonic() + secondi
    while time.monotonic() < fine and not condizione():
        await asyncio.sleep(0.02)
    return bool(condizione())


async def prova():
    # ---------------------------------------------------------------- in pausa a meta', e riprende da dove era
    conv = storage.crea_conversazione("olga")["id"]
    lav = lavori.avvia("olga", "Confronta tre aspirapolvere", conv)
    ver(await aspetta(lambda: di("olga", "pausa") is not None), "finito il limite il lavoro si mette in pausa", [v["stato"] for v in lavori._LAVORI.values()])
    pronte = sorted(p["titolo"] for p in voci()[lav["id"]]["parti"] if p.get("risultato"))
    ver("Alfa" in pronte and len(pronte) < 3, "le parti pronte restano nel database", pronte)
    q = righe("olga")
    riparte = crediti.fermo("olga")[1]
    ver(len(q) == 1 and "|pausa]" in q[0]["testo"] and 0 < datetime.fromisoformat(q[0]["quando"]).timestamp() - riparte < 130, "riprende da solo quando il limite riparte", q)
    ver(promemoria.elenca("olga") == [], "senza comparire tra i suoi promemoria")
    m = [x for x in in_chat(conv) if x.startswith("⏸")]
    ver(len(m) == 1 and "riprendo da solo" in m[0] and not any("SINTESI" in x or "Non sono riuscito" in x for x in in_chat(conv)), "in chat c'e' scritto quando riprende, e niente risultato a meta'", in_chat(conv))
    ver(lavori.elenco("olga")[0]["stato"] == "pausa", "nell'elenco dei lavori e' in pausa", lavori.elenco("olga"))
    await asyncio.to_thread(lavori.riprendi_rimasti)
    ver(len(righe("olga")) == 1, "un riavvio del server intanto non lo fa ripartire prima")
    fatte.clear()
    SPOSTA[0] = riparte - time.time() + 60
    COSTO.clear()
    p = righe("olga")[0]
    await main._esegui_attivita(p)
    promemoria.elimina("olga", p["id"])
    ver(await aspetta(lambda: di("olga", "fatto") is not None), "ripartito il limite arriva in fondo", [v["stato"] for v in lavori._LAVORI.values()])
    ver("studia Alfa" not in fatte and di("olga", "pausa") is None, "senza rifare le parti pronte, e senza restare due volte nell'elenco", fatte)
    ver(any("SINTESI: Alfa + Beta + Gamma" in x for x in in_chat(conv)) and not any("riavviato" in x for x in in_chat(conv)), "col risultato intero, senza parlare di riavvii", in_chat(conv))
    ver(await aspetta(lambda: not voci()), "e nel database non resta niente", voci())

    # ---------------------------------------------------------------- «Ferma» su un lavoro in pausa
    SPOSTA[0], COSTO["studia Beta"] = 0, 2.0
    conv = storage.crea_conversazione("rita")["id"]
    lav = lavori.avvia("rita", "Confronta tre aspirapolvere", conv)
    await aspetta(lambda: di("rita", "pausa") is not None)
    ver(await asyncio.to_thread(lavori.ferma, "rita", lav["id"]) and righe("rita") == [] and lav["id"] not in voci(), "fermato mentre e' in pausa: non riparte piu'", righe("rita"), voci())

    # ---------------------------------------------------------------- la chat cancellata mentre aspetta
    conv = storage.crea_conversazione("anna")["id"]
    lavori.avvia("anna", "Confronta tre aspirapolvere", conv)
    await aspetta(lambda: di("anna", "pausa") is not None)
    storage.elimina_conversazione("anna", conv)
    fatte.clear()
    p = righe("anna")[0]
    await main._esegui_attivita(p)
    promemoria.elimina("anna", p["id"])
    await asyncio.sleep(0.2)
    ver(not fatte and storage.elenca_conversazioni("anna") == [], "chat cancellata: il lavoro non riparte e non rifa' una chat")

    # ---------------------------------------------------------------- Gratis: oggi non ci sta, parte da solo domani
    COSTO.clear()
    conv = storage.crea_conversazione("gino")["id"]
    lunga = "Confronta tre aspirapolvere. " + "Conta molto il rumore. " * 60
    lavori.piu_tardi("gino", lunga, conv, time.time() + 100)
    p = righe("gino")[0]
    preferenze.aggiorna_interni("gino", lambda d: d.__setitem__("_crediti", {**crediti._stato(d, "gratis"), "giorno_usati": 48}))
    fatte.clear()
    await main._esegui_attivita(p)
    promemoria.elimina("gino", p["id"])
    ver(not fatte and len(righe("gino")) == 1, "non bastano ancora: si rimanda di nuovo", righe("gino"))
    preferenze.aggiorna_interni("gino", lambda d: d["_crediti"].update(giorno_usati=0))
    p = righe("gino")[0]
    await main._esegui_attivita(p)
    promemoria.elimina("gino", p["id"])
    ver(await aspetta(lambda: di("gino", "fatto") is not None) and di("gino", "fatto")["richiesta"] == lunga.strip(), "domani parte da solo, con la richiesta intera")
    ver(crediti.stato("gino")["giorno_rimasti"] == 50 - lavori.COSTO_GRATIS, "e costa come sempre", crediti.stato("gino")["giorno_rimasti"])

asyncio.run(prova())
print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
