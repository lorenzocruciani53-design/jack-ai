"""Righe quasi vuote in un foglio, coi documenti li' accanto mai aperti (righe_vuote.py). Nomi di fantasia."""
import casa_finta as H  # noqa: I001 - per prima: vuota le chiavi
import openpyxl
from app import righe_vuote as V

ver = H.ver
CHI = "Nei Documenti, nella cartella Barche, c'è barche.xlsx: due le ho già messe io, le schede delle altre sono lì accanto. Mettile nel foglio, una per riga, con tutte le colonne."
li = H.DOC / "Barche"
li.mkdir()


def nuovo():
    w = openpyxl.Workbook()
    f = w.active
    for r in (("Posto", "Nome", "Metri", "Anno"), (1, "Alba", 7, 1999), (2, "Zoe", 9, 2004)):
        f.append(r)
    w.save(li / "barche.xlsx")


nuovo()
(li / "scheda posto 3.txt").write_text("Posto 3. Nome: Gabbianella. Metri 6. Anno 2011.", "utf-8")
(li / "scheda posto 4.txt").write_text("Posto 4. Nome: Libeccio. Metri 11. Anno 1987.", "utf-8")
VUOTE = [{"Posto": str(n), "Nome": "", "Metri": "?", "Anno": ""} for n in (3, 4)]
PIENE = [{"Posto": "3", "Nome": "Gabbianella", "Metri": "6", "Anno": "2011"}, {"Posto": "4", "Nome": "Libeccio", "Metri": "11", "Anno": "1987"}]
F = {"file": "Documenti/Barche/barche.xlsx", "che": "aggiungi"}
_r, volte = H.jack(CHI, [("pc_foglio", {"file": F["file"], "che": "guarda"})], [("pc_foglio", {**F, "righe": VUOTE})], [("pc_foglio", {**F, "righe": PIENE})], "Ho aggiunto le due barche.")
detto = [str(m.get("content")) for v in volte for m in v if m.get("role") == "tool"]
ver(any("NON SCRITTO ANCORA" in d and "Gabbianella" in d and "Libeccio" in d for d in detto), "le righe vuote si fermano, e le schede sono gia' aperte", [d[:500] for d in detto])
righe = [tuple(str(c) for c in r) for r in openpyxl.load_workbook(li / "barche.xlsx").active.iter_rows(values_only=True)]
ver(len(righe) == 5 and righe[3] == ("3", "Gabbianella", "6", "2011") and righe[4][1] == "Libeccio", "e nel foglio entrano piene", righe)
# ---- le regole
A = {"file": ["Documenti/Barche/barche.xlsx"], "che": "aggiungi", "righe": VUOTE}
ver(V.dove({}, "pc_foglio", A, CHI) == "Documenti/Barche", "righe vuote e schede accanto")
s = {}
V.dove(s, "pc_foglio", A, CHI)
ver(V.dove(s, "pc_foglio", A, CHI) == "", "una volta sola")
ver(V.dove({"documenti_letti": {"Documenti/Barche/scheda posto 3.txt": "x"}}, "pc_foglio", A, CHI) == "", "se una l'ha gia' letta ci pensa mai_aperti.py")
ver(V.dove({"documenti_letti": {"Documenti/Barche/barche.xlsx": "x"}}, "pc_foglio", A, CHI) == "Documenti/Barche", "il foglio stesso non conta come letto")
LETTE = {"letti_pc": ["Posto 3. Gabbianella. Metri 6. Anno 2011.", "Posto 4. Libeccio. Metri 11. Anno 1987."]}
ver(V.dove(dict(LETTE), "pc_foglio", {**A, "righe": PIENE}, CHI, True) == "", "righe piene di cose lette: si scrive")
ver(V.dove({}, "pc_foglio", {**A, "righe": PIENE}, CHI + " La Gabbianella è di 6 metri, del 2011; il Libeccio di 11, del 1987.", True) == "", "righe piene di cose dette da lui: si scrive")
ver(V.dove({}, "pc_foglio", {**A, "righe": PIENE}, CHI, True) == "Documenti/Barche", "righe piene di numeri che non ha detto ne' letto nessuno: prima si aprono le schede")
ver(V.dove({}, "pc_foglio", {**A, "righe": VUOTE[:1]}, CHI) == "", "una riga sola: si scrive")
for t in ("Aggiungi al foglio soci.xlsx dieci righe vuote, da 11 a 20", CHI + " Quelle senza scheda lasciale vuote, le righe vuote le riempio io", "Nel foglio dei turni aggiungi i giorni da lunedì a venerdì, i nomi li metto io"):
    ver(V.dove({}, "pc_foglio", A, t) == "", f"le vuole cosi': {t[-50:]}")
