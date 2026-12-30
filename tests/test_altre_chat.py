"""Le chat di Jack si leggono e si parlano (app/altre_chat.py, 30/12/2026): l'elenco dice a che punto e' ognuna, una chat si legge da vicino, un
messaggio mandato a un'altra chat riceve risposta li' e la risposta torna in quella che l'ha chiesto. Restano fuori PIN, temporanee, progetti
separati e posta. Tutto in memoria: niente AI vere, niente database vero."""
import asyncio, os, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", NVIDIA_NIM_API_KEY="", MISTRAL_API_KEY="", CLOUDFLARE_API_TOKEN="",
                  CLOUDFLARE_ACCOUNT_ID="", ANTHROPIC_API_KEY="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", BREVO_API_KEY="",
                  RESEND_API_KEY="", STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", R2_ACCESS_KEY_ID="", AMMINISTRATORI="", PIANI_ASSEGNATI="")
import time
from app import ai_router, altre_chat, config, crediti, estranei, promemoria, push, riparte, rotte_chat, sono_io, storage, titolo_chat, users
from app.web_comune import _IN_CORSO, _LAVORI_IN_CORSO
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


# ------------------------------------------------------------------ 1. che cosa chiede: frasi vere, e quelle che parlano d'altro
for frase, atteso in (
        ("leggi tutte le chat e dimmi a che punto stiamo con tutti", "guarda"), ("leggi le chat e dimmi cosa stanno facendo", "guarda"),
        ("mi leggi tutte le chat del progetto jack e mi dici di cosa si occupano?", "guarda"), ("Ok, leggi la chat piano B, gli ultimi 3 messaggi", "guarda"),
        ("spiegami tutto leggi le altre chat su cosa stanno facendo", "guarda"), ("a che punto sono le altre chat?", "guarda"),
        ("fai ripartire tutte le chat", "scrivi"), ("comunica con le altre chat", "scrivi"), ("chiedi alla chat Vacanze quanto costa l'albergo", "scrivi"),
        ("di' alla chat Lavoro di aspettare", "scrivi"), ("scrivi alla chat Vacanze che partiamo il 3", "scrivi"),
        ("leggi la chat di whatsapp con Verdolini", ""), ("scrivi a Verdolini che arrivo tardi", ""), ("come faccio a leggere le chat vecchie?", ""),
        ("riassumi questa chat", ""), ("leggi questo testo", ""), ("quanto costa ChatGPT?", ""), ("ciao", ""), ("chiudi tutte le chat", "")):
    ver(altre_chat.cosa_vuole(frase) == atteso, f"«{frase}» -> {atteso or 'niente'}", altre_chat.cosa_vuole(frase))
inizio = time.perf_counter()
for brutta in ("leggi " + "le mie " * 200 + "x", "comunica " + "a con in " * 160, "scrivi " + "alla " * 280, "a che punto " + "le " * 400):
    altre_chat.cosa_vuole(brutta)
ver(time.perf_counter() - inizio < 1, "i testi strani non la rallentano", time.perf_counter() - inizio)

# ------------------------------------------------------------------ 2. le chat di prova
U = "nora"
users.registra(U, "nora@esempio.it", "password-123", confermata=True)
users.registra("altro", "altro@esempio.it", "password-123", confermata=True)
codice = storage.crea_progetto(U, "Sito", "", "codice")


def nuova(titolo, *scambi, progetto=None, chi=U, extra=None):
    c = storage.crea_conversazione(chi, progetto)["id"]
    storage.rinomina_conversazione(chi, c, titolo)
    for ruolo, testo in scambi:
        time.sleep(0.02)   # l'orologio di Windows va a scatti: due messaggi nello stesso istante non hanno un ordine
        storage.salva_messaggio(c, ruolo, testo, None, extra if ruolo == "assistant" else None)
    return c


