"""Correzioni del 20/12/2026 a Jack Team, ruoli e inviti (app/team.py, team_chat.py, team_tavoli.py,
team_resoconto.py): un dipendente non diventa titolare da solo, tra soci non si toglie chi ha creato il Team ne'
chi lo paga, chi si occupa solo del pagamento non legge chat, Tavoli e memoria e non cambia l'IBAN, il tetto degli
inviti non si aggira con «invita, annulla, invita», l'invito non si perde se il Team e' pieno.
Niente rete: archivio in memoria, notifiche e modello finti."""
import asyncio
import json
import os
import pathlib
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parent.parent
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test scriverebbe nel database vero.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="0", DATI_LOCALI_DIR=tempfile.mkdtemp(),
                  SECRET_KEY="k", RENDER_EXTERNAL_URL="", JACK_PERSONALE="", JACK_SFONDO="", PIANI_ASSEGNATI="",
                  OPENROUTER_API_KEY="", GROQ_API_KEY="", GOOGLE_API_KEY="", NVIDIA_NIM_API_KEY="", ANTHROPIC_API_KEY="",
                  CLOUDFLARE_API_TOKEN="", CLOUDFLARE_ACCOUNT_ID="", STRIPE_SECRET_KEY="", STRIPE_WEBHOOK_SECRET="",
                  RESEND_API_KEY="", BREVO_API_KEY="", SMTP_HOST="", SMTP_USER="", SMTP_PASSWORD="",
                  VAPID_PRIVATE_KEY_PEM="", VAPID_PUBLIC_KEY="", R2_ACCESS_KEY_ID="", R2_SECRET_ACCESS_KEY="")
sys.path.insert(0, str(RADICE))
from datetime import datetime, timedelta, timezone

from app import ai_router, config, preferenze, push, team, team_chat as C, team_pagamenti, team_resoconto as R
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702
from app import team_tavoli as V, users

assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"

conti = {"ok": 0, "fail": 0}


def ver(c, m, extra=""):
    conti["ok" if c else "fail"] += 1
    print("OK  " if c else "FAIL", m, "" if c else extra)


def errore(f, *a, **k):
    try:
        f(*a, **k)
    except ValueError as exc:
        return str(exc)
    return ""


notifiche, domande = [], []
push.manda = lambda u, ti, co, url="/", extra=None: notifiche.append((u, co)) or 1


async def finto(messaggi, riservata=False):
    domande.append(messaggi)
    if "SOLO come JSON" in messaggi[0]["content"]:
        return json.dumps({"riassunto": "Si puo' fare.", "proposte": [{"titolo": "Apriamo il sabato", "pro": ["clienti"], "contro": ["costi"]}],
                           "da_decidere": [], "compiti": []})
    return "Io direi di provare."


ai_router.chiamata_di_servizio = finto


def persone(*nomi):
    for u in nomi:
        users.registra(u, f"{u}@esempio.it", "password123", confermata=True)


def passato(giorni=1):
    return (datetime.now(timezone.utc) - timedelta(days=giorni)).isoformat()


def iban_finto(conto: str) -> str:
    corpo = "X0542811101" + conto
    numero = int("".join(str(int(c, 36)) for c in corpo + "IT00"))
    return f"IT{98 - numero % 97:02d}{corpo}"


IBAN_1, IBAN_2 = iban_finto("000000123456"), iban_finto("000000654321")
ver(team.iban_valido(IBAN_1) and team.iban_valido(IBAN_2) and IBAN_1 != IBAN_2, "due IBAN di prova validi")

