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

# ---- i documenti che ha gia' letto lei non le si rimettono davanti
D = lambda n: {"nome": n, "dove": f"Documenti/Attestati/{n}", "dati": "eA=="}  # noqa: E731
CREA, TESTI = "Dividi la cartella per persona e poi fammi un foglio Excel con le scadenze.", {"a.pdf": "Corso: antincendio", "b.pdf": "Corso: primo soccorso"}
ver(len(A.da_mostrare({}, CREA, [D("a.pdf"), D("b.pdf")], TESTI)) == 2, "mai letti: si mostrano")
ver(A.da_mostrare({"documenti_letti": {"Documenti/Attestati/a.pdf": "x", "Documenti/Attestati/b.pdf": "y"}}, CREA, [D("a.pdf"), D("b.pdf")], TESTI) == [], "letti tutti da lei: niente")
ver(len(A.da_mostrare({"documenti_letti": {"Documenti/Attestati/a.pdf": "x"}}, CREA, [D("a.pdf"), D("b.pdf")], TESTI)) == 2, "letto uno su due: si mostrano")
C.fine()
