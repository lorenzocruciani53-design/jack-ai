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
fine()
