"""«Quanto viene al mese», «a testa», «metà per uno» (1/1/2027): la cifra giusta e' una di quelle lette divisa per quanti sono, e non sta scritta da nessuna parte. Jack la chiamava inventata, la faceva rifare e sotto
alla risposta giusta metteva «non li ho trovati scritti da nessuna parte». Una cifra che non viene da nessuna divisione si segna come prima."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docx  # noqa: E402
from casa_finta import DOC, fine, jack, ver  # noqa: E402

from app import nessuno_fuori, somme  # noqa: E402

LUCE, ACQUA = "Luce Verdolini\nPeriodo: due mesi\nTotale da pagare 84,20 euro", "Acqua Pubblica\nBolletta trimestrale\nTotale 60,00 euro"
for chiede, risposta, fonti, giuste, storte in (
    ("quanto viene al mese?", "Viene 42,10 € al mese.", [LUCE], ["42,10"], ["41,10", "24,20"]),
    ("dimmi quanto viene al mese l'acqua", "Sono 20,00 € al mese.", [ACQUA], ["20,00"], ["30,00"]),
    ("dividi la bolletta fra 4 persone", "A testa 21,05 €.", [LUCE], ["21,05"], ["28,07"]),
    ("metà per uno, quanto devo io?", "La tua metà è 42,10 €.", [LUCE], ["42,10"], ["40,10"]),
    ("quanto spendo all'anno di abbonamento?", "In un anno 358,80 €.", ["Abbonamento mensile 29,90 €"], ["358,80"], ["348,80"]),
    ("raddoppia i prezzi del listino", "Il primo diventa 59,80 €.", ["Tacchi 29,90 €"], ["59,80"], ["58,90"]),
):
    for n in giuste:
        ver(somme._la_sua_parte(chiede, risposta, n, fonti), f"«{chiede}»: {n} viene da una divisione")
    for n in storte:
        ver(not somme._la_sua_parte(chiede, risposta.replace(giuste[0], n), n, fonti), f"«{chiede}»: {n} no")
ver(not somme._la_sua_parte("quanto costa la luce?", "Costa 42,10 €, in due mesi.", "42,10", [LUCE]), "se non l'ha chiesto diviso, la metà di una bolletta non è il suo prezzo")
ver(nessuno_fuori._col_nome_del_file("Documenti/luce gennaio.pdf", [{"bolletta", "al", "mese"}, {"luce", "gennaio"}]), "la riga porta il nome del file")
ver(not nessuno_fuori._col_nome_del_file("Documenti/luce gennaio.pdf", [{"luce", "marzo"}, {"acqua", "gennaio"}]), "due righe diverse, mezza per una: non c'e'")
ver(not nessuno_fuori._col_nome_del_file("Documenti/bolletta 2.pdf", [{"bolletta", "luce"}]), "una parola sola non basta")

# Tutto il giro.
qui = DOC / "Bollette"
qui.mkdir(exist_ok=True)
for nome, chi, quando, totale in (("luce gennaio", "Luce Verdolini", "12/01/2026", "84,20"), ("luce marzo", "Luce Verdolini", "12/03/2026", "91,40"), ("acqua 1", "Acqua Pubblica", "20/02/2026", "60,00")):
    d = docx.Document()
    for riga in (chi, f"Bolletta del {quando}", "Periodo: due mesi", f"Totale da pagare {totale} euro"):
        d.add_paragraph(riga)
    d.save(str(qui / f"{nome}.docx"))
LEGGI = [("pc_file_leggi", {"azione": "leggi", "file": [f"Documenti/Bollette/{n}.docx" for n in ("luce gennaio", "luce marzo", "acqua 1")]})]
CHIEDE = "nella cartella Bollette dei Documenti ci sono tre bollette di due mesi: fammi un excel con quanto viene al mese ognuna"


def prova(gennaio, risposta):
    return jack(CHIEDE, LEGGI, [("crea_file", {"formato": "excel", "nome": "al mese.xlsx", "righe": [["Bolletta", "Al mese"], ["Luce, gennaio", gennaio], ["Luce, marzo", 45.7], ["Acqua", 30]]})], *[risposta] * 5)


GIUSTA = "Il foglio è pronto: la luce di gennaio viene 42,10 € al mese, quella di marzo 45,70 €, l'acqua 30,00 €."
r, volte = prova(42.1, GIUSTA)
note = [str(m["content"])[50:250] for v in volte for m in v if m.get("role") == "user" and "Jack, non dell'utente" in str(m.get("content"))]
ver(not note and "non li ho trovati" not in r["reply"] and "non l'ho trovato" not in r["reply"], "portate al mese: la risposta giusta resta com'e'", (len(volte), note, r["reply"][-300:]))
for f in qui.glob("*.xlsx"):
    f.unlink()
r, volte = prova(41.1, GIUSTA.replace("42,10", "41,10"))
ver("41,10" in r["reply"] and "trovat" in r["reply"] or any("41,10" in str(m.get("content")) and "Jack, non dell'utente" in str(m.get("content")) for v in volte for m in v), "un conto sbagliato si vede ancora", r["reply"][-300:])
fine()
