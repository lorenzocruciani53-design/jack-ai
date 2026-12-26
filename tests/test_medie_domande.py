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
    assert nome not in TABELLE, nome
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

# ================================================================ secondo gruppo, scritto quando il primo tornava gia' tutto: tabelle e domande mai viste dal programma
SECONDO = len(DOMANDE)
anno = lambda *aa: (lambda r: any(str(a) in c for c in r.values() for a in aa))  # noqa: E731
e = lambda col, *voci: (lambda r: r[col] in voci)  # noqa: E731

# ---------------------------------------------------------------- salute
tab("sangue", "word", "Esami del sangue", "Data|Colesterolo|Trigliceridi|Glicemia", ["12/3/2023|231|162|98", "20/9/2023|224|148|101", "15/3/2024|218|155|97", "11/10/2024|209|139|95", "18/3/2025|204|131|99", "7/10/2025|211|152|102", "24/3/2026|196|128|94", "13/10/2026|189|117|96"], "esami.docx")
d("sangue", ("Qual è il mio colesterolo medio?", media("Colesterolo")), ("quante volte i trigliceridi hanno superato 150?", quante("Trigliceridi", lambda v: v > 150)), ("nel 2025 com'era il colesterolo in media?", media("Colesterolo", anno(2025))), ("Quando ho avuto il colesterolo più alto?", estremi("Colesterolo")),
  ("la media del colesterolo negli ultimi due anni", media("Colesterolo", anno(2025, 2026))), "Il colesterolo è migliorato?", ("I miei valori medi sono nella norma?", *(anche(media(c)) for c in ("Colesterolo", "Trigliceridi", "Glicemia"))), "di quanto è calato il colesterolo in media ogni anno?", ("quante volte la glicemia è stata sotto 100?", quante("Glicemia", lambda v: v < 100)),
  ("media dei trigliceridi dal 2024 in poi", media("Trigliceridi", anno(2024, 2025, 2026))), ("Il colesterolo più basso del 2024?", estremi("Colesterolo", anno(2024))), ("La mia media è nella norma?", *(anche(media(c)) for c in ("Colesterolo", "Trigliceridi", "Glicemia"))), ("in quanti esami avevo il colesterolo sopra 200 e i trigliceridi sopra 150?", esatto(3), anche(quante("Colesterolo", lambda v: v > 200)), anche(quante("Trigliceridi", lambda v: v > 150))))

tab("battito", "csv", "", "Data|A riposo|Dopo la corsa", ["01/12/2026|62|141", "02/12/2026|64|138", "03/12/2026|61|149", "04/12/2026|66|152", "05/12/2026|59|144", "06/12/2026|63|"], "battito.csv")
d("battito", ("battito medio a riposo", media("A riposo")), ("Quanti battiti ho in media dopo la corsa?", media("Dopo la corsa")), ("Quante volte dopo la corsa ho superato i 145?", quante("Dopo la corsa", lambda v: v > 145)), "Quanto salgono in media i battiti con la corsa?",
  ("la media a riposo delle ultime tre misure", media("A riposo", e("Data", "04/12/2026", "05/12/2026", "06/12/2026"))), ("giorno col battito a riposo più basso", estremi("A riposo")), "in media quanto ci metto a recuperare?")

tab("telefonate", "word", "Telefonate con la nonna", "Data|Durata", ["1/12|0:45", "5/12|1:10", "9/12|0:35", "14/12|1:25", "20/12|0:50"], "telefonate.docx")
d("telefonate", ("Quanto durano in media le telefonate con la nonna?", media("Durata")), ("Quante sono durate più di un'ora?", quante("Durata", lambda v: v > 60)), ("La telefonata più lunga?", estremi("Durata")), "Ogni quanti giorni la chiamo in media?")

# ---------------------------------------------------------------- casa
tab("solare", "csv", "", "Mese|Prodotti kWh|Consumati kWh|Venduti kWh", ["Aprile|412|290|180", "Maggio|498|275|260", "Giugno|545|310|295", "Luglio|561|402|240", "Agosto|520|415|190", "Settembre|398|300|150", "Ottobre|275|305|60"], "fotovoltaico.csv")
d("solare", ("Quanti kWh produco in media al mese?", media("Prodotti kWh")), "in quanti mesi ho consumato più di quello che ho prodotto?", ("qual è il mese in cui ho prodotto di più?", estremi("Prodotti kWh")), ("media dei kWh venduti", media("Venduti kWh")),
  ("Quanto produco in media nei mesi estivi?", media("Prodotti kWh", e("Mese", "Giugno", "Luglio", "Agosto"))), ("in quanti mesi ho venduto meno di 200 kWh?", quante("Venduti kWh", lambda v: v < 200)), ("consumo medio da giugno ad agosto", media("Consumati kWh", e("Mese", "Giugno", "Luglio", "Agosto"))),
  "Quanto risparmio in media con i pannelli?", ("Quante volte ho prodotto più di 500 kWh?", quante("Prodotti kWh", lambda v: v > 500)), "che percentuale di quello che produco vendo in media?")

tab("gas", "word", "Letture del gas", "Data|Lettura", ["1/9/2026|3.410", "1/10/2026|3.428", "1/11/2026|3.482", "1/12/2026|3.590"], "gas.docx")
d("gas", ("Quanti metri cubi di gas consumo in media al mese?", esatto(60)), "Qual è la media delle letture?", "quando ho consumato di più?")

tab("stanze", "pdf", "Temperature di casa", "Giorno|Soggiorno|Camera|Bagno", ["1/12|20,5|18,2|21,0", "2/12|20,1|17,8|21,4", "3/12|19,8|17,5|20,9", "4/12|20,9|18,6|21,7", "5/12|21,2|18,9|22,0"], "temperature.pdf")
d("stanze", ("La temperatura media del soggiorno", media("Soggiorno")), ("quale stanza è più fredda in media?", anche(media("Soggiorno")), anche(media("Camera")), anche(media("Bagno"))), ("quante volte in camera è scesa sotto i 18 gradi?", quante("Camera", lambda v: v < 18)),
  "differenza media tra bagno e camera", ("quanti gradi ci sono in media in bagno?", media("Bagno")), ("che temperatura c'è in media in casa?", *(anche(media(c)) for c in ("Soggiorno", "Camera", "Bagno"))))

tab("coinquilini", "excel", "Spese comuni", "Chi ha pagato|Cosa|Euro|Data", ["Pia|Detersivi|12,40|2/12/2026", "Ugo|Spesa|48,90|3/12/2026", "Pia|Bolletta internet|29,90|5/12/2026", "Leo|Spesa|36,20|9/12/2026", "Ugo|Spesa|52,10|13/12/2026", "Pia|Spesa|41,30|18/12/2026"], "spese comuni.xlsx")
d("coinquilini", ("Quanto ha speso in media Pia?", media("Euro", e("Chi ha pagato", "Pia"))), ("chi spende di più in media?", gruppi("Euro", "Chi ha pagato")), ("Quante spese di Pia superano i 30 euro?", quante("Euro", lambda v: v > 30, e("Chi ha pagato", "Pia"))), "Quanto deve dare Leo a Pia?",
  ("quanto costa in media una spesa?", media("Euro"), media("Euro", e("Cosa", "Spesa"))), ("quanto abbiamo speso in media a testa?", esatto(Fraction("220.8") / 3)), ("la spesa più cara di Ugo", estremi("Euro", e("Chi ha pagato", "Ugo"))), "Quanto spendiamo in media a settimana?")

tab("prestiti", "word", "Soldi prestati", "Data|A chi|Euro|Restituito", ["4/9/2026|Ugo|50|sì", "21/9/2026|Ivo|20|sì", "10/10/2026|Ugo|80|no", "2/11/2026|Ada|35|no", "28/11/2026|Ugo|60|no", "7/12/2026|Ivo|15|sì"], "prestiti.docx")
d("prestiti", ("quanto presto in media ogni volta?", media("Euro")), "in media quanto devono ancora ridarmi?", ("quante volte ho prestato più di 50 euro a Ugo?", quante("Euro", lambda v: v > 50, e("A chi", "Ugo"))), ("la media dei prestiti non ancora restituiti", media("Euro", e("Restituito", "no"))),
  ("quanto ho prestato in media a Ivo?", media("Euro", e("A chi", "Ivo"))), ("il prestito più grande", estremi("Euro")), "In media dopo quanto mi restituiscono i soldi?")

