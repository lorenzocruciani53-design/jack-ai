"""«Mi ci aggiungi la pagina 2027 uguale a quella del 2026, ma con le caselle vuote?» (app/pagina_uguale.py, 1/1/2027). Senza AI e senza rete: i fogli sono veri, nella casa finta."""
from __future__ import annotations

import casa_finta  # noqa: F401
from casa_finta import *  # noqa: F401,F403

import json

import openpyxl
from openpyxl.utils import get_column_letter as L

from app import foglio, pagina_uguale, pc_strumenti, pronti_fogli
from app.pagina_uguale import quale

ANNI, MESI3, FINE = ["2025", "2026"], ["Gennaio", "Febbraio", "Marzo"], ["Novembre 2026", "Dicembre 2026"]
CHIEDE = ("Tutti gli anni a gennaio rifaccio a mano il foglio e ci perdo un pomeriggio. È spese di casa, un Excel nei Documenti. Mi ci aggiungi la pagina 2027 uguale a quella del 2026, con le stesse voci e i conti che si fanno da soli, "
          "ma con le caselle vuote che poi le riempio io? L'affitto invece scrivimelo già: sono 600 euro fino a marzo e 630 da aprile. Le altre pagine non toccarle.")

for t, nomi, g in (
    (CHIEDE, ANNI, ("2027", "2026", "voci")),
    ("Nel file spese fammi il foglio di aprile come quello di marzo ma vuoto", MESI3, ("Aprile", "Marzo", "voci")),
    ("aggiungi un foglio aprile uguale a gennaio", MESI3, ("Aprile", "Gennaio", "voci")),
    ("Mi prepari la linguetta di gennaio uguale a quella di dicembre, senza numeri?", FINE, ("Gennaio 2027", "Dicembre 2026", "voci")),
    ("Nel file ore.xlsx c'è il foglio Dicembre 2026. Fammene uno per gennaio, uguale ma vuoto.", FINE, ("Gennaio 2027", "Dicembre 2026", "voci")),
    ("aggiungi la pagina dell'anno nuovo uguale a quella dell'anno scorso, vuota", ANNI, ("2027", "2026", "voci")),
    ("crea il foglio della settimana prossima come le altre, da riempire", ["Settimana 1", "Settimana 2"], ("Settimana 3", "Settimana 2", "voci")),
    ("Duplicami il foglio 2026 e chiamalo Prova", ANNI, ("Prova", "2026", "tutto")),
    ("fai una copia esatta della pagina Dicembre 2026 e chiamala «Bozza»", FINE, ("Bozza", "Dicembre 2026", "tutto")),
    ("aggiungi una pagina Spagna uguale a Francia", ["Francia", "Italia"], ("Spagna", "Francia", "tutto")),
    ("aggiungi la pagina 2027, solo con le colonne uguali al 2026", ANNI, ("2027", "2026", "nomi")),
    ("Add a 2027 sheet with the same layout as 2026 but empty", ANNI, ("2027", "2026", "voci")),
    ("fammi un foglio 2026 uguale a quello del 2025", ANNI, None),   # c'e' gia'
    ("Nel foglio 2026 metti l'affitto uguale a quello di gennaio", ANNI, None),
    ("fammi un nuovo file excel 2027 uguale alla pagina 2026", ANNI, None),
    ("La pagina 2026 è uguale a quella del 2025?", ANNI, None),
    ("Nel foglio Francia aggiungi una riga uguale a quella di Nizza", ["Francia", "Italia"], None),
    ("Scrivi nella scheda di marzo lo stesso importo di febbraio", MESI3, None),
):
    q = quale(t, nomi)
    ver((q and (q["foglio"], q["uguale_a"], q["resta"])) == g, f"«{t[-60:]}» → {g}", q)


