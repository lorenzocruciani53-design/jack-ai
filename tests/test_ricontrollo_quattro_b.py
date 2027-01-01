"""Il ricontrollo del 1/1/2027, seconda parte: le carte di uno nel PDF di un altro, il preventivo nuovo con l'intestazione di un altro cliente, le modifiche perse riscrivendo un Word, due moduli compilati presi per uguali."""
import io
import re
import time

import docx
import pypdf
from pypdf.generic import ArrayObject, DecodedStreamObject, DictionaryObject, FloatObject, NameObject, TextStringObject

from casa_finta import DOC, DOWN, SC, fine, jack, pulita, ver
from app import pagine_pdf, pc_strumenti, pdf_per_ognuno, stesso_documento


def pdf(p, pagine, carattere=lambda _i: b""):
    """Un PDF vero, scritto a mano: una riga sotto l'altra. carattere: la tabella delle lettere (ToUnicode) di ogni pagina."""
    w = pypdf.PdfWriter()
    for i, testo in enumerate(pagine):
        pag = w.add_blank_page(595, 842)
        tabella = DecodedStreamObject()
        tabella.set_data(carattere(i))
        f = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"), NameObject("/BaseFont"): NameObject("/Helvetica"), NameObject("/Encoding"): NameObject("/WinAnsiEncoding")})
        if carattere(i):
            f[NameObject("/ToUnicode")] = w._add_object(tabella)
        pag[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): w._add_object(f)})})
        dentro = DecodedStreamObject()
        dentro.set_data(("BT /F1 12 Tf 50 780 Td " + "".join(f"({re.sub(r'[()]', '', r)}) Tj 0 -18 Td " for r in testo.split("\n")) + "ET").encode("cp1252", "replace"))
        pag[NameObject("/Contents")] = w._add_object(dentro)
    w.write(p)


# ---------------------------------------------------------------- due moduli compilati diversi non sono uguali

def sopra(p, *cose):
    """Su ogni pagina una cosa che ci sta sopra: {chiave: valore} di un'annotazione. «padre»: il valore sta nel campo di cui fa parte; «si_vede»: che cosa c'e' disegnato."""
    w = pypdf.PdfWriter(clone_from=pypdf.PdfReader(io.BytesIO(p.read_bytes())))
    for pag, che in zip(w.pages, cose):
        a = DictionaryObject({NameObject("/Type"): NameObject("/Annot"), NameObject("/Rect"): ArrayObject([FloatObject(x) for x in (100, 750, 300, 770)])})
        for k, v in che.items():
            if k.startswith("/"):
                a[NameObject(k)] = v
        if "padre" in che:
            a[NameObject("/Parent")] = w._add_object(DictionaryObject({NameObject("/FT"): NameObject("/Tx"), NameObject("/T"): TextStringObject("nome"), NameObject("/V"): TextStringObject(che["padre"])}))
        if "si_vede" in che:
            d = DecodedStreamObject()
            d.set_data(che["si_vede"].encode())
            d.update({NameObject("/Type"): NameObject("/XObject"), NameObject("/Subtype"): NameObject("/Form"), NameObject("/BBox"): ArrayObject([FloatObject(x) for x in (0, 0, 200, 20)])})
            a[NameObject("/AP")] = DictionaryObject({NameObject("/N"): w._add_object(d)})
        pag[NameObject("/Annots")] = ArrayObject([w._add_object(a)])
    w.write(p)


CAMPO = lambda v, **k: {"/Subtype": NameObject("/Widget"), "/FT": NameObject("/Tx"), "/T": TextStringObject("nome"), "/V": TextStringObject(v), **k}  # noqa: E731
SPUNTA = lambda si: {"/Subtype": NameObject("/Widget"), "/FT": NameObject("/Btn"), "/AS": NameObject("/Yes" if si else "/Off")}  # noqa: E731
DIVIDI_MODULI = {"azione": "dividi", "file": ["Download/moduli.pdf"], "in": "Desktop/Moduli", "pagine": "1; 2", "nomi": ["primo", "secondo"]}


def due_volte(prima, dopo):
    """Diviso, corretto, diviso di nuovo: quali PDF ci sono alla fine."""
    pulita()
    for fai in (prima, dopo):
        fai(DOWN / "moduli.pdf")
        pc_strumenti.esegui("file_pc", dict(DIVIDI_MODULI))
    return sorted(x.name for x in (SC / "Moduli").glob("*"))


