"""«Ma non toccarla, dimmi solo…», «la scrivo io dopo»: l'app non riempie da se' il foglio dell'utente (al_posto_suo.non_vuole_che_scriva, 2/1/2027)."""
from casa_finta import DOC, DOWN, fine, jack, pulita, ver  # noqa: I001 - per prima: vuota le chiavi

import docx
import openpyxl

from app import al_posto_suo as A, tabella_allergeni as T

for t in ("Controlla la tabella con le ricette, ma non toccarla: dimmi solo quali piatti hanno il sedano", "Dimmi da chi compro. Dimmelo solo, l'Excel non toccarlo", "Non scrivere niente nel foglio, lo faccio io", "La classifica non aggiornarla, la scrivo io dopo",
          "senza toccare il foglio dimmi quanto spendo", "non modificare il mio excel", "La compilo io a mano stasera", "poi nel foglio ce lo scrivo io"):
    ver(A.non_vuole_che_scriva(t), f"lo scrive lui: {t}")
for t in ("Scrivimelo nel foglio, pezzo per pezzo, e sotto il totale", "aggiorna la classifica e rimettila in ordine", "non so come compilare la tabella, fallo tu", "la tabella non è aggiornata, aggiornala", "riempi la tabella senza cambiare le altre righe", "Non mi importa se devo ordinare da più di uno, scrivimelo nel foglio"):
    ver(not A.non_vuole_che_scriva(t), f"lo scrive Jack: {t}")

RICETTE = ("Ricettario della trattoria", "Pane e Nutella", "Ingredienti: pane, Nutella", "Bruschetta", "Ingredienti: pane, pomodoro, olio", "Insalata di mare", "Ingredienti: polpo, sedano, gamberi", "Patatine", "Ingredienti: patate, olio di girasole")


def cucina():
    pulita()
    DOC.mkdir(parents=True, exist_ok=True)
    w = openpyxl.Workbook()
    w.active.append(["Piatto", *T.ALLERGENI])
    for p in ("Pane e Nutella", "Bruschetta", "Insalata di mare", "Patatine"):
        w.active.append([p] + [None] * 14)
    w.save(DOC / "allergeni.xlsx")
    d = docx.Document()
    for r in RICETTE:
        d.add_paragraph(r)
    d.save(DOC / "ricette.docx")


def piene(file):
    return sum(c is not None for r in openpyxl.load_workbook(file).active.iter_rows(min_row=2, min_col=2, values_only=True) for c in r)


LEGGE = [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti", "file": ["allergeni.xlsx", "ricette.docx"]})]
for q, r in (("Leggi la tabella degli allergeni nei Documenti e il file ricette, e dimmi che cosa manca da scrivere. La compilo io a mano stasera.", "Mancano tutte le righe: pane e Nutella, bruschetta, insalata di mare e patatine."),
             ("Controlla la tabella degli allergeni nei Documenti con le ricette, ma non toccarla: dimmi solo quali piatti hanno il sedano.", "L'unico piatto col sedano è l'insalata di mare."),
             ("Guarda la tabella degli allergeni e le ricette nei Documenti e dimmi quali piatti hanno i crostacei", "Solo l'insalata di mare, che ha i gamberi.")):
    cucina()
    jack(q, LEGGE, *[r] * 5)
    ver(piene(DOC / "allergeni.xlsx") == 0, f"la tabella resta com'era: {q[-60:]}", piene(DOC / "allergeni.xlsx"))

PREZZI = "Prezzi IVA compresa.\nSpedizione euro 1,00\n"
for coda, scrive in (("Dimmelo solo: l'Excel della lista non toccarlo.", False), ("Scrivimelo nel foglio, pezzo per pezzo.", True)):
    pulita()
    DOC.mkdir(parents=True, exist_ok=True)
    w = openpyxl.Workbook()
    for r in (["Pezzo", "Da chi", "Prezzo con l'IVA"], ["Rullo"], ["Pennello"], ["Secchio"], ["Totale"]):
        w.active.append(r)
    w.save(DOC / "lista pezzi.xlsx")
    d = DOWN / "prezzi"
    d.mkdir(parents=True, exist_ok=True)
    (d / "a.txt").write_text("FERRAMENTA AGLIETTI\nOfferta\nRullo  euro 5,00\nPennello  euro 4,00\nSecchio  euro 9,00\n" + PREZZI, encoding="utf-8")
    (d / "b.txt").write_text("COLORIFICIO BIONDI\nOfferta\nRullo  euro 9,00\nPennello  euro 7,00\nSecchio  euro 6,00\n" + PREZZI, encoding="utf-8")
    jack("Nei Documenti c'è la lista dei pezzi, e nei Download, nella cartella prezzi, due offerte: da chi compro che cosa per spendere il meno possibile, spedizioni comprese? " + coda,
         [("pc_file_leggi", {"azione": "leggi", "cartella": "Documenti", "file": "lista pezzi.xlsx"}), ("pc_file_leggi", {"azione": "leggi", "cartella": "Download/prezzi", "file": ["a.txt", "b.txt"]})], *["Rullo e pennello da Aglietti, il secchio da Biondi: 17 euro in tutto."] * 6)
    ver((piene(DOC / "lista pezzi.xlsx") > 0) is scrive, f"{'ci scrive' if scrive else 'non ci scrive'}: {coda}", piene(DOC / "lista pezzi.xlsx"))
fine()
