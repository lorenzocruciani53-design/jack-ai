"""Jack Team, pagamento e monte crediti (app/team_pagamenti.py) con uno Stripe finto: chi puo' pagare, la pagina
di Stripe (prova, partita IVA, metadati del Team), gli avvisi di Stripe che vanno al Team e non al piano personale,
cambio di fascia, disdetta, il monte della settimana (80%, finito, crediti in piu' una volta sola, limite a
persona) e chi ha un suo piano che non tocca il monte."""
import asyncio
import json
import os
import pathlib
import sys
import tempfile
from urllib.parse import parse_qs

RADICE = pathlib.Path(__file__).resolve().parent.parent
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="0", DATI_LOCALI_DIR=tempfile.mkdtemp(), SECRET_KEY="k",
                  OPENROUTER_API_KEY="", JACK_PERSONALE="", JACK_SFONDO="", PIANI_ASSEGNATI="anna:plus", AMMINISTRATORI="",
                  STRIPE_SECRET_KEY="sk_test_finta", STRIPE_WEBHOOK_SECRET="whsec_prova", STRIPE_PROVA_PER="*", SITE_URL="https://jack.prova")
sys.path.insert(0, str(RADICE))
import httpx

from app import crediti, pagamenti, piani, push, team, team_pagamenti as TP, users
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702

conti = {"ok": 0, "fail": 0}


def ver(c, m, extra=""):
    conti["ok" if c else "fail"] += 1
    print("OK  " if c else "FAIL", m, "" if c else extra)


notifiche = []
push.manda = lambda u, ti, co, url="/", extra=None: notifiche.append((u, co)) or 1