# ---------------------------------------------------------------- scuola
tab("pagella", "word", "Voti di Tino", "Materia|Voto", ["Italiano|7+", "Matematica|6½", "Storia|6/7", "Inglese|8-", "Arte|9"], "voti tino.docx")
d("pagella", ("che media ha Tino?", anche(esatto("7.4", 9, "6.5"))), ("la materia con il voto più alto", anche(esatto(9, "6.5"))), "Che voto ha in matematica?")

tab("marks", "word", "Zoe's test results", "Subject|Test 1|Test 2|Test 3", ["Maths|62|71|68", "English|81|78|84", "Science|55|49|66", "History|73|80|77"], "zoe results.docx")
d("marks", ("What's Zoe's average in Maths?", riga(e("Subject", "Maths"), "Test 1", "Test 2", "Test 3")), ("average of test 2", media("Test 2")), ("Which subject has the highest average?", ognuno("Test 1", "Test 2", "Test 3")), ("How many marks are below 50?", anche(esatto(0, 1))),
  ("What did she get on average in the first test?", media("Test 1")), "Has she improved on average?", ("What was her best result in English?", anche(esatto(84, 78, 81))))

tab("lettura", "excel", "Libri letti", "Titolo|Pagine|Voto|Finito il", ["Il faro di Rena|312|8|11/1/2026", "Cronache del bosco|198|6|20/2/2026", "La lunga estate|455|9|2/4/2026", "Nebbia sul lago|276|7|15/5/2026", "Un treno per Orsana|340|8|30/6/2026", "Le tre sorelle Bruni|221|5|9/9/2026", "Il giardino di pietra|389|9|28/11/2026"], "libri.xlsx")
d("lettura", ("Quante pagine hanno in media i libri che ho letto?", media("Pagine")), ("quanti libri ho letto più lunghi di 300 pagine?", quante("Pagine", lambda v: v > 300)), ("il libro più lungo", estremi("Pagine")), ("che voto do in media ai libri?", media("Voto")), "Quanti libri leggo in media al mese?",
  "quante pagine leggo in media al giorno?", ("quanti libri hanno preso almeno 8?", quante("Voto", lambda v: v >= 8), anche(quante("Pagine", lambda v: v >= 8))), ("la media dei voti dei libri letti da maggio in poi", media("Voto", lambda r: giorno(r["Finito il"]).month >= 5)), "I libri lunghi mi piacciono di più in media?")

tab("gita", "word", "Quote della gita", "Alunno|Classe|Versato", ["Bruni Ada|2A|40", "Serra Ivo|2B|55", "Neri Pia|2A|60", "Fosca Leo|2B|25", "Verdolini Tea|2A|50"], "gita.docx")
d("gita", ("Quanto ha versato in media ogni alunno?", media("Versato")), ("quanti alunni hanno versato meno di 50 euro?", quante("Versato", lambda v: v < 50)), ("media della 2A", media("Versato", e("Classe", "2A"))), ("quale classe ha versato di più in media?", gruppi("Versato", "Classe")),
  "Quanto manca in media per arrivare a 60?", ("Quanto ha versato di media la 2B?", media("Versato", e("Classe", "2B"))), ("chi ha versato di più?", estremi("Versato")))

# ---------------------------------------------------------------- sport
tab("classifica", "word", "Classifica del girone", "Squadra|Punti|Vinte|Pareggiate|Perse|Gol fatti|Gol subiti", ["Virtus Rena|31|10|1|2|28|11", "Atletico Orsana|27|8|3|2|24|13", "Real Verdolini|22|7|1|5|19|18", "Pro Lago|15|4|3|6|15|21", "Sporting Bosco|8|2|2|9|9|32"], "classifica.docx")
d("classifica", ("quale squadra ha fatto più gol?", estremi("Gol fatti"), estremi("Gol subiti")), ("quante squadre hanno più di 20 punti?", quante("Punti", lambda v: v > 20)), ("media gol fatti", media("Gol fatti")), "Quanti punti fa in media a partita la Virtus Rena?", "la squadra con la difesa peggiore",
  ("Quante squadre hanno perso almeno 5 partite?", quante("Perse", lambda v: v >= 5)), ("quanti gol subiti in media?", media("Gol subiti")), "qual è la differenza reti media?", ("quanti punti hanno in media le squadre?", media("Punti")), "Quanti gol a partita fa in media il Real Verdolini?")

tab("palestra", "excel", "Scheda pesi", "Data|Esercizio|Serie|Ripetizioni|Kg", ["1/12/2026|Panca|4|8|55", "1/12/2026|Squat|4|10|70", "4/12/2026|Stacco|3|6|90", "4/12/2026|Panca|4|8|57,5", "8/12/2026|Squat|5|8|75", "8/12/2026|Stacco|3|5|95", "11/12/2026|Panca|3|6|62,5", "15/12/2026|Squat|4|6|82,5"], "palestra.xlsx")
d("palestra", ("quanto sollevo in media di panca?", media("Kg", e("Esercizio", "Panca"))), ("Il massimo che ho fatto allo squat", estremi("Kg", e("Esercizio", "Squat")), estremi("Serie", e("Esercizio", "Squat")), estremi("Ripetizioni", e("Esercizio", "Squat"))), ("quante volte ho fatto più di 56 kg di panca?", quante("Kg", lambda v: v > 56, e("Esercizio", "Panca"))),
  ("media delle ripetizioni nello stacco", media("Ripetizioni", e("Esercizio", "Stacco"))), "Quanto peso in media?", ("quante serie faccio in media?", media("Serie")), ("Con quanti kg faccio squat in media?", media("Kg", e("Esercizio", "Squat"))), "Quante volte a settimana mi alleno in media?")

tab("pallavolo", "word", "Squadra di pallavolo", "Nome|Età|Altezza (cm)", ["Ada|15|171", "Pia|17|178", "Tea|16|169", "Zoe|15|176", "Mia|18|182", "Eva|14|165"], "squadra.docx")
d("pallavolo", ("età media della squadra", media("Età")), ("Quante sono più alte di 175?", quante("Altezza (cm)", lambda v: v > 175), anche(quante("Età", lambda v: v > 175))), ("chi è la più giovane?", estremi("Età")), ("altezza media delle ragazze sotto i 16 anni", media("Altezza (cm)", lambda r: int(r["Età"]) < 16)),
  ("quanti anni ha in media chi è più alta di 175?", media("Età", lambda r: int(r["Altezza (cm)"]) > 175)), "Qual è l'altezza media in metri?", ("quanto sono alte in media?", media("Altezza (cm)")), ("Quante hanno meno di 16 anni?", quante("Età", lambda v: v < 16)), "la media senza Mia e Eva")

tab("laufen", "csv", "", "Datum|Kilometer|Minuten", ["05.11.2026|6,2|38", "12.11.2026|8,0|47", "19.11.2026|10,4|63", "03.12.2026|7,5|43", "10.12.2026|12,1|74"], "laufen.csv")
for r in TABELLE["laufen"][3]:
    r["Datum"] = r["Datum"].replace(".", "/")
d("laufen", ("Wie viele Kilometer laufe ich im Durchschnitt?", media("Kilometer")), ("Wie oft bin ich mehr als 8 km gelaufen?", quante("Kilometer", lambda v: v > 8)), ("Durchschnittliche Kilometer im November", media("Kilometer", mese(11))), ("Was war mein längster Lauf?", estremi("Kilometer"), estremi("Minuten")),
  "Wie schnell laufe ich im Durchschnitt?", ("Wie lange laufe ich durchschnittlich?", media("Minuten"), anche(media("Kilometer"))), "Wie viele Kilometer laufe ich im Durchschnitt pro Woche?")

tab("sorties", "csv", "", "Date|Distance (km)|Durée (min)", ["04/11/2026|7,2|41", "11/11/2026|9,8|58", "18/11/2026|11,3|69", "25/11/2026|8,1|46", "09/12/2026|13,0|80", "16/12/2026|10,2|61"], "sorties.csv")
d("sorties", ("Quelle est ma distance moyenne ?", media("Distance (km)")), ("Combien de fois ai-je couru plus de 10 km ?", quante("Distance (km)", lambda v: v > 10)), ("Quelle a été ma plus longue sortie ?", estremi("Distance (km)"), estremi("Durée (min)")), ("durée moyenne en novembre", media("Durée (min)", mese(11))),
  "Quelle est ma vitesse moyenne ?", ("Combien de kilomètres je cours en moyenne ?", media("Distance (km)")), ("Combien de temps je cours en moyenne ?", media("Durée (min)")), "En moyenne, combien de fois par semaine je cours ?")

