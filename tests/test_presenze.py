"""Chi c'e' e chi manca, giorno per giorno (app/presenze.py, 1/1/2027): i numeri segnati sulle ferie, un turno solo, «almeno tre giorni», due tabelle nello stesso foglio.
Il resto sta in test_fogli_a_giorni.py. Il programma dice «esatti»: dove non si sa, la nota non c'e'. Nomi inventati."""
import datetime
import io
import random
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from casa_finta import fine, ver  # noqa: E402

import openpyxl  # noqa: E402

from app import presenze as P, ufficio as U  # noqa: E402

G = range(1, 32)


def letto(righe, titolo="Foglio1") -> str:
    w = openpyxl.Workbook()
    s = w.active
    s.title = titolo
    for r in righe:
        s.append(r)
    b = io.BytesIO()
    w.save(b)
    return U.testo_excel(io.BytesIO(b.getvalue()), 9_000_000)[0]


def segni(**s):
    """g3="F": il 3."""
    return [s.get(f"g{i}") for i in G]


def nota(chiesto, righe, titolo="Foglio1", prima=()):
    return P.nota({"detti_prima": [("user", t) for t in prima]}, chiesto, {"x": letto(righe, titolo)})


# 1. un numero nelle caselle: le ore fatte, o un segno sulle ferie?
def ferie(uno, due, *sopra):
    return [*[[s] for s in sopra], ["Nome", "Reparto", *G], ["Ada Conti", "Bar", *segni(g15=uno, g16=uno)], ["Ugo Persi", "Bar", *segni(g16=due)], ["Tea Marrani", "Bar", *segni()]]


CHI = "chi manca il 15?"
for uno, due, titolo in ((1, 1, "Ferie gennaio"), (8, 8, "Ferie gennaio"), (8, 4, "Ferie e permessi gennaio"), (1, 1, "Assenze gennaio"), (1, 0.5, "Malattie gennaio"), (7.5, 7.5, "Ferie gennaio")):
    x = nota(CHI, ferie(uno, due), titolo)
    ver(f"15 Ada Conti ({uno})" in x and "16 Ada Conti" in x and "Il minimo e' 1: 16 ne resta 1 (Tea Marrani)" in x and "nessuno" not in x and "= assente" in x, f"«{titolo}», {uno} e {due}: il numero vuol dire che non c'è", x)
x = nota("ci sono giorni che al bar restano in meno di due?", ferie(1, 1, "Ferie gennaio 2027"))
ver("uno solo. sabato 16 " not in x and "sabato 16 ne resta 1 (Tea Marrani)" in x and "nessun giorno" in x, "anche col titolo scritto sopra, e il sabato a parte", x)
ORE = [["Nome", *G], *[[n, *[8 if (g + i) % 7 > 1 else None for g in G]] for i, n in enumerate(("Ada Conti", "Ugo Persi", "Tea Marrani"))]]
ver(nota(CHI, ORE, "Ferie gennaio") == "", "«Ferie», ma ci sono numeri quasi dappertutto: zitti", nota(CHI, ORE, "Ferie gennaio"))
ver(nota(CHI, ferie(1, 0), "Ferie gennaio") == "", "uno zero fra i segni delle ferie: zitti")
ver(nota(CHI, ferie(1, 1), "Gennaio") == "", "pochi numeri, e il titolo non dice che cosa sono: zitti", nota(CHI, ferie(1, 1), "Gennaio"))
ver(nota(CHI, [["Nome", *G], ["Ada Conti", *segni(g1="P", g2=8)], ["Ugo Persi", *segni(g1="P")]], "Ferie e turni gennaio") == "", "turni e ferie insieme, con qualche numero: zitti")
MENO = "ci sono giorni in cui restano in meno di due?"
for titolo, sopra in (("Ore gennaio", ()), ("Presenze gennaio", ()), ("Turni gennaio", ()), ("Gennaio", ()), ("Foglio1", ("Ore lavorate, gennaio",)), ("Ore gennaio", ("F = ferie   M = malattia",))):
    x = nota(MENO, [*[[s] for s in sopra], *ORE], titolo)
    ver("Giorni con meno di 2: sono" in x and "; 7 ne resta 1 (Tea Marrani)" in x and "assente" not in x, f"«{titolo}» {sopra}: i numeri restano ore fatte", x)
