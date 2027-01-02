"""«Mi prepari anche la fila B?» (2/1/2027): le stesse domande e le stesse risposte in un altro ordine, sul documento vero, e le soluzioni calcolate. La domanda legata resta sotto alla sua, «tutte le altre» in fondo."""
import asyncio
import io
import re
import time

import docx

from casa_finta import DOC, DOMANDE, R, RISPOSTA, fine, jack, pulita, stato, ver
from app import fila_b as F

D = [("Quanto misura il lato di un quadrato di perimetro 20?", ["4", "5", "10", "80"], 1), ("Quale figura ha tre lati?", ["Il quadrato", "Il cerchio", "Il triangolo", "Il rombo"], 2),
     ("E la figura della domanda qui sopra, quanti angoli ha?", ["Tre", "Due", "Quattro", "Nessuno"], 0), ("Quali di questi sono poligoni?", ["Il triangolo", "Il quadrato", "Il rombo", "Tutte le altre"], 3),
     ("Quanto fa 7 per 8?", ["54", "56", "63", "48"], 1), ("Che cos'è il raggio?", ["Metà del diametro", "Il doppio del diametro", "Un lato", "Un angolo"], 0),
     ("Guarda la domanda 5: se raddoppi un fattore, il prodotto come diventa?", ["Uguale", "Triplo", "Doppio", "La metà"], 2)]
CHIESTO = ("Giovedì ho la verifica di geometria, un Word nei Documenti. Nei banchi copiano: mi prepari anche la fila B, in un altro Word? Le stesse domande ma in un altro ordine, e mescola anche le risposte, però «tutte le altre» lasciala per ultima. "
           "La fila A non toccarla. E scrivimi qui le soluzioni della fila B: quelle della A sono in soluzioni fila A.")


def verifica(p, domande=D, in_mezzo=None, lettera="{})"):
    d = docx.Document()
    d.add_heading("Verifica di geometria", 1)
    d.add_paragraph("Classe 2C      Nome ____________")
    for i, (t, rr, _g) in enumerate(domande, 1):
        if in_mezzo and i == in_mezzo[0]:
            d.add_paragraph(in_mezzo[1])
        d.add_paragraph().add_run(f"{i}. {t}").bold = True
        for x, r in zip("ABCD", rr):
            q = d.add_paragraph(lettera.format(x) + " ")
            q.add_run(r).italic = True
        d.add_paragraph("")
    d.sections[0].header.paragraphs[0].text = "Scuola Rodari - Fila A"
    d.sections[0].footer.paragraphs[0].text = "Buon lavoro!"
    d.save(p)
    return p.read_bytes()


def righe(dati):
    return [q.text for q in docx.Document(io.BytesIO(dati)).paragraphs]


def soluzioni(domande=D):
    return "soluzioni della fila A\n\n" + "".join(f"{i} - {'ABCD'[g]}\n" for i, (_t, _r, g) in enumerate(domande, 1)) + "\nSette giuste: 10.\n"


def controlla(dati, domande=D, come="", lettera="{})"):
    """Le domande del documento, lette senza il programma: ogni domanda ha le sue risposte, una volta sola. Torna {numero: (quale domanda, la lettera giusta)}."""
    rr, fuori = [r for r in righe(dati) if r.strip()], {}
    for k, r in enumerate(rr):
        if m := re.match(r"(\d+)\. (.+)", r):
            quale = next(i for i, d in enumerate(domande) if re.sub(r"\d", "", d[0]) == re.sub(r"\d", "", m[2]))
            sue = [rr[k + 1 + j] for j in range(4)]
            ver(all(s.startswith(lettera.format("ABCD"[j]) + " ") for j, s in enumerate(sue)), f"{come}: lettere in fila alla {m[1]}", sue)
            nude = [s[len(lettera.format("A")) + 1:] for s in sue]
            ver(sorted(nude) == sorted(domande[quale][1]), f"{come}: la {m[1]} ha le sue risposte", nude)
            if "Tutte le altre" in nude:
                ver(nude[-1] == "Tutte le altre", f"{come}: «tutte le altre» in fondo", nude)
            fuori[int(m[1])] = quale, "ABCD"[nude.index(domande[quale][1][domande[quale][2]])]
    ver(sorted(v[0] for v in fuori.values()) == list(range(len(domande))) and list(fuori) == list(range(1, len(domande) + 1)), f"{come}: ci sono tutte, numerate in fila", fuori)
    return fuori


# ---- che cosa chiede
for t, file in ((CHIESTO, ["B"]), ("Della verifica di storia fammi la fila B e la fila C con le stesse domande mescolate", ["B", "C"]), ("dal test fammi le file A, B e C, cambiando l'ordine delle domande", ["B", "C"]),
                ("Mescola le domande del compito e fammi una seconda versione", ["B"]), ("Make version B of the exam, shuffle the questions", ["B"])):
    ver((F.chiesta(t) or {}).get("file") == file, f"la vuole: {t[:50]}", F.chiesta(t))
