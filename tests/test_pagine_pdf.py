"""Le pagine di un PDF (dividere, togliere, girare, alleggerire, farne foto), un documento in PDF, e una riga in piu' dentro a un Word: dalla strada vera, in una casa finta (25/12/2026)."""
import io
import os
import pathlib
import sys
import tempfile
import time

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp())
from docx import Document  # noqa: E402
from PIL import Image  # noqa: E402
from pypdf import PdfReader, PdfWriter  # noqa: E402

from app import cestino, file_pc as F, pagine_pdf as P, pc_strumenti  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:700]}"))


BASE = pathlib.Path(tempfile.mkdtemp(prefix="pdf_finti_")).resolve()
MARIO = BASE / "Mario"
CASA = {"desktop": MARIO / "Desktop", "download": MARIO / "Downloads", "documenti": MARIO / "Documents", "immagini": MARIO / "Pictures"}
for d in CASA.values():
    d.mkdir(parents=True)
F.cartelle = lambda: CASA
buttati = []
F._nel_cestino = lambda p: (buttati.append(p.name), p.rename(BASE / f"buttato_{len(buttati)}"))[0]
F.Path.home = pc_strumenti.Path.home = staticmethod(lambda: MARIO)
cestino.WINDOWS, cestino.SU_MAC, cestino._CESTINI = False, False, []   # il Cestino vero di questo computer non si legge
vere = pc_strumenti._di_sistema
pc_strumenti._di_sistema = lambda p: BASE not in p.parents and p != BASE and vere(p)
S, D = CASA["desktop"], CASA["documenti"]


def fai(azione, **a):
    if "dove" in a:
        a["in"] = a.pop("dove")
    return F.esegui({"azione": azione, **a})


def un_pdf(p, larghezze):
    """Ogni pagina larga diversa: dalla larghezza si riconosce quale pagina e'."""
    w = PdfWriter()
    for x in larghezze:
        w.add_blank_page(width=x, height=700)
    w.write(p)
    return p


def larghe(p):
    return [round(float(x.mediabox.width)) for x in PdfReader(p).pages]


contratto = un_pdf(D / "contratto.pdf", [101, 102, 103, 104, 105, 106])
intero = contratto.read_bytes()

# ---- quali pagine
for detto, atteso in (("", [[1], [2], [3], [4], [5], [6]]), ("ogni pagina", [[1], [2], [3], [4], [5], [6]]), ("singole", [[1], [2], [3], [4], [5], [6]]), ("3-5", [[3, 4, 5]]), ("dalla 3 alla 5", [[3, 4, 5]]), ("da 3 a 5", [[3, 4, 5]]),
                      ("pagine 3-5", [[3, 4, 5]]), ("pag. 2", [[2]]), ("2, 6", [[2, 6]]), ("1 e 3", [[1, 3]]), ("1-3; 4-6", [[1, 2, 3], [4, 5, 6]]), ("1-3, 4-6", [[1, 2, 3], [4, 5, 6]]), ("ogni 2", [[1, 2], [3, 4], [5, 6]]),
                      ("ogni 4 pagine", [[1, 2, 3, 4], [5, 6]]), ("ultima", [[6]]), ("l'ultima", [[6]]), ("ultime 2", [[5, 6]]), ("le prime due", [[1, 2]]), ("prima", [[1]]), ("la seconda", [[2]]), ("4-", [[4, 5, 6]]), ("dalla 4 in poi", [[4, 5, 6]]),
                      ("4-fine", [[4, 5, 6]]), ("fino alla 2", [[1, 2]]), ("pari", [[2, 4, 6]]), ("dispari", [[1, 3, 5]]), ("[1, 2]", [[1, 2]]), ("first 3 pages", [[1, 2, 3]]), ("3 to 5", [[3, 4, 5]]), ("1;1", [[1], [1]]), ("6-4", [[6, 5, 4]])):
    try:
        esce = P.pagine_dette(detto, 6)
    except P.Errore as exc:
        esce = str(exc)
    ver(esce == atteso, f"«{detto}» di sei pagine", esce)
for detto in ("9", "3-12", "0", "la pagina con la firma", "0-2", "x" * 5000, "1-" * 3000, "-" * 5000, "1 " * 3000):
    t0 = time.perf_counter()
    try:
        P.pagine_dette(detto, 6)
        ver(False, f"«{detto[:20]}» non si puo' fare")
    except P.Errore as exc:
        ver(time.perf_counter() - t0 < 1 and len(str(exc)) < 400, f"«{detto[:20]}»: lo dice", exc)

