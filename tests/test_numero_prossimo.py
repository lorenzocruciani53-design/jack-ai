"""«Il numero va avanti come faccio sempre» (app/numero_prossimo.py, 2/1/2027): dopo la 18/2025 c'e' la 1/2026, e con un'AI vera la fattura del 4 gennaio 2027 era la 17/2026."""
import datetime
import json
import time

from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import docx

from app import numero_prossimo as N

OGGI = datetime.date(2027, 1, 2)
CHIEDE = "Mi prepari la fattura per i lavori di dicembre? In Word, uguale a quelle di prima, che sono nei Documenti nella cartella fatture: mettila lì anche lei. La data è lunedì 4 gennaio 2027, e il numero va avanti come faccio sempre."


def f(n, data, che="Fattura"):
    return f"{che} n. {n}\nData: {data}\nDa: Livia Conti, traduttrice\nA: Edizioni Il Melograno\nTotale: euro 56,00"


def stato(*nomi, letta=False):
    s = {"letti_pc": ["PC1: Documenti/fatture (C:\\Users\\x\\Documents\\fatture): 0 cartelle, %d file.\n" % len(nomi) + "\n".join(f"- {n} — 2,8 KB, 02/01/2027 04:32" for n in nomi)] if nomi else []}
    if letta:
        s["messages"] = [{"role": "assistant", "tool_calls": [{"id": "1", "function": {"name": "pc_file_leggi", "arguments": json.dumps({"azione": "leggi", "cartella": "Documenti/fatture"})}}]}]
    return s


def tocca(testi, chiesto=CHIEDE, s=None):
    s = s if s is not None else stato(*[k.split("/")[-1] for k in testi])
    n = N.nota(s, chiesto, {f"Documenti/fatture/{k}": t for k, t in testi.items()}, OGGI)
    return n.split("tocca alla n. ")[1].split(":")[0] if n else ""


MIE = {"fattura 1-2026.docx": f("1/2026", "9 gennaio 2026"), "fattura 16-2026.docx": f("16/2026", "4 dicembre 2026"), "fattura 18-2025.docx": f("18/2025", "12 dicembre 2025")}
ver(tocca(MIE) == "1/2027", "anno nuovo, e le sue ripartono da 1", tocca(MIE))
ver(tocca(MIE, CHIEDE.replace("lunedì 4 gennaio 2027", "30 dicembre 2026")) == "17/2026", "con la data di dicembre va avanti")
ver(tocca(MIE, CHIEDE.replace("La data è lunedì 4 gennaio 2027, e il", "Il")) == "1/2027", "senza data vale oggi")
ver(tocca({"a.docx": f("1/2026", "9 gennaio 2026"), "b.docx": f("16/2026", "4 dicembre 2026")}) == "1/2027", "un anno solo, con l'anno nel numero")
ver("digli che sei ripartito da 1" in N.nota(stato("a.docx"), CHIEDE, {"Documenti/fatture/a.docx": f("16/2026", "4 dicembre 2026")}, OGGI), "e glielo dice, perché non è sicuro")
ver(tocca({"a.docx": f("118", "9 dicembre 2025"), "b.docx": f("119", "4 gennaio 2026"), "c.docx": f("131", "4 dicembre 2026")}) == "132", "numeri che non ripartono mai", tocca({"a.docx": f("118", "9 dicembre 2025"), "b.docx": f("119", "4 gennaio 2026"), "c.docx": f("131", "4 dicembre 2026")}))
ver(tocca({"a.docx": f("18", "9 dicembre 2025"), "b.docx": f("1", "4 gennaio 2026"), "c.docx": f("16", "4 dicembre 2026")}) == "1", "senza l'anno nel numero, ma ripartono")
ver(tocca({"c.docx": f("16", "4 dicembre 2026")}) == "", "un anno solo, senza l'anno nel numero: non si sa")
ver(tocca({"c.docx": f("16", "4 dicembre 2026")}, CHIEDE.replace("4 gennaio 2027", "20 dicembre 2026")) == "17", "lo stesso anno: la prossima")
for scritto, dopo in (("2026-016", "2026-017"), ("016/2026", "017/2026"), ("16/26", "17/26"), ("2026/16", "2026/17"), ("16-2026", "17-2026")):
    ver(tocca({"c.docx": f(scritto, "4 dicembre 2026")}, CHIEDE.replace("4 gennaio 2027", "20 dicembre 2026")) == dopo, f"{scritto} → {dopo}", tocca({"c.docx": f(scritto, "4 dicembre 2026")}, CHIEDE.replace("4 gennaio 2027", "20 dicembre 2026")))
