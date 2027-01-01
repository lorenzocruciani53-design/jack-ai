"""Un piano di otto settimane che finisce col giorno della gara: le date le aveva scritte l'AI a memoria, partendo dalla settimana dopo (1/1/2027).
Qui le conta il programma, e nella tabella ci mette quelle. E le volte che non si sa da quando si parte: allora non si dice niente."""
import copy
import datetime
import random

from casa_finta import fine, ver

from app import piano_a_settimane as P

OGGI, D = datetime.date(2027, 1, 1), datetime.date
PIANO = [("Corsa facile, 5 km", "Ripetute, 4 volte 400 metri", "Lungo, 9 km"), ("Corsa facile, 6 km", "Ripetute, 5 volte 400 metri", "Lungo, 10 km"), ("Corsa facile, 7 km", "Salite, 8 volte 100 metri", "Lungo, 12 km"), ("Corsa facile, 5 km", "Corsa facile, 4 km", "Lungo, 8 km"),
         ("Corsa facile, 7 km", "Ripetute, 4 volte 1000 metri", "Lungo, 14 km"), ("Corsa facile, 8 km", "Salite, 10 volte 100 metri", "Lungo, 16 km"), ("Corsa facile, 6 km", "Ripetute, 3 volte 1000 metri", "Lungo, 11 km"), ("Corsa facile, 5 km", "Corsa facile, 3 km", "GARA, 21 km")]


def scritto(piano=PIANO, giorni=("Martedì", "Venerdì", "Domenica")):
    return "[Pagina 1]\nMEZZA MARATONA IN OTTO SETTIMANE\nGruppo podistico Passo Lento - allenatore Fulvio Verdolini, 333 5550711\n" + "\n".join(
        f"SETTIMANA {n}\n" + "\n".join(f"{g}: {x}" for g, x in zip(giorni, s)) + ("\n\n[Pagina 2]" if n == 4 else "") for n, s in enumerate(piano, 1)) + "\n\nBuona corsa a tutti!"


DOC = scritto()
CHIEDE = ("Mi sono iscritto alla mezza maratona di domenica 21 marzo 2027 e mi hanno dato un piano di otto settimane, è piano mezza maratona, un PDF nei Download, però c'è scritto solo settimana 1, settimana 2 e così via, e l'ottava finisce col giorno della gara. Mi fai un Excel sul desktop con le date "
          "vere? Una riga per ogni allenamento, col giorno della settimana, la data e che cosa devo fare. Il venerdì però faccio tardi al lavoro, quelli del venerdì spostameli tutti al giovedì. E domenica 14 febbraio ho un battesimo, quella volta corro il sabato.")


def conta(chiede, doc=DOC, oggi=OGGI):
    return P.conta(P.leggi(doc), chiede, oggi)


def giorni(c):
    return [r[0] for r in c["righe"]] if c else None


s = {}
n = P.nota(s, CHIEDE, {"Download/piano mezza maratona.pdf": DOC}, OGGI)
VERE = giorni(s["piano_datato"])
ver(len(VERE) == 24 and VERE[:3] == [D(2027, 1, 26), D(2027, 1, 28), D(2027, 1, 31)] and VERE[-1] == D(2027, 3, 21) and D(2027, 2, 13) in VERE and D(2027, 2, 14) not in VERE and {d.weekday() for d in VERE} == {1, 3, 5, 6}, "il piano della gara", n)
ver("- sabato 13 febbraio 2027: Lungo, 12 km (settimana 3)" in n and "Sono 24 righe" in n and n in s["letti_pc"] and "non l'ho applicato" not in n, "e le righe pronte", n)

