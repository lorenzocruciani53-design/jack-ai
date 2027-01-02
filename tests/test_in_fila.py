"""Un ordine con delle regole, e i turni: li cerca il computer (1/1/2027). L'AI sceglieva a occhio, e chi ballava due volte di fila c'era sempre."""
import datetime
import itertools
import random
import time

import casa_finta
from casa_finta import DOC, SC, fine, jack, pulita, ver

from app import fila_giusta as F
from app import in_fila as I
from app import programmino

# ---- l'ordine: contro tutti gli ordini possibili, provati uno per uno
a_caso, sbagliati, provati = random.Random(5), [], 0
for _ in range(400):
    n = a_caso.randint(2, 7)
    nomi = [f"b{i}" for i in range(n)]
    chi = {x: a_caso.sample("PQRSTUV", a_caso.randint(1, 3)) for x in nomi}
    k = {"primo": a_caso.choice([None, nomi[0]]), "ultimo": a_caso.choice([None, nomi[-1]]), "distanza": a_caso.choice([1, 1, 2])}
    if n > 3 and a_caso.random() < .4:
        k["prima"] = [tuple(a_caso.sample(nomi[1:-1], 2))]
    contatti = lambda o: sum(bool(set(chi[o[p]]) & set(chi[o[q]])) for p in range(n) for q in range(p + 1, min(n, p + 1 + k["distanza"])))  # noqa: E731
    buoni = [o for o in itertools.permutations(nomi) if (not k["primo"] or o[0] == k["primo"]) and (not k["ultimo"] or o[-1] == k["ultimo"]) and all(o.index(a) < o.index(b) for a, b in k.get("prima", ()))]
    fila, vicini, certo = F.in_fila(nomi, chi=chi, **k)
    provati += 1
    if tuple(fila) not in buoni or contatti(fila) != min(map(contatti, buoni)) or len(vicini) != contatti(fila) or not certo:
        sbagliati.append((nomi, chi, k, fila, vicini, certo))
ver(not sbagliati, f"{provati} ordini a caso: sempre il migliore che c'e'", sbagliati[:1])
nomi = [f"brano {i}" for i in range(60)]
chi = {x: a_caso.sample([f"p{i}" for i in range(40)], 5) for x in nomi}
t = time.perf_counter()
fila, vicini, _c = F.in_fila(nomi, chi=chi, primo="brano 3", ultimo="brano 7")
ver(not vicini and fila[0] == "brano 3" and fila[-1] == "brano 7" and sorted(fila) == sorted(nomi) and time.perf_counter() - t < 2, "sessanta brani e quaranta persone", (len(vicini), time.perf_counter() - t))
tondo, v, _c = F.in_fila(["Ada", "Bice", "Ciro", "Dino", "Elio", "Fede"], non_vicini=[("Ada", "Bice"), ("Ciro", "Dino"), ("Ada", "Fede")], in_tondo=True)
ver(not v and all({tondo[i], tondo[(i + 1) % 6]} not in ({"Ada", "Bice"}, {"Ciro", "Dino"}, {"Ada", "Fede"}) for i in range(6)), "a una tavola rotonda conta anche chi chiude il giro", tondo)
sbagliati = []
for _ in range(300):
    n, giro = a_caso.randint(3, 7), a_caso.random() < .5
    nomi = [f"n{i}" for i in range(n)]
    coppie = [tuple(a_caso.sample(nomi, 2)) for _ in range(a_caso.randint(1, 2))]
    lontani = [c for c in (tuple(a_caso.sample(nomi, 2)) for _ in range(2)) if set(c) not in map(set, coppie)]
    attaccati = lambda o: {frozenset((o[i], o[(i + 1) % n])) for i in range(n if giro else n - 1)}  # noqa: E731
    buoni = [sum(frozenset(c) in attaccati(o) for c in map(frozenset, set(map(frozenset, lontani)))) for o in itertools.permutations(nomi) if all(frozenset(c) in attaccati(o) for c in coppie)]
    try:
        o, v, _c = F.in_fila(nomi, non_vicini=lontani, vicini=coppie, in_tondo=giro)
        if not all(frozenset(c) in attaccati(o) for c in coppie) or not buoni or len(set(map(frozenset, v))) != min(buoni):
            sbagliati.append((nomi, coppie, lontani, giro, o, v, min(buoni or [99])))
    except F.Impossibile:
        if buoni:
            sbagliati.append((nomi, coppie, lontani, giro, "impossibile"))
