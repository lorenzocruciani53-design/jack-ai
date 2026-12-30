"""Correzioni del 20/12/2026 a Jack Team, Tavoli e chat (app/team_tavoli.py, team_chat.py, team_schede.py,
team_jack.py, rotte_team.py): un Tavolo non puo' piu' finire la quota gratuita dell'AI (tetto di persone, Jack a
piccoli gruppi), a Team fermo non si chiama l'AI (giri, interventi, @Jack, «Cosa mi sono perso») e non si aprono
gruppi, a 200 Tavoli sparisce solo il piu' vecchio, le date sono quelle italiane.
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
from datetime import date, datetime, timedelta, timezone

from app import ai_router, config, push, team, team_chat as C, team_jack as J, team_schede as S, team_tavoli as V, users
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702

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
insieme = {"ora": 0, "massimo": 0}
non_parla: set[str] = set()


async def finto(messaggi, riservata=False):
    """Il modello finto: conta le chiamate e quante sono aperte nello stesso momento."""
    domande.append(messaggi)
    sistema = messaggi[0]["content"]
    if "SOLO come JSON" in sistema:
        return json.dumps({"riassunto": "Due strade.", "proposte": [{"titolo": "Furgone nuovo", "pro": ["garanzia"], "contro": ["costa"]},
                                                                    {"titolo": "Furgone usato", "pro": ["costa meno"], "contro": ["guasti"]}],
                           "da_decidere": [], "compiti": []})
    if "Sei il Jack di " not in sistema:
        return "Risposta di Jack nella chat."
    nome = sistema.split("Sei il Jack di ")[1].split(" nel Team")[0]
    insieme["ora"] += 1
    insieme["massimo"] = max(insieme["massimo"], insieme["ora"])
    try:
        await asyncio.sleep(0.02)
        if nome in non_parla:
            raise RuntimeError("modello non raggiungibile")
        return f"Parla il Jack di {nome}."
    finally:
        insieme["ora"] -= 1


ai_router.chiamata_di_servizio = finto


def ferma_team(tid):
    team.cambia(tid, lambda x: x.__setitem__("prova_fino", (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()))


def riparti_team(tid):
    team.cambia(tid, lambda x: x.__setitem__("prova_fino", (datetime.now(timezone.utc) + timedelta(days=5)).isoformat()))


dip = [f"dip{i}" for i in range(1, 13)]
for u in ["capo", "ammi", *dip]:
    users.registra(u, f"{u}@esempio.it", "password123", confermata=True)
az = team.crea("capo", "Rossi Impianti", "azienda", "caldaie")
tid = az["id"]
team._aggiungi_membro(tid, "ammi", "amministratore")
for u in dip:
    team._aggiungi_membro(tid, u, "dipendente")
N = V.MAX_PARTECIPANTI

# ================================================================ 1. quante persone a un Tavolo, quanti Jack insieme
ver(2 <= V.JACK_INSIEME <= 4 and V.JACK_INSIEME < N <= 8, "c'è un tetto di persone per Tavolo e di Jack che parlano insieme", (N, V.JACK_INSIEME))
msg = errore(V.apri, "capo", "Compriamo il furgone nuovo o teniamo il vecchio?", dip[:N])
ver(f"al massimo {N} persone" in msg and "titolare compreso" in msg, "una persona di troppo: il Tavolo non si apre, e si dice perché", msg)
msg = errore(V.apri, "ammi", "Compriamo il furgone nuovo o teniamo il vecchio?", dip[:N - 1])
ver(f"al massimo {N} persone" in msg, "conta anche il titolare, che al Tavolo c'è sempre", msg)
ver(V._leggi(tid)["tavoli"] == [], "e non resta niente a metà")
ver(V.elenco("capo").get("massimo") == N, "la pagina sa qual è il tetto")

tav = V.apri("capo", "Compriamo il furgone nuovo o teniamo il vecchio?", dip[:N - 1], giri=1)
ver(len(tav["partecipanti"]) == N, "col numero giusto il Tavolo si apre", tav["partecipanti"])
non_parla.add(team.nome_di(tav["partecipanti"][5]))
asyncio.run(V.esegui_giri(tid, tav["id"]))
non_parla.clear()
tav = V.leggi("capo", tav["id"])
voci = tav["giri"][0]["voci"]
ver(len(domande) == N + 1, "un giro: una chiamata per partecipante, più la sintesi", len(domande))
ver(2 <= insieme["massimo"] <= V.JACK_INSIEME, "i Jack parlano a piccoli gruppi, mai tutti nello stesso istante", insieme["massimo"])
ver([x["di"] for x in voci] == tav["partecipanti"], "ogni voce è della sua persona, nell'ordine del Tavolo")
ver(all(x["testo"] == f"Parla il Jack di {team.nome_di(x['di'])}." for i, x in enumerate(voci) if i != 5), "e ognuno dice la sua (i gruppi non mescolano le voci)",
    [x["testo"] for x in voci])
ver("non è riuscito" in voci[5]["testo"] and tav["stato"] == "sintesi", "un Jack che non riesce a parlare non ferma gli altri", voci[5])


def tavolo_di_prima(dati):
    """Un Tavolo aperto prima del tetto, con piu' persone del massimo di adesso."""
    dati["tavoli"].append({"id": "vecchio12", "obiettivo": "Un Tavolo grande di prima del tetto", "partecipanti": ["capo", *dip[:11]],
                           "creato_da": "capo", "creato": "2026-11-01T08:00:00+00:00", "aggiornato": "2026-11-01T08:00:00+00:00",
                           "stato": "discussione", "giri_previsti": 1, "giri": [], "interventi": [], "sintesi": None, "voti": {},
                           "pareri": {}, "decisione": None, "compiti": []})
    return dati