for nome, chiede, prime, quante in (
        ("da quando parte", "Comincio lunedì 11 gennaio: mi fai il calendario con le date?", [D(2027, 1, 12), D(2027, 1, 15), D(2027, 1, 17)], 24),
        ("la prima settimana", "La settimana 1 parte dal 4 gennaio 2027, mi metti le date?", [D(2027, 1, 5), D(2027, 1, 8), D(2027, 1, 10)], 24),
        ("tutti spostati di un giorno", "Parto il 4/1/2027, mi fai le date? Sposta quelli del martedì al lunedì.", [D(2027, 1, 4), D(2027, 1, 8), D(2027, 1, 10)], 24),
        ("al posto di", "Inizio lunedì 4 gennaio, mi servono le date. Al posto del venerdì lo faccio il mercoledì.", [D(2027, 1, 5), D(2027, 1, 6), D(2027, 1, 10)], 24),
        ("il giorno prima", "Parto il 4 gennaio, mi fai le date? Domenica 10 gennaio ho un pranzo, quella volta lo faccio il giorno prima.", [D(2027, 1, 5), D(2027, 1, 8), D(2027, 1, 9)], 24),
        ("quella volta niente", "Parto il 4 gennaio, mi fai le date? Domenica 10 gennaio ho un pranzo, quella volta salto.", [D(2027, 1, 5), D(2027, 1, 8), D(2027, 1, 12)], 23),
        ("spostato dopo", "Parto il 4 gennaio, mi fai le date? Martedì 5 gennaio non posso, lo faccio il mercoledì.", [D(2027, 1, 6), D(2027, 1, 8), D(2027, 1, 10)], 24)):
    c = conta(chiede)
    ver(c and giorni(c)[:3] == prime and len(c["righe"]) == quante and not c["da_fare"], nome, c and (giorni(c)[:4], c["da_fare"]))
CORTO = scritto([*PIANO[:3], ("Corsa facile, 5 km", "Riposo", "GARA 10 km")])
INIZIO = [D(2027, 2, 9), D(2027, 2, 12), D(2027, 2, 14)]   # quattro settimane fino a domenica 7 marzo
for chiede, prime in (("La gara è domenica 7 marzo, mettimi le date", INIZIO), ("La gara è domenica 7 marzo e quelli del venerdì spostali al giovedì, con le date", [D(2027, 2, 9), D(2027, 2, 11), D(2027, 2, 14)]), ("Domenica 7 marzo c'è la gara: mi metti le date?", INIZIO), ("Mi sono iscritto alla maratona del 7 marzo, mi metti le date?", INIZIO),
                      ("La gara è il 7 marzo, ma domenica 21 febbraio ho un battesimo: quella volta il lungo lo faccio il sabato. Metti le date", INIZIO), ("Comincio lunedì prossimo, mi metti le date?", [D(2027, 1, 5), D(2027, 1, 8), D(2027, 1, 10)]), ("Parto da lunedì, mi metti le date?", [D(2027, 1, 5), D(2027, 1, 8), D(2027, 1, 10)])):
    c = conta(chiede, CORTO)
    ver(c and giorni(c)[:3] == prime and len(c["righe"]) == 11 and not c["da_fare"] and ("battesimo" not in chiede or D(2027, 2, 20) in giorni(c) and D(2027, 2, 21) not in giorni(c)), f"non c'e' dubbio: {chiede}", c and (giorni(c), c["da_fare"]))
ver(conta("Comincio lunedì prossimo, mi metti le date?", CORTO, D(2027, 1, 3)) is None, "di domenica «lunedì prossimo» non si sa qual e'")
ver(giorni(conta("Parto il 15 gennaio, mi metti le date?", scritto([("Spalle", "Gambe"), ("Petto", "Dorso")], ("Venerdì", "Domenica")))) == [D(2027, 1, 15), D(2027, 1, 17), D(2027, 1, 22), D(2027, 1, 24)], "parte il 15, e prima del 15 non c'era niente")
TABELLA = "| Settimana | Martedì | Venerdì |\n|---|---|---|\n| 1 | Spalle | Gambe |\n| 2 | Petto | riposo |\n| 3 | Dorso | Braccia |"
ver(giorni(conta("Parto il 4 gennaio: le date?", TABELLA)) == [D(2027, 1, 5), D(2027, 1, 8), D(2027, 1, 12), D(2027, 1, 19), D(2027, 1, 22)], "un piano in tabella, col riposo", conta("Parto il 4 gennaio: le date?", TABELLA))
ver(P.leggi("Settimana 1\nLunedì - Storia, capitoli 1 e 2\ne il riassunto\nGiovedì - Riposo\nSettimana 2\nLunedì - Geografia") == [[(0, "Storia, capitoli 1 e 2 e il riassunto")], [(0, "Geografia")]], "la riga andata a capo",
    P.leggi("Settimana 1\nLunedì - Storia, capitoli 1 e 2\ne il riassunto\nGiovedì - Riposo\nSettimana 2\nLunedì - Geografia"))

