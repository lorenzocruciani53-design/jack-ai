"""Nove rifiniture dei pagamenti (30/12/2026), con uno Stripe e un servizio di email finti: niente rete, niente browser, niente soldi.
1 chi aveva disdetto (o scelto un piano piu' basso) non paga di piu' se il cambio verso l'alto non va in porto; 2 il recesso guarda ogni
fattura per i suoi giorni; 3 un indirizzo rifiutato non ferma la lista d'attesa; 4 con le chiavi di prova niente prezzi a chi non puo'
pagare; 5 rinnovo non pagato da piu' di 7 giorni: si vede come uscirne; 6 chi si e' abbonato nella prova non ha ancora pagato; 7 passare
all'anno e' un acquisto, con i suoi 14 giorni; 8 un cliente che su Stripe non c'e' piu' si rifa'; 9 il Team senza Jack Code."""
import os, pathlib, re, sys
RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
# Vuoti, non tolti: tolti, il file .env li rimetterebbe. I numeri invece si tolgono: vuoti non si leggono.
os.environ["JACK_APERTO"] = "1"
os.environ["PYTHON_DOTENV_DISABLED"] = "1"
import dotenv
dotenv.load_dotenv = lambda *a, **k: False
_nomi = set(re.findall(r"^#?\s*([A-Z][A-Z0-9_]+)=", (RADICE / ".env.example").read_text(encoding="utf-8"), re.M))
_nomi |= set(re.findall(r"key:\s*([A-Z0-9_]+)", (RADICE / "render.yaml").read_text(encoding="utf-8")))
_numeri = set(re.findall(r'(?:int|float)\(os\.environ\.get\("([A-Z0-9_]+)"', (RADICE / "app/config.py").read_text(encoding="utf-8")))
for _n in _nomi:
    os.environ.pop(_n, None) if _n in _numeri else os.environ.__setitem__(_n, "")
os.environ["SECRET_KEY"] = "t"

# Lo Stripe in miniatura e gli aiuti sono quelli di test_abbonamenti.py: solo la prima parte, senza le sue prove.
_testa = (RADICE / "tests/test_abbonamenti.py").read_text(encoding="utf-8").split("# ================================================================ regole pure")[0]
exec(compile(_testa, str(RADICE / "tests/test_abbonamenti.py"), "exec"))
from app import abbonati, avvisami, config, credito, email_limiti, email_sender, posti, team  # noqa: E402
import in_prova; in_prova.account_registrati()  # chi si registra qui ha ancora la prova di Plus in corso  # noqa: E402,E702
assert not config.SUPABASE_URL and not config.OPENROUTER_API_KEY, "mai i servizi veri"

GIORNO = 86400
_base = S.gestisci


def fattura(sub, centesimi, creata=None, pagata=True):
    """Una fattura dell'abbonamento; se pagata, col suo pagamento (come nella versione «basil»)."""
    creata = int(creata or time.time())
    f = S.nuovo("in", object="invoice", subscription=sub["id"], status="paid" if pagata else "open", amount_paid=centesimi if pagata else 0,
                da_pagare=centesimi, created=creata, hosted_invoice_url="" if pagata else "https://invoice.stripe.com/i/conferma")
    if pagata:
        salda(f)
    return f


def salda(f):
    pi = S.nuovo("pi", object="payment_intent", status="succeeded", amount=f["da_pagare"], currency="eur")
    f.update(status="paid", amount_paid=f["da_pagare"], pi=pi["id"], status_transitions={"paid_at": max(f["created"], int(time.time())) if f["hosted_invoice_url"] else f["created"]})
    S.nuovo("inpay", object="invoice_payment", invoice=f["id"], status="paid", amount_paid=f["da_pagare"],
            payment={"type": "payment_intent", "payment_intent": pi["id"]})