class Finto:
    def __init__(self):
        self.ogg, self.richieste, self.n = {}, [], 0

    def nuovo(self, pre, **c):
        self.n += 1
        o = {"id": f"{pre}_{self.n}", **c}
        self.ogg[o["id"]] = o
        return o

    def __call__(self, req):
        d = {k: v[0] for k, v in parse_qs(req.content.decode(), keep_blank_values=True).items()} if req.content else dict(req.url.params.multi_items())
        p = req.url.path.removeprefix("/v1")
        self.richieste.append((req.method, p, d))
        parti = p.strip("/").split("/")
        if req.method == "POST" and p == "/customers":
            return httpx.Response(200, json=self.nuovo("cus", metadata={"team": d.get("metadata[team]")}))
        if p == "/prices" and req.method == "GET":
            trovati = [o for o in self.ogg.values() if o.get("lookup_key") == d.get("lookup_keys[]")]
            return httpx.Response(200, json={"data": trovati})
        if p == "/prices":
            return httpx.Response(200, json=self.nuovo("price", currency="eur", unit_amount=int(d["unit_amount"]), lookup_key=d["lookup_key"],
                                                       recurring={"interval": d["recurring[interval]"]},
                                                       metadata={"tipo": "", "persone": "", **{k[9:-1]: v for k, v in d.items() if k.startswith("metadata[")}}))
        if p == "/checkout/sessions" and req.method == "POST":
            return httpx.Response(200, json=self.nuovo("cs", url="https://checkout.stripe/x", dati=d,
                                                       metadata={k[9:-1]: v for k, v in d.items() if k.startswith("metadata[")}))
        if parti[0] == "checkout":
            return httpx.Response(200, json=self.ogg[parti[2]])
        if parti[0] == "subscription_items":
            if len(parti) == 1:  # una voce nuova sull'abbonamento
                s = self.ogg[d["subscription"]]
                voce = {"id": f"si_{len(s['items']['data']) + 1}", "price": self.ogg[d["price"]], "quantity": int(d["quantity"])}
                s["items"]["data"].append(voce)
                return httpx.Response(200, json=voce)
            s = next(o for o in self.ogg.values() if o["id"].startswith("sub_") and any(v["id"] == parti[1] for v in o["items"]["data"]))
            if req.method == "DELETE":
                s["items"]["data"] = [v for v in s["items"]["data"] if v["id"] != parti[1]]
                return httpx.Response(200, json={"id": parti[1], "deleted": True})
            voce = next(v for v in s["items"]["data"] if v["id"] == parti[1])
            voce["quantity"] = int(d["quantity"])
            return httpx.Response(200, json=voce)
        if parti[0] == "subscription_schedules":
            if len(parti) == 1:
                s = self.ogg[d["from_subscription"]]
                assert not s.get("schedule")
                pr = self.nuovo("sub_sched", subscription=s["id"], phases=[{"start_date": 1, "end_date": 1900000000, "items": [
                    {"price": v["price"]["id"], "quantity": v.get("quantity") or 1} for v in s["items"]["data"]]}])
                s["schedule"] = pr["id"]
            else:
                pr = self.ogg[parti[1]]
                if parti[-1] == "release":
                    self.ogg[pr["subscription"]]["schedule"] = None
                else:
                    pr["poi"] = [(self.ogg[d[f"phases[1][items][{i}][price]"]]["unit_amount"], int(d[f"phases[1][items][{i}][quantity]"]))
                                 for i in range(3) if f"phases[1][items][{i}][price]" in d]
            return httpx.Response(200, json=pr)
        if parti[0] == "subscriptions":
            s = self.ogg[parti[1]]
            if req.method == "POST":
                assert not s.get("schedule"), "prima si toglie il programma"
                if "items[0][price]" in d:
                    s["items"]["data"][0]["price"] = self.ogg[d["items[0][price]"]]
                if "items[1][price]" in d:
                    next(v for v in s["items"]["data"] if v["id"] == d["items[1][id]"])["price"] = self.ogg[d["items[1][price]"]]
                if "cancel_at_period_end" in d:
                    s["cancel_at_period_end"] = d["cancel_at_period_end"] == "true"
            return httpx.Response(200, json=s)
        if p == "/billing_portal/sessions":
            return httpx.Response(200, json={"url": "https://portale.stripe/x"})
        return httpx.Response(404, json={"error": {"message": "?"}})

    def abbonamento(self, sessione, stato="trialing"):
        """Quello che Stripe fa dopo la pagina: l'abbonamento coi metadati della sessione."""
        d = sessione["dati"]
        meta = {k[28:-1]: v for k, v in d.items() if k.startswith("subscription_data[metadata][")}
        s = self.nuovo("sub", status=stato, metadata=meta, created=1, cancel_at_period_end=False, trial_end=int(d.get("subscription_data[trial_end]") or 0),
                       items={"data": [{"id": "si_1", "price": self.ogg[d["line_items[0][price]"]], "current_period_end": 1900000000}]})
        sessione.update(status="complete", subscription=s["id"], mode="subscription")
        return s


S = Finto()
pagamenti._trasporto = httpx.MockTransport(S)
a = lambda c: asyncio.run(c)


def errore(c):
    try:
        a(c)
    except pagamenti.PagamentoError as exc:
        return str(exc)
    return ""


finita = {"piano": "plus", "fino": "2020-01-08T00:00:00+00:00", "iniziata": "2020-01-01T00:00:00+00:00"}


def nuovo(u):
    users.registra(u, f"{u}@esempio.it", "password123", confermata=True)
    piani.preferenze.aggiorna_interni(u, lambda d: d.__setitem__("_prova", finita))  # la prova personale e' gia' finita


for u in ("capo", "luca", "anna", "piero"):
    nuovo(u)
t = team.crea("capo", "Rossi Impianti", "azienda", "caldaie")
for u in ("luca", "anna"):
    team._aggiungi_membro(t["id"], u, "dipendente")
ver(piani._piano_proprio("luca") == "gratis" and piani.piano_di("luca") == "plus", "Luca ha Plus grazie al Team", piani._piano_proprio("luca"))

st = TP.stato("capo")
ver(st["in_prova"] and st["monte"]["settimana"] == TP.MONTE_PROVA and st["consigliata"] == 5, "in prova: monte di prova, fascia consigliata 5", st["monte"])
ver("abbonamento" not in TP.stato("luca"), "il dipendente non vede l'abbonamento")

