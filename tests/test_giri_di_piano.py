"""Cambiare piano avanti e indietro non fa ripartire i limiti, e un pagamento rimborsato non lascia regali.
- I conti: un posto del Team tolto e ridato, un abbonamento chiuso col recesso e rifatto, cento cambi a caso: in una settimana
  (e in sei ore) non si usa mai piu' di quanto permette il piano piu' alto avuto. Chi invece paga un abbonamento nuovo riparte.
- L'invito: il premio torna indietro se l'amico si fa ridare i soldi, e i giorni gia' goduti si scalano dal prossimo.
Stripe finto: niente soldi veri."""
import os; os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", SITE_URL="", RENDER_EXTERNAL_URL="", SECRET_KEY="k",
                             OPENROUTER_API_KEY="", BREVO_API_KEY="", SMTP_HOST="", RESEND_API_KEY="", JACK_PERSONALE="", ANTHROPIC_API_KEY="",
                             AMMINISTRATORI="", PIANI_ASSEGNATI="", STRIPE_SECRET_KEY="sk_test_finta", STRIPE_PROVA_PER="*")
import asyncio, pathlib, random, sys, time
from datetime import datetime, timedelta, timezone
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import crediti, inviti, pagamenti, piani, preferenze, users

ok = True


def chk(nome, cond, extra=""):
    global ok
    ok = ok and bool(cond)
    print("OK  " if cond else "FAIL", nome, "" if cond else extra)


LUNEDI = datetime(2030, 3, 11, 9, 0, tzinfo=piani._fuso()).timestamp()
ORA = [LUNEDI]
crediti._ora = lambda: ORA[0]
C = crediti.CREDITI
domani = (datetime.now(timezone.utc) + timedelta(days=20)).isoformat()


def abbonato(d, sid, piano):
    d["_abbonamento"] = {"id": sid, "piano": piano, "stato": "active", "fine": domani}


def passa(d, piano):
    d["_crediti"] = crediti._stato(d, piano)
    return d["_crediti"]


def usa(d, piano, quanti):
    s = passa(d, piano)
    presi = min(quanti, crediti._disponibili_piano(s, piano))
    crediti._togli(s, piano, presi)
    return presi


# ================================================================ i conti, a caso: mai piu' del piano piu' alto
def giro(seme, scelte):
    r = random.Random(seme)
    ORA[0], d, piano, presi, avuti = LUNEDI + r.randint(0, 5 * 86400), {"_team": "t"}, r.choice(scelte), [], []
    for _ in range(90):
        avuti.append((crediti._settimana(), piano))
        mossa = r.random()
        if mossa < 0.4:
            piano = r.choice(scelte)
            avuti.append((crediti._settimana(), piano))
            if r.random() < 0.7:
                passa(d, piano)
        elif mossa < 0.85:
            n = usa(d, piano, r.choice([1, 40, 300, 5000]))
            presi.append((crediti._settimana(), d["_crediti"]["batteria_fine"], piano, n))
            if n and r.random() < 0.1:  # Jack non ha risposto: torna
                d["_crediti"]["batteria_usata"] -= 1; d["_crediti"]["settimana_usati"] -= 1; d["_crediti"]["giorno_usati"] -= 1
                presi.append((*presi[-1][:3], -1))
        else:
            ORA[0] += r.choice([60, 1800, 3 * 3600, 7 * 3600, 26 * 3600])
        ora = crediti._settimana()
        a_pagamento = [n for w, _, p, n in presi if w == ora and p != "gratis"]
        tetto = max([C[p]["settimana"] for w, p in avuti if w == ora and p != "gratis"], default=0)
        if sum(a_pagamento) > tetto:
            return f"seme {seme}: {sum(a_pagamento)} crediti in una settimana, il piano piu' alto ne ha {tetto}"
        for fine in {f for _, f, _, _ in presi}:
            # La scorta del Team non ha ore: quello che si usa li' lo ferma la settimana, qui sopra.
            nelle_ore = sum(n for _, f, p, n in presi if f == fine and p != "plus_team")
            if nelle_ore > max([C[p]["batteria"] for _, p in avuti if p != "plus_team"], default=0):
                return f"seme {seme}: {nelle_ore} crediti nelle stesse sei ore"
    return ""


