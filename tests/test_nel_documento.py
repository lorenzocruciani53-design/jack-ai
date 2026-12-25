"""Righe nuove dentro a un documento che c'e' gia' (app/nel_documento.py): al posto giusto, con l'aspetto di quelle accanto, e tutto il resto com'era."""
import io, pathlib, re, sys, zipfile
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RADICE)]
from docx import Document  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.shared import Pt, RGBColor  # noqa: E402
from app import nel_documento as N, ufficio  # noqa: E402

ok = True


def ver(cond, nome, extra=""):
    global ok
    ok = ok and bool(cond)
    print(("OK  " if cond else "FAIL") + " " + nome + ("" if cond else f"  {str(extra)[:500]}"))


def salva(d) -> bytes:
    b = io.BytesIO()
    d.save(b)
    return b.getvalue()


def righe(b: bytes) -> list[str]:
    return [p.text for p in Document(io.BytesIO(b)).paragraphs]


def non_ci_riesce(*a, **k) -> str:
    try:
        N.aggiungi(*a, **k)
        return ""
    except N.Errore as exc:
        return str(exc)


def altri_pezzi_uguali(prima: bytes, dopo: bytes, pezzo="word/document.xml") -> bool:
    a, b = zipfile.ZipFile(io.BytesIO(prima)), zipfile.ZipFile(io.BytesIO(dopo))
    return a.namelist() == b.namelist() and all(a.read(n) == b.read(n) for n in a.namelist() if n != pezzo)


# ---- un verbale: titolo, paragrafi col loro carattere, un elenco puntato, uno numerato
d = Document()
d.add_heading("Verbale del 3 dicembre", 0)
p = d.add_paragraph()
r = p.add_run("Presenti: Marta Verdolini e Piero Serra.")
r.font.name, r.font.size, r.font.color.rgb = "Georgia", Pt(13), RGBColor(0x11, 0x22, 0x88)
d.add_heading("Da comprare", 1)
for t in ("sedie", "lampada"):
    d.add_paragraph(t, style="List Bullet")
d.add_heading("Decisioni", 1)
for t in ("si rifà il tetto", "si cambia la caldaia"):
    d.add_paragraph(t, style="List Number")
p = d.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
r = p.add_run("La riunione è cominciata alle 17.")
r.font.name, r.font.size, r.italic = "Georgia", Pt(12), True
verbale = salva(d)

b, detto = N.aggiungi(verbale, "verbale.docx", "La riunione è finita alle 18:30.")
ver(righe(b)[-1] == "La riunione è finita alle 18:30." and righe(b)[:-1] == righe(verbale), "in fondo al Word: una riga in piu', e le altre com'erano", righe(b))
u = Document(io.BytesIO(b)).paragraphs[-1]
ver(u.runs[0].font.name == "Georgia" and u.runs[0].font.size == Pt(12) and u.runs[0].italic and u.alignment == WD_ALIGN_PARAGRAPH.JUSTIFY, "con lo stesso carattere, grandezza e allineamento di quella sopra", (u.runs[0].font.name, u.alignment))
ver(altri_pezzi_uguali(verbale, b), "gli altri pezzi del file sono identici")
ver(detto["vicino"].startswith("La riunione") and detto["aggiunte"] == ["La riunione è finita alle 18:30."], "e dice dopo che cosa l'ha messa", detto)

b, _d = N.aggiungi(verbale, "verbale.docx", "- tappeto", dopo="Da comprare")
testi = Document(io.BytesIO(b)).paragraphs
ver([p.text for p in testi][3:6] == ["sedie", "lampada", "tappeto"] and testi[5].style.name == "List Bullet", "«sotto Da comprare aggiungi il tappeto»: in fondo a quell'elenco, col suo punto e senza trattino doppio", righe(b))
b, _d = N.aggiungi(verbale, "verbale.docx", "si dipinge la scala", dopo="si cambia la caldaia")
testi = Document(io.BytesIO(b)).paragraphs
i = righe(b).index("si dipinge la scala")
ver(testi[i].style.name == "List Number" and righe(b)[i - 1] == "si cambia la caldaia", "dopo una voce numerata: numerata anche lei")
b, _d = N.aggiungi(verbale, "verbale.docx", "tavolo", dopo="sedie")
ver(righe(b)[3:6] == ["sedie", "tavolo", "lampada"], "dopo una riga precisa: subito dopo quella", righe(b))
b, _d = N.aggiungi(verbale, "verbale.docx", "## Prossima riunione\nIl 20 gennaio alle **17**.")
testi = Document(io.BytesIO(b)).paragraphs
ver(testi[-2].text == "Prossima riunione" and testi[-2].style.name.startswith("Heading") and testi[-1].text == "Il 20 gennaio alle 17." and testi[-1].runs[0].italic, "un titolo e un paragrafo nuovi: il titolo con lo stile dei titoli, senza i segni # e **",
    [(p.text, p.style.name) for p in testi[-2:]])
