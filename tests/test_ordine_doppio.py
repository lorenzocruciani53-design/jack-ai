"""«In ordine di cantante, e per ogni cantante dal più vecchio»; e le righe che nel foglio ci sono gia' (2/1/2027)."""
import datetime as dt
import time

from casa_finta import DOC, F, fine, jack, pulita, ver  # noqa: F401

from app import ordine_chiesto as O
from app import ordine_doppio as D
from app import righe_gia_li as G

TESTA = ["Cognome", "Nome", "Reparto", "Città", "Data fattura", "Importo", "Titolo", "Autore"]
CORPO = [["Salici", "Ada", "A", "Bari", dt.date(2026, 1, 3), 10.0, "z", "q"], ["Verdolini", "Ugo", "B", "Roma", dt.date(2026, 2, 3), 30.0, "y", "p"], ["Verdolini", "Ada", "B", "Roma", dt.date(2026, 1, 9), 20.0, "x", "p"]]
for chiede, prima, dopo in (
        ("Ordinali per autore e poi di titolo", "Autore", ("Titolo", False)), ("Ordina per cognome e nome", "Cognome", ("Nome", False)), ("Ordina per cognome, poi per nome", "Cognome", ("Nome", False)),
        ("In ordine di reparto, e dentro ogni reparto per data", "Reparto", ("Data fattura", False)), ("Ordinali per città e, a parità di città, per cognome", "Città", ("Cognome", False)),
        ("In ordine alfabetico di cognome, e per ogni cognome dalla fattura più vecchia", "Cognome", ("Data fattura", False)), ("Mettili in ordine di cognome, e per ognuno dal più recente", "Cognome", ("Data fattura", True)),
        ("In ordine di città e per ogni città dal più caro al meno caro", "Città", ("Importo", True)), ("In ordine di cognome e dimmi chi manca", "Cognome", None), ("Ordina per cognome e manda a Ugo", "Cognome", None),
        ("In ordine di reparto e per ogni reparto dimmi quanti sono", "Reparto", None), ("In ordine di cognome", "Cognome", None)):
    o = O.voluti(chiede)[0]
    i = O._colonna(TESTA, CORPO, o)
    s = D.seconda(chiede, o, TESTA, CORPO, i)
    ver(i is not None and TESTA[i] == prima and (s and (TESTA[s[0]], s[1])) == dopo and not o["indietro"], "i due ordini", (chiede, i, s, o["indietro"]))
CHIEDE = "Ho i dischi in un Excel, dischi.xlsx nei Documenti: me li metti in ordine di cantante e per ogni cantante dal più vecchio al più nuovo?"
R = [["Cantante", "Titolo", "Anno"], ["Serafin Nives", "b", 1971], ["Brizzolari", "x", 1975], ["serafin nives", "a", 1966], ["Brizzolari", "y", 1969]]
O.in_fila(R, O.voluti(CHIEDE))
ver([r[2] for r in R[1:]] == [1969, 1975, 1966, 1971], "una tabella nuova, coi due ordini", R)
R = [["Cliente", "Giorno"], ["Salici", "03/01/2026"], ["Bassani", "05/01/2026"], ["Salici", "09/01/2026"], ["Bassani", "02/01/2026"]]
O.in_fila(R, O.voluti("Una tabella in ordine di cliente, e per ogni cliente dal più recente"))
ver([r[1] for r in R[1:]] == ["05/01/2026", "02/01/2026", "09/01/2026", "03/01/2026"], "al contrario va solo il secondo", R)
T = "[Foglio: Dischi]\nCantante | Titolo | Anno\nSerafin Nives | b | 1971\nBrizzolari | x | 1975\nserafin nives | a | 1966"
for chiede in (CHIEDE.replace("me li metti", "stampami un elenco"), CHIEDE.replace("me li metti", "scrivimeli qui in chat"), "Chi è il primo in ordine di cantante?", "Fammi un nuovo file in ordine di cantante", "Mettimi i pdf in ordine di cantante"):
    ver(not D.nota({"sul_pc": True}, chiede, {"Documenti/dischi.xlsx": T})[1], "il suo foglio non si tocca", chiede)
ver(D.nota({"sul_pc": True}, CHIEDE, {"Documenti/dischi.xlsx": T})[1] and not D.nota({"sul_pc": True}, CHIEDE, {"Documenti/dischi.xlsx": T, "Documenti/altro.xlsx": T})[1], "un foglio solo")


def dischi():
    import openpyxl
    w = openpyxl.Workbook()
    f = w.active
    f.title = "Dischi"
    for r in (["Scatolone", "Cantante", "Titolo", "Anno"], [1, "Serafin Nives", "Le finestre", 1971], [1, "Brizzolari Orlando", "Dammi", 1975], [2, "serafin nives", "Canto", 1966], [2, "Brizzolari Orlando", "Chitarra", 1969], [3, "SERAFIN NIVES", "Sale", 1968]):
        f.append(r)
    w.save(DOC / "dischi.xlsx")


def righe(nome, foglio=None):
    import openpyxl
    w = openpyxl.load_workbook(DOC / nome)
    return [list(r) for r in (w[foglio] if foglio else w.active).iter_rows(values_only=True)][1:]


