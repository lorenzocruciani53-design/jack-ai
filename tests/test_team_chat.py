"""Jack Team, le chat (app/team_chat.py): chat di tutto il Team e bacheca sempre presenti, gruppi (chi li apre),
chat a due, messaggi e aggiornamento «dal», menzioni, modifica entro 15 minuti, letti e non letti, ricerca,
notifiche (silenziate, fuori orario, urgenti), bacheca senza cose riservate, @Jack e «cosa mi sono perso» con un
modello finto (nessuna quota vera)."""
import asyncio
import os
import pathlib
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parent.parent
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="0", DATI_LOCALI_DIR=tempfile.mkdtemp(),
                  SECRET_KEY="k", OPENROUTER_API_KEY="", JACK_PERSONALE="", JACK_SFONDO="", PIANI_ASSEGNATI="")
sys.path.insert(0, str(RADICE))
from datetime import datetime, timedelta, timezone

from app import ai_router, push, team, team_chat as C, team_fatture, team_schede, users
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


notifiche = []
push.manda = lambda u, ti, co, url="/", extra=None: notifiche.append((u, ti, co)) or 1
domande = []


async def finto_servizio(messaggi, riservata=False):
    domande.append(messaggi)
    return "Jack: Domani alle 8 da Bianchi, ci va Luca."


ai_router.chiamata_di_servizio = finto_servizio

for u in ("capo", "luca", "anna", "estraneo"):
    users.registra(u, f"{u}@esempio.it", "password123", confermata=True)
t = team.crea("capo", "Rossi Impianti", "azienda", "caldaie")
team._aggiungi_membro(t["id"], "luca", "dipendente")
team._aggiungi_membro(t["id"], "anna", "dipendente")
IN_ORARIO_VERO = C.in_orario
C.in_orario = lambda t, quando=None: True

# --- chat sempre presenti
el = C.elenco("luca")
ids = [c["id"] for c in el["conversazioni"]]
ver(ids[:2] == ["tutti", "bacheca"], "«Tutto il Team» e Bacheca ci sono sempre", ids)
ver(not el["puo_creare_gruppi"], "un dipendente non apre gruppi (di base)")
ver("Non sei in un Team" in errore(C.elenco, "estraneo"), "chi non è nel Team non vede niente")

# --- messaggi
m1 = C.manda("capo", "tutti", "Buongiorno a tutti, @Luca domani vai da Bianchi?")
ver(m1["id"] == 1 and m1["menzioni"] == ["luca"] and m1["mio"], "messaggio con menzione", m1)
ver(("luca", "Capo · Tutto il Team", "Buongiorno a tutti, @Luca domani vai da Bianchi?") in [(a, b, c) for a, b, c in notifiche] or
    any(n[0] == "luca" for n in notifiche), "notifica a Luca", notifiche)
ver(not any(n[0] == "capo" for n in notifiche), "chi scrive non riceve la notifica")
r = C.leggi("luca", "tutti")
ver(len(r["messaggi"]) == 1 and r["n"] == 1 and r["messaggi"][0]["nome"], "Luca legge")
ver(C.non_letti("luca") == 0 and C.non_letti("anna") == 1, "letti e non letti", (C.non_letti("luca"), C.non_letti("anna")))
C.manda("luca", "tutti", "Sì, alle 8")
r = C.leggi("capo", "tutti", dal=1)
ver([m["testo"] for m in r["messaggi"]] == ["Sì, alle 8"], "aggiornamento: solo quelli dopo «dal»")
ver(C.leggi("capo", "tutti", dal=2)["messaggi"] == [], "niente di nuovo: lista vuota")
ver("solo Jack" in errore(C.manda, "capo", "bacheca", "ciao"), "nella bacheca non si scrive")
ver("vuoto" in errore(C.manda, "capo", "tutti", "   "), "messaggio vuoto rifiutato")

# --- modifica entro 15 minuti
C.modifica("luca", "tutti", 2, "Sì, alle 8 e mezza")
r = C.leggi("capo", "tutti")
ver(r["messaggi"][-1]["testo"] == "Sì, alle 8 e mezza" and r["messaggi"][-1]["modificato"], "modificato")
ver(any(m["id"] == 2 for m in C.leggi("capo", "tutti", dal=2)["cambiati"]), "chi ha la chat aperta riceve il cambio")
ver("solo i tuoi" in errore(C.modifica, "capo", "tutti", 2, "x"), "non si cambiano i messaggi altrui")
blob = C._messaggi(t["id"], "tutti", C._mese())
blob["messaggi"][0]["quando"] = (datetime.now(timezone.utc) - timedelta(minutes=20)).isoformat(timespec="seconds")
ver("15 minuti" in errore(C.modifica, "capo", "tutti", 1, "x"), "dopo 15 minuti non si cambia più")
C.modifica("luca", "tutti", 2, None)
ver(C.leggi("anna", "tutti")["messaggi"][-1]["cancellato"] and C.leggi("anna", "tutti")["messaggi"][-1]["testo"] == "", "cancellato: il testo sparisce")

