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
for q in ("mi serve un regalo per mia nonna, fa 80 anni. spendo massimo 30 euro, le piacciono i cruciverba e l'orto", "voglio regalare a mia nipote un calendario 2027", "fammi un riassunto del libro sul sudoku", "dammi un consiglio: comprare le etichette con scritto il nome?",
          "vorrei sapere quanto costa un cartello con scritto affittasi", "voglio andare a giocare a tombola con le cartelle della tombola di mia zia", "fammi un esempio di lettera per il menu da stampare: pasta, pizza", "mi serve una mano, ho perso il biglietto da visita di Anna Bianchi, idraulico, tel 333 0000000",
          "attestato di lingua per l'università", "cartello bianco scritto a mano al posto della targa", "crea una storia dove un bimbo trova un attestato per Leo, corso di nuoto"):
    chk(f"ne parla e basta: {q[:60]}", S.chiesto(q) is None, S.chiesto(q))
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

# --- calendario, cartello, tombola, biglietti da visita
from datetime import date  # noqa: E402
chk("la Pasqua", [S.pasqua(a) for a in (2024, 2026, 2027, 2038)] == [date(2024, 3, 31), date(2026, 4, 5), date(2027, 3, 28), date(2038, 4, 25)])
for seme in range(200):
    c = S.cartella(random.Random(seme))
    bene = all(sum(map(bool, r)) == 5 for r in c) and all((n := [r[k] for r in c if r[k]]) and n == sorted(set(n)) and all((k * 10 or 1) <= x <= (90 if k == 8 else k * 10 + 9) for x in n) for k in range(9))
    if not bene:
        break
chk("la cartella della tombola è come quelle vere", bene, c)
for q, tipo, pagine in (("fammi un calendario di gennaio 2027 da stampare", "calendario", 1), ("fammi un calendario 2027", "calendario", 12), ("fammi un cartello da stampare con scritto TORNO SUBITO", "cartello", 1), ("fammi 6 cartelle della tombola", "tombola", 2),
                         ("fammi un biglietto da visita per Anna Bianchi, parrucchiera, tel 333 0000000", "biglietti", 1), ("fammi un cartello con scritto " + "attenzione al gradino " * 7, "cartello", 1)):
    c = S.chiesto(q)
    chk(f"{q[:50]}: {pagine} pagine", c and c["tipo"] == tipo and len(PdfReader(io.BytesIO(S.fatto(c)[0][1][2])).pages) == pagine, c)
for q in ("fammi un calendario editoriale per instagram di gennaio", "fammi il calendario di gennaio con i turni di Anna", "fammi un calendario delle partite della Juve 2027", "fammi un biglietto da visita elegante col logo per Anna", "fammi un biglietto di auguri per Anna",
          "fammi un cartello col disegno di un cane con scritto attenti al cane", "come si gioca a tombola?", "fammi un'app per la tombola"):
    chk(f"non è suo: {q}", S.chiesto(q) is None, S.chiesto(q))

# --- inviti e volantini: solo le parole sue, e solo se i dati ci sono (1/1/2027)
c = S.chiesto("fammi un invito per il compleanno di Leo, sabato 16 gennaio alle 16, via Roma 3 Lecce, confermare al 333 0000000. Grazie")
chk("l'invito coi suoi dati", c == {"tipo": "avviso", "che": "invito", "titolo": "Compleanno di Leo", "righe": ["sabato 16 gennaio alle 16", "via Roma 3 Lecce", "confermare al 333 0000000"]}, c)
c = S.chiesto("crea un volantino per il torneo di calcetto\nsabato 20 marzo ore 15\niscrizione 10,50 euro a squadra")
chk("il volantino a righe, col prezzo intero", c and c["righe"][1] == "iscrizione 10,50 euro a squadra", c)
file, detto = S.fatto(c)
chk("immagine e PDF", [t for _n, t, _d in file] == ["image/png", "application/pdf"] and "volantino" in detto, detto)
for q in ("fammi un invito per il matrimonio", "scrivimi un invito per la cena, venerdì alle 20, casa mia", "fammi un volantino per la mia pizzeria con una foto, aperti dalle 18, via Roma 2", "fammi un invito per la festa, sabato alle 9, che sia simpatico, casa mia",
          "ho perso l'invito per la festa, era sabato 3, alle 9", "fammi un volantino per la mia palestra", "voglio rispondere a un invito per la cena, sabato alle 20, in via Roma"):
    chk(f"l'invito resta all'AI: {q[:50]}", S.chiesto(q) is None, S.chiesto(q))

