import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_API_TOKEN="", ANTHROPIC_API_KEY="", OPENROUTER_API_KEY="", SECRET_KEY="prova-compiti")  # Niente servizi veri nelle prove
"""Compiti di notte («avvisami se…») e buongiorno: lo strumento crea_promemoria, il controllo che tace finché
la condizione non è vera, la scadenza dei 30 giorni, il buongiorno salvato e letto da Alexa. AI finta."""
import asyncio, json, pathlib, sys, time
from datetime import date, datetime, timedelta
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import ai_router, alexa, compiti, crediti, main, promemoria, push, storage, users
ok = lambda cond, m: print(("OK  " if cond else "FAIL"), m) or (cond or sys.exit(1))

users.registra("teo", "teo@esempio.it", "UnaPasswordLunga7", confermata=True)
VISTO = {"domande": [], "push": []}
RISPOSTA = {"testo": ""}


async def jack_finto(storia, messaggio, **kw):
    VISTO["domande"].append((messaggio, kw.get("username"), kw.get("conv_id_corrente")))
    return {"reply": RISPOSTA["testo"], "passi": [], "fonti": []}


ai_router.chat_completion = jack_finto
push.manda = lambda u, titolo, corpo, url="/": VISTO["push"].append((u, titolo, corpo)) or 1
crediti.prenota_messaggio = lambda u, t="chat": {}
corri = asyncio.run
domani = (datetime.now(promemoria.FUSO) + timedelta(days=1)).strftime("%Y-%m-%dT07:30:00")


# --- Testo del promemoria
t = compiti.componi("Controlla il prezzo del volo Roma-Londra del 3 marzo", "scende sotto 80 €")
tipo, cond, compito, scade = compiti.leggi(t)
ok(tipo == "sorveglia" and cond == "scende sotto 80 €" and compito.startswith("Controlla") and scade > date.today(), "«avvisami se» scritto e riletto")
ok(compiti.leggi(compiti.componi("", buongiorno=True))[0:3] == ("buongiorno", "", compiti.BRIEFING), "buongiorno senza testo: riepilogo standard")
ok(compiti.leggi("Cerca le notizie")[0] == "", "le attività normali restano come prima")
ok("]" not in compiti.leggi(compiti.componi("x", "prezzo [promo] sotto 5"))[1], "la condizione non rompe il formato")
ok(compiti.esito("Il volo costa 72 €.\nESITO: SÌ") == (True, "Il volo costa 72 €."), "ESITO: SÌ")
ok(compiti.esito("Costa ancora 95 €.\nESITO: NO")[0] is False and compiti.esito("Non trovo il volo")[0] is False, "NO o senza esito: tace")
oggi = datetime.now(compiti.FUSO).date()  # il giorno in Italia: dopo mezzanotte una macchina in un altro fuso e' ancora a ieri
ok(compiti.scaduta(oggi - timedelta(days=1)) and not compiti.scaduta(oggi), "scadenza dei 30 giorni")

# --- Lo strumento di Jack
proprieta = next(s for s in ai_router.TOOLS if s["function"]["name"] == "crea_promemoria")["function"]["parameters"]["properties"]
ok({"avvisa_se", "buongiorno"} <= set(proprieta) and "ore" in proprieta["ripeti"]["enum"], "crea_promemoria sa fare «avvisami se» e buongiorno")


def crea_con_strumento(**argomenti):
    """Lo strumento vero di Jack (crea_promemoria in _esegui_chiamata); ritorna il promemoria nuovo."""
    prima = {x["id"] for x in promemoria.elenca("teo")}
    stato = {"messages": [], "username": "teo", "prefs": {}, "user_message": "", "nomi_attivi": {"crea_promemoria"}}
    corri(ai_router._esegui_chiamata(stato, {"id": "c1", "function": {"name": "crea_promemoria", "arguments": json.dumps(argomenti)}}))
    nuovi = [x for x in promemoria.elenca("teo") if x["id"] not in prima]
    VISTO["ultimo_strumento"] = stato["messages"][-1]["content"]
    return nuovi[0] if nuovi else None


p = crea_con_strumento(testo="Controlla il prezzo del volo Roma-Londra del 3 marzo", quando=domani, ripeti="ore", avvisa_se="scende sotto 80 €")
ok(promemoria.ripetizione(p) == "ore" and promemoria.da_eseguire(p).startswith("[avvisa se"), "salvato come attività ogni 3 ore")
ok(compiti.sorveglianze(promemoria.elenca("teo")) == 1, "conta gli «avvisami se» attivi")
for i in range(2):
    crea_con_strumento(testo=f"Controlla {i}", quando=domani, ripeti="giorno", avvisa_se=f"cosa {i}")
ok(crea_con_strumento(testo="Controlla 4", quando=domani, ripeti="ore", avvisa_se="altro") is None
   and "già 3" in VISTO["ultimo_strumento"], "al massimo 3 «avvisami se» attivi")