vacanze = nuova("Vacanze in Grecia", ("user", "trova un albergo a Naxos"), ("assistant", "Ho trovato tre alberghi. Quale preferisci?"))
lavoro = nuova("Preventivo cucina", ("user", "fai il preventivo"), ("assistant", "Ecco il preventivo: 1.200 euro."))
ferma = nuova("Ricetta", ("user", "come si fa il ragù"), ("assistant", "Si comincia dal soffritto\n\n_(risposta interrotta)_"))
sola = nuova("Bolletta luce", ("user", "quanto ho pagato?"))
sito = nuova("Sito trattoria", ("user", "fammi il sito"), ("assistant", "Fatto."), progetto=codice["id"])
posta = nuova("Mail banca", ("user", "leggi la mail"), ("assistant", "Il codice segreto e' TULIPANO."), extra={"riservato": True})
pin = nuova("Diario", ("user", "segreto PAPAVERO"), ("assistant", "ok"))
storage.aggiorna_conversazione(U, pin, {"locked": True})
nuova("Vacanze di altri", ("user", "GIRASOLE"), chi="altro")
questa = nuova("Organizzazione", ("user", "ciao"), ("assistant", "Ciao!"))

testo, riservato = altre_chat.guarda(U, "", questa)
ver(all(f"«{t}»" in testo for t in ("Vacanze in Grecia", "Preventivo cucina", "Ricetta", "Bolletta luce", "Mail banca")), "l'elenco ha tutte le chat", testo)
ver("«Sito trattoria» (Jack Code)" in testo and "Organizzazione" not in testo, "le sessioni di Code sono segnate, e quella in cui si parla non c'e'", testo)
ver("PAPAVERO" not in testo and "Diario" not in testo and "1 sono protette dal PIN" in testo, "quella col PIN non si legge, e si dice", testo)
ver("TULIPANO" not in testo and not riservato, "della posta nell'elenco non esce niente", testo)
ver("GIRASOLE" not in testo, "mai le chat di un altro", testo)


def riga(titolo):
    return next(r for r in altre_chat.guarda(U, "", questa)[0].splitlines() if f"«{titolo}»" in r)


ver("FINITA con una domanda" in riga("Vacanze in Grecia") and "l'ultima risposta e' arrivata" in riga("Preventivo cucina"), "finita, o finita con una domanda", riga("Vacanze in Grecia"), riga("Preventivo cucina"))
ver("INTERROTTA" in riga("Ricetta") and "SENZA RISPOSTA" in riga("Bolletta luce"), "interrotta, o senza risposta", riga("Ricetta"), riga("Bolletta luce"))
_IN_CORSO.setdefault(U, {})[lavoro] = time.time() - 300
ver("IN CORSO: ci stai lavorando adesso, da 5 min" in riga("Preventivo cucina"), "in corso, e da quanto", riga("Preventivo cucina"))
_IN_CORSO.clear()

testo, riservato = altre_chat.guarda(U, "la chat vacanze", questa)
ver("Naxos" in testo and "Quale preferisci" in testo and "1.200" not in testo and not riservato, "una chat col suo nome si legge da vicino", testo)
ver("ragù" in altre_chat.guarda(U, "soffritto", questa)[0], "e si trova anche da quello di cui parla")
testo, riservato = altre_chat.guarda(U, "Mail banca", questa)
ver("TULIPANO" in testo and riservato, "la posta si legge solo chiedendola, e da li' solo AI che non conservano")
ver("Nessuna chat si chiama" in altre_chat.guarda(U, "Astronave", questa)[0], "una che non c'e' si dice")
ver("PAPAVERO" not in altre_chat.guarda(U, "Diario", questa)[0] and "PAPAVERO" not in altre_chat.guarda(U, "PAPAVERO", questa)[0].replace("«PAPAVERO»", ""), "quella col PIN nemmeno per nome")
due = nuova("Vacanze in montagna", ("user", "sci"), ("assistant", "ok"))
ver("piu' chat" in altre_chat.guarda(U, "vacanze", questa)[0], "due che si somigliano: si chiede quale")
vere = storage.riservate
storage.riservate = lambda ids: 1 / 0
ver("Naxos" not in altre_chat.guarda(U, "", questa)[0], "se non si sa quali hanno la posta, non esce niente di nessuna")
storage.riservate = vere

# ------------------------------------------------------------------ 3. scrivere a un'altra chat, col percorso vero della risposta
VISTI, AI = [], {"errore": None, "extra": {}}