def gestisci(m, p, d):
    """In piu' rispetto a quello di base: le differenze si fatturano, e un cambio in attesa resta in attesa finche' la banca non risponde."""
    parti = p.strip("/").split("/")
    if p == "/checkout/sessions" and m == "POST" and (S.ogg.get(d.get("customer")) or {"deleted": True}).get("deleted"):
        return 400, {"error": {"code": "resource_missing", "param": "customer", "message": "No such customer"}}
    if p == "/billing_portal/sessions" and d.get("customer") not in S.ogg:
        return 400, {"error": {"code": "resource_missing", "param": "customer", "message": "No such customer"}}
    if parti[0] == "customers" and len(parti) == 2 and parti[1] not in S.ogg:
        return 404, {"error": {"code": "resource_missing", "message": "No such customer"}}
    if parti[0] == "invoices" and len(parti) == 2 and m == "GET":
        return 200, S.ogg[parti[1]]
    if parti[0] == "subscriptions" and len(parti) == 2 and m == "POST" and parti[1] in S.ogg:
        s = S.ogg[parti[1]]
        if "items[0][price]" in d:
            v = s["items"]["data"][0]
            prima, inizio, fine = v["price"], v["current_period_start"], v["current_period_end"]
            if s.pop("pending_update", None):   # un cambio nuovo butta via quello in attesa
                S.ogg[s["latest_invoice"]]["status"] = "void"
            if S.rifiuta and d["proration_behavior"] == "always_invoice":
                S.rifiuta = False
                return 402, {"error": {"code": "card_declined", "message": "no"}}
            in_attesa = S.conferma_banca and d["proration_behavior"] == "always_invoice"
            stato, corpo = _base(m, p, d)
            if d["proration_behavior"] != "always_invoice":
                return stato, corpo
            nuovo = S.ogg[d["items[0][price]"]]
            resta = (fine - time.time()) / (fine - inizio)
            intero = d.get("trial_end") == "now" or prima["recurring"] != nuovo["recurring"]
            quanto = round(nuovo["unit_amount"] - (0 if s["status"] == "trialing" or d.get("trial_end") else prima["unit_amount"] * resta)) if intero \
                else round((nuovo["unit_amount"] - prima["unit_amount"]) * resta)
            f = fattura(s, quanto, pagata=not in_attesa)
            s["latest_invoice"] = f["id"]
            if in_attesa:
                s["pending_update"] = {"expires_at": int(time.time()) + 23 * 3600, "prezzo": nuovo["id"], "anno": "billing_cycle_anchor" in d}
            return 200, {**s, "latest_invoice": f}
    return _base(m, p, d)


S.rifiuta = False
S.gestisci = gestisci


def banca(sub, si):
    """Quello che succede dopo, sulla pagina di Stripe: la persona conferma e paga, oppure passano le 23 ore."""
    attesa, f = sub.pop("pending_update"), S.ogg[sub["latest_invoice"]]
    if not si:
        f["status"] = "void"
        return
    salda(f)
    v = sub["items"]["data"][0]
    v["price"] = S.ogg[attesa["prezzo"]]
    if attesa["anno"]:
        v.update(current_period_start=int(time.time()), current_period_end=int(time.time()) + 365 * GIORNO)


def abbona(nome, piano, prova=False, annuale=False):
    users.registra(nome, f"{nome}@prova.it", "segreta123", confermata=True)
    if not prova:
        preferenze.aggiorna_interni(nome, lambda d: d.__setitem__("_prova", dict(finita)))
    c = entra(nome)
    c.post("/api/pagamenti/piano", json={"piano": piano, "consenso": True, "annuale": annuale})
    s = S.paga([o for o in S.ogg if o.startswith("cs_")][-1])
    c.post("/api/pagamenti/conferma", json={"sessione": s["id"]})
    return c, S.ogg[s["subscription"]]


def indietro(sub, giorni):
    """L'abbonamento e le sue fatture sono di tanti giorni fa."""
    sub["created"] -= giorni * GIORNO
    v = sub["items"]["data"][0]
    v["current_period_start"] -= giorni * GIORNO
    v["current_period_end"] -= giorni * GIORNO
    for f in S.ogg.values():
        if f["id"].startswith("in_") and f.get("subscription") == sub["id"]:
            f["created"] -= giorni * GIORNO
            f["status_transitions"] = {"paid_at": f["created"]}