with team.serratura(tid):
    V._scrivi(tid, tavolo_di_prima(V._leggi(tid)))
domande.clear()
insieme["massimo"] = 0
asyncio.run(V.esegui_giri(tid, "vecchio12"))
vecchio = V.leggi("capo", "vecchio12")
ver(len(vecchio["giri"][0]["voci"]) == N and len(domande) == N + 1 and insieme["massimo"] <= V.JACK_INSIEME,
    "in un Tavolo grande di prima parlano solo i primi, sempre a gruppi", (len(vecchio["giri"][0]["voci"]), len(domande)))

for u in [f"s{i}" for i in range(0, 10)]:
    users.registra(u, f"{u}@esempio.it", "password123", confermata=True)
soci = team.crea("s0", "Studio Bianchi", "soci", "commercialisti")
sid = soci["id"]
for i in range(1, 10):
    team._aggiungi_membro(sid, f"s{i}", "socio")
msg = errore(V.apri, "s0", "Prendiamo un altro praticante per lo studio?", [f"s{i}" for i in range(1, N + 1)])
ver(f"al massimo {N} persone" in msg and "titolare" not in msg, "tra soci il tetto è lo stesso (senza parlare di titolare)", msg)

# ================================================================ 2. Team fermo: nessuna chiamata all'AI
C.manda("capo", "tutti", "@Jack che ne dici del furgone?")
a_meta = V.apri("capo", "Assumiamo un apprendista per l'estate?", ["dip1"], giri=2)
pronto = V.apri("capo", "Cambiamo fornitore di caldaie quest'anno?", ["dip2"], giri=1)
asyncio.run(V.esegui_giri(tid, pronto["id"]))
ver(V.leggi("capo", pronto["id"])["stato"] == "sintesi" and V.leggi("capo", a_meta["id"]).get("team_fermo") is False, "prima: tutto funziona")
ferma_team(tid)
partiti = []
vero_avvia = V.avvia_giri
V.avvia_giri = lambda t_id, v_id: partiti.append(v_id)
domande.clear()
asyncio.run(V.esegui_giri(tid, a_meta["id"]))
x = V.leggi("capo", a_meta["id"])
ver(domande == [] and x["giri"] == [] and x["stato"] == "discussione", "a Team fermo i giri dei Jack non partono", len(domande))
ver(x.get("team_fermo") is True and x["in_corso"] is True, "e la pagina lo sa (non resta ad aspettare un giro che non arriva)")
ver("fermo" in errore(V.intervieni, "capo", a_meta["id"], "Insistete sui costi") and V.leggi("capo", a_meta["id"])["interventi"] == [],
    "non si interviene (farebbe ripartire i Jack)")
