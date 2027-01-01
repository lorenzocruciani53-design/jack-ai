"""I fogli dello scanner da unire in un PDF solo (app/pagine_in_ordine.py, 1/1/2027): in ordine col numero stampato, senza doppi ne' bianchi, e la pagina che manca si dice. Carte e nomi inventati."""
import asyncio
import base64
import io
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from casa_finta import DOC, SC, esiti, fine, jack, pulita, ver  # noqa: E402

from pypdf import PdfReader, PdfWriter  # noqa: E402
from pypdf.generic import ArrayObject, DecodedStreamObject, DictionaryObject, NameObject  # noqa: E402

from app import pagine_in_ordine as P  # noqa: E402

CARTELLA = DOC / "Scanner"


def pdf(nome, *pagine, dove=None):
    """Un PDF con dentro parole vere, una lista di righe per pagina. Senza righe: un foglio bianco."""
    w = PdfWriter()
    for righe in pagine:
        g = w.add_blank_page(595, 842)
        if righe:
            s = DecodedStreamObject()
            s.set_data(b"BT /F1 11 Tf 60 780 Td 16 TL " + b" ".join(b"(" + r.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)").encode("latin-1") + b") Tj T*" for r in righe) + b" ET")
            g[NameObject("/Contents")] = w._add_object(s)
            g[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): DictionaryObject({
                NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"), NameObject("/BaseFont"): NameObject("/Helvetica"), NameObject("/Encoding"): NameObject("/WinAnsiEncoding")})})})
    (dove or CARTELLA).mkdir(parents=True, exist_ok=True)
    w.write((dove or CARTELLA) / nome)


def venute(nome):
    """Il numero scritto in fondo a ogni pagina del PDF uscito: 0 = niente scritto, l'ultima riga se non c'e' un numero."""
    p = next((x for d in (DOC, SC, CARTELLA) for x in [d / nome] if x.is_file()), None)
    if not p:
        return None
    fuori = []
    for g in PdfReader(p).pages:
        t = (g.extract_text() or "").strip()
        n = P.numero(t)
        fuori.append(n[0] if n else t.splitlines()[-1] if t else 0)
    return fuori


POLIZZA = ["Assicurazione della barca Nerina", "Che cosa copre la polizza", "Quando non si paga", "Come si denuncia un danno", "Le scadenze e il rinnovo", "Firme"]
def foglio(n, di=6, carta=POLIZZA, piede="Pagina {} di {}"):
    return [carta[n - 1], f"Articolo {n * 3}. Quello che c'e' scritto nell'articolo {n * 3} vale per tutti.", piede.format(n, di)]


def pila(*che, di=6, piede="Pagina {} di {}", cartella=None):
    """foto_01.pdf, foto_02.pdf… con dentro le pagine dette: un numero, None (bianco) o le righe."""
    pulita()
    for i, c in enumerate(che, 1):
        pdf(f"foglio_{i:02}.pdf", None if c is None else c if isinstance(c, list) else foglio(c, di, piede=piede), dove=cartella)


TUTTI = lambda n: [f"foglio_{i:02}.pdf" for i in range(1, n + 1)]  # noqa: E731
UNISCI = lambda file, **a: [("pc_file_cambia", {"azione": "unisci", "file": file, "cartella": "Documenti/Scanner", "in": "Documenti", "nomi": ["polizza barca.pdf"], **a})]  # noqa: E731
CHIEDE = "Ho passato allo scanner la polizza della barca, un foglio per volta, sta nei Documenti in Scanner. Mi fai un PDF solo in ordine? Controlla che non manchi niente."


def detto(volte):
    """Quello che gli strumenti e i controlli hanno detto all'AI."""
    visti = {}
    for v in volte:
        for m in v:
            if m["role"] in ("tool", "user"):
                visti[str(m["content"])] = 1
    return "\n".join(visti)


# 1. il caso vero: scambiati, doppi, un bianco, una che manca
pila(1, 3, 2, 4, 4, None, 6)
r, volte = jack(CHIEDE, UNISCI(TUTTI(7)), "Fatto: ho unito i fogli in Documenti/polizza barca.pdf, ci sono tutte e 7 le pagine.", "Ho unito i fogli, ma manca la pagina 5: scannerizzala prima di usarla.")
ver(venute("polizza barca.pdf") == [1, 2, 3, 4, 6], "in ordine, senza il doppio e senza il bianco", venute("polizza barca.pdf"))
t = detto(volte)
ver("MANCA la pagina 5 di 6" in t and "«foglio_05.pdf» l'ho lasciato fuori" in t and "«foglio_06.pdf» l'ho lasciato fuori: e' un foglio bianco" in t, "e all'AI si dice che cosa e' rimasto fuori e che cosa manca", t[-2500:])
ver("manca la pagina 5" in r["reply"] and "tutte e 7" not in r["reply"], "la pagina che manca arriva all'utente", r["reply"])
ver(len(list(CARTELLA.glob("foglio_*.pdf"))) == 7, "gli originali restano tutti")
pila(1, 3, 2, 4, 4, None, 6)
r, volte = jack(CHIEDE, UNISCI(TUTTI(7)), "Fatto: ho unito i fogli, ci sono tutte le pagine.\n\n```scelta\nAdesso?\n- Lo apro\n- Va bene così\n```")
ver("Attenzione: tra quei fogli manca la pagina 5 su 6." in r["reply"] and r["reply"].rstrip().endswith("```"), "se insiste lo scrive l'app, prima dei pulsanti", r["reply"])
# col gruppo e con la cartella intera
for come in ({"file": ["*.pdf"]}, {"file": []}):
    pila(2, 1, 3, 4, 5, 6)
    r, volte = jack(CHIEDE, UNISCI(**come), "Fatto: i sei fogli sono in un PDF solo, in ordine.")
    ver(venute("polizza barca.pdf") == [1, 2, 3, 4, 5, 6], f"lo stesso con «file»: {come['file']}", (venute("polizza barca.pdf"), detto(volte)[-700:]))

# 2. quello che va gia' bene resta com'e'
pila(1, 2, 3, 4, 5, 6)
r, volte = jack(CHIEDE, UNISCI(TUTTI(6)), "Fatto: i sei fogli sono in un PDF solo, in ordine.")
t = detto(volte)
ver(venute("polizza barca.pdf") == [1, 2, 3, 4, 5, 6] and "sono in ordine, e ci sono tutti" in t and "NON FATTO: ho letto" not in t and r["reply"].strip() == "Fatto: i sei fogli sono in un PDF solo, in ordine.", "gia' in ordine: niente cambia", (t[-900:], r["reply"]))
pulita()
for m, e in (("ottobre", 41), ("novembre", 52), ("dicembre", 63)):
    pdf(f"luce {m}.pdf", ["Energia Verdolini", f"Bolletta di {m}", f"Totale {e},20 euro", "Pagina 1 di 1"])
r, volte = jack("Unisci le tre bollette della luce che sono in Documenti/Scanner in un PDF solo, in ordine di mese. Ci sono tutte?", UNISCI(["luce ottobre.pdf", "luce novembre.pdf", "luce dicembre.pdf"], nomi=["luce.pdf"]), "Fatto: le tre bollette sono in luce.pdf.")
ver([x.extract_text().split("Bolletta di ")[1].split()[0] for x in PdfReader(DOC / "luce.pdf").pages] == ["ottobre", "novembre", "dicembre"] and "Dall'app, che ha letto" not in detto(volte), "«Pagina 1 di 1» tre volte: sono tre carte, non un doppio", detto(volte)[-800:])

# 3. un foglio che non c'entra: decide l'AI, con davanti come comincia
RICEVUTA = ["Officina Marconi", "Cambio gomme, 180 euro", "Grazie e arrivederci"]
pila(2, 1, RICEVUTA, 3, di=3)
r, volte = jack(CHIEDE, UNISCI(TUTTI(4)), UNISCI(["Documenti/Scanner/foglio_02.pdf", "Documenti/Scanner/foglio_01.pdf", "Documenti/Scanner/foglio_04.pdf"]), "Fatto: tre pagine in ordine. Ho lasciato fuori la ricevuta dell'officina.")
t = detto(volte)
ver("NON FATTO: ho letto" in t and "Officina Marconi" in t and '"file": ["Documenti/Scanner/foglio_02.pdf", "Documenti/Scanner/foglio_01.pdf", "Documenti/Scanner/foglio_04.pdf"]' in t, "si ferma, fa vedere come comincia, e la chiamata senza e' pronta", t[:3000])
ver(venute("polizza barca.pdf") == [1, 2, 3], "e poi li unisce senza", venute("polizza barca.pdf"))
pila(2, 1, RICEVUTA, 3, di=3)
r, volte = jack(CHIEDE, UNISCI(TUTTI(4)), UNISCI(TUTTI(4)), "Fatto: ho unito i quattro fogli, compresa la ricevuta.")
ver(venute("polizza barca.pdf") == [1, 2, "Grazie e arrivederci", 3] and sum("NON FATTO: ho letto" in str(m["content"]) for m in volte[-1] if m.get("role") == "tool") == 1, "rimandata uguale passa: la ricevuta resta dove l'ha messa, le pagine vanno in ordine", venute("polizza barca.pdf"))
pila(3, 1, 2, di=3)
pdf("carta identita.pdf", ["Repubblica Italiana", "Oreste Marini, nato a Latina"])
r, volte = jack("Unisci la polizza (i fogli foglio in Documenti/Scanner) e la mia carta d'identità in un PDF solo", UNISCI([*TUTTI(3), "carta identita.pdf"]), "Fatto: polizza e carta d'identità sono insieme.")
ver(venute("polizza barca.pdf") == [1, 2, 3, "Oreste Marini, nato a Latina"] and "NON FATTO: ho letto" not in detto(volte), "il foglio che ha nominato l'utente non e' un estraneo", (venute("polizza barca.pdf"), detto(volte)[-900:]))

# 4. due contratti nella stessa cartella
GARAGE, NEGOZIO = ["Locazione del garage", "Canone del garage", "Firme per il garage"], ["Locazione del negozio", "Canone del negozio", "Firme per il negozio"]
def due(piede_a="Contratto garage - Pagina {} di {}", piede_b="Contratto negozio - Pagina {} di {}", testa=False):
    pulita()
    for i, (carta, n, piede) in enumerate(((GARAGE, 2, piede_a), (NEGOZIO, 1, piede_b), (GARAGE, 1, piede_a), (NEGOZIO, 3, piede_b), (GARAGE, 3, piede_a), (NEGOZIO, 2, piede_b)), 1):
        pdf(f"foglio_{i:02}.pdf", ([["Atto del garage"], ["Atto del negozio"]][carta is NEGOZIO] if testa else []) + foglio(n, 3, carta, piede))
due()
r, volte = jack("Fammi un PDF solo coi fogli dei contratti che ho in Documenti/Scanner, in ordine", UNISCI(TUTTI(6)), UNISCI(TUTTI(6)), "Fatto: prima il garage, poi il negozio.")
ver(detto(volte).count("Una carta di 3 pagine") == 2 and venute("polizza barca.pdf") == [1, 2, 3, 1, 2, 3], "due carte: si fa vedere, e poi una dopo l'altra, ognuna in ordine", (venute("polizza barca.pdf"), detto(volte)[:2500]))
due()
r, volte = jack("Fammi un PDF solo coi fogli del contratto del garage che ho in Documenti/Scanner, in ordine", UNISCI(TUTTI(6)), UNISCI(["foglio_03.pdf", "foglio_01.pdf", "foglio_05.pdf"]), "Fatto: le tre pagine del garage.")
ver([x.extract_text().split("\n")[0] for x in PdfReader(DOC / "polizza barca.pdf").pages] == GARAGE, "o solo quella che voleva", detto(volte)[:1500])
due("Pagina {} di {}", "Pagina {} di {}", testa=True)
r, volte = jack("Fammi un PDF solo coi fogli che ho in Documenti/Scanner, in ordine", UNISCI(TUTTI(6)), UNISCI(TUTTI(6)), "Fatto: prima il garage, poi il negozio.")
ver(venute("polizza barca.pdf") == [1, 2, 3, 1, 2, 3], "senza il nome accanto al numero le divide la prima riga", (venute("polizza barca.pdf"), detto(volte)[:1500]))
due("Pagina {} di {}", "Pagina {} di {}")
r, volte = jack("Fammi un PDF solo coi fogli che ho in Documenti/Scanner, in ordine", UNISCI(TUTTI(6)), UNISCI([f"foglio_{i:02}.pdf" for i in (3, 1, 5, 2, 6, 4)]), "Fatto: prima il garage, poi il negozio.")
t = detto(volte)
ver("hanno tutti e due il numero 1, ma non dicono la stessa cosa" in t and "l'ho lasciato fuori" not in t and venute("polizza barca.pdf") == [1, 2, 3, 1, 2, 3], "se non si capisce di che carta sono non si butta niente, e l'ordine lo decide l'AI", (venute("polizza barca.pdf"), t[:2500]))

# 5. l'ordine l'ha detto l'utente
pila(1, 2, 3, di=3)
for n, v in (("copertina", 3), ("indice", 1), ("note", 2)):
    (CARTELLA / f"foglio_{v:02}.pdf").rename(CARTELLA / f"{n}.pdf")
r, volte = jack("Unisci in un PDF copertina, indice e note, in quest'ordine, stanno in Documenti/Scanner", UNISCI(["copertina.pdf", "indice.pdf", "note.pdf"]), "Fatto: copertina, indice e note.")
ver(venute("polizza barca.pdf") == [3, 1, 2] and "NON FATTO: ho letto" not in detto(volte), "comanda lui", (venute("polizza barca.pdf"), detto(volte)[-700:]))
pila(1, 2, 3, 4, 5, 6)
r, volte = jack("Uniscimi solo le prime 3 pagine della polizza, in Documenti/Scanner", UNISCI(TUTTI(3)), "Fatto: le prime tre pagine.")
ver(venute("polizza barca.pdf") == [1, 2, 3] and "MANCA" not in detto(volte) and "Attenzione" not in r["reply"], "ne voleva solo tre: non ne manca nessuna", (detto(volte)[-700:], r["reply"]))

# 6. senza numeri stampati
pulita()
for i, x in enumerate(("Cara Ines, ti scrivo dal mare", "qui il tempo e' bello", "un abbraccio, Fulvio"), 1):
    pdf(f"foglio_{i:02}.pdf", [x])
r, volte = jack("Uniscimi in ordine i fogli di quella lettera scannerizzata, in Documenti/Scanner", UNISCI(TUTTI(3)), "Fatto: la lettera è in un PDF solo; i numeri di pagina non ci sono.")
t = detto(volte)
ver("il numero di pagina sopra non c'e'" in t and "Cara Ines" in t and [x.extract_text().strip()[:4] for x in PdfReader(DOC / "polizza barca.pdf").pages] == ["Cara", "qui ", "un a"], "senza numeri non cambia niente, e l'AI vede come cominciano", t[-900:])

# ---- pezzo per pezzo
for testo, atteso in (("Articolo 3\nPagina 2 di 7", (2, 7)), ("pag. 2/7\nArticolo", (2, 7)), ("a\nb\n- 2 -", (2, 0)), ("Page 3 of 9", (3, 9)), ("Seite 3 von 9", (3, 9)), ("S. 3 von 9", (3, 9)), ("Página 3 de 9", (3, 9)), ("Page 3 sur 9", (3, 9)),
                      ("vedi pagina 3", None), ("foglio 3 particella 12", None), ("Totale 12", None), ("pagina 9 di 3", None), ("", None), ("Il 12/2026", None)):
    n = P.numero(testo)
    ver((n and n[:2]) == atteso, f"«{testo[:30]!r}»: {atteso}", n)
fogli = lambda *t, foto=False: [P._foglio(f"f{i}.jpg", f"Documenti/f{i}.jpg", x, foto) for i, x in enumerate(t)]  # noqa: E731
c = P.capisci(fogli("Scontrino\n12", "Ricevuta\n4", "Biglietto\n31"))
ver(not c["carte"], "numeri buttati li' non sono pagine", c)
c = P.capisci(fogli("Gara\n3/12", "Gara\n5/12", "Cena\n9/12"))
ver(not c["carte"], "e nemmeno le date", c)
c = P.capisci(fogli("uno\n1", "tre\n3", "due\n2", "cinque\n5"))
ver(len(c["carte"]) == 1 and c["carte"][0]["mancano"] == [4], "«2» da solo in fondo, su tutti: sono pagine", c["carte"])
UNA = "Articolo 3. Il canone di 420 euro si paga entro il 5 del mese con bonifico.\nPagina 2 di 3"
c = P.capisci(fogli(UNA, UNA.replace("canone", "can0ne").replace("can0ne", "cannone"), "x\nPagina 1 di 3", foto=True))
ver(len(c["doppie"]) == 1, "lo stesso foglio fotografato due volte, con una lettera letta male", c["doppie"])
c = P.capisci(fogli(UNA, "Articolo 3. Le chiavi sono 420 e le tiene il custode, dal 5 in poi.\nPagina 2 di 3", "x\nPagina 1 di 3", foto=True))
ver(not c["doppie"] and c["litigano"], "le stesse cifre con altre parole sono un altro foglio")
c = P.capisci(fogli(UNA, UNA.replace("420", "450"), "x\nPagina 1 di 3", foto=True))
ver(not c["doppie"] and c["litigano"], "420 e 450 sono due versioni, non un doppio")
c = P.capisci([P._foglio("a.pdf", "a.pdf", "[Pagina 1]\nx\nPagina 3 di 5\n[Pagina 2]\ny\nPagina 4 di 5", False), *fogli("z\nPagina 1 di 5", "w\nPagina 2 di 5")])
ver([f["n"] for f in c["carte"][0]["fogli"]] == [1, 2, 3] and c["carte"][0]["mancano"] == [5], "un file con due pagine dentro vale per tutte e due", c["carte"])
def racconta(*letti, muto=""):
    s = {}
    f = [*letti, *([{**P._foglio(muto, muto, "", False), "muto": True}] if muto else [])]
    c = P.capisci(f)
    return P._racconta(s, c, f, P._nuova_fila(f, c, {})), s.get("pagine_mancano")
nota, mancano = racconta(*fogli("a\nPagina 1 di 4", "d\nPagina 4 di 4", "b\nPagina 2 di 4"), muto="scan.pdf")
ver("«scan.pdf» non ha parole che si leggono" in nota and "a meno che non sia «scan.pdf»" in nota and mancano == {"quali": [3], "di": 4}, "un foglio senza parole resta, e la pagina che non si trova si dice", (nota, mancano))
nota, mancano = racconta(*fogli("a\nPagina 1 di 3", "c\nPagina 3 di 3", "Articolo 2, le quote"))
ver("a meno che non sia «f2.jpg»" in nota and mancano is None, "uno scritto senza numero puo' essere quella che manca: lo decide l'AI", (nota, mancano))
S = {"convertite": True, "pagine_mancano": {"quali": [6], "di": 7}}
for risposta, va in (("Ho unito tutto, 7 pagine.", False), ("Attento: manca la pagina 6.", True), ("La sesta pagina non c'è.", True), ("Ho tolto la 5 doppia. Non manca niente, 6 pagine.", False), ("Page 6 is missing.", True), ("Es fehlt Seite 6.", True), ("La pagina 16 manca.", False)):
    ver((P.manca(dict(S), risposta) == "") is va, f"«{risposta}»: {'detto' if va else 'non detto'}")
ver(P.manca({**S, "convertite": False}, "x") == "" and P.manca({}, "x") == "" and P.dillo({}, None) is None, "se non ha unito niente non c'e' niente da dire")


async def mai(x):
    return {"ok": False, "errore": "il computer non risponde"}


async def strano(x):
    return {"ok": True, "documenti": [None, {"dati": 3}, "x"], "non_letti": [None, 4]}
for chi in (mai, strano):
    a = {"azione": "unisci", "file": ["a.pdf", "b.pdf", "c.pdf"]}
    fuori = asyncio.run(P.sistema({}, a, "unisci in ordine", chi, lambda d: None))
    ver(fuori[0] == a and not fuori[2], "se il computer non risponde, o risponde male, si unisce com'era", fuori)
for file in (None, "", [], ["a.pdf", "b.pdf"], ["a.docx", "b.pdf", "c.pdf"], [f"{i}.pdf" for i in range(50)], 7):
    ver(asyncio.run(P.sistema({}, {"azione": "unisci", "file": file}, "unisci in ordine", mai, lambda d: None))[2] == "", f"regge «file» = {str(file)[:30]}")

# 7. dove sbagliava lei (1/1/2027)
def chiama(chiesto, *che, foto=False, volte=1):
    """sistema() su questi fogli, gia' letti: (nome, testo), None al posto del testo = un foglio bianco. Ritorna (i nomi nell'ordine in cui partono, la nota, il rifiuto), dell'ultima delle volte."""
    f = [P._foglio(n, f"Documenti/Scanner/{n}", t or "", foto) for n, t in che]
    for x, (_n, t) in zip(f, che):
        x.update({"muto": True, "bianco": True} if t is None else {})

    async def letti(*_a):
        return f, True
    vero, P._letti, s = P._letti, letti, {}
    try:
        for _ in range(volte):
            a, nota, no = asyncio.run(P.sistema(s, {"azione": "unisci", "file": [x["dove"] for x in f], "in": "Documenti", "nomi": ["uno.pdf"]}, chiesto, None, None))
    finally:
        P._letti = vero
    return [x.split("/")[-1].rsplit(".", 1)[0] for x in a["file"]], nota, no


# A. letti da una foto: se cambia una parola non e' un doppione
MODULO = "Modulo di iscrizione al campo estivo. Il genitore autorizza il figlio Mario Sala a fare il bagno, paga la quota di 1,50 euro al giorno entro i primi giorni del mese con bonifico e accetta il contratto. ☒ si ☐ no\nPagina 1 di 2"
RETRO = "Firme\nPagina 2 di 2"
for di_prima, adesso in (("Mario", "Maria"), ("Sala", "Sola"), ("con bonifico", "senza bonifico"), ("autorizza", "non autorizza"), ("1,50", "150"), ("1,50", "1,60"), ("☒ si ☐ no", "☐ si ☒ no"), ("i primi giorni del mese", "i primi giorni dei mesi"), ("Il genitore", "La nonna")):
    c = P.capisci(fogli(MODULO, MODULO.replace(di_prima, adesso), RETRO, foto=True))
    ver(not c["doppie"] and len(c["litigano"]) == 1, f"«{di_prima}» e «{adesso}»: due fogli diversi, nessuno va via", c["doppie"])
for di_prima, adesso in (("contratto", "c0ntratto"), ("bonifico", "bonlfico"), ("giorno", "giomo"), ("del mese", "delmese"), ("accetta il", "accetta, il"), ("iscrizione", "ISCRIZIONE"), ("genitore", "genitorre".replace("rr", "r")), ("quota", "quotta".replace("tt", "t")), ("accetta", "acetta")):
    c = P.capisci(fogli(MODULO, MODULO.replace(di_prima, adesso), RETRO, foto=True))
    ver(len(c["doppie"]) == 1 and not c["litigano"], f"«{di_prima}» e «{adesso}»: lo stesso foglio, letto male", c["litigano"] and "litigano")
VERSIONI = [("a", MODULO), ("b", RETRO), ("a nuova", MODULO.replace("con bonifico", "senza bonifico"))]
fila, nota, no = chiama("uniscimi i fogli scannerizzati in un pdf solo", *VERSIONI, foto=True)
ver(no.startswith("NON FATTO") and "con bonifico" in no and "senza bonifico" in no and "rifai questa stessa chiamata" in no, "due versioni della stessa pagina: si ferma, e fa vedere la parola che cambia", no)
fila, nota, no = chiama("uniscimi i fogli scannerizzati in un pdf solo", *VERSIONI, foto=True, volte=2)
ver(fila == ["a", "b", "a nuova"] and not no and "ci sono tutti e due" in nota, "la seconda volta passa com'e', e lo dice", (fila, nota, no))

# B. l'ordine detto da lui. I nomi sono «scan 3», «scan 1», «scan 2»: l'AI li ha messi cosi' apposta
def tre(*ordine, nomi=None, di=3):
    return [(f"scan {nomi[i] if nomi else k}.pdf", f"Opuscolo, parte {k}\nPagina {k} di {di}") for i, k in enumerate(ordine)]
for chiesto in ("unisci le tre scansioni in un pdf solo, nell'ordine 3, 1, 2", "uniscile in ordine 3 1 2", "un pdf solo: la 3, poi la 1 e poi la 2", "mettile insieme partendo dall'ultima pagina", "un pdf solo, dall'ultima alla prima", "fammi un pdf solo ma metti la firma davanti e poi il resto",
                "merge them into one pdf, sheet 3 first, then 1, then 2", "merge them in reverse order", "un pdf solo in ordine per stamparlo a libretto", "in un pdf, con la 3 prima della 1", "Ho passato i fogli allo scanner: uniscili nell'ordine 3, 1, 2", "unisci tutto, ma lascia l'ordine che c'è",
                "un pdf solo, e inizia con la 3", "metti la 3 all'inizio, in un pdf solo"):
    fila, nota, no = chiama(chiesto, *tre(3, 1, 2))
    ver(fila == ["scan 3", "scan 1", "scan 2"] and not no and "non erano nell'ordine" not in nota, f"comanda lui: «{chiesto}»", (fila, nota, no))
for chiesto in ("le ho scannerizzate partendo dall'ultima pagina: fammi un pdf in ordine", "sono uscite nell'ordine 3, 1, 2, me le rimetti a posto in un pdf solo?", "un pdf solo in ordine; guarda se mancano la 3, la 1 e la 2", "guarda il numero in fondo a ogni foglio e uniscili in ordine", "ho 3 fogli, 1 pdf e 2 foto, uniscili in ordine",
                "prima guarda che ci siano tutte e poi uniscile in ordine", "uniscile in ordine dalla prima all'ultima pagina", "un pdf solo in ordine, con la copertina davanti", "sono mescolate: 3, 1, 2. Mettimele in ordine in un pdf solo", "raddrizza quelle al rovescio e uniscile in ordine", "un pdf solo in ordine, inizia con la copertina"):
    fila, nota, no = chiama(chiesto, *tre(3, 1, 2, nomi=(1, 2, 3)))
    ver(fila == ["scan 2", "scan 3", "scan 1"] and not no, f"qui no, si guardano i numeri: «{chiesto}»", (fila, nota, no))
fila, nota, no = chiama("un pdf solo in ordine, in fondo la carta d'identità", *tre(1, 3, 2, nomi=(1, 2, 3)), ("carta identita.pdf", "Repubblica Italiana, Oreste Marini"))
ver(fila == ["scan 1", "scan 3", "scan 2", "carta identita"] and not no, "«in fondo la carta d'identità»: lei in fondo, le altre coi numeri", (fila, no))
SEI = [("foglio 6.pdf", "Firme\nPagina 6 di 6"), *((f"foglio {i}.pdf", f"Articolo {k * 2}\nPagina {k} di 6") for i, k in ((1, 1), (2, 3), (3, 2), (4, 4), (5, 5)))]
fila, nota, no = chiama("un pdf solo in ordine, ma con la firma davanti", *SEI)
ver(fila == ["foglio 6", "foglio 1", "foglio 3", "foglio 2", "foglio 4", "foglio 5"] and "«foglio 6.pdf» l'ho lasciato dove lo vuole l'utente" in nota, "la firma davanti come ha detto, e il resto coi numeri", (fila, nota, no))

# C. i moduli di piu' persone
CHI = ("Bruno Sala", "Anna Ferri", "Carla Neri")
def moduli(*quali, retro="Regolamento. Firma: {}\nPagina 2 di 2"):
    return [(f"scan_{i:02}.pdf", (f"Modulo di iscrizione\nNome: {CHI[chi]}\nPagina 1 di 2" if n == 1 else retro.format(CHI[chi]))) for i, (chi, n) in enumerate(quali, 1)]
UNO_A_UNO = ((0, 1), (0, 2), (1, 1), (1, 2), (2, 1), (2, 2))
TUTTI_E_SEI = [f"scan_{i:02}" for i in range(1, 7)]
for come in ({}, {"retro": "Regolamento del campo, uguale per tutti, con tutte le sue regole\nPagina 2 di 2"}):
    for foto in (False, True):
        fila, nota, no = chiama("ho i moduli di iscrizione dei ragazzi, fammi un pdf solo", *moduli(*UNO_A_UNO, **come), foto=foto)
        ver(fila == TUTTI_E_SEI and not no and "sono 3 carte" in nota, f"1-2, 1-2, 1-2: va bene com'e'{', anche col retro uguale per tutti' if come else ''}{', da foto' if foto else ''}", (fila, nota, no))
MISTI = moduli((0, 1), (1, 1), (2, 1), (0, 2), (1, 2), (2, 2))
fila, nota, no = chiama("fammi un pdf solo coi moduli dei ragazzi", *MISTI)
ver(no.startswith("NON FATTO") and '"file"' not in no and "Anna Ferri" in no and "rifai questa stessa chiamata" in no and "ne basta una" not in no, "mescolati: si ferma, ma una fila sbagliata non la propone", no)
fila, nota, no = chiama("fammi un pdf solo coi moduli dei ragazzi", *MISTI, volte=2)
ver(fila == TUTTI_E_SEI and not no, "e la seconda volta passa com'e'", (fila, no))
fila, nota, no = chiama("fammi un pdf solo coi moduli dei ragazzi", *MISTI, ("gita.pdf", "Il programma della gita al lago"))
ver('scan_06.pdf"]' in no and no.count('"file"') == 1 and "li metto in ordine io" not in no, "con un foglio che non c'entra propone solo di toglierlo, e non tocca l'ordine", no)
fila, nota, no = chiama("unisci le bollette in un pdf solo", *((f"{m}.pdf", f"[Pagina 1]\nBolletta di {m}\nPagina 1\n[Pagina 2]\nConsumi di {m}\nPagina 2") for m in ("aprile", "maggio", "giugno")))
ver(fila == ["aprile", "maggio", "giugno"] and not no, "tre bollette di due pagine, nell'ordine dei mesi", (fila, no))
fila, nota, no = chiama("unisci i moduli in un pdf solo", *moduli(*UNO_A_UNO[:4], *UNO_A_UNO[:2]))
ver(no.startswith("NON FATTO") and "e' uguale a" in no, "Bruno, Anna, e Bruno un'altra volta: non si decide da soli", no)
# e quello che resta com'era
fila, nota, no = chiama("fammi un pdf solo coi moduli dei ragazzi", *moduli(*UNO_A_UNO[:5]))
ver(no.startswith("NON FATTO"), "a Carla manca la pagina 2: si chiede", no)
fila, nota, no = chiama("unisci i fogli in un pdf solo, in ordine", *moduli((0, 1), (0, 2), (0, 1), (0, 2)))
ver(fila == ["scan_01", "scan_02"] and "un'altra volta" in nota, "la stessa carta passata due volte resta una", (fila, nota, no))
fila, nota, no = chiama("unisci i fogli in un pdf solo, in ordine", *tre(2, 1, 3, nomi=(1, 2, 3)))
ver(fila == ["scan 2", "scan 1", "scan 3"] and not no, "una carta sola si mette in ordine", (fila, no))
CONTRATTI = [(f"f{i}.pdf", f"Locazione del {q}, parte {n}\nContratto {q} - Pagina {n} di 2") for i, (q, n) in enumerate((("garage", 1), ("garage", 2), ("negozio", 1), ("negozio", 2)))]
fila, nota, no = chiama("fammi un pdf coi fogli del contratto del garage", *CONTRATTI)
ver("Una carta di 2 pagine" in no and "negozio" in no, "due contratti, e ne ha detto uno solo: si chiede", (fila, no))
fila, nota, no = chiama("fammi un pdf solo coi fogli dei due contratti", *CONTRATTI)
ver(fila == ["f0", "f1", "f2", "f3"] and not no, "li vuole tutti e due, e sono gia' uno dopo l'altro", (fila, no))

# D. bianco solo se non c'e' niente di disegnato, e mai se lo vuole
def con_segni(segni=b"", nota=False, chiave=""):
    w = PdfWriter()
    g = w.add_blank_page(595, 842)
    if segni:
        s = DecodedStreamObject()
        s.set_data(segni)
        g[NameObject("/Contents")] = w._add_object(s)
    if nota:
        g[NameObject("/Annots")] = ArrayObject([w._add_object(DictionaryObject({NameObject("/Type"): NameObject("/Annot"), NameObject("/Subtype"): NameObject("/Ink")}))])
    if chiave:
        w.encrypt(chiave, algorithm="RC4-40")
    fuori = io.BytesIO()
    w.write(fuori)
    return fuori.getvalue()


FIRMA = b"2 w 100 200 m 180 260 220 150 300 220 c 340 260 360 190 420 230 c S"
async def senza_parole(_d):
    return "", ""
for dati, bianco, che in ((con_segni(), True, "una pagina senza niente"), (con_segni(b"q 1 0 0 1 0 0 cm Q"), True, "una pagina che non disegna niente"), (con_segni(FIRMA), False, "una firma fatta di linee"), (con_segni(b"0 0 9 9 re\nf*"), False, "un riquadro pieno"),
                          (con_segni(nota=True), False, "una firma messa come nota"), (con_segni(chiave="prova"), False, "un PDF con la password"), (b"%PDF-1.4 rotto", False, "un PDF rovinato")):
    v = {}
    asyncio.run(P._tieni({"documenti": [{"nome": "x.pdf", "dove": "x.pdf", "peso": len(dati), "dati": base64.b64encode(dati).decode()}]}, v, senza_parole))
    ver(v["x.pdf"]["muto"] and v["x.pdf"]["bianco"] is bianco, f"{che}: {'bianco' if bianco else 'non si sa, resta'}", v["x.pdf"])
CON_BIANCA = [("p1.pdf", "a\nPagina 1 di 3"), ("p2.pdf", "b\nPagina 2 di 3"), ("vuoto.pdf", None), ("p3.pdf", "c\nPagina 3 di 3")]
for chiesto in ("un pdf solo, e lascia la pagina bianca dopo la 2", "uniscili in ordine, la pagina bianca in mezzo mi serve per la stampa", "un pdf solo in ordine senza togliere i fogli bianchi", "un pdf solo in ordine, non togliere la pagina bianca", "togli i doppi ma tieni le pagine bianche, in un pdf solo",
                "one pdf in order, keep the blank page", "un pdf solo in ordine: il retro è una pagina bianca, lasciala", "un pdf solo in ordine, con dentro anche vuoto.pdf"):
    fila, nota, no = chiama(chiesto, *CON_BIANCA)
    ver(fila == ["p1", "p2", "vuoto", "p3"] and "fuori" not in nota, f"la bianca resta: «{chiesto}»", (fila, nota, no))
for chiesto in ("un pdf solo in ordine", "un pdf solo in ordine, togli le pagine bianche", "un pdf solo in ordine senza fogli bianchi", "uniscili in ordine e guarda che non ci siano pagine bianche", "un pdf solo in ordine, e i fogli bianchi mettili via", "un pdf solo in ordine, controlla i doppi e i bianchi", "un pdf solo in bianco e nero, in ordine",
                "metti in ordine i fogli e lascia fuori quelli bianchi", "one pdf in order without the blank pages"):
    fila, nota, no = chiama(chiesto, *CON_BIANCA)
    ver(fila == ["p1", "p2", "p3"] and "«vuoto.pdf» l'ho lasciato fuori" in nota, f"la bianca va via: «{chiesto}»", (fila, nota, no))

# E. i numeri nudi: pagine se la serie e' 1, 2, 3… o se ha parlato di pagine
nudi = lambda *n: [(f"tema {chr(97 + i)}.pdf", f"Tema, il mare visto da {chr(97 + i) * 3}\n{x}") for i, x in enumerate(n)]  # noqa: E731
for n, che in (((8, 6, 7), "i voti dei temi"), ((4, 2, 1), "i coperti"), ((10, 8, 9), "voti alti"), ((3, 2, 4), "numeri vicini"), ((7, 6, 5), "in discesa"), (("8/10", "6/10", "7/10", "9/10", "5/10"), "i voti su dieci")):
    fila, nota, no = chiama("unisci i temi in un pdf solo", *nudi(*n))
    ver(fila == [f"tema {chr(97 + i)}" for i in range(len(n))] and not nota and not no, f"{n}: {che}, non si tocca niente", (fila, nota, no))
for chiesto, n, attesi in (("unisci questi in un pdf solo", (2, 1, 3), "bac"), ("unisci questi in un pdf solo", (3, 4, 1, 2), "cdab"), ("unisci le pagine in un pdf solo", (8, 6, 7), "bca"), ("unisci questi in ordine in un pdf solo", (8, 6, 7), "bca"), ("mettimeli in un pdf solo nell'ordine giusto", (6, 5, 8), "bac")):
    fila, nota, no = chiama(chiesto, *nudi(*n))
    ver(fila == [f"tema {x}" for x in attesi] and not no, f"{n}, «{chiesto}»: sono pagine", (fila, nota, no))
fila, nota, no = chiama("unisci i temi in un pdf solo", *((f"tema {x}.pdf", f"Tema\nPagina {n}") for x, n in zip("abc", (8, 6, 7))))
ver(fila == ["tema b", "tema c", "tema a"], "«Pagina 8» scritto per intero e' una pagina anche se non comincia da 1", fila)

# una richiesta lunghissima, e due fogli lunghissimi
GRANDE = "lascia la pagina bianca dopo la 3, la 1 e poi la 2 prima della firma davanti in fondo ordine " * 2300
lungo = "".join(f"parola{i} " for i in range(25_000))
t0 = time.monotonic()
chiama(GRANDE, ("a.pdf", lungo + "Mario\nPagina 1 di 2"), ("b.pdf", "x\nPagina 2 di 2"), ("c.pdf", lungo + "Maria\nPagina 1 di 2"), foto=True)
for x in ("1 2 " * 50_000, "prima la " * 22_000, "3, 1, 2, " * 22_000, "non " * 50_000, "la la la bianca " * 12_000, "ordine 3 " * 22_000, "mancano la 3, la 1, la 2 " * 8_000, "☐ " * 90_000):
    P._detta_lui(x, f := fogli("a\nPagina 1 di 2", "b\nPagina 2 di 2", "c\nPagina 1 di 2")), P._bianche(x), P._al_posto_detto(f, f[::-1], x), P._uguali(fogli(x + "a", foto=True)[0], fogli(x + "b", foto=True)[0]), P._SEGNO.search(x.encode())
ver(time.monotonic() - t0 < 15, "testi da 200.000 caratteri: niente attese", time.monotonic() - t0)

# e dal vero, coi file
pulita()
for k in (1, 2, 3):
    pdf(f"delega {k}.pdf", [f"Delega, parte {k}", f"Pagina {k} di 3"])
(CARTELLA / "firma.pdf").write_bytes(con_segni(FIRMA))
r, volte = jack("Mettimi i fogli della delega in un pdf solo, in fondo la firma: sono in Documenti/Scanner", UNISCI(["delega 1.pdf", "delega 2.pdf", "delega 3.pdf", "firma.pdf"]), "Fatto: la delega con la firma in fondo.")
ver(venute("polizza barca.pdf") == [1, 2, 3, 0] and "e' un foglio bianco" not in detto(volte), "la firma fatta di linee resta in fondo", (venute("polizza barca.pdf"), detto(volte)[-900:]))
pulita()
for k in (1, 2, 3):
    pdf(f"scan {k}.pdf", [f"Opuscolo, parte {k}", f"Pagina {k} di 3"])
r, volte = jack("Unisci le tre scansioni di Documenti/Scanner in un pdf solo, nell'ordine 3, 1, 2", UNISCI(["scan 3.pdf", "scan 1.pdf", "scan 2.pdf"]), "Fatto: sono nell'ordine che hai detto.")
ver(venute("polizza barca.pdf") == [3, 1, 2], "3, 1, 2 esce 3, 1, 2", (venute("polizza barca.pdf"), detto(volte)[-700:]))
fine()