male = [g for g in (giro(s, ["plus", "plus_team", "plus_potenziato", "pro", "max"]) for s in range(400)) if g]
chk("400 storie di cambi di piano a caso: mai piu' uso del piano piu' alto", not male, male[:3])
male = [g for g in (giro(s, ["gratis", "plus", "plus_team", "plus_potenziato"]) for s in range(400, 800)) if g]
chk("altre 400, passando anche da Gratis", not male, male[:3])

# ================================================================ i casi veri
ORA[0] = LUNEDI
d = {"_team": "t"}
usa(d, "plus_potenziato", 750); ORA[0] += 7 * 3600; usa(d, "plus_potenziato", 750); ORA[0] += 7 * 3600; usa(d, "plus_potenziato", 600)
s = passa(d, "plus")
chk("posto potenziato tolto: resta la stessa percentuale", s["settimana_usati"] == 840 and round(s["batteria_usata"]) == 240, s)
s = passa(d, "plus_potenziato")
chk("ridato: l'uso di prima torna tutto", s["settimana_usati"] == 2100 and round(s["batteria_usata"]) == 600 and "alto" not in s, s)
for _ in range(20):
    passa(d, "plus"); s = passa(d, "plus_potenziato")
chk("venti volte avanti e indietro: non cambia niente", s["settimana_usati"] == 2100 and round(s["batteria_usata"]) == 600, s)
ORA[0], t = LUNEDI, {"_team": "t"}
usa(t, "plus_team", 1500); s = passa(t, "plus_potenziato")
chk("dalla scorta al posto potenziato: meta' delle ore libera, la settimana conta tutta", s["batteria_usata"] == 450 and s["settimana_usati"] == 1500, s)
usa(t, "plus_potenziato", 5000)
for via in ("plus_team", "gratis", "plus_team"):
    passa(t, via); s = passa(t, "plus_potenziato")
    chk(f"finite le ore, passare da {via} e tornare non le ricarica", s["batteria_usata"] >= 900, s)
ORA[0] = LUNEDI + 14 * 3600
passa(d, "plus"); ORA[0] += 7 * 3600
s = passa(d, "plus_potenziato")
chk("intanto sono ripartite le ore: ripartono anche dopo, la settimana no", s["batteria_usata"] == 0 and s["settimana_usati"] == 2100, s)
passa(d, "plus"); ORA[0] += 7 * 86400
s = passa(d, "plus_potenziato")
chk("settimana nuova: si riparte da zero", s["settimana_usati"] == 0 and s["batteria_usata"] == 0 and "alto" not in s, s)

ORA[0], d = LUNEDI, {}
abbonato(d, "sub_1", "max"); usa(d, "max", 3400)
abbonato(d, "sub_1", "plus"); s = passa(d, "plus")
chk("da Max a Plus: la stessa percentuale", s["settimana_usati"] == 360, s)
usa(d, "plus", 100)
abbonato(d, "sub_1", "max"); s = passa(d, "max")
chk("di nuovo Max con lo stesso abbonamento: conta quello che ha usato davvero", s["settimana_usati"] == 3500, s)

ORA[0], d = LUNEDI, {}
s = usa(d, "plus", 360) and passa(d, "gratis")
chk("prova finita: Gratis alla stessa percentuale", s["settimana_usati"] == 70, s)
abbonato(d, "sub_2", "plus"); s = passa(d, "plus")
chk("poi si abbona: ha pagato, ricomincia da quello che si vede", s["settimana_usati"] == 70 and "alto" not in s, s)