ver("fermo" in errore(V.apri, "capo", "Apriamo anche il sabato mattina?", ["dip1"]), "e non si aprono Tavoli nuovi")
V.elenco("capo")
V.elenco("dip1")
ver(partiti == [], "guardare l'elenco o un Tavolo non fa ripartire i giri", partiti)
ver(asyncio.run(C.risposta_di_jack("capo", "tutti")) is None and domande == [], "@Jack in chat: a Team fermo l'AI non viene chiamata")
perso = asyncio.run(C.cosa_mi_sono_perso("dip1"))
ver("fermo" in perso and domande == [], "«Cosa mi sono perso»: lo dice, senza chiamare l'AI", perso)
ver("fermo" in errore(C.crea_gruppo, "capo", "Officina", ["dip1"]), "non si aprono gruppi nuovi")
ver("fermo" in errore(C.manda, "capo", "tutti", "ci siete?") and len(C.leggi("dip1", "tutti")["messaggi"]) == 1,
    "non si scrive, ma i messaggi di prima si leggono ancora")
deciso = V.decidi("capo", pronto["id"], 0, "Va bene così")
ver(deciso["stato"] == "deciso" and domande == [], "una sintesi già pronta si può ancora decidere: non serve l'AI")

from fastapi.testclient import TestClient
from app import auth, main, rotte_team
cl = TestClient(main.app)
cl.cookies.set(auth.COOKIE_NAME, auth.create_session_token("capo"))
r = cl.post("/api/team/tavoli", json={"azione": "intervieni", "id": a_meta["id"], "testo": "Insistete sui costi"})
ver(r.status_code == 400 and "fermo" in r.json().get("error", "") and partiti == [] and domande == [],
    "anche dalle API: l'intervento a Team fermo è rifiutato e non parte niente", (r.status_code, r.text[:120]))

riparti_team(tid)
ver(V.leggi("capo", a_meta["id"]).get("team_fermo") is False and partiti == [a_meta["id"]], "ripartito il Team, il Tavolo riprende da dov'era", partiti)
partiti.clear()
r = cl.post("/api/team/tavoli", json={"azione": "intervieni", "id": a_meta["id"], "testo": "Insistete sui costi"})
ver(r.status_code == 200 and r.json()["tavolo"]["interventi"][0]["testo"] == "Insistete sui costi", "e si interviene di nuovo", r.text[:120])
r = cl.post("/api/team/tavoli", json={"azione": "apri", "obiettivo": "Apriamo anche il sabato mattina?", "persone": ["dip1"], "giri": 1})
nuovo_id = r.json()["tavolo"]["id"] if r.status_code == 200 else ""
ver(r.status_code == 200 and nuovo_id in partiti, "aprendo un Tavolo dalle API i giri partono", (r.status_code, partiti))
V.avvia_giri = vero_avvia
asyncio.run(V.esegui_giri(tid, a_meta["id"]))
x = V.leggi("capo", a_meta["id"])
ver(x["stato"] == "sintesi" and len(x["giri"]) == 2 and len(domande) == 2 * 2 + 1, "e i giri si fanno tutti", (x["stato"], len(x["giri"]), len(domande)))
risposta = asyncio.run(C.risposta_di_jack("capo", "tutti"))
ver(risposta and risposta["testo"] == "Risposta di Jack nella chat.", "anche @Jack risponde di nuovo", risposta)

ver(rotte_team.api_esporta is not rotte_team.api_esporta_tutto and
    {r.path: r.endpoint.__name__ for r in rotte_team.router.routes if "esporta" in r.path} ==
    {"/api/team/esporta/{modulo}/{scheda}": "api_esporta", "/api/team/esporta": "api_esporta_tutto"},
    "le due esportazioni (una scheda, tutto il Team) hanno ognuna la sua funzione")

# ================================================================ 3. troppi Tavoli: si fa posto togliendo solo il più vecchio
def tavolo(vid, stato, giorno):
    return {"id": vid, "obiettivo": "Tavolo " + vid, "partecipanti": ["s0", "s1"], "creato_da": "s0",
            "creato": giorno + "T08:00:00+00:00", "aggiornato": giorno + "T08:00:00+00:00", "stato": stato, "giri_previsti": 1,
            "giri": [], "interventi": [], "sintesi": None, "voti": {}, "pareri": {}, "decisione": None, "compiti": []}