# --- abbonarsi
ver([f["in_vendita"] for f in TP.stato("capo")["fasce"]] == [True, True, True], "con gli inviti si vendono tutte le fasce")
ver("titolare" in errore(TP.scegli("luca", 15, "mese")), "il dipendente non paga")
ver("condizioni" in errore(TP.scegli("capo", 15, "mese")), "servono le condizioni accettate")
ver("Fascia" in errore(TP.scegli("capo", 7, "mese", accetto=True)), "fascia inesistente")
r = a(TP.scegli("capo", 15, "mese", "https://jack.prova/", accetto=True))
ver(r["url"].startswith("https://checkout"), "pagina di Stripe")
sess = next(o for o in S.ogg.values() if o["id"].startswith("cs_"))
d = sess["dati"]
ver(d["metadata[tipo]"] == "team" and d["subscription_data[metadata][team]"] == t["id"], "metadati del Team")
ver(d["tax_id_collection[enabled]"] == "true" and d["billing_address_collection"] == "required", "partita IVA e indirizzo")
ver(int(d.get("subscription_data[trial_end]") or 0) > 0, "durante la prova si paga quando finisce")
cliente_team = d["customer"]
ver(S.ogg[cliente_team]["metadata"]["team"] == t["id"], "il Team ha un suo cliente su Stripe")
prezzo = S.ogg[d["line_items[0][price]"]]
ver(prezzo["unit_amount"] == 9900 and prezzo["lookup_key"] == "jack_team15_mese_9900", "prezzo della fascia 15", prezzo)
ver(len(team.leggi(t["id"])["condizioni"]) == 1, "accettazione delle condizioni annotata")

# --- avviso di Stripe: va al Team, non al piano personale
sub = S.abbonamento(sess)
a(pagamenti.gestisci_evento({"type": "checkout.session.completed", "data": {"object": S.ogg[sess["id"]]}}))
tt = team.leggi(t["id"])
ab = tt["abbonamento"] or {}
ver(ab.get("persone") == 15 and ab.get("piano") == "plus" and ab.get("stato") == "trialing", "abbonamento salvato nel Team", ab)
ver(team.attivo(tt) and team.limite_persone(tt) == 15, "Team attivo, fino a 15 persone")
ver(not (piani.preferenze.interni("capo").get("_abbonamento")), "il piano personale del titolare non cambia")
ver(a(TP.gestisci("customer.subscription.updated", {"id": "sub_x", "metadata": {"username": "capo"}})) is False, "un abbonamento personale non è del Team")
ver(a(TP.gestisci("invoice.paid", {"parent": {"subscription_details": {"subscription": "sub_y", "metadata": {"username": "capo"}}}})) is False,
    "una fattura personale non è del Team (senza chiedere a Stripe)")
sub["status"] = "active"
a(pagamenti.gestisci_evento({"type": "invoice.paid", "data": {"object": {"parent": {"subscription_details": {"subscription": sub["id"], "metadata": {"tipo": "team"}}}}}}))
ver(team.leggi(t["id"])["abbonamento"]["stato"] == "active", "rinnovo pagato")
ver(TP.stato("capo")["monte"]["settimana"] == TP.MONTE[15], "monte della fascia 15")
v = a(TP.conferma("capo", sess["id"]))
ver(v["tipo"] == "abbonamento" and v["attivo"], "conferma al ritorno dalla pagina")

# --- cambiare fascia, disdire
team._aggiungi_membro(t["id"], "piero", "dipendente")
for i in range(3):
    nuovo(f"extra{i}")
    team._aggiungi_membro(t["id"], f"extra{i}", "dipendente")
ver("siete in 7" in errore(TP.scegli("capo", 5, "mese")), "non si scende sotto le persone che ci sono")
r = a(TP.scegli("capo", 50, "mese"))
ultima = [x for x in S.richieste if x[1].startswith("/subscriptions/") and x[0] == "POST"][-1]
ver(r["fatto"] and ultima[2]["proration_behavior"] == "always_invoice", "salire di fascia: differenza subito", r)
ver(team.leggi(t["id"])["abbonamento"]["persone"] == 50, "ora fino a 50")
r = a(TP.disdici("capo"))
ver(r["fatto"] and team.leggi(t["id"])["abbonamento"]["disdetto"], "disdetto")
a(TP.disdici("capo", riattiva=True))
ver(not team.leggi(t["id"])["abbonamento"]["disdetto"], "riattivato")
ver(a(TP.portale("capo")).startswith("https://portale"), "carta e fatture")

