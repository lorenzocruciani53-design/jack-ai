"""Al posto della lettera fermata un attimo prima arriva un testo che non dice niente: non nasce un Word con dentro parentesi e virgolette, si riprende quella di prima (app/lettera_di_prima.py, 26/12/2026).
E i documenti che l'AI ha gia' letto da sola non le si rimettono davanti (app/aperti_dall_app.py). Carte finte, nomi inventati, niente AI e niente rete.

    python tests/test_lettera_di_prima.py
"""
import casa_finta as C  # noqa: I001 - per prima: vuota le chiavi

import re

import docx

import carte_finte as CF
from app import aperti_dall_app as A, lettera_di_prima as L

ver = C.ver
ROTTE = "[{\"titolo\", \"\"}, {\"titolo\", \"\"}, {\"titolo\", \"\"}, {\"titolo\", \"\"}, {\"titolo\", \"\"}, {\"titolo\", \"\"}]"   # quello che ha mandato l'AI vera
VOCE = "{} – corso {} – scadenza {}".format
GIUSTE = [VOCE(*CF.SETTE[i]) for i in (0, 1, 2)]
QUATTRO = [*GIUSTE, VOCE(*CF.SETTE[3])]

# ---- non dice niente
for nome, a, si in (
        ("parentesi e virgolette", {"formato": "word", "titolo": "Lettera", "sezioni": ROTTE}, True), ("titoli vuoti", {"formato": "word", "titolo": "Lettera", "sezioni": [{"titolo": "", "testo": ""}, {"titolo": "", "testo": " "}]}, True),
        ("niente", {"formato": "pdf", "titolo": "Lettera"}, True), ("solo i nomi dei campi", {"formato": "testo", "titolo": "x", "sezioni": [{"titolo": "Titolo", "testo": "testo"}]}, True),
        ("due parole", {"formato": "word", "titolo": "x", "sezioni": [{"titolo": "", "testo": "Cordiali saluti"}]}, False), ("una lettera", CF.lettera_acero(*GIUSTE), False),
        ("una ricetta corta", {"formato": "pdf", "titolo": "Carbonara", "sezioni": [{"titolo": "", "testo": "Uova e guanciale."}]}, False), ("una parola", {"formato": "testo", "titolo": "x", "sezioni": [{"titolo": "", "testo": "Chiuso"}]}, False),
        ("un numero", {"formato": "testo", "titolo": "x", "testo": "42"}, False),
        ("tre parole", {"formato": "word", "titolo": "x", "sezioni": [{"titolo": "", "testo": "Pane, latte, uova"}]}, False), ("un totale", {"formato": "word", "titolo": "x", "sezioni": [{"titolo": "", "testo": "Totale: 132,75"}]}, False),
        ("una tabella", {"formato": "word", "titolo": "x", "tabella": [["Voce", "Euro"], ["Vernice", 12], ["Pennelli", 7]]}, False), ("il testo tutto in una riga", {"formato": "word", "titolo": "x", "sezioni": "Gentile signora, le scrivo per il corso."}, False),
        ("un foglio Excel: non e' cosa sua", {"formato": "excel", "titolo": "x", "sezioni": ROTTE}, False), ("niente formato", {"titolo": "x", "sezioni": ROTTE}, False), ("non e' un dizionario", "x", False)):
    ver(L.vuoto(a) is si, f"vuoto {si}: {nome}")
# Un cartello, un biglietto, un segnaposto: due parole, quelle che ha chiesto lui. Non e' un documento vuoto, e si crea alla prima (27/12/2026)
for nome, testo, formato in (("torno subito", "TORNO SUBITO", "pdf"), ("gli auguri", "Buon Natale!", "word"), ("il segnaposto", "Zia Pina", "pdf"), ("il bagno", "WC →", "pdf"), ("il numero del tavolo", "N. 7", "word"), ("aperto", "Aperto", "testo")):
    a = {"formato": formato, "titolo": "Cartello", "sezioni": [{"titolo": "", "testo": testo}]}
    ver(not L.vuoto(a) and L.al_posto({}, a) == (a, "", ""), f"un cartello di due parole passa com'e': {nome}", L.al_posto({}, a))
for nome, testo in (("puntini", "…"), ("trattini", "- - -"), ("un punto di domanda", "?"), ("virgolette", "\"\"")):
    ver(L.vuoto({"formato": "pdf", "titolo": "Cartello", "sezioni": [{"titolo": "", "testo": testo}]}), f"vuoto True: {nome}")

