"""Excel, CSV e Word mandati in chat: ordinare, doppioni, totali, grafici, filtrare, dividere, confrontare, convertire (app/ritocchi_fogli.py, 1/1/2027). Senza AI e senza rete; i file nuovi si riaprono. Nomi di fantasia."""
import io
import pathlib
import sys
import time
from datetime import datetime

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from openpyxl import Workbook, load_workbook  # noqa: E402
from openpyxl.styles import Font, PatternFill  # noqa: E402

from app import file_allegati as F, ritocchi_fogli as R  # noqa: E402

male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:420])


def excel(righe, formati=None, altro=None) -> bytes:
    w = Workbook()
    f = w.active
    f.title = "Vendite"
    for r in righe:
        f.append(r)
    for c in f[1]:
        c.font = Font(bold=True)
    if altro:
        altro(w, f)
    b = io.BytesIO()
    w.save(b)
    return b.getvalue()


G = lambda g, m, a=2026: datetime(a, m, g)  # noqa: E731
RIGHE = [["Data", "Cliente", "Città", "Importo (€)", "Note"], [G(5, 3), "Verdolini", "Ancona", 120.5, "urgente"], [G(1, 2), "Bianchetti", "Pesaro", 80, None], [G(20, 3), "Verdolini", "Ancona", 300, None],
         [G(7, 1), "Zuccarini", "Fano", 45.25, "contanti"], [G(1, 2), "Bianchetti", "Pesaro", 80, None]]
X = [("vendite.xlsx", R.XLSX, excel(RIGHE))]
CSV = [("vendite.csv", "text/csv", "Data;Cliente;CAP;Importo\r\n05/03/2026;Verdolini;00185;1.120,50\r\n01/02/2026;Bianchetti;61121;80,00\r\n20/03/2026;Ada;60100;n.d.\r\n".encode("cp1252"))]


def fa(detto, file=X):
    """Tutta la strada: quello che si capisce dalla frase, poi il lavoro. None = all'AI."""
    a = F.chiesto(detto, [n for n, _t, _d in file])
    if a is None:
        return None
    try:
        return F.lavora(file, a)
    except R.AllAI:
        return None


def griglia(dati, foglio=None):
    w = load_workbook(io.BytesIO(dati))
    return [[c for c in r] for r in (w[foglio] if foglio else w.active).iter_rows(values_only=True)]


def col(x, c):
    return [r[c] for r in griglia(x[0][0][2])[1:]] if x else None


for detto, c, atteso in (("ordina per data", 0, [G(7, 1), G(1, 2), G(1, 2), G(5, 3), G(20, 3)]), ("ordinalo dal più grande al più piccolo per importo", 3, [300, 120.5, 80, 80, 45.25]),
                         ("metti in ordine alfabetico", 1, ["Bianchetti", "Bianchetti", "Verdolini", "Verdolini", "Zuccarini"]), ("ordina per città dalla Z alla A", 2, ["Pesaro", "Pesaro", "Fano", "Ancona", "Ancona"]),
                         ("ordinale dalla più recente", 0, [G(20, 3), G(5, 3), G(1, 2), G(1, 2), G(7, 1)]), ("togli i doppioni", 1, ["Verdolini", "Bianchetti", "Verdolini", "Zuccarini"]),
                         ("elimina i duplicati per cliente", 1, ["Verdolini", "Bianchetti", "Zuccarini"]), ("tieni solo Ancona", 2, ["Ancona", "Ancona"]), ("filtra per cliente Zuccarini", 1, ["Zuccarini"])):
    chk(detto, col(fa(detto), c) == atteso, (fa(detto) or [None])[-1] and col(fa(detto), c))
chk("le righe restano intere", griglia(fa("ordina per data")[0][0][2])[1][1:5] == ["Zuccarini", "Fano", 45.25, "contanti"])
chk("togli la colonna", griglia(fa("togli la colonna Note")[0][0][2])[0] == ["Data", "Cliente", "Città", "Importo (€)"])
for detto, pezzi in (("quanto fa il totale della colonna Importo?", ("**625,75 €**", "5 righe")), ("somma gli importi", ("**625,75 €**",)), ("qual è la media degli importi?", ("**125,15 €**",)), ("importo massimo", ("**300,00 €**", "riga 4", "Verdolini")),
                     ("totale per cliente", ("| Verdolini | 420,50 € |", "| Bianchetti | 160,00 € |", "**625,75 €**")), ("somma gli importi per mese", ("| gen 2026 | 45,25 € |", "| mar 2026 | 420,50 € |")), ("quante righe ha?", ("**5 righe**", "5 colonne")),
                     ("ci sono doppioni?", ("1 riga ripetuta", "riga 6 come la 3"))):
    r = fa(detto)
    chk(detto, r and not r[0] and all(p in r[1] for p in pezzi), r and r[1])