async def jack_finto(storia, messaggio, **k):
    VISTI.append({"chat": k.get("conv_id_corrente"), "messaggio": messaggio, "da_solo": bool(sono_io.DA_SOLO.get()), "pc": k.get("luogo_pc"), "eventi": ai_router._EVENTI.get(),
                  "giri_di_la": ai_router._IN_LAVORO.get()})
    if AI["errore"]:
        raise ai_router.AIRouterError(AI["errore"])
    return {"reply": "L'albergo costa 90 euro a notte.", **AI["extra"]}


async def titolo_finto(messaggi, attuale="", riservata=False):
    return attuale or "Un titolo"

vero_chat = ai_router.chat_completion
ai_router.chat_completion, titolo_chat.genera = jack_finto, titolo_finto
push.manda = lambda *a, **k: 1


async def manda(quali, messaggio, da=questa, aspetta=True):
    esito = await altre_chat.scrivi(U, quali, messaggio, da)
    fino = time.monotonic() + 15
    while aspetta and _LAVORI_IN_CORSO and time.monotonic() < fino:
        await asyncio.sleep(0.05)
    return esito


eventi_miei = object()


async def dentro_una_risposta():
    ai_router._EVENTI.set(lambda *a: None)
    return await manda(["Vacanze in Grecia"], "Quanto costa l'albergo?")

esito = asyncio.run(dentro_una_risposta())
m = storage.tutti_messaggi(vacanze)
ver(esito.startswith("Scritto a 1 chat: «Vacanze in Grecia»"), "dice a chi ha scritto", esito)
ver([x["content"] for x in m[-2:]] == ["Dalla chat «Organizzazione»: Quanto costa l'albergo?", "L'albergo costa 90 euro a notte."], "di la' ci sono la domanda, con da dove viene, e la risposta", m)
ver(not (m[-2].get("extra") or {}).get("attesa") and riparte._righe(U) == [], "niente resta in coda")
ver(VISTI[-1]["da_solo"] and VISTI[-1]["chat"] == vacanze and VISTI[-1]["pc"] is None, "risponde da sola, senza toccare i PC", VISTI)
u = storage.tutti_messaggi(questa)[-1]
ver(u["role"] == "assistant" and u["content"] == "**Dalla chat «Vacanze in Grecia»**\n\nL'albergo costa 90 euro a notte.", "la risposta torna nella chat che l'ha chiesta", u)

quante = len(storage.tutti_messaggi(questa))
esito = asyncio.run(manda(["Sito trattoria"], "Continua"))
ver("Non mandato a nessuna chat" in esito and "Jack Code" in esito and len(storage.tutti_messaggi(sito)) == 2, "una sessione di Code non parte da qui, e lo dice", esito)
esito = asyncio.run(manda(["Diario", "vacanze", "Astronave"], "Ciao"))
ver("Non mandato a nessuna" in esito and "puo' essere «Vacanze" in esito and len(storage.tutti_messaggi(pin)) == 2, "col PIN, ambigua o inesistente: niente, e si dice perche'", esito)
_IN_CORSO.setdefault(U, {})[lavoro] = time.time()
ver("ci stai gia' lavorando" in asyncio.run(manda(["Preventivo cucina"], "Ciao", aspetta=False)), "se sta gia' lavorando non si mette in mezzo")
_IN_CORSO.clear()
ver(len(storage.tutti_messaggi(questa)) == quante, "e qui non e' arrivato niente di falso")


async def mentre_scrive():
    """Chi chiede sta ancora finendo la sua risposta: quella dell'altra chat arriva dopo."""
    _IN_CORSO.setdefault(U, {})[questa] = time.time()
    await altre_chat.scrivi(U, ["Ricetta"], "Continua da dove eri rimasto", questa)
    await asyncio.sleep(1.5)
    prima = len(storage.tutti_messaggi(questa)), len(storage.tutti_messaggi(ferma))
    _IN_CORSO[U].pop(questa)
    fino = time.monotonic() + 15
    while _LAVORI_IN_CORSO and time.monotonic() < fino:
        await asyncio.sleep(0.05)
    return prima

