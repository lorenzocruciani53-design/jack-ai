"""Il foglio su cui bisogna contare lo apre l'app, e un nome con le parole girate si trova lo stesso (1/1/2027)."""
import datetime

from casa_finta import DOC, RIGA, SC, R, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import openpyxl

TESTO = "Rita sta con mia zia il martedì e il venerdì. In ore Rita gennaio, un Excel che sta nei Documenti, ho segnato quando arriva e quando va via. Mi metti accanto a ogni giorno quante ore ha fatto, e sotto il totale delle ore?"
PROG = "righe = [{'chi': r['Giorno'], 'Ore': durata(r['Entrata'], r['Uscita'])} for r in fogli['Gennaio']]\ntotali = {'Ore': sum(r['Ore'] for r in righe)}\nnote = []"


def casa(mese="gennaio"):
    global CHIEDE, SUO
    CHIEDE, SUO = TESTO.replace("gennaio", mese), {"file": [f"Documenti/ore Rita {mese}.xlsx"]}   # un nome nuovo ogni volta: quello gia' visto in un'altra chat l'app lo apre da sola, prima ancora dell'AI
    pulita()
    DOC.mkdir(parents=True, exist_ok=True)
    lib = openpyxl.Workbook()
    f = lib.active
    f.title = "Gennaio"
    f.append(["Giorno", "Entrata", "Uscita", "Note"])
    for g, e, u in ((5, (9, 0), (12, 0)), (8, (20, 30), (0, 30)), (12, (9, 0), (11, 45))):
        f.append([datetime.date(2027, 1, g), datetime.time(*e), datetime.time(*u)])
    lib.save(DOC / SUO["file"][0].split("/")[1])


def colonna():
    f = openpyxl.load_workbook(DOC / SUO["file"][0].split("/")[1]).active
    k = next((c.column for c in f[1] if str(c.value).lower() == "ore"), 0)
    return [f.cell(r, k).value for r in (2, 3, 4)] if k else []


def quante(volte, che):
    return max(sum(che in str(m.get("content")) for m in v) for v in volte)


RIGA[0] = lambda m, *_a, **_k: PROG if "programmini Python" in str(m[0].get("content")) else None
METTI = lambda: [("pc_foglio", {**SUO, "che": "colonna", "nome_colonna": "Ore", "valori": [3, 4, 2.75]})]  # noqa: E731
DICE = "Ho messo le ore accanto a ogni giorno: in tutto 9,75."

casa()
r, volte = jack(CHIEDE, [("pc_foglio", {**SUO, "che": "guarda"})], METTI(), DICE)
ver(quante(volte, "CONTI GIA' FATTI da Jack con un programma") == 1, "guarda solo com'è fatto: l'app lo legge e fa i conti")
ver(any("Ore 4" in str(m.get("content")) for v in volte for m in v) and colonna() == [3, 4, 2.75], "e finiscono nel foglio", colonna())

casa("febbraio")
_da_solo, R.documento_detto.subito = R.documento_detto.subito, lambda stato: None   # come quando l'app non ha capito da sola quale foglio leggere
r, volte = jack(CHIEDE, [("pc_foglio", {**SUO, "che": "aggiungi", "righe": [{"Giorno": "Totale ore", "Entrata": "=SOMMA(B2:B4)"}]})], METTI(), DICE)
ver(quante(volte, "NON SCRITTO ANCORA: questo foglio non l'avevi mai letto") == 1 and colonna() == [3, 4, 2.75], "scrive senza aver letto: prima si legge", (quante(volte, "NON SCRITTO ANCORA"), colonna()))
R.documento_detto.subito = _da_solo

casa("febbraio")
r, volte = jack(CHIEDE.replace("gennaio", "febbraio"), METTI(), DICE)
ver(quante(volte, "NON SCRITTO ANCORA") == 0 and quante(volte, "CONTI GIA' FATTI da Jack con un programma") == 1 and colonna() == [3, 4, 2.75], "il foglio detto per nome l'app lo legge subito, e fa gia' i conti", (quante(volte, "NON SCRITTO ANCORA"), quante(volte, "CONTI GIA' FATTI da Jack con un programma"), colonna()))

casa("marzo")
r, volte = jack(CHIEDE, [("pc_file_leggi", {"azione": "leggi", **SUO})], METTI(), DICE)
ver(quante(volte, "NON SCRITTO ANCORA") == 0 and quante(volte, "CONTI GIA' FATTI da Jack con un programma") == 1 and colonna() == [3, 4, 2.75], "l'aveva letto: una volta sola")

