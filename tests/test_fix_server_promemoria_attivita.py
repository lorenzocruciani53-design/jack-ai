"""I cicli del server (app/main.py): promemoria, attivita' programmate, spegnimento, sveglia.
1) Un promemoria scaduto che nessun dispositivo puo' ricevere (notifiche spente) veniva riprovato ogni minuto, per
   sempre: una lettura del database al minuto per ogni promemoria. Ora: a ogni giro per la prima ora, poi una volta
   l'ora per un giorno, poi basta. Intanto resta in attesa: lo mostra l'app.
2) Un'attivita' programmata toglie 1 credito, come un messaggio, a chi ha un piano (prima il credito «gia' pagato»
   era regalato a ogni esecuzione); se fallisce torna indietro; su Gratis niente. A limite finito aspetta che riparta.
3) Allo spegnimento il server salva i minuti di utilizzo ancora in memoria.
4) Un solo ciclo tiene sveglio il server (prima erano due uguali), e solo se il server ha almeno un'AI: uno dimenticato,
   senza, consumava le ore gratuite di tutto l'account.
Niente servizi veri: AI e notifiche finte, dati in memoria."""
import os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", ANTHROPIC_API_KEY="", MISTRAL_API_KEY="",
                  CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", BREVO_API_KEY="", RESEND_API_KEY="", SMTP_HOST="",
                  STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", R2_ACCESS_KEY_ID="", R2_SECRET_ACCESS_KEY="",
                  VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", AMMINISTRATORI="", PIANI_ASSEGNATI="paola:plus,enzo:plus")
import asyncio, inspect
from datetime import datetime, timedelta, timezone
from app import ai_router, compiti, crediti, dispositivi, main, piani, preferenze, promemoria, push, quotidiano, storage, users

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


def adesso():
    return datetime.now(timezone.utc)


for nome in ("ada", "paola", "gianni", "enzo"):
    users.registra(nome, f"{nome}@esempio.it", "password-123", confermata=True)
interno = promemoria._ottieni_backend()._promemoria


def scaduto(user, testo, minuti_fa, **k):
    """Un promemoria scaduto da tot minuti: creato nel futuro e poi spostato indietro, come negli altri test."""
    p = promemoria.crea(user, testo, (adesso() + timedelta(hours=1)).isoformat(), **k)
    interno[p["id"]]["quando"] = (adesso() - timedelta(minutes=minuti_fa)).isoformat()
    return p["id"]


prove = []         # ogni notifica tentata: (utente, titolo, testo)
CONSEGNATE = [0]   # quanti dispositivi la ricevono: 0 = notifiche spente


def manda_finta(u, titolo, corpo, url="/", extra=None):
    if "rotto" in corpo:
        raise RuntimeError("servizio delle notifiche giu'")
    prove.append((u, titolo, corpo))
    return CONSEGNATE[0]


push.manda = manda_finta


def giri(n=1):
    fatte = []
    for _ in range(n):
        fatte += main._manda_promemoria_scaduti()
    return fatte


def tentativi(testo):
    return sum(1 for x in prove if testo in x[2])


def passa_un_ora(pid):
    main._ULTIMA_PROVA[pid] -= main._RIPROVA_POI_OGNI + 1


def in_attesa(user):
    return [p["id"] for p in promemoria.dovuti(user)]


# ================================================================ 1. promemoria senza nessuno che li riceve
ver((main._RIPROVA_PER, main._RIPROVA_POI_OGNI, main._RIPROVA_FINO_A) == (3600, 3600, 86400), "ogni giro per un'ora, poi ogni ora per un giorno")
fresco = scaduto("ada", "Chiama l'idraulico", 2)
giri(3)
ver(tentativi("idraulico") == 3 and fresco not in main._ULTIMA_PROVA, "scaduto da 2 minuti: si riprova a ogni giro", tentativi("idraulico"))
ver(in_attesa("ada") == [fresco], "e resta in attesa: lo mostra l'app")