x = nota(MENO, [["Nome", *G], ["Ada Conti", *segni(g2=4, g9=4)], ["Ugo Persi", *segni(g2=4)], ["Tea Marrani", *segni(g9=4)]], "Ore gennaio")
ver("2 ne restano" not in x and "1 non c'e' nessuno" in x, "chi fa poche ore: il titolo dice che sono ore", x)
x = nota(CHI, [["1 = ferie"], *ferie(1, 1)], "Gennaio")
ver("15 Ada Conti (1)" in x and "1 = ferie" in x, "se lo dice la legenda vale la legenda", x)

# 2. la mattina, il pomeriggio, la notte
TURNI = [["Turni gennaio 2027"], ["Nome", "Reparto", *G], ["Ada Conti", "Banco", *(["M", "P", "R"] * 11)[:31]], ["Ugo Persi", "Banco", *(["P", "M", "R"] * 11)[:31]], ["Tea Marrani", "Banco", *(["M", "R", "P"] * 11)[:31]]]
x = nota("ci sono giorni in cui la mattina al banco restano in meno di due?", TURNI, "Turni")
ver("Banco, la mattina, 3 persone" in x and "sono 20. sabato 2 ne resta 1 (Ugo Persi), non ci sono Ada Conti (P), Tea Marrani (R); domenica 3 non c'e' nessuno" in x and "venerdì 1 " not in x and "Contata solo la mattina" in x, "la mattina si contano solo le M", x)
x = nota("quando il pomeriggio al banco non c'è nessuno?", TURNI, "Turni")
ver("Banco, il pomeriggio" in x and "nessun giorno" in x and "Ne restano sempre 1" in x, "il pomeriggio solo le P", x)
x = nota("al banco la mattina e il pomeriggio restano in meno di due?", TURNI, "Turni")
ver(x.count("Giorni con meno di 2") == 2 and "Contata solo la mattina" in x and "Contata solo il pomeriggio" in x, "tutti e due: due conti", x)
x = nota("how many people are on the morning shift, any day with fewer than two?", TURNI, "Turni")
ver("la mattina, 3 persone" in x, "detto in inglese", x)
ver(nota("la sera al banco restano in meno di due?", TURNI, "Turni") == "", "la sera non c'è nel foglio: zitti", nota("la sera al banco restano in meno di due?", TURNI, "Turni"))
CON_G = [["Turni gennaio 2027"], ["Nome", *G], ["Ada Conti", *(["M", "G", "R"] * 11)[:31]], ["Ugo Persi", *(["P", "M", "G"] * 11)[:31]]]
ver(nota("la mattina restano in meno di due?", CON_G, "Turni") == "" and "G = giornata" in nota(MENO, CON_G, "Turni"), "chi fa la giornata intera: la mattina non si sa, il giorno sì")
CON_S = [["Turni gennaio 2027"], ["Nome", *G], ["Ada Conti", *(["M", "P", "N", "S", "R"] * 7)[:31]], ["Ugo Persi", *(["N", "S", "R", "M", "P"] * 7)[:31]]]
ver(nota("la sera restano in meno di due?", CON_S, "Turni") == "" and "Contata solo la notte" in nota("la notte restano in meno di due?", CON_S, "Turni"), "M, P, N e S: la S può essere lo smonto, la N è la notte")
x = nota("la sera restano in meno di due?", [["A = apertura mattina   C = chiusura sera   R = riposo"], ["Nome", *G], ["Ada Conti", *(["A", "C", "R"] * 11)[:31]], ["Ugo Persi", *(["C", "C", "A"] * 11)[:31]]], "Turni gennaio")
ver("Contata solo la sera" in x and "; 3 non c'e' nessuno" in x and " 2 ne restano" not in x, "con la legenda vale quello che dice la legenda", x)
TUTTO = nota("ci sono giorni in cui al banco restano in meno di due?", TURNI, "Turni")
for chiesto, prima in (("stamattina ho rifatto i turni: ci sono giorni in cui al banco restano in meno di due?", ()), ("buona sera, ci sono giorni in cui al banco restano in meno di due?", ()), ("ci sono giorni in cui al banco restano in meno di due? mi serve entro sera", ()),
                       ("ci sono giorni in cui al banco restano in meno di due? domattina li dico a tutti", ()), ("ci sono giorni in cui al banco restano in meno di due?", ("sposta la riunione del mattino alle 11",)), ("sì, quello", ("ci sono giorni in cui al banco restano in meno di due?",))):
    x = nota(chiesto, TURNI, "Turni", prima)
    ver(x == TUTTO and "sono 10. domenica 3 ne resta 1" in x and "Contata solo" not in x, f"«{chiesto[:70]}» {prima[:1]}: tutto il giorno, come prima", x)