pag = lambda c: c.get("/api/whoami").json()["pagamenti"]
ab = lambda c: pag(c)["abbonamento"]
passa = lambda c, piano: c.post("/api/pagamenti/piano", json={"piano": piano})
notizia = lambda c, sub, tipo="customer.subscription.updated": avviso_stripe(c, tipo, {k: v for k, v in sub.items() if k != "items"})
prezzo = lambda sub: sub["items"]["data"][0]["price"]["metadata"]["piano"]
ultima_fattura = lambda sub: S.ogg[sub["latest_invoice"]]
recede = lambda c, nome: c.post("/api/pagamenti/recesso", json={"contratto": "abbonamento", "nome": "Rosa Prova", "email": f"{nome}@prova.it"})
rimborsi = lambda sub: sorted(o["amount"] for o in S.ogg.values() if o["id"].startswith("re_") and o["payment_intent"] in
                              {f.get("pi") for f in S.ogg.values() if f["id"].startswith("in_") and f.get("subscription") == sub["id"]}
                              | {p["payment"]["payment_intent"] for p in S.ogg.values() if p["id"].startswith("inpay_")
                                 and S.ogg[p["invoice"]].get("subscription") == sub["id"]})
vicino = lambda a, b, tolleranza=3: abs(a - b) <= tolleranza

print("\n--- 1. Il cambio verso l'alto che non va in porto")
c, sub = abbona("uno", "plus")
c.post("/api/pagamenti/disdici", json={})
S.conferma_banca = True
r = passa(c, "pro")
chk("disdetto, sale, la banca chiede conferma: si va su Stripe", "invoice.stripe.com" in str(r.json().get("url")), r.text)
chk("ma la disdetta resta, su Stripe e in Jack", sub["cancel_at_period_end"] is True and ab(c)["disdetto"], ab(c))
notizia(c, sub)
chk("anche dopo un avviso di Stripe mentre aspetta", sub["cancel_at_period_end"] is True and ab(c)["disdetto"])
banca(sub, si=False)
notizia(c, sub, "customer.subscription.pending_update_expired")
chk("non conferma: resta disdetto e resta Plus", sub["cancel_at_period_end"] is True and prezzo(sub) == "plus" and ab(c)["disdetto"], ab(c))
S.conferma_banca = True
passa(c, "pro")
banca(sub, si=True)
r = notizia(c, sub)
chk("conferma piu' tardi: sale e l'abbonamento riparte", r.status_code == 200 and ab(c)["piano"] == "pro" and not ab(c)["disdetto"]
    and sub["cancel_at_period_end"] is False, ab(c))
c.post("/api/pagamenti/disdici", json={})
notizia(c, sub)
chk("disdire di nuovo, dopo, vale: nessun segno vecchio lo riattiva", sub["cancel_at_period_end"] is True and ab(c)["disdetto"], ab(c))

c, sub = abbona("uno_b", "plus")
c.post("/api/pagamenti/disdici", json={})
S.rifiuta = True
r = passa(c, "pro")
chk("disdetto, sale, carta rifiutata: resta disdetto", r.status_code == 400 and sub["cancel_at_period_end"] is True and ab(c)["disdetto"], r.text)
r = passa(c, "pro")
chk("disdetto, sale e paga: riparte", r.status_code == 200 and r.json().get("fatto") and sub["cancel_at_period_end"] is False
    and ab(c)["piano"] == "pro" and not ab(c)["disdetto"], (r.text, ab(c)))

c, sub = abbona("uno_t", "plus", prova=True)
c.post("/api/pagamenti/disdici", json={})
S.rifiuta = True
passa(c, "pro")
chk("disdetto durante la prova, il cambio non va: resta disdetto e non paga", sub["cancel_at_period_end"] is True and sub["status"] == "trialing")

c, sub = abbona("uno_c", "pro")
passa(c, "plus")
prima = ab(c)
chk("(da Pro scende a Plus a fine mese)", prima["piano"] == "plus" and prima["cambio_il"] and prezzo(sub) == "plus", prima)
S.conferma_banca = True
passa(c, "max")
chk("la differenza si calcola da Pro, che ha gia' pagato", vicino(ultima_fattura(sub)["da_pagare"], 10000, 5), ultima_fattura(sub))
notizia(c, sub)
ora_ = ab(c)
chk("mentre aspetta la pagina dice ancora «dal ... passi a Plus»", (ora_["piano"], ora_["cambio_il"], ora_["prezzo"], ora_["piano_ora"])
    == ("plus", prima["cambio_il"], 2000, "pro"), ora_)