vecchio = scaduto("ada", "Compra il pane", 120)
giri(1)
ver(tentativi("pane") == 1, "scaduto da 2 ore: una prova al primo giro", tentativi("pane"))
giri(30)
ver(tentativi("pane") == 1, "poi nei 30 giri dopo (mezz'ora) non si riprova: prima erano 30 letture del database", tentativi("pane"))
ver(tentativi("idraulico") == 34, "intanto quello appena scaduto continua a ogni giro", tentativi("idraulico"))
passa_un_ora(vecchio)
giri(5)
ver(tentativi("pane") == 2, "passata un'ora: un'altra prova, una sola", tentativi("pane"))
ver(vecchio in in_attesa("ada"), "resta in attesa per l'app")

antico = scaduto("ada", "Rinnova la patente", 2 * 24 * 60)
giri(3)
ver(tentativi("patente") == 1, "scaduto da 2 giorni: una prova sola (il primo giro dopo l'avvio del server)", tentativi("patente"))
passa_un_ora(antico)
giri(3)
ver(tentativi("patente") == 1, "dopo un giorno non si riprova piu', nemmeno una volta l'ora", tentativi("patente"))
ver(antico in in_attesa("ada"), "ma non si perde: resta in attesa per l'app")

chiamata = scaduto("ada", quotidiano.PREFISSO_CHIAMATA + "Prendi la medicina", 180)
giri(10)
ver(tentativi("medicina") == 1 and any(x[1] == "📞 Jack ti chiama" for x in prove), "anche una chiamata di Jack non ricevuta: una prova, non dieci", tentativi("medicina"))
ripasso = scaduto("ada", quotidiano.TESTO_RIPASSO, 120)
giri(1)
ver(interno[ripasso]["notificato"] and tentativi("Ripasso") == 0, "un promemoria speciale che oggi non ha niente da dire si chiude da solo, anche se vecchio")

# Le notifiche arrivano (l'utente le ha accese): quello appena scaduto parte subito, quello vecchio alla prova dell'ora dopo.
CONSEGNATE[0] = 1
prima = tentativi("pane")
giri(1)
ver(interno[fresco]["notificato"] and fresco not in in_attesa("ada"), "notifiche accese: quello appena scaduto arriva al giro dopo")
ver(tentativi("pane") == prima and not interno[vecchio]["notificato"], "quello vecchio aspetta la sua prova dell'ora")
passa_un_ora(vecchio)
giri(1)
ver(interno[vecchio]["notificato"] and vecchio not in in_attesa("ada"), "alla prova dopo arriva e si chiude")
giri(1)
ver(vecchio not in main._ULTIMA_PROVA, "chiuso: non resta nella memoria del server")
# Chiuso dall'app (la pagina lo mostra e chiama /api/promemoria/<id>/visto, cioe' completa): via anche dalla memoria.
ver(antico in main._ULTIMA_PROVA and chiamata in main._ULTIMA_PROVA, "quelli ancora in attesa restano segnati")
for p in promemoria.dovuti("ada"):
    promemoria.completa(p)
giri(1)
ver(not main._ULTIMA_PROVA and not in_attesa("ada"), "visti nell'app: la memoria del server torna vuota", dict(main._ULTIMA_PROVA))

# I piu' recenti per primi; uno che fallisce non ferma gli altri; le attivita' programmate non aspettano mai.
CONSEGNATE[0] = 0
prove.clear()
scaduto("ada", "uno di ieri", 20 * 60)
scaduto("ada", "uno rotto", 3)
scaduto("ada", "uno di adesso", 1)
scaduto("ada", "uno di stamattina", 5 * 60)
giri(1)
ordine = [x[2] for x in prove]
ver(ordine == ["uno di adesso", "uno di stamattina", "uno di ieri"], "prima chi deve suonare adesso, poi i vecchi; quello che fallisce non ferma gli altri", ordine)
attivita_vecchia = scaduto("ada", "riassumi le notizie", 5 * 60, esegui=True)
fatte = giri(1)
ver([p["id"] for p in fatte] == [attivita_vecchia] and attivita_vecchia not in main._ULTIMA_PROVA,
    "un'attivita' programmata scaduta da ore (server spento) parte lo stesso")
ver(giri(3) == [], "una volta sola")
ver(main._da_riprovare({"id": "x", "quando": "boh"}) and main._da_riprovare({"id": "x"}) and "x" not in main._ULTIMA_PROVA,
    "data che non si legge: si prova, come prima")