for t in ("Nella verifica fila B cambia la domanda 3", "Mi fai la fila B della verifica con domande diverse ma simili?", "Mescola la playlist e mettimi la fila B", "Correggi i compiti della fila B", "Stampa la verifica",
          "Fammi la fila B della verifica, stesse domande ma cambia i numeri dei problemi"):
    ver(F.chiesta(t) is None, f"non è questo: {t[:50]}", F.chiesta(t))
ver(F.chiesta("fila B della verifica: domande in altro ordine, ma non mescolare le risposte")["risposte"] is False, "le risposte ferme, se lo dice")

# ---- il documento
pulita()
DOC.mkdir(parents=True, exist_ok=True)
dati = verifica(DOC / "verifica geometria.docx")
x, blocchi, parti = F._letta(dati, "v.docx")
tutte = [q for p in parti for q in p]
giuste = F.soluzioni([soluzioni()], tutte)
ver(giuste == {i: d[2] for i, d in enumerate(D)}, "le soluzioni della fila A si leggono", giuste)
fermi = 0
for seme in range(40):
    p = F.piano(parti, {"domande": True, "risposte": True}, seme, giuste)
    nuovo = F.fatta(dati, "v.docx", "B", p)
    ver(nuovo, f"seme {seme}: esce")
    viste = controlla(nuovo, come=f"seme {seme}")
    ver({n: v[1] for n, v in viste.items()} == F._le_sue(p, tutte, giuste), f"seme {seme}: soluzioni giuste", (viste, F._le_sue(p, tutte, giuste)))
    dove = {v[0]: n for n, v in viste.items()}
    ver(dove[2] == dove[1] + 1, f"seme {seme}: la domanda legata sta sotto alla sua", dove)
    ver(f"Guarda la domanda {dove[4]}:" in "\n".join(righe(nuovo)), f"seme {seme}: «guarda la domanda 5» ha il numero nuovo", righe(nuovo))
    fermi += sum(n == v[0] + 1 for n, v in viste.items())
ver(fermi <= 20, "quasi nessuna domanda resta al suo posto", fermi)
d = docx.Document(io.BytesIO(nuovo))
ver(d.sections[0].header.paragraphs[0].text == "Scuola Rodari - Fila B" and d.sections[0].footer.paragraphs[0].text == "Buon lavoro!", "l'intestazione dice Fila B")
ver(all(r.bold for q in d.paragraphs if re.match(r"\d+\. ", q.text) for r in q.runs) and sum(any(r.italic for r in q.runs) for q in d.paragraphs) == 28, "grassetti e corsivi com'erano")
ver(righe(nuovo)[:2] == righe(dati)[:2] and len(righe(nuovo)) == len(righe(dati)), "il resto non cambia", righe(nuovo)[:3])

# ---- le parti restano parti; quello che non si capisce non si tocca
pulita()
DOC.mkdir(parents=True, exist_ok=True)
con_parti = verifica(DOC / "p.docx", in_mezzo=(4, "Seconda parte: i calcoli"))
x, _b, parti = F._letta(con_parti, "p.docx")
ver([len(p) for p in parti] == [3, 4], "due parti", [len(p) for p in parti])
ver(all(f.index(4) < f.index(6) for s in range(60) for f in [F.piano(parti, {"domande": True, "risposte": True}, s, {})["fila"]]), "«Guarda la domanda 5» viene sempre dopo di lei")
p = F.piano(parti, {"domande": True, "risposte": True}, 3, {})
nuovo = F.fatta(con_parti, "p.docx", "B", p)
rr = [r for r in righe(nuovo) if r.strip()]
taglio = rr.index("Seconda parte: i calcoli")
ver({q for q in range(3)} == {next(i for i, z in enumerate(D) if z[0][:20] in r) for r in rr[:taglio] if re.match(r"\d+\. ", r)}, "le prime tre restano nella prima parte", rr[:taglio])
for testi in (["1. Uno", "2. Due", "3. Tre"], ["1. Uno", "A) a", "C) c", "2. Due", "A) a", "B) b", "3. Tre", "A) a", "B) b"], ["ciao"] * 5, []):
    ver(F._scheletro(testi) is None, f"non è una verifica a crocette: {testi[:4]}")
