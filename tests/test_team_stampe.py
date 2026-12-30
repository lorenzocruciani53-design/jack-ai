"""Jack Team, le schede in PDF (app/team_stampe.py): rapportino con foto e firma, registro HACCP, dichiarazione di conformita',
campi riservati, altri Team, elenchi lunghi, indirizzi della pagina e strumento di Jack."""
import io
import os
import pathlib
import re
import sys
import tempfile

RADICE = pathlib.Path(__file__).resolve().parent.parent
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="0", DATI_LOCALI_DIR=tempfile.mkdtemp(),
                  SECRET_KEY="k", OPENROUTER_API_KEY="", JACK_PERSONALE="", JACK_SFONDO="", PIANI_ASSEGNATI="")
sys.path.insert(0, str(RADICE))
import pypdf
from PIL import Image

from app import team, team_catalogo, team_jack as J, team_schede as S, team_stampe as P, users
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


def testo(dati: bytes) -> str:
    return " ".join(" ".join(p.extract_text() for p in pypdf.PdfReader(io.BytesIO(dati)).pages).split())


def immagine(w, h, formato):
    uscita = io.BytesIO()
    Image.new("RGBA" if formato == "PNG" else "RGB", (w, h), (0, 0, 0, 0) if formato == "PNG" else (90, 140, 190)).save(uscita, formato)
    return uscita.getvalue()


for u in ("capo", "garzone", "estraneo"):
    users.registra(u, f"{u}@esempio.it", "password123", confermata=True)
t = team.crea("capo", "Rossi Impianti", "azienda", "caldaie", {"ragione_sociale": "Rossi Impianti srl", "piva": "01234567897", "comune": "Roma"})
team._aggiungi_membro(t["id"], "garzone", "dipendente")
team.crea("estraneo", "Altri", "azienda", "ristoranti", {})
cl = S.aggiungi("capo", "clienti", "clienti", {"nome": "Officina Verdolini", "affidabilita": "paga sempre tardi", "indirizzo": "Via Verdi 5"})["id"]
team.cambia_moduli("capo", accendi=list(team_catalogo.MODULI))
imp = S.aggiungi("capo", "impianti", "impianti", {"descrizione": "Caldaia Alfa 24", "matricola": "X99", "cliente": cl})["id"]

# --- il rapportino
foto, firma = S.salva_file("capo", immagine(1200, 900, "JPEG"), "foto"), S.salva_file("capo", immagine(600, 200, "PNG"), "firma")
r = S.aggiungi("capo", "rapportini", "rapportini", {"data": "2026-12-20", "cliente": cl, "lavoro": "Cambiato il filtro perché era sporco: 12 €", "ore": 2.5,
                                                    "foto": [foto, foto, foto], "firma": firma, "da_fatturare": True})["id"]
nome, dati = P.riga("capo", "rapportini", "rapportini", r)
x = testo(dati)
ver(all(p in x for p in ("Rossi Impianti srl", "Officina Verdolini", "perché era sporco: 12 €", "2,5", "20/12/2026", "Firma del cliente")), "rapportino: azienda, cliente, lavoro, ore, data, firma", x)
ver("fatturare" not in x, "«da fatturare» e' una cosa nostra: nel foglio del cliente non c'e'", x)
ver(dati.count(b"/Subtype /Image") == 4, "tre foto e la firma nel file", dati.count(b"/Subtype /Image"))
ver(nome.endswith(".pdf") and re.fullmatch(r"[A-Za-z0-9_]+\.pdf", nome), "nome del file senza segni strani", nome)

# --- la dichiarazione di conformita'
c = S.aggiungi("capo", "certificati", "certificati", {"tipo": "Dichiarazione di conformità", "cliente": cl, "impianto": imp, "rilasciato": "2026-12-21"})["id"]
x = testo(P.riga("capo", "certificati", "certificati", c)[1])
ver(all(p in x for p in ("37", "Rossi Impianti srl", "01234567897", "Officina Verdolini", "Via Verdi 5", "Caldaia Alfa 24", "matricola X99", "21/12/2026")), "dichiarazione coi dati di azienda, cliente e impianto", x)
ver("[X]" not in x.upper().replace("[ ]", "") and x.count("[") >= 15, "le caselle restano vuote: le dichiara il tecnico", x)
altro = S.aggiungi("capo", "certificati", "certificati", {"tipo": "Collaudo", "cliente": cl})["id"]
ver("Collaudo" in testo(P.riga("capo", "certificati", "certificati", altro)[1]), "gli altri certificati hanno il foglio normale")