ORA[0], d = LUNEDI, {}
abbonato(d, "sub_3", "pro"); usa(d, "pro", 1700); ORA[0] += 7 * 3600; usa(d, "pro", 1700)
d["_abbonamento"]["stato"] = "canceled"; s = passa(d, "gratis")
chk("abbonamento finito: torna a Gratis", s["settimana_usati"] == 140, s)
nuovo = {**d, "_crediti": dict(s)}
abbonato(nuovo, "sub_4", "pro"); s = passa(nuovo, "pro")
chk("un abbonamento nuovo, pagato: limiti suoi", s["settimana_usati"] == 140, s)
crediti.segna_reso(d)
abbonato(d, "sub_5", "pro"); s = passa(d, "pro")
chk("ma se di quello di prima ha riavuto i soldi: l'uso della settimana resta", s["settimana_usati"] == 3400, s)
d["_abbonamento"]["stato"] = "canceled"; passa(d, "gratis"); ORA[0] += 7 * 86400
abbonato(d, "sub_6", "pro"); s = passa(d, "pro")
chk("la settimana dopo riparte per tutti", s["settimana_usati"] == 0, s)

# Chi torna a un piano che aveva gia' in questa settimana lo ritrova dov'era, qualunque cosa abbia comprato e reso nel mezzo.
def esaurisci(d, piano):
    for _ in range(12):
        if not usa(d, piano, 100000):
            ORA[0] += 6 * 3600 + 60
    return passa(d, piano)


for comprato in ("plus", "pro", "max"):
    for passando in (True, False):  # guardando Jack anche mentre e' su Gratis, o no
        ORA[0], d = LUNEDI, {"_team": "t"}
        s = esaurisci(d, "plus")
        chk("la settimana del Team e' finita", s["settimana_usati"] == C["plus"]["settimana"], s)
        d.pop("_team")
        passando and passa(d, "gratis")
        abbonato(d, "sub_7", comprato)
        s = passa(d, comprato)
        chk(f"esce e si abbona ({comprato}): ha pagato, i limiti sono suoi", s["settimana_usati"] == C["gratis"]["settimana"], s)
        usa(d, comprato, 50)
        d["_abbonamento"]["stato"] = "canceled"; crediti.segna_reso(d)
        passando and passa(d, "gratis")
        d["_team"] = "t"
        s = passa(d, "plus")
        chk(f"recede e rientra nel Team ({comprato}, {passando}): la settimana e' ancora finita", s["settimana_usati"] >= C["plus"]["settimana"], s)
        ORA[0] += 7 * 86400
        s = passa(d, "plus")
        chk("il lunedi' dopo riparte da zero, senza strascichi", s["settimana_usati"] == 0 and "lasciati" not in s and "alto" not in s, s)
ORA[0], d = LUNEDI, {}
s = esaurisci(d, "gratis"); fermo = s["settimana_usati"]
abbonato(d, "sub_8", "plus"); usa(d, "plus", 40); d["_abbonamento"]["stato"] = "canceled"; crediti.segna_reso(d)
s = passa(d, "gratis")
chk("lo stesso con Gratis: un Plus comprato e reso non ridà i messaggi della settimana", s["settimana_usati"] >= fermo > 100, (fermo, s))


def giro_di_titoli(seme):
    """Team, nessuno, abbonamenti comprati e resi a caso: sotto lo stesso titolo mai piu' di una settimana (o di sei ore) di uso."""
    r = random.Random(seme)
    ORA[0], d, presi, n = LUNEDI + r.randint(0, 3 * 86400), {}, [], 0
    for _ in range(80):
        mossa = r.random()
        if mossa < 0.35:
            quale = r.choice(["team", "nessuno", "nuovo", "reso"])
            if quale == "team":
                d["_team"] = "t"
            elif quale == "nessuno":
                d.pop("_team", None)
            elif quale == "nuovo" and not piani.piano_abbonamento(d.get("_abbonamento")):
                n += 1
                abbonato(d, f"sub_{seme}_{n}", r.choice(["plus", "pro", "max"]))
            elif quale == "reso" and piani.piano_abbonamento(d.get("_abbonamento")):
                d["_abbonamento"]["stato"] = "canceled"
                crediti.segna_reso(d)
        elif mossa < 0.85:
            piano = piani.piano_abbonamento(d.get("_abbonamento")) or ("plus" if d.get("_team") else "gratis")
            titolo, quanti = crediti._titolo(d), usa(d, piano, r.choice([1, 40, 300, 5000]))
            presi.append((crediti._settimana(), d["_crediti"]["batteria_fine"], titolo, piano, quanti))
        else:
            ORA[0] += r.choice([1800, 3 * 3600, 7 * 3600, 26 * 3600])
        for quando, limite in ((0, "settimana"), (1, "batteria")):
            for chi in {(p[quando], p[2], p[3]) for p in presi if p[2] in ("", "team")}:
                somma = sum(p[4] for p in presi if (p[quando], p[2], p[3]) == chi)
                if somma > C[chi[2]][limite]:
                    return f"seme {seme}: {somma} crediti in una {limite} con {chi[1] or 'nessuno'}, che ne ha {C[chi[2]][limite]}"
    return ""