b, _d = N.aggiungi(verbale, "verbale.docx", "Bozza da rileggere", inizio=True)
testi = Document(io.BytesIO(b)).paragraphs
ver(testi[0].text == "Bozza da rileggere" and testi[1].text == "Verbale del 3 dicembre" and testi[0].style.name == "Normal", "in cima: prima del titolo, e non scritta come un titolo", [(p.text, p.style.name) for p in testi[:2]])
no = non_ci_riesce(verbale, "verbale.docx", "x", dopo="il giardino pensile")
ver(no.startswith("NON C'E'"), "parole che non ci sono: lo dice", no)
d = Document()
for t in ("Ore 10: riunione", "pausa", "Ore 12: riunione"):
    d.add_paragraph(t)
no = non_ci_riesce(salva(d), "a.docx", "x", dopo="riunione")
ver("in 2 righe" in no and "Ore 10" in no and "Ore 12" in no, "due righe con le stesse parole: chiede quale", no)

# ---- righe vuote fra un paragrafo e l'altro, trattini e numeri scritti a mano
d = Document()
for t in ("Gentile Signora,", "", "le scrivo per la caldaia.", "", "Cordiali saluti"):
    d.add_paragraph(t)
b, _d = N.aggiungi(salva(d), "lettera.docx", "P.S. Il tecnico viene lunedì.")
ver(righe(b)[-3:] == ["Cordiali saluti", "", "P.S. Il tecnico viene lunedì."], "chi lascia una riga vuota fra i paragrafi la trova anche prima di quello nuovo", righe(b))
d = Document()
for t in ("Spesa", "- latte", "- pane"):
    d.add_paragraph(t)
ver(righe(N.aggiungi(salva(d), "spesa.docx", "uova")[0])[-1] == "- uova", "«- latte» scritto a mano: anche quello nuovo ha il trattino")
d = Document()
for t in ("1. Farina", "2. Zucchero"):
    d.add_paragraph(t)
ver(righe(N.aggiungi(salva(d), "a.docx", "Lievito\nSale")[0])[-2:] == ["3. Lievito", "4. Sale"], "i numeri scritti a mano continuano")

# ---- una tabella coi bordi, il totale scritto a mano e una firma sotto
d = Document()
d.add_paragraph("Spese di dicembre")
t = d.add_table(rows=0, cols=3, style="Light Grid Accent 1")
for v in (("Data", "Negozio", "Importo"), ("03/12", "Ferramenta Bassi", "12,50 €"), ("09/12", "Vivaio", "7,00 €"), ("Totale", "", "19,50 €")):
    for c, x in zip(t.add_row().cells, v):
        c.text = x
        c.paragraphs[0].runs[0].font.size = Pt(9)
d.add_paragraph("Marta Verdolini")
spese = salva(d)
b, detto = N.aggiungi(spese, "spese.docx", "20/12; Farmacia; 30,25 €")
tab = [[c.text for c in r.cells] for r in Document(io.BytesIO(b)).tables[0].rows]
ver(tab[-2] == ["20/12", "Farmacia", "30,25 €"] and tab[-1][0] == "Totale" and len(tab) == 5, "una riga di tabella: prima del totale, anche se sotto la tabella c'e' la firma", tab)
ver(tab[-1][2] == "49,75 €" and detto["totale"][1:] == ("19,50", "49,75"), "e il totale scritto a mano si rifa'", (tab[-1], detto["totale"]))
ver(Document(io.BytesIO(b)).tables[0].rows[3].cells[1].paragraphs[0].runs[0].font.size == Pt(9), "le caselle nuove hanno il carattere delle altre")
ver(righe(b) == righe(spese) and altri_pezzi_uguali(spese, b), "il resto e' com'era")
b, detto = N.aggiungi(spese, "spese.docx", "| 05/12 | Edicola | 2,00 € |", dopo="Ferramenta Bassi")
tab = [[c.text for c in r.cells] for r in Document(io.BytesIO(b)).tables[0].rows]
ver(tab[2] == ["05/12", "Edicola", "2,00 €"], "dopo una riga della tabella", tab)
no = non_ci_riesce(spese, "spese.docx", "a; b; c; d", dopo="Vivaio")
ver("3 colonne" in no and "Data | Negozio | Importo" in no, "troppi valori: dice le colonne", no)
no = non_ci_riesce(spese, "spese.docx", "Farmacia", dopo="Vivaio")
ver("c'e' una tabella" in no and "separati da «;»" in no, "un testo senza caselle in mezzo a una tabella: dice come si scrive", no)
d = Document(io.BytesIO(spese))
d.tables[0].rows[-1].cells[2].text = "100 €"
b, detto = N.aggiungi(salva(d), "spese.docx", "20/12; Farmacia; 30,25 €")
ver(detto["totale"] is None and detto["a_mano"], "un totale che non era la somma non si tocca, e lo si dice", detto)
d = Document()
t = d.add_table(rows=2, cols=2)
for c, x in zip([*t.rows[0].cells, *t.rows[1].cells], ("Nome", "Telefono", "Anna", "333")):
    c.text = x
