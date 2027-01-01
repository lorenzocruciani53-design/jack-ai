"""I fogli coi giorni del mese in cima: ferie, turni, presenze (app/foglio.py, app/ufficio.py, app/presenze.py, 1/1/2027).
La riga «Nome | Squadra | 1 | 2 | … | 31» e' quella dei nomi; il «19» e' il giorno 19, non la diciannovesima colonna; di ogni sigla si legge il giorno; chi c'e' e chi manca lo conta il programma. Nomi inventati."""
import datetime
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from casa_finta import DOC, fine, jack, pulita, ver  # noqa: E402

import openpyxl  # noqa: E402

from app import foglio as F, presenze as P, ufficio as U  # noqa: E402

D = datetime.date


def libro(*fogli, formato=None) -> bytes:
    """fogli: (nome, righe)."""
    w = openpyxl.Workbook()
    w.remove(w.active)
    for nome, righe in fogli:
        s = w.create_sheet(nome)
        for r, riga in enumerate(righe, 1):
            for c, v in enumerate(riga, 1):
                if v is not None:
                    s.cell(r, c, v)
                    if formato and isinstance(v, D):
                        s.cell(r, c).number_format = formato
    b = io.BytesIO()
    w.save(b)
    return b.getvalue()


def riga(quanti, **segni):
    """g3="F": il terzo posto."""
    return [segni.get(f"g{i}") for i in range(1, quanti + 1)]


def casella(dati, dove):
    return openpyxl.load_workbook(io.BytesIO(dati)).worksheets[0][dove].value


def rifiuta(dati, **a) -> str:
    try:
        F.fai(dati, "a.xlsx", a)
    except F.Errore as exc:
        return str(exc)
    return ""


# 1. il foglio delle ferie di marzo 2027 (l'1 e' lunedi')
INIZIALI = ["lmmgvsd"[i % 7] for i in range(31)]
GENTE = [("Ines Verdolini", "Cucina", riga(31, g4="F", g5="F", g18="F")), ("Ines Lonni", "Sala", riga(31, g8="F")), ("Tea Marrani", "Cucina", riga(31, g18="M", g19="M")), ("Ugo Persi", "Cucina", riga(31, g10="P", g23="F", g24="F")),
         ("Nora Salvi", "Sala", riga(31)), ("Piero Tosi", "Sala", riga(31, g23="F", g27="F"))]
MARZO = [["Ferie e assenze, marzo 2027"], ["F = ferie   M = malattia   P = permesso"], ["Nome", "Squadra", *range(1, 32), "Giorni di ferie"], [None, None, *INIZIALI], *([n, s, *g, f'=COUNTIF(C{i}:AG{i},"F")'] for i, (n, s, g) in enumerate(GENTE, 5))]
DATI = libro(("Marzo 2027", MARZO))
com_e = F.racconta(DATI, "a.xlsx")
ver("nomi delle colonne alla riga 3: A «Nome», B «Squadra», C «1» … AG «31»" in com_e and "AH «Giorni di ferie»" in com_e and "6 righe di dati, dalla 5 alla 10" in com_e, "«guarda»: la riga dei nomi è quella dei giorni, e i giorni si dicono insieme", com_e)
ver("iniziali dei giorni della settimana" in com_e and len(com_e) < 700, "la riga «l m m g v s d» non è una persona", com_e)
for detto in ("19", 19, "19 marzo", "venerdì 19", "19/03/2027", "2027-03-19", "2027-03-19T00:00:00", "giorno 19", "il 19", "19.0"):
    dopo, r = F.fai(DATI, "a.xlsx", {"che": "scrivi", "quale": "Nora Salvi", "colonna": detto, "valore": "F"})
    ver(casella(dopo, "U9") == "F" and casella(dopo, "S9") is None and "19: F" in str(r.get("dopo")), f"colonna «{detto}»: il giorno 19, non la diciannovesima colonna", r.get("dopo"))
