"""Jack Team, preventivi e fatture (app/team_fatture.py): conti (IVA, sconto, bollo, ritenuta, forfettario),
numerazione senza buchi, fattura emessa che non si tocca, nota di credito, incassi, pagina del cliente che accetta,
PDF col logo e il QR, file XML della fattura elettronica, import dello storico, solleciti proposti, permessi."""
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
from datetime import date, timedelta
from xml.etree import ElementTree as ET

from app import team, team_fatture as F, team_schede as S, users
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


for u in ("capo", "garzone", "estraneo"):
    users.registra(u, f"{u}@esempio.it", "password123", confermata=True)
AZIENDA = {"ragione_sociale": "Rossi Impianti srl", "piva": "01234567897", "regime": "ordinario",
           "indirizzo": "Via Roma 1", "cap": "00100", "comune": "Roma", "provincia": "RM",
           "iban": "IT60X0542811101000000123456", "email": "info@rossi.it"}
t = team.crea("capo", "Rossi Impianti", "azienda", "caldaie", AZIENDA)
team._aggiungi_membro(t["id"], "garzone", "dipendente")
cliente = S.aggiungi("capo", "clienti", "clienti", {"nome": "Officina Bianchi", "tipo": "Azienda", "piva": "12345678903",
                                                     "indirizzo": "Via Verdi 5, 20100 Milano (MI)", "sdi": "ABC1234",
                                                     "email": "bianchi@esempio.it"})

# --- conti
doc = {"righe": [{"descrizione": "a", "quantita": 2, "prezzo": 100, "iva": 22},
                 {"descrizione": "b", "quantita": 1, "prezzo": 50, "iva": 10, "sconto": 10}]}
tot = F.totali(doc)
ver(tot["imponibile"] == 245.0, "imponibile con lo sconto", tot)
ver(tot["iva"] == 48.5, "IVA 22% + 10%", tot)
ver(tot["totale"] == 293.5 and tot["bollo"] == 0, "totale, niente bollo con l'IVA", tot)
tot = F.totali(doc, "forfettario")
ver(tot["iva"] == 0 and tot["bollo"] == 2.0 and tot["totale"] == 247.0, "forfettario: niente IVA, bollo da 2 €", tot)
ver(F.totali({"righe": [{"descrizione": "x", "quantita": 1, "prezzo": 70, "iva": 0}]}, "forfettario")["bollo"] == 0,
    "sotto 77,47 € niente bollo")
tot = F.totali({**doc, "ritenuta": {"aliquota": 20}})
ver(tot["ritenuta"] == 49.0 and tot["da_pagare"] == 244.5, "ritenuta del 20% tolta da quanto si paga", tot)
ver(F.euro(1234.5) == "1.234,50 €", "euro all'italiana")
ver(F._dividi_indirizzo("Via Verdi 5, 20100 Milano (MI)") == {"indirizzo": "Via Verdi 5", "cap": "20100", "comune": "Milano", "provincia": "MI"},
    "indirizzo diviso in via, CAP, comune, provincia")

# --- preventivo: numero subito, il dipendente non puo' (fatture = niente per i dipendenti)
ver("non sono tra i tuoi moduli" in errore(F.crea, "garzone", "preventivo", {}), "dipendente senza il modulo fatture")
ver("Non sei in un Team" in errore(F.elenco, "estraneo"), "chi non è nel Team non vede niente")
righe = [{"descrizione": "Sostituzione caldaia", "quantita": 1, "prezzo": "1.500,00".replace(".", "").replace(",", "."), "iva": 22},
         {"descrizione": "Manodopera", "quantita": "3", "unita": "ore", "prezzo": "40", "iva": 22}]
p = F.crea("capo", "preventivo", {"cliente_id": cliente["id"], "righe": righe, "oggetto": "Caldaia nuova"})
ver(p["numero"] == 1 and p["numero_leggibile"] == f"1/{date.today().year}", "il preventivo ha il numero subito", p["numero_leggibile"])
ver(p["cliente"]["cap"] == "20100" and p["cliente"]["sdi"] == "ABC1234", "cliente copiato dalla scheda", p["cliente"])
ver(p["totali"]["totale"] == 1976.4, "totale del preventivo", p["totali"]["totale"])
ver("l'IVA può essere" in errore(F.crea, "capo", "preventivo", {"righe": [{"descrizione": "x", "prezzo": 1, "iva": 23}]}), "IVA 23% rifiutata")

