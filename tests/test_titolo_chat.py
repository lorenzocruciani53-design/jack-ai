"""Il nome delle chat (app/titolo_chat.py): si riscrive a ogni messaggio guardando tutta la chat, corto, nella lingua di chi scrive; quello scelto
dall'utente («rinomina questa chat Sicurezza») non cambia piu' finche' non lo dice lui; i dati di posta e Team restano riservati."""
import asyncio, os, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["DATI_LOCALI_DIR"] = tempfile.mkdtemp()
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test scriverebbe nel database vero.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SECRET_KEY="t", RENDER_EXTERNAL_URL="", JACK_PERSONALE="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", NVIDIA_NIM_API_KEY="", MISTRAL_API_KEY="", CLOUDFLARE_API_TOKEN="",
                  CLOUDFLARE_ACCOUNT_ID="", ANTHROPIC_API_KEY="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", BREVO_API_KEY="",
                  RESEND_API_KEY="", STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", R2_ACCESS_KEY_ID="", AMMINISTRATORI="", PIANI_ASSEGNATI="pia:plus")
from fastapi.testclient import TestClient
from app import ai_router, config, main, storage, titolo_chat, users
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


# --- capire la richiesta
for frase, atteso in {
    "rinomina questa chat sicurezza": ("Sicurezza", True), "Rinomina questa chat in Jack Team": ("Jack Team", True), "Rinomina la chat tipo sicurezza": ("Sicurezza", True),
    "ok, rinomina questa chat come vuoi tu": ("", True), "no, rinomina la chat come vuoi tu": ("", True), "ok, non rinomina la chat come vuoi tu": ("", True),
    "chiama questa chat «Viaggio a Roma» per favore": ("Viaggio a Roma", True), "puoi rinominare questa chat Spese casa?": ("Spese casa", True),
    "dai a questa chat il nome Palestra": ("Palestra", True), "cambia il titolo di questa chat in Esami": ("Esami", True), "Jack, rinominami questa chat: Dieta": ("Dieta", True),
    "Rinomina questa chat Carbonara e poi dimmi la ricetta": ("Carbonara", False), "Come si fa il pesto? Rinomina questa chat Pesto": ("Pesto", False),
    "rename this chat to Holiday plans": ("Holiday plans", True), "renomme cette discussion en Voyage": ("Voyage", True), "renombra este chat a Cocina": ("Cocina", True),
    "scegli tu il nome di questa chat": ("", True), "cambia nome a questa chat, scegli tu": ("", True), "Rinomina questa chat": ("", True),
}.items():
    c = titolo_chat.comando(frase)
    ver(c and (c["nome"], c["solo"]) == atteso, f"«{frase}»", c)
for frase in ("come faccio a rinominare questa chat?", "puoi rinominare questa chat?", "rinomina il file relazione", "rinomina la chat del gruppo calcetto su whatsapp",
              "chiama mamma", "rinomina le foto delle vacanze", "ieri gli ho detto di rinominare questa chat e non l'ha fatto", "chiama la chat di WhatsApp famiglia", "", None):
    ver(titolo_chat.comando(frase) is None, f"«{frase}»: niente", titolo_chat.comando(frase))

# --- pulire quello che scrive l'AI
for grezzo, atteso in {"Ricetta carbonara": "Ricetta carbonara", "Titolo: «Viaggio Lisbona».": "Viaggio Lisbona", "Organizzazione del viaggio a Lisbona con i bambini": "Organizzazione del viaggio",
                       "L'utente vuole un titolo": "", "Okay, the user wants a short title for this conversation about pasta": "", "": "", "**Jack Team**": "Jack Team"}.items():
    ver(titolo_chat.pulisci(grezzo) == atteso, f"titolo da «{grezzo}»", titolo_chat.pulisci(grezzo))
ver(titolo_chat.cenno("ok grazie!") and titolo_chat.cenno("👍") and not titolo_chat.cenno("ok, e i tempi?"), "«ok grazie» non cambia l'argomento")
lunga = [{"role": r, "content": f"{'domanda' if r == 'user' else 'risposta'} numero {i} " + "x " * 200} for i in range(60) for r in ("user", "assistant")]
nota = titolo_chat.appunti(lunga)
ver("domanda numero 0 " in nota and "domanda numero 1 " in nota and "domanda numero 59 " in nota and "altre " in nota and len(nota) < 2_600, "chat lunghissima: l'inizio, la fine, e resta corta", len(nota))

for frase, altra in {"Can you help me plan a trip to Lisbon with my kids?": True, "Hola, ¿cómo puedo quitar una mancha de vino?": True, "Wie schreibe ich eine Kündigung?": True,
                     "京都の旅行計画を手伝ってください": True, "Aide-moi à réviser les fractions pour mon examen": True, "Come si fa la carbonara?": False, "mi aiuti con il file excel?": False,
                     "meteo Roma": False, "Il Team deve avere un piano a parte": False, "ciao": False}.items():
    ver(titolo_chat.straniera(frase) is altra, f"lingua di «{frase}»")

# --- in una chat vera
RISPOSTE, CHIAMATE = [], []


async def servizio(messaggi, riservata=False):
    CHIAMATE.append((messaggi, riservata))
    return RISPOSTE.pop(0) if RISPOSTE else ""

RISERVATO = [False]
VISTI = []


async def jack(storia, messaggio, **k):
    VISTI.append(messaggio)
    return {"reply": "Ecco qua.", **({"riservato": True} if RISERVATO[0] else {})}

