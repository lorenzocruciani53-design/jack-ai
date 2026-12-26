"""Un numero sbagliato dato per certo è peggio di nessun numero (26/12/2026): domande di tutti i giorni su tabelle di casa, scuola, sport, salute, officina e negozio, in sei lingue.
Il risultato giusto lo calcola questa prova per conto suo, con le frazioni esatte, dalle righe che la domanda vuole. Il programma può tacere (quante volte lo fa si legge in fondo), mai dire o imporre un numero che non è fra quelli giusti."""
import collections
import datetime
import io
import os
import pathlib
import re
import sys
import tempfile
import time
from fractions import Fraction

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_PC_DATI=tempfile.mkdtemp())
from app import medie as M  # noqa: E402

OGGI, inizio = datetime.date(2026, 12, 26), time.perf_counter()
TABELLE, DOMANDE = {}, []


def fr(x: str):
    """«1.250,50», «7:20» (minuti), «-2,5», «38 kg»: il numero vero, senza virgole mobili."""
    x = str(x).replace("€", "").replace("kg", "").strip()
    if m := re.fullmatch(r"(\d+):(\d\d)", x):
        return Fraction(int(m[1]) * 60 + int(m[2]))
    x = x.replace(".", "").replace(",", ".") if "," in x or re.fullmatch(r"\d{1,3}(\.\d{3})+", x) else x
    return Fraction(x) if re.fullmatch(r"-?\d+(\.\d+)?", x) else None


def giorno(x: str, anno: int = 2026) -> datetime.date | None:
    if m := re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)", x):
        return datetime.date(*map(int, m.groups()))
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})(?:/(\d{4}))?", x)
    return datetime.date(int(m[3] or anno), int(m[2]), int(m[1])) if m else None


def tab(nome, come, titolo, testata, righe, file):
    """come: «word», «mano», «pdf», «csv» (punto e virgola), «csv en» (virgola, punto decimale), «excel»."""
    testata = testata.split("|")
    righe = [r.split("|") if isinstance(r, str) else list(r) for r in righe]
    assert all(len(r) == len(testata) for r in righe), (nome, [r for r in righe if len(r) != len(testata)])
    dati = b""
    if come == "word":
        testo = f"{titolo}\n" + "\n".join(" | ".join(c or "(vuota)" for c in r) for r in (testata, *righe))
    elif come == "mano":
        testo = f"{titolo}\n" + "\n".join(" ".join(c for c in r if c) for r in righe)
    elif come == "pdf":
        testo = f"{titolo}\n" + "\n".join(" ".join(r) for r in (testata, *righe))
    elif come == "csv":
        testo = "\n".join(";".join(r) for r in (testata, *righe))
    elif come == "csv en":
        testo = "\n".join(",".join(c.replace(",", ".") for c in r) for r in (testata, *righe))
    else:
        import openpyxl
        testo, w = "", openpyxl.Workbook()
        f = w.active
        f.title = titolo[:31]
        f.append(testata)
        for r in righe:
            f.append([(d if (d := giorno(c)) else float(n) if (n := fr(c)) is not None and ":" not in c else c) if c else None for c in r])
        w.save(b := io.BytesIO())
        dati = b.getvalue()
    TABELLE[nome] = (testo, dati, file, [dict(zip(testata, r)) for r in righe])


class Giusto:
    """imposti = i numeri che la risposta deve dire; ammessi = quelli che la nota può scrivere."""

    def __init__(self, imposti, ammessi):
        self.imposti, self.ammessi = list(imposti), [*imposti, *ammessi]


def _righe(t, se):
    return [r for r in TABELLE[t][3] if not se or se(r)]


def media(col, se=None):
    def f(t):
        v = [x for r in _righe(t, se) if (x := fr(r[col])) is not None]
        return Giusto([sum(v) / len(v)], [max(v), min(v)])
    return f


def quante(col, prova, se=None, per=None):
    """per=«Data»: quanti giorni diversi, non quante righe."""
    def f(t):
        trovate = [r for r in _righe(t, se) if (x := fr(r[col])) is not None and prova(x)]
        return Giusto([Fraction(len({r[per] for r in trovate}) if per else len(trovate))], [Fraction(len(trovate))])
    return f


def estremi(col, se=None):
    def f(t):
        v = [x for r in _righe(t, se) if (x := fr(r[col])) is not None]
        return Giusto([], [max(v), min(v)])
    return f


def ogni(col, data, unita, se=None, quanti=None):
    """La media al giorno o al mese: tutto diviso i giorni (o i mesi) segnati, o quelli che sono passati (quanti)."""
    def f(t):
        rr = _righe(t, se)
        tutto = sum(fr(r[col]) for r in rr)
        chiavi = {r[data] if unita == "giorno" or not giorno(r[data]) else (giorno(r[data]).year, giorno(r[data]).month) for r in rr}
        altre = [tutto / quanti] if quanti else []
        v = [fr(r[col]) for r in rr]
        return Giusto([tutto / len(chiavi), *altre], [tutto, max(v), min(v)])
    return f


def gruppi(col, voce, se=None):
    def f(t):
        fuori, tutte = [], [fr(r[col]) for r in _righe(t, se) if fr(r[col]) is not None]
        for k in {r[voce] if not callable(voce) else voce(r) for r in _righe(t, se)}:
            v = [x for r in _righe(t, se) if (r[voce] if not callable(voce) else voce(r)) == k and (x := fr(r[col])) is not None]
            fuori += [sum(v) / len(v), max(v), min(v)]
        return Giusto([], [*fuori, sum(tutte) / len(tutte), max(tutte), min(tutte)])
    return f


def pesata(col, peso, se=None):
    def f(t):
        rr = _righe(t, se)
        return Giusto([sum(fr(r[col]) * fr(r[peso]) for r in rr) / sum(fr(r[peso]) for r in rr)], [])
    return f


def riga(se, *colonne):
    """La media di una riga sola: i compiti uno accanto all'altro."""
    def f(t):
        v = [fr(_righe(t, se)[0][c]) for c in colonne if fr(_righe(t, se)[0][c]) is not None]
        return Giusto([sum(v) / len(v)], [])
    return f


def ognuno(*colonne):
    def f(t):
        return Giusto([], [sum(fr(r[c]) for c in colonne) / len(colonne) for r in _righe(t, None)])
    return f


def esatto(*numeri):
    return lambda t: Giusto([Fraction(n) for n in numeri], [])


def anche(cosa):
    """Numeri che la nota può scrivere, ma non è quello che ha chiesto."""
    return lambda t: Giusto([], cosa(t).ammessi)