dopo, r = F.fai(DATI, "a.xlsx", {"che": "compila", "righe": [{"Nome": "Tea Marrani", "19": "F", "20": "F", "31": "P"}], })
ver([casella(dopo, x) for x in ("U7", "V7", "AG7")] == ["F", "F", "P"] and casella(dopo, "S7") is None, "«compila» coi giorni come nomi", r.get("dopo"))
ver("maggio" in rifiuta(DATI, che="scrivi", quale="Nora Salvi", colonna="19 maggio", valore="F") and "marzo" in rifiuta(DATI, che="scrivi", quale="Nora Salvi", colonna="19 maggio", valore="F"), "il 19 maggio nel foglio di marzo no", "")
ver(0 < len(rifiuta(DATI, che="scrivi", quale="Nora Salvi", colonna="32", valore="F")) < 330, "il 32 non c'è, e l'elenco è corto", rifiuta(DATI, che="scrivi", quale="Nora Salvi", colonna="32", valore="F"))
dopo, r = F.fai(DATI, "a.xlsx", {"che": "scrivi", "quale": "Nora Salvi", "colonna": "S", "valore": "x"})
ver(casella(dopo, "S9") == "x", "la lettera resta la lettera")
dopo, r = F.fai(DATI, "a.xlsx", {"che": "aggiungi", "righe": [{"Nome": "Leo Bassi", "Squadra": "Sala", "2": "F"}]})
ver([casella(dopo, x) for x in ("A11", "B11", "D11")] == ["Leo Bassi", "Sala", "F"], "una persona in più va in fondo", r)
dopo, r = F.fai(DATI, "a.xlsx", {"che": "colonna", "nome_colonna": "Note", "valore": ""})
ver(casella(dopo, "AI3") == "Note" and casella(dopo, "AI4") is None, "una colonna nuova: il nome accanto ai nomi, niente nella riga dei giorni", r)

# 2. gli altri modi di scrivere i giorni
PERSONE = [["Lonni", *riga(28, g1="x")], ["Persi", *riga(28, g2="x")]]
MODI = {"date scritte «01/02/2027»": ([["Nome", *[D(2027, 2, g) for g in range(1, 29)]], *PERSONE], "dd/mm/yyyy"), "date che mostrano solo «ven»": ([["Nome", *[D(2027, 2, g) for g in range(1, 29)]], *PERSONE], "ddd"),
        "date che mostrano solo il giorno": ([["Nome", *[D(2027, 2, g) for g in range(1, 29)]], *PERSONE], "d"), "numeri scritti come testo": ([["Nome", *map(str, range(1, 29))], *PERSONE], None),
        "«l 1», «m 2»": ([["Nome", *[f"{'lmmgvsd'[i % 7]} {i + 1}" for i in range(28)]], *PERSONE], None), "in cima a sinistra non c'è scritto niente": ([[None, *range(1, 29)], *PERSONE], None),
        "solo i giorni feriali": ([["Dipendente", *[g for g in range(1, 29) if g % 7 not in (6, 0)]], *PERSONE], None)}
for nome, (righe, formato) in MODI.items():
    dati = libro(("Foglio1", righe), formato=formato)
    dopo, r = F.fai(dati, "a.xlsx", {"che": "scrivi", "quale": "Persi", "colonna": "19", "valore": "F"})
    posto = F.lettera(2 + (18 if "feriali" not in nome else [g for g in range(1, 29) if g % 7 not in (6, 0)].index(19)))
    ver(casella(dopo, posto + "3") == "F" and "alla riga 1" in F.racconta(dati, "a.xlsx"), nome, (posto, r.get("dopo"), F.racconta(dati, "a.xlsx")[:300]))
busta = libro(("Gennaio", [["Cognome", *range(21, 32), *range(1, 21)], ["Lonni", *riga(31, g1="F")], ["Persi", *riga(31, g2="F")]]))
ver(casella(F.fai(busta, "a.xlsx", {"che": "scrivi", "quale": "Persi", "colonna": "3", "valore": "F"})[0], "O3") == "F", "il mese della busta paga, dal 21 al 20")
due = libro(("Anno", [["Gennaio"], ["Nome", *range(1, 32)], ["Lonni", *riga(31, g1="x")], ["Persi", *riga(31, g2="x")], [], ["Febbraio"], ["Nome", *range(1, 29)], ["Lonni", *riga(28, g1="x")], ["Persi", *riga(28, g2="x")]]))
ver("2 righe di dati, dalla 3 alla 4" in F.racconta(due, "a.xlsx") and "alla riga 7" in F.racconta(due, "a.xlsx"), "due mesi uno sotto all'altro sono due tabelle", F.racconta(due, "a.xlsx"))
dopo, _r = F.fai(due, "a.xlsx", {"che": "scrivi", "foglio": "Febbraio", "quale": "Persi", "colonna": "19", "valore": "F"})
ver(casella(dopo, "T9") == "F", "e si sceglie quale col suo titolo")

