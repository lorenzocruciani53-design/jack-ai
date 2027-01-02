"""Il registro che va avanti coi numeri: la lettera gia' segnata, e l'ordine di arrivo (app/numeri_di_registro.py): 2/1/2027. Nomi inventati."""
import datetime as D
import io
import time

import openpyxl
from casa_finta import DOC, fine, jack, pulita, ver

from app import numeri_di_registro as N

VECCHIE = [(206, D.datetime(2026, 12, 3), "Ditta Scavi", "Fattura n. 88 per la fontana", "Ragioneria"), (207, D.datetime(2026, 12, 9), "Dina Moro", "Lampione spento", "Ufficio tecnico"),
           (208, D.datetime(2026, 12, 14), "Acquedotto della Valle", "Bolletta dell'acqua della palestra", "Ragioneria")]
TESTA = ["Numero", "Arrivata il", "Da chi", "Oggetto", "Va a"]
NUOVE = [("18/12/2026", "Cartoleria Bruni", "Fattura n. 41", "Ragioneria"), ("16/12/2026", "Carla Fonti", "Buca in via dei Mulini", "Ufficio tecnico"), ("14/12/2026", "Acquedotto della Valle", "Bolletta acqua della palestra", "Ragioneria"),
         ("23/12/2026", "Comitato dei genitori", "Menù della mensa", "Ufficio scuola")]


def libro(righe=VECCHIE) -> bytes:
    wb = openpyxl.Workbook()
    w = wb.active
    w.title = "Posta arrivata"
    for r in [TESTA, *righe]:
        w.append(r)
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


def riga(n, r):
    return {**({"Numero": str(n)} if n else {}), **dict(zip(TESTA[1:], r))}


SUE = [riga(209 + i, r) for i, r in enumerate(NUOVE)]
LETTO = "«Documenti/registro.xlsx»\n[Foglio: Posta arrivata]\n" + "\n".join(" | ".join(str(c).replace(" 00:00:00", "") for c in r) for r in [TESTA, *VECCHIE])
st = lambda t=LETTO: {"documenti_letti": {"Documenti/registro.xlsx": t}}  # noqa: E731
aggiungi = lambda rr, **k: {"file": ["Documenti/registro.xlsx"], "che": "aggiungi", "righe": rr, **k}  # noqa: E731
CHIEDE = "Registra nel protocollo quelle che mancano, andando avanti coi numeri, in ordine di arrivo."
# «Scrivici di chi sono»: le righe del foglio rimandate come nuove, con le caselle vuote riempite (2/1/2027, AI vera)
TROVATI = "«Documenti/trovati.xlsx»\n[Foglio: Trovati]\nNumero | Che cosa | Com'è | Trovato il | Di chi è | Telefono\n1 | Ombrello | nero, lungo | 2026-12-03 00:00:00 | (vuota) | (vuota)\n2 | Occhialini | blu | 2026-12-05 00:00:00 | (vuota) | (vuota)\n3 | Cuffia | rossa | 2026-12-09 00:00:00 | Irma | (vuota)"
tr = {"documenti_letti": {"Documenti/trovati.xlsx": TROVATI.split("\n", 1)[1]}}
mia = lambda n, che, come, g, chi, tel="": {"Numero": str(n), "Che cosa": che, "Com'è": come, "Trovato il": g, "Di chi è": chi, "Telefono": tel}  # noqa: E731
qui = lambda rr, chiesto="Scrivi nel foglio di chi sono": N.sono_le_sue(tr, {"file": ["Documenti/trovati.xlsx"], "che": "aggiungi", "righe": rr}, chiesto)  # noqa: E731
tre = [mia(1, "Ombrello", "nero, lungo", "2026-12-03 00:00:00", "Rita", "333 1"), mia(2, "Occhialini", "blu", "05/12/2026", ""), mia(3, "Cuffia", "rossa", "2026-12-09", "Irma", "333 3")]
ver(qui(tre)["che"] == "compila" and qui(tre)["righe"] == [{"Numero": "1", "Di chi è": "Rita", "Telefono": "333 1"}, {"Numero": "3", "Telefono": "333 3"}] and qui(tre)["solo_vuote"], "le righe che ci sono già si completano", qui(tre))
for come_, rr in (("una riga nuova in mezzo", [*tre, mia(4, "Borsa", "blu", "2026-12-20", "Ada")]), ("una casella diversa da quella che c'è", [mia(1, "Ombrello", "rosso", "2026-12-03", "Rita")]), ("il nome di un altro al posto di Irma", [mia(3, "Cuffia", "rossa", "2026-12-09", "Ada")]), ("niente da scrivere", [mia(2, "Occhialini", "blu", "2026-12-05", "")]), ("troppo poco per sapere che è lei", [{"Numero": "1", "Di chi è": "Rita"}])):
    ver(qui(rr)["che"] == "aggiungi", f"resta com'era: {come_}", qui(rr))