# --- monte crediti
tid = t["id"]
chi = crediti._chi("luca")
ver(chi.get("team") == tid and chi["claude"], "Luca ragiona col monte del Team", chi)
ver(TP.dal_monte("anna") == "" and "team" not in crediti._chi("anna"), "Anna ha un suo Plus: non tocca il monte")
tetto = TP.MONTE[50]
notifiche.clear()
TP.addebita(tid, "luca", int(tetto * 0.85))
ver(any(u == "capo" and "80%" in x for u, x in notifiche) and not any(u == "luca" for u, _ in notifiche), "avviso dell'80% solo a chi paga", notifiche)
TP.addebita(tid, "luca", 10)
ver(sum("80%" in x for _, x in notifiche) == 1, "l'avviso arriva una volta sola")
TP.addebita(tid, "piero", tetto)
ver(not TP.puo_ragionare(tid, "luca") and any("raggiunto il limite" in x for _, x in notifiche), "monte finito: modelli veloci, e chi paga lo sa")
ver(not crediti._chi("luca")["claude"], "finito il monte, niente ragionamento profondo")
tt_ora = team.leggi(tid)
ver(TP.limite_persona(tt_ora) == int(TP.monte_settimana(tt_ora) * TP.LIMITE_PREDEFINITO) and not TP.stato("capo")["monte"]["limite_scelto"],
    "senza un limite scelto: al massimo un quarto della scorta a persona")
team.imposta("capo", {"limite_persona": 0})
ver(TP.limite_persona(team.leggi(tid)) == 0, "il titolare può togliere il limite (0)")
TP.aggiungi_extra(tid, 4000, "cs_pagato")
TP.aggiungi_extra(tid, 4000, "cs_pagato")
ver(TP.stato("capo")["monte"]["extra"] == 4000 and TP.puo_ragionare(tid, "luca"), "crediti in più, una volta sola")
TP.addebita(tid, "luca", 500)
ver(TP.stato("capo")["monte"]["extra"] == 3500, "si usano gli extra")
team.imposta("capo", {"limite_persona": 1000})
ver(not TP.puo_ragionare(tid, "luca") and TP.puo_ragionare(tid, "extra0"), "limite a persona")
ver("per_persona" not in TP.stato("capo") and TP.stato("capo")["uso_diviso"]["persone"] >= 1 and TP.stato("capo")["uso_diviso"]["piu_alto"] > 0,
    "chi paga vede quanto e' diviso l'uso, senza nomi (niente classifica dei dipendenti)")


async def risposta_claude():
    await crediti.inizia("extra1")
    await crediti.addebita_dollari(0.2)
asyncio.run(risposta_claude())
ver(TP._leggi_monte(tid)["per_persona"].get("extra1") == 200, "una risposta vera si scala dal monte", TP._leggi_monte(tid)["per_persona"])


async def messaggio_veloce():
    await crediti.inizia("extra2")
    await crediti.addebita_dollari(0.0008, veloce=True)  # coperto dal credito del messaggio: prima la scorta non lo vedeva
asyncio.run(messaggio_veloce())
ver(TP._leggi_monte(tid)["per_persona"].get("extra2") == 1, "la scorta paga tutto, anche i messaggi normali", TP._leggi_monte(tid)["per_persona"])

# --- crediti in più per il Team
ver("Conferma" in errore(TP.compra_crediti("capo", 25)), "serve l'OK esplicito")
ver("titolare" in errore(TP.compra_crediti("luca", 25, ok=True)), "solo chi paga")
a(TP.compra_crediti("capo", 50, ok=True))
cs = [o for o in S.ogg.values() if o["id"].startswith("cs_")][-1]
cs.update(payment_status="paid", amount_total=5000, currency="eur", mode="payment")
prima = TP.stato("capo")["monte"]["extra"]
for _ in range(2):
    a(pagamenti.gestisci_evento({"type": "checkout.session.completed", "data": {"object": cs}}))
