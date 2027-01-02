"""«Il totale in fondo non mi torna, trovami che cosa non va e sistemalo»: il foglio lo guarda un programma (app/totale_che_non_torna.py), e «Ho sistemato il foglio» detto senza aver cambiato niente non passa."""
import datetime
import io
import pathlib
import re
import sys
import time
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from casa_finta import DOC, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import openpyxl

from app import foglio, totale_che_non_torna as K, vuole_fare

G = datetime.date
CH = "Il totale del foglio non mi torna, trovami che cosa non va e sistemalo"
SOLDI = [61.4, 650.0, 173.25, 238.5, 291.35, 52.0, 181.05, 263.4]
SOMMA = round(sum(SOLDI), 2)


def righe(**k) -> list[list]:
    return [[G(2026, 1 + i, 3 + i), f"Ditta {chr(65 + i)}", k.get(f"v{i}", v)] for i, v in enumerate(SOLDI)]


def libro(rr, testa=("Data", "A chi", "Euro"), altri=(), ritocca=None, nome="Spese") -> bytes:
    w = openpyxl.Workbook()
    f = w.active
    f.title = nome
    for r in (["Spese 2026"], [], list(testa), *rr):
        f.append(list(r))
    for riga in f.iter_rows():
        for c in riga:
            c.number_format = "DD/MM/YYYY" if isinstance(c.value, G) else "#,##0.00" if isinstance(c.value, float) else c.number_format
    for n, contenuto in altri:
        g = w.create_sheet(n)
        for r in contenuto:
            g.append(list(r))
    if ritocca:
        ritocca(w, f)
    b = io.BytesIO()
    w.save(b)
    return foglio.riempi_conti(b.getvalue())


def dentro(dati: bytes, da: str, a: str) -> bytes:
    """Lo stesso file, con un pezzo del primo foglio riscritto: i risultati come li salva Excel."""
    z, b = zipfile.ZipFile(io.BytesIO(dati)), io.BytesIO()
    with zipfile.ZipFile(b, "w") as y:
        for n in z.namelist():
            t = z.read(n)
            y.writestr(n, re.sub(da, a, t.decode("utf8")).encode("utf8") if n.endswith("sheet1.xml") else t)
    return b.getvalue()


def dopo(dati: bytes, d: dict, dove: str) -> tuple:
    """Le chiamate fatte davvero: la casella, letta con un altro programma, e quanto viene."""
    for a in d["chiamate"]:
        dati = foglio.fai(dati, "a.xlsx", a)[0]
    f, v = openpyxl.load_workbook(io.BytesIO(dati)), openpyxl.load_workbook(io.BytesIO(dati), data_only=True)
    return f[d["foglio"]][dove].value, v[d["foglio"]][d["casella"]].value


def che(d) -> list[str]:
    return [q["che"] for q in d["guasti"]] if d else []


# ---- numeri scritti come testo: in tutti i modi, e dopo la chiamata sono numeri veri
for scritto, vale in (("238.50", 238.5), ("238,50", 238.5), ("1.250,00 €", 1250.0), ("€ 48", 48.0), (" 48 ", 48.0), ("48\xa0", 48.0), ("1,250.00", 1250.0), ("12,50-", -12.5), ("-12,50", -12.5), ("45,90 euro", 45.9), ("1 250,00", 1250.0), ("1.250", 1250.0)):
    dati = libro(righe(v3=scritto) + [[None, "TOTALE", "=SUM(C4:C11)"]])
    d = K.diagnosi(dati, "a.xlsx", CH)
    c, tot = dopo(dati, d, "C7") if d else (None, None)
    ver(che(d) == ["testo"] and (c == vale or c == f"={vale:g}") and abs(tot - (SOMMA - 238.5 + vale)) < 0.006 and abs(d["dopo"] - tot) < 0.006, f"testo {scritto!r}: numero vero, e il totale torna", (c, tot, d))

# con la casella in formato «Testo», o con l'apostrofo davanti
for nome, ritocca in (("formato Testo", lambda w, f: setattr(f["C7"], "number_format", "@")), ("apostrofo", lambda w, f: setattr(f["C7"], "quotePrefix", True))):
    dati = libro(righe(v3="238,50") + [[None, "TOTALE", "=SUM(C4:C11)"]], ritocca=ritocca)
    d = K.diagnosi(dati, "a.xlsx", CH)
    ver(d and abs(dopo(dati, d, "C7")[1] - SOMMA) < 0.006, f"{nome}: la somma lo conta", d)
