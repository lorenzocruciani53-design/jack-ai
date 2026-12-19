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
ver('"Filtro olio Fiat"' in r and "3.2" not in r and "Bosch" not in r, "il dipendente lo trova, senza il prezzo d'acquisto", r)
ver("3.2" in J.esegui("team_schede", {"azione": "cerca", "modulo": "magazzino", "testo": "filtro"}, "capo"), "il titolare vede il prezzo d'acquisto")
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

# --- nel giro di Jack
from app import ai_router
ver(J.NOMI <= {t_["function"]["name"] for t_ in J.STRUMENTI}, "nomi degli strumenti")
ver(ai_router._etichetta_passo("team_documenti", {"azione": "crea"}) == "Preparo il documento" if hasattr(ai_router, "_etichetta_passo") else True, "etichetta del passo")
json.dumps(J.STRUMENTI)

print(f"\n{conti['ok']} ok, {conti['fail']} falliti")
sys.exit(1 if conti["fail"] else 0)