# il dipendente a cui il titolare apre il modulo («usa») fa i preventivi ma non vede le fatture
team.cambia_permesso("capo", "garzone", "fatture", "usa")
pg = F.crea("garzone", "preventivo", {"righe": righe})
ver(pg["numero"] == 2, "il dipendente con «usa» fa preventivi")
ver("le fa chi gestisce il Team" in errore(F.crea, "garzone", "fattura", {}), "ma non fatture")

# --- pagina per il cliente
link = F.link_cliente("capo", p["id"])
token = link.rsplit("/", 1)[1]
ver(link.startswith("/p/") and len(token) >= 20, "link per il cliente", link)
ver(F.leggi("capo", p["id"])["stato"] == "mandato", "con il link il preventivo diventa «mandato»")
pagina = F.pagina_pubblica(token)
ver("Sostituzione caldaia" in pagina and "1.976,40" in pagina and "Accetto" in pagina, "pagina del cliente con righe e totale")
ver(F.pagina_pubblica("x" * 24) is None and F.pagina_pubblica("../../etc") is None, "token sbagliati: niente")
notifiche = []
F_push = __import__("app.push", fromlist=["manda"])
F_push.manda = lambda u, ti, co, url="/", extra=None: notifiche.append((u, ti)) or 1
ver("nome e cognome" in errore(F.accetta_pubblico, token, "A"), "serve il nome per accettare")
import re as _re
from app import team_chat as _TC
letta = _re.search(r"name=versione value=(\w+)", pagina).group(1)
# Cambiato dopo l'invio: la versione letta prima non si accetta piu', quella nuova si'
F.modifica("capo", p["id"], {"note": "Prezzi aggiornati"})
ver("aggiornato mentre lo leggevi" in errore(F.accetta_pubblico, token, "Mario Bianchi", letta), "versione vecchia: non si accetta")
ver(F.leggi("capo", p["id"])["stato"] == "mandato", "resta da accettare")
nuova = _re.search(r"name=versione value=(\w+)", F.pagina_pubblica(token)).group(1)
ver(nuova != letta and "Prezzi aggiornati" in F.pagina_pubblica(token), "il link mostra la versione nuova")
_in_orario_vero = _TC.in_orario
_TC.in_orario = lambda t, quando=None: True  # in orario: tutti avvisati
pagina = F.accetta_pubblico(token, "Mario Bianchi", nuova)
_TC.in_orario = _in_orario_vero
ver("Accettato da Mario Bianchi" in pagina, "il cliente accetta dal link")
acc = F.leggi("capo", p["id"])["accettazione"]
ver(F.leggi("capo", p["id"])["stato"] == "accettato" and acc["nome"] == "Mario Bianchi", "segnato chi ha accettato")
ver(acc["versione"] == nuova and acc["totale"] > 0 and acc["righe"] and acc["righe"][0]["descrizione"],
    "salvato cosa ha accettato (righe, totale, versione)", acc)
ver(("capo", "Preventivo accettato") in notifiche and ("garzone", "Preventivo accettato") in notifiche,
    "notifica a chi ha il modulo", notifiche)
T_ = F.team.di("capo")
_TC.in_orario = lambda t, quando=None: False  # fuori orario (condizioni §8): i dipendenti no, il titolare si'
ver(_TC.puo_disturbare(T_, "capo") and not _TC.puo_disturbare(T_, "garzone"), "fuori orario i dipendenti non ricevono notifiche")
_TC.in_orario = _in_orario_vero
ver("già stato accettato" in errore(F.modifica, "capo", p["id"], {"note": "x"}), "un preventivo accettato non si cambia")

# --- fattura dal preventivo: bozza senza numero, emessa col numero
f = F.da_preventivo("capo", p["id"])
ver(f["tipo"] == "fattura" and f["stato"] == "bozza" and f["numero"] == 0, "dal preventivo una fattura in bozza, senza numero")
ver(len(f["righe"]) == 2 and f["cliente"]["nome"] == "Officina Bianchi", "con righe e cliente del preventivo")
bozza2 = F.crea("capo", "fattura", {"cliente_id": cliente["id"], "righe": righe})
F.elimina("capo", bozza2["id"])  # cancellare una bozza non lascia buchi
f = F.emetti("capo", f["id"])
ver(f["numero"] == 1 and f["stato"] == "emessa", "emessa: fattura n. 1 (nessun buco dalla bozza cancellata)", f["numero"])
ver(F.leggi("capo", p["id"])["stato"] == "fatturato", "il preventivo diventa «fatturato»")
ver("non si cambia" in errore(F.modifica, "capo", f["id"], {"note": "x"}), "la fattura emessa non si cambia")
ver("nota di credito" in errore(F.elimina, "capo", f["id"]), "la fattura emessa non si cancella")
ver("Documento non trovato" in errore(F.leggi, "garzone", f["id"]), "il dipendente non vede le fatture")
ver(all(d["tipo"] == "preventivo" for d in F.elenco("garzone")["documenti"]), "nell'elenco del dipendente solo preventivi")