# ---- le schede sono in una cartella dentro quella (27/12/2026, con un'AI vera: le righe erano rimaste vuote)
nuovo()
(li / "Schede").mkdir()
for n in (3, 4):
    (li / f"scheda posto {n}.txt").rename(li / "Schede" / f"scheda posto {n}.txt")
_r, volte = H.jack(CHI.replace("lì accanto", "lì accanto, in Schede"), [("pc_foglio", {"file": F["file"], "che": "guarda"})], [("pc_foglio", {**F, "righe": VUOTE})], [("pc_foglio", {**F, "righe": PIENE})], "Ho aggiunto le due barche.")
detto = [str(m.get("content")) for v in volte for m in v if m.get("role") == "tool"]
ver(any("NON SCRITTO ANCORA" in d and "Gabbianella" in d and "Libeccio" in d for d in detto), "le schede in una cartella accanto si aprono lo stesso", [d[:500] for d in detto])
# ---- lo stesso con «compila» (27/12/2026, con un'AI vera: «nel foglio e' gia' scritto in tutte le righe», e ne mancavano dieci)
nuovo()
K = [{"Posto": str(n), "Nome": "", "Metri": "", "Anno": ""} for n in (3, 4)]
_r, volte = H.jack(CHI.replace("lì accanto", "lì accanto, in Schede"), [("pc_foglio", {"file": F["file"], "che": "guarda"})], [("pc_foglio", {**F, "che": "compila", "solo_vuote": True, "righe": K})], [("pc_foglio", {**F, "che": "compila", "righe": K})],
                   [("pc_foglio", {**F, "righe": PIENE})], "Ho aggiunto le due barche.")
detto = [str(m.get("content")) for v in volte for m in v if m.get("role") == "tool"]
ver(any("NON SCRITTO ANCORA" in d and "Gabbianella" in d and "Libeccio" in d for d in detto), "anche con «compila» le schede si aprono", [d[:500] for d in detto])
ver(not any("gia' scritto in tutte le righe" in d for d in detto) and any("aggiungi" in d and "non ci sono ancora" in d or "Qui vanno aggiunte righe nuove" in d for d in detto), "e la seconda volta gli si dice che quelle righe vanno aggiunte", [d[:500] for d in detto])
# ---- righe inventate, con le schede in una cartella accanto mai aperta (27/12/2026, con un'AI vera: nove alberi mai letti, scritti nel foglio)
nuovo()
FINTE = [{"Posto": "3", "Nome": "Marea", "Metri": "14", "Anno": "2001"}, {"Posto": "4", "Nome": "Onda", "Metri": "15", "Anno": "1995"}]
for che in ("aggiungi", "compila"):
    nuovo()
    _r, volte = H.jack(CHI.replace("lì accanto", "lì accanto, in Schede"), [("pc_foglio", {**F, "che": che, "righe": FINTE})], [("pc_foglio", {**F, "righe": PIENE})], "Ho aggiunto le due barche.")
    detto = [str(m.get("content")) for v in volte for m in v if m.get("role") == "tool"]
    ver(any("NON SCRITTO ANCORA" in d and "non si inventano" in d and "Gabbianella" in d and "Libeccio" in d for d in detto), f"«{che}» con dati inventati: si aprono le schede", [d[:500] for d in detto])
    righe = [tuple(str(c) for c in r) for r in openpyxl.load_workbook(li / "barche.xlsx").active.iter_rows(values_only=True)]
    ver(len(righe) == 5 and {r[1] for r in righe[3:]} == {"Gabbianella", "Libeccio"}, f"«{che}»: nel foglio solo quelle vere", righe)
DUE = "Documenti/Barche: 2 cartelle, 1 file.\n- Foto/\n- Schede/\n- Vecchie/ (vuota)\n- barche.xlsx — 5 KB"
for t, che in (("sono in Schede", "B/Schede"), ("sono lì accanto", ""), ("in Foto e in Schede", "")):
    ver(V.dentro("B", DUE, t) == che, f"due cartelle, «{t}»: {che or 'non si sa'}", V.dentro("B", DUE, t))
H.fine()