ver(F.soluzioni(["1 - B, 2 - C"], tutte) == {}, "soluzioni a metà: non si usano")
for rr, atteso in ((["Vero", "Falso"], [0, 1]), (["Il sale", "Il pane", "Sia A che B"], [0, 1, 2]), (["Uno", "Tutte le altre", "Due"], [0, 1, 2])):
    ver(F._mescolate([(i, "ABC"[i], t) for i, t in enumerate(rr)], __import__("random").Random(1), 0, []) == atteso, f"non si mescolano: {rr}")
for lettera in ("{}.", "({})", "☐ {})"):
    dd = verifica(DOC / "l.docx", lettera=lettera)
    if letta := F._letta(dd, "l.docx"):
        controlla(F.fatta(dd, "l.docx", "B", F.piano(letta[2], {"domande": True, "risposte": True}, 1, {})), come=lettera, lettera=lettera)
    else:
        ver(False, f"non legge le risposte scritte {lettera}")

# ---- una richiesta intera, con tre AI diverse
LEGGE = [("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/verifica geometria.docx"]}), ("pc_file_leggi", {"azione": "leggi", "file": ["Documenti/soluzioni fila A.txt"]})]


def prepara():
    pulita()
    DOC.mkdir(parents=True, exist_ok=True)
    (DOC / "soluzioni fila A.txt").write_text(soluzioni(), encoding="utf-8")
    return verifica(DOC / "verifica geometria.docx")


for come, mosse in (("con la chiamata corta", [("pc_file_cambia", {"azione": "scrivi", "file": ["Documenti/verifica geometria fila B.docx"], "testo": "PRONTO"})]),
                    ("riscritta a mano", [("pc_file_cambia", {"azione": "scrivi", "file": "Documenti/verifica geometria fila B.docx", "testo": "Verifica\n\n1. Quale figura ha tre lati?\nA) Il rombo\nB) Il cerchio"})]),
                    ("senza farla", [])):
    prima = prepara()
    r, volte = jack(CHIESTO, [*LEGGE, *mosse], "Fatto: la fila B è pronta. Soluzioni: 1 - A, 2 - A, 3 - A, 4 - A, 5 - A, 6 - A, 7 - A")
    b = DOC / "verifica geometria fila B.docx"
    ver(b.exists() and (DOC / "verifica geometria.docx").read_bytes() == prima, f"{come}: la fila B c'è, la A è com'era", [q.name for q in DOC.iterdir()])
    if b.exists():
        viste = controlla(b.read_bytes(), come=come)
        giusta = ", ".join(f"{n} - {v[1]}" for n, v in viste.items())
        ver(giusta in str(volte), f"{come}: l'AI riceve le soluzioni giuste", (giusta, str(volte)[-900:]))
        ver("non sono quelle giuste" in str(volte), f"{come}: le soluzioni sbagliate si rimandano indietro", str(volte)[-600:])
# quelle giuste non si toccano
st = {"fila_b": [{"fatto": "x", "sue": {1: "B", 2: "C"}, "chieste": True, "lettera": "B"}]}
for buona in ("Soluzioni fila B:\n1 - B\n2 - C", "**Fila B**: 1) B, 2) C", "| 1 | B |\n| 2 | C |", "Fila A: 1 - A, 2 - D. Fila B: 1 - B, 2 - C", "1. **B**\n2. **C**", "1 → B (Il cuore)\n2 → C (Il femore)"):
    ver(F.manca(st, buona) == "", f"va bene: {buona[:30]!r}", F.manca({"fila_b": [dict(st["fila_b"][0])]}, buona))
ver(F.manca(st, "1 - B, 2 - D"), "una sbagliata si dice")
ver(F.manca(st, "1 - B, 2 - D") == "", "una volta sola")
# testi enormi
t0 = time.thread_time()
for z in ("fila b " * 20000, "verifica stesse domande fila " * 5000, "1 - A " * 50000, "domanda " * 50000, "1. " * 50000, "fila a," * 20000, "(" * 100000, "A) " * 50000):
    F.chiesta(z), F.soluzioni([z], tutte), F._scheletro(z[:200000].split(" ")[:3000]), F._DI_SOPRA.search(z[:3000]), F._PARLA_DI_LETTERE.search(z[:3000]), F.manca({"fila_b": [dict(st["fila_b"][0], ricordate=False)]}, z[:60000])
ver(time.thread_time() - t0 < 4, "i testi enormi non la fermano", time.thread_time() - t0)
# ---- dette in un altro modo (2/1/2027)
for q_, si_ in (('mescola le domande e le risposte della verifica, così non copiano', 1), ("cambia l'ordine delle domande della verifica per i banchi dispari", 1), ('fammi la fila B della verifica', 0), ('fammi dieci domande nuove per la verifica', 0), ('mescola le carte', 0), ('correggi la verifica', 0)):
    ver(bool(F.chiesta(q_)) is bool(si_), f"{'parte' if si_ else 'non e per lui'}: {q_}")
fine()