r = fa("totale per mese")
chk("i mesi in ordine di tempo", r and r[1].index("gen 2026") < r[1].index("feb 2026") < r[1].index("mar 2026"), r)
for detto, nome in (("fai un grafico degli importi per cliente", "Importo (€) per cliente.png"), ("fai un grafico a torta per città", "Importo (€) per città.png"), ("grafico degli importi per mese", "Importo (€) per mese.png")):
    r = fa(detto)
    chk(detto, r and r[0][0][0] == nome and r[0][0][2][:4] == b"\x89PNG" and "625,75" in r[1], r and (r[0][0][0], r[1]))
for detto, pezzi in (("quanto ha speso Verdolini a marzo?", ("**420,50 €**", "«Cliente» = Verdolini")), ("totale degli importi di marzo", ("**420,50 €**", "marzo 2026")), ("quanto ho incassato a febbraio 2026?", ("**160,00 €**",)), ("chi ha speso di più?", ("**Verdolini**, con 420,50 €",)),
                     ("media degli importi sotto i 100 euro", ("**68,42 €**", "3 righe")), ("quanti clienti ci sono?", ("**3** valori diversi",)), ("quante vendite per cliente?", ("| Bianchetti | 2 |",)), ("quante volte c'è Verdolini?", ("**2 righe**",)), ("somma la colonna D", ("**625,75 €**",))):
    r = fa(detto)
    chk(detto, r and not r[0] and all(p in r[1] for p in pezzi), r and r[1])
for detto, c, atteso in (("filtra gli importi sopra 100", 3, [120.5, 300]), ("solo le vendite di marzo", 1, ["Verdolini", "Verdolini"]), ("tieni solo i clienti di Ancona", 2, ["Ancona", "Ancona"])):
    chk(detto, col(fa(detto), c) == atteso, fa(detto) and fa(detto)[1])
chk("due colonne via", griglia(fa("togli le colonne Note e Città")[0][0][2])[0] == ["Data", "Cliente", "Importo (€)"])
chk("rinominata", griglia(fa("rinomina la colonna Note in Appunti")[0][0][2])[0][4] == "Appunti")
w = load_workbook(io.BytesIO(fa("evidenzia i doppioni")[0][0][2])).active
chk("in giallo", [w[f"B{r}"].fill.fgColor.rgb == "00FFF2A8" for r in range(2, 7)] == [False, True, False, False, True])
buchi = [("b.xlsx", R.XLSX, excel([["Nome", "Ore"], ["Ada", 3], [None, None], ["Leo", 5], [None, None], [None, None], ["Ugo", 1]]))]
r = fa("elimina le righe vuote", buchi)
chk("righe vuote via", r and griglia(r[0][0][2]) == [["Nome", "Ore"], ["Ada", 3], ["Leo", 5], ["Ugo", 1]] and "3 righe vuote" in r[1], r and r[1])
omonimi = [("o.xlsx", R.XLSX, excel([["Nome", "Ore"], ["Ada Verdolini", 3], ["Leo Verdolini", 5]]))]
chk("due con lo stesso cognome: non si sceglie a caso", fa("totale ore di Verdolini", omonimi) is None and "**3**" in fa("totale ore di Ada", omonimi)[1])
r = fa("dividilo per cliente")
chk("un file per cliente", r and [x[0] for x in r[0]] == ["vendite - Verdolini.xlsx", "vendite - Bianchetti.xlsx", "vendite - Zuccarini.xlsx"] and [len(griglia(x[2])) for x in r[0]] == [3, 3, 2], r and r[1])
r = fa("fammi un foglio per ogni cliente")
chk("un foglio per cliente", r and load_workbook(io.BytesIO(r[0][0][2])).sheetnames == ["Verdolini", "Bianchetti", "Zuccarini"], r and r[1])
r = fa("trasformalo in csv")
chk("in CSV", r and r[0][0][0] == "vendite.csv" and "05/03/2026;Verdolini;Ancona;120,5;urgente" in r[0][0][2].decode("utf-8-sig"), r and r[0][0][2][:200])
g = griglia(fa("trasformalo in excel", CSV)[0][0][2])
chk("da CSV a Excel: numeri, date e CAP", g[1] == [G(5, 3), "Verdolini", "00185", 1120.5] and g[3][3] == "n.d.", g)
r = fa("quanto fa il totale degli importi?", CSV)
chk("la casella che non e' un numero si dice", r and "1.200,50" in r[1] and "la riga 4" in r[1], r and r[1])
chk("il CSV ordinato resta un CSV", fa("ordina per data", CSV)[0][0][2].decode("utf-8-sig").splitlines()[1].startswith("01/02/2026;Bianchetti;61121"))