def prepara():
    pulita()
    w = openpyxl.Workbook()
    w.remove(w.active)
    for anno in (2025, 2026):
        f = w.create_sheet(str(anno))
        f.append([f"Spese di casa {anno}"])
        f.append(["In cassa a inizio anno", 1480 if anno == 2025 else "='2025'!M9"])
        f.append([])
        f.append(["Voce", "Gennaio", "Febbraio", "Marzo", "Aprile", "Maggio", "Giugno", "Luglio", "Agosto", "Settembre", "Ottobre", "Novembre", "Dicembre", "Totale"])
        for v, n in (("Stipendio", 1300), ("Affitto", 580), ("Spesa", 510)):
            f.append([v, *[n] * 12])
        f.append(["Resta", *[f"={L(k)}5-{L(k)}6-{L(k)}7" for k in range(2, 14)]])
        f.append(["In cassa a fine mese", "=B2+B8", *[f"={L(k - 1)}9+{L(k)}8" for k in range(3, 14)]])
        for y in range(5, 9):
            f.cell(y, 14).value = f"=SUM(B{y}:M{y})"
    w.save(DOC / "spese di casa.xlsx")
    (DOC / "spese di casa.xlsx").write_bytes(foglio.riempi_conti((DOC / "spese di casa.xlsx").read_bytes()))


def prova(*mosse, testo=CHIEDE, **k):
    prepara()
    prima = openpyxl.load_workbook(DOC / "spese di casa.xlsx")
    r, volte = jack(testo, *mosse, *["Ho aggiunto la pagina 2027, uguale a quella del 2026: l'affitto c'è già, il resto è da riempire."] * 4, **k)
    w = openpyxl.load_workbook(DOC / "spese di casa.xlsx")
    for a in ANNI:
        ver(list(w[a].values) == list(prima[a].values), f"la pagina {a} e' com'era")
    return r, volte, w


def a_posto(w, affitto=(None,) * 12) -> bool:
    if "2027" not in w.sheetnames:
        return False
    f = w["2027"]
    return (f["A1"].value == "Spese di casa 2027" and f["B2"].value == "='2026'!M9" and [c.value for c in f["A"]][4:] == ["Stipendio", "Affitto", "Spesa", "Resta", "In cassa a fine mese"] and tuple(f.cell(6, x).value for x in range(2, 14)) == tuple(affitto)
            and all(f.cell(y, x).value is None for y in (5, 7) for x in range(2, 14)) and f["N6"].value == "=SUM(B6:M6)")


FILE = "Documenti/spese di casa.xlsx"
LEGGI, GUARDA = [("pc_file_leggi", {"azione": "leggi", "file": [FILE]})], [("pc_foglio", {"file": FILE, "che": "guarda"})]
AFFITTO = [600] * 3 + [630] * 9
RIGA = {"Voce": "Affitto", **{m: v for m, v in zip("Gennaio Febbraio Marzo Aprile Maggio Giugno Luglio Agosto Settembre Ottobre Novembre Dicembre".split(), AFFITTO)}}
SCRIVE = [("pc_foglio", {"file": FILE, "che": "compila", "foglio": "2027", "righe": [RIGA]})]

r, volte, w = prova(LEGGI, [("pc_foglio", {"file": FILE, "che": "foglio", "foglio": "2027", "uguale_a": "2026", "resta": "voci"})], SCRIVE)
ver("LA PAGINA «2027» SI FA CON UNA CHIAMATA SOLA" in str(volte[1]), "letto il foglio, la chiamata e' pronta", str(volte[1][-1])[:600])
ver(a_posto(w, AFFITTO), "con la chiamata pronta, e poi l'affitto", "2027" in w.sheetnames and list(w["2027"].values))
ver(len(volte) <= 5, "in poche domande", len(volte))
ver('\\"Voce\\": \\"<com' in json.dumps(volte[2], ensure_ascii=False) or "\"Voce\": \"<com" in str(volte[2][-1].get("content")), "dopo, la riga da riempire ha i nomi veri delle colonne", str(volte[2][-1])[-700:])
r, volte, w = prova(GUARDA, [("pc_foglio", {"file": FILE, "che": "foglio", "foglio": "2027", "righe": [{"Voce": "Stipendio", "Gennaio": 0}, RIGA]})], SCRIVE)
ver("UNA CHIAMATA SOLA" in str(volte[1]), "anche solo guardando com'e' fatto")
ver(a_posto(w, AFFITTO), "la stava rifacendo riga per riga: si fa quella giusta", "2027" in w.sheetnames and list(w["2027"].values))
ver("Le righe che avevi scritto tu non le ho messe" in str(volte[2]), "e glielo si dice")
r, volte, w = prova([("pc_foglio", {"file": FILE, "che": "aggiungi", "foglio": "2027", "righe": [RIGA]})], SCRIVE)
ver(a_posto(w, AFFITTO), "aggiungeva le righe a una pagina che non c'era", "2027" in w.sheetnames and list(w["2027"].values))
r, volte, w = prova(LEGGI)
ver(a_posto(w), "risponde senza averla fatta: la fa l'app", w.sheetnames)
vecchia, pc_strumenti.VERSIONE = pc_strumenti.VERSIONE, "28"
r, volte, w = prova(LEGGI, [("pc_foglio", {"file": FILE, "che": "foglio", "foglio": "2027", "uguale_a": "2026"})])
ver("UNA CHIAMATA SOLA" not in str(volte[1]) and "NON FATTO" in str(volte[2]), "un Jack vecchio sul PC non la sa fare, e si dice", str(volte[2][-1])[:300])
pc_strumenti.VERSIONE = vecchia
ver(pronti_fogli.per_il_pc({"file": FILE, "che": "copia", "foglio": "2027", "uguale_a": "2026"})["che"] == "foglio", "«copia» e' una pagina nuova")
ver(pronti_fogli.l_ha_chiesto("foglio", "Fammi il foglio di aprile come quello di marzo"), "l'ha chiesto lui: nessun permesso")


