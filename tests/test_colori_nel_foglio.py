"""Colorare righe, colonne e caselle di un Excel che c'e' gia' (app/colori_nel_foglio.py), se l'utente l'ha chiesto davvero (app/colore_chiesto.py), e i codici di un elenco (app/codici_giusti.py): 2/1/2027."""
import datetime
import io
import time

import openpyxl
from casa_finta import DOC, fine, jack, pulita, ver
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from app import codice_fiscale, codici_giusti, colore_chiesto, colori_nel_foglio as C, file_pc, foglio, pronti_fogli, strumenti_ai

D = datetime.date
GENTE = [("Bellini", "Sofia", "F", D(2014, 3, 9)), ("Conti", "Francesco", "M", D(2013, 11, 21)), ("Ferri", "Tommaso", "M", D(2012, 8, 12)), ("Moro", "Giada", "F", D(2014, 1, 27)), ("Serra", "Luca", "M", D(2013, 5, 4)),
         ("Serra", "Marco", "M", D(2013, 5, 4)), ("Galli", "Pietro", "M", D(2015, 2, 2)), ("Fonti", "Irene", "F", D(2012, 12, 25)), ("D'Amico", "Nina", "F", D(2016, 7, 7))]


def codice(cognome, nome, sesso, g, comune="H501"):
    c = codice_fiscale
    q = f"{c._tre(c._lettere(cognome))}{c._tre(c._lettere(nome), True)}{g.year % 100:02d}{c._LETTERA_MESE[g.month - 1]}{g.day + 40 * (sesso == 'F'):02d}{comune}"
    return q + c.controllo(q)


CODICI = [codice(*g) for g in GENTE]
CODICI[2] = codice("Ferri", "Tommaso", "M", D(2012, 8, 21))      # il giorno girato
CODICI[5] = CODICI[4]                                            # quello del fratello
CODICI[7] = codice("Fonti", "Irene", "M", D(2012, 12, 25))       # da maschio


def libro() -> bytes:
    wb = openpyxl.Workbook()
    w = wb.active
    w.title = "Tesserati"
    w["A1"] = "Atletica - tesseramenti"
    w.append([])
    w.append(["Cognome", "Nome", "Sesso", "Data di nascita", "Codice fiscale", "Quota", "Con IVA"])
    for g, c in zip(GENTE, CODICI):
        w.append([*g, c, 50, None])
    for r in range(4, 13):
        w.cell(r, 7).value = f"=F{r}*1.22"
        w.cell(r, 4).number_format = "dd/mm/yyyy"
        w.cell(r, 2).border = Border(left=Side(style="thin"))
        w.cell(r, 2).font = Font(name="Arial", size=12, italic=True, color="FF112233")
    w["E5"].alignment = Alignment(horizontal="center")
    for c in w[3]:
        c.font, c.fill = Font(bold=True), PatternFill("solid", fgColor="FFDDEEFF")
    w["A13"], w["F13"] = "Totale", "=SUM(F4:F12)"
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


def colorate(dati: bytes, foglio_=None) -> dict:
    w = openpyxl.load_workbook(io.BytesIO(dati))
    w = w[foglio_] if foglio_ else w.active
    return {c.coordinate: c.fill.fgColor.rgb[2:] for r in w.iter_rows() for c in r if c.fill.patternType == "solid"}


def valori(dati: bytes) -> list:
    return [[c.value for c in r] for r in openpyxl.load_workbook(io.BytesIO(dati)).active.iter_rows()]


X = libro()
prima = colorate(X)
# ---- le righe, e niente altro
n, r = C.fai(X, "t.xlsx", {"quale": ["Ferri", "riga 9", "Fonti Irene"], "colore": "giallo"})
nuove = {k: v for k, v in colorate(n).items() if k not in prima}
ver(r["righe"] == [6, 9, 11] and nuove == {f"{c}{q}": "FFFF00" for q in (6, 9, 11) for c in "ABCDEFG"}, "tre righe in giallo, tutte le colonne", (r["righe"], nuove))
ver(valori(n) == valori(X), "quello che c'è scritto non cambia")
w = openpyxl.load_workbook(io.BytesIO(n)).active
ver(w["B6"].font.name == "Arial" and w["B6"].font.i and w["B6"].font.sz == 12 and w["B6"].border.left.style == "thin" and w["D6"].number_format == "dd/mm/yyyy", "carattere, bordi e formato restano", (w["B6"].font.name, w["D6"].number_format))
ver(C.fai(n, "t.xlsx", {"quale": "Galli", "colore": "giallo"})[0].count(b"") and len(openpyxl.load_workbook(io.BytesIO(C.fai(n, "t.xlsx", {"quale": "Galli", "colore": "giallo"})[0])).active["A10"].fill.fgColor.rgb) == 8, "un'altra dopo")
try:
    C.fai(n, "t.xlsx", {"quale": ["Ferri"], "colore": "giallo"})
    ver(False, "già gialla")
