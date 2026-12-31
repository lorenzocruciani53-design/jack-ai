"""Voce: tetto del giorno per persona (caratteri letti ad alta voce e minuti di audio ascoltati), largo per chi ha
un piano a pagamento e basso per il Gratis; il conto sta in memoria e non legge il database a ogni frase; quando
parla la voce di riserva l'app lo viene a sapere. Niente servizi veri: voce, trascrizione e rete sono finte."""
import asyncio, os, pathlib, sys, tempfile, threading, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test userebbe i servizi veri.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", NVIDIA_NIM_API_KEY="", ANTHROPIC_API_KEY="",
                  CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="",
                  BREVO_API_KEY="", RESEND_API_KEY="", AMMINISTRATORI="", PIANI_ASSEGNATI="")
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
from app import config, interprete, main, piani, preferenze, rotte_voce as rv, users, voce
import in_prova; in_prova.account_registrati()  # chi si registra qui ha ancora la prova di Plus in corso  # noqa: E402,E702
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


chiamate = {"parla": 0, "trascrivi": 0, "interprete": 0}
audio_finto = [b"ID3finto"]      # mp3 = voce di riserva; b"RIFF..." = la voce scelta
filo_del_ciclo = []
rompi_voce = [False]


async def finta_parla(testo, voce_scelta="", velocita="normale"):
    filo_del_ciclo.append(threading.current_thread())
    if rompi_voce[0]:
        raise voce.VoceError("La voce non è disponibile in questo momento: riprova tra poco.")
    if not voce.testo_parlabile(testo):
        raise voce.VoceError("Niente da leggere.")
    chiamate["parla"] += 1
    return audio_finto[0]


async def finta_trascrivi(dati, nome="voce.webm", lingua="auto"):
    if rompi_voce[0]:
        raise voce.VoceError("Capire la voce non è ancora attivo su questo Jack.")
    chiamate["trascrivi"] += 1
    return "ciao Jack"


async def finto_interprete(testo, lingua):
    chiamate["interprete"] += 1
    return b"ID3finto"

veri = (voce.parla, voce.trascrivi, interprete.parla)
voce.parla, voce.trascrivi, interprete.parla = finta_parla, finta_trascrivi, finto_interprete

# Quante volte si va a vedere il piano (cioe' il database), e in quale filo.
letture = {"n": 0, "fili": []}
carica_vero = rv._carica_uso_voce


def carica_contato(user, vecchio):
    letture["n"] += 1
    letture["fili"].append(threading.current_thread())
    return carica_vero(user, vecchio)

rv._carica_uso_voce = carica_contato


def entra(nome):
    users.registra(nome, f"{nome}@esempio.it", "password-123", confermata=True)
    c = TestClient(main.app, follow_redirects=False)
    c.post("/login", data={"username": f"{nome}@esempio.it", "password": "password-123"})
    return c


def nuovo_minuto():
    rv._VOCE_USO.clear()  # il limite al minuto e' un'altra cosa (tests/test_voce_limiti.py)


# --- chi e' chi: Gratis (prova gia' finita), a pagamento (abbonamento attivo), chi gestisce Jack
ieri = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
tra_un_mese = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
gino = entra("gino.gratis")
preferenze.aggiorna_interni("gino.gratis", lambda d: d.__setitem__("_prova", {"piano": "plus", "fino": ieri, "iniziata": ieri}))
paola = entra("paola.paga")
preferenze.aggiorna_interni("paola.paga", lambda d: d.update(
    _prova={"piano": "plus", "fino": ieri, "iniziata": ieri},
    _abbonamento={"piano": "plus", "stato": "active", "fine": tra_un_mese}))
capo = entra("capo.voce")
os.environ["AMMINISTRATORI"] = "capo.voce"
ver(piani.piano_di("gino.gratis") == "gratis" and piani.piano_di("paola.paga") == "plus", "un Gratis e uno che paga",
    piani.piano_di("gino.gratis"), piani.piano_di("paola.paga"))
ver((rv._livello_voce("gino.gratis"), rv._livello_voce("paola.paga"), rv._livello_voce("capo.voce")) == ("gratis", "pagante", "libero"),
    "tre livelli: gratis, pagante, libero (chi gestisce Jack)")