vuota = F.crea("capo", "fattura", {"righe": righe, "cliente": {"nome": "Senza dati"}})
msg = errore(F.emetti, "capo", vuota["id"])
ver("partita IVA o il codice fiscale del cliente" in msg and "CAP del cliente" in msg, "per emettere dice cosa manca", msg)

# --- incassi
ver(F.leggi("capo", f["id"])["stato_attuale"] == "emessa", "appena emessa")
f = F.segna_pagamento("capo", f["id"], "1000")
ver(f["stato_attuale"] == "in parte" and f["totali"]["resta"] == 976.4, "pagata in parte", f["totali"])
ver("Mancano solo" in errore(F.segna_pagamento, "capo", f["id"], "5000"), "non si incassa più del dovuto")
f = F.segna_pagamento("capo", f["id"], 0)
ver(f["stato_attuale"] == "pagata" and f["totali"]["resta"] == 0, "«pagata»: tutto il resto")
f = F.togli_pagamento("capo", f["id"], 1)
ver(f["stato_attuale"] == "in parte", "pagamento tolto")

# --- nota di credito
n = F.nota_di_credito("capo", f["id"])
ver(n["tipo"] == "nota" and n["rif_fattura"]["numero"] == f["numero_leggibile"], "nota di credito legata alla fattura")
n = F.emetti("capo", n["id"])
ver(n["numero"] == 2, "la nota prende il numero dopo la fattura (stessa serie)", n["numero"])
fs = F.leggi("capo", f["id"])
ver(fs["stato_attuale"] == "stornata", "dopo la nota la fattura è stornata", fs["stato_attuale"])
ver(not any(d["id"] == f["id"] for d in F.elenco("capo", stato="emessa")["documenti"]), "stornata: non più da incassare")
try:
    F.nota_di_credito("capo", f["id"]); ver(False, "seconda nota bloccata")
except ValueError:
    ver(True, "seconda nota bloccata")
try:
    F.da_preventivo("capo", p["id"]); ver(False, "seconda fattura dallo stesso preventivo bloccata")
except ValueError:
    ver(True, "seconda fattura dallo stesso preventivo bloccata")
try:
    F.cambia_stato("capo", p["id"], "bozza"); ver(False, "preventivo fatturato non torna in bozza")
except ValueError:
    ver(True, "preventivo fatturato non torna in bozza")
ver(F.progressivo_file({"anno": 2025, "numero": 1}) != F.progressivo_file({"anno": 2026, "numero": 1})
    and len(F.progressivo_file({"anno": 2099, "numero": 99999})) == 5, "nome del file XML diverso per anno, 5 caratteri")
ver(F._dec(0.125) == "0.125" and F._dec(3) == "3.00" and F._dec(0.1234) == "0.1234", "XML: quantità e prezzo coi decimali giusti")
ver([F.numero_progressivo(x, 2026) for x in ("7", "7/2026", "2026/7", "FT 7", "7/A", "")] == [7, 7, 7, 7, 7, 0], "numeri importati capiti")
try:
    F.crea("capo", "fattura", {"righe": [{"descrizione": "x", "quantita": "nan", "prezzo": 1}]}); ver(False, "NaN rifiutato")
except ValueError:
    ver(True, "NaN rifiutato")
bz = F.crea("capo", "fattura", {"righe": [{"descrizione": "Prima", "prezzo": 10}]})
try:
    F.modifica("capo", bz["id"], {"righe": [{"descrizione": "CAMBIATA", "prezzo": 10}], "ritenuta": {"aliquota": "venti"}})
except ValueError as e:
    ver("percentuale" in str(e), "ritenuta sbagliata: messaggio chiaro", str(e))
ver(F.leggi("capo", bz["id"])["righe"][0]["descrizione"] == "Prima", "modifica fallita: l'archivio resta com'era")
F.elimina("capo", bz["id"])