def modulo(*cose):
    def fai(p):
        pdf(p, ["MODULO\nNome:\nFirma"] * 2)
        sopra(p, *cose)
    return fai


DUE, TRE = ["primo.pdf", "secondo.pdf"], ["primo (2).pdf", "primo.pdf", "secondo.pdf"]
link = lambda dove: {"/Subtype": NameObject("/Link"), "/A": DictionaryObject({NameObject("/S"): NameObject("/URI"), NameObject("/URI"): TextStringObject(dove)})}  # noqa: E731
for come, prima, dopo, quali in (("lo stesso modulo", modulo(CAMPO("Ines Neri"), CAMPO("Ugo Bruni")), modulo(CAMPO("Ines Neri"), CAMPO("Ugo Bruni")), DUE),
                                 ("un campo corretto", modulo(CAMPO("Ines Neri"), CAMPO("Ugo Bruni")), modulo(CAMPO("Ines Nerini"), CAMPO("Ugo Bruni")), TRE),
                                 ("il valore sta nel campo di cui fa parte, uguale", modulo({**SPUNTA(True), "padre": "Ines Neri"}, CAMPO("b")), modulo({**SPUNTA(True), "padre": "Ines Neri"}, CAMPO("b")), DUE),
                                 ("il valore sta nel campo di cui fa parte, corretto", modulo({**SPUNTA(True), "padre": "Ines Neri"}, CAMPO("b")), modulo({**SPUNTA(True), "padre": "Ines Nerini"}, CAMPO("b")), TRE),
                                 ("una casella spuntata", modulo(SPUNTA(False), CAMPO("b")), modulo(SPUNTA(True), CAMPO("b")), TRE),
                                 ("un timbro: cambia solo come si vede", modulo({"/Subtype": NameObject("/Stamp"), "si_vede": "(PAGATO) Tj"}, CAMPO("b")), modulo({"/Subtype": NameObject("/Stamp"), "si_vede": "(SALDATO) Tj"}, CAMPO("b")), TRE),
                                 ("un collegamento, uguale", modulo(link("https://esempio.test/a"), CAMPO("b")), modulo(link("https://esempio.test/a"), CAMPO("b")), DUE),
                                 ("un collegamento che va da un'altra parte", modulo(link("https://esempio.test/a"), CAMPO("b")), modulo(link("https://esempio.test/b"), CAMPO("b")), TRE),
                                 ("le stesse istruzioni, e un altro carattere", lambda p: pdf(p, ["Totale"] * 2, lambda i: b"<01> <0037>"), lambda p: pdf(p, ["Totale"] * 2, lambda i: b"<01> <0038>" if not i else b"<01> <0037>"), TRE),
                                 ("lo stesso carattere", lambda p: pdf(p, ["Totale"] * 2, lambda i: b"<01> <0037>"), lambda p: pdf(p, ["Totale"] * 2, lambda i: b"<01> <0037>"), DUE)):
    ver((venuti := due_volte(prima, dopo)) == quali, f"diviso di nuovo: {come}", venuti)

# ---------------------------------------------------------------- le carte di uno non finiscono nel PDF di un altro

B = lambda chi, cf="", netto="1.310": f"BUSTA PAGA dicembre 2026\nDipendente: {chi}" + (f"\nCodice fiscale: {cf}" if cf else "") + f"\nNetto: {netto}"  # noqa: E731
R = lambda paga, bimbo: f"ASILO IL GIROTONDO\nIntestatario: {paga}\nBambino: {bimbo}\nRetta 300 euro"  # noqa: E731
PAGELLA = lambda riga: f"PAGELLA\n{riga}\nItaliano 8"  # noqa: E731
BUSTE, PAGELLE, ASILO = (f"documenti.pdf, nei Download, {che}? Mettili sul desktop nella cartella Divise." for che in ("sono le buste paga di dicembre: me lo dividi in un PDF per ogni dipendente, col nome", "sono le pagelle: me lo dividi in un PDF per ogni alunno, col nome", "ha le ricevute dell'asilo: me lo dividi in un PDF per ogni bambino, col nome del bambino"))
RIEPILOGO = [B("Anna Conti"), B("Ugo Bruni"), "RIEPILOGO DELLA DITTA - riservato\nConti 1.310\nBruni 1.420\nNeri 1.990"]
OMONIME = [B("Anna Conti", "CNTNNA80A01F205X"), B("Anna Conti", "CNTNNA95B41H501Z", "1.780"), B("Ugo Bruni", "BRNGUO75C12H501Y")]
FRATELLI = [R("Ugo Conti", "Mia Conti"), R("Ugo Conti", "Leo Conti"), R("Ines Neri", "Ada Bruni")]
A_CAPO = [PAGELLA("Alunno: Anna Conti"), PAGELLA("Alunno: Ugo Bruni"), PAGELLA("Alunno\nInes Neri"), PAGELLA("Alunno: Dora Galli")]