# ================================================================ 1. il titolare elimina l'account: chi decide dopo
persone("capo1", "dip1", "dip2", "capo2", "amm_dopo", "amm_prima", "dip3")
solo_dip = team.crea("capo1", "Rossi Impianti", "azienda", "caldaie", {"iban": IBAN_1})
team._aggiungi_membro(solo_dip["id"], "dip1", "dipendente")
team._aggiungi_membro(solo_dip["id"], "dip2", "dipendente")
asyncio.run(team_pagamenti.account_eliminato("capo1"))
t = team.leggi(solo_dip["id"])
ver("capo1" not in t["membri"] and team.ruolo(t, "dip1") == "dipendente" and team.ruolo(t, "dip2") == "dipendente",
    "restano solo dipendenti: nessuno diventa titolare da solo", t["membri"])
v = team.vista("dip1")
ver(v.get("senza_capo") is True, "la pagina sa che il Team non ha più chi decide")
ver("azienda" not in v and "registro" not in v and "abbonamento" not in v and not v["io"]["gestisce"] and not v["io"]["soldi"],
    "il dipendente continua a non vedere dati dell'azienda, registro e pagamento")
ver(not any(m["id"] == "fatture" for m in v["moduli"]), "e nemmeno le fatture", [m["id"] for m in v["moduli"]])
ver(errore(team.cambia_azienda, "dip1", {"iban": IBAN_2}) != "" and team.leggi(solo_dip["id"])["azienda"]["iban"] == IBAN_1,
    "non può cambiare l'IBAN dove arrivano i soldi")
ver(errore(team.imposta, "dip1", {"nome": "Mio"}) != "" and errore(team.togli_persona, "dip1", "dip2") != "",
    "non cambia le impostazioni e non toglie persone")
ver(errore(team.esci, "dip2") == "" and team.di("dip2") is None, "da un Team senza chi decide si può uscire")
ver("ultima persona" in errore(team.esci, "dip1") and team.di("dip1") is not None,
    "l'ultima persona non esce: il Team non resta vuoto con dentro i dati", errore(team.esci, "dip1"))

con_amm = team.crea("capo2", "Bianchi Caldaie", "azienda", "caldaie")
for u, r in (("amm_dopo", "amministratore"), ("amm_prima", "amministratore"), ("dip3", "dipendente")):
    team._aggiungi_membro(con_amm["id"], u, r)


def date_di_ingresso(x):
    x["membri"]["dip3"]["entrato"] = "2026-01-01T08:00:00+00:00"       # il dipendente e' li' da piu' tempo di tutti
    x["membri"]["amm_prima"]["entrato"] = "2026-02-01T08:00:00+00:00"
    x["membri"]["amm_dopo"]["entrato"] = "2026-03-01T08:00:00+00:00"


team.cambia(con_amm["id"], date_di_ingresso)
asyncio.run(team_pagamenti.account_eliminato("capo2"))
t = team.leggi(con_amm["id"])
ver(team.ruolo(t, "amm_prima") == "titolare" and team.ruolo(t, "amm_dopo") == "amministratore" and team.ruolo(t, "dip3") == "dipendente",
    "con degli amministratori: titolare diventa quello entrato per primo, mai il dipendente", t["membri"])
ver(t["pagante"] == "amm_prima" and team.vista("dip3").get("senza_capo") is False, "e il Team ha di nuovo chi decide")
ver(any("ora è titolare" in r["cosa"] for r in t["registro"]), "la nomina resta scritta nel registro")
ver(team.nomina_capo_se_manca(t) == "", "se il titolare c'è già non si nomina nessuno")

persone("socio_solo", "comm0")
solo_pagante = team.crea("socio_solo", "Studio Uno", "soci", "commercialisti")
team._aggiungi_membro(solo_pagante["id"], "comm0", "pagante")
ver("senza soci" in errore(team.esci, "socio_solo"), "l'ultimo socio non esce dal Team (come prima)")
asyncio.run(team_pagamenti.account_eliminato("socio_solo"))
t = team.leggi(solo_pagante["id"])
ver(team.ruolo(t, "comm0") == "pagante" and team.vista("comm0").get("senza_capo") is True,
    "tra soci: chi si occupa solo del pagamento non diventa socio da solo", t["membri"])

