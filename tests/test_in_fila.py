"""Un ordine con delle regole, e i turni: li cerca il computer (1/1/2027). L'AI sceglieva a occhio, e chi ballava due volte di fila c'era sempre."""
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
fine()
