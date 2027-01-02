"""«Scrivimelo in un documento sul desktop, che lo do al tecnico» (1/1/2027): era finito nei Download, accanto al file letto."""
from casa_finta import fine, ver

from app import lavoro_pc as L, nella_cartella as N

for t, dove in (("Mi guardi quante volte ci è andato, e a quanto è arrivato? Scrivimelo in un documento sul desktop, che lo do al tecnico.", "Desktop"), ("Scrivimelo in un documento sul desktop.", "Desktop"), ("mettimi tutto in un foglio Excel nei Documenti", "Documenti"),
                ("Fammi il riassunto in un PDF nuovo sul desktop", "Desktop"), ("riassumimi i tre contratti in un file word sul desktop così li stampo", "Desktop"), ("guarda le spese e mettile in una tabella nei documenti", "Documenti"), ("Put it in a new document on the desktop", "Desktop"),
                ("le spese di dicembre le ho scritte in un foglio sul desktop: quanto ho speso?", ""), ("c'è scritto in un documento sul desktop, me lo trovi?", ""), ("Aggiungi la riga nel documento sul desktop", ""),
                ("il contratto sta in un documento sul desktop: dimmi quando scade", ""), ("guarda se ho messo la ricetta in un file nei Download", ""), ("", ""), (None, "")):
    ver(L.cartella_chiesta(t) == dove, str(t), L.cartella_chiesta(t))
LUNGA = "Ho scaricato la settimana, è congelatore.csv, nei Download. Scrivimelo in un documento sul desktop, che lo do al tecnico."
ver(N.dove({"letti_pc": {"Download/congelatore.csv": 1}}, LUNGA)[0] == "Desktop", "la prima cartella da provare è il desktop", N.dove({}, LUNGA))
# il formato detto fra parentesi, o senza «un»: «(Word) sul desktop» andava nei Documenti (2/1/2027)
for vuole, crea, q in (("Desktop", True, "Scrivimi la lettera di disdetta (Word) sul desktop"), ("Desktop", True, "Scrivimi la lettera di disdetta in Word sul desktop"), ("Documenti", True, "Fammi un cartello con gli orari (pdf) nei Documenti"),
                       ("Desktop", True, "Preparami il riepilogo (un foglio Excel) sul desktop"), ("Desktop", True, "Voglio una tabella dei turni (Excel), sul desktop"), ("Desktop", True, "Mi serve il volantino (PDF, una pagina) sul desktop"), ("Desktop", True, "Mi serve il catalogo da stampare, in Word, sul desktop: per ogni quadro la foto e il titolo."), ("Desktop", True, "Preparami la lettera da mandare al Comune in pdf sul desktop"),
                       ("Desktop", True, "Prepara per Ines la ricevuta (in formato pdf) sul desktop."), ("", False, "Convertimi la lettera in Word sul desktop"), ("", False, "Stampa il volantino in pdf sul desktop"),
                       ("", False, "Ho un preventivo in pdf sul desktop: fammi il totale"), ("", False, "C'è il contratto (pdf) nei documenti, preparami una risposta"), ("", True, "Preparami una sintesi della relazione in Word nei Documenti")):
    ver(L.cartella_chiesta(q) == vuole and N.da_creare(q) == crea, f"{vuole or 'niente'}: «{q}»", (L.cartella_chiesta(q), N.da_creare(q)))
ver(L.cartella_chiesta("preparami il verbale della riunione e lascialo sul desktop") == "Desktop" and L.cartella_chiesta("il verbale lascialo sul desktop, e preparami la convocazione") == "", "«e lascialo sul desktop»: quello appena fatto")
ver(not N.da_creare("Fammi un riassunto del contratto (pdf) sul desktop"), "il contratto (pdf) è quello da leggere")
# il posto detto prima del verbo, senza verbo, o col nome del file (2/1/2027)
for dove, q in (("Desktop", "nel desktop mi crei un file con la lista della spesa"), ("Documenti", "Nei documenti mi prepari un word con il verbale?"), ("Desktop", "un foglio excel sul desktop con i turni di Ada e Ugo"), ("Desktop", "Jack, una lettera sul desktop con la disdetta"),
                ("Desktop", "un excel sul desktop con le spese: affitto 500, luce 80"), ("Desktop", "Scrivi sul desktop catalogo.docx con questi prezzi"), ("Documenti", "mi crei un file nei documenti"), ("Desktop", "mi crei una tabella sul desktop?"),
                ("", "sul desktop c'è un foglio excel con i turni"), ("", "un foglio excel sul desktop con i turni è aperto, chiudilo"), ("", "sul desktop mi trovi un file coi turni?"), ("", "sul desktop mi apri un word"),
                ("", "sul desktop ho tre pdf, mi crei un foglio excel con i totali")):
    ver(L.cartella_chiesta(q) == dove, f"{dove or 'niente'}: «{q}»", L.cartella_chiesta(q))
for t, dove in (("Un excel sul desktop con le spese di casa. Quanto ho speso?", ""), ("Un excel sul desktop con le spese di casa", "Desktop"), ("Un foglio excel sul desktop con i turni di gennaio. Il lunedì tocca a Ugo.", "Desktop"), ("Un excel sul desktop con le spese: aggiungi il pane", ""), ("Un word nei documenti con il contratto: cambiami la data", ""), ("Un foglio excel sul desktop con i turni, mi dici chi lavora lunedì?", ""), ("Un documento sul desktop per il notaio, me lo leggi?", ""),
                ("Un file sul desktop con i turni va corretto", ""), ("Un foglio excel sul desktop con i turni: lunedì Ugo, martedì Ada", "Desktop"), ("Un documento sul desktop con la ricetta, quella della nonna", "Desktop"), ("Un excel nei documenti con chi viene e quanto paga", "Documenti")):
    ver(L.cartella_chiesta(t) == dove, f"{dove or 'quello che ha'}: {t}", L.cartella_chiesta(t))

fine()