# ---- al posto suo
s, lettera = {}, CF.lettera_acero(*QUATTRO)
ver(L.al_posto(s, {"formato": "word", "titolo": "Lettera", "sezioni": ROTTE})[2].startswith("NON CREATO") and "sezioni" in L.al_posto(s, {"formato": "word", "titolo": "Lettera", "sezioni": ROTTE})[2], "vuota, e prima niente: non si crea, e si dice come si fa")
ver(L.al_posto(s, lettera) == (lettera, "", ""), "una lettera vera passa com'e'")
ver(L.al_posto({}, {"formato": "pdf", "titolo": "Vuoto"}) == ({"formato": "pdf", "titolo": "Vuoto"}, "", ""), "non ha mandato niente: lo dice chi crea il file, con le sue parole")
L.tieni(s, lettera)
a, nota, no = L.al_posto(s, {"formato": "word", "titolo": "Lettera", "sezioni": ROTTE, "cartella": "Documenti/Attestati"})
ver(a["sezioni"] == lettera["sezioni"] and a["titolo"] == lettera["titolo"] and a["cartella"] == "Documenti/Attestati" and "ripreso" in nota and not no, "vuota, e quella di prima era stata fermata: si riprende quella", (a, nota, no))
ver(a["sezioni"] is not lettera["sezioni"] and "lettera_fermata" not in s, "una copia, e una volta sola")
L.tieni(s, {"formato": "word", "titolo": "Lettera", "sezioni": ROTTE})
ver("lettera_fermata" not in s, "una vuota non si tiene")
# La lettera tenuta da parte serve per la volta dopo. Rifatta bene, restava li': e tornava al posto di un cartello chiesto dopo, arrivato vuoto (27/12/2026)
s, giusta, foglio = {}, CF.lettera_acero(*GIUSTE), {"formato": "excel", "titolo": "Scadenze", "fogli": [{"nome": "Scadenze", "righe": [["Persona", "Corso"], ["Denis Galli", "lavori in quota"]]}]}
L.tieni(s, lettera)
ver(L.al_posto(s, foglio) == (foglio, "", "") and s.get("lettera_fermata") == lettera, "in mezzo passa un foglio Excel: la lettera fermata resta da parte", s)
ver(L.al_posto(s, giusta) == (giusta, "", "") and "lettera_fermata" not in s, "la lettera rifatta bene passa com'e', e quella fermata non si tiene piu'", s)
a, nota, no = L.al_posto(s, {"formato": "pdf", "titolo": "Torno subito", "sezioni": ROTTE})
ver(no.startswith("NON CREATO") and not nota and a["titolo"] == "Torno subito" and a["sezioni"] == ROTTE, "poi al posto del cartello arrivano le parentesi: non si crea, e la lettera di prima non torna", (a, nota, no))
s = {}
L.tieni(s, lettera)
L.al_posto(s, {"formato": "pdf", "titolo": "Torno subito", "sezioni": [{"titolo": "", "testo": "TORNO SUBITO"}]})
ver(s.get("lettera_fermata") == lettera, "un cartello creato in mezzo non butta la lettera tenuta da parte: torna quando arrivano le parentesi al suo posto")
L.tieni(s, lettera)
L.tieni(s, giusta)
a, nota, no = L.al_posto(s, {"formato": "word", "titolo": "Lettera", "sezioni": ROTTE})
ver(a["sezioni"] == giusta["sezioni"] and "ripreso" in nota and not no, "fermata due volte: da parte c'e' l'ultima, e se poi arriva vuota si riprende quella", (a, nota, no))

# ---- tutta la richiesta, con l'AI di copione: quattro corsi invece di tre, poi le parentesi


def metti(carte, cartella):
    C.pulita()
    (C.DOC / cartella).mkdir(parents=True, exist_ok=True)
    for n, t in carte.items():
        (C.DOC / cartella / re.sub(r"\.\w+$", ".txt", n)).write_text(t, encoding="utf-8")
    return [("pc_file_leggi", {"azione": "leggi", "cartella": f"Documenti/{cartella}", "file": ", ".join(re.sub(r"\.\w+$", ".txt", n) for n in carte)})]


