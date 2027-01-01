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
fine()