dati = libro([[a, b, f"{c:.2f}".replace(".", ",")] for a, b, c in righe()] + [[None, "TOTALE", "=SUM(C4:C11)"]])
d = K.diagnosi(dati, "a.xlsx", CH)
ver(d and len(d["chiamate"]) == 1 and d["chiamate"][0]["che"] == "compila" and abs(dopo(dati, d, "C7")[1] - SOMMA) < 0.006, "tutta la colonna scritta come testo: una chiamata sola", d and d["chiamate"])
d = K.diagnosi(libro(righe(v3="1,250") + [[None, "TOTALE", "=SUM(C4:C11)"]]), "a.xlsx", CH)
ver(che(d) == ["testo"] and not d["chiamate"] and "non si capisce" in K.nota(d, "a.xlsx", True), "«1,250»: non si sa quanto sia, si chiede", d)
d = K.diagnosi(dati := libro(righe(v3="1,250") + [[None, "TOTALE", "=SUM(C4:C11)"]]), "a.xlsx", CH + ". Dovrebbe fare 1.673,70")
ver(d and d["torna"] == 1673.7 and dopo(dati, d, "C7")[1] == 1673.7, "«1,250», e ha detto quanto deve venire: si sa", d)
d = K.diagnosi(libro(righe(v3="45,90 circa") + [[None, "TOTALE", "=SUM(C4:C11)"]]), "a.xlsx", CH)
ver(che(d) == ["parole"] and not d["chiamate"], "«45,90 circa»: si dice, non si cambia", d)

# ---- la somma che non arriva in fondo, o che conta di troppo
for nome, rr, k, casella, formula, quanto in (
        ("si ferma prima", righe() + [[None, "TOTALE", "=SUM(C4:C8)"]], {}, "C12", "=SUM(C4:C11)", SOMMA),
        ("comincia dopo", righe() + [[None, "TOTALE", "=SUM(C5:C11)"]], {}, "C12", "=SUM(C4:C11)", SOMMA),
        ("a piu'", righe() + [[None, "TOTALE", "=C4+C5+C6+C7+C8+C9+C10"]], {}, "C12", "=SUM(C4:C11)", SOMMA),
        ("con l'IVA nella formula", righe() + [[None, "TOTALE", "=SUM(C4:C8)*1.22"]], {}, "C12", "=SUM(C4:C11)*1.22", SOMMA * 1.22),
        ("coi dollari", righe() + [[None, "TOTALE", "=SUM(C$4:C$8)"]], {}, "C12", "=SUM(C$4:C$11)", SOMMA),
        ("SUBTOTALE", righe() + [[None, "TOTALE", "=SUBTOTAL(9,C4:C8)"]], {}, "C12", "=SUBTOTAL(9,C4:C11)", SOMMA),
        ("conta se' stessa", righe() + [[None, "TOTALE", "=SUM(C4:C12)"]], {}, "C12", "=SUM(C4:C11)", SOMMA),
        ("conta il titolo", righe() + [[None, "TOTALE", "=SUM(C3:C11)"]], {"testa": ("Data", "A chi", 2026)}, "C12", "=SUM(C4:C11)", SOMMA),
        ("in un altro foglio", righe(), {"altri": [("Riepilogo 2026", [["Totale spese", "=SUM(Spese!C4:C8)"]])]}, "B1", "=SUM(Spese!C4:C11)", SOMMA),
        ("foglio con lo spazio nel nome", righe(), {"nome": "Spese casa", "altri": [("Anno", [["Totale", "=SUM('Spese casa'!C4:C8)"]])]}, "B1", "=SUM('Spese casa'!C4:C11)", SOMMA)):
    d = K.diagnosi(dati := libro(rr, **k), "a.xlsx", CH)
    c, tot = dopo(dati, d, casella) if d else (None, None)
    ver(c == formula and abs(tot - quanto) < 0.006 and d["casella"] == casella, f"{nome}: la formula giusta, e il totale", (c, tot, d))