banca(sub, si=False)
r = notizia(c, sub)
chk("non conferma: al rinnovo paga Plus, come aveva scelto", prezzo(sub) == "plus" and ab(c)["cambio_il"] == prima["cambio_il"]
    and piani.piano_di("uno_c") == "pro", (prezzo(sub), ab(c)))
S.conferma_banca = True
passa(c, "max")
banca(sub, si=True)
notizia(c, sub)
chk("conferma: Max, e nessun passaggio a Plus", prezzo(sub) == "max" and ab(c)["piano"] == "max" and not ab(c)["cambio_il"], ab(c))

c, sub = abbona("uno_d", "pro")
passa(c, "plus")
S.rifiuta = True
r = passa(c, "max")
chk("carta rifiutata: il passaggio a Plus resta", r.status_code == 400 and prezzo(sub) == "plus" and ab(c)["cambio_il"] and ab(c)["prezzo"] == 2000, ab(c))
S.conferma_banca = True
passa(c, "max")
r = c.post("/api/pagamenti/disdici", json={})
chk("disdice mentre il cambio aspetta: il cambio salta, il piano basso torna", r.status_code == 200 and prezzo(sub) == "plus"
    and not sub.get("pending_update") and sub["cancel_at_period_end"] is True and piani.piano_di("uno_d") == "pro", (r.text, prezzo(sub)))

c, sub = abbona("uno_e", "pro")
passa(c, "plus")
S.conferma_banca = True
passa(c, "max")
banca(sub, si=False)   # l'avviso di Stripe non arriva mai
preferenze.aggiorna_interni("uno_e", lambda d: d["_abbonamento"].__setitem__("controllato", 0))
c.post("/api/pagamenti/sincronizza", json={})
chk("avviso perso: quando Jack richiede a Stripe rimette il piano basso", prezzo(sub) == "plus" and ab(c)["cambio_il"], ab(c))

# La rete cade proprio mentre si paga: non si sa se Stripe ha incassato. Si guarda dopo, e nel frattempo non cambia niente.
for incassato in (True, False):
    nome = "uno_r" + "ab"[incassato]
    c, sub = abbona(nome, "plus")
    indietro(sub, 1)
    c.post("/api/pagamenti/disdici", json={})
    vera = pagamenti._stripe
    async def cade(metodo, percorso, dati=None, **k):
        if isinstance(dati, dict) and dati.get("proration_behavior") == "always_invoice":
            if incassato:
                await vera(metodo, percorso, dati, **k)
            raise pagamenti.ErroreStripe("Stripe non risponde: riprova tra poco.", 0, "rete")
        return await vera(metodo, percorso, dati, **k)
    pagamenti._stripe = cade
    r = passa(c, "pro")
    pagamenti._stripe = vera
    chk("rete caduta: resta disdetto finche' non si sa", r.status_code == 400 and sub["cancel_at_period_end"] is True, r.text)
    preferenze.aggiorna_interni(nome, lambda d: d["_abbonamento"]["sale"].__setitem__("quando", int(time.time()) - 700))
    if incassato:
        ultima_fattura(sub)["created"] = int(time.time())
    notizia(c, sub)
    chk("aveva incassato: Pro, e riparte" if incassato else "non aveva incassato: Plus, e resta disdetto",
        (ab(c)["piano"], ab(c)["disdetto"]) == (("pro", False) if incassato else ("plus", True)) and "sale" not in preferenze.interni(nome)["_abbonamento"], ab(c))

print("\n--- 2. Il recesso guarda ogni fattura")
c, sub = abbona("due", "plus")
indietro(sub, 10)
notizia(c, sub)
passa(c, "max")
differenza = ultima_fattura(sub)["amount_paid"]
r = recede(c, "due")
chk("Plus da 10 giorni, Max da oggi: di Max torna tutto, di Plus due terzi", r.status_code == 200 and len(rimborsi(sub)) == 2
    and vicino(rimborsi(sub)[0], 1333) and vicino(rimborsi(sub)[1], differenza), (r.text, rimborsi(sub), differenza))