b, _d = N.aggiungi(salva(d), "rubrica.docx", "Nota: chiamare dopo le 18")
ver(righe(b)[-1] == "Nota: chiamare dopo le 18" and len(Document(io.BytesIO(b)).tables[0].rows) == 2, "una frase dopo una tabella resta una frase", righe(b))

# ---- quello che non si puo' fare
ver("doc" in non_ci_riesce(b"\xd0\xcf\x11\xe0", "vecchio.doc", "x"), "il Word di una volta: si dice")
ver("rovinato" in non_ci_riesce(b"non sono uno zip", "a.docx", "x"), "un file rovinato")
def con(dati, nome, contenuto):
    a, fuori = zipfile.ZipFile(io.BytesIO(dati)), io.BytesIO()
    with zipfile.ZipFile(fuori, "w") as w:
        for v in a.infolist():
            w.writestr(v, contenuto(a.read(v)) if v.filename == nome else a.read(v))
        if nome not in a.namelist():
            w.writestr(nome, contenuto(b""))
    return fuori.getvalue()
ver("firma digitale" in non_ci_riesce(con(verbale, "_xmlsignatures/sig1.xml", lambda _b: b"<x/>"), "a.docx", "x"), "un documento firmato non si tocca")
ver("protetto" in non_ci_riesce(con(verbale, "word/settings.xml", lambda x: x.replace(b"</w:settings>", b'<w:documentProtection w:edit="readOnly" w:enforcement="1"/></w:settings>')), "a.docx", "x"), "uno protetto nemmeno")
ver("manca" in non_ci_riesce(verbale, "a.docx", "  \n "), "senza testo")

# ---- Word vero: parole spezzate, segnalibri, revisioni, interruzione di sezione nell'ultimo paragrafo, sommario dentro a un controllo
corpo = ('<w:p><w:pPr><w:pStyle w:val="Titolo1"/></w:pPr><w:r><w:t>Relazione</w:t></w:r></w:p>'
         '<w:sdt><w:sdtPr><w:alias w:val="x"/></w:sdtPr><w:sdtContent><w:p><w:r><w:t>Nel riquadro</w:t></w:r></w:p></w:sdtContent></w:sdt>'
         '<w:p w14:paraId="1A2B3C4D" w:rsidR="00AA"><w:pPr><w:spacing w:after="120"/><w:rPr><w:ins w:id="3" w:author="a"/><w:b/></w:rPr><w:sectPr><w:pgSz w:w="11906"/></w:sectPr>'
         '<w:pPrChange w:id="9" w:author="a"><w:pPr><w:jc w:val="center"/></w:pPr></w:pPrChange></w:pPr><w:bookmarkStart w:id="0" w:name="b"/>'
         '<w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">Tot </w:t></w:r><w:r><w:rPr><w:rFonts w:ascii="Verdana"/><w:sz w:val="20"/></w:rPr><w:t>ale delle ore lavorate &amp; pagate</w:t></w:r><w:bookmarkEnd w:id="0"/></w:p>'
         '<w:sectPr><w:pgSz w:w="11906"/></w:sectPr>')
finto = con(verbale, "word/document.xml", lambda _x: ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
            'xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml"><w:body>' + corpo + "</w:body></w:document>").encode())
