"""Le crocette dei questionari, contate casella per casella (app/questionari.py, 1/1/2027). Senza AI e senza rete; i Word sono veri, nella casa finta."""
from __future__ import annotations

import time

import casa_finta
from casa_finta import *  # noqa: F401,F403

import docx

from app import questionari as x

CHIEDE = ("Sono nel comitato della biblioteca e mi hanno rimandato i questionari, sono dei Word nei Documenti, nella cartella questionari biblioteca. Mi conti le risposte? Per ogni domanda quanti hanno messo una cosa e quanti un'altra. "
          "Se qualcuno ha messo due crocette nella stessa domanda quella risposta non vale. E dimmi anche che cosa hanno scritto nei suggerimenti.")
DOMANDE = [("1. Vieni volentieri in biblioteca?", ["sempre", "qualche volta", "quasi mai"]), ("2. Come sono gli orari?", ["corti", "giusti", "lunghi"]), ("3. Che cosa vorresti di più?", ["libri nuovi", "giochi", "posti a sedere"])]
FOGLI = [("1A", [0], [1], [0], ""), ("1A", [1], [1], [2], "Aprire anche il sabato mattina."), ("1B", [1], [0], [1], ""), ("2A", [0], [1], [2], ""), ("2A", [2], [2], [0, 1], "Le sedie sono scomode."), ("2B", [1], [1], [0], "Più silenzio, grazie."), ("3A", [1], [], [1], "")]
GIUSTI = [[2, 4, 1], [1, 4, 1], [2, 2, 2]]


def foglio(classe, *messe, modo="fila") -> str:
    *croci, scritto = messe
    r = ["Biblioteca: dicci la tua", "Metti una crocetta sola per ogni domanda.", f"Classe: {classe}"]
    for (d, voci), si in zip(DOMANDE, croci):
        if modo == "fila":
            r += [d, "      ".join(f"[{'X' if i in si else ' '}] {v}" for i, v in enumerate(voci))]
        elif modo == "colonna":
            r += [d, *(f"{'☒' if i in si else '☐'} {v}" for i, v in enumerate(voci))]
        elif modo == "dopo":
            r += [d, "   ".join(f"{v} {'☑' if i in si else '☐'}" for i, v in enumerate(voci))]
        else:
            r += [f"{d} " + " ".join(f"({'x' if i in si else ' '}) {v}" for i, v in enumerate(voci))]
    return "\n".join([*r, "Suggerimenti:", scritto or "______________________", "(In fondo a ogni pagina: Grazie!)"])


def tutti(modo="fila") -> dict[str, str]:
    t = {f"Documenti/q/questionario {i:02d}.docx": foglio(*f, modo=modo) for i, f in enumerate(FOGLI, 1)}
    t["Documenti/q/questionario 06 - Copia.docx"] = t["Documenti/q/questionario 06.docx"]
    return {**t, "Documenti/q/questionario vuoto.docx": foglio("____", [], [], [], "", modo=modo)}


# ---- 1. contati bene, in tutti i modi di fare le caselle
for modo in ("fila", "colonna", "dopo", "dentro"):
    c = x.conta(tutti(modo), CHIEDE)
    ver(c and [d["n"] for d in c["domande"]] == GIUSTI, f"i conti, {modo}", c and [(d["domanda"], d["n"]) for d in c["domande"]])
    ver(c and len(c["buoni"]) == 7 and list(c["doppi"]) == ["Documenti/q/questionario 06 - Copia.docx"] and c["vuoti"] == ["Documenti/q/questionario vuoto.docx"], f"la copia e il foglio vuoto fuori dal conto, {modo}", c and (c["buoni"], c["doppi"], c["vuoti"]))
    ver(c and list(c["domande"][2]["tante"].values()) == [["libri nuovi", "giochi"]] and [x._corto(f) for f in c["domande"][1]["niente"]] == ["questionario 07.docx"], f"chi ne ha messe due e chi nessuna, {modo}", c and c["domande"][2])
