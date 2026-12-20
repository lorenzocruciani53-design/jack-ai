"""Riassunto delle chat lunghe (app/riassunto_chat.py): le richieste dell'utente restano parola per parola, le
risposte di Jack le riassume un modello gratuito (qui finto), il riassunto non si allunga mai troppo, un messaggio
modificato non lascia un riassunto sbagliato, e con i modelli gratuiti fermi non si perde niente."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", OPENROUTER_API_KEY="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", PIANI_ASSEGNATI="", ANTHROPIC_API_KEY="", STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", SITE_URL="https://jack.prova")
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import asyncio
from fastapi.testclient import TestClient
from app import main, users, ai_router, storage, riassunto_chat as rc

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

# --- Il modello gratuito, finto: ricorda cosa gli si chiede e risponde con un riassunto in italiano.
chiamate = []
GUASTO = [False]
async def finto_servizio(messaggi, riservata=False):
    chiamate.append(messaggi)
    if GUASTO[0]:
        return ""
    domanda = messaggi[-1]["content"]
    jack = [r for r in domanda.split("\n\n") if r.startswith("Jack: ")]
    return "- Riassunto di prova: Jack ha risposto " + str(len(jack)) + " volte, con i conti e le decisioni della chat."
ai_router.chiamata_di_servizio = finto_servizio

def chat(n, lungo=50, utente=None):
    """n scambi: domanda numerata (con parole precise da ritrovare) e risposta di Jack."""
    conv = storage.crea_conversazione("lia")["id"]
    for i in range(n):
        storage.salva_messaggio(conv, "user", (utente or "Domanda numero {i}: il colore preferito è il verde {i}.").format(i=i))
        storage.salva_messaggio(conv, "assistant", f"Risposta {i}. " + "Spiegazione lunga. " * lungo, extra={"passi": [f"passo {i}"]})
    return conv

users.registra("lia", "lia@prova.it", "segreta123", confermata=True)

# --- Chat corta: niente riassunto, tutto come prima.
corta = chat(5)
m = storage.messaggi_per_ai(corta)
storia, lungo, breve = rc.prepara(m)
chk("chat corta: Jack rilegge tutto, nessun riassunto", len(storia) == 10 and lungo == "" and breve == "" and not rc.serve(m))

# --- Chat lunga: il riassunto si fa dopo la risposta.
conv = chat(15)  # 30 messaggi
m = storage.messaggi_per_ai(conv)
chk("30 messaggi: serve il riassunto", rc.serve(m))
storia, lungo, _ = rc.prepara(m)
chk("prima del riassunto: gli ultimi 30 come sempre", len(storia) == 30 and lungo == "")
asyncio.run(rc.aggiorna(conv))
m = storage.messaggi_per_ai(conv)
r = rc.ultimo(m)
chk("riassunto salvato sul messaggio dove finisce", r and r["copre"] == 22 and r["ai_fino"] == 22 and m[21].get("riassunto") == r, r)
storia, lungo, breve = rc.prepara(m)
chk("Jack rilegge per intero solo gli ultimi 8 messaggi, e cominciano con una domanda",
    len(storia) == 8 and storia[0]["role"] == "user" and storia[0]["content"].startswith("Domanda numero 11"), storia[:1])
chk("le richieste dell'utente ci sono tutte, parola per parola",
    all(f"«Domanda numero {i}: il colore preferito è il verde {i}.»" in lungo for i in range(11)), lungo[:600])
chk("e le risposte riassunte dal modello gratuito", "Riassunto di prova: Jack ha risposto 11 volte" in lungo, lungo[-800:])
chk("Jack sa cosa sta leggendo e di non inventare", "I primi 22 messaggi" in lungo and "chiedilo invece di" in lungo)
chk("a voce: solo il riassunto, corto", "Riassunto di prova" in breve and "Domanda numero" not in breve and len(breve) < len(lungo))
chk("la richiesta al modello gratuito non e' mai Claude e ha le istruzioni giuste",
    len(chiamate) == 1 and "parola per parola" in chiamate[0][0]["content"] and "Utente: Domanda numero 0" in chiamate[0][1]["content"])
chk("non serve rifarlo subito", not rc.serve(m))

# --- L'app non vede il riassunto (resta per Jack): passi e fonti restano.
tutti = storage.tutti_messaggi(conv)
chk("all'app arrivano i messaggi senza riassunto, con i passi",
    all("riassunto" not in (x.get("extra") or {}) for x in tutti) and tutti[21]["extra"] == {"passi": ["passo 10"]}, tutti[21])

# --- Si rifa' piu' avanti, unendo il vecchio al nuovo (non si allunga).
for i in range(15, 24):
    storage.salva_messaggio(conv, "user", f"Domanda numero {i}: il colore preferito è il verde {i}.")
    storage.salva_messaggio(conv, "assistant", f"Risposta {i}. " + "Spiegazione lunga. " * 50)
m = storage.messaggi_per_ai(conv)
chk("altri 9 scambi: serve di nuovo", rc.serve(m))
asyncio.run(rc.aggiorna(conv))
m = storage.messaggi_per_ai(conv)
r = rc.ultimo(m)
chk("il nuovo riassunto copre fino a 8 messaggi dalla fine", r["copre"] == len(m) - 8 and len(chiamate) == 2, (r["copre"], len(m)))
chk("al modello va il riassunto vecchio + solo la parte nuova",
    "Riassunto precedente:\n- Riassunto di prova" in chiamate[1][1]["content"] and "Domanda numero 3:" not in chiamate[1][1]["content"]
    and "Utente: Domanda numero 11" in chiamate[1][1]["content"])

# --- Modifica di un messaggio vecchio (tronca): il riassunto che lo copriva non vale piu'.
storage.tronca_messaggi(conv, 10)
m = storage.messaggi_per_ai(conv)
storia, lungo, _ = rc.prepara(m)
chk("messaggio modificato prima del riassunto: niente riassunto sbagliato, i messaggi interi", lungo == "" and len(storia) == 10)
conv2 = chat(15)
asyncio.run(rc.aggiorna(conv2))
m = storage.messaggi_per_ai(conv2)
copre = rc.ultimo(m)["copre"]
chk("modifica dopo il riassunto: il riassunto resta", rc.ultimo(m[:copre + 2]) is not None and rc.prepara(m[:copre + 2])[1] != "")
m[3] = {**m[3], "content": "testo cambiato"}
chk("se un messaggio riassunto cambia, l'impronta non torna", rc.ultimo(m) is None)

# --- Modelli gratuiti fermi: riassunto fatto dal programma, poi completato.
GUASTO[0] = True
conv3 = chat(15)
asyncio.run(rc.aggiorna(conv3))
m = storage.messaggi_per_ai(conv3)
r = rc.ultimo(m)
storia, lungo, _ = rc.prepara(m)
chk("modelli fermi: riassunto lo stesso (richieste intere + inizio delle risposte)",
    r and r["ai_fino"] == 0 and r["copre"] == 22 and "«Domanda numero 0: il colore preferito è il verde 0.»" in lungo
    and "non ancora riassunte" in lungo and "Risposta 10." in lungo and len(storia) == 8, lungo[-500:])
n = len(chiamate)
asyncio.run(rc.aggiorna(conv3))
chk("in pausa: non si richiama il modello a ogni messaggio", len(chiamate) == n)
GUASTO[0] = False
rc._FERMO.clear()
chk("finita la pausa serve completarlo", rc.serve(m))
asyncio.run(rc.aggiorna(conv3))
r = rc.ultimo(storage.messaggi_per_ai(conv3))
chk("completato: ora e' riassunto tutto", r["ai_fino"] == r["copre"] and "Riassunto di prova" in r["testo"], r)

# --- Chat vecchia lunghissima: un pezzo per volta, mai troppo testo al modello in un colpo.
conv4 = chat(60, lungo=200)  # 120 messaggi da ~3.600 caratteri
chiamate.clear()
asyncio.run(rc.aggiorna(conv4))
r = rc.ultimo(storage.messaggi_per_ai(conv4))
chk("chat lunghissima: al massimo 3 pezzi per volta, ognuno di misura",
    len(chiamate) == rc.GIRI and all(len(c[1]["content"]) < rc.INGRESSO + 6000 for c in chiamate) and 0 < r["ai_fino"] < r["copre"],
    ([len(c[1]["content"]) for c in chiamate], r["ai_fino"], r["copre"]))
for _ in range(10):
    asyncio.run(rc.aggiorna(conv4))
r = rc.ultimo(storage.messaggi_per_ai(conv4))
chk("...e poi si completa", r["ai_fino"] == r["copre"])

# --- Il riassunto non si allunga: richieste tante e lunghe restano sotto il tetto, le piu' recenti intere.
conv5 = chat(80, lungo=5, utente="Richiesta {i}: " + "parole " * 150)
asyncio.run(rc.aggiorna(conv5))
m = storage.messaggi_per_ai(conv5)
storia, lungo, _ = rc.prepara(m)
richieste = lungo.split("con le sue parole (dalla richiesta piu' vecchia):")[1]
chk("richieste lunghe: sotto il tetto", len(richieste) <= rc.TETTO_RICHIESTE + 200, len(richieste))
chk("le piu' recenti intere fino a 600 caratteri, le piu' vecchie lasciate al riassunto",
    "Richiesta 75: parole" in richieste and "[…]" in richieste and "le prime" in richieste and "Richiesta 0:" not in richieste, richieste[:300])

# --- Le risposte del modello gratuito: si scarta quello che non e' un riassunto usabile.
chk("vuoto o troppo corto: scartato", rc._risposta_buona("") == "" and rc._risposta_buona("ok") == "")
chk("in inglese: scartato", rc._risposta_buona("- The user asked about the weather and Jack answered with the forecast of the week.") == "")
chk("ragionamento e titolo tolti", rc._risposta_buona("<think>penso...</think>**Riassunto:**\n- Jack ha spiegato il piano e la data di consegna.") == "- Jack ha spiegato il piano e la data di consegna.")
lunghissimo = rc._risposta_buona("- Jack ha fatto una cosa importante per l'utente.\n" * 200)
chk("troppo lungo: tagliato alla fine di una riga", len(lunghissimo) <= rc.TETTO_JACK and lunghissimo.endswith("utente."), len(lunghissimo))

# --- Dentro la chat vera: Jack riceve il riassunto e lo rifa' dopo la risposta.
visti = []
async def finta_chat(history, msg, **k):
    visti.append((len(history), k.get("riassunto_chat", "")))
    return {"reply": "Ecco la risposta " + "lunga " * 300}
ai_router.chat_completion = finta_chat
rc.programma = rc.aggiorna  # nel test il riassunto si fa subito (nel server parte da solo, dopo la risposta)
c = TestClient(main.app)
c.post("/login", data={"username": "lia", "password": "segreta123"})
cid = None
for i in range(14):
    r = c.post("/api/chat", data={"message": f"Messaggio {i} da ricordare", **({"conversation_id": cid} if cid else {})})
    cid = r.json()["conversation_id"]
chk("i primi messaggi: nessun riassunto", all(x[1] == "" for x in visti[:12]), visti)
chk("dopo 13 scambi Jack riceve il riassunto e rilegge solo gli ultimi messaggi",
    visti[-1][1] != "" and "«Messaggio 0 da ricordare»" in visti[-1][1] and visti[-1][0] <= 10, visti[-3:])
avvisi = r.json().get("avvisi") or []
r = c.get(f"/api/conversations/{cid}/messages")
chk("l'app riceve i messaggi senza il riassunto", r.status_code == 200 and all("riassunto" not in (x.get("extra") or {}) for x in r.json()["messages"]))
# Rigenera l'ultima risposta: tronca_da sull'ultimo messaggio dell'utente.
ultimo_utente = len(r.json()["messages"]) - 2
r = c.post("/api/chat", data={"message": "Messaggio 13 da ricordare", "conversation_id": cid, "tronca_da": str(ultimo_utente)})
chk("rigenerare l'ultima risposta: il riassunto resta", r.status_code == 200 and visti[-1][1] != "", r.text[:200])

print("\nTUTTO OK" if ok else "\nQUALCOSA NON VA")
sys.exit(0 if ok else 1)