# ================================================================ 2. tra soci: chi ha creato il Team e chi lo paga
persone("fondatore", "socio2", "socio3", "socio4")
soci = team.crea("fondatore", "Studio Rossi", "soci", "commercialisti")
for u in ("socio2", "socio3", "socio4"):
    team._aggiungi_membro(soci["id"], u, "socio")
ver("non può essere tolto" in errore(team.togli_persona, "socio2", "fondatore") and team.di("fondatore") is not None,
    "un socio non toglie chi ha creato il Team", errore(team.togli_persona, "socio2", "fondatore"))
vista2 = {m["id"]: m for m in team.vista("socio2")["membri"]}
ver(vista2["fondatore"]["si_toglie"] is False and vista2["socio3"]["si_toglie"] is True and vista2["socio2"]["si_toglie"] is False,
    "nella pagina il tasto «Togli» non c'è per chi ha creato il Team")
team.cambia(soci["id"], lambda x: x.update(abbonamento={"id": "sub_1", "stato": "active", "persone": 10},
                                           condizioni=[{"chi": "socio2", "quando": passato(40)}, {"chi": "socio3", "quando": passato(30)}]))
ver("non può essere tolto" in errore(team.togli_persona, "socio2", "socio3") and "non può essere tolto" in errore(team.togli_persona, "fondatore", "socio3"),
    "né chi ha pagato l'abbonamento in corso (nemmeno chi ha creato il Team)")
ver({m["id"]: m["si_toglie"] for m in team.vista("fondatore")["membri"]} == {"fondatore": False, "socio2": True, "socio3": False, "socio4": True},
    "«Togli» resta solo per gli altri soci", [(m["id"], m["si_toglie"]) for m in team.vista("fondatore")["membri"]])
team.cambia(soci["id"], lambda x: x["abbonamento"].update(stato="canceled"))
ver(team._protetto_tra_soci(team.leggi(soci["id"]), "socio", "socio3") is False, "abbonamento chiuso: non è più «chi paga»")
team.cambia(soci["id"], lambda x: x.update(pagante="socio4", abbonamento=None))
ver("non può essere tolto" in errore(team.togli_persona, "fondatore", "socio4"), "protetto anche chi è segnato per i pagamenti")
team.cambia(soci["id"], lambda x: x.update(pagante="fondatore"))
ver(errore(team.togli_persona, "socio2", "socio4") == "" and team.di("socio4") is None, "un socio qualunque si toglie come prima")
ver(errore(team.esci, "fondatore") == "" and team.di("fondatore") is None, "chi ha creato il Team può sempre uscire da sé")

persone("capo3", "amm3")
az = team.crea("capo3", "Verdi srl", "azienda", "caldaie")
team._aggiungi_membro(az["id"], "amm3", "amministratore")
team.cambia(az["id"], lambda x: x.update(abbonamento={"id": "sub_2", "stato": "active", "persone": 10}, condizioni=[{"chi": "amm3"}]))
ver(errore(team.togli_persona, "capo3", "amm3") == "", "in azienda il titolare toglie chiunque: la regola vale solo tra soci")

# ================================================================ 3. chi si occupa solo del pagamento
persone("anna", "bruno", "comm")
studio = team.crea("anna", "Studio Verdi", "soci", "commercialisti", {"iban": IBAN_1})
team._aggiungi_membro(studio["id"], "bruno", "socio")
team._aggiungi_membro(studio["id"], "comm", "pagante")
tid = studio["id"]

# --- IBAN e dati dell'azienda
ver("IBAN" in errore(team.cambia_azienda, "comm", {"iban": IBAN_2}) and team.leggi(tid)["azienda"]["iban"] == IBAN_1,
    "chi paga e basta non cambia l'IBAN", errore(team.cambia_azienda, "comm", {"iban": IBAN_2}))