mesi = []
for m, (mese, n) in enumerate((("gennaio", 3), ("febbraio", 2), ("marzo", 4)), 1):
    prima = len(mesi) + 4
    mesi += [[G(2026, m, 3 + i), f"Ditta {mese[:3]}{i}", 10.5 * (prima + i)] for i in range(n)] + [[None, f"Totale {mese}", f"=SUM(C{prima}:C{prima + n - 1})"]]
VERO = round(sum(r[2] for r in mesi if isinstance(r[2], float)), 2)
d = K.diagnosi(dati := libro(mesi + [[None, "TOTALE ANNO", "=SUM(C4:C15)"]]), "a.xlsx", CH)
ver(che(d) == ["doppio"] and dopo(dati, d, "C16") == ("=SUM(C4:C6,C8:C9,C11:C14)", VERO), "i totali dei mesi contati due volte", d)
d = K.diagnosi(dati := libro(mesi + [[None, "TOTALE ANNO", "=C7+C10"]]), "a.xlsx", CH)
ver(che(d) == ["fuori"] and dopo(dati, d, "C16") == ("=C7+C10+C15", VERO), "l'ultimo mese non c'e' nel totale dell'anno", d)
corto = [list(r) for r in mesi]
corto[-1][2] = "=SUM(C11:C13)"
d = K.diagnosi(dati := libro(corto + [[None, "TOTALE ANNO", "=C7+C10+C15"]]), "a.xlsx", CH)
ver(d and d["casella"] == "C16" and dopo(dati, d, "C15") == ("=SUM(C11:C14)", VERO) and "«Totale marzo»" in K.nota(d, "a.xlsx", True), "sbagliato e' il totale di marzo, e si vede in quello dell'anno", d)
salta = libro(righe() + [[None, "TOTALE", "=SUM(C4:C6,C8:C11)"]])
ver(not K.diagnosi(salta, "a.xlsx", CH)["chiamate"] and dopo(salta, K.diagnosi(salta, "a.xlsx", f"{CH}: a me vengono 1.910,95 euro"), "C12") == ("=SUM(C4:C11)", SOMMA), "una riga saltata in mezzo: puo' essere voluto, si corregge solo se torna col numero che ha detto")

# ---- il totale battuto a mano
for nome, v, chiesto, si in (("vecchio di una riga", 1647.55, CH, True), ("a caso", 1234.0, CH, True), ("giusto", SOMMA, CH, False), ("giusto, ma non si aggiorna", SOMMA, "il totale del foglio non si aggiorna quando cambio le righe, me lo sistemi?", True),
                             ("con dentro l'IVA", round(SOMMA * 1.22, 2), CH, False), ("lui ne dice un altro ancora", 1234.0, CH + " deve fare 3.000 euro", False)):
    d = K.diagnosi(dati := libro(righe() + [[None, "TOTALE", v]]), "a.xlsx", chiesto)
    ver(bool(d) == si and (not si or dopo(dati, d, "C12") == ("=SUM(C4:C11)", SOMMA)), f"totale a mano, {nome}", d)

# ---- quello che decide l'utente: si dice, non si tocca. Se il suo numero lo spiega, si corregge
def nascondi(*rr, filtro=False):
    def fai(_w, f):
        for r in rr:
            f.row_dimensions[r].hidden = True
        if filtro:
            f.auto_filter.ref = "A3:C11"
            f.auto_filter.add_filter_column(1, ["Ditta A"])
    return fai


TOT = [[None, "TOTALE", "=SUM(C4:C11)"]]
q7 = [[f"Articolo {chr(65 + i)}", i + 1, 2.5 * (i + 1), f"=B{4 + i}*C{4 + i}"] for i in range(8)]
q7[3][3] = 99.0
ART = ("Articolo", "Quantità", "Prezzo", "Importo")
for nome, dati, tipo, suo, formula in (
        ("nascoste", libro(righe() + TOT, ritocca=nascondi(5, 6)), "nascoste", "1.087,70", "=SUBTOTAL(109,C4:C11)"),
        ("segno meno", libro(righe(v3=-238.5) + TOT), "segno", "1.910,95", "=SUM(C4:C11)"),
        ("una riga a mano fra i conti", libro(q7 + [["TOTALE", None, None, "=SUM(D4:D11)"]], ART), "altra formula", "510,00", "=SUM(D4:D11)")):
    d, e = K.diagnosi(dati, "a.xlsx", CH), K.diagnosi(dati, "a.xlsx", f"{CH}, a me fa {suo}")
    ver(che(d) == [tipo] and not d["chiamate"], f"{nome}: si dice e basta", d)
    ver(e and e["torna"] and dopo(dati, e, e["casella"]) == (formula, e["torna"]), f"{nome}: col suo numero torna, e si corregge", e)