# --- attestato, menu, segnaposto, schemi
for q, tipo in (("fammi un attestato di partecipazione in pdf per Leo Verdi, corso di nuoto 2026", "attestato"), ("fammi il menu del pranzo di natale da stampare: antipasto misto, lasagne, arrosto con patate, panettone", "menu"), ("mi servono i segnaposto per il matrimonio: Anna, Luca, Sara, Marco", "segnaposto")):
    c = S.chiesto(q)
    chk(f"{tipo}: {q[:50]}", c and c["tipo"] == tipo and len(PdfReader(io.BytesIO(S.fatto(c)[0][1][2])).pages) == 1, c)
chk("l'attestato ha nome e corso", S.chiesto("fammi un attestato di partecipazione in pdf per Leo Verdi, corso di nuoto 2026") == {"tipo": "attestato", "che": "partecipazione", "nome": "Leo Verdi", "per": "corso di nuoto 2026"})
for q in ("fammi un menu settimanale da stampare: niente glutine, niente latte", "mi serve un attestato di malattia", "fammi il menu del ristorante da stampare: pasta 8 €, pizza 7 €", "idee per i segnaposto: matrimonio al mare", "fammi un attestato"):
    chk(f"non è suo: {q}", S.chiesto(q) is None, S.chiesto(q))
alb = [{"nome": "Anna", "nota": "Titolare"}, {"nome": "Luca", "sotto": "anna"}, {"nome": "Sara", "sotto": "Anna"}, {"nome": "Leo", "sotto": "Luca"}]
chk("l'albero", apre(S.schema(alb, "albero", "Negozio"))[0] >= 700)
chk("un albero che gira su se stesso non si blocca", apre(S.schema([{"nome": "a", "sotto": "b"}, {"nome": "b", "sotto": "a"}, {"nome": "c", "sotto": "c"}, {"nome": "d", "sotto": "chissà"}]))[0] >= 700)
chk("un albero largo o profondo", apre(S.schema([{"nome": "capo"}] + [{"nome": f"persona {k}", "sotto": "capo"} for k in range(59)]))[1] > 3000 and apre(S.schema([{"nome": f"n{k}", "sotto": f"n{k - 1}"} for k in range(60)]))[1] > 3000)
chk("il Gantt", apre(S.schema([{"nome": "Scavi", "inizio": "2027-03-01", "fine": "2027-03-10"}, {"nome": "Muri", "inizio": "2027-03-26", "fine": "2029-04-20"}], "gantt"))[0] == 1500)
for male in (([], "albero"), ("ciao", "gantt"), ([{"nome": "a"}, {"nome": "b"}], "gantt"), ([{"nome": "a", "inizio": "1000-01-01"}, {"nome": "b", "inizio": "2027-01-01"}], "gantt"), ([None, {"nome": ""}], "albero")):
    try:
        S.schema(*male); chk(f"schema, si ferma: {str(male)[:40]}", False)
    except ValueError:
        chk(f"schema, si ferma: {str(male)[:40]}", True)
from app import non_chiesto as NC  # noqa: E402
FIRMA = {"html": "<p>Anna Bianchi 333 0000000 anna@example.com</p>"}
for q, ferma in (("fammi una firma per le mail: Anna Bianchi, tel 333 0000000, anna@example.com", True), ("fammi un organigramma: titolare Anna, sotto Luca", True), ("fammi un sito per la parrucchiera Anna, tel 333 0000000", False), ("fammi un invito online per la festa", False),
                 ("fammi una pagina con l'organigramma da mandare ai soci", False), ("fammi un gioco del serpente", False), ("fammi una lista delle cose da portare", False), ("", False)):
    chk(f"online {'no' if ferma else 'sì'}: {q[:50]}", bool(NC.online(FIRMA, q)) == ferma, NC.online(FIRMA, q))
chk("una pagina già online si corregge", NC.online({**FIRMA, "id": "abc"}, "correggi la firma") == "")

