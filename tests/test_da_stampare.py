"""Grafici, sudoku, cruciverba, parole nascoste, etichette e timer (app/da_stampare.py, app/timer_detto.py). Senza AI."""
import os
os.environ.update(OPENROUTER_API_KEY="", DATI_LOCALI="", SUPABASE_URL="", SUPABASE_KEY="", JACK_PERSONALE="", JACK_SFONDO="", AMMINISTRATORI="", NVIDIA_API_KEY="", GROQ_API_KEY="")
os.environ.setdefault("SECRET_KEY", "t")
import asyncio, io, json, pathlib, random, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from PIL import Image
from pypdf import PdfReader
from app import ai_router, config, conti_detti, da_stampare as S, dieta, file_promesso, media, pagamenti_detti, promemoria, timer_detto as T
assert not config.SUPABASE_URL

ok = True
def chk(n, c, extra=""):
    global ok; print("OK  " if c else "FAIL", n, "" if c else extra); ok &= bool(c)


# --- sudoku
caso = random.Random(7)
for numeri in (40, 33, 27):
    schema, pieno = S.sudoku(numeri, caso)
    giusto = all(sorted(r) == list(range(1, 10)) for r in [*pieno, *zip(*pieno), *([pieno[a + i][b + j] for i in range(3) for j in range(3)] for a in (0, 3, 6) for b in (0, 3, 6))])
    chk(f"sudoku da {numeri}: soluzione giusta", giusto)
    chk(f"sudoku da {numeri}: una soluzione sola", S._quante_soluzioni(schema) == 1)
    chk(f"sudoku da {numeri}: lo schema sta nella soluzione", all(not schema[i][j] or schema[i][j] == pieno[i][j] for i in range(9) for j in range(9)))
    n = sum(bool(x) for r in schema for x in r)
    chk(f"sudoku da {numeri}: numeri scritti", numeri <= n <= numeri + 6, n)
chk("due sudoku diversi", S.sudoku(40)[1] != S.sudoku(40)[1])

# --- parole
RIGHE = """1. ONDA: Si muove sull'acqua
**SABBIA**: La trovi in spiaggia
- Conchiglia: Casa di un mollusco
PESCE: Nuota e ha le pinne
FARO: Guida le navi di notte
BARCA: Va a vela o a remi
ALGA: Pianta marina
SCOGLIO: Roccia che esce dall'acqua
RETE: La butta il pescatore
DELFINO: Mammifero che salta
PORTO: Dove si ormeggia
PORTO: Un'altra volta
VELA: La vela della barca
Ecco le parole!"""
P = S.parole_dette(RIGHE)
chk("legge le parole dell'AI", len(P) == 11 and P[0] == ("ONDA", "Si muove sull'acqua"), P)
chk("via quella con la risposta nella definizione", "VELA" not in dict(P))
for seme in range(12):
    messe = S.incrocia([p for p, _d in P], random.Random(seme))
    celle, torna = {}, True
    for p, (r, c, o) in messe.items():
        for k, x in enumerate(p):
            q = (r + (0 if o else k), c + (k if o else 0))
            torna &= celle.setdefault(q, x) == x
    # nessuna parola nata per sbaglio: ogni fila di due o piu' lettere e' una di quelle messe
    file = []
    for dr, dc in ((0, 1), (1, 0)):
        for (r, c) in celle:
            if (r - dr, c - dc) not in celle:
                t = ""
                while (r, c) in celle:
                    t += celle[r, c]; r += dr; c += dc
                file += [t] if len(t) > 1 else []
    torna &= sorted(file) == sorted(messe) and S._attaccate(messe) and len(messe) >= 8
    if not torna:
        break
chk("il cruciverba si incrocia davvero, senza parole nate per sbaglio", torna, (seme, messe))
fogli, n = S.fogli_cruciverba(P, "mare", 8, random.Random(1))
chk("cruciverba: due fogli e otto parole", len(fogli) == 2 and n == 8, n)
try:
    S.fogli_cruciverba(P[:2]); chk("con due parole si ferma", False)
except ValueError:
    chk("con due parole si ferma", True)
griglia, dove = S.nascondi(["GATTO", "CANE", "BALENA", "LUPO"], 11, random.Random(3))
chk("le parole nascoste ci sono", all("".join(griglia[r + dr * k][c + dc * k] for k in range(len(p))) == p for p, (r, c, dr, dc) in dove.items()) and len(dove) == 4)