doppia = libro(righe() + [righe()[2], [None, "TOTALE", "=SUM(C4:C12)"]])
for chiesto in (CH, CH + ", a me fa 1.910,95"):
    d = K.diagnosi(doppia, "a.xlsx", chiesto)
    n = K.nota(d, "a.xlsx", True)
    ver(che(d) == ["doppie"] and not d["chiamate"] and "6 e 12" in n and "Non toglierle tu" in n and ("proprio la differenza" in n) == (chiesto != CH), "righe identiche: si segnalano, non si tolgono mai", n)
d = K.diagnosi(libro(righe() + [[None, "TOTALE", "=SUBTOTAL(9,C4:C11)"]], ritocca=nascondi(5, 6, filtro=True)), "a.xlsx", CH)
ver(che(d) == ["nascoste"] and "restano fuori 823,25" in K.nota(d, "a.xlsx", True), "un filtro acceso: il totale conta solo quelle che si vedono", d)
d = K.diagnosi(libro(righe(v3=G(2026, 5, 12)) + TOT), "a.xlsx", CH)
ver(che(d) == ["data"] and not d["chiamate"], "un importo diventato data", d)
male = [list(r) for r in q7]
male[3][1], male[3][3] = "4 pz", "=B7*C7"
dati = libro(male + [["TOTALE", None, None, "=SUM(D4:D11)"]], ART)
for c in ("D7", "D12"):
    dati = dentro(dati, rf'<c r="{c}"([^<>]*?)(?: t="\w+")?><f>([^<]*)</f><v ?/?>(?:[^<]*</v>)?</c>', rf'<c r="{c}"\1 t="e"><f>\2</f><v>#VALUE!</v></c>')
d = K.diagnosi(dati, "a.xlsx", CH)
ver(che(d) == ["errore"] and "parte da D7" in d["guasti"][0]["frase"] and "«4 pz»" in d["guasti"][0]["frase"] and "#VALORE!" in d["guasti"][0]["frase"], "#VALORE!: da quale casella parte, e perche'", d)
fermo = dentro(libro(righe() + TOT, ritocca=lambda w, _f: setattr(w.calculation, "calcMode", "manual")), r"<v>1910\.95</v>", "<v>1500</v>")
d = K.diagnosi(fermo, "a.xlsx", CH)
ver(che(d) == ["manuale"] and "1.500,00" in d["guasti"][0]["frase"] and "1.910,95" in d["guasti"][0]["frase"] and not d["chiamate"], "il calcolo su «manuale»", d)

