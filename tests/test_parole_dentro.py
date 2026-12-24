"""«Fino a quando è in garanzia la caldaia?», e il documento si chiama «ricevuta 0457.pdf»: si cerca anche quello che c'e' scritto dentro (24/12/2026). Tutto in una casa finta."""
import os
import pathlib
import sys
import tempfile
import time
import zipfile

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="", JACK_SENZA_CORNICE="1", JACK_PC_DATI=tempfile.mkdtemp())
from app import documenti, file_pc as F, lavoro_pc, parole_dentro as D  # noqa: E402

esiti = []


def ver(c, nome, extra=""):
    esiti.append(bool(c))
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:700]}"))


BASE = pathlib.Path(tempfile.mkdtemp(prefix="dentro_"))
CASA = {"desktop": BASE / "Desktop", "download": BASE / "Downloads", "documenti": BASE / "Documents"}
CARTE = CASA["documenti"] / "Casa" / "Carte"
for d in (*CASA.values(), CARTE):
    d.mkdir(parents=True, exist_ok=True)
F.cartelle = lambda: CASA
D._dall_indice = lambda *_a, **_k: None   # l'indice vero e' quello di questo computer: qui non si guarda

pdf = lambda titolo, testo: documenti.crea("pdf", titolo, sezioni=[{"titolo": "Dati", "testo": testo}])[1]  # noqa: E731
(CARTE / "ricevuta 0457.pdf").write_bytes(pdf("Ricevuta 0457", "Caldaia Verdolini, installata il 18 marzo 2027.\nGaranzia valida fino al 18 marzo 2029."))
(CARTE / "ricevuta 0458.pdf").write_bytes(pdf("Ricevuta 0458", "Lavatrice, due anni di garanzia."))
(CARTE / "ricevuta 0459.pdf").write_bytes(b"%PDF-1.7\n1 0 obj << /Length 9 >> stream\nrotto")
(CARTE / "appunti.txt").write_text("Chiamare l'idraulico\nper il rubinetto è tutto pronto", encoding="utf-16")
(CARTE / "lettera.rtf").write_bytes(rb"{\rtf1\ansi{\fonttbl{\f0 Arial;}}Gentile signore,\par il preventivo del tetto \'e8 scaduto.\par}")
with zipfile.ZipFile(CARTE / "verbale.docx", "w") as z:
    z.writestr("word/document.xml", "<w:document><w:p><w:r><w:t>Riunione</w:t></w:r></w:p><w:p><w:r><w:t>Il cond</w:t></w:r><w:r><w:t>ominio &amp; il giardino</w:t></w:r></w:p></w:document>")
with zipfile.ZipFile(CARTE / "spese.xlsx", "w") as z:
    z.writestr("xl/sharedStrings.xml", "<sst><si><t>Imbianchino</t></si><si><t>salotto</t></si></sst>")
    z.writestr("xl/worksheets/sheet1.xml", '<worksheet><row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c><c r="C1"><v>120.5</v></c></row></worksheet>')
for n in range(600):
    (CASA["documenti"] / f"nota {n}.txt").write_text("una riga qualunque\n" * 30, encoding="utf-8")


def cerca(che, **a):
    r = F.esegui({"azione": "cerca", "cerca": che, **a})
    return r.get("testo") or r.get("errore") or ""


for che, nome, riga in (("garanzia caldaia", "ricevuta 0457.pdf", "18 marzo 2029"), ("idraulico", "appunti.txt", "Chiamare l'idraulico"), ("preventivo tetto", "lettera.rtf", "è scaduto"),
                        ("condominio", "verbale.docx", "condominio & il giardino"), ("imbianchino", "spese.xlsx", "salotto")):
    t = cerca(che)
    ver(nome in t and riga in t and "SCRITTO DENTRO" in t, f"«{che}» sta in {nome}", t)
t = cerca("garanzia caldaia")
ver(t.find("0457") < (t.find("0458") if "0458" in t else 10 ** 6), "prima quello che parla di tutte e due", t)
ver("0457" in cerca("ricevuta 0457") and "SCRITTO DENTRO" not in cerca("ricevuta 0457"), "se il nome dice gia' tutto, non serve aprirlo", cerca("ricevuta 0457"))
ver("0457" in cerca("caldaia", dentro=True), "«in quale documento c'è scritto…»: guarda dentro anche se un nome c'e'")
t0 = time.perf_counter()
t = cerca("astronave")
ver("SCRITTO DENTRO" not in t and time.perf_counter() - t0 < 6.5, "quello che non c'e' non c'e', e non ci mette una vita", (round(time.perf_counter() - t0, 1), t))
ver(D._pdf(CARTE / "ricevuta 0459.pdf", time.monotonic() + 2) == "", "un PDF rotto non blocca niente")
(CARTE / "vuoto.pdf").write_bytes(b"")
ver(D._pdf(CARTE / "vuoto.pdf", time.monotonic() + 2) == "" and D._pdf_da_solo(b"niente oggetti", time.monotonic() + 2) == "", "e nemmeno uno vuoto")
strano = pdf("Perché no", "Città, università, caffè: 1.250,00 €")
(CARTE / "accenti.pdf").write_bytes(strano)
ver("Città, università, caffè: 1.250,00 €" in D._pdf(CARTE / "accenti.pdf", time.monotonic() + 2), "gli accenti e l'euro", D._pdf(CARTE / "accenti.pdf", time.monotonic() + 2))
ver(lavoro_pc.c_e_scritto("In quale documento c'è scritto il codice del cancello?") and not lavoro_pc.c_e_scritto("Trova il file contratto.pdf"), "quando si cerca dentro")
import shutil  # noqa: E402
shutil.rmtree(BASE, ignore_errors=True)
print("TUTTO OK" if all(esiti) else "CI SONO ERRORI")
sys.exit(0 if all(esiti) else 1)