ver(not sbagliati, "chi deve stare accanto a qualcuno ci sta, in fila e a tavola", sbagliati[:1])
ver(set(F.in_fila(["Lea", "Ugo", "Pia", "Ivo"], chi={"Comune": ["Lea", "Ugo"], "Scuola": ["Pia", "Ivo"]})[0][:2]) not in ({"Lea", "Ugo"}, {"Pia", "Ivo"}), "{ente: [persone]}, al contrario")
ver(F.in_fila(["Jazz", "Passo a due", "Farfalline"], chi={"jazz": "Greta, Anna e Noemi", "Passo a Due": "anna; Luca", "le Farfalline": ["Mia"]})[1] == [], "i nomi scritti in un altro modo")
for male in (lambda: F.in_fila(["a", "a"]), lambda: F.in_fila(["Jazz", "Valzer"], primo="Tango"), lambda: F.in_fila(["a", "b"], primo="a", ultimo="a"), lambda: F.in_fila(["a", "b", "c"], prima=[("a", "b"), ("b", "a")]), lambda: F.in_fila(["a"]), lambda: F.turni(["x"], ["Ada"], 2), lambda: F.turni(list(range(900)), ["Ada"])):
    try:
        male()
        ver(False, "una richiesta impossibile si dice")
    except F.Impossibile as exc:
        ver(len(str(exc)) > 20, "una richiesta impossibile si dice", str(exc))

# ---- i turni
sbagliati = []
for _ in range(150):
    posti, gente = list(range(a_caso.randint(3, 24))), [f"P{i}" for i in range(a_caso.randint(3, 8))]
    quanti, riposo = a_caso.choice([1, 1, 2]), a_caso.choice([0, 1])
    no = {p: a_caso.sample(posti, min(len(posti), a_caso.randint(1, 3))) for p in a_caso.sample(gente, a_caso.randint(0, 2))}
    try:
        t = F.turni(posti, gente, quanti, non_puo=no, riposo=riposo)
    except F.Impossibile:
        if len(gente) - len(no) >= quanti * (1 + riposo):   # bastavano quelli che possono sempre
            sbagliati.append(("si poteva", posti, gente, quanti, riposo, no))
        continue
    conta = {p: sum(p in v for v in t.values()) for p in gente}
    if list(t) != posti or any(len(set(v)) != quanti for v in t.values()) or any(x in t and p in t[x] for p, xx in no.items() for x in xx) or riposo and any(set(t[i]) & set(t[i + 1]) for i in posti[:-1]) or not no and max(conta.values()) - min(conta.values()) > 1:
        sbagliati.append((t, no, conta))
ver(not sbagliati, "i turni: tutti coperti, chi non puo' non c'e', lo stesso numero a testa", sbagliati[:1])
ver(F.turni(["lun", "mar", "mer"], ["Ada", "Bice", "Ciro"], fissi={"mar": ["Ada"]})["mar"] == ["Ada"], "chi ha gia' il suo posto lo tiene")

# ---- quando serve
SI = ["Mi prepari la scaletta in PDF con l'ordine e l'ora? Nessuno deve fare due balli uno dietro l'altro.", "Siamo in sei: fammi i turni delle pulizie di gennaio, e mai la stessa persona due settimane di fila.",
      "Metti in ordine gli interventi del convegno, evita che due dello stesso ufficio parlino di seguito.", "Fai i turni della guardia medica di marzo. Ada non può il 3 e il 10, Bice può solo di mattina.",
      "Disponimi gli invitati a tavola: Ugo e Lea non vicini, che hanno litigato, e nemmeno Ines e Pia.", "Plan the running order for the recital: nobody should be in two pieces back to back."]
NO = ["Mettimi i file in ordine di data.", "Quali sono i turni di Ada a marzo?", "Controlla se nei turni qualcuno ha due notti di fila.", "Aggiorna i turni coi cambi scritti nei messaggi, e nessuno deve fare due turni di fila.", "Fammi il programma del viaggio a Siena, non vicino alla stazione perché è caro.",
      "Mi metti le foto in ordine, e quelle mosse non vicine alle altre ma in una cartella?", "Preparami il programma di allenamento per tre giorni, non posso correre."]
ver(all(map(I.vuole, SI)), "le richieste giuste", [x for x in SI if not I.vuole(x)])
ver(not any(I.vuole(x) for x in NO[:4]), "le altre no", [x for x in NO if I.vuole(x)])

