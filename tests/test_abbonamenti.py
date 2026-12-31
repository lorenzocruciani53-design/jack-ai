"""Abbonamenti che si rinnovano da soli, crediti extra a cifra libera e ricarica automatica, con uno Stripe finto
(niente soldi veri): ogni pezzo, anche i casi storti (carta rifiutata, conferma della banca, due abbonamenti
insieme, avvisi in disordine, rinnovo che tarda, account eliminato)."""
import pathlib as _pl
RADICE = _pl.Path(__file__).resolve().parent.parent
import os; os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", GROQ_API_KEY="", NVIDIA_NIM_API_KEY="", GOOGLE_API_KEY="", CLOUDFLARE_ACCOUNT_ID="", CLOUDFLARE_API_TOKEN="", VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", VAPID_CONTACT_EMAIL="", BREVO_API_KEY="", RESEND_API_KEY="", JACK_PERSONALE="", PIANI_ASSEGNATI="", ANTHROPIC_API_KEY="", STRIPE_PROVA_PER="*", STRIPE_SECRET_KEY="sk_test_finta", STRIPE_WEBHOOK_SECRET="whsec_prova", SITE_URL="https://jack.prova")
os.environ["AMMINISTRATORI"] = "capo"
import sys
sys.path.insert(0, str(RADICE))
os.environ.setdefault("SECRET_KEY", "t")
import asyncio
import copy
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

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)

ADESSO = [time.time()]
crediti._ora = lambda: ADESSO[0]


class FintoStripe:
    """Uno Stripe in miniatura: clienti, prezzi, pagine di Checkout, abbonamenti, carte, addebiti, portale."""

    def __init__(self):
        self.ogg = {}            # id -> oggetto
        self.richieste = []      # (metodo, percorso, dati, chiave unica)
        self.risposte_uniche = {}
        self.n = 0
        self.rifiuta_addebito = ""   # codice del prossimo addebito senza l'utente (es. insufficient_funds)
        self.conferma_banca = False  # il prossimo cambio verso l'alto chiede la conferma della banca
        self.portale_spento = False
        self.programma_rotto = False
        self.rete_giu = 0            # quante richieste far cadere (rete)
        self.errore_cancella = False

    def nuovo(self, prefisso, **campi):
        self.n += 1
        o = {"id": f"{prefisso}_test{self.n}", **campi}
        self.ogg[o["id"]] = o
        return o

    def __call__(self, req: httpx.Request) -> httpx.Response:
        if self.rete_giu:
            self.rete_giu -= 1
            raise httpx.ConnectError("rete giu'", request=req)
        dati = {k: v[0] for k, v in parse_qs(req.content.decode(), keep_blank_values=True).items()} if req.content else {}
        if req.method == "GET":
            dati = dict(req.url.params.multi_items())
        chiave = req.headers.get("idempotency-key")
        self.richieste.append((req.method, req.url.path, dati, chiave))
        if req.headers.get("stripe-version") != pagamenti.VERSIONE or req.headers.get("authorization") != "Bearer sk_test_finta":
            return httpx.Response(401, json={"error": {"message": "intestazioni"}})
        if chiave and chiave in self.risposte_uniche:
            stato, corpo = self.risposte_uniche[chiave]
            return httpx.Response(stato, json=copy.deepcopy(corpo))
        stato, corpo = self.gestisci(req.method, req.url.path.removeprefix("/v1"), dati)
        if chiave:
            self.risposte_uniche[chiave] = (stato, copy.deepcopy(corpo))
        return httpx.Response(stato, json=copy.deepcopy(corpo))

    def gestisci(self, m, p, d):
        parti = p.strip("/").split("/")
        if m == "POST" and p == "/customers":
            return 200, self.nuovo("cus", object="customer", email=d.get("email"), metadata={"username": d.get("metadata[username]")},
                                   invoice_settings={"default_payment_method": None})
        if parti[0] == "customers" and len(parti) == 2:
            c = self.ogg.get(parti[1])
            if not c or c.get("deleted"):
                return 404, {"error": {"message": "No such customer"}}
            if m == "DELETE":
                if self.errore_cancella:
                    return 500, {"error": {"message": "guasto"}}
                c["deleted"] = True
                for s in self.ogg.values():
                    if s["id"].startswith("sub_") and s.get("customer") == c["id"]:
                        s["status"] = "canceled"
                return 200, {"id": c["id"], "deleted": True}
            if m == "POST" and "invoice_settings[default_payment_method]" in d:
                c["invoice_settings"]["default_payment_method"] = d["invoice_settings[default_payment_method]"]
            return 200, c
        if p == "/prices" and m == "GET":
            return 200, {"data": [o for o in self.ogg.values() if o.get("lookup_key") == d.get("lookup_keys[]") and o.get("active")]}
        if p == "/prices" and m == "POST":
            return 200, self.nuovo("price", object="price", currency=d["currency"], unit_amount=int(d["unit_amount"]), active=True,
                                   recurring={"interval": d["recurring[interval]"]}, lookup_key=d["lookup_key"],
                                   metadata={"piano": d["metadata[piano]"]}, product_name=d["product_data[name]"])
        if p == "/checkout/sessions" and m == "POST":
            s = self.nuovo("cs", object="checkout.session", mode=d["mode"], customer=d.get("customer"), status="open",
                           payment_status="unpaid", metadata={k[9:-1]: v for k, v in d.items() if k.startswith("metadata[")},
                           subscription=None, setup_intent=None, dati=d)
            s["url"] = f"https://checkout.stripe.com/c/pay/{s['id']}"
            return 200, s
        if parti[0] == "checkout" and len(parti) == 3 and m == "GET":
            s = copy.deepcopy(self.ogg.get(parti[2]))
            if not s:
                return 404, {"error": {"message": "No such checkout.session"}}
            if d.get("expand[]") == "setup_intent" and s.get("setup_intent"):
                s["setup_intent"] = self.ogg[s["setup_intent"]]
            return 200, s
        if parti[0] == "subscription_schedules":
            if len(parti) == 1:
                s = self.ogg[d["from_subscription"]]
                assert not s.get("schedule") and set(d) == {"from_subscription"}, "un programma per volta, creato da solo"
                v = s["items"]["data"][0]
                pr = self.nuovo("sub_sched", subscription=s["id"], phases=[{"start_date": v["current_period_start"], "end_date": v["current_period_end"],
                                "items": [{"price": v["price"]["id"], "quantity": 1}], "discounts": []}])
                s["schedule"] = pr["id"]
                return 200, pr
            pr = self.ogg[parti[1]]
            if parti[-1] == "release":
                self.ogg[pr["subscription"]]["schedule"] = None
                return 200, pr
            if self.programma_rotto:
                self.programma_rotto = False
                return 400, {"error": {"message": "no"}}
            assert d["phases[0][start_date]"] == str(pr["phases"][0]["start_date"]) and d["phases[0][end_date]"] == str(pr["phases"][0]["end_date"])
            assert d["phases[0][items][0][price]"] == pr["phases"][0]["items"][0]["price"] and d["end_behavior"] == "release"
            pr["poi"] = self.ogg[d["phases[1][items][0][price]"]]
            return 200, pr
        if parti[0] == "subscriptions" and len(parti) == 2:
            s = self.ogg.get(parti[1])
            if not s:
                return 404, {"error": {"message": "No such subscription"}}
            if m == "DELETE":
                s["status"] = "canceled"
                s["prorate"] = d.get("prorate")
                return 200, s
            if m == "POST":
                assert not s.get("schedule"), "prima si toglie il programma: se no Stripe rimette quello che era programmato"
                if "cancel_at_period_end" in d:
                    s["cancel_at_period_end"] = d["cancel_at_period_end"] == "true"
                    s["cancel_at"] = s["items"]["data"][0]["current_period_end"] if s["cancel_at_period_end"] else None
                if d.get("cancel_at") == "":
                    s["cancel_at"] = None
                if "items[0][price]" in d:
                    assert d["items[0][id]"] == s["items"]["data"][0]["id"]
                    nuovo = self.ogg[d["items[0][price]"]]
                    if d.get("payment_behavior") == "pending_if_incomplete" and self.conferma_banca:
                        self.conferma_banca = False
                        fattura = self.nuovo("in", object="invoice", hosted_invoice_url="https://invoice.stripe.com/i/conferma")
                        return 200, {**s, "pending_update": {"subscription_items": [{"price": nuovo["id"]}]}, "latest_invoice": fattura}
                    vecchio = s["items"]["data"][0]["price"]
                    s["items"]["data"][0]["price"] = nuovo
                    if vecchio["recurring"] != nuovo["recurring"] and s["status"] == "active":  # come Stripe: il periodo riparte adesso e si paga
                        giorni = 365 if nuovo["recurring"]["interval"] == "year" else 30
                        s["items"]["data"][0].update(current_period_start=int(time.time()), current_period_end=int(time.time()) + giorni * 86400)
                        s["ultimo_conguaglio"] = d.get("proration_behavior")
                        return 200, {**s, "latest_invoice": self.nuovo("in", object="invoice", hosted_invoice_url="", amount_paid=nuovo["unit_amount"] - vecchio["unit_amount"])}
                    s["ultimo_conguaglio"] = d.get("proration_behavior")
                    if d.get("trial_end") == "now":  # la prova finisce: si paga adesso, il mese parte da oggi
                        s.update(status="active", trial_end=None, fine_prova_ora=True)
                        s["items"]["data"][0].update(current_period_start=int(time.time()), current_period_end=int(time.time()) + 30 * 86400)
                    if d.get("expand[]") == "latest_invoice":
                        return 200, {**s, "latest_invoice": self.nuovo("in", object="invoice", hosted_invoice_url="")}
                return 200, s
            return 200, s
        if parti[0] == "payment_methods":
            return 200, self.ogg[parti[1]]
        if parti[0] == "setup_intents":
            return 200, self.ogg[parti[1]]
        if p == "/payment_intents" and m == "POST":
            if self.rifiuta_addebito:
                codice, self.rifiuta_addebito = self.rifiuta_addebito, ""
                return 402, {"error": {"type": "card_error", "code": "authentication_required" if codice == "authentication_required" else "card_declined",
                                       "decline_code": codice, "message": "rifiutata"}}
            assert d["off_session"] == "true" and d["confirm"] == "true"
            return 200, self.nuovo("pi", object="payment_intent", status="succeeded", amount=int(d["amount"]), currency=d["currency"],
                                   customer=d["customer"], payment_method=d["payment_method"],
                                   metadata={k[9:-1]: v for k, v in d.items() if k.startswith("metadata[")})
        if parti[0] == "payment_intents" and parti[-1] == "cancel":
            return 200, {"id": parti[1], "status": "canceled"}
        if p == "/invoices" and m == "GET":
            return 200, {"data": [o for o in self.ogg.values() if o["id"].startswith("in_") and o.get("subscription") == d.get("subscription")
                                  and o.get("status") == d.get("status")]}
        if p == "/invoice_payments" and m == "GET":
            if isinstance(d, list):
                d = dict(d)
            if d.get("payment[payment_intent]"):  # cercare la fattura di un addebito (versione «basil»)
                return 200, {"data": [o for o in self.ogg.values() if o["id"].startswith("inpay_")
                                      and (o.get("payment") or {}).get("payment_intent") == d["payment[payment_intent]"]]}
            return 200, {"data": [o for o in self.ogg.values() if o["id"].startswith("inpay_") and o.get("invoice") == d.get("invoice")
                                  and o.get("status") == d.get("status")]}
        if p == "/charges" and m == "GET":  # tutti i pagamenti di un cliente, due per volta
            suoi = [o for o in self.ogg.values() if o["id"].startswith("ch_") and o["customer"] == d["customer"]][::-1]
            da = next((i + 1 for i, o in enumerate(suoi) if o["id"] == d.get("starting_after")), 0)
            return 200, {"data": suoi[da:da + 2], "has_more": len(suoi) > da + 2}
        if p == "/refunds" and m == "POST":
            pi = self.ogg.get(d["payment_intent"])
            gia = sum(r["amount"] for r in self.ogg.values() if r["id"].startswith("re_") and r["payment_intent"] == d["payment_intent"])
            if not pi or gia + int(d["amount"]) > pi["amount"]:
                return 400, {"error": {"message": "troppo da rimborsare"}}
            return 200, self.nuovo("re", object="refund", payment_intent=d["payment_intent"], amount=int(d["amount"]), metadata={
                k[9:-1]: v for k, v in d.items() if k.startswith("metadata[")})
        if p == "/billing_portal/sessions":
            if self.portale_spento:
                return 400, {"error": {"message": "No configuration provided"}}
            return 200, {"url": "https://billing.stripe.com/p/session/prova"}
        return 404, {"error": {"message": f"sconosciuto {m} {p}"}}

    # --- quello che farebbe l'utente sulle pagine di Stripe
    def carta(self, marca="visa", ultime="4242"):
        return self.nuovo("pm", object="payment_method", type="card", card={"brand": marca, "last4": ultime})["id"]

    def paga(self, id_sessione, creato=None):
        s = self.ogg[id_sessione]
        s.update(status="complete")
        pm = self.carta()
        if s["mode"] == "payment":
            importo = int(s["dati"]["line_items[0][price_data][unit_amount]"])
            pi = self.nuovo("pi", object="payment_intent", status="succeeded", amount=importo, currency="eur")
            s.update(payment_status="paid", amount_total=importo, currency="eur", payment_intent=pi["id"])
        elif s["mode"] == "subscription":
            prezzo = self.ogg[s["dati"]["line_items[0][price]"]]
            prova = int(s["dati"].get("subscription_data[trial_end]") or 0)
            fine = prova or int(time.time()) + 30 * 86400
            # Come nella versione «basil»: la fine del periodo sta sulla voce, non sull'abbonamento.
            sub = self.nuovo("sub", object="subscription", status="trialing" if prova else "active", trial_end=prova or None,
                             customer=s["customer"], created=int(time.time()) + self.n,
                             cancel_at_period_end=False, cancel_at=None, default_payment_method=pm,
                             metadata={"username": s["dati"]["subscription_data[metadata][username]"]},
                             items={"data": [{"id": f"si_{self.n}", "price": prezzo, "current_period_start": int(time.time()), "current_period_end": fine}]})
            s.update(subscription=sub["id"], payment_status="paid")
            if not prova:  # pagato adesso: la fattura e il suo pagamento (come nella versione «basil»)
                pi = self.nuovo("pi", object="payment_intent", status="succeeded", amount=prezzo["unit_amount"], currency="eur")
                fattura = self.nuovo("in", object="invoice", subscription=sub["id"], status="paid", amount_paid=prezzo["unit_amount"],
                                     created=int(time.time()), billing_reason="subscription_create")
                sub["latest_invoice"] = fattura["id"]
                self.nuovo("inpay", object="invoice_payment", invoice=fattura["id"], status="paid", amount_paid=prezzo["unit_amount"],
                           payment={"type": "payment_intent", "payment_intent": pi["id"]})
        else:
            si = self.nuovo("seti", object="setup_intent", status="succeeded", payment_method=pm)
            s.update(setup_intent=si["id"], payment_status="no_payment_required")
        return s

    def conta(self, metodo, percorso):
        return sum(1 for m, p, _, _ in self.richieste if m == metodo and p == "/v1" + percorso)

    def ultima(self, metodo, percorso):
        return next(d for m, p, d, _ in reversed(self.richieste) if m == metodo and p == "/v1" + percorso)