word = lambda: {p.name: [x.text for x in docx.Document(p).paragraphs if x.text.strip()] for p in C.DOC.rglob("*.docx")}  # noqa: E731
SOLO_LETTERA = CF.ATTESTATI_CHIESTO.replace("Dentro Attestati fammi una cartella per ogni persona, con nome e cognome, e spostaci dentro i suoi. Poi, sempre dentro Attestati, fammi un foglio Excel con la persona, il corso e la scadenza, in ordine dalla scadenza più vecchia alla più lontana, e una lettera", "Scrivimi una lettera")
assert SOLO_LETTERA != CF.ATTESTATI_CHIESTO
r, volte = C.jack(SOLO_LETTERA, metti(CF.ATTESTATI, "Attestati"), [("crea_file", CF.lettera_acero(*QUATTRO))], [("crea_file", {"formato": "word", "titolo": "Lettera richiesta rifacimento corsi", "sezioni": ROTTE})], "Ecco la lettera per il centro.")
nate = word()
tutto = "\n".join(x for v in nate.values() for x in v)
ver(len(nate) == 1, "nella cartella c'e' una lettera sola", nate)
ver(all(re.sub(r"^.*– scadenza ", "", g) in tutto for g in GIUSTE) and "14/06/2027" not in tutto and "titolo" not in tutto and "Nadia Ferri" in tutto, "con i tre corsi giusti, la firma, e senza parentesi", tutto)
ver(any("ripreso" in str(m.get("content")) for m in volte[-1]), "e l'AI lo sa", str(volte[-1][-3:])[:700])
r, volte = C.jack(SOLO_LETTERA, metti(CF.ATTESTATI, "Attestati"), [("crea_file", {"formato": "word", "titolo": "Lettera richiesta rifacimento corsi", "sezioni": ROTTE})], [("crea_file", CF.lettera_acero(*GIUSTE))], "Ecco la lettera per il centro.")
ver(any("NON CREATO: il documento e' vuoto" in str(m.get("content")) for m in volte[2]) and len(word()) == 1 and "14/06/2027" not in str(word()), "vuota per prima: non nasce niente, poi quella giusta", (word(), str(volte[2][-2:])[:500]))
# Un cartello con due parole nasce alla prima. E dopo una lettera fermata e rifatta bene, le parentesi al posto del cartello non fanno tornare la lettera (27/12/2026)
CARTELLO = {"formato": "pdf", "titolo": "Torno subito", "sezioni": [{"titolo": "", "testo": "TORNO SUBITO"}]}
dette = lambda: [str(m.get("content")) for v in volte for m in v if m["role"] == "tool"]  # noqa: E731
pdf = lambda: sorted(p.name for p in C.DOC.rglob("*.pdf"))  # noqa: E731
C.pulita()
r, volte = C.jack("Fammi un cartello in PDF da stampare con scritto Torno subito, e salvalo nei Documenti.", [("crea_file", CARTELLO)], "Ecco il cartello.")
ver(r["reply"].count("📎") == 1 and pdf() == ["Torno subito.pdf"] and not any("NON CREATO" in x for x in dette()), "un cartello con scritto «Torno subito»: nasce alla prima", (pdf(), r["reply"], dette()[-1:]))
r, volte = C.jack(SOLO_LETTERA + " Poi fammi anche un cartello in PDF da stampare con scritto Torno subito.", metti(CF.ATTESTATI, "Attestati"), [("crea_file", CF.lettera_acero(*QUATTRO))], [("crea_file", CF.lettera_acero(*GIUSTE))],
                  [("crea_file", {"formato": "pdf", "titolo": "Torno subito", "sezioni": ROTTE})], [("crea_file", CARTELLO)], "Ecco la lettera e il cartello.")
ver(any("NON CREATO: il documento e' vuoto" in x for x in dette()) and not any("ripreso" in x for x in dette()), "lettera fermata e rifatta, poi le parentesi al posto del cartello: non nasce niente, e la lettera di prima non torna", [x[:160] for x in dette()[-3:]])
tutto = "\n".join(x for v in word().values() for x in v)
ver(len(word()) == 1 and pdf() == ["Torno subito.pdf"] and r["reply"].count("📎") == 2 and "14/06/2027" not in tutto and all(re.sub(r"^.*– scadenza ", "", g) in tutto for g in GIUSTE),
    "alla fine una lettera, coi tre corsi giusti, e il cartello", (list(word()), pdf(), r["reply"]))

# ---- i documenti che ha gia' letto lei non le si rimettono davanti
D = lambda n: {"nome": n, "dove": f"Documenti/Attestati/{n}", "dati": "eA=="}  # noqa: E731
CREA, TESTI = "Dividi la cartella per persona e poi fammi un foglio Excel con le scadenze.", {"a.pdf": "Corso: antincendio", "b.pdf": "Corso: primo soccorso"}
ver(len(A.da_mostrare({}, CREA, [D("a.pdf"), D("b.pdf")], TESTI)) == 2, "mai letti: si mostrano")
ver(A.da_mostrare({"documenti_letti": {"Documenti/Attestati/a.pdf": "x", "Documenti/Attestati/b.pdf": "y"}}, CREA, [D("a.pdf"), D("b.pdf")], TESTI) == [], "letti tutti da lei: niente")
ver(len(A.da_mostrare({"documenti_letti": {"Documenti/Attestati/a.pdf": "x"}}, CREA, [D("a.pdf"), D("b.pdf")], TESTI)) == 2, "letto uno su due: si mostrano")
C.fine()