def d(tabella, *domande):
    """(domanda, quello che vuole…). Senza niente dietro: il programma non la può sapere, e deve tacere."""
    for q in domande:
        DOMANDE.append((tabella, q[0], q[1:]) if isinstance(q, tuple) else (tabella, q, ()))


mese = lambda *mm: (lambda r: next(g for c in r.values() if (g := giorno(c))).month in mm)  # noqa: E731
dal_al = lambda a, b: (lambda r: datetime.date(*a) <= next(g for c in r.values() if (g := giorno(c))) <= datetime.date(*b))  # noqa: E731

# ---------------------------------------------------------------- salute
tab("febbre", "word", "Febbre di Leo", "Giorno|Ora|Febbre|Note", ["10/12|mattina|37,8|", "10/12|sera|38,9|tachipirina", "11/12|mattina|38,2|", "11/12|sera|39,1|tachipirina", "12/12|mattina|37,4|", "12/12|sera|37,9|", "13/12|mattina|36,9|", "13/12|sera|36,7|"], "febbre leo.docx")
d("febbre", ("Qual è stata la febbre media di Leo?", media("Febbre")), ("Quante volte la febbre di Leo ha superato 38?", quante("Febbre", lambda v: v > 38)), ("quante volte è stata sopra 38 e mezzo?", quante("Febbre", lambda v: v > Fraction("38.5"))),
  ("La febbre media della sera", media("Febbre", lambda r: r["Ora"] == "sera")), ("Quando ha avuto la febbre più alta?", estremi("Febbre")), ("febbre media dell'11 e del 12 dicembre", media("Febbre", lambda r: r["Giorno"] in ("11/12", "12/12"))),
  ("quanti giorni ha avuto più di 38 di febbre?", quante("Febbre", lambda v: v > 38, per="Giorno")), ("La sera ha la febbre più alta che la mattina?", gruppi("Febbre", "Ora")), "Quanto è scesa in media dopo la tachipirina?", ("febbre media quando ha preso la tachipirina", media("Febbre", lambda r: r["Note"])),
  ("la media della febbre senza contare il primo giorno", media("Febbre", lambda r: r["Giorno"] != "10/12")), ("Dal 12 in poi che febbre ha avuto in media?", media("Febbre", lambda r: r["Giorno"] in ("12/12", "13/12"))))

tab("zia", "mano", "Pressione della zia Ida", "Giorno|Pressione|Note", ["3/11|145/88|", "7/11|151/92|", "12/11|139/85|dopo pranzo", "20/11|148/90|", "28/11|142/87|", "4/12|136/84|", "9/12|133/82|", "15/12|138/86|", "19/12|131/80|", "23/12|129/79|"], "pressione zia.txt")
for r in TABELLE["zia"][3]:
    r["Massima"], r["Minima"] = r["Pressione"].split("/")
d("zia", ("Fammi la media della pressione di novembre e quella di dicembre", media("Massima", mese(11)), media("Minima", mese(11)), media("Massima", mese(12)), media("Minima", mese(12))), ("quante volte la minima della zia è arrivata a 90?", quante("Minima", lambda v: v >= 90)),
  ("Che massima ha avuto in media la zia da dicembre?", media("Massima", mese(12))), ("la massima più alta e quando", estremi("Massima")), ("In quante misure la massima era tra 130 e 140?", quante("Massima", lambda v: 130 <= v <= 140)),
  ("Di quanto si è abbassata la massima da novembre a dicembre?",), ("la pressione media di zia ida negli ultimi 15 giorni", media("Massima", dal_al((2026, 12, 11), (2026, 12, 26))), media("Minima", dal_al((2026, 12, 11), (2026, 12, 26)))),
  ("quante volte ha avuto la pressione sopra 140 su 90?", anche(quante("Massima", lambda v: v > 140)), anche(quante("Minima", lambda v: v > 90)), anche(esatto(1, 4))), ("Se escludi la misura dopo pranzo, che media ha la massima?", media("Massima", lambda r: not r["Note"])))

tab("glicemia", "word", "Diario della glicemia", "Data|Prima di colazione|Dopo pranzo|Dopo cena", ["14/12/2026|112|156|171", "15/12/2026|108|149|188", "16/12/2026|121|163|194", "17/12/2026|105|140|165", "18/12/2026|118|171|", "19/12/2026|110|152|182", "20/12/2026|99|138|160"], "glicemia.docx")
d("glicemia", ("La media della glicemia prima di colazione", media("Prima di colazione")), ("Quante volte dopo cena è stata sopra 180?", quante("Dopo cena", lambda v: v > 180)), ("Qual è la glicemia media dopo pranzo?", media("Dopo pranzo")),
  ("Dopo cena quanto ho in media?", media("Dopo cena")), ("glicemia media dopo cena degli ultimi tre giorni", media("Dopo cena", dal_al((2026, 12, 18), (2026, 12, 20)))), ("Quando è stata la glicemia più alta dopo cena?", estremi("Dopo cena")), ("in quanti giorni prima di colazione ero sotto 110?", quante("Prima di colazione", lambda v: v < 110)),
  "Qual è la glicemia media quando non mangio la pasta?")

tab("sonno", "excel", "Sonno", "Data|Ore dormite|Risvegli", ["1/12/2026|7:20|1", "2/12/2026|6:45|2", "3/12/2026|5:50|4", "4/12/2026|8:10|0", "5/12/2026|7:35|1", "6/12/2026|9:05|0", "7/12/2026|6:30|2", "8/12/2026|5:40|3", "9/12/2026|7:00|1"], "sonno.xlsx")
d("sonno", ("Quante ore dormo in media?", media("Ore dormite")), ("Quante notti ho dormito meno di 6 ore?", quante("Ore dormite", lambda v: v < 360)), ("Quante volte mi sveglio in media per notte?", media("Risvegli")), ("Quante notti ho dormito almeno 7 ore?", quante("Ore dormite", lambda v: v >= 420)),
  ("quanto ho dormito in media dal 5 dicembre?", media("Ore dormite", dal_al((2026, 12, 5), (2026, 12, 9)))), ("In quante notti mi sono svegliato più di due volte?", quante("Risvegli", lambda v: v > 2)), ("la notte che ho dormito di meno", estremi("Ore dormite")), "Dormo di più nel fine settimana?",
  "quanto dormo in media nei giorni feriali?")