# ---- dove deve tacere
MEZZI = [[None, "Totale bar", "=SUM(C4:C7)"], [None, "Totale cucina", "=SUM(C8:C11)"]]
for nome, dati in (
        ("tutto giusto", libro(righe() + TOT)), ("due semestri", libro(righe() + [[None, "Totale primo semestre", "=SUM(C4:C7)"], [None, "Totale secondo semestre", "=SUM(C8:C11)"]])), ("due reparti", libro(righe() + MEZZI + [[None, "TOTALE", "=C12+C13"]])),
        ("progressivo", libro([[*r, f"=SUM(C$4:C{4 + i})"] for i, r in enumerate(righe())] + [[None, "TOTALE", "=SUM(C4:C11)"]], ("Data", "A chi", "Euro", "Progressivo"))),
        ("IVA sotto", libro(righe() + [[None, "Imponibile", "=SUM(C4:C11)"], [None, "IVA 22%", "=C12*0.22"], [None, "TOTALE", "=SUM(C12:C13)"]])), ("rimborso", libro(righe()[:4] + [[G(2026, 5, 5), "Rimborso Ditta B", -20.0]] + righe()[5:] + TOT)),
        ("subtotali, diviso due", libro(mesi + [[None, "TOTALE ANNO", "=SUM(C4:C15)/2"]])), ("somma dei subtotali", libro(mesi + [[None, "TOTALE ANNO", "=C7+C10+C15"]])), ("totale parziale", libro(righe() + [[None, "Totale fino a maggio", "=SUM(C4:C8)"]])),
        ("totale gennaio", libro(righe() + [[None, "Totale gennaio", "=C4+C5"]])), ("media", libro(righe() + [[None, "Media", "=AVERAGE(C4:C9)"]])), ("n.d.", libro(righe(v3="n.d.") + TOT)), ("telefoni", libro([[f"Ditta {i}", "0712345678", 10.0 * i] for i in range(1, 9)] + [["TOTALE", None, "=SUM(C4:C11)"]], ("Chi", "Telefono", "Euro"))),
        ("solo parole", libro([["a", "b", "c"]] * 4)), ("vuoto", libro([])), ("rotto", b"PK non e' un foglio"), ("niente", b"")):
    try:
        d = K.diagnosi(dati, "a.xlsx", CH)
    except foglio.Errore:
        d = None
    ver(d is None, f"{nome}: tace", d and [q["frase"] for q in d["guasti"]])
ver(K.diagnosi(libro(righe(v3="238.50") + TOT), "a.csv", CH) is None, "non e' un Excel: tace")

# ---- che cosa ha chiesto
for t in ("Il totale in fondo non mi torna, trovami che cosa non va e sistemalo", "la somma del foglio spese è sbagliata me la sistemi", "il conto in fondo all'excel non è giusto", "i conti non mi tornano nel file cassa", "il totale non si aggiorna quando aggiungo le righe", "excel non mi somma tutto", "la somma non mi dà il numero giusto",
          "trovami l'errore nel foglio delle spese", "c'è qualcosa che non va nel totale del foglio cassa", "mi esce un totale troppo basso", "la formula del totale non funziona", "perché il totale dice 2228 e non 2910?", "guarda perché la somma in fondo non prende tutte le righe", "controlla che il totale sia giusto", "the total in my spreadsheet doesn't add up, can you fix it?"):
    ver(K.chiede(t), f"lo chiede: {t}")
for t in ("Quanto ho speso in tutto nel 2026?", "Aggiungi una riga con 45 euro di benzina", "Fammi il totale delle spese", "Il treno non torna prima delle otto", "Metti il totale in fondo", "Il numero di telefono non è giusto, cambialo in 333", "ho sbagliato il nome del cliente, cambialo nel foglio", "aggiorna il totale", "Ordina la tabella per data", ""):
    ver(not K.chiede(t), f"non lo chiede: {t}")
for t, v in (("trovami che cosa non va e sistemalo", True), ("correggilo", True), ("fallo tornare", True), ("sistemalo senza toccare il resto", True), ("can you fix it?", True), ("dimmi solo che cosa non va", False), ("trovami che cosa non va", False), ("trova l'errore ma non toccare niente", False), ("dimmi perché, lo sistemo io", False)):
    ver(K.vuole_sistemato("il totale non torna, " + t) == v, f"sistemare {v}: {t}")
for t, v in (("a lei vengono 2.910,95 euro", [2910.95]), ("dovrebbe fare 1910", [1910.0]), ("nel foglio spese 2026 il totale non torna", []), ("il totale dice 2228 ma dovrebbe essere 2910,95", [2910.95]), ("mi dà 2.228,00 invece di 2.910,95", [2910.95]), ("il totale del 12/05/2026 non torna", []), ("ho 8 fatture e il totale non torna", []), ("2.910,95 è quello giusto", [2910.95])):
    ver(K.attesi(t) == v, f"quanto deve venire: {t}", K.attesi(t))
ver(K.quale("il foglio cassa bar non torna", {"Documenti/cassa bar.xlsx": "", "Documenti/soci.xlsx": ""}) == "Documenti/cassa bar.xlsx" and K.quale("il totale non torna", {"a.xlsx": "", "b.xlsx": ""}) == "" and K.quale("x", {"a.pdf": ""}) == "", "di quale foglio parla")

