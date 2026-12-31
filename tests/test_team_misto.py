"""Jack Team, «Soci con dipendenti» (app/team.py, tipo «misto»): i soci sono alla pari e votano, i dipendenti non vedono mai le
cose dei soci; si passa da un tipo all'altro senza perdere persone, dati e abbonamento; chi usa la scorta non ha il limite delle ore.
Modello finto: nessuna quota vera."""
import asyncio
import json
import os
import pathlib
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parent.parent
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="0", DATI_LOCALI_DIR=tempfile.mkdtemp(), SECRET_KEY="k", OPENROUTER_API_KEY="",
                  ANTHROPIC_API_KEY="", JACK_PERSONALE="", JACK_SFONDO="", PIANI_ASSEGNATI="")
sys.path.insert(0, str(RADICE))
from app import ai_router, config, crediti, piani, preferenze, push, team, team_catalogo, team_chat, team_consigli, team_pagamenti as TP, team_tavoli as V, users
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702

assert not config.SUPABASE_URL
ok = True


def ver(c, m, *extra):
    global ok
    ok = ok and bool(c)
    print("OK  " if c else "FAIL", m, *(() if c else extra))


def errore(f, *a, **k):
    try:
        f(*a, **k)
    except ValueError as exc:
        return str(exc)
    return ""


notifiche = []
push.manda = lambda u, ti, co, url="/", extra=None: notifiche.append((u, co)) or 1


async def finto(messaggi, riservata=False):
    if "SOLO come JSON" in messaggi[0]["content"]:
        return json.dumps({"riassunto": "Due strade.", "proposte": [{"titolo": "Nuovo", "pro": [], "contro": []}, {"titolo": "Usato", "pro": [], "contro": []}],
                           "da_decidere": [], "compiti": []})
    return "Guarderei i costi."


ai_router.chiamata_di_servizio = finto
for u in ("sara", "sergio", "ammi", "dina", "dario", "paga", "nuovo", "tito", "vice", "solo", "ugo"):
    users.registra(u, f"{u}@esempio.it", "password-123", confermata=True)

# ------------------------------------------------------------------ 1. i ruoli
MODULI = list(team_catalogo.MODULI)
t = team.crea("sara", "Bar Verdolini", "misto", "bar", moduli=MODULI)
tid = t["id"]
for u, r in (("sergio", "socio"), ("ammi", "amministratore"), ("dina", "dipendente"), ("dario", "dipendente"), ("paga", "pagante")):
    team._aggiungi_membro(tid, u, r)
ver(team.ruolo(team.leggi(tid), "sara") == "socio" and "Ruolo sconosciuto" in errore(team._aggiungi_membro, tid, "nuovo", "titolare"), "chi crea e' socio, il titolare non c'e'")
v = {u: team.vista(u) for u in ("sara", "sergio", "ammi", "dina", "paga")}
ver(v["sara"]["io"]["invita"] == ["socio", "amministratore", "dipendente", "pagante"] == v["sergio"]["io"]["invita"], "i soci invitano chiunque, alla pari", v["sara"]["io"])
ver(v["ammi"]["io"]["invita"] == ["dipendente"] and v["dina"]["io"]["invita"] == [] == v["paga"]["io"]["invita"], "l'amministratore solo dipendenti, gli altri nessuno")
ver(all(v[u]["io"]["soldi"] and v[u]["io"]["da_i_permessi"] and v[u]["io"]["decide"] for u in ("sara", "sergio")), "tutti i soci vedono i soldi e danno i permessi")
ver(not any(v[u]["io"]["da_i_permessi"] or v[u]["io"]["decide"] for u in ("ammi", "dina", "paga")) and not v["ammi"]["io"]["soldi"], "gli altri no")

# ------------------------------------------------------------------ 2. un dipendente non vede mai le cose dei soci
RISERVATE = {"azienda", "impostazioni", "abbonamento", "registro", "tutti_i_moduli", "inviti"}
ver(not RISERVATE & set(v["dina"]) and not any("permessi" in m for m in v["dina"]["membri"]) and not any("permessi" in m for m in v["ammi"]["membri"]), "la pagina del dipendente non le contiene", set(v["dina"]))
ver("abbonamento" in v["sergio"] and "abbonamento" not in v["ammi"], "l'abbonamento lo vedono i soci, non l'amministratore")
az = team.crea("tito", "Officina Verdolini", "azienda", "bar", moduli=MODULI)
team._aggiungi_membro(az["id"], "vice", "amministratore")
team._aggiungi_membro(az["id"], "solo", "dipendente")
ver([team.livello(team.leggi(tid), "dina", m) for m in MODULI] == [team.livello(team.leggi(az["id"]), "solo", m) for m in MODULI], "in ogni modulo ha gli stessi permessi che in un'azienda")
ver(all(team.livello(team.leggi(tid), "dina", m) == "niente" for m in ("conti", "da_pagare")), "conti e cose da pagare: niente")
ver([team_consigli.puo(team.leggi(tid), u) for u in ("sara", "sergio", "ammi", "dina", "paga")] == [True, True, False, False, False], "i consigli solo ai soci")
ver("soci con dipendenti" in team.per_jack("dina") and "Conti (" not in team.per_jack("dina"), "il suo Jack non sa dei conti", team.per_jack("dina"))
ver(team.livello_minimo(team.leggi(tid), ["sara", "dina"], "conti") == "niente", "in una chat con un dipendente vale il permesso piu' basso")
ver("gestisce il Team" in errore(team_chat.crea_gruppo, "dina", "Turni", ["dario"]), "i gruppi li apre chi gestisce")