except foglio.GiaCosi:
    ver(True, "già gialla: lo dice")
m, _ = C.fai(n, "t.xlsx", {"quale": ["Ferri"], "colore": "nessuno"})
ver("A6" not in colorate(m) and "A9" in colorate(m), "togliere il colore a una sola")
# ---- colonne, caselle, intestazione, scritte
m, r = C.fai(X, "t.xlsx", {"colonna": "Quota", "colore": "verde"})
ver({k for k, v in colorate(m).items() if v == "92D050"} == {f"F{q}" for q in range(3, 13)}, "una colonna col suo nome", colorate(m))
m, r = C.fai(X, "t.xlsx", {"colonna": ["Nome", "Cognome"], "quale": "Galli", "colore": "rosso"})
ver({k for k, v in colorate(m).items() if v == "FF8B8B"} == {"A10", "B10"}, "due colonne di una riga")
m, r = C.fai(X, "t.xlsx", {"casella": "B4:C5, F13", "colore": "azzurro"})
ver({k for k, v in colorate(m).items() if v == "BDD7EE"} == {"B4", "C4", "B5", "C5", "F13"}, "caselle dette", colorate(m))
m, r = C.fai(X, "t.xlsx", {"casella": "I20", "colore": "arancione"})
ver(colorate(m).get("I20") == "FFC000", "una casella vuota, fuori")
m, r = C.fai(X, "t.xlsx", {"quale": "intestazione", "colore": "grigio"})
ver(colorate(m)["A3"] == "D0CECE" and len(colorate(m)) == 7, "l'intestazione", colorate(m))
m, r = C.fai(X, "t.xlsx", {"quale": "Totale", "colore": "#AABBCC"})
ver(colorate(m).get("F13") == "AABBCC", "il totale, col suo codice", colorate(m))
m, r = C.fai(X, "t.xlsx", {"quale": "Galli", "colore": "testo rosso grassetto"})
w = openpyxl.load_workbook(io.BytesIO(m)).active
ver(w["B10"].font.color.rgb == "FFFF0000" and w["B10"].font.b and w["B10"].font.name == "Arial" and w["B10"].font.i and w["B9"].font.color.rgb == "FF112233" and not w["B9"].font.b and colorate(m) == prima, "le scritte in rosso e in grassetto", (w["B10"].font.color.rgb, w["B10"].font.b))
m, r = C.fai(m, "t.xlsx", {"quale": "Galli", "colore": "senza grassetto"})
ver(not openpyxl.load_workbook(io.BytesIO(m)).active["B10"].font.b, "togliere il grassetto")
m, r = C.fai(X, "t.xlsx", {"tutte": True, "tranne": "Serra", "colore": "giallo chiaro"})
ver({int(k[1:]) for k in colorate(m) if k not in prima} == {4, 5, 6, 7, 10, 11, 12} and "Serra" in C.racconto(r, "x"), "tutte tranne", C.racconto(r, "x"))
for a, perche in (({"quale": "Serra", "colore": "giallo"}, "Serra"), ({"colore": "giallo"}, "manca quali"), ({"quale": "Galli", "colore": "boh"}, "non lo capisco"), ({"quale": "Zucchini", "colore": "giallo"}, "Zucchini"), ({"casella": "pippo", "colore": "giallo"}, "non e' una casella")):
    try:
        C.fai(X, "t.xlsx", a)
        ver(False, f"{perche}: doveva dirlo")
    except foglio.Errore as exc:
        ver(perche in str(exc), f"lo dice: {perche}", str(exc)[:200])
for detto, atteso in (("giallo", "FFFF00"), ("in verde chiaro", "C8E8A8"), ("light blue", "BDD7EE"), ("gelb", "FFFF00"), ("#FF8800", "FF8800"), ("FFFF8800", "FF8800"), ("nessuno", ""), ("sfondo rosso con testo", "FF8B8B")):
    ver(C.aspetto(detto).get("fondo") == atteso, f"{detto}", C.aspetto(detto))
ver(C.aspetto("testo rosso") == {"penna": "FF0000", "nome": "rosso"} and C.aspetto("grassetto") == {"grassetto": True} and not C.aspetto("") and not C.aspetto(None) and not C.aspetto("bello"), "gli altri aspetti")
t0 = time.thread_time()
for brutto in ("a" * 100000, "#" * 5000, "1" * 5000, {"a": 1}, ["giallo"], 12):
    C.aspetto(brutto)