# --- PDF col logo e il QR
from PIL import Image
buf = io.BytesIO()
Image.new("RGB", (400, 200), (200, 30, 30)).save(buf, "PNG")
team.metti_logo("capo", buf.getvalue())
nome, pdf = F.pdf("capo", f["id"])
ver(pdf.startswith(b"%PDF") and b"/Logo Do" in pdf and b"/DCTDecode" in pdf, "PDF con il logo")
ver(b"Inquadralo" not in pdf, "fattura stornata del tutto: niente QR per pagarla")
_, pdf_p = F.pdf("capo", p["id"])
ver(b"Inquadralo" in pdf_p and b" re" in pdf_p, "PDF con il QR del bonifico")
ver(nome.startswith("Fattura_1_") and nome.endswith("Officina_Bianchi.pdf"), "nome del file", nome)
qr = F.qr_bonifico(team.leggi(t["id"]), {**next(d for d in F._leggi(t["id"])["documenti"] if d["id"] == f["id"]), "note_credito": []})
ver(qr is not None and qr.designator, "QR EPC del bonifico")
lunga = F.crea("capo", "preventivo", {"cliente_id": cliente["id"], "righe": [{"descrizione": f"Voce numero {i} " * 4, "prezzo": 10} for i in range(80)]})
ver(F.pdf("capo", lunga["id"])[1].count(b"/Type /Page ") >= 2, "preventivo lungo su più pagine")

# --- XML della fattura elettronica
nome_xml, dati_xml = F.xml("capo", f["id"])
ver(nome_xml == f"IT01234567897_{f['progressivo_invio'][-5:]}.xml", "nome del file XML", nome_xml)
radice = ET.fromstring(dati_xml)
ns = {"p": F.NS}
ver(radice.get("versione") == "FPR12", "formato FPR12")
trova = lambda p: radice.findtext(p)  # noqa: E731
ver(trova(".//CodiceDestinatario") == "ABC1234", "codice destinatario del cliente")
ver(trova(".//CedentePrestatore//IdCodice") == "01234567897", "partita IVA nostra")
ver(trova(".//CessionarioCommittente//IdCodice") == "12345678903", "partita IVA del cliente")
ver(trova(".//TipoDocumento") == "TD01" and trova(".//ImportoTotaleDocumento") == "1976.40", "tipo e totale")
ver(len(radice.findall(".//DettaglioLinee")) == 2 and trova(".//DatiRiepilogo/Imposta") == "356.40", "righe e riepilogo IVA")
ver(trova(".//DatiPagamento//IBAN") == "IT60X0542811101000000123456", "IBAN nel pagamento")
ver(ET.fromstring(F.xml("capo", n["id"])[1]).findtext(".//TipoDocumento") == "TD04", "nota di credito = TD04")
# I dati dell'azienda restano quelli del giorno dell'emissione
team.cambia_azienda("capo", {"indirizzo": "Via Nuova 99", "iban": "IT07X0542811101000000654321"})
dopo = ET.fromstring(F.xml("capo", f["id"])[1])
ver(dopo.findtext(".//CedentePrestatore//Indirizzo") == "Via Roma 1" and dopo.findtext(".//DatiPagamento//IBAN") == "IT60X0542811101000000123456",
    "fattura emessa: XML con i dati di quando e' uscita, anche dopo un cambio")
team.cambia_azienda("capo", {"indirizzo": "Via Roma 1", "iban": "IT60X0542811101000000123456"})
ver("emesse" in errore(F.xml, "capo", vuota["id"]), "niente XML dalle bozze")

# forfettario con bollo addebitato e ritenuta ignorata
team.cambia_azienda("capo", {"regime": "forfettario"})
ff = F.crea("capo", "fattura", {"cliente_id": cliente["id"], "righe": [{"descrizione": "Consulenza", "prezzo": 500, "iva": 22}],
                                "ritenuta": {"aliquota": 20}})
ff = F.emetti("capo", ff["id"])
ver(ff["totali"]["iva"] == 0 and ff["totali"]["ritenuta"] == 0 and ff["totali"]["totale"] == 502.0, "forfettario: IVA 0, niente ritenuta, bollo", ff["totali"])
x = ET.fromstring(F.xml("capo", ff["id"])[1])
ver(x.findtext(".//RegimeFiscale") == "RF19" and x.findtext(".//BolloVirtuale") == "SI", "XML forfettario col bollo")
ver({e.findtext("Natura") for e in x.findall(".//DatiRiepilogo")} == {"N2.2", "N1"}, "nature N2.2 e N1 (bollo)")
team.cambia_azienda("capo", {"regime": "ordinario"})
ver(F.leggi("capo", ff["id"])["totali"]["totale"] == 502.0, "fattura emessa: il cambio di regime non la cambia")