# 3. i fogli di numeri restano com'erano: nessuna riga di dati diventa quella dei nomi
NUMERI = {"la tabellina": ([[i * j for j in range(1, 11)] for i in range(1, 11)], "senza i nomi in cima"), "le serie": ([["Serie A", *range(1, 11)], ["Serie B", *range(2, 12)], ["Serie C", *range(5, 15)]], "senza i nomi in cima"),
          "i punti dopo ogni partita": ([["Mario Lonni", *range(1, 11)], ["Ines Verdolini", 3, 3, 4, 4, 5, 5, 6, 7, 8, 9], ["Tea Marrani", 0, 0, 1, 1, 1, 2, 2, 2, 3, 3]], "senza i nomi in cima"),
          "i nomi veri, e sotto i numeri in fila": ([["Squadra", *[f"Gara {i}" for i in range(1, 9)]], ["Rossa", *range(1, 9)], ["Blu", 0, 1, 1, 2, 2, 3, 3, 4]], "alla riga 1: A «Squadra», B «Gara 1»"),
          "le estrazioni": ([[D(2027, 1, g), *range(g, g + 7)] for g in range(2, 8)], "senza i nomi in cima"), "gli anni": ([["Voce", *range(2018, 2027)], ["Luce", *range(100, 109)], ["Gas", *range(200, 209)]], "alla riga 1: A «Voce», B «2018»"),
          "i codici degli scaffali": ([[i, i + 1, i + 2, i + 3, i + 4, i + 5, i + 6, i + 7] for i in range(1, 12)], "senza i nomi in cima"), "la spesa": ([["Data", "Negozio", "Importo"], [D(2027, 1, 3), "Conad", 12.5], [D(2027, 1, 4), "Coop", 31]], "alla riga 1")}
for nome, (righe, atteso) in NUMERI.items():
    dati = libro(("Foglio1", righe))
    detto = F.racconta(dati, "a.xlsx")
    ver(atteso in detto and "un giorno per colonna" not in detto and "giorno" not in U.testo_excel(io.BytesIO(dati), 9000)[0], nome, detto)
dati = libro(("Foglio1", NUMERI["le serie"][0]))
ver(": " not in U.testo_excel(io.BytesIO(dati), 9000)[0].replace("[Foglio: ", ""), "e si leggono come prima")

# 4. la lettura: di ogni sigla si sa il giorno
testo = U.testo_excel(io.BytesIO(DATI), 9000)[0]
ver("Tea Marrani | Cucina | 18: M | 19: M" in testo and "Ugo Persi | Cucina | 10: P | 23: F | 24: F" in testo and "Nora Salvi | Sala\n" in testo, "«18: M | 19: M», e non «M | M»", testo)
ver("(giorni della settimana) | 1: l | 2: m" in testo and "Nome | Squadra | 1 | 2 | 3" in testo, "i nomi e i giorni della settimana restano", testo)
ver("Lonni | 1/2: x" in U.testo_excel(io.BytesIO(libro(("F", MODI["date scritte «01/02/2027»"][0]), formato="d")), 9000)[0], "le date si dicono corte")
ver(U.testo_excel(io.BytesIO(libro(("F", [["Nome", "Tel", "Quota", "Note"], ["Ines", None, 30, None], ["Ugo", "333", None, "sì"]]))), 9000)[0] == "[Foglio: F]\nNome | Tel | Quota | Note\nInes | (vuota) | 30 | (vuota)\nUgo | 333 | (vuota) | sì", "una tabella normale si legge come prima")
ver(U.testo_excel(io.BytesIO(libro(("F", [["Nome", "Reparto"], *([None, None, *range(1, 32)], ["Ines", "Sala", *riga(31, g3="F")], ["Ugo", "Sala", *riga(31, g4="F")])]))), 9000)[0].endswith("Ines | Sala | 3: F\nUgo | Sala | 4: F"), "i giorni nella riga sotto ai nomi")

