"""La chiamata gia' scritta per le pagine di un PDF, un documento in PDF, una riga in piu' in un Word (app/pronti_documenti.py): quando si', e soprattutto quando no (25/12/2026)."""
import os
import pathlib
import sys
import time

RADICE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE))
os.environ.update(SUPABASE_URL="", SUPABASE_KEY="")
from app import pagine_pdf, pronti_documenti as D, pronti_file  # noqa: E402

ok = True


def ver(c, nome, extra=""):
    global ok
    ok = ok and bool(c)
    print(("OK   " if c else "FAIL ") + nome + ("" if c else f"   -> {str(extra)[:500]}"))


SI = {
    "Dividi contratto.pdf in pagine singole": dict(azione="dividi", file=["contratto.pdf"], pagine=None),
    "Mi separi scansione.pdf, un file per ogni pagina?": dict(azione="dividi", file=["scansione.pdf"], pagine=None),
    "Il PDF del contratto dividilo in pagine singole e mettile sul desktop": dict(azione="dividi", file=["…"], pagine=None),
    "Dividi relazione.pdf ogni 2 pagine": dict(azione="dividi", file=["relazione.pdf"], pagine="ogni 2"),
    "Dividi referti.pdf in due parti": dict(azione="dividi", file=["referti.pdf"], pagine="…"),
    "Togli l'ultima pagina da contratto.pdf": dict(azione="dividi", file=["contratto.pdf"], pagine="ultima", togli=True),
    "Da contratto.pdf mi elimini le pagine 2 e 3?": dict(azione="dividi", file=["contratto.pdf"], pagine="2 e 3", togli=True),
    "Leva la prima pagina al PDF della bolletta": dict(azione="dividi", file=["…"], pagine="prima", togli=True),
    "Estrai le pagine da 3 a 5 di manuale.pdf": dict(azione="dividi", file=["manuale.pdf"], pagine="3 a 5"),
    "Salva solo le pagine dalla 3 alla 5 di manuale.pdf": dict(azione="dividi", file=["manuale.pdf"], pagine="3 alla 5"),
    "Mi serve soltanto l'ultima pagina del pdf contratto.pdf": dict(azione="dividi", file=["contratto.pdf"], pagine="ultima"),
    "Extract pages 2 to 4 from report.pdf": dict(azione="dividi", file=["report.pdf"], pagine="2 to 4"),
    "Remove the last page of report.pdf": dict(azione="dividi", file=["report.pdf"], pagine="last", togli=True),
    "Split report.pdf into single pages": dict(azione="dividi", file=["report.pdf"], pagine=None),
    "La scansione referto.pdf è storta, girala a destra": dict(azione="dividi", file=["referto.pdf"], gira="90"),
    "Ruota verso sinistra la seconda pagina di referto.pdf": dict(azione="dividi", file=["referto.pdf"], gira="270", pagine="seconda"),
    "referto.pdf è sottosopra, raddrizzalo": dict(azione="dividi", file=["referto.pdf"], gira="180"),
    "Rimpicciolisci catalogo.pdf che lo devo mandare per mail": dict(azione="converti", file=["catalogo.pdf"], formato="pdf", peso=None),
    "Il pdf del catalogo pesa troppo per la mail": dict(azione="converti", file=["…"], formato="pdf"),
    "Riduci catalogo.pdf sotto i 5 MB": dict(azione="converti", file=["catalogo.pdf"], formato="pdf", peso="5"),
    "Comprimi catalogo.pdf": dict(azione="converti", file=["catalogo.pdf"], formato="pdf"),
    "Trasforma locandina.pdf in immagini": dict(azione="converti", file=["locandina.pdf"], formato="jpg"),
    "Converti locandina.pdf in PNG": dict(azione="converti", file=["locandina.pdf"], formato="png"),
    "Mettimi lettera.docx in PDF": dict(azione="converti", file=["lettera.docx"], formato="pdf"),
    "Converti preventivo.xlsx in pdf e mettilo sul desktop": dict(azione="converti", file=["preventivo.xlsx"], formato="pdf"),
    "Salva lettera.odt come PDF": dict(azione="converti", file=["lettera.odt"], formato="pdf"),
    "Turn lettera.docx into a PDF": dict(azione="converti", file=["lettera.docx"], formato="pdf"),
    "Aggiungi in fondo a diario.docx: 20 dicembre, cambiata la caldaia": dict(azione="scrivi", file=["diario.docx"], in_fondo=True),
    "In verbale.docx sotto «Da comprare» aggiungi il tappeto": dict(azione="scrivi", file=["verbale.docx"], cerca="Da comprare", in_fondo=None),
    "Metti in cima a verbale.docx la scritta BOZZA": dict(azione="scrivi", file=["verbale.docx"], in_cima=True, in_fondo=None),
    "Nella tabella di spese.docx aggiungi una riga: 20/12, Farmacia, 30 euro": dict(azione="scrivi", file=["spese.docx"], in_fondo=True),
}
for frase, atteso in SI.items():
    c = D.chiamata(frase)
    ver(c and all(c[0].get(k) == v for k, v in atteso.items()), frase, c)
    if c and c[0].get("pagine") not in (None, "…"):   # quello che si scrive nella chiamata, il PC lo deve capire
        try:
            ver(pagine_pdf.pagine_dette(c[0]["pagine"], 9), f"   e «{c[0]['pagine']}» il PC lo capisce")
        except pagine_pdf.Errore as exc:
            ver(False, f"   «{c[0]['pagine']}» il PC lo capisce", exc)
