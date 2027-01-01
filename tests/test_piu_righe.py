"""Un blocco di righe intere che diventa un altro, in un Word e in un testo di LibreOffice (nel_documento.piu_righe): ogni riga col suo aspetto, e niente che resta a meta'."""
import io, pathlib, sys, zipfile
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RADICE), str(RADICE / "tests")]
from docx import Document  # noqa: E402
from docx.shared import RGBColor  # noqa: E402
from app import nel_documento as N  # noqa: E402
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