ver(errore(team.cambia_azienda, "comm", {"indirizzo": "Via Roma 1", "iban": IBAN_1}) == "" and team.leggi(tid)["azienda"]["indirizzo"] == "Via Roma 1",
    "gli altri dati per la fattura li cambia ancora")
ver(errore(team.cambia_azienda, "bruno", {"iban": IBAN_2}) == "" and team.leggi(tid)["azienda"]["iban"] == IBAN_2,
    "un socio l'IBAN lo cambia")
vc = team.vista("comm")
ver("azienda" in vc and "abbonamento" in vc and vc["io"]["soldi"], "pagamento e dati dell'azienda li vede: è il suo lavoro")

# --- memoria del Team
team.ricorda("anna", "Il sabato chiudiamo alle 13")
ver(vc["moduli"] == [] and team.vista("comm")["memoria"] == [] and len(team.vista("anna")["memoria"]) == 1,
    "la memoria del Team non gli arriva")
ver("sabato" not in team.per_jack("comm") and "sabato" in team.per_jack("anna"), "e nemmeno al suo Jack")

# --- chat
notifiche.clear()
C.manda("anna", "tutti", "Ciao a tutti, @comm e @bruno guardate i conti")
ver(C.elenco("comm") == {"conversazioni": [], "puo_creare_gruppi": False, "jack_in_privato": False, "persone": []}, "non ha chat né persone a cui scrivere", C.elenco("comm"))
ver("non trovata" in errore(C.leggi, "comm", "tutti") and "non trovata" in errore(C.leggi, "comm", "bacheca"),
    "non legge «Tutto il Team» né la bacheca")
ver(errore(C.manda, "comm", "tutti", "ci sono anch'io") != "", "e non ci scrive")
ver(C.non_letti("comm") == 0 and C.cerca("comm", "conti") == [], "niente non letti, niente ricerca")
ver(errore(C.apri_a_due, "comm", "anna") != "" and errore(C.apri_a_due, "anna", "comm") != "", "niente chat a due, in nessun verso")
g = C.crea_gruppo("anna", "Conti", ["bruno", "comm"])
ver([m["id"] for m in g["membri"]] == ["anna", "bruno"], "nei gruppi non entra", g["membri"])
ver([m["id"] for m in C.cambia_gruppo("anna", g["id"], persone=["bruno", "comm"])["membri"]] == ["anna", "bruno"], "nemmeno cambiando il gruppo")
ver([p["id"] for p in C.elenco("anna")["persone"]] == ["bruno"], "gli altri non lo trovano tra le persone a cui scrivere")
ver(any(u == "bruno" for u, _ in notifiche) and not any(u == "comm" for u, _ in notifiche),
    "le notifiche della chat arrivano ai soci, non a lui (nemmeno se lo si chiama con @)", notifiche)
quante = len(domande)
ver(asyncio.run(C.cosa_mi_sono_perso("comm")).startswith("Niente di nuovo") and len(domande) == quante,
    "«Cosa mi sono perso» per lui è vuoto, senza chiamare l'AI")

# --- bacheca: con lui nel Team prima non ci arrivava più niente (contava come uno che non vede nessun modulo)
evento = {"modulo": "clienti", "testo": "Nuovo cliente: Verdi"}
ver(C.testo_evento(team.leggi(tid), "anna", evento) == "Nuovo cliente: Verdi", "la bacheca funziona anche con lui nel Team")
C._alla_bacheca(team.leggi(tid), "anna", evento)
C._alla_bacheca(team.leggi(tid), "comm", {"modulo": "clienti", "testo": "Evento partito da lui"})
bacheca = [m["testo"] for m in C.leggi("bruno", "bacheca")["messaggi"]]
ver(bacheca[-2:] == ["Nuovo cliente: Verdi", "Evento partito da lui"], "e Jack ci scrive", bacheca)

