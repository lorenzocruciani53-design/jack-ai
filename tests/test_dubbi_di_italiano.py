"""«Qual è o qual'è?», plurali, participi, giorni e numeri nelle altre lingue (app/dubbi_di_italiano.py, 1/1/2027). Senza AI."""
import pathlib
import sys
import time
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from app import dubbi_di_italiano as D, pronte  # noqa: E402

male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:300])


for detto, dentro in (("qual è o qual'è?", "**qual è**"), ("si scrive un po o un po'", "**un po'**"), ("come si scrive daccordo", "**d'accordo**"), ("sé stesso o se stesso", "tutti e due"), ("perchè o perché?", "**perché**"), ("è giusto c'entra o centra?", "**c'entra**"), ("qualcun altro o qualcun'altro", "**qualcun altro**"),
                      ("si dice a me mi piace?", "**«a me piace»**"), ("si dice ma però?", "si può dire"), ("si scrive pultroppo o purtroppo?", "**purtroppo**"), ("aereoporto o aeroporto, quale è giusto?", "**aeroporto**"), ("provincie o province", "**province**"), ("si dice vada o vadi?", "**vada**"),
                      ("plurale di ciliegia", "**ciliegie**"), ("qual è il plurale di valigia?", "**valigie**"), ("plurale di arancia", "**arance**"), ("plurale di uovo", "**uova**"), ("plurale di euro", "Non cambia"), ("come si dice il plurale di medico", "**medici**"), ("participio passato di esigere", "**Esatto**"), ("participio passato di cuocere", "**Cotto**"),
                      ("participio passato di splendere", "non ha un participio"), ("numeri in inglese da 1 a 20", "20. twenty"), ("conta fino a 10 in inglese", "10. ten"), ("numeri in inglese da 1 a 100", "99 ninety-nine, 100 one hundred"), ("giorni della settimana in spagnolo", "mercoledì: **miércoles**"), ("i mesi in tedesco", "marzo: **März**"),
                      ("colori in francese", "verde: **vert**"), ("alfabeto greco", "| Ω | ω | omega |")):
    r = D.risposta(detto)
    chk(detto, dentro in r, r)
chk("detto a voce", "10. ten" in pronte.risposta("allora conta fino a dieci in inglese", datetime(2027, 1, 1, tzinfo=ZoneInfo("Europe/Rome"))))
for detto in ("se stesso", "perché", "perché?", "ce", "a volte", "un altro", "caffè o tè?", "Ada o Leo?", "plurale di gatto", "come si scrive cera", "come si scrive centra", "come si scrive una lettera formale", "numeri in cinese", "mi spieghi i verbi in inglese", "colori in tendenza", "devo", "a posto", "d'accordo", "proprio", "azione", "facce", "sì, grazie", "scienza o fede?", "", None):
    chk(f"tace: {detto}", D.risposta(detto) == "", D.risposta(detto))
# La tabella e' fatta bene: la forma giusta non sta mai fra quelle sbagliate di un'altra riga, e ogni lingua ha tutte le parole.
giuste = {v[0] for v in D._UNA.values()}
confuse = [(f, v[0]) for f, v in D._UNA.items() if f != v[0] and f in giuste]
chk("nessuna forma giusta data per sbagliata", not confuse, confuse)
chk("ogni lingua ha tutto", all(len(x["numeri"].split()) == 20 and all(len(x[k].split()) == len(D._ITALIANE[k]) for k in D._ITALIANE) for x in D._LINGUE.values()))
chk("100 numeri inglesi tutti diversi", len({D._in_inglese(n) for n in range(1, 101)}) == 100 and D._in_inglese(42) == "forty-two" and D._in_inglese(80) == "eighty")
for q, dentro in (("lì o li", "**Lì** con l'accento"), ("differenza tra e ed è?", "**È** con l'accento"), ("che differenza c'è tra da e dà", "**Dà**"), ("sì con l'accento quando si usa", "**Sì**"), ("anno o hanno", "**Hanno**"), ("si dice se avrei o se avessi", "**avessi**"), ("si scrive po o pò", "**un po'**"), ("ce n'è o c'è ne", "**ce n'è**"),
                  ("fa o fà", "**fa**"), ("efficienza o efficenza", "**efficienza**"), ("femminile di attore", "**Attrice**"), ("qual è il femminile di presidente?", "la presidente"), ("femminile di artista", "un'artista"), ("plurale di euro", "Non cambia: **euro**. Un euro, due euro."), ("press'a poco o pressappoco", "Vanno bene")):
    chk(q, dentro in D.risposta(q), D.risposta(q))
for q in ("li o la", "differenza tra iva e ires", "differenza tra me e te", "e o o", "sì", "è", "da o di", "gli", "femminile di sedia", "femminile", "se avessi tempo", "dì", "ha con la febbre", "pizza con l'acciuga", "la differenza tra noi e loro"):
    chk(f"tace: {q}", not D.risposta(q), D.risposta(q))
chk("nessuna forma giusta fra le sbagliate di un'altra", not [f for r in D._DUBBI.strip().split("\n") for f in r.split("|")[1].split(";") if f in {x.split("|")[0] for x in D._DUBBI.strip().split("\n")} and f != "do"], [f for r in D._DUBBI.strip().split("\n") for f in r.split("|")[1].split(";") if f in {x.split("|")[0] for x in D._DUBBI.strip().split("\n")}])
t0 = time.perf_counter()
for brutto in ("come si scrive " * 8, "o " * 65, "numeri " * 18, "qual è " * 18, "," * 130):
    D.risposta(brutto)
chk("testi strani: veloce", time.perf_counter() - t0 < .2, time.perf_counter() - t0)
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