casa()
r, volte = jack("In ore Rita gennaio, che sta nei Documenti, aggiungi il 15 gennaio dalle 9 alle 12.", [("pc_foglio", {**SUO, "che": "guarda"})], [("pc_foglio", {**SUO, "che": "aggiungi", "righe": [{"Giorno": "15/01/2027", "Entrata": "09:00", "Uscita": "12:00"}]})], "Aggiunto il 15 gennaio, dalle 9 alle 12.")
ver(quante(volte, "CONTI GIA' FATTI da Jack con un programma") == 0 and openpyxl.load_workbook(DOC / "ore Rita gennaio.xlsx").active.max_row == 5, "senza conti va come prima")

casa()
r, volte = jack(CHIEDE, [("pc_file_leggi", {"azione": "leggi", "file": "Documenti/Rita ore gennaio.xlsx"})], METTI(), DICE)
ver(any("CONTI GIA' FATTI da Jack con un programma" in str(m.get("content")) for m in volte[1]), "«Rita ore gennaio» è «ore Rita gennaio»", str(volte[1][-1])[:500])
casa()
(DOC / "gennaio ore Rita.xlsx").write_bytes((DOC / "ore Rita gennaio.xlsx").read_bytes())
r, volte = jack(CHIEDE, [("pc_file_leggi", {"azione": "leggi", "file": "Documenti/Rita ore gennaio.xlsx"})], "Ce ne sono due: quale vuoi?")
ver("non c'e' in Documenti" in str([m for m in volte[1] if m["role"] == "tool"][-1]["content"]), "se sono due non si indovina")
# la colonna l'aveva fatta Jack poco prima, coi conti sbagliati: si rifa' (1/1/2027: «c'e' gia'», e restavano quelli di prima)
casa("aprile")
r, volte = jack(CHIEDE, [("pc_file_leggi", {"azione": "leggi", **SUO})], [("pc_foglio", {**SUO, "che": "colonna", "nome_colonna": "Ore", "valori": "=ORA(C2)-ORA(B2)"})], METTI(), DICE)
lib = openpyxl.load_workbook(DOC / SUO["file"][0].split("/")[1])
ver(colonna() == [3, 4, 2.75] and [c.value for c in lib.active[1]] == ["Giorno", "Entrata", "Uscita", "Note", "Ore"], "la colonna sbagliata si rifa' al suo posto", (colonna(), [c.value for c in lib.active[1]]))
ver(not any(isinstance(c.value, str) and "HOUR" in c.value for riga in lib.active for c in riga), "e delle formule di prima non resta niente", [c.value for c in lib.active["E"]])
r, volte = jack("In ore Rita aprile, nei Documenti, aggiungi la colonna Ore con 1, 2 e 3.", [("pc_foglio", {**SUO, "che": "colonna", "nome_colonna": "Ore", "valori": [1, 2, 3]})], "La colonna Ore c'è già: vuoi che la cambi?")
ver(colonna() == [3, 4, 2.75], "una che c'era già prima non si tocca", colonna())

# due cartelle da confrontare: il primo passo lo fa l'app (1/1/2027: l'AI ne elencava una e si inventava i nomi)
for dove, file in ((SC / "Pennetta", {"Ricette/torta.txt": "nuova", "Ricette/pane.txt": "uguale", "listino.csv": "a;1"}), (DOC / "Forno", {"Ricette/pane.txt": "uguale", "listino.csv": "a;2"})):
    for nome, dentro in file.items():
        (dove / nome).parent.mkdir(parents=True, exist_ok=True)
        (dove / nome).write_text(dentro, encoding="utf-8")
DUE = "Ho copiato sul desktop la cartella Pennetta. Guarda che cosa c'è lì dentro che nella cartella Forno dei Documenti non ho, e copiamelo al suo posto, nella stessa sottocartella. Quelli diversi non sovrascriverli, dimmi solo quali sono."
r, volte = jack(DUE, "Ho copiato torta.txt al suo posto. Diverso: listino.csv, e l'ho lasciato com'era.", "Ho copiato torta.txt in Forno, dentro Ricette. Diverso: listino.csv, e l'ho lasciato com'era.")
primo = [str(m.get("content")) for m in volte[0] if m["role"] == "tool"]
ver(len(primo) >= 1 and "torta.txt" in primo[0] and "listino.csv" in primo[0], "le due cartelle le confronta l'app prima dell'AI", primo[:1])
ver((DOC / "Forno/Ricette/torta.txt").exists() and (DOC / "Forno/listino.csv").read_text() == "a;2", "e quello che mancava arriva al suo posto")
r, volte = jack("Nella cartella Forno dei Documenti quanti file ci sono?", "Ce ne sono tre.")
ver(not any("confronta" in str(m.get("tool_calls")) for m in volte[0]), "una cartella sola non è un confronto")
fine()