GRATIS, PAGANTE = rv.VOCE_CARATTERI_GIORNO["gratis"], rv.VOCE_CARATTERI_GIORNO["pagante"]
ver(0 < GRATIS < PAGANTE and PAGANTE >= 5 * GRATIS, "caratteri al giorno: basso per il Gratis, largo per chi paga", rv.VOCE_CARATTERI_GIORNO)
ver(0 < rv.VOCE_MINUTI_GIORNO["gratis"] < rv.VOCE_MINUTI_GIORNO["pagante"], "minuti al giorno: lo stesso", rv.VOCE_MINUTI_GIORNO)
ver(GRATIS >= 8000 and rv.VOCE_MINUTI_GIORNO["gratis"] >= 10, "il Gratis puo' comunque fare una conversazione vera")

# --- leggere ad alta voce: il Gratis arriva al tetto, poi un messaggio chiaro
LUNGO = "a" * 5000  # voce.parla ne legge al massimo 4000
ver(len(voce.testo_parlabile(LUNGO)) == 4000, "una lettura lunga conta 4000 caratteri")
quante = -(-GRATIS // 4000)
for i in range(quante):
    r = gino.post("/api/voce/parla", json={"testo": LUNGO, "voce": "gemini-Kore"})
    ver(r.status_code == 200, f"lettura {i + 1} di {quante}: si sente", r.status_code, r.text[:120])
ver(rv._VOCE_GIORNO["gino.gratis"]["caratteri"] == quante * 4000, "il conto e' quello dei caratteri letti", rv._VOCE_GIORNO["gino.gratis"])
prima = chiamate["parla"]
r = gino.post("/api/voce/parla", json={"testo": "Ancora una frase.", "voce": "gemini-Kore"})
errore = (r.json().get("error") or "") if r.status_code == 429 else ""
ver(r.status_code == 429 and r.json().get("limite") == "giorno", "finito il tetto del giorno: 429, e si capisce che e' quello del giorno", r.status_code, r.text[:200])
ver("domani" in errore and "piano" in errore and "scrivere" in errore, "messaggio chiaro: per oggi basta, riprende domani, intanto si scrive", errore)
ver(not any(m in errore.lower() for m in ("google", "gemini", "claude", "gpt", "grok", "edge", "microsoft")), "nessun nome di servizi nel messaggio")
ver(chiamate["parla"] == prima, "e il servizio della voce non viene piu' chiamato")
ver(gino.post("/api/interprete/parla", json={"testo": "Hello", "lingua": "en"}).status_code == 429 and chiamate["interprete"] == 0,
    "vale anche per la voce dell'interprete")
r = gino.post("/api/voce/trascrivi", files={"audio": ("voce.webm", b"\x1aE\xdf\xa3" + b"0" * 600, "audio/webm")})
ver(r.status_code == 200, "l'ascolto ha il suo conto: il microfono va ancora", r.status_code, r.text[:120])

# --- chi paga ha un tetto molto piu' alto; chi gestisce Jack non ne ha
nuovo_minuto()
for _ in range(quante + 1):
    r = paola.post("/api/voce/parla", json={"testo": LUNGO, "voce": "gemini-Kore"})
ver(r.status_code == 200, "chi paga, alla stessa quantita', sente ancora", r.status_code, r.text[:120])
rv._VOCE_GIORNO["paola.paga"]["caratteri"] = PAGANTE
ver(paola.post("/api/voce/parla", json={"testo": "Ciao.", "voce": "gemini-Kore"}).status_code == 429, "ma un tetto ce l'ha anche lui")
r = capo.post("/api/voce/parla", json={"testo": "Ciao.", "voce": "gemini-Kore"})
rv._VOCE_GIORNO["capo.voce"]["caratteri"] = 10 * PAGANTE
ver(r.status_code == 200 and capo.post("/api/voce/parla", json={"testo": "Ciao.", "voce": "gemini-Kore"}).status_code == 200,
    "chi gestisce Jack non ha tetto")

# --- il conto non legge il database a ogni frase, e mai nel ciclo principale
nuovo_minuto()
ver(letture["n"] == 3, "finora il piano e' stato letto una volta a testa (3 persone, tante richieste)", letture["n"])
for _ in range(20):
    capo.post("/api/voce/parla", json={"testo": "Una frase dopo l'altra.", "voce": "gemini-Kore"})
ver(letture["n"] == 3, "altre 20 frasi: nessuna lettura in piu'", letture["n"])
ver(letture["fili"] and filo_del_ciclo and not set(letture["fili"]) & set(filo_del_ciclo), "la lettura del piano non blocca il ciclo principale (va in un altro filo)")
rv._VOCE_GIORNO["capo.voce"]["letto"] -= rv._PIANO_VALE + 1
capo.post("/api/voce/parla", json={"testo": "Dopo un quarto d'ora.", "voce": "gemini-Kore"})
capo.post("/api/voce/parla", json={"testo": "E subito dopo.", "voce": "gemini-Kore"})
ver(letture["n"] == 4, "ogni tanto il piano si ricontrolla, una volta sola", letture["n"])
os.environ["AMMINISTRATORI"] = ""
rv._VOCE_GIORNO["capo.voce"]["letto"] -= rv._PIANO_VALE + 1
capo.post("/api/voce/parla", json={"testo": "Ora non gestisco piu' Jack.", "voce": "gemini-Kore"})
ver(rv._VOCE_GIORNO["capo.voce"]["livello"] == "pagante" and rv._VOCE_GIORNO["capo.voce"]["caratteri"] > 10 * PAGANTE,
    "al ricontrollo cambia il livello, il conto resta", rv._VOCE_GIORNO["capo.voce"])

# --- si conta quello che si legge davvero, e un tentativo andato a vuoto non consuma niente
nuovo_minuto()
rita = entra("rita.voce")  # appena iscritta: in prova, quindi come chi paga
r = rita.post("/api/voce/parla", json={"testo": "Ecco **il codice**:\n```python\n" + "x = 1\n" * 500 + "```\nFine. Guarda https://esempio.it/pagina"})
contati = rv._VOCE_GIORNO["rita.voce"]["caratteri"]
ver(r.status_code == 200 and 20 < contati < 200, "codice, link e simboli non si contano: solo le parole lette", contati)
ver(rv._VOCE_GIORNO["rita.voce"]["livello"] == "pagante", "chi e' in prova vale come un piano a pagamento")
rompi_voce[0] = True
r = rita.post("/api/voce/parla", json={"testo": LUNGO, "voce": "gemini-Kore"})
ver(r.status_code == 503 and rv._VOCE_GIORNO["rita.voce"]["caratteri"] == contati, "voce ferma: errore, e il conto torna com'era", r.status_code, rv._VOCE_GIORNO["rita.voce"])
r = rita.post("/api/voce/trascrivi", files={"audio": ("voce.webm", b"\x1aE\xdf\xa3" + b"0" * 60000, "audio/webm")})
ver(r.status_code == 503 and rv._VOCE_GIORNO["rita.voce"]["secondi"] == 0, "ascolto fermo: lo stesso", r.status_code, rv._VOCE_GIORNO["rita.voce"])
rompi_voce[0] = False
r = rita.post("/api/voce/parla", json={"testo": "```\nsolo codice\n```"})
ver(r.status_code == 200 and rv._VOCE_GIORNO["rita.voce"]["caratteri"] > contati, "«ti ho scritto del codice in chat» si legge e si conta")
r = rita.post("/api/interprete/parla", json={"testo": "x" * 5000, "lingua": "en"})
ver(r.status_code == 200 and rv._VOCE_GIORNO["rita.voce"]["caratteri"] <= contati + 100 + interprete.MASSIMO_TESTO * 3,
    "l'interprete conta quello che dice davvero (al massimo il suo limite)", rv._VOCE_GIORNO["rita.voce"]["caratteri"])

# --- ascoltare: minuti stimati dal file
def wav(secondi, al_secondo=100):
    testa = bytearray(44)
    testa[:4], testa[8:12] = b"RIFF", b"WAVE"
    testa[28:32] = al_secondo.to_bytes(4, "little")
    return bytes(testa) + b"\0" * (secondi * al_secondo)

ver(abs(rv._secondi_audio(wav(600), "voce.wav") - 600) < 1, "wav: la durata vera")
truccato = bytearray(wav(60, 32000))  # un minuto vero (16 kHz, un canale, 16 bit)...
truccato[22:24], truccato[24:28], truccato[34:36] = (1).to_bytes(2, "little"), (16000).to_bytes(4, "little"), (16).to_bytes(2, "little")
ver(abs(rv._secondi_audio(bytes(truccato), "voce.wav") - 60) < 1, "wav con l'intestazione completa: la durata vera")
truccato[28:32] = (0xFFFFFFFF).to_bytes(4, "little")  # ...che dichiara un numero enorme di byte al secondo per sembrare cortissimo
ver(abs(rv._secondi_audio(bytes(truccato), "voce.wav") - 60) < 1, "wav con i «byte al secondo» truccati: conta lo stesso un minuto",
    rv._secondi_audio(bytes(truccato), "voce.wav"))
ver(abs(rv._secondi_audio(b"\x1aE\xdf\xa3" + b"0" * 59996, "voce.m4a") - 10) < 0.1, "webm: circa 6 KB al secondo (conta il file, non il nome)")
ver(abs(rv._secondi_audio(b"\0\0\0\x1cftypM4A " + b"0" * 159988, "voce.webm") - 10) < 0.1, "mp4 (iPhone): circa 16 KB al secondo")
ver(abs(rv._secondi_audio(b"0" * 32000, "voce.m4a") - 2) < 0.1 and abs(rv._secondi_audio(b"0" * 12000, "") - 2) < 0.1, "se non si capisce dal file: dal nome")
nuovo_minuto()
minuti = rv.VOCE_MINUTI_GIORNO["gratis"]
rv._VOCE_GIORNO["gino.gratis"]["secondi"] = 0
pezzo = wav(600)  # dieci minuti
for i in range(-(-minuti // 10)):
    r = gino.post("/api/voce/trascrivi", files={"audio": ("voce.wav", pezzo, "audio/wav")})
    ver(r.status_code == 200 and r.json().get("testo") == "ciao Jack", f"ascolto {i + 1}: trascritto", r.status_code, r.text[:120])
prima = chiamate["trascrivi"]
r = gino.post("/api/voce/trascrivi", files={"audio": ("voce.wav", wav(5), "audio/wav")})
errore = (r.json().get("error") or "") if r.status_code == 429 else ""
ver(r.status_code == 429 and r.json().get("limite") == "giorno" and chiamate["trascrivi"] == prima, "finiti i minuti del giorno: 429, niente trascrizione", r.status_code, r.text[:200])
ver("domani" in errore and "microfono" in errore and "scrivere" in errore, "messaggio chiaro anche per il microfono", errore)
r = gino.post("/api/voce/trascrivi", data={"richiamo": "1"}, files={"audio": ("voce.webm", b"\x1aE\xdf\xa3" + b"0" * 600, "audio/webm")})
ver(r.status_code == 200, "«Ehi Jack» ha il suo tetto a parte (frasi di pochi secondi)", r.status_code)
lungo = b"\x1aE\xdf\xa3" + b"0" * 200_000  # mezzo minuto di audio mandato come se fosse «Ehi Jack»
prima = chiamate["trascrivi"]
r = gino.post("/api/voce/trascrivi", data={"richiamo": "1"}, files={"audio": ("voce.webm", lungo, "audio/webm")})
ver(r.status_code == 429 and r.json().get("limite") == "giorno" and chiamate["trascrivi"] == prima,
    "un audio lungo spacciato per «Ehi Jack» non salta il tetto dei minuti", r.status_code, r.text[:160])
r = paola.post("/api/voce/trascrivi", files={"audio": ("voce.wav", pezzo, "audio/wav")})
ver(r.status_code == 200, "chi paga ascolta ancora")
prima = rv._VOCE_GIORNO["paola.paga"]["secondi"]
r = paola.post("/api/voce/trascrivi", data={"richiamo": "1"}, files={"audio": ("voce.webm", lungo, "audio/webm")})
in_piu = rv._VOCE_GIORNO["paola.paga"]["secondi"] - prima
ver(r.status_code == 200 and 20 < in_piu < 30, "e finisce sul conto dei minuti solo quello che avanza da una frase breve", r.status_code, in_piu)
r = paola.post("/api/voce/trascrivi", data={"richiamo": "1"}, files={"audio": ("voce.m4a", b"\0\0\0\x1cftypM4A " + b"0" * 96_000, "audio/mp4")})
ver(r.status_code == 200 and rv._VOCE_GIORNO["paola.paga"]["secondi"] - prima == in_piu,
    "una frase vera di tre secondi (anche col file piu' pesante) non conta niente", rv._VOCE_GIORNO["paola.paga"]["secondi"] - prima)

# --- chi arriva al tetto e prende un piano non aspetta un quarto d'ora: il piano si ricontrolla entro un minuto
nuovo_minuto()
ugo = entra("ugo.tetto")
preferenze.aggiorna_interni("ugo.tetto", lambda d: d.__setitem__("_prova", {"piano": "plus", "fino": ieri, "iniziata": ieri}))
ugo.post("/api/voce/parla", json={"testo": "Ciao.", "voce": "gemini-Kore"})
rv._VOCE_GIORNO["ugo.tetto"]["caratteri"] = GRATIS
prima = letture["n"]
for _ in range(5):
    r = ugo.post("/api/voce/parla", json={"testo": "Mi senti?", "voce": "gemini-Kore"})
ver(rv._VOCE_GIORNO["ugo.tetto"]["livello"] == "gratis" and r.status_code == 429 and letture["n"] == prima,
    "al tetto, cinque richieste di fila: sempre no, e nessuna lettura del piano in piu'", r.status_code, letture["n"] - prima)
rv._VOCE_GIORNO["ugo.tetto"]["letto"] -= rv._PIANO_AL_TETTO + 1
for _ in range(5):
    r = ugo.post("/api/voce/parla", json={"testo": "Mi senti?", "voce": "gemini-Kore"})
ver(r.status_code == 429 and letture["n"] == prima + 1, "dopo un minuto il piano si ricontrolla, una volta sola: ancora Gratis, ancora no",
    r.status_code, letture["n"] - prima)
preferenze.aggiorna_interni("ugo.tetto", lambda d: d.__setitem__("_abbonamento", {"piano": "plus", "stato": "active", "fine": tra_un_mese}))
r = ugo.post("/api/voce/parla", json={"testo": "E adesso?", "voce": "gemini-Kore"})
ver(r.status_code == 429 and letture["n"] == prima + 1, "ha appena preso un piano: per qualche secondo ancora no (il piano non si legge a ogni richiesta)",
    r.status_code, letture["n"] - prima)
rv._VOCE_GIORNO["ugo.tetto"]["letto"] -= rv._PIANO_AL_TETTO + 1
r = ugo.post("/api/voce/parla", json={"testo": "E adesso?", "voce": "gemini-Kore"})
ver(r.status_code == 200 and rv._VOCE_GIORNO["ugo.tetto"]["livello"] == "pagante" and letture["n"] == prima + 2,
    "entro un minuto Jack torna a parlare, senza aspettare un quarto d'ora", r.status_code, rv._VOCE_GIORNO["ugo.tetto"], letture["n"] - prima)
ver(rv._VOCE_GIORNO["ugo.tetto"]["caratteri"] == GRATIS + len(voce.testo_parlabile("E adesso?")), "e il conto di oggi resta quello (non riparte da zero)",
    rv._VOCE_GIORNO["ugo.tetto"])
ver(30 <= rv._PIANO_AL_TETTO < rv._PIANO_VALE, "al tetto il piano si ricontrolla piu' spesso del solito, ma mai a ogni richiesta")

# --- il giorno dopo si riparte
nuovo_minuto()
rv._VOCE_GIORNO["gino.gratis"]["giorno"] = "2000-01-01"
ver(gino.post("/api/voce/parla", json={"testo": "Buongiorno.", "voce": "gemini-Kore"}).status_code == 200
    and rv._VOCE_GIORNO["gino.gratis"]["caratteri"] == len("Buongiorno.") and rv._VOCE_GIORNO["gino.gratis"]["secondi"] == 0,
    "il giorno dopo il conto riparte da zero", rv._VOCE_GIORNO.get("gino.gratis"))

# --- il conto si salva ogni tanto (non a ogni frase) e un riavvio del server non lo azzera
scritture = {"n": 0}
aggiorna_vero = preferenze.aggiorna_interni


def aggiorna_contato(user, funzione):
    scritture["n"] += 1
    return aggiorna_vero(user, funzione)


async def conta(user, caratteri=0, secondi=0.0):
    finita = await (rv._voce_finita(user, caratteri) if caratteri else rv._ascolto_finito(user, secondi))
    if rv._SALVATAGGI:
        await asyncio.gather(*list(rv._SALVATAGGI))
    return finita

users.registra("sara.salva", "sara.salva@esempio.it", "password-123", confermata=True)
piani.piano_di("sara.salva")  # la prova gratuita parte (e si scrive) adesso: qui sotto si contano solo le scritture del conto
preferenze.aggiorna_interni = aggiorna_contato
try:
    for _ in range(9):
        asyncio.run(conta("sara.salva", caratteri=500))
    ver(scritture["n"] == 0 and not preferenze.interni("sara.salva").get("_uso_voce"), "poche frasi: nessuna scrittura nel database", scritture)
    asyncio.run(conta("sara.salva", caratteri=600))
    salvato = preferenze.interni("sara.salva").get("_uso_voce") or {}
    ver(scritture["n"] == 1 and salvato.get("caratteri") == 5100, "dopo tanto uso il conto si salva, una volta", scritture, salvato)
    asyncio.run(conta("sara.salva", secondi=400.0))
    ver(scritture["n"] == 2 and (preferenze.interni("sara.salva").get("_uso_voce") or {}).get("secondi") == 400, "anche i minuti ascoltati")
    rv._VOCE_GIORNO.clear()  # come un riavvio del server
    asyncio.run(conta("sara.salva", caratteri=10))
    ver(rv._VOCE_GIORNO["sara.salva"]["caratteri"] == 5110 and rv._VOCE_GIORNO["sara.salva"]["secondi"] == 400,
        "dopo un riavvio si riparte dal conto salvato", rv._VOCE_GIORNO["sara.salva"])
    preferenze.aggiorna_interni("sara.salva", lambda d: d.__setitem__("_uso_voce", {"giorno": "2000-01-01", "caratteri": 99999, "secondi": 9999}))
    rv._VOCE_GIORNO.clear()
    asyncio.run(conta("sara.salva", caratteri=10))
    ver(rv._VOCE_GIORNO["sara.salva"]["caratteri"] == 10, "un conto salvato in un altro giorno non vale")
finally:
    preferenze.aggiorna_interni = aggiorna_vero

# --- i registri in memoria non crescono all'infinito
for i in range(5200):
    rv._VOCE_GIORNO[f"vecchio{i}"] = {"giorno": "2000-01-01", "caratteri": 1, "secondi": 0, "livello": "gratis", "letto": 0, "salvati": (0, 0)}
rv._VOCE_GIORNO["sara.salva"]["letto"] -= rv._PIANO_VALE + 1  # la pulizia si fa quando si rilegge il piano di qualcuno
asyncio.run(conta("sara.salva", caratteri=10))
ver(len(rv._VOCE_GIORNO) < 100, "i conti dei giorni passati si buttano", len(rv._VOCE_GIORNO))
for i in range(5200):
    rv._VOCE_USO[(f"vecchio{i}", "parla")] = [time.monotonic() - 120]
rv._voce_troppo("sara.salva", "parla")
ver(len(rv._VOCE_USO) < 100, "e anche il registro del limite al minuto", len(rv._VOCE_USO))

# --- le 8 voci che diventano 2: l'app lo viene a sapere
nuovo_minuto()
r = rita.post("/api/voce/parla", json={"testo": "Ciao, come stai?", "voce": "gemini-Kore"})
ver(r.status_code == 200 and r.headers.get("x-jack-voce") == "riserva" and r.headers["content-type"].startswith("audio/mpeg"),
    "ha parlato la voce di riserva: la risposta lo dice", dict(r.headers))
audio_finto[0] = b"RIFF" + b"\0" * 60
r = rita.post("/api/voce/parla", json={"testo": "Ciao, come stai?", "voce": "gemini-Kore"})
ver(r.status_code == 200 and "x-jack-voce" not in r.headers and r.headers["content-type"].startswith("audio/wav"),
    "ha parlato la voce scelta: nessun avviso", dict(r.headers))
ver(voce.di_riserva(b"ID3...") and not voce.di_riserva(b"RIFF....") and not voce.di_riserva(b""), "di_riserva riconosce l'audio")
d = rita.get("/api/voce/voci").json()
ver(len(d["voci"]) == 8 and d["riserva"] is True, "senza la chiave delle voci naturali l'elenco dice che si sente la riserva", d.get("riserva"))


class RispostaFinta:
    def __init__(self, stato, corpo=None):
        self.status_code, self._corpo = stato, corpo or {}

    def json(self):
        return self._corpo


risposta_finta = [RispostaFinta(404)]


class ReteFinta:
    def __init__(self, *a, **k):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def post(self, *a, **k):
        if isinstance(risposta_finta[0], Exception):
            raise risposta_finta[0]
        return risposta_finta[0]


voce.parla = veri[0]
rete_vera, chiave_vera = voce.httpx.AsyncClient, config.GOOGLE_API_KEY
voce.httpx.AsyncClient, config.GOOGLE_API_KEY = ReteFinta, "chiave-finta"
try:
    voce._gemini_fermo_fino = 0.0
    ver(voce.naturali_disponibili() and rita.get("/api/voce/voci").json()["riserva"] is False, "con la chiave e il servizio che va: voci naturali")
    ver(asyncio.run(voce._parla_gemini("ciao", "gemini-Kore")) is None, "modello o chiave sbagliati (404): parla la riserva")
    ferma = voce._gemini_fermo_fino - time.time()
    ver(500 < ferma <= 600 and not voce.naturali_disponibili(), "e non si riprova ogni minuto: dieci minuti, e l'app sa che e' riserva", ferma)
    ver(rita.get("/api/voce/voci").json()["riserva"] is True, "l'elenco delle voci lo dice")
    voce._gemini_fermo_fino = 0.0
    risposta_finta[0] = RispostaFinta(500)
    asyncio.run(voce._parla_gemini("ciao", "gemini-Kore"))
    ferma = voce._gemini_fermo_fino - time.time()
    ver(30 < ferma <= 60 and voce.naturali_disponibili(), "un intoppo di un momento (500): un minuto, senza allarmi", ferma)
    voce._gemini_fermo_fino = 0.0
    risposta_finta[0] = RispostaFinta(429, {"error": {"details": [{"retryDelay": "3600s"}]}})
    asyncio.run(voce._parla_gemini("ciao", "gemini-Kore"))
    ferma = voce._gemini_fermo_fino - time.time()
    ver(3500 < ferma <= 3600 and not voce.naturali_disponibili(), "quota finita: fino a quando dice il servizio", ferma)
    voce._gemini_fermo_fino = 0.0
    risposta_finta[0] = RispostaFinta(429, {"error": "troppe richieste"})
    ver(asyncio.run(voce._parla_gemini("ciao", "gemini-Kore")) is None and 0 < voce._gemini_fermo_fino - time.time() <= 60,
        "risposta strana del servizio: nessun errore, parla la riserva")
    voce._gemini_fermo_fino = 0.0
    risposta_finta[0] = voce.httpx.ConnectError("rete giu'")
    ver(asyncio.run(voce._parla_gemini("ciao", "gemini-Kore")) is None and 0 < voce._gemini_fermo_fino - time.time() <= 30,
        "rete che non risponde: mezzo minuto di riserva")
finally:
    voce.httpx.AsyncClient, config.GOOGLE_API_KEY = rete_vera, chiave_vera
    voce._gemini_fermo_fino = 0.0
    voce.parla, voce.trascrivi, interprete.parla = veri
    rv._carica_uso_voce = carica_vero

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