# --- a caso
from app import a_caso as A, codice_fiscale as F  # noqa: E402
nuove = [A.password(20) for _ in range(300)]
chk("password: tutte diverse, coi quattro tipi, senza segni che si confondono", len(set(nuove)) == 300 and all(len(p) == 20 and any(x.islower() for x in p) and any(x.isupper() for x in p) and any(x.isdigit() for x in p) and any(x in A._SEGNI for x in p) and not set(p) & set("0O1lI") for p in nuove))
chk("password dalla chat", "```testo\n" in chat("generami una password sicura")["reply"])
chk("password di 12", len(A.risposta("dammi una password di 12 caratteri").split("\n")[1]) == 12)
gente = {"Anna", "Luca", "Sara", "Marco", "Leo", "Gino"}
usciti = [set(__import__("re").findall(r"Anna|Luca|Sara|Marco|Leo", A.risposta("estrai a sorte 2 nomi tra Anna, Luca, Sara, Marco e Leo"))) for _ in range(200)]
chk("sorteggio: sempre due, e prima o poi tutti", all(len(u) == 2 for u in usciti) and len(set.union(*usciti)) == 5)
sq = A.risposta("dividi in 2 squadre a caso: Anna, Luca, Sara, Marco, Leo, Gino")
chk("squadre: tutti e una volta sola", sorted(__import__("re").findall("|".join(gente), sq)) == sorted(gente) and sq.count("Squadra") == 2, sq)
numeri = [A.risposta("dimmi un numero a caso tra 1 e 3") for _ in range(100)]
chk("numeri: dal primo all'ultimo", {n[-4] for n in numeri} == {"1", "2", "3"}, set(numeri))
for q in ("testa o croce?", "tira due dadi", "lancia una moneta", "scegli a caso tra pizza, sushi e hamburger", "estrai 6 numeri da 1 a 90", "fammi 3 gruppi a caso con Anna, Luca, Sara, Marco, Leo, Gino"):
    chk(f"a caso: {q}", bool(A.risposta(q)))
for q in ("la mia password è sicura?", "ho dimenticato la password", "come creo una password sicura?", "fammi un'app che estrae a sorte tra Anna e Luca", "scegli tra pizza e sushi", "crea una password facile da ricordare", "dividi in 2 squadre equilibrate: Anna, Luca, Sara, Leo", "quanti numeri ci sono tra 1 e 90?",
          "scrivi una storia su un dado", "dividi 100 euro in 2 gruppi", "genera la password dell'app per gmail", "mi serve aiuto con la password di windows", "Pesce fresco: come si riconosce, quanto dura", "Vecchi estratti conto: averne una copia o contestarli", "il pesce va bene tra carne e verdura?", "Creare una password sicura, e ricordarsela", "scegli tu tra mare e montagna", "voglio sapere se la password va cambiata"):
    chk(f"non è a caso: {q}", not A.risposta(q), A.risposta(q))

# --- codice fiscale
chk("codice fiscale noto", F.calcola("Rossi", "Mario", date(1985, 12, 10), False, "San Giuliano Terme") == "RSSMRA85T10A562S")
chk("codice fiscale dalla chat", "RSSMRA85C03H501" + F.controllo("RSSMRA85C03H501") in chat("calcolami il codice fiscale di Mario Rossi nato a Roma il 3 marzo 1985")["reply"])
chk("donna, cognome in due parole, data a numeri", "DLCNNA90S52H223" in F.risposta("dimmi il codice fiscale di Anna De Luca, nata il 12/11/1990 a Reggio nell'Emilia"), F.risposta("dimmi il codice fiscale di Anna De Luca, nata il 12/11/1990 a Reggio nell'Emilia"))
chk("nome con quattro consonanti e cognome corto", F.calcola("Fo", "Gianfranco", date(2001, 1, 1), False, "Forlì").startswith("FOXGFR01A01D704"))
for q in ("calcola il codice fiscale di Leo Verdi nato in Marocco il 3 marzo 1985", "calcola il codice fiscale di Leo Verdi nato a Roma il 31 febbraio 1985", "a cosa serve il codice fiscale di mio figlio?", "calcola il codice fiscale di Leo Verdi nato a Roma il 3 pippo 1985"):
    chk(f"lo lascia all'AI: {q[:60]}", F.risposta(q) == "", F.risposta(q))