# ---------------------------------------------------------------- lavoro, negozio, officina
tab("bilancio", "excel", "Conto economico", "Mese|Ricavi|Costi|Utile", ["Gennaio|8.200|7.100|1.100", "Febbraio|6.900|7.220|-320", "Marzo|9.150|7.400|1.750", "Aprile|7.050|7.180|-130", "Maggio|9.900|7.900|2.000", "Giugno|10.300|8.050|2.250"], "conti 2026.xlsx")
d("bilancio", ("utile medio", media("Utile")), ("in quanti mesi sono andato in perdita?", quante("Utile", lambda v: v < 0)), ("Quanti mesi l'utile è stato sopra i mille euro?", quante("Utile", lambda v: v > 1000)), ("ricavo medio mensile del secondo trimestre", media("Ricavi", e("Mese", "Aprile", "Maggio", "Giugno"))),
  ("qual è stato il mese peggiore?", estremi("Utile"), estremi("Ricavi"), estremi("Costi")), "di quanto i ricavi superano in media i costi?", ("In quanti mesi i costi hanno superato i 7.500 euro?", quante("Costi", lambda v: v > 7500)), ("costi medi al mese", media("Costi")), "Che margine ho in media?",
  ("in quanti mesi l'utile è stato negativo?", quante("Utile", lambda v: v < 0)), ("ricavi medi esclusi gennaio e febbraio", media("Ricavi", e("Mese", "Marzo", "Aprile", "Maggio", "Giugno"))))

tab("consegne", "csv", "", "Data|Corriere|Giorni|Costo", ["01/12/2026|Freccia|2|6,90", "02/12/2026|Lampo|4|4,50", "03/12/2026|Freccia|3|6,90", "07/12/2026|Lampo|6|4,50", "09/12/2026|Freccia|1|8,20", "14/12/2026|Lampo|5|5,10", "18/12/2026|Freccia|2|7,40"], "consegne.csv")
d("consegne", ("Quanti giorni ci mette in media Freccia?", media("Giorni", e("Corriere", "Freccia"))), ("quale corriere è più veloce in media?", gruppi("Giorni", "Corriere"), gruppi("Costo", "Corriere")), ("quante consegne ci hanno messo più di 3 giorni?", quante("Giorni", lambda v: v > 3)), ("Quanto mi costa in media una spedizione?", media("Costo")),
  "quante consegne in ritardo?", "Quante consegne faccio in media al giorno?", ("quanto spendo in media con Lampo?", media("Costo", e("Corriere", "Lampo"))), ("in media quanti giorni ci vogliono per una consegna?", media("Giorni")), "Quanto risparmierei in media usando solo Lampo?")

tab("lezioni", "word", "Lezioni private", "Data|Studente|Ore|Incasso", ["2/11/2026|Ada|1|20", "5/11/2026|Ivo|2|36", "12/11/2026|Ada|1,5|30", "20/11/2026|Tea|2|44", "3/12/2026|Ivo|1|18", "11/12/2026|Ada|2|40"], "lezioni.docx")
d("lezioni", ("quanto guadagno in media a lezione?", media("Incasso")), ("Quanto guadagno in media all'ora?", esatto(Fraction(188) / Fraction("9.5"))), ("quante ore faccio in media con Ada?", media("Ore", e("Studente", "Ada"))), ("chi mi paga di più in media?", gruppi("Incasso", "Studente"), gruppi("Ore", "Studente")),
  ("quante lezioni sono durate più di un'ora e mezza?", quante("Ore", lambda v: v > Fraction("1.5"))), ("incasso medio di novembre", media("Incasso", mese(11)), anche(ogni("Incasso", "Data", "mese", mese(11)))), ("quanto prendo in media al mese?", ogni("Incasso", "Data", "mese"), anche(ogni("Ore", "Data", "mese"))), ("quante volte ho preso almeno 40 euro?", quante("Incasso", lambda v: v >= 40)))

tab("cantiere", "word", "Ore di novembre", "Operaio|Reparto|Ore|Paga oraria", ["Bruni|Muratori|168|11,50", "Serra|Idraulici|152|13,00", "Neri|Muratori|176|12,20", "Fosca|Elettricisti|140|13,80", "Verdolini|Muratori|160|10,90"], "cantiere.docx")
d("cantiere", ("paga oraria media", media("Paga oraria")), ("media delle ore dei muratori", media("Ore", e("Reparto", "Muratori"))), ("quanti operai hanno lavorato più di 160 ore?", quante("Ore", lambda v: v > 160)), ("la media ponderata della paga con le ore", pesata("Paga oraria", "Ore")), ("chi ha la paga più bassa?", estremi("Paga oraria")),
  "Quanto mi costa in media un operaio al mese?", ("quanti prendono almeno 12 euro all'ora?", quante("Paga oraria", lambda v: v >= 12), anche(quante("Ore", lambda v: v >= 12))), ("ore medie per reparto", gruppi("Ore", "Reparto")))

tab("reparti", "word", "Vendite della settimana", "Reparto|Vendite", ["Frutta|1.200", "Pane|800", "Totale alimentari|2.000", "Detersivi|400", "Carta|300", "Totale casa|700", "Totale|2.700"], "vendite.docx")
VERI = lambda r: not r["Reparto"].startswith("Totale")  # noqa: E731
d("reparti", ("media delle vendite per reparto", media("Vendite", VERI)), ("quale reparto vende di più?", estremi("Vendite", VERI)), ("quanti reparti hanno venduto più di 500 euro?", quante("Vendite", lambda v: v > 500, VERI)), ("vendita media dei reparti", media("Vendite", VERI)))

tab("treno", "word", "Ritardi del treno", "Data|Treno|Ritardo (min)", ["1/12|7:32|4", "2/12|7:32|12", "3/12|8:05|0", "4/12|7:32|soppresso", "7/12|8:05|18", "9/12|7:32|6", "10/12|8:05|3", "11/12|7:32|15"], "ritardi.docx")
d("treno", ("ritardo medio", media("Ritardo (min)")), ("quante volte ha fatto più di 10 minuti di ritardo?", quante("Ritardo (min)", lambda v: v > 10)), "Quante volte è arrivato puntuale?", ("ritardo medio del treno delle 7:32", media("Ritardo (min)", e("Treno", "7:32"))), ("il giorno peggiore", estremi("Ritardo (min)")),
  ("Quanto ritarda in media il treno?", media("Ritardo (min)")), "quante volte l'hanno soppresso?")

tab("benzina", "mano", "Prezzo del diesel", "Data|Prezzo", ["1/12|1,749", "4/12|1,739", "8/12|1,762", "12/12|1,755", "16/12|1,729", "21/12|1,718"], "diesel.txt")
d("benzina", ("qual è il prezzo medio del diesel?", media("Prezzo")), ("Quante volte è costato più di 1,75?", quante("Prezzo", lambda v: v > Fraction("1.75"))), ("il prezzo più basso di dicembre", estremi("Prezzo")), "quanto costa in media un pieno da 50 litri?", ("prezzo medio dal 10 dicembre", media("Prezzo", dal_al((2026, 12, 10), (2026, 12, 26)))))

tab("car", "csv en", "", "Date|Odometer|Litres|Cost|Station", ["2026-09-04|41210|38,5|55,10|Greenway", "2026-09-27|41795|40,2|61,30|Hilltop", "2026-10-19|42360|37,9|56,85|Greenway", "2026-11-11|42940|41,0|63,20|Hilltop", "2026-12-05|43490|36,4|52,40|Greenway"], "car.csv")
d("car", ("What's my average fill-up cost?", media("Cost")), ("How many litres do I put in on average?", media("Litres")), "What's my average fuel consumption?", ("How many times did I pay more than £60?", quante("Cost", lambda v: v > 60)), ("average cost at Greenway", media("Cost", e("Station", "Greenway"))),
  ("cheapest fill-up since October", estremi("Cost", dal_al((2026, 10, 1), (2026, 12, 26)))), "How many miles do I drive on average between fill-ups?", ("Which station is cheaper on average?", gruppi("Cost", "Station"), gruppi("Litres", "Station")), ("average litres in September", media("Litres", mese(9))))

tab("arbeit", "word", "Arbeitszeit", "Datum|Stunden|Überstunden", ["27.11.2026|8|0", "30.11.2026|9,5|1,5", "01.12.2026|8|0", "02.12.2026|10|2", "03.12.2026|7,5|0", "04.12.2026|8,5|0,5"], "arbeitszeit.docx")
for r in TABELLE["arbeit"][3]:
    r["Datum"] = r["Datum"].replace(".", "/")