# --- solleciti e preventivi fermi
oggi = date.today()
dopo = oggi + timedelta(days=45)
proposte = F.proposte(team.leggi(t["id"]), dopo)
soll = [x for x in proposte if x["tipo"] == "sollecito"]
ver(any(x["doc"] == ff["id"] for x in soll), "fattura scaduta: sollecito proposto", proposte)
ver(not any(x["doc"] == f["id"] for x in soll), "fattura stornata: nessun sollecito")
ver(any("forse è sfuggita" in x["testo"] and "IT60X" in x["testo"] for x in soll), "testo gentile con l'IBAN")
fermi = [x for x in proposte if x["tipo"] == "preventivo_fermo"]
F.link_cliente("capo", lunga["id"])
ver(any(x["doc"] == lunga["id"] for x in F.proposte(team.leggi(t["id"]), oggi + timedelta(days=8))), "preventivo fermo da 7 giorni")
ver(not any(x["doc"] == lunga["id"] for x in F.proposte(team.leggi(t["id"]), oggi + timedelta(days=3))), "non prima di 7 giorni")
F.segna_proposta("capo", f"sollecito:{f['id']}", "fatto")
ver(not any(x["doc"] == f["id"] for x in F.proposte(team.leggi(t["id"]), oggi + timedelta(days=5))), "dopo il sollecito non si ripropone subito")
numeri = F.numeri_del_periodo(team.leggi(t["id"]), oggi - timedelta(days=1), oggi + timedelta(days=1))
ver(numeri["fatturato"] > 0 and numeri["incassato"] == 1000 and numeri["solleciti"] == 1, "numeri del periodo", numeri)

# --- import dello storico: uno ZIP con una nostra fattura (cliente nuovo) e una ricevuta
nostra = F.crea_xml(team.leggi(t["id"]), {**next(d for d in F._leggi(t["id"])["documenti"] if d["id"] == f["id"]),
                                          "numero": 77, "cliente": {**f["cliente"], "nome": "Cliente Vecchio", "piva": "07643520567"}})[1]
ricevuta = nostra.replace(b"01234567897", b"99999999999")
z = io.BytesIO()
with zipfile.ZipFile(z, "w") as zf:
    zf.writestr("a.xml", nostra)
    zf.writestr("b.xml", ricevuta)
    zf.writestr("c.xml", b"rotto")
esito = F.importa_storico("capo", z.getvalue())
ver(esito["fatture"] == 1 and esito["clienti_nuovi"] == 1 and esito["ricevute"] == 1 and esito["illeggibili"] == 1, "storico importato", esito)
ver(any(r["valori"]["nome"] == "Cliente Vecchio" for r in S._leggi(t["id"], "clienti", "clienti")["righe"]), "cliente nuovo nella scheda Clienti")
ver(F.importa_storico("capo", z.getvalue())["gia_presenti"] == 1, "importare di nuovo non duplica")
ver(any(d["stato"] == "storico" for d in F.elenco("capo")["documenti"]), "fatture vecchie come «Archivio»")

# --- elenco e ricerca
el = F.elenco("capo", tipo="fattura")
ver(el["riassunto"]["da_incassare"] > 0, "da incassare", el["riassunto"])
ver(len(F.elenco("capo", cerca="caldaia")["documenti"]) >= 2, "ricerca nelle righe")