# --- chi vede cosa
ver("paga sempre tardi" in testo(P.riga("capo", "clienti", "clienti", cl)[1]), "chi gestisce vede anche i campi riservati")
suo = "" if (e := errore(P.elenco, "garzone", "clienti", "clienti")) else testo(P.elenco("garzone", "clienti", "clienti")[1])
ver("Verdolini" in suo and "paga sempre tardi" not in suo, "il dipendente stampa l'elenco senza i campi riservati", e or suo)
ver("tardi" not in testo(P.riga("garzone", "clienti", "clienti", cl)[1]), "neanche nel foglio della riga")
ver(errore(P.riga, "estraneo", "clienti", "clienti", cl) and errore(P.riga, "estraneo", "rapportini", "rapportini", r), "un altro Team non stampa le righe di questo")
ver(errore(P.riga, "capo", "clienti", "clienti", "nonesiste"), "una riga che non c'e' lo dice")

# --- il registro
for i in range(140):
    S.aggiungi("estraneo", "haccp", "registro", {"quando": f"2026-12-{i % 24 + 1:02}T09:00", "controllo": "Temperatura frigo", "valore": f"{i} gradi", "conforme": i != 7})
nome, dati = P.elenco("estraneo", "haccp", "registro")
x = testo(dati)
pagine = len(pypdf.PdfReader(io.BytesIO(dati)).pages)
ver("140 righe" in x and all(f"{i} gradi" in x for i in (0, 70, 139)), "registro HACCP con tutte le righe", x[:300])
ver(pagine > 2 and x.count("Valore o esito") == pagine, "l'intestazione si ripete su ogni pagina", (pagine, x.count("Valore o esito")))
ver(" NO" in x and "Firma del responsabile" in x, "il controllo non conforme si vede, e c'e' il posto per la firma")
ver("Nessuna riga" in testo(P.elenco("capo", "rapportini", "rapportini", "zzz")[1]), "un elenco vuoto si stampa lo stesso")

# --- ogni scheda di ogni modulo si stampa, anche vuota
for m, d in team_catalogo.MODULI.items():
    for s in d.get("schede", {}):
        if m in team.di("capo")["moduli"]:
            ver(P.elenco("capo", m, s)[1][:4] == b"%PDF", f"si stampa {m}.{s}")

# --- la pagina e Jack
from fastapi.testclient import TestClient  # noqa: E402

from app import main  # noqa: E402
with TestClient(main.app) as w:
    ver(w.get(f"/team/pdf/rapportini/rapportini/{r}").status_code == 401, "senza accesso niente PDF")
    w.post("/api/login", json={"username": "capo", "password": "password123"})
    a = w.get(f"/team/pdf/rapportini/rapportini/{r}")
    if a.status_code == 401:
        from app import rotte_team
        rotte_team._require_user = lambda request: "capo"
        a = w.get(f"/team/pdf/rapportini/rapportini/{r}")
    ver(a.status_code == 200 and a.headers["content-type"] == "application/pdf" and "no-store" in a.headers["cache-control"], "il PDF arriva dalla pagina", a.status_code)
    ver(w.get("/team/pdf/rapportini/rapportini?cerca=Verdolini").content[:4] == b"%PDF", "l'elenco, anche cercato")
    ver(w.get("/team/pdf/inventato/x").status_code == 400, "un modulo inventato riceve un errore in parole")