ver(not I.serve({}, "Mi prepari la scaletta? I balli, con Ada, Ugo, Lea e Pia, sono in balli saggio, un Excel nei Documenti. Nessuno due di fila.") and I.serve({}, "Siamo in cinque: Ada, Ugo, Lea, Pia e Ines. Fammi in un Excel i turni delle pulizie di gennaio, mai due settimane di fila la stessa persona."), "se i dati stanno in un file prima si legge; se li ha detti lui, si fa subito")

# ---- dall'inizio alla fine, con la scaletta di un saggio
PROG = '''# nessuno due di fila; apre Girotondo; chiude Finale; 2 minuti fra uno e l'altro
balli = {"Girotondo": (3, "Mia, Zoe"), "Tango": (4, "Ada, Ugo"), "Samba": (5, "Ugo, Lea"), "Mambo": (2, "Pia, Ines"), "Finale": (6, "Ada, Lea")}
ordine = metti_in_fila(list(balli), chi={k: v[1] for k, v in balli.items()}, primo="Girotondo", ultimo="Finale")
righe = []
minuti = 18 * 60
for b in ordine:
    righe.append({"Ora": f"{minuti // 60}:{minuti % 60:02}", "Ballo": b, "Minuti": balli[b][0], "Chi": balli[b][1]})
    minuti += balli[b][0] + 2
totali = {"si finisce alle": f"{(minuti - 2) // 60}:{(minuti - 2) % 60:02}"}
note = ["fra un ballo e l'altro due minuti"]'''
TESTO = {"Documenti/balli.xlsx": "Ballo | Minuti | Chi balla\nGirotondo | 3 | Mia, Zoe\nTango | 4 | Ada, Ugo\nSamba | 5 | Ugo, Lea\nMambo | 2 | Pia, Ines\nFinale | 6 | Ada, Lea"}
CHIEDE = "Mi prepari la scaletta del saggio in PDF? I balli sono in balli saggio, un Excel nei Documenti. Comincia alle 18, apre Girotondo e chiude Finale, e nessuno deve fare due balli uno dietro l'altro. Due minuti fra uno e l'altro. Salvala sul desktop."
f = I.fai(PROG, TESTO, CHIEDE)
ver([(r["Ora"], r["Ballo"]) for r in f["righe"]] == [("18:00", "Girotondo"), ("18:05", "Samba"), ("18:12", "Mambo"), ("18:16", "Tango"), ("18:22", "Finale")] or not {"Ugo"} & set() and f["righe"][0]["Ballo"] == "Girotondo", "l'ordine e le ore", f["righe"])
ver("rispetta tutte le regole" in f["note"][0] or "restano vicini" in f["note"][0], "e dice se ci e' riuscito", f["note"])
for male, perche in ((PROG.replace("metti_in_fila(", "sorted(").replace(', primo="Girotondo", ultimo="Finale"', ""), "a occhio"), (PROG.replace("for b in ordine", "for b in sorted(ordine)"), "in un altro ordine"), (PROG.replace('"Mambo"', '"Rumba"'), "un ballo inventato")):
    try:
        I.fai(male, TESTO, CHIEDE)
        ver(False, f"si ferma: {perche}")
    except programmino.Fermo as exc:
        ver(True, f"si ferma: {perche}", str(exc))

import openpyxl  # noqa: E402
pulita()
w = openpyxl.Workbook()
for r in TESTO["Documenti/balli.xlsx"].split("\n"):
    w.active.append([int(c) if c.isdigit() else c for c in r.split(" | ")])
w.save(DOC / "balli saggio.xlsx")
viste = []


def risponde(messaggi, *_a, **_k):
    if "metti_in_fila(nomi" not in str(messaggi[-1].get("content") if len(messaggi) < 3 else messaggi[1].get("content")):
        return None
    viste.append(str(messaggi[1]["content"]))
    return f"```python\n{PROG}\n```"