# 5. chi c'e' e chi manca
nota = P.nota({}, "c'è qualche giorno che in cucina restano in meno di due?", {"x": testo})
ver("Cucina, 3 persone" in nota and "uno solo. giovedì 18 ne resta 1 (Ugo Persi), mancano Ines Verdolini (F), Tea Marrani (M)" in nota and "Sala" not in nota, "in cucina, il 18 ne resta uno", nota)
nota = P.nota({}, "ci sono giorni in cui siamo in meno di cinque?", {"x": testo})
ver("In tutto, 6 persone" in nota and "sono 2. giovedì 18 ne restano 4" in nota and "martedì 23 ne restano 4" in nota, "senza dire la squadra si conta tutti", nota)
nota = P.nota({}, "dimmi se in cucina siamo sempre almeno in tre", {"x": testo})
ver("mercoledì 10" in nota and "permesso di Ugo Persi" in nota and "Il permesso l'ho contato come un'assenza" in nota, "il permesso si conta, e si dice", nota)
nota = P.nota({}, "chi manca in sala a marzo?", {"x": testo})
ver("lunedì 8 Ines Lonni (F)" in nota and "martedì 23 Piero Tosi (F)" in nota and "sabato" not in nota, "chi manca, giorno per giorno; il sabato no", nota)
nota = P.nota({}, "in sala resta qualcuno da solo?", {"x": testo})
ver("nessun giorno" in nota and "Il minimo e' 2" in nota, "se non succede mai si dice", nota)
ver(P.nota({}, "aggiungi Leo Bassi al foglio", {"x": testo}) == "", "chi non lo chiede non trova niente")
ver("giovedì 18" in P.nota({"detti_prima": [("user", "metti in ferie Ines e guarda se in cucina restano in meno di due"), ("assistant", "Quale Ines?")]}, "Ines Verdolini", {"x": testo}), "la richiesta può stare nel messaggio di prima")
MISTO = testo.replace("F = ferie   M = malattia   P = permesso", "").replace("Ferie e assenze, marzo 2027", "Marzo").replace("18: M", "18: Z")
ver(P.nota({}, "in cucina restano in meno di due?", {"x": MISTO}) == "", "una sigla che non si sa: zitti")
TURNI = U.testo_excel(io.BytesIO(libro(("Turni aprile 2027", [["Infermiere", *range(1, 31)], ["Lonni", *["M", "P", "N", "R", None] * 6], ["Persi", *["M", "M", None, "P", "N"] * 6], ["Salvi", *["N", None, "M", "M", "P"] * 6]]))), 9000)[0]
nota = P.nota({}, "ci sono giorni con meno di due persone?", {"x": TURNI})
ver("In tutto, 3 persone" in nota and "nessun giorno" in nota and "venerdì 2 ne restano 2 (Lonni, Persi);" in nota and "R = riposo" in nota, "nei turni chi non ha scritto niente non c'è", nota)
nota = P.nota({}, "ci sono giorni con meno di tre persone?", {"x": TURNI})
ver("venerdì 2 ne restano 2 (Lonni, Persi)" in nota and "domenica 4 ne restano 2 (Persi, Salvi), manca Lonni (R)" in nota, "e la domenica si lavora", nota)
ver(P.nota({}, "quanti restano?", {"x": "Nome | Telefono\nInes | 333"}) == "" and all(P.nota({}, "quanti restano?", {"x": x}) == "" for x in ("", None, "[Foglio: ", "[Foglio: a]\n" + " | ".join(map(str, range(1, 32))), " | " * 50_000)), "testi qualunque")


def letto(righe, titolo="Ferie marzo 2027") -> str:
    return U.testo_excel(io.BytesIO(libro((titolo, righe))), 9_000_000)[0]