ver(f"/team/pdf/rapportini/rapportini/{r})" in J.esegui("team_schede", {"azione": "pdf", "modulo": "rapportini", "scheda": "rapportini", "id": "Verdolini"}, "capo"), "Jack trova il rapportino dal nome del cliente")
ver("/team/pdf/rapportini/rapportini)" in J.esegui("team_schede", {"azione": "pdf", "modulo": "rapportini", "scheda": "rapportini"}, "capo"), "senza id: tutto l'elenco")
p = J.esegui("team_documenti", {"azione": "crea", "cliente": "Officina Verdolini", "righe": [{"descrizione": "Filtro", "quantita": 1, "prezzo": 50}]}, "capo")
link = re.search(r"/team/pdf/documento/(\w+)", p)
ver(link and link[1] in J.esegui("team_documenti", {"azione": "pdf", "id": "Verdolini"}, "capo"), "il preventivo ha il suo PDF, appena creato e dopo", p)
ver("Di quale" in J.esegui("team_documenti", {"azione": "pdf", "id": "Nessuno"}, "capo"), "un documento che non c'e' non riceve un link")

# --- «stampami il rapportino di Verdolini», senza passare dall'AI
ver(r in P.pronta("Fammi il PDF del rapportino di Verdolini", "capo"), "il rapportino del cliente", P.pronta("Fammi il PDF del rapportino di Verdolini", "capo"))
ver(r in P.pronta("stampami l'ultimo rapportino", "capo"), "l'ultimo rapportino")
ver("rapportini/rapportini)" in P.pronta("stampami i rapportini", "capo"), "tutti i rapportini: l'elenco")
ver(f"certificati/certificati/{c}" in P.pronta("Preparami la dichiarazione di conformità per l'impianto di Verdolini in PDF", "capo"), "la dichiarazione di conformita'")
ver("haccp/registro" in P.pronta("Stampami il registro HACCP", "estraneo"), "il registro HACCP")
ver(link and link[1] in P.pronta("mi dai il pdf del preventivo di Verdolini?", "capo"), "il preventivo")
for frase in ("Fammi il PDF del rapportino di Bianchi", "Scrivi un modello di rapportino in PDF", "Come si stampa il registro HACCP?", "Preparami in PDF una guida per la caldaia", "Fammi il preventivo per Verdolini, 3 filtri a 40 €, in PDF",
              "Che turni ci sono domani?", "Fammi un rapportino vuoto in PDF", "Manda il rapportino di Verdolini per mail in pdf"):
    ver(P.pronta(frase, "capo") == "", f"ci pensa Jack: {frase}", P.pronta(frase, "capo"))
ver("Rossi Impianti srl" in J.per_jack("capo") and "P.IVA 01234567897" in J.per_jack("capo") and "IBAN" not in P.chi_siamo(t), "Jack sa i dati dell'azienda da mettere nei contratti")
turno = {"azione": "aggiungi", "modulo": "turni", "scheda": "turni", "valori": {"persona": "capo"}}
ver(P.non_chiesto("team_schede", turno, "Fammi in PDF un manuale di pulizia con i turni di ogni giorno"), "un manuale coi turni non scrive un turno vero")
ver(not P.non_chiesto("team_schede", turno, "Segna il turno di Piero domani e fammi il PDF"), "se lo chiede si scrive")
ver(not P.non_chiesto("team_schede", turno, "Metti Piero di turno sabato"), "senza documento si scrive come sempre")
dic = {"azione": "aggiungi", "modulo": "certificati", "valori": {"tipo": "Dichiarazione di conformità", "rilasciato": "2026-12-20"}}
ver(not P.non_chiesto("team_schede", dic, "Preparami la dichiarazione di conformità di Verdolini in PDF") and "rilasciato" not in dic["valori"], "la data che nessuno ha detto resta in bianco")
dic["valori"]["rilasciato"] = "2026-12-25"
ver(not P.non_chiesto("team_schede", dic, "Prepara la dichiarazione di Verdolini con la data di oggi") and dic["valori"]["rilasciato"] == "2026-12-25", "quella che ha detto resta")
ver(P.pronta("Stampami il rapportino di Verdolini", "nessuno") == "", "chi non e' in un Team non riceve niente")

print(conti)
sys.exit(1 if conti["fail"] else 0)
