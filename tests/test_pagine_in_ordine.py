"""I fogli dello scanner da unire in un PDF solo (app/pagine_in_ordine.py, 1/1/2027): in ordine col numero stampato, senza doppi ne' bianchi, e la pagina che manca si dice. Carte e nomi inventati."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from casa_finta import DOC, SC, esiti, fine, jack, pulita, ver  # noqa: E402

from pypdf import PdfReader, PdfWriter  # noqa: E402
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject  # noqa: E402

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
ver(venute("polizza barca.pdf") == [1, 2, 3, 4, 5, 6] and "sono in ordine, e ci sono tutti" in t and "NON ANCORA" not in t and r["reply"].strip() == "Fatto: i sei fogli sono in un PDF solo, in ordine.", "gia' in ordine: niente cambia", (t[-900:], r["reply"]))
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
ver("NON ANCORA UNITI" in t and "Officina Marconi" in t and '"file": ["Documenti/Scanner/foglio_02.pdf", "Documenti/Scanner/foglio_01.pdf", "Documenti/Scanner/foglio_04.pdf"]' in t, "si ferma, fa vedere come comincia, e la chiamata senza e' pronta", t[:3000])
ver(venute("polizza barca.pdf") == [1, 2, 3], "e poi li unisce senza", venute("polizza barca.pdf"))
pila(2, 1, RICEVUTA, 3, di=3)
r, volte = jack(CHIEDE, UNISCI(TUTTI(4)), UNISCI(TUTTI(4)), "Fatto: ho unito i quattro fogli, compresa la ricevuta.")
ver(venute("polizza barca.pdf") == [1, 2, "Grazie e arrivederci", 3] and detto(volte).count("NON ANCORA UNITI") == 1, "rimandata uguale passa: la ricevuta resta dove l'ha messa, le pagine vanno in ordine", venute("polizza barca.pdf"))
pila(3, 1, 2, di=3)
pdf("carta identita.pdf", ["Repubblica Italiana", "Oreste Marini, nato a Latina"])
r, volte = jack("Unisci la polizza (i fogli foglio in Documenti/Scanner) e la mia carta d'identità in un PDF solo", UNISCI([*TUTTI(3), "carta identita.pdf"]), "Fatto: polizza e carta d'identità sono insieme.")
ver(venute("polizza barca.pdf") == [1, 2, 3, "Oreste Marini, nato a Latina"] and "NON ANCORA" not in detto(volte), "il foglio che ha nominato l'utente non e' un estraneo", (venute("polizza barca.pdf"), detto(volte)[-900:]))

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
ver(venute("polizza barca.pdf") == [3, 1, 2] and "NON ANCORA" not in detto(volte), "comanda lui", (venute("polizza barca.pdf"), detto(volte)[-700:]))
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
fine()