# ---------------------------------------------------------------- dalla revisione dell'1/1/2027
DUE = ["Gennaio", "Febbraio"]


def capite(t, nomi=ANNI):
    return [(q["foglio"], q["uguale_a"], q["resta"]) for q in pagina_uguale.quali(t, nomi)]


# 1. la pagina non nasce se non l'ha chiesta: negazioni, domande, e altre cose uguali a…
for t, nomi in (
    ("Non aggiungere la pagina 2027 uguale a quella del 2026, la faccio io", ANNI),
    ("Non voglio un foglio 2027 uguale al 2026: voglio solo i totali del 2026", ANNI),
    ("Don't create a 2027 sheet like 2026, just tell me the total", ANNI),
    ("I don't need a 2027 sheet like the 2026 one", ANNI),
    ("Per ora non mi serve una copia del foglio 2026", ANNI),
    ("Senza duplicare il foglio 2026, dimmi come verrebbe il 2027", ANNI),
    ("Invece di creare un foglio 2027 uguale al 2026 aggiungi le righe sotto", ANNI),
    ("Aggiungi la pagina 2027 uguale a quella del 2026. Anzi no, lasciamo così.", ANNI),
    ("La pagina 2027 uguale a quella del 2026 la aggiungo io", ANNI),
    ("Ho già aggiunto la pagina 2027 uguale a quella del 2026, controlla i totali", ANNI),
    ("Se aggiungo la pagina 2027 uguale a quella del 2026 i grafici si rompono?", ANNI),
    ("Come si fa ad aggiungere un foglio 2027 uguale a quello del 2026?", ANNI),
    ("Come faccio a duplicare il foglio 2026 per il 2027 in Excel?", ANNI),
    ("Vorrei sapere se il foglio 2027 della commercialista è uguale a quello nostro del 2026", ANNI),
    ("Conviene fare un foglio nuovo per il 2027 uguale al 2026 o continuare sotto?", ANNI),
    ("Mi serve sapere quanto abbiamo speso nel foglio 2026, per fare un preventivo 2027 come quello dell'anno scorso", ANNI),
    ("How do I create a 2027 sheet like the 2026 one?", ANNI),
    ("Nel foglio 2026 aggiungi una colonna 2027 uguale a quella del 2026 ma vuota", ANNI),
    ("Aggiungi nel foglio 2026 una colonna 2027 uguale a quella del 2026", ANNI),
    ("Nel foglio 2026 aggiungi una riga Previsione 2027 uguale a quella del 2026", ANNI),
    ("Nel foglio 2026 fai una tabella 2027 con le stesse voci, accanto a quella che c'è", ANNI),
    ("Nel foglio Gennaio aggiungi una colonna Aprile uguale a quella di Marzo", MESI3),
    ("Nel foglio marzo copia la tabella di febbraio", DUE),
    ("Ho il foglio 2026 con la colonna Gennaio. Fammene un'altra uguale per febbraio", ANNI),
    ("Preparami una mail: il foglio 2027 sarà uguale a quello del 2026", ANNI),
    ("Metti nella scheda del 2026 le stesse voci che avevo messo nella bozza 2027", ANNI),
    ("Fammi una pagina web uguale a quella del 2026", ANNI),
    ("Aggiungi un foglio con il confronto fra 2026 e 2027, come quello del 2025", ANNI),
    ("Quando creo una pagina 2027 uguale al 2026 le formule si rompono: perché?", ANNI),
    ("Controlla che il foglio 2027 sia uguale a quello del 2026", ANNI),
    ("Nel foglio 2026 aggiungi la voce Palestra e mettila uguale al 2025", ANNI),
    ("fammi vedere il foglio 2026 come sarebbe nel 2027 con il 3% in più", ANNI),
):
    ver(capite(t, nomi) == [] and (not pagina_uguale.vuole(t) or "confronto" in t), f"non la chiede: «{t[:70]}»", capite(t, nomi))
