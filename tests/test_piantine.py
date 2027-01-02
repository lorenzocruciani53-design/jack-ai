"""Una piantina coi posti numerati: chi c'e' in ogni posto, e quali sono vuoti (foglio.posti_in_cima, ufficio._coi_posti): 2/1/2027."""
import io

import openpyxl
from casa_finta import DOC, fine, jack, pulita, ver

from app import casella_di_altri, foglio, ufficio

FILE, PRESI = "ABCDEFGHIL", [("Ferrero", "B", 1, 3), ("Lodi", "B", 9, 12), ("Marangoni", "C", 1, 6), ("Pasini", "C", 7, 8), ("Tosi", "D", 1, 1), ("Ughetti", "D", 7, 10), ("Valli", "D", 11, 11)]


def libro(corridoio="corridoio", sopra=True, numeri=range(1, 13), presi=PRESI) -> bytes:
    wb = openpyxl.Workbook()
    w = wb.active
    w.title = "Piantina"
    if sopra:
        w["A1"] = "Sabato 16 gennaio 2027, ore 21 - il palco è da questa parte"
        w.append([])
    n = list(numeri)
    w.append(["Fila", *n[:6], corridoio, *n[6:]])
    for f in FILE:
        riga = [f] + [None] * 13
        for chi, sua, da, a in presi:
            if sua == f:
                for p in range(da, a + 1):
                    riga[p if p <= 6 else p + 1] = chi
        w.append(riga)
    w.append([])
    w.append(["Posti liberi (senza la fila A)", "=COUNTBLANK(B5:N13)"])
    s = wb.create_sheet("Prenotazioni")
    for r in (["Nome", "Telefono", "Fila", "Posti", "Quanti", "Da pagare"], ["Ferrero", "333 5550741", "B", "dal 1 al 3", 3, 36], ["Lodi", "333 5550742", "B", "dal 9 al 12", 4, 42]):
        s.append(r)
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


X = libro()
t = ufficio.testo_excel(X, 50_000)[0]
righe = t.split("\n")
ver("Fila | 1 | 2 | 3 | 4 | 5 | 6 | corridoio | 7 | 8 | 9 | 10 | 11 | 12" in righe, "la riga dei numeri", t)
ver("D | 1: Tosi | 7: Ughetti | 8: Ughetti | 9: Ughetti | 10: Ughetti | 11: Valli | vuoti: dal 2 al 6 (5 di fila), 12" in righe, "chi c'è, e i posti vuoti", t)
ver("I | vuoti: dal 1 al 6 (6 di fila), dal 7 al 12 (6 di fila)" in righe and "Ferrero | 333 5550741 | B | dal 1 al 3 | 3 | 36" in righe, "una fila tutta libera, e l'altro foglio com'era", t)
ver("vuoti" in ufficio.testo_excel(libro(corridoio=None), 50_000)[0] and "9: Ughetti" in ufficio.testo_excel(libro(corridoio=None, sopra=False), 50_000)[0], "col corridoio vuoto")
ver("D | 8: Tosi" in ufficio.testo_excel(libro(numeri=range(8, 20)), 50_000)[0], "le ore dalle 8 alle 19")
ver("Foglio «Piantina»: nomi delle colonne alla riga 3: A «Fila», B «1»" in foglio.racconta(X, "t.xlsx"), "il PC sa quali sono i nomi", foglio.racconta(X, "t.xlsx"))
n, r = foglio.fai(X, "t.xlsx", {"che": "compila", "foglio": "Piantina", "righe": [{"Fila": "D", **{str(k): "Bonfanti" for k in range(2, 7)}}]})
w = openpyxl.load_workbook(io.BytesIO(n))["Piantina"]
ver([w.cell(7, c).value for c in range(1, 15)] == ["D", "Tosi", *["Bonfanti"] * 5, None, "Ughetti", "Ughetti", "Ughetti", "Ughetti", "Valli", None], "cinque posti scritti nella fila giusta", [w.cell(7, c).value for c in range(1, 15)])
n, r = foglio.fai(X, "t.xlsx", {"che": "scrivi", "foglio": "Piantina", "quale": "I", "colonna": "7", "valore": "Bonfanti"})
ver(openpyxl.load_workbook(io.BytesIO(n))["Piantina"]["I12"].value == "Bonfanti", "il posto 7 della fila I, dopo il corridoio", r)
# ---- quello che una piantina non è
for nome, righe_ in (("numeri sotto ai numeri", [["Serie", 1, 2, 3, 4, 5], ["Ada", 10, 12, 9, 8, 7], ["Ugo", 1, 2, 3, 4, 5], ["Ida", 4, 4, 4, 4, 4]]), ("tre colonne", [["Fila", 1, 2, 3], ["A", "x"], ["B", "y"]]), ("anni", [["Voce", 2023, 2024, 2025, 2026], ["Affitto", 100, 100, 100, 100], ["Luce", 20, 30, 20, 30]]),
                     ("una riga di dati", [["Nome", "Uno", "Due", "Tre", "Quattro"], ["Ada", 1, 2, 3, 4], ["Ugo", 2, 2, 2, 2], ["Ida", 5, 6, 7, 8]]), ("numeri a salti", [["Fila", 1, 3, 5, 9, 12], ["A", "x", "y"], ["B", "z"]])):
    wb = openpyxl.Workbook()
    for q in righe_:
        wb.active.append(q)
    b = io.BytesIO()
    wb.save(b)
    ver("vuoti:" not in ufficio.testo_excel(b.getvalue(), 9000)[0], f"non lo è: {nome}", ufficio.testo_excel(b.getvalue(), 9000)[0])
