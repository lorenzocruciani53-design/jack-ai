"""Le schede col numero le legge l'app (schede_numerate.py): ogni riga nuova del foglio prende i dati della sua. Nomi di fantasia."""
import time

import casa_finta as H  # noqa: I001 - per prima: vuota le chiavi
import openpyxl
from app import righe_numerate as N, schede_numerate as S

ver = H.ver
CHI = "Porto di Verdolini, 12 barche, numerate dall'1 al 12. Nei Documenti, cartella Porto, c'è barche.xlsx: tre le ho già messe io. Le schede delle altre sono lì accanto, in Schede. Mettile nel foglio, una per riga. Quelle che ci sono già non toccarle. Poi dimmi che cosa resta da misurare."
SCHEDE = {"barca 4.txt": "Barca 4\nLibeccio\nlunghezza 9 m\npescaggio 104 cm\nstato buono", "barca 7.txt": "Barca 7\nMaestrale\nlunghezza 11 m\npescaggio 133 cm\nstato: da rifare, la vernice è andata",
          "barca 5.txt": "Barca 5\nBrezza\nlunghezza 6 m\npescaggio 91 cm\nstato buono", "barca 9.txt": "Barca 9\nZefiro\nlunghezza 15 m\npescaggio: non preso, c'era la rete\nstato buono",
          "martedì.txt": "Porto, il mio giro di martedì 22 dicembre\nNumero 8: Grecale, lunghezza 17 metri, pescaggio 2,18 m, stato buono.\nNumero 11: Ostro, lunghezza 8 metri, pescaggio 0,98 m, stato discreto.\nPoi ha cominciato a piovere e sono rientrato."}
C = ("Nome", "Lunghezza (m)", "Pescaggio (cm)", "Stato")
GIUSTE = {4: ("Libeccio", "9", "104", "buono"), 7: ("Maestrale", "11", "133", "da rifare"), 8: ("Grecale", "17", "218", "buono"), 9: ("Zefiro", "15", "", "buono"), 11: ("Ostro", "8", "98", "discreto")}
R = lambda n, *v: dict(zip(("N.", *C), (str(n), *(v or ("",) * 4))))  # noqa: E731
C_E = {n: dict(zip(C, v)) for n, v in ((1, ("Alba", "7", "80", "buono")), (2, ("Zoe", "9", "99", "buono")), (5, ("Brezza", "6", "90", "discreto")))}

lette = S.schede(SCHEDE, C, CHI)
ver({n: tuple(x[0].get(c, "") for c in C) for n, x in lette.items() if n != 5} == GIUSTE, "le cinque schede, coi metri diventati centimetri", lette)
SBAGLIATE = [R(10, "Libeccio", "9", "104", "buono"), R(8, "Grecale", "17", "2,18", "buono"), R(9, "Zefiro", "15", "non preso", "buono"), R(12)]
a, dette = S.a_posto(SBAGLIATE, "N.", N._n, C_E, SCHEDE, CHI)
ver({N._n(r["N."]): tuple(r[c] for c in C) for r in a} == {**GIUSTE, 12: ("",) * 4}, "i dati del 4 nella riga 10, una misura nell'unita' sbagliata, «non preso» e due che mancavano", (a, dette))
ver(S.a_posto([R(n, *v) for n, v in GIUSTE.items()], "N.", N._n, C_E, SCHEDE, CHI)[1] == [], "quelle giuste non si toccano")
ver(len(S.a_posto([R(8, *GIUSTE[8])], "N.", N._n, C_E, SCHEDE, "Metti nel foglio solo la barca 8")[0]) == 1, "ne vuole una sola: le altre non si aggiungono")
ver(S.diverse(C_E, SCHEDE, CHI) == ["5: nel foglio «Pescaggio (cm)» e' 90, in «barca 5.txt» e' 91"], "quella che c'era non si tocca, ma si dice", S.diverse(C_E, SCHEDE, CHI))
ver(4 not in S.schede({**SCHEDE, "barca 4 bis.txt": "Barca 4\nLibeccio\nlunghezza 12 m\npescaggio 104 cm"}, C, CHI), "due schede che non vanno d'accordo: non si sceglie")
for perche, carte, colonne in (("una lettera qualunque", {"lettera.txt": "Gentile Verdolini,\nle scrivo per il lavoro.\nCordiali saluti"}, C), ("colonne che cominciano uguale", SCHEDE, ("Stato", "Stagione", "Nome")), ("un foglio", {"dati.xlsx": SCHEDE["barca 4.txt"]}, C),
                               ("«Lunghezza 9» non e' la barca 9", {"x.txt": "Lunghezza 9\nStato 3\nPescaggio 4"}, C)):
    ver(S.schede(carte, colonne, CHI) == {}, f"niente da leggere: {perche}", S.schede(carte, colonne, CHI))