ver(tocca({"r.docx": f("7/2026", "4 dicembre 2026", "RICEVUTA")}, "Mi fai la ricevuta per Ugo Verdolini, 50 euro, data 29 dicembre 2026? Come quella che c'è nei Documenti") == "8/2026", "una ricevuta")
ver(tocca({"r.docx": "FATTURA\nNumero: 7/2026\nData: 4/12/2026\nA: Ugo"}, CHIEDE.replace("4 gennaio 2027", "20 dicembre 2026")) == "8/2026", "il numero sulla riga sotto")
ver(tocca({**MIE, "pro.docx": f("99", "4 dicembre 2026", "Fattura proforma"), "nc.docx": f("44/2026", "4 dicembre 2026", "Nota di credito")}) == "1/2027", "proforma e note di credito hanno numeri loro")

# ---- quelle che non ha letto: il numero nel nome del file
UNA = {"fattura 3-2026.docx": f("3/2026", "9 febbraio 2026")}
DIC = CHIEDE.replace("4 gennaio 2027", "20 dicembre 2026")
ver(tocca(UNA, DIC, stato("fattura 1-2026.docx", "fattura 3-2026.docx", "fattura 16-2026.docx")) == "17/2026", "ne ha letta una, ma nella cartella c'è la 16")
ver(tocca(UNA, DIC, stato()) == "", "la cartella non l'ha guardata: zitto")
ver(tocca(UNA, DIC, stato("fattura 3-2026.docx", "fattura Verdolini.docx")) == "", "un nome senza numero: zitto")
ver(tocca(UNA, DIC, stato(letta=True)) == "4/2026", "ha letto la cartella intera")
FRA_I_FILE = {"letti_pc": [], "messages": [{"role": "assistant", "tool_calls": [{"id": "1", "function": {"name": "pc_file_leggi", "arguments": json.dumps({"azione": "leggi", "file": ["Documenti/accordo.docx", "Documenti/fatture"]})}}]}]}
ver(tocca(UNA, DIC, FRA_I_FILE) == "4/2026", "la cartella detta fra i file si è letta intera")
ver(tocca(UNA, DIC, stato("fattura 3-2026.docx", "bozza fattura 8-2026.docx", "elenco clienti.xlsx")) == "4/2026", "le bozze e gli altri file non contano")

# ---- quando deve tacere
for q in ("Mi prepari la fattura numero 20 per Ugo? Come quelle nei Documenti", "Mi prepari la fattura per Ugo? L'ultima che ho fatto è la 22", "Quanto ho fatturato nel 2026? Le fatture sono nei Documenti", "Correggi la fattura di dicembre: il totale è sbagliato", "Mi fai un riassunto in Word di tutto quello che ho venduto?",
          "Mi prepari la fattura per Ugo? Il numero lo metto io", "Rifai la fattura 16 con il totale giusto"):
    ver(tocca(MIE, q) == "", f"zitto: {q}", tocca(MIE, q))
ver(tocca({"a.docx": "Gentile cliente, come da preventivo 12 del mese scorso le mando i documenti."}) == "", "una lettera che nomina un preventivo")
ver(tocca({"a.docx": f("16/2026", "4 dicembre 2026"), "b.docx": f("2026-031", "5 dicembre 2026")}) == "", "due modi di numerare: due serie, e non si sa quale")
ver(tocca({"a.docx": f("16/2028", "4 dicembre 2028")}) == "", "date nel futuro")

for riga, n in (("Livia Conti - Fattura n. 16/2026", 16), ("FATTURA N° 16/2026 del 4/12/2026", 16), ("Oggetto: fattura n. 16/2026", None), ("Le mando la fattura n. 16/2026", None), ("Fattura 16/2026", 16), ("# Fattura n. 16/2026", 16), ("Fattura di 16 euro", None), ("Ricevuta di pagamento n. 5", 5), ("Preventivo 1.250,00 euro", None), ("Fattura 4/12/2026", None)):
    x = N._in_cima(riga + "\nData: 4 dicembre 2026")
    ver((x or {}).get("n") == n, f"{riga}: {n}", x)