# ---- una richiesta intera
pulita()
DOC.mkdir(parents=True, exist_ok=True)
(DOC / "posti teatro.xlsx").write_bytes(X)
r, volte = jack("la piantina di sabato è posti teatro un excel nei documenti dove c'è un nome il posto è preso la famiglia bonfanti sono in cinque e vogliono stare attaccati nella stessa fila senza il corridoio in mezzo trovami la fila più avanti dove ci stanno la a no che è del comune e scrivici bonfanti",
                [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/posti teatro.xlsx"]})], [("pc_foglio", {"file": "Documenti/posti teatro.xlsx", "che": "compila", "foglio": "Piantina", "righe": [{"Fila": "D", **{str(k): "Bonfanti" for k in range(2, 7)}}]})],
                "Ho messo i Bonfanti in fila D, posti dal 2 al 6.")
w = openpyxl.load_workbook(DOC / "posti teatro.xlsx")["Piantina"]
ver([w.cell(7, c).value for c in range(3, 8)] == ["Bonfanti"] * 5 and "vuoti: dal 2 al 6 (5 di fila), 12" in str(volte), "in una richiesta vera", str(volte)[-900:])
# ---- sopra a chi c'è già non si scrive, se nessuno l'ha chiesto
pulita()
DOC.mkdir(parents=True, exist_ok=True)
(DOC / "posti teatro.xlsx").write_bytes(X)
CHIEDE = "nei documenti c'è posti teatro, un excel: dove c'è un nome il posto è preso. I Bonfanti sono in cinque e vogliono stare attaccati nella stessa fila: trovami la fila più avanti dove ci stanno, la A no, e scrivici Bonfanti"
MALE = {"Fila": "C", **{str(k): "Bonfanti" for k in range(7, 12)}}
GIUSTI = {"Fila": "D", **{str(k): "Bonfanti" for k in range(2, 7)}}
metti = lambda q: [("pc_foglio", {"file": "Documenti/posti teatro.xlsx", "che": "compila", "foglio": "Piantina", "righe": [q]})]  # noqa: E731
r, volte = jack(CHIEDE, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/posti teatro.xlsx"]})], metti(MALE), metti(GIUSTI), "Ho messo i Bonfanti in fila D, posti dal 2 al 6.")
w = openpyxl.load_workbook(DOC / "posti teatro.xlsx")["Piantina"]
ver([w.cell(6, c).value for c in (9, 10, 11)] == ["Pasini", "Pasini", None] and w.cell(7, 3).value == "Bonfanti", "Pasini resta al suo posto", [w.cell(6, c).value for c in range(1, 15)])
ver("NON SCRITTO ANCORA" in str(volte) and "7 (c'e' «Pasini»)" in str(volte) and "D (dal 2 al 6)" in str(volte), "dice chi c'è, e dove ci stanno", str(volte)[-1500:])
DIVISI = [{"Fila": "C", **{str(k): "Bonfanti" for k in range(9, 13)}}, {"Fila": "D", "2": "Bonfanti"}]
letto = lambda: {"documenti_letti": {"Documenti/posti teatro.xlsx": t}}  # noqa: E731
sparsi = lambda rr, testo=CHIEDE: casella_di_altri.posti_presi(letto(), {"file": ["Documenti/posti teatro.xlsx"], "che": "compila", "foglio": "Piantina", "righe": rr}, testo)  # noqa: E731
no = sparsi(DIVISI)
ver("4 posti nella riga «C», 1 posto nella riga «D»" in no and "D (dal 2 al 6)" in no and "C (" not in no, "quattro di qua e uno di là: cinque vicini ci sono", no)
ver(sparsi(DIVISI[:1]) and "5 posti vuoti" in sparsi(DIVISI[:1]), "quattro soli, e sono in cinque")
ver("E (dal 1 al 6, dal 7 al 12)" in sparsi([{"Fila": "E", **{str(k): "Bonfanti" for k in (5, 6, 7, 8, 9)}}]), "col corridoio in mezzo non sono vicini")
ver(sparsi([GIUSTI]) == "" and sparsi([{"Fila": "E", **{str(k): "Bonfanti" for k in range(7, 12)}}]) == "", "cinque vicini: va bene")
ver(sparsi(DIVISI, "metti Bonfanti in C dal 9 al 12 e in D al 2") == "", "se vicini non l'ha detto")
ver(sparsi([{"Fila": "E", **{str(k): "Gita" for k in range(3, 13)}}, {"Fila": "F", "1": "Gita", "2": "Gita", "3": "Gita"}], "la gita sono in 13, tutti vicini") == "", "tredici vicini non ci sono: si divide")
L_ = {"documenti_letti": {"Documenti/posti teatro.xlsx": t}}
chiama = lambda q, **k: {"file": ["Documenti/posti teatro.xlsx"], "che": "compila", "foglio": "Piantina", "righe": [q], **k}  # noqa: E731
st = {"documenti_letti": dict(L_["documenti_letti"])}
ver(casella_di_altri.posti_presi(st, chiama(MALE), CHIEDE) and not casella_di_altri.posti_presi(st, chiama(MALE), CHIEDE), "una volta sola: ripetuta passa")
for testo in ("Al posto di Pasini metti Bonfanti in fila C dal 7 all'11", "Sostituisci i Pasini coi Bonfanti in fila C", "I Pasini hanno disdetto: in fila C dal 7 all'11 scrivi Bonfanti", "Sposta i Pasini e metti Bonfanti in C dal 7 all'11"):
    ver(casella_di_altri.posti_presi({"documenti_letti": dict(L_["documenti_letti"])}, chiama(MALE), testo) == "", f"lo vuole lui: {testo}")
ver(casella_di_altri.posti_presi({"documenti_letti": dict(L_["documenti_letti"])}, chiama(GIUSTI), CHIEDE) == "", "i posti vuoti passano")
ver(casella_di_altri.posti_presi({"documenti_letti": dict(L_["documenti_letti"])}, chiama({"Fila": "C", "7": "Pasini", "8": "Pasini", "9": "Pasini"}), "Pasini viene con un amico in più, aggiungi il 9") == "", "chi c'era già resta lui")
ver(casella_di_altri.posti_presi({}, chiama(MALE), CHIEDE) == "" and casella_di_altri.posti_presi({"documenti_letti": {"Documenti/altro.xlsx": t}}, chiama(MALE), CHIEDE) == "", "il foglio non letto")
ELENCO = "[Foglio: Soci]\nNome | Quota | Stato | Telefono\nAda Neri | 20 | da pagare | 333 5550101\nUgo Bini | 20 | pagato | (vuota)\nIda Poli | 20 | da pagare | 333 5550102"
ver(casella_di_altri.posti_presi({"documenti_letti": {"Documenti/soci.xlsx": ELENCO}}, {"file": "Documenti/soci.xlsx", "che": "compila", "righe": [{"Nome": "Ada Neri", "Stato": "pagato"}]}, "Ada Neri ha pagato, segnalo") == "", "un elenco normale: si cambia e basta")
TURNI = "[Foglio: Turni]\nTurno | Lunedì | Martedì | Mercoledì | Giovedì | Venerdì\nMattina | Ada | Ugo | (vuota) | Ida | Ada\nSera | (vuota) | (vuota) | Ugo | Ida | Ugo"
q = {"file": "Documenti/turni.xlsx", "che": "compila", "righe": [{"Turno": "Mattina", "Martedì": "Elio", "Mercoledì": "Elio"}]}
ver("«Ugo»" in casella_di_altri.posti_presi({"documenti_letti": {"Documenti/turni.xlsx": TURNI}}, q, "metti Elio due mattine dove non c'è nessuno"), "anche nei turni: metà vuoti e metà no")
ver(casella_di_altri.posti_presi({"documenti_letti": {"Documenti/turni.xlsx": TURNI}}, q, "metti Elio martedì e mercoledì mattina") == "", "i giorni li ha detti lui")
fine()