# …e quelle vicine, che la chiedono
for t in ("Puoi aggiungere la pagina 2027 uguale a quella del 2026 ma vuota?", "Riesci a crearmi il foglio 2027 uguale a quello del 2026, da riempire?", "Non toccare le altre pagine, aggiungi la pagina 2027 uguale a quella del 2026 ma vuota", "Non ho la pagina 2027, me la aggiungi uguale a quella del 2026, vuota?",
          "Non so come si fa: aggiungimi la pagina 2027 uguale a quella del 2026, vuota", "Manca la pagina 2027: aggiungila uguale a quella del 2026, senza numeri", "Vorrei la pagina 2027 uguale a quella del 2026, da riempire", "Per il 2027 fammi un foglio uguale a quello del 2026, vuoto",
          "Dimmi quanto ho speso nel 2026 e aggiungi la pagina 2027 uguale a quella del 2026, vuota", "Aggiungi la pagina 2027 uguale a quella del 2026 ma vuota, e nella colonna Note scrivi «da fare»", "Se la pagina 2027 non c'è, aggiungila uguale a quella del 2026, vuota", "Potresti prepararmi il foglio del 2027 partendo da quello del 2026? Le caselle le riempio io", "rifammi il foglio del 2026 per il 2027, uguale ma senza numeri", "Create a new 2027 tab just like the 2026 one, but with the cells blank"):
    ver(capite(t) == [("2027", "2026", "voci")], f"la chiede: «{t[:70]}»", capite(t))

# 2. fra due pagine che si somigliano, quella di cui ha detto il nome; se non si sa, nessuna
for t, nomi, g in (
    ("Aggiungi la pagina Ferie 2027 uguale a quella Ferie 2026, vuota", ["Ferie 2026", "Spese 2026"], [("Ferie 2027", "Ferie 2026", "voci")]),
    ("Aggiungi la pagina Ferie 2027 uguale a quella Ferie 2026, vuota", ["Spese 2026", "Ferie 2026"], [("Ferie 2027", "Ferie 2026", "voci")]),
    ("Mi aggiungi la pagina 2027 uguale a quella del 2026, vuota?", ["2025", "2026", "Riepilogo 2026"], [("2027", "2026", "voci")]),
    ("Guarda il riepilogo e aggiungi la pagina 2027 uguale a quella del 2026, vuota", ["2026", "Riepilogo 2026"], [("2027", "2026", "voci")]),
    ("Aggiungi il foglio Riepilogo 2027 uguale a quello del 2026, vuoto", ["2026", "Riepilogo 2026"], [("Riepilogo 2027", "Riepilogo 2026", "voci")]),
    ("aggiungi il foglio aprile uguale a gennaio, vuoto", ["Gennaio 2025", "Gennaio 2026"], [("Aprile 2026", "Gennaio 2026", "voci")]),
    ("Aggiungi la pagina 2027 uguale a quella del 2026, vuota", ["Spese di casa 2026", "Dati"], [("Spese di casa 2027", "Spese di casa 2026", "voci")]),
    ("Aggiungi la pagina 2027 uguale a quella del 2026", ["Ferie 2026", "Spese 2026"], []),
    ("Aggiungi la pagina Ferie 2027 uguale a quella delle Ferie 2026", ["Spese 2026"], []),
):
    ver(capite(t, nomi) == g, f"quale pagina: «{t[:60]}» fra {nomi}", capite(t, nomi))