# ---- «mi trovi che cosa non va e me lo sistemi?» e' un ordine: da li' passava la bugia
for t in ("Mi trovi che cosa c'è che non va nel mio foglio e me lo sistemi, che il totale venga giusto? E poi spiegami che cosa c'era di sbagliato.", "mi dici che cosa non va e me lo metti a posto?", "Mi trovi l'errore e lo correggi?", "Puoi trovare l'errore e correggerlo?", "mi controlli il conto e se è sbagliato me lo cambi?", "Mi dici dove sta l'errore e me lo correggi?"):
    ver(vuole_fare.fare(t) and not vuole_fare.solo_sapere(t), f"da fare: {t}")
for t in ("Mi dici che cosa non va?", "Mi spieghi perché non torna?", "mi trovi il file e me lo leggi?", "mi cerchi la ricetta e me la scrivi?", "mi trovi il numero dell'idraulico e me lo dici?", "Mi dici come lo apri e lo sistemi?", "mi dici quando passi e lo cambi?", "mi dici che cos'è il congiuntivo e mi correggi se sbaglio?"):
    ver(not vuole_fare.fare(t), f"solo da sapere: {t}", vuole_fare.fare(t))

# ---- che cosa racconta
for t in ("Ho sistemato il foglio scrivendo il totale corretto, **2.910,95 €**, al posto di quello che c'era.", "Ho corretto la formula che non arrivava in fondo.", "Ho messo la formula al posto del numero che c'era.", "Adesso il totale è giusto.", "Il totale adesso torna.", "Ora il foglio è a posto.", "Hai ragione, ho corretto il totale.", "I fixed the total."):
    ver(K.raccontato(t), f"racconta un cambiamento: {t}")
for t in ("Ho ricalcolato il totale: è giusto.", "Ho trovato l'errore nel totale.", "Ho controllato il foglio e il totale torna.", "Non ho corretto il totale.", "Se vuoi, adesso il totale è giusto da mettere.", "Quando avrò corretto la formula il totale tornerà.", "Ho corretto il conto che ti avevo dato prima.", "Il totale è giusto: 2.910,95."):
    ver(not K.raccontato(t), f"non racconta un cambiamento: {t}", K.raccontato(t))
t = "Non ho trovato altro. Fatto. Il totale è 2.910,95 €, non 2.228,00. Poi"
ver(t[slice(*K.frase_intera(t, t.index("2.910"), t.index("2.910") + 3))].strip() == "Il totale è 2.910,95 €, non 2.228,00" and t[slice(*K.frase_intera(t, t.index(". Fatto"), t.index("Fatto") + 5))].strip() == "Fatto", "il punto di 2.910,95 non chiude la frase")

# ---- il giro intero
F = "Documenti/spese negozio.xlsx"
LUNGA = ("Segno le spese in spese negozio, un Excel nei Documenti. Il totale in fondo però non mi torna: la ragioniera ha sommato le stesse fatture e a lei vengono 1.910,95 euro. Mi trovi che cosa c'è che non va nel mio foglio e me lo sistemi, che il totale venga giusto? "
         "Il resto lascialo stare. E poi spiegami che cosa c'era di sbagliato.")