ver(D.chiamata("Converti preventivo.xlsx in pdf e mettilo sul desktop")[0].get("in") == "Desktop", "«mettilo sul desktop»: dice dove", D.chiamata("Converti preventivo.xlsx in pdf e mettilo sul desktop"))

NO = [
    "Che cosa dice contratto.pdf a pagina 3?", "Leggimi le prime due pagine di contratto.pdf", "Riassumi contratto.pdf", "Unisci i PDF della cartella Referti in uno solo", "Dividi i PDF per anno",
    "Dividi le foto in cartelle, una per mese", "Stampa solo la pagina 3 di contratto.pdf", "Metti contratto.pdf in uno zip", "Comprimi i PDF in uno zip", "Sposta contratto.pdf sul desktop", "Apri contratto.pdf a pagina 4",
    "Fammi un PDF con la lista della spesa", "Scrivi una lettera e salvala in PDF", "Preparami un documento lettera.docx", "Traduci lettera.docx in inglese e salvala in pdf", "In lettera.docx cambia Rossi in Russo",
    "Manda contratto.pdf a Marta", "Non togliere l'ultima pagina di contratto.pdf", "Quante pagine ha contratto.pdf?", "Aggiungi una foto a lettera.docx", "Aggiungi Marta alla rubrica", "Dividi il conto in tre", "Gira la foto", "Togli lo sfondo alla foto gatto.jpg",
    "Cerca in contratto.pdf la pagina dove si parla di affitto", "Aggiungi pane a spesa.txt", "Riduci il volume", "Compra il libro 2 pagine", "Prendi appunti sulle prime 3 pagine del libro", "Rinomina contratto.pdf in accordo.pdf", "", None,
]
for frase in NO:
    ver(not D.chiamata(frase), f"no: {frase}", D.chiamata(frase))

# ---- quando l'AI sta per dire «fatto» senza averlo fatto
ver("dividi" in D.manca({}, "Dividi contratto.pdf in pagine singole") and not D.manca({"fatto_ai_file": {"dividi"}}, "Dividi contratto.pdf in pagine singole"), "se non l'ha fatto lo si dice, se l'ha fatto no")
ver(not pronti_file.pronte("Dividi contratto.pdf in pagine singole"), "non si confonde con «dividi per anno»", pronti_file.pronte("Dividi contratto.pdf in pagine singole"))

t0 = time.perf_counter()
for brutto in ("pdf " + "pagina 1, " * 3000, "pdf " + "1 e " * 5000, "a" * 30000 + " pdf", "contratto.pdf " + "ultima " * 4000, "«" * 5000 + " docx pdf", "sotto «" * 2000 + "x.docx aggiungi", "la prima e la seconda e " * 1500 + "pagina pdf togli", " " * 30000):
    D.chiamata(brutto)
ver(time.perf_counter() - t0 < 3, f"niente testi che lo bloccano ({time.perf_counter() - t0:.2f} s)")

# ---- «le foto sono in Immagini, le regole in un PDF»: nessuno vuole trasformare il PDF in foto (2/1/2027)
for t, si in (("Mi servono le diapositive. La ricerca è vulcani, un Word nei Documenti, le foto sono in Immagini nella cartella foto vulcani, e le regole stanno in regole diapositive, un PDF nei Download. Me le prepari tu? Mettile sul desktop.", False),
              ("Le foto sono in Immagini e il PDF delle regole è nei Download: metti tutto sul desktop", False), ("Trasforma il PDF della mappa in immagini", True), ("Mi converti il pdf in foto e le metti sul desktop?", True), ("Salva il PDF delle diapositive in jpg", True)):
    che = D.chiamata(t)
    ver(bool(che and che[0].get("formato") in ("jpg", "png")) is si, f"{'in immagini' if si else 'è un posto'}: {t[:60]}")

print("\n" + ("TUTTO OK" if ok else "QUALCOSA NON VA"))
sys.exit(0 if ok else 1)