# 3. il file: quello che ha nominato lui
V = "aggiungi la pagina 2027 uguale a quella del 2026, vuota"
for t, si, no in (
    (f"Guarda quanto ho fatturato in fatture.xlsx, poi in spese.xlsx {V}", "Documenti/spese.xlsx", "Documenti/fatture.xlsx"),
    (f"In spese.xlsx {V}, poi apri fatture.xlsx e dimmi il totale", "spese.xlsx", "fatture.xlsx"),
    (f"{V} in spese.xlsx. Poi guarda fatture.xlsx", "spese.xlsx", "fatture.xlsx"),
    (f"In spese.xlsx {V} e manda fatture.xlsx a Ines", "spese.xlsx", "fatture.xlsx"),
    (f"Guarda le fatture e poi nelle spese {V}", "spese.xlsx", "fatture.xlsx"),
    (f"Nel file delle ore {V}", "Ore Ines.xlsx", "spese.xlsx"),
    (CHIEDE, "spese di casa.xlsx", "fatture.xlsx"),
):
    ver(pagina_uguale.quanto_e_suo(t, si) > 1 >= pagina_uguale.quanto_e_suo(t, no) and pagina_uguale.in_ordine(t, [no, si])[0] == si, f"il file e' {si}: «{t[:60]}»", (pagina_uguale.quanto_e_suo(t, si), pagina_uguale.quanto_e_suo(t, no)))
ver(pagina_uguale.quanto_e_suo(V, "conti.xlsx") == 1, "senza nome, la chiamata si propone e basta")

# 4. «si chiama Spese» e' il file, non la pagina
for t, nomi, g in (
    (f"Ho un Excel (nei Documenti) che si chiama Spese (Casa): {V}", ANNI, [("2027", "2026", "voci")]),
    (f"Nel file chiamato Bilancio {V}", ANNI, [("2027", "2026", "voci")]),
    (f"Nel file che si chiama «spese di casa» {V}", ANNI, [("2027", "2026", "voci")]),
    ("Nel file spese duplica il foglio 2026 e chiamalo Prova", ANNI, [("Prova", "2026", "tutto")]),
    ("Aggiungi una pagina che si chiama Spagna, uguale a Francia, vuota", ["Francia", "Italia"], [("Spagna", "Francia", "voci")]),
    ("Nel file che si chiama Viaggi fai una copia della pagina Francia e chiamala «Spagna»", ["Francia", "Italia"], [("Spagna", "Francia", "tutto")]),
):
    ver(capite(t, nomi) == g, f"il nome: «{t[:70]}»", capite(t, nomi))

# 5. piu' pagine insieme: tutte, o nessuna
DODICI = [m for m in "Febbraio Marzo Aprile Maggio Giugno Luglio Agosto Settembre Ottobre Novembre Dicembre".split()]
for t, nomi, g in (
    ("aggiungi i fogli marzo e aprile uguali a febbraio, vuoti", DUE, ["Marzo", "Aprile"]),
    ("Aggiungi i fogli aprile, maggio e giugno uguali a marzo, vuoti", MESI3, ["Aprile", "Maggio", "Giugno"]),
    ("Fammi i fogli da febbraio a dicembre uguali a gennaio, vuoti", ["Gennaio"], DODICI),
    ("Fammi i fogli da gennaio a dicembre uguali a quello di gennaio, vuoti", ["Gennaio"], DODICI),
    ("Aggiungi le pagine 2027 e 2028 uguali a quella del 2026, vuote", ANNI, ["2027", "2028"]),
    ("aggiungi le pagine dal 2027 al 2030 uguali al 2026", ANNI, ["2027", "2028", "2029", "2030"]),
    ("aggiungi i fogli gennaio, febbraio e marzo 2027 uguali a dicembre 2026, vuoti", FINE, ["Gennaio 2027", "Febbraio 2027", "Marzo 2027"]),
    ("aggiungi i fogli da novembre a febbraio uguali a ottobre 2026, vuoti", ["Ottobre 2026"], ["Novembre 2026", "Dicembre 2026", "Gennaio 2027", "Febbraio 2027"]),
    ("aggiungi le pagine Settimana 4, 5 e 6 uguali alla Settimana 3", ["Settimana 2", "Settimana 3"], ["Settimana 4", "Settimana 5", "Settimana 6"]),
    ("Copia il foglio Marzo in aprile e maggio", MESI3, ["Aprile", "Maggio"]),
    ("aggiungi il foglio marzo uguale a febbraio, e poi anche aprile", DUE, []),
    ("aggiungi altri 2 fogli uguali a Settimana 3", ["Settimana 2", "Settimana 3"], []),
    ("aggiungi il foglio marzo uguale a febbraio, vuoto. L'affitto cambia da aprile.", DUE, ["Marzo"]),
    ("aggiungi la pagina 2027 uguale a quella del 2026 e poi dimmi il totale del 2026 e del 2025", ANNI, ["2027"]),
    ("aggiungi il foglio febbraio uguale a marzo 2026", ["Marzo 2026"], []),   # quello di prima, o quello del 2027?
):
    ver([q[0] for q in capite(t, nomi)] == g, f"quante: «{t[:70]}»", capite(t, nomi))