b, _d = N.aggiungi(finto, "a.docx", "Ore < 40 & > 10")
x = zipfile.ZipFile(io.BytesIO(b)).read("word/document.xml").decode()
nuovo = x[x.index("Ore &lt; 40") - 400:]
ver("Ore &lt; 40 &amp; &gt; 10" in x and x.count("<w:sectPr>") == 2 and x.count("w14:paraId") == 1 and x.count("<w:pPrChange") == 1, "niente interruzioni di sezione, revisioni e codici copiati nel paragrafo nuovo", nuovo)
ver('<w:p><w:pPr><w:spacing w:after="120"/></w:pPr><w:r><w:rPr><w:rFonts w:ascii="Verdana"/><w:sz w:val="20"/></w:rPr><w:t xml:space="preserve">Ore' in x, "ma lo spazio e il carattere si'", nuovo)
b, _d = N.aggiungi(finto, "a.docx", "Prima frase", dopo="Relazione")
ver([r for r in ufficio.testo_word(io.BytesIO(b), 9000)[0].split("\n") if r][:2] == ["Relazione", "Prima frase"], "sotto un titolo")

# ---- LibreOffice
def odt(corpo: str) -> bytes:
    fuori = io.BytesIO()
    with zipfile.ZipFile(fuori, "w") as w:
        w.writestr("mimetype", "application/vnd.oasis.opendocument.text")
        w.writestr("content.xml", '<?xml version="1.0" encoding="UTF-8"?><office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
                   'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0"><office:body><office:text text:use-soft-page-breaks="true">' + corpo + "</office:text></office:body></office:document-content>")
        w.writestr("META-INF/manifest.xml", "<m/>")
    return fuori.getvalue()
testo_odt = odt('<text:sequence-decls><text:sequence-decl text:name="Illustration"/></text:sequence-decls><text:h text:style-name="H1" text:outline-level="1">Lista</text:h>'
                '<text:list text:style-name="L1"><text:list-item><text:p text:style-name="P2">latte</text:p></text:list-item><text:list-item><text:p text:style-name="P2">pane</text:p></text:list-item></text:list>'
                '<table:table table:name="T"><table:table-column table:number-columns-repeated="2"/><table:table-header-rows><table:table-row><table:table-cell><text:p>Nome</text:p></table:table-cell><table:table-cell><text:p>Ore</text:p></table:table-cell></table:table-row></table:table-header-rows>'
                '<table:table-row table:style-name="R1"><table:table-cell table:style-name="C1" office:value-type="float" office:value="3"><text:p text:style-name="P7">Anna</text:p></table:table-cell><table:table-cell><text:p text:style-name="P8">3</text:p></table:table-cell></table:table-row></table:table>'
                '<text:p text:style-name="P5"><text:span text:style-name="T1">Tutto qui.</text:span></text:p>')
def x_di(b):
    return zipfile.ZipFile(io.BytesIO(b)).read("content.xml").decode()
b, _d = N.aggiungi(testo_odt, "lista.odt", "Fine della lista")
ver('Tutto qui.</text:span></text:p><text:p text:style-name="P5"><text:span text:style-name="T1">Fine della lista</text:span></text:p>' in x_di(b), "in fondo, col carattere della riga sopra", x_di(b)[-400:])
b, _d = N.aggiungi(testo_odt, "lista.odt", "- uova", dopo="Lista")
ver('pane</text:p></text:list-item><text:list-item><text:p text:style-name="P2">uova</text:p></text:list-item></text:list>' in x_di(b), "«sotto Lista»: una voce in piu' nell'elenco", x_di(b)[500:900])
b, _d = N.aggiungi(testo_odt, "lista.odt", "Piero; 5", dopo="Anna")
ver('<table:table-row table:style-name="R1"><table:table-cell table:style-name="C1"><text:p text:style-name="P7">Piero</text:p></table:table-cell><table:table-cell><text:p text:style-name="P8">5</text:p>' in x_di(b), "una riga in piu' nella tabella", x_di(b)[900:])

# ---- un file di testo
def nel_testo(t, *a, **k):
    dove, che, _v = N.in_un_testo(t, *a, **k)
    return t[:dove] + che + t[dove:]
ver(nel_testo("Frutta:\r\n- mele\r\n- pere\r\nVerdura:\r\n- zucca\r\n", "uva", "Frutta") == "Frutta:\r\n- mele\r\n- pere\r\n- uva\r\nVerdura:\r\n- zucca\r\n", "«sotto Frutta»: in fondo a quel gruppo, col trattino e gli a capo di Windows")
ver(nel_testo("a\nb", "c", "b") == "a\nb\nc", "dopo l'ultima riga, che non finiva con un a capo")
ver(nel_testo("a\nb\n", "zero", inizio=True) == "zero\na\nb\n", "in cima")
ver(nel_testo("1) uno\n2) due\nfine\n", "tre", "due") == "1) uno\n2) due\n3) tre\nfine\n", "il numero continua", nel_testo("1) uno\n2) due\nfine\n", "tre", "due"))

