"""Un foglio con le righe numerate (righe_numerate.py): niente doppioni, niente righe col solo numero, e che cosa manca lo conta l'app. Nomi di fantasia."""
import casa_finta as H  # noqa: I001 - per prima: vuota le chiavi
import openpyxl
from app import righe_numerate as N

ver = H.ver
CHI = "Porto di Verdolini, 9 posti barca, numerati dall'1 al 9. Nei Documenti, cartella Porto, c'è posti.xlsx: tre li ho già messi io. Le schede degli altri sono lì accanto. Mettili nel foglio, uno per riga. Quelli che ci sono già non toccarli. Poi dimmi che cosa resta da misurare."
li = H.DOC / "Porto"
li.mkdir()


def nuovo():
    w = openpyxl.Workbook()
    f = w.active
    for r in (("N.", "Barca", "Metri", "Stato"), (1, "Alba", 7, "buono"), (2, "Zoe", 9, "buono"), (5, "Brezza", 6, "discreto")):
        f.append(r)
    w.save(li / "posti.xlsx")


def dentro():
    return [[("" if c is None else str(c)) for c in r] for r in openpyxl.load_workbook(li / "posti.xlsx").active.iter_rows(values_only=True)]


nuovo()
(li / "posto 3.txt").write_text("Posto 3\nGabbianella\nmetri 6\nstato buono\n", "utf-8")
(li / "posto 4.txt").write_text("Posto 4\nLibeccio\nmetri: non presi, c'era vento\nstato buono\n", "utf-8")
R = lambda n, *v: dict(zip(("N.", "Barca", "Metri", "Stato"), (str(n), *(v or ("", "", "")))))  # noqa: E731
F = {"file": "Documenti/Porto/posti.xlsx", "che": "aggiungi"}
LEGGI = ("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/Porto/posto 3.txt", "Documenti/Porto/posto 4.txt", "Documenti/Porto/posti.xlsx"]})
P3, P4 = R(3, "Gabbianella", "6", "buono"), R(4, "Libeccio", "", "buono")
testo, volte = H.jack(CHI, [LEGGI], [("pc_foglio", {**F, "righe": [P3, R(4), R(5), R(6)]})], [("pc_foglio", {**F, "righe": [R(1, "Alba", "8", "buono"), P3, P4, R(5), R(6)]})],
                      "Ho messo i posti nel foglio. La colonna Metri è vuota per quasi tutti.", "Ho messo i posti 3 e 4 nel foglio. Mancano ancora i numeri 6, 7, 8 e 9, e i metri del 4.")
detto = [str(m.get("content")) for v in volte for m in v if m.get("role") in ("tool", "user")]
ver(any("aggiunta la 4, da «posto 4.txt»" in d or "riga 4, da «posto 4.txt»" in d for d in detto), "una riga vuota che il suo documento ce l'ha: la riempie l'app, senza rimandarla indietro", [d[-600:] for d in detto])
ver(dentro()[1:] == [["1", "Alba", "7", "buono"], ["2", "Zoe", "9", "buono"], ["5", "Brezza", "6", "discreto"], ["3", "Gabbianella", "6", "buono"], ["4", "Libeccio", "", "buono"]], "entrano solo le due nuove: quelle che c'erano restano com'erano, e nessuna riga col solo numero", dentro())
ver(any("Non ho riaggiunto 5" in d and "Non ho aggiunto 6" in d and "non ci sono i numeri 6, 7, 8, 9" in d and "«Metri» e' vuota nella riga 4" in d for d in detto), "e gli dice che cosa manca", [d[-700:] for d in detto])
ver("6, 7, 8 e 9" in str(testo) and "quasi tutti" not in str(testo), "la risposta a caso si riscrive", testo)

# ---- la misura che nel documento c'e' (27/12/2026: «altezza 15 m», e la casella era rimasta vuota insieme a quella che davvero non c'era)
S = {"documenti_letti": {"Documenti/Viale/albero 12.txt": "Albero 12\nplatano\naltezza 15 m\ncirconferenza: non presa, c'era una macchina\nstato buono", "Documenti/Viale/albero 13.txt": "Albero 13\naltezza 1500 cm\ncirconferenza: 121 cm\ncirconferenza 130 cm"}}
r_, d_ = N._riempi(S, [{"N.": "12", "Specie": "platano", "Altezza (m)": "", "Circonferenza (cm)": "", "Stato": "buono"}, {"N.": "13", "Specie": "tiglio", "Altezza (m)": "", "Circonferenza (cm)": ""},
                       {"N.": "14", "Specie": "", "Altezza (m)": "", "Circonferenza (cm)": ""}, {"N.": "12", "Specie": "platano", "Altezza (m)": "9", "Circonferenza (cm)": ""}], "N.")