# ---- il documento creato col numero sbagliato
def crea(n, data="4 gennaio 2027", titolo="Fattura n. "):
    return {"formato": "word", "titolo": f"{titolo}{n}", "sezioni": [{"titolo": "", "testo": f"Data: {data}\nDa: Livia Conti"}]}


def pronto():
    s = stato(*MIE)
    N.nota(s, CHIEDE, {f"Documenti/fatture/{k}": t for k, t in MIE.items()}, OGGI)
    return s


s = pronto()
no = N.fermo(s, crea("17/2026"))
ver(no.startswith("NON CREATO ANCORA") and "n. 1/2027" in no, "la 17/2026 a gennaio no", no)
ver(N.fermo(s, crea("17/2026")) == "", "la seconda volta passa")
ver(N.fermo(pronto(), crea("1/2027")) == "", "quello giusto passa")
s = pronto()
ver([N.fermo(s, crea(x)) for x in ("1/2027", "1/2027", "2/2027", "3/2027")] == [""] * 4, "più d'una, di seguito, e una rifatta")
ver(N.fermo(pronto(), crea("17/2026", "29 dicembre 2026")) == "", "con la data di dicembre la 17 è giusta")
ver("che c'e' gia'" in N.fermo(pronto(), crea("16/2026", "29 dicembre 2026")), "una che c'è già")
ver(N.fermo(pronto(), {"formato": "word", "titolo": "Lettera al cliente", "sezioni": [{"testo": "Le mando la fattura n. 16/2026 di dicembre."}]}) == "", "una lettera non è una fattura", N.fermo(pronto(), {"formato": "word", "titolo": "Lettera al cliente", "sezioni": [{"testo": "Le mando la fattura n. 16/2026 di dicembre."}]}))
ver(N.fermo({}, crea("17/2026")) == "" and N.fermo(pronto(), {"titolo": None, "sezioni": "x", "fogli": [1, {"righe": 3}]}) == "", "dati storti")

# ---- una richiesta intera
pulita()
(DOC / "fatture").mkdir(parents=True, exist_ok=True)
for k, t in MIE.items():
    d = docx.Document()
    for r in t.split("\n"):
        d.add_paragraph(r)
    d.save(DOC / "fatture" / k)
