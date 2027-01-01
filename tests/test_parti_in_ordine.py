"""«Dalla più vecchia alla più nuova, ognuna su una pagina sua»: le parti di un Word le mette in fila il programma (app/parti_in_ordine.py, 2/1/2027)."""
import io
import time

import docx
import pypdf
from casa_finta import DOC, fine, jack, pulita, ver

from app import documenti, parti_in_ordine as P

CHIEDE = "Le poesie dello zio sono nei Documenti. Me le metti tutte in un Word, dalla più vecchia alla più nuova, ognuna su una pagina sua col suo titolo e la data? Se ce n'è una senza data mettila per ultima e dimmi qual è."
VERSI = "Nel cortile c'è un pozzo chiuso\ncon sopra un vaso di gerani.\nSe ci appoggi l'orecchio, laggiù\nqualcuno tira ancora la corda."
parte = lambda t, d: {"titolo": t, "testo": VERSI + (f"\n\n{d}" if d else "")}  # noqa: E731
DISORDINE = [parte("Temporale", "scritta il 18 agosto 1983"), parte("La corriera", "12 marzo 1987"), parte("Il pozzo", "3/5/1994"), parte("La cà növa", "2 febbraio 2001"), parte("Officina", "Natale 1991"), parte("Nebbia", "novembre 1979"), parte("A Luisa", "(senza data)")]
titoli = lambda x: [p["titolo"] for p in x] if x else x  # noqa: E731
GIUSTO = ["Nebbia", "Temporale", "La corriera", "Officina", "Il pozzo", "La cà növa", "A Luisa"]
ver(titoli(P.in_fila(DISORDINE, CHIEDE)) == GIUSTO, "sette poesie, ogni data a modo suo", titoli(P.in_fila(DISORDINE, CHIEDE)))
ver(P.in_fila(P.in_fila(DISORDINE, CHIEDE), CHIEDE) is None, "già in ordine: niente da fare")
ver(titoli(P.in_fila(DISORDINE, "mettile in un Word dalla più recente alla più vecchia")) == GIUSTO[:6][::-1] + ["A Luisa"], "al contrario", titoli(P.in_fila(DISORDINE, "mettile in un Word dalla più recente alla più vecchia")))
ver(titoli(P.in_fila(DISORDINE, "in ordine cronologico, e quella senza data per prima")) == ["A Luisa"] + GIUSTO[:6], "quella senza data per prima, se lo dice lui")
ver(titoli(P.in_fila([{"titolo": "Introduzione", "testo": "Le poesie di mio zio."}, *DISORDINE], CHIEDE)) == ["Introduzione"] + GIUSTO, "l'introduzione resta davanti")
ver(titoli(P.in_fila([{"titolo": f"Verbale del {g}", "testo": "Presenti tutti.\nSi approva."} for g in ("3 marzo 2026", "12 gennaio 2026", "20 febbraio 2026")], "unisci i verbali in un Word in ordine di data")) ==
    ["Verbale del 12 gennaio 2026", "Verbale del 20 febbraio 2026", "Verbale del 3 marzo 2026"], "la data nel titolo")
for perche, parti, q in (("nessuno ha chiesto un ordine", DISORDINE, "mettile tutte in un Word"), ("ordine alfabetico", DISORDINE, "in ordine alfabetico"), ("due date nella stessa parte", [parte("A", "12 marzo 1987"), parte("B", "3 maggio 1980"), {"titolo": "C 1979", "testo": VERSI + "\n\n4 aprile 1990"}], CHIEDE),
                         ("«novembre 1979» e «12 novembre 1979»", [parte("A", "12 novembre 1979"), parte("B", "novembre 1979"), parte("C", "1970")], CHIEDE), ("troppe senza data", [parte("A", "1990"), parte("B", ""), parte("C", ""), parte("D", "1980"), parte("E", "1970"), parte("F", "")], CHIEDE),
                         ("due parti sole", DISORDINE[:2][::-1], CHIEDE), ("niente parti", None, CHIEDE), ("parti storte", ["a", 3, None, {}], CHIEDE)):
    ver(P.in_fila(parti, q) is None, f"non tocca: {perche}", titoli(P.in_fila(parti, q)))