for chiesto in ("ci sono giorni in cui al banco restano in meno di due? Domani mattina lo dico al capo", "Di mattina siamo pochi. Ci sono giorni in cui al banco restano in meno di due?"):
    ver(nota(chiesto, TURNI, "Turni") == "", f"«{chiesto}»: di tutto il giorno o della mattina? zitti", nota(chiesto, TURNI, "Turni"))
ver("la mattina, 3 persone" in nota("e la mattina?", TURNI, "Turni", ("ci sono giorni in cui al banco restano in meno di due?",)), "«e la mattina?», chiesto dopo")
F_MATTINA = [["Nome", "Reparto", *G], ["Ada Conti", "Bar", *segni(g5="F")], ["Ugo Persi", "Bar", *segni()]]
ver("5 ne resta 1 (Ugo Persi), manca Ada Conti (F)" in nota("la mattina al bar restano in meno di due?", F_MATTINA, "Ferie gennaio"), "nel foglio delle ferie chi è in ferie manca anche la mattina")
ver(nota("la mattina al bar restano in meno di due?", [["F = ferie   FM = ferie di mattina"], ["Nome", "Reparto", *G], ["Ada Conti", "Bar", *segni(g5="FM", g6="F")], ["Ugo Persi", "Bar", *segni()]], "Ferie gennaio") == "", "mezze giornate di ferie: la mattina non si sa")

caso, sbagliati = random.Random(27), []   # lo stesso conto in un altro modo
for prova in range(150):
    gente = [[caso.choice("MPNR") if caso.random() < 0.85 else None for _ in G] for _ in range(caso.randint(3, 7))]
    gente[0][:4] = list("MPNR")
    soglia, (turno, sigla) = caso.randint(1, 3), caso.choice((("la mattina", "M"), ("il pomeriggio", "P"), ("la notte", "N")))
    x = nota(f"ci sono giorni che {turno} siamo in meno di {soglia}?", [["Turni gennaio 2027"], ["Nome", *G], *[[f"Persona {'abcdefg'[i]}", *s] for i, s in enumerate(gente)]], "Turni")
    attesi = [g for g in G if sum(s[g - 1] == sigla for s in gente) < soglia]
    primo = x.split(f"Giorni con {'nessuno' if soglia == 1 else f'meno di {soglia}'}: ", 1)[-1].split("\n")[0]
    detti = [int(n) for n in re.findall(r"(?:lunedì|martedì|mercoledì|giovedì|venerdì|sabato|domenica) (\d+)", primo)]
    quanti = int(n[1]) if (n := re.match(r"sono (\d+)", primo)) else 1 if primo.startswith("uno solo") else 0
    if quanti != len(attesi) or detti != attesi[:16]:
        sbagliati.append((prova, turno, soglia, attesi, x[:900]))