for nome, chiede, doc in (
        ("non si sa da quando", "mi fai un Excel con le date vere?", DOC), ("non vuole le date", "Mi riassumi il piano? La gara è domenica 21 marzo 2027, e l'ultima settimana finisce lì.", DOC), ("la gara e' di sabato", "La gara è sabato 20 marzo 2027 e l'ultima settimana finisce quel giorno: mi metti le date?", DOC),
        ("il giorno non torna", "La gara è domenica 20 marzo 2027 e l'ultima settimana finisce quel giorno: mi metti le date?", DOC), ("due gare", "La gara è domenica 21 marzo 2027 o domenica 28 marzo 2027, l'ottava finisce col giorno della gara: le date?", DOC),
        ("non dice che finisce li', e nel piano la gara non c'e'", "La gara è domenica 21 marzo 2027, mi metti le date?", DOC.replace("GARA, 21 km", "Lungo, 21 km")), ("nel piano c'e' la gara, e lui parla d'altro", "Domenica 21 marzo 2027 ho un battesimo: mi metti le date?", DOC),
        ("nel piano c'e' l'esame, e lui dice la gara", "La gara è domenica 21 marzo 2027, mi metti le date?", DOC.replace("GARA, 21 km", "ESAME")), ("la gara c'e', ma di sabato", "La gara è il 20 marzo 2027, mi metti le date?", DOC), ("due gare, e nel piano c'e'", "La gara è domenica 21 marzo 2027 o domenica 28 marzo 2027: le date?", DOC),
        ("le settimane cominciano di lunedi'", "Le settimane cominciano lunedì, mi metti le date?", DOC), ("parte il 15, e martedi' 12 c'e' un allenamento", "Parto il 15 gennaio, mi metti le date?", DOC), ("parte a meta' settimana", "Comincio mercoledì 6 gennaio, mi metti le date?", DOC),
        ("manca una settimana", "Comincio lunedì 4 gennaio, mi metti le date?", DOC.replace("SETTIMANA 3", "SETTIMANA 9")), ("due piani insieme", "Comincio lunedì 4 gennaio, mi metti le date?", DOC + "\n" + DOC),
        ("non e' un piano", "Comincio lunedì 4 gennaio, mi metti le date?", "Cara Ines, la settimana 1 è andata bene.\nMartedì sono uscita.\nA presto"), ("vuoto", "Comincio lunedì 4 gennaio, le date?", "")):
    st = {}
    ver(P.nota(st, chiede, {"Download/piano.pdf": doc}, OGGI) == "" and "piano_datato" not in st, f"niente: {nome}", st)
for nome, chiede in (("il venerdi' non posso, e basta", "Parto il 4 gennaio, mi fai le date? Il venerdì non posso."), ("un impegno, e non dice dove", "Parto il 4 gennaio, mi fai le date? Domenica 10 gennaio ho un pranzo."),):
    st = {}
    n = P.nota(st, chiede, {"Download/piano.pdf": DOC}, OGGI)
    ver("non l'ho applicato, guardalo tu" in n and st["piano_datato"]["da_fare"], f"lo dice, e non lo decide: {nome}", n[-300:])
    ver(P.metti(st, {"tabella": [["Data", "Che cosa"], ["5/1/2027", "Corsa facile, 5 km"], ["8/1/2027", "Lungo, 9 km"]]})[1:] == ("", ""), f"e la tabella resta la sua: {nome}")


# ------------------------------------------------------------------ nella tabella che sta per scrivere
def nuovo():
    st = {}
    P.nota(st, CHIEDE, {"Download/piano mezza maratona.pdf": DOC}, OGGI)
    return st


def foglio(date, come=lambda d: f"{d.day}/{d.month}/{d.year}"):
    return {"formato": "excel", "fogli": [{"nome": "Allenamenti", "righe": [["Giorno", "Data", "Allenamento"], *([P.GIORNI[d.weekday()], come(d), r[1]] for d, r in zip(date, s["piano_datato"]["righe"]))]}]}


SBAGLIATE = [d - datetime.timedelta(21) for d in VERE]
a, detta, no = P.metti(nuovo(), foglio(SBAGLIATE))
righe = a["fogli"][0]["righe"]
ver(not no and [r[1] for r in righe[1:]] == [f"{d:%d/%m/%Y}" for d in VERE] and [r[0] for r in righe[1:]] == [P.GIORNI[d.weekday()] for d in VERE] and [r[2] for r in righe[1:]] == [r[1] for r in s["piano_datato"]["righe"]], "le date sbagliate diventano quelle vere", righe[:4])
ver("la prima riga e' martedì 26 gennaio 2027, l'ultima domenica 21 marzo 2027" in detta, "e Jack lo sa", detta)
for nome, come, prima in (("a parole", lambda d: f"{d.day} {P._MESI[d.month - 1]} {d.year}", "26 gennaio 2027"), ("col giorno", lambda d: f"{P.GIORNI[d.weekday()]} {d.day} {P._MESI[d.month - 1]}", "martedì 26 gennaio"), ("al contrario", lambda d: d.isoformat(), "2027-01-26"), ("senza l'anno", lambda d: f"{d:%d/%m}", "26/01")):
    a, _x, _no = P.metti(nuovo(), foglio(SBAGLIATE, come))
    ver(a["fogli"][0]["righe"][1][1] == prima, f"scritte come le aveva scritte lei: {nome}", a["fogli"][0]["righe"][1])
