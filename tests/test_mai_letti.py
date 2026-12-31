"""«Le bolle le ho messe nella cartella Bolle: riempimi la colonna Arrivati», e la prima cosa che faceva l'AI era scrivere dieci numeri mai letti (app/mai_letti.py, 26/12/2026).

File veri in una casa finta, AI finta che rifa' lo sbaglio di quella vera. Nomi e numeri inventati."""
import time

from casa_finta import DOC, SC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

from openpyxl import Workbook, load_workbook

from app import mai_letti as M

CHIESTO = ("La merce per il negozio è arrivata in tre volte e le bolle le ho messe nella cartella Bolle, sul desktop. Nell'ordine che avevo fatto, ordine grossista.xlsx, lì dentro anche lui, riempimi la colonna Arrivati "
           "con quanti pezzi sono arrivati di ogni articolo. E alla fine dimmi quali non tornano con quello che avevo ordinato.")
ORDINE = {"CS-101": ("Piatti fondi", 48), "CS-102": ("Piatti piani", 48), "CS-115": ("Bicchieri da acqua", 60), "CS-120": ("Tazzine da caffè", 36), "CS-152": ("Scope", 12), "CS-171": ("Candele", 50)}
BOLLE = {"bolla 2281.txt": {"CS-101": 24, "CS-102": 48, "CS-115": 36}, "bolla 2290.txt": {"CS-101": 24, "CS-120": 36, "CS-171": 30}, "bolla 2304.txt": {"CS-115": 18, "CS-171": 22}}
GIUSTI = {c: sum(b.get(c, 0) for b in BOLLE.values()) for c in ORDINE}
INVENTATI = [{"Codice": "CS-101", "Arrivati": "30"}, {"Codice": "CS-102", "Arrivati": "45"}, {"Codice": "CS-103", "Arrivati": "20"}, {"Codice": "CS-104", "Arrivati": "55"}, {"Codice": "CS-171", "Arrivati": "30"}]
FOGLIO = "Desktop/Bolle/ordine grossista.xlsx"


def prepara():
    pulita()
    d = SC / "Bolle"
    d.mkdir()
    for n, pezzi in BOLLE.items():
        (d / n).write_text(f"Casalinghi all'ingrosso Verdolini\nDocumento di trasporto n. {n[6:10]}\n\nCodice   Articolo   Quantità\n" + "\n".join(f"{c}   {ORDINE[c][0]}   {q}" for c, q in pezzi.items()) + "\n", "utf-8")
    w = Workbook()
    w.active.title = "Ordine"
    w.active.append(["Codice", "Articolo", "Ordinati", "Arrivati"])
    for c, (n, q) in ORDINE.items():
        w.active.append([c, n, q, None])
    w.save(d / "ordine grossista.xlsx")


def arrivati():
    return {r[0].value: r[3].value for r in load_workbook(SC / "Bolle" / "ordine grossista.xlsx").active.iter_rows(min_row=2)}


def compila(righe, **altro):
    return [("pc_foglio", {"file": FOGLIO, "che": "compila", "righe": righe, **altro})]


# ---- 1. come nella prova con l'AI vera: numeri inventati alla prima mossa
prepara()
r, v = jack(CHIESTO, compila(INVENTATI, solo_vuote=True), compila([{"Codice": c, "Arrivati": q} for c, q in GIUSTI.items()]), "Ho riempito la colonna Arrivati. Non tornano: Bicchieri da acqua, 54 su 60; Scope, 0 su 12; Candele, 52 su 50.")
esito = next((x for m in v[1] if m["role"] == "tool" and not (x := str(m["content"])).startswith("PC1: ")), "")   # prima c'e' la cartella che ha guardato l'app
ver(esito.startswith("NON SCRITTO:") and ("«45»" in esito and "non li hai letti da nessuna parte" in esito or "hai messo 45, e fa 48" in esito), "i numeri inventati non entrano nel foglio", esito[:300])
tutto = " ".join(str(m["content"]) for m in v[1])
ver("LI HO GIA' APERTI IO" in tutto and all(b in tutto for b in BOLLE) and "Tazzine da caffè" in tutto, "e le tre bolle sono gia' aperte li' sotto", esito[:1500])
ver(arrivati() == GIUSTI, "il foglio ha i pezzi arrivati davvero", arrivati())
ver(len(v) <= 4 and "Candele" in r["reply"], "in tre domande", (len(v), r["reply"][:200]))
# ---- 2. l'AI non fa altro: i conti li ha gia' fatti l'app, e il foglio lo riempie lei
prepara()
r, v = jack(CHIESTO, compila(INVENTATI), "Fatto.")
ver(arrivati() == GIUSTI, "anche se l'AI si ferma li', il foglio e' giusto", arrivati())
# ---- 3. chi legge prima non viene fermato
prepara()
r, v = jack(CHIESTO, [("pc_file_leggi", {"azione": "leggi", "cartella": "Desktop/Bolle", "file": list(BOLLE)})], compila([{"Codice": c, "Arrivati": q} for c, q in GIUSTI.items()]), "Fatto.")
ver(arrivati() == GIUSTI and not any("NON SCRITTO" in str(m["content"]) for m in v[-1] if m["role"] == "tool"), "dopo aver letto le bolle si scrive e basta", arrivati())
# ---- 4. un documento nuovo coi conti inventati
pulita()
(DOC / "Bollette").mkdir()
for m, (euro, chi) in {"gennaio": ("81,40", "luce"), "febbraio": ("64,15", "gas"), "marzo": ("39,90", "acqua")}.items():
    (DOC / "Bollette" / f"bolletta {m}.txt").write_text(f"Fornitura {chi}\nTotale da pagare: {euro} euro\n", "utf-8")