def di_chi(chiesto, pagine):
    """Quello che l'app dice all'AI: [(nome, pagine)]. [] = tace, e fa l'AI."""
    s = {"sul_pc": True}
    pdf_per_ognuno.nota(s, chiesto, {"Download/documenti.pdf": "\n".join(f"[Pagina {i}]\n{p}" for i, p in enumerate(pagine, 1))})
    return s.get("pdf_per_ognuno", {}).get("Download/documenti.pdf", [])


for come, chiesto, pagine, giusto in (
        ("in fondo c'e' il riepilogo riservato della ditta", BUSTE, RIEPILOGO, []),
        ("due Anna Conti, con due codici fiscali", BUSTE, OMONIME, []),
        ("il nome e' nella riga sotto", PAGELLE, A_CAPO, []),
        ("due etichette col nome a meta' pagine", BUSTE, [B("Anna Conti"), "Lettera a tutti i dipendenti: chiusura estiva", B("Ugo Bruni")], []),
        ("lo stesso nome nei due versi", BUSTE, [B("Conti Anna"), B("Anna Conti"), B("Ugo Bruni")], []),
        ("per ogni bambino, e c'e' scritto solo chi paga", ASILO, ["Intestatario: Ugo Conti\n300", "Intestatario: Ugo Conti\n280", "Intestatario: Ines Neri\n300"], []),
        ("per ogni bambino conta il bambino, e non chi paga", ASILO, FRATELLI, [("Mia Conti", [1]), ("Leo Conti", [2]), ("Ada Bruni", [3])]),
        ("il codice fiscale della ditta, uguale in ogni pagina", BUSTE, [B("Anna Conti", "CNTNNA80A01F205X") + "\nDitta: partita IVA 01234567890", B("Anna Conti", "CNTNNA80A01F205X") + "\nDitta: partita IVA 01234567890", B("Ugo Bruni", "BRNGUO75C12H501Y") + "\nDitta: partita IVA 01234567890"], [("Anna Conti", [1, 2]), ("Ugo Bruni", [3])]),
        ("la seconda pagina senza nome, ma c'e' scritto «2 di 2»", BUSTE, [B("Anna Conti") + "\npagina 1 di 2", "Note\npagina 2 di 2", B("Ugo Bruni") + "\npagina 1 di 1", B("Ines Neri") + "\npagina 1 di 1"], [("Anna Conti", [1, 2]), ("Ugo Bruni", [3]), ("Ines Neri", [4])])):
    ver((dice := di_chi(chiesto, pagine)) == giusto, f"di chi e' ogni pagina: {come}", dice)


def dividi(chiesto, pagine, quali, nomi):
    """La divisione giusta la fa l'AI: passa alla prima, e che cosa c'e' in ogni PDF."""
    pulita()
    pdf(DOWN / "documenti.pdf", pagine)
    _r, volte = jack(chiesto, [("pc_file_leggi", {"azione": "leggi", "file": ["Download/documenti.pdf"]})], [("pc_file_cambia", {"azione": "dividi", "file": ["Download/documenti.pdf"], "in": "Desktop/Divise", "pagine": quali, "nomi": nomi})], *["Fatto: i PDF sono sul desktop, in Divise."] * 4)
    detto = "\n".join(str(m.get("content")) for v in volte for m in v if m.get("role") == "tool")
    return "NON CREATO ANCORA" not in detto, {x.stem: [re.sub(r"\s+", " ", q.extract_text() or "") for q in pagine_pdf._leggi(x).pages] for x in (SC / "Divise").glob("*.pdf")}


