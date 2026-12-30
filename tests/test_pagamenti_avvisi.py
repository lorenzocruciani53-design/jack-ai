"""Crediti extra pagati con Stripe (simulato: niente soldi veri) e avvisi come quelli di Claude: batteria quasi
vuota, settimana che a questo ritmo finisce prima di lunedi', chat lunga, e cosa consuma di piu'."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", PIANI_ASSEGNATI="", ANTHROPIC_API_KEY="", STRIPE_PROVA_PER="*", STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="", SITE_URL="https://jack.prova")
os.environ["AMMINISTRATORI"] = "capo"
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import asyncio
import hashlib
import hmac
import json
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs
import httpx
from fastapi.testclient import TestClient
from app import main, users, piani, preferenze, ai_router, crediti, pagamenti
import in_prova; in_prova.account_registrati()  # chi si registra qui ha ancora la prova di Plus in corso  # noqa: E402,E702
pagamenti.vendita_aperta = lambda: True  # qui l'uso pieno di Plus: la prova prima che si venda e' in test_prova_stretta.py

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

for nome in ("ugo", "gina", "capo", "rita"):
    users.registra(nome, f"{nome}@prova.it", "segreta123", confermata=True)
finita = {"piano": "plus", "fino": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()}
preferenze.aggiorna_interni("gina", lambda d: d.__setitem__("_prova", dict(finita)))
chk("ugo e rita in prova Plus, gina su Gratis", piani.piano_di("ugo") == "plus" and piani.piano_di("rita") == "plus" and piani.piano_di("gina") == "gratis")

# Mercoledi' 13 marzo 2030, mezzogiorno (ora italiana): la settimana e' passata da 2 giorni e mezzo.
ADESSO = [datetime(2030, 3, 13, 12, 0, tzinfo=piani._fuso()).timestamp()]
crediti._ora = lambda: ADESSO[0]

def metti(nome, **campi):
    def f(d):
        s = crediti._stato(d, piani.piano_di(nome) if nome != "capo" else "max")
        s.update(campi)
        d["_crediti"] = s
    preferenze.aggiorna_interni(nome, f)

async def claude(nome, costo, tipo="chat"):
    crediti.TIPO.set(tipo)
    await crediti.inizia(nome)
    await crediti.addebita_dollari(costo)

# --- Batteria all'80%: un avviso, una volta sola; si riarma quando si ricarica.
asyncio.run(claude("ugo", 0.239))  # 239 crediti + nessun messaggio: 80% di 300 con quello sotto
crediti.prenota_messaggio("ugo")
ADESSO[0] += 3600  # un'ora dopo: niente ritmo recente, la batteria si e' un po' ricaricata
metti("ugo", batteria_usata=294)
a = crediti.avvisi("ugo")
chk("batteria all'82%: avviso con quando e' piena", len(a) == 1 and "82%" in a[0]["testo"] and "torna a 0% alle" in a[0]["testo"] and "credit" not in a[0]["testo"] and a[0]["tipo"] == "crediti", a)
chk("non si ripete al messaggio dopo", crediti.avvisi("ugo") == [])
metti("ugo", batteria_usata=72)
crediti.avvisi("ugo")
metti("ugo", batteria_usata=300)
chk("si riarma dopo che la batteria e' scesa sotto il 40%", len(crediti.avvisi("ugo")) == 1)

# --- Batteria che a questo ritmo finisce entro mezz'ora (anche se e' solo a meta').
metti("ugo", batteria_usata=0, ultimi=[], avviso_batteria=False)
asyncio.run(claude("ugo", 0.204))
a = crediti.avvisi("ugo")
chk("204 crediti in pochi minuti: «tra circa 23 minuti», e quando riparte", len(a) == 1 and "57%" in a[0]["testo"] and "tra circa 23 minuti" in a[0]["testo"]
    and "alle 19:00" in a[0]["testo"], a)
metti("ugo", batteria_usata=0, ultimi=[], avviso_batteria=False)
asyncio.run(claude("ugo", 0.168))
chk("168 crediti, meno di meta': nessun avviso", crediti.avvisi("ugo") == [])

# --- Settimana: previsione del giorno in cui finiscono.
metti("ugo", batteria_usata=0, ultimi=[], settimana_usati=900, avviso_settimana=0)
a = crediti.avvisi("ugo")
chk("50% a meta' settimana: a questo ritmo finiscono sabato", len(a) == 1 and "50%" in a[0]["testo"] and "sabato" in a[0]["testo"] and "semplic" not in a[0]["testo"], a)
chk("il 50% non si ripete", crediti.avvisi("ugo") == [])
metti("ugo", settimana_usati=1350)
a = crediti.avvisi("ugo")
chk("75%: finiscono domani", len(a) == 1 and "75%" in a[0]["testo"] and "domani" in a[0]["testo"], a)
metti("ugo", settimana_usati=1632)
a = crediti.avvisi("ugo")
chk("90%: avviso, e non promette che poi si continua", len(a) == 1 and "90%" in a[0]["testo"] and "semplic" not in a[0]["testo"], a)
chk("stato: la previsione si vede anche nella pagina Piano", "A questo ritmo finisce" in crediti.stato("ugo")["previsione"], crediti.stato("ugo"))
metti("rita", settimana_usati=480, avviso_settimana=0)
chk("al 26% a meta' settimana nessun avviso", crediti.avvisi("rita") == [])
chk("e la pagina dice che arriva a lunedi'", crediti.stato("rita")["previsione"] == "A questo ritmo arrivi tranquillo a lunedì.")
ADESSO[0] = datetime(2030, 3, 16, 12, 0, tzinfo=piani._fuso()).timestamp()  # sabato
metti("rita", settimana_usati=912, avviso_settimana=0, batteria_usata=0, ultimi=[])
chk("al 50% di sabato si arriva a lunedi': nessun avviso", crediti.avvisi("rita") == [])
ADESSO[0] = datetime(2030, 3, 13, 12, 0, tzinfo=piani._fuso()).timestamp()

# --- Chat lunga.
a = crediti.avvisi("rita", 10, 39_000, 41_000)
chk("chat oltre 40.000 caratteri: consiglia una chat nuova (con i crediti di Claude)", any(x["tipo"] == "chat_lunga" and "consuma meno" in x["testo"] for x in a), a)
chk("oltre 40 messaggi: idem", any(x["tipo"] == "chat_lunga" for x in crediti.avvisi("rita", 39, 100, 200)))
chk("chat corta: niente", not any(x["tipo"] == "chat_lunga" for x in crediti.avvisi("rita", 10, 1000, 2000)))
a = crediti.avvisi("gina", 10, 39_000, 41_000)
chk("su Gratis il consiglio non parla di crediti", any(x["tipo"] == "chat_lunga" and "crediti" not in x["testo"] for x in a), a)
a = crediti.avvisi("capo", 10, 39_000, 41_000)
chk("amministratore: solo la chat lunga", [x["tipo"] for x in a] == ["chat_lunga"], a)

# --- Cosa consuma di piu'.
metti("rita", per_tipo={}, settimana_usati=0, batteria_usata=0)
crediti.prenota_messaggio("rita", "chat")
crediti.prenota_messaggio("rita", "code")
asyncio.run(claude("rita", 0.050, "code"))
asyncio.run(claude("rita", 0.020, "chat"))
asyncio.run(claude("rita", 0.010, "lavoro"))
voci = crediti.stato("rita")["per_tipo"]
chk("cosa consuma: Jack Code prima, poi Claude in chat, lavori, messaggi",
    [v["voce"] for v in voci] == ["Jack Code", "Risposte col ragionamento profondo", "Lavori in sottofondo e attività programmate", "Messaggi in chat"]
    and [v["crediti"] for v in voci] == [51, 20, 10, 1], voci)

# --- Pagamenti: spenti senza chiave.
chk("senza chiave Stripe i pagamenti sono spenti", pagamenti.attivi() is False)
c = TestClient(main.app)
chk("login ugo", c.post("/login", data={"username": "ugo", "password": "segreta123"}).status_code == 200)
chk("whoami: pagamenti spenti", c.get("/api/whoami").json()["crediti"]["pagamenti_attivi"] is False)
r = c.post("/api/pagamenti/crediti", json={"pacchetto": 0, "consenso": True})
chk("senza chiave: «non ancora attivi»", r.status_code == 400 and "non sono ancora attivi" in r.json()["error"], r.text)

# --- Stripe simulato.
os.environ["STRIPE_SECRET_KEY"] = "sk_test_finta"
os.environ["STRIPE_WEBHOOK_SECRET"] = "whsec_prova"
richieste = []
SESSIONI = {
    "cs_test_1": {"id": "cs_test_1", "payment_status": "paid", "amount_total": 500, "currency": "eur", "metadata": {"username": "ugo", "crediti": "2000"}},
    "cs_test_rita": {"id": "cs_test_rita", "payment_status": "paid", "amount_total": 500, "currency": "eur", "metadata": {"username": "rita", "crediti": "2000"}},
    "cs_test_attesa": {"id": "cs_test_attesa", "payment_status": "unpaid", "amount_total": 500, "currency": "eur", "metadata": {"username": "ugo", "crediti": "2000"}},
}
def finto_stripe(req: httpx.Request) -> httpx.Response:
    richieste.append(req)
    if req.method == "POST" and req.url.path == "/v1/customers":  # un cliente Stripe per utente, creato la prima volta
        return httpx.Response(200, json={"id": "cus_test_ugo", "object": "customer"})
    if req.method == "POST" and req.url.path == "/v1/checkout/sessions":
        return httpx.Response(200, json={"id": "cs_test_nuova", "url": "https://checkout.stripe.com/c/pay/cs_test_nuova"})
    nome = req.url.path.rsplit("/", 1)[-1]
    if req.method == "GET" and nome in SESSIONI:
        return httpx.Response(200, json=SESSIONI[nome])
    return httpx.Response(404, json={"error": {"message": "No such checkout.session"}})
pagamenti._trasporto = httpx.MockTransport(finto_stripe)

chk("whoami: pagamenti accesi", c.get("/api/whoami").json()["crediti"]["pagamenti_attivi"] is True)
# Ugo si abbona.
preferenze.aggiorna_interni("ugo", lambda d: d.__setitem__("_abbonamento", {"piano": "plus", "stato": "active",
    "fine": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()}))
r = c.post("/api/pagamenti/crediti", json={"pacchetto": 1, "consenso": True})
chk("Compra: torna l'indirizzo della pagina di Stripe", r.status_code == 200 and r.json()["url"].startswith("https://checkout.stripe.com/"), r.text)
inviati = parse_qs(richieste[-1].content.decode())
chk("a Stripe: 10 € in euro, 4500 crediti, chi compra, ritorno con l'id della sessione",
    inviati["line_items[0][price_data][unit_amount]"] == ["1000"] and inviati["line_items[0][price_data][currency]"] == ["eur"]
    and inviati["metadata[crediti]"] == ["4500"] and inviati["metadata[username]"] == ["ugo"]
    and inviati["success_url"] == ["https://jack.prova/chat?crediti=ok&sessione={CHECKOUT_SESSION_ID}"]
    and inviati["customer"] == ["cus_test_ugo"] and richieste[-1].headers["authorization"] == "Bearer sk_test_finta"
    and parse_qs(richieste[-2].content.decode())["email"] == ["ugo@prova.it"], inviati)
for sbagliato in (7, -1, True, "0", None):
    r = c.post("/api/pagamenti/crediti", json={"pacchetto": sbagliato, "consenso": True})
    chk(f"pacchetto {sbagliato!r}: rifiutato", r.status_code == 400, r.text)

prima = crediti.stato("ugo")["extra"]
r = c.post("/api/pagamenti/conferma", json={"sessione": "cs_test_1"})
chk("ritorno dal pagamento: 2000 crediti aggiunti", r.status_code == 200 and r.json() == {"tipo": "crediti", "pagato": True, "crediti": 2000, "extra": prima + 2000}, r.text)
r = c.post("/api/pagamenti/conferma", json={"sessione": "cs_test_1"})
chk("ricaricando la pagina non si aggiungono due volte", r.json()["extra"] == prima + 2000, r.text)
r = c.post("/api/pagamenti/conferma", json={"sessione": "cs_test_rita"})
chk("il pagamento di un altro non si puo' riscuotere", r.status_code == 400 and crediti.stato("rita")["extra"] == 0, r.text)
r = c.post("/api/pagamenti/conferma", json={"sessione": "cs_test_attesa"})
chk("pagamento non ancora concluso: niente crediti", r.json() == {"tipo": "crediti", "pagato": False}, r.text)
r = c.post("/api/pagamenti/conferma", json={"sessione": "../../v1/charges"})
chk("id strani: rifiutati", r.status_code == 400)

def firma(corpo: bytes, quando=None, segreto="whsec_prova"):
    t = int(quando or time.time())
    return f"t={t},v1=" + hmac.new(segreto.encode(), f"{t}.".encode() + corpo, hashlib.sha256).hexdigest()
def evento(id_s, utente, quanti, centesimi, pagato="paid"):
    return json.dumps({"type": "checkout.session.completed", "data": {"object": {
        "id": id_s, "payment_status": pagato, "amount_total": centesimi, "currency": "eur",
        "metadata": {"username": utente, "crediti": str(quanti)}}}}).encode()
corpo = evento("cs_test_2", "rita", 4500, 1000)
r = c.post("/api/pagamenti/stripe", content=corpo, headers={"stripe-signature": firma(corpo)})
chk("avviso di Stripe firmato: 4500 crediti a rita", r.status_code == 200 and crediti.stato("rita")["extra"] == 4500, (r.text, crediti.stato("rita")["extra"]))
r = c.post("/api/pagamenti/stripe", content=corpo, headers={"stripe-signature": firma(corpo)})
chk("Stripe lo rimanda: niente doppioni", crediti.stato("rita")["extra"] == 4500)
r = c.post("/api/pagamenti/stripe", content=evento("cs_test_3", "rita", 4500, 1000), headers={"stripe-signature": firma(corpo)})
chk("firma che non corrisponde: rifiutato", r.status_code == 400 and crediti.stato("rita")["extra"] == 4500)
vecchio = evento("cs_test_4", "rita", 2000, 500)
r = c.post("/api/pagamenti/stripe", content=vecchio, headers={"stripe-signature": firma(vecchio, time.time() - 3600)})
chk("avviso vecchio di un'ora: rifiutato", r.status_code == 400)
falso = evento("cs_test_5", "rita", 12000, 500)
c.post("/api/pagamenti/stripe", content=falso, headers={"stripe-signature": firma(falso)})
chk("12000 crediti pagati 5 €: non si aggiungono", crediti.stato("rita")["extra"] == 4500)
r = c.post("/api/pagamenti/stripe", content=corpo, headers={"stripe-signature": firma(corpo, segreto="whsec_altro")})
chk("firmato con un altro segreto: rifiutato", r.status_code == 400)

c2 = TestClient(main.app)
c2.post("/login", data={"username": "gina", "password": "segreta123"})
r = c2.post("/api/pagamenti/crediti", json={"pacchetto": 0, "consenso": True})
chk("anche chi ha Gratis ricarica il credito", r.status_code == 200 and "url" in r.json(), r.text)

# --- In chat: gli avvisi arrivano insieme alla risposta.
async def finta_chat(history, msg, **k):
    return {"reply": "ok"}
ai_router.chat_completion = finta_chat
metti("ugo", settimana_usati=1349, avviso_settimana=50, batteria_usata=0, ultimi=[])
r = c.post("/api/chat", data={"message": "dimmi una cosa"})
avvisi = r.json().get("avvisi") or []
chk("la risposta porta l'avviso del 75%", r.status_code == 200 and any("75%" in a["testo"] for a in avvisi), r.text[:400])
r = c.post("/api/chat", data={"message": "ancora"})
chk("e al messaggio dopo non c'e' piu'", not r.json().get("avvisi"), r.text[:300])

print("\nTUTTO OK" if ok else "\nCI SONO ERRORI")
sys.exit(0 if ok else 1)