def fogli_ricchi(w, f):
    f["F1"] = "Iva"
    for r in range(2, 7):
        f[f"F{r}"] = f"=D{r}*0.22"
    f["A7"], f["D7"], f["F7"] = "Totale", "=SUM(D2:D6)", "=SUM(F2:F6)"
    f["B4"].fill = PatternFill("solid", fgColor="FFFF00")
    f.column_dimensions["B"].width = 33
    f["D5"].number_format = "0.0"


ricco = [("conti.xlsx", R.XLSX, excel(RIGHE, altro=fogli_ricchi))]
w = load_workbook(io.BytesIO(fa("ordina per importo dal più grande", ricco)[0][0][2]))["Vendite"]
chk("formule, colori, larghezze e totale seguono", (w["D2"].value, w["F2"].value, w["B2"].fill.fgColor.rgb, w["A7"].value, w["D7"].value, w.column_dimensions["B"].width, w["D6"].number_format) == (300, "=D2*0.22", "00FFFF00", "Totale", "=SUM(D2:D6)", 33, "0.0"),
    (w["D2"].value, w["F2"].value, w["B2"].fill.fgColor.rgb, w["A7"].value, w["D7"].value, w["D6"].number_format))
w = load_workbook(io.BytesIO(fa("tieni solo Ancona", ricco)[0][0][2]))["Vendite"]
chk("il totale si accorcia con le righe", (w["A4"].value, w["D4"].value, w["F4"].value, w["A5"].value, w["F3"].value) == ("Totale", "=SUM(D2:D3)", "=SUM(F2:F3)", None, "=D3*0.22"), [[c.value for c in r] for r in w.iter_rows()])
chk("la riga del totale non si conta", "**625,75 €**" in fa("totale degli importi", ricco)[1])


def saldo(w, f):
    f["F1"] = "Saldo"
    f["F2"] = "=D2"
    for r in range(3, 7):
        f[f"F{r}"] = f"=F{r-1}+D{r}"


chk("un saldo riga su riga non si ordina alla cieca", fa("ordina per importo", [("s.xlsx", R.XLSX, excel(RIGHE, altro=saldo))]) is None)
chk("celle unite: all'AI", fa("ordina per importo", [("s.xlsx", R.XLSX, excel(RIGHE, altro=lambda w, f: f.merge_cells("B3:C3")))]) is None)
chk("un foglio senza titoli: all'AI", fa("ordina per data", [("s.xlsx", R.XLSX, excel([[1, 2], [3, 4]]))]) is None)
vuota = [("v.xlsx", R.XLSX, excel([["Nome", "Scadenza"], ["Ada", G(3, 5)], ["Leo", None], ["Ugo", G(1, 1)]]))]
r = fa("ordina per scadenza", vuota)
chk("senza data: in fondo e si dice", col(r, 0) == ["Ugo", "Ada", "Leo"] and "in fondo" in r[1], r and r[1])