ai_router.chiamata_piccola, ai_router.chiamata_di_servizio, ai_router.chat_completion = servizio, servizio, jack
users.registra("nino", "nino@esempio.it", "password-123", confermata=True)

with TestClient(main.app) as c:
    c.post("/login", data={"username": "nino", "password": "password-123"}, follow_redirects=False)

    def scrivi(testo, conv=""):
        r = c.post("/api/chat", data={"message": testo, "conversation_id": conv})
        for _ in range(40):  # il titolo si scrive dopo la risposta
            if not main_lavori():
                break
            c.get("/salute")
        return r.json()

    from app.web_comune import _LAVORI_IN_CORSO

    def main_lavori():
        return [x for x in _LAVORI_IN_CORSO if not x.done()]

    def nome(conv):
        return storage.ottieni_conversazione("nino", conv)["title"]

    RISPOSTE[:] = ["Ricetta carbonara"]
    r = scrivi("Come si fa la carbonara?")
    conv = r.get("conversation_id")
    ver(conv and nome(conv) == "Ricetta carbonara", "primo messaggio: il titolo", r)
    RISPOSTE[:] = ["Cena romana"]
    scrivi("E per dolce, cosa faccio in una cena romana?", conv)
    ver(nome(conv) == "Cena romana", "secondo messaggio: riscritto", nome(conv))
    RISPOSTE[:] = ["Cena romana"]
    scrivi("E il vino?", conv)
    testo = CHIAMATE[-1][0][-1]["content"]
    ver("carbonara" in testo and "Cena romana" in testo and nome(conv) == "Cena romana", "terzo: guarda tutta la chat e il nome di adesso", testo)
    n = len(CHIAMATE)
    scrivi("ok grazie", conv)
    ver(len(CHIAMATE) == n, "«ok grazie»: nessuna chiamata in piu'")
    ver(not CHIAMATE[-1][1], "chat normale: non riservata")

    n, v = len(CHIAMATE), len(VISTI)
    r = scrivi("rinomina questa chat sicurezza", conv)
    ver(nome(conv) == "Sicurezza" and "«Sicurezza»" in r["reply"] and r.get("title") == "Sicurezza" and len(VISTI) == v, "rinominata a parole, senza AI", r, nome(conv))
    RISPOSTE[:] = ["Altro nome"]
    scrivi("Parliamo di vacanze in Grecia", conv)
    ver(nome(conv) == "Sicurezza" and len(CHIAMATE) == n, "il nome scelto resta, e non si chiama nessuno", nome(conv))
    RISPOSTE[:] = ["Vacanze Grecia"]
    r = scrivi("ok, rinomina la chat come vuoi tu", conv)
    ver(nome(conv) == "Vacanze Grecia" and "Vacanze Grecia" in r["reply"] and "rinomina" not in CHIAMATE[-1][0][-1]["content"], "di nuovo automatico", r, CHIAMATE[-1:])
    RISPOSTE[:] = ["Isole greche"]
    scrivi("Quali isole mi consigli?", conv)
    ver(nome(conv) == "Isole greche", "e torna a cambiare da solo", nome(conv))
    r = scrivi("Rinomina questa chat Estate e poi dimmi il meteo", conv)
    ver(nome(conv) == "Estate" and "Nota automatica" in VISTI[-1] and r["reply"] == "Ecco qua.", "nome e altro insieme: fa tutti e due", r)
    r = scrivi("Rinomina questa chat Palestra")
    ver(nome(r["conversation_id"]) == "Palestra", "anche come primo messaggio", r)

    RISERVATO[0] = True
    RISPOSTE[:] = ["Bollette luce"]
    r = scrivi("Leggi la mail della bolletta")
    ver(CHIAMATE[-1][1] is True, "dati di posta: anche il titolo solo a chi non li conserva")
    conv2, RISERVATO[0] = r["conversation_id"], False
    scrivi("e quando scade?", conv2)
    ver(CHIAMATE[-1][1] is True, "...e anche dal messaggio dopo")
    c.patch(f"/api/conversations/{conv2}", json={"title": "Casa mia"})
    RISPOSTE[:] = ["Altro"]
    scrivi("e il gas?", conv2)
    ver(nome(conv2) == "Casa mia", "rinominata dal menu: resta", nome(conv2))

    # Due titoli insieme: vince l'ultimo chiesto, anche se il primo arriva dopo.
    async def lento(messaggi, riservata=False):
        primo = "secondo" not in messaggi[-1]["content"]
        await asyncio.sleep(0.2 if primo else 0.02)
        return "Titolo vecchio" if primo else "Titolo nuovo"

    async def insieme():
        ai_router.chiamata_piccola = lento
        conv3 = storage.crea_conversazione("nino", None)["id"]
        a = asyncio.create_task(titolo_chat.aggiorna("nino", conv3, [{"role": "user", "content": "primo"}]))
        await asyncio.sleep(0.05)
        await titolo_chat.aggiorna("nino", conv3, [{"role": "user", "content": "primo"}, {"role": "user", "content": "il secondo argomento"}])
        await a
        return nome(conv3)
    arrivato = asyncio.run(insieme())
    ver(arrivato == "Titolo nuovo", "due titoli insieme: vale l'ultimo", arrivato)
ver(not titolo_chat._ULTIMO, "niente resta in memoria", titolo_chat._ULTIMO)

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
