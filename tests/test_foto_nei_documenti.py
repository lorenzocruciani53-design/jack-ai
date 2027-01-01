"""Le foto vere dentro a un Word o a un PDF: la parte PC (foto_per_documento), il server (foto_nei_documenti) e il disegno (documenti). 2/1/2027."""
import asyncio
import io
import shutil
import time
import zipfile

import docx
import pypdf
from casa_finta import CASA, DOC, SC, fine, jack, pulita, ver
from PIL import Image

from app import documenti, file_pc, foto_nei_documenti as FN

CHIEDE = ("Dipingo acquerelli e a febbraio li espongo in biblioteca. Mi serve il catalogo da stampare, in Word, sul desktop: per ogni quadro la foto, il titolo, le misure e il prezzo. Le foto sono nelle Immagini, cartella acquerelli, "
          "e si chiamano col numero del quadro. Se di qualcuno la foto non c'è, mettilo lo stesso con scritto «foto da fare» e dimmi qual è.")
QUADRI = [("1", "Il molo d'inverno", "30 x 40", 180, (1600, 1200), "navy"), ("2", "Due limoni", "20 x 20", 90, (900, 900), "yellow"), ("4", "Papaveri", "40 x 30", 190, (800, 2400), "red")]


def quadri():
    pulita()
    li = CASA / "Immagini" / "acquerelli"
    shutil.rmtree(li, ignore_errors=True)
    li.mkdir(parents=True, exist_ok=True)
    DOC.mkdir(parents=True, exist_ok=True)
    SC.mkdir(parents=True, exist_ok=True)
    for n, _t, _m, _p, misura, colore in QUADRI:
        Image.new("RGB", misura, colore).save(li / f"{n}.jpg", quality=95)
    return li


(CASA / "Immagini").mkdir(exist_ok=True)
file_pc._VERE["immagini"] = CASA / "Immagini"   # di questa casa finta
li = quadri()
# ---- il PC
e = file_pc.esegui({"azione": "foto_piccole", "file": ["1.jpg", "4.jpg", "8.jpg"], "cartella": "Immagini/acquerelli", "lato": 600})
ver(e["ok"] and [(f["nome"], f["largo"], f["alto"]) for f in e["foto"]] == [("1.jpg", 600, 450), ("4.jpg", 200, 600)] and [m[0] for m in e["mancano"]] == ["8.jpg"] and e["ci_sono"] == ["1.jpg", "2.jpg", "4.jpg"], "piccole, intere, e quella che manca", {k: v if k != "foto" else len(v) for k, v in e.items()})
Image.new("RGBA", (300, 200), (255, 0, 0, 0)).save(li / "logo.png")
e = file_pc.esegui({"azione": "foto_piccole", "file": ["Immagini/acquerelli/logo.png"], "cartella": "Immagini/acquerelli"})
import base64  # noqa: E402
ver(e["foto"] and Image.open(io.BytesIO(base64.b64decode(e["foto"][0]["dati"]))).getpixel((5, 5))[0] > 250 and Image.open(io.BytesIO(base64.b64decode(e["foto"][0]["dati"]))).getpixel((5, 5))[2] > 250, "il fondo trasparente diventa bianco", e)
storta = Image.new("RGB", (400, 200), "green")
ex = Image.Exif()
ex[0x0112] = 6
storta.save(li / "girata.jpg", exif=ex)
e = file_pc.esegui({"azione": "foto_piccole", "file": ["girata.jpg"], "cartella": "Immagini/acquerelli"})
ver((e["foto"][0]["largo"], e["foto"][0]["alto"]) == (200, 400), "dritta come si vede", e["foto"][0]["largo"])
(li / "finta.jpg").write_bytes(b"non sono una foto")
(DOC / "nota.txt").write_text("x", encoding="utf-8")
e = file_pc.esegui({"azione": "foto_piccole", "file": ["finta.jpg", "nota.txt", "../../../../Windows/win.ini"], "cartella": "Immagini/acquerelli"})
ver(e["ok"] and not e["foto"] and len(e["mancano"]) == 3, "una rovinata, un testo e un percorso di sistema: niente", e)
for x in ("logo.png", "girata.jpg", "finta.jpg"):
    (li / x).unlink()


# ---- una richiesta intera
def foto_dentro(p):
    with zipfile.ZipFile(p) as z:
        return sorted(Image.open(io.BytesIO(z.read(n))).size for n in z.namelist() if n.startswith("word/media/"))