ver(TP.stato("capo")["monte"]["extra"] == prima + crediti.crediti_per_euro(50), "pacchetto accreditato una volta", TP.stato("capo")["monte"])
cs2 = dict(cs, id="cs_furbo", amount_total=500)
a(pagamenti.gestisci_evento({"type": "checkout.session.completed", "data": {"object": cs2}}))
ver(TP.stato("capo")["monte"]["extra"] == prima + crediti.crediti_per_euro(50), "cifra che non torna: niente crediti")

# --- correzioni della revisione
from datetime import datetime as _dt, timedelta as _td, timezone as _tz
domani = (_dt.now(_tz.utc) + _td(days=1)).isoformat()
ver(TP.monte_settimana({"abbonamento": {"stato": "trialing", "persone": 50, "piano": "plus"}, "prova_fino": ""}) == TP.MONTE_PROVA,
    "in prova di Stripe: il monte piccolo, non la fascia piena")
ver(TP.persone_fino_valide({"persone_fino": {"persone": 15, "fino": domani}}) == 15
    and TP.persone_fino_valide({"persone_fino": {"persone": 15, "fino": "2020-01-01T00:00:00+00:00"}}) == 0,
    "fascia già pagata valida fino al rinnovo")
ver(team.limite_persone({"abbonamento": {"persone": 5, "persone_fino": {"persone": 15, "fino": domani}}}) == 15,
    "scesi di fascia: fino al rinnovo restano le persone pagate")
ab_ora = dict(team.leggi(tid)["abbonamento"])
base_r = {k: ab_ora.get(k) for k in ("persone", "periodo", "voce", "fine", "disdetto", "prova_fino", "prezzo")}
r_doppio = {**base_r, "id": "sub_doppio", "team": tid, "stato": "active", "creato": int(ab_ora.get("creato") or 0) + 10}
salvato, doppi = TP._salva(tid, r_doppio)
ver(doppi == [ab_ora["id"]] and salvato["id"] == "sub_doppio", "due abbonamenti vivi: resta il più recente, l'altro si chiude", doppi)
_, doppi = TP._salva(tid, {**r_doppio, "id": "sub_vecchio", "creato": 1})
ver(doppi == ["sub_vecchio"] and team.leggi(tid)["abbonamento"]["id"] == "sub_doppio", "l'avviso di quello più vecchio non lo rimette")
TP._salva(tid, {**base_r, "id": ab_ora["id"], "team": tid, "stato": ab_ora["stato"], "creato": int(ab_ora.get("creato") or 0) + 20})
with team.serratura("monte" + tid):
    TP._leggi_monte(tid)["acquisti"] = {"pi_prova": {"crediti": 100, "tolti": 0}}
    TP._leggi_monte(tid)["extra"] += 100
prima = TP.stato("capo")["monte"]["extra"]
ver(TP._togli_rimborsati(tid, "pi_prova", 0.5) == 50 and TP._togli_rimborsati(tid, "pi_prova", 0.5) == 0
    and TP.stato("capo")["monte"]["extra"] == prima - 50, "rimborso a metà: tolti metà dei crediti, una volta sola")

# --- posto potenziato
team.imposta("capo", {"limite_persona": 0})
ver(not TP.potenziato("luca") and crediti._piano("luca") == "plus_team", "senza posto potenziato: Plus dalla scorta")
ver("non è nel Team" in errore(TP.potenzia("capo", "sconosciuto", True)), "solo a chi è nel Team")
ver("titolare" in errore(TP.potenzia("luca", "luca", True)), "lo dà solo chi paga")
ver("suo piano" in errore(TP.potenzia("capo", "anna", True)), "chi ha un suo piano non ne ha bisogno")
r = a(TP.potenzia("capo", "luca", True))
voce_pot = next(v for v in S.ogg[team.leggi(tid)["abbonamento"]["id"]]["items"]["data"] if v["price"]["metadata"]["tipo"] == "team_potenziato")
ver(r["fatto"] and voce_pot["quantity"] == 1 and voce_pot["price"]["unit_amount"] == TP.POTENZIATO, "posto potenziato: una voce in più su Stripe", r)
ver(team.leggi(tid)["abbonamento"]["potenziati"] == 1 and TP.potenziato("luca"), "Luca ha il posto potenziato")
ver(crediti._piano("luca") == "plus_potenziato" and TP.dal_monte("luca") == "" and "team" not in crediti._chi("luca"),
    "2,5 volte Plus tutto suo, senza toccare la scorta")