r, v = jack("nei Documenti c'è la cartella Bollette: fammi una tabella excel con il totale di ognuna",
            [("crea_file", {"formato": "excel", "titolo": "bollette", "fogli": [{"nome": "Bollette", "righe": [["Bolletta", "Totale"], ["gennaio", 120.5], ["febbraio", 98.3], ["marzo", 45.75]]}]})], "Ecco i totali.")
esito = next((x for m in v[1] if m["role"] == "tool" and not (x := str(m["content"])).startswith("PC1: ")), "")
ver(esito.startswith("NON SCRITTO:") and "81,40" in esito and "39,90" in esito, "un foglio nuovo coi totali inventati: prima si leggono le bollette", esito[:700])

# ---- 5. quando non si ferma niente
S = {"sul_pc": True, "messages": [{"role": "user", "content": CHIESTO}], "user_message": CHIESTO}
A = {"file": [FOGLIO], "che": "compila", "righe": INVENTATI}
ver([x.get("cartella") for x in M.dove(S, "pc_foglio", A, CHIESTO)] == ["Desktop/Bolle", "Bolle", "Desktop"], "dove si guarda, nell'ordine", M.dove(S, "pc_foglio", A, CHIESTO))
DETTI = CHIESTO + " Sono arrivati 30 piatti fondi, quarantacinque piani, 20, 55 e trenta candele."
for stato, a, chiesto, perche in (({}, A, DETTI, "i numeri li ha detti l'utente, anche a parole"), ({"letti_pc": ["Piatti 30, 45 pezzi, 20 e 55"]}, A, CHIESTO, "stavano in quello che ha letto"),
                                  ({"documenti_letti": {"Desktop/Bolle/bolla 2281.txt": "x"}}, A, CHIESTO, "una bolla l'ha letta: forse li ha sommati"), ({"mai_letti": True}, A, CHIESTO, "gliel'ha gia' detto"), ({"sul_pc": False}, A, CHIESTO, "non c'e' il PC"),
                                  ({}, {**A, "righe": INVENTATI[:1]}, CHIESTO, "un numero solo"), ({}, {**A, "righe": [{"Codice": "CS-101", "Arrivati": 3}, {"Codice": "CS-102", "Arrivati": 4}]}, CHIESTO, "numeri di una cifra"),
                                  ({}, {**A, "che": "guarda"}, CHIESTO, "guardare non e' scrivere"), ({}, A, "aumenta i prezzi del listino del 10%, listino.xlsx sul desktop", "non parla di documenti da cui prenderli"),
                                  ({"messages": [{"role": "user", "content": [{"type": "text", "text": CHIESTO}, {"type": "image_url", "image_url": {"url": "data:"}}]}]}, A, CHIESTO, "c'e' una foto allegata"),
                                  ({}, {**A, "righe": [{"Codice": "CS-101", "Data": "9/12/2026"}, {"Codice": "CS-102", "Data": "14/12/2026"}]}, CHIESTO, "le date non sono quantita'"),
                                  ({}, {**A, "righe": [{"Codice": "CS-101", "Totale": "=C2*E2"}, {"Codice": "CS-102", "Totale": "=C3*E3"}]}, CHIESTO, "le formule nemmeno")):
    ver(M.dove({**S, **stato}, "pc_foglio", a, chiesto) == [], f"non si ferma: {perche}", M.dove({**S, **stato}, "pc_foglio", a, chiesto))