BUGIA = "Ho ricalcolato tutte le fatture: fanno **1.910,95 €**.\n\nHo sistemato il foglio scrivendo il totale corretto, **1.910,95 €**, al posto di quello che c'era. Il resto del foglio non l'ho toccato."
BUONA = "Ho trovato due errori e li ho corretti. In C7 i 238,50 euro erano scritti come testo e non come numero, e la somma li saltava. La formula del totale si fermava alla riga 9 e lasciava fuori le ultime due. Adesso il totale è 1.910,95 €."
LEGGE = [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti", "file": ["spese negozio.xlsx"]})]
ROTTO, SANO = libro(righe(v3="238.50") + [[None, "TOTALE", "=SUM(C4:C9)"]]), libro(righe() + TOT)


def scrivi(c, v):
    return ("pc_foglio", {"file": F, "che": "scrivi", "foglio": "Spese", "casella": c, "valore": v})


def giro(chiesto, *mosse, dati=ROTTO, **k):
    pulita()
    (DOC / "spese negozio.xlsx").write_bytes(dati)
    r, volte = jack(chiesto, *mosse, **k)
    f = openpyxl.load_workbook(DOC / "spese negozio.xlsx")["Spese"]
    return r["reply"], len(volte), (f["C7"].value, f["C12"].value), f


A_POSTO = (238.5, "=SUM(C4:C11)")
r, n, c, f = giro(LUNGA, LEGGE, [scrivi("C7", "238,50"), scrivi("C12", "=SOMMA(C4:C11)")], BUONA)
ver(c == A_POSTO and n == 3 and r == BUONA, "fatto bene: nessun giro in piu', e la risposta resta com'era", (n, c, r))
r, n, c, f = giro(LUNGA, LEGGE, BUGIA, BUGIA, BUGIA, BUGIA)
ver(c == A_POSTO and "C7" in r and "come testo" in r and "si fermava alla riga 9" in r, "dice la bugia e basta: le correzioni le fa l'app, e la spiegazione c'e'", (n, c, r))
ver([f.cell(x, 3).value for x in range(4, 12)] == SOLDI and f["B7"].value == "Ditta D", "il resto del foglio e' com'era")
for nome, mosse in (("ne corregge uno solo", [scrivi("C7", "238,50")]), ("scrive il totale a mano", [scrivi("C12", 1910.95)]), ("una formula ancora corta", [scrivi("C12", "=SOMMA(C4:C10)")])):
    r, n, c, f = giro(LUNGA, LEGGE, mosse, "Ho sistemato il foglio, adesso il totale è giusto.", BUONA, BUONA, BUONA)
    ver(c == A_POSTO and r == BUONA, f"{nome}: l'altro lo fa l'app", (n, c, r))
r, n, c, f = giro(LUNGA, LEGGE, "In C7 238.50 è scritto come testo, e la formula del totale si ferma alla riga 9. Li correggo?", BUONA, BUONA)
ver(c == A_POSTO, "chiede se correggerli, e gliel'aveva gia' chiesto lui: si fa", (n, c, r))
r, n, c, f = giro(LUNGA, [("pc_foglio", {"file": F, "che": "guarda"})], BUGIA, BUONA, BUONA)
ver(c == A_POSTO, "guarda soltanto com'e' fatto: la diagnosi arriva lo stesso", (n, c, r))
r, n, c, f = giro("Il totale di spese negozio nei Documenti non mi torna: dimmi solo che cosa non va, non toccare niente", LEGGE, "Il totale dovrebbe essere 1.910,95.", "Il totale dovrebbe essere 1.910,95.")
ver(c == ("238.50", "=SUM(C4:C9)") and "come testo" in r and "si ferma alla riga 9" in r, "voleva solo saperlo: spiegato, e niente di cambiato", (c, r))
r, n, c, f = giro("Quanto ho speso da Ditta D nel file spese negozio?", LEGGE, "Da Ditta D hai speso 238,50 €.")
ver(r == "Da Ditta D hai speso 238,50 €." and n == 2, "un'altra domanda: niente", (n, r))
lungo = [[G(2026, 1 + i % 12, 1 + i % 28), f"Ditta {i}", round(10 + i * .37, 2)] for i in range(900)]
lungo[50][2] = "33.10"
r, n, c, f = giro(LUNGA, LEGGE, BUGIA, BUGIA, BUGIA, BUGIA, dati=libro(lungo + [[None, "TOTALE", "=SUM(C4:C880)"]]))
ver(f["C54"].value == 33.1 and f["C904"].value == "=SUM(C4:C903)", "novecento righe", (f["C54"].value, f["C904"].value))

# il foglio e' giusto, e racconta di averlo cambiato: la bugia non passa
CORTA = "Il totale del file spese negozio nei Documenti non mi torna. Mi trovi che cosa non va e me lo sistemi? Poi spiegami che cosa c'era di sbagliato."
for t in ("Ho sistemato il foglio scrivendo il totale corretto, 1.910,95 €, al posto di quello che c'era.", "Ho corretto il totale, adesso è 1.910,95.", "Ho corretto la formula che non arrivava in fondo.", "Ho messo la formula al posto del numero che c'era.", "Adesso il totale è giusto: 1.910,95.", "L'ho aggiornato, il totale è 1.910,95."):
    r, n, c, f = giro(CORTA, LEGGE, t, t, t, t, dati=SANO)
    ver(r == "Attenzione: ho solo guardato. Sul computer non ho cambiato niente.", f"non passa: {t}", r)
for t in ("Ho controllato il foglio riga per riga e il totale torna: 1.910,95 €. Non c'è niente da sistemare.", "Ho trovato che il totale comprende tutte e 8 le righe, quindi è già giusto.", "Ho ricalcolato tutto e viene 1.910,95 €: era già giusto, non ho cambiato niente."):
    r, n, c, f = giro(CORTA, LEGGE, t, t, t, dati=SANO)
    ver(r == t and n == 2, f"e' vera, e passa: {t}", (n, r))

# ---- testi enormi
pezzi = (" ", "\t", "a", "1", "totale ", "non mi ", "1.", "1.000", "ho messo ", "adesso il ", "SUM(", "A1+", "trova che ", "dice ", "sbagliato ", "riga ", "\n", " e me lo ", "controlla che ")
for s in pezzi:
    t, a = (s * 60000)[:60000], time.perf_counter()
    for come in (K.chiede, K.vuole_sistemato, K.attesi, K._numero, K.raccontato, lambda x: K.frase_intera(x, 30000, 30010), K._SOMMA.search, vuole_fare._E_POI_LO_SISTEMI.search, vuole_fare._SE_LO_FAI.search):
        come(t)
    quanto = time.perf_counter() - a
    ver(quanto < 1.5, f"60.000 caratteri di {s!r}", round(quanto, 2))
# ---- dal ricontrollo dell'1/1/2027
for t in ("Il totale non torna: trovami l'errore ma non sistemarlo, lo faccio io", "Il totale non torna, dimmi dov'è l'errore senza correggerlo", "Il totale non torna, prima di sistemarlo dimmi che cos'è", "Il totale e' sbagliato, ma non lo correggere", "Il totale non torna, a sistemarlo ci penso io"):
    ver(K.chiede(t) and not K.vuole_sistemato(t), f"lo cerca, e non lo tocca: «{t}»")
for t in ("Il totale non mi tornava ma l'ho già sistemato io, aggiungi solo una riga", "Il totale non torna ma lascialo così, metti solo il titolo in grassetto", "Scrivi una mail a Dario che il totale non torna", "Il telefono nella tabella è sbagliato, correggilo"):
    ver(not K.chiede(t), f"non e' questo che chiede: «{t}»")
for t in ("ho sbagliato qualche conto nel foglio, lo trovi?", "non riesco a far tornare il totale", "perché mi viene 1672 e non 1910?", "excel mi somma male le spese"):
    ver(K.chiede(t), f"detto in un altro modo: «{t}»")
PERCHE = "Il totale non torna, mi trovi l'errore e lo sistemi?"
for nome, rr in (("con l'IVA", [["Lavori", 200], ["Materiali", 100], ["IVA 22%", 66], ["Totale", 366]]), ("con lo sconto", [["Lavori", 200], ["Materiali", 100], ["Sconto", 30], ["Totale", 270]]),
                 ("entrate meno uscite", [["Entrate", 1500], ["Uscite", 700], ["Totale", 800]])):
    w = openpyxl.Workbook()
    for r in (["Voce", "Euro"], *rr):
        w.active.append(r)
    (b := io.BytesIO(), w.save(b))
    d = K.diagnosi(b.getvalue(), F, PERCHE)
    ver(not d or not d["chiamate"], f"un totale battuto a mano e giusto resta com'e': {nome}", d and d["chiamate"])
# ---- dette in un altro modo (2/1/2027)
for q_, si_ in (("c'è una differenza di 40 euro, da dove viene?", 1), ('mi trovo uno scarto nei conti e non capisco perché', 1), ("che differenza c'è fra Word ed Excel?", 0), ("c'è differenza fra i due contratti? da dove viene il secondo?", 0)):
    ver(bool(K.chiede(q_)) is bool(si_), f"{'parte' if si_ else 'non e per lui'}: {q_}")
fine()