for come, chiesto, pagine, quali, nomi, di_lui in (
        ("il riepilogo riservato resta fuori", BUSTE, RIEPILOGO, "1; 2", ["Anna Conti", "Ugo Bruni"], lambda f: not any("RIEPILOGO" in x for xx in f.values() for x in xx)),
        ("le due Anna Conti hanno un PDF per una", BUSTE, OMONIME, "1; 2; 3", ["Anna Conti 1980", "Anna Conti 1995", "Ugo Bruni"], lambda f: "H501Z" not in "".join(f["Anna Conti 1980"]) and "F205X" not in "".join(f["Anna Conti 1995"])),
        ("i due fratelli", ASILO, FRATELLI, "1; 2; 3", ["Mia Conti", "Leo Conti", "Ada Bruni"], lambda f: "Leo" not in "".join(f["Mia Conti"])),
        ("la pagella col nome a capo", PAGELLE, A_CAPO, "1; 2; 3; 4", ["Anna Conti", "Ugo Bruni", "Ines Neri", "Dora Galli"], lambda f: "Ines" not in "".join(f["Ugo Bruni"]))):
    passa, file = dividi(chiesto, pagine, quali, nomi)
    ver(passa and sorted(file) == sorted(nomi) and all(len(x) == 1 for x in file.values()) and di_lui(file), f"divisi giusti, alla prima: {come}", (passa, file))
qui = time.perf_counter()
for brutto in ("Dipendente: " * 9000, "pagina 1 di 2 " * 8000, "Via " + "a" * 90_000, "a" * 99_000):
    di_chi(BUSTE, [brutto, B("Ugo Bruni")])
ver(time.perf_counter() - qui < 1.5, "svelto anche con una pagina enorme", time.perf_counter() - qui)


# ---------------------------------------------------------------- il Word riscritto: le modifiche chieste non si perdono

def word(p, righe, testata="", piede="", titolo=""):
    d = docx.Document()
    for r in righe:
        par = d.add_heading(level=2) if r.startswith("# ") else d.add_paragraph(style="List Bullet") if r.startswith("- ") else d.add_paragraph()
        for i, x in enumerate(re.sub(r"^(?:# |- )", "", r).split("**")):
            if x:
                par.add_run(x).bold = bool(i % 2) or None
    d.sections[0].header.paragraphs[0].text, d.sections[0].footer.paragraphs[0].text, d.core_properties.title = testata, piede, titolo
    d.save(p)


def com_e(p):
    """(le righe con l'aspetto, in cima, in fondo)"""
    d = docx.Document(io.BytesIO(p if isinstance(p, bytes) else p.read_bytes()))
    return [{"H": "# ", "L": "- "}.get(q.style.name[0], "") + "".join(f"**{x.text}**" if x.bold else x.text for x in q.runs) for q in d.paragraphs], d.sections[0].header.paragraphs[0].text, d.sections[0].footer.paragraphs[0].text


def riscrivi(chiesto, righe, testo, testata="", piede="", da="avviso.docx", a="avviso.docx", titolo=""):
    """L'AI legge il documento e lo rimanda tutto: com'e' alla fine, e che cosa le ha detto l'app."""
    pulita()
    word(DOC / da, righe, testata, piede, titolo)
    _r, volte = jack(chiesto, [("pc_file_leggi", {"azione": "leggi", "file": [f"Documenti/{da}"]})], [("pc_file_cambia", {"azione": "scrivi", "file": [f"Documenti/{a}"], "testo": testo, "sostituisci": da == a})], *["Fatto."] * 4)
    return com_e(DOC / a) if (DOC / a).exists() else ([], "", "")