st: dict = {}
n = x.nota(st, CHIEDE, tutti())
ver("Compilati: 7." in n and "sempre 2, qualche volta 4, quasi mai 1" in n and "libri nuovi 2, giochi 2, posti a sedere 2" in n, "la nota coi numeri", n)
ver(all(s in n for s in ("Aprire anche il sabato mattina", "Le sedie sono scomode", "Più silenzio, grazie")) and "______" not in n and "In fondo a ogni" not in n, "quello che hanno scritto a mano", n)
ver("«questionario 06 - Copia.docx» e' uguale a «questionario 06.docx»" in n, "dice della copia")
c = x.conta(tutti(), "Mi conti le risposte, se hanno messo due crocette contale tutte e due?")
ver(c["domande"][2]["n"] == [3, 3, 2], "se le vuole tutte e due, valgono", c["domande"][2])
c = x.conta({f: t.replace("Metti una crocetta sola per ogni domanda.", "Puoi mettere più di una crocetta.") for f, t in tutti().items()}, "mi conti le risposte?")
ver(c["domande"][2]["n"] == [3, 3, 2], "se il foglio ne permette più d'una, valgono", c["domande"][2])
c = x.conta(tutti(), "Contami le risposte per classe")
ver(c["per"] == "Classe" and c["gruppi"]["1A"][0] == [1, 1, 0], "divise per classe", (c["per"], c["gruppi"]))
diverso = tutti()
diverso["Documenti/q/questionario 06 (1).docx"] = foglio("2B", [0], [0], [0], "")
ver(len(x.conta(diverso, CHIEDE)["buoni"]) == 8, "stesso nome ma risposte diverse: conta")
sn = {f"s{i}.txt": f"Ti piace il corso? ☐ sì {'☒' if i < 4 else '☐'} no\nLo rifaresti? {'☒' if i % 2 else '☐'} sì {'☐' if i % 2 else '☒'} no" for i in range(1, 7)}
ver([d["n"] for d in x.conta(sn, "")["domande"]] == [[0, 3], [3, 3]], "sì e no sulla stessa riga della domanda", x.conta(sn, ""))

# ---- 2. quando tace
ver(x.nota({}, "Aprimi i questionari che li leggo", tutti()) == "", "non ha chiesto di contare")
ver(x.nota({}, CHIEDE, {"a.txt": "- [ ] comprare il pane\n- [x] pagare la luce", "b.txt": "- [x] telefonare", "c.txt": "- [ ] stirare\n- [ ] lavare"}) == "", "liste di cose da fare: non sono questionari")
ver(x.nota({}, CHIEDE, dict(list(tutti().items())[:2])) == "", "due fogli soli: tace")
ver(x.nota({}, CHIEDE, {f"{i}.txt": f"Domanda {i}?\n[x] uno  [ ] due" for i in range(6)}) == "", "fogli tutti diversi: tace")
ver(x.nota({}, CHIEDE, {"a.pdf": "niente caselle qui", "b.pdf": "nemmeno qui", "c.pdf": "ecco"}) == "", "senza caselle")

# ---- 3. la risposta con altri numeri
BENE = "Sette questionari compilati.\n**1. Vieni volentieri in biblioteca?**\n- sempre: 2\n- qualche volta: 4\n- quasi mai: 1\n\n**2. Come sono gli orari?**\n- corti: 1\n- giusti: 4\n- lunghi: 1\n\n**3. Che cosa vorresti di più?**\n- libri nuovi: 2\n- giochi: 2\n- posti a sedere: 2"
for giusta in (BENE, BENE.replace("- sempre: 2\n- qualche volta: 4\n- quasi mai: 1", "2 hanno messo sempre, 4 qualche volta e 1 quasi mai."), BENE.replace("- sempre: 2\n- qualche volta: 4\n- quasi mai: 1", "| sempre | qualche volta | quasi mai |\n|---|---|---|\n| 2 | 4 | 1 |"),
               BENE.replace("sempre: 2", "sempre: due").replace("quasi mai: 1", "quasi mai: una"), BENE.replace("sempre: 2", "sempre: 2 (29%)").replace("volta: 4", "volta: 4 su 7"), "Ho messo tutto nel foglio Excel, sul desktop.", "Quasi tutti vengono volentieri, e gli orari vanno bene alla maggior parte.",
               BENE.replace("libri nuovi: 2\n- giochi: 2", "libri nuovi: 3\n- giochi: 3")):
    ver(x.manca({"questionari": x.conta(tutti(), CHIEDE)}, giusta) == "", f"risposta giusta: {giusta[:60]!r}", x.manca({"questionari": x.conta(tutti(), CHIEDE)}, giusta))