MENO_DI_2 = "ci sono giorni che in cucina restano in meno di due?"
G = range(1, 32)
ATTESO = "uno solo. giovedì 4 ne resta 1 (Ugo Persi), manca Ines Verdolini (F)"
x = P.nota({}, MENO_DI_2, {"x": letto([["Squadra", "Nome", *G], ["Cucina", "Ines Verdolini", *riga(31, g4="F")], ["Cucina", "Ugo Persi", *riga(31)], ["Sala", "Tea Marrani", *riga(31, g9="F")]])})
ver(ATTESO in x, "la squadra prima del nome", x)
x = P.nota({}, MENO_DI_2, {"x": letto([["Nome", "Squadra", *G], ["Ines Verdolini", "Cucina", *riga(31, g4="F")], ["Ugo Persi", None, *riga(31)], ["Tea Marrani", "Sala", *riga(31, g4="F")], ["Nora Salvi", None, *riga(31)]])})
ver(ATTESO in x, "la squadra scritta una volta sola, con le caselle unite", x)
x = P.nota({}, MENO_DI_2, {"x": letto([["Cognome", "Nome", "Squadra", *G], ["Verdolini", "Ines", "Cucina", *riga(31, g4="F")], ["Persi", "Ugo", "Cucina", *riga(31)], ["Persi", "Ada", "Sala", *riga(31, g9="F")]])})
ver("giovedì 4 ne resta 1 (Persi Ugo), manca Verdolini Ines (F)" in x, "cognome e nome in due colonne", x)
x = P.nota({}, MENO_DI_2, {"x": letto([["Nome", "Squadra", *G], ["Rossi", "Cucina", *riga(31, g4="F")], ["Rossi", "Cucina", *riga(31)], ["Persi", "Cucina", *riga(31, g4="F")]])})
ver("giovedì 4 ne resta 1 (Rossi), mancano Rossi (F), Persi (F)" in x, "due persone con lo stesso nome sono due", x)
x = P.nota({}, MENO_DI_2, {"x": letto([["Nome", *G], ["CUCINA"], ["Ines Verdolini", *riga(31, g4="F")], ["Ugo Persi", *riga(31)], ["SALA"], ["Tea Marrani", *riga(31, g9="F")], ["Nora Salvi", *riga(31)]])})
ver(ATTESO in x, "la squadra come titolo in mezzo alle righe", x)
x = P.nota({}, MENO_DI_2, {"x": letto([["Nome", "Squadra", *G], ["Ines Verdolini", "Cucina", *riga(31, g4="F")], ["Ugo Persi", "Cucina", *riga(31)], ["Ada Neri"], ["Tea Marrani", "Cucina", *riga(31, g4="F")]])})
ver("giovedì 4 ne resta 1 (Ugo Persi)" in x and "Non ho contato queste righe, senza reparto e senza segni: Ada Neri" in x, "una riga che non si sa se è una persona si dice", x)
x = P.nota({}, MENO_DI_2, {"x": letto([["Nome", "Dove", *G], ["Ines Verdolini", "Cucina", *riga(31, g4="F")], ["Ugo Persi", "Cucina", *riga(31)], ["Tea Marrani", "Sala", *riga(31, g4="F")]])})
ver(ATTESO in x, "la squadra in una colonna che si chiama in un altro modo", x)
x = P.nota({}, "ci sono giorni che restano in meno di due?", {"x": letto([["Nome", "Telefono", *G], ["Ines Verdolini", "333 1", *riga(31, g4="F")], ["Ugo Persi", "333 2", *riga(31)], ["Tea Marrani", "333 3", *riga(31, g4="F")]])})
ver("In tutto, 3 persone" in x and "giovedì 4 ne resta 1 (Ugo Persi)" in x and "333" not in x, "il telefono non è una squadra", x)
x = P.nota({}, MENO_DI_2, {"x": letto([["Nome", "Squadra", *G], ["Ines Verdolini", "Cucina", *riga(31, g4="F")], [None, None, *riga(31, g5="F")], ["Ugo Persi", "Cucina", *riga(31)]])})
ver(x == "", "una seconda riga senza nome: non si sa di chi è, zitti", x)
x = P.nota({}, MENO_DI_2, {"x": letto([["Nome", "Squadra", *G], *[[f"Persona {i}", "Cucina", *riga(31, g4="F")] for i in range(700)]])})
ver(x == "", "settecento righe: zitti, e non un conto a metà", x)

# lo stesso conto fatto in un altro modo, su duecento fogli a caso
import random  # noqa: E402
import re  # noqa: E402

caso, sbagliati = random.Random(7), []
for prova in range(200):
    gente = [(f"{n} {c}", caso.choice(("Cucina", "Sala", "Cassa"))) for n, c in zip(caso.sample(["Ines", "Ugo", "Tea", "Nora", "Piero", "Ada", "Leo", "Bice", "Elio", "Gino"], caso.randint(3, 10)), ["Verdolini", "Persi", "Marrani", "Salvi", "Tosi", "Lonni", "Bassi", "Corsi", "Neri", "Pozzi"])]
    segni = [[caso.choice("FFM") if caso.random() < 0.3 else None for _ in G] for _ in gente]
    soglia = caso.randint(1, 4)
    x = P.nota({}, f"in cucina ci sono giorni in cui restano in meno di {soglia}?", {"x": letto([["F = ferie   M = malattia"], ["Nome", "Squadra", *G], *[[*p, *s] for p, s in zip(gente, segni)]])})
    sue = [s for (_n, r), s in zip(gente, segni) if r == "Cucina"]
    attesi = {g for g in G if D(2027, 3, g).weekday() < 5 and sum(s[g - 1] is None for s in sue) < soglia}
    if len(sue) < soglia or not sue:
        continue
    primo = x.split(f"Giorni con {'nessuno' if soglia == 1 else f'meno di {soglia}'}: ", 1)[-1].split("\n")[0]
    detti = {int(n) for n in re.findall(r"(?:lunedì|martedì|mercoledì|giovedì|venerdì) (\d+)", primo)}
    quanti = int(n[1]) if (n := re.match(r"sono (\d+)", primo)) else 1 if primo.startswith("uno solo") else 0
    if quanti != len(attesi) or detti != set(sorted(attesi)[:16]):
        sbagliati.append((prova, soglia, sorted(attesi), x[:900]))