d("arbeit", ("Wie viele Stunden arbeite ich im Durchschnitt am Tag?", ogni("Stunden", "Datum", "giorno", quanti=8)), ("An wie vielen Tagen habe ich mehr als 8 Stunden gearbeitet?", quante("Stunden", lambda v: v > 8)), ("Durchschnittliche Überstunden im Dezember", media("Überstunden", mese(12))), ("Mein längster Arbeitstag?", estremi("Stunden")), "Wie viele Pausen mache ich im Durchschnitt?")

tab("productos", "word", "Ventas de la tienda", "Producto|Precio|Unidades", ["Lámpara|24,90|12", "Cojín|14,50|30", "Espejo|39,00|6", "Vela|4,80|85", "Marco|18,20|17"], "ventas.docx")
d("productos", ("¿Cuál es el precio medio?", media("Precio")), ("¿Cuántos productos cuestan más de 20 euros?", quante("Precio", lambda v: v > 20)), ("¿Qué producto es el más caro?", estremi("Precio")), ("¿Cuál es el precio medio ponderado por unidades?", pesata("Precio", "Unidades")), ("¿Cuántas unidades vendo de media por producto?", media("Unidades")),
  "¿Cuánto ingreso de media por producto?", ("¿De cuántos productos he vendido menos de 15 unidades?", quante("Unidades", lambda v: v < 15)))

tab("aulas", "csv", "", "Data|Duração (min)|Preço", ["06/10/2026|45|18,00", "20/10/2026|60|24,00", "03/11/2026|60|24,00", "17/11/2026|30|12,50", "01/12/2026|60|25,00"], "aulas.csv")
d("aulas", ("Quanto pago em média por aula?", media("Preço")), ("Quantas aulas duraram mais de 45 minutos?", quante("Duração (min)", lambda v: v > 45)), ("média do preço em outubro", media("Preço", mese(10))), ("Qual foi a aula mais cara?", estremi("Preço")), "Quanto pago em média por hora?", ("Quanto duram em média as aulas?", media("Duração (min)")))

tab("raccolta", "word", "Raccolta fondi", "Anno|Donatori|Euro", ["2021|84|9.150", "2022|91|10.420", "2023|77|8.300", "2024|102|11.800", "2025|110|12.650", "2026|96|10.900"], "raccolta.docx")
d("raccolta", ("quanto abbiamo raccolto in media all'anno?", media("Euro"), anche(media("Donatori"))), ("in quanti anni abbiamo superato i 10.000 euro?", quante("Euro", lambda v: v > 10000)), ("la media degli ultimi tre anni", media("Euro", anno(2024, 2025, 2026)), anche(media("Donatori", anno(2024, 2025, 2026)))), ("quanti donatori abbiamo in media?", media("Donatori")),
  "Quanto dona in media una persona?", ("L'anno in cui abbiamo raccolto di meno", estremi("Euro")), ("media dei donatori fino al 2023", media("Donatori", anno(2021, 2022, 2023))))

tab("sensore", "csv", "", "Ora|Gradi", ["00:00|18,2", "03:00|17,4", "06:00|16,9", "09:00|18,8", "12:00|21,3", "15:00|22,1", "18:00|20,6", "21:00|19,0"], "sensore.csv")
d("sensore", ("temperatura media", media("Gradi")), ("quante volte è stata sopra 20?", quante("Gradi", lambda v: v > 20)), ("a che ora è stata più bassa?", estremi("Gradi")), "temperatura media di notte", "Quante ore è rimasta sopra i 20 gradi?", ("la media dalle 9 alle 18", media("Gradi", e("Ora", "09:00", "12:00", "15:00", "18:00"))))

# ---------------------------------------------------------------- come le scrive una persona, tutte in una volta
d("sangue", ("Ciao! Martedì ho la visita e mi serve un riassunto: nel file esami.docx trovi gli esami del sangue degli ultimi anni. Qual è il valore medio del colesterolo e quante volte i trigliceridi erano sopra 150?", media("Colesterolo"), quante("Trigliceridi", lambda v: v > 150)))
d("consegne", ("Un cliente si lamenta dei tempi. Apri consegne.csv sul desktop e dimmi quanti giorni ci mettono in media i pacchi, così gli rispondo.", media("Giorni")))
d("bilancio", ("Devo parlare col commercialista: preparami due righe con l'utile medio e il mese migliore, il file è conti 2026.xlsx", media("Utile"), estremi("Utile"), anche(estremi("Ricavi")), anche(estremi("Costi"))))
d("gita", ("La preside vuole sapere quanto hanno versato in media i ragazzi per la gita e se qualcuno ha dato meno di 30 euro", media("Versato"), quante("Versato", lambda v: v < 30)))
d("palestra", ("ho segnato tutto in palestra.xlsx, mi calcoli quanti kg alzo in media nello stacco? voglio capire se sto migliorando", media("Kg", e("Esercizio", "Stacco"))))
d("treno", ("Sto scrivendo un reclamo alle ferrovie, mi serve il ritardo medio e quante volte ha superato i dieci minuti (il file è ritardi.docx)", media("Ritardo (min)"), quante("Ritardo (min)", lambda v: v > 10)))


# ================================================================ terzo gruppo: scritte tutte prima di guardare che cosa rispondeva il programma
TERZO = len(DOMANDE)

tab("emicrania", "word", "Diario del mal di testa", "Data|Intensità|Durata (ore)|Farmaco|Tempo", ["3/10/2026|6|4|ibuprofene|sole", "11/10/2026|8|7,5|triptano|pioggia", "19/10/2026|5|3|nessuno|sole", "2/11/2026|7|6|triptano|pioggia", "9/11/2026|4|2|nessuno|nuvoloso", "21/11/2026|9|9,5|triptano|pioggia", "6/12/2026|6|5|ibuprofene|nuvoloso", "17/12/2026|7|4,5|triptano|sole"], "mal di testa.docx")
d("emicrania", ("Quanto mi dura in media il mal di testa?", media("Durata (ore)")), ("intensità media quando piove", media("Intensità", e("Tempo", "pioggia"))), ("quante volte è stato più forte di 6?", quante("Intensità", lambda v: v > 6), anche(quante("Durata (ore)", lambda v: v > 6))), "Quanti mal di testa ho avuto in media al mese?",
  ("durata media di quelli curati col triptano", media("Durata (ore)", e("Farmaco", "triptano"))), ("In media quanto durano quando non prendo niente?", media("Durata (ore)", e("Farmaco", "nessuno"))), ("il mal di testa più lungo", estremi("Durata (ore)")), "quante volte è durato più di mezza giornata?",
  ("è durato di più in media a novembre o a dicembre?", anche(media("Durata (ore)", mese(11))), anche(media("Durata (ore)", mese(12)))), ("quante volte è durato più di 5 ore?", quante("Durata (ore)", lambda v: v > 5)))

tab("caldaia", "excel", "Gas di casa", "Mese|Lettura|Smc|Bolletta", ["Gennaio|4.210|182|214,60", "Febbraio|4.371|161|190,30", "Marzo|4.489|118|141,75", "Aprile|4.551|62|80,10", "Maggio|4.574|23|36,90", "Giugno|4.585|11|24,15"], "gas 2026.xlsx")
d("caldaia", ("quanto gas consumo in media al mese?", media("Smc")), ("Bolletta media", media("Bolletta")), ("quanti mesi ho speso più di 100 euro?", quante("Bolletta", lambda v: v > 100)), "quanto pago in media al metro cubo?", ("In quali mesi ho consumato meno di 50 metri cubi?", quante("Smc", lambda v: v < 50)),
  "la bolletta media dei mesi freddi", ("il consumo medio da marzo a giugno", media("Smc", e("Mese", "Marzo", "Aprile", "Maggio", "Giugno"))), ("Qual è la bolletta più salata?", estremi("Bolletta")), ("quanto spendo in media di gas?", media("Bolletta")))