# ---- dividere
r = fai("dividi", file=["contratto.pdf"], cartella="Documenti")
cart = D / "contratto (pagine)"
ver(r["ok"] and r["quanti"] == 6 and [larghe(cart / f"contratto - pagina {k}.pdf") for k in range(1, 7)] == [[101], [102], [103], [104], [105], [106]], "«dividi il contratto»: un file per pagina, in una cartella accanto", r)
ver("contratto (pagine)" in r["testo"] and "«contratto - pagina 1.pdf» (1)" in r["testo"] and "originale" in r["testo"] and contratto.read_bytes() == intero, "lo dice, e l'originale e' identico", r["testo"])
r = fai("annulla")
ver(r["ok"] and not cart.exists() and contratto.exists(), "annulla toglie quelli nuovi e la cartella nata per loro", r)
r = fai("dividi", file=["Documenti/contratto.pdf"], pagine="3-5", dove="Desktop")
ver(r["ok"] and larghe(S / "contratto - pagine 3-5.pdf") == [103, 104, 105], "«mandami solo dalla 3 alla 5», sul desktop", r)
r = fai("dividi", file=["Documenti/contratto.pdf"], pagine="ultima", dove="Desktop/firma.pdf")
ver(r["ok"] and larghe(S / "firma.pdf") == [106], "l'ultima, col nome detto", r)
r = fai("dividi", file=["Documenti/contratto.pdf"], pagine="1-2; 3-6", nomi=["parte uno", "parte due.pdf"], dove="Desktop")
ver(r["ok"] and larghe(S / "parte uno.pdf") == [101, 102] and larghe(S / "parte due.pdf") == [103, 104, 105, 106], "in due, coi nomi detti", r)
r = fai("dividi", file=["Documenti/contratto.pdf"], pagine="1-2; 3-6", nomi=["a", "b", "c"])
ver(not r["ok"] and "3" in r["errore"] and "2" in r["errore"], "troppi nomi: lo dice prima di cominciare", r)
r = fai("dividi", file=["Documenti/contratto.pdf"], pagine="2, ultima", togli=True, dove="Desktop")
ver(r["ok"] and [larghe(x) for x in S.glob("contratto (senza*")] == [[101, 103, 104, 105]] and contratto.read_bytes() == intero, "«togli la seconda e l'ultima»: un file nuovo senza, l'originale intero", (r, [x.name for x in S.iterdir()]))
r = fai("dividi", file=["Documenti/contratto.pdf"], pagine="1-6", togli=True)
ver(not r["ok"] and "non resta niente" in r["errore"], "toglierle tutte no", r)
r = fai("dividi", file=["Documenti/contratto.pdf"], togli=True)
ver(not r["ok"] and "quali togliere" in r["errore"], "togliere senza dire quali no", r)
r = fai("dividi", file=["Documenti/contratto.pdf"], gira="90", dove="Desktop")
ver(r["ok"] and [x.rotation for x in PdfReader(S / "contratto (girato).pdf").pages] == [90] * 6, "girato tutto", r)
r = fai("dividi", file=["Documenti/contratto.pdf"], gira="sinistra", pagine="2", dove="Desktop/dritto.pdf")
ver(r["ok"] and [x.rotation for x in PdfReader(S / "dritto.pdf").pages] == [0, 270, 0, 0, 0, 0], "girata una pagina sola: le altre restano, e ci sono tutte", r)
r = fai("dividi", file=["Documenti/contratto.pdf"], gira="45")
ver(not r["ok"] and "90" in r["errore"], "storto di 45 gradi no", r)
r = fai("dividi", file=["Documenti/contratto.pdf"], pagine="9")
ver(not r["ok"] and "6 pagine" in r["errore"], "una pagina che non c'e': dice quante sono", r)
un_pdf(D / "una.pdf", [200])
r = fai("dividi", file=["Documenti/una.pdf"])
ver(not r["ok"] and "una pagina sola" in r["errore"], "un PDF di una pagina non si divide", r)
(D / "finto.pdf").write_bytes(b"%PDF-1.4 niente")
r = fai("dividi", file=["Documenti/finto.pdf"])
ver(not r["ok"] and "rovinato" in r["errore"], "un PDF rovinato: lo dice", r)
chiuso = PdfWriter(clone_from=str(contratto))
chiuso.encrypt("segreta")
chiuso.write(D / "chiuso.pdf")
r = fai("dividi", file=["Documenti/chiuso.pdf"])
ver(not r["ok"] and "password" in r["errore"], "uno con la password: lo dice", r)
(D / "nota.txt").write_text("ciao", "utf-8")
r = fai("dividi", file=["Documenti/nota.txt"])
ver(not r["ok"] and "non e' un PDF" in r["errore"], "un file che non e' un PDF", r)
prima = sorted(x.name for x in D.iterdir())
r = fai("dividi", file=["Documenti/contratto.pdf"], prova=True)
ver(r["ok"] and r["prova"] and sorted(x.name for x in D.iterdir()) == prima, "la prova non fa niente", r)
vero, giri = P.mani_file.sposta, [0]