GIUSTI = [1969, 1975, 1966, 1968, 1971]
pulita()
dischi()
r, _ = jack(CHIEDE, [("pc_foglio", {"file": "Documenti/dischi.xlsx", "che": "ordina", "foglio": "Dischi", "colonna": "Cantante"})], "Fatto: in ordine di cantante, e per ognuno dal più vecchio al più nuovo.")
ver([x[3] for x in righe("dischi.xlsx")] == GIUSTI, "ordinato dall'AI per uno: il secondo lo mette l'app", righe("dischi.xlsx"))
pulita()
dischi()
r, _ = jack(CHIEDE, [("pc_file_leggi", {"azione": "leggi", "file": "Documenti/dischi.xlsx"})], "Ecco i dischi in ordine di cantante. Vuoi che li metta in ordine anche nel file?")
ver([x[3] for x in righe("dischi.xlsx")] == GIUSTI, "l'AI chiede il permesso: lo fa l'app", (righe("dischi.xlsx"), r["reply"]))

# ---- le righe che ci sono gia', con le caselle vuote
TROVATI = [["Numero", "Che cosa", "Com'è", "Trovato il", "Di chi è", "Telefono"], [1, "Ombrello", "nero, lungo, col manico di legno", dt.date(2026, 12, 3), None, None], [2, "Occhialini", "blu, elastico nero", dt.date(2026, 12, 5), None, None], [3, "Occhialini", "blu, elastico bianco", dt.date(2026, 12, 12), None, None],
           [4, "Asciugamano", "a righe rosse", dt.date(2026, 12, 14), "Olga Pace", "333 5550210"], [5, "Cuffia", "rossa, con la scritta Delfini", dt.date(2026, 12, 18), None, None]]


def trovati():
    import openpyxl
    w = openpyxl.Workbook()
    for x in TROVATI:
        w.active.append(x)
    w.save(DOC / "trovati.xlsx")


CHIEDE2 = "In trovati.xlsx, nei Documenti, mi scrivi di chi è ogni cosa e il telefono? L'ombrello lungo col manico di legno è di Rita Bassi, 333 5550301; gli occhialini blu con l'elastico nero sono di Dario Fonti, 333 5550304."
SOTTO = [{"Numero": 6, "Che cosa": "Ombrello", "Com'è": "nero, lungo, manico di legno", "Trovato il": "2026-12-03", "Di chi è": "Rita Bassi", "Telefono": "333 5550301"}, {"Numero": 7, "Che cosa": "Occhialini", "Com'è": "blu, elastico nero", "Trovato il": "2026-12-05", "Di chi è": "Dario Fonti", "Telefono": "333 5550304"}]
TESTO = "[Foglio: Sheet]\n" + "\n".join(" | ".join("(vuota)" if x is None else str(x) for x in r) for r in TROVATI)
a = {"che": "aggiungi", "file": "Documenti/trovati.xlsx", "righe": SOTTO}
st = {}
n = G.fermo(st, a, CHIEDE2, TESTO)
ver(n.startswith("NON SCRITTO ANCORA") and '{"Numero": 1, "Di chi è": "Rita Bassi", "Telefono": "333 5550301"}, {"Numero": 2, "Di chi è": "Dario Fonti"' in n and not G.fermo(st, a, CHIEDE2, TESTO), "la chiamata giusta, una volta", n)
for perche, x, chiede in (("l'ha detto lui", a, "Aggiungi queste due righe in trovati.xlsx"), ("altre cose", {**a, "righe": [{"Numero": 6, "Che cosa": "Zaino", "Com'è": "verde", "Di chi è": "Ivo Tozzi"}, {"Numero": 7, "Che cosa": "Ciabatte", "Com'è": "gialle", "Di chi è": "Ada Conti"}]}, CHIEDE2),
                          ("una riga piena", {**a, "righe": [{"Numero": 6, "Che cosa": "Asciugamano", "Com'è": "a righe rosse", "Di chi è": "Ivo Tozzi"}]}, CHIEDE2), ("una sola, e «segna»", {**a, "righe": SOTTO[:1]}, "Segna l'ombrello di Rita"),
                          ("si somigliano soltanto", {**a, "righe": [{"Numero": 6, "Che cosa": "Occhialini", "Com'è": "verdi, da bambino", "Di chi è": "Ivo Tozzi"}, {"Numero": 7, "Che cosa": "Ombrello", "Com'è": "a pois, piccolo", "Di chi è": "Ada Conti"}]}, CHIEDE2)):
    ver(not G.fermo({}, x, chiede, TESTO), f"si aggiunge: {perche}", G.fermo({}, x, chiede, TESTO))
pulita()
trovati()
r, _ = jack(CHIEDE2, [("pc_foglio", a)], [("pc_foglio", {"file": "Documenti/trovati.xlsx", "che": "compila", "solo_vuote": True, "righe": [{"Numero": 1, "Di chi è": "Rita Bassi", "Telefono": "333 5550301"}, {"Numero": 2, "Di chi è": "Dario Fonti", "Telefono": "333 5550304"}]})], "Fatto: ho scritto Rita Bassi e Dario Fonti accanto alle loro cose.")
li = righe("trovati.xlsx")
ver(len(li) == 5 and li[0][4:] == ["Rita Bassi", "333 5550301"] and li[1][4] == "Dario Fonti" and li[2][4] is None, "scritto al suo posto, e niente sotto", li)
for brutto in ("in ordine di " * 4000, "a | b\n" * 9000, "per ogni " * 6000, "dal più " * 7000, "," * 50_000, " " * 50_000):
    da = time.thread_time()
    D.nota({"sul_pc": True}, brutto[:50_000], {"x.xlsx": "[Foglio: A]\nCantante | Anno\n" + brutto}), G.fermo({}, a, brutto, "[Foglio: A]\nNumero | Che cosa | Com'è | Di chi è\n" + brutto)
    ver(time.thread_time() - da < 1.5, "testi enormi", (brutto[:20], round(time.thread_time() - da, 2)))
fine()