# --- che cosa ha chiesto
for q, tipo in (("fammi un sudoku difficile", "sudoku"), ("mi servono 3 sudoku per il viaggio", "sudoku"), ("fammi un cruciverba con 8 parole sul mare", "cruciverba"), ("mi fai un trova le parole sugli animali per una bimba di 7 anni?", "nascoste"),
                ("mi serve un foglio con 24 etichette da stampare con scritto Marmellata di fichi 2026", "etichette"), ("fammi un grafico delle spese: affitto 700, cibo 350, auto 200", "grafico"), ("Fammi un grafico a torta con affitto 700 euro, cibo 350 e svago 120", "grafico")):
    chk(f"capisce: {q}", (S.chiesto(q) or {}).get("tipo") == tipo, S.chiesto(q))
for q in ("come si risolve un sudoku?", "fammi un'app per giocare a sudoku", "fammi il grafico del bitcoin", "fammi un excel con un grafico: a 3, b 4", "aiutami con questo cruciverba: fiume di 2 lettere", "scrivi una storia sul sudoku",
          "fammi un grafico delle vendite", "mi servono 20 etichette col logo", "fammi un grafico: il 45% da Instagram e il resto da Google", "disegnami un gatto", "fammi 10 etichette con scritto i nomi e un codice qr", "che grafico uso per le spese?"):
    chk(f"non è suo: {q}", S.chiesto(q) is None, S.chiesto(q))
chk("i nomi restano interi", S.voci_dette("gennaio 120, aprile 210,50 e agosto 3")[0] == [("Gennaio", 120.0), ("Aprile", 210.5), ("Agosto", 3.0)], S.voci_dette("gennaio 120, aprile 210,50 e agosto 3"))
chk("i mesi vanno in linea", S.chiesto("fammi un grafico: gennaio 1, febbraio 3, marzo 2, aprile 5")["come"] == "linee")

# --- i file
apre = lambda b: Image.open(io.BytesIO(b)).size   # noqa: E731
for come in ("barre", "torta", "linee"):
    chk(f"grafico a {come}", apre(S.grafico([("Affitto", 700), ("Cibo", "1.350,50 €"), ("Auto", 0)], come, "Spese 😀 di casa", "€"))[0] == 1400)
chk("barre sotto zero", apre(S.grafico([("a", -5), ("b", 7)], "barre"))[0] == 1400)
chk("linee tutte a zero", apre(S.grafico([("a", 0), ("b", 0)], "linee"))[0] == 1400)
chk("tante voci e nomi lunghi", apre(S.grafico([("Nome lunghissimo " * 5, k) for k in range(60)], "torta"))[0] == 1400)
for male in ([], [("a", 1)], [("a", "ciao"), ("b", None)], [("a", float("nan")), ("b", float("inf"))]):
    try:
        S.grafico(male); chk(f"si ferma: {male}", False)
    except ValueError:
        chk(f"si ferma: {str(male)[:40]}", True)
try:
    S.grafico([("a", -1), ("b", 2)], "torta"); chk("niente torta coi numeri sotto zero", False)
except ValueError:
    chk("niente torta coi numeri sotto zero", True)
for c, pagine in (({"tipo": "sudoku", "quanti": 5, "livello": "facile"}, 7), ({"tipo": "etichette", "testi": ["Miele"], "quante": 100}, 5), ({"tipo": "etichette", "testi": ["Parolalunghissimasenzaspazi" * 4, "b\nc"], "quante": 1}, 1)):
    file, detto = S.fatto(c)
    chk(f"PDF di {c['tipo']}: {pagine} pagine", len(PdfReader(io.BytesIO(file[1][2])).pages) == pagine and len(file[1][2]) < 6_000_000, len(PdfReader(io.BytesIO(file[1][2])).pages))

# --- timer
for q, m in (("mettimi un timer di 10 minuti", 10), ("timer 5 min", 5), ("imposta un timer da un'ora e mezza", 90), ("avvia un timer di mezz'ora per la pasta", 30), ("metti un timer di dieci minuti grazie", 10), ("timer 1 ora e 20 minuti", 80)):
    chk(f"timer: {q}", (T.chiesto(q) or (0,))[0] == m, T.chiesto(q))
for q in ("timer", "fammi una app timer di 10 minuti", "come metto un timer di 10 minuti su iphone", "mettimi un timer di 10 minuti e chiama mamma", "timer di 0 minuti", "timer di 3 giorni"):
    chk(f"non è un timer da mettere: {q}", T.chiesto(q) is None, T.chiesto(q))