male = [g for g in map(giro_di_titoli, range(600)) if g]
chk("600 storie di Team, abbonamenti comprati e resi: mai due volte la stessa settimana", not male, male[:3])
chk("segnare un rimborso a chi non ha mai usato Jack non rompe niente", crediti._stato((lambda v: (crediti.segna_reso(v), v)[1])({}), "gratis")["settimana_usati"] == 0)

# ================================================================ l'invito: pagamenti che tornano indietro
crediti._ora = time.time
oggetti, chiamate = {}, []


async def finto_stripe(metodo, percorso, dati=None, chiave_unica=None, **_):
    chiamate.append((metodo, percorso, dati))
    d = dict(dati or {}) if not isinstance(dati, list) else dict(dati)
    if percorso == "/refunds":
        return {"id": "re_1"}
    if percorso == "/invoices":
        return {"data": [o for o in oggetti.values() if o["id"].startswith("in_") and o.get("subscription") == d["subscription"]]}
    if percorso == "/invoice_payments":
        return {"data": [o for o in oggetti.values() if o["id"].startswith("inpay_") and (
            o["invoice"] == d["invoice"] if d.get("invoice") else o["payment"]["payment_intent"] == d.get("payment[payment_intent]"))]}
    o = oggetti[percorso.rsplit("/", 1)[-1]]
    if metodo == "DELETE":
        o["status"] = "canceled"
    return o

pagamenti._stripe = finto_stripe
pagamenti._manda_email = lambda *a, **k: None
fa = asyncio.run


def persona(nome, da=""):
    users.registra(nome, f"{nome}@prova.it", "segreta123", confermata=True)
    passato = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    preferenze.aggiorna_interni(nome, lambda x: x.__setitem__("_prova", {"piano": "plus", "fino": passato, "iniziata": passato}))
    if da:
        chk(f"{nome} arriva con l'invito di {da}", inviti.segna_invitato(nome, inviti.codice(da)))


def giorni(nome):
    """Giorni di Plus regalati che restano, arrotondati al decimo."""
    d = preferenze.interni(nome)
    return round((inviti._regalo_fino(d) - inviti._adesso()) / timedelta(days=1), 1)


def compra(nome, n, euro=5):
    """Un acquisto di credito: la sessione di Stripe pagata."""
    s = {"id": f"cs_{n}", "object": "checkout.session", "mode": "payment", "payment_status": "paid", "amount_total": euro * 100, "currency": "eur",
         "payment_intent": f"pi_{n}", "metadata": {"username": nome, "crediti": str(crediti.crediti_per_euro(euro))}}
    oggetti[s["id"]] = s
    return s


def avviso(tipo, ogg):
    fa(pagamenti.gestisci_evento({"type": tipo, "data": {"object": ogg}}))