def si_rompe(a, b):
    giri[0] += 1
    if giri[0] == 4:
        raise OSError(28, "disco pieno")
    return vero(a, b)


P.mani_file.sposta = si_rompe
r = fai("dividi", file=["Documenti/contratto.pdf"])
P.mani_file.sposta = vero
ver(not r["ok"] and sorted(x.name for x in D.iterdir()) == prima, "si riempie il disco a meta': non resta niente, nemmeno la cartella", (r, sorted(x.name for x in D.iterdir())))

# ---- piu' leggero
import random  # noqa: E402
random.seed(7)
grossa = Image.effect_noise((2600, 1900), 60).convert("RGB")
w = PdfWriter()
for k in range(2):
    b = io.BytesIO()
    grossa.rotate(k * 180).save(b, "PDF", resolution=200, quality=95)
    w.append(io.BytesIO(b.getvalue()))
w.write(D / "scansione.pdf")
era = (D / "scansione.pdf").stat().st_size
t0 = time.perf_counter()
r = fai("converti", file=["Documenti/scansione.pdf"], formato="pdf")
leggero = D / "scansione (leggero).pdf"
ver(r["ok"] and leggero.exists() and leggero.stat().st_size < era * 0.6 and len(PdfReader(leggero).pages) == 2 and (D / "scansione.pdf").stat().st_size == era, f"«rimpicciolisci il PDF»: da {era // 1024} a {leggero.stat().st_size // 1024 if leggero.exists() else '?'} KB in {time.perf_counter() - t0:.1f} s", r)
ver(" da " in r["testo"] and "originale" in r["testo"], "dice quanto pesava e quanto pesa", r["testo"])
r = fai("converti", file=["Documenti/scansione.pdf"], peso="0.3", dove="Desktop")
nuovo = S / "scansione (leggero).pdf"
ver(r["ok"] and nuovo.exists() and nuovo.stat().st_size < leggero.stat().st_size and ("piu' di 0.3 MB" in r["testo"]) == (nuovo.stat().st_size > 0.3 * 1024 ** 2), "con un peso massimo: stringe finche' puo', e se non basta lo dice", r)
r = fai("converti", file=["Documenti/contratto.pdf"], formato="pdf")
ver(r["ok"] and r["quanti"] == 0 and "gia' leggero" in r["testo"] and not (D / "contratto (leggero).pdf").exists(), "uno gia' leggero non si rifa'", r)

# ---- le pagine in foto (le disegna il sistema: qui un disegnatore finto, quello vero si prova sui computer)
def disegna(p, dove):
    for k, x in enumerate(larghe(p), 1):
        Image.new("RGB", (x, 700), "white").save(dove / f"{k:05d}.png")
    return sorted(dove.glob("*.png"))


vera, P._disegna = P._disegna, disegna
r = fai("converti", file=["Documenti/contratto.pdf"], formato="jpg")
foto = D / "contratto (immagini)"
ver(r["ok"] and r["quanti"] == 6 and [Image.open(foto / f"contratto - pagina {k}.jpg").size[0] for k in range(1, 7)] == [101, 102, 103, 104, 105, 106], "ogni pagina la sua foto", r)
r = fai("converti", file=["Documenti/una.pdf"], dove="Desktop/pagina.png")
ver(r["ok"] and Image.open(S / "pagina.png").format == "PNG", "una pagina sola, col nome e il tipo detti", r)
P._disegna = lambda p, dove: disegna(p, dove)[:-1]
r = fai("converti", file=["Documenti/contratto.pdf"], formato="png", dove="Desktop/pagine")
ver(not r["ok"] and not (S / "pagine").exists(), "ne manca una: non resta niente", r)
P._disegna = vera