ver(capite("aggiungi i fogli marzo e aprile uguali a febbraio, vuoti", DUE) == [("Marzo", "Febbraio", "voci"), ("Aprile", "Marzo", "voci")], "aprile si fa da marzo: nelle formule «il mese prima» e' quello giusto")

# 9. coi numeri, o vuota
for t, nomi, resta in (
    ("crea una copia del foglio 2026 e chiamala 2027, non vuota: i numeri li correggo io", ANNI, "tutto"), ("Copia il foglio Marzo e chiamalo Aprile", MESI3, "tutto"), ("Aggiungi il foglio 2027 identico al 2026, senza svuotare niente", ANNI, "tutto"),
    ("Aggiungi il foglio 2027 uguale al 2026 con le stesse cifre", ANNI, "tutto"), ("Aggiungi la pagina 2027 uguale a quella del 2026, non vuota: lasciaci i numeri", ANNI, "tutto"), ("Copia i dati del foglio Marzo in un foglio Aprile", MESI3, "tutto"),
    ("Stampami il foglio 2026 e fammi una copia per il 2027", ANNI, "tutto"), ("Make a copy of the 2026 sheet and call it 2027", ANNI, "tutto"), ("Duplica la pagina 2026 per il 2027 e poi aggiungi una riga vuota in fondo", ANNI, "tutto"), ("Copia il foglio 2026 e chiamalo 2027. Poi aggiungi una riga vuota in fondo.", ANNI, "tutto"),
    ("Copia il foglio Marzo e chiamalo Aprile, ma vuoto", MESI3, "voci"), ("Aggiungi la pagina 2027 uguale a quella del 2026, ma non copiare i numeri", ANNI, "voci"), ("Please duplicate the 2026 tab, name it 2027 and clear the amounts", ANNI, "voci"), ("Copia il foglio 2026 e chiamalo 2027: non voglio i numeri vecchi", ANNI, "voci"), ("Fammi una copia del foglio 2026 per il 2027, senza i numeri", ANNI, "voci"), ("Copia la struttura del foglio 2026 in un foglio 2027", ANNI, "voci"), ("Duplica il foglio 2026 per il 2027. Le caselle lasciale vuote che le riempio io.", ANNI, "voci"),
):
    ver([q[2] for q in capite(t, nomi)] == [resta], f"{resta}: «{t[:70]}»", capite(t, nomi))

# 13. gli anni a cavallo
for t, nomi, g in (("crea la pagina 2027-2028 uguale a quella 2026-2027, vuota", ["2025-2026", "2026-2027"], "2027-2028"), ("crea la pagina dell'anno nuovo uguale all'ultima, vuota", ["2024-2025", "2025-2026"], "2026-2027"), ("crea la pagina dell'anno nuovo uguale all'ultima, vuota", ["2024-25", "2025-26"], "2026-27"),
                   ("crea la pagina della settimana prossima uguale all'ultima, vuota", ["Settimana 2 2026", "Settimana 3 2026"], "Settimana 4 2026"), ("aggiungi il foglio gennaio per il 2027 uguale a gennaio 2026, vuoto", ["Gennaio 2026"], "Gennaio 2027")):
    ver([q[0] for q in capite(t, nomi)] == [g], f"{g}: «{t[:60]}»", capite(t, nomi))

# frasi lunghissime, e cose che non sono frasi
import time  # noqa: E402

for t in ("aggiungi i fogli " + "marzo, " * 20000 + "uguali a febbraio", "non " * 20000 + V, "pagina " * 20000 + V, V + " non vuota senza" * 9000, "a.xlsx " * 9000 + V, "Aaaa 2027 " * 12000 + V, "a" * 200000):
    inizio = time.perf_counter()
    pagina_uguale.quali(t, [*ANNI, *MESI3, "Settimana 3"]), pagina_uguale.quanto_e_suo(t, "spese.xlsx")
    ver(time.perf_counter() - inizio < 0.05, "in un attimo", (t[:20], round(time.perf_counter() - inizio, 3)))