def abbona(nome, n, piano="plus", giorni_fa=0):
    adesso = int(time.time()) - giorni_fa * 86400
    prezzo = {"id": f"price_{piano}", "currency": "eur", "unit_amount": piani.PREZZI[piano], "recurring": {"interval": "month"}, "metadata": {"piano": piano}}
    sub = {"id": f"sub_{n}", "object": "subscription", "status": "active", "created": adesso, "metadata": {"username": nome}, "latest_invoice": f"in_{n}",
           "items": {"data": [{"id": f"si_{n}", "price": prezzo, "current_period_start": adesso, "current_period_end": adesso + 30 * 86400}]}}
    fattura = {"id": f"in_{n}", "object": "invoice", "subscription": sub["id"], "status": "paid", "amount_paid": piani.PREZZI[piano], "created": adesso}
    oggetti.update({sub["id"]: sub, fattura["id"]: fattura, f"inpay_{n}": {"id": f"inpay_{n}", "invoice": fattura["id"], "amount_paid": piani.PREZZI[piano],
                                                                          "payment": {"type": "payment_intent", "payment_intent": f"pi_{n}"}}})
    avviso("invoice.paid", fattura)
    return sub, fattura


persona("anna")
chk("anna e' su Gratis", piani.piano_di("anna") == "gratis")

# Il ritorno in chat arriva prima dell'avviso di Stripe: il premio parte lo stesso, e una volta sola.
persona("bea", "anna")
s1 = compra("bea", "b1")
r = fa(pagamenti.conferma("bea", "cs_b1"))
chk("credito pagato: al ritorno in chat anna ha i suoi 7 giorni", r["pagato"] and giorni("anna") == 7 and piani.piano_di("anna") == "plus", (r, giorni("anna")))
avviso("checkout.session.completed", s1); avviso("checkout.session.completed", s1)
fa(pagamenti.conferma("bea", "cs_b1"))
chk("gli avvisi dopo non ne regalano altri", giorni("anna") == 7 and preferenze.interni("anna")["_premi_invito"] == 1)

# Bea recede subito: il premio torna indietro, e la vecchia pagina non lo fa ripartire.
fa(pagamenti._recedi_acquisto("bea", "cs_b1"))
d = preferenze.interni("anna")
chk("bea si fa ridare i soldi: anna torna a Gratis", piani.piano_di("anna") == "gratis" and d["_premi_invito"] == 0 and giorni("anna") == 0, d)
chk("e Jack glielo dice", any("indietro i suoi soldi" in x["testo"] for x in d.get(crediti._DA_DIRE) or []), d.get(crediti._DA_DIRE))
avviso("checkout.session.completed", s1); fa(pagamenti.conferma("bea", "cs_b1"))
avviso("charge.refunded", {"id": "ch_b1", "object": "charge", "amount": 500, "amount_refunded": 500, "payment_intent": "pi_b1", "metadata": {"username": "bea"}})
chk("riaprire la pagina del pagamento rimborsato non regala niente", giorni("anna") == 0 and not preferenze.interni("bea").get("_invito_premiato"))
debito = preferenze.interni("anna").get("_giorni_in_debito") or 0
chk("pochi secondi di Plus: nessun debito che pesi", debito < 0.1, debito)

# Bea paga di nuovo, e stavolta il rimborso arriva dopo 5 giorni.
avviso("checkout.session.completed", compra("bea", "b2"))
chk("un pagamento vero dopo vale", giorni("anna") == 7 and preferenze.interni("anna")["_premi_invito"] == 1, giorni("anna"))
vero = inviti._adesso
inviti._adesso = lambda: vero() + timedelta(days=5)
fa(pagamenti._recedi_acquisto("bea", "cs_b2"))
chk("rimborsata dopo 5 giorni: tolti i 2 che restavano, 5 da scalare", giorni("anna") == 0 and round(preferenze.interni("anna")["_giorni_in_debito"]) == 5,
    preferenze.interni("anna"))
persona("carla", "anna")
abbona("carla", "c1", giorni_fa=10)
d = preferenze.interni("anna")
chk("carla si abbona: 7 giorni meno i 5 gia' goduti", giorni("anna") == 2 and "_giorni_in_debito" not in d, (giorni("anna"), d))
chk("e Jack dice i giorni giusti", "hai 2 giorni di Plus in più" in (d[crediti._DA_DIRE][-1]["testo"]), d[crediti._DA_DIRE][-1])