S = FintoStripe()
pagamenti._trasporto = httpx.MockTransport(S)

def firma(corpo: bytes):
    t = int(time.time())
    return f"t={t},v1=" + hmac.new(b"whsec_prova", f"{t}.".encode() + corpo, hashlib.sha256).hexdigest()

def avviso_stripe(client, tipo, oggetto):
    corpo = json.dumps({"type": tipo, "data": {"object": oggetto}}).encode()
    return client.post("/api/pagamenti/stripe", content=corpo, headers={"stripe-signature": firma(corpo)})

def entra(nome):
    c = TestClient(main.app)
    chk(f"login {nome}", c.post("/login", data={"username": nome, "password": "segreta123"}).status_code == 200)
    return c

def metti(nome, **campi):
    def f(d):
        s = crediti._stato(d, piani.piano_di(nome))
        s.update(campi)
        d["_crediti"] = s
    preferenze.aggiorna_interni(nome, f)

def ricarica_di(nome):
    return crediti.ricarica(preferenze.interni(nome))

def da_dire(nome):
    return [x["testo"] for x in preferenze.interni(nome).get("_da_dire") or []]

finita = {"piano": "plus", "fino": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()}
for nome in ("anna", "bruno", "carla", "dario", "capo", "elio"):
    users.registra(nome, f"{nome}@prova.it", "segreta123", confermata=True)
for nome in ("bruno", "carla", "dario", "elio"):
    preferenze.aggiorna_interni(nome, lambda d: d.__setitem__("_prova", dict(finita)))
chk("anna in prova Plus, gli altri su Gratis", piani.piano_di("anna") == "plus" and piani.piano_di("carla") == "gratis")

# ================================================================ regole pure
chk("cifra libera: fasce 400/450/480 per euro",
    [crediti.crediti_per_euro(e) for e in (5, 9, 10, 24, 25, 200)] == [2000, 3600, 4500, 10800, 12000, 96000])
chk("i pacchetti sono la stessa regola", [(p["euro"], p["crediti"]) for p in crediti.PACCHETTI] == [(5, 2000), (10, 4500), (25, 12000)])
chk("cifra valida: solo euro interi tra 5 e 200", [crediti.euro_valido(x) for x in (5, 200, 4, 201, 15.0, True, "15", None)]
    == [True, True, False, False, False, False, False, False])
chk("un pagamento torna solo se i crediti non superano la fascia piu' alta",
    crediti.cifra_giusta(1500, 6750) and crediti.cifra_giusta(1500, 7200) and not crediti.cifra_giusta(1500, 7201)
    and not crediti.cifra_giusta(1550, 10) and not crediti.cifra_giusta(400, 10) and not crediti.cifra_giusta(True, 1))