a = foglio(VERE, lambda d: f"{d:%d/%m/%Y}")
ver(P.metti(nuovo(), copy.deepcopy(a)) == (a, "", "") and P.fermo(nuovo(), a) == "", "quelle giuste restano com'erano")
a = {"tabella": [foglio(SBAGLIATE)["fogli"][0]["righe"][0], *random.Random(3).sample(foglio(SBAGLIATE)["fogli"][0]["righe"][1:], 24)]}
ver([r[1] for r in P.metti(nuovo(), a)[0]["tabella"][1:]] == [f"{d:%d/%m/%Y}" for d in VERE], "anche mischiate: tornano in fila")
RIGHE = s["piano_datato"]["righe"]
corte = lambda x: x.replace(" volte ", "x").replace(" metri", " m").replace(",", "").replace("GARA 21 km", "Mezza maratona!")  # noqa: E731
b = P.metti(nuovo(), {"tabella": [["Il mio piano"], ["Settimana", "Data", "Che cosa", "Note"], *([r[2], f"{d:%d/%m/%Y}", corte(r[1]), "era il 14" if r[0] == D(2027, 2, 13) else ""] for d, r in zip(SBAGLIATE, RIGHE))]})[0]["tabella"]
ver([r[1] for r in b[2:]] == [f"{d:%d/%m/%Y}" for d in VERE] and b[0] == ["Il mio piano"] and [r[0] for r in b[2:]] == [r[2] for r in RIGHE] and b[2 + VERE.index(D(2027, 2, 13))][3] == "era il 14", "dette con altre parole, col titolo e le note: ogni nota resta alla sua riga", b)
b = {"tabella": [["Data", "Che cosa"]]}
for n in range(1, 9):
    b["tabella"] += [[f"Settimana {n}", ""], *([f"{d:%d/%m/%Y}", r[1]] for d, r in zip(SBAGLIATE, RIGHE) if r[2] == n)]
b = P.metti(nuovo(), b)[0]["tabella"]
ver([r[0] for r in b if "/" in r[0]] == [f"{d:%d/%m/%Y}" for d in VERE] and [k for k, r in enumerate(b) if r[0].startswith("Sett")] == [1 + 4 * n for n in range(8)], "coi titoli delle settimane in mezzo: restano dov'erano", b[:6])
b = foglio(SBAGLIATE)
del b["fogli"][0]["righe"][-1]
st = nuovo()
ver([r[1] for r in P.metti(st, b)[0]["fogli"][0]["righe"][1:]] == [f"{d:%d/%m/%Y}" for d in VERE[:-1]] and P.fermo(st, b) == "", "senza la riga della gara va bene lo stesso")
st = {}
P.nota(st, "Parto il 4 gennaio 2027, mi fai le date? Sposta quelli del venerdì al lunedì.", {"Download/piano.pdf": DOC}, OGGI)
b = P.metti(st, {"tabella": [["Data", "Che cosa"], *([f"{D(2027, 1, 4) + datetime.timedelta(7 * n + g):%d/%m/%Y}", x] for n, x3 in enumerate(PIANO) for g, x in zip((1, 4, 6), x3))]})[0]["tabella"]
ver(b[1:4] == [["04/01/2027", "Ripetute, 4 volte 400 metri"], ["05/01/2027", "Corsa facile, 5 km"], ["10/01/2027", "Lungo, 9 km"]], "non li aveva spostati: adesso si', e in fila", b[:5])
a = foglio(VERE)
del a["fogli"][0]["righe"][5:8]
st = nuovo()
no = P.fermo(st, a)
ver(P.metti(nuovo(), copy.deepcopy(a))[0] == a and no.startswith("NON CREATO") and "mancano 3 righe del piano su 24" in no and P.fermo(st, a) == "", "ne mancano tre: una volta glielo si dice", no)
for nome, a in (("un'altra tabella", {"tabella": [["Cosa", "Data"], ["Scarpe", "3/2/2027"], ["Calze", "4/2/2027"]]}), ("due colonne di date", {"tabella": [["Da", "A", "Che cosa"], *([f"{d:%d/%m/%Y}", f"{d:%d/%m/%Y}", r[1]] for d, r in zip(SBAGLIATE, s["piano_datato"]["righe"]))]}),
                ("le date sono formule", {"tabella": [["Data", "Che cosa"], *([f"=A{k}+2", r[1]] for k, r in enumerate(s["piano_datato"]["righe"], 1))]}), ("un altro programma", {"tabella": [["Data", "Che cosa"], ["3/2/2027", "Visita medica, 5 euro"], ["4/2/2027", "Scarpe, 90 euro"], ["5/2/2027", "Pettorale"]]}),
                ("nessuna data", {"tabella": [["Settimana", "Che cosa"], *([str(r[2]), r[1]] for r in s["piano_datato"]["righe"])]}), ("un testo", {"testo": "Buona gara!"}), ("niente", {})):
    prima = copy.deepcopy(a)
    ver(P.metti(nuovo(), a) == (prima, "", "") and P.fermo(nuovo(), a) == "", f"non si tocca: {nome}")