ver(crediti.CREDITI["plus_potenziato"]["settimana"] == crediti.CREDITI["plus"]["settimana"] * 2.5, "2,5 volte l'uso di Plus")
ver(piani.piano_di("luca") == "plus" and "plus_potenziato" not in crediti.stato("luca")["piani"], "per la persona resta Plus")
a(TP.potenzia("capo", "piero", True))
ver(voce_pot["quantity"] == 2 and TP.potenziato("piero"), "due posti potenziati")
r = a(TP.potenzia("capo", "luca", False))
ver(r["fatto"] and voce_pot["quantity"] == 1 and not TP.potenziato("luca") and TP.potenziato("piero"), "tolto a Luca: resta quello di Piero")
team.cambia(tid, lambda x: x["membri"].pop("piero"))  # Piero esce dal Team col posto potenziato
ver(TP.stato("capo")["potenziato"]["pagati"] == 1 and TP.stato("capo")["potenziato"]["scelti"] == [], "il posto di chi è uscito resta pagato e libero")
r = a(TP.potenzia("capo", "", False))
ver(r["fatto"], "togli i posti liberi", r)
ver(not any(v["price"]["metadata"]["tipo"] == "team_potenziato" for v in S.ogg[team.leggi(tid)["abbonamento"]["id"]]["items"]["data"])
    and team.leggi(tid)["abbonamento"]["potenziati"] == 0, "nessun posto potenziato: la voce sparisce da Stripe")

# La banca chiede una conferma: finche' non e' pagato il posto non vale, e Jack non dice che e' stato addebitato.
vero_stripe = pagamenti._stripe


async def in_sospeso(metodo, dove, *a_, **k):
    if metodo == "POST" and dove.startswith("/subscription_items"):
        return {}
    dato = await vero_stripe(metodo, dove, *a_, **k)
    return {**dato, "pending_update": {"expires_at": 1}} if dove.startswith("/subscriptions/") else dato


pagamenti._stripe = in_sospeso
r = a(TP.potenzia("capo", "luca", True))
pagamenti._stripe = vero_stripe
ver(r["fatto"] is False and "conferma" in r["testo"] and "addebitata" not in r["testo"] and not TP.potenziato("luca"), "posto non ancora pagato: detto com'è", r)
team.cambia(tid, lambda x: x.__setitem__("potenziati", []))

# Un posto vale per una persona alla settimana: spostarlo ogni giorno non da' a tutto il Team una settimana intera a testa.
for u in ("nina", "olga", "rino"):
    nuovo(u)
    team._aggiungi_membro(tid, u, "dipendente")
r = a(TP.potenzia("capo", "nina", True))  # questa settimana i due posti pagati li hanno gia' avuti Luca e Piero
ver(r["fatto"] and "parte da lunedì" in r["testo"] and "Nina" in r["testo"] and not TP.potenziato("nina") and crediti._piano("nina") == "plus_team",
    "il posto già usato da un altro questa settimana vale da lunedì", r)
r = a(TP.potenzia("capo", "luca", True))
ver("adesso" in r["testo"] and TP.potenziato("luca") and not TP.potenziato("nina"), "chi l'aveva già avuto lo riprende subito", r)
r = a(TP.potenzia("capo", "olga", True))
ver("Olga parte da lunedì" in r["testo"] and TP.potenziato("nina") and not TP.potenziato("olga"),
    "con un terzo posto pagato parte subito chi aspettava da prima", r)