# --- Tavoli
ver([p["id"] for p in V.elenco("anna")["persone"]] == ["bruno"], "ai Tavoli non si può scegliere")
tav = V.apri("anna", "Apriamo lo studio anche il sabato mattina?", ["bruno", "comm"], giri=1)
ver(tav["partecipanti"] == ["anna", "bruno"], "anche chiedendolo, al Tavolo non siede", tav["partecipanti"])
asyncio.run(V.esegui_giri(tid, tav["id"]))


def tavolo_di_prima(dati):
    """Un Tavolo aperto prima di questa regola, con lui tra i partecipanti."""
    x = next(x for x in dati["tavoli"] if x["id"] == tav["id"])
    x["partecipanti"].append("comm")
    return dati


with team.serratura(tid):
    V._scrivi(tid, tavolo_di_prima(V._leggi(tid)))
ver("non trovato" in errore(V.leggi, "comm", tav["id"]) and "non trovato" in errore(V.verbale, "comm", tav["id"])
    and "non trovato" in errore(V.vota, "comm", tav["id"], 0), "un Tavolo di prima non lo legge più e non ci vota")
ver(V.elenco("comm")["tavoli"] == [] and V.elenco("comm")["puo_aprire"] is False, "e non lo trova nell'elenco")
notifiche.clear()
V.vota("anna", tav["id"], 0)
deciso = V.vota("bruno", tav["id"], 0)
ver(deciso["stato"] == "deciso", "il Tavolo si decide tra i soci", deciso["stato"])
ver(any(u == "anna" for u, _ in notifiche) and not any(u == "comm" for u, _ in notifiche),
    "l'avviso della decisione non arriva a lui", notifiche)

# --- in un Tavolo di prima ancora in discussione non parla più il suo Jack, né quello di chi è uscito dal Team
tav2 = V.apri("anna", "Cambiamo il programma delle parcelle dello studio?", ["bruno"], giri=1)
with team.serratura(tid):
    dati_tavoli = V._leggi(tid)
    next(x for x in dati_tavoli["tavoli"] if x["id"] == tav2["id"])["partecipanti"] += ["comm", "uscito_dal_team"]
    V._scrivi(tid, dati_tavoli)
domande.clear()
asyncio.run(V.esegui_giri(tid, tav2["id"]))
voci2 = V.leggi("anna", tav2["id"])["giri"][0]["voci"]
ver([x["di"] for x in voci2] == ["anna", "bruno"] and len(domande) == 3,
    "parlano solo i Jack di chi è nel Team e può stare al Tavolo (nessuna chiamata all'AI per gli altri)", ([x["di"] for x in voci2], len(domande)))

# --- resoconto del mese: i numeri sì, di cosa si è discusso no
mese = R._giorno_italiano(deciso["decisione"]["quando"]).strftime("%Y-%m")
ra, rc = R.resoconto("anna", mese), R.resoconto("comm", mese)
ver(ra["tavoli"]["decisi"] == 1 and ra["tavoli"]["titoli"] == ["Apriamo lo studio anche il sabato mattina?"], "chi gestisce legge di cosa si è deciso")
ver(rc["tavoli"]["decisi"] == 1 and rc["tavoli"]["titoli"] == [], "lui vede quanti Tavoli, non di cosa parlavano", rc["tavoli"])


def nello_zip(username):
    import io
    import zipfile
    return zipfile.ZipFile(io.BytesIO(R.esporta(username)[1])).namelist()


ver(any(n.startswith("Chat/") for n in nello_zip("anna")) and any(n.startswith("Tavoli/") for n in nello_zip("anna")),
    "l'esportazione di un socio ha le chat e i verbali dei suoi Tavoli", nello_zip("anna"))
ver(not any(n.startswith(("Chat/", "Tavoli/")) for n in nello_zip("comm")) and "LEGGIMI.txt" in nello_zip("comm"),
    "la sua no: né chat né Tavoli (nemmeno quello di prima)", nello_zip("comm"))