# --- conti e ricevute
f = conti_detti.fatti("dividi 187,50 euro in 5 ma Luca non ha bevuto e paga 10 euro in meno degli altri")
chk("uno paga di meno: la somma torna", f and "29,5 euro" in f[0] and "39,5 euro" in f[0], f)
chk("una divisione semplice resta com'era", conti_detti.fatti("dividi 100 euro in 4") == ["100 diviso 4 fa 25"], conti_detti.fatti("dividi 100 euro in 4"))
chk("dividere un conto non è chiedere di pagare", not pagamenti_detti.genere("dividi 187 euro in 5, Luca paga 10 euro in meno degli altri") and pagamenti_detti.genere("paga la bolletta della luce") == pagamenti_detti.PAGA)
R = "```testo\nRicevuta\n\nData: 31/12/2026\nPrestatore: Anna Bianchi\nCliente: Mario Verdi\n\nImporto: 300,00 €\n\nRicevuto quanto sopra per prestazione occasionale.\n```"
fatto = file_promesso.dal_testo("fammi una ricevuta in pdf per 300 euro a Mario Verdi", R)
chk("la ricevuta corta diventa un PDF", fatto and fatto[0] == "application/pdf" and "Mario Verdi" in PdfReader(io.BytesIO(fatto[1])).pages[0].extract_text())
for no in ("sudoku: come si risolve?", "sudoku, trucchi per i difficili", "cruciverba: 5 lettere, capitale della Norvegia", "cruciverba di oggi del giornale, 3 verticale: fiume francese", "parole nascoste nel testo di Dante", "cartello vietato fumare dove si compra?", "fammi un cartello stradale"):
    chk(f"vuole una mano, non un foglio: {no[:50]}", S.chiesto(no) is None, S.chiesto(no))
for si, atteso in {"fammi un cartello vietato fumare": {"tipo": "cartello", "scritta": "Vietato fumare"}, 'fammi il cartello "Torno subito" da stampare': {"tipo": "cartello", "scritta": "Torno subito"},
                   "parole nascoste: casa, mare, sole, luna": {"tipo": "nascoste", "quante": 4, "tema": "", "parole": ["casa", "mare", "sole", "luna"], "bimbi": False}, "tombola da stampare 6 cartelle": {"tipo": "tombola", "quante": 6},
                   "fammi le etichette per i barattoli: sale, zucchero, farina": {"tipo": "etichette", "testi": ["Sale", "Zucchero", "Farina"], "quante": 3}}.items():
    chk(f"il foglio giusto: {si[:50]}", S.chiesto(si) == atteso, S.chiesto(si))
chk("«parole di 5 lettere» non e' l'elenco", (S.chiesto("fammi un cruciverba con parole di 5 lettere") or {}).get("parole") == [], S.chiesto("fammi un cruciverba con parole di 5 lettere"))
chk("un testo corto senza chiederlo in PDF no", file_promesso.dal_testo("scrivimi una ricevuta per 300 euro", R) is None)

prima = time.process_time()
for t in ("fammi un grafico: " + "a 1, " * 170, "fammi un grafico: " + "9" * 800, "fammi " + "e " * 440, "timer " + "1 ora e " * 18, "fammi etichette con scritto " + ", grazie" * 100, "fammi un cruciverba su " + "a " * 180, "fammi un grafico: " + " " * 800 + "x", "calcola il codice fiscale di " + "a " * 130 + "nato a " + "b " * 60, "estrai a sorte tra " + "a, " * 480, "fammi un calendario 2027 " + "per il " * 120, "fammi un biglietto da visita per " + "a - " * 60, "fammi una password " + "di 8 " * 40):
    S.chiesto(t); T.chiesto(t); A.risposta(t); F.risposta(t); S.voci_dette(t); conti_detti.fatti(t); S.parole_dette(t * 9)
chk("i testi strani non rallentano", time.process_time() - prima < 2, time.process_time() - prima)
# Fino in fondo, dalla frase al file: qui un nome sbagliato in ai_router.py si vede (1/1/2027)
import asyncio  # noqa: E402
from app import ai_router as R, media as M  # noqa: E402
messi_ = []
M.salva_media = lambda chi, tipo, dati: messi_.append(tipo) or f"m{len(messi_)}"
for q, quanti in (("fammi un invito per la festa, sabato 16 gennaio 2027, via Roma 3", 2), ("fammi un invito per la festa, sabato 31 giugno, via Roma 3", 0), ("fammi 2 sudoku facili", 2), ("fammi il menu del pranzo da stampare: lasagne, arrosto, panettone", 2)):
    messi_.clear()
    r = asyncio.run(R._disegnato(q, "prova", {}))
    chk(f"dalla frase al file: {q[:50]}", len(messi_) == quanti and bool(r) == bool(quanti), (messi_, r))

print("\ntutto ok" if ok else "\nCI SONO ERRORI")
sys.exit(0 if ok else 1)