AVVISO = ["**Avviso ai condomini**", "# Festa", "La festa è il 12 giugno.", "Si comincia alle 18.", "Portano da bere conti e bruni.", "Firma ____________________", "Ognuno porta qualcosa."]
TESTO = "Avviso ai condomini\n\n## Festa\nLa festa è il 12 giugno.\nSi comincia alle 18.\nPortano da bere conti e bruni.\nFirma ____________________\nOgnuno porta qualcosa."
con = lambda **k: [next((v for c, v in k.items() if c in r), r) for r in AVVISO]  # noqa: E731
for come, chiesto, testo, giusto, testata in (
        ("le maiuscole", "il titolo tutto in maiuscolo, i cognomi con la maiuscola, e la festa diventa il 19 giugno", TESTO.replace("Avviso ai condomini", "AVVISO AI CONDOMINI").replace("conti e bruni", "Conti e Bruni").replace("12 giugno", "19 giugno"),
         con(Avviso="**AVVISO AI CONDOMINI**", giugno="La festa è il 19 giugno.", conti="Portano da bere Conti e Bruni."), "Il quartiere"),
        ("solo una maiuscola", "i cognomi con la maiuscola", TESTO.replace("conti e bruni", "Conti e Bruni"), con(conti="Portano da bere Conti e Bruni."), "Il quartiere"),
        ("la riga dove si firma", "nella riga della firma metti anche il luogo", TESTO.replace("Firma ____________________", "Luogo ____________ Firma ____________________"), con(Firma="Luogo ____________ Firma ____________________"), "Il quartiere"),
        ("un titolo e un elenco in piu'", "più chiaro, con un titolo «Cosa portare» e sotto un elenco puntato con pane e vino", TESTO.replace("\nOgnuno porta qualcosa.", "\n\n## Cosa portare\n- pane\n- vino"), [*AVVISO[:-1], "# Cosa portare", "- pane", "- vino"], "Il quartiere"),
        ("il grassetto", "metti in grassetto l'orario", TESTO.replace("Si comincia alle 18.", "Si comincia **alle 18**."), con(comincia="Si comincia **alle 18**."), "Il quartiere"),
        ("la scritta in cima", "in cima a ogni pagina ci va «Condominio Girasole»", TESTO + "\n(In cima a ogni pagina: Condominio Girasole)", AVVISO, "Condominio Girasole"),
        ("via la scritta in cima", "togli l'intestazione, e la festa diventa il 19 giugno", TESTO.replace("12 giugno", "19 giugno"), con(giugno="La festa è il 19 giugno."), ""),
        ("quello che non ha chiesto resta", "la festa diventa il 19 giugno", TESTO.replace("12 giugno", "19 giugno"), con(giugno="La festa è il 19 giugno."), "Il quartiere")):
    fatto = riscrivi(f"Riscrivimi avviso.docx, nei Documenti: {chiesto}.", AVVISO, testo, "Il quartiere")
    ver(fatto == (giusto, testata, ""), f"riscritto: {come}", fatto)

d = io.BytesIO()
word(d, AVVISO, "Il quartiere")
righe = stesso_documento.pulite(TESTO)
ver(stesso_documento.rifatto(d.getvalue(), "avviso.docx", righe) is None, "niente di cambiato: non si fa niente")
ver(stesso_documento.rifatto(d.getvalue(), "avviso.docx", [*righe, "Pane | 3"]) is None, "una riga di tabella dove non ci sono tabelle: si rinuncia")
fatto = stesso_documento.rifatto(d.getvalue(), "avviso.docx", [*righe, "Il file si chiama __init__ e sta in a_b."])
ver(fatto and com_e(fatto)[0] == [*AVVISO, "Il file si chiama __init__ e sta in a_b."], "i trattini bassi scritti nel testo restano", fatto and com_e(fatto))
fatto = riscrivi("Riscrivimi avviso.docx, nei Documenti: togli il grassetto dal titolo e la festa diventa il 19 giugno.", AVVISO, TESTO.replace("12 giugno", "19 giugno"), "Il quartiere")
ver("Avviso ai condomini" in fatto[0] and "La festa è il 19 giugno." in fatto[0], "togliere il grassetto: qui non si sa fare, e lo fa la strada di prima", fatto)
ver(stesso_documento.pulite("Uno\n(In cima a ogni pagina: A) (In fondo a ogni pagina: B)\n## Due\n- tre\nFirma ____") == ["Uno", "## Due", "- tre", "Firma ____", "(In cima a ogni pagina: A)", "(In fondo a ogni pagina: B)"], "le note dell'app in fondo, i segni e la riga da firmare restano", stesso_documento.pulite("Uno\n(In cima a ogni pagina: A) (In fondo a ogni pagina: B)\n## Due\n- tre\nFirma ____"))