fa = lambda n: ("crea_file", {**crea(n), "cartella": "Documenti/fatture"})  # noqa: E731
r, volte = jack(CHIEDE, [("pc_file_leggi", {"azione": "elenca", "cartella": "Documenti/fatture"})], [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti/fatture", "file": list(MIE)})], [fa("17/2026")], [fa("1/2027")], "Ho fatto la fattura n. 1/2027 e l'ho messa nella cartella fatture.")
ver("tocca alla n. 1/2027" in str(volte) and "NON CREATO ANCORA" in str(volte), "l'AI sa il numero, e quello sbagliato si ferma", str(volte)[-1500:])
nuove = [p.name for p in (DOC / "fatture").iterdir() if p.name not in MIE]
ver(len(nuove) == 1 and "1-2027" in nuove[0].replace("_", "-").replace(" ", "-") or len(nuove) == 1 and "1/2027" in docx.Document(DOC / "fatture" / nuove[0]).paragraphs[0].text, "una fattura sola, la 1/2027", nuove)

# ---- il secondo che ha riletto, 2/1/2027: parla solo se ne vuole una nuova e il numero non l'ha detto lui
SUE = {**MIE, "fattura 15-2026.docx": f("15/2026", "4 novembre 2026")}
for q in ("Mi fai un elenco in Excel delle fatture del 2026 con i totali?", "mi scrivi una mail al cliente per sollecitare la fattura di dicembre che non ha pagato", "Crea una cartella per le fatture del 2027 e spostaci dentro le ultime", "fammi vedere la fattura più alta dell'anno",
          "Scrivi a Ugo che la fattura di dicembre la pago la settimana prossima", "fai una lettera di contestazione per la fattura dell'Enel", "Mi prepari un modello di fattura vuoto che poi compilo io?", "Fammi la nota di credito per la fattura di dicembre", "mi fai una fattura proforma per Ugo?",
          "Mi fai una copia in PDF della fattura di dicembre? sta nei Documenti", "mi fai la fattura di dicembre in pdf che la devo mandare", "Mi fai la fattura di dicembre in inglese, che il cliente è di Londra", "crea una tabella con numero, data e totale prendendo i dati dalle fatture", "Ma secondo te le fatture vanno bene fatte così?",
          "Mi prepari la fattura per Ugo, la 20?", "Mi fai la fattura 20/2026 per Ugo?", "mi fai la fattura per Ugo, il numero è il 20", "Fammi la fattura venti per Ugo", "mi prepari la fattura per Ugo, è la ventesima", "mi fai la fattura per Ugo, siamo arrivati alla 22", "mi prepari la fattura per Ugo, parti dal 30 col numero",
          "Mi fai la fattura per Ugo, 300 euro? Il numero lo metto io", "Mi stampi la fattura per Ugo?", "Trovami la fattura per Ugo di dicembre", "Mi fai i conti per Ugo? La fattura è nella cartella fatture", "Mi correggi la fattura per Ugo? Il totale è sbagliato", "Cancella la fattura per Ugo", "Quanto ho chiesto nella fattura per Ugo?"):
    ver(tocca(SUE, q) == "", f"zitto: {q}", tocca(SUE, q))
for q, n in (("Mi fai la fattura per Ugo con data 31 dicembre? Come le altre", "17/2026"), ("Mi fai la fattura per Ugo, 300 euro, datata 31/12/2026, come le altre", "17/2026"), ("Mi fai la fattura a Ugo con data 31.12.2026", "17/2026"), ("Mi fai la fattura a Ugo? Mettila al 31 dicembre, come le altre", "17/2026"),
             ("Mi fai la fattura per Ugo? I lavori sono in data 10 dicembre 2026, la fattura la faccio oggi", "1/2027"), ("Mi fai la fattura a Ugo per la traduzione consegnata in data 20 dicembre 2026? Come le altre", "1/2027"), ("Mi fai la fattura a Ugo? scadenza pagamento in data 31 gennaio 2027", "1/2027"),
             ("Mi prepari la fattura per Ugo Verdolini? Sono 12 ore a 30 euro", "1/2027"), ("Fammi una nuova fattura per la ditta Verdolini, 450 euro, uguale all'ultima", "1/2027"), ("Mi serve la fattura per Ada, 200 euro per la consulenza di dicembre", "1/2027"), ("Devo fare la fattura a Ugo: 5 cartelle a 14 euro. Me la prepari come le altre?", "1/2027")):
    ver(tocca(SUE, q) == n, f"{n}: {q}", tocca(SUE, q))
D = "Mi fai la fattura per Ugo, con data 20 dicembre 2026? Come le altre"
ENEL = "ENEL ENERGIA\nFattura n. 451277/2026\nData: 3/3/2026\nCliente: Livia Conti"
IDRAULICO = "IDRAULICA VERDOLINI SNC\nFattura n. 212/2026\nData: 3/3/2026\nCliente: Livia Conti\nRiparazione caldaia 120,00"
ver(tocca({**SUE, "enel.docx": ENEL}, D) == "17/2026" == tocca({**SUE, "idraulico.docx": IDRAULICO}, D), "le fatture ricevute non sono le sue", (tocca({**SUE, "enel.docx": ENEL}, D), tocca({**SUE, "idraulico.docx": IDRAULICO}, D)))
ver(tocca({"enel.docx": ENEL}, D) == "", "solo fatture ricevute: zitto")
ver(N._in_cima("Livia Conti\nFattura del 12/12/2026 n. 17\nA: Ugo")["n"] == 17, "«Fattura del 12/12/2026 n. 17»", N._in_cima("Livia Conti\nFattura del 12/12/2026 n. 17\nA: Ugo"))
for testo in ("Gentile Ugo,\nin allegato la fattura n. 23/2026 del 12/11/2026", "Sollecito di pagamento\nFattura n. 23/2026 del 12/11/2026 non ancora pagata", "Elenco fatture 2026\nFattura n. 1/2026 Ugo 100", "NOTA DI CREDITO\nFattura n. 23/2026 stornata\nData 12/11/2026"):
    ver(N._in_cima(testo) is None, f"non è una fattura: {testo[:30]}", N._in_cima(testo))
for extra in ("Fattura_Verdolini_2026.pdf", "fattura 12.docx", "fattura enel dicembre 2026.pdf", "fattura 2026-12-04.docx", "fattura telefono 11-2026.pdf", "fattura elettronica IT01234567890_00012.xml"):
    ver(tocca(SUE, D, stato(*SUE, extra)) == "", f"ce n'è una che non si capisce: {extra}", tocca(SUE, D, stato(*SUE, extra)))
ver(tocca(SUE, D, stato(*SUE, "fattura 17-2026.docx")) == "18/2026", "una non letta, col numero nel nome", tocca(SUE, D, stato(*SUE, "fattura 17-2026.docx")))
ver(tocca({"a.docx": f("3/11", "9 novembre 2026"), "b.docx": f("4/12", "9 dicembre 2026")}, D) == "", "«4/12» è la quarta di dicembre: non si sa")


def pronto_per(q):
    s = stato(*SUE)
    N.nota(s, q, {f"Documenti/fatture/{k}": t for k, t in SUE.items()}, OGGI)
    return s


DUE = "Mi fai due fatture, una per Ugo con data 30 dicembre 2026 e una per Ada con data 4 gennaio 2027?"
ver([N.fermo(s, a) for s in (pronto_per(DUE),) for a in (crea("17/2026", "30 dicembre 2026"), crea("1/2027", "4 gennaio 2027"))] == ["", ""], "una di dicembre e una di gennaio")
ver([N.fermo(s, a) for s in (pronto_per(DUE),) for a in (crea("1/2027", "4 gennaio 2027"), crea("17/2026", "30 dicembre 2026"))] == ["", ""], "e al contrario")
for nome, a in (("i lavori di dicembre sopra la data", {"formato": "word", "titolo": "Fattura n. 1/2027", "sezioni": [{"testo": "Lavori svolti dal 1 dicembre 2026 al 20 dicembre 2026\nData: 2 gennaio 2027"}]}),
                ("un sollecito", {"formato": "word", "titolo": "Sollecito di pagamento", "sezioni": [{"titolo": "Fattura n. 16/2026", "testo": "Gentili signori,\nla fattura in oggetto del 4 dicembre 2026 non risulta ancora pagata."}]}),
                ("una nota di credito", {"formato": "word", "titolo": "Nota di credito n. 1/2027", "sezioni": [{"testo": "Fattura n. 16/2026 del 4 dicembre 2026 stornata per intero"}]}),
                ("un elenco", {"formato": "excel", "titolo": "Elenco fatture", "fogli": [{"nome": "Fatture", "righe": [["Documento", "Data"], ["Fattura 1/2026", "09/01/2026"]]}]}),
                ("senza numero", {"formato": "word", "titolo": "Fattura", "sezioni": [{"testo": "Data: 2 gennaio 2027\nNumero: da definire"}]}),
                ("due in un file", {"formato": "word", "titolo": "Fattura n. 1/2027", "sezioni": [{"testo": "Data: 2 gennaio 2027"}, {"titolo": "Fattura n. 2/2027", "testo": "x"}]})):
    ver(N.fermo(pronto_per(CHIEDE), a) == "", f"passa: {nome}", N.fermo(pronto_per(CHIEDE), a))
ver("ripeti la chiamata com'era" in N.fermo(pronto_per(CHIEDE), crea("16/2026", "4 dicembre 2026")), "una copia di quella che c'è: si dice una volta, e poi passa")

t0 = time.time()
for p in ("fattura n. ", "fattura ", "1/2026 ", "fattura\n", "9", "preventivo 12 del ", "a", "in data ", "il numero "):
    lungo = p * 40_000
    N.nota(stato("a.docx"), lungo, {"a.docx": lungo, "b.docx": f("1/2026", lungo)}, OGGI)
    N.nota(stato("a.docx"), CHIEDE, {"Documenti/fatture/a.docx": lungo}, OGGI)
    N.fermo(pronto(), crea(lungo, lungo))
ver(time.time() - t0 < 6, "testi enormi", time.time() - t0)
# ---- dette in un altro modo (2/1/2027)
for q_, si_ in (('che numero devo mettere sulla prossima fattura?', 1), ("qual è l'ultimo numero di ricevuta che ho fatto?", 1), ("fai un'altra fattura uguale alla 12 ma col numero successivo", 1), ('che numero ha la fattura di Ada?', 0), ('a che numero chiamo per la fattura?', 0), ("che numero di telefono c'è sulla fattura?", 0), ('quante fatture ho fatto nel 2026?', 0)):
    ver(bool(N.vuole(q_)) is bool(si_), f"{'parte' if si_ else 'non e per lui'}: {q_}")
fine()