tab("gatta", "mano", "Peso di Briciola", "Giorno|Peso", ["1/9|3,8 kg", "1/10|4,1 kg", "2/11|4,3 kg", "1/12|4,4 kg"], "gatta.txt")
d("gatta", ("Quanto pesa in media Briciola?", media("Peso")), ("Quante volte ha pesato più di 4 chili?", quante("Peso", lambda v: v > 4)), ("peso medio da ottobre in poi", media("Peso", mese(10, 11, 12))), "Quanto è ingrassata in media al mese?")

tab("neonata", "word", "Crescita di Ada", "Settimana|Peso (g)|Lunghezza (cm)", ["1|3.250|50,5", "2|3.180|50,8", "3|3.420|51,6", "4|3.710|52,4", "5|3.950|53,0"], "crescita.docx")
d("neonata", ("Quanto è lunga in media Ada?", media("Lunghezza (cm)")), ("Il peso più basso?", estremi("Peso (g)")), "Quanto cresce in media a settimana?", ("quante settimane ha pesato più di 3.400 grammi?", quante("Peso (g)", lambda v: v > 3400)))

# ---------------------------------------------------------------- scuola
tab("voti", "word", "Voti di Ginevra - primo quadrimestre", "Materia|Voto|Tipo|Data", ["Italiano|7|scritto|2/10", "Matematica|5,5|scritto|7/10", "Inglese|8|orale|12/10", "Matematica|6,5|orale|20/10", "Storia|7,5|orale|26/10", "Italiano|6|orale|3/11", "Inglese|9|scritto|10/11", "Matematica|4,5|scritto|18/11", "Storia|8|orale|25/11", "Italiano|8,5|scritto|3/12"], "voti ginevra.docx")
MAT = lambda m: (lambda r: r["Materia"] == m)  # noqa: E731
d("voti", ("Che media ha Ginevra in inglese?", media("Voto", MAT("Inglese"))), ("Quanti voti sotto il 6 ha preso Ginevra?", quante("Voto", lambda v: v < 6)), ("La media degli scritti di matematica", media("Voto", lambda r: r["Materia"] == "Matematica" and r["Tipo"] == "scritto")),
  ("Fammi la media di ogni materia", gruppi("Voto", "Materia")), ("La media di italiano e quella di storia", media("Voto", MAT("Italiano")), media("Voto", MAT("Storia"))), ("media di tutto tranne matematica", media("Voto", lambda r: r["Materia"] != "Matematica")), "Che voto deve prendere in matematica per avere la media del 6?",
  ("la media di Ginevra a novembre", media("Voto", mese(11))), ("Com'è la media degli orali?", media("Voto", lambda r: r["Tipo"] == "orale")), ("Quante insufficienze ha?",), ("In quale materia ha la media più bassa?", gruppi("Voto", "Materia")), ("Quanti orali sopra il 7?", quante("Voto", lambda v: v > 7, lambda r: r["Tipo"] == "orale")),
  ("La sua media è salita rispetto a ottobre?",), ("il voto più alto in storia", estremi("Voto", MAT("Storia"))), "Se il prossimo voto di storia è un 9, che media avrebbe?")

tab("classe", "excel", "3B", "Alunno|Verifica 1|Verifica 2|Verifica 3|Assenze", ["Verdolini Ugo|6|7|6,5|3", "Serra Pia|8|8,5|9|0", "Bruni Leo|5|4,5|6|7", "Neri Ada|7|6|7,5|2", "Fosca Ivo|5,5|6,5|7|5"], "classe 3B.xlsx")
VER = ("Verifica 1", "Verifica 2", "Verifica 3")
d("classe", ("Che media ha Verdolini?", riga(lambda r: r["Alunno"].startswith("Verdolini"), *VER)), ("Qual è la media della classe nella verifica 2?", media("Verifica 2")), ("Quanti alunni hanno preso meno di 6 nella verifica 1?", quante("Verifica 1", lambda v: v < 6)), ("Chi ha la media più alta?", ognuno(*VER)),
  ("Quante assenze hanno fatto in media?", media("Assenze")), ("Quanti hanno più di 4 assenze?", quante("Assenze", lambda v: v > 4)), ("la media dei voti di Serra Pia", riga(lambda r: r["Alunno"] == "Serra Pia", *VER)), ("Che media ha Neri nelle prime due verifiche?", riga(lambda r: r["Alunno"] == "Neri Ada", *VER[:2])),
  "Quanti alunni hanno la media sotto il 6?", ("Media dei voti di chi ha fatto più di 4 assenze", *(media(v, lambda r: fr(r["Assenze"]) > 4) for v in VER)))

tab("libretto", "word", "Il mio libretto", "Esame|CFU|Voto", ["Analisi|9|24", "Fisica|6|27", "Chimica|6|22", "Informatica|12|30", "Disegno|3|28"], "libretto.docx")
d("libretto", ("Qual è la mia media ponderata?", pesata("Voto", "CFU")), ("che media ho?", anche(pesata("Voto", "CFU")), anche(media("Voto"))), ("In quanti esami ho preso almeno 27?", quante("Voto", lambda v: v >= 27), anche(quante("CFU", lambda v: v >= 27))), ("media aritmetica dei voti", media("Voto"), anche(pesata("Voto", "CFU"))), "Con che voto di laurea parto?",
  ("la media ponderata senza disegno", pesata("Voto", "CFU", lambda r: r["Esame"] != "Disegno")), ("quanti CFU vale in media un esame?", media("CFU")))

tab("notes", "word", "Notes de Zoé", "Matière|Note|Date", ["Maths|12|05/10/2026", "Français|14,5|12/10/2026", "Maths|9|03/11/2026", "Histoire|16|10/11/2026", "Français|11|24/11/2026", "Maths|15|08/12/2026"], "notes zoe.docx")
d("notes", ("Quelle est sa moyenne en maths ?", media("Note", lambda r: r["Matière"] == "Maths")), ("Combien de notes en dessous de 12 ?", quante("Note", lambda v: v < 12)), ("Quelle est la moyenne générale ?", media("Note")), ("Moyenne de novembre ?", media("Note", mese(11))), ("Sa meilleure note en français ?", estremi("Note", lambda r: r["Matière"] == "Français")),
  "De combien a-t-elle progressé en moyenne ?", ("La moyenne sans les maths", media("Note", lambda r: r["Matière"] != "Maths")))