ora = datetime.now(timezone.utc)
iso = lambda giorni: (ora + timedelta(days=giorni)).isoformat()
chk("abbonamento attivo: vale", piani.piano_abbonamento({"piano": "pro", "stato": "active", "fine": iso(10)}) == "pro")
chk("finito da 2 giorni senza notizie del rinnovo: vale ancora (margine)", piani.piano_abbonamento({"piano": "pro", "stato": "active", "fine": iso(-2)}) == "pro")
chk("finito da 4 giorni: non vale piu'", piani.piano_abbonamento({"piano": "pro", "stato": "active", "fine": iso(-4)}) is None)
chk("rinnovo non pagato da 6 giorni: vale ancora", piani.piano_abbonamento({"piano": "plus", "stato": "past_due", "fine": iso(25), "insoluto_dal": iso(-6)}) == "plus")
chk("rinnovo non pagato da 8 giorni: si ferma", piani.piano_abbonamento({"piano": "plus", "stato": "past_due", "fine": iso(25), "insoluto_dal": iso(-8)}) is None)
chk("chiuso, non pagato, incompleto: niente", all(piani.piano_abbonamento({"piano": "max", "stato": x, "fine": iso(10)}) is None
                                                  for x in ("canceled", "unpaid", "incomplete", "incomplete_expired", "paused")))
chk("sceso a Plus: tiene Max fino alla fine del mese pagato",
    piani.piano_abbonamento({"piano": "plus", "stato": "active", "fine": iso(10), "piano_fino": {"piano": "max", "fino": iso(10)}}) == "max")
chk("e dopo, Plus", piani.piano_abbonamento({"piano": "plus", "stato": "active", "fine": iso(40), "piano_fino": {"piano": "max", "fino": iso(-1)}}) == "plus")
chk("dati strani: niente", piani.piano_abbonamento({"piano": "oro", "stato": "active", "fine": iso(10)}) is None and piani.piano_abbonamento(None) is None)
adesso = time.time()
chk("rinnovo da controllare: periodo finito e non controllato da un'ora",
    piani.abbonamento_da_controllare({"id": "sub_x", "stato": "active", "fine": iso(-0.1), "controllato": adesso - 4000}, adesso)
    and not piani.abbonamento_da_controllare({"id": "sub_x", "stato": "active", "fine": iso(-0.1), "controllato": adesso - 100}, adesso)
    and not piani.abbonamento_da_controllare({"id": "sub_x", "stato": "active", "fine": iso(5), "controllato": 0}, adesso)
    and piani.abbonamento_da_controllare({"id": "sub_x", "stato": "past_due", "fine": iso(5), "controllato": 0}, adesso))

# ================================================================ crediti extra a cifra libera
ca = entra("anna")
r = ca.post("/api/pagamenti/crediti", json={"euro": 15, "consenso": True})
chk("in prova senza abbonamento: il credito si compra lo stesso (non scade, e non serve un piano)", r.status_code == 200 and "url" in r.json(), r.text)
# Anna si abbona durante la prova (paga a fine prova, come su Stripe: stato «trialing»): adesso si'.
preferenze.aggiorna_interni("anna", lambda d: d.__setitem__("_abbonamento", {"piano": "plus", "stato": "trialing", "fine": iso(30)}))
r = ca.post("/api/pagamenti/crediti", json={"euro": 15, "consenso": True})
chk("cifra libera 15 €: pagina di Stripe", r.status_code == 200 and r.json()["url"].startswith("https://checkout.stripe.com/"), r.text)
inviati = S.ultima("POST", "/checkout/sessions")
chk("a Stripe: 1500 centesimi, 6750 crediti, cliente di anna, ritorno con la sessione",
    inviati["line_items[0][price_data][unit_amount]"] == "1500" and inviati["metadata[crediti]"] == "6750"
    and inviati["metadata[username]"] == "anna" and inviati["customer"].startswith("cus_") and inviati["mode"] == "payment"
    and inviati["success_url"] == "https://jack.prova/chat?crediti=ok&sessione={CHECKOUT_SESSION_ID}", inviati)
cliente_anna = inviati["customer"]
chk("a Stripe anche quando ha dato il consenso", bool(inviati.get("metadata[consenso]")), inviati)
chk("il consenso resta salvato, con la versione delle condizioni",
    (preferenze.interni("anna").get("_consensi") or [{}])[-1].get("condizioni") == pagamenti.VERSIONE_CONDIZIONI)
r = ca.post("/api/pagamenti/crediti", json={"euro": 15})
chk("senza la casella spuntata: niente pagina di pagamento", r.status_code == 400 and "spunta la casella" in r.json()["error"], r.text)
chk("cliente Stripe creato con email e nome utente", S.ogg[cliente_anna]["email"] == "anna@prova.it" and S.ogg[cliente_anna]["metadata"]["username"] == "anna")
ca.post("/api/pagamenti/crediti", json={"pacchetto": 0, "consenso": True})
chk("il secondo acquisto usa lo stesso cliente", S.conta("POST", "/customers") == 1 and S.ultima("POST", "/checkout/sessions")["customer"] == cliente_anna)
for sbagliato in ({"euro": 4}, {"euro": 201}, {"euro": 15.5}, {"euro": "15"}, {"euro": True}, {"pacchetto": 3}, {}):
    r = ca.post("/api/pagamenti/crediti", json={**sbagliato, "consenso": True})
    chk(f"rifiutato {sbagliato}", r.status_code == 400, r.text)
id_cs = [o for o in S.ogg if o.startswith("cs_")][0]
S.paga(id_cs)
r = ca.post("/api/pagamenti/conferma", json={"sessione": id_cs})
chk("ritorno: 6750 crediti extra", r.json() == {"tipo": "crediti", "pagato": True, "crediti": 6750, "extra": 6750}, r.text)
chk("una volta sola", ca.post("/api/pagamenti/conferma", json={"sessione": id_cs}).json()["extra"] == 6750)
r = entra("bruno").post("/api/pagamenti/crediti", json={"euro": 15, "consenso": True})
chk("anche con Gratis il credito si compra", r.status_code == 200 and "url" in r.json(), r.text)
chk("a Stripe: «Jack · credito», quanto si riceve e che non scade", S.ultima("POST", "/checkout/sessions")["line_items[0][price_data][product_data][name]"] == "Jack · credito"
    and "16,87" in S.ultima("POST", "/checkout/sessions")["line_items[0][price_data][product_data][description]"].replace(".", ","), S.ultima("POST", "/checkout/sessions"))
from app import opere
suo = opere._nuova("bruno", "chat 1&x", "fammi il sito", {"tipo": "sito", "titolo": "Sito", "stili": ["tovaglia"]})["id"]
r = entra("bruno").post("/api/pagamenti/crediti", json={"pacchetto": 0, "consenso": True, "lavoro": suo, "stile": "tovaglia"})
sessione = S.ultima("POST", "/checkout/sessions")
chk("ricarica fatta per un lavoro: si torna nella sua chat e si sa quale", sessione["success_url"] == f"https://jack.prova/chat?c=chat%201%26x&crediti=ok&sessione={{CHECKOUT_SESSION_ID}}&lavoro={suo}&stile=tovaglia"
    and sessione["cancel_url"] == "https://jack.prova/chat?c=chat%201%26x&crediti=annullato", sessione)
for nome, corpo in (("scritto male", {"lavoro": "x&y=1/../", "stile": "tovaglia"}), ("con uno stile inventato", {"lavoro": suo, "stile": "TOVAGLIA<"})):
    entra("bruno").post("/api/pagamenti/crediti", json={"pacchetto": 0, "consenso": True, **corpo})
    chk(f"un lavoro {nome} non entra nell'indirizzo", S.ultima("POST", "/checkout/sessions")["success_url"] == "https://jack.prova/chat?crediti=ok&sessione={CHECKOUT_SESSION_ID}")
entra("anna").post("/api/pagamenti/crediti", json={"pacchetto": 0, "consenso": True, "lavoro": suo, "stile": "tovaglia"})
chk("il lavoro di un'altra persona nemmeno", "lavoro" not in S.ultima("POST", "/checkout/sessions")["success_url"])

print("--- Pagamenti e ricevute")
chk("chi non ha ancora pagato: niente", entra("bruno").post("/api/pagamenti/pagati").json() == {"pagati": []})
for quanto, cosa, reso, riuscito in ((2000, {}, 0, True), (1000, {"tipo": "crediti"}, 0, True), (1000, {"tipo": "ricarica"}, 0, False), (2500, {"tipo": "ricarica"}, 500, True)):
    S.nuovo("ch", object="charge", customer=cliente_anna, amount=quanto, amount_refunded=reso, paid=riuscito, status="succeeded" if riuscito else "failed",
            metadata=cosa, created=int(time.time()), receipt_url="https://pay.stripe.com/receipts/prova")
S.nuovo("ch", object="charge", customer="cus_altro", amount=9900, amount_refunded=0, paid=True, status="succeeded", metadata={}, created=1, receipt_url="")
r = entra("anna").post("/api/pagamenti/pagati")
chk("tutti i suoi pagamenti riusciti, dal piu' nuovo, con la ricevuta", [(x["cosa"], x["c"], x["reso"]) for x in r.json()["pagati"]] == [("credito", 2000, 500), ("credito", 1000, 0), ("piano", 2000, 0)]
    and all(x["ricevuta"].startswith("https://pay.stripe.com/") and x["t"][:4].isdigit() for x in r.json()["pagati"]), r.text)