for t, d in (("Milano, 3 maggio 1994", (1994, 5, 3)), ("Pasqua 1988", (1988, 4, 3)), ("Pasqua 2027", (2027, 3, 28)), ("estate del 1990", (1990, 6, 0)), ("1° gennaio 2001", (2001, 1, 1)), ("03.05.94", (1994, 5, 3)), ("2026-01-12", (2026, 1, 12)), ("1979", (1979, 0, 0)), ("sett. 1985", (1985, 9, 0))):
    ver(P._una(t) == {d}, f"«{t}»", P._una(t))
for t in ("Mio padre, nato nel 1932, diceva sempre che la strada era lunga", "pagina 1987", "1.987 euro", "tel. 333 5551987", "nata il 3 maggio 1932", "nel 1987 andavamo ancora tutti insieme al mare con la corriera"):
    ver(P._una(t) == set(), f"non è la data della parte: «{t[:40]}»", P._una(t))

# ---- le pagine
for q, si in ((CHIEDE, True), ("una ricetta per pagina", True), ("ogni scheda a pagina nuova", True), ("fammi un Word con una pagina per ogni cliente", True), ("ogni lettera su una pagina diversa", True), ("ognuno in una facciata", True), ("tutto in una pagina", False),
              ("fammi una pagina web per ogni prodotto", False), ("fammi un riassunto di una pagina", False), ("una pagina sola", False), ("in fondo alla pagina metti la firma", False), ("", False), (None, False)):
    ver(P.a_pagina(q) == si, f"{'pagine nuove' if si else 'no'}: «{str(q)[-40:]}»")
documenti.A_PAGINA.set(True)
w = docx.Document(io.BytesIO(documenti.crea("word", "Poesie dello zio", DISORDINE)[1]))
rotte = [p.text for p in w.paragraphs if p.paragraph_format.page_break_before]
ver(rotte == [p["titolo"] for p in DISORDINE[1:]], "Word: una pagina nuova per ogni parte dopo la prima", rotte)
senza = docx.Document(io.BytesIO(documenti.crea("word", "", [{"titolo": "", "testo": "Uno\nfine"}, {"titolo": "", "testo": "Due\nfine"}])[1]))
ver([p.text for p in senza.paragraphs if p.paragraph_format.page_break_before] == ["Due"], "anche senza titoli")
ver(len(pypdf.PdfReader(io.BytesIO(documenti.crea("pdf", "Poesie", DISORDINE)[1])).pages) == 7, "PDF: sette pagine")
documenti.A_PAGINA.set(False)
ver(len(pypdf.PdfReader(io.BytesIO(documenti.crea("pdf", "Poesie", DISORDINE)[1])).pages) < 4, "se non lo chiede, di seguito")
ver(not [p for p in docx.Document(io.BytesIO(documenti.crea("word", "Poesie", DISORDINE)[1])).paragraphs if p.paragraph_format.page_break_before], "e nel Word pure")

# ---- una richiesta intera
pulita()
DOC.mkdir(parents=True, exist_ok=True)
r, volte = jack(CHIEDE, [("crea_file", {"formato": "word", "titolo": "Poesie dello zio", "sezioni": DISORDINE, "cartella": "Documenti"})], "Ecco il Word: sette poesie, e quella senza data è «A Luisa».")
fatti = list(DOC.glob("**/Poesie dello zio*.docx"))
ver(len(fatti) == 1, "il Word c'è", [str(x) for x in DOC.glob("**/*")])
if fatti:
    d = docx.Document(str(fatti[0]))
    ver([p.text for p in d.paragraphs if p.style.name == "Heading 1"] == GIUSTO and sum(bool(p.paragraph_format.page_break_before) for p in d.paragraphs) == 6, "in ordine, e ognuna sulla sua pagina", [p.text for p in d.paragraphs][:12])
ver("in ordine di data" in str(volte[-1][-1].get("content")) + str(volte[-1][-2].get("content")), "e l'AI lo sa", str(volte[-1][-1])[:600])
t0 = time.thread_time()
for p in ("ogni ", "una pagina per ", "novembre 1979 ", "1979-", "3/5/", "senza data ", "per prima "):
    P.a_pagina(p * 2000), P._una(p * 2000), P.in_fila([{"titolo": p * 500, "testo": p * 20000}] * 30, CHIEDE + p * 500)
ver(time.thread_time() - t0 < 4, "testi enormi", time.thread_time() - t0)
fine()