# ---- un documento in PDF (il programma vero si prova sui computer)
d = Document()
d.add_paragraph("Cara Marta,")
d.save(D / "lettera.docx")
P._fai_il_pdf, vero = (lambda p, q: un_pdf(q, [300, 300])), P._fai_il_pdf
r = fai("converti", file=["Documenti/lettera.docx"], formato="pdf")
ver(r["ok"] and larghe(D / "lettera.pdf") == [300, 300] and "2 pagine" in r["testo"], "«mettimi la lettera in PDF»", r)
r = fai("converti", file=["Documenti/lettera.docx"], formato="jpg")
ver(not r["ok"] and "PDF" in r["errore"], "un Word in una foto: prima il PDF", r)
P._fai_il_pdf = vero
P._libreoffice, vero = (lambda: ""), P._libreoffice
P._con_office, office = (lambda p, q: False), P._con_office
r = fai("converti", file=["Documenti/lettera.docx"], formato="pdf", dove="Desktop")
ver(not r["ok"] and "salvalo in PDF" in r["errore"] and not (S / "lettera.pdf").exists(), "senza Office ne' LibreOffice: lo dice, e dice come si fa", r)
P._libreoffice, P._con_office = vero, office
r = fai("converti", file=["Documenti/lettera.docx", "Documenti/contratto.pdf"], formato="pdf")
ver(not r["ok"] and "separate" in r["errore"], "tipi mescolati: in chiamate separate", r)

# ---- una riga in piu' in un Word, dalla stessa strada di «scrivi»
d = Document()
for t in ("Diario di casa", "3 dicembre: venuto l'idraulico."):
    d.add_paragraph(t)
d.save(D / "diario.docx")
com_era = (D / "diario.docx").read_bytes()


def righe(p):
    return [x.text for x in Document(p).paragraphs]


r = fai("scrivi", file=["Documenti/diario.docx"], testo="20 dicembre: cambiata la caldaia.", in_fondo=True)
ver(r["ok"] and righe(D / "diario.docx") == ["Diario di casa", "3 dicembre: venuto l'idraulico.", "20 dicembre: cambiata la caldaia."], "«aggiungi al diario»: una riga in fondo al Word che c'e'", (r, righe(D / "diario.docx")))
ver("20 dicembre" in r["testo"] and "3 dicembre" in r["testo"], "e dice dopo che cosa l'ha messa", r["testo"])
r = fai("scrivi", file=["Documenti/diario.docx"], testo="20 dicembre: cambiata la caldaia.", in_fondo=True)
ver(r["ok"] and r["quanti"] == 0 and len(righe(D / "diario.docx")) == 3, "la stessa chiamata due volte non la mette due volte", r)
r = fai("annulla")
ver(r["ok"] and (D / "diario.docx").read_bytes() == com_era, "annulla lo rimette identico", r)
r = fai("scrivi", file=["diario.docx"], testo="10 dicembre: comprato l'albero.", cerca="venuto l'idraulico")
ver(r["ok"] and righe(D / "diario.docx")[-1].startswith("10 dicembre"), "dopo la riga detta, senza dire la cartella", r)
r = fai("scrivi", file=["diario.docx"], testo="Privato", in_cima=True, in_fondo=True)
ver(r["ok"] and righe(D / "diario.docx")[0] == "Privato", "in cima", r)
prima = (D / "diario.docx").read_bytes()
r = fai("scrivi", file=["diario.docx"], testo="boh", cerca="venuto il pittore", in_fondo=True)
ver(not r["ok"] and "venuto l'idraulico" in r["errore"] and (D / "diario.docx").read_bytes() == prima, "parole che non ci sono: fa vedere quelle che somigliano, e il file resta com'era", r)
r = fai("scrivi", file=["diario.docx"], testo="Privato\nDiario di casa\n3 dicembre: venuto l'idraulico.\n10 dicembre: comprato l'albero.\n21 dicembre: finito tutto.", in_fondo=True)
ver(r["ok"] and righe(D / "diario.docx")[-1].startswith("21 dicembre") and len(righe(D / "diario.docx")) == 5, "se lo riscrive tutto dall'inizio, aggiunge solo quello che manca", (r, righe(D / "diario.docx")))
(D / "spesa.txt").write_text("Frutta:\n- mele\nVerdura:\n- zucca\n", "utf-8")
r = fai("scrivi", file=["spesa.txt"], testo="pere", cerca="Frutta", in_fondo=True)
ver(r["ok"] and (D / "spesa.txt").read_text("utf-8") == "Frutta:\n- mele\n- pere\nVerdura:\n- zucca\n", "anche in mezzo a un file di testo", (r, (D / "spesa.txt").read_text("utf-8")))
r = fai("annulla")
ver(r["ok"] and (D / "spesa.txt").read_text("utf-8") == "Frutta:\n- mele\nVerdura:\n- zucca\n", "e si annulla", r)

print("\n" + ("TUTTO OK" if all(esiti) else f"QUALCOSA NON VA ({esiti.count(False)})"))
sys.exit(0 if all(esiti) else 1)