ver(not sbagliati, "150 fogli di turni a caso: gli stessi giorni contati in un altro modo", sbagliati[:1])

for legenda, sigla, atteso in (("A = apertura   C = chiusura", "C", "nessun giorno"), ("M = mattina   C = chiuso", "C", "uno solo. 3 non c'e' nessuno")):
    x = nota("ci sono giorni in cui non c'è nessuno?", [[legenda], ["Nome", *G], *[[n, *[sigla if g == 3 else legenda[0] for g in G]] for n in ("Ada Conti", "Ugo Persi")]], "Turni gennaio")
    ver(atteso in x, f"{legenda}: chi chiude lavora, il giorno chiuso no", x)

# 3. un numero di giorni non e' un numero di persone
FERIE = [["Nome", "Reparto", *G], ["Ada Conti", "Bar", *segni(g4="F", g5="F", g6="F")], ["Ugo Persi", "Bar", *segni(g6="F")], ["Tea Marrani", "Sala", *segni(g6="F", g7="F")], ["Nora Salvi", "Sala", *segni()]]
for chiesto in ("chi ha almeno tre giorni di ferie?", "chi ha fatto meno di due giorni di ferie questo mese?", "chi ha meno di 2 ferie a gennaio?", "aggiungi a Ugo almeno due giorni di ferie dal 20", "chi fa meno di 3 turni?", "chi ha lavorato almeno 8 ore?", "chi ha almeno due o tre giorni di ferie?", "who has at least three days off?"):
    ver(nota(chiesto, FERIE, "Ferie gennaio") == "", f"«{chiesto}»: non si contano le persone", nota(chiesto, FERIE, "Ferie gennaio"))
for chiesto, quanti in (("ci sono giorni con meno di due persone?", 2), ("siamo sempre almeno in tre?", 3), ("almeno tre al giorno ci sono sempre?", 3), ("in almeno due giorni restano in meno di 3?", 3), ("restano sempre almeno due giorno per giorno?", 2), ("ci sono almeno due di turno tutti i giorni?", 2), ("ogni tanto siamo in meno di due ore di punta comprese?", 0), ("at least two people every day?", 2)):
    x = nota(chiesto, FERIE, "Ferie gennaio")
    ver(f"In tutto, 4 persone (Ada Conti, Ugo Persi, Tea Marrani, Nora Salvi). Giorni con meno di {quanti}: uno solo. 6 ne resta 1" in x if quanti else "Giorni con meno di" not in x, f"«{chiesto}»: {quanti or 'nessun numero di'} persone", x)
x = nota("ci sono giorni in cui nessuno è in ferie?", FERIE, "Ferie gennaio")
ver("Giorni con nessuno" not in x and "4 Ada Conti (F)" in x and "Giorni con nessuno" in nota("ci sono giorni in cui non c'è nessuno?", FERIE, "Ferie gennaio"), "«nessuno in ferie» non è «non c'è nessuno»", x)
x = nota("ci sono giorni con almeno 2 assenti?", FERIE, "Ferie gennaio")
ver("Giorni con meno di" not in x and "6 Ada Conti (F), Ugo Persi (F), Tea Marrani (F)" in x, "«almeno 2 assenti» sono quelli che mancano: l'elenco, e nessun conto di chi resta", x)

# 4. la data dell'aggiornamento non e' il mese del foglio
for sopra, atteso in ((("Ferie gennaio 2027", "Aggiornato al 28 dicembre 2026"), "lunedì 4 "), (("Ferie", "Aggiornato al 28 dicembre 2026"), " 4 "), (("Ferie gennaio 2027", "Roma, 28/12/2026"), "lunedì 4 "), (("Ferie dal 1° al 31 gennaio 2027",), "lunedì 4 "), (("Ferie dicembre 2026",), "venerdì 4 "), (("Ferie aggiornate", "Gennaio 2027"), "lunedì 4 "), (("Ferie squadra 2 gennaio 2027",), "lunedì 4 "), (("Ferie", "Versione 3 - gennaio 2027"), "lunedì 4 ")):
    x = nota("chi manca?", [*[[s] for s in sopra], *FERIE])
    ver(f"giorno per giorno:{atteso if atteso[0] == ' ' else ' ' + atteso}Ada Conti (F)" in x, f"{sopra}: i giorni della settimana", x)

