"""Un blocco di righe intere che diventa un altro, in un Word e in un testo di LibreOffice (nel_documento.piu_righe): ogni riga col suo aspetto, e niente che resta a meta'."""
import io, pathlib, random, sys, zipfile
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
from docx import Document  # noqa: E402
from docx.shared import RGBColor  # noqa: E402
from app import file_pc, nel_documento as N  # noqa: E402
from casa_finta import DOC, fine, jack, ver  # noqa: E402


def salva(d) -> bytes:
    b = io.BytesIO()
    d.save(b)
    return b.getvalue()


def righe(b: bytes) -> list[str]:
    return [p.text for p in Document(io.BytesIO(b)).paragraphs]


def vestiti(b: bytes) -> dict[str, tuple]:
    return {p.text: (p.style.name, bool(p.runs and all(r.bold for r in p.runs if r.text.strip())), str(p.runs[0].font.color.rgb) if p.runs else "") for p in Document(io.BytesIO(b)).paragraphs if p.text.strip()}


LAVORI = [("Gennaio 2024 - in corso", "Commessa, Ferramenta Ponte, Latina", "Cassa e magazzino."), ("Maggio 2021 - settembre 2023", "Autista, Trasporti Ines, Cori", "Consegne in giornata."), ("Marzo 2018 - dicembre 2020", "Dog sitter, famiglia privata", "Due cani, tutti i pomeriggi.")]


def curriculum(vuote=False) -> bytes:
    d = Document()
    d.add_heading("Ines Verdolini", 1)
    d.add_paragraph("Telefono 333 5550101")
    d.add_heading("Esperienze", 1)
    for k, (quando, che, come) in enumerate(LAVORI):
        if vuote and k:
            d.add_paragraph("")
        d.add_paragraph().add_run(quando).bold = True
        d.add_paragraph(che)
        r = d.add_paragraph().add_run(come)
        r.italic, r.font.color.rgb = True, RGBColor(0x55, 0x66, 0x77)
    d.add_heading("Corsi", 1)
    d.add_paragraph("Diploma, 2014")
    return salva(d)


for vuote in (False, True):
    c, che = curriculum(vuote), " (con le righe vuote fra una voce e l'altra)" if vuote else ""
    tutto = [r for r in righe(c) if r]
    # il lavoro nuovo per primo, e quello di prima che finisce: le tre righe insieme, o solo la prima
    nuovo = ["Novembre 2026 - in corso", "Aiuto cuoco, Mensa del porto", "Primi piatti e pulizia."]
    for quante in (3, 2, 1):
        vecchie = list(LAVORI[0][:quante])
        b, adesso = N.piu_righe(c, "cv.docx", "\n".join(vecchie), "\n".join([*nuovo, "", "Gennaio 2024 - ottobre 2026", *vecchie[1:]]))
        v = vestiti(b)
        ver([r for r in righe(b) if r] == [*tutto[:3], *nuovo, "Gennaio 2024 - ottobre 2026", *tutto[4:]], f"il lavoro nuovo va in cima, con {quante} righe dette{che}", righe(b))
        ver(all(v[a][:2] == v[z][:2] for a, z in zip(nuovo, ("Gennaio 2024 - ottobre 2026", *LAVORI[0][1:]))) and v[nuovo[0]][1] and not v[nuovo[1]][1] and v[nuovo[2]][2] == "556677", f"e ogni riga e' vestita come la sua sorella{che}", v)
        ver(v["Gennaio 2024 - ottobre 2026"][1], f"il periodo cambiato resta in grassetto{che}")
        ver("Novembre 2026" in adesso and "Esperienze" in adesso, "e si vede com'e' adesso", adesso)
        if vuote:
            k = righe(b).index("Gennaio 2024 - ottobre 2026")
            ver(righe(b)[k - 1] == "" and righe(b)[k - 2] == nuovo[2], "c'e' la riga vuota fra il nuovo e quello dopo", righe(b))
    # via una voce intera
    for k in (1, 2):
        b, adesso = N.piu_righe(c, "cv.docx", "\n".join(LAVORI[k]), "")
        ver([r for r in righe(b) if r] == [r for r in tutto if r not in LAVORI[k]], f"la voce {k + 1} se ne va tutta{che}", righe(b))
        ver(not any(a == z == "" for a, z in zip(righe(b), righe(b)[1:])), f"e non restano due righe vuote{che}", righe(b))
    # una riga in piu' in fondo alla voce, una in meno, e tutte riscritte
    b, _a = N.piu_righe(c, "cv.docx", "\n".join(LAVORI[1]), "\n".join([*LAVORI[1], "Patente C."]))
    ver("Patente C." in righe(b) and righe(b)[righe(b).index("Patente C.") - 1] == LAVORI[1][2] and vestiti(b)["Patente C."][2] == "556677", f"una riga in piu' prende l'aspetto di quella sopra{che}", righe(b))
    b, _a = N.piu_righe(c, "cv.docx", "\n".join(LAVORI[1]), "\n".join(LAVORI[1][:2]))
    ver(LAVORI[1][2] not in righe(b) and LAVORI[1][1] in righe(b), f"una riga in meno{che}")
    b, _a = N.piu_righe(c, "cv.docx", "\n".join(LAVORI[2]), "2017\nBarista al chiosco\nCaffè e cornetti.")
    ver([r for r in righe(b) if r][-5:-2] == ["2017", "Barista al chiosco", "Caffè e cornetti."] and vestiti(b)["2017"][1] and not vestiti(b)["Barista al chiosco"][1], f"tre righe riscritte tutte{che}", righe(b))
    ver(zipfile.ZipFile(io.BytesIO(b)).namelist() == zipfile.ZipFile(io.BytesIO(c)).namelist(), "gli altri pezzi del file sono com'erano")

