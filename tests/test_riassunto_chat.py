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
chk("riassunto salvato sul messaggio dove finisce", r and r["copre"] == 24 and r["ai_fino"] == 24 and m[23].get("riassunto") == r, r)
storia, lungo, breve = rc.prepara(m)
chk("Jack rilegge per intero solo gli ultimi 6 messaggi, e cominciano con una domanda",
    len(storia) == 6 and storia[0]["role"] == "user" and storia[0]["content"].startswith("Domanda numero 12"), storia[:1])
chk("le richieste dell'utente ci sono tutte, parola per parola",
    all(f"«Domanda numero {i}: il colore preferito è il verde {i}.»" in lungo for i in range(11)), lungo[:600])
chk("e le risposte riassunte dal modello gratuito", "Riassunto di prova: Jack ha risposto 12 volte" in lungo, lungo[-800:])
chk("Jack sa cosa sta leggendo e di non inventare", "I primi 24 messaggi" in lungo and "chiedilo invece di" in lungo)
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
chk("il nuovo riassunto copre fino a 6 messaggi dalla fine", r["copre"] == len(m) - 6 and len(chiamate) == 2, (r["copre"], len(m)))
chk("al modello va il riassunto vecchio + solo la parte nuova",
    "Riassunto precedente:\n- Riassunto di prova" in chiamate[1][1]["content"] and "Domanda numero 3:" not in chiamate[1][1]["content"]
    and "Utente: Domanda numero 12" in chiamate[1][1]["content"])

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
    r and r["ai_fino"] == 0 and r["copre"] == 24 and "«Domanda numero 0: il colore preferito è il verde 0.»" in lungo
    and "non ancora riassunte" in lungo and "Risposta 10." in lungo and len(storia) == 6, lungo[-500:])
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

# --- La scheda fissa: cio' che serve sempre non si riscrive, e la cambia il programma (26/12/2026).
RISPOSTE = []
async def con_la_scheda(messaggi, riservata=False):
    chiamate.append(messaggi)
    return RISPOSTE.pop(0)
ai_router.chiamata_di_servizio = con_la_scheda
conv6 = storage.crea_conversazione("lia")["id"]
def scambi(n, primo=""):
    for i in range(n):
        storage.salva_messaggio(conv6, "user", primo if primo and not i else f"Altra domanda {i}")
        storage.salva_messaggio(conv6, "assistant", "Spiegazione lunga. " * 50)
scambi(7, "Mio figlio Leo è allergico alle arachidi, il budget è 300 euro e la festa è il 12 marzo")
RISPOSTE.append("**SCHEDA:**\n- Leo, il figlio, è allergico alle arachidi\n- Budget della festa: 300 euro\n- Festa il 12 marzo\n- Invitati: 45\n- Domanda aperta: chi porta la torta\n\nSUPERATO:\n- nessuno\n\n**RIASSUNTO:**\n- Jack ha proposto tre giochi e un menù per la festa del bambino.")
chk("14 messaggi che pesano: si riassume", rc.serve(storage.messaggi_per_ai(conv6)))
asyncio.run(rc.aggiorna(conv6))
r = rc.ultimo(storage.messaggi_per_ai(conv6))
chk("la scheda c'e', senza il numero inventato", r["scheda"] == ["Leo, il figlio, è allergico alle arachidi", "Budget della festa: 300 euro", "Festa il 12 marzo"] and r["testo"].startswith("- Jack ha proposto"), r)
scambi(4, "Il budget è salito a 450 euro")
RISPOSTE.append("SCHEDA:\n- Budget della festa: 450 euro\n- Leo, il figlio, è allergico alle arachidi\nSUPERATO:\n- Budget della festa: 300 euro\nRIASSUNTO:\n- Jack ha rifatto i conti per la festa con il budget nuovo.")
asyncio.run(rc.aggiorna(conv6))
m = storage.messaggi_per_ai(conv6)
r = rc.ultimo(m)
chk("il budget nuovo al posto del vecchio, l'allergia una volta sola", r["scheda"] == ["Leo, il figlio, è allergico alle arachidi", "Festa il 12 marzo", "Budget della festa: 450 euro"], r["scheda"])
_, lungo, breve = rc.prepara(m)
chk("Jack la legge, anche a voce", all("allergico alle arachidi" in x and "SCHEDA DI QUESTA CHAT" in x for x in (lungo, breve)))
scambi(4)
RISPOSTE.append("Ho capito, ecco il riassunto senza titoli: Jack ha dato altri consigli per la festa e per la torta.")
asyncio.run(rc.aggiorna(conv6))
r = rc.ultimo(storage.messaggi_per_ai(conv6))
chk("una risposta senza i titoli non cancella la scheda", len(r["scheda"]) == 3 and "altri consigli" in r["testo"], r)
chk("messaggi corti: si aspetta, rileggerli costa meno", not rc.serve([{"role": "user" if i % 2 == 0 else "assistant", "content": "ok va bene"} for i in range(20)]))
piena = rc._unisci(["Leo è allergico alle noci"], [f"Fatto numero {i} con parole {'abcdefghij'[i % 10] * 9} {'klmnopqrst'[i // 10] * 9} e altre cose da tenere a mente" for i in range(60)], [], " ".join(map(str, range(60))))
chk("la scheda ha un tetto, e l'allergia resta", sum(len(x) + 3 for x in piena) <= rc.TETTO_SCHEDA and piena[0] == "Leo è allergico alle noci" and "numero 59" in piena[-1], len(piena))
vecchio = {"v": 1, "copre": 2, "ai_fino": 2, "testo": "- Jack ha risposto.", "impronta": "x"}
chk("i riassunti salvati prima valgono ancora", "SCHEDA" not in rc.testo([{"role": "user", "content": "a"}, {"role": "assistant", "content": "b"}], vecchio))
lungo_testo = "Il mio tema comincia cosi'. " * 60
coi_testi = [{"role": "user", "content": lungo_testo}, {"role": "assistant", "content": "```python\nprint('ciao')\n```"}, *[{"role": "user" if i % 2 == 0 else "assistant", "content": "ok"} for i in range(6)]]
t = rc.testo(coi_testi, vecchio)
chk("il testo incollato e il codice di prima ci sono ancora, interi", lungo_testo.strip() in t and "print('ciao')" in t)
chk("a chi non addestra: PIN, documenti e foto si', vocali e immagini fatte da Jack no", rc.solo_a_chi_non_addestra([], True) and rc.con_allegati([{"role": "user", "content": "![referto.pdf](/media/a.pdf) che dice?"}])
    and not rc.con_allegati([{"role": "user", "content": "![Vocale 7s.weba](/media/a.weba)"}, {"role": "assistant", "content": "![media](/media/b.png)"}]))
ai_router.chiamata_di_servizio = finto_servizio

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
chk("i primi messaggi: nessun riassunto", all(x[1] == "" for x in visti[:7]) and visti[7][1] != "", [(n, len(r)) for n, r in visti])
chk("poi Jack riceve il riassunto e rilegge solo gli ultimi messaggi",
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