ver(P.metti({}, foglio(SBAGLIATE))[1:] == ("", "") and P.fermo({}, foglio(SBAGLIATE)) == "" and P.manca({}, "Le date partono da martedì 5 gennaio.") == "", "senza un piano contato non fa niente")
st = nuovo()
no = P.manca(st, "Fatto. Le date partono da martedì 5 gennaio e finiscono con la gara domenica 21 marzo.")
ver("comincia martedì 26 gennaio 2027" in no and P.manca(st, "Le date partono da martedì 5 gennaio.") == "", "la risposta col giorno sbagliato torna indietro una volta", no)
for r in ("Le date partono da martedì 26 gennaio e finiscono con la gara domenica 21 marzo.", "La prima settimana parte lunedì 25 gennaio.", "Il file l'ho fatto oggi, 1 gennaio.", "Domenica 14 febbraio hai il battesimo: il lungo è sabato 13 febbraio.", "", None):
    ver(P.manca(nuovo(), r) == "", f"questa va bene: {r}", P.manca(nuovo(), r))

# duecento piani a caso, rifatti qui col calendario
random.seed(11)
bene = messe = 0
for _ in range(200):
    quali = sorted(random.sample(range(7), random.randint(1, 4)))
    quante = random.randint(2, 12)
    piano = [[f"Cosa {random.choice('abcde')}" for _g in quali] for _n in range(quante)]
    lunedi = D(2027, 1, 4) + datetime.timedelta(7 * random.randint(0, 30))
    ultimo = lunedi + datetime.timedelta(7 * (quante - 1) + quali[-1])
    data = lambda d: f"{P.GIORNI[d.weekday()]} {d.day} {P._MESI[d.month - 1]} {d.year}"  # noqa: E731
    chiede = random.choice((f"Comincio {data(lunedi)}, mi fai il calendario con le date?", f"La gara è {data(ultimo)} e l'ultima settimana finisce col giorno della gara: mi metti le date?"))
    liberi = [g for g in range(7) if g not in quali]
    da, a = (random.choice(quali[:-1]), random.choice(liberi)) if len(quali) > 1 and random.random() < 0.5 else (None, None)
    if da is not None:
        chiede += f" Quelli di {P.GIORNI[da]} spostali al {P.GIORNI[a]}."
    st = {}
    P.nota(st, chiede, {"Documenti/piano.txt": scritto(piano, [P.GIORNI[g].capitalize() for g in quali])}, OGGI)
    giuste = sorted((lunedi + datetime.timedelta(7 * n + (a if g == da else g)), x) for n, s_ in enumerate(piano) for g, x in zip(quali, s_))
    avute = sorted((r[0], r[1]) for r in (st.get("piano_datato") or {"righe": []})["righe"])
    bene += avute == giuste
    if avute == giuste and len(avute) > 2:
        t = {"tabella": [["Data", "Che cosa"], *([f"{r[0] + datetime.timedelta(5):%d/%m/%Y}", r[1]] for r in st["piano_datato"]["righe"])]}
        messe += [tuple(r) for r in P.metti(st, t)[0]["tabella"][1:]] == [(f"{r[0]:%d/%m/%Y}", r[1]) for r in st["piano_datato"]["righe"]]
    else:
        messe += 1
ver(bene == 200, "duecento piani giusti", bene)
ver(messe == 200, "e duecento tabelle raddrizzate", messe)
fine()
