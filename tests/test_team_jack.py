"""Jack Team nella chat personale (app/team_jack.py): istruzioni solo a chi e' in un Team, schede e campi
giusti per il ruolo, campi riservati che non arrivano a chi «usa», fatture chiuse ai dipendenti, preventivo
creato dal nome del cliente, scadenze, scrivere ai colleghi, e gli strumenti presenti nel giro di Jack."""
import json
import os
import pathlib
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parent.parent
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="0", DATI_LOCALI_DIR=tempfile.mkdtemp(),
                  SECRET_KEY="k", OPENROUTER_API_KEY="", JACK_PERSONALE="", JACK_SFONDO="", PIANI_ASSEGNATI="")
sys.path.insert(0, str(RADICE))
from app import push, team, team_chat, team_jack as J, team_schede, users
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702

conti = {"ok": 0, "fail": 0}


def ver(c, m, extra=""):
    conti["ok" if c else "fail"] += 1
    print("OK  " if c else "FAIL", m, "" if c else extra)


push.manda = lambda *a, **k: 1
for u in ("capo", "luca", "solo"):
    users.registra(u, f"{u}@esempio.it", "password123", confermata=True)
t = team.crea("capo", "Ricambi Neri", "azienda", "ricambi", {"piva": "01234567897", "indirizzo": "Via Roma 1", "cap": "00100", "comune": "Roma"})
team._aggiungi_membro(t["id"], "luca", "dipendente")

ver(J.per_jack("solo") == "", "chi non è in un Team: niente istruzioni")
capo, luca = J.per_jack("capo"), J.per_jack("luca")
ver("Ricambi Neri" in capo and "clienti.clienti:" in capo, "istruzioni con le schede", capo[:300])
ver("magazzino.articoli:" in capo and "valore(euro)" in capo, "il titolare vede i campi riservati")
ver("magazzino.articoli:" in luca and "valore" not in luca, "il dipendente non sa neanche che esistono", luca)

# --- schede
r = J.esegui("team_schede", {"azione": "aggiungi", "modulo": "magazzino", "scheda": "articoli",
                             "valori": {"descrizione": "Filtro olio Fiat", "valore": 3.2, "fornitore": "Bosch", "quantita": 12}}, "capo")
ver(r.startswith("Aggiunta"), "aggiunge un articolo", r)
r = J.esegui("team_schede", {"azione": "cerca", "modulo": "magazzino.articoli", "testo": "filtro"}, "luca")
ver("Filtro olio Fiat" in r and "3,2" not in r and "Bosch" not in r, "il dipendente lo trova, senza il prezzo d'acquisto", r)
ver("3,2 €" in J.esegui("team_schede", {"azione": "cerca", "modulo": "magazzino", "testo": "filtro"}, "capo"), "il titolare vede il prezzo d'acquisto")
ver("non" in J.esegui("team_schede", {"azione": "cerca", "modulo": "inventato"}, "capo").lower(), "modulo inventato: un messaggio, non un errore")

# --- documenti
team_schede.aggiungi("capo", "clienti", "clienti", {"nome": "Officina Bianchi", "piva": "12345678903", "indirizzo": "Via Verdi 5", "cap": "20100", "comune": "Milano"})
team_schede.aggiungi("capo", "clienti", "clienti", {"nome": "Bianchi Mario"})
r = J.esegui("team_documenti", {"azione": "crea", "cliente": "bianchi", "righe": [{"descrizione": "Filtri", "quantita": 4, "prezzo": 9.9}]}, "capo")
ver("Più clienti possibili" in r and "Officina Bianchi" in r, "nome ambiguo: chiede quale", r)
r = J.esegui("team_documenti", {"azione": "crea", "cliente": "officina bianchi", "righe": [{"descrizione": "Filtri", "quantita": 4, "prezzo": 9.9}]}, "capo")
ver(r.startswith("Preventivo 1/") and "48,31" in r and "/team#modulo/fatture/preventivo/" in r, "preventivo creato parlando", r)
ver("Nessun cliente" in J.esegui("team_documenti", {"azione": "crea", "cliente": "Verdi", "righe": []}, "capo"), "cliente che non c'è")
ver("non sono tra i tuoi moduli" in J.esegui("team_documenti", {"azione": "elenco"}, "luca"), "il dipendente non vede le fatture")
ver('"totale_da_incassare"' in J.esegui("team_documenti", {"azione": "da_incassare"}, "capo"), "da incassare")