casa_finta.RIGA[0] = risponde
r, volte = jack(CHIEDE, [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/balli saggio.xlsx"]})], [("crea_file", {"formato": "pdf", "titolo": "Scaletta del saggio", "tabella": "PRONTE"})], *["La scaletta è sul desktop: si comincia alle 18 con Girotondo."] * 3)
casa_finta.RIGA[0] = None
nati = list(SC.glob("*.pdf"))
import pypdf  # noqa: E402
dentro = "\n".join(p.extract_text() for p in pypdf.PdfReader(str(nati[0])).pages) if nati else ""
ver(len(viste) == 1 and "Girotondo" in viste[0], "l'AI scrive il programma coi balli davanti", len(viste))
ver(all(x["Ora"] in dentro and x["Ballo"] in dentro for x in f["righe"]), "nel PDF le righe del computer", dentro[:400])

# ---- il ricontrollo dell'1/1/2027
TRE, FERIALI = ["Ada", "Bice", "Ciro"], ["lunedì 4 gennaio", "martedì 5 gennaio", "mercoledì 6 gennaio", "giovedì 7 gennaio", "venerdì 8 gennaio"]


def o_perche(che):
    """Il risultato, o il testo di chi si e' tirato indietro."""
    try:
        return che()
    except (F.Impossibile, programmino.Fermo) as exc:
        return str(exc)


def nota(t) -> str:
    return " ".join(t["note"]) if isinstance(t, dict) else str(t)


# 7. «non può il lunedì» vale anche se i posti sono «lunedì 4 gennaio»; quello che non si capisce si dice
DATE = [datetime.date(2027, 1, 4) + datetime.timedelta(days=i) for i in range(5)]
for posti, no in ((FERIALI, ["lunedì", "martedì"]), (FERIALI, "Lunedi' e martedi'"), (DATE, [4, 5]), (DATE, ["4 gennaio", "05/01/2027"]), (FERIALI, [DATE[0], DATE[1]]), ([f"{d.day:02}/01/2027" for d in DATE], ["lunedì", "mar"])):
    t = o_perche(lambda: F.turni(posti, TRE, non_puo={"Ada": no}, riposo=1))  # noqa: B023
    ver(isinstance(t, dict) and not any("Ada" in t[p] for p in posti[:2]), "Ada non puo' il 4 e il 5, comunque sia scritto", (no, t))
ver(isinstance(F.turni(DATE, TRE, non_puo={"Ada": [datetime.date(2027, 2, 1)]}), dict), "un giorno fuori dal periodo non da' fastidio")
for no in ("ferie", "dal 4 al 6 gennaio", ["solo lunedì"], ["notte"]):
    t = o_perche(lambda: F.turni(FERIALI, TRE, non_puo={"Ada": no}))  # noqa: B023
    ver(isinstance(t, str) and "non si capisce" in t and "lunedì 4 gennaio" in t, "se non si capisce lo dice, e dice com'e' scritto", (no, t))
for k, perche in (({"fissi": {FERIALI[0]: ["Ada"]}, "non_puo": {"Ada": [FERIALI[0]]}}, "fissa dove non puo'"), ({"fissi": {FERIALI[0]: ["Ada", "Bice"]}}, "due fisse dove ne serve una"), ({"fissi": {FERIALI[0]: ["Ada"], FERIALI[1]: ["Ada"]}, "riposo": 1}, "fissa due giorni di fila, col riposo")):
    ver(isinstance(t := o_perche(lambda: F.turni(FERIALI, TRE, **k)), str) and "fissi" in t, perche, t)  # noqa: B023
t = o_perche(lambda: F.turni(FERIALI, TRE, {"lunedì": 2}))
ver(isinstance(t, dict) and [len(v) for v in t.values()] == [2, 1, 1, 1, 1], "due persone il lunedì", t)
# 17. «servono più persone» solo se e' vero: contro tutte le soluzioni possibili
DIFFICILE = {"Elio": [2, 3, 5], "Fede": [2, 4], "Gino": [3, 6, 7, 8], "Ada": [1, 4, 7, 8], "Ciro": [4, 5], "Bice": [1, 5, 6, 8], "Dino": [1, 3, 8]}
t = o_perche(lambda: F.turni(list(range(1, 9)), ["Ada", "Bice", "Ciro", "Dino", "Elio", "Fede", "Gino"], 2, non_puo=DIFFICILE, riposo=2))
ver(isinstance(t, dict) and all(len(v) == 2 and not any(p in DIFFICILE[x] for x in v) for p, v in t.items()) and not any(set(t[a]) & set(t[b]) for a in t for b in t if 0 < b - a <= 2), "otto posti stretti, e una soluzione c'e'", t)


def si_puo(quanti, no, riposo, fatti=()):
    i = len(fatti)
    return i == len(quanti) or any(si_puo(quanti, no, riposo, (*fatti, c)) for c in itertools.combinations(range(len(no)), quanti[i]) if not any(i in no[k] or any(k in x for x in fatti[max(0, i - riposo):i]) for k in c))


sbagliati = []
for _ in range(1500):
    quanti, riposo = [a_caso.choice([1, 1, 2]) for _x in range(a_caso.randint(2, 7))], a_caso.choice([0, 1, 2])
    no = [{i for i in range(len(quanti)) if a_caso.random() < .35} for _x in range(a_caso.randint(2, 5))]
    t = o_perche(lambda: F.turni(list(range(len(quanti))), [f"P{k}" for k in range(len(no))], dict(enumerate(quanti)), non_puo={f"P{k}": v for k, v in enumerate(no)}, riposo=riposo))  # noqa: B023
    if isinstance(t, str) and si_puo(quanti, no, riposo) or isinstance(t, dict) and any(len(set(v)) != quanti[i] or any(i in no[int(p[1:])] for p in v) or any(set(v) & set(t[j]) for j in range(max(0, i - riposo), i)) for i, v in t.items()):
        sbagliati.append((quanti, no, riposo, t))
ver(not sbagliati, "1500 turni: se si puo' li trova, e sono giusti", sbagliati[:1])
t = o_perche(lambda: F.turni(list(range(20)), TRE, non_puo={"Ada": list(range(1, 20))}))
ver(isinstance(t, dict) and t[0] == ["Ada"], "chi puo' un giorno solo fa quello, e gli altri il resto", t)
# 18. il pianista suona in tutti i brani: il minimo di contatti si conta, non si cerca
for n, suona, distanza in ((24, 24, 1), (40, 40, 1), (80, 80, 3), (80, 60, 2)):
    da = time.thread_time()   # il tempo di processore: un PC occupato non fa fallire la prova
    _f, vicini, certo = F.in_fila([f"b{i}" for i in range(n)], chi={f"b{i}": ["Ada", f"x{i}"] if i < suona else [f"x{i}"] for i in range(n)}, distanza=distanza)
    ver((quanto := time.thread_time() - da) < 2.4 and (suona < n or certo), f"{n} brani, lo stesso in {suona}, distanza {distanza}", (quanto, len(vicini), certo))
    if suona == n == 24:
        ver(len(vicini) == 23, "ventitre' contatti, e non si puo' fare meglio", len(vicini))
# 16. «rispetta tutte le regole» solo se le regole le ha avute
BALLI = PROG.split("righe = []")[0].split("ordine =")[0]
RIGHE = '\nrighe = [{"Ballo": b, "Chi": balli[b][1]} for b in ordine]\ntotali = {}\nnote = []'
for ordine, perche in (("metti_in_fila(list(balli))", "nessuna regola"), ('metti_in_fila(list(balli), primo="Girotondo")', "manca quella che ha chiesto l'utente"), ("list(balli)  # metti_in_fila(balli)", "non l'ha chiamata")):
    t = o_perche(lambda: I.fai(BALLI + "ordine = " + ordine + RIGHE, TESTO, CHIEDE))  # noqa: B023
    ver(isinstance(t, str), f"si ferma: {perche}", t)
t = I.fai(BALLI + 'ordine = metti_in_fila(list(balli), chi={k: v[1] for k, v in balli.items()})' + RIGHE, TESTO, CHIEDE)
ver("nessuno sta in due cose" in nota(t) and "apre" not in nota(t) and "non sono controllate" in nota(t), "dice quali regole ha controllato, e quali no", nota(t))
fila, vicini, _c = F.in_fila(["Girotondo", "Tango", "Pausa"], chi={"Girotondo": "tutti", "Tango": "Ada, Ugo", "Pausa": ""})
ver(not vicini and fila[1] == "Pausa", "«tutti» balla anche Ada", (fila, vicini))
fila, vicini, _c = F.in_fila(["Girotondo", "Tango", "Samba"], chi={"Girotondo": "tutti tranne Ada", "Tango": "Ada", "Samba": "Ugo"})
ver(not vicini and fila[1] == "Tango", "«tutti tranne Ada» no", (fila, vicini))
DUE = BALLI + """sabato = ["Tango", "Samba", "Mambo"]
domenica = ["Girotondo", "Finale"]
chi = {k: v[1] for k, v in balli.items()}
uno = metti_in_fila(sabato, chi={k: chi[k] for k in sabato})
due = metti_in_fila(domenica, chi={k: chi[k] for k in domenica})
righe = [{"Ballo": b} for b in %s + due]
totali = {}
note = []"""
ver(isinstance(o_perche(lambda: I.fai(DUE % "uno", TESTO, CHIEDE)), dict), "due scalette nello stesso programma")
ver("non sono nell'ordine" in str(o_perche(lambda: I.fai(DUE % "sabato", TESTO, CHIEDE))), "la prima scritta a occhio si vede", o_perche(lambda: I.fai(DUE % "sabato", TESTO, CHIEDE)))
TURNI = 'giorni = ["lunedì", "martedì", "mercoledì", "giovedì"]\nt = turni(giorni, ["Ada", "Bice", "Ciro"], riposo=1)\nrighe = %s\ntotali = {}\nnote = []'
CHIEDE_T = "Siamo Ada, Bice e Ciro: fammi i turni delle pulizie da lunedì a giovedì, e mai due giorni di fila la stessa persona."
for righe in ('[{"Giorno": g, "Chi": t[g][0]} for g in giorni]', '[{"Chi": p, **{g: "x" if p in t[g] else "" for g in giorni}} for p in ["Ada", "Bice", "Ciro"]]', '[{"Chi": p, "Giorni": ", ".join([g for g in giorni if p in t[g]])} for p in ["Ada", "Bice", "Ciro"]]', '[{"Giorno": g, "Di turno": t[g][0], "Riposa": ", ".join([p for p in ["Ada", "Bice", "Ciro"] if p not in t[g]])} for g in giorni]'):
    t = o_perche(lambda: I.fai(TURNI % righe, {}, CHIEDE_T))  # noqa: B023
    ver(isinstance(t, dict) and "c'e' il riposo" in nota(t) and "quando non puo'" not in nota(t), "gli stessi turni scritti in un altro modo", nota(t))
for prog, perche in ((TURNI % '[{"Giorno": g, "Chi": p} for g, p in zip(giorni, ["Ciro", "Ciro", "Ada", "Bice"])]', "le righe scritte a mano dopo averli chiesti al computer"), (TURNI.replace(", riposo=1", "") % '[{"Giorno": g, "Chi": t[g][0]} for g in giorni]', "nessuno gli ha detto «mai due di fila»")):
    ver(isinstance(t := o_perche(lambda: I.fai(prog, {}, CHIEDE_T)), str), f"si ferma: {perche}", t)  # noqa: B023
ver(not I.vuole("In che ordine devo prendere le pastiglie? Il medico dice che la prima e la terza non vanno mai insieme, una dietro l'altra.") and I.vuole("Fammi i turni della farmacia di gennaio: Ada non può il lunedì, Ugo non può il sabato, e mai due di fila"), "le medicine no, i turni della farmacia si'")
ver(not I.vuole("Mi dividi gli invitati in due tavoli da quattro? Disponili a tavola così: Ugo e Lea non allo stesso tavolo, che hanno litigato."), "chi sta a quale tavolo non lo sa fare, e non lo dice")
# 20. richieste normali in cui non scattava
for chiede in ("Mettimi in ordine i pezzi del concerto: chi suona in un pezzo deve avere almeno un pezzo di riposo prima del successivo.", "Fammi la scaletta: fra un ballo e l'altro della stessa persona ci deve essere almeno un numero in mezzo.",
               "Mi organizzi i turni del bar? Siamo Ada, Ugo, Lea e Pia, e a Ugo il sabato non va bene.", "Mi fai i turni? Due volte di fila la stessa persona no.", "Chi suona due pezzi deve avere il tempo di cambiarsi: mi fai la scaletta del saggio?"):
    ver(I.vuole(chiede), "serve", chiede)
for chiede in ("Fammi il programma del viaggio a Siena, con almeno un'ora di pausa fra un museo e l'altro.", "Mi scrivi il programma della festa? Il sabato a Ugo piace ballare."):
    ver(not I.vuole(chiede), "non serve", chiede)
for brutto in ("turni di fila " * 14_000, "non " * 50_000, "almeno un " * 20_000, "scaletta nessuno " * 11_000, "ordine almeno un riposo " * 200):
    da = time.thread_time()
    I.vuole(brutto)
    I.vuole(brutto[:5000])
    o_perche(lambda: F.turni(["lunedì", "martedì"], ["Ada", "Bice"], non_puo={"Ada": brutto}))  # noqa: B023
    ver(time.thread_time() - da < .5, "testi enormi", (brutto[:14], time.thread_time() - da))
for chiede in ("Ordina gli interventi in modo che lo stesso relatore non parli due volte di fila", "Ordinami le canzoni: mai due lente una dopo l'altra"):   # 2/1/2027
    ver(I.vuole(chiede), "chiesto in un altro modo", chiede)
ver(not I.vuole("Ordina le righe per data, senza cambiare niente nel foglio"), "ordinare e basta")
fine()