# ---- LibreOffice scrive anche «<office:text text:use-soft-page-breaks="true">»: 54 documenti veri su 75 non si leggevano (25/12/2026)
def libre(corpo, apre="<office:text>"):
    f = io.BytesIO()
    with zipfile.ZipFile(f, "w") as w:
        w.writestr("mimetype", "application/vnd.oasis.opendocument.text")
        w.writestr("content.xml", '<?xml version="1.0" encoding="UTF-8"?><office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">'
                                  f"<office:body>{apre}{corpo}</office:text></office:body></office:document-content>")
    return f.getvalue()


def dentro(b):
    return re.search(r"<office:text[^>]*>(.*)</office:text>", zipfile.ZipFile(io.BytesIO(b)).read("content.xml").decode(), re.S)[1]


PAR = '<text:p text:style-name="P1">'
for apre in ("<office:text>", '<office:text text:use-soft-page-breaks="true">', '<office:text\n text:global="false" >'):
    ver(dentro(N.aggiungi(libre(PAR + "uno</text:p>", apre), "a.odt", "due")[0]) == PAR + "uno</text:p>" + PAR + "due</text:p>", f"si apre con {apre!r}")
VOCI = ("<text:h>Frutta</text:h><text:list><text:list-item><text:p>mele</text:p><text:list><text:list-item><text:p>rosse</text:p></text:list-item></text:list></text:list-item>"
        "<text:list-item><text:p>pere</text:p><text:list><text:list-item><text:p>mature</text:p></text:list-item></text:list></text:list-item></text:list>").replace("<text:p>", PAR)
b, _d = N.aggiungi(libre(VOCI), "a.odt", "uva", dopo="Frutta")
ver(dentro(b) == VOCI[:-len("</text:list>")] + "<text:list-item>" + PAR + "uva</text:p></text:list-item></text:list>", "in fondo all'elenco, e non dentro alle voci dell'ultima", dentro(b))
ver([N._nudo(t) for t in ("- [x] Latte", "☐ Latte", "3. Latte:", "• Latte")] == ["latte"] * 4, "la casella e il segno davanti non fanno parte del nome", [N._nudo(t) for t in ("- [x] Latte", "☐ Latte", "3. Latte:", "• Latte")])
ver(N._nudo("12. März Zahnarzt") != N._nudo("3. März Zahnarzt"), "in tedesco «12. März» e' una data, non il numero dodici")
ver(nel_testo("a\rb\r", "c", "a") == "a\rc\rb\r" and nel_testo("a\x0cb\nc\n", "d", "c") == "a\x0cb\nc\nd\n", "gli a capo dei Mac di una volta; un salto pagina non e' un a capo", nel_testo("a\rb\r", "c", "a"))

# ---- in fretta anche coi documenti lunghi, e niente testi che bloccano
import time  # noqa: E402
lungo = con(verbale, "word/document.xml", lambda _x: ('<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>' + "".join(
    f"<w:p><w:pPr><w:jc w:val=\"both\"/></w:pPr><w:r><w:rPr><w:sz w:val=\"22\"/></w:rPr><w:t>Paragrafo numero {k} con un po' di parole dentro</w:t></w:r></w:p>" for k in range(12000)) + "<w:sectPr/></w:body></w:document>").encode())
t0 = time.perf_counter()
b, _d = N.aggiungi(lungo, "a.docx", "Fine", dopo="Paragrafo numero 11998 con")
ver(time.perf_counter() - t0 < 12, f"dodicimila paragrafi in {time.perf_counter() - t0:.1f} s")
t0 = time.perf_counter()
for cattivo in ("<" * 40000, "<a " + "b='" * 20000, '<a b="' + "x" * 60000, "<w:p " * 20000, "<!--" * 20000):
    try:
        N._figli(cattivo, 0, len(cattivo))
    except N.Errore:
        pass
ver(time.perf_counter() - t0 < 3, f"un file fatto male non lo blocca ({time.perf_counter() - t0:.2f} s)")

print("\n" + ("TUTTO OK" if ok else "QUALCOSA NON VA"))
sys.exit(0 if ok else 1)
