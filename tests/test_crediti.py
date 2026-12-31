"""Crediti: le sei ore che ripartono tutte insieme, settimana che riparte lunedi', il credito comprato che non si
consuma da solo, Claude solo da Plus in su e pagato coi crediti, nessun limite per gli amministratori, e la chat che si ferma con un messaggio chiaro."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", PIANI_ASSEGNATI="pietro:pro,mara:max", ANTHROPIC_API_KEY="", CLAUDE_TETTO_MESE="1000")
os.environ["AMMINISTRATORI"] = "capo"
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import asyncio
import threading
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from fastapi.testclient import TestClient
from app import main, users, piani, preferenze, ai_router, crediti, provider_claude, config
import in_prova; in_prova.account_registrati()  # chi si registra qui ha ancora la prova di Plus in corso  # noqa: E402,E702
from app import pagamenti as _pagamenti
_pagamenti.vendita_aperta = lambda: True  # qui si prova l'uso pieno di Plus: la prova prima che si venda e' in test_prova_stretta.py

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

for nome in ("gina", "paolo", "pietro", "capo", "mara", "folla", "lia"):
    users.registra(nome, f"{nome}@prova.it", "segreta123", confermata=True)
finita = {"piano": "plus", "fino": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()}
for nome in ("gina", "folla", "lia"):
    preferenze.aggiorna_interni(nome, lambda d: d.__setitem__("_prova", dict(finita)))

ADESSO = [datetime(2030, 3, 13, 9, 0, tzinfo=piani._fuso()).timestamp()]  # mercoledi' mattina: niente cambio di settimana
# Le regole della batteria e della settimana provate coi numeri piccoli del Gratis di prima (30 ogni 6 ore, 200 a
# settimana, 50 al giorno): quelli veri di adesso (50 al giorno, e basta) li prova test_soglia_gratis.py.
crediti.CREDITI["gratis"] = {"batteria": 30, "settimana": 200, "giorno": 50}
crediti._ora = lambda: ADESSO[0]

def manda(nome, n):
    fatti, errore = 0, None
    for _ in range(n):
        try:
            crediti.prenota_messaggio(nome); fatti += 1
        except crediti.Esauriti as exc:
            errore = str(exc); break
    return fatti, errore

# --- Gratis: 30 crediti nella batteria, poi si aspetta; niente Claude.
chk("gina e' su Gratis", piani.piano_di("gina") == "gratis")
fatti, errore = manda("gina", 40)
chk("Gratis: 30 messaggi di fila", fatti == 30, fatti)
chk("Gratis: il 31esimo no, e dice quando riparte", errore == "Hai finito l'uso di queste ore: riparte alle 15:00.", errore)
ADESSO[0] += 3 * 3600  # le sei ore cominciano col primo messaggio e ripartono tutte insieme: a meta' non torna niente
fatti, _ = manda("gina", 40)
chk("dopo 3 ore si e' ancora fermi, non un messaggio ogni tanto", fatti == 0, fatti)
s = crediti.stato("gina")
chk("stato: fermo sulle ore, riparte sei ore dopo il primo messaggio", s["batteria_rimasti"] == 0 and s["settimana_rimasti"] == 170
    and s["batteria_piena"] == "alle 15:00" and s["fermo"] == {"quale": "ore", "riparte_ts": int(ADESSO[0] + 3 * 3600)}, s)
ADESSO[0] += 3 * 3600
s = crediti.stato("gina")
chk("dopo 6 ore si riparte da zero", s["batteria_rimasti"] == 30 and s["batteria_piena"] == "" and s["fermo"] is None, s)
preferenze.aggiorna_interni("gina", lambda d: d["_crediti"].__setitem__("settimana_usati", 195))
fatti, errore = manda("gina", 30)
chk("la settimana finisce a 200 anche con la batteria piena, e lo dice", fatti == 5 and "settimana" in errore and "lunedì" in errore, (fatti, errore))
preferenze.aggiorna_interni("gina", lambda d: d["_crediti"].update(settimana="2020-W01", giorno="2020-01-01"))  # anche il tetto del giorno (50) e' pieno
chk("settimana nuova: si riparte", manda("gina", 1)[0] == 1)

chk("il credito si puo' avere anche con Gratis", crediti.aggiungi_extra("lia", 500) == 500)
manda("lia", 30)
fatti, errore = manda("lia", 1)
chk("Gratis: i messaggi non consumano il credito", fatti == 0 and errore, errore)
s = crediti.stato("lia")
chk("stato: il credito e' ancora tutto li'", s["extra"] == 500 and "extra_utili" not in s, s)

# --- Claude solo da Plus in su, anche con la chiave.
config.ANTHROPIC_API_KEY = "finta"
async def claude_per(nome):
    await crediti.inizia(nome)
    return provider_claude.disponibile()
chk("Gratis: niente Claude", asyncio.run(claude_per("gina")) is False)
chk("paolo ha la prova di Plus", piani.piano_di("paolo") == "plus")
chk("Plus: Claude si'", asyncio.run(claude_per("paolo")) is True)
chk("amministratore: Claude si'", asyncio.run(claude_per("capo")) is True)
chk("banco di prova: mai il modello a pagamento", asyncio.run(claude_per("banco_jack")) is False)
chk("senza utente noto: niente modello a pagamento", asyncio.run(claude_per("")) is False)

# --- Claude costa quanto costa davvero: 1 credito ogni 0,001 $.
def settimana_usati(nome):
    return int(preferenze.interni(nome).get("_crediti", {}).get("settimana_usati") or 0)
async def risposta_claude(nome, costo):
    await crediti.inizia(nome)
    await crediti.addebita_dollari(costo)
    return crediti.claude_permesso()
prima = settimana_usati("paolo")
asyncio.run(risposta_claude("paolo", 0.0523))
chk("una risposta da 0,0523 $ toglie 53 crediti", settimana_usati("paolo") - prima == 53, settimana_usati("paolo") - prima)
prima = settimana_usati("paolo")
asyncio.run(risposta_claude("paolo", 0.00001))
chk("anche una piccolissima ne toglie 1", settimana_usati("paolo") - prima == 1)
asyncio.run(risposta_claude("capo", 5.0))
chk("amministratore: niente conto", settimana_usati("capo") == 0)
asyncio.run(risposta_claude("banco_jack", 5.0))
chk("banco di prova: niente conto", preferenze.interni("banco_jack").get("_crediti") is None)

# Claude vero (finto): la spesa letta dalla risposta va nei crediti di chi la usa.
class _Flusso:
    async def __aenter__(self): return self
    async def __aexit__(self, *a): return False
    def __aiter__(self): return self
    async def __anext__(self): raise StopAsyncIteration
    async def get_final_message(self):
        return SimpleNamespace(usage=SimpleNamespace(input_tokens=10000, output_tokens=1000, cache_read_input_tokens=0, cache_creation_input_tokens=0),
                               stop_reason="end_turn", content=[SimpleNamespace(type="text", text="fatto")], model="claude-opus-5-6")
provider_claude._client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(stream=lambda **k: _Flusso())))
async def chiama_claude(nome):
    await crediti.inizia(nome)
    return await provider_claude.chiama([{"role": "user", "content": "ciao"}])
prima = settimana_usati("paolo")
r = asyncio.run(chiama_claude("paolo"))
chk("Claude: 10k in + 1k out di Opus = 0,06 $ = 60 crediti", settimana_usati("paolo") - prima == 60 and r["choices"][0]["message"]["content"] == "fatto",
    settimana_usati("paolo") - prima)
try:
    asyncio.run(chiama_claude("gina")); chk("Gratis non chiama Claude", False)
except provider_claude.ClaudeNonDisponibile:
    chk("Gratis non chiama Claude", True)

# Finiti a meta' lavoro: dal passo dopo i modelli gratuiti, e il messaggio dopo si ferma.
async def lavoro_lungo():
    await crediti.inizia("paolo")
    await crediti.addebita_dollari(2.0)
    return crediti.claude_permesso()
chk("crediti finiti a meta': Claude si spegne", asyncio.run(lavoro_lungo()) is False)
crediti.aggiungi_extra("paolo", 2000)
fatti, errore = manda("paolo", 1)
chk("Plus finito: ci si ferma finche' riparte, niente risposte piu' semplici", fatti == 0 and errore == "Hai finito l'uso di questa settimana: riparte lunedì."
    and asyncio.run(claude_per("paolo")) is False, (fatti, errore))
chk("e il credito comprato non si tocca", crediti.stato("paolo")["extra"] == 2000, crediti.stato("paolo"))
chk("settimana finita: niente «a questo ritmo»", crediti.stato("paolo")["previsione"] == "" and not crediti.stato("paolo")["settimana_finisce_ts"], crediti.stato("paolo"))
chk("a limite finito nessun avviso in piu': lo dice la scheda", not [a for a in crediti.avvisi("paolo") if a["tipo"] == "crediti"], crediti.avvisi("paolo"))
ADESSO[0] += 24 * 3600
chk("il giorno dopo e' ancora ferma la settimana", manda("paolo", 1)[0] == 0 and crediti.stato("paolo")["fermo"]["quale"] == "settimana")
ADESSO[0] -= 24 * 3600
preferenze.aggiorna_interni("paolo", lambda d: d["_crediti"].update(settimana_usati=100, batteria_usata=359, batteria_fine=ADESSO[0] + 3600))
chk("finite le ore: riparte quando finiscono le sei ore", manda("paolo", 5)[0] == 1 and crediti.fermo("paolo") == ("ore", ADESSO[0] + 3600), crediti.fermo("paolo"))
async def chi_e(nome):
    await crediti.inizia(nome)
    return crediti.chi_scrive()
chi = asyncio.run(chi_e("paolo"))
chk("a limite appena finito la risposta gia' cominciata arriva in fondo", chi["fermo"] and chi["claude"] and chi["disponibili"] == 0 and 0 < chi["in_fondo"] <= 54, chi)
ADESSO[0] += 3601
chk("alla fine delle sei ore si scrive di nuovo", manda("paolo", 1)[0] == 1 and crediti.fermo("paolo") is None and crediti.stato("paolo")["batteria_rimasti"] == 359)
ADESSO[0] -= 3601

# I messaggi che non contano: saluti (non all'infinito) e il primo «Rigenera» di ogni risposta. A limite finito ci si ferma lo stesso.
prima = settimana_usati("pietro")
for _ in range(crediti.SALUTI_AL_GIORNO):
    crediti.prenota_messaggio("pietro", regalo="saluto")
chk("i saluti non contano", settimana_usati("pietro") == prima, settimana_usati("pietro") - prima)
crediti.prenota_messaggio("pietro", regalo="saluto")
chk("ma non all'infinito: dopo venti al giorno contano", settimana_usati("pietro") == prima + 1)
crediti.prenota_messaggio("pietro", regalo="rigenera:chat1:2")
chk("il primo «Rigenera» non conta", settimana_usati("pietro") == prima + 1)
crediti.restituisci_messaggio("pietro")
chk("Jack non risponde: torna il regalo, non un credito", settimana_usati("pietro") == prima + 1)
crediti.prenota_messaggio("pietro", regalo="rigenera:chat1:2")
crediti.prenota_messaggio("pietro", regalo="rigenera:chat1:2")
chk("il secondo della stessa risposta si'", settimana_usati("pietro") == prima + 2, settimana_usati("pietro") - prima)
crediti.prenota_messaggio("pietro", regalo="rigenera:chat1:4")
chk("quello di un'altra risposta no", settimana_usati("pietro") == prima + 2)
ADESSO[0] += 26 * 3600  # un altro giorno: i saluti ricominciano
crediti.prenota_messaggio("pietro", regalo="saluto")
crediti.restituisci_messaggio("pietro")
dati = preferenze.interni("pietro")["_crediti"]
chk("un saluto a cui Jack non risponde torna, e i «Rigenera» gia' usati restano usati", dati["saluti"] == 0 and dati["rigenerate"] == ["rigenera:chat1:2", "rigenera:chat1:4"], dati)
ADESSO[0] -= 26 * 3600
preferenze.aggiorna_interni("pietro", lambda d: d["_crediti"].update(batteria_usata=crediti.CREDITI["pro"]["batteria"], batteria_fine=ADESSO[0] + 60))
try:
    crediti.prenota_messaggio("pietro", regalo="saluto"); chk("a limite finito nemmeno i saluti", False)
except crediti.Esauriti as exc:
    chk("a limite finito nemmeno i saluti", exc.quale == "ore" and exc.per_la_pagina()["riparte_ts"] == int(ADESSO[0] + 60), exc.per_la_pagina())
preferenze.aggiorna_interni("pietro", lambda d: d["_crediti"].update(batteria_usata=0, batteria_fine=0))

# Max: niente piano sopra da proporre.
preferenze.aggiorna_interni("mara", lambda d: d.__setitem__("_crediti", {"settimana": crediti._settimana(), "settimana_usati": 17000, "batteria_usata": 0, "batteria_ora": ADESSO[0], "giorno": crediti._oggi()}))
fatti, errore = manda("mara", 1)
chk("Max finito: si dice solo quando riparte", fatti == 0 and "lunedì" in errore and "passare" not in errore and "uso extra" not in errore, errore)
chk("Max: 17000 a settimana, senza ore", crediti.CREDITI["max"] == {"batteria": 17000, "settimana": 17000, "ore": 0})

# Amministratore: mai fermato.
chk("amministratore: 3000 messaggi senza fermarsi", manda("capo", 3000)[0] == 3000)
chk("amministratore: stato senza limiti", crediti.stato("capo")["senza_limiti"] is True)

# Restituzione e messaggi insieme.
prima = settimana_usati("pietro")
crediti.prenota_messaggio("pietro"); crediti.restituisci_messaggio("pietro")
chk("il credito torna se Jack non risponde", settimana_usati("pietro") == prima)
riusciti = []
def prova():
    try:
        crediti.prenota_messaggio("folla"); riusciti.append(1)
    except crediti.Esauriti:
        pass
fili = [threading.Thread(target=prova) for _ in range(45)]
[f.start() for f in fili]; [f.join() for f in fili]
chk("45 messaggi insieme su Gratis: passano esattamente 30", len(riusciti) == 30, len(riusciti))

# --- La chat: 429 chiaro coi crediti finiti, credito restituito se Jack non risponde.
risposte = []
async def finta_chat(history, msg, **k):
    risposte.append(msg)
    if msg == "rompi":
        raise ai_router.AIRouterError("giu'")
    return {"reply": "ok"}
ai_router.chat_completion = finta_chat
c = TestClient(main.app)
chk("login pietro", c.post("/login", data={"username": "pietro", "password": "segreta123"}).status_code == 200)
r = c.post("/api/chat", data={"message": "ciao"})
chk("pietro (Pro) scrive", r.status_code == 200 and r.json().get("reply") == "ok", r.text[:200])
prima = settimana_usati("pietro")
r = c.post("/api/chat", data={"message": "rompi"})
chk("Jack non risponde: credito restituito", r.status_code == 502 and settimana_usati("pietro") == prima, (r.status_code, settimana_usati("pietro"), prima))
preferenze.aggiorna_interni("pietro", lambda d: d["_crediti"].update(settimana_usati=8500, semplici=50))
r = c.post("/api/chat", data={"message": "ancora"})
chk("crediti finiti: 429 col messaggio e il segnale per la chat", r.status_code == 429 and r.json().get("crediti_finiti") and "lunedì" in r.json()["error"]
    and r.json()["quale"] == "settimana" and r.json()["riparte_ts"] > 0, r.text[:300])
chk("crediti finiti: Jack non viene nemmeno chiamato", risposte.count("ancora") == 0)
a = c.get("/api/whoami").json()
cr = a.get("crediti", {})
chk("whoami: barre, extra e regole", cr.get("settimana_rimasti") == 0 and cr.get("piani", {}).get("plus", {}).get("settimana") == 1800
    and cr.get("ore_batteria") == 4 and len(cr.get("pacchetti", [])) == 3 and "extra" in cr, cr)

print("\nTUTTO OK" if ok else "\nCI SONO ERRORI")
sys.exit(0 if ok else 1)
