"""Jack Team, i Tavoli (app/team_tavoli.py): chi li apre, i giri dei Jack (ognuno col profilo della sua persona,
mai dati privati), gli interventi delle persone, «ferma», la sintesi, il voto tra soci (maggioranza e tutti
d'accordo), la decisione del titolare in azienda con i pareri, i compiti col promemoria, il verbale, le rotte.
Modello finto: nessuna quota vera."""
import asyncio
import json
import os
import pathlib
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parent.parent
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="0", DATI_LOCALI_DIR=tempfile.mkdtemp(),
                  SECRET_KEY="k", OPENROUTER_API_KEY="", JACK_PERSONALE="", JACK_SFONDO="", PIANI_ASSEGNATI="")
sys.path.insert(0, str(RADICE))
from datetime import date, timedelta

from app import ai_router, promemoria, push, team, team_tavoli as V, users
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702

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
    sistema = messaggi[0]["content"]
    if "SOLO come JSON" in sistema:
        return json.dumps({"riassunto": "Due strade: furgone nuovo o usato.",
                           "proposte": [{"titolo": "Furgone nuovo in leasing", "pro": ["garanzia"], "contro": ["costa di più"]},
                                        {"titolo": "Furgone usato", "pro": ["costa meno"], "contro": ["rischio guasti"]}],
                           "da_decidere": ["Quanto spendere?"],
                           "compiti": [{"testo": "Chiedere tre preventivi", "chi": "Anna"}]})
    nome = sistema.split("Sei il Jack di ")[1].split(" nel Team")[0]
    return f"Jack di {nome}: Io direi di guardare i costi."


ai_router.chiamata_di_servizio = finto

for u in ("marco", "anna", "piero", "capo", "luca"):
    users.registra(u, f"{u}@esempio.it", "password123", confermata=True)
soci = team.crea("marco", "Studio Rossi", "soci", "commercialisti")
team._aggiungi_membro(soci["id"], "anna", "socio")
team._aggiungi_membro(soci["id"], "piero", "socio")
users.registra("gina", "gina@esempio.it", "password123", confermata=True)
team._aggiungi_membro(soci["id"], "gina", "socio")
team.cambia_profilo("anna", "Seguo i clienti e le uscite: so quanto costano i giri dai clienti.")

ver("obiettivo" in errore(V.apri, "marco", "boh", ["anna"]), "serve un obiettivo")
ver("almeno un'altra" in errore(V.apri, "marco", "Compriamo il furgone nuovo?", []), "serve almeno un'altra persona")
v = V.apri("marco", "Compriamo il furgone nuovo?", ["anna", "piero", "estraneo"], giri=2)
ver(v["partecipanti"] == ["marco", "anna", "piero"] and v["stato"] == "discussione", "Tavolo aperto (chi non è nel Team resta fuori)", v["partecipanti"])
ver(any(n[0] == "anna" and "Tavolo" in n[1] for n in notifiche), "gli invitati ricevono la notifica")
ver("Tavolo non trovato" in errore(V.leggi, "gina", v["id"]), "chi non è al Tavolo non lo vede")

V.intervieni("anna", v["id"], "Insistete sul costo dei giri: ne facciamo 40 al mese.")
asyncio.run(V.esegui_giri(soci["id"], v["id"]))
v = V.leggi("marco", v["id"])
ver(len(v["giri"]) == 2 and len(v["giri"][0]["voci"]) == 3, "2 giri, 3 Jack per giro", len(v["giri"]))
ver(v["giri"][0]["voci"][1]["testo"] == "Io direi di guardare i costi.", "senza «Jack di...» davanti", v["giri"][0]["voci"][1])
jack_anna = next(d for d in domande if "Sei il Jack di Anna" in d[0]["content"])
ver("so quanto costano i giri" in jack_anna[0]["content"], "il Jack di Anna parla col profilo di Anna")
ver("40 al mese" in domande[-2][1]["content"] or any("40 al mese" in d[1]["content"] for d in domande if "Sei il Jack" in d[0]["content"]), "i Jack sentono l'intervento di Anna")
ver(v["stato"] == "sintesi" and len(v["sintesi"]["proposte"]) == 2, "sintesi con le proposte", v["sintesi"])
ver(v["sintesi"]["compiti_proposti"][0]["chi"] == "anna", "compito proposto con la persona giusta")

