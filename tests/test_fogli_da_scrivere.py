"""I fogli da stampare e riempire: a righe, a quadretti, planning, liste, ricevute, esercizi con le soluzioni, labirinti (app/fogli_da_scrivere.py, 1/1/2027). Senza AI. Nomi di fantasia."""
import io
import pathlib
import random
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image  # noqa: E402
from pypdf import PdfReader  # noqa: E402

from app import da_stampare as D, fogli_da_scrivere as G  # noqa: E402

male = 0


def chk(nome, c, extra=""):
    global male
    male += not c
    print("OK  " if c else "FAIL", nome, "" if c else str(extra)[:300])


def quale(t):
    c = D.chiesto(t)
    return c and (c.get("quale") or c["tipo"])


for detto, atteso in (("stampami un foglio a righe", "righe"), ("un foglio a quadretti da stampare", "quadretti"), ("foglio millimetrato", "quadretti"), ("foglio a puntini da stampare", "puntini"), ("foglio pentagrammato da stampare", "pentagramma"),
                      ("fammi un planning settimanale da stampare", "settimana"), ("orario scolastico da stampare vuoto", "orario"), ("una tabella delle pulizie da stampare", "pulizie"), ("foglio presenze da stampare con Ada, Leo, Ugo", "presenze"),
                      ("foglio firme per la riunione del 12 gennaio", "firme"), ("registro delle spese da stampare", "spese"), ("scheda allenamento da stampare vuota", "allenamento"), ("lista della spesa da stampare con latte, uova, pane", "lista"),
                      ("fammi una ricevuta di 50 euro da Ada Verdolini per ripetizioni", "ricevuta"), ("tabellone per un torneo con 8 squadre da stampare", "torneo"), ("fammi il segnapunti per burraco da stampare", "segnapunti"), ("labirinto da stampare per bambini", "labirinto"),
                      ("tris da stampare", "tris"), ("battaglia navale da stampare", "battaglia"), ("domino da stampare", "domino"), ("righello da stampare", "righello"), ("esercizi di addizioni da stampare per la seconda elementare", "esercizi"), ("tabelline da stampare", "tabelline"),
                      ("pagina di pregrafismo con la lettera A", "ricalca"), ("fammi il calendario 2027 da stampare tutto in una pagina", "anno"), ("bigliettini con i numeri da 1 a 30 da ritagliare", "numeri"), ('un cartello "Torno subito"', "cartello"), ("fammi un diploma per Leo, campione di nuoto", "attestato"),
                      ("fammi un calendario di febbraio 2027 da stampare", "calendario")):
    chk(f"capito: {detto}", quale(detto) == atteso, D.chiesto(detto))
for detto in ("come si fa un foglio a righe in Word?", "ho scritto su un foglio a righe, va bene?", "quanto costa un righello?", "fammi la lista della spesa per una settimana", "lista di 10 cose da vedere a Roma in pdf", "fammi una ricevuta fiscale di 50 euro",
              "mi serve la ricevuta di ritorno della raccomandata", "fammi un tabellone per 7 squadre da stampare", "regole della battaglia navale", "tris da stampare con le principesse", "un labirinto a forma di cuore da stampare", "foglio a quadretti con il mio logo da stampare",
              "quanto fa 7 moltiplicazioni?", "mi spieghi le divisioni?", "un memory da stampare con gli animali", "lista nozze da stampare", "calendario 2027 con le foto da stampare", "orario scolastico: lunedì italiano, martedì matematica", "il foglio presenze lo devo firmare io?",
              "labirinto di Creta, chi lo costruì?", "ho perso la ricevuta di 50 euro, che faccio?", "scrivi una mail per la ricevuta di 50 euro", "diploma di maturità, quando si ritira?", "in che foglio della carta millimetrata si fa il grafico?"):
    chk(f"non e' questo: {detto}", quale(detto) not in ("righe", "quadretti", "righello", "lista", "ricevuta", "torneo", "battaglia", "tris", "labirinto", "esercizi", "orario", "presenze", "anno", "attestato"), D.chiesto(detto))

# I conti degli esercizi.
for tipi, quanti, cifre, massimo in ((["addizioni"], 60, 0, 20), (["sottrazioni"], 40, 2, 0), (["moltiplicazioni"], 30, 2, 0), (["divisioni"], 30, 0, 0), (["divisioni"], 30, 3, 0), (["addizioni", "sottrazioni"], 50, 0, 100)):
    e = G.esercizi(tipi, quanti, cifre, massimo, random.Random(7))
    giusti = all({"+": a + b, "−": a - b, "×": a * b, ":": a / b}[s] == r and r >= 0 for a, s, b, r in e)
    chk(f"{'+'.join(tipi)} {cifre} cifre", giusti and len(e) == quanti == len({x[:3] for x in e}) and (not massimo or all(x[3] <= massimo for x in e if x[1] == "+")) and (not cifre or all(len(str(x[0])) == cifre for x in e)), e[:5])
