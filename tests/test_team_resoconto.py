"""Jack Team, resoconto del mese ed esportazione completa (app/team_resoconto.py): numeri misurati (fatturato,
incassato, recuperato dopo un sollecito, preventivi, schede, Tavoli), stima del tempo dichiarata, avviso una volta
sola nei primi giorni del mese, chi puo' vedere ed esportare, e cosa NON finisce nell'archivio (chat private degli
altri, Tavoli a cui non si e' partecipato)."""
import asyncio
import io
import os
import pathlib
import sys
import tempfile
import zipfile

RADICE = pathlib.Path(__file__).resolve().parent.parent
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="0", DATI_LOCALI_DIR=tempfile.mkdtemp(),
                  SECRET_KEY="k", OPENROUTER_API_KEY="", JACK_PERSONALE="", JACK_SFONDO="", PIANI_ASSEGNATI="")
sys.path.insert(0, str(RADICE))
from datetime import date

from app import ai_router, push, team, team_chat, team_fatture as F, team_resoconto as R, team_schede as S, team_tavoli, users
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
push.manda = lambda u, ti, co, url="/", extra=None: notifiche.append((u, co, url)) or 1


async def finto(messaggi, riservata=False):
    if "SOLO come JSON" in messaggi[0]["content"]:
        return '{"riassunto": "ok", "proposte": [{"titolo": "Sì", "pro": [], "contro": []}], "compiti": []}'
    return "Va bene."
ai_router.chiamata_di_servizio = finto

for u in ("capo", "garzone", "socio2"):
    users.registra(u, f"{u}@esempio.it", "password123", confermata=True)
AZIENDA = {"ragione_sociale": "Rossi Impianti srl", "piva": "01234567897", "regime": "ordinario", "indirizzo": "Via Roma 1",
           "cap": "00100", "comune": "Roma", "provincia": "RM", "iban": "IT60X0542811101000000123456", "email": "info@rossi.it"}
t = team.crea("capo", "Rossi Impianti", "azienda", "caldaie", AZIENDA)
team._aggiungi_membro(t["id"], "garzone", "dipendente")
cliente = S.aggiungi("capo", "clienti", "clienti", {"nome": "Officina Bianchi", "tipo": "Azienda", "piva": "12345678903",
                                                     "indirizzo": "Via Verdi 5, 20100 Milano (MI)", "sdi": "ABC1234"})
righe = [{"descrizione": "Caldaia", "quantita": 1, "prezzo": 1000, "iva": 22}]
p = F.crea("capo", "preventivo", {"cliente_id": cliente["id"], "righe": righe})
F.cambia_stato("capo", p["id"], "accettato")
f = F.emetti("capo", F.da_preventivo("capo", p["id"])["id"])
F.segna_proposta("capo", "sollecito:" + f["id"], "fatto")
F.segna_pagamento("capo", f["id"], 500)
v = team_tavoli.apri("capo", "Prendiamo un apprendista?", ["garzone"], giri=1)
asyncio.run(team_tavoli.esegui_giri(t["id"], v["id"]))
team_tavoli.decidi("capo", v["id"], 0)
segreto = team_tavoli.apri("capo", "Aumento a Mario, ne parliamo da soli?", ["garzone"], giri=1)  # il capo c'e'
team_chat.manda("capo", "tutti", "Domani si parte alle 8")
chat_due = team_chat.apri_a_due("garzone", "capo")
team_chat.manda("garzone", chat_due["id"], "Posso uscire prima venerdì?")

mese = date.today().strftime("%Y-%m")
r = R.resoconto("capo", mese)
ver(r["soldi"]["fatturato"] == 1000 and r["soldi"]["incassato"] == 500, "fatturato e incassato", r.get("soldi"))
ver(r["soldi"]["recuperato"] == 500 and r["soldi"]["solleciti"] == 1, "recuperato dopo il sollecito")
ver(r["soldi"]["preventivi"] == 1 and r["soldi"]["accettati"] == 1, "preventivi accettati")
ver(any(x["scheda"] == "Clienti" and x["nuove"] == 1 for x in r["schede"]), "schede nuove per modulo", r["schede"])
ver(r["tavoli"]["decisi"] == 1, "Tavoli decisi")
ver(r["stima_ore"] > 0 and "Stima" in r["stima_come"], "la stima del tempo è dichiarata come stima")
ver("costo" not in r, "nessun costo senza abbonamento")
ver("gestisce" in errore(R.resoconto, "garzone"), "il dipendente non vede il resoconto")
ver(R.resoconto("capo", "boh")["mese"] != "boh", "mese non valido: il mese scorso")