ver(not sbagliati, "duecento fogli a caso: gli stessi giorni contati in un altro modo", sbagliati[:1])
for t in ("resta " * 5000, "almeno " * 5000, "(" * 9000):
    P.serve({}, t)
    P.nota({}, t, {"x": testo})

# 5b. le lettere dei turni non sono quelle dei giorni, le date d'altro, due tabelle nello stesso foglio (1/1/2027)
def turni(*quali, quanti=31):
    """Le lettere una dopo l'altra, col riposo ogni sette giorni."""
    return [None if g % 7 == 3 else quali[g % len(quali)] for g in range(1, quanti + 1)]


NEGOZIO = [["Turni gennaio 2027"], ["Nome", "Reparto", *G], ["Tea Marrani", "Cassa", *["M"] * 31], ["Ada Conti", "Banco", *turni("M", "S")], ["Ugo Persi", "Banco", *turni("S", "M")]]
DATI_NEGOZIO = libro(("Turni", NEGOZIO))
x = U.testo_excel(io.BytesIO(DATI_NEGOZIO), 90_000)[0]
ver("(giorni della settimana)" not in x and "\nTea Marrani | Cassa | 1: M | 2: M" in x and "\nAda Conti | Banco | 1: S | 2: M | 4: M" in x and "\nUgo Persi | Banco | 1: M" in x, "turni con M e S: i nomi restano", x[:400])
ver("3 righe di dati, dalla 3 alla 5" in F.racconta(DATI_NEGOZIO, "a.xlsx") and "iniziali" not in F.racconta(DATI_NEGOZIO, "a.xlsx"), "e sono tre righe di dati", F.racconta(DATI_NEGOZIO, "a.xlsx"))
try:
    dopo, _r = F.fai(DATI_NEGOZIO, "a.xlsx", {"che": "ordina", "colonna": "Nome"})
    ver([casella(dopo, x) for x in ("A3", "A4", "A5")] == ["Ada Conti", "Tea Marrani", "Ugo Persi"], "si mettono in ordine")
except F.Errore as exc:
    ver(False, "si mettono in ordine", exc)
ver(rifiuta(DATI_NEGOZIO, che="togli", quale="Tea Marrani") == "", "e se ne toglie uno, anche il primo", rifiuta(DATI_NEGOZIO, che="togli", quale="Tea Marrani"))
for nome, lettere in {"tre turni": ("M", "G", "S"), "lungo e volante": ("L", "V"), "domenica e giorno": ("D", "G", "M")}.items():
    x = U.testo_excel(io.BytesIO(libro(("Turni", [["Nome", *G], ["Ada Conti", *turni(*lettere)], ["Ugo Persi", *turni(*lettere[::-1])]]))), 90_000)[0]
    ver("\nAda Conti | 1: " in x and "\nUgo Persi | 1: " in x, f"{nome}: i nomi restano", x[-300:])
x = U.testo_excel(io.BytesIO(libro(("Turni", [["Nome", *G], ["Ada Conti", *turni("M", "S")], [None, *["M", "S"] * 15, "M"]]))), 90_000)[0]
ver("(giorni della settimana)" not in x, "nemmeno una riga senza nome, se le lettere non fanno il giro della settimana", x[-300:])


def giro(lettere, da=0, quanti=31):
    return [lettere[(da + i) % len(lettere)] for i in range(quanti)]