chk("la pagina Credito sa che le ricevute ci sono", ca.get("/api/credito").json()["ricevute"] is True)
preferenze.aggiorna_interni("bruno", lambda d: d.__setitem__("_ricarica", {"massimo": 10, "speso": 800, "mese": crediti._mese()}))
r = entra("bruno").post("/api/pagamenti/crediti", json={"pacchetto": 0, "consenso": True})
chk("oltre il massimo del mese che si e' dato: si ferma e lo dice", r.status_code == 400 and "massimo di 10 €" in r.json()["error"] and "8 €" in r.json()["error"], r.text)
preferenze.aggiorna_interni("bruno", lambda d: d.pop("_ricarica"))

# ================================================================ abbonamento
cc = entra("carla")
r = cc.post("/api/pagamenti/piano", json={"piano": "pro", "consenso": True})
chk("Abbonati a Pro: pagina di Stripe", r.status_code == 200 and r.json()["url"].startswith("https://checkout.stripe.com/"), r.text)
inviati = S.ultima("POST", "/checkout/sessions")
prezzo_pro = S.ogg[inviati["line_items[0][price]"]]
chk("abbonamento: prezzo mensile di Pro creato da solo (100 €, euro, IVA inclusa, piano nei metadati)",
    inviati["mode"] == "subscription" and prezzo_pro["unit_amount"] == 10000 and prezzo_pro["recurring"] == {"interval": "month"}
    and prezzo_pro["lookup_key"] == "jack_pro_mese_10000" and prezzo_pro["metadata"] == {"piano": "pro"}
    and inviati["subscription_data[metadata][username]"] == "carla"
    and inviati["success_url"] == "https://jack.prova/chat?abbonamento=ok&sessione={CHECKOUT_SESSION_ID}", inviati)
r = cc.post("/api/pagamenti/piano", json={"piano": "pro"})
chk("abbonamento nuovo senza la casella: rifiutato", r.status_code == 400 and "spunta la casella" in r.json()["error"], r.text)
pagamenti._PREZZI.clear()  # come un server appena riavviato: il prezzo si ritrova, non se ne crea un altro
cc.post("/api/pagamenti/piano", json={"piano": "pro", "consenso": True})
chk("il prezzo non si crea due volte", S.conta("POST", "/prices") == 1)
cs_carla = S.paga([o for o in S.ogg if o.startswith("cs_")][-1])
chk("piano prima di tornare: ancora Gratis", piani.piano_di("carla") == "gratis")
r = cc.post("/api/pagamenti/conferma", json={"sessione": cs_carla["id"]})
chk("ritorno: abbonamento Pro attivo", r.json() == {"tipo": "abbonamento", "attivo": True, "piano": "pro"}, r.text)
chk("ora carla e' su Pro, con Jack Code", piani.piano_di("carla") == "pro" and piani.ammette("carla", "jack_code"))
w = cc.get("/api/whoami").json()
ab = w["pagamenti"]["abbonamento"]
chk("pagina Piano: Pro, 100 €, si rinnova il ...", ab and ab["piano"] == "pro" and ab["prezzo"] == 10000 and ab["rinnovo"] and not ab["disdetto"], w["pagamenti"])
chk("la carta dell'abbonamento diventa quella del cliente (servira' alla ricarica)",
    w["pagamenti"]["carta"] == "Visa •••• 4242" and S.ogg[cs_carla["customer"]]["invoice_settings"]["default_payment_method"], w["pagamenti"])
sub1 = cs_carla["subscription"]
chk("ancora un ritorno: niente doppioni", cc.post("/api/pagamenti/conferma", json={"sessione": cs_carla["id"]}).json()["attivo"] is True)
r = avviso_stripe(cc, "customer.subscription.updated", {"id": sub1, "object": "subscription", "metadata": {"username": "carla"}, "status": "canceled"})
chk("avviso di Stripe: si rilegge lo stato vero (attivo), non quello scritto nell'avviso", r.status_code == 200 and piani.piano_di("carla") == "pro", r.text)

# Due abbonamenti insieme (pagato da due schede): resta il piu' recente, l'altro si chiude con il conguaglio.
pagamenti._PREZZI.clear()
id2 = asyncio.run(pagamenti._pagina("carla", {"mode": "subscription", "line_items[0][price]": prezzo_pro["id"],
                                               "subscription_data[metadata][username]": "carla"})).rsplit("/", 1)[-1]
S.paga(id2)
cc.post("/api/pagamenti/conferma", json={"sessione": id2})
sub2 = S.ogg[id2]["subscription"]
resi_doppio = [o for o in S.ogg.values() if o["id"].startswith("re_") and o.get("metadata", {}).get("motivo") == "abbonamento doppio"]
chk("due abbonamenti: chiuso il vecchio, resta il nuovo",
    S.ogg[sub1]["status"] == "canceled" and preferenze.interni("carla")["_abbonamento"]["id"] == sub2
    and piani.piano_di("carla") == "pro")
chk("i giorni non usati del vecchio tornano sulla carta (non restano come credito su Stripe)",
    S.ogg[sub1].get("latest_invoice") is None or len(resi_doppio) == 1, resi_doppio)
avviso_stripe(cc, "customer.subscription.deleted", {"id": sub1, "object": "subscription", "metadata": {"username": "carla"}})
chk("l'avviso della chiusura del vecchio non tocca quello buono", piani.piano_di("carla") == "pro")

# Sale ma la banca vuole una conferma: si va sulla fattura di Stripe, il piano non cambia finche' non paga.
S.conferma_banca = True
r = cc.post("/api/pagamenti/piano", json={"piano": "max", "consenso": True})
chk("conferma della banca: Jack manda alla pagina della fattura, il piano resta Pro finche' non paga",
    r.json().get("url") == "https://invoice.stripe.com/i/conferma" and "conferma" in r.json()["testo"] and piani.piano_di("carla") == "pro"
    and S.ogg[sub2]["items"]["data"][0]["price"]["metadata"]["piano"] == "pro", r.text)
# Sale: paga subito la differenza.
r = cc.post("/api/pagamenti/piano", json={"piano": "max", "consenso": True})
mandato = S.ultima("POST", f"/subscriptions/{sub2}")
chk("Pro -> Max: subito, con conguaglio pagato adesso", r.status_code == 200 and r.json().get("fatto") and "differenza" in r.json()["testo"]
    and mandato["proration_behavior"] == "always_invoice" and mandato["payment_behavior"] == "pending_if_incomplete"
    and piani.piano_di("carla") == "max", (r.text, mandato))
# Scende: tiene Max fino alla fine del mese.
r = cc.post("/api/pagamenti/piano", json={"piano": "plus", "consenso": True})
mandato = S.ultima("POST", f"/subscriptions/{sub2}")
ab = cc.get("/api/whoami").json()["pagamenti"]["abbonamento"]
chk("Max -> Plus: nessun conguaglio, Max resta fino alla fine del mese",
    r.json().get("fatto") and "resti su Max" in r.json()["testo"] and mandato["proration_behavior"] == "none"
    and piani.piano_di("carla") == "max" and ab["piano"] == "plus" and ab["piano_ora"] == "max" and ab["cambio_il"], (r.text, ab))
r = cc.post("/api/pagamenti/piano", json={"piano": "pro", "consenso": True})
chk("Plus (con Max pagato) -> Pro: e' ancora scendere rispetto a Max",
    S.ogg[sub2]["items"]["data"][0]["price"]["metadata"]["piano"] == "pro" and piani.piano_di("carla") == "max"
    and S.ogg[sub2]["ultimo_conguaglio"] == "none", r.text)
r = cc.post("/api/pagamenti/piano", json={"piano": "max", "consenso": True})
chk("e tornare a Max annulla il cambio, senza pagare di nuovo",
    r.json().get("fatto") and S.ogg[sub2]["ultimo_conguaglio"] == "none" and "piano_fino" not in preferenze.interni("carla")["_abbonamento"]
    and piani.piano_di("carla") == "max", r.text)
r = cc.post("/api/pagamenti/piano", json={"piano": "max", "consenso": True})
chk("scegliere il piano che hai gia': rifiutato", r.status_code == 400 and "già" in r.json()["error"], r.text)

# Disdetta e riattivazione.
r = cc.post("/api/pagamenti/disdici", json={})
ab = cc.get("/api/whoami").json()["pagamenti"]["abbonamento"]
chk("Disdici: resta fino alla fine del mese, poi Gratis", r.json().get("fatto") and "poi torni a Gratis" in r.json()["testo"]
    and S.ogg[sub2]["cancel_at_period_end"] is True and ab["disdetto"] and ab["termina"] and piani.piano_di("carla") == "max", (r.text, ab))