prima = asyncio.run(mentre_scrive())
ver(prima == (quante, 4) and len(storage.tutti_messaggi(questa)) == quante + 1, "la risposta non entra in mezzo a quella in corso", prima)

AI["extra"] = {"riservato": True}
asyncio.run(manda(["Ricetta"], "Leggi la mail"))
ver((storage.tutti_messaggi(questa)[-1].get("extra") or {}).get("riservato") is True, "se di la' ha letto la posta, anche qui resta segnato")
AI["extra"] = {}

# a limite finito: aspetta, e la risposta torna lo stesso anche dopo una rimessa in coda
fermo_vero, domani = crediti.fermo, time.time() + 3600
crediti.fermo = lambda u: ("giorno", domani)
quante, chiamate = len(storage.tutti_messaggi(questa)), len(VISTI)
esito = asyncio.run(manda(["Preventivo cucina"], "Aggiungi il forno"))
attesa = riparte.in_attesa(storage.tutti_messaggi(lavoro))
ver("limite e' finito" in esito and attesa and attesa["da_chat"] == questa and len(VISTI) == chiamate, "a limite finito resta in attesa e lo dice", esito, attesa)
crediti.fermo = fermo_vero


async def scatta():
    await riparte.esegui(riparte._righe(U)[0])
    fino = time.monotonic() + 15
    while _LAVORI_IN_CORSO and time.monotonic() < fino:
        await asyncio.sleep(0.05)

AI["errore"] = "tutte piene"
asyncio.run(scatta())
attesa = riparte.in_attesa(storage.tutti_messaggi(lavoro))
ver(attesa and attesa.get("da_chat") == questa and len(storage.tutti_messaggi(questa)) == quante, "AI piene: resta in coda, e si ricorda chi l'ha chiesto", attesa)
AI["errore"] = None
asyncio.run(scatta())
ver(storage.tutti_messaggi(questa)[-1]["content"].startswith("**Dalla chat «Preventivo cucina»**"), "poi la risposta arriva qui", storage.tutti_messaggi(questa)[-1])

# ------------------------------------------------------------------ 4. lo strumento: solo se l'ha chiesto l'utente
def strumento(nome, argomenti, detto, **altro):
    stato = {"username": U, "conv_id": questa, "user_message": detto, "chiesto": detto, "messages": [], **altro}
    return asyncio.run(ai_router._altre_chat(stato, nome, argomenti)), stato

pulita = nuova("Pulita", ("user", "ciao"), ("assistant", "ciao"))
CONTENUTO = {"quali": ["Vacanze in Grecia"], "messaggio": "ciao"}
n = len(storage.tutti_messaggi(vacanze))
ver(strumento("scrivi_alle_chat", CONTENUTO, "che tempo fa a Roma?", conv_id=pulita)[0] == estranei.NON_SUA, "non l'ha chiesto: non si scrive a nessuno")
ver("Pianificazione" in strumento("scrivi_alle_chat", CONTENUTO, "scrivi alla chat Vacanze", conv_id=pulita, modo="piano")[0], "in Pianificazione non si cambia niente")
ver("posta" in strumento("scrivi_alle_chat", CONTENUTO, "scrivi alla chat Vacanze", conv_id=pulita, riservato=True)[0]
    and "posta" in strumento("scrivi_alle_chat", CONTENUTO, "scrivi alla chat Vacanze")[0], "da una chat con la posta dentro non esce niente")
ver(len(storage.tutti_messaggi(vacanze)) == n, "e di la' non e' arrivato niente")
ver(strumento("guarda_chat", {"quale": "Mail banca"}, "leggi la chat Mail banca")[1].get("riservato") is True, "letta la posta, la risposta resta riservata")
altre_visibili, altre_chat.visibili = altre_chat.visibili, lambda *a, **k: 1 / 0
ver(strumento("guarda_chat", {}, "leggi le chat")[0].startswith("Errore"), "se il database non risponde lo dice, e non inventa")
altre_chat.visibili = altre_visibili

print("\nTUTTO OK" if ok else "\nQUALCOSA NON VA")
sys.exit(0 if ok else 1)