for storta in (BENE.replace("sempre: 2", "sempre: 3"), BENE.replace("giusti: 4", "giusti: 5"), BENE.replace("- sempre: 2\n- qualche volta: 4\n- quasi mai: 1", "3 hanno messo sempre, 3 qualche volta e 1 quasi mai.")):
    st = {"questionari": x.conta(tutti(), CHIEDE)}
    ver(x.manca(st, storta) and not x.manca(st, storta), f"numero sbagliato, detto una volta sola: {storta[30:90]!r}")
ver(x.manca({"questionari": x.conta(sn, "")}, "Il corso: sì 3, no 3. Rifarlo: sì 3, no 3.") == "", "sì e no in due domande, e non si sa di quale parla: tace")
_a, _n, no = x.passa({"questionari": x.conta(tutti(), CHIEDE)}, {"formato": "word", "testo": BENE.replace("lunghi: 1", "lunghi: 3")})
ver(no.startswith("NON CREATO ANCORA") and "lunghi 1" in no, "nel documento: fermato coi numeri giusti", no)
ver(x.passa({"questionari": x.conta(tutti(), CHIEDE)}, {"formato": "word", "testo": BENE})[2] == "", "nel documento, giusti: passa")


# ---- 3b. trovati dalla rilettura (1/1/2027, sera)
def fogli(domande, risposte, nome="foglio {i}.docx", sopra="Il circolo chiede") -> dict[str, str]:
    return {"D/" + nome.format(i=i): "\n".join([sopra, *(y for (d, voci), si in zip(domande, r) for y in (d, "   ".join(f"[{'X' if k in si else ' '}] {v}" for k, v in enumerate(voci))))]) for i, r in enumerate(risposte, 1)}