# --- gruppi e chat a due
ver("chi gestisce il Team" in errore(C.crea_gruppo, "luca", "Furgone", ["anna"]), "il dipendente non apre gruppi")
g = C.crea_gruppo("capo", "Cantiere Verdi", ["luca"])
ver(g["tipo"] == "gruppo" and {x["id"] for x in g["membri"]} == {"capo", "luca"}, "gruppo creato", g)
C.manda("capo", g["id"], "Materiale arrivato")
ver("Chat non trovata" in errore(C.leggi, "anna", g["id"]), "chi non è nel gruppo non lo legge")
ver(g["id"] not in [c["id"] for c in C.elenco("anna")["conversazioni"]], "e non lo vede nell'elenco")
team.imposta("capo", {"dipendenti_aprono_gruppi": True})
ver(C.elenco("luca")["puo_creare_gruppi"], "se il titolare lo permette, i dipendenti aprono gruppi")
d = C.apri_a_due("anna", "luca")
ver(d["tipo"] == "due" and d["nome"] == team.nome_di("luca"), "chat a due col nome dell'altro")
ver(C.apri_a_due("luca", "anna")["id"] == d["id"], "la stessa chat da tutti e due i lati")
C.manda("anna", d["id"], "Mi presti la chiave da 22?")
ver("Chat non trovata" in errore(C.leggi, "capo", d["id"]), "neanche il titolare legge le chat a due")
ver(C.cambia_gruppo("capo", g["id"], persone=["luca", "anna"])["membri"].__len__() == 3, "il titolare aggiunge persone al gruppo")

# --- notifiche: silenziate, fuori orario, urgenti
notifiche.clear()
C.silenzia("luca", "tutti", True)
C.manda("capo", "tutti", "Riunione venerdì")
ver(not any(n[0] == "luca" for n in notifiche), "chat silenziata: niente notifica")
C.manda("capo", "tutti", "@Luca serve te")
ver(any(n[0] == "luca" for n in notifiche), "le menzioni arrivano anche da silenziata")
C.silenzia("luca", "tutti", False)
notifiche.clear()
C.in_orario = lambda t, quando=None: False
C.manda("capo", "tutti", "Domani si parte prima")
ver(not any(n[0] in ("luca", "anna") for n in notifiche), "fuori orario i dipendenti non vengono disturbati")
C.manda("capo", "tutti", "Perdita d'acqua da Verdi!", urgente=True)
ver(any(n[0] == "luca" and n[1].startswith("Urgente") for n in notifiche), "l'urgente del titolare arriva sempre")
notifiche.clear()
C.manda("luca", "tutti", "Ci penso io", urgente=True)
ver(not any(n[0] == "anna" for n in notifiche), "un dipendente non può mandare urgenti")
C.in_orario = lambda t, quando=None: True
from zoneinfo import ZoneInfo
roma = ZoneInfo("Europe/Rome")
tt = team.leggi(t["id"])
ver(IN_ORARIO_VERO(tt, datetime(2026, 12, 21, 10, 0, tzinfo=roma)), "lunedì alle 10: in orario")
ver(not IN_ORARIO_VERO(tt, datetime(2026, 12, 20, 10, 0, tzinfo=roma)), "domenica: fuori orario")
ver(not IN_ORARIO_VERO(tt, datetime(2026, 12, 21, 21, 0, tzinfo=roma)), "lunedì alle 21: fuori orario")

# --- ricerca
trovati = C.cerca("anna", "riunione")
ver(len(trovati) == 1 and trovati[0]["nome_conversazione"] == "Tutto il Team", "ricerca nelle chat che si leggono", trovati)
ver(C.cerca("anna", "materiale") != [], "anna ora è nel gruppo e lo trova")
ver(C.cerca("capo", "chiave") == [], "la ricerca non entra nelle chat a due altrui")

# --- bacheca: eventi dei moduli, mai cose riservate
cli = team_schede.aggiungi("luca", "clienti", "clienti", {"nome": "Maria Verdi"})
bacheca = C.leggi("capo", "bacheca")["messaggi"]
ver(any("ha aggiunto «Maria Verdi» in Clienti" in m["testo"] and m["nome"] == "Jack" for m in bacheca), "in bacheca: nuovo cliente", bacheca)
team.cambia_azienda("capo", {"piva": "01234567897", "indirizzo": "Via Roma 1", "cap": "00100", "comune": "Roma"})
p = team_fatture.crea("capo", "preventivo", {"cliente_id": cli["id"], "righe": [{"descrizione": "x", "prezzo": 100}]})
team_fatture.cambia_stato("capo", p["id"], "accettato")
ver(not any("preventivo" in m["testo"].lower() for m in C.leggi("capo", "bacheca")["messaggi"]),
    "le fatture (chiuse ai dipendenti) non finiscono in bacheca")
ver(C.testo_evento(team.leggi(t["id"]), "capo", {"modulo": "clienti", "testo": "ciao"}) == "ciao", "evento con testo")