ver([(x["Altezza (m)"], x["Circonferenza (cm)"]) for x in r_] == [("15", ""), ("", ""), ("", ""), ("9", "")] and len(d_) == 1 and "albero 12.txt" in d_[0], "si riempie solo la misura scritta una volta, con la sua unita'; il resto resta com'e'", (r_, d_))

# ---- le regole
M = {"numerate": {"file": "posti.xlsx", "numeri": [6, 7, 8, 9], "vuote": {"Metri": [4]}}}
for t, bene in (("Restano il 6, 7, 8 e 9, e i metri del 4.", True), ("Restano i posti dal 6 al 9 e i metri del 4", True), ("Mancano 6 e 7", False), ("È tutto a posto", False)):
    ver((N.nella_risposta(M, t, CHI) == "") is bene and (N.verita(M, t, CHI) == "") is bene, f"si guarda se l'elenco c'e': {t}", N.verita(M, t, CHI))
ver(N.nella_risposta(M, "Fatto", "Aggiungi i posti nel foglio") == "", "se non ha chiesto che cosa manca non si dice niente")
from app import note_tradotte  # noqa: E402
ver(all(any(f.replace("{}", "")[:40] in v.replace("«posti»", "«»") for v in [N.verita(M, "Fatto", CHI)]) for f in ("Attenzione: nel foglio «{}» non ci sono ancora",)), "la nota per l'utente e' una di quelle tradotte", N.verita(M, "Fatto", CHI))
for k, righe in (("Giorno", [{"Giorno": "3", "Spesa": "4"}, {"Giorno": "4", "Spesa": "4"}]), ("Barca", [{"Barca": "Zoe", "Metri": "4"}]), ("N.", [{"N.": "3", "Barca": "a"}, {"N.": "3", "Barca": "b"}]), ("N.", [["3", "a"]])):
    ver(N._chiavi(righe) == [], f"non e' il numero della riga: {k} {righe}")
ver(N._chiavi([P3, P4]) == ["N."] and N._chiavi([dict(reversed(P3.items())), dict(reversed(P4.items()))]) == ["N."], "questo si', in qualunque ordine l'AI metta i dati")

# ---- il numero e' di un'altra persona: non e' un doppione, e non si butta via senza dirlo (31/12/2026)
def pettorali():
    w = openpyxl.Workbook()
    for r in (("Pettorale", "Nome", "Citta"), (1, "Rita Bassi", "Gaeta"), (2, "Piero Pace", "Formia"), (3, "Ada Conti", "Itri")):
        w.active.append(r)
    w.save(li / "corsa.xlsx")
    return {"file": "Documenti/Porto/corsa.xlsx", "che": "aggiungi"}


def nella_corsa():
    return [[str(c or "") for c in r[:2]] for r in openpyxl.load_workbook(li / "corsa.xlsx").active.iter_rows(min_row=2, values_only=True)]


CORSA = "Nel foglio corsa.xlsx in Documenti/Porto aggiungi Ivo Verdolini di Gaeta ed Elena Riva di Itri"
B_, X = pettorali(), lambda n, chi, dove: {"Nome": chi, "Citta": dove, "Pettorale": n}  # noqa: E731
_t, volte = H.jack(CORSA, [("pc_foglio", {**B_, "righe": [X("2", "Ivo Verdolini", "Gaeta"), X("3", "Elena Riva", "Itri")]})], [("pc_foglio", {**B_, "righe": [X("4", "Ivo Verdolini", "Gaeta"), X("5", "Elena Riva", "Itri")]})], "Aggiunti Ivo Verdolini ed Elena Riva.")
detto_ = "\n".join(str(m.get("content")) for m in volte[1] if m.get("role") == "tool")
ver("«Piero Pace»" in detto_ and "dal 4 in poi" in detto_ and nella_corsa()[3:] == [["4", "Ivo Verdolini"], ["5", "Elena Riva"]] and len(nella_corsa()) == 5, "col numero di un altro si dice di chi e', e il primo libero", (detto_[-600:], nella_corsa()))
B_ = pettorali()
_t, volte = H.jack(CORSA, [("pc_foglio", {**B_, "righe": [X("2", "Piero Pace", "Formia"), X("4", "Ivo Verdolini", "Gaeta"), X("5", "Elena Riva", "Itri")]})], "Aggiunti Ivo Verdolini ed Elena Riva.")
ver([r[1] for r in nella_corsa()] == ["Rita Bassi", "Piero Pace", "Ada Conti", "Ivo Verdolini", "Elena Riva"], "chi c'era davvero non si riaggiunge", nella_corsa())
for a_, b_, bene in (({"Nome": "Ivo Verdolini"}, {"Nome": "Piero Pace"}, True), ({"Nome": "Pace Piero"}, {"Nome": "Piero Pace"}, False), ({"Nome": "platano"}, {"Nome": "Piero Pace"}, False), ({"Nome": None, "X": 3}, {"Nome": "Piero Pace"}, False), ({"Nome": "Ivo Verdolini"}, {}, False)):
    ver(bool(N._di_un_altra_persona({"N.": "2", **a_}, "N.", b_)) is bene, f"un'altra persona? {a_} {b_}")