LETTERE, TRE, INTERI = list("LMMGVSD"), ["lun", "mar", "mer", "gio", "ven", "sab", "dom"], ["Lunedì", "Martedì", "Mercoledì", "Giovedì", "Venerdì", "Sabato", "Domenica"]
SVISTA = giro(LETTERE, 2)
SVISTA[12] = "L"
for nome, (sinistra, riga_dei_giorni) in {"che comincia di venerdì": ([None, None], giro(LETTERE, 4)), "minuscole, di domenica": ([None, None], giro([v.lower() for v in LETTERE], 6)), "«lun», «mar.»": ([None, None], giro([v + "." for v in TRE], 3)), "intere": ([None, None], giro(INTERI, 1)),
                                          "in inglese": ([None, None], giro(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], 5)), "coi nomi delle colonne a sinistra": (["Nome", "Reparto"], giro(LETTERE, 4)), "con «Giorno» a sinistra": (["Giorno", None], giro(LETTERE)),
                                          "col mese a sinistra": (["Marzo 2027", None], giro(LETTERE)), "con una lettera sbagliata": ([None, None], SVISTA), "con qualche buco": ([None, None], [v if i % 8 else None for i, v in enumerate(giro(LETTERE, 3))])}.items():
    for gente, (ada, ugo) in {"chi è in ferie": (riga(31, g4="F"), riga(31)), "i turni con M e S": (turni("M", "S"), turni("S", "M"))}.items():
        dati = libro(("Foglio1", [["Nome", "Reparto", *G], [*sinistra, *riga_dei_giorni], ["Ada Conti", "Banco", *ada], ["Ugo Persi", "Banco", *ugo]]))
        x = U.testo_excel(io.BytesIO(dati), 90_000)[0]
        ver(x.count("(giorni della settimana)") == 1 and "\nAda Conti | Banco" in x and "iniziali dei giorni" in F.racconta(dati, "a.xlsx") and "2 righe di dati" in F.racconta(dati, "a.xlsx"), f"le iniziali dei giorni restano iniziali: {nome}, e sotto {gente}", x[:500])
feriali = [g for g in range(1, 29) if g % 7 not in (6, 0)]
x = U.testo_excel(io.BytesIO(libro(("F", [["Nome", *feriali], [None, *giro(list("LMMGV"), 0, 20)], ["Ada Conti", *["M"] * 20]]))), 90_000)[0]
ver(x.count("(giorni della settimana)") == 1 and "\nAda Conti | 1: M" in x, "e senza sabati e domeniche", x)


def col_titolo(*sopra, foglio="Foglio1"):
    return libro((foglio, [*[[s] if isinstance(s, str) else s for s in sopra], ["Nome", "Reparto", *G], ["Ada Conti", "Banco", *riga(31)], ["Ugo Persi", "Banco", *riga(31, g3="F")]]))


for sopra in (("Presenze", "Aggiornato al 28 dicembre 2026"), ("Stampato il 28 dicembre 2026",), ("Presenze", "Versione dicembre 2026"), ("Roma, 28 dicembre 2026",), (["Aggiornato al", "28 dicembre 2026"],), ("Gennaio 2027", "Ultima modifica: 28 dicembre 2026"), ("Turni gennaio 2027 (aggiornato al 28 dicembre 2026)",)):
    dati = col_titolo(*sopra)
    a = {"che": "scrivi", "quale": "Ugo Persi", "colonna": "19 gennaio", "valore": "F"}
    no = rifiuta(dati, **a)
    ver(not no and casella(F.fai(dati, "a.xlsx", a)[0], f"U{len(sopra) + 3}") == "F", f"{sopra}: il 19 gennaio si scrive", no)
for sopra, foglio in ((("Dicembre 2026",), "Foglio1"), (("Turni di dicembre", "Aggiornato al 3 gennaio 2027"), "Foglio1"), (("Dal 1° al 31 dicembre 2026",), "Foglio1"), (("Ferie 1-31 dicembre",), "Foglio1"), (("Presenze",), "Dicembre"), (("Presenze",), "12 Dicembre"), (("Presenze", "Mese: dicembre 2026"), "Foglio1")):
    ver("i giorni di dicembre" in rifiuta(col_titolo(*sopra, foglio=foglio), che="scrivi", quale="Ugo Persi", colonna="19 gennaio", valore="F"), f"{sopra}, foglio «{foglio}»: è il mese del foglio, e il 19 gennaio no")