# --- scadenze e chat
ver(J.esegui("team_scadenze", {}, "capo") in ("Niente in scadenza.",) or J.esegui("team_scadenze", {}, "capo").startswith("["), "scadenze")
ver(J.esegui("team_scrivi", {"dove": "tutti", "testo": "Domani si parte alle 7"}, "capo") == "Scritto.", "scrive a tutto il Team")
ver(team_chat.leggi("luca", "tutti")["messaggi"][-1]["testo"] == "Domani si parte alle 7", "Luca lo legge")
ver(J.esegui("team_scrivi", {"dove": "Luca", "testo": "Passa da me"}, "capo") == "Scritto.", "scrive a Luca a due")
ver("Non trovo" in J.esegui("team_scrivi", {"dove": "Gino", "testo": "x"}, "capo"), "persona che non c'è")
ver(J.esegui("team_schede", {}, "solo") == "L'utente non è in un Team.", "fuori dal Team")

# --- un filtro sbagliato non deve sembrare «non c'è niente»
from datetime import date, timedelta
from app import team_fatture as F
team.modifica_azienda("capo", {"ragione_sociale": "Rossi Impianti Srl", "piva": "12345678903", "indirizzo": "Via Roma 1", "cap": "20100", "comune": "Milano", "provincia": "MI"}) if hasattr(team, "modifica_azienda") else None
tid = team.di("capo")["id"]
f = F.crea("capo", "fattura", {"cliente_id": J._cliente(team.di("capo"), "capo", "officina bianchi"), "righe": [{"descrizione": "Caldaia", "quantita": 1, "prezzo": 1000, "iva": 22}]})
dati = F._leggi(tid)
for d in dati["documenti"]:
    if d["id"] == f["id"]:
        d.update(stato="emessa", scadenza=(date.today() - timedelta(days=30)).isoformat())
F._scrivi(tid, dati)
def doc(**a): return json.loads(J.esegui("team_documenti", a, "capo"))
r = doc(azione="da_incassare")
ver(r["di_cui_scadute"] == 1220 and r["fatture"][0]["giorni_di_ritardo"] in (29, 30, 31), "da incassare: scaduto e giorni di ritardo", r)
for filtro in ({"stato": "non pagata"}, {"testo": "sospeso"}, {"stato": "pagata"}, {"stato": "aperta", "tipo": "fattura"}):
    r = doc(azione="elenco", **filtro)
    ver("attenzione" in r and r["totale"] and r["riassunto_di_tutti"]["scadute"] == 1220, f"filtro che non trova: lo dice e li mostra {filtro}", r)
ver("attenzione" not in doc(azione="elenco", stato="scaduta") and doc(azione="elenco", stato="scaduta")["totale"] == 1, "il filtro giusto resta un filtro")
r = J.esegui("team_schede", {"azione": "cerca", "modulo": "clienti", "testo": "zzz"}, "capo")
ver("attenzione" in r and "Officina Bianchi" in r and "Bianchi Mario" in r, "schede: la ricerca vuota dice che le righe ci sono", r)

# --- le domande sull'azienda restano nel Team, e i nomi dei clienti non vanno sul web
for d in ("Come siamo messi coi soldi? Chi dovrei sollecitare per primo?", "Chi mi deve pagare?", "Come vanno le nostre fatture?", "Chi non ha ancora pagato?"):
    ver(J.cose_dell_azienda(d, "capo")[0], "sono i suoi conti: " + d)
    ver(J.cose_dell_azienda(d, "solo") == (False, set()), "fuori dal Team non cambia niente: " + d)
a = J.cose_dell_azienda("Che prezzo faccio a Bianchi per la manutenzione?", "capo")
ver(a == (False, {"bianchi"}), "chiede di un suo cliente", a)
ver(J.non_sul_web("Officina Bianchi prezzo manutenzione", a) and not J.non_sul_web("prezzo medio manutenzione caldaia", a), "il nome non esce, il prezzo di mercato si cerca")
for d in ("Quanto costa un hotel a Roma?", "Chi ha vinto ieri?", "A che ora parte il treno per Bianchi?", "Quando scade la fattura elettronica dei forfettari?", "x" * 5000, None):
    ver(not any(J.cose_dell_azienda(d, "capo")), "si cerca come sempre: " + str(d)[:50])
ver(not J.non_sul_web("qualcosa", None), "senza Team la ricerca è libera")

# --- nel giro di Jack
from app import ai_router
ver(J.NOMI <= {t_["function"]["name"] for t_ in J.STRUMENTI}, "nomi degli strumenti")
ver(ai_router._etichetta_passo("team_documenti", {"azione": "crea"}) == "Preparo il documento" if hasattr(ai_router, "_etichetta_passo") else True, "etichetta del passo")
json.dumps(J.STRUMENTI)

print(f"\n{conti['ok']} ok, {conti['fail']} falliti")
sys.exit(1 if conti["fail"] else 0)