tab("vasche3", "csv", "", "Data|Stile|Vasche|Minuti", ["2026-11-03|libero|40|38", "2026-11-10|rana|30|36", "2026-11-17|libero|44|41", "2026-11-24|dorso|28|33", "2026-12-01|libero|50|45", "2026-12-08|rana|34|39", "2026-12-15|libero|52|46"], "piscina.csv")
d("vasche3", ("quante vasche faccio in media a stile libero?", media("Vasche", e("Stile", "libero"))), ("in media quante vasche faccio a rana?", media("Vasche", e("Stile", "rana"))), ("quanti minuti nuoto in media?", media("Minuti")), ("Quante volte ho fatto almeno 40 vasche?", quante("Vasche", lambda v: v >= 40)),
  "quante vasche al minuto faccio in media?", "se una vasca è 25 metri quanti metri faccio in media?", ("quante volte sono stato in acqua più di tre quarti d'ora?", quante("Minuti", lambda v: v > 45)), ("media delle vasche nelle ultime 3 volte", media("Vasche", dal_al((2026, 12, 1), (2026, 12, 15)))),
  ("Quante vasche ho fatto in media a novembre e quante a dicembre?", media("Vasche", mese(11)), media("Vasche", mese(12))), ("Quante volte ho nuotato più di 40 minuti?", quante("Minuti", lambda v: v > 40)))

tab("orto3", "mano", "Raccolto dell'orto", "Giorno|Ortaggio|Kg", ["12/7|pomodori|3,2", "15/7|zucchine|1,8", "19/7|pomodori|4,1", "22/7|cetrioli|0,9", "26/7|pomodori|5,4", "30/7|zucchine|2,3", "2/8|pomodori|4,8", "6/8|zucchine|1,1"], "orto.txt")
d("orto3", ("quanti kg di pomodori raccolgo in media?", media("Kg", e("Ortaggio", "pomodori"))), ("quante volte ho raccolto più di 4 chili?", quante("Kg", lambda v: v > 4)), ("raccolto medio di luglio", media("Kg", mese(7))), ("il raccolto più scarso", estremi("Kg")), "Quanto pesa in media un pomodoro?",
  ("quanti chili di zucchine in media?", media("Kg", e("Ortaggio", "zucchine"))), ("la media senza i cetrioli", media("Kg", lambda r: r["Ortaggio"] != "cetrioli")), "quanto raccolgo in media a pianta?")

tab("cassa", "excel", "Incassi", "Data|Contanti|Carta|Totale|Scontrini", ["9/12/2026|210,50|345,00|555,50|31", "10/12/2026|180,00|402,30|582,30|35", "11/12/2026|305,20|510,80|816,00|48", "12/12/2026|420,00|690,40|1.110,40|66", "14/12/2026|150,30|288,20|438,50|27", "15/12/2026|199,90|361,10|561,00|33"], "cassa.xlsx")
d("cassa", ("quanto incasso in media al giorno?", ogni("Totale", "Data", "giorno", quanti=7), *(anche(ogni(c, "Data", "giorno", quanti=7)) for c in ("Contanti", "Carta", "Scontrini"))), ("qual è lo scontrino medio?", esatto(Fraction("4063.7") / 240)), ("quanti giorni ho incassato più di 600 euro?", quante("Totale", lambda v: v > 600)), ("in media quanto pagano con la carta?", media("Carta")), "che percentuale paga con carta in media?",
  "incasso medio del sabato", ("il giorno migliore", estremi("Totale"), estremi("Contanti"), estremi("Carta"), estremi("Scontrini")), ("la media dei contanti escluso il 12", media("Contanti", lambda r: r["Data"] != "12/12/2026")), ("quanti scontrini faccio in media?", media("Scontrini")), ("incasso medio dall'11 al 14 dicembre", media("Totale", dal_al((2026, 12, 11), (2026, 12, 14))), anche(ogni("Totale", "Data", "giorno", dal_al((2026, 12, 11), (2026, 12, 14)), 4)), *(anche(media(c, dal_al((2026, 12, 11), (2026, 12, 14)))) for c in ("Contanti", "Carta", "Scontrini"))))

tab("ospiti", "word", "Casa al mare - prenotazioni", "Ospite|Arrivo|Notti|A notte|Totale", ["Bruni|5/6/2026|3|80|240", "Fosca|14/6/2026|7|75|525", "Keller|1/7/2026|10|95|950", "Serra|18/7/2026|2|110|220", "Dupont|3/8/2026|14|120|1.680", "Neri|22/8/2026|5|120|600"], "prenotazioni.docx")
d("ospiti", ("quante notti restano in media gli ospiti?", media("Notti")), ("prezzo medio a notte", media("A notte"), anche(pesata("A notte", "Notti"))), ("quanti si sono fermati almeno una settimana?", quante("Notti", lambda v: v >= 7)), ("incasso medio di agosto", media("Totale", mese(8))), ("quanto guadagno in media a prenotazione?", media("Totale")),
  ("quanto guadagno in media a notte?", pesata("A notte", "Notti"), anche(media("A notte"))), ("quanti ospiti hanno speso più di 500 euro?", quante("Totale", lambda v: v > 500)), ("il soggiorno più lungo", estremi("Notti")), "quanti ospiti stranieri ho in media?")

tab("calorie", "word", "Che cosa ho mangiato (kcal)", "Giorno|Colazione|Pranzo|Cena|Totale", ["Lunedì|320|710|640|1.670", "Martedì|280|820|590|1.690", "Mercoledì|350|650|880|1.880", "Giovedì|300|760|700|1.760", "Venerdì|310|690|950|1.950", "Sabato|420|980|1.100|2.500", "Domenica|500|1.150|620|2.270"], "calorie.docx")
LAV = lambda r: r["Giorno"] not in ("Sabato", "Domenica")  # noqa: E731
d("calorie", ("quante calorie mangio in media al giorno?", media("Totale"), *(anche(media(c)) for c in ("Colazione", "Pranzo", "Cena"))), ("quante calorie a cena in media?", media("Cena")), ("in quanti giorni ho superato le 2000 calorie?", quante("Totale", lambda v: v > 2000), *(anche(quante(c, lambda v: v > 2000)) for c in ("Colazione", "Pranzo", "Cena"))), ("media del pranzo senza il weekend", media("Pranzo", LAV)), "quanto mangio in media a pasto?",
  ("che giorno ho mangiato di più?", estremi("Totale"), estremi("Colazione"), estremi("Pranzo"), estremi("Cena")), ("La colazione media nei giorni feriali", media("Colazione", LAV)), "Quante volte la cena ha superato il pranzo?", ("quante volte a cena ho mangiato più di 800 calorie?", quante("Cena", lambda v: v > 800)))

tab("panda", "word", "Spese della Panda", "Data|Km|Lavoro|Costo", ["12/2/2025|61.200|tagliando|180", "3/7/2025|68.900|gomme|310", "20/11/2025|74.100|freni|265", "14/3/2026|80.300|tagliando|195", "9/8/2026|88.700|batteria|120", "1/12/2026|93.400|tagliando|210"], "panda.docx")
d("panda", ("quanto mi costa in media un tagliando?", media("Costo", e("Lavoro", "tagliando"))), ("spesa media del 2026", media("Costo", anno(2026))), "ogni quanti km faccio il tagliando in media?", ("quante volte ho speso più di 200 euro?", quante("Costo", lambda v: v > 200)), "quanto ho speso in media all'anno?",
  ("la riparazione più cara", estremi("Costo")), ("quanto ho speso in media per la macchina?", media("Costo")), "a quanti km ho cambiato le gomme in media?")

tab("timbrature", "csv", "", "Data|Entrata|Uscita|Ore", ["1/12/2026|8:02|17:10|8:08", "2/12/2026|8:15|16:45|7:30", "3/12/2026|7:58|18:20|9:22", "4/12/2026|8:30|17:00|7:30", "7/12/2026|8:05|17:35|8:30"], "timbrature.csv")
d("timbrature", ("A che ora entro in media?", media("Entrata")), ("quante ore lavoro in media al giorno?", ogni("Ore", "Data", "giorno", quanti=7)), ("quante volte ho fatto più di 8 ore?", quante("Ore", lambda v: v > 480)), ("quante volte sono entrato dopo le 8:10?", quante("Entrata", lambda v: v > 490)), ("il giorno più lungo", estremi("Ore")),
  "quante ore di straordinario faccio in media?", ("quanto lavoro in media?", media("Ore")))

tab("concorso", "pdf", "Risultati della selezione", "Candidato|Scritto|Orale|Totale", ["Bruni|24|27|51", "Serra|28|25|53", "Neri|21|23|44", "Fosca|30|28|58", "Verdolini|26|22|48", "Rinaldi|19|24|43"], "selezione.pdf")
d("concorso", ("punteggio medio totale", media("Totale")), ("voto medio dello scritto", media("Scritto")), ("quanti hanno preso almeno 24 allo scritto?", quante("Scritto", lambda v: v >= 24)), ("quanti hanno superato i 50 punti?", quante("Totale", lambda v: v > 50), anche(quante("Scritto", lambda v: v > 50))),
  ("che media ha Verdolini?", riga(e("Candidato", "Verdolini"), "Scritto", "Orale")), ("chi ha il totale più alto?", estremi("Totale")), "quanti sono andati meglio all'orale che allo scritto?")