# --- voto tra soci, a maggioranza
ver(v["modo"] == "voto" and v["posso_decidere"], "tra soci si vota")
V.vota("marco", v["id"], 0)
ver(V.leggi("marco", v["id"])["stato"] == "sintesi", "un voto su tre: non è deciso")
ver(v["decide"] == ["marco", "anna", "piero"], "votano i soci al Tavolo", v["decide"])
v = V.vota("anna", v["id"], 0)
ver(v["stato"] == "deciso" and v["decisione"]["titolo"] == "Furgone nuovo in leasing", "due su tre: deciso", v.get("decisione"))
ver(v["compiti"] and v["compiti"][0]["testo"] == "Chiedere tre preventivi", "il verbale ha i compiti proposti")
ver("dopo la decisione" not in errore(V.compito, "marco", v["id"], 0, scadenza=(date.today() + timedelta(days=3)).isoformat()), "scadenza al compito")
ver(any("Chiedere tre preventivi" in p["testo"] for p in promemoria.elenca("anna")), "ad Anna arriva il promemoria", promemoria.elenca("anna"))
testo = V.verbale("piero", v["id"])
ver("Decisione: Furgone nuovo in leasing (a voto" in testo and "Chiedere tre preventivi · Anna" in testo, "verbale", testo)
ver("chiuso" in errore(V.intervieni, "piero", v["id"], "ma io..."), "a Tavolo deciso non si interviene più")

# --- tutti d'accordo
team.imposta("marco", {"voto": "tutti"})
w = V.apri("anna", "Cambiamo il programma delle fatture?", ["marco"], giri=1)
asyncio.run(V.esegui_giri(soci["id"], w["id"]))
V.vota("anna", w["id"], 1)
ver(V.vota("marco", w["id"], 0)["stato"] == "sintesi", "con «tutti d'accordo» il disaccordo non decide")
ver(V.vota("marco", w["id"], 1)["stato"] == "deciso", "d'accordo: deciso")

# --- ferma e intervento dopo la sintesi
x = V.apri("marco", "Apriamo il sabato mattina?", ["piero"], giri=3)
V.ferma("piero", x["id"])
asyncio.run(V.esegui_giri(soci["id"], x["id"]))
x = V.leggi("marco", x["id"])
ver(x["stato"] == "sintesi" and len(x["giri"]) == 0, "fermato prima dei giri: sintesi subito", (x["stato"], len(x["giri"])))
x = V.intervieni("piero", x["id"], "Però ragioniamo sui clienti che lavorano")
ver(x["stato"] == "discussione" and x["giri_previsti"] == 1, "un intervento dopo la sintesi riapre un giro")

# --- azienda: decide il titolare, gli altri danno un parere
az = team.crea("capo", "Rossi Impianti", "azienda", "caldaie")
team._aggiungi_membro(az["id"], "luca", "dipendente")
ver("chi gestisce il Team" in errore(V.apri, "luca", "Cambiamo fornitore di caldaie?", ["capo"]), "il dipendente non apre Tavoli (di base)")
team.imposta("capo", {"dipendenti_aprono_tavoli": True})
y = V.apri("luca", "Cambiamo fornitore di caldaie?", ["capo"], giri=1)
asyncio.run(V.esegui_giri(az["id"], y["id"]))
y = V.vota("luca", y["id"], 1, "Il secondo risponde prima al telefono")
ver(y["pareri"]["luca"]["testo"].startswith("Il secondo") and y["stato"] == "sintesi", "il dipendente lascia un parere")
ver("decide il titolare" in errore(V.decidi, "luca", y["id"], 0), "il dipendente non decide")
y = V.decidi("capo", y["id"], 1, "Proviamo per 3 mesi")
ver(y["stato"] == "deciso" and y["decisione"]["come"] == "titolare" and y["decisione"]["nota"], "decide il titolare")
ver("lo chiude chi l'ha aperto" not in errore(V.chiudi, "capo", y["id"]), "il titolare chiude")

# --- elenco e rotte
el = V.elenco("marco")
ver(len(el["tavoli"]) == 3 and el["puo_aprire"], "elenco dei Tavoli")
from fastapi.testclient import TestClient
from app import auth, main
cl = TestClient(main.app)
cl.cookies.set(auth.COOKIE_NAME, auth.create_session_token("marco"))
ver(cl.get("/api/team/tavoli").status_code == 200, "elenco dalle API")
r = cl.get(f"/api/team/tavoli/{v['id']}/verbale")
ver(r.status_code == 200 and "Verbale del Tavolo" in r.text, "verbale dalle API")
ver(cl.post("/api/team/tavoli", json={"azione": "boh"}).status_code == 400, "azione sconosciuta")

ver("scritte i Jack dei partecipanti" in r.text, "il verbale dice che le proposte sono dei Jack, non delle persone")
ver("mai «Mario propone" in V.PROMPT_SINTESI, "la sintesi non mette le idee dei Jack in bocca alle persone")
V.TAVOLI_AL_GIORNO = 1
ver("domani" in errore(V.apri, "capo", "Assumiamo un apprendista?", ["luca"]), "tetto di Tavoli al giorno per Team")
V.TAVOLI_AL_GIORNO = 10

print(f"\n{conti['ok']} ok, {conti['fail']} falliti")
sys.exit(1 if conti["fail"] else 0)