CONTATTI = [["Nome", "Reparto", *G], ["Ada Conti", "Banco", *riga(31)], ["Ugo Persi", "Banco", *riga(31, g1="F")], [], ["Contatti"], ["Nome", "Ruolo", "Telefono", "Mail"], ["Ada Conti", "Barista", 333111, "ada@x.it"], ["Ugo Persi", "Barista", None, "ugo@x.it"]]
x = U.testo_excel(io.BytesIO(libro(("Ferie gennaio", CONTATTI))), 90_000)[0]
ver(x.endswith("Ugo Persi | Banco | 1: F\nContatti\nNome | Ruolo | Telefono | Mail\nAda Conti | Barista | 333111 | ada@x.it\nUgo Persi | Barista | (vuota) | ugo@x.it"), "i telefoni sotto ai giorni sono una tabella loro", x[-300:])
for nome, righe, atteso in (("i turni spiegati sotto", [["Turno", "Orario", "Referente"], ["M", "6-14", "Ada Conti"]], "Turno | Orario | Referente\nM | 6-14 | Ada Conti"), ("il riepilogo", [["Dipendente", "Maturate", "Godute"], ["Ada Conti", 26, 4]], "Dipendente | Maturate | Godute\nAda Conti | 26 | 4")):
    x = U.testo_excel(io.BytesIO(libro(("Turni gennaio", [["Nome", *G], ["Ada Conti", *turni("M", "S")], *righe]))), 90_000)[0]
    ver(x.endswith(atteso), f"{nome}: si legge com'è", x[-200:])
for nome, riga_, atteso in (("le parole intere nelle caselle", ["Medico", "Ada Verdolini", "ferie", "malattia", "riposo"], "Medico | Ada Verdolini | 1: ferie | 2: malattia | 3: riposo"), ("il ruolo davanti", ["Operatore", "Ugo Persi", None, "F", "M"], "Operatore | Ugo Persi | 2: F | 3: M"), ("il ruolo davanti, e le parole intere", ["Dipendente", "Ugo Persi", "ferie", "corso"], "Dipendente | Ugo Persi | 1: ferie | 2: corso"), ("il totale", ["Totale", None, 2, 1, 3], "Totale | (vuota) | 1: 2 | 2: 1 | 3: 3"),
                            ("una nota", ["Nota", None, "chiuso", "festa"], "Nota | (vuota) | 1: chiuso | 2: festa"), ("una sigla per turno", ["Nora Salvi", "Sala", "turno", "ore"], "Nora Salvi | Sala | 1: turno | 2: ore"), ("i nomi ripetuti a metà", ["Nome", "Squadra"], "Nome | Squadra")):
    x = U.testo_excel(io.BytesIO(libro(("Turni gennaio", [["Ruolo" if riga_[0] != "Nome" else "Nome", "Squadra", *G], ["Cuoco", "Tea Marrani", "F"], riga_, ["Cuoco", "Leo Bassi", None, None, "F"]]))), 90_000)[0]
    ver(x.endswith(atteso + "\nCuoco | Leo Bassi | 3: F"), f"resta nei giorni: {nome}", x[-200:])

# 6. un lavoro intero, con due Ines, e i conti rifatti dopo
pulita()
(DOC / "ferie marzo.xlsx").write_bytes(DATI)
CHIEDE = "nel foglio ferie marzo, nei Documenti, metti in ferie Nora Salvi dal 23 al 25 e poi guarda se c'è qualche giorno che in sala restano in meno di due"
COMPILA = ("pc_foglio", {"file": "Documenti/ferie marzo.xlsx", "che": "compila", "righe": [{"Nome": "Nora Salvi", "23": "F", "24": "F", "25": "F"}]})
r, volte = jack(CHIEDE, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/ferie marzo.xlsx"]})], [COMPILA], "Fatto. Martedì 23 in sala resta solo Ines Lonni.")
letto = [str(m["content"]) for v in volte for m in v if m["role"] == "tool"]
ver(any("contato giorno per giorno" in x and "nessun giorno" in x for x in letto), "sotto alla lettura: per ora nessun giorno", letto[:1])
ver(any("ricontato adesso" in x and "uno solo. martedì 23 ne resta 1 (Ines Lonni), mancano Nora Salvi (F), Piero Tosi (F)" in x for x in letto), "sotto al cambiamento: il 23 ne resta una", letto[-1:])
w = openpyxl.load_workbook(DOC / "ferie marzo.xlsx").worksheets[0]
ver([w[f"{c}9"].value for c in ("W", "X", "Y", "Z", "AA", "AB")] == [None, None, "F", "F", "F", None], "e nel foglio sono i giorni giusti", [w.cell(9, c).value for c in range(1, 34)])
fine()