TAVOLA = [["Foto", "Titolo", "Misure (cm)", "Prezzo"]] + [[f"[foto: {n}.jpg - {t}]", t, m, f"{p} €"] for n, t, m, p, _q, _c in QUADRI] + [["[foto: 8.jpg]", "Barche a riposo", "35 x 50", "230 €"]]
guarda = ("pc_file_leggi", {"azione": "elenca", "cartella": "Immagini/acquerelli"})
r, volte = jack(CHIEDE, [guarda, ("crea_file", {"formato": "word", "titolo": "Catalogo acquerelli", "tabella": TAVOLA})], "Il catalogo è sul desktop. Di «Barche a riposo» manca la foto.")
fatto = next(iter(SC.glob("*.docx")), None)
ver(bool(fatto), "il Word è sul desktop", [str(x) for x in SC.glob("*")])
ver("[foto: Immagini/acquerelli/1.jpg]" in str(volte), "guardando la cartella l'AI sa come si mettono", str(volte)[-1500:])
if fatto:
    d = docx.Document(str(fatto))
    t = d.tables[0]
    ver(len(d.inline_shapes) == 3 and len(foto_dentro(fatto)) == 3, "tre foto vere", (len(d.inline_shapes), foto_dentro(fatto)))
    ver([bool(row.cells[0]._tc.xpath(".//pic:pic")) for row in t.rows] == [False, True, True, True, False] and t.rows[4].cells[0].text == "foto da fare", "ognuna nella sua riga, e dove manca c'è scritto «foto da fare»", [x.cells[0].text for x in t.rows])
    ver(all(s.width.cm <= 5.2 and s.height.cm <= 6.6 for s in d.inline_shapes) and [round(s.width / s.height, 1) for s in d.inline_shapes] == [1.3, 1.0, 0.3], "intere, non allungate, dentro la colonna", [(s.width.cm, s.height.cm) for s in d.inline_shapes])
    ver("[foto" not in " ".join(c.text for row in t.rows for c in row.cells) and sum(c.width.cm for c in t.rows[1].cells) < 15.5, "nessun segno rimasto")
ver("3 foto vere" in str(volte) and "senza foto «8.jpg»" in str(volte), "e l'AI lo sa", str(volte)[-1700:])

quadri()
senza_dirlo = "Fammi un Word sul desktop col catalogo dei quadri, con le foto che sono in Immagini, cartella acquerelli"
r, volte = jack(senza_dirlo, [guarda, ("crea_file", {"formato": "word", "titolo": "Catalogo", "tabella": TAVOLA}), ("crea_file", {"formato": "word", "titolo": "Catalogo", "tabella": TAVOLA[:-1] + [["foto da fare", "Barche a riposo", "35 x 50", "230 €"]]})], "Fatto. Di «Barche a riposo» la foto non c'è.")
ver("NON CREATO ANCORA: non trovo la foto «8.jpg»" in str(volte) and "1.jpg, 2.jpg, 4.jpg" in str(volte) and len(list(SC.glob("*.docx"))) == 1, "se non ha detto che cosa scrivere, l'AI lo sa prima di fare il file", str(volte)[-1800:])

quadri()
sezioni = [{"titolo": t, "testo": f"[foto: Immagini/acquerelli/{n}.jpg]\nMisure: {m} cm\nPrezzo: {p} €"} for n, t, m, p, _q, _c in QUADRI]
r, volte = jack("Fammi un PDF sul desktop con le foto che sono in Immagini, cartella acquerelli, una scheda per ogni quadro con misure e prezzo", [guarda, ("crea_file", {"formato": "pdf", "titolo": "Catalogo", "sezioni": sezioni})], "Ecco il PDF.")
pdf = next(iter(SC.glob("*.pdf")), None)
ver(bool(pdf), "il PDF è sul desktop")
if pdf:
    letto = pypdf.PdfReader(str(pdf))
    immagini = [im.image.size for p in letto.pages for im in {i.name: i for i in p.images}.values()]
    ver({(1200, 900), (900, 900), (400, 1200)} <= set(immagini), "tre foto nel PDF", immagini)
    ver("[foto" not in "".join(p.extract_text() for p in letto.pages) and "Misure: 20 x 20 cm" in "".join(p.extract_text() for p in letto.pages), "e il testo c'è tutto")

quadri()
r, volte = jack("Scrivi sul desktop catalogo.docx con le foto dei quadri che sono in Immagini, cartella acquerelli", [guarda, ("pc_file_cambia", {"azione": "scrivi", "file": "Desktop/catalogo.docx", "testo": "Il molo\n[foto: 1.jpg]"}), ("crea_file", {"formato": "word", "titolo": "catalogo", "sezioni": [{"titolo": "Il molo", "testo": "[foto: 1.jpg]"}]})], "Ecco il catalogo.")
ver("le foto dentro a un documento le mette crea_file" in str(volte) and [len(foto_dentro(x)) for x in CASA.rglob("catalogo.docx")] == [1], "scritto col comando sbagliato: lo manda a quello giusto", [str(x) for x in CASA.rglob("*.docx")])