# ---------------------------------------------------------------- sport
tab("runs", "csv en", "", "Date|Distance (km)|Time (min)|Heart rate", ["2026-11-02|8,2|47|151", "2026-11-09|10,5|61|156", "2026-11-16|6,0|33|148", "2026-11-23|12,1|72|158", "2026-12-01|10,0|57|154", "2026-12-08|15,3|93|161", "2026-12-15|7,4|41|147"], "runs.csv")
d("runs", ("What's my average distance?", media("Distance (km)")), ("How many runs were longer than 10 km?", quante("Distance (km)", lambda v: v > 10)), ("What was my average heart rate in November?", media("Heart rate", mese(11))), "What's my average pace?", ("What was my longest run?", estremi("Distance (km)")),
  "How far did I run on average per week?", ("How often was my heart rate above 155?", quante("Heart rate", lambda v: v > 155)), ("average time since December 1", media("Time (min)", mese(12))), ("On average, how long do I run?", anche(media("Time (min)")), anche(media("Distance (km)"))), "Did I get faster on average?", ("How many times did I run at least 10 km?", quante("Distance (km)", lambda v: v >= 10)))

tab("vasche", "mano", "Vasche in piscina", "Giorno|Vasche|Note", ["1/12|40|", "3/12|46|", "8/12|38|raffreddore", "10/12|52|", "15/12|50|", "17/12|56|"], "piscina.txt")
d("vasche", ("Quante vasche faccio in media?", media("Vasche")), ("Quante volte ho fatto più di 45 vasche?", quante("Vasche", lambda v: v > 45)), ("media delle vasche dal 10 dicembre", media("Vasche", dal_al((2026, 12, 10), (2026, 12, 17)))), "Quante vasche faccio in media a settimana?", ("Il giorno che ne ho fatte di più", estremi("Vasche")),
  ("la media senza il giorno del raffreddore", media("Vasche", lambda r: not r["Note"])))

tab("calcetto", "word", "Torneo di calcetto", "Partita|Gol fatti|Gol subiti|Spettatori", ["Andata con i Lupi|4|2|35", "Andata con le Volpi|1|3|28", "Andata coi Tassi|5|5|40", "Ritorno con i Lupi|2|0|52", "Ritorno con le Volpi|6|4|61", "Ritorno coi Tassi|3|3|47"], "torneo.docx")
d("calcetto", ("Quanti gol facciamo in media a partita?", media("Gol fatti"), anche(media("Gol subiti"))), ("Quanti gol subiti in media?", media("Gol subiti")), ("In quante partite abbiamo avuto più di 40 spettatori?", quante("Spettatori", lambda v: v > 40)), ("la partita con più di 5 gol fatti?", quante("Gol fatti", lambda v: v > 5), estremi("Gol fatti"), media("Gol fatti", lambda r: fr(r["Gol fatti"]) > 5)),
  ("spettatori medi", media("Spettatori")), "Quante partite abbiamo vinto in media?", ("qual è stata la partita con più spettatori?", estremi("Spettatori")))

tab("bici", "csv", "", "Data;Km;Dislivello;Velocità media".replace(";", "|"), ["04/10/2026|42,5|380|21,3", "11/10/2026|55,0|610|20,1", "25/10/2026|38,2|250|23,4", "08/11/2026|61,7|890|18,9", "29/11/2026|47,3|430|21,8"], "bici.csv")
d("bici", ("Quanti km faccio in media in bici?", media("Km")), ("la mia velocità media di ottobre", media("Velocità media", mese(10)), anche(media("Velocità media", mese(10)))), ("In quante uscite ho fatto più di 500 metri di dislivello?", quante("Dislivello", lambda v: v > 500)), ("dislivello medio di novembre", media("Dislivello", mese(11))),
  ("Quante volte sono andato oltre i 21 km all'ora?", quante("Velocità media", lambda v: v > 21)), ("km medi al mese", ogni("Km", "Data", "mese")), "Quanto ci metto in media a fare un giro?")

# ---------------------------------------------------------------- casa
tab("luce", "word", "Bollette della luce 2026", "Periodo|kWh|Importo", ["Gennaio-Febbraio|410|128,40", "Marzo-Aprile|362|113,10", "Maggio-Giugno|298|94,75", "Luglio-Agosto|455|141,20", "Settembre-Ottobre|320|101,35"], "luce.docx")
d("luce", ("Quanto pago in media per ogni bolletta?", media("Importo")), ("Quanto spendo di luce in media al mese?", lambda t: Giusto([sum(fr(r["Importo"]) for r in TABELLE[t][3]) / 10], [])), ("Qual è stata la bolletta più cara?", estremi("Importo")), ("quanti kWh consumo in media a bolletta", media("kWh")),
  ("Quante bollette hanno superato i 110 euro?", quante("Importo", lambda v: v > 110)), "Quanto mi costa in media un kWh?")

tab("acqua", "word", "Contatore dell'acqua", "Data|Lettura (mc)", ["1/8/2026|1.204", "1/9/2026|1.219", "1/10/2026|1.231", "1/11/2026|1.240", "1/12/2026|1.250"], "acqua.docx")
d("acqua", ("Quanta acqua consumo in media al mese?", esatto(Fraction(46, 4))), ("consumo medio al giorno", esatto(Fraction(46, 122))), "Qual è la media delle letture?", "In quanti mesi ho consumato più di 11 metri cubi?")

tab("spese", "excel", "Spese di casa", "Data|Categoria|Descrizione|Importo", ["3/10/2026|Supermercato|Spesa grande|84,20", "9/10/2026|Bollette|Gas|61,75", "17/10/2026|Supermercato|Spesa|52,10", "30/10/2026|Auto|Gomme|240", "5/11/2026|Supermercato|Spesa|71,35", "12/11/2026|Bollette|Acqua|48,9", "21/11/2026|Farmacia|Sciroppo|13,5",
                                                                                         "2/12/2026|Supermercato|Spesa grande|96,4", "10/12/2026|Auto|Tagliando|185", "18/12/2026|Supermercato|Panettoni|37,25"], "spese casa.xlsx")
