"""Jack Team, le schede dei moduli (app/team_schede.py): campi controllati, riservati nascosti a chi «usa»,
solo le proprie righe nei turni, registro, scadenze e «Fatto» che sposta la prossima, procedure, Excel e CSV
avanti e indietro, foto del Team e non di altri, le API."""
import io
import os
import pathlib
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parent.parent
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="0", DATI_LOCALI_DIR=tempfile.mkdtemp(),
                  SECRET_KEY="k", OPENROUTER_API_KEY="", JACK_PERSONALE="", JACK_SFONDO="", PIANI_ASSEGNATI="")
sys.path.insert(0, str(RADICE))
from datetime import date, timedelta

from app import team, team_schede as S, users
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702

conti = {"ok": 0, "fail": 0}


def ver(c, m, extra=""):
    conti["ok" if c else "fail"] += 1
    print("OK  " if c else "FAIL", m, "" if c else extra)


def errore(f, *a):
    try:
        f(*a)
    except ValueError as exc:
        return str(exc)
    return ""


for u in ("capo", "garzone", "altro_capo"):
    users.registra(u, f"{u}@esempio.it", "password123", confermata=True)
t = team.crea("capo", "Ricambi Neri", "azienda", "ricambi")
team._aggiungi_membro(t["id"], "garzone", "dipendente")
team.cambia_moduli("capo", ["turni", "manutenzioni", "cantieri", "impianti"], [])

# --- valori controllati
ver(S.pulisci_valore({"tipo": "euro"}, "1.234,50") == 1234.5, "euro all'italiana")
ver(S.pulisci_valore({"tipo": "data"}, "05/03/2027") == "2027-03-05", "data gg/mm/aaaa")
ver(S.pulisci_valore({"tipo": "scelta", "opzioni": ["Privato", "Azienda"]}, "azienda") == "Azienda", "scelta senza badare alle maiuscole")
ver(S.pulisci_valore({"tipo": "spunta"}, "sì") is True, "spunta da «sì»")
ver("non è un numero" in errore(S.pulisci_valore, {"tipo": "numero"}, "tre"), "numero sbagliato")

# --- aggiungi, campi riservati
a = S.aggiungi("capo", "magazzino", "articoli", {"codice": "F12", "descrizione": "Filtro olio Panda", "quantita": "4",
                                                 "minimo": 2, "valore": "3,20", "fornitore": "Rossi spa"})
ver(a["valori"]["valore"] == 3.2 and a["valori"]["fornitore"] == "Rossi spa", "il titolare scrive anche i campi riservati")
vista_g = S.elenca("garzone", "magazzino", "articoli")
ver(vista_g["totale"] == 1 and "valore" not in vista_g["righe"][0]["valori"] and "fornitore" not in vista_g["righe"][0]["valori"],
    "il dipendente non vede valore e fornitore")
ver(all(c["id"] not in ("valore", "fornitore") for c in S.schede_del_modulo("garzone", "magazzino")[0]["campi"]),
    "e non vede neanche i campi nel modulo")
S.modifica("garzone", "magazzino", "articoli", a["id"], {"quantita": 3, "valore": 0, "fornitore": "furbo"})
r = S.leggi_riga("capo", "magazzino", "articoli", a["id"])["valori"]
ver(r["quantita"] == 3 and r["valore"] == 3.2 and r["fornitore"] == "Rossi spa", "chi usa cambia la quantità ma non i riservati")
ver("Descrizione: manca" in errore(S.aggiungi, "capo", "magazzino", "articoli", {"codice": "X"}), "campo obbligatorio")
ver("permesso" in errore(S.elimina, "garzone", "magazzino", "articoli", a["id"]), "chi usa non elimina")
ver("non è tra i tuoi" in errore(S.elenca, "garzone", "conti", "movimenti"), "moduli senza permesso: niente")
ver("non è tra i tuoi" in errore(S.elenca, "altro_capo", "magazzino", "articoli") or "Non sei in un Team" in errore(S.elenca, "altro_capo", "magazzino", "articoli"),
    "chi è fuori dal Team: niente")
ver(S.elenca("capo", "magazzino", "articoli", cerca="panda filtro")["totale"] == 1 and S.elenca("capo", "magazzino", "articoli", cerca="frizione")["totale"] == 0,
    "ricerca con più parole")
S.modifica("capo", "magazzino", "articoli", a["id"], {"posizione": "", "foto": [], "compatibile": ""})
reg = S.registro("capo", "magazzino", "articoli")
ver(not any("Dove si trova" in x["cosa"] or "Foto" in x["cosa"] for x in reg), "campi vuoti rimasti vuoti: nessun cambio nel registro", reg)
ver(any("aggiunto" in x["cosa"] for x in reg) and any("Quantità" in x["cosa"] for x in reg), "registro: chi ha aggiunto e cambiato cosa", reg)