# Carla recede dall'abbonamento dopo 10 giorni su 30: torna indietro piu' di meta', quindi non vale.
esito = fa(pagamenti._recedi_abbonamento("carla"))
d = preferenze.interni("anna")
chk("recesso dall'abbonamento: premio tolto, tutto il valore resta da scalare", esito["rimborso"] * 2 >= esito["totale"] and giorni("anna") == 0
    and round(d["_giorni_in_debito"]) == 5 and d["_premi_invito"] == 0, (esito, d))
chk("e se si riabbona questa settimana ritrova l'uso di prima", preferenze.interni("carla")["_crediti"]["reso"] == crediti._settimana())
avviso("invoice.paid", oggetti["in_c1"])
chk("la fattura di un abbonamento chiuso non premia piu' nessuno", giorni("anna") == 0 and preferenze.interni("anna")["_premi_invito"] == 0)

# Due acquisti: il premio resta finche' ne resta uno buono, e nessuna vecchia pagina lo rida', in qualunque ordine tornino indietro.
persona("gino")
for nome, ordine in (("ida", ("1", "2")), ("lea", ("2", "1"))):
    persona(nome, "gino")
    premi = lambda: preferenze.interni("gino")["_premi_invito"]  # noqa: E731
    for n in "12":
        avviso("checkout.session.completed", compra(nome, nome + n))
    chk(f"{nome} compra due volte: gino ha 7 giorni, non 14", giorni("gino") == 7 and premi() == 1, (giorni("gino"), premi()))
    fa(pagamenti._recedi_acquisto(nome, f"cs_{nome}{ordine[0]}"))
    chk("recede da uno: l'altro e' buono, il premio resta", giorni("gino") == 7 and premi() == 1, (giorni("gino"), premi()))
    fa(pagamenti._recedi_acquisto(nome, f"cs_{nome}{ordine[1]}"))
    chk("recede anche dall'altro: premio tolto", giorni("gino") == 0 and premi() == 0, (giorni("gino"), premi()))
    for n in "1212":
        fa(pagamenti.conferma(nome, f"cs_{nome}{n}")); avviso("checkout.session.completed", oggetti[f"cs_{nome}{n}"])
    chk("riaprire le vecchie pagine non lo rida'", giorni("gino") == 0 and premi() == 0, (giorni("gino"), premi()))
chk("e quello che resta scritto e' poco", len(preferenze.interni("lea")["_invito_resi"]) == 2 and "_invito_altri" not in preferenze.interni("lea"), preferenze.interni("lea"))

# Rimborsi fatti dal pannello di Stripe: piccoli no, grandi si'; e contestazioni.
persona("dora"); persona("elsa", "dora")
abbona("elsa", "e1")
chk("elsa si abbona: dora ha 7 giorni", giorni("dora") == 7)
carica = {"id": "ch_e1", "object": "charge", "amount": 2000, "amount_refunded": 300, "payment_intent": "pi_e1", "metadata": {"username": "elsa"}}
avviso("charge.refunded", carica)
chk("uno sconto rimborsato dopo (300 su 2000) non toglie il premio", giorni("dora") == 7 and piani.piano_di("elsa") == "plus")
oggetti["ch_e1"] = carica
avviso("charge.dispute.created", {"id": "dp_1", "charge": "ch_e1"})
chk("pagamento contestato: abbonamento chiuso e premio tolto", giorni("dora") == 0 and piani.piano_di("elsa") == "gratis", (giorni("dora"), piani.piano_di("elsa")))

# Un amico che paga, aspetta e recede, tante volte: al massimo una settimana di Plus in tutto, mai di piu'.
persona("furbo")
goduti, giorno = 0.0, [5.0]
for i in range(6):
    persona(f"amico{i}", "furbo")
    inviti._adesso = lambda: vero() + timedelta(days=giorno[0])
    avviso("checkout.session.completed", compra(f"amico{i}", f"f{i}"))
    goduti += min(13, giorni("furbo"))
    giorno[0] += 13
    fa(pagamenti._recedi_acquisto(f"amico{i}", f"cs_f{i}"))
chk("sei amici finti che pagano e si fanno rimborsare: 7 giorni in tutto", round(goduti) == 7, goduti)
inviti._adesso = vero

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
