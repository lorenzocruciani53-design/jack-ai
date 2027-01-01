"""Elenchi, sequenze e lettere dal programma (app/elenchi_piccoli.py, 1/1/2027)."""
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_SFONDO="", AMMINISTRATORI="")
os.environ.setdefault("SECRET_KEY", "t")
import pathlib, re, sys, time
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
from app import elenchi_piccoli as E

male = []
def chk(nome, c, extra=""):
    print("OK  " if c else "FAIL", nome, "" if c else repr(extra)[:300])
    male.extend([] if c else [nome])

for chiesto, dentro in {
    "somma questi: 12,50 8,30 45 7,99": "Fa **73,79** (4 numeri).", "somma 12,50 € + 8,30 € + 4 €": "**24,80 €**", "somma 1.200, 350, 50": "**1.600**", "qual è il più grande tra 0,9 e 0,11?": "**0,9** è più grande di 0,11",
    "è più grande 9,11 o 9,9?": "**9,9** è più grande di 9,11", "qual è il minore tra 3 e 2,99": "**2,99**", "i primi 10 numeri primi": "2, 3, 5, 7, 11, 13, 17, 19, 23, 29", "i primi 5 numeri dispari": "1, 3, 5, 7, 9**",
    "numeri primi da 10 a 30": "11, 13, 17, 19, 23, 29", "scrivi i numeri pari da 2 a 30": "26, 28, 30", "multipli di 7 da 1 a 50": "7, 14, 21, 28, 35, 42, 49", "scrivi i numeri da 5 a 1": "5, 4, 3, 2, 1",
    "la sequenza di fibonacci fino a 100": "55, 89**", "conta alla rovescia da 10": "3, 2, 1, 0.", "potenze di 2 fino a 1024": "| 2^10 | 1024 |", "alfabeto al contrario": "Z, V, U, T",
    "codice morse di SOS": "... --- ...", "scrivi ciao in codice morse": "-.-. .. .- ---", "fammi lo spelling di Rossi": "**R** come Roma, **O** come Otranto", "spelling di Ada in inglese": "**A** come Alfa, **D** come Delta",
    "quante vocali ci sono in precipitevolissimevolmente?": "**11**", "quante consonanti in casa?": "**2**: c-s", "quante vocali e quante consonanti ci sono in farfalla?": "**3 vocali** e **5 consonanti**", "quante vocali ci sono in perché?": "**2**: e-e",
    "3 ore e 20 minuti in minuti": "**200 minuti**", "1 ora e 90 minuti": "**2 ore e 30 minuti**", "2 kg e 300 grammi in grammi": "**2.300 grammi**", "quanto fa 5 diviso 0?": "Non si può", "-5 + 3": "**−2**", "18 diviso 4 con resto": "**4 con resto 2**",
    "(12+8)*3-10:2": "**55**", "quanto fa (3,5 + 1,5) x 4?": "**20**", "{[(2+3)*4]-5}:3": "**5**", "2(3+4)-1": "**13**", "(1+2)/7": "circa **0,4286**", "2 alla 10": "**1.024**",
    "togli gli spazi doppi: ciao   come   stai": "\nciao come stai\n", "metti in ordine di data: 3/5/2026, 1/2/2025, 12/12/2024": "12/12/2024\n1/2/2025\n3/5/2026", "metti in ordine di data dalla più recente: 1/2/2025, 3/5/2026": "3/5/2026\n1/2/2025",
}.items():
    r = E.risposta(chiesto)
    chk(chiesto[:60], dentro in r, r)
for altro in ("(06) 1234567", "chiama (333) 12-34-56", "(1+2)/0", "sala (2) 4-5", "media di 12 e 15", "somma", "somma 12.50, 8,30, 4", "somma 5 e 3", "conta fino a 10", "quante vocali ci sono nell'alfabeto?", "metti in ordine di data: 32/1/2026, 1/2/2025", "i numeri da 1 a 90000", "che cos'è il codice morse?",
              "come si scrive una lettera in morse", "numeri da chiamare", "qual è il più grande tra Roma e Milano?", "i primi 10 presidenti", "elenca i numeri da 1 a 10 e spiega perché", None, 7, ""):
    chk(f"non e' sua: {altro!r}", E.risposta(altro) == "", E.risposta(altro))
frasi = set()
for f in [*RADICE.glob("scripts/**/*.json"), *RADICE.glob("app/manuale_dati/*.json")]:
    frasi |= set(re.findall(r'"((?:[^"\\]|\\.){8,200})"', f.read_text(encoding="utf-8", errors="replace")))
t = time.process_time()
prese = [x for x in frasi if E.risposta(x)]
chk(f"su {len(frasi)} frasi vere ne prende poche", len(prese) < 25, prese[:12])
print("   ", prese[:12])
t = time.process_time()
for x in ("somma " + "1 " * 700, "somma " + "1, " * 480 + "x", "metti in ordine di data " + "1/1/2025 " * 150 + "x", "scrivi" + " " * 3900 + "x", "togli gli spazi doppi:" + " " * 3900, "a " * 700 + "in codice morse", "quante vocali ci sono in " + "a" * 1400):
    E.risposta(x)
chk("i testi strani non lo rallentano", time.process_time() - t < 2, time.process_time() - t)
for detto, atteso in {"mezzo chilo di farina in grammi": "**500 grammi**", "un quarto d'ora in secondi": "**900 secondi**", "due ore e mezza più quaranta minuti": "**3 ore e 10 minuti**", "3 chili e mezzo in grammi": "**3.500 grammi**",
                      "2 litri e un quarto in ml": "**2.250 ml**", "90 minuti in ore": "**1 ora e 30 minuti**, cioè 1,5 ore", "un giorno e mezzo in ore": "**36 ore**", "quanto fa un terzo più un quarto": "7/12", "quanto fa meno cinque più tre": "**−2**"}.items():
    chk(f"a voce: {detto}", atteso in E.risposta(detto), E.risposta(detto))
for zitto in ("un litro in chili", "un metro in piedi", "mezzo litro d'acqua al giorno basta?", "2 ore meno 3 ore", "un'ora in centro", "due giorni in montagna", "un metro in più", "3 litri in macchina", "un terzo in più"):
    chk(f"a voce, zitto: {zitto}", E.risposta(zitto) == "", E.risposta(zitto))
print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