SINO, LIK = ("Ti piace?", ["sì", "no"]), ("Il corso è stato", ["per niente utile", "poco utile", "utile", "molto utile"])
numeri = lambda c: c and [d["n"] for d in c["domande"]]  # noqa: E731
SEI = [[[0]], [[0]], [[0]], [[1]], [[0]], [[1]]]
c = x.conta(fogli([SINO], SEI, nome="questionario ({i}).docx"), "contali")
ver(numeri(c) == [[4, 2]] and not c["doppi"], "«questionario (1)», «(2)»… con le stesse risposte sono persone diverse", c and (numeri(c), c["doppi"]))
t = fogli([SINO, LIK], [[[0], [1]], [[0], [0]], [[1], [1]], [[0], [1]]], nome="rossi{i}.docx")
c = x.conta({**t, "D/rossi2 (1).docx": t["D/rossi2.docx"], "D/Copia di rossi3.docx": t["D/rossi3.docx"]}, "contali")
ver(numeri(c) == [[3, 1], [1, 3, 0, 0]] and len(c["doppi"]) == 2, "le copie vere restano fuori", c and (numeri(c), c["doppi"]))
c = x.conta({f"{i}.docx": f"Ti piace? sì {'☒' if i < 4 else '☐'} no {'☐' if i < 4 else '☒'} (una sola risposta)" for i in range(1, 6)}, "contali")
ver(numeri(c) == [[3, 2]] and c["domande"][0]["voci"] == ["sì", "no"], "«sì ☒ no ☐ (una sola risposta)»: il segno è del sì", c and c["domande"])
c = x.conta({f"{i}.docx": "Che cosa ti piace?\n" + "   ".join(f"[{'X' if i % 4 == k else ' '}] {v}" for k, v in enumerate(["libri", "film"])) + "\n" + "   ".join(f"[{'X' if i % 4 == k else ' '}] {v}" for k, v in enumerate(["musica", "giochi"], 2)) for i in range(6)}, "contali")
ver(numeri(c) == [[2, 2, 1, 1]] and not c["domande"][0]["niente"], "le risposte su due righe: una domanda sola", c and c["domande"])
c = x.conta({f"{i}.docx": "\n".join(y for d, s in (("1. La mensa va bene?", i < 3), ("2. I bagni vanno bene?", i < 1)) for y in (d, "(una sola risposta)", f"[{'X' if s else ' '}] sì [{' ' if s else 'X'}] no")) for i in range(5)}, "contali")
ver(numeri(c) == [[3, 2], [1, 4]] and "mensa" in c["domande"][0]["domanda"], "l'istruzione fra la domanda e le caselle non è la domanda", c and c["domande"])
t = fogli([("Come ci hai conosciuto?", ["amici", "internet", "altro: ______"])], [[[0]], [[1]], [[2]], [[2]], [[0]]])
t["D/foglio 3.docx"] = t["D/foglio 3.docx"].replace("______", "volantino")
c = x.conta(t, "contali")
ver(numeri(c) == [[2, 1, 2]] and "volantino" in x.nota({}, "contali", t), "«altro: volantino» è la stessa risposta di «altro: ____»", c and (numeri(c), c["a_mano"]))
t = fogli([SINO, LIK, ("Torneresti?", ["sì", "no"])], [[[0], [1], [0]], [[0], [2], [1]], [[1], [2], [0]], [[1], [3], [0]], [[0], [3], [0]], [[0], [3], [0]]])
t["D/foglio 2.docx"] = t["D/foglio 2.docx"].replace("[X] sì", "X sì")
t["D/foglio 5.docx"] = t["D/foglio 5.docx"].replace("[X]", "X").replace("[ ]", "")
n = x.nota({}, "contali", t)
ver("non si legge" in n and "«foglio 2.docx»" in n and "Non ha risposto" not in n and "FUORI dal conto" in n and "«foglio 5.docx»" in n, "la X al posto della casella: non dice «non ha risposto», dice di guardarlo", n)
ver("«1»: 1, «2»: 2" in x.nota({}, "contali", fogli([("Che voto dai?", ["1", "2", "3"])], [[[0]], [[1]], [[1]]])), "i voti: si capisce qual è il voto e quale il conto", x.nota({}, "contali", fogli([("Che voto dai?", ["1", "2", "3"])], [[[0]], [[1]], [[1]]])))
c = x.conta({f"{i}.docx": f"Corso\nDomanda | Poco | Abbastanza | Molto\nIl docente è chiaro | {' | '.join('☒' if k == i % 3 else '☐' for k in range(3))}\nLe aule vanno bene | {' | '.join('☒' if k == 1 else '☐' for k in range(3))}" for i in range(4)}, "contali")
ver(numeri(c) == [[2, 1, 1], [0, 4, 0]] and c["domande"][0]["voci"] == ["Poco", "Abbastanza", "Molto"], "la tabella con le risposte in cima", c and c["domande"])
DUE = [[[0], [1]], [[0, 1], [2]], [[1], [2]], [[1], [3]], [[0], [2]]]
for chiede, sul_foglio, una in (("conta le risposte, se hanno messo due crocette contale tutte e due, i fogli vuoti invece non contarli", "Metti una sola crocetta", False), ("conta le risposte e scarta chi ha messo due crocette", "Ciao", True), ("conta le risposte ma non contare chi ha messo due crocette", "Ciao", True),
                                ("contami le risposte, non scartare chi ha messo due crocette", "Metti una sola crocetta", False), ("mi conti le risposte e mi dici quale ha avuto più risposte?", "Metti una sola crocetta", True), ("mi conti le risposte?", "Ciao", False), ("conta le risposte, chi ha messo più di una crocetta non vale", "Ciao", True)):
    c = x.conta(fogli([SINO, LIK], DUE, sopra=sul_foglio), chiede)
    ver(c["una"] == una and numeri(c)[0] == ([2, 2] if una else [3, 3]), f"due crocette: {chiede[:80]!r} ({sul_foglio})", (c["una"], numeri(c)[0]))