# 5. due tabelle nello stesso foglio
DUE = [["CUCINA"], ["Nome", *G], ["Ada", *segni(g15="F")], ["Ugo", *segni(g16="F")], [], ["SALA"], ["Nome", *G], ["Pia", *segni(g15="F")], ["Tea", *segni()]]
x = nota("quando in cucina restano in meno di due?", DUE, "Ferie")
ver("tabella «CUCINA»" in x and "- Cucina, 2 persone (Ada, Ugo)" in x and "Pia" not in x and "In tutto" not in x, "in cucina: la tabella della cucina, e basta", x)
x = nota("ci sono giorni che restano in meno di due?", DUE, "Ferie")
ver("tabella «CUCINA»" in x and "- Cucina, 2 persone (Ada, Ugo)" in x and "tabella «SALA»" in x and "- Sala, 2 persone (Pia, Tea)" in x and "In tutto" not in x, "di tutte e due si dice quale", x)
for nome, uno, due in (("scritti minuscoli", "Cucina", "Sala"), ("coi due punti", "Cucina:", "Sala:"), ("col mese", "Turni cucina gennaio 2027", "Turni sala gennaio 2027")):
    x = nota("ci sono giorni che restano in meno di due?", [[uno], *DUE[1:5], [due], *DUE[6:]], "Ferie")
    ver("- Cucina, 2 persone (Ada, Ugo)" in x and "- Sala, 2 persone (Pia, Tea)" in x, f"i titoli {nome}", x)
x = nota("chi manca a febbraio?", [["Gennaio 2027"], ["Nome", *G], ["Ada", *segni(g5="F")], ["Ugo", *segni()], ["Febbraio 2027"], ["Nome", *range(1, 29)], ["Ada", *segni(g2="F")[:28]], ["Ugo", None]], "Ferie")
ver("tabella «Febbraio 2027»" in x and "martedì 2 Ada (F)" in x and "Gennaio" not in x and " 5 Ada" not in x, "due mesi: quello chiesto, coi suoi giorni della settimana", x)
x = nota("ci sono giorni che restano in meno di due?", [["Aggiornato al 28 dicembre 2026"], ["Nome", *G], ["Ada", *segni(g5="F")], ["Ugo", *segni(g6="F")], ["Nome", *G], ["Pia", *segni(g5="F")], ["Tea", *segni()]], "Ferie")
ver("1a tabella" in x and "2a tabella" in x and "(Ada, Ugo)" in x and "(Pia, Tea)" in x, "senza titoli: la prima e la seconda", x)
ver(nota("ci sono giorni che restano in meno di due?", [["Ferie gennaio"], ["Nome", *G], ["Ada", *segni(g5="F")], ["Ugo", *segni()], ["Cucina"], ["Nome", *G], ["Pia", *segni(g5="F")], ["Tea", *segni()]], "Gennaio").count("Ada") == 0, "«Cucina» può essere una persona senza segni o un titolo: di quella tabella zitti")
SOLO_F = [["Nome", "Reparto", *G], ["Ada Conti", "Bar", *segni(g15="F")], ["Ugo Persi", "Bar", *segni(g16="F")]]
PRIMA = nota("quando al bar restano in meno di due?", SOLO_F, "Ferie gennaio")
ver("Bar, 2 persone (Ada Conti, Ugo Persi)" in PRIMA and "sono 2. 15 " in PRIMA, "una tabella sola", PRIMA)
for nome, sotto in (("i telefoni", [["Contatti"], ["Nome", "Ruolo", "Telefono", "Mail"], ["Ada Conti", "Barista", 333111, "ada@x.it"], ["Ugo Persi", "Barista", 333222, None]]), ("i telefoni, in due colonne", [["Nome", "Telefono"], ["Ada Conti", 333111], ["Ugo Persi", 333222]]),
                    ("i turni spiegati", [["Turno", "Orario"], ["Mattina", "6-14"], ["Sera", "14-22"]]), ("il riepilogo", [["RIEPILOGO"], ["Dipendente", "Maturate", "Godute", "Residue"], ["Ada Conti", 26, 1, 25], ["Ugo Persi", 26, 1, 25]])):
    x = nota("quando al bar restano in meno di due?", [*SOLO_F, [], *sotto], "Ferie gennaio")
    ver(x == PRIMA, f"sotto ci sono {nome}: il conto resta quello", x)