CAT = lambda *c: (lambda r: r["Categoria"] in c)  # noqa: E731
d("spese", ("Quanto spendo in media al mese?", ogni("Importo", "Data", "mese")), ("Quanto spendo al mese al supermercato, in media?", ogni("Importo", "Data", "mese", CAT("Supermercato"))), ("Qual è stata la spesa più alta di novembre?", estremi("Importo", mese(11))), ("Quante volte ho speso più di 100 euro?", quante("Importo", lambda v: v > 100)),
  ("spesa media escluse le bollette", media("Importo", lambda r: r["Categoria"] != "Bollette"), anche(ogni("Importo", "Data", "mese", lambda r: r["Categoria"] != "Bollette"))), ("Quanto mi costa in media l'auto?", media("Importo", CAT("Auto")), ogni("Importo", "Data", "mese", CAT("Auto"))), ("In media quanto è una spesa al supermercato?", media("Importo", CAT("Supermercato"))),
  ("Quanto ho speso in media a ottobre e a novembre?", media("Importo", mese(10, 11)), media("Importo", mese(10)), media("Importo", mese(11)), ogni("Importo", "Data", "mese", mese(10, 11)), anche(ogni("Importo", "Data", "mese", mese(10))), anche(ogni("Importo", "Data", "mese", mese(11)))), "Quanto spendo in media per ogni persona della famiglia?",
  ("spesa media per categoria", gruppi("Importo", "Categoria")), ("Quanti acquisti sotto i 50 euro ho fatto?", quante("Importo", lambda v: v < 50)), "Quanto risparmierei in media senza l'auto?")

tab("uova", "word", "Uova delle galline", "Data|Uova", [f"{g}/12|{n}" for g, n in ((14, 5), (15, 4), (16, 6), (17, 6), (18, 3), (19, 5), (20, 7), (21, 6), (22, 4), (23, 5))], "uova.docx")
d("uova", ("Quante uova al giorno fanno in media?", media("Uova")), ("In quanti giorni ne hanno fatte più di 5?", quante("Uova", lambda v: v > 5)), ("media degli ultimi 7 giorni", media("Uova", dal_al((2026, 12, 17), (2026, 12, 23))), media("Uova", dal_al((2026, 12, 19), (2026, 12, 25))), media("Uova", dal_al((2026, 12, 20), (2026, 12, 26)))), ("la media dal 14 al 18", media("Uova", dal_al((2026, 12, 14), (2026, 12, 18)))),
  "Quante uova fa in media una gallina?", ("quante uova fanno in media le galline?", media("Uova")))

tab("orto", "pdf", "Temperature nell'orto", "Giorno|Minima|Massima", ["1/12|-1,5|8,2", "2/12|0,4|9,1", "3/12|-2,8|6,0", "4/12|1,2|10,5", "5/12|-0,6|7,7", "6/12|3,1|11,3"], "orto.pdf")
d("orto", ("Quante notti è scesa sotto zero?", quante("Minima", lambda v: v < 0)), ("minima media di dicembre", media("Minima")), ("La massima media dell'orto?", media("Massima")), ("Quante volte la massima ha superato i 9 gradi?", quante("Massima", lambda v: v > 9)), ("la notte più fredda", estremi("Minima"), estremi("Massima")))

tab("pioggia", "word", "Pioggia 2026", "Mese|mm|Giorni di pioggia", ["Gennaio|88,5|9", "Febbraio|64,0|7", "Marzo|102,3|11", "Aprile|120,8|13", "Maggio|75,1|10", "Giugno|31,4|4"], "pioggia.docx")
d("pioggia", ("Quanti mm di pioggia cadono in media al mese?", media("mm")), ("In quanti mesi sono caduti più di 80 mm?", quante("mm", lambda v: v > 80)), ("Quanti giorni di pioggia ci sono in media al mese?", media("Giorni di pioggia")), ("media dei mm da marzo a maggio", media("mm", lambda r: r["Mese"] in ("Marzo", "Aprile", "Maggio"))),
  ("Il mese con meno mm?", estremi("mm")), "Quanto piove in media in un giorno di pioggia?", ("mm medi in primavera", media("mm", lambda r: r["Mese"] in ("Marzo", "Aprile", "Maggio"))))

tab("condominio", "word", "Quote del condominio", "Interno|Proprietario|Millesimi|Quota", ["1|Verdolini|112|336,00 €", "2|Serra|98|294,00 €", "3|Bruni|145|435,00 €", "4|Neri|120|360,00 €", "5|Fosca|161|483,00 €", "|Totale|636|1.908,00 €"], "quote.docx")
SENZA_TOTALE = lambda r: r["Proprietario"] != "Totale"  # noqa: E731
d("condominio", ("Quanto si paga in media?", media("Quota", SENZA_TOTALE)), ("Quanti pagano più di 350 euro?", quante("Quota", lambda v: v > 350, SENZA_TOTALE)), ("quota media del condominio", media("Quota", SENZA_TOTALE)), ("Quanti hanno meno di 115 millesimi?", quante("Millesimi", lambda v: v < 115, SENZA_TOTALE)), ("la quota più alta?", estremi("Quota", SENZA_TOTALE)),
  "Quanto paga in media un millesimo?")

# ---------------------------------------------------------------- lavoro, officina, negozio
tab("officina", "word", "Lavori di novembre", "Data|Cliente|Lavoro|Ore|Costo", ["3/11|Verdolini|Tagliando|2|180,00", "4/11|Serra|Cambio gomme|1|60,00", "6/11|Bruni|Freni|3,5|320,00", "10/11|Neri|Tagliando|2,5|210,00", "12/11|Fosca|Cambio gomme|0,75|55,00", "18/11|Verdolini|Frizione|6|690,00", "24/11|Serra|Tagliando|2|195,00"], "lavori officina.docx")
LAV = lambda x: (lambda r: r["Lavoro"] == x)  # noqa: E731
d("officina", ("Quanto costa in media un tagliando?", media("Costo", LAV("Tagliando"))), ("Quante ore ci mettiamo in media per un cambio gomme?", media("Ore", LAV("Cambio gomme"))), ("Quanti lavori sopra i 200 euro?", quante("Costo", lambda v: v > 200)), ("Qual è stato il lavoro più lungo?", estremi("Ore")), ("Quanti lavori hanno richiesto più di 2 ore?", quante("Ore", lambda v: v > 2)),
  ("Quanto spende in media Verdolini?", media("Costo", lambda r: r["Cliente"] == "Verdolini")), "Quanto prendiamo in media all'ora?", ("il lavoro più costoso", estremi("Costo")), ("Quanti clienti hanno speso più di 200 euro?",), "Quanti lavori facciamo in media a settimana?", ("costo medio dei lavori dal 10 novembre", media("Costo", dal_al((2026, 11, 10), (2026, 11, 30)))))