ver(time.thread_time() - t0 < 1, "cose strane")
# ---- l'ha chiesto?
for t, c in (("Le righe sbagliate colorale di giallo, ma non correggere niente", "giallo"), ("evidenziami in rosso chi non ha pagato", "rosso"), ("mi metti in verde le righe di chi ha già pagato?", "verde"), ("Evidenzia i doppioni nell'Excel", "giallo"),
             ("segnami in arancione le caselle vuote", "arancione"), ("highlight in yellow the rows that don't match", "yellow"), ("colora di azzurro la colonna dei totali", "azzurro"), ("scrivi in rosso i valori negativi nella tabella", "rosso")):
    ver((colore_chiesto.chiesto(t) or {}).get("colore") == c, f"lo vuole: {t[:45]}", colore_chiesto.chiesto(t))
for t in ("Fammi un volantino con il titolo in rosso", "non colorare niente di giallo", "trovami le righe sbagliate", "metti la maglia rossa nel carrello", "la casa in collina di Rosa", "Ho messo la firma in blu sul contratto: va bene?", "senza evidenziare niente, dimmi chi manca", "", None,
          "scrivi a Rosa che passo domani", "metti in ordine il foglio", "fammi un disegno da colorare di verde"):
    ver(colore_chiesto.chiesto(t) is None, f"non lo vuole: {str(t)[:45]}", colore_chiesto.chiesto(t))
detta = pronti_fogli.per_il_pc({"che": "evidenzia", "quale": "Ferri", "color": "giallo"})
ver((detta["che"], detta["quale"], detta["colore"]) == ("colora", "Ferri", "giallo") and pronti_fogli.per_il_pc({"che": "colora", "quale": "riga 7"}, chiesto="evidenzia in verde la riga 7")["colore"] == "verde",
    "detto con altre parole", pronti_fogli.per_il_pc({"che": "evidenzia", "quale": "Ferri", "color": "giallo"}))
ver("colora" in str(next(t for t in strumenti_ai.TOOLS_SISTEMA if t["function"]["name"] == "pc_foglio")), "l'AI lo sa")
# ---- i codici
righe = [["Atletica"], ["Cognome", "Nome", "Sesso", "Data di nascita", "Codice fiscale"], *([a, b, s, f"{g:%Y-%m-%d} 00:00:00", c] for (a, b, s, g), c in zip(GENTE, CODICI))]
con, male, viste = codici_giusti.controlla(righe)
ver(viste == 9 and len(male) == 3 and "Ferri Tommaso" in male[0] and "il giorno di nascita e' il 12, nel codice c'e' 21" in male[0] and "Serra Marco" in male[1] and "sono MRC, nel codice c'e' LCU" in male[1] and "Fonti Irene" in male[2] and "quello di un maschio" in male[2]
    and all("il mese" not in x and "l'anno" not in x for x in male), "i tre sbagliati, e perché", male)
