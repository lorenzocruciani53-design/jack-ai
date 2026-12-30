"""Importazione delle fatture vecchie (app/team_fatture.py, importa_storico), correzioni del 20/12/2026:
- una fattura vecchia non viene piu' saltata perche' esiste un PREVENTIVO con lo stesso numero e anno;
- fattura e nota di credito con lo stesso numero sono due documenti (come per lo SDI);
- una fattura fatta con Jack e ricaricata dal suo file non entra una seconda volta;
- lo sconto delle righe non si perde: il totale dell'archivio torna col file;
- numeri «NaN» o infiniti nel file non rovinano l'archivio;
- i clienti nuovi si scrivono nella scheda Clienti tutti insieme, una volta sola;
- a Team fermo non si importa.
Niente rete e niente database: archivio in memoria."""
import io, json, os, pathlib, sys, tempfile, zipfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
# Vuote, non tolte: tolte, il file .env le rimetterebbe e il test scriverebbe nel database vero.
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", DATI_LOCALI="", DATI_LOCALI_DIR=tempfile.mkdtemp(), SECRET_KEY="t",
                  RENDER_EXTERNAL_URL="", JACK_PERSONALE="", JACK_SFONDO="", PIANI_ASSEGNATI="", OPENROUTER_API_KEY="")
from datetime import timedelta

from app import config, push, team, team_fatture as F, team_schede as S, users
import in_prova; in_prova.team_creati()  # un Team in prova: quelli nuovi partono pagando  # noqa: E402,E702
assert not config.SUPABASE_URL, "il test non deve mai usare il database vero"
push.manda = lambda *a, **k: 1  # nessuna notifica vera
F.partita_iva_nel_vies = lambda nazione, piva: None  # il registro europeo non si chiama

ok = True


def ver(c, m, *extra):
    global ok
    print(("OK   " if c else "FAIL ") + m, *([] if c else extra))
    ok &= bool(c)


def errore(f, *a, **k):
    try:
        f(*a, **k)
    except ValueError as exc:
        return str(exc)
    return ""


for u in ("capo", "contabile"):
    users.registra(u, f"{u}@esempio.it", "password-123", confermata=True)
PIVA = "01234567897"
AZIENDA = {"ragione_sociale": "Rossi Impianti srl", "piva": PIVA, "regime": "ordinario", "indirizzo": "Via Roma 1",
           "cap": "00100", "comune": "Roma", "provincia": "RM", "iban": "IT60X0542811101000000123456"}
t = team.crea("capo", "Rossi Impianti", "azienda", "caldaie", AZIENDA)
ANNO = F._oggi().year
documenti = lambda: F._leggi(t["id"])["documenti"]  # noqa: E731
clienti = lambda: S._leggi(t["id"], "clienti", "clienti")["righe"]  # noqa: E731
VERDI, NERI, GIALLI = ("Edil Verdi srl", "07643520567"), ("Neri Costruzioni spa", "12345678903"), ("Gialli snc", "00488410010")


def vecchia(numero, righe, tipo="TD01", cliente=VERDI, data=None, cedente=PIVA) -> bytes:
    """Una fattura come la fa un altro programma. Ogni riga: (descrizione, quantita', prezzo, totale, sconto) dove lo
    sconto e' '' oppure il blocco ScontoMaggiorazione gia' scritto."""
    linee = "".join(
        f"<DettaglioLinee><NumeroLinea>{i}</NumeroLinea><Descrizione>{d}</Descrizione><Quantita>{q}</Quantita>"
        f"<PrezzoUnitario>{p}</PrezzoUnitario>{sconto}<PrezzoTotale>{tot}</PrezzoTotale><AliquotaIVA>{iva}</AliquotaIVA></DettaglioLinee>"
        for i, (d, q, p, tot, sconto, iva) in enumerate(((*r, "22.00") if len(r) == 5 else r for r in righe), 1))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<p:FatturaElettronica versione="FPR12" xmlns:p="{F.NS}"><FatturaElettronicaHeader>