# ------------------------------------------------------------------ 3. chi cambia ruoli e permessi
team.cambia_permesso("sergio", "dina", "conti", "usa")
ver(team.livello(team.leggi(tid), "dina", "conti") == "usa", "ogni socio cambia i permessi di un dipendente")
for u in ("ammi", "dina", "paga"):
    ver("Solo il titolare o un socio" in errore(team.cambia_permesso, u, "dario", "conti", "usa") and "Solo il titolare o un socio" in errore(team.cambia_ruolo, u, "dario", "socio"), f"{u} non da' permessi ne' ruoli")
ver("non valido" in errore(team.cambia_ruolo, "sara", "sergio", "dipendente") and "non valido" in errore(team.cambia_ruolo, "sara", "paga", "socio"), "un socio non fa scendere un altro socio")
ver("non valido" in errore(team.cambia_ruolo, "tito", "solo", "socio"), "in un'azienda non si diventa soci")
ver("lo scelgono i soci" in errore(team.imposta, "ammi", {"voto": "tutti"}) and not errore(team.imposta, "ammi", {"voto": "maggioranza", "dipendenti_aprono_tavoli": True}), "come si vota lo scelgono i soci")
ver("solo il titolare o un socio" in errore(team.cambia_azienda, "ammi", {"iban": "IT60X0542811101000000123456"}), "l'IBAN non lo cambia l'amministratore")
ver("da un altro socio" in errore(team.togli_persona, "sergio", "sara") and "Non puoi togliere" in errore(team.togli_persona, "ammi", "sergio"), "chi ha creato il Team non si toglie; l'amministratore non toglie soci")

# ------------------------------------------------------------------ 4. i Tavoli: votano solo i soci, e ci sono tutti
async def tavolo(chi, con):
    x = V.apri(chi, "Compriamo la macchina del caffè nuova?", con, 1)
    for _ in range(200):
        if V.leggi_stato(tid, x["id"]) != "discussione":
            break
        await asyncio.sleep(0.02)
    return x["id"]

V.leggi_stato = lambda i, vid: next(x for x in V._leggi(i)["tavoli"] if x["id"] == vid)["stato"]


async def tavoli():
    V.ricorda_ciclo()
    vid = await tavolo("sara", ["dina"])
    x = next(x for x in V._leggi(tid)["tavoli"] if x["id"] == vid)
    ver("sergio" in x["partecipanti"] and V.vista(t, x, "sara")["modo"] == "voto" and set(V._chi_decide(team.leggi(tid), x)) == {"sara", "sergio"}, "un socio e un dipendente: arriva anche l'altro socio", x["partecipanti"])
    V.vota("dina", vid, 0)
    V.vota("sara", vid, 1)
    x = next(x for x in V._leggi(tid)["tavoli"] if x["id"] == vid)
    ver(x["stato"] == "sintesi" and "dina" not in x["voti"] and "dina" in x["pareri"], "il dipendente da' un parere, e un socio solo non decide", x["voti"], x["pareri"])
    ver("Tra soci si vota" in errore(V.decidi, "sara", vid, 0), "nessuno decide da solo")
    fine = V.vota("sergio", vid, 1)
    ver(fine["stato"] == "deciso" and fine["decisione"]["titolo"] == "Usato", "col voto di tutti e due e' deciso", fine["decisione"])
    vid = await tavolo("dina", ["dario"])
    x = next(x for x in V._leggi(tid)["tavoli"] if x["id"] == vid)
    ver({"sara", "sergio"} <= set(x["partecipanti"]) and set(V._chi_decide(team.leggi(tid), x)) == {"sara", "sergio"}, "aperto da un dipendente: decidono i soci, mai lui")
asyncio.run(tavoli())
ver({p["id"] for p in V.elenco("ammi")["persone"] if p.get("sempre")} == {"sara", "sergio"}, "chi apre un Tavolo vede che i soci ci sono sempre")

# ------------------------------------------------------------------ 5. diventare soci, e il Team senza soci
notifiche.clear()
team.cambia_ruolo("sara", "dina", "socio")
ver(team.ruolo(team.leggi(tid), "dina") == "socio" and [u for u, _ in notifiche] == ["sergio"], "gli altri soci sanno che c'e' un socio in piu'", notifiche)
ver(team.vista("dina")["io"]["soldi"] and team.livello(team.leggi(tid), "dina", "conti") == "gestisce", "e da socia vede tutto")
team.esci("dina"); team.esci("sergio")
ver("senza soci" in errore(team.esci, "sara"), "l'ultimo socio non puo' uscire")
senza = json.loads(json.dumps(team.leggi(tid))); del senza["membri"]["sara"]
ver(team.nomina_capo_se_manca(senza) == "ammi" and senza["membri"]["ammi"]["ruolo"] == "socio" and senza["membri"]["dario"]["ruolo"] == "dipendente", "se l'ultimo socio elimina l'account subentra l'amministratore, mai un dipendente")