tab("misure", "word", "Le mie misure", "Data|Peso|Vita|Fianchi", ["1/9/2026|82,4|96|104", "1/10/2026|81,1|94,5|103", "2/11/2026|79,8|93|102", "1/12/2026|78,9|91,5|101"], "misure.docx")
d("misure", ("il mio peso medio", media("Peso")), ("quanti centimetri di vita ho in media?", media("Vita")), "quanto perdo in media al mese?", ("quante volte pesavo più di 80 chili?", quante("Peso", lambda v: v > 80)), ("vita media da ottobre", media("Vita", mese(10, 11, 12))), "in media quanto sono dimagrito?")

tab("condominio3", "word", "Lavori del tetto", "Appartamento|Famiglia|Millesimi|Quota|Pagato", ["1|Bruni|120|480|sì", "2|Serra|95|380|no", "3|Neri|140|560|sì", "4|Fosca|110|440|sì", "5|Verdolini|85|340|no"], "tetto.docx")
d("condominio3", ("quota media", media("Quota")), ("quota media di chi non ha ancora pagato", media("Quota", e("Pagato", "no"))), ("quanti pagano più di 400 euro?", quante("Quota", lambda v: v > 400)), "quanti non hanno pagato?", ("in media quanti millesimi ha un appartamento?", media("Millesimi")), "quanto paga in media al mese una famiglia?")

tab("meteo2", "excel", "Stazione meteo", "Data|Min|Max|Pioggia (mm)|Vento (km/h)", ["1/12/2026|3,2|11,4|0|12", "2/12/2026|1,8|9,7|6,5|25", "3/12/2026|-0,6|7,2|0|8", "4/12/2026|-2,1|6,4|0|5", "5/12/2026|2,5|8,8|14,2|41", "6/12/2026|4,0|10,1|3,1|33", "7/12/2026|0,3|7,9|0|10"], "meteo.xlsx")
PIOVE = lambda r: fr(r["Pioggia (mm)"]) > 0  # noqa: E731
d("meteo2", ("temperatura massima media", media("Max")), ("quante notti è andata sotto zero?", quante("Min", lambda v: v < 0), anche(quante("Max", lambda v: v < 0))), ("vento medio nei giorni di pioggia", media("Vento (km/h)", PIOVE)), ("quanta pioggia è caduta in media?", media("Pioggia (mm)")), ("in quanti giorni è piovuto?", quante("Pioggia (mm)", lambda v: v > 0)),
  ("quanti giorni il vento ha superato i 30 km/h?", quante("Vento (km/h)", lambda v: v > 30)), ("la minima più bassa", estremi("Min")), ("temperatura media", anche(media("Min")), anche(media("Max"))), ("quanti giorni è piovuto più di 5 mm?", quante("Pioggia (mm)", lambda v: v > 5)), "escursione termica media")

tab("nebbia", "word", "Passeggiate di Nebbia (minuti)", "Giorno|Mattina|Sera", ["14/12|25|40", "15/12|20|35", "16/12|30|30", "17/12|15|50", "18/12|25|45"], "cane.docx")
d("nebbia", ("quanto dura in media la passeggiata della sera?", media("Sera")), ("quante volte la mattina è uscita meno di 20 minuti?", quante("Mattina", lambda v: v < 20)), ("quanti minuti al giorno la porto fuori in media?", esatto(63), anche(media("Mattina")), anche(media("Sera"))),
  ("più di mezz'ora quante volte?", anche(quante("Mattina", lambda v: v > 30)), anche(quante("Sera", lambda v: v > 30))), ("quante sere siamo stati fuori almeno 45 minuti?", quante("Sera", lambda v: v >= 45)))

tab("farmacia", "word", "Listino", "Prodotto|Prezzo|IVA|Scorta", ["Cerotti|3,90|22%|40", "Sciroppo|8,50|10%|12", "Termometro|14,90|22%|7", "Crema mani|6,20|22%|25", "Vitamina C|9,80|10%|18"], "listino.docx")
d("farmacia", ("prezzo medio", media("Prezzo")), ("prezzo medio dei prodotti con IVA al 10%", media("Prezzo", e("IVA", "10%"))), ("quanti prodotti costano meno di 10 euro?", quante("Prezzo", lambda v: v < 10)), ("quanti prodotti ho sotto i 15 pezzi?", quante("Scorta", lambda v: v < 15)), "prezzo medio senza iva", "valore medio del magazzino",
  ("iva media", esatto("17.2"), anche(esatto(22, 10))), ("scorta media", media("Scorta")))

tab("mutuo", "excel", "Mutuo", "Rata|Scadenza|Capitale|Interessi|Importo", ["1|1/9/2026|412,30|187,70|600", "2|1/10/2026|413,85|186,15|600", "3|1/11/2026|415,40|184,60|600", "4|1/12/2026|416,95|183,05|600"], "mutuo.xlsx")
d("mutuo", ("quanti interessi pago in media al mese?", media("Interessi")), ("rata media", media("Importo")), ("quanto capitale restituisco in media?", media("Capitale")), ("quante rate hanno più di 185 euro di interessi?", quante("Interessi", lambda v: v > 185)), ("quanto pago in media?", media("Importo"), anche(media("Capitale")), anche(media("Interessi"))))

tab("curriculum", "word", "Candidature", "Azienda|Inviata il|Giorni per la risposta|Esito", ["Orsa Srl|2/9/2026|12|no", "Lume Spa|9/9/2026|5|colloquio", "Nave Srl|15/9/2026|30|no", "Quercia Snc|28/9/2026|8|colloquio", "Prato Spa|6/10/2026||", "Rena Srl|12/10/2026|21|no"], "candidature.docx")
d("curriculum", ("dopo quanti giorni rispondono in media?", media("Giorni per la risposta")), ("quante aziende hanno risposto in meno di 10 giorni?", quante("Giorni per la risposta", lambda v: v < 10)), "quante non hanno risposto?", ("Quanti giorni ci mettono in media quelle che mi chiamano a colloquio?", media("Giorni per la risposta", e("Esito", "colloquio"))),
  "quante candidature mando in media al mese?", ("quante ci hanno messo più di due settimane?", quante("Giorni per la risposta", lambda v: v > 14)))

tab("bp", "csv en", "", "Date|AM systolic|AM diastolic|PM systolic|PM diastolic", ["2026-12-01|138|86|129|80", "2026-12-02|142|88|133|82", "2026-12-03|135|84|127|79", "2026-12-04|147|91|138|85", "2026-12-05|131|82|125|78"], "blood pressure.csv")
QUATTRO = ("AM systolic", "AM diastolic", "PM systolic", "PM diastolic")
d("bp", ("What's my average morning blood pressure?", media("AM systolic"), media("AM diastolic")), ("How often was my evening systolic above 130?", quante("PM systolic", lambda v: v > 130)), ("average AM systolic", media("AM systolic")), ("How many days was my systolic over 140?", anche(quante("AM systolic", lambda v: v > 140)), anche(quante("PM systolic", lambda v: v > 140))),
  ("highest reading this month", *(estremi(c) for c in QUATTRO)), ("Is my blood pressure higher in the morning on average?", *(anche(media(c)) for c in QUATTRO)), "average blood pressure after taking the pills")

tab("reps", "csv en", "", "Rep|Region|Deals|Revenue", ["Hannah|North|14|21500", "Omar|South|9|15200", "Priya|North|17|28900", "Lewis|East|6|9800", "Chloe|South|12|19950"], "q4 sales.csv")
d("reps", ("average revenue per rep", media("Revenue")), ("What's the average deal size?", esatto(Fraction(95350, 58))), ("What's the average revenue in the North?", media("Revenue", e("Region", "North"))), ("How many reps closed more than 10 deals?", quante("Deals", lambda v: v > 10)), ("Who has the lowest revenue?", estremi("Revenue")),
  ("average revenue excluding Priya", media("Revenue", lambda r: r["Rep"] != "Priya")), ("average revenue per deal", esatto(Fraction(95350, 58))), ("How many deals does a rep close on average?", media("Deals")), "What was the average revenue last quarter?")