ver(qui(tre, "Aggiungile di nuovo, sono arrivate un'altra volta")["che"] == "aggiungi", "di nuovo: sono righe nuove")
s = st()
no = N.fermo(s, aggiungi(SUE), CHIEDE)
ver(no.startswith("NON SCRITTO ANCORA: «14/12/2026 | Acquedotto della Valle") and "e' la n. 208" in no, "quella già segnata ha già il suo numero", no)
ver(no.index('"Numero": 209, "Arrivata il": "16/12/2026"') < no.index('"Numero": 210, "Arrivata il": "18/12/2026"') < no.index('"Numero": 211, "Arrivata il": "23/12/2026"') and '"Numero": 212' not in no, "le altre in ordine di arrivo", no)
ver(N.fermo(s, aggiungi(SUE), CHIEDE) == "", "una volta sola")
GIUSTE = [riga(209, NUOVE[1]), riga(210, NUOVE[0]), riga(211, NUOVE[3])]
ver(N.fermo(st(), aggiungi(GIUSTE), CHIEDE) == "", "quelle giuste passano")
ver(N.fermo(st(), aggiungi([{k: v for k, v in r.items() if k != "Numero"} for r in GIUSTE]), CHIEDE) == "", "senza numero, ma in ordine: passano")
ver("Numero" not in N.fermo(st(), aggiungi([{k: v for k, v in r.items() if k != "Numero"} for r in SUE]), CHIEDE).partition("righe")[2], "se il numero non l'aveva scritto non si aggiunge")
ver("i numeri vanno avanti dal 208" in N.fermo(st(), aggiungi([{**r, "Numero": str(210 - i if i < 2 else 211)} for i, r in enumerate(GIUSTE)]), CHIEDE), "i numeri scambiati")
ver("Non resta niente" in N.fermo(st(), aggiungi([SUE[2]]), CHIEDE), "se c'è già tutto")
# ---- quando tace
ver(N.fermo(st(), aggiungi(SUE[:2]), "Registra queste, in ordine alfabetico di mittente") == "", "un altro ordine")
ver(N.fermo(st(), aggiungi(SUE[:2]), "Scrivile nell'ordine in cui te le ho dette") == "", "nell'ordine detto da lui")
ver(N.fermo(st(), aggiungi([SUE[2]]), "È arrivata un'altra bolletta uguale dell'acquedotto, aggiungi una riga") == "", "un'altra uguale la vuole lui")
ver(N.fermo(st(), aggiungi([riga(209, ("14/12/2026", "Acquedotto della Valle", "Bolletta dell'acqua della scuola", "Ragioneria"))]), CHIEDE) == "", "stesso giorno e stesso mittente, ma un'altra bolletta")
ver(N.fermo(st(), aggiungi([riga(209, ("21/12/2026", "Ditta Scavi", "Fattura n. 91 per la fontana", "Ragioneria"))]), CHIEDE) == "", "un'altra fattura")
ver(N.fermo(st(LETTO.replace("206 |", "12 |")), aggiungi(SUE), CHIEDE) == "", "numeri non in fila")
ver(N.fermo(st("[Foglio: Spese]\nData | Cosa | Euro\n2026-12-01 | caffè | 1,2\n2026-12-02 | pane | 2\n2026-12-03 | caffè | 1,2\n"), aggiungi([{"Data": "03/12/2026", "Cosa": "caffè", "Euro": "1,2"}]), "segna il caffè") == "", "senza numeri decide il PC")
ver(N.fermo({}, aggiungi(SUE), CHIEDE) == "" and N.fermo(st(), {"che": "compila", "righe": SUE}, CHIEDE) == "" and N.fermo(st(), aggiungi(["a"]), CHIEDE) == "" and N.fermo(st(), aggiungi([{}]), CHIEDE) == "", "foglio mai letto, altre azioni, righe strane")
ver(N.fermo(st(), aggiungi(SUE[:2]), "Registra la 209 di Bruni del 18/12 e la 210 della Fonti del 16/12") == "", "i numeri li ha detti lui")
ver(N.fermo({"documenti_letti": {**st()["documenti_letti"], "Download/a.pdf": "Prot. 209 - Cartoleria Bruni", "Download/b.pdf": "Prot. n. 210, Carla Fonti"}}, aggiungi(SUE[:2]), CHIEDE) == "", "i numeri stanno scritti sulle lettere")
TAPPE = "[Foglio: Viaggio]\nTappa | Giorno | Dove | Cosa\n1 | 2026-05-01 | Lecco | treno\n2 | 2026-05-02 | Como | battello\n3 | 2026-05-03 | Erba | pullman\n"
ver(N.fermo(st(TAPPE), aggiungi([{"Tappa": "4", "Giorno": "04/05/2026", "Dove": "Varese", "Cosa": "treno"}, {"Tappa": "4", "Giorno": "04/05/2026", "Dove": "Varese", "Cosa": "albergo"}]), "aggiungi la tappa di Varese") == "", "due righe con lo stesso numero, volute")
MISTE = LETTO.replace("2026-12-09", "2026-11-09")
ver("e' la n. 208" in (x := N.fermo(st(MISTE), aggiungi(SUE), CHIEDE)) and "vanno in ordine" not in x and x.index("Bruni") < x.index("Fonti"), "se il foglio non è in ordine di data, l'ordine resta il suo", x)
t0 = time.time()
GRANDE = "[Foglio: Posta arrivata]\n" + " | ".join(TESTA) + "\n" + "\n".join(f"{i} | 2026-12-14 | Ditta {i} | Fattura {i} di una cosa | Ragioneria" for i in range(1, 4000))
N.fermo(st(GRANDE), aggiungi([riga(4000 + i, ("14/12/2026", f"Ditta {i}", "parola " * 200, "x")) for i in range(100)]), "in ordine " * 2000)
ver(time.time() - t0 < 6, "anche un registro enorme", time.time() - t0)
# ---- una richiesta intera
pulita()
DOC.mkdir(parents=True, exist_ok=True)
(DOC / "registro.xlsx").write_bytes(libro())
metti = lambda rr: [("pc_foglio", {"file": "Documenti/registro.xlsx", "che": "aggiungi", "righe": rr})]  # noqa: E731
r, volte = jack("Le lettere arrivate me le segni in registro, l'Excel nei Documenti? In ordine di arrivo: il 18/12 Cartoleria Bruni, Fattura n. 41; il 16/12 Carla Fonti, buca in via dei Mulini; il 14/12 Acquedotto della Valle, bolletta dell'acqua della palestra; il 23/12 Comitato dei genitori, menù della mensa.",
                [("pc_foglio", {"file": "Documenti/registro.xlsx", "che": "guarda"})], metti(SUE), metti(GIUSTE), "Ho registrato le tre che mancavano, dalla 209 alla 211: quella dell'acquedotto c'era già, è la 208.")