for nomi in (None, [], [None, "", 7], ["Settimana ³", "Mar²", "2026²"], ["1" * 5000]):
    ver(isinstance(pagina_uguale.quali("aggiungi il foglio dell'anno nuovo uguale all'ultimo", nomi), list), "nomi strani", nomi and str(nomi)[:40])


# ------------------------------------------------ le stesse cose, per intero
def libri(**file):
    pulita()
    for nome, pagine in file.items():
        w = openpyxl.Workbook()
        w.remove(w.active)
        for p in pagine:
            f = w.create_sheet(p)
            for riga in (["Voce", "Luce", "Gas", "Totale"], ["Affitto", 580, 581, "=SUM(B2:C2)"], ["Spesa", 510, 511, "=SUM(B3:C3)"]) if nome != "modulo" else (["Modulo delle ore"], [], ["Firma del responsabile"]):
                f.append(riga)
        w.save(DOC / f"{nome}.xlsx")
        (DOC / f"{nome}.xlsx").write_bytes(foglio.riempi_conti((DOC / f"{nome}.xlsx").read_bytes()))


def pagine(nome):
    return openpyxl.load_workbook(DOC / f"{nome}.xlsx").sheetnames


def leggi(nome):
    return [("pc_file_leggi", {"azione": "leggi", "file": [f"Documenti/{nome}.xlsx"]})]


def nuova(nome, foglio_, da, **k):
    return [("pc_foglio", {"file": f"Documenti/{nome}.xlsx", "che": "foglio", "foglio": foglio_, "uguale_a": da, **k})]


libri(spese=ANNI)
r, volte = jack("Guarda spese.xlsx e dimmi i totali. Non aggiungere la pagina 2027 uguale a quella del 2026, la faccio io.", leggi("spese"), *["Nel 2026 l'affitto fa 1.161 € e la spesa 1.021 €."] * 4)
ver(pagine("spese") == ANNI and "UNA CHIAMATA SOLA" not in str(volte), "ha detto di non farla: non nasce", pagine("spese"))
libri(fatture=ANNI, spese=ANNI)
r, volte = jack(f"Guarda quanto ho fatturato in fatture.xlsx, poi in spese.xlsx {V}", leggi("fatture"), leggi("spese"), *["Hai fatturato 2.182 €, e ho aggiunto la pagina 2027 in spese.xlsx."] * 4)
ver(pagine("fatture") == ANNI and pagine("spese") == [*ANNI, "2027"], "solo nel file che ha detto", (pagine("fatture"), pagine("spese")))
libri(spese=["Ferie 2026", "Spese 2026"])
r, volte = jack("In spese.xlsx aggiungi la pagina Ferie 2027 uguale a quella Ferie 2026, vuota", leggi("spese"), nuova("spese", "Ferie 2027", "Ferie 2026"), *["Ho aggiunto la pagina Ferie 2027."] * 4)
ver(pagine("spese") == ["Ferie 2026", "Spese 2026", "Ferie 2027"], "«Ferie 2027», non «Spese 2027»", pagine("spese"))
TRE = "In spese.xlsx aggiungi i fogli marzo e aprile uguali a febbraio, vuoti"
libri(spese=DUE)
r, volte = jack(TRE, leggi("spese"), *["Ho aggiunto i fogli Marzo e Aprile, uguali a Febbraio e vuoti."] * 4)
ver(pagine("spese") == [*DUE, "Marzo", "Aprile"], "dice di averle aggiunte tutte e due: ci sono tutte e due", pagine("spese"))
libri(spese=DUE)
r, volte = jack(TRE, nuova("spese", "Marzo", "Febbraio"), nuova("spese", "Aprile", "Febbraio"), *["Ho aggiunto Marzo e Aprile."] * 4)
w = openpyxl.load_workbook(DOC / "spese.xlsx")
ver(w.sheetnames == [*DUE, "Marzo", "Aprile"] and all(w[m]["B2"].value is None and w[m]["A2"].value == "Affitto" and w[m]["D2"].value == "=SUM(B2:C2)" for m in ("Marzo", "Aprile")), "con una chiamata nascono tutte, anche se l'AI non aveva letto il foglio", w.sheetnames)
ver("Il foglio «Aprile» c'e' gia': e' stato aggiunto un attimo fa, insieme a «Marzo»" in str(volte), "e alla seconda chiamata si dice che c'e' gia'")
libri(spese=ANNI)
r, volte = jack("In spese.xlsx crea una copia del foglio 2026 e chiamala 2027, non vuota: i numeri li correggo io", leggi("spese"), *["Ho copiato il foglio 2026 in 2027, coi suoi numeri."] * 4)
ver(openpyxl.load_workbook(DOC / "spese.xlsx")["2027"]["B2"].value == 580, "una copia coi numeri ha i numeri")
libri(spese=ANNI)
r, volte = jack("In spese.xlsx aggiungi la pagina 2027 uguale a quella del 2026", leggi("spese"), nuova("spese", "2027", "2026", resta="tutto"), *["Ho aggiunto la pagina 2027, uguale a quella del 2026."] * 4)
ver(openpyxl.load_workbook(DOC / "spese.xlsx")["2027"]["B2"].value == 580, "non ha detto se vuota: vale quello che sceglie l'AI")