# ================================================================ 4. inviti: il tetto non si aggira
persone("tit", "gia_dentro")
ditta = team.crea("tit", "Neri Ricambi", "azienda", "ricambi")
did = ditta["id"]
mandate = 0
for giro in range(team.INVITI_PER_INDIRIZZO):
    inv = team.invita("tit", "preso.di.mira@esempio.it", "dipendente")
    mandate += bool(inv["manda_email"])
    team.annulla_invito("tit", inv["id"])
ver(mandate == team.INVITI_PER_INDIRIZZO, "i primi inviti a un indirizzo partono")
ver("più volte" in errore(team.invita, "tit", "preso.di.mira@esempio.it", "dipendente"),
    "«invita, annulla, invita»: dopo 3 email allo stesso indirizzo basta", errore(team.invita, "tit", "preso.di.mira@esempio.it", "dipendente"))
ver(team.leggi(did).get("inviti") == [] and len(team.leggi(did)["inviti_mandati"]) == team.INVITI_PER_INDIRIZZO,
    "annullare non cancella il conto delle email mandate")
ver(not any("@" in json.dumps(m) for m in team.leggi(did)["inviti_mandati"]), "nel conto c'è un'impronta, non l'indirizzo")

def invito_di_due_giorni_fa(x):
    for i in x["inviti"]:
        i["quando"] = passato(2)


primo = team.invita("tit", "collega@esempio.it", "dipendente")
ver(team.invita("tit", "collega@esempio.it", "dipendente")["manda_email"] is False, "lo stesso invito rifatto subito non manda un'altra email")
team.cambia(did, invito_di_due_giorni_fa)
secondo = team.invita("tit", "collega@esempio.it", "amministratore")
ver(secondo["id"] == primo["id"] and secondo["ruolo"] == "amministratore" and secondo["manda_email"] is True,
    "rifatto dopo più di un giorno: l'email riparte (come prima)", secondo)
team.cambia(did, invito_di_due_giorni_fa)
team.cambia(did, lambda x: x["inviti_mandati"].append(
    {"q": datetime.now(timezone.utc).isoformat(timespec="seconds"), "e": team._impronta("collega@esempio.it")}))
terzo = team.invita("tit", "collega@esempio.it", "dipendente")
ver(terzo["id"] == primo["id"] and terzo["ruolo"] == "dipendente" and terzo["manda_email"] is False,
    "raggiunto il tetto per quell'indirizzo, l'invito che c'è già si aggiorna (ruolo) ma senza un'altra email", terzo)

team.cambia(did, lambda x: x.update(inviti=[], inviti_mandati=[]))
vero_tetto = team.INVITI_AL_GIORNO
team.INVITI_AL_GIORNO = 4
for i in range(4):
    team.annulla_invito("tit", team.invita("tit", f"persona{i}@esempio.it", "dipendente")["id"])
ver("riprova domani" in errore(team.invita, "tit", "persona99@esempio.it", "dipendente"),
    "il tetto del giorno conta anche gli inviti annullati", errore(team.invita, "tit", "persona99@esempio.it", "dipendente"))
team.cambia(did, lambda x: x.__setitem__("inviti_mandati", [{**m, "q": passato(2)} for m in x["inviti_mandati"]]))
ver(errore(team.invita, "tit", "persona99@esempio.it", "dipendente") == "", "il giorno dopo si invita di nuovo")
team.INVITI_AL_GIORNO = vero_tetto
team.cambia(did, lambda x: x.__setitem__("inviti_mandati", [{"q": passato(8), "e": team._impronta("vecchio@esempio.it")}] * 5))
ver(errore(team.invita, "tit", "vecchio@esempio.it", "dipendente") == "" and len(team.leggi(did)["inviti_mandati"]) == 1,
    "le email di più di 7 giorni fa non contano più (e il conto non cresce all'infinito)")