chk("Disdici due volte: rifiutato", cc.post("/api/pagamenti/disdici", json={}).status_code == 400)
r = cc.post("/api/pagamenti/disdici", json={"riattiva": True})
chk("Riattiva: si rinnova di nuovo", r.json().get("fatto") and S.ogg[sub2]["cancel_at_period_end"] is False and S.ogg[sub2]["cancel_at"] is None
    and not cc.get("/api/whoami").json()["pagamenti"]["abbonamento"]["disdetto"], r.text)
cc.post("/api/pagamenti/disdici", json={})
r = cc.post("/api/pagamenti/piano", json={"piano": "pro", "consenso": True})
chk("scegliere un piano da disdetto lo riattiva", S.ogg[sub2]["cancel_at_period_end"] is False and r.json().get("fatto"), r.text)

# Rinnovo non pagato, poi pagato (fattura nella forma nuova di Stripe).
S.ogg[sub2]["status"] = "past_due"
fattura = {"id": "in_rinnovo1", "object": "invoice", "billing_reason": "subscription_cycle",
           "parent": {"type": "subscription_details", "subscription_details": {"subscription": sub2}}}
avviso_stripe(cc, "invoice.payment_failed", fattura)
avviso_stripe(cc, "invoice.payment_failed", fattura)
chk("rinnovo rifiutato: avviso in chat una volta sola, piano ancora valido per una settimana",
    sum("non è stato pagato" in t for t in da_dire("carla")) == 1 and piani.piano_di("carla") == "max"
    and cc.get("/api/whoami").json()["pagamenti"]["abbonamento"]["insoluto"] is True, da_dire("carla"))
r = cc.post("/api/pagamenti/piano", json={"piano": "plus", "consenso": True})
chk("con il rinnovo non pagato non si cambia piano", r.status_code == 400 and "carta" in r.json()["error"], r.text)
S.ogg[sub2]["status"] = "active"
avviso_stripe(cc, "invoice.paid", {"id": "in_rinnovo2", "object": "invoice", "subscription": sub2})
chk("rinnovo pagato: tutto a posto", "insoluto_dal" not in preferenze.interni("carla")["_abbonamento"]
    and not cc.get("/api/whoami").json()["pagamenti"]["abbonamento"]["insoluto"])

# Il rinnovo che tarda: Jack chiede lui a Stripe (al massimo una volta l'ora), durante una chat.
preferenze.aggiorna_interni("carla", lambda d: d["_abbonamento"].update(fine=iso(-0.5), controllato=0))
dopo = crediti.prenota_messaggio("carla")
chk("mese finito senza notizie: da controllare", dopo.get("abbonamento") is True and "ricarica" not in dopo, dopo)
asyncio.run(pagamenti.dopo_il_messaggio("carla", dopo))
salvato = preferenze.interni("carla")["_abbonamento"]
chk("riletto da Stripe: fine del mese aggiornata", piani._data(salvato["fine"]) > datetime.now(timezone.utc) + timedelta(days=20), salvato)
chk("e per un'ora non si richiede", crediti.prenota_messaggio("carla")["abbonamento"] is False)

# Carta e fatture.
r = cc.post("/api/pagamenti/portale", json={})
chk("Carta e fatture: portale di Stripe", r.json().get("url", "").startswith("https://billing.stripe.com/"), r.text)
S.portale_spento = True
r = cc.post("/api/pagamenti/portale", json={})
chk("portale non ancora salvato in Stripe: messaggio chiaro", r.status_code == 400 and "non è ancora pronta" in r.json()["error"], r.text)
S.portale_spento = False
pm_nuova = S.carta("mastercard", "5555")
S.ogg[cs_carla["customer"]]["invoice_settings"]["default_payment_method"] = pm_nuova
avviso_stripe(cc, "customer.updated", S.ogg[cs_carla["customer"]])
chk("carta cambiata nel portale: Jack la mostra", cc.get("/api/whoami").json()["pagamenti"]["carta"] == "Mastercard •••• 5555")

# Fine dell'abbonamento.
S.ogg[sub2]["status"] = "canceled"
avviso_stripe(cc, "customer.subscription.deleted", {"id": sub2, "object": "subscription", "metadata": {"username": "carla"}})
chk("abbonamento chiuso: torna Gratis", piani.piano_di("carla") == "gratis" and cc.get("/api/whoami").json()["pagamenti"]["abbonamento"] is None)
r = cc.post("/api/pagamenti/piano", json={"piano": "plus", "consenso": True})
chk("e si puo' riabbonare da capo", r.json().get("url", "").startswith("https://checkout.stripe.com/") and S.ultima("POST", "/checkout/sessions")["mode"] == "subscription", r.text)

r = entra("capo").post("/api/pagamenti/piano", json={"piano": "max", "consenso": True})
chk("amministratore: non paga", r.status_code == 400 and "senza pagare" in r.json()["error"], r.text)
chk("piano inventato: rifiutato", cc.post("/api/pagamenti/piano", json={"piano": "oro", "consenso": True}).status_code == 400)

# ================================================================ ricarica automatica
scelte = {"attiva": True, "euro": 10, "soglia": 500, "tetto": 30, "consenso": True}
for sbagliato in ({**scelte, "euro": 3}, {**scelte, "soglia": 50}, {**scelte, "tetto": 5}, {**scelte, "tetto": 5000}, {**scelte, "attiva": "si"}, {**scelte, "euro": 10.5}):
    r = ca.post("/api/pagamenti/ricarica", json=sbagliato)
    chk(f"ricarica rifiutata {sbagliato}", r.status_code == 400, r.text)
r = entra("bruno").post("/api/pagamenti/ricarica", json=scelte)
chk("anche con Gratis la ricarica automatica si accende (prima la carta)", r.status_code == 200 and r.json().get("url"), r.text)
r = ca.post("/api/pagamenti/ricarica", json=scelte)
inviati = S.ultima("POST", "/checkout/sessions")
chk("senza carta salvata: pagina di Stripe per salvarla (niente addebito)", r.json().get("url") and inviati["mode"] == "setup"
    and inviati["currency"] == "eur" and inviati["success_url"].startswith("https://jack.prova/chat?carta=ok"), (r.text, inviati))
chk("intanto spenta, in attesa della carta", ricarica_di("anna")["attiva"] is False and ricarica_di("anna")["in_attesa_carta"] is True)
cs_carta = S.paga([o for o in S.ogg if o.startswith("cs_")][-1])
r = ca.post("/api/pagamenti/conferma", json={"sessione": cs_carta["id"]})
chk("carta salvata: la ricarica si accende", r.json() == {"tipo": "carta", "salvata": True, "carta": "Visa •••• 4242", "ricarica": True}
    and S.ogg[cliente_anna]["invoice_settings"]["default_payment_method"], r.text)

# Quando serve: solo dopo aver speso del credito, se e' sceso sotto la soglia. I messaggi non lo toccano.
metti("anna", settimana_usati=crediti.CREDITI["max"]["settimana"], extra=400)
try:
    crediti.prenota_messaggio("anna"); fermata = False
except crediti.Esauriti:
    fermata = True
chk("a limite finito i messaggi si fermano: non toccano il credito e non fanno partire la ricarica", fermata and crediti.stato("anna")["extra"] == 400)
def serve():
    d = preferenze.interni("anna")
    return crediti.serve_ricarica(d, crediti._stato(d, "plus"))
chk("400 di credito, soglia 500: serve", serve() is True)
metti("anna", extra=600)
chk("600, sopra la soglia: non serve", serve() is False)
chk("i 15 € ricaricati a mano contano nel massimo del mese", ricarica_di("anna")["speso"] == 1500, ricarica_di("anna"))
preferenze.aggiorna_interni("anna", lambda d: d["_ricarica"].update(speso=0))  # si riparte da zero per provare il tetto
metti("anna", extra=399)
fatto, _ = asyncio.run(pagamenti.ricarica("anna"))
pi = S.ultima("POST", "/payment_intents")
chiave = [c for m, p, _, c in S.richieste if p == "/v1/payment_intents"][-1]
chk("ricarica: 10 € con la carta salvata, senza l'utente, con chiave anti-doppione",
    fatto and pi["amount"] == "1000" and pi["off_session"] == "true" and pi["customer"] == cliente_anna and pi["metadata[tipo]"] == "ricarica"
    and pi["metadata[crediti]"] == "4500" and pi["automatic_payment_methods[allow_redirects]"] == "never" and chiave.startswith("jack-ricarica-"), pi)
r_anna = ricarica_di("anna")
chk("4500 crediti aggiunti, 10 € spesi questo mese, avviso in chat", crediti.stato("anna")["extra"] == 399 + 4500 and r_anna["speso"] == 1000
    and any("Ricarica automatica: 11,25 € di credito aggiunti (10 €)" in t for t in da_dire("anna")), (r_anna, da_dire("anna")))
a = crediti.avvisi("anna")
chk("l'avviso arriva sotto la prossima risposta, una volta", any(x["tipo"] == "pagamenti" and "di credito aggiunti" in x["testo"] for x in a)
    and not any(x["tipo"] == "pagamenti" for x in crediti.avvisi("anna")), a)