ver(M.dove({**S, "documenti_letti": {FOGLIO: "Codice | Arrivati"}}, "pc_foglio", A, CHIESTO), "ha letto solo il foglio da riempire: le bolle mancano")
ver(M.dove(S, "pc_foglio", {**A, "righe": '[{"Codice": "CS-101", "Arrivati": "30"}, {"Codice": "CS-102", "Arrivati": "45"}]'}, CHIESTO), "le righe scritte come testo")
for detto, voglio in (("le fatture stanno nella cartella «Fatture 2026» nei documenti: riempi la colonna", "Documenti/Fatture 2026"), ("the invoices are in the Invoices folder on my desktop: fill in the Total column", "Desktop/Invoices"), ("compila il foglio con le ricevute della cartella delle Spese Casa", "Spese Casa")):
    d = M.dove({**S, "messages": []}, "pc_foglio", {**A, "file": ["totali.xlsx"]}, detto)
    ver(d and d[0].get("cartella") == voglio, f"«{detto[:50]}»: {voglio}", d)
FATTURE = CHIESTO + " Poi aggiungi al registro le fatture che stanno lì."
ver(M.dove(S, "pc_foglio", {"file": ["registro.xlsx"], "che": "aggiungi", "righe": [{"N. fattura": "99", "Cliente": "Bassetti"}, {"N. fattura": "98", "Cliente": "Rossini"}]}, FATTURE) == [], "il numero che viene dopo lo mette il programma: quello dell'AI non conta")
ver(M.dove(S, "pc_foglio", {"file": ["registro.xlsx"], "che": "aggiungi", "righe": [{"N. fattura": "99", "Importo": "120"}, {"N. fattura": "98", "Importo": "340"}]}, FATTURE), "ma l'importo inventato si'")
ver(M.dove(S, "pc_foglio", {"file": ["registro.xlsx"], "che": "aggiungi", "righe": [{"Numero pezzi": "99"}, {"Numero pezzi": "98"}]}, FATTURE), "e «Numero pezzi» e' una quantita'")
for strano in (None, 5, "x", [], {"righe": None}, {"righe": [None, 3, {"a": None}], "che": "compila"}, {"che": "compila", "righe": "[" * 5000}, {"che": "compila", "file": 7, "righe": INVENTATI}):
    M.dove(S, "pc_foglio", strano, CHIESTO)
    isinstance(strano, dict) and M.fermo(dict(S), "pc_foglio", strano, CHIESTO, "a | 30")

# aperto il documento, i numeri sono proprio quelli: si scrive senza un altro giro (26/12/2026)
OPERE = "«Documenti/opere.txt»\nIl cortile | Aldo Renzi | acquerello | 30 x 40 cm\nLa barca | Ivo Neri | olio | 50 x 70 cm\n\n«Documenti/festa.txt»\nRaduno in piazza | 10:00\nGara di aquiloni | 15:30\nCena sul prato | 20:00"
for testo, si, perche in (("Il cortile\nAldo Renzi\nacquerello, 30 x 40 cm", True, "tutti e due nella sua riga"), ("Il cortile\nAldo Renzi\nacquerello, 50 x 70 cm", False, "le misure sono di un altro quadro"), ("Il cortile\nAldo Renzi\nacquerello, 35 x 45 cm", False, "misure che non ci sono"),
                          ("Il cortile di Aldo Renzi\n30 x 40 cm", True, "la misura da sola, sotto al titolo"), ("Gara di aquiloni alle 15:30\nCena alle 20:00", True, "gli orari giusti"), ("Gara di aquiloni alle 10:00\nCena alle 20:00", False, "l'orario e' di un'altra cosa"),
                          ("Raduno, gara e cena\n10:00\n15:30", False, "orari soli, senza dire di che cosa")):
    no = M.fermo({**S, "messages": [{"role": "user", "content": "Fammi il cartellino"}]}, "crea_file", {"testo": testo}, "Fammi il cartellino", OPERE)
    ver((no == "") is si, f"{'si scrive' if si else 'si ferma'}: {perche}", no[:300])
for strano in ({}, {"sul_pc": True, "messages": None, "letti_pc": None, "documenti_letti": None}, {"sul_pc": True, "messages": [None, {"role": "tool"}, {"role": "user", "content": None}], "detti_prima": [("user", None)]}):
    M.dove(strano, "pc_foglio", A, CHIESTO)
t0 = time.time()
M.dove({**S, "letti_pc": ["12.345,67 " * 40_000] * 8}, "pc_foglio", {**A, "righe": [{"a": str(i), "b": "9" * 300} for i in range(400)]}, CHIESTO + " 1.234" * 500), M.dove(S, "crea_file", {"sezioni": "1.234,56 " * 40_000}, "cartella " * 700)
ver(time.time() - t0 < 4, "svelta anche con testi enormi", f"{time.time() - t0:.1f} s")
fine()