<DatiTrasmissione><IdTrasmittente><IdPaese>IT</IdPaese><IdCodice>{cedente}</IdCodice></IdTrasmittente>
<ProgressivoInvio>00001</ProgressivoInvio><FormatoTrasmissione>FPR12</FormatoTrasmissione><CodiceDestinatario>M5UXCR1</CodiceDestinatario></DatiTrasmissione>
<CedentePrestatore><DatiAnagrafici><IdFiscaleIVA><IdPaese>IT</IdPaese><IdCodice>{cedente}</IdCodice></IdFiscaleIVA>
<Anagrafica><Denominazione>Rossi Impianti srl</Denominazione></Anagrafica><RegimeFiscale>RF01</RegimeFiscale></DatiAnagrafici>
<Sede><Indirizzo>Via Roma 1</Indirizzo><CAP>00100</CAP><Comune>Roma</Comune><Provincia>RM</Provincia><Nazione>IT</Nazione></Sede></CedentePrestatore>
<CessionarioCommittente><DatiAnagrafici><IdFiscaleIVA><IdPaese>IT</IdPaese><IdCodice>{cliente[1]}</IdCodice></IdFiscaleIVA>
<Anagrafica><Denominazione>{cliente[0]}</Denominazione></Anagrafica></DatiAnagrafici>
<Sede><Indirizzo>Via Po 9</Indirizzo><CAP>10100</CAP><Comune>Torino</Comune><Provincia>TO</Provincia><Nazione>IT</Nazione></Sede></CessionarioCommittente>
</FatturaElettronicaHeader><FatturaElettronicaBody><DatiGenerali><DatiGeneraliDocumento><TipoDocumento>{tipo}</TipoDocumento>
<Divisa>EUR</Divisa><Data>{data or f"{ANNO}-01-15"}</Data><Numero>{numero}</Numero></DatiGeneraliDocumento></DatiGenerali>
<DatiBeniServizi>{linee}</DatiBeniServizi></FatturaElettronicaBody></p:FatturaElettronica>""".encode()


def pacco(*file: bytes) -> bytes:
    z = io.BytesIO()
    with zipfile.ZipFile(z, "w") as zf:
        for i, f in enumerate(file):
            zf.writestr(f"fattura_{i}.xml", f)
    return z.getvalue()


UNA = [("Manutenzione caldaia", "1.00", "100.00", "100.00", "")]

# ------------------------------------------------------------------ il preventivo con lo stesso numero non la fa saltare
p = F.crea("capo", "preventivo", {"righe": [{"descrizione": "Preventivo di quest'anno", "prezzo": 10}]})
ver(p["numero"] == 1 and p["anno"] == ANNO, "c'e' il preventivo 1 di quest'anno")
esito = F.importa_storico("capo", vecchia("1", UNA))
ver(esito["fatture"] == 1 and esito["gia_presenti"] == 0, "la vecchia fattura 1 dello stesso anno entra lo stesso", esito)
ver(len([d for d in documenti() if d["stato"] == "storico" and d["numero_esterno"] == "1"]) == 1, "ed e' nell'archivio")
esito = F.importa_storico("capo", vecchia("1", UNA, tipo="TD04"))
ver(esito["fatture"] == 1 and esito["gia_presenti"] == 0, "la nota di credito 1 non e' la fattura 1: entra anche lei", esito)
ver(sorted(d["tipo"] for d in documenti() if d["stato"] == "storico") == ["fattura", "nota"], "una fattura e una nota in archivio")
esito = F.importa_storico("capo", pacco(vecchia("1", UNA), vecchia("1", UNA, tipo="TD04"), vecchia("1", UNA)))
ver(esito["fatture"] == 0 and esito["gia_presenti"] == 3, "ricaricarle non le raddoppia", esito)
esito = F.importa_storico("capo", vecchia("1", UNA, data=f"{ANNO - 1}-03-01"))
ver(esito["fatture"] == 1, "stesso numero di un altro anno: e' un'altra fattura", esito)

# ------------------------------------------------------------------ lo sconto non si perde
SC10 = "<ScontoMaggiorazione><Tipo>SC</Tipo><Percentuale>10.00</Percentuale></ScontoMaggiorazione>"
SC12 = "<ScontoMaggiorazione><Tipo>SC</Tipo><Importo>12.00</Importo></ScontoMaggiorazione>"
MG10 = "<ScontoMaggiorazione><Tipo>MG</Tipo><Percentuale>10.00</Percentuale></ScontoMaggiorazione>"
SC100 = "<ScontoMaggiorazione><Tipo>SC</Tipo><Percentuale>100.00</Percentuale></ScontoMaggiorazione>"
esito = F.importa_storico("capo", vecchia("2", [
    ("Radiatori", "2.00", "100.00", "180.00", SC10),
    ("Manodopera", "3.00", "40.00", "108.00", SC12),           # sconto in euro
    ("Intervento urgente", "1.00", "100.00", "110.00", MG10),  # maggiorazione
    ("Valvola in omaggio", "1.00", "50.00", "0.00", SC100),
    ("Trasporto", "4.00", "12.50", "50.00", "", "10.00"),
    ("Reso", "1.00", "-20.00", "-18.00", SC10)]))
doc = next(d for d in documenti() if d.get("numero_esterno") == "2")
tot = F.totali(doc)
ver(esito["fatture"] == 1 and tot["imponibile"] == 430.0, "con gli sconti l'imponibile e' quello del file (prima: 500,00)", tot["imponibile"])
ver(tot["iva"] == 88.6 and tot["totale"] == 518.6, "e cosi' IVA e totale", (tot["iva"], tot["totale"]))
ver([(r["quantita"], r["prezzo"], r["sconto"]) for r in doc["righe"]] ==
    [(2.0, 100.0, 10.0), (3.0, 40.0, 10.0), (1.0, 110.0, 0.0), (1.0, 50.0, 100.0), (4.0, 12.5, 0.0), (1.0, -20.0, 10.0)],
    "sconto in percentuale tenuto, sconto in euro ricalcolato, maggiorazione come riga dal totale",
    [(r["quantita"], r["prezzo"], r["sconto"]) for r in doc["righe"]])
ver([r["importo"] for r in tot["righe"]] == [180.0, 108.0, 110.0, 0.0, 50.0, -18.0], "ogni riga col totale che aveva nel file")
ver(F._con_lo_sconto(2.0, 10.0, "") == (2.0, 10.0, 0.0) and F._con_lo_sconto(3.0, 33.33, "95.00")[2] == 4.99,
    "senza PrezzoTotale resta com'e'; uno sconto strano diventa la percentuale che fa tornare il totale")
# Il mezzo centesimo: 1,5 x 35,55 fa 53,325 e nel file c'e' 53,33. La riga non ha nessuno sconto: resta com'e' (prima
# della revisione, per un soffio nei conti con la virgola, diventava «1 x 53,33» e si perdevano ore e prezzo).
ver(F._con_lo_sconto(1.5, 35.55, "53.33") == (1.5, 35.55, 0.0) and F._con_lo_sconto(2.5, 19.99, "49.98") == (2.5, 19.99, 0.0),
    "mezzo centesimo arrotondato: la riga resta con la sua quantita' e il suo prezzo",
    (F._con_lo_sconto(1.5, 35.55, "53.33"), F._con_lo_sconto(2.5, 19.99, "49.98")))
# Lo sconto tondo del file: su una riga piccola il 10% tornava indietro come «10,01».
ver(F._con_lo_sconto(1.0, 9.99, "8.99") == (1.0, 9.99, 10.0) and F._con_lo_sconto(1.0, 10.10, "7.58") == (1.0, 10.1, 25.0)
    and F._con_lo_sconto(2.0, 7.5, "13.13") == (2.0, 7.5, 12.5), "su una riga piccola lo sconto resta quello tondo del file (10, 25, 12,5)",
    (F._con_lo_sconto(1.0, 9.99, "8.99"), F._con_lo_sconto(1.0, 10.10, "7.58"), F._con_lo_sconto(2.0, 7.5, "13.13")))
esito = F.importa_storico("capo", vecchia("4", [("Ore di lavoro", "1.50", "35.55", "53.33", ""), ("Viti e tasselli", "1.00", "9.99", "8.99", SC10)]))
doc = next(d for d in documenti() if d.get("numero_esterno") == "4")
ver(esito["fatture"] == 1 and [(r["quantita"], r["prezzo"], r["sconto"]) for r in doc["righe"]] == [(1.5, 35.55, 0.0), (1.0, 9.99, 10.0)]
    and [r["importo"] for r in F.totali(doc)["righe"]] == [53.33, 8.99], "importate cosi': righe come nel file, totali come nel file",
    [(r["quantita"], r["prezzo"], r["sconto"]) for r in doc["righe"]])

# ------------------------------------------------------------------ numeri che non sono numeri
esito = F.importa_storico("capo", vecchia("3", [
    ("Riga buona", "1.00", "70.00", "70.00", ""),
    ("Quantita' non numero", "NaN", "10.00", "10.00", ""),
    ("Prezzo infinito", "1.00", "1e999", "10.00", ""),
    ("Totale non numero", "1.00", "10.00", "nan", ""),
    ("Aliquota infinita", "1.00", "10.00", "10.00", "", "inf")]))
doc = next(d for d in documenti() if d.get("numero_esterno") == "3")
ver(esito["fatture"] == 1 and [r["descrizione"] for r in doc["righe"]] == ["Riga buona"], "le righe coi numeri rotti si saltano",
    [r["descrizione"] for r in doc["righe"]])
try:
    json.dumps([F.elenco("capo"), F.leggi("capo", doc["id"])], allow_nan=False)
    ver(True, "l'elenco e il documento si possono ancora spedire alla pagina")
except ValueError as exc:
    ver(False, "l'elenco e il documento si possono ancora spedire alla pagina", exc)

# ------------------------------------------------------------------ i clienti nuovi: una scrittura sola
ver([r["valori"]["nome"] for r in clienti()] == ["Edil Verdi srl"], "finora un cliente nuovo solo (Verdi, dalla prima fattura)",
    [r["valori"]["nome"] for r in clienti()])
scritture, vero_scrivi = [], S._scrivi
S._scrivi = lambda tid, modulo, scheda, dati: scritture.append(modulo) or vero_scrivi(tid, modulo, scheda, dati)
esito = F.importa_storico("capo", pacco(
    vecchia("10", UNA, cliente=NERI), vecchia("11", UNA, cliente=GIALLI), vecchia("12", UNA, cliente=NERI),
    vecchia("13", UNA, cliente=("Studio Blu", "02313821007")), vecchia("14", UNA, cliente=VERDI),
    vecchia("99", UNA, cedente="99999999999"), b"questo non e' una fattura"))
S._scrivi = vero_scrivi
ver(esito == {"fatture": 5, "clienti_nuovi": 3, "ricevute": 1, "illeggibili": 1, "gia_presenti": 0}, "cinque fatture, tre clienti nuovi", esito)
ver(scritture.count("clienti") == 1 and scritture.count("fatture") == 1,
    "la scheda Clienti si scrive una volta sola (prima: una volta per cliente), e l'archivio una", scritture)
nomi = sorted(r["valori"]["nome"] for r in clienti())
ver(nomi == ["Edil Verdi srl", "Gialli snc", "Neri Costruzioni spa", "Studio Blu"], "i clienti ci sono tutti, senza doppioni", nomi)
neri = next(r for r in clienti() if r["valori"]["nome"] == "Neri Costruzioni spa")
ver(neri["valori"]["piva"] == "12345678903" and neri["valori"]["comune"] == "Torino" and neri["valori"]["tipo"] == "Azienda"
    and neri["valori"]["sdi"] == "M5UXCR1" and neri["creato_da"] == "capo", "con partita IVA, indirizzo e codice destinatario", neri["valori"])
ver(next(d for d in documenti() if d.get("numero_esterno") == "10")["cliente"]["id"] == neri["id"], "la fattura importata e' legata al suo cliente")
ver(any("ha importato 3 clienti" in x["cosa"] for x in S._leggi(t["id"], "clienti", "clienti")["registro"]), "nel registro dei clienti c'e' l'importazione")
ver(S.elenca("capo", "clienti", "clienti", cerca="gialli")["totale"] == 1, "e si trovano nella scheda Clienti")

# chi gestisce le fatture ma non ha il modulo Clienti: entrano le fatture, i clienti no (come prima)
team._aggiungi_membro(t["id"], "contabile", "dipendente")
team.cambia_permesso("capo", "contabile", "fatture", "gestisce")
team.cambia_permesso("capo", "contabile", "clienti", "niente")
esito = F.importa_storico("contabile", vecchia("20", UNA, cliente=("Cliente Mai Visto", "01114601006")))
ver(esito["fatture"] == 1 and esito["clienti_nuovi"] == 0 and len(clienti()) == 4, "senza il modulo Clienti: la fattura si', il cliente no", esito)

# ------------------------------------------------------------------ fatta con Jack e ricaricata: non raddoppia
f = F.crea("capo", "fattura", {"cliente_id": neri["id"], "righe": [{"descrizione": "Lavoro nuovo", "prezzo": 300, "iva": 22}]})
f = F.emetti("capo", f["id"])
ver(f["numero"] == 21, "la numerazione riparte dopo l'ultima importata (la 20)", f["numero"])
quante = len(documenti())
esito = F.importa_storico("capo", F.xml("capo", f["id"])[1])
ver(esito["gia_presenti"] == 1 and esito["fatture"] == 0 and len(documenti()) == quante,
    "il file di una fattura fatta con Jack non rientra come fattura vecchia", esito)
esito = F.importa_storico("capo", vecchia("21", UNA))
ver(esito["gia_presenti"] == 1, "nemmeno se il programma di prima la chiamava «21» e basta", esito)
bozza = F.crea("capo", "fattura", {"righe": [{"descrizione": "Ancora in bozza", "prezzo": 5}]})
esito = F.importa_storico("capo", vecchia("0", UNA))
ver(esito["fatture"] == 1, "una bozza (senza numero) non fa saltare niente", esito)

# ------------------------------------------------------------------ Team fermo: non si importa
team.cambia(t["id"], lambda x: x.update(prova_fino="2000-01-01T00:00:00+00:00"))
quante, quanti = len(documenti()), len(clienti())
ver("fermo" in errore(F.importa_storico, "capo", vecchia("500", UNA, cliente=("Nuovo A Team Fermo", "03064870019"))),
    "Team fermo: le fatture vecchie non si importano")
ver(len(documenti()) == quante and len(clienti()) == quanti, "e non e' entrato niente, ne' fatture ne' clienti")
team.cambia(t["id"], lambda x: x.update(prova_fino=(F._adesso() + timedelta(days=30)).isoformat()))
ver(F.importa_storico("capo", vecchia("500", UNA))["fatture"] == 1, "Team ripartito: si importa di nuovo")

print("TUTTO OK" if ok else "QUALCOSA NON VA")
sys.exit(0 if ok else 1)