A = [("gennaio.xlsx", R.XLSX, excel([["Codice", "Nome", "Prezzo"], ["A1", "Vite", 2], ["A2", "Dado", 3], ["A3", "Rondella", 1]])), ("febbraio.xlsx", R.XLSX, excel([["Codice", "Nome", "Prezzo"], ["A2", "Dado", 3.5], ["A1", "Vite", 2], ["A4", "Chiodo", 1]]))]
r = fa("quali sono le differenze?", A)
chk("il confronto", r and all(p in r[1] for p in ("Solo in «gennaio.xlsx» (**1**): A3", "Solo in «febbraio.xlsx» (**1**): A4", "A2, prezzo: 3 → 3,5")), r and r[1])
chk("uguali anche in un altro ordine", "Sono uguali" in fa("confrontali", [A[0], ("b.xlsx", R.XLSX, excel([["Codice", "Nome", "Prezzo"], ["A3", "Rondella", 1], ["A1", "Vite", 2], ["A2", "Dado", 3]]))])[1])
r = fa("uniscili", A)
chk("uniti", r and len(griglia(r[0][0][2])) == 7 and "1 riga è ripetuta" in r[1], r and r[1])

for detto in ("ordina per telefono", "ordina per data e poi per cliente", "quanto ha speso Rossini a marzo?", "quanto ho speso in benzina?", "riassumi il foglio", "che cosa dice questo file?", "filtra per importo sopra la media", "fai un grafico delle temperature",
              "togli i doppioni e mandalo a Marco", "come faccio a ordinare per data?", "aggiungi una colonna con l'iva", "ordina per data e metti in grassetto i titoli", "tieni solo Roma", "spiegami il totale", "somma 3 e 4"):
    chk(f"all'AI: {detto}", fa(detto) is None, fa(detto))

import docx  # noqa: E402
from pypdf import PdfReader  # noqa: E402
d = docx.Document()
d.add_heading("Contratto di prova", 1)
p = d.add_paragraph("Il signor ")
p.add_run("Verd").bold = True
p.add_run("olini paga a Verdolini 300 euro.")
d.add_paragraph("primo punto", style="List Bullet")
t = d.add_table(2, 3)
for i, v in enumerate(("Voce", "Quantità", "Prezzo", "Sedia", "4", "120")):
    t.cell(i // 3, i % 3).text = v
b = io.BytesIO()
d.save(b)
W = [("contratto.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", b.getvalue())]
r = fa("trasformalo in pdf", W)
testo = " ".join(PdfReader(io.BytesIO(r[0][0][2])).pages[0].extract_text().split())
chk("da Word a PDF", r[0][0][0] == "contratto.pdf" and all(x in testo for x in ("Contratto di prova", "Verdolini paga", "primo punto", "Voce: Sedia")) and "tabelle" in r[1], (testo, r[1]))
r = fa("sostituisci Verdolini con Bianchetti", W)
nuovo = docx.Document(io.BytesIO(r[0][0][2]))
chk("la parola cambiata, anche spezzata", nuovo.paragraphs[1].text == "Il signor Bianchetti paga a Bianchetti 300 euro." and nuovo.paragraphs[1].runs[1].bold and "2 volte" in r[1], (nuovo.paragraphs[1].text, r[1]))
try:
    fa("sostituisci Rossini con Verdi", W)
    chk("parola che non c'e'", False)
except F.Errore as exc:
    chk("parola che non c'e'", "non c'è" in str(exc))
chk("quante parole", "**" in (x := fa("quante parole ha?", W))[1] and "parole" in x[1], x)

for detto in ("fammi un pdf con la richiesta di rimborso", "quanto è lungo un anno luce?", "trasformalo in pdf e traducilo"):
    chk(f"Word, all'AI: {detto}", F.chiesto(detto, ["a.docx"]) is None, F.chiesto(detto, ["a.docx"]))
for v, n in (("1.234,50 €", 1234.5), ("1,234.50", 1234.5), ("12%", 12), ("1.234", 1234), ("3.5", 3.5), ("-7", -7), ("12/03/2026", None), ("A1", None), ("", None), (True, None), ("1.2.3", None)):
    chk(f"numero {v!r}", R.numero(v) == n, R.numero(v))
t0 = time.perf_counter()
grande = [("g.csv", "text/csv", ("Data;Cliente;Importo\n" + "\n".join(f"{1 + i % 28:02}/0{1 + i % 9}/2026;Cliente {i % 40};{i},5" for i in range(15000))).encode())]
chk("quindicimila righe", "| Cliente" in fa("totale per cliente", grande)[1])
chk("testi strani", all(F.chiesto(x * 30, ["a.xlsx"]) is None or True for x in ("per ", "ordina ", "a ", "colonna ", "dal piu ")))
chk("in pochi secondi", time.perf_counter() - t0 < 8, time.perf_counter() - t0)

print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