# --- riferimenti e nomi
c = S.aggiungi("capo", "clienti", "clienti", {"nome": "Officina Bianchi", "telefono": "333 1234567"})
imp = S.aggiungi("capo", "impianti", "impianti", {"descrizione": "Compressore", "cliente": c["id"]})
el = S.elenca("capo", "impianti", "impianti")
ver(el["etichette"].get(c["id"]) == "Officina Bianchi", "il riferimento al cliente mostra il nome")
ver(S.scelte_rif("garzone", "clienti.clienti")[0]["nome"] == "Officina Bianchi", "scelte per il campo cliente")

# --- turni: chi usa vede solo i suoi
S.aggiungi("capo", "turni", "turni", {"persona": "capo", "giorno": "2027-01-04", "orario": "8-17"})
S.aggiungi("garzone", "turni", "turni", {"persona": "capo", "giorno": "2027-01-05", "orario": "9-13"})
ver(S.elenca("garzone", "turni", "turni")["totale"] == 1, "il dipendente vede solo i suoi turni")
ver(S.elenca("capo", "turni", "turni")["totale"] == 2, "il titolare li vede tutti")
ver(S.elenca("garzone", "turni", "turni")["righe"][0]["valori"]["persona"] == "garzone", "chi usa scrive solo per sé")

# --- scadenze e «Fatto»
oggi = S.oggi_in_italia()  # il giorno italiano, come nel codice: date.today() su un PC in un altro fuso e' un altro giorno
man = S.aggiungi("capo", "manutenzioni", "piani", {"cosa": "Cambio filtri", "cliente": c["id"], "ogni_mesi": 6,
                                                   "prossima": (oggi + timedelta(days=5)).isoformat()})
S.aggiungi("capo", "manutenzioni", "piani", {"cosa": "Lontana", "prossima": (oggi + timedelta(days=90)).isoformat()})
sc = S.scadenze(team.di("capo"))
ver(len([x for x in sc if x["modulo"] == "manutenzioni"]) == 1 and sc[0]["mancano"] == 5 and sc[0]["richiamo"],
    "solo la manutenzione dentro il preavviso", sc)
ver(len([x for x in S.scadenze(team.di("capo"), username="garzone") if x["modulo"] == "manutenzioni"]) == 1,
    "il dipendente vede le scadenze dei moduli che usa")
team.cambia_permesso("capo", "garzone", "manutenzioni", "niente")
ver(not [x for x in S.scadenze(team.di("capo"), username="garzone") if x["modulo"] == "manutenzioni"],
    "e non quelle dei moduli che non vede")
team.cambia_permesso("capo", "garzone", "manutenzioni", "")
fatta = S.segna_fatto("capo", "manutenzioni", "piani", man["id"])
ver(fatta["valori"]["ultima"] == oggi.isoformat() and fatta["valori"]["prossima"] == S._piu_mesi(oggi, 6).isoformat(),
    "«Fatto»: ultima oggi, prossima tra 6 mesi")
ver(S._piu_mesi(date(2027, 1, 31), 1) == date(2027, 2, 28), "31 gennaio + 1 mese = 28 febbraio")
ver("non c'è una scadenza" in errore(S.segna_fatto, "capo", "magazzino", "articoli", a["id"]), "«Fatto» solo dove si ripete")

# --- procedure
cant = S.aggiungi("capo", "cantieri", "cantieri", {"nome": "Via Roma 3"})
for i in range(5):
    r = S.spunta_procedura("capo", "cantieri", "cantieri", cant["id"], "Chiusura cantiere", i, True)
ver(r["procedure"]["Chiusura cantiere"] == [True] * 5, "procedura spuntata tutta")
ver("Passo" in errore(S.spunta_procedura, "capo", "cantieri", "cantieri", cant["id"], "Chiusura cantiere", 9, True), "passo che non c'è")