c = D.chiesto("20 moltiplicazioni a due cifre da stampare con le soluzioni")
chk("due cifre, venti, e la pagina delle soluzioni", (c["quanti"], c["cifre"]) == (20, 2) and len(PdfReader(io.BytesIO(D.fatto(c)[0][1][2])).pages) == 2, c)

# Il labirinto: tutte le caselle raggiungibili, una strada sola.
for lato in (12, 20, 32):
    aperti, strada = G.labirinto(lato, lato, random.Random(lato))
    chk(f"labirinto {lato}", len(aperti) == lato * lato - 1 and strada[0] == (0, 0) and strada[-1] == (lato - 1, lato - 1) and all(frozenset(x) in aperti for x in zip(strada, strada[1:])) and len(set(strada)) == len(strada))

# Le misure vere: 5 millimetri fra due righe, 1 centimetro sul righello, il foglio e' un A4.
im = G._quadretti({"mm": 5}).convert("L")
righe = [y for y in range(1, im.height) if im.getpixel((700, y)) < 230 <= im.getpixel((700, y - 1))]
passi = {b - a for a, b in zip(righe, righe[1:]) if b - a > 5}
chk("quadretti di 5 mm", passi <= {39, 40} and abs((righe[-1] - righe[0]) / round((righe[-1] - righe[0]) / (5 * G.MM)) / G.MM - 5) < .02, passi)
m = PdfReader(io.BytesIO(D.fatto(D.chiesto("righello da stampare"))[0][1][2])).pages[0].mediabox
chk("il PDF e' un A4", abs(float(m.width) - 841.9) < 1.5 and abs(float(m.height) - 595.3) < 1.5, m)

c = D.chiesto("Fammi una ricevuta di 1.250,50 € da Ada Verdolini per ripetizioni di matematica")
chk("la ricevuta", (c["euro"], c["da"], c["per"]) == (1250.5, "Ada Verdolini", "ripetizioni di matematica") and "bollo" in D.fatto(c)[1], c)
c = D.chiesto("checklist da stampare per la valigia: costume, crema solare e caricatore")
chk("la lista", c["voci"] == ["costume", "crema solare", "caricatore"] and c["titolo"] == "Lista per la valigia", c)
c = D.chiesto("tabellone da stampare per un torneo di briscola: Ada, Leo, Ugo, Mia")
chk("il tabellone coi nomi", c["quante"] == 4 and c["nomi"] == ["Ada", "Leo", "Ugo", "Mia"], c)
t0 = time.perf_counter()
for detto in ("foglio a righe da stampare", "planning settimanale da stampare", "orario scolastico da stampare", "foglio turni da stampare con Ada, Leo", "lista da stampare: " + ", ".join(f"cosa {i}" for i in range(60)), "domino da stampare", "tabelline da stampare", "tabellina del 7 da stampare",
              "labirinto difficile da stampare", "scheda da stampare per ricalcare il nome Leo", "registro delle spese da stampare", "numeri da 1 a 90 da stampare e ritagliare", "segnapunti da stampare", "foglio presenze da stampare", "50 divisioni da stampare"):
    c = D.chiesto(detto)
    file, frase = D.fatto(c) if c else ([], "")
    chk(f"si disegna: {detto[:45]}", len(file) == 2 and file[0][2][:4] == b"\x89PNG" and file[1][2][:4] == b"%PDF" and len(file[1][2]) < 3_000_000 and Image.open(io.BytesIO(file[0][2])).width >= 700 and "{" not in frase, (c, frase))
chk("quindici fogli in poco tempo", time.perf_counter() - t0 < 25, time.perf_counter() - t0)
t0 = time.perf_counter()
for brutto in ("lista con " * 60, "foglio " * 90, "ricevuta di 5 " * 45, "a righe " * 80, "1" * 690, "da stampare " * 55, "orario scolastico " * 35, ", " * 340):
    D.chiesto(brutto)
chk("testi strani: veloce", time.perf_counter() - t0 < .8, time.perf_counter() - t0)

print("\nCI SONO ERRORI" if male else "\ntutto ok")
sys.exit(1 if male else 0)