# ---- le domande del mercatino: «Metri» scritto per primo dall'AI, ed Elena non e' mai entrata perche' «3 c'era gia'» (31/12/2026)
def mercatino():
    w = openpyxl.Workbook()
    for r in (("Nome", "Cosa vende", "Posti", "Cellulare"), ("Rita Bassi", "miele", 3, "333 5550111"), ("Piero Pace", "libri usati", 4, "333 5550112")):
        w.active.append(r)
    w.save(li / "bancarelle.xlsx")
    return {"file": "Documenti/Porto/bancarelle.xlsx", "che": "aggiungi"}


for misura in ("Posti", "Metri"):
    B_ = mercatino()
    if misura != "Posti":
        w_ = openpyxl.load_workbook(li / "bancarelle.xlsx"); w_.active["C1"] = misura; w_.save(li / "bancarelle.xlsx")
    _t, volte = H.jack("Nei Documenti, in Porto, c'è bancarelle.xlsx: aggiungi Lucia Serra, saponi, 2, 333 5550113 ed Elena Riva, bigiotteria, 3, 333 5550115.",
                       [("pc_foglio", {**B_, "righe": [{misura: "2", "Nome": "Lucia Serra", "Cellulare": "333 5550113", "Cosa vende": "saponi"}, {"Cellulare": "333 5550115", misura: "3", "Nome": "Elena Riva", "Cosa vende": "bigiotteria"}]})], "Aggiunte Lucia Serra ed Elena Riva.")
    righe_ = [[str(c or "") for c in r] for r in openpyxl.load_workbook(li / "bancarelle.xlsx").active.iter_rows(values_only=True)]
    ver([r[0] for r in righe_] == ["Nome", "Rita Bassi", "Piero Pace", "Lucia Serra", "Elena Riva"], f"«{misura}» uguale a quello di un altro non vuol dire che la persona c'e' gia'", (righe_, [str(m.get("content"))[-500:] for m in volte[-1] if m.get("role") == "tool"]))
nuovo()
_t, volte = H.jack("Aggiungi al foglio posti.xlsx in Documenti/Porto dieci righe vuote, da 10 a 12", [("pc_foglio", {**F, "righe": [R(10), R(11), R(12)]})], "Fatto.")
ver([r[0] for r in dentro()[4:]] == ["10", "11", "12"], "se le vuole vuote entrano vuote", dentro())
nuovo()
_t, volte = H.jack("Nel foglio posti.xlsx in Documenti/Porto metti il posto 6, Levante, 8 metri, buono", [("pc_foglio", {**F, "righe": [R(6, "Levante", "8", "buono")]})], "Aggiunto.")
ver(dentro()[-1] == ["6", "Levante", "8", "buono"], "una riga nuova normale entra", dentro())
# ---- un numero che conta altro (31/12/2026, controllo del codice): la famiglia con 3 figli non entrava, perche' «il 3 c'e' gia'»
import openpyxl as _x  # noqa: E402

for testa, prima, chiede, nuova in ((("Famiglia", "Numero figli", "Via"), (("Rossi", 2, "Roma 1"), ("Bo", 3, "Pisa 4"), ("Re", 1, "Lucca 8")), "Aggiungi al foglio la famiglia Conti, 3 figli, via Ostia 5", {"Famiglia": "Conti", "Numero figli": "3", "Via": "Ostia 5"}),
                                    (("Cliente", "Numero civico", "Città"), (("Rossi", 12, "Roma"), ("Bo", 7, "Pisa"), ("Re", 31, "Lucca")), "Aggiungi al foglio il cliente Conti, civico 7, Ostia", {"Cliente": "Conti", "Numero civico": "7", "Città": "Ostia"}),
                                    (("Squadra", "N. partite vinte", "Città"), (("Aquile", 5, "Roma"), ("Lupi", 7, "Pisa")), "Aggiungi la squadra Orsi, 7 vinte, Ostia", {"Squadra": "Orsi", "N. partite vinte": "7", "Città": "Ostia"})):
    w = _x.Workbook()
    for riga in (testa, *prima):
        w.active.append(riga)
    w.save(li / "conta.xlsx")
    H.jack(chiede, [("pc_foglio", {"file": "Documenti/Porto/conta.xlsx", "che": "aggiungi", "righe": [nuova]})], "Fatto.")
    ultima = [str(c) for c in list(_x.load_workbook(li / "conta.xlsx").active.iter_rows(values_only=True))[-1]]
    ver(ultima == list(nuova.values()), f"«{testa[1]}» non e' il numero della riga", ultima)
H.fine()