C = {"questionari": x.conta(fogli([SINO, LIK], DUE), "contali")}
ver(x.manca(dict(C), "Ti piace?\nPrime: sì 1, no 2. Seconde: sì 2, no 1. In tutto sì 3, no 3.") == "" and x.manca(dict(C), "Ti piace?\n| Classe | sì | no |\n|---|---|---|\n| Prime | 1 | 2 |\n| Seconde | 2 | 1 |") == "", "i conti divisi per classe non sono sbagliati")
ver(x.manca(dict(C), "Il corso è stato:\n- molto utile: 1\n- utile: 3\n- poco utile: 1\n- per niente utile: 0") == "" and "utile 3" in x.manca(dict(C), "Il corso è stato:\n- molto utile: 3\n- utile: 1\n- poco utile: 1\n- per niente utile: 0"), "«utile» e «molto utile» non si confondono")
ver(x.manca({"questionari": x.conta(fogli([("Che voto dai?", ["1", "2", "3"])], [[[0]], [[1]], [[1]]]), "")}, "Voto 1: 1 persona; voto 2: 2 persone; voto 3: nessuno.") == "", "i voti nella risposta")


# ---- 4. il giro intero
def prepara() -> None:
    pulita()
    (DOC / "questionari biblioteca").mkdir(parents=True, exist_ok=True)
    for f, t in tutti().items():
        d = docx.Document()
        for r in t.split("\n")[:-1]:
            d.add_paragraph(r)
        d.save(DOC / "questionari biblioteca" / f.rsplit("/", 1)[-1])


prepara()
STORTA = BENE.replace("sempre: 2", "sempre: 3").replace("qualche volta: 4", "qualche volta: 3") + "\n\nSuggerimenti: aprire il sabato mattina, sedie scomode, più silenzio. Il questionario 06 era salvato due volte."
r, volte = jack(CHIEDE, [("pc_file_leggi", {"azione": "elenca", "cartella": "Documenti/questionari biblioteca"})], STORTA, STORTA.replace("sempre: 3", "sempre: 2").replace("qualche volta: 3", "qualche volta: 4"))
visto = "\n".join(str(m.get("content")) for m in volte[1])
ver("LE RISPOSTE DEI QUESTIONARI" in visto and "sempre 2, qualche volta 4, quasi mai 1" in visto, "aperti dall'app e contati prima che l'AI risponda", visto[-900:])
ver("sempre: 2" in r["reply"] and "qualche volta: 4" in r["reply"] and len(volte) == 3, "l'AI ne scrive altri: rifatta coi numeri giusti", (len(volte), r["reply"][:300]))

# ---- 5. i testi enormi
for pezzo in ("[ ] ", "[x] a ", "☐", "a", " ", "sì ☐ ", "1. ", "Classe: ", "due crocette ", "sempre 3 ", "altro: ", "non contare le ", "a | ☐ | ", "(x) (", "sempre "):
    t = pezzo * (60_000 // len(pezzo))
    c = x.conta(tutti(), CHIEDE)
    prima = time.thread_time()
    x.nota({}, t, {"a": t, "b": t, "c": t + "x"}), x.manca({"questionari": c}, t), x.conta(tutti(), t)
    ver(time.thread_time() - prima < 1, f"in poco tempo: {pezzo!r}", round(time.thread_time() - prima, 2))
fine()