for testo, unita, atteso in (("17 metri", "m", "17"), ("2,18 m", "cm", "218"), ("150 cm", "m", "1,5"), ("12", "kg", "12"), ("3 kg", "m", ""), ("non presa", "cm", ""), ("da rifare", "", "da rifare")):
    ver(S._valore(testo, unita) == atteso, f"«{testo}» in {unita or 'parole'} = «{atteso}»", S._valore(testo, unita))

# ---- tutto il giro, con l'AI che sbaglia come quella vera
li = H.DOC / "Porto"
(li / "Schede").mkdir(parents=True)
for nome, testo in SCHEDE.items():
    (li / "Schede" / nome).write_text(testo, "utf-8")


def nuovo():
    w = openpyxl.Workbook()
    f = w.active
    for r in (("N.", *C), *((n, *(int(x) if x.isdigit() else x for x in v.values())) for n, v in C_E.items())):
        f.append(r)
    w.save(li / "barche.xlsx")


def dentro():
    return {str(r[0]): tuple("" if c is None else str(c) for c in r[1:5]) for r in list(openpyxl.load_workbook(li / "barche.xlsx").active.iter_rows(values_only=True))[1:]}


ATTESO = {**{str(n): tuple(v.values()) for n, v in C_E.items()}, **{str(n): v for n, v in GIUSTE.items()}}
F = {"file": "Documenti/Porto/barche.xlsx"}
for che, righe in (("compila", [R(n) for n in range(1, 13)]), ("aggiungi", [R(n) for n in (4, 7, 8, 9, 10, 11, 12)])):
    nuovo()
    testo, volte = H.jack(CHI, [("pc_foglio", {**F, "che": che, "righe": righe})], "Ho messo le barche nel foglio. Restano da misurare il pescaggio della 9 e le barche 3, 6, 10 e 12.")
    detto = [str(m.get("content")) for v in volte for m in v if m.get("role") == "tool"]
    ver(dentro() == ATTESO, f"«{che}» con le righe vuote: in un colpo solo ci sono tutte, giuste", (dentro(), [d[:500] for d in detto]))
    ver(any("nel foglio «Pescaggio (cm)» e' 90" in d and "non ci sono i numeri 3, 6, 10, 12" in d for d in detto), "e gli dice che cosa resta", [d[-900:] for d in detto])
# ---- la misura che nessuno ha preso, inventata col numero di un'altra scheda (AI vera, 27/12/2026)
DOPO = {**C_E, **{n: dict(zip(C, v)) for n, v in GIUSTE.items()}}
I = lambda r, chi=CHI: S.inventati(r, "N.", N._n, DOPO, SCHEDE, chi)  # noqa: E731, E741
r_, t_ = I([R(9, "", "", "104", ""), R(5, "", "", "91", "")])
ver(r_[0]["Pescaggio (cm)"] == "" and r_[1]["Pescaggio (cm)"] == "91" and len(t_) == 1 and "«Pescaggio (cm)» della 9" in t_[0], "il pescaggio della 9 non lo dice nessuno: resta vuoto", (r_, t_))
ver(I([R(9, "", "", "140", "")], CHI + " Il pescaggio della 9 è 140.")[1] == [] and I([R(3, "Nora", "7", "88", "buono")])[1] == [], "detto dall'utente, o una riga senza scheda: si scrive")
nuovo()
testo, volte = H.jack(CHI, [("pc_foglio", {**F, "che": "compila", "righe": [R(n) for n in range(1, 13)]}), ("pc_foglio", {**F, "che": "compila", "righe": [R(9, "", "", "104", "")], "solo_vuote": True})], "Ho messo le barche nel foglio. Resta da misurare il pescaggio della 9, e le barche 3, 6, 10 e 12.")
detto = [str(m.get("content")) for v in volte for m in v if m.get("role") == "tool"]
ver(dentro() == ATTESO and any("NON SCRITTO" in d and "resta vuota" in d for d in detto), "nel foglio vero la casella resta vuota", (dentro(), [d[-400:] for d in detto]))
t0 = time.time()
for lungo in ("Barca 4\n" * 4000, "Numero 8: " + "x, " * 9000, "a" * 30000, "Barca " * 6000):
    S.schede({"x.txt": lungo}, C, CHI)
ver(time.time() - t0 < 3, "con testi enormi resta svelto", f"{time.time() - t0:.1f} s")
H.fine()