metti("anna", extra=100)
chk("subito dopo (meno di un minuto): non riparte", asyncio.run(pagamenti.ricarica("anna"))[0] is False and S.conta("POST", "/payment_intents") == 1)
ADESSO[0] += 61
chk("dopo un minuto: seconda ricarica (20 €)", asyncio.run(pagamenti.ricarica("anna"))[0] is True and ricarica_di("anna")["speso"] == 2000)
ADESSO[0] += 61
metti("anna", extra=100)
chk("terza: arriva esattamente al tetto di 30 €", asyncio.run(pagamenti.ricarica("anna"))[0] is True and ricarica_di("anna")["speso"] == 3000)
ADESSO[0] += 61
metti("anna", extra=0)
fatto, motivo = asyncio.run(pagamenti.ricarica("anna", 1))
chk("oltre il tetto: niente addebito, e si dice perche'", not fatto and "tetto di 30 €" in motivo and S.conta("POST", "/payment_intents") == 3, motivo)
chk("avviso del tetto in chat una volta sola", sum("tetto di 30 €" in t for t in da_dire("anna")) == 1)
asyncio.run(pagamenti.ricarica("anna", 1))
chk("(non si ripete)", sum("tetto di 30 €" in t for t in da_dire("anna")) == 1)
ADESSO[0] = datetime(2031, 1, 2, 10, 0, tzinfo=piani._fuso()).timestamp()
chk("mese nuovo: la spesa riparte da zero", ricarica_di("anna")["speso"] == 0)
scelte = {**scelte, "tetto": 300}
chk("tetto alzato", ca.post("/api/pagamenti/ricarica", json=scelte).json()["ricarica"]["tetto"] == 300)

# Due richieste insieme: un addebito solo.
async def due_insieme():
    return await asyncio.gather(pagamenti.ricarica("anna", 1), pagamenti.ricarica("anna", 1))
prima = S.conta("POST", "/payment_intents")
esiti = asyncio.run(due_insieme())
chk("due messaggi insieme: un addebito solo", S.conta("POST", "/payment_intents") == prima + 1 and crediti.stato("anna")["extra"] == 4500, esiti)

# La rete cade durante l'addebito: si riprova con la stessa chiave, Stripe non addebita due volte.
ADESSO[0] += 61
metti("anna", extra=0)
S.rete_giu = 2
fatto, _ = asyncio.run(pagamenti.ricarica("anna", 1))
chiavi = [c for m, p, _, c in S.richieste if p == "/v1/payment_intents"]
chk("rete caduta e ripresa: una ricarica sola", fatto and len(set(chiavi)) == len(chiavi) and crediti.stato("anna")["extra"] == 4500)

# Carta rifiutata: si spegne e lo dice.
ADESSO[0] += 61
metti("anna", extra=0)
S.rifiuta_addebito = "insufficient_funds"
fatto, motivo = asyncio.run(pagamenti.ricarica("anna", 1))
r_anna = ricarica_di("anna")
chk("fondi insufficienti: ricarica spenta, motivo salvato e detto in chat", not fatto and r_anna["attiva"] is False
    and r_anna["errore"] == "Sulla carta non ci sono fondi sufficienti." and any("non è riuscita: sulla carta" in t for t in da_dire("anna")), r_anna)
chk("spenta: non riprova da sola", asyncio.run(pagamenti.ricarica("anna", 1))[0] is False)
r = ca.post("/api/pagamenti/ricarica", json=scelte)
chk("riaccesa (la carta c'e' gia'): niente pagina, errore cancellato", r.json()["ricarica"]["attiva"] is True and r.json()["ricarica"]["errore"] == "", r.text)
ADESSO[0] += 61
S.rifiuta_addebito = "authentication_required"
asyncio.run(pagamenti.ricarica("anna", 1))
chk("la banca vuole una conferma: spenta, con il motivo", ricarica_di("anna")["errore"].startswith("La banca chiede una conferma"))
ca.post("/api/pagamenti/ricarica", json=scelte)

# In sottofondo, dopo un lavoro pagato col credito che scende sotto la soglia (credito.con).
from app import credito
ADESSO[0] += 61
metti("anna", extra=1500)
prima = S.conta("POST", "/payment_intents")
async def lavoro_poi_aspetta():
    messo = await credito.con(credito.metti_da_parte, "anna", "lavoro1", "sito", "Trattoria Verdolini")
    await asyncio.gather(*list(pagamenti._COMPITI))
    return messo
messo = asyncio.run(lavoro_poi_aspetta())
chk("dopo un lavoro da 3 €: ricarica in sottofondo", messo["ok"] and S.conta("POST", "/payment_intents") == prima + 1
    and crediti.stato("anna")["extra"] == 300 + 4500, (messo, crediti.stato("anna")["extra"]))

# Un addebito che conferma dopo (es. SEPA): lo chiude l'avviso di Stripe, una volta sola.
pi_dopo = S.nuovo("pi", object="payment_intent", status="succeeded", amount=1000, currency="eur", customer=cliente_anna,
                  metadata={"username": "anna", "crediti": "4500", "tipo": "ricarica"})
preferenze.aggiorna_interni("anna", lambda d: d["_ricarica"].update(in_corso=ADESSO[0], pi=pi_dopo["id"]))
extra_prima = crediti.stato("anna")["extra"]
avviso_stripe(ca, "payment_intent.succeeded", pi_dopo)
avviso_stripe(ca, "payment_intent.succeeded", pi_dopo)
chk("avviso di Stripe dell'addebito: crediti una volta sola, e non piu' «in corso»",
    crediti.stato("anna")["extra"] == extra_prima + 4500 and not ricarica_di("anna")["in_corso"])
falso = {**pi_dopo, "id": "pi_falso", "amount": 500}
avviso_stripe(ca, "payment_intent.succeeded", falso)
chk("4500 crediti pagati 5 €: non si aggiungono", crediti.stato("anna")["extra"] == extra_prima + 4500)
avviso_stripe(ca, "payment_intent.succeeded", {**pi_dopo, "id": "pi_checkout", "metadata": {"username": "anna", "crediti": "4500", "tipo": "crediti"}})
chk("gli addebiti delle pagine di Stripe non passano di qui (niente doppioni)", crediti.stato("anna")["extra"] == extra_prima + 4500)
r = ca.post("/api/pagamenti/ricarica", json={**scelte, "attiva": False})
chk("spegnere: ricarica spenta", r.json()["ricarica"]["attiva"] is False)

# ================================================================ account eliminato
cd = entra("dario")
cd.post("/api/pagamenti/piano", json={"piano": "plus", "consenso": True})
cs_dario = S.paga([o for o in S.ogg if o.startswith("cs_")][-1])
cd.post("/api/pagamenti/conferma", json={"sessione": cs_dario["id"]})
chk("dario abbonato a Plus", piani.piano_di("dario") == "plus")
S.errore_cancella = True
r = cd.post("/api/elimina-account", json={"password": "segreta123", "conferma": "ELIMINA"})
chk("Stripe non risponde: l'account NON si elimina (l'abbonamento continuerebbe ad addebitare)",
    r.status_code == 503 and users.ottieni_utente("dario") and S.ogg[cs_dario["subscription"]]["status"] == "active", r.text)
S.errore_cancella = False
r = cd.post("/api/elimina-account", json={"password": "segreta123", "conferma": "ELIMINA"})
chk("account eliminato: cliente chiuso su Stripe, abbonamento fermato subito",
    r.status_code == 200 and not users.ottieni_utente("dario") and S.ogg[cs_dario["customer"]].get("deleted")
    and S.ogg[cs_dario["subscription"]]["status"] == "canceled", r.text)
avviso_stripe(cc, "customer.subscription.deleted", {"id": cs_dario["subscription"], "object": "subscription", "metadata": {"username": "dario"}})
chk("avvisi per un account che non c'e' piu': nessun dato rimesso", preferenze.interni("dario") == {})

# ================================================================ avvisi di Stripe da riprovare
S.rete_giu = 10
r = avviso_stripe(cc, "invoice.paid", {"id": "in_x", "object": "invoice", "subscription": sub2})
S.rete_giu = 0
chk("Stripe non risponde mentre Jack rilegge: errore, cosi' Stripe rimanda l'avviso", r.status_code == 503, r.text)
r = avviso_stripe(cc, "evento.sconosciuto", {"id": "x"})
chk("eventi che non servono: ignorati", r.status_code == 200)

# ================================================================ abbonarsi durante la prova gratuita
users.registra("fede", "fede@prova.it", "segreta123", confermata=True)
chk("fede e' nella prova di Plus (7 giorni)", piani.piano_di("fede") == "plus" and piani.prova_attiva("fede"))
cf = entra("fede")
w = cf.get("/api/whoami").json()["pagamenti"]
fine_prova = piani._data(piani.prova("fede")["fino"])
chk("pagina Piano: abbonandosi a Plus adesso si paga dalla fine della prova", w["plus_paghi_dal"] == pagamenti._giorno(fine_prova.isoformat()), w)
cf.post("/api/pagamenti/piano", json={"piano": "pro", "consenso": True})
chk("Pro durante la prova: si paga da subito (la prova e' di Plus)", "subscription_data[trial_end]" not in S.ultima("POST", "/checkout/sessions"))
cf.post("/api/pagamenti/piano", json={"piano": "plus", "consenso": True})
inviati = S.ultima("POST", "/checkout/sessions")
chk("Plus durante la prova: a Stripe la fine della prova, i giorni non si perdono",
    inviati.get("subscription_data[trial_end]") == str(int(fine_prova.timestamp())), inviati)