veri = (V.MAX_TAVOLI, V.TAVOLI_AL_GIORNO)
V.MAX_TAVOLI, V.TAVOLI_AL_GIORNO = 6, 1000
with team.serratura(sid):
    V._scrivi(sid, {"tavoli": [tavolo("chiuso_nuovo", "chiuso", "2026-03-01"), tavolo("deciso_vecchio", "deciso", "2026-02-01"),
                               tavolo("chiuso_vecchio", "chiuso", "2026-01-01"), tavolo("deciso_nuovo", "deciso", "2026-04-01"),
                               tavolo("sintesi_1", "sintesi", "2026-05-01"), tavolo("sintesi_2", "sintesi", "2026-06-01")]})


def restano():
    return sorted(x["id"] for x in V._leggi(sid)["tavoli"] if not x["obiettivo"].startswith("Nuovo"))


V.apri("s0", "Nuovo Tavolo numero uno per fare posto", ["s1"], giri=1)
ver(restano() == ["chiuso_nuovo", "deciso_nuovo", "deciso_vecchio", "sintesi_1", "sintesi_2"] and len(V._leggi(sid)["tavoli"]) == 6,
    "al tetto sparisce un solo Tavolo: il chiuso più vecchio (prima sparivano tutti i chiusi insieme)", restano())
V.apri("s0", "Nuovo Tavolo numero due per fare posto", ["s1"], giri=1)
ver(restano() == ["deciso_nuovo", "deciso_vecchio", "sintesi_1", "sintesi_2"], "poi l'altro chiuso", restano())
V.apri("s0", "Nuovo Tavolo numero tre per fare posto", ["s1"], giri=1)
ver(restano() == ["deciso_nuovo", "sintesi_1", "sintesi_2"] and len(V._leggi(sid)["tavoli"]) == 6,
    "finiti i chiusi, il deciso più vecchio: i verbali più recenti restano", restano())
V.MAX_TAVOLI, V.TAVOLI_AL_GIORNO = veri

# ================================================================ 4. le date sono quelle italiane
class OraFinta(datetime):
    adesso = datetime(2026, 7, 14, 22, 30, tzinfo=timezone.utc)

    @classmethod
    def now(cls, tz=None):
        return cls.adesso.astimezone(tz) if tz else cls.adesso.replace(tzinfo=None)


vero_datetime = S.datetime
S.datetime = OraFinta
ver(S.oggi_in_italia() == date(2026, 7, 15), "le 22:30 UTC del 14 luglio in Italia sono già il 15", S.oggi_in_italia())
OraFinta.adesso = datetime(2026, 12, 31, 23, 30, tzinfo=timezone.utc)
ver(S.oggi_in_italia() == date(2027, 1, 1), "e a Capodanno è già l'anno nuovo", S.oggi_in_italia())
S.datetime = vero_datetime

team.cambia_moduli("capo", ["manutenzioni"], [])
vero_oggi = S.oggi_in_italia
S.oggi_in_italia = lambda: date(2031, 5, 6)
riga = S.aggiungi("capo", "manutenzioni", "piani", {"cosa": "Cambio filtri", "ogni_mesi": 6, "prossima": "2031-05-08"})
sc = [x for x in S.scadenze(team.di("capo")) if x["riga"] == riga["id"]]
ver(len(sc) == 1 and sc[0]["mancano"] == 2, "le scadenze si contano dal giorno italiano", sc)
visti = []
vere_scadenze = S.scadenze
S.scadenze = lambda t, oggi=None, giorni=0, username=None: visti.append(oggi) or []
J.esegui("team_scadenze", {"giorni": 7}, "capo")
S.scadenze = vere_scadenze
ver(visti == [date(2031, 5, 6)], "anche quando le chiede Jack", visti)
fatta = S.segna_fatto("capo", "manutenzioni", "piani", riga["id"])
ver(fatta["valori"]["ultima"] == "2031-05-06" and fatta["valori"]["prossima"] == "2031-11-06", "«Fatto» segna il giorno italiano", fatta["valori"])
S.oggi_in_italia = vero_oggi

print(f"\n{conti['ok']} ok, {conti['fail']} falliti")
sys.exit(1 if conti["fail"] else 0)