c, sub = abbona("due_b", "plus")
indietro(sub, 10)
notizia(c, sub)
passa(c, "max")
differenza = ultima_fattura(sub)["amount_paid"]
resi = asyncio.run(pagamenti._chiudi_doppio("due_b", sub["id"]))
chk("lo stesso quando si chiude un abbonamento doppio", vicino(resi, 1333 + differenza, 5) and len(rimborsi(sub)) == 2, (resi, rimborsi(sub)))
c, sub = abbona("due_c", "plus")
fattura(sub, 2000, time.time() - 40 * GIORNO)
indietro(sub, 15)
resi = asyncio.run(pagamenti._chiudi_doppio("due_c", sub["id"]))
chk("i mesi gia' passati non tornano indietro", vicino(resi, 1000), resi)

print("\n--- 3. Un indirizzo rifiutato non ferma la lista")
mandate, rotto = [], [""]
async def invia_finta(a, *x, **k):
    if rotto[0] == "tutto" or "rifiutata" in a:
        raise email_limiti.EmailError("Invio email fallito (400): email is not valid in to", 400)
    if rotto[0] == "giu":
        raise email_limiti.EmailError("Invio email fallito (500)", 500)
    if "troppe" in a:
        raise email_limiti.TroppeEmail(3600)
    mandate.append(a)
_vere = email_sender.invia_avviso, email_sender.servizio_configurato, config.SERVER_PUBBLICO
email_sender.invia_avviso, email_sender.servizio_configurato, config.SERVER_PUBBLICO = invia_finta, lambda: "brevo", True
def giro():
    posti._ultimo.update(ts=time.time(), liberi=40)
    return asyncio.run(posti.chiama())
in_lista = lambda: [v["email"] for v in preferenze.interni(posti._RIGA).get("_lista") or []]
for e in ("rifiutata@prova.it", "troppe@prova.it", "prima@prova.it", "seconda@prova.it"):
    posti.metti_in_lista(e)
n = giro()
chk("chi viene dopo riceve l'invito", n == 2 and mandate == ["prima@prova.it", "seconda@prova.it"], (n, mandate))
chk("l'indirizzo che non esiste esce dalla lista, chi ha ricevuto troppe email resta", "rifiutata@prova.it" not in in_lista() and "troppe@prova.it" in in_lista(), in_lista())
for e in ("a@prova.it", "b@prova.it", "d@prova.it", "e@prova.it"):
    posti.metti_in_lista(e)
rotto[0] = "giu"
chk("servizio fermo: ci si ferma e non si perde nessuno", giro() == 0 and len(in_lista()) == 7, in_lista())
rotto[0] = "tutto"
chk("rifiuta tutti: non sono gli indirizzi, non si perde nessuno", giro() == 0 and len(in_lista()) == 7, in_lista())
rotto[0] = ""
_vendita = pagamenti.vendita_aperta
pagamenti.vendita_aperta = lambda: True
mandate.clear()
for nome, email in (("tre_a", "rifiutata.a@prova.it"), ("tre_b", "troppe.b@prova.it"), ("tre_c", "tre_c@prova.it")):
    users.registra(nome, email, "segreta123", confermata=True)
    avvisami.chiedi(nome)
n = asyncio.run(avvisami.manda())
chk("«Plus è aperto»: arriva a chi puo' riceverla", n == 1 and mandate == ["tre_c@prova.it"], (n, mandate))
chk("segno tolto a chi ha un indirizzo sbagliato, tenuto a chi riprova dopo", preferenze.utenti_con(avvisami.SEGNO) == ["tre_b"], preferenze.utenti_con(avvisami.SEGNO))
avvisami.chiedi("tre_b", False)
for nome in ("tre_d", "tre_e", "tre_f"):
    users.registra(nome, f"{nome}@prova.it", "segreta123", confermata=True)
    avvisami.chiedi(nome)
rotto[0] = "tutto"
asyncio.run(avvisami.manda())
chk("rifiuta tutti: nessuno perde il suo avviso", avvisami.quanti() == 3, avvisami.quanti())
for nome in ("tre_d", "tre_e", "tre_f"):
    avvisami.chiedi(nome, False)
pagamenti.vendita_aperta = _vendita
email_sender.invia_avviso, email_sender.servizio_configurato, config.SERVER_PUBBLICO = _vere