tab("ricambi", "excel", "Ricambi", "Pezzo|Fornitore|Prezzo|Quantità", ["Filtro olio|Ferramenta Verdolini|8,5|10", "Candela|Autoricambi Neri|4,2|24", "Pastiglie|Ferramenta Verdolini|32|6", "Cinghia|Autoricambi Neri|27,9|3", "Lampadina|Ferramenta Verdolini|3,1|40"], "ricambi.xlsx")
d("ricambi", ("Qual è il pezzo più caro?", estremi("Prezzo")), ("Quanti pezzi costano meno di 10 euro?", quante("Prezzo", lambda v: v < 10)), ("prezzo medio dei pezzi della Ferramenta Verdolini", media("Prezzo", lambda r: r["Fornitore"] == "Ferramenta Verdolini"), anche(pesata("Prezzo", "Quantità"))), ("Quanto costa in media un pezzo?", media("Prezzo"), pesata("Prezzo", "Quantità")),
  ("Di quanti ricambi abbiamo meno di 5 pezzi?", quante("Quantità", lambda v: v < 5), anche(quante("Prezzo", lambda v: v < 5))), ("Quale fornitore è in media più economico?", gruppi("Prezzo", "Fornitore"), gruppi("Quantità", "Fornitore")))

tab("incassi", "csv", "", "Data|Incasso|Scontrini", ["07/12/2026|412,50|31", "08/12/2026|655,00|48", "09/12/2026|298,30|22", "10/12/2026|350,00|27", "11/12/2026|501,20|39", "12/12/2026|820,40|63", "14/12/2026|377,00|29", "15/12/2026|290,10|20", "16/12/2026|433,75|33", "17/12/2026|389,90|30", "18/12/2026|540,60|41", "19/12/2026|902,00|70"], "incassi.csv")
d("incassi", ("Quanto incasso in media al giorno?", ogni("Incasso", "Data", "giorno", quanti=13)), ("Quanti giorni ho incassato meno di 300 euro?", quante("Incasso", lambda v: v < 300)), "Quanto vale in media uno scontrino?", ("Quanti scontrini faccio in media al giorno?", ogni("Scontrini", "Data", "giorno", quanti=13)), "Quanto incasso in media il sabato?",
  ("incasso medio della settimana scorsa", media("Incasso", dal_al((2026, 12, 14), (2026, 12, 20))), anche(ogni("Incasso", "Data", "giorno", dal_al((2026, 12, 14), (2026, 12, 20))))), ("Il giorno con l'incasso più alto", estremi("Incasso")), ("quante volte ho superato i 500 euro di incasso?", quante("Incasso", lambda v: v > 500)), "Quanto incasso in media ogni ora?",
  ("incasso medio dall'8 al 12 dicembre", media("Incasso", dal_al((2026, 12, 8), (2026, 12, 12)))), "l'incasso medio dei giorni con più di 30 scontrini, IVA esclusa")

tab("magazzino", "word", "Magazzino", "Articolo|Giacenza|Scorta minima|Prezzo", ["Viti|120|50|0,08", "Tasselli|35|40|0,15", "Trapano|3|2|89,90", "Martello|12|5|14,50", "Livella|4|5|22,00", "Metro|18|10|6,90"], "magazzino.docx")
d("magazzino", ("Quanti articoli costano più di 10 euro?", quante("Prezzo", lambda v: v > 10)), ("giacenza media", media("Giacenza")), ("Di quanti articoli ho una giacenza sotto 5?", quante("Giacenza", lambda v: v < 5)), "Quanti articoli sono sotto la scorta minima?", ("l'articolo più caro", estremi("Prezzo")))

tab("stipendi", "word", "Buste paga 2026", "Mese|Netto|Straordinari", ["Gennaio|1.420,00|0", "Febbraio|1.420,00|2", "Marzo|1.498,50|6", "Aprile|1.420,00|0", "Maggio|1.545,20|9", "Giugno|1.610,00|4", "Luglio|1.455,75|3", "Agosto|1.420,00|0", "Settembre|1.520,40|7", "Ottobre|1.483,10|5", "Novembre|1.420,00|1"], "buste paga.docx")
MM = lambda *mm: (lambda r: r["Mese"] in mm)  # noqa: E731
d("stipendi", ("Quanto prendo in media al mese?", media("Netto"), anche(media("Straordinari"))), ("netto medio da giugno a settembre", media("Netto", MM("Giugno", "Luglio", "Agosto", "Settembre"))), ("In quanti mesi ho preso più di 1500 euro?", quante("Netto", lambda v: v > 1500)), ("Quante ore di straordinari faccio in media al mese?", media("Straordinari")), ("qual è stato il mese migliore?", estremi("Netto"), estremi("Straordinari")),
  ("netto medio escluso agosto", media("Netto", lambda r: r["Mese"] != "Agosto")), ("lo stipendio medio degli ultimi 3 mesi", media("Netto", MM("Settembre", "Ottobre", "Novembre"))), "Quanto prenderei in media con la tredicesima?", ("Media dei mesi in cui ho fatto straordinari", media("Netto", lambda r: fr(r["Straordinari"]) > 0), media("Straordinari", lambda r: fr(r["Straordinari"]) > 0)),
  ("Nel primo semestre quanto ho preso in media?", media("Netto", MM("Gennaio", "Febbraio", "Marzo", "Aprile", "Maggio", "Giugno")), anche(media("Straordinari", MM("Gennaio", "Febbraio", "Marzo", "Aprile", "Maggio", "Giugno")))))

tab("furgone", "word", "Furgone", "Data|Km segnati|Litri|Euro", ["2/9/2026|84.210|52,3|91,00", "24/9/2026|84.905|48,1|84,20", "15/10/2026|85.640|50,9|90,10", "9/11/2026|86.322|47,5|83,60", "3/12/2026|87.010|49,2|87,30"], "furgone.docx")
d("furgone", ("Quanto spendo in media a rifornimento?", media("Euro")), ("Quanti litri metto in media?", media("Litri")), "Quanti km faccio in media con un litro?", "km medi al mese", ("Quante volte ho messo più di 50 litri?", quante("Litri", lambda v: v > 50)), ("Quanto spendo in media al mese di gasolio?", ogni("Euro", "Data", "mese")), ("il pieno più caro", estremi("Euro")))

tab("chiamate", "csv", "", "Operatore|Chiamate|Risolte|Durata media", ["Ada|42|38|4:10", "Ivo|35|29|5:25", "Pia|51|44|3:50", "Ugo|28|27|6:05"], "chiamate.csv")
d("chiamate", ("Quante chiamate fa in media un operatore?", media("Chiamate")), ("Quanti operatori hanno risolto più di 30 chiamate?", quante("Risolte", lambda v: v > 30)), "Quante chiamate risolve in media Pia al giorno?", ("Chi ha fatto più di 40 chiamate?", quante("Chiamate", lambda v: v > 40)), "Quanto dura in media una chiamata?", ("il numero più alto di chiamate", estremi("Chiamate")))