# --- in «Oggi» nei primi 7 giorni, con una notifica sola
R._oggi = lambda: date(2027, 1, 3)
t2 = team.cambia(t["id"], lambda x: x.__setitem__("creato", "2026-11-02T10:00:00+00:00"))
notifiche.clear()
o = R.per_oggi("capo")
ver(o and o["mese"] == "2026-12", "il 3 gennaio: resoconto di dicembre", o)
R.per_oggi("capo")
ver(len([n for n in notifiche if "resoconto" in n[1]]) == 1 and notifiche[0][0] == "capo", "una notifica sola, a chi gestisce", notifiche)
ver(R.per_oggi("garzone") is None, "il dipendente no")
ver(t["id"] in team.tutti_gli_id(), "il Team è nell'elenco per i giri del server")
from app import main as _main
team.cambia(t["id"], lambda x: x.pop("resoconto_avvisato", None))
notifiche.clear()
_main._giro_team()
ver(len([n for n in notifiche if "resoconto" in n[1]]) == 1, "il giro del server avvisa il primo del mese anche senza aprire l'app", notifiche)
_main._giro_team()
ver(len([n for n in notifiche if "resoconto" in n[1]]) == 1, "e una volta sola")
R._oggi = lambda: date(2027, 1, 12)
ver(R.per_oggi("capo") is None, "dopo il 7 non c'è più")

# --- esportazione
ver("gestisce" in errore(R.esporta, "garzone"), "il dipendente non esporta")
nome, dati = R.esporta("capo")
z = zipfile.ZipFile(io.BytesIO(dati))
nomi = z.namelist()
ver(nome.endswith(".zip") and "LEGGIMI.txt" in nomi, "archivio con LEGGIMI", nomi)
ver(any(n.startswith("Schede/") and n.endswith(".xlsx") for n in nomi), "Excel delle schede")
ver(sum(n.startswith("Documenti/") and n.endswith(".pdf") for n in nomi) == 2, "PDF di preventivo e fattura")
ver(any(n.startswith("Fattura elettronica/") and n.endswith(".xml") for n in nomi), "XML della fattura")
ver(any("apprendista" in n for n in nomi), "verbale del Tavolo")
chat = [n for n in nomi if n.startswith("Chat/")]
testi = "".join(z.read(n).decode("utf-8") for n in chat)
ver("Domani si parte" in testi and "uscire prima" in testi, "le chat che il titolare legge (anche la sua a due)")
from openpyxl import load_workbook
wb = load_workbook(io.BytesIO(z.read(next(n for n in nomi if "Clienti" in n))))
ver(wb.active.cell(2, 1).value == "Officina Bianchi", "l'Excel ha i dati", wb.active.cell(2, 1).value)
ver(len(nomi) == len({n.lower() for n in nomi}), "nessun nome doppio nell'archivio", nomi)
from app import team_schede
ver(team_schede.cella_excel("=HYPERLINK(\"x\")") == "'=HYPERLINK(\"x\")" and team_schede.cella_excel("a\x01b") == "ab"
    and team_schede.cella_excel(5) == 5, "Excel: niente formule né caratteri di controllo dai dati")

# Un socio non vede le chat a due degli altri, ne' i Tavoli a cui non ha partecipato
soci = team.crea("socio2", "Studio", "soci", "commercialisti")
users.registra("socio3", "s3@esempio.it", "password123", confermata=True)
users.registra("socio4", "s4@esempio.it", "password123", confermata=True)
team._aggiungi_membro(soci["id"], "socio3", "socio")
team._aggiungi_membro(soci["id"], "socio4", "socio")
privata = team_chat.apri_a_due("socio3", "socio4")
team_chat.manda("socio3", privata["id"], "Questo non lo deve leggere socio2")
w = team_tavoli.apri("socio3", "Cambiamo commercialista di riferimento?", ["socio4"], giri=1)
_, dati = R.esporta("socio2")
z = zipfile.ZipFile(io.BytesIO(dati))
tutto = "".join(z.read(n).decode("utf-8", "ignore") for n in z.namelist() if n.endswith(".txt"))
ver("non lo deve leggere" not in tutto, "la chat privata di altri non c'è")
ver(not any("commercialista" in n for n in z.namelist()), "il Tavolo degli altri non c'è")

# --- rotte
from fastapi.testclient import TestClient
from app import auth, main
cl = TestClient(main.app)
cl.cookies.set(auth.COOKIE_NAME, auth.create_session_token("capo"))
risp = cl.get("/api/team/esporta")
ver(risp.status_code == 200 and risp.headers["content-type"] == "application/zip", "esportazione dalle API")
ver(cl.get(f"/api/team/resoconto?mese={mese}").json()["mese"] == mese, "resoconto dalle API")
ver("resoconto" in cl.get("/api/team/oggi").json(), "«Oggi» porta il resoconto")

print(f"\n{conti['ok']} ok, {conti['fail']} falliti")
sys.exit(1 if conti["fail"] else 0)