cs_fede = S.paga([o for o in S.ogg if o.startswith("cs_")][-1])
r = cf.post("/api/pagamenti/conferma", json={"sessione": cs_fede["id"]})
chk("ritorno: Plus attivo, e quando arriva il primo addebito",
    r.json() == {"tipo": "abbonamento", "attivo": True, "piano": "plus", "paghi_dal": pagamenti._giorno(fine_prova.isoformat())}, r.text)
ab = cf.get("/api/whoami").json()["pagamenti"]["abbonamento"]
chk("pagina Piano: abbonamento in prova, primo addebito alla fine della prova",
    ab["in_prova"] and ab["piano_ora"] == "plus" and ab["rinnovo"] == pagamenti._giorno(fine_prova.isoformat()), ab)
r = cf.post("/api/pagamenti/disdici", json={})
chk("disdire in prova: non si paga niente", "Non paghi niente" in r.json()["testo"], r.text)
r = cf.post("/api/pagamenti/disdici", json={"riattiva": True})
chk("riattivare in prova: dice quando arriva il primo addebito", "il primo addebito è il" in r.json()["testo"], r.text)
r = cf.post("/api/pagamenti/piano", json={"piano": "pro", "consenso": True})
cambio = S.ultima("POST", f"/subscriptions/{cs_fede['subscription']}")
chk("da Plus in prova a Pro: la prova finisce, si paga Pro intero da oggi",
    cambio.get("trial_end") == "now" and cambio["proration_behavior"] == "always_invoice" and piani.piano_di("fede") == "pro"
    and "La prova gratuita finisce qui" in r.json()["testo"] and "100 €" in r.json()["testo"], (cambio, r.text))
chk("e non e' piu' in prova", not cf.get("/api/whoami").json()["pagamenti"]["abbonamento"]["in_prova"])
users.registra("gino", "gino@prova.it", "segreta123", confermata=True)
preferenze.aggiorna_interni("gino", lambda d: d.__setitem__("_prova", {"piano": "plus", "fino": (datetime.now(timezone.utc) + timedelta(hours=30)).isoformat()}))
cg = entra("gino")
cg.post("/api/pagamenti/piano", json={"piano": "plus", "consenso": True})
chk("prova che finisce entro 2 giorni: Stripe non la accetta, si paga da subito",
    "subscription_data[trial_end]" not in S.ultima("POST", "/checkout/sessions") and cg.get("/api/whoami").json()["pagamenti"]["plus_paghi_dal"] == "")

# ================================================================ piano regalato
os.environ["PIANI_ASSEGNATI"] = "elio:pro"
ce = entra("elio")
r = ce.post("/api/pagamenti/piano", json={"piano": "plus", "consenso": True})
chk("piano regalato Pro: abbonarsi a Plus sarebbe pagare per niente", r.status_code == 400 and "senza pagare" in r.json()["error"], r.text)
r = ce.post("/api/pagamenti/piano", json={"piano": "max", "consenso": True})
cs_elio = S.paga([o for o in S.ogg if o.startswith("cs_")][-1])
ce.post("/api/pagamenti/conferma", json={"sessione": cs_elio["id"]})
chk("...ma se paga Max, ha Max (il regalo non toglie quello che paga)", piani.piano_di("elio") == "max")
os.environ["PIANI_ASSEGNATI"] = ""

# ================================================================ legge: chi vende, recesso entro 14 giorni
for k in ("TITOLARE_NOME", "TITOLARE_INDIRIZZO", "TITOLARE_PIVA", "SUPPORTO_EMAIL"):
    os.environ[k] = ""
chk("chiave di prova senza i dati del venditore: si puo' provare", pagamenti.attivi())
os.environ["STRIPE_SECRET_KEY"] = "sk_live_finta"
chk("soldi veri senza dire chi vende: pagamenti spenti", not pagamenti.attivi() and pagamenti.manca_venditore())
os.environ.update(TITOLARE_NOME="Mario Rossi", TITOLARE_INDIRIZZO="Via Roma 1, Roma", TITOLARE_PIVA="01234567890",
                  SUPPORTO_EMAIL="aiuto@jack.prova")
chk("con nome, indirizzo, partita IVA ed email: accesi", pagamenti.attivi() and not pagamenti.manca_venditore())
os.environ["STRIPE_SECRET_KEY"] = "sk_test_finta"

users.registra("ivo", "ivo@prova.it", "segreta123", confermata=True)
preferenze.aggiorna_interni("ivo", lambda d: d.__setitem__("_prova", dict(finita)))
ci = entra("ivo")
chk("niente contratti: niente recesso", ci.get("/api/whoami").json()["pagamenti"]["recesso"] == [])
ci.post("/api/pagamenti/piano", json={"piano": "plus", "consenso": True})
cs_ivo = S.paga([o for o in S.ogg if o.startswith("cs_")][-1])
ci.post("/api/pagamenti/conferma", json={"sessione": cs_ivo["id"]})
sub_ivo = cs_ivo["subscription"]
rec = ci.get("/api/whoami").json()["pagamenti"]["recesso"]
chk("abbonamento nuovo: «Recedi dal contratto qui» per 14 giorni", len(rec) == 1 and rec[0]["id"] == "abbonamento"
    and "Plus" in rec[0]["testo"], rec)
r = ci.post("/api/pagamenti/recesso", json={"contratto": "abbonamento", "nome": "", "email": "ivo@prova.it"})
chk("recesso senza nome: chiesto", r.status_code == 400 and "nome" in r.json()["error"], r.text)
r = ci.post("/api/pagamenti/recesso", json={"contratto": "abbonamento", "nome": "Ivo Bianchi", "email": "non-email"})
chk("recesso senza email valida: chiesta", r.status_code == 400 and "email" in r.json()["error"], r.text)
# Sono passati 3 giorni su 30: tiene 3/30 di 20 € (2 €), rimborsa 18 €
voce = S.ogg[sub_ivo]["items"]["data"][0]
voce["current_period_start"] -= 3 * 86400
voce["current_period_end"] -= 3 * 86400
r = ci.post("/api/pagamenti/recesso", json={"contratto": "abbonamento", "nome": "Ivo Bianchi", "email": "ivo@prova.it"})
rimborsi = [o for o in S.ogg.values() if o["id"].startswith("re_") and o["metadata"].get("username") == "ivo"]
chk("recesso: abbonamento chiuso subito", S.ogg[sub_ivo]["status"] == "canceled" and piani.piano_di("ivo") == "gratis", r.text)
chk("recesso: rimborsata la parte non usata (18 € su 20)", len(rimborsi) == 1 and rimborsi[0]["amount"] == 1800
    and rimborsi[0]["metadata"]["motivo"] == "recesso", rimborsi)
chk("recesso: il testo lo dice", r.status_code == 200 and "18 €" in r.json()["testo"] and "2 €" in r.json()["testo"], r.text)
registro = preferenze.interni("ivo").get("_recessi") or []
chk("recesso: dichiarazione salvata con data e ora", len(registro) == 1 and "Ivo Bianchi" in registro[0]["dichiarazione"]
    and registro[0]["quando"], registro)
r = ci.post("/api/pagamenti/recesso", json={"contratto": "abbonamento", "nome": "Ivo Bianchi", "email": "ivo@prova.it"})
chk("recesso due volte: no", r.status_code == 400 and len([o for o in S.ogg.values() if o["id"].startswith("re_")
                                                          and o["metadata"].get("username") == "ivo"]) == 1, r.text)
# In prova non si e' pagato niente: si chiude e basta
users.registra("lia", "lia@prova.it", "segreta123", confermata=True)
cl = entra("lia")
cl.post("/api/pagamenti/piano", json={"piano": "plus", "consenso": True})
cs_lia = S.paga([o for o in S.ogg if o.startswith("cs_")][-1])
cl.post("/api/pagamenti/conferma", json={"sessione": cs_lia["id"]})
n_rimborsi = len([o for o in S.ogg if o.startswith("re_")])
r = cl.post("/api/pagamenti/recesso", json={"contratto": "abbonamento", "nome": "Lia Verdi", "email": "lia@prova.it"})
chk("recesso durante la prova: chiuso, niente da rimborsare", r.status_code == 200 and "non avevi pagato niente" in r.json()["testo"]
    and len([o for o in S.ogg if o.startswith("re_")]) == n_rimborsi and S.ogg[cs_lia["subscription"]]["status"] == "canceled", r.text)