# ---- il server da solo
async def _prepara(a, formato="word", pc=None, risponde=None, stato=None):
    async def chiedi(x):
        return risponde(x) if risponde else {"ok": False, "errore": "spento"}
    FN_stato = stato if stato is not None else {}
    fatto = await FN.prepara(FN_stato, a, formato, pc if pc is not None else {"id": "1", "nome": "PC1", "versione": "29"}, chiedi)
    return fatto, documenti.FOTO.get()

prova = lambda *a, **k: asyncio.run(_prepara(*a, **k))  # noqa: E731
CON = {"sezioni": [{"titolo": "A", "testo": "ecco [foto: 1.jpg] qui"}]}
(a, nota, no), f = prova(CON, pc="Nessun PC")
ver("non c'e' un computer collegato" in no and not f, "senza computer: lo dice", no)
(a, nota, no), f = prova(CON, pc={"id": "1", "nome": "PC1", "versione": "28"})
ver("chiudendolo e riaprendolo si aggiorna" in no, "un Jack vecchio sul computer: lo dice", no)
(a, nota, no), f = prova(CON, pc="Nessun PC", stato={"foto_dette": True})
ver(not no and "[foto" not in str(a) and "foto non trovata" in str(a) and "ATTENZIONE" in nota, "la seconda volta passa, senza il segno", (a, nota))
for testo in ("le note [1] e [2]", "vedi la foto a pagina 3", "[foto: nessuna]", "![logo](https://esempio.it/logo.png)", "[NOME DITTA]", "foto: 1.jpg è la più bella", "(foto: Marco Verdolini)"):
    (a, nota, no), f = prova({"sezioni": [{"titolo": "", "testo": testo}]})
    ver(a["sezioni"][0]["testo"] == testo and not nota and not no, f"non tocca: «{testo}»", (a, nota, no))
(a, nota, no), f = prova({"fogli": [{"nome": "x", "righe": [["Foto"], ["1.jpg"]]}]}, formato="excel")
ver(not no and a["fogli"][0]["righe"][1] == ["1.jpg"], "in un Excel il nome resta scritto")
ver(FN.invece(CHIEDE) == "foto da fare" and FN.invece("se manca scrivi «senza immagine» dove la foto non c'è") == "senza immagine" and not FN.invece("le foto sono 11, con scritto il numero"), "che cosa scrivere al suo posto")
(a, nota, no), f = prova({"tabella": [["Quadro", "Foto"], ["Molo", "1.jpg"]]}, risponde=lambda x: {"ok": True, "foto": [{"chiesta": "1.jpg", "dati": base64.b64encode(b"x").decode(), "largo": 10, "alto": 10}], "mancano": []})
ver(a["tabella"][1][1] == "[foto:1]" and list(f) == ["1"], "nella colonna Foto basta il nome", a)
documenti.FOTO.set({})
tante = documenti.crea("word", "x", [{"titolo": "", "testo": "[foto:3] resta com'è"}])[1]
ver("[foto:3]" in docx.Document(io.BytesIO(tante)).paragraphs[1].text, "senza foto il testo non cambia")
buf = io.BytesIO()
Image.new("RGB", (400, 300), "blue").save(buf, "JPEG")
documenti.FOTO.set({str(i): (buf.getvalue(), 400, 300) for i in range(1, 81)})
t0 = time.thread_time()
p = documenti.crea("pdf", "Tante", None, tabella=[["Foto", "Nome"]] + [[f"[foto:{i}]", f"Cosa {i}"] for i in range(1, 81)])[1]
w = documenti.crea("word", "Tante", None, tabella=[["Foto", "Nome"]] + [[f"[foto:{i}]", f"Cosa {i}"] for i in range(1, 81)])[1]
ver(len(pypdf.PdfReader(io.BytesIO(p)).pages) >= 12 and len(docx.Document(io.BytesIO(w)).inline_shapes) == 80 and time.thread_time() - t0 < 8, "ottanta foto", (len(pypdf.PdfReader(io.BytesIO(p)).pages), time.thread_time() - t0))
documenti.FOTO.set({})
t0 = time.thread_time()
for x in ("[foto: ", "![a](", "1.jpg ", "<foto:", "[foto:1.jpg", "- a.jpg — \n"):
    FN._le_foto(x * 20000), FN.invece(x * 2000), FN.viste({}, "elenca", {"testo": "Immagini (C:/x): 0 cartelle, 11 file.\n" + x * 20000}, CHIEDE)
ver(time.thread_time() - t0 < 4, "testi enormi", time.thread_time() - t0)
fine()