chiede = "dei codici fiscali non vanno d'accordo coi dati, mi trovi quali sono?"
ver("NON TORNANO 3" in codici_giusti.nota([("Tesserati", righe)], chiede) and not codici_giusti.nota([("T", righe)], "quanti sono?") and "tornano tutte" in codici_giusti.nota([("", [r for r in righe if r[0] not in ("Ferri", "Serra", "Fonti")])], chiede), "la nota per l'AI")
insieme = [["Nominativo", "C.F."], ["Ferri Tommaso", codice(*GENTE[2])], ["Tommaso Ferri", codice(*GENTE[2])], ["Galli Pietro", codice(*GENTE[2])], ["Nina D'Amico", codice(*GENTE[8])[:-1]], ["", ""]]
_, male, viste = codici_giusti.controlla(insieme)
ver(viste == 4 and len(male) == 2 and "Galli Pietro" in male[0] and "15 caratteri" in male[1], "cognome e nome insieme, in un ordine qualunque", male)
omocodia = codice(*GENTE[0])
omocodia = omocodia[:14] + dict(zip("0123456789", "LMNPQRSTUV"))[omocodia[14]]
ver(codici_giusti.fiscale(omocodia + codice_fiscale.controllo(omocodia), *GENTE[0]) == [], "l'omocodia è giusta", codici_giusti.fiscale(omocodia + codice_fiscale.controllo(omocodia), *GENTE[0]))
ditte = [["Ditta", "Partita IVA", "IBAN"], ["Alfa", "12345678903", "IT60X0542811101000000123456"], ["Beta", "12345678901", "IT60X0542811101000000123457"], ["Gamma", "IT 12345678903", ""], ["Delta", "1234567890", "IT60X05428111010000001234"]]
_, male, viste = codici_giusti.controlla(ditte)
ver(viste == 4 and len(male) == 2 and "partita IVA: la cifra finale" in male[0] and "IBAN: le due cifre" in male[0] and "10 cifre" in male[1] and "25 caratteri invece di 27" in male[1], "partite IVA e IBAN", male)
ver(codici_giusti.controlla([["Nome", "Telefono"], ["Ada", "333"]]) is None and codici_giusti.controlla([]) is None, "senza codici: niente")
scritto = "[Foglio: Soci]\nCognome | Nome | Codice fiscale\nFerri | Tommaso | " + codice(*GENTE[2]) + "\nGalli | (vuota) | " + codice(*GENTE[2]) + "\n"
ver("NON TORNANO 1" in codici_giusti.nota_dei_testi(chiede, {"a.xlsx": scritto}) and "Galli" in codici_giusti.nota_dei_testi(chiede, {"a.xlsx": scritto}), "dal testo di un foglio", codici_giusti.nota_dei_testi(chiede, {"a.xlsx": scritto}))
ver("NON TORNANO 1" in codici_giusti.nota_dei_testi("quali IBAN sono sbagliati?", {"a.csv": "Ditta;IBAN\nAlfa;IT60X0542811101000000123456\nBeta;IT60X0542811101000000123457\n", "b.docx": "Ciao, come va?"}), "da un CSV")
t0 = time.thread_time()
for brutto in ("| " * 400000, "Codice fiscale | Nome\n" + "x | y\n" * 100000, "Codice fiscale;" * 50000, "[Foglio: " * 100000):
    codici_giusti.nota_dei_testi(chiede, {"a": brutto})
colore_chiesto.chiesto("evidenzia in " * 3000), colore_chiesto.chiesto("metti " * 5000), colore_chiesto.chiesto("colora le righe di " * 900)
ver(time.thread_time() - t0 < 6, "testi enormi", time.thread_time() - t0)
# ---- una richiesta intera
pulita()
DOC.mkdir(parents=True, exist_ok=True)
(DOC / "tesserati 2027.xlsx").write_bytes(X)
CHIESTO = ("L'elenco è tesserati 2027, un Excel nei Documenti: dei codici fiscali non vanno d'accordo coi dati. Mi trovi quali sono e mi spieghi che cosa non torna? Le righe sbagliate colorale di giallo, ma non correggere niente, che prima devo chiedere alle famiglie.")
detto = "Le righe sbagliate sono tre: Ferri Tommaso, Serra Marco e Fonti Irene. Le ho colorate di giallo nel foglio."
r, volte = jack(CHIESTO, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/tesserati 2027.xlsx"]})], detto, [("pc_foglio", {"file": "Documenti/tesserati 2027.xlsx", "che": "colora", "colore": "giallo", "quale": ["Ferri Tommaso", "Serra Marco", "Fonti Irene"]})], detto)
ver("CODICI CONTROLLATI DA JACK" in str(volte) and "NON TORNANO 3" in str(volte), "l'AI riceve i codici già controllati", str(volte)[-1500:])
fatto = {int(k[1:]) for k in colorate((DOC / "tesserati 2027.xlsx").read_bytes()) if k not in prima}
ver(fatto == {6, 9, 11} and valori((DOC / "tesserati 2027.xlsx").read_bytes()) == valori(X), "detto fatto senza averlo fatto: Jack lo rimanda, e le colora", (fatto, r["reply"], str(volte)[-900:]))
ver("giallo" in r["reply"] and "Fonti" in r["reply"], "la risposta", r["reply"])
(DOC / "tesserati 2027.xlsx").write_bytes(X)
e = file_pc.esegui({"azione": "foglio", "file": ["Documenti/tesserati 2027.xlsx"], "che": "colora", "colore": "giallo", "quale": "Galli", "prova": True})
ver(e.get("ok") and "Colorare in" in e["testo"] and "sfondo giallo" in e["testo"] and (DOC / "tesserati 2027.xlsx").read_bytes() == X, "la domanda, prima di farlo", e)
e = file_pc.esegui({"azione": "foglio", "file": ["Documenti/tesserati 2027.xlsx"], "che": "colora", "colore": "giallo", "quale": "Galli"})
ver(e.get("ok") and len(colorate((DOC / "tesserati 2027.xlsx").read_bytes())) == len(prima) + 7, "fatto dal PC", e)
e = file_pc.esegui({"azione": "annulla"})
ver(e.get("ok") and colorate((DOC / "tesserati 2027.xlsx").read_bytes()) == prima, "si torna indietro", e)
fine()