# --- CSV ed Excel
csv_dati = "Codice;Descrizione;Qtà;Prezzo acquisto;Note\nA1;Pastiglie freno;10;12,50;\nA2;;3;;riga senza descrizione\nA3;Candela;abc;1;\n".encode("cp1252")
ant = S.anteprima_import("capo", "magazzino", "articoli", csv_dati, "listino.csv")
ver(ant["righe"] == 3 and ant["abbinamento"].get("0") == "codice" and ant["abbinamento"].get("1") == "descrizione", "anteprima e colonne abbinate", ant["abbinamento"])
ver(ant["abbinamento"].get("2") == "quantita", "«Qtà» riconosciuta come quantità", ant["abbinamento"])
esito = S.importa("capo", "magazzino", "articoli", csv_dati, {"0": "codice", "1": "descrizione", "2": "quantita", "3": "valore"}, "x.csv")
ver(esito["aggiunte"] == 1 and esito["saltate"] == 2 and len(esito["motivi"]) == 2, "righe buone dentro, sbagliate saltate con il motivo", esito)
ver("permesso" in errore(S.anteprima_import, "garzone", "magazzino", "articoli", csv_dati), "importa solo chi gestisce")
xlsx = S.esporta("capo", "magazzino", "articoli")
from openpyxl import load_workbook
ws = load_workbook(io.BytesIO(xlsx)).active
ver(ws.cell(1, 1).value == "Codice" and ws.max_row == 3, "export in Excel", ws.max_row)
esito = S.importa("capo", "magazzino", "articoli", xlsx, {"0": "codice", "1": "descrizione"}, "x.xlsx")
ver(esito["aggiunte"] == 2, "e il suo Excel si reimporta", esito)

# --- foto: solo del proprio Team
from PIL import Image
buf = io.BytesIO()
Image.new("RGB", (3000, 2000), (10, 200, 10)).save(buf, "JPEG")
fid = S.salva_file("garzone", buf.getvalue(), "foto")
ver(S.leggi_file("capo", fid)[0] == "image/jpeg", "foto del Team")
ver(max(Image.open(io.BytesIO(S.leggi_file("capo", fid)[1])).size) == 1600, "rimpicciolita a 1600")
team.crea("altro_capo", "Altro", "soci", "bar")
ver(S.leggi_file("altro_capo", fid) is None, "un altro Team non la vede")
ver(S.pulisci_valore({"tipo": "foto"}, [fid, "../../etc", "x"]) == [fid], "solo id di file validi")

# --- Team fermo: si legge ma non si scrive
from datetime import datetime, timezone
team.cambia(t["id"], lambda x: x.__setitem__("prova_fino", "2020-01-01T00:00:00+00:00"))
ver("fermo" in errore(S.aggiungi, "capo", "clienti", "clienti", {"nome": "Nuovo"}), "Team fermo: niente righe nuove")
ver(S.elenca("capo", "clienti", "clienti")["totale"] == 1, "ma i dati si leggono")
team.cambia(t["id"], lambda x: x.__setitem__("prova_fino", datetime(2099, 1, 1, tzinfo=timezone.utc).isoformat()))

# --- API
from fastapi.testclient import TestClient
from app import auth, main

cl = TestClient(main.app)
cl.cookies.set(auth.COOKIE_NAME, auth.create_session_token("garzone"))
ver(cl.get("/api/team/schede/magazzino").status_code == 200, "GET schede")
r = cl.post("/api/team/righe/clienti/clienti", json={"azione": "aggiungi", "valori": {"nome": "Mario", "condizioni": "60 giorni"}})
ver(r.status_code == 200 and "condizioni" not in r.json()["riga"]["valori"], "POST aggiungi da dipendente (senza riservati)")
ver(cl.get("/api/team/righe/clienti/clienti?cerca=mario").json()["totale"] == 1, "GET righe con ricerca")
ver(cl.get("/api/team/esporta/magazzino/articoli").status_code == 400, "export negato a chi usa")
ver(cl.get("/api/team/oggi").status_code == 200, "GET oggi")
ver(cl.get(f"/api/team/file/{fid}").status_code == 200, "GET foto")
r = cl.post("/api/team/importa/magazzino/articoli", content=csv_dati)
ver(r.status_code == 400, "importa negato a chi usa")

# --- avvisi delle scadenze: una volta al giorno, in orario di lavoro (20/12)
from app import push, team_chat
avvisi = []
vero_push, vero_orario = push.manda, team_chat.in_orario
push.manda = lambda u, ti, co, url="/", extra=None: avvisi.append((u, co, url)) or 1
S.aggiungi("capo", "manutenzioni", "piani", {"cosa": "Caldaia Verdi", "prossima": S.oggi_in_italia().isoformat()})
team_chat.in_orario = lambda t: False
ver(S.avvisa_scadenze(team.di("capo")) == 0 and not avvisi, "fuori orario: nessun avviso")
team_chat.in_orario = lambda t: True
ver(S.avvisa_scadenze(team.di("capo")) >= 1 and any(u == "capo" and "Caldaia Verdi" in co and url == "/team#modulo/manutenzioni"
                                                     for u, co, url in avvisi), "in orario: avviso della scadenza di oggi", avvisi)
n = len(avvisi)
ver(S.avvisa_scadenze(team.di("capo")) == 0 and len(avvisi) == n, "lo stesso giorno non si ripete")
push.manda, team_chat.in_orario = vero_push, vero_orario

print(f"\n{conti['ok']} ok, {conti['fail']} falliti")
sys.exit(0 if not conti["fail"] else 1)