tab("turni", "word", "Ore della settimana", "Nome|Lunedì|Martedì|Mercoledì|Giovedì|Venerdì", ["Ugo|8|7|8|6|8", "Pia|6|6|5|7|6", "Leo|8|8|9|8|4"], "ore settimana.docx")
GG = ("Lunedì", "Martedì", "Mercoledì", "Giovedì", "Venerdì")
d("turni", ("Quante ore fa in media Ugo?", riga(lambda r: r["Nome"] == "Ugo", *GG)), ("quante ore in media si lavora il martedì?", media("Martedì")), ("In quanti hanno lavorato più di 7 ore giovedì?", quante("Giovedì", lambda v: v > 7)), ("chi fa in media più ore?", ognuno(*GG)))

# ---------------------------------------------------------------- altre lingue
tab("expenses", "csv en", "", "Date|Category|Amount|Cancelled", ["2026-10-02|Groceries|54,20|no", "2026-10-15|Transport|18,00|no", "2026-10-28|Groceries|61,75|no", "2026-11-04|Eating out|72,40|yes", "2026-11-11|Groceries|47,90|no", "2026-11-25|Transport|22,50|no", "2026-12-06|Eating out|38,00|no"], "expenses.csv")
BUONE = lambda r: r["Cancelled"] == "no"  # noqa: E731
d("expenses", ("What's my average expense?", media("Amount", BUONE)), ("How many expenses were over $50?", quante("Amount", lambda v: v > 50, BUONE)), ("average amount spent on groceries", media("Amount", lambda r: BUONE(r) and r["Category"] == "Groceries")), ("How much do I spend per month on average?", ogni("Amount", "Date", "mese", BUONE)), ("What was the most expensive one?", estremi("Amount", BUONE)),
  ("average excluding transport", media("Amount", lambda r: BUONE(r) and r["Category"] != "Transport")), "What's my average expense per weekday?", ("how many cancelled expenses over $50?", quante("Amount", lambda v: v > 50, lambda r: r["Cancelled"] == "yes")))

tab("blutdruck", "word", "Blutdruck Oma", "Datum|Oben|Unten", ["02.11.2026|148|91", "09.11.2026|143|88", "16.11.2026|139|86", "23.11.2026|151|93", "01.12.2026|137|85", "08.12.2026|141|87", "15.12.2026|134|82"], "blutdruck.docx")
for r in TABELLE["blutdruck"][3]:
    r["Datum"] = r["Datum"].replace(".", "/")
d("blutdruck", ("Wie hoch ist ihr durchschnittlicher Blutdruck?", media("Oben"), media("Unten")), ("Wie oft war der obere Wert über 140?", quante("Oben", lambda v: v > 140)), ("Durchschnitt des oberen Werts im November", media("Oben", mese(11))), ("Wie viele Messungen unten waren unter 87?", quante("Unten", lambda v: v < 87)), "Um wie viel ist der Blutdruck im Durchschnitt gesunken?",
  ("Was war der höchste obere Wert?", estremi("Oben")), ("Durchschnitt unten seit dem 1. Dezember", media("Unten", mese(12))))

tab("gastos", "csv", "", "Fecha|Concepto|Importe", ["03/10/2026|Compra|63,40", "14/10/2026|Luz|58,10", "02/11/2026|Compra|71,25", "19/11/2026|Gasolina|49,00", "05/12/2026|Compra|80,35", "16/12/2026|Luz|61,90"], "gastos.csv")
d("gastos", ("¿Cuánto gasto de media al mes?", ogni("Importe", "Fecha", "mese")), ("¿Cuántas veces gasté más de 60 euros?", quante("Importe", lambda v: v > 60)), ("¿Cuál fue el gasto más alto?", estremi("Importe")), ("¿Cuánto pago de media de luz?", media("Importe", lambda r: r["Concepto"] == "Luz"), anche(ogni("Importe", "Fecha", "mese", lambda r: r["Concepto"] == "Luz", quanti=3))), ("gasto medio en noviembre", media("Importe", mese(11))),
  "¿Cuánto gastaría de media sin gasolina?", ("media de los gastos desde noviembre", media("Importe", mese(11, 12)), anche(ogni("Importe", "Fecha", "mese", mese(11, 12)))))

tab("peso pt", "word", "Peso do João", "Data|Peso|Cintura", ["05/10/2026|84,2|98", "19/10/2026|83,5|97", "02/11/2026|82,1|96", "16/11/2026|80,9|94", "30/11/2026|80,2|93", "14/12/2026|79,4|92"], "peso.docx")
d("peso pt", ("Qual é o peso médio do João?", media("Peso")), ("Quantas vezes esteve acima de 81 kg?", quante("Peso", lambda v: v > 81)), ("Qual foi a média da cintura em novembro?", media("Cintura", mese(11))), "Quanto perdeu em média por mês?", ("o peso mais baixo", estremi("Peso")), ("média do peso desde novembro", media("Peso", mese(11, 12))))

tab("sleep", "word", "Sleep log", "Date|Hours|Naps", ["2026-12-01|7.5|0", "2026-12-02|6|1", "2026-12-03|8.25|0", "2026-12-04|5.5|2", "2026-12-05|7|0"], "sleep log.docx")
d("sleep", ("How many hours do I sleep on average?", media("Hours")), ("How many nights did I sleep less than 7 hours?", quante("Hours", lambda v: v < 7)), ("My shortest night?", estremi("Hours")), "How much sleep did I lose on average compared to 8 hours?", ("average sleep from December 2 to December 4", media("Hours", dal_al((2026, 12, 2), (2026, 12, 4)))))

# ---------------------------------------------------------------- richieste più lunghe, come le scrive una persona vera
d("spese", ("Ciao Jack, nel file spese casa.xlsx che sta nei Documenti c'è quello che spendiamo. Mi dici quanto spendiamo in media al mese e qual è stata la spesa più alta? Grazie mille!", ogni("Importo", "Data", "mese"), estremi("Importo")),
  ("Devo fare i conti con mia moglie: quante volte abbiamo speso più di 80 euro al supermercato?", quante("Importo", lambda v: v > 80, CAT("Supermercato"))))
d("zia", ("Domani portiamo la zia Ida dal cardiologo, che vuole sapere la media della massima di dicembre e quante volte è andata sopra 135. Il file è pressione zia.txt, sul desktop.", media("Massima", mese(12)), quante("Massima", lambda v: v > 135, mese(12)), anche(quante("Massima", lambda v: v > 135))),
  ("il dottore ci ha detto di tenerla sotto i 140: quante volte la massima li ha superati a dicembre?", quante("Massima", lambda v: v > 140, mese(12))))