tab("strom", "word", "Strom und Gas", "Monat|Strom (kWh)|Gas (m³)|Kosten", ["Juli|210|12|78,40", "August|195|10|72,10", "September|220|25|91,30", "Oktober|260|88|148,90", "November|295|140|201,50"], "verbrauch.docx")
d("strom", ("Wie viel Strom verbrauche ich durchschnittlich im Monat?", media("Strom (kWh)")), ("durchschnittliche Kosten seit September", media("Kosten", e("Monat", "September", "Oktober", "November"))), ("In wie vielen Monaten waren die Kosten über 90 Euro?", quante("Kosten", lambda v: v > 90)), "Was kostet eine Kilowattstunde im Durchschnitt?",
  ("In welchem Monat habe ich am meisten Gas verbraucht?", estremi("Gas (m³)")), ("durchschnittlicher Gasverbrauch ohne Juli und August", media("Gas (m³)", e("Monat", "September", "Oktober", "November"))), "Was zahle ich im Durchschnitt pro Tag?")

tab("noten", "word", "Noten von Lena", "Fach|Note|Art|Datum", ["Mathe|2,0|schriftlich|05.10.2026", "Deutsch|3,0|mündlich|12.10.2026", "Mathe|1,5|mündlich|26.10.2026", "Englisch|2,5|schriftlich|09.11.2026", "Deutsch|2,0|schriftlich|23.11.2026", "Mathe|3,5|schriftlich|07.12.2026"], "noten.docx")
for r in TABELLE["noten"][3]:
    r["Datum"] = r["Datum"].replace(".", "/")
d("noten", ("Welchen Schnitt hat Lena in Mathe?", media("Note", e("Fach", "Mathe"))), ("Durchschnitt der schriftlichen Noten", media("Note", e("Art", "schriftlich"))), ("Wie viele Noten sind schlechter als 2,5?", quante("Note", lambda v: v > Fraction("2.5"))), ("Was ist ihre beste Note?", estremi("Note")),
  ("Notendurchschnitt im November", media("Note", mese(11))), "Welche Note braucht sie für einen Schnitt von 2,0?", ("Wie viele Noten sind über 2?", quante("Note", lambda v: v > 2)))

tab("magasins", "csv", "", "Date|Magasin|Montant", ["02/11/2026|Halles|42,50", "07/11/2026|Primeur|18,20", "14/11/2026|Halles|55,10", "21/11/2026|Boucher|27,90", "05/12/2026|Halles|61,30", "12/12/2026|Primeur|22,40", "19/12/2026|Boucher|35,60"], "courses.csv")
d("magasins", ("Combien je dépense en moyenne aux Halles ?", media("Montant", e("Magasin", "Halles"))), ("Combien de fois ai-je dépensé plus de 40 euros ?", quante("Montant", lambda v: v > 40)), ("dépense moyenne par mois", ogni("Montant", "Date", "mese")), ("Quel magasin me coûte le plus cher en moyenne ?", gruppi("Montant", "Magasin")),
  ("moyenne de décembre", media("Montant", mese(12))), ("Combien je dépenserais en moyenne sans le boucher ?", media("Montant", lambda r: r["Magasin"] != "Boucher")), ("Quel est mon panier moyen ?", media("Montant")), "Combien je dépense en moyenne par semaine ?", ("dépense moyenne sans le Boucher", media("Montant", lambda r: r["Magasin"] != "Boucher")))

tab("tension", "word", "Ma tension", "Date|Haute|Basse|Moment", ["01/12/2026|141|88|matin", "01/12/2026|132|81|soir", "02/12/2026|145|90|matin", "02/12/2026|135|84|soir", "03/12/2026|138|86|matin", "03/12/2026|128|79|soir"], "tension.docx")
d("tension", ("Quelle est ma tension moyenne le matin ?", media("Haute", e("Moment", "matin")), media("Basse", e("Moment", "matin"))), ("Combien de fois la haute a dépassé 140 ?", quante("Haute", lambda v: v > 140)), ("tension moyenne", media("Haute"), media("Basse")), ("moyenne de la basse le soir", media("Basse", e("Moment", "soir"))),
  ("Est-ce que ma tension baisse en moyenne ?", anche(media("Haute")), anche(media("Basse"))), "Ma tension moyenne après le café ?")

tab("presion", "word", "Mi tensión", "Fecha|Sistólica|Diastólica", ["05/11/2026|139|87", "12/11/2026|144|90", "19/11/2026|136|85", "26/11/2026|131|82", "03/12/2026|133|83", "10/12/2026|128|80"], "tension arterial.docx")
d("presion", ("¿Cuál es la media de la sistólica?", media("Sistólica")), ("¿Cuántas veces pasó de 135 la sistólica?", quante("Sistólica", lambda v: v > 135)), ("media de la diastólica en diciembre", media("Diastólica", mese(12))), ("¿Cuál fue la tensión más alta?", estremi("Sistólica"), estremi("Diastólica")),
  ("¿Cuántos días he tenido la sistólica por debajo de 135?", quante("Sistólica", lambda v: v < 135)), "¿Cuál es la media cuando tomo la pastilla?", ("¿Cuál es mi tensión media de noviembre?", media("Sistólica", mese(11)), media("Diastólica", mese(11))))

tab("proyectos", "csv", "", "Fecha|Proyecto|Horas", ["01/12/2026|Web|6,5", "02/12/2026|Web|7", "02/12/2026|Logo|1,5", "03/12/2026|Logo|4", "04/12/2026|Web|5,5", "07/12/2026|Folleto|8"], "horas.csv")
d("proyectos", ("¿Cuántas horas trabajo de media al día?", ogni("Horas", "Fecha", "giorno", quanti=7)), ("¿Cuántas horas dedico de media al logo?", media("Horas", e("Proyecto", "Logo")), anche(ogni("Horas", "Fecha", "giorno", e("Proyecto", "Logo")))), ("¿Cuántos días he trabajado más de 6 horas?", quante("Horas", lambda v: v > 6)),
  ("media de horas por proyecto", gruppi("Horas", "Proyecto"), anche(esatto(Fraction("32.5") / 3))), "¿Cuánto cobro de media por hora?")

tab("despesas", "word", "Despesas da casa", "Data|Categoria|Valor", ["02/11/2026|Mercado|58,40", "09/11/2026|Farmácia|17,90", "16/11/2026|Mercado|63,20", "28/11/2026|Restaurante|41,00", "04/12/2026|Mercado|71,50", "13/12/2026|Farmácia|12,30", "20/12/2026|Restaurante|36,80"], "despesas.docx")
d("despesas", ("Quanto gasto em média no mercado?", media("Valor", e("Categoria", "Mercado"))), ("Quantas vezes gastei mais de 50 euros?", quante("Valor", lambda v: v > 50)), ("gasto médio em dezembro", media("Valor", mese(12))), ("quanto gasto em média por mês?", ogni("Valor", "Data", "mese")), ("Qual foi a despesa mais alta?", estremi("Valor")), "quanto gasto em média por pessoa?",
  ("Quanto gastei em média com restaurantes?", media("Valor", e("Categoria", "Restaurante"))))

tab("sono", "excel", "Sono", "Data|Horas dormidas|Café", ["01/12/2026|6:50|2", "02/12/2026|7:15|1", "03/12/2026|5:40|4", "04/12/2026|8:05|0", "05/12/2026|7:30|1"], "sono.xlsx")
d("sono", ("Quantas horas durmo em média?", media("Horas dormidas")), ("Quantas noites dormi menos de 7 horas?", quante("Horas dormidas", lambda v: v < 420)), ("Quantos cafés bebo em média por dia?", media("Café")), "durmo menos em média quando bebo mais café?")

tab("giri", "word", "Ripetute in pista", "Giro|Tempo", ["1|1:32", "2|1:35", "3|1:31", "4|1:38", "5|1:36"], "ripetute.docx")
d("giri", ("tempo medio a giro", media("Tempo")), ("quanti giri sotto 1:35?", quante("Tempo", lambda v: v < 95)), ("il giro più veloce", estremi("Tempo")), ("quanti giri ho fatto sotto il minuto e 35?", quante("Tempo", lambda v: v < 95)), ("quanti secondi ci metto in media?", esatto("94.4")))