w = openpyxl.load_workbook(DOC / "registro.xlsx").active
ver([(w.cell(i, 1).value, w.cell(i, 3).value) for i in range(4, w.max_row + 1)] == [(208, "Acquedotto della Valle"), (209, "Carla Fonti"), (210, "Cartoleria Bruni"), (211, "Comitato dei genitori")], "il registro giusto", [[c.value for c in q] for q in w.iter_rows()])
ver("NON SCRITTO ANCORA" in str(volte) and "e' la n. 208" in str(volte), "gliel'ha detto", str(volte)[-900:])
# ---- il numero davanti al nome dei file
LETTERE = {"Download/posta/s_0137.pdf": "COMUNE\n ARRIVATO IL 14 DIC. 2026\nACQUEDOTTO DELLA VALLE\nOggetto: bolletta dell'acqua della palestra", "Download/posta/s_0139.pdf": "ARRIVATO IL 18 DIC. 2026\nCARTOLERIA BRUNI\nOggetto: fattura n. 41",
           "Download/posta/s_0141.pdf": "ARRIVATO IL 16 DIC. 2026\nCarla Fonti\nOggetto: buca in via dei Mulini"}
def dopo():
    s = {"documenti_letti": {**st()["documenti_letti"], **LETTERE}}
    ver(N.fermo(s, aggiungi(GIUSTE[:2]), CHIEDE) == "", "le righe giuste si ricordano")
    return s
rinomina = lambda *nn: {"azione": "rinomina", "file": list(LETTERE), "nomi": [f"{n}_{f.split('/')[-1]}" for n, f in zip(nn, LETTERE)]}  # noqa: E731
s = dopo()
no = N.nomi(s, rinomina(209, 210, 211))
ver("«s_0137.pdf» e' la n. 208, non la 209" in no and '["208_s_0137.pdf", "210_s_0139.pdf", "209_s_0141.pdf"]' in no, "ognuno il suo numero", no)
ver(N.nomi(s, rinomina(209, 210, 211)) == "", "una volta sola")
ver(N.nomi(dopo(), rinomina(208, 210, 209)) == "", "i nomi giusti passano")
ver(N.nomi(dopo(), {**rinomina(1, 2, 3)}) == "", "numeri che non sono del registro")
ver(N.nomi({"documenti_letti": dict(LETTERE)}, rinomina(209, 210, 211)) == "" and N.nomi(st(), rinomina(209, 210, 211)) == "", "senza registro, o senza aver letto le lettere")
ver(N.nomi(dopo(), {"azione": "rinomina", "file": ["a.pdf"], "nomi": ["{n} a.pdf"]}) == "" and N.nomi(dopo(), {"azione": "sposta", "file": ["a.pdf"]}) == "", "altri nomi")
ver('"n. 208 - s_0137.pdf"' in N.nomi(dopo(), {"azione": "rinomina", "file": list(LETTERE)[:1], "nomi": ["n. 211 - s_0137.pdf"]}), "anche con qualcosa davanti")
DUE = {"documenti_letti": {**st(LETTO + "\n209 | 2026-12-15 | Acquedotto della Valle | Bolletta dell'acqua della palestra | Ragioneria")["documenti_letti"], **LETTERE}}
ver(N.nomi(DUE, rinomina(207, 207, 207)) == "", "due righe uguali: non si sa quale")
fine()