team.cambia(did, lambda x: x.__setitem__("prova_fino", passato()))
ver("fermo" in errore(team.invita, "tit", "nuovo.a.team.fermo@esempio.it", "dipendente"), "a Team fermo non si invita")
team.cambia(did, lambda x: x.__setitem__("prova_fino", (datetime.now(timezone.utc) + timedelta(days=5)).isoformat()))

# ================================================================ 5. rispondere a un invito
persone("nuovo", "altro", "tardi", "corsa", "cambio")
team.cambia(did, lambda x: x.update(inviti=[], inviti_mandati=[], abbonamento={"persone": 2}))
inv = team.invita("tit", "nuovo@esempio.it", "dipendente")
team._aggiungi_membro(did, "altro", "dipendente")  # intanto il Team si riempie (fascia da 2)
msg = errore(team.rispondi_invito, "nuovo", did, inv["id"], True)
ver("pieno" in msg and "resta valido" in msg, "Team pieno: lo dice, e dice che l'invito resta", msg)
ver([i["id"] for i in team.inviti_per("nuovo")] == [inv["id"]] and team.di("nuovo") is None
    and not preferenze.interni("nuovo").get("_team"), "l'invito non si perde e la persona non resta a metà")
team.cambia(did, lambda x: x.__setitem__("abbonamento", {"persone": 10}))
ver(errore(team.rispondi_invito, "nuovo", did, inv["id"], True) == "" and team.ruolo(team.di("nuovo"), "nuovo") == "dipendente",
    "passati alla fascia più grande, lo stesso invito funziona")
ver(team.inviti_per("nuovo") == [] and not team.leggi(did)["inviti"], "e dopo l'ingresso l'invito sparisce")

inv = team.invita("tit", "tardi@esempio.it", "dipendente")
team.annulla_invito("tit", inv["id"])
ver("non c'è più" in errore(team.rispondi_invito, "tardi", did, inv["id"], True) and team.di("tardi") is None,
    "un invito annullato non fa entrare")

# L'invito cambia tra quando lo si legge e quando si entra (due richieste insieme): vale quello che c'e' in quel momento.
vero_di = team.di
inv = team.invita("tit", "corsa@esempio.it", "dipendente")


def di_mentre_annullano(u):
    if u == "corsa":
        team.cambia(did, lambda x: x.__setitem__("inviti", [i for i in x["inviti"] if i["id"] != inv["id"]]))
    return vero_di(u)


team.di = di_mentre_annullano
msg = errore(team.rispondi_invito, "corsa", did, inv["id"], True)
team.di = vero_di
ver("non c'è più" in msg and "corsa" not in team.leggi(did)["membri"] and team.di("corsa") is None,
    "invito annullato un attimo prima dell'ingresso: non si entra", msg)

inv2 = team.invita("tit", "cambio@esempio.it", "amministratore")


def di_mentre_cambiano(u):
    if u == "cambio":
        team.cambia(did, lambda x: [i.__setitem__("ruolo", "dipendente") for i in x["inviti"] if i["id"] == inv2["id"]] and None)
    return vero_di(u)


team.di = di_mentre_cambiano
msg = errore(team.rispondi_invito, "cambio", did, inv2["id"], True)
team.di = vero_di
ver(msg == "" and team.ruolo(team.leggi(did), "cambio") == "dipendente",
    "ruolo dell'invito cambiato un attimo prima: si entra col ruolo di adesso, non con quello vecchio", (msg, team.leggi(did)["membri"].get("cambio")))
inv3 = team.invita("tit", "gia_dentro@esempio.it", "dipendente")
ver(errore(team.rispondi_invito, "gia_dentro", did, inv3["id"], False) == "" and team.di("gia_dentro") is None
    and not team.leggi(did)["inviti"], "«No, grazie» toglie l'invito senza entrare")

print(f"\n{conti['ok']} ok, {conti['fail']} falliti")
sys.exit(1 if conti["fail"] else 0)