print("\n--- 4. Chiavi di prova su Jack online")
config.ANTHROPIC_API_KEY = "finta"
os.environ["STRIPE_PROVA_PER"] = "quattro_b"
for nome in ("quattro", "quattro_b"):
    users.registra(nome, f"{nome}@prova.it", "segreta123", confermata=True)
    preferenze.aggiorna_interni(nome, lambda d: d.__setitem__("_prova", dict(finita)))
c, cb = entra("quattro"), entra("quattro_b")
chk("chi non puo' pagare non vede prezzi: il sito e' gratis", credito.si_vende() is False and credito.offerta("quattro", "sito")["come"] == "gratis",
    credito.offerta("quattro", "sito"))
chk("la pagina sa che non puo' abbonarsi (e non mostra «Abbonati»)", pag(c).get("si_compra") is False and credito.stato("quattro")["ricariche"] is False, pag(c))
chk("chi e' tra i nomi di prova invece si'", pag(cb).get("si_compra") is True and credito.stato("quattro_b")["ricariche"] is True, pag(cb))
os.environ["STRIPE_PROVA_PER"] = "*"
chk("sul banco di prova si vende come prima", credito.si_vende() is True and pag(c).get("si_compra") is True)
config.ANTHROPIC_API_KEY = ""

print("\n--- 5. Rinnovo non pagato da piu' di 7 giorni")
c, sub = abbona("cinque", "plus")
sub["status"] = "past_due"
notizia(c, sub)
chk("nei 7 giorni: abbonamento insoluto, come prima", ab(c)["insoluto"] and not pag(c).get("sospeso"), pag(c))
preferenze.aggiorna_interni("cinque", lambda d: d["_abbonamento"].__setitem__("insoluto_dal", (datetime.now(timezone.utc) - timedelta(days=8)).isoformat()))
p = pag(c)
chk("dopo: la pagina sa che c'e' un abbonamento sospeso", p["abbonamento"] is None and p.get("sospeso") == {"piano": "plus", "prezzo": 2000, "annuale": False}, p)
r = c.post("/api/pagamenti/disdici", json={})
chk("«Disdici» lo chiude subito: Stripe non riprova piu' la carta", r.status_code == 200 and sub["status"] == "canceled", (r.text, sub["status"]))
chk("e non promette giorni di Plus che non ci sono", "resti su" not in r.text and "Resti su Gratis" in r.text, r.text)
chk("poi si puo' abbonare di nuovo", not pag(c).get("sospeso") and "url" in c.post("/api/pagamenti/piano", json={"piano": "plus", "consenso": True}).json())
js = (RADICE / "static/impostazioni.js").read_text(encoding="utf-8")
sezione = js[js.index("function sezioneAbbonamento("):js.index("// ================================================================ Assistenza")]
chk("nella pagina: «Carta e fatture» e «Disdici», e nessun «Abbonati»", "pag.sospeso" in sezione and "chiediChiusura" in sezione
    and re.search(r"if \(pag\.sospeso\) return p\.id === \"gratis\"", sezione), "")
chk("e gli abbonamenti si propongono solo a chi puo' comprarli", "si_compra" in sezione and "if (!compra)" in sezione)

print("\n--- 6. Abbonato durante la prova: non ha ancora pagato")
c, sub = abbona("sei", "plus", prova=True)
adesso = datetime.now(timezone.utc)
chk("in prova non conta tra chi paga", sub["status"] == "trialing" and crediti._chi("sei")["non_pagante"] is True, crediti._chi("sei"))
chk("e non alza il tetto di spesa", abbonati._del_mese(preferenze.interni("sei")["_abbonamento"], adesso) is None)
sub["status"] = "active"
notizia(c, sub)
chk("dal primo addebito si'", crediti._chi("sei")["non_pagante"] is False and abbonati._del_mese(preferenze.interni("sei")["_abbonamento"], adesso) == "plus")