# --- le rotte
from fastapi.testclient import TestClient
from app import auth, main
cl = TestClient(main.app)
cl.cookies.set(auth.COOKIE_NAME, auth.create_session_token("capo"))
r = cl.get("/api/team/documenti?tipo=preventivo")
ver(r.status_code == 200 and r.json()["documenti"], "elenco dalle API")
r = cl.post("/api/team/documenti", json={"azione": "crea", "tipo": "preventivo", "dati": {"cliente_id": cliente["id"], "righe": righe}})
nid = r.json()["documento"]["id"]
ver(r.status_code == 200, "crea dalle API")
r = cl.get(f"/api/team/documenti/{nid}/pdf?vedi=1")
ver(r.status_code == 200 and r.content.startswith(b"%PDF") and "inline" in r.headers["content-disposition"], "PDF dalle API")
ver(cl.get(f"/api/team/documenti/{f['id']}/xml").headers["content-type"].startswith("application/xml"), "XML dalle API")
ver(cl.post("/api/team/documenti", json={"azione": "boh"}).status_code == 400, "azione sconosciuta")
link = cl.post("/api/team/documenti", json={"azione": "link", "id": nid}).json()["link"]
anonimo = TestClient(main.app)
r = anonimo.get(link)
ver(r.status_code == 200 and "Accetto il preventivo" in r.text and r.headers.get("x-robots-tag") == "noindex", "pagina del cliente senza account")
ver(anonimo.get(link + "/pdf").content.startswith(b"%PDF"), "il cliente scarica il PDF")
r = anonimo.post(link, content="nome=Lu", headers={"Content-Type": "application/x-www-form-urlencoded"})
ver(r.status_code == 200 and "nome e cognome" in r.text, "nome troppo corto: la pagina lo dice")
senza_versione = anonimo.post(link, content="nome=Giulia+Neri", headers={"Content-Type": "application/x-www-form-urlencoded"})
ver(senza_versione.status_code == 200 and "aggiornato mentre lo leggevi" in senza_versione.text, "modulo senza versione: si rilegge")
v_pag = _re.search(r"name=versione value=(\w+)", anonimo.get(link).text).group(1)
r = anonimo.post(link, content=f"nome=Giulia+Neri&versione={v_pag}", headers={"Content-Type": "application/x-www-form-urlencoded"}, follow_redirects=False)
ver(r.status_code == 303, "accettato: torna alla pagina (ricaricare non rimanda)")
ver("Accettato da Giulia Neri" in anonimo.get(link).text, "la pagina mostra chi ha accettato")
ver(anonimo.get("/p/" + "a" * 24).status_code == 404, "link inventato: non trovato")
ver(anonimo.get("/api/team/documenti").status_code == 401, "senza account niente API")
ok = cl.get("/api/team/oggi").json()
ver("proposte" in ok, "«Oggi» porta le proposte")


# --- nota di credito parziale, data in ordine, codice destinatario (20/12)
f2 = F.crea("capo", "fattura", {"righe": [{"descrizione": "Lavoro A", "prezzo": 100, "iva": 22},
                                          {"descrizione": "Lavoro B", "prezzo": 50, "iva": 22}]})
F.modifica("capo", f2["id"], {"cliente": dict(F.leggi("capo", f["id"])["cliente"], sdi="ABC123"), "data": "2020-01-01"})
ver("7 caratteri" in errore(F.emetti, "capo", f2["id"]), "codice destinatario di 6 caratteri: non si emette")
F.modifica("capo", f2["id"], {"cliente": dict(F.leggi("capo", f["id"])["cliente"], sdi="ABC1234")})
f2 = F.emetti("capo", f2["id"])
ver(f2["data"] == F._oggi().isoformat(), "bozza vecchia: la fattura prende la data di oggi", f2["data"])
n2 = F.nota_di_credito("capo", f2["id"])
F.modifica("capo", n2["id"], {"righe": [{"descrizione": "Lavoro B non fatto", "prezzo": 50, "iva": 22}]})
F.emetti("capo", n2["id"])
f2 = F.leggi("capo", f2["id"])
ver(f2["stato_attuale"] != "stornata" and f2["totali"]["resta"] == 122.0, "nota parziale: resta da incassare la differenza", f2["totali"])
n3 = F.nota_di_credito("capo", f2["id"])
F.modifica("capo", n3["id"], {"righe": [{"descrizione": "Troppo", "prezzo": 500, "iva": 22}]})
ver("supera" in errore(F.emetti, "capo", n3["id"]), "una nota non toglie più di quello che resta")
F.modifica("capo", n3["id"], {"righe": [{"descrizione": "Lavoro A", "prezzo": 100, "iva": 22}]})
F.emetti("capo", n3["id"])
ver(F.leggi("capo", f2["id"])["stato_attuale"] == "stornata", "seconda nota per il resto: ora è stornata del tutto")
# --- scarto dello SDI: stesso numero e stessa data, nome del file nuovo (20/12)
f3 = F.crea("capo", "fattura", {"righe": [{"descrizione": "Lavoro C", "prezzo": 200, "iva": 22}]})
F.modifica("capo", f3["id"], {"cliente": dict(F.leggi("capo", f["id"])["cliente"])})
f3 = F.emetti("capo", f3["id"])
nome_prima, _ = F.xml("capo", f3["id"])
ver("solo le fatture" in errore(F.rimanda, "capo", f3["id"]), "non si rimanda una fattura non scartata")
da_incassare = F.elenco("capo")["riassunto"]["da_incassare"]
s3 = F.segna_scartata("capo", f3["id"], "Codice fiscale del cliente sbagliato")
ver(s3["stato_attuale"] == "scartata" and s3.get("rimandare_entro") and s3["puo_modificare"], "scartata: si corregge entro 5 giorni", s3.get("rimandare_entro"))
ver("scartata dallo SDI" in errore(F.xml, "capo", f3["id"]), "niente file mentre è scartata")
ver("nota di credito" in errore(F.nota_di_credito, "capo", f3["id"]), "niente nota di credito su una scartata")
ver(F.elenco("capo")["riassunto"]["da_incassare"] == F._soldi(da_incassare - 244), "una scartata non conta tra quelle da incassare")
F.modifica("capo", f3["id"], {"oggetto": "Lavoro C corretto", "data": "2020-01-01"})
r3 = F.rimanda("capo", f3["id"])
nome_dopo, _ = F.xml("capo", f3["id"])
ver(r3["numero"] == f3["numero"] and r3["data"] == f3["data"] and r3["stato_attuale"] != "scartata", "rimandata con lo stesso numero e la stessa data", (r3["numero"], r3["data"]))
ver(nome_dopo != nome_prima, "il file ha un nome nuovo (lo SDI rifiuta i doppioni)", (nome_prima, nome_dopo))
ver(len({F.progressivo_file({"anno": 2026, "numero": 9, "invii": i}) for i in range(1, 7)}) == 6, "sei invii, sei nomi diversi")
n4 = F.nota_di_credito("capo", f3["id"])
F.emetti("capo", n4["id"])
ver(F.leggi("capo", f3["id"])["stato_attuale"] == "stornata", "nota emessa: la fattura è stornata")
ver("note di credito" in errore(F.segna_scartata, "capo", f3["id"]), "con una nota sopra, prima si scarta la nota")
F.segna_scartata("capo", n4["id"], "")
ver(F.leggi("capo", f3["id"])["stato_attuale"] != "stornata", "nota scartata: la fattura torna da incassare")