c = curriculum()
ver(N.piu_righe(c, "cv.docx", "Telefono 333 5550101", "Telefono 333 5550102") is None, "una riga con una riga: la strada di sempre")
ver(N.piu_righe(c, "cv.docx", "333 5550101", "333 5550102\n333 5550103") is None, "un pezzo di riga non e' un blocco")
ver(N.piu_righe(c, "cv.docx", LAVORI[0][0] + "\n" + LAVORI[1][0], "x\ny") is None, "due righe che non sono attaccate: no")
ver(N.piu_righe(c, "cv.txt", "a\nb", "c") is None, "un file di testo ha gia' la sua strada")
d = Document()
for _ in range(2):
    for r in ("Menu", "Pane", "Vino"):
        d.add_paragraph(r)
try:
    N.piu_righe(salva(d), "m.docx", "Pane\nVino", "")
    ver(False, "due blocchi uguali: lo dice")
except N.Errore as exc:
    ver("2 volte" in str(exc), "due blocchi uguali: lo dice", exc)
d = Document()
t = d.add_table(2, 2)
for k, x in enumerate("abcd"):
    t.cell(k // 2, k % 2).text = x
d.add_paragraph("dopo")
ver(N.piu_righe(salva(d), "t.docx", "a\nc", "x\ny") is None, "dentro a una tabella no")

# ---- LibreOffice
def odt(*rr) -> bytes:
    b = io.BytesIO()
    corpo = "".join(f'<text:p text:style-name="{s}">{t}</text:p>' for s, t in rr)
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("mimetype", "application/vnd.oasis.opendocument.text")
        z.writestr("content.xml", '<?xml version="1.0" encoding="UTF-8"?><office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"><office:body><office:text>' + corpo + "</office:text></office:body></office:document-content>")
    return b.getvalue()


o = odt(("T", "Esperienze"), ("G", "2024 - in corso"), ("N", "Commessa"), ("G", "2021 - 2023"), ("N", "Autista"))
b, _a = N.piu_righe(o, "cv.odt", "2024 - in corso\nCommessa", "2026 - in corso\nCuoca\n2024 - 2026\nCommessa")
x = zipfile.ZipFile(io.BytesIO(b)).read("content.xml").decode()
ver(x.index("2026 - in corso") < x.index("Cuoca") < x.index("2024 - 2026") < x.index("Commessa") < x.index("2021"), "LibreOffice: al posto giusto", x)
ver('"G">2026 - in corso' in x.replace("</text:span>", "").replace("<text:span>", "") and '"N">Cuoca' in x.replace("<text:span>", ""), "LibreOffice: ognuna col suo stile", x)

# ---- quello che ha trovato chi ha riletto (1/1/2027)
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"'
g = lambda t, come="": f'<w:r>{f"<w:rPr>{come}</w:rPr>" if come else ""}<w:t xml:space="preserve">{t}</w:t></w:r>'  # noqa: E731
pp = lambda dentro, pr="": f"<w:p>{f'<w:pPr>{pr}</w:pPr>' if pr else ''}{dentro}</w:p>"  # noqa: E731


def grezzo(*pezzi) -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("word/document.xml", f'<?xml version="1.0" encoding="UTF-8"?><w:document {W}><w:body>{"".join(pezzi)}<w:sectPr/></w:body></w:document>')
    return b.getvalue()


def gira(dati: bytes, cerca: str, nuovo: str, nome: str = "x.docx") -> tuple[str, str]:
    """(il documento dopo, "") o ("", l'errore)."""
    try:
        r = N.piu_righe(dati, nome, cerca, nuovo)
    except N.Errore as exc:
        return "", str(exc)
    return (zipfile.ZipFile(io.BytesIO(r[0])).read("content.xml" if nome.endswith(".odt") else "word/document.xml").decode(), "") if r else ("", "NIENTE")


def scritte(x: str) -> list[str]:
    return [b.testo for b in (N._blocchi_libre(x) if "<office:text>" in x else N._blocchi_word(x, ""))] if x else []


def stili_di(*coppie) -> bytes:
    """Un Word vero: [(stile, testo)]."""
    d = Document()
    for s, t in coppie:
        d.add_paragraph(t, style=s)
    return salva(d)


def di_stile(b) -> list[tuple[str, str]]:
    return [(p.style.name, p.text) for p in Document(io.BytesIO(b)).paragraphs]


# le righe che si spostano portano con se' quello che hanno dentro
link = lambda t, k: pp(f'<w:hyperlink w:anchor="{k}">{g(t)}</w:hyperlink>')  # noqa: E731
sito = [link("Ricette di Ines", "ines"), link("Officina Bruno", "bruno"), link("Scuola Marta", "marta")]
x, e = gira(grezzo(*sito, pp(g("fine"))), "Ricette di Ines\nOfficina Bruno\nScuola Marta", "Scuola Marta\nRicette di Ines\nOfficina Bruno")
ver("".join([sito[2], sito[0], sito[1]]) in x, "tre collegamenti in un altro ordine: ognuno va ancora al suo indirizzo", x or e)
nota = '<w:commentRangeStart w:id="1"/>' + g("Prezzo da rivedere: 100 euro") + '<w:commentRangeEnd w:id="1"/><w:r><w:commentReference w:id="1"/></w:r>'
x, e = gira(grezzo(pp(nota), pp(g("Consegna a maggio")), pp(g("fine"))), "Prezzo da rivedere: 100 euro\nConsegna a maggio", "Consegna a maggio\nPrezzo da rivedere: 100 euro")
ver(x.count(pp(nota)) == 1 and x.index("Consegna") < x.index("Prezzo"), "il commento resta sulla sua riga, anche se cambia posto", x or e)
x, e = gira(grezzo(pp(g("Titolo lavoro", "<w:b/>")), pp(g("Descrizione del primo")), pp(g("fine"))), "Titolo lavoro\nDescrizione del primo", "Descrizione del primo\nTitolo lavoro")
ver(pp(g("Descrizione del primo")) + pp(g("Titolo lavoro", "<w:b/>")) in x, "scambiate, la normale resta normale e quella in grassetto in grassetto", x or e)

# quello che non si puo' perdere
FOTO = "<w:r><w:drawing><wp:inline/></w:drawing></w:r>"
for che, dentro in (("una foto", FOTO), ("un'equazione", "<m:oMath><m:r><m:t>x</m:t></m:r></m:oMath>"), ("una casella di testo", "<w:r><w:pict><w:txbxContent><w:p><w:r><w:t>dentro</w:t></w:r></w:p></w:txbxContent></w:pict></w:r>"), ("un salto di pagina", '<w:r><w:br w:type="page"/></w:r>')):
    d = grezzo(pp(g("prima")), pp(g("Ines Verdolini") + dentro), pp(g("Via Roma 4")), pp(g("fine")))
    x, e = gira(d, "Ines Verdolini\nVia Roma 4", "")
    ver(not x and che in e and "Ines Verdolini" in e and "togli" in e.lower(), f"{che} in una riga che se ne va: non cambia niente, e dice che cosa e come fare", e or x)
    x, e = gira(d, "Ines Verdolini\nVia Roma 4", "Ines Verdolini\nTelefono 333\nVia Roma 4")
    ver(dentro in x and scritte(x)[2].strip() == "Telefono 333", f"{che} in una riga che resta: resta anche lei", e or x)
x, e = gira(grezzo(pp(g("Uno") + '<w:r><w:footnoteReference w:id="2"/></w:r>'), pp(g("Due")), pp(g("fine"))), "Uno\nDue", "Tre quattro cinque\nDue\nAltro ancora")
ver(not x and "una nota" in e, "una nota non sparisce cambiando le parole intorno", e or x)
campo = lambda t: f'<w:r><w:fldChar w:fldCharType="{t}"/></w:r>'  # noqa: E731
indice = grezzo(pp(campo("begin") + "<w:r><w:instrText>TOC</w:instrText></w:r>" + campo("separate") + g("Uno 1")), pp(g("Due 2")), pp(g("Tre 3")), pp(campo("end")), pp(g("fine")))
x, e = gira(indice, "Uno 1\nDue 2", "")
ver(not x and "indice" in e, "un indice non resta senza il suo inizio", e or x)
for che, dentro in (("un'equazione", pp("<m:oMath><m:r><m:t/></m:r></m:oMath>")), ("una nota", pp('<w:r><w:footnoteReference w:id="2"/></w:r>')), ("una linea", pp("", '<w:pBdr><w:bottom w:val="single"/></w:pBdr>')), ("un segnalibro", '<w:p><w:bookmarkStart w:id="4" w:name="qui"/></w:p>'),
                    ("parole tolte in revisione", pp('<w:del w:id="3"><w:r><w:delText>via</w:delText></w:r></w:del>')), ("un salto di pagina", pp("", "<w:pageBreakBefore/>")), ("la fine dell'indice", pp(campo("end")))):
    x, e = gira(grezzo(pp(g("prima")), "<w:p/>", pp(g("Uno")), pp(g("Due")), dentro, pp(g("dopo"))), "Uno\nDue", "")
    ver(dentro in x and "Uno" not in x, f"la riga che sembra vuota dopo il blocco, ma ha {che}, resta", e or x)
x, e = gira(grezzo(pp(g("prima")), "<w:p/>", pp(g("Uno")), pp(g("Due")), "<w:p/>", pp(g("dopo"))), "Uno\nDue", "")
ver(x.count("<w:p/>") == 1, "e di due vuote davvero ne resta una", e or x)
T = "<w:tbl><w:tr><w:tc><w:p/></w:tc></w:tr></w:tbl>"
x, e = gira(grezzo(T, pp(g("Uno")), pp(g("Due")), T), "Uno\nDue", "")
ver(f"{T}{T}" not in x and x.count("<w:tbl>") == 2, "due tabelle non si attaccano diventando una", e or x)

# elenchi, voci, titoli: la riga nuova prende l'aspetto che le tocca li'
E = "List Bullet"
spesa = stili_di(("Normal", "Spesa:"), (E, "pane"), (E, "latte"), (E, "uova"), ("Normal", "Cordiali saluti"))
for cerca, nuovo, che in (("uova", "burro\nsale\nuova", "due prima dell'ultima"), ("uova", "uova\nburro\nsale", "due in fondo"), ("pane\nlatte\nuova", "burro\nsale\npane\nlatte\nuova", "due in cima"), ("pane", "- pane\n- burro\n- sale", "col trattino")):
    r = N.piu_righe(spesa, "x.docx", cerca, nuovo)
    v = di_stile(r[0]) if r else []
    ver(len(v) == 7 and all(s == E for s, _t in v[1:-1]) and v[0][0] == v[-1][0] == "Normal" and not any(t.startswith("-") for _s, t in v), f"in un elenco puntato: {che}", v)
r = N.piu_righe(stili_di(("Normal", "Spesa:"), (E, "pane"), (E, "latte")), "x.docx", "latte", "burro\nsale\nlatte")
ver(r and [s for s, _t in di_stile(r[0])] == ["Normal", E, E, E, E], "e in un elenco che chiude il documento", r and di_stile(r[0]))
r = N.piu_righe(stili_di((E, "pane"), ("Normal", ""), (E, "latte"), ("Normal", ""), (E, "uova"), ("Normal", "fine")), "x.docx", "pane", "burro\npane")
ver(r and di_stile(r[0])[:3] == [(E, "burro"), ("Normal", ""), (E, "pane")], "la riga vuota nuova non ha il pallino", r and di_stile(r[0]))


def forme(x: str) -> str:
    return "".join("b" if "<w:b/>" in p else "i" if "<w:i/>" in p else "n" for p in x.split("<w:body>")[-1].split("</w:p>")[:-1])


def voci(*quali) -> bytes:
    return grezzo(pp(g("Testa")), *(pp(g(t, c)) for v in quali for t, c in zip(v, ("<w:b/>", "", "<w:i/>"))), pp(g("Coda")))


ALTRE = [("Novembre 2026 - in corso", "Aiuto cuoco, Mensa del porto", "Primi piatti e pulizia."), ("2015 - 2017", "Barista al chiosco della stazione", "Caffè, cornetti e cassa."), ("Estate 2011", "Bagnino, Lido Azzurro, Gaeta", "Sorveglianza e primo soccorso.")]
for vecchie, nuove, atteso, che in (
        (LAVORI[:1], [*LAVORI[0], "Banco del pesce, festivi.", "Turni di notte a rotazione."], "bniii", "due righe in piu' in fondo alla voce"),
        (LAVORI[:1], [*LAVORI[0][:2], "Inventario di fine anno.", "Banco del pesce, festivi.", "Uso del muletto."], "bniii", "la descrizione in tre righe"),
        (LAVORI[:1], [*ALTRE[0], *ALTRE[1]], "bnibni", "una voce che diventa due tutte nuove"),
        (LAVORI[:2], [*ALTRE[2]], "bni", "due voci che diventano una tutta nuova"),
        (LAVORI[:2], [*ALTRE[0], *LAVORI[0], *ALTRE[1]], "bnibnibni", "una se ne va, e ne arrivano due")):
    x, e = gira(voci(*vecchie, LAVORI[2]), "\n".join(t for v in vecchie for t in v), "\n".join(nuove))
    ver(forme(x) == f"n{atteso}bnin", f"periodo, mestiere e descrizione: {che}", forme(x) or e)
d = Document()
d.add_heading("Esperienze", 1)
for quando, che, come in LAVORI[:2]:
    d.add_heading(che, 2)
    d.add_paragraph(quando)
    d.add_paragraph(come)
r = N.piu_righe(salva(d), "x.docx", "\n".join((LAVORI[0][1], LAVORI[0][0])), "\n".join((ALTRE[0][1], ALTRE[0][0], ALTRE[0][2], LAVORI[0][1], LAVORI[0][0])))
ver(r and [s for s, _t in di_stile(r[0])] == ["Heading 1", *["Heading 2", "Normal", "Normal"] * 3], "un curriculum coi titoli: il lavoro nuovo ha il suo titolo", r and di_stile(r[0]))
B = "<w:b/>"
x, e = gira(grezzo(pp(g("Mansioni svolte:", B) + g(" cassa")), pp(g("Ditta:", B) + g(" Ferramenta Ponte")), pp(g("fine"))), "Mansioni svolte: cassa", "Mansioni svolte: cassa\nOrario: part time\nTutti i sabati")
ver(pp(g("Orario:", B) + g(" part time")) in x and pp(g("Tutti i sabati")) in x, "«**Mansioni:** cassa»: solo l'etichetta e' in grassetto, anche nelle righe nuove", x or e)

# le parole com'erano nel file
x, e = gira(grezzo(pp(g("Nome") + "<w:r><w:tab/></w:r>" + g("Ines")), pp(g("Citta'") + "<w:r><w:tab/></w:r>" + g("Latina")), pp(g("fine"))), "Nome Ines\nCitta' Latina", "Nome Ines\nEta'\t41\nCitta' Cori")
ver([t.strip() for t in scritte(x)][:3] == ["Nome\tInes", "Eta'\t41", "Citta'\tCori"], "le tabulazioni restano, nelle righe cambiate e in quelle nuove", scritte(x) if x else e)
x, e = gira(grezzo(pp(g("L’azienda dell’Orto")), pp(g("Cassa  e bar")), pp(g("Via Po"))), "L'azienda dell'Orto\nCassa e bar", "L'azienda dell'Orto\nTurni\nCassa e bar")
ver(scritte(x)[:3] == ["L’azienda dell’Orto", "Turni", "Cassa  e bar"], "l'apostrofo curvo del file si trova anche scritto dritto, e resta curvo", scritte(x) if x else e)
x, e = gira(grezzo(pp(g("CASSA E MAGAZZINO")), pp(g("Turni")), pp(g("Via Po"))), "Cassa e magazzino\nTurni", "Cassa e magazzino\nTurni\nFestivi")
ver(scritte(x)[:3] == ["CASSA E MAGAZZINO", "Turni", "Festivi"], "e anche le maiuscole del file", scritte(x) if x else e)

# la fine di una sezione
SEZ = '<w:sectPr><w:pgSz w:w="11900"/></w:sectPr>'
x, e = gira(grezzo(pp(g("Distinti saluti")), pp(g("Ugo Neri"), SEZ), pp(g("ALLEGATO A"))), "Distinti saluti\nUgo Neri", "Distinti saluti\nUgo Neri\nTel. 333 5550102")
ver(x.count(SEZ) == 1 and x.index("Ugo Neri") < x.index(SEZ) < x.index("Tel. 333") < x.index("ALLEGATO"), "una riga dopo l'ultima della sezione resta in quella sezione, e non in quella dopo", x or e)

# LibreOffice: il salto di pagina e' di quella riga sola, e i titoli restano titoli
def odt_con(stili: str, corpo: str) -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("mimetype", "application/vnd.oasis.opendocument.text")
        z.writestr("content.xml", '<?xml version="1.0" encoding="UTF-8"?><office:document-content xmlns:office="o" xmlns:text="t" xmlns:style="s" xmlns:fo="f" xmlns:xlink="l"><office:automatic-styles>' + stili + "</office:automatic-styles><office:body><office:text>" + corpo + "</office:text></office:body></office:document-content>")
    return b.getvalue()


riga_ = lambda s, t: f'<text:p text:style-name="{s}">{t}</text:p>'  # noqa: E731
for che, salto in (("il salto di pagina", '<style:style style:name="P9" style:family="paragraph" style:parent-style-name="Standard"><style:paragraph-properties fo:break-before="page" fo:margin-left="1cm"/></style:style>'),
                   ("la pagina sua", '<style:style style:name="P9" style:family="paragraph" style:parent-style-name="Standard" style:master-page-name="Prima"><style:paragraph-properties fo:margin-left="1cm"/></style:style>')):
    x, e = gira(odt_con(salto, riga_("Standard", "prima") + riga_("P9", "2024 - 2026") + riga_("Standard", "Commessa") + riga_("Standard", "fine")), "2024 - 2026\nCommessa", "2024 - 2026\nCommessa\n2021 - 2023\nAutista", "x.odt")
    ver(x.count('text:style-name="P9"') == 1 and riga_("P9", "2024 - 2026") in x and "2021 - 2023" in x, f"LibreOffice: {che} non si copia nelle righe nuove", x or e)
x, e = gira(odt_con("", "".join(riga_("Standard", f'<text:a xlink:href="https://{k}.example">{t}</text:a>') for k, t in (("a", "Ricette di Ines"), ("b", "Officina Bruno"))) + riga_("Standard", "fine")), "Ricette di Ines\nOfficina Bruno", "Officina Bruno\nRicette di Ines", "x.odt")
ver('https://b.example">Officina' in x and 'https://a.example">Ricette' in x, "LibreOffice: i collegamenti vanno con la loro riga", x or e)
x, e = gira(odt_con("", '<text:h text:style-name="H1" text:outline-level="1">Uno</text:h>' + riga_("Standard", "testo uno, lungo") + '<text:h text:style-name="H1" text:outline-level="1">Due</text:h>' + riga_("Standard", "testo due, lungo")), "Uno\ntesto uno, lungo", "Zero\ntesto zero, lungo\nUno\ntesto uno, lungo", "x.odt")
ver('<text:h text:style-name="H1" text:outline-level="1">Zero</text:h>' in x, "LibreOffice: un capitolo nuovo ha un titolo vero", x or e)

# a caso, 400 documenti: una riga rimasta uguale non cambia di una virgola, collegamento e colore compresi
caso, male, giri = random.Random(11), [], 0
PAROLE = "cassa magazzino banco cucina turni Latina Cori Gaeta 2024 oggi maggio Commessa Autista patente corso mensa consegne pomeriggio".split()
frase = lambda: " ".join(caso.choice(PAROLE) for _ in range(caso.randint(2, 6)))  # noqa: E731
for _ in range(400):
    rr = list(dict.fromkeys(frase() for _ in range(9)))
    corpo = [pp(f'<w:hyperlink w:anchor="a{k}">{g(t)}</w:hyperlink>' if caso.random() < 0.25 else g(t, f'{B if caso.random() < 0.4 else ""}<w:color w:val="{k + 1:02X}0000"/>')) for k, t in enumerate(rr)]
    da, quante = caso.randint(0, 5), caso.randint(2, 3)
    vecchie = rr[da:da + quante]
    nuove = [r for r in vecchie if caso.random() < 0.75]
    caso.shuffle(nuove)
    for _ in range(caso.randint(0, 3)):
        nuove.insert(caso.randint(0, len(nuove)), frase())
    nuove = list(dict.fromkeys(r for r in nuove if r in vecchie or r not in rr))
    if nuove == vecchie:
        continue
    x, e = gira(grezzo(*corpo), "\n".join(vecchie), "\n".join(nuove))
    if not x and "collegamento" in e:   # tolta una riga col collegamento mentre le altre cambiano: lo dice, e va bene
        continue
    giri += 1
    male += [(vecchie, nuove, r) for r in (*rr[:da], *(r for r in nuove if r in vecchie), *rr[da + quante:]) if corpo[rr.index(r)] not in x]
ver(giri > 200 and not male, f"a caso: in {giri} documenti le righe uguali restano uguali", (len(male), male[:2]))

# chi resta accanto a una riga tolta: solo i pezzi della stessa voce
accanto = lambda b, r, nome="x.docx": file_pc._chi_resta_accanto(b, nome, r)  # noqa: E731
ver("Marzo 2018" in accanto(curriculum(), LAVORI[2][1]) and "Due cani" in accanto(curriculum(), LAVORI[2][1]), "tolto il mestiere, dice del periodo e della descrizione")
for stile in ("List Bullet", "List Number"):
    ver(not accanto(stili_di((stile, "pane"), (stile, "latte"), (stile, "uova")), "latte"), f"una voce di un elenco vero ({stile}): non dice niente", accanto(stili_di((stile, "pane"), (stile, "latte"), (stile, "uova")), "latte"))
ver(not accanto(stili_di(("Heading 1", "Hobby"), ("Normal", "Pesca e lettura."), ("Heading 1", "Lingue")), "Pesca e lettura."), "la riga sola fra due titoli: non dice niente")
d = Document()
d.add_paragraph("Prezzi validi fino a maggio, salvo esaurimento scorte.")
d.add_table(1, 2).cell(0, 0).text = "Pane"
ver(not accanto(salva(d), "Prezzi validi fino a maggio, salvo esaurimento scorte."), "la riga sopra a una tabella: non dice niente")
ver(not accanto("pane\nlatte\nuova\nburro\n".encode(), "latte", "spesa.txt"), "un elenco senza segni in un testo: non dice niente")
ver("2018 - 2020" in accanto("Lavori\n\n2018 - 2020\nDog sitter, famiglia privata\nDue cani, tutti i pomeriggi.\n".encode(), "Dog sitter, famiglia privata", "cv.txt"), "ma in un testo il periodo rimasto da solo si dice")

# una parola precisa, e una parola qualunque
ver(all(map(file_pc._e_una_sigla, ("haccp", "ISEE", "730", "f24", "IMU", "cud", "dvr"))), "le sigle sono parole precise")
ver(not any(map(file_pc._e_una_sigla, ("luce", "casa", "cane", "mutuo", "auto", "colore", "di", "2026", "contratto affitto"))), "«luce», «casa», «mutuo» no: chi cerca la luce vuole anche la bolletta dell'energia elettrica", [w for w in ("luce", "casa", "cane", "mutuo", "auto", "colore", "di", "2026") if file_pc._e_una_sigla(w)])
r = gira(grezzo(pp(g("Uno")), pp(g("Due")), pp(g("fine"))), "Uno\nDue", "Uno\nDue")
ver(not r[0] and "gia'" in r[1], "le stesse righe di prima: dice che e' gia' cosi'", r)

# ---- un giro intero con Jack: le righe insieme, e quella tolta da sola
(DOC / "cv di Ines.docx").write_bytes(curriculum())
r, volte = jack("nel cv di Ines metti per primo che da novembre 2026 fa l'aiuto cuoco alla mensa del porto, il lavoro di prima è finito a ottobre 2026",
                [("pc_file_cambia", {"azione": "cambia_testo", "file": "Documenti/cv di Ines.docx", "cerca": "\n".join(LAVORI[0]), "testo": "Novembre 2026 - in corso\nAiuto cuoco, Mensa del porto\nPrimi piatti.\n\nGennaio 2024 - ottobre 2026\n" + "\n".join(LAVORI[0][1:])})], "Fatto.")
ver([x for x in righe((DOC / "cv di Ines.docx").read_bytes()) if x][3:8] == ["Novembre 2026 - in corso", "Aiuto cuoco, Mensa del porto", "Primi piatti.", "Gennaio 2024 - ottobre 2026", LAVORI[0][1]], "Jack cambia tre righe in una volta", righe((DOC / "cv di Ines.docx").read_bytes()))
(DOC / "cv due.docx").write_bytes(curriculum())
r, volte = jack("nel cv due togli il dog sitter", [("pc_file_cambia", {"azione": "cambia_testo", "file": "Documenti/cv due.docx", "cerca": "Dog sitter, famiglia privata", "testo": "", "togli": True})], "Tolto.")
tutto = "\n".join(str(m.get("content")) for v in volte for m in v)
ver("attaccate a quella riga ci sono ancora: «Marzo 2018 - dicembre 2020» e «Due cani, tutti i pomeriggi.»" in tutto, "tolta una riga su tre, dice che le altre due sono ancora li'", tutto[-900:])
(DOC / "spesa due.txt").write_text("Da comprare:\n- pane\n- latte\n- uova\n", encoding="utf-8")
r, volte = jack("togli il latte dalla spesa due", [("pc_file_cambia", {"azione": "cambia_testo", "file": "Documenti/spesa due.txt", "cerca": "- latte", "testo": "", "togli": True})], "Tolto.")
ver("attaccat" not in "\n".join(str(m.get("content")) for v in volte for m in v if m.get("role") == "tool"), "in un elenco non dice niente")
fine()