q = crea_con_strumento(testo="Ricordami il gas", quando=domani, ripeti="ore")
ok(promemoria.ripetizione(q) == "giorno", "«ogni 3 ore» solo per gli «avvisami se»")
for x in promemoria.elenca("teo"):
    if x["id"] != p["id"]:
        promemoria.elimina("teo", x["id"])
prossima = datetime.fromisoformat(promemoria._prossima(p["quando"], "ore"))
ok(timedelta(hours=2, minutes=59) < prossima - datetime.fromisoformat(p["quando"]) <= timedelta(hours=3), "la volta dopo è fra 3 ore")

# --- Il controllo: tace finché non è vero
RISPOSTA["testo"] = "Il volo più economico costa 95 €.\nESITO: NO"
corri(main._esegui_attivita(p))
ok("SOLO SE: scende sotto 80 €" in VISTO["domande"][-1][0] and "ESITO" in VISTO["domande"][-1][0], "Jack riceve la condizione e deve dire l'esito")
ok(not VISTO["push"] and any(x["id"] == p["id"] for x in promemoria.elenca("teo")), "condizione falsa: nessuna notifica, continua a controllare")
RISPOSTA["testo"] = "Ora costa 72 € con Ryanair: https://voli.esempio/1\nESITO: SÌ"
corri(main._esegui_attivita(p))
ok(VISTO["push"] and "scende sotto 80 €" in VISTO["push"][-1][2], "condizione vera: notifica «È successo»")
ok(not any(x["id"] == p["id"] for x in promemoria.elenca("teo")), "e poi smette")

# --- Scaduto: si cancella senza chiamare l'AI
vecchio = promemoria.crea("teo", "[avvisa se (fino al 2020-01-01): piove] Guarda il meteo", domani, ripeti="ore", esegui=True)
n = len(VISTO["domande"])
corri(main._esegui_attivita(vecchio))
ok(len(VISTO["domande"]) == n and not any(x["id"] == vecchio["id"] for x in promemoria.elenca("teo")), "dopo 30 giorni smette da solo, senza consumare")

# --- Attività normale invariata
VISTO["push"].clear()
normale = promemoria.crea("teo", "Cerca le notizie sul Giubileo", domani, esegui=True)
RISPOSTA["testo"] = "Ecco le notizie."
corri(main._esegui_attivita(normale))
ok("E' l'ora di un'attività" in VISTO["domande"][-1][0] and VISTO["push"][-1][2] == "Ecco le notizie.", "le attività di prima funzionano come prima")

# --- Buongiorno
b = crea_con_strumento(testo="", quando=domani, buongiorno=True)
ok(promemoria.ripetizione(b) == "giorno", "buongiorno ogni giorno")
RISPOSTA["testo"] = "Buongiorno! Oggi è giovedì, a Roma c'è il sole e hai il dentista alle 10."
corri(main._esegui_attivita(b))
ok(VISTO["push"][-1][1] == "☀️ Buongiorno" and compiti.buongiorno_di_oggi("teo").startswith("Buongiorno! Oggi"), "preparato, notificato e tenuto pronto")

# --- Alexa: «chiedi a Jack il buongiorno»
alexa.chi_e = lambda g: "teo" if g == "gettone-teo" else ""
richiesta = {"version": "1.0", "session": {"attributes": {}, "user": {"accessToken": "gettone-teo"}},
             "context": {"System": {"user": {"accessToken": "gettone-teo"}}},
             "request": {"type": "IntentRequest", "requestId": "r1", "intent": {"name": "BuongiornoIntent", "slots": {}}}}
n = len(VISTO["domande"])
r = corri(alexa.gestisci(richiesta, time.monotonic()))
ok("dentista" in r["response"]["outputSpeech"]["text"] and len(VISTO["domande"]) == n, "Alexa legge subito il buongiorno di stamattina, senza AI")
users.registra("ugo", "ugo@esempio.it", "UnaPasswordLunga8", confermata=True)
alexa.chi_e = lambda g: "ugo"
RISPOSTA["testo"] = "Buongiorno Ugo, oggi piove."
r = corri(alexa.gestisci(richiesta, time.monotonic()))
ok(VISTO["domande"][-1][0] == compiti.BRIEFING and "piove" in r["response"]["outputSpeech"]["text"], "se non c'è, lo prepara al momento")
modello = json.loads(pathlib.Path("alexa/skill-package/interactionModels/custom/it-IT.json").read_text(encoding="utf-8"))
ok(any(i["name"] == "BuongiornoIntent" and "dammi il buongiorno" in i["samples"] for i in modello["interactionModel"]["languageModel"]["intents"]),
   "frasi per Alexa: «dammi il buongiorno»…")
print("tutto ok")