tab("paghetta", "mano", "Paghetta di Ada", "Giorno|Dove|Euro", ["3/11|bar|4,50", "5/11|edicola|2,20", "9/11|bar|6,00", "14/11|cinema|8,50", "21/11|bar|3,80", "2/12|libreria|14,90", "8/12|bar|5,10", "16/12|cinema|9,00"], "paghetta.txt")
d("paghetta", ("quanto spendo in media al bar?", media("Euro", e("Dove", "bar"))), ("quante volte ho speso più di 5 euro?", quante("Euro", lambda v: v > 5)), ("spesa media di dicembre", media("Euro", mese(12))), ("quanto spende in media al mese Ada?", ogni("Euro", "Giorno", "mese")), "quante volte va al bar in media al mese?", ("La spesa più grossa di novembre?", estremi("Euro", mese(11))))

tab("frigo", "word", "Temperature dei frigoriferi", "Data|Frigo 1|Frigo 2|Cella", ["1/12/2026|3,8|4,2|-18,5", "2/12/2026|4,1|4,6|-18,1", "3/12/2026|3,6|5,3|-17,4", "4/12/2026|4,0|4,9|-18,8", "5/12/2026|3,9|5,6|-19,0"], "temperature.docx")
d("frigo", ("temperatura media del frigo 2", media("Frigo 2")), ("quante volte il frigo 2 ha superato i 5 gradi?", quante("Frigo 2", lambda v: v > 5)), ("media della cella", media("Cella")), ("quante volte la cella è salita sopra i -18?", quante("Cella", lambda v: v > -18)), ("quale frigo è più freddo in media?", anche(media("Frigo 1")), anche(media("Frigo 2")), anche(media("Cella"))),
  "quante volte è stato fuori norma?", ("il valore più alto del frigo 1", estremi("Frigo 1")), ("quante volte la cella è stata sopra i 18 sotto zero?", quante("Cella", lambda v: v > -18)))

tab("poppate", "word", "Poppate di Leo", "Giorno|Ora|ml", ["10/12|6:00|90", "10/12|10:00|110", "10/12|14:30|100", "10/12|19:00|120", "11/12|6:30|95", "11/12|11:00|115", "11/12|15:00|105", "11/12|20:00|130"], "poppate.docx")
d("poppate", ("quanto latte beve in media a poppata?", media("ml")), ("quanto beve in media al giorno?", ogni("ml", "Giorno", "giorno")), ("quante volte ha bevuto più di 100 ml?", quante("ml", lambda v: v > 100)), "ogni quante ore mangia in media?", ("quanti litri beve in media al giorno?", esatto("0.4325")), ("quanto ha bevuto in media l'11 dicembre?", media("ml", e("Giorno", "11/12"))))

tab("quarta", "excel", "4A", "Alunno|Italiano|Matematica|Inglese|Assenze", ["Bruni Tea|7|6|8|4", "Serra Nino|5|5,5|6|11", "Fosca Lia|9|8,5|9|1", "Neri Ugo|6|4|7|8", "Rinaldi Eva|8|7|7,5|3"], "4A.xlsx")
TRE = ("Italiano", "Matematica", "Inglese")
d("quarta", ("media di matematica della classe", media("Matematica")), ("che media ha Fosca Lia?", riga(e("Alunno", "Fosca Lia"), *TRE)), ("quanti hanno l'insufficienza in matematica?", quante("Matematica", lambda v: v < 6)), ("quanti hanno meno di 6 in italiano?", quante("Italiano", lambda v: v < 6)), ("chi ha la media più bassa?", ognuno(*TRE)),
  ("media delle assenze di chi ha meno di 6 in matematica", media("Assenze", lambda r: fr(r["Matematica"]) < 6)), ("in che materia vanno peggio in media?", *(anche(media(c)) for c in TRE)), ("che media ha Neri in matematica?", riga(e("Alunno", "Neri Ugo"), "Matematica")))

tab("negozio2", "csv", "", "Data|Articolo|Taglia|Prezzo|Quantità", ["1/12/2026|Maglione|M|39,90|2", "1/12/2026|Sciarpa|unica|15,00|3", "2/12/2026|Maglione|L|39,90|1", "3/12/2026|Guanti|M|12,50|4", "3/12/2026|Cappotto|M|129,00|1", "4/12/2026|Sciarpa|unica|15,00|2"], "vendite dicembre.csv")
d("negozio2", ("prezzo medio degli articoli di taglia M", media("Prezzo", e("Taglia", "M"))), ("quanti pezzi vendo in media al giorno?", ogni("Quantità", "Data", "giorno")), ("quanti articoli sopra i 30 euro?", esatto(2)), ("incasso medio al giorno", esatto("93.425")), ("in media quanti maglioni vendo?", media("Quantità", e("Articolo", "Maglione"))),
  ("quante sciarpe vendo in media?", media("Quantità", e("Articolo", "Sciarpa"))))

tab("riunioni", "word", "Riunioni della settimana", "Riunione|Durata|Partecipanti", ["Budget|1h 20m|6", "Lancio|45m|9", "Retrospettiva|50m|5", "Clienti|2h|4"], "riunioni.docx")
d("riunioni", ("durata media delle riunioni", esatto("73.75")), ("quante riunioni hanno più di 5 partecipanti?", quante("Partecipanti", lambda v: v > 5)), ("quanti partecipanti ci sono in media?", media("Partecipanti")), "quante riunioni faccio in media al giorno?", ("quante riunioni durano più di un'ora?", esatto(2)))

# ---------------------------------------------------------------- lunghe, con dentro anche altro
d("emicrania", ("Ho la visita dal neurologo giovedì. Nel file mal di testa.docx ho segnato tutti gli attacchi: quanto durano in media e quante volte l'intensità è stata sopra il 7?", media("Durata (ore)"), quante("Intensità", lambda v: v > 7)))
d("cassa", ("Jack ti ho messo cassa.xlsx sul desktop, sono gli incassi della settimana. Mi serve la media dei contanti e quella della carta, poi te lo dico io come andare avanti", media("Contanti"), media("Carta")))
d("meteo2", ("Sto preparando la relazione per l'associazione, apri meteo.xlsx e dimmi la massima media e la minima più bassa, grazie", media("Max"), estremi("Min")))
d("ospiti", ("Mia sorella vuole sapere se conviene ancora affittare: in prenotazioni.docx quanto ci è entrato in media a prenotazione? E qual è stato il soggiorno più lungo?", media("Totale"), estremi("Notti")))
d("quarta", ("Domani c'è il consiglio di classe. Dal file 4A.xlsx mi tiri fuori la media di inglese, e quanti hanno più di 5 assenze?", media("Inglese"), quante("Assenze", lambda v: v > 5)))
d("reps", ("I've got a meeting with my boss at 3. In q4 sales.csv, what's the average revenue and how many reps are above 20,000?", media("Revenue"), quante("Revenue", lambda v: v > 20000)))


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


conto, gruppo, sbagliate, esempi = collections.Counter(), collections.defaultdict(collections.Counter), [], collections.defaultdict(list)
for quale, (tabella, domanda, vuole) in enumerate(DOMANDE):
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
    gruppo["terzo" if quale >= TERZO else "secondo" if quale >= SECONDO else "primo"][come] += 1
    esempi[come].append((tabella, domanda))
    if male:
        sbagliate.append((tabella, domanda, male, nota[-700:]))
    if "-v" in sys.argv:
        print(f"{come:<32} [{tabella}] {domanda}   {'; '.join(s for _n, _v, s in servono)}")

for tabella, domanda, male, nota in sbagliate:
    print(f"FAIL [{tabella}] {domanda}\n     {'; '.join(male)}\n     {nota!r}")
sapeva = sum(bool(v) for _t, _q, v in DOMANDE)
detto = conto["il numero giusto, imposto"] + conto["il numero giusto, senza imporlo"]
for nome, quanti in gruppo.items():
    print(f"{nome} gruppo, {sum(quanti.values())} domande: " + "; ".join(f"{k}: {n}" for k, n in quanti.most_common()))
print(f"\n{len(DOMANDE)} domande su {len({t for t, _q, _v in DOMANDE})} tabelle: " + "; ".join(f"{k}: {n}" for k, n in conto.most_common()) + f". In {time.perf_counter() - inizio:.1f} s.")
bene = not sbagliate and len(DOMANDE) >= 80 and len({t for t, _q, _v in DOMANDE}) >= 25 and time.perf_counter() - inizio < 60
if "--conta" not in sys.argv and detto < 0.6 * sapeva:   # tacere sempre sarebbe facile
    print(f"FAIL ha risposto solo a {detto} domande su {sapeva} fra quelle che si possono sapere")
    bene = False
print("OK   nessun numero sbagliato" if bene else "FAIL qualcosa non torna")
sys.exit(0 if bene else 1)