def errori(volte):
    return sum(m.get("role") == "tool" and "niente che so riconoscere" in str(m.get("content")) for m in volte[-1])


libri(modulo=["Gennaio"])   # 16. niente da svuotare: l'errore consiglia «tutto», e la chiamata giusta passa
r, volte = jack("In modulo.xlsx aggiungi il foglio Febbraio uguale a Gennaio, vuoto", leggi("modulo"), nuova("modulo", "Febbraio", "Gennaio"), nuova("modulo", "Febbraio", "Gennaio", resta="tutto"), *["Ho aggiunto il foglio Febbraio."] * 4)
ver(pagine("modulo") == ["Gennaio", "Febbraio"] and errori(volte) == 1, "dopo un errore si fa quello che dice l'AI", (pagine("modulo"), errori(volte)))
libri(modulo=["Gennaio"])
r, volte = jack("In modulo.xlsx aggiungi il foglio Febbraio uguale a Gennaio, vuoto", leggi("modulo"), *["Non ci sono riuscito: in Gennaio non ci sono caselle da svuotare."] * 6)
ver(pagine("modulo") == ["Gennaio"] and errori(volte) == 1, "e l'app non ci riprova all'infinito", errori(volte))
# a meta': quello che c'e' e quello che manca
c = {"doc": "Documenti/spese.xlsx", "tutte": pagina_uguale.quali(TRE, DUE), "riga": {}, "fatte": [], "sicura": True, "resta_detto": True, "resta": "voci"}
t = pagina_uguale.dopo({"pagina_uguale": c}, {}, ["PC1: Aggiunto il foglio «Marzo»…", "Errore: il file e' aperto in Excel"], True)
ver(t.startswith("NON FATTO TUTTO: «Marzo» c'e' gia', ma «Aprile» no") and "aperto in Excel" in t and c["rinuncia"], "se una non riesce, si dice quale", t)
# ---- il mese, senza dire «pagina» (2/1/2027)
TURNI_ = ["Gennaio", "Febbraio"]
for t, nuova_ in (("mi serve anche marzo nel foglio dei turni, fatto come febbraio", "Marzo"), ("Nel file turni manca marzo: fammelo come febbraio", "Marzo"), ("aggiungi marzo uguale a febbraio", "Marzo"), ("Marzo fallo come febbraio, ma vuoto", "Marzo"), ("fammi marzo sullo stesso stampo di febbraio nel file dei turni", "Marzo"),
                  ("aggiungi marzo e aprile come febbraio", ""), ("fammi marzo come l'anno scorso", ""), ("Le spese di marzo fammele come febbraio", ""), ("aggiungi la colonna marzo come febbraio", ""), ("mi serve marzo, non febbraio", ""), ("dimmi se marzo è uguale a febbraio", ""), ("non aggiungere marzo come febbraio", "")):
    q_ = quale(t, TURNI_)
    ver((q_ or {}).get("foglio", "").lower() == nuova_.lower() and (not q_ or q_["uguale_a"] == "Febbraio") and not quale(t, ["Spese", "Entrate"]), f"il mese e basta: {t}", q_)
fine()