senza_fuso = (adesso() - timedelta(minutes=5)).replace(tzinfo=None).isoformat()
ver(main._da_riprovare({"id": "y", "quando": senza_fuso}) and main._da_riprovare({"id": "y", "quando": senza_fuso})
    and main._da_riprovare({"id": "z", "quando": (adesso() - timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")}),
    "data senza fuso o con la Z: letta come ora universale")
for p in promemoria.elenca("ada"):
    promemoria.elimina("ada", p["id"])
giri(1)


# Chi accende le notifiche dopo mesi non riceve insieme tutti quelli vecchi, nemmeno quando il server riparte: restano nell'app.
def server_riparte():
    main._ULTIMA_PROVA.clear()
    main._ALLA_SUA_ORA.clear()
    prove.clear()


CONSEGNATE[0] = 1
for giorni in range(4, 34):
    scaduto("ada", f"di {giorni} giorni fa", giorni * 24 * 60)
scaduto("ada", "dell'altro ieri", 2 * 24 * 60)
server_riparte()
giri(3)
ver([x[2] for x in prove] == ["dell'altro ieri"], "il server riparte: arriva quello di due giorni fa, non i trenta piu' vecchi", prove)
ver(len(in_attesa("ada")) == 30, "che restano nell'app", len(in_attesa("ada")))
for p in promemoria.elenca("ada"):
    promemoria.elimina("ada", p["id"])

# Uno che si ripete e che nessuno ha mai ricevuto suona alla sua ora, non quando riparte il server.
vitamina = scaduto("ada", "La vitamina", 10 * 24 * 60 - 90, ripeti="giorno")
server_riparte()
giri(3)
tocca = datetime.fromisoformat(main._ALLA_SUA_ORA[vitamina])
ver(not prove and timedelta(minutes=20) < tocca - adesso() < timedelta(minutes=160), "ogni giorno, fermo da dieci: il server riparte e non suona, tocca tra un'ora e mezza", (prove, tocca))


def viene_la_sua_ora():
    main._ALLA_SUA_ORA[vitamina] = (adesso() - timedelta(seconds=20)).isoformat()


CONSEGNATE[0] = 0
viene_la_sua_ora()
giri(5)
ver(len(prove) == 1 and vitamina in in_attesa("ada"), "alla sua ora si prova, una volta", prove)
CONSEGNATE[0] = 1
giri(5)
ver(len(prove) == 1, "e poi si aspetta la prossima", prove)
viene_la_sua_ora()
giri(1)
ver(len(prove) == 2 and not interno[vitamina]["notificato"] and datetime.fromisoformat(interno[vitamina]["quando"]) > adesso(),
    "acceso il telefono: arriva, e riparte da li' come tutti gli altri", (prove, interno[vitamina]))
giri(1)
ver(not main._ALLA_SUA_ORA and len(prove) == 2, "la memoria del server torna vuota", main._ALLA_SUA_ORA)
promemoria.elimina("ada", vitamina)
CONSEGNATE[0] = 0

# ================================================================ 2. attivita' programmate: 1 credito, come un messaggio
ADESSO = [datetime(2030, 3, 13, 9, 0, tzinfo=piani._fuso()).timestamp()]  # un mercoledi' mattina, fermo: niente ricariche a meta' prova
crediti._ora = lambda: ADESSO[0]
finita = {"piano": "plus", "fino": (adesso() - timedelta(days=1)).isoformat()}
preferenze.aggiorna_interni("gianni", lambda d: d.__setitem__("_prova", dict(finita)))
ver([piani.piano_di(u) for u in ("paola", "enzo", "gianni")] == ["plus", "plus", "gratis"], "paola ed enzo hanno Plus, gianni e' su Gratis")
RISPOSTA = {"testo": "ecco fatto", "errore": None}
domande = []


async def jack_finto(storia, messaggio, **kw):
    domande.append((kw.get("username"), crediti.TIPO.get()))
    if RISPOSTA["errore"]:
        raise RISPOSTA["errore"]
    return {"reply": RISPOSTA["testo"]}


ai_router.chat_completion = jack_finto


def usati(nome):
    """(crediti usati in tutto, di cui in «lavori in sottofondo e attivita' programmate»)."""
    s = crediti._stato(preferenze.interni(nome), "plus" if nome != "gianni" else "gratis")
    return round(s["batteria_usata"]), int(s["per_tipo"].get("lavoro") or 0)


def esegui(user, testo, **k):
    pid = scaduto(user, testo, 1, esegui=True, **k)
    p = next(x for x in main._manda_promemoria_scaduti() if x["id"] == pid)
    asyncio.run(main._esegui_attivita(p))


esegui("paola", "riassumi le notizie")
ver(usati("paola") == (1, 1), "attivita' di chi ha un piano: 1 credito, segnato tra i lavori in sottofondo", usati("paola"))
ver(domande[-1] == ("paola", "lavoro"), "e Jack lavora per lei", domande[-1:])
conv = storage.elenca_conversazioni("paola")
ver(conv and storage.messaggi(conv[0]["id"])[-1]["content"] == "ecco fatto", "il risultato e' in una chat nuova")

RISPOSTA["errore"] = RuntimeError("AI giu'")
prove.clear()
esegui("paola", "riassumi le notizie di nuovo")
ver(usati("paola") == (1, 1), "attivita' fallita: il credito torna indietro", usati("paola"))
ver(any("Non sono riuscito" in x[2] for x in prove), "e arriva l'avviso che non e' riuscita", prove)
RISPOSTA["errore"] = None

RISPOSTA["testo"] = "Costa ancora 95 €.\nESITO: NO"
esegui("paola", compiti.componi("Controlla il prezzo del volo", "scende sotto 80 €"), ripeti="ore")
ver(usati("paola") == (2, 2), "«avvisami se» che controlla e tace: il controllo e' stato fatto, 1 credito", usati("paola"))
RISPOSTA["testo"] = "ecco fatto"

n = len(domande)
esegui("gianni", "riassumi le notizie")
ver(usati("gianni") == (0, 0) and len(domande) == n + 1, "su Gratis: nessun credito tolto, l'attivita' si fa lo stesso", usati("gianni"))


def svuota(dati):
    s = crediti._stato(dati, "plus")
    s.update(batteria_usata=float(crediti.CREDITI["plus"]["batteria"]), batteria_fine=ADESSO[0] + 3600)
    dati[crediti._CHIAVE] = s


preferenze.aggiorna_interni("enzo", svuota)


def finiti(nome):
    return crediti.fermo(nome) is not None


ver(finiti("enzo") and not finiti("paola"), "enzo ha finito i crediti, paola no")
prima, n = usati("enzo"), len(domande)
riparte_alle = crediti.fermo("enzo")[1]
prove.clear()
esegui("enzo", "riassumi le notizie")
dopo = [p for p in promemoria.elenca("enzo") if promemoria.da_eseguire(p) == "riassumi le notizie"]
ver(usati("enzo") == prima and len(domande) == n, "a limite finito l'attivita' non la fanno i modelli gratuiti", usati("enzo"))
ver(len(dopo) == 1 and 0 < datetime.fromisoformat(dopo[0]["quando"]).timestamp() - riparte_alle < 120, "si rimanda a quando il limite riparte", (dopo, riparte_alle))
ver(len(prove) == 1 and "appena riparte" in prove[0][2], "e lo si dice, una volta", prove)
esegui("enzo", compiti.componi("Controlla il prezzo del volo", "scende sotto 80 €"), ripeti="ore")
ver(len(domande) == n and len(prove) == 1, "un «avvisami se» salta il giro senza dire niente: ricontrolla dopo", prove)
esegui("enzo", "le notizie di ogni ora", ripeti="ore")
ver(len(domande) == n and not [p for p in promemoria.elenca("enzo") if promemoria.da_eseguire(p) == "le notizie di ogni ora" and not promemoria.ripetizione(p)],
    "e chi si ripete prima che il limite riparta non si accumula", [p["testo"] for p in promemoria.elenca("enzo")])
ADESSO[0] = riparte_alle + 60
asyncio.run(main._esegui_attivita(dopo[0]))
ver(len(domande) == n + 1 and usati("enzo") == (1, 1), "ripartito il limite si fa, e conta come le altre", usati("enzo"))

vera_prenota, n, prima = crediti.prenota_messaggio, len(domande), usati("paola")


def prenota_rotta(*a, **k):
    raise RuntimeError("database giu'")


crediti.prenota_messaggio = prenota_rotta
try:
    esegui("paola", "riassumi col database giu'")
finally:
    crediti.prenota_messaggio = vera_prenota
ver(len(domande) == n + 1 and usati("paola") == prima, "se il conto dei crediti non risponde l'attivita' parte lo stesso")

# ================================================================ 3. allo spegnimento: i minuti di utilizzo in memoria
def secondi_salvati():
    return sum((preferenze.interni("paola").get("_uso") or {}).values())


dispositivi.segna("paola", "disp-1", "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", 30)  # il primo battito si salva subito
dispositivi.segna("paola", "disp-1", "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", 60)  # i successivi dopo 10 minuti
ver(secondi_salvati() == 30, "il secondo battito e' ancora solo in memoria", secondi_salvati())
main._salva_lavori_a_meta()
ver(secondi_salvati() == 90, "allo spegnimento il server salva i minuti ancora in memoria", secondi_salvati())
ver("_salva_lavori_a_meta" in [f.__name__ for f in main.app.router.on_shutdown], "ed e' agganciato allo spegnimento del server")
vera_salva = dispositivi.salva_in_sospeso


def salva_rotta(*a, **k):
    raise RuntimeError("database giu'")


dispositivi.salva_in_sospeso = salva_rotta
try:
    main._salva_lavori_a_meta()
    ver(True, "se il salvataggio fallisce lo spegnimento va avanti lo stesso")
except Exception as exc:  # noqa: BLE001
    ver(False, "se il salvataggio fallisce lo spegnimento va avanti lo stesso", repr(exc))
finally:
    dispositivi.salva_in_sospeso = vera_salva

# ================================================================ 4. un solo ciclo tiene sveglio il server
avvio = inspect.getsource(main._avvia_ciclo_promemoria)
ver(avvio.count("_ciclo_resta_acceso()") == 1 and "_ciclo_sveglia" not in avvio and not hasattr(main, "_ciclo_sveglia"),
    "all'avvio parte un solo ciclo che tiene sveglio il server")
ver(asyncio.run(asyncio.wait_for(main._ciclo_resta_acceso(), 5)) is None, "sul PC (senza indirizzo pubblico) non parte nemmeno")
toccati, attese = [], []


class ClienteFinto:
    def __init__(self, **k):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def get(self, indirizzo):
        toccati.append(indirizzo)
        if len(toccati) == 1:
            raise RuntimeError("rete giu'")  # un tocco perso non ferma il ciclo


vera_attesa, vero_cliente = asyncio.sleep, main.httpx.AsyncClient


async def attesa_finta(secondi):
    attese.append(secondi)
    if len(attese) > 3:
        raise asyncio.CancelledError
    await vera_attesa(0)


os.environ["RENDER_EXTERNAL_URL"] = "https://jack.esempio.it/"
asyncio.sleep, main.httpx.AsyncClient = attesa_finta, ClienteFinto
try:
    asyncio.run(main._ciclo_resta_acceso())  # nessuna AI: un server dimenticato, si deve addormentare
    ver(toccati == [] and attese == [], "un server senza nessuna AI non si tiene sveglio", toccati, attese)
    main.config.GROQ_API_KEY = "chiave-finta"  # ne basta una, anche di riserva: il Jack vero non si addormenta mai
    asyncio.run(main._ciclo_resta_acceso())
except asyncio.CancelledError:
    pass
finally:
    asyncio.sleep, main.httpx.AsyncClient = vera_attesa, vero_cliente
    os.environ["RENDER_EXTERNAL_URL"] = ""
    main.config.GROQ_API_KEY = ""
ver(toccati == ["https://jack.esempio.it/salute"] * 3 and attese[:3] == [540] * 3,
    "sul server pubblico: si tocca da solo su /salute ogni 9 minuti, anche dopo un tocco fallito", toccati, attese)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