# --- @Jack e «cosa mi sono perso» (modello finto)
team.ricorda("capo", "Il furgone si ritira alle 7:30")
r = asyncio.run(C.risposta_di_jack("capo", "tutti"))
ver(r["autore"] == "jack" and r["testo"] == "Domani alle 8 da Bianchi, ci va Luca.", "Jack risponde (senza «Jack:» davanti)", r)
sistema = domande[-1][0]["content"]
ver("Rossi Impianti" in sistema and "furgone" in sistema, "Jack sa nome del Team e memoria", sistema[:200])
ver("Riunione venerdì" in domande[-1][1]["content"] and "chiave da 22" not in domande[-1][1]["content"], "legge solo quella chat")
riassunto = asyncio.run(C.cosa_mi_sono_perso("anna"))
ver(riassunto and "Cantiere Verdi" in domande[-1][1]["content"], "cosa mi sono perso: le chat non lette", domande[-1][1]["content"][:200])
C.leggi("anna", "tutti"); C.leggi("anna", g["id"]); C.leggi("anna", d["id"]); C.leggi("anna", "bacheca")
ver(asyncio.run(C.cosa_mi_sono_perso("anna")) == "Niente di nuovo: hai letto tutto.", "tutto letto: niente riassunto")

# --- le rotte
from fastapi.testclient import TestClient
from app import auth, main
cl = TestClient(main.app)
cl.cookies.set(auth.COOKIE_NAME, auth.create_session_token("anna"))
ver(cl.get("/api/team/chat").status_code == 200, "elenco dalle API")
n = cl.get("/api/team/chat/tutti").json()["n"]
r = cl.post("/api/team/chat/tutti", json={"testo": "Dalle API"})
ver(r.status_code == 200 and r.json()["messaggio"]["id"] == n + 1, "manda dalle API")
ver([m["testo"] for m in cl.get(f"/api/team/chat/tutti?dal={n}").json()["messaggi"]] == ["Dalle API"], "aggiornamento dalle API")
ver(cl.get("/api/team/chat/non_letti").json()["non_letti"] >= 0, "non letti dalle API")
ver(cl.get(f"/api/team/chat/{g['id']}").status_code == 200 and cl.get("/api/team/chat/xyz").status_code == 400, "chat altrui o inventate: no")
ver(cl.post("/api/team/chat", json={"azione": "cerca", "testo": "api"}).json()["trovati"], "ricerca dalle API")
ver(TestClient(main.app).get("/api/team/chat").status_code == 401, "senza account niente")

# --- foto: solo quelle caricate in questo Team (l'id finisce nell'indirizzo che si apre sugli schermi degli altri)
import io
from PIL import Image
_f = io.BytesIO()
Image.new("RGB", (40, 30), "red").save(_f, "PNG")
mid = team_schede.salva_file("capo", _f.getvalue(), "foto")
quanti = len(C.leggi("capo", "tutti")["messaggi"])
m = C.manda("capo", "tutti", "", {"id": mid, "nome": "caldaia.jpg", "tipo": "foto", "altro": "x"})
ver(m["file"] == {"id": mid, "nome": "caldaia.jpg", "tipo": "foto"}, "una foto vera parte", m)
altro_team = "tf" + "0" * 8 + "a" * 16
for storto in ("../../../logout", "x", "", None, mid + "/..", mid.upper() + "?a=1", altro_team, "https://altro.esempio/x.png", ["a"], {"a": 1}):
    ver("non si può mandare" in errore(C.manda, "luca", "tutti", "guarda", {"id": storto, "nome": "f", "tipo": "foto"}), f"un indirizzo al posto della foto no: {storto!r}")
ver(len(C.leggi("capo", "tutti")["messaggi"]) == quanti + 1, "e di quelli rifiutati non resta nessun messaggio")
for pagina in ("team-chat.js", "team-schede.js"):
    js = (RADICE / "static" / pagina).read_text(encoding="utf-8")
    ver("/api/team/file/${encodeURIComponent(" in js or '"/api/team/file/" + encodeURIComponent(' in js, f"{pagina}: anche i messaggi di prima aprono solo la foto")
    ver("/api/team/file/${m" not in js and '"/api/team/file/" + f' not in js and '"/api/team/file/" + id' not in js, f"{pagina}: nessun id messo così com'è")

# --- quante volte si chiama Jack: per persona, per Team all'ora e per Team al giorno (20/12)
C.PER_PERSONA_ORA, C.PER_TEAM_ORA, C.PER_TEAM_GIORNO = 1000, 1000, 3
C._chiamate.clear()
ver(all(C._entro_il_limite("tx", f"p{i}") for i in range(3)) and not C._entro_il_limite("tx", "p9"),
    "tetto al giorno per Team, anche con persone diverse")
ver(C._entro_il_limite("ty", "p9"), "un altro Team non ne risente")
C.PER_PERSONA_ORA, C.PER_TEAM_ORA, C.PER_TEAM_GIORNO = 20, 60, 200
C._chiamate.clear()

print(f"\n{conti['ok']} ok, {conti['fail']} falliti")
sys.exit(1 if conti["fail"] else 0)