# ------------------------------------------------------------------ 6. da un tipo all'altro, senza perdere niente
FINE = "2099-01-20T00:00:00+00:00"
team.cambia(az["id"], lambda x: x.update(abbonamento={"id": "sub_1", "chi": "tito", "stato": "active", "persone": 5, "periodo": "mese", "fine": FINE, "piano": "plus"}, prova_fino="2000-01-01T00:00:00+00:00"))
prima = team.leggi(az["id"])
for u in ("vice", "solo"):
    ver("solo il titolare o un socio" in errore(team.cambia_tipo, u, "misto"), f"{u} non cambia il tipo")
ver("non si può fare" in errore(team.cambia_tipo, "tito", "soci") and "non si può fare" in errore(team.cambia_tipo, "tito", "boh"), "da azienda a soli soci no")
team.cambia_tipo("tito", "misto")
dopo = team.leggi(az["id"])
ver({u: i["ruolo"] for u, i in dopo["membri"].items()} == {"tito": "socio", "vice": "amministratore", "solo": "dipendente"}, "il titolare diventa socio, gli altri restano", dopo["membri"])
ver(all(dopo[k] == prima[k] for k in ("abbonamento", "moduli", "azienda", "creato_da", "pagante", "impostazioni")) and team.limite_persone(dopo) == 5 and TP.monte_settimana(dopo) == 5000, "abbonamento, posti, scorta e dati uguali")
team.cambia_ruolo("tito", "vice", "socio")
ver("un solo titolare" in errore(team.cambia_tipo, "vice", "azienda") and "ancora dipendenti" in errore(team.cambia_tipo, "vice", "soci"), "indietro solo se nessuno resta con un ruolo che non c'e'")
team.esci("vice")
team.invita("tito", "nuovo@esempio.it", "socio")
team.cambia_tipo("tito", "azienda")
ver(team.ruolo(team.leggi(az["id"]), "tito") == "titolare" and not team.leggi(az["id"])["inviti"] and not team.inviti_per("nuovo"), "torna azienda: l'invito da socio non vale piu'") if hasattr(team, "inviti_per") else \
    ver(team.ruolo(team.leggi(az["id"]), "tito") == "titolare" and not team.leggi(az["id"])["inviti"], "torna azienda: l'invito da socio non vale piu'")
s = team.crea("ugo", "Studio Verdolini", "soci", "bar")
ver("Ruolo sconosciuto" in errore(team._aggiungi_membro, s["id"], "nuovo", "dipendente"), "tra soli soci niente dipendenti")
team.cambia_tipo("ugo", "misto"); team._aggiungi_membro(s["id"], "nuovo", "dipendente")
ver("ancora dipendenti" in errore(team.cambia_tipo, "ugo", "soci") and team.vista("nuovo")["io"]["ruolo"] == "dipendente", "da soci a soci con dipendenti, e poi si invitano")

# ------------------------------------------------------------------ 7. l'abbonamento: niente limite a ore con la scorta
def usa(u, quanti):
    preferenze.aggiorna_interni(u, lambda d: d.update(_crediti={**crediti._stato(d, crediti._piano(u)), "batteria_usata": float(quanti), "settimana_usati": quanti, "batteria_fine": crediti._ora() + 3600}))

ver(crediti._piano("solo") == "plus_team" == crediti._piano("tito") and piani.piano_di("solo") == "plus", "chi usa la scorta: l'uso di Plus, e per lui resta Plus")
usa("solo", 1000)
u = crediti.stato("solo")
ver(crediti.fermo("solo") is None and u["conta_ore"] is False and u["conta_settimana"] and "plus_team" not in u["piani"], "mille in una volta sola: non si ferma", crediti.fermo("solo"))
usa("solo", 1800)
ver((crediti.fermo("solo") or [""])[0] == "settimana", "finita la settimana si ferma", crediti.fermo("solo"))
chi = crediti._chi("solo")
ver(chi["team"] == az["id"] and chi["team_rimasti"] == 1250 and TP.monte_settimana(team.leggi(az["id"])) == 5000, "scorta e quarto a persona come prima", chi)
team.cambia(az["id"], lambda x: x.update(potenziati=["solo"], abbonamento={**x["abbonamento"], "potenziati": 1}))
team.cambia(az["id"], TP.segna_posti)
ver(crediti._piano("solo") == "plus_potenziato" and crediti.fermo("solo") is None, "chi riceve il posto potenziato non resta fermo", crediti._piano("solo"), crediti.fermo("solo"))
ver(crediti._piano("sergio") != "plus_team", "chi esce dal Team non ce l'ha piu'", crediti._piano("sergio"))

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