vera_ora = crediti._ora
crediti._ora = lambda: vera_ora() + 7 * 86400
ver(TP.potenziato("nina") and TP.potenziato("luca") and TP.potenziato("olga"), "da lunedì vale anche per lei")
team._togli_membro(tid, "olga", "capo", "ha tolto Olga dal Team")
r = a(TP.potenzia("capo", "rino", True))
ver("parte da lunedì" in r["testo"] and not TP.potenziato("rino"), "il posto di chi è uscito dal Team in settimana non riparte da capo", r)
team._aggiungi_membro(tid, "olga", "dipendente")
crediti._ora = lambda: vera_ora() + 14 * 86400
ver(TP.potenziato("rino") and TP.potenziato("nina"), "e il lunedì dopo vale")
for u in ("rino", "nina", "luca"):
    a(TP.potenzia("capo", u, False))
ver(team.leggi(tid)["abbonamento"]["potenziati"] == 0 and not TP.potenziato("luca"), "tolti tutti: nessun posto resta acceso")
crediti._ora = vera_ora

# --- dal mese all'anno e ritorno (27/12/2026): l'anno costa 11 mesi, il ritorno vale a fine anno
ver(TP.prezzo(5, "anno") == 53900 and TP.prezzo_potenziato("anno") == 53900, "l'anno costa 11 mesi")
ver(TP._potenziato_del_prezzo({"currency": "eur", "unit_amount": 49000, "recurring": {"interval": "year"}, "metadata": {"tipo": "team_potenziato"}}) == "anno",
    "chi ha preso il posto potenziato a 490 € l'anno lo tiene")
a(TP.potenzia("capo", "luca", True))
r = a(TP.scegli("capo", 50, "anno"))
ab_t = lambda: team.leggi(tid)["abbonamento"]
sub_t = lambda: S.ogg[ab_t()["id"]]
ultima = [x for x in S.richieste if x[1].startswith("/subscriptions/") and x[0] == "POST"][-1][2]
ver(r["fatto"] and ab_t()["periodo"] == "anno" and ultima["billing_cycle_anchor"] == "now" and ultima["proration_behavior"] == "always_invoice"
    and "l'anno parte da oggi" in r["testo"] and {v["price"]["unit_amount"] for v in sub_t()["items"]["data"]} == {218900, 53900}, "Team dal mese all'anno, posti compresi", r)
prima = len([x for x in S.richieste if x[1].startswith("/subscriptions/") and x[0] == "POST"])
r = a(TP.scegli("capo", 50, "mese"))
ver(r["fatto"] and ab_t()["periodo"] == "anno" and ab_t()["programma"] and S.ogg[sub_t()["schedule"]]["poi"] == [(19900, 1), (4900, 1)]
    and prima == len([x for x in S.richieste if x[1].startswith("/subscriptions/") and x[0] == "POST"]), "Team dall'anno al mese: programmato, niente addebito adesso", r)
a(TP.potenzia("capo", "olga", True))
ver(S.ogg[sub_t()["schedule"]]["poi"] == [(19900, 1), (4900, 2)] and ab_t()["poi_persone"] == 50, "un posto in più: il ritorno al mese si riscrive coi posti nuovi")
r = a(TP.scegli("capo", 50, "anno"))
ver(r["fatto"] and not ab_t()["programma"] and "poi_persone" not in ab_t() and not sub_t()["schedule"], "ci ripensano: restano all'anno", r)
a(TP.scegli("capo", 50, "mese"))
a(TP.disdici("capo"))
ver(ab_t()["disdetto"] and not ab_t()["programma"], "disdetta: il programma sparisce")
a(TP.disdici("capo", riattiva=True))
for u in ("olga", "luca"):
    a(TP.potenzia("capo", u, False))

# --- rotte
from fastapi.testclient import TestClient
from app import auth, main
cl = TestClient(main.app)
cl.cookies.set(auth.COOKIE_NAME, auth.create_session_token("capo"))
ver(cl.get("/api/team/pagamento").json()["monte"]["settimana"] == TP.MONTE[50], "stato dalle API")
ver(cl.post("/api/team/pagamento", json={"azione": "scegli", "persone": 5}).status_code == 400, "errore leggibile dalle API")