print("\n--- 7. Passare all'anno e' un acquisto")
c, sub = abbona("sette", "plus")
sub["created"] -= 60 * GIORNO
vecchia = fattura(sub, 2000, time.time() - 60 * GIORNO)
indietro(sub, 10)
notizia(c, sub)
chk("(dopo due mesi: niente da cui recedere)", pag(c)["recesso"] == [], pag(c)["recesso"])
S.conferma_banca = True
r = c.post("/api/pagamenti/periodo", json={"annuale": True})
chk("l'anno non ancora confermato non apre il recesso", "url" in r.json() and pag(c)["recesso"] == [], r.text)
sub["latest_invoice"] and ultima_fattura(sub).update(created=ultima_fattura(sub)["created"] - 6 * 3600)
banca(sub, si=True)
notizia(c, sub)
rec = pag(c)["recesso"]
chk("confermato dopo, sulla pagina di Stripe: 14 giorni da oggi", len(rec) == 1 and rec[0]["id"] == "abbonamento" and "annuale" in rec[0]["testo"], rec)
pagato = ultima_fattura(sub)["amount_paid"]
r = recede(c, "sette")
chk("torna quello che ha pagato per l'anno, non i mesi vecchi", r.status_code == 200 and len(rimborsi(sub)) == 1 and vicino(rimborsi(sub)[0], pagato, 20), (r.text, pagato, rimborsi(sub)))
c, sub = abbona("sette_b", "plus")
indietro(sub, 20)
notizia(c, sub)
r = c.post("/api/pagamenti/periodo", json={"annuale": True})
chk("pagato subito: lo stesso", r.status_code == 200 and len(pag(c)["recesso"]) == 1, (r.text, pag(c)["recesso"]))
preferenze.aggiorna_interni("sette_b", lambda d: d["_abbonamento"].__setitem__("anno_dal", int(time.time()) - 15 * GIORNO))
notizia(c, sub)
chk("dopo 14 giorni non piu'", pag(c)["recesso"] == [], pag(c)["recesso"])

print("\n--- 8. Un cliente che su Stripe non c'e' piu'")
users.registra("otto", "otto@prova.it", "segreta123", confermata=True)
preferenze.aggiorna_interni("otto", lambda d: d.update(_prova=dict(finita), _stripe={"cliente": "cus_di_prova", "carta": {"id": "pm_vecchia", "testo": "Visa"}}))
c = entra("otto")
r = c.post("/api/pagamenti/piano", json={"piano": "plus", "consenso": True})
st = preferenze.interni("otto")["_stripe"]
chk("si rifa' e il pagamento parte", "url" in r.json() and st["cliente"] in S.ogg and not st.get("carta"), (r.text, st))
clienti = S.conta("POST", "/customers")
r = c.post("/api/pagamenti/piano", json={"piano": "plus", "consenso": True})
chk("la volta dopo e' lo stesso", "url" in r.json() and S.conta("POST", "/customers") == clienti)
preferenze.aggiorna_interni("otto", lambda d: d["_stripe"].__setitem__("cliente", "cus_altro"))
r = c.post("/api/pagamenti/portale", json={})
chk("«Carta e fatture»: una frase vera", r.status_code == 400 and "Non hai ancora pagato" in r.text, r.text)

print("\n--- 9. Nel Team, senza Jack Code")
users.registra("nove", "nove@prova.it", "segreta123", confermata=True)
preferenze.aggiorna_interni("nove", lambda d: d.__setitem__("_prova", dict(finita)))
veri = team.di, team.attivo, team.ha_jack_code
T = {"id": "t1", "membri": {"nove": {}}, "abbonamento": {"stato": "active", "chi": "altro", "piano": "plus"}}
team.di, team.attivo, team.ha_jack_code = (lambda u: T if u == "nove" else None), bool, lambda u: False
try:
    frase = piani.messaggio_blocco("jack_code", "nove")
except TypeError as exc:
    frase = str(exc)
chk("chi e' nel Team sa a chi chiederlo", "Team" in frase and "chiedi" in frase, frase)
chk("gli altri leggono la frase di sempre", piani.messaggio_blocco("jack_code") == "Jack Code è compreso dal piano Plus in su.")
r = entra("nove").post("/api/pagamenti/piano", json={"piano": "plus", "consenso": True})
chk("«Plus» dal Team: niente vendita, e si dice a chi chiedere Jack Code", r.status_code == 400 and "Team" in r.text and "Jack Code" in r.text, r.text)
team.di, team.attivo, team.ha_jack_code = veri

print("\nTUTTO OK" if ok else "\nCI SONO ERRORI")
sys.exit(0 if ok else 1)