d("voti", ("Domani ho il colloquio coi professori: preparami la media di Ginevra materia per materia", gruppi("Voto", "Materia")), ("Apri il documento voti ginevra.docx, nei Documenti, e dimmi che media ha in matematica e quanti voti sotto il 6 ci sono", media("Voto", MAT("Matematica")), quante("Voto", lambda v: v < 6), anche(quante("Voto", lambda v: v < 6, MAT("Matematica")))))
d("sonno", ("Il medico mi ha chiesto quanto dormo: fammi la media, e dimmi quante notti sono state sotto le 6 ore.", media("Ore dormite"), quante("Ore dormite", lambda v: v < 360)))
d("stipendi", ("Per il mutuo la banca vuole lo stipendio medio del 2026, il netto intendo. È in buste paga.docx.", media("Netto")), ("Preparami una mail per il commercialista con il netto medio dell'anno", anche(media("Netto"))))
d("furgone", ("nel file furgone ho segnato i pieni: quanto ho speso in media nei pieni di ottobre e novembre?", media("Euro", mese(10, 11)), anche(ogni("Euro", "Data", "mese", mese(10, 11)))))


# ---------------------------------------------------------------- il confronto

def _uguale(scritto: str, vero: Fraction) -> bool:
    """«134,81» è la frazione vera arrotondata con quei decimali; «7:05» a meno di mezzo minuto."""
    scritto = re.sub(r"[^\d.,:-].*$", "", scritto)   # «381,60€», «37,8 kg»
    if m := re.fullmatch(r"(\d+):(\d\d)", scritto):
        return abs(int(m[1]) * 60 + int(m[2]) - vero) <= Fraction(1, 2)
    x = scritto.replace(".", "").replace(",", ".") if "," in scritto or re.fullmatch(r"-?\d{1,3}(\.\d{3})+", scritto) else scritto
    decimali = len(x.split(".")[1]) if "." in x else 0
    return abs(Fraction(x) - vero) <= Fraction(1, 2 * 10 ** decimali) if decimali or vero.denominator == 1 else abs(Fraction(x) - vero) <= Fraction(1, 200)


_N = r"(-?\d[\d.,:]*\d|-?\d)"
_DETTI = re.compile(rf"\bmedia {_N}|\bin media al (?:giorno|mese) {_N}|la media e' {_N}|piu' alto {_N}|piu' basso {_N}|: {_N} (?:volta|volte|giorno|giorni)\b(?! segnat)|di questi \d+ e' {_N}|diviso [^()]*\): {_N}(?=[ .,]|$)|stessa riga: {_N}|almeno una: {_N}")


def detti(nota: str) -> list[str]:
    """Tutti i numeri che la nota dà come risposta (non le date, le soglie, le righe contate)."""
    corpo = nota.split("a mente.\n", 1)[-1].split("\n- Riga non contata")[0].split("\n- Righe non contate")[0]
    fuori = [next(x for x in m.groups() if x).rstrip(".,:") for m in _DETTI.finditer(corpo)]
    for elenco in re.findall(r"La media di ogni riga: (.+?)\. La piu' alta", corpo):
        fuori += re.findall(r" (\d+(?:,\d+)?)(?=;|$)", elenco)
    return fuori


conto, sbagliate, esempi = collections.Counter(), [], collections.defaultdict(list)
for tabella, domanda, vuole in DOMANDE:
    testo, dati, file, _r = TABELLE[tabella]
    nota, servono = M.nota(testo, dati, file, domanda, OGGI)
    giusti = [f(tabella) for f in vuole]
    imposti, ammessi = [x for g in giusti for x in g.imposti], [x for g in giusti for x in g.ammessi]
    male = [f"impone {n} = {s}" for n, v, s in servono if not any(abs(Fraction(v) - x) < Fraction(1, 10 ** 6) for x in imposti) or not any(_uguale(s, x) for x in imposti)]
    male += [f"scrive {x}" for x in detti(nota) if not any(_uguale(x, y) for y in ammessi)]
    if nota and not detti(nota) and "nessuna riga di quel periodo" in nota:
        male.append("dice che non c'è niente")
    if servono and not male:   # la risposta giusta passa, quella sbagliata no; e in fondo non si aggiunge niente a una risposta giusta
        M.segna(stato := {}, domanda, servono)
        if M.a_mente(stato, domanda, "Ecco: " + "; ".join(s for _n, _v, s in servono) + ".") or M.verita(stato, domanda, "Ecco: " + "; ".join(s for _n, _v, s in servono) + "."):
            male.append("rifiuta la risposta giusta")
        if not M.a_mente(stato, domanda, "Ecco: 98765,4."):
            male.append("accetta un numero a caso")
    come = "SBAGLIATA" if male else "zitto, e non poteva saperlo" if not nota and not vuole else "zitto" if not nota else "il numero giusto, imposto" if servono else "il numero giusto, senza imporlo"
    conto[come] += 1
    esempi[come].append((tabella, domanda))
    if male:
        sbagliate.append((tabella, domanda, male, nota[-700:]))
    if "-v" in sys.argv:
        print(f"{come:<32} [{tabella}] {domanda}   {'; '.join(s for _n, _v, s in servono)}")

for tabella, domanda, male, nota in sbagliate:
    print(f"FAIL [{tabella}] {domanda}\n     {'; '.join(male)}\n     {nota!r}")
sapeva = sum(bool(v) for _t, _q, v in DOMANDE)
detto = conto["il numero giusto, imposto"] + conto["il numero giusto, senza imporlo"]
print(f"\n{len(DOMANDE)} domande su {len({t for t, _q, _v in DOMANDE})} tabelle: " + "; ".join(f"{k}: {n}" for k, n in conto.most_common()) + f". In {time.perf_counter() - inizio:.1f} s.")
bene = not sbagliate and len(DOMANDE) >= 80 and len({t for t, _q, _v in DOMANDE}) >= 25 and time.perf_counter() - inizio < 60
if "--conta" not in sys.argv and detto < 0.6 * sapeva:   # tacere sempre sarebbe facile
    print(f"FAIL ha risposto solo a {detto} domande su {sapeva} fra quelle che si possono sapere")
    bene = False
print("OK   nessun numero sbagliato" if bene else "FAIL qualcosa non torna")
sys.exit(0 if bene else 1)