# --- due abbonamenti insieme no (Lorenzo, 24/12): chi paga il Team non paga anche Plus, Pro o Max
for u in ("vera", "dino", "gilda"):
    nuovo(u)


def abbona(u, piano="plus"):
    """Un abbonamento personale vivo, come lo lascia Stripe."""
    a(pagamenti.scegli_piano(u, piano, consenso=True))
    s = [o for o in S.ogg.values() if o["id"].startswith("cs_")][-1]
    sub_ = S.abbonamento(s, "active")
    a(pagamenti._registra(u, sub_))
    return sub_


sub_vera = abbona("vera")
ver(piani._piano_proprio("vera") == "plus" and not piani.dal_team("vera"), "Vera paga Plus da sola")
ver(team.di("vera") is None and "team" not in crediti._chi("vera"), "Plus non dà nessun Team")
tv = team.crea("vera", "Studio Vera", "azienda", "caldaie")
ver(TP.stato("vera").get("piano_suo", {}).get("nome") == "Plus", "la pagina del Team sa che paga già Plus", TP.stato("vera").get("piano_suo"))
n = len(S.richieste)
ver("due abbonamenti insieme" in errore(TP.scegli("vera", 5, "mese", accetto=True)) and not any(m == "POST" for m, _p, _d in S.richieste[n:]),
    "senza la conferma il Team non si paga")
r = a(TP.scegli("vera", 5, "mese", accetto=True, lascia_piano=True))
ver(r.get("url") and not sub_vera["cancel_at_period_end"], "aperta la pagina di Stripe Plus è ancora lì: se non paga, non perde niente")
sess_v = [o for o in S.ogg.values() if o["id"].startswith("cs_")][-1]
sub_tv = S.abbonamento(sess_v, "active")
a(pagamenti.gestisci_evento({"type": "checkout.session.completed", "data": {"object": sess_v}}))
ver(TP.paga_team("vera") and sub_vera["cancel_at_period_end"], "pagato il Team, Plus non si rinnova più")
ver(piani._piano_proprio("vera") == "plus", "Plus già pagato resta fino alla fine del periodo")
ver("piano_suo" not in TP.stato("vera"), "e la pagina non lo chiede più")
ver("Paghi già Jack Team" in errore(pagamenti.scegli_piano("vera", "pro", consenso=True)), "chi paga il Team non prende un altro piano")
ver("Paghi già Jack Team" in errore(pagamenti.disdici("vera", riattiva=True)), "né riattiva quello di prima")
a(TP.disdici("vera"))
a(pagamenti.disdici("vera", riattiva=True))
ver(not sub_vera["cancel_at_period_end"], "disdetto il Team, può tornare al suo Plus")
ver("due abbonamenti insieme" in errore(TP.disdici("vera", riattiva=True)), "e allora il Team non si riattiva")
a(TP._registra(sub_tv))
ver(not sub_vera["cancel_at_period_end"], "un avviso di Stripe sul Team disdetto non tocca Plus")
# Chi e' invitato non paga il Team: il suo piano resta suo, e puo' prenderne uno.
team._aggiungi_membro(tv["id"], "dino", "dipendente")
ver(piani.dal_team("dino") and not TP.paga_team("dino"), "Dino ha le funzioni di Plus dal Team, senza pagarlo")
sub_dino = abbona("dino", "pro")
a(TP._registra(sub_tv))
ver(piani._piano_proprio("dino") == "pro" and not sub_dino["cancel_at_period_end"], "e il suo Pro non viene toccato")
# Max non apre niente del Team: ne' strumenti ne' istruzioni.
sub_gilda = abbona("gilda", "max")
from app import team_jack
ver(team_jack.per_jack("gilda") == "" and team_jack.esegui("team_documenti", {"azione": "elenco"}, "gilda") == "L'utente non è in un Team.",
    "con Max il Jack personale non ha fatture né moduli del Team")
ver("consiglio" in team_jack.per_jack("capo"), "nel Team Jack consiglia partendo dai numeri veri")

print(f"\n{conti['ok']} ok, {conti['fail']} falliti")
sys.exit(1 if conti["fail"] else 0)