# Crediti: 10 € = 4500 crediti, usati 900 -> si rendono 3600 crediti e 8 €
ci2 = cf  # fede, su Pro
pagamenti_prima = len([o for o in S.ogg if o.startswith("re_")])
metti("fede", extra=0)
ci2.post("/api/pagamenti/crediti", json={"euro": 10, "consenso": True})
cs_cr = S.paga([o for o in S.ogg if o.startswith("cs_")][-1])
ci2.post("/api/pagamenti/conferma", json={"sessione": cs_cr["id"]})
rec = ci2.get("/api/whoami").json()["pagamenti"]["recesso"]
acquisto = next((x for x in rec if x["id"] == cs_cr["id"]), None)
chk("acquisto di crediti: recedibile per 14 giorni", acquisto is not None and "Credito da 10 €" in acquisto["testo"], rec)
metti("fede", extra=3600)
r = ci2.post("/api/pagamenti/recesso", json={"contratto": cs_cr["id"], "nome": "Fede Neri", "email": "fede@prova.it"})
rimb = [o for o in S.ogg.values() if o["id"].startswith("re_")][pagamenti_prima:]
chk("recesso crediti: rimborsati solo quelli non usati (8 €)", r.status_code == 200 and len(rimb) == 1 and rimb[0]["amount"] == 800, (r.text, rimb))
chk("recesso crediti: i crediti resi si tolgono", crediti._stato(preferenze.interni("fede"), "gratis")["extra"] == 0)
ADESSO_VERO = time.time
pagamenti.time.time = lambda: ADESSO_VERO() + 15 * 86400
chk("dopo 14 giorni il recesso non c'e' piu'", pagamenti.contratti_recedibili(preferenze.interni("anna")) == [])
pagamenti.time.time = ADESSO_VERO

# Versione «basil»: l'addebito rimborsato non dice piu' la sua fattura. L'abbonamento si chiude lo stesso.
fattura2 = S.ogg[sub2]["latest_invoice"]
pi2 = next(o["payment"]["payment_intent"] for o in S.ogg.values() if o["id"].startswith("inpay_") and o["invoice"] == fattura2)
importo2 = S.ogg[pi2]["amount"]
avviso_stripe(cc, "charge.refunded", {"id": "ch_basil", "object": "charge", "amount": importo2, "amount_refunded": importo2,
                                      "payment_intent": pi2, "customer": S.ogg[sub2]["customer"], "metadata": {"username": "carla"}})
chk("rimborso intero di un abbonamento (senza fattura sull'addebito): abbonamento chiuso", S.ogg[sub2]["status"] == "canceled")

# Piano annuale (12 mesi al prezzo di 11) e codici sconto nella pagina di Stripe.
users.registra("yuri", "yuri@prova.it", "segreta123", confermata=True)
preferenze.aggiorna_interni("yuri", lambda d: d.__setitem__("_prova", {"piano": "plus", "fino": "2020-01-01T00:00:00+00:00"}))
cy = entra("yuri")
r = cy.post("/api/pagamenti/piano", json={"piano": "pro", "consenso": True, "annuale": True})
inviati = S.ultima("POST", "/checkout/sessions")
prezzo_anno = S.ogg[inviati["line_items[0][price]"]]
chk("annuale: prezzo di Pro all'anno (1100 €) creato da solo, codici sconto ammessi",
    r.status_code == 200 and prezzo_anno["unit_amount"] == 110000 and prezzo_anno["recurring"] == {"interval": "year"}
    and prezzo_anno["lookup_key"] == "jack_pro_anno_110000" and inviati.get("allow_promotion_codes") == "true", (r.text, inviati))
cs_yuri = S.paga([o for o in S.ogg if o.startswith("cs_")][-1])
cy.post("/api/pagamenti/conferma", json={"sessione": cs_yuri["id"]})
ab_yuri = cy.get("/api/whoami").json()["pagamenti"]["abbonamento"]
chk("annuale: Pro attivo, si vede che e' all'anno", piani.piano_di("yuri") == "pro" and ab_yuri["annuale"] is True
    and ab_yuri["prezzo"] == 110000, ab_yuri)
chk("i prezzi all'anno arrivano all'app", cy.get("/api/whoami").json()["pagamenti"]["prezzi_anno"]["plus"] == 22000)

# Dal mese all'anno e ritorno (27/12/2026).
def periodo(c, annuale):
    return c.post("/api/pagamenti/periodo", json={"annuale": annuale})

def ab_di(c):
    return c.get("/api/whoami").json()["pagamenti"]["abbonamento"]

def sub_di(nome):
    return S.ogg[preferenze.interni(nome)["_abbonamento"]["id"]]

def abbona(nome, piano, annuale=False, prova=False):
    users.registra(nome, f"{nome}@prova.it", "segreta123", confermata=True)
    if not prova:
        preferenze.aggiorna_interni(nome, lambda d: d.__setitem__("_prova", dict(finita)))
    c = entra(nome)
    c.post("/api/pagamenti/piano", json={"piano": piano, "consenso": True, "annuale": annuale})
    c.post("/api/pagamenti/conferma", json={"sessione": S.paga([o for o in S.ogg if o.startswith("cs_")][-1])["id"]})
    return c

fine_anno = ab_di(cy)["rinnovo"]
chk("anno: «Passa all'anno» quando e' gia' all'anno, no", periodo(cy, True).status_code == 400)
r = periodo(cy, False)
chk("anno -> mese: niente addebito, l'anno resta e il mese e' programmato", r.status_code == 200 and "100 €" in r.json()["testo"] and fine_anno in r.json()["testo"]
    and ab_di(cy)["poi_mese"] and ab_di(cy)["annuale"] and ab_di(cy)["rinnovo"] == fine_anno
    and S.ogg[sub_di("yuri")["schedule"]]["poi"]["unit_amount"] == 10000, r.text)
chk("anno -> mese due volte: detto che e' gia' cosi'", periodo(cy, False).status_code == 400)
r = periodo(cy, True)
chk("ci ripensa: resta all'anno, senza pagare", r.status_code == 200 and not ab_di(cy)["poi_mese"] and not sub_di("yuri")["schedule"], r.text)
S.programma_rotto = True
r = periodo(cy, False)
chk("programma non riuscito: detto, e non resta a meta'", r.status_code == 400 and not sub_di("yuri")["schedule"] and not ab_di(cy)["poi_mese"], r.text)
periodo(cy, False)
r = cy.post("/api/pagamenti/piano", json={"piano": "max", "consenso": True})
chk("sale di piano: tornera' al mese lo stesso, col piano nuovo", r.status_code == 200 and "200 €" in r.json()["testo"] and "al mese" in r.json()["testo"]
    and S.ogg[sub_di("yuri")["schedule"]]["poi"]["unit_amount"] == 20000 and ab_di(cy)["poi_mese"] and ab_di(cy)["piano"] == "max", r.text)
r = cy.post("/api/pagamenti/disdici", json={})
chk("disdice: il programma sparisce", r.status_code == 200 and not sub_di("yuri")["schedule"] and ab_di(cy)["disdetto"] and not ab_di(cy)["poi_mese"], r.text)
chk("disdetto: prima si riattiva", periodo(cy, False).status_code == 400)

cz = abbona("zeno", "plus")
S.conferma_banca = True
r = periodo(cz, True)
chk("mese -> anno: se la banca chiede conferma si va sulla sua pagina e resta al mese", r.json().get("url", "").startswith("https://invoice.stripe.com") and not ab_di(cz)["annuale"], r.text)
r = periodo(cz, True)
dati = S.ultima("POST", f"/subscriptions/{sub_di('zeno')['id']}")
chk("mese -> anno: subito, col conguaglio, e l'anno parte da oggi", r.status_code == 200 and ab_di(cz)["annuale"] and ab_di(cz)["prezzo"] == 22000
    and dati["proration_behavior"] == "always_invoice" and dati["billing_cycle_anchor"] == "now" and "200 €" in r.json()["testo"]
    and sub_di("zeno")["items"]["data"][0]["current_period_end"] > time.time() + 360 * 86400, r.text)
sub_di("zeno")["status"] = "past_due"
chk("rinnovo non pagato: prima la carta", "carta" in periodo(cz, False).json().get("detail", periodo(cz, False).text))

cw = abbona("wanda", "plus", prova=True)
fine_prova = sub_di("wanda")["trial_end"]
r = periodo(cw, True)
dati = S.ultima("POST", f"/subscriptions/{sub_di('wanda')['id']}")
chk("in prova: cambia senza addebito e la prova resta fino al suo giorno", r.status_code == 200 and sub_di("wanda")["status"] == "trialing" and ab_di(cw)["annuale"]
    and dati["proration_behavior"] == "none" and abs(int(dati["trial_end"]) - fine_prova) < 2 and "gratis" in r.json()["testo"], r.text)
r = periodo(cw, False)
chk("in prova si torna al mese subito, senza programma", r.status_code == 200 and not ab_di(cw)["annuale"] and not sub_di("wanda").get("schedule"), r.text)

cu = abbona("ugo", "max")
cu.post("/api/pagamenti/piano", json={"piano": "plus", "consenso": True})
chk("sta gia' scendendo di piano: si cambia dopo", periodo(cu, True).status_code == 400 and not ab_di(cu)["annuale"])
users.registra("nino", "nino@prova.it", "segreta123", confermata=True)
r = periodo(entra("nino"), True)
chk("senza abbonamento: no", r.status_code == 400 and "abbonamento attivo" in r.text, r.text)

print("\nTUTTO OK" if ok else "\nCI SONO ERRORI")
sys.exit(0 if ok else 1)