# --- cassa previdenziale e ritenute diverse dal 20%
righe_c = [{"descrizione": "Consulenza", "quantita": 1, "prezzo": 1000, "iva": 22}]
tc = F.totali({"righe": righe_c, "cassa": {"tipo": "TC04", "aliquota": 4}, "ritenuta": {"aliquota": 20}})
ver(tc["contributo"] == 40.0 and tc["imponibile"] == 1040.0 and tc["iva"] == 228.8, "Inarcassa 4%: nell'imponibile, con l'IVA", tc)
ver(tc["ritenuta"] == 200.0 and tc["da_pagare"] == 1068.8, "la ritenuta non si calcola sul contributo della cassa", tc)
tc = F.totali({"righe": righe_c, "cassa": {"tipo": "TC22", "aliquota": 4}, "ritenuta": {"aliquota": 20}})
ver(tc["ritenuta"] == 208.0, "rivalsa INPS: fa parte del compenso, ci va la ritenuta", tc["ritenuta"])
tc = F.totali({"righe": [{"descrizione": "x", "quantita": 1, "prezzo": 1000, "iva": 0}], "cassa": {"tipo": "TC22", "aliquota": 4}}, "forfettario")
ver(tc["contributo"] == 40.0 and tc["iva"] == 0 and tc["bollo"] == 2.0 and tc["totale"] == 1042.0, "forfettario: rivalsa senza IVA", tc)
ver(F.totali({"righe": righe_c, "ritenuta": {"aliquota": 23, "base": 50}})["ritenuta"] == 115.0, "agente: 23% sul 50%")
ver("percentuale" in errore(F.crea, "capo", "preventivo", {"righe": righe_c, "cassa": {"tipo": "TC99"}}), "cassa sconosciuta rifiutata")
pc = F.crea("capo", "preventivo", {"righe": righe_c, "cassa": {"tipo": "TC01"}, "ritenuta": {"aliquota": 20, "causale": "Z!"}})
ver(pc["cassa"] == {"tipo": "TC01", "aliquota": 4.0} and pc["ritenuta"]["causale"] == "A", "cassa forense al 4% di base, causale pulita", (pc.get("cassa"), pc.get("ritenuta")))
fc = F.da_preventivo("capo", pc["id"])
ver(fc["cassa"] == pc["cassa"], "la fattura dal preventivo si porta la cassa")
F.modifica("capo", fc["id"], {"cliente": dict(F.leggi("capo", f["id"])["cliente"])})
F.emetti("capo", fc["id"])
_, xc = F.xml("capo", fc["id"])
radice = ET.fromstring(xc)
cp = radice.find(".//DatiCassaPrevidenziale")
ver(cp is not None and cp.findtext("TipoCassa") == "TC01" and cp.findtext("ImportoContributoCassa") == "40.00"
    and cp.findtext("ImponibileCassa") == "1000.00" and cp.findtext("AliquotaIVA") == "22.00", "XML: DatiCassaPrevidenziale", ET.tostring(cp) if cp is not None else None)