# ---------------------------------------------------------------- un documento nuovo non porta l'intestazione di un altro

PREVENTIVO = ["**PREVENTIVO**", "Gentile signor Aldo Neri,", "le mando il prezzo per imbiancare casa.", "Si comincia il 3 marzo.", "Totale: 1.200 euro.", "Cordiali saluti, Ugo Bruni"]
PER_INES = "PREVENTIVO\nGentile signora Ines Conti,\nle mando il prezzo per imbiancare casa.\nSi comincia il 12 aprile.\nTotale: 900 euro.\nCordiali saluti, Ugo Bruni"
LUI = PER_INES.replace("signora Ines Conti", "signor Aldo Neri")
NUOVO = "Guarda preventivo neri.docx, nei Documenti, e scrivimene uno nuovo, {a}, per Ines Conti: 900 euro, dal 12 aprile."
IN_CIMA, IN_FONDO, DITTA = "Preventivo n. 12 - Aldo Neri, via Tigli 4", "Cliente NR-0012", "Imbiancature Il Pennello, via Mare 3"
for come, chiesto, testo, prima, a, dopo in (
        ("il nome e il numero dell'altro cliente", NUOVO, PER_INES, (IN_CIMA, IN_FONDO), "preventivo conti.docx", ("", "")),
        ("il numero e' anche una data del nuovo", NUOVO, PER_INES, ("Preventivo n. 12", ""), "preventivo conti.docx", ("", "")),
        ("la ditta di chi firma resta", NUOVO, PER_INES, ("Impresa Bruni", "Ugo Bruni"), "preventivo conti.docx", ("Impresa Bruni", "Ugo Bruni")),
        ("con la stessa intestazione", NUOVO + " Con la stessa intestazione.", PER_INES, (DITTA, IN_FONDO), "preventivo conti.docx", (DITTA, "")),
        ("con la stessa intestazione, ma nomina l'altro", NUOVO + " Con la stessa intestazione.", PER_INES, (IN_CIMA, ""), "preventivo conti.docx", ("", "")),
        ("sopra allo stesso file, per un altro", "Riscrivi preventivo neri.docx, nei Documenti, per Ines Conti: 900 euro, dal 12 aprile.", PER_INES, (IN_CIMA, IN_FONDO), "preventivo neri.docx", ("", "")),
        ("sopra allo stesso file, per un altro: la ditta resta", "Riscrivi preventivo neri.docx, nei Documenti, per Ines Conti: 900 euro, dal 12 aprile.", PER_INES, (DITTA, ""), "preventivo neri.docx", (DITTA, "")),
        ("lo stesso corretto: resta tutto", "In preventivo neri.docx, nei Documenti, la data diventa il 12 aprile e il prezzo 900 euro. Riscrivilo.", LUI, (IN_CIMA, IN_FONDO), "preventivo neri.docx", (IN_CIMA, IN_FONDO)),
        ("lo stesso corretto, con un altro nome di file", "Aggiorna preventivo neri.docx, nei Documenti: la data diventa il 12 aprile e il prezzo 900 euro. Salvalo come {a}.", LUI, (IN_CIMA, IN_FONDO), "preventivo neri aprile.docx", (IN_CIMA, IN_FONDO))):
    righe, *scritte = riscrivi(chiesto.format(a=a), PREVENTIVO, testo, *prima, "preventivo neri.docx", a, "Preventivo Aldo Neri")
    ver(tuple(scritte) == dopo and righe == ["**PREVENTIVO**", *testo.split("\n")[1:]], f"in cima e in fondo: {come}", (righe, scritte))
ver(docx.Document(io.BytesIO((DOC / "preventivo neri aprile.docx").read_bytes())).core_properties.title == "Preventivo Aldo Neri", "il titolo nelle proprieta' resta, se e' lo stesso")
riscrivi(NUOVO.format(a="preventivo conti.docx"), PREVENTIVO, PER_INES, IN_CIMA, IN_FONDO, "preventivo neri.docx", "preventivo conti.docx", "Preventivo Aldo Neri")
ver("Neri" not in docx.Document(io.BytesIO((DOC / "preventivo conti.docx").read_bytes())).core_properties.title, "l'altro cliente non resta nemmeno nelle proprieta'")
fine()
