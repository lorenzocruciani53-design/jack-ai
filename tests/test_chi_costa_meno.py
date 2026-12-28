"""«Dal meno caro al più caro, poi la lettera per la ditta che costa meno» (app/chi_costa_meno.py, 27/12/2026).

    python tests/test_chi_costa_meno.py
"""
import casa_finta as C
from app import chi_costa_meno as Q

ver = C.ver
RIGHE = [["Ditta", "Prezzo finito", "Scade"], ["Serramenti Pontelungo", "1.551,00", "31/03/2027"], ["Serramenti Acquachiara", "1.620,00", "31/03/2027"], ["Falegnameria Tre Querce", "1.859,00", "15/03/2027"], ["Officina Ferro Antico", "2.150,00", "28/02/2027"]]
CHIEDE = ("Con quelli ancora validi fammi un foglio Excel: la ditta, il prezzo finito e fino a quando vale, dal meno caro al più caro. Poi scrivimi la lettera in Word per la ditta che fra queste costa meno: le dico che accetto. Firmato Ettore Salvi.")


def dopo_il_foglio(chiesto=CHIEDE, righe=RIGHE):
    s = {"messi_sul_pc": {"preventivi.xlsx": "C:/x/Preventivi.xlsx"}}
    Q.segna(s, {"formato": "excel", "titolo": "Preventivi", "fogli": [{"nome": "Preventivi", "righe": righe}]}, chiesto)
    return s


lettera = lambda chi: {"formato": "word", "titolo": "Lettera", "sezioni": [{"titolo": "", "testo": f"Spett.le {chi}\naccetto il vostro preventivo.\nEttore Salvi"}]}  # noqa: E731
ordina = lambda colonna, **k: {"che": "ordina", "file": "Documenti/Portoncino/Preventivi.xlsx", "colonna": colonna, **k}  # noqa: E731

s = dopo_il_foglio()
ver("GIA' A POSTO" in Q.non_riordina(s, ordina("Ditta")) and "«Prezzo finito»" in Q.non_riordina(s, ordina("Ditta")), "era dal meno caro al più caro: non lo rimette in ordine di ditta", Q.non_riordina(s, ordina("Ditta")))
ver(Q.non_riordina(s, ordina("prezzo finito")) == "" and Q.non_riordina(s, ordina("Ditta", file="Documenti/altro.xlsx")) == "" and Q.non_riordina(s, {"che": "aggiungi", "file": "Preventivi.xlsx"}) == "", "la colonna giusta, un altro foglio, un altro gesto: passano")
ver(Q.non_riordina(dopo_il_foglio("Fammi un foglio Excel coi preventivi. Poi la lettera per la ditta che costa meno."), ordina("Ditta")) == "", "se l'ordine non l'ha detto lui, si può")
no = Q.a_chi(s, lettera("Officina Ferro Antico"))
ver(no.startswith("NON CREATO") and "«Serramenti Pontelungo» (1.551,00)" in no and "«Officina Ferro Antico»" in no and "Rifalla" in no, "la lettera alla più cara non nasce", no)
ver(Q.a_chi(s, lettera("Serramenti Pontelungo")) == "", "quella alla meno cara sì")
ver("non farne un'altra" in Q.a_chi(s, lettera("Officina Ferro Antico")), "e poi un'altra lettera non serve", Q.a_chi(s, lettera("Officina Ferro Antico")))
ver("Pontelungo" in Q.a_chi(dopo_il_foglio(), lettera("Serramenti Acquachiara")), "«Serramenti» ce l'hanno in due: conta l'altra parola")
for perche, x in (("non dice nessuna ditta", Q.a_chi(dopo_il_foglio(), lettera("ditta"))), ("è un Excel", Q.a_chi(dopo_il_foglio(), {**lettera("Officina Ferro Antico"), "formato": "excel"})),
                  ("l'utente ne vuole un'altra", Q.a_chi(dopo_il_foglio("Fammi il foglio dal meno caro al più caro. Poi la lettera a Officina Ferro Antico."), lettera("Officina Ferro Antico"))),
                  ("la più economica la vuole solo sapere", Q.a_chi(dopo_il_foglio("Fammi il foglio e dimmi qual è la ditta che costa meno. Poi scrivi a Officina Ferro Antico una lettera."), lettera("Officina Ferro Antico"))),
                  ("costano uguale", Q.a_chi(dopo_il_foglio(righe=[RIGHE[0], RIGHE[1], ["Falegnameria Tre Querce", "1.551,00", "15/03/2027"], RIGHE[4]]), lettera("Officina Ferro Antico"))),
                  ("il prezzo non si legge", Q.a_chi(dopo_il_foglio(righe=[RIGHE[0], RIGHE[1], ["Tre Querce", "da chiedere", ""], RIGHE[4]]), lettera("Officina Ferro Antico")))):
    ver(x == "", f"passa se {perche}", x)
for chiesto in ("Scrivi la lettera per la ditta più economica.", "Write a letter to the company that costs the least.", "Prepara la mail a quello che chiede meno."):
    ver(Q._la_vuole_per_lui(chiesto), f"la capisce: {chiesto}")
for strano in (None, "", 7, {}, {"fogli": "x"}, {"fogli": [{"righe": [[1], 2]}]}, {"tabella": [[], [], []]}):
    s = {}
    Q.segna(s, strano if isinstance(strano, dict) else {}, strano)
    ver(Q.a_chi(s, {}) == "" and Q.non_riordina(s, {}) == "", f"non cade con {strano!r}")

# dentro a Jack, in una conversazione intera: le mosse dell'AI vera
def crea(a):
    return [("crea_file", a)]


C.pulita()
r, v = C.jack("Nei Documenti metti tutto. I preventivi: Serramenti Pontelungo 1.551,00 fino al 31/03/2027, Serramenti Acquachiara 1.620,00 fino al 31/03/2027, Falegnameria Tre Querce 1.859,00 fino al 15/03/2027, Officina Ferro Antico 2.150,00 fino al 28/02/2027. " + CHIEDE.replace("Con quelli ancora validi", "Con questi"),
              crea({"formato": "excel", "titolo": "Preventivi", "fogli": [{"nome": "Preventivi", "righe": [RIGHE[0], *RIGHE[:0:-1]]}]}), crea(lettera("Serramenti Pontelungo")),
              [("pc_foglio", {"file": "Documenti/Preventivi.xlsx", "che": "ordina", "colonna": "Ditta"})], crea({**lettera("Officina Ferro Antico"), "titolo": "Lettera preventivo accettato"}), "Fatto: il foglio e la lettera sono nei Documenti.")
file = sorted(x.name for x in C.DOC.rglob("*") if x.is_file())
import openpyxl  # noqa: E402
ditte = [x[0].value for x in openpyxl.load_workbook(next(C.DOC.rglob("*.xlsx"))).active.iter_rows(min_row=2)] if any(n.endswith(".xlsx") for n in file) else []
ver(ditte == [x[0] for x in RIGHE[1:]], "il foglio resta dal meno caro al più caro", (ditte, file))
ver(len([n for n in file if n.endswith(".docx")]) == 1, "e di lettere ce n'è una", file)
C.fine()