COM_ERA = letto([*SOLO_F, ["Contatti"]], "Ferie gennaio") + "\nNome | Ruolo | 1: Telefono | 2: Mail\nAda Conti | Barista | 1: 333111 | 2: ada@x.it"
ver(P.nota({}, "quando al bar restano in meno di due?", {"x": COM_ERA}) == PRIMA, "anche letto da un programma del PC non ancora aggiornato", P.nota({}, "quando al bar restano in meno di due?", {"x": COM_ERA}))
x = nota("ci sono giorni in cui restano in meno di tre?", [["Ruolo", "Nome", *G], ["Operatore", "Ada Conti", *segni(g5="F")], ["Addetto", "Ugo Persi"], ["Volontario", "Tea Marrani", *segni(g5="F")], ["Dipendente", "Nora Salvi"]], "Ferie gennaio")
ver("In tutto, 4 persone (Ada Conti, Ugo Persi, Tea Marrani, Nora Salvi)" in x and "uno solo. 5 ne restano 2 (Ugo Persi, Nora Salvi)" in x, "«Addetto | Ugo Persi» è una persona, non i titoli di un'altra tabella", x)
x = nota("quando al bar restano in meno di due?", [*SOLO_F, ["SALA"], ["Nome", "Reparto"], ["Tea Marrani", "Sala", *segni(g3="F")]], "Ferie gennaio")
ver("Bar, 2 persone (Ada Conti, Ugo Persi)" in x and "sono 2. 15 " in x, "i titoli ripetuti a metà non sono una persona né un'altra tabella", x)
ver("Sala, 1 persone" in nota("chi manca in sala?", [*SOLO_F, ["Nome", "Reparto"], ["Tea Marrani", "Sala", *segni(g3="F")]], "Ferie gennaio"), "e chi viene dopo è nel conto")

# 6. testi qualunque, e in fretta
da = time.perf_counter()
for t in ("almeno tre " * 3000, "meno di due o " * 3000, "la mattina " * 3000, "almeno 3 inter" * 3000):
    P.nota({}, t, {"x": COM_ERA})
TANTE = "[Foglio: Turni gennaio 2027]\nNome | Reparto | " + " | ".join(map(str, G)) + "\n" + "\n".join(f"Persona{i} Verdi | Banco | " + " | ".join(f"{g}: {'MP'[(i + g) % 2]}" for g in G) for i in range(590))
ver("la mattina, 590 persone" in P.nota({}, "la mattina al banco restano in meno di 3?", {"x": TANTE}) and time.perf_counter() - da < 3, "590 persone in un momento", time.perf_counter() - da)
ver(datetime.date(2027, 1, 4).weekday() == 0, "il 4 gennaio 2027 è lunedì")
from app import presenze as _P  # noqa: E402
ver(_P.serve({}, "Fammi vedere se qualche giorno manca gente in reparto") and not _P.serve({}, "Manca la data nel foglio"), "«manca gente»")   # 2/1/2027
fine()