detto = T.metti("prova_timer", 10, "la pasta")
sue = promemoria.elenca("prova_timer")
chk("il timer c'è davvero", len(sue) == 1 and "la pasta" in sue[0]["testo"] and "Timer partito per la pasta" in detto, (detto, sue))
chk("si sveglia al secondo giusto", 0.4 < promemoria.attesa(60) <= 60 and promemoria.attesa(3600) < 601, promemoria.attesa(3600))
promemoria.PRECISI[:] = [time.time() - 5]
chk("quelli passati si tolgono", promemoria.attesa(60) == 60 and not promemoria.PRECISI)

# --- il giro intero dalla chat, senza AI
def chat(q, chi="prova_fogli"):
    return asyncio.run(ai_router.chat_completion([], q, username=chi))
r = chat("fammi un sudoku facile da stampare")
chk("sudoku dalla chat: immagine e PDF", "![media](/media/" in r["reply"] and "Sudoku.pdf" in r["reply"], r["reply"])
r = chat("fammi un grafico delle spese: affitto 700, cibo 350, auto 200")
chk("grafico dalla chat, col totale", "![media](/media/" in r["reply"] and "1.250 €" in r["reply"], r["reply"])
chk("timer dalla chat", "Timer partito: 3 minuti" in chat("mettimi un timer di 3 minuti")["reply"])

async def _parole(*a, **k):
    return RIGHE
vera, ai_router._una_riga = ai_router._una_riga, _parole
r = chat("fammi un cruciverba con 8 parole sul mare")
ai_router._una_riga = vera
chk("cruciverba dalla chat", "8 parole" in r["reply"] and "Cruciverba.pdf" in r["reply"], r["reply"])
s = {"messages": [], "username": "prova_fogli", "prefs": {}, "user_message": "un grafico", "chiesto": "un grafico", "media": [], "passi": [], "fonti": [], "nomi_attivi": {"disegna_grafico"}}
for voci, bene in (([{"nome": "a", "valore": 1}, {"nome": "b", "valore": 2}], True), ("ciao", False), ([1, None], False)):
    s["media"], s["messages"] = [], []
    asyncio.run(ai_router._esegui_chiamata(s, {"id": "c", "function": {"name": "disegna_grafico", "arguments": json.dumps({"tipo": "torta", "voci": voci})}}))
    chk(f"lo strumento con {str(voci)[:20]}", bool(s["media"]) == bene and ("NON FATTO" in str(s["messages"])) != bene, s["messages"])
chk("«un grafico» lo richiama", any(x.search("mi fai un grafico a torta?") and "disegna_grafico" in n for x, n in dieta._INTENTI))

# --- conti e ricevute
f = conti_detti.fatti("dividi 187,50 euro in 5 ma Luca non ha bevuto e paga 10 euro in meno degli altri")
chk("uno paga di meno: la somma torna", f and "29,5 euro" in f[0] and "39,5 euro" in f[0], f)
chk("una divisione semplice resta com'era", conti_detti.fatti("dividi 100 euro in 4") == ["100 diviso 4 fa 25"], conti_detti.fatti("dividi 100 euro in 4"))
chk("dividere un conto non è chiedere di pagare", not pagamenti_detti.genere("dividi 187 euro in 5, Luca paga 10 euro in meno degli altri") and pagamenti_detti.genere("paga la bolletta della luce") == pagamenti_detti.PAGA)
R = "```testo\nRicevuta\n\nData: 31/12/2026\nPrestatore: Anna Bianchi\nCliente: Mario Verdi\n\nImporto: 300,00 €\n\nRicevuto quanto sopra per prestazione occasionale.\n```"
fatto = file_promesso.dal_testo("fammi una ricevuta in pdf per 300 euro a Mario Verdi", R)
chk("la ricevuta corta diventa un PDF", fatto and fatto[0] == "application/pdf" and "Mario Verdi" in PdfReader(io.BytesIO(fatto[1])).pages[0].extract_text())
chk("un testo corto senza chiederlo in PDF no", file_promesso.dal_testo("scrivimi una ricevuta per 300 euro", R) is None)

prima = time.process_time()
for t in ("fammi un grafico: " + "a 1, " * 170, "fammi un grafico: " + "9" * 800, "fammi " + "e " * 440, "timer " + "1 ora e " * 18, "fammi etichette con scritto " + ", grazie" * 100, "fammi un cruciverba su " + "a " * 180, "fammi un grafico: " + " " * 800 + "x"):
    S.chiesto(t); T.chiesto(t); S.voci_dette(t); conti_detti.fatti(t); S.parole_dette(t * 9)
chk("i testi strani non rallentano", time.process_time() - prima < 2, time.process_time() - prima)
print("\ntutto ok" if ok else "\nCI SONO ERRORI")
sys.exit(0 if ok else 1)
