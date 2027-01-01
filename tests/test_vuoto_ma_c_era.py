"""«Uniscimi i due elenchi del coro» (1/1/2027, AI vera): quattordici persone, e a due il telefono vuoto, che nell'altro elenco c'era. Le caselle vuote le riempie il programma."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import openpyxl  # noqa: E402
from casa_finta import DOC, DOWN, fine, jack, ver  # noqa: E402

from app import vuoto_ma_c_era as V  # noqa: E402

CSV = "Nome;Telefono;E-mail\nSara Villa;+39 333 555 0464;sara.villa@posta.test\nBruno Tozzi;;bruno.tozzi@posta.test\nMarta Conti;;marta.conti@posta.test\nDina Moro;+39 333 555 0458;\nUgo Ferri;+39 333 555 0455;ugo.ferri@posta.test"
IRMA = [["Cognome", "Nome", "Voce", "Cellulare", "Posta"], ["Pace", "Nora", "soprano", "333 5550460", "nora.pace@posta.test"], ["Tozzi", "Bruno", "soprano", "333 5550463", "bruno.tozzi@posta.test"], ["Conti", "Marta", "basso", "333 5550453", None],
        ["Moro", "Dina", "soprano", "333 5550458", "dina.moro@posta.test"], ["Ferri", "Ugo", "contralto", "333 5550499", "ugo.ferri@posta.test"]]
DOWN.mkdir(exist_ok=True)
(DOWN / "contatti coro.csv").write_text(CSV, encoding="utf-8-sig")
w = openpyxl.Workbook()
w.active.title = "Coro"
for r in IRMA:
    w.active.append(r)
w.save(DOC / "coro Irma.xlsx")
CHIEDE = ("Del coro ho due elenchi coi contatti, contatti coro.csv nei Download e coro Irma.xlsx nei Documenti. Me li unisci in un Excel solo, ognuno una volta, col telefono e la mail presi da dove ci sono? In ordine di cognome.")
LEGGI = [("pc_file_leggi", {"azione": "leggi", "file": ["Download/contatti coro.csv"]}), ("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/coro Irma.xlsx"]})]
TESTA = ["Cognome", "Nome", "Telefono", "Mail"]
RIGHE = [["Conti", "Marta", "", "marta.conti@posta.test"], ["Ferri", "Ugo", "", "ugo.ferri@posta.test"], ["Moro", "Dina", "+39 333 555 0458", ""], ["Pace", "Nora", "333 5550460", "nora.pace@posta.test"], ["Tozzi", "Bruno", None, "bruno.tozzi@posta.test"],
         ["Villa", "Sara", "+39 333 555 0464", "sara.villa@posta.test"]]
DETTO = "Fatto: «Contatti coro.xlsx» è nei Documenti, con sei persone una volta sola. Di Ugo Ferri ho lasciato vuoto il telefono: nei due elenchi ce n'è uno diverso."


def prova(righe, *poi, come=lambda righe: {"righe": [TESTA, *righe]}):
    for f in DOC.glob("Contatti coro*.xlsx"):
        f.unlink()
    r, volte = jack(CHIEDE, LEGGI, [("crea_file", {"formato": "excel", "titolo": "Contatti coro", **come([list(x) for x in righe])})], *poi, *[DETTO] * 4)
    f = next(iter(DOC.glob("Contatti coro*.xlsx")), None)
    return r, [str(m.get("content")) for m in volte[-1] if m.get("role") == "tool"], [[c for c in x] for x in openpyxl.load_workbook(f).active.iter_rows(values_only=True)] if f else []


r, strumenti, dentro = prova(RIGHE)
per_nome = {(x[0], x[1]): x[2:4] for x in dentro if len(x) >= 4}
ver(str(per_nome.get(("Conti", "Marta"), ("", ""))[0]).endswith("5550453") and str(per_nome.get(("Tozzi", "Bruno"), ("", ""))[0]).endswith("5550463"), "i telefoni che c'erano nell'altro elenco", dentro)
ver(per_nome.get(("Moro", "Dina"), ("", ""))[1] == "dina.moro@posta.test", "e la mail", dentro)
ver(not per_nome.get(("Ferri", "Ugo"), ("x", ""))[0] and any("due valori diversi" in s and "Ugo Ferri" in s for s in strumenti), "due numeri diversi: non sceglie lui, e lo dice", strumenti[-1:])
ver(any("Ho riempito io le caselle vuote" in s and "il telefono di Marta Conti" in s for s in strumenti), "Jack lo sa", strumenti[-1:])

come = lambda righe: {"fogli": [{"nome": "Coro", "righe": [dict(zip(TESTA, x)) for x in righe]}]}  # noqa: E731
r, strumenti, dentro = prova(RIGHE, come=come)
ver(any("Marta" in x and str(x[2]).endswith("5550453") for x in dentro if len(x) > 2), "anche con le righe scritte nell'altro modo", dentro)

r, strumenti, dentro = prova(RIGHE[:-1], [("crea_file", {"formato": "excel", "titolo": "Contatti coro", "righe": [TESTA, *RIGHE]})])
ver(any("non ci sono: Sara Villa" in s for s in strumenti) and any("Villa" in x for x in dentro), "uno rimasto fuori: si rifa' con tutti", (strumenti, dentro))

stato = {"documenti_letti": {"a": CSV, "b": "[Foglio: Coro]\n" + "\n".join(" | ".join(str(c or "(vuota)") for c in r) for r in IRMA)}, "richiesta_intera": "fammi un foglio con chi viene alla gita, col telefono e una colonna da spuntare"}
a = {"formato": "excel", "righe": [["Cosa", "Quanto"], ["Pane", ""], ["Vino", "3"]]}
ver(V.pulito(stato, a) == (a, "", "") and a["righe"][1] == ["Pane", ""], "una tabella d'altro non si tocca")
a = {"formato": "excel", "righe": [["Nome", "Telefono", "Presente"], ["Marta Conti", "", ""], ["Zeno Verdi", "", ""]]}
nota = V.pulito(stato, a)
ver(a["righe"][1] == ["Marta Conti", "333 5550453", ""] and a["righe"][2][1] == "" and not nota[2], "la colonna da spuntare resta vuota, e chi non c'era anche", (a, nota))
ver(V.pulito({"documenti_letti": {}}, a)[1] == "", "senza documenti letti niente")
DUE = {"documenti_letti": {"a": "Nome | Telefono\nUgo Conti | 333 5550401\nUgo Conti | 333 5550402\nAda Rossi | 333 5550403"}, "richiesta_intera": "un foglio coi telefoni"}
a = {"formato": "excel", "righe": [["Nome", "Telefono"], ["Ugo Conti", ""], ["Ada Rossi", ""]]}
V.pulito(DUE, a)
ver(a["righe"][1][1] == "" and a["righe"][2][1] == "333 5550403", "due con lo stesso nome: non si sa di chi e'", a)
# «che»: «leggi» su pc_foglio: vuole le righe, e non i nomi delle colonne un'altra volta
r, volte = jack("chi canta da soprano in coro Irma.xlsx nei Documenti?", [("pc_foglio", {"file": "Documenti/coro Irma.xlsx", "che": "leggi"})], *["Nora Pace, Bruno Tozzi e Dina Moro."] * 4)
ver(any("Pace | Nora | soprano" in str(m.get("content")) for m in volte[-1] if m.get("role") == "tool"), "«leggi» dà le righe", [str(m.get("content"))[:200] for m in volte[-1] if m.get("role") == "tool"])
a = {"formato": "excel", "righe": [["Nome", "Telefono"], ["Marta Conti", ""], ["Dina Moro", ""]]}
ver(V.pulito({**stato, "messages": [{"role": "user", "content": "x"}], "richiesta_intera": "", "chiesto": "fammi un foglio coi nomi del coro e la colonna del telefono vuota, la riempio io a mano"}, a)[1] == "" and a["righe"][1][1] == "", "la vuole vuota: resta vuota", a)
# le righe aggiunte a un foglio che c'e' gia'
w = openpyxl.Workbook()
w.active.title = "Soci"
for r in (["Cognome", "Nome", "Telefono", "Mail"], ["Villa", "Sara", "+39 333 555 0464", "sara.villa@posta.test"]):
    w.active.append(r)
w.save(DOC / "soci.xlsx")
AGGIUNGI = [("pc_foglio", {"file": "Documenti/soci.xlsx", "che": "aggiungi", "righe": [{"Cognome": "Conti", "Nome": "Marta", "Telefono": "", "Mail": "marta.conti@posta.test"}, {"Cognome": "Pace", "Nome": "Nora", "Telefono": "333 5550460", "Mail": "nora.pace@posta.test"}]})]
r, volte = jack("aggiungi a soci.xlsx, nei Documenti, Marta Conti e Nora Pace, coi dati che stanno nel foglio del coro di Irma", LEGGI, AGGIUNGI, *["Ho aggiunto Marta Conti e Nora Pace a soci.xlsx, coi dati del foglio di Irma."] * 4)
righe = list(openpyxl.load_workbook(DOC / "soci.xlsx").active.iter_rows(values_only=True))
ver(any(x[0] == "Conti" and str(x[2]).endswith("5550453") for x in righe) and any("il telefono di Marta Conti" in str(m.get("content")) for m in volte[-1] if m.get("role") == "tool"), "anche le righe aggiunte a un foglio", righe)


# Ricontrollo dell'1/1/2027: un numero sbagliato nel foglio e' peggio di una casella vuota
def riempie(chiesto, testi, righe, **k):
    a = {"formato": "excel", "righe": [list(r) for r in righe]}
    r = V.pulito({"documenti_letti": dict(enumerate(testi)), "richiesta_intera": chiesto, "richiesta": chiesto, "chiesto": chiesto}, a, **k)
    return [x[1:] for x in a["righe"][1:]], r


GENITORI = "Nome | Telefono mamma | Telefono papà\nLeo Berti | 333 5550401 | (vuota)\nAda Moro | (vuota) | 333 5550402"
fatte, r = riempie("un foglio pulito", [GENITORI], [["Nome", "Telefono mamma", "Telefono papà"], ["Leo Berti", "", ""], ["Ada Moro", "", ""]])
ver(fatte == [["333 5550401", ""], ["", "333 5550402"]], "il papà non prende il numero della mamma", fatte)
a, nota = V.nel_foglio({"documenti_letti": {"a": GENITORI}, "richiesta_intera": "aggiungi Leo"}, {"che": "aggiungi", "righe": [{"Nome": "Leo Berti", "Telefono mamma": "", "Telefono papà": ""}]})
ver(a["righe"][0]["Telefono papà"] == "" and a["righe"][0]["Telefono mamma"] == "333 5550401", "nemmeno aggiungendo una riga", a)
for testa, riga, vuole, che in (("Numero | Nome | Squadra", "12 | Ugo Conti | rossa", "Telefono", "il pettorale non e' un telefono"), ("Nome | Cellulare", "Ugo Conti | 333 5550403", "Telefono fisso", "il fisso non e' il cellulare"),
                                ("Nome | Data di nascita", "Ugo Conti | 03/02/1960", "Luogo di nascita", "il luogo non e' la data"), ("Nome | Mail del commercialista", "Ugo Conti | studio@posta.test", "Mail", "la mail di un altro"),
                                ("Nome | Telefono casa | Telefono lavoro", "Ugo Conti | 0773 555010 | 0773 555011", "Telefono", "due telefoni: quale?")):
    fatte, r = riempie("fammi un foglio", [f"{testa}\n{riga}\nLea Mori"], [["Nome", vuole], ["Ugo Conti", ""]])
    ver(fatte == [[""]], che, fatte)
for testa, vuole in (("Nome | Cell.", "Telefono"), ("Nome | Numero di telefono", "Tel."), ("Nominativo | E-mail", "Posta elettronica"), ("Nome | Data di nascita", "Nato il")):
    fatte, r = riempie("fammi un foglio coi dati di tutti", [f"{testa}\nUgo Conti | qui"], [["Nome", vuole], ["Ugo Conti", ""]])
    ver(fatte == [["qui"]], f"«{testa.split(' | ')[1]}» e «{vuole}» sono la stessa cosa", fatte)
UNO = "Nome | Telefono\nAda Rossi | 333 5550401\nUgo Conti | 333 5550402"
for chiesto in ("Fammi un excel uguale ma togli il telefono di Ada Rossi, che non lo vuole dare", "rifallo senza il numero di Ada Rossi", "un elenco pulito, e cancella il telefono di Ada", "il telefono di Ada non metterlo"):
    fatte, r = riempie(chiesto, [UNO], [["Nome", "Telefono"], ["Ada Rossi", ""], ["Ugo Conti", "333 5550402"]])
    ver(fatte[0] == [""], f"«{chiesto[:50]}»: resta tolto", fatte)
fatte, r = riempie("uniscimi i due elenchi e togli i doppioni", [UNO, "Nome | Mail\nAda Rossi | ada@posta.test"], [["Nome", "Telefono", "Mail"], ["Ada Rossi", "", ""], ["Ugo Conti", "333 5550402", ""]])
ver(fatte[0] == ["333 5550401", "ada@posta.test"], "«togli i doppioni» non e' togliere un dato", fatte)
DUE_UGO = ["Nome | Data di nascita | Telefono\nUgo Conti | 03/02/1960 | 333 5550401\nUgo Conti | 05/06/1988 | (vuota)", "Nome | Telefono\nUgo Conti | 333 5550409\nAda Rossi | 333 5550403"]
fatte, r = riempie("uniscili in un foglio solo", DUE_UGO, [["Nome", "Data di nascita", "Telefono"], ["Ugo Conti", "03/02/1960", "333 5550401"], ["Ugo Conti", "05/06/1988", ""], ["Ada Rossi", "", ""]])
ver(fatte[1][1] == "" and fatte[2][1] == "333 5550403", "due Ugo Conti: il numero non passa dall'uno all'altro", fatte)
fatte, r = riempie("uniscili in un foglio solo", ["Nome | Data di nascita | Telefono\nUgo Conti | 03/02/1960 | 333 5550401", "Nome | Data di nascita\nAda Rossi | 03/02/1988"], [["Nome", "Data di nascita", "Telefono"], ["Ugo Conti", "1988-06-05", ""], ["Ada Rossi", "1988-02-03", ""]])
ver(fatte[0][1] == "", "nato un altro giorno: e' un altro", fatte)
fatte, r = riempie("uniscili in un foglio solo", ["Nome | Telefono\nMarta | 333 5550401", "Nome | Corso\nMarta | nuoto"], [["Nome", "Telefono", "Corso"], ["Marta", "", "nuoto"]])
ver(fatte[0][0] == "", "solo «Marta»: chissa' quale", fatte)
for chiesto, no in (("Unisci i due elenchi, ma solo quelli che hanno pagato", False), ("Unisci i due elenchi tranne chi si è ritirato", False), ("Unisci i due elenchi in uno solo, ognuno una volta sola", True)):
    fatte, r = riempie(chiesto, [UNO, "Nome | Mail | Pagato\nLea Mori | (vuota) | sì\nAda Rossi | (vuota) | no\nIvo Sala | (vuota) | no"], [["Nome", "Telefono"], ["Ada Rossi", "333 5550401"], ["Ugo Conti", "333 5550402"], ["Lea Mori", ""]])
    ver(bool(r[2]) is no, f"chi resta fuori: «{chiesto}»", r)
import time  # noqa: E402
TANTI = ["Nome | Telefono\n" + "\n".join(f"Nome{chr(97 + i % 26)}{chr(97 + i // 26 % 26)} Cognome{chr(97 + i // 676)}{chr(97 + k)} | {3330000000 + i}" for i in range(2900)) for k in range(2)]
RIGHE_T = [["Nome", "Telefono"], *([x.split(" | ")[0], ""] for t in TANTI for x in t.splitlines()[1:])]
da = time.process_time()
fatte, r = riempie("uniscimi i due elenchi in un foglio solo", TANTI, RIGHE_T)
ver(time.process_time() - da < 1.5 and sum(bool(x[0]) for x in fatte) == 5800, "svelta anche con quasi seimila righe", (time.process_time() - da, sum(bool(x[0]) for x in fatte)))
ver(V.pulito({"documenti_letti": {"a": UNO}}, {"formato": "excel", "fogli": 5}) == ({"formato": "excel", "fogli": 5}, "", ""), "argomenti strani: non cade")
fine()