ver(cp is not None and cp.findtext("Ritenuta") is None, "XML: niente ritenuta sul contributo della cassa forense")
imp_xml = sum(float(x.findtext("ImponibileImporto")) for x in radice.iter("DatiRiepilogo"))
ver(abs(imp_xml - 1040.0) < 0.001, "XML: il riepilogo IVA comprende il contributo", imp_xml)
pdf_c = F.pdf("capo", fc["id"])[1]
ver(pdf_c[:4] == b"%PDF", "PDF con la cassa")
pq = F.crea("capo", "preventivo", {"righe": righe_c, "ritenuta": {"aliquota": 20}})
import segno.helpers
presi, vero_epc = {}, segno.helpers.make_epc_qr
segno.helpers.make_epc_qr = lambda **k: presi.update(k) or "qr"
F.qr_bonifico(team.di("capo"), next(d for d in F._leggi(t["id"])["documenti"] if d["id"] == pq["id"]))
segno.helpers.make_epc_qr = vero_epc
ver(presi.get("amount") == 1020.0, "QR del preventivo con ritenuta: l'importo che il cliente bonifica davvero", presi.get("amount"))

# --- numerazione: si riparte dall'ultima fattura fatta fuori da Jack, mai indietro
ver("non torna indietro" in errore(F.imposta_numerazione, "capo", 0), "non si torna sotto le fatture già emesse con Jack")
ver("per esempio 37" in errore(F.imposta_numerazione, "capo", "trentasette"), "numero non valido")
ver("chi gestisce il Team" in errore(F.imposta_numerazione, "garzone", 500), "la numerazione la cambia chi gestisce il Team")
ver(F.imposta_numerazione("capo", 500)["prossimo"] == 501, "si riparte dalla 501")
ver(F.elenco("capo")["riassunto"]["prossimo_numero"] == 501, "l'elenco dice qual è la prossima")
f5 = F.crea("capo", "fattura", {"righe": righe_c})
F.modifica("capo", f5["id"], {"cliente": dict(F.leggi("capo", f["id"])["cliente"])})
ver(F.emetti("capo", f5["id"])["numero"] == 501, "e la prossima fattura è la 501")

# --- VIES per i clienti degli altri Paesi UE
vies = F.partita_iva_nel_vies
f6 = F.crea("capo", "fattura", {"righe": [{"descrizione": "Export", "prezzo": 100, "iva": 0, "natura": "N6.9"}]})
F.modifica("capo", f6["id"], {"cliente": {"nome": "Muster GmbH", "piva": "DE123456789", "nazione": "DE", "indirizzo": "Hauptstr. 1",
                                          "cap": "10115", "comune": "Berlin"}})
F.partita_iva_nel_vies = lambda n, p: False
ver("VIES" in errore(F.emetti, "capo", f6["id"]), "partita IVA che il VIES non conosce: non si emette")
F.partita_iva_nel_vies = lambda n, p: None
ver("VIES" not in errore(F.emetti, "capo", f6["id"]), "VIES che non risponde: non blocca")
F.partita_iva_nel_vies = vies

# --- prova finita: i documenti si leggono, ma non ne escono di nuovi
team.cambia(t["id"], lambda x: x.update(prova_fino="2000-01-01T00:00:00+00:00"))
ver("fermo" in errore(F.crea, "capo", "preventivo", {}), "Team fermo: niente documenti nuovi")
ver("fermo" in errore(F.emetti, "capo", f6["id"]), "Team fermo: niente fatture emesse")
ver(F.elenco("capo")["documenti"] and F.pdf("capo", f["id"])[1][:4] == b"%PDF", "Team fermo: si leggono e si scaricano")
team.cambia(t["id"], lambda x: x.update(prova_fino=(F._adesso() + timedelta(days=30)).isoformat()))
print(f"\n{conti['ok']} ok, {conti['fail']} falliti")
sys.exit(1 if conti["fail"] else 0)
